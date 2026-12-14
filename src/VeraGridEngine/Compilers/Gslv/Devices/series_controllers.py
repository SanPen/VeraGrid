# SPDX-License-Identifier: MPL-2.0
"""Export series controllers without discarding their control equations or links."""
from __future__ import annotations

import numpy as np

from VeraGridEngine.Compilers.Gslv.activation import pg, build_status_dict
from VeraGridEngine.Compilers.Gslv.common import fill_profile
from VeraGridEngine.Devices.Aggregation.branch_group import BranchGroup
from VeraGridEngine.Devices.Branches.tcsc import TCSC
from VeraGridEngine.Devices.Branches.sssc import SSSC
from VeraGridEngine.Devices.Branches.ipfc import IPFC
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Profiles.sparse_array_enum import SparseArrayEnum
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.enumerations import TcscControlMode, UpfcControlMode


def fill_series_branch(source: BranchParent, target: "pg.BranchParent",
                       groups: dict[BranchGroup, "pg.BranchGroup"],
                       use_time_series: bool, n_time: int,
                       time_indices: IntVec | None, scn_idx: int) -> None:
    """Transfer branch metadata and bulk selected profiles.

    :param source: Source branch.
    :param target: Native branch.
    :param groups: Converted branch-group lookup.
    :param use_time_series: Whether profiles are exported.
    :param n_time: Exported time count.
    :param time_indices: Selected source times.
    :param scn_idx: Selected source scenario.
    :return: None.
    """
    target.group = groups.get(source.group, None)
    target.mttf = source.mttf
    target.mttr = source.mttr
    target.capex = source.capex
    target.opex = source.opex
    target.build_status = build_status_dict[source.build_status]
    target.monitor_loading.fill(source.monitor_loading)
    target.reducible = source.reducible
    target.set_contingency_enabled_val(source.contingency_enabled)
    target.set_design_rate_val(source.design_rate)
    # The profiles cross the boundary once per field, never once per time step.
    fill_profile(target.active, source.active_prof, use_time_series, time_indices,
                 n_time, source.active, scn_idx)
    fill_profile(target.rate, source.rate_prof, use_time_series, time_indices,
                 n_time, source.rate, scn_idx)
    fill_profile(target.cost, source.Cost_prof, use_time_series, time_indices,
                 n_time, source.Cost, scn_idx)
    fill_profile(target.contingency_factor, source.contingency_factor_prof, use_time_series,
                 time_indices, n_time, source.contingency_factor, scn_idx)
    fill_profile(target.protection_rating_factor, source.protection_rating_factor_prof,
                 use_time_series, time_indices, n_time, source.protection_rating_factor, scn_idx)


def fill_tcsc_mode(source: TCSC, target: "pg.Tcsc", use_time_series: bool,
                   time_indices: IntVec | None, scn_idx: int) -> None:
    """Translate typed TCSC modes while retaining sparse scenario profiles.

    :param source: Source TCSC.
    :param target: Native TCSC.
    :param use_time_series: Whether to copy the profile.
    :param time_indices: Selected source times.
    :param scn_idx: Source scenario column.
    :return: None.
    """
    modes: dict[TcscControlMode, pg.TcscControlMode] = {
        TcscControlMode.ActivePower: pg.TcscControlMode.ActivePower,
        TcscControlMode.FixedReactance: pg.TcscControlMode.FixedReactance,
    }
    if use_time_series:
        if source.control_mode_prof.is_sparse:
            # Slice the selected sparse column before translating enum values.
            sparse: SparseArrayEnum = source.control_mode_prof.sparse_arrays[scn_idx]
            if time_indices is None:
                pass
            else:
                sparse = sparse.slice(time_indices)
            data: dict[int, pg.TcscControlMode] = {i: modes[value] for i, value in sparse.get_map().items()}
            target.control_mode_prof.init_sparse(default_value=modes[sparse.default_value], data=data)
        else:
            values: np.ndarray = source.control_mode_prof.toarray()
            if source.control_mode_prof.n_cols > 1:
                values = values[:, scn_idx]
            else:
                pass
            if time_indices is None:
                pass
            else:
                values = values[time_indices]
            target.control_mode_prof.init_dense([modes[value] for value in values])
    else:
        target.control_mode_prof.fill(modes[source.control_mode])


