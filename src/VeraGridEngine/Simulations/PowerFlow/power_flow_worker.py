# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import numpy as np
from typing import Union, Dict, Tuple, List, TYPE_CHECKING

import VeraGridEngine.Simulations.PowerFlow as pflw
from VeraGridEngine.enumerations import SolverType, GeneratorControlMode, BusMode, GeneratorType, ShuntControlMode
from VeraGridEngine.basic_structures import Logger, ConvergenceReport
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_basic_formulation import PfBasicFormulation
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import PfAcDcWithNegativePoles
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.newton_raphson_fx import newton_raphson_fx
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (
    compute_asynchronous_generator_q,
    split_bus_quantity,
    split_reactive_power_between_voltage_controllers,
    split_slack_bus_quantity_between_generators_and_batteries
)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.powell_fx import powell_fx
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.levenberg_marquadt_fx import levenberg_marquardt_fx
from VeraGridEngine.Topology.simulation_indices import SimulationIndices
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.discrete_controls import compute_slack_distribution
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.static_generator_droop import StaticGeneratorDroop
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.shunt_droop import ShuntDroop
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import build_remote_voltage_sharing
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.types import BRANCH_TYPES, INJECTION_DEVICE_TYPES
from VeraGridEngine.basic_structures import CxVec, Vec

if TYPE_CHECKING:  # Only imports the below statements during type checking
    from VeraGridEngine.Compilers.circuit_to_data import VALID_OPF_RESULTS
    from VeraGridEngine.DataStructures.investments_modifiers import InvestmentsModifiers


def _get_generator_q_for_split(nc: NumericalCircuit, V: CxVec) -> Vec:
    """
    Return generator Q setpoints for result splitting, including voltage-dependent asynchronous machines.
    """
    q0_gen = nc.generator_data.q.copy()
    q_async = compute_asynchronous_generator_q(V=V,
                                               gen_bus_idx=nc.generator_data.bus_idx,
                                               gen_active=nc.generator_data.active,
                                               gen_types=nc.generator_data.tpe_int,
                                               Rs=nc.generator_data.Rs,
                                               Xs=nc.generator_data.Xs,
                                               Xm=nc.generator_data.Xm,
                                               Rr=nc.generator_data.Rr,
                                               Xr=nc.generator_data.Xr,
                                               P=nc.generator_data.p,
                                               Snom=nc.generator_data.snom)

    for gen_idx in range(nc.generator_data.nelm):
        if (nc.generator_data.active[gen_idx]
                and nc.generator_data.tpe_int[gen_idx] == GeneratorType.Asynchronous.idx()):
            q0_gen[gen_idx] = q_async[gen_idx]

    return q0_gen


def _split_controller_reactive_power(nc: NumericalCircuit, results: PowerFlowResults, qfixed_bus: Vec,
                                     q0_gen: Vec, vm_abs: Vec, slack_bus_mask: np.ndarray,
                                     enforce_q_limits: bool) -> None:
    """Share the solved free bus Q between all voltage controllers and report each device's part.

    A shunt in continuous voltage control turns its bus into a PV bus exactly like a generator does, so it takes
    part in the split with its susceptance range evaluated at the solved voltage. Its initial susceptance is already
    part of ``qfixed_bus`` through ``b_fixed``, so its share is added to the susceptance Q already stored in
    ``results.shunt_q``. Shunts on reference buses are left out: the reference residual is assigned afterwards by
    the slack split.

    :param nc: Numerical circuit of the solved power flow.
    :param results: Power flow results; ``gen_q``, ``battery_q`` and ``shunt_q`` are updated.
    :param qfixed_bus: Fixed (non-controller) reactive power per bus in MVAr.
    :param q0_gen: Generator reactive power set points used by non-controlling generators in MVAr.
    :param vm_abs: Solved voltage magnitudes.
    :param slack_bus_mask: True for reference buses.
    :param enforce_q_limits: Whether the allocation respects the controller limits.
    :return: None.
    """
    # Select the shunts that control voltage like a generator does (FACTS shunts keep their solved Q,
    # already counted as fixed). For a continuous shunt qmin = -Bmax and
    # qmax = -Bmin, so its injected-Q range at the solved voltage is [-qmax, -qmin] * Vm^2.
    shunt_indices: np.ndarray = np.flatnonzero(
        nc.shunt_data.active
        & (nc.shunt_data.control_mode_int == ShuntControlMode.Continuous.idx())
        & ~(nc.shunt_data.is_statcom | nc.shunt_data.is_svc | nc.shunt_data.is_synchronous_compensator)
        & ~slack_bus_mask[nc.shunt_data.bus_idx])
    shunt_bus: np.ndarray = nc.shunt_data.bus_idx[shunt_indices]
    shunt_vm2: Vec = vm_abs[shunt_bus] ** 2

    shunt_q_injected: Vec
    results.gen_q, results.battery_q, shunt_q_injected = split_reactive_power_between_voltage_controllers(
        Qbus=results.Sbus.imag,
        Qfixed_bus=qfixed_bus,
        gen_bus_idx=nc.generator_data.bus_idx,
        Qmin_gen=nc.generator_data.qmin,
        Qmax_gen=nc.generator_data.qmax,
        gen_status=nc.generator_data.active,
        control_mode_int_gen=nc.generator_data.control_mode_int,
        Q0_gen=q0_gen,
        Vset_gen=nc.generator_data.v,
        k_droop_gen=nc.generator_data.k_droop,
        dead_band_gen=nc.generator_data.dead_band,
        batt_bus_idx=nc.battery_data.bus_idx,
        Qmin_batt=nc.battery_data.qmin,
        Qmax_batt=nc.battery_data.qmax,
        batt_status=nc.battery_data.active,
        control_mode_int_batt=nc.battery_data.control_mode_int,
        Q0_batt=nc.battery_data.q,
        shunt_bus_idx=shunt_bus,
        Qmin_sh=-nc.shunt_data.qmax[shunt_indices] * shunt_vm2,
        Qmax_sh=-nc.shunt_data.qmin[shunt_indices] * shunt_vm2,
        shunt_status=np.ones(len(shunt_indices), dtype=bool),
        Vset_sh=nc.shunt_data.vset[shunt_indices],
        v_ctrl_val_gen=GeneratorControlMode.V.idx(),
        qv_droop_val_gen=GeneratorControlMode.QVDroop.idx(),
        Vm=vm_abs,
        enforce_q_limits=enforce_q_limits,
        atol=1e-12,
    )
    # shunt_q uses the consumption convention, so the injected share is subtracted.
    results.shunt_q[shunt_indices] -= shunt_q_injected


def voltage_guess_is_usable(V: CxVec) -> bool:
    """
    Check whether a voltage guess can safely seed nonlinear sparse solvers.

    :param V: Voltage vector.
    :return: True if the voltage vector is finite and numerically bounded.
    """

    usable: bool = bool(np.all(np.isfinite(V)) and np.all(np.abs(V) < 1.0e6))

    return usable


