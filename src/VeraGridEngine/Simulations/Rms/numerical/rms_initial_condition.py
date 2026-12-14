# SPDX-License-Identifier: MPL-2.0
"""Share exact initial-residual matching across RMS time integrators."""

from numba import njit

from VeraGridEngine.basic_structures import Vec


@njit(cache=True, fastmath=False, error_model="numpy")
def matches_initial_residual(residual: Vec, initial_equations: Vec,
                             h: float, state_count: int) -> bool:
    """Compare the existing defect with the initial equations without allocations.

    :param residual: Already evaluated local integration defect.
    :param initial_equations: Fixed raw equations after initial projection.
    :param h: Current local timestep, including event subdivisions.
    :param state_count: Number of differential rows requiring timestep scaling.
    :return: Whether every residual entry matches its initialized value exactly.
    """
    # Apply the same discretization as the residual evaluator, so local timestep
    # changes do not appear as physical departures from the initial condition.
    row: int
    for row in range(residual.size):
        expected: float
        if row < state_count:
            expected = -h * initial_equations[row]
        else:
            expected = initial_equations[row]
        if residual[row] != expected:
            return False
        else:
            pass
    return True
