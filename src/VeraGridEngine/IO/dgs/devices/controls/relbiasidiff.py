# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelBiasidiff(DGSElement):
    """PowerFactory RelBiasidiff protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'harmblockdisable', 'h2interblock', 'h4interblock', 'h5interblock', 'i2intblockconfig', 'i4intblockconfig', 'i5intblockconfig', 'i2intblocktrigger', 'i4intblocktrigger', 'i5intblocktrigger', 'Tset', 'Itap', 'Itapr', 'Idiff', 'Idiffr', 'Idiffr2', 'Ipset1', 'Ipset1r', 'Ipset1r2', 'Ipset1r3', 'IM', 'IMr', 'Ipset2', 'Ipset2r', 'Ipset2r2', 'Ipset2r3', 'Idiffunrest', 'Idiffunrestr', 'Idiffunrestr2', 'Idiffunrestr3', 'DIFI1', 'DIFI2', 'DIFGI', 'Irestrpercent1', 'RestrRadius', 'Irestrpercent2', 'RestrAngle', 'tap1', 'tap2', 'tap3', 'tap4', 'tap5', 'tap6', 'maxpower', 'H2threshold', 'H4threshold', 'H5threshold', 'hblckdisthr', 'hblckdisthrr', 'hblckdisthrr2', 'hblckdisthrr3', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id')
    element_type = "RelBiasidiff"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("harmblockdisable", "i", "harmblockdisable", py_name="harmblockdisable"),
        DgsProperty("h2interblock", "i", "h2interblock", py_name="h2interblock"),
        DgsProperty("h4interblock", "i", "h4interblock", py_name="h4interblock"),
        DgsProperty("h5interblock", "i", "h5interblock", py_name="h5interblock"),
        DgsProperty("i2intblockconfig", "i", "i2intblockconfig", py_name="i2intblockconfig"),
        DgsProperty("i4intblockconfig", "i", "i4intblockconfig", py_name="i4intblockconfig"),
        DgsProperty("i5intblockconfig", "i", "i5intblockconfig", py_name="i5intblockconfig"),
        DgsProperty("i2intblocktrigger", "i", "i2intblocktrigger", py_name="i2intblocktrigger"),
        DgsProperty("i4intblocktrigger", "i", "i4intblocktrigger", py_name="i4intblocktrigger"),
        DgsProperty("i5intblocktrigger", "i", "i5intblocktrigger", py_name="i5intblocktrigger"),
        DgsProperty("Tset", "r", "Tset", py_name="Tset"),
        DgsProperty("Itap", "r", "Itap", py_name="Itap"),
        DgsProperty("Itapr", "r", "Itapr", py_name="Itapr"),
        DgsProperty("Idiff", "r", "Idiff", py_name="Idiff"),
        DgsProperty("Idiffr", "r", "Idiffr", py_name="Idiffr"),
        DgsProperty("Idiffr2", "r", "Idiffr2", py_name="Idiffr2"),
        DgsProperty("Ipset1", "r", "Ipset1", py_name="Ipset1"),
        DgsProperty("Ipset1r", "r", "Ipset1r", py_name="Ipset1r"),
        DgsProperty("Ipset1r2", "r", "Ipset1r2", py_name="Ipset1r2"),
        DgsProperty("Ipset1r3", "r", "Ipset1r3", py_name="Ipset1r3"),
        DgsProperty("IM", "r", "IM", py_name="IM"),
        DgsProperty("IMr", "r", "IMr", py_name="IMr"),
        DgsProperty("Ipset2", "r", "Ipset2", py_name="Ipset2"),
        DgsProperty("Ipset2r", "r", "Ipset2r", py_name="Ipset2r"),
        DgsProperty("Ipset2r2", "r", "Ipset2r2", py_name="Ipset2r2"),
        DgsProperty("Ipset2r3", "r", "Ipset2r3", py_name="Ipset2r3"),
        DgsProperty("Idiffunrest", "r", "Idiffunrest", py_name="Idiffunrest"),
        DgsProperty("Idiffunrestr", "r", "Idiffunrestr", py_name="Idiffunrestr"),
        DgsProperty("Idiffunrestr2", "r", "Idiffunrestr2", py_name="Idiffunrestr2"),
        DgsProperty("Idiffunrestr3", "r", "Idiffunrestr3", py_name="Idiffunrestr3"),
        DgsProperty("DIFI1", "r", "DIFI1", py_name="DIFI1"),
        DgsProperty("DIFI2", "r", "DIFI2", py_name="DIFI2"),
        DgsProperty("DIFGI", "r", "DIFGI", py_name="DIFGI"),
        DgsProperty("Irestrpercent1", "r", "Irestrpercent1", py_name="Irestrpercent1"),
        DgsProperty("RestrRadius", "r", "RestrRadius", py_name="RestrRadius"),
        DgsProperty("Irestrpercent2", "r", "Irestrpercent2", py_name="Irestrpercent2"),
        DgsProperty("RestrAngle", "r", "RestrAngle", py_name="RestrAngle"),
        DgsProperty("tap1", "r", "tap1", py_name="tap1"),
        DgsProperty("tap2", "r", "tap2", py_name="tap2"),
        DgsProperty("tap3", "r", "tap3", py_name="tap3"),
        DgsProperty("tap4", "r", "tap4", py_name="tap4"),
        DgsProperty("tap5", "r", "tap5", py_name="tap5"),
        DgsProperty("tap6", "r", "tap6", py_name="tap6"),
        DgsProperty("maxpower", "r", "maxpower", py_name="maxpower"),
        DgsProperty("H2threshold", "r", "H2threshold", py_name="H2threshold"),
        DgsProperty("H4threshold", "r", "H4threshold", py_name="H4threshold"),
        DgsProperty("H5threshold", "r", "H5threshold", py_name="H5threshold"),
        DgsProperty("hblckdisthr", "r", "hblckdisthr", py_name="hblckdisthr"),
        DgsProperty("hblckdisthrr", "r", "hblckdisthrr", py_name="hblckdisthrr"),
        DgsProperty("hblckdisthrr2", "r", "hblckdisthrr2", py_name="hblckdisthrr2"),
        DgsProperty("hblckdisthrr3", "r", "hblckdisthrr3", py_name="hblckdisthrr3"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize RelBiasidiff fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.harmblockdisable: int = 0
        self.h2interblock: int = 0
        self.h4interblock: int = 0
        self.h5interblock: int = 0
        self.i2intblockconfig: int = 0
        self.i4intblockconfig: int = 0
        self.i5intblockconfig: int = 0
        self.i2intblocktrigger: int = 0
        self.i4intblocktrigger: int = 0
        self.i5intblocktrigger: int = 0
        self.Tset: float = 0.0
        self.Itap: float = 0.0
        self.Itapr: float = 0.0
        self.Idiff: float = 0.0
        self.Idiffr: float = 0.0
        self.Idiffr2: float = 0.0
        self.Ipset1: float = 0.0
        self.Ipset1r: float = 0.0
        self.Ipset1r2: float = 0.0
        self.Ipset1r3: float = 0.0
        self.IM: float = 0.0
        self.IMr: float = 0.0
        self.Ipset2: float = 0.0
        self.Ipset2r: float = 0.0
        self.Ipset2r2: float = 0.0
        self.Ipset2r3: float = 0.0
        self.Idiffunrest: float = 0.0
        self.Idiffunrestr: float = 0.0
        self.Idiffunrestr2: float = 0.0
        self.Idiffunrestr3: float = 0.0
        self.DIFI1: float = 0.0
        self.DIFI2: float = 0.0
        self.DIFGI: float = 0.0
        self.Irestrpercent1: float = 0.0
        self.RestrRadius: float = 0.0
        self.Irestrpercent2: float = 0.0
        self.RestrAngle: float = 0.0
        self.tap1: float = 0.0
        self.tap2: float = 0.0
        self.tap3: float = 0.0
        self.tap4: float = 0.0
        self.tap5: float = 0.0
        self.tap6: float = 0.0
        self.maxpower: float = 0.0
        self.H2threshold: float = 0.0
        self.H4threshold: float = 0.0
        self.H5threshold: float = 0.0
        self.hblckdisthr: float = 0.0
        self.hblckdisthrr: float = 0.0
        self.hblckdisthrr2: float = 0.0
        self.hblckdisthrr3: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
