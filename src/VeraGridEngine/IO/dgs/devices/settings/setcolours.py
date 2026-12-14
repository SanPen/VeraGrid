# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class SetColours(DGSElement):
    """PowerFactory project diagram colouring settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'iVoltFrame', 'iVoltType', 'iVoltFeedEnd', 'iLodsFrame', 'iLodSt', 'iLWLoadDep', 'iColSchemeVolt', 'iColSchemeAngl', 'iColSchemeLoad', 'iColSchemeVoltDrop', 'iopt_hcloc', 'iopt_feed', 'iopt_brchcol', 'iopt_brccolonoff', 'iopt_statcol', 'iAngleDiff', 'iVoltAngle', 'iAngleShwOpt', 'iLWToAngDiff', 'colacdc', 'colA', 'colB', 'colC', 'colN', 'colDP1', 'colDP2', 'colSP', 'ignNcol', 'colrel', 'colfuse', 'colctonly', 'colvtonly', 'colctvt', 'coluncbus', 'colstbus', 'col_multzone', 'col_multarea', 'col_multbound', 'i_path', 'iColBb', 'iBbOrdOpt', 'iBbOrder', 'colmesauto', 'colmesmanu', 'colmesout', 'colRecMod', 'colRecAdd', 'colRecTou', 'obsType', 'meaType', 'colUns', 'isColObs', 'colObs', 'colUnobs', 'colUnclear', 'colNotest', 'isColMea', 'colValid', 'colInvalid', 'colSpecific', 'iCubOnly', 'colRedundant', 'phasesToColour', 'colEnerg', 'colNotEarth', 'colNotOutag', 'colNotEarthNotOut', 'colGenNotDer', 'colGenDerNot', 'colCompNotOut', 'colCompWrgOut', 'colDeenGrd', 'colDeenerg', 'colEarthing', 'iVoltVioType', 'rColMaxLod', 'rColMaxVLim', 'rColMinVLim', 'iColVDropLim', 'iColVRiseLim', 'iColFVDropLim', 'iColFVRiseLim', 'iColFVBothLim', 'iAdptLWVoltLoadVio', 'iAdaptLW29', 'iVoltVioFeedEnd', 'iLodSt1', 'iBBSolid', 'iBBSolidCon', 'iBBIsolated', 'iBBIsoCon', 'iBBIsoBg', 'iBBOtherOperator', 'iBBOther', 'iCmpNodCol', 'colNotOut', 'colWrgOut', 'iAdaptLW31', 'iOvrLodThCol', 'iOvrLodItCol', 'iAdaptLW32', 'iColOutOfCalc', 'iColDeEnerg', 'iColInactive', 'col_cbk', 'col_dct', 'col_sdc', 'col_swt', 'colFeederAlarm', 'iLwFeederAlarm', 'iColSchemeYear', 'iLWCrossSec', 'iMaxLWCrossSec', 'iColSchemeCrossSec', 'iShwHostingCol', 'iShwHostingLim', 'iColSchemeHcP', 'col_pow0', 'col_pow1', 'col_pow2', 'col_nores', 'colFeeders', 'iIdealFOR', 'iColSchemeFOR', 'iIdealFOD', 'iColSchemeFOD', 'iColSchemeLPIF', 'iColSchemeLPIT', 'iColSchemeAID', 'iColSchemeLPENS', 'percentageSAIFI', 'iColSchemeC_SAIFI', 'iColSchemeC_SAIDI', 'percentageSAIDI', 'iColSchemeC_ENS', 'percentageENS', 'iColSchemeC_EIC', 'percentageEIC', 'iAccordingToTrf', 'col_omrrcs', 'col_nolevel', 'col_level1', 'col_level2', 'col_level3', 'ConreqAppr', 'ConreqNotAppr', 'ConreqNA', 'iEstType', 'iStoVavg', 'iStoLodAvg', 'iStoLWLoadDep', 'iColSchemStoLdf', 'iStoVmax', 'iStoLodMax', 'iStoVstd', 'iStoLodStd', 'iStoVProb', 'iStoVlType', 'iStoVhType', 'iStoLdProb', 'iStoLdhType', 'iRedispType', 'iValueType', 'iColSchemUc', 'colPerfRest', 'colRestWithViol', 'colIncomplRest', 'colViolAndIncomplRest', 'iColPlannedOut', 'maxLineWidth', 'vmin', 'vmax', 'iOvrLodThVal', 'iOvrLodItVal', 'maxVoltageLevel', 'rStoVll', 'rStoVl1', 'rStoVl2', 'rStoVhg', 'rStoVh1', 'rStoVh2', 'rStoLdhg', 'rStoLdh1', 'rStoLdh2', 'gnrl_modif', 'iErrCode', 'root_id', 'defCol', 'diagramDefaultPalette', 'tripcol', 'iBBCol', 'triprg', 'rLLVRanges', 'rLLVCols', 'rLLVRangesHc', 'rLLVColsHc', 'rHLVRanges', 'rHLVCols', 'rHLVRangesHc', 'rHLVColsHc', 'rVDropRanges', 'rVDropCols', 'rVRiseRanges', 'rVRiseCols', 'rLodRanges', 'rLodCols', 'rLodStRngs', 'rLodStCols', 'rVolUnblRngs', 'rVolUnblCols', 'rHostPowRngsLd', 'rHostPowColsLd', 'rHostPowRngsNd', 'rHostPowColsNd', 'rHostPowRngsMax', 'rHostPowColsMax', 'rHostPowRngsMin', 'rHostPowColsMin', 'rHostPowRngsAvg', 'rHostPowColsAvg', 'rHostLodRngs', 'rHostLodCols', 'rLodIpRgs', 'rLodIpCols', 'rLodItRgs', 'rLodItCols', 'rVLevs', 'rVLevCols', 'rVRgs', 'rVRgsCols', 'rAngDiff', 'rAngDiffCol', 'rVolAnglLow', 'rVolAnglColLow', 'rVolAnglLowAbs', 'rVolAnglColLowAbs', 'rVolAnglUp', 'rVolAnglColUp', 'rVolAnglUpAbs', 'rVolAnglColUpAbs', 'rYearRanges', 'rYearCols', 'rCSecRanges', 'rCSecCols', 'rFORRanges', 'rFORCols', 'rFODRanges', 'rFODCols', 'rLPIFRanges', 'rLPIFCols', 'rLPITRanges', 'rLPITCols', 'rAIDRanges', 'rAIDCols', 'rLPENSRanges', 'rLPENSCols', 'rC_SAIFIRanges', 'rC_SAIFICols', 'rCpSAIFIRanges', 'rCpSAIFICols', 'rC_SAIDIRanges', 'rC_SAIDICols', 'rCpSAIDIRanges', 'rCpSAIDICols', 'rC_ENSRanges', 'rC_ENSCols', 'rCpENSRanges', 'rCpENSCols', 'rC_EICRanges', 'rC_EICCols', 'rCpEICRanges', 'rCpEICCols', 'rEnergyRanges', 'rEnergyColours', 'rArcEnergyRanges', 'rArcEnergyColours', 'rCategoryColours', 'rStoLLVavg', 'rStoLLVavgC', 'rStoHLVavg', 'rStoHLVavgC', 'rStoLodAvg', 'rStoLodAvgC', 'rStoLLVmax', 'rStoLLVmaxC', 'rStoHLVmax', 'rStoHLVmaxC', 'rStoLodMax', 'rStoLodMaxC', 'rStoHLVstd', 'rStoHLVstdC', 'rStoLodStd', 'rStoLodStdC', 'rStoVlProb', 'rStoVlProbC', 'rStoVhProb', 'rStoVhProbC', 'rStoLdProb', 'rStoLdProbC', 'rDispSgl', 'rDispSglC', 'rDispSta', 'rDispStaC', 'rSumDispSgl', 'rSumDispSglC', 'rSumDispSta', 'rSumDispStaC', 'rDispSglCost', 'rDispSglCostC', 'rDispStaCost', 'rDispStaCostC', 'rSDispSglCost', 'rSDispSglCostC', 'rSDispStaCost', 'rSDispStaCostC', 'pBoundary', 'raw_pfd_payload',)
    element_type = "SetColours"
    vector_names = ('tripcol', 'iBBCol', 'triprg', 'rLLVRanges', 'rLLVCols', 'rLLVRangesHc', 'rLLVColsHc', 'rHLVRanges', 'rHLVCols', 'rHLVRangesHc', 'rHLVColsHc', 'rVDropRanges', 'rVDropCols', 'rVRiseRanges', 'rVRiseCols', 'rLodRanges', 'rLodCols', 'rLodStRngs', 'rLodStCols', 'rVolUnblRngs', 'rVolUnblCols', 'rHostPowRngsLd', 'rHostPowColsLd', 'rHostPowRngsNd', 'rHostPowColsNd', 'rHostPowRngsMax', 'rHostPowColsMax', 'rHostPowRngsMin', 'rHostPowColsMin', 'rHostPowRngsAvg', 'rHostPowColsAvg', 'rHostLodRngs', 'rHostLodCols', 'rLodIpRgs', 'rLodIpCols', 'rLodItRgs', 'rLodItCols', 'rVLevs', 'rVLevCols', 'rVRgs', 'rVRgsCols', 'rAngDiff', 'rAngDiffCol', 'rVolAnglLow', 'rVolAnglColLow', 'rVolAnglLowAbs', 'rVolAnglColLowAbs', 'rVolAnglUp', 'rVolAnglColUp', 'rVolAnglUpAbs', 'rVolAnglColUpAbs', 'rYearRanges', 'rYearCols', 'rCSecRanges', 'rCSecCols', 'rFORRanges', 'rFORCols', 'rFODRanges', 'rFODCols', 'rLPIFRanges', 'rLPIFCols', 'rLPITRanges', 'rLPITCols', 'rAIDRanges', 'rAIDCols', 'rLPENSRanges', 'rLPENSCols', 'rC_SAIFIRanges', 'rC_SAIFICols', 'rCpSAIFIRanges', 'rCpSAIFICols', 'rC_SAIDIRanges', 'rC_SAIDICols', 'rCpSAIDIRanges', 'rCpSAIDICols', 'rC_ENSRanges', 'rC_ENSCols', 'rCpENSRanges', 'rCpENSCols', 'rC_EICRanges', 'rC_EICCols', 'rCpEICRanges', 'rCpEICCols', 'rEnergyRanges', 'rEnergyColours', 'rArcEnergyRanges', 'rArcEnergyColours', 'rCategoryColours', 'rStoLLVavg', 'rStoLLVavgC', 'rStoHLVavg', 'rStoHLVavgC', 'rStoLodAvg', 'rStoLodAvgC', 'rStoLLVmax', 'rStoLLVmaxC', 'rStoHLVmax', 'rStoHLVmaxC', 'rStoLodMax', 'rStoLodMaxC', 'rStoHLVstd', 'rStoHLVstdC', 'rStoLodStd', 'rStoLodStdC', 'rStoVlProb', 'rStoVlProbC', 'rStoVhProb', 'rStoVhProbC', 'rStoLdProb', 'rStoLdProbC', 'rDispSgl', 'rDispSglC', 'rDispSta', 'rDispStaC', 'rSumDispSgl', 'rSumDispSglC', 'rSumDispSta', 'rSumDispStaC', 'rDispSglCost', 'rDispSglCostC', 'rDispStaCost', 'rDispStaCostC', 'rSDispSglCost', 'rSDispSglCostC', 'rSDispStaCost', 'rSDispStaCostC')
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('iVoltFrame', 101), ('iVoltType', 101), ('iVoltFeedEnd', 101), ('iLodsFrame', 101), ('iLodSt', 101), ('iLWLoadDep', 101), ('iColSchemeVolt', 101), ('iColSchemeAngl', 101), ('iColSchemeLoad', 101), ('iColSchemeVoltDrop', 101), ('iopt_hcloc', 101), ('iopt_feed', 101), ('iopt_brchcol', 101), ('iopt_brccolonoff', 101), ('iopt_statcol', 101), ('iAngleDiff', 101), ('iVoltAngle', 101), ('iAngleShwOpt', 101), ('iLWToAngDiff', 101), ('colacdc', 101), ('colA', 101), ('colB', 101), ('colC', 101), ('colN', 101), ('colDP1', 101), ('colDP2', 101), ('colSP', 101), ('ignNcol', 101), ('colrel', 101), ('colfuse', 101), ('colctonly', 101), ('colvtonly', 101), ('colctvt', 101), ('coluncbus', 101), ('colstbus', 101), ('col_multzone', 101), ('col_multarea', 101), ('col_multbound', 101), ('i_path', 101), ('iColBb', 101), ('iBbOrdOpt', 101), ('iBbOrder', 101), ('colmesauto', 101), ('colmesmanu', 101), ('colmesout', 101), ('colRecMod', 101), ('colRecAdd', 101), ('colRecTou', 101), ('obsType', 101), ('meaType', 101), ('colUns', 101), ('isColObs', 101), ('colObs', 101), ('colUnobs', 101), ('colUnclear', 101), ('colNotest', 101), ('isColMea', 101), ('colValid', 101), ('colInvalid', 101), ('colSpecific', 101), ('iCubOnly', 101), ('colRedundant', 101), ('phasesToColour', 101), ('colEnerg', 101), ('colNotEarth', 101), ('colNotOutag', 101), ('colNotEarthNotOut', 101), ('colGenNotDer', 101), ('colGenDerNot', 101), ('colCompNotOut', 101), ('colCompWrgOut', 101), ('colDeenGrd', 101), ('colDeenerg', 101), ('colEarthing', 101), ('iVoltVioType', 101), ('rColMaxLod', 101), ('rColMaxVLim', 101), ('rColMinVLim', 101), ('iColVDropLim', 101), ('iColVRiseLim', 101), ('iColFVDropLim', 101), ('iColFVRiseLim', 101), ('iColFVBothLim', 101), ('iAdptLWVoltLoadVio', 101), ('iAdaptLW29', 101), ('iVoltVioFeedEnd', 101), ('iLodSt1', 101), ('iBBSolid', 101), ('iBBSolidCon', 101), ('iBBIsolated', 101), ('iBBIsoCon', 101), ('iBBIsoBg', 101), ('iBBOtherOperator', 101), ('iBBOther', 101), ('iCmpNodCol', 101), ('colNotOut', 101), ('colWrgOut', 101), ('iAdaptLW31', 101), ('iOvrLodThCol', 101), ('iOvrLodItCol', 101), ('iAdaptLW32', 101), ('iColOutOfCalc', 101), ('iColDeEnerg', 101), ('iColInactive', 101), ('col_cbk', 101), ('col_dct', 101), ('col_sdc', 101), ('col_swt', 101), ('colFeederAlarm', 101), ('iLwFeederAlarm', 101), ('iColSchemeYear', 101), ('iLWCrossSec', 101), ('iMaxLWCrossSec', 101), ('iColSchemeCrossSec', 101), ('iShwHostingCol', 101), ('iShwHostingLim', 101), ('iColSchemeHcP', 101), ('col_pow0', 101), ('col_pow1', 101), ('col_pow2', 101), ('col_nores', 101), ('colFeeders', 101), ('iIdealFOR', 101), ('iColSchemeFOR', 101), ('iIdealFOD', 101), ('iColSchemeFOD', 101), ('iColSchemeLPIF', 101), ('iColSchemeLPIT', 101), ('iColSchemeAID', 101), ('iColSchemeLPENS', 101), ('percentageSAIFI', 101), ('iColSchemeC_SAIFI', 101), ('iColSchemeC_SAIDI', 101), ('percentageSAIDI', 101), ('iColSchemeC_ENS', 101), ('percentageENS', 101), ('iColSchemeC_EIC', 101), ('percentageEIC', 101), ('iAccordingToTrf', 101), ('col_omrrcs', 101), ('col_nolevel', 101), ('col_level1', 101), ('col_level2', 101), ('col_level3', 101), ('ConreqAppr', 101), ('ConreqNotAppr', 101), ('ConreqNA', 101), ('iEstType', 101), ('iStoVavg', 101), ('iStoLodAvg', 101), ('iStoLWLoadDep', 101), ('iColSchemStoLdf', 101), ('iStoVmax', 101), ('iStoLodMax', 101), ('iStoVstd', 101), ('iStoLodStd', 101), ('iStoVProb', 101), ('iStoVlType', 101), ('iStoVhType', 101), ('iStoLdProb', 101), ('iStoLdhType', 101), ('iRedispType', 101), ('iValueType', 101), ('iColSchemUc', 101), ('colPerfRest', 101), ('colRestWithViol', 101), ('colIncomplRest', 101), ('colViolAndIncomplRest', 101), ('iColPlannedOut', 101), ('tripcol', 201), ('iBBCol', 201), ('maxLineWidth', 102), ('vmin', 102), ('vmax', 102), ('iOvrLodThVal', 102), ('iOvrLodItVal', 102), ('maxVoltageLevel', 102), ('triprg', 202), ('rStoVll', 103), ('rStoVl1', 103), ('rStoVl2', 103), ('rStoVhg', 103), ('rStoVh1', 103), ('rStoVh2', 103), ('rStoLdhg', 103), ('rStoLdh1', 103), ('rStoLdh2', 103), ('gnrl_modif', 104), ('iErrCode', 104), ('rLLVRanges', 300), ('rLLVCols', 300), ('rLLVRangesHc', 300), ('rLLVColsHc', 300), ('rHLVRanges', 300), ('rHLVCols', 300), ('rHLVRangesHc', 300), ('rHLVColsHc', 300), ('rVDropRanges', 300), ('rVDropCols', 300), ('rVRiseRanges', 300), ('rVRiseCols', 300), ('rLodRanges', 300), ('rLodCols', 300), ('rLodStRngs', 300), ('rLodStCols', 300), ('rVolUnblRngs', 300), ('rVolUnblCols', 300), ('rHostPowRngsLd', 300), ('rHostPowColsLd', 300), ('rHostPowRngsNd', 300), ('rHostPowColsNd', 300), ('rHostPowRngsMax', 300), ('rHostPowColsMax', 300), ('rHostPowRngsMin', 300), ('rHostPowColsMin', 300), ('rHostPowRngsAvg', 300), ('rHostPowColsAvg', 300), ('rHostLodRngs', 300), ('rHostLodCols', 300), ('rLodIpRgs', 300), ('rLodIpCols', 300), ('rLodItRgs', 300), ('rLodItCols', 300), ('rVLevs', 300), ('rVLevCols', 300), ('rVRgs', 300), ('rVRgsCols', 300), ('rAngDiff', 300), ('rAngDiffCol', 300), ('rVolAnglLow', 300), ('rVolAnglColLow', 300), ('rVolAnglLowAbs', 300), ('rVolAnglColLowAbs', 300), ('rVolAnglUp', 300), ('rVolAnglColUp', 300), ('rVolAnglUpAbs', 300), ('rVolAnglColUpAbs', 300), ('rYearRanges', 300), ('rYearCols', 300), ('rCSecRanges', 300), ('rCSecCols', 300), ('rFORRanges', 300), ('rFORCols', 300), ('rFODRanges', 300), ('rFODCols', 300), ('rLPIFRanges', 300), ('rLPIFCols', 300), ('rLPITRanges', 300), ('rLPITCols', 300), ('rAIDRanges', 300), ('rAIDCols', 300), ('rLPENSRanges', 300), ('rLPENSCols', 300), ('rC_SAIFIRanges', 300), ('rC_SAIFICols', 300), ('rCpSAIFIRanges', 300), ('rCpSAIFICols', 300), ('rC_SAIDIRanges', 300), ('rC_SAIDICols', 300), ('rCpSAIDIRanges', 300), ('rCpSAIDICols', 300), ('rC_ENSRanges', 300), ('rC_ENSCols', 300), ('rCpENSRanges', 300), ('rCpENSCols', 300), ('rC_EICRanges', 300), ('rC_EICCols', 300), ('rCpEICRanges', 300), ('rCpEICCols', 300), ('rEnergyRanges', 300), ('rEnergyColours', 300), ('rArcEnergyRanges', 300), ('rArcEnergyColours', 300), ('rCategoryColours', 300), ('rStoLLVavg', 300), ('rStoLLVavgC', 300), ('rStoHLVavg', 300), ('rStoHLVavgC', 300), ('rStoLodAvg', 300), ('rStoLodAvgC', 300), ('rStoLLVmax', 300), ('rStoLLVmaxC', 300), ('rStoHLVmax', 300), ('rStoHLVmaxC', 300), ('rStoLodMax', 300), ('rStoLodMaxC', 300), ('rStoHLVstd', 300), ('rStoHLVstdC', 300), ('rStoLodStd', 300), ('rStoLodStdC', 300), ('rStoVlProb', 300), ('rStoVlProbC', 300), ('rStoVhProb', 300), ('rStoVhProbC', 300), ('rStoLdProb', 300), ('rStoLdProbC', 300), ('rDispSgl', 300), ('rDispSglC', 300), ('rDispSta', 300), ('rDispStaC', 300), ('rSumDispSgl', 300), ('rSumDispSglC', 300), ('rSumDispSta', 300), ('rSumDispStaC', 300), ('rDispSglCost', 300), ('rDispSglCostC', 300), ('rDispStaCost', 300), ('rDispStaCostC', 300), ('rSDispSglCost', 300), ('rSDispSglCostC', 300), ('rSDispStaCost', 300), ('rSDispStaCostC', 300), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('defCol', 400), ('diagramDefaultPalette', 400), ('pBoundary', 401), ('charact', 500), ('contents', 500)]
    pfd_legacy_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('iVoltFrame', 101), ('iVoltType', 101), ('iVoltFeedEnd', 101), ('iLodsFrame', 101), ('iLodSt', 101), ('iLWLoadDep', 101), ('iColSchemeVolt', 101), ('iColSchemeAngl', 101), ('iColSchemeLoad', 101), ('iColSchemeVoltDrop', 101), ('iopt_hcloc', 101), ('iopt_feed', 101), ('iopt_brchcol', 101), ('iopt_brccolonoff', 101), ('iopt_statcol', 101), ('iAngleDiff', 101), ('iVoltAngle', 101), ('iAngleShwOpt', 101), ('iLWToAngDiff', 101), ('colacdc', 101), ('colA', 101), ('colB', 101), ('colC', 101), ('colN', 101), ('colDP1', 101), ('colDP2', 101), ('colSP', 101), ('ignNcol', 101), ('colrel', 101), ('colfuse', 101), ('colctonly', 101), ('colvtonly', 101), ('colctvt', 101), ('coluncbus', 101), ('colstbus', 101), ('col_multzone', 101), ('col_multarea', 101), ('col_multbound', 101), ('i_path', 101), ('iColBb', 101), ('iBbOrdOpt', 101), ('iBbOrder', 101), ('colmesauto', 101), ('colmesmanu', 101), ('colmesout', 101), ('colRecMod', 101), ('colRecAdd', 101), ('colRecTou', 101), ('obsType', 101), ('meaType', 101), ('colUns', 101), ('isColObs', 101), ('colObs', 101), ('colUnobs', 101), ('colUnclear', 101), ('colNotest', 101), ('isColMea', 101), ('colValid', 101), ('colInvalid', 101), ('colSpecific', 101), ('iCubOnly', 101), ('colRedundant', 101), ('phasesToColour', 101), ('colEnerg', 101), ('colNotEarth', 101), ('colNotOutag', 101), ('colNotEarthNotOut', 101), ('colGenNotDer', 101), ('colGenDerNot', 101), ('colCompNotOut', 101), ('colCompWrgOut', 101), ('colDeenGrd', 101), ('colDeenerg', 101), ('colEarthing', 101), ('iVoltVioType', 101), ('rColMaxLod', 101), ('rColMaxVLim', 101), ('rColMinVLim', 101), ('iColVDropLim', 101), ('iColVRiseLim', 101), ('iColFVDropLim', 101), ('iColFVRiseLim', 101), ('iColFVBothLim', 101), ('iAdptLWVoltLoadVio', 101), ('iAdaptLW29', 101), ('iVoltVioFeedEnd', 101), ('iLodSt1', 101), ('iBBSolid', 101), ('iBBSolidCon', 101), ('iBBIsolated', 101), ('iBBIsoCon', 101), ('iBBIsoBg', 101), ('iBBOtherOperator', 101), ('iBBOther', 101), ('iCmpNodCol', 101), ('colNotOut', 101), ('colWrgOut', 101), ('iAdaptLW31', 101), ('iOvrLodThCol', 101), ('iOvrLodItCol', 101), ('iAdaptLW32', 101), ('iColOutOfCalc', 101), ('iColDeEnerg', 101), ('iColInactive', 101), ('col_cbk', 101), ('col_dct', 101), ('col_sdc', 101), ('col_swt', 101), ('colFeederAlarm', 101), ('iLwFeederAlarm', 101), ('iColSchemeYear', 101), ('iLWCrossSec', 101), ('iMaxLWCrossSec', 101), ('iColSchemeCrossSec', 101), ('iShwHostingCol', 101), ('iShwHostingLim', 101), ('iColSchemeHcP', 101), ('col_pow0', 101), ('col_pow1', 101), ('col_pow2', 101), ('col_nores', 101), ('colFeeders', 101), ('iIdealFOR', 101), ('iColSchemeFOR', 101), ('iIdealFOD', 101), ('iColSchemeFOD', 101), ('iColSchemeLPIF', 101), ('iColSchemeLPIT', 101), ('iColSchemeAID', 101), ('iColSchemeLPENS', 101), ('percentageSAIFI', 101), ('iColSchemeC_SAIFI', 101), ('iColSchemeC_SAIDI', 101), ('percentageSAIDI', 101), ('iColSchemeC_ENS', 101), ('percentageENS', 101), ('iColSchemeC_EIC', 101), ('percentageEIC', 101), ('iAccordingToTrf', 101), ('col_omrrcs', 101), ('col_nolevel', 101), ('col_level1', 101), ('col_level2', 101), ('col_level3', 101), ('ConreqAppr', 101), ('ConreqNotAppr', 101), ('ConreqNA', 101), ('iEstType', 101), ('iStoVavg', 101), ('iStoLodAvg', 101), ('iStoLWLoadDep', 101), ('iColSchemStoLdf', 101), ('iStoVmax', 101), ('iStoLodMax', 101), ('iStoVstd', 101), ('iStoLodStd', 101), ('iStoVProb', 101), ('iStoVlType', 101), ('iStoVhType', 101), ('iStoLdProb', 101), ('iStoLdhType', 101), ('iRedispType', 101), ('iValueType', 101), ('iColSchemUc', 101), ('iColPlannedOut', 101), ('tripcol', 201), ('iBBCol', 201), ('maxLineWidth', 102), ('vmin', 102), ('vmax', 102), ('iOvrLodThVal', 102), ('iOvrLodItVal', 102), ('maxVoltageLevel', 102), ('triprg', 202), ('rStoVll', 103), ('rStoVl1', 103), ('rStoVl2', 103), ('rStoVhg', 103), ('rStoVh1', 103), ('rStoVh2', 103), ('rStoLdhg', 103), ('rStoLdh1', 103), ('rStoLdh2', 103), ('gnrl_modif', 104), ('iErrCode', 104), ('rLLVRanges', 300), ('rLLVCols', 300), ('rLLVRangesHc', 300), ('rLLVColsHc', 300), ('rHLVRanges', 300), ('rHLVCols', 300), ('rHLVRangesHc', 300), ('rHLVColsHc', 300), ('rVDropRanges', 300), ('rVDropCols', 300), ('rVRiseRanges', 300), ('rVRiseCols', 300), ('rLodRanges', 300), ('rLodCols', 300), ('rLodStRngs', 300), ('rLodStCols', 300), ('rVolUnblRngs', 300), ('rVolUnblCols', 300), ('rHostPowRngsLd', 300), ('rHostPowColsLd', 300), ('rHostPowRngsNd', 300), ('rHostPowColsNd', 300), ('rHostPowRngsMax', 300), ('rHostPowColsMax', 300), ('rHostPowRngsMin', 300), ('rHostPowColsMin', 300), ('rHostPowRngsAvg', 300), ('rHostPowColsAvg', 300), ('rHostLodRngs', 300), ('rHostLodCols', 300), ('rLodIpRgs', 300), ('rLodIpCols', 300), ('rLodItRgs', 300), ('rLodItCols', 300), ('rVLevs', 300), ('rVLevCols', 300), ('rVRgs', 300), ('rVRgsCols', 300), ('rAngDiff', 300), ('rAngDiffCol', 300), ('rVolAnglLow', 300), ('rVolAnglColLow', 300), ('rVolAnglLowAbs', 300), ('rVolAnglColLowAbs', 300), ('rVolAnglUp', 300), ('rVolAnglColUp', 300), ('rVolAnglUpAbs', 300), ('rVolAnglColUpAbs', 300), ('rYearRanges', 300), ('rYearCols', 300), ('rCSecRanges', 300), ('rCSecCols', 300), ('rFORRanges', 300), ('rFORCols', 300), ('rFODRanges', 300), ('rFODCols', 300), ('rLPIFRanges', 300), ('rLPIFCols', 300), ('rLPITRanges', 300), ('rLPITCols', 300), ('rAIDRanges', 300), ('rAIDCols', 300), ('rLPENSRanges', 300), ('rLPENSCols', 300), ('rC_SAIFIRanges', 300), ('rC_SAIFICols', 300), ('rCpSAIFIRanges', 300), ('rCpSAIFICols', 300), ('rC_SAIDIRanges', 300), ('rC_SAIDICols', 300), ('rCpSAIDIRanges', 300), ('rCpSAIDICols', 300), ('rC_ENSRanges', 300), ('rC_ENSCols', 300), ('rCpENSRanges', 300), ('rCpENSCols', 300), ('rC_EICRanges', 300), ('rC_EICCols', 300), ('rCpEICRanges', 300), ('rCpEICCols', 300), ('rEnergyRanges', 300), ('rEnergyColours', 300), ('rArcEnergyRanges', 300), ('rArcEnergyColours', 300), ('rCategoryColours', 300), ('rStoLLVavg', 300), ('rStoLLVavgC', 300), ('rStoHLVavg', 300), ('rStoHLVavgC', 300), ('rStoLodAvg', 300), ('rStoLodAvgC', 300), ('rStoLLVmax', 300), ('rStoLLVmaxC', 300), ('rStoHLVmax', 300), ('rStoHLVmaxC', 300), ('rStoLodMax', 300), ('rStoLodMaxC', 300), ('rStoHLVstd', 300), ('rStoHLVstdC', 300), ('rStoLodStd', 300), ('rStoLodStdC', 300), ('rStoVlProb', 300), ('rStoVlProbC', 300), ('rStoVhProb', 300), ('rStoVhProbC', 300), ('rStoLdProb', 300), ('rStoLdProbC', 300), ('rDispSgl', 300), ('rDispSglC', 300), ('rDispSta', 300), ('rDispStaC', 300), ('rSumDispSgl', 300), ('rSumDispSglC', 300), ('rSumDispSta', 300), ('rSumDispStaC', 300), ('rDispSglCost', 300), ('rDispSglCostC', 300), ('rDispStaCost', 300), ('rDispStaCostC', 300), ('rSDispSglCost', 300), ('rSDispSglCostC', 300), ('rSDispStaCost', 300), ('rSDispStaCostC', 300), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('defCol', 400), ('diagramDefaultPalette', 400), ('pBoundary', 401), ('charact', 500), ('contents', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iVoltFrame", "i", "iVoltFrame", py_name="iVoltFrame"),
        DgsProperty("iVoltType", "i", "iVoltType", py_name="iVoltType"),
        DgsProperty("iVoltFeedEnd", "i", "iVoltFeedEnd", py_name="iVoltFeedEnd"),
        DgsProperty("iLodsFrame", "i", "iLodsFrame", py_name="iLodsFrame"),
        DgsProperty("iLodSt", "i", "iLodSt", py_name="iLodSt"),
        DgsProperty("iLWLoadDep", "i", "iLWLoadDep", py_name="iLWLoadDep"),
        DgsProperty("iColSchemeVolt", "i", "iColSchemeVolt", py_name="iColSchemeVolt"),
        DgsProperty("iColSchemeAngl", "i", "iColSchemeAngl", py_name="iColSchemeAngl"),
        DgsProperty("iColSchemeLoad", "i", "iColSchemeLoad", py_name="iColSchemeLoad"),
        DgsProperty("iColSchemeVoltDrop", "i", "iColSchemeVoltDrop", py_name="iColSchemeVoltDrop"),
        DgsProperty("iopt_hcloc", "i", "iopt_hcloc", py_name="iopt_hcloc"),
        DgsProperty("iopt_feed", "i", "iopt_feed", py_name="iopt_feed"),
        DgsProperty("iopt_brchcol", "i", "iopt_brchcol", py_name="iopt_brchcol"),
        DgsProperty("iopt_brccolonoff", "i", "iopt_brccolonoff", py_name="iopt_brccolonoff"),
        DgsProperty("iopt_statcol", "i", "iopt_statcol", py_name="iopt_statcol"),
        DgsProperty("iAngleDiff", "i", "iAngleDiff", py_name="iAngleDiff"),
        DgsProperty("iVoltAngle", "i", "iVoltAngle", py_name="iVoltAngle"),
        DgsProperty("iAngleShwOpt", "i", "iAngleShwOpt", py_name="iAngleShwOpt"),
        DgsProperty("iLWToAngDiff", "i", "iLWToAngDiff", py_name="iLWToAngDiff"),
        DgsProperty("colacdc", "i", "colacdc", py_name="colacdc"),
        DgsProperty("colA", "i", "colA", py_name="colA"),
        DgsProperty("colB", "i", "colB", py_name="colB"),
        DgsProperty("colC", "i", "colC", py_name="colC"),
        DgsProperty("colN", "i", "colN", py_name="colN"),
        DgsProperty("colDP1", "i", "colDP1", py_name="colDP1"),
        DgsProperty("colDP2", "i", "colDP2", py_name="colDP2"),
        DgsProperty("colSP", "i", "colSP", py_name="colSP"),
        DgsProperty("ignNcol", "i", "ignNcol", py_name="ignNcol"),
        DgsProperty("colrel", "i", "colrel", py_name="colrel"),
        DgsProperty("colfuse", "i", "colfuse", py_name="colfuse"),
        DgsProperty("colctonly", "i", "colctonly", py_name="colctonly"),
        DgsProperty("colvtonly", "i", "colvtonly", py_name="colvtonly"),
        DgsProperty("colctvt", "i", "colctvt", py_name="colctvt"),
        DgsProperty("coluncbus", "i", "coluncbus", py_name="coluncbus"),
        DgsProperty("colstbus", "i", "colstbus", py_name="colstbus"),
        DgsProperty("col_multzone", "i", "col_multzone", py_name="col_multzone"),
        DgsProperty("col_multarea", "i", "col_multarea", py_name="col_multarea"),
        DgsProperty("col_multbound", "i", "col_multbound", py_name="col_multbound"),
        DgsProperty("i_path", "i", "i_path", py_name="i_path"),
        DgsProperty("iColBb", "i", "iColBb", py_name="iColBb"),
        DgsProperty("iBbOrdOpt", "i", "iBbOrdOpt", py_name="iBbOrdOpt"),
        DgsProperty("iBbOrder", "i", "iBbOrder", py_name="iBbOrder"),
        DgsProperty("colmesauto", "i", "colmesauto", py_name="colmesauto"),
        DgsProperty("colmesmanu", "i", "colmesmanu", py_name="colmesmanu"),
        DgsProperty("colmesout", "i", "colmesout", py_name="colmesout"),
        DgsProperty("colRecMod", "i", "colRecMod", py_name="colRecMod"),
        DgsProperty("colRecAdd", "i", "colRecAdd", py_name="colRecAdd"),
        DgsProperty("colRecTou", "i", "colRecTou", py_name="colRecTou"),
        DgsProperty("obsType", "i", "obsType", py_name="obsType"),
        DgsProperty("meaType", "i", "meaType", py_name="meaType"),
        DgsProperty("colUns", "i", "colUns", py_name="colUns"),
        DgsProperty("isColObs", "i", "isColObs", py_name="isColObs"),
        DgsProperty("colObs", "i", "colObs", py_name="colObs"),
        DgsProperty("colUnobs", "i", "colUnobs", py_name="colUnobs"),
        DgsProperty("colUnclear", "i", "colUnclear", py_name="colUnclear"),
        DgsProperty("colNotest", "i", "colNotest", py_name="colNotest"),
        DgsProperty("isColMea", "i", "isColMea", py_name="isColMea"),
        DgsProperty("colValid", "i", "colValid", py_name="colValid"),
        DgsProperty("colInvalid", "i", "colInvalid", py_name="colInvalid"),
        DgsProperty("colSpecific", "i", "colSpecific", py_name="colSpecific"),
        DgsProperty("iCubOnly", "i", "iCubOnly", py_name="iCubOnly"),
        DgsProperty("colRedundant", "i", "colRedundant", py_name="colRedundant"),
        DgsProperty("phasesToColour", "i", "phasesToColour", py_name="phasesToColour"),
        DgsProperty("colEnerg", "i", "colEnerg", py_name="colEnerg"),
        DgsProperty("colNotEarth", "i", "colNotEarth", py_name="colNotEarth"),
        DgsProperty("colNotOutag", "i", "colNotOutag", py_name="colNotOutag"),
        DgsProperty("colNotEarthNotOut", "i", "colNotEarthNotOut", py_name="colNotEarthNotOut"),
        DgsProperty("colGenNotDer", "i", "colGenNotDer", py_name="colGenNotDer"),
        DgsProperty("colGenDerNot", "i", "colGenDerNot", py_name="colGenDerNot"),
        DgsProperty("colCompNotOut", "i", "colCompNotOut", py_name="colCompNotOut"),
        DgsProperty("colCompWrgOut", "i", "colCompWrgOut", py_name="colCompWrgOut"),
        DgsProperty("colDeenGrd", "i", "colDeenGrd", py_name="colDeenGrd"),
        DgsProperty("colDeenerg", "i", "colDeenerg", py_name="colDeenerg"),
        DgsProperty("colEarthing", "i", "colEarthing", py_name="colEarthing"),
        DgsProperty("iVoltVioType", "i", "iVoltVioType", py_name="iVoltVioType"),
        DgsProperty("rColMaxLod", "i", "rColMaxLod", py_name="rColMaxLod"),
        DgsProperty("rColMaxVLim", "i", "rColMaxVLim", py_name="rColMaxVLim"),
        DgsProperty("rColMinVLim", "i", "rColMinVLim", py_name="rColMinVLim"),
        DgsProperty("iColVDropLim", "i", "iColVDropLim", py_name="iColVDropLim"),
        DgsProperty("iColVRiseLim", "i", "iColVRiseLim", py_name="iColVRiseLim"),
        DgsProperty("iColFVDropLim", "i", "iColFVDropLim", py_name="iColFVDropLim"),
        DgsProperty("iColFVRiseLim", "i", "iColFVRiseLim", py_name="iColFVRiseLim"),
        DgsProperty("iColFVBothLim", "i", "iColFVBothLim", py_name="iColFVBothLim"),
        DgsProperty("iAdptLWVoltLoadVio", "i", "iAdptLWVoltLoadVio", py_name="iAdptLWVoltLoadVio"),
        DgsProperty("iAdaptLW29", "i", "iAdaptLW29", py_name="iAdaptLW29"),
        DgsProperty("iVoltVioFeedEnd", "i", "iVoltVioFeedEnd", py_name="iVoltVioFeedEnd"),
        DgsProperty("iLodSt1", "i", "iLodSt1", py_name="iLodSt1"),
        DgsProperty("iBBSolid", "i", "iBBSolid", py_name="iBBSolid"),
        DgsProperty("iBBSolidCon", "i", "iBBSolidCon", py_name="iBBSolidCon"),
        DgsProperty("iBBIsolated", "i", "iBBIsolated", py_name="iBBIsolated"),
        DgsProperty("iBBIsoCon", "i", "iBBIsoCon", py_name="iBBIsoCon"),
        DgsProperty("iBBIsoBg", "i", "iBBIsoBg", py_name="iBBIsoBg"),
        DgsProperty("iBBOtherOperator", "i", "iBBOtherOperator", py_name="iBBOtherOperator"),
        DgsProperty("iBBOther", "i", "iBBOther", py_name="iBBOther"),
        DgsProperty("iCmpNodCol", "i", "iCmpNodCol", py_name="iCmpNodCol"),
        DgsProperty("colNotOut", "i", "colNotOut", py_name="colNotOut"),
        DgsProperty("colWrgOut", "i", "colWrgOut", py_name="colWrgOut"),
        DgsProperty("iAdaptLW31", "i", "iAdaptLW31", py_name="iAdaptLW31"),
        DgsProperty("iOvrLodThCol", "i", "iOvrLodThCol", py_name="iOvrLodThCol"),
        DgsProperty("iOvrLodItCol", "i", "iOvrLodItCol", py_name="iOvrLodItCol"),
        DgsProperty("iAdaptLW32", "i", "iAdaptLW32", py_name="iAdaptLW32"),
        DgsProperty("iColOutOfCalc", "i", "iColOutOfCalc", py_name="iColOutOfCalc"),
        DgsProperty("iColDeEnerg", "i", "iColDeEnerg", py_name="iColDeEnerg"),
        DgsProperty("iColInactive", "i", "iColInactive", py_name="iColInactive"),
        DgsProperty("col_cbk", "i", "col_cbk", py_name="col_cbk"),
        DgsProperty("col_dct", "i", "col_dct", py_name="col_dct"),
        DgsProperty("col_sdc", "i", "col_sdc", py_name="col_sdc"),
        DgsProperty("col_swt", "i", "col_swt", py_name="col_swt"),
        DgsProperty("colFeederAlarm", "i", "colFeederAlarm", py_name="colFeederAlarm"),
        DgsProperty("iLwFeederAlarm", "i", "iLwFeederAlarm", py_name="iLwFeederAlarm"),
        DgsProperty("iColSchemeYear", "i", "iColSchemeYear", py_name="iColSchemeYear"),
        DgsProperty("iLWCrossSec", "i", "iLWCrossSec", py_name="iLWCrossSec"),
        DgsProperty("iMaxLWCrossSec", "i", "iMaxLWCrossSec", py_name="iMaxLWCrossSec"),
        DgsProperty("iColSchemeCrossSec", "i", "iColSchemeCrossSec", py_name="iColSchemeCrossSec"),
        DgsProperty("iShwHostingCol", "i", "iShwHostingCol", py_name="iShwHostingCol"),
        DgsProperty("iShwHostingLim", "i", "iShwHostingLim", py_name="iShwHostingLim"),
        DgsProperty("iColSchemeHcP", "i", "iColSchemeHcP", py_name="iColSchemeHcP"),
        DgsProperty("col_pow0", "i", "col_pow0", py_name="col_pow0"),
        DgsProperty("col_pow1", "i", "col_pow1", py_name="col_pow1"),
        DgsProperty("col_pow2", "i", "col_pow2", py_name="col_pow2"),
        DgsProperty("col_nores", "i", "col_nores", py_name="col_nores"),
        DgsProperty("colFeeders", "i", "colFeeders", py_name="colFeeders"),
        DgsProperty("iIdealFOR", "i", "iIdealFOR", py_name="iIdealFOR"),
        DgsProperty("iColSchemeFOR", "i", "iColSchemeFOR", py_name="iColSchemeFOR"),
        DgsProperty("iIdealFOD", "i", "iIdealFOD", py_name="iIdealFOD"),
        DgsProperty("iColSchemeFOD", "i", "iColSchemeFOD", py_name="iColSchemeFOD"),
        DgsProperty("iColSchemeLPIF", "i", "iColSchemeLPIF", py_name="iColSchemeLPIF"),
        DgsProperty("iColSchemeLPIT", "i", "iColSchemeLPIT", py_name="iColSchemeLPIT"),
        DgsProperty("iColSchemeAID", "i", "iColSchemeAID", py_name="iColSchemeAID"),
        DgsProperty("iColSchemeLPENS", "i", "iColSchemeLPENS", py_name="iColSchemeLPENS"),
        DgsProperty("percentageSAIFI", "i", "percentageSAIFI", py_name="percentageSAIFI"),
        DgsProperty("iColSchemeC_SAIFI", "i", "iColSchemeC_SAIFI", py_name="iColSchemeC_SAIFI"),
        DgsProperty("iColSchemeC_SAIDI", "i", "iColSchemeC_SAIDI", py_name="iColSchemeC_SAIDI"),
        DgsProperty("percentageSAIDI", "i", "percentageSAIDI", py_name="percentageSAIDI"),
        DgsProperty("iColSchemeC_ENS", "i", "iColSchemeC_ENS", py_name="iColSchemeC_ENS"),
        DgsProperty("percentageENS", "i", "percentageENS", py_name="percentageENS"),
        DgsProperty("iColSchemeC_EIC", "i", "iColSchemeC_EIC", py_name="iColSchemeC_EIC"),
        DgsProperty("percentageEIC", "i", "percentageEIC", py_name="percentageEIC"),
        DgsProperty("iAccordingToTrf", "i", "iAccordingToTrf", py_name="iAccordingToTrf"),
        DgsProperty("col_omrrcs", "i", "col_omrrcs", py_name="col_omrrcs"),
        DgsProperty("col_nolevel", "i", "col_nolevel", py_name="col_nolevel"),
        DgsProperty("col_level1", "i", "col_level1", py_name="col_level1"),
        DgsProperty("col_level2", "i", "col_level2", py_name="col_level2"),
        DgsProperty("col_level3", "i", "col_level3", py_name="col_level3"),
        DgsProperty("ConreqAppr", "i", "ConreqAppr", py_name="ConreqAppr"),
        DgsProperty("ConreqNotAppr", "i", "ConreqNotAppr", py_name="ConreqNotAppr"),
        DgsProperty("ConreqNA", "i", "ConreqNA", py_name="ConreqNA"),
        DgsProperty("iEstType", "i", "iEstType", py_name="iEstType"),
        DgsProperty("iStoVavg", "i", "iStoVavg", py_name="iStoVavg"),
        DgsProperty("iStoLodAvg", "i", "iStoLodAvg", py_name="iStoLodAvg"),
        DgsProperty("iStoLWLoadDep", "i", "iStoLWLoadDep", py_name="iStoLWLoadDep"),
        DgsProperty("iColSchemStoLdf", "i", "iColSchemStoLdf", py_name="iColSchemStoLdf"),
        DgsProperty("iStoVmax", "i", "iStoVmax", py_name="iStoVmax"),
        DgsProperty("iStoLodMax", "i", "iStoLodMax", py_name="iStoLodMax"),
        DgsProperty("iStoVstd", "i", "iStoVstd", py_name="iStoVstd"),
        DgsProperty("iStoLodStd", "i", "iStoLodStd", py_name="iStoLodStd"),
        DgsProperty("iStoVProb", "i", "iStoVProb", py_name="iStoVProb"),
        DgsProperty("iStoVlType", "i", "iStoVlType", py_name="iStoVlType"),
        DgsProperty("iStoVhType", "i", "iStoVhType", py_name="iStoVhType"),
        DgsProperty("iStoLdProb", "i", "iStoLdProb", py_name="iStoLdProb"),
        DgsProperty("iStoLdhType", "i", "iStoLdhType", py_name="iStoLdhType"),
        DgsProperty("iRedispType", "i", "iRedispType", py_name="iRedispType"),
        DgsProperty("iValueType", "i", "iValueType", py_name="iValueType"),
        DgsProperty("iColSchemUc", "i", "iColSchemUc", py_name="iColSchemUc"),
        DgsProperty("colPerfRest", "i", "colPerfRest", py_name="colPerfRest", optional=True),
        DgsProperty("colRestWithViol", "i", "colRestWithViol", py_name="colRestWithViol", optional=True),
        DgsProperty("colIncomplRest", "i", "colIncomplRest", py_name="colIncomplRest", optional=True),
        DgsProperty("colViolAndIncomplRest", "i", "colViolAndIncomplRest", py_name="colViolAndIncomplRest", optional=True),
        DgsProperty("iColPlannedOut", "i", "iColPlannedOut", py_name="iColPlannedOut"),
        DgsProperty("maxLineWidth", "r", "maxLineWidth", py_name="maxLineWidth"),
        DgsProperty("vmin", "r", "vmin", py_name="vmin"),
        DgsProperty("vmax", "r", "vmax", py_name="vmax"),
        DgsProperty("iOvrLodThVal", "r", "iOvrLodThVal", py_name="iOvrLodThVal"),
        DgsProperty("iOvrLodItVal", "r", "iOvrLodItVal", py_name="iOvrLodItVal"),
        DgsProperty("maxVoltageLevel", "r", "maxVoltageLevel", py_name="maxVoltageLevel"),
        DgsProperty("rStoVll", "r", "rStoVll", py_name="rStoVll"),
        DgsProperty("rStoVl1", "r", "rStoVl1", py_name="rStoVl1"),
        DgsProperty("rStoVl2", "r", "rStoVl2", py_name="rStoVl2"),
        DgsProperty("rStoVhg", "r", "rStoVhg", py_name="rStoVhg"),
        DgsProperty("rStoVh1", "r", "rStoVh1", py_name="rStoVh1"),
        DgsProperty("rStoVh2", "r", "rStoVh2", py_name="rStoVh2"),
        DgsProperty("rStoLdhg", "r", "rStoLdhg", py_name="rStoLdhg"),
        DgsProperty("rStoLdh1", "r", "rStoLdh1", py_name="rStoLdh1"),
        DgsProperty("rStoLdh2", "r", "rStoLdh2", py_name="rStoLdh2"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("iErrCode", "i", "iErrCode", py_name="iErrCode"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("defCol", "p", "defCol", py_name="defCol"),
        DgsProperty("diagramDefaultPalette", "p", "diagramDefaultPalette", py_name="diagramDefaultPalette"),
    ]

    def __init__(self) -> None:
        """Initialize diagram colouring settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.iVoltFrame: int = 0
        self.iVoltType: int = 0
        self.iVoltFeedEnd: int = 0
        self.iLodsFrame: int = 0
        self.iLodSt: int = 0
        self.iLWLoadDep: int = 0
        self.iColSchemeVolt: int = 0
        self.iColSchemeAngl: int = 0
        self.iColSchemeLoad: int = 0
        self.iColSchemeVoltDrop: int = 0
        self.iopt_hcloc: int = 0
        self.iopt_feed: int = 0
        self.iopt_brchcol: int = 0
        self.iopt_brccolonoff: int = 0
        self.iopt_statcol: int = 0
        self.iAngleDiff: int = 0
        self.iVoltAngle: int = 0
        self.iAngleShwOpt: int = 0
        self.iLWToAngDiff: int = 0
        self.colacdc: int = 0
        self.colA: int = 0
        self.colB: int = 0
        self.colC: int = 0
        self.colN: int = 0
        self.colDP1: int = 0
        self.colDP2: int = 0
        self.colSP: int = 0
        self.ignNcol: int = 0
        self.colrel: int = 0
        self.colfuse: int = 0
        self.colctonly: int = 0
        self.colvtonly: int = 0
        self.colctvt: int = 0
        self.coluncbus: int = 0
        self.colstbus: int = 0
        self.col_multzone: int = 0
        self.col_multarea: int = 0
        self.col_multbound: int = 0
        self.i_path: int = 0
        self.iColBb: int = 0
        self.iBbOrdOpt: int = 0
        self.iBbOrder: int = 0
        self.colmesauto: int = 0
        self.colmesmanu: int = 0
        self.colmesout: int = 0
        self.colRecMod: int = 0
        self.colRecAdd: int = 0
        self.colRecTou: int = 0
        self.obsType: int = 0
        self.meaType: int = 0
        self.colUns: int = 0
        self.isColObs: int = 0
        self.colObs: int = 0
        self.colUnobs: int = 0
        self.colUnclear: int = 0
        self.colNotest: int = 0
        self.isColMea: int = 0
        self.colValid: int = 0
        self.colInvalid: int = 0
        self.colSpecific: int = 0
        self.iCubOnly: int = 0
        self.colRedundant: int = 0
        self.phasesToColour: int = 0
        self.colEnerg: int = 0
        self.colNotEarth: int = 0
        self.colNotOutag: int = 0
        self.colNotEarthNotOut: int = 0
        self.colGenNotDer: int = 0
        self.colGenDerNot: int = 0
        self.colCompNotOut: int = 0
        self.colCompWrgOut: int = 0
        self.colDeenGrd: int = 0
        self.colDeenerg: int = 0
        self.colEarthing: int = 0
        self.iVoltVioType: int = 0
        self.rColMaxLod: int = 0
        self.rColMaxVLim: int = 0
        self.rColMinVLim: int = 0
        self.iColVDropLim: int = 0
        self.iColVRiseLim: int = 0
        self.iColFVDropLim: int = 0
        self.iColFVRiseLim: int = 0
        self.iColFVBothLim: int = 0
        self.iAdptLWVoltLoadVio: int = 0
        self.iAdaptLW29: int = 0
        self.iVoltVioFeedEnd: int = 0
        self.iLodSt1: int = 0
        self.iBBSolid: int = 0
        self.iBBSolidCon: int = 0
        self.iBBIsolated: int = 0
        self.iBBIsoCon: int = 0
        self.iBBIsoBg: int = 0
        self.iBBOtherOperator: int = 0
        self.iBBOther: int = 0
        self.iCmpNodCol: int = 0
        self.colNotOut: int = 0
        self.colWrgOut: int = 0
        self.iAdaptLW31: int = 0
        self.iOvrLodThCol: int = 0
        self.iOvrLodItCol: int = 0
        self.iAdaptLW32: int = 0
        self.iColOutOfCalc: int = 0
        self.iColDeEnerg: int = 0
        self.iColInactive: int = 0
        self.col_cbk: int = 0
        self.col_dct: int = 0
        self.col_sdc: int = 0
        self.col_swt: int = 0
        self.colFeederAlarm: int = 0
        self.iLwFeederAlarm: int = 0
        self.iColSchemeYear: int = 0
        self.iLWCrossSec: int = 0
        self.iMaxLWCrossSec: int = 0
        self.iColSchemeCrossSec: int = 0
        self.iShwHostingCol: int = 0
        self.iShwHostingLim: int = 0
        self.iColSchemeHcP: int = 0
        self.col_pow0: int = 0
        self.col_pow1: int = 0
        self.col_pow2: int = 0
        self.col_nores: int = 0
        self.colFeeders: int = 0
        self.iIdealFOR: int = 0
        self.iColSchemeFOR: int = 0
        self.iIdealFOD: int = 0
        self.iColSchemeFOD: int = 0
        self.iColSchemeLPIF: int = 0
        self.iColSchemeLPIT: int = 0
        self.iColSchemeAID: int = 0
        self.iColSchemeLPENS: int = 0
        self.percentageSAIFI: int = 0
        self.iColSchemeC_SAIFI: int = 0
        self.iColSchemeC_SAIDI: int = 0
        self.percentageSAIDI: int = 0
        self.iColSchemeC_ENS: int = 0
        self.percentageENS: int = 0
        self.iColSchemeC_EIC: int = 0
        self.percentageEIC: int = 0
        self.iAccordingToTrf: int = 0
        self.col_omrrcs: int = 0
        self.col_nolevel: int = 0
        self.col_level1: int = 0
        self.col_level2: int = 0
        self.col_level3: int = 0
        self.ConreqAppr: int = 0
        self.ConreqNotAppr: int = 0
        self.ConreqNA: int = 0
        self.iEstType: int = 0
        self.iStoVavg: int = 0
        self.iStoLodAvg: int = 0
        self.iStoLWLoadDep: int = 0
        self.iColSchemStoLdf: int = 0
        self.iStoVmax: int = 0
        self.iStoLodMax: int = 0
        self.iStoVstd: int = 0
        self.iStoLodStd: int = 0
        self.iStoVProb: int = 0
        self.iStoVlType: int = 0
        self.iStoVhType: int = 0
        self.iStoLdProb: int = 0
        self.iStoLdhType: int = 0
        self.iRedispType: int = 0
        self.iValueType: int = 0
        self.iColSchemUc: int = 0
        self.colPerfRest: int | None = None
        self.colRestWithViol: int | None = None
        self.colIncomplRest: int | None = None
        self.colViolAndIncomplRest: int | None = None
        self.iColPlannedOut: int = 0
        self.maxLineWidth: float = 0.0
        self.vmin: float = 0.0
        self.vmax: float = 0.0
        self.iOvrLodThVal: float = 0.0
        self.iOvrLodItVal: float = 0.0
        self.maxVoltageLevel: float = 0.0
        self.rStoVll: float = 0.0
        self.rStoVl1: float = 0.0
        self.rStoVl2: float = 0.0
        self.rStoVhg: float = 0.0
        self.rStoVh1: float = 0.0
        self.rStoVh2: float = 0.0
        self.rStoLdhg: float = 0.0
        self.rStoLdh1: float = 0.0
        self.rStoLdh2: float = 0.0
        self.gnrl_modif: int = 0
        self.iErrCode: int = 0
        self.root_id: str | None = None
        self.defCol: str | None = None
        self.diagramDefaultPalette: str | None = None
        self.tripcol: List[int | None] = list()
        self.iBBCol: List[int | None] = list()
        self.triprg: List[float | None] = list()
        self.rLLVRanges: List[float | None] = list()
        self.rLLVCols: List[float | None] = list()
        self.rLLVRangesHc: List[float | None] = list()
        self.rLLVColsHc: List[float | None] = list()
        self.rHLVRanges: List[float | None] = list()
        self.rHLVCols: List[float | None] = list()
        self.rHLVRangesHc: List[float | None] = list()
        self.rHLVColsHc: List[float | None] = list()
        self.rVDropRanges: List[float | None] = list()
        self.rVDropCols: List[float | None] = list()
        self.rVRiseRanges: List[float | None] = list()
        self.rVRiseCols: List[float | None] = list()
        self.rLodRanges: List[float | None] = list()
        self.rLodCols: List[float | None] = list()
        self.rLodStRngs: List[float | None] = list()
        self.rLodStCols: List[float | None] = list()
        self.rVolUnblRngs: List[float | None] = list()
        self.rVolUnblCols: List[float | None] = list()
        self.rHostPowRngsLd: List[float | None] = list()
        self.rHostPowColsLd: List[float | None] = list()
        self.rHostPowRngsNd: List[float | None] = list()
        self.rHostPowColsNd: List[float | None] = list()
        self.rHostPowRngsMax: List[float | None] = list()
        self.rHostPowColsMax: List[float | None] = list()
        self.rHostPowRngsMin: List[float | None] = list()
        self.rHostPowColsMin: List[float | None] = list()
        self.rHostPowRngsAvg: List[float | None] = list()
        self.rHostPowColsAvg: List[float | None] = list()
        self.rHostLodRngs: List[float | None] = list()
        self.rHostLodCols: List[float | None] = list()
        self.rLodIpRgs: List[float | None] = list()
        self.rLodIpCols: List[float | None] = list()
        self.rLodItRgs: List[float | None] = list()
        self.rLodItCols: List[float | None] = list()
        self.rVLevs: List[float | None] = list()
        self.rVLevCols: List[float | None] = list()
        self.rVRgs: List[float | None] = list()
        self.rVRgsCols: List[float | None] = list()
        self.rAngDiff: List[float | None] = list()
        self.rAngDiffCol: List[float | None] = list()
        self.rVolAnglLow: List[float | None] = list()
        self.rVolAnglColLow: List[float | None] = list()
        self.rVolAnglLowAbs: List[float | None] = list()
        self.rVolAnglColLowAbs: List[float | None] = list()
        self.rVolAnglUp: List[float | None] = list()
        self.rVolAnglColUp: List[float | None] = list()
        self.rVolAnglUpAbs: List[float | None] = list()
        self.rVolAnglColUpAbs: List[float | None] = list()
        self.rYearRanges: List[float | None] = list()
        self.rYearCols: List[float | None] = list()
        self.rCSecRanges: List[float | None] = list()
        self.rCSecCols: List[float | None] = list()
        self.rFORRanges: List[float | None] = list()
        self.rFORCols: List[float | None] = list()
        self.rFODRanges: List[float | None] = list()
        self.rFODCols: List[float | None] = list()
        self.rLPIFRanges: List[float | None] = list()
        self.rLPIFCols: List[float | None] = list()
        self.rLPITRanges: List[float | None] = list()
        self.rLPITCols: List[float | None] = list()
        self.rAIDRanges: List[float | None] = list()
        self.rAIDCols: List[float | None] = list()
        self.rLPENSRanges: List[float | None] = list()
        self.rLPENSCols: List[float | None] = list()
        self.rC_SAIFIRanges: List[float | None] = list()
        self.rC_SAIFICols: List[float | None] = list()
        self.rCpSAIFIRanges: List[float | None] = list()
        self.rCpSAIFICols: List[float | None] = list()
        self.rC_SAIDIRanges: List[float | None] = list()
        self.rC_SAIDICols: List[float | None] = list()
        self.rCpSAIDIRanges: List[float | None] = list()
        self.rCpSAIDICols: List[float | None] = list()
        self.rC_ENSRanges: List[float | None] = list()
        self.rC_ENSCols: List[float | None] = list()
        self.rCpENSRanges: List[float | None] = list()
        self.rCpENSCols: List[float | None] = list()
        self.rC_EICRanges: List[float | None] = list()
        self.rC_EICCols: List[float | None] = list()
        self.rCpEICRanges: List[float | None] = list()
        self.rCpEICCols: List[float | None] = list()
        self.rEnergyRanges: List[float | None] = list()
        self.rEnergyColours: List[float | None] = list()
        self.rArcEnergyRanges: List[float | None] = list()
        self.rArcEnergyColours: List[float | None] = list()
        self.rCategoryColours: List[float | None] = list()
        self.rStoLLVavg: List[float | None] = list()
        self.rStoLLVavgC: List[float | None] = list()
        self.rStoHLVavg: List[float | None] = list()
        self.rStoHLVavgC: List[float | None] = list()
        self.rStoLodAvg: List[float | None] = list()
        self.rStoLodAvgC: List[float | None] = list()
        self.rStoLLVmax: List[float | None] = list()
        self.rStoLLVmaxC: List[float | None] = list()
        self.rStoHLVmax: List[float | None] = list()
        self.rStoHLVmaxC: List[float | None] = list()
        self.rStoLodMax: List[float | None] = list()
        self.rStoLodMaxC: List[float | None] = list()
        self.rStoHLVstd: List[float | None] = list()
        self.rStoHLVstdC: List[float | None] = list()
        self.rStoLodStd: List[float | None] = list()
        self.rStoLodStdC: List[float | None] = list()
        self.rStoVlProb: List[float | None] = list()
        self.rStoVlProbC: List[float | None] = list()
        self.rStoVhProb: List[float | None] = list()
        self.rStoVhProbC: List[float | None] = list()
        self.rStoLdProb: List[float | None] = list()
        self.rStoLdProbC: List[float | None] = list()
        self.rDispSgl: List[float | None] = list()
        self.rDispSglC: List[float | None] = list()
        self.rDispSta: List[float | None] = list()
        self.rDispStaC: List[float | None] = list()
        self.rSumDispSgl: List[float | None] = list()
        self.rSumDispSglC: List[float | None] = list()
        self.rSumDispSta: List[float | None] = list()
        self.rSumDispStaC: List[float | None] = list()
        self.rDispSglCost: List[float | None] = list()
        self.rDispSglCostC: List[float | None] = list()
        self.rDispStaCost: List[float | None] = list()
        self.rDispStaCostC: List[float | None] = list()
        self.rSDispSglCost: List[float | None] = list()
        self.rSDispSglCostC: List[float | None] = list()
        self.rSDispStaCost: List[float | None] = list()
        self.rSDispStaCostC: List[float | None] = list()
        self.pBoundary: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def vectors(self) -> Tuple[List[int | None] | List[float | None], ...]:
        """Return colour vectors in source order.

        :return: Fixed and variable vectors.
        """
        return (
            self.tripcol,
            self.iBBCol,
            self.triprg,
            self.rLLVRanges,
            self.rLLVCols,
            self.rLLVRangesHc,
            self.rLLVColsHc,
            self.rHLVRanges,
            self.rHLVCols,
            self.rHLVRangesHc,
            self.rHLVColsHc,
            self.rVDropRanges,
            self.rVDropCols,
            self.rVRiseRanges,
            self.rVRiseCols,
            self.rLodRanges,
            self.rLodCols,
            self.rLodStRngs,
            self.rLodStCols,
            self.rVolUnblRngs,
            self.rVolUnblCols,
            self.rHostPowRngsLd,
            self.rHostPowColsLd,
            self.rHostPowRngsNd,
            self.rHostPowColsNd,
            self.rHostPowRngsMax,
            self.rHostPowColsMax,
            self.rHostPowRngsMin,
            self.rHostPowColsMin,
            self.rHostPowRngsAvg,
            self.rHostPowColsAvg,
            self.rHostLodRngs,
            self.rHostLodCols,
            self.rLodIpRgs,
            self.rLodIpCols,
            self.rLodItRgs,
            self.rLodItCols,
            self.rVLevs,
            self.rVLevCols,
            self.rVRgs,
            self.rVRgsCols,
            self.rAngDiff,
            self.rAngDiffCol,
            self.rVolAnglLow,
            self.rVolAnglColLow,
            self.rVolAnglLowAbs,
            self.rVolAnglColLowAbs,
            self.rVolAnglUp,
            self.rVolAnglColUp,
            self.rVolAnglUpAbs,
            self.rVolAnglColUpAbs,
            self.rYearRanges,
            self.rYearCols,
            self.rCSecRanges,
            self.rCSecCols,
            self.rFORRanges,
            self.rFORCols,
            self.rFODRanges,
            self.rFODCols,
            self.rLPIFRanges,
            self.rLPIFCols,
            self.rLPITRanges,
            self.rLPITCols,
            self.rAIDRanges,
            self.rAIDCols,
            self.rLPENSRanges,
            self.rLPENSCols,
            self.rC_SAIFIRanges,
            self.rC_SAIFICols,
            self.rCpSAIFIRanges,
            self.rCpSAIFICols,
            self.rC_SAIDIRanges,
            self.rC_SAIDICols,
            self.rCpSAIDIRanges,
            self.rCpSAIDICols,
            self.rC_ENSRanges,
            self.rC_ENSCols,
            self.rCpENSRanges,
            self.rCpENSCols,
            self.rC_EICRanges,
            self.rC_EICCols,
            self.rCpEICRanges,
            self.rCpEICCols,
            self.rEnergyRanges,
            self.rEnergyColours,
            self.rArcEnergyRanges,
            self.rArcEnergyColours,
            self.rCategoryColours,
            self.rStoLLVavg,
            self.rStoLLVavgC,
            self.rStoHLVavg,
            self.rStoHLVavgC,
            self.rStoLodAvg,
            self.rStoLodAvgC,
            self.rStoLLVmax,
            self.rStoLLVmaxC,
            self.rStoHLVmax,
            self.rStoHLVmaxC,
            self.rStoLodMax,
            self.rStoLodMaxC,
            self.rStoHLVstd,
            self.rStoHLVstdC,
            self.rStoLodStd,
            self.rStoLodStdC,
            self.rStoVlProb,
            self.rStoVlProbC,
            self.rStoVhProb,
            self.rStoVhProbC,
            self.rStoLdProb,
            self.rStoLdProbC,
            self.rDispSgl,
            self.rDispSglC,
            self.rDispSta,
            self.rDispStaC,
            self.rSumDispSgl,
            self.rSumDispSglC,
            self.rSumDispSta,
            self.rSumDispStaC,
            self.rDispSglCost,
            self.rDispSglCostC,
            self.rDispStaCost,
            self.rDispStaCostC,
            self.rSDispSglCost,
            self.rSDispSglCostC,
            self.rSDispStaCost,
            self.rSDispStaCostC,
        )

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetColours:
        """Read colour ranges, fixed arrays, and boundary references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed colouring settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetColours = super().parse_line(line, header_map)
        tripcol_values: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "tripcol", len(header_map))
        obj.tripcol = [int(value) if value is not None and value.is_integer() else None for value in tripcol_values]
        iBBCol_values: List[float | None] = parse_dgs_bounded_float_vector(parts, header_map, "iBBCol", len(header_map))
        obj.iBBCol = [int(value) if value is not None and value.is_integer() else None for value in iBBCol_values]
        obj.triprg = parse_dgs_bounded_float_vector(parts, header_map, "triprg", len(header_map))
        obj.rLLVRanges = parse_dgs_bounded_float_vector(parts, header_map, "rLLVRanges", len(header_map))
        obj.rLLVCols = parse_dgs_bounded_float_vector(parts, header_map, "rLLVCols", len(header_map))
        obj.rLLVRangesHc = parse_dgs_bounded_float_vector(parts, header_map, "rLLVRangesHc", len(header_map))
        obj.rLLVColsHc = parse_dgs_bounded_float_vector(parts, header_map, "rLLVColsHc", len(header_map))
        obj.rHLVRanges = parse_dgs_bounded_float_vector(parts, header_map, "rHLVRanges", len(header_map))
        obj.rHLVCols = parse_dgs_bounded_float_vector(parts, header_map, "rHLVCols", len(header_map))
        obj.rHLVRangesHc = parse_dgs_bounded_float_vector(parts, header_map, "rHLVRangesHc", len(header_map))
        obj.rHLVColsHc = parse_dgs_bounded_float_vector(parts, header_map, "rHLVColsHc", len(header_map))
        obj.rVDropRanges = parse_dgs_bounded_float_vector(parts, header_map, "rVDropRanges", len(header_map))
        obj.rVDropCols = parse_dgs_bounded_float_vector(parts, header_map, "rVDropCols", len(header_map))
        obj.rVRiseRanges = parse_dgs_bounded_float_vector(parts, header_map, "rVRiseRanges", len(header_map))
        obj.rVRiseCols = parse_dgs_bounded_float_vector(parts, header_map, "rVRiseCols", len(header_map))
        obj.rLodRanges = parse_dgs_bounded_float_vector(parts, header_map, "rLodRanges", len(header_map))
        obj.rLodCols = parse_dgs_bounded_float_vector(parts, header_map, "rLodCols", len(header_map))
        obj.rLodStRngs = parse_dgs_bounded_float_vector(parts, header_map, "rLodStRngs", len(header_map))
        obj.rLodStCols = parse_dgs_bounded_float_vector(parts, header_map, "rLodStCols", len(header_map))
        obj.rVolUnblRngs = parse_dgs_bounded_float_vector(parts, header_map, "rVolUnblRngs", len(header_map))
        obj.rVolUnblCols = parse_dgs_bounded_float_vector(parts, header_map, "rVolUnblCols", len(header_map))
        obj.rHostPowRngsLd = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowRngsLd", len(header_map))
        obj.rHostPowColsLd = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowColsLd", len(header_map))
        obj.rHostPowRngsNd = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowRngsNd", len(header_map))
        obj.rHostPowColsNd = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowColsNd", len(header_map))
        obj.rHostPowRngsMax = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowRngsMax", len(header_map))
        obj.rHostPowColsMax = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowColsMax", len(header_map))
        obj.rHostPowRngsMin = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowRngsMin", len(header_map))
        obj.rHostPowColsMin = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowColsMin", len(header_map))
        obj.rHostPowRngsAvg = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowRngsAvg", len(header_map))
        obj.rHostPowColsAvg = parse_dgs_bounded_float_vector(parts, header_map, "rHostPowColsAvg", len(header_map))
        obj.rHostLodRngs = parse_dgs_bounded_float_vector(parts, header_map, "rHostLodRngs", len(header_map))
        obj.rHostLodCols = parse_dgs_bounded_float_vector(parts, header_map, "rHostLodCols", len(header_map))
        obj.rLodIpRgs = parse_dgs_bounded_float_vector(parts, header_map, "rLodIpRgs", len(header_map))
        obj.rLodIpCols = parse_dgs_bounded_float_vector(parts, header_map, "rLodIpCols", len(header_map))
        obj.rLodItRgs = parse_dgs_bounded_float_vector(parts, header_map, "rLodItRgs", len(header_map))
        obj.rLodItCols = parse_dgs_bounded_float_vector(parts, header_map, "rLodItCols", len(header_map))
        obj.rVLevs = parse_dgs_bounded_float_vector(parts, header_map, "rVLevs", len(header_map))
        obj.rVLevCols = parse_dgs_bounded_float_vector(parts, header_map, "rVLevCols", len(header_map))
        obj.rVRgs = parse_dgs_bounded_float_vector(parts, header_map, "rVRgs", len(header_map))
        obj.rVRgsCols = parse_dgs_bounded_float_vector(parts, header_map, "rVRgsCols", len(header_map))
        obj.rAngDiff = parse_dgs_bounded_float_vector(parts, header_map, "rAngDiff", len(header_map))
        obj.rAngDiffCol = parse_dgs_bounded_float_vector(parts, header_map, "rAngDiffCol", len(header_map))
        obj.rVolAnglLow = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglLow", len(header_map))
        obj.rVolAnglColLow = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglColLow", len(header_map))
        obj.rVolAnglLowAbs = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglLowAbs", len(header_map))
        obj.rVolAnglColLowAbs = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglColLowAbs", len(header_map))
        obj.rVolAnglUp = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglUp", len(header_map))
        obj.rVolAnglColUp = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglColUp", len(header_map))
        obj.rVolAnglUpAbs = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglUpAbs", len(header_map))
        obj.rVolAnglColUpAbs = parse_dgs_bounded_float_vector(parts, header_map, "rVolAnglColUpAbs", len(header_map))
        obj.rYearRanges = parse_dgs_bounded_float_vector(parts, header_map, "rYearRanges", len(header_map))
        obj.rYearCols = parse_dgs_bounded_float_vector(parts, header_map, "rYearCols", len(header_map))
        obj.rCSecRanges = parse_dgs_bounded_float_vector(parts, header_map, "rCSecRanges", len(header_map))
        obj.rCSecCols = parse_dgs_bounded_float_vector(parts, header_map, "rCSecCols", len(header_map))
        obj.rFORRanges = parse_dgs_bounded_float_vector(parts, header_map, "rFORRanges", len(header_map))
        obj.rFORCols = parse_dgs_bounded_float_vector(parts, header_map, "rFORCols", len(header_map))
        obj.rFODRanges = parse_dgs_bounded_float_vector(parts, header_map, "rFODRanges", len(header_map))
        obj.rFODCols = parse_dgs_bounded_float_vector(parts, header_map, "rFODCols", len(header_map))
        obj.rLPIFRanges = parse_dgs_bounded_float_vector(parts, header_map, "rLPIFRanges", len(header_map))
        obj.rLPIFCols = parse_dgs_bounded_float_vector(parts, header_map, "rLPIFCols", len(header_map))
        obj.rLPITRanges = parse_dgs_bounded_float_vector(parts, header_map, "rLPITRanges", len(header_map))
        obj.rLPITCols = parse_dgs_bounded_float_vector(parts, header_map, "rLPITCols", len(header_map))
        obj.rAIDRanges = parse_dgs_bounded_float_vector(parts, header_map, "rAIDRanges", len(header_map))
        obj.rAIDCols = parse_dgs_bounded_float_vector(parts, header_map, "rAIDCols", len(header_map))
        obj.rLPENSRanges = parse_dgs_bounded_float_vector(parts, header_map, "rLPENSRanges", len(header_map))
        obj.rLPENSCols = parse_dgs_bounded_float_vector(parts, header_map, "rLPENSCols", len(header_map))
        obj.rC_SAIFIRanges = parse_dgs_bounded_float_vector(parts, header_map, "rC_SAIFIRanges", len(header_map))
        obj.rC_SAIFICols = parse_dgs_bounded_float_vector(parts, header_map, "rC_SAIFICols", len(header_map))
        obj.rCpSAIFIRanges = parse_dgs_bounded_float_vector(parts, header_map, "rCpSAIFIRanges", len(header_map))
        obj.rCpSAIFICols = parse_dgs_bounded_float_vector(parts, header_map, "rCpSAIFICols", len(header_map))
        obj.rC_SAIDIRanges = parse_dgs_bounded_float_vector(parts, header_map, "rC_SAIDIRanges", len(header_map))
        obj.rC_SAIDICols = parse_dgs_bounded_float_vector(parts, header_map, "rC_SAIDICols", len(header_map))
        obj.rCpSAIDIRanges = parse_dgs_bounded_float_vector(parts, header_map, "rCpSAIDIRanges", len(header_map))
        obj.rCpSAIDICols = parse_dgs_bounded_float_vector(parts, header_map, "rCpSAIDICols", len(header_map))
        obj.rC_ENSRanges = parse_dgs_bounded_float_vector(parts, header_map, "rC_ENSRanges", len(header_map))
        obj.rC_ENSCols = parse_dgs_bounded_float_vector(parts, header_map, "rC_ENSCols", len(header_map))
        obj.rCpENSRanges = parse_dgs_bounded_float_vector(parts, header_map, "rCpENSRanges", len(header_map))
        obj.rCpENSCols = parse_dgs_bounded_float_vector(parts, header_map, "rCpENSCols", len(header_map))
        obj.rC_EICRanges = parse_dgs_bounded_float_vector(parts, header_map, "rC_EICRanges", len(header_map))
        obj.rC_EICCols = parse_dgs_bounded_float_vector(parts, header_map, "rC_EICCols", len(header_map))
        obj.rCpEICRanges = parse_dgs_bounded_float_vector(parts, header_map, "rCpEICRanges", len(header_map))
        obj.rCpEICCols = parse_dgs_bounded_float_vector(parts, header_map, "rCpEICCols", len(header_map))
        obj.rEnergyRanges = parse_dgs_bounded_float_vector(parts, header_map, "rEnergyRanges", len(header_map))
        obj.rEnergyColours = parse_dgs_bounded_float_vector(parts, header_map, "rEnergyColours", len(header_map))
        obj.rArcEnergyRanges = parse_dgs_bounded_float_vector(parts, header_map, "rArcEnergyRanges", len(header_map))
        obj.rArcEnergyColours = parse_dgs_bounded_float_vector(parts, header_map, "rArcEnergyColours", len(header_map))
        obj.rCategoryColours = parse_dgs_bounded_float_vector(parts, header_map, "rCategoryColours", len(header_map))
        obj.rStoLLVavg = parse_dgs_bounded_float_vector(parts, header_map, "rStoLLVavg", len(header_map))
        obj.rStoLLVavgC = parse_dgs_bounded_float_vector(parts, header_map, "rStoLLVavgC", len(header_map))
        obj.rStoHLVavg = parse_dgs_bounded_float_vector(parts, header_map, "rStoHLVavg", len(header_map))
        obj.rStoHLVavgC = parse_dgs_bounded_float_vector(parts, header_map, "rStoHLVavgC", len(header_map))
        obj.rStoLodAvg = parse_dgs_bounded_float_vector(parts, header_map, "rStoLodAvg", len(header_map))
        obj.rStoLodAvgC = parse_dgs_bounded_float_vector(parts, header_map, "rStoLodAvgC", len(header_map))
        obj.rStoLLVmax = parse_dgs_bounded_float_vector(parts, header_map, "rStoLLVmax", len(header_map))
        obj.rStoLLVmaxC = parse_dgs_bounded_float_vector(parts, header_map, "rStoLLVmaxC", len(header_map))
        obj.rStoHLVmax = parse_dgs_bounded_float_vector(parts, header_map, "rStoHLVmax", len(header_map))
        obj.rStoHLVmaxC = parse_dgs_bounded_float_vector(parts, header_map, "rStoHLVmaxC", len(header_map))
        obj.rStoLodMax = parse_dgs_bounded_float_vector(parts, header_map, "rStoLodMax", len(header_map))
        obj.rStoLodMaxC = parse_dgs_bounded_float_vector(parts, header_map, "rStoLodMaxC", len(header_map))
        obj.rStoHLVstd = parse_dgs_bounded_float_vector(parts, header_map, "rStoHLVstd", len(header_map))
        obj.rStoHLVstdC = parse_dgs_bounded_float_vector(parts, header_map, "rStoHLVstdC", len(header_map))
        obj.rStoLodStd = parse_dgs_bounded_float_vector(parts, header_map, "rStoLodStd", len(header_map))
        obj.rStoLodStdC = parse_dgs_bounded_float_vector(parts, header_map, "rStoLodStdC", len(header_map))
        obj.rStoVlProb = parse_dgs_bounded_float_vector(parts, header_map, "rStoVlProb", len(header_map))
        obj.rStoVlProbC = parse_dgs_bounded_float_vector(parts, header_map, "rStoVlProbC", len(header_map))
        obj.rStoVhProb = parse_dgs_bounded_float_vector(parts, header_map, "rStoVhProb", len(header_map))
        obj.rStoVhProbC = parse_dgs_bounded_float_vector(parts, header_map, "rStoVhProbC", len(header_map))
        obj.rStoLdProb = parse_dgs_bounded_float_vector(parts, header_map, "rStoLdProb", len(header_map))
        obj.rStoLdProbC = parse_dgs_bounded_float_vector(parts, header_map, "rStoLdProbC", len(header_map))
        obj.rDispSgl = parse_dgs_bounded_float_vector(parts, header_map, "rDispSgl", len(header_map))
        obj.rDispSglC = parse_dgs_bounded_float_vector(parts, header_map, "rDispSglC", len(header_map))
        obj.rDispSta = parse_dgs_bounded_float_vector(parts, header_map, "rDispSta", len(header_map))
        obj.rDispStaC = parse_dgs_bounded_float_vector(parts, header_map, "rDispStaC", len(header_map))
        obj.rSumDispSgl = parse_dgs_bounded_float_vector(parts, header_map, "rSumDispSgl", len(header_map))
        obj.rSumDispSglC = parse_dgs_bounded_float_vector(parts, header_map, "rSumDispSglC", len(header_map))
        obj.rSumDispSta = parse_dgs_bounded_float_vector(parts, header_map, "rSumDispSta", len(header_map))
        obj.rSumDispStaC = parse_dgs_bounded_float_vector(parts, header_map, "rSumDispStaC", len(header_map))
        obj.rDispSglCost = parse_dgs_bounded_float_vector(parts, header_map, "rDispSglCost", len(header_map))
        obj.rDispSglCostC = parse_dgs_bounded_float_vector(parts, header_map, "rDispSglCostC", len(header_map))
        obj.rDispStaCost = parse_dgs_bounded_float_vector(parts, header_map, "rDispStaCost", len(header_map))
        obj.rDispStaCostC = parse_dgs_bounded_float_vector(parts, header_map, "rDispStaCostC", len(header_map))
        obj.rSDispSglCost = parse_dgs_bounded_float_vector(parts, header_map, "rSDispSglCost", len(header_map))
        obj.rSDispSglCostC = parse_dgs_bounded_float_vector(parts, header_map, "rSDispSglCostC", len(header_map))
        obj.rSDispStaCost = parse_dgs_bounded_float_vector(parts, header_map, "rSDispStaCost", len(header_map))
        obj.rSDispStaCostC = parse_dgs_bounded_float_vector(parts, header_map, "rSDispStaCostC", len(header_map))
        obj.pBoundary = parse_dgs_reference_vector(parts, header_map, "pBoundary")
        return obj
