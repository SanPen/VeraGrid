# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, List, Tuple, Union
import numpy as np

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.DataStructures.bus_data import BusData
from VeraGridEngine.DataStructures.passive_branch_data import PassiveBranchData
from VeraGridEngine.DataStructures.hvdc_data import HvdcData
from VeraGridEngine.DataStructures.converter_data import ConverterData
from VeraGridEngine.basic_structures import Logger, IntVec, Vec, CxVec, Mat
from VeraGridEngine.enumerations import ZonalGrouping
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel, join
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    BusVars,
    NodalCapacityVars,
    BranchVars,
    HvdcVars,
    VscVars,
)


class ZonalMapping:
    """
    Mapping from network buses to market-grouping zones.
    """

    __slots__ = (
        "n_zones",
        "zone_names",
        "bus_to_zone",
    )

    def __init__(self,
                 n_zones: int,
                 zone_names: List[str],
                 bus_to_zone: IntVec) -> None:
        """
        Initialize a ZonalMapping instance.

        :param n_zones: Total number of zones
        :param zone_names: Ordered list of zone names
        :param bus_to_zone: Array mapping bus index to zone index
        """
        self.n_zones: int = n_zones
        self.zone_names: List[str] = zone_names
        self.bus_to_zone: IntVec = bus_to_zone


def _get_bus_group_object(bus: Bus, zonal_grouping: ZonalGrouping) -> Union[object, None]:
    """
    Resolve the grouping object associated with a bus for a given ZonalGrouping mode.

    :param bus: Bus device
    :param zonal_grouping: Selected zonal grouping criterion
    :return: Grouping object or None if unassigned
    """
    if zonal_grouping == ZonalGrouping.BiddingZone:
        return bus.get_bidding_zone()
    elif zonal_grouping == ZonalGrouping.Area:
        return bus.get_area()
    elif zonal_grouping == ZonalGrouping.Zone:
        return bus.get_zone()
    elif zonal_grouping == ZonalGrouping.Country:
        return bus.get_country()
    elif zonal_grouping == ZonalGrouping.Region:
        return bus.get_region()
    elif zonal_grouping == ZonalGrouping.Community:
        return bus.get_community()
    elif zonal_grouping == ZonalGrouping.Municipality:
        return bus.get_municipality()
    elif zonal_grouping == ZonalGrouping.Substation:
        return bus.get_substation()
    elif zonal_grouping == ZonalGrouping.VoltageLevel:
        return bus.get_voltage_level()
    else:
        return None


def build_zonal_mapping(grid: MultiCircuit,
                        zonal_grouping: ZonalGrouping,
                        logger: Logger) -> ZonalMapping:
    """
    Build a bus-to-zone mapping for the requested ZonalGrouping criterion.

    :param grid: MultiCircuit instance
    :param zonal_grouping: Zonal grouping criterion
    :param logger: Simulation logger
    :return: ZonalMapping
    """
    nbus: int = len(grid.buses)
    bus_to_zone: IntVec = np.zeros(nbus, dtype=int)
    zone_index_by_idtag: Dict[str, int] = dict()
    zone_names: List[str] = list()
    ungrouped_zone_idx: Union[int, None] = None

    k: int
    bus: Bus
    for k, bus in enumerate(grid.buses):
        group_obj: Union[object, None] = _get_bus_group_object(bus=bus, zonal_grouping=zonal_grouping)
        if group_obj is None:
            if ungrouped_zone_idx is None:
                ungrouped_zone_idx = len(zone_names)
                zone_names.append("Ungrouped")
            else:
                pass
            bus_to_zone[k] = ungrouped_zone_idx
            logger.add_warning(
                msg=f"Bus has no {zonal_grouping.value} assigned; placed in Ungrouped zone",
                device=bus.name,
            )
        else:
            idtag: str = str(group_obj.idtag)
            existing_idx: Union[int, None] = zone_index_by_idtag.get(idtag, None)
            if existing_idx is None:
                new_idx: int = len(zone_names)
                zone_index_by_idtag[idtag] = new_idx
                zone_names.append(str(group_obj.name))
                bus_to_zone[k] = new_idx
            else:
                bus_to_zone[k] = existing_idx

    return ZonalMapping(
        n_zones=len(zone_names),
        zone_names=zone_names,
        bus_to_zone=bus_to_zone,
    )