def __solve_island_complete_support(nc: NumericalCircuit,
                                    indices: SimulationIndices,
                                    options: PowerFlowOptions,
                                    V0: CxVec,
                                    S0: CxVec,
                                    logger=Logger()) -> Tuple[NumericPowerFlowResults, ConvergenceReport]:
    """
    Run a power flow simulation using the selected method (no outer loop controls).
    This routine supports all controls, VSC's and Hvdc links
    Does not require grids to be split by HvdcLines
    :param nc: SnapshotData circuit, this ensures on-demand admittances computation
    :param indices: SimulationIndices
    :param options: PowerFlow options
    :param V0: Array of initial voltages
    :param S0: Array of power Injections
    :param logger: Logger
    :return: NumericPowerFlowResults
    """

    logger.add_info('Using the complete support power flow method')

    report = ConvergenceReport()
    if options.retry_with_other_methods:
        solver_list = [SolverType.NR,
                       SolverType.PowellDogLeg,
                       SolverType.LM]

        if options.solver_type in solver_list:
            solver_list.remove(options.solver_type)

        solvers = [options.solver_type] + solver_list
    else:
        # No retry selected
        solvers = [options.solver_type]

    # set worked = false to enter the loop
    solver_idx = 0

    # set the initial value
    Qmax, Qmin = nc.get_reactive_power_limits()
    I0 = nc.get_current_injections_pu()
    Y0 = nc.get_admittance_injections_pu()

    if len(indices.vd) == 0 or len(indices.no_slack) == 0:
        solution = NumericPowerFlowResults(V=np.zeros(len(S0), dtype=complex),
                                           Scalc=S0,
                                           m=nc.active_branch_data.tap_module,
                                           tau=nc.active_branch_data.tap_angle,
                                           Sf=np.zeros(nc.nbr, dtype=complex),
                                           St=np.zeros(nc.nbr, dtype=complex),
                                           If=np.zeros(nc.nbr, dtype=complex),
                                           It=np.zeros(nc.nbr, dtype=complex),
                                           loading=np.zeros(nc.nbr, dtype=complex),
                                           losses=np.zeros(nc.nbr, dtype=complex),
                                           Pfp_vsc=np.zeros(nc.nconv, dtype=float),
                                           Pfn_vsc=np.zeros(nc.nconv, dtype=float),
                                           St_vsc=np.zeros(nc.nconv, dtype=complex),
                                           If_vsc=np.zeros(nc.nconv, dtype=float),
                                           It_vsc=np.zeros(nc.nconv, dtype=complex),
                                           losses_vsc=np.zeros(nc.nconv, dtype=float),
                                           loading_vsc=np.zeros(nc.nconv, dtype=float),
                                           Sf_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                           St_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                           losses_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                           loading_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                           converged=False,
                                           norm_f=1e200,
                                           iterations=0,
                                           elapsed=0)

        # method, converged: bool, error: float, elapsed: float, iterations: int
        report.add(method=SolverType.NoSolver, converged=False, error=1e200, elapsed=0.0, iterations=0)
        logger.add_error('Not solving power flow because the island has no slack or no non-slack bus')
        return solution, report

    else:
        if voltage_guess_is_usable(V=V0):
            V0 = V0
        else:
            logger.add_warning("Ignoring unusable power flow voltage guess")
            V0 = nc.bus_data.Vbus

        final_solution = NumericPowerFlowResults(V=V0,
                                                 converged=False,
                                                 norm_f=1e200,
                                                 Scalc=S0,
                                                 m=nc.active_branch_data.tap_module,
                                                 tau=nc.active_branch_data.tap_angle,
                                                 Sf=np.zeros(nc.nbr, dtype=complex),
                                                 St=np.zeros(nc.nbr, dtype=complex),
                                                 If=np.zeros(nc.nbr, dtype=complex),
                                                 It=np.zeros(nc.nbr, dtype=complex),
                                                 loading=np.zeros(nc.nbr, dtype=complex),
                                                 losses=np.zeros(nc.nbr, dtype=complex),
                                                 Pfp_vsc=np.zeros(nc.nconv, dtype=float),
                                                 Pfn_vsc=np.zeros(nc.nconv, dtype=float),
                                                 St_vsc=np.zeros(nc.nconv, dtype=complex),
                                                 If_vsc=np.zeros(nc.nconv, dtype=float),
                                                 It_vsc=np.zeros(nc.nconv, dtype=complex),
                                                 losses_vsc=np.zeros(nc.nconv, dtype=float),
                                                 loading_vsc=np.zeros(nc.nconv, dtype=float),
                                                 Sf_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                                 St_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                                 losses_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                                 loading_hvdc=np.zeros(nc.nhvdc, dtype=complex),
                                                 iterations=0,
                                                 elapsed=0)

        while solver_idx < len(solvers) and not final_solution.converged:
            # get the solver
            solver_type = solvers[solver_idx]

            if solver_type == SolverType.LM:

                problem = PfAcDcWithNegativePoles(V0=final_solution.V,
                                                  S0=S0,
                                                  I0=I0,
                                                  Y0=-Y0,
                                                  Qmin=Qmin,
                                                  Qmax=Qmax,
                                                  nc=nc,
                                                  options=options,
                                                  logger=logger)

                solution = levenberg_marquardt_fx(problem=problem,
                                                  tol=options.tolerance,
                                                  max_iter=options.max_iter,
                                                  verbose=options.verbose,
                                                  logger=logger)

            elif solver_type == SolverType.NR:

                problem = PfAcDcWithNegativePoles(V0=final_solution.V,
                                                  S0=S0,
                                                  I0=I0,
                                                  Y0=-Y0,
                                                  Qmin=Qmin,
                                                  Qmax=Qmax,
                                                  nc=nc,
                                                  options=options,
                                                  logger=logger)

                solution = newton_raphson_fx(problem=problem,
                                             tol=options.tolerance,
                                             max_iter=options.max_iter,
                                             trust=options.trust_radius,
                                             verbose=options.verbose,
                                             logger=logger)

            elif solver_type == SolverType.PowellDogLeg:

                problem = PfAcDcWithNegativePoles(V0=final_solution.V,
                                                  S0=S0,
                                                  I0=I0,
                                                  Y0=-Y0,
                                                  Qmin=Qmin,
                                                  Qmax=Qmax,
                                                  nc=nc,
                                                  options=options,
                                                  logger=logger)

                solution = powell_fx(problem=problem,
                                     tol=options.tolerance,
                                     max_iter=options.max_iter,
                                     trust=options.trust_radius,
                                     verbose=options.verbose,
                                     logger=logger)

            elif solver_type == SolverType.Linear:

                indices = nc.get_simulation_indices(Sbus=S0)
                lin_adm = nc.get_linear_admittance_matrices(indices=indices)

                # The HVDC devices have to enter as bus injections externally
                s_hvdc, losses_hvdc, pf_hvdc, pt_hvdc, load_hvdc, n_free_hvdc = nc.hvdc_data.get_power(
                    Sbase=nc.Sbase,
                    theta=np.zeros(nc.nbus)
                )

                solution = pflw.acdc_lin_pf(
                    nc=nc,
                    Bbus=lin_adm.Bbus,
                    Bf=lin_adm.Bf,
                    Gbus=lin_adm.Gbus,
                    Gf=lin_adm.Gf,
                    ac=indices.ac,
                    dc=indices.dc,
                    vd=indices.vd,
                    pv=indices.pv,
                    S0=S0 + s_hvdc,
                    I0=I0,
                    Y0=Y0,
                    V0=V0,
                    tau=nc.active_branch_data.tap_angle
                )

            else:
                # for any other method, raise exception
                logger.add_error('Solver not supported in power flow mode', value=solver_type.value)
                problem = PfAcDcWithNegativePoles(V0=final_solution.V,
                                                  S0=S0,
                                                  I0=I0,
                                                  Y0=-Y0,
                                                  Qmin=Qmin,
                                                  Qmax=Qmax,
                                                  nc=nc,
                                                  options=options,
                                                  logger=logger)

                solution = newton_raphson_fx(problem=problem,
                                             tol=options.tolerance,
                                             max_iter=options.max_iter,
                                             trust=options.trust_radius,
                                             verbose=options.verbose,
                                             logger=logger)

            # record the solution type
            solution.method = solver_type
            if np.isfinite(solution.norm_f) and solution.norm_f <= options.tolerance:
                solution.converged = True
            else:
                pass

            solution_is_usable: bool = bool(np.isfinite(solution.norm_f)
                                            and np.all(np.isfinite(solution.V))
                                            and np.all(np.abs(solution.V) < 1.0e6))

            # record the method used, if it improved the solution
            if solution_is_usable and abs(solution.norm_f) < abs(final_solution.norm_f):
                report.add(method=solver_type,
                           converged=solution.converged,
                           error=solution.norm_f,
                           elapsed=solution.elapsed,
                           iterations=solution.iterations)

                if solution.method in [SolverType.Linear, SolverType.LACPF]:
                    # if the method is linear, we do not check the solution quality
                    final_solution = solution
                else:
                    # if the method is supposed to be exact, we check the solution quality
                    if abs(solution.norm_f) < 0.1:
                        final_solution = solution
                    else:
                        logger.add_info('Tried solution is garbage',
                                        solver_type.value,
                                        value="{:.4e}".format(solution.norm_f),
                                        expected_value=0.1)
            else:
                logger.add_info('Tried solver but it did not improve the solution',
                                solver_type.value,
                                value="{:.4e}".format(solution.norm_f),
                                expected_value=final_solution.norm_f)

            # next solver
            solver_idx += 1

        if not final_solution.converged:
            logger.add_error('Did not converge, even after retry!',
                             device='Error',
                             value="{:.4e}".format(final_solution.norm_f),
                             expected_value=f"<{options.tolerance}")

        if final_solution.tap_module is None:
            final_solution.tap_module = nc.active_branch_data.tap_module

        if final_solution.tap_angle is None:
            final_solution.tap_angle = nc.active_branch_data.tap_angle

        return final_solution, report


