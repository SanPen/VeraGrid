# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Batched SymbolicVector/SymbolicJacobian compilation and the RMS consistent initialization built on it."""
from __future__ import annotations

import ast
import random
from collections import defaultdict
from operator import itemgetter
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Set, Tuple

import numpy as np
import pytest

import VeraGridEngine.Simulations.Rms.initialization_rms as init_rms
import VeraGridEngine.Utils.Symbolic.compiled_functions as compiled
import VeraGridEngine.Utils.Symbolic.jit_compiler as jit_compiler
from VeraGridEngine.api import power_flow
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.enumerations import RmsInitializationMethod
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms)
from VeraGridEngine.Utils.Symbolic.compiled_functions import SymbolicJacobian, SymbolicVector
from VeraGridEngine.Utils.Symbolic.jit_compiler import SubexpressionAnalyzer, collect_batch_binding_names
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, cos, exp, get_expression_vars, sin, sqrt
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case

R7_MESSAGE: str = "dense root fallback skipped above DENSE_ROOT_MAX_UNKNOWNS"
ARGS: Tuple[str, str, str, str] = ("values", "diff", "events", "params")


def _within_ulp(a: np.ndarray, b: np.ndarray) -> bool:
    """R5 tolerance: |a - b| <= 4 ulp(max(|a|, |b|)) or |a - b| <= 1e-14."""
    difference: np.ndarray = np.abs(a - b)
    return bool(np.all((difference <= 4.0 * np.spacing(np.maximum(np.abs(a), np.abs(b)))) | (difference <= 1e-14)))


def _system(n_eqs: int, n_vars: int, seed: int) -> Tuple[List[Var], List[Expr], Dict[int, str], Dict[int, str]]:
    """Seeded rows with shared variables, repeated subexpressions and elementary functions."""
    rng: random.Random = random.Random(seed)
    variables: List[Var] = [Var(f"v{i}") for i in range(n_vars)]
    shared: List[Expr] = [variables[rng.randrange(n_vars)] * variables[rng.randrange(n_vars)] for _ in range(4)]
    functions = (sin, cos, exp, sqrt)
    eqs: List[Expr] = list()
    for i in range(n_eqs):
        a, b, c = (variables[rng.randrange(n_vars)] for _ in range(3))
        eqs.append((a * b + shared[i % 4]) * functions[i % 4](c * Const(0.1)) - shared[i % 4] / (Const(2.0) + b * b))
    names: Dict[int, str] = dict((var.uid, f"values[{i}]") for i, var in enumerate(variables))
    aliases: Dict[int, str] = dict((var.uid, f"a_{i}") for i, var in enumerate(variables))
    return variables, eqs, names, aliases


def _vector(eqs: List[Expr], names: Dict[int, str], aliases: Dict[int, str], **kwargs: Any) -> SymbolicVector:
    return SymbolicVector(eqs, dict(names), dict(aliases), *ARGS, **kwargs)


def _jacobian(eqs: List[Expr], variables: List[Var], names: Dict[int, str], aliases: Dict[int, str],
              **kwargs: Any) -> SymbolicJacobian:
    return SymbolicJacobian(eqs, variables, dict(names), dict(aliases), *ARGS, **kwargs)


def _evaluate(vector: SymbolicVector, x: np.ndarray) -> np.ndarray:
    empty: np.ndarray = np.zeros(0)
    return vector(x, empty, empty, empty).copy()


def _expected_aliases(batches: List[List[Expr]], aliases: Dict[int, str]) -> List[Set[str]]:
    """Alias names each batch must declare: the variables read more than once within that batch."""
    expected: List[Set[str]] = list()
    batch: List[Expr]
    for batch in batches:
        count: Dict[int, int] = defaultdict(int)
        for eq in batch:
            for var in get_expression_vars(eq):
                count[var.uid] += 1
        expected.append(set(aliases[uid] for uid, n in count.items() if n > 1 and uid in aliases))
    return expected


def _reference_triplets(eqs: List[Expr], variables: List[Var]) -> List[Tuple[int, int, Expr]]:
    """Rows x columns reference loop: every non-zero derivative, ordered by (col, row)."""
    triplets: List[Tuple[int, int, Expr]] = list()
    for row, eq in enumerate(eqs):
        for col, var in enumerate(variables):
            derivative: Expr = eq.diff(var, dt=None)
            if not (isinstance(derivative, Const) and derivative.value == 0):
                triplets.append((col, row, derivative))
    triplets.sort(key=itemgetter(0, 1))
    return triplets


