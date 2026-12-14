# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmTerm(DGSElement):
    """

    *  FID: Unique identifier for DGS file
    *  OP: Operation (C=create, U=update, D=delete, M=merge, I=ignore)
    *  loc_name: Name
    *  fold_id: In Folder
    *  typ_id: Type in TypBar
    *  systype: System Type:AC:DC:AC/BI
    *  iUsage: Usage:Busbar:Junction Node:Internal Node
    *  uknom: Nominal Voltage: Line-Line in kV
    *  unknom: Nominal Voltage: Line-Ground in kV
    *  iminus: Nominal Voltage: DC-Polarity:positive (+):negative (-):neutral
    *  outserv: Out of Service
    *  GPSlat: Geographical Position: Latitude / Northing in deg
    *  GPSlon: Geographical Position: Longitude / Easting in deg
    *  vtarget: Voltage Control: Target Voltage in p.u.

    """
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "iUsage",
        "uknom",
        "chr_name",
        "outserv",
        "phtech",
        "nphase",
        "nneutral",
        "for_name",
        "systype",
        "unknom",
        "iminus",
        "GPSlat",
        "GPSlon",
        "vtarget",
        "m_u",
        "m_phiu",
        "cpArea",
        "cpZone",
        "pZone",
        "pArea",
        "pRating",
        "cpGrid",
        "cpSubstat",
        "cpSite",
        "bustp",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "Electrodes",
        "iSchemeStatus",
        "constr",
        "appr_status",
        "iperfect",
        "iOPFCvmax",
        "iOPFCvmin",
        "isSoftConstr",
        "isSoftConstrNonLin",
        "iTopoPrio",
        "vstep_change",
        "iPriority",
        "iBayEnd",
        "iEarth",
        "ivpriority",
        "iSection",
        "iAccessLoc",
        "iSubstatDef",
        "DcBoxType",
        "iBoxed",
        "vmax",
        "vmin",
        "vstep_n1",
        "vstep_n2",
        "vstep_bus",
        "dvmax",
        "dvmin",
        "scalingFacSoftConstrCost",
        "AccessTime",
        "LocAccTime",
        "CondGap",
        "Xfactor",
        "WorkDist",
        "BoxWidth",
        "BoxHeight",
        "BoxDepth",
        "arcLength",
        "nFactor",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "doc_id",
        "pOwner",
        "pOperator",
        "pStoch",
        "root_id",
        "desc",
        "cimRdfId",
    )
    element_type = 'ElmTerm'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypBar', py_name='typ_id'),
        DgsProperty('iUsage', 'i', 'Usage: Busbar:Junction Node:Internal Node', py_name='iUsage'),
        DgsProperty('uknom', 'r', 'Nominal Voltage Line-Line in kV', py_name='uknom'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('cpArea', 'p', 'Area in ElmArea', py_name='cpArea'),
        DgsProperty('cpZone', 'p', 'Zone in ElmZone', py_name='cpZone'),
        DgsProperty('pZone', 'p', 'Stored zone override', py_name='pZone', optional=True),
        DgsProperty('pArea', 'p', 'Stored area override', py_name='pArea', optional=True),
        DgsProperty('pRating', 'p', 'Thermal rating table', py_name='pRating', optional=True),
        DgsProperty('cpGrid', 'p', 'Owning network in ElmNet', py_name='cpGrid'),
        DgsProperty('cpSubstat', 'p', 'Owning substation in ElmSubstat', py_name='cpSubstat'),
        DgsProperty('cpSite', 'p', 'Owning site in ElmSite', py_name='cpSite'),
        DgsProperty('phtech', 'i', 'Phase Technology Code', py_name='phtech'),
        DgsProperty('nphase', 'i', 'Number of phases', py_name='nphase', optional=True),
        DgsProperty('nneutral', 'i', 'Number of neutral conductors', py_name='nneutral', optional=True),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('systype', 'i', 'System Type: AC:DC:AC/BI', py_name='systype'),
        DgsProperty('unknom', 'r', 'Nominal Voltage Line-Ground in kV', py_name='unknom', optional=True),
        DgsProperty('iminus', 'i', 'DC Polarity: Positive:Negative:Neutral', py_name='iminus'),
        DgsProperty('GPSlat', 'r', 'Latitude / Northing in deg', py_name='GPSlat'),
        DgsProperty('GPSlon', 'r', 'Longitude / Easting in deg', py_name='GPSlon'),
        DgsProperty('vtarget', 'r', 'Voltage Control Target in p.u.', py_name='vtarget'),
        DgsProperty('m:u', 'r', 'Measured Voltage Magnitude in p.u.', py_name='m_u'),
        DgsProperty('m:phiu', 'r', 'Measured Voltage Angle in deg', py_name='m_phiu'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmTerm field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmTerm field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmTerm field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmTerm field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmTerm field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("Electrodes", "a:8", "Stored ElmTerm field Electrodes", py_name="Electrodes", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmTerm field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmTerm field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmTerm field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iperfect", "i", "Stored ElmTerm field iperfect", py_name="iperfect", optional=True),
        DgsExactOptionalProperty("iOPFCvmax", "i", "Stored ElmTerm field iOPFCvmax", py_name="iOPFCvmax", optional=True),
        DgsExactOptionalProperty("iOPFCvmin", "i", "Stored ElmTerm field iOPFCvmin", py_name="iOPFCvmin", optional=True),
        DgsExactOptionalProperty("isSoftConstr", "i", "Stored ElmTerm field isSoftConstr", py_name="isSoftConstr", optional=True),
        DgsExactOptionalProperty("isSoftConstrNonLin", "i", "Stored ElmTerm field isSoftConstrNonLin", py_name="isSoftConstrNonLin", optional=True),
        DgsExactOptionalProperty("iTopoPrio", "i", "Stored ElmTerm field iTopoPrio", py_name="iTopoPrio", optional=True),
        DgsExactOptionalProperty("vstep_change", "i", "Stored ElmTerm field vstep_change", py_name="vstep_change", optional=True),
        DgsExactOptionalProperty("iPriority", "i", "Stored ElmTerm field iPriority", py_name="iPriority", optional=True),
        DgsExactOptionalProperty("iBayEnd", "i", "Stored ElmTerm field iBayEnd", py_name="iBayEnd", optional=True),
        DgsExactOptionalProperty("iEarth", "i", "Stored ElmTerm field iEarth", py_name="iEarth", optional=True),
        DgsExactOptionalProperty("ivpriority", "i", "Stored ElmTerm field ivpriority", py_name="ivpriority", optional=True),
        DgsExactOptionalProperty("iSection", "i", "Stored ElmTerm field iSection", py_name="iSection", optional=True),
        DgsExactOptionalProperty("iAccessLoc", "i", "Stored ElmTerm field iAccessLoc", py_name="iAccessLoc", optional=True),
        DgsExactOptionalProperty("iSubstatDef", "i", "Stored ElmTerm field iSubstatDef", py_name="iSubstatDef", optional=True),
        DgsExactOptionalProperty("DcBoxType", "i", "Stored ElmTerm field DcBoxType", py_name="DcBoxType", optional=True),
        DgsExactOptionalProperty("iBoxed", "i", "Stored ElmTerm field iBoxed", py_name="iBoxed", optional=True),
        DgsExactOptionalProperty("vmax", "r", "Stored ElmTerm field vmax", py_name="vmax", optional=True),
        DgsExactOptionalProperty("vmin", "r", "Stored ElmTerm field vmin", py_name="vmin", optional=True),
        DgsExactOptionalProperty("vstep_n1", "r", "Stored ElmTerm field vstep_n1", py_name="vstep_n1", optional=True),
        DgsExactOptionalProperty("vstep_n2", "r", "Stored ElmTerm field vstep_n2", py_name="vstep_n2", optional=True),
        DgsExactOptionalProperty("vstep_bus", "r", "Stored ElmTerm field vstep_bus", py_name="vstep_bus", optional=True),
        DgsExactOptionalProperty("dvmax", "r", "Stored ElmTerm field dvmax", py_name="dvmax", optional=True),
        DgsExactOptionalProperty("dvmin", "r", "Stored ElmTerm field dvmin", py_name="dvmin", optional=True),
        DgsExactOptionalProperty("scalingFacSoftConstrCost", "r", "Stored ElmTerm field scalingFacSoftConstrCost", py_name="scalingFacSoftConstrCost", optional=True),
        DgsExactOptionalProperty("AccessTime", "r", "Stored ElmTerm field AccessTime", py_name="AccessTime", optional=True),
        DgsExactOptionalProperty("LocAccTime", "r", "Stored ElmTerm field LocAccTime", py_name="LocAccTime", optional=True),
        DgsExactOptionalProperty("CondGap", "r", "Stored ElmTerm field CondGap", py_name="CondGap", optional=True),
        DgsExactOptionalProperty("Xfactor", "r", "Stored ElmTerm field Xfactor", py_name="Xfactor", optional=True),
        DgsExactOptionalProperty("WorkDist", "r", "Stored ElmTerm field WorkDist", py_name="WorkDist", optional=True),
        DgsExactOptionalProperty("BoxWidth", "r", "Stored ElmTerm field BoxWidth", py_name="BoxWidth", optional=True),
        DgsExactOptionalProperty("BoxHeight", "r", "Stored ElmTerm field BoxHeight", py_name="BoxHeight", optional=True),
        DgsExactOptionalProperty("BoxDepth", "r", "Stored ElmTerm field BoxDepth", py_name="BoxDepth", optional=True),
        DgsExactOptionalProperty("arcLength", "r", "Stored ElmTerm field arcLength", py_name="arcLength", optional=True),
        DgsExactOptionalProperty("nFactor", "r", "Stored ElmTerm field nFactor", py_name="nFactor", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmTerm field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmTerm field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmTerm field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmTerm field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmTerm field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmTerm field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmTerm field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmTerm reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmTerm reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmTerm reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmTerm reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("root_id", "p", "Stored ElmTerm reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmTerm desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmTerm cimRdfId", py_name="cimRdfId", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.iUsage: int = 0
        self.uknom: float = 0.0
        self.chr_name: str = ""
        self.outserv: int = 0
        self.phtech: int = 0
        self.nphase: int | None = None
        self.nneutral: int | None = None
        self.for_name: str = ""
        self.systype: int = 0
        self.unknom: float | None = 0.0
        self.iminus: int = 0
        self.GPSlat: float = 0.0
        self.GPSlon: float = 0.0
        self.vtarget: float = 0.0
        self.m_u: float = 0.0
        self.m_phiu: float = 0.0
        self.cpArea: str = ""
        self.cpZone: str = ""
        self.pZone: str | None = None
        self.pArea: str | None = None
        self.pRating: str | None = None
        self.cpGrid: str = ""
        self.cpSubstat: str = ""
        self.cpSite: str = ""
        self.bustp = ""
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.Electrodes: str | None = None
        self.iSchemeStatus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iperfect: int | None = None
        self.iOPFCvmax: int | None = None
        self.iOPFCvmin: int | None = None
        self.isSoftConstr: int | None = None
        self.isSoftConstrNonLin: int | None = None
        self.iTopoPrio: int | None = None
        self.vstep_change: int | None = None
        self.iPriority: int | None = None
        self.iBayEnd: int | None = None
        self.iEarth: int | None = None
        self.ivpriority: int | None = None
        self.iSection: int | None = None
        self.iAccessLoc: int | None = None
        self.iSubstatDef: int | None = None
        self.DcBoxType: int | None = None
        self.iBoxed: int | None = None
        self.vmax: float | None = None
        self.vmin: float | None = None
        self.vstep_n1: float | None = None
        self.vstep_n2: float | None = None
        self.vstep_bus: float | None = None
        self.dvmax: float | None = None
        self.dvmin: float | None = None
        self.scalingFacSoftConstrCost: float | None = None
        self.AccessTime: float | None = None
        self.LocAccTime: float | None = None
        self.CondGap: float | None = None
        self.Xfactor: float | None = None
        self.WorkDist: float | None = None
        self.BoxWidth: float | None = None
        self.BoxHeight: float | None = None
        self.BoxDepth: float | None = None
        self.arcLength: float | None = None
        self.nFactor: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pStoch: str | None = None
        self.root_id: str | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None
