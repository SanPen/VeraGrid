# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end database-defined protection batches and project persistence."""

from pathlib import Path

import numpy as np

from VeraGrid.Session.session import SimulationSession
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.api import save_file
from VeraGridEngine.Devices.Events.short_cirtcuit_event import ShortCircuitEvent
from VeraGridEngine.Devices.Protection.coordination_pair import ProtectionCoordinationPair
from VeraGridEngine.Devices.Protection.sequence_case import (ProtectionSequenceCase, ProtectionDeviceGroup,
                                                              ProtectionGroupMember)
from VeraGridEngine.enumerations import DeviceType, FaultType, MethodShortCircuit, PhasesShortCircuit, ResultTypes
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.veragrid.zip_interface import load_session_driver_objects
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import ProtectionCoordinationDriver, ProtectionCoordinationResults
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver, ProtectionSequenceResults
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions


def test_database_protection_batches_save_and_reload(tmp_path: Path) -> None:
    """Run mixed fault cases, persist groups and retain independent reports.

    :param tmp_path: Temporary project directory.
    :return: None.
    """
    source: Path = Path(__file__).resolve().parents[3] / 'examples/protection/relay_coordination.veragrid'
    grid = FileOpen(str(source)).open()
    for case in list(grid.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)):
        grid.delete_element(case)
    primary = next(item for item in grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
                   if item.name == 'Primary relay')
    group: ProtectionDeviceGroup = ProtectionDeviceGroup(name='Primary only')
    grid.add_element(group)
    member: ProtectionGroupMember = ProtectionGroupMember(group=group, device=primary)
    grid.add_element(member)
    grid.short_circuit_event[1].method = MethodShortCircuit.phases
    grid.short_circuit_event[1].phases = PhasesShortCircuit.a
    permanent: ProtectionSequenceCase = ProtectionSequenceCase(name='Permanent', fault=grid.short_circuit_event[0], group=group)
    temporary: ProtectionSequenceCase = ProtectionSequenceCase(name='Temporary', fault=grid.short_circuit_event[0],
                                                                group=group, temporary_fault=True, clearing_time=0.01)
    phase: ProtectionSequenceCase = ProtectionSequenceCase(name='Phase fault', fault=grid.short_circuit_event[1], group=group)
    invalid_event: ShortCircuitEvent = ShortCircuitEvent(name='Invalid phase selection', device=grid.buses[-1],
                                                          fault_type=FaultType.LG, method=MethodShortCircuit.phases,
                                                          phases=PhasesShortCircuit.abc)
    grid.add_short_circuit_event(invalid_event)
    invalid: ProtectionSequenceCase = ProtectionSequenceCase(name='Invalid phase case', fault=invalid_event, group=group)
    inactive_event: ShortCircuitEvent = ShortCircuitEvent(name='Inactive fault', device=grid.buses[-1], active=False)
    grid.add_short_circuit_event(inactive_event)
    skipped: ProtectionSequenceCase = ProtectionSequenceCase(name='Inactive fault case', fault=inactive_event)
    missing: ProtectionSequenceCase = ProtectionSequenceCase(name='Missing fault')
    disabled: ProtectionSequenceCase = ProtectionSequenceCase(name='Disabled', active=False)
    for case in (permanent, temporary, phase, invalid, skipped, missing, disabled):
        grid.add_element(case)
    assert permanent in grid.get_element_deletion_blockers(grid.short_circuit_event[0])
    assert permanent in grid.get_element_deletion_blockers(grid.short_circuit_event[0].device)
    grid.delete_short_circuit_event(grid.short_circuit_event[0])
    assert permanent.fault in grid.short_circuit_event
    assert member in grid.get_element_deletion_blockers(primary)
    assert permanent in grid.get_element_deletion_blockers(group)
    copy = grid.copy()
    copied_case = copy.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)[0]
    assert copied_case.fault is copy.short_circuit_event[0]
    assert copied_case.group is copy.get_elements_by_type(DeviceType.ProtectionDeviceGroupDevice)[0]
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), PowerFlowOptions(), None, None)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault)
    sequence.run()
    assert sequence.results.case_names.tolist() == ['Permanent', 'Temporary', 'Phase fault', 'Invalid phase case', 'Inactive fault case', 'Missing fault']
    assert sequence.results.case_status.tolist() == ['success', 'success', 'success', 'failed', 'skipped', 'failed']
    assert 'inconsistent' in sequence.results.case_errors[3].lower()
    assert 'short-circuit' in sequence.results.case_errors[5].lower()
    assert sequence.results.case_idtags.tolist() == [permanent.idtag, temporary.idtag, phase.idtag, invalid.idtag, skipped.idtag, missing.idtag]
    assert sequence.results.case_fault_idtags[:3].tolist() == [permanent.fault.idtag, temporary.fault.idtag, phase.fault.idtag]
    assert np.all(sequence.results.case_fault_states[3:] == 0.0)
    assert sequence.results.case_state_valid.tolist() == [1, 1, 1, 0, 0, 0]
    assert sequence.results.case_temporary_fault.tolist() == [0, 1, 0, 0, 0, 0]
    assert any('fault clears' in label for label in sequence.results.labels
               if label.startswith('Temporary'))
    assert all(switch.active and switch.phase_a_closed for switch in grid.switch_devices)
    assert set(sequence.results.switch_idtags) == {primary.breaker.idtag}
    assert set(sequence.results.participant_device_idtags) == {primary.idtag}
    assert sequence.results.participant_case_indices.tolist() == [0, 1, 2, 3]
    invalid_pair: ProtectionCoordinationPair = ProtectionCoordinationPair(name='Missing primary', backup=primary)
    grid.add_element(invalid_pair)
    coordination: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault)
    coordination.run()
    assert coordination.results.case_status.tolist() == ['success', 'success', 'success', 'failed', 'skipped',
                                                        'failed', 'failed', 'failed', 'failed', 'skipped']
    assert len(coordination.results.fault_idtags) == 3
    assert len(set(coordination.results.pair_idtags)) == 1
    assert coordination.results.case_pair_idtags[-1] == invalid_pair.idtag
    assert 'inconsistent' in coordination.results.case_errors[3].lower()
    output: Path = tmp_path / 'protection_batches.veragrid'
    save_file(grid, str(output), drivers_to_save=[sequence.get_save_data(), coordination.get_save_data()])
    opener: FileOpen = FileOpen(str(output))
    restored = opener.open()
    assert not opener.logger.has_errors(), str(opener.logger)
    restored_cases = restored.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)
    restored_group = restored.get_elements_by_type(DeviceType.ProtectionDeviceGroupDevice)[0]
    restored_member = restored.get_elements_by_type(DeviceType.ProtectionGroupMemberDevice)[0]
    assert restored_cases[0].fault is restored.short_circuit_event[0]
    assert restored_cases[0].group is restored_group and restored_member.group is restored_group
    assert restored_member.device.idtag == primary.idtag
    session: SimulationSession = SimulationSession()
    for driver in (sequence, coordination):
        data = load_session_driver_objects(file_name_zip=str(output), session_name=driver.name,
                                           study_name=driver.tpe.value)
        logger = session.register_driver_from_disk_data(restored, driver.tpe.value, data)
        assert not logger.has_errors(), str(logger)
        loaded = session.get_driver(driver.tpe)
        assert loaded.results.case_status.tolist() == driver.results.case_status.tolist()
        assert loaded.results.case_fault_idtags.tolist() == driver.results.case_fault_idtags.tolist()
    loaded_sequence = session.get_driver(sequence.tpe)
    assert loaded_sequence.results.event_case_indices.tolist() == sequence.results.event_case_indices.tolist()
    assert loaded_sequence.results.case_state_valid.tolist() == sequence.results.case_state_valid.tolist()
    assert loaded_sequence.results.case_temporary_fault.tolist() == sequence.results.case_temporary_fault.tolist()
    assert loaded_sequence.results.event_actions.tolist() == sequence.results.event_actions.tolist()
    assert loaded_sequence.results.event_targets.tolist() == sequence.results.event_targets.tolist()
    assert loaded_sequence.results.target_event_indices.tolist() == sequence.results.target_event_indices.tolist()
    assert loaded_sequence.results.target_values.tolist() == sequence.results.target_values.tolist()
    loaded_coordination = session.get_driver(coordination.tpe)
    assert np.array_equal(loaded_coordination.results.values_valid, coordination.results.values_valid)
    assert np.array_equal(loaded_coordination.results.plot_stage_times, coordination.results.plot_stage_times)
    assert np.array_equal(loaded_coordination.results.plot_stage_times_valid, coordination.results.plot_stage_times_valid)
    assert np.array_equal(loaded_coordination.results.plot_voltage_bases, coordination.results.plot_voltage_bases)
    assert np.array_equal(loaded_coordination.results.plot_curve_pair_idtags, coordination.results.plot_curve_pair_idtags)
    assert np.array_equal(loaded_coordination.results.plot_curve_indices, coordination.results.plot_curve_indices)
    assert np.array_equal(loaded_coordination.results.plot_curve_currents, coordination.results.plot_curve_currents)
    assert np.array_equal(loaded_coordination.results.plot_curve_times, coordination.results.plot_curve_times)
    assert loaded_coordination.results.fuse_fault_idtags.tolist() == coordination.results.fuse_fault_idtags.tolist()
    assert loaded_coordination.results.phase_pair_pair_idtags.tolist() == coordination.results.phase_pair_pair_idtags.tolist()
    assert loaded_sequence.results.switch_case_indices.tolist() == sequence.results.switch_case_indices.tolist()
    assert loaded_sequence.results.participant_device_idtags.tolist() == sequence.results.participant_device_idtags.tolist()
    assert loaded_sequence.results.mdl(ResultTypes.ProtectionSequenceCasesReport).data.shape == (6, 5)


