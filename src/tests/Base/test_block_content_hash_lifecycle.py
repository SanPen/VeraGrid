# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Lifecycle tests for cached symbolic block content hashes."""

import pickle

from VeraGridEngine.Utils.Symbolic.block import Block
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def test_content_hash_is_deterministic_and_restores_after_reverting_an_edit() -> None:
    """Verify structurally equal blocks share an ID and a reverted edit restores it.

    :return: Nothing.
    """
    first_input: sym.Var = sym.Var("input")
    first_output: sym.Var = sym.Var("output")
    second_input: sym.Var = sym.Var("input")
    second_output: sym.Var = sym.Var("output")
    first_block: Block = Block(
        algebraic_vars=list((first_output,)),
        algebraic_eqs=list((first_output - first_input,)),
    )
    second_block: Block = Block(
        algebraic_vars=list((second_output,)),
        algebraic_eqs=list((second_output - second_input,)),
    )
    original_hash: str = first_block.content_hash

    # Fresh runtime UIDs must not prevent equivalent symbolic blocks sharing a hash.
    assert second_block.content_hash == original_hash

    first_block.algebraic_eqs[0] = first_output - sym.Const(2.0) * first_input
    assert first_block.content_hash != original_hash

    # Reverting every compiler-relevant input restores the original deterministic digest.
    first_block.algebraic_eqs[0] = first_output - first_input
    assert first_block.content_hash == original_hash


def test_content_hash_lifecycle_survives_pickle_roundtrip() -> None:
    """Verify multiprocessing-style block restoration defers incomplete hash state.

    :return: None.
    """
    output: sym.Var = sym.Var("output")
    input_signal: sym.Var = sym.Var("input_signal")
    original_block: Block = Block(
        algebraic_vars=list((output,)),
        algebraic_eqs=list((output - input_signal,)),
    )
    original_hash: str = original_block.content_hash

    # Process pools restore slot fields one by one, including wrapped collections.
    restored_block: Block = pickle.loads(pickle.dumps(original_block))
    assert restored_block.content_hash == original_hash

    restored_output: sym.Var = restored_block.algebraic_vars[0]
    restored_input: sym.Var = sym.Var("input_signal")
    restored_block.algebraic_eqs[0] = restored_output - sym.Const(2.0) * restored_input
    assert restored_block.content_hash != original_hash


def test_content_edit_batches_nested_dynamic_model_changes() -> None:
    """Verify nested dynamic-model changes defer parent hashing to outer scope exit.

    :return: Nothing.
    """
    output: sym.Var = sym.Var("output")
    input_signal: sym.Var = sym.Var("input")
    controller: Block = Block(
        algebraic_vars=list((output,)),
        algebraic_eqs=list((output - input_signal,)),
    )
    dynamic_model: Block = Block(children=list((controller,)))
    initial_model_hash: str = dynamic_model.content_hash

    # A parent scope absorbs repeated child edits, avoiding intermediate parent hashes.
    with dynamic_model.content_edit():
        with controller.content_edit():
            multiplier: int
            for multiplier in range(1, 50):
                controller.algebraic_eqs[0] = (
                    output - sym.Const(float(multiplier)) * input_signal
                )
            assert controller._content_hash is None
        assert dynamic_model._content_hash is None

    assert controller._content_hash is not None
    assert dynamic_model._content_hash is not None
    assert dynamic_model.content_hash != initial_model_hash


def test_content_hash_tracks_child_create_replace_and_delete_lifecycle() -> None:
    """Verify parent hashes follow child CRUD and ignore removed child mutations.

    :return: Nothing.
    """
    first_output: sym.Var = sym.Var("first_output")
    first_input: sym.Var = sym.Var("first_input")
    second_output: sym.Var = sym.Var("second_output")
    second_input: sym.Var = sym.Var("second_input")
    first_child: Block = Block(algebraic_eqs=list((first_output - first_input,)))
    second_child: Block = Block(algebraic_eqs=list((second_output - second_input,)))
    dynamic_model: Block = Block(children=list((first_child,)))
    initial_hash: str = dynamic_model.content_hash

    # Creating a child changes the recursive parent fingerprint.
    dynamic_model.children.append(second_child)
    after_create_hash: str = dynamic_model.content_hash
    assert after_create_hash != initial_hash

    # Replacing a child detaches its old parent link and adds the replacement link.
    dynamic_model.children[0] = second_child
    after_replace_hash: str = dynamic_model.content_hash
    assert after_replace_hash != after_create_hash

    # Deleting all children produces a stable empty-model fingerprint.
    dynamic_model.children.clear()
    after_delete_hash: str = dynamic_model.content_hash

    # A removed child must no longer invalidate or change the parent content.
    first_child.algebraic_eqs[0] = first_output - sym.Const(3.0) * first_input
    assert dynamic_model.content_hash == after_delete_hash


def test_content_hash_tracks_equation_and_mapping_crud() -> None:
    """Verify source-relevant list and dictionary CRUD always invalidates a block.

    :return: Nothing.
    """
    output: sym.Var = sym.Var("output")
    input_signal: sym.Var = sym.Var("input")
    gain: sym.Var = sym.Var("gain")
    block: Block = Block(algebraic_eqs=list((output - input_signal,)))
    initial_hash: str = block.content_hash

    block.algebraic_eqs.append(output - gain)
    after_create_hash: str = block.content_hash
    assert after_create_hash != initial_hash

    block.algebraic_eqs[1] = output - sym.Const(2.0) * gain
    after_replace_hash: str = block.content_hash
    assert after_replace_hash != after_create_hash

    block.parameters[gain] = sym.Const(1.0)
    after_mapping_create_hash: str = block.content_hash
    assert after_mapping_create_hash != after_replace_hash

    del block.parameters[gain]
    after_mapping_delete_hash: str = block.content_hash
    assert after_mapping_delete_hash != after_mapping_create_hash

    block.algebraic_eqs.pop()
    assert block.content_hash == initial_hash
