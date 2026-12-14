# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""An explicit initial value read from a cycle-rejected default is reported, never used silently.

A declared init such as ``inc(x) = yo`` where the model also states ``yo = x`` closes a cycle; the explicit
initializer rejects the direct assignment of ``yo`` and evaluates ``x`` from the work-vector default. These
tests pin the recording of that rejection, the marking of every value derived from it (also across models
initialized one after another) and the warning naming the device, without any value changing.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pytest

import VeraGridEngine
from VeraGridEngine.api import power_flow
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.enumerations import RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized_numba_comp import (
    RmsProblemDaeFullVec as CompiledFullVectorizedRmsProblem,
)
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_numba_comp import RmsProblemDae as CompiledRmsProblemDae
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms)
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_terminal_power_assembly import (build_current_balance_load_case,
                                                        build_supported_vectorized_ac_load_case)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.explicit_initialization_symbolic import (
    CircularInitializationReport,
    ExplicitInitializationResult,
    add_direct_algebraic_init_dependencies,
    add_resolvable_direct_algebraic_initializers,
    build_explicit_init_graph,
    build_symbolic_vector_single_equation_compiler,
    init_explicit_common,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, VarType

GuessDict = Dict[int, float | int | complex | None]


def _lag(with_equilibrium: bool = True) -> Tuple[Block, Var, Var, Var]:
    """Bypassable lag with the circular declared init of the DGS filter: x' = (yi - x)/T, yo = x, inc(x) = yo.

    :param with_equilibrium: Whether the state equation can resolve the circular initializer.
    :return: The block, its state x, its output yo and its input yi.
    """
    x: Var = Var("lag_x")
    yo: Var = Var("lag_yo")
    yi: Var = Var("lag_yi")
    # A zero derivative gives the initializer no independent value for x.
    state_equation: Expr | Const = (yi - x) / Const(0.05) if with_equilibrium else Const(0.0)
    block: Block = Block(state_vars=[x], state_eqs=[state_equation], algebraic_vars=[yo, yi],
                         algebraic_eqs=[yo - x, yi - Const(0.7)], init_eqs={x: yo}, name="circular lag")
    return block, x, yo, yi


def _run(block: Block, system: List[Var], report: CircularInitializationReport | None, device_name: str = "",
         init_guess: GuessDict | None = None, parameters: List[Var] | None = None,
         event_values: GuessDict | None = None) -> ExplicitInitializationResult:
    """Run the common explicit initializer on one block with an explicit system layout.

    :param block: Model to initialize.
    :param system: System state and algebraic variables in column order.
    :param report: Problem-wide report, or None for the untracked path.
    :param device_name: Name of the device owning the block.
    :param init_guess: Problem-wide guesses, updated in place on success.
    :param parameters: Runtime parameters in column order.
    :param event_values: Resolved runtime-parameter values, updated in place on success.
    :return: The explicit initialization result.
    """
    guesses: GuessDict = dict() if init_guess is None else init_guess
    runtime: List[Var] = list() if parameters is None else parameters
    names: Dict[int, str] = dict((var.uid, f"x[{i}]") for i, var in enumerate(system))
    names.update((var.uid, f"event_params[{i}]") for i, var in enumerate(runtime))
    return init_explicit_common(
        mdl=block, sys_vars=dict((var.uid, var) for var in system), sys_diff_vars=dict(),
        variable_parameters=runtime, event_parameters_eqs=[Const(None) for _ in runtime], constant_parameters=list(),
        init_guess=guesses, event_param_init_dict=dict() if event_values is None else event_values,
        diff_init_guess=dict(), uid2idx_vars=dict((var.uid, i) for i, var in enumerate(system)), uid2idx_diff=dict(),
        uid2idx_params=dict(), uid2idx_event_params=dict((var.uid, i) for i, var in enumerate(runtime)),
        params_array=np.zeros(0, dtype=float),
        compile_single_equation=build_symbolic_vector_single_equation_compiler(
            compiler_names_dict=names, alias_names_dict=names, vars_name="x", diff_name="dx",
            event_params_name="event_params", params_name="params"),
        circular_init_report=report, device_name=device_name)


def _warnings(logger: Logger) -> List[Tuple[str, str, str]]:
    """Warnings of a logger as (message, device, value).

    :param logger: Logger to read.
    :return: One tuple per entry.
    """
    return [(entry.msg, entry.device, entry.value) for entry in logger.entries]


def test_direct_dependency_guard_records_the_rejected_variable() -> None:
    """The first guard records a direct assignment it rejects because it closes a cycle."""
    _, x, yo, _ = _lag()
    rejected: set[int] = set()
    init_vars: Dict[Var, Expr | Const] = {x: yo}
    add_direct_algebraic_init_dependencies(init_vars=init_vars, direct_initializers={yo: x},
                                           preserved_var_uids=set(), expression_vars_memo=dict(),
                                           cycle_rejected_uids=rejected)
    assert yo not in init_vars
    assert rejected == {yo.uid}


def test_resolvable_assignment_guard_records_the_rejected_variable() -> None:
    """The second guard records a direct assignment it rejects because it closes a cycle."""
    block, x, yo, _ = _lag()
    rejected: set[int] = set()
    init_vars: Dict[Var, Expr | Const] = {x: yo}
    add_resolvable_direct_algebraic_initializers(mdl=block, init_vars=init_vars, direct_initializers={yo: x},
                                                 preserved_var_uids=set(), expression_vars_memo=dict(),
                                                 cycle_rejected_uids=rejected)
    assert yo not in init_vars
    assert rejected == {yo.uid}


def test_state_reading_a_rejected_output_is_reported_with_its_device() -> None:
    """Report the device whose initial guess is replaced by the lag equilibrium.

    :return: None.
    """
    block, x, yo, yi = _lag()
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    result: ExplicitInitializationResult = _run(block, [x, yo, yi], report, device_name="Z01 Battery")
    assert result.converged
    assert result.init_guess[x.uid] == pytest.approx(0.7)
    assert _warnings(logger) == [("Explicit initial value reads a cycle-rejected default", "Z01 Battery",
                                  "lag_x <- lag_yo")]


def test_indirect_read_through_an_init_node_is_reported() -> None:
    """A state reaching the rejected output through another init entry is marked, and that entry too."""
    x: Var = Var("x")
    yo: Var = Var("yo")
    h: Var = Var("h")
    block: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[yo, h],
                         algebraic_eqs=[yo - x], init_eqs={x: h, h: yo}, name="indirect")
    logger: Logger = Logger()
    _run(block, [x, yo, h], CircularInitializationReport(logger), device_name="D")
    assert ("Explicit initial value reads a cycle-rejected default", "D", "x <- h") in _warnings(logger)
    assert ("Explicit initial values derived from a cycle-rejected default", "D", "algebraic h") in _warnings(logger)


