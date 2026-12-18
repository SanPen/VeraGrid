# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import numpy as np

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import CxVec, Vec, IntVec
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowResults, PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowResults3Ph
from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
from VeraGridEngine.Simulations.ShortCircuitStudies.NumericalMethods.short_circuit_sequences import (
    short_circuit_ph3,
    short_circuit_unbalanced,
    calc_short_circuit_seq_with_vsc, )
from VeraGridEngine.Simulations.ShortCircuitStudies.NumericalMethods.short_circuit_3p import short_circuit_abc
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_results import ShortCircuitResults
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices import Line, Bus
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Simulations.driver_template import SimulationDriverTemplate
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions
from VeraGridEngine.Simulations.ShortCircuitStudies.study_signature import short_circuit_snapshot_signature
from VeraGridEngine.enumerations import FaultType, SimulationTypes, MethodShortCircuit, PhasesShortCircuit
from VeraGridEngine.Devices.types import BRANCH_TYPES


class ShortCircuitDriver(SimulationDriverTemplate):
    __slots__ = (
        "pf_results",
        "pf_results3ph",
        "pf_options",
        "opf_results",
        "options",
        "fault_indices",
        "numerical_circuit",
    )

    name = 'Short Circuit'
    tpe = SimulationTypes.ShortCircuit_run

    def __init__(self, grid: MultiCircuit,
                 options: ShortCircuitOptions | None,
                 pf_options: PowerFlowOptions | None,
                 pf_results: PowerFlowResults | None,
                 pf_results3ph: PowerFlowResults3Ph | None,
                 opf_results: OptimalPowerFlowResults | None = None,
                 fault_indices: list[int] | None = None,
                 numerical_circuit: NumericalCircuit | None = None):
        """
        ShortCircuitDriver class constructor
        :param grid: MultiCircuit Object
        :param options: ShortCircuitOptions
        :param pf_options: PowerFlowOptions
        :param pf_results: PowerFlowResults
        :param opf_results: OptimalPowerFlowResults
        :param fault_indices: Optional subset of event indices to solve while retaining result identities.
        :param numerical_circuit: Optional event-modified numerical snapshot to solve.
        """
        # assert isinstance(pf_results, PowerFlowResults)
        SimulationDriverTemplate.__init__(self, grid=grid)

        self.pf_results: PowerFlowResults | None = pf_results
        self.pf_results3ph: PowerFlowResults3Ph | None  = pf_results3ph
        self.pf_options: PowerFlowOptions | None = pf_options
        self.opf_results: OptimalPowerFlowResults | None = opf_results
        self.numerical_circuit: NumericalCircuit | None = numerical_circuit

        # Options to use
        self.options: ShortCircuitOptions | None = options
        if fault_indices is None:
            self.fault_indices: list[int] | None = None
        elif (len(set(fault_indices)) != len(fault_indices)
              or any(not isinstance(index, int) or isinstance(index, bool)
                     or index < 0 or index >= len(grid.short_circuit_event) for index in fault_indices)):
            raise ValueError('Fault indices must be distinct valid event indices')
        else:
            self.fault_indices = list(fault_indices)

        # declare an empty results object
        n = grid.get_bus_number()
        self.results: ShortCircuitResults = ShortCircuitResults(
            nsc=grid.get_short_circuit_event_number(),
            n=n,
            m=grid.get_branch_number(add_hvdc=False, add_vsc=False, add_switch=True),
            n_hvdc=grid.get_hvdc_number(),
            n_vsc=grid.get_vsc_number(),
            bus_names=grid.get_bus_names(),
            branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
            hvdc_names=grid.get_hvdc_names(),
            vsc_names=grid.get_vsc_names(),
            sc_names=grid.get_short_circuit_event_names(),
            bus_types=np.ones(n, dtype=int),
            area_names=grid.get_area_names()
        )

        self.logger = Logger()

        self.__cancel__ = False

    def get_steps(self):
        """
        Get time steps list of strings
        """
        return list()

    @staticmethod
    def split_branch(branch: BRANCH_TYPES, fault_position: float, r_fault: float, x_fault: float):
        """
        Split a branch by a given distance
        :param branch: Branch of a circuit
        :param fault_position: per unit distance measured from the "from" bus (0 ~ 1)
        :param r_fault: Fault resistance in p.u.
        :param x_fault: Fault reactance in p.u.
        :return: the two new Branches and the mid short-circuited bus
        """

        assert (0.0 < fault_position < 1.0)

        r = branch.R
        x = branch.X
        g = branch.G
        b = branch.B

        # deactivate the current branch
        branch.active = False

        # Each of the Branches will have the proportional impedance
        # Bus_from           Middle_bus            Bus_To
        # o----------------------o--------------------o
        #   >-------- x -------->|
        #   (x: distance measured in per unit (0~1)

        middle_bus = Bus()

        # set the bus fault impedance
        middle_bus.Zf = complex(r_fault, x_fault)

        br1 = Line(bus_from=branch.bus_from,
                   bus_to=middle_bus,
                   r=r * fault_position,
                   x=x * fault_position,
                   b=b * fault_position)

        br2 = Line(bus_from=middle_bus,
                   bus_to=branch.bus_to,
                   r=r * (1 - fault_position),
                   x=x * (1 - fault_position),
                   b=b * (1 - fault_position))

        return br1, br2, middle_bus

    @staticmethod
    def single_short_circuit_sequences(nc: NumericalCircuit,
                                       Vpf: CxVec,
                                       Zf: complex,
                                       island_bus_index: int,
                                       fault_type: FaultType,
                                       logger: Logger | None = None,
                                       phases: PhasesShortCircuit = PhasesShortCircuit.abc) -> ShortCircuitResults:
        """
        Run a short circuit simulation for a single island
        :param nc: NumericalCircuit
        :param Vpf: Power flow voltage vector applicable to the island
        :param Zf: Short circuit impedance vector applicable to the island
        :param island_bus_index: bus index where the fault happens
        :param fault_type: FaultType
        :param phases: Selected faulted phases.
        :param logger: Logger
        @return: short circuit results
        """
        adm = nc.get_admittance_matrices()
        # compute Zbus
        # is dense, so no need to store it as sparse
        if adm.Ybus.shape[0] > 1:

            if fault_type in (FaultType.LLL, FaultType.LLLG):
                return short_circuit_ph3(nc=nc,
                                         Vpf=Vpf[nc.bus_data.original_idx],
                                         Zf=Zf,
                                         bus_index=island_bus_index,
                                         logger=logger)

            elif fault_type in [FaultType.LG, FaultType.LL, FaultType.LLG]:
                return short_circuit_unbalanced(nc=nc,
                                                Vpf=Vpf[nc.bus_data.original_idx],
                                                Zf=Zf,
                                                bus_index=island_bus_index,
                                                fault_type=fault_type,
                                                logger=logger,
                                                phases=phases)

            else:
                raise Exception('Unknown fault type!')

        # if we get here, no short circuit was done, so declare empty results and exit --------------------------------
        nbus = adm.Ybus.shape[0]
        nbr = nc.nbr

        # voltage, Sf, loading, losses, error, converged, Qpv
        results = ShortCircuitResults(
            nsc=1,  # we are doing just one short circuit for one island
            n=nc.nbus,
            m=nc.nbr,
            n_hvdc=nc.nhvdc,
            n_vsc=nc.nconv,
            bus_names=nc.bus_data.names,
            branch_names=nc.passive_branch_data.names,
            hvdc_names=nc.hvdc_data.names,
            vsc_names=nc.converter_data.names,
            sc_names=np.array(["SC"]),
            bus_types=nc.bus_data.bus_types,
            area_names=None
        )

        results.Sbus1[:, 0] = nc.get_power_injections_pu()
        results.voltage1[:, 0] = np.zeros(nbus, dtype=complex)
        results.Sf1[:, 0] = np.zeros(nbr, dtype=complex)
        results.If1[:, 0] = np.zeros(nbr, dtype=complex)
        results.losses1[:, 0] = np.zeros(nbr, dtype=complex)
        results.SCpower[:, 0] = np.zeros(nbus, dtype=complex)

        return results

    @staticmethod
    def single_short_circuit_phases(nc: NumericalCircuit,
                                    voltage_N: CxVec,
                                    voltage_A: CxVec,
                                    voltage_B: CxVec,
                                    voltage_C: CxVec,
                                    Zf: complex,
                                    island_bus_index: int,
                                    fault_type: FaultType,
                                    phases: PhasesShortCircuit,
                                    Sbus_N: CxVec,
                                    Sbus_A: CxVec,
                                    Sbus_B: CxVec,
                                    Sbus_C: CxVec,
                                    logger: Logger) -> ShortCircuitResults:
        """
        Run a short circuit simulation for a single island
        :param calculation_inputs:
        :param Vpf: Power flow voltage vector applicable to the island
        :param Zf: Short circuit impedance vector applicable to the island
        :param island_bus_index: bus index where the fault happens
        :param fault_type: FaultType
        :param logger: Logger
        @return: short circuit results
        """
        adm = nc.get_admittance_matrices()
        # compute Zbus
        # is dense, so no need to store it as sparse
        if adm.Ybus.shape[0] > 1:

            if fault_type == FaultType.LLL:
                if phases != PhasesShortCircuit.abc:
                    logger.add_error("The selected short-circuit type is inconsistent with the phases involved",
                                     value=fault_type.name)
                    # raise Exception(
                    #     f"The selected short-circuit type is inconsistent with the phases involved: {fault_type.name}
                    #     must include all three phases (abc).")
                else:
                    return short_circuit_abc(nc=nc,
                                             voltage_N=voltage_N,
                                             voltage_A=voltage_A,
                                             voltage_B=voltage_B,
                                             voltage_C=voltage_C,
                                             Zf=Zf,
                                             bus_index=island_bus_index,
                                             fault_type=fault_type,
                                             phases=phases,
                                             Sbus_N=Sbus_N,
                                             Sbus_A=Sbus_A,
                                             Sbus_B=Sbus_B,
                                             Sbus_C=Sbus_C)

            elif fault_type == FaultType.LLLG:
                if phases != PhasesShortCircuit.abc:
                    logger.add_error("The selected short-circuit type is inconsistent with the phases involved",
                                     value=fault_type.name)
                    # raise Exception(
                    #     f"The selected short-circuit type is inconsistent with the phases involved: {fault_type.name}
                    #     must include all three phases (abc).")
                else:
                    return short_circuit_abc(nc=nc,
                                             voltage_N=voltage_N,
                                             voltage_A=voltage_A,
                                             voltage_B=voltage_B,
                                             voltage_C=voltage_C,
                                             Zf=Zf,
                                             bus_index=island_bus_index,
                                             fault_type=fault_type,
                                             phases=phases,
                                             Sbus_N=Sbus_N,
                                             Sbus_A=Sbus_A,
                                             Sbus_B=Sbus_B,
                                             Sbus_C=Sbus_C)

            elif fault_type == FaultType.LL:
                if phases not in (PhasesShortCircuit.ab, PhasesShortCircuit.bc, PhasesShortCircuit.ca):
                    logger.add_error("The selected short-circuit type is inconsistent with the phases involved",
                                     value=fault_type.name)
                    # raise Exception(
                    #     f"The selected short-circuit type is inconsistent with the phases involved: {fault_type.name}
                    #     must be between two valid phases (ab, bc, or ca).")
                else:
                    return short_circuit_abc(nc=nc,
                                             voltage_N=voltage_N,
                                             voltage_A=voltage_A,
                                             voltage_B=voltage_B,
                                             voltage_C=voltage_C,
                                             Zf=Zf,
                                             bus_index=island_bus_index,
                                             fault_type=fault_type,
                                             phases=phases,
                                             Sbus_N=Sbus_N,
                                             Sbus_A=Sbus_A,
                                             Sbus_B=Sbus_B,
                                             Sbus_C=Sbus_C)

            elif fault_type == FaultType.LLG:
                if phases not in (PhasesShortCircuit.ab, PhasesShortCircuit.bc, PhasesShortCircuit.ca):
                    logger.add_error("The selected short-circuit type is inconsistent with the phases involved",
                                     value=fault_type.name)
                    # raise Exception(
                    #     f"The selected short-circuit type is inconsistent with the phases involved: {fault_type.name}
                    #     must be between two valid phases (ab, bc, or ca).")
                else:
                    return short_circuit_abc(nc=nc,
                                             voltage_N=voltage_N,
                                             voltage_A=voltage_A,
                                             voltage_B=voltage_B,
                                             voltage_C=voltage_C,
                                             Zf=Zf,
                                             bus_index=island_bus_index,
                                             fault_type=fault_type,
                                             phases=phases,
                                             Sbus_N=Sbus_N,
                                             Sbus_A=Sbus_A,
                                             Sbus_B=Sbus_B,
                                             Sbus_C=Sbus_C)

            elif fault_type == FaultType.LG:
                if phases not in (PhasesShortCircuit.a, PhasesShortCircuit.b, PhasesShortCircuit.c):
                    # raise Exception(
                    #     f"The selected short-circuit type is inconsistent with the phases involved: {fault_type.name}
                    #     must be on a single valid phase (a, b or c).")
                    logger.add_error("The selected short-circuit type is inconsistent with the phases involved",
                                     value=fault_type.name)
                else:
                    return short_circuit_abc(nc=nc,
                                             voltage_N=voltage_N,
                                             voltage_A=voltage_A,
                                             voltage_B=voltage_B,
                                             voltage_C=voltage_C,
                                             Zf=Zf,
                                             bus_index=island_bus_index,
                                             fault_type=fault_type,
                                             phases=phases,
                                             Sbus_N=Sbus_N,
                                             Sbus_A=Sbus_A,
                                             Sbus_B=Sbus_B,
                                             Sbus_C=Sbus_C)
            else:
                # Short-circuit simulation:
                raise Exception(f'Short-circuit type not recognised {fault_type.value}')

        else:
            pass

        # if we get here, no short circuit was done, so declare empty results and exit --------------------------------
        nbus = nc.bus_data.nbus
        nbr = nc.nbr

        # voltage, Sf, loading, losses, error, converged, Qpv
        results = ShortCircuitResults(
            nsc=1,  # we are doing just one short circuit for one island
            n=nc.nbus,
            m=nc.nbr,
            n_hvdc=nc.nhvdc,
            n_vsc=nc.nconv,
            bus_names=nc.bus_data.names,
            branch_names=nc.passive_branch_data.names,
            hvdc_names=nc.hvdc_data.names,
            vsc_names=nc.converter_data.names,
            sc_names=np.array(["SC"]),
            bus_types=nc.bus_data.bus_types,
            area_names=None
        )

        results.Sbus1[:, 0] = nc.get_power_injections_pu()
        results.voltage1[:, 0] = np.zeros(nbus, dtype=complex)
        results.Sf1[:, 0] = np.zeros(nbr, dtype=complex)
        results.If1[:, 0] = np.zeros(nbr, dtype=complex)
        results.losses1[:, 0] = np.zeros(nbr, dtype=complex)
        results.SCpower[:, 0] = np.zeros(nbus, dtype=complex)

        return results

    @staticmethod
    def single_short_circuit_vsc(nc: NumericalCircuit,
                                 V_pf: CxVec,
                                 S_pf: CxVec,
                                 St_vsc_pf: CxVec,
                                 Pfp_vsc_pf: Vec | None,
                                 Pfn_vsc_pf: Vec | None,
                                 Z_fault: CxVec,
                                 fault_bus: int,
                                 options: PowerFlowOptions,
                                 constz: bool,
                                 logger: Logger):

        adm = nc.get_admittance_matrices()
        # compute Zbus
        # is dense, so no need to store it as sparse
        if adm.Ybus.shape[0] > 1:
            return calc_short_circuit_seq_with_vsc(nc=nc,
                                                   V_pf=V_pf,
                                                   S_pf=S_pf,
                                                   St_vsc_pf=St_vsc_pf,
                                                   Pfp_vsc_pf=Pfp_vsc_pf,
                                                   Pfn_vsc_pf=Pfn_vsc_pf,
                                                   Z_fault=Z_fault,
                                                   fault_bus=fault_bus,
                                                   options=options,
                                                   constz=constz,
                                                   logger=logger)

        # if we get here, no short circuit was done, so declare empty results and exit --------------------------------
        nbus = nc.bus_data.nbus
        nbr = nc.nbr

        # voltage, Sf, loading, losses, error, converged, Qpv
        results = ShortCircuitResults(
            nsc=1,  # we are doing just one short circuit for one island
            n=nc.nbus,
            m=nc.nbr,
            n_hvdc=nc.nhvdc,
            n_vsc=nc.nconv,
            bus_names=nc.bus_data.names,
            branch_names=nc.passive_branch_data.names,
            hvdc_names=nc.hvdc_data.names,
            vsc_names=nc.converter_data.names,
            sc_names=np.array(["SC"]),
            bus_types=nc.bus_data.bus_types,
            area_names=None
        )

        results.Sbus1[:, 0] = nc.get_power_injections_pu()
        results.voltage1[:, 0] = np.zeros(nbus, dtype=complex)
        results.Sf1[:, 0] = np.zeros(nbr, dtype=complex)
        results.If1[:, 0] = np.zeros(nbr, dtype=complex)
        results.losses1[:, 0] = np.zeros(nbr, dtype=complex)
        results.SCpower[:, 0] = np.zeros(nbus, dtype=complex)

        return results

    def run(self):
        """
        Run a power flow for every circuit
        @return:
        """
        self.tic()
        self.report_text("Compiling and configuring...")
        self._is_running = True
        if self.options.mid_line_fault:

            # if there are branch indices where to perform short circuits, modify the grid accordingly

            grid = self.grid.copy()

            sc_bus_index = list()

            # modify the grid by inserting a mid-line short circuit bus
            branch = self.grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[self.options.branch_index]
            br1, br2, middle_bus = self.split_branch(branch=branch,
                                                     fault_position=self.options.branch_fault_locations,
                                                     r_fault=self.options.branch_fault_r,
                                                     x_fault=self.options.branch_fault_x)

            grid.add_line(br1)
            grid.add_line(br2)
            grid.add_bus(middle_bus)
            sc_bus_index.append(len(grid.buses) - 1)

        else:
            grid = self.grid

        # Sequence networks cannot represent a switch with unequal pole states.
        partial_switches: list[str] = [switch.name for switch in grid.switch_devices
                                       if switch.active
                                       and any((switch.phase_a_closed, switch.phase_b_closed, switch.phase_c_closed))
                                       and not all((switch.phase_a_closed, switch.phase_b_closed, switch.phase_c_closed))]
        if (len(partial_switches) > 0
                and any(event.method != MethodShortCircuit.phases for index, event in enumerate(grid.short_circuit_event)
                        if self.fault_indices is None or index in self.fault_indices)):
            self.logger.add_error('Partially open switches require phase-domain faults',
                                  value=', '.join(partial_switches))
            self._is_running = False
            self.toc()
            return
        else:
            pass

        # Compile the grid
        if self.numerical_circuit is None:
            nc = compile_numerical_circuit_at(
            circuit=grid,
            scn_idx=0,
            t_idx=None,
            apply_temperature=self.pf_options.apply_temperature_correction,
            branch_tolerance_mode=self.pf_options.branch_impedance_tolerance_mode,
            opf_results=self.opf_results,
            use_stored_guess=self.pf_options.use_stored_guess,
            control_taps_modules=self.pf_options.control_taps_modules,
            control_taps_phase=self.pf_options.control_taps_phase,
            control_remote_voltage=self.pf_options.control_remote_voltage,
            logger=self.logger,
            fill_three_phase=True,
            )
        else:
            nc = self.numerical_circuit.copy()

        calculation_inputs = nc.split_into_islands(
            ignore_single_node_islands=self.pf_options.ignore_single_node_islands
        )

        results = ShortCircuitResults(
            nsc=grid.get_short_circuit_event_number(),
            n=nc.nbus,
            m=nc.nbr,
            n_hvdc=nc.nhvdc,
            n_vsc=nc.nconv,
            bus_names=nc.bus_data.names,
            branch_names=nc.passive_branch_data.names,
            hvdc_names=nc.hvdc_data.names,
            vsc_names=nc.converter_data.names,
            sc_names=grid.get_short_circuit_event_names(),
            bus_types=nc.bus_data.bus_types,
            area_names=grid.get_area_names()
        )

        # Preserve compiled identities so downstream studies cannot confuse duplicate names.
        results.branch_idtags = nc.passive_branch_data.idtag.copy()
        results.fault_idtags = np.array([event.idtag for event in grid.short_circuit_event], dtype=object)
        results.snapshot_signature = np.array([short_circuit_snapshot_signature(grid)], dtype=object)
        results.bus_fault_study = np.array([int(not self.options.mid_line_fault)], dtype=int)
        if self.pf_results is not None:
            results.sequence_prefault_signature = self.pf_results.snapshot_signature.copy()
        else:
            pass
        if self.pf_results3ph is not None:
            results.phase_prefault_signature = self.pf_results3ph.snapshot_signature.copy()
        else:
            pass

        bus_dict = grid.get_bus_index_dict()

        for k_sc, sc_definition in ((index, event) for index, event in enumerate(grid.short_circuit_event)
                                    if self.fault_indices is None or index in self.fault_indices):

            self.report_text("Running " + sc_definition.name + "...")

            if sc_definition.device is not None:

                bus_idx = bus_dict.get(sc_definition.device, None)

                if bus_idx is not None:
                    if nc.topology_performed:
                        fault_bus_idx = int(nc.get_reduction_bus_mapping()[bus_idx])
                    else:
                        fault_bus_idx = bus_idx

                    fault_impedance: complex = sc_definition.get_fault_impedance()

                    if not np.isfinite(fault_impedance):
                        self.logger.add_error(msg="Short-circuit fault impedance is not finite",
                                              device=sc_definition.name,
                                              value=fault_impedance,
                                              expected_value="Finite fault impedance")
                    else:
                        # A zero-impedance event represents a bolted fault. Regularize
                        # only the calculation input, leaving the event unchanged.
                        if fault_impedance == 0j:
                            fault_impedance = complex(1e-20, 0.0)

                        # Compose the fault admittance
                        n = len(grid.buses)
                        Zf = np.zeros(n, dtype=complex)
                        Zf[fault_bus_idx] = fault_impedance

                        for i, island in enumerate(calculation_inputs):

                            # the options give the bus index counting all the grid, however
                            # for the calculation we need the bus index in the island scheme.
                            # Hence, we need to convert it, and if the global bus index is not
                            # in the island, do not perform any calculation
                            reverse_bus_index = {b: i for i, b in enumerate(island.bus_data.original_idx)}
                            island_bus_index = reverse_bus_index.get(fault_bus_idx, None)

                            if island_bus_index is not None:

                                if sc_definition.method == MethodShortCircuit.sequences:

                                    if self.pf_results is not None:
                                        errors_before: int = self.logger.error_count()
                                        res = self.single_short_circuit_sequences(
                                            nc=island,
                                            Vpf=self.pf_results.voltage,  # will be slices inside
                                            Zf=Zf[island.bus_data.original_idx],
                                            island_bus_index=island_bus_index,
                                            fault_type=sc_definition.fault_type,
                                            logger=self.logger,
                                            phases=sc_definition.phases
                                        )

                                        # merge results
                                        results.apply_from_island(k_sc,
                                                                  res,
                                                                  island.bus_data.original_idx,
                                                                  island.passive_branch_data.original_idx,
                                                                  island.hvdc_data.original_idx,
                                                                  island.converter_data.original_idx)
                                        # A bolted fault can drive every solved voltage to zero,
                                        # but a singular/failed solve must leave fault_solved as 0.
                                        solve_ok: bool = self.logger.error_count() == errors_before
                                        if solve_ok and np.any(np.abs(
                                                self.pf_results.voltage[island.bus_data.original_idx]) > 1e-10):
                                            results.fault_solved[k_sc] = 1
                                        else:
                                            results.fault_solved[k_sc] = 0
                                    else:
                                        self.logger.add_error("Sequence power flow results missing")

                                elif sc_definition.method == MethodShortCircuit.sequences_vsc:

                                    # This converter-limited solver has only a positive-sequence
                                    # fault shunt. Reject unbalanced faults instead of silently
                                    # returning a balanced three-phase result for them.
                                    if sc_definition.fault_type not in (FaultType.LLL, FaultType.LLLG):
                                        self.logger.add_error(
                                            "Converter-limited short circuit supports only balanced three-phase faults",
                                            value=sc_definition.fault_type.name)
                                    elif self.pf_results is not None:
                                        res = self.single_short_circuit_vsc(
                                            nc=island,
                                            V_pf=self.pf_results.voltage[island.bus_data.original_idx],
                                            S_pf=self.pf_results.Sbus[island.bus_data.original_idx],
                                            St_vsc_pf=self.pf_results.St_vsc[island.converter_data.original_idx],
                                            Pfp_vsc_pf=self.pf_results.Pfp_vsc[island.converter_data.original_idx],
                                            Pfn_vsc_pf=self.pf_results.Pfn_vsc[island.converter_data.original_idx],
                                            Z_fault=Zf[island.bus_data.original_idx],
                                            fault_bus=island_bus_index,
                                            options=self.pf_options,
                                            constz=sc_definition.constz,
                                            logger=self.logger
                                        )

                                        # merge results
                                        results.apply_from_island(k_sc,
                                                                  res,
                                                                  island.bus_data.original_idx,
                                                                  island.passive_branch_data.original_idx,
                                                                  island.hvdc_data.original_idx,
                                                                  island.converter_data.original_idx)
                                    else:
                                        self.logger.add_error("Sequence power flow results missing")

                                elif sc_definition.method == MethodShortCircuit.phases:

                                    if self.pf_results3ph is not None:

                                        res = self.single_short_circuit_phases(
                                            nc=island,
                                            voltage_N=self.pf_results3ph.voltage_N[island.bus_data.original_idx],
                                            voltage_A=self.pf_results3ph.voltage_A[island.bus_data.original_idx],
                                            voltage_B=self.pf_results3ph.voltage_B[island.bus_data.original_idx],
                                            voltage_C=self.pf_results3ph.voltage_C[island.bus_data.original_idx],
                                            Zf=Zf[island.bus_data.original_idx],
                                            island_bus_index=island_bus_index,
                                            fault_type=sc_definition.fault_type,
                                            phases=sc_definition.phases,
                                            Sbus_N=self.pf_results3ph.Sbus_N[island.bus_data.original_idx],
                                            Sbus_A=self.pf_results3ph.Sbus_A[island.bus_data.original_idx],
                                            Sbus_B=self.pf_results3ph.Sbus_B[island.bus_data.original_idx],
                                            Sbus_C=self.pf_results3ph.Sbus_C[island.bus_data.original_idx],
                                            logger=self.logger
                                        )

                                        # merge results
                                        results.apply_from_island(k_sc,
                                                                  res,
                                                                  island.bus_data.original_idx,
                                                                  island.passive_branch_data.original_idx,
                                                                  island.hvdc_data.original_idx,
                                                                  island.converter_data.original_idx)
                                        results.fault_solved[k_sc] = int(np.any(np.abs(
                                            self.pf_results3ph.voltage_A[island.bus_data.original_idx]) > 1e-10)
                                            or np.any(np.abs(self.pf_results3ph.voltage_B[
                                                island.bus_data.original_idx]) > 1e-10)
                                            or np.any(np.abs(self.pf_results3ph.voltage_C[
                                                island.bus_data.original_idx]) > 1e-10))
                                    else:
                                        self.logger.add_error("3ph power flow results missing")

                                else:
                                    raise Exception(f"unknown short circuit method: {sc_definition.method}")
                            else:
                                # An independent island keeps its prefault branch currents.
                                branches: IntVec = island.passive_branch_data.original_idx
                                buses: IntVec = island.bus_data.original_idx
                                if sc_definition.method == MethodShortCircuit.sequences and self.pf_results is not None:
                                    results.voltage1[buses, k_sc] = self.pf_results.voltage[buses]
                                    results.Sbus1[buses, k_sc] = self.pf_results.Sbus[buses]
                                    results.Sf1[branches, k_sc] = self.pf_results.Sf[branches]
                                    results.St1[branches, k_sc] = self.pf_results.St[branches]
                                    results.If1[branches, k_sc] = self.pf_results.If[branches]
                                    results.It1[branches, k_sc] = self.pf_results.It[branches]
                                    results.Vbranch1[branches, k_sc] = self.pf_results.Vbranch[branches]
                                    results.loading1[branches, k_sc] = self.pf_results.loading[branches]
                                    results.losses1[branches, k_sc] = self.pf_results.losses[branches]
                                elif sc_definition.method == MethodShortCircuit.phases and self.pf_results3ph is not None:
                                    results.voltageN[buses, k_sc] = self.pf_results3ph.voltage_N[buses]
                                    results.voltageA[buses, k_sc] = self.pf_results3ph.voltage_A[buses]
                                    results.voltageB[buses, k_sc] = self.pf_results3ph.voltage_B[buses]
                                    results.voltageC[buses, k_sc] = self.pf_results3ph.voltage_C[buses]
                                    results.SbusN[buses, k_sc] = self.pf_results3ph.Sbus_N[buses]
                                    results.SbusA[buses, k_sc] = self.pf_results3ph.Sbus_A[buses]
                                    results.SbusB[buses, k_sc] = self.pf_results3ph.Sbus_B[buses]
                                    results.SbusC[buses, k_sc] = self.pf_results3ph.Sbus_C[buses]
                                    results.SfA[branches, k_sc] = self.pf_results3ph.Sf_A[branches]
                                    results.SfB[branches, k_sc] = self.pf_results3ph.Sf_B[branches]
                                    results.SfC[branches, k_sc] = self.pf_results3ph.Sf_C[branches]
                                    results.StA[branches, k_sc] = self.pf_results3ph.St_A[branches]
                                    results.StB[branches, k_sc] = self.pf_results3ph.St_B[branches]
                                    results.StC[branches, k_sc] = self.pf_results3ph.St_C[branches]
                                    results.IfN[branches, k_sc] = self.pf_results3ph.If_N[branches]
                                    results.IfA[branches, k_sc] = self.pf_results3ph.If_A[branches]
                                    results.IfB[branches, k_sc] = self.pf_results3ph.If_B[branches]
                                    results.IfC[branches, k_sc] = self.pf_results3ph.If_C[branches]
                                    results.ItA[branches, k_sc] = self.pf_results3ph.It_A[branches]
                                    results.ItB[branches, k_sc] = self.pf_results3ph.It_B[branches]
                                    results.ItC[branches, k_sc] = self.pf_results3ph.It_C[branches]
                                    results.ItN[branches, k_sc] = self.pf_results3ph.It_N[branches]
                                    results.VbranchA[branches, k_sc] = self.pf_results3ph.Vbranch_A[branches]
                                    results.VbranchB[branches, k_sc] = self.pf_results3ph.Vbranch_B[branches]
                                    results.VbranchC[branches, k_sc] = self.pf_results3ph.Vbranch_C[branches]
                                    results.loadingA[branches, k_sc] = self.pf_results3ph.loading_A[branches]
                                    results.loadingB[branches, k_sc] = self.pf_results3ph.loading_B[branches]
                                    results.loadingC[branches, k_sc] = self.pf_results3ph.loading_C[branches]
                                    results.lossesA[branches, k_sc] = self.pf_results3ph.losses_A[branches]
                                    results.lossesB[branches, k_sc] = self.pf_results3ph.losses_B[branches]
                                    results.lossesC[branches, k_sc] = self.pf_results3ph.losses_C[branches]
                                else:
                                    pass
                else:
                    self.logger.add_error(
                        msg="Device not found",
                        device_class=sc_definition.device.device_type.value,
                        device=sc_definition.device.name
                    )
            else:
                self.logger.add_error(
                    msg="Device not provided",
                    device=sc_definition.name
                )
            self.report_progress2(k_sc, len(grid.short_circuit_event))

        # expand voltages if there was a bus topology reduction
        if nc.topology_performed:
            # results.voltage = nc.propagate_bus_result(results.voltage)
            results.voltage1 = nc.propagate_bus_result(results.voltage1)
            results.voltage0 = nc.propagate_bus_result(results.voltage0)
            results.voltage2 = nc.propagate_bus_result(results.voltage2)
            results.voltageN = nc.propagate_bus_result(results.voltageN)
            results.voltageA = nc.propagate_bus_result(results.voltageA)
            results.voltageB = nc.propagate_bus_result(results.voltageB)
            results.voltageC = nc.propagate_bus_result(results.voltageC)

        self.results = results
        self._is_running = False
        self.toc()
