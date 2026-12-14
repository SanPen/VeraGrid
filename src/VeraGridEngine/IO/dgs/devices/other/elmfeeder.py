# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmFeeder(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "obj_id",
        "iorient",
        "i_scale",
        "Iset",
        "icolor",
        "outserv",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "obj_bus",
        "ipfdir",
        "irVolt",
        "ilVolt",
        "scalePhaseWise",
        "preDefIniSc",
        "i_scalepf",
        "pf_recapset",
        "pf_recapsetr",
        "pf_recapsets",
        "pf_recapsett",
        "operRadial",
        "ctrlType",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "dpl6",
        "dpl7",
        "dpl8",
        "dpl9",
        "dpl10",
        "maxVrise",
        "maxVdrop",
        "GPSlat",
        "GPSlon",
        "Isetr",
        "Isets",
        "Isett",
        "Pset",
        "Psetr",
        "Psets",
        "Psett",
        "Sset",
        "Ssetr",
        "Ssets",
        "Ssett",
        "scale0",
        "scale10r",
        "scale10s",
        "scale10t",
        "scaleini",
        "scale1rini",
        "scale1sini",
        "scale1tini",
        "scalephiini",
        "scale2rini",
        "scale2sini",
        "scale2tini",
        "Qset",
        "Qsetr",
        "Qsets",
        "Qsett",
        "cosphiset",
        "cosphisetr",
        "cosphisets",
        "cosphisett",
        "gnrl_modif",
        "appr_modif",
        "root_id",
    )
    element_type = 'ElmFeeder'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('obj_id', 'p', 'DGS field obj_id (p)', py_name='obj_id'),
        DgsProperty('iorient', 'i', 'DGS field iorient (i)', py_name='iorient'),
        DgsProperty('i_scale', 'i', 'DGS field i_scale (i)', py_name='i_scale'),
        DgsProperty('Iset', 'r', 'DGS field Iset (r)', py_name='Iset'),
        DgsProperty('icolor', 'i', 'DGS field icolor (i)', py_name='icolor'),
        DgsProperty('outserv', 'i', 'DGS field outserv (i)', py_name='outserv'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmFeeder field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmFeeder field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmFeeder field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmFeeder field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmFeeder field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmFeeder field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmFeeder field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("obj_bus", "i", "Stored ElmFeeder field obj_bus", py_name="obj_bus", optional=True),
        DgsExactOptionalProperty("ipfdir", "i", "Stored ElmFeeder field ipfdir", py_name="ipfdir", optional=True),
        DgsExactOptionalProperty("irVolt", "i", "Stored ElmFeeder field irVolt", py_name="irVolt", optional=True),
        DgsExactOptionalProperty("ilVolt", "i", "Stored ElmFeeder field ilVolt", py_name="ilVolt", optional=True),
        DgsExactOptionalProperty("scalePhaseWise", "i", "Stored ElmFeeder field scalePhaseWise", py_name="scalePhaseWise", optional=True),
        DgsExactOptionalProperty("preDefIniSc", "i", "Stored ElmFeeder field preDefIniSc", py_name="preDefIniSc", optional=True),
        DgsExactOptionalProperty("i_scalepf", "i", "Stored ElmFeeder field i_scalepf", py_name="i_scalepf", optional=True),
        DgsExactOptionalProperty("pf_recapset", "i", "Stored ElmFeeder field pf_recapset", py_name="pf_recapset", optional=True),
        DgsExactOptionalProperty("pf_recapsetr", "i", "Stored ElmFeeder field pf_recapsetr", py_name="pf_recapsetr", optional=True),
        DgsExactOptionalProperty("pf_recapsets", "i", "Stored ElmFeeder field pf_recapsets", py_name="pf_recapsets", optional=True),
        DgsExactOptionalProperty("pf_recapsett", "i", "Stored ElmFeeder field pf_recapsett", py_name="pf_recapsett", optional=True),
        DgsExactOptionalProperty("operRadial", "i", "Stored ElmFeeder field operRadial", py_name="operRadial", optional=True),
        DgsExactOptionalProperty("ctrlType", "i", "Stored ElmFeeder field ctrlType", py_name="ctrlType", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmFeeder field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmFeeder field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmFeeder field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmFeeder field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmFeeder field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("dpl6", "r", "Stored ElmFeeder field dpl6", py_name="dpl6", optional=True),
        DgsExactOptionalProperty("dpl7", "r", "Stored ElmFeeder field dpl7", py_name="dpl7", optional=True),
        DgsExactOptionalProperty("dpl8", "r", "Stored ElmFeeder field dpl8", py_name="dpl8", optional=True),
        DgsExactOptionalProperty("dpl9", "r", "Stored ElmFeeder field dpl9", py_name="dpl9", optional=True),
        DgsExactOptionalProperty("dpl10", "r", "Stored ElmFeeder field dpl10", py_name="dpl10", optional=True),
        DgsExactOptionalProperty("maxVrise", "r", "Stored ElmFeeder field maxVrise", py_name="maxVrise", optional=True),
        DgsExactOptionalProperty("maxVdrop", "r", "Stored ElmFeeder field maxVdrop", py_name="maxVdrop", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmFeeder field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmFeeder field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("Isetr", "r", "Stored ElmFeeder field Isetr", py_name="Isetr", optional=True),
        DgsExactOptionalProperty("Isets", "r", "Stored ElmFeeder field Isets", py_name="Isets", optional=True),
        DgsExactOptionalProperty("Isett", "r", "Stored ElmFeeder field Isett", py_name="Isett", optional=True),
        DgsExactOptionalProperty("Pset", "r", "Stored ElmFeeder field Pset", py_name="Pset", optional=True),
        DgsExactOptionalProperty("Psetr", "r", "Stored ElmFeeder field Psetr", py_name="Psetr", optional=True),
        DgsExactOptionalProperty("Psets", "r", "Stored ElmFeeder field Psets", py_name="Psets", optional=True),
        DgsExactOptionalProperty("Psett", "r", "Stored ElmFeeder field Psett", py_name="Psett", optional=True),
        DgsExactOptionalProperty("Sset", "r", "Stored ElmFeeder field Sset", py_name="Sset", optional=True),
        DgsExactOptionalProperty("Ssetr", "r", "Stored ElmFeeder field Ssetr", py_name="Ssetr", optional=True),
        DgsExactOptionalProperty("Ssets", "r", "Stored ElmFeeder field Ssets", py_name="Ssets", optional=True),
        DgsExactOptionalProperty("Ssett", "r", "Stored ElmFeeder field Ssett", py_name="Ssett", optional=True),
        DgsExactOptionalProperty("scale0", "r", "Stored ElmFeeder field scale0", py_name="scale0", optional=True),
        DgsExactOptionalProperty("scale10r", "r", "Stored ElmFeeder field scale10r", py_name="scale10r", optional=True),
        DgsExactOptionalProperty("scale10s", "r", "Stored ElmFeeder field scale10s", py_name="scale10s", optional=True),
        DgsExactOptionalProperty("scale10t", "r", "Stored ElmFeeder field scale10t", py_name="scale10t", optional=True),
        DgsExactOptionalProperty("scaleini", "r", "Stored ElmFeeder field scaleini", py_name="scaleini", optional=True),
        DgsExactOptionalProperty("scale1rini", "r", "Stored ElmFeeder field scale1rini", py_name="scale1rini", optional=True),
        DgsExactOptionalProperty("scale1sini", "r", "Stored ElmFeeder field scale1sini", py_name="scale1sini", optional=True),
        DgsExactOptionalProperty("scale1tini", "r", "Stored ElmFeeder field scale1tini", py_name="scale1tini", optional=True),
        DgsExactOptionalProperty("scalephiini", "r", "Stored ElmFeeder field scalephiini", py_name="scalephiini", optional=True),
        DgsExactOptionalProperty("scale2rini", "r", "Stored ElmFeeder field scale2rini", py_name="scale2rini", optional=True),
        DgsExactOptionalProperty("scale2sini", "r", "Stored ElmFeeder field scale2sini", py_name="scale2sini", optional=True),
        DgsExactOptionalProperty("scale2tini", "r", "Stored ElmFeeder field scale2tini", py_name="scale2tini", optional=True),
        DgsExactOptionalProperty("Qset", "r", "Stored ElmFeeder field Qset", py_name="Qset", optional=True),
        DgsExactOptionalProperty("Qsetr", "r", "Stored ElmFeeder field Qsetr", py_name="Qsetr", optional=True),
        DgsExactOptionalProperty("Qsets", "r", "Stored ElmFeeder field Qsets", py_name="Qsets", optional=True),
        DgsExactOptionalProperty("Qsett", "r", "Stored ElmFeeder field Qsett", py_name="Qsett", optional=True),
        DgsExactOptionalProperty("cosphiset", "r", "Stored ElmFeeder field cosphiset", py_name="cosphiset", optional=True),
        DgsExactOptionalProperty("cosphisetr", "r", "Stored ElmFeeder field cosphisetr", py_name="cosphisetr", optional=True),
        DgsExactOptionalProperty("cosphisets", "r", "Stored ElmFeeder field cosphisets", py_name="cosphisets", optional=True),
        DgsExactOptionalProperty("cosphisett", "r", "Stored ElmFeeder field cosphisett", py_name="cosphisett", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmFeeder field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmFeeder field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmFeeder reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.obj_id: str = ""
        self.iorient: int = 0
        self.i_scale: int = 0
        self.Iset: float = 0.0
        self.icolor: int = 0
        self.outserv: int = 0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.obj_bus: int | None = None
        self.ipfdir: int | None = None
        self.irVolt: int | None = None
        self.ilVolt: int | None = None
        self.scalePhaseWise: int | None = None
        self.preDefIniSc: int | None = None
        self.i_scalepf: int | None = None
        self.pf_recapset: int | None = None
        self.pf_recapsetr: int | None = None
        self.pf_recapsets: int | None = None
        self.pf_recapsett: int | None = None
        self.operRadial: int | None = None
        self.ctrlType: int | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.dpl6: float | None = None
        self.dpl7: float | None = None
        self.dpl8: float | None = None
        self.dpl9: float | None = None
        self.dpl10: float | None = None
        self.maxVrise: float | None = None
        self.maxVdrop: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.Isetr: float | None = None
        self.Isets: float | None = None
        self.Isett: float | None = None
        self.Pset: float | None = None
        self.Psetr: float | None = None
        self.Psets: float | None = None
        self.Psett: float | None = None
        self.Sset: float | None = None
        self.Ssetr: float | None = None
        self.Ssets: float | None = None
        self.Ssett: float | None = None
        self.scale0: float | None = None
        self.scale10r: float | None = None
        self.scale10s: float | None = None
        self.scale10t: float | None = None
        self.scaleini: float | None = None
        self.scale1rini: float | None = None
        self.scale1sini: float | None = None
        self.scale1tini: float | None = None
        self.scalephiini: float | None = None
        self.scale2rini: float | None = None
        self.scale2sini: float | None = None
        self.scale2tini: float | None = None
        self.Qset: float | None = None
        self.Qsetr: float | None = None
        self.Qsets: float | None = None
        self.Qsett: float | None = None
        self.cosphiset: float | None = None
        self.cosphisetr: float | None = None
        self.cosphisets: float | None = None
        self.cosphisett: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
