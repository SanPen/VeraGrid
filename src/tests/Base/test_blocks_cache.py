# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Tests for the persistent two-level symbolic block cache."""

from pathlib import Path
import sqlite3
from concurrent.futures import Future, ThreadPoolExecutor

import pytest

from VeraGridEngine.Utils.Symbolic.blocks_cache import BlockStringCache
from VeraGridEngine.Utils.Symbolic.block import Block
import VeraGridEngine.Utils.Symbolic.symbolic as sym


@pytest.mark.filterwarnings("error::pytest.PytestUnraisableExceptionWarning")
def test_failed_database_open_preserves_original_error(tmp_path: Path) -> None:
    """Keep a failed cache construction free of secondary cleanup errors.

    :param tmp_path: Isolated directory containing no database parent folder.
    :return: None.
    """
    # SQLite cannot create missing parent directories; cleanup must remain safe.
    database_path: Path = tmp_path / "missing" / "blocks.sqlite"
    with pytest.raises(sqlite3.OperationalError, match="unable to open database file"):
        BlockStringCache(database_path)


def test_memory_lookup_and_missing_key_behavior(tmp_path: Path) -> None:
    """Verify in-memory values, defaults, membership, and missing-item errors.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    cache: BlockStringCache = BlockStringCache(str(database_path))

    # Empty strings are valid cached code, so lookups must distinguish them from misses.
    cache["empty"] = ""
    cache["equation"] = "x = y"

    assert cache["empty"] == ""
    assert cache.get("equation", None) == "x = y"
    assert "equation" in cache
    assert cache.get("unknown", "default") == "default"
    assert "unknown" not in cache

    # The mapping interface must retain the standard missing-key contract.
    with pytest.raises(KeyError):
        cache["unknown"]

    cache.close()


def test_block_content_hash_updates_after_structural_mutations() -> None:
    """Verify block source identity is recomputed after every local structural edit.

    :return: Nothing.
    """
    output: sym.Var = sym.Var("output")
    input_signal: sym.Var = sym.Var("input_signal")
    gain: sym.Var = sym.Var("gain")
    block: Block = Block(
        name="content-hash",
        algebraic_vars=list((output,)),
        algebraic_eqs=list((output - input_signal,)),
    )

    # A read computes once and returns the same stable fingerprint while unchanged.
    initial_hash: str = block.content_hash
    assert block.content_hash == initial_hash

    # Replacing an equation through the public list invalidates the cached digest.
    block.algebraic_eqs[0] = output - gain * input_signal
    equation_hash: str = block.content_hash
    assert equation_hash != initial_hash

    # Appending an equation through the same list wrapper also invalidates the digest.
    block.algebraic_eqs.append(output - gain)
    appended_equation_hash: str = block.content_hash
    assert appended_equation_hash != equation_hash

    # Parameter dictionary writes and complete list replacement are structural edits too.
    block.parameters[gain] = sym.Const(2.0)
    parameter_hash: str = block.content_hash
    assert parameter_hash != appended_equation_hash
    block.algebraic_eqs = list((output - input_signal,))
    assert block.content_hash != parameter_hash


def test_block_content_hash_is_the_persistent_cache_identity(tmp_path: Path) -> None:
    """Verify equivalent blocks share a cache entry and edits force a cache miss.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    first_input: sym.Var = sym.Var("input")
    first_output: sym.Var = sym.Var("output")
    second_input: sym.Var = sym.Var("input")
    second_output: sym.Var = sym.Var("output")
    original_block: Block = Block(
        algebraic_eqs=list((first_output - first_input,)),
    )
    equivalent_block: Block = Block(
        algebraic_eqs=list((second_output - second_input,)),
    )
    original_hash: str = original_block.content_hash
    database_path: Path = tmp_path / "blocks.sqlite"
    writer: BlockStringCache = BlockStringCache(str(database_path))

    # Content, not object identity or runtime variable IDs, owns the cache entry.
    writer[original_hash] = "    out[0] = vars[0] - vars[1]"
    writer.close()

    reader: BlockStringCache = BlockStringCache(str(database_path))
    assert equivalent_block.content_hash == original_hash
    assert reader[equivalent_block.content_hash] == "    out[0] = vars[0] - vars[1]"

    # A structural edit changes the ID, so stale generated source cannot be reused.
    equivalent_block.algebraic_eqs[0] = second_output - sym.Const(2.0) * second_input
    assert equivalent_block.content_hash != original_hash
    assert reader.get(equivalent_block.content_hash, None) is None
    assert reader[original_hash] == "    out[0] = vars[0] - vars[1]"
    reader.close()


