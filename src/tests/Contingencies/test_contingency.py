# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import numpy as np
import pandas as pd
import pytest
from VeraGridEngine.api import *
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.PowerFlow.power_flow_worker import multi_island_pf_nc


def build_helm_controlled_transformer_grid() -> MultiCircuit:
    """
    Build a tiny grid with active branch PF control.

    :return: MultiCircuit with a controlled transformer and one contingency.
    """

    grid: MultiCircuit = MultiCircuit(name="HELM controlled transformer regression")
    bus1: Bus = Bus(name="Bus1")
    bus2: Bus = Bus(name="Bus2")
    line12: Line = Line(bus_from=bus1, bus_to=bus2, name="Line 1-2", x=0.01, rate=1000.0)
    transformer12: Transformer2W = Transformer2W(bus_from=bus1,
                                                 bus_to=bus2,
                                                 name="Transformer 1-2",
                                                 x=0.01,
                                                 rate=1000.0)
    generator1: Generator = Generator(name="Generator1", P=10.0, Pmax=1000.0)
    load2: Load = Load(name="Load2", P=10.0)
    contingency_group: ContingencyGroup = ContingencyGroup(name="Line12 contingency")
    contingency: Contingency = Contingency(device=line12, name=contingency_group.name, group=contingency_group)

    grid.add_bus(bus1)
    grid.add_bus(bus2)
    grid.add_line(line12)
    grid.add_transformer2w(transformer12)
    grid.add_generator(bus1, generator1)
    grid.add_load(bus2, load2)
    grid.add_contingency_group(contingency_group)
    grid.add_contingency(contingency)

    transformer12.tap_phase_control_mode = TapPhaseControl.Pf

    return grid


def test_helm_power_flow_ignores_control_aware_route() -> None:
    """
    HELM must not enter the control-aware Newton route when branch controls exist.

    :return: None.
    """

    grid: MultiCircuit = build_helm_controlled_transformer_grid()
    nc = compile_numerical_circuit_at(grid, scn_idx=0)
    logger: Logger = Logger()

    assert bool(nc.active_branch_data.any_pf_control)

    results = multi_island_pf_nc(
        nc=nc,
        options=PowerFlowOptions(
            solver_type=SolverType.HELM,
            retry_with_other_methods=False,
            verbose=False
        ),
        logger=logger
    )
    messages: list[str] = [entry.msg for entry in logger.entries]

    assert len(results.convergence_reports) == 1
    assert results.convergence_reports[0].methods_[0] == SolverType.HELM
    assert "Using the limited support power flow method" in messages
    assert "Using the complete support power flow method" not in messages


def test_contingency() -> None:
    """
    Check that the contingencies match conceptually
    :return:
    """
    fname = os.path.join('data', 'grids', 'IEEE14_contingency.gridcal')
    main_circuit = FileOpen(fname).open()
    pf_options = PowerFlowOptions(SolverType.NR,
                                  verbose=False,
                                  use_stored_guess=False,
                                  control_q=False)

    options = ContingencyAnalysisOptions(pf_options=pf_options,
                                         contingency_method=ContingencyMethod.PowerFlow)

    cont_analysis_driver = ContingencyAnalysisDriver(grid=main_circuit,
                                                     options=options,
                                                     linear_multiple_contingencies=None, scn_idx=0)
    cont_analysis_driver.run()
    print("")

    for i, lne in enumerate(main_circuit.get_branches(False, False, True)):
        lne.active = False
        pf_driver = PowerFlowDriver(grid=main_circuit, options=pf_options)
        pf_driver.run()

        # assert that the power flow matches whatever it was done with the contingencies
        assert (np.allclose(cont_analysis_driver.results.Sf[i, :], pf_driver.results.Sf))

        assert cont_analysis_driver.results.Sf[i, i] == complex(0, 0)

        lne.active = True


def test_linear_contingency():
    # fname = os.path.join('data', 'grids', 'IEEE14_contingency.gridcal')
    fname = os.path.join('data', 'grids', 'IEEE14-2_4_1-3_4_1.gridcal')
    main_circuit = FileOpen(fname).open()
    pf_options = PowerFlowOptions(SolverType.NR,
                                  verbose=0,
                                  control_q=False)

    nc = compile_numerical_circuit_at(main_circuit, scn_idx=0)
    lin = LinearAnalysis(nc=nc)
    linear_multi_contingency = LinearMultiContingencies(grid=main_circuit,
                                                        contingency_groups_used=main_circuit.get_contingency_groups())
    linear_multi_contingency.compute(lin=lin)

    options = ContingencyAnalysisOptions(pf_options=pf_options, contingency_method=ContingencyMethod.Linear)
    cont_analysis_driver = ContingencyAnalysisDriver(grid=main_circuit, options=options,
                                                     linear_multiple_contingencies=linear_multi_contingency, scn_idx=0)
    cont_analysis_driver.run()
    print("")


