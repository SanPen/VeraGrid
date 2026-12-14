# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL DeltaLoad_2Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/DeltaLoad_2Ph two-phase delta PQ/ZIP load."""
from __future__ import annotations

from enum import Enum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class DeltaLoadModelType(Enum):
    """Voltage-dependency mode matching ``ModelType``."""

    CONSTANT_POWER = 0
    ZIP = 1


def resolve_delta_load_model_type(model_type: DeltaLoadModelType | int) -> DeltaLoadModelType:
    """Convert an integer or enum model-type selector into ``DeltaLoadModelType``.

    :param model_type: ``DeltaLoadModelType`` enum or integer (0: constant power, 1: ZIP).
    :return: Validated ``DeltaLoadModelType`` enum member.
    :raises ValueError: If ``model_type`` is not a valid selector.
    """
    if isinstance(model_type, DeltaLoadModelType):
        return model_type
    elif isinstance(model_type, int) and not isinstance(model_type, bool):
        if model_type == 0:
            return DeltaLoadModelType.CONSTANT_POWER
        elif model_type == 1:
            return DeltaLoadModelType.ZIP
        else:
            raise ValueError(f"Invalid ModelType {model_type}; expected 0 (Constant Power) or 1 (ZIP).")
    else:
        raise ValueError(f"Invalid ModelType {model_type}; expected DeltaLoadModelType or int.")


def compute_delta_branch_current(
    vr_1: Var,
    vi_1: Var,
    vr_2: Var,
    vi_2: Var,
    p_var: Var,
    q_var: Var,
    a_var: Var,
    b_var: Var,
    c_var: Var,
    s_p: Expr,
    dyn_factor: Expr,
    resolved_type: DeltaLoadModelType,
) -> tuple[Expr, Expr]:
    """Compute rectangular branch current ``(I_r, I_i)`` from phase 1 to phase 2.

    Line-to-line voltage is normalized by ``sqrt(3)`` for the ZIP polynomial so
    that nominal balanced 1.0 pu phase voltages yield ``V_ll = 1.0`` pu.

    :param vr_1: Real voltage of first phase in pu.
    :param vi_1: Imaginary voltage of first phase in pu.
    :param vr_2: Real voltage of second phase in pu.
    :param vi_2: Imaginary voltage of second phase in pu.
    :param p_var: Nominal active power between the two phases in W.
    :param q_var: Nominal reactive power between the two phases in var.
    :param a_var: Constant-power ZIP percentage (%).
    :param b_var: Constant-current ZIP percentage (%).
    :param c_var: Constant-impedance ZIP percentage (%).
    :param s_p: Per-phase base power expression ``S_b / 3`` in VA.
    :param dyn_factor: Multiplicative dynamic scaling factor (1.0 for static loads).
    :param resolved_type: Selected voltage-dependency mode.
    :return: Tuple ``(i_r, i_i)`` of branch current expressions in pu.
    """
    dv_r: Expr = vr_1 - vr_2
    dv_i: Expr = vi_1 - vi_2
    dv_2: Expr = dv_r ** Const(2.0) + dv_i ** Const(2.0)

    # Normalized line-to-line voltage magnitude V_ll = |V_1 - V_2| / sqrt(3).
    v_ll_2: Expr = dv_2 / Const(3.0)
    v_ll: Expr = sym.sqrt(v_ll_2)

    coef: Expr
    if resolved_type == DeltaLoadModelType.CONSTANT_POWER:
        coef = Const(1.0)
    else:
        coef = (
            (a_var / Const(100.0))
            + (b_var / Const(100.0)) * v_ll
            + (c_var / Const(100.0)) * v_ll_2
        )

    p_pu: Expr = (p_var / s_p) * dyn_factor * coef
    q_pu: Expr = (q_var / s_p) * dyn_factor * coef
    i_r: Expr = (p_pu * dv_r + q_pu * dv_i) / dv_2
    i_i: Expr = (p_pu * dv_i - q_pu * dv_r) / dv_2
    return i_r, i_i


