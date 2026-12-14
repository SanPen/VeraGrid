# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistence contract for Dynamic Editor signal-pair diagram relations."""

from typing import Any, Dict

from VeraGridEngine.Devices.Diagrams.block_diagram import (
    BlockDiagram,
    BlockDiagramSignalPair,
)


def test_signal_pair_relation_round_trip_and_copy_are_independent() -> None:
    """Persist one From with several To blocks without symbolic identities.

    :return: None.
    """
    diagram: BlockDiagram = BlockDiagram()
    from_block_uid: int = 101
    first_to_block_uid: int = 201
    second_to_block_uid: int = 202

    assert diagram.add_signal_pair(
        signal_pair_uid=from_block_uid,
        from_block_uid=from_block_uid,
        to_block_uid=first_to_block_uid,
    )
    assert diagram.add_signal_pair(
        signal_pair_uid=from_block_uid,
        from_block_uid=from_block_uid,
        to_block_uid=second_to_block_uid,
    )
    assert diagram.add_signal_pair(
        signal_pair_uid=from_block_uid,
        from_block_uid=from_block_uid,
        to_block_uid=second_to_block_uid,
    )

    persisted_data: Dict[str, Any] = diagram.to_dict()
    restored_diagram: BlockDiagram = BlockDiagram()
    restored_diagram.parse(data=persisted_data)
    restored_pair: BlockDiagramSignalPair | None = restored_diagram.get_signal_pair(
        signal_pair_uid=from_block_uid,
    )

    assert restored_pair is not None
    assert restored_pair.get_signal_pair_uid() == from_block_uid
    assert restored_pair.get_from_block_uid() == from_block_uid
    assert restored_pair.get_to_block_uids() == (
        first_to_block_uid,
        second_to_block_uid,
    )

    copied_diagram: BlockDiagram = restored_diagram.copy()
    assert copied_diagram.remove_signal_pair_output(
        signal_pair_uid=from_block_uid,
        to_block_uid=first_to_block_uid,
    )
    copied_pair: BlockDiagramSignalPair | None = copied_diagram.get_signal_pair(
        signal_pair_uid=from_block_uid,
    )

    assert copied_pair is not None
    assert copied_pair.get_to_block_uids() == (second_to_block_uid,)
    assert restored_pair.get_to_block_uids() == (
        first_to_block_uid,
        second_to_block_uid,
    )


def test_signal_pair_relation_rejects_a_different_from_owner() -> None:
    """Prevent one family UID from merging two unrelated From blocks.

    :return: None.
    """
    diagram: BlockDiagram = BlockDiagram()
    from_block_uid: int = 301

    assert diagram.add_signal_pair(
        signal_pair_uid=from_block_uid,
        from_block_uid=from_block_uid,
        to_block_uid=401,
    )
    assert not diagram.add_signal_pair(
        signal_pair_uid=from_block_uid,
        from_block_uid=302,
        to_block_uid=402,
    )
    assert not diagram.add_signal_pair(
        signal_pair_uid=999,
        from_block_uid=from_block_uid,
        to_block_uid=403,
    )

    signal_pair: BlockDiagramSignalPair | None = diagram.get_signal_pair(
        signal_pair_uid=from_block_uid,
    )
    assert signal_pair is not None
    assert signal_pair.get_to_block_uids() == (401,)


def test_signal_pair_reverse_lookup_rejects_ambiguous_output_ownership() -> None:
    """Resolve one To owner only when the persisted relation is unique.

    :return: None.
    """
    diagram: BlockDiagram = BlockDiagram()
    first_pair: BlockDiagramSignalPair = BlockDiagramSignalPair(
        signal_pair_uid=501,
        from_block_uid=501,
        to_block_uids=list((601,)),
    )
    second_pair: BlockDiagramSignalPair = BlockDiagramSignalPair(
        signal_pair_uid=502,
        from_block_uid=502,
        to_block_uids=list((602,)),
    )
    diagram.signal_pair_data[first_pair.get_signal_pair_uid()] = first_pair
    diagram.signal_pair_data[second_pair.get_signal_pair_uid()] = second_pair

    assert diagram.get_signal_pair_by_to_block_uid(601) is first_pair
    assert diagram.get_signal_pair_by_to_block_uid(602) is second_pair
    assert diagram.get_signal_pair_by_to_block_uid(999) is None

    # Malformed persistence must not be resolved according to insertion order.
    second_pair.add_to_block_uid(601)
    assert diagram.get_signal_pair_by_to_block_uid(601) is None


def test_legacy_diagram_without_signal_pair_section_remains_readable() -> None:
    """Load an old block diagram before editor-side pair migration occurs.

    :return: None.
    """
    legacy_data: Dict[str, Any] = dict(
        status=None,
        nodes_data=dict(),
        cons_data=dict(),
        projection_nodes_data=dict(),
    )
    diagram: BlockDiagram = BlockDiagram()

    diagram.parse(data=legacy_data)

    assert len(diagram.signal_pair_data) == 0
    assert diagram.empty()
