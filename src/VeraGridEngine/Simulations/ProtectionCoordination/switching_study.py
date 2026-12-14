# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Fault recalculation for a specified breaker-opening scenario."""

from copy import deepcopy
from collections import deque
import math
import numpy as np

from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import MethodShortCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_worker import multi_island_pf_nc
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_worker_3ph import multi_island_pf_nc_3ph
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.study_signature import short_circuit_snapshot_signature


def fault_is_deenergized(driver: ShortCircuitDriver, fault_index: int) -> bool:
    """Detect an isolated fault with no possible source in its connected network.

    Coupled tower sections and converter links are treated as connections so
    the fault is not declared dead when they could feed it indirectly.

    :param driver: Current switching scenario, including its prefault solution.
    :param fault_index: Fault event index.
    :return: True only when the fault has no voltage and no connected source.
    """
    if fault_index < 0 or fault_index >= len(driver.grid.short_circuit_event):
        raise ValueError('Fault index is outside the study')
    else:
        bus = driver.grid.short_circuit_event[fault_index].device
        if not isinstance(bus, Bus) or bus not in driver.grid.buses:
            raise ValueError('The fault must refer to a bus in the scenario')
        else:
            bus_index: int = driver.grid.buses.index(bus)
            if driver.pf_results3ph is not None:
                voltages: tuple[complex, ...] = (driver.pf_results3ph.voltage_A[bus_index],
                                                  driver.pf_results3ph.voltage_B[bus_index],
                                                  driver.pf_results3ph.voltage_C[bus_index])
            elif driver.pf_results is not None:
                voltages = (driver.pf_results.voltage[bus_index],)
            else:
                raise ValueError('The scenario has no prefault power flow')
            if not all(np.isfinite(voltage) for voltage in voltages):
                raise ValueError('The scenario has non-finite prefault voltages')
            elif any(abs(voltage) > 1e-10 for voltage in voltages):
                return False
            else:
                connected: set[Bus] = {bus}
                pending: deque[Bus] = deque([bus])
                branches = driver.grid.get_branches(add_vsc=True, add_hvdc=True, add_switch=True)
                numerical: NumericalCircuit | None = driver.numerical_circuit
                branch_state: dict[str, bool] = dict()
                if numerical is not None:
                    branch_state = {str(identity): bool(numerical.passive_branch_data.active[index])
                                    for index, identity in enumerate(numerical.passive_branch_data.idtag)}
                else:
                    pass
                while pending:
                    current: Bus = pending.popleft()
                    for branch in branches:
                        if (branch_state.get(branch.idtag, branch.active) and (not isinstance(branch, Switch) or any(
                                (branch.phase_a_closed, branch.phase_b_closed, branch.phase_c_closed)))
                                and (branch.bus_from is current or branch.bus_to is current)):
                            other: Bus | None = branch.bus_to if branch.bus_from is current else branch.bus_from
                            if other is not None and other not in connected:
                                connected.add(other)
                                pending.append(other)
                            else:
                                pass
                        else:
                            pass
                    for line in driver.grid.lines:
                        if branch_state.get(line.idtag, line.active) and line.coupling_group and (line.bus_from is current or line.bus_to is current):
                            for peer in driver.grid.lines:
                                if branch_state.get(peer.idtag, peer.active) and peer.coupling_group == line.coupling_group:
                                    for endpoint in (peer.bus_from, peer.bus_to):
                                        if endpoint is not None and endpoint not in connected:
                                            connected.add(endpoint)
                                            pending.append(endpoint)
                                        else:
                                            pass
                                else:
                                    pass
                        else:
                            pass
                if any(item.is_slack for item in connected):
                    return False
                else:
                    source_groups = (driver.grid.generators, driver.grid.batteries, driver.grid.external_grids,
                                     driver.grid.static_generators, driver.grid.current_injections)
                    return not any(source.active and source.bus in connected
                                   for group in source_groups for source in group)


def set_power_flow_snapshot_identity(driver: ShortCircuitDriver) -> None:
    """Record branch identities for evaluating a fault-free scenario's power flow.

    :param driver: Unrun short-circuit driver containing the scenario power flow.
    :return: None.
    """
    branches = driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)
    driver.results.branch_idtags = np.array([branch.idtag for branch in branches], dtype=object)
    driver.results.fault_idtags = np.array([event.idtag for event in driver.grid.short_circuit_event], dtype=object)
    driver.results.snapshot_signature = np.array([short_circuit_snapshot_signature(driver.grid)], dtype=object)
    driver.results.bus_fault_study = np.array([1], dtype=int)


