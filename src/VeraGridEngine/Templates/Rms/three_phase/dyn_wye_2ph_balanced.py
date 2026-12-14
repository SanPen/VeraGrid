# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Dyn_wye_2Ph_balanced, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/Dyn_wye_2Ph_balanced variable balanced two-phase wye load."""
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


def build_dyn_wye_2ph_balanced_template(
    vf: VarFactory,
    name: str | None = None,
    P0: float = 1e6,
    Q0: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a variable balanced two-phase grounded-wye constant-power load template.

    Both phases share the scalar ``P_in`` and ``Q_in`` inputs and split the
    total power equally (``P_a = P_b = P_in * S_p / 2``). Positive power
    corresponds to load consumption, with currents flowing into pins A and B.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param P0: Total initial active power across both phases in W.
    :param Q0: Total initial reactive power across both phases in var.
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``Dyn_wye_2Ph_balanced``.
    :raises ValueError: If any parameter is nonfinite or ``S_b <= 0``.
    """
    _validate_finite_positive_base(S_b, (P0, Q0, S_b), "Dyn_wye_2Ph_balanced")
    instance_name: str = "Dyn_wye_2Ph_balanced" if name is None else name

    # External time-varying per-unit power inputs and phase A, B terminal voltage phasors.
    p_in: Var = vf.add_var(f"P_in_{instance_name}")
    q_in: Var = vf.add_var(f"Q_in_{instance_name}")
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    vr_b: Var = vf.add_var(f"Vr_B_{instance_name}")
    vi_b: Var = vf.add_var(f"Vi_B_{instance_name}")

    # Parameters: total initial power and three-phase system base.
    p0_var: Var = vf.add_var(f"P0_{instance_name}")
    q0_var: Var = vf.add_var(f"Q0_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic variables: per-phase powers (W/var) and phase current injections (pu).
    p_a: Var = vf.add_var(f"P_a_{instance_name}")
    q_a: Var = vf.add_var(f"Q_a_{instance_name}")
    p_b: Var = vf.add_var(f"P_b_{instance_name}")
    q_b: Var = vf.add_var(f"Q_b_{instance_name}")
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)
    ir_b: Var = vf.add_var(f"Ir_B_{instance_name}")
    ii_b: Var = vf.add_var(f"Ii_B_{instance_name}")

    v_a2: Expr = vr_a ** Const(2.0) + vi_a ** Const(2.0)
    v_b2: Expr = vr_b ** Const(2.0) + vi_b ** Const(2.0)
    p_a_pu: Expr = p_a / s_p
    q_a_pu: Expr = q_a / s_p
    p_b_pu: Expr = p_b / s_p
    q_b_pu: Expr = q_b / s_p

    in_vars: list[Var] = list((p_in, q_in, vr_a, vi_a, vr_b, vi_b))
    out_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b))
    algebraic_vars: list[Var] = list((p_a, q_a, p_b, q_b, ir_a, ii_a, ir_b, ii_b))
    algebraic_eqs: list[Expr] = list((
        p_a - p_in * s_p / Const(2.0),
        p_b - p_in * s_p / Const(2.0),
        q_a - q_in * s_p / Const(2.0),
        q_b - q_in * s_p / Const(2.0),
        ir_a - (p_a_pu * vr_a + q_a_pu * vi_a) / v_a2,
        ii_a - (p_a_pu * vi_a - q_a_pu * vr_a) / v_a2,
        ir_b - (p_b_pu * vr_b + q_b_pu * vi_b) / v_b2,
        ii_b - (p_b_pu * vi_b - q_b_pu * vr_b) / v_b2,
    ))

    # Initialize at balanced 1.0 pu voltages (0 and -120 deg) and P0/S_p, Q0/S_p.
    p0_half_pu: Expr = (p0_var / Const(2.0)) / s_p
    q0_half_pu: Expr = (q0_var / Const(2.0)) / s_p
    init_eqs: dict[Var, Expr] = dict((
        (p_in, p0_var / s_p),
        (q_in, q0_var / s_p),
        (vr_a, Const(1.0)),
        (vi_a, Const(0.0)),
        (vr_b, Const(math.cos(-2.0 * math.pi / 3.0))),
        (vi_b, Const(math.sin(-2.0 * math.pi / 3.0))),
        (p_a, p0_var / Const(2.0)),
        (q_a, q0_var / Const(2.0)),
        (p_b, p0_var / Const(2.0)),
        (q_b, q0_var / Const(2.0)),
        (ir_a, (p0_half_pu * vr_a + q0_half_pu * vi_a) / v_a2),
        (ii_a, (p0_half_pu * vi_a - q0_half_pu * vr_a) / v_a2),
        (ir_b, (p0_half_pu * vr_b + q0_half_pu * vi_b) / v_b2),
        (ii_b, (p0_half_pu * vi_b - q0_half_pu * vr_b) / v_b2),
    ))

    event_dict: dict[Var, Expr] = dict((
        (p0_var, vf.add_const(P0)),
        (q0_var, vf.add_const(Q0)),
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
    template.comment = "Variable balanced two-phase grounded-wye constant-power load"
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
