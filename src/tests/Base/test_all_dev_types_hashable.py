# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import typing
from collections.abc import Hashable

import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.Branches.line_locations import LineLocation, LineLocations
from VeraGridEngine.Devices.types import ALL_DEV_TYPES


def _unwrap_union_types(tp: object) -> list[type]:
    """
    Recursively unwrap Union types into concrete device classes.

    :param tp: Type or Union annotation.
    :return: List of concrete classes.
    """
    origin: object = typing.get_origin(tp)
    if origin is typing.Union:
        result: list[type] = list()
        for arg in typing.get_args(tp):
            result.extend(_unwrap_union_types(arg))
        return result
    else:
        if isinstance(tp, type):
            return [tp]
        else:
            return list()


def test_all_dev_types_are_hashable() -> None:
    """
    Verify every device class in ALL_DEV_TYPES defines a non-None __hash__.

    :return: None
    """
    concrete_types: list[type] = _unwrap_union_types(ALL_DEV_TYPES)
    assert len(concrete_types) > 0

    unhashable: list[str] = [
        cls.__name__
        for cls in concrete_types
        if getattr(cls, "__hash__", None) is None or not issubclass(cls, Hashable)
    ]
    assert unhashable == []


def test_editable_device_and_line_locations_hashable_in_sets_and_dicts() -> None:
    """
    Verify EditableDevice and subclasses overriding __eq__ work in sets and dicts.

    :return: None
    """
    bus: dev.Bus = dev.Bus(name="B1")
    loc1: LineLocation = LineLocation(lat=1.0, lon=2.0, z=0.0, seq=0)
    loc2: LineLocation = LineLocation(lat=1.0, lon=2.0, z=0.0, seq=0)
    locs1: LineLocations = LineLocations()
    locs1.data.append(loc1)
    locs2: LineLocations = LineLocations()
    locs2.data.append(loc2)

    assert locs1 == locs2

    dev_set: set[ALL_DEV_TYPES] = {bus, loc1, loc2, locs1, locs2}
    assert len(dev_set) == 5

    dev_dict: dict[ALL_DEV_TYPES, str] = {
        bus: "bus",
        loc1: "loc1",
        loc2: "loc2",
        locs1: "locs1",
        locs2: "locs2",
    }
    assert dev_dict[bus] == "bus"
    assert dev_dict[loc1] == "loc1"
    assert dev_dict[locs2] == "locs2"