def test_protection_batch_reuses_and_refreshes_fault_snapshot() -> None:
    """Reuse current fault results and recompute after an electrical edit.

    :return: None.
    """
    source: Path = Path(__file__).resolve().parents[3] / 'examples/protection/relay_coordination.veragrid'
    grid = FileOpen(str(source)).open()
    shell: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), PowerFlowOptions(), None, None)
    first: ProtectionCoordinationDriver = ProtectionCoordinationDriver(shell)
    first.run()
    assert first.results.case_status.tolist() == ['success', 'success', 'success']
    assert first.short_circuit is not shell
    second: ProtectionCoordinationDriver = ProtectionCoordinationDriver(first.short_circuit)
    second.run()
    assert second.short_circuit is first.short_circuit
    assert np.allclose(second.results.values, first.results.values, equal_nan=True)
    grid.lines[0].R *= 1.5
    third: ProtectionCoordinationDriver = ProtectionCoordinationDriver(first.short_circuit)
    third.run()
    assert third.short_circuit is not first.short_circuit
    assert third.results.case_status.tolist() == ['success', 'success', 'success']
    assert third.short_circuit.results.snapshot_signature[0] != first.short_circuit.results.snapshot_signature[0]


def test_historical_protection_results_restore_missing_values() -> None:
    """Convert historical missing sentinels to zeros with explicit availability.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    logger: Logger = Logger()
    coordination: ProtectionCoordinationResults = ProtectionCoordinationResults(list(), np.array([], dtype=str))
    old_values: np.ndarray = np.array([[0.0, 0.0, 0.0, 0.0, np.nan, 0.0, np.nan, 0.3, np.nan]])
    coordination.parse_saved_data(grid, {'labels': np.array(['old case']), 'values': old_values,
                                         'grading_version': np.array([3])}, logger)
    assert np.isfinite(coordination.values).all()
    assert coordination.values[0, 4] == 0.0 and not coordination.values_valid[0, 4]
    assert coordination.values[0, 5] == 0.0 and coordination.values_valid[0, 5]
    assert not coordination.values_valid[0, 8]
    assert coordination.mdl(ResultTypes.ProtectionCoordinationReport).data[0, -1] == 0.0
    sequence: ProtectionSequenceResults = ProtectionSequenceResults(list())
    sequence.parse_saved_data(grid, {'case_names': np.array(['old case']),
                                     'case_clearing_times': np.array([np.nan]),
                                     'case_fault_states': np.array([[np.nan, np.nan]])}, logger)
    assert sequence.case_clearing_times.tolist() == [0.0]
    assert sequence.case_temporary_fault.tolist() == [0]
    assert sequence.case_fault_states.tolist() == [[0.0, 0.0]]
    assert sequence.case_state_valid.tolist() == [0]
    assert not logger.has_errors(), str(logger)