def scenario_numerical_circuit(driver: ShortCircuitDriver) -> NumericalCircuit:
    """Compile the base snapshot once and copy its numerical data for an event.

    :param driver: Base fault study.
    :return: Independent numerical scenario.
    """
    if driver.numerical_circuit is None:
        options: PowerFlowOptions = driver.pf_options
        driver.numerical_circuit = compile_numerical_circuit_at(
            circuit=driver.grid, scn_idx=0, t_idx=None,
            apply_temperature=options.apply_temperature_correction,
            branch_tolerance_mode=options.branch_impedance_tolerance_mode,
            opf_results=driver.opf_results, use_stored_guess=options.use_stored_guess,
            control_taps_modules=options.control_taps_modules,
            control_taps_phase=options.control_taps_phase,
            control_remote_voltage=options.control_remote_voltage, logger=driver.logger,
            fill_three_phase=True)
    else:
        pass
    return driver.numerical_circuit.copy()


def solve_numerical_scenario(driver: ShortCircuitDriver, nc: NumericalCircuit, three_phase: bool,
                             solve_fault: bool, fault_index: int | None) -> ShortCircuitDriver:
    """Solve power flow and faults using an event-modified numerical snapshot.

    :param driver: Base fault study and immutable device model.
    :param nc: Event-modified numerical circuit.
    :param three_phase: Use the phase-domain power flow.
    :param solve_fault: Whether the fault is still present.
    :param fault_index: Optional fault index.
    :return: Scenario fault driver.
    """
    options: PowerFlowOptions = deepcopy(driver.pf_options)
    options.ignore_single_node_islands = False
    logger: Logger = Logger()
    if three_phase:
        flow3 = multi_island_pf_nc_3ph(nc.copy(), options, logger)
        flow3.snapshot_signature = np.array([short_circuit_snapshot_signature(driver.grid, include_faults=False)], dtype=object)
        flow = None
        valid: bool = bool(flow3.converged and len(flow3.convergence_reports) > 0)
    else:
        flow = multi_island_pf_nc(nc.copy(), options, logger)
        flow.snapshot_signature = np.array([short_circuit_snapshot_signature(driver.grid, include_faults=False)], dtype=object)
        flow3 = None
        valid = bool(flow.converged and len(flow.convergence_reports) > 0)
    if not valid or logger.has_errors():
        raise ValueError('The post-switch power flow did not converge: ' + str(logger))
    else:
        fault: ShortCircuitDriver = ShortCircuitDriver(grid=driver.grid, options=deepcopy(driver.options),
            pf_options=options, pf_results=flow, pf_results3ph=flow3,
            fault_indices=[fault_index] if fault_index is not None else None, numerical_circuit=nc)
        if solve_fault and (fault_index is None or not fault_is_deenergized(fault, fault_index)):
            fault.run()
            if fault.logger.has_errors():
                raise ValueError('The post-switch short-circuit study failed: ' + str(fault.logger))
            else:
                pass
        else:
            set_power_flow_snapshot_identity(fault)
        return fault


def recalculate_after_opening(driver: ShortCircuitDriver, switches: list[BranchParent],
                              solve_fault: bool = True, fault_index: int | None = None) -> ShortCircuitDriver:
    """Recalculate sequence faults after opening branches in numerical data.

    The post-switch power flow is recomputed before the fault study. This is a
    steady-state scenario calculation, not a transient switching simulation.

    :param driver: Completed base short-circuit study.
    :param switches: Closed switches to open in the scenario.
    :param solve_fault: Calculate the fault as well as the power flow when True.
    :param fault_index: Optional fault to check for complete deenergization.
    :return: Completed fault driver with an independent numerical scenario.
    """
    if driver.options is None or driver.pf_options is None or driver.options.mid_line_fault:
        raise ValueError('A configured bus-fault study is required')
    elif driver.opf_results is not None:
        raise ValueError('Switching scenarios do not support an external OPF dispatch')
    elif driver.logger.has_errors() or len(driver.results.snapshot_signature) != 1:
        raise ValueError('A successful base short-circuit study is required')
    elif driver.results.snapshot_signature[0] != short_circuit_snapshot_signature(driver.grid):
        raise ValueError('The electrical snapshot has changed; rerun the base fault study')
    elif any(event.method != MethodShortCircuit.sequences for index, event in enumerate(driver.grid.short_circuit_event)
             if fault_index is None or index == fault_index):
        raise ValueError('Switching scenarios currently support sequence faults only')
    elif any(switch not in driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True) or not switch.active for switch in switches):
        raise ValueError('Each requested branch must be active and belong to the studied circuit')
    elif len({switch.idtag for switch in switches}) != len(switches):
        raise ValueError('Each switch may be specified only once')
    else:
        nc: NumericalCircuit = scenario_numerical_circuit(driver)
        indices: dict[str, int] = {str(identity): index for index, identity in enumerate(nc.passive_branch_data.idtag)}
        for switch in switches:
            index: int | None = indices.get(switch.idtag, None)
            if index is None:
                raise ValueError('Cannot map branch to numerical circuit')
            else:
                nc.passive_branch_data.active[index] = False
        return solve_numerical_scenario(driver, nc, False, solve_fault, fault_index)



