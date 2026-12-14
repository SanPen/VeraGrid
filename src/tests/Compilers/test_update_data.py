# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression tests for incremental numerical circuit compilation."""
import numpy as np
import pytest
import VeraGridEngine.api as vge
from pathlib import Path

from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Compilers.update_data import (update_bus_data, update_load_data, update_branch_data, update_generator_data,
                                                   update_numerical_circuit_at)
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_worker import multi_island_pf_nc


def test_bus_profile_update_preserves_static_fields() -> None:
    """Refreshing a bus changes its profiled state without replacing static data.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="original", Vnom=110.0))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    bus.active_prof.set(arr=np.array([True, False], dtype=bool))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    bus.name = "changed"
    bus.Vnom = 220.0
    update_bus_data(bus_data=numerical.bus_data, circuit=grid, t_idx=1, scn_idx=0)
    assert numerical.bus_data.names[0] == "original"
    assert numerical.bus_data.Vnom[0] == 110.0
    assert not numerical.bus_data.active[0]


def test_load_profile_update_is_repeatable() -> None:
    """Load power follows each profile without replacing static metadata.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    load: Load = Load(name="load", P=3.0, Q=1.0)
    grid.add_load(bus=bus, api_obj=load)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    load.P_prof.set(arr=np.array([3.0, 7.0]))
    load.Q_prof.set(arr=np.array([1.0, 2.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    load.name = "changed"
    for t_idx in (1, 0, 1):
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx)
        numerical.bus_data.q_fixed.fill(0.0)
        numerical.bus_data.ii_fixed.fill(0.0)
        numerical.bus_data.b_fixed.fill(0.0)
        update_load_data(data=numerical.load_data, circuit=grid,
                      bus_voltage_used=np.zeros(1, dtype=bool), bus_data=numerical.bus_data,
                      sbase=numerical.Sbase, t_idx=t_idx, scn_idx=0, logger=Logger())
        np.testing.assert_allclose(numerical.load_data.S, reference.load_data.S)
        np.testing.assert_allclose(numerical.bus_data.q_fixed, reference.bus_data.q_fixed)
        assert numerical.load_data.names[0] == "load"


def test_branch_profile_update_preserves_impedance() -> None:
    """A repeated branch update changes ratings while keeping stored impedance.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A"))
    bus_b: Bus = grid.add_bus(Bus(name="B"))
    line: Line = Line(bus_from=bus_a, bus_to=bus_b, r=0.01, x=0.1, rate=10.0)
    grid.add_line(line)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    line.rate_prof.set(arr=np.array([10.0, 20.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    line.R = 0.5
    for t_idx in (1, 0, 1):
        update_branch_data(data=numerical.passive_branch_data, ctrl_data=numerical.active_branch_data,
                        circuit=grid, bus_data=numerical.bus_data,
                        bus_voltage_used=np.zeros(2, dtype=bool), sbase=numerical.Sbase,
                        t_idx=t_idx, scn_idx=0)
        assert numerical.passive_branch_data.rates[0] == (10.0 if t_idx == 0 else 20.0)
        assert numerical.passive_branch_data.R[0] == 0.01


@pytest.mark.parametrize("tolerance_mode", (vge.BranchImpedanceMode.Specified,
                                            vge.BranchImpedanceMode.Lower,
                                            vge.BranchImpedanceMode.Upper))
def test_branch_operating_temperature_profile(tolerance_mode: vge.BranchImpedanceMode) -> None:
    """Temperature profiles update corrected resistance with the selected tolerance.

    :param tolerance_mode: Impedance tolerance used for compilation and updates.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A"))
    bus_b: Bus = grid.add_bus(Bus(name="B"))
    line: Line = Line(bus_from=bus_a, bus_to=bus_b, r=0.1, x=0.2)
    line.alpha = 0.004
    line.temp_base = 20.0
    line.temp_oper = 20.0
    line.tolerance = 10.0
    grid.add_line(line)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    line.temp_oper_prof.set(arr=np.array([20.0, 40.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None, apply_temperature=True,
                                             branch_tolerance_mode=tolerance_mode)
    if tolerance_mode == vge.BranchImpedanceMode.Lower:
        factor: float = 0.9
    elif tolerance_mode == vge.BranchImpedanceMode.Upper:
        factor = 1.1
    else:
        factor = 1.0
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx,
                                    apply_temperature=True, branch_tolerance_mode=tolerance_mode)
        temperature: float = 20.0 if t_idx == 0 else 40.0
        assert numerical.passive_branch_data.R[0] == pytest.approx(
            0.1 * (1.0 + 0.004 * (temperature - 20.0)) * factor)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, apply_temperature=True,
                                                 branch_tolerance_mode=tolerance_mode)
        np.testing.assert_array_equal(numerical.passive_branch_data.R, reference.passive_branch_data.R)


def test_transformer_operating_temperature_profile() -> None:
    """Transformer resistance retains its tap correction while temperature changes.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A", Vnom=110.0))
    bus_b: Bus = grid.add_bus(Bus(name="B", Vnom=20.0))
    transformer = vge.Transformer2W(bus_from=bus_a, bus_to=bus_b, HV=110.0, LV=20.0, r=0.1, x=0.2)
    transformer.alpha = 0.004
    transformer.temp_base = 20.0
    transformer.temp_oper = 20.0
    grid.add_transformer2w(transformer)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    transformer.temp_oper_prof.set(arr=np.array([20.0, 40.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None, apply_temperature=True)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, apply_temperature=True)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, apply_temperature=True)
        np.testing.assert_array_equal(numerical.passive_branch_data.R, reference.passive_branch_data.R)
        np.testing.assert_array_equal(numerical.passive_branch_data.X, reference.passive_branch_data.X)


def test_generator_profile_update_preserves_installed_power() -> None:
    """Generator refreshes neither duplicate installed power nor replace static ratings.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    generator: Generator = Generator(name="generator", P=3.0, Snom=20.0)
    grid.add_generator(bus=bus, api_obj=generator)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    generator.P_prof.set(arr=np.array([3.0, 7.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    generator.Snom = 30.0
    for t_idx in (1, 0, 1):
        numerical.bus_data.q_shared_total.fill(0.0)
        numerical.bus_data.q_fixed.fill(0.0)
        numerical.bus_data.srap_available_power.fill(0.0)
        update_generator_data(data=numerical.generator_data, circuit=grid, bus_dict={bus: 0},
                           bus_voltage_used=np.zeros(1, dtype=bool), bus_data=numerical.bus_data,
                           t_idx=t_idx, scn_idx=0, logger=Logger())
        assert numerical.generator_data.p[0] == (3.0 if t_idx == 0 else 7.0)
        assert numerical.generator_data.snom[0] == 20.0
        assert numerical.bus_data.installed_power[0] == 20.0


@pytest.mark.parametrize("fill_three_phase", (False, True))
@pytest.mark.parametrize("initial_t_idx", (None, 0))
def test_circuit_updates_match_fresh_compilation(fill_three_phase: bool, initial_t_idx: int | None) -> None:
    """Repeated updates reproduce fresh numerical circuit results at each step.

    :param fill_three_phase: Compile phase-domain data as well as scalar values.
    :param initial_t_idx: Start from either the snapshot or the first time step.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A", is_slack=True))
    bus_b: Bus = grid.add_bus(Bus(name="B"))
    line: Line = Line(bus_from=bus_a, bus_to=bus_b, r=0.01, x=0.1, rate=10.0)
    generator: Generator = Generator(name="generator", P=3.0, Snom=20.0)
    load: Load = Load(name="load", P=3.0, Q=1.0)
    grid.add_line(line)
    grid.add_generator(bus=bus_a, api_obj=generator)
    grid.add_load(bus=bus_b, api_obj=load)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    generator.P_prof.set(arr=np.array([3.0, 7.0]))
    load.P_prof.set(arr=np.array([3.0, 7.0]))
    load.Q_prof.set(arr=np.array([1.0, 2.0]))
    line.rate_prof.set(arr=np.array([10.0, 20.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=initial_t_idx, fill_three_phase=fill_three_phase)
    load_power: np.ndarray = numerical.load_data.S
    bus_voltage: np.ndarray = numerical.bus_data.Vbus
    branch_rating: np.ndarray = numerical.passive_branch_data.rates
    for t_idx in (1, 0, 1, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, fill_three_phase=fill_three_phase)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, fill_three_phase=fill_three_phase)
        same, logger = numerical.compare(reference)
        assert same, str(logger)
        assert numerical.t_idx == t_idx
        assert numerical.load_data.S is load_power
        assert numerical.bus_data.Vbus is bus_voltage
        assert numerical.passive_branch_data.rates is branch_rating
        np.testing.assert_allclose(numerical.bus_data.q_fixed, reference.bus_data.q_fixed)
        np.testing.assert_allclose(numerical.bus_data.q_shared_total, reference.bus_data.q_shared_total)
        np.testing.assert_allclose(numerical.bus_data.installed_power, reference.bus_data.installed_power)
        np.testing.assert_allclose(numerical.load_data.S3_star, reference.load_data.S3_star)
        np.testing.assert_allclose(numerical.generator_data.p3_star, reference.generator_data.p3_star)


@pytest.mark.parametrize("fill_three_phase", (False, True))
def test_injection_device_profiles_match_fresh_compilation(fill_three_phase: bool) -> None:
    """Shunts, static generation and batteries do not accumulate across updates.

    :param fill_three_phase: Include phase-domain injection data.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus", is_slack=True))
    fixed_shunt = vge.Shunt(name="fixed", G=0.2, B=1.0)
    controlled_shunt = vge.ControllableShunt(name="controlled", G=0.1, B=0.5)
    static_generator = vge.StaticGenerator(name="static", P=4.0, Q=1.0)
    battery = vge.Battery(name="battery", P=2.0, Snom=10.0)
    grid.add_shunt(bus, fixed_shunt)
    grid.add_controllable_shunt(bus, controlled_shunt)
    grid.add_static_generator(bus, static_generator)
    grid.add_battery(bus, battery)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    fixed_shunt.B_prof.set(arr=np.array([1.0, 3.0]))
    controlled_shunt.active_prof.set(arr=np.array([True, False], dtype=bool))
    static_generator.P_prof.set(arr=np.array([4.0, 7.0]))
    static_generator.active_prof.set(arr=np.array([True, False], dtype=bool))
    battery.P_prof.set(arr=np.array([2.0, 5.0]))
    battery.active_prof.set(arr=np.array([True, False], dtype=bool))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None, fill_three_phase=fill_three_phase)
    for t_idx in (1, 0, 1, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, fill_three_phase=fill_three_phase)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, fill_three_phase=fill_three_phase)
        np.testing.assert_array_equal(numerical.shunt_data.Y, reference.shunt_data.Y)
        np.testing.assert_array_equal(numerical.shunt_data.Y3_star, reference.shunt_data.Y3_star)
        np.testing.assert_allclose(numerical.shunt_data.Y3_star, reference.shunt_data.Y3_star)
        np.testing.assert_allclose(numerical.shunt_data.active, reference.shunt_data.active)
        np.testing.assert_allclose(numerical.load_data.S, reference.load_data.S)
        np.testing.assert_allclose(numerical.load_data.S3_star, reference.load_data.S3_star)
        np.testing.assert_allclose(numerical.battery_data.p, reference.battery_data.p)
        np.testing.assert_array_equal(numerical.battery_data.active, reference.battery_data.active)
        np.testing.assert_array_equal(numerical.load_data.active, reference.load_data.active)
        np.testing.assert_allclose(numerical.bus_data.q_fixed, reference.bus_data.q_fixed)
        np.testing.assert_allclose(numerical.bus_data.b_fixed, reference.bus_data.b_fixed)


def test_fluid_profiles_match_fresh_compilation() -> None:
    """Fluid nodes, paths and injection devices follow repeated profile changes.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    generator: Generator = Generator(name="hydro", P=1.0)
    grid.add_generator(bus, generator)
    upper = vge.FluidNode(name="upper", inflow=2.0, max_level=10.0)
    lower = vge.FluidNode(name="lower", max_level=10.0)
    grid.add_fluid_node(upper)
    grid.add_fluid_node(lower)
    path = vge.FluidPath(name="path", source=upper, target=lower, max_flow=5.0)
    turbine = vge.FluidTurbine(name="turbine", plant=upper, generator=generator,
                               efficiency=0.9, max_flow_rate=4.0)
    pump = vge.FluidPump(name="pump", reservoir=upper, generator=generator,
                         efficiency=0.8, max_flow_rate=3.0)
    p2x = vge.FluidP2x(name="p2x", plant=upper, generator=generator,
                       efficiency=0.7, max_flow_rate=2.0)
    grid.add_fluid_path(path)
    grid.add_fluid_turbine(upper, turbine)
    grid.add_fluid_pump(upper, pump)
    grid.add_fluid_p2x(upper, p2x)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    upper.inflow_prof.set(arr=np.array([2.0, 6.0]))
    path.max_flow_prof.set(arr=np.array([5.0, 8.0]))
    turbine.efficiency_prof.set(arr=np.array([0.9, 0.8]))
    pump.max_flow_rate_prof.set(arr=np.array([3.0, 4.0]))
    p2x.efficiency_prof.set(arr=np.array([0.7, 0.6]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx)
        np.testing.assert_allclose(numerical.fluid_node_data.inflow, reference.fluid_node_data.inflow)
        np.testing.assert_allclose(numerical.fluid_path_data.max_flow, reference.fluid_path_data.max_flow)
        np.testing.assert_allclose(numerical.fluid_turbine_data.efficiency, reference.fluid_turbine_data.efficiency)
        np.testing.assert_allclose(numerical.fluid_pump_data.max_flow_rate, reference.fluid_pump_data.max_flow_rate)
        np.testing.assert_allclose(numerical.fluid_p2x_data.efficiency, reference.fluid_p2x_data.efficiency)


def test_invalid_fluid_links_remain_compacted() -> None:
    """Missing links keep their original exclusion and cannot become valid silently.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    generator: Generator = Generator(name="hydro")
    grid.add_generator(bus, generator)
    node = vge.FluidNode(name="reservoir", max_level=10.0)
    grid.add_fluid_node(node)
    missing = vge.FluidTurbine(name="missing", plant=node, generator=None)
    valid = vge.FluidTurbine(name="valid", plant=node, generator=generator, efficiency=0.9)
    grid.add_fluid_turbine(node, missing)
    grid.add_fluid_turbine(node, valid)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    valid.efficiency_prof.set(arr=np.array([0.9, 0.8]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    assert numerical.fluid_turbine_data.nelm == 1
    assert numerical.fluid_turbine_data.efficiency[0] == pytest.approx(0.8)
    missing.generator = generator
    with pytest.raises(ValueError):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=0)
    assert numerical.t_idx == 1


def test_update_rejects_invalid_time_and_changed_device_count() -> None:
    """Reject invalid requests before altering the existing numerical data.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    grid.add_bus(Bus(name="bus"))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    for t_idx in (None, -1, 2):
        with pytest.raises(ValueError):
            update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx)
        assert numerical.t_idx == 0
    with pytest.raises(ValueError):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1, scn_idx=1)
    with pytest.raises(ValueError):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1, fill_three_phase=True)
    assert numerical.t_idx == 0
    grid.add_bus(Bus(name="new"))
    with pytest.raises(ValueError):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    assert numerical.t_idx == 0


def test_update_rejects_changed_connections_without_mutation() -> None:
    """Changing a connection requires a fresh compilation even when counts match.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A"))
    bus_b: Bus = grid.add_bus(Bus(name="B"))
    load: Load = Load(P=1.0)
    grid.add_load(bus_a, load)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    load.bus = bus_b
    with pytest.raises(ValueError):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    assert numerical.t_idx == 0
    assert numerical.load_data.bus_idx[0] == 0


def test_update_preserves_compiled_static_values() -> None:
    """Changes to unprofiled source fields do not overwrite numerical fields.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A"))
    bus_b: Bus = grid.add_bus(Bus(name="B"))
    line: Line = Line(name="line", bus_from=bus_a, bus_to=bus_b, r=0.01, x=0.1)
    load: Load = Load(name="load", P=2.0)
    grid.add_line(line)
    grid.add_load(bus_b, load)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    load.P_prof.set(arr=np.array([2.0, 4.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    bus_a.name = "changed bus"
    line.R = 0.5
    line.name = "changed line"
    load.name = "changed load"
    update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    assert numerical.bus_data.names[0] == "A"
    assert numerical.passive_branch_data.names[0] == "line"
    assert numerical.passive_branch_data.R[0] == 0.01
    assert numerical.load_data.names[0] == "load"
    assert numerical.load_data.S[0].real == 4.0


def test_update_uses_compiled_bus_type_for_droop_validation() -> None:
    """Control validation uses the bus type stored in the numerical circuit.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="AC bus"))
    generator = vge.StaticGenerator(name="droop", P=1.0, Snom=10.0, droop=3.0,
                                    control_mode=vge.StaticGeneratorControlMode.QVDroop)
    grid.add_static_generator(bus, generator)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None)
    bus.is_dc = True
    update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    assert not numerical.bus_data.is_dc[0]
    assert numerical.load_data.q_droop[0] == pytest.approx(3.0)


def test_discrete_shunt_reuses_compiled_step_ladder() -> None:
    """Refreshing a shunt keeps the compiled ladder when static source data changes.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    shunt = vge.ControllableShunt(number_of_steps=2, step=1, b_per_step=2.0,
                                  control_mode=vge.ShuntControlMode.Discrete)
    grid.add_controllable_shunt(bus, shunt)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    original_y: complex = numerical.shunt_data.Y[0]
    shunt.step = 0
    update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    assert numerical.shunt_data.Y[0] == original_y


@pytest.mark.parametrize("fill_three_phase", (False, True))
def test_discrete_shunt_step_profile_updates_ladder(fill_three_phase: bool) -> None:
    """The shunt step profile selects the corresponding compiled ladder entry.

    :param fill_three_phase: Include phase-domain shunt admittance.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    shunt = vge.ControllableShunt(number_of_steps=2, step=0, b_per_step=2.0,
                                  control_mode=vge.ShuntControlMode.Discrete)
    grid.add_controllable_shunt(bus, shunt)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    shunt.step_prof.set(arr=np.array([0, 2], dtype=int))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0, fill_three_phase=fill_three_phase)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, fill_three_phase=fill_three_phase)
        expected_step: int = 0 if t_idx == 0 else 2
        assert numerical.shunt_data.step[0] == expected_step
        assert numerical.shunt_data.Y[0].imag == pytest.approx(2.0 * expected_step)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, fill_three_phase=fill_three_phase)
        np.testing.assert_allclose(numerical.shunt_data.Y, reference.shunt_data.Y)
        np.testing.assert_array_equal(numerical.shunt_data.step, reference.shunt_data.step)
        if fill_three_phase:
            assert numerical.shunt_data.Y3_star[1, 1].imag == pytest.approx(2.0 * expected_step / 3.0)
        else:
            pass


