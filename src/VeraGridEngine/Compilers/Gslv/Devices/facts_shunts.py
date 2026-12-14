"""Convert voltage-compensating shunts and their time/scenario profiles."""

from __future__ import annotations

from VeraGridEngine.Compilers.Gslv.activation import build_status_dict, pg
from VeraGridEngine.Compilers.Gslv.common import fill_profile, set_injection_associations
from VeraGridEngine.Devices.Aggregation.facility import Facility
from VeraGridEngine.Devices.Associations.technology import Technology
from VeraGridEngine.Devices.Injections.statcom import STATCOM
from VeraGridEngine.Devices.Injections.svc import SVC
from VeraGridEngine.Devices.Injections.synchronous_compensator import SynchronousCompensator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import IntVec


def fill_facts_shunt_common(target: "pg.SVC | pg.STATCOM | pg.SynchronousCompensator",
                            elm: SVC | STATCOM | SynchronousCompensator,
                            facility_dict: dict[Facility, "pg.Facility"],
                            technology_dict: dict[Technology, "pg.Technology"],
                            use_time_series: bool, time_indices: IntVec | None,
                            n_time: int, scn_idx: int) -> None:
    """Fill common associations and bulk profiles after scalar construction.

    :param target: Native FACTS shunt.
    :param elm: Source FACTS shunt.
    :param facility_dict: Facility lookup.
    :param technology_dict: Technology lookup.
    :param use_time_series: Export selected profile rows when true.
    :param time_indices: Selected absolute time rows.
    :param n_time: Exported time count.
    :param scn_idx: Selected scenario column.
    :return: None.
    """
    set_injection_associations(target, elm, facility_dict, technology_dict)
    fill_profile(target.active, elm.active_prof, use_time_series, time_indices, n_time, elm.active, scn_idx=scn_idx)
    fill_profile(target.Vset, elm.Vset_prof, use_time_series, time_indices, n_time, elm.Vset, scn_idx=scn_idx)
    fill_profile(target.controlled, elm.is_controlled_prof, use_time_series, time_indices, n_time,
                 elm.is_controlled, scn_idx=scn_idx)
    fill_profile(target.cost, elm.Cost_prof, use_time_series, time_indices, n_time, elm.Cost, scn_idx=scn_idx)


def add_facts_shunts(circuit: MultiCircuit, gslv_grid: "pg.MultiCircuit",
                     bus_dict: dict[str, "pg.Bus"],
                     facility_dict: dict[Facility, "pg.Facility"],
                     technology_dict: dict[Technology, "pg.Technology"],
                     use_time_series: bool, time_indices: IntVec | None,
                     n_time: int, scn_idx: int) -> None:
    """Preserve STATCOM, SVC and synchronous-compensator study inputs.

    :param circuit: Source circuit.
    :param gslv_grid: Destination circuit.
    :param bus_dict: Bus lookup by source id tag.
    :param facility_dict: Facility lookup.
    :param technology_dict: Technology lookup.
    :param use_time_series: Export selected profile rows when true.
    :param time_indices: Selected absolute time rows.
    :param n_time: Exported time count.
    :param scn_idx: Selected scenario column.
    :return: None.
    """
    svc: SVC
    native_svc: pg.SVC
    for svc in circuit.svcs:
        native_svc = pg.SVC(
            nt=n_time, bus=None if svc.bus is None else bus_dict[svc.bus.idtag],
            name=svc.name, idtag=svc.idtag, code=str(svc.code), active=svc.active,
            vset=svc.Vset, bset=svc.Bset, bmin=svc.Bmin, bmax=svc.Bmax,
            droop=svc.droop, controlled=svc.is_controlled,
            mttf=svc.mttf, mttr=svc.mttr, cost=svc.Cost, capex=svc.capex, opex=svc.opex,
            build_status=build_status_dict[svc.build_status])
        fill_facts_shunt_common(native_svc, svc, facility_dict, technology_dict,
                                use_time_series, time_indices, n_time, scn_idx)
        fill_profile(native_svc.Bset, svc.Bset_prof, use_time_series, time_indices, n_time, svc.Bset, scn_idx=scn_idx)
        gslv_grid.add_svc(native_svc)

    statcom: STATCOM
    native_statcom: pg.STATCOM
    for statcom in circuit.statcoms:
        native_statcom = pg.STATCOM(
            nt=n_time, bus=None if statcom.bus is None else bus_dict[statcom.bus.idtag],
            name=statcom.name, idtag=statcom.idtag, code=str(statcom.code), active=statcom.active,
            vset=statcom.Vset, qset=statcom.Qset, qmin=statcom.Qmin, qmax=statcom.Qmax,
            snom=statcom.Snom, controlled=statcom.is_controlled,
            mttf=statcom.mttf, mttr=statcom.mttr, cost=statcom.Cost, capex=statcom.capex, opex=statcom.opex,
            build_status=build_status_dict[statcom.build_status])
        fill_facts_shunt_common(native_statcom, statcom, facility_dict, technology_dict,
                                use_time_series, time_indices, n_time, scn_idx)
        fill_profile(native_statcom.Qset, statcom.Qset_prof, use_time_series, time_indices, n_time,
                     statcom.Qset, scn_idx=scn_idx)
        gslv_grid.add_statcom(native_statcom)

    synchronous: SynchronousCompensator
    native_synchronous: pg.SynchronousCompensator
    for synchronous in circuit.synchronous_compensators:
        native_synchronous = pg.SynchronousCompensator(
            nt=n_time, bus=None if synchronous.bus is None else bus_dict[synchronous.bus.idtag],
            name=synchronous.name, idtag=synchronous.idtag, code=str(synchronous.code), active=synchronous.active,
            vset=synchronous.Vset, qset=synchronous.Qset, qmin=synchronous.Qmin, qmax=synchronous.Qmax,
            snom=synchronous.Snom, controlled=synchronous.is_controlled,
            r1=synchronous.R1, x1=synchronous.X1, r0=synchronous.R0, x0=synchronous.X0,
            r2=synchronous.R2, x2=synchronous.X2, inertia=synchronous.H,
            mttf=synchronous.mttf, mttr=synchronous.mttr, cost=synchronous.Cost,
            capex=synchronous.capex, opex=synchronous.opex,
            build_status=build_status_dict[synchronous.build_status])
        fill_facts_shunt_common(native_synchronous, synchronous, facility_dict, technology_dict,
                                use_time_series, time_indices, n_time, scn_idx)
        fill_profile(native_synchronous.Qset, synchronous.Qset_prof, use_time_series, time_indices, n_time,
                     synchronous.Qset, scn_idx=scn_idx)
        gslv_grid.add_synchronous_compensator(native_synchronous)
