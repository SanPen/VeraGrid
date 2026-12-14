# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import warnings
from typing import List, Optional, Tuple
import numba as nb
import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from scipy.sparse.linalg._dsolve._superlu import SuperLU
from VeraGridEngine.basic_structures import IntVec, Vec, CxVec, Mat, CxMat
from VeraGridEngine.Utils.Sparse.clu import Factorizer, Options, Status
from VeraGridEngine.Utils.Sparse.csc_numba import Csc, csc_from_coo, dense_to_csc_numba

# Strict CSC tuple representations: (n_rows, n_cols, indices, indptr, data)
# where len(indptr) == n_cols + 1, indptr[0] == 0, and indptr[-1] == len(indices) == len(data).
CscTuple = tuple[int, int, IntVec, IntVec, Vec]
CxCscTuple = tuple[int, int, IntVec, IntVec, CxVec]
AnyCscTuple = CscTuple | CxCscTuple


@nb.njit(cache=True)
def csc_zeros(n_rows: int, n_cols: int) -> CscTuple:
    """
    Create an empty (zero-nnz) real strict CSC matrix tuple.
    :param n_rows: number of rows
    :param n_cols: number of columns
    :return: (n_rows, n_cols, indices, indptr, data)
    """
    indices = np.empty(0, dtype=np.int32)
    indptr = np.zeros(n_cols + 1, dtype=np.int32)
    data = np.empty(0, dtype=np.float64)
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def cx_csc_zeros(n_rows: int, n_cols: int) -> CxCscTuple:
    """
    Create an empty (zero-nnz) complex strict CSC matrix tuple.
    :param n_rows: number of rows
    :param n_cols: number of columns
    :return: (n_rows, n_cols, indices, indptr, data)
    """
    indices = np.empty(0, dtype=np.int32)
    indptr = np.zeros(n_cols + 1, dtype=np.int32)
    data = np.empty(0, dtype=np.complex128)
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def csc_empty(n_rows: int, n_cols: int, nnz: int, force_zeros: bool = False) -> CscTuple:
    """
    Allocate a real CSC matrix tuple of capacity nnz.
    :param n_rows: number of rows
    :param n_cols: number of columns
    :param nnz: number of non-zero entries
    :param force_zeros: whether to zero-initialize arrays
    :return: (n_rows, n_cols, indices, indptr, data)
    """
    if force_zeros:
        data = np.zeros(nnz, dtype=np.float64)
        indices = np.zeros(nnz, dtype=np.int32)
        indptr = np.zeros(n_cols + 1, dtype=np.int32)
    else:
        data = np.empty(nnz, dtype=np.float64)
        indices = np.empty(nnz, dtype=np.int32)
        indptr = np.empty(n_cols + 1, dtype=np.int32)
    indptr[0] = 0
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def cx_csc_empty(n_rows: int, n_cols: int, nnz: int, force_zeros: bool = False) -> CxCscTuple:
    """
    Allocate a complex CSC matrix tuple of capacity nnz.
    :param n_rows: number of rows
    :param n_cols: number of columns
    :param nnz: number of non-zero entries
    :param force_zeros: whether to zero-initialize arrays
    :return: (n_rows, n_cols, indices, indptr, data)
    """
    if force_zeros:
        data = np.zeros(nnz, dtype=np.complex128)
        indices = np.zeros(nnz, dtype=np.int32)
        indptr = np.zeros(n_cols + 1, dtype=np.int32)
    else:
        data = np.empty(nnz, dtype=np.complex128)
        indices = np.empty(nnz, dtype=np.int32)
        indptr = np.empty(n_cols + 1, dtype=np.int32)
    indptr[0] = 0
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def csc_resize(A: CscTuple, nnz: int) -> CscTuple:
    """
    Resize a real CSC matrix tuple to exact nnz (strict CSC format).
    :param A: real CSC tuple
    :param nnz: target number of non-zeros
    :return: resized real CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = A
    return n_rows, n_cols, indices[:nnz], indptr, data[:nnz]


@nb.njit(cache=True)
def cx_csc_resize(A: CxCscTuple, nnz: int) -> CxCscTuple:
    """
    Resize a complex CSC matrix tuple to exact nnz (strict CSC format).
    :param A: complex CSC tuple
    :param nnz: target number of non-zeros
    :return: resized complex CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = A
    return n_rows, n_cols, indices[:nnz], indptr, data[:nnz]


@nb.njit(cache=True)
def csc_todense(A: CscTuple) -> Mat:
    """
    Convert a real CSC matrix tuple to a dense 2D float64 array.
    :param A: real CSC tuple
    :return: dense 2D array
    """
    n_rows, n_cols, indices, indptr, data = A
    val = np.zeros((n_rows, n_cols), dtype=np.float64)
    for j in range(n_cols):
        for p in range(indptr[j], indptr[j + 1]):
            val[indices[p], j] = data[p]
    return val


@nb.njit(cache=True)
def cx_csc_todense(A: CxCscTuple) -> CxMat:
    """
    Convert a complex CSC matrix tuple to a dense 2D complex128 array.
    :param A: complex CSC tuple
    :return: dense 2D array
    """
    n_rows, n_cols, indices, indptr, data = A
    val = np.zeros((n_rows, n_cols), dtype=np.complex128)
    for j in range(n_cols):
        for p in range(indptr[j], indptr[j + 1]):
            val[indices[p], j] = data[p]
    return val


@nb.njit(cache=True)
def csc_copy(A: CscTuple) -> CscTuple:
    """
    Create a deep copy of a real CSC matrix tuple.
    :param A: real CSC tuple
    :return: copied real CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = A
    return n_rows, n_cols, indices.copy(), indptr.copy(), data.copy()


@nb.njit(cache=True)
def cx_csc_copy(A: CxCscTuple) -> CxCscTuple:
    """
    Create a deep copy of a complex CSC matrix tuple.
    :param A: complex CSC tuple
    :return: copied complex CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = A
    return n_rows, n_cols, indices.copy(), indptr.copy(), data.copy()


