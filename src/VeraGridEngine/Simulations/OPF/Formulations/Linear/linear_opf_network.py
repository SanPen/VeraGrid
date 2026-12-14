# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import copy
from typing import Dict, Union
import numpy as np
import pulp

from VeraGridEngine.DataStructures.bus_data import BusData
from VeraGridEngine.DataStructures.passive_branch_data import PassiveBranchData
from VeraGridEngine.DataStructures.active_branch_data import ActiveBranchData
from VeraGridEngine.DataStructures.hvdc_data import HvdcData
from VeraGridEngine.DataStructures.converter_data import ConverterData
from VeraGridEngine.basic_structures import Logger, IntVec
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel, join
from VeraGridEngine.Utils.MIP.pulp_interface import PulpLpModel, get_model_constraint_items
from VeraGridEngine.enumerations import HvdcControlType, TapPhaseControl, ConverterControlType, LccControlType
from VeraGridEngine.Simulations.LinearFactors.linear_analysis import LinearMultiContingencies
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    BusVars,
    NodalCapacityVars,
    BranchVars,
    HvdcVars,
    VscVars,
    OpfVars,
)


def add_linear_branches_formulation(t: int,
                                    Sbase: float,
                                    bus_data_t: BusData,
                                    branch_data_t: PassiveBranchData,
                                    ctrl_branch_data_t: ActiveBranchData,
                                    branch_vars: BranchVars,
                                    bus_vars: BusVars,
                                    prob: LpModel,
                                    inf: float = 1e20,
                                    add_losses_approximation: bool = False,
                                    consider_branch_angle_limits: bool = False) -> LpExp:
    """
    Formulate the branches
    :param t: time index
    :param Sbase: base power (100 MVA)
    :param consider_branch_angle_limits: Enforce branch angle difference limits?
    :param bus_data_t: BusData
    :param branch_data_t: BranchData
    :param ctrl_branch_data_t: ControllableBranchData
    :param branch_vars: BranchVars
    :param bus_vars: BusVars
    :param prob: OR problem
    :param inf: number considered infinite
    :param add_losses_approximation: If true the distribution factors losses approximation is used
    :return objective function
    """
    f_obj = 0.0

    # for each branch
    for m in range(branch_data_t.nelm):
        fr = branch_data_t.F[m]
        to = branch_data_t.T[m]

        # copy rates
        branch_vars.rates[t, m] = branch_data_t.rates[m]

        if branch_data_t.active[m]:

            is_flow_ctrl_facts: bool = False
            if branch_data_t.dc[m]:

                # DC Branch
                if branch_data_t.R[m] == 0.0:
                    bk = 1e-20
                else:
                    bk = 1.0 / branch_data_t.R[m]

                branch_vars.flows[t, m] = bk * (bus_vars.Vm[t, fr] - bus_vars.Vm[t, to])

            else:
                # AC branch
                is_flow_ctrl_facts = bool(
                    ctrl_branch_data_t.is_upfc[m]
                    or ctrl_branch_data_t.is_sssc[m]
                    or ctrl_branch_data_t.is_ipfc[m]
                    or (ctrl_branch_data_t.is_tcsc[m] and ctrl_branch_data_t.tcsc_mode[m] == 0)
                )
                if is_flow_ctrl_facts:
                    # Active FACTS branch controls its own flow within thermal rating.
                    rate_pu: float = branch_data_t.rates[m] / Sbase
                    branch_vars.flows[t, m] = prob.add_var(lb=-rate_pu,
                                                           ub=rate_pu,
                                                           name=join("upfc_flow_", [t, m], "_"))
                    bk = 0.0
                else:
                    # compute the branch susceptance
                    if branch_data_t.X[m] == 0.0:
                        bk = 1e-20
                    else:
                        # Match linear PF/PTDF coefficients, including fixed off-nominal taps.
                        bk = 1.0 / (branch_data_t.X[m] * ctrl_branch_data_t.tap_module[m])

                    # compute the flow
                    if (ctrl_branch_data_t.tap_phase_control_mode[m] == TapPhaseControl.Pf.idx() or
                            ctrl_branch_data_t.tap_phase_control_mode[m] == TapPhaseControl.Pt.idx()):

                        # Phase shifter under control, so define as a variable
                        branch_vars.tap_angles[t, m] = prob.add_var(lb=ctrl_branch_data_t.tap_angle_min[m],
                                                                    ub=ctrl_branch_data_t.tap_angle_max[m],
                                                                    name=join("tap_ang_", [t, m], "_"))

                        branch_vars.flows[t, m] = bk * (bus_vars.Va[t, fr] -
                                                        bus_vars.Va[t, to] -
                                                        branch_vars.tap_angles[t, m])

                    elif ctrl_branch_data_t.tap_angle[m] != 0.0:

                        # The device carries a phase shift that the user imposed
                        branch_vars.tap_angles[t, m] = ctrl_branch_data_t.tap_angle[m]

                        branch_vars.flows[t, m] = bk * (bus_vars.Va[t, fr] -
                                                        bus_vars.Va[t, to] -
                                                        branch_vars.tap_angles[t, m])

                    else:  # rest of the branches, with no phase shift
                        branch_vars.flows[t, m] = bk * (bus_vars.Va[t, fr] - bus_vars.Va[t, to])

                    if consider_branch_angle_limits:
                        angle_diff: LpExp = bus_vars.Va[t, fr] - bus_vars.Va[t, to]
                        if (ctrl_branch_data_t.tap_phase_control_mode[m] == TapPhaseControl.Pf.idx() or
                                ctrl_branch_data_t.tap_phase_control_mode[m] == TapPhaseControl.Pt.idx()):
                            angle_diff = angle_diff - branch_vars.tap_angles[t, m]
                        elif ctrl_branch_data_t.tap_angle[m] != 0.0:
                            angle_diff = angle_diff - float(ctrl_branch_data_t.tap_angle[m])
                        else:
                            pass

                        ang_min: float = float(branch_data_t.angle_min[m])
                        ang_max: float = float(branch_data_t.angle_max[m])
                        if np.isfinite(ang_min):
                            prob.add_cst(
                                cst=angle_diff >= ang_min,
                                name=join("branch_ang_min_", [t, m], "_"),
                            )
                        else:
                            pass
                        if np.isfinite(ang_max):
                            prob.add_cst(
                                cst=angle_diff <= ang_max,
                                name=join("branch_ang_max_", [t, m], "_"),
                            )
                        else:
                            pass
                    else:
                        pass

            # power injected and subtracted due to the phase shift
            bus_vars.Pbalance[t, fr] += - branch_vars.flows[t, m]
            bus_vars.Pbalance[t, to] += branch_vars.flows[t, m]

            if (add_losses_approximation and not is_flow_ctrl_facts
                    and abs(branch_data_t.R[m]) > 1e-8 and branch_data_t.rates[m] > 0.0):
                # Bound the flow from the voltage/angle and tap limits already in the model.
                lower: float
                upper: float
                if branch_data_t.dc[m]:
                    lower = bus_data_t.Vmin[fr] - bus_data_t.Vmax[to]
                    upper = bus_data_t.Vmax[fr] - bus_data_t.Vmin[to]
                else:
                    lower = bus_data_t.angle_min[fr] - bus_data_t.angle_max[to]
                    upper = bus_data_t.angle_max[fr] - bus_data_t.angle_min[to]
                    if (ctrl_branch_data_t.tap_phase_control_mode[m] == TapPhaseControl.Pf.idx() or
                            ctrl_branch_data_t.tap_phase_control_mode[m] == TapPhaseControl.Pt.idx()):
                        lower -= ctrl_branch_data_t.tap_angle_max[m]
                        upper -= ctrl_branch_data_t.tap_angle_min[m]
                    else:
                        lower -= ctrl_branch_data_t.tap_angle[m]
                        upper -= ctrl_branch_data_t.tap_angle[m]

                flow_lower: float = min(bk * lower, bk * upper)
                flow_upper: float = max(bk * lower, bk * upper)
                branch_vars.loss_flow_lower[t, m] = flow_lower
                branch_vars.loss_flow_upper[t, m] = flow_upper
                # declare the abs flow LPVar
                branch_vars.z_flows[t, m] = prob.add_var(lb=0,
                                                         ub=max(abs(flow_lower), abs(flow_upper)),
                                                         name=join("z_flow_", [t, m], "_"))

                # zij ≥ Fij
                prob.add_cst(cst=branch_vars.flows[t, m] <= branch_vars.z_flows[t, m],
                             name=join("z_flow_u_lim_", [t, m]))

                # zij ≥ -Fij
                prob.add_cst(cst=-branch_vars.flows[t, m] <= branch_vars.z_flows[t, m],
                             name=join("z_flow_l_lim_", [t, m]))

                # A known flow direction needs no integer decision.
                if flow_lower >= 0.0:
                    prob.add_cst(cst=branch_vars.z_flows[t, m] == branch_vars.flows[t, m])
                elif flow_upper <= 0.0:
                    prob.add_cst(cst=branch_vars.z_flows[t, m] == -branch_vars.flows[t, m])
                else:
                    pass

                # Resistance and flow are per unit; convert the reference rating to per unit too.
                factor: float = abs(branch_data_t.R[m]) * branch_data_t.rates[m] / Sbase

                # store the values for later retrieval
                branch_vars.losses[t, m] = branch_vars.z_flows[t, m] * factor

                # add the losses to the objective
                f_obj += branch_vars.losses[t, m]

                # divide the losses contribution equally among the from and to buses as new loads
                l_inj = 0.5 * branch_vars.losses[t, m]
                bus_vars.Pbalance[t, fr] += - l_inj
                bus_vars.Pbalance[t, to] += - l_inj
            else:
                pass

            # add the flow constraint if monitored
            if branch_data_t.monitor_loading[m]:
                branch_vars.flow_slacks_pos[t, m] = prob.add_var(0, inf,
                                                                 name=join("flow_slack_pos_", [t, m], "_"))
                branch_vars.flow_slacks_neg[t, m] = prob.add_var(0, inf,
                                                                 name=join("flow_slack_neg_", [t, m], "_"))

                # add upper rate constraint
                branch_vars.flow_constraints_ub[t, m] = (branch_vars.flows[t, m] +
                                                         branch_vars.flow_slacks_pos[t, m] -
                                                         branch_vars.flow_slacks_neg[t, m]
                                                         <= branch_data_t.rates[m] / Sbase)
                prob.add_cst(cst=branch_vars.flow_constraints_ub[t, m],
                             name=join("br_flow_upper_lim_", [t, m]))

                # add lower rate constraint
                branch_vars.flow_constraints_lb[t, m] = (branch_vars.flows[t, m] +
                                                         branch_vars.flow_slacks_pos[t, m] -
                                                         branch_vars.flow_slacks_neg[t, m]
                                                         >= -branch_data_t.rates[m] / Sbase)
                prob.add_cst(cst=branch_vars.flow_constraints_lb[t, m],
                             name=join("br_flow_lower_lim_", [t, m]))

                branch_vars.overload_cost[t, m] = (branch_data_t.overload_cost[m] * branch_vars.flow_slacks_pos[t, m]
                                                   + branch_data_t.overload_cost[m] * branch_vars.flow_slacks_neg[t, m])
                # add to the objective function
                f_obj += branch_vars.overload_cost[t, m]

    return f_obj


