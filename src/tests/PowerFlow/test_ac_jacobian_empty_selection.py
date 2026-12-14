# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""A Jacobian with no Q rows must not read past its empty row selection."""
import numpy as np
from scipy.sparse import csc_matrix

from VeraGridEngine.Simulations.Derivatives.ac_jacobian import create_J_csc, create_J_vc_csc
from VeraGridEngine.Utils.Sparse.csc2 import CscTuple, mat_to_scipy


def test_jacobian_without_pq_buses_holds_only_the_p_row() -> None:
    """With a slack bus and a PV bus, J is dP/dVa alone.

    The interpreted kernels check their own indexing, so a read of pq[-1] on the empty
    selection raises IndexError here; the compiled kernels give the same single entry.

    :return: None.
    """
    y: complex = 1.0 / complex(0.01, 0.1)
    ybus: csc_matrix = csc_matrix(np.array([[y, -y], [-y, y]], dtype=complex))
    voltage: np.ndarray = np.array([1.0 + 0.0j, 1.02 * np.exp(-0.05j)], dtype=complex)
    pvpq: np.ndarray = np.array([1], dtype=np.int64)
    pq: np.ndarray = np.empty(0, dtype=np.int64)
    y_dense: np.ndarray = ybus.toarray()
    ds_dva: np.ndarray = 1j * np.diag(voltage) @ np.conj(np.diag(y_dense @ voltage) - y_dense @ np.diag(voltage))
    expected: float = float(ds_dva[1, 1].real)
    empty_idx: np.ndarray = np.zeros(0, dtype=np.int64)
    empty_cx: np.ndarray = np.zeros(0, dtype=np.complex128)
    empty_fl: np.ndarray = np.zeros(0, dtype=np.float64)
    jacobian: CscTuple
    for jacobian in (
            create_J_csc.py_func(2, ybus.data, ybus.indptr, ybus.indices, voltage, pvpq, pq),
            create_J_csc(2, ybus.data, ybus.indptr, ybus.indices, voltage, pvpq, pq),
            create_J_vc_csc.py_func(2, ybus.data, ybus.indptr, ybus.indices, voltage, pvpq, pq, pvpq, pq,
                                    empty_idx, empty_cx, empty_fl, empty_fl),
            create_J_vc_csc(2, ybus.data, ybus.indptr, ybus.indices, voltage, pvpq, pq, pvpq, pq,
                            empty_idx, empty_cx, empty_fl, empty_fl)):
        assert (jacobian[0], jacobian[1], len(jacobian[4])) == (1, 1, 1)
        assert np.isclose(mat_to_scipy(jacobian).toarray()[0, 0], expected, rtol=1e-12)
