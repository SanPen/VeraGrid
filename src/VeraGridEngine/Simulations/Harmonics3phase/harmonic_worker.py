# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from scipy.sparse import csc_matrix
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_line_couplings, compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.current_injection import CurrentInjection
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import BusMode, GeneratorControlMode, ShuntConnectionType, WindingType
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_network import (
    add_generator_admittances, solve_harmonic_network, update_line_stamps_at_frequency,
    update_series_stamps_at_frequency, update_shunt_stamps_at_frequency, update_transformer_stamps_at_frequency)
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_results import Harmonics3phaseResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_basic_formulation_3ph import (
    compute_ybus, compute_current_loads, compute_power_loads)
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.positive_sequence_control import (
    generator_sequence_admittance, sequence_source_currents)
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph


def prepare_harmonic_study(grid: MultiCircuit, options: PowerFlowOptions,
                           logger: Logger, selected_orders: np.ndarray | None = None) -> tuple[PowerFlowResults3Ph, NumericalCircuit, np.ndarray]:
    """Run the fundamental study and compile its three-phase network.

    :param grid: Circuit to study.
    :param options: Options for the internally executed fundamental power flow.
    :param logger: Shared simulation diagnostics.
    :param selected_orders: Explicit frequencies as multiples of the fundamental, or None for spectra.
    :return: Fundamental results, compiled network and requested harmonic orders.
    """
    # Each run initializes spectra from its own operating point.
    power_flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid=grid, options=options)
    power_flow.logger = logger
    power_flow.run()
    results: PowerFlowResults3Ph = power_flow.results
    if not results.converged or len(results.convergence_reports) == 0 or logger.has_errors():
        raise ValueError('The fundamental three-phase power flow did not converge.')
    else:
        pass

    # Compile with the same network options as the fundamental study.
    numerical: NumericalCircuit = compile_numerical_circuit_at(
        circuit=grid, fill_three_phase=True, logger=logger,
        apply_temperature=options.apply_temperature_correction,
        branch_tolerance_mode=options.branch_impedance_tolerance_mode,
        control_taps_modules=options.control_taps_modules,
        control_taps_phase=options.control_taps_phase,
        control_remote_voltage=options.control_remote_voltage)
    if logger.has_errors():
        raise ValueError('The three-phase harmonic network could not be compiled.')
    else:
        pass

    # Merge the orders requested by active connected injection devices.
    spectrum_orders: list[np.ndarray] = list()
    for device in grid.get_injection_devices_iter():
        if device.active and device.bus is not None and device.harmonic_spectrum is not None:
            orders: np.ndarray
            values: np.ndarray
            orders, values = device.harmonic_spectrum.get_values()
            spectrum_orders.append(orders)
        else:
            pass
    if selected_orders is not None:
        requested_orders: np.ndarray = np.asarray(selected_orders, dtype=float)
        if requested_orders.ndim != 1 or not np.all(np.isfinite(requested_orders)) or np.any(requested_orders <= 1.0):
            raise ValueError('Harmonic orders must be finite numbers greater than one.')
        else:
            requested_orders = np.unique(requested_orders)
    elif spectrum_orders:
        requested_orders = np.unique(np.concatenate(spectrum_orders))
    else:
        requested_orders = np.empty(0, dtype=float)
    if requested_orders.size == 0:
        raise ValueError('No harmonic orders are defined on active connected devices.')
    else:
        pass
    return results, numerical, requested_orders


