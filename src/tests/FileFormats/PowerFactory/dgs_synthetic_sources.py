# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Synthetic DGS sources shared by the public and the private PowerFactory tests.

They build complete graphical controllers in memory, so they need no exported grid.
"""
from __future__ import annotations

import VeraGridEngine.IO.dgs.devices as dgs_dev
from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit


def cable(identifier: str, source: str, target: str, source_port: int = 0,
          target_port: int = 0, source_kind: int = 2, target_kind: int = 1) -> dgs_dev.BlkSig:
    """Declare an exact graphical port connection.

    :param identifier: Source cable identifier.
    :param source: Source node identifier.
    :param target: Target node identifier.
    :param source_port: Source connector ordinal.
    :param target_port: Target connector ordinal.
    :param source_kind: Input or output connector code.
    :param target_kind: Input or output connector code.
    :return: Source cable.
    """
    result: dgs_dev.BlkSig = dgs_dev.BlkSig()
    result.ID = identifier
    result.pnodfrom = source
    result.pnodto = target
    result.inodfrom = source_port
    result.inodto = target_port
    result.iconfrom = source_kind
    result.iconto = target_kind
    result.loc_name = identifier
    return result


def nested_source() -> DgsCircuit:
    """Create two occurrences of one graphical macro with independent gains.

    :return: Complete source with a direct ElmDsl slot and nested BlkRefs.
    """
    source: DgsCircuit = DgsCircuit()
    identifier: str
    inputs: list[str]
    outputs: list[str]
    params: list[str]
    equations: list[str]
    for identifier, inputs, outputs, params, equations in (
        ('frame', list(('u',)), list(('a', 'b')), list(), list()),
        ('outer', list(('u',)), list(('a', 'b')), list(), list()),
        ('nested', list(('x',)), list(('y',)), list(('K',)), list()),
        ('gain', list(('v',)), list(('z',)), list(('g',)), list(('z=g*v',))),
    ):
        definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
        definition.ID = identifier
        definition.loc_name = identifier
        definition.isMacro = 1
        definition.inputs = inputs
        definition.outputs = outputs
        definition.params = params
        definition.equations_raw = equations
        source.blkdefs.append(definition)
    root: dgs_dev.ElmComp = dgs_dev.ElmComp()
    root.ID = 'root'
    root.loc_name = 'Nested example'
    root.typ_id = 'frame'
    root.pblk = list(('slot',))
    root.pelm = list(('dsl',))
    source.elmcomps.append(root)
    instance: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    instance.ID = 'dsl'
    instance.typ_id = 'outer'
    instance.loc_name = 'outer'
    instance.fold_id = 'root'
    source.elmdsls.append(instance)
    slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
    slot.ID = 'slot'
    slot.loc_name = 'outer'
    slot.filtmod = 'ElmDsl*'
    slot.inputs = list(('u',))
    slot.outputs = list(('a', 'b'))
    source.blkslots.append(slot)
    gain: str
    for identifier, gain in (('first', '2'), ('second', '3')):
        reference: dgs_dev.BlkRef = dgs_dev.BlkRef()
        reference.ID = identifier
        reference.typ_id = 'nested'
        reference.cdisName = identifier
        reference.params = list((gain,))
        source.blkrefs.append(reference)
        output_port: int = 0 if identifier == 'first' else 1
        source.blksigs.extend((cable(f'in_{identifier}', 'outer', identifier, source_kind=1),
                               cable(f'out_{identifier}', identifier, 'outer', target_port=output_port, target_kind=2)))
    leaf: dgs_dev.BlkRef = dgs_dev.BlkRef()
    leaf.ID = 'leaf'
    leaf.typ_id = 'gain'
    leaf.cdisName = 'Gain'
    leaf.params = list(('K',))
    source.blkrefs.append(leaf)
    source.blksigs.extend((cable('nested_in', 'nested', 'leaf', source_kind=1),
                           cable('nested_out', 'leaf', 'nested', target_kind=2)))
    return source


def source_with_empty_slots() -> DgsCircuit:
    """Create a wired input after an unwired initialized private input.

    :return: Complete source with no explicit slot interfaces.
    """
    source: DgsCircuit = DgsCircuit()
    frame: dgs_dev.BlkDef = dgs_dev.BlkDef()
    frame.ID = 'frame'
    frame.loc_name = 'frame'
    source.blkdefs.append(frame)
    root: dgs_dev.ElmComp = dgs_dev.ElmComp()
    root.ID = 'root'
    root.loc_name = 'Example'
    root.typ_id = 'frame'
    root.pblk = list(('source_slot', 'target_slot'))
    root.pelm = list(('source_instance', 'target_instance'))
    source.elmcomps.append(root)
    identifier: str
    inputs: list[str]
    outputs: list[str]
    equations: list[str]
    for identifier, inputs, outputs, equations in (
        ('source', list(('setpoint',)), list(('out',)), list(('inc(setpoint)=3', 'out=2*setpoint'))),
        ('target', list(('held', 'signal')), list(('result',)),
         list(('inc(held)=5', 'inc(signal)=6', 'result=held+signal'))),
    ):
        definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
        definition.ID = identifier
        definition.loc_name = identifier
        definition.inputs = inputs
        definition.outputs = outputs
        definition.equations_raw = equations
        source.blkdefs.append(definition)
        instance: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
        instance.ID = f'{identifier}_instance'
        instance.loc_name = identifier
        instance.typ_id = identifier
        instance.fold_id = root.ID
        source.elmdsls.append(instance)
        slot: dgs_dev.BlkSlot = dgs_dev.BlkSlot()
        slot.ID = f'{identifier}_slot'
        slot.loc_name = identifier
        slot.filtmod = 'ElmDsl*'
        source.blkslots.append(slot)
    cable: dgs_dev.BlkSig = dgs_dev.BlkSig()
    cable.ID = 'wire'
    cable.pnodfrom = 'source_slot'
    cable.pnodto = 'target_slot'
    cable.inodfrom = 0
    cable.inodto = 1
    cable.iconfrom = 2
    cable.iconto = 1
    cable.loc_name = 'different_public_alias'
    source.blksigs.append(cable)
    return source
