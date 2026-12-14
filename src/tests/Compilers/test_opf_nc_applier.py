# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest

import VeraGridEngine as gce
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Compilers.update_data import update_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults
from VeraGridEngine.Simulations.Sddp.sddp_results import SddpResults


def _get_grid_path(filename: str) -> str:
    """
    Resolve a test grid path under src/tests/data/grids.

    :param filename: Grid filename.
    :return: Absolute path string to the grid file.
    """
    return str(Path(__file__).resolve().parents[1] / "data" / "grids" / filename)


def _assert_nc_arrays_equal(nc_a: NumericalCircuit, nc_b: NumericalCircuit) -> None:
    """
    Assert that compiled/updated NumericalCircuit override arrays match.

    :param nc_a: First NumericalCircuit instance.
    :param nc_b: Second NumericalCircuit instance.
    :return: None.
    """
    assert np.allclose(nc_a.generator_data.p, nc_b.generator_data.p, atol=1e-9)
    assert np.allclose(nc_a.battery_data.p, nc_b.battery_data.p, atol=1e-9)
    assert np.allclose(nc_a.load_data.S, nc_b.load_data.S, atol=1e-9)
    assert np.allclose(nc_a.active_branch_data.tap_angle, nc_b.active_branch_data.tap_angle, atol=1e-9)
    assert np.array_equal(nc_a.active_branch_data.tap_phase_control_mode, nc_b.active_branch_data.tap_phase_control_mode)
    assert np.array_equal(nc_a.active_branch_data.tap_module_control_mode, nc_b.active_branch_data.tap_module_control_mode)
    assert nc_a.active_branch_data.any_pf_control == nc_b.active_branch_data.any_pf_control
    assert np.array_equal(nc_a.hvdc_data.control_mode_int, nc_b.hvdc_data.control_mode_int)
    assert np.allclose(nc_a.hvdc_data.Pset, nc_b.hvdc_data.Pset, atol=1e-9)
    assert np.array_equal(nc_a.converter_data.control1_int, nc_b.converter_data.control1_int)
    assert np.allclose(nc_a.converter_data.control1_val, nc_b.converter_data.control1_val, atol=1e-9)
    assert np.array_equal(nc_a.converter_data.control2_int, nc_b.converter_data.control2_int)
    assert np.allclose(nc_a.converter_data.control2_val, nc_b.converter_data.control2_val, atol=1e-9)
    assert np.array_equal(nc_a.converter_data.lcc_control, nc_b.converter_data.lcc_control)
    assert np.allclose(nc_a.converter_data.lcc_setpoint, nc_b.converter_data.lcc_setpoint, atol=1e-9)


def test_opf_snapshot_feedback_to_nc_is_exact_and_non_destructive() -> None:
    """
    Snapshot OPF results override NC arrays without mutating the source MultiCircuit.
    """
    grid: gce.MultiCircuit = gce.open_file(_get_grid_path("IEEE39_1W_batt.gridcal"))

    orig_gen_p: list[float] = [float(g.P) for g in grid.generators]
    orig_batt_p: list[float] = [float(b.P) for b in grid.batteries]
    orig_load_p: list[float] = [float(l.P) for l in grid.loads]

    opf_drv: gce.OptimalPowerFlowDriver = gce.OptimalPowerFlowDriver(
        grid=grid,
        options=gce.OptimalPowerFlowOptions(),
    )
    opf_drv.run()
    opf: gce.OptimalPowerFlowResults = opf_drv.results
    assert opf.converged

    nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, opf_results=opf)

    # Device arrays match OPF solution
    assert np.allclose(nc.generator_data.p, opf.generator_power - opf.generator_shedding, atol=1e-9)
    assert np.allclose(nc.battery_data.p, opf.battery_power, atol=1e-9)
    n_loads: int = len(grid.get_loads())
    base_nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid)
    assert np.allclose(nc.load_data.S[:n_loads], base_nc.load_data.S[:n_loads] - opf.load_shedding, atol=1e-9)
    assert np.allclose(nc.active_branch_data.tap_angle, opf.tap_angle, atol=1e-9)
    assert np.all(nc.active_branch_data.tap_phase_control_mode == gce.TapPhaseControl.fixed.idx())
    assert np.all(nc.active_branch_data.tap_module_control_mode == gce.TapModuleControl.fixed.idx())
    assert nc.active_branch_data.any_pf_control is False

    # MultiCircuit remains unmodified
    assert [float(g.P) for g in grid.generators] == orig_gen_p
    assert [float(b.P) for b in grid.batteries] == orig_batt_p
    assert [float(l.P) for l in grid.loads] == orig_load_p


