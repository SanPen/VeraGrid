# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0


import numpy as np
from numba import njit, complex128, int32
from typing import Tuple
from scipy.sparse import csc_matrix
from VeraGridEngine.basic_structures import BoolVec, CxVec, IntVec, Vec
from VeraGridEngine.Utils.NumericalMethods.common import make_lookup
from VeraGridEngine.Utils.Sparse.csc2 import (CscTuple, CxCscTuple, csc_empty, cx_csc_empty, csc_zeros, cx_csc_zeros,
                                              csc_resize, triplets_to_csc, cx_triplets_to_csc, cx_csc_real, csc_add_cx)
from VeraGridEngine.Utils.Sparse.csc_numba import ialloc


@njit(cache=True)
def _accumulate_exp_load_dS_dVm(n: int,
                                Vm: Vec,
                                exp_bus_idx: IntVec,
                                exp_S_pu: CxVec,
                                exp_alpha: Vec,
                                exp_beta: Vec) -> CxVec:
    """
    Compute per-bus dS/dVm contribution of active exponential loads in p.u.

    :param n: Number of buses.
    :param Vm: Bus voltage magnitudes in p.u.
    :param exp_bus_idx: Bus index of each active exponential load.
    :param exp_S_pu: Nominal complex load power in p.u.
    :param exp_alpha: Active power voltage exponent.
    :param exp_beta: Reactive power voltage exponent.
    :return: Per-bus complex dS/dVm contribution in p.u.
    """
    dS_exp_dVm = np.zeros(n, dtype=complex128)
    for m in range(len(exp_bus_idx)):
        b = exp_bus_idx[m]
        vm_b = Vm[b]
        if vm_b < 1e-6:
            vm_b = 1e-6
        else:
            pass
        s_m = exp_S_pu[m]
        a_m = exp_alpha[m]
        b_m = exp_beta[m]
        dp = s_m.real * a_m * (vm_b ** (a_m - 1.0))
        dq = s_m.imag * b_m * (vm_b ** (b_m - 1.0))
        dS_exp_dVm[b] -= dp + 1j * dq
    return dS_exp_dVm


@njit(cache=True)
def dSbus_dV_numba_sparse_csc(Yx: CxVec, Yp: IntVec, Yi: IntVec, V: CxVec, Vm: Vec,
                              exp_bus_idx: IntVec, exp_S_pu: CxVec,
                              exp_alpha: Vec, exp_beta: Vec) -> Tuple[CxVec, CxVec]:
    """
    Compute the power injection derivatives w.r.t the voltage module and angle
    :param Yx: data of Ybus in CscTuple format
    :param Yp: indptr of Ybus in CscTuple format
    :param Yi: indices of Ybus in CscTuple format
    :param V: Voltages vector
    :param Vm: voltage modules vector
    :param exp_bus_idx: Bus indices of active exponential loads.
    :param exp_S_pu: Nominal exponential load complex powers in p.u.
    :param exp_alpha: Active power voltage exponents.
    :param exp_beta: Reactive power voltage exponents.
    :return: dS_dVm, dS_dVa data ordered in the CscTuple format to match the indices of Ybus
    """

    """
    The matrix operations that this is performing are:

    diagV = diags(V)
    diagE = diags(V / np.abs(V))
    Ibus = Ybus * V
    diagIbus = diags(Ibus)

    dSbus_dVa = 1j * diagV * np.conj(diagIbus - Ybus * diagV)
    dSbus_dVm = diagV * np.conj(Ybus * diagE) + np.conj(diagIbus) * diagE
    """

    # init buffer vector
    n = len(Yp) - 1
    dS_exp_dVm = _accumulate_exp_load_dS_dVm(n, Vm, exp_bus_idx, exp_S_pu, exp_alpha, exp_beta)
    Ibus = np.zeros(n, dtype=complex128)
    dS_dVm_x = Yx.copy()
    dS_dVa_x = Yx.copy()
    E = V.copy()

    # pass 1: perform the matrix-vector products
    for j in range(n):  # for each column ...

        # compute the unitary vector of the voltage
        if Vm[j] != 0.0:  # this is because now we can have negative voltages at the negative DC poles
            E[j] /= Vm[j]

        for k in range(Yp[j], Yp[j + 1]):  # for each row ...
            # row index
            i = Yi[k]

            # Ibus = Ybus * V
            I = Yx[k] * V[j]

            # store in the Ibus vector
            Ibus[i] += I  # Yx[k] -> Y(i,j)

            # Ybus * diagE
            dS_dVm_x[k] = Yx[k] * E[j]

            # - Ybus * diag(V)
            dS_dVa_x[k] = -I

    # pass 2: finalize the operations
    for j in range(n):  # for each column ...

        # set buffer variable:
        # this operation cannot be done in the pass1
        # because Ibus is not fully formed, but here it is.
        buffer = np.conj(Ibus[j]) * E[j]

        for k in range(Yp[j], Yp[j + 1]):  # for each row ...

            # row index
            i = Yi[k]

            # diag(V) * conj(Ybus * diagE)
            dS_dVm_x[k] = V[i] * np.conj(dS_dVm_x[k])

            if j == i:
                # diagonal elements
                dS_dVa_x[k] += Ibus[j]  # diagIbus, after this it contains: diagIbus - Ybus * diagV
                dS_dVm_x[k] += buffer - dS_exp_dVm[j]  # conj(I(j)) * E(j) - dS_exp_dVm[j]

            # 1j * diagV * conj(diagIbus - Ybus * diagV)
            dS_dVa_x[k] = (1j * V[i]) * np.conj(dS_dVa_x[k])

    return dS_dVm_x, dS_dVa_x


@njit(cache=True)
def dSbus_dV_with_I0_numba_sparse_csc(Yx: CxVec, Yp: IntVec, Yi: IntVec,
                                       V: CxVec, Vm: Vec, I0: CxVec,
                                       exp_bus_idx: IntVec, exp_S_pu: CxVec,
                                       exp_alpha: Vec, exp_beta: Vec) -> Tuple[CxVec, CxVec]:
    """
    Compute the power injection derivatives w.r.t the voltage module and angle,
    including the contribution from Norton current injections I0.

    The power balance is: dS = V * conj(Ybus @ V) - Sbus
    where Sbus includes: V * conj(I0)

    The I0 contribution to derivatives (diagonal only):
        dS/dVa from -V*conj(I0): -j * V * conj(I0)
        dS/dVm from -V*conj(I0): -E * conj(I0)  where E = V/|V|

    :param Yx: data of Ybus in CscTuple format
    :param Yp: indptr of Ybus in CscTuple format
    :param Yi: indices of Ybus in CscTuple format
    :param V: Voltages vector
    :param Vm: voltage modules vector
    :param I0: Norton current injections vector
    :param exp_bus_idx: Bus indices of active exponential loads.
    :param exp_S_pu: Nominal exponential load complex powers in p.u.
    :param exp_alpha: Active power voltage exponents.
    :param exp_beta: Reactive power voltage exponents.
    :return: dS_dVm, dS_dVa data ordered in the CscTuple format to match the indices of Ybus
    """
    # init buffer vector
    n = len(Yp) - 1
    dS_exp_dVm = _accumulate_exp_load_dS_dVm(n, Vm, exp_bus_idx, exp_S_pu, exp_alpha, exp_beta)
    Ibus = np.zeros(n, dtype=complex128)
    dS_dVm_x = Yx.copy()
    dS_dVa_x = Yx.copy()
    E = V.copy()

    # pass 1: perform the matrix-vector products
    for j in range(n):  # for each column ...

        # compute the unitary vector of the voltage
        if Vm[j] != 0.0:
            E[j] /= Vm[j]

        for k in range(Yp[j], Yp[j + 1]):  # for each row ...
            i = Yi[k]
            I = Yx[k] * V[j]
            Ibus[i] += I
            dS_dVm_x[k] = Yx[k] * E[j]
            dS_dVa_x[k] = -I

    # pass 2: finalize the operations
    for j in range(n):  # for each column ...

        buffer = np.conj(Ibus[j]) * E[j]

        for k in range(Yp[j], Yp[j + 1]):  # for each row ...
            i = Yi[k]
            dS_dVm_x[k] = V[i] * np.conj(dS_dVm_x[k])

            if j == i:
                # diagonal elements - standard Ybus contribution
                dS_dVa_x[k] += Ibus[j]
                dS_dVm_x[k] += buffer

            dS_dVa_x[k] = (1j * V[i]) * np.conj(dS_dVa_x[k])

            if j == i:
                # Add I0 and exponential load contributions to diagonal elements
                # d/dVa[-V * conj(I0)] = -j * V * conj(I0)
                # d/dVm[-V * conj(I0)] = -E * conj(I0)
                dS_dVa_x[k] += -1j * V[j] * np.conj(I0[j])
                dS_dVm_x[k] += -E[j] * np.conj(I0[j]) - dS_exp_dVm[j]

    return dS_dVm_x, dS_dVa_x


@njit(cache=True)
def dSbus_dV_with_I0_zip_numba_sparse_csc(Yx: CxVec, Yp: IntVec, Yi: IntVec,
                                           V: CxVec, Vm: Vec, I0: CxVec,
                                           is_dc: BoolVec,
                                           exp_bus_idx: IntVec, exp_S_pu: CxVec,
                                           exp_alpha: Vec, exp_beta: Vec) -> Tuple[CxVec, CxVec]:
    """
    Compute the power injection derivatives w.r.t the voltage module and angle,
    including ZIP current injections on AC buses and Norton current injections on DC buses.

    On AC buses, Sbus includes Vm * conj(I0), so d(-Sbus)/dVm = -conj(I0) and d(-Sbus)/dVa = 0.
    On DC buses, Sbus includes V * conj(I0), so d(-Sbus)/dVm = -E * conj(I0) and d(-Sbus)/dVa = -j * V * conj(I0).

    :param Yx: data of Ybus in CscTuple format
    :param Yp: indptr of Ybus in CscTuple format
    :param Yi: indices of Ybus in CscTuple format
    :param V: Voltages vector
    :param Vm: voltage modules vector
    :param I0: Current injections vector
    :param is_dc: Boolean mask indicating DC buses
    :param exp_bus_idx: Bus indices of active exponential loads.
    :param exp_S_pu: Nominal exponential load complex powers in p.u.
    :param exp_alpha: Active power voltage exponents.
    :param exp_beta: Reactive power voltage exponents.
    :return: dS_dVm, dS_dVa data ordered in the CscTuple format to match the indices of Ybus
    """
    n: int = len(Yp) - 1
    dS_exp_dVm: CxVec = _accumulate_exp_load_dS_dVm(n, Vm, exp_bus_idx, exp_S_pu, exp_alpha, exp_beta)
    Ibus: CxVec = np.zeros(n, dtype=complex128)
    dS_dVm_x: CxVec = Yx.copy()
    dS_dVa_x: CxVec = Yx.copy()
    E: CxVec = V.copy()

    # Pass 1: compute bus current injections and raw voltage derivatives
    for j in range(n):
        if Vm[j] != 0.0:
            E[j] /= Vm[j]
        else:
            E[j] = 0.0

        for k in range(Yp[j], Yp[j + 1]):
            i: int = Yi[k]
            I: complex = Yx[k] * V[j]
            Ibus[i] += I
            dS_dVm_x[k] = Yx[k] * E[j]
            dS_dVa_x[k] = -I

    # Pass 2: finalize power derivatives and add bus-frame (AC) or network-frame (DC) I0 terms
    for j in range(n):
        buffer: complex = np.conj(Ibus[j]) * E[j]

        for k in range(Yp[j], Yp[j + 1]):
            i: int = Yi[k]
            dS_dVm_x[k] = V[i] * np.conj(dS_dVm_x[k])

            if j == i:
                dS_dVa_x[k] += Ibus[j]
                dS_dVm_x[k] += buffer
            else:
                pass

            dS_dVa_x[k] = (1j * V[i]) * np.conj(dS_dVa_x[k])

            if j == i:
                if is_dc[j]:
                    # DC buses use signed network-frame current V * conj(I0)
                    dS_dVa_x[k] += -1j * V[j] * np.conj(I0[j])
                    dS_dVm_x[k] += -E[j] * np.conj(I0[j])
                else:
                    # AC buses use bus-frame ZIP current Vm * conj(I0)
                    dS_dVm_x[k] += -np.conj(I0[j])
                dS_dVm_x[k] -= dS_exp_dVm[j]
            else:
                pass

    return dS_dVm_x, dS_dVa_x


def dSbus_dV_csc(Ybus: csc_matrix, V: CxVec, Vm) -> Tuple[CxCscTuple, CxCscTuple]:
    """
    Call the numba sparse constructor of the derivatives
    :param Ybus: Ybus in CscTuple format
    :param V: Voltages vector
    :param Vm: Voltages modules
    :return: dS_dVm, dS_dVa in CscTuple format
    """
    # compute the derivatives' data fast
    empty_idx: IntVec = np.zeros(0, dtype=int)
    empty_cx: CxVec = np.zeros(0, dtype=complex128)
    empty_fl: Vec = np.zeros(0, dtype=float)
    dS_dVm_x, dS_dVa_x = dSbus_dV_numba_sparse_csc(
        Ybus.data, Ybus.indptr, Ybus.indices, V, Vm, empty_idx, empty_cx, empty_fl, empty_fl
    )

    dS_dVm: CxCscTuple = (int(Ybus.shape[0]), int(Ybus.shape[1]), Ybus.indices, Ybus.indptr, dS_dVm_x)
    dS_dVa: CxCscTuple = (int(Ybus.shape[0]), int(Ybus.shape[1]), Ybus.indices, Ybus.indptr, dS_dVa_x)

    # generate sparse CscTuple matrices with computed data and return them
    return dS_dVm, dS_dVa


