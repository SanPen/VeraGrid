# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import split_dgs_line



class TypLne(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "uline",
        "sline",
        "aohl_",
        "aohl_declared",
        "rline",
        "xline",
        "cline",
        "rline0",
        "xline0",
        "cline0",
        "rtemp",
        "Ithr",
        "chr_name",
        "nlnph",
        "nneutral",
        "for_name",
        "InomAir",
        "cohl_",
        "cohl_declared",
        "tmax",
        "systp",
        "frnom",
        "mlei",
        "bline",
        "gline",
        "bline0",
        "gline0",
        "dat_src",
        "gnrl_modby",
        "lodln",
        "miso",
        "manuf",
        "appr_modby",
        "iopt_cnd",
        "iopt_inp",
        "iopt_inpshc",
        "iSchemeStatus",
        "imiso",
        "appr_status",
        "avail",
        "fr_sheath",
        "shins",
        "shtyp",
        "touchExp",
        "cscreen",
        "specUsage",
        "lodCores",
        "rectancond",
        "slin1",
        "slin2",
        "picln",
        "pitln",
        "twcln",
        "twtln",
        "rline_tmax",
        "alpha",
        "rlin1",
        "xlin1",
        "lline",
        "tline",
        "lline0",
        "tline0",
        "Ices",
        "qurs",
        "qursn",
        "bett",
        "lcost",
        "rnline",
        "xnline",
        "bnline",
        "rpnline",
        "xpnline",
        "bpnline",
        "side_b",
        "side_d",
        "gnrl_modif",
        "appr_modif",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "root_id",
        "doc_id",
        "fcharL1",
        "fcharR1",
        "fcharC1",
        "fcharL0",
        "fcharR0",
        "fcharC0",
        "pStoch",
    )
    element_type = 'TypLne'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('uline', 'r', 'Rated Voltage in kV', py_name='uline', optional=True),
        DgsProperty('sline', 'r', 'Rated Apparent Power in MVA', py_name='sline', optional=True),
        DgsProperty(
            'aohl_',
            'a:3',
            'Installation Type: OHL:CAB',
            py_name='aohl_',
            optional=True,
        ),
        DgsProperty('rline', 'r', 'Positive-Sequence Resistance in Ohm/km', py_name='rline', optional=True),
        DgsProperty('xline', 'r', 'Positive-Sequence Reactance in Ohm/km', py_name='xline', optional=True),
        DgsProperty('cline', 'r', 'Positive-Sequence Capacitance in uF/km', py_name='cline', optional=True),
        DgsProperty('rline0', 'r', 'Zero-Sequence Resistance in Ohm/km', py_name='rline0'),
        DgsProperty('xline0', 'r', 'Zero-Sequence Reactance in Ohm/km', py_name='xline0'),
        DgsProperty('cline0', 'r', 'Zero-Sequence Capacitance in uF/km', py_name='cline0'),
        DgsProperty('rtemp', 'r', 'Reference Temperature in degC', py_name='rtemp'),
        DgsProperty('Ithr', 'r', 'Thermal Current Rating in kA', py_name='Ithr'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('nlnph', 'i', 'Phases:1:2:3', py_name='nlnph'),
        DgsProperty('nneutral', 'i', 'Number of Neutral Conductors', py_name='nneutral'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('InomAir', 'r', 'Continuous Current Rating in Air in kA', py_name='InomAir', optional=True),
        DgsProperty(
            'cohl_',
            'i',
            'Conductor Arrangement Code',
            py_name='cohl_',
            optional=True,
        ),
        DgsProperty('tmax', 'r', 'Maximum Conductor Temperature in degC', py_name='tmax'),
        DgsProperty('systp', 'i', 'System Type Code', py_name='systp'),
        DgsProperty('frnom', 'r', 'Nominal Frequency in Hz', py_name='frnom', optional=True),
        DgsProperty('mlei', 'a:2', 'Line Model Type Code', py_name='mlei'),
        DgsProperty('bline', 'r', 'Positive-Sequence Susceptance in uS/km', py_name='bline', optional=True),
        DgsProperty('gline', 'r', 'Positive-Sequence Conductance in uS/km', py_name='gline', optional=True),
        DgsProperty('bline0', 'r', 'Zero-Sequence Susceptance in uS/km', py_name='bline0'),
        DgsProperty('gline0', 'r', 'Zero-Sequence Conductance in uS/km', py_name='gline0'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypLne field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypLne field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("lodln", "a:4", "Stored TypLne field lodln", py_name="lodln", optional=True),
        DgsExactOptionalProperty("miso", "a:20", "Stored TypLne field miso", py_name="miso", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypLne field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypLne field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iopt_cnd", "a:6", "Stored TypLne field iopt_cnd", py_name="iopt_cnd", optional=True),
        DgsExactOptionalProperty("iopt_inp", "a:6", "Stored TypLne field iopt_inp", py_name="iopt_inp", optional=True),
        DgsExactOptionalProperty("iopt_inpshc", "a:6", "Stored TypLne field iopt_inpshc", py_name="iopt_inpshc", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypLne field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("imiso", "i", "Stored TypLne field imiso", py_name="imiso", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypLne field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("avail", "i", "Stored TypLne field avail", py_name="avail", optional=True),
        DgsExactOptionalProperty("fr_sheath", "i", "Stored TypLne field fr_sheath", py_name="fr_sheath", optional=True),
        DgsExactOptionalProperty("shins", "i", "Stored TypLne field shins", py_name="shins", optional=True),
        DgsExactOptionalProperty("shtyp", "i", "Stored TypLne field shtyp", py_name="shtyp", optional=True),
        DgsExactOptionalProperty("touchExp", "i", "Stored TypLne field touchExp", py_name="touchExp", optional=True),
        DgsExactOptionalProperty("cscreen", "i", "Stored TypLne field cscreen", py_name="cscreen", optional=True),
        DgsExactOptionalProperty("specUsage", "i", "Stored TypLne field specUsage", py_name="specUsage", optional=True),
        DgsExactOptionalProperty("lodCores", "i", "Stored TypLne field lodCores", py_name="lodCores", optional=True),
        DgsExactOptionalProperty("rectancond", "i", "Stored TypLne field rectancond", py_name="rectancond", optional=True),
        DgsExactOptionalProperty("slin1", "r", "Stored TypLne field slin1", py_name="slin1", optional=True),
        DgsExactOptionalProperty("slin2", "r", "Stored TypLne field slin2", py_name="slin2", optional=True),
        DgsExactOptionalProperty("picln", "r", "Stored TypLne field picln", py_name="picln", optional=True),
        DgsExactOptionalProperty("pitln", "r", "Stored TypLne field pitln", py_name="pitln", optional=True),
        DgsExactOptionalProperty("twcln", "r", "Stored TypLne field twcln", py_name="twcln", optional=True),
        DgsExactOptionalProperty("twtln", "r", "Stored TypLne field twtln", py_name="twtln", optional=True),
        DgsExactOptionalProperty("rline_tmax", "r", "Stored TypLne field rline_tmax", py_name="rline_tmax", optional=True),
        DgsExactOptionalProperty("alpha", "r", "Stored TypLne field alpha", py_name="alpha", optional=True),
        DgsExactOptionalProperty("rlin1", "r", "Stored TypLne field rlin1", py_name="rlin1", optional=True),
        DgsExactOptionalProperty("xlin1", "r", "Stored TypLne field xlin1", py_name="xlin1", optional=True),
        DgsExactOptionalProperty("lline", "r", "Stored TypLne field lline", py_name="lline", optional=True),
        DgsExactOptionalProperty("tline", "r", "Stored TypLne field tline", py_name="tline", optional=True),
        DgsExactOptionalProperty("lline0", "r", "Stored TypLne field lline0", py_name="lline0", optional=True),
        DgsExactOptionalProperty("tline0", "r", "Stored TypLne field tline0", py_name="tline0", optional=True),
        DgsExactOptionalProperty("Ices", "r", "Stored TypLne field Ices", py_name="Ices", optional=True),
        DgsExactOptionalProperty("qurs", "r", "Stored TypLne field qurs", py_name="qurs", optional=True),
        DgsExactOptionalProperty("qursn", "r", "Stored TypLne field qursn", py_name="qursn", optional=True),
        DgsExactOptionalProperty("bett", "r", "Stored TypLne field bett", py_name="bett", optional=True),
        DgsExactOptionalProperty("lcost", "r", "Stored TypLne field lcost", py_name="lcost", optional=True),
        DgsExactOptionalProperty("rnline", "r", "Stored TypLne field rnline", py_name="rnline", optional=True),
        DgsExactOptionalProperty("xnline", "r", "Stored TypLne field xnline", py_name="xnline", optional=True),
        DgsExactOptionalProperty("bnline", "r", "Stored TypLne field bnline", py_name="bnline", optional=True),
        DgsExactOptionalProperty("rpnline", "r", "Stored TypLne field rpnline", py_name="rpnline", optional=True),
        DgsExactOptionalProperty("xpnline", "r", "Stored TypLne field xpnline", py_name="xpnline", optional=True),
        DgsExactOptionalProperty("bpnline", "r", "Stored TypLne field bpnline", py_name="bpnline", optional=True),
        DgsExactOptionalProperty("side_b", "r", "Stored TypLne field side_b", py_name="side_b", optional=True),
        DgsExactOptionalProperty("side_d", "r", "Stored TypLne field side_d", py_name="side_d", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypLne field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypLne field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored TypLne desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored TypLne typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored TypLne typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored TypLne typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
        DgsProperty("root_id", "p", "Stored TypLne reference root_id", py_name="root_id", optional=True),
        DgsProperty("doc_id", "p", "Stored TypLne reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("fcharL1", "p", "Stored TypLne reference fcharL1", py_name="fcharL1", optional=True),
        DgsProperty("fcharR1", "p", "Stored TypLne reference fcharR1", py_name="fcharR1", optional=True),
        DgsProperty("fcharC1", "p", "Stored TypLne reference fcharC1", py_name="fcharC1", optional=True),
        DgsProperty("fcharL0", "p", "Stored TypLne reference fcharL0", py_name="fcharL0", optional=True),
        DgsProperty("fcharR0", "p", "Stored TypLne reference fcharR0", py_name="fcharR0", optional=True),
        DgsProperty("fcharC0", "p", "Stored TypLne reference fcharC0", py_name="fcharC0", optional=True),
        DgsProperty("pStoch", "p", "Stored TypLne reference pStoch", py_name="pStoch", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.uline: float | None = None
        self.sline: float | None = None
        self.aohl_: str | None = "cab"  # allowed values are "cab" and "ohl"
        self.aohl_declared: bool = False
        self.rline: float | None = None
        self.xline: float | None = None
        self.cline: float | None = None
        self.rline0: float = 0.0
        self.xline0: float = 0.0
        self.cline0: float = 0.0
        self.rtemp: float = 20.0
        self.Ithr: float = 0.0
        self.chr_name: str = ""
        self.nlnph: int = 3
        self.nneutral: int = 0
        self.for_name: str = ""
        self.InomAir: float | None = None
        self.cohl_: int | None = 0
        self.cohl_declared: bool = False
        self.tmax: float = 80.0
        self.systp: int = 0
        self.frnom: float | None = None
        self.mlei: str = ""
        self.bline: float | None = None
        self.gline: float | None = None
        self.bline0: float = 0.0
        self.gline0: float = 0.0
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.lodln: str | None = None
        self.miso: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iopt_cnd: str | None = None
        self.iopt_inp: str | None = None
        self.iopt_inpshc: str | None = None
        self.iSchemeStatus: int | None = None
        self.imiso: int | None = None
        self.appr_status: int | None = None
        self.avail: int | None = None
        self.fr_sheath: int | None = None
        self.shins: int | None = None
        self.shtyp: int | None = None
        self.touchExp: int | None = None
        self.cscreen: int | None = None
        self.specUsage: int | None = None
        self.lodCores: int | None = None
        self.rectancond: int | None = None
        self.slin1: float | None = None
        self.slin2: float | None = None
        self.picln: float | None = None
        self.pitln: float | None = None
        self.twcln: float | None = None
        self.twtln: float | None = None
        self.rline_tmax: float | None = None
        self.alpha: float | None = None
        self.rlin1: float | None = None
        self.xlin1: float | None = None
        self.lline: float | None = None
        self.tline: float | None = None
        self.lline0: float | None = None
        self.tline0: float | None = None
        self.Ices: float | None = None
        self.qurs: float | None = None
        self.qursn: float | None = None
        self.bett: float | None = None
        self.lcost: float | None = None
        self.rnline: float | None = None
        self.xnline: float | None = None
        self.bnline: float | None = None
        self.rpnline: float | None = None
        self.xpnline: float | None = None
        self.bpnline: float | None = None
        self.side_b: float | None = None
        self.side_d: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.root_id: str | None = None
        self.doc_id: str | None = None
        self.fcharL1: str | None = None
        self.fcharR1: str | None = None
        self.fcharC1: str | None = None
        self.fcharL0: str | None = None
        self.fcharR0: str | None = None
        self.fcharC0: str | None = None
        self.pStoch: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypLne:
        """Parse a line type and retain which installation fields existed.

        The normal property values keep their historical constructor defaults
        for export compatibility. Separate flags retain import evidence so a
        missing ``aohl_`` or ``cohl_`` column cannot look like an explicit
        cable declaration.

        :param line: Raw DGS line-type record.
        :param header_map: DGS property names mapped to column positions.
        :return: Parsed line type with installation evidence flags.
        """
        obj: TypLne = super().parse_line(line=line, header_map=header_map)
        parts: List[str] = split_dgs_line(line=line)

        # A header only describes the schema. The row must carry a concrete
        # value before it can count as installation evidence for this type.
        aohl_index: int | None = header_map.get('aohl_', None)
        if aohl_index is not None and -1 < aohl_index < len(parts):
            aohl_text: str = parts[aohl_index].strip()
            obj.aohl_declared = aohl_text != '' and aohl_text != '*'
        else:
            obj.aohl_declared = False

        cohl_index: int | None = header_map.get('cohl_', None)
        if cohl_index is not None and -1 < cohl_index < len(parts):
            cohl_text: str = parts[cohl_index].strip()
            obj.cohl_declared = cohl_text != '' and cohl_text != '*'
        else:
            obj.cohl_declared = False
        return obj
