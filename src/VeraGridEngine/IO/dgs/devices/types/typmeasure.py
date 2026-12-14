# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypMeasure(DGSElement):
    """Protection measurement type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "gnrl_modif", "rInom", "rIs", "rUnom", "atype", "iphases", "measureCurrent", "icalI0",
                 "usedLoopCurrent", "measureVoltage", "icalU0", "usedLoopVoltage", "ienablerms", "idftenabled",
                 "meassamples", "cyclesamples", "dftharmonic", "fftlastharm", "avgsamples", "dcmethod",
                 "fftfirstharm", "iintegrtype", "Trms", "Tf")
    element_type = "TypMeasure"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("rInom", "a:80", "Nominal current expression", py_name="rInom"),
        DgsProperty("rIs", "a:80", "Secondary current expression", py_name="rIs"),
        DgsProperty("rUnom", "a:80", "Nominal voltage expression", py_name="rUnom"),
        DgsProperty("atype", "a:4", "Measurement type", py_name="atype"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("measureCurrent", "i", "measureCurrent", py_name="measureCurrent"),
        DgsProperty("icalI0", "i", "icalI0", py_name="icalI0"),
        DgsProperty("usedLoopCurrent", "i", "usedLoopCurrent", py_name="usedLoopCurrent"),
        DgsProperty("measureVoltage", "i", "measureVoltage", py_name="measureVoltage"),
        DgsProperty("icalU0", "i", "icalU0", py_name="icalU0"),
        DgsProperty("usedLoopVoltage", "i", "usedLoopVoltage", py_name="usedLoopVoltage"),
        DgsProperty("ienablerms", "i", "ienablerms", py_name="ienablerms"),
        DgsProperty("idftenabled", "i", "idftenabled", py_name="idftenabled"),
        DgsProperty("meassamples", "i", "meassamples", py_name="meassamples"),
        DgsProperty("cyclesamples", "i", "cyclesamples", py_name="cyclesamples"),
        DgsProperty("dftharmonic", "i", "dftharmonic", py_name="dftharmonic"),
        DgsProperty("fftlastharm", "i", "fftlastharm", py_name="fftlastharm"),
        DgsProperty("avgsamples", "i", "avgsamples", py_name="avgsamples"),
        DgsProperty("dcmethod", "i", "dcmethod", py_name="dcmethod"),
        DgsProperty("fftfirstharm", "i", "fftfirstharm", py_name="fftfirstharm"),
        DgsProperty("iintegrtype", "i", "iintegrtype", py_name="iintegrtype"),
        DgsProperty("Trms", "i", "Trms", py_name="Trms"),
        DgsProperty("Tf", "r", "Filter time", py_name="Tf"),
    ]

    def __init__(self) -> None:
        """Initialize the protection measurement type fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.rInom: str = ""
        self.rIs: str = ""
        self.rUnom: str = ""
        self.atype: str = ""
        self.iphases: int = 0
        self.measureCurrent: int = 0
        self.icalI0: int = 0
        self.usedLoopCurrent: int = 0
        self.measureVoltage: int = 0
        self.icalU0: int = 0
        self.usedLoopVoltage: int = 0
        self.ienablerms: int = 0
        self.idftenabled: int = 0
        self.meassamples: int = 0
        self.cyclesamples: int = 0
        self.dftharmonic: int = 0
        self.fftlastharm: int = 0
        self.avgsamples: int = 0
        self.dcmethod: int = 0
        self.fftfirstharm: int = 0
        self.iintegrtype: int = 0
        self.Trms: int = 0
        self.Tf: float = 0.0
