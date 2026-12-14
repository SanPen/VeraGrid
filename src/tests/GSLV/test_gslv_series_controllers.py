"""Series-controller parity through the public VeraGrid/pygslv boundary."""
from enum import Enum

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, pg
from VeraGridEngine.Compilers.Gslv.Simulations.power_flow import get_gslv_pf_options
from VeraGridEngine.enumerations import TcscControlMode, UpfcControlMode
from VeraGridEngine.Devices.Profiles.profile_enum import ProfileEnum
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv


class SeriesCase(Enum):
    """Independent reference controller workflows."""
    TCSC = 0
    TCSC_LIMIT = 1
    TCSC_FIXED = 2
    SSSC = 3
    IPFC = 4
    IPFC_VOLTAGE = 5


def build_series_grid(case: SeriesCase) -> vg.MultiCircuit:
    """Build the reference three/four-bus FACTS fixtures.

    :param case: Controller configuration.
    :return: Circuit with a meshed series controller.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    b1: vg.Bus = vg.Bus(name="B1", Vnom=110.0, is_slack=True)
    b2: vg.Bus = vg.Bus(name="B2", Vnom=110.0)
    b3: vg.Bus = vg.Bus(name="B3", Vnom=110.0)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_bus(b3)
    grid.add_generator(b1, vg.Generator(name="G1", P=0.0, vset=1.02))
    grid.add_line(vg.Line(bus_from=b1, bus_to=b2, name="L12", r=0.005, x=0.04))
    grid.add_line(vg.Line(bus_from=b1, bus_to=b3, name="L13", r=0.01, x=0.06))
    if case in (SeriesCase.IPFC, SeriesCase.IPFC_VOLTAGE):
        b4: vg.Bus = vg.Bus(name="B4", Vnom=110.0)
        grid.add_bus(b4)
        grid.add_load(b3, vg.Load(P=60.0, Q=15.0))
        grid.add_load(b4, vg.Load(P=50.0, Q=15.0))
        grid.add_line(vg.Line(bus_from=b1, bus_to=b4, name="L14", r=0.01, x=0.06))
        master: vg.IPFC = vg.IPFC(bus_from=b2, bus_to=b3, name="master", Pfset=35.0, Qfset=10.0)
        slave: vg.IPFC = vg.IPFC(bus_from=b2, bus_to=b4, name="slave", Pfset=28.0, Qfset=8.0,
                                  is_master=False, master_ipfc=master)
        if case == SeriesCase.IPFC_VOLTAGE:
            master.control_mode = UpfcControlMode.SeriesVoltage
            master.Vcr_mag = 0.02
            master.Vcr_angle = 0.4
            slave.control_mode = UpfcControlMode.SeriesVoltage
            slave.Vcr_mag = 0.01
            slave.Vcr_angle = -0.3
        else:
            pass
        # Deliberately export the slave before its master.
        grid.add_ipfc(slave)
        grid.add_ipfc(master)
    elif case == SeriesCase.SSSC:
        grid.add_load(b3, vg.Load(P=80.0, Q=20.0))
        grid.add_sssc(vg.SSSC(bus_from=b2, bus_to=b3, r=0.0, x=0.05, Pfset=52.0))
    else:
        grid.add_load(b3, vg.Load(P=90.0, Q=20.0))
        tcsc: vg.TCSC = vg.TCSC(bus_from=b2, bus_to=b3, r=0.005, x=0.08,
                                  x_min=0.01, x_max=0.12, Pfset=45.0)
        if case == SeriesCase.TCSC_LIMIT:
            tcsc.X_min = 0.04
            tcsc.Pfset = 55.0
        elif case == SeriesCase.TCSC_FIXED:
            tcsc.control_mode = TcscControlMode.FixedReactance
            tcsc.X = 0.03
        else:
            pass
        grid.add_tcsc(tcsc)
    return grid


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("case", tuple(SeriesCase))
@pytest.mark.parametrize("solver", (vg.SolverType.NR, vg.SolverType.LM, vg.SolverType.PowellDogLeg))
def test_series_controller_snapshot(case: SeriesCase, solver: vg.SolverType) -> None:
    """Compare terminal flows, voltage, limits and shared DC-link balance.

    :param case: Reference controller configuration.
    :param solver: Native solver compared with the explicitly converged reference LM oracle.
    :return: None.
    """
    grid: vg.MultiCircuit = build_series_grid(case)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=solver, retry_with_other_methods=False, control_q=True, tolerance=1e-9, max_iter=100)
    # The reference flat-start series-X Jacobian is singular for NR/Powell.
    # Its default retry path reaches LM; use LM explicitly as the oracle.
    if solver == vg.SolverType.PowellDogLeg:
        assert get_gslv_pf_options(options).solver_type == pg.SolverType.PowellDogLeg
    else:
        pass
    reference_options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=vg.SolverType.LM, retry_with_other_methods=False,
        control_q=True, tolerance=1e-9, max_iter=100)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, reference_options, engine=vg.EngineType.VeraGrid)
    external: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert reference.results.converged and external.results.converged
    np.testing.assert_array_equal(external.results.branch_names, reference.results.branch_names)
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-7)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    np.testing.assert_allclose(external.results.St, reference.results.St, atol=1e-5)
    if case == SeriesCase.TCSC:
        assert np.isclose(external.results.Sf[-1].real, 45.0, atol=1e-5)
    elif case == SeriesCase.TCSC_LIMIT:
        assert external.results.Sf[-1].real < 54.0
    elif case == SeriesCase.SSSC:
        assert np.isclose(external.results.Sf[-1].real, 52.0, atol=1e-5)
        assert np.isclose((external.results.Sf[-1] + external.results.St[-1]).real, 0.0, atol=1e-5)
    elif case == SeriesCase.IPFC:
        np.testing.assert_allclose(-external.results.St[-1], 35.0 + 10.0j, atol=1e-5)
        assert np.isclose(-external.results.St[-2].imag, 8.0, atol=1e-5)
        assert np.isclose(np.sum(external.results.Sf[-2:] + external.results.St[-2:]).real, 0.0, atol=0.1)
    else:
        pass


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("case", (SeriesCase.TCSC, SeriesCase.SSSC, SeriesCase.IPFC))
@pytest.mark.parametrize("scenario", (0, 1))
@pytest.mark.parametrize("sparse", (False, True))
def test_series_controller_selected_times(case: SeriesCase, scenario: int, sparse: bool) -> None:
    """Retain selected profiles, changing modes and forward master links.

    :param case: Controller family.
    :param scenario: Selected scenario column.
    :param sparse: Force sparse or dense TCSC enum storage.
    :return: None.
    """
    grid: vg.MultiCircuit = build_series_grid(case)
    grid.format_profiles(index=np.array([0, 1, 2]))
    grid.add_scenario(vg.StochasticScenario(name="alternative"))
    if case == SeriesCase.TCSC:
        tcsc: vg.TCSC = grid.tcsc_devices[0]
        tcsc.Pfset_prof = np.array([[42., 44.], [50., 52.], [46., 48.]])
        tcsc.X_prof = np.array([[.03, .04], [.05, .06], [.07, .08]])
        tcsc.control_mode_prof = ProfileEnum(
            default_value=TcscControlMode.ActivePower, enum_type=TcscControlMode,
            sparsity_threshold=0.0 if sparse else 1.0, arr=np.array([
            [TcscControlMode.FixedReactance, TcscControlMode.FixedReactance],
            [TcscControlMode.ActivePower, TcscControlMode.FixedReactance],
            [TcscControlMode.ActivePower, TcscControlMode.ActivePower]], dtype=object))
        if sparse:
            tcsc.control_mode_prof.create_sparse(size=3, default_value=TcscControlMode.ActivePower)
            tcsc.control_mode_prof.set_at(0, 0, TcscControlMode.FixedReactance)
            tcsc.control_mode_prof.set_at(0, 1, TcscControlMode.FixedReactance)
            tcsc.control_mode_prof.set_at(1, 1, TcscControlMode.FixedReactance)
        else:
            pass
        assert tcsc.control_mode_prof.is_sparse == sparse
    elif case == SeriesCase.SSSC:
        grid.sssc_devices[0].Pfset_prof = np.array([[48., 50.], [51., 53.], [54., 56.]])
    else:
        grid.ipfc_devices[0].Pfset_prof = np.array([[24., 26.], [28., 30.], [32., 34.]])
        grid.ipfc_devices[0].Qfset_prof = np.array([[6., 7.], [8., 9.], [10., 11.]])
        grid.ipfc_devices[1].Pfset_prof = np.array([[30., 32.], [35., 37.], [40., 42.]])
        grid.ipfc_devices[1].Qfset_prof = np.array([[8., 9.], [10., 11.], [12., 13.]])
    selected: np.ndarray = np.array([2, 0, 2], dtype=int)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(
        solver_type=vg.SolverType.LM, retry_with_other_methods=False,
        control_q=True, tolerance=1e-9, max_iter=100)
    reference: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.VeraGrid, scn_idx=scenario)
    external: vg.PowerFlowTimeSeriesDriver = vg.PowerFlowTimeSeriesDriver(
        grid=grid, options=options, time_indices=selected, engine=vg.EngineType.GSLV, scn_idx=scenario)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert np.all(reference.results.converged_values) and np.all(external.results.converged_values)
    np.testing.assert_allclose(external.results.voltage, reference.results.voltage, atol=1e-7)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    np.testing.assert_allclose(external.results.St, reference.results.St, atol=1e-5)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("case", (SeriesCase.TCSC, SeriesCase.SSSC, SeriesCase.IPFC))
def test_series_controller_branch_metadata(case: SeriesCase) -> None:
    """Preserve nondefault branch fields used by ratings, studies and events.

    :param case: Exported controller family.
    :return: None.
    """
    grid: vg.MultiCircuit = build_series_grid(case)
    source: vg.TCSC | vg.SSSC | vg.IPFC
    if case == SeriesCase.TCSC:
        source = grid.tcsc_devices[0]
    elif case == SeriesCase.SSSC:
        source = grid.sssc_devices[0]
    else:
        source = grid.ipfc_devices[0]
    source.monitor_loading = False
    source.contingency_enabled = False
    source.design_rate = 123.0
    source.capex = 23.0
    source.opex = 4.0
    source.mttf = 200.0
    source.mttr = 2.0
    grid.format_profiles(index=np.array([0, 1, 2]))
    source.rate_prof = np.array([80.0, 90.0, 100.0])
    source.Cost_prof = np.array([6.0, 7.0, 8.0])
    source.contingency_factor_prof = np.array([1.1, 1.2, 1.3])
    source.protection_rating_factor_prof = np.array([1.4, 1.5, 1.6])
    native: pg.MultiCircuit
    native, _ = to_gslv(grid, use_time_series=True, scn_idx=0, time_indices=np.array([2, 0, 2]))
    target: pg.BranchParent
    if case == SeriesCase.TCSC:
        target = native.tcscs[0]
    elif case == SeriesCase.SSSC:
        target = native.ssscs[0]
    else:
        target = native.ipfcs[0]
        assert native.ipfcs[0].master_ipfc.get_idtag() == native.ipfcs[1].get_idtag()
    assert target.get_idtag() == source.idtag
    assert target.capex == 23.0 and target.opex == 4.0
    assert target.mttf == 200.0 and target.mttr == 2.0
    assert target.monitor_loading.to_list() == [False, False, False]
    assert target.contingency_enabled.to_list() == [False, False, False]
    np.testing.assert_array_equal(target.design_rate.to_list(), [123.0, 123.0, 123.0])
    np.testing.assert_array_equal(target.rate.to_list(), [100.0, 80.0, 100.0])
    np.testing.assert_array_equal(target.cost.to_list(), [8.0, 6.0, 8.0])
    np.testing.assert_allclose(target.contingency_factor.to_list(), [1.3, 1.1, 1.3])
    np.testing.assert_allclose(target.protection_rating_factor.to_list(), [1.6, 1.4, 1.6])
