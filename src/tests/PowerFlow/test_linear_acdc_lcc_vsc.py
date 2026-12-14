"""Validate linear AC/DC power flow with LCC and VSC converters."""

from pathlib import Path
import numpy as np
import pytest

import VeraGridEngine.api as gce
import VeraGridEngine.Simulations as sim
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.enumerations import ConverterControlType, LccControlType, LccOperatingMode, SolverType


def run_linear_pf(grid: MultiCircuit, initialize_angles: bool = False) -> sim.PowerFlowResults:
    """Run linear AC/DC power flow with the VeraGrid engine.

    :param grid: MultiCircuit instance to solve.
    :param initialize_angles: Linear angle initialization flag.
    :return: PowerFlowResults instance.
    """
    options: sim.PowerFlowOptions = sim.PowerFlowOptions(
        solver_type=SolverType.Linear,
        initialize_angles=initialize_angles,
    )
    drv: sim.PowerFlowDriver = sim.PowerFlowDriver(grid=grid, options=options, engine=gce.EngineType.VeraGrid)
    drv.run()
    return drv.results


def build_two_terminal_lcc_grid(with_return: bool,
                                control: LccControlType,
                                setpoint: float,
                                bridges: int = 1) -> MultiCircuit:
    """Create a two-station LCC HVDC grid with AC slack grids on both sides.

    :param with_return: Include a grounded DC return bus when True.
    :param control: Rectifier LCC control mode.
    :param setpoint: Rectifier control setpoint.
    :param bridges: Number of series six-pulse bridges per station.
    :return: MultiCircuit instance.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    dc_base: float = 250.0 if bridges == 1 else 500.0
    sending_slack: Bus = grid.add_bus(Bus(name="Sending Slack", Vnom=200.0, is_slack=True))
    sending_ac: Bus = grid.add_bus(Bus(name="Sending AC", Vnom=200.0))
    sending_dc: Bus = grid.add_bus(Bus(name="Sending DC+", Vnom=dc_base, is_dc=True))
    receiving_dc: Bus = grid.add_bus(Bus(name="Receiving DC+", Vnom=dc_base, is_dc=True))
    receiving_ac: Bus = grid.add_bus(Bus(name="Receiving AC", Vnom=200.0))
    receiving_slack: Bus = grid.add_bus(Bus(name="Receiving Slack", Vnom=200.0, is_slack=True))
    if with_return:
        dc_return: Bus | None = grid.add_bus(Bus(name="DC return", Vnom=dc_base, is_dc=True, is_grounded=True))
    else:
        dc_return = None

    grid.add_generator(sending_slack, Generator(name="Sending Gen", P=50.0, vset=1.0))
    grid.add_generator(receiving_slack, Generator(name="Receiving Gen", P=0.0, vset=1.0))
    grid.add_load(receiving_ac, Load(name="Receiving Load", P=40.0, Q=0.0))
    grid.add_line(Line(name="Sending AC line", bus_from=sending_slack, bus_to=sending_ac,
                       r=0.005, x=0.05, b=0.01, rate=300.0))
    grid.add_line(Line(name="Receiving AC line", bus_from=receiving_ac, bus_to=receiving_slack,
                       r=0.005, x=0.05, b=0.01, rate=300.0))
    grid.add_dc_line(DcLine(name="DC cable", bus_from=sending_dc, bus_to=receiving_dc, r=0.016, rate=300.0))

    grid.add_lcc(LCC(name="Rectifier", bus_from=sending_dc, bus_to=sending_ac, bus_dc_n=dc_return,
                     bridges=bridges, commutation_reactance=8.0, lcc_control=control,
                     control_setpoint=setpoint, rate=300.0))
    grid.add_lcc(LCC(name="Inverter", bus_from=receiving_dc, bus_to=receiving_ac, bus_dc_n=dc_return,
                     bridges=bridges, commutation_reactance=8.0, operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=dc_base, rate=300.0))
    return grid


@pytest.mark.parametrize("filename,expected_vsc_pf,expected_sf", [
    ("01_6_pulse.veragrid", [-40.0, 40.0], [40.0, 0.0, 40.0]),
    ("02_12_pulse.veragrid", [-200.0, 200.0], [200.0, 0.0, 200.0]),
    ("03_hybrid_lcc_vsc.veragrid", [200.0, -200.0], [200.0, 0.0, 200.0]),
    ("04_6_pulse_no_neg_pole.veragrid", [-40.0, 40.0], [40.0, 0.0, 40.0]),
    ("05_12_pulse_no_neg_pole.veragrid", [-200.0, 200.0], [200.0, 0.0, 200.0]),
    ("06_hybrid_lcc_vsc_no_neg_pole.veragrid", [200.0, -200.0], [200.0, 0.0, 200.0]),
])
def test_linear_pf_on_lcc_examples(filename: str,
                                   expected_vsc_pf: list[float],
                                   expected_sf: list[float]) -> None:
    """Solve every LCC and hybrid example project with Linear PF and compare against NR.

    :param filename: Example file name inside Grids_and_profiles/grids/LCC examples.
    :param expected_vsc_pf: Expected converter DC-to-AC powers in MW.
    :param expected_sf: Expected branch active power flows in MW.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples" / filename
    grid: MultiCircuit = gce.open_file(str(path))
    lin_res: sim.PowerFlowResults = run_linear_pf(grid=grid, initialize_angles=True)
    assert lin_res.converged
    np.testing.assert_allclose(lin_res.Pfp_vsc, expected_vsc_pf, atol=1e-6)
    np.testing.assert_allclose(lin_res.Sf.real, expected_sf, atol=1e-6)

    nr_drv: sim.PowerFlowDriver = sim.PowerFlowDriver(
        grid=grid,
        options=sim.PowerFlowOptions(solver_type=SolverType.NR),
        engine=gce.EngineType.VeraGrid,
    )
    nr_drv.run()
    assert nr_drv.results.converged
    # Lossless linear PF matches NR within DC-cable resistive losses (~6.7 MW at 200 MW).
    np.testing.assert_allclose(lin_res.Pfp_vsc, nr_drv.results.Pfp_vsc, atol=10.0)


