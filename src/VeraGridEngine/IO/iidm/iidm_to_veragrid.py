# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import math
from typing import Dict, List, Set, Tuple
import VeraGridEngine.Devices as dev
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import (
    ConverterControlType,
    GeneratorControlMode,
    LccControlType,
    LccOperatingMode,
    LoadModelType,
    ShuntControlMode,
    TapChangerTypes,
)
from VeraGridEngine.IO.iidm.devices import (
    AcDcConverterControlMode,
    ConvertersMode,
    IidmArea,
    IidmBattery,
    IidmBus,
    IidmBusbarSection,
    IidmCalculatedBus,
    IidmCircuit,
    IidmDanglingLine,
    IidmDcLine,
    IidmDcNode,
    IidmDcSwitch,
    IidmGenerator,
    IidmHvdcLine,
    IidmInternalConnection,
    IidmLccConverterStation,
    IidmLine,
    IidmLineCommutatedConverter,
    IidmLoad,
    IidmPhaseTapChangerStep,
    IidmRatioTapChangerStep,
    IidmShunt,
    IidmStaticVarCompensator,
    IidmSubstation,
    IidmSubstationPosition,
    IidmSwitch,
    IidmTerminalRef,
    IidmThreeWindingsTransformer,
    IidmTieLine,
    IidmTwoWindingsTransformer,
    IidmVoltageLevel,
    IidmVoltageSourceConverter,
    IidmVscConverterStation,
    ShuntModelType,
    Side,
    StaticVarCompensatorRegulationMode,
    TopologyKind,
)
from VeraGridEngine.IO.iidm.iidm_parser import parse_xiidm_file


def _uf_find(parent: Dict[int, int], node: int) -> int:
    """
    Find connected-component root in a node-breaker union-find structure.

    :param parent: Disjoint-set parent dictionary.
    :param node: Node index.
    :return: Root node index.
    """
    curr: int = node
    while parent.get(curr, curr) != curr:
        parent[curr] = parent.get(parent[curr], parent[curr])
        curr = parent[curr]
    return curr


def _uf_union(parent: Dict[int, int], a: int, b: int) -> None:
    """
    Merge two nodes in a node-breaker union-find structure.

    :param parent: Disjoint-set parent dictionary.
    :param a: First node index.
    :param b: Second node index.
    """
    ra: int = _uf_find(parent, a)
    rb: int = _uf_find(parent, b)
    if ra != rb:
        parent[rb] = ra
    else:
        pass


def _merge_iidm_nodes(parent: Dict[int, int], section_counts: Dict[int, int], a: int, b: int) -> bool:
    """Merge nodes unless that would collapse two physical busbar sections.

    :param parent: Disjoint-set parent dictionary.
    :param section_counts: Number of sections in each disjoint-set root.
    :param a: First node.
    :param b: Second node.
    :return: Whether the nodes could be merged.
    """
    first: int = _uf_find(parent, a)
    second: int = _uf_find(parent, b)
    if first == second:
        return True
    elif section_counts.get(first, 0) > 0 and section_counts.get(second, 0) > 0:
        return False
    else:
        count: int = section_counts.get(first, 0) + section_counts.get(second, 0)
        _uf_union(parent, first, second)
        section_counts[first] = count
        return True


def _resolve_bus(
    vl_id: str,
    bus_id: str,
    node: int | None,
    bus_by_id: Dict[str, dev.Bus],
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus],
) -> dev.Bus | None:
    """
    Resolve a VeraGrid Bus from either a bus ID or a (voltageLevelId, node) pair.

    :param vl_id: Voltage level ID.
    :param bus_id: Bus ID (may be empty if disconnected or node-breaker).
    :param node: Node index (for node-breaker topology).
    :param bus_by_id: Mapping from IIDM bus ID to VeraGrid Bus.
    :param bus_by_vl_node: Mapping from (voltageLevelId, node) to VeraGrid Bus.
    :return: Resolved dev.Bus or None.
    """
    if bus_id != "":
        found: dev.Bus | None = bus_by_id.get(bus_id, None)
        if found is not None:
            return found
        else:
            pass
    else:
        pass

    if node is not None and vl_id != "":
        return bus_by_vl_node.get((vl_id, node), None)
    else:
        return None


