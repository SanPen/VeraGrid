# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Source-only identity reconstruction, independent of symbolic blocks and UID mutation."""

from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import build_dynamic_connection_map

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import DgsConnectionIssue, DgsDynamicConnectionGroup, DgsDynamicConnectionMap, DgsDynamicRelation, DgsRelationKind, DgsVariableCategory



from tests.FileFormats.PowerFactory.dgs_synthetic_sources import source_with_empty_slots

import VeraGridEngine.IO.dgs.devices as dgs_dev


def _definition(identifier: str, inputs: tuple[str, ...] = tuple(),
                outputs: tuple[str, ...] = tuple()) -> dgs_dev.BlkDef:
    """Declare a small source interface.

    :param identifier: Definition FID.
    :param inputs: Input declarations.
    :param outputs: Output declarations.
    :return: Source definition.
    """
    definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
    definition.ID = identifier
    definition.inputs = list(inputs)
    definition.outputs = list(outputs)
    return definition


def _reference(identifier: str, definition: str, owner: str) -> dgs_dev.BlkRef:
    """Declare an explicitly scoped macro instance.

    :param identifier: Reference FID.
    :param definition: Child definition.
    :param owner: Enclosing definition.
    :return: Source reference.
    """
    reference: dgs_dev.BlkRef = dgs_dev.BlkRef()
    reference.ID = identifier
    reference.typ_id = definition
    reference.fold_id = owner
    return reference


def _wire(identifier: str, source: str, target: str, owner: str,
          source_code: int = 2, target_code: int = 1) -> dgs_dev.BlkSig:
    """Declare one scalar wire with category-local port zero.

    :param identifier: Wire FID.
    :param source: Source node.
    :param target: Destination node.
    :param owner: Owning definition.
    :param source_code: Source connector category.
    :param target_code: Destination connector category.
    :return: Source wire.
    """
    cable: dgs_dev.BlkSig = dgs_dev.BlkSig()
    cable.ID = identifier
    cable.pnodfrom = source
    cable.pnodto = target
    cable.iconfrom = source_code
    cable.iconto = target_code
    cable.fold_id = owner
    return cable


def _index(result: DgsDynamicConnectionMap, path: tuple[str, ...], name: str) -> int:
    """Locate an exact source declaration for assertions.

    :param result: Inspection snapshot.
    :param path: Concrete expansion.
    :param name: Local variable name.
    :return: Its unique scalar index.
    """
    matches: list[int] = list(index for index, variable in enumerate(result.variables)
                              if variable.instance_path == path and variable.name == name)
    assert len(matches) == 1
    return matches[0]


