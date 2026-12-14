# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List, Tuple, Union, TYPE_CHECKING
import numpy as np
from scipy.sparse import csc_matrix

from VeraGridEngine.basic_structures import DateVec, Mat
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.Sddp.sddp_cut import SddpCut
else:
    pass


class BusVars:
    """
    Struct to store the bus related vars
    """

    __slots__ = (
        'Va',
        'Vm',
        'Pinj',
        'Pgen',
        'Pbalance',
        'kirchhoff',
        'shadow_prices',
    )

    def __init__(self, nt: int, n_elm: int):
        """
        BusVars structure
        :param nt: Number of time steps
        :param n_elm: Number of branches
        """
        self.Va = np.zeros((nt, n_elm), dtype=object)
        self.Vm = np.ones((nt, n_elm), dtype=object)
        self.Pinj = np.zeros((nt, n_elm), dtype=object)
        self.Pgen = np.zeros((nt, n_elm), dtype=object)
        self.Pbalance = np.zeros((nt, n_elm), dtype=object)
        self.kirchhoff = np.zeros((nt, n_elm), dtype=object)
        self.shadow_prices = np.zeros((nt, n_elm), dtype=float)

    def get_values(self, Sbase: float, model: LpModel) -> "BusVars":
        """
        Return an instance of this class where the array's content
        is not LP vars but their value
        :return: BusVars
        """
        nt, n_elm = self.Va.shape
        data = BusVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.Va[t, i] = model.get_value(self.Va[t, i])
                data.Vm[t, i] = model.get_value(self.Vm[t, i])
                data.Pinj[t, i] = model.get_value(self.Pinj[t, i]) * Sbase
                data.Pgen[t, i] = model.get_value(self.Pgen[t, i])
                data.Pbalance[t, i] = model.get_value(self.Pbalance[t, i]) * Sbase
                data.shadow_prices[t, i] = model.get_dual_value(self.kirchhoff[t, i])

        # format the arrays appropriately
        data.Va = data.Va.astype(float, copy=False)
        data.Vm = data.Vm.astype(float, copy=False)
        data.Pinj = data.Pinj.astype(float, copy=False)
        data.Pgen = data.Pgen.astype(float, copy=False)
        data.Pbalance = data.Pbalance.astype(float, copy=False)
        data.shadow_prices = data.shadow_prices.astype(float, copy=False)

        return data


class NodalCapacityVars:
    """
    Struct to store the nodal capacity related vars
    """

    __slots__ = (
        'P',
    )

    def __init__(self, nt: int, n_elm: int):
        """
        BusVars structure
        :param nt: Number of time steps
        :param n_elm: Number of buses to optimize the capacity for
        """
        self.P = np.zeros((nt, n_elm), dtype=object)  # in per-unit power

    def get_values(self, Sbase: float, model: LpModel) -> "NodalCapacityVars":
        """
        Return an instance of this class where the array's
        content is not LP vars but their value
        :return: BusVars
        """
        nt, n_elm = self.P.shape
        data = NodalCapacityVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.P[t, i] = model.get_value(self.P[t, i]) * Sbase

        # format the arrays appropriately
        data.P = data.P.astype(float, copy=False)

        return data


