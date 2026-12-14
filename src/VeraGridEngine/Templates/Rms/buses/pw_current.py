# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PwCurrent, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PwCurrent ideal series current sensor RMS template."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_current_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build the PwCurrent ideal series current sensor template.

    The sensor connects two rectangular-phasor terminals ``p`` (from) and
    ``n`` (to) with zero voltage drop (``Vrf = Vrt``, ``Vif = Vit``) and
    conserves current (``Irf + Irt = 0``, ``Iif + Iit = 0``), while exposing
    the real, imaginary, and magnitude components of the measured current.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Two-terminal series current sensor RMS template.
    """
    instance_name: str = 'PwCurrent' if name is None else name

    # Declare rectangular-phasor terminal voltages as open host inputs.
    vrf: Var = vf.add_var('Vrf_' + instance_name, VarPowerFlowReferenceType.Vrf)
    vif: Var = vf.add_var('Vif_' + instance_name, VarPowerFlowReferenceType.Vif)
    vrt: Var = vf.add_var('Vrt_' + instance_name, VarPowerFlowReferenceType.Vrt)
    vit: Var = vf.add_var('Vit_' + instance_name, VarPowerFlowReferenceType.Vit)
    inputs: list[Var] = list((vrf, vif, vrt, vit))

    # Declare terminal current injections (p.ir, p.ii, n.ir, n.ii).
    irf: Var = vf.add_var('Irf_' + instance_name)
    iif: Var = vf.add_var('Iif_' + instance_name)
    irt: Var = vf.add_var('Irt_' + instance_name)
    iit: Var = vf.add_var('Iit_' + instance_name)

    # Declare the three sensor measurement outputs (ir, ii, i).
    ir_out: Var = vf.add_var('ir_' + instance_name)
    ii_out: Var = vf.add_var('ii_' + instance_name)
    i_mag_out: Var = vf.add_var('i_' + instance_name)

    # Assemble algebraic equations enforcing zero voltage drop, KCL, and output definitions.
    current_magnitude_expr: Expr = sym.sqrt(irf * irf + iif * iif)
    algebraic_vars: list[Var] = list((irf, iif, irt, iit, ir_out, ii_out, i_mag_out))
    algebraic_eqs: list[Expr] = list((
        vrf - vrt,
        vif - vit,
        irf + irt,
        iif + iit,
        ir_out - irf,
        ii_out - iif,
        i_mag_out - current_magnitude_expr,
    ))

    # Provide equilibrium initialization seeds for standalone and connected evaluation.
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vrf] = Const(1.0)
    init_eqs[vif] = Const(0.0)
    init_eqs[vrt] = Const(1.0)
    init_eqs[vit] = Const(0.0)
    init_eqs[irf] = Const(0.0)
    init_eqs[iif] = Const(0.0)
    init_eqs[irt] = -irf
    init_eqs[iit] = -iif
    init_eqs[ir_out] = irf
    init_eqs[ii_out] = iif
    init_eqs[i_mag_out] = current_magnitude_expr

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vrf] = vrf
    external_mapping[VarPowerFlowReferenceType.Vif] = vif
    external_mapping[VarPowerFlowReferenceType.Vrt] = vrt
    external_mapping[VarPowerFlowReferenceType.Vit] = vit
    external_mapping[VarPowerFlowReferenceType.Irf] = irf
    external_mapping[VarPowerFlowReferenceType.Iif] = iif
    external_mapping[VarPowerFlowReferenceType.Irt] = irt
    external_mapping[VarPowerFlowReferenceType.Iit] = iit

    block: Block = Block(
        name=instance_name,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=inputs,
        out_vars=list((ir_out, ii_out, i_mag_out)),
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LineDevice
    template.block = block
    template.comment = 'OpenIPSL PwCurrent ideal series current sensor'
    return template