def test_transitive_wires_do_not_merge_math_dependencies() -> None:
    """A cable chain shares identity while y=K*x retains independent variables.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    root: dgs_dev.BlkDef = _definition('root', ('u',), ('v',))
    child: dgs_dev.BlkDef = _definition('gain', ('x',), ('y',))
    child.params = ['K']
    child.equations_raw = ['y=K*x']
    source.blkdefs.extend((root, child))
    source.blkrefs.append(_reference('gain1', 'gain', 'root'))
    source.blksigs.extend((_wire('in', 'root', 'gain1', 'root', 1, 1),
                           _wire('out', 'gain1', 'root', 'root', 2, 2)))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    u: int = _index(result, ('root',), 'u')
    x: int = _index(result, ('root', 'gain1'), 'x')
    y: int = _index(result, ('root', 'gain1'), 'y')
    v: int = _index(result, ('root',), 'v')
    assert result.group_by_variable[u] == result.group_by_variable[x]
    assert result.group_by_variable[y] == result.group_by_variable[v]
    assert result.group_by_variable[x] != result.group_by_variable[y]
    incoming: DgsDynamicRelation = next(relation for relation in result.relations if relation.source_ids == ('in',))
    outgoing: DgsDynamicRelation = next(relation for relation in result.relations if relation.source_ids == ('out',))
    assert (incoming.source, incoming.target) == (u, x)
    assert (outgoing.source, outgoing.target) == (y, v)
    assert result.group_details[result.group_by_variable[u]].input_variables == (u, x)
    assert result.group_details[result.group_by_variable[y]].output_variables == (v, y)
    assert all(relation.source is None and relation.target is None
               for relation in result.relations if relation.kind == DgsRelationKind.DEPENDENCY)
    assert len([relation for relation in result.relations if relation.kind == DgsRelationKind.DEPENDENCY]) == 2
    assert not result.diagnostics
    assert source.blksigs[0].pnodfrom == 'root'


def test_two_macro_instances_have_independent_states_and_aliases() -> None:
    """Reused definitions do not share state merely because their names match.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    root: dgs_dev.BlkDef = _definition('root')
    root.states = ['a', 'b']
    root.internals = ['first', 'second']
    child: dgs_dev.BlkDef = _definition('integrator')
    child.states = ['x']
    child.internals = ['z']
    child.equations_raw = ['x.=z']
    source.blkdefs.extend((root, child))
    first: dgs_dev.BlkRef = _reference('one', 'integrator', 'root')
    second: dgs_dev.BlkRef = _reference('two', 'integrator', 'root')
    first.states = ['a']
    first.internals = ['first']
    second.states = ['b']
    second.internals = ['second']
    source.blkrefs.extend((first, second))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    a: int = _index(result, ('root',), 'a')
    b: int = _index(result, ('root',), 'b')
    x1: int = _index(result, ('root', 'one'), 'x')
    x2: int = _index(result, ('root', 'two'), 'x')
    assert result.group_by_variable[a] == result.group_by_variable[x1]
    assert result.group_by_variable[b] == result.group_by_variable[x2]
    assert result.group_by_variable[x1] != result.group_by_variable[x2]
    assert not result.diagnostics
    assert result.variables[x1].category == DgsVariableCategory.STATE
    group: DgsDynamicConnectionGroup = result.group_details[result.group_by_variable[x1]]
    assert group.members == result.groups[result.group_by_variable[x1]]
    assert not group.connection_indices
    assert group.alias_indices
    assert all(result.relations[index].source is None and result.relations[index].target is None
               for index in group.alias_indices)


def test_scoped_from_goto_does_not_select_homonymous_foreign_producer() -> None:
    """Only the writer belonging to the current macro supplies a routed signal.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('root', outputs=('out',)),
                           _definition('producer', outputs=('value',)), _definition('foreign')))
    source.blkrefs.append(_reference('p', 'producer', 'root'))
    source.blkrefs.append(_reference('q', 'producer', 'foreign'))
    reader: dgs_dev.BlkFrom = dgs_dev.BlkFrom()
    reader.ID = 'reader'
    reader.fold_id = 'root'
    reader.signals = ['tag']
    source.blkfroms.append(reader)
    owner: str
    identifier: str
    for owner, identifier in (('root', 'writer'), ('foreign', 'foreign_writer')):
        writer: dgs_dev.BlkGoto = dgs_dev.BlkGoto()
        writer.ID = identifier
        writer.fold_id = owner
        writer.signals = ['tag']
        source.blkgotos.append(writer)
        source.blksigs.append(_wire(identifier + '_in', 'p' if owner == 'root' else 'q', identifier, owner))
    source.blksigs.append(_wire('route', 'reader', 'root', 'root', 0, 2))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    out: int = _index(result, ('root',), 'out')
    value: int = _index(result, ('root', 'p'), 'value')
    assert result.group_by_variable[out] == result.group_by_variable[value]
    assert any(relation.kind == DgsRelationKind.ROUTE and 'route' in relation.source_ids
               for relation in result.relations)
    route: DgsDynamicRelation = next(relation for relation in result.relations if relation.kind == DgsRelationKind.ROUTE)
    assert (route.source, route.target) == (value, out)


def test_ambiguous_route_is_diagnosed_without_joining_output() -> None:
    """Two valid writers never resolve by source order or nearest name.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('root', outputs=('out',)), _definition('producer', outputs=('value',))))
    reader: dgs_dev.BlkFrom = dgs_dev.BlkFrom()
    reader.ID = 'reader'
    reader.fold_id = 'root'
    reader.signals = ['tag']
    source.blkfroms.append(reader)
    identifier: str
    for identifier in ('one', 'two'):
        source.blkrefs.append(_reference(identifier, 'producer', 'root'))
        writer: dgs_dev.BlkGoto = dgs_dev.BlkGoto()
        writer.ID = identifier + '_writer'
        writer.fold_id = 'root'
        writer.signals = ['tag']
        source.blkgotos.append(writer)
        source.blksigs.append(_wire(identifier + '_in', identifier, writer.ID, 'root'))
    source.blksigs.append(_wire('route', 'reader', 'root', 'root', 0, 2))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    out: int = _index(result, ('root',), 'out')
    assert result.groups[result.group_by_variable[out]] == (out,)
    assert any(item.issue == DgsConnectionIssue.AMBIGUOUS_ROUTE for item in result.diagnostics)


