# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.DataStructures.passive_branch_data import PassiveBranchData
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import BusMode, GeneratorType, ShuntConnectionType
from VeraGridEngine.Utils.NumericalMethods.common import fortescue_012_to_abc


def line_series_admittance_at_frequency(base_admittance: np.ndarray,
                                        conductors: np.ndarray,
                                        frequency_ratio: float,
                                        earth_return_r: float = 0.0,
                                        earth_return_x: float = 0.0,
                                        earth_resistivity: float = 100.0,
                                        base_frequency: float = 50.0) -> np.ndarray:
    """Rebuild a line series admittance with constant R and frequency-scaled X.

    The conductor impedance is scaled before inversion so mutual impedances are
    retained. Optional earth-return data applies the OpenDSS frequency correction.

    :param base_admittance: Fundamental-frequency conductor admittance matrix.
    :param conductors: Boolean mask identifying the active conductors.
    :param frequency_ratio: Frequency divided by the impedance base frequency.
    :param earth_return_r: Total base-frequency earth-return resistance in p.u.
    :param earth_return_x: Total base-frequency earth-return reactance in p.u.
    :param earth_resistivity: Earth resistivity in ohm metres.
    :param base_frequency: Network base frequency in Hz.
    :return: Series admittance at the requested frequency.
    """
    count: int = base_admittance.shape[0]
    if base_admittance.shape != (count, count) or conductors.shape != (count,) or conductors.dtype != bool:
        raise ValueError('Line conductor dimensions do not match.')
    else:
        pass
    if not np.isfinite(frequency_ratio) or frequency_ratio <= 0.0 or not np.all(np.isfinite(base_admittance)):
        raise ValueError('Line frequency and admittance must be finite and frequency must be positive.')
    else:
        pass

    # Work on connected conductors only; unused matrix rows are structurally zero.
    indices: np.ndarray = np.flatnonzero(conductors)
    result: np.ndarray = np.zeros((count, count), dtype=complex)
    if indices.size > 0:
        identity: np.ndarray = np.eye(indices.size, dtype=complex)
        impedance: np.ndarray = np.linalg.solve(base_admittance[np.ix_(indices, indices)], identity)
        impedance_at_frequency: np.ndarray = impedance.real + 1j * frequency_ratio * impedance.imag
        if earth_return_r != 0.0 or earth_return_x != 0.0:
            if not np.all(np.isfinite((earth_return_r, earth_return_x, earth_resistivity, base_frequency))) or earth_resistivity <= 0 or base_frequency <= 0:
                raise ValueError('Earth-return parameters must be finite with positive resistivity and frequency.')
            else:
                denominator: float = np.log(658.5 * np.sqrt(earth_resistivity / base_frequency))
                if abs(denominator) < 1e-12:
                    raise ValueError('Earth-return parameters give a singular correction.')
                else:
                    pass
                correction: complex = complex(earth_return_r * (frequency_ratio - 1.0),
                    -frequency_ratio * 0.5 * earth_return_x / denominator * np.log(frequency_ratio))
                phases: np.ndarray = np.flatnonzero(indices != 0)
                impedance_at_frequency[np.ix_(phases, phases)] += correction
        else:
            pass
        result[np.ix_(indices, indices)] = np.linalg.solve(impedance_at_frequency, identity)
    else:
        pass
    return result


