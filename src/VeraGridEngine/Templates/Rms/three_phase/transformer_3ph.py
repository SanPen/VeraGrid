# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Transformer_3Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase two-winding PI-equivalent transformer model (Transformer_3Ph)."""
from __future__ import annotations

from enum import Enum
import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType


class Transformer3PhConnection(Enum):
    """Winding connection configurations for the three-phase transformer."""

    YG_YG = 0
    D_D = 1
    Y_Y = 2
    D_YG = 3
    YG_D = 4
    D_Y = 5
    Y_D = 6
    Y_YG = 7
    YG_Y = 8


def _zero_6x6() -> list[list[Expr | None]]:
    """Create a 6x6 matrix initialized with ``None`` (exact zero).

    :return: Empty 6x6 expression matrix.
    """
    matrix: list[list[Expr | None]] = list()
    for _ in range(6):
        row: list[Expr | None] = list((None, None, None, None, None, None))
        matrix.append(row)
    return matrix


def _add_admittance_block(
    matrix: list[list[Expr | None]],
    block_row: int,
    block_col: int,
    coeff: Expr,
    g_base: Expr,
    b_base: Expr,
) -> None:
    """Accumulate a 2x2 rectangular admittance block ``coeff * [[g, -b], [b, g]]``.

    :param matrix: Target 6x6 expression matrix updated in place.
    :param block_row: Phase block row index (0, 1, or 2).
    :param block_col: Phase block column index (0, 1, or 2).
    :param coeff: Scalar multiplier for the admittance block.
    :param g_base: Base series conductance ``R / (R^2 + X^2)``.
    :param b_base: Base series susceptance ``-X / (R^2 + X^2)``.
    :return: None.
    """
    r0: int = 2 * block_row
    c0: int = 2 * block_col
    g_val: Expr = coeff * g_base
    b_val: Expr = coeff * b_base
    entries: tuple[tuple[int, int, Expr], ...] = (
        (r0, c0, g_val),
        (r0, c0 + 1, -b_val),
        (r0 + 1, c0, b_val),
        (r0 + 1, c0 + 1, g_val),
    )
    for r_idx, c_idx, val in entries:
        existing: Expr | None = matrix[r_idx][c_idx]
        if existing is None:
            matrix[r_idx][c_idx] = val
        else:
            matrix[r_idx][c_idx] = existing + val


def _add_eps_block(
    matrix: list[list[Expr | None]],
    block_row: int,
    block_col: int,
    eps_const: Const,
) -> None:
    """Accumulate the 2x2 ``1e-6`` coupling block used by models.

    :param matrix: Target 6x6 expression matrix updated in place.
    :param block_row: Phase block row index (0, 1, or 2).
    :param block_col: Phase block column index (0, 1, or 2).
    :param eps_const: Symbolic constant ``1e-6``.
    :return: None.
    """
    r0: int = 2 * block_row
    c0: int = 2 * block_col
    for dr in range(2):
        for dc in range(2):
            existing: Expr | None = matrix[r0 + dr][c0 + dc]
            if existing is None:
                matrix[r0 + dr][c0 + dc] = eps_const
            else:
                matrix[r0 + dr][c0 + dc] = existing + eps_const


def _fill_3x3_blocks(
    pattern: tuple[
        tuple[Expr | None, Expr | None, Expr | None],
        tuple[Expr | None, Expr | None, Expr | None],
        tuple[Expr | None, Expr | None, Expr | None],
    ],
    g_base: Expr,
    b_base: Expr,
    eps_const: Const | None,
) -> list[list[Expr | None]]:
    """Build a 6x6 matrix from a 3x3 pattern of phase-block coefficients.

    :param pattern: 3x3 grid of scalar coefficients (``None`` inserts ``eps_const`` if given, else 0).
    :param g_base: Base series conductance ``R / (R^2 + X^2)``.
    :param b_base: Base series susceptance ``-X / (R^2 + X^2)``.
    :param eps_const: Optional ``1e-6`` constant for ``None`` entries.
    :return: Populated 6x6 expression matrix.
    """
    mat: list[list[Expr | None]] = _zero_6x6()
    for br in range(3):
        for bc in range(3):
            coeff: Expr | None = pattern[br][bc]
            if coeff is not None:
                _add_admittance_block(mat, br, bc, coeff, g_base, b_base)
            elif eps_const is not None:
                _add_eps_block(mat, br, bc, eps_const)
            else:
                pass
    return mat


