# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, List, Union, TYPE_CHECKING
import numpy as np

from VeraGridEngine.DataStructures.generator_data import GeneratorData
from VeraGridEngine.DataStructures.fluid_node_data import FluidNodeData
from VeraGridEngine.DataStructures.fluid_path_data import FluidPathData
from VeraGridEngine.DataStructures.fluid_turbine_data import FluidTurbineData
from VeraGridEngine.DataStructures.fluid_pump_data import FluidPumpData
from VeraGridEngine.DataStructures.fluid_p2x_data import FluidP2XData
from VeraGridEngine.basic_structures import Logger, DateVec, Vec, IntVec, Mat
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel, join
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    GenerationVars,
    FluidNodeVars,
    FluidPathVars,
    FluidInjectionVars,
    OpfVars,
    get_time_increment_seconds,
)

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.Sddp.sddp_cut import SddpCut
else:
    pass


def get_hydro_power_to_flow_coeff(flow_rate: float,
                                  efficiency: float,
                                  rated_power: float,
                                  sbase: float,
                                  logger: Logger,
                                  device_label: str) -> float:
    """
    Build one safe power-to-flow conversion coefficient for hydro-like devices.

    :param flow_rate: Device maximum flow rate.
    :param efficiency: Device efficiency factor.
    :param rated_power: Absolute generator power magnitude used in the conversion.
    :param sbase: System base power.
    :param logger: Simulation logger.
    :param device_label: Device family label for diagnostics.
    :return: Finite coefficient or ``0.0`` for invalid data.
    """
    if not np.isfinite(flow_rate) or flow_rate < 0.0:
        logger.add_error(msg=f'Invalid {device_label} flow rate for hydro OPF coefficient',
                         value=flow_rate)
        return 0.0
    else:
        pass

    if not np.isfinite(efficiency) or efficiency <= 0.0:
        logger.add_error(msg=f'Invalid {device_label} efficiency for hydro OPF coefficient',
                         value=efficiency)
        return 0.0
    else:
        pass

    if not np.isfinite(sbase) or sbase <= 0.0:
        logger.add_error(msg='Invalid system base power for hydro OPF coefficient',
                         value=sbase)
        return 0.0
    else:
        pass

    if rated_power == 0.0 and flow_rate == 0.0:
        # A device with no available power or flow is simply unavailable.
        return 0.0
    elif not np.isfinite(rated_power) or rated_power <= 0.0:
        logger.add_error(msg=f'Invalid {device_label} generator power bound for hydro OPF coefficient',
                         value=rated_power)
        return 0.0
    else:
        return flow_rate / (rated_power / sbase * efficiency)



