# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0



import numpy as np
import numpy.typing as npt
import numba as nb
from numba.typed import List
import math
from typing import List as PyList, Tuple, Union
from VeraGridEngine.basic_structures import Mat, Vec, IntVec, CxVec, CxMat

# @nb.jit("i4[:](i8)")
@nb.jit(cache=True)
def ialloc(n):
    return np.zeros(n, dtype=nb.int32)


# @nb.jit("f8[:](i8)")
@nb.jit(cache=True)
def xalloc(n):
    return np.zeros(n, dtype=nb.float64)


# @nb.jit("Tuple((i8, i8, i4[:], i4[:], f8[:], i8))(i8, i8, i8)")
@nb.jit(cache=True)
def csc_spalloc_f(m, n, nzmax):
    """
    Allocate a sparse matrix (triplet form or compressed-column form).

    @param m: number of rows
    @param n: number of columns
    @param nzmax: maximum number of entries
    @return: m, n, Aindptr, Aindices, Adata, Anzmax
    """
    Anzmax = max(nzmax, 1)
    Aindptr = ialloc(n + 1)
    Aindices = ialloc(Anzmax)
    Adata = xalloc(Anzmax)
    return m, n, Aindptr, Aindices, Adata, Anzmax


# @nb.jit("(f8[:], f8[:], i8)")
@nb.jit(cache=True)
def _copy_f(src, dest, length):
    for i in range(length):
        dest[i] = src[i]


# @nb.jit("(i4[:], i4[:], i8)")
@nb.jit(cache=True)
def _copy_i(src, dest, length):
    for i in range(length):
        dest[i] = src[i]


# @nb.jit("i8(i4[:], i4[:], i8)")
@nb.jit(cache=True)
def csc_cumsum_i(p, c, n):
    """
    p [0..n] = cumulative sum of c [0..n-1], and then copy p [0..n-1] into c

    @param p: size n+1, cumulative sum of c
    @param c: size n, overwritten with p [0..n-1] on output
    @param n: length of c
    @return: sum (c), null on error
    """
    nz = 0
    nz2 = 0.0

    for i in range(n):
        p[i] = nz
        nz += c[i]
        nz2 += c[i]              # also in double to avoid CS_INT overflow
        c[i] = p[i]             # also copy p[0..n-1] back into c[0..n-1]
    p[n] = nz
    return int(nz2)               # return sum (c [0..n-1])


# @nb.jit("Tuple((i4[:], f8[:], i8))(i8, i4[:], i4[:], f8[:], i8)")
@nb.jit(cache=True)
def csc_sprealloc_f(An, Aindptr, Aindices, Adata, nzmax):
    """
    Change the max # of entries a sparse matrix can hold.
    :param An: number of columns
    :param Aindptr: csc column pointers
    :param Aindices: csc row indices
    :param Adata: csc data
    :param nzmax:new maximum number of entries
    :return: indices, data, nzmax
    """

    if nzmax <= 0:
        nzmax = Aindptr[An]

    length = min(nzmax, len(Aindices))
    Ainew = np.empty(nzmax, dtype=nb.int32)
    for i in range(length):
        Ainew[i] = Aindices[i]

    length = min(nzmax, len(Adata))
    Axnew = np.empty(nzmax, dtype=nb.float64)
    for i in range(length):
        Axnew[i] = Adata[i]

    return Ainew, Axnew, nzmax


# @nb.jit("i8(i4[:], i4[:], f8[:], i8, f8, i4[:], f8[:], i8, i4[:], i8)")
@nb.jit(cache=True)
def csc_scatter_f(Ap, Ai, Ax, j, beta, w, x, mark, Ci, nz):
    """
    Scatters and sums a sparse vector A(:,j) into a dense vector, x = x + beta * A(:,j)
    :param Ap:
    :param Ai:
    :param Ax:
    :param j: the column of A to use
    :param beta: scalar multiplied by A(:,j)
    :param w: size m, node i is marked if w[i] = mark
    :param x: size m, ignored if null
    :param mark: mark value of w
    :param Ci: pattern of x accumulated in C.i
    :param nz: pattern of x placed in C starting at C.i[nz]
    :return: new value of nz, -1 on error, x and w are modified
    """

    for p in range(Ap[j], Ap[j + 1]):
        i = Ai[p]  # A(i,j) is nonzero
        if w[i] < mark:
            w[i] = mark  # i is new entry in column j
            Ci[nz] = i  # add i to pattern of C(:,j)
            nz += 1
            x[i] = beta * Ax[p]  # x(i) = beta*A(i,j)
        else:
            x[i] += beta * Ax[p]  # i exists in C(:,j) already
    return nz


# @nb.jit("i8(i4[:], i4[:], f8[:], i8, f8, i4[:], f8[:], i8, i4[:], i8)")
@nb.jit(cache=True)
def csc_scatter_ff(Aindptr, Aindices, Adata, j, beta, w, x, mark, Ci, nz):
    """
    Scatters and sums a sparse vector A(:,j) into a dense vector, x = x + beta * A(:,j)
    :param Aindptr:
    :param Aindices:
    :param Adata:
    :param j: the column of A to use
    :param beta: scalar multiplied by A(:,j)
    :param w: size m, node i is marked if w[i] = mark
    :param x: size m, ignored if null
    :param mark: mark value of w
    :param Ci: pattern of x accumulated in C.i
    :param nz: pattern of x placed in C starting at C.i[nz]
    :return: new value of nz, -1 on error, x and w are modified
    """

    for p in range(Aindptr[j], Aindptr[j + 1]):
        i = Aindices[p]  # A(i,j) is nonzero
        if w[i] < mark:
            w[i] = mark  # i is new entry in column j
            Ci[nz] = i  # add i to pattern of C(:,j)
            nz += 1
            x[i] = beta * Adata[p]  # x(i) = beta*A(i,j)
        else:
            x[i] += beta * Adata[p]  # i exists in C(:,j) already
    return nz


# @nb.jit("Tuple((i8, i8, i4[:], i4[:], f8[:]))(i8, i8, i4[:], i4[:], f8[:], i8, i8, i4[:], i4[:], f8[:], f8, f8)")
@nb.jit(cache=True)
def csc_add_ff(Am, An, Aindptr, Aindices, Adata,
               Bm, Bn, Bindptr, Bindices, Bdata, alpha, beta):
    """
    C = alpha*A + beta*B

    @param A: column-compressed matrix
    @param B: column-compressed matrix
    @param alpha: scalar alpha
    @param beta: scalar beta
    @return: C=alpha*A + beta*B, null on error (Cm, Cn, Cp, Ci, Cx)
    """
    nz = 0

    m, anz, n, Bp, Bx = Am, Aindptr[An], Bn, Bindptr, Bdata

    bnz = Bp[n]

    w = np.zeros(m, dtype=nb.int32)

    x = np.zeros(m, dtype=nb.float64)   # get workspace

    Cm, Cn, Cp, Ci, Cx, Cnzmax = csc_spalloc_f(m, n, anz + bnz)  # allocate result

    for j in range(n):
        Cp[j] = nz  # column j of C starts here

        nz = csc_scatter_f(Aindptr, Aindices, Adata, j, alpha, w, x, j + 1, Ci, nz)  # alpha*A(:,j)

        nz = csc_scatter_f(Bindptr, Bindices, Bdata, j, beta, w, x, j + 1, Ci, nz)  # beta*B(:,j)

        for p in range(Cp[j], nz):
            Cx[p] = x[Ci[p]]

    Cp[n] = nz  # finalize the last column of C

    return Cm, Cn, Cp, Ci, Cx  # success; free workspace, return C


# @nb.jit("Tuple((i8, i8, i4[:], i4[:], f8[:], i8))(i8, i8, i4[:], i4[:], f8[:], i8, i8, i4[:], i4[:], f8[:])",
#          parallel=False, nogil=True, fastmath=False, cache=True)  # fastmath=True breaks the code
@nb.jit(cache=True)
def csc_multiply_ff(Am, An, Ap, Ai, Ax,
                    Bm, Bn, Bp, Bi, Bx):
    """
    Sparse matrix multiplication, C = A*B where A and B are CSC sparse matrices
    :param Am: number of rows in A
    :param An: number of columns in A
    :param Ap: column pointers of A
    :param Ai: indices of A
    :param Ax: data of A
    :param Bm: number of rows in B
    :param Bn: number of columns in B
    :param Bp: column pointers of B
    :param Bi: indices of B
    :param Bx: data of B
    :return: Cm, Cn, Cp, Ci, Cx, Cnzmax
    """
    assert An == Bm
    nz = 0
    anz = Ap[An]
    bnz = Bp[Bn]
    Cm = Am
    Cn = Bn

    t = nb
    w = np.zeros(Cm, dtype=t.int32)  # ialloc(m)  # get workspace
    x = np.empty(Cm, dtype=t.float64)  # xalloc(m)  # get workspace

    # allocate result

    Cnzmax = int(math.sqrt(Cm)) * anz + bnz  # the trick here is to allocate just enough memory to avoid reallocating
    Cp = np.empty(Cn + 1, dtype=t.int32)
    Ci = np.empty(Cnzmax, dtype=t.int32)
    Cx = np.empty(Cnzmax, dtype=t.float64)

    for j in range(Cn):

        # claim more space
        if nz + Cm > Cnzmax:
            # Ci, Cx, Cnzmax = csc_sprealloc_f(Cn, Cp, Ci, Cx, 2 * Cnzmax + m)
            print('Re-Allocating')
            Cnzmax = 2 * Cnzmax + Cm
            if Cnzmax <= 0:
                Cnzmax = Cp[An]

            length = min(Cnzmax, len(Ci))
            Cinew = np.empty(Cnzmax, dtype=nb.int32)
            for i in range(length):
                Cinew[i] = Ci[i]
            Ci = Cinew

            length = min(Cnzmax, len(Cx))
            Cxnew = np.empty(Cnzmax, dtype=nb.float64)
            for i in range(length):
                Cxnew[i] = Cx[i]
            Cx = Cxnew

        # column j of C starts here
        Cp[j] = nz

        # perform the multiplication
        for pb in range(Bp[j], Bp[j + 1]):
            for pa in range(Ap[Bi[pb]], Ap[Bi[pb] + 1]):
                ia = Ai[pa]
                if w[ia] < j + 1:
                    w[ia] = j + 1
                    Ci[nz] = ia
                    nz += 1
                    x[ia] = Bx[pb] * Ax[pa]
                else:
                    x[ia] += Bx[pb] * Ax[pa]

        for pc in range(Cp[j], nz):
            Cx[pc] = x[Ci[pc]]

    Cp[Cn] = nz  # finalize the last column of C

    # cut the arrays to their nominal size nnz
    # Ci, Cx, Cnzmax = csc_sprealloc_f(Cn, Cp, Ci, Cx, 0)
    Cnzmax = Cp[Cn]
    Cinew = Ci[:Cnzmax]
    Cxnew = Cx[:Cnzmax]

    return Cm, Cn, Cp, Cinew, Cxnew, Cnzmax


