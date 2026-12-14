# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ComIdent(DGSElement):
    """PowerFactory parameter-identification settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'i_sim', 'i_ldf', 'method', 'transformSolverGeneric', 'useInterruptableEval', 'storage', 'psoType', 'numPartUserDef', 'numParticles', 'numRoundsToBeamParticle', 'numRoundsToBeamSwarm', 'numEvalsForValleyExp', 'cardinalityRefSet', 'nmRestartYesOrNo', 'nmExpandUponRestart', 'nmRotateRandomlyUponRestart', 'nmDoLineSearches', 'nmNumImprovementsBeforeLS', 'nmNumItersWithoutImprTrigLS', 'cmaesPopulationSizeUserDef', 'cmaesPopulationSize', 'limitedMemory', 'numCrossoverPts', 'mutationPts', 'populationSize', 'bitFieldSize', 'numericalDerivMeth', 'maxNumIter', 'itersForImprovement', 'maxNumEval', 'seedingType', 'outputType', 'outputParameters', 'record', 'debug', 'order', 'weightMomentum', 'weightPersonalBest', 'weightLocalBest', 'weightGlobalBest', 'weightQualityRefSet', 'nmExpansionFactor4Restart', 'nmComparisonFactLSvsSimpl', 'nmWeightForGradient', 'minRelImprovement', 'invTempPolyExp', 'invTempConst', 'mutationRate', 'stopThrObjective', 'thrAbsImprovement', 'thrRelImprovement', 'gnrl_modif', 'rndSeed', 'param', 'param_ldf', 'root_id', 'comOptimised', 'comOptimised2', 'resIter', 'ptarget', 'tmpVals', 'imode', 'init', 'imode_ldf', 'init_ldf', 'pelm', 'pelm_ldf', "raw_pfd_payload")
    element_type = "ComIdent"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("i_sim", "i", "i_sim", py_name="i_sim"),
        DgsProperty("i_ldf", "i", "i_ldf", py_name="i_ldf"),
        DgsProperty("method", "i", "method", py_name="method"),
        DgsProperty("transformSolverGeneric", "i", "transformSolverGeneric", py_name="transformSolverGeneric"),
        DgsProperty("useInterruptableEval", "i", "useInterruptableEval", py_name="useInterruptableEval"),
        DgsProperty("storage", "i", "storage", py_name="storage"),
        DgsProperty("psoType", "i", "psoType", py_name="psoType"),
        DgsProperty("numPartUserDef", "i", "numPartUserDef", py_name="numPartUserDef"),
        DgsProperty("numParticles", "i", "numParticles", py_name="numParticles"),
        DgsProperty("numRoundsToBeamParticle", "i", "numRoundsToBeamParticle", py_name="numRoundsToBeamParticle"),
        DgsProperty("numRoundsToBeamSwarm", "i", "numRoundsToBeamSwarm", py_name="numRoundsToBeamSwarm"),
        DgsProperty("numEvalsForValleyExp", "i", "numEvalsForValleyExp", py_name="numEvalsForValleyExp"),
        DgsProperty("cardinalityRefSet", "i", "cardinalityRefSet", py_name="cardinalityRefSet"),
        DgsProperty("nmRestartYesOrNo", "i", "nmRestartYesOrNo", py_name="nmRestartYesOrNo"),
        DgsProperty("nmExpandUponRestart", "i", "nmExpandUponRestart", py_name="nmExpandUponRestart"),
        DgsProperty("nmRotateRandomlyUponRestart", "i", "nmRotateRandomlyUponRestart", py_name="nmRotateRandomlyUponRestart"),
        DgsProperty("nmDoLineSearches", "i", "nmDoLineSearches", py_name="nmDoLineSearches"),
        DgsProperty("nmNumImprovementsBeforeLS", "i", "nmNumImprovementsBeforeLS", py_name="nmNumImprovementsBeforeLS"),
        DgsProperty("nmNumItersWithoutImprTrigLS", "i", "nmNumItersWithoutImprTrigLS", py_name="nmNumItersWithoutImprTrigLS"),
        DgsProperty("cmaesPopulationSizeUserDef", "i", "cmaesPopulationSizeUserDef", py_name="cmaesPopulationSizeUserDef"),
        DgsProperty("cmaesPopulationSize", "i", "cmaesPopulationSize", py_name="cmaesPopulationSize"),
        DgsProperty("limitedMemory", "i", "limitedMemory", py_name="limitedMemory"),
        DgsProperty("numCrossoverPts", "i", "numCrossoverPts", py_name="numCrossoverPts"),
        DgsProperty("mutationPts", "i", "mutationPts", py_name="mutationPts"),
        DgsProperty("populationSize", "i", "populationSize", py_name="populationSize"),
        DgsProperty("bitFieldSize", "i", "bitFieldSize", py_name="bitFieldSize"),
        DgsProperty("numericalDerivMeth", "i", "numericalDerivMeth", py_name="numericalDerivMeth"),
        DgsProperty("maxNumIter", "i", "maxNumIter", py_name="maxNumIter"),
        DgsProperty("itersForImprovement", "i", "itersForImprovement", py_name="itersForImprovement"),
        DgsProperty("maxNumEval", "i", "maxNumEval", py_name="maxNumEval"),
        DgsProperty("seedingType", "i", "seedingType", py_name="seedingType"),
        DgsProperty("outputType", "i", "outputType", py_name="outputType"),
        DgsProperty("outputParameters", "i", "outputParameters", py_name="outputParameters"),
        DgsProperty("record", "i", "record", py_name="record"),
        DgsProperty("debug", "i", "debug", py_name="debug"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("weightMomentum", "r", "weightMomentum", py_name="weightMomentum"),
        DgsProperty("weightPersonalBest", "r", "weightPersonalBest", py_name="weightPersonalBest"),
        DgsProperty("weightLocalBest", "r", "weightLocalBest", py_name="weightLocalBest"),
        DgsProperty("weightGlobalBest", "r", "weightGlobalBest", py_name="weightGlobalBest"),
        DgsProperty("weightQualityRefSet", "r", "weightQualityRefSet", py_name="weightQualityRefSet"),
        DgsProperty("nmExpansionFactor4Restart", "r", "nmExpansionFactor4Restart", py_name="nmExpansionFactor4Restart"),
        DgsProperty("nmComparisonFactLSvsSimpl", "r", "nmComparisonFactLSvsSimpl", py_name="nmComparisonFactLSvsSimpl"),
        DgsProperty("nmWeightForGradient", "r", "nmWeightForGradient", py_name="nmWeightForGradient"),
        DgsProperty("minRelImprovement", "r", "minRelImprovement", py_name="minRelImprovement"),
        DgsProperty("invTempPolyExp", "r", "invTempPolyExp", py_name="invTempPolyExp"),
        DgsProperty("invTempConst", "r", "invTempConst", py_name="invTempConst"),
        DgsProperty("mutationRate", "r", "mutationRate", py_name="mutationRate"),
        DgsProperty("stopThrObjective", "r", "stopThrObjective", py_name="stopThrObjective"),
        DgsProperty("thrAbsImprovement", "r", "thrAbsImprovement", py_name="thrAbsImprovement"),
        DgsProperty("thrRelImprovement", "r", "thrRelImprovement", py_name="thrRelImprovement"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("rndSeed", "i", "rndSeed", py_name="rndSeed"),
        DgsProperty("param", "a:2048", "param", py_name="param"),
        DgsProperty("param_ldf", "a:2048", "param_ldf", py_name="param_ldf"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("comOptimised", "p", "comOptimised", py_name="comOptimised"),
        DgsProperty("comOptimised2", "p", "comOptimised2", py_name="comOptimised2"),
        DgsProperty("resIter", "p", "resIter", py_name="resIter"),
        DgsProperty("ptarget", "p", "ptarget", py_name="ptarget"),
    ]

    def __init__(self) -> None:
        """Initialize identification settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.i_sim: int = 0
        self.i_ldf: int = 0
        self.method: int = 0
        self.transformSolverGeneric: int = 0
        self.useInterruptableEval: int = 0
        self.storage: int = 0
        self.psoType: int = 0
        self.numPartUserDef: int = 0
        self.numParticles: int = 0
        self.numRoundsToBeamParticle: int = 0
        self.numRoundsToBeamSwarm: int = 0
        self.numEvalsForValleyExp: int = 0
        self.cardinalityRefSet: int = 0
        self.nmRestartYesOrNo: int = 0
        self.nmExpandUponRestart: int = 0
        self.nmRotateRandomlyUponRestart: int = 0
        self.nmDoLineSearches: int = 0
        self.nmNumImprovementsBeforeLS: int = 0
        self.nmNumItersWithoutImprTrigLS: int = 0
        self.cmaesPopulationSizeUserDef: int = 0
        self.cmaesPopulationSize: int = 0
        self.limitedMemory: int = 0
        self.numCrossoverPts: int = 0
        self.mutationPts: int = 0
        self.populationSize: int = 0
        self.bitFieldSize: int = 0
        self.numericalDerivMeth: int = 0
        self.maxNumIter: int = 0
        self.itersForImprovement: int = 0
        self.maxNumEval: int = 0
        self.seedingType: int = 0
        self.outputType: int = 0
        self.outputParameters: int = 0
        self.record: int = 0
        self.debug: int = 0
        self.order: float = 0.0
        self.weightMomentum: float = 0.0
        self.weightPersonalBest: float = 0.0
        self.weightLocalBest: float = 0.0
        self.weightGlobalBest: float = 0.0
        self.weightQualityRefSet: float = 0.0
        self.nmExpansionFactor4Restart: float = 0.0
        self.nmComparisonFactLSvsSimpl: float = 0.0
        self.nmWeightForGradient: float = 0.0
        self.minRelImprovement: float = 0.0
        self.invTempPolyExp: float = 0.0
        self.invTempConst: float = 0.0
        self.mutationRate: float = 0.0
        self.stopThrObjective: float = 0.0
        self.thrAbsImprovement: float = 0.0
        self.thrRelImprovement: float = 0.0
        self.gnrl_modif: int = 0
        self.rndSeed: int = 0
        self.param: str = ""
        self.param_ldf: str = ""
        self.root_id: str | None = None
        self.comOptimised: str | None = None
        self.comOptimised2: str | None = None
        self.resIter: str | None = None
        self.ptarget: str | None = None
        self.tmpVals: List[float | None] = list()
        self.imode: List[float | None] = list()
        self.init: List[float | None] = list()
        self.imode_ldf: List[float | None] = list()
        self.init_ldf: List[float | None] = list()
        self.pelm: List[str | None] = list()
        self.pelm_ldf: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComIdent:
        """Read identification vectors, labels, and selected objects.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed identification command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComIdent = super().parse_line(line, header_map)
        obj.tmpVals = parse_dgs_bounded_float_vector(parts, header_map, "tmpVals", len(header_map))
        obj.imode = parse_dgs_bounded_float_vector(parts, header_map, "imode", len(header_map))
        obj.init = parse_dgs_bounded_float_vector(parts, header_map, "init", len(header_map))
        obj.imode_ldf = parse_dgs_bounded_float_vector(parts, header_map, "imode_ldf", len(header_map))
        obj.init_ldf = parse_dgs_bounded_float_vector(parts, header_map, "init_ldf", len(header_map))
        obj.pelm = parse_dgs_reference_vector(parts, header_map, "pelm")
        obj.pelm_ldf = parse_dgs_reference_vector(parts, header_map, "pelm_ldf")
        raw_param: str | None = dgs_get(parts, header_map, "param")
        if raw_param is not None and raw_param != "*":
            obj.param = raw_param
        else:
            pass
        raw_param_ldf: str | None = dgs_get(parts, header_map, "param_ldf")
        if raw_param_ldf is not None and raw_param_ldf != "*":
            obj.param_ldf = raw_param_ldf
        else:
            pass
        return obj
