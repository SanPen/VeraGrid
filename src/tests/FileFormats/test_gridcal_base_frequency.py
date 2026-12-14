# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression checks for grid base frequency in current and legacy archives."""

import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import pytest

from VeraGridEngine.api import open_file, save_file
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.veragrid.generic_io_functions import parse_config_df
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_data_frames, parse_veragrid_data
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import IslandReferencePolicy


def test_gridcal_base_frequency_roundtrip(tmp_path):
    grid = MultiCircuit(fbase=60.0)
    path = tmp_path / "frequency.gridcal"

    save_file(grid, str(path))

    assert open_file(str(path)).fBase == 60.0


@pytest.mark.parametrize("policy", ("DeclaredReference", "PromotePv"))
def test_island_reference_policy_roundtrip(tmp_path: Path, policy: str) -> None:
    """Load and preserve a configured policy through the native archive interface.

    :param tmp_path: Isolated directory for the native archive.
    :param policy: Serialized policy value used in the circuit payload.
    :return: None.
    """
    # Keep base frequency as a regression control for neighboring configuration.
    grid: MultiCircuit = MultiCircuit(fbase=60.0)
    payload: dict[str, object] = grid.to_dict()
    payload["island_reference_policy"] = policy
    grid.parse(payload)
    path: Path = tmp_path / "reference-policy.gridcal"
    save_file(grid, str(path))
    reopened: MultiCircuit = open_file(str(path))
    assert reopened.fBase == 60.0
    assert reopened.to_dict().get("island_reference_policy") == policy


def test_native_archive_without_reference_policy_preserves_pv_promotion(tmp_path: Path) -> None:
    """Read a pre-policy native circuit model through the public archive loader.

    :param tmp_path: Directory for the original and compatibility archives.
    :return: None.
    """
    original: Path = tmp_path / "current.gridcal"
    compatible: Path = tmp_path / "before-reference-policy.gridcal"
    grid: MultiCircuit = MultiCircuit(fbase=60.0)
    save_file(grid, str(original))

    # Reproduce the old native payload without altering its other archive members.
    member: str = "model_data/circuit.model"
    with ZipFile(original, "r") as source, ZipFile(compatible, "w") as target:
        for name in source.namelist():
            contents: bytes = source.read(name)
            if name == member:
                payload: dict[str, object] = json.loads(contents)
                del payload["island_reference_policy"]
                target.writestr(name, json.dumps(payload).encode("utf-8"))
            else:
                target.writestr(name, contents)

    reopened: MultiCircuit = open_file(str(compatible))
    assert reopened.fBase == 60.0
    assert reopened.island_reference_policy == IslandReferencePolicy.PromotePv


def test_legacy_config_base_frequency_and_missing_value():
    grid = MultiCircuit(fbase=60.0)
    config = gather_model_as_data_frames(grid, legacy=True)["config"].set_index("Property")

    assert parse_veragrid_data(parse_config_df(config), logger=Logger()).fBase == 60.0

    old_config = pd.DataFrame(
        [("BaseMVA", "100")], columns=["Property", "Value"]
    ).set_index("Property")
    old_grid: MultiCircuit = parse_veragrid_data(parse_config_df(old_config), logger=Logger())
    assert old_grid.fBase == 50.0
    assert old_grid.to_dict().get("island_reference_policy") == "PromotePv"
