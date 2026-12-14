# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import numpy as np
import pandas as pd
from VeraGridEngine.basic_structures import CxMat, Logger, StrVec, Vec
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType, ResultTypes, StudyResultsType
from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.Simulations.results_template import ResultsProperty, ResultsTemplate


def harmonic_phase_result_types() -> list[tuple[ResultTypes, tuple[ResultTypes, ...]]]:
    """List the phase-specific tables corresponding to each harmonic quantity.

    :return: Base quantity and its neutral/phase results in conductor order.
    """
    return [
        (ResultTypes.HarmonicVoltageMagnitude, (ResultTypes.HarmonicVoltageMagnitudeN, ResultTypes.HarmonicVoltageMagnitudeA, ResultTypes.HarmonicVoltageMagnitudeB, ResultTypes.HarmonicVoltageMagnitudeC)),
        (ResultTypes.HarmonicVoltageAngle, (ResultTypes.HarmonicVoltageAngleN, ResultTypes.HarmonicVoltageAngleA, ResultTypes.HarmonicVoltageAngleB, ResultTypes.HarmonicVoltageAngleC)),
        (ResultTypes.HarmonicCurrentFromMagnitude, (ResultTypes.HarmonicCurrentFromMagnitudeN, ResultTypes.HarmonicCurrentFromMagnitudeA, ResultTypes.HarmonicCurrentFromMagnitudeB, ResultTypes.HarmonicCurrentFromMagnitudeC)),
        (ResultTypes.HarmonicCurrentToMagnitude, (ResultTypes.HarmonicCurrentToMagnitudeN, ResultTypes.HarmonicCurrentToMagnitudeA, ResultTypes.HarmonicCurrentToMagnitudeB, ResultTypes.HarmonicCurrentToMagnitudeC)),
        (ResultTypes.HarmonicCurrentFromAngle, (ResultTypes.HarmonicCurrentFromAngleN, ResultTypes.HarmonicCurrentFromAngleA, ResultTypes.HarmonicCurrentFromAngleB, ResultTypes.HarmonicCurrentFromAngleC)),
        (ResultTypes.HarmonicCurrentToAngle, (ResultTypes.HarmonicCurrentToAngleN, ResultTypes.HarmonicCurrentToAngleA, ResultTypes.HarmonicCurrentToAngleB, ResultTypes.HarmonicCurrentToAngleC)),
        (ResultTypes.HarmonicCurrentFromTHD, (ResultTypes.HarmonicCurrentFromTHDN, ResultTypes.HarmonicCurrentFromTHDA, ResultTypes.HarmonicCurrentFromTHDB, ResultTypes.HarmonicCurrentFromTHDC)),
        (ResultTypes.HarmonicCurrentToTHD, (ResultTypes.HarmonicCurrentToTHDN, ResultTypes.HarmonicCurrentToTHDA, ResultTypes.HarmonicCurrentToTHDB, ResultTypes.HarmonicCurrentToTHDC)),
        (ResultTypes.HarmonicVoltageTHD, (ResultTypes.HarmonicVoltageTHDA, ResultTypes.HarmonicVoltageTHDB, ResultTypes.HarmonicVoltageTHDC)),
    ]


