"""Create interconnection ports using the existing VarFactory connection graph."""
from __future__ import annotations

from VeraGridEngine.Devices.Diagrams.block_diagram import BlockDiagramNode
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_var_uid
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode


def get_device_model(device: DynamicDevice, mode: DynamicSimulationMode) -> Block:
    """Return the saved model of one device in the requested dynamic domain.

    Interconnections never cross domains: an RMS model only receives signals
    published by RMS models and an EMT model only those published by EMT
    models, because each simulation runs the models of one domain only.

    :param device: Device owning one model per domain.
    :param mode: Dynamic domain whose model is returned.
    :return: The device's RMS or EMT model.
    """
    if mode == DynamicSimulationMode.EMT:
        return device.emt_model
    else:
        return device.rms_model


def get_interconnection_input_blocks(root: Block) -> list[Block]:
    """Collect publisher blocks identified by their persisted diagram type.

    The normal ``Block`` class deliberately has no GUI-specific subtype. The
    owning diagram therefore remains the authoritative place where an ordinary
    symbolic child is identified as an interconnection input.

    :param root: RMS or EMT model hierarchy to inspect.
    :return: Unique interconnection input blocks in hierarchy and diagram order.
    """
    all_blocks: list[Block] = list(root.get_all_blocks())
    blocks_by_uid: dict[int, Block] = dict()
    block: Block
    for block in all_blocks:
        blocks_by_uid[block.uid] = block

    publishers: list[Block] = list()
    publisher_uids: set[int] = set()
    owner: Block
    node: BlockDiagramNode
    for owner in all_blocks:
        for node in owner.diagram.node_data.values():
            if node.tpe == BlockType.INTERCONNECTION_IN.name:
                publisher: Block | None = blocks_by_uid.get(node.device_uid, None)
                if publisher is not None and publisher.uid not in publisher_uids:
                    publishers.append(publisher)
                    publisher_uids.add(publisher.uid)
                else:
                    pass
            else:
                pass
    return publishers


def get_interconnection_variables(device: DynamicDevice, mode: DynamicSimulationMode) -> list[Var]:
    """Collect outputs published by interconnection inputs of one device model.

    :param device: Static device supplying its dynamic variables.
    :param mode: Dynamic domain whose model publishes the variables.
    :return: Unique published variables in block and port order.
    """
    variables: list[Var] = list()
    seen: set[int] = set()
    publisher: Block
    variable: Var
    for publisher in get_interconnection_input_blocks(root=get_device_model(device=device, mode=mode)):
        for variable in publisher.out_vars:
            if variable.non_mutable_uid not in seen:
                seen.add(variable.non_mutable_uid)
                variables.append(variable)
            else:
                pass
    return variables


def get_published_output_names(input_variables: list[Var]) -> list[str]:
    """Name every published output after its paired input.

    The ``_out`` suffix keeps the signal recognizable wherever the output is
    shown or reused, while the two variables of one pair never share a name.

    :param input_variables: Inputs of one interconnection input block, in port order.
    :return: Output name for each input, in the same order.
    """
    names: list[str] = list()
    input_variable: Var
    for input_variable in input_variables:
        names.append(f"{input_variable.name}_out")
    return names


def build_interconnection_input_block(var_factory: VarFactory, input_count: int) -> Block:
    """Build an ordinary algebraic block that publishes local input signals.

    Every input owns one algebraic output and one residual equation
    ``0 = input - output``. The outputs remain part of the symbolic block so
    another device can reference them, while the graphics layer hides their
    local ports. Outputs are named by :func:`get_published_output_names`; the
    editor keeps those names in step when an input is wired or renamed.

    :param var_factory: Factory receiving the generated variables.
    :param input_count: Requested number of published signal pairs.
    :return: Non-decomposable interconnection input block with at least one pair.
    """
    resolved_input_count: int = max(1, input_count)
    inputs: list[Var] = list()
    outputs: list[Var] = list()
    equations: list[Expr] = list()
    port_index: int
    for port_index in range(resolved_input_count):
        inputs.append(var_factory.add_var(f"inter_in_{port_index + 1}"))

    # Each output is created after its input so it can take the input's name.
    output_name: str
    for port_index, output_name in enumerate(get_published_output_names(inputs)):
        output_variable: Var = var_factory.add_var(output_name)
        outputs.append(output_variable)
        equations.append(inputs[port_index] - output_variable)

    return Block(
        algebraic_vars=outputs,
        algebraic_eqs=equations,
        in_vars=inputs,
        out_vars=outputs,
        name="Interconnection in",
        is_decomposable=False,
    )


def add_interconnection_block(root: Block, var_factory: VarFactory, device: DynamicDevice | None,
                              variables: list[Var], x: float = 0.0, y: float = 0.0) -> Block:
    """Create a measurement-like output block and its diagram node without Qt.

    Outputs reuse the source UIDs through ordinary factory connections. They
    introduce no equations or states and need no runtime resolution phase.

    :param root: Receiving model container.
    :param var_factory: Factory owning the receiver's working variables.
    :param device: Source device, absent for an unconfigured library item.
    :param variables: Selected variables from the source model.
    :param x: Initial diagram x coordinate.
    :param y: Initial diagram y coordinate.
    :return: Child block registered in the model and its diagram.
    """
    # The source device is shown inside the block by the editor, so the name
    # only identifies the block kind.
    block: Block = Block(name="Interconnection out", is_decomposable=False)
    known_variables: dict[int, Var] = dict(var_factory.get_vars_dict())
    known_variables.update(var_factory.get_diff_var_dict())
    source: Var
    for source in variables:
        # Register an isolated source copy when working in the editor factory.
        # Keeping its stable identity lets the existing connection graph survive
        # editor acceptance and ordinary template materialization.
        incoming: Var | None = duplicate_var_uid(var_factory, known_variables, source)
        if incoming is None:
            raise ValueError("Interconnection source cannot be empty")
        else:
            pass
        output: Var = var_factory.add_var(name=source.name, reference=source.ref)
        var_factory.add_network_connection(var_to_subs=output, incoming_var=incoming)
        block.out_vars.append(output)
    root.add(block)
    root.diagram.add_node(name=block.name, x=x, y=y, tpe=BlockType.INTERCONNECTION.name,
                          device_uid=block.uid, api_object_name="" if device is None else device.idtag)
    return block