def test_opf_ts_and_sddp_feedback_match_compile_and_update() -> None:
    """
    Time-series OPF and SDDP results match between fresh compilation and in-place update.
    """
    grid: gce.MultiCircuit = gce.open_file(_get_grid_path("IEEE39_1W_batt.gridcal"))
    time_indices: np.ndarray = np.arange(3, dtype=int)

    opf_ts_drv: gce.OptimalPowerFlowTimeSeriesDriver = gce.OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        options=gce.OptimalPowerFlowOptions(),
        time_indices=time_indices,
    )
    opf_ts_drv.run()
    opf_ts: gce.OptimalPowerFlowTimeSeriesResults = opf_ts_drv.results

    # Build an SddpResults sharing the same time-series arrays
    sddp_res: SddpResults = SddpResults(
        bus_names=opf_ts.bus_names,
        branch_names=opf_ts.branch_names,
        load_names=opf_ts.load_names,
        generator_names=opf_ts.generator_names,
        battery_names=opf_ts.battery_names,
        shunt_like_names=opf_ts.shunt_like_names,
        hvdc_names=opf_ts.hvdc_names,
        vsc_names=opf_ts.vsc_names,
        fuel_names=opf_ts.fuel_names,
        emission_names=opf_ts.emission_names,
        technology_names=opf_ts.technology_names,
        fluid_node_names=opf_ts.fluid_node_names,
        fluid_path_names=opf_ts.fluid_path_names,
        fluid_injection_names=opf_ts.fluid_injection_names,
        nt=len(time_indices),
        time_array=opf_ts.time_array,
        bus_types=opf_ts.bus_types,
    )
    sddp_res.generator_power = opf_ts.generator_power.copy()
    sddp_res.generator_shedding = opf_ts.generator_shedding.copy()
    sddp_res.battery_power = opf_ts.battery_power.copy()
    sddp_res.load_shedding = opf_ts.load_shedding.copy()
    sddp_res.tap_angle = opf_ts.tap_angle.copy()
    sddp_res.hvdc_Pf = opf_ts.hvdc_Pf.copy()
    sddp_res.vsc_Pf = opf_ts.vsc_Pf.copy()

    nc_upd_opf: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=0, opf_results=opf_ts)
    nc_upd_sddp: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=0, opf_results=sddp_res)

    t: int
    for t in (0, 1, 2):
        nc_fresh: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=t, opf_results=opf_ts)
        update_numerical_circuit_at(nc=nc_upd_opf, circuit=grid, t_idx=t, opf_results=opf_ts)
        update_numerical_circuit_at(nc=nc_upd_sddp, circuit=grid, t_idx=t, opf_results=sddp_res)

        _assert_nc_arrays_equal(nc_fresh, nc_upd_opf)
        _assert_nc_arrays_equal(nc_fresh, nc_upd_sddp)
        assert np.allclose(nc_fresh.generator_data.p, opf_ts.generator_power[t, :] - opf_ts.generator_shedding[t, :], atol=1e-9)
        assert np.allclose(nc_fresh.battery_data.p, opf_ts.battery_power[t, :], atol=1e-9)

    with pytest.raises(ValueError, match="snapshot"):
        compile_numerical_circuit_at(circuit=grid, t_idx=None, opf_results=opf_ts)


