# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os

import numpy as np
import pytest
import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, pg
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import PfAcDcWithNegativePoles
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.newton_raphson_fx import newton_raphson_fx
from VeraGridEngine.basic_structures import Logger
from tests.NonLinearOPF.test_hvdc_units import build_hvdc_dispatch_grid
from tests.NonLinearOPF.test_controllable_shunt_units import build_shunt_support_grid, check_shunt_support_balance



def run_snapshot_nonlinear_opf(grid: vg.MultiCircuit,
                               options: vg.OptimalPowerFlowOptions,
                               engine: vg.EngineType):
    """
    Run one snapshot nonlinear OPF through the requested engine.

    :param grid: Grid to solve.
    :param options: OPF options.
    :param engine: Engine selection.
    :return: Snapshot OPF results.
    """
    driver = OptimalPowerFlowDriver(grid=grid, options=options, engine=engine)
    driver.run()
    return driver.results


def run_case14_seed_power_flow(grid: vg.MultiCircuit) -> vg.PowerFlowResults:
    """
    Build the PF seed used by the native nonlinear OPF regression.

    :param grid: Grid to solve.
    :return: Snapshot power-flow results.
    """
    pf_options = vg.PowerFlowOptions(control_q=False)
    driver = vg.PowerFlowDriver(grid=grid, options=pf_options)
    driver.run()
    return driver.results


def solve_generalized_pf(grid: vg.MultiCircuit):
    """
    Solve the trusted generalized AC/DC PF used to seed stressed AC/DC OPF.

    :param grid: Grid to solve.
    :return: PF formulation and PF solution.
    """
    options = vg.PowerFlowOptions(vg.SolverType.NR,
                                  verbose=0,
                                  control_q=False,
                                  retry_with_other_methods=False,
                                  control_taps_phase=True,
                                  max_iter=80,
                                  controls_start_tolerance=1e-6)
    nc = compile_numerical_circuit_at(grid, scn_idx=0,
                                      t_idx=None,
                                      apply_temperature=False,
                                      branch_tolerance_mode=vg.BranchImpedanceMode.Specified,
                                      use_stored_guess=False,
                                      control_taps_modules=options.control_taps_modules,
                                      control_taps_phase=options.control_taps_phase,
                                      control_remote_voltage=options.control_remote_voltage)
    island = nc.split_into_islands(consider_hvdc_as_island_links=True)[0]
    logger = Logger()
    qmax, qmin = island.get_reactive_power_limits()
    problem = PfAcDcWithNegativePoles(V0=island.bus_data.Vbus,
                                       S0=island.get_power_injections_pu(),
                                       I0=island.get_current_injections_pu(),
                                       Y0=-island.get_admittance_injections_pu(),
                                       Qmin=qmin,
                                       Qmax=qmax,
                                       nc=island,
                                       options=options,
                                       logger=logger)
    solution = newton_raphson_fx(problem=problem,
                                 tol=options.tolerance,
                                 max_iter=options.max_iter,
                                 trust=options.trust_radius,
                                 verbose=0,
                                 logger=logger)
    return problem, solution


def assert_snapshot_nonlinear_results_close(native_results,
                                            gslv_results,
                                            vm_tol: float,
                                            va_tol: float,
                                            pg_tol: float,
                                            qg_tol: float) -> None:
    """
    Compare the core nonlinear OPF state channels across engines.

    :param native_results: VeraGrid results.
    :param gslv_results: GSLV results.
    :param vm_tol: Voltage-magnitude tolerance.
    :param va_tol: Voltage-angle tolerance.
    :param pg_tol: Generator active-power tolerance.
    :param qg_tol: Generator reactive-power tolerance.
    :return: None.
    """
    assert bool(native_results.converged), f"VeraGrid nonlinear OPF failed: error={native_results.error}"
    assert bool(gslv_results.converged), f"GSLV nonlinear OPF failed: error={gslv_results.error}"

    assert np.allclose(np.abs(native_results.voltage), np.abs(gslv_results.voltage), atol=vm_tol)
    assert np.allclose(np.angle(native_results.voltage), np.angle(gslv_results.voltage), atol=va_tol)
    assert np.allclose(native_results.generator_power, gslv_results.generator_power, atol=pg_tol)
    assert np.allclose(native_results.generator_reactive_power, gslv_results.generator_reactive_power, atol=qg_tol)


def test_gslv_snapshot_nonlinear_opf_case9() -> None:
    """
    GSLV nonlinear snapshot OPF must match VeraGrid on MATPOWER case9.
    """
    if not GSLV_AVAILABLE:
        pytest.skip("Licensed pygslv is required")
    else:
        pass

    grid = vg.open_file(filename=os.path.join('data', 'grids', 'Matpower', 'case9.matpower'))
    options = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                         ips_method=vg.SolverType.NR,
                                         ips_tolerance=1e-8)
    native_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.VeraGrid)
    gslv_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.GSLV)

    assert_snapshot_nonlinear_results_close(native_results, gslv_results, 1e-4, 1e-4, 1e-4, 1e-4)


