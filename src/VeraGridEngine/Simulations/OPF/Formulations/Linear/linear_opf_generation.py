# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union
import numpy as np

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Aggregation.inter_aggregation_info import InterAggregationInfo
from VeraGridEngine.DataStructures.generator_data import GeneratorData
from VeraGridEngine.basic_structures import Logger, Vec, IntVec, DateVec, Mat
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel
from VeraGridEngine.Simulations.LinearFactors.linear_analysis import LinearMultiContingency
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    BusVars,
    GenerationVars,
    get_time_increment_hours,
    get_min_time_window,
)


def add_generator_ramp_constraints(local_t: int,
                                   k: int,
                                   Sbase: float,
                                   time_array: DateVec,
                                   gen_data_t: GeneratorData,
                                   gen_vars: "GenerationVars",
                                   prob: LpModel,
                                   logger: Logger) -> None:
    """
    Add symmetric generator ramp constraints using positive ramp-up/ramp-down limits.
    """
    dt = get_time_increment_hours(time_array, local_t)

    ramp_up = gen_data_t.ramp_up[k]
    if 0.0 < ramp_up < gen_data_t.pmax[k]:
        prob.add_cst(
            gen_vars.p[local_t, k] - gen_vars.p[local_t - 1, k] <= ramp_up / Sbase * dt,
            name=f"ramp_up_{local_t}_{k}"
        )

    ramp_down = gen_data_t.ramp_down[k]
    if 0.0 < ramp_down < gen_data_t.pmax[k]:
        prob.add_cst(
            gen_vars.p[local_t - 1, k] - gen_vars.p[local_t, k] <= ramp_down / Sbase * dt,
            name=f"ramp_dwn_{local_t}_{k}"
        )


def add_generator_piecewise_quadratic_variable_cost(local_t: int,
                                                    k: int,
                                                    Sbase: float,
                                                    gen_data_t: GeneratorData,
                                                    gen_vars: "GenerationVars",
                                                    prob: LpModel,
                                                    producing_var: LpVar | int | float | None = None,
                                                    segment_count: int = 4) -> LpExp | float:
    """
    Add a piecewise-linear approximation of one generator quadratic variable cost.

    The helper approximates ``cost_2 * p^2 + cost_1 * p`` with an incremental
    convex envelope over ``[0, pmax]``. This keeps the formulation linear/MIP
    while activating the otherwise-unused ``cost_2`` coefficient.

    :param local_t: Local time index.
    :param k: Generator index.
    :param Sbase: System base power in MVA.
    :param gen_data_t: Generator data container.
    :param gen_vars: Generator variable container.
    :param prob: Linear/MIP model instance.
    :param producing_var: Commitment/on-off indicator used to disable segments when the unit is off.
    :param segment_count: Number of linear segments for the approximation.
    :return: Linear expression representing the approximated variable cost.
    """
    quadratic_cost: float = gen_data_t.cost_2[k]
    max_power: float = gen_data_t.pmax[k]
    linear_cost: float = gen_data_t.cost_1[k]

    if quadratic_cost == 0.0:
        return linear_cost * gen_vars.p[local_t, k]
    else:
        if max_power <= 0.0 or gen_data_t.pmin[k] < 0.0 or segment_count <= 0:
            return (quadratic_cost * max_power + linear_cost) * gen_vars.p[local_t, k]

    block_count: int = int(segment_count)
    block_width_mw: float = max_power / block_count
    approximated_cost: LpExp | float = 0.0
    block_vars: list[LpVar] = list()

    # Split the generator dispatch into fixed-width blocks so the objective remains linear.
    for block_idx in range(block_count):
        block_var: LpVar = prob.add_var(
            lb=0.0,
            ub=block_width_mw / Sbase,
            name=f"gen_quad_block_{local_t}_{k}_{block_idx}"
        )
        block_vars.append(block_var)

        if producing_var is not None:
            prob.add_cst(
                cst=block_var <= (block_width_mw / Sbase) * producing_var,
                name=f"gen_quad_block_cap_{local_t}_{k}_{block_idx}"
            )

        left_power: float = block_idx * block_width_mw
        right_power: float = (block_idx + 1) * block_width_mw

        # Use secant slopes so the approximation matches the quadratic curve at breakpoints.
        left_cost: float = quadratic_cost * left_power * left_power + linear_cost * left_power
        right_cost: float = quadratic_cost * right_power * right_power + linear_cost * right_power
        slope: float = (right_cost - left_cost) / block_width_mw
        approximated_cost += slope * block_var

    # Tie the block decomposition to the physical dispatch variable.
    prob.add_cst(
        cst=prob.sum(block_vars) == gen_vars.p[local_t, k],
        name=f"gen_quad_balance_{local_t}_{k}"
    )

    return approximated_cost


