# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
import timeit
from typing import List, Tuple, Union
import numpy as np

# old: from scipy import sparse as sp
# old: from scipy.sparse import csc_matrix as csc
# old: from scipy.sparse import lil_matrix
# old: from VeraGridEngine.Utils.Sparse.csc import diags
from VeraGridEngine.Utils.Sparse.csc2 import CooAccumulator
from VeraGridEngine.Utils.Sparse.csc_numba import (
    Csc,
    as_csc,
    csc_zeros,
    csc_diags_numba,
    csc_hstack_numba,
    csc_vstack_numba,
)

from VeraGridEngine.basic_structures import Vec, CxVec, IntVec
from VeraGridEngine.enumerations import AcOpfMode


def x2var(x: Vec,
          nVa: int,
          nVm: int,
          nPg: int,
          nQg: int,
          npq: int,
          M: int,
          ntapm: int,
          ntapt: int,
          ndc: int,
          nslcap: int,
          acopf_mode: AcOpfMode) -> Tuple[Vec, Vec, Vec, Vec, Vec, Vec, Vec, Vec, Vec, Vec, Vec, Vec]:
    """
    Convert the x solution vector to its composing variables
    :param x: solution vector
    :param nVa: number of voltage angle vars
    :param nVm: number of voltage module vars
    :param nPg: number of generator active power vars
    :param nQg: number of generator reactive power vars
    :param npq: number of PQ buses
    :param M: number of monitored lines
    :param ntapm: number of module controlled transformers
    :param ntapt: number of phase controlled transformers
    :param ndc: number of dispatchable DC links
    :param nslcap:
    :param acopf_mode: AcOpfMode
    :return: Tuple of sliced variables
    """
    a = 0
    b = nVa

    Va = x[a: b]
    a = b
    b += nVm

    Vm = x[a: b]
    a = b
    b += nPg

    Pg = x[a: b]
    a = b
    b += nQg

    Qg = x[a: b]
    a = b

    if acopf_mode == AcOpfMode.ACOPFslacks:
        b += M

        sl_sf = x[a: b]
        a = b
        b += M

        sl_st = x[a: b]
        a = b
        b += npq

        sl_vmax = x[a: b]
        a = b
        b += npq

        sl_vmin = x[a: b]
        a = b
        b += nslcap

    else:
        b += nslcap
        # Create empty arrays for not used variables
        sl_sf = np.array([])
        sl_st = np.array([])
        sl_vmax = np.array([])
        sl_vmin = np.array([])

    slcap = x[a:b]
    a = b
    b += ntapm

    tapm = x[a: b]
    a = b
    b += ntapt

    tapt = x[a: b]
    a = b
    b += ndc

    Pfdc = x[a: b]

    return Va, Vm, Pg, Qg, sl_sf, sl_st, sl_vmax, sl_vmin, slcap, tapm, tapt, Pfdc


def var2x(Va: Vec,
          Vm: Vec,
          Pg: Vec,
          Qg: Vec,
          sl_sf: Vec,
          sl_st: Vec,
          sl_vmax: Vec,
          sl_vmin: Vec,
          slcap: Vec,
          tapm: Vec,
          tapt: Vec,
          Pfdc: Vec) -> Vec:
    """
    Compose the x vector from its components
    :param Va: Voltage angles
    :param Vm: Voltage modules
    :param Pg: Generator active powers
    :param Qg: Generator reactive powers
    :param sl_sf: Bound slacks for the 'from' power through a line
    :param sl_st: Bound slacks for the 'to' power through a line
    :param sl_vmax: Bound slacks for the maximum voltage of the buses
    :param sl_vmin: Bound slacks for the minimum voltage of the buses
    :param slcap:
    :param tapm: Tap modules
    :param tapt: Tap phases
    :param Pfdc: From power of the dispatchable DC links
    :return: The stacked state vector [Va, Vm, Pg, Qg, sl_sf, sl_st, sl_vmax, sl_vmin, tapm, tapt, Pfdc]
    """
    return np.r_[Va, Vm, Pg, Qg, sl_sf, sl_st, sl_vmax, sl_vmin, slcap, tapm, tapt, Pfdc]


def compute_branch_power_derivatives(all_tap_m: Vec,
                                     all_tap_tau: Vec,
                                     V: CxVec,
                                     k_m: Vec,
                                     k_tau: Vec,
                                     Cf: object,
                                     Ct: object,
                                     F: IntVec,
                                     T: IntVec,
                                     R: Vec,
                                     X: Vec) -> Tuple[Csc, Csc, Csc, Csc, Csc, Csc]:
    """
    Compute first derivatives of bus and branch powers with respect to tap modules and tap phases.

    :param all_tap_m: Vector with all the tap module, including the non-controlled ones
    :param all_tap_tau: Vector with all the tap phases, including the non-controlled ones
    :param V: Complex voltages
    :param k_m: List with the index of the module controlled transformers
    :param k_tau: List with the index of the phase controlled transformers
    :param Cf: From connectivity matrix
    :param Ct: To connectivity matrix
    :param F: Array of "from" buses of each branch
    :param T: Array of "to" buses of each branch
    :param R: Line resistances
    :param X: Line inductances
    :return: First power derivatives with respect to the tap variables
            [dSbusdm, dSfdm, dStdm, dSbusdt, dSfdtau, dStdtau]
    """
    Cf_csc: Csc = as_csc(Cf).astype_complex()
    Ct_csc: Csc = as_csc(Ct).astype_complex()
    ys = 1.0 / (R + 1.0j * X + 1e-20)

    nbr = len(all_tap_m)
    # old: dSfdm = lil_matrix((nbr, len(k_m)), dtype=complex)
    # old: dStdm = lil_matrix((nbr, len(k_m)), dtype=complex)
    # old: dSfdtau = lil_matrix((nbr, len(k_tau)), dtype=complex)
    # old: dStdtau = lil_matrix((nbr, len(k_tau)), dtype=complex)
    dSfdm_coo: CooAccumulator = CooAccumulator(nbr, len(k_m), dtype=np.complex128)
    dStdm_coo: CooAccumulator = CooAccumulator(nbr, len(k_m), dtype=np.complex128)
    dSfdtau_coo: CooAccumulator = CooAccumulator(nbr, len(k_tau), dtype=np.complex128)
    dStdtau_coo: CooAccumulator = CooAccumulator(nbr, len(k_tau), dtype=np.complex128)

    for k_pos, k in enumerate(k_m):
        Vf = V[F[k]]
        Vt = V[T[k]]
        mp = all_tap_m[k]
        tau = all_tap_tau[k]
        yk = ys[k]
        mp2 = np.power(mp, 2)

        # First derivatives with respect to the tap module.
        # Each branch is computed individually and stored
        dSfdm_coo.add(k, k_pos, Vf * ((-2 * np.conj(yk * Vf) / np.power(mp, 3)) + np.conj(yk * Vt) / (mp2 * np.exp(1j * tau))))
        dStdm_coo.add(k, k_pos, Vt * (np.conj(yk * Vf) / (mp2 * np.exp(-1j * tau))))

    for k_pos, k in enumerate(k_tau):
        Vf = V[F[k]]
        Vt = V[T[k]]
        mp = all_tap_m[k]
        tau = all_tap_tau[k]
        yk = ys[k]

        # First derivatives with respect to the tap phase.
        # Each branch is computed individually and stored
        dSfdtau_coo.add(k, k_pos, Vf * 1j * np.conj(yk * Vt) / (mp * np.exp(1j * tau)))
        dStdtau_coo.add(k, k_pos, Vt * -1j * np.conj(yk * Vf) / (mp * np.exp(-1j * tau)))

    dSfdm: Csc = dSfdm_coo.to_csc()
    dStdm: Csc = dStdm_coo.to_csc()
    dSfdtau: Csc = dSfdtau_coo.to_csc()
    dStdtau: Csc = dStdtau_coo.to_csc()

    # Bus power injection is computed using the 'from' and 'to' powers and their connectivity matrices
    # old: dSbusdm = Cf.T @ dSfdm + Ct.T @ dStdm
    # old: dSbusdt = Cf.T @ dSfdtau + Ct.T @ dStdtau
    dSbusdm: Csc = Cf_csc.T @ dSfdm + Ct_csc.T @ dStdm
    dSbusdt: Csc = Cf_csc.T @ dSfdtau + Ct_csc.T @ dStdtau

    return dSbusdm, dSfdm, dStdm, dSbusdt, dSfdtau, dStdtau


