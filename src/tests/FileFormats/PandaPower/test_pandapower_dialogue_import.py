# SPDX-License-Identifier: MPL-2.0
"""Regression checks for Pandapower file imports."""

import pytest

pandapower = pytest.importorskip("pandapower")
networks = pytest.importorskip("pandapower.networks")

from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.enumerations import FileType


def test_pandapower_file_import(tmp_path) -> None:
    """Import case14 even when tap limits are absent.

    :param tmp_path: Temporary directory for the network files.
    :return: None.
    """
    network = networks.case14()
    json_file = tmp_path / "case14.json"
    pickle_file = tmp_path / "case14.p"
    pandapower.to_json(network, str(json_file))
    pandapower.to_pickle(network, str(pickle_file))
    excel_file = tmp_path / "case14.xlsx"
    sqlite_file = tmp_path / "case14.sqlite"
    pandapower.to_excel(network, str(excel_file))
    pandapower.to_sqlite(network, str(sqlite_file))
    for path in (json_file, pickle_file, excel_file, sqlite_file):
        loader = FileOpen(file_name=str(path), options=FileOpenOptions(file_type=FileType.PandaPower))
        circuit = loader.open()
        assert circuit is not None
        assert circuit.get_bus_number() == 14
        assert len(circuit.transformers2w) == 5