def get_generator_cost_expression(local_t: int,
                                  k: int,
                                  Sbase: float,
                                  gen_data_t: GeneratorData,
                                  gen_vars: "GenerationVars",
                                  prob: LpModel,
                                  use_glsk_as_cost: bool,
                                  quadratic_costs: bool,
                                  producing_var: LpVar | int | float | None = None,
                                  starting_up_var: LpVar | int | float | None = None,
                                  shutting_down_var: LpVar | int | float | None = None) -> LpExp | float:
    """
    Build the full operating-cost expression for one generator at one time step.

    This helper centralizes the generator operating-cost assembly so the callers
    only decide which commitment variables exist in their formulation. The
    production term can stay purely linear, use GLSK weights, or use the
    piecewise-linear quadratic approximation.

    :param local_t: Local time index.
    :param k: Generator index.
    :param Sbase: System base power in MVA.
    :param gen_data_t: Generator data container.
    :param gen_vars: Generator variable container.
    :param prob: Linear/MIP model instance.
    :param use_glsk_as_cost: Use GLSK participation factors instead of generator costs.
    :param quadratic_costs: Enable the piecewise-linear quadratic cost approximation.
    :param producing_var: Commitment/on-off variable when a no-load term should be commitment-dependent.
    :param starting_up_var: Optional startup indicator.
    :param shutting_down_var: Optional shutdown indicator.
    :return: Linear expression representing the operating cost.
    """
    cost_expression: LpExp | float = 0.0

    if use_glsk_as_cost:
        cost_expression += gen_data_t.shift_key[k] * gen_vars.p[local_t, k]
    else:
        if quadratic_costs:
            cost_expression += add_generator_piecewise_quadratic_variable_cost(
                local_t=local_t,
                k=k,
                Sbase=Sbase,
                gen_data_t=gen_data_t,
                gen_vars=gen_vars,
                prob=prob,
                producing_var=producing_var
            )
        else:
            cost_expression += gen_data_t.cost_1[k] * gen_vars.p[local_t, k]

        if producing_var is None:
            cost_expression += gen_data_t.cost_0[k]
        else:
            cost_expression += gen_data_t.cost_0[k] * producing_var

        if starting_up_var is not None and gen_data_t.startup_cost[k] != 0.0:
            cost_expression += gen_data_t.startup_cost[k] * starting_up_var

        if shutting_down_var is not None and gen_data_t.shut_down_cost[k] != 0.0:
            cost_expression += gen_data_t.shut_down_cost[k] * shutting_down_var

    return cost_expression


def build_area_spinning_reserve_requirement_matrix(grid: MultiCircuit,
                                                   time_indices: list[int | None],
                                                   scn_idx: int) -> Mat:
    """
    Build the time-area spinning reserve requirement matrix in MW.

    :param grid: MultiCircuit instance.
    :param time_indices: Global time indices, or ``None`` for snapshot runs.
    :param scn_idx: Stochastic scenario column to read.
    :return: Dense matrix with shape ``(nt, n_areas)`` in MW.
    """
    nt = len(time_indices)
    n_areas = len(grid.areas)
    matrix = np.zeros((nt, n_areas), dtype=float)

    for local_t_idx, global_t_idx in enumerate(time_indices):
        for area_idx, area in enumerate(grid.areas):
            matrix[local_t_idx, area_idx] = area.get_spinning_reserve_requirement_at(
                global_t_idx, scn_idx=scn_idx)

    return matrix


def add_area_spinning_reserve_formulation(local_t: int,
                                          Sbase: float,
                                          gen_data_t: GeneratorData,
                                          gen_vars: GenerationVars,
                                          prob: LpModel,
                                          area_generator_indices: list[IntVec],
                                          area_requirements_mw: Vec) -> None:
    """
    Add area spinning reserve variables and constraints for one time step.

    :param local_t: Local time index.
    :param Sbase: Base power.
    :param gen_data_t: Generator data for the current compiled circuit.
    :param gen_vars: Generator LP variables.
    :param prob: LP model.
    :param area_generator_indices: Dispatchable active generator indices grouped by area.
    :param area_requirements_mw: Reserve requirement per area in MW.
    :return: None.
    """
    for area_idx, generator_indices in enumerate(area_generator_indices):

        for gen_idx in generator_indices:
            gen_vars.reserve[local_t, gen_idx] = prob.add_var(
                lb=0.0,
                ub=gen_data_t.pmax[gen_idx] / Sbase,
                name=f"gen_reserve_{local_t}_{area_idx}_{gen_idx}"
            )

            producing_var = gen_vars.producing[local_t, gen_idx]
            if isinstance(producing_var, (int, float, np.integer, np.floating)):
                if float(producing_var) == 0.0:
                    producing_var = 1
                else:
                    pass
            else:
                pass

            prob.add_cst(
                cst=(gen_vars.reserve[local_t, gen_idx] <=
                     (gen_data_t.pmax[gen_idx] / Sbase) * producing_var - gen_vars.p[local_t, gen_idx]),
                name=f"gen_reserve_headroom_{local_t}_{area_idx}_{gen_idx}"
            )

        if area_requirements_mw[area_idx] > 0.0:
            area_reserve_sum = sum(gen_vars.reserve[local_t, gen_idx] for gen_idx in generator_indices)
            prob.add_cst(
                cst=area_reserve_sum >= area_requirements_mw[area_idx] / Sbase,
                name=f"area_spinning_reserve_{local_t}_{area_idx}"
            )
        else:
            pass


