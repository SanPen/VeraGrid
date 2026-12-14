# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import math
from typing import Dict, List
import VeraGridEngine.Devices as dev
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import (
    ConverterControlType,
    GeneratorControlMode,
    LccControlType,
    LoadModelType,
    ShuntControlMode,
)
from VeraGridEngine.IO.iidm.devices import (
    AcDcConverterControlMode,
    ConvertersMode,
    EnergySource,
    IidmArea,
    IidmBattery,
    IidmBus,
    IidmCircuit,
    IidmDanglingLine,
    IidmDcLine,
    IidmDcNode,
    IidmExponentialLoadModel,
    IidmGenerator,
    IidmHvdcLine,
    IidmLine,
    IidmLineCommutatedConverter,
    IidmLoad,
    IidmPhaseTapChanger,
    IidmPhaseTapChangerStep,
    IidmRatioTapChanger,
    IidmRatioTapChangerStep,
    IidmReactiveLimits,
    IidmShunt,
    IidmStaticVarCompensator,
    IidmSubstation,
    IidmSubstationPosition,
    IidmSwitch,
    IidmTerminalRef,
    IidmThreeWindingsTransformer,
    IidmTwoWindingsTransformer,
    IidmVoltageLevel,
    IidmVoltageSourceConverter,
    IidmVscConverterStation,
    IidmZipLoadModel,
    LoadType,
    PhaseRegulationMode,
    RatioRegulationMode,
    ShuntModelType,
    StaticVarCompensatorRegulationMode,
    SwitchKind,
    TopologyKind,
)
from VeraGridEngine.IO.iidm.iidm_writer import write_xiidm_file


def _unique_id(code: str, fallback: str, used_ids: Dict[str, int]) -> str:
    """
    Generate a unique non-empty IIDM identifier.

    :param code: Preferred device code.
    :param fallback: Fallback ID if code is empty.
    :param used_ids: Registry of already-used IDs.
    :return: Unique IIDM ID string.
    """
    base: str = code.strip() if code.strip() != "" else fallback
    if base not in used_ids:
        used_ids[base] = 1
        return base
    else:
        idx: int = used_ids[base]
        candidate: str = f"{base}_{idx}"
        while candidate in used_ids:
            idx += 1
            candidate = f"{base}_{idx}"
        used_ids[base] = idx + 1
        used_ids[candidate] = 1
        return candidate


