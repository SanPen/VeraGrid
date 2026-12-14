# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression coverage for the structural classes used by vectorized RMS problems."""
from __future__ import annotations

from typing import Dict, List, Tuple

import pytest

import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.rms_models_types import build_equivalence_classes_dict
from VeraGridEngine.Utils.Symbolic.block import Block, compare_n_blocks_structurally
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def _machine(name: str, reference: Var | None) -> Tuple[Block, Dict[str, Var]]:
    """Angle driven by the speed difference to a reference frame, as DGS synchronous machines are.

    :param name: Model name.
    :param reference: External reference speed, or None for the reference machine, whose frame is its own speed.
    :return: The model and its variables by role.
    """
    speed: Var = Var("speed")
    phi: Var = Var("phi")
    frame: Var = speed if reference is None else reference
    model: Block = Block(name=name, state_vars=[phi], state_eqs=[speed - frame],
                         algebraic_vars=[speed], algebraic_eqs=[speed - phi * 2.0])
    return model, dict(speed=speed, phi=phi)


def _governor(name: str, reference: Var) -> Tuple[Block, Dict[str, Var]]:
    """A second structure reading the same external reference speed.

    :param name: Model name.
    :param reference: External reference speed.
    :return: The model and its variables by role.
    """
    power: Var = Var("power")
    model: Block = Block(name=name, algebraic_vars=[power], algebraic_eqs=[power - reference * 3.0])
    return model, dict(power=power)


def test_variable_alignments_remain_in_their_model_group() -> None:
    reference: Var = Var("speed")  # DGS binds the reference machine speed itself
    machine_a, vars_a = _machine("A", reference)
    machine_b, vars_b = _machine("B", reference)
    governor_c, vars_c = _governor("C", reference)
    governor_d, vars_d = _governor("D", reference)

    groups, alignments = compare_n_blocks_structurally([machine_a, machine_b, governor_c, governor_d], by_class=True)

    assert groups == {machine_a.uid: [machine_b.uid], governor_c.uid: [governor_d.uid]}
    assert alignments == {
        machine_a.uid: {reference.uid: [reference.uid], vars_a["speed"].uid: [vars_b["speed"].uid],
                        vars_a["phi"].uid: [vars_b["phi"].uid]},
        governor_c.uid: {reference.uid: [reference.uid], vars_c["power"].uid: [vars_d["power"].uid]},
    }


def test_reference_machine_forms_its_own_class() -> None:
    reference: Var = Var("speed")  # DGS binds the reference machine speed itself
    machine_a, vars_a = _machine("A", reference)
    machine_b, vars_b = _machine("B", reference)
    reference_machine, _ = _machine("reference", None)
    blocks: List[Block] = [machine_a, machine_b, reference_machine]

    groups, alignments = compare_n_blocks_structurally(blocks, by_class=True)

    assert groups == {machine_a.uid: [machine_b.uid], reference_machine.uid: []}
    assert alignments == {machine_a.uid: {reference.uid: [reference.uid], vars_a["speed"].uid: [vars_b["speed"].uid],
                                          vars_a["phi"].uid: [vars_b["phi"].uid]}}


def test_switch_models_have_an_equivalence_class() -> None:
    """The RMS problems register switches as branches, so the classification must own their models."""
    grid: MultiCircuit = MultiCircuit()
    bus_1: dev.Bus = grid.add_bus(dev.Bus(name="1"))
    bus_2: dev.Bus = grid.add_bus(dev.Bus(name="2"))
    switch: dev.Switch = grid.add_switch(dev.Switch(bus_from=bus_1, bus_to=bus_2))

    classes, _, _, _ = build_equivalence_classes_dict(grid)

    assert switch.rms_model.uid in classes


def _limiters(name: str, uids: Dict[str, int]) -> Tuple[Block, List[List[Var]]]:
    """Two identical limiter children (same names, different parameter gains) reading one input.

    :param name: Model name.
    :param uids: Fixed variable uids by role (u, out, ya, yb, ka, kb).
    :return: The model and, per sibling position, its output and gain variables.
    """
    u: Var = Var("u", uid=uids["u"])
    out: Var = Var("out", uid=uids["out"])
    siblings: List[List[Var]] = list()
    children: List[Block] = list()
    tag: str
    for tag in ("a", "b"):
        y: Var = Var("y", uid=uids["y" + tag])
        k: Var = Var("y_max", uid=uids["k" + tag])
        children.append(Block(name="Limiter", algebraic_vars=[y], algebraic_eqs=[y - u * k],
                              parameters={k: Const(2.0 if tag == "a" else 5.0)}))
        siblings.append([y, k])
    model: Block = Block(name=name, algebraic_vars=[u, out],
                         algebraic_eqs=[u - 1.0, out - siblings[0][0] - siblings[1][0]], children=children)
    return model, siblings


