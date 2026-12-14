# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import SolverType


def _build_meshed_upfc_grid(vsh: float = 1.03,
                            pfset: float = 60.0,
                            qfset: float = 20.0,
                            rs: float = 0.01,
                            xs: float = 0.05) -> tuple[gce.MultiCircuit, gce.Bus, gce.Bus, gce.UPFC]:
    """
    Build a 4-bus meshed AC grid with a UPFC controlling power flow and sending-end voltage.

    :param vsh: Shunt voltage magnitude setpoint (p.u.)
    :param pfset: Series active power setpoint (MW)
    :param qfset: Series reactive power setpoint (MVAr)
    :param rs: Series resistance (p.u.)
    :param xs: Series reactance (p.u.)
    :return: (MultiCircuit, bus_from, bus_to, UPFC)
    """
    grid = gce.MultiCircuit(Sbase=100.0)

    b1 = gce.Bus(name="Bus1_Slack", Vnom=110.0, is_slack=True)
    b2 = gce.Bus(name="Bus2_From", Vnom=110.0)
    b3 = gce.Bus(name="Bus3_To", Vnom=110.0)
    b4 = gce.Bus(name="Bus4_Load", Vnom=110.0)

    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_bus(b3)
    grid.add_bus(b4)

    grid.add_generator(b1, gce.Generator(name="Gen1", P=0.0, vset=1.02))
    grid.add_load(b3, gce.Load(name="Load3", P=80.0, Q=30.0))
    grid.add_load(b4, gce.Load(name="Load4", P=40.0, Q=15.0))

    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="L12", r=0.01, x=0.05, b=0.02))
    grid.add_line(gce.Line(bus_from=b1, bus_to=b4, name="L14", r=0.015, x=0.06, b=0.02))
    grid.add_line(gce.Line(bus_from=b4, bus_to=b3, name="L43", r=0.01, x=0.05, b=0.02))

    upfc = gce.UPFC(
        bus_from=b2,
        bus_to=b3,
        name="UPFC_23",
        rs=rs,
        xs=xs,
        rp=0.0,
        xp=0.0,
        vp=vsh,
        Pset=pfset,
        Qset=qfset,
        rate=200.0,
    )
    grid.add_upfc(upfc)

    return grid, b2, b3, upfc


@pytest.mark.parametrize("solver_type", [SolverType.NR, SolverType.LM, SolverType.PowellDogLeg])
@pytest.mark.parametrize("autodiff", [False, True])
def test_upfc_series_shunt_power_flow(solver_type: SolverType, autodiff: bool) -> None:
    """
    Verify UPFC shunt voltage regulation, series P/Q flow control, and DC-link active power balance.
    """
    vsh: float = 1.03
    pfset: float = 60.0
    qfset: float = 20.0
    rs: float = 0.01
    grid, b_from, b_to, upfc = _build_meshed_upfc_grid(vsh=vsh, pfset=pfset, qfset=qfset, rs=rs)

    options = gce.PowerFlowOptions(
        solver_type=solver_type,
        tolerance=1e-9,
        max_iter=30,
        use_autodiff_jacobian=autodiff,
    )
    res = gce.power_flow(grid, options)

    assert res.converged, f"Power flow did not converge for {solver_type}, autodiff={autodiff}"

    bus_idx_from: int = grid.buses.index(b_from)
    bus_idx_to: int = grid.buses.index(b_to)
    upfc_br_idx: int = res.branch_names.tolist().index(upfc.name)

    # Shunt converter holds sending-end bus voltage magnitude at Vsh
    assert np.isclose(np.abs(res.voltage[bus_idx_from]), vsh, atol=1e-7)

    # Series converter enforces delivered P and Q at receiving-end bus
    assert np.isclose(-res.St[upfc_br_idx].real, pfset, atol=1e-6)
    assert np.isclose(-res.St[upfc_br_idx].imag, qfset, atol=1e-6)

    # Active power balance across the DC link: Pf = Pfset + I_s^2 * R
    vm_to: float = float(np.abs(res.voltage[bus_idx_to]))
    s_to_pu: complex = complex(pfset, qfset) / grid.Sbase
    expected_loss_mw: float = (np.abs(s_to_pu) ** 2 / (vm_to ** 2)) * rs * grid.Sbase
    assert np.isclose(res.losses[upfc_br_idx].real, expected_loss_mw, atol=1e-6)
    assert np.isclose(res.Sf[upfc_br_idx].real, pfset + expected_loss_mw, atol=1e-6)

    # Nodal power balance at the PQ buses (Bus 2 has 0 load/gen; Bus 3 has Load3)
    assert np.isclose(res.Sbus[bus_idx_from].real, 0.0, atol=1e-6)
    assert np.isclose(res.Sbus[bus_idx_from].imag, 0.0, atol=1e-6)
    assert np.isclose(res.Sbus[bus_idx_to].real, -80.0, atol=1e-6)
    assert np.isclose(res.Sbus[bus_idx_to].imag, -30.0, atol=1e-6)


