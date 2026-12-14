# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class StaPqmea(DGSElement):
    """Represent one native active/reactive-power measurement object."""

    __slots__ = ("root_id",
        "ID", "OP", "loc_name", "fold_id", "chr_name", "pcubic",
        "outserv", "i_mode", "i_orient", "Snom", "nominalFreq",
        "nphase", "it2p", "samplingFreq", "samplesPerPeriod",
        "samplesPerWindow", "windowLength", "rateLim", "clockPeriod",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "iAstabint",
        "iFreq",
        "iValues",
        "i_interOutput",
        "samplesForUpdate",
        "Ksogi",
        "Gfll",
        "gnrl_modif",
    )

    element_type = "StaPqmea"
    properties_list = [
        DgsProperty("root_id", "p", "Source object", py_name="root_id", optional=True),
        DgsProperty("FID", "a:40", "Unique identifier", py_name="ID"),
        DgsProperty("OP", "a:1", "DGS operation marker", py_name="OP"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Owning object", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Short display name", py_name="chr_name"),
        DgsProperty("pcubic", "p", "Measured cubicle", py_name="pcubic"),
        DgsProperty("outserv", "i", "Out-of-service flag", py_name="outserv"),
        DgsProperty("i_mode", "i", "Power measurement mode", py_name="i_mode"),
        DgsProperty("i_orient", "i", "Measured-power orientation", py_name="i_orient"),
        DgsProperty("Snom", "r", "Nominal apparent power", py_name="Snom"),
        DgsProperty("nominalFreq", "r", "Nominal frequency", py_name="nominalFreq"),
        DgsProperty("nphase", "i", "Number of measured phases", py_name="nphase"),
        DgsProperty("it2p", "i", "Phase selector", py_name="it2p"),
        DgsProperty("samplingFreq", "r", "Sampling frequency", py_name="samplingFreq"),
        DgsProperty("samplesPerPeriod", "i", "Samples per period", py_name="samplesPerPeriod"),
        DgsProperty("samplesPerWindow", "i", "Samples per window", py_name="samplesPerWindow"),
        DgsProperty("windowLength", "r", "Window length", py_name="windowLength"),
        DgsProperty("rateLim", "r", "Output rate limit", py_name="rateLim"),
        DgsProperty("clockPeriod", "r", "Measurement clock period", py_name="clockPeriod"),
        DgsExactOptionalProperty("for_name", "a:100", "Stored StaPqmea field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored StaPqmea field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored StaPqmea field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored StaPqmea field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored StaPqmea field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iFreq", "i", "Stored StaPqmea field iFreq", py_name="iFreq", optional=True),
        DgsExactOptionalProperty("iValues", "i", "Stored StaPqmea field iValues", py_name="iValues", optional=True),
        DgsExactOptionalProperty("i_interOutput", "i", "Stored StaPqmea field i_interOutput", py_name="i_interOutput", optional=True),
        DgsExactOptionalProperty("samplesForUpdate", "i", "Stored StaPqmea field samplesForUpdate", py_name="samplesForUpdate", optional=True),
        DgsExactOptionalProperty("Ksogi", "r", "Stored StaPqmea field Ksogi", py_name="Ksogi", optional=True),
        DgsExactOptionalProperty("Gfll", "r", "Stored StaPqmea field Gfll", py_name="Gfll", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored StaPqmea field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize one empty typed power-measurement row.

        :return: None.
        """
        self.root_id: str | None = None
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.pcubic: str = ""
        self.outserv: int = 0
        self.i_mode: int = 0
        self.i_orient: int = 0
        self.Snom: float = 0.0
        self.nominalFreq: float = 0.0
        self.nphase: int = 0
        self.it2p: int = 0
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
        self.iAstabint: int | None = None
        self.iFreq: int | None = None
        self.iValues: int | None = None
        self.i_interOutput: int | None = None
        self.samplesForUpdate: int | None = None
        self.Ksogi: float | None = None
        self.Gfll: float | None = None
        self.gnrl_modif: int | None = None
