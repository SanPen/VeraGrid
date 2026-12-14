# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Attach native integrated transformer tap timers to RMS equations."""

from VeraGridEngine.IO.dgs.devices.branches.elmtr2 import ElmTr2
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import math
from enum import Enum

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

from VeraGridEngine.IO.dgs.parser.core.dgs_import_metadata import assign_import_template

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, heaviside, max as symbolic_max
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_block
from VeraGridEngine.Utils.procedural_logic import DelayedStepControlLogic
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, VarPowerFlowReferenceType


class DgsTransformerRmsControlMode(Enum):
    """Integrated control modes represented by the imported tap equations."""

    Voltage = 'V'
    ReactivePower = 'Q'


def install_dgs_transformer_controllers(circuit: MultiCircuit, source: DgsCircuit, logger: Logger) -> None:
    """Install enabled native controllers after physical branch preparation.

    :param circuit: Imported electrical circuit with connected RMS shells.
    :param source: Native equipment and type records.
    :param logger: Diagnostics for unsupported or incomplete source controls.
    :return: None.
    """
    element: ElmTr2
    for element in source.elmtr2s:
        if element.iIntTapCtrl != 0 and element.outserv == 0:
            control_mode: DgsTransformerRmsControlMode | None
            try:
                control_mode = DgsTransformerRmsControlMode(element.imldc)
            except ValueError:
                control_mode = None
            host: Transformer2W | None = next((device for device in circuit.transformers2w
                                               if device.idtag == str(element.ID)), None)
            transformer_type: TypTr2 | None = next((record for record in source.typtr2s
                                                    if record.ID == element.typ_id), None)
            if host is None or transformer_type is None:
                logger.add_error('Integrated transformer RMS controller has no exact host/type', device=element.loc_name)
            elif control_mode is None:
                logger.add_error('Integrated transformer RMS control mode is unsupported',
                                 device=element.loc_name, value=element.imldc)
            elif not math.isfinite(element.Tctrl) or element.Tctrl <= 0.0:
                logger.add_error('Integrated transformer RMS controller requires positive Tctrl', device=element.loc_name)
            elif transformer_type.itapch == 0 or (control_mode == DgsTransformerRmsControlMode.Voltage
                                                  and element.uset_mode != 0):
                logger.add_error('Integrated transformer RMS controller requires supported bounds and a tap table',
                                 device=element.loc_name)
            else:
                install_transformer_tap_controller(circuit, element, transformer_type, host, logger, control_mode)
        else:
            pass


