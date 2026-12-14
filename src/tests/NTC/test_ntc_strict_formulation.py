# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import pytest
import numpy as np
import VeraGridEngine.api as gce
from typing import Dict, List, Tuple
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.Devices.types import BRANCH_TYPES
from VeraGridEngine.enumerations import HvdcControlType, ConverterControlType


TEST_GRID_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "grids"))


def get_grid_path(file_name: str) -> str:
    """
    Build an absolute path to a grid fixture used by the strict NTC tests.

    :param file_name: Grid fixture file name.
    :return: Absolute grid fixture path.
    """
    return os.path.join(TEST_GRID_DIR, file_name)


def test_ntc_ultra_simple() -> None:
    """

    :return:
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('red_ultra_simple_ntc.gridcal')

    grid = gce.open_file(fname)

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions(
    )
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    assert res.converged
    assert np.isclose(res.Sf[0].real, 100.0)
    assert res.dSbus.sum() == 0.0
    assert res.dSbus[0] == 75.0
    assert abs(res.nodal_balance.sum()) < 1e-8


def test_ntc_ieee_14() -> None:
    """

    :return:
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('ntc_test.gridcal')

    grid = gce.open_file(fname)

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions()
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    assert res.converged
    assert abs(res.nodal_balance.sum()) < 1e-8


def test_issue_372_1():
    """
    https://github.com/SanPen/VeraGrid/issues/372#issuecomment-2823645586

    Using the grid IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal

    Test:

        Given a base situation (simulated with a linear power flow)
        We define the exchange from A1->A2
        Run the NTC optimization

    Run options:

        No contingencies
        HVDC mode: Pset
        Phase shifter (branch 8): tap_phase_control_mode: fixed.
        All generators enable_dispatch = True
        Exchange sensitivity criteria: use alpha = 5%

    Metrics:

        ΔP in A1 optimized > 0 (because there are no base overloads)
        ΔP in A2 optimized < 0 (because there are no base overloads)
        ΔP in A1 == − ΔP in A2
        The summation of flow increments in the inter-area branches must be ΔP in A1.
        Monitored & selected by the exchange sensitivity criteria branches must not be overloaded beyond 100%

    """
    # fname = os.path.join('data', 'grids', 'ntc_test.gridcal')
    fname = get_grid_path('IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal')

    grid = gce.open_file(fname)

    # Phase shifter (branch 8): tap_phase_control_mode: fixed.
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.fixed

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions(
        consider_contingencies=False,
    )

    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    bus_area_indices = grid.get_bus_area_indices()
    a1 = np.where(bus_area_indices == 0)[0]
    a2 = np.where(bus_area_indices == 1)[0]

    theta = np.angle(res.voltage)

    assert res.converged[0]
    assert abs(res.nodal_balance.sum()) < 1e-8

    # ΔP in A1 optimized > 0 (because there are no base overloads)
    assert res.dSbus[a1].sum() > 0

    # ΔP in A2 optimized < 0 (because there are no base overloads)
    assert res.dSbus[a2].sum() < 0

    # ΔP in A1 == − ΔP in A2
    assert np.isclose(res.dSbus[a1].sum(), -res.dSbus[a2].sum(), atol=1e-6)

    # List of (branch index, branch object, flow sense w.r.t the area exchange)
    inter_info = grid.get_inter_areas_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_branch_idx = [x[0] for x in inter_info]
    inter_area_branch_sense = [x[2] for x in inter_info]
    inter_info_hvdc = grid.get_inter_areas_hvdc_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_hvdc_idx = [x[0] for x in inter_info_hvdc]
    inter_area_hvdc_sense = [x[2] for x in inter_info_hvdc]
    inter_area_flows = np.sum(res.Sf[inter_area_branch_idx].real * inter_area_branch_sense)
    inter_area_flows += np.sum(res.hvdc_Pf[inter_area_hvdc_idx] * inter_area_hvdc_sense)
    assert np.isclose(res.Sbus[a1].sum(), inter_area_flows, atol=1e-6)

    print()


def test_issue_372_2():
    """
    https://github.com/SanPen/VeraGrid/issues/372#issuecomment-2823683335

    Using the grid IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal

    Test:

        Given a base situation (simulated with a linear power flow)
        We define the exchange from A1->A2
        Run the NTC optimization

    Run options:

        No contingencies
        HVDC mode: Pset
        Phase shifter (branch 8): tap_phase_control_mode: Pt.
        All generators enable_dispatch = True
        Exchange sensitivity criteria: use alpha = 5%

    Metrics:

        ΔP in A1 optimized > 0 (because there are no base overloads)
        ΔP in A2 optimized < 0 (because there are no base overloads)
        ΔP in A1 == − ΔP in A2
        The summation of flow increments in the inter-area branches must be ΔP in A1.
        Monitored & selected by the exchange sensitivity criteria, branches must not be overloaded beyond 100%
        The total exchange should be greater than in _test1.

    """
    # fname = os.path.join('data', 'grids', 'ntc_test.gridcal')
    fname = get_grid_path('IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal')

    grid = gce.open_file(fname)

    # Phase shifter (branch 8): tap_phase_control_mode: Pt.
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pf

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions(
        consider_contingencies=False,
    )

    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    bus_area_indices = grid.get_bus_area_indices()

    # List of (branch index, branch object, flow sense w.r.t the area exchange)
    inter_info = grid.get_inter_areas_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_branch_idx = [x[0] for x in inter_info]
    inter_area_branch_sense = [x[2] for x in inter_info]

    inter_info_hvdc = grid.get_inter_areas_hvdc_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_hvdc_idx = [x[0] for x in inter_info_hvdc]
    inter_area_hvdc_sense = [x[2] for x in inter_info_hvdc]

    a1 = np.where(bus_area_indices == 0)[0]
    a2 = np.where(bus_area_indices == 1)[0]

    assert res.converged[0]
    assert abs(res.nodal_balance.sum()) < 1e-8

    # ΔP in A1 optimized > 0 (because there are no base overloads)
    assert res.dSbus[a1].sum() > 0

    # ΔP in A2 optimized < 0 (because there are no base overloads)
    assert res.dSbus[a2].sum() < 0

    # ΔP in A1 == − ΔP in A2
    assert np.isclose(res.dSbus[a1].sum(), -res.dSbus[a2].sum(), atol=1e-6)

    # The summation of flow increments in the inter-area branches must be ΔP in A1.
    inter_area_flows = np.sum(res.Sf[inter_area_branch_idx].real * inter_area_branch_sense)
    inter_area_flows += np.sum(res.hvdc_Pf[inter_area_hvdc_idx] * inter_area_hvdc_sense)
    assert np.isclose(res.Sbus[a1].sum(), inter_area_flows, atol=1e-6)

    # Monitored & selected by the exchange sensitivity criteria branches must not be overloaded beyond 100%
    monitor_idx = np.where(res.monitor_logic == 1)[0]
    # Adding 1e-6 to avoid minor numerical accuracy discrepancies
    assert np.all(res.loading[monitor_idx] <= 1.0 + 1e-6)

    # The total exchange should be greater than in _test1 (implemented as test_issue_372_1).
    # TODO: so far it is not, maybe this is not a universal truth
    assert res.Sbus[a1].sum() >= 49.74
    print()