def add_zonal_grouping_formulation(t_idx: int,
                                   Sbase: float,
                                   zonal_mapping: ZonalMapping,
                                   bus_data_t: BusData,
                                   branch_data_t: PassiveBranchData,
                                   hvdc_data_t: HvdcData,
                                   converter_data_t: ConverterData,
                                   bus_vars: BusVars,
                                   branch_vars: BranchVars,
                                   hvdc_vars: HvdcVars,
                                   vsc_vars: VscVars,
                                   nodal_capacity_vars: NodalCapacityVars,
                                   nodal_capacity_sign: float,
                                   capacity_nodes_idx: IntVec,
                                   prob: LpModel,
                                   logger: Logger,
                                   inf: float = 1e20) -> LpExp:
    """
    Add a detachable zonal-grouping market formulation at time step ``t_idx``.

    Intra-zone branches are collapsed (copper plate within each zone), while
    inter-zone AC branches, HVDC links, and VSC converters remain as transfer
    corridors between equivalent zone buses. Individual generator, battery,
    and load variables are preserved without aggregation.

    :param t_idx: Local time step index
    :param Sbase: System base power (MVA)
    :param zonal_mapping: Precomputed bus-to-zone mapping
    :param bus_data_t: BusData at time step t
    :param branch_data_t: PassiveBranchData at time step t
    :param hvdc_data_t: HvdcData at time step t
    :param converter_data_t: ConverterData at time step t
    :param bus_vars: BusVars structure
    :param branch_vars: BranchVars structure
    :param hvdc_vars: HvdcVars structure
    :param vsc_vars: VscVars structure
    :param nodal_capacity_vars: NodalCapacityVars structure
    :param nodal_capacity_sign: Sign of nodal capacity injection
    :param capacity_nodes_idx: Bus indices for nodal capacity
    :param prob: LpModel instance
    :param logger: Simulation logger
    :param inf: Large bound for unmonitored branches
    :return: Objective function contribution
    """
    f_obj: LpExp = 0.0
    bus_to_zone: IntVec = zonal_mapping.bus_to_zone
    n_zones: int = zonal_mapping.n_zones

    # Include any nodal capacity injections on their host buses before aggregating to zones.
    if len(capacity_nodes_idx) > 0:
        if nodal_capacity_sign >= 0:
            bus_vars.Pbalance[t_idx, capacity_nodes_idx] += nodal_capacity_vars.P[t_idx, :]
            bus_vars.Pinj[t_idx, capacity_nodes_idx] += nodal_capacity_vars.P[t_idx, :]
        else:
            bus_vars.Pbalance[t_idx, capacity_nodes_idx] -= nodal_capacity_vars.P[t_idx, :]
            bus_vars.Pinj[t_idx, capacity_nodes_idx] -= nodal_capacity_vars.P[t_idx, :]
    else:
        pass

    # Aggregate nodal injection balances into one balance expression per zone.
    zone_balance: List[Union[LpExp, float]] = [0.0] * n_zones
    k: int
    for k in range(bus_data_t.nbus):
        z: int = int(bus_to_zone[k])
        zone_balance[z] = zone_balance[z] + bus_vars.Pbalance[t_idx, k]

    # Formulate inter-zone passive AC branches as NTC-style transfer corridors.
    m: int
    for m in range(branch_data_t.nelm):
        f: int = int(branch_data_t.F[m])
        t_bus: int = int(branch_data_t.T[m])
        zf: int = int(bus_to_zone[f])
        zt: int = int(bus_to_zone[t_bus])

        if branch_data_t.active[m] and zf != zt:
            rate_pu: float = float(branch_data_t.rates[m]) / Sbase
            if branch_data_t.monitor_loading[m] and rate_pu > 0.0:
                flow_lb: float = -rate_pu
                flow_ub: float = rate_pu
            else:
                flow_lb = -inf
                flow_ub = inf

            flow: LpVar = prob.add_var(
                lb=flow_lb,
                ub=flow_ub,
                name=join("zonal_flow_", [t_idx, m], "_"),
            )
            branch_vars.flows[t_idx, m] = flow
            zone_balance[zf] = zone_balance[zf] - flow
            zone_balance[zt] = zone_balance[zt] + flow
        else:
            branch_vars.flows[t_idx, m] = 0.0

    # Formulate inter-zone HVDC lines.
    for m in range(hvdc_data_t.nelm):
        f_hvdc: int = int(hvdc_data_t.F[m])
        t_hvdc: int = int(hvdc_data_t.T[m])
        zf_hvdc: int = int(bus_to_zone[f_hvdc])
        zt_hvdc: int = int(bus_to_zone[t_hvdc])

        if hvdc_data_t.active[m] and zf_hvdc != zt_hvdc:
            hvdc_rate_pu: float = float(hvdc_data_t.rates[m]) / Sbase
            hvdc_flow: LpVar = prob.add_var(
                lb=-hvdc_rate_pu,
                ub=hvdc_rate_pu,
                name=join("zonal_hvdc_flow_", [t_idx, m], "_"),
            )
            hvdc_vars.flows[t_idx, m] = hvdc_flow
            zone_balance[zf_hvdc] = zone_balance[zf_hvdc] - hvdc_flow
            zone_balance[zt_hvdc] = zone_balance[zt_hvdc] + hvdc_flow
        else:
            hvdc_vars.flows[t_idx, m] = 0.0

    # Formulate inter-zone VSC/LCC converters.
    for m in range(converter_data_t.nelm):
        f_vsc: int = int(converter_data_t.F[m])
        t_vsc: int = int(converter_data_t.T[m])
        zf_vsc: int = int(bus_to_zone[f_vsc])
        zt_vsc: int = int(bus_to_zone[t_vsc])

        if converter_data_t.active[m] and zf_vsc != zt_vsc:
            vsc_rate_pu: float = float(converter_data_t.rates[m]) / Sbase
            lcc_mode: int = int(converter_data_t.lcc_mode[m])
            if lcc_mode > 0:
                vsc_lb: float = -vsc_rate_pu
                vsc_ub: float = 0.0
            elif lcc_mode < 0:
                vsc_lb = 0.0
                vsc_ub = vsc_rate_pu
            else:
                vsc_lb = -vsc_rate_pu
                vsc_ub = vsc_rate_pu

            vsc_flow: LpVar = prob.add_var(
                lb=vsc_lb,
                ub=vsc_ub,
                name=join("zonal_vsc_flow_", [t_idx, m], "_"),
            )
            vsc_vars.flows[t_idx, m] = vsc_flow
            zone_balance[zf_vsc] = zone_balance[zf_vsc] - vsc_flow
            zone_balance[zt_vsc] = zone_balance[zt_vsc] + vsc_flow
        else:
            vsc_vars.flows[t_idx, m] = 0.0

    # Enforce one power-balance equality per zone and bind it to member buses for price recovery.
    z_idx: int
    for z_idx in range(n_zones):
        if isinstance(zone_balance[z_idx], (int, float)):
            logger.add_warning(
                msg="Zone has no active injections or inter-zone branches",
                device=zonal_mapping.zone_names[z_idx] + f"@t={t_idx}",
            )
        else:
            cst = prob.add_cst(
                cst=zone_balance[z_idx] == 0,
                name=join("zone_balance_", [t_idx, z_idx], "_"),
            )
            for k in range(bus_data_t.nbus):
                if int(bus_to_zone[k]) == z_idx:
                    bus_vars.kirchhoff[t_idx, k] = cst
                else:
                    pass

    return f_obj


