# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Phase-selective EMT templates for shunt R/L/C devices."""

import uuid
import numpy as np

from typing import Dict, List, Tuple

from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.template_types import TemplateDefinition, TemplateProp
from VeraGridEngine.Utils.Symbolic.block import Block, Expr, Var
from VeraGridEngine.Utils.Symbolic.symbolic import max, sqrt
from VeraGridEngine.enumerations import (BlockType, DeviceType, ParamPowerFlowReferenceType, RlcTopology,
                                         ShuntConnectionType, VarPowerFlowReferenceType)


def _get_power_conversion_voltage_squared(vf: VarFactory, pf_vm_var: Var) -> Expr:
    """Return the voltage square used to convert shunt power into R/L/C.

    An energized power-flow solution supplies the operating voltage required to
    preserve the solved shunt power. A deliberately dead island instead reports
    zero voltage, although the static power fields still describe the component
    at nominal voltage. In that case, use the nominal one-per-unit voltage so a
    finite physical component is created before the island is energized.

    :param vf: Variable factory owning the symbolic constants.
    :param pf_vm_var: Power-flow voltage magnitude in per unit.
    :return: Squared effective voltage magnitude for the power conversion.
    """
    voltage_threshold: Expr = vf.add_const(1.0e-9)
    nominal_voltage: Expr = vf.add_const(1.0)

    # The comparison is converted to a numerical selector because the symbolic
    # runtime must evaluate the same expression in interpreted and JIT modes.
    energized_selector: Expr = (pf_vm_var > voltage_threshold).to_expression()
    effective_voltage: Expr = (
        energized_selector * pf_vm_var
        + (nominal_voltage - energized_selector) * nominal_voltage
    )
    return effective_voltage * effective_voltage


def get_active_phases(phA: bool, phB: bool, phC: bool) -> List[str]:
    """Return the enabled phase labels in strict A-B-C order.

    :param phA: True when phase A is active.
    :param phB: True when phase B is active.
    :param phC: True when phase C is active.
    :return: Ordered list with the active phase labels.
    :raises ValueError: If no phase is enabled.
    """
    # The EMT assembler expects deterministic ordering because all variable,
    # equation, and mapping indices are consumed positionally downstream.
    active_phases: List[str] = list()

    if phA:
        active_phases.append("A")
    else:
        active_phases = active_phases

    if phB:
        active_phases.append("B")
    else:
        active_phases = active_phases

    if phC:
        active_phases.append("C")
    else:
        active_phases = active_phases

    # An empty phase set cannot be assembled into a coherent EMT block because
    # there would be no unknowns or equations to bind to a bus.
    if len(active_phases) == 0:
        raise ValueError("At least one phase must be enabled for an EMT shunt template")
    else:
        return active_phases


def get_phase_count_name(base_name: str, phase_count: int, requested_name: str | None) -> str:
    """Resolve a template name whose suffix matches the active phase count.

    :param base_name: Base prefix without the phase-count suffix.
    :param phase_count: Number of active phases.
    :param requested_name: Optional caller-provided name.
    :return: Name with a ``1ph``, ``2ph`` or ``3ph`` suffix.
    """
    # The template name is part of the broader EMT workflow because it feeds the
    # generated symbolic variable names and device-level metadata.
    suffix: str = f"_{phase_count}ph"

    if requested_name is None:
        resolved_name: str = base_name + suffix
    else:
        resolved_name = requested_name

        if resolved_name.endswith("_1ph"):
            resolved_name = resolved_name[:-4] + suffix
        else:
            if resolved_name.endswith("_2ph"):
                resolved_name = resolved_name[:-4] + suffix
            else:
                if resolved_name.endswith("_3ph"):
                    resolved_name = resolved_name[:-4] + suffix
                else:
                    resolved_name = resolved_name + suffix

    return resolved_name


def _get_voltage_reference(phase_label: str) -> VarPowerFlowReferenceType:
    """Return the EMT voltage reference enum for one phase.

    :param phase_label: Phase label ``A``, ``B`` or ``C``.
    :return: Matching external voltage reference enum.
    """
    if phase_label == "A":
        reference: VarPowerFlowReferenceType = VarPowerFlowReferenceType.v_A
    else:
        if phase_label == "B":
            reference = VarPowerFlowReferenceType.v_B
        else:
            if phase_label == "C":
                reference = VarPowerFlowReferenceType.v_C
            else:
                raise ValueError(f"Unsupported phase label '{phase_label}'")

    return reference


def _get_current_reference(phase_label: str) -> VarPowerFlowReferenceType:
    """Return the EMT injected-current reference enum for one phase.

    :param phase_label: Phase label ``A``, ``B`` or ``C``.
    :return: Matching external current reference enum.
    """
    if phase_label == "A":
        reference: VarPowerFlowReferenceType = VarPowerFlowReferenceType.i_A
    elif phase_label == "B":
        reference = VarPowerFlowReferenceType.i_B
    elif phase_label == "C":
        reference = VarPowerFlowReferenceType.i_C
    else:
        raise ValueError(f"Unsupported phase label '{phase_label}'")

    return reference


RESISTANCE_REFERENCES = {
    "A": VarPowerFlowReferenceType.R_A,
    "B": VarPowerFlowReferenceType.R_B,
    "C": VarPowerFlowReferenceType.R_C,
}

INDUCTANCE_REFERENCES = {
    "A": VarPowerFlowReferenceType.L_A,
    "B": VarPowerFlowReferenceType.L_B,
    "C": VarPowerFlowReferenceType.L_C,
}

CAPACITANCE_REFERENCES = {
    "A": VarPowerFlowReferenceType.C_A,
    "B": VarPowerFlowReferenceType.C_B,
    "C": VarPowerFlowReferenceType.C_C,
}


def _get_pl0_reference(phase_label: str) -> ParamPowerFlowReferenceType:
    """Return the active-power parameter reference for one phase.

    :param phase_label: Phase label ``A``, ``B`` or ``C``.
    :return: Matching API parameter enum.
    """
    if phase_label == "A":
        reference: ParamPowerFlowReferenceType = ParamPowerFlowReferenceType.Pl0_A
    else:
        if phase_label == "B":
            reference = ParamPowerFlowReferenceType.Pl0_B
        else:
            if phase_label == "C":
                reference = ParamPowerFlowReferenceType.Pl0_C
            else:
                raise ValueError(f"Unsupported phase label '{phase_label}'")

    return reference


def _get_ql0_reference(phase_label: str) -> ParamPowerFlowReferenceType:
    """Return the reactive-power parameter reference for one phase.

    :param phase_label: Phase label ``A``, ``B`` or ``C``.
    :return: Matching API parameter enum.
    """
    if phase_label == "A":
        reference: ParamPowerFlowReferenceType = ParamPowerFlowReferenceType.Ql0_A
    else:
        if phase_label == "B":
            reference = ParamPowerFlowReferenceType.Ql0_B
        else:
            if phase_label == "C":
                reference = ParamPowerFlowReferenceType.Ql0_C
            else:
                raise ValueError(f"Unsupported phase label '{phase_label}'")

    return reference


def build_external_mapping(
    voltage_vars: Dict[str, Var],
    current_vars: Dict[str, Var],
    neutral_voltage_var: Var | None = None,
    neutral_current_var: Var | None = None,
    voltage_derivative_vars: Dict[str, Var] | None = None,
    neutral_voltage_derivative_var: Var | None = None,
) -> Dict[VarPowerFlowReferenceType, Var | None]:
    """Build a full external mapping with inactive phases set to ``None``.

    :param voltage_vars: Active terminal voltages keyed by phase label.
    :param current_vars: Active injected currents keyed by phase label.
    :param neutral_voltage_var: Optional neutral terminal voltage.
    :param neutral_current_var: Optional neutral injected current.
    :param voltage_derivative_vars: Optional active voltage-derivative vars keyed by phase label.
    :param neutral_voltage_derivative_var: Optional neutral voltage-derivative var.
    :return: Full EMT external mapping for the shunt template.
    """
    derivative_vars = dict() if voltage_derivative_vars is None else voltage_derivative_vars

    # The EMT connection workflow uses a fixed enum contract, so inactive phases
    # must still appear explicitly with ``None`` entries.
    mapping: Dict[VarPowerFlowReferenceType, Var | None] = dict({
        VarPowerFlowReferenceType.v_N: neutral_voltage_var,
        VarPowerFlowReferenceType.v_A: voltage_vars.get("A", None),
        VarPowerFlowReferenceType.v_B: voltage_vars.get("B", None),
        VarPowerFlowReferenceType.v_C: voltage_vars.get("C", None),
        VarPowerFlowReferenceType.P: None,
        VarPowerFlowReferenceType.Q: None,
        VarPowerFlowReferenceType.P_N: None,
        VarPowerFlowReferenceType.Q_N: None,
        VarPowerFlowReferenceType.P_A: None,
        VarPowerFlowReferenceType.Q_A: None,
        VarPowerFlowReferenceType.P_B: None,
        VarPowerFlowReferenceType.Q_B: None,
        VarPowerFlowReferenceType.P_C: None,
        VarPowerFlowReferenceType.Q_C: None,
        VarPowerFlowReferenceType.i_N: neutral_current_var,
        VarPowerFlowReferenceType.i_A: current_vars.get("A", None),
        VarPowerFlowReferenceType.i_B: current_vars.get("B", None),
        VarPowerFlowReferenceType.i_C: current_vars.get("C", None),
        VarPowerFlowReferenceType.phi_v: None,
        VarPowerFlowReferenceType.phi: None,
        VarPowerFlowReferenceType.Vpk: None,
        VarPowerFlowReferenceType.Ipk: None,
        VarPowerFlowReferenceType.d_v_N: neutral_voltage_derivative_var,
        VarPowerFlowReferenceType.d_v_A: derivative_vars.get("A", None),
        VarPowerFlowReferenceType.d_v_B: derivative_vars.get("B", None),
        VarPowerFlowReferenceType.d_v_C: derivative_vars.get("C", None),
    })

    return mapping


def get_ground_emt_template(vf: VarFactory, name: str = "ground_emt") -> EmtModelTemplate:
    """Build one ideal EMT ground block for an internal neutral node.

    The block clamps its input node voltage to zero and exposes the corresponding
    grounding current as one output so a parent template can close the neutral KCL.

    :param vf: EMT variable factory.
    :param name: Symbolic model name.
    :return: Ideal ground EMT template.
    """
    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = name
    templ.block.name = name

    neutral_voltage_var: Var = vf.add_var(f"v_N")
    ground_current_var: Var = vf.add_var(f"i_N")

    templ.block.in_vars = [neutral_voltage_var]
    templ.block.algebraic_vars = [ground_current_var]
    templ.block.algebraic_eqs = [neutral_voltage_var]
    templ.block.init_eqs[ground_current_var] = vf.add_const(0.0)
    templ.block.out_vars = [ground_current_var]
    return templ


# ---
class GroundingLinkEmtTemplate(TemplateDefinition):
    __slots__ = ()

    def __init__(self, vf):
        super().__init__(
            vf,
            params=[
                TemplateProp(name="include_r", units="", descr="Include the resistor branch.", tpe=bool, value=False),
                TemplateProp(name="include_l", units="", descr="Include the inductor branch.", tpe=bool, value=False),
                TemplateProp(name="include_c", units="", descr="Include the capacitor branch.", tpe=bool, value=False),
                TemplateProp(name="solid_connection", units="", descr="Solid (direct) grounding connection.", tpe=bool, value=False),
                TemplateProp(name="nested", units="", descr="Whether the template is nested inside another template.", tpe=bool, value=False),
                TemplateProp(name="direct_r_value", units="Ohm", descr="Direct resistance value.", tpe=float, value=None),
                TemplateProp(name="direct_l_value", units="H", descr="Direct inductance value.", tpe=float, value=None),
                TemplateProp(name="direct_c_value", units="F", descr="Direct capacitance value.", tpe=float, value=None),
                TemplateProp(name="name", units="", descr="Name of the emt model.", tpe=str, value="grounding_link_emt"),
            ]
        )

    def eval(self) -> EmtModelTemplate:
        include_r: bool = self.get_value("include_r")
        include_l: bool = self.get_value("include_l")
        include_c: bool = self.get_value("include_c")
        solid_connection: bool = self.get_value("solid_connection")
        nested: bool = self.get_value("nested")
        direct_r_value: float | None = self.get_value("direct_r_value")
        direct_l_value: float | None = self.get_value("direct_l_value")
        direct_c_value: float | None = self.get_value("direct_c_value")
        name: str = self.get_value("name")

        return get_grounding_link_emt_template(
            self.vf, include_r, include_l, include_c, solid_connection, nested,
            direct_r_value, direct_l_value, direct_c_value, name,
        )