def compute_branch_power_second_derivatives(all_tap_m: Vec,
                                            all_tap_tau: Vec,
                                            vm: Vec,
                                            va: Vec,
                                            k_m: IntVec,
                                            k_tau: IntVec,
                                            mon_idx: IntVec,
                                            R: Vec,
                                            X: Vec,
                                            F: IntVec,
                                            T: IntVec,
                                            lam: Vec,
                                            mu: Vec,
                                            Sf: CxVec,
                                            St: CxVec) -> Tuple[
    Csc, Csc, Csc,
    Csc, Csc, Csc,
    Csc, Csc, Csc,
    Csc, Csc, Csc,
    Csc, Csc, Csc,
    Csc, Csc, Csc,
    Csc, Csc, Csc]:
    """
    :param all_tap_m: Vector with all the tap module, including the non-controlled ones
    :param all_tap_tau: Vector with all the tap phase, including the non-controlled ones
    :param vm: Voltage modules
    :param va: Voltage angles
    :param k_m: List with the index of the module controlled transformers
    :param k_tau: List with the index of the phase controlled transformers
    :param mon_idx: List with the index of the monitored lines
    :param R: Line resistances
    :param X: Line inductances
    :param F: Indexes of the 'from' buses
    :param T: Indexes of the 'to' buses
    :param lam: Lambda multiplier
    :param mu: Mu multiplier
    :param Sf: From powers
    :param St: To powers
    :return: Power second derivatives with respect to tap variables
    """
    ys = 1.0 / (R + 1.0j * X + 1e-20)
    V = vm * np.exp(1j * va)

    N = len(vm)
    M = len(mon_idx)
    ntapm = len(k_m)
    ntapt = len(k_tau)

    # old: dSbusdmdm = lil_matrix((ntapm, ntapm)) ... (21 lil_matrix accumulators)
    dSbusdmdm_c: CooAccumulator = CooAccumulator(ntapm, ntapm, dtype=np.float64)
    dSfdmdm_c: CooAccumulator = CooAccumulator(ntapm, ntapm, dtype=np.complex128)
    dStdmdm_c: CooAccumulator = CooAccumulator(ntapm, ntapm, dtype=np.complex128)

    dSbusdmdva_c: CooAccumulator = CooAccumulator(N, ntapm, dtype=np.float64)
    dSfdmdva_c: CooAccumulator = CooAccumulator(N, ntapm, dtype=np.complex128)
    dStdmdva_c: CooAccumulator = CooAccumulator(N, ntapm, dtype=np.complex128)

    dSbusdmdvm_c: CooAccumulator = CooAccumulator(N, ntapm, dtype=np.float64)
    dSfdmdvm_c: CooAccumulator = CooAccumulator(N, ntapm, dtype=np.complex128)
    dStdmdvm_c: CooAccumulator = CooAccumulator(N, ntapm, dtype=np.complex128)

    dSbusdtdt_c: CooAccumulator = CooAccumulator(ntapt, ntapt, dtype=np.float64)
    dSfdtdt_c: CooAccumulator = CooAccumulator(ntapt, ntapt, dtype=np.complex128)
    dStdtdt_c: CooAccumulator = CooAccumulator(ntapt, ntapt, dtype=np.complex128)

    dSbusdtdva_c: CooAccumulator = CooAccumulator(N, ntapt, dtype=np.float64)
    dSfdtdva_c: CooAccumulator = CooAccumulator(N, ntapt, dtype=np.complex128)
    dStdtdva_c: CooAccumulator = CooAccumulator(N, ntapt, dtype=np.complex128)

    dSbusdtdvm_c: CooAccumulator = CooAccumulator(N, ntapt, dtype=np.float64)
    dSfdtdvm_c: CooAccumulator = CooAccumulator(N, ntapt, dtype=np.complex128)
    dStdtdvm_c: CooAccumulator = CooAccumulator(N, ntapt, dtype=np.complex128)

    dSbusdmdt_c: CooAccumulator = CooAccumulator(ntapt, ntapm, dtype=np.float64)
    dSfdmdt_c: CooAccumulator = CooAccumulator(ntapt, ntapm, dtype=np.complex128)
    dStdmdt_c: CooAccumulator = CooAccumulator(ntapt, ntapm, dtype=np.complex128)

    for k_pos, k in enumerate(k_m):
        f = F[k]
        t = T[k]
        Vf = V[f]
        Vt = V[t]
        mp = all_tap_m[k]
        tau = all_tap_tau[k]
        yk = ys[k]
        tap_unit = np.exp(1j * tau)
        tap_unit_c = np.exp(-1j * tau)

        # For each line with a module controlled transformer, compute its second derivatives w.r.t. the tap module and
        # the rest of the variables.
        mp2 = mp * mp
        mp3 = mp2 * mp
        mp4 = mp3 * mp
        dSfdmdm_ = Vf * ((6 * np.conj(yk * Vf) / mp4) - 2 * np.conj(yk * Vt) / (mp3 * tap_unit))
        dStdmdm_ = - Vt * 2 * np.conj(yk * Vf) / (mp3 * tap_unit_c)

        dSfdmdva_f = Vf * 1j * np.conj(yk * Vt) / (mp2 * tap_unit)
        dSfdmdva_t = - Vf * 1j * np.conj(yk * Vt) / (mp2 * tap_unit)

        dStdmdva_f = - Vt * 1j * np.conj(yk * Vf) / (mp2 * tap_unit_c)
        dStdmdva_t = Vt * 1j * np.conj(yk * Vf) / (mp2 * tap_unit_c)

        dSfdmdvm_f = Vf * (1 / vm[f]) * ((-4 * np.conj(yk * Vf) / mp3) + np.conj(yk * Vt) / (mp2 * tap_unit))
        dSfdmdvm_t = Vf * (1 / vm[t]) * np.conj(yk * Vt) / (mp2 * tap_unit)

        dStdmdvm_f = Vt * (1 / vm[f]) * np.conj(yk * Vf) / (mp2 * tap_unit_c)
        dStdmdvm_t = Vt * (1 / vm[t]) * np.conj(yk * Vf) / (mp2 * tap_unit_c)

        lin = np.where(k_tau == k)[0]  # TODO: should pass along the control type and check that instead

        if len(lin) != 0:
            k_pos = lin[0]
            # If the trafo is controlled for both module and phase, compute these derivatives. Otherwise, they are 0
            dSfdmdt_ = - Vf * 1j * (np.conj(yk * Vt) / (mp2 * tap_unit))
            dStdmdt_ = Vt * 1j * (np.conj(yk * Vf) / (mp2 * tap_unit_c))

            dSbusdmdt_c.add(k_pos, k_pos, (dSfdmdt_ * lam[f]).real + (dSfdmdt_ * lam[f + N]).imag
                                           + (dStdmdt_ * lam[t]).real + (dStdmdt_ * lam[t + N]).imag)
            if k in mon_idx:
                # This is only included if the branch is monitored.
                li = int(np.where(mon_idx == k)[0][0])  # TODO: Why is this here?
                dSfdmdt_c.add(k_pos, k_pos, dSfdmdt_ * Sf[li].conj() * mu[li])
                dStdmdt_c.add(k_pos, k_pos, dStdmdt_ * St[li].conj() * mu[li + M])

        # Compute the hessian terms merging Sf and St into Sbus
        dSbusdmdm_c.add(k_pos, k_pos, (dSfdmdm_ * lam[f]).real + (dSfdmdm_ * lam[f + N]).imag
                                       + (dStdmdm_ * lam[t]).real + (dStdmdm_ * lam[t + N]).imag)
        dSbusdmdva_c.add(f, k_pos, (dSfdmdva_f * lam[f]).real + (dSfdmdva_f * lam[f + N]).imag
                                    + (dStdmdva_f * lam[t]).real + (dStdmdva_f * lam[t + N]).imag)
        dSbusdmdva_c.add(t, k_pos, (dSfdmdva_t * lam[f]).real + (dSfdmdva_t * lam[f + N]).imag
                                    + (dStdmdva_t * lam[t]).real + (dStdmdva_t * lam[t + N]).imag)
        dSbusdmdvm_c.add(f, k_pos, (dSfdmdvm_f * lam[f]).real + (dSfdmdvm_f * lam[f + N]).imag
                                    + (dStdmdvm_f * lam[t]).real + (dStdmdvm_f * lam[t + N]).imag)
        dSbusdmdvm_c.add(t, k_pos, (dSfdmdvm_t * lam[f]).real + (dSfdmdvm_t * lam[f + N]).imag
                                    + (dStdmdvm_t * lam[t]).real + (dStdmdvm_t * lam[t + N]).imag)

        if k in mon_idx:
            # Hessian terms, only for monitored lines
            li = int(np.where(mon_idx == k)[0][0])  # TODO: Why is this here?
            dSfdmdm_c.add(k_pos, k_pos, dSfdmdm_ * Sf[li].conj() * mu[li])
            dStdmdm_c.add(k_pos, k_pos, dStdmdm_ * St[li].conj() * mu[li + M])
            dSfdmdva_c.add(f, k_pos, dSfdmdva_f * Sf[li].conj() * mu[li])
            dStdmdva_c.add(f, k_pos, dStdmdva_f * St[li].conj() * mu[li + M])
            dSfdmdva_c.add(t, k_pos, dSfdmdva_t * Sf[li].conj() * mu[li])
            dStdmdva_c.add(t, k_pos, dStdmdva_t * St[li].conj() * mu[li + M])
            dSfdmdvm_c.add(f, k_pos, dSfdmdvm_f * Sf[li].conj() * mu[li])
            dStdmdvm_c.add(f, k_pos, dStdmdvm_f * St[li].conj() * mu[li + M])
            dSfdmdvm_c.add(t, k_pos, dSfdmdvm_t * Sf[li].conj() * mu[li])
            dStdmdvm_c.add(t, k_pos, dStdmdvm_t * St[li].conj() * mu[li + M])

    for k_pos, k in enumerate(k_tau):
        f = F[k]
        t = T[k]
        Vf = V[f]
        Vt = V[t]
        Vmf = abs(Vf)
        Vmt = abs(Vt)
        mp = all_tap_m[k]
        tau = all_tap_tau[k]
        yk = ys[k]
        tap = mp * np.exp(1j * tau)
        tap_c = mp * np.exp(-1j * tau)

        # Same procedure for phase controlled transformers
        dSfdtdt_ = Vf * np.conj(yk * Vt) / tap
        dStdtdt_ = Vt * np.conj(yk * Vf) / tap_c

        dSfdtdva_f = - Vf * np.conj(yk * Vt) / tap
        dSfdtdva_t = Vf * np.conj(yk * Vt) / tap

        dStdtdva_f = - Vt * np.conj(yk * Vf) / tap_c
        dStdtdva_t = Vt * np.conj(yk * Vf) / tap_c

        dSfdtdvm_f = 1.0j * Vf / Vmf * np.conj(yk * Vt) / tap
        dSfdtdvm_t = 1.0j * Vf / Vmt * np.conj(yk * Vt) / tap

        dStdtdvm_f = -1.0j * Vt / Vmf * np.conj(yk * Vf) / tap_c
        dStdtdvm_t = -1.0j * Vt / Vmt * np.conj(yk * Vf) / tap_c

        # Merge Sf and St in Sbus
        dSbusdtdt_c.add(k_pos, k_pos, (dSfdtdt_ * lam[f]).real + (dSfdtdt_ * lam[f + N]).imag
                                       + (dStdtdt_ * lam[t]).real + (dStdtdt_ * lam[t + N]).imag)
        dSbusdtdva_c.add(f, k_pos, (dSfdtdva_f * lam[f]).real + (dSfdtdva_f * lam[f + N]).imag
                                    + (dStdtdva_f * lam[t]).real + (dStdtdva_f * lam[t + N]).imag)
        dSbusdtdva_c.add(t, k_pos, (dSfdtdva_t * lam[f]).real + (dSfdtdva_t * lam[f + N]).imag
                                    + (dStdtdva_t * lam[t]).real + (dStdtdva_t * lam[t + N]).imag)
        dSbusdtdvm_c.add(f, k_pos, (dSfdtdvm_f * lam[f]).real + (dSfdtdvm_f * lam[f + N]).imag
                                    + (dStdtdvm_f * lam[t]).real + (dStdtdvm_f * lam[t + N]).imag)
        dSbusdtdvm_c.add(t, k_pos, (dSfdtdvm_t * lam[f]).real + (dSfdtdvm_t * lam[f + N]).imag
                                    + (dStdtdvm_t * lam[t]).real + (dStdtdvm_t * lam[t + N]).imag)

        if k in mon_idx:
            li = int(np.where(mon_idx == k)[0][0])
            dSfdtdt_c.add(k_pos, k_pos, dSfdtdt_ * Sf[li].conj() * mu[li])
            dStdtdt_c.add(k_pos, k_pos, dStdtdt_ * St[li].conj() * mu[li + M])
            dSfdtdva_c.add(f, k_pos, dSfdtdva_f * Sf[li].conj() * mu[li])
            dStdtdva_c.add(f, k_pos, dStdtdva_f * St[li].conj() * mu[li + M])
            dSfdtdva_c.add(t, k_pos, dSfdtdva_t * Sf[li].conj() * mu[li])
            dStdtdva_c.add(t, k_pos, dStdtdva_t * St[li].conj() * mu[li + M])
            dSfdtdvm_c.add(f, k_pos, dSfdtdvm_f * Sf[li].conj() * mu[li])
            dStdtdvm_c.add(f, k_pos, dStdtdvm_f * St[li].conj() * mu[li + M])
            dSfdtdvm_c.add(t, k_pos, dSfdtdvm_t * Sf[li].conj() * mu[li])
            dStdtdvm_c.add(t, k_pos, dStdtdvm_t * St[li].conj() * mu[li + M])

    return (dSbusdmdm_c.to_csc(), dSfdmdm_c.to_csc(), dStdmdm_c.to_csc(),
            dSbusdmdvm_c.to_csc(), dSfdmdvm_c.to_csc(), dStdmdvm_c.to_csc(),
            dSbusdmdva_c.to_csc(), dSfdmdva_c.to_csc(), dStdmdva_c.to_csc(),
            dSbusdmdt_c.to_csc(), dSfdmdt_c.to_csc(), dStdmdt_c.to_csc(),
            dSbusdtdt_c.to_csc(), dSfdtdt_c.to_csc(), dStdtdt_c.to_csc(),
            dSbusdtdvm_c.to_csc(), dSfdtdvm_c.to_csc(), dStdtdvm_c.to_csc(),
            dSbusdtdva_c.to_csc(), dSfdtdva_c.to_csc(), dStdtdva_c.to_csc())


