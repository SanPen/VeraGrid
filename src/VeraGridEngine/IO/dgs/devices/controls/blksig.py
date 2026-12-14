# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class BlkSig(DGSElement):
    __slots__ = ("root_id",
        "fold_id",
        "ID",
        "OP",
        "inodfrom",
        "loc_name",
        "iconfrom",
        "inodto",
        "iconto",
        "pnodfrom",
        "pnodto",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "indep",
        "ldf_sym",
        "ldf_rst",
        "shc_sym",
        "shc_rst",
        "shcf_sym",
        "shcf_rst",
        "rms_sym",
        "rms_rst",
        "emt_rst",
        "gnrl_modif",
    )
    element_type = 'BlkSig'
    properties_list = [
        DgsProperty("root_id", "p", "Source object", py_name="root_id", optional=True),
        DgsProperty("fold_id", "p", "Owning graphical definition", py_name="fold_id", optional=True),
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('inodfrom', 'i', 'DGS field inodfrom (i)', py_name='inodfrom'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a:80)', py_name='loc_name'),
        DgsProperty('iconfrom', 'i', 'DGS field iconfrom (i)', py_name='iconfrom'),
        DgsProperty('inodto', 'i', 'DGS field inodto (i)', py_name='inodto'),
        DgsProperty('iconto', 'i', 'DGS field iconto (i)', py_name='iconto'),
        DgsProperty('pnodfrom', 'p', 'DGS field pnodfrom (p)', py_name='pnodfrom'),
        DgsProperty('pnodto', 'p', 'DGS field pnodto (p)', py_name='pnodto'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkSig field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkSig field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkSig field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkSig field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkSig field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("indep", "i", "Stored BlkSig field indep", py_name="indep", optional=True),
        DgsExactOptionalProperty("ldf_sym", "i", "Stored BlkSig field ldf_sym", py_name="ldf_sym", optional=True),
        DgsExactOptionalProperty("ldf_rst", "i", "Stored BlkSig field ldf_rst", py_name="ldf_rst", optional=True),
        DgsExactOptionalProperty("shc_sym", "i", "Stored BlkSig field shc_sym", py_name="shc_sym", optional=True),
        DgsExactOptionalProperty("shc_rst", "i", "Stored BlkSig field shc_rst", py_name="shc_rst", optional=True),
        DgsExactOptionalProperty("shcf_sym", "i", "Stored BlkSig field shcf_sym", py_name="shcf_sym", optional=True),
        DgsExactOptionalProperty("shcf_rst", "i", "Stored BlkSig field shcf_rst", py_name="shcf_rst", optional=True),
        DgsExactOptionalProperty("rms_sym", "i", "Stored BlkSig field rms_sym", py_name="rms_sym", optional=True),
        DgsExactOptionalProperty("rms_rst", "i", "Stored BlkSig field rms_rst", py_name="rms_rst", optional=True),
        DgsExactOptionalProperty("emt_rst", "i", "Stored BlkSig field emt_rst", py_name="emt_rst", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkSig field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.root_id: str | None = None
        self.fold_id: str | None = None
        self.ID: str = ''
        self.OP: str = ''
        self.inodfrom: int = 0
        self.loc_name: str = ''
        self.iconfrom: int = 0
        self.inodto: int = 0
        self.iconto: int = 0
        self.pnodfrom: str = ''
        self.pnodto: str = ''
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.indep: int | None = None
        self.ldf_sym: int | None = None
        self.ldf_rst: int | None = None
        self.shc_sym: int | None = None
        self.shc_rst: int | None = None
        self.shcf_sym: int | None = None
        self.shcf_rst: int | None = None
        self.rms_sym: int | None = None
        self.rms_rst: int | None = None
        self.emt_rst: int | None = None
        self.gnrl_modif: int | None = None
