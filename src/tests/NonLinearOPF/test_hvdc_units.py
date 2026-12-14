"""Controllable HVDC powers retain MW units at the nonlinear OPF boundary."""

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Simulations.OPF.Formulations.NonLinear.ac_opf_problem import NonLinearOptimalPfProblem
from VeraGridEngine.basic_structures import Logger


def build_hvdc_dispatch_grid(dispatchable: bool = True) -> vg.MultiCircuit:
    """Build two AC supplies linked by a 40 MW controllable HVDC transfer.

    :param dispatchable: Whether OPF can change the 20 MW link order.
    :return: Model with a unique active dispatch determined by the transfer.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    cheap: vg.Bus = vg.Bus(name="Cheap", Vnom=110.0, is_slack=True)
    expensive: vg.Bus = vg.Bus(name="Expensive", Vnom=110.0, is_slack=True)
    grid.add_bus(cheap)
    grid.add_bus(expensive)
    grid.add_generator(cheap, vg.Generator(P=30.0, Pmin=0.0, Pmax=200.0, Cost=1.0))
    grid.add_generator(expensive, vg.Generator(P=70.0, Pmin=0.0, Pmax=200.0, Cost=10.0))
    grid.add_load(expensive, vg.Load(P=100.0))
    grid.add_hvdc(vg.HvdcLine(bus_from=cheap, bus_to=expensive, Pset=20.0,
                             rate=40.0, dispatchable=dispatchable, r=0.0,
                             control_mode=vg.HvdcControlType.type_1_Pset))
    return grid


def test_controllable_hvdc_initial_power_uses_per_unit() -> None:
    """Convert the MW order once before constructing nonlinear variables.

    :return: None.
    """
    grid: vg.MultiCircuit = build_hvdc_dispatch_grid()
    circuit: NumericalCircuit = compile_numerical_circuit_at(grid, t_idx=None, scn_idx=0)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(solver=vg.SolverType.NONLINEAR_OPF)
    problem: NonLinearOptimalPfProblem = NonLinearOptimalPfProblem(circuit, options, Logger(), pf_init=True,
                                        Sbus_pf=circuit.get_power_injections_pu(),
                                        voltage_pf=circuit.bus_data.Vbus)
    np.testing.assert_allclose(problem.Pfdc, [0.2], atol=1e-12)


@pytest.mark.parametrize("dispatchable", (False, True))
def test_controllable_hvdc_nonlinear_opf_exports_mw(dispatchable: bool) -> None:
    """Report controlled and fixed transfers in the same public MW convention.

    :param dispatchable: Whether the transfer is optimized or fixed.
    :return: None.
    """
    grid: vg.MultiCircuit = build_hvdc_dispatch_grid(dispatchable)
    options: vg.OptimalPowerFlowOptions = vg.OptimalPowerFlowOptions(
        solver=vg.SolverType.NONLINEAR_OPF, ips_init_with_pf=False,
        ips_tolerance=1e-12, ips_iterations=200)
    driver: vg.OptimalPowerFlowDriver = vg.OptimalPowerFlowDriver(grid, options)
    driver.run()
    assert driver.results.converged
    transfer: float = 40.0 if dispatchable else 20.0
    np.testing.assert_allclose(driver.results.generator_power, [transfer, 100.0 - transfer], atol=1e-4)
    np.testing.assert_allclose(driver.results.hvdc_Pf, [transfer], atol=1e-4)
    np.testing.assert_allclose(driver.results.hvdc_loading, [transfer / 40.0], atol=1e-6)