def eval_f(x: Vec, Cg: object, k_m: Vec, k_tau: Vec, nll: int, c0: Vec, c1: Vec,
           c2: Vec, c_s: Vec, nslcap: int, nodal_capacity_sign: float,
           c_v: Vec, ig: Vec, npq: int, ndc: int, Sbase: float, acopf_mode: AcOpfMode) -> float:
    """
    Calculates the value of the objective function at the current state (given by x)
    :param x: State vector
    # //////////////////////////////////////////////////////
    :param Cg: Generation connectivity matrix
    :param k_m: List with the index of the module controlled transformers
    :param k_tau: List with the index of the phase controlled transformers
    :param nll: Number of monitored lines
    :param c0: Base cost of generators
    :param c1: Linear cost of generators
    :param c2: Quadratic cost of generators
    :param c_s: Cost of overloading a line
    :param nslcap:
    :param nodal_capacity_sign:
    :param c_v: Cost of over or undervoltages
    :param ig: Dispatchable generators
    :param npq: Number of pq buses
    :param ndc: Number of dispatchable DC links
    :param Sbase: Base power (per unit reference)
    :param acopf_mode: AcOpfMode
    :return: Scalar value: Cost of operation (objective function)
    """
    N, _ = Cg.shape  # Check
    Ng = len(ig)
    ntapm = len(k_m)
    ntapt = len(k_tau)

    _, _, Pg, Qg, sl_sf, sl_st, sl_vmax, sl_vmin, slcap, _, _, _ = x2var(x, nVa=N, nVm=N, nPg=Ng, nQg=Ng, npq=npq,
                                                                         M=nll, ntapm=ntapm, ntapt=ntapt, ndc=ndc,
                                                                         nslcap=nslcap, acopf_mode=acopf_mode)
    # Obj. function:  Active power generation costs plus overloads and voltage deviation penalties

    fval = 1e-4 * (np.sum(c0 + c1 * Pg * Sbase + c2 * np.power(Pg * Sbase, 2.0))
                   + np.sum(c_s * (sl_sf + sl_st))
                   + np.sum(c_v * (sl_vmax + sl_vmin))
                   + np.sum(nodal_capacity_sign * slcap))

    return fval


def eval_g(x: Vec, Ybus: object, Yf: object, Cg: object, Sd: CxVec, ig: Vec, nig: Vec, nll: int,
           nslcap: int, nodal_capacity_sign: float, capacity_nodes_idx: IntVec, npq: int,
           pv: Vec, f_nd_dc: Vec, t_nd_dc: Vec, fdc: Vec, tdc: Vec, Pf_nondisp: Vec, k_m: Vec, k_tau: Vec, Vm_max: Vec,
           Sg_undis: CxVec, slack: Vec, acopf_mode: AcOpfMode) -> Tuple[Vec, Vec]:
    """
    Calculates the equality constraints at the current state (given by x)
    :param x: State vector
    :param Ybus: Bus admittance matrix
    :param Yf: From admittance matrix
    :param Cg: Generators connectivity matrix
    :param Sd: Loads vector
    :param ig: indices of dispatchable gens
    :param nig: indices of non dispatchable gens
    :param nll: Number of monitored lines
    :param nslcap:
    :param nodal_capacity_sign:
    :param capacity_nodes_idx:
    :param npq: Number of pq buses
    :param pv: Index of PV buses
    :param f_nd_dc: Index of 'from' buses of non dispatchable DC links
    :param t_nd_dc: Index of 'to' buses of non dispatchable DC links
    :param fdc: Index of 'from' buses of dispatchable DC links
    :param tdc: Index of 'to' buses of dispatchable DC links
    :param Pf_nondisp:
    :param k_m: Index of module controlled transformers
    :param k_tau: Index of phase controlled transformers
    :param Vm_max: Maximum bound for voltage
    :param Sg_undis: undispatchable complex power
    :param slack: Index of slack buses
    :param acopf_mode:
    :return: Vector with the value of each equality constraint G = [g1(x), ... gn(x)] s.t. gi(x) = 0.
             It also returns the value of the power injections S
    """
    M, N = Yf.shape
    Ng = len(ig)
    ntapm = len(k_m)
    ntapt = len(k_tau)
    ndc = len(fdc)

    va, vm, Pg_dis, Qg_dis, sl_sf, sl_st, sl_vmax, sl_vmin, slcap, _, _, Pfdc = x2var(x, nVa=N, nVm=N, nPg=Ng, nQg=Ng,
                                                                                      npq=npq, M=nll, ntapm=ntapm,
                                                                                      ntapt=ntapt, ndc=ndc,
                                                                                      nslcap=nslcap,
                                                                                      acopf_mode=acopf_mode)

    V = vm * np.exp(1j * va)
    S = V * np.conj(Ybus @ V)
    S_dispatch = Cg[:, ig] @ (Pg_dis + 1j * Qg_dis)  # Variable generation
    S_undispatch = Cg[:, nig] @ Sg_undis  # Fixed generation
    dS = S + Sd - S_dispatch - S_undispatch  # Nodal power balance
    if nslcap != 0:
        dS[capacity_nodes_idx] -= slcap  # Nodal capacity slack generator addition

    for link in range(len(Pfdc)):
        dS[fdc[link]] += Pfdc[link]  # Variable DC links. Lossless model (Pdc_From = Pdc_To)
        dS[tdc[link]] -= Pfdc[link]
    for nd_link in range(len(Pf_nondisp)):
        dS[f_nd_dc[nd_link]] += Pf_nondisp[nd_link]  # Fixed DC links
        dS[t_nd_dc[nd_link]] -= Pf_nondisp[nd_link]

    gval = np.r_[dS.real, dS.imag, va[slack], vm[pv] - Vm_max[pv]]

    return gval, S


