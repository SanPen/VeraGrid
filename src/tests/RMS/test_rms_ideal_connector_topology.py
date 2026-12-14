# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Ideal AC connector flow seeding reads forest membership by typed reference."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_ideal_ac_connector_rms_template
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def _seed(enforce_voltage_constraint: bool, topology_name: str) -> tuple[dict[int, float], RmsModelTemplate]:
    """Seed the flows of one ideal connector between two buses.

    :param enforce_voltage_constraint: Whether the connector is a topology forest edge.
    :param topology_name: Display name given to the forest-membership parameter.
    :return: Seeded initial guesses and the connector template.
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    bus_from: dev.Bus = dev.Bus(name='from', Vnom=110.0)
    bus_to: dev.Bus = dev.Bus(name='to', Vnom=110.0)
    grid.add_bus(bus_from)
    grid.add_bus(bus_to)
    line: dev.Line = dev.Line(bus_from=bus_from, bus_to=bus_to, name='ideal connector')
    grid.add_line(line)
    template: RmsModelTemplate = get_ideal_ac_connector_rms_template(
        grid.var_factory, enforce_voltage_constraint=enforce_voltage_constraint)
    topology: Var = template.block.external_mapping[VarPowerFlowReferenceType.topology_constraint_status]
    topology.set_name(topology_name)
    line.rms_model = template.block
    # Supply the recovered transfer and let the nodal balances correct it.
    stand_in: SimpleNamespace = SimpleNamespace(
        grid=grid, init_guess=dict(), t_idx=None, scn_idx=0, Sf=np.array((-0.2 - 0.05j,)))
    pf: Var = template.block.external_mapping[VarPowerFlowReferenceType.Pf]
    pt: Var = template.block.external_mapping[VarPowerFlowReferenceType.Pt]
    qf: Var = template.block.external_mapping[VarPowerFlowReferenceType.Qf]
    qt: Var = template.block.external_mapping[VarPowerFlowReferenceType.Qt]
    active: np.ndarray = np.array((Const(-0.3) - pf, Const(0.3) - pt), dtype=object)
    reactive: np.ndarray = np.array((Const(-0.1) - qf, Const(0.1) - qt), dtype=object)
    RmsProblemDae._seed_ideal_connector_flows(stand_in, active, reactive)
    return stand_in.init_guess, template


@pytest.mark.parametrize('topology_name', ('c_topology', 'forest_membership'))
def test_forest_connector_is_seeded_independently_of_parameter_name(topology_name: str) -> None:
    """A forest edge is seeded whatever its parameter is called.

    :param topology_name: Display name given to the forest-membership parameter.
    :return: None.
    """
    seeded: dict[int, float]
    template: RmsModelTemplate
    seeded, template = _seed(True, topology_name)
    mapping = template.block.external_mapping
    assert seeded[mapping[VarPowerFlowReferenceType.Pf].uid] == pytest.approx(-0.3)
    assert seeded[mapping[VarPowerFlowReferenceType.Pt].uid] == pytest.approx(0.3)
    assert seeded[mapping[VarPowerFlowReferenceType.Qf].uid] == pytest.approx(-0.1)
    assert seeded[mapping[VarPowerFlowReferenceType.Qt].uid] == pytest.approx(0.1)


def test_redundant_chord_conducts_with_zero_seeded_flows() -> None:
    """A redundant closed chord keeps u=1 and c_topology=0, so it is no forest edge: its flows are seeded at zero,
    as its own rows require, and the residual stays with the forest.

    :return: None.
    """
    seeded: dict[int, float]
    template: RmsModelTemplate
    seeded, template = _seed(False, 'c_topology')
    mapping = template.block.external_mapping
    assert [seeded[mapping[reference].uid] for reference in (
        VarPowerFlowReferenceType.Pf, VarPowerFlowReferenceType.Pt,
        VarPowerFlowReferenceType.Qf, VarPowerFlowReferenceType.Qt)] == [0.0, 0.0, 0.0, 0.0]