def update_line_stamps_at_frequency(nc: NumericalCircuit, line_count: int, frequency_ratio: float,
                                    coupled: np.ndarray | None = None, lines: list[Line] | None = None,
                                    base_frequency: float = 50.0) -> None:
    """Rebuild compiled NABC line stamps for a harmonic frequency.

    :param nc: Freshly compiled fundamental-frequency circuit, modified in place.
    :param line_count: Number of line branches at the start of the compiled data.
    :param frequency_ratio: Frequency divided by the network base frequency.
    :param coupled: Mask of lines rebuilt together as coupled tower sections.
    :param lines: Original line data containing optional earth-return parameters.
    :param base_frequency: Network base frequency in Hz.
    :return: None.
    """
    data: PassiveBranchData = nc.passive_branch_data
    if line_count < 0 or line_count > data.nelm:
        raise ValueError('Invalid compiled line count.')
    elif not np.isfinite(frequency_ratio) or frequency_ratio <= 0.0:
        raise ValueError('Line frequency ratio must be finite and positive.')
    elif coupled is not None and (coupled.shape != (line_count,) or coupled.dtype != bool):
        raise ValueError('Coupled line mask does not match the line count.')
    elif lines is not None and len(lines) != line_count:
        raise ValueError('Line data does not match the line count.')
    elif data.Ycoupling3.nnz and coupled is None:
        raise ValueError('Coupled lines must be rebuilt together at the requested frequency.')
    else:
        pass

    # Undo the virtual taps to recover the physical line series and shunt terms.
    for index in range(line_count):
        if data.active[index] and not data.reducible[index] and (coupled is None or not coupled[index]):
            rows: slice = slice(4 * index, 4 * index + 4)
            tap_f: float = data.virtual_tap_f[index]
            tap_t: float = data.virtual_tap_t[index]
            mask: np.ndarray = np.array([data.phN[index], data.phA[index], data.phB[index], data.phC[index]], dtype=bool)
            series: np.ndarray = -data.Yft3[rows, :] * tap_f * tap_t
            shunt: np.ndarray = 2.0 * (data.Yff3[rows, :] * tap_f * tap_f - series)
            if lines is None:
                scaled_series: np.ndarray = line_series_admittance_at_frequency(series, mask, frequency_ratio)
            else:
                line: Line = lines[index]
                scaled_series = line_series_admittance_at_frequency(series, mask, frequency_ratio,
                    line.earth_return_r, line.earth_return_x, line.earth_resistivity, base_frequency)
            scaled_shunt: np.ndarray = shunt.real + 1j * frequency_ratio * shunt.imag
            data.Yff3[rows, :] = (scaled_series + scaled_shunt / 2.0) / (tap_f * tap_f)
            data.Yft3[rows, :] = -scaled_series / (tap_f * tap_t)
            data.Ytf3[rows, :] = -scaled_series / (tap_f * tap_t)
            data.Ytt3[rows, :] = (scaled_series + scaled_shunt / 2.0) / (tap_t * tap_t)
        else:
            pass


def update_transformer_stamps_at_frequency(grid: MultiCircuit, nc: NumericalCircuit,
                                           frequency_ratio: float, logger: Logger) -> None:
    """Rebuild transformer and winding stamps using their phase connections.

    :param grid: Grid owning the transformers in compiler order.
    :param nc: Freshly compiled fundamental-frequency circuit, modified in place.
    :param frequency_ratio: Frequency divided by the impedance base frequency.
    :param logger: Device-model diagnostics.
    :return: None.
    """
    # Preserve the actual connection matrices and per-terminal voltage bases.
    data: PassiveBranchData = nc.passive_branch_data
    branch: int = len(grid.lines) + len(grid.dc_lines)
    for transformer_list in (grid.transformers2w, grid.windings):
        for transformer in transformer_list:
            if transformer.bus_from is not None and transformer.bus_to is not None:
                if data.active[branch] and not data.reducible[branch]:
                    rows: slice = slice(4 * branch, 4 * branch + 4)
                    (data.Yff3[rows, :], data.Yft3[rows, :],
                     data.Ytf3[rows, :], data.Ytt3[rows, :]) = transformer.transformer_admittance(
                        vtap_f=data.virtual_tap_f[branch], vtap_t=data.virtual_tap_t[branch],
                        logger=logger, frequency_ratio=frequency_ratio)
                else:
                    pass
                branch += 1
            else:
                pass