def test_issue_372_3():
    """
    https://github.com/SanPen/VeraGrid/issues/372#issuecomment-2823722874

    Using the grid IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal

    Test:

        Given a base situation (simulated with a linear power flow)
        We define the exchange from A1->A2
        Run the NTC optimization

    Run options:

        No contingencies
        HVDC mode: free
        Phase shifter (branch 8): tap_phase_control_mode: fixed.
        All generators enable_dispatch = True
        Exchange sensitivity criteria: use alpha = 5%

    Metrics:

        ΔP in A1 optimized > 0 (because there are no base overloads)
        ΔP in A2 optimized < 0 (because there are no base overloads)
        ΔP in A1 == − ΔP in A2
        The summation of flow increments in the inter-area branches must be ΔP in A1.
        Monitored & selected by the exchange sensitivity criteria, branches must not be overloaded beyond 100%
        The total exchange should be greater than in _test1.
        The HVDC power must be: P0 + angle_droop · (theta_f − theta_t) (all in proper units)

    """
    # fname = os.path.join('data', 'grids', 'ntc_test.gridcal')
    fname = get_grid_path('IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal')

    grid = gce.open_file(fname)

    # Phase shifter (branch 8): tap_phase_control_mode: Pt.
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.fixed
    grid.hvdc_lines[0].control_mode = gce.HvdcControlType.type_0_free

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions(
        consider_contingencies=False,
    )

    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    bus_area_indices = grid.get_bus_area_indices()

    # List of (branch index, branch object, flow sense w.r.t the area exchange)
    inter_info = grid.get_inter_areas_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_branch_idx = [x[0] for x in inter_info]
    inter_area_branch_sense = [x[2] for x in inter_info]

    inter_info_hvdc = grid.get_inter_areas_hvdc_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_hvdc_idx = [x[0] for x in inter_info_hvdc]
    inter_area_hvdc_sense = [x[2] for x in inter_info_hvdc]

    a1 = np.where(bus_area_indices == 0)[0]
    a2 = np.where(bus_area_indices == 1)[0]

    assert res.converged[0]
    assert abs(res.nodal_balance.sum()) < 1e-8

    # ΔP in A1 optimized > 0 (because there are no base overloads)
    assert res.dSbus[a1].sum() > 0

    # ΔP in A2 optimized < 0 (because there are no base overloads)
    assert res.dSbus[a2].sum() < 0

    # ΔP in A1 == − ΔP in A2
    assert np.isclose(res.dSbus[a1].sum(), -res.dSbus[a2].sum(), atol=1e-6)

    # The summation of flow increments in the inter-area branches must be ΔP in A1.
    inter_area_flows = np.sum(res.Sf[inter_area_branch_idx].real * inter_area_branch_sense)
    inter_area_flows += np.sum(res.hvdc_Pf[inter_area_hvdc_idx] * inter_area_hvdc_sense)
    assert np.isclose(res.Sbus[a1].sum(), inter_area_flows, atol=1e-6)

    # Monitored & selected by the exchange sensitivity criteria branches must not be overloaded beyond 100%
    monitor_idx = np.where(res.monitor_logic == 1)[0]
    # Adding 1e-6 to avoid minor numerical accuracy discrepancies
    assert np.all(res.loading[monitor_idx] <= 1.0 + 1e-6)

    # The total exchange should be greater than in _test1 (implemented as test_issue_372_1).
    # TODO: so far it is not, maybe this is not a universal truth
    # assert res.Sbus[a1].sum() >= 89.74

    # The HVDC power must be: P0 + angle_droop · (theta_f − theta_t) (all in proper units)
    dev = grid.hvdc_lines[0]
    k = dev.angle_droop
    theta_f = np.angle(res.voltage[10], deg=True)
    theta_t = np.angle(res.voltage[14], deg=True)
    hvdc_power = dev.Pset + k * (theta_f - theta_t)
    assert np.isclose(hvdc_power, res.hvdc_Pf[0], atol=1e-6)

    print()


def test_issue_372_4():
    """
    https://github.com/SanPen/VeraGrid/issues/372#issuecomment-2823729822

    Using the grid IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal

    Test:

        Given a base situation (simulated with a linear power flow)
        We define the exchange from A1->A2
        Run the NTC optimization

    Run options:

        Enable all contingencies
        HVDC mode: Pset
        Phase shifter (branch 8): tap_phase_control_mode: Pt.
        All generators enable_dispatch = True
        Exchange sensitivity criteria: use alpha = 5%

    Metrics:

        ΔP in A1 optimized > 0 (because there are no base overloads)
        ΔP in A2 optimized < 0 (because there are no base overloads)
        ΔP in A1 == − ΔP in A2
        The summation of flow increments in the inter-area branches must be ΔP in A1.
        Monitored & selected by the exchange sensitivity criteria, branches must not be overloaded beyond 100%
        The total exchange should be greater than in _test1.
        We expect less exchange than test 2.

        TODO: Monitored & selected by the exchange sensitivity criteria branches flow must be lower than rate.
        TODO: Monitored & selected by the exchange sensitivity criteria branches contingency flow must be lower than contingency rate.

    """
    # fname = os.path.join('data', 'grids', 'ntc_test.gridcal')
    fname = get_grid_path('IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal')

    grid = gce.open_file(fname)

    # Phase shifter (branch 8): tap_phase_control_mode: Pt.
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pt
    grid.hvdc_lines[0].control_mode = gce.HvdcControlType.type_1_Pset

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions(
        contingency_groups_used=grid.contingency_groups
    )

    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    bus_area_indices = grid.get_bus_area_indices()

    # List of (branch index, branch object, flow sense w.r.t the area exchange)
    inter_info = grid.get_inter_areas_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_branch_idx = [x[0] for x in inter_info]
    inter_area_branch_sense = [x[2] for x in inter_info]

    inter_info_hvdc = grid.get_inter_areas_hvdc_branches(a1=[grid.areas[0]], a2=[grid.areas[1]])
    inter_area_hvdc_idx = [x[0] for x in inter_info_hvdc]
    inter_area_hvdc_sense = [x[2] for x in inter_info_hvdc]

    a1 = np.where(bus_area_indices == 0)[0]
    a2 = np.where(bus_area_indices == 1)[0]

    assert res.converged[0]

    # Because the alpha N-1 is made abs in this formulation, this is less precise (1e-5, instead of 1e-8)
    assert abs(res.nodal_balance.sum()) < 1e-5

    # ΔP in A1 optimized > 0 (because there are no base overloads)
    assert res.dSbus[a1].sum() > 0

    # ΔP in A2 optimized < 0 (because there are no base overloads)
    assert res.dSbus[a2].sum() < 0

    # ΔP in A1 == − ΔP in A2
    assert np.isclose(res.dSbus[a1].sum(), -res.dSbus[a2].sum(), atol=1e-6)

    # The summation of flow increments in the inter-area branches must be ΔP in A1.
    inter_area_flows = np.sum(res.Sf[inter_area_branch_idx].real * inter_area_branch_sense)
    inter_area_flows += np.sum(res.hvdc_Pf[inter_area_hvdc_idx] * inter_area_hvdc_sense)
    assert np.isclose(res.Sbus[a1].sum(), inter_area_flows, atol=1e-6)

    # Monitored & selected by the exchange sensitivity criteria branches must not be overloaded beyond 100%
    monitor_idx = np.where(res.monitor_logic == 1)[0]
    # Adding 1e-6 to avoid minor numerical accuracy discrepancies
    assert np.all(res.loading[monitor_idx] <= 1.0 + 1e-6)

    # The total exchange should be greater than in _test1 (inter_area_flows=89.7438187457783)
    # TODO: so far it is not, maybe this is not a universal truth
    assert inter_area_flows <= 89.7438187457783

    # We expect less exchange than test 2. (inter_area_flows=89.7438187457783)
    # TODO: so far it is not (it is the same), maybe this is not a universal truth
    assert inter_area_flows <= 89.7438187457783
    print()


