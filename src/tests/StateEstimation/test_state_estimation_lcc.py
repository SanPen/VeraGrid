# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.Simulations.Stochastic.stochastic_power_flow_driver import (
    StochasticPowerFlowDriver,
    StochasticPowerFlowType,
)


LCC_EXAMPLES_DIR = os.path.join(
    os.path.dirname(__file__),
    "..", "..", "..", "Grids_and_profiles", "grids", "LCC examples",
)


def _populate_pf_measurements(grid: gce.MultiCircuit, pf_results: gce.PowerFlowResults) -> None:
    """Attach bus and passive-branch measurements from a converged power flow."""
    for i, bus in enumerate(grid.buses):
        vm = float(np.abs(pf_results.voltage[i]))
        grid.add_vm_measurement(gce.VmMeasurement(vm, 0.005, bus))
        s = pf_results.Sbus[i]
        grid.add_pi_measurement(gce.PiMeasurement(float(s.real), 0.1, bus))
        if not bus.is_dc:
            grid.add_qi_measurement(gce.QiMeasurement(float(s.imag), 0.1, bus))

    for i, br in enumerate(grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True)):
        sf = pf_results.Sf[i]
        grid.add_pf_measurement(gce.PfMeasurement(float(sf.real), 0.1, br))
        if not br.bus_from.is_dc:
            grid.add_qf_measurement(gce.QfMeasurement(float(sf.imag), 0.1, br))


@pytest.mark.parametrize(
    "filename,tol_vm",
    [
        ("01_6_pulse.veragrid", 1e-6),
        ("04_6_pulse_no_neg_pole.veragrid", 1e-6),
        ("02_12_pulse.veragrid", 5e-2),
        ("03_hybrid_lcc_vsc.veragrid", 5e-2),
    ],
)
def test_state_estimation_lcc_grids(filename: str, tol_vm: float) -> None:
    """Verify WLS State Estimation (LM, NR, GN) converges on LCC and hybrid AC/DC grids."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, filename))
    pf = gce.PowerFlowDriver(grid)
    pf.run()
    assert pf.results.converged

    _populate_pf_measurements(grid, pf.results)

    for solver in (gce.SolverType.LM, gce.SolverType.NR, gce.SolverType.GN):
        se = gce.StateEstimationDriver(
            circuit=grid,
            options=gce.StateEstimationOptions(solver=solver, max_iter=100),
        )
        se.run()
        assert se.results.converged, f"{filename} failed with {solver.name}"
        assert not np.any(np.isnan(se.results.voltage))
        v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
        assert v_err < tol_vm, f"{filename} [{solver.name}] Vm error {v_err} >= {tol_vm}"


def test_cpf_and_sigma_reject_lcc_cleanly() -> None:
    """Verify Continuation Power Flow and Sigma Analysis reject LCC grids with clear diagnostics."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "01_6_pulse.veragrid"))
    pf = gce.PowerFlowDriver(grid)
    pf.run()
    assert pf.results.converged

    cpf = gce.ContinuationPowerFlowDriver(
        grid=grid,
        options=gce.ContinuationPowerFlowOptions(),
        inputs=gce.ContinuationPowerFlowInput(
            Sbase=pf.results.Sbus / grid.Sbase,
            Vbase=pf.results.voltage,
            Starget=(pf.results.Sbus / grid.Sbase) * 1.1,
        ),
        pf_options=gce.PowerFlowOptions(),
        scn_idx=0,
    )
    cpf.run()
    assert len(cpf.results.lambdas) == 0
    assert any("LCC" in e.msg for e in cpf.logger.entries)

    sig = gce.SigmaAnalysisDriver(grid=grid, options=gce.PowerFlowOptions(), scn_idx=0)
    sig.run()
    assert not sig.results.converged
    assert any("LCC" in e.msg for e in sig.logger.entries)


def test_stochastic_pf_on_lcc_grid() -> None:
    """Verify StochasticPowerFlowDriver runs on an LCC grid with time series."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "01_6_pulse.veragrid"))
    grid.create_profiles(steps=4, step_length=1, step_unit="h")
    st = StochasticPowerFlowDriver(
        grid=grid,
        options=gce.PowerFlowOptions(),
        batch_size=2,
        sampling_points=4,
        simulation_type=StochasticPowerFlowType.MonteCarlo,
        scn_idx=0,
    )
    st.run()
    assert st.results is not None
    assert not np.any(np.isnan(st.results.V_points))


def test_state_estimation_lcc_noisy_measurements() -> None:
    """Verify WLS SE recovers true state from Gaussian-noisy measurements on hybrid VSC+LCC grid."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "03_hybrid_lcc_vsc.veragrid"))
    pf = gce.PowerFlowDriver(grid)
    pf.run()
    assert pf.results.converged

    rng = np.random.default_rng(42)
    sigma_vm = 0.005
    sigma_pq = 0.2  # MVA

    for i, bus in enumerate(grid.buses):
        if bus.is_dc and np.abs(pf.results.voltage[i]) < 1e-4:
            continue  # omit metallic return bus measurement
        vm_noisy = float(np.abs(pf.results.voltage[i]) + rng.normal(0.0, sigma_vm))
        grid.add_vm_measurement(gce.VmMeasurement(vm_noisy, sigma_vm, bus))
        s = pf.results.Sbus[i]
        grid.add_pi_measurement(gce.PiMeasurement(float(s.real + rng.normal(0.0, sigma_pq)), sigma_pq, bus))
        if not bus.is_dc:
            grid.add_qi_measurement(gce.QiMeasurement(float(s.imag + rng.normal(0.0, sigma_pq)), sigma_pq, bus))

    for i, br in enumerate(grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True)):
        sf = pf.results.Sf[i]
        grid.add_pf_measurement(gce.PfMeasurement(float(sf.real + rng.normal(0.0, sigma_pq)), sigma_pq, br))
        if not br.bus_from.is_dc:
            grid.add_qf_measurement(gce.QfMeasurement(float(sf.imag + rng.normal(0.0, sigma_pq)), sigma_pq, br))

    se = gce.StateEstimationDriver(
        circuit=grid,
        options=gce.StateEstimationOptions(solver=gce.SolverType.LM, max_iter=100),
    )
    se.run()
    assert se.results.converged
    assert not np.any(np.isnan(se.results.voltage))
    # Should stay close to true voltages despite noise (and tap difference on 03_hybrid)
    v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
    assert v_err < 0.05