def test_gslv_snapshot_nonlinear_opf_case14() -> None:
    """
    GSLV nonlinear snapshot OPF must match VeraGrid on the seeded case14 setup.
    """
    if not GSLV_AVAILABLE:
        pytest.skip("Licensed pygslv is required")
    else:
        pass

    grid = vg.open_file(filename=os.path.join('data', 'grids', 'Matpower', 'case14.matpower'))
    pf_results = run_case14_seed_power_flow(grid=grid)
    options = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                         ips_method=vg.SolverType.NR,
                                         ips_tolerance=1e-8,
                                         ips_iterations=50,
                                         acopf_mode=vg.AcOpfMode.ACOPFstd,
                                         ips_init_with_pf=True,
                                         acopf_v0=pf_results.voltage,
                                         acopf_S0=pf_results.Sbus,
                                         acopf_pf_converged=bool(pf_results.converged))
    native_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.VeraGrid)
    gslv_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.GSLV)

    assert_snapshot_nonlinear_results_close(native_results, gslv_results, 1e-4, 1e-4, 2e-3, 5e-3)


def test_gslv_snapshot_nonlinear_opf_case89pegase() -> None:
    """
    GSLV nonlinear snapshot OPF must match VeraGrid on PEGASE89.
    """
    if not GSLV_AVAILABLE:
        pytest.skip("Licensed pygslv is required")
    else:
        pass

    grid = vg.open_file(filename=os.path.join('data', 'grids', 'Matpower', 'case89pegase.matpower'))
    options = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                         ips_method=vg.SolverType.NR,
                                         ips_tolerance=1e-10,
                                         acopf_mode=vg.AcOpfMode.ACOPFstd)
    native_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.VeraGrid)
    gslv_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.GSLV)

    assert_snapshot_nonlinear_results_close(native_results, gslv_results, 3e-3, 1e-3, 1e-2, 1e-3)


def test_gslv_snapshot_nonlinear_opf_acdc_stressed() -> None:
    """
    GSLV nonlinear AC/DC OPF must match VeraGrid on the stressed VSC case.
    """
    if not GSLV_AVAILABLE:
        pytest.skip("Licensed pygslv is required")
    else:
        pass

    grid = vg.open_file(filename=os.path.join('data', 'grids', 'AC-DC OPF stressed.veragrid'))
    _, pf_solution = solve_generalized_pf(grid)
    options = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                         ips_method=vg.SolverType.NR,
                                         ips_tolerance=1e-6,
                                         ips_iterations=300,
                                         acopf_mode=vg.AcOpfMode.ACOPFstd,
                                         ips_init_with_pf=True,
                                         acopf_v0=pf_solution.V,
                                         acopf_S0=pf_solution.Scalc,
                                         acopf_pf_converged=bool(pf_solution.converged))
    native_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.VeraGrid)
    gslv_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.GSLV)

    assert bool(native_results.converged)
    assert bool(gslv_results.converged)

    assert np.allclose(np.abs(native_results.voltage), np.abs(gslv_results.voltage), atol=1e-4)
    assert np.allclose(np.angle(native_results.voltage), np.angle(gslv_results.voltage), atol=1e-4)
    assert np.allclose(native_results.generator_power, gslv_results.generator_power, atol=1e-4)
    assert np.allclose(native_results.generator_reactive_power, gslv_results.generator_reactive_power, atol=1e-4)
    assert np.allclose(native_results.hvdc_Pf, gslv_results.hvdc_Pf, atol=1e-4)
    assert np.allclose(native_results.vsc_Pf, gslv_results.vsc_Pf, atol=1e-4)
    assert np.allclose(native_results.vsc_loading, gslv_results.vsc_loading, atol=1e-4)