@pytest.mark.parametrize("with_return", [True, False])
def test_linear_pf_lcc_dc_current_control(with_return: bool) -> None:
    """Convert DcCurrent setpoints (kA * Vnom_dc kV) into scheduled linear power.

    :param with_return: Include a grounded DC return bus when True.
    :return: None.
    """
    # 0.16 kA * 250 kV = 40 MW
    grid: MultiCircuit = build_two_terminal_lcc_grid(
        with_return=with_return,
        control=LccControlType.DcCurrent,
        setpoint=0.16,
    )
    res: sim.PowerFlowResults = run_linear_pf(grid=grid)
    assert res.converged
    np.testing.assert_allclose(res.Pfp_vsc, [-40.0, 40.0], atol=1e-6)
    np.testing.assert_allclose(res.Sf.real, [40.0, 0.0, 40.0], atol=1e-6)


def test_linear_pf_lcc_firing_angle_control() -> None:
    """Treat FiringAngle LCCs as zero scheduled injection in the linear model.

    :return: None.
    """
    grid: MultiCircuit = build_two_terminal_lcc_grid(
        with_return=False,
        control=LccControlType.FiringAngle,
        setpoint=15.0,
    )
    res: sim.PowerFlowResults = run_linear_pf(grid=grid)
    assert res.converged
    np.testing.assert_allclose(res.Pfp_vsc, [0.0, 0.0], atol=1e-6)
    np.testing.assert_allclose(res.Sf.real, [0.0, -40.0, 0.0], atol=1e-6)