def test_opf_ts_clustered_index_lookup_and_missing_step() -> None:
    """
    Clustered OPF time-series results resolve rows by integer time_indices without datetime lookups.
    """
    grid: gce.MultiCircuit = gce.open_file(_get_grid_path("IEEE39_1W_batt.gridcal"))
    clustering: ClusteringResults = ClusteringResults(
        time_indices=np.array([1, 3]),
        sampled_probabilities=np.array([0.5, 0.5]),
        time_array=grid.time_profile,
        original_sample_idx=np.array([0, 0, 1, 1]),
    )
    opf_ts_drv: gce.OptimalPowerFlowTimeSeriesDriver = gce.OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        options=gce.OptimalPowerFlowOptions(),
        time_indices=np.array([1, 3]),
        clustering_results=clustering,
    )
    opf_ts_drv.run()
    opf_ts: gce.OptimalPowerFlowTimeSeriesResults = opf_ts_drv.results

    nc_1: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=1, opf_results=opf_ts)
    nc_3: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=3, opf_results=opf_ts)

    assert np.allclose(nc_1.generator_data.p, opf_ts.generator_power[0, :] - opf_ts.generator_shedding[0, :], atol=1e-9)
    assert np.allclose(nc_3.generator_data.p, opf_ts.generator_power[1, :] - opf_ts.generator_shedding[1, :], atol=1e-9)

    with pytest.raises(ValueError, match="requested time step"):
        compile_numerical_circuit_at(circuit=grid, t_idx=0, opf_results=opf_ts)


def test_ntc_snapshot_feedback_across_transfer_modes() -> None:
    """
    Snapshot NTC results feed back generator/load deltas, shifters, and HVDC across transfer modes.
    """
    mode: gce.AvailableTransferMode
    for mode in (
        gce.AvailableTransferMode.InstalledPower,
        gce.AvailableTransferMode.Generation,
        gce.AvailableTransferMode.Load,
        gce.AvailableTransferMode.GenerationAndLoad,
    ):
        grid: gce.MultiCircuit = gce.open_file(
            _get_grid_path("IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal")
        )
        grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pf
        grid.add_static_generator(bus=grid.buses[12], api_obj=gce.StaticGenerator(name="sgen", P=8.0))

        info: gce.InterAggregationInfo = grid.get_inter_aggregation_info(
            objects_from=[grid.areas[0]],
            objects_to=[grid.areas[1]],
        )
        ntc_drv: gce.OptimalNetTransferCapacityDriver = gce.OptimalNetTransferCapacityDriver(
            grid=grid,
            options=gce.OptimalNetTransferCapacityOptions(
                sending_bus_idx=info.idx_bus_from,
                receiving_bus_idx=info.idx_bus_to,
                transfer_method=mode,
                skip_generation_limits=True,
                use_branch_exchange_sensitivity=False,
            ),
            scn_idx=0,
        )
        ntc_drv.run()
        ntc: gce.OptimalNetTransferCapacityResults = ntc_drv.results
        assert ntc.converged

        nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, opf_results=ntc)
        assert np.allclose(nc.active_branch_data.tap_angle, ntc.phase_shift, atol=1e-9)
        assert np.all(nc.active_branch_data.tap_phase_control_mode == gce.TapPhaseControl.fixed.idx())
        assert np.all(nc.active_branch_data.tap_module_control_mode == gce.TapModuleControl.fixed.idx())
        assert nc.active_branch_data.any_pf_control is False
        assert np.all(nc.hvdc_data.control_mode_int == gce.HvdcControlType.type_1_Pset.idx())
        assert np.allclose(nc.hvdc_data.Pset, ntc.hvdc_Pf, atol=1e-9)

        # Static generator after loads stays intact
        n_loads: int = len(grid.get_loads())
        base_nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid)
        assert np.allclose(nc.load_data.S[n_loads:], base_nc.load_data.S[n_loads:], atol=1e-9)

        # Linear power flow matches NTC AC + HVDC flows
        pf_drv: gce.PowerFlowDriver = gce.PowerFlowDriver(
            grid=grid,
            options=gce.PowerFlowOptions(solver_type=gce.SolverType.Linear),
            opf_results=ntc,
        )
        pf_drv.run()
        assert pf_drv.results.converged
        assert np.allclose(np.real(pf_drv.results.Sf), np.real(np.asarray(ntc.Sf, dtype=complex)), atol=1e-3)
        assert np.allclose(pf_drv.results.Pf_hvdc, np.asarray(ntc.hvdc_Pf, dtype=float), atol=1e-3)


