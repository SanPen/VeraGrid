# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Inspect instance-scoped DGS signal identities without constructing VeraGrid models."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.blkdiv import BlkDiv
from VeraGridEngine.IO.dgs.devices.controls.blkfrom import BlkFrom
from VeraGridEngine.IO.dgs.devices.controls.blkgoto import BlkGoto
from VeraGridEngine.IO.dgs.devices.controls.blkmul import BlkMul
from VeraGridEngine.IO.dgs.devices.controls.blkref import BlkRef
from VeraGridEngine.IO.dgs.devices.controls.blksig import BlkSig
from VeraGridEngine.IO.dgs.devices.controls.blkslot import BlkSlot
from VeraGridEngine.IO.dgs.devices.controls.blksum import BlkSum
from VeraGridEngine.IO.dgs.devices.controls.blkswt import BlkSwt
from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl
from VeraGridEngine.IO.dgs.devices.controls.elmphi import ElmPhi
from VeraGridEngine.IO.dgs.devices.measurements.staimea import StaImea
from VeraGridEngine.IO.dgs.devices.measurements.stapqmea import StaPqmea
from VeraGridEngine.IO.dgs.devices.measurements.stavmea import StaVmea


import re
from collections import deque
from enum import Enum, auto
from typing import TYPE_CHECKING

from VeraGridEngine.IO.dgs.parser.graphical.dgs_graphical_interfaces import (
    DgsGraphicalConnectorKind, normalize_graph_signal_name, normalize_dgs_pointer_id, blk_sum_signal_specs, build_sum_runtime_input_index_by_connector,
    collect_graphical_operator_signal_specs, get_graphical_switch_signal_specs,
)
from VeraGridEngine.IO.dgs.parser.graphical.dgs_graphical_routing import (
    DgsGraphicalRoutingResolver, build_graphical_node_scopes,
    build_graphical_reference_owner_candidates,
)


if TYPE_CHECKING:
    from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
else:
    pass


class DgsVariableCategory(Enum):
    """Declaration categories; graphical connector ordinals remain category-local."""
    INPUT = auto()
    OUTPUT = auto()
    LOWER_LIMIT = auto()
    UPPER_LIMIT = auto()
    STATE = auto()
    INTERNAL = auto()
    PARAMETER = auto()


class DgsRelationKind(Enum):
    """Evidence establishing identity, distinct from mathematical dependence."""
    CABLE = auto()
    ROUTE = auto()
    SLOT = auto()
    SIGNAL_ALIAS = auto()
    INTERNAL_SIGNAL = auto()
    DISCONNECTED_INPUT = auto()
    STATE_ALIAS = auto()
    INTERNAL_ALIAS = auto()
    DECLARATION_ALIAS = auto()
    FRAME_SIGNAL_ALIAS = auto()
    DEPENDENCY = auto()


class DgsConnectionIssue(Enum):
    """Unresolved source evidence and invalid connection groups."""
    MISSING_REFERENCE = auto()
    RECURSIVE_INSTANCE = auto()
    AMBIGUOUS_SCOPE = auto()
    INVALID_PORT = auto()
    INTERFACE_MISMATCH = auto()
    UNRESOLVED_ALIAS = auto()
    AMBIGUOUS_ROUTE = auto()
    MULTIPLE_PRODUCERS = auto()
    UNKNOWN_NATIVE_INTERFACE = auto()
    MISSING_PRODUCER = auto()
    DUPLICATE_CABLE = auto()
    AMBIGUOUS_FALLBACK = auto()
    INVALID_PORT_WIDTH = auto()
    INVALID_REFERENCE_ALIAS = auto()
    MISSING_ENDPOINT_REFERENCE = auto()


class DgsDynamicVariable:
    """One declaration in one concrete expansion of a DGS definition."""
    __slots__ = ('instance_path', 'definition_id', 'category', 'position', 'name', 'producer')

    def __init__(self, instance_path: tuple[str, ...], definition_id: str,
                 category: DgsVariableCategory, position: int, name: str,
                 producer: bool = False) -> None:
        """Keep source identity independent of any future symbolic UID.

        :param instance_path: Root and nested instance FIDs.
        :param definition_id: Source definition or native equipment FID.
        :param category: Declaration namespace.
        :param position: Scalar declaration ordinal.
        :param name: Source spelling for inspection.
        :param producer: Whether this declaration owns an executable value.
        :return: None.
        """
        self.instance_path: tuple[str, ...] = instance_path
        self.definition_id: str = definition_id
        self.category: DgsVariableCategory = category
        self.position: int = position
        self.name: str = name
        self.producer: bool = producer


class DgsDynamicRelation:
    """A scalar relation, retaining the exact records responsible for it."""
    __slots__ = ('left', 'right', 'source', 'target', 'kind', 'source_ids', 'instance_path')

    def __init__(self, left: int, right: int, kind: DgsRelationKind,
                 source_ids: tuple[str, ...], instance_path: tuple[str, ...]) -> None:
        """Describe a relation using variable indices in its owning map.

        :param left: Source for signal connections; first alias or equation result otherwise.
        :param right: Target for signal connections; second alias or dependency otherwise.
        :param kind: Identity evidence or dependency.
        :param source_ids: Supporting DGS record FIDs.
        :param instance_path: Context in which evidence was interpreted.
        :return: None.
        """
        self.left: int = left
        self.right: int = right
        # Direction belongs to the connection, not to a declaration category:
        # a parent input supplies its child input, and a child output supplies
        # its parent output. State aliases are identity evidence only.
        self.source: int | None
        self.target: int | None
        if kind in (DgsRelationKind.CABLE, DgsRelationKind.ROUTE, DgsRelationKind.SLOT, DgsRelationKind.SIGNAL_ALIAS, DgsRelationKind.INTERNAL_SIGNAL, DgsRelationKind.DISCONNECTED_INPUT):
            self.source = left
            self.target = right
        else:
            self.source = None
            self.target = None
        self.kind: DgsRelationKind = kind
        self.source_ids: tuple[str, ...] = source_ids
        self.instance_path: tuple[str, ...] = instance_path


class DgsDynamicDiagnostic:
    """A source problem which must not be repaired by guessing a connection."""
    __slots__ = ('issue', 'instance_path', 'source_ids', 'message')

    def __init__(self, issue: DgsConnectionIssue, instance_path: tuple[str, ...],
                 source_ids: tuple[str, ...], message: str) -> None:
        """Retain a contextual diagnostic without interrupting other roots.

        :param issue: Machine-readable problem category.
        :param instance_path: Affected expansion.
        :param source_ids: Relevant source objects.
        :param message: Human-readable explanation.
        :return: None.
        """
        self.issue: DgsConnectionIssue = issue
        self.instance_path: tuple[str, ...] = instance_path
        self.source_ids: tuple[str, ...] = source_ids
        self.message: str = message


class DgsNativeSignalBinding:
    """A native interface and its physical reference, without equating measured quantities."""
    __slots__ = ('instance_path', 'equipment_id', 'equipment_class', 'physical_reference_ids')

    def __init__(self, instance_path: tuple[str, ...], equipment: DGSElement,
                 physical_reference_ids: tuple[str, ...]) -> None:
        """Keep native semantics available to subsequent model constructors.

        :param instance_path: Native interface instance.
        :param equipment: Exact native record.
        :param physical_reference_ids: Exported measurement source references.
        :return: None.
        """
        self.instance_path: tuple[str, ...] = instance_path
        self.equipment_id: str = equipment.ID
        self.equipment_class: str = equipment.element_type
        self.physical_reference_ids: tuple[str, ...] = physical_reference_ids


class DgsDynamicConnectionGroup:
    """One identity group with declaration roles and directed source evidence."""
    __slots__ = ('members', 'input_variables', 'output_variables', 'producer_variables',
                 'connection_indices', 'alias_indices')

    def __init__(self, members: tuple[int, ...], input_variables: tuple[int, ...],
                 output_variables: tuple[int, ...], producer_variables: tuple[int, ...],
                 connection_indices: tuple[int, ...], alias_indices: tuple[int, ...]) -> None:
        """Preserve signal direction without selecting an arbitrary group output.

        :param members: All variable indices sharing identity, including states.
        :param input_variables: Input declarations, including limit inputs.
        :param output_variables: Output declarations; these may be boundary aliases.
        :param producer_variables: Independently assigned executable values.
        :param connection_indices: Directed signal indices in the map's relations.
        :param alias_indices: Undirected identity indices in the map's relations.
        :return: None.
        """
        self.members: tuple[int, ...] = members
        self.input_variables: tuple[int, ...] = input_variables
        self.output_variables: tuple[int, ...] = output_variables
        self.producer_variables: tuple[int, ...] = producer_variables
        self.connection_indices: tuple[int, ...] = connection_indices
        self.alias_indices: tuple[int, ...] = alias_indices