def eval_h(x: Vec, Yf: object, Yt: object, from_idx: Vec, to_idx: Vec, nslcap: int,
           pq: Vec, k_m: Vec, k_tau: Vec, Cg: object, Inom: Vec,
           Vm_max: Vec, Vm_min: Vec, Pg_max: Vec, Pg_min: Vec, Qg_max: Vec, Qg_min: Vec, tapm_max: Vec,
           tapm_min: Vec, tapt_max: Vec, tapt_min: Vec, Pdcmax: Vec, rates: Vec, il: Vec, ig: Vec,
           ctQ: bool, acopf_mode: AcOpfMode) -> Tuple[Vec, CxVec, CxVec]:
    """
    Calculates the inequality constraints at the current state (given by x)
    :param x: State vector
    :param Yf: From admittance matrix
    :param Yt: To admittance matrix
    :param from_idx: Vector with the indices of the 'from' buses for each line
    :param to_idx: Vector with the indices of the 'from' buses for each line
    :param nslcap:
    :param pq: Index of PQ buses
    :param k_m: Index of module controlled transformers
    :param k_tau: Index of phase controlles transformers
    :param Vm_max: upper bound for voltage module per bus
    :param Vm_min: lower bound for voltage module per bus
    :param Pg_max: upper bound for active power generation per generator
    :param Pg_min: lower bound for active power generation per generator
    :param Qg_max: upper bound for reactive power generation per generator
    :param Qg_min: lower bound for reactive power generation per generator
    :param tapm_max: Upper bound for tap module per transformer
    :param tapm_min: Lower bound for tap module per transformer
    :param tapt_max: Upper bound for tap phase per transformer
    :param tapt_min: Lower bound for tap phase per transformer
    :param Pdcmax: Bound for power transmission in a DC link
    :param rates: Rates for branch power at each line
    :param il: Index of monitored lines
    :param ig: Index of dispatchable generators
    :param tanmax: Maximum value of tan(phi), where phi is the angle of the complex generation, for each generator
    :param ctQ: Boolean indicating if limits to reactive power generation realted to active generation apply
    :param acopf_mode: AcOpfMode
    :return: Vector with the value of each inequality constraint
             H = [h1(x), ... hn(x)] s.t. hi(x) <= 0
             and the calculated from and to branch powers.
    """

    M, N = Yf.shape
    Ng = len(ig)
    Ng_nosh = len(Inom)
    ntapm = len(k_m)
    ntapt = len(k_tau)
    ndc = len(Pdcmax)
    npq = len(pq)
    nll = len(il)

    va, vm, Pg, Qg, sl_sf, sl_st, sl_vmax, sl_vmin, slcap, tapm, tapt, Pfdc = x2var(x, nVa=N, nVm=N, nPg=Ng, nQg=Ng,
                                                                                    npq=npq, M=nll, ntapm=ntapm,
                                                                                    ntapt=ntapt, ndc=ndc, nslcap=nslcap,
                                                                                    acopf_mode=acopf_mode)

    V = vm * np.exp(1j * va)
    Sf = V[from_idx[il]] * np.conj(Yf[il, :] @ V)
    St = V[to_idx[il]] * np.conj(Yt[il, :] @ V)

    Sftot = V[from_idx] * np.conj(Yf @ V)
    Sttot = V[to_idx] * np.conj(Yt @ V)

    Sf2 = np.conj(Sf) * Sf
    St2 = np.conj(St) * St
    rates2 = np.power(rates[il], 2.0)

    if acopf_mode == AcOpfMode.ACOPFslacks:
        hval = np.r_[
            Sf2.real - rates2 - sl_sf,  # rates "lower limit"
            St2.real - rates2 - sl_st,  # rates "upper limit"
            vm[pq] - Vm_max[pq] - sl_vmax,  # voltage module upper limit
            Pg - Pg_max[ig],  # generator P upper limits
            Qg - Qg_max[ig],  # generator Q upper limits
            Vm_min[pq] - vm[pq] - sl_vmin,  # voltage module lower limit
            Pg_min[ig] - Pg,  # generator P lower limits
            Qg_min[ig] - Qg,  # generation Q lower limits
            - sl_sf,  # Slack variable for Sf >0
            - sl_st,  # Slack variable for St >0
            - sl_vmax,  # Slack variable for Vmax >0
            - sl_vmin,  # Slack variable for Vmin >0
            tapm - tapm_max,  # Tap module upper bound
            tapm_min - tapm,  # Tap module lower bound
            tapt - tapt_max,  # Tap module lower bound
            tapt_min - tapt  # Tap phase lower bound
        ]
    else:
        hval = np.r_[
            Sf2.real - rates2,  # rates "lower limit"
            St2.real - rates2,  # rates "upper limit"
            vm[pq] - Vm_max[pq],  # voltage module upper limit
            Pg - Pg_max[ig],  # generator P upper limits
            Qg - Qg_max[ig],  # generator Q upper limits
            Vm_min[pq] - vm[pq],  # voltage module lower limit
            Pg_min[ig] - Pg,  # generator P lower limits
            Qg_min[ig] - Qg,  # generation Q lower limits
            tapm - tapm_max,  # Tap module upper bound
            tapm_min - tapm,  # Tap module lower bound
            tapt - tapt_max,  # Tap module lower bound
            tapt_min - tapt  # Tap phase lower bound
        ]

    if ctQ:  # if reactive power control...
        v_g = Cg[:, ig[:Ng_nosh]].T @ vm
        hval = np.r_[hval, np.power(Qg[:Ng_nosh], 2.0) + np.power(Pg[:Ng_nosh], 2.0) - np.power(v_g * Inom, 2.0)]

    if ndc != 0:
        hval = np.r_[hval, Pfdc - Pdcmax, - Pdcmax - Pfdc]

    return hval, Sftot, Sttot