def get_grounding_link_emt_template(
    vf: VarFactory,
    include_r: bool,
    include_l: bool,
    include_c: bool,
    solid_connection: bool = False,
    nested: bool = False,
    direct_r_value: float | None = None,
    direct_l_value: float | None = None,
    direct_c_value: float | None = None,
    name: str = "grounding_link_emt",
) -> EmtModelTemplate:
    """Build one configurable one-terminal EMT grounding-link block.

    The block exposes one node-voltage input and one injected-current output,
    while grounding the opposite terminal internally through ``Ground EMT``.

    :param vf: EMT variable factory.
    :param include_r: Include the resistor branch.
    :param include_l: Include the inductor branch.
    :param include_c: Include the capacitor branch.
    :param solid_connection: Enforce a zero-voltage grounding connection.
    :param nested: Omit external network mappings for an internal child block.
    :param direct_r_value: Optional direct resistor value in ohms.
    :param direct_l_value: Optional direct inductance value in henries.
    :param direct_c_value: Optional direct capacitance value in farads.
    :param name: Symbolic model name.
    :return: Grounding-link EMT template.
    """
    if solid_connection:
        pass
    elif include_r or include_l or include_c:
        pass
    else:
        raise ValueError("Select at least one of R, L, or C for the EMT grounding link")

    if not solid_connection and include_r and direct_r_value is None:
        raise ValueError("The EMT grounding link requires one direct resistance value when the resistor branch is enabled")
    else:
        pass

    if not solid_connection and include_l and direct_l_value is None:
        raise ValueError("The EMT grounding link requires one direct inductance value when the inductor branch is enabled")
    else:
        pass

    if not solid_connection and include_c and direct_c_value is None:
        raise ValueError("The EMT grounding link requires one direct capacitance value when the capacitor branch is enabled")
    else:
        pass

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = name
    templ.block.name = name

    # Internal grounding ports must not declare a public bus-neutral terminal.
    voltage_reference: VarPowerFlowReferenceType | None = None if nested else VarPowerFlowReferenceType.v_N
    current_reference: VarPowerFlowReferenceType | None = None if nested else VarPowerFlowReferenceType.i_N
    node_voltage_var: Var = vf.add_var(name="v_N", reference=voltage_reference)
    current_var: Var = vf.add_var(name="i_N", reference=current_reference)
    ground_node_var: Var = vf.add_var(name=f"v_gnd")
    ground_template: EmtModelTemplate = get_ground_emt_template(vf=vf, name=name + "_ground")
    vf.add_connections(ground_template.block.in_vars, [ground_node_var])
    ground_current_var: Var = ground_template.block.out_vars[0]
    voltage_drop: Expr = node_voltage_var - ground_node_var
    current_expr: Expr = current_var

    templ.block.in_vars = [node_voltage_var]
    templ.block.out_vars = [current_var]
    templ.block.algebraic_vars = [current_var, ground_node_var]
    templ.block.algebraic_eqs = list()
    templ.block.state_vars = list()
    templ.block.state_eqs = list()
    templ.block.diff_vars = list()
    templ.block.init_eqs[current_var] = vf.add_const(0.0)
    templ.block.init_eqs[ground_node_var] = vf.add_const(0.0)
    templ.block.add(ground_template.block)

    if solid_connection:
        templ.block.algebraic_eqs.append(voltage_drop)
    else:
        pass

    if include_r:
        resistance_var: Var = vf.add_var(f"R")
        templ.block.event_dict[resistance_var] = vf.add_const(float(direct_r_value), name=resistance_var.name)
        current_expr = current_expr + voltage_drop / resistance_var
    else:
        pass

    if include_l:
        inductance_var: Var = vf.add_var(f"L")
        inductive_current_var: Var = vf.add_var(f"iL")
        inductive_diff_var: Var = vf.add_diff_var(name=f"d_iL", base_var=inductive_current_var)
        templ.block.event_dict[inductance_var] = vf.add_const(float(direct_l_value), name=inductance_var.name)
        templ.block.state_vars.append(inductive_current_var)
        templ.block.diff_vars.append(inductive_diff_var)
        templ.block.diff_init_eqs[inductive_diff_var] = vf.add_const(0.0)
        templ.block.state_eqs.append(-voltage_drop / inductance_var)
        current_expr = current_expr - inductive_current_var
    else:
        pass

    if include_c:
        capacitance_var: Var = vf.add_var(f"C")
        capacitor_current_var: Var = vf.add_var(f"iC")
        capacitor_voltage_var: Var = vf.add_var(f"vCap")
        capacitor_voltage_diff_var: Var = vf.add_diff_var(name=f"dvCap", base_var=capacitor_voltage_var)
        templ.block.event_dict[capacitance_var] = vf.add_const(float(direct_c_value), name=capacitance_var.name)
        templ.block.algebraic_vars.append(capacitor_current_var)
        templ.block.state_vars.append(capacitor_voltage_var)
        templ.block.diff_vars.append(capacitor_voltage_diff_var)
        templ.block.init_eqs[capacitor_voltage_var] = voltage_drop
        templ.block.diff_init_eqs[capacitor_voltage_diff_var] = capacitor_current_var / capacitance_var
        templ.block.state_eqs.append(capacitor_current_var / capacitance_var)
        templ.block.algebraic_eqs.append(capacitor_voltage_var - voltage_drop)
        current_expr = current_expr + capacitor_current_var
    else:
        pass

    if solid_connection:
        pass
    else:
        templ.block.algebraic_eqs.append(current_expr)
    templ.block.algebraic_eqs.append(ground_current_var + current_var)
    if nested:
        templ.block.external_mapping = dict()
    else:
        templ.block.external_mapping = build_external_mapping(
            voltage_vars=dict(),
            current_vars=dict(),
            neutral_voltage_var=node_voltage_var,
            neutral_current_var=current_var,
        )

    attach_combo_editor_diagram(
        root_block=templ.block,
        input_vars=[node_voltage_var],
        output_vars=[current_var],
        ground_block=ground_template.block,
        neutral_input_var=node_voltage_var,
    )
    return templ


def _create_editor_connection_child(var: Var, is_input: bool, name: str) -> Block:
    """Build one visual-only connection child used by ``Edit Hierarchy``.

    :param var: Shared root-port variable.
    :param is_input: True for one source-like input connector.
    :param name: Child block name.
    :return: Lightweight block exposing the shared port variable.
    """
    child_block: Block = Block(name=name)

    if is_input:
        child_block.out_vars.append(var)
    else:
        child_block.in_vars.append(var)

    return child_block


def attach_combo_editor_diagram(root_block: Block,
                                 input_vars: List[Var],
                                 output_vars: List[Var],
                                 ground_block: Block | None = None,
                                 neutral_input_var: Var | None = None,
                                 grounding_link_block: Block | None = None) -> None:
    """Attach one minimal persisted editor diagram for the combined RLC block.

    The dynamic subeditor renders only the persisted ``BlockDiagram``. This
    helper materializes lightweight connection blocks so the user can reopen the
    hierarchy and see at least the neutral/ground topology instead of an empty
    canvas.

    :param root_block: Combined RLC root block.
    :param input_vars: Public input port variables.
    :param output_vars: Public output port variables.
    :param ground_block: Optional internal ground block.
    :param neutral_input_var: Optional explicit neutral input variable.
    :param grounding_link_block: Optional grounding-link child block.
    :return: None.
    """
    input_blocks_by_name: Dict[str, Block] = dict()
    output_block: Block
    input_index: int
    output_index: int
    input_var: Var
    output_var: Var

    for input_index, input_var in enumerate(input_vars):
        input_block: Block = _create_editor_connection_child(
            var=input_var,
            is_input=True,
            name=input_var.name,
        )
        root_block.add(input_block)
        root_block.diagram.add_node(
            name=input_block.name,
            x=40.0,
            y=80.0 + 100.0 * float(input_index),
            tpe=BlockType.INPUT_CONN.name,
            device_uid=input_block.uid,
        )
        input_blocks_by_name[input_var.name] = input_block

    for output_index, output_var in enumerate(output_vars):
        output_block = _create_editor_connection_child(
            var=output_var,
            is_input=False,
            name=output_var.name,
        )
        root_block.add(output_block)
        root_block.diagram.add_node(
            name=output_block.name,
            x=640.0,
            y=80.0 + 100.0 * float(output_index),
            tpe=BlockType.OUTPUT_CONN.name,
            device_uid=output_block.uid,
        )

    if grounding_link_block is not None:
        root_block.diagram.add_node(
            name=grounding_link_block.name,
            x=340.0,
            y=180.0,
            tpe=BlockType.GROUNDING_LINK_EMT.name,
            device_uid=grounding_link_block.uid,
        )

        if neutral_input_var is not None:
            neutral_input_block: Block | None = input_blocks_by_name.get(neutral_input_var.name, None)
            if neutral_input_block is not None:
                root_block.diagram.add_branch(
                    connectionitem_uid=uuid.uuid4().int,
                    device_uid_from=neutral_input_block.uid,
                    device_uid_to=grounding_link_block.uid,
                    port_number_from=0,
                    port_number_to=0,
                    color="#587291",
                )
            else:
                pass
        else:
            pass
    elif ground_block is not None:
        root_block.diagram.add_node(
            name=ground_block.name,
            x=340.0,
            y=180.0,
            tpe=BlockType.GROUND_EMT.name,
            device_uid=ground_block.uid,
        )

        if neutral_input_var is not None:
            neutral_input_block: Block | None = input_blocks_by_name.get(neutral_input_var.name, None)
            if neutral_input_block is not None:
                root_block.diagram.add_branch(
                    connectionitem_uid=uuid.uuid4().int,
                    device_uid_from=neutral_input_block.uid,
                    device_uid_to=ground_block.uid,
                    port_number_from=0,
                    port_number_to=0,
                    color="#587291",
                )
            else:
                pass
        else:
            pass
    else:
        pass


def wrap_ground_referenced_load_emt_template(
    vf: VarFactory,
    core_template: EmtModelTemplate,
    active_phases: List[str],
    connection_type: ShuntConnectionType,
    name: str,
) -> EmtModelTemplate:
    """Wrap one phase-selective EMT load template with explicit neutral/ground topology.

    The wrapped child keeps its original electrical equations and API mappings,
    while the outer block adds one neutral node, optional auto-grounding link,
    and per-phase phase-to-neutral voltage drops.

    :param vf: EMT variable factory.
    :param core_template: Existing phase-selective child template.
    :param active_phases: Ordered active phase labels.
    :param connection_type: ``FloatingStar``, ``NeutralStar`` or ``GroundedStar``.
    :param name: Symbolic wrapper name.
    :return: Wrapped EMT template.
    """
    if connection_type in {
        ShuntConnectionType.GroundedStar,
        ShuntConnectionType.NeutralStar,
        ShuntConnectionType.FloatingStar,
    }:
        pass
    else:
        raise ValueError("This EMT load topology wrapper supports only star-connected variants")

    wrapped_template: EmtModelTemplate = EmtModelTemplate()
    wrapped_template.tpe = core_template.tpe
    wrapped_template.name = name
    wrapped_template.block.name = name

    child_block: Block = core_template.block
    child_block.name = name + "_core"
    child_external_mapping: Dict[VarPowerFlowReferenceType, Var | None] = dict(child_block.external_mapping)
    child_block.external_mapping = dict()

    phase_voltage_vars: Dict[str, Var] = dict()
    phase_voltage_derivative_vars: Dict[str, Var] = dict()
    phase_drop_vars: Dict[str, Var] = dict()
    total_current_vars: Dict[str, Var] = dict()
    in_vars: List[Var] = list()
    out_vars: List[Var] = list()
    algebraic_vars: List[Var] = list()
    algebraic_eqs: List[Expr] = list()
    phase_label: str

    neutral_voltage_var: Var | None = None
    neutral_current_var: Var | None = None
    neutral_voltage_derivative_var: Var | None = None
    ground_current_var: Var | None = None
    grounding_link_block: Block | None = None

    # Only NeutralStar owns a public neutral conductor. GroundedStar closes its
    # star point through the internal grounding link below, while FloatingStar
    # keeps the same point internal without grounding it. Keeping the grounded
    # neutral out of ``in_vars`` is essential on three-wire ABC buses: there is
    # no bus-side ``v_N`` variable to which such a terminal could be connected.
    if connection_type == ShuntConnectionType.NeutralStar:
        neutral_voltage_var = vf.add_var(name=f"v_N", reference=VarPowerFlowReferenceType.v_N)
        in_vars.append(neutral_voltage_var)
        neutral_voltage_derivative_var = vf.add_var(name=f"d_v_N")
        wrapped_template.block.event_dict[neutral_voltage_derivative_var] = vf.add_const(None)
    elif connection_type in {ShuntConnectionType.GroundedStar, ShuntConnectionType.FloatingStar}:
        neutral_voltage_var = vf.add_var(name=f"v_N_internal")
        algebraic_vars.append(neutral_voltage_var)
    else:
        raise ValueError("This EMT load topology wrapper supports only star-connected variants")

    if connection_type == ShuntConnectionType.GroundedStar:
        grounding_link_template: EmtModelTemplate = get_grounding_link_emt_template(
            vf=vf,
            include_r=False,
            include_l=False,
            include_c=False,
            solid_connection=True,
            nested=True,
            name=name + "_grounding_link",
        )
        vf.add_connections(grounding_link_template.block.in_vars, [neutral_voltage_var])
        ground_current_var = grounding_link_template.block.out_vars[0]
        grounding_link_block = grounding_link_template.block
        wrapped_template.block.add(grounding_link_block)
    else:
        pass

    for phase_label in active_phases:
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        voltage_derivative_var: Var = vf.add_var(name=f"d_v_{phase_label}")
        phase_drop_var: Var = vf.add_var(name=f"v_drop_{phase_label}")
        current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )

        phase_voltage_vars[phase_label] = voltage_var
        phase_voltage_derivative_vars[phase_label] = voltage_derivative_var
        phase_drop_vars[phase_label] = phase_drop_var
        total_current_vars[phase_label] = current_var
        in_vars.append(voltage_var)
        wrapped_template.block.event_dict[voltage_derivative_var] = vf.add_const(None)
        algebraic_vars.append(phase_drop_var)
        algebraic_vars.append(current_var)
        out_vars.append(current_var)
        algebraic_eqs.append(phase_drop_var - (voltage_var - neutral_voltage_var))

    child_inputs: List[Var] = list(child_block.in_vars)
    child_block.connect(child_inputs, list(phase_drop_vars[phase_label] for phase_label in active_phases))
    child_block.in_vars = list(phase_drop_vars[phase_label] for phase_label in active_phases)

    child_phase_label: str
    for child_phase_label in active_phases:
        derivative_key: VarPowerFlowReferenceType = VarPowerFlowReferenceType[f"d_v_{child_phase_label}"]
        child_derivative_var = child_external_mapping.get(derivative_key, None)

        if child_derivative_var is not None:
            if neutral_voltage_derivative_var is not None:
                child_block.event_dict[child_derivative_var] = phase_voltage_derivative_vars[child_phase_label] - neutral_voltage_derivative_var
            else:
                child_block.event_dict[child_derivative_var] = phase_voltage_derivative_vars[child_phase_label]
        else:
            pass

    wrapped_template.block.add(child_block)

    for phase_index, phase_label in enumerate(active_phases):
        algebraic_eqs.append(total_current_vars[phase_label] - child_block.out_vars[phase_index])

    # NeutralStar exchanges neutral current with the external conductor. A
    # grounded star instead closes KCL exclusively through its internal ground
    # branch, and a floating star closes KCL without either external or ground
    # current. These are different electrical topologies and must not share the
    # same public ``v_N``/``i_N`` interface.
    if connection_type == ShuntConnectionType.NeutralStar:
        neutral_current_var = vf.add_var(name=f"i_N", reference=VarPowerFlowReferenceType.i_N)
        algebraic_vars.append(neutral_current_var)
        out_vars.insert(0, neutral_current_var)

        # Initialize the external neutral from the same phase currents as its KCL.
        wrapped_template.block.init_eqs[neutral_current_var] = -sum(total_current_vars.values(), vf.add_const(0.0))

        neutral_kcl: Expr = neutral_current_var
        for phase_label in active_phases:
            neutral_kcl = neutral_kcl + total_current_vars[phase_label]

        algebraic_eqs.append(neutral_kcl)
    elif connection_type == ShuntConnectionType.GroundedStar:
        if ground_current_var is None:
            raise ValueError("Grounded-star EMT load requires one internal ground subblock")
        else:
            pass

        neutral_kcl = ground_current_var
        for phase_label in active_phases:
            neutral_kcl = neutral_kcl + total_current_vars[phase_label]

        algebraic_eqs.append(neutral_kcl)
        if grounding_link_block is not None:
            grounding_link_block.init_eqs[ground_current_var] = -(
                sum(total_current_vars.values(), vf.add_const(0.0))
            )
            ground_block = grounding_link_block.children[0]
            ground_block.init_eqs[ground_block.out_vars[0]] = -ground_current_var
    elif connection_type == ShuntConnectionType.FloatingStar:
        neutral_kcl = vf.add_const(0.0)
        for phase_label in active_phases:
            neutral_kcl = neutral_kcl + total_current_vars[phase_label]
        algebraic_eqs.append(neutral_kcl)
    else:
        raise ValueError("This EMT load topology wrapper supports only star-connected variants")

    wrapped_template.block.in_vars = in_vars
    wrapped_template.block.out_vars = out_vars
    wrapped_template.block.algebraic_vars = algebraic_vars
    wrapped_template.block.algebraic_eqs = algebraic_eqs
    wrapped_template.block.external_mapping = build_external_mapping(
        voltage_vars=phase_voltage_vars,
        current_vars=total_current_vars,
        neutral_voltage_var=neutral_voltage_var if connection_type == ShuntConnectionType.NeutralStar else None,
        neutral_current_var=neutral_current_var,
        voltage_derivative_vars=phase_voltage_derivative_vars,
        neutral_voltage_derivative_var=neutral_voltage_derivative_var,
    )

    # The child voltage derivatives were rebound above to the wrapper's own
    # derivative parameters, which the EMT problem seeds from the PF phasor.
    # Forwarding the child keys would hide those wrapper parameters, exactly
    # as the delta wrapper already prevents.
    mapping_key: VarPowerFlowReferenceType
    mapping_var: Var | None
    for mapping_key, mapping_var in child_external_mapping.items():
        if mapping_key in {
            VarPowerFlowReferenceType.v_N,
            VarPowerFlowReferenceType.v_A,
            VarPowerFlowReferenceType.v_B,
            VarPowerFlowReferenceType.v_C,
            VarPowerFlowReferenceType.i_N,
            VarPowerFlowReferenceType.i_A,
            VarPowerFlowReferenceType.i_B,
            VarPowerFlowReferenceType.i_C,
            VarPowerFlowReferenceType.d_v_N,
            VarPowerFlowReferenceType.d_v_A,
            VarPowerFlowReferenceType.d_v_B,
            VarPowerFlowReferenceType.d_v_C,
        }:
            pass
        else:
            wrapped_template.block.external_mapping[mapping_key] = mapping_var

    attach_combo_editor_diagram(
        root_block=wrapped_template.block,
        input_vars=in_vars,
        output_vars=out_vars,
        neutral_input_var=neutral_voltage_var if connection_type == ShuntConnectionType.NeutralStar else None,
        grounding_link_block=grounding_link_block,
    )
    return wrapped_template


