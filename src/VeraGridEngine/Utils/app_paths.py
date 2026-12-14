# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Central user-owned filesystem locations for VeraGrid runtime data."""

from pathlib import Path


def get_veragrid_user_directory() -> Path:
    """Return the persistent VeraGrid user-data directory, creating it if needed.

    :return: Existing VeraGrid user-data directory.
    """
    user_directory: Path = Path.home() / ".VeraGrid"

    # Runtime caches must not depend on the process working directory.
    user_directory.mkdir(parents=True, exist_ok=True)
    return user_directory
