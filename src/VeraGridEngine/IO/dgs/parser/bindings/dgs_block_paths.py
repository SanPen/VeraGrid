# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from typing import Dict, Tuple
from VeraGridEngine.Utils.Symbolic.block import Block


def _find_block_child_path(
        root_block: Block,
        target_block: Block,
) -> Tuple[int, ...] | None:
    """Find one child's structural index path inside a canonical block tree.

    :param root_block: Canonical template root to traverse.
    :param target_block: Canonical descendant selected by an exact DGS slot FID.
    :return: Child-index path, an empty path for the root, or ``None``.
    """
    if root_block is target_block:
        return tuple()
    else:
        pass

    child_index: int
    child_block: Block
    for child_index, child_block in enumerate(root_block.children):
        child_path: Tuple[int, ...] | None = _find_block_child_path(
            root_block=child_block,
            target_block=target_block,
        )
        if child_path is None:
            pass
        else:
            return (child_index,) + child_path
    return None


def _resolve_block_child_path(
        root_block: Block,
        child_path: Tuple[int, ...],
) -> Block | None:
    """Resolve a canonical child path in one duplicated runtime block tree.

    :param root_block: Activated device or logical-controller block root.
    :param child_path: Structural child indices derived from its template.
    :return: Homologous runtime block, or ``None`` if structures diverged.
    """
    current_block: Block = root_block
    child_index: int
    for child_index in child_path:
        if child_index >= 0 and child_index < len(current_block.children):
            current_block = current_block.children[child_index]
        else:
            return None
    return current_block


def translate_slot_blocks_to_runtime(
        template_root: Block,
        runtime_root: Block,
        template_block_by_slot_id: Dict[str, Block],
) -> Dict[str, Block]:
    """Translate exact template-slot ownership into one runtime block tree.

    :param template_root: Registered final template block.
    :param runtime_root: Activated device model or the same logical root.
    :param template_block_by_slot_id: Exact FID lookup into ``template_root``.
    :return: Exact FID lookup into ``runtime_root``.
    """
    runtime_block_by_slot_id: Dict[str, Block] = dict()
    slot_id: str
    template_block: Block
    for slot_id, template_block in template_block_by_slot_id.items():
        child_path: Tuple[int, ...] | None = _find_block_child_path(
            root_block=template_root,
            target_block=template_block,
        )
        if child_path is None:
            pass
        else:
            runtime_block: Block | None = _resolve_block_child_path(
                root_block=runtime_root,
                child_path=child_path,
            )
            if runtime_block is None:
                pass
            else:
                runtime_block_by_slot_id[slot_id] = runtime_block
    return runtime_block_by_slot_id