# @nb.jit("f8[:](i8, i8, i4[:], i4[:], f8[:], f8[:])", parallel=False)
@nb.jit(cache=True)
def csc_mat_vec_ff(m, n, Ap, Ai, Ax, x):
    """
    Sparse matrix times dense column vector, y = A * x.
    :param m: number of rows
    :param n: number of columns
    :param Ap: pointers
    :param Ai: indices
    :param Ax: data
    :param x: vector x (n)
    :return: vector y (m)
    """

    assert n == x.shape[0]

    y = np.zeros(m, dtype=nb.float64)
    for j in range(n):
        for p in range(Ap[j], Ap[j + 1]):
            y[Ai[p]] += Ax[p] * x[j]
    return y


@nb.jit(cache=True)
def diag_positions(n, Ap, Ai):
    """
    get the positions of the diagonal in the CSC data scheme
    :param n: number of rows and columns (must be square)
    :param Ap: pointers
    :param Ai: indices
    :return: vector pos (n)
    """

    pos = np.empty(n, dtype=nb.int32)
    k = 0
    for j in range(n):
        pos[j] = -1 # to make evident that there is o diagonal position

        p = Ap[j]
        found = False
        while p < Ap[j+1] and not found:

            if Ai[p] == j:
                pos[j] = k
                found = True

            p += 1
            k += 1
    return pos


# @nb.jit("Tuple((i8, i8, i4[:], i4[:], f8[:]))(i8, i8, i4[:], i4[:], f8[:], i8)")
@nb.jit(cache=True)
def coo_to_csc(m, n, Ti, Tj, Tx, nnz):
    """
    C = compressed-column form of a triplet matrix T.
    The columns of T are not sorted, and duplicate entries may be present in T.

    :param m: row number
    :param n: column number
    :param Ti: array of row indices
    :param Tj: array of column indices
    :param Tx: array of data
    :param nnz: non-zero entries, if there are no duplicate entries, nnz = len(Tx)
    :return: Cm, Cn, Cp, Ci, Cx
    """

    Cm, Cn, Cp, Ci, Cx, nnz = csc_spalloc_f(m, n, nnz)  # allocate result

    w = np.zeros(n, dtype=nb.int32)  # get workspace

    for k in range(nnz):
        w[Tj[k]] += 1  # column counts

    csc_cumsum_i(Cp, w, n)  # column pointers

    for k in range(nnz):
        p = w[Tj[k]]
        w[Tj[k]] += 1
        Ci[p] = Ti[k]  # A(i,j) is the pth entry in C
        # if Cx is not None:
        Cx[p] = Tx[k]

    return Cm, Cn, Cp, Ci, Cx


# @nb.jit("void(i8, i8, i4[:], i4[:], f8[:], i4[:], i4[:], f8[:])")
@nb.jit(cache=True)
def csc_to_csr(m, n, Ap, Ai, Ax, Bp, Bi, Bx):
    """
    Convert a CSC Matrix into a CSR Matrix
    :param m: number of rows
    :param n: number of columns
    :param Ap: indptr of the CSC matrix
    :param Ai: indices of the CSC matrix
    :param Ax: data of the CSC matrix
    :param Bp: indptr of the CSR matrix (to compute, size 'm+1', has to be initialized to zeros)
    :param Bi: indices of the CSR matrix (to compute, size nnz)
    :param Bx: data of the CSR matrix (to compute, size nnz)
    """
    nnz = Ap[n]

    for k in range(nnz):
        Bp[Ai[k]] += 1

    cum_sum = 0
    for col in range(m):
        temp = Bp[col]
        Bp[col] = cum_sum
        cum_sum += temp
    Bp[m] = nnz

    for row in range(n):
        for jj in range(Ap[row], Ap[row+1]):
            col = Ai[jj]
            dest = Bp[col]
            Bi[dest] = row
            Bx[dest] = Ax[jj]
            Bp[col] += 1

    last = 0
    for col in range(m):
        temp = Bp[col]
        Bp[col] = last
        last = temp


# @nb.jit("Tuple((i8, i8, i4[:], i4[:], f8[:]))(i8, i8, i4[:], i4[:], f8[:])")
@nb.jit(cache=True)
def csc_transpose(m, n, Ap, Ai, Ax):
    """
    Transpose matrix
    :param m: A.m
    :param n: A.n
    :param Ap: A.indptr
    :param Ai: A.indices
    :param Ax: A.data
    :return: Cm, Cn, Cp, Ci, Cx
    """

    """
    Computes the transpose of a sparse matrix, C =A';

    @param A: column-compressed matrix
    @param allocate_values: pattern only if false, both pattern and values otherwise
    @return: C=A', null on error
    """

    Cm, Cn, Cp, Ci, Cx, Cnzmax = csc_spalloc_f(m=n, n=m, nzmax=Ap[n])  # allocate result

    w = ialloc(m)  # get workspace

    for p in range(Ap[n]):
        w[Ai[p]] += 1  # row counts

    csc_cumsum_i(Cp, w, m)  # row pointers

    for j in range(n):
        for p in range(Ap[j], Ap[j + 1]):
            q = w[Ai[p]]
            w[Ai[p]] += 1
            Ci[q] = j  # place A(i,j) as entry C(j,i)
            Cx[q] = Ax[p]

    return Cm, Cn, Cp, Ci, Cx


# @nb.jit("i4(i4, i4, i4[:])")
@nb.jit(cache=True)
def binary_find(N, x, array):
    """
    Binary search
    :param N: size of the array
    :param x: value
    :param array: array
    :return: position where it is found. -1 if it is not found
    """
    lower = 0
    upper = N

    while (lower + 1) < upper:
        mid = int((lower + upper) / 2)
        if x < array[mid]:
            upper = mid
        else:
            lower = mid

    if array[lower] <= x:
        return lower
    return -1


# @nb.jit("Tuple((i8, i4[:], i4[:], f8[:]))(i8, i8, i4[:], i4[:], f8[:], i4[:], i4[:])")
def csc_sub_matrix_old(Am, Anz, Ap, Ai, Ax, rows, cols):
    """
    Get SCS arbitrary sub-matrix
    :param Am: number of rows
    :param Anz: number of non-zero entries
    :param Ap: Column pointers
    :param Ai: Row indices
    :param Ax: Data
    :param rows: row indices to keep
    :param cols: column indices to keep
    :return: CSC sub-matrix (n, new_col_ptr, new_row_ind, new_val)
    """
    n_cols = len(cols)

    Bx = np.zeros(Anz, dtype=np.float64)
    Bi = np.empty(Anz, dtype=np.int32)
    Bp = np.empty(n_cols + 1, dtype=np.int32)

    n = 0
    p = 0
    Bp[p] = 0

    for j in cols:  # for each column selected ...
        i = 0
        for r in rows:
            for k in range(Ap[j], Ap[j + 1]):  # for each row of the column j of A...
                if Ai[k] == r:
                    Bx[n] = Ax[k]  # store the value
                    Bi[n] = i  # row index in the new matrix
                    i += 1
                    n += 1
            if i == 0:
                i += 1
        p += 1
        Bp[p] = n

    Bp[p] = n

    return n, Bp, Bi[:n], Bx[:n]


@nb.jit(cache=True)
def csc_sub_matrix(Am, Annz, Ap, Ai, Ax, rows, cols):
    """
    CSC matrix sub-matrix view
    :param Am: number of rows
    :param Annz: number of non-zero entries
    :param Ap: Column pointers
    :param Ai: Row indices
    :param Ax: Data
    :param rows: array of selected rows: must be sorted! to use the binary search
    :param cols: array of columns: should be sorted
    :return:
    """
    n_rows = len(rows)
    n_cols = len(cols)

    nnz = 0
    p = 0
    Bx = np.empty(Annz, dtype=nb.float64)  # data
    Bi = np.empty(Annz, dtype=nb.int32)  # indices
    Bp = np.empty(n_cols + 1, dtype=nb.int32)  # pointers
    Bp[p] = 0

    # generate lookup for the non immediate axis (for CSC it is the rows) -> index lookup
    lookup = np.zeros(Am, dtype=nb.int32)
    lookup[rows] = np.arange(len(rows), dtype=nb.int32)

    for j in cols:  # sliced columns

        for k in range(Ap[j], Ap[j + 1]):  # rows of A[:, j]

            # row index translation to the "rows" space
            i = Ai[k]
            ii = lookup[i]

            # Unselected rows also map to 0, so rows[0] confirms the match; with no rows there is nothing to read.
            if n_rows > 0 and rows[ii] == i:
                # entry found
                Bx[nnz] = Ax[k]
                Bi[nnz] = ii
                nnz += 1

        p += 1
        Bp[p] = nnz

    Bp[p] = nnz

    # numba does not support resize...
    # new_val = np.resize(new_val, nnz)
    # new_row_ind = np.resize(new_row_ind, nnz)

    return Bx, Bi, Bp, n_rows, n_cols, nnz


@nb.jit(cache=True)
def csc_sub_matrix_cols(Am, Anz, Ap, Ai, Ax, cols):
    """
    Get SCS arbitrary sub-matrix with all the rows
    :param Am: number of rows
    :param Anz: number of non-zero entries
    :param Ap: Column pointers
    :param Ai: Row indices
    :param Ax: Data
    :param cols: column indices to keep
    :return: CSC sub-matrix (n, new_col_ptr, new_row_ind, new_val)
    """

    n_cols = len(cols)
    n = 0
    p = 0
    Bx = np.empty(Anz, dtype=nb.float64)
    Bi = np.empty(Anz, dtype=nb.int32)
    Bp = np.empty(n_cols + 1, dtype=nb.int32)

    Bp[p] = 0

    for j in cols:  # for each column selected ...
        for k in range(Ap[j], Ap[j + 1]):  # for each row of the column j of A...
            # store the values if the row was found in rows
            Bx[n] = Ax[k]  # store the value
            Bi[n] = Ai[k]  # store the row index
            n += 1
        p += 1
        Bp[p] = n

    Bp[p] = n

    return n, Bp, Bi[:n], Bx[:n]


def csc_sub_matrix_rows(An, Anz, Ap, Ai, Ax, rows):
    """
    Get SCS arbitrary sub-matrix
    :param An: number of rows
    :param Anz: number of non-zero entries
    :param Ap: Column pointers
    :param Ai: Row indices
    :param Ax: Data
    :param rows: row indices to keep
    :return: CSC sub-matrix (n, new_col_ptr, new_row_ind, new_val)
    """
    n_rows = len(rows)
    n = 0
    p = 0
    Bx = np.zeros(Anz, dtype=np.float64)
    Bi = np.empty(Anz, dtype=np.int32)
    Bp = np.empty(An + 1, dtype=np.int32)

    Bp[p] = 0

    for j in range(An):  # for each column selected ...
        i = 0
        for r in rows:
            for k in range(Ap[j], Ap[j + 1]):  # for each row of the column j of A...
                if Ai[k] == r:
                    Bx[n] = Ax[k]  # store the value
                    Bi[n] = i  # row index in the new matrix
                    n += 1
                    i += 1
            if i == 0:
                i += 1
        p += 1
        Bp[p] = n

    Bp[p] = n

    return n, Bp, Bi[:n], Bx[:n]


