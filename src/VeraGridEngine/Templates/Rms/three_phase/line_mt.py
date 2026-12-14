# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Line_MT, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Hybrid positive-sequence/three-phase PI-equivalent line model (Line_MT)."""
from __future__ import annotations

from enum import Enum
import math
import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class MonoTriModelType(Enum):
    """Selection of Norton equivalent admittance representation for MonoTri interfaces."""

    INFINITE_IMPEDANCE = 0
    FINITE_IMPEDANCE = 1


def build_norton_abc_admittance(
    g_0: float,
    b_0: float,
    g_1: float,
    b_1: float,
    g_2: float,
    b_2: float,
    transpose_norton: bool,
) -> np.ndarray:
    """Convert sequence Norton equivalent admittances into a 3x3 phase admittance matrix.

    :param g_0: Zero-sequence Norton conductance in p.u.
    :param b_0: Zero-sequence Norton susceptance in p.u.
    :param g_1: Positive-sequence Norton conductance in p.u.
    :param b_1: Positive-sequence Norton susceptance in p.u.
    :param g_2: Negative-sequence Norton conductance in p.u.
    :param b_2: Negative-sequence Norton susceptance in p.u.
    :param transpose_norton: Whether to use the transposed off-diagonal convention.
    :return: 3x3 complex Norton admittance matrix in abc coordinates.
    """
    sqrt3: float = math.sqrt(3.0)
    y_diag: complex = complex((g_0 + g_1 + g_2) / 3.0, (b_0 + b_1 + b_2) / 3.0)
    # Match the exact LineFcn vs TransformerFcn off-diagonal ordering.
    y_a: complex = complex(
        (2.0 * g_0 - g_1 + b_1 * sqrt3 - g_2 - b_2 * sqrt3) / 6.0,
        (2.0 * b_0 - g_1 * sqrt3 - b_1 + g_2 * sqrt3 - b_2) / 6.0,
    )
    y_b: complex = complex(
        (2.0 * g_0 - g_1 - b_1 * sqrt3 - g_2 + b_2 * sqrt3) / 6.0,
        (2.0 * b_0 + g_1 * sqrt3 - b_1 - g_2 * sqrt3 - b_2) / 6.0,
    )
    if transpose_norton:
        y_12: complex = y_b
        y_13: complex = y_a
    else:
        y_12 = y_a
        y_13 = y_b

    return np.array(
        [
            [y_diag, y_12, y_13],
            [y_13, y_diag, y_12],
            [y_12, y_13, y_diag],
        ],
        dtype=np.complex128,
    )


def apply_sequence_filter(matrix: np.ndarray, positive_only: bool) -> np.ndarray:
    """Apply the positive-sequence or negative/zero-sequence filter to a 3x3 matrix.

    :param matrix: 3x3 complex matrix to filter.
    :param positive_only: True for PositiveFilter, False for NegZerFilter.
    :return: Filtered 3x3 complex matrix.
    """
    sqrt3: float = math.sqrt(3.0)
    if positive_only:
        f_11: complex = complex(1.0 / 3.0, 0.0)
        f_12: complex = complex(-1.0 / 6.0, sqrt3 / 6.0)
        f_13: complex = complex(-1.0 / 6.0, -sqrt3 / 6.0)
    else:
        f_11 = complex(2.0 / 3.0, 0.0)
        f_12 = complex(1.0 / 6.0, -sqrt3 / 6.0)
        f_13 = complex(1.0 / 6.0, sqrt3 / 6.0)

    filter_mat: np.ndarray = np.array(
        [
            [f_11, f_12, f_13],
            [f_13, f_11, f_12],
            [f_12, f_13, f_11],
        ],
        dtype=np.complex128,
    )
    return filter_mat @ matrix