@pytest.mark.parametrize("fill_three_phase", (False, True))
def test_snapshot_update_equals_time_compilation_for_scenarios(fill_three_phase: bool) -> None:
    """Every time and scenario reproduces the full step and temperature compilation.

    :param fill_three_phase: Include phase-domain shunt admittance.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A"))
    bus_b: Bus = grid.add_bus(Bus(name="B"))
    line: Line = Line(bus_from=bus_a, bus_to=bus_b, r=0.1, x=0.2)
    line.alpha = 0.004
    line.temp_base = 20.0
    line.temp_oper = 20.0
    shunt = vge.ControllableShunt(number_of_steps=2, step=0, b_per_step=2.0,
                                  control_mode=vge.ShuntControlMode.Discrete)
    grid.add_line(line)
    grid.add_controllable_shunt(bus_b, shunt)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    grid.add_scenario(vge.StochasticScenario(name="alternative"))
    shunt.step_prof.set_at(time_index=0, scn_idx=0, value=1)
    shunt.step_prof.set_at(time_index=1, scn_idx=0, value=2)
    shunt.step_prof.set_at(time_index=0, scn_idx=1, value=2)
    shunt.step_prof.set_at(time_index=1, scn_idx=1, value=1)
    line.temp_oper_prof.set_at(time_index=0, scn_idx=0, value=30.0)
    line.temp_oper_prof.set_at(time_index=1, scn_idx=0, value=40.0)
    line.temp_oper_prof.set_at(time_index=0, scn_idx=1, value=50.0)
    line.temp_oper_prof.set_at(time_index=1, scn_idx=1, value=60.0)
    for scn_idx in (0, 1):
        for t_idx in (0, 1):
            numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None, apply_temperature=True,
                                                     fill_three_phase=fill_three_phase)
            update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, scn_idx=scn_idx,
                                        apply_temperature=True, fill_three_phase=fill_three_phase)
            reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, scn_idx=scn_idx,
                                                     apply_temperature=True, fill_three_phase=fill_three_phase)
            np.testing.assert_array_equal(numerical.shunt_data.step, reference.shunt_data.step)
            np.testing.assert_array_equal(numerical.shunt_data.Y, reference.shunt_data.Y)
            np.testing.assert_array_equal(numerical.shunt_data.Y3_star, reference.shunt_data.Y3_star)
            np.testing.assert_array_equal(numerical.passive_branch_data.R, reference.passive_branch_data.R)
            np.testing.assert_array_equal(numerical.bus_data.b_fixed, reference.bus_data.b_fixed)


def test_converter_profiles_match_fresh_compilation() -> None:
    """Converter ratings and control targets are rebuilt for each profile step.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    ac_a: Bus = grid.add_bus(Bus(name="AC A", is_slack=True))
    ac_b: Bus = grid.add_bus(Bus(name="AC B"))
    dc: Bus = grid.add_bus(Bus(name="DC", is_dc=True))
    converter = vge.VSC(bus_from=dc, bus_to=ac_a,
                        control1=vge.ConverterControlType.Pac,
                        control2=vge.ConverterControlType.Vm_dc)
    hvdc = vge.HvdcLine(bus_from=ac_a, bus_to=ac_b, Pset=2.0, rate=20.0)
    grid.add_vsc(converter)
    grid.add_hvdc(hvdc)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    converter.control1_val_prof.set(arr=np.array([2.0, 5.0]))
    converter.control1_prof.set_at(time_index=1, scn_idx=0, value=vge.ConverterControlType.Vm_ac)
    converter.rate_prof.set(arr=np.array([10.0, 30.0]))
    hvdc.Pset_prof.set(arr=np.array([2.0, 4.0]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    hvdc_control_mode: np.ndarray = numerical.hvdc_data.control_mode_int.copy()
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx)
        np.testing.assert_allclose(numerical.converter_data.control1_val, reference.converter_data.control1_val)
        np.testing.assert_allclose(numerical.converter_data.control1_bus_idx, reference.converter_data.control1_bus_idx)
        np.testing.assert_allclose(numerical.converter_data.rates, reference.converter_data.rates)
        np.testing.assert_allclose(numerical.hvdc_data.Pset, reference.hvdc_data.Pset)
        np.testing.assert_array_equal(numerical.hvdc_data.control_mode_int, hvdc_control_mode)
        np.testing.assert_allclose(numerical.bus_data.Vbus, reference.bus_data.Vbus)


def test_update_selects_requested_scenario() -> None:
    """Switching scenarios at one time index refreshes the corresponding profile column.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    load: Load = Load(name="load", P=2.0)
    grid.add_load(bus, load)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    grid.add_scenario(vge.StochasticScenario(name="alternative"))
    load.P_prof.set_at(time_index=1, scn_idx=1, value=9.0)
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    for scn_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1, scn_idx=scn_idx)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=1, scn_idx=scn_idx)
        np.testing.assert_allclose(numerical.load_data.S, reference.load_data.S)


def test_generator_control_profile_transitions() -> None:
    """Reactive contributions and bus modes follow generator control transitions.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    generator: Generator = Generator(P=5.0, Q=2.0)
    grid.add_generator(bus, generator)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    generator.control_mode_prof.set_at(time_index=0, scn_idx=0, value=vge.GeneratorControlMode.V)
    generator.control_mode_prof.set_at(time_index=1, scn_idx=0, value=vge.GeneratorControlMode.Q)
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx)
        np.testing.assert_allclose(numerical.generator_data.q, reference.generator_data.q)
        np.testing.assert_allclose(numerical.generator_data.q_share, reference.generator_data.q_share)
        np.testing.assert_allclose(numerical.bus_data.q_fixed, reference.bus_data.q_fixed)
        np.testing.assert_allclose(numerical.bus_data.q_shared_total, reference.bus_data.q_shared_total)
        np.testing.assert_array_equal(numerical.bus_data.bus_types, reference.bus_data.bus_types)


