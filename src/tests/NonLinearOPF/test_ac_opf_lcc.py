# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.Simulations.OPF.Formulations.NonLinear.ac_opf_problem import NonLinearOptimalPfProblem


LCC_EXAMPLES_DIR = os.path.join(
    os.path.dirname(__file__),
    "..", "..", "..", "Grids_and_profiles", "grids", "LCC examples",
)


@pytest.mark.parametrize(
    "filename",
    [
        "01_6_pulse.veragrid",
        "02_12_pulse.veragrid",
        "03_hybrid_lcc_vsc.veragrid",
        "04_6_pulse_no_neg_pole.veragrid",
    ],
)
def test_ac_opf_lcc_converges(filename: str) -> None:
    """Verify nonlinear AC/DC OPF converges on 6-pulse, 12-pulse, hybrid, and no-neg-pole LCC grids."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, filename))
    opts = gce.OptimalPowerFlowOptions(solver=gce.SolverType.NONLINEAR_OPF)
    opf = gce.OptimalPowerFlowDriver(grid, opts)
    opf.run()
    assert opf.results.converged, f"Nonlinear OPF failed to converge on {filename}"
    assert not np.any(np.isnan(opf.results.voltage))


def test_ac_opf_lcc_analytical_derivatives() -> None:
    """Verify analytical Gx, Hx, and Gxx against central finite differences on a hybrid VSC+LCC grid."""
    grid = gce.open_file(os.path.join(LCC_EXAMPLES_DIR, "03_hybrid_lcc_vsc.veragrid"))
    nc = gce.compile_numerical_circuit_at(grid)
    prob = NonLinearOptimalPfProblem(
        nc=nc,
        options=gce.OptimalPowerFlowOptions(solver=gce.SolverType.NONLINEAR_OPF),
        pf_init=False,
        Sbus_pf=nc.bus_data.installed_power,
        voltage_pf=nc.bus_data.Vbus,
        logger=gce.Logger(),
    )
    x = prob.x0.copy()
    lam = np.linspace(0.1, 1.3, prob.neq)
    mu = np.linspace(0.1, 0.9, prob.nineq)
    prob.update(x)
    _, Gx, Hx, _, Gxx, _ = prob.get_jacobians_and_hessians(mu=mu, lam=lam, compute_hessians=True)

    eps = 1e-6
    Gx_fd = np.zeros((prob.neq, prob.NV))
    Hx_fd = np.zeros((prob.nineq, prob.NV))
    Gxx_fd = np.zeros((prob.NV, prob.NV))

    for j in range(prob.NV):
        xp = x.copy()
        xp[j] += eps
        xm = x.copy()
        xm[j] -= eps
        _, gp, hp = prob.update(xp)
        _, Gxp, _, _, _, _ = prob.get_jacobians_and_hessians(mu=mu, lam=lam, compute_hessians=False)
        _, gm, hm = prob.update(xm)
        _, Gxm, _, _, _, _ = prob.get_jacobians_and_hessians(mu=mu, lam=lam, compute_hessians=False)
        Gx_fd[:, j] = (gp - gm) / (2.0 * eps)
        Hx_fd[:, j] = (hp - hm) / (2.0 * eps)
        Gxx_fd[:, j] = ((Gxp.T @ lam) - (Gxm.T @ lam)) / (2.0 * eps)

    assert np.max(np.abs(Gx.toarray() - Gx_fd)) < 1e-7
    assert np.max(np.abs(Hx.toarray() - Hx_fd)) < 1e-7
    assert np.max(np.abs(Gxx.toarray() - Gxx_fd)) < 1e-7