def compute_finite_impedance_matrices(
    y_ser: np.ndarray,
    y_sht_k: np.ndarray,
    y_sht_m: np.ndarray,
    g_0: float,
    b_0: float,
    g_1: float,
    b_1: float,
    g_2: float,
    b_2: float,
    transpose_norton: bool,
) -> tuple[np.ndarray, np.ndarray]:
    """Adjust series and m-side shunt matrices for finite Norton equivalent admittances.

    :param y_ser: 3x3 complex series admittance matrix.
    :param y_sht_k: 3x3 complex k-side shunt admittance matrix.
    :param y_sht_m: 3x3 complex m-side shunt admittance matrix.
    :param g_0: Zero-sequence Norton conductance in p.u.
    :param b_0: Zero-sequence Norton susceptance in p.u.
    :param g_1: Positive-sequence Norton conductance in p.u.
    :param b_1: Positive-sequence Norton susceptance in p.u.
    :param g_2: Negative-sequence Norton conductance in p.u.
    :param b_2: Negative-sequence Norton susceptance in p.u.
    :param transpose_norton: Norton abc off-diagonal convention selector.
    :return: Tuple of (adjusted y_ser, adjusted y_sht_m).
    :raises ValueError: If the Norton/series impedance matrices are singular.
    """
    y_norton: np.ndarray = build_norton_abc_admittance(g_0, b_0, g_1, b_1, g_2, b_2, transpose_norton)
    try:
        z_k: np.ndarray = np.linalg.inv(y_norton + y_sht_k)
        z_ser: np.ndarray = np.linalg.inv(y_ser)
        y_eq: np.ndarray = np.linalg.inv(z_k + z_ser)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Singular matrix encountered in MonoTri finite-impedance calculation") from exc

    y_sht_m_2: np.ndarray = apply_sequence_filter(y_eq, positive_only=False)
    y_ser_new: np.ndarray = apply_sequence_filter(y_ser, positive_only=True)
    y_sht_m_new: np.ndarray = y_sht_m + y_sht_m_2
    return y_ser_new, y_sht_m_new


def compute_monotri_coefficients(
    y_ser: np.ndarray,
    y_sht_k: np.ndarray,
    y_sht_m: np.ndarray,
    y_ser_2: np.ndarray | None = None,
) -> tuple[float, ...]:
    """Compute the 32 real/imaginary interface coefficients for a MonoTri branch.

    :param y_ser: 3x3 complex series admittance matrix (used for p-side A and MB).
    :param y_sht_k: 3x3 complex k-side shunt admittance matrix.
    :param y_sht_m: 3x3 complex m-side shunt admittance matrix.
    :param y_ser_2: Optional 3x3 complex series matrix for abc-side C and D; defaults to y_ser.
    :return: 32-element tuple (Ar, Ai, MB1r, ..., D33i).
    """
    y_ser_abc: np.ndarray = y_ser if y_ser_2 is None else y_ser_2
    sqrt3: float = math.sqrt(3.0)
    # Positive-sequence transformation vectors: a = -0.5 + j*sqrt(3)/2, v1 = [1, a^2, a]^T.
    a_op: complex = complex(-0.5, 0.5 * sqrt3)
    v_pos: np.ndarray = np.array([1.0 + 0.0j, a_op.conjugate(), a_op], dtype=np.complex128)
    v_pos_h: np.ndarray = np.array([1.0 + 0.0j, a_op, a_op.conjugate()], dtype=np.complex128)

    y_kk: np.ndarray = y_ser + y_sht_k
    a_scalar: complex = complex(v_pos_h @ y_kk @ v_pos) / 3.0
    mb_row: np.ndarray = -(v_pos_h @ y_ser) / 3.0
    c_col: np.ndarray = -(y_ser_abc @ v_pos)
    d_mat: np.ndarray = y_ser_abc + y_sht_m

    return (
        float(a_scalar.real), float(a_scalar.imag),
        float(mb_row[0].real), float(mb_row[0].imag),
        float(mb_row[1].real), float(mb_row[1].imag),
        float(mb_row[2].real), float(mb_row[2].imag),
        float(c_col[0].real), float(c_col[0].imag),
        float(c_col[1].real), float(c_col[1].imag),
        float(c_col[2].real), float(c_col[2].imag),
        float(d_mat[0, 0].real), float(d_mat[0, 0].imag),
        float(d_mat[0, 1].real), float(d_mat[0, 1].imag),
        float(d_mat[0, 2].real), float(d_mat[0, 2].imag),
        float(d_mat[1, 0].real), float(d_mat[1, 0].imag),
        float(d_mat[1, 1].real), float(d_mat[1, 1].imag),
        float(d_mat[1, 2].real), float(d_mat[1, 2].imag),
        float(d_mat[2, 0].real), float(d_mat[2, 0].imag),
        float(d_mat[2, 1].real), float(d_mat[2, 1].imag),
        float(d_mat[2, 2].real), float(d_mat[2, 2].imag),
    )