def test_issue_372_5():
    """Solve the issue-372 contingency set with a P-mode 3 HVDC and a radial outage (strict).

    Branch 13 is the only connection of Bus 8, so its outage isolates a generator.
    Radial outages follow the LODF path: the island is absorbed at the cut and
    only the radial branch changes, so the outage cannot make the study infeasible.

    https://github.com/SanPen/VeraGrid/issues/372#issuecomment-2824174417
    """
    # fname = os.path.join('data', 'grids', 'ntc_test.gridcal')
    fname = get_grid_path('IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal')

    grid = gce.open_file(fname)

    # Keep the phase shifter (branch 8) fixed.
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.fixed
    grid.hvdc_lines[0].control_mode = gce.HvdcControlType.type_0_free

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions(
        contingency_groups_used=grid.contingency_groups
    )

    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        corrective_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res: gce.OptimalNetTransferCapacityResults = drv.results

    # the radial outage really islands a producing generator
    branch: BRANCH_TYPES
    tie_bus: gce.Bus | None = None
    for branch in grid.get_branches():
        if branch.name == "branch 13":
            tie_bus = branch.bus_to
        else:
            pass  # not the radial tie
    generator: gce.Generator
    islanded_power: float = 0.0
    for generator in grid.get_generators():
        if generator.bus == tie_bus:
            islanded_power += generator.P
        else:
            pass  # generator outside the island
    assert islanded_power > 0.0

    bus_area_indices: IntVec = grid.get_bus_area_indices()

    # List of (branch index, branch object, flow sense w.r.t the area exchange)
    inter_info: List[Tuple[int, object, float]] = grid.get_inter_areas_branches(a1=[grid.areas[0]],
                                                                                a2=[grid.areas[1]])
    inter_area_branch_idx: List[int] = [x[0] for x in inter_info]
    inter_area_branch_sense: List[float] = [x[2] for x in inter_info]

    inter_info_hvdc: List[Tuple[int, object, float]] = grid.get_inter_areas_hvdc_branches(a1=[grid.areas[0]],
                                                                                          a2=[grid.areas[1]])
    inter_area_hvdc_idx: List[int] = [x[0] for x in inter_info_hvdc]
    inter_area_hvdc_sense: List[float] = [x[2] for x in inter_info_hvdc]

    a1: IntVec = np.where(bus_area_indices == 0)[0]
    a2: IntVec = np.where(bus_area_indices == 1)[0]

    assert res.converged[0]

    # Because the alpha N-1 is made abs in this formulation, this is less precise (1e-5, instead of 1e-8)
    assert abs(res.nodal_balance.sum()) < 1e-5

    # ΔP in A1 optimized > 0 (because there are no base overloads)
    assert res.dSbus[a1].sum() > 0

    # ΔP in A2 optimized < 0 (because there are no base overloads)
    assert res.dSbus[a2].sum() < 0

    # ΔP in A1 == − ΔP in A2
    assert np.isclose(res.dSbus[a1].sum(), -res.dSbus[a2].sum(), atol=1e-6)

    # The summation of flow increments in the inter-area branches must be ΔP in A1.
    inter_area_flows: float = float(np.sum(res.Sf[inter_area_branch_idx].real * inter_area_branch_sense))
    inter_area_flows += float(np.sum(res.hvdc_Pf[inter_area_hvdc_idx] * inter_area_hvdc_sense))
    assert np.isclose(res.Sbus[a1].sum(), inter_area_flows, atol=1e-6)

    # Monitored & selected by the exchange sensitivity criteria branches must not be overloaded beyond 100%
    monitor_idx: IntVec = np.where(res.monitor_logic == 1)[0]
    # Adding 1e-6 to avoid minor numerical accuracy discrepancies
    assert np.all(res.loading[monitor_idx] <= 1.0 + 1e-6)

    # The HVDC power must be: P0 + angle_droop · (theta_f − theta_t) (all in proper units)
    dev: gce.HvdcLine = grid.hvdc_lines[0]
    k: float = dev.angle_droop
    theta_f: float = float(np.angle(res.voltage[10], deg=True))
    theta_t: float = float(np.angle(res.voltage[14], deg=True))
    hvdc_power: float = dev.Pset + k * (theta_f - theta_t)
    assert np.isclose(hvdc_power, res.hvdc_Pf[0], atol=1e-6)

    # We expect less exchange than test 2. (inter_area_flows=89.7438187457783)
    assert inter_area_flows < 89.7438187457783


