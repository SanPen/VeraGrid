# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Batch coordination of configured relays across short-circuit events."""

import math
from uuid import uuid4
import numpy as np
import pandas as pd

from VeraGridEngine.basic_structures import Logger, Mat, StrVec, IntVec, Vec
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.enumerations import DeviceType, SimulationTypes, StudyResultsType, ResultTypes, LogSeverity
from VeraGridEngine.Simulations.driver_template import SimulationDriverTemplate
from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.Simulations.results_template import ResultsTemplate, ResultsProperty
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ProtectionCoordination.study_preparation import prepare_protection_short_circuit, protection_fault_case
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (
    RelayFaultResult, FuseFaultResult, evaluate_device_fault, evaluate_fuse_fault, coordination_margin,
    coordination_primary_clearing_time, coordination_backup_operating_time,
)
from VeraGridEngine.Simulations.ProtectionCoordination.time_current_characteristics import coordination_characteristics, characteristic_currents


class CoordinationPair:
    """A primary, backup, and minimum margin after primary fault clearing."""

    __slots__ = ('primary', 'backup', 'minimum_margin', 'idtag')

    def __init__(self, primary: OvercurrentRelayDevice | FuseDevice, backup: OvercurrentRelayDevice | FuseDevice,
                 minimum_margin: float, idtag: str = '') -> None:
        """Set the devices and required time margin.

        :param primary: Primary relay.
        :param backup: Backup relay.
        :param minimum_margin: Required clearing-time margin in seconds.
        :param idtag: Persistent coordination pair identifier, if available.
        :return: None.
        """
        if primary is backup or not math.isfinite(minimum_margin) or minimum_margin < 0.0:
            raise ValueError('A pair needs distinct relays and a finite nonnegative margin')
        else:
            self.primary: OvercurrentRelayDevice | FuseDevice = primary
            self.backup: OvercurrentRelayDevice | FuseDevice = backup
            self.minimum_margin: float = minimum_margin
            self.idtag: str = idtag if idtag else uuid4().hex


class CoordinationResult:
    """One pair's result for one fault, including unoperated relays."""

    __slots__ = ('fault_index', 'pair', 'primary', 'backup', 'primary_grading_clearing_time',
                 'backup_grading_operating_time', 'phase_margins', 'margin', 'coordinated')

    def __init__(self, fault_index: int, pair: CoordinationPair, primary: RelayFaultResult,
                 backup: RelayFaultResult) -> None:
        """Compute the margin only when the required operations are available.

        Fuses monitoring the same branch terminal are compared phase by phase.
        Unequal pole pickups leave the aggregate margin indeterminate.

        :param fault_index: Index of the simulated fault.
        :param pair: Primary and backup definition.
        :param primary: Primary relay result.
        :param backup: Backup relay result.
        :return: None.
        """
        self.fault_index: int = fault_index
        self.pair: CoordinationPair = pair
        self.primary: RelayFaultResult = primary
        self.backup: RelayFaultResult = backup
        self.primary_grading_clearing_time: float | None = coordination_primary_clearing_time(primary)
        self.backup_grading_operating_time: float | None = coordination_backup_operating_time(backup)
        self.phase_margins: tuple[float | None, ...] | None = None
        self.margin: float | None = coordination_margin(primary, backup)
        if (isinstance(pair.primary, FuseDevice) and isinstance(pair.backup, FuseDevice)
                and isinstance(primary, FuseFaultResult) and isinstance(backup, FuseFaultResult)
                and pair.primary.device is pair.backup.device and pair.primary.terminal_to == pair.backup.terminal_to):
            margins: list[float | None] = list()
            mismatch: bool = False
            for primary_time, backup_time in zip(primary.clearing_times, backup.melting_times):
                if primary_time is not None and backup_time is not None:
                    margins.append(backup_time - primary_time)
                elif primary_time is None and backup_time is None:
                    margins.append(None)
                else:
                    margins.append(None)
                    mismatch = True
            self.phase_margins = tuple(margins)
            available: list[tuple[float, int]] = [(margin, index) for index, margin in enumerate(margins)
                                                   if margin is not None]
            if mismatch or not available:
                self.margin = None
            else:
                limiting_phase: int
                self.margin, limiting_phase = min(available)
                self.primary_grading_clearing_time = primary.clearing_times[limiting_phase]
                self.backup_grading_operating_time = backup.melting_times[limiting_phase]
        else:
            pass
        self.coordinated: bool | None = (None if self.margin is None else self.margin >= pair.minimum_margin)


