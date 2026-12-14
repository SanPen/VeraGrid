"""Exercise implicit RMS small-signal analysis through real model compilation."""

import numpy as np
import pytest
import scipy.sparse as sp

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.problems.rms_problem_phasor import RmsProblemPhasor
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.SmallSignalStabilityRms.small_signal_driver import (
    run_dense_small_signal_stability,
)
from VeraGridEngine.Utils.Sparse.csc_numba import Csc
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from tests.RMS.test_rms_problem_block_hierarchy_diffvars import _build_minimal_pf_grid_with_generator
from tests.RMS.test_rms_terminal_power_assembly import build_current_balance_load_case


def _build_ssa_problem(model: Block, use_phasor: bool) -> RmsProblemDae | RmsProblemPhasor:
    """Compile a model inside an electrical network for descriptor analysis.

    :param model: Dynamic block with zero electrical injections.
    :param use_phasor: Select rectangular current balance instead of scalar DAE.
    :return: Compiled problem with its power-flow operating point.
    """
    grid: MultiCircuit
    power_flow: PowerFlowResults
    if use_phasor:
        # Phasor assembly needs rectangular bus voltages and a current-balance
        # network; retain its voltage boundary around the same dynamic model.
        grid, power_flow = build_current_balance_load_case(
            powers=tuple(), system_base=100.0, nominal_ratio=1.0,
        )
        boundary: Block = grid.generators[0].rms_model
        grid.generators[0].rms_model = Block(
            children=list((boundary, model)), out_vars=boundary.out_vars,
            external_mapping=boundary.external_mapping,
        )
    else:
        grid, power_flow = _build_minimal_pf_grid_with_generator(model)
    assert power_flow.converged
    problem: RmsProblemDae | RmsProblemPhasor
    if use_phasor:
        problem = RmsProblemPhasor(
            grid=grid, pf_results=power_flow,
            options=RmsOptions(use_block_string_cache=False),
        )
    else:
        problem = RmsProblemDae(
            grid=grid, pf_results=power_flow,
            options=RmsOptions(use_block_string_cache=False),
        )
    problem.set_events_group(None)
    return problem


