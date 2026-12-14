# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Dyn_wye_1Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/Dyn_wye_1Ph variable single-phase grounded-wye load."""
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


def build_dyn_wye_1ph_template(
    vf: VarFactory,
    name: str | None = None,
    P0: float = 1e6,
    Q0: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a variable single-phase grounded-wye constant-power load template.

    Follows ``PwPin`` sign convention: positive active/reactive power
    corresponds to power consumed by the load, and ``Ir_A + j*Ii_A`` flows into
    the load terminal.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param P0: Initial active power consumed on phase A in W.
    :param Q0: Initial reactive power consumed on phase A in var.
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``Dyn_wye_1Ph``.
    :raises ValueError: If any parameter is nonfinite or ``S_b <= 0``.
    """
    _validate_finite_positive_base(S_b, (P0, Q0, S_b), "Dyn_wye_1Ph")
    instance_name: str = "Dyn_wye_1Ph" if name is None else name

    # External time-varying per-unit power inputs and phase-A terminal voltage phasor.
    p_in: Var = vf.add_var(f"P_in_{instance_name}")
    q_in: Var = vf.add_var(f"Q_in_{instance_name}")
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    # Parameters: initial powers and three-phase system base (per-phase base is S_b / 3).
    p0_var: Var = vf.add_var(f"P0_{instance_name}")
    q0_var: Var = vf.add_var(f"Q0_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic variables: phase power in W/var and phase-A current injection into the load in pu.
    p_a: Var = vf.add_var(f"P_a_{instance_name}")
    q_a: Var = vf.add_var(f"Q_a_{instance_name}")
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)

    # Solve I = conj(S_pu / V) = (P_pu*Vr + Q_pu*Vi)/|V|^2 + j*(P_pu*Vi - Q_pu*Vr)/|V|^2.
    v_a2: Expr = vr_a ** Const(2.0) + vi_a ** Const(2.0)
    p_a_pu: Expr = p_a / s_p
    q_a_pu: Expr = q_a / s_p
    p0_pu: Expr = p0_var / s_p
    q0_pu: Expr = q0_var / s_p

    in_vars: list[Var] = list((p_in, q_in, vr_a, vi_a))
    out_vars: list[Var] = list((ir_a, ii_a))
    algebraic_vars: list[Var] = list((p_a, q_a, ir_a, ii_a))
    algebraic_eqs: list[Expr] = list((
        p_a - p_in * s_p,
        q_a - q_in * s_p,
        ir_a - (p_a_pu * vr_a + q_a_pu * vi_a) / v_a2,
        ii_a - (p_a_pu * vi_a - q_a_pu * vr_a) / v_a2,
    ))

    # Initialize inputs at P0/S_p, Q0/S_p and nominal 1.0 pu phase-A voltage.
    init_eqs: dict[Var, Expr] = dict((
        (p_in, p0_pu),
        (q_in, q0_pu),
        (vr_a, Const(1.0)),
        (vi_a, Const(0.0)),
        (p_a, p0_var),
        (q_a, q0_var),
        (ir_a, (p0_pu * vr_a + q0_pu * vi_a) / v_a2),
        (ii_a, (p0_pu * vi_a - q0_pu * vr_a) / v_a2),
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
    template.comment = "Variable single-phase grounded-wye constant-power load"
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