# ----------------------------------------------------------------------------------------------------------------------


@njit(cache=True)
def map_coordinates_numba(nrows, ncols, indptr, indices, F, T):
    """

    :param nrows:
    :param ncols:
    :param indptr:
    :param indices:
    :param F:
    :param T:
    :return:
    """
    idx_f = np.zeros(nrows, dtype=int32)
    idx_t = np.zeros(nrows, dtype=int32)
    for j in range(ncols):  # para cada columna j ...
        for k in range(indptr[j], indptr[j + 1]):  # para cada entrada de la columna ....
            i = indices[k]  # obtener el índice de la fila

            if j == F[i]:
                idx_f[i] = k
            elif j == T[i]:
                idx_t[i] = k

    return idx_f, idx_t


@njit(cache=True)
def dSbr_dm_csc(nbus, u_cbr_m, F_cbr, T_cbr, yff_cbr, yft_cbr, ytf_cbr, ytt_cbr, V, tap, tap_modules) -> CxCscTuple:
    """
    Derivative of the controllable branch power flows (and hence bus balance) w.r.t. m
    :param nbus: number of buses
    :param u_cbr_m: Array of indices where m is unknown
    :param F_cbr: Array of branch "from" bus indices
    :param T_cbr: Array of branch "to" bus indices
    :param yff_cbr: Array of branch primitive admittances
    :param yft_cbr: Array of branch primitive admittances
    :param ytf_cbr: Array of branch primitive admittances
    :param ytt_cbr: Array of branch primitive admittances
    :param V: Array of complex voltages
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param tap_modules: Array of branch tap modules
    :return: dSbr_dm
    """

    max_nnz = len(yff_cbr) * 2
    n_cbr_m = len(u_cbr_m)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    tau = np.angle(tap)

    nnz = 0
    for k_count, k_idx in enumerate(u_cbr_m):  # for each controllable branch ...
        f = F_cbr[k_idx]
        t = T_cbr[k_idx]
        Vf = V[f]
        Vt = V[t]

        Vm_f = np.abs(Vf)
        Vm_t = np.abs(Vt)

        # dSf/dm
        dsf_dm = (-2 * Vm_f * Vm_f * np.conj(yff_cbr[k_idx]) / (
                    tap_modules[k_idx] * tap_modules[k_idx] * tap_modules[k_idx])
                  - 1 * Vf * np.conj(Vt) * np.conj(yft_cbr[k_idx]) * np.exp(-1j * tau[k_idx]) / (
                              tap_modules[k_idx] * tap_modules[k_idx]))

        # dSt/dm
        dst_dm = -1 * Vt * np.conj(Vf) * np.conj(ytf_cbr[k_idx]) * np.exp(1j * tau[k_idx]) / (
                    tap_modules[k_idx] * tap_modules[k_idx])

        # add to the triplets
        Tx[nnz] = dsf_dm
        Ti[nnz] = f
        Tj[nnz] = k_count
        nnz += 1

        Tx[nnz] = dst_dm
        Ti[nnz] = t
        Tj[nnz] = k_count
        nnz += 1

    # convert to csc
    return cx_triplets_to_csc(nbus, n_cbr_m, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSbr_dtau_csc(nbus, u_cbr_tau, F_cbr, T_cbr, yff_cbr, yft_cbr, ytf_cbr, ytt_cbr, V, tap, tap_modules) -> CxCscTuple:
    """
    Derivative of the controllable branch power flows (and hence bus balance) w.r.t. tau
    :param nbus: number of buses
    :param u_cbr_m: Array of indices where m is unknown
    :param F_cbr: Array of branch "from" bus indices
    :param T_cbr: Array of branch "to" bus indices
    :param yff_cbr: Array of branch primitive admittances
    :param yft_cbr: Array of branch primitive admittances
    :param ytf_cbr: Array of branch primitive admittances
    :param ytt_cbr: Array of branch primitive admittances
    :param V: Array of complex voltages
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param tap_modules: Array of branch tap modules
    :return: dSbr_dtau
    """

    max_nnz = len(yff_cbr) * 2
    n_cbr_tau = len(u_cbr_tau)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    tau = np.angle(tap)

    nnz = 0
    for k_count, k_idx in enumerate(u_cbr_tau):  # for each controllable branch ...
        f = F_cbr[k_idx]
        t = T_cbr[k_idx]
        Vf = V[f]
        Vt = V[t]

        Vm_f = np.abs(Vf)
        Vm_t = np.abs(Vt)

        # dSf/dtau
        dsf_dtau = -1j * Vf * np.conj(Vt) * np.conj(yft_cbr[k_idx]) * np.exp(-1j * tau[k_idx]) / tap_modules[k_idx]

        # dSt/dm
        dst_dtau = 1j * Vt * np.conj(Vf) * np.conj(ytf_cbr[k_idx]) * np.exp(1j * tau[k_idx]) / tap_modules[k_idx]

        # add to the triplets
        Tx[nnz] = dsf_dtau
        Ti[nnz] = f
        Tj[nnz] = k_count
        nnz += 1

        Tx[nnz] = dst_dtau
        Ti[nnz] = t
        Tj[nnz] = k_count
        nnz += 1

    # convert to csc
    return cx_triplets_to_csc(nbus, n_cbr_tau, Ti, Tj, Tx, nnz)


# ------------------------

@njit(cache=True)
def csc_add_wrapper(A: CxCscTuple, B: CxCscTuple, alpha: float = 1.0, beta: float = 1.0) -> CxCscTuple:
    """
    Wrapper for csc_add_cx
    :param A: matrix A
    :param B: matrix B
    :param alpha: scalar alpha
    :param beta: scalar beta
    :return: matrix C = A * alpha + B * beta
    """
    return csc_add_cx(A, B, complex(alpha), complex(beta))


@njit(cache=True)
def csc_add_ff_comp(Am, An, Aindptr, Aindices, Adata,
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

    w = np.zeros(m, dtype=np.int32)

    x = np.zeros(m, dtype=np.complex128)

    Cm, Cn, Cp, Ci, Cx, Cnzmax = csc_spalloc_f(m, n, anz + bnz)  # allocate result

    for j in range(n):
        Cp[j] = nz  # column j of C starts here

        nz = csc_scatter_f_comp(Aindptr, Aindices, Adata, j, alpha, w, x, j + 1, Ci, nz)  # alpha*A(:,j)

        nz = csc_scatter_f_comp(Bindptr, Bindices, Bdata, j, beta, w, x, j + 1, Ci, nz)  # beta*B(:,j)

        for p in range(Cp[j], nz):
            Cx[p] = x[Ci[p]]

    Cp[n] = nz  # finalize the last column of C

    return Cm, Cn, Cp, Ci, Cx  # success; free workspace, return C


@njit(cache=True)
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
    Adata = xalloc_comp(Anzmax)
    return m, n, Aindptr, Aindices, Adata, Anzmax


@njit(cache=True)
def xalloc_comp(n):
    return np.zeros(n, dtype=np.complex128)


@njit(cache=True)
def csc_scatter_f_comp(Ap, Ai, Ax, j, beta, w, x, mark, Ci, nz):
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


@njit(cache=True)
def dSf_dV_numba(Yf_nrows, Yf_ncols, Yf_indices, Yf_indptr, Yf_data, V, F, T) -> Tuple[CxCscTuple, CxCscTuple]:
    """

    :param Yf_nrows:
    :param Yf_ncols:
    :param Yf_indices:
    :param Yf_indptr:
    :param Yf_data:
    :param V:
    :param F:
    :param T:
    :return:
    """
    # map the i, j coordinates
    idx_f, idx_t = map_coordinates_numba(nrows=Yf_nrows,
                                         ncols=Yf_ncols,
                                         indptr=Yf_indptr,
                                         indices=Yf_indices,
                                         F=F,
                                         T=T)
    Yf_nnz = len(Yf_data)

    dSf_dVm_data = np.empty(Yf_nnz, dtype=np.complex128)
    dSf_dVa_data = np.empty(Yf_nnz, dtype=np.complex128)

    for k in range(Yf_nrows):  # number of Branches (rows), actually k is the branch index
        f = F[k]
        t = T[k]
        kf = idx_f[k]
        kt = idx_t[k]

        Vm_f = np.abs(V[f])
        Vm_t = np.abs(V[t])
        th_f = np.angle(V[f])
        th_t = np.angle(V[t])
        ea = np.exp((th_f - th_t) * 1j)

        dSf_dVm_data[kf] = 2 * Vm_f * np.conj(Yf_data[kf]) + Vm_t * np.conj(Yf_data[kt]) * ea
        dSf_dVm_data[kt] = Vm_f * np.conj(Yf_data[kt]) * ea
        dSf_dVa_data[kf] = Vm_f * Vm_t * np.conj(Yf_data[kt]) * ea * 1j
        dSf_dVa_data[kt] = -dSf_dVa_data[kf]

    return (Yf_nrows, Yf_ncols, Yf_indices, Yf_indptr, dSf_dVm_data), (Yf_nrows, Yf_ncols, Yf_indices, Yf_indptr, dSf_dVa_data)


@njit(cache=True)
def dSt_dV_numba(Yt_nrows, Yt_ncols, Yt_indices, Yt_indptr, Yt_data, V, F, T) -> Tuple[CxCscTuple, CxCscTuple]:
    """

    :param Yt_nrows:
    :param Yt_ncols:
    :param Yt_indices:
    :param Yt_indptr:
    :param Yt_data:
    :param V:
    :param F:
    :param T:
    :return:
    """
    # map the i, j coordinates
    idx_f, idx_t = map_coordinates_numba(nrows=Yt_nrows,
                                         ncols=Yt_ncols,
                                         indptr=Yt_indptr,
                                         indices=Yt_indices,
                                         F=F,
                                         T=T)
    Yt_nnz = len(Yt_data)

    dSt_dVm_data = np.empty(Yt_nnz, dtype=np.complex128)
    dSt_dVa_data = np.empty(Yt_nnz, dtype=np.complex128)

    for k in range(Yt_nrows):  # number of Branches (rows), actually k is the branch index
        f = F[k]
        t = T[k]
        kf = idx_f[k]
        kt = idx_t[k]

        Vm_f = np.abs(V[f])
        Vm_t = np.abs(V[t])
        th_f = np.angle(V[f])
        th_t = np.angle(V[t])
        ea = np.exp((th_t - th_f) * 1j)

        dSt_dVm_data[kf] = Vm_t * np.conj(Yt_data[kf]) * ea
        dSt_dVm_data[kt] = 2 * Vm_t * np.conj(Yt_data[kt]) + Vm_f * np.conj(Yt_data[kf]) * ea
        dSt_dVa_data[kf] = - Vm_f * Vm_t * np.conj(Yt_data[kf]) * ea * 1j
        dSt_dVa_data[kt] = - dSt_dVa_data[kf]

    return (Yt_nrows, Yt_ncols, Yt_indices, Yt_indptr, dSt_dVm_data), (Yt_nrows, Yt_ncols, Yt_indices, Yt_indptr, dSt_dVa_data)


def dSf_dV_csc(Yf, V, F, T) -> Tuple[CxCscTuple, CxCscTuple]:
    """
    Flow "from" derivative w.r.t the voltage
    :param Yf:
    :param V:
    :param F:
    :param T:
    :return:
    """

    dSf_dVm, dSf_dVa = dSf_dV_numba(Yf_nrows=Yf.shape[0],
                                    Yf_ncols=Yf.shape[1],
                                    Yf_indices=Yf.indices,
                                    Yf_indptr=Yf.indptr,
                                    Yf_data=Yf.data,
                                    V=V,
                                    F=F,
                                    T=T)

    return dSf_dVm, dSf_dVa


def dSt_dV_csc(Yt, V, F, T) -> Tuple[CxCscTuple, CxCscTuple]:
    """
    Flow "to" derivative w.r.t the voltage
    :param Yt:
    :param V:
    :param F:
    :param T:
    :return:
    """

    dSt_dVm, dSt_dVa = dSt_dV_numba(Yt_nrows=Yt.shape[0],
                                    Yt_ncols=Yt.shape[1],
                                    Yt_indices=Yt.indices,
                                    Yt_indptr=Yt.indptr,
                                    Yt_data=Yt.data,
                                    V=V,
                                    F=F,
                                    T=T)

    return dSt_dVm, dSt_dVa


@njit(cache=True)
def dSf_dVm_csc(nbus, br_indices, bus_indices, yff, yft, Vm, Va, F, T) -> CxCscTuple:
    """
    dSf_dVm[br_indices, bus_indices]
    checked agins matpower derivatives
    :param nbus: number of buses
    :param br_indices: Branch indices
    :param bus_indices: Bus indices
    :param yff: yff primitives array
    :param yft: yft primitives array
    :param V: Voltages array
    :param F: Array of "from" indices
    :param T: Array of "to" indices
    :return: dSf_dVm
    """
    n_row = len(br_indices)
    n_cols = len(bus_indices)
    max_nnz = len(yff) * 2
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(br_indices):
        f = F[k]
        t = T[k]
        f_idx = j_lookup[f]
        t_idx = j_lookup[t]
        # Vm_f = np.abs(Vm[f])
        # Vm_t = np.abs(Vm[t])
        # th_f = np.angle(Va[f])
        # th_t = np.angle(Va[t])
        ea = np.exp((Va[f] - Va[t]) * 1.0j)

        # from side
        if f_idx >= 0:
            Tx[nnz] = 2.0 * Vm[f] * np.conj(yff[k]) + Vm[t] * np.conj(yft[k]) * ea
            Ti[nnz] = k_counter
            Tj[nnz] = f_idx
            nnz += 1

        # to side
        if t_idx >= 0:
            Tx[nnz] = Vm[f] * np.conj(yft[k]) * ea
            Ti[nnz] = k_counter
            Tj[nnz] = t_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_row, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dPfdp_dVm_csc(nbus, br_indices, bus_indices, yff, yft, kdp, V, F, T) -> CscTuple:
    """
    dSf_dVm[br_indices, bus_indices]
    checked agins matpower derivatives
    :param nbus: number of buses
    :param br_indices: Branch indices
    :param bus_indices: Bus indices
    :param yff: yff primitives array
    :param yft: yft primitives array
    :param V: Voltages array
    :param F: Array of "from" indices
    :param T: Array of "to" indices
    :return: dSf_dVm
    """

    """
    # # compute the droop derivative
    # dVmf_dVm = lil_matrix((nl, nb))
    # dVmf_dVm[k_pf_dp, :] = Cf[k_pf_dp, :]
    # dPfdp_dVm = -dSf_dVm.real + diags(Kdp) * dVmf_dVm
    """

    n_row = len(br_indices)
    n_cols = len(bus_indices)
    max_nnz = len(yff) * 2
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(br_indices):
        f = F[k]
        t = T[k]
        f_idx = j_lookup[f]
        t_idx = j_lookup[t]
        Vm_f = np.abs(V[f])
        Vm_t = np.abs(V[t])
        th_f = np.angle(V[f])
        th_t = np.angle(V[t])
        ea = np.exp((th_f - th_t) * 1.0j)

        # from side
        if f_idx >= 0:
            dSf_dvm = 2.0 * Vm_f * np.conj(yff[k]) + Vm_t * np.conj(yft[k]) * ea
            Tx[nnz] = - dSf_dvm.real + kdp[k]
            Ti[nnz] = k_counter
            Tj[nnz] = f_idx
            nnz += 1

        # to side
        if t_idx >= 0:
            dSf_dvm = Vm_f * np.conj(yft[k]) * ea
            Tx[nnz] = - dSf_dvm.real
            Ti[nnz] = k_counter
            Tj[nnz] = t_idx
            nnz += 1

    # convert to csc
    return triplets_to_csc(n_row, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSf_dVa_csc(nbus, br_indices, bus_indices, yft, V, F, T) -> CxCscTuple:
    """

    :param nbus: number of buses
    :param br_indices:
    :param bus_indices:
    :param yft:
    :param V:
    :param F:
    :param T:
    :return:
    """
    n_row = len(br_indices)
    n_cols = len(bus_indices)
    max_nnz = len(yft) * 2
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(br_indices):
        f = F[k]
        t = T[k]
        f_idx = j_lookup[f]
        t_idx = j_lookup[t]

        # A fixed angle at one end does not remove sensitivity at the other.
        if f_idx >= 0 or t_idx >= 0:
            Vm_f = np.abs(V[f])
            Vm_t = np.abs(V[t])
            th_f = np.angle(V[f])
            th_t = np.angle(V[t])
            ea = np.exp((th_f - th_t) * 1.0j)

            val = Vm_f * Vm_t * np.conj(yft[k]) * ea * 1.0j

            # from side
            if f_idx >= 0:
                Tx[nnz] = val
                Ti[nnz] = k_counter
                Tj[nnz] = f_idx
                nnz += 1

            # to side
            if t_idx >= 0:
                Tx[nnz] = -val
                Ti[nnz] = k_counter
                Tj[nnz] = t_idx
                nnz += 1
        else:
            pass

    # convert to csc
    return cx_triplets_to_csc(n_row, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSt_dVm_csc(nbus, br_indices, bus_indices, ytt, ytf, Vm, Va, F, T) -> CxCscTuple:
    """

    :param nbus
    :param br_indices:
    :param bus_indices:
    :param ytt:
    :param ytf:
    :param Vm:
    :param Va:
    :param F:
    :param T:
    :return:
    """
    n_row = len(br_indices)
    n_cols = len(bus_indices)
    max_nnz = len(ytt) * 2
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(br_indices):
        f = F[k]
        t = T[k]
        f_idx = j_lookup[f]
        t_idx = j_lookup[t]
        # Vm_f = np.abs(V[f])
        # Vm_t = np.abs(V[t])
        # th_f = np.angle(V[f])
        # th_t = np.angle(V[t])
        ea = np.exp((Va[f] - Va[t]) * 1.0j)

        # from side
        if f_idx >= 0:
            Tx[nnz] = Vm[t] * np.conj(ytf[k]) * ea
            Ti[nnz] = k_counter
            Tj[nnz] = f_idx
            nnz += 1

        # to side
        if t_idx >= 0:
            Tx[nnz] = 2 * Vm[t] * np.conj(ytt[k]) + Vm[f] * np.conj(ytf[k]) * ea
            Ti[nnz] = k_counter
            Tj[nnz] = t_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_row, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSt_dVa_csc(nbus, br_indices, bus_indices, ytf, V, F, T) -> CxCscTuple:
    """

    :param nbus
    :param br_indices:
    :param bus_indices:
    :param ytf:
    :param V:
    :param F:
    :param T:
    :return:
    """
    n_row = len(br_indices)
    n_cols = len(bus_indices)
    max_nnz = len(ytf) * 2
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(br_indices):
        f = F[k]
        t = T[k]
        f_idx = j_lookup[f]
        t_idx = j_lookup[t]
        Vm_f = np.abs(V[f])
        Vm_t = np.abs(V[t])
        th_f = np.angle(V[f])
        th_t = np.angle(V[t])
        ea = np.exp((th_f - th_t) * 1.0j)

        if f_idx >= 0 or t_idx >= 0:
            val = Vm_f * Vm_t * np.conj(ytf[k]) * ea * 1j

            # from side
            if f_idx >= 0:
                Tx[nnz] = -val
                Ti[nnz] = k_counter
                Tj[nnz] = f_idx
                nnz += 1

            # to side
            if t_idx >= 0:
                Tx[nnz] = val
                Ti[nnz] = k_counter
                Tj[nnz] = t_idx
                nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_row, n_cols, Ti, Tj, Tx, nnz)


# ----------------------------------------------------------------------------------------------------------------------


@njit(cache=True)
def derivatives_tau_csc_numba(nbus, nbr, iPxsh,
                              F: IntVec, T: IntVec,
                              Ys: CxVec, kconv, tap, V) -> Tuple[CxCscTuple, CxCscTuple, CxCscTuple]:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbus:
    :param nbr:
    :param iPxsh: array of indices {iPfsh or iPfdp}
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param kconv: Array of "k2" parameters
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param V: Array of complex voltages
    :return:
        - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
        - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp
    """
    ndev = len(iPxsh)

    _, _, dSbus_indices, dSbus_indptr, dSbus_data = cx_csc_empty(nbus, ndev, ndev * 2, False)
    _, _, dSf_indices, dSf_indptr, dSf_data = cx_csc_empty(nbr, ndev, ndev, False)
    _, _, dSt_indices, dSt_indptr, dSt_data = cx_csc_empty(nbr, ndev, ndev, False)

    for k, idx in enumerate(iPxsh):
        f = F[idx]
        t = T[idx]

        # Partials of Ytt, Yff, Yft and Ytf w.r.t. Ɵ shift
        yft_dsh = -Ys[idx] / (-1j * kconv[idx] * np.conj(tap[idx]))
        ytf_dsh = -Ys[idx] / (1j * kconv[idx] * tap[idx])

        # Partials of S w.r.t. Ɵ shift
        val_f = V[f] * np.conj(yft_dsh * V[t])
        val_t = V[t] * np.conj(ytf_dsh * V[f])

        dSbus_data[2 * k] = val_f
        dSbus_data[2 * k + 1] = val_t
        dSbus_indices[2 * k] = f
        dSbus_indices[2 * k + 1] = t
        dSbus_indptr[k] = 2 * k

        dSf_data[k] = val_f
        dSf_indices[k] = idx
        dSf_indptr[k] = k

        dSt_data[k] = val_t
        dSt_indices[k] = idx
        dSt_indptr[k] = k

    dSbus_indptr[ndev] = ndev * 2
    dSf_indptr[ndev] = ndev
    dSt_indptr[ndev] = ndev

    return (
        (nbus, ndev, dSbus_indices, dSbus_indptr, dSbus_data),
        (nbr, ndev, dSf_indices, dSf_indptr, dSf_data),
        (nbr, ndev, dSt_indices, dSt_indptr, dSt_data),
    )


# original one
@njit(cache=True)
def dSbus_dtau_csc(nbus, bus_indices, tau_indices, F: IntVec, T: IntVec, Ys: CxVec,
                   tap: CxVec, V: CxVec) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbus:
    :param bus_indices:
    :param tau_indices: array of indices {iPfsh or iPfdp}
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param V: Array of complex voltages
    :return: dSbus_dsh
    """
    n_cols = len(tau_indices)
    n_rows = len(bus_indices)
    max_nnz = len(tau_indices) * 2
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    i_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(tau_indices):
        f = F[k]
        t = T[k]
        f_idx = i_lookup[f]
        t_idx = i_lookup[t]

        # from side
        if f_idx >= 0:
            yft_dsh = -Ys[k] / (-1j * np.conj(tap[k]))
            Tx[nnz] = V[f] * np.conj(yft_dsh * V[t])
            Ti[nnz] = f_idx
            Tj[nnz] = k_counter
            nnz += 1

        # to side
        if t_idx >= 0:
            ytf_dsh = -Ys[k] / (1j * tap[k])
            Tx[nnz] = V[t] * np.conj(ytf_dsh * V[f])
            Ti[nnz] = t_idx
            Tj[nnz] = k_counter
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSf_dtau_csc(nbr, sf_indices, tau_indices, F: IntVec, T: IntVec, Ys: CxVec, tap: CxVec, V: CxVec) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbr: number of branches
    :param sf_indices: array of sf indices
    :param tau_indices: array of branch indices with tau control (must be equal to sf_indices)
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param V: Array of complex voltages
    :return: dSf_dsh
    """
    n_cols = len(tau_indices)
    n_rows = len(sf_indices)
    max_nnz = len(tau_indices)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    i_lookup = make_lookup(nbr, sf_indices)
    nnz = 0
    for k_idx, k in enumerate(tau_indices):

        i_idx = i_lookup[k]

        if i_idx > -1:
            f = F[k]
            t = T[k]

            # Partials of Ytt, Yff, Yft and Ytf w.r.t. Ɵ shift
            yft_dsh = -Ys[k] / (-1j * np.conj(tap[k]))

            # Partials of Sf w.r.t. Ɵ shift (makes sense that this is ∂Sbus/∂Pxsh assigned to the "from" bus)
            Tx[nnz] = V[f] * np.conj(yft_dsh * V[t])
            Ti[nnz] = i_idx
            Tj[nnz] = k_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSt_dtau_csc(nbr, st_indices, tau_indices, F: IntVec, T: IntVec, Ys: CxVec, tap: CxVec, V: CxVec) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbr: number of branches
    :param st_indices: array of st indices
    :param tau_indices: array of branch indices with tau control
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param V: Array of complex voltages
    :return: dSf_dsh
    :return: dSt_dtau
    """

    n_cols = len(tau_indices)
    n_rows = len(st_indices)
    max_nnz = len(tau_indices)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    i_lookup = make_lookup(nbr, st_indices)
    nnz = 0
    for k_idx, k in enumerate(tau_indices):
        i_idx = i_lookup[k]

        if i_idx > -1:
            f = F[k]
            t = T[k]

            # Partials of Ytt, Yff, Yft and Ytf w.r.t. Ɵ shift
            ytf_dsh = -Ys[k] / (1j * tap[k])

            # Partials of Sf w.r.t. Ɵ shift (makes sense that this is ∂Sbus/∂Pxsh assigned to the "from" bus)
            Tx[nnz] = V[t] * np.conj(ytf_dsh * V[f])
            Ti[nnz] = i_idx
            Tj[nnz] = k_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def derivatives_ma_csc_numba(nbus, nbr, iXxma, F, T, Ys, kconv, tap, tap_module, Bc, Beq, V) -> Tuple[
    CxCscTuple, CxCscTuple, CxCscTuple]:
    """
    Useful for the calculation of
    - dSbus_dQfma, dSf_dQfma, dSt_dQfma  -> wih iXxma=iQfma
    - dSbus_dQtma, dSf_dQtma, dSt_dQtma  -> wih iXxma=iQtma
    - dSbus_dVtma, dSf_dVtma, dSt_dVtma  -> wih iXxma=iVtma

    :param nbus: Number of buses
    :param nbr: Number of Branches
    :param iXxma: Array of indices {iQfma, iQtma, iVtma}
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param kconv: Array of "k2" parameters
    :param tap: Array of branch complex taps (ma * exp(1j * theta_sh)
    :param tap_module: Array of tap modules (this is to avoid extra calculations)
    :param Bc: Array of branch total shunt susceptance values (sum of the two legs)
    :param Beq: Array of regulation susceptance of the FUBM model
    :param V:Array of complex voltages

    :return: dSbus_dma, dSf_dma, dSt_dma
    """
    ndev = len(iXxma)

    _, _, dSbus_indices, dSbus_indptr, dSbus_data = cx_csc_empty(nbus, ndev, ndev * 2, False)
    _, _, dSf_indices, dSf_indptr, dSf_data = cx_csc_empty(nbr, ndev, ndev, False)
    _, _, dSt_indices, dSt_indptr, dSt_data = cx_csc_empty(nbr, ndev, ndev, False)

    for k, idx in enumerate(iXxma):
        f = F[idx]
        t = T[idx]

        YttB = Ys[idx] + 1j * (Bc[idx] / 2 + Beq[idx])

        # Partials of Ytt, Yff, Yft and Ytf w.r.t.ma
        dyff_dma = -2 * YttB / (np.power(kconv[idx], 2) * np.power(tap_module[idx], 3))
        dyft_dma = Ys[idx] / (kconv[idx] * tap_module[idx] * np.conj(tap[idx]))
        dytf_dma = Ys[idx] / (kconv[idx] * tap_module[idx] * tap[idx])

        val_f = V[f] * np.conj(dyff_dma * V[f] + dyft_dma * V[t])
        val_t = V[t] * np.conj(dytf_dma * V[f])

        dSbus_data[2 * k] = val_f
        dSbus_indices[2 * k] = f
        dSbus_data[2 * k + 1] = val_t
        dSbus_indices[2 * k + 1] = t
        dSbus_indptr[k] = 2 * k

        dSf_data[k] = val_f
        dSf_indices[k] = idx
        dSf_indptr[k] = k

        dSt_data[k] = val_t
        dSt_indices[k] = idx
        dSt_indptr[k] = k

    dSbus_indptr[ndev] = ndev * 2
    dSf_indptr[ndev] = ndev
    dSt_indptr[ndev] = ndev

    return (
        (nbus, ndev, dSbus_indices, dSbus_indptr, dSbus_data),
        (nbr, ndev, dSf_indices, dSf_indptr, dSf_data),
        (nbr, ndev, dSt_indices, dSt_indptr, dSt_data),
    )


# original one
@njit(cache=True)
def dSbus_dm_csc(nbus, bus_indices, m_indices, F: IntVec, T: IntVec, Ys: CxVec, Bc: Vec,
                 tap: CxVec, tap_module: Vec, V: CxVec) -> CxCscTuple:
    """

    :param nbus:
    :param bus_indices: bus indices involved
    :param m_indices: branch indices where m is controlled
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param Bc: Array of branch total susceptance values (sum of the two legs)
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param tap_module: Array of tap modules
    :param V: Array of complex voltages
    :return:
    """
    n_cols = len(m_indices)
    n_rows = len(bus_indices)
    max_nnz = len(m_indices) * 2
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(m_indices):
        f = F[k]
        t = T[k]
        f_idx = j_lookup[f]
        t_idx = j_lookup[t]

        # from side
        if f_idx >= 0:
            YttB = Ys[k] + 1j * (Bc[k] / 2)
            dyff_dm = -2 * YttB / np.power(tap_module[k], 3)
            dyft_dm = Ys[k] / (tap_module[k] * np.conj(tap[k]))
            Tx[nnz] = V[f] * np.conj(dyff_dm * V[f] + dyft_dm * V[t])
            Ti[nnz] = f_idx
            Tj[nnz] = k_counter
            nnz += 1

        # to side
        if t_idx >= 0:
            dytf_dm = Ys[k] / (tap_module[k] * tap[k])
            Tx[nnz] = V[t] * np.conj(dytf_dm * V[f])
            Ti[nnz] = t_idx
            Tj[nnz] = k_counter
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSf_dm_csc(nbr, sf_indices, m_indices, F: IntVec, T: IntVec, Ys: CxVec, Bc: Vec,
               tap: CxVec, tap_module: Vec, V: CxVec) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbr
    :param sf_indices: array of sf indices
    :param m_indices: array of branch indices with tau control
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param Bc: Array of branch total susceptance values
    :param Beq: Array of regulation susceptance of the FUBM model
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param tap_module: Array of tap modules
    :param V: Array of complex voltages
    :return: dSf_dsh
    """
    n_cols = len(m_indices)
    n_rows = len(sf_indices)
    max_nnz = len(m_indices)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    i_lookup = make_lookup(nbr, sf_indices)
    nnz = 0
    for k_idx, k in enumerate(m_indices):
        i_idx = i_lookup[k]

        if i_idx > -1:
            f = F[k]
            t = T[k]

            YttB = Ys[k] + 1j * (Bc[k] / 2.0)

            # Partials of Ytt, Yff, Yft and Ytf w.r.t.ma
            dyff_dma = -2 * YttB /  np.power(tap_module[k], 3)
            dyft_dma = Ys[k] / ( tap_module[k] * np.conj(tap[k]))

            # Partials of Sf w.r.t. Ɵ shift (makes sense that this is ∂Sbus/∂Pxsh assigned to the "from" bus)
            Tx[nnz] = V[f] * np.conj(dyff_dma * V[f] + dyft_dma * V[t])
            Ti[nnz] = i_idx
            Tj[nnz] = k_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSt_dm_csc(nbr, st_indices, m_indices, F: IntVec, T: IntVec, Ys: CxVec,
               tap: CxVec, tap_module: Vec, V: CxVec) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbr:
    :param st_indices: array of st indices
    :param m_indices: array of branch indices with tau control
    :param F: Array of branch "from" bus indices
    :param T: Array of branch "to" bus indices
    :param Ys: Array of branch series admittances
    :param kconv: Array of "k2" parameters
    :param tap: Array of branch complex taps (m * exp(1j * tau)
    :param tap_module
    :param V: Array of complex voltages
    :return: dSf_dsh
    :return: dSt_dtau
    """

    n_cols = len(m_indices)
    n_rows = len(st_indices)
    max_nnz = len(m_indices)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    i_lookup = make_lookup(nbr, st_indices)
    nnz = 0
    for k_idx, k in enumerate(m_indices):
        i_idx = i_lookup[k]

        if i_idx > -1:
            f = F[k]
            t = T[k]

            dytf_dma = Ys[k] / (tap_module[k] * tap[k])

            # Partials of Sf w.r.t. Ɵ shift (makes sense that this is ∂Sbus/∂Pxsh assigned to the "from" bus)
            Tx[nnz] = V[t] * np.conj(dytf_dma * V[f])
            Ti[nnz] = i_idx
            Tj[nnz] = k_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def derivatives_Beq_csc_numba(nbus, nbr, iBeqx, F, V, tap_module, kconv):
    """
    Compute the derivatives of:
    - dSbus_dBeqz, dSf_dBeqz, dSt_dBeqz -> iBeqx=iBeqz
    - dSbus_dBeqv, dSf_dBeqv, dSt_dBeqv -> iBeqx=iBeqv

    :param nbus: Number of buses
    :param nbr: Number of Branches
    :param iBeqx: array of indices {iBeqz, iBeqv}
    :param F: Array of branch "from" bus indices
    :param V:Array of complex voltages
    :param tap_module: Array of branch taps modules
    :param kconv: Array of "k2" parameters

    :return:
    - dSbus_dBeqz, dSf_dBeqz, dSt_dBeqz -> if iBeqx=iBeqz
    - dSbus_dBeqv, dSf_dBeqv, dSt_dBeqv -> if iBeqx=iBeqv
    """

    ndev = len(iBeqx)

    _, _, dSbus_indices, dSbus_indptr, dSbus_data = cx_csc_empty(nbus, ndev, ndev, False)
    _, _, dSf_indices, dSf_indptr, dSf_data = cx_csc_empty(nbr, ndev, ndev, False)
    dSt_dBeq = cx_csc_zeros(nbr, ndev)

    for k, idx in enumerate(iBeqx):
        # k: 0, 1, 2, 3, 4, ...
        # idx: actual branch index in the general Branches schema

        f = F[idx]

        # Partials of Ytt, Yff, Yft and Ytf w.r.t.Beq
        dyff_dBeq = 1j / np.power(kconv[idx] * tap_module[idx], 2.0)

        # Partials of S w.r.t.Beq
        val_f = V[f] * np.conj(dyff_dBeq * V[f])

        dSbus_data[k] = val_f
        dSbus_indices[k] = f
        dSbus_indptr[k] = k

        dSf_data[k] = val_f
        dSf_indices[k] = idx
        dSf_indptr[k] = k

    dSbus_indptr[ndev] = ndev
    dSf_indptr[ndev] = ndev

    return (
        (nbus, ndev, dSbus_indices, dSbus_indptr, dSbus_data),
        (nbr, ndev, dSf_indices, dSf_indptr, dSf_data),
        dSt_dBeq,
    )


@njit(cache=True)
def dSbus_dbeq_csc(nbus, bus_indices, beq_indices, F: IntVec, kconv: Vec, tap_module: Vec, V: CxVec) -> CxCscTuple:
    """

    :param nbus:
    :param bus_indices:
    :param beq_indices:
    :param F: Array of branch "from" bus indices
    :param kconv: Array of "k2" parameters
    :param tap_module: Array of tap modules
    :param V: Array of complex voltages
    :return:
    """
    n_cols = len(beq_indices)
    n_rows = len(bus_indices)
    max_nnz = len(beq_indices)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, bus_indices)

    nnz = 0
    # for j_counter, j in enumerate(bus_indices):  # para cada columna j ...
    for k_counter, k in enumerate(beq_indices):
        f = F[k]
        f_idx = j_lookup[f]

        # from side
        if f_idx >= 0:
            """
            # Partials of Ytt, Yff, Yft and Ytf w.r.t.Beq
            dyff_dBeq = 1j / np.power(kconv[idx] * tap_module[idx], 2.0)
    
            # Partials of S w.r.t.Beq
            val_f = V[f] * np.conj(dyff_dBeq * V[f])
            """

            dyff_dBeq = 1.0j / np.power(kconv[k] * tap_module[k] + 1e-20, 2.0)
            Tx[nnz] = V[f] * np.conj(dyff_dBeq * V[f])
            Ti[nnz] = f_idx
            Tj[nnz] = k_counter
            nnz += 1

        # to side: it is zero

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSf_dbeq_csc(nbr, sf_indices, beq_indices, F: IntVec, kconv: Vec, tap_module: Vec, V: CxVec) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param nbr: Number of branches
    :param sf_indices: array of sf indices
    :param beq_indices: array of branch indices with tau control
    :param F: Array of branch "from" bus indices
    :param kconv: Array of "k2" parameters
    :param tap_module: Array of tap modules
    :param V: Array of complex voltages
    :return: dSf_dsh
    """
    n_cols = len(beq_indices)
    n_rows = len(sf_indices)
    max_nnz = len(beq_indices)
    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    i_lookup = make_lookup(nbr, sf_indices)
    nnz = 0
    for k_idx, k in enumerate(beq_indices):
        i_idx = i_lookup[k]

        if i_idx > -1:
            f = F[k]

            # Partials of Ytt, Yff, Yft and Ytf w.r.t.Beq
            dyff_dBeq = 1j / np.power(kconv[k] * tap_module[k] + 1e-20, 2.0)

            # Partials of Sf w.r.t. Ɵ shift (makes sense that this is ∂Sbus/∂Pxsh assigned to the "from" bus)
            Tx[nnz] = V[f] * np.conj(dyff_dBeq * V[f])
            Ti[nnz] = i_idx
            Tj[nnz] = k_idx
            nnz += 1

    # convert to csc
    return cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dSt_dbeq_csc(sf_indices, beq_indices) -> CxCscTuple:
    """
    This function computes the derivatives of Sbus, Sf and St w.r.t. the tap angle (tau)
    - dSbus_dPfsh, dSf_dPfsh, dSt_dPfsh -> if iPxsh=iPfsh
    - dSbus_dPfdp, dSf_dPfdp, dSt_dPfdp -> if iPxsh=iPfdp

    :param sf_indices: array of sf indices
    :param beq_indices: array of branch indices with tau control
    :return: dSf_dsh
    :return: dSt_dtau
    """

    n_cols = len(beq_indices)
    n_rows = len(sf_indices)
    return cx_csc_zeros(n_rows, n_cols)


@njit(cache=True)
def dLossvsc_dVm_csc(nvsc, nbus, i_u_vm, alpha2, alpha3, Vm, Pt, Qt, T) -> CscTuple:
    """
        pq = Pt[ig_plossacdc] * Pt[ig_plossacdc] + Qt[ig_plossacdc] * Qt[ig_plossacdc]
        pq_sqrt = np.sqrt(pq)
        pq_sqrt += 1e-20
        dLacdc_dVm = (alpha2[vsc_order] * pq_sqrt * Qt[ig_plossacdc] / (Vm[T_acdc] * Vm[T_acdc])
                      + 2 * alpha3[vsc_order] * (pq) / (
                              Vm[T_acdc[vsc_order]] * Vm[T_acdc[vsc_order]] * Vm[T_acdc[vsc_order]]))
    """
    n_cols = len(i_u_vm)
    n_rows = nvsc
    max_nnz = nvsc
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    j_lookup = make_lookup(nbus, i_u_vm)

    for kidx in range(nvsc):
        t = T[kidx]

        if j_lookup[t] >= 0:

            Vm_t = Vm[t]
            pq = Pt[kidx] * Pt[kidx] + Qt[kidx] * Qt[kidx]
            pq_sqrt = np.sqrt(pq) + 1e-20

            Tx[nnz] = - (alpha2[kidx] * pq_sqrt / (Vm_t * Vm_t) + 2 * alpha3[kidx] * pq / (Vm_t * Vm_t * Vm_t))
            Ti[nnz] = kidx
            Tj[nnz] = j_lookup[t]
            nnz += 1

    # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLosshvdc_dVm_csc(nhvdc: int, nbus: int, i_u_vm: IntVec, Vm: Vec, Pf_hvdc: Vec,
                      hvdc_r: Vec, F_hvdc: IntVec):
    """
    dLosshvdc = rpu * Pf_hvdc / Vm[F_hvdc]**2 - Pf_hvdc - Pt_hvdc
    """
    n_cols = len(i_u_vm)
    n_rows = nhvdc
    max_nnz = nhvdc
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    j_lookup = make_lookup(nbus, i_u_vm)

    for kidx in range(nhvdc):
        f = F_hvdc[kidx]

        if j_lookup[f] >= 0:

            Vm_f = Vm[f]
            dLosshvdc_dVmf = - 2 * hvdc_r[kidx] * Pf_hvdc[kidx] / (Vm_f * Vm_f * Vm_f)

            Tx[nnz] = dLosshvdc_dVmf
            Ti[nnz] = kidx
            Tj[nnz] = j_lookup[f]
            nnz += 1

    # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLosshvdc_dPfhvdc_csc(nhvdc, Vm, hvdc_r, F_hvdc):
    """
    dLosshvdc = rpu * Pf_hvdc / Vm[F_hvdc]**2 - Pf_hvdc - Pt_hvdc
    """
    n_cols = nhvdc
    n_rows = nhvdc
    max_nnz = nhvdc
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    for kidx in range(nhvdc):
        f = F_hvdc[kidx]
        Vm_f =Vm[f]
        dLosshvdc_dPfhvdc = hvdc_r[kidx] / (Vm_f * Vm_f) - 1

        Tx[nnz] = dLosshvdc_dPfhvdc
        Ti[nnz] = kidx
        Tj[nnz] = kidx
        nnz += 1

    # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLosshvdc_dPthvdc_csc(nhvdc):
    """
    dLosshvdc = rpu * Pf_hvdc / Vm[F_hvdc]**2 - Pf_hvdc - Pt_hvdc
    """
    n_cols = nhvdc
    n_rows = nhvdc
    max_nnz = nhvdc
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    for kidx in range(nhvdc):

        dLosshvdc_dPthvdc = - 1

        Tx[nnz] = dLosshvdc_dPthvdc
        Ti[nnz] = kidx
        Tj[nnz] = kidx
        nnz += 1

    # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dInjhvdc_dPfhvdc_csc(nhvdc):
    """
    dInjhvdc = Pf_hvdc - Pset - droop(Va[f] - Va[t])
    """
    n_cols = nhvdc
    n_rows = nhvdc
    max_nnz = nhvdc
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    for kidx in range(nhvdc):

        dInjhvdc_dPthvdc = + 1

        Tx[nnz] = dInjhvdc_dPthvdc
        Ti[nnz] = kidx
        Tj[nnz] = kidx
        nnz += 1

    # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLossvsc_dPfvsc_csc(nvsc, u_vsc_pf) -> CscTuple:
    """
    Compute dLossvsc_dPfvsc in CscTuple format with column indices aligned to u_vsc_pf.

    :param nvsc: Total number of rows in the matrix (number of VSCs).
    :param u_vsc_pf: Indices to define the column indices for the sparse matrix.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(u_vsc_pf)  # Number of columns (length of u_vsc_pf).
    n_rows = nvsc  # Number of rows (equal to nvsc).
    max_nnz = len(u_vsc_pf)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0  # Counter for non-zero entries

    for k, vsc in enumerate(u_vsc_pf):

        # Populate COO format arrays
        Tx[nnz] = -1.0
        Ti[nnz] = vsc  # Row index corresponds to the current VSC
        Tj[nnz] = k  # Column index aligns with u_vsc_pf
        nnz += 1

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLossvsc_dPtvsc_csc(nvsc, u_vsc_pt, alpha2, alpha3, Vm, Pt, Qt, T_vsc) -> CscTuple:
    """
    Compute the sparse matrix for the derivative of loss with respect to Pt in CscTuple format.

    :param nvsc: Number of VSCs (rows of the matrix).
    :param u_vsc_pt: Column indices for the sparse matrix.
    :param alpha2: Array of alpha2 coefficients.
    :param alpha3: Array of alpha3 coefficients.
    :param Vm: Voltage magnitudes at buses.
    :param Pt: Active power flows.
    :param Qt: Reactive power flows.
    :param T_vsc: Indices for VSC buses.
    :return: Sparse matrix in CscTuple format.
    """

    n_cols = len(u_vsc_pt)  # Number of columns (length of i_u_pt).
    n_rows = nvsc  # Number of rows (equal to nvsc).
    max_nnz = len(u_vsc_pt)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0  # Counter for non-zero entries

    for k, vsc in enumerate(u_vsc_pt):
        t = T_vsc[vsc]
        Vm_t = Vm[t]
        val = (alpha2[vsc] / Vm_t * 1 / np.sqrt(Pt[vsc] * Pt[vsc] + Qt[vsc] * Qt[vsc] + 1e-20) * Pt[vsc]
               + 2 * alpha3[vsc] * Pt[vsc] / (Vm_t * Vm_t) - 1)

        # Populate COO format arrays
        Tx[nnz] = val
        Ti[nnz] = vsc  # Row index corresponds to the current VSC
        Tj[nnz] = k  # Column index aligns with u_vsc_pf, should be equal to k
        nnz += 1

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLossvsc_dQtvsc_csc(nvsc, u_vsc_qt, alpha2, alpha3, Vm, Pt, Qt, T_vsc) -> CscTuple:
    """
    Compute the sparse matrix for the derivative of loss with respect to Qt in CscTuple format.

    :param nvsc: Number of VSCs (rows of the matrix).
    :param u_vsc_pt: Column indices for the sparse matrix.
    :param alpha2: Array of alpha2 coefficients.
    :param alpha3: Array of alpha3 coefficients.
    :param Vm: Voltage magnitudes at buses.
    :param Pt: Active power flows.
    :param Qt: Reactive power flows.
    :param T_vsc: Indices for VSC buses.
    :return: Sparse matrix in CscTuple format.
    """

    n_cols = len(u_vsc_qt)  # Number of columns (length of i_u_qt).
    n_rows = nvsc  # Number of rows (equal to nvsc).
    max_nnz = len(u_vsc_qt)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0  # Counter for non-zero entries

    for k, vsc in enumerate(u_vsc_qt):
        t = T_vsc[vsc]
        Vm_t = Vm[t]
        val = (alpha2[vsc] / Vm_t * 1 / np.sqrt(Pt[vsc] * Pt[vsc] + Qt[vsc] * Qt[vsc] + 1e-20) * Qt[vsc]
               + 2 * alpha3[vsc] * Qt[vsc] / (Vm_t * Vm_t))

        # Populate COO format arrays
        Tx[nnz] = val
        Ti[nnz] = vsc  # Row index corresponds to the current VSC
        Tj[nnz] = k  # Column index aligns with u_vsc_pf, should be equal to k
        nnz += 1

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)

@njit(cache=True)
def dIvsc_dPfpvsc_csc(k_vsc_has_dc_n, u_vsc_pfp, Vm, Va, Fdcn_vsc) -> CscTuple:
    """
    Compute dIvsc_dPfpvsc in CscTuple format.
    :param k_vsc_has_dc_n: array of VSC indices with negative poles.
    :param u_vsc_pfp: Column indices for the sparse matrix.
    :param Vm: Voltage magnitudes at buses.
    :param Va: Voltage angles at buses (used for the signed DC voltage Vm*cos(Va)).
    :param Fdcn_vsc: From negative bus indices for VSCs.
    :return: Sparse matrix in CscTuple format.
    """
    ndev = len(k_vsc_has_dc_n)
    n_cols = len(u_vsc_pfp)  # Number of columns (length of i_u_pfp).
    n_rows = ndev  # Number of rows (equal to nvsc with negative pole asigned).
    max_nnz = len(u_vsc_pfp)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0  # Counter for non-zero entries
    vsc_row_lookup: IntVec = make_lookup(len(Fdcn_vsc), k_vsc_has_dc_n)

    for k, vsc in enumerate(u_vsc_pfp):
        fn = Fdcn_vsc[vsc]
        row_idx: int = vsc_row_lookup[vsc]

        if fn > -1 and row_idx >= 0:
            val = Vm[fn] * np.cos(Va[fn])  # signed DC voltage of the neutral bus

            # Populate COO format arrays
            Tx[nnz] = val
            # Alex review required: address the compact static SC bipolar-balance row.
            Ti[nnz] = row_idx
            Tj[nnz] = k  # Column index aligns with u_vsc_pfp, should be equal to k
            nnz += 1
        else:
            pass

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)

