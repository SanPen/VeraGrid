"""Exercise streamed archive reads and eager symbolic loading."""

import json
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile, ZIP_DEFLATED

import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.IO.veragrid.symbolic_block_store import read_symbolic_block_store, write_symbolic_block_table
from VeraGridEngine.Utils.Symbolic.block_record_store import SymbolicBlockStore, StoredBlockInfo
from VeraGridEngine.IO.veragrid.pack_unpack import normalize_dynamic_legacy
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType, DynamicSimulationMode, VarPowerFlowReferenceType


@pytest.mark.parametrize("domain", (DynamicSimulationMode.RMS, DynamicSimulationMode.EMT))
@pytest.mark.parametrize("multiverse", (False, True))
def test_catalog_load_edit_assign_and_resave(tmp_path: Path, domain: DynamicSimulationMode,
                                           multiverse: bool) -> None:
    """Load templates and preserve independent device edits through a streamed round trip.

    :param tmp_path: Isolated project files.
    :param domain: Dynamic model domain.
    :param multiverse: Whether to use the scenario archive layout.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = grid.add_bus(gce.Bus(name="Bus", is_slack=True))
    generator: gce.Generator = grid.add_generator(bus, gce.Generator(name="Generator"))
    state: Var = grid.var_factory.add_var("state")
    gain: Var = grid.var_factory.add_var("gain")
    voltage: Var = grid.var_factory.add_var("voltage", reference=VarPowerFlowReferenceType.Vm)
    block: Block = Block(name='model with "braces {}" and \\ escapes',
                         state_vars=list((state,)), state_eqs=list((-gain * state,)),
                         in_vars=list((voltage,)), parameters=dict(((gain, Const(2.0)),)),
                         init_eqs=dict(((state, Const(0.0)),)),
                         external_mapping=dict(((VarPowerFlowReferenceType.Vm, voltage),)))
    template: RmsModelTemplate | EmtModelTemplate
    if domain == DynamicSimulationMode.RMS:
        template = RmsModelTemplate(name="Catalog model")
        template.tpe = DeviceType.GeneratorDevice
        template.block = block
        grid.add_rms_model(template)
        generator.rms_template = template
    else:
        template = EmtModelTemplate(name="Catalog model")
        template.tpe = DeviceType.GeneratorDevice
        template.block = block
        grid.add_emt_model(template)
        generator.emt_template = template
    filename: Path = tmp_path / "catalog.veragrid"
    if multiverse:
        gce.save_multiverse(gce.MultiVerse(grid), str(filename))
    else:
        gce.save_file(grid, str(filename))

    restored: gce.MultiCircuit = gce.open_file(str(filename))
    loaded: RmsModelTemplate | EmtModelTemplate
    runtime: Block
    if domain == DynamicSimulationMode.RMS:
        loaded = restored.rms_models[0]
        runtime = restored.generators[0].rms_model
        assert restored.get_rms_models_by_device_type(DeviceType.GeneratorDevice) == list((loaded,))
    else:
        loaded = restored.emt_models[0]
        runtime = restored.generators[0].emt_model
        assert restored.get_emt_models_by_device_type(DeviceType.GeneratorDevice) == list((loaded,))
    # Both blocks are available and keep separate parameter storage.
    assert len(loaded.block.state_eqs) == 1
    assert len(runtime.state_eqs) == 1
    assert loaded.block.uid != runtime.uid
    loaded.block.set_parameter_in_model("gain", 3.0)
    assert next(value.value for variable, value in runtime.parameters.items() if variable.name == "gain") == 2.0
    if domain == DynamicSimulationMode.RMS:
        restored.generators[0].rms_template = loaded
        runtime = restored.generators[0].rms_model
    else:
        restored.generators[0].emt_template = loaded
        runtime = restored.generators[0].emt_model
    runtime.set_parameter_in_model("gain", 4.0)
    target: Path = tmp_path / "edited.veragrid"
    gce.save_file(restored, str(target))
    reopened: gce.MultiCircuit = gce.open_file(str(target))
    if domain == DynamicSimulationMode.RMS:
        loaded = reopened.rms_models[0]
        runtime = reopened.generators[0].rms_model
    else:
        loaded = reopened.emt_models[0]
        runtime = reopened.generators[0].emt_model
    assert next(value.value for variable, value in runtime.parameters.items() if variable.name == "gain") == 4.0
    assert next(value.value for variable, value in loaded.block.parameters.items() if variable.name == "gain") == 3.0


@pytest.mark.parametrize("indent", (None, 4))
def test_symbolic_records_preserve_chunk_boundaries_and_strings(indent: int | None) -> None:
    """Read compact and indented records whose escaped strings cross chunks.

    :param indent: Standard JSON whitespace layout.
    :return: None.
    """
    # Repeated escaped delimiters exercise record framing rather than line layout.
    name: str = '  unicode \u2028  stays spaced \\" { } ' * 5000
    records: dict[str, Any] = dict()
    records["different outer key"] = dict(uid=1, name=name, children=list((2,)))
    records["second"] = dict(uid=2, name="second", children=list())
    encoded: bytes = json.dumps(records, indent=indent, ensure_ascii=False).encode("utf-8")
    # Small reads force records, escapes and multi-byte characters across chunk ends.
    store: SymbolicBlockStore = read_symbolic_block_store(BytesIO(encoded), chunk_size=1000)
    try:
        assert store.get_record(1) == records["different outer key"]
        assert store.get_record(2) == records["second"]
        info: StoredBlockInfo | None = store.get_info(1)
        assert info is not None
        assert info.children == (2,)
    finally:
        store.close()


@pytest.mark.parametrize("encoded", (b'{"a":{"uid":1},}', b'{"a":{"uid":1}',
                                      b'{"a":{"uid":1}} trailing', b'{"a":null}',
                                      b'{\n"a":{"uid":1},\n}', b'{\n"a":{"uid":1}',
                                      b'{\n"a":{"uid":1}\n"b":{"uid":2}\n}',
                                      b'{\n"a":{"uid":1}\n} trailing', b'{\n"a":null\n}',
                                      b'{"a":{"uid":1,]},"b":{"uid":2}}', b'[{"uid":1}]', b'{1:{"uid":1}}'))
def test_invalid_symbolic_tables_are_rejected(encoded: bytes) -> None:
    """Reject truncated or malformed input instead of publishing a partial table.

    :param encoded: Invalid archive member contents.
    :return: None.
    """
    with pytest.raises(ValueError):
        read_symbolic_block_store(BytesIO(encoded))


def test_indexed_legacy_mapping_migrations_are_persisted() -> None:
    """Keep compatibility edits when indexed records are decoded again later.

    :return: None.
    """
    records: dict[str, Any] = dict()
    records["parent"] = dict(uid=1, children=list((2,)), parameters=list((dict(var=7),)),
                            api_obj_mapping=dict(g=7, transformer_tap_module=8))
    records["child"] = dict(uid=2, parameters=list((dict(var=7),)))
    store: SymbolicBlockStore = read_symbolic_block_store(BytesIO(json.dumps(records).encode("utf-8")))
    try:
        normalize_dynamic_legacy(blocks=store, logger=Logger())
        assert store.get_record(1)["api_obj_mapping"] == dict(g=7, tap_module=8)
        assert store.get_record(1)["parameters"] == list()
        assert store.get_record(2)["parameters"] == list((dict(var=7),))
    finally:
        store.close()


def test_streamed_open_validates_unused_template(tmp_path: Path) -> None:
    """Reject invalid catalog blocks during open, before a later save accesses them.

    :param tmp_path: Isolated project archive directory.
    :return: None.
    """
    template: RmsModelTemplate = RmsModelTemplate(name="Unused template")
    grid: gce.MultiCircuit = gce.MultiCircuit()
    grid.add_rms_model(template)
    original: Path = tmp_path / "valid.veragrid"
    modified: Path = tmp_path / "invalid.veragrid"
    gce.save_file(grid, str(original))

    # Change a semantic field while keeping the archive and JSON syntax valid.
    with ZipFile(original) as source, ZipFile(modified, "w") as target:
        member: str
        for member in source.namelist():
            content: bytes = source.read(member)
            if member == "symbolic_data/blocks.symbolic":
                records: dict[str, Any] = json.loads(content)
                records[str(template.block.uid)]["is_decomposable"] = "invalid"
                content = json.dumps(records).encode("utf-8")
            else:
                pass
            target.writestr(member, content)

    with pytest.raises(TypeError, match="Block is_decomposable must be a boolean"):
        FileOpen(str(modified)).open()


@pytest.mark.parametrize("record_count", (0, 1, 3))
def test_record_per_line_table_round_trip(tmp_path: Path, record_count: int) -> None:
    """Write the line layout, read it back as a stream and as ordinary JSON.

    :param tmp_path: Isolated archive directory.
    :param record_count: Number of block records in the table.
    :return: None.
    """
    # Escaped newlines, braces and non-ASCII text must stay inside one line.
    blocks: dict[int, dict[str, Any]] = dict()
    uid: int
    for uid in range(1, record_count + 1):
        blocks[uid] = dict(uid=uid, name='line\nbreak {"quoted"} \u2028 \\', children=list(range(uid + 1, record_count + 1)))
    archive_path: Path = tmp_path / "table.zip"
    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
        write_symbolic_block_table(f_zip_ptr=archive, filename="symbolic_data/blocks.symbolic", blocks=blocks)
    with ZipFile(archive_path) as archive:
        content: bytes = archive.read("symbolic_data/blocks.symbolic")
        # Every record occupies exactly one line between the braces.
        assert len(content.splitlines()) == (record_count + 2 if record_count > 0 else 1)
        # Older readers decode the whole member with an ordinary JSON parser.
        assert json.loads(content) == dict((str(uid), record) for uid, record in blocks.items())
        store: SymbolicBlockStore = read_symbolic_block_store(archive.open("symbolic_data/blocks.symbolic"))
    try:
        assert set(store.get_uids()) == set(blocks)
        for uid in blocks:
            assert store.get_record(uid) == blocks[uid]
        # Framed records index their links only when a migration asks for them.
        child_uids: set[int] = set()
        for uid in blocks:
            info: StoredBlockInfo | None = store.get_info(uid)
            assert info is not None
            child_uids.update(info.children)
        assert child_uids == set(range(2, record_count + 1))
    finally:
        store.close()


def test_saved_archive_uses_record_per_line_blocks(tmp_path: Path) -> None:
    """Save writes the block table one record per line and still opens.

    :param tmp_path: Isolated project files.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    template: RmsModelTemplate = RmsModelTemplate(name="Catalog model")
    grid.add_rms_model(template)
    filename: Path = tmp_path / "lines.veragrid"
    gce.save_file(grid, str(filename))
    with ZipFile(filename) as archive:
        lines: list[bytes] = archive.read("symbolic_data/blocks.symbolic").splitlines()
    assert len(lines) >= 3
    assert lines[0] == b"{"
    assert lines[-1] == b"}"
    assert all(line.startswith(b'"') for line in lines[1:-1])
    restored: gce.MultiCircuit = gce.open_file(str(filename))
    assert len(restored.rms_models) == 1
