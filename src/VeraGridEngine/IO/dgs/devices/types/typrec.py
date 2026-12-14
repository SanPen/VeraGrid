# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, split_dgs_line



class TypRec(DGSElement):
    """PowerFactory TypRec rectifier or DC-unit data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'manuf', 'appr_modby', 'iSchemeStatus', 'appr_status', 'i_diode', 'i_trf', 'CCCconv', 'fr_way', 'frame_mov', 'iInterPol', 'Unom', 'Pnom', 'Rthy', 'Imax', 'Unomdc', 'tapmin', 'tapmax', 'Goff', 'Gs', 'Cs', 'alphanom', 'tapnom', 'Ccap', 'rres', 'rind', 'Pnold', 'swtLossFactor', 'resLossFactor', 'smoothfac', 'gnrl_modif', 'appr_modif', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'desc', 'root_id', 'doc_id', "Im_iv", "Vm_iv", "raw_pfd_payload")
    element_type = "TypRec"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("i_diode", "i", "i_diode", py_name="i_diode"),
        DgsProperty("i_trf", "i", "i_trf", py_name="i_trf"),
        DgsProperty("CCCconv", "i", "CCCconv", py_name="CCCconv"),
        DgsProperty("fr_way", "i", "fr_way", py_name="fr_way"),
        DgsProperty("frame_mov", "i", "frame_mov", py_name="frame_mov"),
        DgsProperty("iInterPol", "i", "iInterPol", py_name="iInterPol"),
        DgsProperty("Unom", "r", "Unom", py_name="Unom"),
        DgsProperty("Pnom", "r", "Pnom", py_name="Pnom"),
        DgsProperty("Rthy", "r", "Rthy", py_name="Rthy"),
        DgsProperty("Imax", "r", "Imax", py_name="Imax"),
        DgsProperty("Unomdc", "r", "Unomdc", py_name="Unomdc"),
        DgsProperty("tapmin", "r", "tapmin", py_name="tapmin"),
        DgsProperty("tapmax", "r", "tapmax", py_name="tapmax"),
        DgsProperty("Goff", "r", "Goff", py_name="Goff"),
        DgsProperty("Gs", "r", "Gs", py_name="Gs"),
        DgsProperty("Cs", "r", "Cs", py_name="Cs"),
        DgsProperty("alphanom", "r", "alphanom", py_name="alphanom"),
        DgsProperty("tapnom", "r", "tapnom", py_name="tapnom"),
        DgsProperty("Ccap", "r", "Ccap", py_name="Ccap"),
        DgsProperty("rres", "r", "rres", py_name="rres"),
        DgsProperty("rind", "r", "rind", py_name="rind"),
        DgsProperty("Pnold", "r", "Pnold", py_name="Pnold"),
        DgsProperty("swtLossFactor", "r", "swtLossFactor", py_name="swtLossFactor"),
        DgsProperty("resLossFactor", "r", "resLossFactor", py_name="resLossFactor"),
        DgsProperty("smoothfac", "r", "smoothfac", py_name="smoothfac"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("typemetadata_version", "a:2048", "typemetadata_version", py_name="typemetadata_version"),
        DgsProperty("typemetadata_key", "a:2048", "typemetadata_key", py_name="typemetadata_key"),
        DgsProperty("typemetadata_changeLog", "a:2048", "typemetadata_changeLog", py_name="typemetadata_changeLog"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.appr_status: int = 0
        self.i_diode: int = 0
        self.i_trf: int = 0
        self.CCCconv: int = 0
        self.fr_way: int = 0
        self.frame_mov: int = 0
        self.iInterPol: int = 0
        self.Unom: float = 0.0
        self.Pnom: float = 0.0
        self.Rthy: float = 0.0
        self.Imax: float = 0.0
        self.Unomdc: float = 0.0
        self.tapmin: float = 0.0
        self.tapmax: float = 0.0
        self.Goff: float = 0.0
        self.Gs: float = 0.0
        self.Cs: float = 0.0
        self.alphanom: float = 0.0
        self.tapnom: float = 0.0
        self.Ccap: float = 0.0
        self.rres: float = 0.0
        self.rind: float = 0.0
        self.Pnold: float = 0.0
        self.swtLossFactor: float = 0.0
        self.resLossFactor: float = 0.0
        self.smoothfac: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.Im_iv: List[float | None] = list()
        self.Vm_iv: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypRec:
        """Read the rectifier current-voltage characteristic vectors.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed rectifier type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypRec = super().parse_line(line, header_map)
        obj.Im_iv = parse_dgs_float_vector(parts, header_map, "Im_iv")
        obj.Vm_iv = parse_dgs_float_vector(parts, header_map, "Vm_iv")
        return obj