class LoadVars:
    """
    Struct to store the load related vars
    """

    __slots__ = (
        'shedding',
        'p',
        'shedding_cost',
    )

    def __init__(self, nt: int, n_elm: int):
        """
        LoadVars structure
        :param nt: Number of time steps
        :param n_elm: Number of branches
        """
        self.shedding = np.zeros((nt, n_elm), dtype=object)

        self.p = np.zeros((nt, n_elm), dtype=object)  # to be filled (no vars)

        self.shedding_cost = np.zeros((nt, n_elm), dtype=object)

    def get_values(self, Sbase: float, model: LpModel) -> "LoadVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :return: LoadVars
        """
        nt, n_elm = self.shedding.shape
        data = LoadVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.shedding[t, i] = model.get_value(self.shedding[t, i]) * Sbase
                data.p[t, i] = model.get_value(self.p[t, i]) * Sbase
                data.shedding_cost[t, i] = model.get_value(self.shedding_cost[t, i]) * Sbase

        # format the arrays appropriately
        data.shedding = data.shedding.astype(float, copy=False)
        data.p = data.p.astype(float, copy=False)
        data.shedding_cost = data.shedding_cost.astype(float, copy=False)

        return data


class GenerationVars:
    """
    Struct to store the generation vars
    """

    __slots__ = (
        'p',
        'dp',
        'shedding',
        'reserve',
        'producing',
        'starting_up',
        'shutting_down',
        'cost',
        'invested',
    )

    def __init__(self, nt: int, n_elm: int):
        """
        GenerationVars structure
        :param nt: Number of time steps
        :param n_elm: Number of generators
        """
        self.p = np.zeros((nt, n_elm), dtype=object)
        self.dp = np.zeros((nt, n_elm), dtype=object)
        self.shedding = np.zeros((nt, n_elm), dtype=object)
        self.reserve = np.zeros((nt, n_elm), dtype=object)
        self.producing = np.zeros((nt, n_elm), dtype=object)
        self.starting_up = np.zeros((nt, n_elm), dtype=object)
        self.shutting_down = np.zeros((nt, n_elm), dtype=object)
        self.cost = np.zeros((nt, n_elm), dtype=object)
        self.invested = np.zeros((nt, n_elm), dtype=object)

    def get_values(self,
                   Sbase: float,
                   model: LpModel,
                   gen_emissions_rates_matrix: csc_matrix,
                   gen_fuel_rates_matrix: csc_matrix) -> "GenerationVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :param Sbase: Base power (100 MVA)
        :param model: LpModel
        :param gen_emissions_rates_matrix: emissins rates matrix (n_emissions, n_gen)
        :param gen_fuel_rates_matrix: fuel rates matrix (n_fuels, n_gen)
        :return: GenerationVars
        """
        nt, n_elm = self.p.shape
        data = GenerationVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.p[t, i] = model.get_value(self.p[t, i]) * Sbase
                data.dp[t, i] = model.get_value(self.dp[t, i]) * Sbase
                data.shedding[t, i] = model.get_value(self.shedding[t, i]) * Sbase
                data.reserve[t, i] = model.get_value(self.reserve[t, i]) * Sbase
                data.producing[t, i] = model.get_value(self.producing[t, i])
                data.starting_up[t, i] = model.get_value(self.starting_up[t, i])
                data.shutting_down[t, i] = model.get_value(self.shutting_down[t, i])
                data.cost[t, i] = model.get_value(self.cost[t, i]) * Sbase
                data.invested[t, i] = model.get_value(self.invested[t, i])

        # format the arrays appropriately
        data.p = data.p.astype(float, copy=False)
        data.dp = data.dp.astype(float, copy=False)
        data.shedding = data.shedding.astype(float, copy=False)
        data.reserve = data.reserve.astype(float, copy=False)
        data.producing = data.producing.astype(bool, copy=False)
        data.starting_up = data.starting_up.astype(bool, copy=False)
        data.shutting_down = data.shutting_down.astype(bool, copy=False)
        data.cost = data.cost.astype(float, copy=False)
        data.invested = data.invested.astype(bool, copy=False)

        return data


