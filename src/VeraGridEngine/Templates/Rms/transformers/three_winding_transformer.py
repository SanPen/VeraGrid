# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ThreeWindingTransformer, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT ThreeWindingTransformer RMS template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var, cos, sin
from VeraGridEngine.enumerations import DeviceType


def build_three_winding_transformer_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    V_b: float = 40e3,
    Sn: float = 100e6,
    Vn: float = 40e3,
    r12: float = 0.01,
    r13: float = 0.01,
    r23: float = 0.01,
    x12: float = 0.1,
    x13: float = 0.1,
    x23: float = 0.1,
    m: float = 0.98,
) -> RmsModelTemplate:
    """Build the PSAT three-winding transformer RMS template.

    Models a three-winding transformer as a star equivalent of three
    two-winding branches meeting at a fictitious internal star bus, with
    fixed off-nominal tap ratio ``m`` on winding 1.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base apparent power in VA.
    :param V_b: Sending-end bus base voltage in V.
    :param Sn: Transformer rated apparent power in VA.
    :param Vn: Transformer rated voltage in V.
    :param r12: Short-circuit resistance between windings 1 and 2 in p.u. on transformer base.
    :param r13: Short-circuit resistance between windings 1 and 3 in p.u. on transformer base.
    :param r23: Short-circuit resistance between windings 2 and 3 in p.u. on transformer base.
    :param x12: Short-circuit reactance between windings 1 and 2 in p.u. on transformer base.
    :param x13: Short-circuit reactance between windings 1 and 3 in p.u. on transformer base.
    :param x23: Short-circuit reactance between windings 2 and 3 in p.u. on transformer base.
    :param m: Fixed off-nominal tap ratio on winding 1.
    :return: RMS template for a three-winding transformer.
    :raises ValueError: If parameters are non-finite, bases/ratings are non-positive, tap is zero, or any star branch impedance is zero.
    """
    values: tuple[float, ...] = (S_b, V_b, Sn, Vn, r12, r13, r23, x12, x13, x23, m)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("ThreeWindingTransformer parameters must be finite")
    elif S_b <= 0.0 or V_b <= 0.0 or Sn <= 0.0 or Vn <= 0.0:
        raise ValueError("ThreeWindingTransformer base and rated power/voltage must be positive")
    elif m == 0.0:
        raise ValueError("ThreeWindingTransformer tap ratio m must be non-zero")
    else:
        pass

    rt1_val: float = 0.5 * (r12 + r13 - r23)
    xt1_val: float = 0.5 * (x12 + x13 - x23)
    rt2_val: float = 0.5 * (r12 + r23 - r13)
    xt2_val: float = 0.5 * (x12 + x23 - x13)
    rt3_val: float = 0.5 * (r23 + r13 - r12)
    xt3_val: float = 0.5 * (x23 + x13 - x12)
    if (
        rt1_val * rt1_val + xt1_val * xt1_val == 0.0
        or rt2_val * rt2_val + xt2_val * xt2_val == 0.0
        or rt3_val * rt3_val + xt3_val * xt3_val == 0.0
    ):
        raise ValueError("ThreeWindingTransformer star branch impedances must be non-zero")
    else:
        pass

    templ_name: str = "ThreeWindingTransformer" if name is None else name
    templ: RmsModelTemplate = RmsModelTemplate(name=templ_name)
    templ.tpe = DeviceType.Transformer3WDevice

    # Three-terminal polar bus voltage inputs.
    vm1: Var = vf.add_var("Vm1")
    va1: Var = vf.add_var("Va1")
    vm2: Var = vf.add_var("Vm2")
    va2: Var = vf.add_var("Va2")
    vm3: Var = vf.add_var("Vm3")
    va3: Var = vf.add_var("Va3")

    # Terminal active and reactive power outputs into the transformer.
    p1: Var = vf.add_var("P1")
    q1: Var = vf.add_var("Q1")
    p2: Var = vf.add_var("P2")
    q2: Var = vf.add_var("Q2")
    p3: Var = vf.add_var("P3")
    q3: Var = vf.add_var("Q3")

    # Internal star-bus voltage and rectangular terminal/branch currents.
    v0_r: Var = vf.add_var("v0_r")
    v0_i: Var = vf.add_var("v0_i")
    i1_r: Var = vf.add_var("i1_r")
    i1_i: Var = vf.add_var("i1_i")
    i01_r: Var = vf.add_var("i01_r")
    i01_i: Var = vf.add_var("i01_i")
    i2_r: Var = vf.add_var("i2_r")
    i2_i: Var = vf.add_var("i2_i")
    i3_r: Var = vf.add_var("i3_r")
    i3_i: Var = vf.add_var("i3_i")

    # Symbolic parameters matching ThreeWindingTransformer.
    s_b_var: Var = vf.add_var("S_b")
    v_b_var: Var = vf.add_var("V_b")
    sn_var: Var = vf.add_var("Sn")
    vn_var: Var = vf.add_var("Vn")
    r12_var: Var = vf.add_var("r12")
    r13_var: Var = vf.add_var("r13")
    r23_var: Var = vf.add_var("r23")
    x12_var: Var = vf.add_var("x12")
    x13_var: Var = vf.add_var("x13")
    x23_var: Var = vf.add_var("x23")
    m_var: Var = vf.add_var("m")

    # Star-equivalent branch impedances converted to system base.
    base_ratio: Expr = ((vn_var * vn_var) / sn_var) / ((v_b_var * v_b_var) / s_b_var)
    r1_expr: Expr = (0.5 * (r12_var + r13_var - r23_var)) * base_ratio
    x1_expr: Expr = (0.5 * (x12_var + x13_var - x23_var)) * base_ratio
    r2_expr: Expr = (0.5 * (r12_var + r23_var - r13_var)) * base_ratio
    x2_expr: Expr = (0.5 * (x12_var + x23_var - x13_var)) * base_ratio
    r3_expr: Expr = (0.5 * (r23_var + r13_var - r12_var)) * base_ratio
    x3_expr: Expr = (0.5 * (x23_var + x13_var - x12_var)) * base_ratio

    # Polar to rectangular terminal voltages.
    v1_r: Expr = vm1 * cos(va1)
    v1_i: Expr = vm1 * sin(va1)
    v2_r: Expr = vm2 * cos(va2)
    v2_i: Expr = vm2 * sin(va2)
    v3_r: Expr = vm3 * cos(va3)
    v3_i: Expr = vm3 * sin(va3)

    # Closed-form star-bus voltage and branch currents for consistent initialization.
    z1_sq: Expr = r1_expr * r1_expr + x1_expr * x1_expr
    g1: Expr = r1_expr / z1_sq
    b1: Expr = -x1_expr / z1_sq

    z2_sq: Expr = r2_expr * r2_expr + x2_expr * x2_expr
    g2: Expr = r2_expr / z2_sq
    b2: Expr = -x2_expr / z2_sq

    z3_sq: Expr = r3_expr * r3_expr + x3_expr * x3_expr
    g3: Expr = r3_expr / z3_sq
    b3: Expr = -x3_expr / z3_sq

    # Solve (y1 + y2 + y3) * V0 = y1 * (V1 / m) + y2 * V2 + y3 * V3.
    g_sum: Expr = g1 + g2 + g3
    b_sum: Expr = b1 + b2 + b3
    y_sum_sq: Expr = g_sum * g_sum + b_sum * b_sum

    rhs_r: Expr = (
        (g1 * (v1_r / m_var) - b1 * (v1_i / m_var))
        + (g2 * v2_r - b2 * v2_i)
        + (g3 * v3_r - b3 * v3_i)
    )
    rhs_i: Expr = (
        (b1 * (v1_r / m_var) + g1 * (v1_i / m_var))
        + (b2 * v2_r + g2 * v2_i)
        + (b3 * v3_r + g3 * v3_i)
    )

    v0_r_init: Expr = (g_sum * rhs_r + b_sum * rhs_i) / y_sum_sq
    v0_i_init: Expr = (g_sum * rhs_i - b_sum * rhs_r) / y_sum_sq

    dv1_r_init: Expr = v1_r / (m_var * m_var) - v0_r_init / m_var
    dv1_i_init: Expr = v1_i / (m_var * m_var) - v0_i_init / m_var
    dv01_r_init: Expr = v0_r_init - v1_r / m_var
    dv01_i_init: Expr = v0_i_init - v1_i / m_var

    i1_r_init: Expr = g1 * dv1_r_init - b1 * dv1_i_init
    i1_i_init: Expr = b1 * dv1_r_init + g1 * dv1_i_init
    i01_r_init: Expr = g1 * dv01_r_init - b1 * dv01_i_init
    i01_i_init: Expr = b1 * dv01_r_init + g1 * dv01_i_init
    i2_r_init: Expr = g2 * (v2_r - v0_r_init) - b2 * (v2_i - v0_i_init)
    i2_i_init: Expr = b2 * (v2_r - v0_r_init) + g2 * (v2_i - v0_i_init)
    i3_r_init: Expr = g3 * (v3_r - v0_r_init) - b3 * (v3_i - v0_i_init)
    i3_i_init: Expr = b3 * (v3_r - v0_r_init) + g3 * (v3_i - v0_i_init)

    # Branch 2 and branch 3 have m = 1, so current entering star bus equals -i2 and -i3.
    block: Block = Block(
        algebraic_vars=[v0_r, v0_i, i1_r, i1_i, i01_r, i01_i, i2_r, i2_i, i3_r, i3_i, p1, q1, p2, q2, p3, q3],
        algebraic_eqs=[
            # Branch 1 (p = b1, n = star bus 0, tap = m)
            r1_expr * i1_r - x1_expr * i1_i - (v1_r / (m_var * m_var) - v0_r / m_var),
            r1_expr * i1_i + x1_expr * i1_r - (v1_i / (m_var * m_var) - v0_i / m_var),
            r1_expr * i01_r - x1_expr * i01_i - (v0_r - v1_r / m_var),
            x1_expr * i01_r + r1_expr * i01_i - (v0_i - v1_i / m_var),
            # Branch 2 (p = star bus 0, n = b2, tap = 1)
            r2_expr * i2_r - x2_expr * i2_i - (v2_r - v0_r),
            x2_expr * i2_r + r2_expr * i2_i - (v2_i - v0_i),
            # Branch 3 (p = star bus 0, n = b3, tap = 1)
            r3_expr * i3_r - x3_expr * i3_i - (v3_r - v0_r),
            x3_expr * i3_r + r3_expr * i3_i - (v3_i - v0_i),
            # KCL at star bus 0: i01 + (-i2) + (-i3) = 0
            i01_r - i2_r - i3_r,
            i01_i - i2_i - i3_i,
            # Terminal powers into the three-winding transformer
            p1 - (v1_r * i1_r + v1_i * i1_i),
            q1 - (v1_i * i1_r - v1_r * i1_i),
            p2 - (v2_r * i2_r + v2_i * i2_i),
            q2 - (v2_i * i2_r - v2_r * i2_i),
            p3 - (v3_r * i3_r + v3_i * i3_i),
            q3 - (v3_i * i3_r - v3_r * i3_i),
        ],
        in_vars=[vm1, va1, vm2, va2, vm3, va3],
        out_vars=[p1, q1, p2, q2, p3, q3],
        init_eqs={
            v0_r: v0_r_init,
            v0_i: v0_i_init,
            i1_r: i1_r_init,
            i1_i: i1_i_init,
            i01_r: i01_r_init,
            i01_i: i01_i_init,
            i2_r: i2_r_init,
            i2_i: i2_i_init,
            i3_r: i3_r_init,
            i3_i: i3_i_init,
            p1: v1_r * i1_r_init + v1_i * i1_i_init,
            q1: v1_i * i1_r_init - v1_r * i1_i_init,
            p2: v2_r * i2_r_init + v2_i * i2_i_init,
            q2: v2_i * i2_r_init - v2_r * i2_i_init,
            p3: v3_r * i3_r_init + v3_i * i3_i_init,
            q3: v3_i * i3_r_init - v3_r * i3_i_init,
        },
    )

    block.parameters = {
        s_b_var: vf.add_const(S_b),
        v_b_var: vf.add_const(V_b),
        sn_var: vf.add_const(Sn),
        vn_var: vf.add_const(Vn),
        r12_var: vf.add_const(r12),
        r13_var: vf.add_const(r13),
        r23_var: vf.add_const(r23),
        x12_var: vf.add_const(x12),
        x13_var: vf.add_const(x13),
        x23_var: vf.add_const(x23),
        m_var: vf.add_const(m),
    }

    block.name = templ_name
    templ.block = block
    return templ
