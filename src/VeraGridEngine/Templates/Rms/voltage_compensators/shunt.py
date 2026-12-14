# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.PSSE.Shunt, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSS/E fixed shunt device RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_shunt_template(
    vf: VarFactory,
    name: str | None = None,
    G: float = 0.0,
    B: float = 0.0,
) -> RmsModelTemplate:
    """Build the PSS/E fixed-admittance shunt RMS template.

    Reproduces ``Electrical.Banks.PSSE.Shunt`` where the terminal
    current absorbed by the shunt is ``I = (G + jB) * V``. Because VeraGrid
    shunt devices inject current into the bus, the exported nodal currents are
    ``Ir = -G * Vr + B * Vi`` and ``Ii = -G * Vi - B * Vr``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``PSSE_Shunt``.
    :param G: Shunt conductance in per unit on system base.
    :param B: Shunt susceptance in per unit on system base.
    :return: Configured fixed-shunt RMS model template.
    :raises ValueError: Nonfinite conductance or susceptance.
    """
    if not math.isfinite(G) or not math.isfinite(B):
        raise ValueError("Shunt conductance G and susceptance B must be finite")
    else:
        pass

    instance_name: str = "PSSE_Shunt" if name is None else name
    # Bus voltage phasor components supplied by the VeraGrid nodal assembler.
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    # Injected shunt currents and terminal voltage magnitude.
    ir: Var = vf.add_var(name=f"Ir_{instance_name}")
    ii: Var = vf.add_var(name=f"Ii_{instance_name}")
    v_mag: Var = vf.add_var(name=f"v_{instance_name}")

    # Constant admittance parameters exposed as runtime event parameters.
    g_var: Var = vf.add_var(name=f"G_{instance_name}")
    b_var: Var = vf.add_var(name=f"B_{instance_name}")

    event_dict: dict[Var, Expr | Const] = dict()
    event_dict[g_var] = vf.add_const(value=float(G), name=f"G_{instance_name}")
    event_dict[b_var] = vf.add_const(value=float(B), name=f"B_{instance_name}")

    ir_expr: Expr = -g_var * vr + b_var * vi
    ii_expr: Expr = -g_var * vi - b_var * vr
    v_expr: Expr = sym.sqrt(vr ** 2 + vi ** 2)

    init_eqs: dict[Var, Expr | Const] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[ir] = ir_expr
    init_eqs[ii] = ii_expr
    init_eqs[v_mag] = v_expr

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi
    external_mapping[VarPowerFlowReferenceType.Ir] = ir
    external_mapping[VarPowerFlowReferenceType.Ii] = ii

    block: Block = Block(
        name=instance_name,
        in_vars=list((vr, vi)),
        out_vars=list((ir, ii)),
        algebraic_vars=list((ir, ii, v_mag)),
        algebraic_eqs=list((ir - ir_expr, ii - ii_expr, v_mag - v_expr)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.ShuntDevice
    template.block = block
    template.comment = "OpenIPSL PSS/E fixed-admittance shunt RMS realization"
    return template