@pytest.mark.parametrize("droop_gain,vsc_rate,expected_droop_power", [
    (20.0, 100.0, 20.0),
    (5000.0, 50.0, 50.0),
])
def test_linear_pf_multiterminal_hybrid_lcc_vsc_with_droop_and_inactive(
    droop_gain: float,
    vsc_rate: float,
    expected_droop_power: float,
) -> None:
    """Solve a multi-terminal DC grid mixing LCCs, scheduled VSC, droop VSC, and inactive converters.

    :param droop_gain: Angle droop constant in MW/deg (tests both unsaturated and saturated cases).
    :param vsc_rate: Rating of the droop VSC in MVA.
    :param expected_droop_power: Expected droop VSC power when saturated.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    ac_slack: Bus = grid.add_bus(Bus(name="AC Slack", Vnom=200.0, is_slack=True))
    ac_rect: Bus = grid.add_bus(Bus(name="AC Rect", Vnom=200.0))
    ac_vsc_sched: Bus = grid.add_bus(Bus(name="AC VSC Sched", Vnom=200.0))
    ac_vsc_droop: Bus = grid.add_bus(Bus(name="AC VSC Droop", Vnom=200.0))
    ac_ctrl: Bus = grid.add_bus(Bus(name="AC Ctrl", Vnom=200.0))

    dc1: Bus = grid.add_bus(Bus(name="DC 1", Vnom=400.0, is_dc=True))
    dc2: Bus = grid.add_bus(Bus(name="DC 2", Vnom=400.0, is_dc=True))
    dc3: Bus = grid.add_bus(Bus(name="DC 3", Vnom=400.0, is_dc=True))
    dc4: Bus = grid.add_bus(Bus(name="DC 4", Vnom=400.0, is_dc=True))

    grid.add_generator(ac_slack, Generator(name="Main Gen", P=150.0, vset=1.0))
    grid.add_load(ac_ctrl, Load(name="Ctrl Load", P=80.0, Q=0.0))
    grid.add_line(Line(name="AC Line 1", bus_from=ac_slack, bus_to=ac_rect, r=0.005, x=0.05, rate=500.0))
    grid.add_line(Line(name="AC Line 2", bus_from=ac_slack, bus_to=ac_vsc_sched, r=0.005, x=0.05, rate=500.0))
    grid.add_line(Line(name="AC Line 3", bus_from=ac_slack, bus_to=ac_vsc_droop, r=0.005, x=0.05, rate=500.0))
    grid.add_line(Line(name="AC Line 4", bus_from=ac_slack, bus_to=ac_ctrl, r=0.005, x=0.05, rate=500.0))

    grid.add_dc_line(DcLine(name="DC 1-2", bus_from=dc1, bus_to=dc2, r=0.01, rate=500.0))
    grid.add_dc_line(DcLine(name="DC 2-3", bus_from=dc2, bus_to=dc3, r=0.01, rate=500.0))
    grid.add_dc_line(DcLine(name="DC 3-4", bus_from=dc3, bus_to=dc4, r=0.01, rate=500.0))

    # Scheduled VSC (Pdc = -60 MW -> 60 MW from AC to DC)
    grid.add_vsc(VSC(name="VSC Sched", bus_from=dc2, bus_to=ac_vsc_sched, rate=300.0,
                     control1=ConverterControlType.Pdc, control1_val=-60.0,
                     control2=ConverterControlType.Qac, control2_val=0.0))
    # Droop VSC
    grid.add_vsc(VSC(name="VSC Droop", bus_from=dc3, bus_to=ac_vsc_droop, rate=vsc_rate,
                     control1=ConverterControlType.Pdc_angle_droop, control1_dev=ac_ctrl,
                     control1_val=droop_gain,
                     control2=ConverterControlType.Pac, control2_val=-20.0))
    # Inactive VSC
    grid.add_vsc(VSC(name="VSC Inactive", bus_from=dc4, bus_to=ac_vsc_sched, rate=300.0,
                     active=False,
                     control1=ConverterControlType.Pdc, control1_val=999.0,
                     control2=ConverterControlType.Qac, control2_val=0.0))
    # Scheduled LCC rectifier (50 MW AC -> DC, no negative pole)
    grid.add_lcc(LCC(name="LCC Rect", bus_from=dc1, bus_to=ac_rect, bus_dc_n=None,
                     lcc_control=LccControlType.DcPower, control_setpoint=50.0, rate=300.0))
    # DC-voltage-controlling LCC inverter closing the multi-terminal DC balance
    grid.add_lcc(LCC(name="LCC Slack Inv", bus_from=dc4, bus_to=ac_slack, bus_dc_n=None,
                     operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=400.0, rate=500.0))
    # Inactive LCC
    grid.add_lcc(LCC(name="LCC Inactive", bus_from=dc1, bus_to=ac_rect, bus_dc_n=None,
                     active=False, lcc_control=LccControlType.DcPower, control_setpoint=999.0, rate=300.0))

    res: sim.PowerFlowResults = run_linear_pf(grid=grid)
    assert res.converged
    # Inactive converters stay at 0.0
    assert res.Pfp_vsc[2] == pytest.approx(0.0, abs=1e-9)
    assert res.Pfp_vsc[5] == pytest.approx(0.0, abs=1e-9)
    # Scheduled VSC and LCC hold their setpoints
    assert res.Pfp_vsc[0] == pytest.approx(-60.0, abs=1e-6)
    assert res.Pfp_vsc[3] == pytest.approx(-50.0, abs=1e-6)
    # Total DC subgrid power balance closes to zero
    assert np.sum(res.Pfp_vsc) == pytest.approx(0.0, abs=1e-6)
    # Saturated droop case pins at rate
    if droop_gain > 1000.0:
        assert abs(res.Pfp_vsc[1]) == pytest.approx(expected_droop_power, abs=1e-6)
    else:
        assert abs(res.Pfp_vsc[1]) <= vsc_rate + 1e-6


def test_linear_pf_two_independent_dc_subgrids_lcc_and_vsc() -> None:
    """Close each DC subgrid independently when one uses an LCC slack and the other a VSC slack.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    ac1: Bus = grid.add_bus(Bus(name="AC 1", Vnom=200.0, is_slack=True))
    ac2: Bus = grid.add_bus(Bus(name="AC 2", Vnom=200.0))

    # Subgrid A: LCC rectifier (30 MW) + LCC DcVoltage inverter
    dca1: Bus = grid.add_bus(Bus(name="DC A1", Vnom=250.0, is_dc=True))
    dca2: Bus = grid.add_bus(Bus(name="DC A2", Vnom=250.0, is_dc=True))
    # Subgrid B: VSC Pac (75 MW) + VSC Vm_dc inverter
    dcb1: Bus = grid.add_bus(Bus(name="DC B1", Vnom=320.0, is_dc=True))
    dcb2: Bus = grid.add_bus(Bus(name="DC B2", Vnom=320.0, is_dc=True))

    grid.add_generator(ac1, Generator(name="Gen 1", P=105.0, vset=1.0))
    grid.add_load(ac2, Load(name="Load 2", P=105.0, Q=0.0))
    grid.add_line(Line(name="AC Line", bus_from=ac1, bus_to=ac2, r=0.005, x=0.05, rate=500.0))
    grid.add_dc_line(DcLine(name="DC Line A", bus_from=dca1, bus_to=dca2, r=0.01, rate=300.0))
    grid.add_dc_line(DcLine(name="DC Line B", bus_from=dcb1, bus_to=dcb2, r=0.01, rate=300.0))

    grid.add_vsc(VSC(name="VSC B1", bus_from=dcb1, bus_to=ac1, rate=300.0,
                     control1=ConverterControlType.Pac, control1_val=75.0,
                     control2=ConverterControlType.Qac, control2_val=0.0))
    grid.add_vsc(VSC(name="VSC B2", bus_from=dcb2, bus_to=ac2, rate=300.0,
                     control1=ConverterControlType.Vm_dc, control1_dev=dcb2, control1_val=1.0,
                     control2=ConverterControlType.Qac, control2_val=0.0))
    grid.add_lcc(LCC(name="LCC A1", bus_from=dca1, bus_to=ac1, bus_dc_n=None,
                     lcc_control=LccControlType.DcPower, control_setpoint=30.0, rate=300.0))
    grid.add_lcc(LCC(name="LCC A2", bus_from=dca2, bus_to=ac2, bus_dc_n=None,
                     operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=250.0, rate=300.0))

    res: sim.PowerFlowResults = run_linear_pf(grid=grid)
    assert res.converged
    # VSC B1 = -75, VSC B2 = +75, LCC A1 = -30, LCC A2 = +30
    np.testing.assert_allclose(res.Pfp_vsc, [-75.0, 75.0, -30.0, 30.0], atol=1e-6)
    np.testing.assert_allclose(res.Sf.real, [0.0, 30.0, 75.0], atol=1e-6)


