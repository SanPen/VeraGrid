# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class StaVmea(DGSElement):
    """Represent one native voltage-measurement object.

    The row remains a signal source owned by its DGS composite. It is not
    materialized as a second network device.
    """

    __slots__ = ("root_id",
        "ID", "OP", "loc_name", "fold_id", "chr_name", "pbusbar",
        "pbusbar2", "outserv", "i_mode", "iOutput", "iUdcOutput",
        "iFreq", "freqOutput", "nominalFreq", "meatech", "nphase",
        "it2p", "it2p2", "samplingFreq", "samplesPerPeriod",
        "samplesPerWindow", "windowLength", "rateLim", "clockPeriod",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "iDeltaU",
        "iAstabint",
        "iValues",
        "i_interOutput",
        "samplesForUpdate",
        "Unom",
        "Ksogi",
        "Gfll",
        "gnrl_modif",
    )

    element_type = "StaVmea"
    properties_list = [
        DgsProperty("root_id", "p", "Source object", py_name="root_id", optional=True),
        DgsProperty("FID", "a:40", "Unique identifier", py_name="ID"),
        DgsProperty("OP", "a:1", "DGS operation marker", py_name="OP"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Owning object", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Short display name", py_name="chr_name"),
        DgsProperty("pbusbar", "p", "Primary measured terminal", py_name="pbusbar"),
        DgsProperty("pbusbar2", "p", "Secondary measured terminal", py_name="pbusbar2"),
        DgsProperty("outserv", "i", "Out-of-service flag", py_name="outserv"),
        DgsProperty("i_mode", "i", "Voltage measurement mode", py_name="i_mode"),
        DgsProperty("iOutput", "i", "Voltage output selector", py_name="iOutput"),
        DgsProperty("iUdcOutput", "i", "DC-voltage output selector", py_name="iUdcOutput"),
        DgsProperty("iFreq", "i", "Frequency measurement enable", py_name="iFreq"),
        DgsProperty("freqOutput", "i", "Frequency output selector", py_name="freqOutput"),
        DgsProperty("nominalFreq", "r", "Nominal frequency", py_name="nominalFreq"),
        DgsProperty("meatech", "i", "Measurement technology", py_name="meatech"),
        DgsProperty("nphase", "i", "Number of measured phases", py_name="nphase"),
        DgsProperty("it2p", "i", "First phase selector", py_name="it2p"),
        DgsProperty("it2p2", "i", "Second phase selector", py_name="it2p2"),
        DgsProperty("samplingFreq", "r", "Sampling frequency", py_name="samplingFreq"),
        DgsProperty("samplesPerPeriod", "i", "Samples per period", py_name="samplesPerPeriod"),
        DgsProperty("samplesPerWindow", "i", "Samples per window", py_name="samplesPerWindow"),
        DgsProperty("windowLength", "r", "Window length", py_name="windowLength"),
        DgsProperty("rateLim", "r", "Output rate limit", py_name="rateLim"),
        DgsProperty("clockPeriod", "r", "Measurement clock period", py_name="clockPeriod"),
        DgsExactOptionalProperty("for_name", "a:100", "Stored StaVmea field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored StaVmea field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored StaVmea field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored StaVmea field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iDeltaU", "i", "Stored StaVmea field iDeltaU", py_name="iDeltaU", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored StaVmea field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iValues", "i", "Stored StaVmea field iValues", py_name="iValues", optional=True),
        DgsExactOptionalProperty("i_interOutput", "i", "Stored StaVmea field i_interOutput", py_name="i_interOutput", optional=True),
        DgsExactOptionalProperty("samplesForUpdate", "i", "Stored StaVmea field samplesForUpdate", py_name="samplesForUpdate", optional=True),
        DgsExactOptionalProperty("Unom", "r", "Stored StaVmea field Unom", py_name="Unom", optional=True),
        DgsExactOptionalProperty("Ksogi", "r", "Stored StaVmea field Ksogi", py_name="Ksogi", optional=True),
        DgsExactOptionalProperty("Gfll", "r", "Stored StaVmea field Gfll", py_name="Gfll", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored StaVmea field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize one empty typed voltage-measurement row.

        :return: None.
        """
        self.root_id: str | None = None
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.pbusbar: str = ""
        self.pbusbar2: str = ""
        self.outserv: int = 0
        self.i_mode: int = 0
        self.iOutput: int = 0
        self.iUdcOutput: int = 0
        self.iFreq: int = 0
        self.freqOutput: int = 0
        self.nominalFreq: float = 0.0
        self.meatech: int = 0
        self.nphase: int = 0
        self.it2p: int = 0
        self.it2p2: int = 0
        self.samplingFreq: float = 0.0
        self.samplesPerPeriod: int = 0
        self.samplesPerWindow: int = 0
        self.windowLength: float = 0.0
        self.rateLim: float = 0.0
        self.clockPeriod: float = 0.0
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iDeltaU: int | None = None
        self.iAstabint: int | None = None
        self.iValues: int | None = None
        self.i_interOutput: int | None = None
        self.samplesForUpdate: int | None = None
        self.Unom: float | None = None
        self.Ksogi: float | None = None
        self.Gfll: float | None = None
        self.gnrl_modif: int | None = None