# @nb.jit("f8[:, :](i8, i8, i4[:], i4[:], f8[:])")
def csc_to_dense(m, n, indptr, indices, data):
    """
    Convert csc matrix to dense
    :param m:
    :param n:
    :param indptr:
    :param indices:
    :param data:
    :return: 2d numpy array
    """
    val = np.zeros((m, n), dtype=np.float64)

    for j in range(n):
        for p in range(indptr[j], indptr[j + 1]):
            val[indices[p], j] = data[p]
    return val


# @nb.jit("Tuple((i4[:], i4[:], f8[:]))(i8, f8)")
@nb.jit(cache=True)
def csc_diagonal(m, value=1.0):
    """
    Build CSC diagonal matrix of the given value
    :param m: size
    :param value: value
    :return: CSC matrix
    """
    indptr = np.empty(m + 1, dtype=np.int32)
    indices = np.empty(m, dtype=np.int32)
    data = np.empty(m, dtype=np.float64)
    for i in range(m):
        indptr[i] = i
        indices[i] = i
        data[i] = value
    indptr[m] = m

    return indices, indptr, data


# @nb.jit("Tuple((i4[:], i4[:], f8[:]))(i8, f8[:])")
@nb.jit(cache=True)
def csc_diagonal_from_array(array):
    """

    :param m:
    :param array:
    :return:
    """
    m = len(array)
    indptr = np.zeros(m + 1, dtype=np.int32)
    indices = np.zeros(m, dtype=np.int32)
    data = np.zeros(m)

    for i in range(m):
        indptr[i] = i
        indices[i] = i
        data[i] = array[i]

    indptr[m] = m

    return data, indices, indptr


@nb.jit(cache=True)
def csc_diagonal_from_complex_array(array):
    """

    :param m:
    :param array:
    :return:
    """
    m = len(array)
    indptr = np.zeros(m + 1, dtype=np.int32)
    indices = np.zeros(m, dtype=np.int32)
    data = np.zeros(m, dtype=nb.complex128)

    for i in range(m):
        indptr[i] = i
        indices[i] = i
        data[i] = array[i]

    indptr[m] = m

    return data, indices, indptr


@nb.jit(cache=True)
def csc_diagonal_from_number(m: int, value: float):
    """

    :param m:
    :param value:
    :return:
    """
    indptr = np.zeros(m + 1, dtype=np.int32)
    indices = np.zeros(m, dtype=np.int32)
    data = np.zeros(m)

    for i in range(m):
        indptr[i] = i
        indices[i] = i
        data[i] = value

    indptr[m] = m

    return data, indices, indptr


@nb.jit(cache=True)
def csc_stack_4_by_4_ff(am, an, Ai, Ap, Ax,
                        bm, bn, Bi, Bp, Bx,
                        cm, cn, Ci, Cp, Cx,
                        dm, dn, Di, Dp, Dx):
    """
    stack csc sparse float matrices like this:
    | A | B |
    | C | D |

    :param am:
    :param an:
    :param Ai:
    :param Ap:
    :param Ax:
    :param bm:
    :param bn:
    :param Bi:
    :param Bp:
    :param Bx:
    :param cm:
    :param cn:
    :param Ci:
    :param Cp:
    :param Cx:
    :param dm:
    :param dn:
    :param Di:
    :param Dp:
    :param Dx:
    :return:
    """

    # check dimensional compatibility
    assert am == bm
    assert cm == dm
    assert an == cn
    assert bn == dn

    nnz = Ap[an] + Bp[bn] + Cp[cn] + Dp[dn]

    m = am + cm
    n = an + bn

    indptr = np.zeros(n + 1, dtype=nb.int32)
    indices = np.zeros(nnz, dtype=nb.int32)
    data = np.zeros(nnz, dtype=nb.float64)
    cnt = 0
    indptr[0] = 0
    for j in range(an):  # for every column, same as range(cols + 1) For A and C
        for k in range(Ap[j], Ap[j + 1]):  # for every entry in the column from A
            indices[cnt] = Ai[k]  # row index
            data[cnt] = Ax[k]
            cnt += 1

        for k in range(Cp[j], Cp[j + 1]):  # for every entry in the column from C
            indices[cnt] = Ci[k] + am  # row index
            data[cnt] = Cx[k]
            cnt += 1

        indptr[j + 1] = cnt

    for j in range(bn):  # for every column, same as range(cols + 1) For B and D
        for k in range(Bp[j], Bp[j + 1]):  # for every entry in the column from B
            indices[cnt] = Bi[k]  # row index
            data[cnt] = Bx[k]
            cnt += 1

        for k in range(Dp[j], Dp[j + 1]):  # for every entry in the column from D
            indices[cnt] = Di[k] + bm  # row index
            data[cnt] = Dx[k]
            cnt += 1

        indptr[an + j + 1] = cnt

    return m, n, indices, indptr, data



@nb.jit(cache=True)
def csc_stack_3_by_4_ff(am, an, Ai, Ap, Ax,
                        bm, bn, Bi, Bp, Bx,
                        cm, cn, Ci, Cp, Cx):
    """
    stack csc sparse float matrices like this:
    | A | B |
    | C | 0 |

    :param am:
    :param an:
    :param Ai:
    :param Ap:
    :param Ax:
    :param bm:
    :param bn:
    :param Bi:
    :param Bp:
    :param Bx:
    :param cm:
    :param cn:
    :param Ci:
    :param Cp:
    :param Cx:
    :return:
    """

    # check dimensional compatibility
    assert am == bm
    assert an == cn

    nnz = Ap[an] + Bp[bn] + Cp[cn]

    m = am + cm
    n = an + bn

    indptr = np.zeros(n + 1, dtype=nb.int32)
    indices = np.zeros(nnz, dtype=nb.int32)
    data = np.zeros(nnz, dtype=nb.float64)
    cnt = 0
    indptr[0] = 0
    for j in range(an):  # for every column, same as range(cols + 1) For A and C
        for k in range(Ap[j], Ap[j + 1]):  # for every entry in the column from A
            indices[cnt] = Ai[k]  # row index
            data[cnt] = Ax[k]
            cnt += 1

        for k in range(Cp[j], Cp[j + 1]):  # for every entry in the column from C
            indices[cnt] = Ci[k] + am  # row index
            data[cnt] = Cx[k]
            cnt += 1

        indptr[j + 1] = cnt

    for j in range(bn):  # for every column, same as range(cols + 1) For B and D
        for k in range(Bp[j], Bp[j + 1]):  # for every entry in the column from B
            indices[cnt] = Bi[k]  # row index
            data[cnt] = Bx[k]
            cnt += 1

        indptr[an + j + 1] = cnt

    return m, n, indices, indptr, data


@nb.jit(cache=True)
def csc_norm(n, Ap, Ax):
    """
    Computes the 1-norm of a sparse matrix = max (sum (abs (A))), largest
    column sum.

    @param A: column-compressed matrix
    @return: the 1-norm if successful, -1 on error
    """
    norm = 0

    for j in range(n):
        s = 0
        for p in range(Ap[j], Ap[j + 1]):
            s += abs(Ax[p])
        norm = max(norm, s)
    return norm


@nb.jit(cache=True)
def find_islands(node_number, indptr, indices):
    """
    Method to get the islands of a graph
    This is the non-recursive version
    :return: islands list where each element is a list of the node indices of the island
    """

    # Mark all the vertices as not visited
    visited = np.zeros(node_number, dtype=nb.boolean)

    # storage structure for the islands (list of lists)
    islands = List.empty_list(List.empty_list(nb.int64))

    # set the island index
    island_idx = 0

    # go though all the vertices...
    for node in range(node_number):

        # if the node has not been visited...
        if not visited[node]:

            # add new island, because the recursive process has already visited all the island connected to v
            # if island_idx >= len(islands):
            islands.append(List.empty_list(nb.int64))

            # ------------------------------------------------------------------------------------------------------
            # DFS: store in the island all the reachable vertices from current vertex "node"
            #
            # declare a stack with the initial node to visit (node)
            stack = List.empty_list(nb.int64)
            stack.append(node)

            while len(stack) > 0:

                # pick the first element of the stack
                v = stack.pop(0)

                # if v has not been visited...
                if not visited[v]:

                    # mark as visited
                    visited[v] = True

                    # add element to the island
                    islands[island_idx].append(v)

                    # Add the neighbours of v to the stack
                    start = indptr[v]
                    end = indptr[v + 1]
                    for i in range(start, end):
                        k = indices[i]  # get the column index in the CSC scheme
                        if not visited[k]:
                            stack.append(k)
            # ------------------------------------------------------------------------------------------------------

            # increase the islands index, because all the other connected vertices have been visited
            island_idx += 1

    # sort the islands to maintain raccord
    # for island in islands:
    #     island.sort()
    return islands



# @nb.jit("Tuple((i4[:], i4[:], f8[:], i8, i8))(i8, i4[:], i4[:], f8[:], i8[:])")
@nb.jit(cache=True)
def sp_submat_c_numba(nrows, ptrs, indices, values, cols):
    """
    slice CSC columns
    :param nrows: number of rows of the matrix
    :param ptrs: row pointers
    :param indices: column indices
    :param values: data
    :param cols: vector of columns to slice
    :return: new_indices, new_col_ptr, new_val, nrows, ncols
    """
    # pass1: determine the number of non-zeros
    nnz = 0
    for j in cols:
        for k in range(ptrs[j], ptrs[j+1]):
            nnz += 1

    # pass2: size the vector and perform the slicing
    ncols = len(cols)
    n = 0
    p = 0

    new_val = np.empty(nnz, dtype=nb.float64)
    new_indices = np.empty(nnz, dtype=nb.int32)
    new_col_ptr = np.empty(ncols + 1, dtype=nb.int32)

    new_col_ptr[p] = 0

    for j in cols:
        for k in range(ptrs[j], ptrs[j + 1]):
            new_val[n] = values[k]
            new_indices[n] = indices[k]
            n += 1

        p += 1
        new_col_ptr[p] = n

    return new_indices, new_col_ptr, new_val, nrows, ncols


