# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Same-type sibling sub-blocks with different parameters inside one vectorized class.

Two generators share one class. Each gets two identical gain children and two identical first-order lag
children (same names, different parameters). The uids are fixed so that a choice by uid would pair the
representative's first gain with the member's second one; every member row must still read its own parameters.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pytest

from VeraGridEngine.api import power_flow
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized_numba_comp import (
    RmsProblemDaeFullVec as CompiledFullVectorizedRmsProblem)
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms)
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.compiled_functions import SymbolicVector
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_cross_device_reads import _keys_by_uid, _speed_and_angle_equation
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case

# (first output, second output, first gain, second gain) per generator; for G2 the smaller gain uid is the SECOND.
UIDS: Dict[str, Tuple[int, int, int, int]] = dict(G1=(7_000_001, 7_000_002, 7_000_003, 7_000_004),
                                                  G2=(8_000_001, 8_000_002, 8_000_004, 8_000_003))
GAINS: Dict[str, Tuple[float, float]] = dict(G1=(2.0, 5.0), G2=(3.0, 7.0))
# Stateful siblings (first-order lags): (first state, second state, first rate, second rate), crossed for G2.
LAG_UIDS: Dict[str, Tuple[int, int, int, int]] = dict(G1=(7_100_001, 7_100_002, 7_100_003, 7_100_004),
                                                      G2=(8_100_001, 8_100_002, 8_100_004, 8_100_003))
RATES: Dict[str, Tuple[float, float]] = dict(G1=(0.5, 4.0), G2=(1.5, 9.0))
PROBLEMS: Tuple[str, ...] = ("vec", "fullvec", "numba_comp")


def _add_sibling_gains(model: Block, name: str) -> None:
    """Append two gain and two lag siblings reading the machine's algebraic variable.

    :param model: Generator model that receives the children.
    :param name: Generator name selecting the fixed uids and parameters.
    :return: None.
    """
    _, u, _, _ = _speed_and_angle_equation(model)
    ya_uid, yb_uid, ka_uid, kb_uid = UIDS[name]
    ka_value, kb_value = GAINS[name]
    for y_uid, k_uid, value in ((ya_uid, ka_uid, ka_value), (yb_uid, kb_uid, kb_value)):
        y: Var = Var("gain_out", uid=y_uid)
        k: Var = Var("gain_k", uid=k_uid)
        model.children.append(Block(name="Gain", algebraic_vars=[y], algebraic_eqs=[y - u * k],
                                    parameters={k: Const(value)}))
    xa_uid, xb_uid, ra_uid, rb_uid = LAG_UIDS[name]
    ra_value, rb_value = RATES[name]
    for x_uid, r_uid, value in ((xa_uid, ra_uid, ra_value), (xb_uid, rb_uid, rb_value)):
        x: Var = Var("lag_x", uid=x_uid)
        r: Var = Var("lag_rate", uid=r_uid)
        model.children.append(Block(name="Lag", state_vars=[x], state_eqs=[(u - x) * r],
                                    parameters={r: Const(value)}))