def add_linear_branches_contingencies_formulation(t_idx: int,
                                                  Sbase: float,
                                                  branch_data_t: PassiveBranchData,
                                                  hvdc_vars: HvdcVars,
                                                  vsc_vars: VscVars,
                                                  branch_vars: BranchVars,
                                                  bus_vars: BusVars,
                                                  prob: LpModel,
                                                  linear_multi_contingencies: LinearMultiContingencies):
    """
    Formulate the branches
    :param t_idx: time index
    :param Sbase: base power (100 MVA)
    :param branch_data_t: BranchData
    :param hvdc_vars: HvdcVars
    :param vsc_vars: VscVars
    :param branch_vars: BranchVars
    :param bus_vars: BusVars
    :param prob: OR problem
    :param linear_multi_contingencies: LinearMultiContingencies
    :return objective function
    """
    f_obj = 0.0
    for c, contingency in enumerate(linear_multi_contingencies.multi_contingencies):

        # compute the contingency flow (Lp expression)
        contingency_flows, mask, changed_idx = contingency.get_lp_contingency_flows(
            base_flow=branch_vars.flows[t_idx, :],
            injections=bus_vars.Pinj[t_idx, :],
            hvdc_flow=hvdc_vars.flows[t_idx, :],
            vsc_flow=vsc_vars.flows[t_idx, :]
        )

        for m, contingency_flow in enumerate(contingency_flows):

            if mask[m]:

                if isinstance(contingency_flow, LpExp):  # if the contingency is not 0

                    # declare slack variables
                    pos_slack = prob.add_var(0, 1e20, join("br_cst_flow_pos_sl_", [t_idx, m, c]))
                    neg_slack = prob.add_var(0, 1e20, join("br_cst_flow_neg_sl_", [t_idx, m, c]))

                    # register the contingency data to evaluate the result at the end
                    branch_vars.add_contingency_flow(t=t_idx, m=m, c=c,
                                                     flow_var=contingency_flow,
                                                     neg_slack=neg_slack,
                                                     pos_slack=pos_slack)

                    # add upper rate constraint
                    prob.add_cst(
                        cst=contingency_flow + pos_slack - neg_slack <= branch_data_t.rates[m] / Sbase,
                        name=join("br_cst_flow_upper_lim_", [t_idx, m, c])
                    )

                    # add lower rate constraint
                    prob.add_cst(
                        cst=contingency_flow + pos_slack - neg_slack >= -branch_data_t.rates[m] / Sbase,
                        name=join("br_cst_flow_lower_lim_", [t_idx, m, c])
                    )

                    f_obj += pos_slack + neg_slack

    return f_obj


