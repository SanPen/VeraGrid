# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistence and archive-contract tests for user symbolic templates."""

from pathlib import Path

import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import BlockType, DeviceType, DynamicSimulationMode, FileType
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.IO.veragrid.user_symbolic_block_io import (
    export_user_symbolic_template,
    import_symbolic_templates_from_circuit,
    open_user_symbolic_template_archive,
)
from VeraGridEngine.IO.veragrid.zip_interface import save_veragrid_data_to_zip
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var


@pytest.mark.parametrize(
    "mode",
    (DynamicSimulationMode.RMS, DynamicSimulationMode.EMT),
)
def test_imported_symbolic_template_survives_project_roundtrip(
        tmp_path: Path,
        mode: DynamicSimulationMode,
) -> None:
    """Keep an imported user template after saving and reopening its project.

    :param tmp_path: Pytest-owned directory for both persistence archives.
    :param mode: Dynamic domain of the portable symbolic template.
    :return: None.
    """
    source_circuit: MultiCircuit = MultiCircuit(name="Symbolic source")
    input_variable: Var = source_circuit.var_factory.add_var("input_signal")
    output_variable: Var = source_circuit.var_factory.add_var("output_signal")
    source_block: Block = Block(
        name="Portable symbolic model",
        in_vars=list((input_variable,)),
        out_vars=list((output_variable,)),
        algebraic_vars=list((output_variable,)),
        algebraic_eqs=list((output_variable - input_variable,)),
    )
    source_block.diagram.add_node(
        name=source_block.name,
        x=25.0,
        y=50.0,
        tpe=BlockType.GENERIC.name,
        device_uid=source_block.uid,
    )

    source_template: RmsModelTemplate | EmtModelTemplate
    if mode is DynamicSimulationMode.RMS:
        source_template = RmsModelTemplate(name="Portable RMS model")
    elif mode is DynamicSimulationMode.EMT:
        source_template = EmtModelTemplate(name="Portable EMT model")
    else:
        raise AssertionError("The test requires an RMS or EMT domain")
    source_template.block = source_block
    source_template.code = "PORTABLE_SYMBOLIC_MODEL"
    source_template.comment = "User-authored symbolic template"
    source_template.tpe = DeviceType.LoadDevice

    block_archive_path: Path = tmp_path / (source_template.name + ".vgblock")
    export_user_symbolic_template(
        file_name=str(block_archive_path),
        template=source_template,
        source_var_factory=source_circuit.var_factory,
    )

    # Open the archive and import it through the public scripting functions
    # into an independent project.
    archive_circuit: MultiCircuit | None
    archive_logger: Logger
    archive_circuit, archive_logger = open_user_symbolic_template_archive(
        file_name=str(block_archive_path),
    )
    assert archive_logger.error_count() == 0
    assert archive_circuit is not None
    target_circuit: MultiCircuit = MultiCircuit(name="Import target")
    imported_templates: list[RmsModelTemplate | EmtModelTemplate] = import_symbolic_templates_from_circuit(
        source_circuit=archive_circuit,
        target_circuit=target_circuit,
    )
    assert len(imported_templates) == 1
    imported_template: RmsModelTemplate | EmtModelTemplate = imported_templates[0]
    assert imported_template.block is not source_template.block

    # Saving the owning project must persist the user provenance and the full
    # symbolic graph exactly like every catalogue template stored by VeraGrid.
    project_path: Path = tmp_path / "import_target.veragrid"
    save_logger: Logger = FileSave(
        circuit=target_circuit,
        file_name=str(project_path),
    ).save()
    assert save_logger.error_count() == 0
    file_open: FileOpen = FileOpen(
        file_name=str(project_path),
        options=FileOpenOptions(file_type=FileType.VeraGrid),
    )
    reopened_circuit: MultiCircuit | None = file_open.open()
    assert file_open.logger.error_count() == 0
    assert reopened_circuit is not None

    reopened_template: RmsModelTemplate | EmtModelTemplate
    if mode is DynamicSimulationMode.RMS:
        assert len(reopened_circuit.rms_models) == 1
        assert len(reopened_circuit.emt_models) == 0
        reopened_template = reopened_circuit.rms_models[0]
    elif mode is DynamicSimulationMode.EMT:
        assert len(reopened_circuit.rms_models) == 0
        assert len(reopened_circuit.emt_models) == 1
        reopened_template = reopened_circuit.emt_models[0]
    else:
        raise AssertionError("The test requires an RMS or EMT domain")

    assert reopened_template.is_user_defined
    assert reopened_template.name == source_template.name
    assert reopened_template.code == source_template.code
    assert reopened_template.comment == source_template.comment
    assert reopened_template.tpe is source_template.tpe
    assert reopened_template.block is not imported_template.block
    assert imported_template.block.compare(reopened_template.block)
    assert len(reopened_template.block.diagram.node_data) == 1