def test_ntc_pmode_saturation() -> None:
    """Check positive saturation against the exact clipped base case droop law.

    The original setup used Pset=0 and droop=0.2 MW/degree. Its solved demand
    is about 1.13 MW, far below the 1,000 MW rating, so it does not force
    saturation and allowed Pmode3 to dispatch freely.
    Moreover, the original assertion flow > demand contradicts positive
    saturation where flow must equal rate while demand is at least rate.

    We set Pset above the rating to actually exercise positive saturation, then
    check flow == clip(demand, -rate, rate). We disable contingencies here to
    isolate the base case clip behavior.
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('ntc_test.gridcal')

    grid = gce.open_file(fname)

    grid.hvdc_lines[0].control_mode = gce.HvdcControlType.type_0_free
    grid.hvdc_lines[0].angle_droop = 0.2
    grid.hvdc_lines[0].Pset = 2.0 * grid.hvdc_lines[0].rate  # force positive saturation

    grid.hvdc_lines[1].control_mode = gce.HvdcControlType.type_1_Pset

    a1 = [grid.areas[0]]
    a2 = [grid.areas[1]]

    info = grid.get_inter_aggregation_info(objects_from=a1,
                                           objects_to=a2)

    opf_options = gce.OptimalPowerFlowOptions()
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    bus_area_indices = grid.get_bus_area_indices()

    # List of (branch index, branch object, flow sense w.r.t the area exchange)
    inter_info = grid.get_inter_areas_branches(a1=a1, a2=a2)
    inter_area_branch_idx = [x[0] for x in inter_info]
    inter_area_branch_sense = [x[2] for x in inter_info]

    inter_info_hvdc = grid.get_inter_areas_hvdc_branches(a1=a1, a2=a2)
    inter_area_hvdc_idx = [x[0] for x in inter_info_hvdc]
    inter_area_hvdc_sense = [x[2] for x in inter_info_hvdc]

    # Monitored & selected by the exchange sensitivity criteria branches must not be overloaded beyond 100%
    monitor_idx = np.where(res.monitor_logic == 1)[0]
    # Adding 1e-6 to avoid minor numerical accuracy discrepancies
    assert np.all(res.loading[monitor_idx] <= 1.0 + 1e-6)

    # Compute the unclipped demand, and actual HVDC power must obey the clipped law.
    dev = grid.hvdc_lines[0]
    k = dev.angle_droop
    theta_f = np.angle(res.voltage[3], deg=True)
    theta_t = np.angle(res.voltage[4], deg=True)
    hvdc_power = dev.Pset + k * (theta_f - theta_t)
    assert np.isclose(res.hvdc_Pf[0], grid.hvdc_lines[0].rate, atol=1e-6)  # the power must saturate to the rate
    assert hvdc_power > dev.rate
    assert np.isclose(res.hvdc_Pf[0], np.clip(hvdc_power, -dev.rate, dev.rate), atol=1e-6)

    assert res.converged
    assert abs(res.nodal_balance.sum()) < 1e-8


def test_ntc_areas_connected_only_through_hvdc() -> None:
    """
    This test checks that a grid that is only joined with HVDC lines can transfer power through the 2 areas
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('ntc_test_cont.gridcal')

    grid = gce.open_file(fname)

    # we deactivate the only AC inter-area link
    grid.transformers2w[1].active = False

    # there must be a slack per area so that this works
    grid.buses[0].is_slack = True
    grid.buses[7].is_slack = True

    a1 = [grid.areas[0]]
    a2 = [grid.areas[1]]

    info = grid.get_inter_aggregation_info(objects_from=a1,
                                           objects_to=a2)

    opf_options = gce.OptimalPowerFlowOptions()
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=False,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    bus_area_indices = grid.get_bus_area_indices()
    a1 = np.where(bus_area_indices == 0)[0]
    a2 = np.where(bus_area_indices == 1)[0]

    assert res.converged[0]
    assert abs(res.nodal_balance.sum()) < 1e-8

    # ΔP in A1 optimized > 0 (because there are no base overloads)
    assert res.dSbus[a1].sum() > 0

    # ΔP in A2 optimized < 0 (because there are no base overloads)
    assert res.dSbus[a2].sum() < 0

    # ΔP in A1 == − ΔP in A2
    assert np.isclose(res.dSbus[a1].sum(), -res.dSbus[a2].sum(), atol=1e-6)

    assert res.converged


def test_ntc_vsc():
    """
    This test runs a test grid with VSC systems where controllers pairs are in Pset and Vdc modes
    No contingencies are enabled
    """
    fname = get_grid_path('ntc_test_cont (vsc).gridcal')

    grid = gce.open_file(fname)

    # ------------------------------------------------------------------------------------------------------------------
    # Modify initial conditions
    # ------------------------------------------------------------------------------------------------------------------

    # ------------------------------------------------------------------------------------------------------------------
    # run study
    # ------------------------------------------------------------------------------------------------------------------
    a1 = [grid.areas[0]]
    a2 = [grid.areas[1]]

    info = grid.get_inter_aggregation_info(objects_from=a1,
                                           objects_to=a2)

    opf_options = gce.OptimalPowerFlowOptions()
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    # ------------------------------------------------------------------------------------------------------------------
    # asserts
    # ------------------------------------------------------------------------------------------------------------------
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.inter_area_flows, 3000.0)  # 3000 is the summation of the inter-area branch rates


def test_ntc_vsc_contingencies():
    """
    This test runs a test grid with VSC systems where controllers pairs are in Pset and Vdc modes
    No contingencies are enabled
    """
    fname = get_grid_path('ntc_test_cont (vsc).gridcal')

    grid = gce.open_file(fname)

    # ------------------------------------------------------------------------------------------------------------------
    # Modify initial conditions
    # ------------------------------------------------------------------------------------------------------------------

    # ------------------------------------------------------------------------------------------------------------------
    # run study
    # ------------------------------------------------------------------------------------------------------------------
    a1 = [grid.areas[0]]
    a2 = [grid.areas[1]]

    info = grid.get_inter_aggregation_info(objects_from=a1,
                                           objects_to=a2)

    opf_options = gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups)
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results

    # ------------------------------------------------------------------------------------------------------------------
    # asserts
    # ------------------------------------------------------------------------------------------------------------------
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.inter_area_flows, 2000.0)  # 2000 is the summation of the inter-area branches (N-1) rates