@pytest.mark.parametrize("droop_gain,lcc_rate,expect_saturated", [
    (20.0, 200.0, False),
    (5000.0, 30.0, True),
])
def test_linear_pf_lcc_angle_droop(droop_gain: float, lcc_rate: float, expect_saturated: bool) -> None:
    """Solve an LCC with DcPowerAngleDroop (P = P0 + k * (theta_ctrl - theta_ac)) in Linear PF.

    :param droop_gain: Angle droop constant in MW/deg.
    :param lcc_rate: LCC station rating in MVA.
    :param expect_saturated: Whether the droop LCC is expected to saturate at its rating.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    ac_slack: Bus = grid.add_bus(Bus(name="AC Slack", Vnom=200.0, is_slack=True))
    ac_rect: Bus = grid.add_bus(Bus(name="AC Rect", Vnom=200.0))
    ac_ctrl: Bus = grid.add_bus(Bus(name="AC Ctrl", Vnom=200.0))
    dc1: Bus = grid.add_bus(Bus(name="DC 1", Vnom=250.0, is_dc=True))
    dc2: Bus = grid.add_bus(Bus(name="DC 2", Vnom=250.0, is_dc=True))

    grid.add_generator(ac_slack, Generator(name="Gen", P=100.0, vset=1.0))
    grid.add_load(ac_ctrl, Load(name="Ctrl Load", P=80.0, Q=0.0))
    grid.add_line(Line(name="AC Line 1", bus_from=ac_slack, bus_to=ac_rect, r=0.005, x=0.05, rate=500.0))
    grid.add_line(Line(name="AC Line 2", bus_from=ac_slack, bus_to=ac_ctrl, r=0.005, x=0.05, rate=500.0))
    grid.add_dc_line(DcLine(name="DC Line", bus_from=dc1, bus_to=dc2, r=0.016, rate=500.0))

    grid.add_lcc(LCC(name="LCC Droop", bus_from=dc1, bus_to=ac_rect, bus_dc_n=None,
                     lcc_control=LccControlType.DcPowerAngleDroop, control_setpoint=20.0,
                     angle_droop=droop_gain, angle_droop_bus=ac_ctrl, rate=lcc_rate))
    grid.add_lcc(LCC(name="LCC Inv", bus_from=dc2, bus_to=ac_slack, bus_dc_n=None,
                     operating_mode=LccOperatingMode.Inverter,
                     lcc_control=LccControlType.DcVoltage, control_setpoint=250.0, rate=500.0))

    res: sim.PowerFlowResults = run_linear_pf(grid=grid)
    assert res.converged
    assert np.sum(res.Pfp_vsc) == pytest.approx(0.0, abs=1e-6)
    if expect_saturated:
        assert abs(res.Pfp_vsc[0]) == pytest.approx(lcc_rate, abs=1e-6)
    else:
        assert abs(res.Pfp_vsc[0]) <= lcc_rate + 1e-6
        assert abs(res.Pfp_vsc[0]) > 20.0
