# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Parser registration and UID wiring without DGS-aware template constructors."""

from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import build_dynamic_connection_map

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import DgsVariableCategory
from VeraGridEngine.IO.dgs.parser.bindings.dgs_variable_bindings import DgsBindingDiagnostic, DgsBindingIssue, DgsVariableBinding, DgsVariableBindings
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import DgsDirectRootBuildResult, DgsGraphicalIndexes, DgsRootBlockResult, build_dgs_graphical_indexes, build_dgs_root_block_from_circuit, build_direct_root_elmcomp_block, parse_dgs_block_definitions_from_circuit
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import DynamicModelImport, _DgsRmsMeasurementConnection, _DgsRmsMeasurementSpec


from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate


import VeraGridEngine.IO.dgs.devices as dgs_dev


from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsPhysicalMeterKind, VarPowerFlowReferenceType


from VeraGridEngine.Templates.Functions.mathematical_functions.gain.typ_179__multiply_k import (
    build_typ_179__multiply_k_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_block_across_factories
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from tests.FileFormats.PowerFactory.dgs_synthetic_sources import nested_source, source_with_empty_slots


def _build(source: DgsCircuit) -> DgsDirectRootBuildResult:
    """Use the production direct-root path, including normal source-map creation.

    :param source: Complete source fixture.
    :return: Constructed model and transient correspondence.
    """
    root: DgsRootBlockResult = build_dgs_root_block_from_circuit(
        source, parse_dgs_block_definitions_from_circuit(source), source.elmcomps[0].loc_name,
        root_dgs_id=source.elmcomps[0].ID)
    return build_direct_root_elmcomp_block(source, root)


def test_direct_parser_records_groups_roles_and_definitive_variables() -> None:
    """Formula ports retain their exact DGS group after slot input internalization.

    :return: None.
    """
    result: DgsDirectRootBuildResult = _build(source_with_empty_slots())
    context: DgsVariableBindings | None = result.variable_bindings
    assert context is not None
    source_block: Block = result.child_block_by_slot_id['source_slot']
    target_block: Block = result.child_block_by_slot_id['target_slot']
    outputs: list[DgsVariableBinding] = list(binding for index, binding in context.bindings.items()
        if context.connection_map.variables[index].instance_path == ('root', 'source_instance')
        and binding.role == DgsVariableCategory.OUTPUT)
    inputs: list[DgsVariableBinding] = list(binding for index, binding in context.bindings.items()
        if context.connection_map.variables[index].instance_path == ('root', 'target_instance')
        and context.connection_map.variables[index].name == 'signal')
    assert len(outputs) == len(inputs) == 1
    assert outputs[0].group_index == inputs[0].group_index
    assert outputs[0].variable is source_block.out_vars[0]
    assert inputs[0].variable is target_block.in_vars[0]
    assert inputs[0].variable.uid == outputs[0].variable.uid
    assert inputs[0].role == DgsVariableCategory.INPUT
    assert not context.validate(('root',))


def test_nested_instances_bind_separate_states_and_final_owners() -> None:
    """Repeated definitions keep separate runtime registrations along their instance paths.

    :return: None.
    """
    source: DgsCircuit = nested_source()
    definition: dgs_dev.BlkDef = next(item for item in source.blkdefs if item.ID == 'gain')
    definition.states = list(('x',))
    definition.equations_raw = list(('x.=g*v', 'z=x', 'inc(x)=0'))
    result: DgsDirectRootBuildResult = _build(source)
    context: DgsVariableBindings | None = result.variable_bindings
    assert context is not None
    states: list[DgsVariableBinding] = list(binding for binding in context.bindings.values()
        if binding.role == DgsVariableCategory.STATE)
    assert len(states) == 2
    assert states[0].group_index != states[1].group_index
    assert states[0].variable.uid != states[1].variable.uid
    assert all(any(binding.variable is variable for variable in binding.owner.state_vars) for binding in states)
    assert all(binding.owner in result.root_block.get_all_blocks() for binding in context.bindings.values())
    assert len(context.auxiliary_variables) >= 2


def test_source_map_connections_use_factory_direction_without_legacy_wiring() -> None:
    """The context connects newly created target Vars to a source before any Block.connect.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    factory: VarFactory = VarFactory()
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), factory)
    output: Var = Var('output')
    incoming: Var = Var('incoming')
    source_owner: Block = Block(out_vars=list((output,)))
    target_owner: Block = Block(in_vars=list((incoming,)), init_eqs=dict({incoming: Const(3)}))
    original_source_uid: int = output.uid
    context.register(('root', 'source_instance'), DgsVariableCategory.OUTPUT, 0, output, source_owner)
    context.register(('root', 'target_instance'), DgsVariableCategory.INPUT, 1, incoming, target_owner)
    context.apply_connections(('root',))
    assert output.uid == original_source_uid
    assert incoming.uid == original_source_uid
    assert factory.get_vars_dict()[incoming.non_mutable_uid] is incoming
    assert target_owner.init_eqs[incoming].value == 3
    context.apply_connections(('root',))
    assert incoming.uid == original_source_uid
    assert not context.validate(('root',))


def test_prebuilt_template_registration_touches_only_its_public_ports() -> None:
    """A normal catalog constructor has no knowledge of DGS or its bindings.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
    definition.ID = 'gain'
    definition.inputs = list(('yi',))
    definition.outputs = list(('yo',))
    definition.params = list(('K',))
    source.blkdefs.append(definition)
    instance: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    instance.ID = 'instance'
    instance.typ_id = 'gain'
    source.elmdsls.append(instance)
    factory: VarFactory = VarFactory()
    template: EmtModelTemplate = build_typ_179__multiply_k_template(factory)
    parameter_uids: tuple[int, ...] = tuple(variable.uid for variable in template.block.event_dict)
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), factory)
    context.register_interface(('instance',), template.block)
    context.apply_connections(('instance',))
    assert len(context.bindings) == 2
    assert set(binding.role for binding in context.bindings.values()) == set((DgsVariableCategory.INPUT, DgsVariableCategory.OUTPUT))
    assert not context.auxiliary_variables
    assert tuple(variable.uid for variable in template.block.event_dict) == parameter_uids
    assert not context.diagnostics


