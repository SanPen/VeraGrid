# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import pytest
import VeraGridEngine as vg
from VeraGridEngine import power_flow, SolverType
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.others.pandapower_parser import Panda2VeraGrid, PANDAPOWER_AVAILABLE
from VeraGridEngine.Simulations.StateEstimation.state_stimation_driver import StateEstimationDriver, StateEstimationOptions


@pytest.mark.skip("improper tests")
def test_state_estimation_pandapower():
    if PANDAPOWER_AVAILABLE:
        import pandapower
        # tests/data/grids/state-estimation /small_grid_gb_hv_estimate_raw_expected.json
        # fname = os.path.join("src", "tests", "data", "grids", "state-estimation", "small_grid_gb_hv_estimate_raw_expected.json")
        # fname = os.path.join("data", "grids", "state-estimation", "test_net_tng_unreduced_with_measurements.json")
        fname = os.path.join("data", "grids", "state-estimation", "finalized.json")
        net_wns = pandapower.from_json(fname)
        net_wns.bus['uuid'] = net_wns.bus['uuid'].str.replace('_', '').str.replace('-', '')
        # net_wns.bus.loc[1519,"uuid"] = net_wns.bus.loc[1519].uuid.strip("DUMMY_BUS_")
        # net_wns.bus.loc[1517,"uuid"] = net_wns.bus.loc[1517].uuid.strip("DUMMY_BUS_")
        # net_wns.bus.loc[1518,"uuid"]= net_wns.bus.loc[1518].uuid.strip("DUMMY_BUS_")
        # net_wns.trafo.loc[23, "uuid"] = net_wns.trafo.loc[23].uuid.strip("DUMMY_PST__")
        # net_wns.trafo.loc[22, "uuid"] = net_wns.trafo.loc[22].uuid.strip("DUMMY_PST__")
        # net_wns.trafo.loc[21, "uuid"] = net_wns.trafo.loc[21].uuid.strip("DUMMY_PST__")
        # net_wns.ext_grid.loc[0, "in_service"] = False
        # net_wns.gen.loc[:,"in_service"]=True
        # net_wns.measurement.loc[:, "std_dev"] = 0.00001
        pandapower.to_pickle(net_wns, "finalized.p")
        # net_wns.bus.loc[net_wns.bus[net_wns.bus.name.isna()].index, "name"] = "bus_named"
        g = Panda2VeraGrid(net_wns)
        grid = g.get_multicircuit(convert_switches=False)

        print()
        g.logger.print("PandaPower conversion logs")

        # vg.save_file(grid, os.path.join("data", "grids", "state-estimation", "finalized.veragrid"))

        pf_res = power_flow(grid, scn_idx=0)
        print(pf_res.get_bus_df())
        print(pf_res.get_branch_df())

        for solver in [
            # SolverType.Decoupled_LU,
            # SolverType.GN,
            SolverType.LM
        ]:
            se_opt = StateEstimationOptions(
                prefer_correct=True,
                fixed_slack=False,
                solver=solver,
                verbose=1,
                run_observability_analyis=True,
                run_measurement_profiling=False,
                max_iter=200,
                tol=1e-04,
                add_pseudo_measurements=True
            )
            se = StateEstimationDriver(circuit=grid, options=se_opt)
            se.run()

            se_res = se.results
            print(se_res.get_bus_df())
            print(se_res.get_branch_df())

            print(f"Converged: {se_res.converged}")
            print(f"Error: {se_res.error}")
            print(f"Iter: {se_res.iterations}")

            se.logger.print("SE Logger:")

@pytest.mark.skip("improper test")
def test_network_objects_consistency():
    if PANDAPOWER_AVAILABLE:
        import pandapower
        # tests/data/grids/state-estimation /small_grid_gb_hv_estimate_raw_expected.json
        # fname = os.path.join("src", "tests", "data", "grids", "state-estimation", "small_grid_gb_hv_estimate_raw_expected.json")
        # fname_pp = os.path.join("data", "grids", "state-estimation", "test_net_tng_raw_expected.json")
        fname_pp = os.path.join("data", "grids", "state-estimation", "finalized.json")
        fname = os.path.join("data", "grids", "state-estimation", "19700101T0000Z_.zip")
        net_wns = pandapower.from_json(fname_pp)
        if "max_i_ka" not in net_wns.line:
            net_wns.line.loc[:, "max_i_ka"] = 10.

        # pandapower.to_pickle(net_wns, "small_grid_gb_hv_estimate_raw_expected.p")
        file_handler = FileOpen(fname)
        circuit_cim = file_handler.open()
        pf_res_cim = power_flow(circuit_cim, scn_idx=0)

        g = Panda2VeraGrid(net_wns)
        grid = g.get_multicircuit()

        print()
        g.logger.print("PandaPower conversion logs")

        ok, logger = circuit_cim.compare_circuits(grid)

        ok, logger_diff, diff_grid = circuit_cim.differentiate_circuits(grid)
        logger_diff.to_xlsx("grid diff.xlsx")
        # assert ok
        # gce.save_file(grid, 'small_grid_gb_hv_estimate_raw_expected.gridcal')

        pf_res = power_flow(grid, scn_idx=0)
        print(pf_res.get_bus_df())
        print(pf_res.get_branch_df())

        se = StateEstimationDriver(circuit=grid)
        se.run()

        se_res = se.results
        print(se_res.get_bus_df())
        print(se_res.get_branch_df())

        print(f"Converged: {se_res.converged}")
        print(f"Error: {se_res.error}")
        print(f"Iter: {se_res.iterations}")

        se.logger.print("SE Logger:")

        pf_res_cim = power_flow(circuit_cim, scn_idx=0)
        print(pf_res_cim.get_bus_df())
        print(pf_res_cim.get_branch_df())

        se_cim = StateEstimationDriver(circuit=circuit_cim)
        se_cim.run()

        se_res_cim = se_cim.results
        print(se_res_cim.get_bus_df())
        print(se_res_cim.get_branch_df())

        print(f"Converged: {se_res_cim.converged}")
        print(f"Error: {se_res_cim.error}")
        print(f"Iter: {se_res_cim.iterations}")


if __name__ == '__main__':
    test_state_estimation_pandapower()
    test_network_objects_consistency()
