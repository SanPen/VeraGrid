# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import time
from typing import Tuple, List, Dict, Callable, Union
import numpy as np
from numba import njit
from scipy.sparse import csc_matrix, isspmatrix_csc, lil_matrix
from VeraGridEngine.Topology.admittance_matrices import compute_admittances_fast
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
import VeraGridEngine.Simulations.Derivatives.csc_derivatives as deriv
from VeraGridEngine.Simulations.Derivatives.csc_derivatives import dSbus_dV_with_I0_zip_numba_sparse_csc
from VeraGridEngine.Utils.NumericalMethods.common import find_closest_number, make_complex, make_lookup
from VeraGridEngine.Utils.Sparse.csc2 import (CscTuple, CxCscTuple, csc_zeros, csc_empty, cx_csc_real, cx_csc_imag,
                                              mat_to_scipy, scipy_to_mat, sp_slice, csc_stack_2d_ff, csc_add_ff)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.discrete_controls import (control_q_for_generalized_method,
                                                                                     get_reactive_power_control_contributions,
                                                                                     DiscreteShuntControlState,
                                                                                     QvDroopControlState,
                                                                                     compute_slack_distribution,
                                                                                     switch_lcc_power_orders,
                                                                                     redistribute_lcc_orders,
                                                                                     select_lcc_margin_source,
                                                                                     select_shared_bus_lcc_margin)

from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.static_generator_droop import StaticGeneratorDroop
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.shunt_droop import ShuntDroop
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import build_remote_voltage_sharing
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import compute_fx_error
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_formulation_template import PfFormulationTemplate
from VeraGridEngine.DataStructures.converter_data import ConverterData
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (compute_zip_power, compute_power,
                                                                                    compute_current,
                                                                                    polar_to_rect, voltage_q_droop,
                                                                                    voltage_pdc_droop,
                                                                                    asynchronous_gen_q,
                                                                                    voltage_pdc_droop_neg,
                                                                                    compute_asynchronous_generator_q_per_bus)
from VeraGridEngine.enumerations import (TapPhaseControl, TapModuleControl, HvdcControlType, ConverterControlType,
                                         LccControlType, UpfcControlMode)
from VeraGridEngine.basic_structures import Vec, IntVec, CxVec, BoolVec, Logger




@njit(cache=True)
def accumulate_remote_q_column(block: CscTuple, column: int, q_count: int,
                               source_positions: IntVec, reference_positions: IntVec,
                               ratios: Vec, values: Vec, seen: BoolVec, touched: IntVec) -> int:
    """Accumulate one sparse Q derivative column in equation-row order.

    :param block: Expanded Q derivative block.
    :param column: CscTuple column to process.
    :param q_count: Number of ordinary fixed-Q equations.
    :param source_positions: Source rows in the expanded block.
    :param reference_positions: Reference rows in the expanded block.
    :param ratios: Source-to-reference rating ratios.
    :param values: Reused output-row accumulator.
    :param seen: Reused marker for touched output rows.
    :param touched: Reused output-row index storage.
    :return: Number of touched output rows.
    """
    _, _, block_indices, block_indptr, block_data = block
    touched_count: int = 0
    pairs: int = len(source_positions)
    for entry in range(block_indptr[column], block_indptr[column + 1]):
        input_row: int = block_indices[entry]
        derivative: float = block_data[entry]
        if input_row < q_count:
            if not seen[input_row]:
                seen[input_row] = True
                values[input_row] = 0.0
                touched[touched_count] = input_row
                touched_count += 1
            else:
                pass
            values[input_row] += derivative
        else:
            pass
        for pair in range(pairs):
            output_row: int = q_count + pair
            if input_row == source_positions[pair] or input_row == reference_positions[pair]:
                if not seen[output_row]:
                    seen[output_row] = True
                    values[output_row] = 0.0
                    touched[touched_count] = output_row
                    touched_count += 1
                else:
                    pass


                if input_row == source_positions[pair]:
                    values[output_row] += derivative
                else:
                    pass


                if input_row == reference_positions[pair]:
                    values[output_row] -= ratios[pair] * derivative
                else:
                    pass


            else:
                pass
    return touched_count