def test_slot_binding_and_measurement_keep_physical_provenance() -> None:
    """Slot cables reach concrete controller and measurement interface variables.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('frame'), _definition('control', ('voltage',), ('command',))))
    root: dgs_dev.ElmComp = dgs_dev.ElmComp()
    root.ID = 'equipment_model'
    root.typ_id = 'frame'
    root.pblk = ['measurement_slot', 'controller_slot']
    root.pelm = ['meter', 'controller']
    source.elmcomps.append(root)
    controller: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    controller.ID = 'controller'
    controller.typ_id = 'control'
    source.elmdsls.append(controller)
    meter: dgs_dev.StaVmea = dgs_dev.StaVmea()
    meter.ID = 'meter'
    meter.pbusbar = 'bus'
    source.stavmeas.append(meter)
    slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
    slot.ID = 'measurement_slot'
    slot.fold_id = 'frame'
    slot.outputs = ['u']
    source.blkslots.append(slot)
    slot = dgs_dev.BlkSlot()
    slot.ID = 'controller_slot'
    slot.fold_id = 'frame'
    slot.inputs = ['voltage']
    slot.outputs = ['command']
    source.blkslots.append(slot)
    source.blksigs.append(_wire('measurement', 'measurement_slot', 'controller_slot', 'frame'))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    voltage: int = _index(result, ('equipment_model', 'controller'), 'voltage')
    measured: int = _index(result, ('equipment_model', 'meter'), 'u')
    assert result.group_by_variable[voltage] == result.group_by_variable[measured]
    assert result.native_bindings[0].physical_reference_ids == ('bus',)
    cable_relation: DgsDynamicRelation = next(relation for relation in result.relations
        if relation.kind == DgsRelationKind.CABLE)
    assert cable_relation.source is not None and cable_relation.target is not None
    assert result.variables[cable_relation.source].category == DgsVariableCategory.OUTPUT
    assert result.variables[cable_relation.target].category == DgsVariableCategory.INPUT
    relation: DgsDynamicRelation
    for relation in result.relations:
        if relation.kind == DgsRelationKind.SLOT:
            assert relation.source is not None and relation.target is not None
            origin: tuple[str, ...] = result.variables[relation.source].instance_path
            destination: tuple[str, ...] = result.variables[relation.target].instance_path
            if result.variables[relation.source].category == DgsVariableCategory.OUTPUT:
                assert origin in (('equipment_model', 'meter'), ('equipment_model', 'controller'))
                assert destination in (('equipment_model', 'measurement_slot'), ('equipment_model', 'controller_slot'))
            else:
                assert origin == ('equipment_model', 'controller_slot')
                assert destination == ('equipment_model', 'controller')
        else:
            pass
    assert not result.diagnostics


def test_independent_producers_are_diagnosed() -> None:
    """A multiply driven signal is retained for inspection and flagged as invalid.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('root', outputs=('out',)), _definition('constant', outputs=('y',))))
    source.blkdefs[1].equations_raw = ['y=1']
    identifier: str
    for identifier in ('one', 'two'):
        source.blkrefs.append(_reference(identifier, 'constant', 'root'))
        source.blksigs.append(_wire(identifier + '_wire', identifier, 'root', 'root', 2, 2))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert any(item.issue == DgsConnectionIssue.MULTIPLE_PRODUCERS for item in result.diagnostics)
    assert len(result.group_details[0].producer_variables) == 2
    assert len(result.group_details[0].output_variables) == 3


