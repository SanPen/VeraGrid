# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PwLine pi-equivalent transmission line template."""
from __future__ import annotations

import cmath
from typing import Dict
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.line.pw_line import PwLineOpening, build_pw_line_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _resolve_line_init(block: Block, vmf: float, vaf: float, vmt: float, vat: float, time_val: float) -> Dict[int, float]:
    """Resolve parameters, terminal voltage inputs, time, and declared init_eqs.

    :param block: PwLine symbolic block.
    :param vmf: Sending-end voltage magnitude in pu.
    :param vaf: Sending-end voltage angle in rad.
    :param vmt: Receiving-end voltage magnitude in pu.
    :param vat: Receiving-end voltage angle in rad.
    :param time_val: Simulation time in seconds.
    :return: Variable UID bindings.
    """
    values: Dict[int, float] = dict()
    for param_var, param_expr in block.parameters.items():
        values[param_var.uid] = param_expr.eval_uid(values)

    # Bind terminal voltage inputs in order [Vmf, Vaf, Vmt, Vat].
    terminal_vals: tuple[float, float, float, float] = (vmf, vaf, vmt, vat)
    for in_var, val in zip(block.in_vars, terminal_vals):
        values[in_var.uid] = val

    # Bind glob_time if present in any algebraic equation.
    for eq in block.algebraic_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                values[var.uid] = time_val
            else:
                pass

    # Iteratively evaluate init_eqs until all declared unknowns are resolved.
    for _ in range(len(block.init_eqs) + 1):
        for target_var, init_expr in block.init_eqs.items():
            if target_var.uid not in values and all(item.uid in values for item in init_expr.get_vars()):
                values[target_var.uid] = init_expr.eval_uid(values)
            else:
                pass
    assert all(target_var.uid in values for target_var in block.init_eqs)
    return values


def _solve_line_algebraic(
    block: Block,
    vmf: float,
    vaf: float,
    vmt: float,
    vat: float,
    time_val: float,
) -> Dict[int, float]:
    """Solve the linear algebraic equations of PwLine at a given voltage and time.

    :param block: PwLine symbolic block.
    :param vmf: Sending-end voltage magnitude in pu.
    :param vaf: Sending-end voltage angle in rad.
    :param vmt: Receiving-end voltage magnitude in pu.
    :param vat: Receiving-end voltage angle in rad.
    :param time_val: Evaluation time in seconds.
    :return: Solved variable UID bindings.
    """
    values: Dict[int, float] = _resolve_line_init(block, vmf, vaf, vmt, vat, time_val)
    n_alg: int = len(block.algebraic_vars)
    x: np.ndarray = np.asarray([values[v.uid] for v in block.algebraic_vars], dtype=float)
    eps: float = 1e-7

    for _ in range(10):
        for var, val in zip(block.algebraic_vars, x):
            values[var.uid] = float(val)
        res: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
        if np.max(np.abs(res)) < 1e-12:
            break
        else:
            pass
        jac: np.ndarray = np.zeros((n_alg, n_alg), dtype=float)
        for col in range(n_alg):
            x_pert: np.ndarray = x.copy()
            x_pert[col] += eps
            for var, val in zip(block.algebraic_vars, x_pert):
                values[var.uid] = float(val)
            res_p: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
            jac[:, col] = (res_p - res) / eps
        x = x - np.linalg.solve(jac, res)

    for var, val in zip(block.algebraic_vars, x):
        values[var.uid] = float(val)
    return values


def test_pw_line_defaults_and_equilibrium() -> None:
    """PwLine builds with defaults and initializes to exact pi-line power flow equilibrium."""
    template: RmsModelTemplate = build_pw_line_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 8
    for ref in (
        VarPowerFlowReferenceType.Vmf,
        VarPowerFlowReferenceType.Vaf,
        VarPowerFlowReferenceType.Vmt,
        VarPowerFlowReferenceType.Vat,
        VarPowerFlowReferenceType.Pf,
        VarPowerFlowReferenceType.Pt,
        VarPowerFlowReferenceType.Qf,
        VarPowerFlowReferenceType.Qt,
    ):
        assert ref in block.external_mapping

    vmf: float = 1.02
    vaf: float = 0.1
    vmt: float = 0.98
    vat: float = -0.05
    values: Dict[int, float] = _resolve_line_init(block, vmf, vaf, vmt, vat, 0.0)
    residuals: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    # Verify against hand-derived complex pi-equivalent power flow.
    vs: complex = cmath.rect(vmf, vaf)
    vr: complex = cmath.rect(vmt, vat)
    z: complex = complex(0.01, 0.1)
    y: complex = complex(0.0, 0.01)
    i_s: complex = (vs - vr) / z + vs * y
    i_r: complex = (vr - vs) / z + vr * y
    s_f: complex = vs * i_s.conjugate()
    s_t: complex = vr * i_r.conjugate()

    pf_var: Var = block.external_mapping[VarPowerFlowReferenceType.Pf]
    qf_var: Var = block.external_mapping[VarPowerFlowReferenceType.Qf]
    pt_var: Var = block.external_mapping[VarPowerFlowReferenceType.Pt]
    qt_var: Var = block.external_mapping[VarPowerFlowReferenceType.Qt]

    assert values[pf_var.uid] == pytest.approx(s_f.real, abs=1e-12)
    assert values[qf_var.uid] == pytest.approx(s_f.imag, abs=1e-12)
    assert values[pt_var.uid] == pytest.approx(s_t.real, abs=1e-12)
    assert values[qt_var.uid] == pytest.approx(s_t.imag, abs=1e-12)


