# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, Union

import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.multi_circuit import FacilityDispatchGroup
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.DataStructures.battery_data import BatteryData
from VeraGridEngine.DataStructures.load_data import LoadData
from VeraGridEngine.basic_structures import Vec, IntVec, DateVec
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel, join
from VeraGridEngine.enumerations import BatteryDispatchMode
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    BusVars,
    BatteryVars,
    NodalCapacityVars,
    LoadVars,
    OpfVars,
    get_model_step_hours,
)


def add_linear_battery_formulation(t: Union[int, None],
                                   Sbase: float,
                                   time_array: DateVec,
                                   bus_vars: BusVars,
                                   batt_data_t: BatteryData,
                                   batt_vars: BatteryVars,
                                   prob: LpModel,
                                   unit_commitment: bool,
                                   ramp_constraints: bool,
                                   skip_generation_limits: bool,
                                   generation_expansion_planning: bool,
                                   energy_0: Vec,
                                   global_t: Union[int, None] = None):
    """
    Add MIP generation formulation
    :param t: time step, if None we assume single time step
    :param Sbase: base power (100 MVA)
    :param time_array: complete time array
    :param bus_vars: BusVars
    :param batt_data_t: BatteryData structure
    :param batt_vars: BatteryVars structure
    :param prob: ORTools problem
    :param unit_commitment: formulate unit commitment?
    :param ramp_constraints: formulate ramp constraints?
    :param skip_generation_limits: skip the generation limits?
    :param generation_expansion_planning: generation expansion planning?
    :param energy_0: initial value of the energy stored
    :param global_t: global time index, used to keep the first interval consistent across grouped runs
    :return objective function
    """
    f_obj = 0.0
    for k in range(batt_data_t.nelm):

        bus_idx = batt_data_t.bus_idx[k]

        if batt_data_t.active[k] and bus_idx > -1:

            # declare active power var (limits will be applied later)
            p_pos = prob.add_var(0, 1e20, join("batt_ppos_", [t, k], "_"))
            p_neg = prob.add_var(0, 1e20, join("batt_pneg_", [t, k], "_"))
            batt_vars.p[t, k] = p_pos - p_neg
            batt_vars.charge[t, k] = p_neg
            batt_vars.discharge[t, k] = p_pos

            # The battery energy recurrence is shared by both dispatchable and fixed-power
            # operation modes, so compute the modeled interval once before the dispatchability
            # split and reuse it in both paths.
            dt: float = get_model_step_hours(time_array=time_array, local_t=t, global_t=global_t)

            if batt_data_t.dispatchable[k]:

                if unit_commitment:

                    # declare unit commitment vars
                    batt_vars.starting_up[t, k] = prob.add_int(0, 1,
                                                               join("bat_starting_up_", [t, k], "_"))

                    batt_vars.producing[t, k] = prob.add_int(0, 1,
                                                             join("bat_producing_", [t, k], "_"))

                    batt_vars.shutting_down[t, k] = prob.add_int(0, 1,
                                                                 join("bat_shutting_down_", [t, k], "_"))

                    # operational cost (linear...)
                    f_obj += (batt_data_t.cost_1[k] * p_pos
                              + batt_data_t.cost_0[k] * batt_vars.producing[t, k])

                    # start-up cost
                    f_obj += batt_data_t.startup_cost[k] * batt_vars.starting_up[t, k]

                    # power boundaries of the generator
                    if not skip_generation_limits:
                        prob.add_cst(
                            cst=(batt_vars.p[t, k] >= (batt_data_t.pmin[k] / Sbase * batt_vars.producing[t, k])),
                            name=join("batt_geq_Pmin", [t, k], "_"))

                        prob.add_cst(
                            cst=(batt_vars.p[t, k] <= (batt_data_t.pmax[k] / Sbase * batt_vars.producing[t, k])),
                            name=join("batt_leq_Pmax", [t, k], "_"))

                    if t is not None:
                        if t == 0:
                            prob.add_cst(
                                cst=(batt_vars.starting_up[t, k] - batt_vars.shutting_down[t, k] ==
                                     batt_vars.producing[t, k] - float(batt_data_t.active[k])),
                                name=join("binary_bat_alg1_", [t, k], "_"))

                            prob.add_cst(
                                cst=batt_vars.starting_up[t, k] + batt_vars.shutting_down[t, k] <= 1,
                                name=join("binary_bat_alg2_", [t, k], "_"))
                        else:
                            prob.add_cst(
                                cst=(batt_vars.starting_up[t, k] - batt_vars.shutting_down[t, k] ==
                                     batt_vars.producing[t, k] - batt_vars.producing[t - 1, k]),
                                name=join("binary_bat_alg3_", [t, k], "_"))

                            prob.add_cst(
                                cst=batt_vars.starting_up[t, k] + batt_vars.shutting_down[t, k] <= 1,
                                name=join("binary_bat_alg4_", [t, k], "_"))
                else:
                    # No unit commitment

                    # Operational cost (linear...)
                    f_obj += (batt_data_t.cost_1[k] * p_pos) + batt_data_t.cost_0[k]

                    # power boundaries of the generator
                    if not skip_generation_limits:
                        prob.set_var_bounds(var=p_pos, lb=0, ub=+batt_data_t.pmax[k] / Sbase)
                        prob.set_var_bounds(var=p_neg, lb=0, ub=-batt_data_t.pmin[k] / Sbase)

                if ramp_constraints and t is not None:
                    if t > 0:

                        # add the ramp constraints
                        if batt_data_t.ramp_up[k] < batt_data_t.pmax[k] and \
                                batt_data_t.ramp_down[k] < batt_data_t.pmax[k]:
                            # if the ramp is actually sufficiently restrictive...
                            # - ramp_down · dt <= P(t) - P(t-1) <= ramp_up · dt
                            prob.add_cst(
                                cst=-batt_data_t.ramp_down[k] / Sbase * dt <= batt_vars.p[t, k] - batt_vars.p[t - 1, k])
                            prob.add_cst(
                                cst=batt_vars.p[t, k] - batt_vars.p[t - 1, k] <= batt_data_t.ramp_up[k] / Sbase * dt)

                # # # set the energy  value Et = E(t - 1) + dt * Pb / eff
                batt_vars.e[t, k] = prob.add_var(batt_data_t.e_min[k] / Sbase,
                                                 batt_data_t.e_max[k] / Sbase,
                                                 join("batt_e_", [t, k], "_"))

                if t > 0:
                    # energy falls when discharging (p_pos) and rises when charging (p_neg)
                    batt_vars.energy_balance[t, k] = prob.add_cst(
                        cst=(batt_vars.e[t, k] == batt_vars.e[t - 1, k]
                             + dt * (batt_data_t.charge_efficiency[k] * p_neg
                                     - p_pos / batt_data_t.discharge_efficiency[k])),
                        name=join("batt_energy_", [t, k], "_"))
                else:
                    # tie the first modeled interval to the provided initial energy
                    batt_vars.energy_balance[t, k] = prob.add_cst(
                        cst=(batt_vars.e[t, k] == energy_0[k] / Sbase
                             + dt * (batt_data_t.charge_efficiency[k] * p_neg
                                     - p_pos / batt_data_t.discharge_efficiency[k])),
                        name=join("batt_energy_", [t, k], "_"))

            else:

                # it is NOT dispatchable

                # Operational cost (linear...)
                f_obj += (batt_data_t.cost_1[k] * p_pos) + batt_data_t.cost_0[k]

                p: float = batt_data_t.p[k] / Sbase

                # the generator is not dispatchable at time step
                if p > 0:
                    # Positive fixed power means battery discharge, so the charging branch must
                    # stay at zero. This keeps the energy balance physically consistent.
                    prob.set_var_bounds(var=p_pos, lb=0, ub=p)
                    prob.set_var_bounds(var=p_neg, lb=0, ub=0)

                    batt_vars.shedding[t, k] = prob.add_var(0, p, join("bat_shedding_", [t, k], "_"))

                    prob.add_cst(
                        cst=batt_vars.p[t, k] == batt_data_t.p[k] / Sbase - batt_vars.shedding[t, k],
                        name=join("batt==PB-PBslack", [t, k], "_"))

                    f_obj += batt_data_t.cost_1[k] * batt_vars.shedding[t, k]

                elif p < 0:
                    # the negative sign is because P is already negative here
                    # Negative fixed power means battery charge, so the discharge branch must
                    # stay at zero. This prevents fake simultaneous charge/discharge flows.
                    prob.set_var_bounds(var=p_pos, lb=0, ub=0)
                    prob.set_var_bounds(var=p_neg, lb=0, ub=-p)

                    batt_vars.shedding[t, k] = prob.add_var(lb=0,
                                                            ub=-p,
                                                            name=join("bat_shedding_", [t, k], "_"))

                    prob.add_cst(
                        cst=batt_vars.p[t, k] == batt_data_t.p[k] / Sbase + batt_vars.shedding[t, k],
                        name=join("batt==PB+PBslack", [t, k], "_"))

                    f_obj += batt_data_t.cost_1[k] * batt_vars.shedding[t, k]

                else:
                    # Zero fixed power means neither charge nor discharge branch can move.
                    prob.set_var_bounds(var=p_pos, lb=0, ub=0)
                    prob.set_var_bounds(var=p_neg, lb=0, ub=0)

                batt_vars.producing[t, k] = 1
                batt_vars.shutting_down[t, k] = 0
                batt_vars.starting_up[t, k] = 0

                # The battery energy state must exist for every active battery, even when the
                # power is fixed by the profile. Otherwise a later dispatchable step cannot
                # reference a valid previous energy state.
                batt_vars.e[t, k] = prob.add_var(batt_data_t.e_min[k] / Sbase,
                                                 batt_data_t.e_max[k] / Sbase,
                                                 join("batt_e_", [t, k], "_"))

                if t > 0:
                    # The same signed power split is reused here: p_pos discharges the battery
                    # and p_neg charges it, so the state-of-charge continuity is preserved.
                    batt_vars.energy_balance[t, k] = prob.add_cst(
                        cst=(batt_vars.e[t, k] == batt_vars.e[t - 1, k]
                             + dt * (batt_data_t.charge_efficiency[k] * p_neg
                                     - p_pos / batt_data_t.discharge_efficiency[k])),
                        name=join("batt_energy_", [t, k], "_"))
                else:
                    # The first modeled interval must also carry the energy state forward from
                    # the provided initial condition, even if dispatch is disabled here.
                    batt_vars.energy_balance[t, k] = prob.add_cst(
                        cst=(batt_vars.e[t, k] == energy_0[k] / Sbase
                             + dt * (batt_data_t.charge_efficiency[k] * p_neg
                                     - p_pos / batt_data_t.discharge_efficiency[k])),
                        name=join("batt_energy_", [t, k], "_"))

            # add to the balance
            bus_vars.Pbalance[t, bus_idx] += batt_vars.p[t, k]

            # add to the net injections
            bus_vars.Pinj[t, bus_idx] += batt_vars.p[t, k]

            # add to the generation injections in case of inter-area
            bus_vars.Pgen[t, bus_idx] += batt_vars.p[t, k]

        else:
            # the generator is not available at a time step
            batt_vars.p[t, k] = 0.0

    return f_obj


