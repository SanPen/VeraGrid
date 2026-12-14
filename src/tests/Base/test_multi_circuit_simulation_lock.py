# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import pytest
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Aggregation.investment import Investment
from VeraGridEngine.Devices.Aggregation.investments_group import InvestmentsGroup
from VeraGridEngine.Simulations.driver_template import DriverTemplate, SimulationDriverTemplate
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.CatalogueOptimization.catalogue_optimization_driver import (
    CatalogueOptimizationDriver,
    CatalogueOptimizationOptions,
)
from VeraGridEngine.Simulations.CatalogueOptimization.Problems.catalogue_problem import (
    CatalogueOptimizationProblem,
)
from VeraGridEngine.Simulations.InvestmentsEvaluation.Problems.power_flow_problem import PowerFlowInvestmentProblem
from VeraGridEngine.Simulations.InvestmentsEvaluation.investments_evaluation_driver import InvestmentsEvaluationDriver
from VeraGridEngine.Simulations.InvestmentsEvaluation.investments_evaluation_options import InvestmentsEvaluationOptions
from VeraGridEngine.enumerations import EngineType, InvestmentEvaluationMethod, InvestmentsEvaluationObjectives
from VeraGrid.Session.session import GcThread


class _DummyDriver(SimulationDriverTemplate):
    """Minimal driver used to verify lock lifecycle."""

    __slots__ = ("should_fail",)

    def __init__(self, grid: MultiCircuit, should_fail: bool = False) -> None:
        """Initialize dummy driver.

        :param grid: MultiCircuit instance to lock during execution.
        :param should_fail: Whether run() should raise an exception before toc().
        :return: None.
        """
        SimulationDriverTemplate.__init__(self, grid=grid)
        self.should_fail: bool = should_fail

    def run(self) -> None:
        """Execute dummy simulation without calling tic()/toc() to verify run() auto-locking.

        :return: None.
        """
        assert self.grid.is_simulation_locked()
        with pytest.raises(RuntimeError):
            self.grid.name = "mutated_during_sim"
        with pytest.raises(RuntimeError):
            self.grid.buses[0].Vnom = 999.0
        if self.should_fail:
            raise ValueError("Simulated driver failure")
        else:
            pass


class _NonSimulationDriver(DriverTemplate):
    """Plain DriverTemplate subclass (like an IO driver) that must NOT lock MultiCircuit."""

    __slots__ = ()

    def __init__(self, grid: MultiCircuit) -> None:
        """Initialize non-simulation driver.

        :param grid: MultiCircuit instance.
        :return: None.
        """
        DriverTemplate.__init__(self, grid=grid)

    def run(self) -> None:
        """Verify grid remains unlocked and mutable.

        :return: None.
        """
        assert not self.grid.is_simulation_locked()
        self.grid.name = "UpdatedByNonSimulationDriver"


def _build_small_grid() -> MultiCircuit:
    """Create a minimal MultiCircuit with buses and a line.

    :return: Populated MultiCircuit instance.
    """
    grid: MultiCircuit = MultiCircuit(name="TestGrid")
    b1: Bus = Bus(name="B1", Vnom=10.0)
    b2: Bus = Bus(name="B2", Vnom=10.0)
    line: Line = Line(bus_from=b1, bus_to=b2, name="L1")
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_line(line)
    return grid


def test_read_only_scope_and_reentrancy() -> None:
    """Verify nested locking keeps MultiCircuit and devices locked until all scopes exit."""
    grid: MultiCircuit = _build_small_grid()

    with grid.read_only_scope():
        assert grid.is_simulation_locked()
        with pytest.raises(RuntimeError):
            grid.name = "blocked"
        with pytest.raises(RuntimeError):
            grid.buses[0].Vnom = 20.0
        with pytest.raises(RuntimeError):
            grid.lines[0].rate = 50.0

        with grid.read_only_scope():
            assert grid.is_simulation_locked()
            with pytest.raises(RuntimeError):
                grid.buses[1].Vnom = 30.0

        # Still locked after inner scope exits.
        assert grid.is_simulation_locked()
        with pytest.raises(RuntimeError):
            grid.buses[1].Vnom = 30.0

    # Unlocked after all scopes exit.
    assert not grid.is_simulation_locked()
    grid.name = "TestGridUpdated"
    grid.buses[0].Vnom = 20.0
    grid.lines[0].rate = 50.0


def test_force_unlock_recovers_dangling_locks() -> None:
    """Verify force_unlock resets arbitrary lock depth and restores mutability."""
    grid: MultiCircuit = _build_small_grid()
    grid.lock_for_simulation()
    grid.lock_for_simulation()
    assert grid.is_simulation_locked()

    grid.force_unlock()
    assert not grid.is_simulation_locked()
    grid.name = "Recovered"
    grid.buses[0].Vnom = 15.0


