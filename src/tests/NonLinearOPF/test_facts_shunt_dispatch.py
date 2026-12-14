"""FACTS shunts support OPF in controlled and fixed modes without ghost dispatch."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.enumerations import DeviceType
from tests.NonLinearOPF.test_controllable_shunt_units import build_shunt_support_grid


def build_facts_support_grid(kind: DeviceType, load_q: float, controlled: bool,
                             active: bool) -> vg.MultiCircuit:
    """Require compensation from one independently bounded FACTS device.

    :param kind: STATCOM, SVC or synchronous compensator.
    :param load_q: Reactive demand in MVAr.
    :param controlled: Optimize output when true, otherwise use the fixed order.
    :param active: Availability of the compensator.
    :return: Two-bus circuit with no ordinary controllable shunt.
    """
    grid: vg.MultiCircuit = build_shunt_support_grid(load_q)
    grid.delete_controllable_shunt(grid.controllable_shunts[0])
    lower: float = 0.0 if load_q > 0.0 else -20.0
    upper: float = 20.0 if load_q > 0.0 else 0.0
    if kind == DeviceType.StatcomDevice:
        grid.add_statcom(grid.buses[1], vg.STATCOM(Qmin=lower, Qmax=upper, Qset=load_q,
                                                  is_controlled=controlled, active=active))
    elif kind == DeviceType.SvcDevice:
        grid.add_svc(grid.buses[1], vg.SVC(Bmin=lower, Bmax=upper, Bset=load_q,
                                         is_controlled=controlled, active=active))
    elif kind == DeviceType.SynchronousCompensatorDevice:
        grid.add_synchronous_compensator(grid.buses[1], vg.SynchronousCompensator(
            Qmin=lower, Qmax=upper, Qset=load_q, is_controlled=controlled, active=active))
    else:
        raise ValueError("This fixture requires a FACTS shunt device")
    return grid


def check_facts_support_balance(result: vg.OptimalPowerFlowResults, load_q: float,
                                controlled: bool) -> None:
    """Check actual compensation and terminal power balance from voltages.

    :param result: Public nonlinear OPF results.
    :param load_q: Reactive demand in MVAr.
    :param controlled: Whether output is optimized or fixed.
    :return: None.
    """
    assert result.converged
    assert result.shunt_like_reactive_power.shape == (1,)
    generator_q: float = float(result.generator_reactive_power[0])
    shunt_q: float = float(result.shunt_like_reactive_power[0])
    assert abs(generator_q) <= 5.0 + 1e-5
    assert 4.0 < abs(shunt_q) <= 20.0 + 1e-5
    assert shunt_q * load_q > 0.0
    current: complex = (result.voltage[0] - result.voltage[1]) / complex(0.01, 0.05)
    np.testing.assert_allclose(generator_q + shunt_q, load_q + 0.05 * abs(current) ** 2 * 100.0, atol=1e-4)
    np.testing.assert_allclose(result.generator_power[0], 20.0 + 0.01 * abs(current) ** 2 * 100.0, atol=1e-4)
    if controlled:
        pass
    else:
        np.testing.assert_allclose(shunt_q, load_q, atol=1e-8)


@pytest.mark.parametrize("kind", (DeviceType.StatcomDevice, DeviceType.SvcDevice,
                                 DeviceType.SynchronousCompensatorDevice))
@pytest.mark.parametrize("load_q", (-10.0, 10.0))
@pytest.mark.parametrize("controlled", (False, True))
@pytest.mark.parametrize("active", (False, True))
def test_facts_shunt_nonlinear_opf_dispatch(kind: DeviceType, load_q: float,
                                          controlled: bool, active: bool) -> None:
    """Honor each device's limits, fixed order, availability and public output.

    :param kind: FACTS device type.
    :param load_q: Reactive demand in MVAr.
    :param controlled: Optimize the reactive output when true.
    :param active: Device availability.
    :return: None.
    """
    grid: vg.MultiCircuit = build_facts_support_grid(kind, load_q, controlled, active)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-8, ips_iterations=200)
    driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options)
    driver.run()
    if active:
        check_facts_support_balance(driver.results, load_q, controlled)
    else:
        assert not driver.results.converged
