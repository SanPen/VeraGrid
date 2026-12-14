# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgssubsetfield import DgsSubsetField

from typing import Any, Dict, List





class DgsSubsetRow:
    """One object's named values within a PFD subset."""

    __slots__ = ("object_id", "class_name", "fields")

    def __init__(self, object_id: str | None, class_name: str, fields: List[DgsSubsetField]) -> None:
        """Store the row's target, declared class and ordered fields.

        :param object_id: Referenced object ID, or None for an empty slot.
        :param class_name: PowerFactory class declared in the subset.
        :param fields: Decoded fields in descriptor order.
        :return: None.
        """
        self.object_id: str | None = object_id
        self.class_name: str = class_name
        self.fields: List[DgsSubsetField] = fields
