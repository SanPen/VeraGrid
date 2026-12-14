# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Solar.PSAT.ConstantPQPV.PQ1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Solar.PSAT.ConstantPQPV.PQ1 constant PQ solar PV generator template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_psat_pq1_template(
        vf: VarFactory,
        name: str | None = None,
        S_b: float = 100.0,
        Sn: float = 100.0,
        v_0: float = 1.00018548610126,
        angle_0: float = -0.0000253046024029618,
        P_0: float = 0.4,
        Q_0: float = 0.3,
        Td: float = 15.0,
        Tq: float = 15.0,
) -> RmsModelTemplate:
    """Build the PSAT constant-PQ solar PV generator template.

    The model tracks constant active and reactive power references in the dq
    frame aligned with the terminal voltage phasor (vq = vr, vd = -vi). Power
    flow initialization binds Pref and Qref to the solved generator P and Q on
    the system MVA base.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System base apparent power in MVA.
    :param Sn: Nominal generator apparent power in MVA.
    :param v_0: Default power-flow voltage magnitude in p.u.
    :param angle_0: Default power-flow voltage angle in rad.
    :param P_0: Default active power in p.u. on Sn base.
    :param Q_0: Default reactive power in p.u. on Sn base.
    :param Td: d-axis inverter current lag time constant in seconds.
    :param Tq: q-axis inverter current lag time constant in seconds.
    :return: Network-connected constant-PQ solar PV generator template.
    :raises ValueError: Nonfinite parameters, nonpositive bases/voltage, or negative time constants.
    """
    # Validate all scalar parameters before constructing the symbolic graph.
    scalar_values: tuple[float, ...] = (S_b, Sn, v_0, angle_0, P_0, Q_0, Td, Tq)
    if not all(math.isfinite(value) for value in scalar_values):
        raise ValueError("PQ1 parameters must be finite")
    elif S_b <= 0.0 or Sn <= 0.0 or v_0 <= 0.0:
        raise ValueError("PQ1 base powers and initial voltage magnitude must be positive")
    elif Td < 0.0 or Tq < 0.0:
        raise ValueError("PQ1 inverter time constants must be nonnegative")
    else:
        pass

    label: str = "PQ1" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Terminal interface variables mapped to the RMS network solver.
    vm: Var = vf.add_var("Vm_" + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va_" + label, reference=VarPowerFlowReferenceType.Va)
    p: Var = vf.add_var("P_" + label, reference=VarPowerFlowReferenceType.P)
    q: Var = vf.add_var("Q_" + label, reference=VarPowerFlowReferenceType.Q)

    # Internal dq voltage, current, magnitude, angle, and setpoint variables.
    vd: Var = vf.add_var("vd_" + label)
    vq: Var = vf.add_var("vq_" + label)
    v: Var = vf.add_var("v_" + label)
    anglev: Var = vf.add_var("anglev_" + label)
    id_var: Var = vf.add_var("id_" + label)
    iq_var: Var = vf.add_var("iq_" + label)
    idref1: Var = vf.add_var("idref1_" + label)
    iqref1: Var = vf.add_var("iqref1_" + label)

    # Runtime event parameters: time constants and power-flow-initialized setpoints.
    td_var: Var = vf.add_var("Td_" + label)
    tq_var: Var = vf.add_var("Tq_" + label)
    pref: Var = vf.add_var("Pref_" + label)
    qref: Var = vf.add_var("Qref_" + label)

    # Network-to-dq voltage transformation (p.vr = vq, p.vi = -vd).
    vd_expr: Expr = -vm * sym.sin(va)
    vq_expr: Expr = vm * sym.cos(va)
    v_sq_expr: Expr = vq * vq + vd * vd
    v_expr: Expr = sym.sqrt(v_sq_expr)
    anglev_expr: Expr = sym.atan2(-vd, vq)

    # Current setpoints from constant active and reactive power references.
    idref1_expr: Expr = (vq * qref + pref * vd) / v_sq_expr
    iqref1_expr: Expr = (-vd * qref + pref * vq) / v_sq_expr

    # Injected active and reactive power in dq coordinates.
    p_expr: Expr = vd * id_var + vq * iq_var
    q_expr: Expr = vq * id_var - vd * iq_var

    algebraic_vars: list[Var] = list((p, q, vd, vq, v, anglev, idref1, iqref1))
    algebraic_eqs: list[Expr] = list((
        p - p_expr,
        q - q_expr,
        vd - vd_expr,
        vq - vq_expr,
        v - v_expr,
        anglev - anglev_expr,
        idref1 - idref1_expr,
        iqref1 - iqref1_expr,
    ))
    state_vars: list[Var] = list()
    state_eqs: list[Expr] = list()

    # Zero time constants reduce to exact algebraic current-tracking equations.
    if Td == 0.0:
        algebraic_vars.append(id_var)
        algebraic_eqs.append(id_var - idref1)
    else:
        state_vars.append(id_var)
        state_eqs.append((idref1 - id_var) / td_var)

    if Tq == 0.0:
        algebraic_vars.append(iq_var)
        algebraic_eqs.append(iq_var - iqref1)
    else:
        state_vars.append(iq_var)
        state_eqs.append((iqref1 - iq_var) / tq_var)

    # Initialize all internal variables from solved power-flow Vm, Va, P, Q.
    init_eqs: dict[Var, Expr] = dict((
        (vd, vd_expr),
        (vq, vq_expr),
        (v, v_expr),
        (anglev, anglev_expr),
        (idref1, idref1_expr),
        (iqref1, iqref1_expr),
        (id_var, idref1),
        (iq_var, iqref1),
    ))

    event_dict: dict[Var, Expr] = dict((
        (td_var, vf.add_const(Td)),
        (tq_var, vf.add_const(Tq)),
        (pref, p),
        (qref, q),
    ))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p),
        (VarPowerFlowReferenceType.Q, q),
    ))

    block: Block = Block(
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va)),
        out_vars=list((p, q)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
        name=label,
    )
    template.block = block
    template.comment = "OpenIPSL PSAT constant-PQ solar PV generator"
    return template