class DgsDynamicConnectionMap:
    """Authoritative source connection plan applied by DgsVariableBindings."""
    __slots__ = ('variables', 'relations', 'groups', 'group_details', 'group_by_variable',
                 'diagnostics', 'native_bindings', 'graphical_nodes', 'unresolved_inputs', 'slot_signals', 'signal_aliases',
                 '_variables_by_root', '_relations_by_root')

    def __init__(self, variables: tuple[DgsDynamicVariable, ...],
                 relations: tuple[DgsDynamicRelation, ...], groups: tuple[tuple[int, ...], ...],
                 group_by_variable: tuple[int, ...], diagnostics: tuple[DgsDynamicDiagnostic, ...],
                 native_bindings: tuple[DgsNativeSignalBinding, ...],
                 group_details: tuple[DgsDynamicConnectionGroup, ...],
                 graphical_nodes: dict[tuple[str, ...], tuple[str, ...]] | None = None,
                 unresolved_inputs: dict[tuple[str, ...], tuple[str, ...]] | None = None,
                 slot_signals: dict[tuple[tuple[str, ...], DgsVariableCategory], tuple[str, ...]] | None = None,
                 signal_aliases: dict[int, tuple[str, ...]] | None = None) -> None:
        """Expose a deterministic snapshot, including singleton groups.

        :param variables: All instance declarations.
        :param relations: Identity evidence and mathematical dependencies.
        :param groups: Connected variable indices in stable source order.
        :param group_by_variable: Group index for each variable.
        :param diagnostics: Incomplete or contradictory evidence.
        :param native_bindings: Native interface provenance.
        :param group_details: Declaration roles and directed evidence for each group.
        :param graphical_nodes: Validated diagram membership per occurrence.
        :param unresolved_inputs: Live signals whose exported producer is absent.
        :param slot_signals: Public cable labels at each concrete slot endpoint.
        :param signal_aliases: Scalar cable labels associated with source declarations.
        :return: None.
        """
        self.variables: tuple[DgsDynamicVariable, ...] = variables
        self.relations: tuple[DgsDynamicRelation, ...] = relations
        self.groups: tuple[tuple[int, ...], ...] = groups
        self.group_details: tuple[DgsDynamicConnectionGroup, ...] = group_details
        self.group_by_variable: tuple[int, ...] = group_by_variable
        self.diagnostics: tuple[DgsDynamicDiagnostic, ...] = diagnostics
        self.native_bindings: tuple[DgsNativeSignalBinding, ...] = native_bindings
        self.graphical_nodes: dict[tuple[str, ...], tuple[str, ...]] = dict() if graphical_nodes is None else graphical_nodes
        self.unresolved_inputs: dict[tuple[str, ...], tuple[str, ...]] = dict() if unresolved_inputs is None else unresolved_inputs
        self.slot_signals: dict[tuple[tuple[str, ...], DgsVariableCategory], tuple[str, ...]] = dict() if slot_signals is None else slot_signals
        self.signal_aliases: dict[int, tuple[str, ...]] = dict() if signal_aliases is None else signal_aliases
        # Built on first use: every parser assembly asks for its own subtree.
        self._variables_by_root: dict[str, list[int]] | None = None
        self._relations_by_root: dict[str, list[int]] | None = None

    def variable_indices_under(self, prefix: tuple[str, ...]) -> list[int]:
        """Return the variables declared at or below one instance path, in order.

        :param prefix: Instance path of the owning assembly; empty selects all.
        :return: Indices into ``variables`` whose path starts with ``prefix``.
        """
        if len(prefix) == 0:
            return list(range(len(self.variables)))
        else:
            if self._variables_by_root is None:
                # Group by the first path element once; the map never changes.
                by_root: dict[str, list[int]] = dict()
                index: int
                for index in range(len(self.variables)):
                    path: tuple[str, ...] = self.variables[index].instance_path
                    by_root.setdefault(path[0] if len(path) > 0 else "", list()).append(index)
                self._variables_by_root = by_root
            else:
                pass
            return [index for index in self._variables_by_root.get(prefix[0], list())
                    if self.variables[index].instance_path[:len(prefix)] == prefix]

    def relation_indices_under(self, prefix: tuple[str, ...]) -> list[int]:
        """Return the relations recorded at or below one instance path, in order.

        :param prefix: Instance path of the owning assembly; empty selects all.
        :return: Indices into ``relations`` whose path starts with ``prefix``.
        """
        if len(prefix) == 0:
            return list(range(len(self.relations)))
        else:
            if self._relations_by_root is None:
                # Group by the first path element once; the map never changes.
                by_root: dict[str, list[int]] = dict()
                index: int
                for index in range(len(self.relations)):
                    path: tuple[str, ...] = self.relations[index].instance_path
                    by_root.setdefault(path[0] if len(path) > 0 else "", list()).append(index)
                self._relations_by_root = by_root
            else:
                pass
            return [index for index in self._relations_by_root.get(prefix[0], list())
                    if self.relations[index].instance_path[:len(prefix)] == prefix]

    def get_graphical_nodes(self, path: tuple[str, ...]) -> tuple[str, ...]:
        """Return validated diagram membership before constructing its children.

        :param path: Exact macro occurrence.
        :return: Source FIDs belonging to that occurrence.
        :raises ValueError: If the occurrence has invalid endpoints or recursive containment.
        """
        diagnostic: DgsDynamicDiagnostic
        for diagnostic in self.diagnostics:
            # A recursive occurrence can have no materializable children. It
            # must remain an error rather than looking like a formula-only leaf.
            if diagnostic.instance_path == path and diagnostic.issue in (
                    DgsConnectionIssue.MISSING_ENDPOINT_REFERENCE, DgsConnectionIssue.RECURSIVE_INSTANCE):
                raise ValueError(diagnostic.message)
            else:
                pass
        return self.graphical_nodes.get(path, tuple())


class _Instance:
    """Temporary lookup for one concrete interface and its scalar declarations."""
    __slots__ = ('path', 'definition_id', 'ports', 'symbols', 'categories')

    def __init__(self, path: tuple[str, ...], definition_id: str) -> None:
        """Initialize per-instance lookup tables.

        :param path: Concrete expansion path.
        :param definition_id: Referenced definition or equipment.
        :return: None.
        """
        self.path: tuple[str, ...] = path
        self.definition_id: str = definition_id
        self.ports: dict[tuple[DgsVariableCategory, int], tuple[int, ...]] = dict()
        self.symbols: dict[str, list[int]] = dict()
        self.categories: dict[DgsVariableCategory, list[int]] = dict()


def _interface_groups(declarations: list[str], groups: list[str]) -> list[str]:
    """Retain vector groups only while they describe the current declarations.

    :param declarations: Current scalar interface, possibly edited after parsing.
    :param groups: Original connector grouping preserved by the reader.
    :return: Consistent grouped or scalar declaration order.
    """
    flattened: list[str] = list(name.strip() for group in groups for name in group.split(';'))
    if flattened == declarations:
        return groups
    else:
        return declarations


def get_reference_alias_pairs(reference: BlkRef, definition: BlkDef,
                              category: DgsVariableCategory) -> tuple[tuple[str, str], ...]:
    """Decode one exported positional reference alias in the source layer.

    :param reference: Source reference carrying the alias list.
    :param definition: Referenced source definition.
    :param category: State or internal namespace.
    :return: Child declaration and enclosing symbol pairs.
    """
    declarations: list[str]
    aliases: list[str]
    label: str
    if category == DgsVariableCategory.STATE:
        declarations, aliases, label = definition.states, reference.states, 'state'
    else:
        declarations, aliases, label = definition.internals, reference.internals, 'internal'
    if aliases and len(aliases) != len(declarations):
        raise ValueError(f'Graphical BlkRef {label} bindings do not match the referenced definition: {reference.ID}')
    else:
        return tuple((name.strip(), alias.strip()) for name, alias in zip(declarations, aliases))


def _source_distances(adjacency: dict[str, set[str]], start: str) -> dict[str, int]:
    """Compute shortest distances for deterministic source-only alias ranking.

    :param adjacency: Scoped physical and routing edges.
    :param start: Consumer or macro boundary FID.
    :return: Distance by reachable source FID.
    """
    distances: dict[str, int] = dict(((start, 0),))
    pending: deque[str] = deque((start,))
    while pending:
        current: str = pending.popleft()
        neighbor: str
        for neighbor in adjacency.get(current, set()):
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                pending.append(neighbor)
            else:
                pass
    return distances


