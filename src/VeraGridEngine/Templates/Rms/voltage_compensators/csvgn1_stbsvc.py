# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Compose a CSVGN1 static compensator with a supplementary STBSVC."""
from enum import Enum

import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class StbsvcLocalSignal(Enum):
    """Reviewed local second-input signals for the supplementary controller."""
    NONE = 0
    VOLTAGE = 1
    REACTIVE_POWER = 2


def build_csvgn1_stbsvc_template(vf: VarFactory, name: str, svc: RmsModelTemplate,
                                 stabilizer: RmsModelTemplate | None,
                                 local_signal: StbsvcLocalSignal,
                                 remote_voltage: bool = False) -> RmsModelTemplate:
    """Connect a compensator and its stabilizer, exposing the first signal input.

    The first input must be connected by the host to the selected live network
    measurement. The voltage selection can optionally expose a remote bus input.

    :param vf: Shared factory that owns both supplied components.
    :param name: Composite name.
    :param svc: Parameterized native CSVGN1 template.
    :param stabilizer: Parameterized STBSVC, or None for an uncontrolled input.
    :param local_signal: Second-input selection.
    :param remote_voltage: Expose a remote voltage input for voltage selection.
    :return: Generator-compatible SVC assembly.
    :raises ValueError: Unrecognized component interface or selector.
    """
    if not isinstance(local_signal, StbsvcLocalSignal):
        raise ValueError('STBSVC local signal selection is invalid')
    else:
        pass
    svc_block: Block = svc.block
    pss_block: Block | None = None if stabilizer is None else stabilizer.block
    if (len(svc_block.in_vars) != 4 or len(svc_block.out_vars) != 3
            or (pss_block is not None and len(pss_block.in_vars) != 2)):
        raise ValueError('CSVGN1 or STBSVC component interface is invalid')
    else:
        pass
    c: ControlRealization = ControlRealization(vf, name)
    vm: Var = c.input('Vm', Const(1.0))
    va: Var = c.input('Va', Const(0.0))
    first_signal: Var | None = None if pss_block is None else c.input('STBSVCSignal1', Const(0.0))
    vr: Var = c.algebraic('Vr', vm * sym.cos(va), vm * sym.cos(va))
    vi: Var = c.algebraic('Vi', vm * sym.sin(va), vm * sym.sin(va))
    susceptance: Var = svc_block.out_vars[0]
    power: Var = c.algebraic('P', Const(0.0), Const(0.0))
    reactive: Var = c.algebraic('Q', susceptance * vm * vm, susceptance * vm * vm)
    second: Expr
    if local_signal == StbsvcLocalSignal.VOLTAGE and remote_voltage:
        second = c.input('STBSVCRemoteVoltage', Const(1.0))
    elif local_signal == StbsvcLocalSignal.VOLTAGE:
        second = vm
    elif local_signal == StbsvcLocalSignal.REACTIVE_POWER:
        second = reactive
    else:
        second = Const(0.0)
    local: Var = c.algebraic('STBSVCSignal2', second, second)
    for port in svc_block.in_vars:
        svc_block.init_eqs.pop(port, None)
    vf.add_connection(svc_block.in_vars[0], vr)
    vf.add_connection(svc_block.in_vars[1], vi)
    vf.add_connection(svc_block.in_vars[2], vm)
    c.block.children.append(svc_block)
    if pss_block is not None and first_signal is not None:
        for port in pss_block.in_vars:
            pss_block.init_eqs.pop(port, None)
        vf.add_connection(svc_block.in_vars[3], pss_block.out_vars[0])
        vf.add_connection(pss_block.in_vars[0], first_signal)
        vf.add_connection(pss_block.in_vars[1], local)
        c.block.children.append(pss_block)
    else:
        no_supplement: Var = c.algebraic('SupplementarySignal', Const(0.0), Const(0.0))
        vf.add_connection(svc_block.in_vars[3], no_supplement)
    c.block.external_mapping = {VarPowerFlowReferenceType.Vm: vm, VarPowerFlowReferenceType.Va: va,
                                VarPowerFlowReferenceType.P: power, VarPowerFlowReferenceType.Q: reactive}
    description: str = ('CSVGN1 with STBSVC supplementary control' if pss_block is not None
                        else 'CSVGN1 with zero supplementary input')
    result: RmsModelTemplate = c.finish((power, reactive), description)
    result.tpe = DeviceType.GeneratorDevice
    return result