@pytest.mark.parametrize(("with_equilibrium", "expected_reader_value"), ((False, 2.0), (True, 1.4)))
def test_later_model_warns_only_when_it_reads_the_default(
        with_equilibrium: bool, expected_reader_value: float) -> None:
    """Track a downstream reader of the circular output through initialization.

    :param with_equilibrium: Whether the lag can resolve the output before the reader runs.
    :param expected_reader_value: Initial value of the downstream state.
    :return: None.
    """
    lag: Block
    x: Var
    yo: Var
    yi: Var
    lag, x, yo, yi = _lag(with_equilibrium=with_equilibrium)
    z: Var = Var("z")
    reader: Block = Block(state_vars=[z], state_eqs=[Const(0.0)], init_eqs={z: Const(2.0) * yo}, name="reader")
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    guesses: GuessDict = dict()
    system: List[Var] = [x, yo, yi, z]
    _run(lag, system, report, "A", guesses)
    _run(reader, system, report, "B", guesses)
    assert guesses[z.uid] == pytest.approx(expected_reader_value)
    warning: tuple[str, str, str] = ("Explicit initial value reads a cycle-rejected default", "B", "z <- lag_yo")
    assert (warning in _warnings(logger)) is (not with_equilibrium)


def test_later_model_reading_a_marked_algebraic_output_is_reported() -> None:
    """A value marked in an earlier model (here an algebraic output out = x) stays a root later."""
    # With zero derivative, the circular output retains its default.
    x: Var = Var("x")
    yo: Var = Var("yo")
    out: Var = Var("out")
    lag: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[yo, out],
                       algebraic_eqs=[yo - x, out - x], init_eqs={x: yo}, name="lag with output")
    z: Var = Var("z")
    reader: Block = Block(state_vars=[z], state_eqs=[Const(0.0)], init_eqs={z: Const(2.0) * out}, name="reader")
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    guesses: GuessDict = dict()
    system: List[Var] = [x, yo, out, z]
    _run(lag, system, report, "A", guesses)
    assert guesses[out.uid] == 1.0
    _run(reader, system, report, "B", guesses)
    assert ("Explicit initial value reads a cycle-rejected default", "B", "z <- out") in _warnings(logger)