def wrap_delta_referenced_load_emt_template(
    vf: VarFactory,
    core_template: EmtModelTemplate,
    active_phases: List[str],
    name: str,
) -> EmtModelTemplate:
    """Wrap one phase-selective EMT load template with explicit delta topology.

    The child template is interpreted as branch-based with the mapping
    ``A -> AB``, ``B -> BC`` and ``C -> CA``.

    :param vf: EMT variable factory.
    :param core_template: Existing phase-selective child template built for delta branches.
    :param active_phases: Active bus-phase labels.
    :param name: Symbolic wrapper name.
    :return: Wrapped delta EMT template.
    """
    branch_specs: List[tuple[str, str, str]] = get_delta_branch_specs(active_phases)
    if len(branch_specs) == 0:
        raise ValueError("Delta EMT loads require at least one active delta branch")
    else:
        pass

    wrapped_template: EmtModelTemplate = EmtModelTemplate()
    wrapped_template.tpe = core_template.tpe
    wrapped_template.name = name
    wrapped_template.block.name = name

    child_block: Block = core_template.block
    child_block.name = name + "_core"
    child_external_mapping: Dict[VarPowerFlowReferenceType, Var | None] = dict(child_block.external_mapping)
    child_block.external_mapping = dict()

    phase_voltage_vars: Dict[str, Var] = dict()
    phase_voltage_derivative_vars: Dict[str, Var] = dict()
    branch_voltage_vars: Dict[str, Var] = dict()
    total_current_vars: Dict[str, Var] = dict()
    phase_current_exprs: Dict[str, Expr] = dict()
    in_vars: List[Var] = list()
    out_vars: List[Var] = list()
    algebraic_vars: List[Var] = list()
    algebraic_eqs: List[Expr] = list()
    phase_label: str
    branch_index: int
    branch_label: str
    phase_from: str
    phase_to: str

    for phase_label in active_phases:
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        voltage_derivative_var: Var = vf.add_var(name=f"d_v_{phase_label}")
        current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )
        phase_voltage_vars[phase_label] = voltage_var
        phase_voltage_derivative_vars[phase_label] = voltage_derivative_var
        total_current_vars[phase_label] = current_var
        phase_current_exprs[phase_label] = current_var
        in_vars.append(voltage_var)
        wrapped_template.block.event_dict[voltage_derivative_var] = vf.add_const(None)
        algebraic_vars.append(current_var)
        out_vars.append(current_var)

    for branch_label, phase_from, phase_to in branch_specs:
        branch_voltage_var: Var = vf.add_var(name=f"v_delta_{branch_label}")
        branch_voltage_vars[branch_label] = branch_voltage_var
        algebraic_vars.append(branch_voltage_var)
        algebraic_eqs.append(branch_voltage_var - (phase_voltage_vars[phase_from] - phase_voltage_vars[phase_to]))

    child_inputs: List[Var] = list(child_block.in_vars)
    child_block.connect(child_inputs, list(branch_voltage_vars[branch_label] for branch_label, _, _ in branch_specs))
    child_block.in_vars = list(branch_voltage_vars[branch_label] for branch_label, _, _ in branch_specs)

    for branch_index, (branch_label, phase_from, phase_to) in enumerate(branch_specs):
        child_current_var = child_block.out_vars[branch_index]
        phase_current_exprs[phase_from] = phase_current_exprs[phase_from] - child_current_var
        phase_current_exprs[phase_to] = phase_current_exprs[phase_to] + child_current_var

        derivative_key = VarPowerFlowReferenceType[f"d_v_{branch_label[0]}"]
        child_derivative_var = child_external_mapping.get(derivative_key, None)
        if child_derivative_var is not None:
            child_block.event_dict[child_derivative_var] = phase_voltage_derivative_vars[phase_from] - phase_voltage_derivative_vars[phase_to]
        else:
            pass

    wrapped_template.block.add(child_block)

    for phase_label in active_phases:
        algebraic_eqs.append(phase_current_exprs[phase_label])

    wrapped_template.block.in_vars = in_vars
    wrapped_template.block.out_vars = out_vars
    wrapped_template.block.algebraic_vars = algebraic_vars
    wrapped_template.block.algebraic_eqs = algebraic_eqs
    wrapped_template.block.external_mapping = build_external_mapping(
        voltage_vars=phase_voltage_vars,
        current_vars=total_current_vars,
        voltage_derivative_vars=phase_voltage_derivative_vars,
    )

    mapping_key: VarPowerFlowReferenceType
    mapping_var: Var | None
    for mapping_key, mapping_var in child_external_mapping.items():
        if mapping_key in {
            VarPowerFlowReferenceType.v_N,
            VarPowerFlowReferenceType.v_A,
            VarPowerFlowReferenceType.v_B,
            VarPowerFlowReferenceType.v_C,
            VarPowerFlowReferenceType.i_N,
            VarPowerFlowReferenceType.i_A,
            VarPowerFlowReferenceType.i_B,
            VarPowerFlowReferenceType.i_C,
            VarPowerFlowReferenceType.d_v_N,
            VarPowerFlowReferenceType.d_v_A,
            VarPowerFlowReferenceType.d_v_B,
            VarPowerFlowReferenceType.d_v_C,
        }:
            pass
        else:
            wrapped_template.block.external_mapping[mapping_key] = mapping_var

    attach_combo_editor_diagram(
        root_block=wrapped_template.block,
        input_vars=in_vars,
        output_vars=out_vars,
    )
    return wrapped_template


def get_delta_branch_specs(active_phases: List[str]) -> List[tuple[str, str, str]]:
    """Return the active delta branches for one phase subset.

    The mapping keeps the existing load API convention:
    ``A -> AB``, ``B -> BC``, ``C -> CA``.

    :param active_phases: Active phase labels.
    :return: Ordered ``(branch_label, from_phase, to_phase)`` tuples.
    """
    phase_set = set(active_phases)
    branch_specs: List[tuple[str, str, str]] = list()

    if "A" in phase_set and "B" in phase_set:
        branch_specs.append(("AB", "A", "B"))
    else:
        pass

    if "B" in phase_set and "C" in phase_set:
        branch_specs.append(("BC", "B", "C"))
    else:
        pass

    if "C" in phase_set and "A" in phase_set:
        branch_specs.append(("CA", "C", "A"))
    else:
        pass

    return branch_specs


def _get_delta_shunt_rlc_combo_emt_template(
    vf: VarFactory,
    include_r: bool,
    include_l: bool,
    include_c: bool,
    phA: bool,
    phB: bool,
    phC: bool,
    direct_r_value: float | None,
    direct_l_value: float | None,
    direct_c_value: float | None,
    name: str,
) -> EmtModelTemplate:
    """Build one direct-value delta EMT shunt.

    This first delta cut focuses on the modal/editor workflow, which already
    resolves physical values before reaching the template builder.

    :param vf: EMT variable factory.
    :param include_r: Include the resistor branch.
    :param include_l: Include the inductor branch.
    :param include_c: Include the capacitor branch.
    :param phA: Enable phase A.
    :param phB: Enable phase B.
    :param phC: Enable phase C.
    :param direct_r_value: Direct resistor value in ohms.
    :param direct_l_value: Direct inductance value in henries.
    :param direct_c_value: Direct capacitance value in farads.
    :param name: Symbolic block name.
    :return: Delta EMT shunt template.
    """
    active_phases: List[str] = get_active_phases(phA=phA, phB=phB, phC=phC)
    branch_specs: List[tuple[str, str, str]] = get_delta_branch_specs(active_phases)
    phase_voltage_vars: Dict[str, Var] = dict()
    total_current_vars: Dict[str, Var] = dict()
    phase_current_exprs: Dict[str, Expr] = dict()
    in_vars: List[Var] = list()
    out_vars: List[Var] = list()
    algebraic_vars: List[Var] = list()
    algebraic_eqs: List[Expr] = list()
    state_vars: List[Var] = list()
    state_eqs: List[Expr] = list()
    diff_vars: List[Var] = list()
    phase_label: str
    branch_label: str
    phase_from: str
    phase_to: str

    if len(active_phases) < 2:
        raise ValueError("Delta EMT shunts require at least two active phases")
    else:
        pass

    if len(branch_specs) == 0:
        raise ValueError("Delta EMT shunts require at least one active delta branch")
    else:
        pass

    if include_r and direct_r_value is None:
        raise ValueError("Delta EMT resistor branches currently require direct resistance values")
    else:
        pass

    if include_l and direct_l_value is None:
        raise ValueError("Delta EMT inductor branches currently require direct inductance values")
    else:
        pass

    if include_c and direct_c_value is None:
        raise ValueError("Delta EMT capacitor branches currently require direct capacitance values")
    else:
        pass

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = name
    block = Block()

    for phase_label in active_phases:
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )
        phase_voltage_vars[phase_label] = voltage_var
        total_current_vars[phase_label] = current_var
        phase_current_exprs[phase_label] = current_var
        in_vars.append(voltage_var)
        out_vars.append(current_var)
        algebraic_vars.append(current_var)

    for branch_label, phase_from, phase_to in branch_specs:
        voltage_drop: Expr = phase_voltage_vars[phase_from] - phase_voltage_vars[phase_to]

        if include_r:
            resistance_var: Var = vf.add_var(f"R_{branch_label}")
            block.event_dict[resistance_var] = vf.add_const(float(direct_r_value), name=resistance_var.name)
            branch_current_expr: Expr = voltage_drop / resistance_var
            phase_current_exprs[phase_from] = phase_current_exprs[phase_from] + branch_current_expr
            phase_current_exprs[phase_to] = phase_current_exprs[phase_to] - branch_current_expr
        else:
            pass

        if include_l:
            inductance_var: Var = vf.add_var(f"L_{branch_label}")
            inductive_current_var: Var = vf.add_var(f"iL_{branch_label}")
            inductive_diff_var: Var = vf.add_diff_var(name=f"d_iL_{branch_label}", base_var=inductive_current_var)
            block.event_dict[inductance_var] = vf.add_const(float(direct_l_value), name=inductance_var.name)
            state_vars.append(inductive_current_var)
            diff_vars.append(inductive_diff_var)
            block.diff_init_eqs[inductive_diff_var] = vf.add_const(0.0)
            state_eqs.append(voltage_drop / inductance_var)
            phase_current_exprs[phase_from] = phase_current_exprs[phase_from] + inductive_current_var
            phase_current_exprs[phase_to] = phase_current_exprs[phase_to] - inductive_current_var
        else:
            pass

        if include_c:
            capacitance_var: Var = vf.add_var(f"C_{branch_label}")
            capacitor_current_var: Var = vf.add_var(f"iC_{branch_label}")
            capacitor_voltage_var: Var = vf.add_var(f"vCap{branch_label}")
            capacitor_voltage_diff_var: Var = vf.add_diff_var(
                name=f"dvCap{branch_label}",
                base_var=capacitor_voltage_var,
            )
            block.event_dict[capacitance_var] = vf.add_const(float(direct_c_value), name=capacitance_var.name)
            algebraic_vars.append(capacitor_current_var)
            state_vars.append(capacitor_voltage_var)
            diff_vars.append(capacitor_voltage_diff_var)
            block.init_eqs[capacitor_voltage_var] = voltage_drop
            block.diff_init_eqs[capacitor_voltage_diff_var] = capacitor_current_var / capacitance_var
            state_eqs.append(capacitor_current_var / capacitance_var)
            algebraic_eqs.append(capacitor_voltage_var - voltage_drop)
            phase_current_exprs[phase_from] = phase_current_exprs[phase_from] + capacitor_current_var
            phase_current_exprs[phase_to] = phase_current_exprs[phase_to] - capacitor_current_var
        else:
            pass

    for phase_label in active_phases:
        algebraic_eqs.append(phase_current_exprs[phase_label])

    block.in_vars = in_vars
    block.out_vars = out_vars
    block.algebraic_vars = algebraic_vars
    block.algebraic_eqs = algebraic_eqs
    block.state_vars = state_vars
    block.state_eqs = state_eqs
    block.diff_vars = diff_vars
    block.external_mapping = build_external_mapping(
        voltage_vars=phase_voltage_vars,
        current_vars=total_current_vars,
    )
    attach_combo_editor_diagram(
        root_block=block,
        input_vars=in_vars,
        output_vars=out_vars,
    )

    templ.block = block

    return templ


