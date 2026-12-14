# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

"""
This file implements a DC-OPF for time series
That means that solves the OPF problem for a complete time series at once
"""
import os
import numpy as np
from typing import Dict, List, Union, Tuple, Callable, TYPE_CHECKING

from VeraGridEngine.IO.file_system import opf_file_path
import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.multi_circuit import MultiCircuit, FacilityDispatchGroup
from VeraGridEngine.Devices.Aggregation.inter_aggregation_info import InterAggregationInfo
from VeraGridEngine.Devices.Events.contingency_group import ContingencyGroup
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Compilers.update_data import update_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.basic_structures import Logger, Vec, IntVec, Mat
from VeraGridEngine.Utils.MIP.selected_interface import LpVar, LpExp, LpModel, get_model_instance, join, lpDot
from VeraGridEngine.Utils.MIP.pulp_interface import PulpLpModel
from VeraGridEngine.enumerations import ZonalGrouping, MIPSolvers, MIPFramework, OpfDispatchMode
from VeraGridEngine.Simulations.LinearFactors.linear_analysis import LinearAnalysis, LinearMultiContingencies
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    OpfVars,
    get_time_increment_hours,
)
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_generation import (
    build_area_spinning_reserve_requirement_matrix,
    add_area_spinning_reserve_formulation,
    add_linear_simple_generation_formulation,
    add_linear_generation_expansion_planning_formulation,
    add_linear_generation_unit_commitment_formulation,
    add_linear_generation_redispatch_formulation,
)
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_storage_and_loads import (
    add_linear_battery_formulation,
    add_facility_battery_constraints,
    add_nodal_capacity_formulation,
    add_linear_load_formulation,
)
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_network import (
    add_linear_branches_formulation,
    add_linear_branches_contingencies_formulation,
    add_linear_hvdc_formulation,
    add_linear_vsc_formulation,
    add_linear_node_balance,
    add_copper_plate_balance,
    recover_fixed_direction_prices,
)
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_hydro import (
    add_hydro_formulation,
    add_sddp_fcf_cuts_formulation,
)
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_zonal import (
    ZonalMapping,
    build_zonal_mapping,
    add_zonal_grouping_formulation,
)
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_ancillary_services import (
    add_ancillary_services_formulation,
)

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.Sddp.sddp_cut import SddpCut
    from VeraGridEngine.DataStructures.investments_modifiers import InvestmentsModifiers
else:
    pass