class BatteryVars(GenerationVars):
    """
    struct extending the generation vars to handle the battery vars
    """

    __slots__ = (
        'e',
        'charge',
        'discharge',
        'energy_balance',
        'energy_value',
    )

    def __init__(self, nt: int, n_elm: int):
        """
        BatteryVars structure
        :param nt: Number of time steps
        :param n_elm: Number of branches
        """
        GenerationVars.__init__(self, nt=nt, n_elm=n_elm)
        self.e = np.zeros((nt, n_elm), dtype=object)
        self.charge: np.ndarray = np.zeros((nt, n_elm), dtype=object)
        self.discharge: np.ndarray = np.zeros((nt, n_elm), dtype=object)
        self.energy_balance: np.ndarray = np.zeros((nt, n_elm), dtype=object)
        self.energy_value: np.ndarray = np.zeros((nt, n_elm), dtype=float)

    def get_values(self, Sbase: float, model: LpModel,
                   gen_emissions_rates_matrix: csc_matrix = None,  # not needed but included for compatibiliy
                   gen_fuel_rates_matrix: csc_matrix = None  # not needed but included for compatibiliy
                   ) -> "BatteryVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :return: GenerationVars
        """
        nt, n_elm = self.p.shape
        data = BatteryVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.p[t, i] = model.get_value(self.p[t, i]) * Sbase
                data.e[t, i] = model.get_value(self.e[t, i]) * Sbase
                data.charge[t, i] = model.get_value(self.charge[t, i]) * Sbase
                data.discharge[t, i] = model.get_value(self.discharge[t, i]) * Sbase
                data.shedding[t, i] = model.get_value(self.shedding[t, i]) * Sbase
                data.producing[t, i] = model.get_value(self.producing[t, i])
                data.starting_up[t, i] = model.get_value(self.starting_up[t, i])
                data.shutting_down[t, i] = model.get_value(self.shutting_down[t, i])
                data.cost[t, i] = model.get_value(self.cost[t, i])
                data.invested[t, i] = model.get_value(self.invested[t, i])
                energy_balance: object = self.energy_balance[t, i]
                if isinstance(energy_balance, (int, float)):
                    data.energy_value[t, i] = 0.0
                else:
                    energy_balance_dual: float = model.get_dual_value(energy_balance)
                    # IMPORTANT BATTERY ENERGY VALUE SIGN CONVENTION:
                    # The LP equality is written as e[t] == e[t-1] + dt * (eff_c * p_neg - p_pos / eff_d).
                    # Because both the LP objective and e[t] are scaled by 1 / Sbase, the raw row dual has
                    # units of (currency / MWh) with the opposite sign of the marginal value of stored energy.
                    # Reporting -dual means positive values indicate stored MWh reduces the OPF objective cost.
                    data.energy_value[t, i] = -energy_balance_dual

            # format the arrays appropriately
            data.p = data.p.astype(float, copy=False)
            data.e = data.e.astype(float, copy=False)
            data.charge = data.charge.astype(float, copy=False)
            data.discharge = data.discharge.astype(float, copy=False)
            data.shedding = data.shedding.astype(float, copy=False)
            data.producing = data.producing.astype(int, copy=False)
            data.starting_up = data.starting_up.astype(int, copy=False)
            data.shutting_down = data.shutting_down.astype(int, copy=False)
            data.cost = data.cost.astype(float, copy=False)
            data.invested = data.invested.astype(bool, copy=False)
            data.energy_value = data.energy_value.astype(float, copy=False)

        return data


class BranchVars:
    """
    Struct to store the branch related vars
    """

    __slots__ = (
        'flows',
        'z_flows',
        'losses',
        'loss_flow_lower',
        'loss_flow_upper',
        'flow_slacks_pos',
        'flow_slacks_neg',
        'tap_angles',
        'flow_constraints_ub',
        'flow_constraints_lb',
        'overload_cost',
        'rates',
        'loading',
        'contingency_flow_data',
    )

    def __init__(self, nt: int, n_elm: int):
        """
        BranchVars structure
        :param nt: Number of time steps
        :param n_elm: Number of branches
        """
        self.flows = np.zeros((nt, n_elm), dtype=object)
        self.z_flows = np.zeros((nt, n_elm), dtype=object)  # absolute used with add_losses_approximation
        self.losses = np.zeros((nt, n_elm), dtype=object)  # absolute used with add_losses_approximation
        self.loss_flow_lower = np.zeros((nt, n_elm), dtype=float)
        self.loss_flow_upper = np.zeros((nt, n_elm), dtype=float)
        self.flow_slacks_pos = np.zeros((nt, n_elm), dtype=object)
        self.flow_slacks_neg = np.zeros((nt, n_elm), dtype=object)
        self.tap_angles = np.zeros((nt, n_elm), dtype=object)
        self.flow_constraints_ub = np.zeros((nt, n_elm), dtype=object)
        self.flow_constraints_lb = np.zeros((nt, n_elm), dtype=object)
        self.overload_cost = np.zeros((nt, n_elm), dtype=object)

        self.rates = np.zeros((nt, n_elm), dtype=float)
        self.loading = np.zeros((nt, n_elm), dtype=float)

        # t, m, c, contingency, negative_slack, positive_slack
        self.contingency_flow_data: List[Tuple[int, int, int, Union[float, LpVar, LpExp], LpVar, LpVar]] = list()

    def get_values(self, Sbase: float, model: LpModel) -> "BranchVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :return: BranchVars
        """
        nt, n_elm = self.flows.shape
        data = BranchVars(nt=nt, n_elm=n_elm)
        data.rates = self.rates

        for t in range(nt):
            for i in range(n_elm):
                data.flows[t, i] = model.get_value(self.flows[t, i]) * Sbase
                data.flow_slacks_pos[t, i] = model.get_value(self.flow_slacks_pos[t, i]) * Sbase
                data.flow_slacks_neg[t, i] = model.get_value(self.flow_slacks_neg[t, i]) * Sbase
                data.tap_angles[t, i] = model.get_value(self.tap_angles[t, i])
                data.flow_constraints_ub[t, i] = model.get_value(self.flow_constraints_ub[t, i])
                data.flow_constraints_lb[t, i] = model.get_value(self.flow_constraints_lb[t, i])
                data.overload_cost[t, i] = model.get_value(self.overload_cost[t, i]) * Sbase
                data.losses[t, i] = model.get_value(self.losses[t, i]) * Sbase

        for i in range(len(self.contingency_flow_data)):
            t, m, c, var, neg_slack, pos_slack = self.contingency_flow_data[i]
            self.contingency_flow_data[i] = (t, m, c,
                                             model.get_value(var),
                                             model.get_value(neg_slack),
                                             model.get_value(pos_slack))

        # format the arrays appropriately
        data.flows = data.flows.astype(float, copy=False)
        data.losses = data.losses.astype(float, copy=False)
        data.flow_slacks_pos = data.flow_slacks_pos.astype(float, copy=False)
        data.flow_slacks_neg = data.flow_slacks_neg.astype(float, copy=False)
        data.overload_cost = data.overload_cost.astype(float, copy=False)
        data.tap_angles = data.tap_angles.astype(float, copy=False)

        # compute loading
        data.loading = data.flows / (data.rates + 1e-20)

        return data

    def add_contingency_flow(self, t: int, m: int, c: int,
                             flow_var: Union[float, LpVar, LpExp],
                             neg_slack: LpVar,
                             pos_slack: LpVar):
        """
        Add contingency flow
        :param t: time index
        :param m: monitored index
        :param c: contingency group index
        :param flow_var: flow var
        :param neg_slack: negative flow slack variable
        :param pos_slack: positive flow slack variable
        """
        self.contingency_flow_data.append((t, m, c, flow_var, neg_slack, pos_slack))