def pmode3_formulation_impr(prob: LpModel,
                            elm_idx: int,
                            t_idx: int,
                            m: float,
                            rate: float,
                            P0: float,
                            droop: float,
                            theta_f: LpVar,
                            theta_t: LpVar,
                            base_name: str,
                            logger: Logger):
    """
    Formulation for HVDC link with three operating regions using big-M and binary variables.
    :param prob:
    :param elm_idx:
    :param t_idx:
    :param m:
    :param rate:
    :param P0:
    :param droop:
    :param theta_f:
    :param theta_t:
    :param base_name:
    :param logger:
    :return:
    """

    # Ensure droop is not zero or too small to avoid division issues
    if abs(droop) < 1e-5:
        logger.add_warning("droop below threshold set to 1",
                           device=f"HVDC line {elm_idx}",
                           value=droop,
                           expected_value="abs(droop) < 1e-5")
        droop = 1.0

    # Variables
    flow = prob.add_var(
        lb=-rate,
        ub=rate,
        name=f"{base_name}_flow_{t_idx}_{m}"
    )
    z1 = prob.add_int(lb=0, ub=1, name=f"{base_name}_z1_{t_idx}_{m}")
    z2 = prob.add_int(lb=0, ub=1, name=f"{base_name}_z2_{t_idx}_{m}")
    z3 = prob.add_int(lb=0, ub=1, name=f"{base_name}_z3_{t_idx}_{m}")

    # Constants
    delta = theta_f - theta_t
    delta_low = (-rate - P0) / droop
    delta_high = (rate - P0) / droop
    M = 20 * rate  # Big-M as per note; may need adjustment for angle constraints

    # Exactly one region active
    prob.add_cst(z1 + z2 + z3 >= 1, name=f"one_region_ge_{t_idx}_{m}")
    prob.add_cst(z1 + z2 + z3 <= 1, name=f"one_region_le_{t_idx}_{m}")

    # Region constraints
    # Region 1 (z1=1): saturated at -rate, delta <= delta_low
    prob.add_cst(delta <= delta_low + M * (1 - z1), name=f"region1_le_{t_idx}_{m}")

    # Region 2 (z2=1): droop, delta_low <= delta <= delta_high
    prob.add_cst(delta >= delta_low - M * (1 - z2), name=f"region2_ge_{t_idx}_{m}")
    prob.add_cst(delta <= delta_high + M * (1 - z2), name=f"region2_le_{t_idx}_{m}")

    # Region 3 (z3=1): saturated at +rate, delta >= delta_high
    prob.add_cst(delta >= delta_high - M * (1 - z3), name=f"region3_ge_{t_idx}_{m}")

    # Power constraints
    # Region 1: flow = -rate when z1=1
    prob.add_cst(flow >= -rate - M * (1 - z1), name=f"power1_ge_{t_idx}_{m}")
    prob.add_cst(flow <= -rate + M * (1 - z1), name=f"power1_le_{t_idx}_{m}")

    # Region 2: flow = P0 + droop * (theta_f - theta_t) when z2=1
    prob.add_cst(flow - (P0 + droop * delta) >= -M * (1 - z2), name=f"power2_ge_{t_idx}_{m}")
    prob.add_cst(flow - (P0 + droop * delta) <= M * (1 - z2), name=f"power2_le_{t_idx}_{m}")

    # Region 3: flow = rate when z3=1
    prob.add_cst(flow >= rate - M * (1 - z3), name=f"power3_ge_{t_idx}_{m}")
    prob.add_cst(flow <= rate + M * (1 - z3), name=f"power3_le_{t_idx}_{m}")

    return flow