def _build(problem_type: RmsProblemTypes | str) -> RmsProblemTemplate:
    """Two generators with sibling children on the vectorized AC load case.

    :param problem_type: RMS problem type, or "numba_comp" for the compiled FullVec copy.
    :return: Problem ready to evaluate its residual.
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    load_bus = grid.buses[1]
    name: str
    for name in ("G1", "G2"):
        machine: Generator = grid.add_generator(bus=load_bus, api_obj=Generator(
            name=name, P=2.0, vset=1.0, Snom=100.0, x1=0.86138701, r1=0.3, freq=50.0))
        set_rms_model(device=machine, model=get_complete_generator_template_rms(grid.var_factory).block,
                      var_factory=grid.var_factory)
        _add_sibling_gains(machine.rms_model, name)
    pf = power_flow(grid, scn_idx=0)
    assert pf.converged
    problem: RmsProblemTemplate
    if problem_type == "numba_comp":
        problem = CompiledFullVectorizedRmsProblem(
            grid, RmsOptions(problem_type=RmsProblemTypes.PowerBalanceFullVectorized), pf, logger=Logger())
    else:
        problem = build_rms_problem(grid, RmsOptions(problem_type=problem_type), pf)
    problem.set_events_group(RmsEventsGroup())
    problem.reset_boundary_update_state(0.0)
    return problem


def _point(problem: RmsProblemTemplate) -> Tuple[np.ndarray, np.ndarray]:
    """Initial point shifted per variable by its (device, position) key, shared by every problem type.

    :param problem: Problem whose variables are shifted.
    :return: Variables and zero derivatives.
    """
    keys = _keys_by_uid(problem)
    variables: List[Var] = list(problem.state_and_algebraic_vars)
    x: np.ndarray = problem.get_x0() + np.array(
        [1.0e-3 * (1 + sum(map(ord, repr(keys[var.uid]))) % 7) for var in variables])
    return x, np.zeros(problem.get_diff_var_number())


def _symbolic(problem: RmsProblemTemplate, eqs: List[Expr], x: np.ndarray, dx: np.ndarray) -> np.ndarray:
    """Evaluate the problem's own equations one by one with its parameter vectors.

    :param problem: Problem providing names and parameters.
    :param eqs: Equations in row order.
    :param x: Variables.
    :param dx: Derivatives.
    :return: Residual of every equation.
    """
    vector: SymbolicVector = SymbolicVector(
        eqs=list(eqs), compiler_names_dict=problem.get_compiler_names_dict(),
        alias_names_dict=problem.get_alias_names_dict(), VARS_NAME=problem.VARS_NAME, DIFF_NAME=problem.DIFF_NAME,
        EVENT_PARAMS_NAME=problem.VARIABLE_PARAMS_NAME, PARAMS_NAME=problem.CONSTANT_PARAMS_NAME, use_jit=False)
    return np.asarray(vector(x, dx, problem._variable_parameters_values, problem._constant_params))


@pytest.mark.parametrize("kind", PROBLEMS)
def test_vectorized_rows_match_their_own_equations(kind: str) -> None:
    """Every class member row equals its own equation, so no row reads a sibling's parameter."""
    problem_type: RmsProblemTypes | str = dict(vec=RmsProblemTypes.PowerBalanceVectorized,
                                               fullvec=RmsProblemTypes.PowerBalanceFullVectorized,
                                               numba_comp="numba_comp")[kind]
    problem: RmsProblemTemplate = _build(problem_type)
    x, dx = _point(problem)
    if kind == "numba_comp":
        # The numba_comp copy has no rhs_state (template NotImplementedError): algebraic rows only.
        sections = (("algebraic", np.asarray(problem.rhs_algebraic(x.copy(), dx.copy())), problem.algebraic_eqs),)
    else:
        state, algebraic = problem.evaluate_rhs(x.copy(), dx.copy())
        sections = (("state", state, problem.state_eqs), ("algebraic", algebraic, problem.algebraic_eqs))
    bad: List[Tuple[str, int, float, float, str]] = list()
    for label, rows, eqs in sections:
        own: np.ndarray = _symbolic(problem, eqs, x, dx)
        bad += [(label, i, float(rows[i]), float(own[i]), str(eqs[i])[:60]) for i in range(len(own))
                if abs(rows[i] - own[i]) > 1.0e-12 * max(1.0, abs(own[i]))]
    assert not bad, f"{kind} rows disagree with their own equations: {bad}"


def test_fullvec_residual_equals_scalar_with_sibling_blocks() -> None:
    """The scalar problem compiles every equation on its own and is the reference.

    Rows are matched by the (device, position) keys of the variables they read, so a sibling swap that keeps the
    multiset of values still fails: the two gain rows of one generator write different outputs.
    """
    grouped: List[Dict[Tuple[Tuple[str, str, int], ...], List[float]]] = list()
    problem_type: RmsProblemTypes
    for problem_type in (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceFullVectorized):
        problem: RmsProblemTemplate = _build(problem_type)
        keys = _keys_by_uid(problem)
        x, dx = _point(problem)
        _, algebraic = problem.evaluate_rhs(x.copy(), dx.copy())
        rows: Dict[Tuple[Tuple[str, str, int], ...], List[float]] = dict()
        for value, eq in zip(np.asarray(algebraic), problem.algebraic_eqs):
            key = tuple(sorted(keys[var.uid] for var in eq.get_vars() if var.uid in keys))
            rows.setdefault(key, list()).append(float(value))
        grouped.append(rows)
    scalar, vectorized = grouped
    assert scalar.keys() == vectorized.keys()
    for key, values in scalar.items():
        # Rows reading the same variables (e.g. the P and Q balances of one bus) are compared as a set.
        np.testing.assert_allclose(np.sort(vectorized[key]), np.sort(values), rtol=1.0e-9, atol=1.0e-12,
                                   err_msg=str(key))
