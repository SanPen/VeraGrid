# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from typing import Union
# Module imports
from VeraGridEngine.Simulations.ATC.available_transfer_capacity_driver import (AvailableTransferCapacityDriver,
                                                                               AvailableTransferCapacityResults)
from VeraGridEngine.Simulations.ATC.available_transfer_capacity_ts_driver import (
    AvailableTransferCapacityTimeSeriesDriver, AvailableTransferCapacityTimeSeriesResults)
from VeraGridEngine.Simulations.ContingencyAnalysis.contingency_analysis_driver import (ContingencyAnalysisDriver,
                                                                                        ContingencyAnalysisResults)
from VeraGridEngine.Simulations.ContingencyAnalysis.contingency_analysis_ts_driver import (
    ContingencyAnalysisTimeSeriesDriver, ContingencyAnalysisTimeSeriesResults)
from VeraGridEngine.Simulations.ContinuationPowerFlow.continuation_power_flow_driver import (
    ContinuationPowerFlowDriver, ContinuationPowerFlowResults)
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_driver import LinearAnalysisDriver, LinearAnalysisResults
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_ts_driver import (LinearAnalysisTimeSeriesDriver,
                                                                                LinearAnalysisTimeSeriesResults)
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver, OptimalPowerFlowResults
from VeraGridEngine.Simulations.OPF.opf_ts_driver import (OptimalPowerFlowTimeSeriesDriver,
                                                          OptimalPowerFlowTimeSeriesResults)
from VeraGridEngine.Simulations.Sddp.sddp_driver import SddpDriver
from VeraGridEngine.Simulations.Sddp.sddp_results import SddpResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver, PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph, PowerFlowResults3Ph
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_results import Harmonics3phaseResults
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_ts_driver_3ph import (
    PowerFlowTimeSeriesDriver3Ph, PowerFlowTimeSeriesResults3Ph)
from VeraGridEngine.Simulations.PowerFlow.power_flow_ts_driver import (PowerFlowTimeSeriesDriver,
                                                                       PowerFlowTimeSeriesResults)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver, ShortCircuitResults
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import (
    ProtectionCoordinationDriver, ProtectionCoordinationResults,
)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import (
    ProtectionSequenceDriver, ProtectionSequenceResults,
)
from VeraGridEngine.Simulations.Stochastic.stochastic_power_flow_driver import (StochasticPowerFlowDriver,
                                                                                StochasticPowerFlowResults)
from VeraGridEngine.Simulations.Clustering.clustering_driver import ClusteringDriver, ClusteringResults
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingDriver, CascadingResults
from VeraGridEngine.Simulations.InputsAnalysis.inputs_analysis_driver import InputsAnalysisDriver, InputsAnalysisResults
from VeraGridEngine.Simulations.InvestmentsEvaluation.investments_evaluation_driver import (
    InvestmentsEvaluationDriver, InvestmentsEvaluationResults)
from VeraGridEngine.Simulations.CatalogueOptimization.catalogue_optimization_driver import (
    CatalogueOptimizationDriver,
)
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_analysis_driver import SigmaAnalysisDriver, SigmaAnalysisResults
from VeraGridEngine.Simulations.NTC.ntc_driver import (
    OptimalNetTransferCapacityDriver, OptimalNetTransferCapacityResults)
from VeraGridEngine.Simulations.NTC.ntc_ts_driver import (OptimalNetTransferCapacityTimeSeriesDriver,
                                                          OptimalNetTransferCapacityTimeSeriesResults)
from VeraGridEngine.Simulations.NodalCapacity.nodal_capacity_driver import (NodalCapacityDriver,
                                                                            NodalCapacityResults)
from VeraGridEngine.Simulations.NodalCapacity.nodal_capacity_ts_driver import (NodalCapacityTimeSeriesDriver,
                                                                               NodalCapacityTimeSeriesResults)
from VeraGridEngine.Simulations.Topology.node_groups_driver import NodeGroupsDriver
from VeraGridEngine.Simulations.Topology.node_groups_results import NodeGroupsResults
from VeraGridEngine.Simulations.Reliability.reliability_driver import ReliabilityStudyDriver, ReliabilityResults

from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver, RmsResults
from VeraGridEngine.Simulations.EMT.emt_driver import EmtSimulationDriver, EmtResults
from VeraGridEngine.Simulations.SmallSignalStabilityRms.small_signal_driver import (
    SmallSignalStabilityRmsDriver, SmallSignalStabilityRmsResults)
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_driver import (
    SmallSignalStabilityEmtDriver, SmallSignalStabilityEmtResults)
from VeraGridEngine.Simulations.StateEstimation.state_stimation_driver import (StateEstimationDriver,
                                                                               StateEstimationResults)

DRIVER_OBJECTS = Union[
    AvailableTransferCapacityDriver,
    AvailableTransferCapacityTimeSeriesDriver,
    ContingencyAnalysisDriver,
    ContingencyAnalysisTimeSeriesDriver,
    ContinuationPowerFlowDriver,
    LinearAnalysisDriver,
    LinearAnalysisTimeSeriesDriver,
    OptimalPowerFlowDriver,
    OptimalPowerFlowTimeSeriesDriver,
    SddpDriver,
    PowerFlowDriver,
    PowerFlowDriver3Ph,
    Harmonics3phaseDriver,
    PowerFlowTimeSeriesDriver3Ph,
    PowerFlowTimeSeriesDriver,
    StateEstimationDriver,
    ShortCircuitDriver,
    ProtectionCoordinationDriver,
    ProtectionSequenceDriver,
    StochasticPowerFlowDriver,
    ClusteringDriver,
    CascadingDriver,
    SigmaAnalysisDriver,
    OptimalNetTransferCapacityDriver,
    OptimalNetTransferCapacityTimeSeriesDriver,
    NodeGroupsDriver,
    InputsAnalysisDriver,
    InvestmentsEvaluationDriver,
    CatalogueOptimizationDriver,
    NodalCapacityDriver,
    NodalCapacityTimeSeriesDriver,
    ReliabilityStudyDriver,
    RmsSimulationDriver,
    SmallSignalStabilityRmsDriver,
    SmallSignalStabilityEmtDriver,
    EmtSimulationDriver,
]

RESULTS_OBJECTS = Union[
    ProtectionCoordinationResults,
    ProtectionSequenceResults,
    AvailableTransferCapacityResults,
    AvailableTransferCapacityTimeSeriesResults,
    ContingencyAnalysisResults,
    ContingencyAnalysisTimeSeriesResults,
    ContinuationPowerFlowResults,
    LinearAnalysisResults,
    LinearAnalysisTimeSeriesResults,
    OptimalPowerFlowResults,
    OptimalPowerFlowTimeSeriesResults,
    SddpResults,
    PowerFlowResults,
    PowerFlowResults3Ph,
    Harmonics3phaseResults,
    PowerFlowTimeSeriesResults3Ph,
    PowerFlowTimeSeriesResults,
    ShortCircuitResults,
    StochasticPowerFlowResults,
    ClusteringResults,
    CascadingResults,
    SigmaAnalysisResults,
    OptimalNetTransferCapacityResults,
    OptimalNetTransferCapacityTimeSeriesResults,
    NodeGroupsResults,
    InputsAnalysisResults,
    InvestmentsEvaluationResults,
    NodalCapacityResults,
    NodalCapacityTimeSeriesResults,
    ReliabilityResults,
    StateEstimationResults,
    RmsResults,
    SmallSignalStabilityRmsResults,
    SmallSignalStabilityEmtResults,
    EmtResults,
]