@pytest.mark.parametrize("use_phasor", (False, True))
def test_compiled_implicit_dae_ssa_matches_analytic_modes(use_phasor: bool) -> None:
    """Recover descriptor modes with state and algebraic derivative columns.

    :param use_phasor: Exercise the phasor formulation instead of scalar DAE.
    :return: None.
    """
    # Keep electrical injections zero so the embedded dynamics have an
    # independent analytic spectrum while exercising the real RMS grid path.
    factory: VarFactory = VarFactory()
    voltage: Var = factory.add_var("Vm")
    angle: Var = factory.add_var("Va")
    active_power: Var = factory.add_var("P")
    reactive_power: Var = factory.add_var("Q")
    state: Var = factory.add_var("x")
    algebraic: Var = factory.add_var("z")
    derivative: Var = factory.add_diff_var("dz", base_var=algebraic)
    model: Block = Block(
        name="Implicit descriptor dynamics",
        state_vars=list((state,)),
        state_eqs=list((-2.0 * state + 0.5 * derivative,)),
        algebraic_vars=list((active_power, reactive_power, algebraic)),
        algebraic_eqs=list((active_power, reactive_power,
                            state - algebraic - 2.0 * derivative)),
        diff_vars=list((derivative,)),
        in_vars=list((voltage, angle)),
        out_vars=list((active_power, reactive_power)),
        init_eqs=dict(((state, Const(0.0)), (algebraic, Const(0.0)),
                       (active_power, Const(0.0)), (reactive_power, Const(0.0)))),
    )
    # No derivative is declared for x: its ordinary state derivative must
    # coexist with the derivative explicitly declared for the algebraic z.
    assert state.diff_var is None
    problem: RmsProblemDae | RmsProblemPhasor = _build_ssa_problem(model, use_phasor)
    values: np.ndarray = problem.get_x0()
    derivatives: np.ndarray = problem.get_dx0()
    assert problem.get_diff_var_number() > 0

    # The descriptor equations are M u' = A u, with
    # M = [[1, -1/2], [0, 2]], A = [[-2, 0], [1, -1]].
    # Their characteristic polynomial is 2*lambda**2 + 4.5*lambda + 2.
    state_index: int = problem._uid2idx_vars[state.uid]
    algebraic_index: int = problem._uid2idx_vars[algebraic.uid]
    indices: np.ndarray = np.array((state_index, algebraic_index), dtype=int)
    # Equation rows follow model assembly order, independently of variable
    # columns; locate the constraint rather than assuming those orders match.
    constraint_row: int = -1
    equation_index: int
    equation: object
    for equation_index, equation in enumerate(problem._algebraic_eqs):
        if equation is model.algebraic_eqs[2]:
            constraint_row = problem.get_states_number() + equation_index
        else:
            pass
    assert constraint_row >= 0
    rows: np.ndarray = np.array((0, constraint_row), dtype=int)
    raw_mass: np.ndarray | sp.csc_matrix | Csc = -problem.get_E_matrix(values, derivatives)
    mass: np.ndarray = raw_mass.toarray() if (isinstance(raw_mass, Csc) or sp.issparse(raw_mass)) else raw_mass
    np.testing.assert_allclose(mass[np.ix_(rows, indices)],
                               np.array(((1.0, -0.5), (0.0, 2.0))))
    # Check the static Jacobian directly so matching modes cannot conceal
    # compensating errors between the descriptor matrices.
    static_matrix: np.ndarray = problem.get_static_state_matrix(values, derivatives).toarray()
    np.testing.assert_allclose(static_matrix[np.ix_(rows, indices)],
                               np.array(((-2.0, 0.0), (1.0, -1.0))), atol=1e-9)
    eigenvalues: np.ndarray = run_dense_small_signal_stability(problem, values, derivatives)[0]
    finite_modes: np.ndarray = eigenvalues[np.isfinite(eigenvalues)]
    expected: np.ndarray = np.roots(np.array((2.0, 4.5, 2.0)))
    np.testing.assert_allclose(np.sort_complex(finite_modes), np.sort_complex(expected),
                               rtol=1e-6, atol=1e-6)


