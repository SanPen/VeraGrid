# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class BlkSum(DGSElement):
    __slots__ = (
        "fold_id",
        "ID",
        "OP",
        "loc_name",
        "iInput0",
        "iInput0_act",
        "iInput1",
        "iInput1_act",
        "iInput3",
        "iInput3_act",
        "iInput2",
        "iInput2_act",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sInput0",
        "sInput1",
        "sInput2",
        "sInput3",
        "sNum0",
        "sNum1",
        "sNum2",
        "sNum3",
        "iSchemeStatus",
        "gnrl_modif",
    )
    element_type = 'BlkSum'
    properties_list = [
        DgsProperty("fold_id", "p", "Owning graphical definition", py_name="fold_id", optional=True),
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('iInput0', 'i', 'DGS field iInput0 (i)', py_name='iInput0'),
        DgsProperty('iInput0:act', 'i', 'DGS field iInput0:act (i)', py_name='iInput0_act', optional=True),
        DgsProperty('iInput1', 'i', 'DGS field iInput1 (i)', py_name='iInput1'),
        DgsProperty('iInput1:act', 'i', 'DGS field iInput1:act (i)', py_name='iInput1_act', optional=True),
        DgsProperty('iInput3', 'i', 'DGS field iInput3 (i)', py_name='iInput3'),
        DgsProperty('iInput3:act', 'i', 'DGS field iInput3:act (i)', py_name='iInput3_act', optional=True),
        DgsProperty('iInput2', 'i', 'DGS field iInput2 (i)', py_name='iInput2'),
        DgsProperty('iInput2:act', 'i', 'DGS field iInput2:act (i)', py_name='iInput2_act', optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkSum field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkSum field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkSum field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkSum field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sInput0", "a:4", "Stored BlkSum field sInput0", py_name="sInput0", optional=True),
        DgsExactOptionalProperty("sInput1", "a:4", "Stored BlkSum field sInput1", py_name="sInput1", optional=True),
        DgsExactOptionalProperty("sInput2", "a:4", "Stored BlkSum field sInput2", py_name="sInput2", optional=True),
        DgsExactOptionalProperty("sInput3", "a:4", "Stored BlkSum field sInput3", py_name="sInput3", optional=True),
        DgsExactOptionalProperty("sNum0", "a:4", "Stored BlkSum field sNum0", py_name="sNum0", optional=True),
        DgsExactOptionalProperty("sNum1", "a:4", "Stored BlkSum field sNum1", py_name="sNum1", optional=True),
        DgsExactOptionalProperty("sNum2", "a:4", "Stored BlkSum field sNum2", py_name="sNum2", optional=True),
        DgsExactOptionalProperty("sNum3", "a:4", "Stored BlkSum field sNum3", py_name="sNum3", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkSum field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkSum field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.fold_id: str | None = None
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.iInput0: int = 0
        self.iInput0_act: int | None = None
        self.iInput1: int = 0
        self.iInput1_act: int | None = None
        self.iInput3: int = 0
        self.iInput3_act: int | None = None
        self.iInput2: int = 0
        self.iInput2_act: int | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sInput0: str | None = None
        self.sInput1: str | None = None
        self.sInput2: str | None = None
        self.sInput3: str | None = None
        self.sNum0: str | None = None
        self.sNum1: str | None = None
        self.sNum2: str | None = None
        self.sNum3: str | None = None
        self.iSchemeStatus: int | None = None
        self.gnrl_modif: int | None = None