def veragrid_to_iidm_circuit(grid: dev.MultiCircuit, logger: Logger | None = None) -> IidmCircuit:
    """
    Convert a VeraGrid MultiCircuit into an IidmCircuit intermediate model.

    :param grid: Source VeraGrid MultiCircuit.
    :param logger: Optional VeraGrid Logger.
    :return: Populated IidmCircuit.
    """
    _ = Logger() if logger is None else logger
    used_ids: Dict[str, int] = dict()
    iidm_circuit: IidmCircuit = IidmCircuit(
        id_=_unique_id(grid.name, "sim1", used_ids),
        name=grid.name,
        source_format="VeraGrid",
        iidm_version="1_15",
    )

    se_map: Dict[str, IidmSubstation] = dict()
    sub_dev: dev.Substation
    for idx_se, sub_dev in enumerate(grid.substations):
        se_id: str = _unique_id(sub_dev.code, f"SUB_{idx_se}", used_ids)
        c_name: str = sub_dev.country.name if sub_dev.country is not None else ""
        iidm_se: IidmSubstation = IidmSubstation(
            id_=se_id,
            name=sub_dev.name,
            country=c_name,
        )
        iidm_circuit.substations.append(iidm_se)
        se_map[sub_dev.idtag] = iidm_se
        if abs(sub_dev.latitude) > 1e-12 or abs(sub_dev.longitude) > 1e-12:
            iidm_circuit.substation_positions.append(
                IidmSubstationPosition(substation_id=se_id, lat=sub_dev.latitude, lon=sub_dev.longitude)
            )
        else:
            pass

    vl_map: Dict[str, IidmVoltageLevel] = dict()
    vl_dev: dev.VoltageLevel
    for idx_vl, vl_dev in enumerate(grid.voltage_levels):
        vl_id: str = _unique_id(vl_dev.code, f"VL_{idx_vl}", used_ids)
        parent_se_id: str = ""
        if vl_dev.substation is not None and vl_dev.substation.idtag in se_map:
            parent_se: IidmSubstation = se_map[vl_dev.substation.idtag]
            parent_se_id = parent_se.id
        else:
            parent_se = None

        iidm_vl: IidmVoltageLevel = IidmVoltageLevel(
            id_=vl_id,
            name=vl_dev.name,
            substation_id=parent_se_id,
            nominal_v=vl_dev.Vnom if vl_dev.Vnom > 0.0 else 10.0,
            topology_kind=TopologyKind.BUS_BREAKER,
        )
        if vl_dev.substation is not None and vl_dev.substation.idtag in se_map:
            se_map[vl_dev.substation.idtag].voltage_levels.append(iidm_vl)
        else:
            iidm_circuit.voltage_levels.append(iidm_vl)
        vl_map[vl_dev.idtag] = iidm_vl

    # Fallback default substation/voltage-level cache for buses without a VoltageLevel
    star_bus_idtags: set[str] = set()
    for tr3_chk in grid.transformers3w:
        if tr3_chk.bus0 is not None:
            star_bus_idtags.add(tr3_chk.bus0.idtag)
        else:
            pass

    fallback_vl_by_vnom: Dict[float, IidmVoltageLevel] = dict()
    bus_id_by_idtag: Dict[str, str] = dict()
    bus_vl_by_idtag: Dict[str, str] = dict()
    area_vls: Dict[str, List[str]] = dict()

    dc_node_id_by_idtag: Dict[str, str] = dict()
    bus_dev: dev.Bus
    for idx_b, bus_dev in enumerate(grid.buses):
        if bus_dev.idtag not in star_bus_idtags:
            if bus_dev.is_dc:
                dcn_id: str = _unique_id(bus_dev.code, f"DCN_{idx_b}", used_ids)
                v_dc_kv: float | None = bus_dev.Vm0 * bus_dev.Vnom if bus_dev.Vm0 > 0.0 else None
                iidm_circuit.dc_nodes.append(
                    IidmDcNode(
                        id_=dcn_id,
                        name=bus_dev.name,
                        nominal_v=bus_dev.Vnom if bus_dev.Vnom > 0.0 else 400.0,
                        v=v_dc_kv,
                    )
                )
                dc_node_id_by_idtag[bus_dev.idtag] = dcn_id
            else:
                target_vl: IidmVoltageLevel | None = None
                if bus_dev.voltage_level is not None and bus_dev.voltage_level.idtag in vl_map:
                    target_vl = vl_map[bus_dev.voltage_level.idtag]
                else:
                    vnom_key: float = bus_dev.Vnom if bus_dev.Vnom > 0.0 else 10.0
                    target_vl = fallback_vl_by_vnom.get(vnom_key, None)
                    if target_vl is None:
                        auto_vl_id: str = _unique_id(f"VL_{int(round(vnom_key))}", f"VL_AUTO_{len(fallback_vl_by_vnom)}", used_ids)
                        target_vl = IidmVoltageLevel(
                            id_=auto_vl_id,
                            name=auto_vl_id,
                            nominal_v=vnom_key,
                            topology_kind=TopologyKind.BUS_BREAKER,
                        )
                        iidm_circuit.voltage_levels.append(target_vl)
                        fallback_vl_by_vnom[vnom_key] = target_vl
                    else:
                        pass

                b_id: str = _unique_id(bus_dev.code, f"BUS_{idx_b}", used_ids)
                v_kv: float | None = bus_dev.Vm0 * target_vl.nominalV if bus_dev.Vm0 > 0.0 else None
                va_deg: float | None = math.degrees(bus_dev.Va0)
                iidm_bus: IidmBus = IidmBus(
                    id_=b_id,
                    name=bus_dev.name,
                    v=v_kv,
                    angle=va_deg,
                )
                target_vl.buses.append(iidm_bus)
                bus_id_by_idtag[bus_dev.idtag] = b_id
                bus_vl_by_idtag[bus_dev.idtag] = target_vl.id

                if bus_dev.area is not None:
                    if bus_dev.area.idtag not in area_vls:
                        area_vls[bus_dev.area.idtag] = list()
                    else:
                        pass
                    if target_vl.id not in area_vls[bus_dev.area.idtag]:
                        area_vls[bus_dev.area.idtag].append(target_vl.id)
                    else:
                        pass
                else:
                    pass
        else:
            pass

    vl_obj_by_id: Dict[str, IidmVoltageLevel] = dict()
    for se_obj in iidm_circuit.substations:
        for vl_obj in se_obj.voltage_levels:
            vl_obj_by_id[vl_obj.id] = vl_obj
    for vl_obj in iidm_circuit.voltage_levels:
        vl_obj_by_id[vl_obj.id] = vl_obj

    # Loads
    ld_dev: dev.Load
    for idx_ld, ld_dev in enumerate(grid.loads):
        if ld_dev.bus is not None and ld_dev.bus.idtag in bus_id_by_idtag:
            vl_id_ld: str = bus_vl_by_idtag[ld_dev.bus.idtag]
            b_id_ld: str = bus_id_by_idtag[ld_dev.bus.idtag]
            ld_id: str = _unique_id(ld_dev.code, f"LOAD_{idx_ld}", used_ids)
            if ld_dev.load_model == LoadModelType.EXPONENTIAL:
                iidm_ld: IidmLoad = IidmLoad(
                    id_=ld_id,
                    name=ld_dev.name,
                    bus=b_id_ld if ld_dev.active else "",
                    connectable_bus=b_id_ld,
                    load_type=LoadType.UNDEFINED,
                    p0=ld_dev.P,
                    q0=ld_dev.Q,
                    exponential_model=IidmExponentialLoadModel(np_val=ld_dev.alpha, nq_val=ld_dev.beta),
                )
            elif abs(ld_dev.Ir) > 1e-12 or abs(ld_dev.Ii) > 1e-12 or abs(ld_dev.G) > 1e-12 or abs(ld_dev.B) > 1e-12:
                p_tot: float = ld_dev.P + ld_dev.Ir + ld_dev.G
                q_tot: float = ld_dev.Q - ld_dev.Ii - ld_dev.B
                c0p: float = (ld_dev.P / p_tot) if abs(p_tot) > 1e-12 else 1.0
                c1p: float = (ld_dev.Ir / p_tot) if abs(p_tot) > 1e-12 else 0.0
                c2p: float = (ld_dev.G / p_tot) if abs(p_tot) > 1e-12 else 0.0
                c0q: float = (ld_dev.Q / q_tot) if abs(q_tot) > 1e-12 else 1.0
                c1q: float = (-ld_dev.Ii / q_tot) if abs(q_tot) > 1e-12 else 0.0
                c2q: float = (-ld_dev.B / q_tot) if abs(q_tot) > 1e-12 else 0.0
                iidm_ld = IidmLoad(
                    id_=ld_id,
                    name=ld_dev.name,
                    bus=b_id_ld if ld_dev.active else "",
                    connectable_bus=b_id_ld,
                    load_type=LoadType.UNDEFINED,
                    p0=p_tot,
                    q0=q_tot,
                    zip_model=IidmZipLoadModel(c0p=c0p, c1p=c1p, c2p=c2p, c0q=c0q, c1q=c1q, c2q=c2q),
                )
            else:
                iidm_ld = IidmLoad(
                    id_=ld_id,
                    name=ld_dev.name,
                    bus=b_id_ld if ld_dev.active else "",
                    connectable_bus=b_id_ld,
                    load_type=LoadType.UNDEFINED,
                    p0=ld_dev.P,
                    q0=ld_dev.Q,
                )
            vl_obj_by_id[vl_id_ld].loads.append(iidm_ld)
        else:
            pass

    # External grids with boundary impedance/pairing -> DanglingLines
    eg_dev: dev.ExternalGrid
    for idx_be, eg_dev in enumerate(grid.external_grids):
        if (
            eg_dev.bus is not None
            and eg_dev.bus.idtag in bus_id_by_idtag
            and (eg_dev.r != 0.0 or eg_dev.x != 0.0 or eg_dev.g != 0.0 or eg_dev.b != 0.0 or eg_dev.pairing_key != "")
        ):
            vl_id_be: str = bus_vl_by_idtag[eg_dev.bus.idtag]
            b_id_be: str = bus_id_by_idtag[eg_dev.bus.idtag]
            z_base_be: float = (eg_dev.bus.Vnom * eg_dev.bus.Vnom) / grid.Sbase if eg_dev.bus.Vnom > 0.0 else 1.0
            be_id: str = _unique_id(eg_dev.code, f"DL_{idx_be}", used_ids)
            vl_obj_by_id[vl_id_be].dangling_lines.append(
                IidmDanglingLine(
                    id_=be_id,
                    name=eg_dev.name,
                    bus=b_id_be if eg_dev.active else "",
                    connectable_bus=b_id_be,
                    p0=eg_dev.P,
                    q0=eg_dev.Q,
                    r=eg_dev.r * z_base_be,
                    x=eg_dev.x * z_base_be,
                    g=eg_dev.g / z_base_be,
                    b=eg_dev.b / z_base_be,
                    pairing_key=eg_dev.pairing_key,
                )
            )
        else:
            pass

    # Generators
    gen_dev: dev.Generator
    for idx_g, gen_dev in enumerate(grid.generators):
        if gen_dev.bus is not None and gen_dev.bus.idtag in bus_id_by_idtag:
            vl_id_g: str = bus_vl_by_idtag[gen_dev.bus.idtag]
            b_id_g: str = bus_id_by_idtag[gen_dev.bus.idtag]
            g_id: str = _unique_id(gen_dev.code, f"GEN_{idx_g}", used_ids)
            v_nom_g: float = vl_obj_by_id[vl_id_g].nominalV
            target_v_kv: float | None = gen_dev.Vset * v_nom_g if v_nom_g > 0.0 else None
            v_reg_on: bool = gen_dev.control_mode == GeneratorControlMode.V
            sources: List[EnergySource] = [source for source in EnergySource
                                            if any(technology.code == f"IIDM:energySource:{source.name}"
                                                   for technology in gen_dev.technologies.to_list()
                                                   if isinstance(technology, dev.Technology))]
            if len(sources) > 1:
                raise ValueError(f"Generator {g_id} has conflicting IIDM energy sources")
            else:
                source: EnergySource = sources[0] if sources else EnergySource.OTHER
            iidm_gen: IidmGenerator = IidmGenerator(
                id_=g_id,
                name=gen_dev.name,
                bus=b_id_g if gen_dev.active else "",
                connectable_bus=b_id_g,
                energy_source=source,
                min_p=gen_dev.Pmin,
                max_p=gen_dev.Pmax,
                rated_s=gen_dev.Snom if gen_dev.Snom > 0.0 else None,
                voltage_regulator_on=v_reg_on,
                target_p=gen_dev.P,
                target_q=gen_dev.Q,
                target_v=target_v_kv,
                reactive_limits=IidmReactiveLimits(is_curve=False, min_q=gen_dev.Qmin, max_q=gen_dev.Qmax),
            )
            vl_obj_by_id[vl_id_g].generators.append(iidm_gen)
            if gen_dev.bus.is_slack and gen_dev.active:
                iidm_circuit.slack_terminals.append(IidmTerminalRef(id_=g_id))
            else:
                pass
        else:
            pass

    # Batteries
    batt_dev: dev.Battery
    for idx_bt, batt_dev in enumerate(grid.batteries):
        if batt_dev.bus is not None and batt_dev.bus.idtag in bus_id_by_idtag:
            vl_id_bt: str = bus_vl_by_idtag[batt_dev.bus.idtag]
            b_id_bt: str = bus_id_by_idtag[batt_dev.bus.idtag]
            bt_id: str = _unique_id(batt_dev.code, f"BATT_{idx_bt}", used_ids)
            vl_obj_by_id[vl_id_bt].batteries.append(
                IidmBattery(
                    id_=bt_id,
                    name=batt_dev.name,
                    bus=b_id_bt if batt_dev.active else "",
                    connectable_bus=b_id_bt,
                    min_p=batt_dev.Pmin,
                    max_p=batt_dev.Pmax,
                    target_p=batt_dev.P,
                    target_q=batt_dev.Q,
                    reactive_limits=IidmReactiveLimits(is_curve=False, min_q=batt_dev.Qmin, max_q=batt_dev.Qmax),
                )
            )
        else:
            pass

    # Shunts
    sh_dev: dev.Shunt
    for idx_sh, sh_dev in enumerate(grid.shunts):
        if sh_dev.bus is not None and sh_dev.bus.idtag in bus_id_by_idtag:
            vl_id_sh: str = bus_vl_by_idtag[sh_dev.bus.idtag]
            b_id_sh: str = bus_id_by_idtag[sh_dev.bus.idtag]
            v2_sh: float = sh_dev.bus.Vnom * sh_dev.bus.Vnom
            g_s: float = (sh_dev.G / v2_sh) if v2_sh > 0.0 else 0.0
            b_s: float = (sh_dev.B / v2_sh) if v2_sh > 0.0 else 0.0
            sh_id: str = _unique_id(sh_dev.code, f"SHUNT_{idx_sh}", used_ids)
            vl_obj_by_id[vl_id_sh].shunts.append(
                IidmShunt(
                    id_=sh_id,
                    name=sh_dev.name,
                    bus=b_id_sh if sh_dev.active else "",
                    connectable_bus=b_id_sh,
                    model_type=ShuntModelType.LINEAR,
                    section_count=1,
                    maximum_section_count=1,
                    g_per_section=g_s,
                    b_per_section=b_s,
                )
            )
        else:
            pass

    # Controllable Shunts -> SVCs
    svc_dev: dev.ControllableShunt
    for idx_svc, svc_dev in enumerate(grid.controllable_shunts):
        if svc_dev.bus is not None and svc_dev.bus.idtag in bus_id_by_idtag:
            vl_id_svc: str = bus_vl_by_idtag[svc_dev.bus.idtag]
            b_id_svc: str = bus_id_by_idtag[svc_dev.bus.idtag]
            v2_svc: float = svc_dev.bus.Vnom * svc_dev.bus.Vnom
            b_min_s: float = (svc_dev.Bmin / v2_svc) if v2_svc > 0.0 else 0.0
            b_max_s: float = (svc_dev.Bmax / v2_svc) if v2_svc > 0.0 else 0.0
            is_reg_svc: bool = svc_dev.control_mode != ShuntControlMode.Locked
            svc_id: str = _unique_id(svc_dev.code, f"SVC_{idx_svc}", used_ids)
            vl_obj_by_id[vl_id_svc].svcs.append(
                IidmStaticVarCompensator(
                    id_=svc_id,
                    name=svc_dev.name,
                    bus=b_id_svc if svc_dev.active else "",
                    connectable_bus=b_id_svc,
                    b_min=b_min_s,
                    b_max=b_max_s,
                    voltage_setpoint=svc_dev.Vset * svc_dev.bus.Vnom if svc_dev.bus.Vnom > 0.0 else None,
                    regulation_mode=(
                        StaticVarCompensatorRegulationMode.VOLTAGE
                        if is_reg_svc
                        else StaticVarCompensatorRegulationMode.OFF
                    ),
                    regulating=is_reg_svc,
                )
            )
        else:
            pass

    # Switches
    sw_dev: dev.Switch
    for idx_sw, sw_dev in enumerate(grid.switch_devices):
        if (
            sw_dev.bus_from is not None
            and sw_dev.bus_to is not None
            and sw_dev.bus_from.idtag in bus_id_by_idtag
            and sw_dev.bus_to.idtag in bus_id_by_idtag
        ):
            vl_id_sw1: str = bus_vl_by_idtag[sw_dev.bus_from.idtag]
            vl_id_sw2: str = bus_vl_by_idtag[sw_dev.bus_to.idtag]
            if vl_id_sw1 == vl_id_sw2:
                sw_id: str = _unique_id(sw_dev.code, f"SW_{idx_sw}", used_ids)
                vl_obj_by_id[vl_id_sw1].switches.append(
                    IidmSwitch(
                        id_=sw_id,
                        name=sw_dev.name,
                        kind=SwitchKind.BREAKER,
                        retained=sw_dev.retained,
                        open_=not sw_dev.active,
                        bus1=bus_id_by_idtag[sw_dev.bus_from.idtag],
                        bus2=bus_id_by_idtag[sw_dev.bus_to.idtag],
                    )
                )
            else:
                pass
        else:
            pass

    # Lines
    line_dev: dev.Line
    for idx_ln, line_dev in enumerate(grid.lines):
        if (
            line_dev.bus_from is not None
            and line_dev.bus_to is not None
            and line_dev.bus_from.idtag in bus_id_by_idtag
            and line_dev.bus_to.idtag in bus_id_by_idtag
        ):
            b1_ln: str = bus_id_by_idtag[line_dev.bus_from.idtag]
            b2_ln: str = bus_id_by_idtag[line_dev.bus_to.idtag]
            vl1_ln: str = bus_vl_by_idtag[line_dev.bus_from.idtag]
            vl2_ln: str = bus_vl_by_idtag[line_dev.bus_to.idtag]
            vn_ln: float = max(line_dev.bus_from.Vnom, line_dev.bus_to.Vnom)
            z_base_ln: float = (vn_ln * vn_ln / grid.Sbase) if vn_ln > 0.0 else 1.0
            y_base_ln: float = 1.0 / z_base_ln
            perm_i: float | None = (
                (line_dev.rate * 1000.0) / (math.sqrt(3.0) * vn_ln)
                if (line_dev.rate > 0.0 and line_dev.rate < 9000.0 and vn_ln > 0.0)
                else None
            )
            ln_id: str = _unique_id(line_dev.code, f"LINE_{idx_ln}", used_ids)
            iidm_circuit.lines.append(
                IidmLine(
                    id_=ln_id,
                    name=line_dev.name,
                    voltage_level_id1=vl1_ln,
                    bus1=b1_ln if line_dev.active else "",
                    connectable_bus1=b1_ln,
                    voltage_level_id2=vl2_ln,
                    bus2=b2_ln if line_dev.active else "",
                    connectable_bus2=b2_ln,
                    r=line_dev.R * z_base_ln,
                    x=line_dev.X * z_base_ln,
                    g1=0.5 * line_dev.G * y_base_ln,
                    b1=0.5 * line_dev.B * y_base_ln,
                    g2=0.5 * line_dev.G * y_base_ln,
                    b2=0.5 * line_dev.B * y_base_ln,
                    permanent_limit1=perm_i,
                    permanent_limit2=perm_i,
                )
            )
        else:
            pass

    # Two-windings transformers
    tr2_dev: dev.Transformer2W
    for idx_tr, tr2_dev in enumerate(grid.transformers2w):
        if (
            tr2_dev.bus_from is not None
            and tr2_dev.bus_to is not None
            and tr2_dev.bus_from.idtag in bus_id_by_idtag
            and tr2_dev.bus_to.idtag in bus_id_by_idtag
        ):
            b1_tr: str = bus_id_by_idtag[tr2_dev.bus_from.idtag]
            b2_tr: str = bus_id_by_idtag[tr2_dev.bus_to.idtag]
            vl1_tr: str = bus_vl_by_idtag[tr2_dev.bus_from.idtag]
            vl2_tr: str = bus_vl_by_idtag[tr2_dev.bus_to.idtag]
            _, rated_u2, _ = tr2_dev.get_from_to_nominal_voltages()
            v2_tr: float = rated_u2 if rated_u2 > 0.0 else tr2_dev.bus_to.Vnom
            z_base_tr: float = (v2_tr * v2_tr / grid.Sbase) if v2_tr > 0.0 else 1.0
            y_base_tr: float = 1.0 / z_base_tr
            tr_id: str = _unique_id(tr2_dev.code, f"TR2_{idx_tr}", used_ids)

            rtc: IidmRatioTapChanger | None = None
            ptc: IidmPhaseTapChanger | None = None
            if abs(tr2_dev.tap_phase) > 1e-12:
                ptc = IidmPhaseTapChanger(
                    low_tap_position=0,
                    tap_position=0,
                    load_tap_changing_capabilities=False,
                    regulating=False,
                    regulation_mode=PhaseRegulationMode.CURRENT_LIMITER,
                    steps=[
                        IidmPhaseTapChangerStep(
                            rho=1.0 / tr2_dev.tap_module,
                            alpha=-math.degrees(tr2_dev.tap_phase),
                        )
                    ],
                )
            elif abs(tr2_dev.tap_module - 1.0) > 1e-12 or tr2_dev.tap_changer.total_positions > 1:
                tc: dev.TapChanger = tr2_dev.tap_changer
                steps_rtc: List[IidmRatioTapChangerStep] = list()
                if tc.total_positions > 1:
                    pos_idx: int
                    for pos_idx in range(tc.total_positions):
                        rho_pos: float = 1.0 / (tr2_dev.tap_module + float(pos_idx - tc.tap_position) * tc.dV)
                        steps_rtc.append(IidmRatioTapChangerStep(rho=rho_pos))
                    cur_tap: int = tc.tap_position
                else:
                    steps_rtc.append(IidmRatioTapChangerStep(rho=1.0 / tr2_dev.tap_module))
                    cur_tap = 0
                rtc = IidmRatioTapChanger(
                    low_tap_position=0,
                    tap_position=cur_tap,
                    load_tap_changing_capabilities=tc.total_positions > 1,
                    regulating=False,
                    regulation_mode=RatioRegulationMode.VOLTAGE,
                    steps=steps_rtc,
                )
            else:
                pass

            iidm_tr2: IidmTwoWindingsTransformer = IidmTwoWindingsTransformer(
                id_=tr_id,
                name=tr2_dev.name,
                voltage_level_id1=vl1_tr,
                bus1=b1_tr if tr2_dev.active else "",
                connectable_bus1=b1_tr,
                voltage_level_id2=vl2_tr,
                bus2=b2_tr if tr2_dev.active else "",
                connectable_bus2=b2_tr,
                r=tr2_dev.R * z_base_tr,
                x=tr2_dev.X * z_base_tr,
                g=tr2_dev.G * y_base_tr,
                b=tr2_dev.B * y_base_tr,
                rated_u1=tr2_dev.HV if tr2_dev.bus_from.Vnom >= tr2_dev.bus_to.Vnom else tr2_dev.LV,
                rated_u2=tr2_dev.LV if tr2_dev.bus_from.Vnom >= tr2_dev.bus_to.Vnom else tr2_dev.HV,
                rated_s=tr2_dev.Sn if (tr2_dev.Sn > 0.0 and tr2_dev.Sn < 9000.0) else None,
                ratio_tap_changer=rtc,
                phase_tap_changer=ptc,
            )

            if tr2_dev.bus_from.substation is not None and tr2_dev.bus_from.substation.idtag in se_map:
                se_map[tr2_dev.bus_from.substation.idtag].two_windings_transformers.append(iidm_tr2)
            elif tr2_dev.bus_to.substation is not None and tr2_dev.bus_to.substation.idtag in se_map:
                se_map[tr2_dev.bus_to.substation.idtag].two_windings_transformers.append(iidm_tr2)
            else:
                iidm_circuit.two_windings_transformers.append(iidm_tr2)
        else:
            pass

    # Three-windings transformers
    tr3_dev: dev.Transformer3W
    for idx_tr3, tr3_dev in enumerate(grid.transformers3w):
        if (
            tr3_dev.bus1 is not None
            and tr3_dev.bus2 is not None
            and tr3_dev.bus3 is not None
            and tr3_dev.bus1.idtag in bus_id_by_idtag
            and tr3_dev.bus2.idtag in bus_id_by_idtag
            and tr3_dev.bus3.idtag in bus_id_by_idtag
        ):
            v0_tr3: float = tr3_dev.V1 if tr3_dev.V1 > 0.0 else 1.0
            z_base_3: float = v0_tr3 * v0_tr3 / grid.Sbase
            r1_ohm: float = 0.5 * (tr3_dev.r12 + tr3_dev.r31 - tr3_dev.r23) * z_base_3
            r2_ohm: float = 0.5 * (tr3_dev.r12 + tr3_dev.r23 - tr3_dev.r31) * z_base_3
            r3_ohm: float = 0.5 * (tr3_dev.r23 + tr3_dev.r31 - tr3_dev.r12) * z_base_3
            x1_ohm: float = 0.5 * (tr3_dev.x12 + tr3_dev.x31 - tr3_dev.x23) * z_base_3
            x2_ohm: float = 0.5 * (tr3_dev.x12 + tr3_dev.x23 - tr3_dev.x31) * z_base_3
            x3_ohm: float = 0.5 * (tr3_dev.x23 + tr3_dev.x31 - tr3_dev.x12) * z_base_3
            tr3_id: str = _unique_id(tr3_dev.code, f"TR3_{idx_tr3}", used_ids)
            iidm_tr3: IidmThreeWindingsTransformer = IidmThreeWindingsTransformer(
                id_=tr3_id,
                name=tr3_dev.name,
                rated_u0=v0_tr3,
                voltage_level_id1=bus_vl_by_idtag[tr3_dev.bus1.idtag],
                bus1=bus_id_by_idtag[tr3_dev.bus1.idtag],
                connectable_bus1=bus_id_by_idtag[tr3_dev.bus1.idtag],
                r1=r1_ohm,
                x1=x1_ohm,
                rated_u1=tr3_dev.V1,
                voltage_level_id2=bus_vl_by_idtag[tr3_dev.bus2.idtag],
                bus2=bus_id_by_idtag[tr3_dev.bus2.idtag],
                connectable_bus2=bus_id_by_idtag[tr3_dev.bus2.idtag],
                r2=r2_ohm,
                x2=x2_ohm,
                rated_u2=tr3_dev.V2,
                voltage_level_id3=bus_vl_by_idtag[tr3_dev.bus3.idtag],
                bus3=bus_id_by_idtag[tr3_dev.bus3.idtag],
                connectable_bus3=bus_id_by_idtag[tr3_dev.bus3.idtag],
                r3=r3_ohm,
                x3=x3_ohm,
                rated_u3=tr3_dev.V3,
            )
            if tr3_dev.bus1.substation is not None and tr3_dev.bus1.substation.idtag in se_map:
                se_map[tr3_dev.bus1.substation.idtag].three_windings_transformers.append(iidm_tr3)
            else:
                iidm_circuit.three_windings_transformers.append(iidm_tr3)
        else:
            pass

    # HVDC Lines (create VSC stations on both ends)
    hvdc_dev: dev.HvdcLine
    for idx_hv, hvdc_dev in enumerate(grid.hvdc_lines):
        if (
            hvdc_dev.bus_from is not None
            and hvdc_dev.bus_to is not None
            and hvdc_dev.bus_from.idtag in bus_id_by_idtag
            and hvdc_dev.bus_to.idtag in bus_id_by_idtag
        ):
            vl1_hv: str = bus_vl_by_idtag[hvdc_dev.bus_from.idtag]
            vl2_hv: str = bus_vl_by_idtag[hvdc_dev.bus_to.idtag]
            b1_hv: str = bus_id_by_idtag[hvdc_dev.bus_from.idtag]
            b2_hv: str = bus_id_by_idtag[hvdc_dev.bus_to.idtag]
            hv_id: str = _unique_id(hvdc_dev.code, f"HVDC_{idx_hv}", used_ids)
            st1_id: str = _unique_id(f"{hv_id}_VSC1", f"VSC1_{idx_hv}", used_ids)
            st2_id: str = _unique_id(f"{hv_id}_VSC2", f"VSC2_{idx_hv}", used_ids)
            loss_pct: float = hvdc_dev.loss_factor * 50.0
            vl_obj_by_id[vl1_hv].vsc_converter_stations.append(
                IidmVscConverterStation(
                    id_=st1_id,
                    bus=b1_hv if hvdc_dev.active else "",
                    connectable_bus=b1_hv,
                    loss_factor=loss_pct,
                    voltage_regulator_on=True,
                    voltage_setpoint=hvdc_dev.Vset_f * hvdc_dev.bus_from.Vnom,
                )
            )
            vl_obj_by_id[vl2_hv].vsc_converter_stations.append(
                IidmVscConverterStation(
                    id_=st2_id,
                    bus=b2_hv if hvdc_dev.active else "",
                    connectable_bus=b2_hv,
                    loss_factor=loss_pct,
                    voltage_regulator_on=True,
                    voltage_setpoint=hvdc_dev.Vset_t * hvdc_dev.bus_to.Vnom,
                )
            )
            mode: ConvertersMode = (
                ConvertersMode.SIDE_1_RECTIFIER_SIDE_2_INVERTER
                if hvdc_dev.Pset >= 0.0
                else ConvertersMode.SIDE_1_INVERTER_SIDE_2_RECTIFIER
            )
            iidm_circuit.hvdc_lines.append(
                IidmHvdcLine(
                    id_=hv_id,
                    name=hvdc_dev.name,
                    r=hvdc_dev.r,
                    nominal_v=hvdc_dev.dc_link_voltage if hvdc_dev.dc_link_voltage > 0.0 else 400.0,
                    active_power_setpoint=abs(hvdc_dev.Pset),
                    max_p=hvdc_dev.rate,
                    converters_mode=mode,
                    converter_station1=st1_id,
                    converter_station2=st2_id,
                )
            )
        else:
            pass

    # Detailed DC Lines
    dcl_dev: dev.DcLine
    for idx_dcl, dcl_dev in enumerate(grid.dc_lines):
        if (
            dcl_dev.bus_from is not None
            and dcl_dev.bus_to is not None
            and dcl_dev.bus_from.idtag in dc_node_id_by_idtag
            and dcl_dev.bus_to.idtag in dc_node_id_by_idtag
        ):
            v_dc_b: float = max(dcl_dev.bus_from.Vnom, dcl_dev.bus_to.Vnom)
            z_dc_b: float = (v_dc_b * v_dc_b / grid.Sbase) if v_dc_b > 0.0 else 1.0
            iidm_circuit.dc_lines.append(
                IidmDcLine(
                    id_=_unique_id(dcl_dev.code, f"DCL_{idx_dcl}", used_ids),
                    name=dcl_dev.name,
                    dc_node1=dc_node_id_by_idtag[dcl_dev.bus_from.idtag],
                    dc_node2=dc_node_id_by_idtag[dcl_dev.bus_to.idtag],
                    r=dcl_dev.R * z_dc_b,
                    connected1=dcl_dev.active,
                    connected2=dcl_dev.active,
                )
            )
        else:
            pass

    # Detailed VSC converters
    vsc_dev: dev.VSC
    for idx_dv, vsc_dev in enumerate(grid.get_vsc()):
        if (
            vsc_dev.bus_from is not None
            and vsc_dev.bus_to is not None
            and vsc_dev.bus_from.idtag in dc_node_id_by_idtag
            and vsc_dev.bus_to.idtag in bus_id_by_idtag
        ):
            vl_id_v: str = bus_vl_by_idtag[vsc_dev.bus_to.idtag]
            b_ac_v: str = bus_id_by_idtag[vsc_dev.bus_to.idtag]
            dc1_v: str = dc_node_id_by_idtag[vsc_dev.bus_from.idtag]
            dc2_v: str = (
                dc_node_id_by_idtag[vsc_dev.bus_dc_n.idtag]
                if (vsc_dev.bus_dc_n is not None and vsc_dev.bus_dc_n.idtag in dc_node_id_by_idtag)
                else ""
            )
            v_reg_v: bool = vsc_dev.control1 == ConverterControlType.Vm_ac
            v_sp_kv: float | None = (vsc_dev.control1_val * vsc_dev.bus_to.Vnom) if v_reg_v else None
            q_sp_v: float | None = None if v_reg_v else vsc_dev.control1_val
            if vsc_dev.control2 == ConverterControlType.Vm_dc:
                vsc_mode: AcDcConverterControlMode = AcDcConverterControlMode.V_DC
                t_vdc: float | None = vsc_dev.control2_val * vsc_dev.bus_from.Vnom
                t_p: float | None = None
            elif vsc_dev.control2 == ConverterControlType.Pdc_droop:
                vsc_mode = AcDcConverterControlMode.P_PCC_DROOP
                t_vdc = None
                t_p = vsc_dev.control2_val
            else:
                vsc_mode = AcDcConverterControlMode.P_PCC
                t_vdc = None
                t_p = vsc_dev.control2_val

            vl_obj_by_id[vl_id_v].voltage_source_converters.append(
                IidmVoltageSourceConverter(
                    id_=_unique_id(vsc_dev.code, f"VSC_{idx_dv}", used_ids),
                    name=vsc_dev.name,
                    dc_node1=dc1_v,
                    dc_connected1=vsc_dev.active,
                    dc_node2=dc2_v,
                    dc_connected2=vsc_dev.active if dc2_v != "" else False,
                    idle_loss=vsc_dev.alpha1,
                    switching_loss=vsc_dev.alpha2,
                    resistive_loss=vsc_dev.alpha3,
                    control_mode=vsc_mode,
                    target_p=t_p,
                    target_vdc=t_vdc,
                    bus1=b_ac_v if vsc_dev.active else "",
                    connectable_bus1=b_ac_v,
                    voltage_regulator_on=v_reg_v,
                    voltage_setpoint=v_sp_kv,
                    reactive_power_setpoint=q_sp_v,
                )
            )
        else:
            pass

    # Detailed LCC converters
    lcc_dev: dev.LCC
    for idx_dlcc, lcc_dev in enumerate(grid.get_lcc()):
        if (
            lcc_dev.bus_from is not None
            and lcc_dev.bus_to is not None
            and lcc_dev.bus_from.idtag in dc_node_id_by_idtag
            and lcc_dev.bus_to.idtag in bus_id_by_idtag
        ):
            vl_id_l: str = bus_vl_by_idtag[lcc_dev.bus_to.idtag]
            b_ac_l: str = bus_id_by_idtag[lcc_dev.bus_to.idtag]
            dc1_l: str = dc_node_id_by_idtag[lcc_dev.bus_from.idtag]
            dc2_l: str = (
                dc_node_id_by_idtag[lcc_dev.bus_dc_n.idtag]
                if (lcc_dev.bus_dc_n is not None and lcc_dev.bus_dc_n.idtag in dc_node_id_by_idtag)
                else ""
            )
            if lcc_dev.lcc_control == LccControlType.DcVoltage:
                lcc_cmode: AcDcConverterControlMode = AcDcConverterControlMode.V_DC
                lcc_tvdc: float | None = lcc_dev.control_setpoint
                lcc_tp: float | None = None
            else:
                lcc_cmode = AcDcConverterControlMode.P_PCC
                lcc_tvdc = None
                lcc_tp = lcc_dev.control_setpoint

            vl_obj_by_id[vl_id_l].line_commutated_converters.append(
                IidmLineCommutatedConverter(
                    id_=_unique_id(lcc_dev.code, f"LCC_{idx_dlcc}", used_ids),
                    name=lcc_dev.name,
                    dc_node1=dc1_l,
                    dc_connected1=lcc_dev.active,
                    dc_node2=dc2_l,
                    dc_connected2=lcc_dev.active if dc2_l != "" else False,
                    control_mode=lcc_cmode,
                    target_p=lcc_tp,
                    target_vdc=lcc_tvdc,
                    bus1=b_ac_l if lcc_dev.active else "",
                    connectable_bus1=b_ac_l,
                )
            )
        else:
            pass

    # Areas
    area_dev: dev.Area
    for idx_ar, area_dev in enumerate(grid.areas):
        ar_id: str = _unique_id(area_dev.code, f"AREA_{idx_ar}", used_ids)
        iidm_ar: IidmArea = IidmArea(
            id_=ar_id,
            name=area_dev.name,
            area_type="ControlArea",
        )
        iidm_ar.voltage_level_ids = area_vls.get(area_dev.idtag, list())
        iidm_circuit.areas.append(iidm_ar)

    return iidm_circuit


def veragrid_to_iidm(grid: dev.MultiCircuit, file_path: str, logger: Logger | None = None) -> None:
    """
    Convert a VeraGrid MultiCircuit and write it to an XIIDM file.

    :param grid: Source VeraGrid MultiCircuit.
    :param file_path: Destination .iidm / .xiidm / .xiidm.bz2 file path.
    :param logger: Optional VeraGrid Logger.
    """
    log: Logger = Logger() if logger is None else logger
    iidm_circuit: IidmCircuit = veragrid_to_iidm_circuit(grid=grid, logger=log)
    write_xiidm_file(circuit=iidm_circuit, file_path=file_path, logger=log)