def test_equal_parameterized_blocks_share_source_hash_but_evaluate_differently(
        tmp_path: Path,
) -> None:
    """Verify parameter values remain runtime data outside the source-cache identity.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    first_output: sym.Var = sym.Var("output")
    first_input: sym.Var = sym.Var("input")
    first_gain: sym.Var = sym.Var("gain")
    second_output: sym.Var = sym.Var("output")
    second_input: sym.Var = sym.Var("input")
    second_gain: sym.Var = sym.Var("gain")
    low_gain_block: Block = Block(
        algebraic_eqs=list((first_output - first_gain * first_input,)),
        parameters=dict(((first_gain, sym.Const(1.0)),)),
    )
    high_gain_block: Block = Block(
        algebraic_eqs=list((second_output - second_gain * second_input,)),
        parameters=dict(((second_gain, sym.Const(3.0)),)),
    )
    shared_hash: str = low_gain_block.content_hash
    database_path: Path = tmp_path / "blocks.sqlite"
    cache: BlockStringCache = BlockStringCache(str(database_path))

    # Identical source structure shares one cache entry despite distinct runtime values.
    assert high_gain_block.content_hash == shared_hash
    cache[shared_hash] = "    out[0] = vars[0] - params[0] * vars[1]"
    assert cache[high_gain_block.content_hash] == "    out[0] = vars[0] - params[0] * vars[1]"

    # The shared source still receives each model's independent parameter value at runtime.
    low_gain_value: float = low_gain_block.parameters[first_gain].value
    high_gain_value: float = high_gain_block.parameters[second_gain].value
    assert low_gain_block.algebraic_eqs[0].eval(output=10.0, input=2.0, gain=low_gain_value) == 8.0
    assert high_gain_block.algebraic_eqs[0].eval(output=10.0, input=2.0, gain=high_gain_value) == 4.0
    cache.close()


def test_dynamic_model_parent_hash_updates_after_child_edit() -> None:
    """Verify a dynamic-model root is invalidated when a nested block changes.

    :return: Nothing.
    """
    output: sym.Var = sym.Var("output")
    input_signal: sym.Var = sym.Var("input_signal")
    child: Block = Block(
        name="controller",
        algebraic_vars=list((output,)),
        algebraic_eqs=list((output - input_signal,)),
    )
    dynamic_model: Block = Block(name="rms-model", children=list((child,)))

    # Computing both hashes establishes the parent link used by model editing.
    original_child_hash: str = child.content_hash
    original_model_hash: str = dynamic_model.content_hash

    # Dynamic editor-style child equation replacement must invalidate both levels.
    child.algebraic_eqs[0] = output - sym.Const(2.0) * input_signal

    assert child.content_hash != original_child_hash
    assert dynamic_model.content_hash != original_model_hash


def test_block_content_edit_batches_rehashing_until_the_final_state() -> None:
    """Verify a loop of dynamic-model edits computes one final block hash.

    :return: Nothing.
    """
    output: sym.Var = sym.Var("output")
    input_signal: sym.Var = sym.Var("input_signal")
    block: Block = Block(
        algebraic_vars=list((output,)),
        algebraic_eqs=list((output - input_signal,)),
    )
    initial_hash: str = block.content_hash

    # Repeated editor updates mark the block dirty without hashing intermediate equations.
    with block.content_edit():
        multiplier: int
        for multiplier in range(1, 20):
            block.algebraic_eqs[0] = output - sym.Const(float(multiplier)) * input_signal
        assert block._content_hash is None

    # Leaving the outermost scope computes and retains exactly the final state hash.
    assert block.content_hash != initial_hash
    assert block._content_hash is not None


def test_flush_persists_entries_for_a_new_cache_instance(tmp_path: Path) -> None:
    """Verify that buffered writes survive cache recreation.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    writer: BlockStringCache = BlockStringCache(str(database_path))

    # Stage multiple values before one transaction writes the persistent cache.
    writer["first"] = "a = b"
    writer["second"] = "c = d"
    writer.flush()
    writer.close()

    reader: BlockStringCache = BlockStringCache(str(database_path))
    assert reader["first"] == "a = b"
    assert reader.get("second", None) == "c = d"
    reader.close()


