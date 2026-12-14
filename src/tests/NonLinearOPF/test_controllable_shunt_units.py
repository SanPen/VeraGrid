"""Continuous shunts provide physical capacitive and inductive OPF support."""

import numpy as np
import pytest

import VeraGridEngine.api as vg


def build_shunt_support_grid(load_q: float, active: bool = True) -> vg.MultiCircuit:
    """Require compensation because the generator cannot supply all load Q.

    :param load_q: Reactive demand in MVAr, positive for an inductive load.
    :param active: Whether the compensating shunt is available.
    :return: Two-bus circuit requiring at least 5 MVAr of shunt support.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    source: vg.Bus = vg.Bus(name="Supply", Vnom=110.0, is_slack=True, vmin=0.98, vmax=1.02)
    demand: vg.Bus = vg.Bus(name="Demand", Vnom=110.0, vmin=0.98, vmax=1.02)
    grid.add_bus(source)
    grid.add_bus(demand)
    grid.add_line(vg.Line(bus_from=source, bus_to=demand, r=0.01, x=0.05, rate=100.0))
    grid.add_generator(source, vg.Generator(P=20.0, Pmin=0.0, Pmax=100.0,
                                          Qmin=-5.0, Qmax=5.0, Cost=1.0))
    grid.add_load(demand, vg.Load(P=20.0, Q=load_q))
    grid.add_controllable_shunt(demand, vg.ControllableShunt(
        name="Support", Bmin=0.0 if load_q > 0.0 else -20.0,
        Bmax=20.0 if load_q > 0.0 else 0.0, G=0.4, active=active))
    return grid


def check_shunt_support_balance(result: vg.OptimalPowerFlowResults, load_q: float) -> None:
    """Check actual shunt use, generator bounds and independent AC power balance.

    :param result: Converged OPF solution using positive generator/shunt injections.
    :param load_q: Reactive demand in MVAr.
    :return: None.
    """
    assert result.converged
    generator_q: float = float(result.generator_reactive_power[0])
    shunt_q: float = float(result.shunt_like_reactive_power[0])
    assert abs(generator_q) <= 5.0 + 1e-5
    assert 4.0 < abs(shunt_q) <= 20.0 + 1e-5
    assert shunt_q * load_q > 0.0
    # This series-only line has Qloss = X |I|^2 Sbase. Derive I from
    # terminal voltages rather than trusting solver loss/result fields.
    current: complex = (result.voltage[0] - result.voltage[1]) / complex(0.01, 0.05)
    reactive_loss: float = 0.05 * abs(current) ** 2 * 100.0
    np.testing.assert_allclose(generator_q + shunt_q, load_q + reactive_loss, atol=1e-4)
    # Regulating B must preserve the device's fixed active conductance load.
    active_loss: float = 0.01 * abs(current) ** 2 * 100.0
    conductance_load: float = 0.4 * abs(result.voltage[1]) ** 2
    np.testing.assert_allclose(result.generator_power[0], 20.0 + active_loss + conductance_load, atol=1e-4)


@pytest.mark.parametrize("load_q", (-10.0, 10.0))
@pytest.mark.parametrize("active", (False, True))
def test_continuous_shunt_nonlinear_opf_support(load_q: float, active: bool) -> None:
    """Use the declared physical sign and never dispatch an inactive bank.

    :param load_q: Reactive demand in MVAr.
    :param active: Availability of the shunt.
    :return: None.
    """
    grid: vg.MultiCircuit = build_shunt_support_grid(load_q, active)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-8, ips_iterations=200)
    driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options)
    driver.run()
    if active:
        check_shunt_support_balance(driver.results, load_q)
    else:
        assert not driver.results.converged
