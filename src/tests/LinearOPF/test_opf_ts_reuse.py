# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Time-series OPF results match independently compiled time steps."""
from pathlib import Path
import numpy as np
import VeraGridEngine.api as vge

from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_ts import run_linear_opf_ts
from VeraGridEngine.Simulations.OPF.ac_opf_worker import run_nonlinear_opf
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Simulations.LinearFactors.linear_analysis import LinearAnalysis


def build_profiled_case() -> vge.MultiCircuit:
    """Load a realistic case with different demand at each time and scenario.

    :return: Grid with three time steps and two scenarios.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / "case14.gridcal"
    grid: vge.MultiCircuit = vge.open_file(str(path))
    grid.create_profiles(steps=3, step_length=1, step_unit="h")
    grid.add_scenario(vge.StochasticScenario(name="alternative"))
    for load in grid.get_loads():
        for t_idx, factor in enumerate((1.0, 0.95, 1.05)):
            load.P_prof.set_at(time_index=t_idx, scn_idx=1, value=load.P * factor)
            load.Q_prof.set_at(time_index=t_idx, scn_idx=1, value=load.Q * factor)
    return grid


def test_linear_time_series_matches_independent_full_compilations() -> None:
    """A multi-step LP produces the same results as independently compiled steps.

    :return: None.
    """
    grid: vge.MultiCircuit = build_profiled_case()
    time_indices: np.ndarray = np.array([2, 0, 1], dtype=int)
    combined, _ = run_linear_opf_ts(grid=grid, time_indices=time_indices, scn_idx=1)
    compiled, _ = run_linear_opf_ts(grid=grid, time_indices=time_indices, scn_idx=1,
                                     use_numerical_circuit_update=False)
    assert combined.acceptable_solution
    assert compiled.acceptable_solution
    np.testing.assert_allclose(combined.gen_vars.p, compiled.gen_vars.p, atol=1e-6)
    np.testing.assert_allclose(combined.branch_vars.flows, compiled.branch_vars.flows, atol=1e-6)
    for local_idx, t_idx in enumerate(time_indices):
        separate, _ = run_linear_opf_ts(grid=grid, time_indices=np.array([t_idx]), scn_idx=1)
        assert separate.acceptable_solution
        np.testing.assert_allclose(combined.gen_vars.p[local_idx], separate.gen_vars.p[0], atol=1e-6)
        np.testing.assert_allclose(combined.load_vars.p[local_idx], separate.load_vars.p[0], atol=1e-6)
        np.testing.assert_allclose(combined.branch_vars.flows[local_idx], separate.branch_vars.flows[0], atol=1e-6)


def test_linear_reuse_tracks_generator_and_branch_profiles() -> None:
    """Generator limits, cost and branch ratings apply to their own time step.

    :return: None.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit()
    source: vge.Bus = grid.add_bus(vge.Bus(name="source", is_slack=True))
    target: vge.Bus = grid.add_bus(vge.Bus(name="target"))
    line: vge.Line = vge.Line(bus_from=source, bus_to=target, r=0.01, x=0.1, rate=20.0)
    cheap: vge.Generator = vge.Generator(name="cheap", Pmax=30.0, Cost=10.0, enabled_dispatch=True)
    backup: vge.Generator = vge.Generator(name="backup", Pmax=30.0, Cost=50.0, enabled_dispatch=True)
    load: vge.Load = vge.Load(name="load", P=15.0, Cost=10000.0)
    grid.add_line(line)
    grid.add_generator(source, cheap)
    grid.add_generator(target, backup)
    grid.add_load(target, load)
    grid.create_profiles(steps=3, step_length=1, step_unit="h")
    line.rate_prof.set(arr=np.array([20.0, 5.0, 20.0]))
    cheap.Pmax_prof.set(arr=np.array([30.0, 30.0, 8.0]))
    cheap.Cost_prof.set(arr=np.array([10.0, 10.0, 60.0]))
    combined, _ = run_linear_opf_ts(grid=grid, time_indices=np.array([0, 1, 2]), scn_idx=0)
    assert combined.acceptable_solution
    for t_idx in range(3):
        separate, _ = run_linear_opf_ts(grid=grid, time_indices=np.array([t_idx]), scn_idx=0)
        assert separate.acceptable_solution
        np.testing.assert_allclose(combined.gen_vars.p[t_idx], separate.gen_vars.p[0], atol=1e-6)
        np.testing.assert_allclose(combined.branch_vars.flows[t_idx], separate.branch_vars.flows[0], atol=1e-6)