def test_contingency_ts_clustering_ieee39_1w() -> None:
    """
    Verify clustered contingency time-series results match the full IEEE39_1W run
    at the sampled timestamps, and expand back to the original time axis correctly.
    """
    fname = os.path.join('data', 'grids', 'IEEE39_1W.gridcal')
    main_circuit = FileOpen(fname).open()

    pf_options = PowerFlowOptions(SolverType.NR,
                                  verbose=False,
                                  use_stored_guess=False,
                                  control_q=False)

    options = ContingencyAnalysisOptions(
        pf_options=pf_options,
        contingency_method=ContingencyMethod.Linear,
        detailed_massive_report=False
    )

    full_driver = ContingencyAnalysisTimeSeriesDriver(
        grid=main_circuit,
        options=options,
        scn_idx=0,
    )
    full_driver.run()

    clustering_res = clustering(circuit=main_circuit, n_points=12, scn_idx=0)

    clustered_driver = ContingencyAnalysisTimeSeriesDriver(
        grid=main_circuit,
        options=options,
        clustering_results=clustering_res,
        scn_idx=0,
    )
    clustered_driver.run()

    assert clustered_driver.results.nt == len(clustering_res.time_indices)
    assert len(clustered_driver.results.time_array) == len(clustering_res.time_indices)

    for it, t in enumerate(clustering_res.time_indices):
        assert np.allclose(full_driver.results.max_flows[t, :], clustered_driver.results.max_flows[it, :])
        assert np.allclose(full_driver.results.max_loading[t, :], clustered_driver.results.max_loading[it, :])
        assert np.allclose(full_driver.results.S[t, :], clustered_driver.results.S[it, :])

    clustered_driver.results.expand_clustered_results()

    assert clustered_driver.results.nt == len(clustering_res.time_indices)
    assert len(clustered_driver.results.time_array) == len(main_circuit.time_profile)
    assert clustered_driver.results.S.shape == full_driver.results.S.shape
    assert clustered_driver.results.max_flows.shape == full_driver.results.max_flows.shape
    assert clustered_driver.results.max_loading.shape == full_driver.results.max_loading.shape

    for t in clustering_res.time_indices:
        assert np.allclose(full_driver.results.S[t, :], clustered_driver.results.S[t, :])
        assert np.allclose(full_driver.results.max_flows[t, :], clustered_driver.results.max_flows[t, :])
        assert np.allclose(full_driver.results.max_loading[t, :], clustered_driver.results.max_loading[t, :])


def test_contingency_ts_linear_helm_ny_activs_regression() -> None:
    fname = os.path.join("data", "grids", "NY_activs.gridcal")
    main_circuit = FileOpen(fname).open()

    options = ContingencyAnalysisOptions(
        pf_options=PowerFlowOptions(
            solver_type=SolverType.HELM,
            verbose=False,
            retry_with_other_methods=False,
        ),
        contingency_method=ContingencyMethod.Linear,
        detailed_massive_report=False,
    )

    driver = ContingencyAnalysisTimeSeriesDriver(
        grid=main_circuit,
        options=options,
        time_indices=np.array([0]),
        scn_idx=0,
    )
    driver.run()

    assert driver.results is not None
    assert driver.results.max_flows.shape[0] == 1


# def test_ieee14_contingencies() -> None:
#     """
#     Check that the contingencies match conceptually
#     :return:
#     """
#     fname = os.path.join('data', 'grids', 'Matpower', 'case14.matpower')
#
#     res_file = os.path.join('data', 'results', 'IEEE14_con_results_matpower.xlsx')
#     main_circuit = FileOpen(fname).open()
#     nc = compile_numerical_circuit_at(main_circuit, scn_idx=0, t_idx=None)
#     pf_options = PowerFlowOptions(SolverType.NR,
#                                   retry_with_other_methods=False,
#                                   control_q=False,
#                                   control_taps_phase=False,
#                                   control_taps_modules=False,
#                                   control_remote_voltage=False,)
#
#     vm_df = pd.read_excel(res_file, sheet_name='Vm', index_col=0)
#     va_df = pd.read_excel(res_file, sheet_name='Va', index_col=0)
#     Pf_df = pd.read_excel(res_file, sheet_name='Pf', index_col=0)
#     Qf_df = pd.read_excel(res_file, sheet_name='Qf', index_col=0)
#
#     for k in range(nc.passive_branch_data.nelm):
#         nc.passive_branch_data.active[k] = 0
#
#         res = multi_island_pf_nc(nc=nc, options=pf_options)
#
#         try:
#             vm_expected = vm_df.values[:, k]
#             va_expected = va_df.values[:, k]
#             vm = np.abs(res.voltage)
#             va = np.angle(res.voltage, deg=True)
#
#             # TODO: Comparing with PSSe, it is the same value...do the PSSe comaprison instead
#             assert np.allclose(vm, vm_expected, atol=1e-3)
#             assert np.allclose(va, va_expected, atol=1e-3)
#         except AttributeError:
#             print()
#
#         nc.passive_branch_data.active[k] = 1