def test_ntc_ts_feedback_compile_and_update_with_unsolved_steps() -> None:
    """
    NTC time-series results apply at solved steps and leave unsolved steps at base values.
    """
    grid: gce.MultiCircuit = gce.open_file(
        _get_grid_path("IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal")
    )
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pf
    grid.create_profiles(steps=4, step_length=1, step_unit="h")
    idx: int
    load: gce.Load
    for idx, load in enumerate(grid.get_loads()):
        load.P_prof.set(load.P * np.array([0.8, 0.9, 1.0, 1.1]) * (1.0 + 0.05 * (idx % 3)))

    info: gce.InterAggregationInfo = grid.get_inter_aggregation_info(
        objects_from=[grid.areas[0]],
        objects_to=[grid.areas[1]],
    )
    clustering: ClusteringResults = ClusteringResults(
        time_indices=np.array([1, 3]),
        sampled_probabilities=np.array([0.5, 0.5]),
        time_array=grid.time_profile,
        original_sample_idx=np.array([0, 0, 1, 1]),
    )
    ntc_ts_drv: gce.OptimalNetTransferCapacityTimeSeriesDriver = gce.OptimalNetTransferCapacityTimeSeriesDriver(
        grid=grid,
        options=gce.OptimalNetTransferCapacityOptions(
            sending_bus_idx=info.idx_bus_from,
            receiving_bus_idx=info.idx_bus_to,
            transfer_method=gce.AvailableTransferMode.Generation,
            skip_generation_limits=True,
            use_branch_exchange_sensitivity=False,
            consider_contingencies=False,
            consider_slacks=True,
        ),
        time_indices=np.array([1, 3]),
        clustering_results=clustering,
        scn_idx=0,
    )
    ntc_ts_drv.run()
    ntc_ts_drv.results.expand_clustered_results()

    nc_upd: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=0, opf_results=ntc_ts_drv.results)
    t: int
    for t in range(4):
        nc_fresh: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=t, opf_results=ntc_ts_drv.results)
        update_numerical_circuit_at(nc=nc_upd, circuit=grid, t_idx=t, opf_results=ntc_ts_drv.results)
        _assert_nc_arrays_equal(nc_fresh, nc_upd)

        if t in (1, 3):
            assert np.allclose(nc_fresh.hvdc_data.Pset, ntc_ts_drv.results.hvdc_Pf[t, :], atol=1e-9)
            assert np.allclose(nc_fresh.active_branch_data.tap_angle, ntc_ts_drv.results.phase_shift[t, :], atol=1e-9)
        else:
            nc_base: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=t)
            _assert_nc_arrays_equal(nc_fresh, nc_base)


