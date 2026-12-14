# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.Simulink.Shunt, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Simulink shunt inductor or capacitor RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_simulink_shunt_template(
    vf: VarFactory,
    name: str | None = None,
    Qnom: float = 0.0,
    Sbase: float = 100.0e6,
) -> RmsModelTemplate:
    """Build the Simulink reactive shunt RMS template.

    Reproduces ``Electrical.Banks.Simulink.Shunt`` where ``Qnom`` is
    the reactive power produced at 1 pu voltage (positive for capacitive,
    negative for inductive) and ``X = Sbase / (-Qnom)``. To remain well-defined
    at ``Qnom = 0``, the susceptance ``b = Qnom / Sbase`` is used directly so
    zero reactive rating yields zero current without dividing by zero.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Simulink_Shunt``.
    :param Qnom: Nominal reactive power produced at 1 pu voltage in var.
    :param Sbase: System apparent-power base in VA (must be positive).
    :return: Configured reactive-shunt RMS model template.
    :raises ValueError: Nonfinite parameters or nonpositive ``Sbase``.
    """
    if not math.isfinite(Qnom) or not math.isfinite(Sbase):
        raise ValueError("Simulink Shunt Qnom and Sbase must be finite")
    elif Sbase <= 0.0:
        raise ValueError("Simulink Shunt Sbase must be positive")
    else:
        pass

    instance_name: str = "Simulink_Shunt" if name is None else name
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    ir: Var = vf.add_var(name=f"Ir_{instance_name}")
    ii: Var = vf.add_var(name=f"Ii_{instance_name}")
    v_mag: Var = vf.add_var(name=f"v_{instance_name}")
    q_consumed: Var = vf.add_var(name=f"Q_{instance_name}")

    qnom_var: Var = vf.add_var(name=f"Qnom_{instance_name}")
    sbase_var: Var = vf.add_var(name=f"Sbase_{instance_name}")

    event_dict: dict[Var, Expr | Const] = dict()
    event_dict[qnom_var] = vf.add_const(value=float(Qnom), name=f"Qnom_{instance_name}")
    event_dict[sbase_var] = vf.add_const(value=float(Sbase), name=f"Sbase_{instance_name}")

    # Susceptance b = Qnom / Sbase = -1 / X; positive Qnom injects capacitive current.
    susceptance: Expr = qnom_var / sbase_var
    ir_expr: Expr = susceptance * vi
    ii_expr: Expr = -susceptance * vr
    v_expr: Expr = sym.sqrt(vr ** 2 + vi ** 2)
    q_consumed_expr: Expr = -susceptance * (vr ** 2 + vi ** 2)

    init_eqs: dict[Var, Expr | Const] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[ir] = ir_expr
    init_eqs[ii] = ii_expr
    init_eqs[v_mag] = v_expr
    init_eqs[q_consumed] = q_consumed_expr

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi
    external_mapping[VarPowerFlowReferenceType.Ir] = ir
    external_mapping[VarPowerFlowReferenceType.Ii] = ii

    block: Block = Block(
        name=instance_name,
        in_vars=list((vr, vi)),
        out_vars=list((ir, ii)),
        algebraic_vars=list((ir, ii, v_mag, q_consumed)),
        algebraic_eqs=list((ir - ir_expr, ii - ii_expr, v_mag - v_expr, q_consumed - q_consumed_expr)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.ShuntDevice
    template.block = block
    template.comment = "OpenIPSL Simulink shunt inductor/capacitor RMS realization"
    return template