def add_linear_hvdc_formulation(t: int,
                                Sbase: float,
                                hvdc_data_t: HvdcData,
                                hvdc_vars: HvdcVars,
                                bus_vars: BusVars,
                                prob: LpModel,
                                logger: Logger):
    """

    :param t:
    :param Sbase:
    :param hvdc_data_t:
    :param hvdc_vars:
    :param bus_vars:
    :param prob:
    :param logger:
    :return:
    """
    f_obj = 0.0
    for m in range(hvdc_data_t.nelm):

        fr = hvdc_data_t.F[m]
        to = hvdc_data_t.T[m]
        hvdc_vars.rates[t, m] = hvdc_data_t.rates[m]

        if hvdc_data_t.active[m]:

            if hvdc_data_t.control_mode_int[m] == HvdcControlType.type_0_free.idx():

                # use improved pmode3 formulation with three operating regions
                P0 = hvdc_data_t.Pset[m] / Sbase

                # convert MW/deg to pu/rad
                droop = hvdc_data_t.get_angle_droop_in_pu_rad_at(m, Sbase)
                if droop == 0.0:
                    # avoid division by zero in pmode3_formulation_impr
                    droop = 1e-20

                rate = hvdc_data_t.rates[m] / Sbase

                hvdc_vars.flows[t, m] = pmode3_formulation_impr(
                    prob=prob,
                    elm_idx=m,
                    t_idx=t,
                    m=m,
                    rate=rate,
                    P0=P0,
                    droop=droop,
                    theta_f=bus_vars.Va[t, fr],
                    theta_t=bus_vars.Va[t, to],
                    base_name="hvdc",
                    logger=logger
                )

                # add the injections matching the flow
                bus_vars.Pbalance[t, fr] += - hvdc_vars.flows[t, m]
                bus_vars.Pbalance[t, to] += hvdc_vars.flows[t, m]

            elif hvdc_data_t.control_mode_int[m] == HvdcControlType.type_1_Pset.idx():

                if hvdc_data_t.dispatchable[m]:

                    # declare the flow var
                    hvdc_vars.flows[t, m] = prob.add_var(lb=-hvdc_data_t.rates[m] / Sbase,
                                                         ub=hvdc_data_t.rates[m] / Sbase,
                                                         name=join("hvdc_flow_", [t, m], "_"))

                    # add the injections matching the flow
                    bus_vars.Pbalance[t, fr] += - hvdc_vars.flows[t, m]
                    bus_vars.Pbalance[t, to] += hvdc_vars.flows[t, m]

                else:

                    if hvdc_data_t.Pset[m] > hvdc_data_t.rates[m]:
                        P0 = hvdc_data_t.rates[m] / Sbase
                    elif hvdc_data_t.Pset[m] < -hvdc_data_t.rates[m]:
                        P0 = -hvdc_data_t.rates[m] / Sbase
                    else:
                        P0 = hvdc_data_t.Pset[m] / Sbase

                    # declare the flow var
                    hvdc_vars.flows[t, m] = prob.add_var(lb=P0, ub=P0,
                                                         name=join("hvdc_flow_", [t, m], "_"))

                    # add the injections matching the flow
                    bus_vars.Pbalance[t, fr] += - hvdc_vars.flows[t, m]
                    bus_vars.Pbalance[t, to] += hvdc_vars.flows[t, m]
            else:
                raise Exception('OPF: Unknown HVDC control mode {}'.format(hvdc_data_t.control_mode_int[m]))
        else:
            # not active, therefore the flow is exactly zero
            hvdc_vars.flows[t, m] = 0.0

    return f_obj


