# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsdslinterface import DgsDslInterface
from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from VeraGridEngine.IO.dgs.devices.dgs_events import DgsEventDeclaration



from typing import Any, Dict, List



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, dgs_symbol_text, split_dgs_line



class BlkDef(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "isMacro",
        "level",
        "outputs",
        "inputs",
        "states",
        "params",
        "declared_params",
        "additional_params",
        "compiled_params",
        "upper_limit_params",
        "lower_limit_params",
        "upper_limit_inputs",
        "lower_limit_inputs",
        "internals",
        "equations_raw",
        "event_source_signature",
        "normalized_events",
        "input_groups",
        "output_groups",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sTitle",
        "disName",
        "intVersion",
        "copyrightProt",
        "copyrightPW",
        "iSchemeStatus",
        "iopt_modtyp",
        "isLinear",
        "isMatlab",
        "isCompiled",
        "i_autoinc",
        "i_partinc",
        "interpo",
        "algloop",
        "licenceExt",
        "maxiteration",
        "usage",
        "iecTa",
        "maxerror",
        "gnrl_modif",
        "configScript",
        "root_id",
        "sInterf",
        "sAddInter",
        "sAddParam",
        "sPSSEParam",
        "sAuthor",
        "sCompany",
        "sCopyright",
        "sVersion",
        "autoCompCheckSum",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "sOutput",
        "sInput",
        "sStates",
        "sParams",
        "sIntern",
        "sUpLimPar",
        "sUpLimInp",
        "sLowLimPar",
        "sLowLimInp",
        "pfd_equations",
    )
    element_type = 'BlkDef'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the block definition', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the block definition', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the DSL frame or block definition', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the block definition', py_name='fold_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored BlkDef field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored BlkDef field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored BlkDef field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored BlkDef field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sTitle", "a:200", "Stored BlkDef field sTitle", py_name="sTitle", optional=True),
        DgsExactOptionalProperty("disName", "a:80", "Stored BlkDef field disName", py_name="disName", optional=True),
        DgsExactOptionalProperty("intVersion", "a:60", "Stored BlkDef field intVersion", py_name="intVersion", optional=True),
        DgsExactOptionalProperty("copyrightProt", "a:190", "Stored BlkDef field copyrightProt", py_name="copyrightProt", optional=True),
        DgsExactOptionalProperty("copyrightPW", "a:288", "Stored BlkDef field copyrightPW", py_name="copyrightPW", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored BlkDef field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iopt_modtyp", "i", "Stored BlkDef field iopt_modtyp", py_name="iopt_modtyp", optional=True),
        DgsExactOptionalProperty("level", "i", "Stored BlkDef field level", py_name="level", optional=True),
        DgsExactOptionalProperty("isMacro", "i", "Stored BlkDef field isMacro", py_name="isMacro", optional=True),
        DgsExactOptionalProperty("isLinear", "i", "Stored BlkDef field isLinear", py_name="isLinear", optional=True),
        DgsExactOptionalProperty("isMatlab", "i", "Stored BlkDef field isMatlab", py_name="isMatlab", optional=True),
        DgsExactOptionalProperty("isCompiled", "i", "Stored BlkDef field isCompiled", py_name="isCompiled", optional=True),
        DgsExactOptionalProperty("i_autoinc", "i", "Stored BlkDef field i_autoinc", py_name="i_autoinc", optional=True),
        DgsExactOptionalProperty("i_partinc", "i", "Stored BlkDef field i_partinc", py_name="i_partinc", optional=True),
        DgsExactOptionalProperty("interpo", "i", "Stored BlkDef field interpo", py_name="interpo", optional=True),
        DgsExactOptionalProperty("algloop", "i", "Stored BlkDef field algloop", py_name="algloop", optional=True),
        DgsExactOptionalProperty("licenceExt", "i", "Stored BlkDef field licenceExt", py_name="licenceExt", optional=True),
        DgsExactOptionalProperty("maxiteration", "i", "Stored BlkDef field maxiteration", py_name="maxiteration", optional=True),
        DgsExactOptionalProperty("usage", "i", "Stored BlkDef field usage", py_name="usage", optional=True),
        DgsExactOptionalProperty("iecTa", "r", "Stored BlkDef field iecTa", py_name="iecTa", optional=True),
        DgsExactOptionalProperty("maxerror", "r", "Stored BlkDef field maxerror", py_name="maxerror", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored BlkDef field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("configScript", "p", "Stored BlkDef reference configScript", py_name="configScript", optional=True),
        DgsProperty("root_id", "p", "Stored BlkDef reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("sInterf", "a:2048", "Stored block interface", py_name="sInterf", optional=True),
        DgsExactOptionalProperty("sAddInter", "a:2048", "Stored additional block interface", py_name="sAddInter", optional=True),
        DgsExactOptionalProperty("sAddParam", "a:2048", "Stored additional block parameters", py_name="sAddParam", optional=True),
        DgsExactOptionalProperty("sPSSEParam", "a:2048", "Stored PSSE parameter mapping", py_name="sPSSEParam", optional=True),
        DgsExactOptionalProperty("sAuthor", "a:2048", "Stored block author", py_name="sAuthor", optional=True),
        DgsExactOptionalProperty("sCompany", "a:2048", "Stored block company", py_name="sCompany", optional=True),
        DgsExactOptionalProperty("sCopyright", "a:2048", "Stored block copyright", py_name="sCopyright", optional=True),
        DgsExactOptionalProperty("sVersion", "a:2048", "Stored block version", py_name="sVersion", optional=True),
        DgsExactOptionalProperty("autoCompCheckSum", "a:2048", "Stored block compilation checksum", py_name="autoCompCheckSum", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored BlkDef desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored BlkDef typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored BlkDef typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored BlkDef typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
        DgsExactOptionalProperty("sOutput", "a:2048", "Stored block sOutput", py_name="sOutput", optional=True),
        DgsExactOptionalProperty("sInput", "a:2048", "Stored block sInput", py_name="sInput", optional=True),
        DgsExactOptionalProperty("sStates", "a:2048", "Stored block sStates", py_name="sStates", optional=True),
        DgsExactOptionalProperty("sParams", "a:2048", "Stored block sParams", py_name="sParams", optional=True),
        DgsExactOptionalProperty("sIntern", "a:2048", "Stored block sIntern", py_name="sIntern", optional=True),
        DgsExactOptionalProperty("sUpLimPar", "a:2048", "Stored block sUpLimPar", py_name="sUpLimPar", optional=True),
        DgsExactOptionalProperty("sUpLimInp", "a:2048", "Stored block sUpLimInp", py_name="sUpLimInp", optional=True),
        DgsExactOptionalProperty("sLowLimPar", "a:2048", "Stored block sLowLimPar", py_name="sLowLimPar", optional=True),
        DgsExactOptionalProperty("sLowLimInp", "a:2048", "Stored block sLowLimInp", py_name="sLowLimInp", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.isMacro: int = 0
        self.level: int = 0

        self.outputs: List[str] = list()
        self.inputs: List[str] = list()
        self.states: List[str] = list()
        # Every parameter name of the type (DgsDslInterface.parameters for a parsed row).
        self.params: List[str] = list()
        # Parsed rows set the declared lists; a definition built in code declares exactly its params.
        self.declared_params: List[str] | None = None
        self.additional_params: List[str] = list()
        self.compiled_params: List[str] = list()
        self.upper_limit_params: List[str] = list()
        self.lower_limit_params: List[str] = list()
        self.upper_limit_inputs: List[str] = list()
        self.lower_limit_inputs: List[str] = list()
        self.internals: List[str] = list()
        self.equations_raw: List[str] = list()
        self.event_source_signature: tuple[str, ...] | None = None
        self.normalized_events: List[DgsEventDeclaration] = list()
        # Retain connector boundaries in addition to the legacy scalar lists.
        self.input_groups: List[str] = list()
        self.output_groups: List[str] = list()
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sTitle: str | None = None
        self.disName: str | None = None
        self.intVersion: str | None = None
        self.copyrightProt: str | None = None
        self.copyrightPW: str | None = None
        self.iSchemeStatus: int | None = None
        self.iopt_modtyp: int | None = None
        self.isLinear: int | None = None
        self.isMatlab: int | None = None
        self.isCompiled: int | None = None
        self.i_autoinc: int | None = None
        self.i_partinc: int | None = None
        self.interpo: int | None = None
        self.algloop: int | None = None
        self.licenceExt: int | None = None
        self.maxiteration: int | None = None
        self.usage: int | None = None
        self.iecTa: float | None = None
        self.maxerror: float | None = None
        self.gnrl_modif: int | None = None
        self.configScript: str | None = None
        self.root_id: str | None = None
        self.sInterf: str | None = None
        self.sAddInter: str | None = None
        self.sAddParam: str | None = None
        self.sPSSEParam: str | None = None
        self.sAuthor: str | None = None
        self.sCompany: str | None = None
        self.sCopyright: str | None = None
        self.sVersion: str | None = None
        self.autoCompCheckSum: str | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
        self.sOutput: str | None = None
        self.sInput: str | None = None
        self.sStates: str | None = None
        self.sParams: str | None = None
        self.sIntern: str | None = None
        self.sUpLimPar: str | None = None
        self.sUpLimInp: str | None = None
        self.sLowLimPar: str | None = None
        self.sLowLimInp: str | None = None
        self.pfd_equations: str | None = None

    @staticmethod
    def _split_symbol_field(raw: str | None) -> List[str]:
        if raw is None:
            return list()

        text = raw.strip().strip('"')
        if text == "" or text == "*":
            return list()

        values: List[str] = list()
        token: List[str] = list()

        for ch in text:
            if ch in {',', ';'}:
                item = ''.join(token).strip()
                if item:
                    values.append(item)
                token = list()
            else:
                token.append(ch)

        item = ''.join(token).strip()
        if item:
            values.append(item)

        return values

    @classmethod
    def _append_unique_symbols(cls, target: List[str], raw: str | None) -> None:
        """
        Append parsed symbols to a target list preserving order and uniqueness.

        :param target: Destination symbol list.
        :param raw: Raw DGS symbol field.
        :return: None.
        """
        parsed_values: List[str] = cls._split_symbol_field(raw)
        for value in parsed_values:
            if value not in target:
                target.append(value)
            else:
                pass

    def get_dsl_interface(self) -> DgsDslInterface:
        """Parameter contract of this definition.

        A parsed row carries its declared lists. A definition built in code has no declared list of its own: its
        params, without the limitation parameters, are its declaration.

        :return: Interface built from the declared lists.
        """
        declared: List[str]
        if self.declared_params is None:
            declared = list(name for name in self.params
                            if name not in self.upper_limit_params and name not in self.lower_limit_params)
        else:
            declared = list(self.declared_params)
        return DgsDslInterface(declared, self.additional_params, self.lower_limit_params, self.upper_limit_params,
                               self.compiled_params)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]):
        parts = split_dgs_line(line)
        obj = super().parse_line(line, header_map)

        if obj.sInput is None:
            obj.sInput = dgs_symbol_text(parts, header_map, 'sInput')
        else:
            pass
        if obj.sOutput is None:
            obj.sOutput = dgs_symbol_text(parts, header_map, 'sOutput')
        else:
            pass
        if obj.sStates is None:
            obj.sStates = dgs_symbol_text(parts, header_map, 'sStates')
        else:
            pass
        if obj.sParams is None:
            obj.sParams = dgs_symbol_text(parts, header_map, 'sParams')
        else:
            pass
        if obj.sIntern is None:
            obj.sIntern = dgs_symbol_text(parts, header_map, 'sIntern')
        else:
            pass
        if obj.sUpLimPar is None:
            obj.sUpLimPar = dgs_symbol_text(parts, header_map, 'sUpLimPar')
        else:
            pass
        if obj.sLowLimPar is None:
            obj.sLowLimPar = dgs_symbol_text(parts, header_map, 'sLowLimPar')
        else:
            pass
        if obj.sUpLimInp is None:
            obj.sUpLimInp = dgs_symbol_text(parts, header_map, 'sUpLimInp')
        else:
            pass
        if obj.sLowLimInp is None:
            obj.sLowLimInp = dgs_symbol_text(parts, header_map, 'sLowLimInp')
        else:
            pass
        if obj.sAddParam is None:
            obj.sAddParam = dgs_symbol_text(parts, header_map, 'sAddParam')
        else:
            pass

        is_macro = dgs_get(parts, header_map, 'isMacro')
        level = dgs_get(parts, header_map, 'level')
        obj.isMacro = int(float(is_macro.replace(',', '.'))) if is_macro is not None and is_macro.strip() not in ('', '*') else 0
        obj.level = int(float(level.replace(',', '.'))) if level is not None and level.strip() not in ('', '*') else 0

        obj.outputs = cls._split_symbol_field(
            dgs_symbol_text(parts, header_map, 'cOutput')
            or dgs_symbol_text(parts, header_map, 'sOutput')
        )
        obj.inputs = cls._split_symbol_field(
            dgs_symbol_text(parts, header_map, 'cInput')
            or dgs_symbol_text(parts, header_map, 'sInput')
        )
        raw_inputs: str = (dgs_symbol_text(parts, header_map, 'cInput')
                           or dgs_symbol_text(parts, header_map, 'sInput') or '')
        raw_outputs: str = (dgs_symbol_text(parts, header_map, 'cOutput')
                            or dgs_symbol_text(parts, header_map, 'sOutput') or '')
        obj.input_groups = [group.strip() for group in raw_inputs.split(',') if group.strip() not in {'', '*'}]
        obj.output_groups = [group.strip() for group in raw_outputs.split(',') if group.strip() not in {'', '*'}]
        obj.states = cls._split_symbol_field(
            dgs_symbol_text(parts, header_map, 'cStates')
            or dgs_symbol_text(parts, header_map, 'sStates')
        )
        obj.internals = cls._split_symbol_field(
            dgs_symbol_text(parts, header_map, 'cIntern')
            or dgs_symbol_text(parts, header_map, 'sIntern')
        )

        # Parameters come only from the declared lists (DgsDslInterface); cParams is a compilation cache that
        # PowerFactory refreshes when it recompiles a type, kept for diagnostics.
        obj.declared_params = cls._split_symbol_field(dgs_symbol_text(parts, header_map, 'sParams'))
        obj.additional_params = cls._split_symbol_field(dgs_symbol_text(parts, header_map, 'sAddParam'))
        obj.compiled_params = cls._split_symbol_field(dgs_symbol_text(parts, header_map, 'cParams'))
        obj.upper_limit_params = cls._split_symbol_field(dgs_symbol_text(parts, header_map, 'sUpLimPar'))
        obj.lower_limit_params = cls._split_symbol_field(dgs_symbol_text(parts, header_map, 'sLowLimPar'))
        cls._append_unique_symbols(obj.upper_limit_inputs, dgs_symbol_text(parts, header_map, 'sUpLimInp'))
        cls._append_unique_symbols(obj.lower_limit_inputs, dgs_symbol_text(parts, header_map, 'sLowLimInp'))
        obj.params = list(obj.get_dsl_interface().parameters)

        raw_n_eq = dgs_get(parts, header_map, 'sAddEquat:SIZEROW')
        n_eq = int(float(raw_n_eq.replace(',', '.'))) if raw_n_eq is not None and raw_n_eq.strip() != '' else 0
        if raw_n_eq is not None:
            obj.pfd_equations = "\n".join((dgs_get(parts, header_map, f'sAddEquat:{i}') or '') for i in range(n_eq))
        else:
            pass
        for i in range(n_eq):
            raw_eq = dgs_get(parts, header_map, f'sAddEquat:{i}')
            raw_eq = raw_eq.strip() if raw_eq is not None else ''
            if raw_eq != '' and raw_eq != '*':
                obj.equations_raw.append(raw_eq)

        return obj
