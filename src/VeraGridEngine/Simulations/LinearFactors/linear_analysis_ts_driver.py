# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, Union, TYPE_CHECKING
import numpy as np
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.Simulations.LinearFactors.linear_analysis import (LinearAnalysis, LinearAnalysisTs,
                                                                      get_hvdc_Pdc_ts)
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_options import LinearAnalysisOptions
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.enumerations import SimulationTypes
from VeraGridEngine.Simulations.driver_template import TimeSeriesDriverTemplate
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_ts_results import LinearAnalysisTimeSeriesResults
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit

if TYPE_CHECKING:
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class LinearAnalysisTimeSeriesDriver(TimeSeriesDriverTemplate):
    __slots__ = (
        "options",
        "scn_idx",
        "opf_time_series_results",
        "simplified_compilation",
        "drivers",
    )

    name = 'Linear Analysis Time Series'
    tpe = SimulationTypes.LinearAnalysis_TS_run

    def __init__(self,
                 grid: MultiCircuit,
                 scn_idx: int,
                 options: Union[LinearAnalysisOptions, None] = None,
                 time_indices: Union[IntVec, None] = None,
                 clustering_results: Union[ClusteringResults, None] = None,
                 opf_time_series_results=None,
                 simplified_compilation: bool = True):
        """
        TimeSeries Analysis constructor
        :param grid: MultiCircuit instance
        :param options: LinearAnalysisOptions instance (optional)
        :param time_indices: array of time indices to simulate (optional)
        :param clustering_results: ClusteringResults instance (optional)
        :param simplified_compilation: If true, the detailed compilation is replaced with a very fast
                                       status analysis from LinearAnalysisTs
        """
        TimeSeriesDriverTemplate.__init__(
            self,
            grid=grid,
            time_indices=grid.get_all_time_indices() if time_indices is None else time_indices,
            clustering_results=clustering_results,
        )

        self.options: LinearAnalysisOptions = LinearAnalysisOptions() if options is None else options
        self.scn_idx: int = scn_idx

        self.opf_time_series_results = opf_time_series_results

        self.simplified_compilation = simplified_compilation

        self.drivers: Dict[int, LinearAnalysis] = dict()

        self.results = LinearAnalysisTimeSeriesResults(
            n=self.grid.get_bus_number(),
            m=self.grid.get_branch_number(add_hvdc=False, add_vsc=False, add_switch=True),
            time_array=self.grid.time_profile[self.time_indices],
            bus_names=self.grid.get_bus_names(),
            bus_types=self.grid.get_bus_default_types(),
            branch_names=self.grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
            clustering_results=self.clustering_results,
        )

    def run(self):
        """
        Run the time series simulation
        :return:
        """

        self.tic()
        self.report_text("Compiling and configuring...")
        self.__cancel__ = False
        self.report_text('Computing TS linear analysis...')
        lin_ts = LinearAnalysisTs(grid=self.grid,
                                  scn_idx=self.scn_idx,
                                  distributed_slack=self.options.distribute_slack,
                                  correct_values=self.options.correct_values,
                                  use_jacobian_ptdf=self.options.use_jacobian_ptdf,
                                  time_indices=self.time_indices)

        self.report_text('Computing flows...')

        if self.simplified_compilation:
            # Theoretically equivalent but cannot be ensured 100%
            P = self.grid.get_Pbus_prof(
                scn_idx=self.scn_idx,
                apply_active=True)[self.time_indices]
            self.results.Sf = lin_ts.get_flows_ts(P=P,
                                                  progress_func=self.report_progress,
                                                  progress_text=self.report_text)

            # add the HVDC contribution to the AC flows (same convention as the snapshot driver)
            if len(self.grid.hvdc_lines) > 0:
                Pdc_hvdc = get_hvdc_Pdc_ts(self.grid)[self.time_indices]
                self.results.Sf = self.results.Sf + lin_ts.get_hvdc_flows_ts(Pdc_hvdc_ts=Pdc_hvdc)

            self.results.S = lin_ts.get_corrected_injections_ts(P_ts=P)

        else:
            for it, t in enumerate(self.time_indices):
                self.report_text('Linear analysis at ' + str(self.grid.time_profile[t]))
                self.report_progress2(it, len(self.time_indices))

                nc: NumericalCircuit = compile_numerical_circuit_at(circuit=self.grid,
                                                                    scn_idx=self.scn_idx,
                                                                    t_idx=t,
                                                                    opf_results=self.opf_time_series_results,
                                                                    logger=self.logger)

                lin = LinearAnalysis(
                    nc=nc,
                    distributed_slack=self.options.distribute_slack,
                    correct_values=self.options.correct_values,
                    use_jacobian_ptdf=self.options.use_jacobian_ptdf,
                )

                Sbus = nc.get_power_injections_pu().real

                if nc.hvdc_data.nelm > 0:
                    # Need to invert the HVDC sign since being positive substracts power from the bus
                    # Different direction compared to Sbus
                    _, _, Pf_hvdc, _, _, _ = nc.hvdc_data.get_power(Sbase=nc.Sbase, theta=np.zeros(nc.nbus))
                    self.results.Sf[it, :] = lin.get_flows(Sbus=Sbus * nc.Sbase, P_hvdc=-Pf_hvdc * nc.Sbase)
                else:
                    self.results.Sf[it, :] = lin.get_flows(Sbus=Sbus * nc.Sbase)

                self.results.S[it, :] = lin.get_corrected_injections(P=Sbus * nc.Sbase)

        rates = self.grid.get_branch_rates()
        self.results.loading = self.results.Sf.real / (rates + 1e-9)

        self.toc()
