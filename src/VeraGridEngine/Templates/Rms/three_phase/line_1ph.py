# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Line_1Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Single-phase PI-equivalent power line RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_line_1ph_template(
        vf: VarFactory,
        name: str | None = None,
        g_ser: float = 0.0,
        b_ser: float = -10.0,
        b_sht: float = 0.0,
) -> RmsModelTemplate:
    """Build a single-phase PI-equivalent line using rectangular phasors.

    Reproduces ``ThreePhase.Branches.Lines.Line_1Ph`` (extending
    ``baseLine``). The base-class parameters ``S`` and ``f`` are not used in
    the per-unit admittance equations, and the Modelica ``zero`` placeholder
    (``Modelica.Constants.eps``) in ``Y_sht`` is represented as exact zero
    shunt conductance.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param g_ser: Series conductance ``Gser`` in p.u.
    :param b_ser: Series susceptance ``Bser`` in p.u.
    :param b_sht: Shunt half susceptance ``Bsht`` in p.u.
    :return: Single-phase PI-equivalent line RMS template.
    :raises ValueError: Nonfinite admittance parameter.
    """
    # Validate all admittance parameters before constructing symbolic variables.
    if not (math.isfinite(g_ser) and math.isfinite(b_ser) and math.isfinite(b_sht)):
        raise ValueError("Line_1Ph admittance parameters must be finite")
    else:
        pass

    inst_name: str = "Line_1Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=inst_name)
    template.tpe = DeviceType.LineDevice

    # Terminal rectangular voltages (Ain, Aout) mapped to single-phase bus refs.
    vrf: Var = vf.add_var(f"Vrf_{inst_name}", reference=VarPowerFlowReferenceType.Vrf)
    vif: Var = vf.add_var(f"Vif_{inst_name}", reference=VarPowerFlowReferenceType.Vif)
    vrt: Var = vf.add_var(f"Vrt_{inst_name}", reference=VarPowerFlowReferenceType.Vrt)
    vit: Var = vf.add_var(f"Vit_{inst_name}", reference=VarPowerFlowReferenceType.Vit)

    # Terminal rectangular currents flowing into the line at Ain and Aout.
    irf: Var = vf.add_var(f"Irf_{inst_name}", reference=VarPowerFlowReferenceType.Irf)
    iif: Var = vf.add_var(f"Iif_{inst_name}", reference=VarPowerFlowReferenceType.Iif)
    irt: Var = vf.add_var(f"Irt_{inst_name}", reference=VarPowerFlowReferenceType.Irt)
    iit: Var = vf.add_var(f"Iit_{inst_name}", reference=VarPowerFlowReferenceType.Iit)

    # Series and shunt admittance parameters in per-unit.
    p_g_ser: Var = vf.add_var(f"Gser_{inst_name}")
    p_b_ser: Var = vf.add_var(f"Bser_{inst_name}")
    p_b_sht: Var = vf.add_var(f"Bsht_{inst_name}")

    # Assemble PI-model self (A = Y_ser + Y_sht) and mutual (B = -Y_ser) blocks.
    b_self: Expr = p_b_ser + p_b_sht
    irf_expr: Expr = p_g_ser * vrf - b_self * vif - p_g_ser * vrt + p_b_ser * vit
    iif_expr: Expr = b_self * vrf + p_g_ser * vif - p_b_ser * vrt - p_g_ser * vit
    irt_expr: Expr = -p_g_ser * vrf + p_b_ser * vif + p_g_ser * vrt - b_self * vit
    iit_expr: Expr = -p_b_ser * vrf - p_g_ser * vif + b_self * vrt + p_g_ser * vit

    in_vars: list[Var] = list((vrf, vif, vrt, vit))
    out_vars: list[Var] = list((irf, iif, irt, iit))

    parameters: dict[Var, Const] = dict()
    parameters[p_g_ser] = vf.add_const(g_ser)
    parameters[p_b_ser] = vf.add_const(b_ser)
    parameters[p_b_sht] = vf.add_const(b_sht)

    # Seed standalone terminal voltages at 1 + j0 p.u. and currents from I = Y*V.
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vrf] = Const(1.0)
    init_eqs[vif] = Const(0.0)
    init_eqs[vrt] = Const(1.0)
    init_eqs[vit] = Const(0.0)
    init_eqs[irf] = irf_expr
    init_eqs[iif] = iif_expr
    init_eqs[irt] = irt_expr
    init_eqs[iit] = iit_expr

    ext_map: dict[VarPowerFlowReferenceType, Var] = dict()
    ext_map[VarPowerFlowReferenceType.Vrf] = vrf
    ext_map[VarPowerFlowReferenceType.Vif] = vif
    ext_map[VarPowerFlowReferenceType.Vrt] = vrt
    ext_map[VarPowerFlowReferenceType.Vit] = vit
    ext_map[VarPowerFlowReferenceType.Irf] = irf
    ext_map[VarPowerFlowReferenceType.Iif] = iif
    ext_map[VarPowerFlowReferenceType.Irt] = irt
    ext_map[VarPowerFlowReferenceType.Iit] = iit

    alg_eqs: list[Expr] = list((
        irf - irf_expr,
        iif - iif_expr,
        irt - irt_expr,
        iit - iit_expr,
    ))

    block: Block = Block(
        name=inst_name,
        in_vars=in_vars,
        out_vars=out_vars,
        algebraic_vars=list(out_vars),
        algebraic_eqs=alg_eqs,
        parameters=parameters,
        init_eqs=init_eqs,
        external_mapping=ext_map,
    )
    template.block = block
    template.comment = "OpenIPSL Line_1Ph single-phase PI-equivalent RMS model"
    return template