def _assert_invalid_vgblock_rejected(
        tmp_path: Path,
        source_circuit: MultiCircuit,
        archive_name: str,
        expected_message: str,
) -> None:
    """Persist and reject one structurally invalid symbolic archive.

    :param tmp_path: Pytest-owned directory for the invalid archive.
    :param source_circuit: Invalid archive contents to persist.
    :param archive_name: Unique archive base name for the test case.
    :param expected_message: Diagnostic fragment required from the importer.
    :return: None.
    """
    # Every case is persisted through the normal VeraGrid ZIP contract so the
    # archive opener validates real archive data rather than an artificial mock.
    archive_path: Path = tmp_path / (archive_name + ".vgblock")
    archive_logger: Logger = Logger()
    save_veragrid_data_to_zip(
        filename_zip=str(archive_path),
        circuit=source_circuit,
        sessions_data=list(),
        json_files=dict(),
        logger=archive_logger,
    )
    assert archive_logger.error_count() == 0

    # An invalid archive yields no circuit, so nothing can be imported from it.
    archive_circuit: MultiCircuit | None
    open_logger: Logger
    archive_circuit, open_logger = open_user_symbolic_template_archive(
        file_name=str(archive_path),
    )

    assert archive_circuit is None
    assert open_logger.error_count() == 1
    assert expected_message in str(open_logger)


def test_vgblock_import_rejects_archive_without_templates(tmp_path: Path) -> None:
    """Reject a symbolic archive that contains no reusable template.

    :param tmp_path: Pytest-owned directory for the invalid archive.
    :return: None.
    """
    source_circuit: MultiCircuit = MultiCircuit(name="Archive without templates")
    _assert_invalid_vgblock_rejected(
        tmp_path=tmp_path,
        source_circuit=source_circuit,
        archive_name="no_templates",
        expected_message="must contain exactly one template",
    )


def test_vgblock_import_rejects_archive_with_multiple_templates(tmp_path: Path) -> None:
    """Reject a symbolic archive containing more than one template.

    :param tmp_path: Pytest-owned directory for the invalid archive.
    :return: None.
    """
    source_circuit: MultiCircuit = MultiCircuit(name="Archive with multiple templates")
    first_template: RmsModelTemplate = RmsModelTemplate(name="First template")
    first_template.block = Block(name=first_template.name)
    second_template: EmtModelTemplate = EmtModelTemplate(name="Second template")
    second_template.block = Block(name=second_template.name)
    source_circuit.add_rms_model(obj=first_template)
    source_circuit.add_emt_model(obj=second_template)
    _assert_invalid_vgblock_rejected(
        tmp_path=tmp_path,
        source_circuit=source_circuit,
        archive_name="multiple_templates",
        expected_message="must contain exactly one template",
    )


def test_vgblock_import_rejects_archive_with_circuit_device(tmp_path: Path) -> None:
    """Reject a symbolic archive that also contains a network device.

    :param tmp_path: Pytest-owned directory for the invalid archive.
    :return: None.
    """
    source_circuit: MultiCircuit = MultiCircuit(name="Archive with network device")
    source_template: RmsModelTemplate = RmsModelTemplate(name="Only template")
    source_template.block = Block(name=source_template.name)
    source_circuit.add_rms_model(obj=source_template)
    source_circuit.add_bus(Bus(name="Unexpected bus"))
    _assert_invalid_vgblock_rejected(
        tmp_path=tmp_path,
        source_circuit=source_circuit,
        archive_name="circuit_device",
        expected_message="cannot contain circuit devices",
    )


def test_vgblock_import_rejects_archive_with_circuit_diagram(tmp_path: Path) -> None:
    """Reject a symbolic archive that also contains a circuit diagram.

    :param tmp_path: Pytest-owned directory for the invalid archive.
    :return: None.
    """
    source_circuit: MultiCircuit = MultiCircuit(name="Archive with circuit diagram")
    source_template: RmsModelTemplate = RmsModelTemplate(name="Only template")
    source_template.block = Block(name=source_template.name)
    source_circuit.add_rms_model(obj=source_template)
    source_circuit.add_diagram(SchematicDiagram(name="Unexpected diagram"))
    _assert_invalid_vgblock_rejected(
        tmp_path=tmp_path,
        source_circuit=source_circuit,
        archive_name="circuit_diagram",
        expected_message="cannot contain circuit diagrams",
    )