def add_series_controllers(circuit: MultiCircuit, gslv_grid: "pg.MultiCircuit",
                           bus_dict: dict[str, "pg.Bus"],
                           branch_groups_dict: dict[BranchGroup, "pg.BranchGroup"],
                           use_time_series: bool, n_time: int,
                           time_indices: IntVec | None, scn_idx: int) -> None:
    """Export TCSC, SSSC and IPFC controls in their native branch order.

    :param circuit: Source circuit.
    :param gslv_grid: Destination circuit.
    :param bus_dict: Converted buses by identifier.
    :param branch_groups_dict: Converted branch groups.
    :param use_time_series: Whether profiles are exported.
    :param n_time: Exported time count.
    :param time_indices: Selected source times.
    :param scn_idx: Source scenario column.
    :return: None.
    """
    tcsc: TCSC
    for tcsc in circuit.tcsc_devices:
        mode: pg.TcscControlMode = (pg.TcscControlMode.FixedReactance
            if tcsc.control_mode == TcscControlMode.FixedReactance else pg.TcscControlMode.ActivePower)
        target_tcsc: pg.Tcsc = pg.Tcsc(
            nt=n_time, bus_from=bus_dict[tcsc.bus_from.idtag], bus_to=bus_dict[tcsc.bus_to.idtag],
            name=tcsc.name, idtag=tcsc.idtag, code=str(tcsc.code), active=tcsc.active,
            r=tcsc.R, x=tcsc.X, x_min=tcsc.X_min, x_max=tcsc.X_max,
            Pfset=tcsc.Pfset, control_mode=mode, rate=tcsc.rate)
        fill_series_branch(tcsc, target_tcsc, branch_groups_dict, use_time_series, n_time, time_indices, scn_idx)
        fill_profile(target_tcsc.X_prof, tcsc.X_prof, use_time_series, time_indices, n_time, tcsc.X, scn_idx)
        fill_profile(target_tcsc.Pfset_prof, tcsc.Pfset_prof, use_time_series,
                     time_indices, n_time, tcsc.Pfset, scn_idx)
        fill_tcsc_mode(tcsc, target_tcsc, use_time_series, time_indices, scn_idx)
        gslv_grid.add_tcsc(target_tcsc)

    sssc: SSSC
    for sssc in circuit.sssc_devices:
        target_sssc: pg.Sssc = pg.Sssc(
            nt=n_time, bus_from=bus_dict[sssc.bus_from.idtag], bus_to=bus_dict[sssc.bus_to.idtag],
            name=sssc.name, idtag=sssc.idtag, code=str(sssc.code), active=sssc.active,
            r=sssc.R, x=sssc.X, Pfset=sssc.Pfset, Vcr_max=sssc.Vcr_max, rate=sssc.rate)
        fill_series_branch(sssc, target_sssc, branch_groups_dict, use_time_series, n_time, time_indices, scn_idx)
        fill_profile(target_sssc.Pfset_prof, sssc.Pfset_prof, use_time_series,
                     time_indices, n_time, sssc.Pfset, scn_idx)
        gslv_grid.add_sssc(target_sssc)

    # Resolve links only after every converter exists, including forward references.
    converted: dict[str, pg.Ipfc] = dict()
    ipfc: IPFC
    for ipfc in circuit.ipfc_devices:
        ipfc_mode: pg.UpfcControlMode = (pg.UpfcControlMode.SeriesVoltage
            if ipfc.control_mode == UpfcControlMode.SeriesVoltage else pg.UpfcControlMode.PowerFlow)
        target_ipfc: pg.Ipfc = pg.Ipfc(
            nt=n_time, bus_from=bus_dict[ipfc.bus_from.idtag], bus_to=bus_dict[ipfc.bus_to.idtag],
            name=ipfc.name, idtag=ipfc.idtag, code=str(ipfc.code), active=ipfc.active,
            r=ipfc.R, x=ipfc.X, Pfset=ipfc.Pfset, Qfset=ipfc.Qfset,
            Vcr_max=ipfc.Vcr_max, control_mode=ipfc_mode, Vcr_mag=ipfc.Vcr_mag,
            Vcr_angle=ipfc.Vcr_angle, is_master=ipfc.is_master, rate=ipfc.rate)
        fill_series_branch(ipfc, target_ipfc, branch_groups_dict, use_time_series, n_time, time_indices, scn_idx)
        fill_profile(target_ipfc.Pfset_prof, ipfc.Pfset_prof, use_time_series,
                     time_indices, n_time, ipfc.Pfset, scn_idx)
        fill_profile(target_ipfc.Qfset_prof, ipfc.Qfset_prof, use_time_series,
                     time_indices, n_time, ipfc.Qfset, scn_idx)
        gslv_grid.add_ipfc(target_ipfc)
        converted[ipfc.idtag] = target_ipfc
    for ipfc in circuit.ipfc_devices:
        if ipfc.master_ipfc is None:
            pass
        else:
            converted[ipfc.idtag].master_ipfc = converted.get(ipfc.master_ipfc.idtag, None)