def test_vector_connector_components_and_repeated_build_are_stable() -> None:
    """The second scalar in a vector is not confused with the next connector.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    root: dgs_dev.BlkDef = dgs_dev.BlkDef.parse_line('root;"a;b,c";"x;y,z"',
                                    {'FID': 0, 'ID': 0, 'cInput': 1, 'cOutput': 2})
    source.blkdefs.append(root)
    source.blksigs.append(_wire('vector', 'root', 'root', 'root', 1, 2))
    first: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    second: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert first.groups == second.groups
    assert len(first.variables) == len(second.variables) == 6
    assert first.group_by_variable[_index(first, ('root',), 'a')] == first.group_by_variable[_index(first, ('root',), 'x')]
    assert first.group_by_variable[_index(first, ('root',), 'b')] == first.group_by_variable[_index(first, ('root',), 'y')]
    assert first.group_by_variable[_index(first, ('root',), 'c')] != first.group_by_variable[_index(first, ('root',), 'z')]
    assert not first.diagnostics


def test_state_exposed_as_output_has_one_producer() -> None:
    """A second declaration role must not look like an independent assignment.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    definition: dgs_dev.BlkDef = _definition('integrator', outputs=('x',))
    definition.states = ['x']
    definition.equations_raw = ['x.=1']
    source.blkdefs.append(definition)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert len(result.variables) == 2
    assert result.groups == ((0, 1),)
    assert not result.diagnostics


def test_recursive_definitions_and_invalid_ports_are_diagnostics() -> None:
    """Malformed sources return partial evidence rather than silently merging signals.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.append(_definition('loop', ('x',), ('y',)))
    source.blkrefs.append(_reference('self', 'loop', 'loop'))
    cable: dgs_dev.BlkSig = _wire('bad', 'loop', 'loop', 'loop', 1, 2)
    cable.inodfrom = 42
    source.blksigs.append(cable)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert any(item.issue == DgsConnectionIssue.RECURSIVE_INSTANCE for item in result.diagnostics)
    assert any(item.issue == DgsConnectionIssue.INVALID_PORT for item in result.diagnostics)
    assert all(len(group) == 1 for group in result.groups)


def test_unequal_slot_interface_resolves_only_proven_local_names() -> None:
    """Optional controller pins do not shift the remaining positional connections.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('frame'), _definition('control', ('a', 'optional', 'b'))))
    composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
    composite.ID = 'model'
    composite.typ_id = 'frame'
    composite.pblk = ['slot']
    composite.pelm = ['controller']
    source.elmcomps.append(composite)
    controller: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    controller.ID = 'controller'
    controller.typ_id = 'control'
    source.elmdsls.append(controller)
    slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
    slot.ID = 'slot'
    slot.inputs = ['a', 'b']
    source.blkslots.append(slot)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    b: int = _index(result, ('model', 'slot'), 'b')
    actual_b: int = _index(result, ('model', 'controller'), 'b')
    optional: int = _index(result, ('model', 'controller'), 'optional')
    assert result.group_by_variable[b] == result.group_by_variable[actual_b]
    assert result.group_by_variable[b] != result.group_by_variable[optional]
    assert not result.diagnostics


def test_missing_reference_and_unknown_native_interface_are_reported() -> None:
    """Unsupported source evidence remains explicit instead of inventing ports.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.append(_definition('frame'))
    composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
    composite.ID = 'model'
    composite.typ_id = 'frame'
    composite.pblk = ['slot', 'missing']
    composite.pelm = ['meter', 'absent']
    source.elmcomps.append(composite)
    meter: dgs_dev.StaVmea = dgs_dev.StaVmea()
    meter.ID = 'meter'
    source.stavmeas.append(meter)
    identifier: str
    for identifier in ('slot', 'missing'):
        slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
        slot.ID = identifier
        source.blkslots.append(slot)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert any(item.issue == DgsConnectionIssue.UNKNOWN_NATIVE_INTERFACE for item in result.diagnostics)
    assert any(item.issue == DgsConnectionIssue.MISSING_REFERENCE for item in result.diagnostics)


def test_composite_element_without_frame_slot_is_ignored_and_reported() -> None:
    """A composite row with an empty pblk keeps the rest of the circuit buildable.

    The DFIG RSC composite lists the MechPower ElmDsl against an empty slot. That
    element has no frame interface, so native command binding must not look it up.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('frame'), _definition('control', outputs=('x',))))
    composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
    composite.ID = 'model'
    composite.typ_id = 'frame'
    composite.pblk = ['', 'controller_slot', 'meter_slot']
    composite.pelm = ['orphan', 'controller', 'meter']
    source.elmcomps.append(composite)
    identifier: str
    for identifier in ('orphan', 'controller'):
        controller: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
        controller.ID = identifier
        controller.typ_id = 'control'
        source.elmdsls.append(controller)
    meter: dgs_dev.StaVmea = dgs_dev.StaVmea()
    meter.ID = 'meter'
    source.stavmeas.append(meter)
    controller_slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
    controller_slot.ID = 'controller_slot'
    controller_slot.outputs = ['x']
    meter_slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
    meter_slot.ID = 'meter_slot'
    meter_slot.inputs = ['x']
    source.blkslots.extend((controller_slot, meter_slot))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert any(item.issue == DgsConnectionIssue.MISSING_REFERENCE and item.source_ids == ('model', 'orphan')
               for item in result.diagnostics)
    assert not any(variable.instance_path[-1:] == ('orphan',) for variable in result.variables)