@nb.jit(nogil=True, fastmath=True, cache=True)
def csc_stack_2d_ff_row_major(mats_data, mats_indptr, mats_indices, mats_cols, mats_rows, m_rows=1, m_cols=1):
    """
    Assemble matrix from a list of matrices representing a "super matrix"

    |mat11 | mat12 | mat13 |
    |mat21 | mat22 | mat23 |

    turns into:

    mats = [mat11, mat12, mat13, mat21, mat22, mat23]
    m_rows = 2
    m_cols = 3

    :param mats_data: array of numpy arrays with the data of each CSC matrix
    :param mats_indptr: array of numpy arrays with the indptr of each CSC matrix
    :param mats_indices: array of numpy arrays with the indices of each CSC matrix
    :param mats_cols: array with the number of columns of each CSC matrix
    :param mats_rows: array with the number of rows of each CSC matrix
    :param m_rows: number of rows of the mats structure
    :param m_cols: number of cols of the mats structure
    :return: Final assembled matrix
    """

    """
    Row major: A(r,c) element is at A[c + r * n_columns]; 
    Col major: A(r,c) element is at A[r + c * n_rows];    
    """

    # pass 1: compute the number of non zero
    nnz = 0
    nrows = 0
    ncols = 0
    for r in range(m_rows):
        nrows += mats_rows[r * m_cols]  # equivalent to mats[r, 0]
        for c in range(m_cols):
            col = mats_cols[c + r * m_cols]  # equivalent to mats[r, c]
            nnz += mats_indptr[r * m_cols + c][col]
            if r == 0:
                ncols += col

    # pass 2: fill in the data
    indptr = np.empty(ncols + 1, dtype=np.int32)
    indices = np.empty(nnz, dtype=np.int32)
    data = np.empty(nnz, dtype=np.float64)
    cnt = 0
    indptr[0] = 0
    offset_col = 0
    for c in range(m_cols):  # for each column of the array of matrices

        # number of columns
        n = mats_cols[c]  # equivalent to mats[0, c]

        if n > 0:
            for j in range(n):  # for every column of the column of matrices

                offset_row = 0

                for r in range(m_rows):  # for each row of the array of rows

                    # number of rows
                    m = mats_rows[r * m_cols + c]  # equivalent to mats[r, c].shape[0]

                    if m > 0:
                        Ap = mats_indptr[r * m_cols + c]
                        Ai = mats_indices[r * m_cols + c]
                        Ax = mats_data[r * m_cols + c]

                        for k in range(Ap[j], Ap[j + 1]):  # for every entry in the column from A
                            indices[cnt] = Ai[k] + offset_row  # row index
                            data[cnt] = Ax[k]
                            cnt += 1

                        offset_row += m

                indptr[offset_col + j + 1] = cnt
            offset_col += n

    return data, indices, indptr, nrows, ncols


@nb.jit(nogil=True, fastmath=True, cache=True)
def csc_stack_2d_ff_col_major(mats_data, mats_indptr, mats_indices, mats_cols, mats_rows, m_rows=1, m_cols=1):
    """
    Assemble matrix from a list of matrices representing a "super matrix"

    |mat11 | mat12 | mat13 |
    |mat21 | mat22 | mat23 |

    turns into:

    mats = [mat11, mat12, mat13, mat21, mat22, mat23]
    m_rows = 2
    m_cols = 3

    :param mats_data: array of numpy arrays with the data of each CSC matrix
    :param mats_indptr: array of numpy arrays with the indptr of each CSC matrix
    :param mats_indices: array of numpy arrays with the indices of each CSC matrix
    :param mats_cols: array with the number of columns of each CSC matrix
    :param mats_rows: array with the number of rows of each CSC matrix
    :param m_rows: number of rows of the mats structure
    :param m_cols: number of cols of the mats structure
    :return: Final assembled matrix
    """

    """
    Col major: A(r,c) element is at A[r + c * n_rows];    
    """

    # pass 1: compute the number of non zero
    nnz = 0
    nrows = 0
    ncols = 0
    for r in range(m_rows):
        nrows += mats_rows[r]  # equivalent to mats[r, 0]
        for c in range(m_cols):
            col = mats_cols[r + c * m_rows]  # equivalent to mats[r, c]
            nnz += mats_indptr[r + c * m_rows][col]
            if r == 0:
                ncols += col

    # pass 2: fill in the data
    indptr = np.empty(ncols + 1, dtype=np.int32)
    indices = np.empty(nnz, dtype=np.int32)
    data = np.empty(nnz, dtype=np.float64)
    cnt = 0
    indptr[0] = 0
    offset_col = 0
    for c in range(m_cols):  # for each column of the array of matrices

        # number of columns
        n = mats_cols[c * m_rows]  # equivalent to mats[0, c]

        if n > 0:
            for j in range(n):  # for every column of the column of matrices

                offset_row = 0

                for r in range(m_rows):  # for each row of the array of rows

                    # number of rows
                    m = mats_rows[r + c * m_rows]  # equivalent to mats[r, c].shape[0]

                    if m > 0:
                        Ap = mats_indptr[r + c * m_rows]
                        Ai = mats_indices[r + c * m_rows]
                        Ax = mats_data[r + c * m_rows]

                        for k in range(Ap[j], Ap[j + 1]):  # for every entry in the column from A
                            indices[cnt] = Ai[k] + offset_row  # row index
                            data[cnt] = Ax[k]
                            cnt += 1

                        offset_row += m

                indptr[offset_col + j + 1] = cnt
            offset_col += n

    return data, indices, indptr, nrows, ncols


@nb.jit(cache=True)
def dense_to_csc_numba(mat: Mat, threshold: float) -> Tuple[Vec, IntVec, IntVec]:
    """
    Extract the sparse matrix from a dense matrix where abs values are below a threshold
    :param mat: dense matrix
    :param threshold: threshold
    :return: data, indices, indptr
    """
    n_row, n_col = mat.shape

    indptr = np.empty(n_col + 1)
    indices = np.empty(n_row * n_col)
    data = np.empty(n_row * n_col)
    k = 0
    for j in range(n_col):

        indptr[j] = k

        for i in range(n_row):

            if abs(mat[i, j]) > threshold:
                data[k] = mat[i, j]
                indices[k] = i
                k += 1

    indptr[n_col] = k
    if k < (n_col * n_row):
        data = data[:k]
        indices = indices[:k]

    return data, indices, indptr


@nb.jit(cache=True)
def get_sparse_array_numba(arr: Vec, threshold: float) -> Tuple[Vec, IntVec]:
    """
    Extract the sparse array from a dense array where abs values are below a threshold
    :param arr: dense matrix
    :param threshold: threshold
    :return: data, indices
    """
    n = len(arr)

    indices = np.empty(n, dtype=nb.int32)
    data = np.empty(n)
    k = 0
    for i in range(n):

        if abs(arr[i]) > threshold:
            data[k] = arr[i]
            indices[k] = i
            k += 1

    if k < n:
        data = data[:k]
        indices = indices[:k]

    return data, indices


@nb.njit(cache=True)
def _csc_canonicalize_f(m: int,
                        n: int,
                        Ap: IntVec,
                        Ai: IntVec,
                        Ax: Vec) -> Tuple[IntVec, IntVec, Vec]:
    """Sum duplicate row entries and sort row indices per column for a real CSC matrix.

    :param m: Number of rows.
    :param n: Number of columns.
    :param Ap: Raw CSC column pointers.
    :param Ai: Raw CSC row indices.
    :param Ax: Raw CSC values.
    :return: Canonical ``(Cp, Ci, Cx)`` with sorted unique row indices per column.
    """
    raw_nnz: int = int(Ap[n])
    Cp: IntVec = np.empty(n + 1, dtype=np.int32)
    Ci: IntVec = np.empty(raw_nnz, dtype=np.int32)
    Cx: Vec = np.empty(raw_nnz, dtype=np.float64)
    w: IntVec = np.full(m, -1, dtype=np.int32)
    nz: int = 0
    for col in range(n):
        Cp[col] = nz
        start: int = int(Ap[col])
        end: int = int(Ap[col + 1])
        for p in range(start, end):
            row: int = int(Ai[p])
            pos: int = int(w[row])
            if pos >= Cp[col]:
                Cx[pos] += Ax[p]
            else:
                w[row] = nz
                Ci[nz] = row
                Cx[nz] = Ax[p]
                nz += 1
        col_start: int = int(Cp[col])
        if nz - col_start > 1:
            order: IntVec = np.argsort(Ci[col_start:nz])
            Ci[col_start:nz] = Ci[col_start:nz][order]
            Cx[col_start:nz] = Cx[col_start:nz][order]
        else:
            pass
    Cp[n] = nz
    return Cp, Ci[:nz], Cx[:nz]


@nb.njit(cache=True)
def _csc_canonicalize_cx(m: int,
                         n: int,
                         Ap: IntVec,
                         Ai: IntVec,
                         Ax: CxVec) -> Tuple[IntVec, IntVec, CxVec]:
    """Sum duplicate row entries and sort row indices per column for a complex CSC matrix.

    :param m: Number of rows.
    :param n: Number of columns.
    :param Ap: Raw CSC column pointers.
    :param Ai: Raw CSC row indices.
    :param Ax: Raw CSC complex values.
    :return: Canonical ``(Cp, Ci, Cx)`` with sorted unique row indices per column.
    """
    raw_nnz: int = int(Ap[n])
    Cp: IntVec = np.empty(n + 1, dtype=np.int32)
    Ci: IntVec = np.empty(raw_nnz, dtype=np.int32)
    Cx: CxVec = np.empty(raw_nnz, dtype=np.complex128)
    w: IntVec = np.full(m, -1, dtype=np.int32)
    nz: int = 0
    for col in range(n):
        Cp[col] = nz
        start: int = int(Ap[col])
        end: int = int(Ap[col + 1])
        for p in range(start, end):
            row: int = int(Ai[p])
            pos: int = int(w[row])
            if pos >= Cp[col]:
                Cx[pos] += Ax[p]
            else:
                w[row] = nz
                Ci[nz] = row
                Cx[nz] = Ax[p]
                nz += 1
        col_start: int = int(Cp[col])
        if nz - col_start > 1:
            order: IntVec = np.argsort(Ci[col_start:nz])
            Ci[col_start:nz] = Ci[col_start:nz][order]
            Cx[col_start:nz] = Cx[col_start:nz][order]
        else:
            pass
    Cp[n] = nz
    return Cp, Ci[:nz], Cx[:nz]


@nb.njit(cache=True)
def coo_to_csc_canonical_f(m: int,
                           n: int,
                           Ti: IntVec,
                           Tj: IntVec,
                           Tx: Vec) -> Tuple[IntVec, IntVec, Vec]:
    """Build a canonical real CSC matrix from COO triplets, summing duplicates.

    :param m: Number of rows.
    :param n: Number of columns.
    :param Ti: Row indices.
    :param Tj: Column indices.
    :param Tx: Nonzero values.
    :return: Canonical ``(Cp, Ci, Cx)``.
    """
    nnz: int = len(Tx)
    _, _, Ap, Ai, Ax = coo_to_csc(m, n, Ti, Tj, Tx, nnz)
    return _csc_canonicalize_f(m, n, Ap, Ai, Ax)


@nb.njit(cache=True)
def coo_to_csc_canonical_cx(m: int,
                            n: int,
                            Ti: IntVec,
                            Tj: IntVec,
                            Tx: CxVec) -> Tuple[IntVec, IntVec, CxVec]:
    """Build a canonical complex CSC matrix from COO triplets, summing duplicates.

    :param m: Number of rows.
    :param n: Number of columns.
    :param Ti: Row indices.
    :param Tj: Column indices.
    :param Tx: Nonzero complex values.
    :return: Canonical ``(Cp, Ci, Cx)``.
    """
    nnz: int = len(Tx)
    Ap: IntVec = np.zeros(n + 1, dtype=np.int32)
    Ai: IntVec = np.empty(nnz, dtype=np.int32)
    Ax: CxVec = np.empty(nnz, dtype=np.complex128)
    w: IntVec = np.zeros(n, dtype=np.int32)
    for k in range(nnz):
        w[Tj[k]] += 1
    csc_cumsum_i(Ap, w, n)
    for k in range(nnz):
        p: int = int(w[Tj[k]])
        w[Tj[k]] += 1
        Ai[p] = Ti[k]
        Ax[p] = Tx[k]
    return _csc_canonicalize_cx(m, n, Ap, Ai, Ax)


