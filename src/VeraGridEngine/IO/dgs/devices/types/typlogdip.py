# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_string_vector, split_dgs_line



class TypLogdip(DGSElement):
    """PowerFactory DIP-switch logic definition."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "aDefDip",
                 "aUsage", "aType", "iSchemeStatus", "itrip", "iusedef", "gnrl_modif", "prefblock1",
                 "prefblock2", "sInput", "sOutput", "sOutTrip", "sDefLogic")
    element_type = "TypLogdip"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("aDefDip", "a:64", "Default DIP-switch setting", py_name="aDefDip"),
        DgsProperty("aUsage", "a:3", "Usage", py_name="aUsage"),
        DgsProperty("aType", "a:3", "Type", py_name="aType"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("itrip", "i", "Trip option", py_name="itrip"),
        DgsProperty("iusedef", "i", "Default logic option", py_name="iusedef"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("prefblock1", "p", "First reference block", py_name="prefblock1"),
        DgsProperty("prefblock2", "p", "Second reference block", py_name="prefblock2"),
    ]

    def __init__(self) -> None:
        """Initialize logic type settings and expressions.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aDefDip: str = ""
        self.aUsage: str = ""
        self.aType: str = ""
        self.iSchemeStatus: int = 0
        self.itrip: int = 0
        self.iusedef: int = 0
        self.gnrl_modif: int = 0
        self.prefblock1: str | None = None
        self.prefblock2: str | None = None
        self.sInput: str = ""
        self.sOutput: str = ""
        self.sOutTrip: str = ""
        self.sDefLogic: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypLogdip:
        """Read input/output names and logic expression lines.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed logic type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypLogdip = super().parse_line(line, header_map)
        input_text: str | None = parse_dgs_string_vector(parts, header_map, "sInput")
        output_text: str | None = parse_dgs_string_vector(parts, header_map, "sOutput")
        trip_text: str | None = parse_dgs_string_vector(parts, header_map, "sOutTrip")
        logic_text: str | None = parse_dgs_string_vector(parts, header_map, "sDefLogic")
        if input_text is not None:
            obj.sInput = input_text
        else:
            pass
        if output_text is not None:
            obj.sOutput = output_text
        else:
            pass
        if trip_text is not None:
            obj.sOutTrip = trip_text
        else:
            pass
        if logic_text is not None:
            obj.sDefLogic = logic_text
        else:
            pass
        return obj
