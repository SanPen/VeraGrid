# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetVitxt(DGSElement):
    """PowerFactory diagram text and formatting reference."""

    __slots__ = ("root_id", "ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "ifont", "anr", "vlpos", "sh_frame", "do_rot", "iKeepPos", "iRot1_4", "chars", "iLines",
                 "zlvl", "glvl", "iOrient", "iHorAlignPar", "iVerAlignPar", "iBoxRefPt", "iSmBox", "iLinSt",
                 "iCol", "iParRefPt", "iArrowVis", "center_x", "center_y", "rotate", "rLinWd", "rX1", "rY1",
                 "rX2", "rY2", "gnrl_modif", "format_ref")
    element_type = "SetVitxt"
    properties_list = [
        DgsProperty("root_id", "p", "Source object", py_name="root_id", optional=True),
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("ifont", "i", "Font", py_name="ifont"),
        DgsProperty("anr", "i", "Attribute number", py_name="anr"),
        DgsProperty("vlpos", "i", "Value position", py_name="vlpos"),
        DgsProperty("sh_frame", "i", "Frame option", py_name="sh_frame"),
        DgsProperty("do_rot", "i", "Rotation option", py_name="do_rot"),
        DgsProperty("iKeepPos", "i", "Keep position", py_name="iKeepPos"),
        DgsProperty("iRot1_4", "i", "Quarter-turn option", py_name="iRot1_4"),
        DgsProperty("chars", "i", "Character count", py_name="chars"),
        DgsProperty("iLines", "i", "Line count", py_name="iLines"),
        DgsProperty("zlvl", "i", "Z level", py_name="zlvl"),
        DgsProperty("glvl", "i", "Graphic level", py_name="glvl"),
        DgsProperty("iOrient", "i", "Orientation", py_name="iOrient"),
        DgsProperty("iHorAlignPar", "i", "Horizontal alignment", py_name="iHorAlignPar"),
        DgsProperty("iVerAlignPar", "i", "Vertical alignment", py_name="iVerAlignPar"),
        DgsProperty("iBoxRefPt", "i", "Box reference point", py_name="iBoxRefPt"),
        DgsProperty("iSmBox", "i", "Small box option", py_name="iSmBox"),
        DgsProperty("iLinSt", "i", "Line style", py_name="iLinSt"),
        DgsProperty("iCol", "i", "Colour", py_name="iCol"),
        DgsProperty("iParRefPt", "i", "Parent reference point", py_name="iParRefPt"),
        DgsProperty("iArrowVis", "i", "Arrow visibility", py_name="iArrowVis"),
        DgsProperty("center_x", "r", "Horizontal centre", py_name="center_x"),
        DgsProperty("center_y", "r", "Vertical centre", py_name="center_y"),
        DgsProperty("rotate", "r", "Rotation", py_name="rotate"),
        DgsProperty("rLinWd", "r", "Line width", py_name="rLinWd"),
        DgsProperty("rX1", "r", "First horizontal coordinate", py_name="rX1"),
        DgsProperty("rY1", "r", "First vertical coordinate", py_name="rY1"),
        DgsProperty("rX2", "r", "Second horizontal coordinate", py_name="rX2"),
        DgsProperty("rY2", "r", "Second vertical coordinate", py_name="rY2"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("format", "p", "Text format reference", py_name="format_ref"),
    ]

    def __init__(self) -> None:
        """Initialize the diagram text fields.

        :return: None.
        """
        self.root_id: str | None = None
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.ifont: int = 0
        self.anr: int = 0
        self.vlpos: int = 0
        self.sh_frame: int = 0
        self.do_rot: int = 0
        self.iKeepPos: int = 0
        self.iRot1_4: int = 0
        self.chars: int = 0
        self.iLines: int = 0
        self.zlvl: int = 0
        self.glvl: int = 0
        self.iOrient: int = 0
        self.iHorAlignPar: int = 0
        self.iVerAlignPar: int = 0
        self.iBoxRefPt: int = 0
        self.iSmBox: int = 0
        self.iLinSt: int = 0
        self.iCol: int = 0
        self.iParRefPt: int = 0
        self.iArrowVis: int = 0
        self.center_x: float = 0.0
        self.center_y: float = 0.0
        self.rotate: float = 0.0
        self.rLinWd: float = 0.0
        self.rX1: float = 0.0
        self.rY1: float = 0.0
        self.rX2: float = 0.0
        self.rY2: float = 0.0
        self.gnrl_modif: int = 0
        self.format_ref: str = ""