def test_transformer_tap_profiles_match_fresh_compilation() -> None:
    """Tap and voltage seed updates agree with a fresh transformer compilation.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_a: Bus = grid.add_bus(Bus(name="A", Vnom=110.0, is_slack=True))
    bus_b: Bus = grid.add_bus(Bus(name="B", Vnom=20.0))
    transformer = vge.Transformer2W(bus_from=bus_a, bus_to=bus_b, HV=110.0, LV=20.0,
                                    r=0.01, x=0.1, tap_module=1.0, tap_phase=0.0)
    grid.add_transformer2w(transformer)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    transformer.tap_module_prof.set(arr=np.array([1.0, 1.1]))
    transformer.tap_phase_prof.set(arr=np.array([0.0, 0.1]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx)
        np.testing.assert_allclose(numerical.active_branch_data.tap_module, reference.active_branch_data.tap_module)
        np.testing.assert_allclose(numerical.active_branch_data.tap_angle, reference.active_branch_data.tap_angle)
        np.testing.assert_allclose(numerical.bus_data.Vbus, reference.bus_data.Vbus)


def test_stored_voltage_guess_profiles_match_fresh_compilation() -> None:
    """Stored voltage magnitude and angle profiles are used at each time step.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    bus.Vm0_prof.set(arr=np.array([1.0, 0.95]))
    bus.Va0_prof.set(arr=np.array([0.0, 0.2]))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0, use_stored_guess=True)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, use_stored_guess=True)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, use_stored_guess=True)
        np.testing.assert_allclose(numerical.bus_data.Vbus, reference.bus_data.Vbus)


