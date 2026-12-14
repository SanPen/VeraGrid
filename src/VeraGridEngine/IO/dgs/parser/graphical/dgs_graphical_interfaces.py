# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Decode source graphical interfaces independently of symbolic construction."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.controls.blkdiv import BlkDiv
from VeraGridEngine.IO.dgs.devices.controls.blkmul import BlkMul
from VeraGridEngine.IO.dgs.devices.controls.blksig import BlkSig
from VeraGridEngine.IO.dgs.devices.controls.blksum import BlkSum
from VeraGridEngine.IO.dgs.devices.controls.blkswt import BlkSwt


import re
from enum import IntEnum
from typing import TYPE_CHECKING, Dict, List, Set, Tuple



if TYPE_CHECKING:
    from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
else:
    pass


class DgsGraphicalConnectorKind(IntEnum):
    """Identify the connector categories encoded by graphical ``BlkSig`` rows."""

    Input = 1
    Output = 2
    LowerLimitInput = 3
    UpperLimitInput = 4


def normalize_graph_signal_name(name: str) -> str:
    """Normalize the exported label without its fan-out suffix.

    :param name: Raw graphical signal label.
    :return: Canonical source spelling.
    """
    text: str = name.strip().strip('"')
    text = re.sub(r'\(\d+\)$', '', text).strip()
    return text


def normalize_dgs_pointer_id(pointer_value: object | None) -> str:
    """Normalize one optional DGS pointer without inventing an identifier.

    :param pointer_value: Parsed pointer value or a DGS empty placeholder.
    :return: Trimmed identifier, or an empty string when no object is linked.
    """
    if pointer_value is None:
        pointer_id: str = ""
    elif isinstance(pointer_value, str):
        stripped_pointer_id: str = pointer_value.strip()
        if stripped_pointer_id in {"", "*"}:
            pointer_id = ""
        else:
            pointer_id = stripped_pointer_id
    else:
        pointer_id = str(pointer_value).strip()
    return pointer_id.lstrip('#')


def _parse_dgs_graphical_connector_kind(
        connector_code: int,
) -> DgsGraphicalConnectorKind | None:
    """
    Convert one raw connector code without rejecting vendor extensions.

    :param connector_code: Integer stored in ``iconfrom`` or ``iconto``.
    :return: Known connector category, or ``None`` for an implicit category.
    """
    connector_kind: DgsGraphicalConnectorKind | None
    if connector_code == int(DgsGraphicalConnectorKind.Input):
        connector_kind = DgsGraphicalConnectorKind.Input
    elif connector_code == int(DgsGraphicalConnectorKind.Output):
        connector_kind = DgsGraphicalConnectorKind.Output
    elif connector_code == int(DgsGraphicalConnectorKind.LowerLimitInput):
        connector_kind = DgsGraphicalConnectorKind.LowerLimitInput
    elif connector_code == int(DgsGraphicalConnectorKind.UpperLimitInput):
        connector_kind = DgsGraphicalConnectorKind.UpperLimitInput
    else:
        connector_kind = None
    return connector_kind


def _parse_effective_graphical_connector_kind(
        connector_code: int,
        endpoint_node: object,
        is_source_endpoint: bool,
) -> DgsGraphicalConnectorKind | None:
    """
    Resolve implicit connector direction for native graphical operators.

    PowerFactory writes connector code zero for ordinary native-operator pins.
    Direction is then carried by whether the operator is ``pnodfrom`` or
    ``pnodto`` in the corresponding signal row.

    :param connector_code: Raw connector category.
    :param endpoint_node: Parsed object at the signal endpoint.
    :param is_source_endpoint: Whether this is the ``pnodfrom`` endpoint.
    :return: Effective connector category, or ``None`` when unsupported.
    """
    connector_kind: DgsGraphicalConnectorKind | None = (
        _parse_dgs_graphical_connector_kind(connector_code=connector_code)
    )
    if connector_kind is not None:
        result: DgsGraphicalConnectorKind | None = connector_kind
    elif isinstance(endpoint_node, (BlkDiv, BlkMul, BlkSum, BlkSwt)):
        if is_source_endpoint:
            result = DgsGraphicalConnectorKind.Output
        else:
            result = DgsGraphicalConnectorKind.Input
    else:
        result = None
    return result


