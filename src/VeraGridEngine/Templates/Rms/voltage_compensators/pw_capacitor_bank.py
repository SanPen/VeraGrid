# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.PwCapacitorBank, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PwCapacitorBank RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_capacitor_bank_template(
    vf: VarFactory,
    name: str | None = None,
    nsteps: int = 1,
    G: float = 0.0,
    B: float = 0.0,
) -> RmsModelTemplate:
    """Build the ``PwCapacitorBank`` RMS template.

    In ``Electrical.Banks.PwCapacitorBank``, the terminal equations
    ``vr = (ir*G + ii*B)/(G^2 + B^2)`` and ``vi = (-ir*B + ii*G)/(G^2 + B^2)``
    invert ``I = (G + jB) * V``. Writing the equivalent admittance form for
    bus-injected currents ``Ir = -G*Vr + B*Vi`` and ``Ii = -B*Vr - G*Vi``
    avoids division by zero when ``G = 0`` and ``B = 0``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``PwCapacitorBank``.
    :param nsteps: Number of capacitor bank steps (retained as parameter).
    :param G: Total bank conductance in per unit.
    :param B: Total bank susceptance in per unit.
    :return: Configured capacitor-bank RMS model template.
    :raises ValueError: Nonfinite admittance or negative step count.
    """
    if not math.isfinite(G) or not math.isfinite(B):
        raise ValueError("PwCapacitorBank G and B must be finite")
    elif nsteps < 0:
        raise ValueError("PwCapacitorBank nsteps must be nonnegative")
    else:
        pass

    instance_name: str = "PwCapacitorBank" if name is None else name
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    ir: Var = vf.add_var(name=f"Ir_{instance_name}")
    ii: Var = vf.add_var(name=f"Ii_{instance_name}")

    nsteps_var: Var = vf.add_var(name=f"nsteps_{instance_name}")
    g_var: Var = vf.add_var(name=f"G_{instance_name}")
    b_var: Var = vf.add_var(name=f"B_{instance_name}")

    event_dict: dict[Var, Expr | Const] = dict()
    event_dict[nsteps_var] = vf.add_const(value=float(nsteps), name=f"nsteps_{instance_name}")
    event_dict[g_var] = vf.add_const(value=float(G), name=f"G_{instance_name}")
    event_dict[b_var] = vf.add_const(value=float(B), name=f"B_{instance_name}")

    ir_expr: Expr = -g_var * vr + b_var * vi
    ii_expr: Expr = -b_var * vr - g_var * vi

    init_eqs: dict[Var, Expr | Const] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[ir] = ir_expr
    init_eqs[ii] = ii_expr

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi
    external_mapping[VarPowerFlowReferenceType.Ir] = ir
    external_mapping[VarPowerFlowReferenceType.Ii] = ii

    block: Block = Block(
        name=instance_name,
        in_vars=list((vr, vi)),
        out_vars=list((ir, ii)),
        algebraic_vars=list((ir, ii)),
        algebraic_eqs=list((ir - ir_expr, ii - ii_expr)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.ShuntDevice
    template.block = block
    template.comment = "OpenIPSL PwCapacitorBank RMS realization"
    return template
