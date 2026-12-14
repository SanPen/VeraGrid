# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can see it at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Tuple

import numpy as np
import pytest

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, heaviside, sin
from VeraGridEngine.Utils.Symbolic.jit_compiler import StructuralExpressionContext, fingerprint_codegen_expr
from VeraGridEngine.Simulations.EMT.problems.emt_problem_dae import EmtProblemDae
from VeraGridEngine.Simulations.EMT.problems.emt_problem_template import EmtProblemTemplate
from VeraGridEngine.Simulations.EMT.solvers.StructuralVectorizedSolver import StructuralVectorizedSolver
from VeraGridEngine.Simulations.EMT.solvers import structural_compiled_solver as structural_compiled_solver_module
from VeraGridEngine.Simulations.EMT.solvers.structural_compiled_solver import (
    StructuralCompiledSolver,
    StructuralCompiledWarmupPolicy,
)
from VeraGridEngine.enumerations import DynamicIntegrationMethod

METHODS = [DynamicIntegrationMethod.DaeTrapezoidal, DynamicIntegrationMethod.DaeBackEuler,
           DynamicIntegrationMethod.DaeBDF2]
# Wall-clock fields differ between any two runs; every other runtime counter must match exactly.
CLOCK_STATS = {"method_transition_s"}
# Heaviside switching points: none of the six devices crosses the first; device 5 crosses the second.
NO_CROSSING_SWITCH: float = 0.25
CROSSING_SWITCH: float = 0.3


class OwnedEmtProblem(EmtProblemTemplate):
    """
    Minimal EMT problem whose variables are declared by named devices.
    """
    __slots__ = ["_owners"]

    def __init__(self, sys_block: Block, static_parameter_values_mapping: Dict[Var, Const],
                 owners: Dict[int, Any]) -> None:
        super().__init__(sys_block=sys_block, glob_time=Var("t_glob"),
                         static_parameter_values_mapping=static_parameter_values_mapping)
        self._owners: Dict[int, Any] = owners

    def get_variable_owners(self) -> Mapping[int, Any]:
        return MappingProxyType(self._owners)


def build_device_system(n_devices: int, switch: float) -> Tuple[Block, Dict[Var, Const], Dict[int, Any]]:
    """
    Build n devices of one template, each with its own parameter values, coupled by two network rows.

    Device k: d(x_k)/dt = -a_k * x_k + y_k + u_k and
              0 = y_k - b_k * sin(x_k) - m_k * heaviside(x_k - switch) - z,
    with u_k a continuous runtime parameter and m_k a mode parameter.
    With the test initial values and six devices, a 0.25 switch leaves devices 0-3 below and 4-5 above
    with no crossing, while a 0.3 switch is crossed by device 5 inside the simulated window.
    Network:  0 = z - c * (y_0 + ... + y_{n-1}) - w and 0 = w - c * z * z, two remainder rows of different shape.

    :param n_devices: Number of device instances.
    :param switch: Heaviside switching point of every device.
    :return: Unified block, static parameter values and variable-to-device ownership.
    """
    state_vars: List[Var] = list()
    diff_vars: List[Var] = list()
    state_eqs: List[Expr] = list()
    algebraic_vars: List[Var] = list()
    algebraic_eqs: List[Expr] = list()
    parameters: Dict[Var, Const] = dict()
    event_dict: Dict[Var, Expr] = dict()
    mode_dict: Dict[Var, Expr] = dict()
    owners: Dict[int, Any] = dict()
    z: Var = Var("z")
    w: Var = Var("w")
    c: Var = Var("c")
    parameters[c] = Const(0.1)
    y_sum: Expr = Const(0.0)
    k: int
    for k in range(n_devices):
        device: str = f"device_{k}"
        # Every device declares the same names; only UIDs and parameter values differ.
        x: Var = Var("x")
        y: Var = Var("y")
        a: Var = Var("a")
        b: Var = Var("b")
        u: Var = Var("u")
        m: Var = Var("m")
        parameters[a] = Const(1.0 + 0.25 * k)
        parameters[b] = Const(0.5 - 0.05 * k)
        event_dict[u] = Const(0.2 + 0.1 * k)
        mode_dict[m] = Const(0.05 * (k + 1))
        state_vars.append(x)
        diff_vars.append(Var("d_x", base_var=x))
        state_eqs.append(-a * x + y + u)
        algebraic_vars.append(y)
        algebraic_eqs.append(y - b * sin(x) - m * heaviside(x - Const(switch)) - z)
        owners[x.uid] = device
        owners[y.uid] = device
        y_sum = y_sum + y
    algebraic_vars.append(z)
    algebraic_eqs.append(z - c * y_sum - w)
    algebraic_vars.append(w)
    algebraic_eqs.append(w - c * z * z)
    owners[z.uid] = "network"
    owners[w.uid] = "network"
    block: Block = Block(name="Devices", state_vars=state_vars, state_eqs=state_eqs, diff_vars=diff_vars,
                         algebraic_vars=algebraic_vars, algebraic_eqs=algebraic_eqs, parameters=parameters,
                         event_dict=event_dict, mode_dict=mode_dict)
    block.unify_blocks()
    return block, dict(block.parameters), owners


