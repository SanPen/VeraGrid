# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""State limit declarations survive the model construction pipeline."""

import copy

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block, flatten_block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_block
from tests.symbolic_block_roundtrip import roundtrip_block


def test_state_limit_metadata_survives_copy_flatten_and_roundtrip() -> None:
    """Preserve the limited state and its unconstrained equation across model transport.

    :return: None.
    """
    factory: VarFactory = VarFactory()
    realization: ControlRealization = ControlRealization(factory, 'limit')
    state: Var = factory.add_var('limited')
    realization.differential(state, Const(-1.), Const(.5), Const(0.), Const(1.))
    root: Block = Block(children=[realization.block])
    variants: list[Block] = [copy.deepcopy(root), flatten_block(root),
                             duplicate_block(root, VarFactory()), roundtrip_block(root)]
    variant: Block
    for variant in variants:
        flat: Block = flatten_block(variant)
        assert len(flat.state_limits) == 1
        limited_state: Var = next(iter(flat.state_limits))
        assert limited_state is flat.state_vars[0]
        derivative, lower, upper = flat.state_limits[limited_state]
        assert derivative.value == -1.
        assert lower.value == 0.
        assert upper.value == 1.


def test_state_limit_metadata_follows_variable_replacement_and_hash() -> None:
    """Rewiring a model preserves its limits and invalidates cached structure.

    :return: None.
    """
    factory: VarFactory = VarFactory()
    realization: ControlRealization = ControlRealization(factory, 'rewire')
    old: Var = factory.add_var('old')
    replacement: Var = factory.add_var('replacement')
    realization.differential(old, -old, Const(.5), Const(0.), Const(1.))
    block: Block = realization.block
    previous_hash: str = block.content_hash
    block.update_model_bulk({old: replacement})
    assert replacement in block.state_limits
    assert old not in block.state_limits
    assert block.state_vars[0] is replacement
    assert block.content_hash != previous_hash
    duplicated: Block = duplicate_block(block, VarFactory())
    restored: Block = roundtrip_block(duplicated)
    assert next(iter(restored.state_limits)) is restored.state_vars[0]


def test_state_limit_metadata_affects_content_hash() -> None:
    """Metadata changes invalidate compilation fingerprints even when equations match.

    :return: None.
    """
    block: Block = Block()
    factory: VarFactory = VarFactory()
    state: Var = factory.add_var('limited')
    original: str = block.content_hash
    block.state_limits[state] = (Const(-1.), Const(0.), Const(1.))
    assert block.content_hash != original


def test_numeric_state_limits_survive_rewiring_and_roundtrip() -> None:
    """Numeric bounds remain symbolic through both rewiring paths and transport.

    :return: None.
    """
    factory: VarFactory = VarFactory()
    realization: ControlRealization = ControlRealization(factory, 'numeric_limits')
    state: Var = factory.add_var('state')
    replacement: Var = factory.add_var('replacement')
    final: Var = factory.add_var('final')
    realization.differential(state, -state, Const(.5), 0., 1.)
    block: Block = realization.block
    block.update_model(state, replacement)
    block.update_model_bulk({replacement: final})
    assert block.content_hash
    restored: Block = roundtrip_block(duplicate_block(block, VarFactory()))
    parts: tuple[Expr, Expr, Expr] = next(iter(restored.state_limits.values()))
    assert parts[1].value == 0.
    assert parts[2].value == 1.
