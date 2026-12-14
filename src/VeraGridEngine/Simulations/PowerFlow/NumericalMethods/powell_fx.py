# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import time
from typing import Tuple
import numba as nb
import numpy as np
# old: from VeraGridEngine.Utils.Sparse.sparse_solve import get_linear_solver
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_formulation_template import PfFormulationTemplate
# old: from VeraGridEngine.Utils.Sparse.csc2 import mat_to_scipy
from VeraGridEngine.Utils.Sparse.csc2 import (
    CscTuple,
    CluLinearSolver,
    solve_csc_tuple_with_fallback,
    csc_matvec_ff,
    csc_matvec_transpose_ff,
)
from VeraGridEngine.basic_structures import Logger, Vec
from VeraGridEngine.Utils.NumericalMethods.common import norm


@nb.njit(cache=True)
def powell_steepest_descent_numba(J: CscTuple, g: Vec) -> Tuple[float, Vec]:
    """Compute Powell's steepest-descent step ``(alpha, -alpha * g)`` in a single Numba pass.

    :param J: Square real strict CSC Jacobian tuple ``(m, n, indices, indptr, data)``.
    :param g: Gradient vector ``J^T @ f`` of length ``n``.
    :return: Tuple ``(alpha, hsd)`` where ``alpha = (g @ g) / ((J @ g) @ (J @ g))``.
    """
    g_proy: Vec = csc_matvec_ff(J, g)
    alpha: float = (g @ g) / (g_proy @ g_proy)
    hsd: Vec = -alpha * g
    return alpha, hsd

# Powell dogleg solver operating directly on strict CSC tuples: blends the Newton direction
# (for fast local quadratic convergence) with the Cauchy steepest-descent step (for robustness
# far from the solution) without ever leaving native Numba kernels.


@nb.njit(cache=True)
def compute_beta(a: Vec, b: Vec, delta: float):
    """
    compute the beta parameter
    :param a: alpha + hsd
    :param b: hgn
    :param delta: trust region
    :return: beta value
    """
    ba = b - a
    c = a @ ba
    norm2_a = a @ a
    norm2_ba = ba @ ba
    delta2_norm2a = delta * delta - norm2_a
    if c <= 0.0:
        return (-c + np.sqrt(c * c + norm2_ba * delta2_norm2a)) / norm2_ba
    else:
        return delta2_norm2a / (c + np.sqrt(c * c + norm2_ba * delta2_norm2a))


@nb.njit(cache=True)
def compute_hdl(hgn: Vec, hsd: Vec, g: Vec, alpha: float, delta: float, f_error: float) -> Tuple[Vec, float]:
    """
    Compute the Hdl vector
    :param hgn: Hgn vector
    :param hsd: Hsd vector
    :param g: g vector
    :param alpha: alpha parameter
    :param delta: delta parameter (trust region size)
    :param f_error: error of the function top optimize
    :return: Hdl Vector, L(0) - L(hdl)
    """
    if norm(hgn) <= delta:
        return hgn, f_error
    elif norm(hsd * alpha) >= delta:
        hdl = (delta / norm(hsd)) * hsd
        val = (delta * (2 * norm(alpha * g) - delta)) / (2 * alpha)
        return hdl, val
    else:
        beta = compute_beta(a=hsd * alpha, b=hgn, delta=delta)
        hdl = alpha * hsd + beta * (hgn - alpha * hsd)
        val = 0.5 * alpha * (1.0 - beta) ** 2 + (g @ g) + beta * (2.0 - beta) * f_error
        return hdl, val