@njit(cache=True)
def dIvsc_dPfnvsc_csc(k_vsc_has_dc_n, u_vsc_pfn, Vm, Va, Fdcp_vsc) -> CscTuple:
    """
    Compute dIvsc_dPfnvsc in CscTuple format.
    :param k_vsc_has_dc_n: array of VSC indices with negative poles.
    :param u_vsc_pfn: Column indices for the sparse matrix.
    :param Vm: Voltage magnitudes at buses.
    :param Va: Voltage angles at buses (used for the signed DC voltage Vm*cos(Va)).
    :param Fdcp_vsc: From positive bus indices for VSCs.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(u_vsc_pfn)  # Number of columns (length of i_u_pfn).
    n_rows = len(k_vsc_has_dc_n)  # Number of rows (equal to nvsc with negative poles connected).
    max_nnz = len(u_vsc_pfn)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0  # Counter for non-zero entries
    vsc_row_lookup: IntVec = make_lookup(len(Fdcp_vsc), k_vsc_has_dc_n)

    for k, vsc in enumerate(u_vsc_pfn):
        fp = Fdcp_vsc[vsc]
        row_idx: int = vsc_row_lookup[vsc]
        if row_idx >= 0:
            val = Vm[fp] * np.cos(Va[fp])  # signed DC voltage of the pole bus

            # Populate COO format arrays
            Tx[nnz] = val
            Ti[nnz] = row_idx
            Tj[nnz] = k  # Column index aligns with u_vsc_pfn, should be equal to k
            nnz += 1
        else:
            pass

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dIvsc_dVm_csc(k_vsc_has_dc_n: IntVec,
                  nbus: int,
                  i_u_vm: IntVec, Pfp_vsc, Pfn_vsc, Va, Fdcp_vsc, Fdcn_vsc) -> CscTuple:
    """
    Compute dIvsc_dVm in CscTuple format.
    :param k_vsc_has_dc_n: array of VSC indices with negative poles.
    :param nbus: Number of buses.
    :param i_u_vm: Column indices for the sparse matrix.
    :param Pfp_vsc: Active power flows from positive bus to VSC.
    :param Pfn_vsc: Active power flows from negative bus to VSC.
    :param Va: Voltage angles at buses (used for the signed DC voltage Vm*cos(Va)).
    :param Fdcp_vsc: From positive bus indices for VSCs.
    :param Fdcn_vsc: From negative bus indices for VSCs.
    :return: Sparse matrix in CscTuple format.
    """
    n_dev = len(k_vsc_has_dc_n)
    n_cols = len(i_u_vm)  # Number of columns (length of i_u_vm).
    n_rows = n_dev  # Number of rows (equal to nvsc).
    max_nnz = 2 * n_dev  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0

    j_lookup = make_lookup(nbus, i_u_vm)

    # Alex review required: address compact static SC bipolar-balance rows by position.
    row_idx: int = 0
    for kidx in k_vsc_has_dc_n:
        fp = Fdcp_vsc[kidx]
        fn = Fdcn_vsc[kidx]

        if j_lookup[fp] >= 0:
            Tx[nnz] = Pfn_vsc[kidx] * np.cos(Va[fp])  # d(balance)/dVm[pole], signed
            Ti[nnz] = row_idx
            Tj[nnz] = j_lookup[fp]
            nnz += 1
        else:
            pass

        if fn > -1:
            if j_lookup[fn] >= 0:
                Tx[nnz] = Pfp_vsc[kidx] * np.cos(Va[fn])  # d(balance)/dVm[neutral], signed
                Ti[nnz] = row_idx
                Tj[nnz] = j_lookup[fn]
                nnz += 1
            else:
                pass
        else:
            pass
        row_idx += 1

    # # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dDroopvsc_dVm_csc(n_droop: int, nbus: int, i_u_vm, k_vsc_pfp_droop, Fdcp_vsc, dpfp_droop_slope) -> CscTuple:
    """
    Compute the d(droop equation)/dVm block
    :param n_droop: number of droop equations (rows)
    :param nbus: number of buses
    :param i_u_vm: unknown-Vm bus indices (column space)
    :param k_vsc_pfp_droop: VSC index of each droop equation
    :param Fdcp_vsc: from (positive pole) bus index of each VSC
    :param dpfp_droop_slope: d(Pfp)/dVm slope of each droop equation
    :return: CscTuple block.
    """
    j_lookup = make_lookup(nbus, i_u_vm)
    Tx = np.empty(n_droop, dtype=np.float64)
    Ti = np.empty(n_droop, dtype=np.int32)
    Tj = np.empty(n_droop, dtype=np.int32)
    nnz = 0
    for i in range(n_droop):
        slope = dpfp_droop_slope[i]
        if slope != 0.0:
            jc = j_lookup[Fdcp_vsc[k_vsc_pfp_droop[i]]]
            if jc >= 0:
                Tx[nnz] = -slope
                Ti[nnz] = i
                Tj[nnz] = jc
                nnz += 1
    return triplets_to_csc(n_droop, len(i_u_vm), Ti, Tj, Tx, nnz)


@njit(cache=True)
def dVmdcDiff_dVm_csc(n_diff: int, nbus: int, i_u_vm, k_vsc_vmdc_diff, Fdcp_vsc, Fdcn_vsc, Va) -> CscTuple:
    """
    Compute the d/dVm block of the bipolar Vm_dc pole-to-pole equation
    (V[F].real - V[F_dcn].real) - Udc_set = 0. Using V.real = Vm*cos(Va):
    d/dVm[F] = cos(Va[F]) and d/dVm[F_dcn] = -cos(Va[F_dcn]).
    :param n_diff: number of pole-to-pole equations (rows)
    :param nbus: number of buses
    :param i_u_vm: unknown-Vm bus indices (column space)
    :param k_vsc_vmdc_diff: VSC index of each pole-to-pole equation
    :param Fdcp_vsc: from (positive pole) bus index of each VSC
    :param Fdcn_vsc: negative pole bus index of each VSC
    :param Va: voltage angles at buses (used for the signed DC voltage Vm*cos(Va))
    :return: CscTuple block.
    """
    j_lookup = make_lookup(nbus, i_u_vm)
    max_nnz = 2 * n_diff
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0
    for i in range(n_diff):
        k = k_vsc_vmdc_diff[i]
        fp = Fdcp_vsc[k]
        fn = Fdcn_vsc[k]
        jp = j_lookup[fp]
        if jp >= 0:
            Tx[nnz] = np.cos(Va[fp])  # d(V[F].real)/dVm[F]
            Ti[nnz] = i
            Tj[nnz] = jp
            nnz += 1
        if fn > -1:
            jn = j_lookup[fn]
            if jn >= 0:
                Tx[nnz] = -np.cos(Va[fn])  # -d(V[F_dcn].real)/dVm[F_dcn]
                Ti[nnz] = i
                Tj[nnz] = jn
                nnz += 1
    return triplets_to_csc(n_diff, len(i_u_vm), Ti, Tj, Tx, nnz)


@njit(cache=True)
def dunit_vsc_csc(n_eq: int, nvsc: int, k_vsc_eq, u_vsc_col) -> CscTuple:
    """
    Block for a VSC equation that depends linearly (coefficient +1) on one unknown
    Row i relates to the equation, column to the unknown 
    To recycle some code.
    :param n_eq: number of equations (rows)
    :param nvsc: total number of VSCs (domain size for the lookup)
    :param k_vsc_eq: VSC index of each equation
    :param u_vsc_col: unknown VSC indices
    :return: CscTuple block
    """
    col_lookup = make_lookup(nvsc, u_vsc_col)
    Tx = np.empty(n_eq, dtype=np.float64)
    Ti = np.empty(n_eq, dtype=np.int32)
    Tj = np.empty(n_eq, dtype=np.int32)
    nnz = 0
    for i in range(n_eq):
        c = col_lookup[k_vsc_eq[i]]
        if c >= 0:
            Tx[nnz] = 1.0
            Ti[nnz] = i
            Tj[nnz] = c
            nnz += 1
    return triplets_to_csc(n_eq, len(u_vsc_col), Ti, Tj, Tx, nnz)


@njit(cache=True)
def dImaxvsc_dVm_csc(nbus, k_vsc_imax, i_u_vm, Pt_vsc, Qt_vsc, Vm, T_vsc) -> CscTuple:
    """
    Compute dImaxvsc_dVm in CscTuple format.
    The equation is: (P**2 + Q**2) / Vm**2 - Imax**2 = 0
    :param nbus: Number of buses.
    :param k_vsc_imax: VSC indices working at maximum current.
    :param i_u_vm: Column indices for the sparse matrix.
    :param Pt_vsc: Active power flow on the AC side of the VSC.
    :param Qt_vsc: Reactive power flow on the AC side of the VSC.
    :param Vm: Voltage magnitude
    :param T_vsc: Bus index pointing to the AC bus of the VSC.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(i_u_vm)  # Number of columns (length of i_u_vm).
    n_rows = len(k_vsc_imax)  # Number of rows (equal to nvsc).
    max_nnz = len(k_vsc_imax)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0

    j_lookup = make_lookup(nbus, i_u_vm)

    for i, kidx in enumerate(k_vsc_imax):
        t_ac = T_vsc[kidx]

        if j_lookup[t_ac] >= 0:  # If Vm is unknown
            Tx[nnz] = -2 * (Pt_vsc[kidx]**2 + Qt_vsc[kidx]**2) / Vm[t_ac]**3
            Ti[nnz] = i
            Tj[nnz] = j_lookup[t_ac]
            nnz += 1

    # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dImaxvsc_dPQ_csc(nvsc, k_vsc_imax, u_vsc_pqt, PQt_vsc, Vm, T_vsc) -> CscTuple:
    """
    Compute dImaxvsc_dPQ in CscTuple format.
    The equation is: (P**2 + Q**2) / Vm**2 - Imax**2 = 0
    :param nvsc: Number of VSCs (rows of the matrix).
    :param k_vsc_imax: VSC indices working at maximum current.
    :param u_vsc_pqt: P or Q indices where the AC side power is unknonw.
    :param PQt_vsc: Active or reactive power flow on the AC side of the VSC.
    :param Vm: Voltage magnitude
    :param T_vsc: Bus index pointing to the AC bus of the VSC.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(u_vsc_pqt)  # Number of columns (length of i_u_vm).
    n_rows = len(k_vsc_imax)  # Number of rows (equal to nvsc).
    max_nnz = len(k_vsc_imax)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0

    j_lookup = make_lookup(nvsc, u_vsc_pqt)

    for i, kidx in enumerate(k_vsc_imax):
        t_ac = T_vsc[kidx]

        if j_lookup[kidx] >= 0:  # If P or Q is unknown
            Tx[nnz] = 2 * PQt_vsc[kidx] / Vm[t_ac]**2
            Ti[nnz] = i
            Tj[nnz] = j_lookup[kidx]
            nnz += 1

    # # convert to csc
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dP_dPfvsc_csc(i_k_p, u_vsc_pf, F_vsc) -> CscTuple:
    """
    Compute dP_dPfvsc in CscTuple format.

    :param i_k_p: Indices for the rows corresponding to the power injections.
    :param u_vsc_pf: Column indices for the sparse matrix.
    :param F_vsc: From bus indices for VSCs.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(u_vsc_pf)  # Number of columns (length of u_vsc_pf).
    n_rows = len(i_k_p)  # Number of rows (equal to nbus).
    max_nnz = len(u_vsc_pf)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(len(i_k_p), i_k_p)
    # i_k_p_set = set(i_k_p)
    nnz = 0  # Counter for non-zero entries

    # my way below
    for vsc_idx, vsc in enumerate(u_vsc_pf):
        f_bus = F_vsc[vsc]

        if j_lookup[f_bus] >= 0:
        # if f_bus in i_k_p_set:
            Tx[nnz] = 1.0
            # Ti[nnz] = f_bus
            Ti[nnz] = j_lookup[f_bus]
            Tj[nnz] = vsc_idx
            nnz += 1

    # Convert to CscTuple
    return cx_csc_real(cx_triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz))


