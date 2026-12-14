"""Check parallel CLU solves against dense reference systems."""

import numpy as np
import pytest
import scipy.sparse as sp

from VeraGridEngine.Utils.Sparse.clu import Factorizer, Status


@pytest.mark.parametrize("matrix", [
    np.array([[4.0, 1.0], [2.0, 3.0]]),
    np.diag([2.0, 3.0, 4.0, 5.0]),
    np.array([[4.0, 1.0, 0.0, 2.0], [2.0, 5.0, 1.0, 0.0],
              [0.0, 1.0, 6.0, 1.0], [1.0, 0.0, 2.0, 7.0]]),
])
def test_clu_parallel_multiple_rhs(matrix: np.ndarray) -> None:
    """Solve tiny, diagonal and sparse factorizations for several columns.

    :param matrix: Nonsingular real test matrix.
    :return: None.
    """
    factor: Factorizer = Factorizer(sp.csc_matrix(matrix))
    assert factor.factorize() is Status.SUCCESS
    rhs: np.ndarray = np.arange(matrix.shape[0] * 5, dtype=float).reshape(matrix.shape[0], 5)
    np.testing.assert_allclose(factor.solve_many(rhs), np.linalg.solve(matrix, rhs), rtol=1e-12, atol=1e-12)
    with pytest.raises(ValueError):
        factor.solve_many(rhs.astype(complex))
    with pytest.raises(ValueError):
        factor.solve_many(rhs[:-1])