def test_held_value_reseeded_before_a_later_model_is_not_a_root() -> None:
    """A legitimate re-seed of a held value with a different value ends its taint."""
    # With zero derivative, the circular output retains its default.
    x: Var = Var("x")
    yo: Var = Var("yo")
    out: Var = Var("out")
    lag: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[yo, out],
                       algebraic_eqs=[yo - x, out - x], init_eqs={x: yo}, name="lag with output")
    z: Var = Var("z")
    reader: Block = Block(state_vars=[z], state_eqs=[Const(0.0)], init_eqs={z: Const(2.0) * out}, name="reader")
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    guesses: GuessDict = dict()
    system: List[Var] = [x, yo, out, z]
    _run(lag, system, report, "A", guesses)
    guesses[out.uid] = 0.7
    _run(reader, system, report, "B", guesses)
    assert all(device != "B" for _, device, _ in _warnings(logger))


def test_held_value_reseeded_with_the_same_value_stays_a_root() -> None:
    """Only a different value counts as a re-seed: the committed default still taints its readers."""
    # With zero derivative, the circular output retains its default.
    x: Var = Var("x")
    yo: Var = Var("yo")
    out: Var = Var("out")
    lag: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[yo, out],
                       algebraic_eqs=[yo - x, out - x], init_eqs={x: yo}, name="lag with output")
    z: Var = Var("z")
    reader: Block = Block(state_vars=[z], state_eqs=[Const(0.0)], init_eqs={z: Const(2.0) * out}, name="reader")
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    guesses: GuessDict = dict()
    system: List[Var] = [x, yo, out, z]
    _run(lag, system, report, "A", guesses)
    guesses[out.uid] = 1.0
    _run(reader, system, report, "B", guesses)
    assert ("Explicit initial value reads a cycle-rejected default", "B", "z <- out") in _warnings(logger)


def test_held_value_evaluated_cleanly_by_a_later_model_is_released() -> None:
    """A held value that a later model evaluates without reading a root is no longer a root afterwards."""
    # With zero derivative, the circular output retains its default.
    x: Var = Var("x")
    yo: Var = Var("yo")
    out: Var = Var("out")
    lag: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[yo, out],
                       algebraic_eqs=[yo - x, out - x], init_eqs={x: yo}, name="lag with output")
    owner: Block = Block(algebraic_vars=[out], init_eqs={out: Const(1.0)}, name="clean owner of out")
    z: Var = Var("z")
    reader: Block = Block(state_vars=[z], state_eqs=[Const(0.0)], init_eqs={z: Const(2.0) * out}, name="reader")
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    guesses: GuessDict = dict()
    system: List[Var] = [x, yo, out, z]
    _run(lag, system, report, "A", guesses)
    _run(owner, system, report, "B", guesses)
    _run(reader, system, report, "C", guesses)
    assert all(device != "C" for _, device, _ in _warnings(logger))