def _count_binding_collections(monkeypatch: pytest.MonkeyPatch) -> List[int]:
    calls: List[int] = [0]
    original: Callable = jit_compiler.collect_batch_binding_names

    def counted(*args: Any, **kwargs: Any) -> Set[str] | None:
        calls[0] += 1
        return original(*args, **kwargs)
    monkeypatch.setattr(jit_compiler, "collect_batch_binding_names", counted)
    monkeypatch.setattr(compiled, "collect_batch_binding_names", counted)
    return calls


def test_batch_binding_names_match_per_call_parse() -> None:
    """(a) The precomputed set equals today's per-call parse and leaves the emitted assignments unchanged."""
    variables, eqs, names, _ = _system(6, 4, seed=1)
    reserved: Tuple[str, ...] = ARGS + ("out",)
    names[variables[0].uid] = "a_0"
    expected: Set[str] = set(reserved)
    for binding in names.values():
        expected.update(node.id for node in ast.walk(ast.parse(binding, mode="eval").body)
                        if isinstance(node, ast.Name))
    batch_names: Set[str] | None = collect_batch_binding_names(names, reserved)
    assert batch_names == expected
    snapshot: Set[str] = set(batch_names)
    for eq in eqs:
        simplified: Expr = eq.simplify()
        with_set = SubexpressionAnalyzer().emit_ordered_assignments(simplified, names, reserved,
                                                                   binding_names=batch_names)
        without_set = SubexpressionAnalyzer().emit_ordered_assignments(simplified, names, reserved)
        assert with_set[0] == without_set[0]
        assert sorted(with_set[1].values()) == sorted(without_set[1].values())
    assert batch_names == snapshot
    assert collect_batch_binding_names(dict(((variables[0].uid, "values[0]; out[1] = 1.0"),)), reserved) is None


def test_unparsable_batch_is_emitted_inline_without_analyzer(monkeypatch: pytest.MonkeyPatch) -> None:
    """(a) A batch whose binding is not a Python expression emits its rows inline and never calls the analyzer."""
    x: Var = Var("x")
    y: Var = Var("y")
    calls: List[int] = [0]
    original: Callable = SubexpressionAnalyzer.emit_ordered_assignments

    def spy(self: SubexpressionAnalyzer, *args: Any, **kwargs: Any) -> Any:
        calls[0] += 1
        return original(self, *args, **kwargs)
    monkeypatch.setattr(SubexpressionAnalyzer, "emit_ordered_assignments", spy)
    names: Dict[int, str] = dict(((x.uid, "values[0]; out[1] = 1.0"), (y.uid, "values[1]")))
    aliases: Dict[int, str] = dict(((x.uid, "a_x"), (y.uid, "a_y")))
    vector: SymbolicVector = _vector(list((x, y + 1)), names, aliases, use_jit=False)
    assert calls[0] == 0
    np.testing.assert_array_equal(_evaluate(vector, np.array((2.0, 4.0))), np.array((2.0, 5.0)))