@pytest.mark.parametrize("use_phasor", (False, True))
@pytest.mark.parametrize("reverse_declarations", (False, True))
def test_coupled_implicit_dae_ssa_with_interleaved_algebraics(
        use_phasor: bool, reverse_declarations: bool) -> None:
    """Check coupled descriptor rows independently of variable and derivative order.

    :param use_phasor: Select phasor or scalar DAE assembly.
    :param reverse_declarations: Reverse variable and derivative declarations.
    :return: None.
    """
    factory: VarFactory = VarFactory()
    voltage: Var = factory.add_var("Vm")
    angle: Var = factory.add_var("Va")
    active_power: Var = factory.add_var("P")
    reactive_power: Var = factory.add_var("Q")
    first_state: Var = factory.add_var("x1")
    second_state: Var = factory.add_var("x2")
    first_dynamic: Var = factory.add_var("z1")
    second_dynamic: Var = factory.add_var("z2")
    constraint: Var = factory.add_var("w")
    first_derivative: Var = factory.add_diff_var("dz1", base_var=first_dynamic)
    second_derivative: Var = factory.add_diff_var("dz2", base_var=second_dynamic)
    # Interleave ordinary constraints and derivative-bearing algebraic variables.
    # Reverse only declarations, keeping equation order fixed to expose any
    # assumption that equation rows, variable columns and derivative slots align.
    algebraics: list[Var] = list((active_power, first_dynamic, constraint,
                                  second_dynamic, reactive_power))
    differential_variables: list[Var] = list((second_derivative, first_derivative))
    if reverse_declarations:
        algebraics.reverse()
        differential_variables.reverse()
    else:
        pass
    constraint_equation: Expr = constraint - first_state - 2.0 * second_dynamic
    first_dynamic_equation: Expr = (
        first_state - first_dynamic - 2.0 * first_derivative + 0.3 * second_derivative)
    second_dynamic_equation: Expr = (
        second_state - 3.0 * second_dynamic - 0.4 * first_derivative - 1.5 * second_derivative)
    model: Block = Block(
        name="Coupled implicit descriptor dynamics",
        state_vars=list((first_state, second_state)),
        state_eqs=list((
            -2.0 * first_state + 0.2 * second_state + 0.5 * first_derivative
            + 0.1 * second_derivative + 0.25 * constraint,
            first_state - 4.0 * second_state - 0.2 * first_derivative
            + 0.3 * second_derivative - 0.1 * constraint,
        )),
        algebraic_vars=algebraics,
        algebraic_eqs=list((active_power, constraint_equation,
                            first_dynamic_equation, reactive_power, second_dynamic_equation)),
        diff_vars=differential_variables,
        in_vars=list((voltage, angle)), out_vars=list((active_power, reactive_power)),
        init_eqs=dict((variable, Const(0.0)) for variable in
                      (first_state, second_state, first_dynamic, second_dynamic,
                       constraint, active_power, reactive_power)),
    )
    problem: RmsProblemDae | RmsProblemPhasor = _build_ssa_problem(model, use_phasor)
    values: np.ndarray = problem.get_x0()
    derivatives: np.ndarray = problem.get_dx0()
    # Select physical coordinates by identity rather than by sorted positions.
    columns: np.ndarray = np.array(tuple(problem._uid2idx_vars[variable.uid] for variable in
                                         (first_state, second_state, first_dynamic,
                                          second_dynamic, constraint)), dtype=int)
    equation_rows: dict[int, int] = dict(
        (equation.uid, problem.get_states_number() + index)
        for index, equation in enumerate(problem._algebraic_eqs))
    rows: np.ndarray = np.array((0, 1, equation_rows[first_dynamic_equation.uid],
                                 equation_rows[second_dynamic_equation.uid],
                                 equation_rows[constraint_equation.uid]), dtype=int)
    # Independently specified physical matrices include the static constraint.
    # Checking every global column of these rows also rules out leaked electrical
    # couplings and misplaced derivative contributions.
    expected_mass: np.ndarray = np.zeros((5, values.size))
    expected_mass[:, columns] = np.array((
        (1., 0., -.5, -.1, 0.), (0., 1., .2, -.3, 0.),
        (0., 0., 2., -.3, 0.), (0., 0., .4, 1.5, 0.), (0., 0., 0., 0., 0.),
    ))
    expected_static: np.ndarray = np.zeros((5, values.size))
    expected_static[:, columns] = np.array((
        (-2., .2, 0., 0., .25), (1., -4., 0., 0., -.1),
        (1., 0., -1., 0., 0.), (0., 1., 0., -3., 0.), (-1., 0., 0., -2., 1.),
    ))
    raw_mass: np.ndarray | sp.csc_matrix | Csc = -problem.get_E_matrix(values, derivatives)
    mass: np.ndarray = raw_mass.toarray() if (isinstance(raw_mass, Csc) or sp.issparse(raw_mass)) else raw_mass
    static_matrix: np.ndarray = problem.get_static_state_matrix(values, derivatives).toarray()
    np.testing.assert_allclose(mass[rows, :], expected_mass, atol=1e-12)
    np.testing.assert_allclose(static_matrix[rows, :], expected_static, atol=1e-9)
    # Eliminate w = x1 + 2*z2 analytically and solve the resulting four-state
    # system without using either matrix assembled by the RMS implementation.
    reduced_mass: np.ndarray = np.array((
        (1., 0., -.5, -.1), (0., 1., .2, -.3),
        (0., 0., 2., -.3), (0., 0., .4, 1.5),
    ))
    reduced_static: np.ndarray = np.array((
        (-1.75, .2, 0., .5), (.9, -4., 0., -.2),
        (1., 0., -1., 0.), (0., 1., 0., -3.),
    ))
    expected_modes: np.ndarray = np.linalg.eigvals(np.linalg.solve(reduced_mass, reduced_static))
    modes: np.ndarray = run_dense_small_signal_stability(problem, values, derivatives)[0]
    finite_modes: np.ndarray = modes[np.isfinite(modes)]
    np.testing.assert_allclose(np.sort_complex(finite_modes), np.sort_complex(expected_modes),
                               rtol=1e-6, atol=1e-6)