def update_series_stamps_at_frequency(grid: MultiCircuit, nc: NumericalCircuit, frequency_ratio: float) -> None:
    """Rebuild series reactor and non-reduced switch stamps at a frequency.

    :param grid: Circuit owning the devices in compiler order.
    :param nc: Freshly compiled circuit, modified in place.
    :param frequency_ratio: Frequency divided by the stored impedance base frequency.
    :return: None.
    """
    if not np.isfinite(frequency_ratio) or frequency_ratio <= 0.0:
        raise ValueError('Series frequency ratio must be finite and positive.')
    else:
        pass
    data: PassiveBranchData = nc.passive_branch_data
    winding_count: int = sum(1 for winding in grid.windings if winding.bus_from is not None and winding.bus_to is not None)
    first: int = len(grid.lines) + len(grid.dc_lines) + len(grid.transformers2w) + winding_count + len(grid.upfc_devices)
    last: int = first + len(grid.series_reactances) + len(grid.switch_devices)
    # Reconstruct the full series impedance so phase and pole coupling is retained.
    for index in range(first, last):
        if data.active[index] and not data.reducible[index]:
            z0: complex = complex(data.R0[index], data.X0[index])
            z2: complex = complex(data.R2[index], data.X2[index])
            if ((abs(z0) > 1e-10 and data.X[index] * z0.imag < 0.0)
                    or (abs(z2) > 1e-10 and data.X[index] * z2.imag < 0.0)):
                raise ValueError('Series devices with mixed inductive and capacitive sequences need frequency-specific data.')
            else:
                pass
            rows: slice = slice(4 * index, 4 * index + 4)
            tap_f: float = data.virtual_tap_f[index]
            tap_t: float = data.virtual_tap_t[index]
            mask: np.ndarray = np.array([data.phN[index], data.phA[index], data.phB[index], data.phC[index]], dtype=bool)
            series: np.ndarray = -data.Yft3[rows, :] * tap_f * tap_t
            # A negative series reactance models a capacitor and falls as 1/f.
            ratio: float = 1.0 / frequency_ratio if data.X[index] < 0.0 else frequency_ratio
            scaled: np.ndarray = line_series_admittance_at_frequency(series, mask, ratio)
            data.Yff3[rows, :] = scaled / (tap_f * tap_f)
            data.Yft3[rows, :] = -scaled / (tap_f * tap_t)
            data.Ytf3[rows, :] = -scaled / (tap_f * tap_t)
            data.Ytt3[rows, :] = scaled / (tap_t * tap_t)
        else:
            pass


def update_shunt_stamps_at_frequency(nc: NumericalCircuit, frequency_ratio: float) -> None:
    """Scale compiled passive shunts as capacitive or inductive elements.

    :param nc: Compiled circuit whose shunt stamps are modified in place.
    :param frequency_ratio: Frequency relative to the stored base frequency.
    :return: None.
    """
    if not np.isfinite(frequency_ratio) or frequency_ratio <= 0.0:
        raise ValueError('Shunt frequency ratio must be finite and positive.')
    else:
        pass
    for device_data in (nc.shunt_data, nc.load_data):
        for index in range(device_data.nelm):
            rows: slice = slice(4 * index, 4 * index + 4)
            stamp: np.ndarray = device_data.Y3_star[rows, :]
            diagonal: np.ndarray = np.diag(stamp).imag
            positive: bool = bool(np.any(diagonal > 1e-14))
            negative: bool = bool(np.any(diagonal < -1e-14))
            if positive and negative:
                raise ValueError('A shunt with mixed capacitive and inductive phases needs a frequency-specific model.')
            elif positive:
                device_data.Y3_star[rows, :] = stamp.real + 1j * frequency_ratio * stamp.imag
            elif negative:
                device_data.Y3_star[rows, :] = stamp.real + 1j * stamp.imag / frequency_ratio
            else:
                pass