def make_problem(n_devices: int, owned: bool, switch: float = NO_CROSSING_SWITCH) -> EmtProblemTemplate:
    block, static_values, owners = build_device_system(n_devices, switch)
    return OwnedEmtProblem(block, static_values, owners if owned else dict())


def make_solver(problem: EmtProblemTemplate, method: DynamicIntegrationMethod,
                warmup: StructuralCompiledWarmupPolicy) -> StructuralCompiledSolver:
    return StructuralCompiledSolver(problem=problem, t0=0.0, t_end=0.05, h=1e-3, method=method,
                                    pred_method=DynamicIntegrationMethod.OdeEuler, dense_threshold=0,
                                    verbose=False, auto_build=True, warmup_policy=warmup)


def simulate(solver: Any, problem: EmtProblemTemplate) -> Tuple[np.ndarray, np.ndarray]:
    n_vars: int = len(problem.get_state_vars()) + len(problem.get_algebraic_vars())
    x0: np.ndarray = np.linspace(0.1, 0.6, n_vars)
    dx0: np.ndarray = np.zeros(len(problem.get_diff_vars()))
    t, y, _, _, _ = solver.simulate(x0=x0, dx0=dx0, params0=problem.event_params_values.copy())
    return t, y


def counters(solver: StructuralCompiledSolver) -> Dict[str, float]:
    return {key: value for key, value in solver.get_last_runtime_stats().items() if key not in CLOCK_STATS}


def test_parameter_slots_give_namesake_devices_one_signature() -> None:
    """Two devices with different parameter entries differ by parameter identity, unless parameters are slots."""
    x0, x1, a0, a1 = Var("x"), Var("x"), Var("a"), Var("a")
    runtime_uids = {x0.uid, x1.uid}
    parameter_uids = {a0.uid, a1.uid}

    def fingerprint(expr: Expr, slot_parameters: bool) -> Tuple[str, List[Var]]:
        context = StructuralExpressionContext(runtime_uids, parameter_uids, slot_parameters=slot_parameters)
        return fingerprint_codegen_expr(expr, dict(), dict(), "", None, None, context), context.parameter_variables

    assert fingerprint(-a0 * x0, False)[0] != fingerprint(-a1 * x1, False)[0]
    first, first_parameters = fingerprint(-a0 * x0, True)
    second, second_parameters = fingerprint(-a1 * x1, True)
    assert first == second
    assert [p.uid for p in first_parameters] == [a0.uid]
    assert [p.uid for p in second_parameters] == [a1.uid]


def test_repeated_devices_share_one_template_kernel_whatever_their_count() -> None:
    """Two and six devices compile one device template; the two network rows go to the remainder."""
    kernel_names: List[List[str]] = list()
    n_devices: int
    for n_devices in (2, 6):
        solver = make_solver(make_problem(n_devices, owned=True), DynamicIntegrationMethod.DaeTrapezoidal,
                             StructuralCompiledWarmupPolicy.Off)
        stats = solver.get_backend_build_stats()
        assert stats["direct_residual_mode"] == 0.0
        assert stats["structural_templates"] == 1.0
        assert stats["remainder_rows"] == 2.0
        assembly = solver._residual_assembler.get_assembly()
        device_template = assembly.get_templates()[0]
        assert device_template.rows.shape == (n_devices, 2)
        assert device_template.parameter_indices.shape == (n_devices, 4)
        assert list(assembly.get_remainder_rows()) == [2 * n_devices, 2 * n_devices + 1]
        kernel_names.append(assembly.get_template_kernel_names())
    # The device kernel is the same generated function for any device count.
    assert kernel_names[0] == kernel_names[1]