def test_nested_alias_chain_is_transitive_before_symbolic_creation() -> None:
    """Three lexical names referring to one nested state form one group.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    root: dgs_dev.BlkDef = _definition('root')
    middle: dgs_dev.BlkDef = _definition('middle')
    leaf: dgs_dev.BlkDef = _definition('leaf')
    root.states = ['outer']
    middle.states = ['inner']
    leaf.states = ['x']
    leaf.equations_raw = ['x.=0']
    source.blkdefs.extend((root, middle, leaf))
    parent: dgs_dev.BlkRef = _reference('parent', 'middle', 'root')
    parent.states = ['outer']
    child: dgs_dev.BlkRef = _reference('child', 'leaf', 'middle')
    child.states = ['inner']
    source.blkrefs.extend((parent, child))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert len(result.variables) == 3
    assert result.groups == ((0, 1, 2),)
    assert len(result.relations) == 2
    assert not result.diagnostics


def test_reordered_slot_uses_declared_names_before_positions() -> None:
    """Even equal-sized interfaces may enumerate their named inputs differently.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('frame'), _definition('control', ('b', 'a'))))
    composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
    composite.ID = 'model'
    composite.typ_id = 'frame'
    composite.pblk = ['slot']
    composite.pelm = ['controller']
    source.elmcomps.append(composite)
    controller: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    controller.ID = 'controller'
    controller.typ_id = 'control'
    source.elmdsls.append(controller)
    slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
    slot.ID = 'slot'
    slot.inputs = ['a', 'b']
    source.blkslots.append(slot)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    a: int = _index(result, ('model', 'slot'), 'a')
    actual_a: int = _index(result, ('model', 'controller'), 'a')
    actual_b: int = _index(result, ('model', 'controller'), 'b')
    assert result.group_by_variable[a] == result.group_by_variable[actual_a]
    assert result.group_by_variable[a] != result.group_by_variable[actual_b]
    assert not result.diagnostics


def test_two_slots_for_one_controller_do_not_duplicate_states() -> None:
    """Slot references preserve one actual equipment instance and its state owner.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    controller_definition: dgs_dev.BlkDef = _definition('control', outputs=('x',))
    controller_definition.states = ['x']
    controller_definition.equations_raw = ['x.=0']
    source.blkdefs.extend((_definition('frame'), controller_definition))
    composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
    composite.ID = 'model'
    composite.typ_id = 'frame'
    composite.pblk = ['first', 'second']
    composite.pelm = ['controller', 'controller']
    source.elmcomps.append(composite)
    controller: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    controller.ID = 'controller'
    controller.typ_id = 'control'
    source.elmdsls.append(controller)
    identifier: str
    for identifier in ('first', 'second'):
        slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
        slot.ID = identifier
        slot.outputs = ['x']
        source.blkslots.append(slot)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    states: list[int] = list(index for index, variable in enumerate(result.variables)
                             if variable.category == DgsVariableCategory.STATE)
    assert len(states) == 1
    assert len(result.groups) == 1
    assert len(result.groups[0]) == 4
    assert not result.diagnostics


def test_conflicting_macro_owners_do_not_connect_components() -> None:
    """A cable crossing incompatible definition scopes cannot establish identity.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    source.blkdefs.extend((_definition('first', outputs=('y',)),
                           _definition('second', ('x',)), _definition('leaf', ('u',), ('v',))))
    source.blkrefs.append(_reference('node', 'leaf', 'first'))
    source.blksigs.extend((_wire('one', 'node', 'first', 'first', 2, 2),
                           _wire('two', 'second', 'node', 'second', 1, 1)))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    assert any(item.issue == DgsConnectionIssue.AMBIGUOUS_SCOPE for item in result.diagnostics)
    assert not any(relation.kind == DgsRelationKind.CABLE for relation in result.relations)