def _accumulate_corridor_flows(x: Mat,
                               F: IntVec,
                               T: IntVec,
                               flows: Union[Vec, CxVec],
                               bus_to_zone: IntVec) -> None:
    """
    Accumulate inter-zonal active-power flows into an (n_zones, n_zones) matrix.

    :param x: Target exchange matrix updated in place
    :param F: From-bus indices
    :param T: To-bus indices
    :param flows: Branch or link flows (MW)
    :param bus_to_zone: Bus-to-zone index mapping
    :return: None
    """
    if len(F) == 0 or len(flows) == 0:
        return
    else:
        pass

    idx: int
    for idx in range(len(F)):
        z1: int = int(bus_to_zone[int(F[idx])])
        z2: int = int(bus_to_zone[int(T[idx])])
        if z1 != z2:
            val: float = float(np.real(flows[idx]))
            x[z1, z2] += val
            x[z2, z1] -= val
        else:
            pass


def compute_inter_spatial_grouping_exchange_matrix(n_zones: int,
                                        bus_to_zone: IntVec,
                                        F: IntVec,
                                        T: IntVec,
                                        Sf: Union[Vec, CxVec],
                                        hvdc_F: IntVec,
                                        hvdc_T: IntVec,
                                        hvdc_Pf: Vec,
                                        vsc_F: IntVec,
                                        vsc_T: IntVec,
                                        vsc_Pf: Vec) -> Mat:
    """
    Compute the (n_zones, n_zones) net inter-zonal active-power exchange matrix (MW).

    Works regardless of whether the OPF was solved with zonal grouping or full nodal detail.

    :param n_zones: Number of zones
    :param bus_to_zone: Bus-to-zone index array
    :param F: AC branch from-bus indices
    :param T: AC branch to-bus indices
    :param Sf: AC branch from-side flows (MW)
    :param hvdc_F: HVDC from-bus indices
    :param hvdc_T: HVDC to-bus indices
    :param hvdc_Pf: HVDC from-side active-power flows (MW)
    :param vsc_F: VSC/LCC from-bus indices
    :param vsc_T: VSC/LCC to-bus indices
    :param vsc_Pf: VSC/LCC from-side active-power flows (MW)
    :return: (n_zones, n_zones) exchange matrix in MW
    """
    x: Mat = np.zeros((n_zones, n_zones), dtype=float)
    if n_zones <= 0:
        return x
    else:
        pass

    _accumulate_corridor_flows(x=x, F=F, T=T, flows=Sf, bus_to_zone=bus_to_zone)
    _accumulate_corridor_flows(x=x, F=hvdc_F, T=hvdc_T, flows=hvdc_Pf, bus_to_zone=bus_to_zone)
    _accumulate_corridor_flows(x=x, F=vsc_F, T=vsc_T, flows=vsc_Pf, bus_to_zone=bus_to_zone)
    return x