def __solve_island_limited_support(island: NumericalCircuit,
                                   indices: SimulationIndices,
                                   options: PowerFlowOptions,
                                   V0: CxVec,
                                   S_base: CxVec,
                                   Shvdc: Vec,
                                   logger=Logger()) -> Tuple[NumericPowerFlowResults, ConvergenceReport]:
    """
    Run a power flow simulation using the selected method (no outer loop controls).
    This routine supports delete voltage controls,and Hvdc links through external injections (Shvdc)
    Also requires grids to be split by HvdcLines
    :param island: SnapshotData circuit, this ensures on-demand admittances computation
    :param indices: SimulationIndices
    :param options: PowerFlow options
    :param V0: Array of initial voltages
    :param S_base: Array of power Injections
    :param Shvdc: Array of power injections due t the HVDC lines (only used in some algorithms)
    :param logger: Logger
    :return: NumericPowerFlowResults 
    """

    logger.add_info('Using the limited support power flow method')

    report = ConvergenceReport()
    if options.retry_with_other_methods:
        solver_list = [SolverType.NR,
                       SolverType.PowellDogLeg,
                       SolverType.HELM,
                       SolverType.IWAMOTO,
                       SolverType.LM,
                       SolverType.LACPF]

        if options.solver_type in solver_list:
            solver_list.remove(options.solver_type)

        solvers = [options.solver_type] + solver_list
    else:
        # No retry selected
        solvers = [options.solver_type]

    # set worked = false to enter the loop
    solver_idx = 0

    # set the initial value
    Qmax, Qmin = island.get_reactive_power_limits()
    I0 = island.get_current_injections_pu()
    Y0 = island.get_admittance_injections_pu()

    Sbase_plus_hvdc: CxVec = S_base + Shvdc

    if len(indices.vd) == 0 or len(indices.no_slack) == 0:
        solution = NumericPowerFlowResults(V=np.zeros(len(S_base), dtype=complex),
                                           Scalc=Sbase_plus_hvdc,
                                           m=island.active_branch_data.tap_module,
                                           tau=island.active_branch_data.tap_angle,
                                           Sf=np.zeros(island.nbr, dtype=complex),
                                           St=np.zeros(island.nbr, dtype=complex),
                                           If=np.zeros(island.nbr, dtype=complex),
                                           It=np.zeros(island.nbr, dtype=complex),
                                           loading=np.zeros(island.nbr, dtype=complex),
                                           losses=np.zeros(island.nbr, dtype=complex),
                                           Pfp_vsc=np.zeros(island.nconv, dtype=float),
                                           Pfn_vsc=np.zeros(island.nconv, dtype=float),
                                           St_vsc=np.zeros(island.nconv, dtype=complex),
                                           If_vsc=np.zeros(island.nconv, dtype=float),
                                           It_vsc=np.zeros(island.nconv, dtype=complex),
                                           losses_vsc=np.zeros(island.nconv, dtype=float),
                                           loading_vsc=np.zeros(island.nconv, dtype=float),
                                           Sf_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                           St_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                           losses_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                           loading_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                           converged=False,
                                           norm_f=1e200,
                                           iterations=0,
                                           elapsed=0)

        # method, converged: bool, error: float, elapsed: float, iterations: int
        report.add(method=SolverType.NoSolver, converged=False, error=1e200, elapsed=0.0, iterations=0)
        logger.add_error('Not solving power flow because the island has no slack or no non-slack bus')
        return solution, report

    else:
        if voltage_guess_is_usable(V=V0):
            V0 = V0
        else:
            logger.add_warning("Ignoring unusable power flow voltage guess")
            V0 = island.bus_data.Vbus

        adm = island.get_admittance_matrices()

        final_solution = NumericPowerFlowResults(V=V0,
                                                 converged=False,
                                                 norm_f=1e200,
                                                 Scalc=Sbase_plus_hvdc,
                                                 m=island.active_branch_data.tap_module,
                                                 tau=island.active_branch_data.tap_angle,
                                                 Sf=np.zeros(island.nbr, dtype=complex),
                                                 St=np.zeros(island.nbr, dtype=complex),
                                                 If=np.zeros(island.nbr, dtype=complex),
                                                 It=np.zeros(island.nbr, dtype=complex),
                                                 loading=np.zeros(island.nbr, dtype=complex),
                                                 losses=np.zeros(island.nbr, dtype=complex),
                                                 Pfp_vsc=np.zeros(island.nconv, dtype=float),
                                                 Pfn_vsc=np.zeros(island.nconv, dtype=float),
                                                 St_vsc=np.zeros(island.nconv, dtype=complex),
                                                 If_vsc=np.zeros(island.nconv, dtype=float),
                                                 It_vsc=np.zeros(island.nconv, dtype=complex),
                                                 losses_vsc=np.zeros(island.nconv, dtype=float),
                                                 loading_vsc=np.zeros(island.nconv, dtype=float),
                                                 Sf_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 St_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 losses_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 loading_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 iterations=0,
                                                 elapsed=0)

        while solver_idx < len(solvers) and not final_solution.converged:
            # get the solver
            solver_type = solvers[solver_idx]

            # type HELM
            if solver_type == SolverType.HELM:
                adms = island.get_series_admittance_matrices()

                solution = pflw.helm_dpr(
                    nc=island,
                    Ybus=adm.Ybus,
                    Yf=adm.Yf,
                    Yt=adm.Yt,
                    Yshunt_bus=adm.Yshunt_bus,
                    Yseries=adms.Yseries,
                    V0=V0,
                    S0=Sbase_plus_hvdc,
                    Ysh0=adms.Yshunt,
                    pq=indices.pq,
                    pv=indices.pv,
                    vd=indices.vd,
                    pqv=indices.pqv,
                    p=indices.p,
                    no_slack=indices.no_slack,
                    tolerance=options.tolerance,
                    max_coefficients=options.max_iter,
                    use_pade=False,
                    use_classical_germ=not options.use_stored_guess,
                    control_q=options.control_Q,
                    Qmin=Qmin,
                    Qmax=Qmax,
                    control_discrete_shunts=np.any(
                        island.shunt_data.control_mode_int == ShuntControlMode.Discrete.idx()
                    ),
                    control_qv_droop=np.any(
                        island.generator_data.control_mode_int == GeneratorControlMode.QVDroop.idx()
                    ),
                    distributed_slack=options.distributed_slack,
                    bus_installed_power=island.bus_data.installed_power,
                    controls_tol=options.controls_start_tolerance,
                    verbose=options.verbose,
                    logger=logger
                )

            # type DC
            elif solver_type == SolverType.Linear:

                lin_adm = island.get_linear_admittance_matrices(indices=indices)
                Bpqpv = lin_adm.get_Bred(pqpv=indices.no_slack)
                Bref = lin_adm.get_Bslack(pqpv=indices.no_slack, vd=indices.vd)

                solution = pflw.linear_pf(nc=island,
                                          Ybus=adm.Ybus,
                                          Bpqpv=Bpqpv,
                                          Bref=Bref,
                                          Bf=lin_adm.Bf,
                                          S0=Sbase_plus_hvdc,
                                          I0=I0,
                                          Y0=Y0,
                                          V0=V0,
                                          tau=island.active_branch_data.tap_angle,
                                          vd=indices.vd,
                                          no_slack=indices.no_slack,
                                          pq=indices.pq,
                                          pv=indices.pv)

                if options.distributed_slack:
                    slack_imbalance_pu: CxVec = (solution.Scalc / island.Sbase) - Sbase_plus_hvdc
                    ok, delta = compute_slack_distribution(Scalc=slack_imbalance_pu,
                                                           vd=indices.vd,
                                                           bus_installed_power=island.bus_data.installed_power)
                    if ok:
                        solution = pflw.linear_pf(nc=island,
                                                  Ybus=adm.Ybus,
                                                  Bpqpv=Bpqpv,
                                                  Bref=Bref,
                                                  Bf=lin_adm.Bf,
                                                  S0=Sbase_plus_hvdc + delta,
                                                  I0=I0,
                                                  Y0=Y0,
                                                  V0=V0,
                                                  tau=island.active_branch_data.tap_angle,
                                                  vd=indices.vd,
                                                  no_slack=indices.no_slack,
                                                  pq=indices.pq,
                                                  pv=indices.pv)

                if solver_idx > 0:
                    # if we get to this solver, the converged tag should not tell me it worked
                    solution.converged = solution.norm_f <= options.tolerance

            # LAC PF
            elif solver_type == SolverType.LACPF:
                adms = island.get_series_admittance_matrices()
                solution = pflw.lacpf(nc=island,
                                      Ybus=adm.Ybus,
                                      Yf=adm.Yf,
                                      Yt=adm.Yt,
                                      Yshunt_bus=adm.Yshunt_bus,
                                      Ys=adms.Yseries,
                                      S0=Sbase_plus_hvdc,
                                      V0=V0,
                                      pq=indices.pq,
                                      pv=indices.pv,
                                      vd=indices.vd,
                                      logger=logger)
                if options.distributed_slack:
                    slack_imbalance_pu: CxVec = -(solution.Scalc / island.Sbase) - Sbase_plus_hvdc
                    ok, delta = compute_slack_distribution(Scalc=slack_imbalance_pu,
                                                           vd=indices.vd,
                                                           bus_installed_power=island.bus_data.installed_power)
                    if ok:
                        solution = pflw.lacpf(nc=island,
                                              Ybus=adm.Ybus,
                                              Yf=adm.Yf,
                                              Yt=adm.Yt,
                                              Ys=adms.Yseries,
                                              Yshunt_bus=adm.Yshunt_bus,
                                              S0=Sbase_plus_hvdc + delta,
                                              V0=V0,
                                              pq=indices.pq,
                                              pv=indices.pv,
                                              vd=indices.vd,
                                              logger=logger)
                if solver_idx > 0:
                    # if we get to this solver, the converged tag should not tell me it worked
                    solution.converged = solution.norm_f <= options.tolerance

            # Gauss-Seidel
            elif solver_type == SolverType.GAUSS:
                solution = pflw.gausspf(nc=island,
                                        Ybus=adm.Ybus,
                                        Yf=adm.Yf,
                                        Yt=adm.Yt,
                                        Yshunt_bus=adm.Yshunt_bus,
                                        S0=Sbase_plus_hvdc,
                                        I0=I0,
                                        Y0=Y0,
                                        V0=V0,
                                        pv=indices.pv,
                                        pq=indices.pq,
                                        p=indices.p,
                                        pqv=indices.pqv,
                                        vd=indices.vd,
                                        bus_installed_power=island.bus_data.installed_power,
                                        Qmin=Qmin,
                                        Qmax=Qmax,
                                        tol=options.tolerance,
                                        max_it=options.max_iter,
                                        control_q=options.control_Q,
                                        distribute_slack=options.distributed_slack,
                                        verbose=options.verbose,
                                        logger=logger)

            # Levenberg-Marquardt
            elif solver_type == SolverType.LM:
                problem = PfBasicFormulation(V0=final_solution.V,
                                             S0=Sbase_plus_hvdc,
                                             I0=I0,
                                             Y0=Y0,
                                             Qmin=Qmin,
                                             Qmax=Qmax,
                                             nc=island,
                                             options=options)

                solution = levenberg_marquardt_fx(problem=problem,
                                                  tol=options.tolerance,
                                                  max_iter=options.max_iter,
                                                  verbose=options.verbose,
                                                  logger=logger)

            # Fast decoupled
            elif solver_type == SolverType.FASTDECOUPLED:
                fd_adm = island.get_fast_decoupled_amittances()

                solution = pflw.FDPF(nc=island,
                                     Vbus=V0,
                                     S0=Sbase_plus_hvdc,
                                     I0=I0,
                                     Y0=Y0,
                                     Ybus=adm.Ybus,
                                     Yf=adm.Yf,
                                     Yt=adm.Yt,
                                     Yshunt_bus=adm.Yshunt_bus,
                                     B1=fd_adm.B1,
                                     B2=fd_adm.B2,
                                     pv_=indices.pv,
                                     pq_=indices.pq,
                                     pqv_=indices.pqv,
                                     p_=indices.p,
                                     vd_=indices.vd,
                                     Qmin=Qmin,
                                     Qmax=Qmax,
                                     bus_installed_power=island.bus_data.installed_power,
                                     tol=options.tolerance,
                                     max_it=options.max_iter,
                                     control_q=options.control_Q,
                                     distribute_slack=options.distributed_slack)

            # Newton-Raphson (full, but non-generalized)
            elif solver_type == SolverType.NR:
                problem = PfBasicFormulation(V0=final_solution.V,
                                             S0=Sbase_plus_hvdc,
                                             I0=I0,
                                             Y0=Y0,
                                             Qmin=Qmin,
                                             Qmax=Qmax,
                                             nc=island,
                                             options=options)

                solution = newton_raphson_fx(problem=problem,
                                             tol=options.tolerance,
                                             max_iter=options.max_iter,
                                             trust=options.trust_radius,
                                             verbose=options.verbose,
                                             logger=logger)

            # Powell's Dog Leg (full)
            elif solver_type == SolverType.PowellDogLeg:
                problem = PfBasicFormulation(V0=final_solution.V,
                                             S0=S_base,
                                             I0=I0,
                                             Y0=Y0,
                                             Qmin=Qmin,
                                             Qmax=Qmax,
                                             nc=island,
                                             options=options)

                solution = powell_fx(problem=problem,
                                     tol=options.tolerance,
                                     max_iter=options.max_iter,
                                     trust=options.trust_radius,
                                     verbose=options.verbose,
                                     logger=logger)

            # Newton-Raphson-Iwamoto
            elif solver_type == SolverType.IWAMOTO:
                solution = pflw.IwamotoNR(nc=island,
                                          Ybus=adm.Ybus,
                                          Yf=adm.Yf,
                                          Yt=adm.Yt,
                                          Yshunt_bus=adm.Yshunt_bus,
                                          S0=Sbase_plus_hvdc,
                                          V0=final_solution.V,
                                          I0=I0,
                                          Y0=Y0,
                                          pv_=indices.pv,
                                          pq_=indices.pq,
                                          pqv_=indices.pqv,
                                          p_=indices.p,
                                          vd_=indices.vd,
                                          Qmin=Qmin,
                                          Qmax=Qmax,
                                          tol=options.tolerance,
                                          max_it=options.max_iter,
                                          control_q=options.control_Q,
                                          robust=True,
                                          logger=logger)

            else:
                # for any other method, raise exception
                raise Exception(solver_type.value + ' Not supported in power flow mode')

            # record the solution type
            solution.method = solver_type
            if np.isfinite(solution.norm_f) and solution.norm_f <= options.tolerance:
                solution.converged = True
            else:
                pass

            solution_is_usable: bool = bool(np.isfinite(solution.norm_f)
                                            and np.all(np.isfinite(solution.V))
                                            and np.all(np.abs(solution.V) < 1.0e6))

            # record the method used, if it improved the solution
            if solution_is_usable and abs(solution.norm_f) < abs(final_solution.norm_f):
                report.add(method=solver_type,
                           converged=solution.converged,
                           error=solution.norm_f,
                           elapsed=solution.elapsed,
                           iterations=solution.iterations)

                if solution.method in [SolverType.Linear, SolverType.LACPF]:
                    # if the method is linear, we do not check the solution quality
                    final_solution = solution
                else:
                    # if the method is supposed to be exact, we check the solution quality
                    if abs(solution.norm_f) < 0.1 or (options.retry_with_other_methods == False):
                        final_solution = solution
                    else:
                        logger.add_info('Tried solution is garbage',
                                        solver_type.value,
                                        value="{:.4e}".format(solution.norm_f),
                                        expected_value=0.1)
            else:
                logger.add_info('Tried solver but it did not improve the solution',
                                solver_type.value,
                                value="{:.4e}".format(solution.norm_f),
                                expected_value=final_solution.norm_f)

            # next solver
            solver_idx += 1

        if not final_solution.converged:
            logger.add_error('Did not converge, even after retry!',
                             device='Error',
                             value="{:.4e}".format(final_solution.norm_f),
                             expected_value=f"<{options.tolerance}")

        if final_solution.tap_module is None:
            final_solution.tap_module = island.active_branch_data.tap_module

        if final_solution.tap_angle is None:
            final_solution.tap_angle = island.active_branch_data.tap_angle

        return final_solution, report