def build_monotri_block(
    vf: VarFactory,
    template_name: str,
    coefficients: tuple[float, ...],
) -> Block:
    """Build the symbolic DAE block for a hybrid positive-sequence/three-phase branch.

    :param vf: Shared symbolic variable factory.
    :param template_name: Name assigned to the block.
    :param coefficients: 32-element tuple of MonoTri real/imaginary admittance coefficients.
    :return: Configured symbolic Block with rectangular current balance equations.
    """
    p_vr: Var = vf.add_var("p_vr", reference=VarPowerFlowReferenceType.Vrf)
    p_vi: Var = vf.add_var("p_vi", reference=VarPowerFlowReferenceType.Vif)
    a_vr: Var = vf.add_var("A_vr")
    a_vi: Var = vf.add_var("A_vi")
    b_vr: Var = vf.add_var("B_vr")
    b_vi: Var = vf.add_var("B_vi")
    c_vr: Var = vf.add_var("C_vr")
    c_vi: Var = vf.add_var("C_vi")

    p_ir: Var = vf.add_var("p_ir", reference=VarPowerFlowReferenceType.Irf)
    p_ii: Var = vf.add_var("p_ii", reference=VarPowerFlowReferenceType.Iif)
    a_ir: Var = vf.add_var("A_ir")
    a_ii: Var = vf.add_var("A_ii")
    b_ir: Var = vf.add_var("B_ir")
    b_ii: Var = vf.add_var("B_ii")
    c_ir: Var = vf.add_var("C_ir")
    c_ii: Var = vf.add_var("C_ii")

    coeff_names: tuple[str, ...] = (
        "Ar", "Ai", "MB1r", "MB1i", "MB2r", "MB2i", "MB3r", "MB3i",
        "C1r", "C1i", "C2r", "C2i", "C3r", "C3i",
        "D11r", "D11i", "D12r", "D12i", "D13r", "D13i",
        "D21r", "D21i", "D22r", "D22i", "D23r", "D23i",
        "D31r", "D31i", "D32r", "D32i", "D33r", "D33i",
    )
    coeff_vars: list[Var] = list()
    parameters: dict[Var, Const] = dict()
    for coeff_name, coeff_val in zip(coeff_names, coefficients):
        coeff_var: Var = vf.add_var(coeff_name)
        coeff_vars.append(coeff_var)
        parameters[coeff_var] = vf.add_const(coeff_val)

    # Unpack parameter symbols in the exact order of coeff_names.
    (
        ar, ai, mb1r, mb1i, mb2r, mb2i, mb3r, mb3i,
        c1r, c1i, c2r, c2i, c3r, c3i,
        d11r, d11i, d12r, d12i, d13r, d13i,
        d21r, d21i, d22r, d22i, d23r, d23i,
        d31r, d31i, d32r, d32i, d33r, d33i,
    ) = coeff_vars

    # Assemble complex-product current expressions I = Y * V at each port.
    rhs_p_ir: Expr = (
        ar * p_vr - ai * p_vi + mb1r * a_vr - mb1i * a_vi
        + mb2r * b_vr - mb2i * b_vi + mb3r * c_vr - mb3i * c_vi
    )
    rhs_p_ii: Expr = (
        ar * p_vi + ai * p_vr + mb1r * a_vi + mb1i * a_vr
        + mb2r * b_vi + mb2i * b_vr + mb3r * c_vi + mb3i * c_vr
    )
    rhs_a_ir: Expr = (
        c1r * p_vr - c1i * p_vi + d11r * a_vr - d11i * a_vi
        + d12r * b_vr - d12i * b_vi + d13r * c_vr - d13i * c_vi
    )
    rhs_a_ii: Expr = (
        c1r * p_vi + c1i * p_vr + d11r * a_vi + d11i * a_vr
        + d12r * b_vi + d12i * b_vr + d13r * c_vi + d13i * c_vr
    )
    rhs_b_ir: Expr = (
        c2r * p_vr - c2i * p_vi + d21r * a_vr - d21i * a_vi
        + d22r * b_vr - d22i * b_vi + d23r * c_vr - d23i * c_vi
    )
    rhs_b_ii: Expr = (
        c2r * p_vi + c2i * p_vr + d21r * a_vi + d21i * a_vr
        + d22r * b_vi + d22i * b_vr + d23r * c_vi + d23i * c_vr
    )
    rhs_c_ir: Expr = (
        c3r * p_vr - c3i * p_vi + d31r * a_vr - d31i * a_vi
        + d32r * b_vr - d32i * b_vi + d33r * c_vr - d33i * c_vi
    )
    rhs_c_ii: Expr = (
        c3r * p_vi + c3i * p_vr + d31r * a_vi + d31i * a_vr
        + d32r * b_vi + d32i * b_vr + d33r * c_vi + d33i * c_vr
    )

    in_vars: list[Var] = [p_vr, p_vi, a_vr, a_vi, b_vr, b_vi, c_vr, c_vi]
    out_vars: list[Var] = [p_ir, p_ii, a_ir, a_ii, b_ir, b_ii, c_ir, c_ii]

    block: Block = Block(
        name=template_name,
        algebraic_vars=list(out_vars),
        algebraic_eqs=[
            p_ir - rhs_p_ir,
            p_ii - rhs_p_ii,
            a_ir - rhs_a_ir,
            a_ii - rhs_a_ii,
            b_ir - rhs_b_ir,
            b_ii - rhs_b_ii,
            c_ir - rhs_c_ir,
            c_ii - rhs_c_ii,
        ],
        in_vars=in_vars,
        out_vars=out_vars,
    )
    block.parameters = parameters

    # Balanced 1.0 p.u. positive-sequence operating point for standalone initialization.
    sqrt3_half: float = 0.5 * math.sqrt(3.0)
    block.init_eqs = {
        p_vr: Const(1.0),
        p_vi: Const(0.0),
        a_vr: Const(1.0),
        a_vi: Const(0.0),
        b_vr: Const(-0.5),
        b_vi: Const(-sqrt3_half),
        c_vr: Const(-0.5),
        c_vi: Const(sqrt3_half),
        p_ir: rhs_p_ir,
        p_ii: rhs_p_ii,
        a_ir: rhs_a_ir,
        a_ii: rhs_a_ii,
        b_ir: rhs_b_ir,
        b_ii: rhs_b_ii,
        c_ir: rhs_c_ir,
        c_ii: rhs_c_ii,
    }
    block.external_mapping = {
        VarPowerFlowReferenceType.Vrf: p_vr,
        VarPowerFlowReferenceType.Vif: p_vi,
        VarPowerFlowReferenceType.Irf: p_ir,
        VarPowerFlowReferenceType.Iif: p_ii,
    }
    return block