def add_facility_battery_constraints(t: int,
                                     global_t: int | None,
                                     scn_idx: int,
                                     facility_groups: Dict[dev.Facility, FacilityDispatchGroup],
                                     nc: NumericalCircuit,
                                     mip_vars: OpfVars,
                                     prob: LpModel,
                                     skip_generation_limits: bool) -> None:
    """Limit restricted battery flows to their facility's actual production and demand.

    Budgets use gross generation and served demand, without prioritizing local
    consumption over charging. Grid-mode batteries do not consume these budgets.

    :param t: Local optimization time index.
    :param global_t: Profile time index, or None for snapshot values.
    :param scn_idx: Stochastic scenario column selected for the optimization.
    :param facility_groups: Precomputed device references and compiled indices per facility.
    :param nc: Compiled circuit at the profile time index.
    :param mip_vars: Optimization variables, in per unit.
    :param prob: Optimization model.
    :param skip_generation_limits: Whether generator power bounds are disabled.
    :return: None.
    """
    # Devices without a facility opt out and do not appear in these groups.
    for facility, group in facility_groups.items():
        label: str = facility.idtag
        charge: LpExp | float = 0.0
        discharge: LpExp | float = 0.0
        generation: LpExp | float = 0.0
        demand: LpExp | float = 0.0
        restricted: bool = False
        local_discharge: bool = False
        for battery, k in group.batteries.items():
            mode: BatteryDispatchMode = battery.get_dispatch_mode_prof_at(global_t, scn_idx)
            if (nc.battery_data.active[k] and nc.battery_data.bus_idx[k] >= 0
                    and mode != BatteryDispatchMode.Grid):
                restricted = True
                charge += mip_vars.batt_vars.charge[t, k]
                if mode == BatteryDispatchMode.PlantChargeAndDisCharge:
                    discharge += mip_vars.batt_vars.discharge[t, k]
                    local_discharge = True
                else:
                    pass
            else:
                pass

        # Skip resource devices entirely when this facility has no restricted batteries.
        if restricted:
            for generator, k in group.generators.items():
                if nc.generator_data.active[k] and nc.generator_data.bus_idx[k] >= 0:
                    p: LpExp | LpVar | float = mip_vars.gen_vars.p[t, k]
                    lower: float = min(0.0, nc.generator_data.p[k]) / nc.Sbase
                    upper: float = max(0.0, nc.generator_data.p[k]) / nc.Sbase
                    if nc.generator_data.dispatchable[k]:
                        lower = min(0.0, nc.generator_data.pmin[k]) / nc.Sbase
                        upper = max(0.0, nc.generator_data.pmax[k]) / nc.Sbase
                        if skip_generation_limits:
                            lower = -1e20
                            upper = 1e20
                        else:
                            pass
                    else:
                        pass
                    if lower < 0.0 < upper:
                        # Reversible generators must not invent production while consuming power.
                        producing: LpVar = prob.add_int(0, 1, f"facility_gen_direction_{t}_{k}")
                        positive: LpVar = prob.add_var(0, upper, f"facility_gen_supply_{t}_{k}")
                        negative: LpVar = prob.add_var(0, -lower, f"facility_gen_demand_{t}_{k}")
                        prob.add_cst(positive - negative == p, name=f"facility_gen_split_{t}_{k}")
                        prob.add_cst(positive <= upper * producing, name=f"facility_gen_positive_{t}_{k}")
                        prob.add_cst(negative <= -lower * (1 - producing), name=f"facility_gen_negative_{t}_{k}")
                        generation += positive
                        demand += negative
                    elif upper > 0.0:
                        generation += p
                    else:
                        demand -= p
                else:
                    pass

            # Static generation is negative load; shedding reduces served demand.
            for device, k in group.loads.items():
                if nc.load_data.active[k] and nc.load_data.bus_idx[k] >= 0:
                    if nc.load_data.S[k].real < 0.0:
                        generation -= mip_vars.load_vars.p[t, k]
                    else:
                        demand += mip_vars.load_vars.p[t, k]
                else:
                    pass

            # Each facility spends its generation and demand allowances only once.
            prob.add_cst(charge <= generation, name=f"facility_battery_charge_{t}_{label}")
            if local_discharge:
                prob.add_cst(discharge <= demand, name=f"facility_battery_discharge_{t}_{label}")
            else:
                pass
        else:
            pass