def __multi_island_pf_nc_complete_support(nc: NumericalCircuit,
                                          options: PowerFlowOptions,
                                          logger: Logger | None = None,
                                          V_guess: Union[CxVec, None] = None,
                                          Sbus_input: Union[CxVec, None] = None) -> PowerFlowResults:
    """
    Multiple islands power flow (this is the most generic power flow function)

    multi_island_pf
      |-> multi_island_pf_nc
                |-> split_into_islands
                        |-> for each island:
                                |-> __solve_island_complete_support
                                        |-> solve

    :param nc: SnapshotData instance
    :param options: PowerFlowOptions instance
    :param logger: logger
    :param V_guess: voltage guess
    :param Sbus_input: Use this power injections if provided
    :return: PowerFlowResults instance
    """
    if logger is None:
        logger = Logger()

    # declare results
    results = PowerFlowResults(
        n=nc.nbus,
        m=nc.nbr,
        n_hvdc=nc.nhvdc,
        n_vsc=nc.nconv,
        n_gen=nc.ngen,
        n_batt=nc.nbatt,
        n_sh=nc.nshunt,
        bus_names=nc.bus_data.names,
        branch_names=nc.passive_branch_data.names,
        hvdc_names=nc.hvdc_data.names,
        vsc_names=nc.converter_data.names,
        converter_is_lcc=(nc.converter_data.lcc_mode != 0).astype(int),
        gen_names=nc.generator_data.names,
        batt_names=nc.battery_data.names,
        sh_names=nc.shunt_data.names,
        bus_types=nc.bus_data.bus_types,
    )

    # compute islands
    islands = nc.split_into_islands(ignore_single_node_islands=options.ignore_single_node_islands,
                                    consider_hvdc_as_island_links=True,
                                    logger=logger)

    for i, island in enumerate(islands):

        indices = island.get_simulation_indices()
        Sbus_base = island.get_power_injections_pu()

        if (island.nbus == 1 and island.nbr == 0 and island.nhvdc == 0 and island.nconv == 0
                and len(indices.vd) == 1):
            # An isolated reference bus has no network equations to solve.
            results.voltage[island.bus_data.original_idx] = island.bus_data.Vbus
            results.Sbus[island.bus_data.original_idx] = (np.abs(island.bus_data.Vbus) ** 2
                                                          * np.conj(island.get_Yshunt_bus_pu()) * island.Sbase)
            report: ConvergenceReport = ConvergenceReport()
            report.add(method=SolverType.NoSolver, converged=True, error=0.0, elapsed=0.0, iterations=0)
            results.convergence_reports.append(report)
        elif len(indices.vd) > 0:

            # call the numerical methods
            solution, report = __solve_island_complete_support(
                nc=island,
                indices=indices,
                options=options,
                V0=island.bus_data.Vbus if V_guess is None else V_guess[island.bus_data.original_idx],
                S0=Sbus_base if Sbus_input is None else Sbus_input[island.bus_data.original_idx],
                logger=logger
            )

            # merge the results from this island
            results.apply_from_island(
                results=solution,
                b_idx=island.bus_data.original_idx,
                br_idx=island.passive_branch_data.original_idx,
                hvdc_idx=island.hvdc_data.original_idx,
                vsc_idx=island.converter_data.original_idx,
                bus_types=island.bus_data.bus_types,
                shunt_idx=island.shunt_data.original_idx,
            )
            results.convergence_reports.append(report)

        else:
            logger.add_info('No slack nodes in the island', str(i))

    return results


