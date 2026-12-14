# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComBalance(DGSElement):
    """PowerFactory ComBalance command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'objective', 'useRelativeUnbalance', 'method', 'variableLoads', 'variableGens', 'variableBranches', 'fixedSubSt', 'storage', 'numComplModels', 'useOriginalLdf', 'numOuterIter', 'disconnectLoadsAndGens', 'itersForImprovement', 'maxNumIterSimAnn', 'autoInvTempConst', 'invTemperatureGrowth', 'sweepStateSpace', 'sweepLeaves', 'numCrossoverPts', 'mutationPts', 'populationSize', 'seedingType', 'outChangedElts', 'outObjectivePerIter', 'order', 'omitSmallLoadsAndGensThr', 'objectiveAcceptThr', 'stopThrObjective', 'thrImprovement', 'invTempPolyExp', 'invTempConst', 'mutationRate', 'gnrl_modif', 'rndSeed', 'root_id', 'startElm', 'fixedElts', "raw_pfd_payload")
    element_type = "ComBalance"
    properties_list = [
        DgsProperty('ID', 'a:40', 'ID', py_name='ID'),
        DgsProperty('fold_id', 'p', 'fold_id', py_name='fold_id'),
        DgsProperty('loc_name', 'a:80', 'loc_name', py_name='loc_name'),
        DgsProperty('chr_name', 'a:40', 'chr_name', py_name='chr_name'),
        DgsProperty('for_name', 'a:100', 'for_name', py_name='for_name'),
        DgsProperty('dat_src', 'a:6', 'dat_src', py_name='dat_src'),
        DgsProperty('gnrl_modby', 'a:80', 'gnrl_modby', py_name='gnrl_modby'),
        DgsProperty('addoptions', 'a:512', 'addoptions', py_name='addoptions'),
        DgsProperty('iSchemeStatus', 'i', 'iSchemeStatus', py_name='iSchemeStatus'),
        DgsProperty('objective', 'i', 'objective', py_name='objective'),
        DgsProperty('useRelativeUnbalance', 'i', 'useRelativeUnbalance', py_name='useRelativeUnbalance'),
        DgsProperty('method', 'i', 'method', py_name='method'),
        DgsProperty('variableLoads', 'i', 'variableLoads', py_name='variableLoads'),
        DgsProperty('variableGens', 'i', 'variableGens', py_name='variableGens'),
        DgsProperty('variableBranches', 'i', 'variableBranches', py_name='variableBranches'),
        DgsProperty('fixedSubSt', 'i', 'fixedSubSt', py_name='fixedSubSt'),
        DgsProperty('storage', 'i', 'storage', py_name='storage'),
        DgsProperty('numComplModels', 'i', 'numComplModels', py_name='numComplModels'),
        DgsProperty('useOriginalLdf', 'i', 'useOriginalLdf', py_name='useOriginalLdf'),
        DgsProperty('numOuterIter', 'i', 'numOuterIter', py_name='numOuterIter'),
        DgsProperty('disconnectLoadsAndGens', 'i', 'disconnectLoadsAndGens', py_name='disconnectLoadsAndGens'),
        DgsProperty('itersForImprovement', 'i', 'itersForImprovement', py_name='itersForImprovement'),
        DgsProperty('maxNumIterSimAnn', 'i', 'maxNumIterSimAnn', py_name='maxNumIterSimAnn'),
        DgsProperty('autoInvTempConst', 'i', 'autoInvTempConst', py_name='autoInvTempConst'),
        DgsProperty('invTemperatureGrowth', 'i', 'invTemperatureGrowth', py_name='invTemperatureGrowth'),
        DgsProperty('sweepStateSpace', 'i', 'sweepStateSpace', py_name='sweepStateSpace'),
        DgsProperty('sweepLeaves', 'i', 'sweepLeaves', py_name='sweepLeaves'),
        DgsProperty('numCrossoverPts', 'i', 'numCrossoverPts', py_name='numCrossoverPts'),
        DgsProperty('mutationPts', 'i', 'mutationPts', py_name='mutationPts'),
        DgsProperty('populationSize', 'i', 'populationSize', py_name='populationSize'),
        DgsProperty('seedingType', 'i', 'seedingType', py_name='seedingType'),
        DgsProperty('outChangedElts', 'i', 'outChangedElts', py_name='outChangedElts'),
        DgsProperty('outObjectivePerIter', 'i', 'outObjectivePerIter', py_name='outObjectivePerIter'),
        DgsProperty('order', 'r', 'order', py_name='order'),
        DgsProperty('omitSmallLoadsAndGensThr', 'r', 'omitSmallLoadsAndGensThr', py_name='omitSmallLoadsAndGensThr'),
        DgsProperty('objectiveAcceptThr', 'r', 'objectiveAcceptThr', py_name='objectiveAcceptThr'),
        DgsProperty('stopThrObjective', 'r', 'stopThrObjective', py_name='stopThrObjective'),
        DgsProperty('thrImprovement', 'r', 'thrImprovement', py_name='thrImprovement'),
        DgsProperty('invTempPolyExp', 'r', 'invTempPolyExp', py_name='invTempPolyExp'),
        DgsProperty('invTempConst', 'r', 'invTempConst', py_name='invTempConst'),
        DgsProperty('mutationRate', 'r', 'mutationRate', py_name='mutationRate'),
        DgsProperty('gnrl_modif', 'i', 'gnrl_modif', py_name='gnrl_modif'),
        DgsProperty('rndSeed', 'i', 'rndSeed', py_name='rndSeed'),
        DgsProperty('root_id', 'p', 'root_id', py_name='root_id'),
        DgsProperty('startElm', 'p', 'startElm', py_name='startElm'),
        DgsProperty('fixedElts', 'p', 'fixedElts', py_name='fixedElts'),
    ]

    def __init__(self) -> None:
        """Initialize command fields.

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
        self.objective: int = 0
        self.useRelativeUnbalance: int = 0
        self.method: int = 0
        self.variableLoads: int = 0
        self.variableGens: int = 0
        self.variableBranches: int = 0
        self.fixedSubSt: int = 0
        self.storage: int = 0
        self.numComplModels: int = 0
        self.useOriginalLdf: int = 0
        self.numOuterIter: int = 0
        self.disconnectLoadsAndGens: int = 0
        self.itersForImprovement: int = 0
        self.maxNumIterSimAnn: int = 0
        self.autoInvTempConst: int = 0
        self.invTemperatureGrowth: int = 0
        self.sweepStateSpace: int = 0
        self.sweepLeaves: int = 0
        self.numCrossoverPts: int = 0
        self.mutationPts: int = 0
        self.populationSize: int = 0
        self.seedingType: int = 0
        self.outChangedElts: int = 0
        self.outObjectivePerIter: int = 0
        self.order: float = 0.0
        self.omitSmallLoadsAndGensThr: float = 0.0
        self.objectiveAcceptThr: float = 0.0
        self.stopThrObjective: float = 0.0
        self.thrImprovement: float = 0.0
        self.invTempPolyExp: float = 0.0
        self.invTempConst: float = 0.0
        self.mutationRate: float = 0.0
        self.gnrl_modif: int = 0
        self.rndSeed: int = 0
        self.root_id: str | None = None
        self.startElm: str | None = None
        self.fixedElts: str | None = None
        self.raw_pfd_payload: bytes | None = None