def blk_sum_slot_mode(blk_sum: BlkSum, slot: int) -> int:
    """Read the effective sign or disabled mode of a native summation pin.

    :param blk_sum: Exported summation operator.
    :param slot: Raw input pin ordinal.
    :return: Zero for addition, one for subtraction, two for a disabled pin.
    """
    raw_modes: tuple[int, ...] = (blk_sum.iInput0, blk_sum.iInput1, blk_sum.iInput2, blk_sum.iInput3)
    active_modes: tuple[int | None, ...] = (blk_sum.iInput0_act, blk_sum.iInput1_act, blk_sum.iInput2_act, blk_sum.iInput3_act)
    if 0 <= slot < len(raw_modes):
        active: int | None = active_modes[slot]
        if active in (0, 1, 2) and active is not None:
            return active
        else:
            return int(raw_modes[slot])
    else:
        return 2


def blk_sum_signal_specs(
        blk_sum: BlkSum,
        circuit: DgsCircuit,
) -> tuple[list[tuple[str, float]], list[str]]:
    """Read active sum inputs and public output labels from source cables.

    :param blk_sum: Exported summation operator.
    :param circuit: Authoritative source records.
    :return: Signed input terms and ordered unique output labels.
    """
    incoming: dict[int, str] = dict()
    outputs: list[str] = list()
    cable: BlkSig
    for cable in circuit.blksigs:
        name: str = normalize_graph_signal_name(cable.loc_name)
        if name:
            if normalize_dgs_pointer_id(cable.pnodto) == blk_sum.ID:
                incoming[cable.inodto] = name
            else:
                pass
            if normalize_dgs_pointer_id(cable.pnodfrom) == blk_sum.ID and name not in outputs:
                outputs.append(name)
            else:
                pass
        else:
            pass
    terms: list[tuple[str, float]] = list()
    slot: int
    for slot in range(4):
        input_name: str | None = incoming.get(slot, None)
        mode: int = blk_sum_slot_mode(blk_sum, slot)
        if input_name is not None and mode != 2:
            terms.append((input_name, 1.0 if mode == 0 else -1.0))
        else:
            pass
    return terms, outputs


def build_sum_runtime_input_index_by_connector(
        blk_sum: BlkSum,
        circuit: DgsCircuit,
) -> Dict[Tuple[DgsGraphicalConnectorKind, int], int]:
    """
    Map sparse native summation ports to compact runtime inputs.

    PowerFactory retains four raw slots and can disable any of them. The
    runtime block omits disabled slots, so the connector map must compact the
    remaining indices in the same order as the summation expression.

    :param blk_sum: Native graphical summation node.
    :param circuit: Parsed DGS circuit containing its cables.
    :return: Runtime indices keyed by ordinary connector and raw slot.
    """
    incoming_slots: Set[int] = set()
    signal: BlkSig

    # Record only concrete incoming cables owned by this summation node.
    for signal in circuit.blksigs:
        if (
                normalize_dgs_pointer_id(signal.pnodto) == str(blk_sum.ID)
                and normalize_graph_signal_name(signal.loc_name) != ''
        ):
            incoming_slots.add(int(signal.inodto))
        else:
            pass

    input_index_by_connector: Dict[
        Tuple[DgsGraphicalConnectorKind, int],
        int,
    ] = dict()
    runtime_input_index: int = 0
    raw_slot_index: int

    # Compact active raw slots in the same deterministic order as the block.
    for raw_slot_index in range(4):
        slot_is_executable: bool = (
            raw_slot_index in incoming_slots
            and blk_sum_slot_mode(blk_sum, raw_slot_index) != 2
        )
        if slot_is_executable:
            input_index_by_connector[
                (DgsGraphicalConnectorKind.Input, raw_slot_index)
            ] = runtime_input_index
            runtime_input_index += 1
        else:
            pass
    return input_index_by_connector