def load_harmonic_sources(grid: MultiCircuit, nc: NumericalCircuit, fundamental: PowerFlowResults3Ph,
                          orders: np.ndarray) -> np.ndarray:
    """Initialize load, static-generator and current-injection spectra.

    :param grid: Grid containing the load spectrum references.
    :param nc: Three-phase numerical circuit in original bus and load order.
    :param fundamental: Converged fundamental three-phase power-flow result.
    :param orders: Requested harmonic orders.
    :return: Complex current injections in per-unit, indexed by order and NABC conductor.
    """
    # Keep all phase currents in the same NABC indexing as the compiled network.
    bus_count: int = nc.nbus
    voltage: np.ndarray = np.column_stack((fundamental.voltage_N, fundamental.voltage_A,
                                           fundamental.voltage_B, fundamental.voltage_C)).reshape(4 * bus_count)
    lookup: np.ndarray = np.arange(4 * bus_count, dtype=int)
    injections: np.ndarray = np.zeros((len(orders), 4 * bus_count), dtype=complex)
    load_data = nc.load_data
    for index, load in enumerate(grid.get_load_like_devices_iter()):
        if (isinstance(load, (Load, CurrentInjection, StaticGenerator)) and load.active and load.bus is not None
                and load.harmonic_spectrum is not None):
            if load.conn not in (ShuntConnectionType.GroundedStar, ShuntConnectionType.NeutralStar,
                                 ShuntConnectionType.Delta):
                raise ValueError(f'Harmonic spectrum on load {load.name} has an unsupported connection.')
            else:
                pass
            if index >= load_data.nelm or load_data.idtag[index] != load.idtag:
                raise ValueError('Compiled harmonic load order does not match the grid.')
            elif isinstance(load, StaticGenerator) and (load_data.is_positive_sequence[index] or load_data.q_droop[index] != 0.0):
                raise ValueError(f'Harmonic spectrum on controlled static generator {load.name} is not supported.')
            else:
                pass
            bus: int = int(load_data.bus_idx[index])
            rows: slice = slice(4 * index, 4 * index + 4)
            bus_rows: slice = slice(4 * bus, 4 * bus + 4)
            bus_idx: np.ndarray = np.array([bus], dtype=int)
            if load.conn in (ShuntConnectionType.GroundedStar, ShuntConnectionType.NeutralStar):
                phase_voltage: np.ndarray = voltage[bus_rows][1:4].copy()
                if load.conn == ShuntConnectionType.NeutralStar:
                    phase_voltage -= voltage[4 * bus]
                else:
                    pass
                phase_power: np.ndarray = load_data.S3_star[rows][1:4]
                phase_current: np.ndarray = load_data.I3_star[rows][1:4]
                if np.any((~np.isfinite(phase_voltage) | (np.abs(phase_voltage) < 1e-12))
                          & ((np.abs(phase_power) > 0.0) | (np.abs(phase_current) > 0.0))):
                    raise ValueError(f'Load {load.name} has no solved fundamental voltage on an active phase.')
                else:
                    pass
                power_current, _, _ = compute_power_loads(
                    bus_idx, lookup, voltage, load_data.S3_star[rows],
                    load_data.S3_floatingstar[rows], load_data.S3_delta[rows])
                fixed_current, _, _ = compute_current_loads(
                    bus_idx, lookup, voltage, load_data.I3_star[rows],
                    load_data.I3_delta[rows], load_data.I3_floatingstar[rows])
                # The spectrum references current entering the load.
                absorbed: np.ndarray = (-(power_current[bus_rows] + fixed_current[bus_rows])
                                        + load_data.Y3_star[rows, :] @ voltage[bus_rows]) / (nc.Sbase / 3.0)
                branch_current: np.ndarray = absorbed[1:4]
            else:
                # Delta spectra act on AB, BC and CA branch currents, not line currents.
                terminal_voltage: np.ndarray = voltage[bus_rows][1:4]
                branch_voltage: np.ndarray = terminal_voltage - np.roll(terminal_voltage, -1)
                branch_power: np.ndarray = load_data.S3_delta[rows][1:4]
                branch_fixed: np.ndarray = load_data.I3_delta[rows][1:4]
                stamp: np.ndarray = load_data.Y3_star[rows, :]
                branch_y: np.ndarray = -np.array([stamp[1, 2], stamp[2, 3], stamp[3, 1]])
                if np.any((~np.isfinite(branch_voltage) | (np.abs(branch_voltage) < 1e-12))
                          & ((np.abs(branch_power) > 0.0) | (np.abs(branch_fixed) > 0.0))):
                    raise ValueError(f'Delta load {load.name} has zero fundamental branch voltage.')
                else:
                    pass
                branch_current = np.zeros(3, dtype=complex)
                np.divide(np.conj(branch_power), np.conj(branch_voltage), out=branch_current,
                          where=np.abs(branch_voltage) >= 1e-12)
                branch_current += np.conj(branch_fixed / np.sqrt(3.0)) * np.exp(1j * np.angle(branch_voltage))
                branch_current += branch_y * branch_voltage
                branch_current /= nc.Sbase / 3.0
            # Generator spectra reference current injected into the network.
            if isinstance(load, StaticGenerator):
                branch_current = -branch_current
                direction: float = 1.0
            else:
                direction = -1.0
            spectrum_orders, spectrum_values = load.harmonic_spectrum.get_values()
            for order_index, order in enumerate(orders):
                match: np.ndarray = np.flatnonzero(spectrum_orders == order)
                if match.size:
                    multiplier: complex = spectrum_values[match[0]]
                    harmonic_current: np.ndarray = np.abs(branch_current) * np.exp(1j * order * np.angle(branch_current)) * multiplier
                    if load.conn == ShuntConnectionType.Delta:
                        injections[order_index, 4 * bus + 1:4 * bus + 4] += direction * (harmonic_current - np.roll(harmonic_current, 1))
                    elif load.conn == ShuntConnectionType.NeutralStar:
                        injections[order_index, 4 * bus + 1:4 * bus + 4] += direction * harmonic_current
                        injections[order_index, 4 * bus] -= direction * np.sum(harmonic_current)
                    else:
                        injections[order_index, 4 * bus + 1:4 * bus + 4] += direction * harmonic_current
                else:
                    pass
        else:
            pass
    return injections


