# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from io import BytesIO
from pathlib import Path
import os
import pickle
import shlex
import zipfile

import numpy as np
import pytest

from VeraGridEngine.IO.veragrid.zip_interface import get_frames_from_zip, load_session_driver_objects
from VeraGridEngine.basic_structures import Logger


class PicklePayload:
    """Create a marker only if the archive loader executes pickle instructions."""

    __slots__ = ("marker",)

    def __init__(self, marker: Path) -> None:
        """
        :param marker: File that must not be created by loading the archive.
        """
        self.marker: Path = marker

    def __reduce__(self) -> tuple:
        """
        :return: A harmless marker command for detecting unsafe deserialization.
        """
        return os.system, ("touch " + shlex.quote(str(self.marker)),)


@pytest.mark.parametrize("multiverse", [False, True])
def test_archive_rejects_pickle_and_loads_numeric_arrays(tmp_path: Path, multiverse: bool) -> None:
    """
    Archive loading must reject executable payloads and preserve numeric arrays.

    :param tmp_path: Temporary directory.
    :param multiverse: Whether to exercise the multiverse archive layout.
    :return: None.
    """
    marker: Path = tmp_path / "executed"
    filename: Path = tmp_path / "untrusted.veragrid"
    prefix: str = "multiverse/grid/" if multiverse else ""
    numeric: BytesIO = BytesIO()
    objects: BytesIO = BytesIO()
    np.save(numeric, np.array([1, 2]))
    np.save(objects, np.array([PicklePayload(marker)], dtype=object))

    # Exercise both file formats using payloads that would create a marker if unpickled.
    with zipfile.ZipFile(filename, "w") as archive:
        if multiverse:
            archive.writestr("multiverse/metadata.json", "{}")
        else:
            pass
        archive.writestr(prefix + "payload.pkl", pickle.dumps(PicklePayload(marker)))
        archive.writestr(prefix + "objects.npy", objects.getvalue())
        archive.writestr(prefix + "numeric.npy", numeric.getvalue())

    logger: Logger = Logger()
    data, _, _ = get_frames_from_zip(str(filename), logger=logger)
    assert data is not None
    loaded: dict = data["multiverse"]["grid"] if multiverse else data
    assert "payload" not in loaded
    assert "objects" not in loaded
    assert np.array_equal(loaded["numeric"], np.array([1, 2]))
    assert len(logger.entries) == 2
    assert not marker.exists()


def test_session_results_reject_pickle(tmp_path: Path) -> None:
    """
    Saved session results must not execute pickle payloads.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    marker: Path = tmp_path / "executed"
    filename: Path = tmp_path / "session.veragrid"
    objects: BytesIO = BytesIO()
    numeric: BytesIO = BytesIO()
    np.save(objects, np.array([PicklePayload(marker)], dtype=object))
    np.save(numeric, np.array([3, 4]))

    # Session data is loaded separately from the main archive data.
    with zipfile.ZipFile(filename, "w") as archive:
        archive.writestr("sessions/session/study/payload.pkl", pickle.dumps(PicklePayload(marker)))
        archive.writestr("sessions/session/study/objects.npy", objects.getvalue())
        archive.writestr("sessions/session/study/numeric.npy", numeric.getvalue())

    data: dict = load_session_driver_objects(str(filename), "session", "study")
    assert data["payload"] is None
    assert data["objects"] is None
    assert np.array_equal(data["numeric"], np.array([3, 4]))
    assert not marker.exists()
