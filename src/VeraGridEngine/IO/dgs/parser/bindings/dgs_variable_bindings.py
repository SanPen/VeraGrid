# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Transient parser-side correspondence between DGS declarations and actual variables.

Template constructors never receive this context. The parser registers only their
public ports; directly translated DSL blocks may additionally register local symbols.
"""
from __future__ import annotations

from enum import Enum, auto

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import (
    DgsConnectionIssue, DgsDynamicDiagnostic, DgsDynamicConnectionGroup, DgsDynamicConnectionMap, DgsDynamicRelation, DgsDynamicVariable, DgsRelationKind, DgsVariableCategory,
)
from VeraGridEngine.Utils.Symbolic.block import Block, rehash_block_tree_var_keyed_dicts
from VeraGridEngine.Utils.Symbolic.symbolic import Var


class DgsBindingIssue(Enum):
    """Incomplete correspondence is distinct from ambiguous source topology."""
    UNKNOWN_DECLARATION = auto()
    MISSING_ENDPOINT = auto()
    MULTIPLE_PRODUCERS = auto()
    GROUP_MISMATCH = auto()


class DgsVariableBinding:
    """The concrete object implementing one instance-scoped source declaration."""
    __slots__ = ('declaration_index', 'group_index', 'variable', 'owner', 'role')

    def __init__(self, declaration_index: int, group_index: int, variable: Var,
                 owner: Block, role: DgsVariableCategory) -> None:
        """Retain the actual object rather than a copied variable or mutable UID.

        :param declaration_index: Variable index in the source map.
        :param group_index: Source identity group.
        :param variable: Live VeraGrid variable.
        :param owner: Block declaring this variable or public interface alias.
        :param role: Runtime role at this declaration boundary.
        :return: None.
        """
        self.declaration_index: int = declaration_index
        self.group_index: int = group_index
        self.variable: Var = variable
        self.owner: Block = owner
        self.role: DgsVariableCategory = role


class DgsBindingDiagnostic:
    """A contextual registration problem for review before final assembly."""
    __slots__ = ('issue', 'instance_path', 'source_ids', 'message')

    def __init__(self, issue: DgsBindingIssue, instance_path: tuple[str, ...],
                 source_ids: tuple[str, ...], message: str) -> None:
        """Keep diagnostics independent of symbolic initialization failures.

        :param issue: Registration failure category.
        :param instance_path: Affected source expansion.
        :param source_ids: Related source evidence.
        :param message: Human-readable explanation.
        :return: None.
        """
        self.issue: DgsBindingIssue = issue
        self.instance_path: tuple[str, ...] = instance_path
        self.source_ids: tuple[str, ...] = source_ids
        self.message: str = message


class DgsAuxiliaryVariable:
    """A parser-created helper without an invented source declaration."""
    __slots__ = ('variable', 'owner', 'instance_path')

    def __init__(self, variable: Var, owner: Block, instance_path: tuple[str, ...]) -> None:
        """Retain the construction provenance of an unmapped implementation variable.

        :param variable: Locally created helper.
        :param owner: Its implementing block.
        :param instance_path: Source instance being translated.
        :return: None.
        """
        self.variable: Var = variable
        self.owner: Block = owner
        self.instance_path: tuple[str, ...] = instance_path


class DgsVariableBindings:
    """Correspondence for one parser assembly, never stored on Var or a template."""
    __slots__ = ('connection_map', 'factory', 'bindings', 'auxiliary_variables', 'diagnostics',
                 '_declarations', '_by_path', '_reported', 'assembly_path', '_relations', '_initialized_declarations')

    def __init__(self, connection_map: DgsDynamicConnectionMap, factory: VarFactory,
                 assembly_path: tuple[str, ...] = tuple()) -> None:
        """Index immutable DGS identities once and share the assembly factory.

        :param connection_map: Source-only reconstruction.
        :param factory: Factory used by this parser assembly.
        :param assembly_path: Scope whose runtime variables this assembly owns.
        :return: None.
        """
        self.connection_map: DgsDynamicConnectionMap = connection_map
        self.factory: VarFactory = factory
        self.assembly_path: tuple[str, ...] = assembly_path
        self._relations: tuple[DgsDynamicRelation, ...] = tuple(
            connection_map.relations[relation_index]
            for relation_index in connection_map.relation_indices_under(assembly_path))
        self.bindings: dict[int, DgsVariableBinding] = dict()
        self.auxiliary_variables: dict[int, DgsAuxiliaryVariable] = dict()
        self.diagnostics: list[DgsBindingDiagnostic] = list()
        self._declarations: dict[tuple[tuple[str, ...], DgsVariableCategory, int], int] = dict()
        self._by_path: dict[tuple[str, ...], list[int]] = dict()
        self._initialized_declarations: set[int] = set()
        self._reported: set[tuple[DgsBindingIssue, tuple[str, ...], tuple[str, ...], str]] = set()
        index: int
        declaration: DgsDynamicVariable
        # Only this assembly's subtree, looked up from the map's root index.
        for index in connection_map.variable_indices_under(assembly_path):
            declaration = connection_map.variables[index]
            self._declarations[declaration.instance_path, declaration.category, declaration.position] = index
            self._by_path.setdefault(declaration.instance_path, list()).append(index)

    def report(self, issue: DgsBindingIssue, path: tuple[str, ...],
               source_ids: tuple[str, ...], message: str) -> None:
        """Retain one diagnostic per source problem across repeated assembly passes.

        :param issue: Problem category.
        :param path: Instance context.
        :param source_ids: DGS provenance.
        :param message: Explanation.
        :return: None.
        """
        key: tuple[DgsBindingIssue, tuple[str, ...], tuple[str, ...], str] = (issue, path, source_ids, message)
        if key not in self._reported:
            self._reported.add(key)
            self.diagnostics.append(DgsBindingDiagnostic(issue, path, source_ids, message))
        else:
            pass

    def register(self, path: tuple[str, ...], category: DgsVariableCategory,
                 position: int, variable: Var, owner: Block) -> None:
        """Register a known declaration while its actual variable is available.

        :param path: Exact source expansion, never a type-name search.
        :param category: Source and runtime declaration role.
        :param position: Scalar ordinal within the category.
        :param variable: Actual created variable.
        :param owner: Owning block.
        :return: None.
        """
        index: int | None = self._declarations.get((path, category, position), None)
        if index is None:
            self.report(DgsBindingIssue.UNKNOWN_DECLARATION, path, tuple(),
                        f'No source declaration for {category.name}[{position}]')
        else:
            self.bindings[index] = DgsVariableBinding(index, self.connection_map.group_by_variable[index],
                                                      variable, owner, category)
            self.factory.get_vars_dict()[variable.non_mutable_uid] = variable
            declaration: DgsDynamicVariable = self.connection_map.variables[index]
            source_identity: tuple[str, ...] = (
                "DGS",
                *declaration.instance_path,
                declaration.definition_id,
                declaration.category.name,
                str(declaration.position),
                declaration.name,
            )
            self.factory.register_source_variable(source_identity, variable)
            self.auxiliary_variables.pop(variable.non_mutable_uid, None)

    def register_symbols(self, path: tuple[str, ...], owner: Block, symbols: dict[str, Var],
                         initialized_variables: set[int] | None = None) -> None:
        """Bind the exact local symbol table produced by DSL translation.

        :param path: Current DGS instance.
        :param owner: Newly constructed parser block.
        :param symbols: Source declaration names mapped during construction.
        :param initialized_variables: Stable identities with explicit pending initial conditions.
        :return: None.
        """
        matched: set[int] = set()
        if symbols and path not in self._by_path:
            self.report(DgsBindingIssue.UNKNOWN_DECLARATION, path, tuple(),
                        'Constructed DSL instance has no declarations in the source map')
        else:
            pass
        index: int
        declaration: DgsDynamicVariable
        for index in self._by_path.get(path, list()):
            declaration = self.connection_map.variables[index]
            variable: Var | None = symbols.get(declaration.name, None)
            if variable is not None:
                self.register(path, declaration.category, declaration.position, variable, owner)
                if initialized_variables is not None and variable.non_mutable_uid in initialized_variables:
                    self._initialized_declarations.add(index)
                else:
                    pass
                matched.add(variable.non_mutable_uid)
            else:
                pass
        variable: Var
        for variable in symbols.values():
            if variable.non_mutable_uid not in matched:
                self.auxiliary_variables[variable.non_mutable_uid] = DgsAuxiliaryVariable(variable, owner, path)
            else:
                pass
        for variable in owner.diff_vars:
            self.auxiliary_variables[variable.non_mutable_uid] = DgsAuxiliaryVariable(variable, owner, path)

    def register_interface(self, path: tuple[str, ...], owner: Block) -> None:
        """Register only a prebuilt block's public ports in declared scalar order.

        No child, equation, state or internal parameter of a template is inspected.

        :param path: Source interface represented by this block.
        :param owner: Constructed block with final public port lists.
        :return: None.
        """
        category: DgsVariableCategory
        variables: list[Var]
        for category, variables in ((DgsVariableCategory.INPUT, owner.in_vars),
                                    (DgsVariableCategory.OUTPUT, owner.out_vars)):
            position: int
            variable: Var
            for position, variable in enumerate(variables):
                self.register(path, category, position, variable, owner)

    def register_slot_aliases(self, path: tuple[str, ...]) -> None:
        """Expose virtual slot declarations through their exact equipment bindings.

        :param path: Enclosing frame or macro instance.
        :return: None.
        """
        relation: DgsDynamicRelation
        for relation in self._relations:
            if relation.kind == DgsRelationKind.SLOT and relation.instance_path[:len(path)] == path:
                actual_index: int
                slot_index: int
                if self.connection_map.variables[relation.left].category == DgsVariableCategory.OUTPUT:
                    actual_index, slot_index = relation.left, relation.right
                else:
                    actual_index, slot_index = relation.right, relation.left
                actual: DgsVariableBinding | None = self.bindings.get(actual_index, None)
                if actual is not None:
                    declaration: DgsDynamicVariable = self.connection_map.variables[slot_index]
                    self.register(declaration.instance_path, declaration.category, declaration.position,
                                  actual.variable, actual.owner)
                else:
                    pass
            else:
                pass

    def replace_owner(self, old: Block, new: Block) -> None:
        """Keep bindings attached to the final graphical shell without cloning Vars.

        :param old: Structural parent replaced during graphical assembly.
        :param new: Final view block.
        :return: None.
        """
        binding: DgsVariableBinding
        for binding in self.bindings.values():
            if binding.owner is old:
                binding.owner = new
            else:
                pass
        auxiliary: DgsAuxiliaryVariable
        for auxiliary in self.auxiliary_variables.values():
            if auxiliary.owner is old:
                auxiliary.owner = new
            else:
                pass

    def replace_variables(self, pairs: list[tuple[Var, Var]]) -> None:
        """Follow explicit parser substitutions to the definitive variable objects.

        :param pairs: Original and replacement objects from a block substitution.
        :return: None.
        """
        replacements: dict[int, Var] = {old.non_mutable_uid: new for old, new in pairs}
        binding: DgsVariableBinding
        for binding in self.bindings.values():
            replacement: Var | None = replacements.get(binding.variable.non_mutable_uid, None)
            if replacement is not None:
                binding.variable = replacement
                self.factory.get_vars_dict()[replacement.non_mutable_uid] = replacement
            else:
                pass

    def internalize_input(self, variable: Var) -> None:
        """Record a held setpoint's runtime role without changing its DGS declaration.

        :param variable: Input moved to the block's internal parameter dictionary.
        :return: None.
        """
        binding: DgsVariableBinding
        for binding in self.bindings.values():
            if binding.variable is variable:
                binding.role = DgsVariableCategory.PARAMETER
            else:
                pass

    def register_named_interface(self, path: tuple[str, ...], owner: Block,
                                 signals: dict[str, Var]) -> None:
        """Bind only native interface declarations using resolved parser aliases.

        :param path: Exact native equipment instance.
        :param owner: Built native block, with internals already connected.
        :param signals: Explicit physical interface aliases supplied by the parser.
        :return: None.
        """
        index: int
        declaration: DgsDynamicVariable
        for index in self._by_path.get(path, list()):
            declaration = self.connection_map.variables[index]
            if declaration.category in (DgsVariableCategory.INPUT, DgsVariableCategory.OUTPUT):
                variable: Var | None = signals.get(declaration.name, None)
                if variable is None:
                    group: int = self.connection_map.group_by_variable[index]
                    matches: dict[int, Var] = dict()
                    member: int
                    for member in self.connection_map.groups[group]:
                        label: str
                        for label in self.connection_map.signal_aliases.get(member, tuple()):
                            candidate: Var | None = signals.get(label, None)
                            if candidate is not None:
                                matches[candidate.non_mutable_uid] = candidate
                            else:
                                pass
                    if len(matches) == 1:
                        variable = next(iter(matches.values()))
                    else:
                        pass
                else:
                    pass
                if variable is not None:
                    self.register(path, declaration.category, declaration.position, variable, owner)
                else:
                    pass
            else:
                pass

    def connected_input_names(self, path: tuple[str, ...]) -> set[str]:
        """Return declared inputs reached by a mapped executable signal.

        :param path: Exact equipment instance behind a concrete slot.
        :return: Source input names which must remain public runtime ports.
        """
        names: set[str] = set()
        index: int
        for index in self._by_path.get(path, list()):
            declaration: DgsDynamicVariable = self.connection_map.variables[index]
            group: int = self.connection_map.group_by_variable[index]
            detail: DgsDynamicConnectionGroup = self.connection_map.group_details[group]
            # A frame input of the assembled composite has no cable outside it
            # in PowerFactory, which runs it at its inc() value. The device
            # supplies it only when it is bound to a network quantity (ref).
            supplied: bool = bool(detail.producer_variables)
            member: int
            for member in self.connection_map.groups[group]:
                member_declaration: DgsDynamicVariable = self.connection_map.variables[member]
                frame_binding: DgsVariableBinding | None = self.bindings.get(member, None)
                if (member_declaration.category == DgsVariableCategory.INPUT
                        and member_declaration.instance_path == self.assembly_path
                        and frame_binding is not None and frame_binding.variable.ref is not None):
                    supplied = True
                else:
                    pass
            # Empty optional slots have no executable producer. A cable from
            # such a placeholder must not prevent the receiving controller's
            # exported inc() value from becoming a held startup default.
            # Broken references are tracked separately as unresolved inputs.
            if declaration.category == DgsVariableCategory.INPUT and supplied and any(
                    self.connection_map.relations[edge].kind in (DgsRelationKind.CABLE, DgsRelationKind.ROUTE, DgsRelationKind.SIGNAL_ALIAS)
                    for edge in self.connection_map.group_details[group].connection_indices):
                names.add(declaration.name)
            else:
                pass
        return names

    def uncabled_output_uids(self, native_inputs_read: bool) -> set[int]:
        """Return the variables of slot outputs that no model input reads in PowerFactory.

        An identity group joins an output with every input its cables, routes
        and signal aliases reach, through all the frames in between. Only some
        of those inputs read the value:

        - an input nested inside the producing instance reads it within that
          block, not through a cable to its port;
        - a slot declaration only names the signal: when the model filling the
          slot declares the input, that model input is in the group as well,
          and when it does not (or the slot is empty), nothing reads the cable;
        - a native equipment input reads it only if the equipment implements
          that input, which ``native_inputs_read`` states.

        An output of the assembled frame itself is the device interface and
        always counts as read.

        :param native_inputs_read: Whether a native equipment input counts as a reader.
        :return: Effective UIDs of the bound variables of the unread outputs.
        """
        # The interface paths of the slots and of the native equipment.
        slot_paths: set[tuple[str, ...]] = set(key[0] for key in self.connection_map.slot_signals)
        native_paths: set[tuple[str, ...]] = set(
            native.instance_path for native in self.connection_map.native_bindings)
        uids: set[int] = set()
        binding: DgsVariableBinding
        for binding in self.bindings.values():
            declaration: DgsDynamicVariable = self.connection_map.variables[binding.declaration_index]
            # Only outputs of instances below the assembled frame are candidates:
            # the frame outputs are the device interface.
            is_slot_output: bool = (declaration.category == DgsVariableCategory.OUTPUT
                                    and len(declaration.instance_path) > len(self.assembly_path))
            if is_slot_output:
                detail: DgsDynamicConnectionGroup = self.connection_map.group_details[binding.group_index]
                reaches_frame: bool = any(
                    self.connection_map.variables[member].category == DgsVariableCategory.OUTPUT
                    and len(self.connection_map.variables[member].instance_path) <= len(self.assembly_path)
                    for member in detail.members)
                own_path: tuple[str, ...] = declaration.instance_path
                is_read: bool = False
                member: int
                for member in detail.input_variables:
                    reader_path: tuple[str, ...] = self.connection_map.variables[member].instance_path
                    is_nested: bool = len(reader_path) > len(own_path) and reader_path[:len(own_path)] == own_path
                    is_native: bool = reader_path in native_paths
                    if is_nested or reader_path in slot_paths:
                        pass
                    elif is_native and not native_inputs_read:
                        pass
                    else:
                        is_read = True
                if not is_read and not reaches_frame:
                    uids.add(binding.variable.uid)
                else:
                    pass
            else:
                pass
        return uids

    def unbound_native_output_uids(self) -> set[int]:
        """Return the outputs of built native equipment that PowerFactory does not declare.

        The native adapters expose more outputs than the PowerFactory
        equipment (terminal power, voltage and current, observers), so a
        controller could read them under a supported label. An output bound
        to no DGS declaration has no cable in the source diagram.

        :return: Effective UIDs of the native equipment outputs bound to no declaration.
        """
        native_paths: set[tuple[str, ...]] = set(
            native.instance_path for native in self.connection_map.native_bindings)
        # The built native blocks, and every variable bound to a declaration.
        owners: dict[int, Block] = dict()
        bound_uids: set[int] = set()
        binding: DgsVariableBinding
        for binding in self.bindings.values():
            bound_uids.add(binding.variable.uid)
            declaration: DgsDynamicVariable = self.connection_map.variables[binding.declaration_index]
            if declaration.instance_path in native_paths:
                owners[id(binding.owner)] = binding.owner
            else:
                pass
        uids: set[int] = set()
        owner: Block
        for owner in owners.values():
            variable: Var
            for variable in owner.out_vars:
                if variable.uid in bound_uids:
                    pass
                else:
                    uids.add(variable.uid)
        return uids

    def reference_alias_pairs(self, child_path: tuple[str, ...],
                              kind: DgsRelationKind) -> tuple[tuple[str, str], ...]:
        """Project mapped aliases for construction-time initialization checks.

        :param child_path: Exact occurrence of the referenced child.
        :param kind: State or internal association to inspect.
        :return: Source names, without reinterpreting the exported alias list.
        """
        pairs: list[tuple[str, str]] = list()
        relation: DgsDynamicRelation
        for relation in self._relations:
            child: DgsDynamicVariable = self.connection_map.variables[relation.left]
            if relation.kind == kind and child.instance_path == child_path:
                parent: DgsDynamicVariable = self.connection_map.variables[relation.right]
                pairs.append((child.name, parent.name))
            else:
                pass
        return tuple(pairs)

    def validate_source_connections(self, path: tuple[str, ...]) -> None:
        """Reject invalid executable source topology before constructing aliases.

        :param path: Current source assembly and its descendants.
        :return: None.
        """
        diagnostic: DgsDynamicDiagnostic
        for diagnostic in self.connection_map.diagnostics:
            if diagnostic.instance_path == path and diagnostic.issue in (
                    DgsConnectionIssue.INVALID_PORT, DgsConnectionIssue.INVALID_PORT_WIDTH,
                    DgsConnectionIssue.MISSING_PRODUCER, DgsConnectionIssue.DUPLICATE_CABLE,
                    DgsConnectionIssue.AMBIGUOUS_FALLBACK, DgsConnectionIssue.RECURSIVE_INSTANCE,
                    DgsConnectionIssue.INVALID_REFERENCE_ALIAS):
                raise ValueError(diagnostic.message)
            else:
                pass

    def mapped_connections(self, path: tuple[str, ...], include_aliases: bool = True
                           ) -> list[tuple[DgsVariableBinding, DgsVariableBinding, DgsRelationKind]]:
        """Project authoritative mapped edges onto registered runtime variables.

        :param path: Current assembly and descendants.
        :param include_aliases: Include state and internal alias associations.
        :return: Oriented source and target bindings with their source relation kind.
        """
        self.register_slot_aliases(path)
        connections: list[tuple[DgsVariableBinding, DgsVariableBinding, DgsRelationKind]] = list()
        relation: DgsDynamicRelation
        for relation in self._relations:
            if (relation.kind in (DgsRelationKind.DEPENDENCY, DgsRelationKind.FRAME_SIGNAL_ALIAS)
                    or relation.instance_path[:len(path)] != path
                    or (not include_aliases and relation.kind in (DgsRelationKind.STATE_ALIAS, DgsRelationKind.INTERNAL_ALIAS))):
                pass
            else:
                first: DgsVariableBinding | None = self.bindings.get(relation.left, None)
                second: DgsVariableBinding | None = self.bindings.get(relation.right, None)
                group_index: int = self.connection_map.group_by_variable[relation.left]
                if len(self.connection_map.group_details[group_index].producer_variables) > 1:
                    self.report(DgsBindingIssue.MULTIPLE_PRODUCERS, relation.instance_path,
                                relation.source_ids, 'Conflicting source producers; no connection applied')
                elif first is None or second is None:
                    pass
                else:
                    source: DgsVariableBinding
                    target: DgsVariableBinding
                    if relation.source is not None:
                        source, target = first, second
                    elif relation.kind in (DgsRelationKind.STATE_ALIAS, DgsRelationKind.INTERNAL_ALIAS):
                        source, target = first, second
                    elif first.role == DgsVariableCategory.STATE:
                        source, target = first, second
                    else:
                        source, target = second, first
                    connections.append((source, target, relation.kind))
        return connections

    def apply_connections(self, path: tuple[str, ...], include_aliases: bool = True) -> None:
        """Apply mapped identity evidence through the ordinary factory graph.

        Unregistered or ambiguous groups remain available for diagnostics. Existing
        equal identities are left untouched, preserving public macro labels and
        connections already established inside constructed templates.

        :param path: Limit application to this source assembly and descendants.
        :param include_aliases: Apply state and internal aliases after initialization validation.
        :return: None.
        """
        self.validate_source_connections(path)
        source: DgsVariableBinding
        target: DgsVariableBinding
        kind: DgsRelationKind
        for source, target, kind in self.mapped_connections(path, include_aliases):
            if source.variable.uid != target.variable.uid:
                self.factory.add_connection(var_to_subs=target.variable, incoming_var=source.variable)
                if kind in (DgsRelationKind.CABLE, DgsRelationKind.ROUTE, DgsRelationKind.SIGNAL_ALIAS,
                            DgsRelationKind.INTERNAL_SIGNAL, DgsRelationKind.DISCONNECTED_INPUT):
                    target.owner.event_dict.pop(target.variable, None)
                    target.owner.connect([target.variable], [source.variable])
                    self.replace_variables(list(((target.variable, source.variable),)))
                else:
                    pass
            else:
                pass
        self.connect_frame_signals(path)
        # Formula leaves may already own parameter dictionaries. Pending inc()
        # conditions are still lists and are materialized by their existing owner.
        owners: dict[int, Block] = {id(binding.owner): binding.owner for binding in self.bindings.values()}
        owner: Block
        for owner in owners.values():
            rehash_block_tree_var_keyed_dicts(owner)

    def connect_frame_signals(self, path: tuple[str, ...]) -> None:
        """Keep frame declarations executable without inventing a producer or value.

        A real producer is authoritative when one exists. If no concrete
        producer is available, an explicitly initialized receiving input can
        own its exported held default. A frame-local initial condition without
        such an input retains its algebraic identity.

        :param path: Assembly whose frame aliases are being resolved.
        :return: None.
        """
        processed: set[int] = set()
        owners: dict[int, Block] = dict()
        relation: DgsDynamicRelation
        for relation in self._relations:
            if relation.kind == DgsRelationKind.FRAME_SIGNAL_ALIAS and relation.instance_path[:len(path)] == path:
                group_index: int = self.connection_map.group_by_variable[relation.left]
                producers: tuple[int, ...] = self.connection_map.group_details[group_index].producer_variables
                source: DgsVariableBinding | None
                has_initial_condition: bool = any(index in self._initialized_declarations
                    for index in self.connection_map.groups[group_index])
                if len(producers) == 1:
                    source = self.bindings.get(producers[0], None)
                    if source is None and has_initial_condition:
                        # A native slot declaration is not an executable
                        # producer until its physical block is materialized.
                        source = self.bindings.get(relation.left, None)
                    else:
                        pass
                elif not producers and has_initial_condition:
                    # An empty optional slot cannot supply an equation. Prefer
                    # the initialized receiving parameter over a free frame
                    # unknown; its exported value remains authoritative.
                    held_sources: dict[int, DgsVariableBinding] = dict()
                    member_index: int
                    for member_index in self.connection_map.groups[group_index]:
                        held_binding: DgsVariableBinding | None = self.bindings.get(member_index, None)
                        if held_binding is not None and held_binding.role == DgsVariableCategory.PARAMETER:
                            held_sources[held_binding.variable.uid] = held_binding
                        else:
                            pass
                    if len(held_sources) == 1:
                        source = next(iter(held_sources.values()))
                    else:
                        source = self.bindings.get(relation.left, None)
                else:
                    source = None
                if source is not None and group_index not in processed:
                    processed.add(group_index)
                    index: int
                    for index in self.connection_map.groups[group_index]:
                        target: DgsVariableBinding | None = self.bindings.get(index, None)
                        if target is not None:
                            owners[id(target.owner)] = target.owner
                        else:
                            pass
                        if target is not None and target.variable is not source.variable:
                            # Keep the edge even when UIDs already match: the
                            # device duplicator replays it for distinct objects.
                            self.factory.add_connection(var_to_subs=target.variable, incoming_var=source.variable)
                        else:
                            pass
                    if (source.role == DgsVariableCategory.PARAMETER or
                            (len(producers) == 1 and self.bindings.get(producers[0], None) is source)):
                        frame_binding: DgsVariableBinding | None = self.bindings.get(relation.left, None)
                        if frame_binding is not None and frame_binding.owner is not source.owner:
                            # The frame is an alias, not a second equation owner
                            # once a real native/controller producer exists.
                            frame_binding.owner.algebraic_vars = list(variable for variable in frame_binding.owner.algebraic_vars
                                if variable.uid != source.variable.uid)
                        else:
                            pass
                    else:
                        pass
                else:
                    pass
            else:
                pass
        owner: Block
        for owner in owners.values():
            rehash_block_tree_var_keyed_dicts(owner)

    def validate(self, path: tuple[str, ...]) -> tuple[DgsBindingDiagnostic, ...]:
        """Report unresolved executable relation endpoints without inventing Vars.

        :param path: Current assembly root.
        :return: Current accumulated diagnostics.
        """
        current_missing: set[tuple[DgsBindingIssue, tuple[str, ...], tuple[str, ...], str]] = set()
        relation: DgsDynamicRelation
        declaration: DgsDynamicVariable
        for relation in self._relations:
            if relation.kind == DgsRelationKind.DEPENDENCY or relation.instance_path[:len(path)] != path:
                pass
            else:
                index: int
                for index in (relation.left, relation.right):
                    if index not in self.bindings:
                        declaration = self.connection_map.variables[index]
                        message: str = f'No runtime variable for {declaration.category.name}: {declaration.name}'
                        current_missing.add((DgsBindingIssue.MISSING_ENDPOINT, declaration.instance_path,
                                             relation.source_ids, message))
                        self.report(DgsBindingIssue.MISSING_ENDPOINT, declaration.instance_path,
                                    relation.source_ids, message)
                    else:
                        pass
        # Native interfaces can arrive after controller assembly. A previously
        # missing endpoint must stop being reported once its actual Var exists.
        retained: list[DgsBindingDiagnostic] = list()
        diagnostic: DgsBindingDiagnostic
        for diagnostic in self.diagnostics:
            key: tuple[DgsBindingIssue, tuple[str, ...], tuple[str, ...], str] = (
                diagnostic.issue, diagnostic.instance_path, diagnostic.source_ids, diagnostic.message)
            if (diagnostic.issue == DgsBindingIssue.MISSING_ENDPOINT
                    and diagnostic.instance_path[:len(path)] == path and key not in current_missing):
                self._reported.discard(key)
            else:
                retained.append(diagnostic)
        self.diagnostics = retained
        runtime_identities: dict[int, list[int]] = dict()
        binding: DgsVariableBinding
        for index, binding in self.bindings.items():
            declaration = self.connection_map.variables[index]
            if declaration.instance_path[:len(path)] == path:
                runtime_identities.setdefault(binding.variable.uid, list()).append(index)
            else:
                pass
        indices: list[int]
        for indices in runtime_identities.values():
            groups: set[int] = set(self.connection_map.group_by_variable[index] for index in indices)
            if len(groups) > 1:
                self.report(DgsBindingIssue.GROUP_MISMATCH, path,
                    tuple(sorted(set(self.connection_map.variables[index].definition_id for index in indices))),
                    f'One runtime identity belongs to distinct source groups: {sorted(groups)}')
            else:
                pass
        return tuple(self.diagnostics)


def remove_uncabled_slot_outputs(model: Block, bindings: DgsVariableBindings, logger: Logger) -> int:
    """Stop exposing as ports the slot outputs that PowerFactory leaves without a cable.

    The editor draws one port per output, so an output that nothing reads in
    the source diagram is drawn unconnected. The variable is not removed: it
    stays an internal variable of the block that computes it, so it can still
    be plotted, and the blocks inside that block keep reading it. An output
    that a block outside it reads, or that the model maps to the network,
    keeps its port.

    :param model: Final device model, with its controllers and equipment.
    :param bindings: Correspondence of the DGS declarations of this model.
    :param logger: Receives the outputs that only a native equipment input reads in PowerFactory.
    :return: Number of output ports removed.
    """
    # A native equipment input the built equipment does not implement reads
    # nothing; one it implements is caught below, as a reader in the model.
    candidates: set[int] = bindings.uncabled_output_uids(native_inputs_read=False)
    natively_read: set[int] = candidates - bindings.uncabled_output_uids(native_inputs_read=True)
    # The extra outputs of the native adapters are dropped by the same rule:
    # only when nothing outside the equipment reads them.
    candidates.update(bindings.unbound_native_output_uids())
    removed: int = 0
    if len(candidates) == 0:
        pass
    else:
        # Count the readers of each candidate in the whole model, and keep only
        # the candidates some block owns as a state, an algebraic variable or a
        # parameter (a port-only alias would be lost).
        read_count: dict[int, int] = dict()
        owned_uids: set[int] = set()
        block: Block
        variable: Var
        all_blocks: list[Block] = model.get_all_blocks()
        for block in all_blocks:
            for variable in block.in_vars:
                if variable.uid in candidates:
                    read_count[variable.uid] = read_count.get(variable.uid, 0) + 1
                else:
                    pass
            for variable in block.state_vars:
                owned_uids.add(variable.uid)
            for variable in block.algebraic_vars:
                owned_uids.add(variable.uid)
            for variable in block.parameters:
                owned_uids.add(variable.uid)
        mapped_uids: set[int] = set(
            variable.uid for variable in model.external_mapping.values() if variable is not None)
        removable: set[int] = set(
            uid for uid in candidates if uid not in mapped_uids and uid in owned_uids)

        # The root keeps its interface: only the ports drawn inside it change.
        # A block drops a candidate port when every reader of it is inside the
        # block itself, so no cable leaves the port.
        for block in all_blocks:
            if block is model or removable.isdisjoint(variable.uid for variable in block.out_vars):
                pass
            else:
                inner_count: dict[int, int] = dict()
                inner: Block
                for inner in block.get_all_blocks():
                    if inner is block:
                        pass
                    else:
                        for variable in inner.in_vars:
                            inner_count[variable.uid] = inner_count.get(variable.uid, 0) + 1
                retained: list[Var] = list(
                    variable for variable in block.out_vars
                    if variable.uid not in removable
                    or read_count.get(variable.uid, 0) != inner_count.get(variable.uid, 0))
                retained_uids: set[int] = set(variable.uid for variable in retained)
                dropped: list[Var] = list(
                    variable for variable in block.out_vars if variable.uid not in retained_uids)
                for variable in dropped:
                    if variable.uid in natively_read:
                        # PowerFactory cables this output to native equipment
                        # that the built model does not drive from it.
                        logger.add_info(msg="DGS output read only by an unimplemented native input",
                                        device=block.name, value=variable.name)
                    else:
                        pass
                removed += len(dropped)
                block.out_vars = retained
    return removed
