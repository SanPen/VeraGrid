# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import Tuple

from VeraGridEngine.Simulations.options_template import OptionsTemplate
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_options import LinearAnalysisOptions
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.enumerations import AvailableTransferMode, SubObjectType, DeviceType
from VeraGridEngine.Devices.Parents.editable_device import GCProp



class OptimalNetTransferCapacityOptions(OptionsTemplate):
    """
    OptimalNetTransferCapacityOptions
    """

    __slots__ = (
        "sending_bus_idx",
        "receiving_bus_idx",
        "transfer_method",
        "loading_threshold_to_report",
        "skip_generation_limits",
        "transmission_reliability_margin",
        "branch_exchange_sensitivity",
        "use_branch_exchange_sensitivity",
        "branch_rating_contribution",
        "monitor_only_ntc_load_rule_branches",
        "consider_contingencies",
        "corrective_contingencies",
        "consider_slacks",
        "include_hvdc_exchange_sensitivity",
        "opf_options",
        "lin_options",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(key="sending_bus_idx", tpe=SubObjectType.Array),
        GCProp(key="receiving_bus_idx", tpe=SubObjectType.Array),
        GCProp(key="transfer_method", tpe=AvailableTransferMode),
        GCProp(key="loading_threshold_to_report", tpe=float),
        GCProp(key="skip_generation_limits", tpe=bool),
        GCProp(key="transmission_reliability_margin", tpe=float),
        GCProp(key="branch_exchange_sensitivity", tpe=float),
        GCProp(key="use_branch_exchange_sensitivity", tpe=bool),
        GCProp(key="branch_rating_contribution", tpe=float),
        GCProp(key="monitor_only_ntc_load_rule_branches", tpe=bool),
        GCProp(key="consider_contingencies", tpe=bool),
        GCProp(key="corrective_contingencies", tpe=bool),
        GCProp(key="consider_slacks", tpe=bool),
        GCProp(key="include_hvdc_exchange_sensitivity", tpe=bool),
        GCProp(key="opf_options", tpe=DeviceType.SimulationOptionsDevice),
        GCProp(key="lin_options", tpe=DeviceType.SimulationOptionsDevice),
    )

    def __init__(self,
                 sending_bus_idx: IntVec,
                 receiving_bus_idx: IntVec,
                 transfer_method: AvailableTransferMode = AvailableTransferMode.InstalledPower,
                 loading_threshold_to_report: float = 98.0,
                 skip_generation_limits: bool = True,
                 transmission_reliability_margin: float = 400.0,
                 branch_exchange_sensitivity: float = 5.0 / 100.0,
                 use_branch_exchange_sensitivity: bool = True,
                 branch_rating_contribution: float = 70 / 100.0,
                 monitor_only_ntc_load_rule_branches: bool = False,
                 consider_contingencies: bool = True,
                 corrective_contingencies: bool = False,
                 consider_slacks: bool = False,
                 include_hvdc_exchange_sensitivity: bool = False,
                 opf_options: OptimalPowerFlowOptions | None = None,
                 lin_options: LinearAnalysisOptions | None = None, ):
        """
        OptimalNetTransferCapacityOptions
        :param sending_bus_idx: array of area "from" bus indices
        :param receiving_bus_idx: array of area "to" bus indices
        :param transfer_method: AvailableTransferMode
        :param loading_threshold_to_report:
        :param skip_generation_limits:
        :param transmission_reliability_margin:
        :param branch_exchange_sensitivity:
        :param use_branch_exchange_sensitivity:
        :param branch_rating_contribution:
        :param monitor_only_ntc_load_rule_branches:
        :param consider_contingencies: if True, the contingency groups needed (contingency_groups_used)
                                       must be passed inside the opf_options
        :param corrective_contingencies: corrective N-1, meaning VSC/HVDC converters are dispatchable
                                         Set to False only for a conservative preventive (fixed-set-point) N-1,
                                         e.g. for a regulatory assessment or to reduce the problem size.
        :param consider_slacks: Add penalized relaxation variables to the NTC formulation
        :param include_hvdc_exchange_sensitivity: include HVDC flow in the exchange sensitivity (alpha) calculation
        :param opf_options: OptimalPowerFlowOptions
        :param lin_options: LinearAnalysisOptions
        """
        OptionsTemplate.__init__(self, name="OptimalNetTransferCapacityOptions")

        self.sending_bus_idx: IntVec = sending_bus_idx
        self.receiving_bus_idx: IntVec = receiving_bus_idx

        self.transfer_method: AvailableTransferMode = transfer_method
        self.loading_threshold_to_report: float = loading_threshold_to_report
        self.skip_generation_limits: bool = skip_generation_limits
        self.transmission_reliability_margin: float = transmission_reliability_margin
        self.branch_exchange_sensitivity: float = branch_exchange_sensitivity
        self.use_branch_exchange_sensitivity: bool = use_branch_exchange_sensitivity
        self.branch_rating_contribution: float = branch_rating_contribution
        self.monitor_only_ntc_load_rule_branches: bool = monitor_only_ntc_load_rule_branches
        self.consider_contingencies: bool = consider_contingencies
        self.corrective_contingencies: bool = corrective_contingencies
        self.consider_slacks: bool = consider_slacks
        self.include_hvdc_exchange_sensitivity: bool = include_hvdc_exchange_sensitivity

        if opf_options is None:
            self.opf_options = OptimalPowerFlowOptions()
        else:
            self.opf_options: OptimalPowerFlowOptions = opf_options

        if lin_options is None:
            self.lin_options = LinearAnalysisOptions()
        else:
            self.lin_options: LinearAnalysisOptions = lin_options

