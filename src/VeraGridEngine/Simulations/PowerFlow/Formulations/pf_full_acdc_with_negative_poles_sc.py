# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import time
from typing import Tuple, List, Dict, Callable
import numpy as np
from numba import njit
from scipy.sparse import csc_matrix, lil_matrix, isspmatrix_csc, vstack, hstack, diags
from VeraGridEngine.Topology.admittance_matrices import compute_admittances_fast
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
import VeraGridEngine.Simulations.Derivatives.csc_derivatives as deriv
from VeraGridEngine.Simulations.Derivatives.csc_derivatives import dSbus_dV_with_I0_numba_sparse_csc
from VeraGridEngine.Utils.NumericalMethods.common import find_closest_number, make_complex
from VeraGridEngine.Utils.Sparse.csc2 import (CscTuple, CxCscTuple, csc_zeros, cx_csc_real, cx_csc_imag,
                                              mat_to_scipy, scipy_to_mat, sp_slice, csc_stack_2d_ff)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.discrete_controls import (control_q_for_generalized_method,
                                                                                     get_reactive_power_control_contributions,
                                                                                     DiscreteShuntControlState,
                                                                                     QvDroopControlState,
                                                                                     compute_slack_distribution)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import expand
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import compute_fx_error
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_formulation_template import PfFormulationTemplate
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import calculate_lcc_residuals
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (compute_zip_power, compute_power,
                                                                                    polar_to_rect, voltage_q_droop,
                                                                                    asynchronous_gen_q)
from VeraGridEngine.enumerations import (TapPhaseControl, TapModuleControl, HvdcControlType, ConverterControlType,
                                         ConverterFaultControlType, GeneratorType, LccControlType)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.converter_fault_controls import wecc_wt_type_4b
from VeraGridEngine.basic_structures import Vec, IntVec, CxVec, BoolVec, Logger