def _build_node_breaker_buses(
    vl: IidmVoltageLevel,
    vl_dev: dev.VoltageLevel,
    grid: dev.MultiCircuit,
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus],
    bus_by_id: Dict[str, dev.Bus],
) -> List[dev.Bus]:
    """
    Build VeraGrid Bus and Switch objects for a NODE_BREAKER voltage level.

    :param vl: IIDM voltage level.
    :param vl_dev: VeraGrid VoltageLevel.
    :param grid: Destination MultiCircuit.
    :param bus_by_vl_node: Output mapping (vl.id, node) -> dev.Bus.
    :param bus_by_id: Output mapping busbarSection.id -> dev.Bus.
    :return: Calculation buses belonging to this voltage level, in node order.
    """
    parent: Dict[int, int] = dict()
    all_nodes: Set[int] = set()

    bbs: IidmBusbarSection
    for bbs in vl.busbar_sections:
        if bbs.node >= 0:
            all_nodes.add(bbs.node)
            parent[bbs.node] = bbs.node
        else:
            pass

    sw: IidmSwitch
    for sw in vl.switches:
        if sw.node1 is not None and sw.node2 is not None:
            all_nodes.add(sw.node1)
            all_nodes.add(sw.node2)
            parent[sw.node1] = sw.node1
            parent[sw.node2] = sw.node2
        else:
            pass

    ic: IidmInternalConnection
    for ic in vl.internal_connections:
        all_nodes.add(ic.node1)
        all_nodes.add(ic.node2)
        parent[ic.node1] = ic.node1
        parent[ic.node2] = ic.node2

    cb: IidmCalculatedBus
    for cb in vl.calculated_buses:
        n: int
        for n in cb.nodes:
            all_nodes.add(n)
            parent[n] = n

    # Collect nodes referenced by injections in this voltage level
    for gen in vl.generators:
        if gen.node is not None:
            all_nodes.add(gen.node)
            parent[gen.node] = gen.node
        else:
            pass
    for batt in vl.batteries:
        if batt.node is not None:
            all_nodes.add(batt.node)
            parent[batt.node] = batt.node
        else:
            pass
    for ld in vl.loads:
        if ld.node is not None:
            all_nodes.add(ld.node)
            parent[ld.node] = ld.node
        else:
            pass
    for sh in vl.shunts:
        if sh.node is not None:
            all_nodes.add(sh.node)
            parent[sh.node] = sh.node
        else:
            pass
    for dl in vl.dangling_lines:
        if dl.node is not None:
            all_nodes.add(dl.node)
            parent[dl.node] = dl.node
        else:
            pass
    for svc in vl.svcs:
        if svc.node is not None:
            all_nodes.add(svc.node)
            parent[svc.node] = svc.node
        else:
            pass
    for vsc in vl.vsc_converter_stations:
        if vsc.node is not None:
            all_nodes.add(vsc.node)
            parent[vsc.node] = vsc.node
        else:
            pass
    for lcc in vl.lcc_converter_stations:
        if lcc.node is not None:
            all_nodes.add(lcc.node)
            parent[lcc.node] = lcc.node
        else:
            pass

    # Keep physical sections distinct; the numerical topology processor will
    # reduce the resulting closed switches when forming electrical islands.
    root_section_counts: Dict[int, int] = dict()
    for bbs in vl.busbar_sections:
        if bbs.node >= 0:
            root_section_counts[bbs.node] = root_section_counts.get(bbs.node, 0) + 1
        else:
            pass
    preserved_internal: list[IidmInternalConnection] = list()
    preserved_switch_ids: set[str] = set()
    for ic in vl.internal_connections:
        if not _merge_iidm_nodes(parent, root_section_counts, ic.node1, ic.node2):
            preserved_internal.append(ic)
        else:
            pass

    for sw in vl.switches:
        if sw.node1 is not None and sw.node2 is not None:
            if not sw.open and not sw.retained:
                if not _merge_iidm_nodes(parent, root_section_counts, sw.node1, sw.node2):
                    preserved_switch_ids.add(sw.id)
                else:
                    pass
            else:
                pass
        else:
            pass

    # Map calculated bus voltages/angles and busbar names per component root
    root_vm: Dict[int, float] = dict()
    root_va: Dict[int, float] = dict()
    root_name: Dict[int, str] = dict()

    for cb in vl.calculated_buses:
        # A calculated bus can span several retained calculation nodes. Each
        # node needs the same stored electrical solution as its starting guess.
        for node in cb.nodes:
            r_cb: int = _uf_find(parent, node)
            if cb.v is not None and vl.nominalV > 0.0:
                root_vm[r_cb] = cb.v / vl.nominalV
            else:
                pass
            if cb.angle is not None:
                root_va[r_cb] = math.radians(cb.angle)
            else:
                pass

    for bbs in vl.busbar_sections:
        if bbs.node >= 0:
            r_bbs: int = _uf_find(parent, bbs.node)
            if r_bbs not in root_name:
                root_name[r_bbs] = bbs.name if bbs.name != "" else bbs.id
            else:
                pass
            if bbs.v is not None and vl.nominalV > 0.0 and r_bbs not in root_vm:
                root_vm[r_bbs] = bbs.v / vl.nominalV
            else:
                pass
            if bbs.angle is not None and r_bbs not in root_va:
                root_va[r_bbs] = math.radians(bbs.angle)
            else:
                pass
        else:
            pass

    comp_buses: Dict[int, dev.Bus] = dict()
    node_idx: int
    for node_idx in sorted(all_nodes):
        root_idx: int = _uf_find(parent, node_idx)
        bus_dev: dev.Bus | None = comp_buses.get(root_idx, None)
        if bus_dev is None:
            b_name: str = root_name.get(root_idx, f"{vl.id}_{root_idx}")
            b_code: str = f"{vl.id}_{root_idx}"
            vm0: float = root_vm.get(root_idx, 1.0)
            va0: float = root_va.get(root_idx, 0.0)
            bus_dev = dev.Bus(
                name=b_name,
                code=b_code,
                Vnom=vl.nominalV if vl.nominalV > 0.0 else 10.0,
                Vm0=vm0,
                Va0=va0,
                voltage_level=vl_dev,
            )
            grid.add_bus(obj=bus_dev)
            comp_buses[root_idx] = bus_dev
        else:
            pass
        bus_by_vl_node[(vl.id, node_idx)] = bus_dev

    # One calculation bus cannot point to two distinct physical busbars.
    section_counts: Dict[dev.Bus, int] = dict()
    for bbs in vl.busbar_sections:
        candidate_bus: dev.Bus | None = bus_by_vl_node.get((vl.id, bbs.node), None)
        if candidate_bus is not None:
            section_counts[candidate_bus] = section_counts.get(candidate_bus, 0) + 1
        else:
            pass
    for bbs in vl.busbar_sections:
        if bbs.node >= 0 and (vl.id, bbs.node) in bus_by_vl_node:
            section_bus: dev.Bus | None = bus_by_vl_node[(vl.id, bbs.node)]
            bus_by_id[bbs.id] = section_bus
        else:
            section_bus = None
        # Keep each original section ID even when several share one electrical bus.
        section: dev.BusBar = dev.BusBar(
            name=bbs.name if bbs.name != "" else bbs.id,
            code=bbs.id,
            voltage_level=vl_dev,
        )
        grid.add_bus_bar(obj=section)
        if section_bus is not None and section_counts[section_bus] == 1:
            section_bus.bus_bar = section
        else:
            pass

    # Retain original closed connections that must remain explicit between
    # busbars, using reducible switches for electrical topology processing.
    for ic in preserved_internal:
        b1: dev.Bus | None = bus_by_vl_node.get((vl.id, ic.node1), None)
        b2: dev.Bus | None = bus_by_vl_node.get((vl.id, ic.node2), None)
        if b1 is not None and b2 is not None and b1 is not b2:
            grid.add_switch(obj=dev.Switch(bus_from=b1, bus_to=b2,
                                           name=f"{vl.id} internal connection {ic.node1}-{ic.node2}"))
        else:
            pass
    for sw in vl.switches:
        if (sw.retained or sw.id in preserved_switch_ids) and sw.node1 is not None and sw.node2 is not None:
            b1: dev.Bus | None = bus_by_vl_node.get((vl.id, sw.node1), None)
            b2: dev.Bus | None = bus_by_vl_node.get((vl.id, sw.node2), None)
            if b1 is not None and b2 is not None and b1 is not b2:
                sw_dev: dev.Switch = dev.Switch(
                    bus_from=b1,
                    bus_to=b2,
                    name=sw.name if sw.name != "" else sw.id,
                    code=sw.id,
                    retained=sw.retained,
                    normal_open=sw.open,
                    active=not sw.open,
                )
                grid.add_switch(obj=sw_dev)
            else:
                pass
        else:
            pass

    return list(comp_buses.values())


def _convert_voltage_level(
    vl: IidmVoltageLevel,
    se_dev: dev.Substation | None,
    grid: dev.MultiCircuit,
    vl_dev_dict: Dict[str, dev.VoltageLevel],
    bus_by_id: Dict[str, dev.Bus],
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus],
    buses_by_vl: Dict[str, List[dev.Bus]],
    equipment_bus_map: Dict[str, dev.Bus],
) -> None:
    """
    Convert an IIDM voltage level and its topology into VeraGrid objects.

    :param vl: IIDM voltage level.
    :param se_dev: Parent VeraGrid Substation or None.
    :param grid: Destination MultiCircuit.
    :param vl_dev_dict: Output mapping vl.id -> dev.VoltageLevel.
    :param bus_by_id: Output mapping bus.id -> dev.Bus.
    :param bus_by_vl_node: Output mapping (vl.id, node) -> dev.Bus.
    :param buses_by_vl: Output mapping vl.id -> list of dev.Bus.
    :param equipment_bus_map: Output mapping equipment.id -> dev.Bus.
    """
    vl_name: str = vl.name if vl.name != "" else vl.id
    vl_dev: dev.VoltageLevel = dev.VoltageLevel(
        name=vl_name,
        code=vl.id,
        Vnom=vl.nominalV,
        substation=se_dev,
    )
    grid.add_voltage_level(obj=vl_dev)
    vl_dev_dict[vl.id] = vl_dev
    vl_buses: List[dev.Bus] = list()

    if vl.topologyKind == TopologyKind.BUS_BREAKER:
        b: IidmBus
        for b in vl.buses:
            vm0: float = b.v / vl.nominalV if (b.v is not None and vl.nominalV > 0.0) else 1.0
            va0: float = math.radians(b.angle) if b.angle is not None else 0.0
            bus_dev: dev.Bus = dev.Bus(
                name=b.name if b.name != "" else b.id,
                code=b.id,
                Vnom=vl.nominalV if vl.nominalV > 0.0 else 10.0,
                Vm0=vm0,
                Va0=va0,
                voltage_level=vl_dev,
            )
            grid.add_bus(obj=bus_dev)
            bus_by_id[b.id] = bus_dev
            equipment_bus_map[b.id] = bus_dev
            vl_buses.append(bus_dev)

        sw: IidmSwitch
        for sw in vl.switches:
            b1: dev.Bus | None = bus_by_id.get(sw.bus1, None)
            b2: dev.Bus | None = bus_by_id.get(sw.bus2, None)
            if b1 is not None and b2 is not None and b1 is not b2:
                sw_dev: dev.Switch = dev.Switch(
                    bus_from=b1,
                    bus_to=b2,
                    name=sw.name if sw.name != "" else sw.id,
                    code=sw.id,
                    retained=sw.retained,
                    normal_open=sw.open,
                    active=not sw.open,
                )
                grid.add_switch(obj=sw_dev)
            else:
                pass
    else:
        vl_buses = _build_node_breaker_buses(
            vl=vl,
            vl_dev=vl_dev,
            grid=grid,
            bus_by_vl_node=bus_by_vl_node,
            bus_by_id=bus_by_id,
        )
    buses_by_vl[vl.id] = vl_buses