def recalculate_after_pole_switching(
        driver: ShortCircuitDriver, switches: list[tuple[BranchParent, tuple[bool, bool, bool]]],
        solve_fault: bool = True, fault_index: int | None = None) -> ShortCircuitDriver:
    """Recalculate phase faults after changing poles in numerical data.

    The switch must be represented as a finite-impedance branch before and
    after the change, so that the closed-pole model remains consistent.

    :param driver: Completed phase-domain bus-fault study.
    :param switches: Original switches and their requested A, B, C closed states.
    :param solve_fault: Calculate the fault as well as the power flow when True.
    :param fault_index: Optional fault to check for complete deenergization.
    :return: Completed fault driver with an independent numerical scenario.
    """
    if driver.options is None or driver.pf_options is None or driver.options.mid_line_fault:
        raise ValueError('A configured bus-fault study is required')
    elif driver.pf_results3ph is None or driver.opf_results is not None:
        raise ValueError('A three-phase prefault solution without external OPF dispatch is required')
    elif driver.logger.has_errors() or len(driver.results.snapshot_signature) != 1:
        raise ValueError('A successful base short-circuit study is required')
    elif driver.results.snapshot_signature[0] != short_circuit_snapshot_signature(driver.grid):
        raise ValueError('The electrical snapshot has changed; rerun the base fault study')
    elif any(event.method != MethodShortCircuit.phases for index, event in enumerate(driver.grid.short_circuit_event)
             if fault_index is None or index == fault_index):
        raise ValueError('Pole switching requires phase-domain fault events')
    elif len({switch.idtag for switch, poles in switches}) != len(switches):
        raise ValueError('Each switch may be specified only once')
    elif any(switch not in driver.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True) or not switch.active
             or (isinstance(switch, Switch) and (not math.isfinite(switch.R) or not math.isfinite(switch.X))) for switch, poles in switches):
        raise ValueError('Pole switching requires active branches and finite switch impedance values')
    elif any(len(poles) != 3 or any(not isinstance(pole, bool) for pole in poles) for switch, poles in switches):
        raise ValueError('Each switch needs three boolean pole states')
    elif any(any(poles) and not all(poles) and (not isinstance(switch, Switch) or switch.reducible
             or abs(complex(switch.R, switch.X)) < 1e-10) for switch, poles in switches):
        raise ValueError('Individual-pole switching requires a non-reduced switch with finite impedance')
    else:
        nc: NumericalCircuit = scenario_numerical_circuit(driver)
        indices: dict[str, int] = {str(identity): index for index, identity in enumerate(nc.passive_branch_data.idtag)}
        for switch, poles in switches:
            index: int | None = indices.get(switch.idtag, None)
            if index is None:
                raise ValueError('Cannot map branch to numerical circuit')
            elif isinstance(switch, Switch):
                nc.passive_branch_data.active[index] = any(poles)
                nc.passive_branch_data.phA[index], nc.passive_branch_data.phB[index], nc.passive_branch_data.phC[index] = poles
                if any(poles) and not all(poles):
                    nc.passive_branch_data.reducible[index] = False
                else:
                    pass
                for phase, closed in enumerate(poles, start=1):
                    if not closed:
                        row: int = 4 * index + phase
                        nc.passive_branch_data.Yff3[row, :] = 0
                        nc.passive_branch_data.Yft3[row, :] = 0
                        nc.passive_branch_data.Ytf3[row, :] = 0
                        nc.passive_branch_data.Ytt3[row, :] = 0
                    else:
                        pass
            else:
                nc.passive_branch_data.active[index] = all(poles)
        return solve_numerical_scenario(driver, nc, True, solve_fault, fault_index)
