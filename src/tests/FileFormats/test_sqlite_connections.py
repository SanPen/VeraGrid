# SPDX-License-Identifier: MPL-2.0
"""Check that SQLite file operations release their connections."""

import gc
import warnings
from pathlib import Path

import pandas as pd
import pytest

from VeraGridEngine.IO.veragrid.sqlite_interface import open_data_frames_from_sqlite, save_data_frames_to_sqlite


def test_sqlite_file_operations_close_connections(tmp_path: Path) -> None:
    """Exercise successful and failed operations without leaking SQLite connections.

    :param tmp_path: Temporary directory for the database.
    :return: None.
    """
    database_path: Path = tmp_path / "grid.sqlite"
    frames: dict[str, pd.DataFrame] = dict(config=pd.DataFrame(dict(Property=["name"], Value=["grid"])))
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always", ResourceWarning)
        save_data_frames_to_sqlite(frames, str(database_path))
        assert "config" in open_data_frames_from_sqlite(str(database_path))
        with pytest.raises(KeyError):
            open_data_frames_from_sqlite(str(tmp_path / "empty.sqlite"))
        gc.collect()
    assert not [warning for warning in recorded if issubclass(warning.category, ResourceWarning)]