def _add_6x6(
    left: list[list[Expr | None]],
    right: list[list[Expr | None]],
) -> list[list[Expr | None]]:
    """Add two 6x6 sparse expression matrices.

    :param left: First 6x6 expression matrix.
    :param right: Second 6x6 expression matrix.
    :return: Elementwise sum matrix.
    """
    result: list[list[Expr | None]] = _zero_6x6()
    for r in range(6):
        for c in range(6):
            lv: Expr | None = left[r][c]
            rv: Expr | None = right[r][c]
            if lv is not None and rv is not None:
                result[r][c] = lv + rv
            elif lv is not None:
                result[r][c] = lv
            elif rv is not None:
                result[r][c] = rv
            else:
                pass
    return result


def _neg_6x6(mat: list[list[Expr | None]]) -> list[list[Expr | None]]:
    """Negate a 6x6 sparse expression matrix.

    :param mat: Input 6x6 expression matrix.
    :return: Negated 6x6 expression matrix.
    """
    result: list[list[Expr | None]] = _zero_6x6()
    for r in range(6):
        for c in range(6):
            val: Expr | None = mat[r][c]
            if val is not None:
                result[r][c] = -val
            else:
                pass
    return result


def _build_pi_blocks(
    connection: Transformer3PhConnection,
    r_var: Var,
    x_var: Var,
    tap_var: Var,
) -> tuple[
    list[list[Expr | None]],
    list[list[Expr | None]],
    list[list[Expr | None]],
    list[list[Expr | None]],
]:
    """Construct the four 6x6 PI-equivalent admittance blocks (A, B, C, D).

    :param connection: Winding connection configuration.
    :param r_var: Winding copper resistance symbol (p.u.).
    :param x_var: Leakage reactance symbol (p.u.).
    :param tap_var: Nominal tap ratio symbol ``Vs / Vp``.
    :return: Tuple ``(Amat, Bmat, Cmat, Dmat)`` of 6x6 expression matrices.
    """
    inv_z2: Expr = Const(1.0) / (r_var * r_var + x_var * x_var)
    g_base: Expr = r_var * inv_z2
    b_base: Expr = -x_var * inv_z2
    eps_const: Const = Const(1e-6)
    sqrt3: float = math.sqrt(3.0)

    y_ser1: list[list[Expr | None]]
    y_ser2: list[list[Expr | None]]
    y_shtk: list[list[Expr | None]]
    y_shtm: list[list[Expr | None]]

    if connection == Transformer3PhConnection.YG_YG:
        c_ser: Expr = Const(1.0) / tap_var
        c_shk: Expr = (Const(1.0) / tap_var) * ((Const(1.0) / tap_var) - Const(1.0))
        c_shm: Expr = Const(1.0) - (Const(1.0) / tap_var)
        y_ser1 = _fill_3x3_blocks(
            ((c_ser, None, None), (None, c_ser, None), (None, None, c_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_ser2 = y_ser1
        y_shtk = _fill_3x3_blocks(
            ((c_shk, None, None), (None, c_shk, None), (None, None, c_shk)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtm = _fill_3x3_blocks(
            ((c_shm, None, None), (None, c_shm, None), (None, None, c_shm)),
            g_base,
            b_base,
            eps_const,
        )
    elif connection == Transformer3PhConnection.D_D or connection == Transformer3PhConnection.Y_Y:
        s_ser: Expr = Const(2.0 / 3.0) / tap_var
        m_ser: Expr = Const(-1.0 / 3.0) / tap_var
        shk_factor: Expr = (Const(1.0) - tap_var) / (Const(3.0) * tap_var * tap_var)
        s_shk: Expr = Const(2.0) * shk_factor
        m_shk: Expr = -shk_factor
        y_ser1 = _fill_3x3_blocks(
            ((s_ser, m_ser, m_ser), (m_ser, s_ser, m_ser), (m_ser, m_ser, s_ser)),
            g_base,
            b_base,
            None,
        )
        y_ser2 = y_ser1
        y_shtk = _fill_3x3_blocks(
            ((s_shk, m_shk, m_shk), (m_shk, s_shk, m_shk), (m_shk, m_shk, s_shk)),
            g_base,
            b_base,
            None,
        )
        y_shtm = _zero_6x6()
    elif connection == Transformer3PhConnection.D_YG:
        s_ser = Const(1.0 / sqrt3) / tap_var
        m_ser = -s_ser
        s_shk = (Const(2.0 / 3.0) / (tap_var * tap_var)) - s_ser
        m_shk = Const(-1.0 / 3.0) / (tap_var * tap_var)
        n_shk: Expr = s_ser - (Const(1.0 / 3.0) / (tap_var * tap_var))
        s_shm: Expr = Const(1.0) - s_ser
        m_shm: Expr = s_ser
        y_ser1 = _fill_3x3_blocks(
            ((s_ser, None, m_ser), (m_ser, s_ser, None), (None, m_ser, s_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_ser2 = _fill_3x3_blocks(
            ((s_ser, m_ser, None), (None, s_ser, m_ser), (m_ser, None, s_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtk = _fill_3x3_blocks(
            ((s_shk, m_shk, n_shk), (n_shk, s_shk, m_shk), (m_shk, n_shk, s_shk)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtm = _fill_3x3_blocks(
            ((s_shm, m_shm, None), (None, s_shm, m_shm), (m_shm, None, s_shm)),
            g_base,
            b_base,
            eps_const,
        )
    elif connection == Transformer3PhConnection.YG_D:
        s_ser = Const(1.0 / sqrt3) / tap_var
        m_ser = -s_ser
        s_shk = ((Const(1.0) / tap_var) - Const(1.0 / sqrt3)) / tap_var
        s_shm = Const(2.0 / 3.0) - s_ser
        m_shm = Const(-1.0 / 3.0)
        n_shm: Expr = s_ser - Const(1.0 / 3.0)
        y_ser1 = _fill_3x3_blocks(
            ((s_ser, m_ser, None), (None, s_ser, m_ser), (m_ser, None, s_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_ser2 = _fill_3x3_blocks(
            ((s_ser, None, m_ser), (m_ser, s_ser, None), (None, m_ser, s_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtk = _fill_3x3_blocks(
            ((s_shk, s_ser, None), (None, s_shk, s_ser), (s_ser, None, s_shk)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtm = _fill_3x3_blocks(
            ((s_shm, m_shm, n_shm), (n_shm, s_shm, m_shm), (m_shm, n_shm, s_shm)),
            g_base,
            b_base,
            eps_const,
        )
    elif connection == Transformer3PhConnection.D_Y or connection == Transformer3PhConnection.Y_D:
        s_ser = Const(1.0 / sqrt3) / tap_var
        m_ser = -s_ser
        denom_k: Expr = Const(3.0) * tap_var * tap_var
        s_shk = (Const(2.0) - tap_var * Const(sqrt3)) / denom_k
        m_shk = (tap_var * Const(sqrt3) - Const(1.0)) / denom_k
        n_shk = Const(-1.0) / denom_k
        denom_m: Expr = Const(3.0) * tap_var
        s_shm = (Const(2.0) * tap_var - Const(sqrt3)) / denom_m
        m_shm = Const(-1.0 / 3.0)
        n_shm = (Const(sqrt3) - tap_var) / denom_m
        y_ser1 = _fill_3x3_blocks(
            ((s_ser, m_ser, None), (None, s_ser, m_ser), (m_ser, None, s_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_ser2 = _fill_3x3_blocks(
            ((s_ser, None, m_ser), (m_ser, s_ser, None), (None, m_ser, s_ser)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtk = _fill_3x3_blocks(
            ((s_shk, m_shk, n_shk), (n_shk, s_shk, m_shk), (m_shk, n_shk, s_shk)),
            g_base,
            b_base,
            eps_const,
        )
        y_shtm = _fill_3x3_blocks(
            ((s_shm, m_shm, n_shm), (n_shm, s_shm, m_shm), (m_shm, n_shm, s_shm)),
            g_base,
            b_base,
            eps_const,
        )
    elif connection == Transformer3PhConnection.Y_YG:
        s_ser = Const(2.0 / 3.0) / tap_var
        m_ser = Const(-1.0 / 3.0) / tap_var
        shk_factor = (Const(1.0) - tap_var) / (Const(3.0) * tap_var * tap_var)
        s_shk = Const(2.0) * shk_factor
        m_shk = -shk_factor
        s_shm = (Const(3.0) * tap_var - Const(2.0)) / (Const(3.0) * tap_var)
        m_shm = Const(1.0 / 3.0) / tap_var
        y_ser1 = _fill_3x3_blocks(
            ((s_ser, m_ser, m_ser), (m_ser, s_ser, m_ser), (m_ser, m_ser, s_ser)),
            g_base,
            b_base,
            None,
        )
        y_ser2 = y_ser1
        y_shtk = _fill_3x3_blocks(
            ((s_shk, m_shk, m_shk), (m_shk, s_shk, m_shk), (m_shk, m_shk, s_shk)),
            g_base,
            b_base,
            None,
        )
        y_shtm = _fill_3x3_blocks(
            ((s_shm, m_shm, m_shm), (m_shm, s_shm, m_shm), (m_shm, m_shm, s_shm)),
            g_base,
            b_base,
            None,
        )
    else:
        # Transformer3PhConnection.YG_Y
        s_ser = Const(2.0 / 3.0) / tap_var
        m_ser = Const(-1.0 / 3.0) / tap_var
        s_shk = (Const(3.0) - Const(2.0) * tap_var) / (Const(3.0) * tap_var * tap_var)
        m_shk = Const(1.0 / 3.0) / tap_var
        shm_factor: Expr = (tap_var - Const(1.0)) / (Const(3.0) * tap_var)
        s_shm = Const(2.0) * shm_factor
        m_shm = -shm_factor
        y_ser1 = _fill_3x3_blocks(
            ((s_ser, m_ser, m_ser), (m_ser, s_ser, m_ser), (m_ser, m_ser, s_ser)),
            g_base,
            b_base,
            None,
        )
        y_ser2 = y_ser1
        y_shtk = _fill_3x3_blocks(
            ((s_shk, m_shk, m_shk), (m_shk, s_shk, m_shk), (m_shk, m_shk, s_shk)),
            g_base,
            b_base,
            None,
        )
        y_shtm = _fill_3x3_blocks(
            ((s_shm, m_shm, m_shm), (m_shm, s_shm, m_shm), (m_shm, m_shm, s_shm)),
            g_base,
            b_base,
            None,
        )

    a_mat: list[list[Expr | None]] = _add_6x6(y_ser1, y_shtk)
    b_mat: list[list[Expr | None]] = _neg_6x6(y_ser1)
    c_mat: list[list[Expr | None]] = _neg_6x6(y_ser2)
    d_mat: list[list[Expr | None]] = _add_6x6(y_ser2, y_shtm)
    return a_mat, b_mat, c_mat, d_mat


def _mat_vec_sum(
    mat_a: list[list[Expr | None]],
    vec_a: list[Var],
    mat_b: list[list[Expr | None]],
    vec_b: list[Var],
    row: int,
) -> Expr:
    """Compute one row of ``mat_a * vec_a + mat_b * vec_b``.

    :param mat_a: First 6x6 expression matrix.
    :param vec_a: First 6-element variable vector.
    :param mat_b: Second 6x6 expression matrix.
    :param vec_b: Second 6-element variable vector.
    :param row: Row index in ``0..5``.
    :return: Symbolic dot-product expression.
    """
    acc: Expr | None = None
    for col in range(6):
        coeff_a: Expr | None = mat_a[row][col]
        if coeff_a is not None:
            term_a: Expr = coeff_a * vec_a[col]
            if acc is None:
                acc = term_a
            else:
                acc = acc + term_a
        else:
            pass
    for col in range(6):
        coeff_b: Expr | None = mat_b[row][col]
        if coeff_b is not None:
            term_b: Expr = coeff_b * vec_b[col]
            if acc is None:
                acc = term_b
            else:
                acc = acc + term_b
        else:
            pass
    if acc is None:
        return Const(0.0)
    else:
        return acc


def build_transformer_3ph_template(
    vf: VarFactory,
    name: str | None = None,
    connection: Transformer3PhConnection | int = Transformer3PhConnection.YG_YG,
    tap: float = 1.0,
    X: float = 0.001,
    R: float = 0.1,
) -> RmsModelTemplate:
    """Build the ``Transformer_3Ph`` per-phase phasor PI-equivalent template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param connection: Three-phase winding connection (``Transformer3PhConnection`` or 0..8).
    :param tap: Nominal tap ratio ``Vs / Vp`` in per unit.
    :param X: Leakage reactance in per unit.
    :param R: Winding copper resistance in per unit.
    :return: Three-phase transformer RMS template with rectangular per-phase phasor ports.
    :raises ValueError: If parameters are nonfinite, tap is zero, impedance is zero, or connection is invalid.
    """
    if not (math.isfinite(tap) and math.isfinite(X) and math.isfinite(R)):
        raise ValueError("Transformer_3Ph parameters tap, X, and R must be finite")
    elif tap == 0.0:
        raise ValueError("Transformer_3Ph tap ratio must be nonzero")
    elif R * R + X * X == 0.0:
        raise ValueError("Transformer_3Ph impedance R^2 + X^2 must be nonzero")
    else:
        pass

    conn: Transformer3PhConnection
    if isinstance(connection, Transformer3PhConnection):
        conn = connection
    else:
        conn = Transformer3PhConnection(connection)

    templ_name: str = "Transformer_3Ph" if name is None else name
    templ: RmsModelTemplate = RmsModelTemplate(name=templ_name)
    templ.tpe = DeviceType.Transformer2WDevice
    templ.comment = "OpenIPSL Transformer_3Ph per-phase PI-equivalent RMS model"

    # Primary (from) and secondary (to) rectangular phase voltages: A, B, C.
    v_in: list[Var] = list((
        vf.add_var("Vrf_A"),
        vf.add_var("Vif_A"),
        vf.add_var("Vrf_B"),
        vf.add_var("Vif_B"),
        vf.add_var("Vrf_C"),
        vf.add_var("Vif_C"),
    ))
    v_out: list[Var] = list((
        vf.add_var("Vrt_A"),
        vf.add_var("Vit_A"),
        vf.add_var("Vrt_B"),
        vf.add_var("Vit_B"),
        vf.add_var("Vrt_C"),
        vf.add_var("Vit_C"),
    ))

    # Primary (from) and secondary (to) rectangular phase currents: A, B, C.
    i_in: list[Var] = list((
        vf.add_var("Irf_A"),
        vf.add_var("Iif_A"),
        vf.add_var("Irf_B"),
        vf.add_var("Iif_B"),
        vf.add_var("Irf_C"),
        vf.add_var("Iif_C"),
    ))
    i_out: list[Var] = list((
        vf.add_var("Irt_A"),
        vf.add_var("Iit_A"),
        vf.add_var("Irt_B"),
        vf.add_var("Iit_B"),
        vf.add_var("Irt_C"),
        vf.add_var("Iit_C"),
    ))

    r_var: Var = vf.add_var("R")
    x_var: Var = vf.add_var("X")
    tap_var: Var = vf.add_var("tap")

    a_mat, b_mat, c_mat, d_mat = _build_pi_blocks(conn, r_var, x_var, tap_var)

    alg_vars: list[Var] = list()
    alg_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()

    for row in range(6):
        rhs_in: Expr = _mat_vec_sum(a_mat, v_in, b_mat, v_out, row)
        alg_vars.append(i_in[row])
        alg_eqs.append(i_in[row] - rhs_in)
        init_eqs[i_in[row]] = rhs_in

    for row in range(6):
        rhs_out: Expr = _mat_vec_sum(c_mat, v_in, d_mat, v_out, row)
        alg_vars.append(i_out[row])
        alg_eqs.append(i_out[row] - rhs_out)
        init_eqs[i_out[row]] = rhs_out

    in_vars: list[Var] = list()
    for v_var in v_in:
        in_vars.append(v_var)
    for v_var in v_out:
        in_vars.append(v_var)

    out_vars: list[Var] = list()
    for i_var in i_in:
        out_vars.append(i_var)
    for i_var in i_out:
        out_vars.append(i_var)

    block: Block = Block(
        name=templ_name,
        algebraic_vars=alg_vars,
        algebraic_eqs=alg_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        init_eqs=init_eqs,
    )
    block.parameters[r_var] = vf.add_const(R)
    block.parameters[x_var] = vf.add_const(X)
    block.parameters[tap_var] = vf.add_const(tap)

    templ.block = block
    return templ