@nb.njit(cache=True)
def csc_transpose_cx(m: int,
                     n: int,
                     Ap: IntVec,
                     Ai: IntVec,
                     Ax: CxVec) -> Tuple[int, int, IntVec, IntVec, CxVec]:
    """Transpose a complex CSC matrix.

    :param m: Number of rows of ``A``.
    :param n: Number of columns of ``A``.
    :param Ap: Column pointers of ``A``.
    :param Ai: Row indices of ``A``.
    :param Ax: Complex values of ``A``.
    :return: ``(n, m, Bp, Bi, Bx)`` transpose CSC buffers.
    """
    nnz: int = int(Ap[n])
    Bp: IntVec = np.zeros(m + 1, dtype=np.int32)
    Bi: IntVec = np.empty(nnz, dtype=np.int32)
    Bx: CxVec = np.empty(nnz, dtype=np.complex128)
    w: IntVec = np.zeros(m, dtype=np.int32)
    for p in range(nnz):
        w[Ai[p]] += 1
    csc_cumsum_i(Bp, w, m)
    for j in range(n):
        for p in range(int(Ap[j]), int(Ap[j + 1])):
            q: int = int(w[Ai[p]])
            w[Ai[p]] += 1
            Bi[q] = j
            Bx[q] = Ax[p]
    return n, m, Bp, Bi, Bx


@nb.njit(cache=True)
def csc_add_cx(Am: int,
               An: int,
               Ap: IntVec,
               Ai: IntVec,
               Ax: CxVec,
               Bm: int,
               Bn: int,
               Bp: IntVec,
               Bi: IntVec,
               Bx: CxVec,
               alpha: complex,
               beta: complex) -> Tuple[int, int, IntVec, IntVec, CxVec]:
    """Compute ``alpha * A + beta * B`` for complex CSC matrices.

    :param Am: Rows of ``A``.
    :param An: Columns of ``A``.
    :param Ap: Column pointers of ``A``.
    :param Ai: Row indices of ``A``.
    :param Ax: Complex values of ``A``.
    :param Bm: Rows of ``B``.
    :param Bn: Columns of ``B``.
    :param Bp: Column pointers of ``B``.
    :param Bi: Row indices of ``B``.
    :param Bx: Complex values of ``B``.
    :param alpha: Scalar multiplier for ``A``.
    :param beta: Scalar multiplier for ``B``.
    :return: ``(Am, An, Cp, Ci, Cx)``.
    """
    nzmax: int = int(Ap[An]) + int(Bp[Bn])
    Cp: IntVec = np.empty(An + 1, dtype=np.int32)
    Ci: IntVec = np.empty(nzmax, dtype=np.int32)
    Cx: CxVec = np.empty(nzmax, dtype=np.complex128)
    w: IntVec = np.zeros(Am, dtype=np.int32)
    x: CxVec = np.zeros(Am, dtype=np.complex128)
    nz: int = 0
    for j in range(An):
        Cp[j] = nz
        mark: int = j + 1
        for p in range(int(Ap[j]), int(Ap[j + 1])):
            i: int = int(Ai[p])
            if w[i] < mark:
                w[i] = mark
                Ci[nz] = i
                nz += 1
                x[i] = alpha * Ax[p]
            else:
                x[i] += alpha * Ax[p]
        for p in range(int(Bp[j]), int(Bp[j + 1])):
            i = int(Bi[p])
            if w[i] < mark:
                w[i] = mark
                Ci[nz] = i
                nz += 1
                x[i] = beta * Bx[p]
            else:
                x[i] += beta * Bx[p]
        for p in range(int(Cp[j]), nz):
            Cx[p] = x[Ci[p]]
    Cp[An] = nz
    return Am, An, Cp, Ci[:nz], Cx[:nz]


@nb.njit(cache=True)
def csc_multiply_cx(Am: int,
                    An: int,
                    Ap: IntVec,
                    Ai: IntVec,
                    Ax: CxVec,
                    Bm: int,
                    Bn: int,
                    Bp: IntVec,
                    Bi: IntVec,
                    Bx: CxVec) -> Tuple[int, int, IntVec, IntVec, CxVec]:
    """Compute ``A @ B`` for complex CSC matrices.

    :param Am: Rows of ``A``.
    :param An: Columns of ``A``.
    :param Ap: Column pointers of ``A``.
    :param Ai: Row indices of ``A``.
    :param Ax: Complex values of ``A``.
    :param Bm: Rows of ``B``.
    :param Bn: Columns of ``B``.
    :param Bp: Column pointers of ``B``.
    :param Bi: Row indices of ``B``.
    :param Bx: Complex values of ``B``.
    :return: ``(Am, Bn, Cp, Ci, Cx)``.
    """
    anz: int = int(Ap[An])
    bnz: int = int(Bp[Bn])
    nzmax: int = max(int(math.sqrt(max(Am, 1))) * anz + bnz, 1)
    Cp: IntVec = np.empty(Bn + 1, dtype=np.int32)
    Ci: IntVec = np.empty(nzmax, dtype=np.int32)
    Cx: CxVec = np.empty(nzmax, dtype=np.complex128)
    w: IntVec = np.zeros(Am, dtype=np.int32)
    x: CxVec = np.zeros(Am, dtype=np.complex128)
    nz: int = 0
    for j in range(Bn):
        if nz + Am > nzmax:
            new_nzmax: int = 2 * nzmax + Am
            new_Ci: IntVec = np.empty(new_nzmax, dtype=np.int32)
            new_Cx: CxVec = np.empty(new_nzmax, dtype=np.complex128)
            new_Ci[:nz] = Ci[:nz]
            new_Cx[:nz] = Cx[:nz]
            Ci = new_Ci
            Cx = new_Cx
            nzmax = new_nzmax
        else:
            pass
        Cp[j] = nz
        mark: int = j + 1
        for k in range(int(Bp[j]), int(Bp[j + 1])):
            b_row: int = int(Bi[k])
            b_val: complex = Bx[k]
            for p in range(int(Ap[b_row]), int(Ap[b_row + 1])):
                i: int = int(Ai[p])
                if w[i] < mark:
                    w[i] = mark
                    Ci[nz] = i
                    nz += 1
                    x[i] = b_val * Ax[p]
                else:
                    x[i] += b_val * Ax[p]
        for p in range(int(Cp[j]), nz):
            Cx[p] = x[Ci[p]]
    Cp[Bn] = nz
    return Am, Bn, Cp, Ci[:nz], Cx[:nz]


@nb.njit(cache=True)
def csc_mat_vec_cx(m: int,
                   n: int,
                   Ap: IntVec,
                   Ai: IntVec,
                   Ax: CxVec,
                   x: CxVec) -> CxVec:
    """Compute ``A @ x`` for a complex CSC matrix and complex vector.

    :param m: Number of rows.
    :param n: Number of columns.
    :param Ap: Column pointers.
    :param Ai: Row indices.
    :param Ax: Complex values.
    :param x: Right-hand side vector.
    :return: Dense complex product vector.
    """
    y: CxVec = np.zeros(m, dtype=np.complex128)
    for j in range(n):
        xj: complex = x[j]
        for p in range(int(Ap[j]), int(Ap[j + 1])):
            y[Ai[p]] += Ax[p] * xj
    return y


@nb.njit(cache=True)
def csc_stack_2d_cx_row_major(mats_data: List,
                              mats_indptr: List,
                              mats_indices: List,
                              mats_cols: IntVec,
                              mats_rows: IntVec,
                              m_rows: int,
                              m_cols: int) -> Tuple[int, int, IntVec, IntVec, CxVec]:
    """Stack complex CSC blocks row-major into one complex CSC matrix.

    :param mats_data: Typed list of block ``data`` arrays.
    :param mats_indptr: Typed list of block ``indptr`` arrays.
    :param mats_indices: Typed list of block ``indices`` arrays.
    :param mats_cols: Column counts per block.
    :param mats_rows: Row counts per block.
    :param m_rows: Block grid row count.
    :param m_cols: Block grid column count.
    :return: ``(total_rows, total_cols, Ci, Cp, Cx)``.
    """
    n_rows: int = 0
    for i in range(m_rows):
        n_rows += int(mats_rows[i * m_cols])
    n_cols: int = 0
    for j in range(m_cols):
        n_cols += int(mats_cols[j])
    nnz: int = 0
    for k in range(len(mats_data)):
        nnz += len(mats_data[k])

    Ci: IntVec = np.empty(nnz, dtype=np.int32)
    Cp: IntVec = np.empty(n_cols + 1, dtype=np.int32)
    Cx: CxVec = np.empty(nnz, dtype=np.complex128)

    elem_idx: int = 0
    col_idx: int = 0
    for j in range(m_cols):
        col_count: int = int(mats_cols[j])
        for jc in range(col_count):
            Cp[col_idx] = elem_idx
            row_offset: int = 0
            for i in range(m_rows):
                idx: int = i * m_cols + j
                Ap: IntVec = mats_indptr[idx]
                Ai: IntVec = mats_indices[idx]
                Ax: CxVec = mats_data[idx]
                for p in range(int(Ap[jc]), int(Ap[jc + 1])):
                    Ci[elem_idx] = int(Ai[p]) + row_offset
                    Cx[elem_idx] = Ax[p]
                    elem_idx += 1
                row_offset += int(mats_rows[idx])
            col_idx += 1
    Cp[n_cols] = elem_idx
    return n_rows, n_cols, Ci, Cp, Cx


@nb.njit(cache=True)
def csc_sub_matrix_rows_cx(An: int,
                           Annz: int,
                           Ap: IntVec,
                           Ai: IntVec,
                           Ax: CxVec,
                           rows: IntVec) -> Tuple[int, int, IntVec, IntVec, CxVec]:
    """Slice rows of a complex CSC matrix.

    :param An: Number of columns of ``A``.
    :param Annz: Number of nonzeros in ``A``.
    :param Ap: Column pointers of ``A``.
    :param Ai: Row indices of ``A``.
    :param Ax: Complex values of ``A``.
    :param rows: Selected row indices.
    :return: ``(len(rows), An, Bp, Bi, Bx)``.
    """
    n_rows_new: int = len(rows)
    max_row: int = 0
    for p in range(Annz):
        if int(Ai[p]) > max_row:
            max_row = int(Ai[p])
        else:
            pass
    for r in range(n_rows_new):
        if int(rows[r]) > max_row:
            max_row = int(rows[r])
        else:
            pass
    row_map: IntVec = np.full(max_row + 1, -1, dtype=np.int32)
    for r in range(n_rows_new):
        row_map[int(rows[r])] = r
    Bp: IntVec = np.empty(An + 1, dtype=np.int32)
    Bi: IntVec = np.empty(Annz, dtype=np.int32)
    Bx: CxVec = np.empty(Annz, dtype=np.complex128)
    nz: int = 0
    for j in range(An):
        Bp[j] = nz
        for p in range(int(Ap[j]), int(Ap[j + 1])):
            mapped: int = int(row_map[int(Ai[p])])
            if mapped >= 0:
                Bi[nz] = mapped
                Bx[nz] = Ax[p]
                nz += 1
            else:
                pass
    Bp[An] = nz
    return n_rows_new, An, Bp, Bi[:nz], Bx[:nz]


