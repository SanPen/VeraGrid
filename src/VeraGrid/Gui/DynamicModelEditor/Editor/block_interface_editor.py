# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Edit the public interface (input and output ports) of a composite block.

A composite block exposes its public ports through ``Block.in_vars`` and
``Block.out_vars``. Inside the block every port is drawn as one port shell
(a direct child persisted as a ``BLOCK_INPUT``/``BLOCK_OUTPUT`` diagram node),
and outside the block the parent diagram connects wires to the port index.

:class:`BlockInterfaceEditor` is the single place that adds, removes and
synchronizes those ports so the three representations never drift apart. It
has no Qt dependency; the editor calls it and then rebuilds its scene.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from VeraGridEngine.Devices.Diagrams.block_diagram import BlockDiagramConnection, BlockDiagramNode
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.enumerations import BlockType, VarPowerFlowReferenceType
from VeraGridEngine.Utils.Symbolic.block import Block, normalize_dynamic_connection_intents
from VeraGridEngine.Utils.Symbolic.symbolic import Comparison, Const, Expr, Var
from VeraGrid.Gui.DynamicModelEditor.Editor.interface_port_roles import (
    get_block_port_node_type,
    get_node_block_type,
    is_input_interface_block_type,
    is_measurement_block_type,
    is_output_interface_block_type,
)


def _same_variable(first: Var, second: Var) -> bool:
    """Return whether two variables represent the same symbolic identity.

    :param first: First variable.
    :param second: Second variable.
    :return: ``True`` for the same object or the same stable UID.
    """
    return first is second or first.non_mutable_uid == second.non_mutable_uid


def _index_of_variable(variables: List[Var], variable: Var) -> int:
    """Return the position of one variable in a port list.

    :param variables: Ordered public ports.
    :param variable: Variable to find.
    :return: Zero-based index, or ``-1`` when absent.
    """
    index: int
    candidate: Var
    for index, candidate in enumerate(variables):
        if _same_variable(candidate, variable):
            return index
        else:
            pass
    return -1


def count_content_children(block: Block) -> int:
    """Count the children of a block that are not its own port shells.

    Opening a block draws its ports as shell children; those shells must not
    make an equation-defined block look like a composite one.

    :param block: Block to inspect.
    :return: Number of children with actual content.
    """
    shell_uids: set[int] = set()
    node_key: int
    node: BlockDiagramNode
    for node_key, node in block.diagram.node_data.items():
        node_block_type: BlockType | None = get_node_block_type(node.tpe)
        if is_input_interface_block_type(node_block_type) or is_output_interface_block_type(node_block_type):
            shell_uids.add(node_key)
            shell_uids.add(node.device_uid)
        else:
            pass
    return sum(1 for child in block.children if child.uid not in shell_uids)


def can_edit_block_interface(block: Block | None, block_type: BlockType | None) -> bool:
    """Return whether the user may add or remove ports of one block.

    Generic blocks and every composite block (one with children) qualify.
    Editor infrastructure such as signal pairs, measurement boundaries,
    interconnections and port shells never qualifies, and neither does a
    block whose ports are bound to network terminals.

    :param block: Candidate block.
    :param block_type: Block type of the block's diagram node, ``None`` when it has none.
    :return: ``True`` when the interface is editable.
    """
    # Signal pairs persist their own node types and have no children, so the
    # content check below already rejects them.
    infrastructure_types: tuple[BlockType, ...] = (
        BlockType.FROM_GOTO,
        BlockType.INTERCONNECTION,
        BlockType.INTERCONNECTION_IN,
        BlockType.INTERCONNECTION_OUT,
    )
    if block is None:
        return False
    elif (block_type in infrastructure_types
          or is_input_interface_block_type(block_type)
          or is_output_interface_block_type(block_type)
          or is_measurement_block_type(block_type)):
        return False
    elif has_network_ports(block):
        return False
    elif block_type == BlockType.GENERIC:
        return True
    elif count_content_children(block) > 0:
        return True
    else:
        return False


