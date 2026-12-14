# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFdetsie(DGSElement):
    """PowerFactory TypFdetsie protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'rIeg', 'rUe', 'rUeiso', 'rEstabfac', 'rIegg', 'rIphgg', 'rIphg', 'rUpheIg', 'rUpheIgg', 'rUphphIg', 'rUphphIgg', 'rIphig', 'rUpheIgphi', 'rUphphIgphi', 'rphig', 'rphis', 'rIphmin', 'rXpA', 'rXmA', 'rRA1', 'rRA2', 'rRA1E', 'rRA2E', 'rPHIA', 'rPHIAE', 'rIphggd', 'iSchemeStatus', 'iprodno', 'model', 'ioverc', 'iundimp', 'iimped', 'iundimpphi', 'NegSeqThr', 'Ts', 'Tr', 'KrI', 'KrRX', 'KrU', 'Kre', 'KLD', 'Adt', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "TypFdetsie"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("rIeg", "a:80", "rIeg", py_name="rIeg"),
        DgsProperty("rUe", "a:80", "rUe", py_name="rUe"),
        DgsProperty("rUeiso", "a:80", "rUeiso", py_name="rUeiso"),
        DgsProperty("rEstabfac", "a:80", "rEstabfac", py_name="rEstabfac"),
        DgsProperty("rIegg", "a:80", "rIegg", py_name="rIegg"),
        DgsProperty("rIphgg", "a:80", "rIphgg", py_name="rIphgg"),
        DgsProperty("rIphg", "a:80", "rIphg", py_name="rIphg"),
        DgsProperty("rUpheIg", "a:80", "rUpheIg", py_name="rUpheIg"),
        DgsProperty("rUpheIgg", "a:80", "rUpheIgg", py_name="rUpheIgg"),
        DgsProperty("rUphphIg", "a:80", "rUphphIg", py_name="rUphphIg"),
        DgsProperty("rUphphIgg", "a:80", "rUphphIgg", py_name="rUphphIgg"),
        DgsProperty("rIphig", "a:80", "rIphig", py_name="rIphig"),
        DgsProperty("rUpheIgphi", "a:80", "rUpheIgphi", py_name="rUpheIgphi"),
        DgsProperty("rUphphIgphi", "a:80", "rUphphIgphi", py_name="rUphphIgphi"),
        DgsProperty("rphig", "a:80", "rphig", py_name="rphig"),
        DgsProperty("rphis", "a:80", "rphis", py_name="rphis"),
        DgsProperty("rIphmin", "a:80", "rIphmin", py_name="rIphmin"),
        DgsProperty("rXpA", "a:80", "rXpA", py_name="rXpA"),
        DgsProperty("rXmA", "a:80", "rXmA", py_name="rXmA"),
        DgsProperty("rRA1", "a:80", "rRA1", py_name="rRA1"),
        DgsProperty("rRA2", "a:80", "rRA2", py_name="rRA2"),
        DgsProperty("rRA1E", "a:80", "rRA1E", py_name="rRA1E"),
        DgsProperty("rRA2E", "a:80", "rRA2E", py_name="rRA2E"),
        DgsProperty("rPHIA", "a:80", "rPHIA", py_name="rPHIA"),
        DgsProperty("rPHIAE", "a:80", "rPHIAE", py_name="rPHIAE"),
        DgsProperty("rIphggd", "a:80", "rIphggd", py_name="rIphggd"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iprodno", "i", "iprodno", py_name="iprodno"),
        DgsProperty("model", "i", "model", py_name="model"),
        DgsProperty("ioverc", "i", "ioverc", py_name="ioverc"),
        DgsProperty("iundimp", "i", "iundimp", py_name="iundimp"),
        DgsProperty("iimped", "i", "iimped", py_name="iimped"),
        DgsProperty("iundimpphi", "i", "iundimpphi", py_name="iundimpphi"),
        DgsProperty("NegSeqThr", "r", "NegSeqThr", py_name="NegSeqThr"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("KrI", "r", "KrI", py_name="KrI"),
        DgsProperty("KrRX", "r", "KrRX", py_name="KrRX"),
        DgsProperty("KrU", "r", "KrU", py_name="KrU"),
        DgsProperty("Kre", "r", "Kre", py_name="Kre"),
        DgsProperty("KLD", "r", "KLD", py_name="KLD"),
        DgsProperty("Adt", "r", "Adt", py_name="Adt"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize TypFdetsie fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.rIeg: str = ""
        self.rUe: str = ""
        self.rUeiso: str = ""
        self.rEstabfac: str = ""
        self.rIegg: str = ""
        self.rIphgg: str = ""
        self.rIphg: str = ""
        self.rUpheIg: str = ""
        self.rUpheIgg: str = ""
        self.rUphphIg: str = ""
        self.rUphphIgg: str = ""
        self.rIphig: str = ""
        self.rUpheIgphi: str = ""
        self.rUphphIgphi: str = ""
        self.rphig: str = ""
        self.rphis: str = ""
        self.rIphmin: str = ""
        self.rXpA: str = ""
        self.rXmA: str = ""
        self.rRA1: str = ""
        self.rRA2: str = ""
        self.rRA1E: str = ""
        self.rRA2E: str = ""
        self.rPHIA: str = ""
        self.rPHIAE: str = ""
        self.rIphggd: str = ""
        self.iSchemeStatus: int = 0
        self.iprodno: int = 0
        self.model: int = 0
        self.ioverc: int = 0
        self.iundimp: int = 0
        self.iimped: int = 0
        self.iundimpphi: int = 0
        self.NegSeqThr: float = 0.0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.KrI: float = 0.0
        self.KrRX: float = 0.0
        self.KrU: float = 0.0
        self.Kre: float = 0.0
        self.KLD: float = 0.0
        self.Adt: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
