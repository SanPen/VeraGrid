# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""The scalar and full vectorized problems seed ideal-connector flows alike: identical seeds in x0 and in the initial
guess, equal to the load each connector carries, with each connector's own orientation."""
from __future__ import annotations

from typing import Dict, List, Tuple

import pytest

from VeraGridEngine.api import power_flow
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized import RmsProblemDaeFullVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_ideal_ac_connector_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case

FLOWS: Tuple[VarPowerFlowReferenceType, ...] = (VarPowerFlowReferenceType.Pf, VarPowerFlowReferenceType.Pt,
                                                VarPowerFlowReferenceType.Qf, VarPowerFlowReferenceType.Qt)


def _connector(grid: MultiCircuit, connector_kind: str, bus_from: Bus, bus_to: Bus, name: str,
               forest: bool = True) -> Switch | Line:
    """Add one closed ideal AC connector, a forest edge or a redundant chord.

    In this fixture the power flow leaves the switch's branch flow at zero and seeds the line's; the seeding must
    give both the flow they carry.

    :param grid: Grid.
    :param connector_kind: "switch" or "line".
    :param bus_from: From bus.
    :param bus_to: To bus.
    :param name: Connector name.
    :param forest: Forest edge when True; a redundant chord (c_topology = 0) otherwise.
    :return: The connector.
    """
    connector: Switch | Line
    if connector_kind == "switch":
        connector = Switch(bus_from=bus_from, bus_to=bus_to, name=name)
        grid.add_switch(connector)
    else:
        connector = Line(bus_from=bus_from, bus_to=bus_to, name=name, r=1.0e-4, x=1.0e-3, b=0.0)
        grid.add_line(connector)
    connector.rms_model = get_ideal_ac_connector_rms_template(grid.var_factory, enforce_voltage_constraint=forest).block
    return connector


def _busbar(grid: MultiCircuit, name: str) -> Bus:
    busbar: Bus = Bus(name=name, Vnom=10.0)
    grid.add_bus(busbar)
    initialize_bus_rms(bus=busbar, vf=grid.var_factory)
    return busbar


def _grid(connector_kind: str, chain: bool, chord: bool = False) -> Tuple[MultiCircuit, List[Switch | Line]]:
    """Two-bus AC case plus busbars joined by closed ideal connectors; the last busbar feeds a 0.02 + j0.005 pu load.

    Single: bus 1 -> A, load on A. Chain (two-level tree, second edge reversed): bus 1 -> A and B -> A, load on B.
    Chord: the chain plus a redundant closed connector bus 1 -> B (c_topology = 0), listed last.

    :param connector_kind: "switch" or "line".
    :param chain: Two-edge tree when True.
    :param chord: Add the redundant chord (requires chain).
    :return: Grid and its connectors in tree order, the chord last.
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    busbar_a: Bus = _busbar(grid, "busbar A")
    connectors: List[Switch | Line] = [_connector(grid, connector_kind, grid.buses[1], busbar_a, "coupler A")]
    loaded: Bus = busbar_a
    if chain:
        busbar_b: Bus = _busbar(grid, "busbar B")
        connectors.append(_connector(grid, connector_kind, busbar_b, busbar_a, "coupler B"))
        loaded = busbar_b
        if chord:
            connectors.append(_connector(grid, connector_kind, grid.buses[1], busbar_b, "chord B", forest=False))
    load: Load = grid.add_load(bus=loaded, api_obj=Load(name="busbar load", P=2.0, Q=0.5))
    load_model = get_load_rms_template(grid.var_factory, name="busbar load RMS").block
    load_model.set_parameter_in_model(var_name="Pl0", new_value=-0.02)
    load_model.set_parameter_in_model(var_name="Ql0", new_value=-0.005)
    set_rms_model(device=load, model=load_model, var_factory=grid.var_factory)
    return grid, connectors


def _seeds(problem_class: type, connector_kind: str, chain: bool, chord: bool = False) -> List[List[float]]:
    """Connector flows (Pf, Pt, Qf, Qt) of a freshly built problem, read from x0 and checked against init_guess.

    :param problem_class: RmsProblemDae or RmsProblemDaeFullVec.
    :param connector_kind: "switch" or "line".
    :param chain: Two-edge tree when True.
    :param chord: Add the redundant chord.
    :return: One flow list per connector.
    """
    grid, connectors = _grid(connector_kind, chain, chord)
    problem: RmsProblemTemplate = problem_class(grid=grid, options=RmsOptions(), pf_results=power_flow(grid, scn_idx=0),
                                                logger=Logger())
    x0 = problem.get_x0()
    seeds: List[List[float]] = list()
    for connector in connectors:
        flows: List[float] = list()
        for reference in FLOWS:
            uid: int = connector.rms_model.E(reference).uid
            flows.append(float(x0[problem.uid2idx_vars[uid]]))
            assert flows[-1] == float(problem.init_guess[uid])
        seeds.append(flows)
    return seeds


@pytest.mark.parametrize("chain", (False, True), ids=("single", "chain"))
@pytest.mark.parametrize("connector_kind", ("switch", "line"))
def test_full_vectorized_seeds_ideal_connector_flows_as_the_scalar_problem(connector_kind: str, chain: bool) -> None:
    """Both problems seed every connector's terminal powers with the load it carries, whatever flow the power flow
    left, in x0 as in the initial guess, with each connector's own orientation."""
    seeds: Dict[type, List[List[float]]] = {problem_class: _seeds(problem_class, connector_kind, chain)
                                            for problem_class in (RmsProblemDae, RmsProblemDaeFullVec)}
    for full, scalar in zip(seeds[RmsProblemDaeFullVec], seeds[RmsProblemDae]):
        assert full == pytest.approx(scalar, abs=1.0e-12)
    # Coupler A carries the load (P 0.02 pu, Q 0.005 pu) from bus 1 into busbar A.
    assert seeds[RmsProblemDae][0] == pytest.approx([0.02, -0.02, 0.005, -0.005], abs=1.0e-9)
    if chain:
        # Coupler B is oriented B -> A while the load flows A -> B: its from-end power is negative.
        assert seeds[RmsProblemDae][1] == pytest.approx([-0.02, 0.02, -0.005, 0.005], abs=1.0e-9)


@pytest.mark.parametrize("connector_kind", ("switch", "line"))
def test_redundant_chord_is_seeded_at_zero_by_both_problems(connector_kind: str) -> None:
    """A redundant closed chord (c_topology = 0) carries no seeded flow in either problem, whatever the power flow
    gave it, and the forest still carries the whole load."""
    seeds: Dict[type, List[List[float]]] = {problem_class: _seeds(problem_class, connector_kind, True, chord=True)
                                            for problem_class in (RmsProblemDae, RmsProblemDaeFullVec)}
    for problem_class in (RmsProblemDae, RmsProblemDaeFullVec):
        assert seeds[problem_class][2] == [0.0, 0.0, 0.0, 0.0]
        assert seeds[problem_class][0] == pytest.approx([0.02, -0.02, 0.005, -0.005], abs=1.0e-9)
        assert seeds[problem_class][1] == pytest.approx([-0.02, 0.02, -0.005, 0.005], abs=1.0e-9)