def test_rejected_then_restored_variable_is_not_a_root() -> None:
    """A rejected assignment re-inserted by the seeded equipment boundary is evaluated, not defaulted.

    The output's init reaches the seed only through h, which the first guard adds; the first boundary pass therefore
    does not apply, the guard rejects seed = 2 out (it closes out -> h -> seed -> out) and the second boundary pass
    re-inserts it.
    """
    out: Var = Var("P_out")
    seed: Var = Var("seed")
    h: Var = Var("h")
    x: Var = Var("x")
    block: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[out, seed, h],
                         algebraic_eqs=[seed - Const(2.0) * out, h - seed], init_eqs={out: h, x: seed},
                         external_mapping={VarPowerFlowReferenceType.P: out}, name="seeded boundary")
    block.post_init_seed_eqs = {seed: Const(2.0) * out}
    rejected: set[int] = set()
    init_vars: Dict[Var, Expr | Const] = build_explicit_init_graph(block, preserved_var_uids={out.uid},
                                                                   cycle_rejected_uids=rejected)[0]
    assert rejected == {seed.uid} and seed in init_vars
    logger: Logger = Logger()
    guesses: GuessDict = {out.uid: 0.4}
    result: ExplicitInitializationResult = _run(block, [x, out, seed, h], CircularInitializationReport(logger), "D",
                                                guesses)
    assert result.converged and result.init_guess[x.uid] == 0.8
    assert _warnings(logger) == []


def test_pre_resolved_runtime_parameter_is_not_marked() -> None:
    """A runtime parameter whose value is already resolved is not evaluated, so it reads no default."""
    block, x, yo, yi = _lag()
    p: Var = Var("p")
    block.event_dict[p] = Const(3.0) * yo
    logger: Logger = Logger()
    _run(block, [x, yo, yi], CircularInitializationReport(logger), "D", parameters=[p], event_values={p.uid: 0.3})
    assert all("parameter p" not in value for _, _, value in _warnings(logger))


def test_evaluated_runtime_parameter_reading_the_default_is_marked() -> None:
    """A runtime parameter evaluated from the rejected default is named with its kind."""
    block, x, yo, yi = _lag()
    p: Var = Var("p")
    block.event_dict[p] = Const(3.0) * yo
    logger: Logger = Logger()
    _run(block, [x, yo, yi], CircularInitializationReport(logger), "D", parameters=[p])
    assert ("Explicit initial values derived from a cycle-rejected default", "D", "parameter p") in _warnings(logger)


def test_non_circular_initialization_reports_nothing() -> None:
    """An init that reads only evaluated values is not reported."""
    x: Var = Var("x")
    u: Var = Var("u")
    block: Block = Block(state_vars=[x], state_eqs=[Const(0.0)], algebraic_vars=[u], algebraic_eqs=[u - Const(0.5)],
                         init_eqs={x: u}, name="plain")
    logger: Logger = Logger()
    _run(block, [x, u], CircularInitializationReport(logger), "D")
    assert _warnings(logger) == []


def test_report_changes_no_committed_value() -> None:
    """The same values are committed with and without the report."""
    block, x, yo, yi = _lag()
    plain: GuessDict = dict()
    tracked: GuessDict = dict()
    _run(block, [x, yo, yi], None, init_guess=plain)
    _run(block, [x, yo, yi], CircularInitializationReport(Logger()), "D", tracked)
    assert plain == tracked


def test_failed_explicit_initialization_reports_nothing() -> None:
    """Marks are handed to the report only when the explicit initialization succeeds."""
    x: Var = Var("x")
    yo: Var = Var("yo")
    s: Var = Var("s")
    block: Block = Block(state_vars=[x, s], state_eqs=[Const(0.0), Const(0.0)], algebraic_vars=[yo],
                         algebraic_eqs=[yo - x], init_eqs={x: yo, s: s + yo}, name="singular after a mark")
    logger: Logger = Logger()
    report: CircularInitializationReport = CircularInitializationReport(logger)
    result: ExplicitInitializationResult = _run(block, [x, yo, s], report, "D")
    assert not result.converged
    assert _warnings(logger) == []
    assert report.held_values() == dict()


def test_report_without_logger_keeps_its_warnings_and_raises_no_python_warning(recwarn) -> None:
    """Without a problem logger the report writes to a logger of its own and Python warnings stay silent."""
    block, x, yo, yi = _lag()
    _run(block, [x, yo, yi], CircularInitializationReport(None), "D")
    assert len(recwarn) == 0