def __multi_island_pf_nc_limited_support(nc: NumericalCircuit,
                                         options: PowerFlowOptions,
                                         logger: Logger | None = None,
                                         V_guess: Union[CxVec, None] = None,
                                         Sbus_input: Union[CxVec, None] = None) -> PowerFlowResults:
    """
    Multiple islands power flow (this is the most generic power flow function)

    multi_island_pf
      |-> multi_island_pf_nc
                |-> split_into_islands  (Deals with HvdcLine injections)
                        |-> for each island:
                                |-> single_island_pf
                                        |-> solve

    :param nc: SnapshotData instance
    :param options: PowerFlowOptions instance
    :param logger: logger
    :param V_guess: voltage guess
    :param Sbus_input: Use this power injections if provided
    :return: PowerFlowResults instance
    """
    if logger is None:
        logger = Logger()

    # declare results
    results = PowerFlowResults(
        n=nc.nbus,
        m=nc.nbr,
        n_hvdc=nc.nhvdc,
        n_vsc=nc.nconv,
        n_gen=nc.ngen,
        n_batt=nc.nbatt,
        n_sh=nc.nshunt,
        bus_names=nc.bus_data.names,
        branch_names=nc.passive_branch_data.names,
        hvdc_names=nc.hvdc_data.names,
        vsc_names=nc.converter_data.names,
        converter_is_lcc=(nc.converter_data.lcc_mode != 0).astype(int),
        gen_names=nc.generator_data.names,
        batt_names=nc.battery_data.names,
        sh_names=nc.shunt_data.names,
        bus_types=nc.bus_data.bus_types,
    )

    # compose the HVDC power Injections
    # since the power flow methods don't support HVDC directly, we need this step
    Shvdc, Losses_hvdc, Pf_hvdc, Pt_hvdc, loading_hvdc, n_free = nc.hvdc_data.get_power(
        Sbase=nc.Sbase,
        theta=np.zeros(nc.nbus),
    )

    # compute islands
    islands = nc.split_into_islands(ignore_single_node_islands=options.ignore_single_node_islands,
                                    consider_hvdc_as_island_links=False,
                                    logger=logger)

    for i, island in enumerate(islands):

        Sbus_base = island.get_power_injections_pu()
        indices = island.get_simulation_indices(Sbus=Sbus_base)

        if (island.nbus == 1 and island.nbr == 0 and island.nhvdc == 0 and island.nconv == 0
                and len(indices.vd) == 1):
            # An isolated reference bus has no network equations to solve.
            results.voltage[island.bus_data.original_idx] = island.bus_data.Vbus
            results.Sbus[island.bus_data.original_idx] = (np.abs(island.bus_data.Vbus) ** 2
                                                          * np.conj(island.get_Yshunt_bus_pu()) * island.Sbase)
            report: ConvergenceReport = ConvergenceReport()
            report.add(method=SolverType.NoSolver, converged=True, error=0.0, elapsed=0.0, iterations=0)
            results.convergence_reports.append(report)
        elif len(indices.vd) > 0:

            # call the numerical methods
            solution, report = __solve_island_limited_support(
                island=island,
                indices=indices,
                options=options,
                V0=island.bus_data.Vbus if V_guess is None else V_guess[island.bus_data.original_idx],
                S_base=Sbus_base if Sbus_input is None else Sbus_input[island.bus_data.original_idx],
                Shvdc=Shvdc[island.bus_data.original_idx],
                logger=logger
            )

            # merge the results from this island
            results.apply_from_island(
                results=solution,
                b_idx=island.bus_data.original_idx,
                br_idx=island.passive_branch_data.original_idx,
                hvdc_idx=island.hvdc_data.original_idx,
                vsc_idx=island.converter_data.original_idx,
                bus_types=island.bus_data.bus_types,
            )
            results.convergence_reports.append(report)

        else:
            logger.add_info('No slack nodes in the island', str(i))

    # Compile HVDC results (available for the complete grid since HVDC line as
    # formulated are split objects
    # Pt is the "generation" at the sending point
    results.Pf_hvdc = - Pf_hvdc * nc.Sbase  # we change the sign to keep the sign convention with AC lines
    results.Pt_hvdc = - Pt_hvdc * nc.Sbase  # we change the sign to keep the sign convention with AC lines
    results.loading_hvdc = loading_hvdc
    results.losses_hvdc = Losses_hvdc * nc.Sbase

    return results