def test_upfc_on_pv_sending_bus() -> None:
    """
    Verify UPFC series power flow control when sending-end bus already has a PV generator.
    """
    grid, b_from, _, upfc = _build_meshed_upfc_grid(vsh=1.03, pfset=45.0, qfset=10.0, rs=0.0)
    grid.add_generator(b_from, gce.Generator(name="Gen2", P=20.0, vset=1.01))

    options = gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9, max_iter=30)
    res = gce.power_flow(grid, options)

    assert res.converged
    bus_idx_from: int = grid.buses.index(b_from)
    upfc_br_idx: int = res.branch_names.tolist().index(upfc.name)

    # Existing PV generator keeps its setpoint
    assert np.isclose(np.abs(res.voltage[bus_idx_from]), 1.01, atol=1e-7)
    # Series converter still enforces Pfset and Qfset
    assert np.isclose(-res.St[upfc_br_idx].real, 45.0, atol=1e-6)
    assert np.isclose(-res.St[upfc_br_idx].imag, 10.0, atol=1e-6)


def test_upfc_time_series_power_flow() -> None:
    """
    Verify UPFC power flow works in time-series simulation (compiler update_data path).
    """
    grid, b_from, _, upfc = _build_meshed_upfc_grid(vsh=1.04, pfset=55.0, qfset=15.0, rs=0.005)
    grid.format_profiles(index=np.array([0, 1]))

    options = gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9, max_iter=30)
    ts_driver = gce.PowerFlowTimeSeriesDriver(grid=grid, options=options, scn_idx=0)
    ts_driver.run()

    bus_idx_from: int = grid.buses.index(b_from)
    upfc_br_idx: int = ts_driver.results.branch_names.tolist().index(upfc.name)

    assert np.allclose(np.abs(ts_driver.results.voltage[:, bus_idx_from]), 1.04, atol=1e-7)
    assert np.allclose(-ts_driver.results.St[:, upfc_br_idx].real, 55.0, atol=1e-6)
    assert np.allclose(-ts_driver.results.St[:, upfc_br_idx].imag, 15.0, atol=1e-6)


def test_upfc_inactive_and_reverse_power() -> None:
    """
    Verify inactive UPFCs pass no power and active UPFCs support negative Pfset/Qfset.
    """
    grid, b_from, b_to, upfc = _build_meshed_upfc_grid(vsh=1.02, pfset=-30.0, qfset=-10.0, rs=0.01)
    inactive_upfc = gce.UPFC(
        bus_from=b_from,
        bus_to=b_to,
        name="UPFC_inactive",
        active=False,
        vp=1.08,
        Pset=100.0,
        Qset=50.0,
    )
    grid.add_upfc(inactive_upfc)

    options = gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9, max_iter=30)
    res = gce.power_flow(grid, options)

    assert res.converged
    bus_idx_from: int = grid.buses.index(b_from)
    active_idx: int = res.branch_names.tolist().index(upfc.name)
    inactive_idx: int = res.branch_names.tolist().index(inactive_upfc.name)

    # Inactive UPFC does not override Vsh or inject power
    assert np.isclose(np.abs(res.voltage[bus_idx_from]), 1.02, atol=1e-7)
    assert np.isclose(res.Sf[inactive_idx], 0.0 + 0.0j, atol=1e-9)
    assert np.isclose(res.St[inactive_idx], 0.0 + 0.0j, atol=1e-9)

    # Active UPFC enforces reverse power flow
    assert np.isclose(-res.St[active_idx].real, -30.0, atol=1e-6)
    assert np.isclose(-res.St[active_idx].imag, -10.0, atol=1e-6)