class HvdcVars:
    """
    Struct to store the generation vars
    """

    __slots__ = ("flows", "rates", "loading")

    def __init__(self, nt: int, n_elm: int):
        """
        GenerationVars structure
        :param nt: Number of time steps
        :param n_elm: Number of branches
        """
        self.flows = np.zeros((nt, n_elm), dtype=object)

        self.rates = np.zeros((nt, n_elm), dtype=float)
        self.loading = np.zeros((nt, n_elm), dtype=float)

    def get_values(self, Sbase: float, model: LpModel) -> "HvdcVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :return: HvdcVars
        """
        nt, n_elm = self.flows.shape
        data = HvdcVars(nt=nt, n_elm=n_elm)
        data.rates = self.rates

        for t in range(nt):
            for i in range(n_elm):
                data.flows[t, i] = model.get_value(self.flows[t, i]) * Sbase

        # format the arrays appropriately
        data.flows = data.flows.astype(float, copy=False)

        data.loading = data.flows / (data.rates + 1e-20)

        return data


class VscVars:
    """
    Struct to store the generation vars
    """

    __slots__ = ("flows", "rates", "loading")

    def __init__(self, nt: int, n_elm: int):
        """
        GenerationVars structure
        :param nt: Number of time steps
        :param n_elm: Number of branches
        """
        self.flows = np.zeros((nt, n_elm), dtype=object)

        self.rates = np.zeros((nt, n_elm), dtype=float)
        self.loading = np.zeros((nt, n_elm), dtype=float)

    def get_values(self, Sbase: float, model: LpModel) -> "VscVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :return: VscVars
        """
        nt, n_elm = self.flows.shape
        data = VscVars(nt=nt, n_elm=n_elm)
        data.rates = self.rates

        for t in range(nt):
            for i in range(n_elm):
                data.flows[t, i] = model.get_value(self.flows[t, i]) * Sbase

        # format the arrays appropriately
        data.flows = data.flows.astype(float, copy=False)

        data.loading = data.flows / (data.rates + 1e-20)

        return data