def _convert_injections_for_vl(
    vl: IidmVoltageLevel,
    grid: dev.MultiCircuit,
    bus_by_id: Dict[str, dev.Bus],
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus],
    equipment_bus_map: Dict[str, dev.Bus],
    paired_dl_ids: Set[str],
    dangling_line_map: Dict[str, Tuple[IidmDanglingLine, dev.Bus | None]],
    converter_bus_map: Dict[str, Tuple[dev.Bus | None, float]],
    pending_control_buses: List[Tuple[dev.Generator | dev.ControllableShunt, IidmTerminalRef, float | None]],
    logger: Logger,
) -> None:
    """
    Convert all injection equipment inside an IIDM voltage level to VeraGrid devices.

    :param vl: IIDM voltage level.
    :param grid: Destination MultiCircuit.
    :param bus_by_id: Bus ID -> dev.Bus map.
    :param bus_by_vl_node: (vl.id, node) -> dev.Bus map.
    :param equipment_bus_map: Equipment ID -> dev.Bus map for terminal resolution.
    :param paired_dl_ids: Set of dangling line IDs that belong to a TieLine.
    :param dangling_line_map: Output map dl.id -> (IidmDanglingLine, bus).
    :param converter_bus_map: Output map converter_station.id -> (bus, lossFactor).
    :param pending_control_buses: Deferred remote control bus bindings.
    :param logger: VeraGrid Logger.
    """
    ld: IidmLoad
    for ld in vl.loads:
        bus_ld: dev.Bus | None = _resolve_bus(vl.id, ld.bus, ld.node, bus_by_id, bus_by_vl_node)
        active_ld: bool = (ld.bus != "" or ld.node is not None)
        if bus_ld is None and ld.connectableBus != "":
            bus_ld = bus_by_id.get(ld.connectableBus, None)
            active_ld = False
        else:
            pass
        if bus_ld is None:
            logger.add_warning("Bus not found for load", device_class="Load", device=ld.id)
        else:
            equipment_bus_map[ld.id] = bus_ld
            if ld.exponentialModel is not None:
                load_dev: dev.Load = dev.Load(
                    name=ld.name if ld.name != "" else ld.id,
                    code=ld.id,
                    P=ld.p0,
                    Q=ld.q0,
                    load_model=LoadModelType.EXPONENTIAL,
                    alpha=ld.exponentialModel.np,
                    beta=ld.exponentialModel.nq,
                    active=active_ld,
                )
            elif ld.zipModel is not None:
                load_dev = dev.Load(
                    name=ld.name if ld.name != "" else ld.id,
                    code=ld.id,
                    P=ld.p0 * ld.zipModel.c0p,
                    Q=ld.q0 * ld.zipModel.c0q,
                    Ir=ld.p0 * ld.zipModel.c1p,
                    Ii=-ld.q0 * ld.zipModel.c1q,
                    G=ld.p0 * ld.zipModel.c2p,
                    B=-ld.q0 * ld.zipModel.c2q,
                    load_model=LoadModelType.ZIP,
                    active=active_ld,
                )
            else:
                load_dev = dev.Load(
                    name=ld.name if ld.name != "" else ld.id,
                    code=ld.id,
                    P=ld.p0,
                    Q=ld.q0,
                    load_model=LoadModelType.ZIP,
                    active=active_ld,
                )
            grid.add_load(bus=bus_ld, api_obj=load_dev)

    gen: IidmGenerator
    for gen in vl.generators:
        bus_gen: dev.Bus | None = _resolve_bus(vl.id, gen.bus, gen.node, bus_by_id, bus_by_vl_node)
        active_gen: bool = (gen.bus != "" or gen.node is not None)
        if bus_gen is None and gen.connectableBus != "":
            bus_gen = bus_by_id.get(gen.connectableBus, None)
            active_gen = False
        else:
            pass
        if bus_gen is None:
            logger.add_warning("Bus not found for generator", device_class="Generator", device=gen.id)
        else:
            equipment_bus_map[gen.id] = bus_gen
            vset_pu: float = 1.0
            if gen.targetV is not None and bus_gen.Vnom > 0.0:
                vset_pu = gen.targetV / bus_gen.Vnom
            else:
                pass
            ctrl_mode: GeneratorControlMode = (
                GeneratorControlMode.V if gen.voltageRegulatorOn else GeneratorControlMode.Q
            )
            snom: float = gen.ratedS if (gen.ratedS is not None and gen.ratedS > 0.0) else 9999.0
            gen_dev: dev.Generator = dev.Generator(
                name=gen.name if gen.name != "" else gen.id,
                code=gen.id,
                P=gen.targetP,
                Q=gen.targetQ,
                vset=vset_pu,
                Pmin=gen.minP,
                Pmax=gen.maxP,
                Qmin=gen.reactiveLimits.minQ,
                Qmax=gen.reactiveLimits.maxQ,
                Snom=snom,
                active=active_gen,
                control_mode=ctrl_mode,
            )
            # Keep the original IIDM source as a shared native technology;
            # its namespaced code avoids confusing it with unrelated labels.
            technology_code: str = f"IIDM:energySource:{gen.energySource.name}"
            matches: List[dev.Technology] = [technology for technology in grid.technologies
                                             if technology.code == technology_code]
            if len(matches) == 0:
                technology: dev.Technology = dev.Technology(name=gen.energySource.name, code=technology_code)
                grid.add_technology(technology)
            elif len(matches) == 1:
                technology = matches[0]
            else:
                raise ValueError(f"Duplicate IIDM energy source technology {technology_code}")
            gen_dev.technologies.add_object(technology, 1.0)
            if gen.regulatingTerminal is not None:
                pending_control_buses.append((gen_dev, gen.regulatingTerminal, gen.targetV))
            else:
                pass
            grid.add_generator(bus=bus_gen, api_obj=gen_dev)

    batt: IidmBattery
    for batt in vl.batteries:
        bus_batt: dev.Bus | None = _resolve_bus(vl.id, batt.bus, batt.node, bus_by_id, bus_by_vl_node)
        active_batt: bool = (batt.bus != "" or batt.node is not None)
        if bus_batt is None and batt.connectableBus != "":
            bus_batt = bus_by_id.get(batt.connectableBus, None)
            active_batt = False
        else:
            pass
        if bus_batt is None:
            logger.add_warning("Bus not found for battery", device_class="Battery", device=batt.id)
        else:
            equipment_bus_map[batt.id] = bus_batt
            batt_dev: dev.Battery = dev.Battery(
                name=batt.name if batt.name != "" else batt.id,
                code=batt.id,
                P=batt.targetP,
                Q=batt.targetQ,
                Pmin=batt.minP,
                Pmax=batt.maxP,
                Qmin=batt.reactiveLimits.minQ,
                Qmax=batt.reactiveLimits.maxQ,
                active=active_batt,
                # IIDM battery p0/q0 are fixed injections, not voltage controls.
                control_mode=GeneratorControlMode.Q,
            )
            grid.add_battery(bus=bus_batt, api_obj=batt_dev)

    sh: IidmShunt
    for sh in vl.shunts:
        bus_sh: dev.Bus | None = _resolve_bus(vl.id, sh.bus, sh.node, bus_by_id, bus_by_vl_node)
        active_sh: bool = (sh.bus != "" or sh.node is not None)
        if bus_sh is None and sh.connectableBus != "":
            bus_sh = bus_by_id.get(sh.connectableBus, None)
            active_sh = False
        else:
            pass
        if bus_sh is None:
            logger.add_warning("Bus not found for shunt", device_class="Shunt", device=sh.id)
        else:
            equipment_bus_map[sh.id] = bus_sh
            g_siemens: float = 0.0
            b_siemens: float = 0.0
            if sh.modelType == ShuntModelType.LINEAR:
                g_siemens = sh.gPerSection * float(sh.sectionCount)
                b_siemens = sh.bPerSection * float(sh.sectionCount)
            else:
                if sh.sectionCount > 0 and sh.sectionCount <= len(sh.sections):
                    g_siemens = sh.sections[sh.sectionCount - 1].g
                    b_siemens = sh.sections[sh.sectionCount - 1].b
                else:
                    pass
            v2: float = bus_sh.Vnom * bus_sh.Vnom
            sh_dev: dev.Shunt = dev.Shunt(
                name=sh.name if sh.name != "" else sh.id,
                code=sh.id,
                G=g_siemens * v2,
                B=b_siemens * v2,
                active=active_sh,
            )
            grid.add_shunt(bus=bus_sh, api_obj=sh_dev)

    svc: IidmStaticVarCompensator
    for svc in vl.svcs:
        bus_svc: dev.Bus | None = _resolve_bus(vl.id, svc.bus, svc.node, bus_by_id, bus_by_vl_node)
        active_svc: bool = (svc.bus != "" or svc.node is not None)
        if bus_svc is None and svc.connectableBus != "":
            bus_svc = bus_by_id.get(svc.connectableBus, None)
            active_svc = False
        else:
            pass
        if bus_svc is None:
            logger.add_warning("Bus not found for SVC", device_class="SVC", device=svc.id)
        else:
            equipment_bus_map[svc.id] = bus_svc
            v2_svc: float = bus_svc.Vnom * bus_svc.Vnom
            vset_svc: float = (
                svc.voltageSetpoint / bus_svc.Vnom
                if (svc.voltageSetpoint is not None and bus_svc.Vnom > 0.0)
                else 1.0
            )
            is_reg: bool = svc.regulating and svc.regulationMode == StaticVarCompensatorRegulationMode.VOLTAGE
            svc_dev: dev.ControllableShunt = dev.ControllableShunt(
                name=svc.name if svc.name != "" else svc.id,
                code=svc.id,
                G=0.0,
                B=0.0,
                Bmin=svc.bMin * v2_svc,
                Bmax=svc.bMax * v2_svc,
                vset=vset_svc,
                active=active_svc,
                control_mode=ShuntControlMode.Continuous if is_reg else ShuntControlMode.Locked,
            )
            if svc.regulatingTerminal is not None:
                pending_control_buses.append((svc_dev, svc.regulatingTerminal, svc.voltageSetpoint))
            else:
                pass
            grid.add_controllable_shunt(bus=bus_svc, api_obj=svc_dev)

    dl: IidmDanglingLine
    for dl in vl.dangling_lines:
        bus_dl: dev.Bus | None = _resolve_bus(vl.id, dl.bus, dl.node, bus_by_id, bus_by_vl_node)
        active_dl: bool = (dl.bus != "" or dl.node is not None)
        if bus_dl is None and dl.connectableBus != "":
            bus_dl = bus_by_id.get(dl.connectableBus, None)
            active_dl = False
        else:
            pass
        dangling_line_map[dl.id] = (dl, bus_dl)
        if bus_dl is not None:
            equipment_bus_map[dl.id] = bus_dl
            if dl.id not in paired_dl_ids:
                p_net: float = dl.p0
                q_net: float = dl.q0
                if dl.generationTargetP is not None:
                    p_net -= dl.generationTargetP
                else:
                    pass
                if dl.generationTargetQ is not None:
                    q_net -= dl.generationTargetQ
                else:
                    pass
                z_base_dl: float = (bus_dl.Vnom * bus_dl.Vnom) / grid.Sbase if bus_dl.Vnom > 0.0 else 1.0
                eg_dev: dev.ExternalGrid = dev.ExternalGrid(
                    name=dl.name if dl.name != "" else dl.id,
                    code=dl.id,
                    P=p_net,
                    Q=q_net,
                    r=dl.r / z_base_dl,
                    x=dl.x / z_base_dl,
                    g=dl.g * z_base_dl,
                    b=dl.b * z_base_dl,
                    pairing_key=dl.pairingKey,
                    active=active_dl,
                )
                grid.add_external_grid(bus=bus_dl, api_obj=eg_dev)
            else:
                pass
        else:
            logger.add_warning("Bus not found for dangling line", device_class="DanglingLine", device=dl.id)

    vsc: IidmVscConverterStation
    for vsc in vl.vsc_converter_stations:
        bus_vsc: dev.Bus | None = _resolve_bus(vl.id, vsc.bus, vsc.node, bus_by_id, bus_by_vl_node)
        if bus_vsc is None and vsc.connectableBus != "":
            bus_vsc = bus_by_id.get(vsc.connectableBus, None)
        else:
            pass
        converter_bus_map[vsc.id] = (bus_vsc, vsc.lossFactor)
        if bus_vsc is not None:
            equipment_bus_map[vsc.id] = bus_vsc
        else:
            pass

    lcc: IidmLccConverterStation
    for lcc in vl.lcc_converter_stations:
        bus_lcc: dev.Bus | None = _resolve_bus(vl.id, lcc.bus, lcc.node, bus_by_id, bus_by_vl_node)
        if bus_lcc is None and lcc.connectableBus != "":
            bus_lcc = bus_by_id.get(lcc.connectableBus, None)
        else:
            pass
        converter_bus_map[lcc.id] = (bus_lcc, lcc.lossFactor)
        if bus_lcc is not None:
            equipment_bus_map[lcc.id] = bus_lcc
        else:
            pass