def test_multiple_upfcs_and_islands() -> None:
    """
    Verify multiple UPFCs (including parallel UPFCs and separate islands) via precomputed indices.
    """
    grid, b_from, b_to, upfc1 = _build_meshed_upfc_grid(vsh=1.03, pfset=35.0, qfset=12.0, rs=0.01)
    upfc2 = gce.UPFC(
        bus_from=b_from,
        bus_to=b_to,
        name="UPFC_23_parallel",
        rs=0.02,
        xs=0.05,
        vp=1.03,
        Pset=25.0,
        Qset=8.0,
        rate=200.0,
    )
    grid.add_upfc(upfc2)

    # Second independent AC island without UPFCs
    b5 = gce.Bus(name="Island2_Slack", Vnom=110.0, is_slack=True)
    b6 = gce.Bus(name="Island2_Load", Vnom=110.0)
    grid.add_bus(b5)
    grid.add_bus(b6)
    grid.add_generator(b5, gce.Generator(name="Gen_I2", P=0.0, vset=1.0))
    grid.add_load(b6, gce.Load(name="Load_I2", P=20.0, Q=5.0))
    grid.add_line(gce.Line(bus_from=b5, bus_to=b6, name="L56", r=0.01, x=0.05, b=0.01))

    options = gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9, max_iter=30)
    res = gce.power_flow(grid, options)

    assert res.converged
    idx1: int = res.branch_names.tolist().index(upfc1.name)
    idx2: int = res.branch_names.tolist().index(upfc2.name)
    assert np.isclose(-res.St[idx1].real, 35.0, atol=1e-6)
    assert np.isclose(-res.St[idx1].imag, 12.0, atol=1e-6)
    assert np.isclose(-res.St[idx2].real, 25.0, atol=1e-6)
    assert np.isclose(-res.St[idx2].imag, 8.0, atol=1e-6)
    assert np.isclose(np.abs(res.voltage[grid.buses.index(b_from)]), 1.03, atol=1e-7)
    assert np.isclose(res.Sbus[grid.buses.index(b_to)].real, -80.0, atol=1e-6)
    assert np.isclose(res.Sbus[grid.buses.index(b_to)].imag, -30.0, atol=1e-6)


def test_upfc_profiles_time_series() -> None:
    """
    Verify time-varying UPFC profiles (Vsh_prof, Pfset_prof, Qfset_prof) in time-series power flow.
    """
    grid, b_from, _, upfc = _build_meshed_upfc_grid(vsh=1.02, pfset=40.0, qfset=10.0, rs=0.005)
    grid.format_profiles(index=np.array([0, 1]))
    upfc.Vsh_prof = np.array([1.01, 1.04])
    upfc.Pfset_prof = np.array([30.0, 65.0])
    upfc.Qfset_prof = np.array([5.0, 20.0])

    options = gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9, max_iter=30)
    ts_driver = gce.PowerFlowTimeSeriesDriver(grid=grid, options=options, scn_idx=0)
    ts_driver.run()

    bus_idx_from: int = grid.buses.index(b_from)
    upfc_br_idx: int = ts_driver.results.branch_names.tolist().index(upfc.name)

    assert np.allclose(np.abs(ts_driver.results.voltage[:, bus_idx_from]), [1.01, 1.04], atol=1e-7)
    assert np.allclose(-ts_driver.results.St[:, upfc_br_idx].real, [30.0, 65.0], atol=1e-6)
    assert np.allclose(-ts_driver.results.St[:, upfc_br_idx].imag, [5.0, 20.0], atol=1e-6)