def run_linear_opf_ts(grid: MultiCircuit,
                      time_indices: Union[IntVec, None],
                      dispatch_mode: OpfDispatchMode = OpfDispatchMode.Normal,
                      solver_type: MIPSolvers = MIPSolvers.HIGHS,
                      zonal_grouping: ZonalGrouping = ZonalGrouping.NoGrouping,
                      skip_generation_limits: bool = False,
                      consider_contingencies: bool = False,
                      contingency_groups_used: Union[List[ContingencyGroup], None] = None,
                      ramp_constraints: bool = False,
                      consider_time_up_down: bool = False,
                      area_spinning_reserve: bool = False,
                      quadratic_costs: bool = False,
                      lodf_threshold: float = 0.001,
                      inter_aggregation_info: InterAggregationInfo | None = None,
                      energy_0: Union[Vec, None] = None,
                      fluid_level_0: Union[Vec, None] = None,
                      fcf_cuts: Union[List[SddpCut], None] = None,
                      discount_factor: float = 1.0,
                      fluid_volume_scale_m3: float = 1.0,
                      path_delay_steps: Union[Dict[int, int], IntVec, None] = None,
                      delayed_path_flows_0: Union[Mat, None] = None,
                      nodal_capacity_sign: float = 1.0,
                      capacity_nodes_idx: Union[IntVec, None] = None,
                      use_glsk_as_cost: bool = False,
                      add_losses_approximation: bool = False,
                      consider_branch_angle_limits: bool = False,
                      consider_ancillary_services: bool = False,
                      logger: Logger = Logger(),
                      progress_text: Union[None, Callable[[str], None]] = None,
                      progress_func: Union[None, Callable[[float], None]] = None,
                      verbose: int = 0,
                      robust: bool = False,
                      mip_framework: MIPFramework = MIPFramework.PuLP,
                      scn_idx: int = 0,
                      use_numerical_circuit_update: bool = True,
                      weight_time_steps: bool = False,
                      investments_modifiers: InvestmentsModifiers | None = None) -> Tuple[OpfVars, LpModel]:
    """
    Formulate linear optimal power flow
    :param investments_modifiers:
    :param grid: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param use_numerical_circuit_update: Reuse numerical data between time steps when possible.
    :param weight_time_steps: Weight operating costs by interval duration.
    :param time_indices: Time indices (in the general scheme)
    :param dispatch_mode: OpfDispatchMode
    :param solver_type: MIP solver to use
    :param zonal_grouping: Zonal grouping?
    :param skip_generation_limits: Skip the generation limits?
    :param consider_contingencies: Consider the contingencies?
    :param contingency_groups_used: List of contingency groups to use
    :param ramp_constraints: Formulate ramp constraints?
    :param consider_time_up_down: Consider the time up/down?
    :param area_spinning_reserve: Area spinning reserve?
    :param quadratic_costs: Enable the piecewise-linear quadratic cost approximation?
    :param lodf_threshold: LODF threshold value to consider contingencies
    :param inter_aggregation_info: Inter rea (or country, etc) information
    :param energy_0: Vector of initial energy for batteries (size: Number of batteries)
    :param fluid_level_0: initial fluid level of the nodes
    :param fcf_cuts: Optional SDDP future-cost-function cuts
    :param discount_factor: Discount factor applied to future-cost-function cuts
    :param fluid_volume_scale_m3: Physical m3 represented by one formulation fluid-state unit.
    :param path_delay_steps: Fluid path travel-time delay steps
    :param delayed_path_flows_0: Initial delayed fluid-path flows
    :param nodal_capacity_sign: if > 0 the generation is maximized, if < 0 the load is maximized
    :param capacity_nodes_idx: Array of bus indices to optimize their nodal capacity for
    :param use_glsk_as_cost: If true the generators use the GLSK as dispatch values
    :param add_losses_approximation: If true the distribution factors losses approximation is used
    :param consider_branch_angle_limits: If true enforce branch angle difference limits (angle_min <= theta_i - theta_j + phi_k <= angle_max)
    :param consider_ancillary_services: If true co-optimize AncillaryService reserve products
    :param logger: logger instance
    :param progress_text: Text progress callback
    :param progress_func: Numerical progress callback
    :param verbose: verbosity level
    :param robust: Robust optimization?
    :param mip_framework: MIP framework to use
    :return: OpfVars
    """
    bus_dict = {bus: i for i, bus in enumerate(grid.buses)}
    areas_dict = {elm: i for i, elm in enumerate(grid.areas)}

    if time_indices is None:
        time_indices = [None]
    else:
        if len(time_indices) > 0:
            # time indices are ok
            pass
        else:
            time_indices = [None]

    active_nodal_capacity = True
    if capacity_nodes_idx is None:
        active_nodal_capacity = False
        capacity_nodes_idx = np.zeros(0, dtype=int)

    if contingency_groups_used is None:
        contingency_groups_used = grid.get_contingency_groups()

    nt = len(time_indices) if len(time_indices) > 0 else 1
    n = grid.get_bus_number()
    nbr = grid.get_branch_number(add_vsc=False, add_hvdc=False, add_switch=True)
    ng = grid.get_generators_number()
    nb = grid.get_batteries_number()
    nl = grid.get_load_like_device_number()
    n_hvdc = grid.get_hvdc_number()
    n_vsc = grid.get_converter_number()
    n_fluid_node = grid.get_fluid_nodes_number()
    n_fluid_path = grid.get_fluid_paths_number()
    n_fluid_inj = grid.get_fluid_injection_number()

    # gather the fuels and emission rates matrices
    gen_emissions_rates_matrix = grid.get_gen_emission_rates_sparse_matrix()
    gen_fuel_rates_matrix = grid.get_gen_fuel_rates_sparse_matrix()
    gen_tech_shares_matrix = grid.get_gen_technology_connectivity_matrix()
    batt_tech_shares_matrix = grid.get_batt_technology_connectivity_matrix()
    bus_area_indices = grid.get_bus_area_indices()
    area_spinning_reserve_requirements = (
        build_area_spinning_reserve_requirement_matrix(
            grid=grid, time_indices=time_indices, scn_idx=scn_idx)
        if area_spinning_reserve else None
    )

    if dispatch_mode == OpfDispatchMode.InterAreaRedispatch:
        inter_area_branches = inter_aggregation_info.lst_br
        inter_area_hvdc = inter_aggregation_info.lst_br_hvdc
    else:
        inter_area_branches = list()
        inter_area_hvdc = list()

    # declare structures of LP vars
    n_as: int = grid.get_ancillary_service_number() if consider_ancillary_services else 0
    mip_vars = OpfVars(nt=nt, nbus=n, ng=ng, nb=nb, nl=nl,
                       nbr=nbr, n_hvdc=n_hvdc, n_vsc=n_vsc,
                       n_fluid_node=n_fluid_node,
                       n_fluid_path=n_fluid_path,
                       n_fluid_inj=n_fluid_inj,
                       n_cap_buses=len(capacity_nodes_idx),
                       n_as=n_as)

    # create the MIP problem object
    lp_model: LpModel = get_model_instance(tpe=mip_framework, solver_type=solver_type)
    logger.add_info(f"MIP Framework", value=lp_model.name)
    logger.add_info(f"MIP Solver", value=solver_type.value)

    # Facility membership is static across all modeled time steps.
    facility_groups: Dict[dev.Facility, FacilityDispatchGroup] = grid.build_facility_dispatch_groups()

    # Precompute the bus-to-zone mapping once when zonal grouping is active.
    zonal_mapping: Union[ZonalMapping, None] = None
    if zonal_grouping not in (ZonalGrouping.NoGrouping, ZonalGrouping.All):
        zonal_mapping = build_zonal_mapping(
            grid=grid,
            zonal_grouping=zonal_grouping,
            logger=logger,
        )
    else:
        pass

    # objective function
    f_obj: Union[LpExp, float] = 0.0
    weighted_objective: Union[LpExp, float] = 0.0

    nc: NumericalCircuit | None = None
    for local_t_idx, global_t_idx in enumerate(time_indices):  # use time_indices = [None] to simulate the snapshot

        if weight_time_steps:
            f_obj = 0.0
        else:
            pass

        # time indices:
        # imagine that the complete VeraGrid DB time goes from 0 to 1000
        # but, for whatever reason, time_indices is [100..200]
        # local_t_idx would go from 0..100
        # global_t_idx would go from 100..200

        # Reduction changes connectivity in place, so a reduced circuit cannot be reused.
        if not use_numerical_circuit_update or nc is None or nc.topology_performed or global_t_idx is None:
            nc = compile_numerical_circuit_at(
                circuit=grid,
                t_idx=global_t_idx,
                scn_idx=scn_idx,
                bus_dict=bus_dict,
                areas_dict=areas_dict,
                fill_gep=dispatch_mode == OpfDispatchMode.GenerationExpansionPlanning,
                consider_grounded_buses=grid.get_converter_number() > 0,
                investments_modifiers=investments_modifiers,
                logger=logger
            )
        else:
            update_numerical_circuit_at(nc=nc, circuit=grid, t_idx=global_t_idx,
                                        scn_idx=scn_idx,
                                        investments_modifiers=investments_modifiers,
                                        logger=logger)

        indices = nc.get_simulation_indices()
        area_generator_indices = (
            nc.generator_data.get_dispatchable_active_indices_per_area(
                bus_area_indices=bus_area_indices,
                area_count=len(grid.areas)
            )
            if area_spinning_reserve else None
        )

        # formulate the bus angles ---------------------------------------------------------------------------------
        for k in range(nc.bus_data.nbus):
            # we declare Vm for DC buses and Va for AC buses
            if nc.bus_data.is_dc[k]:
                mip_vars.bus_vars.Vm[local_t_idx, k] = lp_model.add_var(
                    lb=nc.bus_data.Vmin[k],
                    ub=nc.bus_data.Vmax[k],
                    name=f"Vm_{local_t_idx}_{k}"
                )
            else:
                mip_vars.bus_vars.Va[local_t_idx, k] = lp_model.add_var(
                    lb=nc.bus_data.angle_min[k],
                    ub=nc.bus_data.angle_max[k],
                    name=f"Va_{local_t_idx}_{k}"
                )

        # formulate loads ------------------------------------------------------------------------------------------
        f_obj += add_linear_load_formulation(
            t=local_t_idx,
            Sbase=nc.Sbase,
            load_data_t=nc.load_data,
            bus_vars=mip_vars.bus_vars,
            load_vars=mip_vars.load_vars,
            prob=lp_model
        )

        # formulate generation -------------------------------------------------------------------------------------

        # formulate batteries energy
        if local_t_idx == 0 and energy_0 is None:
            # declare the initial energy of the batteries
            energy_0 = nc.battery_data.soc_0 * nc.battery_data.enom  # in MWh here

        if dispatch_mode == OpfDispatchMode.Normal:

            f_obj += add_linear_simple_generation_formulation(
                local_t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                gen_data_t=nc.generator_data,
                gen_vars=mip_vars.gen_vars,
                prob=lp_model,
                ramp_constraints=ramp_constraints,
                consider_time_up_down=consider_time_up_down,
                area_spinning_reserve=area_spinning_reserve,
                quadratic_costs=quadratic_costs,
                skip_generation_limits=skip_generation_limits,
                use_glsk_as_cost=use_glsk_as_cost,
                logger=logger
            )

            f_obj += add_linear_battery_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                batt_data_t=nc.battery_data,
                batt_vars=mip_vars.batt_vars,
                prob=lp_model,
                unit_commitment=False,
                ramp_constraints=ramp_constraints,
                skip_generation_limits=skip_generation_limits,
                generation_expansion_planning=False,
                energy_0=energy_0,
                global_t=global_t_idx
            )

            if area_spinning_reserve:
                add_area_spinning_reserve_formulation(
                    local_t=local_t_idx,
                    Sbase=nc.Sbase,
                    gen_data_t=nc.generator_data,
                    gen_vars=mip_vars.gen_vars,
                    prob=lp_model,
                    area_generator_indices=area_generator_indices,
                    area_requirements_mw=area_spinning_reserve_requirements[local_t_idx, :]
                )

        elif dispatch_mode == OpfDispatchMode.UnitCommitment:

            f_obj += add_linear_generation_unit_commitment_formulation(
                local_t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                gen_data_t=nc.generator_data,
                gen_vars=mip_vars.gen_vars,
                prob=lp_model,
                ramp_constraints=ramp_constraints,
                consider_time_up_down=consider_time_up_down,
                area_spinning_reserve=area_spinning_reserve,
                quadratic_costs=quadratic_costs,
                skip_generation_limits=skip_generation_limits,
                use_glsk_as_cost=use_glsk_as_cost,
                logger=logger
            )

            f_obj += add_linear_battery_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                batt_data_t=nc.battery_data,
                batt_vars=mip_vars.batt_vars,
                prob=lp_model,
                unit_commitment=True,
                ramp_constraints=ramp_constraints,
                skip_generation_limits=skip_generation_limits,
                generation_expansion_planning=False,
                energy_0=energy_0,
                global_t=global_t_idx
            )

            if area_spinning_reserve:
                add_area_spinning_reserve_formulation(
                    local_t=local_t_idx,
                    Sbase=nc.Sbase,
                    gen_data_t=nc.generator_data,
                    gen_vars=mip_vars.gen_vars,
                    prob=lp_model,
                    area_generator_indices=area_generator_indices,
                    area_requirements_mw=area_spinning_reserve_requirements[local_t_idx, :]
                )

        elif dispatch_mode == OpfDispatchMode.NodalCapacity:
            f_obj += add_linear_simple_generation_formulation(
                local_t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                gen_data_t=nc.generator_data,
                gen_vars=mip_vars.gen_vars,
                prob=lp_model,
                ramp_constraints=ramp_constraints,
                consider_time_up_down=consider_time_up_down,
                area_spinning_reserve=area_spinning_reserve,
                quadratic_costs=quadratic_costs,
                skip_generation_limits=skip_generation_limits,
                use_glsk_as_cost=use_glsk_as_cost,
                logger=logger
            )

            f_obj += add_linear_battery_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                batt_data_t=nc.battery_data,
                batt_vars=mip_vars.batt_vars,
                prob=lp_model,
                unit_commitment=False,
                ramp_constraints=ramp_constraints,
                skip_generation_limits=skip_generation_limits,
                generation_expansion_planning=False,
                energy_0=energy_0,
                global_t=global_t_idx
            )

            if area_spinning_reserve:
                add_area_spinning_reserve_formulation(
                    local_t=local_t_idx,
                    Sbase=nc.Sbase,
                    gen_data_t=nc.generator_data,
                    gen_vars=mip_vars.gen_vars,
                    prob=lp_model,
                    area_generator_indices=area_generator_indices,
                    area_requirements_mw=area_spinning_reserve_requirements[local_t_idx, :]
                )

        elif dispatch_mode == OpfDispatchMode.GenerationExpansionPlanning:
            f_obj += add_linear_generation_expansion_planning_formulation(
                local_t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                gen_data_t=nc.generator_data,
                gen_vars=mip_vars.gen_vars,
                prob=lp_model,
                ramp_constraints=ramp_constraints,
                quadratic_costs=quadratic_costs,
                skip_generation_limits=skip_generation_limits,
                use_glsk_as_cost=use_glsk_as_cost,
                logger=logger
            )

            f_obj += add_linear_battery_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                batt_data_t=nc.battery_data,
                batt_vars=mip_vars.batt_vars,
                prob=lp_model,
                unit_commitment=False,
                ramp_constraints=ramp_constraints,
                skip_generation_limits=skip_generation_limits,
                generation_expansion_planning=True,
                energy_0=energy_0,
                global_t=global_t_idx
            )

            if area_spinning_reserve:
                add_area_spinning_reserve_formulation(
                    local_t=local_t_idx,
                    Sbase=nc.Sbase,
                    gen_data_t=nc.generator_data,
                    gen_vars=mip_vars.gen_vars,
                    prob=lp_model,
                    area_generator_indices=area_generator_indices,
                    area_requirements_mw=area_spinning_reserve_requirements[local_t_idx, :]
                )

        elif dispatch_mode == OpfDispatchMode.InterAreaRedispatch:
            f_obj += add_linear_generation_redispatch_formulation(
                local_t=local_t_idx,
                Sbase=nc.Sbase,
                bus_vars=mip_vars.bus_vars,
                gen_data_t=nc.generator_data,
                gen_vars=mip_vars.gen_vars,
                prob=lp_model,
                inter_aggregation_info=inter_aggregation_info,
                quadratic_costs=quadratic_costs,
                skip_generation_limits=skip_generation_limits,
                use_glsk_as_cost=use_glsk_as_cost,
                logger=logger
            )

            f_obj += add_linear_battery_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                time_array=grid.time_profile,
                bus_vars=mip_vars.bus_vars,
                batt_data_t=nc.battery_data,
                batt_vars=mip_vars.batt_vars,
                prob=lp_model,
                unit_commitment=False,
                ramp_constraints=ramp_constraints,
                skip_generation_limits=skip_generation_limits,
                generation_expansion_planning=False,
                energy_0=energy_0,
                global_t=global_t_idx
            )
        else:
            raise ValueError(f"dispatch mode not supported {dispatch_mode}")

        add_facility_battery_constraints(t=local_t_idx,
                                         global_t=global_t_idx,
                                         scn_idx=scn_idx,
                                         facility_groups=facility_groups,
                                         nc=nc,
                                         mip_vars=mip_vars,
                                         prob=lp_model,
                                         skip_generation_limits=skip_generation_limits)

        # formulate nodal capacity -------------------------------------------------------------------------------------
        if dispatch_mode == OpfDispatchMode.NodalCapacity:
            f_obj += add_nodal_capacity_formulation(
                t=local_t_idx,
                nodal_capacity_vars=mip_vars.nodal_capacity_vars,
                nodal_capacity_sign=nodal_capacity_sign,
                capacity_nodes_idx=capacity_nodes_idx,
                prob=lp_model
            )

        # add emissions ------------------------------------------------------------------------------------------------
        if gen_emissions_rates_matrix.shape[0] > 0:
            # amount of emissions per gas
            emissions = lpDot(gen_emissions_rates_matrix, mip_vars.gen_vars.p[local_t_idx, :])

            f_obj += lp_model.sum(emissions)

        # add fuels ----------------------------------------------------------------------------------------------------
        if gen_fuel_rates_matrix.shape[0] > 0:
            # amount of fuels
            fuels_amount = lpDot(gen_fuel_rates_matrix, mip_vars.gen_vars.p[local_t_idx, :])

            f_obj += lp_model.sum(fuels_amount)

        # --------------------------------------------------------------------------------------------------------------
        # if no zonal grouping, all the grid is considered...
        if zonal_grouping == ZonalGrouping.NoGrouping:

            # formulate hvdc -------------------------------------------------------------------------------------------
            f_obj += add_linear_hvdc_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                hvdc_data_t=nc.hvdc_data,
                hvdc_vars=mip_vars.hvdc_vars,
                bus_vars=mip_vars.bus_vars,
                prob=lp_model,
                logger=logger
            )

            # formulate vsc --------------------------------------------------------------------------------------------
            f_obj += add_linear_vsc_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                vsc_data_t=nc.converter_data,
                vsc_vars=mip_vars.vsc_vars,
                bus_vars=mip_vars.bus_vars,
                prob=lp_model,
                logger=logger
            )

            # formulate branches ---------------------------------------------------------------------------------------
            f_obj += add_linear_branches_formulation(
                t=local_t_idx,
                Sbase=nc.Sbase,
                bus_data_t=nc.bus_data,
                branch_data_t=nc.passive_branch_data,
                ctrl_branch_data_t=nc.active_branch_data,
                branch_vars=mip_vars.branch_vars,
                bus_vars=mip_vars.bus_vars,
                prob=lp_model,
                inf=1e20,
                add_losses_approximation=add_losses_approximation,
                consider_branch_angle_limits=consider_branch_angle_limits,
            )

            # formulate nodes ------------------------------------------------------------------------------------------

            add_linear_node_balance(
                t_idx=local_t_idx,
                vd=indices.vd,
                bus_data=nc.bus_data,
                bus_vars=mip_vars.bus_vars,
                nodal_capacity_vars=mip_vars.nodal_capacity_vars,
                nodal_capacity_sign=nodal_capacity_sign,
                capacity_nodes_idx=capacity_nodes_idx,
                prob=lp_model,
                logger=logger
            )

            # add branch contingencies ---------------------------------------------------------------------------------
            if consider_contingencies:

                if len(contingency_groups_used) > 0:
                    # The contingencies' formulation uses the total nodal injection stored in bus_vars,
                    # hence, this step goes before the add_linear_node_balance function

                    # compute the PTDF and LODF
                    ls = LinearAnalysis(nc=nc,
                                        distributed_slack=False,
                                        correct_values=True)

                    # Compute the more generalistic contingency structures
                    mctg = LinearMultiContingencies(grid=grid,
                                                    contingency_groups_used=contingency_groups_used)

                    mctg.compute(lin=ls,
                                 ptdf_threshold=lodf_threshold,
                                 lodf_threshold=lodf_threshold)

                    # formulate the contingencies
                    f_obj += add_linear_branches_contingencies_formulation(
                        t_idx=local_t_idx,
                        Sbase=nc.Sbase,
                        branch_data_t=nc.passive_branch_data,
                        branch_vars=mip_vars.branch_vars,
                        hvdc_vars=mip_vars.hvdc_vars,
                        vsc_vars=mip_vars.vsc_vars,
                        bus_vars=mip_vars.bus_vars,
                        prob=lp_model,
                        linear_multi_contingencies=mctg
                    )
                else:
                    logger.add_warning(msg="Contingencies enabled, but no contingency groups provided")

            # add inter area branch flow maximization ------------------------------------------------------------------
            if dispatch_mode == OpfDispatchMode.InterAreaRedispatch:

                # maximize the power at the from buses
                for i in inter_aggregation_info.idx_bus_from:
                    f_obj += - mip_vars.bus_vars.Pgen[local_t_idx, i]

                # minimize the power at the to buses
                for i in inter_aggregation_info.idx_bus_to:
                    f_obj += mip_vars.bus_vars.Pgen[local_t_idx, i]

                for k, branch, sense in inter_area_branches:
                    # we want to maximize, hence the minus sign
                    f_obj += mip_vars.branch_vars.flows[local_t_idx, k] * (- sense)

                for k, branch, sense in inter_area_hvdc:
                    # we want to maximize, hence the minus sign
                    f_obj += mip_vars.hvdc_vars.flows[local_t_idx, k] * (- sense)

            # add hydro side -------------------------------------------------------------------------------------------
            if local_t_idx == 0 and fluid_level_0 is None:
                # declare the initial level of the fluid nodes
                fluid_level_0 = nc.fluid_node_data.initial_level

            if n_fluid_node > 0:
                f_obj += add_hydro_formulation(t=local_t_idx,
                                               time_global_tidx=global_t_idx,
                                               time_array=grid.time_profile,
                                               Sbase=nc.Sbase,
                                               node_vars=mip_vars.fluid_node_vars,
                                               path_vars=mip_vars.fluid_path_vars,
                                               inj_vars=mip_vars.fluid_inject_vars,
                                               node_data=nc.fluid_node_data,
                                               path_data=nc.fluid_path_data,
                                               turbine_data=nc.fluid_turbine_data,
                                               pump_data=nc.fluid_pump_data,
                                               p2x_data=nc.fluid_p2x_data,
                                               generator_data=nc.generator_data,
                                               generator_vars=mip_vars.gen_vars,
                                               fluid_level_0=fluid_level_0,
                                               prob=lp_model,
                                               logger=logger,
                                               path_delay_steps=path_delay_steps,
                                               delayed_path_flows_0=delayed_path_flows_0,
                                               fluid_volume_scale_m3=fluid_volume_scale_m3)

        elif zonal_grouping == ZonalGrouping.All:
            # this is the copper plate approach
            add_copper_plate_balance(
                t_idx=local_t_idx,
                bus_vars=mip_vars.bus_vars,
                prob=lp_model,
            )

            # add hydro side in copper-plate mode as well
            if local_t_idx == 0 and fluid_level_0 is None:
                fluid_level_0 = nc.fluid_node_data.initial_level
            else:
                pass

            if n_fluid_node > 0:
                f_obj += add_hydro_formulation(t=local_t_idx,
                                               time_global_tidx=global_t_idx,
                                               time_array=grid.time_profile,
                                               Sbase=nc.Sbase,
                                               node_vars=mip_vars.fluid_node_vars,
                                               path_vars=mip_vars.fluid_path_vars,
                                               inj_vars=mip_vars.fluid_inject_vars,
                                               node_data=nc.fluid_node_data,
                                               path_data=nc.fluid_path_data,
                                               turbine_data=nc.fluid_turbine_data,
                                               pump_data=nc.fluid_pump_data,
                                               p2x_data=nc.fluid_p2x_data,
                                               generator_data=nc.generator_data,
                                               generator_vars=mip_vars.gen_vars,
                                               fluid_level_0=fluid_level_0,
                                               prob=lp_model,
                                               logger=logger,
                                               path_delay_steps=path_delay_steps,
                                               delayed_path_flows_0=delayed_path_flows_0,
                                               fluid_volume_scale_m3=fluid_volume_scale_m3)
            else:
                pass

        else:
            # Detachable zonal market grouping: collapse intra-zone lines, keep inter-zone corridors.
            if zonal_mapping is not None:
                f_obj += add_zonal_grouping_formulation(
                    t_idx=local_t_idx,
                    Sbase=nc.Sbase,
                    zonal_mapping=zonal_mapping,
                    bus_data_t=nc.bus_data,
                    branch_data_t=nc.passive_branch_data,
                    hvdc_data_t=nc.hvdc_data,
                    converter_data_t=nc.converter_data,
                    bus_vars=mip_vars.bus_vars,
                    branch_vars=mip_vars.branch_vars,
                    hvdc_vars=mip_vars.hvdc_vars,
                    vsc_vars=mip_vars.vsc_vars,
                    nodal_capacity_vars=mip_vars.nodal_capacity_vars,
                    nodal_capacity_sign=nodal_capacity_sign,
                    capacity_nodes_idx=capacity_nodes_idx,
                    prob=lp_model,
                    logger=logger,
                    inf=1e20,
                )
            else:
                pass

            if local_t_idx == 0 and fluid_level_0 is None:
                fluid_level_0 = nc.fluid_node_data.initial_level
            else:
                pass

            if n_fluid_node > 0:
                f_obj += add_hydro_formulation(t=local_t_idx,
                                               time_global_tidx=global_t_idx,
                                               time_array=grid.time_profile,
                                               Sbase=nc.Sbase,
                                               node_vars=mip_vars.fluid_node_vars,
                                               path_vars=mip_vars.fluid_path_vars,
                                               inj_vars=mip_vars.fluid_inject_vars,
                                               node_data=nc.fluid_node_data,
                                               path_data=nc.fluid_path_data,
                                               turbine_data=nc.fluid_turbine_data,
                                               pump_data=nc.fluid_pump_data,
                                               p2x_data=nc.fluid_p2x_data,
                                               generator_data=nc.generator_data,
                                               generator_vars=mip_vars.gen_vars,
                                               fluid_level_0=fluid_level_0,
                                               prob=lp_model,
                                               logger=logger,
                                               path_delay_steps=path_delay_steps,
                                               delayed_path_flows_0=delayed_path_flows_0,
                                               fluid_volume_scale_m3=fluid_volume_scale_m3)
            else:
                pass

        # Co-optimize ancillary services (reserves) if enabled.
        if consider_ancillary_services and n_as > 0:
            f_obj += add_ancillary_services_formulation(
                local_t=local_t_idx,
                global_t=global_t_idx,
                scn_idx=scn_idx,
                Sbase=nc.Sbase,
                grid=grid,
                gen_data_t=nc.generator_data,
                batt_data_t=nc.battery_data,
                gen_vars=mip_vars.gen_vars,
                batt_vars=mip_vars.batt_vars,
                as_vars=mip_vars.ancillary_service_vars,
                prob=lp_model,
                logger=logger,
            )
        else:
            pass

        # production equals demand -------------------------------------------------------------------------------------
        # NOTE: The production == demand, happens with the Kirchhoff equation for the grid and with the
        # copper plate balance for the copper plate scenario

        if weight_time_steps:
            step_hours: float = 1.0 if global_t_idx is None else get_time_increment_hours(grid.time_profile, global_t_idx)
            weighted_objective += f_obj * step_hours
        else:
            pass

        if progress_func is not None:
            progress_func((local_t_idx + 1) / nt * 100.0)

    if weight_time_steps:
        f_obj = weighted_objective
    else:
        pass

    # Append SDDP Future Cost Function (FCF) Benders cuts when provided
    if fcf_cuts is not None and len(fcf_cuts) > 0:
        f_obj += add_sddp_fcf_cuts_formulation(
            nt=nt,
            nb=nb,
            n_fluid_node=n_fluid_node,
            mip_vars=mip_vars,
            prob=lp_model,
            fcf_cuts=fcf_cuts,
            discount_factor=discount_factor,
            fluid_volume_scale_m3=fluid_volume_scale_m3,
        )
    else:
        pass

    # set the objective function
    lp_model.minimize(f_obj)

    # solve
    if progress_text is not None:
        progress_text("Solving...")

    if progress_func is not None:
        progress_func(0)

    status = lp_model.solve(robust=robust,
                            show_logs=verbose > 0,
                            progress_text=progress_text)
    # IMPORTANT: Do NOT add an iterative loop here that injects binary flow_direction variables
    # when add_losses_approximation is enabled. Turning the LP into a MILP (and re-solving in a loop)
    # makes large/time-series OPF problems intractably slow. Keep the losses approximation a pure LP.
    exact_direction: np.ndarray = np.zeros(mip_vars.branch_vars.flows.shape, dtype=bool)
    # Preserve the solver's diagnostics even if export or extraction fails.
    logger += lp_model.logger

    # gather the results
    logger.add_info(msg="Status", value=lp_model.status2string(status))

    if status == lp_model.OPTIMAL:
        mip_vars.fobj_value = float(lp_model.fobj_value())
        logger.add_info("Objective function", value=mip_vars.fobj_value)
        mip_vars.acceptable_solution = True
    else:
        logger.add_error("The problem does not have an optimal solution.")
        mip_vars.acceptable_solution = False
        try:
            lp_file_name = os.path.join(opf_file_path(), f"{grid.name} opf debug.lp")
            lp_model.save_model(file_name=lp_file_name)
            logger.add_info("Debug LP model saved", value=lp_file_name)
        except Exception as error:
            logger.add_warning("Could not save debug LP model", value=str(error))

    # convert the lp vars to their values
    vars_v = mip_vars.get_values(Sbase=grid.Sbase,
                                 model=lp_model,
                                 gen_emissions_rates_matrix=gen_emissions_rates_matrix,
                                 gen_fuel_rates_matrix=gen_fuel_rates_matrix,
                                 gen_tech_shares_matrix=gen_tech_shares_matrix,
                                 batt_tech_shares_matrix=batt_tech_shares_matrix,
                                 fluid_volume_scale_m3=fluid_volume_scale_m3)
    if lp_model.is_mip():
        # Integer optimizers do not provide row duals; recover them from a fixed-direction LP.
        vars_v.bus_vars.shadow_prices[:] = 0.0
        vars_v.batt_vars.energy_value[:] = 0.0
        vars_v.fluid_node_vars.fluid_value[:] = 0.0
        if isinstance(lp_model, PulpLpModel) and status == lp_model.OPTIMAL:
            try:
                if recover_fixed_direction_prices(model=lp_model, symbolic=mip_vars, values=vars_v,
                                                  exact_direction=exact_direction, logger=logger):
                    logger.add_warning("Marginal values are conditional on fixed integer decisions and flow directions")
                else:
                    pass
            except Exception as error:
                vars_v.bus_vars.shadow_prices[:] = 0.0
                vars_v.batt_vars.energy_value[:] = 0.0
                vars_v.fluid_node_vars.fluid_value[:] = 0.0
                logger.add_warning("Cannot calculate fixed-direction marginal values", value=str(error))
        else:
            logger.add_warning("Marginal values unavailable: the solver did not provide mixed-integer duals")
    else:
        pass

    # Keep missing numerical marginal values consistent with the solver interface's zero fallback.
    vars_v.bus_vars.shadow_prices[np.isnan(vars_v.bus_vars.shadow_prices)] = 0.0
    vars_v.batt_vars.energy_value[np.isnan(vars_v.batt_vars.energy_value)] = 0.0
    vars_v.fluid_node_vars.fluid_value[np.isnan(vars_v.fluid_node_vars.fluid_value)] = 0.0

    # Keep symbolic handles with the PuLP wrapper for persistent native solver sessions.
    if isinstance(lp_model, PulpLpModel):
        lp_model.symbolic_vars = mip_vars
    else:
        pass

    # lp_model.save_model('nodal_opf.lp')
    return vars_v, lp_model