def multi_island_pf_nc(nc: NumericalCircuit,
                       options: PowerFlowOptions,
                       logger: Logger | None = None,
                       V_guess: Union[CxVec, None] = None,
                       Sbus_input: Union[CxVec, None] = None) -> PowerFlowResults:
    """
    Multiple islands power flow (this is the most generic power flow function)
    :param nc: SnapshotData instance
    :param options: PowerFlowOptions instance
    :param logger: logger
    :param V_guess: voltage guess
    :param Sbus_input: Use this power injections if provided (in p.u.)
    :return: PowerFlowResults instance
    """
    if logger is None:
        logger = Logger()

    has_lcc: bool = bool(np.any(nc.converter_data.active & (nc.converter_data.lcc_mode != 0)))
    if has_lcc and options.solver_type not in (SolverType.NR, SolverType.Linear):
        raise ValueError("LCC stations currently require the Newton-Raphson or Linear power flow")
    elif has_lcc and options.initialize_angles and options.solver_type != SolverType.Linear:
        raise ValueError("Linear angle initialization does not support LCC stations")
    else:
        pass

    if options.initialize_angles and options.solver_type not in [SolverType.Linear,
                                                                 SolverType.LACPF,
                                                                 SolverType.HELM]:
        # NOTE: This is to initialize power flows with very different angles
        # that may happen if the transformer phase shifts are applied in the power flow
        results_0 = __multi_island_pf_nc_limited_support(
            nc=nc,
            options=PowerFlowOptions(solver_type=SolverType.Linear),
            logger=logger,
            V_guess=V_guess,
            Sbus_input=Sbus_input,
        )
        V0 = results_0.voltage
    else:
        if V_guess is None:
            V0 = nc.bus_data.Vbus
        else:
            V0 = V_guess[nc.bus_data.original_idx]
            if voltage_guess_is_usable(V=V0):
                V0 = V0
            else:
                logger.add_warning("Ignoring unusable power flow voltage guess")
                V0 = nc.bus_data.Vbus

    static_droop: StaticGeneratorDroop = StaticGeneratorDroop(nc)
    shunt_droop: ShuntDroop = ShuntDroop(nc)
    # Only the complete-support formulation carries the voltage-dependent droop injections.
    has_static_droop: bool = (len(static_droop.idx) + len(static_droop.shunt_idx) + len(shunt_droop.idx) > 0
                             or (len(static_droop.generator_idx) > 0 and options.solver_type != SolverType.HELM))
    # Induction-machine reactive demand changes with voltage and slip. The
    # limited formulation omits that injection, so use the existing complete
    # residual for nonlinear solvers even when no branch controller is present.
    has_asynchronous_machine: bool = bool(np.any(
        nc.generator_data.active
        & (nc.generator_data.tpe_int == GeneratorType.Asynchronous.idx())
    ))
    requires_asynchronous_residual: bool = (
        has_asynchronous_machine
        and options.solver_type in (SolverType.NR, SolverType.LM, SolverType.PowellDogLeg)
    )
    sharing_sources, _, _ = build_remote_voltage_sharing(nc)
    has_remote_sharing: bool = len(sharing_sources) > 0
    has_upfc: bool = bool(
        np.any(
            (nc.active_branch_data.is_upfc
             | nc.active_branch_data.is_tcsc
             | nc.active_branch_data.is_sssc
             | nc.active_branch_data.is_ipfc)
            & (nc.passive_branch_data.active != 0)
        )
        or np.any(nc.shunt_data.active & (nc.shunt_data.is_statcom | nc.shunt_data.is_svc | nc.shunt_data.is_synchronous_compensator))
    )
    if has_upfc or has_lcc or has_static_droop or has_remote_sharing or requires_asynchronous_residual or (nc.active_branch_data.any_pf_control and options.solver_type != SolverType.HELM):

        results = __multi_island_pf_nc_complete_support(
            nc=nc,
            options=options,
            logger=logger,
            V_guess=V0,
            Sbus_input=Sbus_input,
        )

        if not results.converged and not has_lcc and not has_static_droop and not has_remote_sharing and not has_upfc:
            logger.add_warning(
                msg="Control-aware power flow did not converge; falling back to the "
                    "limited-support solver, which does NOT enforce branch/VSC/HVDC "
                    "controls (tap module, phase shift, converter set-points). "
                    "The returned solution may not honour those control targets.",
                device="PowerFlow",
                value="control-aware solver failed",
                expected_value="converged solution with controls enforced"
            )
            results = __multi_island_pf_nc_limited_support(
                nc=nc,
                options=options,
                logger=logger,
                V_guess=V0,
                Sbus_input=Sbus_input,
            )

        # expand voltages if there was a bus topology reduction
        if nc.topology_performed:
            results.voltage = nc.propagate_bus_result(results.voltage)

        # Solving may contract buses after the control helpers were created.
        # Rebind their device indices before evaluating nodal result allocation.
        static_droop = StaticGeneratorDroop(nc)
        shunt_droop = ShuntDroop(nc)
        V_for_q = results.voltage[nc.bus_data.original_idx] if nc.topology_performed else results.voltage
        q0_gen = _get_generator_q_for_split(nc=nc, V=V_for_q)
        # The result splitter already evaluates generator k_droop; exclude it here.
        droop_q: Vec = (static_droop.delta_q_bus(V_for_q, include_generators=False)
                       + shunt_droop.delta_q_bus(V_for_q)) * nc.Sbase
        vm_abs: Vec = np.abs(results.voltage)
        slack_bus_mask: np.ndarray = (
                results.bus_types == BusMode.Slack_tpe.value
        )
        fixed_load_bus: CxVec = (
                nc.load_data.get_injections_per_bus()
                + results.voltage * np.conj(
            nc.load_data.get_current_injections_per_bus()
            + nc.load_data.get_admittance_injections_per_bus() * results.voltage
        )
        )
        fixed_shunt_bus: CxVec = -results.voltage * np.conj(
            nc.shunt_data.get_injections_per_bus() * results.voltage
        )
        # Complete-formulation Sbus sums branch flows and excludes fixed bus
        # shunts, which are physical non-generator injections.
        fixed_non_generator_bus: CxVec = fixed_load_bus + fixed_shunt_bus
        fixed_non_generator_bus += 1j * droop_q
        # The complete solver reports branch-flow injection at each bus.
        # Current and admittance loads use Norton injection signs, whereas a
        # fixed shunt is stamped into Ybus and injects positive Q for B > 0.
        load_b_fixed: Vec = nc.load_data.get_admittance_injections_per_bus().imag
        vm_squared: Vec = np.power(vm_abs, 2.0)
        qfixed_bus: Vec = (
                nc.bus_data.q_fixed
                - nc.bus_data.ii_fixed * vm_abs
                - load_b_fixed * vm_squared
                + (nc.bus_data.b_fixed - load_b_fixed) * vm_squared
        )
        # Fixed contributions retain physical-bus indices while PF devices
        # use merged nodes. Gather them before allocating reported device Q.
        qfixed_bus = np.bincount(nc.get_reduction_bus_mapping(), weights=qfixed_bus, minlength=nc.nbus)
        qfixed_bus += droop_q

        # Reconstruct the fixed shunt-like device reactive power from the final
        # solved voltage so the reported device values remain in nodal balance.
        solved_shunt_q: Vec = results.shunt_q.copy()
        results.shunt_q = -(nc.shunt_data.Y.imag * np.power(vm_abs[nc.shunt_data.bus_idx], 2.0)) * nc.shunt_data.active
        facts_mask: np.ndarray = nc.shunt_data.active & (
            nc.shunt_data.is_statcom | nc.shunt_data.is_svc | nc.shunt_data.is_synchronous_compensator)
        results.shunt_q[facts_mask] = solved_shunt_q[facts_mask]
        # A droop shunt has no compiled admittance; it reports the Q its law gives at the final voltage
        results.shunt_q[shunt_droop.idx] = -shunt_droop.q(V_for_q) * nc.Sbase
        if len(static_droop.shunt_idx) > 0:
            first_shunt: int = len(static_droop.idx)
            last_shunt: int = first_shunt + len(static_droop.shunt_idx)
            legacy_power: CxVec = static_droop.power(V_for_q[static_droop.bus_idx])[first_shunt:last_shunt]
            results.shunt_q[static_droop.shunt_idx] = -legacy_power.imag * nc.Sbase

        # Split only the remaining generator-like reactive power after removing
        # the fixed compiled bus contribution.
        # FACTS shunts (STATCOM, SVC, synchronous compensator) keep the Q solved by
        # the power flow; it is fixed bus Q for the generator allocation below.
        if np.any(facts_mask):
            facts_q_bus: Vec = np.bincount(nc.shunt_data.bus_idx[facts_mask],
                weights=-results.shunt_q[facts_mask], minlength=len(results.voltage))
            fixed_non_generator_bus += 1j * facts_q_bus
            qfixed_bus += np.bincount(nc.get_reduction_bus_mapping(), weights=facts_q_bus, minlength=nc.nbus)
        else:
            pass
        # Share the free bus Q between generators, batteries and continuous
        # voltage-controlled shunts, and report each controller's part.
        _split_controller_reactive_power(nc=nc, results=results, qfixed_bus=qfixed_bus, q0_gen=q0_gen,
                                         vm_abs=vm_abs, slack_bus_mask=slack_bus_mask,
                                         enforce_q_limits=options.control_Q)

        results.gen_q, results.battery_q = split_slack_bus_quantity_between_generators_and_batteries(
            Qbus=results.Sbus.imag,
            Qfixed_bus=fixed_non_generator_bus.imag,
            slack_bus_mask=slack_bus_mask,
            gen_bus_idx=nc.generator_data.bus_idx,
            Qmin_gen=nc.generator_data.qmin,
            Qmax_gen=nc.generator_data.qmax,
            gen_status=nc.generator_data.active,
            Q0_gen=results.gen_q,
            batt_bus_idx=nc.battery_data.bus_idx,
            Qmin_batt=nc.battery_data.qmin,
            Qmax_batt=nc.battery_data.qmax,
            batt_status=nc.battery_data.active,
            Q0_batt=results.battery_q,
            atol=1e-12,
        )

        if options.distributed_slack:
            results.gen_p, results.battery_p = split_bus_quantity(
                Qbus=results.Sbus.real,
                gen_bus_idx=nc.generator_data.bus_idx,
                Qmin_gen=nc.generator_data.pmin,
                Qmax_gen=nc.generator_data.pmax,
                gen_status=nc.generator_data.active,
                control_mode_int_gen=nc.generator_data.control_mode_int,
                Q0_gen=nc.generator_data.q,
                Vset_gen=nc.generator_data.v,
                k_droop_gen=nc.generator_data.k_droop,
                dead_band_gen=nc.generator_data.dead_band,
                batt_bus_idx=nc.battery_data.bus_idx,
                Qmin_batt=nc.battery_data.pmin,
                Qmax_batt=nc.battery_data.pmax,
                batt_status=nc.battery_data.active,
                control_mode_int_batt=nc.battery_data.control_mode_int,
                Q0_batt=nc.battery_data.p,
                v_ctrl_val_gen=GeneratorControlMode.V.idx(),
                qv_droop_val_gen=GeneratorControlMode.QVDroop.idx(),
                Vm=np.abs(results.voltage),
                atol=1e-12,
            )
        else:
            results.gen_p = nc.generator_data.p
            results.battery_p = nc.battery_data.p

        # Reference generators absorb the final solved residual after all
        # non-reference active-power allocations have been established.
        results.gen_p, results.battery_p = split_slack_bus_quantity_between_generators_and_batteries(
            Qbus=results.Sbus.real,
            Qfixed_bus=fixed_non_generator_bus.real,
            slack_bus_mask=slack_bus_mask,
            gen_bus_idx=nc.generator_data.bus_idx,
            Qmin_gen=nc.generator_data.pmin,
            Qmax_gen=nc.generator_data.pmax,
            gen_status=nc.generator_data.active,
            Q0_gen=results.gen_p,
            batt_bus_idx=nc.battery_data.bus_idx,
            Qmin_batt=nc.battery_data.pmin,
            Qmax_batt=nc.battery_data.pmax,
            batt_status=nc.battery_data.active,
            Q0_batt=results.battery_p,
            atol=1e-12,
        )

        return results

    else:

        results = __multi_island_pf_nc_limited_support(
            nc=nc,
            options=options,
            logger=logger,
            V_guess=V0,
            Sbus_input=Sbus_input,
        )

        # expand voltages if there was a bus topology reduction
        if nc.topology_performed:
            results.voltage = nc.propagate_bus_result(results.voltage)

        V_for_q = results.voltage[nc.bus_data.original_idx] if nc.topology_performed else results.voltage
        q0_gen = _get_generator_q_for_split(nc=nc, V=V_for_q)

        vm_abs: Vec = np.abs(results.voltage)
        slack_bus_mask: np.ndarray = (
                results.bus_types == BusMode.Slack_tpe.value
        )
        fixed_load_bus: CxVec = (
                nc.load_data.get_injections_per_bus()
                + results.voltage * np.conj(
            nc.load_data.get_current_injections_per_bus()
            + nc.load_data.get_admittance_injections_per_bus() * results.voltage
        )
        )
        fixed_shunt_bus: CxVec = results.voltage * np.conj(
            nc.shunt_data.get_injections_per_bus() * results.voltage
        )
        fixed_non_generator_bus: CxVec = fixed_load_bus + fixed_shunt_bus
        qfixed_bus: Vec = (
                nc.bus_data.q_fixed
                - (nc.bus_data.ii_fixed + nc.bus_data.b_fixed * vm_abs) * vm_abs
        )
        # Fixed contributions retain physical-bus indices while PF devices
        # use merged nodes. Gather them before allocating reported device Q.
        qfixed_bus = np.bincount(nc.get_reduction_bus_mapping(), weights=qfixed_bus, minlength=nc.nbus)

        results.shunt_q = -(nc.shunt_data.Y.imag * np.power(vm_abs[nc.shunt_data.bus_idx], 2.0)) * nc.shunt_data.active

        # Remove the compiled fixed bus-side Q before allocating the solved
        # residual to generator-like voltage controllers.
        # Share the free bus Q between generators, batteries and continuous
        # voltage-controlled shunts, and report each controller's part.
        _split_controller_reactive_power(nc=nc, results=results, qfixed_bus=qfixed_bus, q0_gen=q0_gen,
                                         vm_abs=vm_abs, slack_bus_mask=slack_bus_mask,
                                         enforce_q_limits=options.control_Q)

        results.gen_q, results.battery_q = split_slack_bus_quantity_between_generators_and_batteries(
            Qbus=results.Sbus.imag,
            Qfixed_bus=fixed_non_generator_bus.imag,
            slack_bus_mask=slack_bus_mask,
            gen_bus_idx=nc.generator_data.bus_idx,
            Qmin_gen=nc.generator_data.qmin,
            Qmax_gen=nc.generator_data.qmax,
            gen_status=nc.generator_data.active,
            Q0_gen=results.gen_q,
            batt_bus_idx=nc.battery_data.bus_idx,
            Qmin_batt=nc.battery_data.qmin,
            Qmax_batt=nc.battery_data.qmax,
            batt_status=nc.battery_data.active,
            Q0_batt=results.battery_q,
            atol=1e-12,
        )

        if options.distributed_slack:
            results.gen_p, results.battery_p = split_bus_quantity(
                Qbus=results.Sbus.real,
                gen_bus_idx=nc.generator_data.bus_idx,
                Qmin_gen=nc.generator_data.pmin,
                Qmax_gen=nc.generator_data.pmax,
                gen_status=nc.generator_data.active,
                control_mode_int_gen=nc.generator_data.control_mode_int,
                Q0_gen=nc.generator_data.q,
                Vset_gen=nc.generator_data.v,
                k_droop_gen=nc.generator_data.k_droop,
                dead_band_gen=nc.generator_data.dead_band,
                batt_bus_idx=nc.battery_data.bus_idx,
                Qmin_batt=nc.battery_data.pmin,
                Qmax_batt=nc.battery_data.pmax,
                batt_status=nc.battery_data.active,
                control_mode_int_batt=nc.battery_data.control_mode_int,
                Q0_batt=nc.battery_data.p,
                v_ctrl_val_gen=GeneratorControlMode.V.idx(),
                qv_droop_val_gen=GeneratorControlMode.QVDroop.idx(),
                Vm=np.abs(results.voltage),
                atol=1e-12,
            )
        else:
            results.gen_p = nc.generator_data.p
            results.battery_p = nc.battery_data.p

        results.gen_p, results.battery_p = split_slack_bus_quantity_between_generators_and_batteries(
            Qbus=results.Sbus.real,
            Qfixed_bus=fixed_non_generator_bus.real,
            slack_bus_mask=slack_bus_mask,
            gen_bus_idx=nc.generator_data.bus_idx,
            Qmin_gen=nc.generator_data.pmin,
            Qmax_gen=nc.generator_data.pmax,
            gen_status=nc.generator_data.active,
            Q0_gen=results.gen_p,
            batt_bus_idx=nc.battery_data.bus_idx,
            Qmin_batt=nc.battery_data.pmin,
            Qmax_batt=nc.battery_data.pmax,
            batt_status=nc.battery_data.active,
            Q0_batt=results.battery_p,
            atol=1e-12,
        )

        return results