def test_kinds_follow_the_variable_role() -> None:
    """VarType names the kind of each marked entry in the summary warning."""
    assert VarType.Algebraic.value == "algebraic" and VarType.Parameter.value == "parameter"


# ---------------------------------------------------------------------------------------------------------------------
# Problem classes
# ---------------------------------------------------------------------------------------------------------------------
PROBLEMS_DIR: Path = Path(VeraGridEngine.__file__).resolve().parent / "Simulations" / "Rms" / "problems"
PROBLEM_MODULES: Tuple[str, ...] = ("rms_problem_dae.py", "rms_problem_dae_full_vectorized.py",
                                    "rms_problem_dae_vectorized.py", "rms_problem_phasor.py",
                                    "rms_problem_dae_numba_comp.py", "rms_problem_dae_full_vectorized_numba_comp.py")
CLASSES: Tuple[str, ...] = ("PowerBalance", "PowerBalanceVectorized", "PowerBalanceFullVectorized", "CurrentBalance",
                            "Multilinear", "CompiledScalar", "CompiledFullVectorized")


def _device_lag(vf, tag: str) -> Block:
    """A circular lag with its own variables, to be appended to one device model.

    :param vf: Variable factory of the grid.
    :param tag: Suffix keeping the variables of each device distinct.
    :return: The lag block.
    """
    x: Var = vf.add_var(f"lag_x_{tag}")
    yo: Var = vf.add_var(f"lag_yo_{tag}")
    yi: Var = vf.add_var(f"lag_yi_{tag}")
    dx: Var = vf.add_diff_var(f"d_lag_x_{tag}", base_var=x)
    return Block(name="circular lag", state_vars=[x], state_eqs=[(yi - x) / Const(0.05)], algebraic_vars=[yo, yi],
                 algebraic_eqs=[yo - x, yi - Const(0.7)], diff_vars=[dx], init_eqs={x: yo})


def _build(kind: str, logger: Logger | None, singular_second: bool = False) -> RmsProblemTemplate:
    """Two same-template devices carrying a circular lag, in Explicit mode, for one problem class.

    :param kind: Problem class label.
    :param logger: Logger handed to the problem.
    :param singular_second: Give the second device a self-implicit init that cannot be solved.
    :return: The problem after construction (initial values computed).
    """
    options: RmsOptions = RmsOptions(initialization_method=RmsInitializationMethod.Explicit,
                                     use_block_string_cache=False)
    if kind in ("CurrentBalance", "Multilinear"):
        grid, _ = build_current_balance_load_case(((0.2, 0.04), (0.1, 0.02)), 2.0, 0.97)
        devices = list(grid.loads)
        for index, device in enumerate(devices):
            device.name = f"L{index + 1}"
            device.rms_model.children.append(_device_lag(grid.var_factory, device.name))
    else:
        grid, _ = build_supported_vectorized_ac_load_case()
        for name in ("G1", "G2"):
            machine: Generator = grid.add_generator(bus=grid.buses[1], api_obj=Generator(
                name=name, P=1.0, vset=1.0, Snom=100.0, x1=0.86138701, r1=0.3, freq=50.0))
            model: Block = get_complete_generator_template_rms(grid.var_factory).block
            model.children.append(_device_lag(grid.var_factory, name))
            set_rms_model(device=machine, model=model, var_factory=grid.var_factory)
        devices = list(grid.generators)[-2:]
    if singular_second:
        s: Var = grid.var_factory.add_var("singular_s")
        devices[1].rms_model.children.append(Block(name="singular", state_vars=[s], state_eqs=[Const(0.0)],
                                                   diff_vars=[grid.var_factory.add_diff_var("d_singular_s", base_var=s)],
                                                   init_eqs={s: s + Const(1.0)}))
    pf = power_flow(grid, scn_idx=0)
    assert pf.converged
    problem: RmsProblemTemplate
    if kind == "CompiledScalar":
        problem = CompiledRmsProblemDae(grid, options, pf, logger=logger)
    elif kind == "CompiledFullVectorized":
        problem = CompiledFullVectorizedRmsProblem(grid, options, pf, logger=logger)
    else:
        options.problem_type = RmsProblemTypes[kind]
        problem = build_rms_problem(grid, options, pf, logger=logger)
    return problem