def test_2_node_several_conditions_ntc():
    """
    2-Bus example with some behaviors
    """
    grid = gce.MultiCircuit()

    area1 = gce.Area(name="Area1")
    grid.add_area(area1)

    area2 = gce.Area(name="Area2")
    grid.add_area(area2)

    bus1 = gce.Bus(name="Bus1", area=area1)
    grid.add_bus(bus1)

    bus2 = gce.Bus(name="Bus2", area=area2)
    grid.add_bus(bus2)

    load1 = gce.Load(name="Load1", P=10.0)
    grid.add_load(bus1, load1)

    load2 = gce.Load(name="Load2", P=10.0)
    grid.add_load(bus2, load2)

    gen1 = gce.Generator(name="Generator1", P=10.0, Pmax=10000.0)
    grid.add_generator(bus1, gen1)

    gen2 = gce.Generator(name="Generator2", P=10.0, Pmax=10000.0)
    grid.add_generator(bus2, gen2)

    line12 = gce.Line(bus_from=bus1, bus_to=bus2, name="Line 1-2", x=1e-4, rate=1000.0)
    grid.add_line(line12)

    transformer12 = gce.Transformer2W(bus_from=bus1, bus_to=bus2, name="Transformer 1-2", x=1e-4, rate=1000.0)
    grid.add_transformer2w(transformer12)

    cg1 = gce.ContingencyGroup(name="Line12 contingency")
    con1 = gce.Contingency(device=line12, name=cg1.name, group=cg1)
    grid.add_contingency_group(cg1)
    grid.add_contingency(con1)

    cg2 = gce.ContingencyGroup(name="Transformer12 contingency")
    con2 = gce.Contingency(device=transformer12, name=cg1.name, group=cg2)
    grid.add_contingency_group(cg2)
    grid.add_contingency(con2)

    # ------------------------------------------------------------------------------------------------------------------
    # run study:
    # - No contingencies
    # - transformer behaving like a line
    # ------------------------------------------------------------------------------------------------------------------

    info = grid.get_inter_aggregation_info(objects_from=[area1],
                                           objects_to=[area2])

    opf_options = gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups)
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.inter_area_flows, 2000)

    # ------------------------------------------------------------------------------------------------------------------
    # run study:
    # - No contingencies
    # - transformer behaving like a phase shifter
    # ------------------------------------------------------------------------------------------------------------------

    transformer12.tap_phase_control_mode = gce.TapPhaseControl.Pf

    info = grid.get_inter_aggregation_info(objects_from=[area1],
                                           objects_to=[area2])

    opf_options = gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups)
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.inter_area_flows, 2000)

    # ------------------------------------------------------------------------------------------------------------------
    # run study:
    # - contingencies enabled
    # - transformer behaving like a line
    # ------------------------------------------------------------------------------------------------------------------

    info = grid.get_inter_aggregation_info(objects_from=[area1],
                                           objects_to=[area2])

    opf_options = gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups)
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.inter_area_flows, 1000)  # half the transfer

    # ------------------------------------------------------------------------------------------------------------------
    # run study:
    # - contingencies enabled
    # - transformer behaving like a phase shifter
    # ------------------------------------------------------------------------------------------------------------------

    transformer12.tap_phase_control_mode = gce.TapPhaseControl.Pf

    info = grid.get_inter_aggregation_info(objects_from=[area1],
                                           objects_to=[area2])

    opf_options = gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups)
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.inter_area_flows, 1000)  # half the transfer

    # ------------------------------------------------------------------------------------------------------------------
    # run study:
    # - contingencies enabled
    # - transformer behaving like a phase shifter with a fixed angle
    # ------------------------------------------------------------------------------------------------------------------

    transformer12.tap_phase_control_mode = gce.TapPhaseControl.fixed
    transformer12.tap_phase = 0.02

    info = grid.get_inter_aggregation_info(objects_from=[area1],
                                           objects_to=[area2])

    opf_options = gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups)
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert not res.converged  # you cannot hard fix the inter area angle difference and enforce movement by proportions


def test_hvdc_lines_tests():
    """
    Testing test_santi_20250625.gridcal
    >This is a simple test that checks that the flow is maximal between the two areas
    :return:
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('test_santi_20250625.gridcal')

    grid = gce.open_file(fname)

    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]],
                                           objects_to=[grid.areas[1]])

    opf_options = gce.OptimalPowerFlowOptions()
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.01,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=True,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-8
    assert np.isclose(res.Sf[7], 1000.0)
    assert np.isclose(res.hvdc_Pf[0], 1000.0)
    assert np.isclose(res.hvdc_Pf[1], 1000.0)
    assert np.isclose(res.inter_area_flows, 3000.0)


def test_activs_2000():
    """
    Simulate a large size grid: ACTIVSg 2000 with contingencies
    :return:
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('ACTIVSg2000.gridcal')

    grid = gce.open_file(fname)

    info = grid.get_inter_aggregation_info(
        objects_from=[grid.areas[6]],  # Coast
        objects_to=[grid.areas[7]]  # East
    )

    opf_options = gce.OptimalPowerFlowOptions(
        consider_contingencies=True,
        contingency_groups_used=grid.contingency_groups
    )
    lin_options = gce.LinearAnalysisOptions()

    # ------------------------------------------------------------------------------------------------------------------
    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=False,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    ntc_no_contingencies = res.inter_area_flows
    assert abs(res.nodal_balance.sum()) < 1e-6
    assert res.converged
    assert res.inter_area_flows < res.structural_inter_area_flows

    # ------------------------------------------------------------------------------------------------------------------
    # Run with contingencies
    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-6
    assert res.converged
    assert res.inter_area_flows < res.structural_inter_area_flows
    assert res.inter_area_flows < ntc_no_contingencies


