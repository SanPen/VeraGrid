# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""ElmGenstat static current-source generator."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_elm_genstat_template(
        vf: VarFactory, name: str | None = None, M_b: float = 100., S_b: float = 100.,
        P_0: float = 50., Q_0: float = 0., v_0: float = 1., angle_0: float = 0.,
        pll_connected: bool = False,
) -> RmsModelTemplate:
    """Build a polar-network current injector with optional external orientation.

    Source dq currents are on the machine base; power outputs and pin currents
    use the system base. Initial current commands are seeded from power flow.
    When the external orientation is disabled, zero terminal voltage leaves
    the source's voltage-angle normalization undefined.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param M_b: Machine base apparent power in MVA.
    :param S_b: System base apparent power in MVA.
    :param P_0: Initial generated active power in MW.
    :param Q_0: Initial generated reactive power in MVAr.
    :param v_0: Initial terminal voltage magnitude.
    :param angle_0: Initial voltage angle in radians.
    :param pll_connected: Use externally supplied orientation signals.
    :return: Generator template with network and current-command ports.
    :raises ValueError: Invalid base, operating point or selector.
    """
    if not all(math.isfinite(value) for value in (M_b, S_b, P_0, Q_0, v_0, angle_0)):
        raise ValueError('ElmGenstat values must be finite')
    elif M_b <= 0. or S_b <= 0. or v_0 <= 0.:
        raise ValueError('ElmGenstat requires positive base powers and initial voltage')
    elif not isinstance(pll_connected, bool):
        raise ValueError('ElmGenstat orientation selector must be Boolean')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'ElmGenstat' if name is None else name)
    machine_base: Var = vf.add_var('M_b_' + control.name)
    system_base: Var = vf.add_var('S_b_' + control.name)
    control.block.parameters[machine_base] = Const(M_b)
    control.block.parameters[system_base] = Const(S_b)
    vm: Var = vf.add_var('Vm_' + control.name, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + control.name, reference=VarPowerFlowReferenceType.Va)
    p_sys: Var = vf.add_var('P_sys_' + control.name, reference=VarPowerFlowReferenceType.P)
    q_sys: Var = vf.add_var('Q_sys_' + control.name, reference=VarPowerFlowReferenceType.Q)
    control.block.in_vars.extend((vm, va))
    control.block.init_eqs[vm] = Const(v_0)
    control.block.init_eqs[va] = Const(angle_0)
    control.block.init_eqs[p_sys] = Const(P_0) / system_base
    control.block.init_eqs[q_sys] = Const(Q_0) / system_base
    id_ref: Var = control.input('id_ref', p_sys * system_base / (machine_base * vm))
    iq_ref: Var = control.input('iq_ref', -q_sys * system_base / (machine_base * vm))
    vr: Expr = vm * sym.cos(va)
    vi: Expr = vm * sym.sin(va)
    if pll_connected:
        sin_ref: Expr = control.input('sinref', sym.sin(va))
        cos_ref: Expr = control.input('cosref', sym.cos(va))
    else:
        sin_ref = vi / vm
        cos_ref = vr / vm
    ratio: Expr = machine_base / system_base
    ir: Expr = -ratio * (id_ref * cos_ref - iq_ref * sin_ref)
    ii: Expr = -ratio * (id_ref * sin_ref + iq_ref * cos_ref)
    p_expr: Expr = -(vr * ir + vi * ii)
    q_expr: Expr = -(vi * ir - vr * ii)
    control.block.algebraic_vars.extend((p_sys, q_sys))
    control.block.algebraic_eqs.extend((p_sys - p_expr, q_sys - q_expr))
    current: Var = control.algebraic('CurrentMagnitudePu', sym.sqrt(ir * ir + ii * ii) / ratio,
                                     sym.sqrt(ir * ir + ii * ii) / ratio)
    pin_real: Var = control.algebraic('PinCurrentRealPu', ir, ir)
    pin_imag: Var = control.algebraic('PinCurrentImagPu', ii, ii)
    control.block.external_mapping = dict(((VarPowerFlowReferenceType.Vm, vm),
                                           (VarPowerFlowReferenceType.Va, va),
                                           (VarPowerFlowReferenceType.P, p_sys),
                                           (VarPowerFlowReferenceType.Q, q_sys)))
    control.block.api_obj_mapping = dict(((ParamPowerFlowReferenceType.generator_snom_mva, machine_base),
                                          (ParamPowerFlowReferenceType.Sbase, system_base)))
    template: RmsModelTemplate = control.finish((p_sys, q_sys, current, vm, pin_real, pin_imag),
                                                'OpenIPSL ElmGenstat current-source generator')
    template.tpe = DeviceType.GeneratorDevice
    return template