def test_gslv_snapshot_nonlinear_opf_acdc_tight_vsc() -> None:
    """
    GSLV nonlinear AC/DC slack OPF must track VeraGrid on the tight-VSC case.
    """
    if not GSLV_AVAILABLE:
        pytest.skip("Licensed pygslv is required")
    else:
        pass

    grid = vg.open_file(filename=os.path.join('data', 'grids', 'AC-DC OPF tight VSC.veragrid'))
    _, pf_solution = solve_generalized_pf(grid)
    options = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF,
                                         ips_method=vg.SolverType.NR,
                                         ips_tolerance=1e-6,
                                         ips_iterations=400,
                                         acopf_mode=vg.AcOpfMode.ACOPFslacks,
                                         ips_init_with_pf=True,
                                         acopf_v0=pf_solution.V,
                                         acopf_S0=pf_solution.Scalc,
                                         acopf_pf_converged=bool(pf_solution.converged))
    native_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.VeraGrid)
    gslv_results = run_snapshot_nonlinear_opf(grid=grid, options=options, engine=vg.EngineType.GSLV)

    assert not bool(pf_solution.converged)
    assert_snapshot_nonlinear_results_close(native_results, gslv_results, 1e-4, 1e-4, 1e-4, 1e-4)
    assert native_results.error < options.ips_tolerance
    assert gslv_results.error < options.ips_tolerance
    assert np.allclose(native_results.vsc_loading, gslv_results.vsc_loading, atol=1e-4)
    assert np.max(native_results.vsc_loading) > 1.0
    assert np.max(gslv_results.vsc_loading) > 1.0


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_gslv_nonlinear_opf_reports_residual() -> None:
    """Expose the native convergence error after an iteration-limited solve.

    :return: None.
    """
    grid: vg.MultiCircuit = vg.open_file(os.path.join("data", "grids", "Matpower", "case14.matpower"))
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_iterations=1, ips_tolerance=1e-10,
        ips_init_with_pf=False)
    results: vg.OptimalPowerFlowResults = run_snapshot_nonlinear_opf(grid, options, vg.EngineType.GSLV)
    assert not results.converged
    assert np.isfinite(results.error) and results.error > options.ips_tolerance


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("dispatchable", (False, True))
def test_gslv_hvdc_nonlinear_opf_units(dispatchable: bool) -> None:
    """Keep physical HVDC limits, nodal dispatch and MW results across engines.

    :param dispatchable: Whether OPF optimizes the transfer.
    :return: None.
    """
    grid: vg.MultiCircuit = build_hvdc_dispatch_grid(dispatchable)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-12, ips_iterations=200)
    results: vg.OptimalPowerFlowResults = run_snapshot_nonlinear_opf(grid, options, vg.EngineType.GSLV)
    transfer: float = 40.0 if dispatchable else 20.0
    assert results.converged
    np.testing.assert_allclose(results.generator_power, [transfer, 100.0 - transfer], atol=1e-4)
    np.testing.assert_allclose(results.hvdc_Pf, [transfer], atol=1e-4)
    np.testing.assert_allclose(results.hvdc_loading, [transfer / 40.0], atol=1e-6)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
def test_gslv_continuous_shunt_nonlinear_limits() -> None:
    """Preserve the reference Continuous-mode Q bounds and reactive dispatch.

    :return: None.
    """
    grid: vg.MultiCircuit = vg.open_file(os.path.join("data", "grids", "Matpower", "case14.matpower"))
    grid.add_controllable_shunt(grid.buses[3], vg.ControllableShunt(name="Controlled", Bmin=0.0, Bmax=18.0))
    grid.generators[2].Snom = 25.0
    converted: pg.MultiCircuit
    converted, _ = to_gslv(grid, use_time_series=False, scn_idx=0)
    native_circuit: pg.NumericalCircuit = pg.compile(converted)
    reference_circuit = compile_numerical_circuit_at(grid, t_idx=None, scn_idx=0)
    np.testing.assert_allclose(native_circuit.shunt_data.qmin, reference_circuit.shunt_data.qmin, atol=1e-12)
    np.testing.assert_allclose(native_circuit.shunt_data.qmax, reference_circuit.shunt_data.qmax, atol=1e-12)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_control_q_limits=True, ips_tolerance=1e-10, ips_iterations=100)
    reference: vg.OptimalPowerFlowResults = run_snapshot_nonlinear_opf(grid, options, vg.EngineType.VeraGrid)
    external: vg.OptimalPowerFlowResults = run_snapshot_nonlinear_opf(grid, options, vg.EngineType.GSLV)
    assert reference.converged and external.converged
    np.testing.assert_allclose(external.generator_power, reference.generator_power, atol=1e-3)
    np.testing.assert_allclose(external.generator_reactive_power, reference.generator_reactive_power, atol=1e-3)
    np.testing.assert_allclose(external.shunt_like_reactive_power, reference.shunt_like_reactive_power, atol=1e-3)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("load_q", (-10.0, 10.0))
@pytest.mark.parametrize("active", (False, True))
def test_gslv_continuous_shunt_physical_support(load_q: float, active: bool) -> None:
    """Preserve actual capacitive/inductive support and bank availability.

    :param load_q: Reactive demand in MVAr.
    :param active: Whether the supporting bank is available.
    :return: None.
    """
    grid: vg.MultiCircuit = build_shunt_support_grid(load_q, active)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-8, ips_iterations=200)
    reference: vg.OptimalPowerFlowResults = run_snapshot_nonlinear_opf(grid, options, vg.EngineType.VeraGrid)
    external: vg.OptimalPowerFlowResults = run_snapshot_nonlinear_opf(grid, options, vg.EngineType.GSLV)
    if active:
        check_shunt_support_balance(reference, load_q)
        check_shunt_support_balance(external, load_q)
        np.testing.assert_allclose(external.voltage, reference.voltage, atol=1e-4)
        np.testing.assert_allclose(external.generator_reactive_power, reference.generator_reactive_power, atol=1e-3)
        np.testing.assert_allclose(external.shunt_like_reactive_power, reference.shunt_like_reactive_power, atol=1e-3)
    else:
        assert not reference.converged
        assert not external.converged