class ProtectionCoordinationResults(ResultsTemplate):
    """Tabular coordination results for the standard VeraGrid results interface."""

    __slots__ = ('labels', 'values', 'fuse_labels', 'fuse_values', 'negative_values', 'voltage_values', 'power_values', 'negative_voltage_values', 'directional_values', 'distance_values', 'distance_zone_values', 'grading_version',
                 'phase_pair_labels', 'phase_pair_values', 'fault_idtags', 'pair_idtags', 'primary_device_idtags', 'backup_device_idtags',
                 'fuse_fault_idtags', 'fuse_device_idtags', 'phase_pair_fault_idtags', 'phase_pair_pair_idtags',
                 'case_labels', 'case_fault_idtags', 'case_pair_idtags', 'case_status', 'case_errors',
                 'plot_stage_times', 'plot_stage_times_valid', 'plot_voltage_bases',
                 'plot_curve_pair_idtags', 'plot_curve_names', 'plot_curve_primary', 'plot_curve_voltages',
                 'plot_curve_indices', 'plot_curve_currents', 'plot_curve_times',
                 'values_valid', 'negative_values_valid', 'voltage_values_valid', 'power_values_valid', 'negative_voltage_values_valid', 'directional_values_valid', 'distance_values_valid', 'distance_zone_values_valid', 'fuse_values_valid', 'phase_pair_values_valid')
    LOCAL_RESULTS_DECLARATIONS: tuple[ResultsProperty, ...] = (
        ResultsProperty(name='labels', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='fault_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='pair_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='primary_device_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='backup_device_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_labels', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_fault_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_pair_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_status', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='case_errors', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_pair_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_primary', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_voltages', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_indices', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_currents', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_curve_times', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='plot_stage_times', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='plot_stage_times_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='plot_voltage_bases', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='negative_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='voltage_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='power_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='negative_voltage_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='directional_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='distance_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='distance_zone_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='fuse_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='phase_pair_values_valid', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='fuse_labels', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='fuse_fault_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='fuse_device_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='phase_pair_fault_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='phase_pair_pair_idtags', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='fuse_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='negative_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='voltage_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='power_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='negative_voltage_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='directional_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='distance_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='distance_zone_values', tpe=Mat, old_names=list(), expandable=False),
        ResultsProperty(name='grading_version', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='phase_pair_labels', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='phase_pair_values', tpe=Mat, old_names=list(), expandable=False),
    )

    def __init__(self, rows: list[CoordinationResult], fault_names: StrVec,
                 fault_ids: StrVec | None = None) -> None:
        """Build one numeric table row for each evaluated fault and pair.

        :param rows: Evaluated pairs.
        :param fault_names: Names of short-circuit events.
        :param fault_ids: Stable identifiers for short-circuit events.
        :return: None.
        """
        ResultsTemplate.__init__(self, name='Protection coordination',
                                 available_results={ResultTypes.SystemResults: [ResultTypes.ProtectionCoordinationCasesReport,
                                                                               ResultTypes.ProtectionCoordinationReport,
                                                                               ResultTypes.ProtectionFusePhaseReport,
                                                                               ResultTypes.ProtectionFusePairReport,
                                                                               ResultTypes.ProtectionNegativeSequenceReport,
                                                                               ResultTypes.ProtectionVoltageReport,
                                                                               ResultTypes.ProtectionPowerReport,
                                                                               ResultTypes.ProtectionNegativeVoltageReport,
                                                                               ResultTypes.ProtectionDirectionalReport,
                                                                               ResultTypes.ProtectionDistanceReport,
                                                                               ResultTypes.ProtectionDistanceZonesReport,
                                                                               ResultTypes.ProtectionSensitivityReport]},
                                 time_array=None, clustering_results=None,
                                 study_results_type=StudyResultsType.ProtectionCoordination)
        self.fault_idtags: StrVec = np.array([], dtype=str)
        self.pair_idtags: StrVec = np.array([row.pair.idtag for row in rows], dtype=str)
        self.primary_device_idtags: StrVec = np.array([row.pair.primary.idtag for row in rows], dtype=str)
        self.backup_device_idtags: StrVec = np.array([row.pair.backup.idtag for row in rows], dtype=str)
        self.case_labels: StrVec = np.array([], dtype=str)
        self.case_fault_idtags: StrVec = np.array([], dtype=str)
        self.case_pair_idtags: StrVec = np.array([], dtype=str)
        self.case_status: StrVec = np.array([], dtype=str)
        self.case_errors: StrVec = np.array([], dtype=str)
        self.labels: StrVec = np.array([f'{fault_names[row.fault_index]} | {row.pair.primary.name} | {row.pair.backup.name}'
                                        for row in rows], dtype=str)
        self.grading_version: IntVec = np.array([3], dtype=int)
        # Availability arrays distinguish an unavailable quantity from an actual zero.
        self.values: Mat = np.zeros((len(rows), 9), dtype=float)
        self.values_valid: Mat = np.zeros((len(rows), 9), dtype=bool)
        self.negative_values: Mat = np.zeros((len(rows), 4), dtype=float)
        self.negative_values_valid: Mat = np.zeros((len(rows), 4), dtype=bool)
        self.voltage_values: Mat = np.zeros((len(rows), 8), dtype=float)
        self.voltage_values_valid: Mat = np.zeros((len(rows), 8), dtype=bool)
        self.power_values: Mat = np.zeros((len(rows), 4), dtype=float)
        self.power_values_valid: Mat = np.zeros((len(rows), 4), dtype=bool)
        self.negative_voltage_values: Mat = np.zeros((len(rows), 4), dtype=float)
        self.negative_voltage_values_valid: Mat = np.zeros((len(rows), 4), dtype=bool)
        self.directional_values: Mat = np.zeros((len(rows), 12), dtype=float)
        self.directional_values_valid: Mat = np.zeros((len(rows), 12), dtype=bool)
        self.distance_values: Mat = np.zeros((len(rows), 36), dtype=float)
        self.distance_values_valid: Mat = np.zeros((len(rows), 36), dtype=bool)
        self.distance_zone_values: Mat = np.zeros((len(rows), 36), dtype=float)
        self.distance_zone_values_valid: Mat = np.zeros((len(rows), 36), dtype=bool)
        # Keep the sampled study characteristics once per pair so later edits cannot change saved results.
        curve_pairs: list[str] = list()
        curve_names: list[str] = list()
        curve_primary: list[int] = list()
        curve_voltages: list[float] = list()
        curve_indices: list[int] = list()
        curve_currents: list[float] = list()
        curve_times: list[float] = list()
        sampled_pairs: set[str] = set()
        for row in rows:
            if row.pair.idtag not in sampled_pairs:
                sampled_pairs.add(row.pair.idtag)
                try:
                    reference, characteristics = coordination_characteristics(row.pair.primary, row.pair.backup)
                    currents: np.ndarray = characteristic_currents(characteristics)
                    for characteristic in characteristics:
                        sampled_currents: list[float] = list()
                        sampled_times: list[float] = list()
                        for current in currents:
                            time: float | None = characteristic.operating_time(float(current))
                            if time is not None and np.isfinite(time) and time > 0.0:
                                sampled_currents.append(float(current))
                                sampled_times.append(time)
                            else:
                                pass
                        if sampled_currents:
                            curve_index: int = len(curve_names)
                            curve_pairs.append(row.pair.idtag)
                            curve_names.append(characteristic.label)
                            curve_primary.append(int(characteristic.primary))
                            curve_voltages.append(reference)
                            curve_indices.extend([curve_index] * len(sampled_currents))
                            curve_currents.extend(sampled_currents)
                            curve_times.extend(sampled_times)
                        else:
                            pass
                except ValueError:
                    # Voltage-only pairs have no current characteristic to record.
                    pass
            else:
                pass
        self.plot_curve_pair_idtags: StrVec = np.array(curve_pairs, dtype=str)
        self.plot_curve_names: StrVec = np.array(curve_names, dtype=str)
        self.plot_curve_primary: IntVec = np.array(curve_primary, dtype=int)
        self.plot_curve_voltages: Vec = np.array(curve_voltages, dtype=float)
        self.plot_curve_indices: IntVec = np.array(curve_indices, dtype=int)
        self.plot_curve_currents: Vec = np.array(curve_currents, dtype=float)
        self.plot_curve_times: Vec = np.array(curve_times, dtype=float)
        # Store per-stage fault points and terminal voltage bases for later plots.
        self.plot_stage_times: Mat = np.zeros((len(rows), 6), dtype=float)
        self.plot_stage_times_valid: Mat = np.zeros((len(rows), 6), dtype=bool)
        self.plot_voltage_bases: Mat = np.zeros((len(rows), 2), dtype=float)
        for index, row in enumerate(rows):
            for offset, (device, result) in enumerate(((row.pair.primary, row.primary), (row.pair.backup, row.backup))):
                if isinstance(device.device, BranchParent):
                    bus = device.device.bus_to if device.terminal_to else device.device.bus_from
                    if bus is not None and np.isfinite(bus.Vnom) and bus.Vnom > 0.0:
                        self.plot_voltage_bases[index, offset] = bus.Vnom
                    else:
                        pass
                else:
                    pass
                if not isinstance(device, FuseDevice):
                    for stage, operating_time in enumerate((result.phase_time, result.ground_time, result.negative_time)):
                        if operating_time is not None and np.isfinite(operating_time):
                            total_time: float = operating_time + (device.breaker_time if offset == 0 else 0.0)
                            if total_time > 0.0:
                                self.plot_stage_times[index, offset * 3 + stage] = total_time
                                self.plot_stage_times_valid[index, offset * 3 + stage] = True
                            else:
                                pass
                        else:
                            pass
                else:
                    pass
            for offset, result in enumerate((row.primary, row.backup)):
                for zone_index, times in enumerate((result.distance_times, result.distance_zone2_times,
                                                     result.distance_zone3_times)):
                    for loop, operating_time in enumerate(times):
                        if operating_time is not None:
                            self.distance_zone_values[index, offset * 18 + zone_index * 6 + loop] = operating_time
                            self.distance_zone_values_valid[index, offset * 18 + zone_index * 6 + loop] = True
                        else:
                            pass
                for loop, impedance in enumerate(result.distance_impedances):
                    if impedance is not None:
                        self.distance_values[index, offset * 18 + loop * 3] = impedance.real
                        self.distance_values_valid[index, offset * 18 + loop * 3] = True
                        self.distance_values[index, offset * 18 + loop * 3 + 1] = impedance.imag
                        self.distance_values_valid[index, offset * 18 + loop * 3 + 1] = True
                    else:
                        pass
                    loop_time: float | None = result.distance_times[loop]
                    if loop_time is not None:
                        self.distance_values[index, offset * 18 + loop * 3 + 2] = loop_time
                        self.distance_values_valid[index, offset * 18 + loop * 3 + 2] = True
                    else:
                        pass
                for phase, current in enumerate(result.directional_currents_a):
                    self.directional_values[index, offset * 6 + phase * 2] = current
                    self.directional_values_valid[index, offset * 6 + phase * 2] = True
                    phase_time: float | None = result.directional_times[phase]
                    if phase_time is not None:
                        self.directional_values[index, offset * 6 + phase * 2 + 1] = phase_time
                        self.directional_values_valid[index, offset * 6 + phase * 2 + 1] = True
                    else:
                        pass
                if result.negative_voltage_pu is not None:
                    self.negative_voltage_values[index, offset * 2] = result.negative_voltage_pu
                    self.negative_voltage_values_valid[index, offset * 2] = True
                else:
                    pass
                if result.negative_voltage_time is not None:
                    self.negative_voltage_values[index, offset * 2 + 1] = result.negative_voltage_time
                    self.negative_voltage_values_valid[index, offset * 2 + 1] = True
                else:
                    pass
                if result.active_power_kw is not None:
                    self.power_values[index, offset * 2] = result.active_power_kw
                    self.power_values_valid[index, offset * 2] = True
                else:
                    pass
                if result.reverse_power_time is not None:
                    self.power_values[index, offset * 2 + 1] = result.reverse_power_time
                    self.power_values_valid[index, offset * 2 + 1] = True
                else:
                    pass
                voltage_results: tuple[float | None, ...] = (result.minimum_voltage_pu, result.maximum_voltage_pu,
                                                               result.undervoltage_time, result.overvoltage_time)
                for column, value in enumerate(voltage_results):
                    if value is not None:
                        self.voltage_values[index, offset * 4 + column] = value
                        self.voltage_values_valid[index, offset * 4 + column] = True
                    else:
                        pass
            self.values[index, 0] = row.primary.phase_current_a
            self.values_valid[index, 0] = row.primary.current_available
            self.values[index, 1] = row.primary.ground_current_a
            self.values_valid[index, 1] = row.primary.current_available
            self.values[index, 2] = row.backup.phase_current_a
            self.values_valid[index, 2] = row.backup.current_available
            self.values[index, 3] = row.backup.ground_current_a
            self.values_valid[index, 3] = row.backup.current_available
            primary_clearing: float | None = row.primary_grading_clearing_time
            self.values[index, 4] = 0.0 if primary_clearing is None else primary_clearing
            self.values_valid[index, 4] = primary_clearing is not None
            backup_time: float | None = row.backup_grading_operating_time
            self.values[index, 5] = 0.0 if backup_time is None else backup_time
            self.values_valid[index, 5] = backup_time is not None
            self.values[index, 6] = 0.0 if row.margin is None else row.margin
            self.values_valid[index, 6] = row.margin is not None
            self.values[index, 7] = row.pair.minimum_margin
            self.values_valid[index, 7] = True
            self.values[index, 8] = 0.0 if row.coordinated is None else float(row.coordinated)
            self.values_valid[index, 8] = row.coordinated is not None
            if not isinstance(row.pair.primary, FuseDevice):
                self.negative_values[index, 0] = row.primary.negative_current_a
                self.negative_values_valid[index, 0] = row.primary.current_available
                if row.primary.negative_time is not None:
                    self.negative_values[index, 1] = row.primary.negative_time
                    self.negative_values_valid[index, 1] = True
                else:
                    pass
            else:
                pass
            if not isinstance(row.pair.backup, FuseDevice):
                self.negative_values[index, 2] = row.backup.negative_current_a
                self.negative_values_valid[index, 2] = row.backup.current_available
                if row.backup.negative_time is not None:
                    self.negative_values[index, 3] = row.backup.negative_time
                    self.negative_values_valid[index, 3] = True
                else:
                    pass
            else:
                pass
        # A fuse may appear in many pairs; show its phase predictions only once per fault.
        fuse_rows: list[tuple[int, FuseDevice, FuseFaultResult]] = list()
        seen: set[tuple[int, str]] = set()
        for row in rows:
            for device, result in ((row.pair.primary, row.primary), (row.pair.backup, row.backup)):
                if isinstance(device, FuseDevice) and isinstance(result, FuseFaultResult):
                    key: tuple[int, str] = (row.fault_index, device.idtag)
                    if key not in seen:
                        seen.add(key)
                        fuse_rows.append((row.fault_index, device, result))
                    else:
                        pass
                else:
                    pass
        self.fuse_labels: StrVec = np.array([f'{fault_names[index]} | {device.name}'
                                             for index, device, result in fuse_rows], dtype=str)
        self.fuse_fault_idtags: StrVec = np.array([fault_ids[index] for index, device, result in fuse_rows], dtype=str) if fault_ids is not None else np.array([], dtype=str)
        self.fuse_device_idtags: StrVec = np.array([device.idtag for index, device, result in fuse_rows], dtype=str)
        self.fuse_values: Mat = np.zeros((len(fuse_rows), 9), dtype=float)
        self.fuse_values_valid: Mat = np.zeros((len(fuse_rows), 9), dtype=bool)
        for index, (fault_index, device, result) in enumerate(fuse_rows):
            for phase in range(3):
                self.fuse_values[index, 3 * phase] = result.phase_currents_a[phase]
                self.fuse_values_valid[index, 3 * phase] = result.current_available
                if result.melting_times[phase] is not None:
                    self.fuse_values[index, 3 * phase + 1] = result.melting_times[phase]
                    self.fuse_values_valid[index, 3 * phase + 1] = True
                    self.fuse_values[index, 3 * phase + 2] = result.clearing_times[phase]
                    self.fuse_values_valid[index, 3 * phase + 2] = True
                else:
                    pass
        phase_rows: list[tuple[CoordinationResult, int]] = [(row, phase) for row in rows
                                                             if row.phase_margins is not None for phase in range(3)]
        self.phase_pair_labels: StrVec = np.array([
            f'{fault_names[row.fault_index]} | {row.pair.primary.name} | {row.pair.backup.name} | phase {"ABC"[phase]}'
            for row, phase in phase_rows], dtype=str)
        self.phase_pair_fault_idtags: StrVec = np.array([fault_ids[row.fault_index] for row, phase in phase_rows], dtype=str) if fault_ids is not None else np.array([], dtype=str)
        self.phase_pair_pair_idtags: StrVec = np.array([row.pair.idtag for row, phase in phase_rows], dtype=str)
        self.phase_pair_values: Mat = np.zeros((len(phase_rows), 7), dtype=float)
        self.phase_pair_values_valid: Mat = np.zeros((len(phase_rows), 7), dtype=bool)
        for index, (row, phase) in enumerate(phase_rows):
            if isinstance(row.primary, FuseFaultResult) and isinstance(row.backup, FuseFaultResult):
                primary_time: float | None = row.primary.clearing_times[phase]
                backup_time = row.backup.melting_times[phase]
                self.phase_pair_values[index, 0] = 0.0 if primary_time is None else primary_time
                self.phase_pair_values_valid[index, 0] = primary_time is not None
                self.phase_pair_values[index, 1] = 0.0 if backup_time is None else backup_time
                self.phase_pair_values_valid[index, 1] = backup_time is not None
                self.phase_pair_values[index, 3] = row.pair.minimum_margin
                self.phase_pair_values_valid[index, 3] = True
                self.phase_pair_values[index, 5] = float(primary_time is not None)
                self.phase_pair_values_valid[index, 5] = True
                self.phase_pair_values[index, 6] = float(backup_time is not None)
                self.phase_pair_values_valid[index, 6] = True
                if primary_time is not None and backup_time is not None:
                    phase_margin: float = backup_time - primary_time
                    self.phase_pair_values[index, 2] = phase_margin
                    self.phase_pair_values_valid[index, 2] = True
                    self.phase_pair_values[index, 4] = float(phase_margin >= row.pair.minimum_margin)
                    self.phase_pair_values_valid[index, 4] = True
                else:
                    pass
            else:
                pass

        # Reject non-finite input from an upstream electrical calculation.
        for values, valid in (
                (self.values, self.values_valid),
                (self.negative_values, self.negative_values_valid),
                (self.voltage_values, self.voltage_values_valid),
                (self.power_values, self.power_values_valid),
                (self.negative_voltage_values, self.negative_voltage_values_valid),
                (self.directional_values, self.directional_values_valid),
                (self.distance_values, self.distance_values_valid),
                (self.distance_zone_values, self.distance_zone_values_valid),
                (self.fuse_values, self.fuse_values_valid),
                (self.phase_pair_values, self.phase_pair_values_valid),
        ):
            valid &= np.isfinite(values)
            values[~valid] = 0.0

    def mdl(self, result_type: ResultTypes) -> ResultsTable:
        """Return the coordination table for display or export.

        :param result_type: Requested result type.
        :return: Results table.
        """
        if result_type == ResultTypes.ProtectionCoordinationCasesReport:
            labels: StrVec = np.array([f'{label} | {status} | {error}' for label, status, error
                                      in zip(self.case_labels, self.case_status, self.case_errors)], dtype=str)
            return ResultsTable(data=np.array([1.0 if status == 'success' else 0.0 for status in self.case_status]),
                                columns=np.array(['Success (1=yes)']), index=labels, title=result_type.value,
                                cols_device_type=DeviceType.NoDevice, idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionCoordinationReport:
            columns: StrVec = np.array(['Primary phase (A)', 'Primary ground (A)', 'Backup phase (A)',
                                        'Backup ground (A)', 'Primary grading clear (s)',
                                        'Backup grading trip or fuse melt (s)',
                                        'Margin (s)', 'Required margin (s)', 'Coordinated (unchanged fault)',
                                        'Coordination determined (1=yes)'], dtype=str)
            if len(self.grading_version) != 1 or self.grading_version[0] != 3:
                # Earlier reports did not check whether fuse-pole pickups correspond.
                values: Mat = self.values.copy()
                values[:, (4, 6, 8)] = 0.0
                title: str = result_type.value + ' (legacy grading; rerun the study)'
            else:
                values = self.values
                title = result_type.value
            known: np.ndarray = self.values_valid[:, 8].astype(float) if len(self.grading_version) == 1 and self.grading_version[0] == 3 else np.zeros(len(values), dtype=float)
            return ResultsTable(data=np.column_stack((values, known)), columns=columns, index=self.labels,
                                title=title, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionFusePhaseReport:
            columns = np.array(['A current (A)', 'A melt (s)', 'A clear (s)',
                                'B current (A)', 'B melt (s)', 'B clear (s)',
                                'C current (A)', 'C melt (s)', 'C clear (s)'], dtype=str)
            return ResultsTable(data=self.fuse_values, columns=columns, index=self.fuse_labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionFusePairReport:
            columns = np.array(['Primary clear (s)', 'Backup melt (s)', 'Margin (s)', 'Required margin (s)',
                                'Coordinated', 'Primary operates (1=yes)', 'Backup operates (1=yes)',
                                'Coordination determined (1=yes)'], dtype=str)
            return ResultsTable(data=np.column_stack((self.phase_pair_values, self.phase_pair_values_valid[:, 4].astype(float))), columns=columns, index=self.phase_pair_labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionNegativeSequenceReport:
            columns = np.array(['Primary I2 (A)', 'Primary trip (s)', 'Backup I2 (A)', 'Backup trip (s)'], dtype=str)
            return ResultsTable(data=self.negative_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionVoltageReport:
            columns = np.array(['Primary minimum (p.u.)', 'Primary maximum (p.u.)', 'Primary 27 (s)',
                                'Primary 59 (s)', 'Backup minimum (p.u.)', 'Backup maximum (p.u.)',
                                'Backup 27 (s)', 'Backup 59 (s)'], dtype=str)
            return ResultsTable(data=self.voltage_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionPowerReport:
            columns = np.array(['Primary power (kW)', 'Primary 32R (s)', 'Backup power (kW)',
                                'Backup 32R (s)'], dtype=str)
            return ResultsTable(data=self.power_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionNegativeVoltageReport:
            columns = np.array(['Primary V2 (p.u.)', 'Primary 47 (s)', 'Backup V2 (p.u.)',
                                'Backup 47 (s)'], dtype=str)
            return ResultsTable(data=self.negative_voltage_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionDirectionalReport:
            columns = np.array(['Primary A (A)', 'Primary A 67 (s)', 'Primary B (A)', 'Primary B 67 (s)',
                                'Primary C (A)', 'Primary C 67 (s)', 'Backup A (A)', 'Backup A 67 (s)',
                                'Backup B (A)', 'Backup B 67 (s)', 'Backup C (A)', 'Backup C 67 (s)'], dtype=str)
            return ResultsTable(data=self.directional_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionDistanceReport:
            columns = np.array([f'{role} {loop} {quantity}' for role in ('Primary', 'Backup')
                                for loop in ('AG', 'BG', 'CG', 'AB', 'BC', 'CA')
                                for quantity in ('R (Ω)', 'X (Ω)', '21 (s)')], dtype=str)
            return ResultsTable(data=self.distance_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionDistanceZonesReport:
            columns = np.array([f'{role} zone {zone} {loop} (s)' for role in ('Primary', 'Backup')
                                for zone in (1, 2, 3) for loop in ('AG', 'BG', 'CG', 'AB', 'BC', 'CA')], dtype=str)
            return ResultsTable(data=self.distance_zone_values, columns=columns, index=self.labels,
                                title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        elif result_type == ResultTypes.ProtectionSensitivityReport:
            columns = np.array(['Primary operates (1=yes)', 'Backup operates (1=yes)'], dtype=str)
            return ResultsTable(data=self.values_valid[:, 4:6].astype(float), columns=columns,
                                index=self.labels, title=result_type.value, cols_device_type=DeviceType.NoDevice,
                                idx_device_type=DeviceType.NoDevice)
        else:
            raise ValueError('Unknown protection coordination result type')

    def parse_saved_data(self, grid: MultiCircuit, data_dict: dict[str, pd.DataFrame | np.ndarray],
                         logger: Logger) -> None:
        """Restore a report with a number of rows independent of the current circuit.

        :param grid: Circuit associated with the saved report.
        :param data_dict: Saved arrays.
        :param logger: Loading diagnostics.
        :return: None.
        """
        # A new driver has no report rows, while saved studies may have any count.
        legacy_grading: bool = 'grading_version' not in data_dict
        self.values = np.empty((0, 0), dtype=float)
        self.fuse_values = np.empty((0, 0), dtype=float)
        self.negative_values = np.empty((0, 0), dtype=float)
        self.voltage_values = np.empty((0, 0), dtype=float)
        self.power_values = np.empty((0, 0), dtype=float)
        self.negative_voltage_values = np.empty((0, 0), dtype=float)
        self.directional_values = np.empty((0, 0), dtype=float)
        self.distance_values = np.empty((0, 0), dtype=float)
        self.distance_zone_values = np.empty((0, 0), dtype=float)
        self.phase_pair_values = np.empty((0, 0), dtype=float)
        self.plot_stage_times = np.empty((0, 0), dtype=float)
        self.plot_stage_times_valid = np.empty((0, 0), dtype=bool)
        self.plot_voltage_bases = np.empty((0, 0), dtype=float)
        self.values_valid = np.empty((0, 0), dtype=bool)
        self.negative_values_valid = np.empty((0, 0), dtype=bool)
        self.voltage_values_valid = np.empty((0, 0), dtype=bool)
        self.power_values_valid = np.empty((0, 0), dtype=bool)
        self.negative_voltage_values_valid = np.empty((0, 0), dtype=bool)
        self.directional_values_valid = np.empty((0, 0), dtype=bool)
        self.distance_values_valid = np.empty((0, 0), dtype=bool)
        self.distance_zone_values_valid = np.empty((0, 0), dtype=bool)
        self.fuse_values_valid = np.empty((0, 0), dtype=bool)
        self.phase_pair_values_valid = np.empty((0, 0), dtype=bool)
        ResultsTemplate.parse_saved_data(self, grid=grid, data_dict=data_dict, logger=logger)
        if legacy_grading:
            self.grading_version = np.array([0], dtype=int)
        else:
            pass
        if self.values.size == 0:
            self.values = np.empty((0, 9), dtype=float)
        else:
            pass
        if self.fuse_values.size == 0:
            self.fuse_values = np.empty((0, 9), dtype=float)
        else:
            pass
        if self.negative_values.size == 0:
            self.negative_values = np.zeros((len(self.labels), 4), dtype=float)
        else:
            pass
        if self.voltage_values.size == 0:
            self.voltage_values = np.zeros((len(self.labels), 8), dtype=float)
        else:
            pass
        if self.power_values.size == 0:
            self.power_values = np.zeros((len(self.labels), 4), dtype=float)
        else:
            pass
        if self.negative_voltage_values.size == 0:
            self.negative_voltage_values = np.zeros((len(self.labels), 4), dtype=float)
        else:
            pass
        if self.directional_values.size == 0:
            self.directional_values = np.zeros((len(self.labels), 12), dtype=float)
        else:
            pass
        if self.distance_values.size == 0:
            self.distance_values = np.zeros((len(self.labels), 36), dtype=float)
        else:
            pass
        if self.distance_zone_values.size == 0:
            self.distance_zone_values = np.zeros((len(self.labels), 36), dtype=float)
        else:
            pass
        if self.phase_pair_values.size == 0:
            self.phase_pair_values = np.empty((0, 7), dtype=float)
        else:
            pass

        if 'values_valid' not in data_dict or self.values_valid.shape != self.values.shape:
            self.values_valid = np.isfinite(self.values) if 'values' in data_dict else np.zeros(self.values.shape, dtype=bool)
        else:
            self.values_valid = self.values_valid.astype(bool) & np.isfinite(self.values)
        self.values = np.where(self.values_valid, self.values, 0.0)
        if 'negative_values_valid' not in data_dict or self.negative_values_valid.shape != self.negative_values.shape:
            self.negative_values_valid = np.isfinite(self.negative_values) if 'negative_values' in data_dict else np.zeros(self.negative_values.shape, dtype=bool)
        else:
            self.negative_values_valid = self.negative_values_valid.astype(bool) & np.isfinite(self.negative_values)
        self.negative_values = np.where(self.negative_values_valid, self.negative_values, 0.0)
        if 'voltage_values_valid' not in data_dict or self.voltage_values_valid.shape != self.voltage_values.shape:
            self.voltage_values_valid = np.isfinite(self.voltage_values) if 'voltage_values' in data_dict else np.zeros(self.voltage_values.shape, dtype=bool)
        else:
            self.voltage_values_valid = self.voltage_values_valid.astype(bool) & np.isfinite(self.voltage_values)
        self.voltage_values = np.where(self.voltage_values_valid, self.voltage_values, 0.0)
        if 'power_values_valid' not in data_dict or self.power_values_valid.shape != self.power_values.shape:
            self.power_values_valid = np.isfinite(self.power_values) if 'power_values' in data_dict else np.zeros(self.power_values.shape, dtype=bool)
        else:
            self.power_values_valid = self.power_values_valid.astype(bool) & np.isfinite(self.power_values)
        self.power_values = np.where(self.power_values_valid, self.power_values, 0.0)
        if 'negative_voltage_values_valid' not in data_dict or self.negative_voltage_values_valid.shape != self.negative_voltage_values.shape:
            self.negative_voltage_values_valid = np.isfinite(self.negative_voltage_values) if 'negative_voltage_values' in data_dict else np.zeros(self.negative_voltage_values.shape, dtype=bool)
        else:
            self.negative_voltage_values_valid = self.negative_voltage_values_valid.astype(bool) & np.isfinite(self.negative_voltage_values)
        self.negative_voltage_values = np.where(self.negative_voltage_values_valid, self.negative_voltage_values, 0.0)
        if 'directional_values_valid' not in data_dict or self.directional_values_valid.shape != self.directional_values.shape:
            self.directional_values_valid = np.isfinite(self.directional_values) if 'directional_values' in data_dict else np.zeros(self.directional_values.shape, dtype=bool)
        else:
            self.directional_values_valid = self.directional_values_valid.astype(bool) & np.isfinite(self.directional_values)
        self.directional_values = np.where(self.directional_values_valid, self.directional_values, 0.0)
        if 'distance_values_valid' not in data_dict or self.distance_values_valid.shape != self.distance_values.shape:
            self.distance_values_valid = np.isfinite(self.distance_values) if 'distance_values' in data_dict else np.zeros(self.distance_values.shape, dtype=bool)
        else:
            self.distance_values_valid = self.distance_values_valid.astype(bool) & np.isfinite(self.distance_values)
        self.distance_values = np.where(self.distance_values_valid, self.distance_values, 0.0)
        if 'distance_zone_values_valid' not in data_dict or self.distance_zone_values_valid.shape != self.distance_zone_values.shape:
            self.distance_zone_values_valid = np.isfinite(self.distance_zone_values) if 'distance_zone_values' in data_dict else np.zeros(self.distance_zone_values.shape, dtype=bool)
        else:
            self.distance_zone_values_valid = self.distance_zone_values_valid.astype(bool) & np.isfinite(self.distance_zone_values)
        self.distance_zone_values = np.where(self.distance_zone_values_valid, self.distance_zone_values, 0.0)
        if 'fuse_values_valid' not in data_dict or self.fuse_values_valid.shape != self.fuse_values.shape:
            self.fuse_values_valid = np.isfinite(self.fuse_values) if 'fuse_values' in data_dict else np.zeros(self.fuse_values.shape, dtype=bool)
        else:
            self.fuse_values_valid = self.fuse_values_valid.astype(bool) & np.isfinite(self.fuse_values)
        self.fuse_values = np.where(self.fuse_values_valid, self.fuse_values, 0.0)
        if 'phase_pair_values_valid' not in data_dict or self.phase_pair_values_valid.shape != self.phase_pair_values.shape:
            self.phase_pair_values_valid = np.isfinite(self.phase_pair_values) if 'phase_pair_values' in data_dict else np.zeros(self.phase_pair_values.shape, dtype=bool)
        else:
            self.phase_pair_values_valid = self.phase_pair_values_valid.astype(bool) & np.isfinite(self.phase_pair_values)
        self.phase_pair_values = np.where(self.phase_pair_values_valid, self.phase_pair_values, 0.0)
        if self.plot_stage_times.shape != (len(self.labels), 6) or self.plot_stage_times_valid.shape != (len(self.labels), 6):
            self.plot_stage_times = np.zeros((len(self.labels), 6), dtype=float)
            self.plot_stage_times_valid = np.zeros((len(self.labels), 6), dtype=bool)
        else:
            self.plot_stage_times_valid = self.plot_stage_times_valid.astype(bool) & np.isfinite(self.plot_stage_times)
            self.plot_stage_times = np.where(self.plot_stage_times_valid, self.plot_stage_times, 0.0)
        if self.plot_voltage_bases.shape != (len(self.labels), 2):
            self.plot_voltage_bases = np.zeros((len(self.labels), 2), dtype=float)
        else:
            self.plot_voltage_bases = np.where(np.isfinite(self.plot_voltage_bases), self.plot_voltage_bases, 0.0)
        if len(self.grading_version) != 1 or self.grading_version[0] != 3:
            self.values_valid[:, (4, 6, 8)] = False
            self.values[:, (4, 6, 8)] = 0.0
        else:
            pass


class ProtectionCoordinationDriver(SimulationDriverTemplate):
    """Evaluate explicit primary/backup pairs for solved sequence or phase faults."""

    __slots__ = ('short_circuit', 'pairs', 'coordination_results', '_database_batch')
    name = 'Protection coordination'
    tpe = SimulationTypes.ProtectionCoordination_run

    def __init__(self, short_circuit: ShortCircuitDriver, pairs: list[CoordinationPair] | None = None) -> None:
        """Attach an existing short-circuit study and the pairs to check.

        :param short_circuit: Completed short-circuit study.
        :param pairs: Explicit pairs for the legacy API, or None to use active database pairs.
        :return: None.
        """
        SimulationDriverTemplate.__init__(self, grid=short_circuit.grid)
        self.short_circuit: ShortCircuitDriver = short_circuit
        self._database_batch: bool = pairs is None
        self.pairs: list[CoordinationPair] = pairs if pairs is not None else list()
        self.coordination_results: list[CoordinationResult] = list()
        self.results: ProtectionCoordinationResults = ProtectionCoordinationResults(list(), short_circuit.results.sc_names)

    def run(self) -> None:
        """Evaluate all declared pairs against every fault, recording each case.

        :return: None.
        """
        self.tic()
        self._is_running = True
        self.coordination_results = list()
        labels: list[str] = list()
        pair_ids: list[str] = list()
        fault_ids: list[str] = list()
        statuses: list[str] = list()
        errors: list[str] = list()
        fault_cache: dict[int, ShortCircuitDriver] = dict()
        try:
            preparation_error: str = ''
            if self._database_batch:
                try:
                    self.report_text('Preparing short-circuit results for protection coordination...')
                    self.short_circuit = prepare_protection_short_circuit(self.short_circuit)
                except Exception as error:
                    preparation_error = str(error)
                definitions = self.grid.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)
                pairs: list[tuple[object, CoordinationPair | None, str]] = list()
                for definition in definitions:
                    if definition.active:
                        try:
                            pair = CoordinationPair(definition.primary, definition.backup, definition.minimum_margin, definition.idtag)
                            pairs.append((definition, pair, ''))
                        except (ValueError, TypeError) as error:
                            pairs.append((definition, None, str(error)))
                    else:
                        pass
            else:
                pairs = [(pair, pair, '') for pair in self.pairs]
            relays = self.grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
            fuses = self.grid.get_elements_by_type(DeviceType.FuseDevice)
            reclosers = self.grid.get_elements_by_type(DeviceType.RecloserDevice)
            for definition, pair, pair_error in pairs:
                for fault_index, fault in enumerate(self.grid.short_circuit_event):
                    if self._database_batch:
                        case_name: str = f'{fault.name} ({fault.idtag[:8]}) | {definition.name} ({definition.idtag[:8]})'
                    else:
                        case_name = f'{fault.name} ({fault.idtag[:8]}) | {pair.primary.name} → {pair.backup.name}'
                    labels.append(case_name)
                    pair_ids.append(definition.idtag if self._database_batch else pair.idtag)
                    fault_ids.append(fault.idtag)
                    status: str = 'failed'
                    error_text: str = ''
                    fault_driver: ShortCircuitDriver | None = None
                    if self.is_cancel():
                        status = 'cancelled'
                    elif not fault.active:
                        status = 'skipped'
                        error_text = 'Short-circuit event is inactive'
                    else:
                        try:
                            if preparation_error:
                                raise ValueError(preparation_error)
                            elif pair is None:
                                raise ValueError(pair_error or 'Invalid coordination pair')
                            elif ((pair.primary not in relays and pair.primary not in fuses and pair.primary not in reclosers)
                                  or (pair.backup not in relays and pair.backup not in fuses and pair.backup not in reclosers)):
                                raise ValueError('Coordination pair contains a device outside the studied circuit')
                            elif not pair.primary.active or not pair.backup.active:
                                raise ValueError('Both protection devices must be active')
                            else:
                                fault_driver = fault_cache.get(fault_index, None)
                                if fault_driver is None:
                                    fault_driver = protection_fault_case(self.short_circuit, fault_index)
                                    fault_cache[fault_index] = fault_driver
                                else:
                                    pass
                                if isinstance(pair.primary, FuseDevice):
                                    primary = evaluate_fuse_fault(fault_driver, pair.primary, fault_index)
                                else:
                                    primary = evaluate_device_fault(fault_driver, pair.primary, fault_index)
                                if isinstance(pair.backup, FuseDevice):
                                    backup = evaluate_fuse_fault(fault_driver, pair.backup, fault_index)
                                else:
                                    backup = evaluate_device_fault(fault_driver, pair.backup, fault_index)
                                self.coordination_results.append(CoordinationResult(fault_index, pair, primary, backup))
                                status = 'success'
                        except Exception as error:
                            error_text = str(error)
                            if fault_driver is not None and fault_driver.logger.has_errors():
                                details: str = '; '.join(entry.msg for entry in fault_driver.logger.entries
                                                         if entry.severity == LogSeverity.Error)
                                error_text = f'{error_text}: {details}'
                            else:
                                pass
                            self.logger.add_error('Cannot evaluate protection coordination', device=case_name, value=error_text)
                    statuses.append(status)
                    errors.append(error_text)
                    self.report_progress2(len(statuses) - 1, max(1, len(pairs) * len(self.grid.short_circuit_event)))
            self.results = ProtectionCoordinationResults(self.coordination_results, self.short_circuit.results.sc_names,
                                                         np.array([fault.idtag for fault in self.grid.short_circuit_event], dtype=str))
            self.results.fault_idtags = np.array([self.grid.short_circuit_event[row.fault_index].idtag
                                                  for row in self.coordination_results], dtype=str)
            if self._database_batch:
                self.results.labels = np.array([f'{label} | fault {fault_id[:8]} | pair {pair_id[:8]}'
                                                for label, fault_id, pair_id in
                                                zip(self.results.labels, self.results.fault_idtags,
                                                    self.results.pair_idtags)], dtype=str)
            else:
                pass
            self.results.case_labels = np.array(labels, dtype=str)
            self.results.case_fault_idtags = np.array(fault_ids, dtype=str)
            self.results.case_pair_idtags = np.array(pair_ids, dtype=str)
            self.results.case_status = np.array(statuses, dtype=str)
            self.results.case_errors = np.array(errors, dtype=str)
        finally:
            self._is_running = False
            self.toc()