@nb.njit(cache=True)
def cx_csc_real(A: CxCscTuple) -> CscTuple:
    """
    Get the real part of a complex CSC matrix tuple.
    :param A: complex CSC tuple
    :return: real CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = A
    return n_rows, n_cols, indices, indptr, data.real.copy()


@nb.njit(cache=True)
def cx_csc_imag(A: CxCscTuple) -> CscTuple:
    """
    Get the imaginary part of a complex CSC matrix tuple.
    :param A: complex CSC tuple
    :return: real CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = A
    return n_rows, n_cols, indices, indptr, data.imag.copy()


@nb.njit(cache=True)
def csc_get_diag_max(A: CscTuple) -> float:
    """
    Get the maximum value in the matrix.
    :param A: real CSC tuple
    :return: maximum value
    """
    _, n_cols, _, indptr, data = A
    val = -1e20
    for j in range(n_cols):
        for p in range(indptr[j], indptr[j + 1]):
            if data[p] > val:
                val = data[p]
    return val


@nb.njit(cache=True)
def csc_add_val_to_diagonal(A: CscTuple, val: float) -> CscTuple:
    """
    Add a scalar value to existing diagonal entries (returns a copy).
    :param A: real CSC tuple
    :param val: value to add to diagonal
    :return: copy with modified diagonal
    """
    n_rows, n_cols, indices, indptr, data = csc_copy(A)
    for j in range(n_cols):
        for p in range(indptr[j], indptr[j + 1]):
            if indices[p] == j:
                data[p] += val
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def csc_add_scalar(A: CscTuple, val: float) -> CscTuple:
    """
    Add a scalar to all stored entries of a real CSC matrix tuple.
    :param A: real CSC tuple
    :param val: scalar value
    :return: new real CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = csc_copy(A)
    data += val
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def cx_csc_add_scalar(A: CxCscTuple, val: float | complex) -> CxCscTuple:
    """
    Add a scalar to all stored entries of a complex CSC matrix tuple.
    :param A: complex CSC tuple
    :param val: scalar value
    :return: new complex CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = cx_csc_copy(A)
    data += val
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def csc_prod_scalar(A: CscTuple, val: float) -> CscTuple:
    """
    Multiply all stored entries of a real CSC matrix tuple by a scalar.
    :param A: real CSC tuple
    :param val: scalar value
    :return: new real CSC tuple
    """
    n_rows, n_cols, indices, indptr, data = csc_copy(A)
    data *= val
    return n_rows, n_cols, indices, indptr, data


def mat_to_scipy(csc: AnyCscTuple) -> csc_matrix:
    """
    Strict CSC tuple to SciPy csc_matrix.
    :param csc: (n_rows, n_cols, indices, indptr, data)
    :return: scipy.sparse.csc_matrix
    """
    n_rows, n_cols, indices, indptr, data = csc
    return csc_matrix((data, indices, indptr), shape=(n_rows, n_cols))


def scipy_to_mat(mat: csc_matrix) -> CscTuple:
    """
    SciPy CSC matrix to real strict CSC tuple.
    :param mat: SciPy CSC matrix
    :return: real CSC tuple (n_rows, n_cols, indices, indptr, data)
    """
    if not mat.format == 'csc':
        warnings.warn('scipy_to_mat: Converting matrix to CSC format...')
        mat = mat.tocsc()

    return (
        int(mat.shape[0]),
        int(mat.shape[1]),
        mat.indices.astype(np.int32),
        mat.indptr.astype(np.int32),
        mat.data.astype(np.float64),
    )


def scipy_to_cxmat(mat: csc_matrix) -> CxCscTuple:
    """
    SciPy CSC matrix to complex strict CSC tuple.
    :param mat: SciPy CSC matrix
    :return: complex CSC tuple (n_rows, n_cols, indices, indptr, data)
    """
    if not mat.format == 'csc':
        warnings.warn('scipy_to_cxmat: Converting matrix to CSC format...')
        mat = mat.tocsc()

    return (
        int(mat.shape[0]),
        int(mat.shape[1]),
        mat.indices.astype(np.int32),
        mat.indptr.astype(np.int32),
        mat.data.astype(np.complex128),
    )


def is_valid_for_super_lu(A: CscTuple) -> bool:
    """
    Check that a CSC matrix tuple is structurally safe to pass to SuperLU.

    :param A: real CSC tuple.
    :return: True when the matrix storage is consistent.
    """
    n_rows, n_cols, indices, indptr, data = A
    valid: bool = True

    if n_rows > 0 and n_cols > 0:
        pass
    else:
        valid = False

    if valid and len(indptr) == n_cols + 1:
        pass
    else:
        valid = False

    if valid and len(data) == len(indices):
        pass
    else:
        valid = False

    if valid and indptr[0] == 0:
        pass
    else:
        valid = False

    if valid and indptr[-1] == len(data):
        pass
    else:
        valid = False

    if valid and np.all(np.diff(indptr) >= 0):
        pass
    else:
        valid = False

    if valid and len(indices) > 0:
        indices_are_valid: bool = bool(np.all((indices >= 0) & (indices < n_rows)))
        if indices_are_valid:
            pass
        else:
            valid = False
    else:
        pass

    if valid and np.all(np.isfinite(data)):
        pass
    else:
        valid = False

    return valid


def spfactor(A: CscTuple) -> None | SuperLU:
    """
    Sparse factorization with SuperLU.
    :param A: real CSC tuple
    :return: SuperLU factorization object
    """
    n_rows, n_cols, _, _, _ = A
    if n_rows != n_cols:
        return None

    if not is_valid_for_super_lu(A=A):
        return None

    try:
        matrix: csc_matrix = mat_to_scipy(csc=A)
        matrix.check_format(full_check=True)
        ret: SuperLU = splu(matrix)
        return ret
    except (RuntimeError, ValueError):
        return None


def spsolve_csc(A: CscTuple, x: Vec) -> tuple[Vec, bool]:
    """
    Sparse solution.
    :param A: real CSC tuple
    :param x: right-hand side vector
    :return: (solution vector, success flag)
    """
    factor = spfactor(A)
    if factor is None:
        return np.full(len(x), np.nan), False
    else:
        return factor.solve(x), True