def test_missing_endpoints_remain_diagnostics_instead_of_fabricated_variables() -> None:
    """An incomplete correspondence cannot silently invent a consumer or its UID.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), VarFactory())
    variable: Var = Var('output')
    owner: Block = Block(out_vars=list((variable,)))
    context.register(('root', 'source_instance'), DgsVariableCategory.OUTPUT, 0, variable, owner)
    original_uid: int = variable.uid
    context.apply_connections(('root',))
    diagnostics: tuple[DgsBindingDiagnostic, ...] = context.validate(('root',))
    assert any(diagnostic.issue == DgsBindingIssue.MISSING_ENDPOINT for diagnostic in diagnostics)
    assert len(context.bindings) == 1
    assert variable.uid == original_uid
    assert context.validate(('root',)) == diagnostics


def test_auxiliary_helpers_have_owner_and_no_invented_source_group() -> None:
    """Extra implementation symbols remain local to the block that creates them.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), VarFactory())
    helper: Var = Var('helper')
    owner: Block = Block(algebraic_vars=list((helper,)))
    context.register_symbols(('root', 'source_instance'), owner, dict({'helper': helper}))
    assert context.auxiliary_variables[helper.non_mutable_uid].owner is owner
    assert context.auxiliary_variables[helper.non_mutable_uid].instance_path == ('root', 'source_instance')
    assert not context.bindings


def test_repeated_materialization_shares_source_map_but_not_runtime_bindings() -> None:
    """Import-local cached source identities never cache live template variables.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    indexes: DgsGraphicalIndexes = build_dgs_graphical_indexes(source)
    first_root: DgsRootBlockResult = build_dgs_root_block_from_circuit(
        source, parse_dgs_block_definitions_from_circuit(source), source.elmcomps[0].loc_name)
    first: DgsDirectRootBuildResult = build_direct_root_elmcomp_block(source, first_root, indexes)
    second_root: DgsRootBlockResult = build_dgs_root_block_from_circuit(
        source, parse_dgs_block_definitions_from_circuit(source), source.elmcomps[0].loc_name)
    second: DgsDirectRootBuildResult = build_direct_root_elmcomp_block(source, second_root, indexes)
    assert first.variable_bindings is not None and second.variable_bindings is not None
    assert first.variable_bindings is not second.variable_bindings
    assert first.variable_bindings.connection_map is second.variable_bindings.connection_map is indexes.connection_map
    assert first.child_block_by_slot_id['source_slot'].out_vars[0].uid != second.child_block_by_slot_id['source_slot'].out_vars[0].uid


def test_prebuilt_internal_factory_edges_propagate_without_registering_internals() -> None:
    """Existing template connections keep working when the parser connects its input.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    factory: VarFactory = VarFactory()
    output: Var = factory.add_var('output')
    input_var: Var = factory.add_var('input')
    private_alias: Var = factory.add_var('private_alias')
    factory.add_connection(var_to_subs=private_alias, incoming_var=input_var)
    block: Block = Block(in_vars=list((input_var,)), algebraic_vars=list((private_alias,)))
    producer: Block = Block(out_vars=list((output,)))
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), factory)
    context.register(('root', 'source_instance'), DgsVariableCategory.OUTPUT, 0, output, producer)
    context.register(('root', 'target_instance'), DgsVariableCategory.INPUT, 1, input_var, block)
    context.apply_connections(('root',))
    assert private_alias.uid == input_var.uid == output.uid
    assert len(context.bindings) == 2
    assert all(binding.variable is not private_alias for binding in context.bindings.values())
    assert not context.auxiliary_variables