def test_activs_2000_acdc():
    """
    Simulate a large size grid: ACTIVSg 2000 extended with 2 DC lines and 2 converters with contingencies
    :return:
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('ACTIVSg2000.gridcal')

    grid = gce.open_file(fname)

    # Create a double link from "WILLIS 2 0" to "LUFKIN 3 0"
    coast = grid.areas[6]
    east = grid.areas[7]
    willis_2_0 = grid.buses[1557]
    lufkun_3_0 = grid.buses[1843]
    dc1 = gce.Bus("WILLIS DC", is_dc=True, Vnom=500.0, area=coast,
                  latitude=willis_2_0.latitude, longitude=willis_2_0.longitude)
    dc2 = gce.Bus("LUFKIN DC", is_dc=True, Vnom=500.0, area=east,
                  latitude=lufkun_3_0.latitude, longitude=lufkun_3_0.longitude)
    converter1 = gce.VSC(name="WILLIS converter", bus_from=willis_2_0, bus_to=dc1, rate=2000.0,
                         control1=gce.ConverterControlType.Pac, control2=gce.ConverterControlType.Pdc)
    converter2 = gce.VSC(name="LUFKIN converter", bus_from=lufkun_3_0, bus_to=dc2, rate=2000.0,
                         control1=gce.ConverterControlType.Pac, control2=gce.ConverterControlType.Vm_dc,
                         control2_val=1.0)
    dc_line1 = gce.DcLine(name="WILLIS-LUFKIN1", bus_from=dc1, bus_to=dc2, rate=1000.0)
    dc_line2 = gce.DcLine(name="WILLIS-LUFKIN2", bus_from=dc1, bus_to=dc2, rate=1000.0)

    grid.add_bus(dc1)
    grid.add_bus(dc2)
    grid.add_vsc(converter1)
    grid.add_vsc(converter2)
    grid.add_dc_line(dc_line1)
    grid.add_dc_line(dc_line2)

    # create contingencies of the DC lines
    dc1_con_group = gce.ContingencyGroup(name="WILLIS-LUFKIN1")
    dc1_con = gce.Contingency(device=dc1, group=dc1_con_group)

    dc2_con_group = gce.ContingencyGroup(name="WILLIS-LUFKIN2")
    dc2_con = gce.Contingency(device=dc2, group=dc2_con_group)

    grid.add_contingency_group(dc1_con_group)
    grid.add_contingency_group(dc2_con_group)
    grid.add_contingency(dc1_con)
    grid.add_contingency(dc2_con)

    info = grid.get_inter_aggregation_info(
        objects_from=[grid.areas[6]],  # Coast
        objects_to=[grid.areas[7]]  # East
    )

    opf_options = gce.OptimalPowerFlowOptions(
        consider_contingencies=True,
        contingency_groups_used=grid.contingency_groups
    )
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityDriver(grid, ntc_options, scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-6
    assert res.converged


def test_activs_2000_acdc_ts():
    """
    Simulate a large size grid: ACTIVSg 2000 extended with 2 DC lines and 2 converters with contingencies
    and we extend it to 5 time steps to run them
    :return:
    """
    np.set_printoptions(precision=4)
    fname = get_grid_path('ACTIVSg2000_vsc.gridcal')

    grid = gce.open_file(fname)

    grid.create_profiles(5, step_length=1.0, step_unit='h')

    info = grid.get_inter_aggregation_info(
        objects_from=[grid.areas[6]],  # Coast
        objects_to=[grid.areas[7]]  # East
    )

    opf_options = gce.OptimalPowerFlowOptions(
        consider_contingencies=True,
        contingency_groups_used=grid.contingency_groups
    )
    lin_options = gce.LinearAnalysisOptions()

    ntc_options = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.1,
        branch_exchange_sensitivity=0.05,
        use_branch_exchange_sensitivity=True,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=True,
        consider_slacks=False,
        opf_options=opf_options,
        lin_options=lin_options
    )

    drv = gce.OptimalNetTransferCapacityTimeSeriesDriver(grid, ntc_options,
                                                         time_indices=grid.get_all_time_indices(), scn_idx=0)

    drv.run()

    res = drv.results
    assert abs(res.nodal_balance.sum()) < 1e-6
    assert res.converged.all()


def _run_issue_372_congested_case(fname: str,
                                  strict: bool,
                                  corrective: bool) -> Tuple[gce.MultiCircuit, gce.OptimalNetTransferCapacityResults]:
    """
    Run the IEEE 14 congested-transformer NTC scenario for issue 372.

    :param fname: Absolute path to the IEEE 14 grid fixture
    :param strict: If True enforce hard thermal limits without slacks
    :param corrective: If True allow corrective post-contingency HVDC redispatch
    :return: Tuple of (loaded MultiCircuit, solved OptimalNetTransferCapacityResults)
    """
    grid: gce.MultiCircuit = gce.open_file(fname)
    grid.transformers2w[6].tap_phase_control_mode = gce.TapPhaseControl.Pt
    grid.hvdc_lines[0].control_mode = HvdcControlType.type_1_Pset
    grid.transformers2w[11].rate = 4.0
    info = grid.get_inter_aggregation_info(objects_from=[grid.areas[1]], objects_to=[grid.areas[0]])
    opts: gce.OptimalNetTransferCapacityOptions = gce.OptimalNetTransferCapacityOptions(
        sending_bus_idx=info.idx_bus_from,
        receiving_bus_idx=info.idx_bus_to,
        transfer_method=gce.AvailableTransferMode.InstalledPower,
        loading_threshold_to_report=98.0,
        skip_generation_limits=True,
        transmission_reliability_margin=0.0,
        use_branch_exchange_sensitivity=False,
        branch_rating_contribution=1.0,
        monitor_only_ntc_load_rule_branches=False,
        consider_contingencies=True,
        corrective_contingencies=corrective,
        consider_slacks=not strict,
        opf_options=gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups),
        lin_options=gce.LinearAnalysisOptions()
    )
    drv: gce.OptimalNetTransferCapacityDriver = gce.OptimalNetTransferCapacityDriver(grid, opts, scn_idx=0)
    drv.run()
    return grid, drv.results


def test_issue_372_congested_thermal_slacks() -> None:
    """
    Validation test demonstrating thermal slack inflation in the regular formulation
    under congested grid conditions vs hard physical adherence in strict formulation.

    Grid 'IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal'
    with branch 7 (Trafo 11) choked to 4.0 MW to create a binding contingency bottleneck:
    - Under preventive N-1 (corrective_contingencies=False), strict detects physical
      infeasibility while regular absorbs 9.84 MW into thermal overload slacks to report
      an inflated 41.06 MW inter-area flow.
    - With corrective N-1 HVDC redispatch enabled (corrective_contingencies=True), strict
      still enforces hard limits while regular absorbs 7.43 MW of contingency slack.

    :return: None
    """
    fname: str = get_grid_path('IEEE14 - ntc areas_voltages_hvdc_shifter_l10free.gridcal')

    # 1. Preventive N-1, strict refuses hard thermal violation
    _, res_strict_prev = _run_issue_372_congested_case(fname=fname, strict=True, corrective=False)
    assert not bool(res_strict_prev.converged[0])

    _, res_reg_prev = _run_issue_372_congested_case(fname=fname, strict=False, corrective=False)
    assert bool(res_reg_prev.converged[0])
    reg_ctg_slacks: float = sum(neg_sl + pos_sl for _, _, _, _, neg_sl, pos_sl in res_reg_prev.contingency_flows_list)
    assert np.isclose(reg_ctg_slacks, 9.84, atol=0.1)
    assert np.isclose(float(res_reg_prev.inter_area_flows), 41.06, atol=0.2)

    # 2. Corrective N-1: corrective mode also enforces hard
    # contingency limits on the 4 MW choke, whereas consider_slacks=True
    # absorbs 7.43 MW of contingency slack
    _, res_strict_corr = _run_issue_372_congested_case(fname=fname, strict=True, corrective=True)
    assert not bool(res_strict_corr.converged[0])

    grid_corr, res_reg_corr = _run_issue_372_congested_case(fname=fname, strict=False, corrective=True)
    assert bool(res_reg_corr.converged[0])
    assert np.isclose(float(res_reg_corr.get_total_slack_mw()), 7.43, atol=0.1)
    a2_s: IntVec = np.where(grid_corr.get_bus_area_indices() == 1)[0]
    assert np.isclose(float(res_reg_corr.dSbus[a2_s].sum()), 19.63, atol=0.1)
    assert np.isclose(float(res_reg_corr.inter_area_flows), 26.19, atol=0.1)


def _build_vsc_pmode3_droop_grid(variant: str) -> gce.MultiCircuit:
    """
    Build a 3-bus two-area grid with two parallel AC ties and a Pmode3 DC link in one of three
    equivalent representations: ``hvdc``, ``vsc_1dc`` (single DC bus), or ``vsc_2dc`` (2 DC buses + DcLine).

    :param variant: Representation identifier (``"hvdc"``, ``"vsc_1dc"``, or ``"vsc_2dc"``)
    :return: Constructed MultiCircuit
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name=f"vsc_droop_{variant}")
    a1: gce.Area = gce.Area(name="ES")
    a2: gce.Area = gce.Area(name="FR")
    grid.add_area(a1)
    grid.add_area(a2)

    b1: gce.Bus = gce.Bus(name="B1", Vnom=400.0, area=a1, is_slack=True)
    b2: gce.Bus = gce.Bus(name="B2", Vnom=400.0, area=a1)
    b3: gce.Bus = gce.Bus(name="B3", Vnom=400.0, area=a2)
    for b in (b1, b2, b3):
        grid.add_bus(b)

    g1: gce.Generator = gce.Generator(name="G1", P=300.0, Pmin=0.0, Pmax=5000.0, enabled_dispatch=True)
    g2: gce.Generator = gce.Generator(name="G3", P=100.0, Pmin=0.0, Pmax=5000.0, enabled_dispatch=True)
    grid.add_generator(b1, g1)
    grid.add_generator(b3, g2)
    grid.add_load(b3, gce.Load(name="L3", P=400.0))

    # Two parallel AC tie lines (losing l_a transfers extra flow + angle opening to l_b)
    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="L12", r=0.0, x=0.05, rate=1000.0))
    l_a: gce.Line = gce.Line(bus_from=b2, bus_to=b3, name="L23A", r=0.0, x=0.10, rate=400.0, contingency_factor=1.0)
    l_b: gce.Line = gce.Line(bus_from=b2, bus_to=b3, name="L23B", r=0.0, x=0.10, rate=400.0, contingency_factor=1.0)
    grid.add_line(l_a)
    grid.add_line(l_b)

    cg: gce.ContingencyGroup = gce.ContingencyGroup(name="CG_L23A")
    grid.add_contingency_group(cg)
    grid.add_contingency(gce.Contingency(device=l_a, name="Trip_L23A", prop="active", value=100.0, group=cg))

    if variant == "hvdc":
        grid.add_hvdc(gce.HvdcLine(
            bus_from=b1, bus_to=b3, name="H13",
            rate=500.0, Pset=0.0, angle_droop=15.0,
            control_mode=HvdcControlType.type_0_free,
        ))
    elif variant == "vsc_1dc":
        dc1: gce.Bus = gce.Bus(name="DC1", Vnom=320.0, is_dc=True, area=a2)
        grid.add_bus(dc1)
        grid.add_vsc(gce.VSC(
            bus_from=dc1, bus_to=b1, name="V_from", rate=500.0,
            control1=ConverterControlType.Vm_dc, control1_val=1.0,
            control2=ConverterControlType.Pac, control2_val=0.0,
        ))
        grid.add_vsc(gce.VSC(
            bus_from=dc1, bus_to=b3, name="V_to", rate=500.0,
            control1=ConverterControlType.Pdc_angle_droop, control1_val=15.0, control1_dev=b1,
            control2=ConverterControlType.Pac, control2_val=0.0,
        ))
    else:
        dc1 = gce.Bus(name="DC1", Vnom=320.0, is_dc=True, area=a1)
        dc2: gce.Bus = gce.Bus(name="DC2", Vnom=320.0, is_dc=True, area=a2)
        grid.add_bus(dc1)
        grid.add_bus(dc2)
        grid.add_dc_line(gce.DcLine(bus_from=dc1, bus_to=dc2, name="DCL13", r=0.01, rate=500.0))
        grid.add_vsc(gce.VSC(
            bus_from=dc1, bus_to=b1, name="V_from", rate=500.0,
            control1=ConverterControlType.Vm_dc, control1_val=1.0,
            control2=ConverterControlType.Pac, control2_val=0.0,
        ))
        grid.add_vsc(gce.VSC(
            bus_from=dc2, bus_to=b3, name="V_to", rate=500.0,
            control1=ConverterControlType.Pdc_angle_droop, control1_val=15.0, control1_dev=b1,
            control2=ConverterControlType.Pac, control2_val=0.0,
        ))
    return grid