class InterconnectionUsage:
    """One published interconnection variable and one device receiving it.

    A published variable that no other device receives is represented by one
    usage whose device fields are empty, so the user still sees it listed.
    """

    __slots__ = ("_published_name", "_device_name", "_device_idtag")

    def __init__(self, published_name: str, device_name: str, device_idtag: str) -> None:
        """Create one read-only usage record.

        :param published_name: Name of the output published by the interconnection input.
        :param device_name: Name of the receiving device, empty when nobody receives it.
        :param device_idtag: Identifier tag of the receiving device, empty when nobody receives it.
        :return: None.
        """
        self._published_name: str = published_name
        self._device_name: str = device_name
        self._device_idtag: str = device_idtag

    def get_published_name(self) -> str:
        """Return the name of the published output.

        :return: Published variable name.
        """
        return self._published_name

    def get_device_name(self) -> str:
        """Return the receiving device name.

        :return: Device name, or an empty string when the variable is unused.
        """
        return self._device_name

    def is_used(self) -> bool:
        """Return whether some device receives this published variable.

        :return: Whether the usage names a receiving device.
        """
        return self._device_idtag != ""


def get_interconnection_receivers(root: Block, source_idtag: str) -> list[Block]:
    """Collect the interconnection output blocks of one model that read one source device.

    Interconnection outputs are ordinary children identified by their owner's
    diagram node, which also stores the source device idtag.

    :param root: Receiving RMS or EMT model hierarchy to inspect.
    :param source_idtag: Identifier tag of the publishing device.
    :return: Interconnection output blocks reading ``source_idtag``, in hierarchy order.
    """
    receivers: list[Block] = list()
    owner: Block
    node: BlockDiagramNode
    child: Block
    for owner in root.get_all_blocks():
        for node in owner.diagram.node_data.values():
            # Nodes persist the BlockType member name; compare the enum, not the text.
            node_type: BlockType | None = BlockType.__members__.get(node.tpe, None)
            if node_type == BlockType.INTERCONNECTION and node.api_object_name == source_idtag:
                # The node only stores the child uid, so the child is resolved
                # among the owner's direct children.
                for child in owner.children:
                    if child.uid == node.device_uid:
                        receivers.append(child)
                    else:
                        pass
            else:
                pass
    return receivers


def get_interconnection_usages(publisher: Block,
                               publisher_device: DynamicDevice,
                               devices: list[DynamicDevice],
                               var_factory: VarFactory,
                               mode: DynamicSimulationMode) -> list[InterconnectionUsage]:
    """List which devices receive each output published by one interconnection input.

    :func:`add_interconnection_block` records a network connection from each
    published variable to its received copy. That record is the identity used
    here, keyed by ``non_mutable_uid``. The ``uid`` cannot be used: wiring the
    received copy to a network port of the receiving device (for example its
    ``P`` output) gives the copy the identity of that port.

    :param publisher: Interconnection input block whose outputs are inspected.
    :param publisher_device: Device owning ``publisher``; it is not scanned as a receiver.
    :param devices: Candidate receiving devices, typically every dynamic device of the circuit.
    :param var_factory: Persistent circuit factory holding the receivers' connection records.
    :param mode: Dynamic domain of the publisher; receivers are read from the same domain.
    :return: One usage per (published variable, receiving device), plus one empty usage per unused variable.
    """
    # Received copies of this publisher, grouped by the published stable identity.
    received_by_source: dict[int, list[InterconnectionUsage]] = dict()
    published_names: dict[int, str] = dict()
    published_variable: Var
    for published_variable in publisher.out_vars:
        received_by_source[published_variable.non_mutable_uid] = list()
        published_names[published_variable.non_mutable_uid] = published_variable.name

    device: DynamicDevice
    receiver: Block
    received_variable: Var
    edge: tuple[int, int]
    for device in devices:
        if device is not publisher_device:
            for receiver in get_interconnection_receivers(root=get_device_model(device=device, mode=mode),
                                                          source_idtag=publisher_device.idtag):
                for received_variable in receiver.out_vars:
                    # A received copy may also be wired to other variables, so
                    # every registered source is checked against the publisher.
                    substituted_vars: dict[int, Var] = dict()
                    substituted_vars[received_variable.non_mutable_uid] = received_variable
                    incoming_edges: list[tuple[int, int]] = var_factory.get_incoming_connections(
                        substituted_vars=substituted_vars
                    )
                    for edge in incoming_edges:
                        matches: list[InterconnectionUsage] | None = received_by_source.get(edge[0], None)
                        if matches is not None:
                            matches.append(InterconnectionUsage(published_name=published_names[edge[0]],
                                                                device_name=device.name,
                                                                device_idtag=device.idtag))
                        else:
                            pass
        else:
            pass

    # Emit in the publisher's port order, keeping unused outputs visible.
    usages: list[InterconnectionUsage] = list()
    for published_variable in publisher.out_vars:
        found: list[InterconnectionUsage] = received_by_source[published_variable.non_mutable_uid]
        if len(found) == 0:
            usages.append(InterconnectionUsage(published_name=published_variable.name,
                                               device_name="", device_idtag=""))
        else:
            usages.extend(found)
    return usages