def add_hydro_formulation(t: Union[int, None],
                          time_global_tidx: Union[int, None],
                          time_array: DateVec,
                          Sbase: float,
                          node_vars: FluidNodeVars,
                          path_vars: FluidPathVars,
                          inj_vars: FluidInjectionVars,
                          node_data: FluidNodeData,
                          path_data: FluidPathData,
                          turbine_data: FluidTurbineData,
                          pump_data: FluidPumpData,
                          p2x_data: FluidP2XData,
                          generator_data: GeneratorData,
                          generator_vars: GenerationVars,
                          fluid_level_0: Vec,
                          prob: LpModel,
                          logger: Logger,
                          path_delay_steps: Union[Dict[int, int], IntVec, None] = None,
                          delayed_path_flows_0: Union[Mat, None] = None,
                          fluid_volume_scale_m3: float = 1.0):
    """
    Formulate the branches
    :param t: local time index
    :param time_global_tidx: global time index
    :param time_array: list of time indices
    :param Sbase: base power of the system
    :param node_vars: FluidNodeVars
    :param path_vars: FluidPathVars
    :param inj_vars: FluidInjectionVars
    :param node_data: FluidNodeData
    :param path_data: FluidPathData
    :param turbine_data: FluidTurbineData
    :param pump_data: FluidPumpData
    :param p2x_data: FluidP2XData
    :param generator_data: GeneratorData
    :param generator_vars: GeneratorVars
    :param fluid_level_0: Initial node level
    :param prob: OR problem
    :param logger: log of the LP
    :param path_delay_steps: Optional per-FluidPath integer transport delay in time steps.
    :param delayed_path_flows_0: Optional matrix of shape ``(max_delay, n_fluid_path)`` with in-transit flows from prior stage.
    :param fluid_volume_scale_m3: Physical m3 represented by one formulation storage unit.
    :return objective function
    """

    # All device data remains physical m3 or m3/s. Only the compiled state variable
    # is scaled, so every reservoir uses the same well-conditioned formulation unit.
    f_obj = 0.0

    for m in range(node_data.nelm):
        node_vars.spillage[t, m] = prob.add_var(lb=0.00,
                                                ub=1e20,
                                                name=join("NodeSpillage_", [t, m], "_"))

        f_obj += node_data.spillage_cost[m] * node_vars.spillage[t, m]
        # f_obj += node_vars.spillage[t, m]

        min_abs_level = node_data.max_level[m] * node_data.min_soc[m]

        node_vars.current_level[t, m] = prob.add_var(lb=min_abs_level / fluid_volume_scale_m3,
                                                     ub=node_data.max_level[m] * node_data.max_soc[m] / fluid_volume_scale_m3,
                                                     name=join("level_", [t, m], "_"))

        if min_abs_level < node_data.min_level[m]:
            logger.add_error(msg='Node SOC is below the allowed minimum level',
                             value=min_abs_level,
                             expected_value=node_data.min_level[m],
                             device_class="FluidNode",
                             device_property=f"Min SOC at {t}")

    for m in range(path_data.nelm):
        path_vars.flow[t, m] = prob.add_var(lb=path_data.min_flow[m],
                                            ub=path_data.max_flow[m],
                                            name=join("hflow_", [t, m], "_"))

    # Constraints
    for m in range(path_data.nelm):
        # inflow: fluid flow entering the target node in m3/s
        # outflow: fluid flow leaving the source node in m3/s
        # flow: amount of fluid flowing through the river in m3/s
        loss_factor: float = path_data.loss_factor[m]
        remaining_factor: float = max(0.0, 1.0 - loss_factor)
        delay_m: int = 0
        if path_delay_steps is not None and t is not None:
            if isinstance(path_delay_steps, dict):
                delay_m = max(0, int(path_delay_steps.get(m, 0)))
            elif m < len(path_delay_steps):
                delay_m = max(0, int(path_delay_steps[m]))
            else:
                delay_m = 0
        else:
            pass

        node_vars.flow_out[t, path_data.source_idx[m]] += path_vars.flow[t, m]
        if delay_m == 0 or t is None:
            node_vars.flow_in[t, path_data.target_idx[m]] += remaining_factor * path_vars.flow[t, m]
        elif t >= delay_m:
            node_vars.flow_in[t, path_data.target_idx[m]] += remaining_factor * path_vars.flow[t - delay_m, m]
        elif (
            delayed_path_flows_0 is not None
            and t < delayed_path_flows_0.shape[0]
            and m < delayed_path_flows_0.shape[1]
        ):
            node_vars.flow_in[t, path_data.target_idx[m]] += remaining_factor * float(delayed_path_flows_0[t, m])
        else:
            pass

    for m in range(turbine_data.nelm):
        gen_idx = turbine_data.generator_idx[m]
        plant_idx = turbine_data.plant_idx[m]

        # flow [m3/s] = pgen [pu] * max_flow [m3/s] / (Pgen_max [MW] / Sbase [MW] * eff)
        # Convert electrical output into water flow, or clamp to zero when the device data is invalid.
        coeff = get_hydro_power_to_flow_coeff(flow_rate=float(turbine_data.max_flow_rate[m]),
                                              efficiency=float(turbine_data.efficiency[m]),
                                              rated_power=float(generator_data.pmax[gen_idx]),
                                              sbase=Sbase,
                                              logger=logger,
                                              device_label='turbine')
        turbine_flow = (generator_vars.p[t, gen_idx] * coeff)
        # node_vars.flow_out[t, plant_idx] = turbine_flow  # assume only 1 turbine connected

        # if t > 0:
        inj_vars.flow[t, m] = turbine_flow  # to retrieve the value later on

        prob.add_cst(cst=(node_vars.flow_out[t, plant_idx] == turbine_flow),
                     name=join("turbine_river_", [t, m], "_"))

        if generator_data.pmin[gen_idx] < 0:
            logger.add_error(msg='Turbine generator pmin < 0 is not possible',
                             value=generator_data.pmin[gen_idx])

        # f_obj += turbine_flow

    for m in range(pump_data.nelm):
        gen_idx = pump_data.generator_idx[m]
        plant_idx = pump_data.plant_idx[m]

        # flow [m3/s] = pcons [pu] * max_flow [m3/s] * eff / (Pcons_min [MW] / Sbase [MW])
        # invert the efficiency compared to a turbine
        # pmin instead of pmax because the sign should be inverted (consuming instead of generating)
        # Convert electrical consumption into pumped flow, or clamp to zero when the device data is invalid.
        coeff = get_hydro_power_to_flow_coeff(flow_rate=float(pump_data.max_flow_rate[m]),
                                              efficiency=1.0 / float(pump_data.efficiency[m]),
                                              rated_power=abs(float(generator_data.pmin[gen_idx])),
                                              sbase=Sbase,
                                              logger=logger,
                                              device_label='pump')
        pump_flow = (generator_vars.p[t, gen_idx] * coeff)
        # node_vars.flow_in[t, plant_idx] = pump_flow  # assume only 1 pump connected

        # if t > 0:
        inj_vars.flow[t, m + turbine_data.nelm] = - pump_flow
        prob.add_cst(cst=(node_vars.flow_in[t, plant_idx] == - pump_flow),
                     name=join("pump_river_", [t, m], "_"))

        if generator_data.pmax[gen_idx] > 0:
            logger.add_error(msg='Pump generator pmax > 0 is not possible',
                             value=generator_data.pmax[gen_idx])

        # f_obj += - pump_flow

    for m in range(p2x_data.nelm):
        gen_idx = p2x_data.generator_idx[m]

        # flow[m3/s] = pcons [pu] * max_flow [m3/s] * eff / (Pcons_max [MW] / Sbase [MW])
        # invert the efficiency compared to a turbine
        # pmin instead of pmax because the sign should be inverted (consuming instead of generating)
        # Convert electrical consumption into process flow, or clamp to zero when the device data is invalid.
        coeff = get_hydro_power_to_flow_coeff(flow_rate=float(p2x_data.max_flow_rate[m]),
                                              efficiency=1.0 / float(p2x_data.efficiency[m]),
                                              rated_power=abs(float(generator_data.pmin[gen_idx])),
                                              sbase=Sbase,
                                              logger=logger,
                                              device_label='p2x')
        p2x_flow = (generator_vars.p[t, gen_idx] * coeff)

        # if t > 0:
        node_vars.p2x_flow[t, p2x_data.plant_idx[m]] += - p2x_flow
        inj_vars.flow[t, m + turbine_data.nelm + pump_data.nelm] = - p2x_flow

        if generator_data.pmax[gen_idx] > 0:
            logger.add_error(msg='P2X generator pmax > 0 is not possible',
                             value=generator_data.pmax[gen_idx])

        # f_obj += - p2x_flow

    if time_global_tidx is not None:
        # constraints for the node level
        for m in range(node_data.nelm):
            if t == 0:
                dt = get_time_increment_seconds(time_array=time_array, idx=time_global_tidx)
                remaining_factor = max(0.0, 1.0 - node_data.loss_factor[m]) ** (dt / 3600.0)

                # Initialize level at fluid_level_0
                node_vars.water_balance[t, m] = prob.add_cst(cst=(node_vars.current_level[t, m] ==
                                                                   remaining_factor * fluid_level_0[m] / fluid_volume_scale_m3
                                                                   + dt * node_data.inflow[m] / fluid_volume_scale_m3
                                                                   + dt * node_vars.flow_in[t, m] / fluid_volume_scale_m3
                                                                   + dt * node_vars.p2x_flow[t, m] / fluid_volume_scale_m3
                                                                   - dt * node_vars.spillage[t, m] / fluid_volume_scale_m3
                                                                   - dt * node_vars.flow_out[t, m] / fluid_volume_scale_m3),
                                                              name=join("nodal_balance_", [t, m], "_"))
            else:
                # Update the level according to the in and out flows as time passes
                dt = get_time_increment_seconds(time_array=time_array, idx=time_global_tidx)
                remaining_factor = max(0.0, 1.0 - node_data.loss_factor[m]) ** (dt / 3600.0)

                node_vars.water_balance[t, m] = prob.add_cst(cst=(node_vars.current_level[t, m] ==
                                                                   remaining_factor * node_vars.current_level[t - 1, m]
                                                                   + dt * node_data.inflow[m] / fluid_volume_scale_m3
                                                                   + dt * node_vars.flow_in[t, m] / fluid_volume_scale_m3
                                                                   + dt * node_vars.p2x_flow[t, m] / fluid_volume_scale_m3
                                                                   - dt * node_vars.spillage[t, m] / fluid_volume_scale_m3
                                                                   - dt * node_vars.flow_out[t, m] / fluid_volume_scale_m3),
                                                              name=join("nodal_balance_", [t, m], "_"))
    return f_obj