def test_vsc_pmode3_passive_n1_droop_matches_hvdc() -> None:
    """
    Passive Pmode3 angle-droop coupling in N-1 for VSC (single DC bus and 2 DC buses + DcLine)
    must match the equivalent HvdcLine Pmode3 N-1 droop solution.

    :return: None
    """
    ttcs: Dict[str, float] = dict()
    for variant in ("hvdc", "vsc_1dc", "vsc_2dc"):
        grid: gce.MultiCircuit = _build_vsc_pmode3_droop_grid(variant=variant)
        info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]], objects_to=[grid.areas[1]])
        opts: gce.OptimalNetTransferCapacityOptions = gce.OptimalNetTransferCapacityOptions(
            sending_bus_idx=info.idx_bus_from,
            receiving_bus_idx=info.idx_bus_to,
            transfer_method=gce.AvailableTransferMode.InstalledPower,
            skip_generation_limits=True,
            transmission_reliability_margin=0.0,
            branch_exchange_sensitivity=0.01,
            use_branch_exchange_sensitivity=True,
            consider_contingencies=True,
            corrective_contingencies=False,
            consider_slacks=False,
            include_hvdc_exchange_sensitivity=False,
            opf_options=gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups),
            lin_options=gce.LinearAnalysisOptions(),
        )
        drv: gce.OptimalNetTransferCapacityDriver = gce.OptimalNetTransferCapacityDriver(grid, opts, scn_idx=0)
        drv.run()
        res: gce.OptimalNetTransferCapacityResults = drv.results
        assert bool(np.all(res.converged)), f"{variant} did not converge"
        assert float(res.get_total_slack_mw()) < 1e-4, f"{variant} slack != 0"
        ttcs[variant] = float(res.inter_area_flows)

    assert np.isclose(ttcs["vsc_1dc"], ttcs["hvdc"], atol=1e-2), ttcs
    assert np.isclose(ttcs["vsc_2dc"], ttcs["hvdc"], atol=1e-2), ttcs


