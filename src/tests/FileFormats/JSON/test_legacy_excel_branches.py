# SPDX-License-Identifier: MPL-2.0
"""Verify branch kinds in legacy VeraGrid Excel workbooks."""

from pathlib import Path
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.IO.veragrid.excel_interface import load_from_xls, interpret_excel_v3, _set_object_attributes
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices import Generator


def test_legacy_excel_preserves_transformer_kind() -> None:
    """Restore transformers separately from lines when the workbook marks them.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[4] / "Grids_and_profiles/grids/IEEE_14.xlsx"
    loader: FileOpen = FileOpen(file_name=str(path), options=FileOpenOptions(file_type=FileType.generic_excel))
    circuit = loader.open()
    assert circuit is not None
    assert circuit.get_bus_number() == 14
    assert len(circuit.lines) == 9
    assert len(circuit.transformers2w) == 11
    assert circuit.transformers2w[0].tap_module == 1.0


def test_version3_branch_parser_preserves_transformer_kind() -> None:
    """Version 3 branch parsing keeps legacy transformer classification.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[4] / "Grids_and_profiles/grids/IEEE_14.xlsx"
    logger: Logger = Logger()
    tables = load_from_xls(str(path), logger)
    tables['branch']['r_fault'] = 0.125
    tables['branch']['x_fault'] = 0.25
    tables['branch']['fault_pos'] = 0.75
    tables['branch']['vset'] = 1.07
    tables['branch']['bus_to_regulated'] = True
    circuit = interpret_excel_v3(tables, logger)
    assert len(circuit.lines) == 9
    assert len(circuit.transformers2w) == 11
    assert circuit.lines[0].r_fault == 0.125
    assert circuit.lines[0].x_fault == 0.25
    assert circuit.lines[0].fault_pos == 0.75
    assert circuit.transformers2w[0].vset == 1.07
    assert circuit.transformers2w[0].regulation_bus is circuit.transformers2w[0].bus_to


def test_legacy_generator_control_flag() -> None:
    """Preserve the old generator voltage-control flag.

    :return: None.
    """
    generator: Generator = Generator()
    logger: Logger = Logger()
    _set_object_attributes(generator, ['is_controlled'], [False], logger)
    assert not generator.is_controlled
    assert len(logger) == 0


def test_version3_converted_line_preserves_transformer_setpoint() -> None:
    """Keep the setpoint when a voltage mismatch converts a line to a transformer.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[2] / 'data/grids/IEEE 118.xlsx'
    logger: Logger = Logger()
    tables = load_from_xls(str(path), logger)
    tables['branch']['vset'] = 1.07
    tables['branch']['bus_to_regulated'] = True
    circuit = interpret_excel_v3(tables, logger)
    assert len(circuit.transformers2w) == 11
    assert all(transformer.vset == 1.07 for transformer in circuit.transformers2w)
    assert all(transformer.regulation_bus is transformer.bus_to for transformer in circuit.transformers2w)