class _ConnectionBuilder:
    """Reconstruct source relationships before any symbolic model exists."""
    __slots__ = ('circuit', 'elements', 'definitions', 'scopes', 'owners', 'variables',
                 'relations', 'diagnostics', 'native_bindings', 'visited_definitions', 'visited_references',
                 'equipment_instances', 'node_sets', 'resolvers', 'boundary_definitions', 'graphical_nodes', 'unresolved_inputs', 'slot_signals', 'signal_aliases',
                 '_cables_by_node', '_references_by_boundary', '_cable_records')

    def __init__(self, circuit: DgsCircuit) -> None:
        """Index source evidence without mutating its records.

        :param circuit: Parsed DGS tables.
        :return: None.
        """
        self.graphical_nodes: dict[tuple[str, ...], tuple[str, ...]] = dict()
        self.unresolved_inputs: dict[tuple[str, ...], tuple[str, ...]] = dict()
        self.slot_signals: dict[tuple[tuple[str, ...], DgsVariableCategory], tuple[str, ...]] = dict()
        self.signal_aliases: dict[int, tuple[str, ...]] = dict()
        self.circuit: DgsCircuit = circuit
        self.elements: dict[str, DGSElement] = circuit.build_dgs_element_index()
        self.definitions: dict[str, BlkDef] = {item.ID: item for item in circuit.blkdefs}
        self.scopes: dict[str, set[str]] = build_graphical_node_scopes(circuit)
        self.owners: dict[str, set[str]] = build_graphical_reference_owner_candidates(circuit)
        self.variables: list[DgsDynamicVariable] = list()
        self.relations: list[DgsDynamicRelation] = list()
        self.diagnostics: list[DgsDynamicDiagnostic] = list()
        self.native_bindings: list[DgsNativeSignalBinding] = list()
        self.visited_definitions: set[str] = set()
        self.visited_references: set[str] = set()
        self.equipment_instances: dict[tuple[str, ...], _Instance] = dict()
        # Topology belongs to definitions and can be reused by their many
        # concrete instances. Runtime variables are always created afresh.
        self.node_sets: dict[str, set[str]] = dict()
        self.resolvers: dict[tuple[str, tuple[str, ...]], DgsGraphicalRoutingResolver] = dict()
        self.boundary_definitions: set[str] = set(
            identifier for cable in circuit.blksigs
            for identifier in (normalize_dgs_pointer_id(cable.pnodfrom), normalize_dgs_pointer_id(cable.pnodto))
            if identifier in self.definitions)
        # Repeated equipment instances share source cables. Index their exact
        # endpoints once instead of scanning all cables for every expanded slot.
        self._cables_by_node: dict[str, list[BlkSig]] = dict()
        cable: BlkSig
        endpoint: str
        for cable in circuit.blksigs:
            for endpoint in set((normalize_dgs_pointer_id(cable.pnodfrom),
                                 normalize_dgs_pointer_id(cable.pnodto))):
                self._cables_by_node.setdefault(endpoint, list()).append(cable)
        self._references_by_boundary: dict[str, list[BlkRef]] = dict()
        reference: BlkRef
        for reference in circuit.blkrefs:
            neighbors: set[str] = set()
            for cable in self._cables_by_node.get(reference.ID, list()):
                neighbors.update((normalize_dgs_pointer_id(cable.pnodfrom),
                                  normalize_dgs_pointer_id(cable.pnodto)))
            for endpoint in neighbors:
                self._references_by_boundary.setdefault(endpoint, list()).append(reference)
        # Every macro occurrence walks all cables by signal name and endpoints;
        # normalise them once: (cable, signal name, source FID, target FID).
        self._cable_records: list[tuple[BlkSig, str, str, str]] = list()
        for cable in circuit.blksigs:
            self._cable_records.append((cable, normalize_graph_signal_name(cable.loc_name),
                                        normalize_dgs_pointer_id(cable.pnodfrom),
                                        normalize_dgs_pointer_id(cable.pnodto)))

    def declare(self, instance: _Instance, category: DgsVariableCategory,
                declarations: list[str], producers: set[str]) -> None:
        """Retain vector connector boundaries while assigning scalar identities.

        :param instance: Owning instance.
        :param category: Declaration category.
        :param declarations: Comma-separated groups already split by the reader.
        :param producers: Names proven to own executable values.
        :return: None.
        """
        scalar_position: int = 0
        group_position: int
        group: str
        for group_position, group in enumerate(declarations):
            members: list[int] = list()
            name: str
            for name in group.split(';'):
                name = name.strip()
                if name and name != '*':
                    index: int = len(self.variables)
                    previous: list[int] = instance.symbols.get(name, list())
                    self.variables.append(DgsDynamicVariable(instance.path, instance.definition_id,
                        category, scalar_position, name, name in producers and not previous))
                    if previous and all(self.variables[item].category != category for item in previous):
                        # A state may also be declared as an output. Those are
                        # two interface roles of the same local DSL symbol.
                        self.relations.append(DgsDynamicRelation(previous[0], index,
                            DgsRelationKind.DECLARATION_ALIAS, (instance.definition_id,), instance.path))
                    else:
                        instance.symbols.setdefault(name, list()).append(index)
                    instance.categories.setdefault(category, list()).append(index)
                    members.append(index)
                    scalar_position += 1
                else:
                    pass
            instance.ports[category, group_position] = tuple(members)

    def definition_instance(self, definition: BlkDef, path: tuple[str, ...]) -> _Instance:
        """Declare variables and record direct DSL assignment dependencies.

        :param definition: Source interface and equations.
        :param path: Concrete expansion identity.
        :return: Interface lookups for this instance.
        """
        instance: _Instance = _Instance(path, definition.ID)
        assignments: list[tuple[str, str]] = list()
        equation: str
        for equation in definition.equations_raw:
            match: re.Match[str] | None = re.match(r'^\s*([A-Za-z_]\w*)\s*(?:\.\s*)?=(?!=)(.*)$', equation)
            if match is not None:
                assignments.append((match.group(1), match.group(2)))
            else:
                pass
        producers: set[str] = set(name for name, expression in assignments)
        category: DgsVariableCategory
        declarations: list[str]
        for category, declarations in (
            (DgsVariableCategory.INPUT, _interface_groups(definition.inputs, definition.input_groups)),
            (DgsVariableCategory.OUTPUT, _interface_groups(definition.outputs, definition.output_groups)),
            (DgsVariableCategory.LOWER_LIMIT, definition.lower_limit_inputs),
            (DgsVariableCategory.UPPER_LIMIT, definition.upper_limit_inputs),
            (DgsVariableCategory.STATE, definition.states),
            (DgsVariableCategory.INTERNAL, definition.internals),
            (DgsVariableCategory.PARAMETER, definition.params),
        ):
            self.declare(instance, category, declarations, producers)
        # Mathematical dependence never establishes a shared signal identity.
        target: str
        expression: str
        for target, expression in assignments:
            targets: list[int] = instance.symbols.get(target, list())
            symbol: str
            for symbol in sorted(set(re.findall(r'\b[A-Za-z_]\w*\b', expression))):
                sources: list[int] = instance.symbols.get(symbol, list())
                if len(targets) == 1 and len(sources) == 1:
                    self.relations.append(DgsDynamicRelation(targets[0], sources[0],
                        DgsRelationKind.DEPENDENCY, (definition.ID,), path))
                else:
                    pass
        return instance

    def relate(self, left: tuple[int, ...], right: tuple[int, ...],
               kind: DgsRelationKind, evidence: tuple[str, ...], path: tuple[str, ...]) -> None:
        """Record identity only for complete interfaces of equal width.

        :param left: Source scalar variables.
        :param right: Destination scalar variables.
        :param kind: Evidence kind.
        :param evidence: Source record FIDs.
        :param path: Resolution context.
        :return: None.
        """
        if not left or len(left) != len(right):
            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INTERFACE_MISMATCH,
                path, evidence, f'DGS cable {evidence[0]} has incompatible executable port widths: {len(left)} -> {len(right)}'))
        else:
            first: int
            second: int
            for first, second in zip(left, right):
                self.relations.append(DgsDynamicRelation(first, second, kind, evidence, path))

    def bind_slot(self, declared: tuple[int, ...], concrete: tuple[int, ...],
                  category: DgsVariableCategory, evidence: tuple[str, ...],
                  path: tuple[str, ...]) -> None:
        """Orient a slot input inward and an equipment output outward.

        :param declared: Variables on the frame slot interface.
        :param concrete: Variables of the associated equipment instance.
        :param category: Input or output declaration side.
        :param evidence: Slot and equipment FIDs.
        :param path: Containing frame context.
        :return: None.
        """
        if category == DgsVariableCategory.OUTPUT:
            self.relate(concrete, declared, DgsRelationKind.SLOT, evidence, path)
        else:
            self.relate(declared, concrete, DgsRelationKind.SLOT, evidence, path)

    def alias(self, parent: _Instance, child: _Instance,
              category: DgsVariableCategory, kind: DgsRelationKind, reference_id: str) -> None:
        """Bind positional child declarations to unambiguous parent symbols.

        :param parent: Containing namespace.
        :param child: Instantiated macro namespace.
        :param category: Child declaration category.
        :param kind: Association kind.
        :param reference_id: BlkRef providing the association.
        :return: None.
        """
        reference: DGSElement | None = self.elements.get(reference_id, None)
        definition: BlkDef | None = self.definitions.get(child.definition_id, None)
        if isinstance(reference, BlkRef) and definition is not None:
            try:
                pairs: tuple[tuple[str, str], ...] = get_reference_alias_pairs(reference, definition, category)
            except ValueError as error:
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INVALID_REFERENCE_ALIAS,
                    child.path[:-1], (reference_id,), str(error)))
            else:
                child_name: str
                parent_name: str
                for child_name, parent_name in pairs:
                    members: list[int] = child.symbols.get(child_name, list())
                    matches: list[int] = parent.symbols.get(parent_name, list())
                    if len(members) == 1 and len(matches) == 1:
                        self.relate((members[0],), (matches[0],), kind, (reference_id,), parent.path)
                    else:
                        self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.UNRESOLVED_ALIAS,
                            child.path, (reference_id,), f'Parent alias {parent_name!r} has {len(matches)} declarations'))
        else:
            pass

    def native_instance(self, element: DGSElement, slot: BlkSlot,
                        path: tuple[str, ...]) -> _Instance:
        """Retain the explicit slot interface without guessing hidden native pins.

        :param element: Native equipment or measurement.
        :param slot: Exported native interface.
        :param path: Concrete equipment interface.
        :return: Declared native interface.
        """
        instance: _Instance = _Instance(path, element.ID)
        self.declare(instance, DgsVariableCategory.INPUT, slot.inputs, set())
        self.declare(instance, DgsVariableCategory.OUTPUT, slot.outputs,
                     set(name.strip() for group in slot.outputs for name in group.split(';')))
        references: tuple[str, ...]
        if isinstance(element, StaVmea):
            references = tuple(normalize_dgs_pointer_id(item) for item in (element.pbusbar, element.pbusbar2) if normalize_dgs_pointer_id(item))
        elif isinstance(element, (StaImea, StaPqmea)):
            references = (normalize_dgs_pointer_id(element.pcubic),)
        elif isinstance(element, ElmPhi):
            references = (normalize_dgs_pointer_id(element.pbusbar),)
        else:
            references = tuple()
        self.native_bindings.append(DgsNativeSignalBinding(path, element, references))
        if not slot.inputs and not slot.outputs:
            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.UNKNOWN_NATIVE_INTERFACE,
                path, (slot.ID, element.ID), 'Native interface is not declared in the slot'))
        else:
            pass
        return instance

    def slot_instance(self, slot: BlkSlot, equipment_id: str, path: tuple[str, ...],
                      stack: tuple[str, ...]) -> _Instance:
        """Resolve the slot to its concrete DSL, composite or native instance.

        :param slot: Frame slot record.
        :param equipment_id: Associated equipment FID.
        :param path: Frame expansion plus slot FID.
        :param stack: Active definition recursion stack.
        :return: Slot interface, joined to its concrete equipment when available.
        """
        equipment: DGSElement | None = self.elements.get(equipment_id, None)
        equipment_path: tuple[str, ...] = path[:-1] + (equipment_id,)
        actual: _Instance | None = self.equipment_instances.get(equipment_path, None)
        if actual is not None:
            # Two slots may reference the same actual equipment. Only the slot
            # interfaces are distinct; its states and producers are instantiated once.
            pass
        elif isinstance(equipment, (ElmDsl, ElmComp)):
            actual = self.expand(normalize_dgs_pointer_id(equipment.typ_id), equipment_path, stack,
                                 equipment if isinstance(equipment, ElmComp) else None)
        elif equipment is not None:
            actual = self.native_instance(equipment, slot, equipment_path)
        else:
            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_REFERENCE,
                path, (slot.ID, equipment_id), 'Slot has no exported equipment instance'))
        if actual is not None:
            self.equipment_instances[equipment_path] = actual
        else:
            pass
        instance: _Instance = _Instance(path, slot.ID)
        category: DgsVariableCategory
        names: list[str]
        # The limit connectors are slot ports too: a frame cable can end on them.
        for category, names in ((DgsVariableCategory.INPUT, slot.inputs), (DgsVariableCategory.OUTPUT, slot.outputs),
                                (DgsVariableCategory.LOWER_LIMIT, slot.lower_limit_inputs),
                                (DgsVariableCategory.UPPER_LIMIT, slot.upper_limit_inputs)):
            if not names and actual is not None:
                # An undeclared slot delegates its interface to its exact instance.
                instance.categories[category] = actual.categories.get(category, list())
                port: tuple[DgsVariableCategory, int]
                variables: tuple[int, ...]
                for port, variables in actual.ports.items():
                    if port[0] == category:
                        instance.ports[port] = variables
                    else:
                        pass
            else:
                self.declare(instance, category, names, set())
                if actual is not None:
                    declared: list[int] = instance.categories.get(category, list())
                    concrete: list[int] = actual.categories.get(category, list())
                    shared_names: set[str] = set(self.variables[index].name for index in declared) & set(
                        self.variables[index].name for index in concrete)
                    # A generic slot may retain a vector declaration after a
                    # scalar DSL model is attached. Native cable ordinals can
                    # prove that the concrete DSL connector layout is used.
                    # Require identical scalar order and a cable which cannot
                    # address the declared grouping; never guess native pins.
                    concrete_layout: bool = False
                    if (isinstance(equipment, ElmDsl)
                            and tuple(self.variables[index].name for index in declared)
                            == tuple(self.variables[index].name for index in concrete)):
                        declared_port_count: int = sum(1 for port in instance.ports if port[0] == category)
                        cable: BlkSig
                        for cable in self.circuit.blksigs:
                            if category == DgsVariableCategory.INPUT:
                                endpoint: str = normalize_dgs_pointer_id(cable.pnodto)
                                ordinal: int = cable.inodto
                            else:
                                endpoint = normalize_dgs_pointer_id(cable.pnodfrom)
                                ordinal = cable.inodfrom
                            if (endpoint == slot.ID and ordinal >= declared_port_count
                                    and (category, ordinal) in actual.ports):
                                concrete_layout = True
                            else:
                                pass
                    else:
                        pass
                    if concrete_layout:
                        declared_by_concrete: dict[int, int] = dict(zip(concrete, declared))
                        for port, variables in actual.ports.items():
                            if port[0] == category:
                                instance.ports[port] = tuple(declared_by_concrete[index] for index in variables)
                            else:
                                pass
                    else:
                        pass
                    if (category == DgsVariableCategory.OUTPUT
                            and len(declared) == len(concrete) and not shared_names):
                        if declared:
                            self.bind_slot(tuple(declared), tuple(concrete), category,
                                           (slot.ID, equipment_id), path)
                        else:
                            pass
                    else:
                        # Slots can hide or reorder controller inputs. Resolve
                        # these private names only within the proven instance.
                        # Native output aliases retain the ordered output
                        # contract above, as in the existing import workflow.
                        member: int
                        for member in declared:
                            matches: list[int] = list(index for index in concrete
                                if self.variables[index].name == self.variables[member].name)
                            if len(matches) == 1:
                                self.bind_slot((member,), (matches[0],), category,
                                               (slot.ID, equipment_id), path)
                            else:
                                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INTERFACE_MISMATCH,
                                    path, (slot.ID, equipment_id),
                                    f'No unique concrete slot variable for {self.variables[member].name!r}'))
                else:
                    pass
        return instance

    def select_nodes(self, definition_id: str, path: tuple[str, ...]) -> set[str]:
        """Propagate ownership through cables, never through another definition boundary.

        :param definition_id: Current definition.
        :param path: Diagnostic context.
        :return: Nodes with proven membership in this definition.
        """
        cached: set[str] | None = self.node_sets.get(definition_id, None)
        if cached is not None:
            return set(cached)
        else:
            pass
        selected: set[str] = set((definition_id,))
        identifier: str
        scopes: set[str]
        for identifier, scopes in self.scopes.items():
            if scopes == set((definition_id,)):
                selected.add(identifier)
            else:
                pass
        for identifier, scopes in self.owners.items():
            if scopes == set((definition_id,)) and identifier not in self.scopes:
                selected.add(identifier)
            else:
                pass
        changed: bool = True
        while changed:
            before: int = len(selected)
            cable: BlkSig
            for cable in self.circuit.blksigs:
                first: str = normalize_dgs_pointer_id(cable.pnodfrom)
                second: str = normalize_dgs_pointer_id(cable.pnodto)
                if first in selected or second in selected or self.scopes.get(cable.ID, set()) == set((definition_id,)):
                    for identifier in (first, second):
                        constraints: set[str] | None = self.scopes.get(identifier, self.owners.get(identifier, None))
                        if not identifier or identifier in selected:
                            pass
                        elif identifier in self.definitions:
                            pass
                        elif constraints is None or definition_id in constraints:
                            selected.add(identifier)
                        else:
                            pass
                else:
                    pass
            changed = len(selected) != before
        self.node_sets[definition_id] = set(selected)
        return selected

    def endpoint(self, cable: BlkSig, source: bool, nodes: dict[str, _Instance],
                 definition_id: str, path: tuple[str, ...]) -> tuple[int, ...]:
        """Interpret connector kind and ordinal in the exact endpoint interface.

        :param cable: Direct or resolved source wire.
        :param source: Select the producing endpoint.
        :param nodes: Instances in this macro.
        :param definition_id: Macro boundary FID.
        :param path: Diagnostic context.
        :return: Ordered scalar variables, empty when unresolved.
        """
        identifier: str = normalize_dgs_pointer_id(cable.pnodfrom if source else cable.pnodto)
        code: int = cable.iconfrom if source else cable.iconto
        position: int = cable.inodfrom if source else cable.inodto
        category: DgsVariableCategory
        if code == 1:
            category = DgsVariableCategory.INPUT
        elif code == 2:
            category = DgsVariableCategory.OUTPUT
        elif code == 3:
            category = DgsVariableCategory.LOWER_LIMIT
        elif code == 4:
            category = DgsVariableCategory.UPPER_LIMIT
        elif code == 0:
            category = DgsVariableCategory.OUTPUT if source else DgsVariableCategory.INPUT
            if identifier == definition_id:
                category = DgsVariableCategory.INPUT if source else DgsVariableCategory.OUTPUT
            else:
                pass
        else:
            category = DgsVariableCategory.INTERNAL
        expected: DgsVariableCategory = (DgsVariableCategory.INPUT if source else DgsVariableCategory.OUTPUT) if identifier == definition_id else (DgsVariableCategory.OUTPUT if source else category)
        if (source and category != expected) or (not source and identifier == definition_id and category != expected):
            message: str
            if not source:
                message = 'Graphical DGS cable targets an invalid root output'
            elif category == DgsVariableCategory.INTERNAL:
                message = 'Graphical DGS cable references an invalid source output'
            elif identifier == definition_id:
                message = 'Graphical DGS cable references an invalid root source connector'
            else:
                message = 'Graphical DGS cable references an invalid child source connector'
            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INVALID_PORT,
                path, (cable.ID, identifier), message))
            return tuple()
        else:
            pass
        node: _Instance | None = nodes.get(identifier, None)
        element: DGSElement | None = self.elements.get(identifier, None)
        if source and identifier == definition_id and category == DgsVariableCategory.INPUT and node is not None:
            # Graphical boundary pin numbers may be sparse. An explicit local
            # input label is authoritative, as in the executable DGS parser.
            labels: list[str] = list(normalize_graph_signal_name(name) for name in cable.loc_name.split(';'))
            labelled_members: list[int] = list()
            label: str
            for label in labels:
                matches: list[int] = list(index for index in node.categories.get(category, list())
                                          if self.variables[index].name == label)
                if len(matches) == 1:
                    labelled_members.append(matches[0])
                else:
                    pass
            if len(labelled_members) == len(labels):
                return tuple(labelled_members)
            else:
                pass
        else:
            pass
        if source and isinstance(element, (BlkSum, BlkMul, BlkDiv, BlkSwt)):
            output_count: int = 0 if node is None else len(node.categories.get(DgsVariableCategory.OUTPUT, list()))
            if output_count == 1 and position >= 0:
                position = 0
            elif node is not None:
                base: int = 4 if isinstance(element, BlkSum) else 3 if isinstance(element, BlkSwt) else len(node.categories.get(DgsVariableCategory.INPUT, list()))
                if base <= position < base + output_count:
                    position -= base
                else:
                    pass
            else:
                pass
        else:
            pass
        members: tuple[int, ...] = tuple() if node is None else node.ports.get((category, position), tuple())
        if not members:
            self.diagnostics.append(DgsDynamicDiagnostic(
                DgsConnectionIssue.UNKNOWN_NATIVE_INTERFACE if isinstance(element, BlkSlot) and (element.outputs if source else element.inputs) else DgsConnectionIssue.INVALID_PORT,
                path, (cable.ID, identifier), (f'DGS {"output" if source else "input"} ordinal {position} is outside BlkDef; ' if isinstance(element, BlkSlot) else '') + ('Graphical DGS cable references an invalid source output' if source else 'Graphical DGS cable targets an invalid root output' if identifier == definition_id else 'Graphical DGS cable targets an invalid input connector')))
        else:
            pass
        return members

    def bind_declared_native_commands(self, boundary: _Instance,
                                      nodes: dict[str, _Instance], slots: dict[str, str]) -> None:
        """Resolve missing native command cables from exact local slot declarations.

        :param boundary: Concrete equipment frame.
        :param nodes: Declared source slot interfaces.
        :param slots: Exact slot-to-equipment assignments.
        :return: None.
        """
        aliases: dict[str, tuple[str, ...]] = dict((
            ('cosref', ('cosref', 'cosphi')), ('sinref', ('sinref', 'sinphi')),
            ('ve', ('ve', 'EFD', 'efd', 'Vf')), ('pt', ('pt', 'PT'))))
        explicit: set[int] = set(relation.right for relation in self.relations
            if relation.instance_path == boundary.path and relation.source is not None)
        slot_id: str
        equipment_id: str
        for slot_id, equipment_id in slots.items():
            equipment: DGSElement | None = self.elements.get(equipment_id, None)
            target_node: _Instance | None = nodes.get(slot_id, None)
            if equipment is None or isinstance(equipment, (ElmDsl, ElmComp)) or target_node is None:
                pass
            else:
                target: int
                for target in target_node.categories.get(DgsVariableCategory.INPUT, list()):
                    name: str = self.variables[target].name
                    accepted: tuple[str, ...] = aliases.get(name, (name,))
                    candidates: list[int] = list()
                    producer_id: str
                    for producer_id in slots:
                        producer_equipment: DGSElement | None = self.elements.get(slots[producer_id], None)
                        if producer_id != slot_id and isinstance(producer_equipment, (ElmDsl, ElmComp)):
                            candidates.extend(index for index in nodes[producer_id].categories.get(DgsVariableCategory.OUTPUT, list())
                                              if self.variables[index].name in accepted)
                        else:
                            pass
                    if target in explicit:
                        pass
                    elif len(candidates) == 1:
                        self.relate((candidates[0],), (target,), DgsRelationKind.SIGNAL_ALIAS,
                            (self.variables[candidates[0]].definition_id, slot_id), boundary.path)
                    elif len(candidates) > 1:
                        self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_FALLBACK,
                            boundary.path, (slot_id,), f'Ambiguous native command producer {name}'))
                    else:
                        pass

    def bind_parent_signals(self, boundary: _Instance, nodes: dict[str, _Instance],
                            resolver: DgsGraphicalRoutingResolver) -> None:
        """Plan parent internal aliases and explicit disconnected input defaults.

        :param boundary: Enclosing source namespace.
        :param nodes: Proven executable diagram nodes.
        :param resolver: Scope-checked routing records.
        :return: None.
        """
        routed_names: set[str] = set()
        identifier: str
        for identifier in resolver.selected:
            element: DGSElement | None = self.elements.get(identifier, None)
            if isinstance(element, BlkFrom):
                routed_names.update(element.signals)
                cable: BlkSig
                # Only cables that start or end at this BlkFrom carry its name.
                for cable in self._cables_by_node.get(identifier, list()):
                    routed_names.add(normalize_graph_signal_name(cable.loc_name))
            else:
                pass
        # Parent internals by name, so each cable looks its parent up directly.
        internals_by_name: dict[str, list[int]] = dict()
        internal_index: int
        for internal_index in boundary.categories.get(DgsVariableCategory.INTERNAL, list()):
            internals_by_name.setdefault(self.variables[internal_index].name, list()).append(internal_index)
        connected: set[int] = set(relation.right for relation in self.relations
            if relation.instance_path == boundary.path and relation.source is not None)
        resolved_names: set[str] = set()
        unresolved: set[str] = set()
        cable: BlkSig
        name: str
        source_id: str
        target_id: str
        for cable, name, source_id, target_id in self._cable_records:
            parents: list[int] = internals_by_name.get(name, list())
            if len(parents) != 1 or name in resolved_names or (source_id not in nodes and target_id not in nodes):
                pass
            elif source_id in nodes and source_id != boundary.definition_id:
                sources: tuple[int, ...] = self.endpoint(cable, True, nodes, boundary.definition_id, boundary.path)
                if len(sources) == 1:
                    self.relate(sources, (parents[0],), DgsRelationKind.INTERNAL_SIGNAL, (cable.ID,), boundary.path)
                    resolved_names.add(name)
                else:
                    pass
            else:
                pass
        for cable, name, source_id, target_id in self._cable_records:
            parents = internals_by_name.get(name, list())
            if source_id or len(parents) != 1 or name in resolved_names or target_id not in nodes:
                pass
            else:
                targets: tuple[int, ...] = self.endpoint(cable, False, nodes, boundary.definition_id, boundary.path)
                if len(targets) != 1 or targets[0] in connected:
                    pass
                elif name in routed_names:
                    unresolved.add(name)
                else:
                    # The disconnected child input owns the held zero. The
                    # parent internal is an alias used by pending inc().
                    self.relate(targets, (parents[0],), DgsRelationKind.DISCONNECTED_INPUT, (cable.ID,), boundary.path)
                    resolved_names.add(name)
        self.unresolved_inputs[boundary.path] = tuple(sorted(unresolved))

    def resolve_fallbacks(self, boundary: _Instance, nodes: dict[str, _Instance],
                          resolver: DgsGraphicalRoutingResolver) -> None:
        """Resolve incomplete drawings once, within the proven source scope.

        :param boundary: Current macro interface.
        :param nodes: Exact source instances, without runtime variable objects.
        :param resolver: Validated routing scope and physical adjacency.
        :return: None.
        """
        # Alias sets come from the local routing records. Merge transitively
        # before ranking candidates, so source iteration order is irrelevant.
        aliases: dict[str, set[str]] = dict()
        identifier: str
        for identifier in sorted(resolver.selected):
            element: DGSElement | None = self.elements.get(identifier, None)
            if isinstance(element, (BlkFrom, BlkGoto)):
                labels: set[str] = set(element.signals)
                cable: BlkSig
                # Only cables that start or end at this routing node carry its labels.
                for cable in self._cables_by_node.get(identifier, list()):
                    labels.update(normalize_graph_signal_name(name) for name in cable.loc_name.split(';'))
                merged: set[str] = set(labels)
                label: str
                for label in labels:
                    merged.update(aliases.get(label, set()))
                for label in merged:
                    aliases[label] = merged
            else:
                pass
        adjacency: dict[str, set[str]] = dict(
            (identifier, set(neighbor for neighbor in resolver.adjacency.get(identifier, set())
                             if neighbor in resolver.selected)) for identifier in resolver.selected)
        routing_ids: list[str] = list(identifier for identifier in resolver.selected if identifier in resolver.nodes)
        left_id: str
        right_id: str
        for left_id in routing_ids:
            left_labels: set[str] = set()
            for label in resolver.nodes[left_id].signals:
                left_labels.update(aliases.get(label, set((label,))))
            for right_id in routing_ids:
                right_labels: set[str] = set()
                for label in resolver.nodes[right_id].signals:
                    right_labels.update(aliases.get(label, set((label,))))
                if left_labels & right_labels:
                    adjacency[left_id].add(right_id)
                else:
                    pass
        explicit: set[int] = set()
        relation: DgsDynamicRelation
        for relation in self.relations:
            if relation.instance_path == boundary.path and relation.source is not None:
                explicit.add(relation.right)
            else:
                pass
        # An invalid explicit edge must never be rescued by a matching name.
        for cable in self.circuit.blksigs:
            target_id: str = normalize_dgs_pointer_id(cable.pnodto)
            target_node: _Instance | None = nodes.get(target_id, None)
            if target_node is not None:
                category: DgsVariableCategory = DgsVariableCategory.OUTPUT if target_id == boundary.definition_id else DgsVariableCategory.INPUT
                if cable.iconto == 3:
                    category = DgsVariableCategory.LOWER_LIMIT
                elif cable.iconto == 4:
                    category = DgsVariableCategory.UPPER_LIMIT
                else:
                    pass
                explicit.update(target_node.ports.get((category, cable.inodto), tuple()))
            else:
                pass
        producers: list[tuple[str, int]] = list()
        node: _Instance
        for identifier, node in nodes.items():
            if node is not boundary:
                producers.extend((identifier, index) for index in node.categories.get(DgsVariableCategory.OUTPUT, list()))
            else:
                pass
        for identifier, node in nodes.items():
            categories: tuple[DgsVariableCategory, ...] = (DgsVariableCategory.OUTPUT,) if node is boundary else (
                DgsVariableCategory.INPUT, DgsVariableCategory.LOWER_LIMIT, DgsVariableCategory.UPPER_LIMIT)
            category: DgsVariableCategory
            for category in categories:
                target: int
                for target in node.categories.get(category, list()):
                    declaration: DgsDynamicVariable = self.variables[target]
                    if target in explicit or (node is boundary and declaration.producer):
                        pass
                    else:
                        distances: dict[str, int] = _source_distances(adjacency, identifier)
                        candidates: list[tuple[int, int, str, int]] = list()
                        producer_id: str
                        producer_index: int
                        for producer_id, producer_index in producers:
                            producer: DgsDynamicVariable = self.variables[producer_index]
                            if producer_id != identifier and aliases.get(declaration.name, set((declaration.name,))) & aliases.get(producer.name, set((producer.name,))):
                                candidates.append((0 if producer.name == declaration.name else 1,
                                    distances.get(producer_id, 10**9), producer_id, producer_index))
                            else:
                                pass
                        candidates.sort()
                        source: int | None = None
                        if len(candidates) > 1 and candidates[0][:2] == candidates[1][:2]:
                            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_FALLBACK,
                                boundary.path, (identifier,), 'Graphical DGS macro output has ambiguous producers' if node is boundary else 'Graphical DGS input has ambiguous producers'))
                        elif candidates:
                            source = candidates[0][3]
                        elif node is not boundary:
                            root_matches: list[int] = list(index for index in boundary.categories.get(DgsVariableCategory.INPUT, list())
                                if aliases.get(declaration.name, set((declaration.name,))) & aliases.get(self.variables[index].name, set((self.variables[index].name,))))
                            exact: list[int] = list(index for index in root_matches if self.variables[index].name == declaration.name)
                            if len(exact) == 1:
                                source = exact[0]
                            elif len(root_matches) == 1:
                                source = root_matches[0]
                            elif root_matches:
                                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_FALLBACK,
                                    boundary.path, (identifier,), f'Graphical DGS input has ambiguous root aliases: {declaration.name}'))
                            else:
                                pass
                        else:
                            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_PRODUCER,
                                boundary.path, (identifier,), f'Graphical DGS macro output has no producer or explicit equation: {declaration.name}'))
                        if source is not None:
                            self.relate((source,), (target,), DgsRelationKind.SIGNAL_ALIAS,
                                (self.variables[source].definition_id, identifier), boundary.path)
                        else:
                            pass

    def bind_frame_signal(self, frame: _Instance, cable: BlkSig,
                          consumers: tuple[int, ...], composite_id: str) -> None:
        """Associate a frame-local signal declaration with its exported cable.

        :param frame: Concrete containing frame, never another instance's namespace.
        :param cable: Resolved cable whose label declares the carried signal vector.
        :param consumers: Scalar cable destinations already resolved by connector.
        :param composite_id: Concrete ElmComp providing the frame instance.
        :return: None.
        """
        labels: list[str] = list(normalize_graph_signal_name(name) for name in cable.loc_name.split(';'))
        if len(labels) == len(consumers):
            position: int
            label: str
            for position, label in enumerate(labels):
                matches: list[int] = list(index for index in frame.categories.get(DgsVariableCategory.INTERNAL, list())
                                          if self.variables[index].name == label)
                if len(matches) == 1:
                    self.relations.append(DgsDynamicRelation(matches[0], consumers[position],
                        DgsRelationKind.FRAME_SIGNAL_ALIAS, (composite_id, frame.definition_id, cable.ID), frame.path))
                elif len(matches) > 1:
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.UNRESOLVED_ALIAS,
                        frame.path, (composite_id, cable.ID), f'Ambiguous frame-local signal declaration {label!r}'))
                else:
                    pass
        else:
            pass

    def expand(self, definition_id: str, path: tuple[str, ...], stack: tuple[str, ...],
               composite: ElmComp | None = None) -> _Instance:
        """Instantiate definitions recursively, then interpret their local evidence.

        :param definition_id: Exact definition to expand.
        :param path: Instance identity.
        :param stack: Definitions on the current recursion path.
        :param composite: Concrete slot assignments, when this is a frame.
        :return: Boundary instance, including partial declarations on failure.
        """
        definition: BlkDef | None = self.definitions.get(definition_id, None)
        if definition is None or definition_id in stack:
            self.diagnostics.append(DgsDynamicDiagnostic(
                DgsConnectionIssue.MISSING_REFERENCE if definition is None else DgsConnectionIssue.RECURSIVE_INSTANCE,
                path, (definition_id,), ('Missing definition' if definition is None else f'Recursive graphical BlkRef containment: {" -> ".join(stack[1:] + (definition_id,))}; references an enclosing macro definition')))
            return _Instance(path, definition_id)
        else:
            pass
        self.visited_definitions.add(definition_id)
        boundary: _Instance = self.definition_instance(definition, path)
        reference: BlkRef
        for reference in self._references_by_boundary.get(definition_id, list()):
            if normalize_dgs_pointer_id(reference.typ_id) in stack + (definition_id,):
                chain: tuple[str, ...] = stack[1:] + (definition_id, normalize_dgs_pointer_id(reference.typ_id))
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.RECURSIVE_INSTANCE,
                    path, (reference.ID,), f'Recursive graphical BlkRef containment: {" -> ".join(chain)}; references an enclosing macro definition'))
            else:
                pass
        selected: set[str] = self.select_nodes(definition_id, path)
        if composite is None and definition.isMacro == 1 and len(stack) <= 1:
            universe: set[str] = set(boundary.symbols)
            element: DGSElement
            for element in self.elements.values():
                if isinstance(element, (BlkFrom, BlkGoto)) and set(element.signals) & universe:
                    constraints: set[str] | None = self.scopes.get(element.ID, None)
                    if constraints is None or definition_id in constraints:
                        selected.add(element.ID)
                    else:
                        pass
                else:
                    pass
            cable: BlkSig
            for cable in self.circuit.blksigs:
                labels: set[str] = set(normalize_graph_signal_name(name) for name in cable.loc_name.split(';'))
                if labels & universe:
                    identifier: str
                    for identifier in (normalize_dgs_pointer_id(cable.pnodfrom), normalize_dgs_pointer_id(cable.pnodto)):
                        element: DGSElement | None = self.elements.get(identifier, None)
                        constraints: set[str] | None = self.scopes.get(identifier, self.owners.get(identifier, None))
                        if isinstance(element, (BlkRef, BlkFrom, BlkGoto, BlkSum, BlkDiv, BlkMul, BlkSwt)) and (constraints is None or definition_id in constraints):
                            selected.add(identifier)
                        else:
                            pass
                else:
                    pass
        else:
            pass
        slots: dict[str, str] = dict()
        if composite is not None:
            if len(composite.pblk) != len(composite.pelm):
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INTERFACE_MISMATCH,
                    path, (composite.ID,), 'pblk and pelm have different lengths'))
            else:
                pass
            slot_id: str | None
            equipment_id: str | None
            for slot_id, equipment_id in zip(composite.pblk, composite.pelm):
                if normalize_dgs_pointer_id(slot_id):
                    slots[normalize_dgs_pointer_id(slot_id)] = normalize_dgs_pointer_id(equipment_id)
                else:
                    # An element listed in a composite row whose frame slot is empty has no
                    # interface in the frame, so it carries no signal.
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_REFERENCE,
                        path, (composite.ID, normalize_dgs_pointer_id(equipment_id)),
                        'Composite element without a frame slot is ignored'))
            selected.update(slots)
            # Public labels classify native adapters; private slot names retain
            # the executable interface. Both come from the same source plan.
            slot_id: str
            for slot_id in slots:
                category: DgsVariableCategory
                for category in (DgsVariableCategory.INPUT, DgsVariableCategory.OUTPUT):
                    labels: list[str] = list()
                    cable: BlkSig
                    for cable in self._cables_by_node.get(slot_id, list()):
                        matches: bool = (category == DgsVariableCategory.INPUT and normalize_dgs_pointer_id(cable.pnodto) == slot_id and cable.iconto == 1) or (category == DgsVariableCategory.OUTPUT and normalize_dgs_pointer_id(cable.pnodfrom) == slot_id and cable.iconfrom == 2)
                        if matches:
                            label: str
                            for label in cable.loc_name.split(';'):
                                label = normalize_graph_signal_name(label)
                                if label and label not in labels:
                                    labels.append(label)
                                else:
                                    pass
                        else:
                            pass
                    self.slot_signals[path + (slot_id,), category] = tuple(labels)
        else:
            pass
        if len(selected) == 1 and definition_id not in self.boundary_definitions:
            return boundary
        else:
            pass
        resolver_key: tuple[str, tuple[str, ...]] = (definition_id, tuple(sorted(selected)))
        resolver: DgsGraphicalRoutingResolver | None = self.resolvers.get(resolver_key, None)
        if resolver is None:
            resolver = DgsGraphicalRoutingResolver(self.circuit, definition_id, definition.inputs, set(selected))
            self.resolvers[resolver_key] = resolver
        else:
            pass
        # Validate complete cable components, not just each node's local
        # candidates: two incompatible boundary owners must never be merged.
        identifier: str
        for identifier in sorted(selected):
            try:
                compatible: set[str] | None = resolver.get_compatible_scopes(identifier)
            except ValueError as error:
                selected.discard(identifier)
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_SCOPE,
                    path, (identifier,), str(error)))
            else:
                if compatible is not None and definition_id not in compatible:
                    selected.discard(identifier)
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_SCOPE,
                        path, (identifier,), 'Node ownership excludes the current definition'))
                else:
                    pass
        resolver.selected = set(selected)
        try:
            selected = resolver.expand_selected_nodes()
        except ValueError as error:
            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_SCOPE,
                path, (definition_id,), str(error)))
        else:
            pass
        # Composite pblk slots also carry parameter sources. Uncabled slots
        # belong to the composite assembly, not its internal graphical view.
        cabled_nodes: set[str] = set(identifier for cable in self.circuit.blksigs
            for identifier in (normalize_dgs_pointer_id(cable.pnodfrom), normalize_dgs_pointer_id(cable.pnodto)))
        self.graphical_nodes[path] = tuple(sorted(identifier for identifier in selected
            if (identifier not in slots or identifier in cabled_nodes)
            and not isinstance(self.elements.get(identifier, None), BlkSig)))
        cable: BlkSig
        for cable in self.circuit.blksigs:
            source_id: str = normalize_dgs_pointer_id(cable.pnodfrom)
            target_id: str = normalize_dgs_pointer_id(cable.pnodto)
            if source_id in selected or target_id in selected:
                if source_id and source_id not in self.elements:
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_ENDPOINT_REFERENCE,
                        path, (cable.ID, source_id), f'Graphical DGS cable references a missing source FID: {cable.ID}'))
                elif target_id and target_id not in self.elements:
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_ENDPOINT_REFERENCE,
                        path, (cable.ID, target_id), f'Graphical DGS cable references a missing target FID: {cable.ID}'))
                else:
                    pass
            else:
                pass
        nodes: dict[str, _Instance] = dict({definition_id: boundary})
        identifier: str
        for identifier in sorted(selected - set((definition_id,))):
            element: DGSElement | None = self.elements.get(identifier, None)
            if isinstance(element, BlkRef):
                self.visited_references.add(identifier)
                child: _Instance = self.expand(normalize_dgs_pointer_id(element.typ_id), path + (element.ID,), stack + (definition_id,))
                nodes[identifier] = child
                self.alias(boundary, child, DgsVariableCategory.STATE, DgsRelationKind.STATE_ALIAS, element.ID)
                self.alias(boundary, child, DgsVariableCategory.INTERNAL, DgsRelationKind.INTERNAL_ALIAS, element.ID)
            elif isinstance(element, BlkSlot):
                nodes[identifier] = self.slot_instance(element, slots.get(identifier, normalize_dgs_pointer_id(element.element)),
                                                      path + (identifier,), stack + (definition_id,))
            elif isinstance(element, (BlkSum, BlkMul, BlkDiv, BlkSwt)):
                operator: _Instance = _Instance(path + (identifier,), identifier)
                input_ports: list[tuple[DgsGraphicalConnectorKind, int, str]] = list()
                output_names: list[str]
                if isinstance(element, BlkSum):
                    terms: list[tuple[str, float]]
                    terms, output_names = blk_sum_signal_specs(element, self.circuit)
                    runtime_indices: dict[tuple[DgsGraphicalConnectorKind, int], int] = build_sum_runtime_input_index_by_connector(element, self.circuit)
                    connector: tuple[DgsGraphicalConnectorKind, int]
                    runtime_index: int
                    for connector, runtime_index in runtime_indices.items():
                        input_ports.append((connector[0], connector[1], terms[runtime_index][0]))
                    output_names = output_names[:1]
                elif isinstance(element, BlkSwt):
                    data: list[tuple[int, str]]
                    control_connector: tuple[DgsGraphicalConnectorKind, int]
                    control_name: str
                    outputs: dict[int, str]
                    data, control_connector, control_name, outputs = get_graphical_switch_signal_specs(element, self.circuit)
                    input_ports.extend((DgsGraphicalConnectorKind.Input, pin, name) for pin, name in data[:2])
                    if control_name:
                        input_ports.append((control_connector[0], control_connector[1], control_name))
                    else:
                        pass
                    output_names = list(outputs[pin] for pin in sorted(outputs))[:1]
                else:
                    incoming: list[tuple[int, str]]
                    outgoing: list[tuple[int, str]]
                    incoming, outgoing = collect_graphical_operator_signal_specs(element, self.circuit)
                    input_ports.extend((DgsGraphicalConnectorKind.Input, pin, name) for pin, name in incoming)
                    output_names = list(name for pin, name in outgoing)
                connector_kind: DgsGraphicalConnectorKind
                raw_pin: int
                name: str
                for connector_kind, raw_pin, name in input_ports:
                    category: DgsVariableCategory = DgsVariableCategory.INPUT
                    if connector_kind == DgsGraphicalConnectorKind.LowerLimitInput:
                        category = DgsVariableCategory.LOWER_LIMIT
                    elif connector_kind == DgsGraphicalConnectorKind.UpperLimitInput:
                        category = DgsVariableCategory.UPPER_LIMIT
                    else:
                        pass
                    index: int = len(self.variables)
                    self.variables.append(DgsDynamicVariable(operator.path, identifier, category, raw_pin, name))
                    operator.categories.setdefault(category, list()).append(index)
                    operator.ports[category, raw_pin] = (index,)
                if not output_names:
                    output_names = [element.loc_name or element.ID]
                else:
                    pass
                self.declare(operator, DgsVariableCategory.OUTPUT, output_names, set(output_names))
                nodes[identifier] = operator
            elif element is None:
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_REFERENCE,
                    path, (identifier,), 'Graphical node has no exported record'))
            else:
                pass
        cable: BlkSig
        seen_targets: set[tuple[str, int, int]] = set()
        for cable in self.circuit.blksigs:
            target: str = normalize_dgs_pointer_id(cable.pnodto)
            if target in nodes:
                target_key: tuple[str, int, int] = (target, cable.iconto, cable.inodto)
                if target_key in seen_targets:
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.DUPLICATE_CABLE,
                        path, (cable.ID, target), 'Graphical DGS root output has multiple explicit cables' if target == definition_id else 'Graphical DGS input has multiple explicit cables'))
                else:
                    seen_targets.add(target_key)
                if target == definition_id and not normalize_dgs_pointer_id(cable.pnodfrom):
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INVALID_PORT,
                        path, (cable.ID,), 'Graphical DGS root output cable has no exact source'))
                else:
                    pass
            else:
                pass
            if target in nodes and normalize_dgs_pointer_id(cable.pnodfrom) in selected:
                try:
                    route_evidence: list[str] = list()
                    resolved: BlkSig = resolver.resolve(cable, route_evidence)
                except ValueError as error:
                    self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_ROUTE,
                        path, (cable.ID, normalize_dgs_pointer_id(cable.pnodfrom)), str(error)))
                else:
                    if resolved.pnodfrom != cable.pnodfrom:
                        evidence: tuple[str, ...] = tuple(dict.fromkeys(
                            item for item in route_evidence if item))
                        kind: DgsRelationKind = DgsRelationKind.ROUTE
                    else:
                        evidence = (cable.ID,)
                        kind = DgsRelationKind.CABLE
                    left: tuple[int, ...] = self.endpoint(resolved, True, nodes, definition_id, path)
                    right: tuple[int, ...] = self.endpoint(resolved, False, nodes, definition_id, path)
                    if left and right:
                        source_element: DGSElement | None = self.elements.get(normalize_dgs_pointer_id(resolved.pnodfrom), None)
                        target_element: DGSElement | None = self.elements.get(normalize_dgs_pointer_id(resolved.pnodto), None)
                        uses_definition: bool = (isinstance(source_element, BlkSlot) and not source_element.outputs) or (isinstance(target_element, BlkSlot) and not target_element.inputs)
                        if len(left) != len(right) and (composite is None or uses_definition):
                            self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.INVALID_PORT_WIDTH,
                                path, evidence, f'DGS cable {cable.ID} has incompatible executable port widths: {len(left)} -> {len(right)}'))
                        else:
                            pass
                        self.relate(left, right, kind, evidence, path)
                        labels: list[str] = list(normalize_graph_signal_name(name) for name in resolved.loc_name.split(';'))
                        if len(labels) == len(left):
                            scalar: int
                            for scalar, label in enumerate(labels):
                                for member in (left[scalar], right[scalar]):
                                    previous: tuple[str, ...] = self.signal_aliases.get(member, tuple())
                                    if label not in previous:
                                        self.signal_aliases[member] = previous + (label,)
                                    else:
                                        pass
                        else:
                            pass
                        if composite is not None:
                            self.bind_frame_signal(boundary, resolved, right, composite.ID)
                        else:
                            pass
                    else:
                        pass
            elif target in nodes:
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MISSING_REFERENCE,
                    path, (cable.ID, normalize_dgs_pointer_id(cable.pnodfrom)), 'Cable producer is absent from the current instance'))
                # A cable naming an absent producer FID is broken. When the
                # concrete definition declares its receiving input, that input
                # stays a live unresolved input instead of a silent inc() held
                # default. Ports absent from the definition resolve to no
                # declaration; an empty source is a disconnected input instead.
                if target != definition_id and cable.iconto in (0, 1) and normalize_dgs_pointer_id(cable.pnodfrom):
                    member: int
                    for member in nodes[target].ports.get((DgsVariableCategory.INPUT, cable.inodto), tuple()):
                        receiver: DgsDynamicVariable = self.variables[member]
                        pending: tuple[str, ...] = self.unresolved_inputs.get(receiver.instance_path, tuple())
                        self.unresolved_inputs[receiver.instance_path] = tuple(sorted(set(pending + (receiver.name,))))
                else:
                    pass
            else:
                pass
        if composite is not None:
            self.bind_declared_native_commands(boundary, nodes, slots)
        else:
            pass
        if composite is None and len(nodes) > 1:
            self.resolve_fallbacks(boundary, nodes, resolver)
            self.bind_parent_signals(boundary, nodes, resolver)
        else:
            pass
        return boundary

    def finish(self) -> DgsDynamicConnectionMap:
        """Compute transitive identity groups without following dependency edges.

        :return: Deterministic result with diagnostics for independent producers.
        """
        # Report references whose lexical candidates could not be placed in an
        # inspected root. They must not disappear silently from the inspection.
        reference: BlkRef
        for reference in self.circuit.blkrefs:
            candidates: set[str] = self.scopes.get(reference.ID, self.owners.get(reference.ID, set()))
            if reference.ID not in self.visited_references and candidates & self.visited_definitions:
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.AMBIGUOUS_SCOPE,
                    tuple(), (reference.ID,), 'Reference could not be assigned to one inspected macro'))
            else:
                pass
        parents: list[int] = list(range(len(self.variables)))
        relation: DgsDynamicRelation
        for relation in self.relations:
            if relation.kind == DgsRelationKind.DEPENDENCY:
                pass
            else:
                first: int = relation.left
                second: int = relation.right
                while parents[first] != first:
                    first = parents[first]
                while parents[second] != second:
                    second = parents[second]
                parents[max(first, second)] = min(first, second)
        grouped: dict[int, list[int]] = dict()
        index: int
        for index in range(len(parents)):
            root: int = index
            while parents[root] != root:
                root = parents[root]
            grouped.setdefault(root, list()).append(index)
        groups: tuple[tuple[int, ...], ...] = tuple(tuple(members) for members in grouped.values())
        membership: list[int] = [0] * len(parents)
        group_index: int
        members: tuple[int, ...]
        for group_index, members in enumerate(groups):
            producers: tuple[int, ...] = tuple(index for index in members if self.variables[index].producer)
            for index in members:
                membership[index] = group_index
            if len(producers) > 1:
                self.diagnostics.append(DgsDynamicDiagnostic(DgsConnectionIssue.MULTIPLE_PRODUCERS,
                    self.variables[members[0]].instance_path,
                    tuple(self.variables[index].definition_id for index in producers),
                    f'Connected group {group_index} contains {len(producers)} independent assignments'))
            else:
                pass
        # Preserve directed edges inside each identity group. Declaration roles
        # alone cannot orient hierarchical input/input or output/output links.
        connections: list[list[int]] = list(list() for members in groups)
        aliases: list[list[int]] = list(list() for members in groups)
        relation_index: int
        for relation_index, relation in enumerate(self.relations):
            if relation.kind == DgsRelationKind.DEPENDENCY:
                pass
            elif relation.source is not None:
                connections[membership[relation.source]].append(relation_index)
            else:
                aliases[membership[relation.left]].append(relation_index)
        details: list[DgsDynamicConnectionGroup] = list()
        for group_index, members in enumerate(groups):
            details.append(DgsDynamicConnectionGroup(
                members,
                tuple(index for index in members if self.variables[index].category in (
                    DgsVariableCategory.INPUT, DgsVariableCategory.LOWER_LIMIT, DgsVariableCategory.UPPER_LIMIT)),
                tuple(index for index in members if self.variables[index].category == DgsVariableCategory.OUTPUT),
                tuple(index for index in members if self.variables[index].producer),
                tuple(connections[group_index]), tuple(aliases[group_index])))
        return DgsDynamicConnectionMap(tuple(self.variables), tuple(self.relations), groups,
                                       tuple(membership), tuple(self.diagnostics), tuple(self.native_bindings),
                                       tuple(details), self.graphical_nodes, self.unresolved_inputs, self.slot_signals, self.signal_aliases)