def get_contingency_flow_with_filter(multi_contingency: LinearMultiContingency,
                                     base_flow: Vec,
                                     injections: Union[None, Vec],
                                     threshold: float,
                                     m: int) -> LpExp:
    """
    Get contingency flow
    :param multi_contingency: MultiContingency object
    :param base_flow: Base branch flows (nbranch)
    :param injections: Bus injections increments (nbus)
    :param threshold: threshold to filter contingency elements
    :param m: branch monitor index (int)
    :return: New flows (nbranch)
    """

    res = base_flow[m] + 0

    if len(multi_contingency.branch_indices):
        for i, c in enumerate(multi_contingency.branch_indices):
            if abs(multi_contingency.mlodf_factors[m, i]) >= threshold:
                res += multi_contingency.mlodf_factors[m, i] * base_flow[c]

    if len(multi_contingency.bus_indices):
        for i, c in enumerate(multi_contingency.bus_indices):
            if abs(multi_contingency.compensated_ptdf_factors[m, i]) >= threshold:
                res += multi_contingency.compensated_ptdf_factors[m, i] * multi_contingency.injections_factor[i] * \
                       injections[c]

    return res


def add_linear_simple_generation_formulation(local_t: Union[int, None],
                                             Sbase: float,
                                             time_array: DateVec,
                                             bus_vars: BusVars,
                                             gen_data_t: GeneratorData,
                                             gen_vars: GenerationVars,
                                             prob: LpModel,
                                             ramp_constraints: bool,
                                             consider_time_up_down: bool,
                                             area_spinning_reserve: bool,
                                             quadratic_costs: bool,
                                             skip_generation_limits: bool,
                                             use_glsk_as_cost: bool,
                                             logger: Logger) -> LpExp | float:
    """
    Add MIP generation formulation
    :param local_t: time step
    :param Sbase: base power (100 MVA)
    :param time_array: complete time array
    :param bus_vars: BusVars
    :param gen_data_t: GeneratorData structure
    :param gen_vars: GenerationVars structure
    :param prob: LpModel
    :param ramp_constraints: formulate ramp constraints?
    :param consider_time_up_down: consider time up/down?
    :param area_spinning_reserve: area spinning reserve?
    :param quadratic_costs: enable the piecewise-linear quadratic cost approximation?
    :param skip_generation_limits: skip the generation limits?
    :param use_glsk_as_cost: if true, the GLSK values are used instead of the traditional costs
    :param logger: Logger object
    :return objective function
    """
    f_obj = 0.0

    # add generation stuff
    for k in range(gen_data_t.nelm):

        gen_vars.cost[local_t, k] = 0.0
        bus_idx = gen_data_t.bus_idx[k]
        # nodal_cap_condition = gen_data_t.bus_idx[k] not in vd if nodal_capacity_active else True

        if gen_data_t.active[k] and bus_idx > -1:

            if gen_data_t.dispatchable[k]:

                # declare active power var (limits will be applied later)
                gen_vars.p[local_t, k] = prob.add_var(-1e20, 1e20, f"gen_p_{local_t}_{k}")

                # NOTE: Must run is the same as this, so we skip it
                if gen_data_t.must_run[k]:
                    logger.add_warning(
                        msg="Must run has no further effects since unit commitment is deactivated",
                        device_class="Generator",
                        device=gen_data_t.names[k]
                    )

                gen_vars.cost[local_t, k] += get_generator_cost_expression(
                    local_t=local_t,
                    k=k,
                    Sbase=Sbase,
                    gen_data_t=gen_data_t,
                    gen_vars=gen_vars,
                    prob=prob,
                    use_glsk_as_cost=use_glsk_as_cost,
                    quadratic_costs=quadratic_costs
                )

                if not skip_generation_limits:
                    prob.set_var_bounds(var=gen_vars.p[local_t, k],
                                        lb=gen_data_t.pmin[k] / Sbase,
                                        ub=gen_data_t.pmax[k] / Sbase)

                # add the ramp constraints
                if ramp_constraints and local_t > 0 and not skip_generation_limits:
                    add_generator_ramp_constraints(local_t=local_t,
                                                   k=k,
                                                   Sbase=Sbase,
                                                   time_array=time_array,
                                                   gen_data_t=gen_data_t,
                                                   gen_vars=gen_vars,
                                                   prob=prob,
                                                   logger=logger)

            else:

                # NOTE: it is NOT dispatchable
                p = gen_data_t.p[k] / Sbase

                # the generator is not dispatchable at time step
                if p > 0:

                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p - gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                elif p < 0:
                    # the negative sign is because P is already negative here, to make it positive
                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=-p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p + gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                else:
                    # the generation value is exactly zero
                    prob.set_var_bounds(var=gen_vars.p[local_t, k], lb=0.0, ub=0.0)

                gen_vars.producing[local_t, k] = 1
                gen_vars.shutting_down[local_t, k] = 0
                gen_vars.starting_up[local_t, k] = 0

                if gen_data_t.must_run[k]:
                    logger.add_warning("Ignoring must run, because it is not dispatchable",
                                       device_class="Generator",
                                       device=gen_data_t.names[k])

                gen_vars.cost[local_t, k] += get_generator_cost_expression(
                    local_t=local_t,
                    k=k,
                    Sbase=Sbase,
                    gen_data_t=gen_data_t,
                    gen_vars=gen_vars,
                    prob=prob,
                    use_glsk_as_cost=use_glsk_as_cost,
                    quadratic_costs=quadratic_costs
                )

            # add to the balance
            bus_vars.Pbalance[local_t, bus_idx] += gen_vars.p[local_t, k]

            # add to the net injections
            bus_vars.Pinj[local_t, bus_idx] += gen_vars.p[local_t, k]

            # add to the generation injections in case of inter-area
            bus_vars.Pgen[local_t, bus_idx] += gen_vars.p[local_t, k]

        else:
            # the generator is not available at time step
            gen_vars.p[local_t, k] = 0.0  # there has not been any variable assigned to p[t, k] at this point

        # add to the objective function the total cost of the generator
        f_obj += gen_vars.cost[local_t, k]

    return f_obj