class FluidNodeVars:
    """
    Struct to store the vars of nodes of fluid type
    """

    __slots__ = ("p2x_flow", "current_level", "spillage", "flow_in", "flow_out", "water_balance", "fluid_value")

    def __init__(self, nt: int, n_elm: int):
        """
        FluidNodeVars structure
        :param nt: Number of time steps
        :param n_elm: Number of nodes
        """

        # the objects below are extracted from data
        # self.min_level = np.zeros((nt, n_elm), dtype=float)  # m3
        # self.max_level = np.zeros((nt, n_elm), dtype=float)  # m3
        # self.initial_level = np.zeros((nt, n_elm), dtype=float)  # m3

        self.p2x_flow = np.zeros((nt, n_elm), dtype=object)  # m3
        self.current_level = np.zeros((nt, n_elm), dtype=object)  # m3
        self.spillage = np.zeros((nt, n_elm), dtype=object)  # m3/s
        self.flow_in = np.zeros((nt, n_elm), dtype=object)  # m3/s
        self.flow_out = np.zeros((nt, n_elm), dtype=object)  # m3/s
        self.water_balance = np.zeros((nt, n_elm), dtype=object)
        self.fluid_value = np.zeros((nt, n_elm), dtype=float)

    def get_values(self, model: LpModel) -> "FluidNodeVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :param model: LP model from where we extract the values
        :return: FluidNodeVars
        """
        nt, n_elm = self.p2x_flow.shape
        data = FluidNodeVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.p2x_flow[t, i] = model.get_value(self.p2x_flow[t, i])
                data.current_level[t, i] = model.get_value(self.current_level[t, i])
                data.spillage[t, i] = model.get_value(self.spillage[t, i])
                data.flow_in[t, i] = model.get_value(self.flow_in[t, i])
                data.flow_out[t, i] = model.get_value(self.flow_out[t, i])
                water_balance: object = self.water_balance[t, i]
                if isinstance(water_balance, (int, float)):
                    data.fluid_value[t, i] = 0.0
                else:
                    water_balance_dual: float = model.get_dual_value(water_balance)
                    # IMPORTANT FLUID VALUE SIGN CONVENTION:
                    # The LP dual belongs to the equality written as
                    # level[t] = previous_level + inflows - spillage - outflows.
                    # That raw row dual has the opposite sign of the intuitive
                    # marginal value of one extra stored m3 of fluid.  The public
                    # result therefore reports -dual so positive values mean that
                    # stored fluid reduces the OPF objective cost.
                    data.fluid_value[t, i] = -water_balance_dual

        # format the arrays appropriately
        data.p2x_flow = data.p2x_flow.astype(float, copy=False)
        data.current_level = data.current_level.astype(float, copy=False)
        data.spillage = data.spillage.astype(float, copy=False)
        data.flow_in = data.flow_in.astype(float, copy=False)
        data.flow_out = data.flow_out.astype(float, copy=False)
        data.fluid_value = data.fluid_value.astype(float, copy=False)

        # from the data object itself
        # data.min_level = self.min_level
        # data.max_level = self.max_level
        # data.initial_level = self.initial_level

        return data


class FluidPathVars:
    """
    Struct to store the vars of paths of fluid type
    """

    __slots__ = ("flow",)

    def __init__(self, nt: int, n_elm: int):
        """
        FluidPathVars structure
        :param nt: Number of time steps
        :param n_elm: Number of paths (rivers)
        """

        # from the data object
        # self.min_flow = np.zeros((nt, n_elm), dtype=float)  # m3/s
        # self.max_flow = np.zeros((nt, n_elm), dtype=float)  # m3/s

        self.flow = np.zeros((nt, n_elm), dtype=object)  # m3/s

    def get_values(self, model: LpModel) -> "FluidPathVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :param model: LP model from where we extract the values
        :return: FluidPathVars
        """
        nt, n_elm = self.flow.shape
        data = FluidPathVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.flow[t, i] = model.get_value(self.flow[t, i])

        # format the arrays appropriately
        data.flow = data.flow.astype(float, copy=False)

        # data.min_flow = self.min_flow
        # data.max_flow = self.max_flow

        return data