def test_late_interface_registration_clears_resolved_missing_endpoint_diagnostics() -> None:
    """A physical interface registered after controls resolves the earlier diagnostic.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), VarFactory())
    assert context.validate(('root',))
    output: Var = Var('out')
    input_var: Var = Var('in')
    producer: Block = Block(out_vars=list((output,)))
    consumer: Block = Block(in_vars=list((input_var,)))
    context.register(('root', 'source_instance'), DgsVariableCategory.OUTPUT, 0, output, producer)
    context.register(('root', 'target_instance'), DgsVariableCategory.INPUT, 1, input_var, consumer)
    context.apply_connections(('root',))
    assert not context.validate(('root',))


def test_native_measurement_registers_its_actual_output_after_controller_assembly() -> None:
    """Late-created meter ports replace missing source endpoints in the same map.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    source.blkdefs[0].internals = list(('different_public_alias',))
    source.elmdsls[:] = list(instance for instance in source.elmdsls if instance.ID != 'source_instance')
    meter: dgs_dev.StaVmea = dgs_dev.StaVmea()
    meter.ID = 'source_instance'
    source.stavmeas.append(meter)
    source.blkslots[0].filtmod = 'StaVmea'
    source.blkslots[0].outputs = list(('u',))
    result: DgsDirectRootBuildResult = _build(source)
    context: DgsVariableBindings | None = result.variable_bindings
    assert context is not None
    assert any(issue.issue == DgsBindingIssue.MISSING_ENDPOINT for issue in context.diagnostics)
    target: Var = result.child_block_by_slot_id['target_slot'].in_vars[0]
    target.ref = VarPowerFlowReferenceType.Vm
    spec: _DgsRmsMeasurementSpec = _DgsRmsMeasurementSpec(
        meter.ID, 'Native voltage', RmsPhysicalMeterKind.VOLTAGE, meter,
        list((_DgsRmsMeasurementConnection('u', target),)), False)
    importer: DynamicModelImport = DynamicModelImport(source, MultiCircuit(), DynamicSimulationMode.RMS, Logger())
    importer._materialize_native_dgs_rms_measurements(
        result.root_block, list((spec,)), dict(), VarFactory(), variable_bindings=context)
    context.apply_connections(('root',))
    assert not context.validate(('root',)), tuple((item.issue, item.message) for item in context.diagnostics)
    meter_bindings: list[DgsVariableBinding] = list(binding for index, binding in context.bindings.items()
        if context.connection_map.variables[index].instance_path == ('root', meter.ID))
    assert len(meter_bindings) == 1
    assert meter_bindings[0].role == DgsVariableCategory.OUTPUT
    assert meter_bindings[0].variable is target
    assert meter_bindings[0].owner.name == 'Native voltage'
    assert not result.root_block.algebraic_vars