def add_linear_generation_expansion_planning_formulation(local_t: Union[int, None],
                                                         Sbase: float,
                                                         time_array: DateVec,
                                                         bus_vars: BusVars,
                                                         gen_data_t: GeneratorData,
                                                         gen_vars: GenerationVars,
                                                         prob: LpModel,
                                                         ramp_constraints: bool,
                                                         quadratic_costs: bool,
                                                         skip_generation_limits: bool,
                                                         use_glsk_as_cost: bool,
                                                         logger: Logger) -> LpExp | float:
    """
    Add MIP generation formulation
    :param local_t: time step
    :param Sbase: base power (100 MVA)
    :param time_array: complete time array
    :param bus_vars: BusVars
    :param gen_data_t: GeneratorData structure
    :param gen_vars: GenerationVars structure
    :param prob: LpModel
    :param ramp_constraints: formulate ramp constraints?
    :param quadratic_costs: enable the piecewise-linear quadratic cost approximation?
    :param skip_generation_limits: skip the generation limits?
    :param use_glsk_as_cost: if true, the GLSK values are used instead of the traditional costs
    :param logger: Logger object
    :return objective function
    """
    f_obj = 0.0

    if time_array is not None:
        if len(time_array) > 0:
            year = time_array[local_t].year - time_array[0].year
        else:
            year = 0
    else:
        year = 0

    # add generation stuff
    for k in range(gen_data_t.nelm):

        gen_vars.cost[local_t, k] = 0.0
        bus_idx = gen_data_t.bus_idx[k]
        # nodal_cap_condition = gen_data_t.bus_idx[k] not in vd if nodal_capacity_active else True

        if gen_data_t.active[k] and bus_idx > -1:

            if gen_data_t.dispatchable[k]:

                # declare active power var (limits will be applied later)
                gen_vars.p[local_t, k] = prob.add_var(-1e20, 1e20, f"gen_p_{local_t}_{k}")

                # NOTE: Must run is the same as this, so we skip it
                if gen_data_t.must_run[k]:
                    logger.add_warning(
                        msg="Must run has no further effects since unit commitment is deactivated",
                        device_class="Generator",
                        device=gen_data_t.names[k]
                    )

                gen_vars.cost[local_t, k] += get_generator_cost_expression(
                    local_t=local_t,
                    k=k,
                    Sbase=Sbase,
                    gen_data_t=gen_data_t,
                    gen_vars=gen_vars,
                    prob=prob,
                    use_glsk_as_cost=use_glsk_as_cost,
                    quadratic_costs=quadratic_costs
                )

                if not skip_generation_limits:
                    prob.set_var_bounds(var=gen_vars.p[local_t, k],
                                        lb=gen_data_t.pmin[k] / Sbase,
                                        ub=gen_data_t.pmax[k] / Sbase)

                # add the ramp constraints
                if ramp_constraints and local_t > 0 and not skip_generation_limits:
                    add_generator_ramp_constraints(local_t=local_t,
                                                   k=k,
                                                   Sbase=Sbase,
                                                   time_array=time_array,
                                                   gen_data_t=gen_data_t,
                                                   gen_vars=gen_vars,
                                                   prob=prob,
                                                   logger=logger)

                # Generation Expansion Planning
                if gen_data_t.is_candidate[k]:

                    money_factor = np.power(1.0 + gen_data_t.discount_rate[k] / 100.0, year)

                    # declare the investment binary
                    gen_vars.invested[local_t, k] = prob.add_int(lb=0, ub=1, name=f"Ig_{local_t}_{k}")

                    # add the investment cost to the objective
                    f_obj += gen_vars.invested[local_t, k] * (gen_data_t.pmax[k] / Sbase) * gen_data_t.capex[
                        k] * money_factor

                    if local_t > 0:
                        # installation persistence
                        prob.add_cst(
                            gen_vars.invested[local_t - 1, k] <= gen_vars.invested[local_t, k],
                            name=f"persist_{local_t}_{k}"
                        )

                    # maximum production constraint
                    prob.add_cst(gen_vars.p[local_t, k] <= (gen_data_t.pmax[k] / Sbase) * gen_vars.invested[local_t, k],
                                 name=f"max_prod_{local_t}_{k}")
                else:
                    # is invested for already
                    gen_vars.invested[local_t, k] = 1

            else:

                # NOTE: it is NOT dispatchable
                p = gen_data_t.p[k] / Sbase

                # the generator is not dispatchable at time step
                if p > 0:

                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p - gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                elif p < 0:
                    # the negative sign is because P is already negative here, to make it positive
                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=-p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p + gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                else:
                    # the generation value is exactly zero
                    prob.set_var_bounds(var=gen_vars.p[local_t, k], lb=0.0, ub=0.0)

                gen_vars.producing[local_t, k] = 1
                gen_vars.shutting_down[local_t, k] = 0
                gen_vars.starting_up[local_t, k] = 0

                if gen_data_t.must_run[k]:
                    logger.add_warning("Ignoring must run, because it is not dispatchable",
                                       device_class="Generator",
                                       device=gen_data_t.names[k])

                gen_vars.cost[local_t, k] += get_generator_cost_expression(
                    local_t=local_t,
                    k=k,
                    Sbase=Sbase,
                    gen_data_t=gen_data_t,
                    gen_vars=gen_vars,
                    prob=prob,
                    use_glsk_as_cost=use_glsk_as_cost,
                    quadratic_costs=quadratic_costs
                )

            # add to the balance
            bus_vars.Pbalance[local_t, bus_idx] += gen_vars.p[local_t, k]

            # add to the generation injections in case of inter-area
            bus_vars.Pgen[local_t, bus_idx] += gen_vars.p[local_t, k]

        else:
            # the generator is not available at time step
            gen_vars.p[local_t, k] = 0.0  # there has not been any variable assigned to p[t, k] at this point

        # add to the objective function the total cost of the generator
        f_obj += gen_vars.cost[local_t, k]

    return f_obj