def _build_resistor_api_mapping(pl0_vars: Dict[str, Var]) -> Dict[ParamPowerFlowReferenceType, Var]:
    """Build the API mapping for an EMT shunt resistor.

    :param pl0_vars: Active per-phase active-power variables.
    :return: API mapping dictionary.
    """
    # Only active phases publish mapping entries. A missing physical phase is
    # represented by an absent key, never by an API key with a ``None`` target.
    mapping: Dict[ParamPowerFlowReferenceType, Var] = dict()
    phase_label: str
    pl0_var: Var
    for phase_label, pl0_var in pl0_vars.items():
        mapping[_get_pl0_reference(phase_label=phase_label)] = pl0_var

    return mapping


def _build_reactive_api_mapping(
    omega_base_var: Var,
    ql0_vars: Dict[str, Var],
) -> Dict[ParamPowerFlowReferenceType, Var]:
    """Build the API mapping for an EMT shunt inductor or capacitor.

    :param omega_base_var: Shared base-frequency variable.
    :param ql0_vars: Active per-phase reactive-power variables.
    :return: API mapping dictionary.
    """
    # The EMT initializer writes base frequency and active-phase reactive power
    # through concrete owner-local targets. Inactive and unrelated references
    # stay absent instead of publishing placeholder mappings.
    mapping: Dict[ParamPowerFlowReferenceType, Var] = dict({
        ParamPowerFlowReferenceType.omega_base: omega_base_var,
    })
    phase_label: str
    ql0_var: Var
    for phase_label, ql0_var in ql0_vars.items():
        mapping[_get_ql0_reference(phase_label=phase_label)] = ql0_var

    return mapping


def get_shunt_r_emt_template(
    vf: VarFactory,
    phA: bool = True,
    phB: bool = True,
    phC: bool = True,
    name: str = "R_shunt",
) -> EmtModelTemplate:
    """Build a phase-selective shunt resistor EMT template.

    :param vf: EMT variable factory.
    :param phA: Bool. True if the load has phase A, else False.
    :param phB: Bool. True if the load has phase B, else False.
    :param phC: Bool. True if the load has phase C, else False.
    :param name: Optional symbolic model name.
    :return: EMT shunt resistor template sized to the active phases.
    """
    # The template must derive every symbolic structure from the active phase set
    # so EmtProblem can remain unchanged and consume a coherent block directly.
    active_phases: List[str] = get_active_phases(phA=phA, phB=phB, phC=phC)
    phase_count: int = len(active_phases)
    resolved_name: str = get_phase_count_name("Shunt_R", phase_count, name)
    if name == "R_shunt":
        event_name: str = get_phase_count_name("Shunt_R", phase_count, None)
    else:
        event_name = resolved_name

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = resolved_name

    block = Block()

    # Create only the active terminal voltage variables because inactive phases
    # must not produce extra equations or unused symbolic dimensions.
    in_vars: List[Var] = list()
    voltage_vars: Dict[str, Var] = dict()
    resistance_vars: Dict[str, Var] = dict()
    pl0_vars: Dict[str, Var] = dict()
    current_vars: Dict[str, Var] = dict()
    algebraic_eqs: List[Expr] = list()

    # Component sizing is distinct from the terminal operating voltage. The
    # declared nominal remains available when a zero operating point is supplied.
    pf_vm_var: Var = vf.add_var("Vm_pf_" + event_name)
    block.event_dict[pf_vm_var] = vf.add_const(1.0)
    power_conversion_voltage_squared: Expr = _get_power_conversion_voltage_squared(
        vf=vf,
        pf_vm_var=pf_vm_var,
    )

    for phase_label in active_phases:
        # Each active phase gets its own voltage input and electrical parameters.
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        in_vars.append(voltage_var)
        voltage_vars[phase_label] = voltage_var

        resistance_var: Var = vf.add_var(f"R_{phase_label}_{event_name}")
        resistance_vars[phase_label] = resistance_var

        pl0_var: Var = vf.add_var(f"Pl0_{phase_label}")
        block.parameters[pl0_var] = vf.add_const(None)
        pl0_vars[phase_label] = pl0_var

        # The event dictionary holds the algebraic resistance definition so EMT
        # events can still alter the effective resistor without core changes.
        # Some EMT workflows intentionally map conductance-backed PF data into
        # this shunt-R template, which can leave ``Pl0`` at zero until one later
        # explicit override or scheduled event writes the intended resistance.
        # Clamp the denominator so the runtime parameter vector stays finite.
        # AC phase voltage and current use RMS phase-voltage and Sbase/3
        # current bases. Therefore one physical per-phase power expressed on
        # the system Sbase becomes three times larger on the phase V-I base.
        # Without this factor a balanced shunt consumes exactly one third of
        # the P1+P2+P3 power declared by the static Load device.
        block.event_dict[resistance_var] = (
            power_conversion_voltage_squared
            / (vf.add_const(3.0) * max(pl0_var, 1.0e-9))
        )

        current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )
        current_vars[phase_label] = current_var
        algebraic_eqs.append(current_var + voltage_var / resistance_var)

    # Publish the size-consistent symbolic structures in active-phase order.
    algebraic_vars: List[Var] = list(current_vars[phase_label] for phase_label in active_phases)
    block.in_vars = in_vars
    block.algebraic_vars = algebraic_vars
    block.algebraic_eqs = algebraic_eqs
    block.out_vars = list(current_vars[phase_label] for phase_label in active_phases)
    block.external_mapping = build_external_mapping(voltage_vars=voltage_vars, current_vars=current_vars)
    block.external_mapping[VarPowerFlowReferenceType.VmSizing] = pf_vm_var
    for phase_label, component_var in resistance_vars.items():
        block.external_mapping[RESISTANCE_REFERENCES[phase_label]] = component_var
    block.api_obj_mapping = _build_resistor_api_mapping(pl0_vars=pl0_vars)

    templ.block.children.append(block)
    templ.block.name = resolved_name
    templ.block.external_mapping = block.external_mapping
    templ.block.in_vars = block.in_vars
    templ.block.out_vars = block.out_vars

    return templ


def get_shunt_l_emt_template(
    vf: VarFactory,
    phA: bool,
    phB: bool,
    phC: bool,
    name: str = "L_shunt",
) -> EmtModelTemplate:
    """Build a phase-selective shunt inductor EMT template.

    :param vf: EMT variable factory.
    :param phA: True when phase A is active.
    :param phB: True when phase B is active.
    :param phC: True when phase C is active.
    :param name: Optional symbolic model name.
    :return: Configured inductor EMT template.
    """
    # The inductor state dimension must follow the filtered phase list so the
    # derivative vectors assembled by the solver stay compact and ordered.
    active_phases: List[str] = get_active_phases(phA=phA, phB=phB, phC=phC)
    phase_count: int = len(active_phases)
    resolved_name: str = get_phase_count_name("Shunt_L", phase_count, name)

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = resolved_name

    in_vars: List[Var] = list()
    state_vars: List[Var] = list()
    diff_vars: List[Var] = list()
    state_eqs: List[Expr] = list()
    voltage_vars: Dict[str, Var] = dict()
    current_vars: Dict[str, Var] = dict()
    inductance_vars: Dict[str, Var] = dict()
    ql0_vars: Dict[str, Var] = dict()

    # Base frequency and the explicit sizing reference are shared across phases;
    # a cold operating state must not turn the physical inductance into zero.
    omega_base_var: Var = vf.add_var("w_base_" + resolved_name)
    pf_vm_var: Var = vf.add_var("Vm_pf_" + resolved_name)
    block = Block()
    block.event_dict[pf_vm_var] = vf.add_const(1.0)
    block.parameters[omega_base_var] = vf.add_const(None)
    power_conversion_voltage_squared: Expr = _get_power_conversion_voltage_squared(
        vf=vf,
        pf_vm_var=pf_vm_var,
    )

    for phase_label in active_phases:
        # Each active phase gets one terminal input, one current state, and one
        # inductance computed from the same API-level reactive-power contract.
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        in_vars.append(voltage_var)
        voltage_vars[phase_label] = voltage_var

        inductance_var: Var = vf.add_var(f"L_{phase_label}")
        inductance_vars[phase_label] = inductance_var

        ql0_var: Var = vf.add_var(f"Ql0_{phase_label}")
        ql0_vars[phase_label] = ql0_var
        block.parameters[ql0_var] = vf.add_const(None)
        block.event_dict[inductance_var] = (
            power_conversion_voltage_squared
            / (vf.add_const(3.0) * ql0_var * omega_base_var)
        )

        current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )
        current_vars[phase_label] = current_var
        state_vars.append(current_var)

        diff_var: Var = vf.add_diff_var(name=f"d_i_{phase_label}", base_var=current_var)
        diff_vars.append(diff_var)
        block.diff_init_eqs[diff_var] = -voltage_var / inductance_var

        # The differential law is unchanged per phase; only the number and order
        # of replicated phase equations now depend on the active phase mask.
        state_eqs.append(-voltage_var / inductance_var)

    block.in_vars = in_vars
    block.state_vars = state_vars
    block.diff_vars = diff_vars
    block.state_eqs = state_eqs
    block.out_vars = list(current_vars[phase_label] for phase_label in active_phases)
    block.external_mapping = build_external_mapping(voltage_vars=voltage_vars, current_vars=current_vars)
    block.external_mapping[VarPowerFlowReferenceType.VmSizing] = pf_vm_var
    for phase_label, component_var in inductance_vars.items():
        block.external_mapping[INDUCTANCE_REFERENCES[phase_label]] = component_var
    block.api_obj_mapping = _build_reactive_api_mapping(omega_base_var=omega_base_var, ql0_vars=ql0_vars)

    templ.block.children.append(block)
    templ.block.name = resolved_name
    templ.block.external_mapping = block.external_mapping
    templ.block.in_vars = block.in_vars
    templ.block.out_vars = block.out_vars

    return templ


