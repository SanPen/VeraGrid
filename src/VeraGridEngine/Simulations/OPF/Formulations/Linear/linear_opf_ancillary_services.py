# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, List, Union
import numpy as np

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Associations.ancillary_service import AncillaryService
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.battery import Battery
from VeraGridEngine.DataStructures.generator_data import GeneratorData
from VeraGridEngine.DataStructures.battery_data import BatteryData
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import AncillaryServiceDirection
from VeraGridEngine.Utils.MIP.selected_interface import LpExp, LpVar, LpModel, join
from VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_vars import (
    GenerationVars,
    BatteryVars,
    AncillaryServiceVars,
)


def _device_in_service_scope(bus_area: object,
                             bus_bidding_zone: object,
                             service: AncillaryService) -> bool:
    """
    Check whether a device at a bus belongs to the spatial scope of an AncillaryService.

    :param bus_area: Area of the host bus (or None)
    :param bus_bidding_zone: BiddingZone of the host bus (or None)
    :param service: AncillaryService definition
    :return: True if the device is eligible in the service's spatial scope
    """
    if service.bidding_zone is not None and bus_bidding_zone is not service.bidding_zone:
        return False
    else:
        pass

    if service.area is not None and bus_area is not service.area:
        return False
    else:
        pass

    return True


def _get_device_offer_price(device: Union[Generator, Battery],
                            service: AncillaryService,
                            grid: MultiCircuit,
                            global_t: Union[int, None],
                            scn_idx: int) -> Union[float, None]:
    """
    Return the reserve offer price if ``device`` participates in ``service``, else None.

    Time-varying ``AncillaryServiceOffer`` objects on ``grid`` take precedence over
    static ``InjectionParent.ancillary_services`` associations.

    :param device: Generator or Battery device
    :param service: AncillaryService instance
    :param grid: MultiCircuit instance
    :param global_t: Global time index or None for snapshot
    :param scn_idx: Stochastic scenario index
    :return: Offer price in Currency/MWh, or None if not participating
    """
    for offer in grid.ancillary_service_offers:
        if offer.ancillary_service is service and offer.device is device:
            return offer.get_offer_price_at(t=global_t, scn_idx=scn_idx)
        else:
            pass

    for _, assoc in device.ancillary_services.data.items():
        if assoc.api_object is service:
            return float(assoc.value)
        else:
            pass
    return None


def _producing_multiplier(producing_var: object) -> object:
    """
    Resolve the effective commitment multiplier for headroom/footroom constraints.

    In non-UC modes ``producing_var`` is numeric 0.0 (meaning committed/online).

    :param producing_var: Generator/battery producing variable or numeric scalar
    :return: Binary LP variable or 1.0
    """
    if isinstance(producing_var, (int, float, np.integer, np.floating)):
        if float(producing_var) == 0.0:
            return 1.0
        else:
            return float(producing_var)
    else:
        return producing_var