@njit(cache=True)
def dPQ_dPQft_csc(nbus: int, nvsc: int, i_k_pq: IntVec, u_dev_pq: IntVec, FT_dev: IntVec) -> CscTuple:
    """
    Calculate the derivatives of the power balance with respect to injections of branches
    The method works for vscs and transformers without loss of generality

    :param i_k_pq: Indices for the rows corresponding to the power injections.
    :param u_dev_pq: Column indices for the sparse matrix.
    :param FT_dev: From or To bus indices.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(u_dev_pq)  # Number of columns (length of u_vsc_pf).
    n_rows = len(i_k_pq)  # Number of rows (equal to nbus).
    max_nnz = len(u_dev_pq)  # Maximum number of non-zero entries.

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, i_k_pq)
    vsc_lookup = make_lookup(nvsc, u_dev_pq)
    nnz = 0  # Counter for non-zero entries

    # my way below
    for dev_idx, dev in enumerate(u_dev_pq):
        f_bus = FT_dev[dev]

        if f_bus > -1:
            if j_lookup[f_bus] >= 0:
                Tx[nnz] = 1.0
                Ti[nnz] = j_lookup[f_bus]
                Tj[nnz] = vsc_lookup[dev]
                nnz += 1

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dInj_dVa_csc(nhvdc, i_u_va, hvdc_pset, hvdc_r, hvdc_droop, V, F_hvdc, T_hvdc) -> CscTuple:
    """
    Compute dInj_dVa in CscTuple format for HVDC systems.

    :param nhvdc: Number of HVDC systems (rows of the matrix).
    :param i_u_va: Column indices for the sparse matrix (corresponding to voltage angles Va).
    :param hvdc_pset: HVDC power setpoints.
    :param hvdc_r: HVDC resistance values.
    :param hvdc_droop: HVDC droop coefficients.
    :param V: Voltage magnitudes at buses.
    :param F_hvdc: From-bus indices for HVDC.
    :param T_hvdc: To-bus indices for HVDC.
    :return: Sparse matrix in CscTuple format.
    """
    n_cols = len(i_u_va)  # Number of columns (length of i_u_va).
    n_rows = nhvdc  # Number of rows (equal to nhvdc).
    max_nnz = 2 * nhvdc  # Maximum number of non-zero entries (2 per HVDC system).

    Tx = np.empty(max_nnz, dtype=np.complex128)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    nnz = 0  # Counter for non-zero entries

    for k in range(nhvdc):
        from_bus = F_hvdc[k]  # From-bus index
        to_bus = T_hvdc[k]  # To-bus index

        # Row index for this HVDC system
        row_idx = k

        # From-side derivative (positive hvdc_droop)
        Tx[nnz] = hvdc_droop[k]
        Ti[nnz] = row_idx
        Tj[nnz] = from_bus
        nnz += 1

        # To-side derivative (negative hvdc_droop)
        Tx[nnz] = -hvdc_droop[k]
        Ti[nnz] = row_idx
        Tj[nnz] = to_bus
        nnz += 1

    # Convert to CscTuple
    return cx_csc_real(cx_triplets_to_csc(n_rows, n_cols, Ti[:nnz], Tj[:nnz], Tx[:nnz], nnz))


@njit(cache=True)
def dInjhvdc_dVa_csc(nhvdc, nbus, i_u_va, hvdc_droop, F_hvdc, T_hvdc) -> CscTuple:
    """
    Compute dInjhvdc_dVa in CscTuple format for HVDC systems.

    :param nhvdc: Number of HVDC systems (rows of the matrix).
    :param nbus: Number of buses in the system.
    :param i_u_va: Column indices for the sparse matrix (corresponding to voltage angles Va).
    :param hvdc_droop_idx: Indices corresponding to HVDC droop control.
    :param hvdc_droop: HVDC droop coefficients.
    :param F_hvdc: From-bus indices for HVDC.
    :param T_hvdc: To-bus indices for HVDC.
    :return: Sparse matrix in CscTuple format.
    """

    n_cols = len(i_u_va)
    n_rows = nhvdc  # Number of rows (equal to nhvdc).
    max_nnz = 2 * nhvdc  # Maximum number of non-zero entries (two for HVDC, touches 2 buses)

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)

    j_lookup = make_lookup(nbus, i_u_va)
    nnz = 0  # Counter for non-zero entries

    for k in range(nhvdc):

        # Compute the derivative for the from-side
        dInjhvdc_dVaf = -hvdc_droop[k]
        dInjhvdc_dVat = +hvdc_droop[k]

        # Populate COO format arrays, only where the bus variable is an unknown
        if j_lookup[F_hvdc[k]] >= 0:
            Tx[nnz] = dInjhvdc_dVaf
            Ti[nnz] = k  # Row index corresponds to the current HVDC system
            Tj[nnz] = j_lookup[F_hvdc[k]]  # Column index corresponds to the from-bus
            nnz += 1

        if j_lookup[T_hvdc[k]] >= 0:
            Tx[nnz] = dInjhvdc_dVat
            Ti[nnz] = k  # Row index corresponds to the current HVDC system
            Tj[nnz] = j_lookup[T_hvdc[k]]  # Column index corresponds to the to-bus
            nnz += 1

    # Convert to CscTuple
    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLossvsc_dVm_curr_csc(nvsc: int, nbus: int, i_u_vm: IntVec, alpha2: Vec, alpha3: Vec,
                          Vm: Vec, Pt: Vec, Qt: Vec, T: IntVec,
                          Ifp: Vec, Va: Vec, Fdcp: IntVec, Fdcn: IntVec) -> CscTuple:
    """
    d/dVm block of the VSC loss equation in the current-based DC formulation:
        loss = PLoss_IEC(It) - Pt - Vdcp * Ifp + Vdcn * Ifp
    with It = sqrt(Pt^2 + Qt^2) / Vm[T] and Vdc = Vm * cos(Va) the signed DC voltage.
    Per VSC k there are up to three entries:
        d/dVm[T]    = -(alpha2 * It / Vm[T] + 2 * alpha3 * It^2 / Vm[T])
        d/dVm[Fdcp] = -Ifp * cos(Va[Fdcp])
        d/dVm[Fdcn] = +Ifp * cos(Va[Fdcn])   (only when the negative pole exists)
    :param nvsc: number of VSCs (rows)
    :param nbus: number of buses
    :param i_u_vm: unknown Vm bus indices (column space)
    :param alpha2: linear loss coefficient per VSC
    :param alpha3: quadratic loss coefficient per VSC
    :param Vm: voltage magnitudes
    :param Pt: VSC AC active power
    :param Qt: VSC AC reactive power
    :param T: VSC AC bus indices
    :param Ifp: VSC positive pole currents
    :param Va: voltage angles (0 or pi at DC buses as it gives the DC V sign)
    :param Fdcp: VSC positive pole bus indices
    :param Fdcn: VSC negative pole bus indices (-1 if not present)
    :return: CscTuple block
    """
    n_cols = len(i_u_vm)
    max_nnz = 3 * nvsc
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    j_lookup = make_lookup(nbus, i_u_vm)

    for kidx in range(nvsc):
        # AC side loss polynomial term
        t = T[kidx]
        if j_lookup[t] >= 0:
            Vm_t = Vm[t]
            pq = Pt[kidx] * Pt[kidx] + Qt[kidx] * Qt[kidx]
            pq_sqrt = np.sqrt(pq) + 1e-20
            Tx[nnz] = - (alpha2[kidx] * pq_sqrt / (Vm_t * Vm_t) + 2 * alpha3[kidx] * pq / (Vm_t * Vm_t * Vm_t))
            Ti[nnz] = kidx
            Tj[nnz] = j_lookup[t]
            nnz += 1

        # DC side -Udc * Ifp term, positive pole
        fp = Fdcp[kidx]
        if j_lookup[fp] >= 0:
            Tx[nnz] = -Ifp[kidx] * np.cos(Va[fp])
            Ti[nnz] = kidx
            Tj[nnz] = j_lookup[fp]
            nnz += 1

        # DC side -Udc * Ifp term, negative or return pole
        fn = Fdcn[kidx]
        if fn > -1:
            if j_lookup[fn] >= 0:
                Tx[nnz] = Ifp[kidx] * np.cos(Va[fn])
                Ti[nnz] = kidx
                Tj[nnz] = j_lookup[fn]
                nnz += 1

    return triplets_to_csc(nvsc, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLossvsc_dIfp_csc(nvsc: int, u_vsc_ifp: IntVec, Udc: Vec) -> CscTuple:
    """
    d/dIfp block of the VSC loss equation: loss = PLoss_IEC - Pt - Udc * Ifp,
    hence d(loss_k)/dIfp_k = -Udc_k.
    :param nvsc: number of VSCs (rows)
    :param u_vsc_ifp: VSC indices whose Ifp is an unknown (column space)
    :param Udc: signed pole-to-return DC voltage per VSC (V difference)
    :return: CscTuple block
    """
    n_cols = len(u_vsc_ifp)
    Tx = np.empty(n_cols, dtype=np.float64)
    Ti = np.empty(n_cols, dtype=np.int32)
    Tj = np.empty(n_cols, dtype=np.int32)
    nnz = 0
    for c in range(n_cols):
        k = u_vsc_ifp[c]
        Tx[nnz] = -Udc[k]
        Ti[nnz] = k
        Tj[nnz] = c
        nnz += 1
    return triplets_to_csc(nvsc, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dUdcIfp_dVm_csc(n_eq: int, nbus: int, i_u_vm: IntVec, k_sel: IntVec, factor: Vec,
                    Va: Vec, Fdcp: IntVec, Fdcn: IntVec) -> CscTuple:
    """
    d/dVm block of the equations of the shape Udc * Ifp - g(Udc) = 0 
    with Udc = Vm[Fdcp] * cos(Va[Fdcp]) - Vm[Fdcn] * cos(Va[Fdcn]), i.e. V diff
    The whole voltage sensitivity collapses to a per-equation factor:
        d/dVm[Fdcp] = +factor * cos(Va[Fdcp])
        d/dVm[Fdcn] = -factor * cos(Va[Fdcn])
    where factor = Ifp for fixed Pdc
          factor = Ifp - s * dg/du for the droop
    (s is the pole polarity sign of the measured droop voltage)
    :param n_eq: number of equations
    :param nbus: number of buses
    :param i_u_vm: unknown Vm bus indices
    :param k_sel: VSC index of each equation
    :param factor: voltage sensitivity factor per equation
    :param Va: voltage angles (0 or pi at DC buses)
    :param Fdcp: VSC positive pole bus indices
    :param Fdcn: VSC negative pole bus indices (-1 if not present)
    :return: CscTuple block
    """
    j_lookup = make_lookup(nbus, i_u_vm)
    max_nnz = 2 * n_eq
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0
    for i in range(n_eq):
        k = k_sel[i]
        fp = Fdcp[k]
        if j_lookup[fp] >= 0:
            Tx[nnz] = factor[i] * np.cos(Va[fp])
            Ti[nnz] = i
            Tj[nnz] = j_lookup[fp]
            nnz += 1
        fn = Fdcn[k]
        if fn > -1:
            if j_lookup[fn] >= 0:
                Tx[nnz] = -factor[i] * np.cos(Va[fn])
                Ti[nnz] = i
                Tj[nnz] = j_lookup[fn]
                nnz += 1
    return triplets_to_csc(n_eq, len(i_u_vm), Ti, Tj, Tx, nnz)


@njit(cache=True)
def dUdcIfp_dIfp_csc(n_eq: int, nvsc: int, k_sel: IntVec, u_vsc_ifp: IntVec, Udc: Vec) -> CscTuple:
    """
    d/dIfp block of the equations of the shape Udc * Ifp - g(Udc) = 0
        d/dIfp = Udc for the equation's own converter, zero elsewhere.
    :param n_eq: number of equations
    :param nvsc: total number of VSCs
    :param k_sel: VSC index of each equation
    :param u_vsc_ifp: VSC indices whose Ifp is an unknown
    :param Udc: signed pole-to-return DC voltage per VSC
    :return: CscTuple block
    """
    col_lookup = make_lookup(nvsc, u_vsc_ifp)
    Tx = np.empty(n_eq, dtype=np.float64)
    Ti = np.empty(n_eq, dtype=np.int32)
    Tj = np.empty(n_eq, dtype=np.int32)
    nnz = 0
    for i in range(n_eq):
        k = k_sel[i]
        c = col_lookup[k]
        if c >= 0:
            Tx[nnz] = Udc[k]
            Ti[nnz] = i
            Tj[nnz] = c
            nnz += 1
    return triplets_to_csc(n_eq, len(u_vsc_ifp), Ti, Tj, Tx, nnz)


@njit(cache=True)
def dIdc_dVm_csc(nbus: int, i_u_vm: IntVec, dc_rows: IntVec,
                 Yp: IntVec, Yi: IntVec, Yx: CxVec,
                 Va: Vec, Vdc: Vec, S0r: Vec, Y0r: Vec) -> CscTuple:
    """
    d/dVm block of the DC bus current balance:
        r_i = Re(Ybus @ V)_i + Iconv_i - (Re(S0_i) / Vdc_i + Re(I0_i) + Vdc_i * Re(Y0_i))
    with Vdc = Vm * cos(Va), that is, DC voltage with signs. The entries are:
        dr_i/dVm_j = Re(Y_ij) * cos(Va_j)                              (network term)
        dr_i/dVm_i += (Re(S0_i) / Vdc_i^2 - Re(Y0_i)) * cos(Va_i)     (injection term)
    :param nbus: number of buses
    :param i_u_vm: unknown Vm bus indices
    :param dc_rows: non-grounded DC bus indices
    :param Yp: Ybus CscTuple column pointers
    :param Yi: Ybus CscTuple row indices
    :param Yx: Ybus CscTuple values
    :param Va: voltage angles (0 or pi at DC buses)
    :param Vdc: signed DC voltage per bus (Vm * cos(Va))
    :param S0r: real part of the base power injections per bus [pu]
    :param Y0r: real part of the base admittance injections per bus [pu]
    :return: CscTuple block
    """
    row_lookup = make_lookup(nbus, dc_rows)
    n_rows = len(dc_rows)
    n_cols = len(i_u_vm)

    # count worst-case entries: the Ybus columns of the unknown buses plus one diagonal
    max_nnz = 0
    for c in range(n_cols):
        j = i_u_vm[c]
        max_nnz += (Yp[j + 1] - Yp[j]) + 1

    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0

    for c in range(n_cols):
        j = i_u_vm[c]
        cos_j = np.cos(Va[j])
        found_diag = False
        for p in range(Yp[j], Yp[j + 1]):
            i = Yi[p]
            r = row_lookup[i]
            if r >= 0:
                val = Yx[p].real * cos_j
                if i == j:
                    # add the load/generation injection sensitivity on the diagonal
                    val += (S0r[i] / (Vdc[i] * Vdc[i]) - Y0r[i]) * cos_j
                    found_diag = True
                Tx[nnz] = val
                Ti[nnz] = r
                Tj[nnz] = c
                nnz += 1
            else:
                pass
        if not found_diag:
            # the bus has no structural Ybus diagonal but may still carry an injection
            r = row_lookup[j]
            if r >= 0:
                Tx[nnz] = (S0r[j] / (Vdc[j] * Vdc[j]) - Y0r[j]) * cos_j
                Ti[nnz] = r
                Tj[nnz] = c
                nnz += 1
            else:
                pass
        else:
            pass

    return triplets_to_csc(n_rows, n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dIdc_dIfp_csc(nbus: int, dc_rows: IntVec, u_vsc_ifp: IntVec, Fdcp: IntVec, Fdcn: IntVec) -> CscTuple:
    """
    d/dIfp block of the DC bus current balance. Each converter injects +Ifp at its
    positive pole bus and -Ifp at its return/negative pole bus so:
        dr[Fdcp]/dIfp = +1 and dr[Fdcn]/dIfp = -1
    :param nbus: number of buses
    :param dc_rows: non-grounded DC bus indices
    :param u_vsc_ifp: VSC indices whose Ifp is an unknown
    :param Fdcp: VSC positive pole bus indices
    :param Fdcn: VSC negative pole bus indices (-1 if not present)
    :return: CscTuple block
    """
    row_lookup = make_lookup(nbus, dc_rows)
    n_cols = len(u_vsc_ifp)
    max_nnz = 2 * n_cols
    Tx = np.empty(max_nnz, dtype=np.float64)
    Ti = np.empty(max_nnz, dtype=np.int32)
    Tj = np.empty(max_nnz, dtype=np.int32)
    nnz = 0
    for c in range(n_cols):
        k = u_vsc_ifp[c]
        rp = row_lookup[Fdcp[k]]
        if rp >= 0:
            Tx[nnz] = 1.0
            Ti[nnz] = rp
            Tj[nnz] = c
            nnz += 1
        fn = Fdcn[k]
        if fn > -1:
            rn = row_lookup[fn]
            if rn >= 0:
                Tx[nnz] = -1.0
                Ti[nnz] = rn
                Tj[nnz] = c
                nnz += 1
    return triplets_to_csc(len(dc_rows), n_cols, Ti, Tj, Tx, nnz)


@njit(cache=True)
def dLcc_dVm_csc(indices: IntVec, positive_bus: IntVec, negative_bus: IntVec, ac_bus: IntVec,
                 voltage_base: Vec, modes: IntVec, poles: IntVec, ratios: Vec,
                 taps: Vec, reactance: Vec, bridges: Vec, sbase: float, vm: Vec, va: Vec,
                 current: Vec, alpha: Vec, overlap: Vec, vm_lookup: IntVec, ncols: int,
                 control_rows: IntVec, control_source: IntVec, control_type: IntVec, voltage_code: int) -> CscTuple:
    """CscTuple partial of the four LCC residual groups with respect to bus Vm.

    Rows are bridge, overlap, reactive and control, each in station order;
    columns are the precomputed Newton Vm columns. Fixed voltages are omitted.
    A transferred margin row uses its selected rectifier's DC terminals.

    The bridge row has derivatives at the AC, positive DC and optional return
    buses.  The overlap and reactive rows depend on AC voltage only.  Voltage
    and power controls add DC-terminal derivatives; current and angle controls
    do not.  DC phases are fixed, so each DC derivative includes cos(Va).

    Here d = mode * pole, U = Vm[ac] * Vbase[ac] * ratio / tap,
    I = -d * Ifp * Sbase / Vbase[positive], and Vd is the signed DC
    positive-to-return voltage.  The four residuals are, respectively::

        (d*Vd - N*(3*sqrt(2)/pi*U*cos(alpha) - (3*X/pi + 2*R)*I)) / Vbase
        cos(alpha) - cos(alpha + mu) - sqrt(2)*X*I/U
        Qt - 3*N*U**2*(2*mu + sin(2*alpha) - sin(2*(alpha+mu))) / (4*pi*X*Sbase)
        selected voltage, current, power, firing or extinction control

    ``indices`` selects active stations, whereas the terminal and equipment
    arrays are indexed by converter. ``vm_lookup`` maps a bus to its column in
    the Vm block; -1 means the voltage is fixed and has no Newton column.
    The return bus may be -1.  ``control_rows`` selects only voltage and
    power equations; ``control_source`` and ``control_type`` describe the
    local or transferred source already selected by the formulation.

    :return: Four residual groups by unknown voltage magnitude, in CscTuple form.
    """
    # Each station contributes at most 3 bridge, 1 overlap, 1 reactive and
    # 2 control voltage derivatives; allocate once for this upper bound.
    count: int = len(indices)
    capacity: int = 7 * count
    rows: IntVec = np.empty(capacity, dtype=np.int32)
    cols: IntVec = np.empty(capacity, dtype=np.int32)
    values: Vec = np.empty(capacity, dtype=np.float64)
    nnz: int = 0
    # Iterate by residual group so row indices are ordered within each column.
    for group in range(4):
        group_count: int = len(control_rows) if group == 3 else count
        for position in range(group_count):
            station: int = control_rows[position] if group == 3 else position
            # Convert the current Newton state to physical valve quantities.
            # Modes and poles jointly determine the valve-current direction.
            k: int = indices[station]
            p: int = positive_bus[k]
            n: int = negative_bus[k]
            ac: int = ac_bus[k]
            base: float = voltage_base[p]
            direction: int = modes[k] * poles[k]
            ac_factor: float = voltage_base[ac] * ratios[k] / taps[k]
            valve_voltage: float = vm[ac] * ac_factor
            valve_current: float = -direction * current[k] * sbase / base
            if group == 0:
                # Differentiate bridge voltage with respect to AC Vm and the
                # signed DC voltage Vd = Vp*cos(Vap)*Vbp - Vn*cos(Van)*Vbn.
                if vm_lookup[ac] >= 0:
                    rows[nnz], cols[nnz] = station, vm_lookup[ac]
                    values[nnz] = -bridges[k] * 3.0 * np.sqrt(2.0) / np.pi * np.cos(alpha[station]) * ac_factor / base
                    nnz += 1
                else:
                    pass
                if vm_lookup[p] >= 0:
                    rows[nnz], cols[nnz], values[nnz] = station, vm_lookup[p], direction * np.cos(va[p])
                    nnz += 1
                else:
                    pass
                if n >= 0 and vm_lookup[n] >= 0:
                    rows[nnz], cols[nnz] = station, vm_lookup[n]
                    values[nnz] = -direction * voltage_base[n] * np.cos(va[n]) / base
                    nnz += 1
                else:
                    pass
            elif group == 1:
                # Only the 1/U term in the overlap equation depends on Vm[ac].
                if vm_lookup[ac] >= 0:
                    rows[nnz], cols[nnz] = count + station, vm_lookup[ac]
                    values[nnz] = np.sqrt(2.0) * reactance[k] * valve_current * ac_factor / valve_voltage ** 2
                    nnz += 1
                else:
                    pass
            elif group == 2:
                # Reactive consumption is proportional to U**2, hence the
                # derivative contains 2*U*dU/dVm and the same angle factor.
                if vm_lookup[ac] >= 0:
                    a: float = alpha[station]
                    mu: float = overlap[station]
                    angle_term: float = 2.0 * mu + np.sin(2.0 * a) - np.sin(2.0 * (a + mu))
                    rows[nnz], cols[nnz] = 2 * count + station, vm_lookup[ac]
                    values[nnz] = -3.0 * bridges[k] * valve_voltage * angle_term * ac_factor / (2.0 * np.pi * reactance[k] * sbase)
                    nnz += 1
                else:
                    pass
            else:
                # Voltage and power controls depend on DC-terminal Vm.  For
                # transferred margin control use the source converter's buses,
                # base and current, rather than the controlled inverter's.
                source: int = control_source[station]
                control: int = control_type[station]
                sp: int = positive_bus[source]
                sn: int = negative_bus[source]
                source_base: float = voltage_base[sp]
                source_direction: int = modes[source] * poles[source]
                source_current: float = -source_direction * current[source] * sbase / source_base
                scale: float = 1.0 / source_base if control == voltage_code else source_direction * source_current / sbase
                if vm_lookup[sp] >= 0:
                    rows[nnz], cols[nnz] = 3 * count + station, vm_lookup[sp]
                    values[nnz] = scale * source_base * np.cos(va[sp])
                    nnz += 1
                else:
                    pass
                if sn >= 0 and vm_lookup[sn] >= 0:
                    rows[nnz], cols[nnz] = 3 * count + station, vm_lookup[sn]
                    values[nnz] = -scale * voltage_base[sn] * np.cos(va[sn])
                    nnz += 1
                else:
                    pass
    # Rows were emitted group-by-group and station-by-station; conversion to
    # CscTuple retains their row order inside each column, including shared buses.
    return triplets_to_csc(4 * count, ncols, rows, cols, values, nnz)


@njit(cache=True)
def dLcc_dIfp_csc(indices: IntVec, positive_bus: IntVec, negative_bus: IntVec, ac_bus: IntVec,
                  voltage_base: Vec, modes: IntVec, poles: IntVec, ratios: Vec,
                  taps: Vec, reactance: Vec, resistance: Vec, bridges: Vec, sbase: float, vm: Vec,
                  va: Vec, current_lookup: IntVec, ncols: int, control_rows: IntVec,
                  control_source: IntVec, control_type: IntVec, current_code: int) -> CscTuple:
    """CscTuple partial of the LCC residual groups with respect to converter current.

    The bridge and overlap rows use their own station current.  A current or
    power control row uses its own current, or the selected remote rectifier's
    current when a margin constraint has been transferred to the inverter.
    The reactive row has no direct current derivative.

    Ifp is per unit on Sbase / Vbase[positive], while the valve current is
    I = -(mode * pole) * Ifp * Sbase / Vbase[positive].  The derivative of
    that conversion supplies both the sign and the base factors below.
    ``current_lookup`` contains local Newton columns, with -1 for fixed
    currents.  ``control_rows``, ``control_source`` and ``control_type``
    identify the active local or transferred current and power equations.

    :return: Four residual groups by unknown converter current, in CscTuple form.
    """
    # At most one current derivative per station for each of the bridge,
    # overlap and control rows.  The reactive row has no direct derivative.
    count: int = len(indices)
    rows: IntVec = np.empty(3 * count, dtype=np.int32)
    cols: IntVec = np.empty(3 * count, dtype=np.int32)
    values: Vec = np.empty(3 * count, dtype=np.float64)
    nnz: int = 0
    # Emit whole row groups in order, so CscTuple column entries remain row sorted.
    for group in range(3):
        group_count: int = len(control_rows) if group == 2 else count
        for position in range(group_count):
            station: int = control_rows[position] if group == 2 else position
            k: int = indices[station]
            source: int = control_source[station] if group == 2 else k
            control: int = control_type[station]
            col: int = current_lookup[source]
            if col >= 0:
                p: int = positive_bus[source]
                base: float = voltage_base[p]
                direction: int = modes[source] * poles[source]
                if group == 0:
                    # Bridge voltage contains N*(3*X/pi + 2*R)*I/Vbase.
                    rows[nnz], cols[nnz] = station, col
                    values[nnz] = -direction * bridges[k] * (3.0 / np.pi * reactance[k] + 2.0 * resistance[k]) * sbase / base ** 2
                    nnz += 1
                elif group == 1:
                    # Overlap contains -sqrt(2)*X*I/U; U is held fixed here.
                    ac: int = ac_bus[k]
                    valve_voltage: float = vm[ac] * voltage_base[ac] * ratios[k] / taps[k]
                    rows[nnz], cols[nnz] = count + station, col
                    values[nnz] = np.sqrt(2.0) * reactance[k] * direction * sbase / (base * valve_voltage)
                    nnz += 1
                else:
                    # Current control is I/(Sbase/Vbase); power control is
                    # direction*Vd*I/Sbase.  Use the source's signed Vd and
                    # base because its return may differ from the inverter's.
                    voltage: float = vm[p] * np.cos(va[p]) * base
                    n: int = negative_bus[source]
                    if n >= 0:
                        voltage -= vm[n] * np.cos(va[n]) * voltage_base[n]
                    else:
                        pass
                    rows[nnz], cols[nnz] = 3 * count + station, col
                    values[nnz] = -direction if control == current_code else -voltage / base
                    nnz += 1
            else:
                pass
    # Compress the indexed entries directly into the requested CscTuple block.
    return triplets_to_csc(4 * count, ncols, rows, cols, values, nnz)


@njit(cache=True)
def dLcc_dQt_csc(indices: IntVec, reactive_lookup: IntVec, ncols: int) -> CscTuple:
    """CscTuple partial of LCC reactive residuals with respect to AC reactive power.

    The reactive equation contains Qt with coefficient one; the other three
    equation groups do not depend directly on Qt.

    ``reactive_lookup`` maps converter indices to Qt columns; -1 omits a
    fixed Qt.  Each active LCC has at most one entry in its own Qt column.

    :return: Four residual groups by unknown converter Qt, in CscTuple form.
    """
    count: int = len(indices)
    _, _, res_indices, res_indptr, res_data = csc_empty(4 * count, ncols, count, False)
    # Invert the precomputed converter-to-column lookup so the sparse matrix
    # can be filled one complete column at a time without a triplet buffer.
    station_by_column: IntVec = np.full(ncols, -1, dtype=np.int32)
    for station in range(count):
        col: int = reactive_lookup[indices[station]]
        if col >= 0:
            station_by_column[col] = station
        else:
            pass

    # Reactive rows start after the bridge and overlap groups, at 2*count.
    nnz: int = 0
    for col in range(ncols):
        res_indptr[col] = nnz
        station: int = station_by_column[col]
        if station >= 0:
            res_indices[nnz] = 2 * count + station
            res_data[nnz] = 1.0
            nnz += 1
        else:
            pass
    res_indptr[ncols] = nnz
    return csc_resize((4 * count, ncols, res_indices, res_indptr, res_data), nnz)


@njit(cache=True)
def dLcc_dAlpha_csc(indices: IntVec, ac_bus: IntVec, positive_bus: IntVec, voltage_base: Vec,
                    ratios: Vec, taps: Vec, reactance: Vec, bridges: Vec,
                    sbase: float, vm: Vec, alpha: Vec, overlap: Vec, control_sign: Vec) -> CscTuple:
    """CscTuple partial of the LCC residual groups with respect to firing angle.

    Each column belongs to one station, so its bridge, overlap, reactive and
    optional local angle-control entries are written directly in row order.
    A transferred margin control depends on the remote current or power, not
    on the local firing angle.

    For each station, U is the physical RMS valve voltage, N is its number
    of six-pulse bridges, and X is its per-bridge commutation reactance.  The
    firing-angle unknown is in radians.  The control row contributes +1 for
    firing control and -1 for extinction control gamma = pi - alpha - mu.

    :return: Four residual groups by LCC firing angle, in CscTuple form.
    """
    # There are at most four entries per angle column.  Column j belongs to
    # station j; rows are placed in the same order as the residual groups.
    count: int = len(indices)
    _, _, res_indices, res_indptr, res_data = csc_empty(4 * count, count, 4 * count, False)
    nnz: int = 0
    for station in range(count):
        res_indptr[station] = nnz
        k: int = indices[station]
        ac: int = ac_bus[k]
        valve_voltage: float = vm[ac] * voltage_base[ac] * ratios[k] / taps[k]
        a: float = alpha[station]
        mu: float = overlap[station]
        # Bridge row: derivative of -N*3*sqrt(2)/pi*U*cos(alpha)/Vbase.
        res_indices[nnz] = station
        res_data[nnz] = (bridges[k] * 3.0 * np.sqrt(2.0) / np.pi * valve_voltage * np.sin(a)
                         / voltage_base[positive_bus[k]])
        nnz += 1
        # Overlap row: d[cos(alpha) - cos(alpha + mu)] / d(alpha).
        res_indices[nnz], res_data[nnz] = count + station, -np.sin(a) + np.sin(a + mu)
        nnz += 1
        # Reactive row: differentiate the two sine terms in the bridge's Q.
        res_indices[nnz] = 2 * count + station
        res_data[nnz] = (-3.0 * bridges[k] * valve_voltage ** 2
                         * (np.cos(2.0 * a) - np.cos(2.0 * (a + mu)))
                         / (2.0 * np.pi * reactance[k] * sbase))
        nnz += 1
        # Only a local angle control depends directly on this station's alpha.
        if control_sign[station] != 0.0:
            res_indices[nnz] = 3 * count + station
            res_data[nnz] = control_sign[station]
            nnz += 1
        else:
            pass
    res_indptr[count] = nnz
    return csc_resize((4 * count, count, res_indices, res_indptr, res_data), nnz)


@njit(cache=True)
def dLcc_dOverlap_csc(indices: IntVec, ac_bus: IntVec, voltage_base: Vec,
                      ratios: Vec, taps: Vec, reactance: Vec, bridges: Vec, sbase: float,
                      vm: Vec, alpha: Vec, overlap: Vec, control_sign: Vec) -> CscTuple:
    """CscTuple partial of the LCC residual groups with respect to overlap angle.

    Each station contributes its overlap and reactive derivatives, plus -1
    for a local extinction-angle control.  Bridge voltage does not directly
    depend on overlap in this formulation.

    ``overlap`` is mu in radians.  The extinction angle is gamma = pi -
    alpha - mu, so its local control row has derivative -1 with respect to
    mu.  A transferred margin row has no local overlap derivative.

    :return: Four residual groups by LCC overlap angle, in CscTuple form.
    """
    # Each column belongs to one station and has at most three entries:
    # overlap equation, reactive equation and optional extinction control.
    count: int = len(indices)
    _, _, res_indices, res_indptr, res_data = csc_empty(4 * count, count, 3 * count, False)
    nnz: int = 0
    for station in range(count):
        res_indptr[station] = nnz
        k: int = indices[station]
        ac: int = ac_bus[k]
        valve_voltage: float = vm[ac] * voltage_base[ac] * ratios[k] / taps[k]
        angle: float = alpha[station] + overlap[station]
        # Overlap row: d[-cos(alpha + mu)] / d(mu) = sin(alpha + mu).
        res_indices[nnz], res_data[nnz] = count + station, np.sin(angle)
        nnz += 1
        # Reactive row: d[2*mu - sin(2*(alpha+mu))]/d(mu).
        res_indices[nnz] = 2 * count + station
        res_data[nnz] = -3.0 * bridges[k] * valve_voltage ** 2 * (1.0 - np.cos(2.0 * angle)) / (2.0 * np.pi * reactance[k] * sbase)
        nnz += 1
        # Extinction control is the only local control with a mu derivative.
        if control_sign[station] < 0.0:
            res_indices[nnz], res_data[nnz] = 3 * count + station, -1.0
            nnz += 1
        else:
            pass
    res_indptr[count] = nnz
    return csc_resize((4 * count, count, res_indices, res_indptr, res_data), nnz)
