# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Prepare the prefault and short-circuit studies used by protection batches."""

from copy import deepcopy
from VeraGridEngine.enumerations import MethodShortCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.study_signature import short_circuit_snapshot_signature


def prepare_protection_short_circuit(driver: ShortCircuitDriver) -> ShortCircuitDriver:
    """Reuse a matching fault study or calculate its power flows and faults.

    :param driver: Existing study or configured study shell for the current grid.
    :return: A short-circuit study for the current circuit snapshot.
    """
    signature: str = short_circuit_snapshot_signature(driver.grid)
    prefault_signature: str = short_circuit_snapshot_signature(driver.grid, include_faults=False)
    active_indices: list[int] = [index for index, fault in enumerate(driver.grid.short_circuit_event) if fault.active]
    methods: set[MethodShortCircuit] = {driver.grid.short_circuit_event[index].method for index in active_indices}
    sequence_valid: bool = (not methods.intersection((MethodShortCircuit.sequences, MethodShortCircuit.sequences_vsc))
                            or (len(driver.results.sequence_prefault_signature) == 1
                                and driver.results.sequence_prefault_signature[0] == prefault_signature))
    phase_valid: bool = (MethodShortCircuit.phases not in methods
                         or (len(driver.results.phase_prefault_signature) == 1
                             and driver.results.phase_prefault_signature[0] == prefault_signature))
    if (sequence_valid and phase_valid and driver.options is not None and driver.pf_options is not None
            and len(driver.results.snapshot_signature) == 1
            and driver.results.snapshot_signature[0] == signature
            and list(driver.results.fault_idtags) == [fault.idtag for fault in driver.grid.short_circuit_event]
            and len(driver.results.fault_solved) == len(driver.grid.short_circuit_event)
            and all(driver.results.fault_solved[index] == 1 for index in active_indices)
            and len(driver.results.bus_fault_study) == 1 and driver.results.bus_fault_study[0] == 1
            and not driver.logger.has_errors()):
        return driver
    elif driver.options is None or driver.pf_options is None:
        raise ValueError('Protection studies require configured power-flow and short-circuit options')
    else:
        pass
    options = deepcopy(driver.pf_options)
    fault_options = deepcopy(driver.options)
    fault_options.mid_line_fault = False
    if MethodShortCircuit.sequences_vsc in methods:
        options.limit_i_vsc = True
    else:
        pass
    power_flow: PowerFlowDriver | None = None
    phase_flow: PowerFlowDriver3Ph | None = None
    preparation_errors: list[str] = list()
    if MethodShortCircuit.sequences in methods or MethodShortCircuit.sequences_vsc in methods:
        try:
            power_flow = PowerFlowDriver(driver.grid, options)
            power_flow.run()
            if not power_flow.results.converged or power_flow.logger.has_errors():
                preparation_errors.append('The prefault power flow failed: ' + str(power_flow.logger))
                power_flow = None
            else:
                pass
        except Exception as error:
            preparation_errors.append('The prefault power flow failed: ' + str(error))
            power_flow = None
    else:
        pass
    if MethodShortCircuit.phases in methods:
        try:
            phase_flow = PowerFlowDriver3Ph(driver.grid, options)
            phase_flow.run()
            if not phase_flow.results.converged or phase_flow.logger.has_errors():
                preparation_errors.append('The three-phase prefault power flow failed: ' + str(phase_flow.logger))
                phase_flow = None
            else:
                pass
        except Exception as error:
            preparation_errors.append('The three-phase prefault power flow failed: ' + str(error))
            phase_flow = None
    else:
        pass
    if power_flow is None and phase_flow is None and preparation_errors:
        raise ValueError('; '.join(preparation_errors))
    else:
        pass
    fault_driver: ShortCircuitDriver = ShortCircuitDriver(
        grid=driver.grid, options=fault_options, pf_options=options,
        pf_results=power_flow.results if power_flow is not None else None,
        pf_results3ph=phase_flow.results if phase_flow is not None else None,
        fault_indices=active_indices)
    fault_driver.run()
    for error in preparation_errors:
        fault_driver.logger.add_error(error)
    return fault_driver


def protection_fault_case(driver: ShortCircuitDriver, fault_index: int) -> ShortCircuitDriver:
    """Isolate a fault when another event in the batch failed to solve.

    :param driver: Prepared batch fault study.
    :param fault_index: Original fault index.
    :return: Study containing a verified result for the requested event.
    """
    if driver.logger.has_errors():
        isolated: ShortCircuitDriver = ShortCircuitDriver(
            grid=driver.grid, options=driver.options, pf_options=driver.pf_options,
            pf_results=driver.pf_results, pf_results3ph=driver.pf_results3ph,
            opf_results=driver.opf_results, fault_indices=[fault_index])
        isolated.run()
        return isolated
    else:
        return driver