def test_upfc_linear_pf_and_ptdf() -> None:
    """
    Verify UPFC handling in Linear (DC) power flow and LinearAnalysis PTDF.
    """
    grid, b_from, b_to, upfc = _build_meshed_upfc_grid(vsh=1.03, pfset=50.0, qfset=15.0, rs=0.01)

    lin_res = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.Linear))
    upfc_br_idx: int = lin_res.branch_names.tolist().index(upfc.name)
    assert lin_res.converged
    assert np.isclose(lin_res.Sf[upfc_br_idx].real, 50.0, atol=1e-6)
    assert np.isclose(np.abs(lin_res.voltage[grid.buses.index(b_from)]), 1.03, atol=1e-6)

    lin_analysis = gce.LinearAnalysisDriver(grid=grid, options=gce.LinearAnalysisOptions())
    lin_analysis.run()
    ptdf = lin_analysis.results.PTDF
    assert np.allclose(ptdf[upfc_br_idx, :], 0.0, atol=1e-12)
    assert np.isfinite(ptdf).all()


def test_upfc_linear_opf() -> None:
    """
    Verify Linear OPF dispatches active UPFC flow within its rating.
    """
    grid, _, _, upfc = _build_meshed_upfc_grid(vsh=1.03, pfset=50.0, qfset=15.0, rs=0.01)
    opf_driver = gce.OptimalPowerFlowDriver(
        grid=grid,
        options=gce.OptimalPowerFlowOptions(solver=SolverType.LINEAR_OPF),
    )
    opf_driver.run()

    upfc_br_idx: int = opf_driver.results.branch_names.tolist().index(upfc.name)
    assert opf_driver.results.converged
    assert abs(opf_driver.results.Sf[upfc_br_idx]) <= upfc.rate + 1e-6


def test_upfc_shunt_reactive_limit_clamping() -> None:
    """
    Verify UPFC clamps shunt reactive power at Qsh_max/Qsh_min and releases bus_from voltage.
    """
    grid, b_from, b_to, upfc = _build_meshed_upfc_grid(vsh=1.08, pfset=50.0, qfset=15.0, rs=0.01)
    upfc.Qsh_max = 10.0
    upfc.Qsh_min = -10.0

    options = gce.PowerFlowOptions(
        solver_type=SolverType.NR,
        tolerance=1e-9,
        max_iter=30,
        control_q=True,
    )
    res = gce.power_flow(grid, options)

    assert res.converged
    bus_idx_from: int = grid.buses.index(b_from)
    bus_idx_to: int = grid.buses.index(b_to)
    upfc_br_idx: int = res.branch_names.tolist().index(upfc.name)

    # Shunt hit Qsh_max, so sending bus voltage drops below Vsh=1.08
    assert np.abs(res.voltage[bus_idx_from]) < 1.08 - 1e-4

    # Series converter still enforces Pfset and Qfset
    assert np.isclose(-res.St[upfc_br_idx].real, 50.0, atol=1e-6)
    assert np.isclose(-res.St[upfc_br_idx].imag, 15.0, atol=1e-6)

    # Shunt reactive injection equals Qsh_max (Sf.imag = Q_se_from - Qsh_max)
    s_to_pu: complex = complex(50.0, 15.0) / grid.Sbase
    is_pu: complex = np.conj(s_to_pu / res.voltage[bus_idx_to])
    q_se_f_mvar: float = float((res.voltage[bus_idx_from] * np.conj(is_pu)).imag * grid.Sbase)
    q_sh_inj_mvar: float = q_se_f_mvar - float(res.Sf[upfc_br_idx].imag)
    assert np.isclose(q_sh_inj_mvar, 10.0, atol=1e-5)

    # Nodal Q balance at bus_from is satisfied
    assert np.isclose(res.Sbus[bus_idx_from].imag, 0.0, atol=1e-5)


