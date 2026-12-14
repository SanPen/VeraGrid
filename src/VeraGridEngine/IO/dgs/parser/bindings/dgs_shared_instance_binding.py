# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""DSL instances shared by several composites (PowerFactory User Manual, p. 765).

A DSL model may sit in slots of several composite models while its inputs are connected only once. The composite
holding it (``fold_id``) owns it and wires its inputs; the others only read its outputs. The owner builds the
instance; a reading composite builds nothing in that slot and its consumers are linked to the owner's outputs
once every device exists.
"""
from __future__ import annotations

from VeraGridEngine.IO.dgs.parser.bindings.dgs_block_paths import translate_slot_blocks_to_runtime

from VeraGridEngine.IO.dgs.devices.controls.blksig import BlkSig
from VeraGridEngine.IO.dgs.devices.controls.blkslot import BlkSlot
from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

from enum import Enum
import re
from typing import Dict, List, Tuple

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

from VeraGridEngine.IO.dgs.parser.graphical.dgs_graphical_interfaces import normalize_graph_signal_name

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var


class DgsSharedInstanceRole(Enum):
    """How one composite relates to a DSL instance it shares with other composites."""
    Reference = 'reference'
    OwnerMismatch = 'owner_mismatch'
    WiredTwice = 'wired_twice'


class DgsSharedInstance:
    """One composite slot holding a DSL instance that another composite owns.

    :param element: Shared ElmDsl.
    :param composite_id: Composite whose slot holds the instance.
    :param slot_id: That slot.
    :param role: Rule outcome for this composite.
    :param owner_id: Composite named by the instance ``fold_id``.
    :param owner_slot_id: Owner slot holding the instance, when the owner lists it.
    :param wiring_ids: In-service composites whose slot receives input cables.
    """
    __slots__ = ('element', 'composite_id', 'slot_id', 'role', 'owner_id', 'owner_slot_id', 'wiring_ids')

    def __init__(self, element: ElmDsl, composite_id: str, slot_id: str, role: DgsSharedInstanceRole,
                 owner_id: str, owner_slot_id: str | None, wiring_ids: Tuple[str, ...]) -> None:
        """Store one rule outcome.

        :param element: Shared ElmDsl.
        :param composite_id: Composite whose slot holds the instance.
        :param slot_id: That slot.
        :param role: Rule outcome for this composite.
        :param owner_id: Composite named by the instance ``fold_id``.
        :param owner_slot_id: Owner slot holding the instance, when the owner lists it.
        :param wiring_ids: In-service composites whose slot receives input cables.
        :return: None.
        """
        self.element: ElmDsl = element
        self.composite_id: str = composite_id
        self.slot_id: str = slot_id
        self.role: DgsSharedInstanceRole = role
        self.owner_id: str = owner_id
        self.owner_slot_id: str | None = owner_slot_id
        self.wiring_ids: Tuple[str, ...] = wiring_ids

    def describe(self) -> str:
        """Name the instance and the composites involved.

        :return: Text for diagnostics and errors.
        """
        return (f"DSL instance {self.element.loc_name} ({self.element.ID}) in composite {self.composite_id} slot "
                f"{self.slot_id}; owner by fold_id {self.owner_id}; inputs wired in {list(self.wiring_ids)}")


def _pointer_id(value: object) -> str:
    """Normalize one DGS pointer.

    :param value: Raw pointer.
    :return: FID, or an empty string for an empty pointer.
    """
    text: str = str(value).strip().lstrip('#')
    return '' if text in ('', 'None') else text


def build_dgs_shared_instances(circuit: DgsCircuit) -> Dict[Tuple[str, str], DgsSharedInstance]:
    """Classify every DSL instance listed in slots of more than one in-service composite.

    The composite of the instance ``fold_id`` owns it; the in-service composites whose slot receives input cables
    wire it. A composite whose slot receives none reads the owner's instance when exactly the owner wires it, and
    the owner differing from the only wiring composite is reported. When several composites wire it, every one keeps
    its own instance and the case is reported.

    :param circuit: Parsed DGS circuit.
    :return: Outcomes keyed by (composite FID, element FID); owners and unshared instances are absent.
    """
    dsl_by_id: Dict[str, ElmDsl] = dict((_pointer_id(element.ID), element) for element in circuit.elmdsls)
    cables_in: Dict[str, int] = dict()
    signal: BlkSig
    for signal in circuit.blksigs:
        target: str = _pointer_id(signal.pnodto)
        cables_in[target] = cables_in.get(target, 0) + 1
    places: Dict[str, List[Tuple[ElmComp, str]]] = dict()
    composite: ElmComp
    for composite in circuit.elmcomps:
        slot_id: object
        element_id: object
        for slot_id, element_id in zip(composite.pblk, composite.pelm):
            if _pointer_id(element_id) in dsl_by_id and _pointer_id(slot_id):
                places.setdefault(_pointer_id(element_id), list()).append((composite, _pointer_id(slot_id)))
            else:
                pass
    outcomes: Dict[Tuple[str, str], DgsSharedInstance] = dict()
    element_id: str
    for element_id, where in places.items():
        if len(set(_pointer_id(place[0].ID) for place in where)) < 2:
            continue
        element: ElmDsl = dsl_by_id[element_id]
        owner_id: str = _pointer_id(element.fold_id)
        owner_slots: List[str] = list(slot for place, slot in where if _pointer_id(place.ID) == owner_id)
        owner_slot_id: str | None = owner_slots[0] if len(owner_slots) == 1 else None
        live: List[Tuple[ElmComp, str]] = list(place for place in where if int(place[0].outserv or 0) == 0)
        wiring: Tuple[str, ...] = tuple(sorted(set(_pointer_id(place.ID) for place, slot in live
                                                   if cables_in.get(slot, 0) > 0)))
        place_composite: ElmComp
        place_slot: str
        for place_composite, place_slot in live:
            composite_id: str = _pointer_id(place_composite.ID)
            role: DgsSharedInstanceRole | None = None
            if len(wiring) > 1:
                role = DgsSharedInstanceRole.WiredTwice
            elif composite_id in wiring:
                role = None
            elif wiring == (owner_id,) or (len(wiring) == 0 and owner_slot_id is not None
                                           and cables_in.get(owner_slot_id, 0) > 0):
                # The second case is an owner out of service: it still owns the instance.
                role = DgsSharedInstanceRole.Reference
            elif len(wiring) == 1:
                role = DgsSharedInstanceRole.OwnerMismatch
            else:
                role = None
            if role is not None:
                outcomes[(composite_id, element_id)] = DgsSharedInstance(
                    element, composite_id, place_slot, role, owner_id, owner_slot_id, wiring)
            else:
                pass
    return outcomes


def _slot_components(labels: List[str], index: int) -> List[str]:
    """Scalar signal names of one slot connector.

    :param labels: Declared connector labels of one slot side.
    :param index: Connector ordinal.
    :return: Ordered scalar names; empty when the ordinal is out of range.
    """
    if 0 <= index < len(labels):
        return list(name.strip() for name in re.split(r'[;,]', labels[index]) if name.strip())
    else:
        return list()


def _one(variables: List[Var], name: str, shared: DgsSharedInstance, what: str) -> Var:
    """Return the only variable with a name, or fail closed naming the instance.

    :param variables: Candidates.
    :param name: Signal name.
    :param shared: Instance being linked.
    :param what: Role of the variable, for the error.
    :return: The unique variable.
    """
    found: List[Var] = list(variable for variable in variables if variable.name == name)
    if len(found) != 1:
        raise ValueError(f"Shared DSL {what} '{name}' is missing or ambiguous: {shared.describe()}")
    else:
        return found[0]


def _position(variables: List[Var], variable: Var) -> int:
    """Position of one variable object, by identity.

    :param variables: Ordered variables of a block.
    :param variable: Variable to locate.
    :return: Its index.
    """
    return next(index for index, candidate in enumerate(variables) if candidate is variable)


def bind_dgs_shared_instances(circuit: MultiCircuit,
                              dgs_circuit: DgsCircuit,
                              templates_by_root_dgs_id: Dict[str, RmsModelTemplate | EmtModelTemplate],
                              child_blocks_by_root_and_slot_id: Dict[str, Dict[str, Block]],
                              logger: Logger) -> int:
    """Link the consumers of every referenced DSL instance to the owner's outputs.

    Runs after all templates are activated, like the cross-machine links of the PSS/E importer: each consumer input
    of the reading device model is connected to the owner's output in the owning device model. A reference whose
    owner was not materialized, and an instance wired in several composites, are reported by name.

    :param circuit: Imported circuit with activated device models.
    :param dgs_circuit: Parsed DGS circuit.
    :param templates_by_root_dgs_id: Final templates keyed by root composite FID.
    :param child_blocks_by_root_and_slot_id: Exact template slot blocks keyed by root and slot FID.
    :param logger: Diagnostic sink.
    :return: Number of linked consumer inputs.
    """

    slot_by_id: Dict[str, BlkSlot] = dict((_pointer_id(slot.ID), slot) for slot in dgs_circuit.blkslots)
    device_by_template: Dict[int, DynamicDevice] = dict()
    device: DynamicDevice
    for device in circuit.get_all_elements_iter():
        if isinstance(device, DynamicDevice):
            for template in (device.rms_template, device.emt_template):
                if template is not None:
                    device_by_template[id(template)] = device
                else:
                    pass
        else:
            pass
    linked: int = 0
    shared: DgsSharedInstance
    for shared in build_dgs_shared_instances(dgs_circuit).values():
        if shared.role == DgsSharedInstanceRole.WiredTwice:
            logger.add_warning(msg='DGS shared DSL instance wired in several composites; each keeps its own',
                               device=shared.element.loc_name, value=shared.describe())
            continue
        elif shared.role != DgsSharedInstanceRole.Reference:
            continue
        else:
            pass
        consumer_template = templates_by_root_dgs_id.get(shared.composite_id, None)
        owner_template = templates_by_root_dgs_id.get(shared.owner_id, None)
        if consumer_template is None:
            continue
        elif owner_template is None or shared.owner_slot_id is None:
            logger.add_warning(msg='DGS shared DSL instance owner not materialized; consumers left unlinked',
                               device=shared.element.loc_name, value=shared.describe())
            continue
        else:
            pass
        consumer_blocks: Dict[str, Block] = child_blocks_by_root_and_slot_id.get(shared.composite_id, dict())
        owner_block: Block | None = child_blocks_by_root_and_slot_id.get(shared.owner_id, dict()).get(
            shared.owner_slot_id, None)
        consumer_slot: BlkSlot | None = slot_by_id.get(shared.slot_id, None)
        owner_slot: BlkSlot | None = slot_by_id.get(shared.owner_slot_id, None)
        if owner_block is None or consumer_slot is None or owner_slot is None:
            raise ValueError(f"Shared DSL owner block or slot contract is missing: {shared.describe()}")
        else:
            pass
        owner_names: List[str] = list(name for index in range(len(owner_slot.outputs))
                                      for name in _slot_components(owner_slot.outputs, index))
        pairs: List[Tuple[Block, Var, Var]] = list()
        signal: BlkSig
        for signal in dgs_circuit.blksigs:
            if _pointer_id(signal.pnodfrom) != shared.slot_id:
                continue
            else:
                pass
            target_block: Block | None = consumer_blocks.get(_pointer_id(signal.pnodto), None)
            produced: List[str] = _slot_components(consumer_slot.outputs, int(signal.inodfrom))
            # A consumer input carries the label of the cable that feeds it, as in the connection map.
            consumed: List[str] = list(normalize_graph_signal_name(name) for name in str(signal.loc_name).split(';')
                                       if normalize_graph_signal_name(name))
            if target_block is None or len(produced) == 0 or len(produced) != len(consumed):
                raise ValueError(f"Shared DSL cable {signal.ID} has no exact consumer port: {shared.describe()}")
            else:
                pass
            produced_name: str
            consumed_name: str
            for produced_name, consumed_name in zip(produced, consumed):
                # Signal names match between the two slot contracts, never positions.
                if owner_names.count(produced_name) != 1:
                    raise ValueError(f"Shared DSL output '{produced_name}' has no unique owner output: "
                                     f"{shared.describe()}")
                else:
                    pass
                pairs.append((target_block, _one(target_block.in_vars, consumed_name, shared, 'consumer input'),
                              _one(owner_block.out_vars, produced_name, shared, 'owner output')))
        consumer_device: DynamicDevice | None = device_by_template.get(id(consumer_template), None)
        owner_device: DynamicDevice | None = device_by_template.get(id(owner_template), None)
        if consumer_device is None:
            continue
        elif owner_device is None:
            logger.add_warning(msg='DGS shared DSL instance owner not materialized; consumers left unlinked',
                               device=shared.element.loc_name, value=shared.describe())
            continue
        else:
            pass
        # Each template keeps its variables in its own factory, so the link between two devices lives in their
        # models, which share the circuit factory (and persist with it).
        consumer_model: Block = (consumer_device.rms_model if consumer_template is consumer_device.rms_template
                                 else consumer_device.emt_model)
        owner_model: Block = (owner_device.rms_model if owner_template is owner_device.rms_template
                              else owner_device.emt_model)
        runtime_consumers: Dict[str, Block] = translate_slot_blocks_to_runtime(consumer_template.block,
                                                                                consumer_model, consumer_blocks)
        runtime_owner: Block | None = translate_slot_blocks_to_runtime(
            owner_template.block, owner_model, dict(((shared.owner_slot_id, owner_block),))).get(
            shared.owner_slot_id, None)
        consumer_slot_by_block: Dict[int, str] = dict((id(block), slot_id) for slot_id, block in consumer_blocks.items())
        target_block_: Block
        consumer_var: Var
        owner_var: Var
        for target_block_, consumer_var, owner_var in pairs:
            runtime_target: Block | None = runtime_consumers.get(consumer_slot_by_block[id(target_block_)], None)
            if runtime_target is None or runtime_owner is None:
                raise ValueError(f"Shared DSL runtime pairing is incomplete: {shared.describe()}")
            else:
                circuit.var_factory.add_connection(
                    var_to_subs=runtime_target.in_vars[_position(target_block_.in_vars, consumer_var)],
                    incoming_var=runtime_owner.out_vars[_position(owner_block.out_vars, owner_var)])
                linked += 1
    return linked