def get_shunt_c_emt_template(
    vf: VarFactory,
    phA: bool,
    phB: bool,
    phC: bool,
    name: str = "C_shunt",
) -> EmtModelTemplate:
    """Build a phase-selective shunt capacitor EMT template.

    :param vf: EMT variable factory.
    :param phA: True when phase A is active.
    :param phB: True when phase B is active.
    :param phC: True when phase C is active.
    :param name: Optional symbolic model name.
    :return: Configured capacitor EMT template.
    """
    # Each capacitor voltage is a state constrained to its terminal voltage.
    active_phases: List[str] = get_active_phases(phA=phA, phB=phB, phC=phC)
    phase_count: int = len(active_phases)
    resolved_name: str = get_phase_count_name("Shunt_C", phase_count, name)

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = resolved_name

    in_vars: List[Var] = list()
    state_vars: List[Var] = list()
    state_eqs: List[Expr] = list()
    diff_vars: List[Var] = list()
    algebraic_vars: List[Var] = list()
    algebraic_eqs: List[Expr] = list()
    voltage_vars: Dict[str, Var] = dict()
    current_vars: Dict[str, Var] = dict()
    capacitance_vars: Dict[str, Var] = dict()
    ql0_vars: Dict[str, Var] = dict()

    # Base frequency and the explicit sizing reference are shared across phases;
    # zero terminal voltage does not define a capacitor's dimensioning voltage.
    omega_base_var: Var = vf.add_var("w_base_" + resolved_name)
    pf_vm_var: Var = vf.add_var("Vm_pf_" + resolved_name)

    block = Block()
    block.event_dict[pf_vm_var] = vf.add_const(1.0)
    block.parameters[omega_base_var] = vf.add_const(None)
    power_conversion_voltage_squared: Expr = _get_power_conversion_voltage_squared(
        vf=vf,
        pf_vm_var=pf_vm_var,
    )

    for phase_label in active_phases:
        # Each active phase gets one bus voltage input, one implicit capacitor
        # voltage derivative, and one injected current algebraic output.
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        in_vars.append(voltage_var)
        voltage_vars[phase_label] = voltage_var

        capacitance_var: Var = vf.add_var(f"C_{phase_label}")
        capacitance_vars[phase_label] = capacitance_var

        ql0_var: Var = vf.add_var(f"Ql0_{phase_label}")
        ql0_vars[phase_label] = ql0_var
        block.parameters[ql0_var] = vf.add_const(None)
        # Ql0_* follows the static Load convention: positive reactive power is
        # inductive consumption and negative reactive power is capacitive. The
        # EMT capacitor needs a positive physical capacitance for the latter,
        # so negate Ql0_* while converting from the system three-phase Sbase to
        # the phase V-I base.
        block.event_dict[capacitance_var] = (
            -vf.add_const(3.0) * ql0_var
            / (power_conversion_voltage_squared * omega_base_var)
        )

        current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )
        current_vars[phase_label] = current_var
        algebraic_vars.append(current_var)

        capacitor_voltage_var: Var = vf.add_var(f"vCap{phase_label}")
        state_vars.append(capacitor_voltage_var)

        capacitor_voltage_diff_var: Var = vf.add_diff_var(
            name=f"dvCap{phase_label}",
            base_var=capacitor_voltage_var,
        )
        diff_vars.append(capacitor_voltage_diff_var)
        block.init_eqs[capacitor_voltage_var] = voltage_var
        block.diff_init_eqs[capacitor_voltage_diff_var] = -current_var / capacitance_var

        # Bind the implicit capacitor voltage to the bus voltage and derive
        # current from its differential variable.
        algebraic_eqs.append(capacitor_voltage_var - voltage_var)
        state_eqs.append(-current_var / capacitance_var)

    block.in_vars = in_vars
    block.state_vars = state_vars
    block.state_eqs = state_eqs
    block.diff_vars = diff_vars
    block.algebraic_vars = algebraic_vars
    block.algebraic_eqs = algebraic_eqs
    block.out_vars = list(current_vars[phase_label] for phase_label in active_phases)
    block.external_mapping = build_external_mapping(voltage_vars=voltage_vars, current_vars=current_vars)
    block.external_mapping[VarPowerFlowReferenceType.VmSizing] = pf_vm_var
    for phase_label, component_var in capacitance_vars.items():
        block.external_mapping[CAPACITANCE_REFERENCES[phase_label]] = component_var
    block.api_obj_mapping = _build_reactive_api_mapping(omega_base_var=omega_base_var, ql0_vars=ql0_vars)

    templ.block.children.append(block)
    templ.block.name = resolved_name
    templ.block.external_mapping = block.external_mapping
    templ.block.in_vars = block.in_vars
    templ.block.out_vars = block.out_vars

    return templ


class ShuntRComboEmtTemplate(TemplateDefinition):
    __slots__ = ()

    def __init__(self, vf: VarFactory) -> None:
        """Configure a phase-selective resistive EMT shunt builder.

        :param vf: Variable factory used to allocate the symbolic model variables.
        :return: None.
        """
        super().__init__(
            vf,
            params=[
                TemplateProp(name="phA", units="", descr="Whether phase A is active.", tpe=bool, value=True),
                TemplateProp(name="phB", units="", descr="Whether phase B is active.", tpe=bool, value=True),
                TemplateProp(name="phC", units="", descr="Whether phase C is active.", tpe=bool, value=True),
                TemplateProp(name="connection_type", units="", descr="Shunt connection topology.",
                             tpe=ShuntConnectionType, value=ShuntConnectionType.GroundedStar),
                TemplateProp(name="direct_r_value", units="ohm", descr="Direct resistance value.",
                             tpe=float, value=None),
                TemplateProp(name="name", units="", descr="Name of the EMT model.",
                             tpe=str, value="R_combo_emt"),
            ]
        )

    def eval(self) -> EmtModelTemplate:
        """Build the configured resistive EMT shunt.

        :return: Resistive EMT shunt template for the selected phases.
        """
        phA: bool = self.get_value("phA")
        phB: bool = self.get_value("phB")
        phC: bool = self.get_value("phC")
        connection_type: ShuntConnectionType | None = self.get_value("connection_type")
        direct_r_value: float | None = self.get_value("direct_r_value")
        name: str = self.get_value("name")

        return get_shunt_rlc_combo_emt_template(
            self.vf, include_r=True, include_l=False, include_c=False, phA=phA, phB=phB, phC=phC,
            connection_type=connection_type,
            direct_r_value=direct_r_value, direct_l_value=None, direct_c_value=None, name=name,
        )


class ShuntLComboEmtTemplate(TemplateDefinition):
    __slots__ = ()

    def __init__(self, vf: VarFactory) -> None:
        """Configure a phase-selective inductive EMT shunt builder.

        :param vf: Variable factory used to allocate the symbolic model variables.
        :return: None.
        """
        super().__init__(
            vf,
            params=[
                TemplateProp(name="phA", units="", descr="Whether phase A is active.", tpe=bool, value=True),
                TemplateProp(name="phB", units="", descr="Whether phase B is active.", tpe=bool, value=True),
                TemplateProp(name="phC", units="", descr="Whether phase C is active.", tpe=bool, value=True),
                TemplateProp(name="connection_type", units="", descr="Shunt connection topology.",
                             tpe=ShuntConnectionType, value=ShuntConnectionType.GroundedStar),
                TemplateProp(name="direct_l_value", units="H", descr="Direct inductance value.", tpe=float, value=None),
                TemplateProp(name="name", units="", descr="Name of the EMT model.",
                             tpe=str, value="L_combo_emt"),
            ]
        )

    def eval(self) -> EmtModelTemplate:
        """Build the configured inductive EMT shunt.

        :return: Inductive EMT shunt template for the selected phases.
        """
        phA: bool = self.get_value("phA")
        phB: bool = self.get_value("phB")
        phC: bool = self.get_value("phC")
        connection_type: ShuntConnectionType | None = self.get_value("connection_type")
        direct_l_value: float | None = self.get_value("direct_l_value")
        name: str = self.get_value("name")

        return get_shunt_rlc_combo_emt_template(
            self.vf, include_r=False, include_l=True, include_c=False, phA=phA, phB=phB, phC=phC,
            connection_type=connection_type,
            direct_r_value=None, direct_l_value=direct_l_value, direct_c_value=None, name=name,
        )


class ShuntCComboEmtTemplate(TemplateDefinition):
    __slots__ = ()

    def __init__(self, vf: VarFactory) -> None:
        """Configure a phase-selective capacitive EMT shunt builder.

        :param vf: Variable factory used to allocate the symbolic model variables.
        :return: None.
        """
        super().__init__(
            vf,
            params=[
                TemplateProp(name="phA", units="", descr="Whether phase A is active.", tpe=bool, value=True),
                TemplateProp(name="phB", units="", descr="Whether phase B is active.", tpe=bool, value=True),
                TemplateProp(name="phC", units="", descr="Whether phase C is active.", tpe=bool, value=True),
                TemplateProp(name="connection_type", units="", descr="Shunt connection topology.",
                             tpe=ShuntConnectionType, value=ShuntConnectionType.GroundedStar),
                TemplateProp(name="direct_c_value", units="F", descr="Direct capacitance value.", tpe=float, value=None),
                TemplateProp(name="name", units="", descr="Name of the EMT model.",
                             tpe=str, value="C_combo_emt"),
            ]
        )

    def eval(self) -> EmtModelTemplate:
        """Build the configured capacitive EMT shunt.

        :return: Capacitive EMT shunt template for the selected phases.
        """
        phA: bool = self.get_value("phA")
        phB: bool = self.get_value("phB")
        phC: bool = self.get_value("phC")
        connection_type: ShuntConnectionType | None = self.get_value("connection_type")
        direct_c_value: float | None = self.get_value("direct_c_value")
        name: str = self.get_value("name")

        return get_shunt_rlc_combo_emt_template(
            self.vf, include_r=False, include_l=False, include_c=True, phA=phA, phB=phB, phC=phC,
            connection_type=connection_type,
            direct_r_value=None, direct_l_value=None, direct_c_value=direct_c_value, name=name,
        )