def _inline(name: str, gains: Tuple[float, float]) -> Block:
    """Two gain children whose gains are inline constants of their equations.

    :param name: Model name.
    :param gains: Gain of the first and of the second sibling.
    :return: The model.
    """
    u: Var = Var("u")
    out: Var = Var("out")
    children: List[Block] = list()
    outputs: List[Var] = list()
    gain: float
    for gain in gains:
        y: Var = Var("y")
        children.append(Block(name="Gain", algebraic_vars=[y], algebraic_eqs=[y - u * Const(gain)]))
        outputs.append(y)
    return Block(name=name, algebraic_vars=[u, out], algebraic_eqs=[u - 1.0, out - outputs[0] - outputs[1]],
                 children=children)


def _commuted(name: str, swap: bool) -> Block:
    """Two parameters with the same name and role, multiplied in either stored order.

    :param name: Model name.
    :param swap: Multiply k2 * k1 instead of k1 * k2 (same structural hash).
    :return: The model.
    """
    k1: Var = Var("k")
    k2: Var = Var("k")
    y0: Var = Var("y0")
    y1: Var = Var("y1")
    first = (k2 * k1) if swap else (k1 * k2)
    return Block(name=name, algebraic_vars=[y0, y1], algebraic_eqs=[y0 - first, y1 - (k1 - 1.0)],
                 parameters={k1: Const(2.0), k2: Const(3.0)})


REP = dict(u=1001, out=1002, ya=1003, yb=1004, ka=1005, kb=1006)
MEMBER_CROSSED = dict(u=2001, out=2002, ya=2003, yb=2004, ka=2006, kb=2005)  # smaller gain uid on the SECOND sibling
MEMBER_ORDERED = dict(u=2001, out=2002, ya=2003, yb=2004, ka=2005, kb=2006)


@pytest.mark.parametrize("member_uids", [MEMBER_CROSSED, MEMBER_ORDERED], ids=["crossed_uids", "ordered_uids"])
def test_siblings_pair_position_by_position(member_uids: Dict[str, int]) -> None:
    """The vectorized problems scatter representative row k to member row k, so sibling k pairs with sibling k."""
    rep, rep_siblings = _limiters("A", REP)
    member, member_siblings = _limiters("B", member_uids)

    groups, alignments = compare_n_blocks_structurally([rep, member], by_class=True)

    assert groups == {rep.uid: [member.uid]}
    mapping: Dict[int, int] = {source: targets[0] for source, targets in alignments[rep.uid].items()}
    rep_vars: List[Var]
    member_vars: List[Var]
    for rep_vars, member_vars in zip(rep_siblings, member_siblings):
        assert [mapping[var.uid] for var in rep_vars] == [var.uid for var in member_vars]


def test_swapped_inline_constants_form_their_own_class() -> None:
    """Same multiset of equations, but member equation k is not representative equation k."""
    rep: Block = _inline("A", (2.0, 5.0))
    member: Block = _inline("B", (5.0, 2.0))

    groups, _ = compare_n_blocks_structurally([rep, member], by_class=True)

    assert groups == {rep.uid: [], member.uid: []}


def test_commuted_operands_form_their_own_class() -> None:
    """A stored operand order that differs keeps the member out of the class, even when the math agrees.

    k1*k2 and k2'*k1' are equal values, so sharing the class would also be correct; the positional walk is
    deliberately conservative: it pairs k1 -> k2' at e0, meets k1 against k1' at e1, and rejects instead of
    searching. The cost is one extra class, never a misaligned row. Names, roles and hashes agree at every leaf,
    so this case pins the forward-pair rule.
    """
    rep: Block = _commuted("A", swap=False)
    member: Block = _commuted("B", swap=True)

    groups, _ = compare_n_blocks_structurally([rep, member], by_class=True)

    assert groups == {rep.uid: [], member.uid: []}


def test_shared_input_alignments_remain_in_their_model_group() -> None:
    """Keep a shared external input's peers scoped to each real model class.

    :return: None.
    """
    shared: Var = Var('shared')
    index: int
    outputs: list[Var] = list(Var('output') for index in range(5))
    blocks: list[Block] = list()
    output: Var
    for index, output in enumerate(outputs):
        gain: float = 1.0 if index < 2 else 2.0
        blocks.append(Block(in_vars=list((shared,)), algebraic_vars=list((output,)),
                            algebraic_eqs=list((output - gain * shared,))))
    groups: dict[int, list[int]]
    alignments: dict[int, dict[int, list[int]]]
    groups, alignments = compare_n_blocks_structurally(blocks, by_class=True)
    assert groups == dict(((blocks[0].uid, list((blocks[1].uid,))),
                           (blocks[2].uid, list((blocks[3].uid, blocks[4].uid)))))
    assert alignments[blocks[0].uid][shared.uid] == list((shared.uid,))
    assert alignments[blocks[2].uid][shared.uid] == list((shared.uid, shared.uid))
    assert alignments[blocks[0].uid][outputs[0].uid] == list((outputs[1].uid,))
    assert alignments[blocks[2].uid][outputs[2].uid] == list((outputs[3].uid, outputs[4].uid))


