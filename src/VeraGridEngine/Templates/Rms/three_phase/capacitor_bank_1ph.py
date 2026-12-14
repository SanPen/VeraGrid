# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ThreePhase/Banks/CapacitorBank_1Ph,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Banks/CapacitorBank_1Ph single-phase capacitor bank RMS template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_capacitor_bank_1ph_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    VA: float = 1.0,
    AngA: float = 0.0,
    Q_a: float = 0.0,
) -> RmsModelTemplate:
    """Build the single-phase constant-susceptance capacitor bank RMS template.

    Reproduces ``Electrical.ThreePhase.Banks.CapacitorBank_1Ph`` using
    the VeraGrid bus-injection phasor convention (``I_inj = -I_pin``). At nominal
    1 pu voltage, the bank injects reactive power ``Qa = Q_a / (S_b / 3)`` into
    phase A with zero active power (``Pa = 0``), yielding ``Ir_a = Qa * Vi_a``
    and ``Ii_a = -Qa * Vr_a``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :param VA: Initial phase-A voltage magnitude in pu.
    :param AngA: Initial phase-A voltage angle in radians.
    :param Q_a: Nominal phase-A reactive power supplied by the bank in VAr.
    :return: Configured single-phase capacitor bank RMS model template.
    :raises ValueError: If any parameter is nonfinite, ``S_b <= 0``, or ``VA < 0``.
    """
    # Validate all numeric inputs up front so invalid bases or nonfinite values fail fast.
    values: tuple[float, ...] = (S_b, VA, AngA, Q_a)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("CapacitorBank_1Ph parameters must be finite")
    elif S_b <= 0.0:
        raise ValueError("CapacitorBank_1Ph system base S_b must be positive")
    elif VA < 0.0:
        raise ValueError("CapacitorBank_1Ph initial voltage magnitude VA must be nonnegative")
    else:
        pass

    block_name: str = "CapacitorBank_1Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=block_name)
    template.tpe = DeviceType.ShuntDevice

    # Terminal phasor voltage inputs for phase A (bus-injection network convention).
    vr_a: Var = vf.add_var(f"Vr_a_{block_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_a_{block_name}", reference=VarPowerFlowReferenceType.Vi)
    in_vars: list[Var] = list((vr_a, vi_a))

    # Runtime parameters matching ThreePhaseComponent and CapacitorBank_1Ph.
    s_b_var: Var = vf.add_var(f"S_b_{block_name}")
    q_a_var: Var = vf.add_var(f"Q_a_{block_name}")
    va_var: Var = vf.add_var(f"VA_{block_name}")
    ang_a_var: Var = vf.add_var(f"AngA_{block_name}")

    event_dict: dict[Var, Expr] = dict((
        (s_b_var, vf.add_const(S_b)),
        (q_a_var, vf.add_const(Q_a)),
        (va_var, vf.add_const(VA)),
        (ang_a_var, vf.add_const(AngA)),
    ))

    # Algebraic per-phase pu reactive power (Qa = Q_a / S_p) and injected phasor currents.
    qa_var: Var = vf.add_var(f"Qa_{block_name}")
    ir_a: Var = vf.add_var(f"Ir_a_{block_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_a_{block_name}", reference=VarPowerFlowReferenceType.Ii)

    # equations: Pa = vr*ir_pin + vi*ii_pin = 0, Qa = (-vi*ir_pin + vr*ii_pin)/(vr^2+vi^2).
    # With bus-injection current I_inj = -I_pin, this solves uniquely to Ir = Qa*Vi, Ii = -Qa*Vr.
    qa_expr: Expr = 3.0 * q_a_var / s_b_var
    algebraic_eqs: list[Expr] = list((
        qa_var - qa_expr,
        ir_a - qa_var * vi_a,
        ii_a - (-qa_var * vr_a),
    ))

    init_eqs: dict[Var, Expr] = dict((
        (vr_a, va_var * sym.cos(ang_a_var)),
        (vi_a, va_var * sym.sin(ang_a_var)),
        (qa_var, qa_expr),
        (ir_a, qa_var * vi_a),
        (ii_a, -qa_var * vr_a),
    ))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vr, vr_a),
        (VarPowerFlowReferenceType.Vi, vi_a),
        (VarPowerFlowReferenceType.Ir, ir_a),
        (VarPowerFlowReferenceType.Ii, ii_a),
    ))

    template.block = Block(
        name=block_name,
        in_vars=in_vars,
        out_vars=list((ir_a, ii_a)),
        algebraic_vars=list((qa_var, ir_a, ii_a)),
        algebraic_eqs=algebraic_eqs,
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )
    template.comment = "Single-phase constant-susceptance capacitor bank (OpenIPSL CapacitorBank_1Ph)"
    return template