# def test_ieee14_contingencies_psse() -> None:
#     """
#     Check that the contingencies match conceptually
#     :return:
#     """
#     fname = os.path.join('data', 'grids', 'RAW', 'IEEE 14 bus.raw')
#
#     res_file = os.path.join('data', 'results', 'IEEE14_con_results.xlsx')
#     main_circuit = FileOpen(fname).open()
#     nc = compile_numerical_circuit_at(main_circuit, scn_idx=0, t_idx=None)
#     pf_options = PowerFlowOptions(SolverType.NR,
#                                   retry_with_other_methods=False,
#                                   control_q=False,
#                                   control_taps_phase=False,
#                                   control_taps_modules=False,
#                                   control_remote_voltage=False,)
#
#     vm_df = pd.read_excel(res_file, sheet_name='Vm', index_col=0)
#     va_df = pd.read_excel(res_file, sheet_name='Va', index_col=0)
#
#     for k in range(nc.passive_branch_data.nelm):
#         nc.passive_branch_data.active[k] = 0
#
#         res = multi_island_pf_nc(nc=nc, options=pf_options)
#
#         try:
#             vm_expected = vm_df[k+1].values
#             va_expected = va_df[k+1].values
#             vm = np.abs(res.voltage)
#             va = np.angle(res.voltage, deg=True)
#
#             assert np.allclose(vm, vm_expected, atol=1e-3)
#             assert np.allclose(va, va_expected, atol=1e-3)
#         except AttributeError:
#             print()
#
#         nc.passive_branch_data.active[k] = 1


def test_single_contingency_helm() -> None:
    """
    Run a single contingency to check we get matching results
    Comparison between HELM, NR, and HELM with contingency factorization
    """

    fname = os.path.join('data', 'grids', 'IEEE14_single_contingency.gridcal')
    main_circuit = FileOpen(fname).open()

    
    # First run power flow with deactivated line
    main_circuit.lines[2].active = False  # Line 2_3 out

    pf_driver = PowerFlowDriver(main_circuit, PowerFlowOptions(SolverType.HELM,
                                                               verbose=False,
                                                               use_stored_guess=False,
                                                               control_q=False))
    pf_driver.run()

    # Then run contingency with HELM
    main_circuit.lines[2].active = True  # Line 2_3 out

    con_helm = ContingencyAnalysisDriver(
        grid=main_circuit,
        scn_idx=0,
        options=ContingencyAnalysisOptions(
            pf_options=PowerFlowOptions(SolverType.HELM,
                                        verbose=False,
                                        use_stored_guess=False,
                                        control_q=False),
            contingency_method=ContingencyMethod.HELM
        ),
        linear_multiple_contingencies=None
    )
    con_helm.run()

    # Finally run contingency with NR
    main_circuit.lines[2].active = True  # Line 2_3 out

    con_nr = ContingencyAnalysisDriver(
        grid=main_circuit,
        scn_idx=0,
        options=ContingencyAnalysisOptions(
            pf_options=PowerFlowOptions(SolverType.NR,
                                        verbose=False,
                                        use_stored_guess=False,
                                        control_q=False),
            contingency_method=ContingencyMethod.PowerFlow
        ),
        linear_multiple_contingencies=None
    )
    con_nr.run()

    ok1 = np.allclose(abs(pf_driver.results.voltage), abs(con_helm.results.voltage), atol=1e-06)
    ok2 = np.allclose(abs(con_helm.results.voltage), abs(con_nr.results.voltage), atol=1e-06)

    assert ok1
    assert ok2


@pytest.mark.skip("This may never work as intended...")
def test_contingency_helm() -> None:
    """
    Check that the contingencies match conceptually
    :return:
    """
    fname = os.path.join('data', 'grids', 'IEEE14_contingency.gridcal')
    main_circuit = FileOpen(fname).open()

    # Run contingency with HELM
    con_helm = ContingencyAnalysisDriver(
        grid=main_circuit,
        options=ContingencyAnalysisOptions(
            pf_options=PowerFlowOptions(SolverType.HELM,
                                        verbose=False,
                                        use_stored_guess=False,
                                        control_q=False),
            contingency_method=ContingencyMethod.HELM
        ),
        linear_multiple_contingencies=None,
        scn_idx=0,
    )
    con_helm.run()

    # Run contingency with NR
    main_circuit.lines[2].active = True  # Line 2_3 out

    con_nr = ContingencyAnalysisDriver(
        grid=main_circuit,
        options=ContingencyAnalysisOptions(
            pf_options=PowerFlowOptions(SolverType.NR,
                                        verbose=False,
                                        use_stored_guess=False,
                                        control_q=False),
            contingency_method=ContingencyMethod.PowerFlow
        ),
        linear_multiple_contingencies=None,
        scn_idx=0,
    )
    con_nr.run()

    # Get the absolute values of voltages for both methods
    helm_voltage_abs = np.abs(con_helm.results.voltage)
    nr_voltage_abs = np.abs(con_nr.results.voltage)
    
    ok = np.allclose(helm_voltage_abs, nr_voltage_abs, atol=1e-5)
    assert ok


if __name__ == "__main__":
    test_contingency_helm()
    # test_single_contingency_helm()