@pytest.mark.parametrize("method", METHODS, ids=lambda m: m.name)
def test_template_kernels_reproduce_the_reference_solver(method: DynamicIntegrationMethod) -> None:
    """Device templates (machine code), equation templates and the vectorized solver give one trajectory."""
    owned_problem = make_problem(6, owned=True)
    plain_problem = make_problem(6, owned=False)
    reference_problem = make_problem(6, owned=False)
    owned = make_solver(owned_problem, method, StructuralCompiledWarmupPolicy.Full)
    plain = make_solver(plain_problem, method, StructuralCompiledWarmupPolicy.Full)
    reference = StructuralVectorizedSolver(problem=reference_problem, t0=0.0, t_end=0.05, h=1e-3, method=method,
                                           pred_method=DynamicIntegrationMethod.OdeEuler, dense_threshold=0,
                                           verbose=False, auto_vectorization=True)
    # Owned: one device template and the network rows; plain: the x and y equation templates and the network rows.
    assert owned.get_backend_build_stats()["structural_templates"] == 1.0
    assert plain.get_backend_build_stats()["structural_templates"] == 2.0
    assert owned.get_backend_build_stats()["remainder_rows"] == plain.get_backend_build_stats()["remainder_rows"] == 2.0

    t_owned, y_owned = simulate(owned, owned_problem)
    t_plain, y_plain = simulate(plain, plain_problem)
    t_reference, y_reference = simulate(reference, reference_problem)

    assert np.ptp(y_owned[:, 0]) > 1e-3  # the trajectory moves
    np.testing.assert_array_equal(t_owned, t_plain)
    np.testing.assert_allclose(y_owned, y_plain, rtol=0.0, atol=1e-12)
    assert counters(owned) == counters(plain)
    np.testing.assert_array_equal(t_owned, t_reference)
    np.testing.assert_allclose(y_owned, y_reference, rtol=1e-9, atol=1e-10)


@pytest.mark.parametrize("method", METHODS, ids=lambda m: m.name)
def test_template_kernels_match_the_direct_path_across_a_heaviside_crossing(
        method: DynamicIntegrationMethod, monkeypatch: pytest.MonkeyPatch) -> None:
    """Across a Heaviside crossing, device templates give the trajectory of the same solver without templates."""
    templated_problem = make_problem(6, owned=True, switch=CROSSING_SWITCH)
    templated = make_solver(templated_problem, method, StructuralCompiledWarmupPolicy.Full)
    assert templated.get_backend_build_stats()["direct_residual_mode"] == 0.0
    t_templated, y_templated = simulate(templated, templated_problem)

    def no_templates(equations: List[Expr], *args: Any) -> Tuple[List[Any], List[int]]:
        return list(), list(range(len(equations)))

    monkeypatch.setattr(structural_compiled_solver_module, "build_structural_templates", no_templates)
    direct_problem = make_problem(6, owned=True, switch=CROSSING_SWITCH)
    direct = make_solver(direct_problem, method, StructuralCompiledWarmupPolicy.Full)
    assert direct.get_backend_build_stats()["direct_residual_mode"] == 1.0
    t_direct, y_direct = simulate(direct, direct_problem)

    # Device 5's state starts below the switch and ends above it.
    assert y_direct[0, 5] < CROSSING_SWITCH < y_direct[-1, 5]
    np.testing.assert_array_equal(t_templated, t_direct)
    np.testing.assert_allclose(y_templated, y_direct, rtol=0.0, atol=1e-12)
    assert counters(templated) == counters(direct)


def test_template_residual_reports_a_division_by_zero_like_the_direct_path() -> None:
    """A division by zero inside a template kernel raises the direct path's structural diagnostic."""
    state_vars: List[Var] = list()
    diff_vars: List[Var] = list()
    state_eqs: List[Expr] = list()
    parameters: Dict[Var, Const] = dict()
    owners: Dict[int, Any] = dict()
    k: int
    for k in range(3):
        x: Var = Var("x")
        a: Var = Var("a")
        parameters[a] = Const(1.0 + k)
        state_vars.append(x)
        diff_vars.append(Var("d_x", base_var=x))
        state_eqs.append(a / (x - Const(1.0)))
        owners[x.uid] = f"device_{k}"
    block: Block = Block(name="Divisions", state_vars=state_vars, state_eqs=state_eqs, diff_vars=diff_vars,
                         parameters=parameters)
    block.unify_blocks()
    problem = OwnedEmtProblem(block, dict(block.parameters), owners)
    # Machine code raises on a zero divisor, as the direct path relies on; NumPy scalars would return inf.
    solver = make_solver(problem, DynamicIntegrationMethod.DaeBackEuler, StructuralCompiledWarmupPolicy.Full)
    assert solver.get_backend_build_stats()["direct_residual_mode"] == 0.0
    params = np.array([float(v.value) for v in problem.get_parameters_values()], dtype=np.float64)
    states = np.array([0.0, 0.5, 0.0], dtype=np.float64)
    states[problem.get_var_idx(state_vars[1])] = 1.0
    history = np.zeros(3, dtype=np.float64)
    with pytest.raises(ZeroDivisionError, match="StructuralCompiled residual evaluation failed with division by zero"):
        solver._residual_assembler.evaluate(states, params, history, history, 1e-3, history, np.zeros(3))


def test_emt_problem_dae_exposes_device_ownership_read_only() -> None:
    """The DAE problem lends the ownership recorded while registering device models, read-only."""
    problem: EmtProblemDae = EmtProblemDae.__new__(EmtProblemDae)
    device = object()
    problem._vars2device = {11: device}
    owners = problem.get_variable_owners()
    assert owners[11] is device
    with pytest.raises(TypeError):
        owners[12] = device  # type: ignore[index]
    problem._vars2device[13] = device
    assert owners[13] is device