def test_update_with_opf_dispatch() -> None:
    """Time-indexed OPF overrides are applied just as in fresh compilation.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="bus"))
    grid.add_generator(bus, Generator(name="generator", P=5.0))
    grid.add_load(bus, Load(name="load", P=3.0))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    empty_names: np.ndarray = np.array([], dtype=str)
    empty_indices: np.ndarray = np.array([], dtype=int)
    opf: OptimalPowerFlowResults = OptimalPowerFlowResults(
        bus_names=np.array(["bus"]), branch_names=empty_names, load_names=np.array(["load"]),
        generator_names=np.array(["generator"]), shunt_like_names=empty_names, battery_names=empty_names,
        hvdc_names=empty_names, vsc_names=empty_names, bus_types=np.array([1], dtype=int),
        area_names=empty_names, fluid_node_names=empty_names, fluid_path_names=empty_names,
        fluid_inj_names=empty_names, F=empty_indices, T=empty_indices, F_hvdc=empty_indices,
        T_hvdc=empty_indices, bus_area_indices=np.array([0], dtype=int))
    opf.generator_power = np.array([[4.0], [7.0]])
    opf.generator_shedding = np.array([[0.5], [1.0]])
    opf.load_shedding = np.array([[0.25], [0.75]])
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0, opf_results=opf)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx, opf_results=opf)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx, opf_results=opf)
        np.testing.assert_allclose(numerical.generator_data.p, reference.generator_data.p)
        np.testing.assert_allclose(numerical.load_data.S, reference.load_data.S)


@pytest.mark.parametrize("filename", ("case14.gridcal", "IEEE57.gridcal", "hydro_simple1.gridcal",
                                       "fubm_caseHVDC_vt.gridcal", "Controllable_shunt_example.gridcal"))
def test_existing_grid_fixtures_match_fresh_compilation(filename: str) -> None:
    """Compare real grid fixtures over repeated profile updates.

    :param filename: Name of the checked-in grid fixture.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / filename
    grid: MultiCircuit = vge.open_file(str(path))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    for load in grid.get_loads():
        load.P_prof.set_at(time_index=1, scn_idx=0, value=load.P * 1.2)
    for generator in grid.get_generators():
        generator.P_prof.set_at(time_index=1, scn_idx=0, value=generator.P * 0.8)
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=None)
    for t_idx in (1, 0, 1):
        update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=t_idx)
        reference = compile_numerical_circuit_at(circuit=grid, t_idx=t_idx)
        same, logger = numerical.compare(reference, tol=0.0)
        assert same, str(logger)
        np.testing.assert_allclose(numerical.bus_data.q_fixed, reference.bus_data.q_fixed)
        np.testing.assert_allclose(numerical.bus_data.q_shared_total, reference.bus_data.q_shared_total)
        np.testing.assert_allclose(numerical.bus_data.b_fixed, reference.bus_data.b_fixed)
        np.testing.assert_allclose(numerical.bus_data.ii_fixed, reference.bus_data.ii_fixed)
        np.testing.assert_allclose(numerical.bus_data.Vbus, reference.bus_data.Vbus)
        pairs: list[tuple[np.ndarray, np.ndarray]] = [
            (numerical.bus_data.active, reference.bus_data.active),
            (numerical.bus_data.Vmin, reference.bus_data.Vmin),
            (numerical.bus_data.Vmax, reference.bus_data.Vmax),
            (numerical.bus_data.srap_available_power, reference.bus_data.srap_available_power),
            (numerical.generator_data.p, reference.generator_data.p),
            (numerical.generator_data.q, reference.generator_data.q),
            (numerical.generator_data.v, reference.generator_data.v),
            (numerical.generator_data.pmin, reference.generator_data.pmin),
            (numerical.generator_data.pmax, reference.generator_data.pmax),
            (numerical.generator_data.qmin, reference.generator_data.qmin),
            (numerical.generator_data.qmax, reference.generator_data.qmax),
            (numerical.generator_data.q_share, reference.generator_data.q_share),
            (numerical.battery_data.p, reference.battery_data.p),
            (numerical.battery_data.q, reference.battery_data.q),
            (numerical.load_data.S, reference.load_data.S),
            (numerical.load_data.I, reference.load_data.I),
            (numerical.load_data.Y, reference.load_data.Y),
            (numerical.shunt_data.Y, reference.shunt_data.Y),
            (numerical.passive_branch_data.rates, reference.passive_branch_data.rates),
            (numerical.passive_branch_data.contingency_rates, reference.passive_branch_data.contingency_rates),
            (numerical.passive_branch_data.protection_rates, reference.passive_branch_data.protection_rates),
            (numerical.active_branch_data.tap_module, reference.active_branch_data.tap_module),
            (numerical.active_branch_data.tap_angle, reference.active_branch_data.tap_angle),
            (numerical.hvdc_data.Pset, reference.hvdc_data.Pset),
            (numerical.converter_data.control1_val, reference.converter_data.control1_val),
            (numerical.converter_data.control2_val, reference.converter_data.control2_val),
            (numerical.fluid_node_data.inflow, reference.fluid_node_data.inflow),
            (numerical.fluid_path_data.max_flow, reference.fluid_path_data.max_flow),
            (numerical.fluid_turbine_data.efficiency, reference.fluid_turbine_data.efficiency),
            (numerical.fluid_pump_data.efficiency, reference.fluid_pump_data.efficiency),
            (numerical.fluid_p2x_data.efficiency, reference.fluid_p2x_data.efficiency),
        ]
        for actual, expected in pairs:
            np.testing.assert_array_equal(actual, expected)


def test_updated_circuit_produces_same_power_flow() -> None:
    """A solved updated IEEE 14 case agrees with solving a fresh compilation.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / "case14.gridcal"
    grid: MultiCircuit = vge.open_file(str(path))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    for load in grid.get_loads():
        load.P_prof.set_at(time_index=1, scn_idx=0, value=load.P * 1.1)
        load.Q_prof.set_at(time_index=1, scn_idx=0, value=load.Q * 1.1)
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    update_numerical_circuit_at(nc=numerical, circuit=grid, t_idx=1)
    reference = compile_numerical_circuit_at(circuit=grid, t_idx=1)
    options = vge.PowerFlowOptions(solver_type=vge.SolverType.NR)
    actual = multi_island_pf_nc(nc=numerical.copy(), options=options)
    expected = multi_island_pf_nc(nc=reference, options=options)
    assert actual.converged
    assert expected.converged
    np.testing.assert_allclose(actual.voltage, expected.voltage, atol=1e-9)
    np.testing.assert_allclose(actual.Sf, expected.Sf, atol=1e-7)