@nb.njit(cache=True)
def pack_4_by_4(A: CscTuple, B: CscTuple, C: CscTuple, D: CscTuple) -> CscTuple:
    """
    Stack 4 CSC matrices in a 2 by 2 structure:
    | A | B |
    | C | D |
    :param A: Upper left matrix
    :param B: Upper right matrix
    :param C: Lower left matrix
    :param D: Lower right matrix
    :return: Stitched matrix
    """
    An_rows, An_cols, Aindices, Aindptr, Adata = A
    Bn_rows, Bn_cols, Bindices, Bindptr, Bdata = B
    Cn_rows, Cn_cols, Cindices, Cindptr, Cdata = C
    Dn_rows, Dn_cols, Dindices, Dindptr, Ddata = D

    assert An_rows == Bn_rows
    assert Cn_rows == Dn_rows
    assert An_cols == Cn_cols
    assert Bn_cols == Dn_cols

    nnz = len(Adata) + len(Bdata) + len(Cdata) + len(Ddata)
    res_rows = An_rows + Cn_rows
    res_cols = An_cols + Bn_cols
    res_indices = np.empty(nnz, dtype=np.int32)
    res_indptr = np.empty(res_cols + 1, dtype=np.int32)
    res_data = np.empty(nnz, dtype=np.float64)

    cnt = 0
    res_indptr[0] = 0
    for j in range(An_cols):
        for k in range(Aindptr[j], Aindptr[j + 1]):
            res_indices[cnt] = Aindices[k]
            res_data[cnt] = Adata[k]
            cnt += 1

        for k in range(Cindptr[j], Cindptr[j + 1]):
            res_indices[cnt] = Cindices[k] + An_rows
            res_data[cnt] = Cdata[k]
            cnt += 1

        res_indptr[j + 1] = cnt

    for j in range(Bn_cols):
        for k in range(Bindptr[j], Bindptr[j + 1]):
            res_indices[cnt] = Bindices[k]
            res_data[cnt] = Bdata[k]
            cnt += 1

        for k in range(Dindptr[j], Dindptr[j + 1]):
            res_indices[cnt] = Dindices[k] + Bn_rows
            res_data[cnt] = Ddata[k]
            cnt += 1

        res_indptr[An_cols + j + 1] = cnt

    return res_rows, res_cols, res_indices, res_indptr, res_data


@nb.njit(cache=True)
def pack_3_by_4(A: CscTuple, B: CscTuple, C: CscTuple) -> CscTuple:
    """
    Stack 3 CSC matrices in a 2 by 2 structure:
    | A | B |
    | C | 0 |
    :param A: Upper left matrix
    :param B: Upper right matrix
    :param C: Lower left matrix
    :return: Stitched matrix
    """
    An_rows, An_cols, Aindices, Aindptr, Adata = A
    Bn_rows, Bn_cols, Bindices, Bindptr, Bdata = B
    Cn_rows, Cn_cols, Cindices, Cindptr, Cdata = C

    assert An_rows == Bn_rows
    assert An_cols == Cn_cols

    nnz = len(Adata) + len(Bdata) + len(Cdata)
    res_rows = An_rows + Cn_rows
    res_cols = An_cols + Bn_cols
    res_indices = np.empty(nnz, dtype=np.int32)
    res_indptr = np.empty(res_cols + 1, dtype=np.int32)
    res_data = np.empty(nnz, dtype=np.float64)

    cnt = 0
    res_indptr[0] = 0
    for j in range(An_cols):
        for k in range(Aindptr[j], Aindptr[j + 1]):
            res_indices[cnt] = Aindices[k]
            res_data[cnt] = Adata[k]
            cnt += 1

        for k in range(Cindptr[j], Cindptr[j + 1]):
            res_indices[cnt] = Cindices[k] + An_rows
            res_data[cnt] = Cdata[k]
            cnt += 1

        res_indptr[j + 1] = cnt

    for j in range(Bn_cols):
        for k in range(Bindptr[j], Bindptr[j + 1]):
            res_indices[cnt] = Bindices[k]
            res_data[cnt] = Bdata[k]
            cnt += 1

        res_indptr[An_cols + j + 1] = cnt

    return res_rows, res_cols, res_indices, res_indptr, res_data


@nb.njit(cache=True)
def csc_cumsum_i(p: IntVec, c: IntVec, n: int) -> int:
    """
    p [0..n] = cumulative sum of c [0..n-1], and then copy p [0..n-1] into c

    @param p: size n+1, cumulative sum of c
    @param c: size n, overwritten with p [0..n-1] on output
    @param n: length of c
    @return: sum (c)
    """
    nz = 0
    nz2 = 0.0

    for i in range(n):
        p[i] = nz
        nz += c[i]
        nz2 += c[i]
        c[i] = p[i]
    p[n] = nz
    return int(nz2)


@nb.njit(cache=True)
def triplets_to_csc(n_rows: int,
                    n_cols: int,
                    rows: IntVec,
                    cols: IntVec,
                    vals: Vec,
                    nnz: int) -> CscTuple:
    """
    Assemble a real CSC matrix tuple from raw (row, col, val) triplets.

    :param n_rows: Number of rows
    :param n_cols: Number of columns
    :param rows: Row indices array of length >= nnz
    :param cols: Column indices array of length >= nnz
    :param vals: Values array of length >= nnz
    :param nnz: Number of active triplets
    :return: real CSC tuple
    """
    if nnz == 0:
        return csc_zeros(n_rows, n_cols)

    col_counts = np.zeros(n_cols, dtype=np.int32)
    for k in range(nnz):
        col_counts[cols[k]] += 1

    indptr = np.empty(n_cols + 1, dtype=np.int32)
    indices = np.empty(nnz, dtype=np.int32)
    data = np.empty(nnz, dtype=np.float64)

    csc_cumsum_i(indptr, col_counts, n_cols)
    for k in range(nnz):
        c = cols[k]
        dst = col_counts[c]
        indices[dst] = rows[k]
        data[dst] = vals[k]
        col_counts[c] = dst + 1
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def cx_triplets_to_csc(n_rows: int,
                       n_cols: int,
                       rows: IntVec,
                       cols: IntVec,
                       vals: CxVec,
                       nnz: int) -> CxCscTuple:
    """
    Assemble a complex CSC matrix tuple from raw (row, col, val) triplets.

    :param n_rows: Number of rows
    :param n_cols: Number of columns
    :param rows: Row indices array of length >= nnz
    :param cols: Column indices array of length >= nnz
    :param vals: Complex values array of length >= nnz
    :param nnz: Number of active triplets
    :return: complex CSC tuple
    """
    if nnz == 0:
        return cx_csc_zeros(n_rows, n_cols)

    col_counts = np.zeros(n_cols, dtype=np.int32)
    for k in range(nnz):
        col_counts[cols[k]] += 1

    indptr = np.empty(n_cols + 1, dtype=np.int32)
    indices = np.empty(nnz, dtype=np.int32)
    data = np.empty(nnz, dtype=np.complex128)

    csc_cumsum_i(indptr, col_counts, n_cols)
    for k in range(nnz):
        c = cols[k]
        dst = col_counts[c]
        indices[dst] = rows[k]
        data[dst] = vals[k]
        col_counts[c] = dst + 1
    return n_rows, n_cols, indices, indptr, data