@njit(cache=True)
def adv_jacobian(nbus: int,
                 nbr: int,
                 nvsc: int,
                 nhvdc: int,
                 F: IntVec,
                 T: IntVec,
                 Fdcp_vsc: IntVec,
                 Fdcn_vsc: IntVec,
                 T_vsc: IntVec,
                 F_hvdc: IntVec,
                 T_hvdc: IntVec,

                 tap_angles: Vec,
                 tap_modules: Vec,

                 V: CxVec,
                 Vm: Vec,
                 Va: Vec,
                 I0: CxVec,

                 # Controllable Branch Indices
                 u_cbr_m: IntVec,
                 u_cbr_tau: IntVec,

                 k_cbr_pf: IntVec,
                 k_cbr_pt: IntVec,
                 k_cbr_qf: IntVec,
                 k_cbr_qt: IntVec,

                 # VSC Indices
                 u_vsc_pfp: IntVec,
                 u_vsc_pfn: IntVec,
                 u_vsc_pt: IntVec,
                 u_vsc_qt: IntVec,
                 k_vsc_has_dc_n: IntVec,

                 k_vsc_imax: IntVec,

                 # VSC Params
                 alpha1: Vec,
                 alpha2: Vec,
                 alpha3: Vec,

                 # HVDC Params
                 hvdc_r: Vec,
                 hvdc_droop: Vec,

                 # Bus Indices
                 i_u_vm: IntVec,
                 i_u_va: IntVec,
                 i_k_p: IntVec,
                 i_k_q: IntVec,

                 # Unknowns
                 Pfp_vsc: Vec,
                 Pfn_vsc: Vec,
                 Pt_vsc: Vec,
                 Qt_vsc: Vec,
                 Pf_hvdc: Vec,

                 # Admittances and Connections
                 Ys: CxVec,
                 Bc: Vec,

                 yff_cbr: CxVec,
                 yft_cbr: CxVec,
                 ytf_cbr: CxVec,
                 ytt_cbr: CxVec,

                 Yi: IntVec,
                 Yp: IntVec,
                 Yx: CxVec,
                 exp_bus_idx: IntVec,
                 exp_S_pu: CxVec,
                 exp_alpha: Vec,
                 exp_beta: Vec) -> CscTuple:
    """

    :param nbus:
    :param nbr:
    :param nvsc:
    :param nhvdc:
    :param F:
    :param T:
    :param Fdcp_vsc:
    :param Fdcn_vsc:
    :param T_vsc:
    :param F_hvdc:
    :param T_hvdc:
    :param tap_angles:
    :param tap_modules:
    :param V:
    :param Vm:
    :param Va:
    :param I0: Current injections vector (for Norton equivalent in short-circuit)
    :param u_cbr_m:
    :param u_cbr_tau:
    :param k_cbr_pf:
    :param k_cbr_pt:
    :param k_cbr_qf:
    :param k_cbr_qt:
    :param u_vsc_pfp:
    :param u_vsc_pfn:
    :param u_vsc_pt:
    :param u_vsc_qt:
    :param alpha1:
    :param alpha2:
    :param alpha3:
    :param hvdc_r:
    :param hvdc_droop:
    :param i_u_vm:
    :param i_u_va:
    :param i_k_p:
    :param i_k_q:
    :param Pfp_vsc:
    :param Pfn_vsc:
    :param Pt_vsc:
    :param Qt_vsc:
    :param Pf_hvdc:
    :param Ys:
    :param Bc:
    :param yff_cbr:
    :param yft_cbr:
    :param ytf_cbr:
    :param ytt_cbr:
    :param Yi:
    :param Yp:
    :param Yx:
    :param exp_bus_idx: Bus indices of active exponential loads.
    :param exp_S_pu: Nominal exponential load complex powers in p.u.
    :param exp_alpha: Active power voltage exponents.
    :param exp_beta: Reactive power voltage exponents.
    :return:
    """

    tap = polar_to_rect(tap_modules, tap_angles)

    # -------- ROW 1 + ROW 2 (Sbus) ---------
    # bus-bus derivatives (including I0 Norton current contribution)
    dSy_dVm_x, dSy_dVa_x = dSbus_dV_with_I0_numba_sparse_csc(
        Yx, Yp, Yi, V, Vm, I0, exp_bus_idx, exp_S_pu, exp_alpha, exp_beta
    )
    dS_dVm = (nbus, nbus, Yi, Yp, dSy_dVm_x)
    dS_dVa = (nbus, nbus, Yi, Yp, dSy_dVa_x)

    nvsc_has_dc_n = len(k_vsc_has_dc_n)
    nvsc_imax = len(k_vsc_imax)
    hvdc_range = np.arange(nhvdc)

    # -------- ROW 1 (P) ---------
    dP_dVa = sp_slice(cx_csc_real(dS_dVa), i_k_p, i_u_va)
    dP_dVm = sp_slice(cx_csc_real(dS_dVm), i_k_p, i_u_vm)
    dP_dPfpvsc = deriv.dPQ_dPQft_csc(nbus, nvsc, i_k_p, u_vsc_pfp, Fdcp_vsc)
    dP_dPfnvsc = deriv.dPQ_dPQft_csc(nbus, nvsc, i_k_p, u_vsc_pfn, Fdcn_vsc)
    dP_dPtvsc = deriv.dPQ_dPQft_csc(nbus, nvsc, i_k_p, u_vsc_pt, T_vsc)
    dP_dQtvsc = csc_zeros(len(i_k_p), len(u_vsc_qt))  # fully empty
    dP_dPfhvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_p, hvdc_range, F_hvdc)
    dP_dPthvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_p, hvdc_range, T_hvdc)
    dP_dQfhvdc = csc_zeros(len(i_k_p), nhvdc)  # fully empty
    dP_dQthvdc = csc_zeros(len(i_k_p), nhvdc)  # fully empty
    dP_dm = cx_csc_real(deriv.dSbus_dm_csc(nbus, i_k_p, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dP_dtau = cx_csc_real(deriv.dSbus_dtau_csc(nbus, i_k_p, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 2 (Q) ---------
    dQ_dVa = sp_slice(cx_csc_imag(dS_dVa), i_k_q, i_u_va)
    dQ_dVm = sp_slice(cx_csc_imag(dS_dVm), i_k_q, i_u_vm)
    dQ_dPfpvsc = csc_zeros(len(i_k_q), len(u_vsc_pfp))  # fully empty
    dQ_dPfnvsc = csc_zeros(len(i_k_q), len(u_vsc_pfn))  # fully empty
    dQ_dPtvsc = csc_zeros(len(i_k_q), len(u_vsc_pt))  # fully empty
    dQ_dQtvsc = deriv.dPQ_dPQft_csc(nbus, nvsc, i_k_q, u_vsc_qt, T_vsc)
    dQ_dPfhvdc = csc_zeros(len(i_k_q), nhvdc)  # fully empty
    dQ_dPthvdc = csc_zeros(len(i_k_q), nhvdc)  # fully empty
    dQ_dQfhvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_q, hvdc_range, F_hvdc)
    dQ_dQthvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_q, hvdc_range, T_hvdc)
    dQ_dm = cx_csc_imag(deriv.dSbus_dm_csc(nbus, i_k_q, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dQ_dtau = cx_csc_imag(deriv.dSbus_dtau_csc(nbus, i_k_q, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 3 (Losses VSCs) ---------
    dLvsc_dVa = csc_zeros(nvsc, len(i_u_va))  # fully empty
    dLvsc_dVm = deriv.dLossvsc_dVm_csc(nvsc, nbus, i_u_vm, alpha2, alpha3, Vm, Pt_vsc, Qt_vsc, T_vsc)
    dLvsc_dPfpvsc = deriv.dLossvsc_dPfvsc_csc(nvsc, u_vsc_pfp)
    dLvsc_dPfnvsc = deriv.dLossvsc_dPfvsc_csc(nvsc, u_vsc_pfn)
    dLvsc_dPtvsc = deriv.dLossvsc_dPtvsc_csc(nvsc, u_vsc_pt, alpha2, alpha3, Vm, Pt_vsc, Qt_vsc, T_vsc)
    dLvsc_dQtvsc = deriv.dLossvsc_dQtvsc_csc(nvsc, u_vsc_qt, alpha2, alpha3, Vm, Pt_vsc, Qt_vsc, T_vsc)
    dLvsc_dPfhvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dPthvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dQfhvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dQthvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dm = csc_zeros(nvsc, len(u_cbr_m))  # fully empty
    dLvsc_dtau = csc_zeros(nvsc, len(u_cbr_tau))  # fully empty

    # -------- ROW 4 (current balance VSCs) ---------
    dIvsc_dVa = csc_zeros(nvsc_has_dc_n, len(i_u_va))  # fully empty
    # The SC balance residual uses pole magnitudes (unlike the signed PF balance).
    pole_angles = np.zeros(nbus)
    dIvsc_dVm = deriv.dIvsc_dVm_csc(
        k_vsc_has_dc_n, nbus, i_u_vm, Pfp_vsc, Pfn_vsc, pole_angles, Fdcp_vsc, Fdcn_vsc
    )
    dIvsc_dPfpvsc = deriv.dIvsc_dPfpvsc_csc(k_vsc_has_dc_n, u_vsc_pfp, Vm, pole_angles, Fdcn_vsc)
    dIvsc_dPfnvsc = deriv.dIvsc_dPfnvsc_csc(k_vsc_has_dc_n, u_vsc_pfn, Vm, pole_angles, Fdcp_vsc)
    dIvsc_dPtvsc = csc_zeros(nvsc_has_dc_n, len(u_vsc_pt))  # fully empty
    dIvsc_dQtvsc = csc_zeros(nvsc_has_dc_n, len(u_vsc_qt))  # fully empty
    dIvsc_dPfhvdc = csc_zeros(nvsc_has_dc_n, nhvdc)  # fully empty
    dIvsc_dPthvdc = csc_zeros(nvsc_has_dc_n, nhvdc)  # fully empty
    dIvsc_dQfhvdc = csc_zeros(nvsc_has_dc_n, nhvdc)  # fully empty
    dIvsc_dQthvdc = csc_zeros(nvsc_has_dc_n, nhvdc)  # fully empty
    dIvsc_dm = csc_zeros(nvsc_has_dc_n, len(u_cbr_m))  # fully empty
    dIvsc_dtau = csc_zeros(nvsc_has_dc_n, len(u_cbr_tau))  # fully empty

    # -------- ROW 5 (max current VSCs) ---------
    dImax_dVa = csc_zeros(nvsc_imax, len(i_u_va))  # fully empty
    dImax_dVm = deriv.dImaxvsc_dVm_csc(nbus, k_vsc_imax, i_u_vm, Pt_vsc, Qt_vsc, Vm, T_vsc)
    dImax_dPfpvsc = csc_zeros(nvsc_imax, len(u_vsc_pfp))  # fully empty
    dImax_dPfnvsc = csc_zeros(nvsc_imax, len(u_vsc_pfn))  # fully empty
    dImax_dPtvsc = deriv.dImaxvsc_dPQ_csc(nvsc, k_vsc_imax, u_vsc_pt, Pt_vsc, Vm, T_vsc)
    dImax_dQtvsc = deriv.dImaxvsc_dPQ_csc(nvsc, k_vsc_imax, u_vsc_qt, Qt_vsc, Vm, T_vsc)
    dImax_dPfhvdc = csc_zeros(nvsc_imax, nhvdc)  # fully empty
    dImax_dPthvdc = csc_zeros(nvsc_imax, nhvdc)  # fully empty
    dImax_dQfhvdc = csc_zeros(nvsc_imax, nhvdc)  # fully empty
    dImax_dQthvdc = csc_zeros(nvsc_imax, nhvdc)  # fully empty
    dImax_dm = csc_zeros(nvsc_imax, len(u_cbr_m))  # fully empty
    dImax_dtau = csc_zeros(nvsc_imax, len(u_cbr_tau))  # fully empty

    # -------- ROW 6 (loss HVDCs) ---------
    dLhvdc_dVa = csc_zeros(nhvdc, len(i_u_va))  # fully empty
    # Chain rule for the SC loss term r * (Pf / Vm)**2.
    dLhvdc_dVm = deriv.dLosshvdc_dVm_csc(nhvdc, nbus, i_u_vm, Vm, Pf_hvdc ** 2, hvdc_r, F_hvdc)
    dLhvdc_dPfpvsc = csc_zeros(nhvdc, nvsc)  # fully empty
    dLhvdc_dPfnvsc = csc_zeros(nhvdc, nvsc)  # fully empty
    dLhvdc_dPtvsc = csc_zeros(nhvdc, nvsc)  # fully empty
    dLhvdc_dQtvsc = csc_zeros(nhvdc, nvsc)  # fully empty
    dLhvdc_dPfhvdc = deriv.dLosshvdc_dPfhvdc_csc(nhvdc, Vm, 2.0 * hvdc_r * Pf_hvdc, F_hvdc)
    dLhvdc_dPthvdc = deriv.dLosshvdc_dPthvdc_csc(nhvdc)
    dLhvdc_dQfhvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dLhvdc_dQthvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dLhvdc_dm = csc_zeros(nhvdc, len(u_cbr_m))  # fully empty
    dLhvdc_dtau = csc_zeros(nhvdc, len(u_cbr_tau))  # fully empty

    # -------- ROW 7 (inj HVDCs) ---------
    # Match the existing SC residual, which evaluates this difference using Vm.
    dInjhvdc_dVa = csc_zeros(nhvdc, len(i_u_va))
    dInjhvdc_dVm = deriv.dInjhvdc_dVa_csc(nhvdc, nbus, i_u_vm, hvdc_droop, F_hvdc, T_hvdc)
    dInjhvdc_dPfpvsc = csc_zeros(nhvdc, len(u_vsc_pfp))  # fully empty
    dInjhvdc_dPfnvsc = csc_zeros(nhvdc, len(u_vsc_pfn))  # fully empty
    dInjhvdc_dPtvsc = csc_zeros(nhvdc, len(u_vsc_pt))  # fully empty
    dInjhvdc_dQtvsc = csc_zeros(nhvdc, len(u_vsc_qt))  # fully empty
    dInjhvdc_dPfhvdc = deriv.dInjhvdc_dPfhvdc_csc(nhvdc)
    dInjhvdc_dPthvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dInjhvdc_dQfhvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dInjhvdc_dQthvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dInjhvdc_dm = csc_zeros(nhvdc, len(u_cbr_m))  # fully empty
    dInjhvdc_dtau = csc_zeros(nhvdc, len(u_cbr_tau))  # fully empty

    # -------- ROW 8 (Pf) ---------
    dPf_dVa = cx_csc_real(deriv.dSf_dVa_csc(nbus, k_cbr_pf, i_u_va, yft_cbr, V, F, T))
    dPf_dVm = cx_csc_real(deriv.dSf_dVm_csc(nbus, k_cbr_pf, i_u_vm, yff_cbr, yft_cbr, Vm, Va, F, T))
    dPf_dPfpvsc = csc_zeros(len(k_cbr_pf), len(u_vsc_pfp))  # fully empty
    dPf_dPfnvsc = csc_zeros(len(k_cbr_pf), len(u_vsc_pfn))  # fully empty
    dPf_dPtvsc = csc_zeros(len(k_cbr_pf), len(u_vsc_pt))  # fully empty
    dPf_dQtvsc = csc_zeros(len(k_cbr_pf), len(u_vsc_qt))  # fully empty
    dPf_dPfhvdc = csc_zeros(len(k_cbr_pf), nhvdc)  # fully empty
    dPf_dPthvdc = csc_zeros(len(k_cbr_pf), nhvdc)  # fully empty
    dPf_dQfhvdc = csc_zeros(len(k_cbr_pf), nhvdc)  # fully empty
    dPf_dQthvdc = csc_zeros(len(k_cbr_pf), nhvdc)  # fully empty
    dPf_dm = cx_csc_real(deriv.dSf_dm_csc(nbr, k_cbr_pf, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dPf_dtau = cx_csc_real(deriv.dSf_dtau_csc(nbr, k_cbr_pf, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 9 (Pt) ---------
    dPt_dVa = cx_csc_real(deriv.dSt_dVa_csc(nbus, k_cbr_pt, i_u_va, ytf_cbr, V, F, T))
    dPt_dVm = cx_csc_real(deriv.dSt_dVm_csc(nbus, k_cbr_pt, i_u_vm, ytt_cbr, ytf_cbr, Vm, Va, F, T))
    dPt_dPfpvsc = csc_zeros(len(k_cbr_pt), len(u_vsc_pfp))  # fully empty
    dPt_dPfnvsc = csc_zeros(len(k_cbr_pt), len(u_vsc_pfn))  # fully empty
    dPt_dPtvsc = csc_zeros(len(k_cbr_pt), len(u_vsc_pt))  # fully empty
    dPt_dQtvsc = csc_zeros(len(k_cbr_pt), len(u_vsc_qt))  # fully empty
    dPt_dPfhvdc = csc_zeros(len(k_cbr_pt), nhvdc)  # fully empty
    dPt_dPthvdc = csc_zeros(len(k_cbr_pt), nhvdc)  # fully empty
    dPt_dQfhvdc = csc_zeros(len(k_cbr_pt), nhvdc)  # fully empty
    dPt_dQthvdc = csc_zeros(len(k_cbr_pt), nhvdc)  # fully empty
    dPt_dm = cx_csc_real(deriv.dSt_dm_csc(nbr, k_cbr_pt, u_cbr_m, F, T, Ys, tap, tap_modules, V))
    dPt_dtau = cx_csc_real(deriv.dSt_dtau_csc(nbr, k_cbr_pt, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 10 (Qf) ---------
    dQf_dVa = cx_csc_imag(deriv.dSf_dVa_csc(nbus, k_cbr_qf, i_u_va, yft_cbr, V, F, T))
    dQf_dVm = cx_csc_imag(deriv.dSf_dVm_csc(nbus, k_cbr_qf, i_u_vm, yff_cbr, yft_cbr, Vm, Va, F, T))
    dQf_dPfpvsc = csc_zeros(len(k_cbr_qf), len(u_vsc_pfp))  # fully empty
    dQf_dPfnvsc = csc_zeros(len(k_cbr_qf), len(u_vsc_pfn))  # fully empty
    dQf_dPtvsc = csc_zeros(len(k_cbr_qf), len(u_vsc_pt))  # fully empty
    dQf_dQtvsc = csc_zeros(len(k_cbr_qf), len(u_vsc_qt))  # fully empty
    dQf_dPfhvdc = csc_zeros(len(k_cbr_qf), nhvdc)  # fully empty
    dQf_dPthvdc = csc_zeros(len(k_cbr_qf), nhvdc)  # fully empty
    dQf_dQfhvdc = csc_zeros(len(k_cbr_qf), nhvdc)  # fully empty
    dQf_dQthvdc = csc_zeros(len(k_cbr_qf), nhvdc)  # fully empty
    dQf_dm = cx_csc_imag(deriv.dSf_dm_csc(nbr, k_cbr_qf, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dQf_dtau = cx_csc_imag(deriv.dSf_dtau_csc(nbr, k_cbr_qf, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 11 (Qt) ---------
    dQt_dVa = cx_csc_imag(deriv.dSt_dVa_csc(nbus, k_cbr_qt, i_u_va, ytf_cbr, V, F, T))
    dQt_dVm = cx_csc_imag(deriv.dSt_dVm_csc(nbus, k_cbr_qt, i_u_vm, ytt_cbr, ytf_cbr, Vm, Va, F, T))
    dQt_dPfpvsc = csc_zeros(len(k_cbr_qt), len(u_vsc_pfp))  # fully empty
    dQt_dPfnvsc = csc_zeros(len(k_cbr_qt), len(u_vsc_pfn))  # fully empty
    dQt_dPtvsc = csc_zeros(len(k_cbr_qt), len(u_vsc_pt))  # fully empty
    dQt_dQtvsc = csc_zeros(len(k_cbr_qt), len(u_vsc_qt))  # fully empty
    dQt_dPfhvdc = csc_zeros(len(k_cbr_qt), nhvdc)  # fully empty
    dQt_dPthvdc = csc_zeros(len(k_cbr_qt), nhvdc)  # fully empty
    dQt_dQfhvdc = csc_zeros(len(k_cbr_qt), nhvdc)  # fully empty
    dQt_dQthvdc = csc_zeros(len(k_cbr_qt), nhvdc)  # fully empty
    dQt_dm = cx_csc_imag(deriv.dSt_dm_csc(nbr, k_cbr_qt, u_cbr_m, F, T, Ys, tap, tap_modules, V))
    dQt_dtau = cx_csc_imag(deriv.dSt_dtau_csc(nbr, k_cbr_qt, u_cbr_tau, F, T, Ys, tap, V))

    J_jo = csc_stack_2d_ff(mats=[

        dP_dVa, dP_dVm, dP_dPfpvsc, dP_dPfnvsc, dP_dPtvsc, dP_dQtvsc, dP_dPfhvdc, dP_dPthvdc, dP_dQfhvdc, dP_dQthvdc,
        dP_dm, dP_dtau,

        # dQ_dVa, dQ_dVm, dQ_dPfpvsc, dQ_dPfnvsc, dQ_dPtvsc, dQ_dQtvsc, dQ_dPfhvdc, dQ_dPthvdc, dQ_dQfhvdc, dQ_dQthvdc, dQ_dm, dQ_dtau,

        # dLvsc_dVa, dLvsc_dVm, dLvsc_dPfpvsc, dLvsc_dPfnvsc, dLvsc_dPtvsc, dLvsc_dQtvsc, dLvsc_dPfhvdc, dLvsc_dPthvdc,
        # dLvsc_dQfhvdc, dLvsc_dQthvdc, dLvsc_dm, dLvsc_dtau,

        # dIvsc_dVa, dIvsc_dVm, dIvsc_dPfpvsc, dIvsc_dPfnvsc, dIvsc_dPtvsc, dIvsc_dQtvsc, dIvsc_dPfhvdc, dIvsc_dPthvdc,
        # dIvsc_dQfhvdc, dIvsc_dQthvdc, dIvsc_dm, dIvsc_dtau,
    ], n_rows=1, n_cols=12)

    # compose the Jacobian
    J = csc_stack_2d_ff(mats=[
        dP_dVa, dP_dVm, dP_dPfpvsc, dP_dPfnvsc, dP_dPtvsc, dP_dQtvsc, dP_dPfhvdc, dP_dPthvdc, dP_dQfhvdc, dP_dQthvdc,
        dP_dm, dP_dtau,

        dQ_dVa, dQ_dVm, dQ_dPfpvsc, dQ_dPfnvsc, dQ_dPtvsc, dQ_dQtvsc, dQ_dPfhvdc, dQ_dPthvdc, dQ_dQfhvdc, dQ_dQthvdc,
        dQ_dm, dQ_dtau,

        dLvsc_dVa, dLvsc_dVm, dLvsc_dPfpvsc, dLvsc_dPfnvsc, dLvsc_dPtvsc, dLvsc_dQtvsc, dLvsc_dPfhvdc, dLvsc_dPthvdc,
        dLvsc_dQfhvdc, dLvsc_dQthvdc, dLvsc_dm, dLvsc_dtau,

        dIvsc_dVa, dIvsc_dVm, dIvsc_dPfpvsc, dIvsc_dPfnvsc, dIvsc_dPtvsc, dIvsc_dQtvsc, dIvsc_dPfhvdc, dIvsc_dPthvdc,
        dIvsc_dQfhvdc, dIvsc_dQthvdc, dIvsc_dm, dIvsc_dtau,

        dImax_dVa, dImax_dVm, dImax_dPfpvsc, dImax_dPfnvsc, dImax_dPtvsc, dImax_dQtvsc, dImax_dPfhvdc, dImax_dPthvdc,
        dImax_dQfhvdc, dImax_dQthvdc, dImax_dm, dImax_dtau,

        dLhvdc_dVa, dLhvdc_dVm, dLhvdc_dPfpvsc, dLhvdc_dPfnvsc, dLhvdc_dPtvsc, dLhvdc_dQtvsc, dLhvdc_dPfhvdc,
        dLhvdc_dPthvdc,
        dLhvdc_dQfhvdc, dLhvdc_dQthvdc, dLhvdc_dm, dLhvdc_dtau,

        dInjhvdc_dVa, dInjhvdc_dVm, dInjhvdc_dPfpvsc, dInjhvdc_dPfnvsc, dInjhvdc_dPtvsc, dInjhvdc_dQtvsc,
        dInjhvdc_dPfhvdc,
        dInjhvdc_dPthvdc, dInjhvdc_dQfhvdc, dInjhvdc_dQthvdc, dInjhvdc_dm, dInjhvdc_dtau,

        dPf_dVa, dPf_dVm, dPf_dPfpvsc, dPf_dPfnvsc, dPf_dPtvsc, dPf_dQtvsc, dPf_dPfhvdc, dPf_dPthvdc, dPf_dQfhvdc,
        dPf_dQthvdc, dPf_dm, dPf_dtau,

        dPt_dVa, dPt_dVm, dPt_dPfpvsc, dPt_dPfnvsc, dPt_dPtvsc, dPt_dQtvsc, dPt_dPfhvdc, dPt_dPthvdc, dPt_dQfhvdc,
        dPt_dQthvdc, dPt_dm, dPt_dtau,

        dQf_dVa, dQf_dVm, dQf_dPfpvsc, dQf_dPfnvsc, dQf_dPtvsc, dQf_dQtvsc, dQf_dPfhvdc, dQf_dPthvdc, dQf_dQfhvdc,
        dQf_dQthvdc, dQf_dm, dQf_dtau,

        dQt_dVa, dQt_dVm, dQt_dPfpvsc, dQt_dPfnvsc, dQt_dPtvsc, dQt_dQtvsc, dQt_dPfhvdc, dQt_dPthvdc, dQt_dQfhvdc,
        dQt_dQthvdc, dQt_dm, dQt_dtau

    ], n_rows=11, n_cols=12)

    return J


@njit(cache=True)
def calcSf(k: IntVec, V: CxVec, F: IntVec, T: IntVec,
           R: Vec, X: Vec, G: Vec, B: Vec, m: Vec, tau: Vec, vtap_f: Vec, vtap_t: Vec):
    """
    Compute Sf for pi branches
    :param k:
    :param V:
    :param F:
    :param T:
    :param R:
    :param X:
    :param G:
    :param B:
    :param m:
    :param tau:
    :param vtap_f:
    :param vtap_t:
    :return:
    """
    ys = 1.0 / (R[k] + 1.0j * X[k] + 1e-20)  # series admittance
    bc2 = (G[k] + 1j * B[k]) / 2.0  # shunt admittance
    yff = (ys + bc2) / (m[k] * m[k] * vtap_f[k] * vtap_f[k])
    yft = -ys / (m[k] * np.exp(-1.0j * tau[k]) * vtap_f[k] * vtap_t[k])

    Vf = V[F[k]]
    Vt = V[T[k]]

    # Sf_cbr = (np.power(Vf, 2.0) * np.conj(yff) + Vf * Vt * np.conj(yft))
    If_cbr = Vf * yff + Vt * yft
    Sf_cbr = Vf * np.conj(If_cbr)

    return Sf_cbr


@njit(cache=True)
def calcSt(k: IntVec, V: CxVec, F: IntVec, T: IntVec,
           R: Vec, X: Vec, G: Vec, B: Vec, m: Vec, tau: Vec, vtap_f: Vec, vtap_t: Vec):
    """
    Compute St for pi branches
    :param k:
    :param V:
    :param F:
    :param T:
    :param R:
    :param X:
    :param G:
    :param B:
    :param m:
    :param tau:
    :param vtap_f:
    :param vtap_t:
    :return:
    """
    ys = 1.0 / (R[k] + 1.0j * X[k] + 1e-20)  # series admittance
    bc2 = (G[k] + 1j * B[k]) / 2.0  # shunt admittance

    ytf = -ys / (m[k] * np.exp(1.0j * tau[k]) * vtap_t[k] * vtap_f[k])
    ytt = (ys + bc2) / (vtap_t[k] * vtap_t[k])

    Vf = V[F[k]]
    Vt = V[T[k]]

    It_cbr = Vt * ytt + Vf * ytf
    St_cbr = Vt * np.conj(It_cbr)

    # St_cbr = (np.power(Vt, 2.0) * np.conj(ytt) + Vt * Vf * np.conj(ytf))

    return St_cbr


@njit(cache=True)
def calc_flows_summation_per_bus(nbus: int,
                                 F_br: IntVec, T_br: IntVec, Sf_br: CxVec, St_br: CxVec,
                                 F_hvdc: IntVec, T_hvdc: IntVec, Sf_hvdc: CxVec, St_hvdc: CxVec,
                                 Fdcp_vsc: IntVec, Fdcn_vsc: IntVec, T_vsc: IntVec,
                                 Pfp_vsc: Vec, Pfn_vsc: Vec, St_vsc: CxVec) -> CxVec:
    """
    Summation of magnitudes per bus (complex)
    Includes everything: VSCs, HVDCs, and all 
    traditional branches (lines and controllable transformers)
    :param nbus:
    :param F_br:
    :param T_br:
    :param Sf_br:
    :param St_br:
    :param F_hvdc:
    :param T_hvdc:
    :param Sf_hvdc:
    :param St_hvdc:
    :param Fdcp_vsc:
    :param Fdcn_vsc:
    :param T_vsc:
    :param Pfp_vsc:
    :param Pfn_vsc:
    :param St_vsc:
    :return:
    """

    res = np.zeros(nbus, dtype=np.complex128)

    # Add branches
    for i in range(len(F_br)):
        res[F_br[i]] += Sf_br[i]
        res[T_br[i]] += St_br[i]

    # Add HVDC
    for i in range(len(F_hvdc)):
        res[F_hvdc[i]] += Sf_hvdc[i]
        res[T_hvdc[i]] += St_hvdc[i]

    # Add VSC with its 3 terminals
    for i in range(len(Fdcp_vsc)):
        res[Fdcp_vsc[i]] += Pfp_vsc[i]

        if Fdcn_vsc[i] > -1:
            res[Fdcn_vsc[i]] += Pfn_vsc[i]

        res[T_vsc[i]] += St_vsc[i]

    return res


@njit(cache=True)
def calc_flows_active_branch_per_bus(nbus: int,
                                     F_hvdc: IntVec, T_hvdc: IntVec, Sf_hvdc: CxVec, St_hvdc: CxVec,
                                     Fdcp_vsc: IntVec, Fdcn_vsc: IntVec, T_vsc: IntVec,
                                     Pfp_vsc: Vec, Pfn_vsc: Vec, St_vsc: CxVec) -> CxVec:
    """
    Summation of magnitudes per bus (complex)
    Used to add effects of VSCs and HVDCs to 
    the traditional branches (lines and controllable transformers)
    :param nbus:
    :param F_hvdc:
    :param T_hvdc:
    :param Sf_hvdc:
    :param St_hvdc:
    :param Fdcp_vsc:
    :param Fdcn_vsc:
    :param T_vsc:
    :param Pfp_vsc:
    :param Pfn_vsc:
    :param St_vsc:
    :return:
    """

    res = np.zeros(nbus, dtype=np.complex128)

    # Add HVDC
    for i in range(len(F_hvdc)):
        res[F_hvdc[i]] += Sf_hvdc[i]
        res[T_hvdc[i]] += St_hvdc[i]

    # Add VSC
    for i in range(len(Fdcp_vsc)):
        res[Fdcp_vsc[i]] += Pfp_vsc[i]

        if Fdcn_vsc[i] > -1:
            res[Fdcn_vsc[i]] += Pfn_vsc[i]

        res[T_vsc[i]] += St_vsc[i]

    return res


def calc_autodiff_jacobian(func: Callable[[Vec], Vec],
                           x: Vec,
                           sparsity: CscTuple,
                           h: float = 1e-8) -> CscTuple:
    """
    Compute a sparse finite-difference Jacobian using column coloring.

    Columns with disjoint residual support are perturbed together. The values
    remain finite differences of ``func``; ``sparsity`` supplies only the
    structural dependency contract.

    :param func: function accepting a vector x and args, and returning either a vector or a
                 tuple where the first argument is a vector and the second.
    :param x: Point at which to evaluate the Jacobian (numpy array).
    :param sparsity: Complete structural Jacobian pattern.
    :param h: Small step for finite difference.
    :return: Jacobian matrix as a CscTuple matrix.
    """
    nx: int = len(x)
    f0: Vec = func(x)
    n_rows: int = len(f0)
    structural_matrix: csc_matrix = mat_to_scipy(sparsity).copy()
    structural_matrix.data = np.ones(structural_matrix.nnz, dtype=float)
    conflict_matrix: csc_matrix = (structural_matrix.T @ structural_matrix).tocsc()
    column_colors: IntVec = np.full(nx, -1, dtype=int)
    used_color_stamp: IntVec = np.full(nx, -1, dtype=int)
    color_count: int = 0

    # Alex review required: accelerate static SC finite differences from the complete residual dependency pattern.
    column_index: int
    for column_index in range(nx):
        data_index: int
        for data_index in range(
                conflict_matrix.indptr[column_index],
                conflict_matrix.indptr[column_index + 1]):
            conflicting_column: int = conflict_matrix.indices[data_index]
            conflicting_color: int = column_colors[conflicting_column]
            if conflicting_color >= 0:
                used_color_stamp[conflicting_color] = column_index
            else:
                pass

        selected_color: int = 0
        while selected_color < color_count and used_color_stamp[selected_color] == column_index:
            selected_color += 1
        if selected_color == color_count:
            color_count += 1
        else:
            pass
        column_colors[column_index] = selected_color

    jacobian_data: Vec = np.zeros(structural_matrix.nnz, dtype=float)
    color_index: int
    for color_index in range(color_count):
        color_columns: IntVec = np.where(column_colors == color_index)[0]
        x_plus_h: Vec = np.copy(x)
        x_plus_h[color_columns] += h
        f_plus_h: Vec = func(x_plus_h)
        finite_difference: Vec = (f_plus_h - f0) / h

        for column_index in color_columns:
            column_start: int = structural_matrix.indptr[column_index]
            column_end: int = structural_matrix.indptr[column_index + 1]
            structural_rows: IntVec = structural_matrix.indices[column_start:column_end]
            jacobian_data[column_start:column_end] = finite_difference[structural_rows]

    jacobian: csc_matrix = csc_matrix(
        (
            jacobian_data,
            structural_matrix.indices.copy(),
            structural_matrix.indptr.copy(),
        ),
        shape=(n_rows, nx),
    )
    return scipy_to_mat(jacobian)


class PfAcDcWithNegativePolesSc(PfFormulationTemplate):

    __slots__ = (
        "nc",
        "logger",
        "V0",
        "S0",
        "I0",
        "Y0",
        "St_vsc_pf",
        "Pfp_vsc_pf",
        "Pfn_vsc_pf",
        "Qmin",
        "Qmax",
        "sc_async_gen_q_mask",
        "sc_async_gen_q_prefault",
        "bus_types",
        "bus_grounded",
        "is_p_controlled",
        "is_q_controlled",
        "is_vm_controlled",
        "is_va_controlled",
        "u_cbr_m",
        "u_cbr_tau",
        "u_cbr_m_tau",
        "k_cbr_pf",
        "k_cbr_pt",
        "k_cbr_qf",
        "k_cbr_qt",
        "cbr_pf_set",
        "cbr_pt_set",
        "cbr_qf_set",
        "cbr_qt_set",
        "u_vsc_pfp",
        "u_vsc_pfn",
        "u_vsc_pt",
        "u_vsc_qt",
        "u_vsc_fault_pt",
        "u_vsc_fault_qt",
        "lcc_indices",
        "lcc_alpha",
        "lcc_overlap",
        "lcc_voltage_rows",
        "lcc_current_rows",
        "lcc_power_rows",
        "lcc_firing_rows",
        "lcc_extinction_rows",
        "lcc_margin_current_rows",
        "lcc_margin_power_rows",
        "lcc_return_rows",
        "lcc_source_return_rows",
        "lcc_control_source",
        "lcc_effective_control",
        "lcc_voltage_derivative_rows",
        "lcc_current_derivative_rows",
        "lcc_angle_control_sign",
        "lcc_original_control",
        "lcc_original_order",
        "lcc_margin_source",
        "lcc_vm_columns",
        "lcc_current_columns",
        "lcc_reactive_columns",
        "k_vsc_pfp",
        "k_vsc_pfn",
        "k_vsc_i",
        "k_vsc_pt",
        "k_vsc_qt",
        "k_vsc_has_dc_n",
        "vsc_pfp_set",
        "vsc_pfn_set",
        "vsc_i_set",
        "vsc_pt_set",
        "vsc_qt_set",
        "hvdc_droop_idx",
        "i_u_vm",
        "i_u_va",
        "i_k_p",
        "i_k_q",
        "Pfp_vsc",
        "Pfn_vsc",
        "Pt_vsc",
        "Qt_vsc",
        "Pf_hvdc",
        "Qf_hvdc",
        "Pt_hvdc",
        "Qt_hvdc",
        "m",
        "tau",
        "adm",
        "buses_with_discrete_shunts_control",
        "shunt_step",
    )

    def __init__(self, V0: CxVec, S0: CxVec, I0: CxVec, Y0: CxVec, St_vsc_pf: CxVec,
                 Pfp_vsc_pf: Vec | None,
                 Pfn_vsc_pf: Vec | None,
                 Qmin: Vec, Qmax: Vec,
                 nc: NumericalCircuit,
                 options: PowerFlowOptions,
                 logger: Logger,
                 sc_async_gen_q_mask: Vec | None = None,
                 sc_async_gen_q_prefault: Vec | None = None):
        """
        Constructor
        :param V0: Initial voltage solution
        :param S0: Set power injections
        :param I0: Set current injections
        :param Y0: Set admittance injections
        :param St_vsc_pf: Converters St coming from a previous power flow
        :param Pfp_vsc_pf: Converters Pfp coming from a previous power flow
        :param Pfn_vsc_pf: Converters Pfn coming from a previous power flow
        :param nc: NumericalCircuit
        :param options: PowerFlowOptions
        :param logger: Logger (modified in-place)
        """
        PfFormulationTemplate.__init__(self, V0=V0, options=options)

        self.nc: NumericalCircuit = nc

        self.logger: Logger = logger

        self.V0: CxVec = V0
        self.S0: CxVec = S0
        self.I0: CxVec = I0
        # We move Y0 to Ybus diagonal to improve convergence, so self.Y0 set to zeros
        self.Y0: CxVec = np.zeros_like(Y0)
        self.St_vsc_pf: CxVec = St_vsc_pf
        self.Pfp_vsc_pf: Vec = np.zeros(nc.converter_data.nelm) if Pfp_vsc_pf is None else Pfp_vsc_pf
        self.Pfn_vsc_pf: Vec = np.zeros(nc.converter_data.nelm) if Pfn_vsc_pf is None else Pfn_vsc_pf
        if sc_async_gen_q_mask is None:
            self.sc_async_gen_q_mask = np.zeros(nc.generator_data.nelm, dtype=bool)
        else:
            self.sc_async_gen_q_mask = sc_async_gen_q_mask.astype(bool)

        if sc_async_gen_q_prefault is None:
            self.sc_async_gen_q_prefault = np.zeros(nc.generator_data.nelm, dtype=float)
        else:
            self.sc_async_gen_q_prefault = sc_async_gen_q_prefault

        self.Qmin = Qmin
        self.Qmax = Qmax

        # Indices ------------------------------------------------------------------------------------------------------

        # Bus indices (initial values)
        self.bus_types = nc.bus_data.bus_types.copy()
        self.bus_grounded = nc.bus_data.is_grounded.copy()
        self.is_p_controlled = nc.bus_data.is_p_controlled.copy()
        self.is_q_controlled = nc.bus_data.is_q_controlled.copy()
        self.is_vm_controlled = nc.bus_data.is_vm_controlled.copy()
        self.is_va_controlled = nc.bus_data.is_va_controlled.copy()

        # Fill controllable Branch Indices
        self.u_cbr_m = np.zeros(0, dtype=int)
        self.u_cbr_tau = np.zeros(0, dtype=int)
        self.u_cbr_m_tau = np.zeros(0, dtype=int)

        self.k_cbr_pf = np.zeros(0, dtype=int)
        self.k_cbr_pt = np.zeros(0, dtype=int)
        self.k_cbr_qf = np.zeros(0, dtype=int)
        self.k_cbr_qt = np.zeros(0, dtype=int)
        self.cbr_pf_set = np.zeros(0, dtype=float)
        self.cbr_pt_set = np.zeros(0, dtype=float)
        self.cbr_qf_set = np.zeros(0, dtype=float)
        self.cbr_qt_set = np.zeros(0, dtype=float)

        self._set_branch_control_indices()

        # Fill VSC Indices
        self.u_vsc_pfp = np.zeros(0, dtype=int)
        self.u_vsc_pfn = np.zeros(0, dtype=int)
        self.u_vsc_pt = np.zeros(0, dtype=int)
        self.u_vsc_qt = np.zeros(0, dtype=int)
        self.u_vsc_fault_pt = np.zeros(0, dtype=int)
        self.u_vsc_fault_qt = np.zeros(0, dtype=int)
        self.lcc_indices = np.zeros(0, dtype=int)
        self.k_vsc_pfp = np.zeros(0, dtype=int)
        self.k_vsc_pfn = np.zeros(0, dtype=int)
        self.k_vsc_pt = np.zeros(0, dtype=int)
        self.k_vsc_qt = np.zeros(0, dtype=int)
        self.k_vsc_i = np.zeros(0, dtype=int)
        self.vsc_pfp_set = np.zeros(0, dtype=float)
        self.vsc_pfn_set = np.zeros(0, dtype=float)
        self.vsc_pt_set = np.zeros(0, dtype=float)
        self.vsc_qt_set = np.zeros(0, dtype=float)
        self.vsc_i_set = np.zeros(0, dtype=float)
        self.k_vsc_has_dc_n = np.zeros(0, dtype=int)
        self._set_vsc_control_indices()

        self.lcc_alpha: Vec = np.where(nc.converter_data.lcc_mode[self.lcc_indices] > 0,
                                       np.deg2rad(15.0), np.deg2rad(150.0))
        self.lcc_overlap: Vec = np.full(len(self.lcc_indices), np.deg2rad(10.0))
        self.lcc_original_control: IntVec = nc.converter_data.lcc_control.copy()
        self.lcc_original_order: Vec = nc.converter_data.lcc_setpoint.copy()
        self.lcc_margin_source: IntVec = np.full(nc.converter_data.nelm, -1, dtype=int)

        # Fill HVDC Indices
        self.hvdc_droop_idx = np.zeros(0, dtype=int)
        self._set_hvdc_control_indices()

        # Alter bus indices after all other index initializations
        self.i_u_vm = np.zeros(0, dtype=int)
        self.i_u_va = np.zeros(0, dtype=int)
        self.i_k_p = np.zeros(0, dtype=int)
        self.i_k_q = np.zeros(0, dtype=int)
        self._set_bus_control_indices()
        self._set_lcc_control_maps()

        # Unknowns -----------------------------------------------------------------------------------------------------
        # Va and Vm are set at the parent
        self.Pfp_vsc = np.zeros(nc.converter_data.nelm)
        self.Pfn_vsc = np.zeros(nc.converter_data.nelm)
        self.Pt_vsc = np.zeros(nc.converter_data.nelm)
        self.Qt_vsc = np.zeros(nc.converter_data.nelm)
        self.Pf_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.Qf_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.Pt_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.Qt_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.m = self.nc.active_branch_data.tap_module[self.u_cbr_m]
        self.tau = self.nc.active_branch_data.tap_angle[self.u_cbr_tau]

        # set the VSC set-points
        self.Pfp_vsc[self.k_vsc_pfp] = self.vsc_pfp_set / self.nc.Sbase
        self.Pfn_vsc[self.k_vsc_pfn] = self.vsc_pfn_set / self.nc.Sbase
        self.Pt_vsc[self.k_vsc_pt] = self.vsc_pt_set / self.nc.Sbase
        self.Qt_vsc[self.k_vsc_qt] = self.vsc_qt_set / self.nc.Sbase
        self._set_fault_vsc_power_flow_guess()
        if len(self.lcc_indices) > 0:
            for lcc_i in self.lcc_indices:
                pf_idx = self.nc.converter_data.original_idx[lcc_i]
                st_pf = self.St_vsc_pf[pf_idx] / self.nc.Sbase
                self.Pt_vsc[lcc_i] = st_pf.real
                self.Qt_vsc[lcc_i] = st_pf.imag
                self.Pfp_vsc[lcc_i] = self.Pfp_vsc_pf[pf_idx] / self.nc.Sbase
                self.Pfn_vsc[lcc_i] = self.Pfn_vsc_pf[pf_idx] / self.nc.Sbase
        else:
            pass

        # Admittance ---------------------------------------------------------------------------------------------------
        self.adm = compute_admittances_fast(
            nbus=self.nc.bus_data.nbus,
            R=self.nc.passive_branch_data.R,
            X=self.nc.passive_branch_data.X,
            G=self.nc.passive_branch_data.G,
            B=self.nc.passive_branch_data.B,
            tap_module=expand(self.nc.nbr, self.m, self.u_cbr_m, 1.0),
            vtap_f=self.nc.passive_branch_data.virtual_tap_f,
            vtap_t=self.nc.passive_branch_data.virtual_tap_t,
            tap_angle=expand(self.nc.nbr, self.tau, self.u_cbr_tau, 0.0),
            F=self.nc.passive_branch_data.F,
            T=self.nc.passive_branch_data.T,
            Yshunt_bus=self.nc.get_Yshunt_bus_pu() + Y0,
        )
        self.adm.initialize_update()  # allows mega fast matrix updates

        if self.options.verbose > 1:
            print("Ybus\n", self.adm.Ybus.toarray())

        # Discrete shunts stay frozen during short-circuit events. Their prefault admittance is already in Ybus.
        self.buses_with_discrete_shunts_control: List[Tuple[int, int]] = list()
        self.shunt_step = self.nc.shunt_data.step.copy()

    def _compute_sc_asynchronous_generator_q_per_bus(self, V: CxVec) -> Vec:
        """
        Dynamic Q for asynchronous generators that could not be represented by a Norton short-circuit impedance.
        """
        q_per_bus = np.zeros(self.nc.bus_data.nbus, dtype=float)

        for gen_idx, use_dynamic_q in enumerate(self.sc_async_gen_q_mask):
            bus_idx = self.nc.generator_data.bus_idx[gen_idx]

            if (use_dynamic_q
                    and self.nc.generator_data.active[gen_idx]
                    and bus_idx > -1
                    and self.nc.generator_data.tpe_int[gen_idx] == GeneratorType.Asynchronous.idx()):
                try:
                    q = asynchronous_gen_q(u=V[bus_idx],
                                           Rs=self.nc.generator_data.Rs[gen_idx],
                                           Xs=self.nc.generator_data.Xs[gen_idx],
                                           Xm=self.nc.generator_data.Xm[gen_idx],
                                           Rr=self.nc.generator_data.Rr[gen_idx],
                                           Xr=self.nc.generator_data.Xr[gen_idx],
                                           P=self.nc.generator_data.p[gen_idx],
                                           Sr=self.nc.generator_data.snom[gen_idx])
                except ValueError:
                    vpf = abs(self.V0[bus_idx])
                    scale = abs(V[bus_idx]) ** 2 / (vpf * vpf + 1e-20)
                    q = self.sc_async_gen_q_prefault[gen_idx] * scale

                q_per_bus[bus_idx] += q

        return q_per_bus

    def _fault_vsc_power(self, vsc_i: int, voltage: complex) -> complex:
        """Evaluate the existing local fault map in terminal-power convention."""
        ac_bus = self.nc.converter_data.T[vsc_i]
        vpf = abs(self.V0[ac_bus])
        if self.nc.converter_data.fault_control_int[vsc_i] == ConverterFaultControlType.WECC_WT_Type_4B.idx():
            p, q = wecc_wt_type_4b(
                V_measured=voltage,
                Vpf=vpf,
                St_vsc_pf=self.St_vsc_pf[self.nc.converter_data.original_idx[vsc_i]],
                S_base_vg=self.nc.Sbase,
                S_rated_vsc=self.nc.converter_data.rates[vsc_i],
                vblkl=self.nc.converter_data.min_ac_voltage[vsc_i])
            return complex(p, q)

        # Standard fault behavior: freeze the prefault converter admittance.
        scale = abs(voltage) ** 2 / (vpf * vpf + 1e-20)
        return self.St_vsc_pf[self.nc.converter_data.original_idx[vsc_i]] / self.nc.Sbase * scale

    def _set_fault_vsc_power_flow_guess(self) -> None:
        """
        Initialize fault-controlled VSC P/Q unknowns from the prefault power-flow solution.
        """
        for vsc_i in self.u_vsc_pt:
            if (self.nc.converter_data.control1_int[vsc_i] == ConverterControlType.Fault1.idx()
                    and self.nc.converter_data.control2_int[vsc_i] == ConverterControlType.Fault2.idx()):
                pf_idx = self.nc.converter_data.original_idx[vsc_i]
                st_pf = self.St_vsc_pf[pf_idx] / self.nc.Sbase
                self.Pt_vsc[vsc_i] = st_pf.real
                self.Qt_vsc[vsc_i] = st_pf.imag
                self.Pfp_vsc[vsc_i] = self.Pfp_vsc_pf[pf_idx] / self.nc.Sbase
                self.Pfn_vsc[vsc_i] = self.Pfn_vsc_pf[pf_idx] / self.nc.Sbase

    def _update_Qlim_indices(self, i_u_vm: IntVec, i_k_q: IntVec) -> None:
        """
        Update the indices due to applying Q limits
        :param i_u_vm: Indices of unknown voltage magnitudes
        :param i_k_q: Indices of Q controlled buses
        """
        self.i_u_vm = i_u_vm
        self.i_k_q = i_k_q

    def _set_bus_control_indices(self) -> None:
        """
        Analyze the bus indices from the boolean marked arrays
        """
        if len(self.lcc_indices) > 0:
            lcc_returns: IntVec = self.lcc_indices[self.nc.converter_data.F_dcn[self.lcc_indices] > -1]
            self.u_vsc_pfp = np.r_[self.u_vsc_pfp, self.lcc_indices].astype(int)
            self.u_vsc_pt = np.r_[self.u_vsc_pt, self.lcc_indices].astype(int)
            self.u_vsc_qt = np.r_[self.u_vsc_qt, self.lcc_indices].astype(int)
            self.u_vsc_pfn = np.r_[self.u_vsc_pfn, lcc_returns].astype(int)
            self.k_vsc_has_dc_n = np.r_[self.k_vsc_has_dc_n, lcc_returns].astype(int)
        else:
            pass
        mode: IntVec = self.nc.converter_data.lcc_mode
        self.u_vsc_fault_pt = self.u_vsc_pt[mode[self.u_vsc_pt] == 0]
        self.u_vsc_fault_qt = self.u_vsc_qt[mode[self.u_vsc_qt] == 0]
        self.i_u_vm = np.where(self.is_vm_controlled == 0)[0]
        self.i_u_va = np.where(self.is_va_controlled == 0)[0]
        self.i_k_p = np.where(self.is_p_controlled == 1)[0]
        self.i_k_q = np.where(self.is_q_controlled == 1)[0]

    def _set_lcc_control_maps(self) -> None:
        """Precompute LCC residual row selections and Jacobian column maps."""
        self.lcc_vm_columns = np.full(self.nc.nbus, -1, dtype=np.int64)
        self.lcc_current_columns = np.full(self.nc.converter_data.nelm, -1, dtype=np.int64)
        self.lcc_reactive_columns = np.full(self.nc.converter_data.nelm, -1, dtype=np.int64)
        self.lcc_vm_columns[self.i_u_vm] = np.arange(len(self.i_u_vm))
        self.lcc_current_columns[self.u_vsc_pfp] = np.arange(len(self.u_vsc_pfp))
        self.lcc_reactive_columns[self.u_vsc_qt] = np.arange(len(self.u_vsc_qt))

        data = self.nc.converter_data
        controls: IntVec = data.lcc_control[self.lcc_indices]
        sources: IntVec = self.lcc_margin_source[self.lcc_indices]
        local: BoolVec = sources < 0
        self.lcc_voltage_rows = np.where(local & (controls == LccControlType.DcVoltage.idx()))[0]
        self.lcc_current_rows = np.where(local & (controls == LccControlType.DcCurrent.idx()))[0]
        self.lcc_power_rows = np.where(local & (controls == LccControlType.DcPower.idx()))[0]
        self.lcc_firing_rows = np.where(local & (controls == LccControlType.FiringAngle.idx()))[0]
        self.lcc_extinction_rows = np.where(local & (controls == LccControlType.ExtinctionAngle.idx()))[0]
        remote_rows: IntVec = np.where(~local)[0]
        remote_controls: IntVec = self.lcc_original_control[sources[remote_rows]]
        self.lcc_margin_current_rows = remote_rows[remote_controls == LccControlType.DcCurrent.idx()]
        self.lcc_margin_power_rows = remote_rows[remote_controls == LccControlType.DcPower.idx()]
        self.lcc_return_rows = np.where(data.F_dcn[self.lcc_indices] >= 0)[0]
        self.lcc_control_source = self.lcc_indices.copy()
        self.lcc_control_source[remote_rows] = sources[remote_rows]
        self.lcc_source_return_rows = np.where(data.F_dcn[self.lcc_control_source] >= 0)[0]
        self.lcc_effective_control = controls.copy()
        self.lcc_effective_control[remote_rows] = remote_controls
        self.lcc_voltage_derivative_rows = np.sort(np.concatenate((
            self.lcc_voltage_rows, self.lcc_power_rows, self.lcc_margin_power_rows)))
        self.lcc_current_derivative_rows = np.sort(np.concatenate((
            self.lcc_current_rows, self.lcc_power_rows, self.lcc_margin_current_rows, self.lcc_margin_power_rows)))
        self.lcc_angle_control_sign = np.zeros(len(self.lcc_indices))
        self.lcc_angle_control_sign[self.lcc_firing_rows] = 1.0
        self.lcc_angle_control_sign[self.lcc_extinction_rows] = -1.0

    def _set_branch_control_indices(self) -> None:
        """
        Analyze the control branches and compute the indices
        """
        # Controllable Branch Indices
        u_cbr_m = list()
        u_cbr_tau = list()
        k_cbr_pf = list()
        k_cbr_pt = list()
        k_cbr_qf = list()
        k_cbr_qt = list()
        cbr_pf_set = list()
        cbr_pt_set = list()
        cbr_qf_set = list()
        cbr_qt_set = list()

        original_to_island_bus_dict: Dict[int, int] = self.nc.bus_data.get_original_to_island_bus_dict()

        # CONTROLLABLE BRANCH LOOP
        for k in range(self.nc.passive_branch_data.nelm):

            ctrl_m = self.nc.active_branch_data.tap_module_control_mode[k]
            ctrl_tau = self.nc.active_branch_data.tap_phase_control_mode[k]

            # analyze tap-module controls
            if ctrl_m == TapModuleControl.Vm.idx():

                # Every bus controlled by m has to become a PQV bus
                bus_idx: int = int(self.nc.active_branch_data.tap_controlled_buses[k])
                island_bus_idx = original_to_island_bus_dict.get(bus_idx, None)
                # self.is_p_controlled[bus_idx] = True
                # self.is_q_controlled[bus_idx] = True
                if island_bus_idx is not None:
                    if not self.is_vm_controlled[island_bus_idx]:
                        self.is_vm_controlled[island_bus_idx] = True
                        u_cbr_m.append(k)
                else:
                    self.logger.add_error("Controlled bus index outside of the island, skipping control",
                                          device=self.nc.passive_branch_data.idtag[k])

            elif ctrl_m == TapModuleControl.Qf.idx():
                u_cbr_m.append(k)
                k_cbr_qf.append(k)
                cbr_qf_set.append(self.nc.active_branch_data.Qset[k])

            elif ctrl_m == TapModuleControl.Qt.idx():
                u_cbr_m.append(k)
                k_cbr_qt.append(k)
                cbr_qt_set.append(self.nc.active_branch_data.Qset[k])

            elif ctrl_m == TapModuleControl.fixed.idx():
                # bus_idx = self.nc.active_branch_data.tap_controlled_buses[k]
                # self.is_vm_controlled[bus_idx] = False
                # self.m[k] = self.nc.active_branch_data.tap_module[k]
                pass

            else:
                raise Exception(f"Unknown tap phase module mode {ctrl_m}")

            # analyze tap-phase controls
            if ctrl_tau == TapPhaseControl.Pf.idx():
                u_cbr_tau.append(k)
                k_cbr_pf.append(k)
                cbr_pf_set.append(self.nc.active_branch_data.Pset[k])

            elif ctrl_tau == TapPhaseControl.Pt.idx():
                u_cbr_tau.append(k)
                k_cbr_pt.append(k)
                cbr_pt_set.append(self.nc.active_branch_data.Pset[k])

            elif ctrl_tau == TapPhaseControl.fixed.idx():
                # self.tau[k] = self.nc.active_branch_data.tap_angle[k]
                pass

            else:
                raise Exception(f"Unknown tap phase control mode {ctrl_tau}")

        self.u_cbr_m = np.array(u_cbr_m, dtype=int)
        self.u_cbr_tau = np.array(u_cbr_tau, dtype=int)
        self.u_cbr_m_tau = np.unique(np.r_[u_cbr_m, u_cbr_tau]).astype(int)

        self.k_cbr_pf = np.array(k_cbr_pf, dtype=int)
        self.k_cbr_pt = np.array(k_cbr_pt, dtype=int)
        self.k_cbr_qf = np.array(k_cbr_qf, dtype=int)
        self.k_cbr_qt = np.array(k_cbr_qt, dtype=int)

        self.cbr_pf_set = np.array(cbr_pf_set, dtype=float)
        self.cbr_pt_set = np.array(cbr_pt_set, dtype=float)
        self.cbr_qf_set = np.array(cbr_qf_set, dtype=float)
        self.cbr_qt_set = np.array(cbr_qt_set, dtype=float)

    def _set_vsc_control_indices(self) -> None:
        """
        Analyze the control branches and compute the indices
        :return: None
        """

        # VSC Indices
        u_vsc_pfp = list()
        u_vsc_pfn = list()
        u_vsc_pt = list()
        u_vsc_qt = list()
        k_vsc_pfp = list()
        k_vsc_pfn = list()
        k_vsc_pt = list()
        k_vsc_qt = list()
        k_vsc_i = list()
        vsc_pfp_set = list()
        vsc_pfn_set = list()
        vsc_pt_set = list()
        vsc_qt_set = list()
        vsc_i_set = list()
        k_vsc_has_dc_n = list()

        self.lcc_indices = np.where((self.nc.converter_data.active != 0)
                                    & (self.nc.converter_data.lcc_mode != 0))[0]
        # VSC LOOP
        for k in range(self.nc.converter_data.nelm):

            if self.nc.converter_data.active[k] and self.nc.converter_data.lcc_mode[k] == 0:

                if self.nc.converter_data.F_dcn[k] > -1:
                    k_vsc_has_dc_n.append(k)

                control1 = self.nc.converter_data.control1_int[k]
                control2 = self.nc.converter_data.control2_int[k]
                assert control1 != control2, f"VSC control types must be different for VSC indexed at {k}"

                control1_magnitude = self.nc.converter_data.control1_val[k]
                control2_magnitude = self.nc.converter_data.control2_val[k]

                control1_bus_device = self.nc.converter_data.control1_bus_idx[k]
                control2_bus_device = self.nc.converter_data.control2_bus_idx[k]

                control1_branch_device = self.nc.converter_data.control1_branch_idx[k]
                control2_branch_device = self.nc.converter_data.control2_branch_idx[k]

                """    

                Vm_dc = 'Vm_dc'
                Vm_ac = 'Vm_ac'
                Va_ac = 'Va_ac'
                Qac = 'Q_ac'
                Pdc = 'P_dc'
                Pac = 'P_ac'
                Imax = 'Imax'
                """
                if control1 == ConverterControlType.Fault1.idx() and control2 == ConverterControlType.Fault2.idx():
                    u_vsc_pfp.append(k)
                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Vm_dc.idx():
                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Vm_ac.idx():
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Va_ac.idx():
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif (control1 == ConverterControlType.Vm_dc.idx()
                      and (control2 == ConverterControlType.Qac.idx()
                           or control2 == ConverterControlType.Q_droop.idx())):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_pt.append(control2_branch_device)

                        k_vsc_qt.append(control2_branch_device)

                        vsc_qt_set.append(control2_magnitude)

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Pdc.idx():
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pt.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)

                        k_vsc_pfp.append(control2_branch_device)

                        vsc_pfp_set.append(control2_magnitude)

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Pac.idx():
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)

                        u_vsc_qt.append(control2_branch_device)

                        k_vsc_pt.append(control2_branch_device)

                        vsc_pt_set.append(control2_magnitude)

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Imax.idx():
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)

                        u_vsc_pt.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        k_vsc_i.append(control2_branch_device)

                        vsc_i_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Vm_dc.idx()):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Vm_ac.idx()):
                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Va_ac.idx()):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Qac.idx()):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_pt.append(control2_branch_device)

                        k_vsc_qt.append(control2_branch_device)
                        vsc_qt_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Pdc.idx()):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pt.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)

                        k_vsc_pfp.append(control2_branch_device)
                        vsc_pfp_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Pac.idx()):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        k_vsc_pt.append(control2_branch_device)
                        vsc_pt_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Vm_ac.idx()
                      and control2 == ConverterControlType.Imax.idx()):
                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_pt.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        k_vsc_i.append(control2_branch_device)

                        vsc_i_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and control2 == ConverterControlType.Vm_dc.idx()):
                    if control1_bus_device > -1:
                        self.is_va_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and control2 == ConverterControlType.Vm_ac.idx()):
                    if control1_bus_device > -1:
                        self.is_va_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and control2 == ConverterControlType.Va_ac.idx()):
                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and (control2 == ConverterControlType.Qac.idx()
                           or control2 == ConverterControlType.Q_droop.idx())):
                    if control1_bus_device > -1:
                        self.is_va_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_pt.append(control2_branch_device)

                        k_vsc_qt.append(control2_branch_device)
                        vsc_qt_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and control2 == ConverterControlType.Pdc.idx()):
                    if control1_bus_device > -1:
                        self.is_va_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pt.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)

                        k_vsc_pfp.append(control2_branch_device)
                        vsc_pfp_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and control2 == ConverterControlType.Pac.idx()):
                    if control1_bus_device > -1:
                        self.is_va_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        k_vsc_pt.append(control2_branch_device)
                        vsc_pt_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Va_ac.idx()
                      and control2 == ConverterControlType.Imax.idx()):
                    if control1_bus_device > -1:
                        self.is_va_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        pass
                    if control1_branch_device > -1:
                        pass
                    if control2_branch_device > -1:
                        u_vsc_pfp.append(control2_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control2_branch_device)
                        u_vsc_pt.append(control2_branch_device)
                        u_vsc_qt.append(control2_branch_device)

                        k_vsc_i.append(control2_branch_device)

                        vsc_i_set.append(control2_magnitude)

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and control2 == ConverterControlType.Vm_dc.idx()):
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_pt.append(control1_branch_device)

                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and control2 == ConverterControlType.Vm_ac.idx()):

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_pt.append(control1_branch_device)

                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and control2 == ConverterControlType.Va_ac.idx()):
                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_pt.append(control1_branch_device)

                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and (control2 == ConverterControlType.Qac.idx()
                           or control2 == ConverterControlType.Q_droop.idx())):
                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and control2 == ConverterControlType.Pdc.idx()):
                    if control1_branch_device > -1:

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_pt.append(control1_branch_device)
                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_pfp.append(control2_branch_device)
                        vsc_pfp_set.append(control2_magnitude)

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and control2 == ConverterControlType.Pac.idx()):
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_pt.append(control2_branch_device)
                        vsc_pt_set.append(control2_magnitude)

                elif ((control1 == ConverterControlType.Qac.idx()
                       or control1 == ConverterControlType.Q_droop.idx())
                      and control2 == ConverterControlType.Imax.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_pt.append(control1_branch_device)
                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_i.append(control2_branch_device)
                        vsc_i_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Pdc.idx()
                      and control2 == ConverterControlType.Vm_dc.idx()):

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pdc.idx()
                      and control2 == ConverterControlType.Vm_ac.idx()):

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pdc.idx()
                      and control2 == ConverterControlType.Va_ac.idx()):

                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pdc.idx()
                      and (control2 == ConverterControlType.Qac.idx()
                           or control2 == ConverterControlType.Q_droop.idx())):

                    if control1_branch_device > -1:
                        u_vsc_pt.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_qt.append(control2_branch_device)
                        vsc_qt_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Pdc.idx()
                      and control2 == ConverterControlType.Pdc.idx()):

                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif (control1 == ConverterControlType.Pdc.idx()
                      and control2 == ConverterControlType.Pac.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                        k_vsc_pt.append(control1_branch_device)
                        vsc_pt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pdc.idx()
                      and control2 == ConverterControlType.Imax.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_i.append(control2_branch_device)
                        vsc_i_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Pac.idx()
                      and control2 == ConverterControlType.Vm_dc.idx()):

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_pt.append(control1_branch_device)
                        vsc_pt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pac.idx()
                      and control2 == ConverterControlType.Vm_ac.idx()):

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                        self.is_q_controlled[control2_bus_device] = False
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)
                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_pt.append(control1_branch_device)
                        vsc_pt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pac.idx()
                      and control2 == ConverterControlType.Va_ac.idx()):

                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True
                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_pt.append(control1_branch_device)
                        vsc_pt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pac.idx()
                      and (control2 == ConverterControlType.Qac.idx()
                           or control2 == ConverterControlType.Q_droop.idx())):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        k_vsc_pt.append(control1_branch_device)
                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control2_magnitude)
                        vsc_pt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pac.idx()
                      and control2 == ConverterControlType.Pdc.idx()):

                    if control1_branch_device > -1:

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_pfp.append(control1_branch_device)
                        vsc_pfp_set.append(control1_magnitude)

                        k_vsc_pt.append(control1_branch_device)
                        vsc_pt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Pac.idx()
                      and control2 == ConverterControlType.Pac.idx()):

                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif (control1 == ConverterControlType.Pac.idx()
                      and control2 == ConverterControlType.Imax.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_pt.append(control1_branch_device)
                        vsc_pt_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_i.append(control2_branch_device)
                        vsc_i_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Imax.idx()
                      and control2 == ConverterControlType.Vm_dc.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_i.append(control1_branch_device)
                        vsc_i_set.append(control1_magnitude)

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True

                elif (control1 == ConverterControlType.Imax.idx()
                      and control2 == ConverterControlType.Vm_ac.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)
                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_i.append(control1_branch_device)
                        vsc_i_set.append(control1_magnitude)

                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True

                elif (control1 == ConverterControlType.Imax.idx()
                      and control2 == ConverterControlType.Va_ac.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_i.append(control1_branch_device)
                        vsc_i_set.append(control1_magnitude)

                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True

                elif (control1 == ConverterControlType.Imax.idx()
                      and (control2 == ConverterControlType.Qac.idx()
                           or control2 == ConverterControlType.Q_droop.idx())):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_pt.append(control1_branch_device)

                        k_vsc_i.append(control1_branch_device)
                        vsc_i_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_qt.append(control1_branch_device)
                        vsc_qt_set.append(control1_magnitude)

                elif (control1 == ConverterControlType.Imax.idx()
                      and control2 == ConverterControlType.Pdc.idx()):

                    if control1_branch_device > -1:

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_pt.append(control1_branch_device)
                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_i.append(control1_branch_device)
                        vsc_i_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_pfp.append(control2_branch_device)
                        vsc_pfp_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Imax.idx()
                      and control2 == ConverterControlType.Pac.idx()):

                    if control1_branch_device > -1:
                        u_vsc_pfp.append(control1_branch_device)

                        if self.nc.converter_data.F_dcn[k] > -1:
                            u_vsc_pfn.append(control1_branch_device)

                        u_vsc_qt.append(control1_branch_device)

                        k_vsc_i.append(control1_branch_device)
                        vsc_i_set.append(control1_magnitude)

                    if control2_branch_device > -1:
                        k_vsc_pt.append(control2_branch_device)
                        vsc_pt_set.append(control2_magnitude)

                elif (control1 == ConverterControlType.Imax.idx()
                      and control2 == ConverterControlType.Imax.idx()):

                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

        # Fill arrays
        self.u_vsc_pfp = np.array(u_vsc_pfp, dtype=int)
        self.u_vsc_pfn = np.array(u_vsc_pfn, dtype=int)
        self.u_vsc_pt = np.array(u_vsc_pt, dtype=int)
        self.u_vsc_qt = np.array(u_vsc_qt, dtype=int)
        self.k_vsc_pfp = np.array(k_vsc_pfp, dtype=int)
        self.k_vsc_pfn = np.array(k_vsc_pfn, dtype=int)
        self.k_vsc_pt = np.array(k_vsc_pt, dtype=int)
        self.k_vsc_qt = np.array(k_vsc_qt, dtype=int)
        self.k_vsc_i = np.array(k_vsc_i, dtype=int)
        self.k_vsc_has_dc_n = np.array(k_vsc_has_dc_n, dtype=int)
        self.vsc_pfp_set = np.array(vsc_pfp_set, dtype=float)
        self.vsc_pfn_set = np.array(vsc_pfn_set, dtype=float)
        self.vsc_pt_set = np.array(vsc_pt_set, dtype=float)
        self.vsc_qt_set = np.array(vsc_qt_set, dtype=float)
        self.vsc_i_set = np.array(vsc_i_set, dtype=float)

    def _set_hvdc_control_indices(self) -> None:
        """
        Analyze the control hvdc and compute the indices
        :return: None
        """

        # HVDC Indices
        hvdc_droop_idx = list()

        # HVDC LOOP
        for k in range(self.nc.hvdc_data.nelm):

            self.is_q_controlled[self.nc.hvdc_data.F[k]] = True
            self.is_q_controlled[self.nc.hvdc_data.T[k]] = True

            if self.nc.hvdc_data.control_mode_int[k] == HvdcControlType.type_0_free.idx():
                hvdc_droop_idx.append(k)

        # self.hvdc = np.array(hvdc, dtype=int)
        self.hvdc_droop_idx = np.array(hvdc_droop_idx)

    def x2var(self, x: Vec) -> None:
        """
        Convert X to decision variables
        :param x: solution vector
        """
        a = len(self.i_u_va)
        b = a + len(self.i_u_vm)
        c = b + len(self.u_vsc_pfp)
        d = c + len(self.u_vsc_pfn)
        e = d + len(self.u_vsc_pt)
        f = e + len(self.u_vsc_qt)
        g = f + self.nc.hvdc_data.nelm
        h = g + self.nc.hvdc_data.nelm
        i = h + self.nc.hvdc_data.nelm
        j = i + self.nc.hvdc_data.nelm
        k = j + len(self.u_cbr_m)
        l = k + len(self.u_cbr_tau)
        m = l + len(self.lcc_indices)
        n = m + len(self.lcc_indices)

        # update the vectors
        self.Va[self.i_u_va] = x[0:a]
        self.Vm[self.i_u_vm] = x[a:b]
        self.Pfp_vsc[self.u_vsc_pfp] = x[b:c]
        self.Pfn_vsc[self.u_vsc_pfn] = x[c:d]
        self.Pt_vsc[self.u_vsc_pt] = x[d:e]
        self.Qt_vsc[self.u_vsc_qt] = x[e:f]
        self.Pf_hvdc = x[f:g]
        self.Pt_hvdc = x[g:h]
        self.Qf_hvdc = x[h:i]
        self.Qt_hvdc = x[i:j]
        self.m = x[j:k]
        self.tau = x[k:l]
        self.lcc_alpha = x[l:m]
        self.lcc_overlap = x[m:n]

    def var2x(self) -> Vec:
        """
        Convert the internal decision variables into the vector
        :return: Vector
        """
        return np.r_[
            self.Va[self.i_u_va],
            self.Vm[self.i_u_vm],
            self.Pfp_vsc[self.u_vsc_pfp],
            self.Pfn_vsc[self.u_vsc_pfn],
            self.Pt_vsc[self.u_vsc_pt],
            self.Qt_vsc[self.u_vsc_qt],
            self.Pf_hvdc,
            self.Pt_hvdc,
            self.Qf_hvdc,
            self.Qt_hvdc,
            self.m,
            self.tau,
            self.lcc_alpha,
            self.lcc_overlap
        ]

    def size(self) -> int:
        """
        Size of the jacobian matrix
        :return:
        """
        return (len(self.i_u_vm)
                + len(self.i_u_va)
                + len(self.u_vsc_pfp)
                + len(self.u_vsc_pfn)
                + len(self.u_vsc_pt)
                + len(self.u_vsc_qt)
                + self.nc.hvdc_data.nelm
                + self.nc.hvdc_data.nelm
                + self.nc.hvdc_data.nelm
                + self.nc.hvdc_data.nelm
                + len(self.u_cbr_m)
                + len(self.u_cbr_tau)
                + 2 * len(self.lcc_indices))

    def compute_f(self, x: Vec, update_class_vars: bool = False) -> Vec:
        """
        Compute the residual vector
        :param x: Solution vector
        :param update_class_vars: Update the class vars related to the calculation step
        :return: Residual vector
        """
        tm = [None] * 9

        tm[0] = time.time()
        nhvdc = self.nc.hvdc_data.nelm

        a = len(self.i_u_va)
        b = a + len(self.i_u_vm)
        c = b + len(self.u_vsc_pfp)
        d = c + len(self.u_vsc_pfn)
        e = d + len(self.u_vsc_pt)
        f = e + len(self.u_vsc_qt)
        g = f + nhvdc
        h = g + nhvdc
        i = h + nhvdc
        j = i + nhvdc
        k = j + len(self.u_cbr_m)
        l = k + len(self.u_cbr_tau)
        m = l + len(self.lcc_indices)
        n = m + len(self.lcc_indices)

        # copy the sliceable vectors
        Vm_ = self.Vm.copy()
        Va_ = self.Va.copy()
        Pfp_vsc_ = self.Pfp_vsc.copy()
        Pfn_vsc_ = self.Pfn_vsc.copy()
        Pt_vsc_ = self.Pt_vsc.copy()
        Qt_vsc_ = self.Qt_vsc.copy()
        Pt_ref_ = self.Pt_vsc.copy()
        Qt_ref_ = self.Qt_vsc.copy()

        # update the vectors
        Va_[self.i_u_va] = x[0:a]
        Vm_[self.i_u_vm] = x[a:b]
        Pfp_vsc_[self.u_vsc_pfp] = x[b:c]
        Pfn_vsc_[self.u_vsc_pfn] = x[c:d]
        Pt_vsc_[self.u_vsc_pt] = x[d:e]
        Qt_vsc_[self.u_vsc_qt] = x[e:f]
        Pf_hvdc_ = x[f:g]
        Pt_hvdc_ = x[g:h]
        Qf_hvdc_ = x[h:i]
        Qt_hvdc_ = x[i:j]
        m_ = x[j:k]
        tau_ = x[k:l]
        alpha_ = x[l:m]
        overlap_ = x[m:n]

        # Controllable branches ----------------------------------------------------------------------------------------
        tm[1] = time.time()

        m2 = self.nc.active_branch_data.tap_module.copy()
        if len(self.u_cbr_m) > 0:
            m2[self.u_cbr_m] = m_

        tau2 = self.nc.active_branch_data.tap_angle.copy()
        if len(self.u_cbr_tau) > 0:
            tau2[self.u_cbr_tau] = tau_

            # adm_ = compute_admittances_fast(
        #     nbus=self.nc.bus_data.nbus,
        #     R=self.nc.passive_branch_data.R,
        #     X=self.nc.passive_branch_data.X,
        #     G=self.nc.passive_branch_data.G,
        #     B=self.nc.passive_branch_data.B,
        #     tap_module=m2,
        #     vtap_f=self.nc.passive_branch_data.virtual_tap_f,
        #     vtap_t=self.nc.passive_branch_data.virtual_tap_t,
        #     tap_angle=tau2,
        #     F=self.nc.passive_branch_data.F,
        #     T=self.nc.passive_branch_data.T,
        #     Yshunt_bus=self.Yshunt_bus
        # )

        if len(self.u_cbr_m_tau) > 0:
            adm_ = self.adm.copy()
            adm_.modify_taps_fast(idx=self.u_cbr_m_tau,
                                  tap_module=m2[self.u_cbr_m_tau],
                                  tap_angle=tau2[self.u_cbr_m_tau])
        else:
            adm_ = self.adm  # there is no admittance change, hence we can just pick the existing adm

        Imax_vsc = self.nc.converter_data.rates / self.nc.Sbase

        # Passive branches ---------------------------------------------------------------------------------------------
        tm[2] = time.time()

        V = polar_to_rect(Vm_, Va_)

        # Use V instead of Vm (not a device-centered axis). Thus avoid compute_zip_power()
        # We add self.Y0 despite it being zero.
        Qag = self._compute_sc_asynchronous_generator_q_per_bus(V=V)
        Sbus = self.S0 + 1j * Qag / self.nc.Sbase + V * np.conj(self.I0) + V * np.conj(V) * np.conj(self.Y0) + self.nc.get_exponential_load_injections_pu(Vm_)
        Scalc_passive = compute_power(adm_.Ybus, V)

        Pf_cbr = calcSf(k=self.k_cbr_pf,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).real

        Pt_cbr = calcSt(k=self.k_cbr_pt,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).real

        Qf_cbr = calcSf(k=self.k_cbr_qf,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).imag

        Qt_cbr = calcSt(k=self.k_cbr_qt,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).imag

        # VSC ----------------------------------------------------------------------------------------------------------
        tm[3] = time.time()

        for k in self.k_vsc_qt:

            if self.nc.converter_data.ysvs[k] != 0.0:

                if self.nc.converter_data.control1_int[k] == ConverterControlType.Qac.idx():
                    Qt_vsc_[k] = np.abs(V[self.nc.converter_data.T[k]] ** 2) * self.nc.converter_data.ysvs[k] / self.nc.Sbase

                elif self.nc.converter_data.control2_int[k] == ConverterControlType.Qac.idx():
                    Qt_vsc_[k] = np.abs(V[self.nc.converter_data.T[k]] ** 2) * self.nc.converter_data.ysvs[k] / self.nc.Sbase

            if self.nc.converter_data.control1_int[k] == ConverterControlType.Q_droop.idx():
                Qt_vsc_[k] = voltage_q_droop(
                    ut=V[self.nc.converter_data.T[k]],
                    u_setpoint_min=self.nc.converter_data.control1_droop_val_min[k],
                    u_setpoint_max=self.nc.converter_data.control1_droop_val_max[k],
                    u_setpoint=self.nc.converter_data.control1_droop_val[k],
                    Q_setpoint=self.nc.converter_data.control1_val[k],
                    S_r=self.nc.converter_data.rates[k],
                    droop=self.nc.converter_data.control1_val_droop[k],
                    Q_min=self.nc.converter_data.control1_val_min[k],
                    Q_max=self.nc.converter_data.control1_val_max[k],
                    S_base=self.nc.Sbase
                )
            elif self.nc.converter_data.control2_int[k] == ConverterControlType.Q_droop.idx():
                Qt_vsc_[k] = voltage_q_droop(
                    ut=V[self.nc.converter_data.T[k]],
                    u_setpoint_min=self.nc.converter_data.control2_droop_val_min[k],
                    u_setpoint_max=self.nc.converter_data.control2_droop_val_max[k],
                    u_setpoint=self.nc.converter_data.control2_droop_val[k],
                    Q_setpoint=self.nc.converter_data.control2_val[k],
                    S_r=self.nc.converter_data.rates[k],
                    droop=self.nc.converter_data.control2_val_droop[k],
                    Q_min=self.nc.converter_data.control2_val_min[k],
                    Q_max=self.nc.converter_data.control2_val_max[k],
                    S_base=self.nc.Sbase
                )

        for vsc_i in self.u_vsc_fault_pt:
            if (self.nc.converter_data.control1_int[vsc_i] == ConverterControlType.Fault1.idx()
                    and self.nc.converter_data.control2_int[vsc_i] == ConverterControlType.Fault2.idx()):

                St_ref = self._fault_vsc_power(vsc_i, V[self.nc.converter_data.T[vsc_i]])
                Pt_ref_[vsc_i] = St_ref.real
                Qt_ref_[vsc_i] = St_ref.imag

        T_vsc = self.nc.converter_data.T
        vd = self.nc.converter_data
        It = np.sqrt(Pt_vsc_ * Pt_vsc_ + Qt_vsc_ * Qt_vsc_) / Vm_[T_vsc]
        It2 = It * It
        PLoss_IEC = (vd.alpha3 * It2
                     + vd.alpha2 * It
                     + vd.alpha1)
        Ifp_vsc_ = np.zeros(self.nc.nconv, dtype=float)
        if len(self.lcc_indices) > 0:
            vdc_lcc = Vm_[vd.F[self.lcc_indices]] * np.cos(Va_[vd.F[self.lcc_indices]])
            Ifp_vsc_[self.lcc_indices] = Pfp_vsc_[self.lcc_indices] / vdc_lcc
            PLoss_IEC[self.lcc_indices] = (
                2.0
                * vd.lcc_bridges[self.lcc_indices]
                * vd.lcc_resistance[self.lcc_indices]
                * (Ifp_vsc_[self.lcc_indices] * self.nc.Sbase / self.nc.bus_data.Vnom[vd.F[self.lcc_indices]]) ** 2
                / self.nc.Sbase
            )
        else:
            pass

        loss_vsc = PLoss_IEC - Pt_vsc_ - Pfp_vsc_ - Pfn_vsc_
        St_vsc = make_complex(Pt_vsc_, Qt_vsc_)

        # Add the 2nd equation per VSC
        balance_vsc = (Pfp_vsc_[self.k_vsc_has_dc_n] * Vm_[self.nc.converter_data.F_dcn[self.k_vsc_has_dc_n]] +
                       Pfn_vsc_[self.k_vsc_has_dc_n] * Vm_[self.nc.converter_data.F[self.k_vsc_has_dc_n]])

        # Add the 3rd equation per VSC
        current_vsc = It ** 2 - Imax_vsc ** 2

        # HVDC ---------------------------------------------------------------------------------------------------------
        tm[4] = time.time()

        Vmf_hvdc = Vm_[self.nc.hvdc_data.F]
        zbase = self.nc.hvdc_data.Vnf * self.nc.hvdc_data.Vnf / self.nc.Sbase
        Ploss_hvdc = self.nc.hvdc_data.r / zbase * np.power(Pf_hvdc_ / Vmf_hvdc, 2.0)
        loss_hvdc = Ploss_hvdc - Pf_hvdc_ - Pt_hvdc_

        Pinj_hvdc = self.nc.hvdc_data.Pset / self.nc.Sbase
        if len(self.hvdc_droop_idx):
            Vaf_hvdc = Vm_[self.nc.hvdc_data.F[self.hvdc_droop_idx]]
            Vat_hvdc = Vm_[self.nc.hvdc_data.T[self.hvdc_droop_idx]]
            Pinj_hvdc[self.hvdc_droop_idx] += self.nc.hvdc_data.angle_droop[self.hvdc_droop_idx] * (Vaf_hvdc - Vat_hvdc)
        inj_hvdc = Pf_hvdc_ - Pinj_hvdc

        Sf_hvdc = make_complex(Pf_hvdc_, Qf_hvdc_)
        St_hvdc = make_complex(Pt_hvdc_, Qt_hvdc_)

        # total nodal power --------------------------------------------------------------------------------------------
        tm[5] = time.time()

        Scalc_active = calc_flows_active_branch_per_bus(
            nbus=self.nc.bus_data.nbus,
            F_hvdc=self.nc.hvdc_data.F,
            T_hvdc=self.nc.hvdc_data.T,
            Sf_hvdc=Sf_hvdc,
            St_hvdc=St_hvdc,
            Fdcp_vsc=self.nc.converter_data.F,
            Fdcn_vsc=self.nc.converter_data.F_dcn,
            T_vsc=self.nc.converter_data.T,
            Pfp_vsc=Pfp_vsc_,
            Pfn_vsc=Pfn_vsc_,
            St_vsc=St_vsc)
        Scalc_ = Scalc_active + Scalc_passive

        dS = Scalc_ - Sbus

        # LCC ----------------------------------------------------------------------------------------------------------
        if len(self.lcc_indices) > 0:
            lcc_bridge, lcc_overlap_residual, lcc_reactive_residual, lcc_control = calculate_lcc_residuals(
                indices=self.lcc_indices,
                positive_bus=vd.F,
                negative_bus=vd.F_dcn,
                ac_bus=vd.T,
                voltage_base=self.nc.bus_data.Vnom,
                modes=vd.lcc_mode,
                poles=vd.lcc_pole,
                setpoints=vd.lcc_setpoint,
                ratios=vd.lcc_ratio,
                taps=vd.lcc_tap,
                reactance=vd.lcc_reactance,
                resistance=vd.lcc_resistance,
                bridges=vd.lcc_bridges,
                sbase=self.nc.Sbase,
                vm=Vm_,
                va=Va_,
                current=Ifp_vsc_,
                reactive=Qt_vsc_,
                alpha=alpha_,
                overlap=overlap_,
                original_order=self.lcc_original_order,
                margins=vd.lcc_margin,
                voltage_rows=self.lcc_voltage_rows,
                current_rows=self.lcc_current_rows,
                power_rows=self.lcc_power_rows,
                firing_rows=self.lcc_firing_rows,
                extinction_rows=self.lcc_extinction_rows,
                margin_current_rows=self.lcc_margin_current_rows,
                margin_power_rows=self.lcc_margin_power_rows,
                control_source=self.lcc_control_source,
                return_rows=self.lcc_return_rows,
                source_return_rows=self.lcc_source_return_rows,
            )
        else:
            lcc_bridge = np.zeros(0, dtype=float)
            lcc_overlap_residual = np.zeros(0, dtype=float)
            lcc_reactive_residual = np.zeros(0, dtype=float)
            lcc_control = np.zeros(0, dtype=float)

        # compose the residuals vector ---------------------------------------------------------------------------------
        tm[6] = time.time()

        f_ = np.r_[
            dS[self.i_k_p].real,
            dS[self.i_k_q].imag,
            loss_vsc,
            balance_vsc,
            current_vsc[self.k_vsc_i],
            loss_hvdc,
            inj_hvdc,
            Pf_cbr - self.cbr_pf_set,
            Pt_cbr - self.cbr_pt_set,
            Qf_cbr - self.cbr_qf_set,
            Qt_cbr - self.cbr_qt_set,
            Pt_ref_[self.u_vsc_fault_pt] - Pt_vsc_[self.u_vsc_fault_pt],
            Qt_ref_[self.u_vsc_fault_qt] - Qt_vsc_[self.u_vsc_fault_qt],
            lcc_bridge,
            lcc_overlap_residual,
            lcc_reactive_residual,
            lcc_control,
        ]

        tm[7] = time.time()
        for i in range(self.nc.nconv):
            It_i = np.sqrt(self.Pt_vsc[i] ** 2 + self.Qt_vsc[i] ** 2) / self.Vm[self.nc.converter_data.T[i]]
            Imax = self.nc.converter_data.rates[i] / self.nc.Sbase  # Assume 1.0 p.u. base voltage

            # print(f"Compute f current: {It_i}, Imax: {Imax}")
            # print(f"Control 1: {self.nc.converter_data.control1_int[i]}, Control 2: {self.nc.converter_data.control2_int[i]}")
            # print('-------')

        if update_class_vars:
            self._Va = Va_
            self._Vm = Vm_
            self.Pfp_vsc = Pfp_vsc_
            self.Pfn_vsc = Pfn_vsc_
            self.Pt_vsc = Pt_vsc_
            self.Qt_vsc = Qt_vsc_
            self.Pf_hvdc = Pf_hvdc_
            self.Pt_hvdc = Pt_hvdc_
            self.Qf_hvdc = Qf_hvdc_
            self.Qt_hvdc = Qt_hvdc_
            self.m = m_
            self.tau = tau_
            self.lcc_alpha = alpha_
            self.lcc_overlap = overlap_
            self.Scalc = Scalc_
            self.adm = adm_
            self._f = f_

        if self.options.verbose > 1:
            print('residual = \n', f_)

        return f_

    def check_error(self, x: Vec) -> Tuple[float, Vec]:
        """
        Check error of the solution without affecting the problem
        :param x: Solution vector
        :return: error
        """
        _res = self.compute_f(x, update_class_vars=False)
        err = compute_fx_error(_res)

        # compute the error
        return err, x

    def update(self, x: Vec, update_controls: bool = False) -> Tuple[float, bool, Vec, Vec]:
        """
        Update step
        :param x: Solution vector
        :param update_controls:
        :return: error, converged?, x, fx
        """
        # set the problem state
        self.x2var(x)

        # compute the complex voltage
        self.V = polar_to_rect(self.Vm, self.Va)

        # compute f(x)
        self._f = self.compute_f(x, update_class_vars=True)

        self._error = compute_fx_error(self._f)
        # print('error = ', self._error)

        # Update controls only below a certain error
        if update_controls and self._error < self._controls_tol:
            any_change = False
            branch_ctrl_change = False
            m_fixed_idx = list()
            tau_fixed_idx = list()

            # generator reactive power limits
            # condition to enter:
            # 1. At least two voltage controlled buses (1 slack and one with a shiftable generator)
            # 2. At least two buses with a free Q (1 slack and one with a shiftable generator)
            if self.options.control_Q and (self.nc.nbus - len(self.i_u_vm) >= 2) and (
                    self.nc.nbus - len(self.i_k_q)) >= 2:

                # check and adjust the reactive power
                # only update once, from voltage regulated to PQ injection
                # Eligible equipment buses have specified P and free Q;
                # this includes both local PV and remote-regulating P buses.
                free_q: np.ndarray = np.ones(self.nc.nbus, dtype=bool)
                free_q[self.i_k_q] = False
                pv = self.i_k_p[free_q[self.i_k_p]]
                fixed_q: Vec
                voltage_q: Vec
                fixed_q, voltage_q = get_reactive_power_control_contributions(
                    self.nc, self.V, self.I0, self.Y0,
                    np.zeros(self.nc.nbus, dtype=float))
                changed, i_u_vm, i_k_q = control_q_for_generalized_method(
                    self.Scalc, self.S0, pv, self.i_u_vm, self.i_k_q,
                    self.Qmin, self.Qmax, fixed_q, voltage_q, self.nc.get_voltage_control_bus_indices())

                if len(changed) > 0:
                    any_change = True

                    # update the bus type lists
                    self._update_Qlim_indices(i_u_vm=i_u_vm, i_k_q=i_k_q)

                    # the composition of x may have changed, so recompute
                    x = self.var2x()

            # Discrete shunts and QV droop controls stay frozen during short-circuit events.

            # update Slack control
            # as before but noticed it can cause slow convergence
            if self.options.distributed_slack:
                nbus_ar = np.arange(self.nc.nbus)
                i_k_vm = np.setdiff1d(nbus_ar, self.i_u_vm)
                i_k_va = np.setdiff1d(nbus_ar, self.i_u_va)
                vd = np.intersect1d(i_k_va, i_k_vm)
                ok, delta = compute_slack_distribution(
                    Scalc=self.Scalc,
                    vd=vd,
                    bus_installed_power=self.nc.bus_data.installed_power
                )
                if ok:
                    any_change = True
                    # Update the objective power to reflect the slack distribution
                    self.S0 += delta

            # update the tap module control
            if self.options.control_taps_modules:

                for i, k in enumerate(self.u_cbr_m):

                    # m_taps = self.nc.passive_branch_data.m_taps[i]
                    m_taps = self.nc.passive_branch_data.m_taps[k]

                    if self.options.orthogonalize_controls and m_taps is not None:
                        _, self.m[i] = find_closest_number(arr=m_taps, target=float(self.m[i]))

                    if self.m[i] < self.nc.active_branch_data.tap_module_min[k]:
                        self.m[i] = self.nc.active_branch_data.tap_module_min[k]
                        m_fixed_idx.append(i)

                        # self.tap_module_control_mode[k] = TapModuleControl.fixed
                        self.nc.active_branch_data.tap_module_control_mode[k] = TapModuleControl.fixed.idx()
                        self.nc.active_branch_data.tap_module[k] = self.m[i]

                        branch_ctrl_change = True
                        self.logger.add_info("Min tap module reached",
                                             device=self.nc.passive_branch_data.names[k],
                                             value=self.m[i])

                    elif self.m[i] > self.nc.active_branch_data.tap_module_max[k]:
                        self.m[i] = self.nc.active_branch_data.tap_module_max[k]
                        m_fixed_idx.append(i)

                        # self.tap_module_control_mode[k] = TapModuleControl.fixed
                        self.nc.active_branch_data.tap_module_control_mode[k] = TapModuleControl.fixed.idx()
                        self.nc.active_branch_data.tap_module[k] = self.m[i]

                        branch_ctrl_change = True
                        self.logger.add_info("Max tap module reached",
                                             device=self.nc.passive_branch_data.names[k],
                                             value=self.m[i])

            # update the tap phase control
            if self.options.control_taps_phase:

                for i, k in enumerate(self.u_cbr_tau):

                    tau_taps = self.nc.passive_branch_data.tau_taps[k]

                    if self.options.orthogonalize_controls and tau_taps is not None:
                        _, self.tau[i] = find_closest_number(arr=tau_taps, target=self.tau[i])

                    if self.tau[i] < self.nc.active_branch_data.tap_angle_min[k]:
                        self.tau[i] = self.nc.active_branch_data.tap_angle_min[k]
                        tau_fixed_idx.append(i)

                        self.nc.active_branch_data.tap_phase_control_mode[k] = TapPhaseControl.fixed.idx()
                        self.nc.active_branch_data.tap_angle[k] = self.tau[i]

                        branch_ctrl_change = True
                        self.logger.add_info("Min tap phase reached",
                                             device=self.nc.passive_branch_data.names[k],
                                             value=self.tau[i])

                    elif self.tau[i] > self.nc.active_branch_data.tap_angle_max[k]:
                        self.tau[i] = self.nc.active_branch_data.tap_angle_max[k]
                        tau_fixed_idx.append(i)

                        self.nc.active_branch_data.tap_phase_control_mode[k] = TapPhaseControl.fixed.idx()
                        self.nc.active_branch_data.tap_angle[k] = self.tau[i]

                        branch_ctrl_change = True
                        self.logger.add_info("Max tap phase reached",
                                             device=self.nc.passive_branch_data.names[k],
                                             value=self.tau[i])

            if self.options.limit_i_vsc:
                """
                Limit the current through the VSCs
                Priority of magnitudes to remove from controlling: V, P, Q, theta
                When switching to current limiting, do not allow going back
                """

                for i in range(self.nc.nconv):

                    if self.nc.converter_data.fault_control_int[i] == ConverterFaultControlType.WECC_WT_Type_4B.idx():

                        ref = self._fault_vsc_power(i, self.V[self.nc.converter_data.T[i]])
                        self.Pt_vsc[i], self.Qt_vsc[i] = ref.real, ref.imag

                    elif self.nc.converter_data.fault_control_int[i] == ConverterFaultControlType.Standard.idx():

                        if (self.nc.converter_data.control1_int[i] == ConverterControlType.Fault1.idx()
                                and self.nc.converter_data.control2_int[i] == ConverterControlType.Fault2.idx()):
                            continue

                        It_i = np.sqrt(self.Pt_vsc[i] ** 2 + self.Qt_vsc[i] ** 2) / self.Vm[self.nc.converter_data.T[i]]
                        Imax = self.nc.converter_data.rates[i] / self.nc.Sbase  # Assume 1.0 p.u. base voltage

                        # print(f"Josep current: {It_i}, Imax: {Imax}")

                        if (It_i > Imax
                                and self.nc.converter_data.control1_int[i] != ConverterControlType.Imax.idx()
                                and self.nc.converter_data.control2_int[i] != ConverterControlType.Imax.idx()):

                            self.logger.add_info("VSC current limit reached",
                                                 device=self.nc.converter_data.names[i],
                                                 value=It_i)

                            if self.nc.converter_data.control1_int[i] == ConverterControlType.Vm_ac.idx():
                                self.nc.bus_data.is_vm_controlled[self.nc.converter_data.T[i]] = False
                                self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control1_val[i] = Imax
                                self.nc.converter_data.control1_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Vm_ac.idx():
                                self.nc.bus_data.is_vm_controlled[self.nc.converter_data.T[i]] = False
                                self.nc.converter_data.control2_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control2_val[i] = Imax
                                self.nc.converter_data.control2_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Pdc.idx():
                                self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control1_val[i] = Imax
                                self.nc.converter_data.control1_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Pdc.idx():
                                self.nc.converter_data.control2_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control2_val[i] = Imax
                                self.nc.converter_data.control2_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Pac.idx():
                                self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control1_val[i] = Imax
                                self.nc.converter_data.control1_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Pac.idx():
                                self.nc.converter_data.control2_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control2_val[i] = Imax
                                self.nc.converter_data.control2_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Qac.idx():
                                self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control1_val[i] = Imax
                                self.nc.converter_data.control1_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Qac.idx():
                                self.nc.converter_data.control2_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control2_val[i] = Imax
                                self.nc.converter_data.control2_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Vm_dc.idx():
                                self.nc.bus_data.is_vm_controlled[self.nc.converter_data.F[i]] = False
                                self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control1_val[i] = Imax
                                self.nc.converter_data.control1_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Vm_dc.idx():
                                self.nc.bus_data.is_vm_controlled[self.nc.converter_data.F[i]] = False
                                self.nc.converter_data.control2_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control2_val[i] = Imax
                                self.nc.converter_data.control2_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Va_ac.idx():
                                self.nc.bus_data.is_va_controlled[self.nc.converter_data.T[i]] = False
                                self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control1_val[i] = Imax
                                self.nc.converter_data.control1_branch_idx[i] = i
                                branch_ctrl_change = True
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Va_ac.idx():
                                self.nc.bus_data.is_va_controlled[self.nc.converter_data.T[i]] = False
                                self.nc.converter_data.control2_int[i] = ConverterControlType.Imax.idx()
                                self.nc.converter_data.control2_val[i] = Imax
                                self.nc.converter_data.control2_branch_idx[i] = i
                                branch_ctrl_change = True
                            else:
                                raise ValueError(f"Unfound control type when switching to current limiting: "
                                                 f"{self.nc.converter_data.control1_int[i]}")

                            # print(It_i, Imax)

                            # Potentially add new conditionals, mainly for the 2nd iteration once saturated
                            # If letting the P naturally go to zero is not enough, no longer control Vm
                            # Control Q and then it will naturally get to a point that does not surpass Imax

                        elif (It_i > Imax * 1.1
                              and self.nc.converter_data.control1_int[i] == ConverterControlType.Imax.idx()
                              and self.nc.converter_data.control2_int[i] == ConverterControlType.Imax.idx()):
                            """
                            We give some margin to the current because it may not exactly converge to Imax
                            in just one iteration. 10% buffer seems enough.
                            
                            We establish reactive power priority over active power
                            So if we are already controlling Imax, set the P to zero
                            As a last resort, set Q to zero
                            """

                            if self.nc.converter_data.control1_int[i] == ConverterControlType.Pdc.idx():
                                self.nc.converter_data.control1_val[i] = 0.0
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Pdc.idx():
                                self.nc.converter_data.control2_val[i] = 0.0
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Pac.idx():
                                self.nc.converter_data.control1_val[i] = 0.0
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Pac.idx():
                                self.nc.converter_data.control2_val[i] = 0.0
                            elif self.nc.converter_data.control1_int[i] == ConverterControlType.Qac.idx():
                                self.nc.converter_data.control1_val[i] = 0.0
                            elif self.nc.converter_data.control2_int[i] == ConverterControlType.Qac.idx():
                                self.nc.converter_data.control2_val[i] = 0.0
                            else:
                                raise ValueError(f"Unfound control type when switching to current limiting: "
                                                 f"{self.nc.converter_data.control1_int[i]}")

                        if self.options.verbose > 1:
                            print(f"VSC {i} control 2: {self.nc.converter_data.control2_int[i]}")

            # Check minimum AC voltage threshold for VSC disconnection
            n_disconnected_vscs = 0
            for i in range(self.nc.nconv):

                if self.nc.converter_data.active[i]:

                    ac_bus_idx = self.nc.converter_data.T[i]
                    ac_voltage = abs(self.V[ac_bus_idx])
                    min_v = self.nc.converter_data.min_ac_voltage[i]

                    if ac_voltage < min_v:
                        # Switch controls to Pac=0, Qac=0 to effectively disconnect the VSC
                        # while keeping it active in the system (avoids size mismatch issues)
                        control1 = self.nc.converter_data.control1_int[i]
                        control2 = self.nc.converter_data.control2_int[i]
                        ctrl1_bus = self.nc.converter_data.control1_bus_idx[i]
                        ctrl2_bus = self.nc.converter_data.control2_bus_idx[i]

                        # Release bus voltage/angle control flags for current controls
                        if control1 in (ConverterControlType.Vm_dc.idx(), ConverterControlType.Vm_ac.idx()):
                            if ctrl1_bus > -1:
                                self.nc.bus_data.is_vm_controlled[ctrl1_bus] = False
                        elif control1 == ConverterControlType.Va_ac.idx():
                            if ctrl1_bus > -1:
                                self.nc.bus_data.is_va_controlled[ctrl1_bus] = False

                        if control2 in (ConverterControlType.Vm_dc.idx(), ConverterControlType.Vm_ac.idx()):
                            if ctrl2_bus > -1:
                                self.nc.bus_data.is_vm_controlled[ctrl2_bus] = False
                        elif control2 == ConverterControlType.Va_ac.idx():
                            if ctrl2_bus > -1:
                                self.nc.bus_data.is_va_controlled[ctrl2_bus] = False

                        branch_ctrl_change = True

                        # Switch to Pac=0, Qac=0
                        self.nc.converter_data.control1_int[i] = ConverterControlType.Pac.idx()
                        self.nc.converter_data.control1_val[i] = 0.0
                        self.nc.converter_data.control1_branch_idx[i] = i
                        self.nc.converter_data.control1_bus_idx[i] = -1

                        self.nc.converter_data.control2_int[i] = ConverterControlType.Qac.idx()
                        self.nc.converter_data.control2_val[i] = 0.0
                        self.nc.converter_data.control2_branch_idx[i] = i
                        self.nc.converter_data.control2_bus_idx[i] = -1

                        n_disconnected_vscs += 1

                        self.logger.add_info("VSC disconnected due to low AC voltage (Pac=0, Qac=0)",
                                             device=self.nc.converter_data.names[i],
                                             value=ac_voltage)

            if branch_ctrl_change:

                if len(m_fixed_idx) > 0:
                    self.m = np.delete(self.m, m_fixed_idx)

                if len(tau_fixed_idx) > 0:
                    self.tau = np.delete(self.tau, tau_fixed_idx)

                # re-apply VSC setpoints after control indices have been rebuilt
                if n_disconnected_vscs > 0:
                    self.Pfp_vsc[self.k_vsc_pfp] = self.vsc_pfp_set / self.nc.Sbase
                    self.Pfn_vsc[self.k_vsc_pfn] = self.vsc_pfn_set / self.nc.Sbase
                    self.Pt_vsc[self.k_vsc_pt] = self.vsc_pt_set / self.nc.Sbase
                    self.Qt_vsc[self.k_vsc_qt] = self.vsc_qt_set / self.nc.Sbase

                self.bus_types = self.nc.bus_data.bus_types.copy()
                self.is_p_controlled = self.nc.bus_data.is_p_controlled.copy()
                self.is_q_controlled = self.nc.bus_data.is_q_controlled.copy()
                self.is_vm_controlled = self.nc.bus_data.is_vm_controlled.copy()
                self.is_va_controlled = self.nc.bus_data.is_va_controlled.copy()
                self._set_vsc_control_indices()
                self._set_branch_control_indices()
                self._set_bus_control_indices()
                # the composition of x may have changed, so recompute
                x = self.var2x()

            if any_change or branch_ctrl_change:
                # recompute the error based on the new Scalc and S0
                self._f = self.fx()

                # compute the error
                self._error = compute_fx_error(self._f)

        # converged?
        self._converged = self._error < self.options.tolerance

        if self.options.verbose > 1:
            print("Error:", self._error)

        return self._error, self._converged, x, self.f

    def fx(self) -> Vec:
        """
        Used when updating the controls
        :return:
        """

        V = polar_to_rect(self.Vm, self.Va)
        Qag = self._compute_sc_asynchronous_generator_q_per_bus(V=V)
        Sbus = self.S0 + 1j * Qag / self.nc.Sbase + V * np.conj(self.I0) + V * np.conj(V) * np.conj(self.Y0) + self.nc.get_exponential_load_injections_pu(self.Vm)
        Imax_vsc = self.nc.converter_data.rates / self.nc.Sbase

        # Update Ybus with the new taps
        m2 = self.nc.active_branch_data.tap_module.copy()
        if len(self.u_cbr_m) > 0:
            m2[self.u_cbr_m] = self.m

        tau2 = self.nc.active_branch_data.tap_angle.copy()
        if len(self.u_cbr_tau) > 0:
            tau2[self.u_cbr_tau] = self.tau

        # self.adm = compute_admittances_fast(
        #     nbus=self.nc.bus_data.nbus,
        #     R=self.nc.passive_branch_data.R,
        #     X=self.nc.passive_branch_data.X,
        #     G=self.nc.passive_branch_data.G,
        #     B=self.nc.passive_branch_data.B,
        #     tap_module=m2,
        #     vtap_f=self.nc.passive_branch_data.virtual_tap_f,
        #     vtap_t=self.nc.passive_branch_data.virtual_tap_t,
        #     tap_angle=tau2,
        #     F=self.nc.passive_branch_data.F,
        #     T=self.nc.passive_branch_data.T,
        #     Yshunt_bus=self.Yshunt_bus,
        # )
        if len(self.u_cbr_m_tau) > 0:
            self.adm.modify_taps_fast(idx=self.u_cbr_m_tau,
                                      tap_module=m2[self.u_cbr_m_tau],
                                      tap_angle=tau2[self.u_cbr_m_tau])

        Scalc_passive = compute_power(self.adm.Ybus, V)

        # Controllable branches ----------------------------------------------------------------------------------------
        # Power at the controlled branches
        Pf_cbr = calcSf(k=self.k_cbr_pf,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).real

        Pt_cbr = calcSt(k=self.k_cbr_pt,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).real

        Qf_cbr = calcSf(k=self.k_cbr_qf,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).imag

        Qt_cbr = calcSt(k=self.k_cbr_qt,
                        V=V,
                        F=self.nc.passive_branch_data.F,
                        T=self.nc.passive_branch_data.T,
                        R=self.nc.passive_branch_data.R,
                        X=self.nc.passive_branch_data.X,
                        G=self.nc.passive_branch_data.G,
                        B=self.nc.passive_branch_data.B,
                        m=m2,
                        tau=tau2,
                        vtap_f=self.nc.passive_branch_data.virtual_tap_f,
                        vtap_t=self.nc.passive_branch_data.virtual_tap_t).imag

        # VSC ----------------------------------------------------------------------------------------------------------
        T_vsc = self.nc.converter_data.T
        F = self.nc.converter_data.F
        F_dcn = self.nc.converter_data.F_dcn
        vd = self.nc.converter_data
        Pt_ref = self.Pt_vsc.copy()
        Qt_ref = self.Qt_vsc.copy()
        for vsc_i in self.u_vsc_fault_pt:
            if (self.nc.converter_data.control1_int[vsc_i] == ConverterControlType.Fault1.idx()
                    and self.nc.converter_data.control2_int[vsc_i] == ConverterControlType.Fault2.idx()):

                St_ref = self._fault_vsc_power(vsc_i, V[self.nc.converter_data.T[vsc_i]])
                Pt_ref[vsc_i] = St_ref.real
                Qt_ref[vsc_i] = St_ref.imag

        It = np.sqrt(self.Pt_vsc * self.Pt_vsc + self.Qt_vsc * self.Qt_vsc) / self.Vm[T_vsc]
        It2 = It * It
        PLoss_IEC = (vd.alpha3 * It2
                     + vd.alpha2 * It
                     + vd.alpha1)
        Ifp_vsc_ = np.zeros(self.nc.nconv, dtype=float)
        if len(self.lcc_indices) > 0:
            vdc_lcc = self.Vm[F[self.lcc_indices]] * np.cos(self.Va[F[self.lcc_indices]])
            Ifp_vsc_[self.lcc_indices] = self.Pfp_vsc[self.lcc_indices] / vdc_lcc
            PLoss_IEC[self.lcc_indices] = (
                2.0
                * vd.lcc_bridges[self.lcc_indices]
                * vd.lcc_resistance[self.lcc_indices]
                * (Ifp_vsc_[self.lcc_indices] * self.nc.Sbase / self.nc.bus_data.Vnom[F[self.lcc_indices]]) ** 2
                / self.nc.Sbase
            )
        else:
            pass

        loss_vsc = PLoss_IEC - self.Pt_vsc - self.Pfp_vsc - self.Pfn_vsc
        balance_vsc = (self.Pfp_vsc[self.k_vsc_has_dc_n] * self.Vm[F_dcn[self.k_vsc_has_dc_n]] +
                       self.Pfn_vsc[self.k_vsc_has_dc_n] * self.Vm[F[self.k_vsc_has_dc_n]])

        current_vsc = It ** 2 - Imax_vsc ** 2

        St_vsc = make_complex(self.Pt_vsc, self.Qt_vsc)

        # HVDC ---------------------------------------------------------------------------------------------------------
        Vmf_hvdc = self.Vm[self.nc.hvdc_data.F]
        zbase = self.nc.hvdc_data.Vnf * self.nc.hvdc_data.Vnf / self.nc.Sbase
        Ploss_hvdc = self.nc.hvdc_data.r / zbase * np.power(self.Pf_hvdc / Vmf_hvdc, 2.0)
        dloss_hvdc = Ploss_hvdc - self.Pf_hvdc - self.Pt_hvdc

        Pinj_hvdc = self.nc.hvdc_data.Pset / self.nc.Sbase
        if len(self.hvdc_droop_idx):
            Vaf_hvdc = self.Vm[self.nc.hvdc_data.F[self.hvdc_droop_idx]]
            Vat_hvdc = self.Vm[self.nc.hvdc_data.T[self.hvdc_droop_idx]]
            Pinj_hvdc[self.hvdc_droop_idx] += self.nc.hvdc_data.angle_droop[self.hvdc_droop_idx] * (Vaf_hvdc - Vat_hvdc)
        dinj_hvdc = self.Pf_hvdc - Pinj_hvdc

        Sf_hvdc = make_complex(self.Pf_hvdc, self.Qf_hvdc)
        St_hvdc = make_complex(self.Pt_hvdc, self.Qt_hvdc)

        # total nodal power --------------------------------------------------------------------------------------------
        Scalc_active = calc_flows_active_branch_per_bus(
            nbus=self.nc.bus_data.nbus,
            F_hvdc=self.nc.hvdc_data.F,
            T_hvdc=self.nc.hvdc_data.T,
            Sf_hvdc=Sf_hvdc,
            St_hvdc=St_hvdc,
            Fdcp_vsc=F,
            Fdcn_vsc=F_dcn,
            T_vsc=T_vsc,
            Pfp_vsc=self.Pfp_vsc,
            Pfn_vsc=self.Pfn_vsc,
            St_vsc=St_vsc)

        self.Scalc = Scalc_active + Scalc_passive

        dS = self.Scalc - Sbus

        # LCC ----------------------------------------------------------------------------------------------------------
        if len(self.lcc_indices) > 0:
            lcc_bridge, lcc_overlap_residual, lcc_reactive_residual, lcc_control = calculate_lcc_residuals(
                indices=self.lcc_indices,
                positive_bus=vd.F,
                negative_bus=vd.F_dcn,
                ac_bus=vd.T,
                voltage_base=self.nc.bus_data.Vnom,
                modes=vd.lcc_mode,
                poles=vd.lcc_pole,
                setpoints=vd.lcc_setpoint,
                ratios=vd.lcc_ratio,
                taps=vd.lcc_tap,
                reactance=vd.lcc_reactance,
                resistance=vd.lcc_resistance,
                bridges=vd.lcc_bridges,
                sbase=self.nc.Sbase,
                vm=self.Vm,
                va=self.Va,
                current=Ifp_vsc_,
                reactive=self.Qt_vsc,
                alpha=self.lcc_alpha,
                overlap=self.lcc_overlap,
                original_order=self.lcc_original_order,
                margins=vd.lcc_margin,
                voltage_rows=self.lcc_voltage_rows,
                current_rows=self.lcc_current_rows,
                power_rows=self.lcc_power_rows,
                firing_rows=self.lcc_firing_rows,
                extinction_rows=self.lcc_extinction_rows,
                margin_current_rows=self.lcc_margin_current_rows,
                margin_power_rows=self.lcc_margin_power_rows,
                control_source=self.lcc_control_source,
                return_rows=self.lcc_return_rows,
                source_return_rows=self.lcc_source_return_rows,
            )
        else:
            lcc_bridge = np.zeros(0, dtype=float)
            lcc_overlap_residual = np.zeros(0, dtype=float)
            lcc_reactive_residual = np.zeros(0, dtype=float)
            lcc_control = np.zeros(0, dtype=float)

        # compose the residuals vector ---------------------------------------------------------------------------------
        self._f = np.r_[
            dS[self.i_k_p].real,
            dS[self.i_k_q].imag,
            loss_vsc,
            balance_vsc,
            current_vsc[self.k_vsc_i],
            dloss_hvdc,
            dinj_hvdc,
            Pf_cbr - self.cbr_pf_set,
            Pt_cbr - self.cbr_pt_set,
            Qf_cbr - self.cbr_qf_set,
            Qt_cbr - self.cbr_qt_set,
            Pt_ref[self.u_vsc_fault_pt] - self.Pt_vsc[self.u_vsc_fault_pt],
            Qt_ref[self.u_vsc_fault_qt] - self.Qt_vsc[self.u_vsc_fault_qt],
            lcc_bridge,
            lcc_overlap_residual,
            lcc_reactive_residual,
            lcc_control,
        ]

        return self._f

    def Jacobian(self, autodiff: bool | None = None) -> CscTuple:
        """Reuse analytic network derivatives and differentiate local fault maps.

        The fault maps read their local terminal voltage. Their local
        slopes reuse the existing control functions, without perturbing and
        evaluating the whole network for each Jacobian column. Full finite
        differences remain available through the existing power-flow option.
        """
        if autodiff is None:
            autodiff = self.options.use_autodiff_jacobian
        if autodiff:
            return calc_autodiff_jacobian(func=self.compute_f,
                                         x=self.var2x(),
                                         sparsity=self._finite_difference_sparsity(),
                                         h=1e-7)

        network = mat_to_scipy(self._network_jacobian())
        n_va = len(self.i_u_va)
        n_vm = len(self.i_u_vm)
        n_pfp = len(self.u_vsc_pfp)
        n_pfn = len(self.u_vsc_pfn)
        n_pt_all = len(self.u_vsc_pt)
        n_pt = len(self.u_vsc_fault_pt)
        n_qt = len(self.u_vsc_fault_qt)
        pfp_offset = n_va + n_vm
        pt_offset = pfp_offset + n_pfp + n_pfn
        qt_offset = pt_offset + n_pt_all
        vm_lookup = np.full(self.nc.nbus, -1, dtype=int)
        vm_lookup[self.i_u_vm] = np.arange(n_vm)
        va_lookup = np.full(self.nc.nbus, -1, dtype=int)
        va_lookup[self.i_u_va] = np.arange(n_va)
        dref_dvm = np.zeros(self.nc.nconv, dtype=complex)
        dref_dva = np.zeros(self.nc.nconv, dtype=complex)
        h = 1e-7
        for vsc_i in self.u_vsc_fault_pt:
            bus = self.nc.converter_data.T[vsc_i]
            direction = np.exp(1j * self.Va[bus])
            voltage = self.Vm[bus] * direction
            ref = self._fault_vsc_power(vsc_i, voltage)
            ref_vm = self._fault_vsc_power(vsc_i, voltage + h * direction)
            ref_va = self._fault_vsc_power(vsc_i, voltage * np.exp(1j * h))
            dref_dvm[vsc_i] = (ref_vm - ref) / h
            dref_dva[vsc_i] = (ref_va - ref) / h

        controls = lil_matrix((n_pt + n_qt, network.shape[1]), dtype=float)
        for row, vsc_i in enumerate(self.u_vsc_fault_pt):
            bus = self.nc.converter_data.T[vsc_i]
            col = vm_lookup[bus]
            if col >= 0:
                controls[row, n_va + col] = dref_dvm[vsc_i].real
            col = va_lookup[bus]
            if col >= 0:
                controls[row, col] = dref_dva[vsc_i].real
            controls[row, pt_offset + row] = -1.0
        for row, vsc_i in enumerate(self.u_vsc_fault_qt):
            bus = self.nc.converter_data.T[vsc_i]
            col = vm_lookup[bus]
            if col >= 0:
                controls[n_pt + row, n_va + col] = dref_dvm[vsc_i].imag
            col = va_lookup[bus]
            if col >= 0:
                controls[n_pt + row, col] = dref_dva[vsc_i].imag
            controls[n_pt + row, qt_offset + row] = -1.0

        if np.any(self.sc_async_gen_q_mask):
            # Each asynchronous-machine Q depends only on its own |V|. All
            # local slopes can therefore be evaluated in the same perturbation.
            q = self._compute_sc_asynchronous_generator_q_per_bus(self.V)
            q_h = self._compute_sc_asynchronous_generator_q_per_bus(
                polar_to_rect(self.Vm + h, self.Va))
            dq = (q_h - q) / (h * self.nc.Sbase)
            correction = lil_matrix(network.shape, dtype=float)
            for row, bus in enumerate(self.i_k_q):
                col = vm_lookup[bus]
                if col >= 0:
                    correction[len(self.i_k_p) + row, n_va + col] = -dq[bus]
            network = network + correction.tocsc()

        if len(self.lcc_indices) > 0:
            vd = self.nc.converter_data
            vdc_lcc = self.Vm[vd.F[self.lcc_indices]] * np.cos(self.Va[vd.F[self.lcc_indices]])
            ifp_all = np.zeros(self.nc.nconv, dtype=float)
            ifp_all[self.lcc_indices] = self.Pfp_vsc[self.lcc_indices] / vdc_lcc

            # Add LCC copper-loss derivatives w.r.t. Pfp and Vm[F] to the loss_vsc block.
            loss_row_offset = len(self.i_k_p) + len(self.i_k_q)
            loss_corr = lil_matrix(network.shape, dtype=float)
            for k_lcc, lcc_idx in enumerate(self.lcc_indices):
                f_bus = vd.F[lcc_idx]
                c_lcc = 2.0 * vd.lcc_bridges[lcc_idx] * vd.lcc_resistance[lcc_idx] * (
                    self.nc.Sbase / self.nc.bus_data.Vnom[f_bus]
                ) ** 2 / self.nc.Sbase
                pfp_col = int(self.lcc_current_columns[lcc_idx])
                if pfp_col >= 0:
                    loss_corr[loss_row_offset + lcc_idx, pfp_offset + pfp_col] = (
                        2.0 * c_lcc * ifp_all[lcc_idx] / vdc_lcc[k_lcc]
                    )
                else:
                    pass
                vm_col = vm_lookup[f_bus]
                if vm_col >= 0:
                    loss_corr[loss_row_offset + lcc_idx, n_va + vm_col] = (
                        -2.0 * c_lcc * (ifp_all[lcc_idx] ** 2) / self.Vm[f_bus]
                    )
                else:
                    pass
            network = network + loss_corr.tocsc()

            top_left = vstack((network, controls.tocsc()), format="csc")

            dvm = mat_to_scipy(deriv.dLcc_dVm_csc(
                self.lcc_indices, vd.F, vd.F_dcn, vd.T, self.nc.bus_data.Vnom, vd.lcc_mode, vd.lcc_pole,
                vd.lcc_ratio, vd.lcc_tap, vd.lcc_reactance, vd.lcc_bridges, self.nc.Sbase,
                self.Vm, self.Va, ifp_all, self.lcc_alpha, self.lcc_overlap, self.lcc_vm_columns,
                n_vm, self.lcc_voltage_derivative_rows, self.lcc_control_source,
                self.lcc_effective_control, LccControlType.DcVoltage.idx(),
            )).tolil()
            difp = mat_to_scipy(deriv.dLcc_dIfp_csc(
                self.lcc_indices, vd.F, vd.F_dcn, vd.T, self.nc.bus_data.Vnom, vd.lcc_mode, vd.lcc_pole,
                vd.lcc_ratio, vd.lcc_tap, vd.lcc_reactance, vd.lcc_resistance,
                vd.lcc_bridges, self.nc.Sbase, self.Vm, self.Va, self.lcc_current_columns,
                n_pfp, self.lcc_current_derivative_rows, self.lcc_control_source,
                self.lcc_effective_control, LccControlType.DcCurrent.idx(),
            )).tolil()

            # Apply chain rule from Ifp_lcc = Pfp_lcc / (Vm[F] * cos(Va[F])) to Pfp and Vm[F].
            difp_csc = difp.tocsc()
            dvm_lil = dvm.tolil()
            pfp_scale = np.ones(n_pfp, dtype=float)
            for k_lcc, lcc_idx in enumerate(self.lcc_indices):
                pfp_col = int(self.lcc_current_columns[lcc_idx])
                if pfp_col >= 0:
                    col_vals = difp_csc[:, pfp_col].toarray().ravel()
                    pfp_scale[pfp_col] = 1.0 / vdc_lcc[k_lcc]
                    f_bus = vd.F[lcc_idx]
                    vm_col = int(vm_lookup[f_bus])
                    if vm_col >= 0:
                        factor = ifp_all[lcc_idx] / self.Vm[f_bus]
                        for row_i in range(4 * len(self.lcc_indices)):
                            if col_vals[row_i] != 0.0:
                                dvm_lil[row_i, vm_col] = dvm_lil[row_i, vm_col] - col_vals[row_i] * factor
                            else:
                                pass
                    else:
                        pass
                else:
                    pass
            difp = difp_csc.dot(diags(pfp_scale, format="csc"))
            dvm = dvm_lil.tocsc()

            dqt = mat_to_scipy(deriv.dLcc_dQt_csc(
                self.lcc_indices, self.lcc_reactive_columns, len(self.u_vsc_qt)
            ))
            dalpha = mat_to_scipy(deriv.dLcc_dAlpha_csc(
                self.lcc_indices, vd.T, vd.F, self.nc.bus_data.Vnom, vd.lcc_ratio,
                vd.lcc_tap, vd.lcc_reactance, vd.lcc_bridges, self.nc.Sbase, self.Vm,
                self.lcc_alpha, self.lcc_overlap, self.lcc_angle_control_sign,
            ))
            doverlap = mat_to_scipy(deriv.dLcc_dOverlap_csc(
                self.lcc_indices, vd.T, self.nc.bus_data.Vnom, vd.lcc_ratio, vd.lcc_tap,
                vd.lcc_reactance, vd.lcc_bridges, self.nc.Sbase, self.Vm, self.lcc_alpha,
                self.lcc_overlap, self.lcc_angle_control_sign,
            ))

            n_lcc_rows = 4 * len(self.lcc_indices)
            remaining = top_left.shape[1] - n_va - n_vm - n_pfp - n_pfn - n_pt_all - len(self.u_vsc_qt)
            lower_left = hstack([
                csc_matrix((n_lcc_rows, n_va), dtype=float),
                dvm.tocsc(),
                difp.tocsc(),
                csc_matrix((n_lcc_rows, n_pfn + n_pt_all), dtype=float),
                dqt,
                csc_matrix((n_lcc_rows, remaining), dtype=float),
            ], format="csc")
            lower_right = hstack([dalpha, doverlap], format="csc")
            top_right = csc_matrix((top_left.shape[0], 2 * len(self.lcc_indices)), dtype=float)
            full_jac = vstack([
                hstack([top_left, top_right], format="csc"),
                hstack([lower_left, lower_right], format="csc"),
            ], format="csc")
            return scipy_to_mat(full_jac)
        else:
            return scipy_to_mat(vstack((network, controls.tocsc()), format="csc"))

    def _finite_difference_sparsity(self) -> CscTuple:
        """Build the complete structural pattern of the SC residual.

        The legacy analytic assembler covers the shared PF/SC balance blocks.
        Fault-controller active and reactive reference equations are evaluated
        numerically, so this method appends their declared local dependencies
        without assigning them approximate analytic values.

        :return: Square CscTuple pattern matching :meth:`compute_f` and ``var2x``.
        """
        analytic_structure: csc_matrix = mat_to_scipy(
            self._network_jacobian()
        )
        n_columns: int = len(self.var2x())
        n_va: int = len(self.i_u_va)
        n_vm: int = len(self.i_u_vm)
        n_pfp: int = len(self.u_vsc_pfp)
        n_pfn: int = len(self.u_vsc_pfn)
        n_pt: int = len(self.u_vsc_pt)
        n_qt: int = len(self.u_vsc_qt)
        pt_column_offset: int = n_va + n_vm + n_pfp + n_pfn
        qt_column_offset: int = pt_column_offset + n_pt
        va_lookup: IntVec = np.full(self.nc.nbus, -1, dtype=int)
        vm_lookup: IntVec = np.full(self.nc.nbus, -1, dtype=int)
        va_lookup[self.i_u_va] = np.arange(n_va, dtype=int)
        vm_lookup[self.i_u_vm] = np.arange(n_vm, dtype=int)
        pt_structure: lil_matrix = lil_matrix((n_pt, n_columns), dtype=float)
        qt_structure: lil_matrix = lil_matrix((n_qt, n_columns), dtype=float)

        # Alex review required: declare static SC fault-controller dependencies omitted by the legacy assembler.
        row_index: int
        for row_index in range(n_pt):
            vsc_index: int = self.u_vsc_pt[row_index]
            terminal_bus: int = self.nc.converter_data.T[vsc_index]
            va_column: int = va_lookup[terminal_bus]
            vm_column: int = vm_lookup[terminal_bus]
            if va_column >= 0:
                pt_structure[row_index, va_column] = 1.0
            else:
                pass
            if vm_column >= 0:
                pt_structure[row_index, n_va + vm_column] = 1.0
            else:
                pass
            pt_structure[row_index, pt_column_offset + row_index] = 1.0

        for row_index in range(n_qt):
            vsc_index = self.u_vsc_qt[row_index]
            terminal_bus = self.nc.converter_data.T[vsc_index]
            va_column = va_lookup[terminal_bus]
            vm_column = vm_lookup[terminal_bus]
            if va_column >= 0:
                qt_structure[row_index, va_column] = 1.0
            else:
                pass
            if vm_column >= 0:
                qt_structure[row_index, n_va + vm_column] = 1.0
            else:
                pass
            qt_structure[row_index, qt_column_offset + row_index] = 1.0

        complete_structure: csc_matrix = vstack(
            (
                analytic_structure,
                pt_structure.tocsc(),
                qt_structure.tocsc(),
            ),
            format="csc",
        )
        assert complete_structure.shape == (n_columns, n_columns)
        return scipy_to_mat(complete_structure)

    def _network_jacobian(self) -> CscTuple:
        """Analytic network, branch and converter-balance blocks."""
        # build the symbolic Jacobian
        tap_modules = expand(self.nc.nbr, self.m, self.u_cbr_m, 1.0)
        tap_angles = expand(self.nc.nbr, self.tau, self.u_cbr_tau, 0.0)

        # HVDC
        nhvdc = self.nc.hvdc_data.nelm

        hvdc_r_pu = self.nc.hvdc_data.r / (self.nc.hvdc_data.Vnf * self.nc.hvdc_data.Vnf / self.nc.Sbase)

        hvdc_droop_redone = np.zeros(self.nc.hvdc_data.nelm, dtype=float)
        if len(self.hvdc_droop_idx) > 0:
            hvdc_droop_redone[self.hvdc_droop_idx] = self.nc.hvdc_data.angle_droop[self.hvdc_droop_idx]

        assert isspmatrix_csc(self.adm.Ybus)

        alpha1_sc = self.nc.converter_data.alpha1.copy()
        alpha2_sc = self.nc.converter_data.alpha2.copy()
        alpha3_sc = self.nc.converter_data.alpha3.copy()
        if len(self.lcc_indices) > 0:
            alpha1_sc[self.lcc_indices] = 0.0
            alpha2_sc[self.lcc_indices] = 0.0
            alpha3_sc[self.lcc_indices] = 0.0
        else:
            pass

        J_sym = adv_jacobian(
            nbus=self.nc.nbus,
            nbr=self.nc.nbr,
            nvsc=self.nc.converter_data.nelm,
            nhvdc=nhvdc,
            F=self.nc.passive_branch_data.F,
            T=self.nc.passive_branch_data.T,
            Fdcp_vsc=self.nc.converter_data.F,
            Fdcn_vsc=self.nc.converter_data.F_dcn,
            T_vsc=self.nc.converter_data.T,
            F_hvdc=self.nc.hvdc_data.F,
            T_hvdc=self.nc.hvdc_data.T,

            tap_angles=tap_angles,
            tap_modules=tap_modules,

            V=self.V,
            Vm=self.Vm,
            Va=self.Va,
            I0=self.I0,

            # Controllable Branch Indices
            u_cbr_m=self.u_cbr_m,
            u_cbr_tau=self.u_cbr_tau,

            k_cbr_pf=self.k_cbr_pf,
            k_cbr_pt=self.k_cbr_pt,
            k_cbr_qf=self.k_cbr_qf,
            k_cbr_qt=self.k_cbr_qt,

            # VSC Indices
            u_vsc_pfp=self.u_vsc_pfp,
            u_vsc_pfn=self.u_vsc_pfn,
            u_vsc_pt=self.u_vsc_pt,
            u_vsc_qt=self.u_vsc_qt,
            k_vsc_has_dc_n=self.k_vsc_has_dc_n,
            k_vsc_imax=self.k_vsc_i,

            # VSC Params
            alpha1=alpha1_sc,
            alpha2=alpha2_sc,
            alpha3=alpha3_sc,

            # HVDC Params
            hvdc_r=hvdc_r_pu,
            hvdc_droop=hvdc_droop_redone,

            # Bus Indices
            i_u_vm=self.i_u_vm,
            i_u_va=self.i_u_va,
            i_k_p=self.i_k_p,
            i_k_q=self.i_k_q,

            # Unknowns
            Pfp_vsc=self.Pfp_vsc,
            Pfn_vsc=self.Pfn_vsc,
            Pt_vsc=self.Pt_vsc,
            Qt_vsc=self.Qt_vsc,
            Pf_hvdc=self.Pf_hvdc,

            # Admittances and Connections
            Ys=self.adm.ys,
            Bc=self.nc.passive_branch_data.B,

            yff_cbr=self.adm.yff,
            yft_cbr=self.adm.yft,
            ytf_cbr=self.adm.ytf,
            ytt_cbr=self.adm.ytt,

            Yi=self.adm.Ybus.indices,
            Yp=self.adm.Ybus.indptr,
            Yx=self.adm.Ybus.data,
            exp_bus_idx=self.nc.load_data.bus_idx[self.nc.load_data.exp_load_idx],
            exp_S_pu=self.nc.load_data.S[self.nc.load_data.exp_load_idx] / self.nc.Sbase,
            exp_alpha=self.nc.load_data.alpha[self.nc.load_data.exp_load_idx],
            exp_beta=self.nc.load_data.beta[self.nc.load_data.exp_load_idx],
        )

        return J_sym

    def get_x_names(self) -> List[str]:
        """
        Names matching x
        :return:
        """
        cols = [f'dVa_{i}' for i in self.i_u_va]
        cols += [f'dVm_{i}' for i in self.i_u_vm]

        cols += [f'dPfp_vsc_{i}' for i in self.u_vsc_pfp]
        cols += [f'dPfn_vsc_{i}' for i in self.u_vsc_pfn]
        cols += [f'dPt_vsc_{i}' for i in self.u_vsc_pt]
        cols += [f'dQt_vsc_{i}' for i in self.u_vsc_qt]

        cols += [f'dPf_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]
        cols += [f'dPt_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]
        cols += [f'dQf_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]
        cols += [f'dQt_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]

        cols += [f'dm_{i}' for i in self.u_cbr_m]
        cols += [f'dtau_{i}' for i in self.u_cbr_tau]
        cols += [f'dalpha_lcc_{i}' for i in self.lcc_indices]
        cols += [f'doverlap_lcc_{i}' for i in self.lcc_indices]

        return cols

    def get_fx_names(self) -> List[str]:
        """
        Names matching fx
        :return:
        """

        rows = [f'dP_{i}' for i in self.i_k_p]
        rows += [f'dQ_{i}' for i in self.i_k_q]
        rows += [f'dloss_vsc_{i}' for i in range(self.nc.converter_data.nelm)]
        rows += [f'dbalance_vsc_{i}' for i in self.k_vsc_has_dc_n]
        rows += [f'dcurrent_vsc_{i}' for i in self.k_vsc_i]
        rows += [f'dloss_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]
        rows += [f'dinj_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]

        rows += [f'dPf_{i}' for i in self.k_cbr_pf]
        rows += [f'dPt_{i}' for i in self.k_cbr_pt]
        rows += [f'dQf_{i}' for i in self.k_cbr_qf]
        rows += [f'dQt_{i}' for i in self.k_cbr_qt]
        rows += [f'dPt_ref_vsc_{i}' for i in self.u_vsc_fault_pt]
        rows += [f'dQt_ref_vsc_{i}' for i in self.u_vsc_fault_qt]
        rows += [f'voltage_lcc_{i}' for i in self.lcc_indices]
        rows += [f'overlap_lcc_{i}' for i in self.lcc_indices]
        rows += [f'reactive_lcc_{i}' for i in self.lcc_indices]
        rows += [f'control_lcc_{i}' for i in self.lcc_indices]

        return rows

    def get_solution(self, elapsed: float, iterations: int) -> NumericPowerFlowResults:
        """
        Get the problem solution
        :param elapsed: Elapsed seconds
        :param iterations: Iteration number
        :return: NumericPowerFlowResults
        """

        # Branches -----------------------------------------------------------------------------------------------------
        # compute the flows, currents, losses for all branches

        Vf = self.V[self.nc.passive_branch_data.F]
        Vt = self.V[self.nc.passive_branch_data.T]

        If = Vf * self.adm.yff + Vt * self.adm.yft
        It = Vt * self.adm.ytt + Vf * self.adm.ytf
        Sf = Vf * np.conj(If) * self.nc.Sbase
        St = Vt * np.conj(It) * self.nc.Sbase

        # Branch losses in MVA
        losses = (Sf + St)

        # Branch loading in p.u.
        loading = Sf / (self.nc.passive_branch_data.rates + 1e-9)

        # VSC ----------------------------------------------------------------------------------------------------------

        # Assign Pt and Qt for all VSCs from the bus power balance,
        # just like generator Q is derived post-hoc in standard power flow.
        # For VSCs where the solver already determined Pt/Qt, the bus mismatch
        # is ~0, so this is a no-op. For VSCs where Pt or Qt was not
        # constrained (e.g. Pac+Vm_ac), this recovers the correct value.
        Scalc_passive = compute_power(self.adm.Ybus, self.V)
        Qag = self._compute_sc_asynchronous_generator_q_per_bus(V=self.V)
        Sbus_load = (self.S0
                     + 1j * Qag / self.nc.Sbase
                     + self.V * np.conj(self.I0)
                     + self.V * np.conj(self.V) * np.conj(self.Y0)
                     + self.nc.get_exponential_load_injections_pu(self.Vm))
        St_vsc_pu = make_complex(self.Pt_vsc, self.Qt_vsc)
        Sf_hvdc_pu = make_complex(self.Pf_hvdc, self.Qf_hvdc)
        St_hvdc_pu = make_complex(self.Pt_hvdc, self.Qt_hvdc)
        Scalc_active = calc_flows_active_branch_per_bus(
            nbus=self.nc.bus_data.nbus,
            F_hvdc=self.nc.hvdc_data.F,
            T_hvdc=self.nc.hvdc_data.T,
            Sf_hvdc=Sf_hvdc_pu,
            St_hvdc=St_hvdc_pu,
            Fdcp_vsc=self.nc.converter_data.F,
            Fdcn_vsc=self.nc.converter_data.F_dcn,
            T_vsc=self.nc.converter_data.T,
            Pfp_vsc=self.Pfp_vsc,
            Pfn_vsc=self.Pfn_vsc,
            St_vsc=St_vsc_pu
        )
        dS = Scalc_passive + Scalc_active - Sbus_load
        T_vsc = self.nc.converter_data.T
        for i in range(self.nc.nconv):
            self.Pt_vsc[i] -= dS[T_vsc[i]].real
            self.Qt_vsc[i] -= dS[T_vsc[i]].imag

        Pfp_vsc = self.Pfp_vsc * self.nc.Sbase
        Pfn_vsc = self.Pfn_vsc * self.nc.Sbase
        St_vsc = make_complex(self.Pt_vsc, self.Qt_vsc) * self.nc.Sbase
        If_vsc = self.Pfp_vsc / self.Vm[self.nc.converter_data.F]
        It_vsc = make_complex(self.Pt_vsc, self.Qt_vsc) / self.Vm[self.nc.converter_data.T]
        Uac_vsc = self.V[self.nc.converter_data.T]
        loading_vsc = np.abs(make_complex(self.Pt_vsc, self.Qt_vsc) / Uac_vsc + 1e-20) / (
                self.nc.converter_data.rates / self.nc.Sbase + 1e-20)
        losses_vsc = (self.Pt_vsc + self.Pfp_vsc + self.Pfn_vsc) * self.nc.Sbase

        # HVDC ---------------------------------------------------------------------------------------------------------
        Sf_hvdc = make_complex(self.Pf_hvdc, self.Qf_hvdc) * self.nc.Sbase
        St_hvdc = make_complex(self.Pt_hvdc, self.Qt_hvdc) * self.nc.Sbase
        loading_hvdc = Sf_hvdc.real / (self.nc.hvdc_data.rates + 1e-20)
        losses_hvdc = Sf_hvdc + Sf_hvdc

        # Basic bus powers
        # the trick here is that the mismatch of the branch flow summations is what we actually want;
        # that'd be the injections per bus in the end, including the voltage dependent values
        Sbus = calc_flows_summation_per_bus(
            nbus=self.nc.bus_data.nbus,
            F_br=self.nc.passive_branch_data.F,
            T_br=self.nc.passive_branch_data.T,
            Sf_br=Sf,
            St_br=St,
            F_hvdc=self.nc.hvdc_data.F,
            T_hvdc=self.nc.hvdc_data.T,
            Sf_hvdc=Sf_hvdc,
            St_hvdc=St_hvdc,
            Fdcp_vsc=self.nc.converter_data.F,
            Fdcn_vsc=self.nc.converter_data.F_dcn,
            T_vsc=self.nc.converter_data.T,
            Pfp_vsc=Pfp_vsc,
            Pfn_vsc=Pfn_vsc,
            St_vsc=St_vsc
        )

        m2 = self.nc.active_branch_data.tap_module.copy()
        tau2 = self.nc.active_branch_data.tap_angle.copy()
        m2[self.u_cbr_m] = self.m
        tau2[self.u_cbr_tau] = self.tau

        return NumericPowerFlowResults(
            V=self.V,
            Scalc=Sbus,
            m=m2,
            tau=tau2,
            Sf=Sf,
            St=St,
            If=If,
            It=It,
            loading=loading,
            losses=losses,
            Pfp_vsc=Pfp_vsc,
            Pfn_vsc=Pfn_vsc,
            St_vsc=St_vsc,
            If_vsc=If_vsc,
            It_vsc=It_vsc,
            losses_vsc=losses_vsc,
            loading_vsc=loading_vsc,
            Sf_hvdc=Sf_hvdc,
            St_hvdc=St_hvdc,
            losses_hvdc=losses_hvdc,
            loading_hvdc=loading_hvdc,
            norm_f=self.error,
            converged=self.converged,
            iterations=iterations,
            elapsed=elapsed
        )
