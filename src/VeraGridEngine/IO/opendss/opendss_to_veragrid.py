# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""OpenDSS master-file import through the native parser."""

from VeraGridEngine.IO.opendss.native_to_veragrid import native_opendss_to_veragrid

opendss_to_veragrid = native_opendss_to_veragrid
from_opendss = native_opendss_to_veragrid
