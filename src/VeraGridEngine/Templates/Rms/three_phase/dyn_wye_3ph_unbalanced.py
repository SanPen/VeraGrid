# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Dyn_wye_3Ph_unbalanced, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/Dyn_wye_3Ph_unbalanced variable unbalanced three-phase wye load."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _validate_finite_positive_base(S_b: float, values: tuple[float, ...], model_name: str) -> None:
    """Validate that all scalar parameters are finite and system base power is positive.

    :param S_b: Three-phase system base apparent power in VA.
    :param values: All scalar model parameters to verify for finiteness.
    :param model_name: Model identifier for error messages.
    :return: None.
    :raises ValueError: If any parameter is nonfinite or ``S_b <= 0``.
    """
    if not all(math.isfinite(val) for val in values):
        raise ValueError(f"{model_name} parameters must be finite.")
    elif S_b <= 0.0:
        raise ValueError(f"{model_name} system base S_b must be positive.")
    else:
        pass


def build_dyn_wye_3ph_unbalanced_template(
    vf: VarFactory,
    name: str | None = None,
    P0_a: float = 1e6,
    Q0_a: float = 0.0,
    P0_b: float = 1e6,
    Q0_b: float = 0.0,
    P0_c: float = 1e6,
    Q0_c: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a variable unbalanced three-phase grounded-wye constant-power load template.

    Each phase has independent per-unit power inputs (``P_in_a``, ``P_in_b``,
    ``P_in_c``, ``Q_in_a``, ``Q_in_b``, ``Q_in_c`` corresponding to the source model
    ``P_in[1..3]``, ``Q_in[1..3]``). Positive power corresponds to load consumption,
    with currents flowing into pins A, B, and C.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param P0_a: Initial active power consumed on phase A in W.
    :param Q0_a: Initial reactive power consumed on phase A in var.
    :param P0_b: Initial active power consumed on phase B in W.
    :param Q0_b: Initial reactive power consumed on phase B in var.
    :param P0_c: Initial active power consumed on phase C in W.
    :param Q0_c: Initial reactive power consumed on phase C in var.
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``Dyn_wye_3Ph_unbalanced``.
    :raises ValueError: If any parameter is nonfinite or ``S_b <= 0``.
    """
    _validate_finite_positive_base(
        S_b,
        (P0_a, Q0_a, P0_b, Q0_b, P0_c, Q0_c, S_b),
        "Dyn_wye_3Ph_unbalanced",
    )
    instance_name: str = "Dyn_wye_3Ph_unbalanced" if name is None else name

    # External per-phase per-unit power inputs and phase A, B, C terminal voltage phasors.
    p_in_a: Var = vf.add_var(f"P_in_a_{instance_name}")
    p_in_b: Var = vf.add_var(f"P_in_b_{instance_name}")
    p_in_c: Var = vf.add_var(f"P_in_c_{instance_name}")
    q_in_a: Var = vf.add_var(f"Q_in_a_{instance_name}")
    q_in_b: Var = vf.add_var(f"Q_in_b_{instance_name}")
    q_in_c: Var = vf.add_var(f"Q_in_c_{instance_name}")
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    vr_b: Var = vf.add_var(f"Vr_B_{instance_name}")
    vi_b: Var = vf.add_var(f"Vi_B_{instance_name}")
    vr_c: Var = vf.add_var(f"Vr_C_{instance_name}")
    vi_c: Var = vf.add_var(f"Vi_C_{instance_name}")

    # Parameters: independent per-phase initial powers and three-phase system base.
    p0_a_var: Var = vf.add_var(f"P0_a_{instance_name}")
    q0_a_var: Var = vf.add_var(f"Q0_a_{instance_name}")
    p0_b_var: Var = vf.add_var(f"P0_b_{instance_name}")
    q0_b_var: Var = vf.add_var(f"Q0_b_{instance_name}")
    p0_c_var: Var = vf.add_var(f"P0_c_{instance_name}")
    q0_c_var: Var = vf.add_var(f"Q0_c_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic variables: per-phase powers (W/var) and phase current injections (pu).
    p_a: Var = vf.add_var(f"P_a_{instance_name}")
    q_a: Var = vf.add_var(f"Q_a_{instance_name}")
    p_b: Var = vf.add_var(f"P_b_{instance_name}")
    q_b: Var = vf.add_var(f"Q_b_{instance_name}")
    p_c: Var = vf.add_var(f"P_c_{instance_name}")
    q_c: Var = vf.add_var(f"Q_c_{instance_name}")
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)
    ir_b: Var = vf.add_var(f"Ir_B_{instance_name}")
    ii_b: Var = vf.add_var(f"Ii_B_{instance_name}")
    ir_c: Var = vf.add_var(f"Ir_C_{instance_name}")
    ii_c: Var = vf.add_var(f"Ii_C_{instance_name}")

    # Squared voltage magnitudes and per-phase per-unit powers for I = conj(S_pu / V).
    v_a2: Expr = vr_a ** Const(2.0) + vi_a ** Const(2.0)
    v_b2: Expr = vr_b ** Const(2.0) + vi_b ** Const(2.0)
    v_c2: Expr = vr_c ** Const(2.0) + vi_c ** Const(2.0)
    p_a_pu: Expr = p_a / s_p
    q_a_pu: Expr = q_a / s_p
    p_b_pu: Expr = p_b / s_p
    q_b_pu: Expr = q_b / s_p
    p_c_pu: Expr = p_c / s_p
    q_c_pu: Expr = q_c / s_p

    in_vars: list[Var] = list((
        p_in_a, p_in_b, p_in_c, q_in_a, q_in_b, q_in_c,
        vr_a, vi_a, vr_b, vi_b, vr_c, vi_c,
    ))
    out_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b, ir_c, ii_c))
    algebraic_vars: list[Var] = list((
        p_a, q_a, p_b, q_b, p_c, q_c,
        ir_a, ii_a, ir_b, ii_b, ir_c, ii_c,
    ))
    algebraic_eqs: list[Expr] = list((
        p_a - p_in_a * s_p,
        p_b - p_in_b * s_p,
        p_c - p_in_c * s_p,
        q_a - q_in_a * s_p,
        q_b - q_in_b * s_p,
        q_c - q_in_c * s_p,
        ir_a - (p_a_pu * vr_a + q_a_pu * vi_a) / v_a2,
        ii_a - (p_a_pu * vi_a - q_a_pu * vr_a) / v_a2,
        ir_b - (p_b_pu * vr_b + q_b_pu * vi_b) / v_b2,
        ii_b - (p_b_pu * vi_b - q_b_pu * vr_b) / v_b2,
        ir_c - (p_c_pu * vr_c + q_c_pu * vi_c) / v_c2,
        ii_c - (p_c_pu * vi_c - q_c_pu * vr_c) / v_c2,
    ))

    # Initialize at balanced 1.0 pu voltages (0, -120, +120 deg) and per-phase P0/S_p, Q0/S_p.
    p0_a_pu: Expr = p0_a_var / s_p
    q0_a_pu: Expr = q0_a_var / s_p
    p0_b_pu: Expr = p0_b_var / s_p
    q0_b_pu: Expr = q0_b_var / s_p
    p0_c_pu: Expr = p0_c_var / s_p
    q0_c_pu: Expr = q0_c_var / s_p
    init_eqs: dict[Var, Expr] = dict((
        (p_in_a, p0_a_pu),
        (p_in_b, p0_b_pu),
        (p_in_c, p0_c_pu),
        (q_in_a, q0_a_pu),
        (q_in_b, q0_b_pu),
        (q_in_c, q0_c_pu),
        (vr_a, Const(1.0)),
        (vi_a, Const(0.0)),
        (vr_b, Const(math.cos(-2.0 * math.pi / 3.0))),
        (vi_b, Const(math.sin(-2.0 * math.pi / 3.0))),
        (vr_c, Const(math.cos(2.0 * math.pi / 3.0))),
        (vi_c, Const(math.sin(2.0 * math.pi / 3.0))),
        (p_a, p0_a_var),
        (q_a, q0_a_var),
        (p_b, p0_b_var),
        (q_b, q0_b_var),
        (p_c, p0_c_var),
        (q_c, q0_c_var),
        (ir_a, (p0_a_pu * vr_a + q0_a_pu * vi_a) / v_a2),
        (ii_a, (p0_a_pu * vi_a - q0_a_pu * vr_a) / v_a2),
        (ir_b, (p0_b_pu * vr_b + q0_b_pu * vi_b) / v_b2),
        (ii_b, (p0_b_pu * vi_b - q0_b_pu * vr_b) / v_b2),
        (ir_c, (p0_c_pu * vr_c + q0_c_pu * vi_c) / v_c2),
        (ii_c, (p0_c_pu * vi_c - q0_c_pu * vr_c) / v_c2),
    ))

    event_dict: dict[Var, Expr] = dict((
        (p0_a_var, vf.add_const(P0_a)),
        (q0_a_var, vf.add_const(Q0_a)),
        (p0_b_var, vf.add_const(P0_b)),
        (q0_b_var, vf.add_const(Q0_b)),
        (p0_c_var, vf.add_const(P0_c)),
        (q0_c_var, vf.add_const(Q0_c)),
        (s_b_var, vf.add_const(S_b)),
    ))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vr, vr_a),
        (VarPowerFlowReferenceType.Vi, vi_a),
        (VarPowerFlowReferenceType.Ir, ir_a),
        (VarPowerFlowReferenceType.Ii, ii_a),
    ))

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LoadDevice
    template.comment = "Variable unbalanced three-phase grounded-wye constant-power load"
    template.block = Block(
        name=instance_name,
        in_vars=in_vars,
        out_vars=out_vars,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )
    return template
