# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty
from VeraGridEngine.IO.dgs.devices.base.dgssubsetfield import DgsSubsetField
from VeraGridEngine.IO.dgs.devices.base.dgssubsetfieldkind import DgsSubsetFieldKind
from VeraGridEngine.IO.dgs.devices.base.dgssubsetrow import DgsSubsetRow

import struct
from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class IntSubset(DGSElement):
    """PowerFactory subset and its stored object-specific values."""

    __slots__ = ("ID", "loc_name", "fold_id", "root_id", "chr_name", "for_name", "dat_src", "gnrl_modby",
                 "classFilter", "iSchemeStatus", "iExcluded", "iType", "gnrl_modif", "pGrid", "desc",
                 "paraminfo", "pOpd", "pOpd_label", "pOpd_values", "pOpd_links")
    element_type = "IntSubset"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("root_id", "p", "Source object", py_name="root_id"),
        DgsProperty("chr_name", "a:40", "Characteristic name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("classFilter", "a:100", "Class filter", py_name="classFilter"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iExcluded", "i", "Exclusion option", py_name="iExcluded"),
        DgsProperty("iType", "i", "Subset type", py_name="iType"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("pGrid", "p", "Referenced grid", py_name="pGrid"),
    ]

    def __init__(self) -> None:
        """Initialize subset metadata and source value storage.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.classFilter: str = ""
        self.iSchemeStatus: int = 0
        self.iExcluded: int = 0
        self.iType: int = 0
        self.gnrl_modif: int = 0
        self.pGrid: str | None = None
        self.desc: str = ""
        self.paraminfo: str = ""
        self.pOpd: List[str | None] = list()
        self.pOpd_label: str = ""
        self.pOpd_values: List[bytes] = list()
        self.pOpd_links: List[List[str | None]] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntSubset:
        """Parse subset text and object references.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed subset.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntSubset = super().parse_line(line, header_map)
        desc: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        paraminfo: str | None = parse_dgs_string_vector(parts, header_map, "paraminfo")
        if desc is not None:
            obj.desc = desc
        else:
            pass
        if paraminfo is not None:
            obj.paraminfo = paraminfo
        else:
            pass
        obj.pOpd = parse_dgs_reference_vector(parts, header_map, "pOpd")
        return obj

    def decode_pfd_row(self, index: int) -> DgsSubsetRow | None:
        """Decode one source row using its class-specific field descriptor.

        Variable string storage remains bytes until its meaning is verified.

        :param index: Zero-based row index.
        :return: Named values, or None for an invalid or unsupported row.
        """
        if index < 0 or index >= len(self.pOpd) or index >= len(self.pOpd_values) or index >= len(self.pOpd_links):
            return None
        else:
            data: bytes = self.pOpd_values[index]
            references: List[str | None] = self.pOpd_links[index]
            descriptors: List[str] = self.pOpd_label.split("\n")
        if len(data) < 2:
            return None
        else:
            descriptor_index: int = struct.unpack_from("<H", data, 0)[0]
        if descriptor_index >= len(descriptors):
            return None
        else:
            descriptor: List[str] = descriptors[descriptor_index].split(";")
            cursor: int = 2
            reference_index: int = 0
            fields: List[DgsSubsetField] = list()
        if not descriptor[0]:
            return None
        else:
            pass
        for specification in descriptor[1:]:
            parts: List[str] = specification.split(",")
            if len(parts) < 2 or not parts[0]:
                return None
            else:
                try:
                    kind: DgsSubsetFieldKind = DgsSubsetFieldKind(parts[1])
                except ValueError:
                    return None
            value: int | float | str | bytes | None
            if kind is DgsSubsetFieldKind.Int32 or kind is DgsSubsetFieldKind.Float32:
                if cursor + 4 > len(data):
                    return None
                else:
                    value = struct.unpack_from("<i" if kind is DgsSubsetFieldKind.Int32 else "<f", data, cursor)[0]
                    cursor += 4
            elif kind is DgsSubsetFieldKind.Float64:
                if cursor + 8 > len(data):
                    return None
                else:
                    value = struct.unpack_from("<d", data, cursor)[0]
                    cursor += 8
            elif kind is DgsSubsetFieldKind.FixedText:
                if len(parts) != 3:
                    return None
                else:
                    try:
                        width: int = int(parts[2]) + 1
                    except ValueError:
                        return None
                if width <= 0 or width > len(data) - cursor:
                    return None
                else:
                    raw_text: bytes = data[cursor:cursor + width].split(b"\x00", 1)[0]
                    cursor += width
                    try:
                        value = raw_text.decode("utf-8")
                    except UnicodeDecodeError:
                        value = raw_text.decode("cp1252", errors="replace")
            elif kind is DgsSubsetFieldKind.ObjectReference:
                if reference_index >= len(references):
                    return None
                else:
                    value = references[reference_index]
                    reference_index += 1
            elif kind is DgsSubsetFieldKind.StringStorage:
                if cursor + 8 > len(data):
                    return None
                else:
                    value = data[cursor:cursor + 8]
                    cursor += 8
            else:
                return None
            fields.append(DgsSubsetField(parts[0], kind, value))
        if cursor != len(data) or reference_index != len(references):
            return None
        else:
            return DgsSubsetRow(self.pOpd[index], descriptor[0], fields)