def test_linear_contingency_recompiles_after_topology_reduction() -> None:
    """Contingency reduction must not pass a remapped circuit to the next update.

    :return: None.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit()
    bus_a: vge.Bus = grid.add_bus(vge.Bus(name="a", is_slack=True))
    bus_b: vge.Bus = grid.add_bus(vge.Bus(name="b"))
    bus_c: vge.Bus = grid.add_bus(vge.Bus(name="c"))
    grid.add_generator(bus_a, vge.Generator(Pmax=50.0, Cost=10.0, enabled_dispatch=True))
    grid.add_load(bus_c, vge.Load(P=10.0, Cost=10000.0))
    switch: vge.Switch = vge.Switch(bus_from=bus_a, bus_to=bus_b)
    grid.add_switch(switch)
    line: vge.Line = vge.Line(bus_from=bus_b, bus_to=bus_c, r=0.01, x=0.1, rate=50.0)
    grid.add_line(line)
    grid.add_line(vge.Line(bus_from=bus_a, bus_to=bus_c, r=0.02, x=0.2, rate=50.0))
    group: vge.ContingencyGroup = vge.ContingencyGroup(name="line")
    grid.add_contingency_group(group)
    grid.add_contingency(vge.Contingency(device=line, group=group))
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    switch.active_prof.set(arr=np.array([True, False], dtype=bool))
    numerical = compile_numerical_circuit_at(circuit=grid, t_idx=0)
    LinearAnalysis(nc=numerical)
    assert numerical.topology_performed
    combined, _ = run_linear_opf_ts(grid=grid, time_indices=np.array([0, 1]), scn_idx=0,
                                     consider_contingencies=True)
    separate, _ = run_linear_opf_ts(grid=grid, time_indices=np.array([0]), scn_idx=0,
                                     consider_contingencies=True)
    assert combined.acceptable_solution == separate.acceptable_solution


def test_nonlinear_time_series_matches_independent_full_compilations() -> None:
    """The nonlinear time-series results match independent solves at each step.

    :return: None.
    """
    grid: vge.MultiCircuit = build_profiled_case()
    time_indices: np.ndarray = np.array([2, 0], dtype=int)
    for branch in grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True):
        branch.monitor_loading = True
    options: vge.OptimalPowerFlowOptions = vge.OptimalPowerFlowOptions(
        solver=vge.SolverType.NONLINEAR_OPF, ips_tolerance=1e-7, ips_iterations=100)
    driver: vge.OptimalPowerFlowTimeSeriesDriver = vge.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=time_indices, scn_idx=1)
    driver.run()
    options_without_update: vge.OptimalPowerFlowOptions = vge.OptimalPowerFlowOptions(
        solver=vge.SolverType.NONLINEAR_OPF, ips_tolerance=1e-7, ips_iterations=100,
        use_numerical_circuit_update=False)
    compiled_driver: vge.OptimalPowerFlowTimeSeriesDriver = vge.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options_without_update, time_indices=time_indices, scn_idx=1)
    compiled_driver.run()
    np.testing.assert_array_equal(driver.results.converged, compiled_driver.results.converged)
    np.testing.assert_allclose(driver.results.generator_power, compiled_driver.results.generator_power, atol=1e-6)
    np.testing.assert_allclose(driver.results.voltage, compiled_driver.results.voltage, atol=1e-7)
    for local_idx, t_idx in enumerate(time_indices):
        separate = run_nonlinear_opf(grid=grid, opf_options=options, t_idx=t_idx, scn_idx=1)
        assert separate.converged
        assert driver.results.converged[local_idx] == separate.converged
        np.testing.assert_allclose(driver.results.generator_power[local_idx], separate.Pg * grid.Sbase,
                                   rtol=1e-7, atol=1e-6)
        np.testing.assert_allclose(driver.results.voltage[local_idx], separate.V, rtol=1e-7, atol=1e-7)
        np.testing.assert_allclose(driver.results.Sf[local_idx], separate.Sf * grid.Sbase,
                                   rtol=1e-7, atol=1e-6)


def test_nonlinear_recompiles_after_topology_reduction() -> None:
    """A previously closed ideal switch cannot leave the next step remapped.

    :return: None.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit()
    bus_a: vge.Bus = grid.add_bus(vge.Bus(name="a", Vnom=10.0, is_slack=True))
    bus_b: vge.Bus = grid.add_bus(vge.Bus(name="b", Vnom=10.0))
    bus_c: vge.Bus = grid.add_bus(vge.Bus(name="c", Vnom=10.0))
    grid.add_generator(bus_a, vge.Generator(P=10.0, Pmin=0.0, Pmax=50.0, Qmin=-100.0,
                                           Qmax=100.0, Snom=100.0, Cost=10.0, enabled_dispatch=True))
    grid.add_load(bus_c, vge.Load(P=10.0, Q=2.0))
    switch: vge.Switch = vge.Switch(bus_from=bus_a, bus_to=bus_b)
    grid.add_switch(switch)
    grid.add_line(vge.Line(bus_from=bus_b, bus_to=bus_c, r=0.01, x=0.1, rate=50.0))
    grid.add_line(vge.Line(bus_from=bus_a, bus_to=bus_c, r=0.02, x=0.2, rate=50.0))
    for branch in grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True):
        branch.monitor_loading = True
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    switch.active_prof.set(arr=np.array([True, False], dtype=bool))
    options: vge.OptimalPowerFlowOptions = vge.OptimalPowerFlowOptions(
        solver=vge.SolverType.NONLINEAR_OPF, ips_tolerance=1e-7, ips_iterations=100)
    driver: vge.OptimalPowerFlowTimeSeriesDriver = vge.OptimalPowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=np.array([0, 1]), scn_idx=0)
    driver.run()
    for t_idx in (0, 1):
        separate = run_nonlinear_opf(grid=grid, opf_options=options, t_idx=t_idx, scn_idx=0)
        assert driver.results.converged[t_idx] == separate.converged
        np.testing.assert_allclose(driver.results.voltage[t_idx], separate.V, atol=1e-7)