def add_linear_generation_unit_commitment_formulation(
        local_t: Union[int, None],
        Sbase: float,
        time_array: DateVec,
        bus_vars: BusVars,
        gen_data_t: GeneratorData,
        gen_vars: GenerationVars,
        prob: LpModel,
        ramp_constraints: bool,
        consider_time_up_down: bool,
        area_spinning_reserve: bool,
        quadratic_costs: bool,
        skip_generation_limits: bool,
        use_glsk_as_cost: bool,
        logger: Logger) -> LpExp | float:
    """
    Add MIP generation formulation
    :param local_t: time step
    :param Sbase: base power (100 MVA)
    :param time_array: complete time array
    :param bus_vars: BusVars
    :param gen_data_t: GeneratorData structure
    :param gen_vars: GenerationVars structure
    :param prob: LpModel
    :param ramp_constraints: formulate ramp constraints?
    :param consider_time_up_down: consider time up/down?
    :param area_spinning_reserve: area spinning reserve?
    :param quadratic_costs: enable the piecewise-linear quadratic cost approximation?
    :param skip_generation_limits: skip the generation limits?
    :param use_glsk_as_cost: if true, the GLSK values are used instead of the traditional costs
    :param logger: Logger object
    :return objective function
    """
    f_obj = 0.0

    # add generation stuff
    for k in range(gen_data_t.nelm):

        gen_vars.cost[local_t, k] = 0.0
        bus_idx = gen_data_t.bus_idx[k]
        # nodal_cap_condition = gen_data_t.bus_idx[k] not in vd if nodal_capacity_active else True

        if gen_data_t.active[k] and bus_idx > -1:

            if gen_data_t.dispatchable[k]:

                # declare active power var (limits will be applied later)
                gen_vars.p[local_t, k] = prob.add_var(-1e20, 1e20, f"gen_p_{local_t}_{k}")

                if gen_data_t.must_run[k]:
                    # NOTE: Unit commitment is incompatible with "must run"

                    logger.add_warning("Unit commitment overridden by must run",
                                       device_class="Generator",
                                       device=gen_data_t.names[k])

                    gen_vars.cost[local_t, k] += get_generator_cost_expression(
                        local_t=local_t,
                        k=k,
                        Sbase=Sbase,
                        gen_data_t=gen_data_t,
                        gen_vars=gen_vars,
                        prob=prob,
                        use_glsk_as_cost=use_glsk_as_cost,
                        quadratic_costs=quadratic_costs
                    )

                    if not skip_generation_limits:
                        prob.set_var_bounds(var=gen_vars.p[local_t, k],
                                            lb=gen_data_t.pmin[k] / Sbase,
                                            ub=gen_data_t.pmax[k] / Sbase)
                else:
                    # declare unit commitment vars
                    gen_vars.starting_up[local_t, k] = prob.add_bin(f"gen_starting_up_{local_t}_{k}")
                    gen_vars.producing[local_t, k] = prob.add_bin(f"gen_producing_{local_t}_{k}")
                    gen_vars.shutting_down[local_t, k] = prob.add_bin(f"gen_shutting_down_{local_t}_{k}")

                    gen_vars.cost[local_t, k] += get_generator_cost_expression(
                        local_t=local_t,
                        k=k,
                        Sbase=Sbase,
                        gen_data_t=gen_data_t,
                        gen_vars=gen_vars,
                        prob=prob,
                        use_glsk_as_cost=use_glsk_as_cost,
                        quadratic_costs=quadratic_costs,
                        producing_var=gen_vars.producing[local_t, k],
                        starting_up_var=gen_vars.starting_up[local_t, k],
                        shutting_down_var=gen_vars.shutting_down[local_t, k]
                    )

                    # power boundaries of the generator
                    if not skip_generation_limits:
                        prob.add_cst(
                            cst=gen_vars.p[local_t, k] >= (
                                    gen_data_t.pmin[k] / Sbase * gen_vars.producing[local_t, k]),
                            name=f"gen_geq_Pmin_{local_t}_{k}"
                        )
                        prob.add_cst(
                            cst=gen_vars.p[local_t, k] <= (
                                    gen_data_t.pmax[k] / Sbase * gen_vars.producing[local_t, k]),
                            name=f"gen_leq_Pmax_{local_t}_{k}"
                        )

                    if local_t is not None:
                        if local_t == 0:
                            # NOTE: Here, gen_data_t.active[k] represents the producing state at t-1
                            prob.add_cst(
                                cst=gen_vars.starting_up[local_t, k] - gen_vars.shutting_down[local_t, k] ==
                                    gen_vars.producing[local_t, k] - float(gen_data_t.active[k]),
                                name=f"binary_alg1_{local_t}_{k}"
                            )
                            prob.add_cst(
                                cst=gen_vars.starting_up[local_t, k] + gen_vars.shutting_down[local_t, k] <= 1,
                                name=f"binary_alg2_{local_t}_{k}"
                            )
                        else:
                            prob.add_cst(
                                cst=(gen_vars.starting_up[local_t, k] - gen_vars.shutting_down[local_t, k] ==
                                     gen_vars.producing[local_t, k] - gen_vars.producing[local_t - 1, k]),
                                name=f"binary_alg3_{local_t}_{k}"
                            )
                            prob.add_cst(
                                cst=gen_vars.starting_up[local_t, k] + gen_vars.shutting_down[local_t, k] <= 1,
                                name=f"binary_alg4_{local_t}_{k}"
                            )

                    if consider_time_up_down and local_t is not None:
                        up_window = get_min_time_window(time_array, local_t, gen_data_t.min_time_up[k])
                        if up_window:
                            prob.add_cst(
                                cst=sum(gen_vars.starting_up[tau, k] for tau in up_window) <= gen_vars.producing[
                                    local_t, k],
                                name=f"gen_min_up_{local_t}_{k}"
                            )

                        down_window = get_min_time_window(time_array, local_t, gen_data_t.min_time_down[k])
                        if down_window:
                            prob.add_cst(
                                cst=(sum(gen_vars.shutting_down[tau, k] for tau in down_window)
                                     <= 1 - gen_vars.producing[local_t, k]),
                                name=f"gen_min_down_{local_t}_{k}"
                            )

                # add the ramp constraints
                if ramp_constraints and local_t > 0 and not skip_generation_limits:
                    add_generator_ramp_constraints(local_t=local_t,
                                                   k=k,
                                                   Sbase=Sbase,
                                                   time_array=time_array,
                                                   gen_data_t=gen_data_t,
                                                   gen_vars=gen_vars,
                                                   prob=prob,
                                                   logger=logger)

            else:

                # NOTE: it is NOT dispatchable
                p = gen_data_t.p[k] / Sbase

                # the generator is not dispatchable at time step
                if p > 0:

                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p - gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                elif p < 0:
                    # the negative sign is because P is already negative here, to make it positive
                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=-p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p + gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                else:
                    # the generation value is exactly zero
                    prob.set_var_bounds(var=gen_vars.p[local_t, k], lb=0.0, ub=0.0)

                gen_vars.producing[local_t, k] = 1
                gen_vars.shutting_down[local_t, k] = 0
                gen_vars.starting_up[local_t, k] = 0

                if gen_data_t.must_run[k]:
                    logger.add_warning("Ignoring must run, because it is not dispatchable",
                                       device_class="Generator",
                                       device=gen_data_t.names[k])

                gen_vars.cost[local_t, k] += get_generator_cost_expression(
                    local_t=local_t,
                    k=k,
                    Sbase=Sbase,
                    gen_data_t=gen_data_t,
                    gen_vars=gen_vars,
                    prob=prob,
                    use_glsk_as_cost=use_glsk_as_cost,
                    quadratic_costs=quadratic_costs
                )

            # add to the balance
            bus_vars.Pbalance[local_t, bus_idx] += gen_vars.p[local_t, k]

            # add to the generation injections in case of inter-area
            bus_vars.Pgen[local_t, bus_idx] += gen_vars.p[local_t, k]

        else:
            # the generator is not available at time step
            gen_vars.p[local_t, k] = 0.0  # there has not been any variable assigned to p[t, k] at this point

        # add to the objective function the total cost of the generator
        f_obj += gen_vars.cost[local_t, k]

    return f_obj


