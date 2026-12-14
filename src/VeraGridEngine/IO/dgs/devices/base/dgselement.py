# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

import csv
import io
from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices._parsing import split_dgs_line



class DGSElement:
    """
    Base class
    """
    __slots__ = ()
    element_type: str
    properties_list: List[DgsProperty]
    properties: Dict[str, DgsProperty]
    indexed_aggregate_names: set[str]

    def __init_subclass__(cls):
        cls.properties = {p.name: p for p in cls.properties_list}
        cls.indexed_aggregate_names = set()
        slots = {slot for base in cls.__mro__ for slot in base.__dict__.get('__slots__', ())}
        if '__dict__' in cls.__dict__:
            return
        for prop in cls.properties_list:
            if prop.py_name in slots:
                continue
            parts = prop.name.split(':')
            if len(parts) > 1 and all(part.isdigit() for part in parts[1:]) and parts[0] in slots:
                cls.indexed_aggregate_names.add(prop.name)
                continue
            raise TypeError(f"{cls.__name__}: DGS field {prop.name} has no declared attribute")

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "DGSElement":
        """
        Parse a DGS data line using a header-derived column map.

        Parameters
        ----------
        line : str
            Raw data line from DGS
        header_map : dict[str, int]
            Mapping {property_name -> column_index}
            derived from the $$ header line
        """
        parts = split_dgs_line(line)
        obj = cls()

        for prop in cls.properties_list:

            idx = header_map.get(prop.name, None)

            # Fix ID vs FID thing, internally it is always ID, and we handle the FID issue
            if idx is None and prop.name == "ID":
                idx = header_map.get("FID", None)
            elif idx is None and prop.name == "FID":
                idx = header_map.get("ID", None)
            else:
                pass

            if idx is not None:

                if -1 < idx < len(parts):
                    raw = parts[idx]
                    value = prop.parse(raw)
                    if prop.name not in cls.indexed_aggregate_names:
                        setattr(obj, prop.py_name, value)
                    else:
                        pass
                else:
                    # Column declared but missing in this line
                    pass
            else:
                # Property not present in this DGS version
                pass

        return obj

    def to_dgs_line(self) -> str:
        """
        Create DGS line
        :return:
        """
        values = []
        slots = {slot for base in type(self).__mro__ for slot in base.__dict__.get('__slots__', ())}
        for prop in self.properties_list:
            parts = prop.name.split(':')
            indexed_aggregate = (len(parts) > 1 and all(part.isdigit() for part in parts[1:])
                                 and prop.py_name not in slots and parts[0] in slots)
            if not indexed_aggregate:
                value = object.__getattribute__(self, prop.py_name)
            else:
                value = object.__getattribute__(self, parts[0])
                for index in parts[1:]:
                    if int(index) >= len(value):
                        value = prop.default_value
                        break
                    value = value[int(index)]
            values.append(prop.format(value))
        # PowerFactory requires quoting text with leading or trailing blanks.
        quoting: int = csv.QUOTE_ALL if any(value and value != value.strip() for value in values) else csv.QUOTE_MINIMAL
        output: io.StringIO = io.StringIO(newline="")
        csv.writer(output, delimiter=";", lineterminator="\n", quoting=quoting).writerow(values)
        return output.getvalue()[:-1]

    def __repr__(self):
        """

        :return:
        """
        if hasattr(self, "loc_name"):
            return self.loc_name
        else:
            return self.ID