def add_linear_vsc_formulation(t: int,
                               Sbase: float,
                               vsc_data_t: ConverterData,
                               vsc_vars: VscVars,
                               bus_vars: BusVars,
                               prob: LpModel,
                               logger: Logger):
    """

    :param t:
    :param Sbase:
    :param vsc_data_t:
    :param vsc_vars:
    :param bus_vars:
    :param prob:
    :param logger:
    :return:
    """
    f_obj = 0.0
    any_dc_slack = False
    if np.any(vsc_data_t.active & (vsc_data_t.lcc_mode != 0)):
        logger.add_warning("Linear OPF approximates LCC active power without bridge losses or reactive constraints",
                           device="Converter")
    else:
        pass
    for m in range(vsc_data_t.nelm):

        fr = vsc_data_t.F[m]
        to = vsc_data_t.T[m]
        vsc_vars.rates[t, m] = vsc_data_t.rates[m]

        if vsc_data_t.active[m]:

            # declare the flow var
            lower: float = -vsc_data_t.rates[m] / Sbase
            upper: float = vsc_data_t.rates[m] / Sbase
            if vsc_data_t.lcc_mode[m] > 0:
                upper = 0.0
            elif vsc_data_t.lcc_mode[m] < 0:
                lower = 0.0
            else:
                pass
            vsc_vars.flows[t, m] = prob.add_var(lb=lower,
                                                ub=upper,
                                                name=join("vsc_flow_", [t, m], "_"))

            # add the injections matching the flow
            bus_vars.Pbalance[t, fr] += - vsc_vars.flows[t, m]
            bus_vars.Pbalance[t, to] += vsc_vars.flows[t, m]

            if (vsc_data_t.control1_int[m] == ConverterControlType.Vm_dc.idx() or
                    vsc_data_t.control2_int[m] == ConverterControlType.Vm_dc.idx() or
                    (vsc_data_t.lcc_mode[m] != 0 and vsc_data_t.lcc_control[m] == LccControlType.DcVoltage.idx())):
                # set the DC slack
                bus_vars.Vm[t, fr] = 1.0
                any_dc_slack = True

        else:
            # not active, therefore the flow is exactly zero
            vsc_vars.flows[t, m] = 0.0

    if not any_dc_slack and vsc_data_t.nelm > 0:
        logger.add_warning("No DC Slack! set Vm_dc in any of the converters")

    return f_obj


