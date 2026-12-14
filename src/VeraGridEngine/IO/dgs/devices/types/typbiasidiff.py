# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypBiasidiff(DGSElement):
    """PowerFactory TypBiasidiff protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sfiec', 'sfansi', 'rItap', 'rIdiff', 'rIpset1', 'rRestrAngle', 'rIpset2', 'rRestrRadius', 'rIrestrpercent1', 'rIM', 'rIrestrpercent2', 'rIdiffunrest', 'rDIFI1', 'rDIFI2', 'rDIFGI', 'atype', 'rH2threshold', 'rH4threshold', 'rH5threshold', 'rhblckdisthr', 'rtap1', 'rtap2', 'rtap3', 'rtap4', 'rtap5', 'rtap6', 'rmaxpower', 'rTset', 'iSchemeStatus', 'iunititap', 'iunitidiff', 'iunit1', 'iunit2', 'iunitidifunrest', 'ihblckdisav', 'ih2intblockconf', 'ih4intblockconf', 'ih5intblockconf', 'iunithblckdisthr', 'iincTs', 'itunit', 'imethod', 'islopetype', 'ih2intblocktrig', 'ih4intblocktrig', 'ih5intblocktrig', 'ih2blockcalcmethod', 'ih4blockcalcmethod', 'ih5blockcalcmethod', 'Ts', 'Tlt', 'Kr', 'Tr', 'gnrl_modif', 'fold_id', 'root_id', 'pIref', 'ptref')
    element_type = "TypBiasidiff"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sfiec", "a:20", "sfiec", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "sfansi", py_name="sfansi"),
        DgsProperty("rItap", "a:80", "rItap", py_name="rItap"),
        DgsProperty("rIdiff", "a:80", "rIdiff", py_name="rIdiff"),
        DgsProperty("rIpset1", "a:80", "rIpset1", py_name="rIpset1"),
        DgsProperty("rRestrAngle", "a:80", "rRestrAngle", py_name="rRestrAngle"),
        DgsProperty("rIpset2", "a:80", "rIpset2", py_name="rIpset2"),
        DgsProperty("rRestrRadius", "a:80", "rRestrRadius", py_name="rRestrRadius"),
        DgsProperty("rIrestrpercent1", "a:80", "rIrestrpercent1", py_name="rIrestrpercent1"),
        DgsProperty("rIM", "a:80", "rIM", py_name="rIM"),
        DgsProperty("rIrestrpercent2", "a:80", "rIrestrpercent2", py_name="rIrestrpercent2"),
        DgsProperty("rIdiffunrest", "a:80", "rIdiffunrest", py_name="rIdiffunrest"),
        DgsProperty("rDIFI1", "a:80", "rDIFI1", py_name="rDIFI1"),
        DgsProperty("rDIFI2", "a:80", "rDIFI2", py_name="rDIFI2"),
        DgsProperty("rDIFGI", "a:80", "rDIFGI", py_name="rDIFGI"),
        DgsProperty("atype", "a:7", "atype", py_name="atype"),
        DgsProperty("rH2threshold", "a:80", "rH2threshold", py_name="rH2threshold"),
        DgsProperty("rH4threshold", "a:80", "rH4threshold", py_name="rH4threshold"),
        DgsProperty("rH5threshold", "a:80", "rH5threshold", py_name="rH5threshold"),
        DgsProperty("rhblckdisthr", "a:80", "rhblckdisthr", py_name="rhblckdisthr"),
        DgsProperty("rtap1", "a:80", "rtap1", py_name="rtap1"),
        DgsProperty("rtap2", "a:80", "rtap2", py_name="rtap2"),
        DgsProperty("rtap3", "a:80", "rtap3", py_name="rtap3"),
        DgsProperty("rtap4", "a:80", "rtap4", py_name="rtap4"),
        DgsProperty("rtap5", "a:80", "rtap5", py_name="rtap5"),
        DgsProperty("rtap6", "a:80", "rtap6", py_name="rtap6"),
        DgsProperty("rmaxpower", "a:80", "rmaxpower", py_name="rmaxpower"),
        DgsProperty("rTset", "a:80", "rTset", py_name="rTset"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iunititap", "i", "iunititap", py_name="iunititap"),
        DgsProperty("iunitidiff", "i", "iunitidiff", py_name="iunitidiff"),
        DgsProperty("iunit1", "i", "iunit1", py_name="iunit1"),
        DgsProperty("iunit2", "i", "iunit2", py_name="iunit2"),
        DgsProperty("iunitidifunrest", "i", "iunitidifunrest", py_name="iunitidifunrest"),
        DgsProperty("ihblckdisav", "i", "ihblckdisav", py_name="ihblckdisav"),
        DgsProperty("ih2intblockconf", "i", "ih2intblockconf", py_name="ih2intblockconf"),
        DgsProperty("ih4intblockconf", "i", "ih4intblockconf", py_name="ih4intblockconf"),
        DgsProperty("ih5intblockconf", "i", "ih5intblockconf", py_name="ih5intblockconf"),
        DgsProperty("iunithblckdisthr", "i", "iunithblckdisthr", py_name="iunithblckdisthr"),
        DgsProperty("iincTs", "i", "iincTs", py_name="iincTs"),
        DgsProperty("itunit", "i", "itunit", py_name="itunit"),
        DgsProperty("imethod", "i", "imethod", py_name="imethod"),
        DgsProperty("islopetype", "i", "islopetype", py_name="islopetype"),
        DgsProperty("ih2intblocktrig", "i", "ih2intblocktrig", py_name="ih2intblocktrig"),
        DgsProperty("ih4intblocktrig", "i", "ih4intblocktrig", py_name="ih4intblocktrig"),
        DgsProperty("ih5intblocktrig", "i", "ih5intblocktrig", py_name="ih5intblocktrig"),
        DgsProperty("ih2blockcalcmethod", "i", "ih2blockcalcmethod", py_name="ih2blockcalcmethod"),
        DgsProperty("ih4blockcalcmethod", "i", "ih4blockcalcmethod", py_name="ih4blockcalcmethod"),
        DgsProperty("ih5blockcalcmethod", "i", "ih5blockcalcmethod", py_name="ih5blockcalcmethod"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tlt", "r", "Tlt", py_name="Tlt"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pIref", "p", "pIref", py_name="pIref"),
        DgsProperty("ptref", "p", "ptref", py_name="ptref"),
    ]

    def __init__(self) -> None:
        """Initialize TypBiasidiff fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rItap: str = ""
        self.rIdiff: str = ""
        self.rIpset1: str = ""
        self.rRestrAngle: str = ""
        self.rIpset2: str = ""
        self.rRestrRadius: str = ""
        self.rIrestrpercent1: str = ""
        self.rIM: str = ""
        self.rIrestrpercent2: str = ""
        self.rIdiffunrest: str = ""
        self.rDIFI1: str = ""
        self.rDIFI2: str = ""
        self.rDIFGI: str = ""
        self.atype: str = ""
        self.rH2threshold: str = ""
        self.rH4threshold: str = ""
        self.rH5threshold: str = ""
        self.rhblckdisthr: str = ""
        self.rtap1: str = ""
        self.rtap2: str = ""
        self.rtap3: str = ""
        self.rtap4: str = ""
        self.rtap5: str = ""
        self.rtap6: str = ""
        self.rmaxpower: str = ""
        self.rTset: str = ""
        self.iSchemeStatus: int = 0
        self.iunititap: int = 0
        self.iunitidiff: int = 0
        self.iunit1: int = 0
        self.iunit2: int = 0
        self.iunitidifunrest: int = 0
        self.ihblckdisav: int = 0
        self.ih2intblockconf: int = 0
        self.ih4intblockconf: int = 0
        self.ih5intblockconf: int = 0
        self.iunithblckdisthr: int = 0
        self.iincTs: int = 0
        self.itunit: int = 0
        self.imethod: int = 0
        self.islopetype: int = 0
        self.ih2intblocktrig: int = 0
        self.ih4intblocktrig: int = 0
        self.ih5intblocktrig: int = 0
        self.ih2blockcalcmethod: int = 0
        self.ih4blockcalcmethod: int = 0
        self.ih5blockcalcmethod: int = 0
        self.Ts: float = 0.0
        self.Tlt: float = 0.0
        self.Kr: float = 0.0
        self.Tr: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.pIref: str | None = None
        self.ptref: str | None = None