@pytest.mark.parametrize("use_jit", [False, True])
def test_vector_batches_equal_single_batch_and_per_row(use_jit: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """(b) 30 rows in batches of 7 equal one batch and the per-row evaluation; each batch reads only its names."""
    variables, eqs, names, aliases = _system(30, 12, seed=2)
    x: np.ndarray = np.linspace(0.3, 1.7, len(variables))
    per_row: np.ndarray = np.array([_evaluate(_vector(list((eq,)), names, aliases, use_jit=False), x)[0]
                                    for eq in eqs])
    calls: List[int] = _count_binding_collections(monkeypatch)
    batched: SymbolicVector = _vector(eqs, names, aliases, use_jit=use_jit, batch_size=7)
    assert len(batched.funcs) == 5 and calls[0] == 5
    single: SymbolicVector = _vector(eqs, names, aliases, use_jit=use_jit, batch_size=1000)
    assert len(single.funcs) == 1 and single.func is single.funcs[0]
    batched_values: np.ndarray = _evaluate(batched, x)
    single_values: np.ndarray = _evaluate(single, x)
    if use_jit:
        assert _within_ulp(batched_values, per_row) and _within_ulp(single_values, per_row)
    else:
        np.testing.assert_array_equal(batched_values, per_row)
        np.testing.assert_array_equal(single_values, per_row)
        expected: List[Set[str]] = _expected_aliases([eqs[i:i + 7] for i in range(0, 30, 7)], aliases)
        all_aliases: Set[str] = set(aliases.values())
        for func, batch_aliases in zip(batched.funcs, expected):
            assert set(func.__code__.co_varnames) & all_aliases == batch_aliases
    empty: SymbolicVector = _vector(list(), names, aliases, use_jit=use_jit)
    assert empty.func is None and _evaluate(empty, x).size == 0


@pytest.mark.parametrize("use_jit", [False, True])
def test_jacobian_batches_keep_pattern_and_values(use_jit: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """(c) Jacobian batches of 7 equal one batch; each batch reads only its names; binding set once per batch."""
    variables, eqs, names, aliases = _system(30, 12, seed=3)
    x: np.ndarray = np.linspace(0.3, 1.7, len(variables))
    empty: np.ndarray = np.zeros(0)
    calls: List[int] = _count_binding_collections(monkeypatch)
    batched: SymbolicJacobian = _jacobian(eqs, variables, names, aliases, use_jit=use_jit, batch_size=7, n_jobs=1)
    assert calls[0] == len(batched.funcs)
    single: SymbolicJacobian = _jacobian(eqs, variables, names, aliases, use_jit=use_jit, batch_size=100000)
    batched_matrix = batched(x, empty, empty, empty, 1.0).copy()
    single_matrix = single(x, empty, empty, empty, 1.0).copy()
    np.testing.assert_array_equal(batched_matrix.indices, single_matrix.indices)
    np.testing.assert_array_equal(batched_matrix.indptr, single_matrix.indptr)
    if use_jit:
        assert _within_ulp(batched_matrix.data, single_matrix.data)
    else:
        np.testing.assert_array_equal(batched_matrix.data, single_matrix.data)
        derivatives: List[Expr] = [entry[2] for entry in _reference_triplets(eqs, variables)]
        expected: List[Set[str]] = _expected_aliases(
            [derivatives[i:i + 7] for i in range(0, len(derivatives), 7)], aliases)
        all_aliases: Set[str] = set(aliases.values())
        for func, batch_aliases in zip(batched.funcs, expected):
            assert set(func.__code__.co_varnames) & all_aliases == batch_aliases


def test_jacobian_candidate_columns_keep_repeated_variable() -> None:
    """R6: a variable requested twice keeps both columns; triplets and CSC equal the rows x columns loop."""
    x: Var = Var("x")
    y: Var = Var("y")
    z: Var = Var("z")
    variables: List[Var] = list((x, y, x, z))
    eqs: List[Expr] = list((x * y + sin(x), y * z, z * z + Const(2.0) * x, Const(1.0) + y))
    names: Dict[int, str] = dict(((x.uid, "values[0]"), (y.uid, "values[1]"), (z.uid, "values[2]")))
    aliases: Dict[int, str] = dict(((x.uid, "a_x"), (y.uid, "a_y"), (z.uid, "a_z")))
    point: np.ndarray = np.array((0.7, 1.3, -0.4))
    empty: np.ndarray = np.zeros(0)
    jacobian: SymbolicJacobian = _jacobian(eqs, variables, names, aliases, use_jit=False)
    matrix = jacobian(point, empty, empty, empty, 1.0)
    reference: List[Tuple[int, int, Expr]] = _reference_triplets(eqs, variables)
    assert [(col, row) for col, row, _ in reference] == [
        (col, int(matrix.indices[k])) for col in range(len(variables))
        for k in range(matrix.indptr[col], matrix.indptr[col + 1])]
    assert (0, 0) in [(col, row) for col, row, _ in reference] and (2, 0) in [(c, r) for c, r, _ in reference]
    reference_values: np.ndarray = _evaluate(_vector([entry[2] for entry in reference], names, aliases,
                                                     use_jit=False), point)
    np.testing.assert_array_equal(matrix.data, reference_values)


# ----------------------------------------------------------------------------------------------------------------------
# RMS consistent initialization (V4)
# ----------------------------------------------------------------------------------------------------------------------
def _two_generator_problem(kind: str, method: RmsInitializationMethod = RmsInitializationMethod.ConsistentNewton):
    """T1 grid: the supported AC load case with two complete generators, after an accepted construction."""
    grid, _ = build_supported_vectorized_ac_load_case()
    for name in ("G1", "G2"):
        machine = grid.add_generator(bus=grid.buses[1], api_obj=Generator(
            name=name, P=1.0, vset=1.0, Snom=100.0, x1=0.86138701, r1=0.3, freq=50.0))
        set_rms_model(device=machine, model=get_complete_generator_template_rms(grid.var_factory).block,
                      var_factory=grid.var_factory)
    problem = build_rms_problem(grid, RmsOptions(
        initialization_method=method, use_block_string_cache=False, problem_type=RmsProblemTypes[kind]),
        power_flow(grid, scn_idx=0), logger=Logger())
    problem.set_events_group(RmsEventsGroup("t0"))
    return problem


def _perturb_algebraic_unknown(problem: Any) -> Tuple[List[Var], List[Expr], np.ndarray]:
    """Move one algebraic unknown of the reduced system by +1e-2 and return the reduced system."""
    payload = init_rms._collect_initialization_problem(problem=problem, fix_pf_bus_voltages=False)
    assert payload is not None
    unknown_vars, residual_eqs, mask = payload
    state_uids: Set[int] = set(var.uid for var in problem.state_vars)
    target: Var = next(var for var in unknown_vars if var.uid not in state_uids and var.uid in problem.init_guess)
    problem.init_guess[target.uid] += 1e-2
    return unknown_vars, residual_eqs, mask


def _reduced_evaluators(problem: Any, unknown_vars: List[Var], residual_eqs: List[Expr], use_jit: bool):
    names: Dict[str, Any] = dict(compiler_names_dict=problem.get_compiler_names_dict(),
                                 alias_names_dict=problem.get_alias_names_dict(), VARS_NAME=problem.VARS_NAME,
                                 DIFF_NAME=problem.DIFF_NAME, EVENT_PARAMS_NAME=problem.VARIABLE_PARAMS_NAME,
                                 PARAMS_NAME=problem.CONSTANT_PARAMS_NAME)
    return (SymbolicVector(eqs=residual_eqs, use_jit=use_jit, **names),
            SymbolicJacobian(eqs=residual_eqs, variables=unknown_vars, use_jit=use_jit, **names))


def _force_use_jit(monkeypatch: pytest.MonkeyPatch, value: bool | None, seen: List[bool]) -> None:
    """Record the use_jit the init passes; when value is not None, replace it."""
    def wrap(cls: type) -> Callable:
        def build(*args: Any, **kwargs: Any) -> Any:
            seen.append(kwargs.get("use_jit", True))
            if value is not None:
                kwargs["use_jit"] = value
            return cls(*args, **kwargs)
        return build
    monkeypatch.setattr(init_rms, "SymbolicVector", wrap(SymbolicVector))
    monkeypatch.setattr(init_rms, "SymbolicJacobian", wrap(SymbolicJacobian))


@pytest.mark.parametrize("kind", ["PowerBalance", "PowerBalanceFullVectorized"])
def test_consistent_init_without_numba_reaches_numba_root(kind: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """(d) use_jit=False is passed and converges to the root of the numba build from the same perturbed point."""
    problem = _two_generator_problem(kind)
    unknown_vars, residual_eqs, _ = _perturb_algebraic_unknown(problem)
    perturbed_guess: Dict[int, float] = dict(problem.init_guess)

    x: np.ndarray = problem.get_x0().copy()
    dx: np.ndarray = problem.get_dx0().copy()
    runtime_params: np.ndarray = problem.get_eventparams0().copy()
    constant_params: np.ndarray = init_rms._build_constant_param_array(problem)
    vector_false, jacobian_false = _reduced_evaluators(problem, unknown_vars, residual_eqs, use_jit=False)
    vector_true, jacobian_true = _reduced_evaluators(problem, unknown_vars, residual_eqs, use_jit=True)
    g_false: np.ndarray = vector_false(x, dx, runtime_params, constant_params).copy()
    g_true: np.ndarray = vector_true(x, dx, runtime_params, constant_params).copy()
    assert np.max(np.abs(g_false - g_true)) <= 1e-12 * max(1.0, float(np.max(np.abs(g_false))))
    j_false = jacobian_false(x, dx, runtime_params, constant_params, 1.0).copy()
    j_true = jacobian_true(x, dx, runtime_params, constant_params, 1.0).copy()
    np.testing.assert_array_equal(j_false.indices, j_true.indices)
    np.testing.assert_array_equal(j_false.indptr, j_true.indptr)
    assert np.max(np.abs(j_false.data - j_true.data)) <= 1e-12 * max(1.0, float(np.max(np.abs(j_false.data))))

    jacobian_calls: List[int] = [0]
    original_call: Callable = SymbolicJacobian.__call__

    def counted_call(self: SymbolicJacobian, *args: Any, **kwargs: Any) -> Any:
        jacobian_calls[0] += 1
        return original_call(self, *args, **kwargs)
    monkeypatch.setattr(SymbolicJacobian, "__call__", counted_call)
    seen: List[bool] = list()
    _force_use_jit(monkeypatch, None, seen)
    assert init_rms.run_rms_consistent_initialization(problem, problem.options, Logger())
    assert seen == [False, False] and jacobian_calls[0] >= 1
    x_false: np.ndarray = problem.get_x0().copy()

    problem.init_guess.clear()
    problem.init_guess.update(perturbed_guess)
    _force_use_jit(monkeypatch, True, list())
    assert init_rms.run_rms_consistent_initialization(problem, problem.options, Logger())
    x_true: np.ndarray = problem.get_x0().copy()
    assert np.max(np.abs(x_false - x_true)) <= 1e-8


def _unconverged_solve(monkeypatch: pytest.MonkeyPatch, problem: Any, limit_offset: int):
    """Square reduced system unconverged after least_squares, with the limit at size + limit_offset."""
    unknown_vars, residual_eqs, mask = _perturb_algebraic_unknown(problem)
    assert len(unknown_vars) == len(residual_eqs)
    monkeypatch.setattr(init_rms, "DENSE_ROOT_MAX_UNKNOWNS", len(unknown_vars) + limit_offset)
    failed_step: Callable = lambda matrix, rhs, **kwargs: np.full(len(rhs), np.nan)
    monkeypatch.setattr(init_rms, "_solve_square_linear_system", failed_step)
    monkeypatch.setattr(init_rms, "_solve_equilibrated_linear_system", failed_step)
    calls: Dict[str, int] = dict(least_squares=0, root=0)

    def least_squares(fun: Callable, x0: np.ndarray, **kwargs: Any) -> SimpleNamespace:
        calls["least_squares"] += 1
        return SimpleNamespace(x=np.array(x0, dtype=float))

    def root(fun: Callable, x0: np.ndarray, **kwargs: Any) -> SimpleNamespace:
        calls["root"] += 1
        return SimpleNamespace(x=np.array(x0, dtype=float))
    monkeypatch.setattr(init_rms.spo, "least_squares", least_squares)
    monkeypatch.setattr(init_rms.spo, "root", root)
    return unknown_vars, residual_eqs, mask, calls


def _r7_count(logger: Logger) -> int:
    return sum(R7_MESSAGE in str(entry.msg) for entry in logger.entries)


def test_dense_root_fallback_skipped_above_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """(e) Above the limit: no hybr root, one R7 warning, init rejected; at the limit: root called, no warning."""
    problem = _two_generator_problem("PowerBalanceFullVectorized")
    problem.options.max_iter = 2
    _, _, _, calls = _unconverged_solve(monkeypatch, problem, limit_offset=-1)
    perturbed_snapshot: Dict[int, float] = dict(problem.init_guess)
    logger: Logger = Logger()
    with pytest.raises(RuntimeError):
        init_rms.run_rms_consistent_initialization(problem, problem.options, logger)
    assert calls == dict(least_squares=1, root=0) and _r7_count(logger) == 1

    problem.init_guess.clear()
    problem.init_guess.update(perturbed_snapshot)
    monkeypatch.setattr(init_rms, "DENSE_ROOT_MAX_UNKNOWNS", init_rms.DENSE_ROOT_MAX_UNKNOWNS + 1)
    calls.update(least_squares=0, root=0)
    logger = Logger()
    with pytest.raises(RuntimeError):
        init_rms.run_rms_consistent_initialization(problem, problem.options, logger)
    assert calls == dict(least_squares=1, root=1) and _r7_count(logger) == 0


def test_dense_root_warning_once_under_auto(monkeypatch: pytest.MonkeyPatch) -> None:
    """(e) Under Auto, PTC reaching the second finish_consistent still leaves exactly one R7 warning."""
    problem = _two_generator_problem("PowerBalanceFullVectorized")
    problem.options.max_iter = 2
    monkeypatch.setattr(problem.options, "initialization_method", RmsInitializationMethod.Auto)
    unknown_vars, residual_eqs, mask, calls = _unconverged_solve(monkeypatch, problem, limit_offset=-1)
    logger: Logger = Logger()
    converged: bool = init_rms._solve_initialization_problem(
        problem=problem, unknown_vars=unknown_vars, residual_eqs=residual_eqs,
        state_equilibrium_mask=np.ones(len(unknown_vars)), x=problem.get_x0().copy(), dx=problem.get_dx0().copy(),
        runtime_params=problem.get_eventparams0().copy(),
        constant_params=init_rms._build_constant_param_array(problem), logger=logger)
    assert not converged
    assert calls == dict(least_squares=2, root=0) and _r7_count(logger) == 1
