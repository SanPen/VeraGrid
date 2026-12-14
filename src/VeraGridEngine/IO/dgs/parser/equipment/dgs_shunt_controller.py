# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Native integrated shunt step controls attached to the physical RMS block."""

from VeraGridEngine.IO.dgs.devices.injections.elmshnt import ElmShnt

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
import math
from enum import Enum

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.Injections.controllable_shunt import ControllableShunt
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus

from VeraGridEngine.IO.dgs.parser.core.dgs_import_metadata import assign_import_template

from VeraGridEngine.IO.dgs.parser.equipment.dgs_shunt_admittance import get_elmshnt_step_admittance
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import DelayedStepControlLogic
from VeraGridEngine.enumerations import VarPowerFlowReferenceType, ParamPowerFlowReferenceType
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class DgsShuntRmsControlMode(Enum):
    """Native control modes with a verified RMS implementation."""
    Voltage = 'V'


def install_dgs_shunt_controllers(circuit: MultiCircuit, source: DgsCircuit, logger: Logger) -> None:
    """Bind native enabled step controllers after physical RMS shells are connected.

    :param circuit: Fully imported electrical circuit.
    :param source: Native source records retained for controller identity and settings.
    :param logger: Import diagnostics for unsupported or incomplete controls.
    :return: None.
    """
    element: ElmShnt
    for element in source.elmshnts:
        if element.iIntTapCtrl != 0 and element.outserv == 0:
            control_mode: DgsShuntRmsControlMode | None
            try:
                control_mode = DgsShuntRmsControlMode(element.imldc)
            except ValueError:
                control_mode = None
            host: Shunt | ControllableShunt | None = next((device for device in circuit.get_injection_devices_iter()
                if isinstance(device, (Shunt, ControllableShunt)) and device.idtag == str(element.ID)), None)
            if host is None:
                logger.add_error('Enabled ElmShnt RMS controller has no physical host', device=element.loc_name)
            elif control_mode is None:
                logger.add_error('ElmShnt RMS controller mode is not implemented', device=element.loc_name, value=element.imldc)
            elif element.ctech not in (0, 1, 2):
                logger.add_error('ElmShnt integrated RMS controller requires three-phase technology', device=element.loc_name)
            elif element.Tctrl <= 0.0 or not math.isfinite(element.Tctrl):
                logger.add_error('ElmShnt RMS controller requires positive finite Tctrl', device=element.loc_name)
            elif control_mode == DgsShuntRmsControlMode.Voltage:
                install_voltage_controller(circuit=circuit, element=element, host=host, logger=logger)
            else:
                pass
        else:
            pass


def install_voltage_controller(circuit: MultiCircuit, element: ElmShnt,
                               host: Shunt | ControllableShunt, logger: Logger) -> None:
    """Create the voltage-band timer and its shared physical shunt equations.

    :param circuit: Imported circuit and symbol factory.
    :param element: Native voltage-control settings.
    :param host: Physical shunt device that owns the resulting block.
    :param logger: Import diagnostics.
    :return: None.
    """
    measured_bus: Bus | None = host.bus
    if element.i_rem != 0:
        measured_bus = next((bus for bus in circuit.buses if bus.idtag == element.p_rem), None)
    else:
        pass
    if measured_bus is None:
        logger.add_error('ElmShnt remote controlled terminal is unresolved', device=element.loc_name, value=element.p_rem)
        return
    else:
        pass
    g_step: float
    b_step: float
    if isinstance(host, ControllableShunt) and len(host.b_steps) > 1:
        g_step = float(host.g_steps[1]) / circuit.Sbase
        b_step = float(host.b_steps[1]) / circuit.Sbase
    else:
        admittance: complex | None = get_elmshnt_step_admittance(element=element, frequency=circuit.fBase, logger=logger)
        if admittance is None:
            logger.add_error('ElmShnt one-step RMS controller needs explicit circuit data', device=element.loc_name)
            return
        else:
            g_step = admittance.real * host.bus.Vnom ** 2 / circuit.Sbase
            b_step = admittance.imag * host.bus.Vnom ** 2 / circuit.Sbase
    if b_step == 0.0 or element.ncapx < 1:
        logger.add_error('ElmShnt controller has no reactive step capability', device=element.loc_name)
        return
    else:
        pass
    # The native RMS flag owns this logic independently of load-flow Switchable.
    template: RmsModelTemplate = RmsModelTemplate(name=f'DGS shunt step controller {element.ID}')
    template.tpe = host.device_type
    voltage: Var = circuit.var_factory.add_var('Vm', VarPowerFlowReferenceType.Vm)
    angle: Var = circuit.var_factory.add_var('Va', VarPowerFlowReferenceType.Va)
    measured: Var = circuit.var_factory.add_var('Controlled voltage')
    active: Var = circuit.var_factory.add_var('P')
    reactive: Var = circuit.var_factory.add_var('Q')
    step: Var = circuit.var_factory.add_var('Connected steps')
    lower: Var = circuit.var_factory.add_var('usetp_mn')
    upper: Var = circuit.var_factory.add_var('usetp_mx')
    low: float = min(element.usetp_mn, element.usetp_mx)
    high: float = max(element.usetp_mn, element.usetp_mx)
    if element.uset_mode != 0:
        logger.add_error('ElmShnt bus-target voltage mode requires exported target-band semantics', device=element.loc_name)
        return
    else:
        pass
    # Positive B is capacitive: low voltage adds units; a reactor reverses that direction.
    orientation: Const = Const(1.0 if b_step > 0.0 else -1.0)
    request: Expr = orientation * (sym.heaviside(lower - measured) - sym.heaviside(measured - upper))
    p_expression: Expr = -step * Const(g_step) * voltage ** 2
    q_expression: Expr = step * Const(b_step) * voltage ** 2
    initial_step: int = min(element.ncapx, max(0, element.ncapa))
    template.block = Block(name=template.name, in_vars=list((voltage, angle, measured)),
        out_vars=list((active, reactive)), algebraic_vars=list((active, reactive)),
        algebraic_eqs=list((active - p_expression, reactive - q_expression)),
        init_eqs=dict(((active, p_expression), (reactive, q_expression))),
        event_dict=dict(((lower, Const(low)), (upper, Const(high)))),
        mode_dict=dict(((step, Const(float(initial_step))),)),
        api_obj_mapping=dict(((ParamPowerFlowReferenceType.controllable_shunt_step, step),)),
        external_mapping=dict(((VarPowerFlowReferenceType.Vm, voltage), (VarPowerFlowReferenceType.Va, angle),
                               (VarPowerFlowReferenceType.P, active), (VarPowerFlowReferenceType.Q, reactive))),
        procedural_logic=list((DelayedStepControlLogic(output_var_name=step.name, direction_expr=request,
            step_delay=element.Tctrl, maximum_step=element.ncapx,
            output_var_uid=step.uid, name='Native shunt voltage controller'),)))
    assign_import_template(host, template)
    circuit.add_rms_model(template)
    # Resolve the measured terminal only after template cloning so canonical bus UIDs survive.
    measured_instance: Var = next(variable for variable in host.rms_model.in_vars if variable.name == measured.name)
    host.rms_model.connect(vars_to_subs=list((measured_instance,)),
        incoming_vars=list((measured_bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm],)))
