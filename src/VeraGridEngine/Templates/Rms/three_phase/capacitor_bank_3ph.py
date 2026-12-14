# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ThreePhase/Banks/CapacitorBank_3Ph,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Banks/CapacitorBank_3Ph three-phase capacitor bank RMS template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType


def build_capacitor_bank_3ph_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    VA: float = 1.0,
    AngA: float = 0.0,
    VB: float = 1.0,
    AngB: float = -2.0 * math.pi / 3.0,
    VC: float = 1.0,
    AngC: float = 2.0 * math.pi / 3.0,
    Q_a: float = 0.0,
    Q_b: float = 0.0,
    Q_c: float = 0.0,
) -> RmsModelTemplate:
    """Build the three-phase constant-susceptance capacitor bank RMS template.

    Reproduces ``Electrical.ThreePhase.Banks.CapacitorBank_3Ph`` with
    explicit per-phase phasor voltages and bus-injection currents for phases A, B,
    and C. Each phase ``p`` has nominal reactive power ``Qp = Q_p / (S_b / 3)``
    with zero active power (``Pp = 0``), yielding ``Ir_p = Qp * Vi_p`` and
    ``Ii_p = -Qp * Vr_p``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :param VA: Initial phase-A voltage magnitude in pu.
    :param AngA: Initial phase-A voltage angle in radians.
    :param VB: Initial phase-B voltage magnitude in pu.
    :param AngB: Initial phase-B voltage angle in radians.
    :param VC: Initial phase-C voltage magnitude in pu.
    :param AngC: Initial phase-C voltage angle in radians.
    :param Q_a: Nominal phase-A reactive power supplied by the bank in VAr.
    :param Q_b: Nominal phase-B reactive power supplied by the bank in VAr.
    :param Q_c: Nominal phase-C reactive power supplied by the bank in VAr.
    :return: Configured three-phase capacitor bank RMS model template.
    :raises ValueError: If any parameter is nonfinite, ``S_b <= 0``, or any voltage magnitude is negative.
    """
    # Validate all numeric inputs up front so invalid bases or nonfinite values fail fast.
    values: tuple[float, ...] = (S_b, VA, AngA, VB, AngB, VC, AngC, Q_a, Q_b, Q_c)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("CapacitorBank_3Ph parameters must be finite")
    elif S_b <= 0.0:
        raise ValueError("CapacitorBank_3Ph system base S_b must be positive")
    elif min(VA, VB, VC) < 0.0:
        raise ValueError("CapacitorBank_3Ph initial voltage magnitudes must be nonnegative")
    else:
        pass

    block_name: str = "CapacitorBank_3Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=block_name)
    template.tpe = DeviceType.ShuntDevice

    # Shared three-phase system base apparent power parameter (S_p = S_b / 3).
    s_b_var: Var = vf.add_var(f"S_b_{block_name}")
    event_dict: dict[Var, Expr] = dict(((s_b_var, vf.add_const(S_b)),))

    in_vars: list[Var] = list()
    out_vars: list[Var] = list()
    algebraic_vars: list[Var] = list()
    algebraic_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()

    phase_specs: tuple[tuple[str, str, float, float, float], ...] = (
        ("a", "A", VA, AngA, Q_a),
        ("b", "B", VB, AngB, Q_b),
        ("c", "C", VC, AngC, Q_c),
    )

    # Assemble identical per-phase susceptance injection equations for phases A, B, and C.
    for phase_lower, phase_upper, v_mag, v_ang, q_nom in phase_specs:
        vr_p: Var = vf.add_var(f"Vr_{phase_lower}_{block_name}")
        vi_p: Var = vf.add_var(f"Vi_{phase_lower}_{block_name}")
        in_vars.append(vr_p)
        in_vars.append(vi_p)

        q_p_var: Var = vf.add_var(f"Q_{phase_lower}_{block_name}")
        v_p_var: Var = vf.add_var(f"V{phase_upper}_{block_name}")
        ang_p_var: Var = vf.add_var(f"Ang{phase_upper}_{block_name}")
        event_dict[q_p_var] = vf.add_const(q_nom)
        event_dict[v_p_var] = vf.add_const(v_mag)
        event_dict[ang_p_var] = vf.add_const(v_ang)

        qp_var: Var = vf.add_var(f"Q{phase_lower}_{block_name}")
        ir_p: Var = vf.add_var(f"Ir_{phase_lower}_{block_name}")
        ii_p: Var = vf.add_var(f"Ii_{phase_lower}_{block_name}")
        algebraic_vars.append(qp_var)
        algebraic_vars.append(ir_p)
        algebraic_vars.append(ii_p)
        out_vars.append(ir_p)
        out_vars.append(ii_p)

        qp_expr: Expr = 3.0 * q_p_var / s_b_var
        algebraic_eqs.append(qp_var - qp_expr)
        algebraic_eqs.append(ir_p - qp_var * vi_p)
        algebraic_eqs.append(ii_p - (-qp_var * vr_p))

        init_eqs[vr_p] = v_p_var * sym.cos(ang_p_var)
        init_eqs[vi_p] = v_p_var * sym.sin(ang_p_var)
        init_eqs[qp_var] = qp_expr
        init_eqs[ir_p] = qp_var * vi_p
        init_eqs[ii_p] = -qp_var * vr_p

    template.block = Block(
        name=block_name,
        in_vars=in_vars,
        out_vars=out_vars,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        init_eqs=init_eqs,
        event_dict=event_dict,
    )
    template.comment = "Three-phase constant-susceptance capacitor bank (OpenIPSL CapacitorBank_3Ph)"
    return template