@pytest.mark.parametrize(
    "opening_mode",
    (PwLineOpening.BOTH, PwLineOpening.SENDING, PwLineOpening.RECEIVING),
)
def test_pw_line_timed_opening_modes(opening_mode: PwLineOpening) -> None:
    """PwLine reproduces OpenIPSL opening equations for t1 <= t < t2 and recloses at t2."""
    r: float = 0.02
    x: float = 0.15
    g: float = 0.001
    b: float = 0.02
    t1: float = 1.0
    t2: float = 2.0
    template: RmsModelTemplate = build_pw_line_template(
        VarFactory(),
        r=r,
        x=x,
        g=g,
        b=b,
        t1=t1,
        t2=t2,
        opening=opening_mode,
    )
    block: Block = template.block
    vmf: float = 1.04
    vaf: float = 0.12
    vmt: float = 0.99
    vat: float = -0.04
    vs: complex = cmath.rect(vmf, vaf)
    vr: complex = cmath.rect(vmt, vat)
    z: complex = complex(r, x)
    y: complex = complex(g, b)

    pf_var: Var = block.external_mapping[VarPowerFlowReferenceType.Pf]
    qf_var: Var = block.external_mapping[VarPowerFlowReferenceType.Qf]
    pt_var: Var = block.external_mapping[VarPowerFlowReferenceType.Pt]
    qt_var: Var = block.external_mapping[VarPowerFlowReferenceType.Qt]

    # Before t1: normal closed line.
    vals_before: Dict[int, float] = _solve_line_algebraic(block, vmf, vaf, vmt, vat, 0.5)
    sf_closed: complex = vs * ((vs - vr) / z + vs * y).conjugate()
    st_closed: complex = vr * ((vr - vs) / z + vr * y).conjugate()
    assert vals_before[pf_var.uid] == pytest.approx(sf_closed.real, abs=1e-11)
    assert vals_before[pt_var.uid] == pytest.approx(st_closed.real, abs=1e-11)

    # During t1 <= t < t2: line opens according to opening_mode.
    vals_open: Dict[int, float] = _solve_line_algebraic(block, vmf, vaf, vmt, vat, 1.5)
    if opening_mode == PwLineOpening.BOTH:
        sf_open: complex = 0.0j
        st_open: complex = 0.0j
    elif opening_mode == PwLineOpening.SENDING:
        sf_open = 0.0j
        ir_open: complex = vr * y / (1.0 + z * y)
        st_open = vr * ir_open.conjugate()
    else:
        is_open: complex = vs * y / (1.0 + z * y)
        sf_open = vs * is_open.conjugate()
        st_open = 0.0j

    assert vals_open[pf_var.uid] == pytest.approx(sf_open.real, abs=1e-11)
    assert vals_open[qf_var.uid] == pytest.approx(sf_open.imag, abs=1e-11)
    assert vals_open[pt_var.uid] == pytest.approx(st_open.real, abs=1e-11)
    assert vals_open[qt_var.uid] == pytest.approx(st_open.imag, abs=1e-11)

    # At t >= t2: line recloses to normal pi-equivalent operation.
    vals_after: Dict[int, float] = _solve_line_algebraic(block, vmf, vaf, vmt, vat, 2.0)
    assert vals_after[pf_var.uid] == pytest.approx(sf_closed.real, abs=1e-11)
    assert vals_after[qf_var.uid] == pytest.approx(sf_closed.imag, abs=1e-11)
    assert vals_after[pt_var.uid] == pytest.approx(st_closed.real, abs=1e-11)
    assert vals_after[qt_var.uid] == pytest.approx(st_closed.imag, abs=1e-11)