def add_linear_node_balance(t_idx: int,
                            vd: IntVec,
                            bus_data: BusData,
                            bus_vars: BusVars,
                            nodal_capacity_vars: NodalCapacityVars,
                            nodal_capacity_sign: float,
                            capacity_nodes_idx: IntVec,
                            prob: LpModel,
                            logger: Logger):
    """
    Add the Kirchhoff nodal equality
    :param t_idx: time step
    :param vd: List of slack node indices
    :param bus_data: BusData
    :param bus_vars: BusVars
    :param nodal_capacity_vars: NodalCapacityVars
    :param nodal_capacity_sign: Sign of the nodal capacity (>0: gen, <0: load)
    :param capacity_nodes_idx: IntVec
    :param prob: LpModel
    :param logger: Logger
    """

    # Note: At this point, Pbalance has all the devices' power summed up inside (including branches)

    if len(capacity_nodes_idx) > 0:
        if nodal_capacity_sign >= 0:
            bus_vars.Pbalance[t_idx, capacity_nodes_idx] += nodal_capacity_vars.P[t_idx, :]
            bus_vars.Pinj[t_idx, capacity_nodes_idx] += nodal_capacity_vars.P[t_idx, :]
        else:
            bus_vars.Pbalance[t_idx, capacity_nodes_idx] -= nodal_capacity_vars.P[t_idx, :]
            bus_vars.Pinj[t_idx, capacity_nodes_idx] -= nodal_capacity_vars.P[t_idx, :]

    # add the equality restrictions
    for k in range(bus_data.nbus):
        if isinstance(bus_vars.Pbalance[t_idx, k], (int, float)):
            bus_vars.kirchhoff[t_idx, k] = prob.add_cst(
                cst=bus_vars.Va[t_idx, k] == 0,
                name=join("island_bus_", [t_idx, k], "_")
            )
            logger.add_warning("bus isolated",
                               device=bus_data.names[k] + f'@t={t_idx}')
        else:
            bus_vars.kirchhoff[t_idx, k] = prob.add_cst(
                cst=bus_vars.Pbalance[t_idx, k] == 0,
                name=join("kirchoff_", [t_idx, k], "_")
            )

    Va = np.angle(bus_data.Vbus)
    for i in vd:
        prob.set_var_bounds(var=bus_vars.Va[t_idx, i], lb=Va[i], ub=Va[i])