def collect_graphical_operator_signal_specs(
        node: BlkMul | BlkDiv,
        circuit: DgsCircuit,
) -> Tuple[List[Tuple[int, str]], List[Tuple[int, str]]]:
    """
    Collect ordered inputs and outputs for one native arithmetic operator.

    Native operator records do not declare their own interface. PowerFactory
    stores the executable port indices and signal names in ``BlkSig`` rows.

    :param node: Parsed multiplication or division record.
    :param circuit: Parsed DGS circuit containing the signal rows.
    :return: Ordered input and output ``(port, signal name)`` pairs.
    """
    incoming_by_index: Dict[int, str] = dict()
    outgoing_by_index: Dict[int, str] = dict()
    node_id: str = str(node.ID)
    signal: BlkSig
    for signal in circuit.blksigs:
        signal_name: str = normalize_graph_signal_name(signal.loc_name)
        source_kind: DgsGraphicalConnectorKind | None = (
            _parse_effective_graphical_connector_kind(
                connector_code=int(signal.iconfrom),
                endpoint_node=node,
                is_source_endpoint=True,
            )
        )
        target_kind: DgsGraphicalConnectorKind | None = (
            _parse_effective_graphical_connector_kind(
                connector_code=int(signal.iconto),
                endpoint_node=node,
                is_source_endpoint=False,
            )
        )
        if (
                normalize_dgs_pointer_id(signal.pnodto) == node_id
                and target_kind == DgsGraphicalConnectorKind.Input
                and signal_name != ''
        ):
            incoming_by_index[int(signal.inodto)] = signal_name
        else:
            pass
        if (
                normalize_dgs_pointer_id(signal.pnodfrom) == node_id
                and source_kind == DgsGraphicalConnectorKind.Output
                and signal_name != ''
        ):
            outgoing_by_index[int(signal.inodfrom)] = signal_name
        else:
            pass

    incoming_signals: List[Tuple[int, str]] = sorted(incoming_by_index.items())
    outgoing_signals: List[Tuple[int, str]] = sorted(outgoing_by_index.items())
    return incoming_signals, outgoing_signals


def get_graphical_switch_signal_specs(
        node: BlkSwt,
        circuit: DgsCircuit,
) -> Tuple[List[Tuple[int, str]], Tuple[DgsGraphicalConnectorKind, int], str, Dict[int, str]]:
    """Decode switch data, control and output pins in one source-only pass.

    :param node: Exported native switch.
    :param circuit: Source cable records.
    :return: Data inputs, control connector, control label and output labels.
    """
    data_inputs_by_port: Dict[int, str] = dict()
    control_inputs_by_port: Dict[
        Tuple[DgsGraphicalConnectorKind, int],
        str,
    ] = dict()
    outputs_by_port: Dict[int, str] = dict()
    signal: BlkSig

    # Classify every cable by structural endpoint and connector category.
    for signal in circuit.blksigs:
        signal_name: str = normalize_graph_signal_name(signal.loc_name)
        source_kind: DgsGraphicalConnectorKind | None = (
            _parse_effective_graphical_connector_kind(
                connector_code=int(signal.iconfrom),
                endpoint_node=node,
                is_source_endpoint=True,
            )
        )
        target_kind: DgsGraphicalConnectorKind | None = (
            _parse_effective_graphical_connector_kind(
                connector_code=int(signal.iconto),
                endpoint_node=node,
                is_source_endpoint=False,
            )
        )
        if (
                normalize_dgs_pointer_id(signal.pnodto) == str(node.ID)
                and signal_name != ''
        ):
            if target_kind == DgsGraphicalConnectorKind.Input:
                data_inputs_by_port[int(signal.inodto)] = signal_name
            elif target_kind in {
                DgsGraphicalConnectorKind.LowerLimitInput,
                DgsGraphicalConnectorKind.UpperLimitInput,
            }:
                control_inputs_by_port[
                    (target_kind, int(signal.inodto))
                ] = signal_name
            else:
                pass
        else:
            pass
        if (
                normalize_dgs_pointer_id(signal.pnodfrom) == str(node.ID)
                and source_kind == DgsGraphicalConnectorKind.Output
                and signal_name != ''
        ):
            outputs_by_port[int(signal.inodfrom)] = signal_name
        else:
            pass

    ordered_data_inputs: List[Tuple[int, str]] = sorted(data_inputs_by_port.items())
    if len(control_inputs_by_port) > 0:
        ordered_control_inputs: List[
            Tuple[Tuple[DgsGraphicalConnectorKind, int], str]
        ] = sorted(control_inputs_by_port.items())
        control_connector: Tuple[DgsGraphicalConnectorKind, int] = (
            ordered_control_inputs[0][0]
        )
        control_name: str = ordered_control_inputs[0][1]
    elif len(ordered_data_inputs) > 2:
        control_port: int
        if [port for port, _ in ordered_data_inputs] != [0, 1, 2]:
            raise ValueError(f"Unsupported native switch pin layout: {node.ID}")
        # Native ordinary pins: control, true input, false input.
        control_port, control_name = ordered_data_inputs.pop(0)
        ordered_data_inputs.reverse()
        control_connector = (DgsGraphicalConnectorKind.Input, control_port)
    else:
        control_name = ''
        control_connector = (DgsGraphicalConnectorKind.UpperLimitInput, 0)

    return ordered_data_inputs, control_connector, control_name, outputs_by_port
