# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""A model may read a variable owned by another device, as DGS machines read the reference machine speed.

The full vectorized problem compiles one kernel per equivalence class, so the foreign variable must reach the
kernel as a per-instance input; the scalar problem compiles every equation globally and is the reference.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pytest

from VeraGridEngine.Utils.Sparse.sparse_solve import CluNumbaSparseBackendProvider

from VeraGridEngine.api import power_flow
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case

STEP: float = 1.0e-3


def _speed_and_angle_equation(model: Block) -> Tuple[Var, Var, Block, int]:
    """Locate a machine's rotor speed, one algebraic variable and the state equation of its rotor angle.

    :param model: Complete generator model.
    :return: The speed (a state), an algebraic variable, the block owning the angle equation and its index.
    """
    for block in model.get_all_blocks():
        names: List[str] = [var.name for var in block.state_vars]
        if "delta" in names and "omega" in names:
            return block.state_vars[names.index("omega")], block.algebraic_vars[0], block, names.index("delta")
    raise AssertionError("generator template without delta/omega states")


def _build(problem_type: RmsProblemTypes) -> Tuple[RmsProblemTemplate, Tuple[int, int]]:
    """Three machines; G2 reads the slack machine's speed and G1 reads G2's, each with one algebraic too.

    G1 and G2 stay one class whose members read different foreign variables (their own peers).

    :param problem_type: RMS formulation selected through the factory.
    :return: The problem at t = 0 and the model uids of G1 and G2.
    """
    grid: MultiCircuit
    grid, _ = build_supported_vectorized_ac_load_case()
    load_bus = grid.buses[1]
    for name in ("G1", "G2"):
        machine: Generator = grid.add_generator(bus=load_bus, api_obj=Generator(
            name=name, P=2.0, vset=1.0, Snom=100.0, x1=0.86138701, r1=0.3, freq=50.0))
        set_rms_model(device=machine, model=get_complete_generator_template_rms(grid.var_factory).block,
                      var_factory=grid.var_factory)
    slack, g1, g2 = grid.generators
    for reader, source in ((g2, slack), (g1, g2)):
        source_speed, source_algebraic, _, _ = _speed_and_angle_equation(source.rms_model)
        _, _, block, index = _speed_and_angle_equation(reader.rms_model)
        # d(delta)/dt = ws (omega - 1) + (1 - omega_source) + 1e-3 y_source: a foreign state and algebraic.
        block.state_eqs[index] = (block.state_eqs[index] + (Const(1.0) - source_speed)
                                  + Const(1.0e-3) * source_algebraic)
    pf: PowerFlowResults = power_flow(grid, scn_idx=0)
    assert pf.converged
    problem: RmsProblemTemplate = build_rms_problem(grid, RmsOptions(problem_type=problem_type), pf)
    problem.set_events_group(RmsEventsGroup())
    problem.reset_boundary_update_state(0.0)
    return problem, (g1.rms_model.uid, g2.rms_model.uid)


def _keys_by_uid(problem: RmsProblemTemplate) -> Dict[int, Tuple[str, str, int]]:
    """Name every variable by its device and its position in that device, which both builds share.

    :param problem: Built problem.
    :return: (device type, device name, position) per variable uid.
    """
    keys: Dict[int, Tuple[str, str, int]] = dict()
    for device, device_vars in problem.get_device_vars_dict().items():
        for position, var in enumerate(device_vars):
            keys[var.uid] = (type(device).__name__, device.name, position)
    return keys


def _residual_and_newton_step(problem: RmsProblemTemplate) -> Tuple[np.ndarray, Dict[Tuple[str, str, int], float]]:
    """Backward Euler residual and Newton step at x0 shifted by a perturbation fixed per variable key.

    :param problem: Built problem.
    :return: Sorted residual values, and the Newton step per variable key.
    """
    keys: Dict[int, Tuple[str, str, int]] = _keys_by_uid(problem)
    variables: List[Var] = list(problem.state_and_algebraic_vars)
    assert all(var.uid in keys for var in variables)
    x0: np.ndarray = problem.get_x0()
    # Deterministic across processes (no str hash): shift by the variable's key characters.
    shift: np.ndarray = np.array([1.0e-3 * (1 + sum(map(ord, repr(keys[var.uid]))) % 7) for var in variables])
    x: np.ndarray = x0 + shift
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.asarray(problem.evaluate_backward_euler_residual(x, dx, x0, STEP))
    step: np.ndarray = CluNumbaSparseBackendProvider().solve_once(
        problem.get_jacobian(x, dx, STEP), -residual
    )
    return np.sort(residual), dict((keys[var.uid], float(step[k])) for k, var in enumerate(variables))


def test_foreign_reference_speed_gives_the_same_newton_step() -> None:
    scalar, _ = _build(RmsProblemTypes.PowerBalance)
    vectorized, (g1_uid, g2_uid) = _build(RmsProblemTypes.PowerBalanceFullVectorized)
    # The case under test: one class whose members read different foreign variables.
    assert any({g1_uid, g2_uid} <= {representative, *members}
               for representative, members in vectorized.equivalence_dict.items())
    residual_scalar, step_scalar = _residual_and_newton_step(scalar)
    residual_vectorized, step_vectorized = _residual_and_newton_step(vectorized)

    assert np.max(np.abs(residual_scalar)) > 1.0e-6  # the perturbation reaches the equations
    np.testing.assert_allclose(residual_vectorized, residual_scalar, rtol=1.0e-9, atol=1.0e-12)
    assert step_vectorized.keys() == step_scalar.keys()
    for key, value in step_scalar.items():
        assert step_vectorized[key] == pytest.approx(value, rel=1.0e-7, abs=1.0e-10), key