def test_driver_and_gcthread_release_lock_on_success_and_failure() -> None:
    """Verify DriverTemplate and GcThread release the grid lock normally and on exception."""
    grid: MultiCircuit = _build_small_grid()

    ok_driver: _DummyDriver = _DummyDriver(grid=grid, should_fail=False)
    ok_driver.run()
    assert not grid.is_simulation_locked()

    failing_driver: _DummyDriver = _DummyDriver(grid=grid, should_fail=True)
    thread: GcThread = GcThread(driver=failing_driver)
    thread.run()
    assert thread.has_failed()
    assert not grid.is_simulation_locked()
    grid.buses[0].Vnom = 25.0


def test_investments_evaluation_keeps_grid_immutable() -> None:
    """Verify InvestmentsEvaluationDriver runs with locked MultiCircuit via InvestmentsModifiers."""
    grid: MultiCircuit = MultiCircuit(name="InvGrid")
    b1: Bus = Bus(name="B1", Vnom=10.0, is_slack=True)
    b2: Bus = Bus(name="B2", Vnom=10.0)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_generator(b1, Generator(name="G1", P=10.0))
    grid.add_load(b2, Load(name="L1", P=10.0, Q=2.0))

    line1: Line = Line(bus_from=b1, bus_to=b2, name="Line1", r=0.05, x=0.1, active=True)
    line2: Line = Line(bus_from=b1, bus_to=b2, name="Line2", r=0.05, x=0.1, active=False)
    grid.add_line(line1)
    grid.add_line(line2)

    group1: InvestmentsGroup = InvestmentsGroup(name="InvGroup1")
    group2: InvestmentsGroup = InvestmentsGroup(name="InvGroup2")
    grid.add_investments_group(group1)
    grid.add_investments_group(group2)
    inv1: Investment = Investment(name="AddLine2", device=line2, group=group1, CAPEX=100.0, status=True)
    inv2: Investment = Investment(name="AddLine1", device=line1, group=group2, CAPEX=50.0, status=True)
    grid.add_investment(inv1)
    grid.add_investment(inv2)

    problem: PowerFlowInvestmentProblem = PowerFlowInvestmentProblem(
        grid=grid,
        pf_options=PowerFlowOptions(),
        scn_idx=0,
    )
    with grid.read_only_scope():
        f_off = problem.objective_function(x=[0, 1])
        f_on = problem.objective_function(x=[1, 1])

    assert not line2.active
    assert f_off[0] > f_on[0]
    assert f_on[4] == pytest.approx(150.0)

    driver: InvestmentsEvaluationDriver = InvestmentsEvaluationDriver(
        grid=grid,
        options=InvestmentsEvaluationOptions(
            solver=InvestmentEvaluationMethod.Random,
            max_eval=1,
            obj_tpe=InvestmentsEvaluationObjectives.PowerFlow,
            pf_options=PowerFlowOptions(),
        ),
        problem=problem,
        engine=EngineType.VeraGrid,
        scn_idx=0,
    )
    driver.run()
    assert not grid.is_simulation_locked()
    assert not line2.active


def test_plain_driver_template_does_not_lock_grid() -> None:
    """Verify DriverTemplate subclasses (e.g. IO importers) do not lock MultiCircuit."""
    grid: MultiCircuit = _build_small_grid()
    driver: _NonSimulationDriver = _NonSimulationDriver(grid=grid)
    driver.run()
    assert not grid.is_simulation_locked()
    assert grid.name == "UpdatedByNonSimulationDriver"


def test_catalogue_optimization_keeps_grid_immutable_until_accepted() -> None:
    """Verify CatalogueOptimizationDriver evaluates on a copy and applies to grid only when accepted."""
    grid: MultiCircuit = MultiCircuit(name="CatGrid")
    b1: Bus = Bus(name="B1", Vnom=10.0, is_slack=True)
    b2: Bus = Bus(name="B2", Vnom=10.0)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_generator(b1, Generator(name="G1", P=10.0))
    grid.add_load(b2, Load(name="L1", P=10.0, Q=2.0))

    t1: SequenceLineType = SequenceLineType(name="T1", R=0.1, X=0.2, B=0.0, Imax=1.0, Vnom=10.0)
    t2: SequenceLineType = SequenceLineType(name="T2", R=0.02, X=0.1, B=0.0, Imax=2.0, Vnom=10.0)
    grid.add_sequence_line(t1)
    grid.add_sequence_line(t2)

    line: Line = Line(bus_from=b1, bus_to=b2, name="L1", length=1.0)
    line.apply_template(obj=t1, Sbase=grid.Sbase, freq=grid.fBase)
    grid.add_line(line)
    baseline_r: float = float(line.R)

    problem: CatalogueOptimizationProblem = CatalogueOptimizationProblem(
        grid=grid,
        pf_options=PowerFlowOptions(),
        selected_branches=[line],
        scn_idx=0,
    )
    driver: CatalogueOptimizationDriver = CatalogueOptimizationDriver(
        grid=grid,
        options=CatalogueOptimizationOptions(max_eval=2),
        problem=problem,
    )
    driver.run()
    assert not grid.is_simulation_locked()
    assert line.R == pytest.approx(baseline_r)
    assert line.template is t1

    # Accepting a combination after completion updates the original grid.
    driver.problem.restore_baseline()
    driver.problem.apply_combination(x=[1])
    assert line.template is t2
    assert line.R != pytest.approx(baseline_r)