@nb.njit(cache=True)
def csc_to_dense_cx(m: int,
                    n: int,
                    indptr: IntVec,
                    indices: IntVec,
                    data: CxVec) -> CxMat:
    """Convert complex CSC arrays to a dense 2D array.

    :param m: Number of rows.
    :param n: Number of columns.
    :param indptr: CSC column pointers.
    :param indices: CSC row indices.
    :param data: CSC complex values.
    :return: Dense complex array of shape ``(m, n)``.
    """
    out: CxMat = np.zeros((m, n), dtype=np.complex128)
    for j in range(n):
        for p in range(int(indptr[j]), int(indptr[j + 1])):
            out[int(indices[p]), j] = data[p]
    return out


@nb.njit(cache=True)
def _csc_sub_matrix_rows_f(An: int,
                           Annz: int,
                           Ap: IntVec,
                           Ai: IntVec,
                           Ax: Vec,
                           rows: IntVec) -> Tuple[int, int, IntVec, IntVec, Vec]:
    """Slice rows of a real float64 CSC matrix with sorted row indices per column.

    :param An: Number of columns of ``A``.
    :param Annz: Number of nonzeros in ``A``.
    :param Ap: Column pointers of ``A``.
    :param Ai: Row indices of ``A``.
    :param Ax: Float64 values of ``A``.
    :param rows: Selected row indices.
    :return: ``(len(rows), An, Bp, Bi, Bx)``.
    """
    n_rows_new: int = len(rows)
    max_row: int = 0
    for p in range(Annz):
        if int(Ai[p]) > max_row:
            max_row = int(Ai[p])
        else:
            pass
    for r in range(n_rows_new):
        if int(rows[r]) > max_row:
            max_row = int(rows[r])
        else:
            pass
    row_map: IntVec = np.full(max_row + 1, -1, dtype=np.int32)
    for r in range(n_rows_new):
        row_map[int(rows[r])] = r
    Bp: IntVec = np.empty(An + 1, dtype=np.int32)
    Bi: IntVec = np.empty(Annz, dtype=np.int32)
    Bx: Vec = np.empty(Annz, dtype=np.float64)
    nz: int = 0
    for j in range(An):
        col_start: int = nz
        Bp[j] = nz
        for p in range(int(Ap[j]), int(Ap[j + 1])):
            mapped: int = int(row_map[int(Ai[p])])
            if mapped >= 0:
                Bi[nz] = mapped
                Bx[nz] = Ax[p]
                nz += 1
            else:
                pass
        if nz - col_start > 1:
            order: IntVec = np.argsort(Bi[col_start:nz])
            Bi[col_start:nz] = Bi[col_start:nz][order]
            Bx[col_start:nz] = Bx[col_start:nz][order]
        else:
            pass
    Bp[An] = nz
    return n_rows_new, An, Bp, Bi[:nz], Bx[:nz]


@nb.njit(cache=True)
def _csc_sub_matrix_cols_f(am: int,
                           ap: IntVec,
                           ai: IntVec,
                           ax: Vec,
                           cols: IntVec) -> Tuple[int, int, IntVec, IntVec, Vec]:
    """Slice selected columns from a real float64 CSC matrix.

    :param am: Number of rows of the input matrix.
    :param ap: Column pointers of the input matrix.
    :param ai: Row indices of the input matrix.
    :param ax: Float64 values of the input matrix.
    :param cols: 1D int32 array of column indices to extract.
    :return: ``(m, n_cols, Bp, Bi, Bx)``.
    """
    n_cols: int = len(cols)
    total_nnz: int = 0
    for c_idx in range(n_cols):
        j: int = cols[c_idx]
        total_nnz += ap[j + 1] - ap[j]
    bp: IntVec = np.empty(n_cols + 1, dtype=np.int32)
    bi: IntVec = np.empty(total_nnz, dtype=np.int32)
    bx: Vec = np.empty(total_nnz, dtype=np.float64)
    pos: int = 0
    bp[0] = 0
    for c_idx in range(n_cols):
        j = cols[c_idx]
        for k in range(ap[j], ap[j + 1]):
            bi[pos] = ai[k]
            bx[pos] = ax[k]
            pos += 1
        bp[c_idx + 1] = pos
    return am, n_cols, bp, bi, bx


@nb.njit(cache=True)
def _csc_sub_matrix_cols_cx(am: int,
                            ap: IntVec,
                            ai: IntVec,
                            ax: CxVec,
                            cols: IntVec) -> Tuple[int, int, IntVec, IntVec, CxVec]:
    """Slice selected columns from a complex128 CSC matrix.

    :param am: Number of rows of the input matrix.
    :param ap: Column pointers of the input matrix.
    :param ai: Row indices of the input matrix.
    :param ax: Complex128 values of the input matrix.
    :param cols: 1D int32 array of column indices to extract.
    :return: ``(m, n_cols, Bp, Bi, Bx)``.
    """
    n_cols: int = len(cols)
    total_nnz: int = 0
    for c_idx in range(n_cols):
        j: int = cols[c_idx]
        total_nnz += ap[j + 1] - ap[j]
    bp: IntVec = np.empty(n_cols + 1, dtype=np.int32)
    bi: IntVec = np.empty(total_nnz, dtype=np.int32)
    bx: CxVec = np.empty(total_nnz, dtype=np.complex128)
    pos: int = 0
    bp[0] = 0
    for c_idx in range(n_cols):
        j = cols[c_idx]
        for k in range(ap[j], ap[j + 1]):
            bi[pos] = ai[k]
            bx[pos] = ax[k]
            pos += 1
        bp[c_idx + 1] = pos
    return am, n_cols, bp, bi, bx


@nb.njit(cache=True)
def _csc_diagonal_f(m: int, n: int, ap: IntVec, ai: IntVec, ax: Vec) -> Vec:
    """Extract the main diagonal of a real float64 CSC matrix.

    :param m: Number of rows.
    :param n: Number of columns.
    :param ap: Column pointers.
    :param ai: Row indices.
    :param ax: Float64 values.
    :return: Dense 1D float64 diagonal vector of length ``min(m, n)``.
    """
    k_diag: int = m if m < n else n
    out: Vec = np.zeros(k_diag, dtype=np.float64)
    for j in range(k_diag):
        for p in range(ap[j], ap[j + 1]):
            if ai[p] == j:
                out[j] += ax[p]
            else:
                pass
    return out


@nb.njit(cache=True)
def _csc_diagonal_cx(m: int, n: int, ap: IntVec, ai: IntVec, ax: CxVec) -> CxVec:
    """Extract the main diagonal of a complex128 CSC matrix.

    :param m: Number of rows.
    :param n: Number of columns.
    :param ap: Column pointers.
    :param ai: Row indices.
    :param ax: Complex128 values.
    :return: Dense 1D complex128 diagonal vector of length ``min(m, n)``.
    """
    k_diag: int = m if m < n else n
    out: CxVec = np.zeros(k_diag, dtype=np.complex128)
    for j in range(k_diag):
        for p in range(ap[j], ap[j + 1]):
            if ai[p] == j:
                out[j] += ax[p]
            else:
                pass
    return out