class Harmonics3phaseResults(ResultsTemplate):
    """Frequency-indexed three-phase harmonic voltages and terminal currents."""

    __slots__ = ('orders', 'bus_names', 'branch_names', 'voltage', 'current_from', 'current_to', 'fundamental',
                 'fundamental_current_from', 'fundamental_current_to')
    LOCAL_RESULTS_DECLARATIONS = (
        ResultsProperty(name='orders', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='bus_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='branch_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='voltage', tpe=CxMat, old_names=list(), expandable=False),
        ResultsProperty(name='current_from', tpe=CxMat, old_names=list(), expandable=False),
        ResultsProperty(name='current_to', tpe=CxMat, old_names=list(), expandable=False),
        ResultsProperty(name='fundamental', tpe=CxMat, old_names=list(), expandable=False),
        ResultsProperty(name='fundamental_current_from', tpe=CxMat, old_names=list(), expandable=False),
        ResultsProperty(name='fundamental_current_to', tpe=CxMat, old_names=list(), expandable=False),
    )

    def __init__(self, orders: np.ndarray, bus_names: np.ndarray, branch_names: np.ndarray) -> None:
        """Allocate the requested harmonic results.

        :param orders: Harmonic orders, excluding the fundamental.
        :param bus_names: Names in original bus order.
        :param branch_names: Names in original branch order.
        :return: None.
        """
        bus_quantities: tuple[ResultTypes, ...] = (ResultTypes.HarmonicVoltageMagnitude,
                                                   ResultTypes.HarmonicVoltageAngle,
                                                   ResultTypes.HarmonicVoltageTHD)
        ResultsTemplate.__init__(self, name='Harmonics 3ph',
                                 available_results={
                                     ResultTypes.BusResults: [phase for base, phases in harmonic_phase_result_types()
                                                              if base in bus_quantities for phase in phases],
                                     ResultTypes.BranchResults: [phase for base, phases in harmonic_phase_result_types()
                                                                 if base not in bus_quantities for phase in phases],
                                 },
                                 time_array=None, clustering_results=None,
                                 study_results_type=StudyResultsType.Harmonics3phase, is_3ph=True)
        self.orders: np.ndarray = np.asarray(orders, dtype=float).copy()
        self.bus_names: np.ndarray = np.asarray(bus_names, dtype=object).copy()
        self.branch_names: np.ndarray = np.asarray(branch_names, dtype=object).copy()
        self.voltage: np.ndarray = np.full((len(orders), len(bus_names) * 4), np.nan + 0j)
        self.current_from: np.ndarray = np.full((len(orders), len(branch_names) * 4), np.nan + 0j)
        self.current_to: np.ndarray = np.full((len(orders), len(branch_names) * 4), np.nan + 0j)
        self.fundamental: np.ndarray = np.full((len(bus_names), 4), np.nan + 0j)
        self.fundamental_current_from: np.ndarray = np.full((len(branch_names), 4), np.nan + 0j)
        self.fundamental_current_to: np.ndarray = np.full((len(branch_names), 4), np.nan + 0j)

    def parse_saved_data(self, grid: MultiCircuit, data_dict: dict[str, pd.DataFrame | np.ndarray],
                         logger: Logger | None = None) -> None:
        """Allocate the saved frequency axis before restoring result arrays.

        :param grid: Circuit associated with the saved session.
        :param data_dict: Saved result arrays.
        :param logger: Loading diagnostics.
        :return: None.
        """
        if logger is None:
            logger = Logger()
        else:
            pass
        stored_orders: pd.DataFrame | np.ndarray | None = data_dict.get('orders', None)
        if stored_orders is not None:
            count: int = np.asarray(stored_orders).size
            self.orders = np.full(count, np.nan)
            self.voltage = np.full((count, self.bus_names.size * 4), np.nan + 0j)
            self.current_from = np.full((count, self.branch_names.size * 4), np.nan + 0j)
            self.current_to = np.full((count, self.branch_names.size * 4), np.nan + 0j)
            ResultsTemplate.parse_saved_data(self, grid=grid, data_dict=data_dict, logger=logger)
        else:
            logger.add_error('Saved harmonic results do not contain harmonic orders.')

    def mdl(self, result_type: ResultTypes) -> ResultsTable:
        """Create a result table for the GUI.

        :param result_type: Requested harmonic result.
        :return: Table in bus or branch conductor order.
        """
        for base_type, phase_types in harmonic_phase_result_types():
            if result_type in phase_types:
                phase_index: int = phase_types.index(result_type)
                is_thd: bool = base_type in (ResultTypes.HarmonicVoltageTHD, ResultTypes.HarmonicCurrentFromTHD,
                                              ResultTypes.HarmonicCurrentToTHD)
                is_bus: bool = base_type in (ResultTypes.HarmonicVoltageMagnitude, ResultTypes.HarmonicVoltageAngle,
                                              ResultTypes.HarmonicVoltageTHD)
                original: ResultsTable = self.mdl(base_type)
                names: np.ndarray = self.bus_names if is_bus else self.branch_names
                device_type: DeviceType = DeviceType.BusDevice if is_bus else DeviceType.BranchDevice
                if is_thd:
                    phase_data: np.ndarray = original.data_c[:, phase_index].reshape(1, len(names))
                    rows: np.ndarray = np.array(['THD'])
                    units: str = '%'
                else:
                    phase_data = original.data_c[:, phase_index::4]
                    rows = self.orders
                    units = 'deg' if base_type in (ResultTypes.HarmonicVoltageAngle,
                                                   ResultTypes.HarmonicCurrentFromAngle,
                                                   ResultTypes.HarmonicCurrentToAngle) else 'p.u.'
                return ResultsTable(data=phase_data, columns=names, index=rows, title=result_type.value,
                                    cols_device_type=device_type, idx_device_type=DeviceType.NoDevice,
                                    units=units, xlabel='Harmonic order' if not is_thd else '')
            else:
                pass
        if result_type in (ResultTypes.HarmonicVoltageTHD, ResultTypes.HarmonicCurrentFromTHD,
                           ResultTypes.HarmonicCurrentToTHD):
            if result_type == ResultTypes.HarmonicVoltageTHD:
                reference: np.ndarray = self.fundamental
                spectrum: np.ndarray = self.voltage
                labels: np.ndarray = self.bus_names
                device_type: DeviceType = DeviceType.BusDevice
                first_phase: int = 1
            elif result_type == ResultTypes.HarmonicCurrentFromTHD:
                reference = self.fundamental_current_from
                spectrum = self.current_from
                labels = self.branch_names
                device_type = DeviceType.BranchDevice
                first_phase = 0
            else:
                reference = self.fundamental_current_to
                spectrum = self.current_to
                labels = self.branch_names
                device_type = DeviceType.BranchDevice
                first_phase = 0
            denominator: np.ndarray = np.abs(reference)
            values: np.ndarray = np.full(denominator.shape, np.nan)
            # Interharmonics remain in the spectrum but do not contribute to THD.
            harmonic_mask: np.ndarray = (self.orders >= 2.0) & np.isclose(
                self.orders, np.rint(self.orders), rtol=0.0, atol=1e-9)
            if np.any(harmonic_mask):
                spectrum_by_phase: np.ndarray = spectrum.reshape(len(self.orders), len(labels), 4)
                numerator: np.ndarray = np.sqrt(np.sum(np.abs(spectrum_by_phase[harmonic_mask]) ** 2, axis=0))
                np.divide(100.0 * numerator, denominator, out=values, where=denominator > 1e-12)
            else:
                pass
            return ResultsTable(data=values[:, first_phase:4], columns=np.array(['N', 'A', 'B', 'C'])[first_phase:], index=labels,
                                title=f'{result_type.value} (calculated orders)', cols_device_type=DeviceType.NoDevice,
                                idx_device_type=device_type, units='%')
        else:
            if result_type == ResultTypes.HarmonicVoltageMagnitude:
                values = np.abs(self.voltage)
                names: np.ndarray = self.bus_names
                units: str = 'p.u.'
            elif result_type == ResultTypes.HarmonicVoltageAngle:
                values = np.angle(self.voltage, deg=True)
                names = self.bus_names
                units = 'deg'
            elif result_type == ResultTypes.HarmonicCurrentFromMagnitude:
                values = np.abs(self.current_from)
                names = self.branch_names
                units = 'p.u.'
            elif result_type == ResultTypes.HarmonicCurrentToMagnitude:
                values = np.abs(self.current_to)
                names = self.branch_names
                units = 'p.u.'
            elif result_type == ResultTypes.HarmonicCurrentFromAngle:
                values = np.angle(self.current_from, deg=True)
                names = self.branch_names
                units = 'deg'
            elif result_type == ResultTypes.HarmonicCurrentToAngle:
                values = np.angle(self.current_to, deg=True)
                names = self.branch_names
                units = 'deg'
            else:
                raise ValueError('Unsupported harmonics result type.')
            columns: np.ndarray = np.array([f'{name} {phase}' for name in names for phase in ('N', 'A', 'B', 'C')])
            return ResultsTable(data=values, columns=columns, index=self.orders, title=result_type.value,
                                cols_device_type=DeviceType.NoDevice, idx_device_type=DeviceType.NoDevice,
                                units=units, xlabel='Harmonic order')