def get_shunt_rlc_combo_emt_template(
    vf: VarFactory,
    include_r: bool,
    include_l: bool,
    include_c: bool,
    phA: bool = True,
    phB: bool = True,
    phC: bool = True,
    connection_type: ShuntConnectionType = ShuntConnectionType.GroundedStar,
    direct_r_value: float | None = None,
    direct_l_value: float | None = None,
    direct_c_value: float | None = None,
    name: str = "RLC_combo_emt",
    topology: RlcTopology = RlcTopology.Parallel,
) -> EmtModelTemplate:
    """Build one star-connected combined EMT shunt with explicit neutral handling.

    ``FloatingStar`` keeps an internal floating neutral node, ``NeutralStar``
    exposes one external neutral port, and ``GroundedStar`` instantiates one
    internal ideal-ground subblock connected to the same neutral node.

    :param vf: EMT variable factory.
    :param include_r: Include the resistor branch.
    :param include_l: Include the inductor branch.
    :param include_c: Include the capacitor branch.
    :param phA: Enable phase A.
    :param phB: Enable phase B.
    :param phC: Enable phase C.
    :param connection_type: Requested star connection type.
    :param direct_r_value: Direct resistance, or ``None`` to size it from the Load P/Q.
    :param direct_l_value: Direct inductance, or ``None`` to size it from the Load P/Q.
    :param direct_c_value: Direct capacitance, or ``None`` to size it from the Load P/Q.
    :param name: Symbolic model name.
    :param topology: ``Parallel`` keeps the original shunt declaration;
        ``Series`` connects the selected components in series in each phase or
        delta branch.
    :return: Combined EMT shunt template.
    """
    if topology == RlcTopology.Series:
        # The series arrangement is owned by the shared impedance-equivalent
        # builder, which also serves the Load-governed EMT equivalent. The
        # combo applies the same component selection to every phase.
        series_template: EmtModelTemplate = get_load_constant_impedance_emt_template(
            vf=vf,
            phA=phA,
            phB=phB,
            phC=phC,
            connection_type=connection_type,
            topology=topology,
            include_r=include_r,
            inductive_phases=(include_l, include_l, include_l),
            capacitive_phases=(include_c, include_c, include_c),
            direct_r_value=direct_r_value,
            direct_l_value=direct_l_value,
            direct_c_value=direct_c_value,
            name=name,
        )
        # Only the editable combo records its structural arrangement, so the
        # dynamic editor can rebuild it with the same topology.
        series_template.block.modal_template_kind = "rlc_combo_emt"
        series_template.block.modal_template_config = dict((("topology", topology.name),))
        return series_template
    else:
        # The parallel arrangement keeps the original declaration unchanged.
        pass

    active_phases: List[str] = get_active_phases(phA=phA, phB=phB, phC=phC)
    phase_voltage_vars: Dict[str, Var] = dict()
    phase_derivative_vars: Dict[str, Var] = dict()
    phase_vm_vars: Dict[str, Var] = dict()
    total_current_vars: Dict[str, Var] = dict()
    inductive_current_vars: Dict[str, Var] = dict()
    inductance_vars: Dict[str, Var] = dict()
    component_vars: Dict[VarPowerFlowReferenceType, Var] = dict()
    in_vars: List[Var] = list()
    out_vars: List[Var] = list()
    algebraic_vars: List[Var] = list()
    algebraic_eqs: List[Expr] = list()
    state_vars: List[Var] = list()
    state_eqs: List[Expr] = list()
    diff_vars: List[Var] = list()
    phase_label: str

    if include_r or include_l or include_c:
        pass
    else:
        raise ValueError("Select at least one of R, L, or C for the EMT combined shunt")

    if include_l and include_c and (direct_l_value is None or direct_c_value is None):
        raise ValueError(
            "The EMT combined RLC block cannot split one reactive-power reference into both L and C branches without direct values"
        )
    else:
        pass

    if connection_type in {
        ShuntConnectionType.GroundedStar,
        ShuntConnectionType.NeutralStar,
        ShuntConnectionType.FloatingStar,
        ShuntConnectionType.Delta,
    }:
        pass
    else:
        raise ValueError("The EMT combined RLC implementation supports only star-connected or delta variants")

    if connection_type == ShuntConnectionType.Delta:
        return _get_delta_shunt_rlc_combo_emt_template(
            vf=vf,
            include_r=include_r,
            include_l=include_l,
            include_c=include_c,
            phA=phA,
            phB=phB,
            phC=phC,
            direct_r_value=direct_r_value,
            direct_l_value=direct_l_value,
            direct_c_value=direct_c_value,
            name=name,
        )
    else:
        pass

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.LoadDevice
    templ.name = name
    templ.block.name = name

    neutral_voltage_var: Var | None = None
    neutral_current_var: Var | None = None
    ground_current_var: Var | None = None
    ground_block: Block | None = None
    grounding_link_block: Block | None = None

    # A grounded star point belongs to the device and is clamped by the
    # grounding-link child. It is not a fourth public terminal. NeutralStar is
    # the only topology that exposes the neutral conductor to the network.
    if connection_type == ShuntConnectionType.NeutralStar:
        neutral_voltage_var = vf.add_var(name=f"v_N", reference=VarPowerFlowReferenceType.v_N)
        in_vars.append(neutral_voltage_var)
    elif connection_type in {ShuntConnectionType.GroundedStar, ShuntConnectionType.FloatingStar}:
        neutral_voltage_var = vf.add_var(name=f"v_N_internal")
        algebraic_vars.append(neutral_voltage_var)
    else:
        raise ValueError("The EMT combined RLC implementation supports only star-connected or delta variants")

    if connection_type == ShuntConnectionType.GroundedStar:
        grounding_link_template: EmtModelTemplate = get_grounding_link_emt_template(
            vf=vf,
            include_r=False,
            include_l=False,
            include_c=False,
            solid_connection=True,
            nested=True,
            name=name + "_grounding_link",
        )
        vf.add_connections(grounding_link_template.block.in_vars, [neutral_voltage_var])
        ground_current_var = grounding_link_template.block.out_vars[0]
        grounding_link_block = grounding_link_template.block
        templ.block.add(grounding_link_block)
    else:
        pass

    for phase_label in active_phases:
        voltage_var: Var = vf.add_var(
            name=f"v_{phase_label}",
            reference=_get_voltage_reference(phase_label),
        )
        phase_voltage_vars[phase_label] = voltage_var
        in_vars.append(voltage_var)
        if include_l and direct_l_value is None and connection_type == ShuntConnectionType.GroundedStar:
            derivative_var = vf.add_var(name=f"d_v_{phase_label}")
            phase_derivative_vars[phase_label] = derivative_var
            templ.block.event_dict[derivative_var] = vf.add_const(0.0)

    pf_vm_var: Var | None = None
    omega_base_var: Var | None = None
    if direct_r_value is None and include_r:
        pf_vm_var = vf.add_var("Vm_pf_" + name)
        templ.block.event_dict[pf_vm_var] = vf.add_const(1.0)
    else:
        pass

    if (direct_l_value is None and include_l) or (direct_c_value is None and include_c):
        if pf_vm_var is None:
            pf_vm_var = vf.add_var("Vm_pf_" + name)
            templ.block.event_dict[pf_vm_var] = vf.add_const(1.0)
        else:
            pass

        omega_base_var = vf.add_var("w_base_" + name)
        templ.block.api_obj_mapping[ParamPowerFlowReferenceType.omega_base] = omega_base_var
        templ.block.parameters[omega_base_var] = vf.add_const(None)
    else:
        pass

    if connection_type == ShuntConnectionType.GroundedStar and pf_vm_var is not None:
        for phase_label in active_phases:
            phase_vm_var = vf.add_var(f"Vm_pf_{phase_label}_{name}")
            phase_vm_vars[phase_label] = phase_vm_var
            templ.block.event_dict[phase_vm_var] = vf.add_const(1.0)

    for phase_label in active_phases:
        total_current_var: Var = vf.add_var(
            name=f"i_{phase_label}",
            reference=_get_current_reference(phase_label),
        )
        total_current_vars[phase_label] = total_current_var
        algebraic_vars.append(total_current_var)
        out_vars.append(total_current_var)

        voltage_drop: Expr = phase_voltage_vars[phase_label] - neutral_voltage_var
        phase_vm_var = phase_vm_vars.get(phase_label, pf_vm_var)
        phase_current_expr: Expr = total_current_var

        if include_r:
            resistance_var: Var = vf.add_var(f"R_{phase_label}")
            component_vars[RESISTANCE_REFERENCES[phase_label]] = resistance_var
            if direct_r_value is None:
                pl0_var: Var = vf.add_var(f"Pl0_{phase_label}")
                templ.block.api_obj_mapping[_get_pl0_reference(phase_label)] = pl0_var
                templ.block.parameters[pl0_var] = vf.add_const(None)
                if pf_vm_var is None:
                    raise ValueError("Missing power-flow voltage magnitude for EMT RLC resistor initialization")
                else:
                    pass
                # Pl0_* is one-third of total power on the system three-phase
                # Sbase.  Convert it to the conventional phase-current base.
                templ.block.event_dict[resistance_var] = _get_power_conversion_voltage_squared(vf, phase_vm_var) / (vf.add_const(3.0) * pl0_var)
            else:
                templ.block.event_dict[resistance_var] = vf.add_const(float(direct_r_value), name=resistance_var.name)

            phase_current_expr = phase_current_expr + voltage_drop / resistance_var
        else:
            pass

        if include_l:
            inductance_var: Var = vf.add_var(f"L_{phase_label}")
            component_vars[INDUCTANCE_REFERENCES[phase_label]] = inductance_var
            if direct_l_value is None:
                ql0_var: Var = vf.add_var(f"Ql0_{phase_label}")
                templ.block.api_obj_mapping[_get_ql0_reference(phase_label)] = ql0_var
                templ.block.parameters[ql0_var] = vf.add_const(None)
                if pf_vm_var is None or omega_base_var is None:
                    raise ValueError("Missing base variables for EMT RLC inductive initialization")
                else:
                    pass
                templ.block.event_dict[inductance_var] = _get_power_conversion_voltage_squared(vf, phase_vm_var) / (
                    vf.add_const(3.0) * ql0_var * omega_base_var)
            else:
                templ.block.event_dict[inductance_var] = vf.add_const(float(direct_l_value), name=inductance_var.name)

            inductive_current_var: Var = vf.add_var(f"iL_{phase_label}")
            inductive_diff_var: Var = vf.add_diff_var(name=f"d_iL_{phase_label}", base_var=inductive_current_var)
            state_vars.append(inductive_current_var)
            inductive_current_vars[phase_label] = inductive_current_var
            inductance_vars[phase_label] = inductance_var
            diff_vars.append(inductive_diff_var)
            templ.block.diff_init_eqs[inductive_diff_var] = -voltage_drop / inductance_var
            state_eqs.append(-voltage_drop / inductance_var)
            phase_current_expr = phase_current_expr - inductive_current_var
        else:
            pass

        if include_c:
            capacitance_var: Var = vf.add_var(f"C_{phase_label}")
            component_vars[CAPACITANCE_REFERENCES[phase_label]] = capacitance_var
            if direct_c_value is None:
                ql0_var = vf.add_var(f"Ql0_{phase_label}")
                templ.block.api_obj_mapping[_get_ql0_reference(phase_label)] = ql0_var
                templ.block.parameters[ql0_var] = vf.add_const(None)
                if pf_vm_var is None or omega_base_var is None:
                    raise ValueError("Missing base variables for EMT RLC capacitive initialization")
                else:
                    pass
                templ.block.event_dict[capacitance_var] = (
                    -vf.add_const(3.0) * ql0_var
                    / (_get_power_conversion_voltage_squared(vf, phase_vm_var) * omega_base_var))
            else:
                templ.block.event_dict[capacitance_var] = vf.add_const(float(direct_c_value), name=capacitance_var.name)

            capacitor_current_var: Var = vf.add_var(f"iC_{phase_label}")
            capacitor_voltage_var: Var = vf.add_var(f"vCap{phase_label}")
            capacitor_voltage_diff_var: Var = vf.add_diff_var(
                name=f"dvCap{phase_label}",
                base_var=capacitor_voltage_var,
            )
            algebraic_vars.append(capacitor_current_var)
            state_vars.append(capacitor_voltage_var)
            diff_vars.append(capacitor_voltage_diff_var)
            templ.block.init_eqs[capacitor_voltage_var] = voltage_drop
            templ.block.diff_init_eqs[capacitor_voltage_diff_var] = -capacitor_current_var / capacitance_var
            state_eqs.append(-capacitor_current_var / capacitance_var)
            algebraic_eqs.append(capacitor_voltage_var - voltage_drop)
            phase_current_expr = phase_current_expr - capacitor_current_var
        else:
            pass

        algebraic_eqs.append(phase_current_expr)

    if (
            include_l
            and set(active_phases) == {"A", "B", "C"}
            and omega_base_var is not None
            and connection_type != ShuntConnectionType.GroundedStar
    ):
        sqrt_three = vf.add_const(np.sqrt(3.0))
        rotating_voltage = {
            "A": phase_voltage_vars["C"] - phase_voltage_vars["B"],
            "B": phase_voltage_vars["A"] - phase_voltage_vars["C"],
            "C": phase_voltage_vars["B"] - phase_voltage_vars["A"],
        }
        for phase_label in active_phases:
            templ.block.init_eqs[inductive_current_vars[phase_label]] = (
                rotating_voltage[phase_label]
                / (sqrt_three * omega_base_var * inductance_vars[phase_label])
            )
    elif include_l:
        for phase_label in active_phases:
            if phase_label in phase_derivative_vars:
                templ.block.init_eqs[inductive_current_vars[phase_label]] = (
                    phase_derivative_vars[phase_label]
                    / (omega_base_var ** 2 * inductance_vars[phase_label])
                )
            else:
                templ.block.init_eqs[inductive_current_vars[phase_label]] = vf.add_const(0.0)

    # Close the star-point KCL according to the selected physical connection.
    # Only NeutralStar exchanges a neutral current with the bus; GroundedStar
    # uses the current supplied by its internal grounding link.
    if connection_type == ShuntConnectionType.FloatingStar:
        neutral_kcl: Expr = vf.add_const(0.0)
        for phase_label in active_phases:
            neutral_kcl = neutral_kcl + total_current_vars[phase_label]
        algebraic_eqs.append(neutral_kcl)
    elif connection_type == ShuntConnectionType.NeutralStar:
        neutral_current_var = vf.add_var(name=f"i_N", reference=VarPowerFlowReferenceType.i_N)
        algebraic_vars.append(neutral_current_var)
        out_vars.insert(0, neutral_current_var)

        # Initialize the external neutral from the same phase currents as its KCL.
        templ.block.init_eqs[neutral_current_var] = -sum(total_current_vars.values(), vf.add_const(0.0))

        neutral_kcl = neutral_current_var
        for phase_label in active_phases:
            neutral_kcl = neutral_kcl + total_current_vars[phase_label]

        algebraic_eqs.append(neutral_kcl)
    elif connection_type == ShuntConnectionType.GroundedStar:
        if ground_current_var is None:
            raise ValueError("Grounded-star EMT RLC block requires one internal ground subblock")
        else:
            pass

        neutral_kcl = ground_current_var
        for phase_label in active_phases:
            neutral_kcl = neutral_kcl + total_current_vars[phase_label]

        algebraic_eqs.append(neutral_kcl)
        if grounding_link_block is not None:
            grounding_link_block.init_eqs[ground_current_var] = -sum(total_current_vars.values(), vf.add_const(0.0))
            ground_block = grounding_link_block.children[0]
            ground_block.init_eqs[ground_block.out_vars[0]] = -ground_current_var
        else:
            pass
    else:
        raise ValueError("The EMT combined RLC implementation supports only star-connected or delta variants")

    templ.block.in_vars = in_vars
    templ.block.out_vars = out_vars
    templ.block.algebraic_vars = algebraic_vars
    templ.block.algebraic_eqs = algebraic_eqs
    templ.block.state_vars = state_vars
    templ.block.state_eqs = state_eqs
    templ.block.diff_vars = diff_vars
    templ.block.external_mapping = build_external_mapping(
        voltage_vars=phase_voltage_vars,
        current_vars=total_current_vars,
        neutral_voltage_var=neutral_voltage_var if connection_type == ShuntConnectionType.NeutralStar else None,
        neutral_current_var=neutral_current_var,
    )
    templ.block.external_mapping.update(component_vars)
    if pf_vm_var is not None:
        templ.block.external_mapping[VarPowerFlowReferenceType.VmSizing] = pf_vm_var
    for phase_label, derivative_var in phase_derivative_vars.items():
        templ.block.external_mapping[VarPowerFlowReferenceType[f"d_v_{phase_label}"]] = derivative_var
    for phase_label, phase_vm_var in phase_vm_vars.items():
        templ.block.external_mapping[VarPowerFlowReferenceType[f"Vm_{phase_label}"]] = phase_vm_var
    attach_combo_editor_diagram(
        root_block=templ.block,
        input_vars=in_vars,
        output_vars=out_vars,
        ground_block=ground_block,
        neutral_input_var=neutral_voltage_var if connection_type == ShuntConnectionType.NeutralStar else None,
        grounding_link_block=grounding_link_block,
    )
    return templ


def _add_parallel_impedance_branch(
    vf: VarFactory,
    block: Block,
    branch_name: str,
    branch_voltage: Var,
    branch_derivative: Var,
    resistance: Var | None,
    inductance: Var | None,
    capacitance: Var | None,
    omega: Var,
) -> Tuple[Expr, Expr]:
    """Add the parallel R/L/C equations of one impedance branch to a block.

    The branch draws ``v/R + iL + C dv/dt``. The inductor current is a state
    with ``diL/dt = v/L``. The capacitor uses a voltage state constrained to
    the branch voltage and an algebraic derivative ``w``, so its current
    ``C w`` stays well posed when a phase has ``C = 0``.

    :param vf: EMT variable factory.
    :param block: Block receiving the variables and equations.
    :param branch_name: Branch label used in the variable names.
    :param branch_voltage: Instantaneous branch voltage in pu.
    :param branch_derivative: Initial branch-voltage derivative in pu/s.
    :param resistance: Resistance variable, or ``None`` without resistor.
    :param inductance: Inductance variable, or ``None`` without inductor.
    :param capacitance: Capacitance variable, or ``None`` without capacitor.
    :param omega: Base angular frequency variable in rad/s.
    :return: Branch consumption current and its initial value expression.
    """
    consumption: Expr = vf.add_const(0.0)
    consumption_init: Expr = vf.add_const(0.0)

    if resistance is not None:
        # The resistor current is algebraic in the branch voltage at all times.
        consumption = consumption + branch_voltage / resistance
        consumption_init = consumption_init + branch_voltage / resistance
    else:
        pass

    if inductance is not None:
        # A sinusoidal branch voltage gives the inductor current -dv/dt/(w^2 L)
        # at t=0, so the state starts on its periodic orbit.
        inductor_current: Var = vf.add_var(f"iL_{branch_name}")
        inductor_derivative: Var = vf.add_diff_var(name=f"d_iL_{branch_name}", base_var=inductor_current)
        inductor_init: Expr = -branch_derivative / (omega * omega * inductance)
        block.state_vars.append(inductor_current)
        block.diff_vars.append(inductor_derivative)
        block.state_eqs.append(branch_voltage / inductance)
        block.init_eqs[inductor_current] = inductor_init
        block.diff_init_eqs[inductor_derivative] = branch_voltage / inductance
        consumption = consumption + inductor_current
        consumption_init = consumption_init + inductor_init
    else:
        pass

    if capacitance is not None:
        # The voltage state follows the branch voltage; its derivative w is the
        # capacitor current per unit capacitance.
        capacitor_voltage: Var = vf.add_var(f"vCap_{branch_name}")
        capacitor_derivative: Var = vf.add_diff_var(name=f"d_vCap_{branch_name}", base_var=capacitor_voltage)
        capacitor_slope: Var = vf.add_var(f"wCap_{branch_name}")
        block.state_vars.append(capacitor_voltage)
        block.diff_vars.append(capacitor_derivative)
        block.state_eqs.append(capacitor_slope)
        block.algebraic_vars.append(capacitor_slope)
        block.algebraic_eqs.append(capacitor_voltage - branch_voltage)
        block.init_eqs[capacitor_voltage] = branch_voltage
        block.init_eqs[capacitor_slope] = branch_derivative
        block.diff_init_eqs[capacitor_derivative] = branch_derivative
        consumption = consumption + capacitance * capacitor_slope
        consumption_init = consumption_init + capacitance * branch_derivative
    else:
        pass

    return consumption, consumption_init