class Csc:
    """Pure NumPy/Numba CSC sparse matrix with zero SciPy dependency."""

    __slots__ = ("shape", "indptr", "indices", "data", "nnz", "dtype")

    format = "csc"
    has_canonical_format = True

    def sort_indices(self) -> None:
        """Sort row indices per column in-place."""
        if self.is_complex:
            cp, ci, cx = _csc_canonicalize_cx(self.shape[0], self.shape[1], self.indptr, self.indices, self.data)
        else:
            cp, ci, cx = _csc_canonicalize_f(self.shape[0], self.shape[1], self.indptr, self.indices, self.data)
        self.indptr = cp
        self.indices = ci
        self.data = cx
        self.nnz = int(cp[self.shape[1]]) if self.shape[1] >= 0 else 0

    def sum_duplicates(self) -> None:
        """Sum duplicate entries and sort row indices per column in-place."""
        self.sort_indices()

    def __init__(self,
                 m: int,
                 n: int,
                 indptr: IntVec,
                 indices: IntVec,
                 data: Union[Vec, CxVec]) -> None:
        """Bind CSC buffers into a lightweight matrix object.

        :param m: Number of rows.
        :param n: Number of columns.
        :param indptr: Column pointers (``int32``).
        :param indices: Row indices (``int32``).
        :param data: Nonzero values (``float64`` or ``complex128``).
        :return: Nothing.
        """
        self.shape: Tuple[int, int] = (int(m), int(n))
        self.indptr: IntVec = np.asarray(indptr, dtype=np.int32)
        self.indices: IntVec = np.asarray(indices, dtype=np.int32)
        if np.issubdtype(data.dtype, np.complexfloating):
            self.data: Union[Vec, CxVec] = np.asarray(data, dtype=np.complex128)
        else:
            self.data = np.asarray(data, dtype=np.float64)
        self.nnz: int = int(self.indptr[n]) if n >= 0 else 0
        self.dtype = data.dtype

    @property
    def is_complex(self) -> bool:
        """Return whether the stored data is complex.

        :return: True when ``data`` has complex dtype.
        """
        return np.iscomplexobj(self.data)

    def copy(self) -> "Csc":
        """Return a deep copy of this CSC matrix.

        :return: Copied ``Csc`` instance.
        """
        return Csc(self.shape[0], self.shape[1],
                   self.indptr.copy(), self.indices.copy(), self.data.copy())

    def tocsc(self) -> "Csc":
        """Return ``self`` (already CSC).

        :return: ``self``.
        """
        return self

    def astype_complex(self) -> "Csc":
        """Return a complex128 view/copy of this CSC matrix.

        :return: Complex ``Csc`` instance.
        """
        if self.is_complex:
            return self
        else:
            return Csc(self.shape[0], self.shape[1],
                       self.indptr, self.indices, self.data.astype(np.complex128))

    @property
    def real(self) -> "Csc":
        """Return the real part as a float64 ``Csc`` matrix.

        :return: Real ``Csc`` matrix.
        """
        return Csc(self.shape[0], self.shape[1],
                   self.indptr, self.indices, np.asarray(self.data.real, dtype=np.float64))

    @property
    def imag(self) -> "Csc":
        """Return the imaginary part as a float64 ``Csc`` matrix.

        :return: Imaginary ``Csc`` matrix.
        """
        return Csc(self.shape[0], self.shape[1],
                   self.indptr, self.indices, np.asarray(self.data.imag, dtype=np.float64))

    def conj(self) -> "Csc":
        """Return the elementwise complex conjugate.

        :return: Conjugated ``Csc`` matrix.
        """
        return Csc(self.shape[0], self.shape[1],
                   self.indptr, self.indices, np.conj(self.data))

    @property
    def T(self) -> "Csc":
        """Return the transpose ``Csc`` matrix.

        :return: Transposed ``Csc`` matrix.
        """
        m: int = self.shape[0]
        n: int = self.shape[1]
        if self.is_complex:
            mt, nt, bp, bi, bx = csc_transpose_cx(m, n, self.indptr, self.indices, self.data)
            return Csc(mt, nt, bp, bi, bx)
        else:
            mt, nt, bp, bi, bx = csc_transpose(m, n, self.indptr, self.indices, self.data)
            return Csc(mt, nt, bp, bi, bx)

    def toarray(self) -> Union[Mat, CxMat]:
        """Convert to a dense 2D NumPy array.

        :return: Dense array of shape ``self.shape``.
        """
        if self.is_complex:
            return csc_to_dense_cx(self.shape[0], self.shape[1], self.indptr, self.indices, self.data)
        else:
            return csc_to_dense(self.shape[0], self.shape[1], self.indptr, self.indices, self.data)

    def __neg__(self) -> "Csc":
        """Negate all nonzero entries.

        :return: Negated ``Csc`` matrix.
        """
        return Csc(self.shape[0], self.shape[1], self.indptr, self.indices, -self.data)

    def __mul__(self, other: Union[float, complex, int, "Csc", np.ndarray]) -> Union["Csc", np.ndarray]:
        """Multiply by a scalar, another ``Csc`` matrix, or a 1D vector.

        :param other: Scalar, ``Csc`` matrix, or 1D NumPy vector.
        :return: Scaled or multiplied ``Csc`` matrix, or dense 1D vector.
        """
        if isinstance(other, (Csc, np.ndarray)):
            return self @ other
        else:
            return Csc(self.shape[0], self.shape[1], self.indptr, self.indices, self.data * other)

    def __truediv__(self, scalar: Union[float, complex, int]) -> "Csc":
        """Divide all nonzero entries by a scalar.

        :param scalar: Real or complex scalar divisor.
        :return: Scaled ``Csc`` matrix.
        """
        return Csc(self.shape[0], self.shape[1], self.indptr, self.indices, self.data / scalar)

    def diagonal(self) -> Union[Vec, CxVec]:
        """Extract the main diagonal as a dense 1D NumPy array.

        :return: 1D NumPy array of diagonal entries.
        """
        if self.is_complex:
            return _csc_diagonal_cx(self.shape[0], self.shape[1], self.indptr, self.indices, self.data)
        else:
            return _csc_diagonal_f(self.shape[0], self.shape[1], self.indptr, self.indices, self.data)

    def __rmul__(self, scalar: Union[float, complex, int]) -> "Csc":
        """Right-multiply by a scalar.

        :param scalar: Real or complex scalar factor.
        :return: Scaled ``Csc`` matrix.
        """
        return Csc(self.shape[0], self.shape[1], self.indptr, self.indices, scalar * self.data)

    def __add__(self, other: "Csc") -> "Csc":
        """Add two ``Csc`` matrices of the same shape.

        :param other: Right addend ``Csc`` matrix.
        :return: Sum ``Csc`` matrix.
        """
        if self.is_complex or other.is_complex:
            a: Csc = self.astype_complex()
            b: Csc = other.astype_complex()
            cm, cn, cp, ci, cx = csc_add_cx(
                a.shape[0], a.shape[1], a.indptr, a.indices, a.data,
                b.shape[0], b.shape[1], b.indptr, b.indices, b.data,
                1.0 + 0.0j, 1.0 + 0.0j)
            cp, ci, cx = _csc_canonicalize_cx(cm, cn, cp, ci, cx)
            return Csc(cm, cn, cp, ci, cx)
        else:
            cm, cn, cp, ci, cx = csc_add_ff(
                self.shape[0], self.shape[1], self.indptr, self.indices, self.data,
                other.shape[0], other.shape[1], other.indptr, other.indices, other.data,
                1.0, 1.0)
            cp, ci, cx = _csc_canonicalize_f(cm, cn, cp, ci, cx)
            return Csc(cm, cn, cp, ci, cx)

    def __sub__(self, other: "Csc") -> "Csc":
        """Subtract two ``Csc`` matrices of the same shape.

        :param other: Subtrahend ``Csc`` matrix.
        :return: Difference ``Csc`` matrix.
        """
        if self.is_complex or other.is_complex:
            a: Csc = self.astype_complex()
            b: Csc = other.astype_complex()
            cm, cn, cp, ci, cx = csc_add_cx(
                a.shape[0], a.shape[1], a.indptr, a.indices, a.data,
                b.shape[0], b.shape[1], b.indptr, b.indices, b.data,
                1.0 + 0.0j, -1.0 + 0.0j)
            cp, ci, cx = _csc_canonicalize_cx(cm, cn, cp, ci, cx)
            return Csc(cm, cn, cp, ci, cx)
        else:
            cm, cn, cp, ci, cx = csc_add_ff(
                self.shape[0], self.shape[1], self.indptr, self.indices, self.data,
                other.shape[0], other.shape[1], other.indptr, other.indices, other.data,
                1.0, -1.0)
            cp, ci, cx = _csc_canonicalize_f(cm, cn, cp, ci, cx)
            return Csc(cm, cn, cp, ci, cx)

    def __matmul__(self, other: Union["Csc", np.ndarray]) -> Union["Csc", np.ndarray]:
        """Multiply by another ``Csc`` matrix or a dense 1D vector.

        :param other: Right operand (``Csc`` matrix or 1D NumPy vector).
        :return: Product ``Csc`` matrix or dense 1D vector.
        """
        if isinstance(other, Csc):
            if self.is_complex or other.is_complex:
                a: Csc = self.astype_complex()
                b: Csc = other.astype_complex()
                cm, cn, cp, ci, cx = csc_multiply_cx(
                    a.shape[0], a.shape[1], a.indptr, a.indices, a.data,
                    b.shape[0], b.shape[1], b.indptr, b.indices, b.data)
                cp, ci, cx = _csc_canonicalize_cx(cm, cn, cp, ci, cx)
                return Csc(cm, cn, cp, ci, cx)
            else:
                cm, cn, cp, ci, cx, _ = csc_multiply_ff(
                    self.shape[0], self.shape[1], self.indptr, self.indices, self.data,
                    other.shape[0], other.shape[1], other.indptr, other.indices, other.data)
                cp, ci, cx = _csc_canonicalize_f(cm, cn, cp, ci, cx)
                return Csc(cm, cn, cp, ci, cx)
        else:
            vec: np.ndarray = np.asarray(other)
            if self.is_complex or np.iscomplexobj(vec):
                a_cx: Csc = self.astype_complex()
                return csc_mat_vec_cx(
                    a_cx.shape[0], a_cx.shape[1], a_cx.indptr, a_cx.indices, a_cx.data,
                    np.asarray(vec, dtype=np.complex128))
            else:
                return csc_mat_vec_ff(
                    self.shape[0], self.shape[1], self.indptr, self.indices, self.data,
                    np.asarray(vec, dtype=np.float64))

    def dot(self, other: Union["Csc", np.ndarray]) -> Union["Csc", np.ndarray]:
        """Matrix-multiply by a ``Csc`` matrix or a 1D vector (SciPy ``.dot`` compatibility).

        :param other: Right operand (``Csc`` matrix or 1D NumPy vector).
        :return: Product ``Csc`` matrix or dense 1D vector.
        """
        return self @ other

    def __getitem__(self, key: Tuple[Union[IntVec, slice, int], Union[IntVec, slice, int]]) -> Union["Csc", float, complex]:
        """Slice rows (``mat[rows, :]``), columns (``mat[:, cols]``), or read a scalar ``mat[i, j]``.

        :param key: 2-tuple of row selector and column selector.
        :return: Sliced ``Csc`` matrix or scalar entry.
        """
        row_sel, col_sel = key
        if isinstance(row_sel, (int, np.integer)) and isinstance(col_sel, (int, np.integer)):
            r: int = int(row_sel)
            c: int = int(col_sel)
            if r < 0:
                r += self.shape[0]
            if c < 0:
                c += self.shape[1]
            start: int = int(self.indptr[c])
            end: int = int(self.indptr[c + 1])
            col_rows: IntVec = self.indices[start:end]
            pos: int = int(np.searchsorted(col_rows, r))
            if pos < (end - start) and col_rows[pos] == r:
                val = self.data[start + pos]
                return complex(val) if self.is_complex else float(val)
            else:
                return 0.0j if self.is_complex else 0.0
        row_all: bool = isinstance(row_sel, slice) and row_sel == slice(None)
        col_all: bool = isinstance(col_sel, slice) and col_sel == slice(None)
        if row_all and col_all:
            return self.copy()
        elif col_all:
            rows: IntVec = (
                np.arange(*row_sel.indices(self.shape[0]), dtype=np.int32)
                if isinstance(row_sel, slice)
                else np.asarray(row_sel, dtype=np.int32).ravel()
            )
            if self.is_complex:
                nm, nn, bp, bi, bx = csc_sub_matrix_rows_cx(
                    self.shape[1], self.nnz, self.indptr, self.indices, self.data, rows)
                return Csc(nm, nn, bp, bi, bx)
            else:
                nm, nn, bp, bi, bx = _csc_sub_matrix_rows_f(
                    self.shape[1], self.nnz, self.indptr, self.indices, self.data, rows)
                return Csc(nm, nn, bp, bi, bx)
        elif row_all:
            cols: IntVec = (
                np.arange(*col_sel.indices(self.shape[1]), dtype=np.int32)
                if isinstance(col_sel, slice)
                else np.asarray(col_sel, dtype=np.int32).ravel()
            )
            if self.is_complex:
                nm, nn, bp, bi, bx = _csc_sub_matrix_cols_cx(
                    self.shape[0], self.indptr, self.indices, self.data, cols)
                return Csc(nm, nn, bp, bi, bx)
            else:
                nm, nn, bp, bi, bx = _csc_sub_matrix_cols_f(
                    self.shape[0], self.indptr, self.indices, self.data, cols)
                return Csc(nm, nn, bp, bi, bx)
        else:
            return self[row_sel, :][:, col_sel]


def as_csc(mat: Csc) -> Csc:
    """Wrap any CSC-compatible sparse object as a ``Csc`` instance without SciPy.

    :param mat: A ``Csc`` matrix or any object exposing ``shape``, ``indptr``, ``indices``, and ``data``.
    :return: ``Csc`` instance.
    """
    if isinstance(mat, Csc):
        return mat
    else:
        fmt = getattr(mat, "format", "csc")
        if fmt != "csc" and hasattr(mat, "tocsc"):
            mat = mat.tocsc()
        if not getattr(mat, "has_canonical_format", True) and hasattr(mat, "sum_duplicates"):
            mat = mat.copy()
            mat.sum_duplicates()
            mat.sort_indices()
        return Csc(mat.shape[0], mat.shape[1], mat.indptr, mat.indices, mat.data)


