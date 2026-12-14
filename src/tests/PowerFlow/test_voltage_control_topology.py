"""Preserve voltage-controller equations through node merging and island slicing."""
from enum import Enum

import pytest

from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Injections.battery import Battery
from VeraGridEngine.Devices.Injections.controllable_shunt import ControllableShunt
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.enumerations import BusMode, GeneratorControlMode, ShuntControlMode


class ControllerKind(Enum):
    """Equipment that supplies adjustable reactive power."""

    Generator = 0
    Battery = 1
    Shunt = 2


class ControlLayout(Enum):
    """Electrical relationship between source and controlled voltage node."""

    Local = 0
    Remote = 1
    CollapsedRemote = 2


def build_controlled_grid(kind: ControllerKind, layout: ControlLayout,
                          target_voltage: float = 1.02) -> MultiCircuit:
    """Create an AC workflow with an optional shorted remote-control corridor.

    :param kind: Reactive controller to attach at the source bus.
    :param layout: Local regulation, remote regulation, or merged source/target.
    :param target_voltage: Controlled voltage magnitude in per unit.
    :return: Independently solvable circuit with two load locations.
    """
    grid: MultiCircuit = MultiCircuit()
    reference: Bus = grid.add_bus(Bus(name='Reference', Vnom=110.0, is_slack=True))
    source: Bus = grid.add_bus(Bus(name='Controller connection', Vnom=110.0))
    target: Bus = grid.add_bus(Bus(name='Remote load', Vnom=110.0))
    grid.add_generator(reference, Generator(name='Reference generator', vset=1.0))
    grid.add_line(Line(bus_from=reference, bus_to=source, r=0.01, x=0.1))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.005, x=0.05))
    grid.add_load(source, Load(P=20.0, Q=10.0))
    grid.add_load(target, Load(P=10.0, Q=5.0))
    controller: Generator | Battery | ControllableShunt
    if kind == ControllerKind.Generator:
        controller = Generator(name='Controller', P=10.0, vset=target_voltage)
        grid.add_generator(source, controller)
    elif kind == ControllerKind.Battery:
        controller = Battery(name='Controller', P=10.0, vset=target_voltage)
        grid.add_battery(source, controller)
    else:
        controller = ControllableShunt(name='Controller', vset=target_voltage,
                                       control_mode=ShuntControlMode.Continuous)
        grid.add_controllable_shunt(source, controller)
    if layout != ControlLayout.Local:
        controller.control_bus = target
    else:
        pass
    if layout == ControlLayout.CollapsedRemote:
        grid.add_switch(Switch(bus_from=source, bus_to=target, active=True))
    else:
        # Exercise topology correction even when the source and target remain
        # separate, using an unrelated terminal on the angular reference.
        terminal: Bus = grid.add_bus(Bus(name='Reference terminal', Vnom=110.0))
        grid.add_switch(Switch(bus_from=reference, bus_to=terminal, active=True))
    return grid


@pytest.mark.parametrize('kind', tuple(ControllerKind))
@pytest.mark.parametrize('layout', tuple(ControlLayout))
def test_voltage_control_roles_survive_topology(kind: ControllerKind, layout: ControlLayout) -> None:
    """Check modes, equation flags, setpoints and physical reactive balance.

    :param kind: Equipment used to exercise generator, battery or shunt data.
    :param layout: Topology relationship of the controller and its target.
    :return: None.
    """
    grid: MultiCircuit = build_controlled_grid(kind, layout)
    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    island: NumericalCircuit = nc.split_into_islands()[0]
    source: int = 1
    if layout == ControlLayout.Remote:
        assert island.bus_data.bus_types[source] == BusMode.P_tpe.value
        assert not island.bus_data.is_q_controlled[source]
        assert not island.bus_data.is_vm_controlled[source]
        assert island.bus_data.bus_types[2] == BusMode.PQV_tpe.value
        assert island.bus_data.is_q_controlled[2]
        assert island.bus_data.is_vm_controlled[2]
    else:
        assert island.bus_data.bus_types[source] == BusMode.PV_tpe.value
        assert not island.bus_data.is_q_controlled[source]
        assert island.bus_data.is_vm_controlled[source]
    assert island.bus_data.bus_types[0] == BusMode.Slack_tpe.value
    assert island.bus_data.is_va_controlled[0]
    driver: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(
        tolerance=1e-9, max_iter=100, retry_with_other_methods=False))
    driver.run()
    assert driver.results.converged
    controlled: int = 2 if layout == ControlLayout.Remote else source
    assert abs(driver.results.voltage[controlled]) == pytest.approx(1.02, abs=1e-7)
    supplied_q: float
    if kind == ControllerKind.Generator:
        supplied_q = float(driver.results.gen_q[1])
    elif kind == ControllerKind.Battery:
        supplied_q = float(driver.results.battery_q[0])
    else:
        # Continuous shunts are solved through a nodal Q unknown. Validate
        # that solved quantity here; device-Q reporting is a separate path.
        load_q: float = 15.0 if layout == ControlLayout.CollapsedRemote else 10.0
        supplied_q = float(driver.results.Sbus[source].imag) + load_q
    terminal_q: float
    if layout == ControlLayout.CollapsedRemote:
        terminal_q = float(driver.results.St[0].imag) + 15.0
    else:
        terminal_q = float(driver.results.St[0].imag + driver.results.Sf[1].imag) + 10.0
    assert supplied_q == pytest.approx(terminal_q, abs=1e-6)


@pytest.mark.parametrize('voltage,expected_q', ((1.1, 20.0), (0.9, -10.0)))
def test_collapsed_remote_control_can_reach_q_limits(voltage: float, expected_q: float) -> None:
    """Release local voltage after a merged P/PQV pair reaches its Q limit.

    :param voltage: Unattainable voltage request that exercises either limit.
    :param expected_q: Saturated generator output in MVAr.
    :return: None.
    """
    grid: MultiCircuit = build_controlled_grid(ControllerKind.Generator, ControlLayout.CollapsedRemote, voltage)
    grid.generators[1].Qmin = -10.0
    grid.generators[1].Qmax = 20.0
    driver: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(
        control_q=True, tolerance=1e-9, max_iter=100, retry_with_other_methods=False))
    driver.run()
    assert driver.results.converged
    assert driver.results.gen_q[1] == pytest.approx(expected_q, abs=1e-6)
    assert float(driver.results.St[0].imag) + 15.0 == pytest.approx(expected_q, abs=1e-6)


@pytest.mark.parametrize('active,mode', ((False, GeneratorControlMode.V), (True, GeneratorControlMode.Q)))
def test_non_voltage_controller_does_not_promote_bus(active: bool, mode: GeneratorControlMode) -> None:
    """Keep ordinary PQ buses unchanged for offline or fixed-Q devices.

    :param active: Device availability.
    :param mode: Voltage or fixed-reactive-power equipment mode.
    :return: None.
    """
    grid: MultiCircuit = build_controlled_grid(ControllerKind.Generator, ControlLayout.Remote)
    grid.generators[1].active = active
    grid.generators[1].control_mode = mode
    grid.generators[1].Q = 2.0
    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    island: NumericalCircuit = nc.split_into_islands()[0]
    assert island.bus_data.bus_types[1] == BusMode.PQ_tpe.value
    assert island.bus_data.bus_types[2] == BusMode.PQ_tpe.value
    assert not island.bus_data.is_vm_controlled[1]
    assert not island.bus_data.is_vm_controlled[2]
    driver: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(tolerance=1e-9))
    driver.run()
    assert driver.results.converged