def _recover_ideal_switch_flows(circuit: MultiCircuit, results: PowerFlowResults,
                               t_idx: int | None, scn_idx: int) -> None:
    """Recover reduced ideal AC-switch flows at an unambiguous KCL boundary.

    :param circuit: Original circuit, before buses joined by switches were merged.
    :param results: Converged result with propagated original-bus voltages.
    :param t_idx: Snapshot or profile index used by the solved circuit.
    :param scn_idx: Stochastic scenario column used by the solved circuit.
    :return: None.
    """
    branch_indices: Dict[BRANCH_TYPES, int] = circuit.get_branches_index_dict(
        add_vsc=False, add_hvdc=False, add_switch=True)
    bus_indices: Dict[Bus, int] = circuit.get_bus_index_dict()
    switch: Switch
    for switch in circuit.get_switches():
        # The tiny default impedance denotes an ideal switch; finite impedance,
        # retained switches, and open switches keep their existing results.
        if (switch.get_active_at(t_idx, scn_idx) and not switch.retained and switch.reducible
                and abs(switch.R) + abs(switch.X) < 1.0e-18
                and switch.bus_from is not None and switch.bus_to is not None
                and not switch.bus_from.is_dc and not switch.bus_to.is_dc
                and switch.bus_from.Vnom == switch.bus_to.Vnom):
            recovered: bool = False
            boundary: Bus
            for boundary in (switch.bus_from, switch.bus_to):
                associated_branches: List[BRANCH_TYPES]
                associated_injections: List[INJECTION_DEVICE_TYPES]
                associated_branches, associated_injections = circuit.get_bus_devices(boundary)
                active_branches: List[BRANCH_TYPES] = list(
                    branch for branch in associated_branches if branch.get_active_at(t_idx, scn_idx))
                if (not recovered and len(active_branches) == 2
                        and not any(injection.get_active_at(t_idx, scn_idx) for injection in associated_injections)):
                    neighbor: BRANCH_TYPES = active_branches[0] if active_branches[1] is switch else active_branches[1]
                    neighbor_idx: int = branch_indices.get(neighbor, -1)
                    if neighbor_idx > -1 and not neighbor.reducible:
                        # The other terminal flow is known; KCL determines the
                        # switch flow exactly without changing the solved network.
                        boundary_power: complex = complex(
                            results.Sf[neighbor_idx] if neighbor.bus_from is boundary else results.St[neighbor_idx])
                        switch_idx: int = branch_indices[switch]
                        from_idx: int = bus_indices[switch.bus_from]
                        to_idx: int = bus_indices[switch.bus_to]
                        results.Sf[switch_idx] = -boundary_power if switch.bus_from is boundary else boundary_power
                        results.St[switch_idx] = -results.Sf[switch_idx]
                        results.If[switch_idx] = np.conj(results.Sf[switch_idx]
                                                         / (circuit.Sbase * results.voltage[from_idx] + 1.0e-20))
                        results.It[switch_idx] = np.conj(results.St[switch_idx]
                                                         / (circuit.Sbase * results.voltage[to_idx] + 1.0e-20))
                        results.losses[switch_idx] = 0.0
                        results.loading[switch_idx] = results.Sf[switch_idx] / (switch.get_rate_at(t_idx, scn_idx) + 1.0e-9)
                        results.Vbranch[switch_idx] = results.voltage[from_idx] - results.voltage[to_idx]
                        recovered = True
                    else:
                        pass
                else:
                    pass
        else:
            pass