@nb.njit(cache=True)
def sp_transpose(A: CscTuple) -> CscTuple:
    """
    Actual CSC transpose.
    :param A: real CSC tuple
    :return: transposed real CSC tuple
    """
    n_rows, n_cols, Aindices, Aindptr, Adata = A
    nnz = len(Adata)
    C_indptr = np.empty(n_rows + 1, dtype=np.int32)
    C_indices = np.empty(nnz, dtype=np.int32)
    C_data = np.empty(nnz, dtype=np.float64)

    w = np.zeros(n_rows, dtype=np.int32)

    for p in range(Aindptr[n_cols]):
        w[Aindices[p]] += 1

    csc_cumsum_i(C_indptr, w, n_rows)

    for j in range(n_cols):
        for p in range(Aindptr[j], Aindptr[j + 1]):
            q = w[Aindices[p]]
            w[Aindices[p]] += 1
            C_indices[q] = j
            C_data[q] = Adata[p]

    return n_cols, n_rows, C_indices, C_indptr, C_data


@nb.njit(cache=True)
def sp_slice_cols(A: CscTuple, cols: IntVec) -> CscTuple:
    """
    Slice columns.
    :param A: real CSC tuple to slice
    :param cols: vector of column indices
    :return: new sliced real CSC tuple
    """
    n_rows, _, Aindices, Aindptr, Adata = A
    nnz = 0
    for j in cols:
        for k in range(Aindptr[j], Aindptr[j + 1]):
            nnz += 1

    ncols = len(cols)
    res_indices = np.empty(nnz, dtype=np.int32)
    res_indptr = np.empty(ncols + 1, dtype=np.int32)
    res_data = np.empty(nnz, dtype=np.float64)

    n = 0
    p = 0
    res_indptr[p] = 0

    for j in cols:
        for k in range(Aindptr[j], Aindptr[j + 1]):
            res_data[n] = Adata[k]
            res_indices[n] = Aindices[k]
            n += 1

        p += 1
        res_indptr[p] = n

    return n_rows, ncols, res_indices, res_indptr, res_data


@nb.njit(cache=True)
def sp_slice_rows(mat: CscTuple, rows: IntVec) -> CscTuple:
    """
    Slice rows.
    :param mat: real CSC tuple
    :param rows: vector of row indices
    :return: sliced real CSC tuple
    """
    B = sp_transpose(mat)
    A = sp_slice_cols(B, rows)
    return sp_transpose(A)


@nb.njit(cache=True)
def sp_slice(A: CscTuple, rows: IntVec, cols: IntVec) -> CscTuple:
    """
    Slice rows and columns of a CSC sparse matrix tuple.
    :param A: real CSC tuple
    :param rows: row indices
    :param cols: column indices
    :return: sliced real CSC tuple
    """
    An_rows, _, Aindices, Aindptr, Adata = A
    n_rows = len(rows)
    n_cols = len(cols)
    max_nnz = len(Adata)

    nnz = 0
    p = 0
    B_indices = np.empty(max_nnz, dtype=np.int32)
    B_indptr = np.empty(n_cols + 1, dtype=np.int32)
    B_data = np.empty(max_nnz, dtype=np.float64)
    B_indptr[p] = 0

    lookup = np.zeros(An_rows, dtype=np.int32)
    lookup[rows] = np.arange(n_rows, dtype=np.int32)

    for j in cols:
        for k in range(Aindptr[j], Aindptr[j + 1]):
            i = Aindices[k]
            ii = lookup[i]

            # Unselected rows also map to 0, so rows[0] confirms the match; with no rows there is nothing to read.
            if n_rows > 0 and rows[ii] == i:
                B_data[nnz] = Adata[k]
                B_indices[nnz] = ii
                nnz += 1

        p += 1
        B_indptr[p] = nnz

    B_indptr[p] = nnz
    return n_rows, n_cols, B_indices[:nnz], B_indptr, B_data[:nnz]


@nb.njit(cache=True)
def csc_stack_2d_ff(mats: List[CscTuple], n_rows: int = 1, n_cols: int = 1) -> CscTuple:
    """
    Assemble matrix from a list of matrices representing a "super matrix"

    |mat11 | mat12 | mat13 |
    |mat21 | mat22 | mat23 |

    turns into:

    [mat11, mat12, mat13, mat21, mat22, mat23]
    n_rows = 2
    n_cols = 3

    :param mats: list of real CSC tuples arranged in row-major order
    :param n_rows: number of rows of the mats structure
    :param n_cols: number of cols of the mats structure
    :return: Final assembled matrix as a real CSC tuple
    """
    nnz = 0
    nrows = 0
    ncols = 0
    for r in range(n_rows):
        nrows += mats[r * n_cols][0]
        for c in range(n_cols):
            mat_rc = mats[c + r * n_cols]
            col = mat_rc[1]
            nnz += len(mat_rc[4])
            if r == 0:
                ncols += col

    res_indices = np.empty(nnz, dtype=np.int32)
    res_indptr = np.empty(ncols + 1, dtype=np.int32)
    res_data = np.empty(nnz, dtype=np.float64)

    cnt = 0
    res_indptr[0] = 0
    offset_col = 0
    for c in range(n_cols):
        n = mats[c][1]
        if n > 0:
            for j in range(n):
                offset_row = 0
                for r in range(n_rows):
                    A_rows, _, A_indices, A_indptr, A_data = mats[r * n_cols + c]
                    if A_rows > 0 and len(A_data) > 0:
                        for k in range(A_indptr[j], A_indptr[j + 1]):
                            res_indices[cnt] = A_indices[k] + offset_row
                            res_data[cnt] = A_data[k]
                            cnt += 1
                    offset_row += A_rows
                res_indptr[offset_col + j + 1] = cnt
            offset_col += n

    return nrows, ncols, res_indices, res_indptr, res_data