def add_ancillary_services_formulation(local_t: int,
                                       global_t: Union[int, None],
                                       scn_idx: int,
                                       Sbase: float,
                                       grid: MultiCircuit,
                                       gen_data_t: GeneratorData,
                                       batt_data_t: BatteryData,
                                       gen_vars: GenerationVars,
                                       batt_vars: BatteryVars,
                                       as_vars: AncillaryServiceVars,
                                       prob: LpModel,
                                       logger: Logger) -> LpExp:
    """
    Add detachable energy–ancillary services co-optimization constraints at time step ``local_t``.

    Enforces:
    - Per-service requirement balance (with optional shortage slack and scarcity price)
    - Generator upward/downward headroom/footroom and response-time ramp limits
    - Battery upward/downward power headroom/footroom and SoC energy sustainability

    :param local_t: Local optimization time step index
    :param global_t: Global profile time step index (or None for snapshot)
    :param scn_idx: Stochastic scenario index
    :param Sbase: System base power (MVA)
    :param grid: MultiCircuit instance
    :param gen_data_t: Compiled GeneratorData
    :param batt_data_t: Compiled BatteryData
    :param gen_vars: Generator LP variables
    :param batt_vars: Battery LP variables
    :param as_vars: AncillaryServiceVars structure
    :param prob: LpModel instance
    :param logger: Simulation logger
    :return: Objective function contribution (offer costs + shortage penalties)
    """
    f_obj: LpExp = 0.0
    services: List[AncillaryService] = grid.get_ancillary_services()
    n_as: int = len(services)
    if n_as == 0:
        return f_obj
    else:
        pass

    generators: List[Generator] = grid.generators
    batteries: List[Battery] = grid.batteries

    gen_up_sums: Dict[int, LpExp] = dict()
    gen_down_sums: Dict[int, LpExp] = dict()
    batt_up_sums: Dict[int, LpExp] = dict()
    batt_down_sums: Dict[int, LpExp] = dict()
    batt_e_up_sums: Dict[int, LpExp] = dict()
    batt_e_down_sums: Dict[int, LpExp] = dict()

    s: int
    service: AncillaryService
    for s, service in enumerate(services):
        req_mw: float = service.get_requirement_at(t=global_t, scn_idx=scn_idx)
        req_pu: float = max(0.0, req_mw / Sbase)
        shortage_var: LpVar = prob.add_var(
            lb=0.0,
            ub=req_pu if req_pu > 0.0 else 0.0,
            name=join("as_shortage_", [local_t, s], "_"),
        )
        as_vars.shortage[local_t, s] = shortage_var
        f_obj += float(service.shortage_cost) * shortage_var

        supply_expr: LpExp = shortage_var
        tau_h: float = max(0.0, float(service.response_time_min) / 60.0)
        duration_h: float = max(0.0, float(service.duration_hours))

        # Generator participation
        g_idx: int
        gen_elm: Generator
        for g_idx, gen_elm in enumerate(generators):
            if (g_idx < gen_data_t.nelm
                    and gen_data_t.active[g_idx]
                    and gen_data_t.dispatchable[g_idx]):
                offer: Union[float, None] = _get_device_offer_price(
                    device=gen_elm,
                    service=service,
                    grid=grid,
                    global_t=global_t,
                    scn_idx=scn_idx,
                )
                in_scope: bool = _device_in_service_scope(
                    bus_area=gen_elm.bus.get_area() if gen_elm.bus is not None else None,
                    bus_bidding_zone=gen_elm.bus.get_bidding_zone() if gen_elm.bus is not None else None,
                    service=service,
                )
                if offer is not None and in_scope:
                    pmax_pu: float = float(gen_data_t.pmax[g_idx]) / Sbase
                    r_var: LpVar = prob.add_var(
                        lb=0.0,
                        ub=max(0.0, pmax_pu),
                        name=join("as_gen_", [local_t, s, g_idx], "_"),
                    )
                    as_vars.gen_alloc[local_t, s, g_idx] = r_var
                    supply_expr = supply_expr + r_var
                    f_obj += offer * r_var

                    u_mult: object = _producing_multiplier(gen_vars.producing[local_t, g_idx])
                    if service.direction in (AncillaryServiceDirection.Up, AncillaryServiceDirection.Symmetric):
                        gen_up_sums[g_idx] = gen_up_sums.get(g_idx, 0.0) + r_var
                        if tau_h > 0.0 and float(gen_data_t.ramp_up[g_idx]) > 0.0:
                            ramp_up_cap: float = float(gen_data_t.ramp_up[g_idx]) / Sbase * tau_h
                            prob.add_cst(
                                cst=r_var <= ramp_up_cap * u_mult,
                                name=join("as_gen_ramp_up_", [local_t, s, g_idx], "_"),
                            )
                        else:
                            pass
                    else:
                        pass

                    if service.direction in (AncillaryServiceDirection.Down, AncillaryServiceDirection.Symmetric):
                        gen_down_sums[g_idx] = gen_down_sums.get(g_idx, 0.0) + r_var
                        if tau_h > 0.0 and float(gen_data_t.ramp_down[g_idx]) > 0.0:
                            ramp_down_cap: float = float(gen_data_t.ramp_down[g_idx]) / Sbase * tau_h
                            prob.add_cst(
                                cst=r_var <= ramp_down_cap * u_mult,
                                name=join("as_gen_ramp_dn_", [local_t, s, g_idx], "_"),
                            )
                        else:
                            pass
                    else:
                        pass
                else:
                    as_vars.gen_alloc[local_t, s, g_idx] = 0.0
            else:
                as_vars.gen_alloc[local_t, s, g_idx] = 0.0

        # Battery participation
        b_idx: int
        batt_elm: Battery
        for b_idx, batt_elm in enumerate(batteries):
            if (b_idx < batt_data_t.nelm
                    and batt_data_t.active[b_idx]
                    and batt_data_t.dispatchable[b_idx]):
                b_offer: Union[float, None] = _get_device_offer_price(
                    device=batt_elm,
                    service=service,
                    grid=grid,
                    global_t=global_t,
                    scn_idx=scn_idx,
                )
                b_in_scope: bool = _device_in_service_scope(
                    bus_area=batt_elm.bus.get_area() if batt_elm.bus is not None else None,
                    bus_bidding_zone=batt_elm.bus.get_bidding_zone() if batt_elm.bus is not None else None,
                    service=service,
                )
                if b_offer is not None and b_in_scope:
                    b_span_pu: float = max(
                        0.0,
                        (float(batt_data_t.pmax[b_idx]) - float(batt_data_t.pmin[b_idx])) / Sbase,
                    )
                    rb_var: LpVar = prob.add_var(
                        lb=0.0,
                        ub=b_span_pu,
                        name=join("as_batt_", [local_t, s, b_idx], "_"),
                    )
                    as_vars.batt_alloc[local_t, s, b_idx] = rb_var
                    supply_expr = supply_expr + rb_var
                    f_obj += b_offer * rb_var

                    if service.direction in (AncillaryServiceDirection.Up, AncillaryServiceDirection.Symmetric):
                        batt_up_sums[b_idx] = batt_up_sums.get(b_idx, 0.0) + rb_var
                        if duration_h > 0.0:
                            eff_d: float = max(1e-6, float(batt_data_t.discharge_efficiency[b_idx]))
                            batt_e_up_sums[b_idx] = batt_e_up_sums.get(b_idx, 0.0) + (duration_h / eff_d) * rb_var
                        else:
                            pass
                    else:
                        pass

                    if service.direction in (AncillaryServiceDirection.Down, AncillaryServiceDirection.Symmetric):
                        batt_down_sums[b_idx] = batt_down_sums.get(b_idx, 0.0) + rb_var
                        if duration_h > 0.0:
                            eff_c: float = max(0.0, float(batt_data_t.charge_efficiency[b_idx]))
                            batt_e_down_sums[b_idx] = batt_e_down_sums.get(b_idx, 0.0) + (duration_h * eff_c) * rb_var
                        else:
                            pass
                    else:
                        pass
                else:
                    as_vars.batt_alloc[local_t, s, b_idx] = 0.0
            else:
                as_vars.batt_alloc[local_t, s, b_idx] = 0.0

        as_vars.requirement_cst[local_t, s] = prob.add_cst(
            cst=supply_expr >= req_pu,
            name=join("as_req_", [local_t, s], "_"),
        )

    # Couple upward and downward reserves with energy dispatch per generator.
    for g_idx, up_expr in gen_up_sums.items():
        u_mult_g: object = _producing_multiplier(gen_vars.producing[local_t, g_idx])
        pmax_pu_g: float = float(gen_data_t.pmax[g_idx]) / Sbase
        prob.add_cst(
            cst=gen_vars.p[local_t, g_idx] + up_expr <= pmax_pu_g * u_mult_g,
            name=join("as_gen_headroom_", [local_t, g_idx], "_"),
        )

    for g_idx, dn_expr in gen_down_sums.items():
        u_mult_gd: object = _producing_multiplier(gen_vars.producing[local_t, g_idx])
        pmin_pu_g: float = float(gen_data_t.pmin[g_idx]) / Sbase
        prob.add_cst(
            cst=gen_vars.p[local_t, g_idx] - dn_expr >= pmin_pu_g * u_mult_gd,
            name=join("as_gen_footroom_", [local_t, g_idx], "_"),
        )

    # Couple upward and downward reserves with power and SoC bounds per battery.
    for b_idx, up_expr_b in batt_up_sums.items():
        u_mult_b: object = _producing_multiplier(batt_vars.producing[local_t, b_idx])
        pmax_pu_b: float = float(batt_data_t.pmax[b_idx]) / Sbase
        prob.add_cst(
            cst=batt_vars.p[local_t, b_idx] + up_expr_b <= pmax_pu_b * u_mult_b,
            name=join("as_batt_headroom_", [local_t, b_idx], "_"),
        )

    for b_idx, dn_expr_b in batt_down_sums.items():
        u_mult_bd: object = _producing_multiplier(batt_vars.producing[local_t, b_idx])
        pmin_pu_b: float = float(batt_data_t.pmin[b_idx]) / Sbase
        prob.add_cst(
            cst=batt_vars.p[local_t, b_idx] - dn_expr_b >= pmin_pu_b * u_mult_bd,
            name=join("as_batt_footroom_", [local_t, b_idx], "_"),
        )

    for b_idx, e_up_expr in batt_e_up_sums.items():
        if not isinstance(batt_vars.e[local_t, b_idx], (int, float)):
            emin_pu: float = float(batt_data_t.e_min[b_idx]) / Sbase
            prob.add_cst(
                cst=batt_vars.e[local_t, b_idx] - e_up_expr >= emin_pu,
                name=join("as_batt_soc_up_", [local_t, b_idx], "_"),
            )
        else:
            pass

    for b_idx, e_dn_expr in batt_e_down_sums.items():
        if not isinstance(batt_vars.e[local_t, b_idx], (int, float)):
            emax_pu: float = float(batt_data_t.e_max[b_idx]) / Sbase
            prob.add_cst(
                cst=batt_vars.e[local_t, b_idx] + e_dn_expr <= emax_pu,
                name=join("as_batt_soc_dn_", [local_t, b_idx], "_"),
            )
        else:
            pass

    return f_obj