def has_network_ports(block: Block) -> bool:
    """Return whether a block exposes ports bound to the electrical network.

    The interface of such a block is fixed by its network terminals, so it is
    never edited from the canvas.

    :param block: Block to inspect.
    :return: ``True`` when any input or output is a network connection.
    """
    variable: Var
    for variable in block.in_vars:
        if variable.network_conn:
            return True
        else:
            pass
    for variable in block.out_vars:
        if variable.network_conn:
            return True
        else:
            pass
    return False


def _expression_uses_variable(expression: Expr | Comparison | float | int | complex, variable: Var) -> bool:
    """Return whether one symbolic expression references a variable.

    :param expression: Expression, comparison or plain number.
    :param variable: Variable searched for.
    :return: ``True`` when the variable appears in the expression.
    """
    if isinstance(expression, Comparison):
        return (_expression_uses_variable(expression.lhs, variable)
                or _expression_uses_variable(expression.rhs, variable))
    elif isinstance(expression, Expr):
        candidate: Var
        for candidate in expression.get_vars():
            if _same_variable(candidate, variable):
                return True
            else:
                pass
        return False
    else:
        return False


def is_port_used_by_equations(block: Block, variable: Var) -> bool:
    """Return whether the equations of a block reference one of its ports.

    Removing such a port would leave the equations with a variable that no
    longer has a source, so the editor refuses the removal.

    :param block: Block owning the port.
    :param variable: Public variable of the port.
    :return: ``True`` when any equation of the block uses the variable.
    """
    expressions: List[Expr | Comparison] = list()
    expressions.extend(block.state_eqs)
    expressions.extend(block.algebraic_eqs)
    expressions.extend(block.differential_eqs)
    expressions.extend(block.inequalities)
    expressions.extend(block.boolean_guards.values())
    expressions.extend(block.event_dict.values())
    expressions.extend(block.mode_dict.values())
    expressions.extend(block.discrete_eqs.values())
    expressions.extend(block.post_init_seed_eqs.values())
    expressions.extend(block.diff_init_eqs.values())

    # The initialization equation of the port itself is removed with the
    # port; only the initialization of other variables counts as a use.
    initialized: Var
    for initialized in block.init_eqs.keys():
        if _same_variable(initialized, variable):
            pass
        else:
            expressions.append(block.init_eqs[initialized])

    expression: Expr | Comparison
    for expression in expressions:
        if _expression_uses_variable(expression, variable):
            return True
        else:
            pass
    return False


def find_parent_block(root: Block, block: Block) -> Block | None:
    """Return the block that owns ``block`` as a direct child.

    :param root: Root of the working tree.
    :param block: Block whose owner is requested.
    :return: Direct owner, or ``None`` when ``block`` is the root or absent.
    """
    candidate: Block
    child: Block
    for candidate in root.get_all_blocks():
        for child in candidate.children:
            if child is block:
                return candidate
            else:
                pass
    return None


def _resolve_direct_child(owner: Block, endpoint_uid: int) -> Block | None:
    """Resolve one diagram endpoint UID to a direct child of ``owner``.

    :param owner: Block owning the diagram.
    :param endpoint_uid: Endpoint UID stored on a connection.
    :return: Matching direct child, or ``None``.
    """
    child: Block
    for child in owner.children:
        if child.uid == endpoint_uid:
            return child
        else:
            pass

    node: BlockDiagramNode | None = owner.diagram.node_data.get(endpoint_uid, None)
    if node is not None:
        for child in owner.children:
            if child.uid == node.device_uid:
                return child
            else:
                pass
    else:
        pass
    return None