def install_transformer_tap_controller(circuit: MultiCircuit, element: ElmTr2,
                                         transformer_type: TypTr2, host: Transformer2W,
                                         logger: Logger,
                                         control_mode: DgsTransformerRmsControlMode = DgsTransformerRmsControlMode.Voltage) -> None:
    """Drive the existing physical tap magnitude with a bounded delayed counter.

    :param circuit: Imported circuit owning canonical bus variables.
    :param element: Native controller settings and initial tap position.
    :param transformer_type: Native side, range and neutral position.
    :param host: Physical transformer receiving its own controller template.
    :param logger: Diagnostics for unresolved measurement or tap interfaces.
    :param control_mode: Native controlled quantity.
    :return: None.
    """
    measured_bus: Bus | None = None
    if control_mode == DgsTransformerRmsControlMode.Voltage:
        if element.i_rem != 0:
            measured_bus = next((bus for bus in circuit.buses if bus.idtag == element.p_rem), None)
        else:
            measured_bus = host.bus_to if element.iMeasLoc == 0 else host.bus_from
    else:
        pass
    if host.rms_template is None or (control_mode == DgsTransformerRmsControlMode.Voltage and measured_bus is None):
        logger.add_error('Integrated transformer controlled measurement/model is unresolved', device=element.loc_name)
        return
    else:
        pass
    template: RmsModelTemplate = RmsModelTemplate(name=f'DGS transformer voltage controller {element.ID}')
    template.tpe = host.device_type
    # Give this customized template distinct identities so the archive can
    # persist it alongside the standard template and other tap controllers.
    block: Block = duplicate_block(
        block=host.rms_template.block, var_factory=circuit.var_factory, copy_diagram=True)
    template.block = block
    tap_owner: Block = next((child for child in block.get_all_blocks()
                             if ParamPowerFlowReferenceType.tap_module in child.api_obj_mapping), block)
    tap: Var | None = tap_owner.api_obj_mapping.get(ParamPowerFlowReferenceType.tap_module, None)
    positions: int = host.tap_changer.total_positions
    if tap is None or positions < 2:
        logger.add_error('Integrated transformer RMS model has no controllable tap magnitude', device=element.loc_name)
        return
    else:
        pass
    if control_mode == DgsTransformerRmsControlMode.Voltage:
        measured: Var = circuit.var_factory.add_var('Controlled voltage')
    else:
        # Branch Q is already an internal algebraic output of this template.
        # Connecting it back as an external input would create an alias cycle.
        measured = next(variable for variable in block.out_vars if variable.name == 'Qf')
    step: Var = circuit.var_factory.add_var('Tap position index')
    lower: Var = circuit.var_factory.add_var('usp_low' if control_mode == DgsTransformerRmsControlMode.Voltage
                                             else 'qsp_low')
    upper: Var = circuit.var_factory.add_var('usp_up' if control_mode == DgsTransformerRmsControlMode.Voltage
                                             else 'qsp_up')
    if control_mode == DgsTransformerRmsControlMode.Voltage:
        # Native voltage pickup increments the HV counter and decrements the LV counter.
        orientation: float = 1.0 if transformer_type.tap_side == 0 else -1.0
        orientation *= 1.0 if transformer_type.dutap >= 0.0 else -1.0
        lower_value: float = element.usp_low
        upper_value: float = element.usp_up
    else:
        # Native Q uses the HV-side branch flow. Its tap direction follows the
        # measured-side and winding-side relationship in the ElmTr2 reference.
        same_side: bool = transformer_type.tap_side == 0
        positive_increment: bool = math.cos(math.radians(transformer_type.phitr)) * transformer_type.dutap > 0.0
        orientation = -1.0 if same_side == positive_increment else 1.0
        lower_value = element.qsp_low / circuit.Sbase
        upper_value = element.qsp_up / circuit.Sbase
    request: Expr = Const(orientation) * (heaviside(lower - measured) - heaviside(measured - upper))
    # Reuse the exact imported table, including LV inversion and signed taps.
    tap_expression: Expr = Const(host.tap_changer.get_tap_module_at(0))
    position: int
    for position in range(1, positions):
        increment: float = (host.tap_changer.get_tap_module_at(position)
                            - host.tap_changer.get_tap_module_at(position - 1))
        tap_expression += Const(increment) * heaviside(step - Const(position - 0.5))
    tap_owner.parameters.pop(tap, None)
    tap_owner.api_obj_mapping.pop(ParamPowerFlowReferenceType.tap_module, None)
    if transformer_type.tap_side == 1:
        # The native series impedance is referred to the tapped LV winding.
        # Moving that winding changes Z by the squared winding ratio; the
        # from-side tap representation therefore scales admittance by m².
        conductance: Var | None = tap_owner.api_obj_mapping.get(ParamPowerFlowReferenceType.g, None)
        susceptance: Var | None = tap_owner.api_obj_mapping.get(ParamPowerFlowReferenceType.b, None)
        if conductance is not None and susceptance is not None:
            substitutions: dict[Var, Expr] = dict(((conductance, conductance * tap ** 2),
                                                  (susceptance, susceptance * tap ** 2)))
            tap_owner.algebraic_eqs = list(equation.subs(substitutions) for equation in tap_owner.algebraic_eqs)
        else:
            pass
    else:
        pass
    tap_owner.algebraic_vars.append(tap)
    tap_owner.algebraic_eqs.append(tap - tap_expression)
    tap_owner.init_eqs[tap] = tap_expression
    if control_mode == DgsTransformerRmsControlMode.Voltage:
        block.in_vars.append(measured)
    else:
        pass
    block.event_dict[lower] = Const(min(lower_value, upper_value))
    block.event_dict[upper] = Const(max(lower_value, upper_value))
    block.mode_dict[step] = Const(float(host.tap_changer.tap_position))
    block.procedural_logic.append(DelayedStepControlLogic(
        output_var_name=step.name, direction_expr=request, step_delay=element.Tctrl,
        maximum_step=positions - 1, output_var_uid=step.uid, name='Native transformer tap controller',
        pickup_margin_expr=symbolic_max(lower - measured, measured - upper)
        if control_mode == DgsTransformerRmsControlMode.ReactivePower else None))
    assign_import_template(host, template)
    circuit.add_rms_model(template)
    # Template assignment creates private variables; reconnect only its inputs
    # to the canonical buses after cloning, as branch preparation already did.
    target: Var | None
    incoming: Var | None
    bus: Bus
    reference: VarPowerFlowReferenceType
    bus_reference: VarPowerFlowReferenceType
    for reference, bus, bus_reference in (
            (VarPowerFlowReferenceType.Vmf, host.bus_from, VarPowerFlowReferenceType.Vm),
            (VarPowerFlowReferenceType.Vaf, host.bus_from, VarPowerFlowReferenceType.Va),
            (VarPowerFlowReferenceType.Vmt, host.bus_to, VarPowerFlowReferenceType.Vm),
            (VarPowerFlowReferenceType.Vat, host.bus_to, VarPowerFlowReferenceType.Va)):
        target = host.rms_model.external_mapping.get(reference, None)
        incoming = bus.rms_model.external_mapping.get(bus_reference, None)
        if target is not None and incoming is not None:
            host.rms_model.connect(vars_to_subs=list((target,)), incoming_vars=list((incoming,)))
        else:
            logger.add_error('Integrated transformer RMS terminal voltage is unresolved', device=element.loc_name)
    if control_mode == DgsTransformerRmsControlMode.Voltage and measured_bus is not None:
        measured_instance: Var = next(variable for variable in host.rms_model.in_vars if variable.name == measured.name)
        incoming_measurement: Var = measured_bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
        host.rms_model.connect(vars_to_subs=list((measured_instance,)), incoming_vars=list((incoming_measurement,)))
    else:
        pass