def add_generator_admittances(nc: NumericalCircuit, ybus: csc_matrix, lookup: np.ndarray,
                              frequency_ratio: float) -> csc_matrix:
    """Add non-slack synchronous-machine sequence impedances to a harmonic network.

    :param nc: Single island of the frequency-specific numerical circuit.
    :param ybus: Island admittance in retained-conductor order.
    :param lookup: Full NABC conductor to retained-conductor index map.
    :param frequency_ratio: Frequency relative to the impedance base frequency.
    :return: CSC matrix including machine terminal impedances.
    """
    if not np.isfinite(frequency_ratio) or frequency_ratio <= 0.0:
        raise ValueError('Generator frequency ratio must be finite and positive.')
    else:
        pass
    data = nc.generator_data
    matrix: csc_matrix = ybus.copy()
    for index in range(data.nelm):
        bus: int = int(data.bus_idx[index])
        if data.active[index] and nc.bus_data.bus_types[bus] != BusMode.Slack_tpe.value:
            if data.tpe_int[index] != GeneratorType.Synchronous.idx():
                raise ValueError(f'Asynchronous generator {data.names[index]} needs a frequency-dependent model.')
            else:
                pass
            z1: complex = complex(data.r1[index], frequency_ratio * data.x1[index])
            z2: complex = complex(data.r2[index], frequency_ratio * data.x2[index])
            z0: complex = complex(data.r0[index], frequency_ratio * data.x0[index])
            if not np.isfinite(z1) or not np.isfinite(z2) or abs(z1) < 1e-12 or abs(z2) < 1e-12:
                raise ValueError(f'Generator {data.names[index]} requires finite nonzero positive and negative sequence impedances.')
            else:
                pass
            if data.conn[index] == ShuntConnectionType.GroundedStar.idx():
                if not np.isfinite(z0) or abs(z0) < 1e-12:
                    raise ValueError(f'Grounded generator {data.names[index]} requires a finite nonzero zero sequence impedance.')
                else:
                    y0: complex = 1.0 / z0
            elif data.conn[index] in (ShuntConnectionType.Delta.idx(), ShuntConnectionType.FloatingStar.idx()):
                y0 = 0.0j
            else:
                raise ValueError(f'Generator {data.names[index]} has an unsupported neutral connection.')
            indices: np.ndarray = lookup[4 * bus + np.array([1, 2, 3])]
            if np.any(indices < 0):
                raise ValueError(f'Generator {data.names[index]} requires all three phase conductors.')
            else:
                pass
            block: np.ndarray = fortescue_012_to_abc(y0, 1.0 / z1, 1.0 / z2)
            rows: np.ndarray = np.repeat(indices, 3)
            columns: np.ndarray = np.tile(indices, 3)
            matrix += csc_matrix((block.ravel(), (rows, columns)), shape=ybus.shape)
        else:
            pass
    return matrix


def solve_harmonic_network(ybus: csc_matrix, injections: np.ndarray,
                           fixed: np.ndarray, fixed_voltage: np.ndarray) -> np.ndarray:
    """Solve one phase-domain harmonic network with prescribed conductor voltages.

    The current at a prescribed-voltage conductor is supplied by the boundary;
    the equations for all remaining conductors include that voltage contribution.

    :param ybus: Nodal admittance in CSC format.
    :param injections: Complex injected currents in conductor order.
    :param fixed: Indices of prescribed-voltage conductors.
    :param fixed_voltage: Complex voltage at each prescribed conductor.
    :return: Complex voltage at every conductor.
    """
    count: int = ybus.shape[0]
    if ybus.shape[1] != count or injections.shape != (count,) or fixed.shape != fixed_voltage.shape:
        raise ValueError('Harmonic network dimensions do not match.')
    else:
        pass
    if not np.issubdtype(fixed.dtype, np.integer) or np.any(fixed < 0) or np.any(fixed >= count) or np.unique(fixed).size != fixed.size:
        raise ValueError('Invalid prescribed conductor indices.')
    else:
        pass
    if not np.all(np.isfinite(ybus.data)) or not np.all(np.isfinite(injections)) or not np.all(np.isfinite(fixed_voltage)):
        raise ValueError('Harmonic network inputs must be finite.')
    else:
        pass

    # Partition the KCL equations so the source boundary remains explicit.
    unknown_mask: np.ndarray = np.ones(count, dtype=bool)
    unknown_mask[fixed] = False
    unknown: np.ndarray = np.flatnonzero(unknown_mask)
    voltage: np.ndarray = np.zeros(count, dtype=complex)
    voltage[fixed] = fixed_voltage
    if unknown.size > 0:
        reduced: csc_matrix = ybus[unknown, :][:, unknown].astype(complex).tocsc()
        rhs: np.ndarray = injections[unknown] - ybus[unknown, :][:, fixed] @ fixed_voltage
        voltage[unknown] = splu(reduced).solve(rhs)
    else:
        pass
    return voltage
