# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and matrix-equivalence tests for the OpenIPSL Transformer_3Ph template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.transformer_3ph import (
    Transformer3PhConnection,
    build_transformer_3ph_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block


def _openipsl_reference_pi_matrix(
    conn: Transformer3PhConnection,
    x_val: float,
    r_val: float,
    tap_val: float,
) -> np.ndarray:
    """Compute the exact 12x12 OperPI matrix as defined in OpenIPSL TransfConnection/*.mo.

    :param conn: Winding connection enum.
    :param x_val: Leakage reactance (p.u.).
    :param r_val: Winding copper resistance (p.u.).
    :param tap_val: Nominal tap ratio (Vs/Vp).
    :return: 12x12 numpy array matching OpenIPSL ``OperPI``.
    """
    z2: float = r_val * r_val + x_val * x_val
    g_base: float = r_val / z2
    b_base: float = -x_val / z2
    eps: float = 1e-6
    s3: float = math.sqrt(3.0)

    def blk(g: float, b: float) -> np.ndarray:
        return np.array([[g, -b], [b, g]], dtype=float)

    def eps_blk() -> np.ndarray:
        return np.full((2, 2), eps, dtype=float)

    def assemble(grid: list[list[np.ndarray]]) -> np.ndarray:
        return np.block(grid)

    if conn == Transformer3PhConnection.YG_YG:
        g_ser = (1.0 / tap_val) * g_base
        b_ser = (1.0 / tap_val) * b_base
        g_shk = (1.0 / tap_val) * ((1.0 / tap_val) - 1.0) * g_base
        b_shk = (1.0 / tap_val) * ((1.0 / tap_val) - 1.0) * b_base
        g_shm = (1.0 - (1.0 / tap_val)) * g_base
        b_shm = (1.0 - (1.0 / tap_val)) * b_base
        y_ser1 = assemble([
            [blk(g_ser, b_ser), eps_blk(), eps_blk()],
            [eps_blk(), blk(g_ser, b_ser), eps_blk()],
            [eps_blk(), eps_blk(), blk(g_ser, b_ser)],
        ])
        y_ser2 = y_ser1
        y_shtk = assemble([
            [blk(g_shk, b_shk), eps_blk(), eps_blk()],
            [eps_blk(), blk(g_shk, b_shk), eps_blk()],
            [eps_blk(), eps_blk(), blk(g_shk, b_shk)],
        ])
        y_shtm = assemble([
            [blk(g_shm, b_shm), eps_blk(), eps_blk()],
            [eps_blk(), blk(g_shm, b_shm), eps_blk()],
            [eps_blk(), eps_blk(), blk(g_shm, b_shm)],
        ])
    elif conn in (Transformer3PhConnection.D_D, Transformer3PhConnection.Y_Y):
        sg_ser = ((1.0 / tap_val) / 3.0) * 2.0 * g_base
        sb_ser = ((1.0 / tap_val) / 3.0) * 2.0 * b_base
        mg_ser = ((1.0 / tap_val) / 3.0) * (-g_base)
        mb_ser = ((1.0 / tap_val) / 3.0) * (-b_base)
        sg_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * 2.0 * g_base
        sb_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * 2.0 * b_base
        mg_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * (-g_base)
        mb_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * (-b_base)
        y_ser1 = assemble([
            [blk(sg_ser, sb_ser), blk(mg_ser, mb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(sg_ser, sb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(mg_ser, mb_ser), blk(sg_ser, sb_ser)],
        ])
        y_ser2 = y_ser1
        y_shtk = assemble([
            [blk(sg_shk, sb_shk), blk(mg_shk, mb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(sg_shk, sb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(mg_shk, mb_shk), blk(sg_shk, sb_shk)],
        ])
        y_shtm = np.zeros((6, 6), dtype=float)
    elif conn == Transformer3PhConnection.D_YG:
        sg_ser = (1.0 / tap_val / s3) * g_base
        sb_ser = (1.0 / tap_val / s3) * b_base
        mg_ser = (1.0 / tap_val / s3) * (-g_base)
        mb_ser = (1.0 / tap_val / s3) * (-b_base)
        sg_shk = ((2.0 / 3.0 / tap_val / tap_val) - (1.0 / tap_val / s3)) * g_base
        sb_shk = ((2.0 / 3.0 / tap_val / tap_val) - (1.0 / tap_val / s3)) * b_base
        mg_shk = (1.0 / 3.0 / tap_val / tap_val) * (-g_base)
        mb_shk = (1.0 / 3.0 / tap_val / tap_val) * (-b_base)
        ng_shk = ((1.0 / s3 / tap_val) - (1.0 / 3.0 / tap_val / tap_val)) * g_base
        nb_shk = ((1.0 / s3 / tap_val) - (1.0 / 3.0 / tap_val / tap_val)) * b_base
        sg_shm = (1.0 - (1.0 / tap_val / s3)) * g_base
        sb_shm = (1.0 - (1.0 / tap_val / s3)) * b_base
        mg_shm = (1.0 / tap_val / s3) * g_base
        mb_shm = (1.0 / tap_val / s3) * b_base
        y_ser1 = assemble([
            [blk(sg_ser, sb_ser), eps_blk(), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(sg_ser, sb_ser), eps_blk()],
            [eps_blk(), blk(mg_ser, mb_ser), blk(sg_ser, sb_ser)],
        ])
        y_ser2 = assemble([
            [blk(sg_ser, sb_ser), blk(mg_ser, mb_ser), eps_blk()],
            [eps_blk(), blk(sg_ser, sb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), eps_blk(), blk(sg_ser, sb_ser)],
        ])
        y_shtk = assemble([
            [blk(sg_shk, sb_shk), blk(mg_shk, mb_shk), blk(ng_shk, nb_shk)],
            [blk(ng_shk, nb_shk), blk(sg_shk, sb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(ng_shk, nb_shk), blk(sg_shk, sb_shk)],
        ])
        y_shtm = assemble([
            [blk(sg_shm, sb_shm), blk(mg_shm, mb_shm), eps_blk()],
            [eps_blk(), blk(sg_shm, sb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), eps_blk(), blk(sg_shm, sb_shm)],
        ])
    elif conn == Transformer3PhConnection.YG_D:
        sg_ser = (1.0 / tap_val / s3) * g_base
        sb_ser = (1.0 / tap_val / s3) * b_base
        mg_ser = (1.0 / tap_val / s3) * (-g_base)
        mb_ser = (1.0 / tap_val / s3) * (-b_base)
        sg_shk = (((1.0 / tap_val) - (1.0 / s3)) / tap_val) * g_base
        sb_shk = (((1.0 / tap_val) - (1.0 / s3)) / tap_val) * b_base
        sg_shm = ((2.0 / 3.0) - (1.0 / tap_val / s3)) * g_base
        sb_shm = ((2.0 / 3.0) - (1.0 / tap_val / s3)) * b_base
        mg_shm = (1.0 / 3.0) * (-g_base)
        mb_shm = (1.0 / 3.0) * (-b_base)
        ng_shm = ((1.0 / tap_val / s3) - (1.0 / 3.0)) * g_base
        nb_shm = ((1.0 / tap_val / s3) - (1.0 / 3.0)) * b_base
        y_ser1 = assemble([
            [blk(sg_ser, sb_ser), blk(mg_ser, mb_ser), eps_blk()],
            [eps_blk(), blk(sg_ser, sb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), eps_blk(), blk(sg_ser, sb_ser)],
        ])
        y_ser2 = assemble([
            [blk(sg_ser, sb_ser), eps_blk(), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(sg_ser, sb_ser), eps_blk()],
            [eps_blk(), blk(mg_ser, mb_ser), blk(sg_ser, sb_ser)],
        ])
        y_shtk = assemble([
            [blk(sg_shk, sb_shk), blk(sg_ser, sb_ser), eps_blk()],
            [eps_blk(), blk(sg_shk, sb_shk), blk(sg_ser, sb_ser)],
            [blk(sg_ser, sb_ser), eps_blk(), blk(sg_shk, sb_shk)],
        ])
        y_shtm = assemble([
            [blk(sg_shm, sb_shm), blk(mg_shm, mb_shm), blk(ng_shm, nb_shm)],
            [blk(ng_shm, nb_shm), blk(sg_shm, sb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), blk(ng_shm, nb_shm), blk(sg_shm, sb_shm)],
        ])
    elif conn in (Transformer3PhConnection.D_Y, Transformer3PhConnection.Y_D):
        sg_ser = ((1.0 / tap_val) / s3) * g_base
        sb_ser = ((1.0 / tap_val) / s3) * b_base
        mg_ser = ((1.0 / tap_val) / s3) * (-g_base)
        mb_ser = ((1.0 / tap_val) / s3) * (-b_base)
        sg_shk = ((2.0 - tap_val * s3) / (3.0 * tap_val * tap_val)) * g_base
        sb_shk = ((2.0 - tap_val * s3) / (3.0 * tap_val * tap_val)) * b_base
        mg_shk = ((tap_val * s3 - 1.0) / (3.0 * tap_val * tap_val)) * g_base
        mb_shk = ((tap_val * s3 - 1.0) / (3.0 * tap_val * tap_val)) * b_base
        ng_shk = ((-1.0) / (3.0 * tap_val * tap_val)) * g_base
        nb_shk = ((-1.0) / (3.0 * tap_val * tap_val)) * b_base
        sg_shm = ((2.0 * tap_val - s3) / (3.0 * tap_val)) * g_base
        sb_shm = ((2.0 * tap_val - s3) / (3.0 * tap_val)) * b_base
        mg_shm = (-1.0 / 3.0) * g_base
        mb_shm = (-1.0 / 3.0) * b_base
        ng_shm = ((s3 - tap_val) / (3.0 * tap_val)) * g_base
        nb_shm = ((s3 - tap_val) / (3.0 * tap_val)) * b_base
        y_ser1 = assemble([
            [blk(sg_ser, sb_ser), blk(mg_ser, mb_ser), eps_blk()],
            [eps_blk(), blk(sg_ser, sb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), eps_blk(), blk(sg_ser, sb_ser)],
        ])
        y_ser2 = assemble([
            [blk(sg_ser, sb_ser), eps_blk(), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(sg_ser, sb_ser), eps_blk()],
            [eps_blk(), blk(mg_ser, mb_ser), blk(sg_ser, sb_ser)],
        ])
        y_shtk = assemble([
            [blk(sg_shk, sb_shk), blk(mg_shk, mb_shk), blk(ng_shk, nb_shk)],
            [blk(ng_shk, nb_shk), blk(sg_shk, sb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(ng_shk, nb_shk), blk(sg_shk, sb_shk)],
        ])
        y_shtm = assemble([
            [blk(sg_shm, sb_shm), blk(mg_shm, mb_shm), blk(ng_shm, nb_shm)],
            [blk(ng_shm, nb_shm), blk(sg_shm, sb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), blk(ng_shm, nb_shm), blk(sg_shm, sb_shm)],
        ])
    elif conn == Transformer3PhConnection.Y_YG:
        sg_ser = ((1.0 / tap_val) / 3.0) * 2.0 * g_base
        sb_ser = ((1.0 / tap_val) / 3.0) * 2.0 * b_base
        mg_ser = ((1.0 / tap_val) / 3.0) * (-g_base)
        mb_ser = ((1.0 / tap_val) / 3.0) * (-b_base)
        sg_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * 2.0 * g_base
        sb_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * 2.0 * b_base
        mg_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * (-g_base)
        mb_shk = ((1.0 - tap_val) / (3.0 * tap_val * tap_val)) * (-b_base)
        sg_shm = ((3.0 * tap_val - 2.0) / (3.0 * tap_val)) * g_base
        sb_shm = ((3.0 * tap_val - 2.0) / (3.0 * tap_val)) * b_base
        mg_shm = (1.0 / (3.0 * tap_val)) * g_base
        mb_shm = (1.0 / (3.0 * tap_val)) * b_base
        y_ser1 = assemble([
            [blk(sg_ser, sb_ser), blk(mg_ser, mb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(sg_ser, sb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(mg_ser, mb_ser), blk(sg_ser, sb_ser)],
        ])
        y_ser2 = y_ser1
        y_shtk = assemble([
            [blk(sg_shk, sb_shk), blk(mg_shk, mb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(sg_shk, sb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(mg_shk, mb_shk), blk(sg_shk, sb_shk)],
        ])
        y_shtm = assemble([
            [blk(sg_shm, sb_shm), blk(mg_shm, mb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), blk(sg_shm, sb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), blk(mg_shm, mb_shm), blk(sg_shm, sb_shm)],
        ])
    else:
        sg_ser = ((1.0 / tap_val) / 3.0) * 2.0 * g_base
        sb_ser = ((1.0 / tap_val) / 3.0) * 2.0 * b_base
        mg_ser = ((1.0 / tap_val) / 3.0) * (-g_base)
        mb_ser = ((1.0 / tap_val) / 3.0) * (-b_base)
        sg_shk = ((3.0 - 2.0 * tap_val) / (3.0 * tap_val * tap_val)) * g_base
        sb_shk = ((3.0 - 2.0 * tap_val) / (3.0 * tap_val * tap_val)) * b_base
        mg_shk = (1.0 / (3.0 * tap_val)) * g_base
        mb_shk = (1.0 / (3.0 * tap_val)) * b_base
        sg_shm = ((tap_val - 1.0) / (3.0 * tap_val)) * 2.0 * g_base
        sb_shm = ((tap_val - 1.0) / (3.0 * tap_val)) * 2.0 * b_base
        mg_shm = ((tap_val - 1.0) / (3.0 * tap_val)) * (-g_base)
        mb_shm = ((tap_val - 1.0) / (3.0 * tap_val)) * (-b_base)
        y_ser1 = assemble([
            [blk(sg_ser, sb_ser), blk(mg_ser, mb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(sg_ser, sb_ser), blk(mg_ser, mb_ser)],
            [blk(mg_ser, mb_ser), blk(mg_ser, mb_ser), blk(sg_ser, sb_ser)],
        ])
        y_ser2 = y_ser1
        y_shtk = assemble([
            [blk(sg_shk, sb_shk), blk(mg_shk, mb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(sg_shk, sb_shk), blk(mg_shk, mb_shk)],
            [blk(mg_shk, mb_shk), blk(mg_shk, mb_shk), blk(sg_shk, sb_shk)],
        ])
        y_shtm = assemble([
            [blk(sg_shm, sb_shm), blk(mg_shm, mb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), blk(sg_shm, sb_shm), blk(mg_shm, mb_shm)],
            [blk(mg_shm, mb_shm), blk(mg_shm, mb_shm), blk(sg_shm, sb_shm)],
        ])

    a_mat = y_ser1 + y_shtk
    b_mat = -y_ser1
    c_mat = -y_ser2
    d_mat = y_ser2 + y_shtm
    return np.block([[a_mat, b_mat], [c_mat, d_mat]])


def test_transformer_3ph_defaults_and_equilibrium() -> None:
    """Default build has 12 ports, 12 algebraic equations, and zero residual at equilibrium."""
    block: Block = build_transformer_3ph_template(VarFactory()).block
    assert len(block.state_vars) == 0
    assert len(block.in_vars) == 12
    assert len(block.out_vars) == 12
    assert len(block.algebraic_vars) == 12
    assert len(block.algebraic_eqs) == 12

    bindings: dict[int, float] = dict()
    for param, expr in block.parameters.items():
        bindings[param.uid] = expr.eval_uid(bindings)

    s3_half: float = math.sqrt(3.0) / 2.0
    balanced_v: list[float] = [1.0, 0.0, -0.5, -s3_half, -0.5, s3_half] * 2
    for var, val in zip(block.in_vars, balanced_v):
        bindings[var.uid] = val

    for var, expr in block.init_eqs.items():
        bindings[var.uid] = expr.eval_uid(bindings)

    residuals: list[float] = [eq.eval_uid(bindings) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


@pytest.mark.parametrize("conn", list(Transformer3PhConnection))
def test_transformer_3ph_matches_openipsl_pi_matrix(conn: Transformer3PhConnection) -> None:
    """Every connection mode reproduces the exact OpenIPSL 12x12 OperPI matrix."""
    r_val: float = 0.02
    x_val: float = 0.15
    tap_val: float = 1.05
    block: Block = build_transformer_3ph_template(
        VarFactory(),
        connection=conn,
        tap=tap_val,
        X=x_val,
        R=r_val,
    ).block

    bindings: dict[int, float] = dict()
    for param, expr in block.parameters.items():
        bindings[param.uid] = expr.eval_uid(bindings)

    v_vec: np.ndarray = np.array(
        [1.0, 0.1, -0.45, -0.82, -0.52, 0.88, 0.95, -0.05, -0.48, -0.79, -0.47, 0.84],
        dtype=float,
    )
    for var, val in zip(block.in_vars, v_vec):
        bindings[var.uid] = float(val)

    for var, expr in block.init_eqs.items():
        bindings[var.uid] = expr.eval_uid(bindings)

    actual_currents: np.ndarray = np.array([bindings[var.uid] for var in block.out_vars], dtype=float)
    expected_currents: np.ndarray = _openipsl_reference_pi_matrix(conn, x_val, r_val, tap_val) @ v_vec
    np.testing.assert_allclose(actual_currents, expected_currents, rtol=1e-12, atol=1e-12)

    residuals: list[float] = [eq.eval_uid(bindings) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_transformer_3ph_yg_yg_single_phase_short_circuit_admittance() -> None:
    """With Yg-Yg and secondary shorted, phase-A current equals 1 / (R + jX)."""
    r_val: float = 0.02
    x_val: float = 0.15
    block: Block = build_transformer_3ph_template(
        VarFactory(),
        connection=0,
        tap=1.0,
        X=x_val,
        R=r_val,
    ).block

    bindings: dict[int, float] = dict()
    for param, expr in block.parameters.items():
        bindings[param.uid] = expr.eval_uid(bindings)

    v_vec: list[float] = [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    for var, val in zip(block.in_vars, v_vec):
        bindings[var.uid] = val

    for var, expr in block.init_eqs.items():
        bindings[var.uid] = expr.eval_uid(bindings)

    i_a_in: complex = complex(bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid])
    i_a_out: complex = complex(bindings[block.out_vars[6].uid], bindings[block.out_vars[7].uid])
    expected_y: complex = 1.0 / complex(r_val, x_val)
    assert i_a_in == pytest.approx(expected_y, rel=1e-12, abs=1e-12)
    assert i_a_out == pytest.approx(-expected_y, rel=1e-12, abs=1e-12)


def test_transformer_3ph_invalid_parameters() -> None:
    """Zero tap, zero impedance, or nonfinite parameters raise ValueError."""
    vf: VarFactory = VarFactory()
    with pytest.raises(ValueError):
        build_transformer_3ph_template(vf, tap=0.0)
    with pytest.raises(ValueError):
        build_transformer_3ph_template(vf, R=0.0, X=0.0)
    with pytest.raises(ValueError):
        build_transformer_3ph_template(vf, X=float("nan"))