def add_series_impedance_branch(
    vf: VarFactory,
    block: Block,
    branch_name: str,
    branch_voltage: Var,
    branch_derivative: Var,
    resistance: Var | None,
    inductance: Var | None,
    capacitance: Var | None,
    omega: Var,
    energized: Expr,
) -> Tuple[Expr, Expr]:
    """Add the series R-L-C equations of one impedance branch to a block.

    The branch current ``i`` satisfies ``v = R i + L di/dt + vC`` with
    ``dvC/dt = i/C``. With an inductor, ``i`` is a state whose derivative is
    the algebraic ``w``; ``L w`` keeps the law well posed when a phase has
    ``L = 0``. Without an inductor, ``i`` is algebraic. ``energized`` is one
    for a finite impedance and zero for a zero-power branch, which is an open
    circuit and therefore forces ``i = 0``.

    The initial state follows the periodic PF phasor. From ``v`` and
    ``dv/dt``, ``sqrt(2) V = dv/dt / w + j v`` and ``I = V / Z``; then
    ``i(0) = sqrt(2) Im I``, ``di/dt(0) = w sqrt(2) Re I`` and
    ``vC(0) = -sqrt(2) Re I / (w C)``.

    :param vf: EMT variable factory.
    :param block: Block receiving the variables and equations.
    :param branch_name: Branch label used in the variable names.
    :param branch_voltage: Instantaneous branch voltage in pu.
    :param branch_derivative: Initial branch-voltage derivative in pu/s.
    :param resistance: Resistance variable, or ``None`` without resistor.
    :param inductance: Inductance variable, or ``None`` without inductor.
    :param capacitance: Capacitance variable, or ``None`` without capacitor.
    :param omega: Base angular frequency variable in rad/s.
    :param energized: One for a finite branch impedance, zero for an open branch.
    :return: Branch consumption current and its initial value expression.
    """
    one: Expr = vf.add_const(1.0)
    resistance_expr: Expr = vf.add_const(0.0) if resistance is None else resistance
    reactance: Expr = vf.add_const(0.0)
    if inductance is not None:
        reactance = reactance + omega * inductance
    else:
        pass
    if capacitance is not None:
        reactance = reactance - one / (omega * capacitance)
    else:
        pass

    # Phasor of the branch current from the instantaneous voltage and its
    # derivative. The (1 - energized) term keeps the denominator finite for an
    # open branch, whose current is zero.
    voltage_real: Expr = branch_derivative / omega
    denominator: Expr = resistance_expr * resistance_expr + reactance * reactance + (one - energized)
    current_real: Expr = energized * (voltage_real * resistance_expr + branch_voltage * reactance) / denominator
    current_imag: Expr = energized * (branch_voltage * resistance_expr - voltage_real * reactance) / denominator

    series_current: Var = vf.add_var(f"iSer_{branch_name}")
    capacitor_voltage_expr: Expr = vf.add_const(0.0)
    if capacitance is not None:
        capacitor_voltage: Var = vf.add_var(f"vSerCap_{branch_name}")
        capacitor_derivative: Var = vf.add_diff_var(name=f"d_vSerCap_{branch_name}", base_var=capacitor_voltage)
        block.state_vars.append(capacitor_voltage)
        block.diff_vars.append(capacitor_derivative)
        block.state_eqs.append(series_current / capacitance)
        block.init_eqs[capacitor_voltage] = -current_real / (omega * capacitance)
        block.diff_init_eqs[capacitor_derivative] = current_imag / capacitance
        capacitor_voltage_expr = capacitor_voltage
    else:
        pass

    # Kirchhoff voltage law of the series path without the inductive term.
    voltage_law: Expr = (resistance_expr * series_current + capacitor_voltage_expr
                         - energized * branch_voltage + (one - energized) * series_current)

    if inductance is not None:
        series_derivative: Var = vf.add_diff_var(name=f"d_iSer_{branch_name}", base_var=series_current)
        series_slope: Var = vf.add_var(f"wSer_{branch_name}")
        block.state_vars.append(series_current)
        block.diff_vars.append(series_derivative)
        block.state_eqs.append(series_slope)
        block.algebraic_vars.append(series_slope)
        block.algebraic_eqs.append(inductance * series_slope + voltage_law)
        block.init_eqs[series_current] = current_imag
        block.init_eqs[series_slope] = omega * current_real
        block.diff_init_eqs[series_derivative] = omega * current_real
    else:
        block.algebraic_vars.append(series_current)
        block.algebraic_eqs.append(voltage_law)
        block.init_eqs[series_current] = current_imag

    return series_current, current_imag


def _add_damped_series_impedance_branch(
    vf: VarFactory,
    block: Block,
    branch_name: str,
    branch_voltage: Var,
    branch_derivative: Var,
    resistance: Var,
    inductance: Var,
    capacitance: Var,
    parallel_resistance: Var,
    omega: Var,
) -> Tuple[Expr, Expr]:
    """Add one capacitor in series with an R-L arm damped by a parallel resistance.

    This is the R-L-C-Rp layout of PowerFactory ElmShnt: ``Rp`` is in
    parallel with the series R-L part, and the capacitor is in series with
    both. The branch current ``i`` charges the capacitor, ``dvC/dt = i/C``;
    the arm current ``iRL`` follows ``L diRL/dt = v - vC - R iRL``; and
    ``i = iRL + (v - vC)/Rp``. The arm slope ``w`` is algebraic, so ``L w``
    keeps the law well posed.

    The initial state follows the periodic PF phasor, as for the series
    branch: ``sqrt(2) V = dv/dt / w + j v``, ``I = V/Z`` with
    ``Z = (R + j w L) || Rp - j/(w C)``, the capacitor phasor ``I/(j w C)``,
    the arm voltage ``Vm = V - VC`` and ``IRL = Vm/(R + j w L)``. Each
    instantaneous value is the imaginary part and its derivative ``w`` times
    the real part.

    :param vf: EMT variable factory.
    :param block: Block receiving the variables and equations.
    :param branch_name: Branch label used in the variable names.
    :param branch_voltage: Instantaneous branch voltage in pu.
    :param branch_derivative: Initial branch-voltage derivative in pu/s.
    :param resistance: Series resistance of the arm in pu.
    :param inductance: Inductance of the arm in pu/(rad/s).
    :param capacitance: Series capacitance in pu*s.
    :param parallel_resistance: Resistance in parallel with the arm in pu.
    :param omega: Base angular frequency variable in rad/s.
    :return: Branch consumption current and its initial value expression.
    """
    one: Expr = vf.add_const(1.0)
    arm_reactance: Expr = omega * inductance
    capacitor_reactance: Expr = one / (omega * capacitance)

    # Impedance of the arm in parallel with Rp, then in series with the capacitor.
    damped_sum: Expr = resistance + parallel_resistance
    damped_denominator: Expr = damped_sum * damped_sum + arm_reactance * arm_reactance
    total_resistance: Expr = (parallel_resistance * (resistance * damped_sum + arm_reactance * arm_reactance)
                              / damped_denominator)
    total_reactance: Expr = (parallel_resistance * parallel_resistance * arm_reactance / damped_denominator
                             - capacitor_reactance)

    # Phasors of the branch current, the capacitor voltage and the arm current.
    voltage_real: Expr = branch_derivative / omega
    denominator: Expr = total_resistance * total_resistance + total_reactance * total_reactance
    current_real: Expr = (voltage_real * total_resistance + branch_voltage * total_reactance) / denominator
    current_imag: Expr = (branch_voltage * total_resistance - voltage_real * total_reactance) / denominator
    capacitor_real: Expr = capacitor_reactance * current_imag
    capacitor_imag: Expr = -capacitor_reactance * current_real
    arm_voltage_real: Expr = voltage_real - capacitor_real
    arm_voltage_imag: Expr = branch_voltage - capacitor_imag
    arm_denominator: Expr = resistance * resistance + arm_reactance * arm_reactance
    arm_current_real: Expr = (arm_voltage_real * resistance + arm_voltage_imag * arm_reactance) / arm_denominator
    arm_current_imag: Expr = (arm_voltage_imag * resistance - arm_voltage_real * arm_reactance) / arm_denominator

    # Capacitor voltage state charged by the branch current.
    branch_current: Var = vf.add_var(f"iSer_{branch_name}")
    capacitor_voltage: Var = vf.add_var(f"vSerCap_{branch_name}")
    capacitor_derivative: Var = vf.add_diff_var(name=f"d_vSerCap_{branch_name}", base_var=capacitor_voltage)
    block.state_vars.append(capacitor_voltage)
    block.diff_vars.append(capacitor_derivative)
    block.state_eqs.append(branch_current / capacitance)
    block.init_eqs[capacitor_voltage] = capacitor_imag
    block.diff_init_eqs[capacitor_derivative] = current_imag / capacitance

    # Arm current state with its algebraic slope.
    arm_current: Var = vf.add_var(f"iArm_{branch_name}")
    arm_derivative: Var = vf.add_diff_var(name=f"d_iArm_{branch_name}", base_var=arm_current)
    arm_slope: Var = vf.add_var(f"wArm_{branch_name}")
    block.state_vars.append(arm_current)
    block.diff_vars.append(arm_derivative)
    block.state_eqs.append(arm_slope)
    block.algebraic_vars.append(arm_slope)
    block.algebraic_eqs.append(inductance * arm_slope + resistance * arm_current
                               + capacitor_voltage - branch_voltage)
    block.init_eqs[arm_current] = arm_current_imag
    block.init_eqs[arm_slope] = omega * arm_current_real
    block.diff_init_eqs[arm_derivative] = omega * arm_current_real

    # The branch current splits between the arm and the parallel resistance.
    block.algebraic_vars.append(branch_current)
    block.algebraic_eqs.append(branch_current - arm_current
                               - (branch_voltage - capacitor_voltage) / parallel_resistance)
    block.init_eqs[branch_current] = current_imag

    return branch_current, current_imag