def _convert_two_windings_transformer(
    tr: IidmTwoWindingsTransformer,
    grid: dev.MultiCircuit,
    bus_by_id: Dict[str, dev.Bus],
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus],
    branch_endpoints: Dict[str, Tuple[dev.Bus, dev.Bus]],
    logger: Logger,
) -> None:
    """
    Convert an IIDM TwoWindingsTransformer to a VeraGrid Transformer2W.

    :param tr: IIDM TwoWindingsTransformer.
    :param grid: Destination MultiCircuit.
    :param bus_by_id: Bus ID -> dev.Bus map.
    :param bus_by_vl_node: (vl.id, node) -> dev.Bus map.
    :param branch_endpoints: Output map tr.id -> (bus1, bus2).
    :param logger: VeraGrid Logger.
    """
    bus1: dev.Bus | None = _resolve_bus(tr.voltageLevelId1, tr.bus1, tr.node1, bus_by_id, bus_by_vl_node)
    bus2: dev.Bus | None = _resolve_bus(tr.voltageLevelId2, tr.bus2, tr.node2, bus_by_id, bus_by_vl_node)
    active1: bool = (tr.bus1 != "" or tr.node1 is not None)
    active2: bool = (tr.bus2 != "" or tr.node2 is not None)
    if bus1 is None and tr.connectableBus1 != "":
        bus1 = bus_by_id.get(tr.connectableBus1, None)
        active1 = False
    else:
        pass
    if bus2 is None and tr.connectableBus2 != "":
        bus2 = bus_by_id.get(tr.connectableBus2, None)
        active2 = False
    else:
        pass

    if bus1 is None or bus2 is None:
        logger.add_error("Bus not found for TwoWindingsTransformer", device_class="Transformer2W", device=tr.id)
        return
    else:
        pass

    branch_endpoints[tr.id] = (bus1, bus2)

    hv: float = max(tr.ratedU1, tr.ratedU2)
    lv: float = min(tr.ratedU1, tr.ratedU2)
    sn: float = tr.ratedS if (tr.ratedS is not None and tr.ratedS > 0.0) else 9999.0

    # IIDM transformer impedances are referred to the rated second winding;
    # VeraGrid's virtual tap already accounts for the bus nominal voltage.
    v2_base: float = tr.ratedU2 if tr.ratedU2 > 0.0 else bus2.Vnom
    z_base: float = (v2_base * v2_base / grid.Sbase) if v2_base > 0.0 else 1.0
    y_base: float = 1.0 / z_base

    r_pu: float = tr.r / z_base
    x_pu: float = tr.x / z_base
    g_pu: float = tr.g / y_base
    b_pu: float = tr.b / y_base

    tap_module: float = 1.0
    tap_phase_rad: float = 0.0
    if tr.ratioTapChanger is not None and len(tr.ratioTapChanger.steps) > 0:
        if any(not math.isfinite(step.rho) or step.rho <= 0.0 for step in tr.ratioTapChanger.steps):
            raise ValueError(f"Transformer {tr.id} has an invalid ratio-tap ratio")
        else:
            pass
        idx_rtc: int = tr.ratioTapChanger.tapPosition - tr.ratioTapChanger.lowTapPosition
        if idx_rtc >= 0 and idx_rtc < len(tr.ratioTapChanger.steps):
            rtc_step: IidmRatioTapChangerStep = tr.ratioTapChanger.steps[idx_rtc]
            tap_module /= rtc_step.rho
            r_pu *= (1.0 + rtc_step.r / 100.0)
            x_pu *= (1.0 + rtc_step.x / 100.0)
            g_pu *= (1.0 + rtc_step.g / 100.0)
            b_pu *= (1.0 + rtc_step.b / 100.0)
        else:
            pass
    else:
        pass

    if tr.phaseTapChanger is not None and len(tr.phaseTapChanger.steps) > 0:
        if any(not math.isfinite(step.rho) or step.rho <= 0.0 for step in tr.phaseTapChanger.steps):
            raise ValueError(f"Transformer {tr.id} has an invalid phase-tap ratio")
        else:
            pass
        idx_ptc: int = tr.phaseTapChanger.tapPosition - tr.phaseTapChanger.lowTapPosition
        if idx_ptc >= 0 and idx_ptc < len(tr.phaseTapChanger.steps):
            ptc_step: IidmPhaseTapChangerStep = tr.phaseTapChanger.steps[idx_ptc]
            tap_module /= ptc_step.rho
            # IIDM alpha has the opposite orientation to VeraGrid's tap angle.
            tap_phase_rad = -math.radians(ptc_step.alpha)
            r_pu *= (1.0 + ptc_step.r / 100.0)
            x_pu *= (1.0 + ptc_step.x / 100.0)
            g_pu *= (1.0 + ptc_step.g / 100.0)
            b_pu *= (1.0 + ptc_step.b / 100.0)
        else:
            pass
    else:
        pass

    elm: dev.Transformer2W = dev.Transformer2W(
        bus_from=bus1,
        bus_to=bus2,
        name=tr.name if tr.name != "" else tr.id,
        code=tr.id,
        HV=hv,
        LV=lv,
        nominal_power=sn,
        r=r_pu,
        x=x_pu,
        g=g_pu,
        b=b_pu,
        rate=sn,
        tap_module=tap_module,
        tap_phase=tap_phase_rad,
        active=active1 and active2,
    )

    if tr.ratioTapChanger is not None and len(tr.ratioTapChanger.steps) > 1:
        n_steps: int = len(tr.ratioTapChanger.steps)
        dv: float = (1.0 / tr.ratioTapChanger.steps[-1].rho
                     - 1.0 / tr.ratioTapChanger.steps[0].rho) / float(n_steps - 1)
        tap_pos: int = tr.ratioTapChanger.tapPosition - tr.ratioTapChanger.lowTapPosition
        tc_type: TapChangerTypes = (
            TapChangerTypes.VoltageRegulation if tr.ratioTapChanger.regulating else TapChangerTypes.NoRegulation
        )
        elm.tap_changer = dev.TapChanger(
            total_positions=n_steps,
            neutral_position=n_steps // 2,
            normal_position=tap_pos,
            dV=dv,
            tc_type=tc_type,
        )
        elm.tap_changer.tap_position = tap_pos
    else:
        pass

    grid.add_transformer2w(obj=elm)