def test_partial_dependency_alignment_does_not_merge_models() -> None:
    """Reject identical equation shapes with different dependency sharing.

    :return: None.
    """
    a: Var = Var('a')
    b: Var = Var('b')
    c: Var = Var('c')
    d: Var = Var('d')
    anchor: Var = Var('anchor')
    x: Var = Var('x')
    y: Var = Var('y')
    z: Var = Var('z')
    peer_anchor: Var = Var('peer_anchor')
    first: Block = Block(algebraic_vars=list((a, b, c, d, anchor)),
                         algebraic_eqs=list((a - b, c - d, anchor * 3.0)))
    second: Block = Block(algebraic_vars=list((x, y, z, peer_anchor)),
                          algebraic_eqs=list((x - x, y - z, peer_anchor * 3.0)))
    groups: dict[int, list[int]]
    alignments: dict[int, dict[int, list[int]]]
    groups, alignments = compare_n_blocks_structurally(list((first, second)), by_class=True)
    assert groups == dict(((first.uid, list()), (second.uid, list())))
    assert alignments == dict()


def test_switch_model_receives_a_vectorized_category() -> None:
    """Include a physical switch in the same category ownership used by RMS.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = Bus(name='Source')
    target: Bus = Bus(name='Target')
    grid.add_bus(source)
    grid.add_bus(target)
    connector: Switch = Switch(bus_from=source, bus_to=target)
    power: Var = Var('power')
    connector.rms_model = Block(algebraic_vars=list((power,)), algebraic_eqs=list((power,)))
    grid.add_switch(connector)
    groups, variables, composition, owners = build_equivalence_classes_dict(grid)
    assert connector.rms_model.uid in groups
    assert connector.rms_model.uid in owners[connector.rms_model.uid]


@pytest.mark.parametrize("shared_first", (False, True))
def test_cross_equation_sharing_keeps_models_apart(shared_first: bool) -> None:
    """Keep apart models with equal equation hashes whose variable reuse across equations differs.

    Equation hashes cannot see a variable shared by two equations. With the distinct model as
    representative (shared_first=False), the walk pairs its two variables onto the shared one and
    only the one-to-one rule rejects the class. With the shared model first, the walk itself
    rejects it, because one representative variable would need two partners.

    :param shared_first: Classify the model with the shared variable first.
    :return: None.
    """
    a: Var = Var("a")
    b: Var = Var("b")
    u: Var = Var("u")
    x: Var = Var("a")
    y: Var = Var("b")
    p: Var = Var("u")
    q: Var = Var("u")
    shared: Block = Block(algebraic_vars=[a, b, u], algebraic_eqs=[a - u, b - u, u - 1.0])
    distinct: Block = Block(algebraic_vars=[x, y, p, q], algebraic_eqs=[x - p, y - q, p - 1.0])
    blocks: List[Block] = [shared, distinct] if shared_first else [distinct, shared]

    groups, alignments = compare_n_blocks_structurally(blocks, by_class=True)

    assert groups == {blocks[0].uid: [], blocks[1].uid: []}
    assert alignments == dict()


def _equation_variable_uids(model: Block) -> set[int]:
    """Collect the variables read by every equation of a model hierarchy.

    :param model: Classified model.
    :return: Variable uids of all its equations.
    """
    uids: set[int] = set()
    child: Block
    for child in model.get_all_blocks():
        for equation in child.get_all_equations_list():
            uids.update(variable.uid for variable in equation.get_vars())
    return uids


def test_accepted_classes_pair_every_equation_variable() -> None:
    """Pair every equation variable of the representative and of each member in an accepted class.

    Regression oracle for the variable walk: these corpora use only Var, Const and BinOp nodes.

    :return: None.
    """
    reference: Var = Var("speed")
    shared: Var = Var("shared")
    outputs: List[Var] = list(Var("output") for _ in range(4))
    corpus: List[List[Block]] = [
        [_machine("A", reference)[0], _machine("B", reference)[0], _machine("R", None)[0],
         _governor("C", reference)[0], _governor("D", reference)[0]],
        [_limiters("A", REP)[0], _limiters("B", MEMBER_CROSSED)[0], _limiters("C", MEMBER_ORDERED)[0]],
        list(Block(in_vars=[shared], algebraic_vars=[output], algebraic_eqs=[output - 2.0 * shared])
             for output in outputs),
    ]
    accepted: int = 0
    blocks: List[Block]
    for blocks in corpus:
        by_uid: Dict[int, Block] = dict((block.uid, block) for block in blocks)
        groups, alignments = compare_n_blocks_structurally(blocks, by_class=True)
        for representative, members in groups.items():
            if members:
                mapping: Dict[int, List[int]] = alignments[representative]
                assert set(mapping) == _equation_variable_uids(by_uid[representative])
                for position, member in enumerate(members):
                    assert set(targets[position] for targets in mapping.values()) == _equation_variable_uids(
                        by_uid[member])
                accepted += len(members)
            else:
                pass
    assert accepted == 7