def test_upfc_psse_raw_roundtrip(tmp_path) -> None:
    """
    Verify active and inactive UPFCs round-trip cleanly through PSS/E .raw export and import.
    """
    grid, b_from, b_to, upfc = _build_meshed_upfc_grid(vsh=1.03, pfset=50.0, qfset=15.0, rs=0.01, xs=0.05)
    upfc.Qsh_min = -40.0
    upfc.Qsh_max = 40.0
    upfc.Vcr_max = 0.25

    inactive_upfc = gce.UPFC(
        bus_from=b_from,
        bus_to=b_to,
        name="UPFC_OFF",
        active=False,
        rs=0.02,
        xs=0.06,
        vp=1.01,
        Pset=10.0,
        Qset=5.0,
        rate=150.0,
    )
    grid.add_upfc(inactive_upfc)

    raw_path = tmp_path / "upfc_roundtrip.raw"
    gce.save_file(grid, str(raw_path))
    reloaded = gce.open_file(str(raw_path))

    assert len(reloaded.upfc_devices) == 2
    by_name = {u.name.strip(): u for u in reloaded.upfc_devices}
    u_on = by_name[upfc.name]
    u_off = by_name[inactive_upfc.name]

    assert u_on.active is True
    assert np.isclose(u_on.R, 0.01, atol=1e-6)
    assert np.isclose(u_on.X, 0.05, atol=1e-6)
    assert np.isclose(u_on.Vsh, 1.03, atol=1e-6)
    assert np.isclose(u_on.Pfset, 50.0, atol=1e-6)
    assert np.isclose(u_on.Qfset, 15.0, atol=1e-6)
    assert np.isclose(u_on.Qsh_max, 40.0, atol=1e-6)
    assert np.isclose(u_on.Qsh_min, -40.0, atol=1e-6)
    assert np.isclose(u_on.Vcr_max, 0.25, atol=1e-6)
    assert u_off.active is False


def test_upfc_series_voltage_mode_and_mode4_roundtrip(tmp_path) -> None:
    """
    Verify UPFC SeriesVoltage mode (PSS/E MODE 4) in power flow and .raw round-trip.
    """
    grid, b_from, b_to, upfc = _build_meshed_upfc_grid(vsh=1.03, pfset=0.0, qfset=0.0, rs=0.01, xs=0.05)
    upfc.control_mode = gce.UpfcControlMode.SeriesVoltage
    upfc.Vcr_mag = 0.08
    upfc.Vcr_angle = 45.0

    res = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, tolerance=1e-9, max_iter=30))
    assert res.converged
    bus_idx_from: int = grid.buses.index(b_from)
    bus_idx_to: int = grid.buses.index(b_to)
    upfc_br_idx: int = res.branch_names.tolist().index(upfc.name)
    assert np.isclose(np.abs(res.voltage[bus_idx_from]), 1.03, atol=1e-7)

    v_f: complex = res.voltage[bus_idx_from]
    v_t: complex = res.voltage[bus_idx_to]
    v_cr: complex = 0.08 * np.exp(1.0j * np.deg2rad(45.0))
    i_s: complex = (v_f + v_cr - v_t) / complex(0.01, 0.05)
    expected_st: complex = -v_t * np.conj(i_s) * grid.Sbase
    expected_pf: float = float(((v_f + v_cr) * np.conj(i_s)).real * grid.Sbase)
    assert np.isclose(res.St[upfc_br_idx], expected_st, atol=1e-6)
    assert np.isclose(res.Sf[upfc_br_idx].real, expected_pf, atol=1e-6)

    raw_path = tmp_path / "upfc_mode4.raw"
    gce.save_file(grid, str(raw_path))
    reloaded = gce.open_file(str(raw_path))
    u_reloaded = reloaded.upfc_devices[0]
    assert u_reloaded.control_mode == gce.UpfcControlMode.SeriesVoltage
    assert np.isclose(u_reloaded.Vcr_mag, 0.08, atol=1e-6)
    assert np.isclose(u_reloaded.Vcr_angle, 45.0, atol=1e-6)