@nb.njit(cache=True)
def diags(array: Vec) -> CscTuple:
    """
    Get diagonal sparse matrix from array.
    :param array: 1D float64 array
    :return: real CSC tuple
    """
    m = len(array)
    indptr = np.empty(m + 1, dtype=np.int32)
    indices = np.empty(m, dtype=np.int32)
    data = np.empty(m, dtype=np.float64)

    for i in range(m):
        indptr[i] = i
        indices[i] = i
        data[i] = array[i]

    indptr[m] = m
    return m, m, indices, indptr, data


@nb.njit(cache=True)
def diagc(m: int, value: float = 1.0) -> CscTuple:
    """
    Get diagonal sparse matrix from scalar value.
    :param m: size of the matrix
    :param value: value to set on the diagonal
    :return: real CSC tuple
    """
    indptr = np.empty(m + 1, dtype=np.int32)
    indices = np.empty(m, dtype=np.int32)
    data = np.empty(m, dtype=np.float64)

    for i in range(m):
        indptr[i] = i
        indices[i] = i
        data[i] = value

    indptr[m] = m
    return m, m, indices, indptr, data


@nb.njit(cache=True)
def extend(A: CscTuple, last_col: Vec, last_row: Vec, corner_val: float) -> CscTuple:
    """
    B = |   A       last_col |
        | last_row  val      |

    :param A: Original matrix tuple
    :param last_col: last column to be added to A
    :param last_row: last row to be added to A | last_col
    :param corner_val: The bottom-right corner value
    :return: Extended matrix tuple
    """
    An_rows, An_cols, Aindices, Aindptr, Adata = A
    assert An_rows == len(last_col)
    assert An_cols == len(last_row)

    max_nnz = len(Adata) + len(last_col) + len(last_row) + 1
    B_rows = An_rows + 1
    B_cols = An_cols + 1
    B_indices = np.empty(max_nnz, dtype=np.int32)
    B_indptr = np.empty(B_cols + 1, dtype=np.int32)
    B_data = np.empty(max_nnz, dtype=np.float64)

    nnz = 0
    p = 0
    B_indptr[p] = 0

    for j in range(An_cols):
        for k in range(Aindptr[j], Aindptr[j + 1]):
            B_data[nnz] = Adata[k]
            B_indices[nnz] = Aindices[k]
            nnz += 1

        if last_row[j] != 0:
            B_data[nnz] = last_row[j]
            B_indices[nnz] = An_rows
            nnz += 1

        p += 1
        B_indptr[p] = nnz

    for i in range(An_rows):
        if last_col[i] != 0.0:
            B_data[nnz] = last_col[i]
            B_indices[nnz] = i
            nnz += 1

    if corner_val != 0.0:
        B_data[nnz] = corner_val
        B_indices[nnz] = An_rows
        nnz += 1

    p += 1
    B_indptr[p] = nnz

    return B_rows, B_cols, B_indices[:nnz], B_indptr, B_data[:nnz]


@nb.njit(cache=True)
def csc_multiply_ff(A: CscTuple, B: CscTuple) -> CscTuple:
    """
    Sparse matrix multiplication, C = A*B where A and B are real CSC tuples.
    :param A: real CSC tuple
    :param B: real CSC tuple
    :return: C = A * B as real CSC tuple
    """
    An_rows, An_cols, Aindices, Aindptr, Adata = A
    Bn_rows, Bn_cols, Bindices, Bindptr, Bdata = B
    assert An_cols == Bn_rows

    nz = 0
    anz = Aindptr[An_cols]
    bnz = Bindptr[Bn_cols]
    Cm = An_rows
    Cn = Bn_cols

    w = np.zeros(Cm, dtype=np.int32)
    x = np.empty(Cm, dtype=np.float64)

    Cnzmax = int(np.sqrt(Cm)) * anz + bnz
    Cp = np.empty(Cn + 1, dtype=np.int32)
    Ci = np.empty(Cnzmax, dtype=np.int32)
    Cx = np.empty(Cnzmax, dtype=np.float64)

    for j in range(Cn):
        if nz + Cm > Cnzmax:
            Cnzmax = 2 * Cnzmax + Cm
            if Cnzmax <= 0:
                Cnzmax = Cp[An_cols]

            length = min(Cnzmax, len(Ci))
            Cinew = np.empty(Cnzmax, dtype=np.int32)
            for i in range(length):
                Cinew[i] = Ci[i]
            Ci = Cinew

            length = min(Cnzmax, len(Cx))
            Cxnew = np.empty(Cnzmax, dtype=np.float64)
            for i in range(length):
                Cxnew[i] = Cx[i]
            Cx = Cxnew

        Cp[j] = nz

        for pb in range(Bindptr[j], Bindptr[j + 1]):
            for pa in range(Aindptr[Bindices[pb]], Aindptr[Bindices[pb] + 1]):
                ia = Aindices[pa]
                if w[ia] < j + 1:
                    w[ia] = j + 1
                    Ci[nz] = ia
                    nz += 1
                    x[ia] = Bdata[pb] * Adata[pa]
                else:
                    x[ia] += Bdata[pb] * Adata[pa]

        for pc in range(Cp[j], nz):
            Cx[pc] = x[Ci[pc]]

    Cp[Cn] = nz
    Cnnz = Cp[Cn]
    return Cm, Cn, Ci[:Cnnz], Cp, Cx[:Cnnz]


