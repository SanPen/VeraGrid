# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from collections import deque
from time import perf_counter
import numpy as np
from typing import Union, Dict, Tuple, TYPE_CHECKING

from VeraGridEngine.enumerations import SolverType
from VeraGridEngine.basic_structures import Logger, ConvergenceReport
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import NumericPowerFlowResults
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_basic_formulation_3ph import (PfBasicFormulation3Ph,
                                                                                           expand3ph,
                                                                                           expandVoltage3ph)
from VeraGridEngine.Simulations.PowerFlow3ph.Formulations.pf_full_acdc_3ph import (
    PfFullAcDc3Ph,
    converter_positive_sequence_currents, compile_coupled_acdc_3ph, solve_coupled_acdc_3ph)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (floating_star_currents,
                                                                                    floating_star_powers)
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.newton_raphson_fx import newton_raphson_fx
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.powell_fx import powell_fx
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.levenberg_marquadt_fx import levenberg_marquardt_fx
from VeraGridEngine.Topology.simulation_indices import SimulationIndices
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.basic_structures import CxVec, Vec, IntVec, BoolVec

if TYPE_CHECKING:  # Only imports the below statements during type checking
    from VeraGridEngine.Compilers.circuit_to_data import VALID_OPF_RESULTS


def initialize_angles_3ph(nc: NumericalCircuit, voltage: CxVec, slack: IntVec) -> CxVec:
    """Seed bus angles from the clocks already included in the NABC branch blocks.

    :param nc: Compiled three-phase island.
    :param voltage: Initial positive-sequence voltages; never modified in place.
    :param slack: Fixed angle references in this island.
    :return: Initial voltages with unchanged magnitudes and slack phasors.
    """
    rotation: CxVec = np.exp(-2j * np.pi * np.arange(3) / 3.0)
    adjacency: list[list[tuple[int, float]]] = [[] for _ in range(nc.nbus)]
    k: int
    for k in range(nc.nbr):
        if nc.passive_branch_data.active[k] and not nc.passive_branch_data.dc[k]:
            f: int = nc.passive_branch_data.F[k]
            t: int = nc.passive_branch_data.T[k]
            phase: float = 0.0
            if (nc.passive_branch_data.phA[k] and nc.passive_branch_data.phB[k]
                    and nc.passive_branch_data.phC[k]):
                # Project both terminal blocks: scalar Z1 may differ from a line's ABC data.
                # Their no-load voltage ratio includes the effective clock/tap rotation,
                # also for the reversed orientation of the existing 3W arms.
                ytf: np.ndarray = nc.passive_branch_data.Ytf3[4 * k + 1:4 * k + 4, 1:4]
                ytt: np.ndarray = nc.passive_branch_data.Ytt3[4 * k + 1:4 * k + 4, 1:4]
                denominator: complex = np.vdot(rotation, ytt @ rotation)
                if np.isfinite(denominator) and abs(denominator) > 0.0:
                    transfer: complex = -np.vdot(rotation, ytf @ rotation) / denominator
                    if np.isfinite(transfer) and abs(transfer) > 0.0:
                        phase = float(np.angle(transfer))
                    else:
                        pass
                else:
                    pass
            else:
                pass
            adjacency[f].append((t, phase))
            adjacency[t].append((f, -phase))
        else:
            pass

    initial: CxVec = voltage.copy()
    visited: BoolVec = np.zeros(nc.nbus, dtype=bool)
    visited[slack] = True
    queue: deque = deque(slack)
    while queue:
        f = queue.popleft()
        for t, phase in adjacency[f]:
            if not visited[t]:
                initial[t] = abs(voltage[t]) * np.exp(1j * (np.angle(initial[f]) + phase))
                visited[t] = True
                queue.append(t)
            else:
                # A spanning tree supplies only a guess; mesh flows remain Newton's task.
                pass
    return initial


