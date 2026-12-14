"""Check per-instance remote measurements in complete vectorized RMS models."""

from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import prepare_dgs_circuit_for_rms


import numpy as np
import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import VarPowerFlowReferenceType

from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized import RmsProblemDaeFullVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized_numba_comp import RmsProblemDaeFullVec as CompiledFullVec
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


@pytest.mark.parametrize('problem_class', (RmsProblemDaeFullVec, CompiledFullVec))
@pytest.mark.parametrize('use_state', (False, True))
def test_vectorized_remote_bus_inputs_remain_instance_specific(problem_class: type[RmsProblemDaeFullVec] | type[CompiledFullVec], use_state: bool) -> None:
    """Read another bus without allocating an extra physical coordinate.

    :param problem_class: Full-vectorized implementation under test.
    :param use_state: Read a shared foreign state instead of different bus voltages.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    reference: Bus = Bus(name='Reference', Vnom=110.0, is_slack=True)
    first_bus: Bus = Bus(name='First', Vnom=110.0)
    second_bus: Bus = Bus(name='Second', Vnom=110.0)
    bus: Bus
    for bus in (reference, first_bus, second_bus):
        grid.add_bus(bus)
    source: Generator = grid.add_generator(reference, Generator(vset=1.0))
    grid.add_line(Line(bus_from=reference, bus_to=first_bus, r=0.01, x=0.1))
    grid.add_line(Line(bus_from=first_bus, bus_to=second_bus, r=0.02, x=0.15))
    first_load: Load = grid.add_load(first_bus, Load(P=20.0, Q=5.0))
    second_load: Load = grid.add_load(second_bus, Load(P=10.0, Q=2.0))
    power_flow: PowerFlowDriver = PowerFlowDriver(grid, PowerFlowOptions(tolerance=1e-9))
    power_flow.run()
    assert power_flow.results.converged
    prepare_dgs_circuit_for_rms(
        circuit=grid, external_grid_source_ids=set((source.idtag,)), logger=Logger())
    reference_state: Var | None = None
    if use_state:
        reference_state = grid.var_factory.add_var('Common reference')
        source.rms_model.add(Block(state_vars=list((reference_state,)),
                                   state_eqs=list((-reference_state,)),
                                   init_eqs=dict(((reference_state, Const(0.0)),))))
    else:
        pass
    monitors: list[Var] = list()
    remote_voltages: list[Var] = list()
    constraints: list[Expr] = list()
    load: Load
    remote_bus: Bus
    for load, remote_bus in ((first_load, second_bus), (second_load, first_bus)):
        voltage: Var
        if reference_state is not None:
            voltage = reference_state
        else:
            remote_voltage: Var | None = remote_bus.rms_model.E(VarPowerFlowReferenceType.Vm)
            assert isinstance(remote_voltage, Var)
            voltage = remote_voltage
        monitor: Var = grid.var_factory.add_var('Remote monitor')
        equation: Expr = monitor - voltage
        load.rms_model.add(Block(algebraic_vars=list((monitor,)), algebraic_eqs=list((equation,)),
                                 init_eqs=dict(((monitor, voltage),))))
        monitors.append(monitor)
        remote_voltages.append(voltage)
        constraints.append(equation)
    problem: RmsProblemDaeFullVec | CompiledFullVec = problem_class(grid=grid, options=RmsOptions(), pf_results=power_flow.results)
    problem.set_events_group(RmsEventsGroup())
    values: np.ndarray = problem.get_x0()
    derivatives: np.ndarray = problem.get_dx0()
    residual: np.ndarray = problem.rhs_algebraic(values, derivatives).copy()
    assert np.max(abs(residual)) < 1e-6
    rows: np.ndarray = np.full(2, -1, dtype=int)
    row: int
    equation: Expr
    for row, equation in enumerate(problem.algebraic_eqs):
        index: int
        for index in range(2):
            if equation is constraints[index]:
                rows[index] = row
            else:
                pass
    assert np.all(rows >= 0)
    # Perturb only one physical bus: only its remote observer must respond.
    changed: np.ndarray = values.copy()
    changed[problem.get_var_idx(remote_voltages[0])] += 0.01
    measured: np.ndarray = problem.rhs_algebraic(changed, derivatives).copy()
    expected: np.ndarray = np.array((-0.01, -0.01 if use_state else 0.0))
    np.testing.assert_allclose(measured[rows] - residual[rows], expected, atol=1e-10)
    if reference_state is not None:
        # The residual and its state coupling must agree even though the
        # observing load category contains no differential equations of its own.
        jacobian = problem.get_j21_vec(values, derivatives, 0.01)
        np.testing.assert_allclose(jacobian[rows, problem.get_var_idx(reference_state)].toarray(),
                                   np.full((2, 1), -1.0), atol=1e-10)
    else:
        pass