def _convert_three_windings_transformer(
    tr: IidmThreeWindingsTransformer,
    grid: dev.MultiCircuit,
    bus_by_id: Dict[str, dev.Bus],
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus],
    logger: Logger,
) -> None:
    """
    Convert an IIDM ThreeWindingsTransformer to a VeraGrid Transformer3W.

    :param tr: IIDM ThreeWindingsTransformer.
    :param grid: Destination MultiCircuit.
    :param bus_by_id: Bus ID -> dev.Bus map.
    :param bus_by_vl_node: (vl.id, node) -> dev.Bus map.
    :param logger: VeraGrid Logger.
    """
    bus1: dev.Bus | None = _resolve_bus(tr.voltageLevelId1, tr.bus1, tr.node1, bus_by_id, bus_by_vl_node)
    bus2: dev.Bus | None = _resolve_bus(tr.voltageLevelId2, tr.bus2, tr.node2, bus_by_id, bus_by_vl_node)
    bus3: dev.Bus | None = _resolve_bus(tr.voltageLevelId3, tr.bus3, tr.node3, bus_by_id, bus_by_vl_node)
    if bus1 is None or bus2 is None or bus3 is None:
        logger.add_error("Bus not found for ThreeWindingsTransformer", device_class="Transformer3W", device=tr.id)
        return
    else:
        pass

    v_star: float = tr.ratedU0 if tr.ratedU0 > 0.0 else tr.ratedU1
    z_base: float = (v_star * v_star / grid.Sbase) if v_star > 0.0 else 1.0
    r12: float = (tr.r1 + tr.r2) / z_base
    r23: float = (tr.r2 + tr.r3) / z_base
    r31: float = (tr.r3 + tr.r1) / z_base
    x12: float = (tr.x1 + tr.x2) / z_base
    x23: float = (tr.x2 + tr.x3) / z_base
    x31: float = (tr.x3 + tr.x1) / z_base

    s1: float = tr.ratedS1 if (tr.ratedS1 is not None and tr.ratedS1 > 0.0) else 9999.0
    s2: float = tr.ratedS2 if (tr.ratedS2 is not None and tr.ratedS2 > 0.0) else 9999.0
    s3: float = tr.ratedS3 if (tr.ratedS3 is not None and tr.ratedS3 > 0.0) else 9999.0

    elm: dev.Transformer3W = dev.Transformer3W(
        code=tr.id,
        name=tr.name if tr.name != "" else tr.id,
        bus1=bus1,
        bus2=bus2,
        bus3=bus3,
        V1=tr.ratedU1,
        V2=tr.ratedU2,
        V3=tr.ratedU3,
        r12=r12,
        r23=r23,
        r31=r31,
        x12=x12,
        x23=x23,
        x31=x31,
        rate12=min(s1, s2),
        rate23=min(s2, s3),
        rate31=min(s3, s1),
    )
    grid.add_transformer3w(obj=elm)