def test_converter_vsc_lcc_feedback_and_lcc_reversal_guard() -> None:
    """
    VSC/LCC OPF flows keep any_pf_control active and guard against LCC direction reversal.
    """
    lcc_grid_path: Path = (
        Path(__file__).resolve().parents[3]
        / "Grids_and_profiles"
        / "grids"
        / "LCC examples"
        / "03_hybrid_lcc_vsc.veragrid"
    )
    grid: gce.MultiCircuit = gce.open_file(str(lcc_grid_path))
    opf_drv: gce.OptimalPowerFlowDriver = gce.OptimalPowerFlowDriver(
        grid=grid,
        options=gce.OptimalPowerFlowOptions(solver=gce.SolverType.NONLINEAR_OPF),
    )
    opf_drv.run()
    opf: gce.OptimalPowerFlowResults = opf_drv.results
    assert opf.converged

    nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, opf_results=opf)
    assert nc.active_branch_data.any_pf_control is True

    n_vsc: int = grid.get_vsc_number()
    lcc_idx: int
    elm: gce.LCC
    for lcc_idx, elm in enumerate(grid.lcc_devices):
        ii: int = n_vsc + lcc_idx
        if elm.lcc_control != gce.LccControlType.DcVoltage:
            assert nc.converter_data.lcc_control[ii] == gce.LccControlType.DcPower.idx()
            assert np.isclose(nc.converter_data.lcc_setpoint[ii], -opf.vsc_Pf[ii], atol=1e-9)

    # Reversing a power-controlled LCC flow raises ValueError
    if len(grid.lcc_devices) > 0:
        bad_opf: gce.OptimalPowerFlowResults = gce.OptimalPowerFlowResults(
            bus_names=opf.bus_names,
            branch_names=opf.branch_names,
            load_names=opf.load_names,
            generator_names=opf.generator_names,
            shunt_like_names=opf.shunt_like_names,
            battery_names=opf.battery_names,
            hvdc_names=opf.hvdc_names,
            vsc_names=opf.vsc_names,
            bus_types=opf.bus_types,
            area_names=opf.area_names,
            fluid_node_names=opf.fluid_node_names,
            fluid_path_names=opf.fluid_path_names,
            fluid_inj_names=opf.fluid_inj_names,
            F=opf.F,
            T=opf.T,
            F_hvdc=opf.hvdc_F,
            T_hvdc=opf.hvdc_T,
            bus_area_indices=opf.bus_area_indices,
        )
        bad_opf.generator_power = opf.generator_power.copy()
        bad_opf.generator_shedding = opf.generator_shedding.copy()
        bad_opf.battery_power = opf.battery_power.copy()
        bad_opf.load_shedding = opf.load_shedding.copy()
        bad_opf.tap_angle = opf.tap_angle.copy()
        bad_opf.hvdc_Pf = opf.hvdc_Pf.copy()
        bad_opf.vsc_Pf = opf.vsc_Pf.copy()
        for lcc_idx, elm in enumerate(grid.lcc_devices):
            if elm.lcc_control != gce.LccControlType.DcVoltage:
                bad_opf.vsc_Pf[n_vsc + lcc_idx] = 10.0 * elm.operating_mode.idx()
                with pytest.raises(ValueError, match="reverses"):
                    compile_numerical_circuit_at(circuit=grid, opf_results=bad_opf)
                break


def test_simple_namespace_stub_feedback() -> None:
    """
    Minimal SimpleNamespace(tap_angle=...) test stub applies tap_angle and forces controls fixed.
    """
    grid: gce.MultiCircuit = gce.open_file(
        _get_grid_path("IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal")
    )
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pf
    n_br: int = grid.get_branch_number(add_vsc=False, add_hvdc=False, add_switch=True)
    stub_angles: np.ndarray = np.full(n_br, 0.05, dtype=float)
    stub: SimpleNamespace = SimpleNamespace(tap_angle=stub_angles)

    nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, opf_results=stub)
    assert np.allclose(nc.active_branch_data.tap_angle, stub_angles, atol=1e-9)
    assert np.all(nc.active_branch_data.tap_phase_control_mode == gce.TapPhaseControl.fixed.idx())
    assert nc.active_branch_data.any_pf_control is False
