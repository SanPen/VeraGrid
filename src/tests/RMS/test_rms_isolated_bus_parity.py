# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""An active bus left without connected power is handled alike by the scalar and full vectorized problems."""
from __future__ import annotations

from typing import Dict, List, Set, Tuple

import numpy as np
import pytest

from VeraGridEngine.api import power_flow
from VeraGridEngine.basic_structures import Logger, LogSeverity
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import build_isolated_bus_voltage_boundaries, initialize_bus_rms
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms,
)
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case

PROBLEM_TYPES: Tuple[RmsProblemTypes, ...] = (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceFullVectorized)


def _build(problem_type: RmsProblemTypes) -> Tuple[RmsProblemTemplate, Logger, Bus]:
    """Two-bus AC case plus one in-service bus with nothing connected, as a de-energized PF island.

    :param problem_type: RMS formulation selected through the factory.
    :return: The problem at t = 0, its logger and the isolated bus.
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    isolated: Bus = grid.add_bus(Bus(name="isolated", Vnom=10.0))
    initialize_bus_rms(bus=isolated, vf=grid.var_factory)
    pf: PowerFlowResults = power_flow(grid, scn_idx=0)
    assert pf.converged
    logger: Logger = Logger()
    problem: RmsProblemTemplate = build_rms_problem(grid, RmsOptions(problem_type=problem_type), pf, logger=logger)
    problem.set_events_group(RmsEventsGroup())
    problem.reset_boundary_update_state(0.0)
    return problem, logger, isolated


def _isolated_bus_logs(logger: Logger) -> List[Tuple[str, LogSeverity]]:
    return [(entry.msg, entry.severity) for entry in logger.entries if entry.device == "isolated"]


def test_active_isolated_bus_is_square_and_matches_between_problems() -> None:
    residual_inf: Dict[RmsProblemTypes, float] = dict()
    sizes: Dict[RmsProblemTypes, Tuple[int, int]] = dict()
    fixed_voltage: Dict[RmsProblemTypes, Tuple[float, float]] = dict()
    for problem_type in PROBLEM_TYPES:
        problem, logger, isolated = _build(problem_type)
        x0: np.ndarray = problem.get_x0()
        residual: np.ndarray = np.asarray(problem.rhs_algebraic(x0, np.zeros(problem.get_diff_var_number())))
        n_states: int = problem.get_states_number()

        # Square: every algebraic variable, the isolated bus voltages included, has one residual.
        assert len(residual) == len(x0) - n_states
        assert _isolated_bus_logs(logger) == [("Isolated active bus", LogSeverity.Warning)]
        residual_inf[problem_type] = float(np.max(np.abs(residual)))
        sizes[problem_type] = (len(x0), n_states)
        index_by_uid: Dict[int, int] = dict((var.uid, k) for k, var in enumerate(problem.state_and_algebraic_vars))
        fixed_voltage[problem_type] = tuple(
            float(x0[index_by_uid[isolated.rms_model.E(reference).uid]])
            for reference in (VarPowerFlowReferenceType.Vm, VarPowerFlowReferenceType.Va))

    assert sizes[RmsProblemTypes.PowerBalance] == sizes[RmsProblemTypes.PowerBalanceFullVectorized]
    # Both seed the fixed voltage alike; a zero power-flow placeholder is not an operating point.
    assert fixed_voltage[RmsProblemTypes.PowerBalance] == fixed_voltage[RmsProblemTypes.PowerBalanceFullVectorized]
    assert fixed_voltage[RmsProblemTypes.PowerBalance][0] > 0.5
    for problem_type in PROBLEM_TYPES:
        assert residual_inf[problem_type] == pytest.approx(0.0, abs=1.0e-6)


def test_isolated_bus_without_voltage_variables_gets_no_boundary() -> None:
    """A bus whose RMS model has no voltage variables yet gets no boundary instead of an exception.

    Grids without dynamic models (lynn5node in the small-signal driver) reach the isolated-bus
    branch with an empty bus model; the problem then logs the invalid model as before.
    """
    bus: Bus = Bus(name="no voltage variables", Vnom=10.0)
    assert len(bus.rms_model.external_mapping) == 0
    assert build_isolated_bus_voltage_boundaries(bus, dict()) == list()


def test_deenergised_island_with_machine_is_left_out() -> None:
    """A two-bus island with a machine but no voltage source is left out of the RMS problem, as PowerFactory does.

    The island's generator does not control voltage, so the power flow finds no slack there and leaves both buses at
    zero voltage. Initialized at that point, the machine and its governor have no operating point (the governor's
    flow demand divides by a zero dispatch) and the initial Jacobian is singular. Leaving the island's devices and
    branch out gives its buses the fixed-voltage boundary of an isolated bus, and the live part starts in equilibrium.
    """
    for problem_type in PROBLEM_TYPES:
        grid, _ = build_supported_vectorized_ac_load_case()
        island_a: Bus = grid.add_bus(Bus(name="island a", Vnom=10.0))
        island_b: Bus = grid.add_bus(Bus(name="island b", Vnom=10.0))
        initialize_bus_rms(bus=island_a, vf=grid.var_factory)
        initialize_bus_rms(bus=island_b, vf=grid.var_factory)
        line: Line = Line(name="island line", bus_from=island_a, bus_to=island_b, r=0.03, x=0.07, b=0.03, rate=900.0)
        grid.add_line(obj=line)
        generator: Generator = Generator(name="island gen", P=0.0, vset=1.0, Snom=900.0, x1=0.86138701, r1=0.3,
                                         freq=50.0)
        generator.is_controlled = False
        grid.add_generator(bus=island_a, api_obj=generator)
        load: Load = Load(name="island load", P=1.0, Q=0.1)
        grid.add_load(bus=island_b, api_obj=load)
        set_rms_model(device=generator, model=get_complete_generator_template_rms(grid.var_factory).block,
                      var_factory=grid.var_factory)
        set_rms_model(device=line, model=get_line_rms_template(grid.var_factory).block, var_factory=grid.var_factory)
        set_rms_model(device=load, model=get_load_rms_template(grid.var_factory).block, var_factory=grid.var_factory)

        pf: PowerFlowResults = power_flow(grid, scn_idx=0)
        assert pf.converged
        # The island has no voltage source: the power flow leaves it de-energised.
        assert np.abs(pf.voltage[[2, 3]]).max() == 0.0

        logger: Logger = Logger()
        problem: RmsProblemTemplate = build_rms_problem(grid, RmsOptions(problem_type=problem_type,
                                                                           exclude_ac_deenergised_buses=True),
                                                      pf, logger=logger)
        problem.set_events_group(RmsEventsGroup())
        problem.reset_boundary_update_state(0.0)
        assert problem.get_deenergised_buses() == {island_a, island_b}

        # None of the island's device variables enters the problem; the buses' own voltages stay, as boundaries.
        problem_uids: Set[int] = set(var.uid for var in problem.state_and_algebraic_vars)
        bus_uids: Set[int] = set()
        for bus in (island_a, island_b):
            for var in bus.rms_model.external_mapping.values():
                if var is not None:
                    bus_uids.add(var.uid)
                else:
                    pass
        island_uids: Set[int] = set()
        for device in (generator, line, load):
            for var in device.rms_model.external_mapping.values():
                if var is not None:
                    island_uids.add(var.uid)
                else:
                    pass
        island_uids = island_uids - bus_uids
        assert len(island_uids) > 0
        assert len(problem_uids & island_uids) == 0
        for bus in (island_a, island_b):
            for reference in (VarPowerFlowReferenceType.Vm, VarPowerFlowReferenceType.Va):
                assert bus.rms_model.E(reference).uid in problem_uids

        # The live part starts in equilibrium and the island buses hold their fixed voltage.
        x0: np.ndarray = problem.get_x0()
        residual: np.ndarray = np.asarray(problem.rhs_algebraic(x0, np.zeros(problem.get_diff_var_number())))
        assert len(residual) == len(x0) - problem.get_states_number()
        assert np.all(np.isfinite(residual))
        assert float(np.max(np.abs(residual))) == pytest.approx(0.0, abs=1.0e-6)