def build_delta_load_2ph_template(
    vf: VarFactory,
    name: str | None = None,
    ModelType: DeltaLoadModelType | int = DeltaLoadModelType.CONSTANT_POWER,
    VA: float = 1.0,
    AngA: float = 0.0,
    VB: float = 1.0,
    AngB: float = -2.0 * math.pi / 3.0,
    P_ab: float = 1e6,
    Q_ab: float = 0.0,
    A_ab: float = 0.0,
    B_ab: float = 0.0,
    C_ab: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a two-phase delta-connected constant-power or ZIP load template.

    Follows ``PwPin`` sign convention: positive ``P_ab``, ``Q_ab``
    corresponds to power consumed between phases A and B, with current flowing
    into pin A and out of pin B.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ModelType: 0 / ``CONSTANT_POWER`` or 1 / ``ZIP``.
    :param VA: Initial voltage magnitude for phase A in pu.
    :param AngA: Initial voltage angle for phase A in rad.
    :param VB: Initial voltage magnitude for phase B in pu.
    :param AngB: Initial voltage angle for phase B in rad.
    :param P_ab: Nominal active power between phases A and B in W.
    :param Q_ab: Nominal reactive power between phases A and B in var.
    :param A_ab: Constant-power share for line AB (%).
    :param B_ab: Constant-current share for line AB (%).
    :param C_ab: Constant-impedance share for line AB (%).
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``DeltaLoad_2Ph``.
    :raises ValueError: If any parameter is nonfinite, ``S_b <= 0``, or ``ModelType`` is invalid.
    """
    resolved_type: DeltaLoadModelType = resolve_delta_load_model_type(ModelType)
    scalar_values: tuple[float, ...] = (VA, AngA, VB, AngB, P_ab, Q_ab, A_ab, B_ab, C_ab, S_b)
    if not all(math.isfinite(val) for val in scalar_values):
        raise ValueError("DeltaLoad_2Ph parameters must be finite.")
    elif S_b <= 0.0:
        raise ValueError("DeltaLoad_2Ph system base S_b must be positive.")
    else:
        pass

    instance_name: str = "DeltaLoad_2Ph" if name is None else name

    # Terminal voltage phasors for phases A and B.
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    vr_b: Var = vf.add_var(f"Vr_B_{instance_name}")
    vi_b: Var = vf.add_var(f"Vi_B_{instance_name}")

    # Parameters: power-flow nominal powers, ZIP percentages, and system base.
    p_ab_var: Var = vf.add_var(f"P_ab_{instance_name}")
    q_ab_var: Var = vf.add_var(f"Q_ab_{instance_name}")
    a_ab_var: Var = vf.add_var(f"A_ab_{instance_name}")
    b_ab_var: Var = vf.add_var(f"B_ab_{instance_name}")
    c_ab_var: Var = vf.add_var(f"C_ab_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic output currents into pins A and B in pu.
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)
    ir_b: Var = vf.add_var(f"Ir_B_{instance_name}")
    ii_b: Var = vf.add_var(f"Ii_B_{instance_name}")

    i_ab_r, i_ab_i = compute_delta_branch_current(
        vr_a, vi_a, vr_b, vi_b,
        p_ab_var, q_ab_var, a_ab_var, b_ab_var, c_ab_var,
        s_p, Const(1.0), resolved_type,
    )

    in_vars: list[Var] = list((vr_a, vi_a, vr_b, vi_b))
    out_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b))
    algebraic_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b))
    algebraic_eqs: list[Expr] = list((
        ir_a - i_ab_r,
        ii_a - i_ab_i,
        ir_b - (-i_ab_r),
        ii_b - (-i_ab_i),
    ))

    # Initialize pin voltages from (VA, AngA), (VB, AngB) and currents to match.
    init_eqs: dict[Var, Expr] = dict((
        (vr_a, Const(VA * math.cos(AngA))),
        (vi_a, Const(VA * math.sin(AngA))),
        (vr_b, Const(VB * math.cos(AngB))),
        (vi_b, Const(VB * math.sin(AngB))),
        (ir_a, i_ab_r),
        (ii_a, i_ab_i),
        (ir_b, -i_ab_r),
        (ii_b, -i_ab_i),
    ))

    event_dict: dict[Var, Expr] = dict((
        (p_ab_var, vf.add_const(P_ab)),
        (q_ab_var, vf.add_const(Q_ab)),
        (a_ab_var, vf.add_const(A_ab)),
        (b_ab_var, vf.add_const(B_ab)),
        (c_ab_var, vf.add_const(C_ab)),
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
    template.comment = "Two-phase delta PQ/ZIP load"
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