def iidm_circuit_to_veragrid(iidm_circuit: IidmCircuit, logger: Logger | None = None) -> dev.MultiCircuit:
    """
    Convert an IidmCircuit intermediate model into a VeraGrid MultiCircuit.

    :param iidm_circuit: Parsed IidmCircuit.
    :param logger: Optional VeraGrid Logger.
    :return: Populated MultiCircuit.
    """
    log: Logger = Logger() if logger is None else logger
    grid: dev.MultiCircuit = dev.MultiCircuit(name=iidm_circuit.name if iidm_circuit.name != "" else iidm_circuit.id)

    country_dict: Dict[str, dev.Country] = dict()
    se_dict: Dict[str, dev.Substation] = dict()
    vl_dev_dict: Dict[str, dev.VoltageLevel] = dict()
    bus_by_id: Dict[str, dev.Bus] = dict()
    bus_by_vl_node: Dict[Tuple[str, int], dev.Bus] = dict()
    buses_by_vl: Dict[str, List[dev.Bus]] = dict()
    equipment_bus_map: Dict[str, dev.Bus] = dict()
    branch_endpoints: Dict[str, Tuple[dev.Bus, dev.Bus]] = dict()

    paired_dl_ids: Set[str] = set()
    tl: IidmTieLine
    for tl in iidm_circuit.tie_lines:
        paired_dl_ids.add(tl.danglingLineId1)
        paired_dl_ids.add(tl.danglingLineId2)

    dangling_line_map: Dict[str, Tuple[IidmDanglingLine, dev.Bus | None]] = dict()
    converter_bus_map: Dict[str, Tuple[dev.Bus | None, float]] = dict()
    pending_control_buses: List[Tuple[dev.Generator | dev.ControllableShunt, IidmTerminalRef, float | None]] = list()

    # 1. Substations and nested voltage levels
    sub: IidmSubstation
    for sub in iidm_circuit.substations:
        country: dev.Country | None = None
        if sub.country != "":
            country = country_dict.get(sub.country, None)
            if country is None:
                country = dev.Country(name=sub.country)
                grid.add_country(obj=country)
                country_dict[sub.country] = country
            else:
                pass
        else:
            pass

        se_dev: dev.Substation = dev.Substation(
            name=sub.name if sub.name != "" else sub.id,
            code=sub.id,
            country=country,
        )
        grid.add_substation(obj=se_dev)
        se_dict[sub.id] = se_dev

        vl: IidmVoltageLevel
        for vl in sub.voltage_levels:
            _convert_voltage_level(
                vl=vl,
                se_dev=se_dev,
                grid=grid,
                vl_dev_dict=vl_dev_dict,
                bus_by_id=bus_by_id,
                bus_by_vl_node=bus_by_vl_node,
                buses_by_vl=buses_by_vl,
                equipment_bus_map=equipment_bus_map,
            )

    # 2. Standalone voltage levels (IIDM >= 1.7)
    vl_standalone: IidmVoltageLevel
    for vl_standalone in iidm_circuit.voltage_levels:
        _convert_voltage_level(
            vl=vl_standalone,
            se_dev=None,
            grid=grid,
            vl_dev_dict=vl_dev_dict,
            bus_by_id=bus_by_id,
            bus_by_vl_node=bus_by_vl_node,
            buses_by_vl=buses_by_vl,
            equipment_bus_map=equipment_bus_map,
        )

    # 3. Injections inside all voltage levels
    for sub in iidm_circuit.substations:
        for vl in sub.voltage_levels:
            _convert_injections_for_vl(
                vl=vl,
                grid=grid,
                bus_by_id=bus_by_id,
                bus_by_vl_node=bus_by_vl_node,
                equipment_bus_map=equipment_bus_map,
                paired_dl_ids=paired_dl_ids,
                dangling_line_map=dangling_line_map,
                converter_bus_map=converter_bus_map,
                pending_control_buses=pending_control_buses,
                logger=log,
            )

    for vl_standalone in iidm_circuit.voltage_levels:
        _convert_injections_for_vl(
            vl=vl_standalone,
            grid=grid,
            bus_by_id=bus_by_id,
            bus_by_vl_node=bus_by_vl_node,
            equipment_bus_map=equipment_bus_map,
            paired_dl_ids=paired_dl_ids,
            dangling_line_map=dangling_line_map,
            converter_bus_map=converter_bus_map,
            pending_control_buses=pending_control_buses,
            logger=log,
        )

    # 4. AC Lines
    line: IidmLine
    for line in iidm_circuit.lines:
        bus1: dev.Bus | None = _resolve_bus(line.voltageLevelId1, line.bus1, line.node1, bus_by_id, bus_by_vl_node)
        bus2: dev.Bus | None = _resolve_bus(line.voltageLevelId2, line.bus2, line.node2, bus_by_id, bus_by_vl_node)
        active1: bool = (line.bus1 != "" or line.node1 is not None)
        active2: bool = (line.bus2 != "" or line.node2 is not None)
        if bus1 is None and line.connectableBus1 != "":
            bus1 = bus_by_id.get(line.connectableBus1, None)
            active1 = False
        else:
            pass
        if bus2 is None and line.connectableBus2 != "":
            bus2 = bus_by_id.get(line.connectableBus2, None)
            active2 = False
        else:
            pass

        if bus1 is None or bus2 is None:
            log.add_error("Bus not found for Line", device_class="Line", device=line.id)
        else:
            branch_endpoints[line.id] = (bus1, bus2)
            vn: float = max(bus1.Vnom, bus2.Vnom)
            z_base: float = (vn * vn / grid.Sbase) if vn > 0.0 else 1.0
            y_base: float = 1.0 / z_base
            rate_mva: float = 9999.0
            if line.permanentLimit1 is not None and vn > 0.0:
                rate_mva = math.sqrt(3.0) * vn * line.permanentLimit1 / 1000.0
            elif line.permanentLimit2 is not None and vn > 0.0:
                rate_mva = math.sqrt(3.0) * vn * line.permanentLimit2 / 1000.0
            else:
                pass
            line_dev: dev.Line = dev.Line(
                bus_from=bus1,
                bus_to=bus2,
                name=line.name if line.name != "" else line.id,
                code=line.id,
                r=line.r / z_base,
                x=line.x / z_base,
                g=(line.g1 + line.g2) / y_base,
                b=(line.b1 + line.b2) / y_base,
                rate=rate_mva,
                active=active1 and active2,
            )
            grid.add_line(obj=line_dev, logger=log)

    # 5. Tie lines
    for tl in iidm_circuit.tie_lines:
        pair1: Tuple[IidmDanglingLine, dev.Bus | None] | None = dangling_line_map.get(tl.danglingLineId1, None)
        pair2: Tuple[IidmDanglingLine, dev.Bus | None] | None = dangling_line_map.get(tl.danglingLineId2, None)
        if pair1 is not None and pair2 is not None and pair1[1] is not None and pair2[1] is not None:
            dl1: IidmDanglingLine = pair1[0]
            b_tl1: dev.Bus = pair1[1]
            dl2: IidmDanglingLine = pair2[0]
            b_tl2: dev.Bus = pair2[1]
            vn_tl: float = max(b_tl1.Vnom, b_tl2.Vnom)
            z_base_tl: float = (vn_tl * vn_tl / grid.Sbase) if vn_tl > 0.0 else 1.0
            y_base_tl: float = 1.0 / z_base_tl
            tl_dev: dev.Line = dev.Line(
                bus_from=b_tl1,
                bus_to=b_tl2,
                name=tl.name if tl.name != "" else tl.id,
                code=tl.id,
                r=(dl1.r + dl2.r) / z_base_tl,
                x=(dl1.x + dl2.x) / z_base_tl,
                b=(dl1.b + dl2.b) / y_base_tl,
            )
            grid.add_line(obj=tl_dev, logger=log)
        else:
            log.add_warning("Could not resolve TieLine endpoints", device_class="TieLine", device=tl.id)

    # 6. Transformers (inside substations and standalone)
    for sub in iidm_circuit.substations:
        tr2: IidmTwoWindingsTransformer
        for tr2 in sub.two_windings_transformers:
            _convert_two_windings_transformer(tr2, grid, bus_by_id, bus_by_vl_node, branch_endpoints, log)
        tr3: IidmThreeWindingsTransformer
        for tr3 in sub.three_windings_transformers:
            _convert_three_windings_transformer(tr3, grid, bus_by_id, bus_by_vl_node, log)

    for tr2 in iidm_circuit.two_windings_transformers:
        _convert_two_windings_transformer(tr2, grid, bus_by_id, bus_by_vl_node, branch_endpoints, log)
    for tr3 in iidm_circuit.three_windings_transformers:
        _convert_three_windings_transformer(tr3, grid, bus_by_id, bus_by_vl_node, log)

    # 7. HVDC Lines
    hvdc: IidmHvdcLine
    for hvdc in iidm_circuit.hvdc_lines:
        st1: Tuple[dev.Bus | None, float] | None = converter_bus_map.get(hvdc.converterStation1, None)
        st2: Tuple[dev.Bus | None, float] | None = converter_bus_map.get(hvdc.converterStation2, None)
        if st1 is not None and st2 is not None and st1[0] is not None and st2[0] is not None:
            pset_signed: float = (
                hvdc.activePowerSetpoint
                if hvdc.convertersMode == ConvertersMode.SIDE_1_RECTIFIER_SIDE_2_INVERTER
                else -hvdc.activePowerSetpoint
            )
            hvdc_dev: dev.HvdcLine = dev.HvdcLine(
                bus_from=st1[0],
                bus_to=st2[0],
                name=hvdc.name if hvdc.name != "" else hvdc.id,
                code=hvdc.id,
                Pset=pset_signed,
                rate=hvdc.maxP if hvdc.maxP > 0.0 else 9999.0,
                r=hvdc.r,
                loss_factor=(st1[1] + st2[1]) / 100.0,
            )
            grid.add_hvdc(obj=hvdc_dev)
        else:
            log.add_warning("Could not resolve HVDC converter stations", device_class="HvdcLine", device=hvdc.id)

    # 8. Resolve remote control buses
    item: Tuple[dev.Generator | dev.ControllableShunt, IidmTerminalRef, float | None]
    for item in pending_control_buses:
        ctrl_dev: dev.Generator | dev.ControllableShunt = item[0]
        t_ref: IidmTerminalRef = item[1]
        target_bus: dev.Bus | None = equipment_bus_map.get(t_ref.id, None)
        if target_bus is None:
            target_bus = bus_by_id.get(t_ref.id, None)
        else:
            pass
        if target_bus is None and t_ref.id in branch_endpoints:
            ep: Tuple[dev.Bus, dev.Bus] = branch_endpoints[t_ref.id]
            target_bus = ep[1] if t_ref.side == Side.TWO else ep[0]
        else:
            pass
        if target_bus is not None:
            ctrl_dev.control_bus = target_bus
            # IIDM targetV is in kV at the regulated terminal, whose base may
            # differ greatly from the controller's connection-bus voltage.
            if item[2] is not None and target_bus.Vnom > 0.0:
                ctrl_dev.Vset = item[2] / target_bus.Vnom
            else:
                pass
        else:
            pass

    # 9. Areas
    iidm_area: IidmArea
    for iidm_area in iidm_circuit.areas:
        area_dev: dev.Area = dev.Area(
            name=iidm_area.name if iidm_area.name != "" else iidm_area.id,
            code=iidm_area.id,
        )
        grid.add_area(obj=area_dev)
        vl_ref_id: str
        for vl_ref_id in iidm_area.voltage_level_ids:
            vl_b_list: List[dev.Bus] = buses_by_vl.get(vl_ref_id, list())
            b_in_vl: dev.Bus
            for b_in_vl in vl_b_list:
                b_in_vl.area = area_dev

    # 10. Detailed DC Grid (dcNode, dcLine, dcSwitch, voltageSourceConverter)
    dc_bus_map: Dict[str, dev.Bus] = dict()
    dcn: IidmDcNode
    for dcn in iidm_circuit.dc_nodes:
        vm_dc: float = (dcn.v / dcn.nominalV) if (dcn.v is not None and dcn.nominalV > 0.0) else 1.0
        dc_bus: dev.Bus = dev.Bus(
            name=dcn.name if dcn.name != "" else dcn.id,
            code=dcn.id,
            Vnom=dcn.nominalV if dcn.nominalV > 0.0 else 400.0,
            Vm0=vm_dc,
            is_dc=True,
        )
        grid.add_bus(obj=dc_bus)
        dc_bus_map[dcn.id] = dc_bus

    dcl: IidmDcLine
    for dcl in iidm_circuit.dc_lines:
        dcb1: dev.Bus | None = dc_bus_map.get(dcl.dcNode1, None)
        dcb2: dev.Bus | None = dc_bus_map.get(dcl.dcNode2, None)
        if dcb1 is not None and dcb2 is not None:
            v_dc_base: float = max(dcb1.Vnom, dcb2.Vnom)
            z_dc_base: float = (v_dc_base * v_dc_base / grid.Sbase) if v_dc_base > 0.0 else 1.0
            dc_line_dev: dev.DcLine = dev.DcLine(
                bus_from=dcb1,
                bus_to=dcb2,
                name=dcl.name if dcl.name != "" else dcl.id,
                code=dcl.id,
                r=dcl.r / z_dc_base,
                active=dcl.connected1 and dcl.connected2,
            )
            grid.add_dc_line(obj=dc_line_dev)
        else:
            pass

    dcsw: IidmDcSwitch
    for dcsw in iidm_circuit.dc_switches:
        dcb1_sw: dev.Bus | None = dc_bus_map.get(dcsw.dcNode1, None)
        dcb2_sw: dev.Bus | None = dc_bus_map.get(dcsw.dcNode2, None)
        if dcb1_sw is not None and dcb2_sw is not None and dcb1_sw is not dcb2_sw:
            grid.add_switch(
                obj=dev.Switch(
                    bus_from=dcb1_sw,
                    bus_to=dcb2_sw,
                    name=dcsw.name if dcsw.name != "" else dcsw.id,
                    code=dcsw.id,
                    retained=True,
                    normal_open=dcsw.open,
                    active=not dcsw.open,
                )
            )
        else:
            pass

    # 10b. Detailed VSC and LCC converters
    all_vls_conv: List[IidmVoltageLevel] = list(iidm_circuit.voltage_levels)
    for sub_c in iidm_circuit.substations:
        all_vls_conv.extend(sub_c.voltage_levels)

    vl_c: IidmVoltageLevel
    for vl_c in all_vls_conv:
        dvsc: IidmVoltageSourceConverter
        for dvsc in vl_c.voltage_source_converters:
            bus_ac_v: dev.Bus | None = _resolve_bus(vl_c.id, dvsc.bus1, dvsc.node1, bus_by_id, bus_by_vl_node)
            active_vsc: bool = dvsc.dcConnected1 and (dvsc.bus1 != "" or dvsc.node1 is not None)
            if bus_ac_v is None and dvsc.connectableBus1 != "":
                bus_ac_v = bus_by_id.get(dvsc.connectableBus1, None)
                active_vsc = False
            else:
                pass
            bus_dc1_v: dev.Bus | None = dc_bus_map.get(dvsc.dcNode1, None)
            bus_dc2_v: dev.Bus | None = dc_bus_map.get(dvsc.dcNode2, None) if dvsc.dcNode2 != "" else None
            if bus_ac_v is not None and bus_dc1_v is not None:
                if dvsc.voltageRegulatorOn and dvsc.voltageSetpoint is not None and vl_c.nominalV > 0.0:
                    ctrl1_tpe: ConverterControlType = ConverterControlType.Vm_ac
                    ctrl1_val: float = dvsc.voltageSetpoint / vl_c.nominalV
                else:
                    ctrl1_tpe = ConverterControlType.Qac
                    ctrl1_val = dvsc.reactivePowerSetpoint if dvsc.reactivePowerSetpoint is not None else 0.0

                if dvsc.controlMode == AcDcConverterControlMode.V_DC:
                    ctrl2_tpe: ConverterControlType = ConverterControlType.Vm_dc
                    ctrl2_val: float = (
                        (dvsc.targetVdc / bus_dc1_v.Vnom)
                        if (dvsc.targetVdc is not None and bus_dc1_v.Vnom > 0.0)
                        else 1.0
                    )
                elif dvsc.controlMode == AcDcConverterControlMode.P_PCC_DROOP:
                    ctrl2_tpe = ConverterControlType.Pdc_droop
                    ctrl2_val = dvsc.targetP if dvsc.targetP is not None else 0.0
                else:
                    ctrl2_tpe = ConverterControlType.Pac
                    ctrl2_val = dvsc.targetP if dvsc.targetP is not None else 0.0

                vsc_dev: dev.VSC = dev.VSC(
                    bus_from=bus_dc1_v,
                    bus_to=bus_ac_v,
                    bus_dc_n=bus_dc2_v,
                    name=dvsc.name if dvsc.name != "" else dvsc.id,
                    code=dvsc.id,
                    active=active_vsc,
                    alpha1=dvsc.idleLoss,
                    alpha2=dvsc.switchingLoss,
                    alpha3=dvsc.resistiveLoss,
                    control1=ctrl1_tpe,
                    control1_val=ctrl1_val,
                    control2=ctrl2_tpe,
                    control2_val=ctrl2_val,
                )
                grid.add_vsc(obj=vsc_dev)
            else:
                log.add_warning("Could not resolve VSC terminals", device_class="VSC", device=dvsc.id)

        dlcc: IidmLineCommutatedConverter
        for dlcc in vl_c.line_commutated_converters:
            bus_ac_l: dev.Bus | None = _resolve_bus(vl_c.id, dlcc.bus1, dlcc.node1, bus_by_id, bus_by_vl_node)
            active_lcc: bool = dlcc.dcConnected1 and (dlcc.bus1 != "" or dlcc.node1 is not None)
            if bus_ac_l is None and dlcc.connectableBus1 != "":
                bus_ac_l = bus_by_id.get(dlcc.connectableBus1, None)
                active_lcc = False
            else:
                pass
            bus_dc1_l: dev.Bus | None = dc_bus_map.get(dlcc.dcNode1, None)
            bus_dc2_l: dev.Bus | None = dc_bus_map.get(dlcc.dcNode2, None) if dlcc.dcNode2 != "" else None
            if bus_ac_l is not None and bus_dc1_l is not None:
                if dlcc.controlMode == AcDcConverterControlMode.V_DC:
                    lcc_ctrl: LccControlType = LccControlType.DcVoltage
                    lcc_sp: float = dlcc.targetVdc if dlcc.targetVdc is not None else bus_dc1_l.Vnom
                else:
                    lcc_ctrl = LccControlType.DcPower
                    lcc_sp = dlcc.targetP if dlcc.targetP is not None else 0.0
                lcc_mode: LccOperatingMode = (
                    LccOperatingMode.Inverter
                    if (dlcc.targetP is not None and dlcc.targetP < 0.0)
                    else LccOperatingMode.Rectifier
                )
                lcc_dev: dev.LCC = dev.LCC(
                    bus_from=bus_dc1_l,
                    bus_to=bus_ac_l,
                    bus_dc_n=bus_dc2_l,
                    name=dlcc.name if dlcc.name != "" else dlcc.id,
                    code=dlcc.id,
                    active=active_lcc,
                    operating_mode=lcc_mode,
                    lcc_control=lcc_ctrl,
                    control_setpoint=lcc_sp,
                )
                grid.add_lcc(obj=lcc_dev)
            else:
                log.add_warning("Could not resolve LCC terminals", device_class="LCC", device=dlcc.id)

    # 11. Substation positions
    sp: IidmSubstationPosition
    for sp in iidm_circuit.substation_positions:
        se_pos: dev.Substation | None = se_dict.get(sp.substation_id, None)
        if se_pos is not None:
            se_pos.latitude = sp.lat
            se_pos.longitude = sp.lon
        else:
            pass

    # 12. Slack terminals
    s_ref: IidmTerminalRef
    for s_ref in iidm_circuit.slack_terminals:
        slack_bus: dev.Bus | None = equipment_bus_map.get(s_ref.id, None)
        if slack_bus is None and s_ref.id in branch_endpoints:
            ep_s: Tuple[dev.Bus, dev.Bus] = branch_endpoints[s_ref.id]
            slack_bus = ep_s[1] if s_ref.side == Side.TWO else ep_s[0]
        else:
            pass
        if slack_bus is not None:
            slack_bus.is_slack = True
        else:
            pass

    return grid