@nb.njit(cache=True)
def csc_multiply_cx(A: CxCscTuple, B: CscTuple) -> CxCscTuple:
    """
    Sparse matrix multiplication, C = A*B where A is complex CSC tuple and B is real CSC tuple.
    :param A: complex CSC tuple
    :param B: real CSC tuple
    :return: C = A * B as complex CSC tuple
    """
    An_rows, An_cols, Aindices, Aindptr, Adata = A
    Bn_rows, Bn_cols, Bindices, Bindptr, Bdata = B
    assert An_cols == Bn_rows

    nz = 0
    anz = Aindptr[An_cols]
    bnz = Bindptr[Bn_cols]
    Cm = An_rows
    Cn = Bn_cols

    w = np.zeros(Cm, dtype=np.int32)
    x = np.empty(Cm, dtype=np.complex128)

    Cnzmax = int(np.sqrt(Cm)) * anz + bnz
    Cp = np.empty(Cn + 1, dtype=np.int32)
    Ci = np.empty(Cnzmax, dtype=np.int32)
    Cx = np.empty(Cnzmax, dtype=np.complex128)

    for j in range(Cn):
        if nz + Cm > Cnzmax:
            Cnzmax = 2 * Cnzmax + Cm
            if Cnzmax <= 0:
                Cnzmax = Cp[An_cols]

            length = min(Cnzmax, len(Ci))
            Cinew = np.empty(Cnzmax, dtype=np.int32)
            for i in range(length):
                Cinew[i] = Ci[i]
            Ci = Cinew

            length = min(Cnzmax, len(Cx))
            Cxnew = np.empty(Cnzmax, dtype=np.complex128)
            for i in range(length):
                Cxnew[i] = Cx[i]
            Cx = Cxnew

        Cp[j] = nz

        for pb in range(Bindptr[j], Bindptr[j + 1]):
            for pa in range(Aindptr[Bindices[pb]], Aindptr[Bindices[pb] + 1]):
                ia = Aindices[pa]
                if w[ia] < j + 1:
                    w[ia] = j + 1
                    Ci[nz] = ia
                    nz += 1
                    x[ia] = Bdata[pb] * Adata[pa]
                else:
                    x[ia] += Bdata[pb] * Adata[pa]

        for pc in range(Cp[j], nz):
            Cx[pc] = x[Ci[pc]]

    Cp[Cn] = nz
    Cnnz = Cp[Cn]
    return Cm, Cn, Ci[:Cnnz], Cp, Cx[:Cnnz]


@nb.njit(cache=True)
def csc_matvec_ff(A: CscTuple, x: Vec) -> Vec:
    """
    Real sparse matrix-vector (or matrix-dense-matrix) multiplication.
    :param A: real CSC tuple
    :param x: 1D or 2D float64 array
    :return: A @ x
    """
    n_rows, n_cols, indices, indptr, data = A
    assert n_cols == x.shape[0]
    if x.ndim == 1:
        y = np.zeros(n_rows, dtype=np.float64)
        for j in range(n_cols):
            for p in range(indptr[j], indptr[j + 1]):
                y[indices[p]] += data[p] * x[j]
        return y
    elif x.ndim == 2:
        ncols = x.shape[1]
        y = np.zeros((n_rows, ncols), dtype=np.float64)
        for k in range(ncols):
            for j in range(n_cols):
                for p in range(indptr[j], indptr[j + 1]):
                    y[indices[p], k] += data[p] * x[j, k]
        return y
    else:
        raise Exception("Wrong number of dimensions")


@nb.njit(cache=True)
def csc_matvec_transpose_ff(A: CscTuple, x: Vec) -> Vec:
    """Compute ``A^T @ x`` directly in one pass without transposing ``A``.

    :param A: Real strict CSC tuple ``(n_rows, n_cols, indices, indptr, data)``.
    :param x: 1D float64 vector of length ``n_rows``.
    :return: Dense 1D float64 product vector of length ``n_cols``.
    """
    n_rows, n_cols, indices, indptr, data = A
    y: Vec = np.empty(n_cols, dtype=np.float64)
    for j in range(n_cols):
        s: float = 0.0
        for p in range(indptr[j], indptr[j + 1]):
            s += data[p] * x[indices[p]]
        y[j] = s
    return y


@nb.njit(cache=True)
def csc_add_diag_shift_ff(A: CscTuple, mu: float) -> CscTuple:
    """Return ``A + mu * I`` in a single sorted CSC pass, inserting missing diagonal entries.

    :param A: Square real strict CSC tuple ``(m, n, indices, indptr, data)``.
    :param mu: Scalar diagonal shift added to every diagonal entry ``(j, j)``.
    :return: Shifted real strict CSC tuple ``A + mu * I``.
    """
    m, n, Ai, Ap, Ax = A
    max_nnz: int = len(Ax) + n
    Ci: IntVec = np.empty(max_nnz, dtype=np.int32)
    Cp: IntVec = np.empty(n + 1, dtype=np.int32)
    Cx: Vec = np.empty(max_nnz, dtype=np.float64)
    nz: int = 0
    for j in range(n):
        Cp[j] = nz
        inserted: bool = False
        for p in range(Ap[j], Ap[j + 1]):
            r: int = Ai[p]
            if r == j:
                Ci[nz] = j
                Cx[nz] = Ax[p] + mu
                nz += 1
                inserted = True
            elif (not inserted) and (r > j):
                Ci[nz] = j
                Cx[nz] = mu
                nz += 1
                inserted = True
                Ci[nz] = r
                Cx[nz] = Ax[p]
                nz += 1
            else:
                Ci[nz] = r
                Cx[nz] = Ax[p]
                nz += 1
        if not inserted:
            Ci[nz] = j
            Cx[nz] = mu
            nz += 1
        else:
            pass
    Cp[n] = nz
    return m, n, Ci[:nz], Cp, Cx[:nz]


@nb.njit(cache=True)
def csc_normal_equations_ff(J: CscTuple,
                            f: Vec,
                            mu: float,
                            auto_mu: bool) -> Tuple[CscTuple, float, Vec]:
    """Assemble Levenberg-Marquardt normal equations ``(J^T J + mu I, mu, J^T f)`` in Numba.

    :param J: Square real strict CSC Jacobian tuple ``(m, n, indices, indptr, data)``.
    :param f: Residual vector of length ``m``.
    :param mu: Damping parameter used when ``auto_mu`` is False.
    :param auto_mu: If True, initialize ``mu = 1e-3 * max(diag(J^T J))``.
    :return: Tuple ``(sys_mat, mu_out, g)`` where ``sys_mat = J^T J + mu_out I`` and ``g = J^T f``.
    """
    Jt: CscTuple = sp_transpose(J)
    A: CscTuple = csc_multiply_ff(Jt, J)
    mu_out: float = 1e-3 * csc_get_diag_max(A) if auto_mu else mu
    sys_mat: CscTuple = csc_add_diag_shift_ff(A, mu_out)
    g: Vec = csc_matvec_transpose_ff(J, f)
    return sys_mat, mu_out, g