def get_next_port_name(block: Block, is_input: bool) -> str:
    """Return the first free ``inputN`` or ``outputN`` name of a block.

    :param block: Block receiving the new port.
    :param is_input: Whether the new port is an input.
    :return: Unused port name.
    """
    prefix: str = "input" if is_input else "output"
    used_names: set[str] = set()

    # Every variable collection of the block is checked, because the model
    # validation reports two distinct variables with the same name as an issue.
    variable_lists: Tuple[List[Var], ...] = (
        block.in_vars,
        block.out_vars,
        block.state_vars,
        block.algebraic_vars,
        block.diff_vars,
        list(block.parameters.keys()),
        list(block.event_dict.keys()),
        list(block.mode_dict.keys()),
        list(block.discrete_eqs.keys()),
    )
    variable_list: List[Var]
    variable: Var
    for variable_list in variable_lists:
        for variable in variable_list:
            used_names.add(variable.name)
    child: Block
    for child in block.children:
        used_names.add(child.name)

    index: int = 0
    while f"{prefix}{index}" in used_names:
        index += 1
    return f"{prefix}{index}"


def get_port_shells(block: Block) -> List[Tuple[Block, int, bool]]:
    """Return the port shells drawn inside one block.

    :param block: Block whose diagram is inspected.
    :return: ``(shell, node_key, is_input)`` for every individual shell node.
    """
    shells: List[Tuple[Block, int, bool]] = list()
    node_key: int
    node: BlockDiagramNode
    for node_key, node in block.diagram.node_data.items():
        node_block_type: BlockType | None = get_node_block_type(node.tpe)
        if is_input_interface_block_type(node_block_type) or is_output_interface_block_type(node_block_type):
            shell: Block | None = _resolve_direct_child(block, node_key)
            if shell is None:
                shell = _resolve_direct_child(block, node.device_uid)
            else:
                pass
            is_input: bool = is_input_interface_block_type(node_block_type)
            if shell is None:
                pass
            elif is_input and len(shell.out_vars) == 1 and len(shell.in_vars) == 0:
                shells.append((shell, node_key, True))
            elif not is_input and len(shell.in_vars) == 1 and len(shell.out_vars) == 0:
                shells.append((shell, node_key, False))
            else:
                pass
        else:
            pass
    return shells


def _get_shell_variable(shell: Block, is_input: bool) -> Var:
    """Return the public variable exposed by one shell.

    :param shell: Port shell.
    :param is_input: Whether the shell represents an input.
    :return: Exposed variable.
    """
    if is_input:
        return shell.out_vars[0]
    else:
        return shell.in_vars[0]