def test_fanout_group_retains_each_source_target_and_limit_input_role() -> None:
    """One supplied boundary signal can feed ordinary and limit input declarations.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    root: dgs_dev.BlkDef = _definition('root', ('u',))
    child: dgs_dev.BlkDef = _definition('child', ('x',))
    child.lower_limit_inputs = list(('lo',))
    child.upper_limit_inputs = list(('hi',))
    source.blkdefs.extend((root, child))
    source.blkrefs.append(_reference('instance', 'child', 'root'))
    code: int
    for code in (1, 3, 4):
        source.blksigs.append(_wire(f'wire_{code}', 'root', 'instance', 'root', 1, code))
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    u: int = _index(result, ('root',), 'u')
    group: DgsDynamicConnectionGroup = result.group_details[result.group_by_variable[u]]
    assert len(group.input_variables) == 4
    assert not group.output_variables
    assert not group.producer_variables
    assert len(group.connection_indices) == 3
    assert not group.alias_indices
    assert all(result.relations[index].source == u for index in group.connection_indices)
    assert set(result.relations[index].target for index in group.connection_indices) == set(group.members) - set((u,))
    assert not result.diagnostics


def test_boundary_input_labels_override_sparse_or_stale_graphical_ordinals() -> None:
    """An edited input list and an explicit local cable label stay consistent.

    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    root: dgs_dev.BlkDef = dgs_dev.BlkDef.parse_line('root;first', {'FID': 0, 'ID': 0, 'cInput': 1})
    root.inputs.append('second')
    child: dgs_dev.BlkDef = _definition('child', ('x',))
    source.blkdefs.extend((root, child))
    source.blkrefs.append(_reference('instance', 'child', 'root'))
    cable: dgs_dev.BlkSig = _wire('wire', 'root', 'instance', 'root', 1, 1)
    cable.loc_name = 'second(1)'
    source.blksigs.append(cable)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    second: int = _index(result, ('root',), 'second')
    first: int = _index(result, ('root',), 'first')
    x: int = _index(result, ('root', 'instance'), 'x')
    assert result.group_by_variable[second] == result.group_by_variable[x]
    assert result.group_by_variable[first] != result.group_by_variable[x]
    assert not result.diagnostics


def test_frame_signal_aliases_use_cable_evidence_and_remain_instance_local() -> None:
    """Identical frame declarations in two composites never create global aliases.

    :return: None.
    """
    source: DgsCircuit = source_with_empty_slots()
    source.blkdefs[0].internals = list(('different_public_alias',))
    second: dgs_dev.ElmComp = dgs_dev.ElmComp()
    second.ID = 'second_root'
    second.typ_id = source.elmcomps[0].typ_id
    second.pblk = list(source.elmcomps[0].pblk)
    second.pelm = list(('second_source', 'second_target'))
    source.elmcomps.append(second)
    old: dgs_dev.ElmDsl
    for old in tuple(source.elmdsls):
        instance: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
        instance.ID = 'second_source' if old.ID == 'source_instance' else 'second_target'
        instance.typ_id = old.typ_id
        source.elmdsls.append(instance)
    result: DgsDynamicConnectionMap = build_dynamic_connection_map(source)
    first_frame: int = _index(result, ('root',), 'different_public_alias')
    second_frame: int = _index(result, ('second_root',), 'different_public_alias')
    assert result.group_by_variable[first_frame] != result.group_by_variable[second_frame]
    assert result.group_by_variable[first_frame] == result.group_by_variable[_index(result, ('root', 'target_instance'), 'signal')]
    relation: DgsDynamicRelation = next(relation for relation in result.relations
        if relation.kind == DgsRelationKind.FRAME_SIGNAL_ALIAS and relation.left == first_frame)
    assert relation.source_ids == ('root', 'frame', 'wire')
    assert relation.source is None and relation.target is None