def add_linear_generation_redispatch_formulation(local_t: Union[int, None],
                                                 Sbase: float,
                                                 bus_vars: BusVars,
                                                 gen_data_t: GeneratorData,
                                                 gen_vars: GenerationVars,
                                                 prob: LpModel,
                                                 inter_aggregation_info: InterAggregationInfo,
                                                 quadratic_costs: bool,
                                                 skip_generation_limits: bool,
                                                 use_glsk_as_cost: bool,
                                                 logger: Logger) -> LpExp | float:
    """
    Add MIP generation redispatch formulation
    the main difference is that Pg = P + dP
    dP >= 0 for generators in A1 (sending),
    dP <= 0 for generators in A2 (receiving),
    :param local_t: time step
    :param Sbase: base power (100 MVA)
    :param bus_vars: BusVars
    :param gen_data_t: GeneratorData structure
    :param gen_vars: GenerationVars structure
    :param prob: LpModel
    :param inter_aggregation_info:
    :param quadratic_costs: enable the piecewise-linear quadratic cost approximation?
    :param skip_generation_limits: skip the generation limits?
    :param use_glsk_as_cost: if true, the GLSK values are used instead of the traditional costs
    :param logger: Logger object
    :return objective function
    """
    f_obj = 0.0

    # add generation stuff
    for k in range(gen_data_t.nelm):

        gen_vars.cost[local_t, k] = 0.0
        bus_idx = gen_data_t.bus_idx[k]

        if gen_data_t.active[k] and bus_idx > -1:

            if gen_data_t.dispatchable[k]:

                p_fix = gen_data_t.p[k] / Sbase

                if inter_aggregation_info.is_from(bus_idx):
                    # declare active power var (limits will be applied later)
                    gen_vars.p[local_t, k] = prob.add_var(-1e20, 1e20, f"gen_p_{local_t}_{k}")
                    gen_vars.dp[local_t, k] = prob.add_var(0, 1e20, f"gen_dp_{local_t}_{k}")

                    prob.add_cst(
                        cst=gen_vars.p[local_t, k] == p_fix + gen_vars.dp[local_t, k],  # dp must be positive
                        name=f"gen_p_up_{local_t}_{k}"
                    )

                    # NOTE: Must run is the same as this, so we skip it
                    if gen_data_t.must_run[k]:
                        logger.add_warning(
                            msg="Must run has no further effects since unit commitment is deactivated",
                            device_class="Generator",
                            device=gen_data_t.names[k]
                        )

                    gen_vars.cost[local_t, k] += get_generator_cost_expression(
                        local_t=local_t,
                        k=k,
                        Sbase=Sbase,
                        gen_data_t=gen_data_t,
                        gen_vars=gen_vars,
                        prob=prob,
                        use_glsk_as_cost=use_glsk_as_cost,
                        quadratic_costs=quadratic_costs
                    )

                    if not skip_generation_limits:
                        prob.set_var_bounds(var=gen_vars.p[local_t, k],
                                            lb=gen_data_t.pmin[k] / Sbase,
                                            ub=gen_data_t.pmax[k] / Sbase)

                elif inter_aggregation_info.is_to(bus_idx):
                    # declare active power var (limits will be applied later)
                    gen_vars.p[local_t, k] = prob.add_var(-1e20, 1e20, f"gen_p_{local_t}_{k}")
                    gen_vars.dp[local_t, k] = prob.add_var(-1e20, 0, f"gen_dp_{local_t}_{k}")

                    prob.add_cst(
                        cst=gen_vars.p[local_t, k] == p_fix + gen_vars.dp[local_t, k],  # dp must be negative
                        name=f"gen_p_down_{local_t}_{k}"
                    )

                    # NOTE: Must run is the same as this, so we skip it
                    if gen_data_t.must_run[k]:
                        logger.add_warning(
                            msg="Must run has no further effects since unit commitment is deactivated",
                            device_class="Generator",
                            device=gen_data_t.names[k]
                        )

                    gen_vars.cost[local_t, k] += get_generator_cost_expression(
                        local_t=local_t,
                        k=k,
                        Sbase=Sbase,
                        gen_data_t=gen_data_t,
                        gen_vars=gen_vars,
                        prob=prob,
                        use_glsk_as_cost=use_glsk_as_cost,
                        quadratic_costs=quadratic_costs
                    )

                    if not skip_generation_limits:
                        prob.set_var_bounds(var=gen_vars.p[local_t, k],
                                            lb=gen_data_t.pmin[k] / Sbase,
                                            ub=gen_data_t.pmax[k] / Sbase)
                else:
                    # same as not dispatchable, but we don't add shedding
                    gen_vars.p[local_t, k] = gen_data_t.p[k] / Sbase

                # is invested for already
                gen_vars.invested[local_t, k] = 1

            else:

                # NOTE: it is NOT dispatchable
                p = gen_data_t.p[k] / Sbase

                # the generator is not dispatchable at time step
                if p > 0:

                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p - gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                elif p < 0:
                    # the negative sign is because P is already negative here, to make it positive
                    gen_vars.shedding[local_t, k] = prob.add_var(
                        lb=0, ub=-p,
                        name=f"gen_shedding_{local_t}_{k}"
                    )

                    gen_vars.p[local_t, k] = p + gen_vars.shedding[local_t, k]

                    if use_glsk_as_cost:
                        gen_vars.cost[local_t, k] += gen_data_t.shift_key[k] * gen_vars.shedding[local_t, k]
                    else:
                        gen_vars.cost[local_t, k] += gen_data_t.cost_1[k] * gen_vars.shedding[local_t, k]

                else:
                    # the generation value is exactly zero
                    prob.set_var_bounds(var=gen_vars.p[local_t, k], lb=0.0, ub=0.0)

                gen_vars.producing[local_t, k] = 1
                gen_vars.shutting_down[local_t, k] = 0
                gen_vars.starting_up[local_t, k] = 0

                if gen_data_t.must_run[k]:
                    logger.add_warning("Ignoring must run, because it is not dispatchable",
                                       device_class="Generator",
                                       device=gen_data_t.names[k])

                gen_vars.cost[local_t, k] += get_generator_cost_expression(
                    local_t=local_t,
                    k=k,
                    Sbase=Sbase,
                    gen_data_t=gen_data_t,
                    gen_vars=gen_vars,
                    prob=prob,
                    use_glsk_as_cost=use_glsk_as_cost,
                    quadratic_costs=quadratic_costs
                )

            # add to the balance
            bus_vars.Pbalance[local_t, bus_idx] += gen_vars.p[local_t, k]

            # add to the generation injections in case of inter-area
            bus_vars.Pgen[local_t, bus_idx] += gen_vars.p[local_t, k]

        else:
            # the generator is not available at time step
            gen_vars.p[local_t, k] = 0.0  # there has not been any variable assigned to p[t, k] at this point

        # add to the objective function the total cost of the generator
        f_obj += gen_vars.cost[local_t, k]

    return f_obj