def compute_inter_spatial_grouping_exchange_ts(zone_names: List[str],
                                    bus_to_zone: IntVec,
                                    F: IntVec,
                                    T: IntVec,
                                    Sf: Mat,
                                    hvdc_F: IntVec,
                                    hvdc_T: IntVec,
                                    hvdc_Pf: Mat,
                                    vsc_F: IntVec,
                                    vsc_T: IntVec,
                                    vsc_Pf: Mat) -> Tuple[Mat, List[str]]:
    """
    Compute time-series net inter-zonal active-power exchange (MW) for connected zone pairs.

    :param zone_names: Ordered list of zone names
    :param bus_to_zone: Bus-to-zone index array
    :param F: AC branch from-bus indices
    :param T: AC branch to-bus indices
    :param Sf: Time-series AC branch from-side flows (nt, nbr)
    :param hvdc_F: HVDC from-bus indices
    :param hvdc_T: HVDC to-bus indices
    :param hvdc_Pf: Time-series HVDC flows (nt, nhvdc)
    :param vsc_F: VSC/LCC from-bus indices
    :param vsc_T: VSC/LCC to-bus indices
    :param vsc_Pf: Time-series VSC/LCC flows (nt, nvsc)
    :return: (nt, n_pairs) exchange array (MW) and corridor column labels
    """
    n_zones: int = len(zone_names)
    nt: int = int(Sf.shape[0]) if Sf.ndim == 2 else 0
    if n_zones <= 1 or nt == 0:
        return np.zeros((nt, 0), dtype=float), list()
    else:
        pass

    # Discover unique connected zone pairs (i < j) across AC, HVDC, and VSC corridors.
    pair_set: set[Tuple[int, int]] = set()
    bus_list: Tuple[Tuple[IntVec, IntVec], ...] = ((F, T), (hvdc_F, hvdc_T), (vsc_F, vsc_T))
    f_arr: IntVec
    t_arr: IntVec
    for f_arr, t_arr in bus_list:
        idx: int
        for idx in range(len(f_arr)):
            z1: int = int(bus_to_zone[int(f_arr[idx])])
            z2: int = int(bus_to_zone[int(t_arr[idx])])
            if z1 != z2:
                pair_set.add((min(z1, z2), max(z1, z2)))
            else:
                pass

    pairs: List[Tuple[int, int]] = sorted(pair_set)
    columns: List[str] = [f"{zone_names[i]} -> {zone_names[j]}" for i, j in pairs]
    data: Mat = np.zeros((nt, len(pairs)), dtype=float)

    t_step: int
    for t_step in range(nt):
        sf_t: Union[Vec, CxVec] = Sf[t_step, :] if Sf.shape[1] > 0 else np.zeros(0, dtype=float)
        hvdc_t: Vec = hvdc_Pf[t_step, :] if hvdc_Pf.ndim == 2 and hvdc_Pf.shape[1] > 0 else np.zeros(0, dtype=float)
        vsc_t: Vec = vsc_Pf[t_step, :] if vsc_Pf.ndim == 2 and vsc_Pf.shape[1] > 0 else np.zeros(0, dtype=float)
        mat_t: Mat = compute_inter_spatial_grouping_exchange_matrix(
            n_zones=n_zones,
            bus_to_zone=bus_to_zone,
            F=F,
            T=T,
            Sf=sf_t,
            hvdc_F=hvdc_F,
            hvdc_T=hvdc_T,
            hvdc_Pf=hvdc_t,
            vsc_F=vsc_F,
            vsc_T=vsc_T,
            vsc_Pf=vsc_t,
        )
        p_idx: int
        z_i: int
        z_j: int
        for p_idx, (z_i, z_j) in enumerate(pairs):
            data[t_step, p_idx] = mat_t[z_i, z_j]

    return data, columns