@pytest.mark.parametrize("kind", CLASSES)
def test_every_problem_class_reports_each_device(kind: str) -> None:
    """Report each device and initialize both lags at equilibrium.

    :param kind: RMS problem class under test.
    :return: None.
    """
    logger: Logger = Logger()
    problem: RmsProblemTemplate = _build(kind, logger)
    entries: List[Tuple[str, str, str]] = [entry for entry in _warnings(logger)
                                           if entry[0] == "Explicit initial value reads a cycle-rejected default"]
    devices: List[str] = sorted(device for _, device, _ in entries)
    assert devices == (["L1", "L2"] if kind in ("CurrentBalance", "Multilinear") else ["G1", "G2"])
    for _, device, value in entries:
        assert value == f"lag_x_{device} <- lag_yo_{device}"
    x0: np.ndarray = problem.get_x0()
    for _, device, _ in entries:
        uid: int = next(var.uid for var in problem.state_vars if var.name == f"lag_x_{device}")
        assert x0[problem.uid2idx_vars[uid]] == pytest.approx(0.7)


@pytest.mark.parametrize("kind", ("PowerBalance", "CurrentBalance"))
def test_warning_survives_a_later_construction_failure(kind: str) -> None:
    """The first device's warning is already logged when the second device's explicit init fails."""
    logger: Logger = Logger()
    with pytest.raises(RuntimeError):
        _build(kind, logger, singular_second=True)
    first: str = "L1" if kind == "CurrentBalance" else "G1"
    assert any(device == first for _, device, _ in _warnings(logger))


def test_phasor_without_logger_reports_in_the_problem_logger(recwarn) -> None:
    """Phasor owns a logger when given none; the report writes there and raises no Python warning."""
    problem: RmsProblemTemplate = _build("CurrentBalance", None)
    assert ("Explicit initial value reads a cycle-rejected default", "L1", "lag_x_L1 <- lag_yo_L1") in \
        _warnings(problem.logger)
    assert not any(issubclass(item.category, RuntimeWarning) for item in recwarn)


def _pseudo_transient_branch(node: ast.AST, parents: Dict[ast.AST, ast.AST]) -> bool:
    """Whether a node sits in the body of a branch testing RmsInitializationMethod.PseudoTransient.

    :param node: Node to locate.
    :param parents: Child -> parent map of the module.
    :return: True inside such a branch.
    """
    child: ast.AST = node
    while child in parents:
        parent: ast.AST = parents[child]
        if (isinstance(parent, ast.If) and child in parent.body
                and "RmsInitializationMethod.PseudoTransient" in ast.unparse(parent.test)):
            return True
        child = parent
    return False


def test_every_explicit_branch_call_passes_the_report_and_the_device() -> None:
    """Structural pin: every explicit init outside the PseudoTransient branch is tracked with its device."""
    tracked: int = 0
    excluded: int = 0
    for name in PROBLEM_MODULES:
        tree: ast.Module = ast.parse((PROBLEMS_DIR / name).read_text(encoding="utf-8"))
        parents: Dict[ast.AST, ast.AST] = dict((child, parent) for parent in ast.walk(tree)
                                               for child in ast.iter_child_nodes(parent))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "init_explicit_common":
                keywords: Dict[str, str] = dict((k.arg, ast.unparse(k.value)) for k in node.keywords)
                if _pseudo_transient_branch(node, parents):
                    assert "circular_init_report" not in keywords, (name, node.lineno)
                    excluded += 1
                else:
                    expected: str = "device_name" if name == "rms_problem_phasor.py" else "elm.name"
                    assert keywords.get("circular_init_report") == "self._circular_init_report", (name, node.lineno)
                    assert keywords.get("device_name") == expected, (name, node.lineno)
                    tracked += 1
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                  and node.func.attr == "_run_explicit_initialization"):
                assert dict((k.arg, ast.unparse(k.value)) for k in node.keywords).get("device_name") == "elm.name"
    assert (tracked, excluded) == (17, 2)