def jacobians_and_hessians(x: Vec, c1: Vec, c2: Vec, c_s: Vec, c_v: Vec, Cg: object, Cf: object, Ct: object, Inom: Vec,
                           Yf: object, Yt: object, Ybus: object, Sbase: float, mon_br_idx: IntVec,
                           ig: IntVec,
                           slack: Vec, nslcap: int, nodal_capacity_sign: float, capacity_nodes_idx: IntVec, pq: IntVec,
                           pv: IntVec, alltapm: Vec, alltapt: Vec, F_hvdc: IntVec, T_hvdc: IntVec, nsh: int,
                           k_m: IntVec, k_tau: IntVec, mu, lmbda, R: Vec, X: Vec, F: IntVec, T: IntVec,
                           ctQ: bool, acopf_mode: AcOpfMode, compute_jac: bool,
                           compute_hess: bool) -> Tuple[Vec, Csc, Csc, Csc, Csc, Csc, Vec]:
    """
    Calculates the jacobians and hessians of the objective function and the equality and inequality constraints
    at the current state given by x
    :param x: State vector
    :param c1: Linear cost of each generator
    :param c2: Quadratic cost of each generator
    :param c_s: Cost of overloading each line
    :param c_v: Cost of over or undervoltage for each bus
    :param Cg: Generator connectivity matrix
    :param Cf: From connectivity matrix
    :param Ct:To connectivity matrix
    :param Yf: From admittance matrix
    :param Yt: To admittance matrix
    :param Ybus: Bus admittance matrix
    :param Sbase: Base power
    :param mon_br_idx: Index of monitored branches
    :param ig: Index of dispatchable generators
    :param slack: Index of slack buses
    :param nslcap:
    :param nodal_capacity_sign:
    :param capacity_nodes_idx:
    :param pq: Index of PQ buses
    :param pv: Index of PV buses
    # :param tanmax: Maximum value of tan(phi), where phi is the angle of the complex generation, for each generator
    :param alltapm: value of all the tap modules, including the non controlled ones
    :param alltapt: value of all the tap phases, including the non controlled ones
    :param F_hvdc: Index of the 'from' buses for the dispatchable DC links
    :param T_hvdc: Index of the 'to' buses for the dispatchable DC links
    :param k_m: Index of the module controlled transformers
    :param k_tau: Index of the phase controlled transformers
    :param mu: Vector of mu multipliers
    :param lmbda: Vector of lambda multipliers
    :param R: Line Resistance
    :param X: Line inductance
    :param F: Index of the 'form' bus for each line
    :param T: Index of the 'to' bus for each line
    :param ctQ: Boolean that indicates if the Reactive control applies
    :param acopf_mode: AcOpfMode
    :param compute_jac: Boolean that indicates if the Jacobians have to be calculated
    :param compute_hess: Boolean that indicates if the Hessians have to be calculated
    :return: Jacobians and hessians matrices for the objective function and the equality and inequality constraints
    """
    Cg_c: Csc = as_csc(Cg)
    Cf_c: Csc = as_csc(Cf)
    Ct_c: Csc = as_csc(Ct)
    Yf_c: Csc = as_csc(Yf)
    Yt_c: Csc = as_csc(Yt)
    Ybus_c: Csc = as_csc(Ybus)

    Mm, N = Yf_c.shape
    M = len(mon_br_idx)
    Ng = len(ig)
    Ng_nosh = len(Inom)
    NV = len(x)
    ntapm = len(k_m)
    ntapt = len(k_tau)
    ndc = len(F_hvdc)
    npq = len(pq)

    if ctQ:  # if reactive power control...
        nqct = Ng_nosh
    else:
        nqct = 0

    va, vm, Pg, Qg, sl_sf, sl_st, sl_vmax, sl_vmin, slcap, tapm, tapt, Pfdc = x2var(x, nVa=N, nVm=N, nPg=Ng, nQg=Ng,
                                                                                    npq=npq, M=M, ntapm=ntapm,
                                                                                    ntapt=ntapt, ndc=ndc, nslcap=nslcap,
                                                                                    acopf_mode=acopf_mode)

    if acopf_mode == AcOpfMode.ACOPFslacks:
        nsl = 2 * npq + 2 * M  # Number of slacks
    else:
        nsl = 0

    npfvar = 2 * N + 2 * Ng  # Number of variables of the typical power flow (V, th, P, Q). Used to ease readability

    V = vm * np.exp(1j * va)
    # old: Vmat = diags(V)
    # old: vm_inv = diags(1 / vm)
    # old: E = Vmat @ vm_inv
    # old: Ibus = Ybus @ V
    # old: IbusCJmat = diags(np.conj(Ibus))
    Vmat = csc_diags_numba(V)
    vm_inv = csc_diags_numba(1 / vm)
    E = Vmat @ vm_inv
    Ibus = Ybus_c @ V
    IbusCJmat = csc_diags_numba(np.conj(Ibus))
    alltapm[k_m] = tapm  # Update vector of all tap modules with the new modules for controlled transformers
    alltapt[k_tau] = tapt  # Update vector of all tap phases with the new phases for controlled transformers

    if compute_jac:

        # OBJECTIVE FUNCTION GRAD --------------------------------------------------------------------------------------
        ts_fx = timeit.default_timer()
        fx = np.zeros(NV)
        if nslcap == 0:
            fx[2 * N: 2 * N + Ng] = (2 * c2 * Pg * (Sbase * Sbase) + c1 * Sbase) * 1e-4

            if acopf_mode == AcOpfMode.ACOPFslacks:
                fx[npfvar: npfvar + M] = c_s
                fx[npfvar + M: npfvar + 2 * M] = c_s
                fx[npfvar + 2 * M: npfvar + 2 * M + npq] = c_v
                fx[npfvar + 2 * M + npq: npfvar + 2 * M + 2 * npq] = c_v
        else:
            fx[npfvar + nsl: npfvar + nsl + nslcap] = nodal_capacity_sign

        te_fx = timeit.default_timer()
        # EQUALITY CONSTRAINTS GRAD ------------------------------------------------------------------------------------
        """
        The following comments illustrate the shapes of the equality constraints gradients:
        Gx = 
            NV
        +---------+
        | GS.real | N 
        +---------+
        | GS.imag | N 
        +---------+
        | GTH     | nslack
        +---------+
        | Gvm     | npv
        +---------+
        
        where Gx has shape (N + N + nslack + npv, N + N + Ng + Ng + nsl + ntapm + ntapt + ndc), where nslack is
        the number of slack buses, and nsl the number of slack variables.
        Each submatrix is composed as:
        
        GS = 
            N     N      Ng     Ng      nsl     ntapm    ntapt    ndc
        +------+------+------+------+---------+--------+--------+------+
        | GSva | GSvm | GSpg | GSqg | GSslack | GStapm | GStapt | GSdc | N
        +------+------+------+------+---------+--------+--------+------+
        
        GTH = 
           N      N    Ng    Ng    nsl  ntapm ntapt  ndc
        +------+-----+-----+-----+-----+-----+-----+-----+
        | GTHx |  0  |  0  |  0  |  0  |  0  |  0  |  0  |
        +------+-----+-----+-----+-----+-----+-----+-----+
        
        Gvm = 
        
           N     N     Ng    Ng    nsl  ntapm ntapt  ndc
        +-----+------+-----+-----+-----+-----+-----+-----+
        |  0  | Gvmx |  0  |  0  |  0  |  0  |  0  |  0  |
        +-----+------+-----+-----+-----+-----+-----+-----+
     
        """

        ts_gx = timeit.default_timer()

        Vva = 1j * Vmat

        # old: GSvm = Vmat @ (IbusCJmat + np.conj(Ybus) @ np.conj(Vmat)) @ vm_inv
        # old: GSva = Vva @ (IbusCJmat - np.conj(Ybus) @ np.conj(Vmat))
        # old: GSpg = -Cg[:, ig]
        # old: GSqg = -1j * Cg[:, ig]
        GSvm = Vmat @ (IbusCJmat + Ybus_c.conj() @ Vmat.conj()) @ vm_inv  # N x N matrix
        GSva = Vva @ (IbusCJmat - Ybus_c.conj() @ Vmat.conj())
        GSpg = -Cg_c[:, ig]
        GSqg = (-1j) * Cg_c[:, ig]

        # old: GTH = lil_matrix((len(slack), NV))
        GTH_coo: CooAccumulator = CooAccumulator(len(slack), NV, dtype=np.float64)
        for i, ss in enumerate(slack):
            GTH_coo.add(i, ss, 1.0)
        GTH: Csc = GTH_coo.to_csc()

        # old: Gvm = lil_matrix((len(pv), NV))
        Gvm_coo: CooAccumulator = CooAccumulator(len(pv), NV, dtype=np.float64)
        for i, ss in enumerate(pv):
            Gvm_coo.add(i, N + ss, 1.0)
        Gvm: Csc = Gvm_coo.to_csc()

        (dSbusdm, dSfdm, dStdm,
         dSbusdt, dSfdt, dStdt) = compute_branch_power_derivatives(alltapm, alltapt, V, k_m, k_tau, Cf_c, Ct_c, F, T, R, X)

        if ntapm > 0:
            Gtapm = dSbusdm.copy()
        else:
            # old: Gtapm = lil_matrix((N, ntapm), dtype=complex)
            Gtapm = csc_zeros(N, ntapm, dtype=np.complex128)

        if ntapt > 0:
            Gtapt = dSbusdt.copy()
        else:
            # old: Gtapt = lil_matrix((N, ntapt), dtype=complex)
            Gtapt = csc_zeros(N, ntapt, dtype=np.complex128)

        # old: GSpfdc = lil_matrix((N, ndc), dtype=complex)
        GSpfdc_coo: CooAccumulator = CooAccumulator(N, ndc, dtype=np.complex128)
        for k_link in range(ndc):
            GSpfdc_coo.add(F_hvdc[k_link], k_link, 1.0)
            GSpfdc_coo.add(T_hvdc[k_link], k_link, -1.0)
        GSpfdc: Csc = GSpfdc_coo.to_csc()

        # old: Gslack = lil_matrix((N, nsl), dtype=complex)
        Gslack = csc_zeros(N, nsl, dtype=np.complex128)

        # old: Gslcap = lil_matrix((N, nslcap), dtype=complex)
        Gslcap_coo: CooAccumulator = CooAccumulator(N, nslcap, dtype=np.complex128)
        if nslcap != 0:
            for idslcap, capbus in enumerate(capacity_nodes_idx):
                Gslcap_coo.add(capbus, idslcap, -1.0)
        Gslcap: Csc = Gslcap_coo.to_csc()

        # old: GS = sp.hstack([GSva, GSvm, GSpg, GSqg, Gslack, Gslcap, Gtapm, Gtapt, GSpfdc])
        # old: Gx = sp.vstack([GS.real, GS.imag, GTH, Gvm]).tocsc()
        GS = csc_hstack_numba([GSva, GSvm, GSpg, GSqg, Gslack, Gslcap, Gtapm, Gtapt, GSpfdc])

        Gx = csc_vstack_numba([GS.real, GS.imag, GTH, Gvm])

        te_gx = timeit.default_timer()

        # INEQUALITY CONSTRAINTS GRAD ----------------------------------------------------------------------------------

        """
        The following comments illustrate the shapes of the equality constraints gradients:
        
        Hx =
            NV
        +---------+
        | HSf     | M
        +---------+
        | HSt     | M
        +---------+
        | Hvu     | N
        +---------+
        | Hpu     | Ng
        +---------+
        | Hqu     | Ng
        +---------+
        | Hvl     | N
        +---------+
        | Hpl     | Ng
        +---------+
        | Hql     | Ng
        +---------+
        | Hslsf   | M
        +---------+
        | Hslst   | M
        +---------+
        | Hslvmax | npq
        +---------+
        | Hslvmin | npq
        +---------+
        | Htapmu  | ntapm
        +---------+
        | Htapml  | ntapm
        +---------+
        | Htaptu  | ntapt
        +---------+
        | Htaptl  | ntapt
        +---------+
        | Hqmax   | Ng (if ctQ==True), 0 else
        +---------+
        | Hdcu    | ndc
        +---------+
        | Hdcl    | ndc
        +---------+
        """
        ts_hx = timeit.default_timer()

        # old: Vfmat = diags(Cf[mon_br_idx, :] @ V)
        # old: Vtmat = diags(Ct[mon_br_idx, :] @ V)
        # old: IfCJmat = np.conj(diags(Yf[mon_br_idx, :] @ V))
        # old: ItCJmat = np.conj(diags(Yt[mon_br_idx, :] @ V))
        # old: Sf = Vfmat @ np.conj(Yf[mon_br_idx, :] @ V)
        # old: St = Vtmat @ np.conj(Yt[mon_br_idx, :] @ V)
        # old: allSf = diags(Cf @ V) @ np.conj(Yf @ V)
        # old: allSt = diags(Ct @ V) @ np.conj(Yt @ V)
        # old: Sfmat = diags(Sf)
        # old: Stmat = diags(St)
        # old: Sfvm = (IfCJmat @ Cf[mon_br_idx, :] @ E + Vfmat @ np.conj(Yf[mon_br_idx, :]) @ np.conj(E))
        # old: Stvm = (ItCJmat @ Ct[mon_br_idx, :] @ E + Vtmat @ np.conj(Yt[mon_br_idx, :]) @ np.conj(E))
        # old: Sfva = (1j * (IfCJmat @ Cf[mon_br_idx, :] @ Vmat - Vfmat @ np.conj(Yf[mon_br_idx, :]) @ np.conj(Vmat)))
        # old: Stva = (1j * (ItCJmat @ Ct[mon_br_idx, :] @ Vmat - Vtmat @ np.conj(Yt[mon_br_idx, :]) @ np.conj(Vmat)))
        Cf_mon = Cf_c[mon_br_idx, :]
        Ct_mon = Ct_c[mon_br_idx, :]
        Yf_mon = Yf_c[mon_br_idx, :]
        Yt_mon = Yt_c[mon_br_idx, :]

        Vfmat = csc_diags_numba(Cf_mon @ V)
        Vtmat = csc_diags_numba(Ct_mon @ V)

        IfCJmat = csc_diags_numba(np.conj(Yf_mon @ V))
        ItCJmat = csc_diags_numba(np.conj(Yt_mon @ V))
        Sf = Vfmat @ np.conj(Yf_mon @ V)
        St = Vtmat @ np.conj(Yt_mon @ V)

        allSf = csc_diags_numba(Cf_c @ V) @ np.conj(Yf_c @ V)
        allSt = csc_diags_numba(Ct_c @ V) @ np.conj(Yt_c @ V)

        Sfmat = csc_diags_numba(Sf)
        Stmat = csc_diags_numba(St)

        Sfvm = (IfCJmat @ Cf_mon @ E + Vfmat @ Yf_mon.conj() @ E.conj())
        Stvm = (ItCJmat @ Ct_mon @ E + Vtmat @ Yt_mon.conj() @ E.conj())

        Sfva = (1j * (IfCJmat @ Cf_mon @ Vmat - Vfmat @ Yf_mon.conj() @ Vmat.conj()))
        Stva = (1j * (ItCJmat @ Ct_mon @ Vmat - Vtmat @ Yt_mon.conj() @ Vmat.conj()))

        # old: Hpu = sp.hstack([lil_matrix((Ng, 2 * N)), diags(np.ones(Ng)), lil_matrix((Ng, NV - 2 * N - Ng))])
        # old: Hpl = sp.hstack([lil_matrix((Ng, 2 * N)), diags(- np.ones(Ng)), lil_matrix((Ng, NV - 2 * N - Ng))])
        # old: Hqu = sp.hstack([lil_matrix((Ng, 2 * N + Ng)), diags(np.ones(Ng)), lil_matrix((Ng, NV - 2 * N - 2 * Ng))])
        # old: Hql = sp.hstack([lil_matrix((Ng, 2 * N + Ng)), diags(- np.ones(Ng)), lil_matrix((Ng, NV - 2 * N - 2 * Ng))])
        Hpu = csc_hstack_numba([csc_zeros(Ng, 2 * N), csc_diags_numba(np.ones(Ng)), csc_zeros(Ng, NV - 2 * N - Ng)])
        Hpl = csc_hstack_numba([csc_zeros(Ng, 2 * N), csc_diags_numba(-np.ones(Ng)), csc_zeros(Ng, NV - 2 * N - Ng)])
        Hqu = csc_hstack_numba([csc_zeros(Ng, 2 * N + Ng), csc_diags_numba(np.ones(Ng)), csc_zeros(Ng, NV - 2 * N - 2 * Ng)])
        Hql = csc_hstack_numba([csc_zeros(Ng, 2 * N + Ng), csc_diags_numba(-np.ones(Ng)), csc_zeros(Ng, NV - 2 * N - 2 * Ng)])

        if acopf_mode == AcOpfMode.ACOPFslacks:

            Hvu = csc_hstack_numba([csc_zeros(npq, N), csc_diags_numba(np.ones(N))[pq, :], csc_zeros(npq, 2 * Ng + 2 * M),
                                    csc_diags_numba(-np.ones(npq)), csc_zeros(npq, npq + nslcap + ntapm + ntapt + ndc)])

            Hvl = csc_hstack_numba([csc_zeros(npq, N), csc_diags_numba(-np.ones(N))[pq, :], csc_zeros(npq, 2 * Ng + 2 * M + npq),
                                    csc_diags_numba(-np.ones(npq)), csc_zeros(npq, nslcap + ntapm + ntapt + ndc)])

            Hslsf = csc_hstack_numba([csc_zeros(M, npfvar), csc_diags_numba(-np.ones(M)),
                                      csc_zeros(M, M + 2 * npq + nslcap + ntapm + ntapt + ndc)])

            Hslst = csc_hstack_numba([csc_zeros(M, npfvar + M), csc_diags_numba(-np.ones(M)),
                                      csc_zeros(M, 2 * npq + nslcap + ntapm + ntapt + ndc)])

            Hslvmax = csc_hstack_numba([csc_zeros(npq, npfvar + 2 * M), csc_diags_numba(-np.ones(npq)),
                                        csc_zeros(npq, npq + nslcap + ntapm + ntapt + ndc)])

            Hslvmin = csc_hstack_numba([csc_zeros(npq, npfvar + 2 * M + npq), csc_diags_numba(-np.ones(npq)),
                                        csc_zeros(npq, nslcap + ntapm + ntapt + ndc)])

        else:
            Hvu = csc_hstack_numba([csc_zeros(npq, N), csc_diags_numba(np.ones(npq)), csc_zeros(npq, NV - N - npq)])
            Hvl = csc_hstack_numba([csc_zeros(npq, N), csc_diags_numba(-np.ones(npq)), csc_zeros(npq, NV - N - npq)])
            Hslsf = csc_zeros(0, NV)
            Hslst = csc_zeros(0, NV)
            Hslvmax = csc_zeros(0, NV)
            Hslvmin = csc_zeros(0, NV)

        if (ntapm + ntapt) != 0:

            Sftapm = dSfdm[mon_br_idx, :].copy()
            Sftapt = dSfdt[mon_br_idx, :].copy()
            Sttapm = dStdm[mon_br_idx, :].copy()
            Sttapt = dStdt[mon_br_idx, :].copy()

            SfX = csc_hstack_numba([Sfva, Sfvm, csc_zeros(M, 2 * Ng + nsl + nslcap), Sftapm, Sftapt, csc_zeros(M, ndc)])
            StX = csc_hstack_numba([Stva, Stvm, csc_zeros(M, 2 * Ng + nsl + nslcap), Sttapm, Sttapt, csc_zeros(M, ndc)])

            if acopf_mode == AcOpfMode.ACOPFslacks:
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) + Hslsf
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag) + Hslst
            else:
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag)
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag)

            if ntapm != 0:
                Htapmu = csc_hstack_numba([csc_zeros(ntapm, npfvar + nsl + nslcap), csc_diags_numba(np.ones(ntapm)),
                                           csc_zeros(ntapm, ntapt + ndc)])

                Htapml = csc_hstack_numba([csc_zeros(ntapm, npfvar + nsl + nslcap), csc_diags_numba(-np.ones(ntapm)),
                                           csc_zeros(ntapm, ntapt + ndc)])

            else:
                Htapmu = csc_zeros(0, NV)
                Htapml = csc_zeros(0, NV)

            if ntapt != 0:
                Htaptu = csc_hstack_numba([csc_zeros(ntapt, npfvar + nsl + nslcap + ntapm), csc_diags_numba(np.ones(ntapt)),
                                           csc_zeros(ntapt, ndc)])
                Htaptl = csc_hstack_numba([csc_zeros(ntapt, npfvar + nsl + nslcap + ntapm), csc_diags_numba(-np.ones(ntapt)),
                                           csc_zeros(ntapt, ndc)])

            else:
                Htaptu = csc_zeros(0, NV)
                Htaptl = csc_zeros(0, NV)

        else:
            Sftapm = csc_zeros(M, ntapm)
            Sttapm = csc_zeros(M, ntapm)
            Sftapt = csc_zeros(M, ntapt)
            Sttapt = csc_zeros(M, ntapt)
            Htapmu = csc_zeros(ntapm, NV)
            Htapml = csc_zeros(ntapm, NV)
            Htaptu = csc_zeros(ntapt, NV)
            Htaptl = csc_zeros(ntapt, NV)

            SfX = csc_hstack_numba([Sfva, Sfvm, csc_zeros(M, 2 * Ng + nsl + nslcap + ndc)])
            StX = csc_hstack_numba([Stva, Stvm, csc_zeros(M, 2 * Ng + nsl + nslcap + ndc)])

            if acopf_mode == AcOpfMode.ACOPFslacks:
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) + Hslsf
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag) + Hslst
            else:
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag)
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag)

        if ctQ:  # if reactive power control...
            # tanmax curves (simplified capability curves of generators)
            Hqmaxp = 2 * Pg[:Ng_nosh]
            Hqmaxq = 2 * Qg[:Ng_nosh]
            # old: Hqmaxv = - 2 * diags(np.power(Inom, 2.0)) * Cg[:, ig[:Ng_nosh]].T @ diags(vm)
            Hqmaxv = -2 * csc_diags_numba(np.power(Inom, 2.0)) @ Cg_c[:, ig[:Ng_nosh]].T @ csc_diags_numba(vm)
            Hqmax = csc_hstack_numba([csc_zeros(nqct, N), Hqmaxv, csc_diags_numba(Hqmaxp), csc_zeros(nqct, nsh), csc_diags_numba(Hqmaxq),
                                      csc_zeros(nqct, nsh), csc_zeros(nqct, nsl + nslcap + ntapm + ntapt + ndc)])
        else:
            Hqmax = csc_zeros(nqct, NV)
            Hqmaxv = csc_zeros(nqct, N)

        Hdcu = csc_hstack_numba([csc_zeros(ndc, NV - ndc), csc_diags_numba(np.ones(ndc))])
        Hdcl = csc_hstack_numba([csc_zeros(ndc, NV - ndc), csc_diags_numba(-np.ones(ndc))])

        # old: Hx = sp.vstack([HSf, HSt, Hvu, Hpu, Hqu, Hvl, Hpl, Hql, Hslsf, Hslst, Hslvmax,
        # old:                 Hslvmin, Htapmu, Htapml, Htaptu, Htaptl, Hqmax, Hdcu, Hdcl]).tocsc()
        Hx = csc_vstack_numba([HSf, HSt, Hvu, Hpu, Hqu, Hvl, Hpl, Hql, Hslsf, Hslst, Hslvmax,
                               Hslvmin, Htapmu, Htapml, Htaptu, Htaptl, Hqmax, Hdcu, Hdcl])
        te_hx = timeit.default_timer()
    else:
        # Returns empty structures
        fx = np.zeros(NV)
        Gx = csc_zeros(NV, N)
        Hx = csc_zeros(NV, 2 * M + 2 * N + 4 * Ng + nsl + nqct + 2 * (ntapm + ntapt) + 2 * ndc)

        te_fx = 0
        ts_fx = 0
        te_gx = 0
        ts_gx = 0
        te_hx = 0
        ts_hx = 0

        allSf = csc_zeros(M, 1)
        allSt = csc_zeros(M, 1)
        Sfmat = csc_zeros(M, M)
        Stmat = csc_zeros(M, M)
        Sfva = csc_zeros(M, N)
        Stva = csc_zeros(M, N)
        Sfvm = csc_zeros(M, N)
        Stvm = csc_zeros(M, N)
        Sftapm = csc_zeros(M, ntapm)
        Sttapm = csc_zeros(M, ntapm)
        Sftapt = csc_zeros(M, ntapt)
        Sttapt = csc_zeros(M, ntapt)
        Hqmaxv = csc_zeros(nqct, N)

    # HESSIANS ---------------------------------------------------------------------------------------------------------

    if compute_hess:

        assert compute_jac  # we must have the jacobian values to get into here

        # OBJECTIVE FUNCTION HESS --------------------------------------------------------------------------------------
        ts_fxx = timeit.default_timer()
        if nslcap == 0:
            # old: fxx = diags((np.r_[...]) * 1e-4).tocsc()
            fxx = csc_diags_numba((np.r_[
                np.zeros(2 * N),
                2 * c2 * (Sbase * Sbase),
                np.zeros(Ng + nsl + nslcap + ntapm + ntapt + ndc)
            ]) * 1e-4)
        else:
            fxx = csc_zeros(NV, NV)

        te_fxx = timeit.default_timer()
        # EQUALITY CONSTRAINTS HESS ------------------------------------------------------------------------------------
        '''
        The following matrix represents the structure of the hessian matrix for the equality constraints
            
                     N         N         Ng        Ng       nsl       ntapm       ntapt       ndc
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
           N    |  Gvava  |  Gvavm  |  Gvapg  |  Gvaqg  |  Gvasl  |  Gvatapm  |  Gvatapt  |  Gvapdc  |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
           N    |  Gvmva  |  Gvmvm  |  Gvmpg  |  Gvmqg  |  Gvmsl  |  Gvmtapm  |  Gvmtapt  |  Gvmpdc  |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
           Ng   |  Gpgva  |  Gpgvm  |  Gpgpg  |  Gpgqg  |  Gpgsl  |  Gpgtapm  |  Gpgtapt  |  Gpgpdc  |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
           Ng   |  Gqgva  |  Gqgvm  |  Gqgpg  |  Gqgqg  |  Gqgsl  |  Gqgtapm  |  Gqgtapt  |  Gqgpdc  |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
           nsl  |  Gslva  |  Gslvm  |  Gslpg  |  Gslqg  |  Gslsl  |  Gsltapm  |  Gsltapt  |  Gslpdc  |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
          ntapm | Gtapmva | Gtapmvm | Gtapmpg | Gtapmqg | Gtapmsl | Gtapmtapm | Gtapmtapt | Gtapmpdc |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
          ntapt | Gtaptva | Gtaptvm | Gtaptpg | Gtaptqg | Gtaptsl | Gtapttapm | Gtapttapt | Gtaptpdc |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
           ndc  | Gpdcva  | Gpdcvm  | Gpdcpg  | Gpdcqg  | Gpdcsl  | Gpdctapm  | Gpdctapt  | Gpdcpdc  |
                +---------+---------+---------+---------+---------+-----------+-----------+----------+
            
        
        '''
        ts_gxx = timeit.default_timer()
        # P
        lam_p = lmbda[0:N]
        lam_diag_p = csc_diags_numba(lam_p)

        # old: B_p = np.conj(Ybus) @ np.conj(Vmat)
        # old: D_p = np.conj(Ybus).T @ Vmat
        # old: Ibus_p = Ybus @ V
        # old: I_p = np.conj(Vmat) @ (D_p @ lam_diag_p - diags(D_p @ lam_p))
        # old: F_p = lam_diag_p @ Vmat @ (B_p - diags(np.conj(Ibus_p)))
        B_p = Ybus_c.conj() @ Vmat.conj()
        D_p = Ybus_c.conj().T @ Vmat
        Ibus_p = Ybus_c @ V
        I_p = Vmat.conj() @ (D_p @ lam_diag_p - csc_diags_numba(D_p @ lam_p))
        F_p = lam_diag_p @ Vmat @ (B_p - csc_diags_numba(np.conj(Ibus_p)))
        C_p = lam_diag_p @ Vmat @ B_p

        Gaa_p = I_p + F_p
        Gva_p = 1j * vm_inv @ (I_p - F_p)
        Gvv_p = vm_inv @ (C_p + C_p.T) @ vm_inv

        # Q
        lam_q = lmbda[N:2 * N]
        lam_diag_q = csc_diags_numba(lam_q)

        # old: B_q = np.conj(Ybus) @ np.conj(Vmat)
        # old: D_q = np.conj(Ybus).T @ Vmat
        # old: Ibus_q = Ybus @ V
        # old: I_q = np.conj(Vmat) @ (D_q @ lam_diag_q - diags(D_q @ lam_q))
        # old: F_q = lam_diag_q @ Vmat @ (B_q - diags(np.conj(Ibus_q)))
        B_q = Ybus_c.conj() @ Vmat.conj()
        D_q = Ybus_c.conj().T @ Vmat
        Ibus_q = Ybus_c @ V
        I_q = Vmat.conj() @ (D_q @ lam_diag_q - csc_diags_numba(D_q @ lam_q))
        F_q = lam_diag_q @ Vmat @ (B_q - csc_diags_numba(np.conj(Ibus_q)))
        C_q = lam_diag_q @ Vmat @ B_q

        Gaa_q = I_q + F_q
        Gva_q = 1j * vm_inv @ (I_q - F_q)
        Gvv_q = vm_inv @ (C_q + C_q.T) @ vm_inv

        Gaa = Gaa_p.real + Gaa_q.imag
        Gva = Gva_p.real + Gva_q.imag
        Gav = Gva.T
        Gvv = Gvv_p.real + Gvv_q.imag

        (GSdmdm, dSfdmdm, dStdmdm,
         GSdmdvm, dSfdmdvm, dStdmdvm,
         GSdmdva, dSfdmdva, dStdmdva,
         GSdmdt, dSfdmdt, dStdmdt,
         GSdtdt, dSfdtdt, dStdtdt,
         GSdtdvm, dSfdtdvm, dStdtdvm,
         GSdtdva, dSfdtdva, dStdtdva) = compute_branch_power_second_derivatives(alltapm, alltapt, vm, va, k_m,
                                                                                k_tau, mon_br_idx, R, X, F, T,
                                                                                lmbda[0: 2 * N], mu[0: 2 * M],
                                                                                allSf, allSt)

        if ntapm + ntapt != 0:
            G1 = csc_hstack_numba([Gaa, Gav, csc_zeros(N, 2 * Ng + nsl + nslcap), GSdmdva, GSdtdva, csc_zeros(N, ndc)])
            G2 = csc_hstack_numba([Gva, Gvv, csc_zeros(N, 2 * Ng + nsl + nslcap), GSdmdvm, GSdtdvm, csc_zeros(N, ndc)])
            G3 = csc_hstack_numba([GSdmdva.T, GSdmdvm.T, csc_zeros(ntapm, 2 * Ng + nsl + nslcap),
                                   GSdmdm, GSdmdt.T, csc_zeros(ntapm, ndc)])
            G4 = csc_hstack_numba([GSdtdva.T, GSdtdvm.T, csc_zeros(ntapt, 2 * Ng + nsl + nslcap),
                                   GSdmdt, GSdtdt, csc_zeros(ntapt, ndc)])

            # old: Gxx = sp.vstack([G1, G2, lil_matrix((2 * Ng + nsl + nslcap, NV)), G3, G4, lil_matrix((ndc, NV))]).tocsc()
            Gxx = csc_vstack_numba([G1, G2, csc_zeros(2 * Ng + nsl + nslcap, NV), G3, G4, csc_zeros(ndc, NV)])

        else:
            G1 = csc_hstack_numba([Gaa, Gav, csc_zeros(N, 2 * Ng + nsl + nslcap + ndc)])
            G2 = csc_hstack_numba([Gva, Gvv, csc_zeros(N, 2 * Ng + nsl + nslcap + ndc)])
            # old: Gxx = sp.vstack([G1, G2, lil_matrix((2 * Ng + nsl + nslcap + ndc, npfvar + nsl + nslcap + ndc))]).tocsc()
            Gxx = csc_vstack_numba([G1, G2, csc_zeros(2 * Ng + nsl + nslcap + ndc, npfvar + nsl + nslcap + ndc)])

        te_gxx = timeit.default_timer()
        # INEQUALITY CONSTRAINTS HESS ----------------------------------------------------------------------------------
        '''
        The following matrix represents the structure of the hessian matrix for the inequality constraints

                    N         N         Ng        Ng       nsl       ntapm       ntapt       ndc
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
          N    |  Hvava  |  Hvavm  |  Hvapg  |  Hvaqg  |  Hvasl  |  Hvatapm  |  Hvatapt  |  Hvapdc  |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
          N    |  Hvmva  |  Hvmvm  |  Hvmpg  |  Hvmqg  |  Hvmsl  |  Hvmtapm  |  Hvmtapt  |  Hvmpdc  |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
          Ng   |  Hpgva  |  Hpgvm  |  Hpgpg  |  Hpgqg  |  Hpgsl  |  Hpgtapm  |  Hpgtapt  |  Hpgpdc  |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
          Ng   |  Hqgva  |  Hqgvm  |  Hqgpg  |  Hqgqg  |  Hqgsl  |  Hqgtapm  |  Hqgtapt  |  Hqgpdc  |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
          nsl  |  Hslva  |  Hslvm  |  Hslpg  |  Hslqg  |  Hslsl  |  Hsltapm  |  Hsltapt  |  Hslpdc  |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
         ntapm | Htapmva | Htapmvm | Htapmpg | Htapmqg | Htapmsl | Htapmtapm | Htapmtapt | Htapmpdc |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
         ntapt | Htaptva | Htaptvm | Htaptpg | Htaptqg | Htaptsl | Htapttapm | Htapttapt | Htaptpdc |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+
          ndc  | Hpdcva  | Hpdcvm  | Hpdcpg  | Hpdcqg  | Hpdcsl  | Hpdctapm  | Hpdctapt  | Hpdcpdc  |
               +---------+---------+---------+---------+---------+-----------+-----------+----------+

           '''

        ts_hxx = timeit.default_timer()

        muf = mu[0: M]
        mut = mu[M: 2 * M]
        muf_mat = csc_diags_numba(muf)
        mut_mat = csc_diags_numba(mut)
        Smuf_mat = csc_diags_numba(Sfmat.conj() @ muf)
        Smut_mat = csc_diags_numba(Stmat.conj() @ mut)

        # old: Af = np.conj(Yf[mon_br_idx, :]).T @ Smuf_mat @ Cf[mon_br_idx, :]
        # old: Bf = np.conj(Vmat) @ Af @ Vmat
        # old: Df = diags(Af @ V) @ np.conj(Vmat)
        # old: Ef = diags(Af.T @ np.conj(V)) @ Vmat
        Af = Yf_mon.conj().T @ Smuf_mat @ Cf_mon
        Bf = Vmat.conj() @ Af @ Vmat
        Df = csc_diags_numba(Af @ V) @ Vmat.conj()
        Ef = csc_diags_numba(Af.T @ np.conj(V)) @ Vmat
        Ff = Bf + Bf.T
        Sfvava = Ff - Df - Ef
        Sfvmva = 1j * vm_inv @ (Bf - Bf.T - Df + Ef)
        Sfvavm = Sfvmva.T
        Sfvmvm = vm_inv @ Ff @ vm_inv

        if ctQ:  # using reactive power control
            Hqpgpg = csc_diags_numba(np.r_[np.array([2] * Ng_nosh) * mu[- Ng_nosh:], np.zeros(nsh)])
            Hqqgqg = csc_diags_numba(np.r_[np.array([2] * Ng_nosh) * mu[- Ng_nosh:], np.zeros(nsh)])
            # old: Hqvmvm = (Cg[:, ig[:Ng_nosh]] @ diags(mu[-Ng_nosh:])
            # old:           @ (- 2 * diags(np.power(Inom, 2.0)) * Cg[:, ig[:Ng_nosh]].T))
            Hqvmvm = (Cg_c[:, ig[:Ng_nosh]] @ csc_diags_numba(mu[-Ng_nosh:])
                      @ ((-2) * csc_diags_numba(np.power(Inom, 2.0)) @ Cg_c[:, ig[:Ng_nosh]].T))
        else:
            Hqpgpg = csc_zeros(Ng, Ng)
            Hqqgqg = csc_zeros(Ng, Ng)
            Hqvmvm = csc_zeros(N, N)

        # old: Hfvava = 2 * (Sfvava + Sfva.T @ muf_mat @ np.conj(Sfva)).real
        Hfvava = 2 * (Sfvava + Sfva.T @ muf_mat @ Sfva.conj()).real
        Hfvmva = 2 * (Sfvmva + Sfvm.T @ muf_mat @ Sfva.conj()).real
        Hfvavm = 2 * (Sfvavm + Sfva.T @ muf_mat @ Sfvm.conj()).real
        Hfvmvm = 2 * (Sfvmvm + Sfvm.T @ muf_mat @ Sfvm.conj()).real

        # old: At = np.conj(Yt[mon_br_idx, :]).T @ Smut_mat @ Ct[mon_br_idx, :]
        # old: Bt = np.conj(Vmat) @ At @ Vmat
        # old: Dt = diags(At @ V) @ np.conj(Vmat)
        # old: Et = diags(At.T @ np.conj(V)) @ Vmat
        At = Yt_mon.conj().T @ Smut_mat @ Ct_mon
        Bt = Vmat.conj() @ At @ Vmat
        Dt = csc_diags_numba(At @ V) @ Vmat.conj()
        Et = csc_diags_numba(At.T @ np.conj(V)) @ Vmat
        Ft = Bt + Bt.T
        Stvava = Ft - Dt - Et
        Stvmva = 1j * vm_inv @ (Bt - Bt.T - Dt + Et)
        Stvavm = Stvmva.T
        Stvmvm = vm_inv @ Ft @ vm_inv

        Htvava = 2 * (Stvava + Stva.T @ mut_mat @ Stva.conj()).real
        Htvmva = 2 * (Stvmva + Stvm.T @ mut_mat @ Stva.conj()).real
        Htvavm = 2 * (Stvavm + Stva.T @ mut_mat @ Stvm.conj()).real
        Htvmvm = 2 * (Stvmvm + Stvm.T @ mut_mat @ Stvm.conj()).real

        if ntapm + ntapt != 0:

            Hftapmva = 2 * (dSfdmdva.T + Sftapm.T @ muf_mat @ Sfva.conj()).real
            Hftapmvm = 2 * (dSfdmdvm.T + Sftapm.T @ muf_mat @ Sfvm.conj()).real
            Hftaptva = 2 * (dSfdtdva.T + Sftapt.T @ muf_mat @ Sfva.conj()).real
            Hftaptvm = 2 * (dSfdtdvm.T + Sftapt.T @ muf_mat @ Sfvm.conj()).real
            Hftapmtapm = 2 * (dSfdmdm.T + Sftapm.T @ muf_mat @ Sftapm.conj()).real
            Hftapttapt = 2 * (dSfdtdt.T + Sftapt.T @ muf_mat @ Sftapt.conj()).real
            Hftapmtapt = 2 * (dSfdmdt.T + Sftapm.T @ muf_mat @ Sftapt.conj()).real

            Httapmva = 2 * (dStdmdva.T + Sttapm.T @ mut_mat @ Stva.conj()).real
            Httapmvm = 2 * (dStdmdvm.T + Sttapm.T @ mut_mat @ Stvm.conj()).real
            Httaptva = 2 * (dStdtdva.T + Sttapt.T @ mut_mat @ Stva.conj()).real
            Httaptvm = 2 * (dStdtdvm.T + Sttapt.T @ mut_mat @ Stvm.conj()).real
            Httapmtapm = 2 * (dStdmdm.T + Sttapm.T @ mut_mat @ Sttapm.conj()).real
            Httapttapt = 2 * (dStdtdt.T + Sttapt.T @ mut_mat @ Sttapt.conj()).real
            Httapmtapt = 2 * (dStdmdt.T + Sttapm.T @ mut_mat @ Sttapt.conj()).real

            H1 = csc_hstack_numba([Hfvava + Htvava,
                                   Hfvavm + Htvavm,
                                   csc_zeros(N, 2 * Ng + nsl + nslcap),
                                   Hftapmva.T + Httapmva.T,
                                   Hftaptva.T + Httaptva.T,
                                   csc_zeros(N, ndc)])

            H2 = csc_hstack_numba([Hfvmva + Htvmva,
                                   Hfvmvm + Htvmvm + Hqvmvm,
                                   csc_zeros(N, 2 * Ng + nsl + nslcap),
                                   Hftapmvm.T + Httapmvm.T,
                                   Hftaptvm.T + Httaptvm.T,
                                   csc_zeros(N, ndc)])

            H3 = csc_hstack_numba([csc_zeros(Ng, 2 * N), Hqpgpg, csc_zeros(Ng, Ng + nsl + nslcap + ntapm + ntapt + ndc)])

            H4 = csc_hstack_numba([csc_zeros(Ng, 2 * N + Ng), Hqqgqg, csc_zeros(Ng, nsl + nslcap + ntapm + ntapt + ndc)])

            H5 = csc_hstack_numba([Hftapmva + Httapmva, Hftapmvm + Httapmvm, csc_zeros(ntapm, 2 * Ng + nsl + nslcap),
                                   Hftapmtapm + Httapmtapm, Hftapmtapt + Httapmtapt, csc_zeros(ntapm, ndc)])

            H6 = csc_hstack_numba([Hftaptva + Httaptva,
                                   Hftaptvm + Httaptvm,
                                   csc_zeros(ntapt, 2 * Ng + nsl + nslcap),
                                   Hftapmtapt.T + Httapmtapt.T,
                                   Hftapttapt + Httapttapt,
                                   csc_zeros(ntapt, ndc)])

            # old: Hxx = sp.vstack([H1, H2, H3, H4, lil_matrix((nsl + nslcap, NV)), H5, H6, lil_matrix((ndc, NV))]).tocsc()
            Hxx = csc_vstack_numba([H1, H2, H3, H4, csc_zeros(nsl + nslcap, NV), H5, H6, csc_zeros(ndc, NV)])

        else:
            H1 = csc_hstack_numba([Hfvava + Htvava, Hfvavm + Htvavm, csc_zeros(N, 2 * Ng + nsl + nslcap + ndc)])
            H2 = csc_hstack_numba([Hfvmva + Htvmva, Hfvmvm + Htvmvm + Hqvmvm, csc_zeros(N, 2 * Ng + nsl + nslcap + ndc)])
            H3 = csc_hstack_numba([csc_zeros(Ng, 2 * N), Hqpgpg, csc_zeros(Ng, Ng + nsl + nslcap + ndc)])
            H4 = csc_hstack_numba([csc_zeros(Ng, 2 * N + Ng), Hqqgqg, csc_zeros(Ng, nsl + nslcap + ndc)])

            # old: Hxx = sp.vstack([H1, H2, H3, H4, lil_matrix((nsl + nslcap + ndc, NV))]).tocsc()
            Hxx = csc_vstack_numba([H1, H2, H3, H4, csc_zeros(nsl + nslcap + ndc, NV)])

        te_hxx = timeit.default_timer()
    else:
        # Return empty structures
        fxx = csc_zeros(NV, NV)
        Gxx = csc_zeros(NV, NV)
        Hxx = csc_zeros(NV, NV)
        ts_fxx = 0
        te_fxx = 0
        ts_gxx = 0
        te_gxx = 0
        ts_hxx = 0
        te_hxx = 0

    der_times = np.array([te_fx - ts_fx,
                          te_gx - ts_gx,
                          te_hx - ts_hx,
                          te_fxx - ts_fxx,
                          te_gxx - ts_gxx,
                          te_hxx - ts_hxx])

    return fx, Gx, Hx, fxx, Gxx, Hxx, der_times