def build_line_mt_template(
    vf: VarFactory,
    name: str | None = None,
    model_type: MonoTriModelType = MonoTriModelType.INFINITE_IMPEDANCE,
    g_ser_aa: float = 0.0,
    b_ser_aa: float = -10.0,
    g_ser_ab: float = 0.0,
    b_ser_ab: float = 0.0,
    g_ser_ac: float = 0.0,
    b_ser_ac: float = 0.0,
    g_ser_bb: float = 0.0,
    b_ser_bb: float = -10.0,
    g_ser_bc: float = 0.0,
    b_ser_bc: float = 0.0,
    g_ser_cc: float = 0.0,
    b_ser_cc: float = -10.0,
    b_sht_aa: float = 0.0,
    b_sht_ab: float = 0.0,
    b_sht_ac: float = 0.0,
    b_sht_bb: float = 0.0,
    b_sht_bc: float = 0.0,
    b_sht_cc: float = 0.0,
    g_0: float = 0.0,
    b_0: float = 0.0,
    g_1: float = 0.0,
    b_1: float = 0.0,
    g_2: float = 0.0,
    b_2: float = 0.0,
) -> RmsModelTemplate:
    """Build the hybrid positive-sequence/three-phase PI-equivalent line template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param model_type: Infinite or finite Norton equivalent admittance model.
    :param g_ser_aa: Series conductance matrix element (a, a) in p.u.
    :param b_ser_aa: Series susceptance matrix element (a, a) in p.u.
    :param g_ser_ab: Series conductance matrix element (a, b) in p.u.
    :param b_ser_ab: Series susceptance matrix element (a, b) in p.u.
    :param g_ser_ac: Series conductance matrix element (a, c) in p.u.
    :param b_ser_ac: Series susceptance matrix element (a, c) in p.u.
    :param g_ser_bb: Series conductance matrix element (b, b) in p.u.
    :param b_ser_bb: Series susceptance matrix element (b, b) in p.u.
    :param g_ser_bc: Series conductance matrix element (b, c) in p.u.
    :param b_ser_bc: Series susceptance matrix element (b, c) in p.u.
    :param g_ser_cc: Series conductance matrix element (c, c) in p.u.
    :param b_ser_cc: Series susceptance matrix element (c, c) in p.u.
    :param b_sht_aa: Half shunt susceptance matrix element (a, a) in p.u.
    :param b_sht_ab: Half shunt susceptance matrix element (a, b) in p.u.
    :param b_sht_ac: Half shunt susceptance matrix element (a, c) in p.u.
    :param b_sht_bb: Half shunt susceptance matrix element (b, b) in p.u.
    :param b_sht_bc: Half shunt susceptance matrix element (b, c) in p.u.
    :param b_sht_cc: Half shunt susceptance matrix element (c, c) in p.u.
    :param g_0: Zero-sequence Norton equivalent conductance in p.u.
    :param b_0: Zero-sequence Norton equivalent susceptance in p.u.
    :param g_1: Positive-sequence Norton equivalent conductance in p.u.
    :param b_1: Positive-sequence Norton equivalent susceptance in p.u.
    :param g_2: Negative-sequence Norton equivalent conductance in p.u.
    :param b_2: Negative-sequence Norton equivalent susceptance in p.u.
    :return: Configured RmsModelTemplate for Line_MT.
    :raises ValueError: If any parameter is nonfinite or finite-impedance inversion fails.
    """
    numeric_params: tuple[float, ...] = (
        g_ser_aa, b_ser_aa, g_ser_ab, b_ser_ab, g_ser_ac, b_ser_ac,
        g_ser_bb, b_ser_bb, g_ser_bc, b_ser_bc, g_ser_cc, b_ser_cc,
        b_sht_aa, b_sht_ab, b_sht_ac, b_sht_bb, b_sht_bc, b_sht_cc,
        g_0, b_0, g_1, b_1, g_2, b_2,
    )
    if not all(math.isfinite(val) for val in numeric_params):
        raise ValueError("Line_MT parameters must be finite")
    else:
        pass

    y_ser: np.ndarray = np.array(
        [
            [complex(g_ser_aa, b_ser_aa), complex(g_ser_ab, b_ser_ab), complex(g_ser_ac, b_ser_ac)],
            [complex(g_ser_ab, b_ser_ab), complex(g_ser_bb, b_ser_bb), complex(g_ser_bc, b_ser_bc)],
            [complex(g_ser_ac, b_ser_ac), complex(g_ser_bc, b_ser_bc), complex(g_ser_cc, b_ser_cc)],
        ],
        dtype=np.complex128,
    )
    y_sht: np.ndarray = np.array(
        [
            [complex(0.0, b_sht_aa), complex(0.0, b_sht_ab), complex(0.0, b_sht_ac)],
            [complex(0.0, b_sht_ab), complex(0.0, b_sht_bb), complex(0.0, b_sht_bc)],
            [complex(0.0, b_sht_ac), complex(0.0, b_sht_bc), complex(0.0, b_sht_cc)],
        ],
        dtype=np.complex128,
    )

    if model_type == MonoTriModelType.INFINITE_IMPEDANCE:
        y_ser_eff: np.ndarray = y_ser
        y_sht_m_eff: np.ndarray = y_sht
    elif model_type == MonoTriModelType.FINITE_IMPEDANCE:
        y_ser_eff, y_sht_m_eff = compute_finite_impedance_matrices(
            y_ser=y_ser,
            y_sht_k=y_sht,
            y_sht_m=y_sht,
            g_0=g_0,
            b_0=b_0,
            g_1=g_1,
            b_1=b_1,
            g_2=g_2,
            b_2=b_2,
            transpose_norton=False,
        )
    else:
        raise ValueError("Unsupported MonoTriModelType")

    coefficients: tuple[float, ...] = compute_monotri_coefficients(
        y_ser=y_ser_eff,
        y_sht_k=y_sht,
        y_sht_m=y_sht_m_eff,
    )

    template_name: str = "Line_MT" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=template_name)
    template.tpe = DeviceType.LineDevice
    template.block = build_monotri_block(vf=vf, template_name=template_name, coefficients=coefficients)
    template.comment = "Hybrid positive-sequence/three-phase PI-equivalent line (OpenIPSL Line_MT)"
    return template