class BlockInterfaceEditor:
    """Add, remove and synchronize the public ports of composite blocks."""

    __slots__ = ("_var_factory",)

    def __init__(self, var_factory: VarFactory) -> None:
        """Create an interface editor bound to the working variable factory.

        :param var_factory: Factory that owns every working-tree variable.
        :return: None.
        """
        self._var_factory: VarFactory = var_factory

    # ------------------------------------------------------------------
    # Port shells inside the block
    # ------------------------------------------------------------------

    def _get_next_shell_position(self, block: Block, is_input: bool) -> Tuple[float, float]:
        """Choose a free position for a new shell next to the existing ones.

        :param block: Block whose diagram receives the shell.
        :param is_input: Whether the shell represents an input.
        :return: ``(x, y)`` scene position.
        """
        # Distances between shells, in scene units.
        horizontal_gap: float = 180.0
        vertical_step: float = 100.0
        same_side_x: List[float] = list()
        same_side_y: List[float] = list()
        all_x: List[float] = list()
        all_y: List[float] = list()
        node_key: int
        node: BlockDiagramNode
        shell_keys: Dict[int, bool] = dict()
        shell: Block
        shell_is_input: bool
        for shell, node_key, shell_is_input in get_port_shells(block):
            shell_keys[node_key] = shell_is_input

        for node_key, node in block.diagram.node_data.items():
            all_x.append(float(node.x))
            all_y.append(float(node.y))
            if node_key in shell_keys and shell_keys[node_key] == is_input:
                same_side_x.append(float(node.x))
                same_side_y.append(float(node.y))
            else:
                pass

        if len(same_side_x) > 0:
            return min(same_side_x) if is_input else max(same_side_x), max(same_side_y) + vertical_step
        elif len(all_x) > 0:
            if is_input:
                return min(all_x) - horizontal_gap, min(all_y)
            else:
                return max(all_x) + horizontal_gap, min(all_y)
        elif is_input:
            return 100.0, 100.0
        else:
            return 100.0 + 3.0 * horizontal_gap, 100.0

    def add_port_shell(self,
                       block: Block,
                       variable: Var,
                       is_input: bool,
                       position: Tuple[float, float] | None = None) -> Block:
        """Draw one public port inside its block.

        :param block: Block owning the port.
        :param variable: Public variable represented by the shell.
        :param is_input: Whether the variable is a public input.
        :param position: Optional ``(x, y)``; a free slot is chosen otherwise.
        :return: Created shell block.
        """
        if position is None:
            position = self._get_next_shell_position(block, is_input)
        else:
            pass

        if is_input:
            shell: Block = Block(name=variable.name, out_vars=list((variable,)))
        else:
            shell = Block(name=variable.name, in_vars=list((variable,)))
        block.add(shell)
        block.diagram.add_node(
            name=shell.name,
            x=float(position[0]),
            y=float(position[1]),
            tpe=get_block_port_node_type(is_input=is_input),
            device_uid=shell.uid,
        )
        return shell

    def _remove_port_shells(self, block: Block, variable: Var, is_input: bool) -> int:
        """Delete the shells of one public variable and their internal wires.

        :param block: Block owning the shells.
        :param variable: Public variable whose shells are removed.
        :param is_input: Whether the variable is a public input.
        :return: Number of removed shells.
        """
        removed_shell_uids: set[int] = set()
        removed_node_keys: set[int] = set()
        shell: Block
        node_key: int
        shell_is_input: bool
        for shell, node_key, shell_is_input in get_port_shells(block):
            if shell_is_input == is_input and _same_variable(_get_shell_variable(shell, is_input), variable):
                removed_shell_uids.add(shell.uid)
                removed_node_keys.add(node_key)
            else:
                pass

        if len(removed_shell_uids) == 0:
            return 0
        else:
            pass

        endpoint_uids: set[int] = removed_shell_uids | removed_node_keys
        self._disconnect_connections(owner=block, endpoint_uids=endpoint_uids)

        block.children = list(child for child in block.children if child.uid not in removed_shell_uids)
        for node_key in removed_node_keys:
            if node_key in block.diagram.node_data:
                del block.diagram.node_data[node_key]
            else:
                pass
        return len(removed_shell_uids)

    def synchronize_port_shells(self, block: Block) -> bool:
        """Make the shells inside a block match its public ports.

        Missing shells are created, and explicit ``BLOCK_INPUT``/``BLOCK_OUTPUT``
        shells whose variable is no longer public are removed. Diagrams that
        were never opened (no nodes) are left to the editor bootstrap.

        :param block: Nested block opened in an editor.
        :return: Whether the diagram changed.
        """
        if len(block.diagram.node_data) == 0:
            return False
        else:
            pass

        changed: bool = False
        shells: List[Tuple[Block, int, bool]] = get_port_shells(block)
        shown_inputs: List[Var] = list()
        shown_outputs: List[Var] = list()
        shell: Block
        node_key: int
        is_input: bool
        for shell, node_key, is_input in shells:
            if is_input:
                shown_inputs.append(_get_shell_variable(shell, True))
            else:
                shown_outputs.append(_get_shell_variable(shell, False))

        # Remove explicit port shells that no longer represent a public port.
        for shell, node_key, is_input in shells:
            node: BlockDiagramNode | None = block.diagram.node_data.get(node_key, None)
            public_vars: List[Var] = block.in_vars if is_input else block.out_vars
            shown_var: Var = _get_shell_variable(shell, is_input)
            is_explicit_port: bool = (node is not None
                                      and get_node_block_type(node.tpe) in (BlockType.BLOCK_INPUT, BlockType.BLOCK_OUTPUT))
            if is_explicit_port and _index_of_variable(public_vars, shown_var) < 0:
                self._remove_port_shells(block=block, variable=shown_var, is_input=is_input)
                changed = True
            else:
                pass

        # Create the shells of public ports that are not drawn yet.
        variable: Var
        for variable in block.in_vars:
            if _index_of_variable(shown_inputs, variable) < 0:
                self.add_port_shell(block=block, variable=variable, is_input=True)
                changed = True
            else:
                pass
        for variable in block.out_vars:
            if _index_of_variable(shown_outputs, variable) < 0:
                self.add_port_shell(block=block, variable=variable, is_input=False)
                changed = True
            else:
                pass

        if changed:
            normalize_dynamic_connection_intents(block=block)
        else:
            pass
        return changed

    # ------------------------------------------------------------------
    # Public ports
    # ------------------------------------------------------------------

    def add_port(self, block: Block, is_input: bool, name: str | None = None) -> Var:
        """Append one public input or output to a block.

        The shell inside the block is not created here: the nested editor
        draws it (or :meth:`synchronize_port_shells` does when the block is
        opened), because only that editor knows where to place it.

        :param block: Block receiving the port.
        :param is_input: Whether the new port is an input.
        :param name: Optional variable name; the next ``inputN``/``outputN`` otherwise.
        :return: New public variable.
        """
        port_name: str = name if name is not None else get_next_port_name(block, is_input)
        variable: Var = self._var_factory.add_var(port_name)
        if is_input:
            block.in_vars.append(variable)
        else:
            block.out_vars.append(variable)
            if count_content_children(block) == 0:
                # Equation-defined blocks give every output a deterministic
                # starting value, exactly like a new Generic block.
                block.init_eqs[variable] = Const(0.0)
            else:
                pass
        return variable

    def remove_port(self,
                    block: Block,
                    variable: Var,
                    parent: Block | None,
                    remove_shells: bool = True) -> bool:
        """Remove one public port from a block and from its parent diagram.

        Parent wires attached to the port are disconnected and the remaining
        port indices of that side are shifted so every other wire keeps its
        endpoint.

        :param block: Block losing the port.
        :param variable: Public variable to remove.
        :param parent: Direct owner of ``block``; ``None`` when there is none.
        :param remove_shells: Whether to delete the shells inside the block
            (the editor passes ``False`` when it already removed them from its scene).
        :return: Whether the port existed and was removed.
        """
        input_index: int = _index_of_variable(block.in_vars, variable)
        output_index: int = _index_of_variable(block.out_vars, variable)
        if input_index < 0 and output_index < 0:
            return False
        else:
            pass
        is_input: bool = input_index >= 0
        port_index: int = input_index if is_input else output_index

        if parent is not None:
            self._detach_port_in_parent(parent=parent, block=block, is_input=is_input, port_index=port_index)
        else:
            pass

        if remove_shells:
            self._remove_port_shells(block=block, variable=variable, is_input=is_input)
        else:
            pass

        if is_input:
            block.in_vars = list(candidate for candidate in block.in_vars if not _same_variable(candidate, variable))
        else:
            block.out_vars = list(candidate for candidate in block.out_vars if not _same_variable(candidate, variable))

        mapping_keys: List[VarPowerFlowReferenceType] = list()
        mapping_key: VarPowerFlowReferenceType
        mapped_var: Var | None
        for mapping_key, mapped_var in block.external_mapping.items():
            if mapped_var is not None and _same_variable(mapped_var, variable):
                mapping_keys.append(mapping_key)
            else:
                pass
        for mapping_key in mapping_keys:
            del block.external_mapping[mapping_key]

        init_keys: List[Var] = list(key for key in block.init_eqs.keys() if _same_variable(key, variable))
        init_key: Var
        for init_key in init_keys:
            del block.init_eqs[init_key]

        normalize_dynamic_connection_intents(block=block)
        return True

    # ------------------------------------------------------------------
    # Parent diagram maintenance
    # ------------------------------------------------------------------

    def _disconnect(self, owner: Block, connection: BlockDiagramConnection) -> None:
        """Unregister the symbolic edge of one parent diagram connection.

        :param owner: Block owning the diagram.
        :param connection: Persisted connection to disconnect.
        :return: None.
        """
        source_block: Block | None = _resolve_direct_child(owner, connection.from_uid)
        target_block: Block | None = _resolve_direct_child(owner, connection.to_uid)
        source_var: Var | None = None
        target_var: Var | None = None
        if source_block is not None and 0 <= connection.port_number_from < len(source_block.out_vars):
            source_var = source_block.out_vars[connection.port_number_from]
        else:
            pass
        if target_block is not None and 0 <= connection.port_number_to < len(target_block.in_vars):
            target_var = target_block.in_vars[connection.port_number_to]
        else:
            pass
        if source_var is not None and target_var is not None:
            self._var_factory.unregister_symbolic_connection(source_var=source_var, target_var=target_var)
        else:
            pass

    def _disconnect_connections(self, owner: Block, endpoint_uids: set[int]) -> None:
        """Disconnect and delete every wire touching some endpoints.

        :param owner: Block owning the diagram.
        :param endpoint_uids: Endpoint UIDs whose wires are removed.
        :return: None.
        """
        removed: List[int] = list()
        connection_uid: int
        connection: BlockDiagramConnection
        for connection_uid, connection in owner.diagram.con_data.items():
            if connection.from_uid in endpoint_uids or connection.to_uid in endpoint_uids:
                self._disconnect(owner=owner, connection=connection)
                removed.append(connection_uid)
            else:
                pass
        for connection_uid in removed:
            del owner.diagram.con_data[connection_uid]

    def _detach_port_in_parent(self, parent: Block, block: Block, is_input: bool, port_index: int) -> None:
        """Remove the parent wires of one port and shift the following indices.

        :param parent: Block whose diagram contains ``block``.
        :param block: Child block losing one port.
        :param is_input: Side of the removed port.
        :param port_index: Index of the removed port on that side.
        :return: None.
        """
        removed: List[int] = list()
        connection_uid: int
        connection: BlockDiagramConnection
        for connection_uid, connection in parent.diagram.con_data.items():
            if is_input and _resolve_direct_child(parent, connection.to_uid) is block:
                if connection.port_number_to == port_index:
                    self._disconnect(owner=parent, connection=connection)
                    removed.append(connection_uid)
                else:
                    pass
            elif not is_input and _resolve_direct_child(parent, connection.from_uid) is block:
                if connection.port_number_from == port_index:
                    self._disconnect(owner=parent, connection=connection)
                    removed.append(connection_uid)
                else:
                    pass
            else:
                pass

        for connection_uid in removed:
            del parent.diagram.con_data[connection_uid]

        # Shift the remaining wires of the same side after the deletion so they
        # keep pointing to the same variables once the port list shrinks.
        for connection in parent.diagram.con_data.values():
            if is_input and _resolve_direct_child(parent, connection.to_uid) is block:
                if connection.port_number_to > port_index:
                    connection.port_number_to -= 1
                else:
                    pass
            elif not is_input and _resolve_direct_child(parent, connection.from_uid) is block:
                if connection.port_number_from > port_index:
                    connection.port_number_from -= 1
                else:
                    pass
            else:
                pass

        normalize_dynamic_connection_intents(block=parent)