def test_write_replaces_a_negative_cache_entry(tmp_path: Path) -> None:
    """Verify that assigning an absent identifier makes it immediately readable.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    cache: BlockStringCache = BlockStringCache(str(database_path))

    # First record the miss, then ensure a later write invalidates that negative cache.
    assert cache.get("new-entry", None) is None
    cache["new-entry"] = "stored after miss"

    assert cache["new-entry"] == "stored after miss"
    assert "new-entry" in cache
    cache.close()


def test_prefetch_loads_persisted_entries_and_remembers_absent_ones(tmp_path: Path) -> None:
    """Verify batched loading handles duplicates, hits, and misses together.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    writer: BlockStringCache = BlockStringCache(str(database_path))

    # Populate persistent data so prefetch exercises SQLite rather than local writes.
    writer["one"] = "1"
    writer["two"] = "2"
    writer["three"] = "3"
    writer.flush()
    writer.close()

    reader: BlockStringCache = BlockStringCache(str(database_path))
    block_ids: list[str] = list(("one", "two", "two", "missing", "three"))
    reader.prefetch(block_ids, chunk_size=2)

    expected_entries: dict[str, str] = dict(one="1", two="2", three="3")
    assert reader.cache == expected_entries
    assert reader.get("missing", None) is None
    assert "missing" in reader._missing
    reader.close()


def test_block_source_compilation_reuses_prefetched_equations(tmp_path: Path) -> None:
    """Model the two-pass cache contract for symbolic block source compilation.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    current: sym.Var = sym.Var("current")
    voltage: sym.Var = sym.Var("voltage")
    current_reference: sym.Var = sym.Var("current_reference")
    voltage_reference: sym.Var = sym.Var("voltage_reference")
    current_controller: Block = Block(
        name="rms.current_controller",
        algebraic_vars=list((current,)),
        algebraic_eqs=list((current - current_reference,)),
    )
    voltage_controller: Block = Block(
        name="rms.voltage_controller",
        algebraic_vars=list((voltage,)),
        algebraic_eqs=list((voltage - voltage_reference,)),
    )
    compiler_names: dict[int, str] = dict(
        ((current.uid, "x[0]"), (voltage.uid, "x[1]"),
         (current_reference.uid, "p[0]"), (voltage_reference.uid, "p[1]")),
    )
    current_controller_code: str = sym.expression2numba(
        expr=current_controller.algebraic_eqs[0],
        compiler_names_dict=compiler_names,
    )
    voltage_controller_code: str = sym.expression2numba(
        expr=voltage_controller.algebraic_eqs[0],
        compiler_names_dict=compiler_names,
    )

    # The first compiler pass renders the equations and persists them by block ID.
    writer: BlockStringCache = BlockStringCache(str(database_path))
    writer[current_controller.name] = current_controller_code
    writer[voltage_controller.name] = voltage_controller_code
    writer.close()

    # A later compiler pass must batch the block IDs and reuse the exact source.
    reader: BlockStringCache = BlockStringCache(str(database_path))
    assembly_order: list[str] = list((
        voltage_controller.name,
        current_controller.name,
        voltage_controller.name,
    ))
    reader.prefetch(assembly_order)
    assembled_code: list[str] = list()
    block_name: str
    for block_name in assembly_order:
        assembled_code.append(reader[block_name])

    assert assembled_code == list((
        voltage_controller_code,
        current_controller_code,
        voltage_controller_code,
    ))
    reader.close()


def test_context_manager_flushes_pending_entries(tmp_path: Path) -> None:
    """Verify context exit flushes pending writes before closing the connection.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"

    # Exercise the public context-manager lifecycle without calling flush explicitly.
    with BlockStringCache(str(database_path)) as writer:
        writer["managed"] = "context value"

    reader: BlockStringCache = BlockStringCache(str(database_path))
    assert reader["managed"] == "context value"
    reader.close()


def test_close_is_idempotent_for_short_lived_problem_caches(tmp_path: Path) -> None:
    """Verify explicit and finalizer-driven cache closure can safely overlap.

    :param tmp_path: Temporary directory provided by pytest.
    :return: Nothing.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    cache: BlockStringCache = BlockStringCache(str(database_path))
    cache["entry"] = "source"

    # A problem may close its cache explicitly before its short-lived editor
    # releases the final reference and invokes the defensive finalizer.
    cache.close()
    cache.close()


@pytest.mark.filterwarnings("error::pytest.PytestUnraisableExceptionWarning")
def test_cache_finalized_after_worker_thread_exits(tmp_path: Path) -> None:
    """Persist pending entries when the GUI releases a worker's cache.

    :param tmp_path: Temporary directory provided by pytest.
    :return: None.
    """
    database_path: Path = tmp_path / "blocks.sqlite"
    with ThreadPoolExecutor(max_workers=1) as executor:
        future: Future[BlockStringCache] = executor.submit(BlockStringCache, database_path)
        cache: BlockStringCache = future.result()
    del future
    cache["entry"] = "source"
    del cache

    with BlockStringCache(database_path) as reader:
        assert reader["entry"] == "source"