def build_dynamic_connection_map(circuit: DgsCircuit) -> DgsDynamicConnectionMap:
    """Inspect all concrete composite roots and unassigned DSL instances.

    :param circuit: Source tables, unchanged by inspection.
    :return: Instance variables, evidence, identity groups and diagnostics.
    """
    builder: _ConnectionBuilder = _ConnectionBuilder(circuit)
    assigned: set[str] = set(normalize_dgs_pointer_id(item) for composite in circuit.elmcomps for item in composite.pelm)
    composites: dict[str, ElmComp] = {item.ID: item for item in circuit.elmcomps}
    controllers: dict[str, ElmDsl] = {item.ID: item for item in circuit.elmdsls}
    root_composites: set[str] = set(identifier for identifier in composites if identifier not in assigned)
    if composites and not root_composites:
        root_composites.add(min(composites))
    else:
        pass
    identifier: str
    composite: ElmComp
    for identifier in sorted(composites):
        composite = composites[identifier]
        if composite.ID in root_composites:
            builder.expand(normalize_dgs_pointer_id(composite.typ_id), (composite.ID,), tuple(), composite)
        else:
            pass
    controller: ElmDsl
    for identifier in sorted(controllers):
        controller = controllers[identifier]
        if controller.ID not in assigned:
            builder.expand(normalize_dgs_pointer_id(controller.typ_id), (controller.ID,), tuple())
        else:
            pass
    # Definition-only exports are inspectable too, without inventing extra
    # instances for library definitions when actual equipment roots exist.
    if not circuit.elmcomps and not circuit.elmdsls:
        children: set[str] = set(normalize_dgs_pointer_id(reference.typ_id) for reference in circuit.blkrefs)
        roots: dict[str, BlkDef] = {item.ID: item for item in circuit.blkdefs if item.ID not in children}
        if not roots and circuit.blkdefs:
            # A closed recursive component has no unreferenced definition.
            # Start once so the normal recursion diagnostic remains visible.
            roots = dict({circuit.blkdefs[0].ID: circuit.blkdefs[0]})
        else:
            pass
        definition: BlkDef
        for identifier in sorted(roots):
            definition = roots[identifier]
            builder.expand(definition.ID, (definition.ID,), tuple())
    else:
        pass
    return builder.finish()