def add_copper_plate_balance(t_idx: int,
                             bus_vars: BusVars,
                             prob: LpModel, ):
    """
    Add the copperplate equality
    :param t_idx: time step
    :param bus_vars: BusVars
    :param prob: LpModel
    """

    bus_vars.kirchhoff[t_idx, 0] = prob.add_cst(
        cst=sum(bus_vars.Pbalance[t_idx, :]) == 0,
        name=join("copper_plate_", [t_idx, 0], "_")
    )



def recover_fixed_direction_prices(model: PulpLpModel,
                                   symbolic: OpfVars,
                                   values: OpfVars,
                                   exact_direction: np.ndarray,
                                   logger: Logger) -> bool:
    """Calculate marginal values with integer decisions and loss directions fixed.

    :param model: Solved mixed-integer model.
    :param symbolic: Symbolic OPF variables and constraints.
    :param values: Solved OPF values to update with conditional marginal values.
    :param exact_direction: Branches whose direction already has an integer variable.
    :param logger: Simulation logger.
    :return: Whether the fixed-direction LP was solved successfully.
    """
    # Work on an independent model so the returned dispatch and original model remain intact.
    pricing_model: PulpLpModel = PulpLpModel(solver_type=model.solver_type)
    if isinstance(model.model.constraints, dict):
        pricing_model.model = copy.deepcopy(model.model)
    else:
        pricing_model.model = model.model.deepcopy()
    # Map each original decision to the corresponding variable in the independent model.
    original_variables: Dict[str, pulp.LpVariable] = dict()
    pricing_variables: Dict[str, pulp.LpVariable] = dict()
    variable: pulp.LpVariable
    for variable in model.model.variables():
        original_variables[variable.name] = variable
    for variable in pricing_model.model.variables():
        pricing_variables[variable.name] = variable

    # Retain the integer decisions from the dispatch while making the pricing problem continuous.
    name: str
    for name, variable in pricing_variables.items():
        if variable.cat == pulp.LpInteger:
            value: Union[float, None] = original_variables[name].value()
            if value is None:
                logger.add_warning("Cannot calculate marginal values: integer solution is unavailable")
                return False
            else:
                variable.lowBound = round(value)
                variable.upBound = round(value)
                variable.cat = pulp.LpContinuous
        else:
            pass

    # Fix the remaining absolute-flow directions to the solved operating point as well.
    t: int
    m: int
    for t in range(symbolic.nt):
        for m in range(symbolic.nbr):
            lower: float = symbolic.branch_vars.loss_flow_lower[t, m]
            upper: float = symbolic.branch_vars.loss_flow_upper[t, m]
            if lower < 0.0 < upper and not exact_direction[t, m]:
                flow: pulp.LpAffineExpression = symbolic.branch_vars.flows[t, m]
                z_flow: pulp.LpVariable = symbolic.branch_vars.z_flows[t, m]
                # Rebuild the expression with the copy's variables, keeping the original model untouched.
                flow_copy: pulp.LpAffineExpression = pulp.lpSum(list()) + flow.constant
                flow_variable: pulp.LpVariable
                coefficient: float
                for flow_variable, coefficient in flow.items():
                    flow_copy += coefficient * pricing_variables[flow_variable.name]
                sign: float = 1.0 if values.branch_vars.flows[t, m] >= 0.0 else -1.0
                pricing_model.add_cst(pricing_variables[z_flow.name] == sign * flow_copy)
            else:
                pass

    # Only a solved LP has valid row duals for the chosen operating point.
    if pricing_model.solve() != pricing_model.OPTIMAL:
        logger.add_warning("Cannot calculate marginal values: fixed-direction LP did not solve")
        return False
    else:
        constraints: Dict[str, pulp.LpConstraint] = dict(get_model_constraint_items(pricing_model.model))
        missing_duals: bool = False
        constraint: pulp.LpConstraint
        for constraint in constraints.values():
            if constraint.pi is None:
                missing_duals = True
            else:
                pass
        if missing_duals:
            logger.add_warning("Cannot calculate marginal values: the solver did not return row duals")
            return False
        else:
            pass
        # Copy solver duals to the corresponding public bus and storage results.
        k: int
        row: object
        for t in range(symbolic.nt):
            for k in range(symbolic.nbus):
                row = symbolic.bus_vars.kirchhoff[t, k]
                if isinstance(row, pulp.LpConstraint):
                    values.bus_vars.shadow_prices[t, k] = pricing_model.get_dual_value(constraints[row.name])
                else:
                    pass
            for k in range(symbolic.nb):
                row = symbolic.batt_vars.energy_balance[t, k]
                if isinstance(row, pulp.LpConstraint):
                    values.batt_vars.energy_value[t, k] = -pricing_model.get_dual_value(constraints[row.name])
                else:
                    pass
            for k in range(symbolic.n_fluid_node):
                row = symbolic.fluid_node_vars.water_balance[t, k]
                if isinstance(row, pulp.LpConstraint):
                    values.fluid_node_vars.fluid_value[t, k] = -pricing_model.get_dual_value(constraints[row.name])
                else:
                    pass
            for k in range(symbolic.n_as):
                row = symbolic.ancillary_service_vars.requirement_cst[t, k]
                if isinstance(row, pulp.LpConstraint):
                    values.ancillary_service_vars.prices[t, k] = pricing_model.get_dual_value(constraints[row.name])
                else:
                    pass
        return True