def powell_fx(problem: PfFormulationTemplate,
              tol: float = 1e-6,
              max_iter: int = 10,
              trust: float = 1.0,
              verbose: int = 0,
              logger: Logger = Logger()) -> NumericPowerFlowResults:
    """
    Powell's Dog leg algorithm to solve:

        min: error(f(x))
        s.t.
            f(x) = 0

    From METHODS FOR NON-LINEAR LEAST SQUARES PROBLEMS by K. Madsen, H.B. Nielsen, O. Tingleff

    :param problem: PfFormulationTemplate
    :param tol: Error tolerance
    :param max_iter: Maximum number of iterations
    :param trust: trust amount in the derivative length correctness
    :param verbose:  Display console information
    :param logger: Logger instance
    :return: ConvexMethodResult
    """
    start = time.time()

    # get the initial point
    x = problem.var2x()

    if len(x) == 0:
        # if the length of x is zero, means that there's nothing to solve
        # for instance there might be a single node that is a slack node
        return problem.get_solution(elapsed=time.time() - start, iterations=0)

    delta = trust
    f_error, converged, x, f = problem.update(x, update_controls=False)

    if problem.converged:
        return problem.get_solution(elapsed=time.time() - start, iterations=0)

    else:

        # problem.Jacobian() returns a strict CscTuple (m, n, indices, indptr, data).
        J: CscTuple = problem.Jacobian()

        if J[0] != J[1]:
            logger.add_error("Jacobian not square, check the controls!", "Powell")
            return problem.get_solution(elapsed=time.time() - start, iterations=0)

        if J[0] != len(f):
            logger.add_error("Jacobian and residuals have different sizes!", "Powell",
                             value=len(f), expected_value=J[0])
            return problem.get_solution(elapsed=time.time() - start, iterations=0)

        # Compute the Cauchy gradient g = J^T f directly from the Jacobian columns without transposing J.
        g = csc_matvec_transpose_ff(J, f)

        iteration = 0
        error_evolution = np.zeros(max_iter + 1)

        # save the error evolution
        error_evolution[iteration] = f_error

        if verbose > 0:
            print(f'It {iteration}, error {f_error}, converged {converged}, x {x}, dx not computed yet')

        # Keep one linear solver across trust-region steps because J keeps the same sparsity pattern.
        clu_solver: CluLinearSolver = CluLinearSolver()

        while not converged and iteration < max_iter:

            # update iteration counter
            iteration += 1

            # Compute step-length alpha and steepest-descent step h_sd = -alpha * g in one Numba pass (3.19).
            alpha, hsd = powell_steepest_descent_numba(J, g)

            if verbose > 0:
                print('-' * 200)
                print(f'Iter: {iteration}')
                print('-' * 200)

            # compute update step
            try:

                # Solve the Gauss-Newton step J * h_gn = -f with CLU Numba (falling back on singularity).
                hgn, ok = solve_csc_tuple_with_fallback(J, -f, clu_solver)
                if not ok:
                    logger.add_error(f"Powell's system matrix is singular @iter {iteration}:")
                    return problem.get_solution(elapsed=time.time() - start, iterations=iteration)
                else:
                    pass

            except RuntimeError:
                logger.add_error(f"Powell's system matrix is singular @iter {iteration}:")
                return problem.get_solution(elapsed=time.time() - start, iterations=iteration)

            # compute hdl (3.20)
            hdl, L0_Lhdl = compute_hdl(hgn=hgn, hsd=hsd, g=g, alpha=alpha, delta=delta, f_error=f_error)

            if verbose > 1:
                print("J:\n", problem.get_jacobian_df(J))
                print("F:\n", problem.get_f_df(f))
                print("dx:\n", problem.get_x_df(hgn))

            # tol2 = tol * (norm(x) + tol)
            update_controls = f_error < problem.options.controls_start_tolerance
            f_error_new, converged, x, f = problem.update(x + hdl, update_controls=update_controls)

            rho = (f_error - f_error_new) / L0_Lhdl if L0_Lhdl > 0 else -1.0

            if rho > 0.0 or len(f) != J[0]:
                # Refresh Jacobian in native CscTuple format without scipy conversion
                J = problem.Jacobian()

                if J[0] != J[1]:
                    logger.add_error("Jacobian not square, check the controls!", "Powell")
                    return problem.get_solution(elapsed=time.time() - start, iterations=iteration)

                if J[0] != len(f):
                    logger.add_error("Jacobian and residuals have different sizes!", "Powell",
                                     value=len(f), expected_value=J[0])
                    return problem.get_solution(elapsed=time.time() - start, iterations=iteration)

                # Recompute g = J^T @ f in Numba after the Jacobian refresh
                g = csc_matvec_transpose_ff(J, f)
                f_error = f_error_new

            elif rho > 0.75:
                delta = max(delta, 3.0 * norm(hdl))

            elif rho < 0.25:
                delta *= 0.5

            else:
                raise Exception(f'Unhandled rho {rho}')

            # save the error evolution
            error_evolution[iteration] = f_error

            if verbose > 0:
                if verbose == 1:
                    print(f'It {iteration}, error {f_error}, converged {converged}, x {x}, dx {hdl}')
                else:
                    print(f'error {f_error}, converged {converged}, x {x}, dx {hdl}')

    return problem.get_solution(elapsed=time.time() - start, iterations=iteration)