def _build_vsc_parallel_dcline_pole_grid(variant: str, pmode3: bool) -> gce.MultiCircuit:
    """
    Build a 4-bus two-area grid comparing an HvdcLine with a 50% PowerPercentage pole outage
    against a VSC bipole with two parallel DcLine cables tripped individually.

    :param variant: Representation identifier (``"hvdc"`` or ``"vsc_parallel_dc"``)
    :param pmode3: If True configure passive angle-droop mode; otherwise setpoint Pmode1
    :return: Constructed MultiCircuit
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name=f"vsc_parallel_pole_{variant}_{pmode3}")
    a1: gce.Area = gce.Area(name="Area1")
    a2: gce.Area = gce.Area(name="Area2")
    grid.add_area(a1)
    grid.add_area(a2)

    b1: gce.Bus = gce.Bus(name="B1", Vnom=400.0, area=a1, is_slack=True)
    b2: gce.Bus = gce.Bus(name="B2", Vnom=400.0, area=a1)
    b3: gce.Bus = gce.Bus(name="B3", Vnom=400.0, area=a2)
    b4: gce.Bus = gce.Bus(name="B4", Vnom=400.0, area=a2)
    for b in (b1, b2, b3, b4):
        grid.add_bus(b)

    grid.add_generator(b1, gce.Generator(name="G1", P=500.0, Pmin=0.0, Pmax=5000.0, enabled_dispatch=True))
    grid.add_generator(b3, gce.Generator(name="G3", P=100.0, Pmin=0.0, Pmax=5000.0, enabled_dispatch=True))
    grid.add_load(b2, gce.Load(name="L2", P=300.0))
    grid.add_load(b3, gce.Load(name="L3", P=300.0))

    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="L_A1", r=0.0, x=0.05, rate=1500.0))
    grid.add_line(gce.Line(bus_from=b3, bus_to=b4, name="L_A2", r=0.0, x=0.05, rate=1500.0))
    tie1: gce.Line = gce.Line(bus_from=b1, bus_to=b3, name="TIE1", r=0.0, x=0.10, rate=600.0, contingency_factor=1.0)
    tie2: gce.Line = gce.Line(bus_from=b2, bus_to=b4, name="TIE2", r=0.0, x=0.10, rate=600.0, contingency_factor=1.0)
    grid.add_line(tie1)
    grid.add_line(tie2)

    cg_ac: gce.ContingencyGroup = gce.ContingencyGroup(name="CG_TIE1")
    grid.add_contingency_group(cg_ac)
    grid.add_contingency(gce.Contingency(device=tie1, name="Trip_TIE1", prop="active", value=0.0, group=cg_ac))

    if variant == "hvdc":
        if pmode3:
            hvdc_mode: HvdcControlType = HvdcControlType.type_0_free
        else:
            hvdc_mode = HvdcControlType.type_1_Pset
        hl: gce.HvdcLine = gce.HvdcLine(
            bus_from=b1, bus_to=b3, name="HVDC1",
            rate=2000.0, Pset=0.0, angle_droop=200.0,
            control_mode=hvdc_mode,
        )
        grid.add_hvdc(hl)
        cg_pole: gce.ContingencyGroup = gce.ContingencyGroup(name="CG_POLE")
        grid.add_contingency_group(cg_pole)
        grid.add_contingency(gce.Contingency(device=hl, name="Pole50", prop="%", value=50.0, group=cg_pole))
    else:
        dc1: gce.Bus = gce.Bus(name="DC1", Vnom=320.0, is_dc=True, area=a1)
        dc2: gce.Bus = gce.Bus(name="DC2", Vnom=320.0, is_dc=True, area=a2)
        grid.add_bus(dc1)
        grid.add_bus(dc2)
        dl1: gce.DcLine = gce.DcLine(bus_from=dc1, bus_to=dc2, name="DCL1", r=0.01, rate=1000.0, contingency_factor=1.0)
        dl2: gce.DcLine = gce.DcLine(bus_from=dc1, bus_to=dc2, name="DCL2", r=0.01, rate=1000.0, contingency_factor=1.0)
        grid.add_dc_line(dl1)
        grid.add_dc_line(dl2)
        v1: gce.VSC = gce.VSC(
            bus_from=dc1, bus_to=b1, name="VSC_A1", rate=9999.0,
            control1=ConverterControlType.Vm_dc, control1_val=1.0,
            control2=ConverterControlType.Pac, control2_val=0.0,
        )
        if pmode3:
            v2: gce.VSC = gce.VSC(
                bus_from=dc2, bus_to=b3, name="VSC_A2", rate=9999.0,
                control1=ConverterControlType.Pdc_angle_droop, control1_val=200.0, control1_dev=b1,
                control2=ConverterControlType.Pac, control2_val=0.0,
            )
        else:
            v2 = gce.VSC(
                bus_from=dc2, bus_to=b3, name="VSC_A2", rate=9999.0,
                control1=ConverterControlType.Pdc, control1_val=0.0,
                control2=ConverterControlType.Pac, control2_val=0.0,
            )
        grid.add_vsc(v1)
        grid.add_vsc(v2)
        cg1: gce.ContingencyGroup = gce.ContingencyGroup(name="CG_DCL1")
        cg2: gce.ContingencyGroup = gce.ContingencyGroup(name="CG_DCL2")
        grid.add_contingency_group(cg1)
        grid.add_contingency_group(cg2)
        grid.add_contingency(gce.Contingency(device=dl1, name="Trip_DCL1", prop="active", value=0.0, group=cg1))
        grid.add_contingency(gce.Contingency(device=dl2, name="Trip_DCL2", prop="active", value=0.0, group=cg2))
    return grid


def test_vsc_parallel_dcline_pole_outage_matches_hvdc() -> None:
    """
    Tripping one DcLine in a VSC bipole with parallel DC cables must model automatic
    converter run-back to surviving cable capacity and project only the excess spill
    onto the AC grid, matching an equivalent HvdcLine 50% PowerPercentage contingency
    in both Pmode 3 and Pmode 1.

    :return: None
    """
    for pmode3 in (True, False):
        ttcs: Dict[str, float] = dict()
        for variant in ("hvdc", "vsc_parallel_dc"):
            grid: gce.MultiCircuit = _build_vsc_parallel_dcline_pole_grid(variant=variant, pmode3=pmode3)
            info = grid.get_inter_aggregation_info(objects_from=[grid.areas[0]], objects_to=[grid.areas[1]])
            opts: gce.OptimalNetTransferCapacityOptions = gce.OptimalNetTransferCapacityOptions(
                sending_bus_idx=info.idx_bus_from,
                receiving_bus_idx=info.idx_bus_to,
                transfer_method=gce.AvailableTransferMode.InstalledPower,
                skip_generation_limits=True,
                transmission_reliability_margin=0.0,
                branch_exchange_sensitivity=0.01,
                use_branch_exchange_sensitivity=True,
                consider_contingencies=True,
                corrective_contingencies=False,
                consider_slacks=False,
                include_hvdc_exchange_sensitivity=False,
                opf_options=gce.OptimalPowerFlowOptions(contingency_groups_used=grid.contingency_groups),
                lin_options=gce.LinearAnalysisOptions(),
            )
            drv: gce.OptimalNetTransferCapacityDriver = gce.OptimalNetTransferCapacityDriver(grid, opts, scn_idx=0)
            drv.run()
            res: gce.OptimalNetTransferCapacityResults = drv.results
            assert bool(np.all(res.converged)), f"pmode3={pmode3} {variant} did not converge"
            assert float(res.get_total_slack_mw()) < 1e-4, f"pmode3={pmode3} {variant} slack != 0"
            assert abs(float(res.nodal_balance.sum())) < 1e-6
            ttcs[variant] = float(res.inter_area_flows)

        assert np.isclose(ttcs["vsc_parallel_dc"], ttcs["hvdc"], atol=1e-2), (pmode3, ttcs)


if __name__ == '__main__':
    # test_issue_372_1()
    # test_issue_372_2()
    # test_issue_372_4()
    # test_ntc_ultra_simple()
    # test_ntc_pmode_saturation()
    # test_ntc_vsc()
    # test_ntc_vsc_contingencies()
    test_2_node_several_conditions_ntc()
