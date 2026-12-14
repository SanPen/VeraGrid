# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSavingOptions, save_veragrid_circuit
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_data_frames
from VeraGridEngine.enumerations import FileType


def _build_line_circuit() -> tuple[MultiCircuit, Line]:
    """
    Register a line at equal terminal voltages so it remains a line on add and open.

    :return: Circuit and its registered line.
    """
    circuit: MultiCircuit = MultiCircuit(name="JMARTI lifecycle")
    bus_from: Bus = circuit.add_bus(Bus(name="From", Vnom=110.0))
    bus_to: Bus = circuit.add_bus(Bus(name="To", Vnom=110.0))
    line: Line = circuit.add_line(Line(bus_from=bus_from, bus_to=bus_to, length=12.75))
    return circuit, line


def test_native_circuit_excludes_jmarti_calculation_state(tmp_path: Path) -> None:
    """
    Save physical line data without embedding an EMT calculation model.

    :param tmp_path: Isolated directory for the native circuit roundtrip.
    :return: None.
    """
    circuit: MultiCircuit
    line: Line
    circuit, line = _build_line_circuit()
    file_name: Path = tmp_path / "physical_line.veragrid"
    options: FileSavingOptions = FileSavingOptions(file_type=FileType.VeraGrid, scn_idx=0)
    save_veragrid_circuit(circuit=circuit, file_name=str(file_name), options=options)

    # Verify the public file format as well as the physical data read from it.
    with ZipFile(file_name) as archive:
        assert b'"jmarti_data"' not in archive.read("model_data/line.model")

    loaded: MultiCircuit | None = FileOpen(file_name=str(file_name)).open()
    assert loaded is not None
    assert len(loaded.lines) == 1
    assert loaded.lines[0].idtag == line.idtag
    assert loaded.lines[0].length == line.length


def test_legacy_line_table_preserves_physical_data() -> None:
    """
    Preserve line fields in the table shared by the legacy exporters.

    :return: None.
    """
    circuit: MultiCircuit
    line: Line
    circuit, line = _build_line_circuit()
    records = gather_model_as_data_frames(circuit=circuit, legacy=True)["line"]
    assert "jmarti_data" not in records.columns
    assert records.loc[0, "idtag"] == line.idtag
    assert float(records.loc[0, "length"]) == line.length