@nb.njit(cache=True)
def csc_matvec_cx(A: CxCscTuple, x: Vec | CxVec) -> CxVec:
    """
    Complex sparse matrix-vector (or matrix-dense-matrix) multiplication.
    :param A: complex CSC tuple
    :param x: 1D or 2D array
    :return: A @ x
    """
    n_rows, n_cols, indices, indptr, data = A
    assert n_cols == x.shape[0]
    if x.ndim == 1:
        y = np.zeros(n_rows, dtype=np.complex128)
        for j in range(n_cols):
            for p in range(indptr[j], indptr[j + 1]):
                y[indices[p]] += data[p] * x[j]
        return y
    elif x.ndim == 2:
        ncols = x.shape[1]
        y = np.zeros((n_rows, ncols), dtype=np.complex128)
        for k in range(ncols):
            for j in range(n_cols):
                for p in range(indptr[j], indptr[j + 1]):
                    y[indices[p], k] += data[p] * x[j, k]
        return y
    else:
        raise Exception("Wrong number of dimensions")


@nb.njit(cache=True)
def csc_scatter_f(Ap: IntVec, Ai: IntVec, Ax: Vec, j: int, beta: float,
                  w: IntVec, x: Vec, mark: int, Ci: IntVec, nz: int) -> int:
    """
    Scatters and sums a sparse vector A(:,j) into a dense vector, x = x + beta * A(:,j).
    """
    for p in range(Ap[j], Ap[j + 1]):
        i = Ai[p]
        if w[i] < mark:
            w[i] = mark
            Ci[nz] = i
            nz += 1
            x[i] = beta * Ax[p]
        else:
            x[i] += beta * Ax[p]
    return nz


@nb.njit(cache=True)
def csc_scatter_cx(Ap: IntVec, Ai: IntVec, Ax: CxVec, j: int, beta: complex,
                   w: IntVec, x: CxVec, mark: int, Ci: IntVec, nz: int) -> int:
    """
    Scatters and sums a complex sparse vector A(:,j) into a dense vector, x = x + beta * A(:,j).
    """
    for p in range(Ap[j], Ap[j + 1]):
        i = Ai[p]
        if w[i] < mark:
            w[i] = mark
            Ci[nz] = i
            nz += 1
            x[i] = beta * Ax[p]
        else:
            x[i] += beta * Ax[p]
    return nz


@nb.njit(cache=True)
def csc_add_ff(A: CscTuple, B: CscTuple, alpha: float = 1.0, beta: float = 1.0) -> CscTuple:
    """
    C = alpha*A + beta*B for real CSC matrix tuples.

    :param A: real CSC tuple
    :param B: real CSC tuple
    :param alpha: scalar alpha
    :param beta: scalar beta
    :return: C = alpha*A + beta*B as a strict real CSC tuple
    """
    Am, An, Aindices, Aindptr, Adata = A
    Bm, Bn, Bindices, Bindptr, Bdata = B
    assert Am == Bm and An == Bn

    m = Am
    n = Bn
    max_nnz = len(Adata) + len(Bdata)

    w = np.zeros(m, dtype=np.int32)
    x = np.zeros(m, dtype=np.float64)

    C_indptr = np.empty(n + 1, dtype=np.int32)
    C_indices = np.empty(max_nnz, dtype=np.int32)
    C_data = np.empty(max_nnz, dtype=np.float64)

    nz = 0
    for j in range(n):
        C_indptr[j] = nz
        nz = csc_scatter_f(Aindptr, Aindices, Adata, j, alpha, w, x, j + 1, C_indices, nz)
        nz = csc_scatter_f(Bindptr, Bindices, Bdata, j, beta, w, x, j + 1, C_indices, nz)
        for p in range(C_indptr[j], nz):
            C_data[p] = x[C_indices[p]]

    C_indptr[n] = nz
    return m, n, C_indices[:nz], C_indptr, C_data[:nz]


@nb.njit(cache=True)
def csc_add_cx(A: CxCscTuple, B: CxCscTuple, alpha: complex = 1.0 + 0j, beta: complex = 1.0 + 0j) -> CxCscTuple:
    """
    C = alpha*A + beta*B for complex CSC matrix tuples.

    :param A: complex CSC tuple
    :param B: complex CSC tuple
    :param alpha: scalar alpha
    :param beta: scalar beta
    :return: C = alpha*A + beta*B as a strict complex CSC tuple
    """
    Am, An, Aindices, Aindptr, Adata = A
    Bm, Bn, Bindices, Bindptr, Bdata = B
    assert Am == Bm and An == Bn

    m = Am
    n = Bn
    max_nnz = len(Adata) + len(Bdata)

    w = np.zeros(m, dtype=np.int32)
    x = np.zeros(m, dtype=np.complex128)

    C_indptr = np.empty(n + 1, dtype=np.int32)
    C_indices = np.empty(max_nnz, dtype=np.int32)
    C_data = np.empty(max_nnz, dtype=np.complex128)

    nz = 0
    for j in range(n):
        C_indptr[j] = nz
        nz = csc_scatter_cx(Aindptr, Aindices, Adata, j, alpha, w, x, j + 1, C_indices, nz)
        nz = csc_scatter_cx(Bindptr, Bindices, Bdata, j, beta, w, x, j + 1, C_indices, nz)
        for p in range(C_indptr[j], nz):
            C_data[p] = x[C_indices[p]]

    C_indptr[n] = nz
    return m, n, C_indices[:nz], C_indptr, C_data[:nz]


def dense_to_csc(mat: Mat, threshold: float) -> csc_matrix:
    """Extract a SciPy CSC matrix from a dense 2D array dropping entries below ``threshold``.

    :param mat: Dense 2D float64 NumPy matrix.
    :param threshold: Minimum absolute value required to keep an entry.
    :return: SciPy ``csc_matrix`` representation.
    """
    data, indices, indptr = dense_to_csc_numba(mat, threshold)
    return csc_matrix((data, indices, indptr), shape=mat.shape)