@njit(cache=True)
def assemble_remote_q_block(block: CscTuple, q_count: int, source_positions: IntVec,
                            reference_positions: IntVec, ratios: Vec) -> CscTuple:
    """Assemble ordinary Q rows followed by reactive sharing rows.

    :param block: Expanded Q derivative block.
    :param q_count: Number of ordinary fixed-Q equations.
    :param source_positions: Source rows in the expanded block.
    :param reference_positions: Reference rows in the expanded block.
    :param ratios: Source-to-reference rating ratios.
    :return: Q derivative block in residual order.
    """
    if len(source_positions) == 0:
        return block
    else:
        block_cols: int = block[1]
        output_rows: int = q_count + len(source_positions)
        values: Vec = np.zeros(output_rows, dtype=np.float64)
        seen: BoolVec = np.zeros(output_rows, dtype=np.bool_)
        touched: IntVec = np.empty(output_rows, dtype=np.int32)
        column_counts: IntVec = np.zeros(block_cols, dtype=np.int32)
        column: int
        touched_count: int
        index: int
        output_row: int
        for column in range(block_cols):
            touched_count = accumulate_remote_q_column(
                block, column, q_count, source_positions, reference_positions,
                ratios, values, seen, touched)
            for index in range(touched_count):
                output_row = touched[index]
                if values[output_row] != 0.0:
                    column_counts[column] += 1
                else:
                    pass

                seen[output_row] = False
        output_nnz: int = np.sum(column_counts)
        _, _, res_indices, res_indptr, res_data = csc_empty(output_rows, block_cols, output_nnz, False)
        count: int = 0
        for column in range(block_cols):
            res_indptr[column] = count
            touched_count = accumulate_remote_q_column(
                block, column, q_count, source_positions, reference_positions,
                ratios, values, seen, touched)
            ordered_rows: IntVec = np.sort(touched[:touched_count])
            for index in range(touched_count):
                output_row = ordered_rows[index]
                if values[output_row] != 0.0:
                    res_indices[count] = output_row
                    res_data[count] = values[output_row]
                    count += 1
                else:
                    pass

                seen[output_row] = False
        res_indptr[block_cols] = count
        return output_rows, block_cols, res_indices, res_indptr, res_data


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
                 u_cbr_m: IntVec,
                 u_cbr_tau: IntVec,
                 k_cbr_pf: IntVec,
                 k_cbr_pt: IntVec,
                 k_cbr_qf: IntVec,
                 k_cbr_qt: IntVec,
                 u_vsc_ifp: IntVec,
                 u_vsc_pt: IntVec,
                 u_vsc_qt: IntVec,
                 k_vsc_imax: IntVec,
                 alpha2: Vec,
                 alpha3: Vec,
                 hvdc_r: Vec,
                 hvdc_droop: Vec,
                 i_u_vm: IntVec,
                 i_u_va: IntVec,
                 i_k_p: IntVec,
                 i_k_q: IntVec,
                 ordinary_q_count: int,
                 sharing_source_positions: IntVec,
                 sharing_reference_positions: IntVec,
                 sharing_ratios: Vec,
                 Ifp_vsc: Vec,
                 Udc_vsc: Vec,
                 k_vsc_pfp_droop: IntVec,
                 droop_factor: Vec,
                 k_vsc_pdc: IntVec,
                 pdc_factor: Vec,
                 k_vsc_vmdc_diff: IntVec,
                 dc_rows: IntVec,
                 is_dc: BoolVec,
                 Vdc_bus: Vec,
                 S0r: Vec,
                 Y0r: Vec,
                 Pt_vsc: Vec,
                 Qt_vsc: Vec,
                 Pf_hvdc: Vec,
                 Ys: CxVec,
                 Bc: Vec,
                 yff_cbr: CxVec,
                 yft_cbr: CxVec,
                 ytf_cbr: CxVec,
                 ytt_cbr: CxVec,
                 Yi: IntVec,
                 Yp: IntVec,
                 Yx: CxVec,
                 dQinj_dVm: CscTuple,
                 upfc_f: IntVec,
                 upfc_t: IntVec,
                 upfc_r: Vec,
                 upfc_s2: Vec,
                 upfc_control_mode: IntVec,
                 upfc_vcr: CxVec,
                 upfc_ys: CxVec,
                 loss_current_voltage: Vec,
                 exp_bus_idx: IntVec,
                 exp_S_pu: CxVec,
                 exp_alpha: Vec,
                 exp_beta: Vec) -> CscTuple:
    """
    Analytic Jacobian of the AC/DC formulation
    Rows as in compute_f:
        P (AC buses), Q, loss_vsc, Imax_vsc, droop_vsc, pdc_vsc, vmdc_diff,
        dI_dc, loss_hvdc, inj_hvdc, Pf_cbr, Pt_cbr, Qf_cbr, Qt_cbr
    Columns as in x2var:
        Va, Vm, Ifp_vsc, Pt_vsc, Qt_vsc, Pf_hvdc, Pt_hvdc, Qf_hvdc, Qt_hvdc, m, tau
    :param nbus: number of buses
    :param nbr: number of passive branches
    :param nvsc: number of VSCs
    :param nhvdc: number of HVDC lines
    :param F: passive branch from-bus indices
    :param T: passive branch to-bus indices
    :param Fdcp_vsc: VSC positive pole bus indices
    :param Fdcn_vsc: VSC negative pole bus indices (-1 if not there)
    :param T_vsc: VSC AC bus indices
    :param F_hvdc: HVDC from-bus indices
    :param T_hvdc: HVDC to-bus indices
    :param tap_angles: branch tap angles (expanded)
    :param tap_modules: branch tap modules (expanded)
    :param V: complex bus voltages
    :param Vm: voltage magnitudes
    :param Va: voltage angles
    :param I0: current injections vector
    :param u_cbr_m: branches with unknown tap module
    :param u_cbr_tau: branches with unknown tap angle
    :param k_cbr_pf: branches with Pf controlled
    :param k_cbr_pt: branches with Pt controlled
    :param k_cbr_qf: branches with Qf controlled
    :param k_cbr_qt: branches with Qt controlled
    :param u_vsc_ifp: VSCs whose positive pole current is unknown
    :param u_vsc_pt: VSCs whose Pt is unknown
    :param u_vsc_qt: VSCs whose Qt is unknown
    :param k_vsc_imax: VSCs working at maximum current
    :param alpha2: VSC linear loss coefficients
    :param alpha3: VSC quadratic loss coefficients
    :param hvdc_r: HVDC resistances [pu]
    :param hvdc_droop: HVDC droop gains
    :param i_u_vm: buses with unknown Vm
    :param i_u_va: buses with unknown Va
    :param i_k_p: buses with P balance (AC only)
    :param i_k_q: buses with fixed-Q balance or sharing derivatives
    :param ordinary_q_count: number of fixed-Q balance equations
    :param sharing_source_positions: source rows within the expanded Q derivative block
    :param sharing_reference_positions: reference rows within the expanded Q derivative block
    :param sharing_ratios: source-to-reference reactive participation ratios
    :param Ifp_vsc: VSC positive pole currents
    :param Udc_vsc: signed pole-to-return DC voltage per VSC
    :param loss_current_voltage: DC voltage minus the current derivative of
        converter resistive losses, used by the shared loss/current block.
    :param k_vsc_pfp_droop: droop-controlled VSC indices
    :param droop_factor: voltage sensitivity factor per droop equation
    :param k_vsc_pdc: fixed-Pdc VSC indices
    :param pdc_factor: voltage sensitivity factor per Pdc equation (Ifp)
    :param k_vsc_vmdc_diff: bipolar Vm_dc pole-to-pole VSC indices
    :param dc_rows: non-grounded DC bus indices
    :param Vdc_bus: signed DC voltage per bus (Vm * cos(Va))
    :param S0r: real part of the base power injections per bus [pu]
    :param Y0r: real part of the base admittance injections per bus [pu]
    :param Pt_vsc: VSC AC active powers
    :param Qt_vsc: VSC AC reactive powers
    :param Pf_hvdc: HVDC from-side active powers
    :param Ys: branch series admittances
    :param Bc: branch parallel susceptances
    :param yff_cbr: branch yff primitives
    :param yft_cbr: branch yft primitives
    :param ytf_cbr: branch ytf primitives
    :param ytt_cbr: branch ytt primitives
    :param Yi: Ybus CscTuple row indices
    :param Yp: Ybus CscTuple column pointers
    :param Yx: Ybus CscTuple values
    :param dQinj_dVm: nbus x nbus derivative of the voltage-dependent injected Q (droops) w.r.t. Vm
    :param exp_bus_idx: Bus indices of active exponential loads.
    :param exp_S_pu: Nominal exponential load complex powers in p.u.
    :param exp_alpha: Active power voltage exponents.
    :param exp_beta: Reactive power voltage exponents.
    :return: Jacobian in CscTuple format
    """
    tap = polar_to_rect(tap_modules, tap_angles)

    nvm = len(i_u_vm)
    nva = len(i_u_va)
    nifp = len(u_vsc_ifp)
    npt = len(u_vsc_pt)
    nqt = len(u_vsc_qt)
    nm = len(u_cbr_m)
    ntau = len(u_cbr_tau)
    n_droop = len(k_vsc_pfp_droop)
    n_pdc = len(k_vsc_pdc)
    n_vmdc = len(k_vsc_vmdc_diff)
    n_idc = len(dc_rows)
    nimax = len(k_vsc_imax)
    hvdc_range = np.arange(nhvdc)

    # -------- ROW 1 + ROW 2 (Sbus): bus-bus derivatives (ZIP I0 on AC, Norton I0 on DC) --------
    dSy_dVm_x, dSy_dVa_x = dSbus_dV_with_I0_zip_numba_sparse_csc(
        Yx, Yp, Yi, V, Vm, I0, is_dc, exp_bus_idx, exp_S_pu, exp_alpha, exp_beta
    )

    dS_dVm = (nbus, nbus, Yi, Yp, dSy_dVm_x)
    dS_dVa = (nbus, nbus, Yi, Yp, dSy_dVa_x)

    nkp = len(i_k_p)
    nkq = len(i_k_q)
    npq_f = len(k_cbr_pf)
    npq_t = len(k_cbr_pt)
    nqq_f = len(k_cbr_qf)
    nqq_t = len(k_cbr_qt)

    # -------- ROW 1 (P, AC buses only) --------
    dP_dVa = sp_slice(cx_csc_real(dS_dVa), i_k_p, i_u_va)
    if len(upfc_f) > 0:
        dPupfc_dVm: CscTuple = build_dPupfc_dVm_csc(nbus, i_k_p, i_u_vm, upfc_f, upfc_t, upfc_r, upfc_s2, upfc_control_mode,
                                               upfc_vcr, upfc_ys, V, Vm)
        if len(dPupfc_dVm[4]) > 0:
            dP_dVm = csc_add_ff(sp_slice(cx_csc_real(dS_dVm), i_k_p, i_u_vm), dPupfc_dVm, 1.0, 1.0)
        else:
            dP_dVm = sp_slice(cx_csc_real(dS_dVm), i_k_p, i_u_vm)
        if np.any(upfc_control_mode == 1):
            dP_sv_va, dP_sv_vm, dQ_sv_va, dQ_sv_vm = build_upfc_sv_jacobian_csc(
                nbus, i_k_p, i_k_q[:ordinary_q_count], i_u_va, i_u_vm,
                upfc_f, upfc_t, upfc_control_mode, upfc_vcr, upfc_ys, V, Vm
            )
            if len(dP_sv_va[4]) > 0:
                dP_dVa = csc_add_ff(dP_dVa, dP_sv_va, 1.0, 1.0)
            else:
                pass
            if len(dP_sv_vm[4]) > 0:
                dP_dVm = csc_add_ff(dP_dVm, dP_sv_vm, 1.0, 1.0)
            else:
                pass
        else:
            dQ_sv_va = csc_zeros(len(i_k_q[:ordinary_q_count]), len(i_u_va))
            dQ_sv_vm = csc_zeros(len(i_k_q[:ordinary_q_count]), len(i_u_vm))
    else:
        dP_dVm = sp_slice(cx_csc_real(dS_dVm), i_k_p, i_u_vm)
        dQ_sv_va = csc_zeros(0, 0)
        dQ_sv_vm = csc_zeros(0, 0)
    dP_dIfpvsc = csc_zeros(nkp, nifp)  # fully empty
    dP_dPtvsc = deriv.dPQ_dPQft_csc(nbus, nvsc, i_k_p, u_vsc_pt, T_vsc)
    dP_dQtvsc = csc_zeros(nkp, nqt)  # fully empty
    dP_dPfhvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_p, hvdc_range, F_hvdc)
    dP_dPthvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_p, hvdc_range, T_hvdc)
    dP_dQfhvdc = csc_zeros(nkp, nhvdc)  # fully empty
    dP_dQthvdc = csc_zeros(nkp, nhvdc)  # fully empty
    dP_dm = cx_csc_real(deriv.dSbus_dm_csc(nbus, i_k_p, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dP_dtau = cx_csc_real(deriv.dSbus_dtau_csc(nbus, i_k_p, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 2 (Q) --------
    dQ_dVa = sp_slice(cx_csc_imag(dS_dVa), i_k_q, i_u_va)
    # The residual is Scalc - Sbus, so the voltage-dependent injections enter with the opposite sign
    if len(dQinj_dVm[4]) > 0:
        dQ_dVm = csc_add_ff(sp_slice(cx_csc_imag(dS_dVm), i_k_q, i_u_vm), sp_slice(dQinj_dVm, i_k_q, i_u_vm), 1.0, -1.0)
    else:
        dQ_dVm = sp_slice(cx_csc_imag(dS_dVm), i_k_q, i_u_vm)
    if len(dQ_sv_va[4]) > 0:
        dQ_dVa = csc_add_ff(dQ_dVa, dQ_sv_va, 1.0, 1.0)
    else:
        pass
    if len(dQ_sv_vm[4]) > 0:
        dQ_dVm = csc_add_ff(dQ_dVm, dQ_sv_vm, 1.0, 1.0)
    else:
        pass
    dQ_dIfpvsc = csc_zeros(nkq, nifp)  # fully empty
    dQ_dPtvsc = csc_zeros(nkq, npt)  # fully empty
    dQ_dQtvsc = deriv.dPQ_dPQft_csc(nbus, nvsc, i_k_q, u_vsc_qt, T_vsc)
    dQ_dPfhvdc = csc_zeros(nkq, nhvdc)  # fully empty
    dQ_dPthvdc = csc_zeros(nkq, nhvdc)  # fully empty
    dQ_dQfhvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_q, hvdc_range, F_hvdc)
    dQ_dQthvdc = deriv.dPQ_dPQft_csc(nbus, nhvdc, i_k_q, hvdc_range, T_hvdc)
    dQ_dm = cx_csc_imag(deriv.dSbus_dm_csc(nbus, i_k_q, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dQ_dtau = cx_csc_imag(deriv.dSbus_dtau_csc(nbus, i_k_q, u_cbr_tau, F, T, Ys, tap, V))

    # Express each independent controller-sharing equation directly in the Q
    # block, before assembling the full Jacobian. Other equation rows are never
    # converted or projected.
    dQ_dVa = assemble_remote_q_block(dQ_dVa, ordinary_q_count, sharing_source_positions, sharing_reference_positions,
                                     sharing_ratios)
    dQ_dVm = assemble_remote_q_block(dQ_dVm, ordinary_q_count, sharing_source_positions, sharing_reference_positions,
                                     sharing_ratios)
    dQ_dIfpvsc = assemble_remote_q_block(dQ_dIfpvsc, ordinary_q_count, sharing_source_positions,
                                         sharing_reference_positions, sharing_ratios)
    dQ_dPtvsc = assemble_remote_q_block(dQ_dPtvsc, ordinary_q_count, sharing_source_positions,
                                        sharing_reference_positions, sharing_ratios)
    dQ_dQtvsc = assemble_remote_q_block(dQ_dQtvsc, ordinary_q_count, sharing_source_positions,
                                        sharing_reference_positions, sharing_ratios)
    dQ_dPfhvdc = assemble_remote_q_block(dQ_dPfhvdc, ordinary_q_count, sharing_source_positions,
                                         sharing_reference_positions, sharing_ratios)
    dQ_dPthvdc = assemble_remote_q_block(dQ_dPthvdc, ordinary_q_count, sharing_source_positions,
                                         sharing_reference_positions, sharing_ratios)
    dQ_dQfhvdc = assemble_remote_q_block(dQ_dQfhvdc, ordinary_q_count, sharing_source_positions,
                                         sharing_reference_positions, sharing_ratios)
    dQ_dQthvdc = assemble_remote_q_block(dQ_dQthvdc, ordinary_q_count, sharing_source_positions,
                                         sharing_reference_positions, sharing_ratios)
    dQ_dm = assemble_remote_q_block(dQ_dm, ordinary_q_count, sharing_source_positions, sharing_reference_positions,
                                    sharing_ratios)
    dQ_dtau = assemble_remote_q_block(dQ_dtau, ordinary_q_count, sharing_source_positions, sharing_reference_positions,
                                      sharing_ratios)

    # -------- ROW 3 (Losses VSCs) --------
    dLvsc_dVa = csc_zeros(nvsc, nva)  # fully empty
    dLvsc_dVm = deriv.dLossvsc_dVm_curr_csc(nvsc, nbus, i_u_vm, alpha2, alpha3, Vm, Pt_vsc, Qt_vsc,
                                            T_vsc, Ifp_vsc, Va, Fdcp_vsc, Fdcn_vsc)
    dLvsc_dIfpvsc = deriv.dLossvsc_dIfp_csc(nvsc, u_vsc_ifp, loss_current_voltage)
    dLvsc_dPtvsc = deriv.dLossvsc_dPtvsc_csc(nvsc, u_vsc_pt, alpha2, alpha3, Vm, Pt_vsc, Qt_vsc, T_vsc)
    dLvsc_dQtvsc = deriv.dLossvsc_dQtvsc_csc(nvsc, u_vsc_qt, alpha2, alpha3, Vm, Pt_vsc, Qt_vsc, T_vsc)
    dLvsc_dPfhvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dPthvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dQfhvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dQthvdc = csc_zeros(nvsc, nhvdc)  # fully empty
    dLvsc_dm = csc_zeros(nvsc, nm)  # fully empty
    dLvsc_dtau = csc_zeros(nvsc, ntau)  # fully empty

    # -------- ROW 4 (max current VSCs) --------
    dImax_dVa = csc_zeros(nimax, nva)  # fully empty
    dImax_dVm = deriv.dImaxvsc_dVm_csc(nbus, k_vsc_imax, i_u_vm, Pt_vsc, Qt_vsc, Vm, T_vsc)
    dImax_dIfpvsc = csc_zeros(nimax, nifp)  # fully empty
    dImax_dPtvsc = deriv.dImaxvsc_dPQ_csc(nvsc, k_vsc_imax, u_vsc_pt, Pt_vsc, Vm, T_vsc)
    dImax_dQtvsc = deriv.dImaxvsc_dPQ_csc(nvsc, k_vsc_imax, u_vsc_qt, Qt_vsc, Vm, T_vsc)
    dImax_dPfhvdc = csc_zeros(nimax, nhvdc)  # fully empty
    dImax_dPthvdc = csc_zeros(nimax, nhvdc)  # fully empty
    dImax_dQfhvdc = csc_zeros(nimax, nhvdc)  # fully empty
    dImax_dQthvdc = csc_zeros(nimax, nhvdc)  # fully empty
    dImax_dm = csc_zeros(nimax, nm)  # fully empty
    dImax_dtau = csc_zeros(nimax, ntau)  # fully empty

    # -------- ROW 5 (Pdc voltage-droop equations: Udc * Ifp - droop(u) = 0) --------
    dDroop_dVa = csc_zeros(n_droop, nva)  # fully empty
    dDroop_dVm = deriv.dUdcIfp_dVm_csc(n_droop, nbus, i_u_vm, k_vsc_pfp_droop, droop_factor,
                                       Va, Fdcp_vsc, Fdcn_vsc)
    dDroop_dIfpvsc = deriv.dUdcIfp_dIfp_csc(n_droop, nvsc, k_vsc_pfp_droop, u_vsc_ifp, Udc_vsc)
    dDroop_dPtvsc = csc_zeros(n_droop, npt)  # fully empty
    dDroop_dQtvsc = csc_zeros(n_droop, nqt)  # fully empty
    dDroop_dPfhvdc = csc_zeros(n_droop, nhvdc)  # fully empty
    dDroop_dPthvdc = csc_zeros(n_droop, nhvdc)  # fully empty
    dDroop_dQfhvdc = csc_zeros(n_droop, nhvdc)  # fully empty
    dDroop_dQthvdc = csc_zeros(n_droop, nhvdc)  # fully empty
    dDroop_dm = csc_zeros(n_droop, nm)  # fully empty
    dDroop_dtau = csc_zeros(n_droop, ntau)  # fully empty

    # -------- ROW 6 (fixed Pdc equations: Udc * Ifp - Pdc_set = 0) --------
    dPdc_dVa = csc_zeros(n_pdc, nva)  # fully empty (DC bus angles are not unknowns)
    dPdc_dVm = deriv.dUdcIfp_dVm_csc(n_pdc, nbus, i_u_vm, k_vsc_pdc, pdc_factor,
                                     Va, Fdcp_vsc, Fdcn_vsc)
    dPdc_dIfpvsc = deriv.dUdcIfp_dIfp_csc(n_pdc, nvsc, k_vsc_pdc, u_vsc_ifp, Udc_vsc)
    dPdc_dPtvsc = csc_zeros(n_pdc, npt)  # fully empty
    dPdc_dQtvsc = csc_zeros(n_pdc, nqt)  # fully empty
    dPdc_dPfhvdc = csc_zeros(n_pdc, nhvdc)  # fully empty
    dPdc_dPthvdc = csc_zeros(n_pdc, nhvdc)  # fully empty
    dPdc_dQfhvdc = csc_zeros(n_pdc, nhvdc)  # fully empty
    dPdc_dQthvdc = csc_zeros(n_pdc, nhvdc)  # fully empty
    dPdc_dm = csc_zeros(n_pdc, nm)  # fully empty
    dPdc_dtau = csc_zeros(n_pdc, ntau)  # fully empty

    # -------- ROW 7 (bipolar Vm_dc pole-to-pole: (V[F].real - V[F_dcn].real) - Udc_set = 0) --------
    dVmdcDiff_dVa = csc_zeros(n_vmdc, nva)  # fully empty (DC bus angles are not unknowns)
    dVmdcDiff_dVm = deriv.dVmdcDiff_dVm_csc(n_vmdc, nbus, i_u_vm, k_vsc_vmdc_diff, Fdcp_vsc, Fdcn_vsc, Va)
    dVmdcDiff_dIfpvsc = csc_zeros(n_vmdc, nifp)  # fully empty
    dVmdcDiff_dPtvsc = csc_zeros(n_vmdc, npt)  # fully empty
    dVmdcDiff_dQtvsc = csc_zeros(n_vmdc, nqt)  # fully empty
    dVmdcDiff_dPfhvdc = csc_zeros(n_vmdc, nhvdc)  # fully empty
    dVmdcDiff_dPthvdc = csc_zeros(n_vmdc, nhvdc)  # fully empty
    dVmdcDiff_dQfhvdc = csc_zeros(n_vmdc, nhvdc)  # fully empty
    dVmdcDiff_dQthvdc = csc_zeros(n_vmdc, nhvdc)  # fully empty
    dVmdcDiff_dm = csc_zeros(n_vmdc, nm)  # fully empty
    dVmdcDiff_dtau = csc_zeros(n_vmdc, ntau)  # fully empty

    # -------- ROW 8 (DC bus current balance, replaces the DC power balance) --------
    dIdc_dVa = csc_zeros(n_idc, nva)  # fully empty (DC bus angles are not unknowns)
    dIdc_dVm = deriv.dIdc_dVm_csc(nbus, i_u_vm, dc_rows, Yp, Yi, Yx, Va, Vdc_bus, S0r, Y0r)
    dIdc_dIfpvsc = deriv.dIdc_dIfp_csc(nbus, dc_rows, u_vsc_ifp, Fdcp_vsc, Fdcn_vsc)
    dIdc_dPtvsc = csc_zeros(n_idc, npt)  # fully empty
    dIdc_dQtvsc = csc_zeros(n_idc, nqt)  # fully empty
    dIdc_dPfhvdc = csc_zeros(n_idc, nhvdc)  # fully empty
    dIdc_dPthvdc = csc_zeros(n_idc, nhvdc)  # fully empty
    dIdc_dQfhvdc = csc_zeros(n_idc, nhvdc)  # fully empty
    dIdc_dQthvdc = csc_zeros(n_idc, nhvdc)  # fully empty
    dIdc_dm = csc_zeros(n_idc, nm)  # fully empty
    dIdc_dtau = csc_zeros(n_idc, ntau)  # fully empty

    # -------- ROW 9 (loss HVDCs) --------
    dLhvdc_dVa = csc_zeros(nhvdc, nva)  # fully empty
    dLhvdc_dVm = deriv.dLosshvdc_dVm_csc(nhvdc, nbus, i_u_vm, Vm, Pf_hvdc, hvdc_r, F_hvdc)
    dLhvdc_dIfpvsc = csc_zeros(nhvdc, nifp)  # fully empty
    dLhvdc_dPtvsc = csc_zeros(nhvdc, npt)  # fully empty
    dLhvdc_dQtvsc = csc_zeros(nhvdc, nqt)  # fully empty
    dLhvdc_dPfhvdc = deriv.dLosshvdc_dPfhvdc_csc(nhvdc, Vm, hvdc_r, F_hvdc)
    dLhvdc_dPthvdc = deriv.dLosshvdc_dPthvdc_csc(nhvdc)
    dLhvdc_dQfhvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dLhvdc_dQthvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dLhvdc_dm = csc_zeros(nhvdc, nm)  # fully empty
    dLhvdc_dtau = csc_zeros(nhvdc, ntau)  # fully empty

    # -------- ROW 10 (inj HVDCs) --------
    dInjhvdc_dVa = csc_zeros(nhvdc, nva)  # fully empty
    # the residual droop term uses Vm (see compute_f), so the block lives in the Vm columns
    dInjhvdc_dVm = deriv.dInjhvdc_dVa_csc(nhvdc, nbus, i_u_vm, hvdc_droop, F_hvdc, T_hvdc)
    dInjhvdc_dIfpvsc = csc_zeros(nhvdc, nifp)  # fully empty
    dInjhvdc_dPtvsc = csc_zeros(nhvdc, npt)  # fully empty
    dInjhvdc_dQtvsc = csc_zeros(nhvdc, nqt)  # fully empty
    dInjhvdc_dPfhvdc = deriv.dInjhvdc_dPfhvdc_csc(nhvdc)
    dInjhvdc_dPthvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dInjhvdc_dQfhvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dInjhvdc_dQthvdc = csc_zeros(nhvdc, nhvdc)  # fully empty
    dInjhvdc_dm = csc_zeros(nhvdc, nm)  # fully empty
    dInjhvdc_dtau = csc_zeros(nhvdc, ntau)  # fully empty

    # -------- ROW 11 (Pf) --------
    dPf_dVa = cx_csc_real(deriv.dSf_dVa_csc(nbus, k_cbr_pf, i_u_va, yft_cbr, V, F, T))
    dPf_dVm = cx_csc_real(deriv.dSf_dVm_csc(nbus, k_cbr_pf, i_u_vm, yff_cbr, yft_cbr, Vm, Va, F, T))
    dPf_dIfpvsc = csc_zeros(npq_f, nifp)  # fully empty
    dPf_dPtvsc = csc_zeros(npq_f, npt)  # fully empty
    dPf_dQtvsc = csc_zeros(npq_f, nqt)  # fully empty
    dPf_dPfhvdc = csc_zeros(npq_f, nhvdc)  # fully empty
    dPf_dPthvdc = csc_zeros(npq_f, nhvdc)  # fully empty
    dPf_dQfhvdc = csc_zeros(npq_f, nhvdc)  # fully empty
    dPf_dQthvdc = csc_zeros(npq_f, nhvdc)  # fully empty
    dPf_dm = cx_csc_real(deriv.dSf_dm_csc(nbr, k_cbr_pf, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dPf_dtau = cx_csc_real(deriv.dSf_dtau_csc(nbr, k_cbr_pf, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 12 (Pt) --------
    dPt_dVa = cx_csc_real(deriv.dSt_dVa_csc(nbus, k_cbr_pt, i_u_va, ytf_cbr, V, F, T))
    dPt_dVm = cx_csc_real(deriv.dSt_dVm_csc(nbus, k_cbr_pt, i_u_vm, ytt_cbr, ytf_cbr, Vm, Va, F, T))
    dPt_dIfpvsc = csc_zeros(npq_t, nifp)  # fully empty
    dPt_dPtvsc = csc_zeros(npq_t, npt)  # fully empty
    dPt_dQtvsc = csc_zeros(npq_t, nqt)  # fully empty
    dPt_dPfhvdc = csc_zeros(npq_t, nhvdc)  # fully empty
    dPt_dPthvdc = csc_zeros(npq_t, nhvdc)  # fully empty
    dPt_dQfhvdc = csc_zeros(npq_t, nhvdc)  # fully empty
    dPt_dQthvdc = csc_zeros(npq_t, nhvdc)  # fully empty
    dPt_dm = cx_csc_real(deriv.dSt_dm_csc(nbr, k_cbr_pt, u_cbr_m, F, T, Ys, tap, tap_modules, V))
    dPt_dtau = cx_csc_real(deriv.dSt_dtau_csc(nbr, k_cbr_pt, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 13 (Qf) --------
    dQf_dVa = cx_csc_imag(deriv.dSf_dVa_csc(nbus, k_cbr_qf, i_u_va, yft_cbr, V, F, T))
    dQf_dVm = cx_csc_imag(deriv.dSf_dVm_csc(nbus, k_cbr_qf, i_u_vm, yff_cbr, yft_cbr, Vm, Va, F, T))
    dQf_dIfpvsc = csc_zeros(nqq_f, nifp)  # fully empty
    dQf_dPtvsc = csc_zeros(nqq_f, npt)  # fully empty
    dQf_dQtvsc = csc_zeros(nqq_f, nqt)  # fully empty
    dQf_dPfhvdc = csc_zeros(nqq_f, nhvdc)  # fully empty
    dQf_dPthvdc = csc_zeros(nqq_f, nhvdc)  # fully empty
    dQf_dQfhvdc = csc_zeros(nqq_f, nhvdc)  # fully empty
    dQf_dQthvdc = csc_zeros(nqq_f, nhvdc)  # fully empty
    dQf_dm = cx_csc_imag(deriv.dSf_dm_csc(nbr, k_cbr_qf, u_cbr_m, F, T, Ys, Bc, tap, tap_modules, V))
    dQf_dtau = cx_csc_imag(deriv.dSf_dtau_csc(nbr, k_cbr_qf, u_cbr_tau, F, T, Ys, tap, V))

    # -------- ROW 14 (Qt) --------
    dQt_dVa = cx_csc_imag(deriv.dSt_dVa_csc(nbus, k_cbr_qt, i_u_va, ytf_cbr, V, F, T))
    dQt_dVm = cx_csc_imag(deriv.dSt_dVm_csc(nbus, k_cbr_qt, i_u_vm, ytt_cbr, ytf_cbr, Vm, Va, F, T))
    dQt_dIfpvsc = csc_zeros(nqq_t, nifp)  # fully empty
    dQt_dPtvsc = csc_zeros(nqq_t, npt)  # fully empty
    dQt_dQtvsc = csc_zeros(nqq_t, nqt)  # fully empty
    dQt_dPfhvdc = csc_zeros(nqq_t, nhvdc)  # fully empty
    dQt_dPthvdc = csc_zeros(nqq_t, nhvdc)  # fully empty
    dQt_dQfhvdc = csc_zeros(nqq_t, nhvdc)  # fully empty
    dQt_dQthvdc = csc_zeros(nqq_t, nhvdc)  # fully empty
    dQt_dm = cx_csc_imag(deriv.dSt_dm_csc(nbr, k_cbr_qt, u_cbr_m, F, T, Ys, tap, tap_modules, V))
    dQt_dtau = cx_csc_imag(deriv.dSt_dtau_csc(nbr, k_cbr_qt, u_cbr_tau, F, T, Ys, tap, V))

    # compose the Jacobian: 14 block-rows x 11 block-columns
    J = csc_stack_2d_ff(mats=[
        dP_dVa, dP_dVm, dP_dIfpvsc, dP_dPtvsc, dP_dQtvsc,
        dP_dPfhvdc, dP_dPthvdc, dP_dQfhvdc, dP_dQthvdc, dP_dm, dP_dtau,

        dQ_dVa, dQ_dVm, dQ_dIfpvsc, dQ_dPtvsc, dQ_dQtvsc,
        dQ_dPfhvdc, dQ_dPthvdc, dQ_dQfhvdc, dQ_dQthvdc, dQ_dm, dQ_dtau,

        dLvsc_dVa, dLvsc_dVm, dLvsc_dIfpvsc, dLvsc_dPtvsc, dLvsc_dQtvsc,
        dLvsc_dPfhvdc, dLvsc_dPthvdc, dLvsc_dQfhvdc, dLvsc_dQthvdc, dLvsc_dm, dLvsc_dtau,

        dImax_dVa, dImax_dVm, dImax_dIfpvsc, dImax_dPtvsc, dImax_dQtvsc,
        dImax_dPfhvdc, dImax_dPthvdc, dImax_dQfhvdc, dImax_dQthvdc, dImax_dm, dImax_dtau,

        dDroop_dVa, dDroop_dVm, dDroop_dIfpvsc, dDroop_dPtvsc, dDroop_dQtvsc,
        dDroop_dPfhvdc, dDroop_dPthvdc, dDroop_dQfhvdc, dDroop_dQthvdc, dDroop_dm, dDroop_dtau,

        dPdc_dVa, dPdc_dVm, dPdc_dIfpvsc, dPdc_dPtvsc, dPdc_dQtvsc,
        dPdc_dPfhvdc, dPdc_dPthvdc, dPdc_dQfhvdc, dPdc_dQthvdc, dPdc_dm, dPdc_dtau,

        dVmdcDiff_dVa, dVmdcDiff_dVm, dVmdcDiff_dIfpvsc, dVmdcDiff_dPtvsc, dVmdcDiff_dQtvsc,
        dVmdcDiff_dPfhvdc, dVmdcDiff_dPthvdc, dVmdcDiff_dQfhvdc, dVmdcDiff_dQthvdc, dVmdcDiff_dm, dVmdcDiff_dtau,

        dIdc_dVa, dIdc_dVm, dIdc_dIfpvsc, dIdc_dPtvsc, dIdc_dQtvsc,
        dIdc_dPfhvdc, dIdc_dPthvdc, dIdc_dQfhvdc, dIdc_dQthvdc, dIdc_dm, dIdc_dtau,

        dLhvdc_dVa, dLhvdc_dVm, dLhvdc_dIfpvsc, dLhvdc_dPtvsc, dLhvdc_dQtvsc,
        dLhvdc_dPfhvdc, dLhvdc_dPthvdc, dLhvdc_dQfhvdc, dLhvdc_dQthvdc, dLhvdc_dm, dLhvdc_dtau,

        dInjhvdc_dVa, dInjhvdc_dVm, dInjhvdc_dIfpvsc, dInjhvdc_dPtvsc, dInjhvdc_dQtvsc,
        dInjhvdc_dPfhvdc, dInjhvdc_dPthvdc, dInjhvdc_dQfhvdc, dInjhvdc_dQthvdc, dInjhvdc_dm, dInjhvdc_dtau,

        dPf_dVa, dPf_dVm, dPf_dIfpvsc, dPf_dPtvsc, dPf_dQtvsc,
        dPf_dPfhvdc, dPf_dPthvdc, dPf_dQfhvdc, dPf_dQthvdc, dPf_dm, dPf_dtau,

        dPt_dVa, dPt_dVm, dPt_dIfpvsc, dPt_dPtvsc, dPt_dQtvsc,
        dPt_dPfhvdc, dPt_dPthvdc, dPt_dQfhvdc, dPt_dQthvdc, dPt_dm, dPt_dtau,

        dQf_dVa, dQf_dVm, dQf_dIfpvsc, dQf_dPtvsc, dQf_dQtvsc,
        dQf_dPfhvdc, dQf_dPthvdc, dQf_dQfhvdc, dQf_dQthvdc, dQf_dm, dQf_dtau,

        dQt_dVa, dQt_dVm, dQt_dIfpvsc, dQt_dPtvsc, dQt_dQtvsc,
        dQt_dPfhvdc, dQt_dPthvdc, dQt_dQfhvdc, dQt_dQthvdc, dQt_dm, dQt_dtau,

    ], n_rows=14, n_cols=11)

    return J

def calc_autodiff_jacobian(func: Callable[[Vec], Vec], x: Vec, h=1e-8) -> CscTuple:
    """
    Compute the Jacobian matrix of `func` at `x` using finite differences.

    :param func: function accepting a vector x and args, and returning either a vector or a
                 tuple where the first argument is a vector and the second.
    :param x: Point at which to evaluate the Jacobian (numpy array).
    :param h: Small step for finite difference.
    :return: Jacobian matrix as a CscTuple matrix.
    """
    nx = len(x)
    f0 = func(x)

    n_rows = len(f0)

    jac = lil_matrix((n_rows, nx))

    for j in range(nx):
        x_plus_h = np.copy(x)
        x_plus_h[j] += h
        f_plus_h = func(x_plus_h)
        row = (f_plus_h - f0) / h
        for i in range(n_rows):
            if row[i] != 0.0:
                jac[i, j] = row[i]

    return scipy_to_mat(jac.tocsc())

@njit(cache=True)
def add_upfc_nodal_power(Scalc: CxVec,
                         upfc_f: IntVec,
                         upfc_t: IntVec,
                         upfc_pset: Vec,
                         upfc_s_to: CxVec,
                         upfc_s2: Vec,
                         upfc_r: Vec,
                         upfc_control_mode: IntVec,
                         upfc_vcr: CxVec,
                         upfc_ys: CxVec,
                         upfc_shunt_clamped: BoolVec,
                         upfc_qsh_fixed: Vec,
                         V: CxVec,
                         Vm: Vec) -> None:
    """
    Add series-shunt UPFC nodal power contributions to Scalc in place.

    :param Scalc: Complex nodal power vector (p.u.)
    :param upfc_f: Precomputed UPFC from-bus indices
    :param upfc_t: Precomputed UPFC to-bus indices
    :param upfc_pset: Precomputed UPFC active power setpoints (p.u.)
    :param upfc_s_to: Precomputed UPFC complex power setpoints (p.u.)
    :param upfc_s2: Precomputed |S_set|^2 per UPFC (p.u.^2)
    :param upfc_r: Precomputed UPFC series resistance (p.u.)
    :param upfc_control_mode: UPFC control modes (0=PowerFlow, 1=SeriesVoltage)
    :param upfc_vcr: Complex series injected voltage (p.u.) for SeriesVoltage mode
    :param upfc_ys: Series admittance (p.u.) for SeriesVoltage mode
    :param upfc_shunt_clamped: Flags indicating UPFCs whose shunt Q is clamped at limit
    :param upfc_qsh_fixed: Clamped shunt reactive power injections (p.u.)
    :param V: Complex bus voltages (p.u.)
    :param Vm: Bus voltage magnitudes (p.u.)
    """
    for k in range(len(upfc_f)):
        f: int = upfc_f[k]
        t: int = upfc_t[k]
        if upfc_control_mode[k] == 1:
            v_f_eff: complex = V[f] + upfc_vcr[k]
            i_s: complex = upfc_ys[k] * (v_f_eff - V[t])
            p_f: float = (v_f_eff * np.conj(i_s)).real
            q_f: float = (V[f] * np.conj(i_s)).imag - upfc_qsh_fixed[k] if upfc_shunt_clamped[k] else 0.0
            Scalc[f] += complex(p_f, q_f)
            Scalc[t] -= V[t] * np.conj(i_s)
        else:
            vm_t: float = Vm[t]
            p_loss_se: float = upfc_s2[k] / (vm_t * vm_t + 1e-20) * upfc_r[k]
            q_f = 0.0
            if upfc_shunt_clamped[k]:
                is_pu: complex = np.conj(upfc_s_to[k] / (V[t] + 1e-20))
                q_se_f: float = (V[f] * np.conj(is_pu)).imag
                q_f = q_se_f - upfc_qsh_fixed[k]
            else:
                pass
            Scalc[f] += complex(upfc_pset[k] + p_loss_se, q_f)
            Scalc[t] -= upfc_s_to[k]


@njit(cache=True)
def build_dPupfc_dVm_csc(nbus: int,
                         i_k_p: IntVec,
                         i_u_vm: IntVec,
                         upfc_f: IntVec,
                         upfc_t: IntVec,
                         upfc_r: Vec,
                         upfc_s2: Vec,
                         upfc_control_mode: IntVec,
                         upfc_vcr: CxVec,
                         upfc_ys: CxVec,
                         V: CxVec,
                         Vm: Vec) -> CscTuple:
    """
    Build the CscTuple Jacobian block dP_upfc / dVm directly in (i_k_p, i_u_vm) coordinates.

    :param nbus: Number of buses
    :param i_k_p: Active-power equation bus indices
    :param i_u_vm: Unknown voltage-magnitude bus indices
    :param upfc_f: Precomputed UPFC from-bus indices
    :param upfc_t: Precomputed UPFC to-bus indices
    :param upfc_r: Precomputed UPFC series resistance (p.u.)
    :param upfc_s2: Precomputed |S_set|^2 per UPFC (p.u.^2)
    :param Vm: Bus voltage magnitudes (p.u.)
    :return: Sparse CscTuple matrix of shape (len(i_k_p), len(i_u_vm))
    """
    n_rows: int = len(i_k_p)
    n_cols: int = len(i_u_vm)
    n_upfc: int = len(upfc_f)
    if n_upfc == 0 or n_rows == 0 or n_cols == 0:
        return csc_zeros(n_rows, n_cols)
    else:
        pass

    row_lookup: IntVec = make_lookup(nbus, i_k_p)
    col_lookup: IntVec = make_lookup(nbus, i_u_vm)

    col_counts: IntVec = np.zeros(n_cols, dtype=np.int32)
    raw_rows: IntVec = np.empty(n_upfc, dtype=np.int32)
    raw_cols: IntVec = np.empty(n_upfc, dtype=np.int32)
    raw_vals: Vec = np.empty(n_upfc, dtype=np.float64)
    nnz: int = 0

    for k in range(n_upfc):
        r_idx: int = row_lookup[upfc_f[k]]
        c_idx: int = col_lookup[upfc_t[k]]
        if upfc_control_mode[k] == 0 and r_idx >= 0 and c_idx >= 0 and upfc_r[k] != 0.0:
            vm_t: float = Vm[upfc_t[k]]
            val: float = -2.0 * upfc_r[k] * upfc_s2[k] / (vm_t * vm_t * vm_t + 1e-20)
            if val != 0.0:
                raw_rows[nnz] = r_idx
                raw_cols[nnz] = c_idx
                raw_vals[nnz] = val
                col_counts[c_idx] += 1
                nnz += 1
            else:
                pass
        else:
            pass

    if nnz == 0:
        return csc_zeros(n_rows, n_cols)
    else:
        pass

    _, _, mat_indices, mat_indptr, mat_data = csc_empty(n_rows, n_cols, nnz, False)
    pos: int = 0
    for c in range(n_cols):
        mat_indptr[c] = pos
        pos += col_counts[c]
    mat_indptr[n_cols] = pos

    write_ptr: IntVec = mat_indptr[:-1].copy()
    for k in range(nnz):
        c = raw_cols[k]
        dst: int = write_ptr[c]
        mat_indices[dst] = raw_rows[k]
        mat_data[dst] = raw_vals[k]
        write_ptr[c] = dst + 1

    return n_rows, n_cols, mat_indices, mat_indptr, mat_data


@njit(cache=True)
def build_upfc_sv_jacobian_csc(nbus: int,
                               i_k_p: IntVec,
                               i_k_q: IntVec,
                               i_u_va: IntVec,
                               i_u_vm: IntVec,
                               upfc_f: IntVec,
                               upfc_t: IntVec,
                               upfc_control_mode: IntVec,
                               upfc_vcr: CxVec,
                               upfc_ys: CxVec,
                               V: CxVec,
                               Vm: Vec) -> Tuple[CscTuple, CscTuple, CscTuple, CscTuple]:
    """Build exact (dP_dVa, dP_dVm, dQ_dVa, dQ_dVm) CscTuple blocks directly for SeriesVoltage UPFCs."""
    n_kp: int = len(i_k_p)
    n_kq: int = len(i_k_q)
    n_va: int = len(i_u_va)
    n_vm: int = len(i_u_vm)
    n_u: int = len(upfc_f)
    p_lookup: IntVec = make_lookup(nbus, i_k_p)
    q_lookup: IntVec = make_lookup(nbus, i_k_q)
    va_lookup: IntVec = make_lookup(nbus, i_u_va)
    vm_lookup: IntVec = make_lookup(nbus, i_u_vm)

    pva_cnt: IntVec = np.zeros(n_va, dtype=np.int32)
    pvm_cnt: IntVec = np.zeros(n_vm, dtype=np.int32)
    qva_cnt: IntVec = np.zeros(n_va, dtype=np.int32)
    qvm_cnt: IntVec = np.zeros(n_vm, dtype=np.int32)

    pva_nnz: int = 0
    pvm_nnz: int = 0
    qva_nnz: int = 0
    qvm_nnz: int = 0

    for k in range(n_u):
        if upfc_control_mode[k] == 1:
            f: int = upfc_f[k]
            t: int = upfc_t[k]
            pf_r: int = p_lookup[f]
            pt_r: int = p_lookup[t]
            qt_r: int = q_lookup[t]
            vaf_c: int = va_lookup[f]
            vat_c: int = va_lookup[t]
            vmf_c: int = vm_lookup[f]
            vmt_c: int = vm_lookup[t]

            p_rows: int = (1 if pf_r >= 0 else 0) + (1 if pt_r >= 0 else 0)
            if p_rows > 0:
                if vaf_c >= 0:
                    pva_cnt[vaf_c] += p_rows
                    pva_nnz += p_rows
                if vat_c >= 0:
                    pva_cnt[vat_c] += p_rows
                    pva_nnz += p_rows
                if vmf_c >= 0:
                    pvm_cnt[vmf_c] += p_rows
                    pvm_nnz += p_rows
                if vmt_c >= 0:
                    pvm_cnt[vmt_c] += p_rows
                    pvm_nnz += p_rows

            if qt_r >= 0:
                if vaf_c >= 0:
                    qva_cnt[vaf_c] += 1
                    qva_nnz += 1
                if vat_c >= 0:
                    qva_cnt[vat_c] += 1
                    qva_nnz += 1
                if vmf_c >= 0:
                    qvm_cnt[vmf_c] += 1
                    qvm_nnz += 1
                if vmt_c >= 0:
                    qvm_cnt[vmt_c] += 1
                    qvm_nnz += 1

    _, _, pva_indices, pva_indptr, pva_data = csc_empty(n_kp, n_va, pva_nnz, False)
    _, _, pvm_indices, pvm_indptr, pvm_data = csc_empty(n_kp, n_vm, pvm_nnz, False)
    _, _, qva_indices, qva_indptr, qva_data = csc_empty(n_kq, n_va, qva_nnz, False)
    _, _, qvm_indices, qvm_indptr, qvm_data = csc_empty(n_kq, n_vm, qvm_nnz, False)

    pos: int = 0
    for c in range(n_va):
        pva_indptr[c] = pos
        pos += pva_cnt[c]
        pva_cnt[c] = pva_indptr[c]
    pva_indptr[n_va] = pos

    pos = 0
    for c in range(n_vm):
        pvm_indptr[c] = pos
        pos += pvm_cnt[c]
        pvm_cnt[c] = pvm_indptr[c]
    pvm_indptr[n_vm] = pos

    pos = 0
    for c in range(n_va):
        qva_indptr[c] = pos
        pos += qva_cnt[c]
        qva_cnt[c] = qva_indptr[c]
    qva_indptr[n_va] = pos

    pos = 0
    for c in range(n_vm):
        qvm_indptr[c] = pos
        pos += qvm_cnt[c]
        qvm_cnt[c] = qvm_indptr[c]
    qvm_indptr[n_vm] = pos

    for k in range(n_u):
        if upfc_control_mode[k] == 1:
            f = upfc_f[k]
            t = upfc_t[k]
            vf: complex = V[f]
            vt: complex = V[t]
            vf_eff: complex = vf + upfc_vcr[k]
            ys: complex = upfc_ys[k]
            ysc: complex = np.conj(ys)
            isc: complex = np.conj(ys * (vf_eff - vt))
            ef: complex = vf / (Vm[f] + 1e-20)
            et: complex = vt / (Vm[t] + 1e-20)

            pf_r = p_lookup[f]
            pt_r = p_lookup[t]
            qt_r = q_lookup[t]
            vaf_c = va_lookup[f]
            vat_c = va_lookup[t]
            vmf_c = vm_lookup[f]
            vmt_c = vm_lookup[t]

            if pf_r >= 0:
                if vaf_c >= 0:
                    dst: int = pva_cnt[vaf_c]
                    pva_indices[dst] = pf_r
                    pva_data[dst] = (1.0j * vf * isc - 1.0j * vf_eff * ysc * np.conj(vf)).real
                    pva_cnt[vaf_c] = dst + 1
                if vat_c >= 0:
                    dst = pva_cnt[vat_c]
                    pva_indices[dst] = pf_r
                    pva_data[dst] = (1.0j * vf_eff * ysc * np.conj(vt)).real
                    pva_cnt[vat_c] = dst + 1
                if vmf_c >= 0:
                    dst = pvm_cnt[vmf_c]
                    pvm_indices[dst] = pf_r
                    pvm_data[dst] = (ef * isc + vf_eff * ysc * np.conj(ef)).real
                    pvm_cnt[vmf_c] = dst + 1
                if vmt_c >= 0:
                    dst = pvm_cnt[vmt_c]
                    pvm_indices[dst] = pf_r
                    pvm_data[dst] = (-vf_eff * ysc * np.conj(et)).real
                    pvm_cnt[vmt_c] = dst + 1

            ds_t_vaf: complex = 1.0j * vt * ysc * np.conj(vf)
            ds_t_vat: complex = -1.0j * vt * (isc + ysc * np.conj(vt))
            ds_t_vmf: complex = -vt * ysc * np.conj(ef)
            ds_t_vmt: complex = -et * isc + vt * ysc * np.conj(et)

            if pt_r >= 0:
                if vaf_c >= 0:
                    dst = pva_cnt[vaf_c]
                    pva_indices[dst] = pt_r
                    pva_data[dst] = ds_t_vaf.real
                    pva_cnt[vaf_c] = dst + 1
                if vat_c >= 0:
                    dst = pva_cnt[vat_c]
                    pva_indices[dst] = pt_r
                    pva_data[dst] = ds_t_vat.real
                    pva_cnt[vat_c] = dst + 1
                if vmf_c >= 0:
                    dst = pvm_cnt[vmf_c]
                    pvm_indices[dst] = pt_r
                    pvm_data[dst] = ds_t_vmf.real
                    pvm_cnt[vmf_c] = dst + 1
                if vmt_c >= 0:
                    dst = pvm_cnt[vmt_c]
                    pvm_indices[dst] = pt_r
                    pvm_data[dst] = ds_t_vmt.real
                    pvm_cnt[vmt_c] = dst + 1

            if qt_r >= 0:
                if vaf_c >= 0:
                    dst = qva_cnt[vaf_c]
                    qva_indices[dst] = qt_r
                    qva_data[dst] = ds_t_vaf.imag
                    qva_cnt[vaf_c] = dst + 1
                if vat_c >= 0:
                    dst = qva_cnt[vat_c]
                    qva_indices[dst] = qt_r
                    qva_data[dst] = ds_t_vat.imag
                    qva_cnt[vat_c] = dst + 1
                if vmf_c >= 0:
                    dst = qvm_cnt[vmf_c]
                    qvm_indices[dst] = qt_r
                    qvm_data[dst] = ds_t_vmf.imag
                    qvm_cnt[vmf_c] = dst + 1
                if vmt_c >= 0:
                    dst = qvm_cnt[vmt_c]
                    qvm_indices[dst] = qt_r
                    qvm_data[dst] = ds_t_vmt.imag
                    qvm_cnt[vmt_c] = dst + 1

    return (
        (n_kp, n_va, pva_indices, pva_indptr, pva_data),
        (n_kp, n_vm, pvm_indices, pvm_indptr, pvm_data),
        (n_kq, n_va, qva_indices, qva_indptr, qva_data),
        (n_kq, n_vm, qvm_indices, qvm_indptr, qvm_data),
    )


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
                                     Vm: Vec, Va: Vec, Ifp_vsc: Vec, St_vsc: CxVec) -> CxVec:
    """
    Summation of magnitudes per bus (complex)
    Used to add effects of VSCs and HVDCs to the traditional branches
    The VSC DC pole powers are rebuilt from the currents and voltages
    The return current is always -Ifp, so no need for it as a variable
    :param nbus:
    :param F_hvdc:
    :param T_hvdc:
    :param Sf_hvdc:
    :param St_hvdc:
    :param Fdcp_vsc:
    :param Fdcn_vsc:
    :param T_vsc:
    :param Vm:
    :param Va:
    :param Ifp_vsc:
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
        Pfp_vsc = Ifp_vsc[i] * Vm[Fdcp_vsc[i]] * np.cos(Va[Fdcp_vsc[i]])
        res[Fdcp_vsc[i]] += Pfp_vsc

        if Fdcn_vsc[i] > -1:
            Pfn_vsc = -Ifp_vsc[i] * Vm[Fdcn_vsc[i]] * np.cos(Va[Fdcn_vsc[i]])
            res[Fdcn_vsc[i]] += Pfn_vsc

        res[T_vsc[i]] += St_vsc[i]

    return res


@njit(cache=True)
def calculate_vsc_currents(nbus: int,
                           Fdcp_vsc: IntVec,
                           Fdcn_vsc: IntVec,
                           Ifp_vsc: Vec) -> CxVec:
    """
    Aggregate the VSC pole current injections per bus, used by
    the DC bus current-balance residuals
    :param nbus: Total number of nodes (buses)
    :param Fdcp_vsc: Node index vector for the positive pole of each VSC
    :param Fdcn_vsc: Node index vector for the neutral/negative pole of each VSC
    :param Ifp_vsc: Positive pole current injections (p.u.)
    :return: vector of current injections per node
    """
    Iconv = np.zeros(nbus, dtype=np.complex128)

    for i in range(len(Fdcp_vsc)):
        # Positive pole
        Iconv[Fdcp_vsc[i]] += Ifp_vsc[i]

        # Neutral pole (if exists, i.e., index > -1) returns the negative current
        if Fdcn_vsc[i] > -1:
            Iconv[Fdcn_vsc[i]] -= Ifp_vsc[i]

    return Iconv


@njit(cache=True)
def calculate_lcc_residuals(indices: IntVec,
                            positive_bus: IntVec,
                            negative_bus: IntVec,
                            ac_bus: IntVec,
                            voltage_base: Vec,
                            modes: IntVec,
                            poles: IntVec,
                            setpoints: Vec,
                            ratios: Vec,
                            taps: Vec,
                            reactance: Vec,
                            resistance: Vec,
                            bridges: Vec,
                            sbase: float,
                            vm: Vec,
                            va: Vec,
                            current: Vec,
                            reactive: Vec,
                            alpha: Vec,
                            overlap: Vec,
                            original_order: Vec,
                            margins: Vec,
                            voltage_rows: IntVec,
                            current_rows: IntVec,
                            power_rows: IntVec,
                            firing_rows: IntVec,
                            extinction_rows: IntVec,
                            margin_current_rows: IntVec,
                            margin_power_rows: IntVec,
                            control_source: IntVec,
                            return_rows: IntVec,
                            source_return_rows: IntVec) -> Tuple[Vec, Vec, Vec, Vec]:
    """Evaluate the four additional equations of each active LCC station.

    The existing converter equations already provide DC current balance, AC
    power injections and converter active-power balance.  Here ``I`` is the
    valve-direction current, ``U`` is the RMS line-to-line valve voltage,
    ``Vd`` is the positive-to-return DC voltage, ``a`` is the firing angle,
    ``mu`` is overlap, and ``n`` is the number of series six-pulse bridges.
    With ``d = mode * pole``, ``I = -d * Ifp * Sbase / Vbase``; consequently
    the same equations apply to rectifiers, inverters and either DC pole.

    In row groups, the residuals before per-unit scaling are::

        bridge:   d * Vd - n * (3 * sqrt(2) / pi * U * cos(a) - (3 * X / pi + 2 * R) * I)
        overlap:  cos(a) - cos(a + mu) - sqrt(2) * X * I / U
        reactive: Q * Sbase - 3 * n * U**2 / (4 * pi * X) * (2 * mu + sin(2 * a) - sin(2 * (a + mu)))
        control:  DC voltage, valve current, DC power, firing angle, or
                  extinction angle minus its selected target.

    Bridge and voltage-control residuals are divided by the DC voltage base;
    reactive and power-control residuals by Sbase; and current-control
    residuals by Sbase / Vbase.  The overlap and angle residuals are already
    dimensionless.  For a transferred margin control, the control row uses
    the scheduled current or power of the selected remote rectifier.

    :param indices: Active LCC station indices.
    :param positive_bus: Active-pole bus indices.
    :param negative_bus: Return-bus indices, or -1.
    :param ac_bus: AC bus indices.
    :param voltage_base: Bus voltage bases in kV.
    :param modes: Rectifier or inverter signs.
    :param poles: DC pole signs.
    :param setpoints: Control targets in physical units.
    :param ratios: Valve-to-primary transformer ratios.
    :param taps: Transformer tap divisors.
    :param reactance: Per-bridge commutation reactances in ohms.
    :param resistance: Per-bridge commutation resistances in ohms.
    :param bridges: Series six-pulse bridge counts.
    :param sbase: System power base in MVA.
    :param vm: Bus voltage magnitudes in per unit.
    :param va: Bus voltage angles in radians.
    :param current: Converter pole currents in per unit.
    :param reactive: Converter reactive powers in per unit.
    :param alpha: Firing angles in radians.
    :param overlap: Overlap angles in radians.
    :param original_order: Scheduled converter orders.
    :param margins: Rectifier margin fractions.
    :param voltage_rows: Local voltage-control rows, indexed within ``indices``.
    :param current_rows: Local current-control rows.
    :param power_rows: Local power-control rows.
    :param firing_rows: Local firing-angle-control rows.
    :param extinction_rows: Local extinction-angle-control rows.
    :param margin_current_rows: Rows controlling a remote current margin.
    :param margin_power_rows: Rows controlling a remote power margin.
    :param control_source: Local or remote source converter for each station row.
    :param return_rows: Station rows with an explicit return bus.
    :param source_return_rows: Source rows with an explicit return bus.
    :return: Voltage, overlap, reactive-power and control residual groups.
    """
    count: int = len(indices)
    positive: IntVec = positive_bus[indices]
    negative: IntVec = negative_bus[indices]
    ac: IntVec = ac_bus[indices]
    base: Vec = voltage_base[positive]

    voltage_dc: Vec = vm[positive] * np.cos(va[positive]) * base

    return_buses: IntVec = negative[return_rows]

    voltage_dc[return_rows] -= vm[return_buses] * np.cos(va[return_buses]) * voltage_base[return_buses]

    direction: IntVec = modes[indices] * poles[indices]

    valve_current: Vec = -direction * current[indices] * sbase / base
    valve_voltage: Vec = vm[ac] * voltage_base[ac] * ratios[indices] / taps[indices]

    x: Vec = reactance[indices]
    n: Vec = bridges[indices]
    bridge: Vec = (direction * voltage_dc - n * (3.0 * np.sqrt(2.0) / np.pi * valve_voltage
                                                 * np.cos(alpha) - (3.0 / np.pi * x + 2.0 * resistance[
                indices]) * valve_current)) / base
    overlap_residual: Vec = (np.cos(alpha) - np.cos(alpha + overlap) - np.sqrt(2.0) * x * valve_current / valve_voltage)
    reactive_residual: Vec = (reactive[indices] - 3.0 * n * valve_voltage ** 2
                              * (2.0 * overlap + np.sin(2.0 * alpha) - np.sin(2.0 * (alpha + overlap)))
                              / (4.0 * np.pi * x * sbase))

    # The precomputed row groups preserve the original station order while
    # selecting only the equation active for each converter.
    control: Vec = np.empty(count)
    target: Vec = setpoints[indices]
    control[voltage_rows] = (voltage_dc[voltage_rows] - target[voltage_rows]) / base[voltage_rows]
    control[current_rows] = (valve_current[current_rows] - target[current_rows]) * base[current_rows] / sbase
    control[power_rows] = (direction[power_rows] * voltage_dc[power_rows] * valve_current[power_rows] - target[
        power_rows]) / sbase
    control[firing_rows] = alpha[firing_rows] - np.deg2rad(target[firing_rows])
    control[extinction_rows] = (
                np.pi - alpha[extinction_rows] - overlap[extinction_rows] - np.deg2rad(target[extinction_rows]))

    # Margin rows use the scheduled source's current or power, not the local
    # inverter's control.  Both groups share the same source preparation.
    source: IntVec = control_source
    source_positive: IntVec = positive_bus[source]
    source_negative: IntVec = negative_bus[source]
    source_base: Vec = voltage_base[source_positive]
    source_direction: IntVec = modes[source] * poles[source]
    source_current: Vec = -source_direction * current[source] * sbase / source_base
    source_voltage: Vec = vm[source_positive] * np.cos(va[source_positive]) * source_base
    source_return: IntVec = source_negative[source_return_rows]
    source_voltage[source_return_rows] -= (vm[source_return] * np.cos(va[source_return]) * voltage_base[source_return])

    minimum: Vec = original_order[source] * (1.0 - margins[source])

    control[margin_current_rows] = ((source_current[margin_current_rows] - minimum[margin_current_rows]) * source_base[
        margin_current_rows] / sbase)
    control[margin_power_rows] = ((source_direction[margin_power_rows] * source_voltage[margin_power_rows] *
                                   source_current[margin_power_rows] - minimum[margin_power_rows]) / sbase)

    return bridge, overlap_residual, reactive_residual, control


class PfAcDcWithNegativePoles(PfFormulationTemplate):
    __slots__ = (
        "nc",
        "logger",
        "use_autodiff_jacobian",
        "V0",
        "S0",
        "I0",
        "Y0",
        "Qmin",
        "Qmax",
        "bus_types",
        "bus_grounded",
        "is_p_controlled",
        "is_q_controlled",
        "is_vm_controlled",
        "is_va_controlled",
        "u_cbr_m",
        "_n_tap_qf_controls",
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
        "u_vsc_ifp",
        "u_vsc_pt",
        "u_vsc_qt",
        "k_vsc_pfp",
        "k_vsc_pfp_droop",
        "k_vsc_pfn",
        "k_vsc_i",
        "k_vsc_pdc",
        "k_vsc_pt",
        "k_vsc_qt",
        "k_vsc_vmdc_diff",
        "k_vsc_has_dc_n",
        "vsc_pfp_set",
        "vsc_pfn_set",
        "vsc_i_set",
        "vsc_pdc_set",
        "vsc_pt_set",
        "vsc_qt_set",
        "vsc_pfp_droop_side",
        "vsc_vmdc_diff_side",
        "hvdc_droop_idx",
        "i_u_vm",
        "i_u_va",
        "i_k_p",
        "i_k_p_dc",
        "i_k_q",
        "Ifp_vsc",
        "Pf_hvdc",
        "Qf_hvdc",
        "Pt_hvdc",
        "Qt_hvdc",
        "Pt_vsc",
        "Qt_vsc",
        "m",
        "tau",
        "adm",
        "discrete_shunt_control",
        "qv_droop_control",
        "static_droop",
        "shunt_droop",
        "sharing_sources",
        "sharing_references",
        "sharing_ratios",
        "sharing_q_indices",
        "sharing_source_positions",
        "sharing_reference_positions",
        "lcc_indices",
        "lcc_voltage_rows", "lcc_current_rows", "lcc_power_rows", "lcc_firing_rows", "lcc_extinction_rows",
        "lcc_margin_current_rows", "lcc_margin_power_rows", "lcc_return_rows", "lcc_source_return_rows",
        "lcc_control_source", "lcc_effective_control", "lcc_voltage_derivative_rows",
        "lcc_current_derivative_rows", "lcc_angle_control_sign",
        "lcc_control_snapshot", "lcc_margin_snapshot", "lcc_original_control_snapshot",
        "lcc_group_members", "lcc_group_ptr", "lcc_control_group_ptr", "lcc_group_inverter",
        "lcc_vm_columns", "lcc_current_columns", "lcc_reactive_columns",
        "lcc_alpha",
        "lcc_overlap",
        "lcc_tap_previous",
        "lcc_tap_direction",
        "lcc_tap_locked",
        "lcc_original_control",
        "lcc_original_order",
        "lcc_margin_source",
        "upfc_indices",
        "upfc_f",
        "upfc_t",
        "upfc_pset",
        "upfc_qset",
        "upfc_r",
        "upfc_s_to",
        "upfc_s2",
        "upfc_qsh_min",
        "upfc_qsh_max",
        "upfc_vcr_max",
        "upfc_control_mode",
        "upfc_vcr",
        "upfc_ys",
        "upfc_shunt_controlled",
        "upfc_shunt_clamped",
        "upfc_qsh_fixed",
        "upfc_shunt_ctrl_idx",
        "upfc_no_shunt_ctrl_idx",
        "statcom_indices",
        "statcom_bus",
        "statcom_vset",
        "statcom_qset",
        "statcom_qmin",
        "statcom_qmax",
        "statcom_snom",
        "statcom_controlled",
        "statcom_clamped",
        "statcom_q_fixed",
        "svc_indices",
        "svc_bus",
        "svc_vset",
        "svc_bset",
        "svc_bmin",
        "svc_bmax",
        "svc_droop",
        "svc_droop_active",
        "svc_controlled",
        "svc_clamped",
        "svc_b_fixed",
        "sync_comp_indices",
        "sync_comp_bus",
        "sync_comp_vset",
        "sync_comp_qset",
        "sync_comp_qmin",
        "sync_comp_qmax",
        "sync_comp_controlled",
        "sync_comp_clamped",
        "sync_comp_q_fixed",
        "u_ser_x",
        "x_ser",
        "ser_x_is_tcsc",
        "ser_x_min",
        "ser_x_max",
        "ser_x_pset",
        "ser_x_f",
        "ser_x_t",
        "ser_x_r",
        "fixed_ser_x",
        "fixed_ser_x_val",
        "ipfc_indices",
        "ipfc_f",
        "ipfc_t",
        "ipfc_pset",
        "ipfc_qset",
        "ipfc_r",
        "ipfc_x",
        "ipfc_control_mode",
        "ipfc_vcr",
        "ipfc_is_master",
        "ipfc_master_pos",
    )

    def __init__(self, V0: CxVec, S0: CxVec, I0: CxVec, Y0: CxVec,
                 Qmin: Vec, Qmax: Vec,
                 nc: NumericalCircuit,
                 options: PowerFlowOptions,
                 logger: Logger):
        """
        Constructor
        :param V0: Initial voltage solution
        :param S0: Set power injections
        :param I0: Set current injections
        :param Y0: Set admittance injections
        :param nc: NumericalCircuit
        :param options: PowerFlowOptions
        :param logger: Logger (modified in-place)
        """
        PfFormulationTemplate.__init__(self, V0=V0, options=options)

        self.nc: NumericalCircuit = nc

        self.logger: Logger = logger

        # set to True to use the finite-difference Jacobian
        self.use_autodiff_jacobian: bool = self.options.use_autodiff_jacobian

        self.V0: CxVec = V0
        self.S0: CxVec = S0
        self.I0: CxVec = I0
        # We move Y0 to Ybus diagonal to improve convergence, so self.Y0 set to zeros
        self.Y0: CxVec = np.zeros_like(Y0)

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
        self.upfc_indices = np.zeros(0, dtype=int)
        self.upfc_f = np.zeros(0, dtype=int)
        self.upfc_t = np.zeros(0, dtype=int)
        self.upfc_pset = np.zeros(0, dtype=float)
        self.upfc_qset = np.zeros(0, dtype=float)
        self.upfc_r = np.zeros(0, dtype=float)
        self.upfc_s_to = np.zeros(0, dtype=complex)
        self.upfc_s2 = np.zeros(0, dtype=float)
        self.upfc_qsh_min = np.zeros(0, dtype=float)
        self.upfc_qsh_max = np.zeros(0, dtype=float)
        self.upfc_vcr_max = np.zeros(0, dtype=float)
        self.upfc_control_mode = np.zeros(0, dtype=int)
        self.upfc_vcr = np.zeros(0, dtype=complex)
        self.upfc_ys = np.zeros(0, dtype=complex)
        self.upfc_shunt_controlled = np.zeros(0, dtype=bool)
        self.upfc_shunt_clamped = np.zeros(0, dtype=bool)
        self.upfc_qsh_fixed = np.zeros(0, dtype=float)
        self.upfc_shunt_ctrl_idx = np.zeros(0, dtype=int)
        self.upfc_no_shunt_ctrl_idx = np.zeros(0, dtype=int)
        self.statcom_indices = np.zeros(0, dtype=int)
        self.statcom_bus = np.zeros(0, dtype=int)
        self.statcom_vset = np.zeros(0, dtype=float)
        self.statcom_qset = np.zeros(0, dtype=float)
        self.statcom_qmin = np.zeros(0, dtype=float)
        self.statcom_qmax = np.zeros(0, dtype=float)
        self.statcom_snom = np.zeros(0, dtype=float)
        self.statcom_controlled = np.zeros(0, dtype=bool)
        self.statcom_clamped = np.zeros(0, dtype=bool)
        self.statcom_q_fixed = np.zeros(0, dtype=float)
        self.svc_indices = np.zeros(0, dtype=int)
        self.svc_bus = np.zeros(0, dtype=int)
        self.svc_vset = np.zeros(0, dtype=float)
        self.svc_bset = np.zeros(0, dtype=float)
        self.svc_bmin = np.zeros(0, dtype=float)
        self.svc_bmax = np.zeros(0, dtype=float)
        self.svc_droop = np.zeros(0, dtype=float)
        self.svc_droop_active = np.zeros(0, dtype=bool)
        self.svc_controlled = np.zeros(0, dtype=bool)
        self.svc_clamped = np.zeros(0, dtype=bool)
        self.svc_b_fixed = np.zeros(0, dtype=float)
        self.sync_comp_indices = np.zeros(0, dtype=int)
        self.sync_comp_bus = np.zeros(0, dtype=int)
        self.sync_comp_vset = np.zeros(0, dtype=float)
        self.sync_comp_qset = np.zeros(0, dtype=float)
        self.sync_comp_qmin = np.zeros(0, dtype=float)
        self.sync_comp_qmax = np.zeros(0, dtype=float)
        self.sync_comp_controlled = np.zeros(0, dtype=bool)
        self.sync_comp_clamped = np.zeros(0, dtype=bool)
        self.sync_comp_q_fixed = np.zeros(0, dtype=float)
        self.u_ser_x = np.zeros(0, dtype=int)
        self.x_ser = np.zeros(0, dtype=float)
        self.ser_x_is_tcsc = np.zeros(0, dtype=bool)
        self.ser_x_min = np.zeros(0, dtype=float)
        self.ser_x_max = np.zeros(0, dtype=float)
        self.ser_x_pset = np.zeros(0, dtype=float)
        self.ser_x_f = np.zeros(0, dtype=int)
        self.ser_x_t = np.zeros(0, dtype=int)
        self.ser_x_r = np.zeros(0, dtype=float)
        self.fixed_ser_x = np.zeros(0, dtype=int)
        self.fixed_ser_x_val = np.zeros(0, dtype=float)
        self.ipfc_indices = np.zeros(0, dtype=int)
        self.ipfc_f = np.zeros(0, dtype=int)
        self.ipfc_t = np.zeros(0, dtype=int)
        self.ipfc_pset = np.zeros(0, dtype=float)
        self.ipfc_qset = np.zeros(0, dtype=float)
        self.ipfc_r = np.zeros(0, dtype=float)
        self.ipfc_x = np.zeros(0, dtype=float)
        self.ipfc_control_mode = np.zeros(0, dtype=int)
        self.ipfc_vcr = np.zeros(0, dtype=complex)
        self.ipfc_is_master = np.zeros(0, dtype=bool)
        self.ipfc_master_pos = np.zeros(0, dtype=int)

        self._set_branch_control_indices()
        self._n_tap_qf_controls: int = len(self.k_cbr_qf)

        # Fill VSC Indices
        self.u_vsc_ifp = np.zeros(0, dtype=int)  # instead of the power
        self.u_vsc_pt = np.zeros(0, dtype=int)
        self.u_vsc_qt = np.zeros(0, dtype=int)
        self.k_vsc_pt = np.zeros(0, dtype=int)
        self.k_vsc_qt = np.zeros(0, dtype=int)
        self.k_vsc_i = np.zeros(0, dtype=int)
        self.vsc_pt_set = np.zeros(0, dtype=float)
        self.vsc_qt_set = np.zeros(0, dtype=float)
        self.vsc_i_set = np.zeros(0, dtype=float)
        self.k_vsc_has_dc_n = np.zeros(0, dtype=int)
        self.k_vsc_pfp_droop = np.zeros(0, dtype=int)  # VSCs whose Pfp follows a Pdc voltage-droop
        self.vsc_pfp_droop_side = np.zeros(0, dtype=int)  # 1 if control1 carries the droop, else 2
        self.k_vsc_vmdc_diff = np.zeros(0, dtype=int)  # bipolar VSCs whose Vm_dc regulates pole-to-pole Udc
        self.vsc_vmdc_diff_side = np.zeros(0, dtype=int)  # 1 if control1 carries the Vm_dc, else 2
        self.k_vsc_pdc = np.zeros(0, dtype=int)  # VSCs whose Pdc fixes (Vfp - Vfn) * Ifp = Pdc_set
        self.vsc_pdc_set = np.zeros(0, dtype=float)  # Pdc setpoints in MW aligned with k_vsc_pdc
        self._set_vsc_control_indices()

        # Starting guesses for Newton's method, not fixed operating angles or
        # limits.  Use 15 degrees firing angle for rectifiers and 150 degrees
        # for inverters, with 10 degrees overlap for both.  The inverter guess
        # therefore starts at 20 degrees extinction angle (180 - 150 - 10).
        # Newton updates both angles; these generic guesses are not derived
        # from the station's setpoints, limits, or initial electrical state.
        self.lcc_alpha: Vec = np.where(nc.converter_data.lcc_mode[self.lcc_indices] > 0,
                                       np.deg2rad(15.0), np.deg2rad(150.0))
        self.lcc_overlap: Vec = np.full(len(self.lcc_indices), np.deg2rad(10.0))
        self.lcc_tap_previous: Vec = nc.converter_data.lcc_tap[self.lcc_indices].copy()
        self.lcc_tap_direction: IntVec = np.zeros(len(self.lcc_indices), dtype=int)
        self.lcc_tap_locked: BoolVec = np.zeros(len(self.lcc_indices), dtype=bool)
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
        self.i_k_p_dc = np.zeros(0, dtype=int)
        self._set_bus_control_indices()

        # Unknowns -----------------------------------------------------------------------------------------------------
        # Va and Vm are set at the parent. The return pole current is not an unknown:
        # it is structurally -Ifp for converters with a modelled negative pole
        self.Ifp_vsc = np.zeros(nc.converter_data.nelm)
        self.Pt_vsc = np.zeros(nc.converter_data.nelm)
        self.Qt_vsc = np.zeros(nc.converter_data.nelm)
        self.Pf_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.Qf_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.Pt_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.Qt_hvdc = np.zeros(nc.hvdc_data.nelm)
        self.m = self.nc.active_branch_data.tap_module[self.u_cbr_m]
        self.tau = self.nc.active_branch_data.tap_angle[self.u_cbr_tau]

        # set the VSC AC-side set-points
        self.Pt_vsc[self.k_vsc_pt] = self.vsc_pt_set / self.nc.Sbase
        self.Qt_vsc[self.k_vsc_qt] = self.vsc_qt_set / self.nc.Sbase

        # Admittance ---------------------------------------------------------------------------------------------------
        tap_modules, tap_angles = self._get_branch_taps()
        R_adm: Vec = self.nc.passive_branch_data.R
        X_adm: Vec = self.nc.passive_branch_data.X
        G_adm: Vec = self.nc.passive_branch_data.G
        B_adm: Vec = self.nc.passive_branch_data.B
        excl_adm: IntVec = np.r_[self.upfc_indices, self.u_ser_x, self.ipfc_indices]
        if len(excl_adm) > 0:
            # Active UPFC, controlled TCSC/SSSC, and IPFC branches are modeled via dedicated equations.
            R_adm = R_adm.copy()
            X_adm = X_adm.copy()
            G_adm = G_adm.copy()
            B_adm = B_adm.copy()
            R_adm[excl_adm] = 1e30
            X_adm[excl_adm] = 1e30
            G_adm[excl_adm] = 0.0
            B_adm[excl_adm] = 0.0
        else:
            pass
        self.adm = compute_admittances_fast(
            nbus=self.nc.bus_data.nbus,
            R=R_adm,
            X=X_adm,
            G=G_adm,
            B=B_adm,
            tap_module=tap_modules,
            vtap_f=self.nc.passive_branch_data.virtual_tap_f,
            vtap_t=self.nc.passive_branch_data.virtual_tap_t,
            tap_angle=tap_angles,
            F=self.nc.passive_branch_data.F,
            T=self.nc.passive_branch_data.T,
            Yshunt_bus=self.nc.get_Yshunt_bus_pu() + Y0,
        )
        self.adm.initialize_update()  # allows mega fast matrix updates

        if self.options.verbose > 1:
            print("Ybus\n", self.adm.Ybus.toarray())

        # Store the control states in lightweight wrappers that forward the
        # numerical work to the existing Numba kernels.
        self.discrete_shunt_control = DiscreteShuntControlState(nc=self.nc)
        self.qv_droop_control = QvDroopControlState(S0=self.S0, nc=self.nc)
        self.static_droop: StaticGeneratorDroop = StaticGeneratorDroop(self.nc)
        self.shunt_droop: ShuntDroop = ShuntDroop(self.nc)

        # On a flat start the negative DC poles sit at +1 instead
        # of -1 and the grounded buses at 1 instead of 0. Init them correctly
        if not self.options.use_stored_guess:
            self._apply_bipolar_flat_start()
        else:
            # A stored operating point may already require current control before Newton starts.
            self._switch_lcc_power_orders()

        self.lcc_original_control = self.nc.converter_data.lcc_control.copy()
        self.lcc_original_order = self.nc.converter_data.lcc_setpoint.copy()

        # A floating two-terminal DC circuit needs a coordinate reference, not
        # an invented physical connection to earth.
        self._set_floating_dc_pair_reference()
        self._set_bus_control_indices()

        # warm-start the DC pole currents once the pole voltages carry the right signs
        self._seed_pdc_pole_currents()

    def _switch_lcc_power_orders(self) -> bool:
        """Apply and report DC undervoltage mode changes.

        :return: Whether a converter changed control.
        """
        if len(self.lcc_indices) == 0:
            return False
        else:
            pass
        data: ConverterData = self.nc.converter_data
        changed: BoolVec = switch_lcc_power_orders(
            self.lcc_group_members, self.lcc_control_group_ptr, data.lcc_mode, data.lcc_control, data.lcc_setpoint,
            data.lcc_switch_voltage, data.lcc_scheduled_voltage, data.F, data.F_dcn, self.nc.bus_data.Vnom,
            self.Vm, self.Va, LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
        for index in np.flatnonzero(changed):
            self.logger.add_info("LCC power order switched to current after DC undervoltage",
                                 device=data.names[index], value=data.lcc_setpoint[index])
        return bool(np.any(changed))

    def _get_branch_taps(self, m: Vec | None = None, tau: Vec | None = None) -> tuple[Vec, Vec]:
        """Combine fixed branch data with the existing tap control variables.

        The clock is a fixed displacement; limits and solved tap angles retain
        the independent changer reference used by devices and profiles.
        """
        modules = self.nc.active_branch_data.tap_module.copy()
        modules[self.u_cbr_m] = self.m if m is None else m
        angles = (self.nc.active_branch_data.tap_angle
                  + np.pi / 6.0 * self.nc.passive_branch_data.vector_group_number)
        angles[self.u_cbr_tau] = ((self.tau if tau is None else tau)
                                  + np.pi / 6.0 * self.nc.passive_branch_data.vector_group_number[self.u_cbr_tau])
        return modules, angles

    def _apply_bipolar_flat_start(self, v_ground: float = 1e-8) -> None:
        """
        Init Vm/Va so a bipolar AC/DC grid flat starts in the right basin:
            positive DC pole -> +1
            negative DC pole -> -1
            Return/ground -> ~0

        AC buses are left untouched

        Polarity is inferred from the grid structure:
          1. split the DC network into islands
          2. the grounding area is any island holding a grounded bus or a VSC
             negative terminal (F_dcn) -> seeded to roughly 0
          3. every other island is an active or "live" pole, where its sign
          comes from a Vm_dc voltage reference

        A pole island with no Vm_dc reference is under-defined (its sign would be
        fixed only by the initial guess). We default it to +1 and warn, because a
        well conditioned bipolar grid must anchor each pole with a V reference.

        :param v_ground: small non-zero magnitude for grounded buses
        :return: nothing
        """
        vsc = self.nc.converter_data
        is_dc = self.nc.bus_data.is_dc
        F_pb = self.nc.passive_branch_data.F
        T_pb = self.nc.passive_branch_data.T
        dc_pb = self.nc.passive_branch_data.dc

        # We label each DC bus with its island id (running a BFS over DC lines)
        adj: Dict[int, List[int]] = dict()
        for k in np.where(dc_pb != 0)[0]:
            f, t = int(F_pb[k]), int(T_pb[k])
            adj.setdefault(f, list()).append(t)
            adj.setdefault(t, list()).append(f)

        comp: Dict[int, int] = dict()  # bus -> island id
        comp_buses: List[List[int]] = list()  # island id -> buses
        for b0 in np.where(is_dc != 0)[0]:
            b0 = int(b0)
            if b0 not in comp:
                cid = len(comp_buses)
                members: List[int] = list()
                stack = [b0]
                comp[b0] = cid
                while stack:
                    u = stack.pop()
                    members.append(u)
                    for w in adj.get(u, ()):
                        if w not in comp:
                            comp[w] = cid
                            stack.append(w)
                comp_buses.append(members)

        # The positive DC pole fp is never meant to be grounded
        for k in range(vsc.nelm):
            if vsc.active[k] and self.bus_grounded[int(vsc.F[k])]:
                self.logger.add_warning(
                    msg="VSC positive DC terminal is grounded, while the positive "
                        "pole is never meant to be grounded",
                    device=str(self.nc.bus_data.names[int(vsc.F[k])]))

        # Set the grounding area for islands with a grounded bus or a VSC negative
        is_return = [bool(np.any(self.bus_grounded[m] != 0)) for m in comp_buses]
        for fn in vsc.F_dcn:
            if fn > -1 and int(fn) in comp:
                is_return[comp[int(fn)]] = True

        # Each pole island gets the sign from a Vm_dc reference on its fp side
        vmdc = ConverterControlType.Vm_dc.idx()
        sign: Dict[int, int] = dict()  # pole island, so apply +-1
        for k in range(vsc.nelm):
            if vsc.active[k]:
                pole = comp.get(int(vsc.F[k]))
                if pole is not None and not is_return[pole]:
                    if vsc.lcc_mode[k] != 0:
                        sign[pole] = int(vsc.lcc_pole[k])
                    elif vsc.control1_int[k] == vmdc:
                        sign[pole] = 1 if vsc.control1_val[k] >= 0.0 else -1
                    elif vsc.control2_int[k] == vmdc:
                        sign[pole] = 1 if vsc.control2_val[k] >= 0.0 else -1

        # under-defined pole islands (no Vm_dc reference) default to +1 and warn
        for cid, members in enumerate(comp_buses):
            if not is_return[cid] and cid not in sign:
                sign[cid] = 1
                self.logger.add_warning(
                    msg="DC pole has no Vm_dc voltage reference; sign defaults to +1 "
                        "and depends on the initial guess. Anchor the pole to make it well posed.",
                    device=str(self.nc.bus_data.names[members[0]]))

        # Populate the DC bus voltage with the guess
        for b in np.where(is_dc != 0)[0]:
            b = int(b)
            cid = comp[b]
            if is_return[cid]:
                self._Vm[b] = v_ground
                self._Va[b] = 0.0
            elif sign.get(cid, 1) > 0:
                self._Va[b] = 0.0
            else:
                self._Va[b] = np.pi  # Like a minus sign
        self.V = polar_to_rect(self._Vm, self._Va)

    def _set_floating_dc_pair_reference(self) -> None:
        """Choose a mathematical origin for an isolated floating DC pole pair.

        Only a pair with balanced fixed-axis current injections, no grounded
        terminal, and no passive connection or power/admittance to earth is
        eligible. Fixing the return coordinate at minus half the regulated
        difference removes one redundant KCL equation without adding grounding.

        :return: None.
        """
        # self.Y0 is zero here because the admittance injections live in Ybus; the check needs the real ones,
        # since a constant-admittance load on a pole is a path to earth.
        floating: IntVec = self.nc.get_floating_dc_pole_converters(
            converters=self.k_vsc_vmdc_diff, is_vm_controlled=self.is_vm_controlled, S0=self.S0, I0=self.I0,
            Y0=self.nc.get_admittance_injections_pu())
        converter_idx: int
        for converter_idx in floating:
            positive_bus: int = int(self.nc.converter_data.F[converter_idx])
            negative_bus: int = int(self.nc.converter_data.F_dcn[converter_idx])
            target: float = float(
                self.nc.converter_data.control1_val[converter_idx]
                if self.nc.converter_data.control1_int[converter_idx] == ConverterControlType.Vm_dc.idx()
                else self.nc.converter_data.control2_val[converter_idx])
            if abs(target) > 1.0e-12:
                # This fixes only the coordinate gauge. The canonical bus
                # remains ungrounded and all terminal currents are retained.
                self.is_vm_controlled[negative_bus] = True
                self.is_p_controlled[negative_bus] = False
                self._Vm[negative_bus] = abs(target) / 2.0
                self._Va[negative_bus] = np.pi if target > 0.0 else 0.0
                self._Vm[positive_bus] = abs(target) / 2.0
                self._Va[positive_bus] = 0.0 if target > 0.0 else np.pi
                self.V = polar_to_rect(self._Vm, self._Va)
            else:
                pass

    def _update_Qlim_indices(self, i_u_vm: IntVec, i_k_q: IntVec) -> None:
        """
        Update the indices due to applying Q limits
        :param i_u_vm: Indices of unknown voltage magnitudes
        :param i_k_q: Indices of Q controlled buses
        """
        self.i_u_vm = i_u_vm
        self.i_k_q = i_k_q
        fixed_voltage: np.ndarray = np.ones(self.nc.nbus, dtype=bool)
        fixed_voltage[i_u_vm] = False
        self._set_remote_sharing_indices(fixed_voltage)

    def _set_bus_control_indices(self) -> None:
        """
        Analyze the bus indices from the boolean marked arrays
        """
        # LCCs share the converter current and power variables, while their
        # bridge equations determine reactive power instead of VSC controls.
        if len(self.lcc_indices):
            mode: IntVec = self.nc.converter_data.lcc_mode
            lcc_returns: IntVec = self.lcc_indices[self.nc.converter_data.F_dcn[self.lcc_indices] > -1]
            self.u_vsc_pfp = np.r_[self.u_vsc_pfp[mode[self.u_vsc_pfp] == 0], self.lcc_indices]
            self.u_vsc_ifp = self.u_vsc_pfp.copy()
            self.u_vsc_pt = np.r_[self.u_vsc_pt[mode[self.u_vsc_pt] == 0], self.lcc_indices]
            self.u_vsc_qt = np.r_[self.u_vsc_qt[mode[self.u_vsc_qt] == 0], self.lcc_indices]
            self.u_vsc_pfn = np.r_[self.u_vsc_pfn[mode[self.u_vsc_pfn] == 0], lcc_returns]
            self.k_vsc_has_dc_n = np.r_[self.k_vsc_has_dc_n[mode[self.k_vsc_has_dc_n] == 0], lcc_returns]
        else:
            pass

        self.i_u_vm = np.where(self.is_vm_controlled == 0)[0]
        self.i_u_va = np.where(self.is_va_controlled == 0)[0]
        # We exclude DC buses as it is the current for which the balance is imposed
        self.i_k_p = np.where((self.is_p_controlled == 1) & (self.nc.bus_data.is_dc == 0))[0]
        self.i_k_q = np.where(self.is_q_controlled == 1)[0]
        # DC buses carrying a current-balance equation when P-controlled, not DC slacks and not grounded
        self.i_k_p_dc = np.where((self.is_p_controlled == 1)
                                 & (self.nc.bus_data.is_dc != 0)
                                 & (self.nc.bus_data.is_grounded == 0))[0]

        # Free Q buses sharing a voltage target need independent allocation rows.
        self._set_remote_sharing_indices(self.is_vm_controlled)

    def _set_remote_sharing_indices(self, fixed_voltage: BoolVec) -> None:
        """Refresh sharing equations after bus control or Q-limit changes.

        :param fixed_voltage: Fixed-voltage mask for the current control state.
        :return: None.
        """
        self.sharing_sources, self.sharing_references, self.sharing_ratios = build_remote_voltage_sharing(
            nc=self.nc, q_balance_buses=self.i_k_q, voltage_controlled=fixed_voltage)
        paired_buses: IntVec = np.concatenate((self.sharing_sources, self.sharing_references))
        extra_buses: IntVec = np.unique(paired_buses)
        fixed_q: BoolVec = np.zeros(self.nc.nbus, dtype=bool)
        fixed_q[self.i_k_q] = True
        self.sharing_q_indices: IntVec = np.concatenate((self.i_k_q, extra_buses[~fixed_q[extra_buses]]))
        q_position: IntVec = np.full(self.nc.nbus, -1, dtype=np.int32)
        q_position[self.sharing_q_indices] = np.arange(len(self.sharing_q_indices), dtype=np.int32)
        self.sharing_source_positions: IntVec = q_position[self.sharing_sources]
        self.sharing_reference_positions: IntVec = q_position[self.sharing_references]

        # Map buses and converters to local columns of the Vm, current and Qt
        # Jacobian blocks.  A -1 marks a fixed or absent unknown.  Refresh the
        # maps after control changes, including reactive-power limit changes.
        self.lcc_vm_columns: IntVec = np.full(self.nc.nbus, -1, dtype=np.int64)
        self.lcc_current_columns: IntVec = np.full(self.nc.converter_data.nelm, -1, dtype=np.int64)
        self.lcc_reactive_columns: IntVec = np.full(self.nc.converter_data.nelm, -1, dtype=np.int64)
        self.lcc_vm_columns[self.i_u_vm] = np.arange(len(self.i_u_vm))
        self.lcc_current_columns[self.u_vsc_ifp] = np.arange(len(self.u_vsc_ifp))
        self.lcc_reactive_columns[self.u_vsc_qt] = np.arange(len(self.u_vsc_qt))

        # Select control equations once per control change, in LCC row order.
        # A transferred margin replaces the inverter's local control row.
        data: ConverterData = self.nc.converter_data
        controls: IntVec = data.lcc_control[self.lcc_indices]
        sources: IntVec = self.lcc_margin_source[self.lcc_indices]
        local: BoolVec = sources < 0
        self.lcc_voltage_rows: IntVec = np.where(local & (controls == LccControlType.DcVoltage.idx()))[0]
        self.lcc_current_rows: IntVec = np.where(local & (controls == LccControlType.DcCurrent.idx()))[0]
        self.lcc_power_rows: IntVec = np.where(local & (controls == LccControlType.DcPower.idx()))[0]
        self.lcc_firing_rows: IntVec = np.where(local & (controls == LccControlType.FiringAngle.idx()))[0]
        self.lcc_extinction_rows: IntVec = np.where(local & (controls == LccControlType.ExtinctionAngle.idx()))[0]
        remote_rows: IntVec = np.where(~local)[0]
        remote_controls: IntVec = self.lcc_original_control[sources[remote_rows]]
        self.lcc_margin_current_rows: IntVec = remote_rows[remote_controls == LccControlType.DcCurrent.idx()]
        self.lcc_margin_power_rows: IntVec = remote_rows[remote_controls == LccControlType.DcPower.idx()]
        self.lcc_return_rows: IntVec = np.where(data.F_dcn[self.lcc_indices] >= 0)[0]
        self.lcc_control_source: IntVec = self.lcc_indices.copy()
        self.lcc_control_source[remote_rows] = sources[remote_rows]
        self.lcc_source_return_rows: IntVec = np.where(data.F_dcn[self.lcc_control_source] >= 0)[0]
        self.lcc_effective_control: IntVec = controls.copy()
        self.lcc_effective_control[remote_rows] = remote_controls
        self.lcc_voltage_derivative_rows: IntVec = np.sort(np.concatenate((
            self.lcc_voltage_rows, self.lcc_power_rows, self.lcc_margin_power_rows)))
        self.lcc_current_derivative_rows: IntVec = np.sort(np.concatenate((
            self.lcc_current_rows, self.lcc_power_rows, self.lcc_margin_current_rows, self.lcc_margin_power_rows)))
        self.lcc_angle_control_sign: Vec = np.zeros(len(self.lcc_indices))
        self.lcc_angle_control_sign[self.lcc_firing_rows] = 1.0
        self.lcc_angle_control_sign[self.lcc_extinction_rows] = -1.0
        self.lcc_control_snapshot: IntVec = controls.copy()
        self.lcc_margin_snapshot: IntVec = sources.copy()
        self.lcc_original_control_snapshot: IntVec = self.lcc_original_control.copy()
        if (len(self.lcc_voltage_rows) + len(self.lcc_current_rows) + len(self.lcc_power_rows)
                + len(self.lcc_firing_rows) + len(self.lcc_extinction_rows)
                + len(self.lcc_margin_current_rows) + len(self.lcc_margin_power_rows) != len(self.lcc_indices)):
            raise ValueError("Unknown LCC control code")
        else:
            pass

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

        # Active UPFC devices: precompute all indices and constant setpoint arrays.
        self.upfc_indices = np.where(
            self.nc.active_branch_data.is_upfc & (self.nc.passive_branch_data.active != 0)
        )[0]
        self.upfc_f = self.nc.passive_branch_data.F[self.upfc_indices]
        self.upfc_t = self.nc.passive_branch_data.T[self.upfc_indices]
        self.upfc_pset = self.nc.active_branch_data.Pset[self.upfc_indices]
        self.upfc_qset = self.nc.active_branch_data.Qset[self.upfc_indices]
        self.upfc_r = self.nc.passive_branch_data.R[self.upfc_indices]
        self.upfc_s_to = self.upfc_pset + 1.0j * self.upfc_qset
        self.upfc_s2 = self.upfc_pset * self.upfc_pset + self.upfc_qset * self.upfc_qset
        self.upfc_qsh_min = self.nc.active_branch_data.upfc_qsh_min[self.upfc_indices]
        self.upfc_qsh_max = self.nc.active_branch_data.upfc_qsh_max[self.upfc_indices]
        self.upfc_vcr_max = self.nc.active_branch_data.upfc_vcr_max[self.upfc_indices]
        self.upfc_control_mode = self.nc.active_branch_data.upfc_control_mode[self.upfc_indices]
        self.upfc_vcr = self.nc.active_branch_data.upfc_vcr[self.upfc_indices]
        self.upfc_ys = 1.0 / (self.upfc_r + 1.0j * (self.nc.passive_branch_data.X[self.upfc_indices] + 1e-20))
        self.upfc_shunt_controlled = np.zeros(len(self.upfc_indices), dtype=bool)
        self.upfc_shunt_clamped = np.zeros(len(self.upfc_indices), dtype=bool)
        self.upfc_qsh_fixed = np.zeros(len(self.upfc_indices), dtype=float)
        for row, u in enumerate(self.upfc_indices):
            f: int = int(self.upfc_f[row])
            vsh: float = float(self.nc.active_branch_data.vset[u])
            if vsh > 0.0:
                if not self.is_vm_controlled[f]:
                    self.is_vm_controlled[f] = True
                    self.is_q_controlled[f] = False
                    self.Vm[f] = vsh
                    self.V[f] = self.Vm[f] * np.exp(1.0j * self.Va[f])
                    self.upfc_shunt_controlled[row] = True
                else:
                    self.upfc_shunt_controlled[row] = False
                    if abs(self.Vm[f] - vsh) > 1e-6:
                        self.logger.add_warning(
                            "UPFC shunt bus is already voltage-controlled",
                            device=self.nc.passive_branch_data.names[u],
                            value=vsh,
                            expected_value=float(self.Vm[f]),
                        )
                    else:
                        pass
            else:
                self.upfc_shunt_controlled[row] = False
        self.upfc_shunt_ctrl_idx = np.where(self.upfc_shunt_controlled)[0]
        self.upfc_no_shunt_ctrl_idx = np.where(~self.upfc_shunt_controlled)[0]

        # STATCOM devices: shunt VSC regulating bus Vm = Vset within [max(Qmin, -Vm*Snom), min(Qmax, Vm*Snom)].
        self.statcom_indices = np.where(self.nc.shunt_data.active & self.nc.shunt_data.is_statcom)[0]
        self.statcom_bus = self.nc.shunt_data.bus_idx[self.statcom_indices]
        self.statcom_vset = self.nc.shunt_data.vset[self.statcom_indices]
        self.statcom_qset = self.nc.shunt_data.qset[self.statcom_indices]
        self.statcom_qmin = self.nc.shunt_data.qmin[self.statcom_indices]
        self.statcom_qmax = self.nc.shunt_data.qmax[self.statcom_indices]
        self.statcom_snom = self.nc.shunt_data.snom[self.statcom_indices]
        self.statcom_controlled = self.nc.shunt_data.is_controlled[self.statcom_indices].copy()
        self.statcom_clamped = np.zeros(len(self.statcom_indices), dtype=bool)
        self.statcom_q_fixed = np.where(~self.statcom_controlled, self.statcom_qset, 0.0)
        for row in range(len(self.statcom_indices)):
            if self.statcom_controlled[row] and self.statcom_vset[row] > 0.0:
                b_st: int = int(self.statcom_bus[row])
                if b_st >= 0 and not self.is_vm_controlled[b_st]:
                    self.is_vm_controlled[b_st] = True
                    self.is_q_controlled[b_st] = False
                    self.Vm[b_st] = self.statcom_vset[row]
                    self.V[b_st] = self.Vm[b_st] * np.exp(1.0j * self.Va[b_st])
                else:
                    self.statcom_controlled[row] = False
            else:
                self.statcom_controlled[row] = False

        # SVC devices: variable susceptance regulating bus Vm = Vset within [Bmin, Bmax] (Q = B * Vm^2).
        self.svc_indices = np.where(self.nc.shunt_data.active & self.nc.shunt_data.is_svc)[0]
        self.svc_bus = self.nc.shunt_data.bus_idx[self.svc_indices]
        self.svc_vset = self.nc.shunt_data.vset[self.svc_indices]
        self.svc_bset = self.nc.shunt_data.qset[self.svc_indices]
        self.svc_bmin = self.nc.shunt_data.qmin[self.svc_indices]
        self.svc_bmax = self.nc.shunt_data.qmax[self.svc_indices]
        self.svc_droop = self.nc.shunt_data.q_droop[self.svc_indices]
        self.svc_controlled = self.nc.shunt_data.is_controlled[self.svc_indices].copy()
        self.svc_droop_active = self.svc_controlled & (self.svc_droop > 0.0) & (self.svc_vset > 0.0)
        self.svc_clamped = np.zeros(len(self.svc_indices), dtype=bool)
        self.svc_b_fixed = np.where(~self.svc_controlled, self.svc_bset, 0.0)
        for row in range(len(self.svc_indices)):
            if self.svc_droop_active[row]:
                self.svc_controlled[row] = False
            elif self.svc_controlled[row] and self.svc_vset[row] > 0.0:
                b_svc: int = int(self.svc_bus[row])
                if b_svc >= 0 and not self.is_vm_controlled[b_svc]:
                    self.is_vm_controlled[b_svc] = True
                    self.is_q_controlled[b_svc] = False
                    self.Vm[b_svc] = self.svc_vset[row]
                    self.V[b_svc] = self.Vm[b_svc] * np.exp(1.0j * self.Va[b_svc])
                else:
                    self.svc_controlled[row] = False
            else:
                self.svc_controlled[row] = False

        # Synchronous compensators (synchronous condensers): regulate bus Vm = Vset within [Qmin, Qmax].
        self.sync_comp_indices = np.where(
            self.nc.shunt_data.active & self.nc.shunt_data.is_synchronous_compensator
        )[0]
        self.sync_comp_bus = self.nc.shunt_data.bus_idx[self.sync_comp_indices]
        self.sync_comp_vset = self.nc.shunt_data.vset[self.sync_comp_indices]
        self.sync_comp_qset = self.nc.shunt_data.qset[self.sync_comp_indices]
        self.sync_comp_qmin = self.nc.shunt_data.qmin[self.sync_comp_indices]
        self.sync_comp_qmax = self.nc.shunt_data.qmax[self.sync_comp_indices]
        self.sync_comp_controlled = self.nc.shunt_data.is_controlled[self.sync_comp_indices].copy()
        self.sync_comp_clamped = np.zeros(len(self.sync_comp_indices), dtype=bool)
        self.sync_comp_q_fixed = np.where(~self.sync_comp_controlled, self.sync_comp_qset, 0.0)
        for row in range(len(self.sync_comp_indices)):
            if self.sync_comp_controlled[row] and self.sync_comp_vset[row] > 0.0:
                b_sc: int = int(self.sync_comp_bus[row])
                if b_sc >= 0 and not self.is_vm_controlled[b_sc]:
                    self.is_vm_controlled[b_sc] = True
                    self.is_q_controlled[b_sc] = False
                    self.Vm[b_sc] = self.sync_comp_vset[row]
                    self.V[b_sc] = self.Vm[b_sc] * np.exp(1.0j * self.Va[b_sc])
                else:
                    self.sync_comp_controlled[row] = False
            else:
                self.sync_comp_controlled[row] = False

        # TCSC (ActivePower mode) & SSSC: variable series reactance x_ser enforcing Pf = Pfset.
        tcsc_ctrl_mask: BoolVec = (
            self.nc.active_branch_data.is_tcsc
            & (self.nc.passive_branch_data.active != 0)
            & (self.nc.active_branch_data.tcsc_mode == 0)
        )
        sssc_ctrl_mask: BoolVec = self.nc.active_branch_data.is_sssc & (self.nc.passive_branch_data.active != 0)
        self.u_ser_x = np.where(tcsc_ctrl_mask | sssc_ctrl_mask)[0]
        self.x_ser = self.nc.passive_branch_data.X[self.u_ser_x].copy()
        self.ser_x_is_tcsc = tcsc_ctrl_mask[self.u_ser_x]
        self.ser_x_min = self.nc.active_branch_data.tcsc_x_min[self.u_ser_x]
        self.ser_x_max = self.nc.active_branch_data.tcsc_x_max[self.u_ser_x]
        self.ser_x_pset = self.nc.active_branch_data.Pset[self.u_ser_x]
        self.ser_x_f = self.nc.passive_branch_data.F[self.u_ser_x]
        self.ser_x_t = self.nc.passive_branch_data.T[self.u_ser_x]
        self.ser_x_r = self.nc.passive_branch_data.R[self.u_ser_x]
        self.fixed_ser_x = np.zeros(0, dtype=int)
        self.fixed_ser_x_val = np.zeros(0, dtype=float)

        # IPFC: coupled series converters sharing a DC link.
        self.ipfc_indices = np.where(
            self.nc.active_branch_data.is_ipfc & (self.nc.passive_branch_data.active != 0)
        )[0]
        self.ipfc_f = self.nc.passive_branch_data.F[self.ipfc_indices]
        self.ipfc_t = self.nc.passive_branch_data.T[self.ipfc_indices]
        self.ipfc_pset = self.nc.active_branch_data.Pset[self.ipfc_indices]
        self.ipfc_qset = self.nc.active_branch_data.Qset[self.ipfc_indices]
        self.ipfc_r = self.nc.passive_branch_data.R[self.ipfc_indices]
        self.ipfc_x = self.nc.passive_branch_data.X[self.ipfc_indices]
        self.ipfc_control_mode = self.nc.active_branch_data.ipfc_control_mode[self.ipfc_indices]
        self.ipfc_vcr = self.nc.active_branch_data.ipfc_vcr[self.ipfc_indices]
        self.ipfc_is_master = self.nc.active_branch_data.ipfc_is_master[self.ipfc_indices]
        ipfc_pos_map: dict[int, int] = {int(br_idx): pos for pos, br_idx in enumerate(self.ipfc_indices)}
        self.ipfc_master_pos = np.array(
            [ipfc_pos_map.get(int(self.nc.active_branch_data.ipfc_master_idx[br_idx]), -1)
             for br_idx in self.ipfc_indices],
            dtype=int,
        )

        # LCC bridge rows use active converter indices in their natural order.
        # Control coordination groups them by group identifier and pole; the
        # pointer arrays delimit either each pole group or the whole DC group.
        data: ConverterData = self.nc.converter_data
        self.lcc_indices: IntVec = np.where((data.active != 0) & (data.lcc_mode != 0))[0]
        grouped: IntVec = self.lcc_indices[data.lcc_control_group[self.lcc_indices] >= 0]
        order: IntVec = np.lexsort((data.lcc_pole[grouped], data.lcc_control_group[grouped]))
        self.lcc_group_members: IntVec = grouped[order]
        if len(grouped) > 0:
            group_ids: IntVec = data.lcc_control_group[self.lcc_group_members]
            group_poles: IntVec = data.lcc_pole[self.lcc_group_members]
            boundaries: IntVec = np.where((group_ids[1:] != group_ids[:-1]) | (group_poles[1:] != group_poles[:-1]))[
                                     0] + 1
            self.lcc_group_ptr: IntVec = np.r_[0, boundaries, len(grouped)]
            control_boundaries: IntVec = np.where(group_ids[1:] != group_ids[:-1])[0] + 1
            self.lcc_control_group_ptr: IntVec = np.r_[0, control_boundaries, len(grouped)]

            # A shared-bus margin exchange is valid only when all stations on
            # the pole share both terminals, exactly one inverter controls DC
            # voltage, and neither terminal has other converters or branches.
            # Terminal degrees identify those isolated groups without scanning
            # the network separately for every group.
            starts: IntVec = self.lcc_group_ptr[:-1]
            sizes: IntVec = np.diff(self.lcc_group_ptr)
            group_index: IntVec = np.repeat(np.arange(len(starts)), sizes)
            first_members: IntVec = self.lcc_group_members[starts]
            positive: IntVec = data.F[first_members]
            negative: IntVec = data.F_dcn[first_members]
            matching: BoolVec = ((data.F[self.lcc_group_members] == positive[group_index])
                                 & (data.F_dcn[self.lcc_group_members] == negative[group_index]))
            shared: BoolVec = np.logical_and.reduceat(matching, starts)
            inverter_mask: BoolVec = ((data.lcc_mode[self.lcc_group_members] < 0)
                                      & (data.lcc_control[self.lcc_group_members] == LccControlType.DcVoltage.idx()))
            inverter_count: IntVec = np.add.reduceat(inverter_mask.astype(int), starts)
            inverter_indices: IntVec = np.maximum.reduceat(np.where(inverter_mask, self.lcc_group_members, -1), starts)

            active_converters: IntVec = np.where(data.active != 0)[0]
            active_returns: IntVec = data.F_dcn[active_converters]
            distinct_returns: BoolVec = ((active_returns >= 0) & (active_returns != data.F[active_converters]))
            converter_degree: IntVec = (np.bincount(data.F[active_converters], minlength=self.nc.nbus)
                                        + np.bincount(active_returns[distinct_returns], minlength=self.nc.nbus))
            active_branches: IntVec = np.where(self.nc.passive_branch_data.active != 0)[0]
            branch_degree: IntVec = (np.bincount(self.nc.passive_branch_data.F[active_branches], minlength=self.nc.nbus)
                                     + np.bincount(self.nc.passive_branch_data.T[active_branches],
                                                   minlength=self.nc.nbus))
            return_index: IntVec = np.maximum(negative, 0)
            isolated: BoolVec = ((converter_degree[positive] == sizes) & (branch_degree[positive] == 0)
                                 & ((negative < 0) | ((converter_degree[return_index] == sizes)
                                                      & (branch_degree[return_index] == 0))))
            self.lcc_group_inverter: IntVec = np.where((sizes > 2) & shared & isolated & (inverter_count == 1),
                                                       inverter_indices, -1)
        else:
            self.lcc_group_ptr = np.array([0], dtype=int)
            self.lcc_control_group_ptr = np.array([0], dtype=int)
            self.lcc_group_inverter = np.zeros(0, dtype=int)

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
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif control1 == ConverterControlType.Vm_dc.idx() and control2 == ConverterControlType.Vm_dc.idx():
                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif (control1 == ConverterControlType.Vm_dc.idx()
                      and control2 == ConverterControlType.Vm_ac.idx()):

                    if control1_bus_device > -1:
                        self.is_vm_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                    u_vsc_pfp.append(k)

                    if self.nc.converter_data.F_dcn[k] > -1:
                        u_vsc_pfn.append(k)
                    u_vsc_pt.append(k)
                    u_vsc_qt.append(k)

                elif (control1 == ConverterControlType.Vm_dc.idx()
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

                elif (control1 == ConverterControlType.Vm_dc.idx()
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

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

                elif (control1 == ConverterControlType.Vm_dc.idx()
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

                elif (control1 == ConverterControlType.Vm_dc.idx()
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
                        # Grid-forming voltage control fixes Vm, while the
                        # converter's unknown Qt still needs the nodal Q row.
                        self.is_q_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_va_controlled[control2_bus_device] = True
                        # Grid-forming angle control fixes Va, while the
                        # converter's unknown Pt still needs the nodal P row.
                        self.is_p_controlled[control2_bus_device] = True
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
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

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
                        # Grid-forming angle control fixes Va, while the
                        # converter's unknown Pt still needs the nodal P row.
                        self.is_p_controlled[control1_bus_device] = True
                    if control2_bus_device > -1:
                        self.is_vm_controlled[control2_bus_device] = True
                        # Grid-forming voltage control fixes Vm, while the
                        # converter's unknown Qt still needs the nodal Q row.
                        self.is_q_controlled[control2_bus_device] = True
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
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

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
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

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

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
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

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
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

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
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

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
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

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

                    self.logger.add_error(
                        f"VSC control1 and control2 are the same for VSC indexed at {k},"
                        f" control1: {control1}, control2: {control2}")

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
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

                elif ((control1 == ConverterControlType.Pdc.idx()
                       or control1 == ConverterControlType.Pdc_droop.idx())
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
                        self.is_q_controlled[control2_bus_device] = True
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
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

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
                      and (control2 == ConverterControlType.Pdc.idx()
                           or control2 == ConverterControlType.Pdc_droop.idx())):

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

        # A remote Qac control releases the converter's local reactive power.
        # Reuse the existing passive-branch Qf residual and analytic derivatives
        # instead of introducing a second controller or another equation family.
        remote_q_mask: np.ndarray = np.zeros(len(self.k_vsc_qt), dtype=bool)
        remote_q_branches: IntVec = np.full(len(self.k_vsc_qt), -1, dtype=int)
        q_row: int
        for q_row in range(len(self.k_vsc_qt)):
            converter_idx: int = int(self.k_vsc_qt[q_row])
            branch_original_idx: int = int(self.nc.converter_data.remote_q_branch_original_idx[converter_idx])
            if branch_original_idx > -1:
                branch_matches: IntVec = np.flatnonzero(
                    self.nc.passive_branch_data.original_idx == branch_original_idx)
                if (len(branch_matches) == 1
                        and self.nc.passive_branch_data.active[int(branch_matches[0])]):
                    remote_q_mask[q_row] = True
                    remote_q_branches[q_row] = int(branch_matches[0])
                else:
                    raise ValueError(
                        f"{self.nc.converter_data.names[converter_idx]}: remote Qac branch is inactive "
                        "or outside its electrical island")
            else:
                pass
        self.u_vsc_qt = np.unique(np.r_[self.u_vsc_qt, self.k_vsc_qt[remote_q_mask]]).astype(int)
        self.k_cbr_qf = np.r_[self.k_cbr_qf[:self._n_tap_qf_controls],
        remote_q_branches[remote_q_mask]].astype(int)
        self.cbr_qf_set = np.r_[self.cbr_qf_set[:self._n_tap_qf_controls],
        self.vsc_qt_set[remote_q_mask] / self.nc.Sbase]
        self.k_vsc_qt = self.k_vsc_qt[~remote_q_mask]
        self.vsc_qt_set = self.vsc_qt_set[~remote_q_mask]

        # --- Pdc voltage-droop reformulation -------------------------------------------------------------------------
        droop_k = list()
        droop_side = list()
        keep_k = list()
        keep_set = list()
        for idx in range(len(self.k_vsc_pfp)):
            kk = int(self.k_vsc_pfp[idx])
            if self.nc.converter_data.control1_int[kk] == ConverterControlType.Pdc_droop.idx():
                droop_k.append(kk)
                droop_side.append(1)
            elif self.nc.converter_data.control2_int[kk] == ConverterControlType.Pdc_droop.idx():
                droop_k.append(kk)
                droop_side.append(2)
            else:
                keep_k.append(kk)
                keep_set.append(self.vsc_pfp_set[idx])

        self.k_vsc_pfp = np.array(keep_k, dtype=int)
        self.vsc_pfp_set = np.array(keep_set, dtype=float)
        self.k_vsc_pfp_droop = np.array(droop_k, dtype=int)
        self.vsc_pfp_droop_side = np.array(droop_side, dtype=int)
        if len(self.k_vsc_pfp_droop):
            self.u_vsc_pfp = np.unique(np.r_[self.u_vsc_pfp, self.k_vsc_pfp_droop]).astype(int)

        # With pole currents as the DC unknowns, a fixed power follows
        # (Vfp - Vfn) * Ifp - Pdc_set = 0
        self.k_vsc_pdc = self.k_vsc_pfp.copy()
        self.vsc_pdc_set = self.vsc_pfp_set.copy()
        self.k_vsc_pfp = np.zeros(0, dtype=int)
        self.vsc_pfp_set = np.zeros(0, dtype=float)
        if len(self.k_vsc_pdc):
            self.u_vsc_pfp = np.unique(np.r_[self.u_vsc_pfp, self.k_vsc_pdc]).astype(int)

        # the DC side unknowns are the positive pole currents at the same converters
        self.u_vsc_ifp = self.u_vsc_pfp.copy()

        # A bipolar VSC sets the voltage as the difference Vfp - Vfn, if not bipolar, only Vfp
        vd = self.nc.converter_data
        self.k_vsc_vmdc_diff = self.nc.get_pole_voltage_difference_converters()
        on_side1: BoolVec = vd.control1_int[self.k_vsc_vmdc_diff] == ConverterControlType.Vm_dc.idx()
        self.vsc_vmdc_diff_side = np.where(on_side1, 1, 2).astype(int)

        # The regulated pole bus stops being pinned, so Vm[F] becomes an unknown again
        bus_dev: IntVec = np.where(on_side1, vd.control1_bus_idx[self.k_vsc_vmdc_diff],
                                   vd.control2_bus_idx[self.k_vsc_vmdc_diff]).astype(int)
        self.is_vm_controlled[bus_dev[bus_dev > -1]] = False

    def _seed_pdc_pole_currents(self) -> None:
        """
        Warm-start the pole currents of the fixed-Pdc converters at
        Ifp = Pdc_set / (Vfp - Vfn) evaluated at the current voltage guess
        (Vfn = 0 for monopolar converters). Converters whose pole-to-pole
        voltage guess is ~0 are left at zero current.
        :return: None
        """
        if len(self.k_vsc_pdc) == 0:
            return
        else:
            kp: IntVec = self.k_vsc_pdc
            f_dcp: IntVec = self.nc.converter_data.F[kp]
            f_dcn: IntVec = self.nc.converter_data.F_dcn[kp]

            # signed DC voltages of each pole (angle is 0 or pi on DC buses)
            vdc_p: Vec = self.Vm[f_dcp] * np.cos(self.Va[f_dcp])
            vdc_n: Vec = np.zeros(len(kp))
            has_return = f_dcn > -1
            vdc_n[has_return] = self.Vm[f_dcn[has_return]] * np.cos(self.Va[f_dcn[has_return]])
            vdc_vsc: Vec = vdc_p - vdc_n

            # only seed where the voltage guess gives a usable divisor, i.e. not 0.000x
            valid = np.abs(vdc_vsc) > 1e-12
            if np.any(valid):
                i0: Vec = np.zeros(len(kp))
                i0[valid] = (self.vsc_pdc_set[valid] / self.nc.Sbase) / vdc_vsc[valid]
                self.Ifp_vsc[kp] = i0
            else:
                pass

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
        c = b + len(self.u_vsc_ifp)
        d = c + len(self.u_vsc_pt)
        e = d + len(self.u_vsc_qt)
        f = e + self.nc.hvdc_data.nelm
        g = f + self.nc.hvdc_data.nelm
        h = g + self.nc.hvdc_data.nelm
        i = h + self.nc.hvdc_data.nelm
        j = i + len(self.u_cbr_m)
        k = j + len(self.u_cbr_tau)

        # update the vectors
        self.Va[self.i_u_va] = x[0:a]
        self.Vm[self.i_u_vm] = x[a:b]
        self.Ifp_vsc[self.u_vsc_ifp] = x[b:c]
        self.Pt_vsc[self.u_vsc_pt] = x[c:d]
        self.Qt_vsc[self.u_vsc_qt] = x[d:e]
        self.Pf_hvdc = x[e:f]
        self.Pt_hvdc = x[f:g]
        self.Qf_hvdc = x[g:h]
        self.Qt_hvdc = x[h:i]
        self.m = x[i:j]
        self.tau = x[j:k]
        l = k + len(self.lcc_indices)
        self.lcc_alpha = x[k:l]
        m_end: int = l + len(self.lcc_indices)
        self.lcc_overlap = x[l:m_end]
        self.x_ser = x[m_end:m_end + len(self.u_ser_x)]

    def var2x(self) -> Vec:
        """
        Convert the internal decision variables into the vector
        :return: Vector
        """
        return np.r_[
            self.Va[self.i_u_va],
            self.Vm[self.i_u_vm],
            self.Ifp_vsc[self.u_vsc_ifp],
            self.Pt_vsc[self.u_vsc_pt],
            self.Qt_vsc[self.u_vsc_qt],
            self.Pf_hvdc,
            self.Pt_hvdc,
            self.Qf_hvdc,
            self.Qt_hvdc,
            self.m,
            self.tau,
            self.lcc_alpha,
            self.lcc_overlap,
            self.x_ser,
        ]

    def size(self) -> int:
        """
        Size of the jacobian matrix
        :return:
        """
        return (len(self.i_u_vm)
                + len(self.i_u_va)
                + len(self.u_vsc_ifp)
                + len(self.u_vsc_pt)
                + len(self.u_vsc_qt)
                + self.nc.hvdc_data.nelm
                + self.nc.hvdc_data.nelm
                + self.nc.hvdc_data.nelm
                + self.nc.hvdc_data.nelm
                + len(self.u_cbr_m)
                + len(self.u_cbr_tau)
                + 2 * len(self.lcc_indices)
                + len(self.u_ser_x))

    def _pfp_droop_values(self, V: CxVec) -> Vec:
        """
        Pfp as given by the Pdc voltage-droop law
        :param V: complex bus voltages
        :return: array aligned with self.k_vsc_pfp_droop
        """
        vd = self.nc.converter_data
        out = np.zeros(len(self.k_vsc_pfp_droop))
        for i in range(len(self.k_vsc_pfp_droop)):
            k = int(self.k_vsc_pfp_droop[i])

            # gather the droop parameters from the side (control1 or control2) that carries them
            if self.vsc_pfp_droop_side[i] == 1:
                u_min: float = vd.control1_droop_val_min[k]
                u_max: float = vd.control1_droop_val_max[k]
                u_set: float = vd.control1_droop_val[k]
                p_set: float = vd.control1_val[k]
                droop: float = vd.control1_val_droop[k]
                p_min: float = vd.control1_val_min[k]
                p_max: float = vd.control1_val_max[k]
            else:
                u_min = vd.control2_droop_val_min[k]
                u_max = vd.control2_droop_val_max[k]
                u_set = vd.control2_droop_val[k]
                p_set = vd.control2_val[k]
                droop = vd.control2_val_droop[k]
                p_min = vd.control2_val_min[k]
                p_max = vd.control2_val_max[k]

            # signed pole voltages: the negative/return pole only exists for bipolar converters
            ut: complex = V[vd.F[k]]
            if vd.F_dcn[k] > -1:
                un: complex = V[vd.F_dcn[k]]
            else:
                un = 0.0 + 0.0j

            # pick the droop law matching the pole polarity
            if ut.real > 0.0:
                out[i] = voltage_pdc_droop(
                    ut=ut, un=un, u_setpoint_min=u_min, u_setpoint_max=u_max, u_setpoint=u_set,
                    Pdc_setpoint=p_set, S_r=vd.rates[k], droop=droop,
                    P_min=p_min, P_max=p_max, S_base=self.nc.Sbase)
            else:
                out[i] = voltage_pdc_droop_neg(
                    ut=ut, un=un, u_setpoint_min=u_min, u_setpoint_max=u_max, u_setpoint=u_set,
                    Pdc_setpoint=p_set, S_r=vd.rates[k], droop=droop,
                    P_min=p_min, P_max=p_max, S_base=self.nc.Sbase)
        return out

    def _vmdc_diff_setpoints(self) -> Vec:
        """
        Pole-to-pole DC voltage setpoints Udc_set for the bipolar Vm_dc converters, aligned with
        self.k_vsc_vmdc_diff. These are signed voltages in pu (no Sbase scaling).
        :return: array aligned with self.k_vsc_vmdc_diff
        """
        vd = self.nc.converter_data
        out = np.zeros(len(self.k_vsc_vmdc_diff))
        for i in range(len(self.k_vsc_vmdc_diff)):
            k = int(self.k_vsc_vmdc_diff[i])
            out[i] = vd.control1_val[k] if self.vsc_vmdc_diff_side[i] == 1 else vd.control2_val[k]
        return out

    def _pfp_droop_slopes(self) -> Vec:
        """
        Signed slope s * d(Pdc_droop)/du of the Pdc voltage-droop law [pu]
        u = s * (Vfp - Vfn) is the voltage diff and
        s = +1 on a positive pole, -1 on a negative pole
        """
        vd = self.nc.converter_data
        out = np.zeros(len(self.k_vsc_pfp_droop))
        for i in range(len(self.k_vsc_pfp_droop)):
            k = int(self.k_vsc_pfp_droop[i])
            if self.vsc_pfp_droop_side[i] == 1:
                droop, uset = vd.control1_val_droop[k], vd.control1_droop_val[k]
                umin, umax = vd.control1_droop_val_min[k], vd.control1_droop_val_max[k]
                Pset, Pmin, Pmax = vd.control1_val[k], vd.control1_val_min[k], vd.control1_val_max[k]
            else:
                droop, uset = vd.control2_val_droop[k], vd.control2_droop_val[k]
                umin, umax = vd.control2_droop_val_min[k], vd.control2_droop_val_max[k]
                Pset, Pmin, Pmax = vd.control2_val[k], vd.control2_val_min[k], vd.control2_val_max[k]

            # signed pole voltages, matching _pfp_droop_values
            vdc_p = self.Vm[vd.F[k]] * np.cos(self.Va[vd.F[k]])
            if vd.F_dcn[k] > -1:
                vdc_n = self.Vm[vd.F_dcn[k]] * np.cos(self.Va[vd.F_dcn[k]])
            else:
                vdc_n = 0.0
            if vdc_p > 0.0:
                s = 1.0
            else:
                s = -1.0
            u = s * (vdc_p - vdc_n)

            if umin <= u <= umax:
                P_droop = vd.rates[k] * 100.0 / droop
                Pdc = Pset * self.nc.Sbase - P_droop * (uset - u)
                if Pmin <= Pdc <= Pmax:
                    out[i] = s * P_droop / self.nc.Sbase
        return out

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
        c = b + len(self.u_vsc_ifp)
        d = c + len(self.u_vsc_pt)
        e = d + len(self.u_vsc_qt)
        f = e + nhvdc
        g = f + nhvdc
        h = g + nhvdc
        i = h + nhvdc
        j = i + len(self.u_cbr_m)
        k = j + len(self.u_cbr_tau)

        # copy the sliceable vectors
        Vm_ = self.Vm.copy()
        Va_ = self.Va.copy()
        Ifp_vsc_ = self.Ifp_vsc.copy()
        Pt_vsc_ = self.Pt_vsc.copy()
        Qt_vsc_ = self.Qt_vsc.copy()

        # update the vectors
        Va_[self.i_u_va] = x[0:a]
        Vm_[self.i_u_vm] = x[a:b]
        Ifp_vsc_[self.u_vsc_ifp] = x[b:c]
        Pt_vsc_[self.u_vsc_pt] = x[c:d]
        Qt_vsc_[self.u_vsc_qt] = x[d:e]
        Pf_hvdc_ = x[e:f]
        Pt_hvdc_ = x[f:g]
        Qf_hvdc_ = x[g:h]
        Qt_hvdc_ = x[h:i]
        m_ = x[i:j]
        tau_ = x[j:k]
        lcc_count: int = len(self.lcc_indices)
        alpha_: Vec = x[k:k + lcc_count]
        overlap_: Vec = x[k + lcc_count:k + 2 * lcc_count]
        x_ser_: Vec = x[k + 2 * lcc_count:k + 2 * lcc_count + len(self.u_ser_x)]

        # Controllable branches ----------------------------------------------------------------------------------------
        tm[1] = time.time()

        m2, tau2 = self._get_branch_taps(m=m_, tau=tau_)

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

        # Asynchronous Generators --------------------------------------------------------------------------------------
        Qag = compute_asynchronous_generator_q_per_bus(nbus=self.nc.bus_data.nbus,
                                                       V=V,
                                                       gen_bus_idx=self.nc.generator_data.bus_idx,
                                                       gen_active=self.nc.generator_data.active,
                                                       gen_types=self.nc.generator_data.tpe_int,
                                                       Rs=self.nc.generator_data.Rs,
                                                       Xs=self.nc.generator_data.Xs,
                                                       Xm=self.nc.generator_data.Xm,
                                                       Rr=self.nc.generator_data.Rr,
                                                       Xr=self.nc.generator_data.Xr,
                                                       P=self.nc.generator_data.p,
                                                       Snom=self.nc.generator_data.snom)

        # AC buses use bus-frame ZIP current Vm * conj(I0), while DC buses use signed V * conj(I0)
        # so negative-pole current sources keep their physical direction (matching fx()).
        Sbus = compute_zip_power(self.S0, self.I0, self.Y0, Vm_) + self.nc.get_exponential_load_injections_pu(Vm_) + 1j * Qag / self.nc.Sbase
        dc_buses: BoolVec = self.nc.bus_data.is_dc.astype(bool)
        Sbus[dc_buses] = (self.S0[dc_buses]
                          + 1j * Qag[dc_buses] / self.nc.Sbase
                          + V[dc_buses] * np.conj(self.I0[dc_buses])
                          + V[dc_buses] * np.conj(V[dc_buses]) * np.conj(self.Y0[dc_buses]))
        Sbus += 1j * self.static_droop.delta_q_bus(V)
        Sbus += 1j * self.shunt_droop.delta_q_bus(V)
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
                    Qt_vsc_[k] = np.abs(V[self.nc.converter_data.T[k]] ** 2) * self.nc.converter_data.ysvs[
                        k] / self.nc.Sbase

                elif self.nc.converter_data.control2_int[k] == ConverterControlType.Qac.idx():
                    Qt_vsc_[k] = np.abs(V[self.nc.converter_data.T[k]] ** 2) * self.nc.converter_data.ysvs[
                        k] / self.nc.Sbase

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

        T_vsc = self.nc.converter_data.T
        Fdcp_vsc = self.nc.converter_data.F
        Fdcn_vsc = self.nc.converter_data.F_dcn
        It = np.sqrt(Pt_vsc_ * Pt_vsc_ + Qt_vsc_ * Qt_vsc_) / Vm_[T_vsc]
        It2 = It * It
        PLoss_IEC = (self.nc.converter_data.alpha3 * It2
                     + self.nc.converter_data.alpha2 * It
                     + self.nc.converter_data.alpha1)
        lcc: IntVec = self.lcc_indices
        if len(lcc) > 0:
            dc_bases: Vec = self.nc.bus_data.Vnom[Fdcp_vsc[lcc]]
            PLoss_IEC[lcc] = (2.0 * self.nc.converter_data.lcc_bridges[lcc] * self.nc.converter_data.lcc_resistance[lcc]
                              * Ifp_vsc_[lcc] ** 2 * self.nc.Sbase / dc_bases ** 2)
        else:
            pass

        Vdc_p_vsc_ = Vm_[Fdcp_vsc] * np.cos(Va_[Fdcp_vsc])
        Vdc_n_vsc_ = np.zeros(self.nc.converter_data.nelm)
        has_return = Fdcn_vsc > -1
        Vdc_n_vsc_[has_return] = Vm_[Fdcn_vsc[has_return]] * np.cos(Va_[Fdcn_vsc[has_return]])
        Udc_vsc_ = Vdc_p_vsc_ - Vdc_n_vsc_
        # the return pole carries -Ifp always, just change signs
        Pfp_vsc_ = Vdc_p_vsc_ * Ifp_vsc_
        Pfn_vsc_ = -Vdc_n_vsc_ * Ifp_vsc_

        loss_vsc = PLoss_IEC - Pt_vsc_ - Pfp_vsc_ - Pfn_vsc_
        St_vsc = make_complex(Pt_vsc_, Qt_vsc_)

        # Pdc voltage-droop equation per droop converter: Udc * Ifp - droop(Vdc) = 0
        droop_vsc = Udc_vsc_[self.k_vsc_pfp_droop] * Ifp_vsc_[self.k_vsc_pfp_droop] - self._pfp_droop_values(V)

        # Bipolar Pdc equation: pole-to-return voltage times pole current
        kp = self.k_vsc_pdc
        pdc_vsc = Udc_vsc_[kp] * Ifp_vsc_[kp] - self.vsc_pdc_set / self.nc.Sbase

        # Bipolar Vm_dc pole-to-pole voltage equation: (V[F].real - V[F_dcn].real) - Udc_set = 0
        kk = self.k_vsc_vmdc_diff
        vmdc_diff = ((V[self.nc.converter_data.F[kk]].real - V[self.nc.converter_data.F_dcn[kk]].real)
                     - self._vmdc_diff_setpoints())

        # Add the 3rd equation per VSC
        current_vsc = It ** 2 - Imax_vsc ** 2

        # DC Bus Current balance ---------------------------------------------------------------------------------------
        # DC buses use a current eq. instead of a power mismatch to avoid div by 0
        tm[4] = time.time()
        is_dc_indices = self.i_k_p_dc

        I_passive_all = compute_current(adm_.Ybus, V)

        I_conv = calculate_vsc_currents(
            nbus=self.nc.bus_data.nbus,
            Fdcp_vsc=self.nc.converter_data.F,
            Fdcn_vsc=self.nc.converter_data.F_dcn,
            Ifp_vsc=Ifp_vsc_
        )

        # The injections of loads and generators at DC buses enter as currents too
        I_injections = np.conj(Sbus[is_dc_indices] / (V[is_dc_indices] + 1e-20))

        dI_dc = (I_conv[is_dc_indices] + I_passive_all[is_dc_indices] - I_injections).real

        # HVDC ---------------------------------------------------------------------------------------------------------
        tm[5] = time.time()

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
        tm[6] = time.time()

        Scalc_active = calc_flows_active_branch_per_bus(
            nbus=self.nc.bus_data.nbus,
            F_hvdc=self.nc.hvdc_data.F,
            T_hvdc=self.nc.hvdc_data.T,
            Sf_hvdc=Sf_hvdc,
            St_hvdc=St_hvdc,
            Fdcp_vsc=self.nc.converter_data.F,
            Fdcn_vsc=self.nc.converter_data.F_dcn,
            T_vsc=self.nc.converter_data.T,
            Vm=Vm_,
            Va=Va_,
            Ifp_vsc=Ifp_vsc_,
            St_vsc=St_vsc)

        Scalc_ = Scalc_active + Scalc_passive
        if len(self.upfc_indices) > 0:
            add_upfc_nodal_power(
                Scalc=Scalc_,
                upfc_f=self.upfc_f,
                upfc_t=self.upfc_t,
                upfc_pset=self.upfc_pset,
                upfc_s_to=self.upfc_s_to,
                upfc_s2=self.upfc_s2,
                upfc_r=self.upfc_r,
                upfc_control_mode=self.upfc_control_mode,
                upfc_vcr=self.upfc_vcr,
                upfc_ys=self.upfc_ys,
                upfc_shunt_clamped=self.upfc_shunt_clamped,
                upfc_qsh_fixed=self.upfc_qsh_fixed,
                V=V,
                Vm=Vm_,
            )
        else:
            pass

        if len(self.statcom_indices) > 0:
            unctrl_st: BoolVec = ~self.statcom_controlled
            if np.any(unctrl_st):
                np.add.at(Scalc_, self.statcom_bus[unctrl_st], -1.0j * self.statcom_q_fixed[unctrl_st])
            else:
                pass
        else:
            pass

        if len(self.svc_indices) > 0:
            unctrl_svc: BoolVec = ~self.svc_controlled
            if np.any(unctrl_svc):
                svc_buses_u, q_svc_u, _ = self._compute_svc_q_and_dq(Vm_, unctrl_svc)
                np.add.at(Scalc_, svc_buses_u, -1.0j * q_svc_u)
            else:
                pass
        else:
            pass

        if len(self.sync_comp_indices) > 0:
            unctrl_sc: BoolVec = ~self.sync_comp_controlled
            if np.any(unctrl_sc):
                np.add.at(Scalc_, self.sync_comp_bus[unctrl_sc], -1.0j * self.sync_comp_q_fixed[unctrl_sc])
            else:
                pass
        else:
            pass

        dP_ser: Vec = np.zeros(0, dtype=float)
        if len(self.u_ser_x) > 0:
            ys_ser: CxVec = 1.0 / (self.ser_x_r + 1.0j * (x_ser_ + 1e-20))
            vf_ser: CxVec = V[self.ser_x_f]
            vt_ser: CxVec = V[self.ser_x_t]
            sf_ser: CxVec = vf_ser * np.conj((vf_ser - vt_ser) * ys_ser)
            st_ser: CxVec = vt_ser * np.conj((vt_ser - vf_ser) * ys_ser)
            np.add.at(Scalc_, self.ser_x_f, sf_ser)
            np.add.at(Scalc_, self.ser_x_t, st_ser)
            dP_ser = sf_ser.real - self.ser_x_pset
        else:
            pass

        if len(self.fixed_ser_x) > 0:
            f_fix: IntVec = self.nc.passive_branch_data.F[self.fixed_ser_x]
            t_fix: IntVec = self.nc.passive_branch_data.T[self.fixed_ser_x]
            r_fix: Vec = self.nc.passive_branch_data.R[self.fixed_ser_x]
            ys_fix: CxVec = 1.0 / (r_fix + 1.0j * (self.fixed_ser_x_val + 1e-20))
            vf_fix: CxVec = V[f_fix]
            vt_fix: CxVec = V[t_fix]
            np.add.at(Scalc_, f_fix, vf_fix * np.conj((vf_fix - vt_fix) * ys_fix))
            np.add.at(Scalc_, t_fix, vt_fix * np.conj((vt_fix - vf_fix) * ys_fix))
        else:
            pass

        if len(self.ipfc_indices) > 0:
            is_ipfc, s_to_ipfc = self._compute_ipfc_flows(V)
            np.add.at(Scalc_, self.ipfc_f, V[self.ipfc_f] * np.conj(is_ipfc))
            np.add.at(Scalc_, self.ipfc_t, -s_to_ipfc)
        else:
            pass

        dS = Scalc_ - Sbus

        vd: ConverterData = self.nc.converter_data

        # LCC ----------------------------------------------------------------------------------------------------------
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
            source_return_rows=self.lcc_source_return_rows)

        # compose the residuals vector ---------------------------------------------------------------------------------
        tm[7] = time.time()

        f_ = np.r_[
            dS[self.i_k_p].real,
            dS[self.i_k_q].imag,
            loss_vsc,
            current_vsc[self.k_vsc_i],
            droop_vsc,
            pdc_vsc,
            vmdc_diff,
            dI_dc,
            loss_hvdc,
            inj_hvdc,
            Pf_cbr - self.cbr_pf_set,
            Pt_cbr - self.cbr_pt_set,
            Qf_cbr - self.cbr_qf_set,
            Qt_cbr - self.cbr_qt_set,
            (dS[self.sharing_sources].imag - self.sharing_ratios * dS[self.sharing_references].imag),
            lcc_bridge,
            lcc_overlap_residual,
            lcc_reactive_residual,
            lcc_control,
            dP_ser,
        ]

        tm[8] = time.time()

        if update_class_vars:
            self._Va = Va_
            self._Vm = Vm_
            self.Ifp_vsc = Ifp_vsc_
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
        # Controls may have been edited between solves. Refresh the cached row
        # selections before evaluating either the residual or its Jacobian.
        if len(self.lcc_indices) > 0:
            controls: IntVec = self.nc.converter_data.lcc_control[self.lcc_indices]
            sources: IntVec = self.lcc_margin_source[self.lcc_indices]
            if (not np.array_equal(controls, self.lcc_control_snapshot)
                    or not np.array_equal(sources, self.lcc_margin_snapshot)
                    or not np.array_equal(self.lcc_original_control, self.lcc_original_control_snapshot)):
                fixed_voltage: BoolVec = np.ones(self.nc.nbus, dtype=bool)
                fixed_voltage[self.i_u_vm] = False
                self._set_remote_sharing_indices(fixed_voltage)
            else:
                pass
        else:
            pass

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

            # Apply coordinated DC undervoltage switching before testing valve limits.
            any_change = self._switch_lcc_power_orders()
            if any_change:
                for index in self.lcc_indices:
                    if (self.lcc_original_control[index] == LccControlType.DcPower.idx()
                            and self.nc.converter_data.lcc_control[index] == LccControlType.DcCurrent.idx()):
                        self.lcc_original_order[index] = (abs(self.lcc_original_order[index]) /
                                                          self.nc.converter_data.lcc_scheduled_voltage[index])
                        self.lcc_original_control[index] = LccControlType.DcCurrent.idx()
                    else:
                        pass
            else:
                pass

            # Adjust transformer taps before releasing an LCC control at an angle limit.
            for row, index in enumerate(self.lcc_indices):
                data: ConverterData = self.nc.converter_data
                angle: float = (self.lcc_alpha[row] if data.lcc_mode[index] > 0
                                else np.pi - self.lcc_alpha[row] - self.lcc_overlap[row])
                lower: float = data.lcc_angle_min[index]
                upper: float = data.lcc_angle_max[index]
                if angle < lower - 1e-7:
                    bound: float = lower
                    tap_direction: int = -1
                elif angle > upper + 1e-7:
                    bound = upper
                    tap_direction = 1
                else:
                    bound = angle
                    tap_direction = 0
                if tap_direction != 0:
                    angle_control: int = (LccControlType.FiringAngle.idx() if data.lcc_mode[index] > 0
                                          else LccControlType.ExtinctionAngle.idx())
                    current_control: int = data.lcc_control[index]
                    tap: float = data.lcc_tap[index]
                    next_tap: float = min(data.lcc_tap_max[index],
                                          max(data.lcc_tap_min[index], tap + tap_direction * data.lcc_tap_step[index]))
                    reversed_step: bool = (self.lcc_tap_direction[row] != 0
                                           and tap_direction != self.lcc_tap_direction[row])
                    if reversed_step and not self.lcc_tap_locked[row]:
                        self.lcc_tap_locked[row] = True
                        if tap_direction < 0:
                            data.lcc_tap[index] = self.lcc_tap_previous[row]
                            any_change = True
                        else:
                            pass
                    elif (current_control != angle_control and not self.lcc_tap_locked[row]
                          and abs(next_tap - tap) > 1e-10):
                        self.lcc_tap_previous[row] = tap
                        self.lcc_tap_direction[row] = tap_direction
                        data.lcc_tap[index] = next_tap
                        any_change = True
                        self.logger.add_info("LCC transformer tap adjusted for angle limit",
                                             device=data.names[index], value=next_tap)
                    elif tap_direction > 0 and current_control != angle_control:
                        # PSS/E ANGMX is a nominal tap-control target, not a hard valve limit.
                        pass
                    elif current_control != angle_control or abs(np.deg2rad(data.lcc_setpoint[index]) - bound) > 1e-7:
                        data.lcc_control[index] = angle_control
                        data.lcc_setpoint[index] = np.rad2deg(bound)
                        self.lcc_margin_source[index] = -1
                        any_change = True
                        self.logger.add_warning("LCC control released at angle limit", device=data.names[index],
                                                value=data.lcc_setpoint[index])
                    else:
                        pass
                else:
                    pass



            if len(self.lcc_indices) > 0 and not any_change:
                data = self.nc.converter_data
                blocked_groups: BoolVec = np.zeros(len(self.lcc_group_ptr) - 1, dtype=bool)
                changed_shared: BoolVec = select_shared_bus_lcc_margin(
                    self.lcc_group_members, self.lcc_group_ptr, self.lcc_group_inverter, data.lcc_mode, data.lcc_pole,
                    data.lcc_control,
                    self.lcc_margin_source, data.lcc_margin, data.lcc_ratio, data.lcc_tap, data.lcc_reactance,
                    data.lcc_resistance, data.lcc_bridges, data.lcc_angle_min, data.F, data.F_dcn, data.T,
                    self.nc.bus_data.Vnom, self.nc.Sbase,
                    self.Vm, self.Va, self.Ifp_vsc, self.lcc_original_control, self.lcc_original_order,
                    self.S0, self.I0, self.Y0, self.nc.get_Yshunt_bus_pu(), blocked_groups,
                    LccControlType.FiringAngle.idx(),
                    LccControlType.DcCurrent.idx(), LccControlType.DcPower.idx(), LccControlType.DcVoltage.idx())
                for index in np.flatnonzero(changed_shared):
                    self.logger.add_info("LCC inverter regulates rectifier margin",
                                         device=data.names[index], value=data.names[self.lcc_margin_source[index]])
                for group_index in np.flatnonzero(blocked_groups):
                    first_member: int = self.lcc_group_members[self.lcc_group_ptr[group_index]]
                    self.logger.add_warning("LCC rectifier margins cannot be met simultaneously",
                                            device=data.names[first_member])
                any_change = bool(np.any(changed_shared))
            else:
                pass
            if len(self.lcc_indices) > 0 and not any_change:
                data = self.nc.converter_data
                any_change = redistribute_lcc_orders(
                    self.lcc_group_members, self.lcc_group_ptr, data.lcc_mode, data.lcc_pole, data.lcc_control,
                    data.lcc_setpoint, data.lcc_margin, data.lcc_participation, data.F, data.F_dcn,
                    self.nc.bus_data.Vnom, self.nc.Sbase, self.Vm, self.Va, self.Ifp_vsc,
                    self.lcc_original_control, self.lcc_original_order, LccControlType.FiringAngle.idx(),
                    LccControlType.DcPower.idx(), LccControlType.DcCurrent.idx())
            else:
                pass
            if len(self.lcc_indices) > 0 and not any_change:
                data = self.nc.converter_data
                changed_remote: BoolVec = select_lcc_margin_source(
                    self.lcc_group_members, self.lcc_group_ptr, data.lcc_mode, data.lcc_pole, data.lcc_control,
                    self.lcc_original_control, self.lcc_original_order, data.lcc_margin, data.F, data.F_dcn,
                    self.nc.bus_data.Vnom, self.nc.Sbase, self.Vm, self.Va, self.Ifp_vsc, self.lcc_margin_source,
                    blocked_groups,
                    LccControlType.FiringAngle.idx(), LccControlType.DcCurrent.idx(), LccControlType.DcPower.idx(),
                    LccControlType.DcVoltage.idx())
                for index in np.flatnonzero(changed_remote):
                    self.logger.add_info("LCC inverter regulates rectifier margin",
                                         device=data.names[index], value=data.names[self.lcc_margin_source[index]])
                any_change = bool(np.any(changed_remote))
            else:
                pass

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
                # Device-owned voltage ports enforce their own physical Q/B
                # limits below. Generator-only aggregate bounds are zero at
                # these buses and must not prematurely release their voltage.
                free_q[self.upfc_f[self.upfc_shunt_ctrl_idx]] = False
                free_q[self.statcom_bus[self.statcom_controlled]] = False
                free_q[self.svc_bus[self.svc_controlled]] = False
                free_q[self.sync_comp_bus[self.sync_comp_controlled]] = False
                pv = self.i_k_p[free_q[self.i_k_p]]
                fixed_q: Vec
                voltage_q: Vec
                fixed_q, voltage_q = get_reactive_power_control_contributions(
                    self.nc, self.V, self.I0, self.Y0,
                    self.static_droop.delta_q_bus(self.V) + self.shunt_droop.delta_q_bus(self.V))
                changed, i_u_vm, i_k_q = control_q_for_generalized_method(
                    self.Scalc, self.S0, pv, self.i_u_vm, self.i_k_q,
                    self.Qmin, self.Qmax, fixed_q, voltage_q, self.nc.get_voltage_control_bus_indices())

                if len(changed) > 0:
                    any_change = True

                    # update the bus type lists
                    self._update_Qlim_indices(i_u_vm=i_u_vm, i_k_q=i_k_q)

                    # the composition of x may have changed, so recompute
                    x = self.var2x()

                if len(self.upfc_shunt_ctrl_idx) > 0:
                    Sbus_nodal_upfc: CxVec = (
                        compute_zip_power(self.S0, self.I0, self.Y0, self.Vm) + self.nc.get_exponential_load_injections_pu(self.Vm)
                        + 1.0j * self.static_droop.delta_q_bus(self.V)
                        + 1.0j * self.shunt_droop.delta_q_bus(self.V)
                    )
                    ctrl_rows: IntVec = self.upfc_shunt_ctrl_idx
                    f_ctrl_u: IntVec = self.upfc_f[ctrl_rows]
                    t_ctrl_u: IntVec = self.upfc_t[ctrl_rows]
                    is_pu_ctrl: CxVec = np.conj(self.upfc_s_to[ctrl_rows] / (self.V[t_ctrl_u] + 1e-20))
                    q_se_f_ctrl: Vec = (self.V[f_ctrl_u] * np.conj(is_pu_ctrl)).imag
                    q_sh_inj: Vec = (self.Scalc[f_ctrl_u].imag - Sbus_nodal_upfc[f_ctrl_u].imag) + q_se_f_ctrl
                    q_min_u: Vec = self.upfc_qsh_min[ctrl_rows]
                    q_max_u: Vec = self.upfc_qsh_max[ctrl_rows]
                    violated: BoolVec = (q_sh_inj < q_min_u - 1e-6) | (q_sh_inj > q_max_u + 1e-6)
                    if np.any(violated):
                        any_change = True
                        v_rows: IntVec = ctrl_rows[violated]
                        self.upfc_qsh_fixed[v_rows] = np.clip(
                            q_sh_inj[violated], self.upfc_qsh_min[v_rows], self.upfc_qsh_max[v_rows]
                        )
                        self.upfc_shunt_clamped[v_rows] = True
                        self.upfc_shunt_controlled[v_rows] = False
                        f_rel: IntVec = self.upfc_f[v_rows]
                        self.is_vm_controlled[f_rel] = False
                        self.is_q_controlled[f_rel] = True
                        self.upfc_shunt_ctrl_idx = np.where(self.upfc_shunt_controlled)[0]
                        self.upfc_no_shunt_ctrl_idx = np.where(~self.upfc_shunt_controlled)[0]
                        self._update_Qlim_indices(
                            i_u_vm=np.where(self.is_vm_controlled == 0)[0],
                            i_k_q=np.where(self.is_q_controlled == 1)[0],
                        )
                        x = self.var2x()
                    else:
                        pass
                else:
                    pass
                statcom_ctrl_rows: IntVec = np.where(self.statcom_controlled)[0]
                if len(statcom_ctrl_rows) > 0:
                    Sbus_nodal_st: CxVec = (
                        compute_zip_power(self.S0, self.I0, self.Y0, self.Vm) + self.nc.get_exponential_load_injections_pu(self.Vm)
                        + 1.0j * self.static_droop.delta_q_bus(self.V)
                        + 1.0j * self.shunt_droop.delta_q_bus(self.V)
                    )
                    b_st_c: IntVec = self.statcom_bus[statcom_ctrl_rows]
                    q_st_inj: Vec = self.Scalc[b_st_c].imag - Sbus_nodal_st[b_st_c].imag
                    q_st_max_eff: Vec = np.minimum(
                        self.statcom_qmax[statcom_ctrl_rows],
                        self.Vm[b_st_c] * self.statcom_snom[statcom_ctrl_rows],
                    )
                    q_st_min_eff: Vec = np.maximum(
                        self.statcom_qmin[statcom_ctrl_rows],
                        -self.Vm[b_st_c] * self.statcom_snom[statcom_ctrl_rows],
                    )
                    st_viol: BoolVec = (q_st_inj < q_st_min_eff - 1e-6) | (q_st_inj > q_st_max_eff + 1e-6)
                    if np.any(st_viol):
                        any_change = True
                        v_st: IntVec = statcom_ctrl_rows[st_viol]
                        self.statcom_q_fixed[v_st] = np.clip(
                            q_st_inj[st_viol], q_st_min_eff[st_viol], q_st_max_eff[st_viol]
                        )
                        self.statcom_clamped[v_st] = True
                        self.statcom_controlled[v_st] = False
                        b_rel_st: IntVec = self.statcom_bus[v_st]
                        self.is_vm_controlled[b_rel_st] = False
                        self.is_q_controlled[b_rel_st] = True
                        self._update_Qlim_indices(
                            i_u_vm=np.where(self.is_vm_controlled == 0)[0],
                            i_k_q=np.where(self.is_q_controlled == 1)[0],
                        )
                        x = self.var2x()
                    else:
                        pass
                else:
                    pass
                svc_ctrl_rows: IntVec = np.where(self.svc_controlled)[0]
                if len(svc_ctrl_rows) > 0:
                    Sbus_nodal_svc: CxVec = (
                        compute_zip_power(self.S0, self.I0, self.Y0, self.Vm) + self.nc.get_exponential_load_injections_pu(self.Vm)
                        + 1.0j * self.static_droop.delta_q_bus(self.V)
                        + 1.0j * self.shunt_droop.delta_q_bus(self.V)
                    )
                    b_svc_c: IntVec = self.svc_bus[svc_ctrl_rows]
                    vm_svc: Vec = self.Vm[b_svc_c]
                    vm_svc_sq: Vec = np.maximum(vm_svc ** 2, 1e-12)
                    q_svc_inj: Vec = self.Scalc[b_svc_c].imag - Sbus_nodal_svc[b_svc_c].imag
                    q_svc_min_eff: Vec = self.svc_bmin[svc_ctrl_rows] * vm_svc_sq
                    q_svc_max_eff: Vec = self.svc_bmax[svc_ctrl_rows] * vm_svc_sq
                    svc_viol: BoolVec = (q_svc_inj < q_svc_min_eff - 1e-6) | (q_svc_inj > q_svc_max_eff + 1e-6)
                    if np.any(svc_viol):
                        any_change = True
                        v_svc: IntVec = svc_ctrl_rows[svc_viol]
                        self.svc_b_fixed[v_svc] = np.clip(
                            q_svc_inj[svc_viol] / vm_svc_sq[svc_viol],
                            self.svc_bmin[v_svc],
                            self.svc_bmax[v_svc],
                        )
                        self.svc_clamped[v_svc] = True
                        self.svc_controlled[v_svc] = False
                        b_rel_svc: IntVec = self.svc_bus[v_svc]
                        self.is_vm_controlled[b_rel_svc] = False
                        self.is_q_controlled[b_rel_svc] = True
                        self._update_Qlim_indices(
                            i_u_vm=np.where(self.is_vm_controlled == 0)[0],
                            i_k_q=np.where(self.is_q_controlled == 1)[0],
                        )
                        x = self.var2x()
                    else:
                        pass
                else:
                    pass
                sync_comp_ctrl_rows: IntVec = np.where(self.sync_comp_controlled)[0]
                if len(sync_comp_ctrl_rows) > 0:
                    Sbus_nodal_sc: CxVec = (
                        compute_zip_power(self.S0, self.I0, self.Y0, self.Vm) + self.nc.get_exponential_load_injections_pu(self.Vm)
                        + 1.0j * self.static_droop.delta_q_bus(self.V)
                        + 1.0j * self.shunt_droop.delta_q_bus(self.V)
                    )
                    b_sc_c: IntVec = self.sync_comp_bus[sync_comp_ctrl_rows]
                    q_sc_inj: Vec = self.Scalc[b_sc_c].imag - Sbus_nodal_sc[b_sc_c].imag
                    q_sc_min: Vec = self.sync_comp_qmin[sync_comp_ctrl_rows]
                    q_sc_max: Vec = self.sync_comp_qmax[sync_comp_ctrl_rows]
                    sc_viol: BoolVec = (q_sc_inj < q_sc_min - 1e-6) | (q_sc_inj > q_sc_max + 1e-6)
                    if np.any(sc_viol):
                        any_change = True
                        v_sc: IntVec = sync_comp_ctrl_rows[sc_viol]
                        self.sync_comp_q_fixed[v_sc] = np.clip(
                            q_sc_inj[sc_viol], q_sc_min[sc_viol], q_sc_max[sc_viol]
                        )
                        self.sync_comp_clamped[v_sc] = True
                        self.sync_comp_controlled[v_sc] = False
                        b_rel_sc: IntVec = self.sync_comp_bus[v_sc]
                        self.is_vm_controlled[b_rel_sc] = False
                        self.is_q_controlled[b_rel_sc] = True
                        self._update_Qlim_indices(
                            i_u_vm=np.where(self.is_vm_controlled == 0)[0],
                            i_k_q=np.where(self.is_q_controlled == 1)[0],
                        )
                        x = self.var2x()
                    else:
                        pass
                else:
                    pass

            if len(self.u_ser_x) > 0:
                tcsc_viol: BoolVec = self.ser_x_is_tcsc & (
                    (self.x_ser < self.ser_x_min - 1e-7) | (self.x_ser > self.ser_x_max + 1e-7)
                )
                if np.any(tcsc_viol):
                    any_change = True
                    clamped_x: Vec = np.clip(
                        self.x_ser[tcsc_viol], self.ser_x_min[tcsc_viol], self.ser_x_max[tcsc_viol]
                    )
                    self.fixed_ser_x = np.r_[self.fixed_ser_x, self.u_ser_x[tcsc_viol]].astype(int)
                    self.fixed_ser_x_val = np.r_[self.fixed_ser_x_val, clamped_x]
                    keep_ser: BoolVec = ~tcsc_viol
                    self.u_ser_x = self.u_ser_x[keep_ser]
                    self.x_ser = self.x_ser[keep_ser]
                    self.ser_x_is_tcsc = self.ser_x_is_tcsc[keep_ser]
                    self.ser_x_min = self.ser_x_min[keep_ser]
                    self.ser_x_max = self.ser_x_max[keep_ser]
                    self.ser_x_pset = self.ser_x_pset[keep_ser]
                    self.ser_x_f = self.ser_x_f[keep_ser]
                    self.ser_x_t = self.ser_x_t[keep_ser]
                    self.ser_x_r = self.ser_x_r[keep_ser]
                    x = self.var2x()
                else:
                    pass
            else:
                pass



            # discrete shunt logic
            if self.discrete_shunt_control.apply(Vm=self.Vm, adm=self.adm):
                any_change = True

            # Synchronous droop is already evaluated with the other Q-V injections.
            if len(self.static_droop.generator_idx) == 0 and self.qv_droop_control.apply(S0=self.S0, Vm=self.Vm):
                any_change = True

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

                    It_i = np.sqrt(self.Pt_vsc[i] ** 2 + self.Qt_vsc[i] ** 2) / self.Vm[self.nc.converter_data.T[i]]
                    Imax = self.nc.converter_data.rates[i] / self.nc.Sbase  # Assume 1.0 p.u. base voltage

                    # print(f"Josep current: {It_i}, Imax: {Imax}")

                    if (self.nc.converter_data.lcc_mode[i] == 0 and It_i > Imax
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
                        elif self.nc.converter_data.control1_int[i] in (ConverterControlType.Pdc.idx(),
                                                                        ConverterControlType.Pdc_droop.idx()):
                            self.nc.converter_data.control1_int[i] = ConverterControlType.Imax.idx()
                            self.nc.converter_data.control1_val[i] = Imax
                            self.nc.converter_data.control1_branch_idx[i] = i
                            branch_ctrl_change = True
                        elif self.nc.converter_data.control2_int[i] in (ConverterControlType.Pdc.idx(),
                                                                        ConverterControlType.Pdc_droop.idx()):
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

                        if self.nc.converter_data.control1_int[i] in (ConverterControlType.Pdc.idx(),
                                                                      ConverterControlType.Pdc_droop.idx()):
                            self.nc.converter_data.control1_val[i] = 0.0
                        elif self.nc.converter_data.control2_int[i] in (ConverterControlType.Pdc.idx(),
                                                                        ConverterControlType.Pdc_droop.idx()):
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

                    # print(f"VSC {i} control 1: {self.nc.converter_data.control1[i]}")
                    print(f"VSC {i} control 2: {self.nc.converter_data.control2_int[i]}")

            # Check minimum AC voltage threshold for VSC disconnection
            n_disconnected_vscs = 0
            for i in range(self.nc.nconv):

                if self.nc.converter_data.active[i] and self.nc.converter_data.lcc_mode[i] == 0:

                    ac_bus_idx = self.nc.converter_data.T[i]
                    ac_voltage = self.Vm[ac_bus_idx]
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
                        self.nc.converter_data.remote_q_branch_original_idx[i] = -1

                        n_disconnected_vscs += 1

                        self.logger.add_info("VSC disconnected due to low AC voltage (Pac=0, Qac=0)",
                                             device=self.nc.converter_data.names[i],
                                             value=ac_voltage)

            if branch_ctrl_change:

                if len(m_fixed_idx) > 0:
                    self.m = np.delete(self.m, m_fixed_idx)

                if len(tau_fixed_idx) > 0:
                    self.tau = np.delete(self.tau, tau_fixed_idx)

                self.bus_types = self.nc.bus_data.bus_types.copy()
                self.is_p_controlled = self.nc.bus_data.is_p_controlled.copy()
                self.is_q_controlled = self.nc.bus_data.is_q_controlled.copy()
                self.is_vm_controlled = self.nc.bus_data.is_vm_controlled.copy()
                self.is_va_controlled = self.nc.bus_data.is_va_controlled.copy()
                self._set_branch_control_indices()
                self._n_tap_qf_controls = len(self.k_cbr_qf)
                self._set_vsc_control_indices()
                self._set_floating_dc_pair_reference()
                self._set_bus_control_indices()

                # re-apply the VSC setpoints after the control indices have been rebuilt
                if n_disconnected_vscs > 0:
                    self._seed_pdc_pole_currents()
                    self.Pt_vsc[self.k_vsc_pt] = self.vsc_pt_set / self.nc.Sbase
                    self.Qt_vsc[self.k_vsc_qt] = self.vsc_qt_set / self.nc.Sbase

                # the composition of x may have changed, so recompute
                x = self.var2x()

            if any_change or branch_ctrl_change:
                if any_change and not branch_ctrl_change:
                    # Preserve the current Q-limit state when refreshing LCC
                    # control rows after a switch or margin transfer.
                    fixed_voltage: BoolVec = np.ones(self.nc.nbus, dtype=bool)
                    fixed_voltage[self.i_u_vm] = False
                    self._set_remote_sharing_indices(fixed_voltage)
                else:
                    pass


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
        Sbus = compute_zip_power(self.S0, self.I0, self.Y0, self.Vm) + self.nc.get_exponential_load_injections_pu(self.Vm)
        # DC current sources act on a fixed signed axis. Using |V| on the
        # negative pole reverses its physical current and disagrees with compute_f.
        dc_buses: np.ndarray = self.nc.bus_data.is_dc.astype(bool)
        Sbus[dc_buses] = (self.S0[dc_buses]
                          + V[dc_buses] * np.conj(self.I0[dc_buses])
                          + np.abs(V[dc_buses]) ** 2 * np.conj(self.Y0[dc_buses]))
        Sbus += 1j * self.static_droop.delta_q_bus(V)
        Sbus += 1j * self.shunt_droop.delta_q_bus(V)
        Imax_vsc = self.nc.converter_data.rates / self.nc.Sbase

        # Update Ybus with the new taps
        m2, tau2 = self._get_branch_taps()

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
        Fdcp_vsc = self.nc.converter_data.F
        Fdcn_vsc = self.nc.converter_data.F_dcn
        It = np.sqrt(self.Pt_vsc * self.Pt_vsc + self.Qt_vsc * self.Qt_vsc) / self.Vm[T_vsc]
        It2 = It * It
        PLoss_IEC = (self.nc.converter_data.alpha3 * It2
                     + self.nc.converter_data.alpha2 * It
                     + self.nc.converter_data.alpha1)
        lcc: IntVec = self.lcc_indices
        if len(lcc) > 0:
            dc_bases: Vec = self.nc.bus_data.Vnom[Fdcp_vsc[lcc]]
            PLoss_IEC[lcc] = (2.0 * self.nc.converter_data.lcc_bridges[lcc] * self.nc.converter_data.lcc_resistance[lcc]
                              * self.Ifp_vsc[lcc] ** 2 * self.nc.Sbase / dc_bases ** 2)
        else:
            pass

        Vdc_p_vsc = self.Vm[Fdcp_vsc] * np.cos(self.Va[Fdcp_vsc])
        Vdc_n_vsc = np.zeros(self.nc.converter_data.nelm)
        has_return = Fdcn_vsc > -1
        Vdc_n_vsc[has_return] = self.Vm[Fdcn_vsc[has_return]] * np.cos(self.Va[Fdcn_vsc[has_return]])
        Udc_vsc = Vdc_p_vsc - Vdc_n_vsc
        # the return pole carries -Ifp structurally, hence Pfn = -Vfn * Ifp
        Pfp_vsc = Vdc_p_vsc * self.Ifp_vsc
        Pfn_vsc = -Vdc_n_vsc * self.Ifp_vsc

        loss_vsc = PLoss_IEC - self.Pt_vsc - Pfp_vsc - Pfn_vsc

        # Pdc voltage-droop equation per droop converter: Udc * Ifp - droop(Vdc) = 0
        droop_vsc = Udc_vsc[self.k_vsc_pfp_droop] * self.Ifp_vsc[self.k_vsc_pfp_droop] - self._pfp_droop_values(V)

        # Bipolar Pdc equation: pole-to-return voltage times pole current
        kp = self.k_vsc_pdc
        pdc_vsc = Udc_vsc[kp] * self.Ifp_vsc[kp] - self.vsc_pdc_set / self.nc.Sbase

        # Bipolar Vm_dc pole-to-pole voltage equation: (V[F].real - V[F_dcn].real) - Udc_set = 0
        kk = self.k_vsc_vmdc_diff
        vmdc_diff = (V[Fdcp_vsc[kk]].real - V[Fdcn_vsc[kk]].real) - self._vmdc_diff_setpoints()

        current_vsc = It ** 2 - Imax_vsc ** 2

        St_vsc = make_complex(self.Pt_vsc, self.Qt_vsc)

        # DC Bus Current balance ---------------------------------------------------------------------------------------
        # DC buses use a current mismatch instead of a power mismatch (see compute_f)
        is_dc_indices = self.i_k_p_dc

        I_passive_all = compute_current(self.adm.Ybus, V)

        I_conv = calculate_vsc_currents(
            nbus=self.nc.bus_data.nbus,
            Fdcp_vsc=Fdcp_vsc,
            Fdcn_vsc=Fdcn_vsc,
            Ifp_vsc=self.Ifp_vsc
        )

        I_injections = np.conj(Sbus[is_dc_indices] / (V[is_dc_indices] + 1e-20))

        dI_dc = (I_conv[is_dc_indices] + I_passive_all[is_dc_indices] - I_injections).real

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
            Fdcp_vsc=Fdcp_vsc,
            Fdcn_vsc=Fdcn_vsc,
            T_vsc=T_vsc,
            Vm=self.Vm,
            Va=self.Va,
            Ifp_vsc=self.Ifp_vsc,
            St_vsc=St_vsc)

        self.Scalc = Scalc_active + Scalc_passive
        if len(self.upfc_indices) > 0:
            add_upfc_nodal_power(
                Scalc=self.Scalc,
                upfc_f=self.upfc_f,
                upfc_t=self.upfc_t,
                upfc_pset=self.upfc_pset,
                upfc_s_to=self.upfc_s_to,
                upfc_s2=self.upfc_s2,
                upfc_r=self.upfc_r,
                upfc_control_mode=self.upfc_control_mode,
                upfc_vcr=self.upfc_vcr,
                upfc_ys=self.upfc_ys,
                upfc_shunt_clamped=self.upfc_shunt_clamped,
                upfc_qsh_fixed=self.upfc_qsh_fixed,
                V=V,
                Vm=self.Vm,
            )
        else:
            pass

        if len(self.statcom_indices) > 0:
            unctrl_st: BoolVec = ~self.statcom_controlled
            if np.any(unctrl_st):
                np.add.at(self.Scalc, self.statcom_bus[unctrl_st], -1.0j * self.statcom_q_fixed[unctrl_st])
            else:
                pass
        else:
            pass

        if len(self.svc_indices) > 0:
            unctrl_svc: BoolVec = ~self.svc_controlled
            if np.any(unctrl_svc):
                svc_buses_u, q_svc_u, _ = self._compute_svc_q_and_dq(self.Vm, unctrl_svc)
                np.add.at(self.Scalc, svc_buses_u, -1.0j * q_svc_u)
            else:
                pass
        else:
            pass

        if len(self.sync_comp_indices) > 0:
            unctrl_sc: BoolVec = ~self.sync_comp_controlled
            if np.any(unctrl_sc):
                np.add.at(self.Scalc, self.sync_comp_bus[unctrl_sc], -1.0j * self.sync_comp_q_fixed[unctrl_sc])
            else:
                pass
        else:
            pass

        dP_ser: Vec = np.zeros(0, dtype=float)
        if len(self.u_ser_x) > 0:
            ys_ser: CxVec = 1.0 / (self.ser_x_r + 1.0j * (self.x_ser + 1e-20))
            vf_ser: CxVec = V[self.ser_x_f]
            vt_ser: CxVec = V[self.ser_x_t]
            sf_ser: CxVec = vf_ser * np.conj((vf_ser - vt_ser) * ys_ser)
            st_ser: CxVec = vt_ser * np.conj((vt_ser - vf_ser) * ys_ser)
            np.add.at(self.Scalc, self.ser_x_f, sf_ser)
            np.add.at(self.Scalc, self.ser_x_t, st_ser)
            dP_ser = sf_ser.real - self.ser_x_pset
        else:
            pass

        if len(self.fixed_ser_x) > 0:
            f_fix: IntVec = self.nc.passive_branch_data.F[self.fixed_ser_x]
            t_fix: IntVec = self.nc.passive_branch_data.T[self.fixed_ser_x]
            r_fix: Vec = self.nc.passive_branch_data.R[self.fixed_ser_x]
            ys_fix: CxVec = 1.0 / (r_fix + 1.0j * (self.fixed_ser_x_val + 1e-20))
            vf_fix: CxVec = V[f_fix]
            vt_fix: CxVec = V[t_fix]
            np.add.at(self.Scalc, f_fix, vf_fix * np.conj((vf_fix - vt_fix) * ys_fix))
            np.add.at(self.Scalc, t_fix, vt_fix * np.conj((vt_fix - vf_fix) * ys_fix))
        else:
            pass

        if len(self.ipfc_indices) > 0:
            is_ipfc, s_to_ipfc = self._compute_ipfc_flows(V)
            np.add.at(self.Scalc, self.ipfc_f, V[self.ipfc_f] * np.conj(is_ipfc))
            np.add.at(self.Scalc, self.ipfc_t, -s_to_ipfc)
        else:
            pass

        dS = self.Scalc - Sbus

        vd: ConverterData = self.nc.converter_data

        # LCC ----------------------------------------------------------------------------------------------------------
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
            current=self.Ifp_vsc,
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
            source_return_rows=self.lcc_source_return_rows)

        # compose the residuals vector ---------------------------------------------------------------------------------
        self._f = np.r_[
            dS[self.i_k_p].real,
            dS[self.i_k_q].imag,
            loss_vsc,
            current_vsc[self.k_vsc_i],
            droop_vsc,
            pdc_vsc,
            vmdc_diff,
            dI_dc,
            dloss_hvdc,
            dinj_hvdc,
            Pf_cbr - self.cbr_pf_set,
            Pt_cbr - self.cbr_pt_set,
            Qf_cbr - self.cbr_qf_set,
            Qt_cbr - self.cbr_qt_set,
            (dS[self.sharing_sources].imag - self.sharing_ratios * dS[self.sharing_references].imag),
            lcc_bridge,
            lcc_overlap_residual,
            lcc_reactive_residual,
            lcc_control,
            dP_ser,
        ]

        return self._f

    def Jacobian(self, autodiff: Union[bool, None] = None) -> CscTuple:
        """
        Get the Jacobian of the current-based AC/DC formulation.
        :param autodiff: use the finite-difference Jacobian
        :return: Jacobian matrix in CscTuple format
        """
        if autodiff is None:
            autodiff = self.use_autodiff_jacobian

        if autodiff or len(self.u_ser_x) > 0 or len(self.fixed_ser_x) > 0 or len(self.ipfc_indices) > 0:
            J: CscTuple = calc_autodiff_jacobian(func=self.compute_f,
                                            x=self.var2x(),
                                            h=1e-7)
            return J
        else:
            # expanded tap arrays
            tap_modules, tap_angles = self._get_branch_taps()

            # HVDC parameters
            nhvdc = self.nc.hvdc_data.nelm
            hvdc_r_pu = self.nc.hvdc_data.r / (self.nc.hvdc_data.Vnf * self.nc.hvdc_data.Vnf / self.nc.Sbase)
            hvdc_droop_redone = np.zeros(nhvdc, dtype=float)
            if len(self.hvdc_droop_idx) > 0:
                hvdc_droop_redone[self.hvdc_droop_idx] = self.nc.hvdc_data.angle_droop[self.hvdc_droop_idx]

            # rebuild the phasor from the current Vm/Va
            V: CxVec = polar_to_rect(self.Vm, self.Va)

            # signed DC voltages per bus and pole-to-return per converter
            vd = self.nc.converter_data
            Vdc_bus: Vec = self.Vm * np.cos(self.Va)
            Udc_vsc: Vec = Vdc_bus[vd.F].copy()
            has_return = vd.F_dcn > -1
            Udc_vsc[has_return] -= Vdc_bus[vd.F_dcn[has_return]]

            # Include the LCC resistance loss in the shared converter-current
            # derivative: d(loss)/dIfp = -Udc + 4*n*R*Ifp*Sbase/Vbase^2.
            loss_current_voltage: Vec = Udc_vsc.copy()
            lcc: IntVec = self.lcc_indices
            loss_current_voltage[lcc] -= (4.0 * vd.lcc_bridges[lcc] * vd.lcc_resistance[lcc]
                                          * self.Ifp_vsc[lcc] * self.nc.Sbase
                                          / self.nc.bus_data.Vnom[vd.F[lcc]] ** 2)

            # voltage sensitivity factors of the Udc * Ifp equations
            pdc_factor: Vec = self.Ifp_vsc[self.k_vsc_pdc].copy()
            droop_factor: Vec = self.Ifp_vsc[self.k_vsc_pfp_droop] - self._pfp_droop_slopes()
            if len(self.static_droop.bus_idx) > 0 or len(self.shunt_droop.idx) > 0:
                dQinj_dVm: CscTuple = csc_add_ff(self.static_droop.dq_dvm(V), self.shunt_droop.dq_dvm(V))
            else:
                dQinj_dVm = csc_zeros(self.nc.nbus, self.nc.nbus)

            if len(self.svc_indices) > 0 and np.any(~self.svc_controlled):
                unctrl_svc: BoolVec = ~self.svc_controlled
                svc_dq_vec: Vec = np.zeros(self.nc.nbus, dtype=float)
                svc_buses_u, _, dq_svc_u = self._compute_svc_q_and_dq(self.Vm, unctrl_svc)
                np.add.at(svc_dq_vec, svc_buses_u, dq_svc_u)
                svc_dq_mat: CscTuple = (
                    self.nc.nbus,
                    self.nc.nbus,
                    np.arange(self.nc.nbus, dtype=np.int32),
                    np.arange(self.nc.nbus + 1, dtype=np.int32),
                    svc_dq_vec,
                )
                dQinj_dVm = csc_add_ff(dQinj_dVm, svc_dq_mat)
            else:
                pass

            # DC current-balance rows and the injection sensitivities
            dc_rows: IntVec = self.i_k_p_dc

            assert isspmatrix_csc(self.adm.Ybus)

            J_sym: CscTuple = adv_jacobian(
                nbus=self.nc.nbus,
                nbr=self.nc.nbr,
                nvsc=vd.nelm,
                nhvdc=nhvdc,
                F=self.nc.passive_branch_data.F,
                T=self.nc.passive_branch_data.T,
                Fdcp_vsc=vd.F,
                Fdcn_vsc=vd.F_dcn,
                T_vsc=vd.T,
                F_hvdc=self.nc.hvdc_data.F,
                T_hvdc=self.nc.hvdc_data.T,
                tap_angles=tap_angles,
                tap_modules=tap_modules,
                V=V,
                Vm=self.Vm,
                Va=self.Va,
                I0=self.I0,
                u_cbr_m=self.u_cbr_m,
                u_cbr_tau=self.u_cbr_tau,
                k_cbr_pf=self.k_cbr_pf,
                k_cbr_pt=self.k_cbr_pt,
                k_cbr_qf=self.k_cbr_qf,
                k_cbr_qt=self.k_cbr_qt,
                u_vsc_ifp=self.u_vsc_ifp,
                u_vsc_pt=self.u_vsc_pt,
                u_vsc_qt=self.u_vsc_qt,
                k_vsc_imax=self.k_vsc_i,
                alpha2=vd.alpha2,
                alpha3=vd.alpha3,
                hvdc_r=hvdc_r_pu,
                hvdc_droop=hvdc_droop_redone,
                i_u_vm=self.i_u_vm,
                i_u_va=self.i_u_va,
                i_k_p=self.i_k_p,
                i_k_q=self.sharing_q_indices,
                ordinary_q_count=len(self.i_k_q),
                sharing_source_positions=self.sharing_source_positions,
                sharing_reference_positions=self.sharing_reference_positions,
                sharing_ratios=self.sharing_ratios,
                exp_bus_idx=self.nc.load_data.bus_idx[self.nc.load_data.exp_load_idx],
                exp_S_pu=self.nc.load_data.S[self.nc.load_data.exp_load_idx] / self.nc.Sbase,
                exp_alpha=self.nc.load_data.alpha[self.nc.load_data.exp_load_idx],
                exp_beta=self.nc.load_data.beta[self.nc.load_data.exp_load_idx],
                Ifp_vsc=self.Ifp_vsc,
                Udc_vsc=Udc_vsc,
                k_vsc_pfp_droop=self.k_vsc_pfp_droop,
                droop_factor=droop_factor,
                k_vsc_pdc=self.k_vsc_pdc,
                pdc_factor=pdc_factor,
                k_vsc_vmdc_diff=self.k_vsc_vmdc_diff,
                dc_rows=dc_rows,
                is_dc=self.nc.bus_data.is_dc.astype(bool),
                Vdc_bus=Vdc_bus,
                S0r=self.S0.real,
                Y0r=self.Y0.real,
                Pt_vsc=self.Pt_vsc,
                Qt_vsc=self.Qt_vsc,
                Pf_hvdc=self.Pf_hvdc,
                Ys=self.adm.ys,
                Bc=self.nc.passive_branch_data.B,
                yff_cbr=self.adm.yff,
                yft_cbr=self.adm.yft,
                ytf_cbr=self.adm.ytf,
                ytt_cbr=self.adm.ytt,
                Yi=self.adm.Ybus.indices,
                Yp=self.adm.Ybus.indptr,
                Yx=self.adm.Ybus.data,
                dQinj_dVm=dQinj_dVm,
                upfc_f=self.upfc_f,
                upfc_t=self.upfc_t,
                upfc_r=self.upfc_r,
                upfc_s2=self.upfc_s2,
                upfc_control_mode=self.upfc_control_mode,
                upfc_vcr=self.upfc_vcr,
                upfc_ys=self.upfc_ys,
                loss_current_voltage=loss_current_voltage
            )
            if len(self.lcc_indices) > 0:
                # The existing Jacobian supplies the network and converter
                # equations.  LCC rows couple to its existing columns and to
                # the new firing/overlap columns; existing rows have zero
                # derivatives with respect to those angles.  Thus the full
                # system is [ J_sym  0 ; dF_lcc/dx  dF_lcc/dangles ].
                dvm: CscTuple = deriv.dLcc_dVm_csc(
                    self.lcc_indices, vd.F, vd.F_dcn, vd.T, self.nc.bus_data.Vnom, vd.lcc_mode, vd.lcc_pole,
                    vd.lcc_ratio, vd.lcc_tap, vd.lcc_reactance, vd.lcc_bridges, self.nc.Sbase,
                    self.Vm, self.Va, self.Ifp_vsc, self.lcc_alpha, self.lcc_overlap, self.lcc_vm_columns,
                    len(self.i_u_vm), self.lcc_voltage_derivative_rows, self.lcc_control_source,
                    self.lcc_effective_control, LccControlType.DcVoltage.idx())
                difp: CscTuple = deriv.dLcc_dIfp_csc(
                    self.lcc_indices, vd.F, vd.F_dcn, vd.T, self.nc.bus_data.Vnom, vd.lcc_mode, vd.lcc_pole,
                    vd.lcc_ratio, vd.lcc_tap, vd.lcc_reactance, vd.lcc_resistance,
                    vd.lcc_bridges, self.nc.Sbase, self.Vm, self.Va, self.lcc_current_columns,
                    len(self.u_vsc_ifp), self.lcc_current_derivative_rows, self.lcc_control_source,
                    self.lcc_effective_control, LccControlType.DcCurrent.idx())
                dqt: CscTuple = deriv.dLcc_dQt_csc(self.lcc_indices, self.lcc_reactive_columns, len(self.u_vsc_qt))
                dalpha: CscTuple = deriv.dLcc_dAlpha_csc(
                    self.lcc_indices, vd.T, vd.F, self.nc.bus_data.Vnom, vd.lcc_ratio,
                    vd.lcc_tap, vd.lcc_reactance, vd.lcc_bridges, self.nc.Sbase, self.Vm,
                    self.lcc_alpha, self.lcc_overlap, self.lcc_angle_control_sign)
                doverlap: CscTuple = deriv.dLcc_dOverlap_csc(
                    self.lcc_indices, vd.T, self.nc.bus_data.Vnom, vd.lcc_ratio, vd.lcc_tap,
                    vd.lcc_reactance, vd.lcc_bridges, self.nc.Sbase, self.Vm, self.lcc_alpha,
                    self.lcc_overlap, self.lcc_angle_control_sign)
                nrows: int = 4 * len(self.lcc_indices)
                remaining: int = (J_sym[1] - len(self.i_u_va) - len(self.i_u_vm)
                                  - len(self.u_vsc_ifp) - len(self.u_vsc_pt) - len(self.u_vsc_qt))
                lower_left: CscTuple = csc_stack_2d_ff([
                    csc_zeros(nrows, len(self.i_u_va)), dvm, difp,
                    csc_zeros(nrows, len(self.u_vsc_pt)), dqt, csc_zeros(nrows, remaining)
                ], n_rows=1, n_cols=6)
                lower_right: CscTuple = csc_stack_2d_ff([dalpha, doverlap], n_rows=1, n_cols=2)
                top_right: CscTuple = csc_zeros(J_sym[0], 2 * len(self.lcc_indices))
                return csc_stack_2d_ff([J_sym, top_right, lower_left, lower_right], n_rows=2, n_cols=2)
            else:
                return J_sym

    def get_x_names(self) -> List[str]:
        """
        Names matching x
        :return:
        """
        cols = [f'dVa_{i}' for i in self.i_u_va]
        cols += [f'dVm_{i}' for i in self.i_u_vm]

        cols += [f'dIfp_vsc_{i}' for i in self.u_vsc_ifp]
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
        bus_dc = self.i_k_p_dc

        rows = [f'dP_{i}' for i in self.i_k_p]
        rows += [f'dQ_{i}' for i in self.i_k_q]
        rows += [f'dloss_vsc_{i}' for i in range(self.nc.converter_data.nelm)]
        rows += [f'dImax_vsc_{i}' for i in self.k_vsc_i]
        rows += [f'ddroop_vsc_{i}' for i in self.k_vsc_pfp_droop]
        rows += [f'dpdc_vsc_{i}' for i in self.k_vsc_pdc]
        rows += [f'dvmdc_diff_{i}' for i in self.k_vsc_vmdc_diff]
        rows += [f'dI_{i}' for i in bus_dc]
        rows += [f'dloss_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]
        rows += [f'dinj_hvdc_{i}' for i in range(self.nc.hvdc_data.nelm)]

        rows += [f'dPf_{i}' for i in self.k_cbr_pf]
        rows += [f'dPt_{i}' for i in self.k_cbr_pt]
        rows += [f'dQf_{i}' for i in self.k_cbr_qf]
        rows += [f'dQt_{i}' for i in self.k_cbr_qt]

        rows.extend(f'Q_share_{source}' for source in self.sharing_sources)
        rows.extend(f'voltage_lcc_{index}' for index in self.lcc_indices)
        rows.extend(f'overlap_lcc_{index}' for index in self.lcc_indices)
        rows.extend(f'reactive_lcc_{index}' for index in self.lcc_indices)
        rows.extend(f'control_lcc_{index}' for index in self.lcc_indices)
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

        # UPFC series-shunt active and receiving-end flows (vectorized; sending-end Q is added after nodal summation)
        is_pu_upfc: CxVec = np.zeros(0, dtype=complex)
        if len(self.upfc_indices) > 0:
            vt_upfc: CxVec = self.V[self.upfc_t]
            vf_upfc: CxVec = self.V[self.upfc_f]
            vm_t_upfc: Vec = self.Vm[self.upfc_t]
            sv_mask: BoolVec = self.upfc_control_mode == 1
            is_pu_upfc = np.conj(self.upfc_s_to / (vt_upfc + 1e-20))
            p_loss_se_upfc: Vec = (self.upfc_s2 / (vm_t_upfc * vm_t_upfc + 1e-20)) * self.upfc_r
            St[self.upfc_indices] = -self.upfc_s_to * self.nc.Sbase
            Sf[self.upfc_indices] = (self.upfc_pset + p_loss_se_upfc) * self.nc.Sbase + 0.0j
            if np.any(sv_mask):
                is_sv: CxVec = self.upfc_ys[sv_mask] * (vf_upfc[sv_mask] + self.upfc_vcr[sv_mask] - vt_upfc[sv_mask])
                is_pu_upfc[sv_mask] = is_sv
                St[self.upfc_indices[sv_mask]] = -vt_upfc[sv_mask] * np.conj(is_sv) * self.nc.Sbase
                Sf[self.upfc_indices[sv_mask]] = (
                    (vf_upfc[sv_mask] + self.upfc_vcr[sv_mask]) * np.conj(is_sv)
                ).real * self.nc.Sbase + 0.0j
            else:
                pass
            It[self.upfc_indices] = -is_pu_upfc
        else:
            pass

        # VSC ----------------------------------------------------------------------------------------------------------

        Fdcp = self.nc.converter_data.F
        Fdcn = self.nc.converter_data.F_dcn
        Vdc_p_vsc = self.Vm[Fdcp] * np.cos(self.Va[Fdcp])
        Vdc_n_vsc = np.zeros(self.nc.converter_data.nelm)
        has_return = Fdcn > -1
        Vdc_n_vsc[has_return] = self.Vm[Fdcn[has_return]] * np.cos(self.Va[Fdcn[has_return]])
        Pfp_vsc_pu = self.Ifp_vsc * Vdc_p_vsc
        Pfn_vsc_pu = -self.Ifp_vsc * Vdc_n_vsc

        Pfp_vsc = Pfp_vsc_pu * self.nc.Sbase
        Pfn_vsc = Pfn_vsc_pu * self.nc.Sbase
        Vfn = np.where(Fdcn > -1, self.V[Fdcn].real, 0.0)
        Vdc_vsc = self.V[Fdcp].real - Vfn
        if self._converged:
            for row, index in enumerate(self.lcc_indices):
                data: ConverterData = self.nc.converter_data
                direction: int = data.lcc_mode[index] * data.lcc_pole[index]
                valve_current: float = -direction * self.Ifp_vsc[index]
                firing: float = self.lcc_alpha[row]
                overlap: float = self.lcc_overlap[row]
                operating_angle: float = firing if data.lcc_mode[index] > 0 else np.pi - firing - overlap
                if (valve_current < -1e-8 or data.lcc_pole[index] * Vdc_vsc[index] <= 0.0
                        or firing < 0.0 or overlap < -1e-8 or firing + overlap > np.pi + 1e-8
                        or operating_angle < data.lcc_angle_min[index] - 1e-6):
                    self.logger.add_error("LCC solution violates valve direction, polarity or angle limits",
                                          device=data.names[index], value=np.rad2deg(operating_angle))
                    self._converged = False
                else:
                    if operating_angle > data.lcc_angle_max[index] + 1e-6:
                        self.logger.add_warning("LCC angle exceeds its nominal tap-control maximum",
                                                device=data.names[index], value=np.rad2deg(operating_angle))
                    else:
                        pass
        else:
            pass
        St_vsc = make_complex(self.Pt_vsc, self.Qt_vsc) * self.nc.Sbase
        If_vsc = self.Ifp_vsc  # the positive pole current is a solver unknown now
        It_vsc = make_complex(self.Pt_vsc, self.Qt_vsc) / self.Vm[self.nc.converter_data.T]
        Uac_vsc = self.V[self.nc.converter_data.T]
        loading_vsc = np.abs(make_complex(self.Pt_vsc, self.Qt_vsc) / Uac_vsc + 1e-20) / (
                self.nc.converter_data.rates / self.nc.Sbase + 1e-20)
        losses_vsc = (self.Pt_vsc + self.Ifp_vsc * (Vdc_p_vsc - Vdc_n_vsc)) * self.nc.Sbase

        # HVDC ---------------------------------------------------------------------------------------------------------
        Sf_hvdc = make_complex(self.Pf_hvdc, self.Qf_hvdc) * self.nc.Sbase
        St_hvdc = make_complex(self.Pt_hvdc, self.Qt_hvdc) * self.nc.Sbase
        loading_hvdc = Sf_hvdc.real / (self.nc.hvdc_data.rates + 1e-20)
        losses_hvdc = Sf_hvdc + Sf_hvdc

        if len(self.u_ser_x) > 0:
            ys_ser_sol: CxVec = 1.0 / (self.ser_x_r + 1.0j * (self.x_ser + 1e-20))
            vf_ser_sol: CxVec = self.V[self.ser_x_f]
            vt_ser_sol: CxVec = self.V[self.ser_x_t]
            if_ser_sol: CxVec = (vf_ser_sol - vt_ser_sol) * ys_ser_sol
            Sf[self.u_ser_x] = vf_ser_sol * np.conj(if_ser_sol) * self.nc.Sbase
            St[self.u_ser_x] = -vt_ser_sol * np.conj(if_ser_sol) * self.nc.Sbase
            If[self.u_ser_x] = if_ser_sol
            It[self.u_ser_x] = -if_ser_sol
            losses[self.u_ser_x] = Sf[self.u_ser_x] + St[self.u_ser_x]
            loading[self.u_ser_x] = Sf[self.u_ser_x] / (self.nc.passive_branch_data.rates[self.u_ser_x] + 1e-9)
        else:
            pass
        if len(self.fixed_ser_x) > 0:
            f_fx: IntVec = self.nc.passive_branch_data.F[self.fixed_ser_x]
            t_fx: IntVec = self.nc.passive_branch_data.T[self.fixed_ser_x]
            r_fx: Vec = self.nc.passive_branch_data.R[self.fixed_ser_x]
            ys_fx: CxVec = 1.0 / (r_fx + 1.0j * (self.fixed_ser_x_val + 1e-20))
            vf_fx: CxVec = self.V[f_fx]
            vt_fx: CxVec = self.V[t_fx]
            if_fx: CxVec = (vf_fx - vt_fx) * ys_fx
            Sf[self.fixed_ser_x] = vf_fx * np.conj(if_fx) * self.nc.Sbase
            St[self.fixed_ser_x] = -vt_fx * np.conj(if_fx) * self.nc.Sbase
            If[self.fixed_ser_x] = if_fx
            It[self.fixed_ser_x] = -if_fx
            losses[self.fixed_ser_x] = Sf[self.fixed_ser_x] + St[self.fixed_ser_x]
            loading[self.fixed_ser_x] = Sf[self.fixed_ser_x] / (
                self.nc.passive_branch_data.rates[self.fixed_ser_x] + 1e-9
            )
        else:
            pass
        if len(self.ipfc_indices) > 0:
            is_ipfc_s, s_to_ipfc_s = self._compute_ipfc_flows(self.V)
            Sf[self.ipfc_indices] = self.V[self.ipfc_f] * np.conj(is_ipfc_s) * self.nc.Sbase
            St[self.ipfc_indices] = -s_to_ipfc_s * self.nc.Sbase
            If[self.ipfc_indices] = is_ipfc_s
            It[self.ipfc_indices] = -is_ipfc_s
            losses[self.ipfc_indices] = Sf[self.ipfc_indices] + St[self.ipfc_indices]
            loading[self.ipfc_indices] = Sf[self.ipfc_indices] / (
                self.nc.passive_branch_data.rates[self.ipfc_indices] + 1e-9
            )
        else:
            pass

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
            St_vsc=St_vsc)

        if len(self.upfc_indices) > 0:
            q_upfc_f_mvar: Vec = np.zeros(len(self.upfc_indices), dtype=float)
            if len(self.upfc_shunt_ctrl_idx) > 0:
                Qag: Vec = compute_asynchronous_generator_q_per_bus(
                    nbus=self.nc.bus_data.nbus,
                    V=self.V,
                    gen_bus_idx=self.nc.generator_data.bus_idx,
                    gen_active=self.nc.generator_data.active,
                    gen_types=self.nc.generator_data.tpe_int,
                    Rs=self.nc.generator_data.Rs,
                    Xs=self.nc.generator_data.Xs,
                    Xm=self.nc.generator_data.Xm,
                    Rr=self.nc.generator_data.Rr,
                    Xr=self.nc.generator_data.Xr,
                    P=self.nc.generator_data.p,
                    Snom=self.nc.generator_data.snom,
                )
                Sbus_nodal: CxVec = compute_zip_power(self.S0, self.I0, self.Y0, self.Vm) + self.nc.get_exponential_load_injections_pu(self.Vm) + 1j * Qag / self.nc.Sbase
                Sbus_nodal += 1j * self.static_droop.delta_q_bus(self.V)
                Sbus_nodal += 1j * self.shunt_droop.delta_q_bus(self.V)
                f_ctrl: IntVec = self.upfc_f[self.upfc_shunt_ctrl_idx]
                q_upfc_f_mvar[self.upfc_shunt_ctrl_idx] = (
                    Sbus_nodal[f_ctrl].imag * self.nc.Sbase - Sbus[f_ctrl].imag
                )
            else:
                pass
            if len(self.upfc_no_shunt_ctrl_idx) > 0:
                no_idx: IntVec = self.upfc_no_shunt_ctrl_idx
                f_no: IntVec = self.upfc_f[no_idx]
                q_upfc_f_mvar[no_idx] = (
                    (self.V[f_no] * np.conj(is_pu_upfc[no_idx])).imag - self.upfc_qsh_fixed[no_idx]
                ) * self.nc.Sbase
            else:
                pass
            Sf[self.upfc_indices] += 1.0j * q_upfc_f_mvar
            np.add.at(Sbus, self.upfc_f, 1.0j * q_upfc_f_mvar)
            If[self.upfc_indices] = np.conj(Sf[self.upfc_indices] / (self.V[self.upfc_f] * self.nc.Sbase + 1e-20))
            losses[self.upfc_indices] = Sf[self.upfc_indices] + St[self.upfc_indices]
            loading[self.upfc_indices] = Sf[self.upfc_indices] / (
                self.nc.passive_branch_data.rates[self.upfc_indices] + 1e-9
            )
            if self._converged:
                z_se_upfc: CxVec = self.upfc_r + 1.0j * self.nc.passive_branch_data.X[self.upfc_indices]
                v_cr_mag: Vec = np.abs(self.V[self.upfc_t] - self.V[self.upfc_f] + z_se_upfc * is_pu_upfc)
                vcr_over: BoolVec = (self.upfc_vcr_max < 9999.0) & (v_cr_mag > self.upfc_vcr_max + 1e-6)
                if np.any(vcr_over):
                    for k_over in np.where(vcr_over)[0]:
                        u_over: int = int(self.upfc_indices[k_over])
                        self.logger.add_warning(
                            "UPFC series injected voltage exceeds Vcr_max",
                            device=self.nc.passive_branch_data.names[u_over],
                            value=float(v_cr_mag[k_over]),
                            expected_value=float(self.upfc_vcr_max[k_over]),
                        )
                else:
                    pass


            else:
                pass
        else:
            pass

        m2 = self.nc.active_branch_data.tap_module.copy()
        tau2 = self.nc.active_branch_data.tap_angle.copy()
        m2[self.u_cbr_m] = self.m
        tau2[self.u_cbr_tau] = self.tau

        lcc_firing: Vec = np.full(self.nc.converter_data.nelm, np.nan)
        lcc_overlap: Vec = np.full(self.nc.converter_data.nelm, np.nan)
        lcc_extinction: Vec = np.full(self.nc.converter_data.nelm, np.nan)
        lcc_tap: Vec = np.full(self.nc.converter_data.nelm, np.nan)
        lcc_firing[self.lcc_indices] = np.rad2deg(self.lcc_alpha)
        lcc_overlap[self.lcc_indices] = np.rad2deg(self.lcc_overlap)
        lcc_extinction[self.lcc_indices] = np.rad2deg(np.pi - self.lcc_alpha - self.lcc_overlap)
        lcc_tap[self.lcc_indices] = self.nc.converter_data.lcc_tap[self.lcc_indices]

        # Preserve device-resolved FACTS power through island aggregation. A
        # voltage-controlled device owns its bus residual; fixed/clamped devices
        # use their actual state, including the SVC's voltage-dependent B law.
        facts_shunt_q: Vec | None = None
        if len(self.statcom_indices) + len(self.svc_indices) + len(self.sync_comp_indices) > 0:
            facts_shunt_q = np.full(self.nc.nshunt, np.nan, dtype=float)
            facts_nodal: CxVec = (
                compute_zip_power(self.S0, self.I0, self.Y0, self.Vm)
                + self.nc.get_exponential_load_injections_pu(self.Vm)
                + 1j * self.static_droop.delta_q_bus(self.V)
                + 1j * self.shunt_droop.delta_q_bus(self.V))
            facts_residual_q: Vec = self.Scalc.imag - facts_nodal.imag
            facts_shunt_q[self.statcom_indices] = -self.nc.Sbase * np.where(
                self.statcom_controlled, facts_residual_q[self.statcom_bus], self.statcom_q_fixed)
            facts_shunt_q[self.sync_comp_indices] = -self.nc.Sbase * np.where(
                self.sync_comp_controlled, facts_residual_q[self.sync_comp_bus], self.sync_comp_q_fixed)
            svc_recovered_q: Vec = facts_residual_q[self.svc_bus].copy()
            svc_fixed_rows: IntVec = np.flatnonzero(~self.svc_controlled)
            _, svc_fixed_q, _ = self._compute_svc_q_and_dq(self.Vm, svc_fixed_rows)
            svc_recovered_q[svc_fixed_rows] = svc_fixed_q
            facts_shunt_q[self.svc_indices] = -self.nc.Sbase * svc_recovered_q
        else:
            pass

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
            Vdc_vsc=Vdc_vsc,
            lcc_firing_angle=lcc_firing,
            lcc_overlap_angle=lcc_overlap,
            lcc_extinction_angle=lcc_extinction,
            lcc_transformer_tap=lcc_tap,
            facts_shunt_q=facts_shunt_q,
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

    def _compute_ipfc_flows(self, V: CxVec) -> tuple[CxVec, CxVec]:
        """Compute IPFC series current and receiving-end power for PowerFlow and SeriesVoltage modes."""
        p_to_ipfc: Vec = self.ipfc_pset.copy()
        s_to_m: CxVec = self.ipfc_pset + 1.0j * self.ipfc_qset
        is_m: CxVec = np.conj(s_to_m / (V[self.ipfc_t] + 1e-20))
        p_se_ipfc: Vec = (
            self.ipfc_pset + np.abs(is_m) ** 2 * self.ipfc_r
            - (V[self.ipfc_f] * np.conj(is_m)).real
        )
        slave_mask: BoolVec = (~self.ipfc_is_master) & (self.ipfc_master_pos >= 0) & (self.ipfc_control_mode == 0)
        if np.any(slave_mask):
            m_pos: IntVec = self.ipfc_master_pos[slave_mask]
            s_slave: CxVec = p_to_ipfc[slave_mask] + 1.0j * self.ipfc_qset[slave_mask]
            is_s: CxVec = np.conj(s_slave / (V[self.ipfc_t[slave_mask]] + 1e-20))
            p_to_ipfc[slave_mask] = (
                (V[self.ipfc_f[slave_mask]] * np.conj(is_s)).real
                - np.abs(is_s) ** 2 * self.ipfc_r[slave_mask]
                - p_se_ipfc[m_pos]
            )
        else:
            pass
        s_to_ipfc: CxVec = p_to_ipfc + 1.0j * self.ipfc_qset
        is_ipfc: CxVec = np.conj(s_to_ipfc / (V[self.ipfc_t] + 1e-20))

        sv_mask: BoolVec = self.ipfc_control_mode == 1
        if np.any(sv_mask):
            ys_sv: CxVec = 1.0 / (self.ipfc_r[sv_mask] + 1.0j * self.ipfc_x[sv_mask] + 1e-20)
            is_sv: CxVec = (V[self.ipfc_f[sv_mask]] + self.ipfc_vcr[sv_mask] - V[self.ipfc_t[sv_mask]]) * ys_sv
            is_ipfc[sv_mask] = is_sv
            s_to_ipfc[sv_mask] = V[self.ipfc_t[sv_mask]] * np.conj(is_sv)
        else:
            pass
        return is_ipfc, s_to_ipfc

    def _compute_svc_q_and_dq(self, Vm: Vec, mask: BoolVec) -> tuple[IntVec, Vec, Vec]:
        """Compute SVC reactive injection Q and dQ/dVm for fixed-B and Q-V droop SVCs."""
        buses: IntVec = self.svc_bus[mask]
        vm_b: Vec = Vm[buses]
        b_fixed: Vec = self.svc_b_fixed[mask]
        q_out: Vec = b_fixed * (vm_b ** 2)
        dq_out: Vec = 2.0 * b_fixed * vm_b

        droop_sub: BoolVec = self.svc_droop_active[mask]
        if np.any(droop_sub):
            vm_d: Vec = vm_b[droop_sub]
            vm_d_sq: Vec = vm_d ** 2
            droop_d: Vec = self.svc_droop[mask][droop_sub]
            vset_d: Vec = self.svc_vset[mask][droop_sub]
            bmin_d: Vec = self.svc_bmin[mask][droop_sub]
            bmax_d: Vec = self.svc_bmax[mask][droop_sub]
            q_raw: Vec = (vset_d - vm_d) / droop_d
            q_min: Vec = bmin_d * vm_d_sq
            q_max: Vec = bmax_d * vm_d_sq
            q_clamped: Vec = np.clip(q_raw, q_min, q_max)
            dq_d: Vec = -1.0 / droop_d
            low_hit: BoolVec = q_raw < q_min
            high_hit: BoolVec = q_raw > q_max
            dq_d[low_hit] = 2.0 * bmin_d[low_hit] * vm_d[low_hit]
            dq_d[high_hit] = 2.0 * bmax_d[high_hit] * vm_d[high_hit]
            q_out[droop_sub] = q_clamped
            dq_out[droop_sub] = dq_d
        else:
            pass
        return buses, q_out, dq_out