def multi_island_pf(multi_circuit: MultiCircuit,
                    scn_idx: int,
                    options: PowerFlowOptions,
                    opf_results: VALID_OPF_RESULTS | None = None,
                    t: Union[int, None] = None,
                    logger: Logger = Logger(),
                    bus_dict: Union[Dict[Bus, int], None] = None,
                    areas_dict: Union[Dict[Area, int], None] = None,
                    numerical_circuit: NumericalCircuit | None = None,
                    investments_modifiers: InvestmentsModifiers | None = None, apply_snapshot_reference_policy: bool = False) -> PowerFlowResults:
    """
    Multiple islands power flow (this is the most generic power flow function)
    :param multi_circuit: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param options: PowerFlowOptions instance
    :param opf_results: OPF results, to be used if not None
    :param t: time step, if None, the snapshot is compiled
    :param logger: list of events to add to
    :param bus_dict: Dus object to index dictionary
    :param areas_dict: Area to area index dictionary
    :param numerical_circuit: Optional precompiled circuit; topology reduction may modify it in legacy mode.
    :param apply_snapshot_reference_policy: Enable the grid's reference policy for a standalone snapshot.
        A provided numerical circuit is copied before enabling the policy.
    :return: PowerFlowResults instance
    """

    use_snapshot_policy: bool = apply_snapshot_reference_policy and t is None
    if numerical_circuit is None:
        nc: NumericalCircuit = compile_numerical_circuit_at(
            circuit=multi_circuit,
            t_idx=t,
            scn_idx=scn_idx,
            apply_temperature=options.apply_temperature_correction,
            branch_tolerance_mode=options.branch_impedance_tolerance_mode,
            opf_results=opf_results,
            use_stored_guess=options.use_stored_guess,
            bus_dict=bus_dict,
            areas_dict=areas_dict,
            control_taps_modules=options.control_taps_modules,
            control_taps_phase=options.control_taps_phase,
            control_remote_voltage=options.control_remote_voltage,
            logger=logger,
            fill_three_phase=False,
            consider_grounded_buses=len(multi_circuit.vsc_devices) + len(multi_circuit.lcc_devices) > 0,
            investments_modifiers=investments_modifiers,
        )
        nc.use_declared_reference = use_snapshot_policy
    elif use_snapshot_policy:
        # Keep opt-in and reduction off a circuit that another driver can reuse.
        nc = numerical_circuit.copy()
        nc.use_declared_reference = True
        if nc.is_island_slice:
            # An extracted legacy NC has no trustworthy inherited energy mask.
            # Refresh its local topology before it becomes the root of this solve.
            nc.process_reducible_branches()
            nc.update_energisation()
        else:
            pass
    else:
        nc = numerical_circuit

    res = multi_island_pf_nc(nc=nc, options=options, logger=logger)

    # Reconstruct only uniquely determined ideal-switch outputs after solving.
    if nc.topology_performed and res.converged:
        _recover_ideal_switch_flows(circuit=multi_circuit, results=res, t_idx=t, scn_idx=scn_idx)
    else:
        pass

    return res