def test_runtime_identity_shared_outside_source_groups_is_diagnosed() -> None:
    """Existing implicit wiring must not silently redefine the source groups.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    context: DgsVariableBindings = DgsVariableBindings(build_dynamic_connection_map(source), VarFactory())
    variable: Var = Var('shared')
    owner: Block = Block(in_vars=list((variable,)))
    context.register(('root', 'target_instance'), DgsVariableCategory.INPUT, 0, variable, owner)
    context.register(('root', 'target_instance'), DgsVariableCategory.INPUT, 1, variable, owner)
    assert any(diagnostic.issue == DgsBindingIssue.GROUP_MISMATCH for diagnostic in context.validate(('root',)))


def test_empty_optional_slot_uses_exported_held_default_after_duplication() -> None:
    """An absent producer must not let a free unknown absorb a controller input.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    source.blkdefs[0].internals = list(('different_public_alias',))
    source.elmdsls[:] = list(instance for instance in source.elmdsls if instance.ID != 'source_instance')
    source.elmcomps[0].pelm[0] = None
    source.blkslots[0].filtmod = '*'
    source.blkslots[0].outputs = list(('out',))
    result: DgsDirectRootBuildResult = _build(source)
    target: Block = result.child_block_by_slot_id['target_slot']
    # Both explicitly initialized inputs are held, including the nonzero
    # signal default behind the cable from the absent optional slot.
    assert not target.in_vars
    assert not result.root_block.algebraic_vars
    assert sorted(expression.eval_uid(dict()) for expression in target.event_dict.values()) == [5., 6.]
    assert result.variable_bindings is not None
    target_factory: VarFactory = VarFactory()
    copied: Block = duplicate_block_across_factories(
        result.root_block, result.variable_bindings.factory, target_factory)
    copied_target: Block = next(child for child in copied.children if child.name == target.name)
    assert not copied.algebraic_vars
    assert not copied_target.in_vars
    assert sorted(expression.eval_uid(dict()) for expression in copied_target.event_dict.values()) == [5., 6.]
    held_values: dict[int, float] = dict((variable.uid, expression.eval_uid(dict()))
                                      for variable, expression in copied_target.event_dict.items())
    output_variable: Var = copied_target.out_vars[0]
    held_values[output_variable.uid] = 11.
    assert copied_target.algebraic_eqs[0].eval_uid(held_values) == 0.



def test_frame_signal_with_real_producer_uses_its_executable_variable() -> None:
    """An actual output owns the frame alias; the frame must not supply a replacement source.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    source.blkdefs[0].internals = list(('different_public_alias',))
    result: DgsDirectRootBuildResult = _build(source)
    producer: Block = result.child_block_by_slot_id['source_slot']
    consumer: Block = result.child_block_by_slot_id['target_slot']
    assert not result.root_block.algebraic_vars
    assert consumer.in_vars[0] is producer.out_vars[0]
    assert result.variable_bindings is not None
    source_bindings: list[DgsVariableBinding] = list(binding for index, binding in result.variable_bindings.bindings.items()
        if result.variable_bindings.connection_map.variables[index].instance_path == ('root',)
        and result.variable_bindings.connection_map.variables[index].name == 'different_public_alias')
    assert len(source_bindings) == 1
    assert source_bindings[0].variable.uid == producer.out_vars[0].uid


def test_cached_source_plan_is_authoritative_during_direct_construction() -> None:
    """Construction must consume the plan without resolving raw cables again.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    indexes: DgsGraphicalIndexes = build_dgs_graphical_indexes(source)
    indexes.connection_map = build_dynamic_connection_map(source)
    root: DgsRootBlockResult = build_dgs_root_block_from_circuit(
        source, parse_dgs_block_definitions_from_circuit(source), 'Example', root_dgs_id='root')
    # Retain the validated snapshot while removing raw evidence. Both wiring
    # and the decision to retain the target's public input must use the plan.
    source.blksigs.clear()
    result: DgsDirectRootBuildResult = build_direct_root_elmcomp_block(source, root, indexes)
    producer: Block = result.child_block_by_slot_id['source_slot']
    consumer: Block = result.child_block_by_slot_id['target_slot']
    assert consumer.in_vars[0] is producer.out_vars[0]
    assert result.variable_bindings is not None
    assert result.variable_bindings.connection_map is indexes.connection_map
    assert any(variable.name == 'held' for variable in consumer.event_dict)
    assert not result.variable_bindings.validate(('root',))


def test_slot_aliases_follow_the_registered_physical_implementation() -> None:
    """Replacing a native port shell must refresh all virtual slot bindings.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    source.blkslots[0].outputs = list(('out',))
    result: DgsDirectRootBuildResult = _build(source)
    assert result.variable_bindings is not None
    bindings: DgsVariableBindings = result.variable_bindings
    physical_output: Var = Var('out')
    physical: Block = Block(out_vars=list((physical_output,)), algebraic_vars=list((physical_output,)),
                            algebraic_eqs=list((physical_output - Const(3.0),)))
    bindings.register_named_interface(('root', 'source_instance'), physical, dict((('out', physical_output),)))
    bindings.register_slot_aliases(('root',))
    assert any(binding.owner is physical and binding.variable is physical_output
               for index, binding in bindings.bindings.items()
               if bindings.connection_map.variables[index].instance_path == ('root', 'source_slot'))
    bindings.apply_connections(('root',))
    consumer: Block = result.child_block_by_slot_id['target_slot']
    assert consumer.in_vars[0] is physical_output
