# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Driver and report for network-aware protection operation sequences."""

import math
import numpy as np
import pandas as pd

from VeraGridEngine.basic_structures import StrVec, Vec, Mat, IntVec, Logger
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.sequence_case import ProtectionSequenceCase, ProtectionGroupMember
from VeraGridEngine.enumerations import DeviceType, ResultTypes, SimulationTypes, StudyResultsType, MethodShortCircuit, LogSeverity
from VeraGridEngine.Simulations.driver_template import SimulationDriverTemplate
from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.Simulations.results_template import ResultsProperty, ResultsTemplate
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ProtectionCoordination.study_preparation import prepare_protection_short_circuit, protection_fault_case
from VeraGridEngine.Simulations.ProtectionCoordination.relay_trip_sequence import (RelayTripEvent,
    RelayTripSequence, simulate_relay_trips, simulate_phase_trips)


class ProtectionSequenceResults(ResultsTemplate):
    """Ordered relay and breaker events from a switching study."""

    __slots__ = ('labels', 'times', 'fault_state', 'switch_names', 'switch_idtags', 'switch_states',
                 'case_names', 'case_idtags', 'case_fault_idtags', 'case_fault_names', 'case_group_idtags', 'case_clearing_times', 'case_status', 'case_errors',
                 'case_fault_states', 'case_state_valid', 'case_temporary_fault', 'event_case_indices', 'event_device_idtags', 'event_switch_idtags', 'event_actions', 'event_targets', 'target_event_indices', 'target_values',
                 'switch_case_indices', 'participant_case_indices', 'participant_device_idtags')
    LOCAL_RESULTS_DECLARATIONS: tuple[ResultsProperty, ...] = (
        ResultsProperty(name='labels', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='times', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='fault_state', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='switch_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='switch_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='switch_states', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='case_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_fault_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_fault_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_group_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_clearing_times', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='case_status', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_errors', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_fault_states', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='case_state_valid', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_temporary_fault', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='target_event_indices', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='target_values', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='event_actions', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='event_targets', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='event_case_indices', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='event_device_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='event_switch_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='switch_case_indices', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='participant_case_indices', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='participant_device_idtags', tpe=StrVec, old_names=list(), expandable=False),
    )

    def __init__(self, events: list[RelayTripEvent], fault_name: str = '') -> None:
        """Create an exportable trace from the sequence events.

        :param events: Ordered events.
        :param fault_name: Simulated fault name.
        :return: None.
        """
        ResultsTemplate.__init__(self, name='Protection operation sequence',
                                 available_results={ResultTypes.SystemResults: [ResultTypes.ProtectionSequenceCasesReport,
                                                                               ResultTypes.ProtectionSequenceReport,
                                                                               ResultTypes.ProtectionSequenceFinalState,
                                                                               ResultTypes.ProtectionSequenceSwitchStates]},
                                 time_array=None, clustering_results=None,
                                 study_results_type=StudyResultsType.ProtectionSequence)
        labels: list[str] = list()
        for event in events:
            if event.relay is None or event.breaker is None:
                labels.append(f'{fault_name} | {event.action.value}')
            else:
                target: str = ', '.join(item.value for item in event.targets)
                suffix: str = f' | {target}' if target else ''
                labels.append(f'{fault_name} | {event.action.value} | {event.relay.name} | {event.breaker.name}{suffix}')
        self.labels: StrVec = np.array(labels, dtype=str)
        self.times: Vec = np.array([event.time for event in events], dtype=float)
        self.event_actions: StrVec = np.array([event.action.value for event in events], dtype=str)
        # Retain the historical combined field only for loading older saved results.
        self.event_targets: StrVec = np.array([], dtype=str)
        self.target_event_indices: IntVec = np.array([index for index, event in enumerate(events) for target in event.targets], dtype=int)
        self.target_values: StrVec = np.array([target.value for event in events for target in event.targets], dtype=str)
        self.fault_state: Vec = np.array([], dtype=float)
        self.switch_names: StrVec = np.array([], dtype=str)
        self.switch_idtags: StrVec = np.array([], dtype=str)
        self.switch_states: Mat = np.empty((0, 0), dtype=float)
        self.case_names: StrVec = np.array([], dtype=str)
        self.case_idtags: StrVec = np.array([], dtype=str)
        self.case_fault_idtags: StrVec = np.array([], dtype=str)
        self.case_fault_names: StrVec = np.array([], dtype=str)
        self.case_group_idtags: StrVec = np.array([], dtype=str)
        self.case_clearing_times: Vec = np.array([], dtype=float)
        self.case_status: StrVec = np.array([], dtype=str)
        self.case_errors: StrVec = np.array([], dtype=str)
        self.case_fault_states: Mat = np.empty((0, 0), dtype=float)
        self.case_state_valid: IntVec = np.array([], dtype=int)
        self.case_temporary_fault: IntVec = np.array([], dtype=int)
        self.event_case_indices: IntVec = np.array([], dtype=int)
        self.event_device_idtags: StrVec = np.array([], dtype=str)
        self.event_switch_idtags: StrVec = np.array([], dtype=str)
        self.switch_case_indices: IntVec = np.array([], dtype=int)
        self.participant_case_indices: IntVec = np.array([], dtype=int)
        self.participant_device_idtags: StrVec = np.array([], dtype=str)

    def parse_saved_data(self, grid: MultiCircuit, data_dict: dict[str, pd.DataFrame | np.ndarray],
                         logger: Logger) -> None:
        """Restore batch results and expose historical single-sequence reports as one case.

        :param grid: Circuit associated with the saved report.
        :param data_dict: Saved result arrays.
        :param logger: Loading diagnostics.
        :return: None.
        """
        ResultsTemplate.parse_saved_data(self, grid=grid, data_dict=data_dict, logger=logger)
        if len(self.case_names) == 0 and (len(self.labels) > 0 or len(self.fault_state) == 2):
            self.case_names = np.array(['Legacy sequence'], dtype=str)
            self.case_idtags = np.array(['legacy'], dtype=str)
            self.case_fault_names = np.array([str(self.labels[0]).split(' | ')[0] if len(self.labels) else ''], dtype=str)
            self.case_fault_idtags = np.array([''], dtype=str)
            self.case_group_idtags = np.array([''], dtype=str)
            self.case_clearing_times = np.zeros(1, dtype=float)
            self.case_temporary_fault = np.zeros(1, dtype=int)
            self.case_status = np.array(['legacy'], dtype=str)
            self.case_errors = np.array(['Historical report; case settings were not saved'], dtype=str)
            self.case_fault_states = (np.asarray(self.fault_state, dtype=float).reshape(1, 2)
                                      if len(self.fault_state) == 2 else np.zeros((1, 2), dtype=float))
            self.case_state_valid = np.array([int(len(self.fault_state) == 2)], dtype=int)
            self.event_case_indices = np.zeros(len(self.labels), dtype=int)
            self.event_device_idtags = np.full(len(self.labels), '', dtype=str)
            self.event_switch_idtags = np.full(len(self.labels), '', dtype=str)
            self.switch_case_indices = np.zeros(len(self.switch_idtags), dtype=int)
        else:
            pass

        # Restore old studies without keeping non-finite sentinels in result arrays.
        if len(self.case_temporary_fault) != len(self.case_clearing_times):
            self.case_temporary_fault = np.isfinite(self.case_clearing_times).astype(int)
        else:
            pass
        self.case_clearing_times = np.where(np.isfinite(self.case_clearing_times), self.case_clearing_times, 0.0)
        if len(self.case_state_valid) != len(self.case_fault_states):
            self.case_state_valid = np.all(np.isfinite(self.case_fault_states), axis=1).astype(int)
        else:
            pass
        self.case_fault_states = np.where(np.isfinite(self.case_fault_states), self.case_fault_states, 0.0)
        self.fault_state = np.where(np.isfinite(self.fault_state), self.fault_state, 0.0)
        self.switch_states = np.where(np.isfinite(self.switch_states), self.switch_states, 0.0)
        self.times = np.where(np.isfinite(self.times), self.times, 0.0)

    def mdl(self, result_type: ResultTypes) -> ResultsTable:
        """Return the ordered event table.

        :param result_type: Requested result type.
        :return: Event time table.
        """
        if result_type == ResultTypes.ProtectionSequenceCasesReport:
            labels: StrVec = np.array([f'{name} ({case_id[:8]}) | {fault} ({fault_id[:8]}) | {status} | {error}'
                                      for name, case_id, fault, fault_id, status, error in
                                      zip(self.case_names, self.case_idtags, self.case_fault_names,
                                          self.case_fault_idtags, self.case_status, self.case_errors)], dtype=str)
            values: Mat = np.column_stack((self.case_state_valid, self.case_fault_states, self.case_temporary_fault, self.case_clearing_times)) if len(labels) else np.empty((0, 5))
            return ResultsTable(data=values, columns=np.array(['Final state known', 'Fault present', 'Fault network may be energized', 'Temporary fault', 'Fault clearing time (s)']),
                                index=labels, title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionSequenceReport:
            return ResultsTable(data=self.times, columns=np.array(['Time (s)']), index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice, units='s')
        elif result_type == ResultTypes.ProtectionSequenceFinalState:
            if len(self.case_names) > 0:
                case_labels: StrVec = np.array([f'{name} ({case_id[:8]}) | {fault}' for name, case_id, fault in
                                                zip(self.case_names, self.case_idtags, self.case_fault_names)], dtype=str)
                return ResultsTable(data=np.column_stack((self.case_state_valid, self.case_fault_states)), columns=np.array(['Final state known', 'Fault present', 'Fault network may be energized']),
                                    index=case_labels, title=result_type.value,
                                    cols_device_type=DeviceType.NoDevice, idx_device_type=DeviceType.NoDevice)
            else:
                pass
            labels: StrVec = (np.array(['Fault present', 'Fault network may be energized'], dtype=str)
                              if len(self.fault_state) == 2 else np.array([], dtype=str))
            return ResultsTable(data=self.fault_state, columns=np.array(['Yes (1) / no (0)']), index=labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionSequenceSwitchStates:
            states: Mat = self.switch_states if self.switch_states.size else np.empty((0, 3), dtype=float)
            return ResultsTable(data=states, columns=np.array(['A closed', 'B closed', 'C closed']),
                                index=self.switch_names, title=result_type.value,
                                cols_device_type=DeviceType.NoDevice,
                                idx_device_type=(DeviceType.NoDevice if len(self.case_names) else DeviceType.SwitchDevice))
        else:
            raise ValueError('Unknown protection sequence result type')


class ProtectionSequenceDriver(SimulationDriverTemplate):
    """Run declared sequence cases, or one explicit case through the legacy API."""

    __slots__ = ('short_circuit', 'relays', 'fault_index', 'sequence', '_fault_clear_time')
    name = 'Protection operation sequence'
    tpe = SimulationTypes.ProtectionSequence_run

    def __init__(self, short_circuit: ShortCircuitDriver, relays: list[OvercurrentRelayDevice | FuseDevice] | None = None,
                 fault_index: int | None = None, fault_clear_time: float | None = None) -> None:
        """Set the source fault study and selected devices.

        :param short_circuit: Completed short-circuit study.
        :param relays: Explicit devices for the legacy single-case API, or None for database cases.
        :param fault_index: Fault index for the legacy API, or None for the database batch.
        :param fault_clear_time: Fault clearing time in seconds, or None for a permanent fault.
        :return: None.
        """
        SimulationDriverTemplate.__init__(self, grid=short_circuit.grid)
        self.short_circuit: ShortCircuitDriver = short_circuit
        self.relays: list[OvercurrentRelayDevice | FuseDevice] = relays if relays is not None else list()
        self.fault_index: int | None = fault_index
        self.fault_clear_time = fault_clear_time
        self.sequence: RelayTripSequence | None = None
        self.results: ProtectionSequenceResults = ProtectionSequenceResults(list())

    @property
    def fault_clear_time(self) -> float | None:
        """Return the configured fault clearing time.

        :return: Seconds from fault inception, or None for a permanent fault.
        """
        return self._fault_clear_time

    @fault_clear_time.setter
    def fault_clear_time(self, value: float | None) -> None:
        """Validate and set the fault clearing time.

        :param value: Nonnegative finite seconds, or None for a permanent fault.
        :return: None.
        """
        if value is None:
            self._fault_clear_time = None
        elif isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._fault_clear_time = float(value)
        else:
            raise ValueError('Fault clearing time must be finite and nonnegative')

    def run(self) -> None:
        """Execute the sequence and publish the trace.

        :return: None.
        """
        if self.fault_index is None:
            self.run_batch()
            return
        else:
            pass
        self.tic()
        self._is_running = True
        try:
            self.report_text('Calculating protection operation sequence...')
            if self.fault_index < 0 or self.fault_index >= len(self.grid.short_circuit_event):
                raise ValueError('Fault index is outside the study')
            elif any(not isinstance(device, (OvercurrentRelayDevice, FuseDevice)) for device in self.relays):
                raise ValueError('The sequence contains an unsupported protection device')
            elif self.grid.short_circuit_event[self.fault_index].method == MethodShortCircuit.phases:
                fuses: list[FuseDevice] = [device for device in self.relays if isinstance(device, FuseDevice)]
                phase_relays: list[OvercurrentRelayDevice] = [device for device in self.relays
                                                             if isinstance(device, OvercurrentRelayDevice)]
                self.sequence = simulate_phase_trips(self.short_circuit, fuses, self.fault_index, phase_relays,
                                                     self.fault_clear_time)
            elif all(isinstance(device, OvercurrentRelayDevice) for device in self.relays):
                relays: list[OvercurrentRelayDevice] = [device for device in self.relays
                                                       if isinstance(device, OvercurrentRelayDevice)]
                self.sequence = simulate_relay_trips(self.short_circuit, relays, self.fault_index, self.fault_clear_time)
            else:
                raise ValueError('Fuse pole sequences require phase-domain faults')
            self.results = ProtectionSequenceResults(self.sequence.events, self.grid.short_circuit_event[self.fault_index].name)
            self.results.fault_state = np.array([self.sequence.fault_active, self.sequence.fault_energized], dtype=float)
            selected_switches: set[str] = {relay.breaker.idtag for relay in self.relays if relay.breaker is not None}
            switches = [branch for branch in self.sequence.source_grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)
                        if branch.idtag in selected_switches]
            self.results.switch_names = np.array([f'{switch.name} ({switch.idtag})' for switch in switches], dtype=str)
            self.results.switch_idtags = np.array([switch.idtag for switch in switches], dtype=str)
            numerical = self.sequence.final_numerical_circuit
            indices: dict[str, int] = ({str(identity): index for index, identity in enumerate(numerical.passive_branch_data.idtag)}
                                       if numerical is not None else dict())
            states: list[list[bool]] = list()
            for switch in switches:
                index: int | None = indices.get(switch.idtag, None)
                if numerical is not None and index is not None:
                    active: bool = bool(numerical.passive_branch_data.active[index])
                    if isinstance(switch, Switch):
                        states.append([active and numerical.passive_branch_data.phA[index],
                                       active and numerical.passive_branch_data.phB[index],
                                       active and numerical.passive_branch_data.phC[index]])
                    else:
                        states.append([active, active, active])
                elif isinstance(switch, Switch):
                    states.append([switch.active and switch.phase_a_closed, switch.active and switch.phase_b_closed,
                                   switch.active and switch.phase_c_closed])
                else:
                    states.append([switch.active, switch.active, switch.active])
            self.results.switch_states = np.array(states, dtype=float).reshape(-1, 3)
        finally:
            self._is_running = False
            self.toc()

    def run_batch(self) -> None:
        """Run every enabled database case independently and retain all results.

        :return: None.
        """
        self.tic()
        self._is_running = True
        cases: list[ProtectionSequenceCase] = self.grid.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)
        members: list[ProtectionGroupMember] = self.grid.get_elements_by_type(DeviceType.ProtectionGroupMemberDevice)
        active_count: int = sum(1 for case in cases if case.active)
        all_devices: list[OvercurrentRelayDevice | FuseDevice] = list()
        for device_type in (DeviceType.OvercurrentRelayDevice, DeviceType.RecloserDevice, DeviceType.FuseDevice):
            all_devices.extend(self.grid.get_elements_by_type(device_type))
        names: list[str] = list()
        ids: list[str] = list()
        fault_ids: list[str] = list()
        fault_names: list[str] = list()
        group_ids: list[str] = list()
        participant_indices: list[int] = list()
        participant_ids: list[str] = list()
        clearing_times: list[float] = list()
        temporary_faults: list[int] = list()
        statuses: list[str] = list()
        errors: list[str] = list()
        states: list[list[float]] = list()
        labels: list[str] = list()
        times: list[float] = list()
        event_indices: list[int] = list()
        target_event_indices: list[int] = list()
        target_values: list[str] = list()
        event_actions: list[str] = list()
        event_devices: list[str] = list()
        event_switches: list[str] = list()
        switch_names: list[str] = list()
        switch_ids: list[str] = list()
        switch_states: list[list[float]] = list()
        switch_indices: list[int] = list()
        fault_cache: dict[int, ShortCircuitDriver] = dict()
        try:
            try:
                preparation_error: str = ''
                if any(case.active and case.fault is not None and case.fault.active for case in cases):
                    self.report_text('Preparing short-circuit results for protection sequences...')
                    self.short_circuit = prepare_protection_short_circuit(self.short_circuit)
                else:
                    pass
            except Exception as error:
                preparation_error = str(error)
            for case in cases:
                if not case.active:
                    pass
                else:
                    case_index: int = len(names)
                    names.append(case.name)
                    ids.append(case.idtag)
                    fault_ids.append(case.fault.idtag if case.fault is not None else '')
                    fault_names.append(case.fault.name if case.fault is not None else '')
                    group_ids.append(case.group.idtag if case.group is not None else '')
                    clearing_times.append(case.clearing_time if case.temporary_fault else 0.0)
                    temporary_faults.append(int(case.temporary_fault))
                    state: list[float] = [0.0, 0.0]
                    status: str = 'failed'
                    error_text: str = ''
                    fault_driver: ShortCircuitDriver | None = None
                    self.report_text('Calculating protection sequence: ' + case.name)
                    if self.is_cancel():
                        status = 'cancelled'
                    else:
                        try:
                            if case.fault is None or case.fault not in self.grid.short_circuit_event:
                                raise ValueError('Select a short-circuit event belonging to this circuit')
                            elif not case.fault.active:
                                status = 'skipped'
                                error_text = 'Short-circuit event is inactive'
                            elif preparation_error:
                                raise ValueError(preparation_error)
                            else:
                                if case.group is None:
                                    selected: list[OvercurrentRelayDevice | FuseDevice] = [device for device in all_devices if device.active]
                                elif case.group not in self.grid.get_elements_by_type(DeviceType.ProtectionDeviceGroupDevice):
                                    raise ValueError('Protection group does not belong to this circuit')
                                else:
                                    group_members: list[ProtectionGroupMember] = [member for member in members if member.group is case.group and member.active]
                                    if any(member.device not in all_devices for member in group_members):
                                        raise ValueError('Protection group has an invalid device')
                                    else:
                                        selected = [member.device for member in group_members if member.device.active]
                                if not selected or len({device.idtag for device in selected}) != len(selected):
                                    raise ValueError('Select at least one distinct active protection device')
                                else:
                                    fault_index: int = self.grid.short_circuit_event.index(case.fault)
                                    for device in selected:
                                        participant_indices.append(case_index)
                                        participant_ids.append(device.idtag)
                                    fault_driver = fault_cache.get(fault_index, None)
                                    if fault_driver is None:
                                        fault_driver = protection_fault_case(self.short_circuit, fault_index)
                                        fault_cache[fault_index] = fault_driver
                                    else:
                                        pass
                                    child: ProtectionSequenceDriver = ProtectionSequenceDriver(
                                        fault_driver, selected, fault_index,
                                        case.clearing_time if case.temporary_fault else None)
                                    child.run()
                                    if child.sequence is None:
                                        raise ValueError('Sequence did not produce a result')
                                    else:
                                        status = 'success'
                                        state = child.results.fault_state.tolist()
                                        for event, label in zip(child.sequence.events, child.results.labels):
                                            labels.append(f'{case.name} ({case.idtag[:8]}) | {label}')
                                            times.append(event.time)
                                            event_indices.append(case_index)
                                            for target in event.targets:
                                                target_event_indices.append(len(event_indices) - 1)
                                                target_values.append(target.value)
                                            event_actions.append(event.action.value)
                                            event_devices.append(event.relay.idtag if event.relay is not None else '')
                                            event_switches.append(event.breaker.idtag if event.breaker is not None else '')
                                        for switch_index, switch_id in enumerate(child.results.switch_idtags):
                                            switch_names.append(f'{case.name} ({case.idtag[:8]}) | {child.results.switch_names[switch_index]}')
                                            switch_ids.append(switch_id)
                                            switch_states.append(child.results.switch_states[switch_index].tolist())
                                            switch_indices.append(case_index)
                        except Exception as error:
                            error_text = str(error)
                            if fault_driver is not None and fault_driver.logger.has_errors():
                                details: str = '; '.join(entry.msg for entry in fault_driver.logger.entries
                                                         if entry.severity == LogSeverity.Error)
                                error_text = f'{error_text}: {details}'
                            else:
                                pass
                            self.logger.add_error('Cannot evaluate protection sequence', device=case.name, value=error_text)
                    statuses.append(status)
                    errors.append(error_text)
                    states.append(state)
                    self.report_progress2(case_index, max(1, active_count))
            result: ProtectionSequenceResults = ProtectionSequenceResults(list())
            result.case_names = np.array(names, dtype=str)
            result.case_idtags = np.array(ids, dtype=str)
            result.case_fault_idtags = np.array(fault_ids, dtype=str)
            result.case_fault_names = np.array(fault_names, dtype=str)
            result.case_group_idtags = np.array(group_ids, dtype=str)
            result.case_clearing_times = np.array(clearing_times, dtype=float)
            result.case_temporary_fault = np.array(temporary_faults, dtype=int)
            result.case_state_valid = np.array([int(status == 'success') for status in statuses], dtype=int)
            result.case_status = np.array(statuses, dtype=str)
            result.case_errors = np.array(errors, dtype=str)
            result.case_fault_states = np.array(states, dtype=float).reshape(-1, 2)
            result.labels = np.array(labels, dtype=str)
            result.times = np.array(times, dtype=float)
            result.target_event_indices = np.array(target_event_indices, dtype=int)
            result.target_values = np.array(target_values, dtype=str)
            result.event_actions = np.array(event_actions, dtype=str)
            result.event_case_indices = np.array(event_indices, dtype=int)
            result.event_device_idtags = np.array(event_devices, dtype=str)
            result.event_switch_idtags = np.array(event_switches, dtype=str)
            result.switch_names = np.array(switch_names, dtype=str)
            result.switch_idtags = np.array(switch_ids, dtype=str)
            result.switch_states = np.array(switch_states, dtype=float).reshape(-1, 3)
            result.switch_case_indices = np.array(switch_indices, dtype=int)
            result.participant_case_indices = np.array(participant_indices, dtype=int)
            result.participant_device_idtags = np.array(participant_ids, dtype=str)
            self.results = result
        finally:
            self._is_running = False
            self.toc()
