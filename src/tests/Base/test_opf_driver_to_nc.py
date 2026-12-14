# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
import numpy as np
import VeraGridEngine as gce
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults


def _get_grid_path(filename: str) -> str:
    """
    Resolve a test grid path under src/tests/data/grids.

    :param filename: Grid filename.
    :return: Absolute path string to the grid file.
    """
    return str(Path(__file__).resolve().parents[1] / "data" / "grids" / filename)


def test_power_flow_with_ntc_results_snapshot_and_ts() -> None:
    """
    PowerFlowDriver and PowerFlowTimeSeriesDriver apply NTC and NTC_TS results directly by StudyResultsType.
    """
    grid: gce.MultiCircuit = gce.open_file(
        _get_grid_path("IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal")
    )
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pf
    info: gce.InterAggregationInfo = grid.get_inter_aggregation_info(
        objects_from=[grid.areas[0]],
        objects_to=[grid.areas[1]],
    )
    ntc_options: gce.OptimalNetTransferCapacityOptions = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.Generation,
        skip_generation_limits=True,
        use_branch_exchange_sensitivity=False,
    )
    ntc_drv: gce.OptimalNetTransferCapacityDriver = gce.OptimalNetTransferCapacityDriver(
        grid=grid,
        options=ntc_options,
        scn_idx=0,
    )
    ntc_drv.run()
    assert ntc_drv.results.converged

    pf_ntc: gce.PowerFlowDriver = gce.PowerFlowDriver(
        grid=grid,
        options=gce.PowerFlowOptions(solver_type=gce.SolverType.Linear),
        opf_results=ntc_drv.results,
    )
    pf_ntc.run()
    assert pf_ntc.results.converged
    assert np.allclose(np.real(pf_ntc.results.Sf), np.real(np.asarray(ntc_drv.results.Sf, dtype=complex)), atol=1e-3)
    assert np.allclose(pf_ntc.results.Pf_hvdc, np.asarray(ntc_drv.results.hvdc_Pf, dtype=float), atol=1e-3)

    # Time series with clustering
    grid_ts: gce.MultiCircuit = gce.open_file(
        _get_grid_path("IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal")
    )
    grid_ts.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pf
    grid_ts.create_profiles(steps=4, step_length=1, step_unit="h")
    index: int
    load: gce.Load
    for index, load in enumerate(grid_ts.get_loads()):
        load.P_prof.set(load.P * np.array([0.8, 0.9, 1.0, 1.1]) * (1.0 + 0.05 * (index % 3)))

    info_ts: gce.InterAggregationInfo = grid_ts.get_inter_aggregation_info(
        objects_from=[grid_ts.areas[0]],
        objects_to=[grid_ts.areas[1]],
    )
    ntc_ts_opts: gce.OptimalNetTransferCapacityOptions = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info_ts.idx_bus_from,
        receiving_bus_idx=info_ts.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.Generation,
        skip_generation_limits=True,
        use_branch_exchange_sensitivity=False,
        consider_contingencies=False,
        consider_slacks=True,
    )
    clustering: ClusteringResults = ClusteringResults(
        time_indices=np.array([1, 3]),
        sampled_probabilities=np.array([0.5, 0.5]),
        time_array=grid_ts.time_profile,
        original_sample_idx=np.array([0, 0, 1, 1]),
    )
    ntc_ts_drv: gce.OptimalNetTransferCapacityTimeSeriesDriver = gce.OptimalNetTransferCapacityTimeSeriesDriver(
        grid=grid_ts,
        options=ntc_ts_opts,
        time_indices=np.array([1, 3]),
        clustering_results=clustering,
        scn_idx=0,
    )
    ntc_ts_drv.run()
    ntc_ts_drv.results.expand_clustered_results()

    linear_opts: gce.PowerFlowOptions = gce.PowerFlowOptions(solver_type=gce.SolverType.Linear)
    pf_ts_ntc: gce.PowerFlowTimeSeriesDriver = gce.PowerFlowTimeSeriesDriver(
        grid=grid_ts,
        options=linear_opts,
        time_indices=np.arange(4),
        opf_time_series_results=ntc_ts_drv.results,
        scn_idx=0,
    )
    pf_ts_ntc.run()

    pf_ts_plain: gce.PowerFlowTimeSeriesDriver = gce.PowerFlowTimeSeriesDriver(
        grid=grid_ts,
        options=linear_opts,
        time_indices=np.arange(4),
        scn_idx=0,
    )
    pf_ts_plain.run()

    # Solved steps (1 and 3) match NTC; unsolved steps (0 and 2) match plain PF
    t_solved: int
    for t_solved in (1, 3):
        assert np.allclose(
            np.real(pf_ts_ntc.results.Sf[t_solved, :]),
            np.real(np.asarray(ntc_ts_drv.results.Sf[t_solved, :], dtype=complex)),
            atol=1e-3,
        )
        assert np.allclose(
            pf_ts_ntc.results.hvdc_Pf[t_solved, :],
            np.asarray(ntc_ts_drv.results.hvdc_Pf[t_solved, :], dtype=float),
            atol=1e-3,
        )

    t_unsolved: int
    for t_unsolved in (0, 2):
        assert np.allclose(pf_ts_ntc.results.Sf[t_unsolved, :], pf_ts_plain.results.Sf[t_unsolved, :], atol=1e-6)