def csc_zeros(m: int, n: int, dtype: npt.DTypeLike = np.float64) -> Csc:
    """Create an empty ``Csc`` matrix of shape ``(m, n)``.

    :param m: Number of rows.
    :param n: Number of columns.
    :param dtype: Value dtype (``float64`` or ``complex128``).
    :return: Empty ``Csc`` matrix.
    """
    return Csc(m, n, np.zeros(n + 1, dtype=np.int32), np.empty(0, dtype=np.int32), np.empty(0, dtype=dtype))


def csc_from_coo(m: int,
                 n: int,
                 rows: IntVec,
                 cols: IntVec,
                 data: Union[Vec, CxVec],
                 dtype: Union[npt.DTypeLike, None] = None) -> Csc:
    """Build a canonical ``Csc`` matrix from COO triplets, summing duplicates.

    :param m: Number of rows.
    :param n: Number of columns.
    :param rows: Row indices.
    :param cols: Column indices.
    :param data: Nonzero values.
    :param dtype: Optional target dtype (``float64`` or ``complex128``).
    :return: Canonical ``Csc`` matrix.
    """
    ti: IntVec = np.asarray(rows, dtype=np.int32)
    tj: IntVec = np.asarray(cols, dtype=np.int32)
    arr: np.ndarray = np.asarray(data) if dtype is None else np.asarray(data, dtype=dtype)
    if len(arr) == 0:
        out_dtype: npt.DTypeLike = np.complex128 if np.iscomplexobj(arr) else np.float64
        return csc_zeros(m, n, dtype=out_dtype)
    elif np.iscomplexobj(arr):
        cp, ci, cx = coo_to_csc_canonical_cx(m, n, ti, tj, np.asarray(arr, dtype=np.complex128))
        return Csc(m, n, cp, ci, cx)
    else:
        cp, ci, cx = coo_to_csc_canonical_f(m, n, ti, tj, np.asarray(arr, dtype=np.float64))
        return Csc(m, n, cp, ci, cx)


def csc_diags_numba(arr: Union[Vec, CxVec]) -> Csc:
    """Create a diagonal ``Csc`` matrix from a 1D array.

    :param arr: Diagonal values.
    :return: Diagonal ``Csc`` matrix.
    """
    vec: np.ndarray = np.asarray(arr)
    if np.iscomplexobj(vec):
        data, indices, indptr = csc_diagonal_from_complex_array(np.asarray(vec, dtype=np.complex128))
        return Csc(len(vec), len(vec), indptr, indices, data)
    else:
        data, indices, indptr = csc_diagonal_from_array(np.asarray(vec, dtype=np.float64))
        return Csc(len(vec), len(vec), indptr, indices, data)


def csc_hstack_numba(blocks: PyList[Csc]) -> Csc:
    """Horizontally stack ``Csc`` blocks into one ``Csc`` matrix.

    :param blocks: List of ``Csc`` blocks with matching row count.
    :return: Stacked ``Csc`` matrix.
    """
    any_complex: bool = False
    for blk in blocks:
        if blk.is_complex:
            any_complex = True
        else:
            pass
    mats_data = List()
    mats_indptr = List()
    mats_indices = List()
    mats_rows: IntVec = np.empty(len(blocks), dtype=np.int32)
    mats_cols: IntVec = np.empty(len(blocks), dtype=np.int32)
    for k, blk in enumerate(blocks):
        b: Csc = blk.astype_complex() if any_complex else blk
        mats_data.append(b.data)
        mats_indptr.append(b.indptr)
        mats_indices.append(b.indices)
        mats_rows[k] = b.shape[0]
        mats_cols[k] = b.shape[1]
    if any_complex:
        nr, nc, ci, cp, cx = csc_stack_2d_cx_row_major(
            mats_data, mats_indptr, mats_indices, mats_cols, mats_rows, 1, len(blocks))
        return Csc(nr, nc, cp, ci, cx)
    else:
        cx, ci, cp, nr, nc = csc_stack_2d_ff_row_major(
            mats_data, mats_indptr, mats_indices, mats_cols, mats_rows, 1, len(blocks))
        return Csc(nr, nc, cp, ci, cx)


def csc_vstack_numba(blocks: PyList[Csc]) -> Csc:
    """Vertically stack ``Csc`` blocks into one ``Csc`` matrix.

    :param blocks: List of ``Csc`` blocks with matching column count.
    :return: Stacked ``Csc`` matrix.
    """
    any_complex: bool = False
    for blk in blocks:
        if blk.is_complex:
            any_complex = True
        else:
            pass
    mats_data = List()
    mats_indptr = List()
    mats_indices = List()
    mats_rows: IntVec = np.empty(len(blocks), dtype=np.int32)
    mats_cols: IntVec = np.empty(len(blocks), dtype=np.int32)
    for k, blk in enumerate(blocks):
        b: Csc = blk.astype_complex() if any_complex else blk
        mats_data.append(b.data)
        mats_indptr.append(b.indptr)
        mats_indices.append(b.indices)
        mats_rows[k] = b.shape[0]
        mats_cols[k] = b.shape[1]
    if any_complex:
        nr, nc, ci, cp, cx = csc_stack_2d_cx_row_major(
            mats_data, mats_indptr, mats_indices, mats_cols, mats_rows, len(blocks), 1)
        return Csc(nr, nc, cp, ci, cx)
    else:
        cx, ci, cp, nr, nc = csc_stack_2d_ff_row_major(
            mats_data, mats_indptr, mats_indices, mats_cols, mats_rows, len(blocks), 1)
        return Csc(nr, nc, cp, ci, cx)


def csc_stack_2x2(A11: Csc, A12: Csc, A21: Csc, A22: Csc) -> Csc:
    """Stack four ``Csc`` blocks ``[[A11, A12], [A21, A22]]`` into one ``Csc`` matrix.

    :param A11: Top-left block.
    :param A12: Top-right block.
    :param A21: Bottom-left block.
    :param A22: Bottom-right block.
    :return: Stacked 2x2 ``Csc`` block matrix.
    """
    top: Csc = csc_hstack_numba([A11, A12])
    bot: Csc = csc_hstack_numba([A21, A22])
    return csc_vstack_numba([top, bot])


@nb.njit(cache=True)
def csc_lsqr_numba(m: int,
                   n: int,
                   Ap: np.ndarray,
                   Ai: np.ndarray,
                   Ax: np.ndarray,
                   Atp: np.ndarray,
                   Ati: np.ndarray,
                   Atx: np.ndarray,
                   b: np.ndarray,
                   tol: float = 1e-8,
                   max_iter: int = 0) -> np.ndarray:
    """Undamped Golub-Kahan LSQR on CSC buffers for minimum-norm ``min ||A x - b||_2``.

    :param m: Number of rows of ``A``.
    :param n: Number of columns of ``A``.
    :param Ap: CSC column pointers of ``A``.
    :param Ai: CSC row indices of ``A``.
    :param Ax: CSC values of ``A``.
    :param Atp: CSC column pointers of ``A^T``.
    :param Ati: CSC row indices of ``A^T``.
    :param Atx: CSC values of ``A^T``.
    :param b: Right-hand side vector of length ``m``.
    :param tol: Relative stopping tolerance.
    :param max_iter: Maximum iterations (``0`` selects ``2 * n``).
    :return: Least-squares solution vector of length ``n``.
    """
    result: np.ndarray = np.zeros(n, dtype=np.float64)
    u: np.ndarray = b.copy()
    beta: float = np.linalg.norm(u)
    if beta == 0.0 or n == 0:
        return result
    else:
        pass
    u /= beta
    v: np.ndarray = csc_mat_vec_ff(n, m, Atp, Ati, Atx, u)
    alpha: float = np.linalg.norm(v)
    if alpha == 0.0:
        return result
    else:
        pass
    v /= alpha
    w: np.ndarray = v.copy()
    rhs_norm: float = beta
    rho_bar: float = alpha
    phi_bar: float = beta
    a_norm: float = 0.0
    dd_norm: float = 0.0
    limit: int = 2 * n if max_iter == 0 else max_iter
    eps: float = np.finfo(np.float64).eps
    for _ in range(limit):
        u = csc_mat_vec_ff(m, n, Ap, Ai, Ax, v) - alpha * u
        beta = np.linalg.norm(u)
        if beta > 0.0:
            u /= beta
            a_norm = np.hypot(a_norm, np.hypot(alpha, beta))
            v = csc_mat_vec_ff(n, m, Atp, Ati, Atx, u) - beta * v
            alpha = np.linalg.norm(v)
            if alpha > 0.0:
                v /= alpha
            else:
                pass
        else:
            pass
        rho: float = np.hypot(rho_bar, beta)
        if rho == 0.0:
            break
        else:
            pass
        c: float = rho_bar / rho
        s: float = beta / rho
        theta: float = s * alpha
        rho_bar = -c * alpha
        phi: float = c * phi_bar
        phi_bar *= s
        dd_norm += float(np.dot(w, w)) / (rho * rho)
        result += (phi / rho) * w
        w = v - (theta / rho) * w

        r_norm: float = abs(phi_bar)
        ar_norm: float = alpha * abs(s * phi)
        cond: float = a_norm * np.sqrt(dd_norm)
        r_test: float = r_norm / rhs_norm
        ar_test: float = ar_norm / (a_norm * r_norm + eps)
        r_tol: float = tol * (1.0 + a_norm * np.linalg.norm(result) / rhs_norm)
        if r_test <= r_tol or ar_test <= tol or cond >= 1e8:
            break
        else:
            pass
    return result


def csc_lsqr(A: Csc, b: Vec, tol: float = 1e-8, max_iter: int = 0) -> Vec:
    """Solve ``min ||A x - b||_2`` for a real sparse CSC matrix via Numba LSQR.

    :param A: Real sparse matrix (``Csc`` or SciPy sparse matrix).
    :param b: Right-hand side vector.
    :param tol: Relative stopping tolerance.
    :param max_iter: Maximum iterations (``0`` selects ``2 * n``).
    :return: Least-squares solution vector.
    """
    mat: Csc = as_csc(A)
    m: int = mat.shape[0]
    n: int = mat.shape[1]
    ax: Vec = np.asarray(mat.data, dtype=np.float64)
    _, _, atp, ati, atx = csc_transpose(m, n, mat.indptr, mat.indices, ax)
    rhs: Vec = np.asarray(b, dtype=np.float64).ravel()
    return csc_lsqr_numba(m, n, mat.indptr, mat.indices, ax, atp, ati, atx, rhs, tol, max_iter)


@nb.njit(cache=True)
def all_finite_f64(arr: Vec) -> bool:
    """Return True if every element of a 1D float64 array is finite.

    :param arr: 1D float64 array.
    :return: True when all entries are finite.
    """
    n: int = arr.shape[0]
    for i in range(n):
        if not math.isfinite(arr[i]):
            return False
        else:
            pass
    return True