def add_sddp_fcf_cuts_formulation(
    nt: int,
    nb: int,
    n_fluid_node: int,
    mip_vars: OpfVars,
    prob: LpModel,
    fcf_cuts: List[SddpCut],
    discount_factor: float,
    fluid_volume_scale_m3: float = 1.0,
) -> LpExp | float:
    """
    Add the SDDP Future Cost Function (FCF) variable ``theta`` and supporting Benders cut
    hyperplanes coupling the terminal storage states at ``t_last = nt - 1`` to future stages.

    :param nt: Number of time steps in this stage.
    :param nb: Number of batteries in the circuit.
    :param n_fluid_node: Number of fluid nodes (reservoirs) in the circuit.
    :param mip_vars: Stage OPF variable container.
    :param prob: LP/MIP optimization model.
    :param fcf_cuts: List of Benders cuts constraining the terminal state of this stage.
    :param discount_factor: Per-stage discount factor applied to the future cost variable.
    :param fluid_volume_scale_m3: Physical m3 represented by one formulation fluid-state unit.
    :return: Discounted future cost expression added to the stage LP objective.
    """
    if len(fcf_cuts) == 0 or nt <= 0:
        mip_vars.future_cost_var = 0.0
        return 0.0
    else:
        t_last: int = nt - 1
        theta_var: LpVar = prob.add_var(lb=-1e20, ub=1e20, name="sddp_fcf_theta")
        mip_vars.future_cost_var = theta_var

        cut_idx: int
        cut: SddpCut
        for cut_idx, cut in enumerate(fcf_cuts):
            cut_rhs: LpExp | float = cut.lp_intercept

            if 0 < nb == cut.lp_pi_battery_pu.size:
                k: int
                for k in range(nb):
                    slope_batt: float = float(cut.lp_pi_battery_pu[k])
                    if slope_batt != 0.0 and not isinstance(mip_vars.batt_vars.e[t_last, k], (int, float)):
                        cut_rhs += slope_batt * mip_vars.batt_vars.e[t_last, k]
                    else:
                        pass
            else:
                pass

            if 0 < n_fluid_node == cut.lp_pi_fluid.size:
                m: int
                for m in range(n_fluid_node):
                    # Cuts remain stored in physical currency/m3 while the LP state
                    # may be hm3; the coefficient change preserves the same plane.
                    slope_fluid: float = float(cut.lp_pi_fluid[m]) * fluid_volume_scale_m3
                    if slope_fluid != 0.0 and not isinstance(mip_vars.fluid_node_vars.current_level[t_last, m], (int, float)):
                        cut_rhs += slope_fluid * mip_vars.fluid_node_vars.current_level[t_last, m]
                    else:
                        pass
            else:
                pass

            prob.add_cst(
                cst=(theta_var >= cut_rhs),
                name=f"sddp_benders_cut_{cut_idx}",
            )

        return float(discount_factor) * theta_var

