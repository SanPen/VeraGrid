# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WyeLoad_1Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/WyeLoad_1Ph single-phase grounded-wye PQ/ZIP load."""
from __future__ import annotations

from enum import Enum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class WyeLoadModelType(Enum):
    """Voltage-dependency mode matching ``ModelType``."""

    CONSTANT_POWER = 0
    ZIP = 1


def resolve_wye_load_model_type(model_type: WyeLoadModelType | int) -> WyeLoadModelType:
    """Convert an integer or enum model-type selector into ``WyeLoadModelType``.

    :param model_type: ``WyeLoadModelType`` enum or integer (0: constant power, 1: ZIP).
    :return: Validated ``WyeLoadModelType`` enum member.
    :raises ValueError: If ``model_type`` is not a valid selector.
    """
    if isinstance(model_type, WyeLoadModelType):
        return model_type
    elif isinstance(model_type, int) and not isinstance(model_type, bool):
        if model_type == 0:
            return WyeLoadModelType.CONSTANT_POWER
        elif model_type == 1:
            return WyeLoadModelType.ZIP
        else:
            raise ValueError(f"Invalid ModelType {model_type}; expected 0 (Constant Power) or 1 (ZIP).")
    else:
        raise ValueError(f"Invalid ModelType {model_type}; expected WyeLoadModelType or int.")


def compute_wye_phase_current(
    vr: Var,
    vi: Var,
    p_var: Var,
    q_var: Var,
    a_var: Var,
    b_var: Var,
    c_var: Var,
    s_p: Expr,
    dyn_factor: Expr,
    resolved_type: WyeLoadModelType,
) -> tuple[Expr, Expr]:
    """Compute rectangular phase-to-ground current ``(I_r, I_i)`` into a wye load pin.

    :param vr: Phase terminal real voltage in pu.
    :param vi: Phase terminal imaginary voltage in pu.
    :param p_var: Nominal active power consumed by the phase in W.
    :param q_var: Nominal reactive power consumed by the phase in var.
    :param a_var: Constant-power ZIP percentage (%).
    :param b_var: Constant-current ZIP percentage (%).
    :param c_var: Constant-impedance ZIP percentage (%).
    :param s_p: Per-phase base power expression ``S_b / 3`` in VA.
    :param dyn_factor: Multiplicative dynamic scaling factor (1.0 for static loads).
    :param resolved_type: Selected voltage-dependency mode.
    :return: Tuple ``(i_r, i_i)`` of phase current injection expressions in pu.
    """
    v_2: Expr = vr ** Const(2.0) + vi ** Const(2.0)
    v_mag: Expr = sym.sqrt(v_2)

    coef: Expr
    if resolved_type == WyeLoadModelType.CONSTANT_POWER:
        coef = Const(1.0)
    else:
        coef = (
            (a_var / Const(100.0))
            + (b_var / Const(100.0)) * v_mag
            + (c_var / Const(100.0)) * v_2
        )

    p_pu: Expr = (p_var / s_p) * dyn_factor * coef
    q_pu: Expr = (q_var / s_p) * dyn_factor * coef
    i_r: Expr = (p_pu * vr + q_pu * vi) / v_2
    i_i: Expr = (p_pu * vi - q_pu * vr) / v_2
    return i_r, i_i


def build_wye_load_1ph_template(
    vf: VarFactory,
    name: str | None = None,
    ModelType: WyeLoadModelType | int = WyeLoadModelType.CONSTANT_POWER,
    VA: float = 1.0,
    AngA: float = 0.0,
    P_a: float = 1e6,
    Q_a: float = 0.0,
    A_pa: float = 0.0,
    B_pa: float = 0.0,
    C_pa: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a single-phase grounded-wye constant-power or ZIP load template.

    Follows ``PwPin`` sign convention: positive phase powers represent
    load consumption, and ``Ir_A + j*Ii_A`` flows into pin A.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ModelType: 0 / ``CONSTANT_POWER`` or 1 / ``ZIP``.
    :param VA: Initial voltage magnitude for phase A in pu.
    :param AngA: Initial voltage angle for phase A in rad.
    :param P_a: Nominal active power for phase A in W.
    :param Q_a: Nominal reactive power for phase A in var.
    :param A_pa: Constant-power share for phase A (%).
    :param B_pa: Constant-current share for phase A (%).
    :param C_pa: Constant-impedance share for phase A (%).
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``WyeLoad_1Ph``.
    :raises ValueError: If any parameter is nonfinite, ``S_b <= 0``, or ``ModelType`` is invalid.
    """
    resolved_type: WyeLoadModelType = resolve_wye_load_model_type(ModelType)
    scalar_values: tuple[float, ...] = (VA, AngA, P_a, Q_a, A_pa, B_pa, C_pa, S_b)
    if not all(math.isfinite(val) for val in scalar_values):
        raise ValueError("WyeLoad_1Ph parameters must be finite.")
    elif S_b <= 0.0:
        raise ValueError("WyeLoad_1Ph system base S_b must be positive.")
    else:
        pass

    instance_name: str = "WyeLoad_1Ph" if name is None else name

    # Phase-A terminal voltage phasor.
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    # Parameters for phase A and three-phase system base.
    p_a_var: Var = vf.add_var(f"P_a_{instance_name}")
    q_a_var: Var = vf.add_var(f"Q_a_{instance_name}")
    a_pa_var: Var = vf.add_var(f"A_pa_{instance_name}")
    b_pa_var: Var = vf.add_var(f"B_pa_{instance_name}")
    c_pa_var: Var = vf.add_var(f"C_pa_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic output current into pin A in pu.
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)

    ir_a_expr, ii_a_expr = compute_wye_phase_current(
        vr_a, vi_a, p_a_var, q_a_var, a_pa_var, b_pa_var, c_pa_var,
        s_p, Const(1.0), resolved_type,
    )

    in_vars: list[Var] = list((vr_a, vi_a))
    out_vars: list[Var] = list((ir_a, ii_a))
    algebraic_vars: list[Var] = list((ir_a, ii_a))
    algebraic_eqs: list[Expr] = list((ir_a - ir_a_expr, ii_a - ii_a_expr))

    init_eqs: dict[Var, Expr] = dict((
        (vr_a, Const(VA * math.cos(AngA))),
        (vi_a, Const(VA * math.sin(AngA))),
        (ir_a, ir_a_expr),
        (ii_a, ii_a_expr),
    ))

    event_dict: dict[Var, Expr] = dict((
        (p_a_var, vf.add_const(P_a)),
        (q_a_var, vf.add_const(Q_a)),
        (a_pa_var, vf.add_const(A_pa)),
        (b_pa_var, vf.add_const(B_pa)),
        (c_pa_var, vf.add_const(C_pa)),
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
    template.comment = "Single-phase grounded-wye constant-power or ZIP load"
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
