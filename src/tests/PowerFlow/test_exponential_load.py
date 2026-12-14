# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import LoadModelType


def _build_two_bus_grid(
    load_model: LoadModelType,
    p_mw: float,
    q_mvar: float,
    ir_mw: float = 0.0,
    ii_mvar: float = 0.0,
    g_mw: float = 0.0,
    b_mvar: float = 0.0,
    alpha: float = 0.0,
    beta: float = 0.0,
) -> gce.MultiCircuit:
    """
    Build a 2-bus test grid for comparing ZIP and Exponential load models.
    """
    grid = gce.MultiCircuit()
    b1 = gce.Bus("B1", Vnom=110.0)
    b2 = gce.Bus("B2", Vnom=110.0)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_generator(b1, gce.Generator("G1", P=100.0, vset=1.02))
    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="L1", r=0.01, x=0.08))
    ld = gce.Load(
        name="LD2",
        P=p_mw,
        Q=q_mvar,
        Ir=ir_mw,
        Ii=ii_mvar,
        G=g_mw,
        B=b_mvar,
        load_model=load_model,
        alpha=alpha,
        beta=beta,
    )
    grid.add_load(b2, ld)
    return grid


def test_exponential_load_matches_zip_special_cases() -> None:
    """
    Verify alpha=beta=0, alpha=beta=1, alpha=beta=2 match ZIP P, I, Z models.
    """
    # 1. Constant power: alpha=0, beta=0
    g_zip_p = _build_two_bus_grid(LoadModelType.ZIP, p_mw=60.0, q_mvar=20.0)
    g_exp_p = _build_two_bus_grid(LoadModelType.EXPONENTIAL, p_mw=60.0, q_mvar=20.0, alpha=0.0, beta=0.0)
    r_zip_p = gce.power_flow(g_zip_p)
    r_exp_p = gce.power_flow(g_exp_p)
    assert r_zip_p.converged and r_exp_p.converged
    assert np.allclose(np.abs(r_zip_p.voltage), np.abs(r_exp_p.voltage), atol=1e-8)

    # 2. Constant current: alpha=1, beta=1 (in VeraGrid ZIP, conj(I0) flips Ii sign)
    g_zip_i = _build_two_bus_grid(LoadModelType.ZIP, p_mw=0.0, q_mvar=0.0, ir_mw=60.0, ii_mvar=-20.0)
    g_exp_i = _build_two_bus_grid(LoadModelType.EXPONENTIAL, p_mw=60.0, q_mvar=20.0, alpha=1.0, beta=1.0)
    r_zip_i = gce.power_flow(g_zip_i)
    r_exp_i = gce.power_flow(g_exp_i)
    assert r_zip_i.converged and r_exp_i.converged
    assert np.allclose(np.abs(r_zip_i.voltage), np.abs(r_exp_i.voltage), atol=1e-8)

    # 3. Constant impedance: alpha=2, beta=2 (in VeraGrid ZIP, conj(Y0) flips B sign)
    g_zip_z = _build_two_bus_grid(LoadModelType.ZIP, p_mw=0.0, q_mvar=0.0, g_mw=60.0, b_mvar=-20.0)
    g_exp_z = _build_two_bus_grid(LoadModelType.EXPONENTIAL, p_mw=60.0, q_mvar=20.0, alpha=2.0, beta=2.0)
    r_zip_z = gce.power_flow(g_zip_z)
    r_exp_z = gce.power_flow(g_exp_z)
    assert r_zip_z.converged and r_exp_z.converged
    assert np.allclose(np.abs(r_zip_z.voltage), np.abs(r_exp_z.voltage), atol=1e-8)

    # 4. Fractional exponents: alpha=1.6, beta=1.8
    g_exp_f = _build_two_bus_grid(LoadModelType.EXPONENTIAL, p_mw=60.0, q_mvar=20.0, alpha=1.6, beta=1.8)
    r_exp_f = gce.power_flow(g_exp_f)
    assert r_exp_f.converged
    vm2 = float(abs(r_exp_f.voltage[1]))
    # Bus 2 injection must equal -(P * Vm2^alpha + j Q * Vm2^beta)
    expected_s2 = -(60.0 * (vm2 ** 1.6) + 1j * 20.0 * (vm2 ** 1.8))
    assert abs(r_exp_f.Sbus[1] - expected_s2) < 1e-5


def test_exponential_load_across_all_solvers() -> None:
    """
    Verify NR, Iwamoto, Fast Decoupled, Levenberg-Marquardt, Powell, and Gauss-Seidel
    all converge to the same voltage solution for an exponential load.
    """
    from VeraGridEngine.enumerations import SolverType

    grid = _build_two_bus_grid(LoadModelType.EXPONENTIAL, p_mw=60.0, q_mvar=20.0, alpha=1.6, beta=1.8)
    ref_res = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9))
    assert ref_res.converged

    solvers = [
        SolverType.IWAMOTO,
        SolverType.FASTDECOUPLED,
        SolverType.LM,
        SolverType.PowellDogLeg,
        SolverType.GAUSS,
    ]
    for solver in solvers:
        res = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=solver, tolerance=1e-7, max_iter=100))
        assert res.converged, f"{solver} did not converge"
        assert np.allclose(np.abs(res.voltage), np.abs(ref_res.voltage), atol=1e-5), f"{solver} voltage mismatch"


def test_exponential_load_acdc_formulation() -> None:
    """
    Verify exponential load in AC/DC grids (pf_full_acdc_with_negative_poles).
    """
    grid = gce.MultiCircuit()
    b1 = gce.Bus("AC1", Vnom=110.0)
    b2 = gce.Bus("AC2", Vnom=110.0)
    dc1 = gce.Bus("DC1", Vnom=100.0, is_dc=True)
    dc2 = gce.Bus("DC2", Vnom=100.0, is_dc=True)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_bus(dc1)
    grid.add_bus(dc2)

    grid.add_generator(b1, gce.Generator("G1", P=80.0, vset=1.01))
    grid.add_vsc(gce.VSC(bus_from=dc1, bus_to=b1, name="VSC1"))
    grid.add_vsc(gce.VSC(bus_from=dc2, bus_to=b2, name="VSC2"))
    grid.add_dc_line(gce.DcLine(bus_from=dc1, bus_to=dc2, name="DCL", r=0.01))
    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="ACL", r=0.01, x=0.08))

    ld = gce.Load(name="LD_EXP", P=40.0, Q=10.0, load_model=LoadModelType.EXPONENTIAL, alpha=1.5, beta=2.0)
    grid.add_load(b2, ld)

    res = gce.power_flow(grid)
    assert res.converged
    vm2 = float(abs(res.voltage[1]))
    assert vm2 > 0.0