def get_load_constant_impedance_emt_template(
    vf: VarFactory,
    phA: bool,
    phB: bool,
    phC: bool,
    connection_type: ShuntConnectionType,
    topology: RlcTopology,
    include_r: bool,
    inductive_phases: Tuple[bool, bool, bool],
    capacitive_phases: Tuple[bool, bool, bool],
    direct_r_value: float | None = None,
    direct_l_value: float | None = None,
    direct_c_value: float | None = None,
    name: str = "constant_impedance_emt",
    floating_star_pf_voltages: Tuple[complex, complex, complex, complex] | None = None,
    phase_admittances_pu: Tuple[complex, complex, complex] | None = None,
    direct_rp_value: float | None = None,
) -> EmtModelTemplate:
    """Build one series or parallel R/L/C impedance equivalent for any connection.

    Without direct values the components follow the Load P/Q per phase (or per
    delta branch ``A->AB``, ``B->BC``, ``C->CA``) at the PF voltage, as the
    built-in EMT load of PowerFactory ElmLod does:

    * parallel: ``R = V^2/(3 P)``, ``L = V^2/(3 Q w)`` for ``Q > 0`` and
      ``C = -3 Q/(w V^2)`` for ``Q < 0``;
    * series: ``Z = V^2/(3 conj(S))`` (ParaEMT), ``R = Re Z``, ``L = Im Z/w``
      for ``Im Z > 0`` and ``C = -1/(w Im Z)`` for ``Im Z < 0``.

    The factor 3 converts the per-phase power on the system base to the phase
    current base. The inductor and capacitor are selected per phase (or per
    delta branch, by its first phase), so a phase with ``Q <= 0`` never carries
    an inductive state whose inductance would vanish, and a phase with
    ``Q >= 0`` never carries a capacitor. The element kinds are therefore
    fixed when the block is built from the PF operating point, like the
    constant-impedance load of PowerFactory and ParaEMT; a later change of the
    Q sign is not followed during the run.

    The star connections reuse :func:`wrap_ground_referenced_load_emt_template`
    and Delta reuses :func:`wrap_delta_referenced_load_emt_template`. The delta
    branch voltage uses the balanced 120-degree relation
    ``|Vf - Vt|^2 = Vf^2 + Vt^2 + Vf Vt``. A floating star point starts at the
    solved PF3 neutral when supplied. Otherwise it starts from the phase-voltage
    mean, which is exact for equal phase admittances.

    A static shunt, or a Load sized by the EMT problem from its PF operating
    point, supplies ``phase_admittances_pu`` instead of P/Q: the
    admittance ``y = G + jB`` is the power consumed at 1 pu, so each branch
    uses ``P = G`` and ``Q = -B`` (B > 0 is capacitive) at the nominal branch
    voltage, ``V^2 = 1`` for a star and ``V^2 = 3`` for a delta branch (the
    three-phase PF stamps ``y/3`` between two phases). This gives ``Z = 1/(3 y)``
    or ``Z = 1/y`` independently of the PF voltage and of the phase spacing.

    :param vf: EMT variable factory.
    :param phA: Enable phase A.
    :param phB: Enable phase B.
    :param phC: Enable phase C.
    :param connection_type: Load connection.
    :param topology: Series or parallel arrangement.
    :param include_r: Include a resistor in every branch.
    :param inductive_phases: Include an inductor in the branch of phase A, B or C.
    :param capacitive_phases: Include a capacitor in the branch of phase A, B or C.
    :param direct_r_value: Optional direct resistance in pu.
    :param direct_l_value: Optional direct inductance in pu/(rad/s).
    :param direct_c_value: Optional direct capacitance in pu*s.
    :param name: Symbolic model name.
    :param floating_star_pf_voltages: Optional solved voltage phasors in NABC
        order, with the internal floating neutral as N, on the EMT voltage base.
    :param phase_admittances_pu: Optional admittance ``G + jB`` of the
        branch of phase A, B and C on the system base, fixed by the caller at
        this build; ``None`` sizes the branches from the Load P/Q references.
    :param direct_rp_value: Optional direct resistance in pu in parallel with
        the R-L part of a series R-L-C branch (the ElmShnt R-L-C-Rp layout).
    :return: Wrapped EMT template.
    :raises ValueError: For no component, mixed direct and P/Q sizing, a
        parallel resistance without a direct series R-L-C, or a delta load
        with fewer than two phases.
    """
    active_phases: List[str] = get_active_phases(phA=phA, phB=phB, phC=phC)
    phase_order: Tuple[str, str, str] = ("A", "B", "C")
    include_l: bool = inductive_phases[0] or inductive_phases[1] or inductive_phases[2]
    include_c: bool = capacitive_phases[0] or capacitive_phases[1] or capacitive_phases[2]

    if include_r or include_l or include_c:
        pass
    else:
        raise ValueError("Select at least one of R, L, or C for the EMT impedance equivalent")

    # Either every included component has a direct value or none has one.
    direct_count: int = 0
    included_count: int = 0
    direct_value: float | None
    included: bool
    for included, direct_value in ((include_r, direct_r_value), (include_l, direct_l_value),
                                   (include_c, direct_c_value)):
        if included:
            included_count += 1
            if direct_value is None:
                pass
            else:
                direct_count += 1
        else:
            pass

    if direct_count == 0:
        power_sized: bool = True
    elif direct_count == included_count:
        power_sized = False
    else:
        raise ValueError("The EMT impedance equivalent needs either all or none of its direct R/L/C values")

    # The damping resistance only exists across the R-L part of a series R-L-C.
    if direct_rp_value is None:
        pass
    elif (not power_sized and topology == RlcTopology.Series and include_r and include_l and include_c):
        pass
    else:
        raise ValueError("A parallel resistance needs a series R-L-C branch with direct values")

    # Branch geometry: one branch per active phase for star connections, one per
    # active phase pair for delta, labelled by its first phase as the delta
    # wrapper expects.
    branch_labels: List[str] = list()
    branch_names: List[str] = list()
    branch_ends: List[Tuple[str, str]] = list()
    branch_name: str
    phase_label: str
    if connection_type == ShuntConnectionType.Delta:
        branch_specs: List[tuple[str, str, str]] = get_delta_branch_specs(active_phases)
        if len(branch_specs) == 0:
            raise ValueError("Delta EMT impedance equivalents require at least two active phases")
        else:
            pass
        phase_from: str
        phase_to: str
        for branch_name, phase_from, phase_to in branch_specs:
            branch_labels.append(phase_from)
            branch_names.append(branch_name)
            branch_ends.append((phase_from, phase_to))
    else:
        for phase_label in active_phases:
            branch_labels.append(phase_label)
            branch_names.append(phase_label)
            branch_ends.append((phase_label, phase_label))

    core: EmtModelTemplate = EmtModelTemplate()
    core.tpe = DeviceType.LoadDevice
    core.name = name
    block: Block = Block()

    omega: Var = vf.add_var("w_base_" + name)
    block.parameters[omega] = vf.add_const(None)
    block.api_obj_mapping[ParamPowerFlowReferenceType.omega_base] = omega

    # PF sizing reads the per-phase operating voltage seeded by the EMT problem.
    # An admittance-sized shunt does not depend on the PF voltage magnitude.
    phase_vm_vars: Dict[str, Var] = dict()
    phase_vm_var: Var
    if power_sized and phase_admittances_pu is None:
        for phase_label in active_phases:
            phase_vm_var = vf.add_var(f"Vm_pf_{phase_label}_{name}")
            block.event_dict[phase_vm_var] = vf.add_const(1.0)
            phase_vm_vars[phase_label] = phase_vm_var
    else:
        pass

    voltage_vars: Dict[str, Var] = dict()
    derivative_vars: Dict[str, Var] = dict()
    current_vars: Dict[str, Var] = dict()
    component_vars: Dict[VarPowerFlowReferenceType, Var] = dict()
    power_epsilon: Expr = vf.add_const(1.0e-12)
    power_squared_epsilon: Expr = vf.add_const(1.0e-24)
    three: Expr = vf.add_const(3.0)
    zero: Expr = vf.add_const(0.0)
    branch_index: int
    label: str
    for branch_index, label in enumerate(branch_labels):
        branch_name = branch_names[branch_index]
        phase_position: int = phase_order.index(label)
        # The core terminals are internal: the wrapper owns the network
        # references, so a template-backed Load never exposes them twice.
        voltage_var: Var = vf.add_var(name=f"v_{label}")
        derivative_var: Var = vf.add_var(name=f"d_v_{label}")
        block.event_dict[derivative_var] = vf.add_const(0.0)
        current_var: Var = vf.add_var(name=f"i_{label}")
        voltage_vars[label] = voltage_var
        derivative_vars[label] = derivative_var
        current_vars[label] = current_var

        resistance_value: Expr
        inductance_value: Expr
        capacitance_value: Expr
        energized: Expr
        if power_sized:
            active_power: Expr
            reactive_power: Expr
            voltage_squared: Expr
            if phase_admittances_pu is not None:
                # Shunt: the branch admittance is its power at 1 pu, with the
                # capacitive-positive susceptance turned into consumed Q.
                branch_admittance: complex = complex(phase_admittances_pu[phase_position])
                active_power = vf.add_const(branch_admittance.real)
                reactive_power = vf.add_const(-branch_admittance.imag)
                if connection_type == ShuntConnectionType.Delta:
                    voltage_squared = vf.add_const(3.0)
                else:
                    voltage_squared = vf.add_const(1.0)
            else:
                # Squared branch voltage at the PF operating point.
                from_squared: Expr = _get_power_conversion_voltage_squared(
                    vf, phase_vm_vars[branch_ends[branch_index][0]])
                if connection_type == ShuntConnectionType.Delta:
                    to_squared: Expr = _get_power_conversion_voltage_squared(
                        vf, phase_vm_vars[branch_ends[branch_index][1]])
                    voltage_squared = from_squared + to_squared + sqrt(from_squared * to_squared)
                elif floating_star_pf_voltages is not None and connection_type == ShuntConnectionType.FloatingStar:
                    branch_voltage_pf: complex = (floating_star_pf_voltages[phase_position + 1]
                                                  - floating_star_pf_voltages[0])
                    voltage_squared = max(vf.add_const(abs(branch_voltage_pf) ** 2), power_epsilon)
                else:
                    voltage_squared = from_squared

                active_power_var: Var = vf.add_var(f"Pl0_{label}")
                reactive_power_var: Var = vf.add_var(f"Ql0_{label}")
                block.parameters[active_power_var] = vf.add_const(None)
                block.parameters[reactive_power_var] = vf.add_const(None)
                block.api_obj_mapping[_get_pl0_reference(label)] = active_power_var
                block.api_obj_mapping[_get_ql0_reference(label)] = reactive_power_var
                active_power = active_power_var
                reactive_power = reactive_power_var

            if topology == RlcTopology.Series:
                power_squared: Expr = active_power * active_power + reactive_power * reactive_power
                bounded_power_squared: Expr = max(power_squared, power_squared_epsilon)
                resistance_value = voltage_squared * active_power / (three * bounded_power_squared)
                inductance_value = (voltage_squared * max(reactive_power, zero)
                                    / (three * bounded_power_squared * omega))
                capacitance_value = (three * bounded_power_squared
                                     / (omega * voltage_squared * max(-reactive_power, power_epsilon)))
                energized = (power_squared > power_squared_epsilon).to_expression()
            else:
                resistance_value = voltage_squared / (three * max(active_power, power_epsilon))
                inductance_value = voltage_squared / (three * max(reactive_power, power_epsilon) * omega)
                capacitance_value = three * max(-reactive_power, zero) / (omega * voltage_squared)
                energized = vf.add_const(1.0)
        else:
            resistance_value = vf.add_const(0.0 if direct_r_value is None else float(direct_r_value))
            inductance_value = vf.add_const(0.0 if direct_l_value is None else float(direct_l_value))
            capacitance_value = vf.add_const(0.0 if direct_c_value is None else float(direct_c_value))
            energized = vf.add_const(1.0)

        # Declare only the components included in this branch as runtime
        # parameters so events and the EMT load diagnostics can address them by
        # their usual names.
        resistance_var: Var | None = None
        inductance_var: Var | None = None
        capacitance_var: Var | None = None
        if include_r:
            resistance_var = vf.add_var(f"R_{branch_name}")
            block.event_dict[resistance_var] = resistance_value
            component_vars[RESISTANCE_REFERENCES[label]] = resistance_var
        else:
            pass
        if inductive_phases[phase_position]:
            inductance_var = vf.add_var(f"L_{branch_name}")
            block.event_dict[inductance_var] = inductance_value
            component_vars[INDUCTANCE_REFERENCES[label]] = inductance_var
        else:
            pass
        if capacitive_phases[phase_position]:
            capacitance_var = vf.add_var(f"C_{branch_name}")
            block.event_dict[capacitance_var] = capacitance_value
            component_vars[CAPACITANCE_REFERENCES[label]] = capacitance_var
        else:
            pass

        parallel_resistance_var: Var | None = None
        if direct_rp_value is not None:
            parallel_resistance_var = vf.add_var(f"Rp_{branch_name}")
            block.event_dict[parallel_resistance_var] = vf.add_const(float(direct_rp_value))
        else:
            pass

        consumption: Expr
        consumption_init: Expr
        if (parallel_resistance_var is not None and resistance_var is not None and inductance_var is not None
                and capacitance_var is not None):
            consumption, consumption_init = _add_damped_series_impedance_branch(
                vf=vf, block=block, branch_name=branch_name, branch_voltage=voltage_var,
                branch_derivative=derivative_var, resistance=resistance_var, inductance=inductance_var,
                capacitance=capacitance_var, parallel_resistance=parallel_resistance_var, omega=omega,
            )
        elif topology == RlcTopology.Series:
            consumption, consumption_init = add_series_impedance_branch(
                vf=vf, block=block, branch_name=branch_name, branch_voltage=voltage_var,
                branch_derivative=derivative_var, resistance=resistance_var, inductance=inductance_var,
                capacitance=capacitance_var, omega=omega, energized=energized,
            )
        else:
            consumption, consumption_init = _add_parallel_impedance_branch(
                vf=vf, block=block, branch_name=branch_name, branch_voltage=voltage_var,
                branch_derivative=derivative_var, resistance=resistance_var, inductance=inductance_var,
                capacitance=capacitance_var, omega=omega,
            )

        # The published current is an injection, the opposite of consumption.
        block.algebraic_vars.append(current_var)
        block.algebraic_eqs.append(current_var + consumption)
        block.init_eqs[current_var] = -consumption_init

    block.in_vars = list(voltage_vars[label] for label in branch_labels)
    block.out_vars = list(current_vars[label] for label in branch_labels)
    block.external_mapping = build_external_mapping(
        voltage_vars=voltage_vars,
        current_vars=current_vars,
        voltage_derivative_vars=derivative_vars,
    )
    block.external_mapping.update(component_vars)
    for phase_label, phase_vm_var in phase_vm_vars.items():
        block.external_mapping[VarPowerFlowReferenceType[f"Vm_{phase_label}"]] = phase_vm_var
    core.block = block

    # The shared wrappers add the neutral, grounding or delta topology.
    wrapped: EmtModelTemplate
    if connection_type == ShuntConnectionType.Delta:
        wrapped = wrap_delta_referenced_load_emt_template(
            vf=vf, core_template=core, active_phases=active_phases, name=name)
    else:
        wrapped = wrap_ground_referenced_load_emt_template(
            vf=vf, core_template=core, active_phases=active_phases, connection_type=connection_type, name=name)

    if connection_type == ShuntConnectionType.FloatingStar:
        # Anchor the internal neutral and the branch state derivatives to the
        # same operating point used to size the branch impedances.
        neutral_init: Expr
        terminal_var: Var
        if floating_star_pf_voltages is not None:
            neutral_pf: complex = floating_star_pf_voltages[0]
            peak_factor: float = np.sqrt(2.0)
            neutral_init = vf.add_const(peak_factor * neutral_pf.imag)
            for phase_label in active_phases:
                child_derivative: Var = derivative_vars[phase_label]
                block.event_dict[child_derivative] = (
                    block.event_dict[child_derivative] - vf.add_const(peak_factor * neutral_pf.real) * omega
                )
        else:
            # Without PF3 the phase mean is exact for equal branch admittances.
            neutral_init = vf.add_const(0.0)
            for terminal_var in wrapped.block.in_vars:
                neutral_init = neutral_init + terminal_var
            neutral_init = neutral_init / vf.add_const(float(len(wrapped.block.in_vars)))
        wrapper_var: Var
        for wrapper_var in wrapped.block.algebraic_vars:
            if wrapper_var.name == "v_N_internal":
                wrapped.block.init_eqs[wrapper_var] = neutral_init
            else:
                pass
        drop_index: int
        for drop_index, terminal_var in enumerate(wrapped.block.in_vars):
            wrapped.block.init_eqs[block.in_vars[drop_index]] = terminal_var - neutral_init
    else:
        pass

    return wrapped
