# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmZpu(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "for_name",
        "fold_id",
        "Sn",
        "ratfac",
        "r_pu",
        "x_pu",
        "r0_pu", "x0_pu", "r2_pu", "x2_pu", "iz2eqz1", "iequalz",
        "outserv",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iZoneBus",
        "iAreaBus",
        "nphases",
        "iCapParallel",
        "iZshc",
        "iy2eqy1",
        "iy2eqy1s",
        "iztreqz",
        "iFreZ",
        "nphshift",
        "constr",
        "appr_status",
        "r_pu_ji",
        "x_pu_ji",
        "r0_pu_ji",
        "x0_pu_ji",
        "r2_pu_ji",
        "x2_pu_ji",
        "rs_pu",
        "xs_pu",
        "rs_pu_ji",
        "xs_pu_ji",
        "rstr_pu",
        "xstr_pu",
        "rstr_pu_ji",
        "xstr_pu_ji",
        "r0s_pu",
        "x0s_pu",
        "r0s_pu_ji",
        "x0s_pu_ji",
        "r2s_pu",
        "x2s_pu",
        "r2s_pu_ji",
        "x2s_pu_ji",
        "gi_pu",
        "bi_pu",
        "gj_pu",
        "bj_pu",
        "gi0_pu",
        "bi0_pu",
        "gj0_pu",
        "bj0_pu",
        "gi2_pu",
        "bi2_pu",
        "gj2_pu",
        "bj2_pu",
        "gis_pu",
        "bis_pu",
        "gjs_pu",
        "bjs_pu",
        "gi0s_pu",
        "bi0s_pu",
        "gj0s_pu",
        "bj0s_pu",
        "gi2s_pu",
        "bi2s_pu",
        "gj2s_pu",
        "bj2s_pu",
        "GPSlat",
        "GPSlon",
        "uratio",
        "ag",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bus1",
        "bus2",
        "doc_id",
        "pOwner",
        "pOperator",
    )
    element_type = 'ElmZpu'
    properties_list = [
        DgsProperty('FID', 'a:40', 'DGS field FID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS field OP (a:1)', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign Key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),

        DgsProperty('Sn', 'r', 'Rated Power in MVA', py_name='Sn'),
        DgsProperty('ratfac', 'r', 'Rating Factor', py_name='ratfac'),
        DgsProperty('r_pu', 'r', 'Positive-Sequence Impedance i-j: Real Part in p.u.',
                    py_name='r_pu'),
        DgsProperty('x_pu', 'r', 'Positive-Sequence Impedance i-j: Imaginary Part in p.u.',
                    py_name='x_pu'),
        DgsProperty('r0_pu', 'r', 'Zero-sequence resistance in p.u.', py_name='r0_pu', optional=True),
        DgsProperty('x0_pu', 'r', 'Zero-sequence reactance in p.u.', py_name='x0_pu', optional=True),
        DgsProperty('r2_pu', 'r', 'Negative-sequence resistance in p.u.', py_name='r2_pu', optional=True),
        DgsProperty('x2_pu', 'r', 'Negative-sequence reactance in p.u.', py_name='x2_pu', optional=True),
        DgsProperty('iz2eqz1', 'i', 'Negative-sequence impedance equals positive sequence',
                    py_name='iz2eqz1', optional=True),
        DgsProperty('iequalz', 'i', 'Equal forward and reverse series impedances',
                    py_name='iequalz', optional=True),

        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmZpu field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmZpu field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmZpu field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmZpu field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmZpu field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmZpu field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmZpu field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmZpu field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmZpu field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmZpu field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("nphases", "i", "Stored ElmZpu field nphases", py_name="nphases", optional=True),
        DgsExactOptionalProperty("iCapParallel", "i", "Stored ElmZpu field iCapParallel", py_name="iCapParallel", optional=True),
        DgsExactOptionalProperty("iZshc", "i", "Stored ElmZpu field iZshc", py_name="iZshc", optional=True),
        DgsExactOptionalProperty("iy2eqy1", "i", "Stored ElmZpu field iy2eqy1", py_name="iy2eqy1", optional=True),
        DgsExactOptionalProperty("iy2eqy1s", "i", "Stored ElmZpu field iy2eqy1s", py_name="iy2eqy1s", optional=True),
        DgsExactOptionalProperty("iztreqz", "i", "Stored ElmZpu field iztreqz", py_name="iztreqz", optional=True),
        DgsExactOptionalProperty("iFreZ", "i", "Stored ElmZpu field iFreZ", py_name="iFreZ", optional=True),
        DgsExactOptionalProperty("nphshift", "i", "Stored ElmZpu field nphshift", py_name="nphshift", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmZpu field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmZpu field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("r_pu_ji", "r", "Stored ElmZpu field r_pu_ji", py_name="r_pu_ji", optional=True),
        DgsExactOptionalProperty("x_pu_ji", "r", "Stored ElmZpu field x_pu_ji", py_name="x_pu_ji", optional=True),
        DgsExactOptionalProperty("r0_pu_ji", "r", "Stored ElmZpu field r0_pu_ji", py_name="r0_pu_ji", optional=True),
        DgsExactOptionalProperty("x0_pu_ji", "r", "Stored ElmZpu field x0_pu_ji", py_name="x0_pu_ji", optional=True),
        DgsExactOptionalProperty("r2_pu_ji", "r", "Stored ElmZpu field r2_pu_ji", py_name="r2_pu_ji", optional=True),
        DgsExactOptionalProperty("x2_pu_ji", "r", "Stored ElmZpu field x2_pu_ji", py_name="x2_pu_ji", optional=True),
        DgsExactOptionalProperty("rs_pu", "r", "Stored ElmZpu field rs_pu", py_name="rs_pu", optional=True),
        DgsExactOptionalProperty("xs_pu", "r", "Stored ElmZpu field xs_pu", py_name="xs_pu", optional=True),
        DgsExactOptionalProperty("rs_pu_ji", "r", "Stored ElmZpu field rs_pu_ji", py_name="rs_pu_ji", optional=True),
        DgsExactOptionalProperty("xs_pu_ji", "r", "Stored ElmZpu field xs_pu_ji", py_name="xs_pu_ji", optional=True),
        DgsExactOptionalProperty("rstr_pu", "r", "Stored ElmZpu field rstr_pu", py_name="rstr_pu", optional=True),
        DgsExactOptionalProperty("xstr_pu", "r", "Stored ElmZpu field xstr_pu", py_name="xstr_pu", optional=True),
        DgsExactOptionalProperty("rstr_pu_ji", "r", "Stored ElmZpu field rstr_pu_ji", py_name="rstr_pu_ji", optional=True),
        DgsExactOptionalProperty("xstr_pu_ji", "r", "Stored ElmZpu field xstr_pu_ji", py_name="xstr_pu_ji", optional=True),
        DgsExactOptionalProperty("r0s_pu", "r", "Stored ElmZpu field r0s_pu", py_name="r0s_pu", optional=True),
        DgsExactOptionalProperty("x0s_pu", "r", "Stored ElmZpu field x0s_pu", py_name="x0s_pu", optional=True),
        DgsExactOptionalProperty("r0s_pu_ji", "r", "Stored ElmZpu field r0s_pu_ji", py_name="r0s_pu_ji", optional=True),
        DgsExactOptionalProperty("x0s_pu_ji", "r", "Stored ElmZpu field x0s_pu_ji", py_name="x0s_pu_ji", optional=True),
        DgsExactOptionalProperty("r2s_pu", "r", "Stored ElmZpu field r2s_pu", py_name="r2s_pu", optional=True),
        DgsExactOptionalProperty("x2s_pu", "r", "Stored ElmZpu field x2s_pu", py_name="x2s_pu", optional=True),
        DgsExactOptionalProperty("r2s_pu_ji", "r", "Stored ElmZpu field r2s_pu_ji", py_name="r2s_pu_ji", optional=True),
        DgsExactOptionalProperty("x2s_pu_ji", "r", "Stored ElmZpu field x2s_pu_ji", py_name="x2s_pu_ji", optional=True),
        DgsExactOptionalProperty("gi_pu", "r", "Stored ElmZpu field gi_pu", py_name="gi_pu", optional=True),
        DgsExactOptionalProperty("bi_pu", "r", "Stored ElmZpu field bi_pu", py_name="bi_pu", optional=True),
        DgsExactOptionalProperty("gj_pu", "r", "Stored ElmZpu field gj_pu", py_name="gj_pu", optional=True),
        DgsExactOptionalProperty("bj_pu", "r", "Stored ElmZpu field bj_pu", py_name="bj_pu", optional=True),
        DgsExactOptionalProperty("gi0_pu", "r", "Stored ElmZpu field gi0_pu", py_name="gi0_pu", optional=True),
        DgsExactOptionalProperty("bi0_pu", "r", "Stored ElmZpu field bi0_pu", py_name="bi0_pu", optional=True),
        DgsExactOptionalProperty("gj0_pu", "r", "Stored ElmZpu field gj0_pu", py_name="gj0_pu", optional=True),
        DgsExactOptionalProperty("bj0_pu", "r", "Stored ElmZpu field bj0_pu", py_name="bj0_pu", optional=True),
        DgsExactOptionalProperty("gi2_pu", "r", "Stored ElmZpu field gi2_pu", py_name="gi2_pu", optional=True),
        DgsExactOptionalProperty("bi2_pu", "r", "Stored ElmZpu field bi2_pu", py_name="bi2_pu", optional=True),
        DgsExactOptionalProperty("gj2_pu", "r", "Stored ElmZpu field gj2_pu", py_name="gj2_pu", optional=True),
        DgsExactOptionalProperty("bj2_pu", "r", "Stored ElmZpu field bj2_pu", py_name="bj2_pu", optional=True),
        DgsExactOptionalProperty("gis_pu", "r", "Stored ElmZpu field gis_pu", py_name="gis_pu", optional=True),
        DgsExactOptionalProperty("bis_pu", "r", "Stored ElmZpu field bis_pu", py_name="bis_pu", optional=True),
        DgsExactOptionalProperty("gjs_pu", "r", "Stored ElmZpu field gjs_pu", py_name="gjs_pu", optional=True),
        DgsExactOptionalProperty("bjs_pu", "r", "Stored ElmZpu field bjs_pu", py_name="bjs_pu", optional=True),
        DgsExactOptionalProperty("gi0s_pu", "r", "Stored ElmZpu field gi0s_pu", py_name="gi0s_pu", optional=True),
        DgsExactOptionalProperty("bi0s_pu", "r", "Stored ElmZpu field bi0s_pu", py_name="bi0s_pu", optional=True),
        DgsExactOptionalProperty("gj0s_pu", "r", "Stored ElmZpu field gj0s_pu", py_name="gj0s_pu", optional=True),
        DgsExactOptionalProperty("bj0s_pu", "r", "Stored ElmZpu field bj0s_pu", py_name="bj0s_pu", optional=True),
        DgsExactOptionalProperty("gi2s_pu", "r", "Stored ElmZpu field gi2s_pu", py_name="gi2s_pu", optional=True),
        DgsExactOptionalProperty("bi2s_pu", "r", "Stored ElmZpu field bi2s_pu", py_name="bi2s_pu", optional=True),
        DgsExactOptionalProperty("gj2s_pu", "r", "Stored ElmZpu field gj2s_pu", py_name="gj2s_pu", optional=True),
        DgsExactOptionalProperty("bj2s_pu", "r", "Stored ElmZpu field bj2s_pu", py_name="bj2s_pu", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmZpu field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmZpu field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("uratio", "r", "Stored ElmZpu field uratio", py_name="uratio", optional=True),
        DgsExactOptionalProperty("ag", "r", "Stored ElmZpu field ag", py_name="ag", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmZpu field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmZpu field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmZpu field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmZpu field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmZpu field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmZpu field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmZpu field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmZpu reference root_id", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Stored ElmZpu reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus2", "p", "Stored ElmZpu reference bus2", py_name="bus2", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmZpu reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmZpu reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmZpu reference pOperator", py_name="pOperator", optional=True),
    ]

    def __init__(self):
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""

        self.Sn: float = 0.0
        self.ratfac: float = 0.0
        self.r_pu: float = 0.0
        self.x_pu: float = 0.0
        self.r0_pu: float | None = None
        self.x0_pu: float | None = None
        self.r2_pu: float | None = None
        self.x2_pu: float | None = None
        self.iz2eqz1: int | None = None
        self.iequalz: int | None = None

        self.outserv: int = 0
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.nphases: int | None = None
        self.iCapParallel: int | None = None
        self.iZshc: int | None = None
        self.iy2eqy1: int | None = None
        self.iy2eqy1s: int | None = None
        self.iztreqz: int | None = None
        self.iFreZ: int | None = None
        self.nphshift: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.r_pu_ji: float | None = None
        self.x_pu_ji: float | None = None
        self.r0_pu_ji: float | None = None
        self.x0_pu_ji: float | None = None
        self.r2_pu_ji: float | None = None
        self.x2_pu_ji: float | None = None
        self.rs_pu: float | None = None
        self.xs_pu: float | None = None
        self.rs_pu_ji: float | None = None
        self.xs_pu_ji: float | None = None
        self.rstr_pu: float | None = None
        self.xstr_pu: float | None = None
        self.rstr_pu_ji: float | None = None
        self.xstr_pu_ji: float | None = None
        self.r0s_pu: float | None = None
        self.x0s_pu: float | None = None
        self.r0s_pu_ji: float | None = None
        self.x0s_pu_ji: float | None = None
        self.r2s_pu: float | None = None
        self.x2s_pu: float | None = None
        self.r2s_pu_ji: float | None = None
        self.x2s_pu_ji: float | None = None
        self.gi_pu: float | None = None
        self.bi_pu: float | None = None
        self.gj_pu: float | None = None
        self.bj_pu: float | None = None
        self.gi0_pu: float | None = None
        self.bi0_pu: float | None = None
        self.gj0_pu: float | None = None
        self.bj0_pu: float | None = None
        self.gi2_pu: float | None = None
        self.bi2_pu: float | None = None
        self.gj2_pu: float | None = None
        self.bj2_pu: float | None = None
        self.gis_pu: float | None = None
        self.bis_pu: float | None = None
        self.gjs_pu: float | None = None
        self.bjs_pu: float | None = None
        self.gi0s_pu: float | None = None
        self.bi0s_pu: float | None = None
        self.gj0s_pu: float | None = None
        self.bj0s_pu: float | None = None
        self.gi2s_pu: float | None = None
        self.bi2s_pu: float | None = None
        self.gj2s_pu: float | None = None
        self.bj2s_pu: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.uratio: float | None = None
        self.ag: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