def test_state_estimation_lcc_sparse_measurements_unobserved_dc_bus() -> None:
    """Verify SE estimates DC bus voltages without direct DC Vm measurements via LCC bridge equations."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "01_6_pulse.veragrid"))
    pf = gce.PowerFlowDriver(grid)
    pf.run()
    assert pf.results.converged

    # Only AC bus Vm measurements + AC/DC power injections & DC line flow (NO DC bus Vm measurements)
    for i, bus in enumerate(grid.buses):
        if not bus.is_dc:
            grid.add_vm_measurement(gce.VmMeasurement(float(np.abs(pf.results.voltage[i])), 0.005, bus))
            s = pf.results.Sbus[i]
            grid.add_pi_measurement(gce.PiMeasurement(float(s.real), 0.1, bus))
            grid.add_qi_measurement(gce.QiMeasurement(float(s.imag), 0.1, bus))
        else:
            # Zero-injection on DC buses (converter power is modeled internally)
            s = pf.results.Sbus[i]
            grid.add_pi_measurement(gce.PiMeasurement(float(s.real), 0.1, bus))

    for i, br in enumerate(grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True)):
        sf = pf.results.Sf[i]
        grid.add_pf_measurement(gce.PfMeasurement(float(sf.real), 0.1, br))
        st = pf.results.St[i]
        grid.add_pt_measurement(gce.PtMeasurement(float(st.real), 0.1, br))
        if not br.bus_from.is_dc:
            grid.add_qf_measurement(gce.QfMeasurement(float(sf.imag), 0.1, br))

    se = gce.StateEstimationDriver(
        circuit=grid,
        options=gce.StateEstimationOptions(solver=gce.SolverType.NR, max_iter=100),
    )
    se.run()
    assert se.results.converged
    v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
    assert v_err < 1e-6


def test_state_estimation_lcc_nonzero_resistance_with_gen_and_current_meas() -> None:
    """Verify SE with nonzero LCC commutation resistance, Pg/Qg measurements, and If/It branch currents."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "01_6_pulse.veragrid"))
    for lcc in grid.lcc_devices:
        lcc.commutation_resistance = 0.5  # non-zero commutation resistance -> non-zero copper losses

    pf = gce.PowerFlowDriver(grid)
    pf.run()
    assert pf.results.converged

    for i, bus in enumerate(grid.buses):
        grid.add_vm_measurement(gce.VmMeasurement(float(np.abs(pf.results.voltage[i])), 0.005, bus))
        s = pf.results.Sbus[i]
        grid.add_pi_measurement(gce.PiMeasurement(float(s.real), 0.1, bus))
        if not bus.is_dc:
            grid.add_qi_measurement(gce.QiMeasurement(float(s.imag), 0.1, bus))

    for gen in grid.generators:
        bus_idx = grid.buses.index(gen.bus)
        # Single generator per slack/gen bus in 01_6_pulse
        s_bus = pf.results.Sbus[bus_idx]
        grid.add_pg_measurement(gce.PgMeasurement(float(s_bus.real), 0.1, gen))
        grid.add_qg_measurement(gce.QgMeasurement(float(s_bus.imag), 0.1, gen))

    for i, br in enumerate(grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True)):
        sf = pf.results.Sf[i]
        grid.add_pf_measurement(gce.PfMeasurement(float(sf.real), 0.1, br))
        if not br.bus_from.is_dc:
            grid.add_qf_measurement(gce.QfMeasurement(float(sf.imag), 0.1, br))
            grid.add_if_measurement(gce.IfMeasurement(float(np.abs(pf.results.If[i])), 0.05, br))
            grid.add_it_measurement(gce.ItMeasurement(float(np.abs(pf.results.It[i])), 0.05, br))

    se = gce.StateEstimationDriver(
        circuit=grid,
        options=gce.StateEstimationOptions(solver=gce.SolverType.LM, fixed_slack=True, max_iter=100),
    )
    se.run()
    assert se.results.converged
    v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
    assert v_err < 1e-5
    assert np.all(se.results.losses_vsc > 0.0)


def test_state_estimation_lcc_decoupled_fallback() -> None:
    """Verify Decoupled_LU falls back cleanly to the coupled AC/DC solver on LCC grids."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "01_6_pulse.veragrid"))
    pf = gce.PowerFlowDriver(grid)
    pf.run()
    assert pf.results.converged
    _populate_pf_measurements(grid, pf.results)

    se = gce.StateEstimationDriver(
        circuit=grid,
        options=gce.StateEstimationOptions(solver=gce.SolverType.Decoupled_LU, max_iter=100),
    )
    se.run()
    assert se.results.converged
    v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
    assert v_err < 1e-6
