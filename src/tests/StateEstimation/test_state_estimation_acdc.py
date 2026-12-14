# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import numpy as np
import pytest
import VeraGridEngine.api as gce


TEST_GRIDS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "grids")
REPO_GRIDS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "Grids_and_profiles", "grids")


def _attach_pf_measurements(
    grid: gce.MultiCircuit,
    pf_results: gce.PowerFlowResults,
    noise_rng: np.random.Generator | None = None,
    sigma_vm: float = 0.005,
    sigma_pq: float = 0.1,
    include_va: bool = False,
) -> None:
    """Attach bus and passive-branch measurements (optionally with Gaussian noise)."""
    for i, bus in enumerate(grid.buses):
        vm = float(np.abs(pf_results.voltage[i]))
        if noise_rng is not None:
            vm += float(noise_rng.normal(0.0, sigma_vm))
        grid.add_vm_measurement(gce.VmMeasurement(vm, sigma_vm, bus))

        if include_va and not bus.is_dc and not bus.is_slack:
            va = float(np.angle(pf_results.voltage[i]))
            if noise_rng is not None:
                va += float(noise_rng.normal(0.0, 0.005))
            grid.add_va_measurement(gce.VaMeasurement(va, 0.005, bus))

        s = pf_results.Sbus[i]
        p_val = float(s.real + (noise_rng.normal(0.0, sigma_pq) if noise_rng is not None else 0.0))
        grid.add_pi_measurement(gce.PiMeasurement(p_val, sigma_pq, bus))
        if not bus.is_dc:
            q_val = float(s.imag + (noise_rng.normal(0.0, sigma_pq) if noise_rng is not None else 0.0))
            grid.add_qi_measurement(gce.QiMeasurement(q_val, sigma_pq, bus))

    for i, br in enumerate(grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True)):
        sf = pf_results.Sf[i]
        st = pf_results.St[i]
        pf_val = float(sf.real + (noise_rng.normal(0.0, sigma_pq) if noise_rng is not None else 0.0))
        pt_val = float(st.real + (noise_rng.normal(0.0, sigma_pq) if noise_rng is not None else 0.0))
        grid.add_pf_measurement(gce.PfMeasurement(pf_val, sigma_pq, br))
        grid.add_pt_measurement(gce.PtMeasurement(pt_val, sigma_pq, br))
        if not br.bus_from.is_dc:
            qf_val = float(sf.imag + (noise_rng.normal(0.0, sigma_pq) if noise_rng is not None else 0.0))
            qt_val = float(st.imag + (noise_rng.normal(0.0, sigma_pq) if noise_rng is not None else 0.0))
            grid.add_qf_measurement(gce.QfMeasurement(qf_val, sigma_pq, br))
            grid.add_qt_measurement(gce.QtMeasurement(qt_val, sigma_pq, br))


@pytest.mark.parametrize(
    "grid_path",
    [
        os.path.join(REPO_GRIDS_DIR, "12Bus AC-DC Josep v4_noHVDC.gridcal"),
    ],
)
@pytest.mark.parametrize("solver", [gce.SolverType.LM, gce.SolverType.NR, gce.SolverType.GN])
def test_state_estimation_multiterminal_vsc_acdc(grid_path: str, solver: gce.SolverType) -> None:
    """Verify WLS State Estimation on a multi-terminal VSC AC/DC grid."""
    grid = gce.open_file(grid_path)
    pf = gce.PowerFlowDriver(
        grid,
        gce.PowerFlowOptions(control_taps_modules=False, control_taps_phase=False),
    )
    pf.run()
    assert pf.results.converged

    _attach_pf_measurements(grid, pf.results)

    se = gce.StateEstimationDriver(
        circuit=grid,
        options=gce.StateEstimationOptions(solver=solver, max_iter=100),
    )
    se.run()
    assert se.results.converged
    assert not np.any(np.isnan(se.results.voltage))
    v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
    assert v_err < 1e-4


def test_state_estimation_vsc_acdc_noisy_with_pmu() -> None:
    """Verify WLS State Estimation with Gaussian noise and PMU Va measurements on a VSC AC/DC grid."""
    grid = gce.open_file(os.path.join(REPO_GRIDS_DIR, "12Bus AC-DC Josep v4_noHVDC.gridcal"))
    pf = gce.PowerFlowDriver(
        grid,
        gce.PowerFlowOptions(control_taps_modules=False, control_taps_phase=False),
    )
    pf.run()
    assert pf.results.converged

    rng = np.random.default_rng(123)
    _attach_pf_measurements(grid, pf.results, noise_rng=rng, sigma_vm=0.004, sigma_pq=0.15, include_va=True)

    se = gce.StateEstimationDriver(
        circuit=grid,
        options=gce.StateEstimationOptions(solver=gce.SolverType.LM, max_iter=100),
    )
    se.run()
    assert se.results.converged
    assert not np.any(np.isnan(se.results.voltage))
    v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
    assert v_err < 0.02


def test_state_estimation_ieee30_ac_with_pmu() -> None:
    """Verify pure-AC WLS State Estimation with Va (PMU) measurements on IEEE 30-bus."""
    grid = gce.open_file(os.path.join(REPO_GRIDS_DIR, "IEEE 30 Bus.gridcal"))
    pf = gce.PowerFlowDriver(
        grid,
        gce.PowerFlowOptions(control_taps_modules=False, control_taps_phase=False),
    )
    pf.run()
    assert pf.results.converged

    _attach_pf_measurements(grid, pf.results, include_va=True)

    for solver in (gce.SolverType.LM, gce.SolverType.NR):
        se = gce.StateEstimationDriver(
            circuit=grid,
            options=gce.StateEstimationOptions(solver=solver, tol=1e-6, max_iter=100),
        )
        se.run()
        assert se.results.converged
        v_err = float(np.max(np.abs(np.abs(se.results.voltage) - np.abs(pf.results.voltage))))
        assert v_err < 1e-4
