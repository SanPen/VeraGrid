# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""Preserve scalar f/g block interfaces using the single batched evaluator."""

from collections.abc import Callable
from enum import IntEnum
from functools import partial

import numpy as np
from VeraGridEngine.Utils.Sparse.csc_numba import Csc

from VeraGridEngine.Simulations.Rms.numerical.rms_ad_backend_numba_comp import RmsEquationAdEvaluator


class RmsScalarRows(IntEnum):
    """Select differential or algebraic rows/columns in global ordering."""

    STATE = 0
    ALGEBRAIC = 1


def _evaluate_scalar_residual_block(
        evaluator: RmsEquationAdEvaluator,
        row_slice: slice,
        output: np.ndarray,
        values: np.ndarray,
        derivatives: np.ndarray,
        runtime: np.ndarray,
        constants: np.ndarray,
) -> np.ndarray:
    """Evaluate raw equations into a persistent slice output buffer.

    :param evaluator: Shared batched scalar owner.
    :param row_slice: Global row slice to extract.
    :param output: Preallocated output vector for the slice.
    :param values: Candidate state/algebraic values.
    :param derivatives: RMS derivative values.
    :param runtime: Runtime parameters.
    :param constants: Constant parameters.
    :return: Selected f or g vector.
    """
    output[:] = evaluator.evaluate_raw_residual(values, derivatives, runtime, constants)[row_slice]
    return output


def _evaluate_scalar_jacobian_block(
        evaluator: RmsEquationAdEvaluator,
        row_slice: slice,
        col_slice: slice,
        values: np.ndarray,
        derivatives: np.ndarray,
        runtime: np.ndarray,
        constants: np.ndarray,
        h: float,
) -> Csc:
    """Return a CSC block of the shared raw Jacobian.

    :param evaluator: Shared batched scalar owner.
    :param row_slice: Global row slice to extract.
    :param col_slice: Global column slice to extract.
    :param values: Candidate state/algebraic values.
    :param derivatives: RMS derivative values.
    :param runtime: Runtime parameters.
    :param constants: Constant parameters.
    :param h: Existing RMS derivative-chain step.
    :return: Selected raw Jacobian block.
    """
    matrix: Csc = evaluator.evaluate_raw_jacobian(values, derivatives, runtime, constants, h)
    return matrix[row_slice, col_slice]


def make_scalar_residual_fn(
        evaluator: RmsEquationAdEvaluator,
        state_count: int,
        algebraic_count: int,
        rows: RmsScalarRows,
) -> Callable[[np.ndarray, np.ndarray, np.ndarray, np.ndarray], np.ndarray]:
    """Create a four-argument residual evaluator for the selected raw f/g row range.

    :param evaluator: Shared batched scalar owner.
    :param state_count: Number of differential equations.
    :param algebraic_count: Number of algebraic equations.
    :param rows: Row family to expose.
    :return: Callable matching the scalar residual interface.
    """
    row_slice: slice = slice(0, state_count) if rows == RmsScalarRows.STATE else slice(state_count, None)
    output: np.ndarray = np.empty(state_count if rows == RmsScalarRows.STATE else algebraic_count)
    return partial(_evaluate_scalar_residual_block, evaluator, row_slice, output)


def make_scalar_jacobian_fn(
        evaluator: RmsEquationAdEvaluator,
        state_count: int,
        rows: RmsScalarRows,
        columns: RmsScalarRows,
) -> Callable[[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float], Csc]:
    """Create a five-argument Jacobian evaluator for one raw Jacobian block.

    :param evaluator: Shared batched scalar owner.
    :param state_count: Number of differential coordinates.
    :param rows: Selected equation family.
    :param columns: Selected variable family.
    :return: Callable matching the scalar Jacobian block interface.
    """
    row_slice: slice = slice(0, state_count) if rows == RmsScalarRows.STATE else slice(state_count, None)
    col_slice: slice = slice(0, state_count) if columns == RmsScalarRows.STATE else slice(state_count, None)
    return partial(_evaluate_scalar_jacobian_block, evaluator, row_slice, col_slice)