def iidm_to_veragrid(file_path: str, logger: Logger | None = None) -> dev.MultiCircuit:
    """
    Parse an XIIDM file and convert it into a VeraGrid MultiCircuit.

    :param file_path: Path to the .iidm / .xiidm / .xiidm.bz2 file.
    :param logger: Optional VeraGrid Logger.
    :return: Populated MultiCircuit.
    """
    log: Logger = Logger() if logger is None else logger
    iidm_circuit: IidmCircuit = parse_xiidm_file(file_path=file_path, logger=log)
    return iidm_circuit_to_veragrid(iidm_circuit=iidm_circuit, logger=log)


class IidmParser:
    """
    Standalone XIIDM file parser (no pypowsybl dependency).
    """

    __slots__ = (
        "file_name",
        "logger",
    )

    def __init__(self, fname: str, logger: Logger | None = None) -> None:
        """
        Initialize the IIDM parser.

        :param fname: Path to the XIIDM file.
        :param logger: Optional VeraGrid Logger.
        """
        self.file_name: str = fname
        self.logger: Logger = Logger() if logger is None else logger

    def parse(self) -> dev.MultiCircuit:
        """
        Parse the XIIDM file into a VeraGrid MultiCircuit.

        :return: Populated MultiCircuit.
        """
        return iidm_to_veragrid(file_path=self.file_name, logger=self.logger)