def solve_harmonic_study(grid: MultiCircuit, nc: NumericalCircuit, fundamental: PowerFlowResults3Ph,
                         orders: np.ndarray, logger: Logger) -> Harmonics3phaseResults:
    """Solve each specified order using the compiled phase-domain network.

    :param grid: Circuit and source spectra.
    :param nc: Fundamental-frequency compiled circuit in original order.
    :param fundamental: Internally computed fundamental power-flow results.
    :param orders: Harmonic orders to solve.
    :param logger: Study diagnostics.
    :return: Harmonic voltages and branch terminal currents.
    """
    # Refuse unsupported sources and branches instead of silently omitting them.
    for device in grid.get_injection_devices_iter():
        if device.active and device.harmonic_spectrum is not None and not isinstance(device, (Load, CurrentInjection, StaticGenerator, Generator)):
            raise ValueError(f'Harmonic source model is not implemented for {device.name}.')
        else:
            pass
    if np.any(nc.load_data.active & (nc.load_data.is_positive_sequence | (nc.load_data.q_droop != 0.0))):
        raise ValueError('Harmonic studies do not yet support controlled static-generator models.')
    elif grid.upfc_devices or grid.dc_lines or grid.hvdc_lines or grid.vsc_devices:
        raise ValueError('The circuit contains branches without harmonic frequency models.')
    else:
        pass

    result: Harmonics3phaseResults = Harmonics3phaseResults(
        orders=orders, bus_names=grid.get_bus_names(),
        branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True))
    result.fundamental[:, :] = np.column_stack((fundamental.voltage_N, fundamental.voltage_A,
                                                fundamental.voltage_B, fundamental.voltage_C))
    result.fundamental_current_from[:, :] = np.column_stack((fundamental.If_N, fundamental.If_A,
                                                             fundamental.If_B, fundamental.If_C))
    result.fundamental_current_to[:, :] = np.column_stack((fundamental.It_N, fundamental.It_A,
                                                           fundamental.It_B, fundamental.It_C))
    source_currents: np.ndarray = load_harmonic_sources(grid, nc, fundamental, orders)
    coupled_lines: np.ndarray = np.array([bool(line.coupling_group) for line in grid.lines], dtype=bool)
    # Fixed-Q synchronous sources use the same fundamental I1/I0/I2 model as PF3.
    rotation: np.ndarray = np.exp(2j * np.pi * np.array([0.0, -1.0, 1.0]) / 3.0)
    for index, generator in enumerate(grid.generators):
        if (generator.active and generator.bus is not None and generator.harmonic_spectrum is not None
                and nc.bus_data.bus_types[int(nc.generator_data.bus_idx[index])] != BusMode.Slack_tpe.value):
            bus: int = int(nc.generator_data.bus_idx[index])
            if generator.control_mode == GeneratorControlMode.V and not np.isfinite(fundamental.gen_q_total[index]):
                raise ValueError(f'Harmonic spectrum on generator {generator.name} requires an individual solved reactive output.')
            elif generator.control_mode not in (GeneratorControlMode.Q, GeneratorControlMode.V):
                raise ValueError(f'Harmonic spectrum on generator {generator.name} has an unsupported control mode.')
            else:
                pass
            phase_voltage: np.ndarray = result.fundamental[bus, 1:4].reshape(1, 3)
            reactive: float = (fundamental.gen_q_total[index] if generator.control_mode == GeneratorControlMode.V
                               else nc.generator_data.q[index])
            power: np.ndarray = np.array([complex(nc.generator_data.p[index], reactive) / nc.Sbase])
            ideal_sequences: np.ndarray = np.zeros(2, dtype=bool)
            admittance: np.ndarray = generator_sequence_admittance(
                nc.generator_data, np.array([index]), ideal_sequences).reshape(1, 3, 3)
            if np.any(ideal_sequences):
                raise ValueError(f'Harmonic spectrum on generator {generator.name} requires nonzero sequence impedances.')
            else:
                pass
            current: np.ndarray = sequence_source_currents(phase_voltage, power, admittance, rotation, True)[0]
            spectrum_orders, spectrum_values = generator.harmonic_spectrum.get_values()
            for order_index, order in enumerate(orders):
                match: np.ndarray = np.flatnonzero(spectrum_orders == order)
                if match.size:
                    source_currents[order_index, 4 * bus + 1:4 * bus + 4] += (
                        np.abs(current) * np.exp(1j * order * np.angle(current)) * spectrum_values[match[0]])
                else:
                    pass
        elif generator.active and generator.bus is not None and generator.harmonic_spectrum is not None:
            logger.add_warning('Harmonic spectrum on slack generator ignored; the slack bus is an ideal harmonic voltage source.',
                               device=generator.name, device_class='Generator')
        else:
            pass

    # Rebuild and solve each frequency separately, then restore original indices.
    for order_index, order in enumerate(orders):
        frequency_nc: NumericalCircuit = nc.copy()
        update_line_stamps_at_frequency(frequency_nc, len(grid.lines), float(order), coupled=coupled_lines,
                                        lines=grid.lines, base_frequency=grid.fBase)
        if np.any(coupled_lines):
            compile_line_couplings(grid, frequency_nc.passive_branch_data, frequency_ratio=float(order))
        else:
            pass
        update_transformer_stamps_at_frequency(grid, frequency_nc, float(order), logger)
        update_series_stamps_at_frequency(grid, frequency_nc, float(order))
        update_shunt_stamps_at_frequency(frequency_nc, float(order))
        islands: list[NumericalCircuit] = frequency_nc.split_into_islands(logger=logger)
        bus_map: np.ndarray = frequency_nc.get_reduction_bus_mapping()
        reduced_current: np.ndarray = np.zeros((nc.nbus, 4), dtype=complex)
        np.add.at(reduced_current, bus_map, source_currents[order_index].reshape(-1, 4))
        for island in islands:
            if island.nbr == 0:
                if island.nbus == 1 and island.bus_data.bus_types[0] == BusMode.Slack_tpe.value:
                    # An ideal slack absorbs all local harmonic current at zero voltage.
                    result.voltage[order_index].reshape(-1, 4)[island.bus_data.original_idx[0], :] = 0.0j
                else:
                    raise ValueError('An isolated harmonic island requires a source boundary.')
            else:
                ybus, yf, yt, _, bus_mask, bus_lookup, branch_lookup = compute_ybus(island)
                ybus = add_generator_admittances(island, ybus, bus_lookup, float(order))
                original_bus: np.ndarray = island.bus_data.original_idx
                original_branch: np.ndarray = island.passive_branch_data.original_idx
                full_current: np.ndarray = reduced_current[original_bus, :].reshape(-1)
                # A missing phase cannot absorb a source; an omitted neutral is valid only when grounded.
                for bus_index in range(island.nbus):
                    conductors: slice = slice(4 * bus_index + 1, 4 * bus_index + 4)
                    if np.any((~bus_mask[conductors]) & (np.abs(full_current[conductors]) > 1e-12)):
                        raise ValueError('A harmonic source is connected to an absent phase conductor.')
                    else:
                        pass
                    if not bus_mask[4 * bus_index] and abs(full_current[4 * bus_index]) > 1e-12:
                        grounded: bool = bool(island.bus_data.bus_types[bus_index] == BusMode.Slack_tpe.value)
                        grounded |= bool(np.any(island.shunt_data.active & island.shunt_data.grounds_neutral
                                                & (island.shunt_data.bus_idx == bus_index)))
                        grounded |= bool(np.any(island.load_data.active & island.load_data.grounds_neutral
                                                & (island.load_data.bus_idx == bus_index)))
                        for branch_index in range(island.nbr):
                            connections: tuple[int, ...] = (WindingType.GroundedStar.idx(), WindingType.NeutralZigZag.idx(),
                                                             WindingType.FloatingZigZag.idx(), WindingType.GroundedZigZag.idx())
                            if island.passive_branch_data.is_transformer[branch_index]:
                                grounded |= bool((island.passive_branch_data.F[branch_index] == bus_index
                                                  and island.passive_branch_data.conn_f[branch_index] in connections)
                                                 or (island.passive_branch_data.T[branch_index] == bus_index
                                                     and island.passive_branch_data.conn_t[branch_index] in connections))
                            else:
                                pass
                        if not grounded:
                            raise ValueError('A harmonic source requires a neutral conductor or a grounded return.')
                        else:
                            pass
                    else:
                        pass
                local_current: np.ndarray = full_current[bus_mask]
                slack_buses: np.ndarray = np.flatnonzero(island.bus_data.bus_types == BusMode.Slack_tpe.value)
                slack_conductors: np.ndarray = (4 * slack_buses[:, None] + np.array([1, 2, 3])).reshape(-1)
                fixed: np.ndarray = bus_lookup[slack_conductors]
                fixed = fixed[fixed >= 0]
                if fixed.size == 0:
                    raise ValueError('Every harmonic island requires a harmonic source boundary.')
                else:
                    pass
                voltage: np.ndarray = solve_harmonic_network(ybus, local_current, fixed, np.zeros(fixed.size, dtype=complex))
                local_voltage: np.ndarray = np.full(island.nbus * 4, np.nan + 0j)
                local_voltage[0::4] = 0.0
                local_voltage[bus_mask] = voltage
                result.voltage[order_index].reshape(-1, 4)[original_bus, :] = local_voltage.reshape(-1, 4)
                local_from: np.ndarray = np.full(island.nbr * 4, np.nan + 0j)
                local_to: np.ndarray = np.full(island.nbr * 4, np.nan + 0j)
                branch_mask: np.ndarray = branch_lookup >= 0
                local_from[branch_mask] = yf @ voltage
                local_to[branch_mask] = yt @ voltage
                result.current_from[order_index].reshape(-1, 4)[original_branch, :] = local_from.reshape(-1, 4)
                result.current_to[order_index].reshape(-1, 4)[original_branch, :] = local_to.reshape(-1, 4)
        # Restore physical buses after topology reduction; ideal-link currents are indeterminate.
        result.voltage[order_index] = result.voltage[order_index].reshape(-1, 4)[bus_map, :].reshape(-1)
        reduced_branches: np.ndarray = np.flatnonzero(nc.passive_branch_data.active & nc.passive_branch_data.reducible)
        result.current_from[order_index].reshape(-1, 4)[reduced_branches, :] = np.nan + 0j
        result.current_to[order_index].reshape(-1, 4)[reduced_branches, :] = np.nan + 0j
    return result