def __solve_island_limited_support_3ph(island: NumericalCircuit,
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
    Qmax, Qmin = island.get_reactive_power_limits()
    S0: CxVec = Shvdc + S_base  # already for 3-phase

    if len(indices.vd) == 0:
        solution = NumericPowerFlowResults(V=np.zeros(len(S0) * 3, dtype=complex),
                                           Scalc=S0,
                                           m=expand3ph(island.active_branch_data.tap_module),
                                           tau=expand3ph(island.active_branch_data.tap_angle),
                                           Sf=np.zeros(island.nbr * 3, dtype=complex),
                                           St=np.zeros(island.nbr * 3, dtype=complex),
                                           If=np.zeros(island.nbr * 3, dtype=complex),
                                           It=np.zeros(island.nbr * 3, dtype=complex),
                                           loading=np.zeros(island.nbr * 3, dtype=complex),
                                           losses=np.zeros(island.nbr * 3, dtype=complex),
                                           Pfp_vsc=np.zeros(island.nconv, dtype=float),
                                           Pfn_vsc=np.zeros(island.nconv, dtype=float),
                                           St_vsc=np.zeros(island.nconv * 3, dtype=complex),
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
        report.add(method=SolverType.NoSolver, converged=True, error=0.0, elapsed=0.0, iterations=0)
        logger.add_error('Not solving power flow because there is no slack bus')
        return solution, report

    else:

        # Keep the N,A,B,C branch layout when every solver attempt is rejected.
        final_solution = NumericPowerFlowResults(V=V0,
                                                 converged=False,
                                                 norm_f=1e200,
                                                 Scalc=S0,
                                                 m=expand3ph(island.active_branch_data.tap_module),
                                                 tau=expand3ph(island.active_branch_data.tap_angle),
                                                 Sf=np.zeros(island.nbr * 4, dtype=complex),
                                                 St=np.zeros(island.nbr * 4, dtype=complex),
                                                 If=np.zeros(island.nbr * 4, dtype=complex),
                                                 It=np.zeros(island.nbr * 4, dtype=complex),
                                                 loading=np.zeros(island.nbr * 4, dtype=complex),
                                                 losses=np.zeros(island.nbr * 4, dtype=complex),
                                                 Pfp_vsc=np.zeros(island.nconv, dtype=float),
                                                 Pfn_vsc=np.zeros(island.nconv, dtype=float),
                                                 St_vsc=np.zeros(island.nconv * 3, dtype=complex),
                                                 If_vsc=np.zeros(island.nconv, dtype=float),
                                                 It_vsc=np.zeros(island.nconv * 3, dtype=complex),
                                                 losses_vsc=np.zeros(island.nconv, dtype=float),
                                                 loading_vsc=np.zeros(island.nconv, dtype=float),
                                                 Sf_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 St_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 losses_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 loading_hvdc=np.zeros(island.nhvdc, dtype=complex),
                                                 iterations=0,
                                                 elapsed=0)

        has_facts: bool = bool(
            np.any(island.shunt_data.active & (island.shunt_data.is_statcom | island.shunt_data.is_svc
                                               | island.shunt_data.is_synchronous_compensator))
            or np.any(island.passive_branch_data.active & (island.active_branch_data.is_upfc
                                                            | island.active_branch_data.is_tcsc
                                                            | island.active_branch_data.is_sssc
                                                            | island.active_branch_data.is_ipfc))
            or len(island.load_data.exp_load_idx) > 0
        )
        formulation_cls = PfFullAcDc3Ph if has_facts else PfBasicFormulation3Ph

        while solver_idx < len(solvers) and not final_solution.converged:
            # get the solver
            solver_type = solvers[solver_idx]

            if solver_type == SolverType.LM:

                problem = formulation_cls(V0=final_solution.V,
                                          S0=S0,
                                          Qmin=Qmin,
                                          Qmax=Qmax,
                                          nc=island,
                                          options=options,
                                          logger=logger,
                                          additional_Sbus=Shvdc[1::4])

                solution = levenberg_marquardt_fx(problem=problem,
                                                  tol=options.tolerance,
                                                  max_iter=options.max_iter,
                                                  verbose=options.verbose,
                                                  logger=logger)

            elif solver_type == SolverType.NR:

                problem = formulation_cls(V0=final_solution.V,
                                          S0=S0,
                                          Qmin=Qmin,
                                          Qmax=Qmax,
                                          nc=island,
                                          options=options,
                                          logger=logger,
                                          additional_Sbus=Shvdc[1::4])

                solution = newton_raphson_fx(problem=problem,
                                             tol=options.tolerance,
                                             max_iter=options.max_iter,
                                             trust=options.trust_radius,
                                             verbose=options.verbose,
                                             logger=logger)

            elif solver_type == SolverType.PowellDogLeg:

                problem = formulation_cls(V0=final_solution.V,
                                          S0=S0,
                                          Qmin=Qmin,
                                          Qmax=Qmax,
                                          nc=island,
                                          options=options,
                                          logger=logger,
                                          additional_Sbus=Shvdc[1::4])

                solution = powell_fx(problem=problem,
                                     tol=options.tolerance,
                                     max_iter=options.max_iter,
                                     trust=options.trust_radius,
                                     verbose=options.verbose,
                                     logger=logger)

            else:
                # for any other method, raise exception
                raise Exception(solver_type.value + ' Not supported in power flow mode')

            # record the solution type
            solution.method = solver_type

            # record the method used, if it improved the solution
            if abs(solution.norm_f) < abs(final_solution.norm_f):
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
            final_solution.tap_module = island.active_branch_data.tap_module

        if final_solution.tap_angle is None:
            final_solution.tap_angle = island.active_branch_data.tap_angle

        return final_solution, report


def __multi_island_pf_nc_limited_support_3ph(nc: NumericalCircuit,
                                             options: PowerFlowOptions,
                                             logger: Logger | None = None,
                                             V_guess: Union[CxVec, None] = None,
                                             Sbus_input: Union[CxVec, None] = None) -> PowerFlowResults3Ph:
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
    results = PowerFlowResults3Ph(
        n=nc.nbus * 3,
        m=nc.nbr * 3,
        n_hvdc=nc.nhvdc,
        n_vsc=nc.nconv,
        n_gen=nc.ngen,
        n_batt=nc.nbatt,
        n_sh=nc.nshunt,
        n_load=nc.nload,
        bus_names=nc.bus_data.get_3ph_names(),
        branch_names=nc.passive_branch_data.get_3ph_names(),
        hvdc_names=nc.hvdc_data.names,
        vsc_names=nc.converter_data.names,
        gen_names=nc.generator_data.names,
        batt_names=nc.battery_data.names,
        sh_names=nc.shunt_data.names,
        load_names=nc.load_data.names,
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
            # An isolated reference bus retains its balanced voltage without a network solve.
            voltage: CxVec = island.bus_data.Vbus
            results.voltage_A[island.bus_data.original_idx] = voltage
            results.voltage_B[island.bus_data.original_idx] = voltage * np.exp(-2j * np.pi / 3.0)
            results.voltage_C[island.bus_data.original_idx] = voltage * np.exp(2j * np.pi / 3.0)
            phase_voltage: CxVec = np.array([0.0j, voltage[0], voltage[0] * np.exp(-2j * np.pi / 3.0),
                                            voltage[0] * np.exp(2j * np.pi / 3.0)])
            shunt_matrix: np.ndarray = island.shunt_data.Y3_star.reshape(-1, 4, 4)[
                island.shunt_data.active.astype(bool)].sum(axis=0)
            shunt_matrix += island.load_data.Y3_star.reshape(-1, 4, 4)[
                island.load_data.active.astype(bool)].sum(axis=0)
            phase_power: CxVec = phase_voltage * np.conj(shunt_matrix @ phase_voltage)
            results.Sbus_A[island.bus_data.original_idx] = phase_power[1]
            results.Sbus_B[island.bus_data.original_idx] = phase_power[2]
            results.Sbus_C[island.bus_data.original_idx] = phase_power[3]
            report: ConvergenceReport = ConvergenceReport()
            report.add(method=SolverType.NoSolver, converged=True, error=0.0, elapsed=0.0, iterations=0)
            results.convergence_reports.append(report)
        elif len(indices.vd) > 0:

            V0 = island.bus_data.Vbus if V_guess is None else V_guess[island.bus_data.original_idx]
            if V_guess is None and not options.use_stored_guess:
                V0 = initialize_angles_3ph(island, V0, indices.vd)
            else:
                pass
            S_base = Sbus_base if Sbus_input is None else Sbus_input[island.bus_data.original_idx]

            # call the numerical methods
            solution, report = __solve_island_limited_support_3ph(
                island=island,
                indices=indices,
                options=options,
                V0=expandVoltage3ph(V0),
                S_base=expand3ph(S_base),
                Shvdc=expand3ph(Shvdc[island.bus_data.original_idx]),
                logger=logger
            )

            # merge the results from this island
            results.apply_from_island(
                results=solution,
                b_idx=island.bus_data.original_idx,
                br_idx=island.passive_branch_data.original_idx,
                hvdc_idx=np.zeros(0, dtype=int),
                vsc_idx=np.zeros(0, dtype=int)
            )
            if solution.generator_q_total is not None:
                results.gen_q_total[island.generator_data.original_idx] = solution.generator_q_total
            else:
                pass
            results.convergence_reports.append(report)

        else:
            logger.add_info('No slack nodes in the island', str(i))

    # Compile HVDC results (available for the complete grid since HVDC line as
    # formulated are split objects
    # Pt is the "generation" at the sending point
    results.Pf_hvdc_A = - Pf_hvdc * nc.Sbase / 3.0
    results.Pf_hvdc_B = - Pf_hvdc * nc.Sbase / 3.0
    results.Pf_hvdc_C = - Pf_hvdc * nc.Sbase / 3.0

    results.Pt_hvdc_A = - Pt_hvdc * nc.Sbase / 3.0
    results.Pt_hvdc_B = - Pt_hvdc * nc.Sbase / 3.0
    results.Pt_hvdc_C = - Pt_hvdc * nc.Sbase / 3.0

    results.loading_hvdc = loading_hvdc
    results.losses_hvdc = Losses_hvdc * nc.Sbase

    load_bus_idx = nc.load_data.bus_idx
    load_idx = nc.load_data.original_idx

    for i in load_idx:

        if nc.load_data.A_floatingstar[i] != 0.0 + 0.0j:
            results.load_Vn[i] = nc.load_data.A_floatingstar[i] * results.voltage_A[load_bus_idx[i]] + \
                              nc.load_data.B_floatingstar[i] * results.voltage_B[load_bus_idx[i]] + \
                              nc.load_data.C_floatingstar[i] * results.voltage_C[load_bus_idx[i]]

        elif nc.load_data.I3_floatingstar[4 * i + 1] != 0.0 + 0.0j:

            Vn_prev = (results.voltage_A[load_bus_idx[i]] + results.voltage_B[load_bus_idx[i]] + results.voltage_C[
                load_bus_idx[i]]) / 3

            Ia, Ib, Ic, results.load_Vn[i] = floating_star_currents(results.voltage_A[load_bus_idx[i]],
                                                                 results.voltage_B[load_bus_idx[i]],
                                                                 results.voltage_C[load_bus_idx[i]],
                                                                 nc.load_data.I3_floatingstar[4 * i + 1],
                                                                 nc.load_data.I3_floatingstar[4 * i + 2],
                                                                 nc.load_data.I3_floatingstar[4 * i + 3],
                                                                 Vn_prev)

        elif nc.load_data.S3_floatingstar[4 * i + 1] != 0.0 + 0.0j:

            Ia, Ib, Ic, results.load_Vn[i] = floating_star_powers(results.voltage_A[load_bus_idx[i]],
                                                                  results.voltage_B[load_bus_idx[i]],
                                                                  results.voltage_C[load_bus_idx[i]],
                                                                  nc.load_data.S3_floatingstar[4 * i + 1],
                                                                  nc.load_data.S3_floatingstar[4 * i + 2],
                                                                  nc.load_data.S3_floatingstar[4 * i + 3])

        else:
            results.load_Vn[i] = results.voltage_N[load_bus_idx[i]]

    shunt_bus_idx = nc.shunt_data.bus_idx
    shunt_idx = nc.shunt_data.original_idx
    for i in shunt_idx:

        if nc.shunt_data.A_floating_star[i] != 0.0 + 0.0j:
            results.shunt_Vn[i] = nc.shunt_data.A_floating_star[i] * results.voltage_A[shunt_bus_idx[i]] + \
                                  nc.shunt_data.B_floating_star[i] * results.voltage_B[shunt_bus_idx[i]] + \
                                  nc.shunt_data.C_floating_star[i] * results.voltage_C[shunt_bus_idx[i]]

        else:
            results.shunt_Vn[i] = results.voltage_N[shunt_bus_idx[i]]

    return results


def map_original_indices(parent: IntVec, selected: IntVec) -> IntVec:
    """Map preserved original indices back to the current compiled ordering.

    :param parent: Original indices in the current circuit.
    :param selected: Original indices in a sliced circuit.
    :return: Positions in the current circuit in sliced order.
    :raises ValueError: If indices are duplicated or a selected index is missing.
    """
    order: IntVec = np.argsort(parent)
    sorted_parent: IntVec = parent[order]
    if len(np.unique(parent)) != len(parent):
        raise ValueError("Compiled result mapping requires unique original indices")
    else:
        pass
    position: IntVec = np.searchsorted(sorted_parent, selected)
    if np.any(position >= len(parent)):
        raise ValueError("Sliced result index is absent from the compiled circuit")
    elif np.any(sorted_parent[position] != selected):
        raise ValueError("Sliced result index is absent from the compiled circuit")
    else:
        return order[position]


def coupled_acdc_results(nc: NumericalCircuit, problem: PfFullAcDc3Ph,
                         converged: bool, error: float, iterations: int, elapsed: float) -> PowerFlowResults3Ph:
    """Map a solved coupled system to three-phase and DC device results.

    DC bus and branch quantities use dedicated scalar result arrays. Converter
    AC powers are phase-resolved; their sum is the total terminal power.

    :param nc: Original compiled circuit in result ordering.
    :param problem: Solved coupled formulation.
    :param converged: Coupled solver convergence status.
    :param error: Maximum coupled error.
    :param iterations: Number of accepted Newton steps.
    :param elapsed: Solver time in seconds.
    :return: Three-phase power-flow results in original circuit ordering.
    """
    results: PowerFlowResults3Ph = PowerFlowResults3Ph(
        n=nc.nbus * 3, m=nc.nbr * 3, n_hvdc=nc.nhvdc, n_vsc=nc.nconv, n_gen=nc.ngen,
        n_batt=nc.nbatt, n_sh=nc.nshunt, n_load=nc.nload, bus_names=nc.bus_data.get_3ph_names(),
        branch_names=nc.passive_branch_data.get_3ph_names(), hvdc_names=nc.hvdc_data.names,
        vsc_names=nc.converter_data.names, gen_names=nc.generator_data.names,
        batt_names=nc.battery_data.names, sh_names=nc.shunt_data.names, load_names=nc.load_data.names,
        bus_types=nc.bus_data.bus_types)
    ac_bus_indices: IntVec = map_original_indices(nc.bus_data.original_idx, problem.nc.bus_data.original_idx)
    ac_branch_indices: IntVec = map_original_indices(nc.passive_branch_data.original_idx,
                                                      problem.nc.passive_branch_data.original_idx)
    ac_solution: NumericPowerFlowResults = problem.get_solution(elapsed, iterations)
    results.tap_module[:] = nc.active_branch_data.tap_module
    results.tap_angle[:] = nc.active_branch_data.tap_angle
    results.apply_from_island(ac_solution, ac_bus_indices, ac_branch_indices,
                              np.empty(0, dtype=int), np.empty(0, dtype=int))
    if ac_solution.generator_q_total is not None:
        generator_indices: IntVec = map_original_indices(nc.generator_data.original_idx,
                                                          problem.nc.generator_data.original_idx)
        results.gen_q_total[generator_indices] = ac_solution.generator_q_total
    else:
        pass
    results.voltage_dc[problem.dc_bus_indices] = problem.voltage_dc
    # Phase A also carries scalar DC voltage for consumers of legacy voltage arrays.
    results.voltage_A[problem.dc_bus_indices] = problem.voltage_dc
    branch: IntVec = problem.dc_branch_indices
    f: IntVec = problem.dc_bus_lookup[nc.passive_branch_data.F[branch]]
    t: IntVec = problem.dc_bus_lookup[nc.passive_branch_data.T[branch]]
    vf: Vec = problem.voltage_dc[f]
    vt: Vec = problem.voltage_dc[t]
    conductance: Vec = 1.0 / nc.passive_branch_data.R[branch]
    half_shunt: Vec = nc.passive_branch_data.G[branch] / 2.0
    tap_f: Vec = nc.passive_branch_data.virtual_tap_f[branch] * nc.active_branch_data.tap_module[branch]
    tap_t: Vec = nc.passive_branch_data.virtual_tap_t[branch]
    current_f: Vec = (conductance + half_shunt) * vf / tap_f ** 2 - conductance * vt / (tap_f * tap_t)
    current_t: Vec = (conductance + half_shunt) * vt / tap_t ** 2 - conductance * vf / (tap_f * tap_t)
    results.If_dc[branch] = current_f
    results.It_dc[branch] = current_t
    results.Sf_dc[branch] = vf * current_f * nc.Sbase
    results.St_dc[branch] = vt * current_t * nc.Sbase
    results.losses_dc[branch] = results.Sf_dc[branch] + results.St_dc[branch]
    rates: Vec = nc.passive_branch_data.rates[branch]
    results.loading_dc[branch] = np.divide(results.Sf_dc[branch], rates,
                                           out=np.full(len(branch), np.nan), where=rates != 0.0)
    results.If_A[branch] = current_f
    results.It_A[branch] = current_t
    results.Sf_A[branch] = results.Sf_dc[branch]
    results.St_A[branch] = results.St_dc[branch]
    results.losses_A[branch] = results.losses_dc[branch]
    results.loading_A[branch] = results.loading_dc[branch]
    # The converter terminal powers use the balanced solver's entering-current convention.
    cv: IntVec = problem.dc_converter_indices
    positive: IntVec = problem.dc_bus_lookup[nc.converter_data.F[cv]]
    negative_bus: IntVec = nc.converter_data.F_dcn[cv]
    has_return: BoolVec = negative_bus >= 0
    negative_voltage: Vec = np.zeros(len(cv))
    negative_voltage[has_return] = problem.voltage_dc[problem.dc_bus_lookup[negative_bus[has_return]]]
    results.If_vsc[cv] = problem.converter_current
    results.Pfp_vsc[cv] = problem.voltage_dc[positive] * problem.converter_current * nc.Sbase
    results.Pfn_vsc[cv] = -negative_voltage * problem.converter_current * nc.Sbase
    results.Vdc_vsc[cv] = problem.voltage_dc[positive] - negative_voltage
    dc_bus_power: Vec = np.zeros(nc.nbus)
    np.add.at(dc_bus_power, nc.passive_branch_data.F[branch], results.Sf_dc[branch])
    np.add.at(dc_bus_power, nc.passive_branch_data.T[branch], results.St_dc[branch])
    np.add.at(dc_bus_power, nc.converter_data.F[cv], results.Pfp_vsc[cv])
    np.add.at(dc_bus_power, negative_bus[has_return], results.Pfn_vsc[cv[has_return]])
    results.Sbus_A[problem.dc_bus_indices] = dc_bus_power[problem.dc_bus_indices]
    phase_indices: np.ndarray = problem.bus_lookup[4 * problem.ac_buses[:, None] + np.arange(1, 4)]
    phase_voltage: np.ndarray = problem.V[phase_indices]
    phase_current: np.ndarray = converter_positive_sequence_currents(
        phase_voltage, problem.active_ac + 1j * problem.reactive_ac)
    phase_power: np.ndarray = phase_voltage * phase_current.conj() * (nc.Sbase / 3.0)
    results.It_vsc_A[cv], results.It_vsc_B[cv], results.It_vsc_C[cv] = phase_current.T
    results.St_vsc_A[cv], results.St_vsc_B[cv], results.St_vsc_C[cv] = phase_power.T
    results.losses_vsc[cv] = problem.active_ac * nc.Sbase + results.Pfp_vsc[cv] + results.Pfn_vsc[cv]
    rate: Vec = nc.converter_data.rates[cv] / nc.Sbase
    results.loading_vsc[cv] = np.divide(np.abs(phase_current[:, 0]), rate,
                                         out=np.full(len(cv), np.nan), where=rate != 0.0)
    if len(problem.lcc_indices) > 0:
        lcc_indices: IntVec = cv[problem.lcc_indices]
        results.lcc_firing_angle[lcc_indices] = problem.alpha
        results.lcc_overlap_angle[lcc_indices] = problem.overlap
    else:
        pass
    report: ConvergenceReport = ConvergenceReport()
    report.add(method=SolverType.NR, converged=converged, error=error, elapsed=elapsed, iterations=iterations)
    results.convergence_reports.append(report)
    return results


def multi_island_pf_nc_3ph(nc: NumericalCircuit,
                           options: PowerFlowOptions,
                           logger: Logger | None = None,
                           V_guess: Union[CxVec, None] = None,
                           Sbus_input: Union[CxVec, None] = None) -> PowerFlowResults3Ph:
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

    if np.any(nc.converter_data.active):
        if options.solver_type not in (SolverType.NR, SolverType.LM, SolverType.PowellDogLeg):
            raise ValueError("Coupled three-phase AC/DC currently supports NR, LM, and PowellDogLeg solvers")
        elif options.distributed_slack:
            raise ValueError("Distributed slack is not yet supported for coupled AC/DC")
        else:
            start: float = perf_counter()
            coupled: PfFullAcDc3Ph = compile_coupled_acdc_3ph(
                nc, options, logger, voltage_guess=V_guess, bus_power=Sbus_input)
            converged, error, iterations = solve_coupled_acdc_3ph(coupled, options, logger)
            results: PowerFlowResults3Ph = coupled_acdc_results(
                nc, coupled, converged, error, iterations, perf_counter() - start)
    else:
        results = __multi_island_pf_nc_limited_support_3ph(
            nc=nc,
            options=options,
            logger=logger,
            V_guess=V_guess,
            Sbus_input=Sbus_input,
        )

    # Restore the voltage of buses represented by another bus after reducing ideal links.
    if nc.topology_performed:
        results.voltage_N = nc.propagate_bus_result(results.voltage_N)
        results.voltage_A = nc.propagate_bus_result(results.voltage_A)
        results.voltage_B = nc.propagate_bus_result(results.voltage_B)
        results.voltage_C = nc.propagate_bus_result(results.voltage_C)
        results.voltage_dc = nc.propagate_bus_result(results.voltage_dc)
    else:
        pass

    # do the reactive power partition and store the values
    # __split_reactive_power_into_devices(nc=nc, Qbus=results.Sbus.imag, results=results)

    return results


def multi_island_pf_3ph(multi_circuit: MultiCircuit,
                        options: PowerFlowOptions,
                        opf_results: VALID_OPF_RESULTS | None = None,
                        t: Union[int, None] = None,
                        logger: Logger = Logger(),
                        bus_dict: Union[Dict[Bus, int], None] = None,
                        areas_dict: Union[Dict[Area, int], None] = None,
                        scn_idx: int = 0) -> PowerFlowResults3Ph:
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
    :return: PowerFlowResults instance
    """

    nc = compile_numerical_circuit_at(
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
        fill_three_phase=True
    )

    res = multi_island_pf_nc_3ph(nc=nc, options=options, logger=logger)

    return res