def pack_4_by_4_scipy(A11: csc_matrix,
                      A12: csc_matrix,
                      A21: csc_matrix,
                      A22: csc_matrix) -> csc_matrix:
    """Pack four SciPy CSC blocks ``[[A11, A12], [A21, A22]]`` via ``csc2.pack_4_by_4``.

    :param A11: Top-left block.
    :param A12: Top-right block.
    :param A21: Bottom-left block.
    :param A22: Bottom-right block.
    :return: Stacked 2x2 block matrix as a SciPy ``csc_matrix``.
    """
    assert isinstance(A11, csc_matrix)
    assert isinstance(A12, csc_matrix)
    assert isinstance(A21, csc_matrix)
    assert isinstance(A22, csc_matrix)
    return mat_to_scipy(
        pack_4_by_4(scipy_to_mat(A11), scipy_to_mat(A12), scipy_to_mat(A21), scipy_to_mat(A22))
    )


class CooAccumulator:
    """Lightweight COO triplet accumulator for building ``Csc`` or ``csc2`` CSC matrices."""

    __slots__ = ("rows", "cols", "vals", "nrows", "ncols", "dtype")

    def __init__(self, nrows: int, ncols: int, dtype: object = np.float64) -> None:
        """Initialize an empty COO triplet accumulator.

        :param nrows: Number of matrix rows.
        :param ncols: Number of matrix columns.
        :param dtype: Value dtype (``np.float64`` or ``np.complex128``).
        :return: Nothing.
        """
        self.nrows: int = nrows
        self.ncols: int = ncols
        self.dtype: object = dtype
        self.rows: List[int] = list()
        self.cols: List[int] = list()
        self.vals: List[object] = list()

    def add(self, r: int, c: int, val: object) -> None:
        """Append a single ``(row, col, value)`` triplet.

        :param r: Row index.
        :param c: Column index.
        :param val: Entry value.
        :return: Nothing.
        """
        self.rows.append(int(r))
        self.cols.append(int(c))
        self.vals.append(val)

    def to_csc(self) -> Csc:
        """Convert accumulated triplets into a canonical pure-Numba ``Csc`` matrix.

        :return: Canonical ``Csc`` matrix.
        """
        return csc_from_coo(
            self.nrows,
            self.ncols,
            np.asarray(self.rows, dtype=np.int32),
            np.asarray(self.cols, dtype=np.int32),
            np.asarray(self.vals, dtype=self.dtype),
            dtype=self.dtype,
        )

    def to_csc_tuple(self) -> AnyCscTuple:
        """Convert accumulated triplets into a ``csc2`` strict CSC tuple.

        :return: Strict ``(n_rows, n_cols, indices, indptr, data)`` CSC tuple.
        """
        ti: IntVec = np.asarray(self.rows, dtype=np.int32)
        tj: IntVec = np.asarray(self.cols, dtype=np.int32)
        arr: np.ndarray = np.asarray(self.vals, dtype=self.dtype)
        if len(arr) == 0:
            if np.iscomplexobj(arr):
                return cx_csc_zeros(self.nrows, self.ncols)
            else:
                return csc_zeros(self.nrows, self.ncols)
        elif np.iscomplexobj(arr):
            return cx_triplets_to_csc(self.nrows, self.ncols, ti, tj, np.asarray(arr, dtype=np.complex128), len(arr))
        else:
            return triplets_to_csc(self.nrows, self.ncols, ti, tj, np.asarray(arr, dtype=np.float64), len(arr))


class CluLinearSolver:
    """Resident ``CLU_Numba`` linear solver with symbolic factorization recycling for ``CscTuple``."""

    __slots__ = ("_factorizer", "_solution")

    def __init__(self,
                 pivot_tolerance: float = 0.1,
                 use_equilibration: bool = True) -> None:
        """Initialize a resident ``CLU_Numba`` solver for repeated ``CscTuple`` solves.

        :param pivot_tolerance: Threshold pivoting tolerance in ``(0, 1]``.
        :param use_equilibration: Whether to apply Ruiz equilibration before LU.
        :return: Nothing.
        """
        options: Options = Options(pivot_tolerance=pivot_tolerance)
        self._factorizer: Factorizer = Factorizer(options=options, use_equilibration=use_equilibration)
        self._solution: Vec = np.empty(0, dtype=np.float64)

    def solve(self, A: CscTuple, rhs: Vec) -> Tuple[Vec, bool]:
        """Solve ``A @ x = rhs`` using ``CLU_Numba``, recycling symbolic factorization when possible.

        :param A: Real strict CSC tuple ``(m, n, indices, indptr, data)``.
        :param rhs: Right-hand side dense float64 vector.
        :return: Tuple ``(solution, success)``.
        """
        m: int
        n: int
        indices_raw: IntVec
        indptr_raw: IntVec
        data_raw: Vec
        m, n, indices_raw, indptr_raw, data_raw = A
        if m != n:
            return np.empty(0, dtype=np.float64), False
        else:
            indptr: IntVec = np.asarray(indptr_raw, dtype=np.int32)
            indices: IntVec = np.asarray(indices_raw, dtype=np.int32)
            data: Vec = np.asarray(data_raw, dtype=np.float64)
            b: Vec = np.asarray(rhs, dtype=np.float64)
            if self._solution.shape[0] != n:
                self._solution = np.empty(n, dtype=np.float64)
            else:
                pass
            status: Status = self._factorizer.solve_with_refinement_csc(
                n, indptr, indices, data, b, self._solution
            )
            if status is Status.SUCCESS and np.all(np.isfinite(self._solution)):
                return self._solution.copy(), True
            else:
                return np.empty(0, dtype=np.float64), False


def solve_csc_tuple_with_fallback(A: CscTuple,
                                  rhs: Vec,
                                  clu_solver: Optional[CluLinearSolver] = None) -> Tuple[Vec, bool]:
    """Solve ``A @ x = rhs`` with ``CLU_Numba`` first and fall back to SciPy ``SuperLU`` on failure.

    :param A: Real strict CSC tuple ``(m, n, indices, indptr, data)``.
    :param rhs: Right-hand side dense float64 vector.
    :param clu_solver: Optional resident ``CluLinearSolver`` for symbolic factorization recycling.
    :return: Tuple ``(solution, success)``.
    """
    solver: CluLinearSolver = CluLinearSolver() if clu_solver is None else clu_solver
    x: Vec
    ok: bool
    x, ok = solver.solve(A, rhs)
    if ok:
        return x, True
    else:
        return spsolve_csc(A, rhs)
