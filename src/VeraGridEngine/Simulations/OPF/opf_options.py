# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List, Union, Tuple, TYPE_CHECKING
from VeraGridEngine.enumerations import (SolverType, MIPSolvers, ZonalGrouping, TimeGrouping, AcOpfMode, DeviceType,
                                         SubObjectType, MIPFramework, OpfDispatchMode)
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Devices.Events.contingency_group import ContingencyGroup
from VeraGridEngine.Devices.Aggregation.inter_aggregation_info import InterAggregationInfo
from VeraGridEngine.Simulations.options_template import OptionsTemplate
from VeraGridEngine.basic_structures import Vec, CxVec
from VeraGridEngine.Devices.Parents.editable_device import GCProp

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.Sddp.sddp_cut import SddpCut


class OptimalPowerFlowOptions(OptionsTemplate):
    """
    OptimalPowerFlowOptions
    """

    __slots__ = (
        "verbose",
        "solver",
        "time_grouping",
        "use_numerical_circuit_update",
        "zonal_grouping",
        "mip_solver",
        "power_flow_options",
        "skip_generation_limits",
        "consider_contingencies",
        "contingency_groups_used",
        "lodf_tolerance",
        "inter_aggregation_info",
        "dispatch_mode",
        "consider_ramps",
        "consider_time_up_down",
        "area_spinning_reserve",
        "quadratic_costs",
        "use_glsk_as_cost",
        "add_losses_approximation",
        "consider_branch_angle_limits",
        "consider_ancillary_services",
        "max_va",
        "max_vm",
        "report_formulation",
        "generate_report",
        "acopf_mode",
        "robust",
        "mip_framework",
        "ips_method",
        "ips_tolerance",
        "ips_iterations",
        "ips_trust_radius",
        "ips_init_with_pf",
        "ips_control_q_limits",
        "acopf_v0",
        "acopf_S0",
        "acopf_pf_converged",
        "sddp_cuts",
        "sddp_discount_factor",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(key="verbose", tpe=int),
        GCProp(key="solver", tpe=SolverType),
        GCProp(key="time_grouping", tpe=TimeGrouping),
        GCProp(key="use_numerical_circuit_update", tpe=bool),
        GCProp(key="zonal_grouping", tpe=ZonalGrouping),
        GCProp(key="mip_solver", tpe=MIPSolvers),
        GCProp(key="dispatch_mode", tpe=OpfDispatchMode),
        GCProp(key="power_flow_options", tpe=DeviceType.SimulationOptionsDevice),
        GCProp(key="skip_generation_limits", tpe=bool),
        GCProp(key="consider_contingencies", tpe=bool),
        GCProp(key="contingency_groups_used", tpe=SubObjectType.Array),
        GCProp(key="lodf_tolerance", tpe=float),
        GCProp(key="add_losses_approximation", tpe=bool),
        GCProp(key="consider_branch_angle_limits", tpe=bool),
        GCProp(key="consider_ancillary_services", tpe=bool),
        GCProp(key="use_glsk_as_cost", tpe=bool),
        GCProp(key="inter_aggregation_info", tpe=DeviceType.InterAggregationInfo),
        GCProp(key="consider_ramps", tpe=bool),
        GCProp(key="consider_time_up_down", tpe=bool),
        GCProp(key="area_spinning_reserve", tpe=bool),
        GCProp(key="quadratic_costs", tpe=bool),
        GCProp(key="report_formulation", tpe=bool),
        GCProp(key="generate_report", tpe=bool),
        GCProp(key="acopf_mode", tpe=AcOpfMode),
        GCProp(key="ips_method", tpe=SolverType),
        GCProp(key="ips_tolerance", tpe=float),
        GCProp(key="ips_iterations", tpe=int),
        GCProp(key="ips_trust_radius", tpe=float),
        GCProp(key="ips_init_with_pf", tpe=bool),
        GCProp(key="ips_control_q_limits", tpe=bool),
        GCProp(key="robust", tpe=bool),
        GCProp(key="acopf_v0", tpe=Vec),
        GCProp(key="acopf_S0", tpe=Vec),
        GCProp(key="acopf_pf_converged", tpe=bool),
    )

    def __init__(self,
                 verbose: int = 0,
                 solver: SolverType = SolverType.LINEAR_OPF,
                 dispatch_mode: OpfDispatchMode = OpfDispatchMode.Normal,
                 time_grouping: TimeGrouping = TimeGrouping.NoGrouping,
                 zonal_grouping: ZonalGrouping = ZonalGrouping.NoGrouping,
                 mip_solver=MIPSolvers.HIGHS,
                 power_flow_options: Union[None, PowerFlowOptions] = None,
                 consider_contingencies=False,
                 contingency_groups_used: List[ContingencyGroup] | None = None,
                 skip_generation_limits=False,
                 lodf_tolerance=0.001,
                 inter_aggregation_info: InterAggregationInfo | None = None,
                 consider_ramps=False,
                 consider_time_up_down=False,
                 area_spinning_reserve=False,
                 quadratic_costs: bool = False,
                 use_glsk_as_cost: bool = False,
                 add_losses_approximation: bool = False,
                 consider_branch_angle_limits: bool = False,
                 consider_ancillary_services: bool = False,
                 report_formulation: bool = False,
                 generate_report=False,
                 ips_method: SolverType = SolverType.NR,
                 ips_tolerance: float = 1e-4,
                 ips_iterations: int = 100,
                 ips_trust_radius: float = 1.0,
                 ips_init_with_pf: bool = False,
                 ips_control_q_limits: bool = False,
                 acopf_mode: AcOpfMode = AcOpfMode.ACOPFstd,
                 acopf_v0: CxVec | None = None,
                 acopf_S0: CxVec | None = None,
                 acopf_pf_converged: bool = True,
                 robust: bool = False,
                 mip_framework: MIPFramework = MIPFramework.PuLP,
                 sddp_cuts: List[SddpCut] | None = None,
                 sddp_discount_factor: float = 1.0,
                 use_numerical_circuit_update: bool = True):
        """
        Optimal power flow options
        :param verbose:
        :param solver:
        :param time_grouping:
        :param use_numerical_circuit_update: Reuse numerical data between time steps when possible.
        :param zonal_grouping:
        :param mip_solver:
        :param power_flow_options:
        :param consider_contingencies:
        :param contingency_groups_used:
        :param skip_generation_limits:
        :param lodf_tolerance:
        :param inter_aggregation_info:
        :param consider_ramps:
        :param consider_time_up_down:
        :param area_spinning_reserve:
        :param quadratic_costs:
        :param use_glsk_as_cost: if true, the GLSK values are used instead of the traditional costs
        :param add_losses_approximation: if true, add linear branch loss approximation
        :param consider_branch_angle_limits: if true, enforce branch angle difference limits (min <= theta_i - theta_j + phi_k <= max)
        :param consider_ancillary_services: if true, co-optimize AncillaryService reserve products
        :param report_formulation:
        :param generate_report:
        :param ips_method:
        :param ips_tolerance:
        :param ips_iterations:
        :param ips_trust_radius:
        :param ips_init_with_pf:
        :param ips_control_q_limits:
        :param acopf_mode:
        :param acopf_S0: Sbus initial solution
        :param acopf_v0: Voltage initial solution
        :param acopf_pf_converged: Whether the PF seed converged; finite failed-PF guesses may initialize
            bounded primal variables, but only a converged PF enables the AC/DC multiplier bootstrap.
        """
        OptionsTemplate.__init__(self, name="Optimal power flow options")

        self.verbose = verbose

        self.solver = solver

        self.time_grouping = time_grouping

        self.use_numerical_circuit_update: bool = use_numerical_circuit_update

        self.zonal_grouping = zonal_grouping

        self.mip_solver = mip_solver

        self.power_flow_options: PowerFlowOptions = power_flow_options if power_flow_options else PowerFlowOptions()

        self.skip_generation_limits = skip_generation_limits

        self.consider_contingencies = consider_contingencies

        self.contingency_groups_used: List[ContingencyGroup] = (contingency_groups_used
                                                                if contingency_groups_used is not None
                                                                else [])

        self.lodf_tolerance = lodf_tolerance

        self.inter_aggregation_info = inter_aggregation_info

        self.dispatch_mode = dispatch_mode

        self.consider_ramps = consider_ramps

        self.consider_time_up_down = consider_time_up_down

        self.area_spinning_reserve = area_spinning_reserve

        self.quadratic_costs = quadratic_costs

        self.use_glsk_as_cost = use_glsk_as_cost

        self.add_losses_approximation = add_losses_approximation

        self.consider_branch_angle_limits: bool = consider_branch_angle_limits

        self.consider_ancillary_services: bool = consider_ancillary_services

        self.max_va = 6.28

        self.max_vm = 1.0

        self.report_formulation: bool = report_formulation

        self.generate_report = generate_report

        self.acopf_mode = acopf_mode

        self.robust = robust

        self.mip_framework: MIPFramework = mip_framework

        # IPS settings
        self.ips_method: SolverType = ips_method
        self.ips_tolerance = ips_tolerance
        self.ips_iterations = ips_iterations
        self.ips_trust_radius = ips_trust_radius
        self.ips_init_with_pf = ips_init_with_pf
        self.ips_control_q_limits = ips_control_q_limits

        self.acopf_v0 = acopf_v0
        self.acopf_S0 = acopf_S0
        self.acopf_pf_converged = acopf_pf_converged
        self.sddp_cuts: List[SddpCut] | None = sddp_cuts
        self.sddp_discount_factor: float = float(sddp_discount_factor)
