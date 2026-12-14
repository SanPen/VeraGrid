# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Electrical.Branches.PSSE.TwoWindingTransformer,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Electrical.Branches.PSSE.TwoWindingTransformer RMS template."""
from __future__ import annotations

import math
import sys

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, cos, sin
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_two_winding_transformer_pi_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    CZ: int = 1,
    R: float = 0.0,
    X: float = 0.0,
    G: float = 0.0,
    B: float = 0.0,
    CW: int = 1,
    t1: float = 1.0,
    VNOM1: float = 0.0,
    VB1: float = 300e3,
    t2: float = 1.0,
    VNOM2: float = 0.0,
    VB2: float = 300e3,
    ANG1: float = 0.0,
    S_n: float | None = None,
) -> RmsModelTemplate:
    """Build the PSS/E static two-winding transformer RMS template.

    Models ``Electrical.Branches.PSSE.TwoWindingTransformer`` in polar
    terminal coordinates (``Vmf``, ``Vaf``, ``Vmt``, ``Vat`` inputs and
    ``Pf``, ``Qf``, ``Pt``, ``Qt`` outputs using the branch into-device power
    sign convention).

    :param vf: Variable factory shared by the owning circuit.
    :param name: Optional instance name.
    :param S_b: System base power in VA.
    :param CZ: Impedance I/O code (1, 2, or 3).
    :param R: Specified series resistance in pu.
    :param X: Specified series reactance in pu.
    :param G: Magnetizing conductance in pu on the from-side terminal.
    :param B: Magnetizing susceptance in pu on the from-side terminal.
    :param CW: Winding I/O code (1, 2, or 3).
    :param t1: Tap/voltage ratio of winding 1.
    :param VNOM1: Nominal voltage of winding 1 in V (0 falls back to ``VB1``).
    :param VB1: Bus base voltage of winding 1 in V.
    :param t2: Tap/voltage ratio of winding 2.
    :param VNOM2: Nominal voltage of winding 2 in V (0 falls back to ``VB2``).
    :param VB2: Bus base voltage of winding 2 in V.
    :param ANG1: Winding (1-2) phase shift angle in radians.
    :param S_n: Nominal power of the winding in VA; defaults to ``S_b``.
    :return: Two-winding transformer RMS template.
    :raises ValueError: If codes are invalid, values are non-finite, or base
        quantities produce a division by zero.
    """
    resolved_s_n: float = S_b if S_n is None else S_n
    numeric_values: tuple[float, ...] = (
        S_b,
        R,
        X,
        G,
        B,
        t1,
        VNOM1,
        VB1,
        t2,
        VNOM2,
        VB2,
        ANG1,
        resolved_s_n,
    )
    if not all(math.isfinite(val) for val in numeric_values):
        raise ValueError("TwoWindingTransformer parameters must be finite")
    elif CZ not in (1, 2, 3):
        raise ValueError("CZ must be 1, 2, or 3")
    elif CW not in (1, 2, 3):
        raise ValueError("CW must be 1, 2, or 3")
    else:
        pass

    # Convert specified impedance to system MVA base per CZ logic.
    if CZ == 1:
        r_pu: float = R
        x_pu: float = X
    else:
        if resolved_s_n == 0.0:
            raise ValueError("S_n must be non-zero when CZ != 1")
        else:
            r_pu = R * S_b / resolved_s_n
            x_pu = X * S_b / resolved_s_n

    # Resolve nominal winding voltages, falling back to bus base when zero.
    eps: float = sys.float_info.epsilon
    vnom1_int: float = VB1 if abs(VNOM1) < eps else VNOM1
    vnom2_int: float = VB2 if abs(VNOM2) < eps else VNOM2

    # Compute effective off-nominal tap ratios T1 and T2 per CW logic.
    if CW == 1:
        t1_eff: float = t1
        t2_eff: float = t2
    elif CW == 3:
        if VB1 == 0.0 or VB2 == 0.0:
            raise ValueError("VB1 and VB2 must be non-zero when CW == 3")
        else:
            t1_eff = t1 * (vnom1_int / VB1)
            t2_eff = t2 * (vnom2_int / VB2)
    else:
        if VB1 == 0.0 or VB2 == 0.0:
            raise ValueError("VB1 and VB2 must be non-zero when CW == 2")
        else:
            t1_eff = t1 / VB1
            t2_eff = t2 / VB2

    if t1_eff == 0.0 or t2_eff == 0.0:
        raise ValueError("Effective winding ratios T1 and T2 must be non-zero")
    else:
        pass

    template_name: str = "OpenIPSL_TwoWindingTransformer" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=template_name)
    template.tpe = DeviceType.Transformer2WDevice
    template.comment = "Static two-winding transformer according to PSS/E (OpenIPSL)"

    # Terminal voltage inputs and power-flow outputs matching VeraGrid branch ports.
    vm_from: Var = vf.add_var("Vmf", reference=VarPowerFlowReferenceType.Vmf)
    va_from: Var = vf.add_var("Vaf", reference=VarPowerFlowReferenceType.Vaf)
    vm_to: Var = vf.add_var("Vmt", reference=VarPowerFlowReferenceType.Vmt)
    va_to: Var = vf.add_var("Vat", reference=VarPowerFlowReferenceType.Vat)

    p_from: Var = vf.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    q_from: Var = vf.add_var("Qf", reference=VarPowerFlowReferenceType.Qf)
    p_to: Var = vf.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    q_to: Var = vf.add_var("Qt", reference=VarPowerFlowReferenceType.Qt)

    # Expose physical parameters symbolically so runtime parameter updates work.
    g_mag_var: Var = vf.add_var("G")
    b_mag_var: Var = vf.add_var("B")
    ang1_var: Var = vf.add_var("ANG1")
    t1_var: Var = vf.add_var("T1")
    t2_var: Var = vf.add_var("T2")
    r_var: Var = vf.add_var("r")
    x_var: Var = vf.add_var("x")

    tap_ratio: Expr = t1_var / t2_var
    theta_diff: Expr = va_from - va_to - ang1_var

    algebraic_eqs: list[Expr] = list()
    if r_pu == 0.0 and x_pu == 0.0:
        # Zero-impedance limit: ej = ei / t and (ii - ei * Ym) * conj(t) = -ij.
        algebraic_eqs.append(p_from + p_to - (vm_from ** 2) * g_mag_var)
        algebraic_eqs.append(q_from + q_to + (vm_from ** 2) * b_mag_var)
        algebraic_eqs.append(vm_from * t2_var - vm_to * t1_var)
        algebraic_eqs.append(theta_diff)
    else:
        # Non-zero series impedance: xeq = (r + j*x) * T2^2, Ys = 1 / xeq = gs + j*bs.
        xeq_re: Expr = r_var * (t2_var ** 2)
        xeq_im: Expr = x_var * (t2_var ** 2)
        xeq_sq: Expr = (xeq_re ** 2) + (xeq_im ** 2)
        gs: Expr = xeq_re / xeq_sq
        bs: Expr = -xeq_im / xeq_sq

        cos_theta: Expr = cos(theta_diff)
        sin_theta: Expr = sin(theta_diff)
        vm_cross: Expr = vm_from * vm_to / tap_ratio

        p_from_expr: Expr = (
            (g_mag_var + gs / (tap_ratio ** 2)) * (vm_from ** 2)
            - vm_cross * (gs * cos_theta + bs * sin_theta)
        )
        q_from_expr: Expr = (
            -(b_mag_var + bs / (tap_ratio ** 2)) * (vm_from ** 2)
            - vm_cross * (gs * sin_theta - bs * cos_theta)
        )
        p_to_expr: Expr = (
            gs * (vm_to ** 2)
            - vm_cross * (gs * cos_theta - bs * sin_theta)
        )
        q_to_expr: Expr = (
            -bs * (vm_to ** 2)
            + vm_cross * (gs * sin_theta + bs * cos_theta)
        )

        algebraic_eqs.append(p_from - p_from_expr)
        algebraic_eqs.append(q_from - q_from_expr)
        algebraic_eqs.append(p_to - p_to_expr)
        algebraic_eqs.append(q_to - q_to_expr)

    block: Block = Block(
        algebraic_vars=[p_from, q_from, p_to, q_to],
        algebraic_eqs=algebraic_eqs,
        in_vars=[vm_from, va_from, vm_to, va_to],
        out_vars=[p_from, q_from, p_to, q_to],
    )
    block.name = template_name
    block.external_mapping = dict({
        VarPowerFlowReferenceType.Pf: p_from,
        VarPowerFlowReferenceType.Qf: q_from,
        VarPowerFlowReferenceType.Pt: p_to,
        VarPowerFlowReferenceType.Qt: q_to,
        VarPowerFlowReferenceType.Vmf: vm_from,
        VarPowerFlowReferenceType.Vaf: va_from,
        VarPowerFlowReferenceType.Vmt: vm_to,
        VarPowerFlowReferenceType.Vat: va_to,
    })
    block.parameters[g_mag_var] = vf.add_const(G)
    block.parameters[b_mag_var] = vf.add_const(B)
    block.parameters[ang1_var] = vf.add_const(ANG1)
    block.parameters[t1_var] = vf.add_const(t1_eff)
    block.parameters[t2_var] = vf.add_const(t2_eff)
    block.parameters[r_var] = vf.add_const(r_pu)
    block.parameters[x_var] = vf.add_const(x_pu)

    template.block = block
    return template