def add_nodal_capacity_formulation(t: Union[int, None],
                                   nodal_capacity_vars: NodalCapacityVars,
                                   nodal_capacity_sign: float,
                                   capacity_nodes_idx: IntVec,
                                   prob: LpModel):
    """
    Add MIP generation formulation
    :param t: time step, if None we assume single time step
    :param nodal_capacity_vars: NodalCapacityVars structure
    :param nodal_capacity_sign:
    :param capacity_nodes_idx: IntVec
    :param prob: ORTools problem
    :return objective function
    """
    f_obj = 0.0
    for k, idx in enumerate(capacity_nodes_idx):
        nodal_capacity_vars.P[t, k] = prob.add_var(lb=0.0,
                                                   ub=9999.9,
                                                   name=join("nodal_capacity_", [t, k], "_"))

        f_obj += -100 * nodal_capacity_vars.P[t, k]

    return f_obj


def add_linear_load_formulation(t: Union[int, None],
                                Sbase: float,
                                bus_vars: BusVars,
                                load_data_t: LoadData,
                                load_vars: LoadVars,
                                prob: LpModel):
    """
    Add MIP generation formulation
    :param t: time step, if None we assume single time step
    :param Sbase: base power (100 MVA)
    :param bus_vars: BusVars
    :param load_data_t: BatteryData structure
    :param load_vars: BatteryVars structure
    :param prob: ORTools problem
    :return objective function
    """
    f_obj = 0.0
    for k in range(load_data_t.nelm):

        bus_idx = load_data_t.bus_idx[k]

        if load_data_t.active[k] and bus_idx > -1:

            p_set = load_data_t.S[k].real / Sbase

            if p_set > 0.0:

                # assign load shedding variable
                load_vars.shedding[t, k] = prob.add_var(lb=0,
                                                        ub=p_set,
                                                        name=join("load_shedding_", [t, k], "_"))

                # store the load
                load_vars.p[t, k] = p_set - load_vars.shedding[t, k]

                load_vars.shedding_cost[t, k] = load_data_t.cost[k] * load_vars.shedding[t, k]

                # minimize the load shedding
                f_obj += load_vars.shedding_cost[t, k]
            else:
                # the load is negative, won't shed?
                load_vars.shedding[t, k] = 0.0

                # store the load
                load_vars.p[t, k] = load_data_t.S[k].real / Sbase

            # add to the balance
            bus_vars.Pbalance[t, bus_idx] += -load_vars.p[t, k]

            # add to the injections
            bus_vars.Pinj[t, bus_idx] += -load_vars.p[t, k]

        else:
            # the load is not available at time step
            load_vars.shedding[t, k] = 0.0

    return f_obj