def populate_results_spatial_grouping_metadata(results: object,
                                    grid: MultiCircuit,
                                    zonal_grouping: ZonalGrouping) -> None:
    """
    Populate branch/converter topology and bus-to-zone metadata on OPF results.

    :param results: OptimalPowerFlowResults or OptimalPowerFlowTimeSeriesResults
    :param grid: MultiCircuit instance
    :param zonal_grouping: Active ZonalGrouping option
    :return: None
    """
    F, T = grid.get_branch_FT(add_vsc=False, add_hvdc=False, add_switch=True)
    hvdc_F, hvdc_T = grid.get_hvdc_FT()

    bus_idx_dict: Dict[object, int] = grid.get_bus_index_dict()
    converters = list(grid.vsc_devices) + list(grid.lcc_devices)
    vsc_F: IntVec = np.zeros(len(converters), dtype=int)
    vsc_T: IntVec = np.zeros(len(converters), dtype=int)
    idx: int
    for idx, conv in enumerate(converters):
        vsc_F[idx] = bus_idx_dict.get(conv.bus_from, 0)
        vsc_T[idx] = bus_idx_dict.get(conv.bus_to, 0)

    effective_grouping: ZonalGrouping = (
        ZonalGrouping.Area
        if zonal_grouping in (ZonalGrouping.NoGrouping, ZonalGrouping.All)
        else zonal_grouping
    )
    mapping: ZonalMapping = build_zonal_mapping(
        grid=grid,
        zonal_grouping=effective_grouping,
        logger=Logger(),
    )

    results.F = F
    results.T = T
    results.hvdc_F = hvdc_F
    results.hvdc_T = hvdc_T
    results.vsc_F = vsc_F
    results.vsc_T = vsc_T
    results.bus_zone_indices = mapping.bus_to_zone
    results.zone_names = np.array(mapping.zone_names, dtype=object)