class FluidInjectionVars:
    """
    Struct to store the vars of injections of fluid type
    """

    __slots__ = ("flow",)

    def __init__(self, nt: int, n_elm: int):
        """
        FluidInjectionVars structure
        :param nt: Number of time steps
        :param n_elm: Number of elements moving fluid
        """

        self.flow = np.zeros((nt, n_elm), dtype=object)  # m3/s

    def get_values(self, model: LpModel) -> "FluidInjectionVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :param model: LP model from where we extract the values
        :return: FluidInjectionVars
        """
        nt, n_elm = self.flow.shape
        data = FluidInjectionVars(nt=nt, n_elm=n_elm)

        for t in range(nt):
            for i in range(n_elm):
                data.flow[t, i] = model.get_value(self.flow[t, i])

        # format the arrays appropriately
        data.flow = data.flow.astype(float, copy=False)

        return data


class SystemVars:
    """
    Struct to store the system vars
    """

    __slots__ = (
        "system_fuel",
        "system_emissions",
        "system_unit_energy_cost",
        "system_total_energy_cost",
        "power_by_technology",
    )

    def __init__(self, nt: int):
        """
        SystemVars structure
        :param nt: Number of time steps
        """
        self.system_fuel = np.zeros(nt, dtype=float)
        self.system_emissions = np.zeros(nt, dtype=float)
        self.system_unit_energy_cost = np.zeros(nt, dtype=float)
        self.system_total_energy_cost = np.zeros(nt, dtype=float)
        self.power_by_technology = np.zeros(nt, dtype=float)

    def compute(self,
                gen_emissions_rates_matrix: csc_matrix,
                gen_fuel_rates_matrix: csc_matrix,
                gen_tech_shares_matrix: csc_matrix,
                batt_tech_shares_matrix: csc_matrix,
                gen_p: Mat,
                gen_cost: Mat,
                batt_p: Mat,
                shedding_cost: Mat):
        """
        Compute the system values
        :param gen_emissions_rates_matrix: emissions rates matrix (n_emissions, n_gen)
        :param gen_fuel_rates_matrix: fuel rates matrix (n_fuels, n_gen)
        :param gen_tech_shares_matrix: technology shares of the generators
        :param batt_tech_shares_matrix technology shares of the batteries
        :param gen_p: Generation power values (nt, ngen)
        :param gen_cost: Generation cost values (nt, ngen)
        :param batt_p: Battery power values (nt, nbatt)
        :param shedding_cost: Shedding cost values (nt, ngen)
        """
        self.system_fuel = (gen_fuel_rates_matrix * gen_p.T).T
        self.system_emissions = (gen_emissions_rates_matrix * gen_p.T).T
        self.power_by_technology = (gen_tech_shares_matrix * gen_p.T).T
        self.power_by_technology += (batt_tech_shares_matrix * batt_p.T).T

        with np.errstate(divide='ignore', invalid='ignore'):  # numpy magic to ignore the zero divisions

            self.system_total_energy_cost = np.nan_to_num(gen_cost).sum(axis=1)
            self.system_total_energy_cost += np.nan_to_num(shedding_cost).sum(axis=1)

            self.system_unit_energy_cost = self.system_total_energy_cost / np.nan_to_num(gen_p).sum(axis=1)

        return self


class OpfVars:
    """
    Structure to host the opf variables
    """

    __slots__ = (
        "nt",
        "nbus",
        "ng",
        "nb",
        "nl",
        "nbr",
        "n_hvdc",
        "n_vsc",
        "n_fluid_node",
        "n_fluid_path",
        "n_fluid_inj",
        "n_cap_buses",
        "n_as",
        "acceptable_solution",
        "bus_vars",
        "nodal_capacity_vars",
        "load_vars",
        "gen_vars",
        "batt_vars",
        "branch_vars",
        "hvdc_vars",
        "vsc_vars",
        "fluid_node_vars",
        "fluid_path_vars",
        "fluid_inject_vars",
        "ancillary_service_vars",
        "sys_vars",
        "fobj_value",
        "future_cost_var",
        "expected_future_cost",
    )

    def __init__(self, nt: int, nbus: int, ng: int, nb: int, nl: int, nbr: int, n_hvdc: int, n_vsc: int,
                 n_fluid_node: int,
                 n_fluid_path: int, n_fluid_inj: int, n_cap_buses: int, n_as: int = 0):
        """
        Constructor
        :param nt: number of time steps
        :param nbus: number of nodes
        :param ng: number of generators
        :param nb: number of batteries
        :param nl: number of loads
        :param nbr: number of branches
        :param n_hvdc: number of HVDC
        :param n_fluid_node: number of fluid nodes
        :param n_fluid_path: number of fluid paths
        :param n_fluid_inj: number of fluid injections
        """
        self.nt = nt
        self.nbus = nbus
        self.ng = ng
        self.nb = nb
        self.nl = nl
        self.nbr = nbr
        self.n_hvdc = n_hvdc
        self.n_vsc = n_vsc
        self.n_fluid_node = n_fluid_node
        self.n_fluid_path = n_fluid_path
        self.n_fluid_inj = n_fluid_inj
        self.n_cap_buses = n_cap_buses
        self.n_as: int = n_as

        self.acceptable_solution = False
        self.fobj_value: float = 0.0
        self.future_cost_var: object = 0.0
        self.expected_future_cost: float = 0.0

        self.bus_vars = BusVars(nt=nt, n_elm=nbus)
        self.nodal_capacity_vars = NodalCapacityVars(nt=nt, n_elm=n_cap_buses)
        self.load_vars = LoadVars(nt=nt, n_elm=nl)
        self.gen_vars = GenerationVars(nt=nt, n_elm=ng)
        self.batt_vars = BatteryVars(nt=nt, n_elm=nb)
        self.branch_vars = BranchVars(nt=nt, n_elm=nbr)
        self.hvdc_vars = HvdcVars(nt=nt, n_elm=n_hvdc)
        self.vsc_vars = VscVars(nt=nt, n_elm=n_vsc)

        self.fluid_node_vars = FluidNodeVars(nt=nt, n_elm=n_fluid_node)
        self.fluid_path_vars = FluidPathVars(nt=nt, n_elm=n_fluid_path)
        self.fluid_inject_vars = FluidInjectionVars(nt=nt, n_elm=n_fluid_inj)
        self.ancillary_service_vars = AncillaryServiceVars(nt=nt, n_as=n_as, ng=ng, nb=nb)

        self.sys_vars = SystemVars(nt=nt)

    def get_values(self, Sbase: float, model: LpModel,
                   gen_emissions_rates_matrix: csc_matrix,
                   gen_fuel_rates_matrix: csc_matrix,
                   gen_tech_shares_matrix: csc_matrix,
                   batt_tech_shares_matrix: csc_matrix,
                   fluid_volume_scale_m3: float = 1.0) -> "OpfVars":
        """
        Return an instance of this class where the arrays content are not LP vars but their value
        :return: OpfVars instance
        """
        data = OpfVars(nt=self.nt,
                       nbus=self.nbus,
                       ng=self.ng,
                       nb=self.nb,
                       nl=self.nl,
                       nbr=self.nbr,
                       n_hvdc=self.n_hvdc,
                       n_vsc=self.n_vsc,
                       n_fluid_node=self.n_fluid_node,
                       n_fluid_path=self.n_fluid_path,
                       n_fluid_inj=self.n_fluid_inj,
                       n_cap_buses=self.n_cap_buses,
                       n_as=self.n_as)

        data.bus_vars = self.bus_vars.get_values(Sbase, model)
        data.nodal_capacity_vars = self.nodal_capacity_vars.get_values(Sbase, model)
        data.load_vars = self.load_vars.get_values(Sbase, model)
        data.gen_vars = self.gen_vars.get_values(Sbase=Sbase,
                                                 model=model,
                                                 gen_emissions_rates_matrix=gen_emissions_rates_matrix,
                                                 gen_fuel_rates_matrix=gen_fuel_rates_matrix)
        data.batt_vars = self.batt_vars.get_values(Sbase, model)
        data.branch_vars = self.branch_vars.get_values(Sbase, model)
        data.hvdc_vars = self.hvdc_vars.get_values(Sbase, model)
        data.vsc_vars = self.vsc_vars.get_values(Sbase, model)
        data.fluid_node_vars = self.fluid_node_vars.get_values(model)
        # The formulation may keep reservoir state in hm3 for numerical conditioning.
        # Public OPF/SDDP results remain physical m3 and currency/m3 at this boundary.
        data.fluid_node_vars.current_level *= fluid_volume_scale_m3
        data.fluid_node_vars.fluid_value /= fluid_volume_scale_m3
        data.fluid_path_vars = self.fluid_path_vars.get_values(model)
        data.fluid_inject_vars = self.fluid_inject_vars.get_values(model)
        data.ancillary_service_vars = self.ancillary_service_vars.get_values(Sbase=Sbase, model=model)
        data.sys_vars = self.sys_vars.compute(gen_emissions_rates_matrix=gen_emissions_rates_matrix,
                                              gen_fuel_rates_matrix=gen_fuel_rates_matrix,
                                              gen_tech_shares_matrix=gen_tech_shares_matrix,
                                              batt_tech_shares_matrix=batt_tech_shares_matrix,
                                              gen_p=data.gen_vars.p,
                                              batt_p=data.batt_vars.p,
                                              gen_cost=data.gen_vars.cost,
                                              shedding_cost=data.load_vars.shedding_cost)

        data.acceptable_solution = self.acceptable_solution
        data.fobj_value = self.fobj_value
        data.expected_future_cost = float(model.get_value(self.future_cost_var))

        return data


class AncillaryServiceVars:
    """
    Struct to store ancillary service reserve allocation, shortage, and price variables.
    """

    __slots__ = (
        "nt",
        "n_as",
        "ng",
        "nb",
        "gen_alloc",
        "batt_alloc",
        "allocation",
        "shortage",
        "requirement_cst",
        "prices",
    )

    def __init__(self, nt: int, n_as: int, ng: int, nb: int) -> None:
        """
        Initialize AncillaryServiceVars arrays.

        :param nt: Number of time steps
        :param n_as: Number of ancillary services
        :param ng: Number of generators
        :param nb: Number of batteries
        """
        self.nt: int = nt
        self.n_as: int = n_as
        self.ng: int = ng
        self.nb: int = nb
        self.gen_alloc: np.ndarray = np.zeros((nt, n_as, ng), dtype=object)
        self.batt_alloc: np.ndarray = np.zeros((nt, n_as, nb), dtype=object)
        self.allocation: np.ndarray = np.zeros((nt, n_as), dtype=float)
        self.shortage: np.ndarray = np.zeros((nt, n_as), dtype=object)
        self.requirement_cst: np.ndarray = np.zeros((nt, n_as), dtype=object)
        self.prices: np.ndarray = np.zeros((nt, n_as), dtype=float)

    def get_values(self, Sbase: float, model: LpModel) -> "AncillaryServiceVars":
        """
        Extract solved numerical values (MW and Currency/MWh) from LP variables.

        :param Sbase: System base power (MVA)
        :param model: Solved LpModel instance
        :return: AncillaryServiceVars with numeric arrays
        """
        data: AncillaryServiceVars = AncillaryServiceVars(
            nt=self.nt,
            n_as=self.n_as,
            ng=self.ng,
            nb=self.nb,
        )
        t: int
        s: int
        k: int
        for t in range(self.nt):
            for s in range(self.n_as):
                total_mw: float = 0.0
                for k in range(self.ng):
                    val_g: float = float(model.get_value(self.gen_alloc[t, s, k])) * Sbase
                    data.gen_alloc[t, s, k] = val_g
                    total_mw += val_g
                for k in range(self.nb):
                    val_b: float = float(model.get_value(self.batt_alloc[t, s, k])) * Sbase
                    data.batt_alloc[t, s, k] = val_b
                    total_mw += val_b
                data.allocation[t, s] = total_mw
                data.shortage[t, s] = float(model.get_value(self.shortage[t, s])) * Sbase
                data.prices[t, s] = float(model.get_dual_value(self.requirement_cst[t, s]))

        data.gen_alloc = data.gen_alloc.astype(float, copy=False)
        data.batt_alloc = data.batt_alloc.astype(float, copy=False)
        data.shortage = data.shortage.astype(float, copy=False)
        data.prices = data.prices.astype(float, copy=False)
        return data


def get_time_increment_seconds(time_array: DateVec, idx: int) -> float:
    """
    Return the duration represented by a time step.
    """
    if len(time_array) <= 1:
        return 3600.0
    if idx > 0:
        return (time_array[idx] - time_array[idx - 1]).total_seconds()
    return (time_array[1] - time_array[0]).total_seconds()


def get_time_increment_hours(time_array: DateVec, idx: int) -> float:
    """
    Return the duration represented by a time step in hours.
    """
    return get_time_increment_seconds(time_array=time_array, idx=idx) / 3600.0


def get_model_step_hours(time_array: DateVec, local_t: int, global_t: Union[int, None]) -> float:
    """
    Return the time-step duration in hours for a local optimization row.
    """
    idx = local_t if global_t is None else global_t
    return get_time_increment_hours(time_array=time_array, idx=idx)


def get_min_time_window(time_array: DateVec, local_t: int, min_hours: float) -> list[int]:
    """
    Return the backward-looking window of indices that must honor a minimum up/down duration.
    """
    if min_hours <= 0.0:
        return list()

    covered_hours = 0.0
    window: list[int] = list()
    tau = local_t
    while tau >= 0 and covered_hours + 1e-12 < min_hours:
        window.append(tau)
        covered_hours += get_time_increment_hours(time_array, tau)
        tau -= 1

    return window

