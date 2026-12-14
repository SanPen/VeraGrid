# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.branches.elmlnesec import ElmLnesec
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.graphics.intgrf import IntGrf
from VeraGridEngine.IO.dgs.devices.injections.elmvsc import ElmVsc
from VeraGridEngine.IO.dgs.devices.substations.elmterm import ElmTerm
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic
from VeraGridEngine.IO.dgs.devices.types.typasmo import TypAsmo
from VeraGridEngine.IO.dgs.devices.types.typcab import TypCab
from VeraGridEngine.IO.dgs.devices.types.typcabsys import TypCabsys
from VeraGridEngine.IO.dgs.devices.types.typcon import TypCon
from VeraGridEngine.IO.dgs.devices.types.typlne import TypLne
from VeraGridEngine.IO.dgs.devices.types.typsind import TypSind
from VeraGridEngine.IO.dgs.devices.types.typswitch import TypSwitch
from VeraGridEngine.IO.dgs.devices.types.typsym import TypSym
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2
from VeraGridEngine.IO.dgs.devices.types.typtr3 import TypTr3
from VeraGridEngine.IO.dgs.devices.types.typtr4 import TypTr4

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import numpy as np
from typing import Set, Tuple, Dict, List

from VeraGridEngine.enumerations import ConverterControlType

import VeraGridEngine.Devices as dev


from VeraGridEngine.Devices.Branches.wire import Wire
from VeraGridEngine.Devices.types import BRANCH_TYPES, INJECTION_DEVICE_TYPES

from VeraGridEngine.basic_structures import Logger





from VeraGridEngine.IO.dgs.parser.equipment.dgs_conversion_common import GLOBAL_PHASE_INDEX
from VeraGridEngine.IO.dgs.parser.equipment.dgs_conversion_common import PhaseMap, LOCAL_PHASE_INDEX, ref_id, get_cubic_phase_names, get_cubic_phases, resolve_pointer_dict_value, get_parallel_device_count, get_unique_name_mapping, resolve_line_section_owner_id, get_terminal_ids























































from VeraGridEngine.IO.dgs.parser.equipment.dgs_network_conversions import (
    convert_dgs_to_bus,
    convert_dgs_to_sequence_line,
    convert_dgs_to_dc_cable_type,
    convert_dgs_to_wire,
    convert_dgs_to_overhead_line_type_geometrical_parameters,
    convert_dgs_to_overhead_line_type_electrical_parameters,
    convert_dgs_to_transformer_type,
    convert_dgs_to_transformer,
    convert_dgs_to_transformer3w,
    convert_dgs_to_transformer4w,
    convert_dgs_to_line,
)


def add_elmtr2_transformers(dgs_grid: DgsCircuit,
                             grid: dev.MultiCircuit,
                             stacubic_dict: Dict[str, List[int]],
                             typtr2_dict: Dict[str, dev.TransformerType],
                             typtr2_raw_dict: Dict[str, TypTr2],
                             frequency: float,
                             baseMVA: float,
                             logger: Logger,
                             cubics_by_objid: Dict[str, List[StaCubic]],
                             bus_by_term_id: Dict[str, dev.Bus],
                             switch_by_cubic_id: Dict[str, StaSwitch],
                             branch_group_by_id: Dict[str, dev.BranchGroup],
                             phase_map: PhaseMap) -> None:
    """
    Add elmtr2 transformers.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param typtr2_dict: typtr2_dict parameter.
    :param typtr2_raw_dict: typtr2_raw_dict parameter.
    :param frequency: frequency parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :return: Function result.
    """
    for elmtr2 in dgs_grid.elmtr2s:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            parallel_count = get_parallel_device_count(count=int(elmtr2.ntnum))
            for parallel_index in range(parallel_count):
                trafo = convert_dgs_to_transformer(
                    tr2=elmtr2,
                    buses=grid.buses,
                    stacubic_dict=stacubic_dict,
                    templates_dict=typtr2_dict,
                    typtr2_dict=typtr2_raw_dict,
                    freq=frequency,
                    baseMVA=baseMVA,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    switch_by_cubic_id=switch_by_cubic_id,
                    phase_map=phase_map,
                    parallel_index=parallel_index,
                    parallel_count=parallel_count
                )
                fold_id = ref_id(elmtr2.fold_id)
                if fold_id is not None and fold_id != "":
                    branch_group = branch_group_by_id.get(fold_id)
                    if branch_group is not None:
                        trafo.group = branch_group
                grid.add_transformer2w(obj=trafo)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmtr2.loc_name, device_class=elmtr2.element_type,
                value=elmtr2.ID,
            )


def add_elmtr3_transformers(dgs_grid: DgsCircuit,
                             grid: dev.MultiCircuit,
                             stacubic_dict: Dict[str, List[int]],
                             typtr3_dict: Dict[str, TypTr3],
                             baseMVA: float,
                             logger: Logger,
                             cubics_by_objid: Dict[str, List[StaCubic]],
                             bus_by_term_id: Dict[str, dev.Bus],
                             switch_by_cubic_id: Dict[str, StaSwitch],
                             branch_group_by_id: Dict[str, dev.BranchGroup]) -> None:
    """
    Add elmtr3 transformers.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param typtr3_dict: typtr3_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :return: Function result.
    """
    for elmtr3 in dgs_grid.elmtr3s:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            tr3_typ_id: str | None = ref_id(elmtr3.typ_id)
            if tr3_typ_id is None or tr3_typ_id == "":
                logger.add_warning(
                    f"missing typ_id (no TypTr3 reference in DGS)",
                    device=f"{elmtr3.loc_name}' (ID={elmtr3.ID}) ",
                    device_class="Transformer3W",
                )
                continue
            if typtr3_dict.get(tr3_typ_id, None) is None:
                logger.add_warning(
                    f"referenced TypTr3 not found",
                    device=f"{elmtr3.loc_name}' (ID={elmtr3.ID}) ",
                    device_class="Transformer3W",
                    value=str(elmtr3.typ_id)
                )
                continue
            term_ids: List[str] = get_terminal_ids(element_id=elmtr3.ID, cubics_by_objid=cubics_by_objid)
            if len(term_ids) != 3:
                bus_ids: List[int] | None = stacubic_dict.get(ref_id(elmtr3.ID), None)
                if bus_ids is None or len(bus_ids) != 3:
                    logger.add_warning(
                        f"Not connected to exactly 3 terminals",
                        device=f"{elmtr3.loc_name}' (ID={elmtr3.ID}) ",
                        device_class="Transformer3W",
                    )
                    continue
            parallel_count = get_parallel_device_count(count=int(elmtr3.nt3nm))
            for parallel_index in range(parallel_count):
                trafo3w: dev.Transformer3W = convert_dgs_to_transformer3w(
                    tr3=elmtr3,
                    buses=grid.buses,
                    stacubic_dict=stacubic_dict,
                    templates_dict=typtr3_dict,
                    baseMVA=baseMVA,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    switch_by_cubic_id=switch_by_cubic_id,
                    parallel_index=parallel_index,
                    parallel_count=parallel_count
                )
                grid.add_bus(obj=trafo3w.bus0)
                fold_id = ref_id(elmtr3.fold_id)
                if fold_id is not None and fold_id != "":
                    branch_group = branch_group_by_id.get(fold_id)
                    if branch_group is not None:
                        trafo3w.winding1.group = branch_group
                        trafo3w.winding2.group = branch_group
                        trafo3w.winding3.group = branch_group
                grid.add_transformer3w(obj=trafo3w)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmtr3.loc_name, device_class=elmtr3.element_type,
                value=elmtr3.ID,
            )


def add_elmtr4_transformers(dgs_grid: DgsCircuit,
                             grid: dev.MultiCircuit,
                             stacubic_dict: Dict[str, List[int]],
                             typtr4_dict: Dict[str, TypTr4],
                             baseMVA: float,
                             logger: Logger,
                             cubics_by_objid: Dict[str, List[StaCubic]],
                             bus_by_term_id: Dict[str, dev.Bus],
                             switch_by_cubic_id: Dict[str, StaSwitch],
                             branch_group_by_id: Dict[str, dev.BranchGroup]) -> None:
    """
    Add elmtr3 transformers.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param typtr3_dict: typtr3_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :return: Function result.
    """
    for elmtr4 in dgs_grid.elmtr4s:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            tr4_typ_id: str | None = ref_id(elmtr4.typ_id)
            if tr4_typ_id is None or tr4_typ_id == "":
                logger.add_warning(
                    f"missing typ_id (no TypTr4 reference in DGS)",
                    device=f"{elmtr4.loc_name}' (ID={elmtr4.ID}) ",
                    device_class="Transformer4W",
                )
                continue
            if typtr4_dict.get(tr4_typ_id, None) is None:
                logger.add_warning(
                    f"referenced TypTr4 not found",
                    device=f"{elmtr4.loc_name}' (ID={elmtr4.ID}) ",
                    device_class="Transformer4W",
                    value=str(elmtr4.typ_id)
                )
                continue
            term_ids: List[str] = get_terminal_ids(element_id=elmtr4.ID, cubics_by_objid=cubics_by_objid)
            if len(term_ids) != 4:
                bus_ids: List[int] | None = stacubic_dict.get(ref_id(elmtr4.ID), None)
                if bus_ids is None or len(bus_ids) != 4:
                    logger.add_warning(
                        f"Not connected to exactly 4 terminals",
                        device=f"{elmtr4.loc_name}' (ID={elmtr4.ID}) ",
                        device_class="Transformer4W",
                    )
                    continue
            parallel_count = get_parallel_device_count(count=int(elmtr4.nt4nm))
            for parallel_index in range(parallel_count):
                trafo4w: dev.TransformerNW = convert_dgs_to_transformer4w(
                    tr4=elmtr4,
                    buses=grid.buses,
                    stacubic_dict=stacubic_dict,
                    templates_dict=typtr4_dict,
                    baseMVA=baseMVA,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    switch_by_cubic_id=switch_by_cubic_id,
                    parallel_index=parallel_index,
                    parallel_count=parallel_count
                )
                grid.add_bus(obj=trafo4w.bus0)
                fold_id = ref_id(elmtr4.fold_id)
                if fold_id is not None and fold_id != "":
                    branch_group = branch_group_by_id.get(fold_id)
                    if branch_group is not None:
                        for winding in trafo4w.windings:
                            winding.group = branch_group
                grid.add_transformer_nw(obj=trafo4w)
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmtr4.loc_name, device_class=elmtr4.element_type,
                value=elmtr4.ID,
            )


def build_stacubic_mappings(stacubics: List[StaCubic]) -> Tuple[Dict[str, List[int]], Dict[str, List[StaCubic]]]:
    """
    Build stacubic mappings.

    :param stacubics: stacubics parameter.
    :return: Function result.
    """
    stacubic_dict: Dict[str, List[int]] = dict()
    cubics_by_objid: Dict[str, List[StaCubic]] = dict()
    for cb in stacubics:
        if cb.obj_id is not None:
            obj_id = ref_id(cb.obj_id)
            if obj_id is not None:
                lst_bus = stacubic_dict.get(obj_id, None)
                if lst_bus is None:
                    stacubic_dict[obj_id] = [cb.obj_bus]
                else:
                    lst_bus.append(cb.obj_bus)

                lst_cubic = cubics_by_objid.get(obj_id, None)
                if lst_cubic is None:
                    cubics_by_objid[obj_id] = [cb]
                else:
                    lst_cubic.append(cb)

                if cb.obj_id != obj_id:
                    lst_bus_raw = stacubic_dict.get(cb.obj_id, None)
                    if lst_bus_raw is None:
                        stacubic_dict[cb.obj_id] = [cb.obj_bus]
                    else:
                        lst_bus_raw.append(cb.obj_bus)

                    lst_cubic_raw = cubics_by_objid.get(cb.obj_id, None)
                    if lst_cubic_raw is None:
                        cubics_by_objid[cb.obj_id] = [cb]
                    else:
                        lst_cubic_raw.append(cb)
                else:
                    pass
            else:
                pass
        else:
            pass
    return stacubic_dict, cubics_by_objid


def build_phase_map(stacubics: List[StaCubic], logger: Logger) -> PhaseMap:
    """
    Resolve every terminal conductor to a global N/A/B/C phase.

    Absolute phase names (A, B, C and N) are used as known starting points.
    Local names such as SP, DP1 and DP2 are propagated through every element
    that has two or more cubicles. Repeating the propagation allows phases to
    travel through any number of downstream lines and transformers.

    :param stacubics: All PowerFactory cubicles in the DGS file.
    :param logger: VeraGrid logger.
    :return: Mapping ``(terminal ID, local conductor index) -> N/A/B/C index``.
    """
    phase_map: PhaseMap = {}
    cubics_by_element: Dict[str, List[Tuple[StaCubic, str, Set[int]]]] = {}

    for cubic in stacubics:
        terminal_id = ref_id(cubic.fold_id)
        element_id = ref_id(cubic.obj_id)
        if terminal_id is None or element_id is None:
            continue

        phase_names = get_cubic_phase_names(cubic)
        active_indices = {LOCAL_PHASE_INDEX[name] for name in phase_names}
        cubics_by_element.setdefault(element_id, []).append((cubic, terminal_id, active_indices))

        # A, B, C and N are already global phase names. Local names are
        # deliberately left unresolved until they can be propagated.
        for phase_name in phase_names:
            global_phase = GLOBAL_PHASE_INDEX.get(phase_name)
            if global_phase is None:
                continue

            node = (terminal_id, LOCAL_PHASE_INDEX[phase_name])
            previous_phase = phase_map.get(node)
            if previous_phase is not None and previous_phase != global_phase:
                raise ValueError(
                    f"Conflicting phases for terminal conductor {node}: "
                    f"{previous_phase} and {global_phase}"
                )

            phase_map[node] = global_phase

    changed = True
    while changed:
        changed = False

        for element_id, cubicle_sides in cubics_by_element.items():
            if len(cubicle_sides) < 2:
                continue

            for attribute, slot in (("it2p1", 0), ("it2p2", 1), ("it2p3", 2)):
                connected_nodes: List[Tuple[str, int]] = []

                for cubic, terminal_id, active_indices in cubicle_sides:
                    local_index = int((cubic.it2p1, cubic.it2p2, cubic.it2p3)[slot])
                    if local_index in active_indices:
                        connected_nodes.append((terminal_id, local_index))

                known_phases = {
                    phase_map[node]
                    for node in connected_nodes
                    if node in phase_map
                }

                if len(known_phases) > 1:
                    raise ValueError(
                        f"Conflicting phase mapping in element {element_id} "
                        f"for {attribute}: {sorted(known_phases)}"
                    )

                if len(known_phases) == 0:
                    continue

                resolved_phase = next(iter(known_phases))
                for node in connected_nodes:
                    if node not in phase_map:
                        phase_map[node] = resolved_phase
                        changed = True

    unresolved_nodes: Set[Tuple[str, int]] = set()
    for cubicle_sides in cubics_by_element.values():
        for _, terminal_id, active_indices in cubicle_sides:
            for local_index in active_indices:
                node = (terminal_id, local_index)
                if node not in phase_map:
                    unresolved_nodes.add(node)

    for terminal_id, local_index in sorted(unresolved_nodes):
        logger.add_warning(
            "Could not resolve the global phase of terminal conductor.",
            device=f"ElmTerm ID={terminal_id}",
            device_class="StaCubic",
            value=local_index,
        )

    return phase_map


def build_graphics_positions(intgrfs: List[IntGrf]) -> Dict[str, Tuple[float, float]]:
    """
    Build object positions from DGS graphical records.

    :param intgrfs: DGS graphical objects.
    :return: Position indexed by referenced DGS object identifier.
    """
    pos_by_objid: Dict[str, Tuple[float, float]] = dict()
    for graphic in intgrfs:
        pos_by_objid[graphic.pDataObj] = (
            float(graphic.rCenterX),
            float(graphic.rCenterY),
        )
    return pos_by_objid


def add_elmzone_zones(dgs_grid: DgsCircuit, grid: dev.MultiCircuit) -> Dict[str, dev.Zone]:
    """
    Add elmzone zones.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :return: Function result.
    """
    zone_by_id: Dict[str, dev.Zone] = dict()
    for elmzone in dgs_grid.elmzones:
        zid = ref_id(elmzone.ID)
        zone_name: str = elmzone.loc_name if elmzone.loc_name != "" else f"Zone_{zid}"
        zone = dev.Zone(name=zone_name, idtag=zid, code="", latitude=0.0, longitude=0.0, area=None)
        grid.add_zone(zone)
        if zid is not None:
            zone_by_id[zid] = zone
    return zone_by_id


def add_elmarea_areas(dgs_grid: DgsCircuit, grid: dev.MultiCircuit) -> Dict[str, dev.Area]:
    """
    Add elmarea areas.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :return: Function result.
    """
    area_by_id: Dict[str, dev.Area] = dict()
    for elmarea in dgs_grid.elmareas:
        aid = ref_id(elmarea.ID)
        area_name: str = elmarea.loc_name if elmarea.loc_name != "" else f"Area_{aid}"
        area = dev.Area(name=area_name, idtag=aid, code="", latitude=0.0, longitude=0.0)
        grid.add_area(area)
        if aid is not None:
            area_by_id[aid] = area
    return area_by_id


def add_elmbranch_groups(dgs_grid: DgsCircuit, grid: dev.MultiCircuit) -> Dict[str, dev.BranchGroup]:
    """
    Add elmbranch groups.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :return: Function result.
    """
    branch_group_by_id: Dict[str, dev.BranchGroup] = dict()
    for elmbranch in dgs_grid.elmbranches:
        bid = ref_id(elmbranch.ID)
        name: str = elmbranch.loc_name if elmbranch.loc_name != "" else f"BranchGroup_{bid}"
        branch_group = dev.BranchGroup(name=name, code="", idtag=bid)
        grid.add_branch_group(obj=branch_group)
        if bid is not None and bid != "":
            branch_group_by_id[bid] = branch_group
    return branch_group_by_id


def add_dgs_terminal_buses(dgs_grid: DgsCircuit,
                           grid: dev.MultiCircuit,
                           pos_by_objid: Dict[str, Tuple[float, float]]) -> Dict[str, dev.Bus]:
    """
    Add buses only after every source terminal FID is proven unambiguous.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param pos_by_objid: pos_by_objid parameter.
    :return: Added buses indexed by their exact normalized ``ElmTerm`` FID.
    :raises ValueError: If any terminal FID is empty or duplicated.
    """
    # Validate the complete source identity envelope before constructing or
    # adding a bus. This prevents a late invalid row from leaving a partially
    # mutated circuit and prevents duplicate FIDs from merging distinct nodes.
    terminal_ids: List[str] = list("" for elmterm in dgs_grid.elmterms)
    known_terminal_ids: Set[str] = set()
    terminal_index: int
    elmterm: ElmTerm
    for terminal_index, elmterm in enumerate(dgs_grid.elmterms):
        terminal_id: str | None = ref_id(elmterm.ID)
        if terminal_id is None or terminal_id == "":
            raise ValueError("ElmTerm FID must not be empty")
        else:
            if terminal_id in known_terminal_ids:
                raise ValueError(f"Duplicate ElmTerm FID: {terminal_id}")
            else:
                known_terminal_ids.add(terminal_id)
                terminal_ids[terminal_index] = terminal_id

    # The validated one-to-one source mapping can now be committed to the
    # circuit without last-write-wins identity loss.
    bus_by_term_id: Dict[str, dev.Bus] = dict()
    for terminal_index, elmterm in enumerate(dgs_grid.elmterms):
        bus: dev.Bus = convert_dgs_to_bus(
            elmterm=elmterm,
            pos_by_objid=pos_by_objid,
        )
        grid.add_bus(obj=bus)
        bus_by_term_id[terminal_ids[terminal_index]] = bus
    return bus_by_term_id


def assign_elmterm_zone_references(dgs_grid: DgsCircuit,
                                    bus_by_term_id: Dict[str, dev.Bus],
                                    zone_by_id: Dict[str, dev.Zone]) -> None:
    """
    Assign elmterm zone references.

    :param dgs_grid: dgs_grid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param zone_by_id: zone_by_id parameter.
    :return: Function result.
    """
    for elmterm in dgs_grid.elmterms:
        tid = ref_id(elmterm.ID)
        zid = ref_id(elmterm.cpZone)
        if tid is not None and zid is not None and zid != "":
            bus = bus_by_term_id.get(tid, None)
            zone = zone_by_id.get(zid, None)
            if bus is not None:
                bus.zone = zone


def assign_elmterm_area_references(dgs_grid: DgsCircuit,
                                    bus_by_term_id: Dict[str, dev.Bus],
                                    area_by_id: Dict[str, dev.Area]) -> None:
    """
    Assign elmterm area references.

    :param dgs_grid: dgs_grid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param area_by_id: area_by_id parameter.
    :return: Function result.
    """
    for elmterm in dgs_grid.elmterms:
        tid = ref_id(elmterm.ID)
        aid = ref_id(elmterm.cpArea)
        if tid is not None and aid is not None and aid != "":
            bus = bus_by_term_id.get(tid, None)
            area = area_by_id.get(aid, None)
            if bus is not None:
                bus.area = area


def build_typsym_dict(dgs_grid: DgsCircuit) -> Dict[str, TypSym]:
    """
    Build typsym dict.

    :param dgs_grid: dgs_grid parameter.
    :return: Function result.
    """
    typsym_dict: Dict[str, TypSym] = dict()
    for typsym in dgs_grid.typsyms:
        typsym_dict[typsym.ID] = typsym
        tid = ref_id(typsym.ID)
        if tid is not None:
            typsym_dict[tid] = typsym
    return typsym_dict


def build_typasmo_dict(dgs_grid: DgsCircuit) -> Dict[str, TypAsmo]:
    """
    Build typasmo dict.

    :param dgs_grid: dgs_grid parameter.
    :return: Function result.
    """
    typasmo_dict: Dict[str, TypAsmo] = dict()
    for typasmo in dgs_grid.typasmos:
        typasmo_dict[typasmo.ID] = typasmo
        tid = ref_id(typasmo.ID)
        if tid is not None:
            typasmo_dict[tid] = typasmo
    return typasmo_dict


def build_typswitch_dict(dgs_grid: DgsCircuit) -> Dict[str, TypSwitch]:
    """
    Build typswitch dict.

    :param dgs_grid: dgs_grid parameter.
    :return: Function result.
    """
    typ_switch_dict: Dict[str, TypSwitch] = dict()
    for typ_switch in dgs_grid.typswitches:
        typ_switch_dict[typ_switch.ID] = typ_switch
        tid = ref_id(typ_switch.ID)
        if tid is not None:
            typ_switch_dict[tid] = typ_switch
    return typ_switch_dict


def build_typlne_templates(
        dgs_grid: DgsCircuit,
        grid: dev.MultiCircuit,
        logger: Logger,
) -> Tuple[Dict[str, dev.SequenceLineType], Dict[str, dev.UndergroundLineType], Dict[str, TypLne]]:
    """
    Build typlne templates.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param logger: Import logger receiving incomplete DC cable warnings.
    :return: AC templates, complete DC cable templates, and parsed source types.
    """
    typlne_dict: Dict[str, dev.SequenceLineType] = dict()
    dc_cable_type_dict: Dict[str, dev.UndergroundLineType] = dict()
    source_line_type_dict: Dict[str, TypLne] = dict()
    for typlne in dgs_grid.typlnes:
        source_line_type_dict[typlne.ID] = typlne
        source_type_id: str | None = ref_id(typlne.ID)
        if source_type_id is not None:
            source_line_type_dict[source_type_id] = typlne
        else:
            pass
        if int(typlne.systp) == 1:
            dc_cable_type: dev.UndergroundLineType | None = convert_dgs_to_dc_cable_type(
                typlne=typlne,
                logger=logger,
            )
            if dc_cable_type is not None:
                grid.add_underground_line(obj=dc_cable_type)
                dc_cable_type_dict[typlne.ID] = dc_cable_type
                normalized_type_id: str | None = ref_id(typlne.ID)
                if normalized_type_id is not None:
                    dc_cable_type_dict[normalized_type_id] = dc_cable_type
                else:
                    pass
            else:
                pass
        else:
            seq_lne: dev.SequenceLineType = convert_dgs_to_sequence_line(typlne=typlne)
            grid.add_sequence_line(obj=seq_lne)
            typlne_dict[typlne.ID] = seq_lne
            normalized_type_id = ref_id(typlne.ID)
            if normalized_type_id is not None:
                typlne_dict[normalized_type_id] = seq_lne
            else:
                pass
    return typlne_dict, dc_cable_type_dict, source_line_type_dict


def build_typcab_catalogue(dgs_grid: DgsCircuit,
                            grid: dev.MultiCircuit,
                            logger: Logger) -> Dict[str, dev.UndergroundCableType]:
    """Build physical underground-cable catalogue entries from ``TypCab`` rows.

    :param dgs_grid: Parsed PowerFactory DGS model.
    :param grid: Destination VeraGrid circuit.
    :param logger: Import logger receiving unsupported or unknown layer warnings.
    :return: Cable constructions indexed by raw and normalized DGS pointers.
    """
    cable_type_dict: Dict[str, dev.UndergroundCableType] = dict()
    source_cable: TypCab
    for source_cable in dgs_grid.typcabs:
        # Material-dependent cable properties must be known before calculating a model.
        incomplete: bool = (source_cable.rpha is None or source_cable.diaCab is None
                            or len(source_cable.crho) < 2 or len(source_cable.cepsr) < 2
                            or len(source_cable.ctand) < 2 or len(source_cable.thIns) < 1
                            or len(source_cable.Cf) < 2 or len(source_cable.my) < 2
                            or any(value is None for value in source_cable.crho[:2])
                            or any(value is None for value in source_cable.cepsr[:2])
                            or any(value is None for value in source_cable.ctand[:2]))
        if incomplete:
            logger.add_warning(
                msg='Cable material-dependent properties are unavailable; cable type skipped',
                device=source_cable.loc_name,
                device_class='TypCab',
            )
        else:
            # PF retains material properties and thicknesses for disabled layers.
            # Only the explicit existence flags establish that armour is active.
            has_armour: bool = (
                    source_cable.has_arm not in (None, 0)
                    or source_cable.cHasEl_2 not in (None, 0)
            )
            if has_armour:
                logger.add_warning(
                    msg='Active cable armour is not modelled; only core and sheath are imported; cable results are an approximation',
                    device=source_cable.loc_name,
                    device_class='TypCab',
                    device_property='has_arm / cHasEl:2',
                )
            elif source_cable.has_arm is None and source_cable.cHasEl_2 is None:
                logger.add_warning(
                    msg='Cable armour flags are missing; importing core and sheath without verifying armour absence',
                    device=source_cable.loc_name,
                    device_class='TypCab',
                    device_property='has_arm / cHasEl:2',
                )
            else:
                pass
            cable_type: dev.UndergroundCableType = dev.UndergroundCableType(
                name=source_cable.loc_name,
                idtag=ref_id(source_cable.ID),
                nominal_voltage=source_cable.uline,
                core_dc_resistance=source_cable.rpha,
                core_diameter=source_cable.diaCon,
                core_internal_diameter=source_cable.diaTube,
                cable_diameter=source_cable.diaCab,
                sheath_thickness=source_cable.thSht,
                main_insulation_thickness=source_cable.thIns[0],
                core_resistivity=source_cable.crho[0],
                sheath_resistivity=source_cable.crho[1],
                core_filling_factor=source_cable.Cf[0],
                sheath_filling_factor=source_cable.Cf[1],
                main_insulation_permittivity=source_cable.cepsr[0],
                outer_insulation_permittivity=source_cable.cepsr[1],
                main_insulation_loss_tangent=source_cable.ctand[0],
                outer_insulation_loss_tangent=source_cable.ctand[1],
                core_relative_permeability=source_cable.my[0],
                sheath_relative_permeability=source_cable.my[1],
                skin_effect_factor=source_cable.ks,
                proximity_effect_factor=source_cable.kp,
            )
            grid.add_underground_cable(obj=cable_type)

            # DGS references may use either the complete FID or its pointer token.
            cable_type_dict[source_cable.ID] = cable_type
            normalized_id: str | None = ref_id(source_cable.ID)
            if normalized_id is not None:
                cable_type_dict[normalized_id] = cable_type
            else:
                pass
    return cable_type_dict


def _get_typcabsys_earth_resistivity(source_system: TypCabsys) -> float:
    """Resolve earth resistivity from the two equivalent PowerFactory fields.

    :param source_system: Parsed PowerFactory cable-system type.
    :return: Earth resistivity in ohm metres.
    """
    if source_system.rhoEarth > 0.0:
        earth_resistivity: float = float(source_system.rhoEarth)
    elif source_system.cGearth > 0.0:
        # PowerFactory stores conductivity in micro-siemens per centimetre.
        earth_resistivity = 10000.0 / float(source_system.cGearth)
    else:
        earth_resistivity = 100.0
    return earth_resistivity


def build_typcabsys_templates(
        dgs_grid: DgsCircuit,
        grid: dev.MultiCircuit,
        cable_type_dict: Dict[str, dev.UndergroundCableType],
        logger: Logger,
) -> Dict[str, dev.UndergroundLineType]:
    """Build physical underground-line templates from ``TypCabsys`` rows.

    :param dgs_grid: Parsed PowerFactory DGS model.
    :param grid: Destination VeraGrid circuit.
    :param cable_type_dict: Imported physical cables indexed by DGS pointer.
    :param logger: Import logger receiving unsupported or incomplete data.
    :return: Cable systems indexed by raw and normalized DGS pointers.
    """
    cable_system_dict: Dict[str, dev.UndergroundLineType] = dict()
    source_system: TypCabsys
    for source_system in dgs_grid.typcabsys:
        is_supported: bool = int(source_system.systp) == 0 and source_system.iopt_bur == 'gnd'
        if is_supported:
            referenced_cables: List[dev.UndergroundCableType | None] = list()
            cable_pointer: str | None
            for cable_pointer in source_system.pcab_c:
                referenced_cable: dev.UndergroundCableType | None = resolve_pointer_dict_value(
                    key=cable_pointer,
                    mapping=cable_type_dict,
                )
                referenced_cables.append(referenced_cable)

            first_cable: dev.UndergroundCableType | None = (
                referenced_cables[0] if len(referenced_cables) > 0 else None
            )
            if first_cable is not None:
                rated_current_ka: float = (
                    float(source_system.dInom[0]) if len(source_system.dInom) > 0 else 0.0
                )
                cable_system: dev.UndergroundLineType = dev.UndergroundLineType(
                    name=source_system.loc_name,
                    idtag=ref_id(source_system.ID),
                    Imax=rated_current_ka,
                    Vnom=first_cable.nominal_voltage,
                    freq=source_system.frnom,
                    earth_resistivity=_get_typcabsys_earth_resistivity(source_system=source_system),
                )

                # Each xy_c row stores all X coordinates followed by all burial
                # depths for one circuit. Only nphas positions are meaningful.
                circuit_index: int
                phase_offset: int = 0
                complete_composition: bool = True
                for circuit_index in range(len(source_system.xy_c)):
                    phase_count: int = (
                        int(source_system.nphas[circuit_index])
                        if circuit_index < len(source_system.nphas)
                        else int(source_system.cnphas)
                    )
                    cable_for_circuit: dev.UndergroundCableType | None = (
                        referenced_cables[circuit_index]
                        if circuit_index < len(referenced_cables)
                        else None
                    )
                    coordinate_row: List[float] = source_system.xy_c[circuit_index]
                    coordinate_axis_width: int = int(source_system.cnphas)
                    if (
                            cable_for_circuit is not None
                            and len(coordinate_row) >= coordinate_axis_width + phase_count
                    ):
                        local_phase: int
                        for local_phase in range(phase_count):
                            cable_system.add_cable_relationship(
                                cable=cable_for_circuit,
                                xpos=float(coordinate_row[local_phase]),
                                ypos=float(coordinate_row[coordinate_axis_width + local_phase]),
                                phase=phase_offset + local_phase + 1,
                            )
                    else:
                        complete_composition = False
                    phase_offset += phase_count

                if complete_composition and cable_system.compute(logger=logger):
                    grid.add_underground_line(obj=cable_system)
                    cable_system_dict[source_system.ID] = cable_system
                    normalized_id: str | None = ref_id(source_system.ID)
                    if normalized_id is not None:
                        cable_system_dict[normalized_id] = cable_system
                    else:
                        pass
                else:
                    logger.add_warning(
                        msg='Underground cable system could not be calculated',
                        device=source_system.loc_name,
                        device_class='TypCabsys',
                    )
            else:
                logger.add_warning(
                    msg='Underground cable construction not found',
                    device=source_system.loc_name,
                    device_class='TypCabsys',
                )
        else:
            logger.add_warning(
                msg='Only AC cable systems laid directly in ground are supported',
                device=source_system.loc_name,
                device_class='TypCabsys',
            )
    return cable_system_dict


def build_typcon_catalogues(dgs_grid: DgsCircuit,
                             grid: dev.MultiCircuit) -> Tuple[Dict[str, TypCon], Dict[str, Wire]]:
    """
    Build typcon catalogues.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :return: Function result.
    """
    typcon_raw_dict: Dict[str, TypCon] = dict()
    wire_type_dict: Dict[str, Wire] = dict()
    for typcon in dgs_grid.typcons:
        cid = ref_id(typcon.ID)
        if cid is not None:
            typcon_raw_dict[cid] = typcon
            typcon_raw_dict[typcon.ID] = typcon
            wire = convert_dgs_to_wire(typcon=typcon)
            wire_type_dict[cid] = wire
            wire_type_dict[typcon.ID] = wire
            grid.wire_types.append(wire)
        else:
            pass
    return typcon_raw_dict, wire_type_dict


def add_typtow_templates(dgs_grid: DgsCircuit,
                          grid: dev.MultiCircuit,
                          typcon_raw_dict: Dict[str, TypCon],
                          wire_type_dict: Dict[str, Wire],
                          typlne_dict: Dict[str, dev.SequenceLineType],
                          cubics_by_objid: Dict[str, List[StaCubic]],
                          phase_map: PhaseMap,
                          frequency: float,
                          logger: Logger) -> Dict[str, dev.OverheadLineType]:
    """
    Add typtow templates.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param typcon_raw_dict: typcon_raw_dict parameter.
    :param wire_type_dict: wire_type_dict parameter.
    :param typlne_dict: typlne_dict parameter.
    :param cubics_by_objid: Cubicles grouped by connected element.
    :param phase_map: Resolved terminal-conductor phase map.
    :param frequency: frequency parameter.
    :param logger: logger parameter.
    :return: Function result.
    """
    overhead_line_type_dict: Dict[str, dev.OverheadLineType] = dict()
    for typtow in dgs_grid.typtows:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            tow_id = ref_id(typtow.ID)
            if tow_id is not None:
                if typtow.i_mode == 0:
                    phase_counts = [
                        max(0, min(int(typtow.nphas[index]), 3))
                        if index < len(typtow.nphas)
                        else 3
                        for index in range(len(typtow.pcond_c))
                    ]
                    expected_conductors = sum(phase_counts)
                    phase_order_by_line_id: Dict[str, Tuple[int, ...]] = dict()

                    # TypTow describes the physical circuits, while the line
                    # cubicles identify their electrical N/A/B/C conductors.
                    for line in dgs_grid.elmlnes:
                        if ref_id(line.typ_id) != tow_id:
                            continue

                        line_phase_orders: Set[Tuple[int, ...]] = set()
                        for cubic in cubics_by_objid.get(ref_id(line.ID), []):
                            phases = tuple(get_cubic_phases(cubic=cubic, phase_map=phase_map))
                            if len(phases) == expected_conductors:
                                line_phase_orders.add(phases)

                        if len(line_phase_orders) == 1:
                            line_phase_order = next(iter(line_phase_orders))
                            phase_order_by_line_id[line.ID] = line_phase_order
                            line_id = ref_id(line.ID)
                            if line_id is not None:
                                phase_order_by_line_id[line_id] = line_phase_order
                        elif len(line_phase_orders) > 1:
                            logger.add_warning(
                                "Line cubicles have different phase layouts; keeping the shared tower template.",
                                device=line.loc_name,
                                device_class="ElmLne",
                                value=sorted(line_phase_orders),
                            )

                    phase_orders = set(phase_order_by_line_id.values())

                    phase_order: List[int] | None = None
                    if len(phase_orders) == 1:
                        phase_order = list(next(iter(phase_orders)))
                    elif len(phase_orders) > 1:
                        ohl_types_by_phase_order: Dict[Tuple[int, ...], dev.OverheadLineType] = dict()
                        phase_labels = ("N", "A", "B", "C")
                        for resolved_phase_order in sorted(phase_orders):
                            ohl_type = convert_dgs_to_overhead_line_type_geometrical_parameters(
                                typtow=typtow,
                                typcon_by_id=typcon_raw_dict,
                                wire_by_id=wire_type_dict,
                                default_frequency_hz=frequency,
                                phase_order=list(resolved_phase_order),
                            )
                            phase_suffix = "".join(phase_labels[phase] for phase in resolved_phase_order)
                            ohl_type.name = f"{ohl_type.name}_{phase_suffix}"
                            ohl_type.idtag = f"{tow_id}_{phase_suffix}"
                            ohl_types_by_phase_order[resolved_phase_order] = ohl_type
                            grid.overhead_line_types.append(ohl_type)

                        default_phase_order = sorted(phase_orders)[0]
                        overhead_line_type_dict[tow_id] = ohl_types_by_phase_order[default_phase_order]
                        overhead_line_type_dict[typtow.ID] = ohl_types_by_phase_order[default_phase_order]
                        for line_id, resolved_phase_order in phase_order_by_line_id.items():
                            overhead_line_type_dict[line_id] = ohl_types_by_phase_order[resolved_phase_order]
                        continue
                    elif phase_counts == [3, 1]:
                        phase_order = [1, 2, 3, 0]

                    ohl_type = convert_dgs_to_overhead_line_type_geometrical_parameters(
                        typtow=typtow,
                        typcon_by_id=typcon_raw_dict,
                        wire_by_id=wire_type_dict,
                        default_frequency_hz=frequency,
                        phase_order=phase_order,
                    )
                    overhead_line_type_dict[tow_id] = ohl_type
                    overhead_line_type_dict[typtow.ID] = ohl_type
                    grid.overhead_line_types.append(ohl_type)
                elif typtow.i_mode == 1:
                    ohl_type = convert_dgs_to_overhead_line_type_electrical_parameters(
                        typtow=typtow,
                        typcon_by_id=typcon_raw_dict,
                        wire_by_id=wire_type_dict,
                        default_frequency_hz=frequency,
                    )
                    typlne_dict[tow_id] = ohl_type
                    typlne_dict[typtow.ID] = ohl_type
                    grid.sequence_line_types.append(ohl_type)
                else:
                    logger.add_warning("TypTow i_mode not recognized",
                                       device_class="TypTow",
                                       device_property="i_mode",
                                       value=typtow.i_mode)
            else:
                pass
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=typtow.loc_name, device_class=typtow.element_type,
                value=typtow.ID,
            )
    return overhead_line_type_dict


def build_typtr2_templates(dgs_grid: DgsCircuit,
                            grid: dev.MultiCircuit) -> Tuple[Dict[str, dev.TransformerType], Dict[str, TypTr2]]:
    """
    Build typtr2 templates.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :return: Function result.
    """
    typtr2_dict: Dict[str, dev.TransformerType] = dict()
    typtr2_raw_dict: Dict[str, TypTr2] = dict()
    for typtr2 in dgs_grid.typtr2s:
        transformer_type = convert_dgs_to_transformer_type(typtr2=typtr2)
        grid.add_transformer_type(obj=transformer_type)
        typtr2_dict[typtr2.ID] = transformer_type
        typtr2_raw_dict[typtr2.ID] = typtr2
        tid = ref_id(typtr2.ID)
        if tid is not None:
            typtr2_dict[tid] = transformer_type
            typtr2_raw_dict[tid] = typtr2
        else:
            pass
    return typtr2_dict, typtr2_raw_dict


def build_typtr3_dict(dgs_grid: DgsCircuit) -> Dict[str, TypTr3]:
    """
    Build typtr3 dict.

    :param dgs_grid: dgs_grid parameter.
    :return: Function result.
    """
    typtr3_dict: Dict[str, TypTr3] = dict()
    for typtr3 in dgs_grid.typtr3s:
        typtr3_dict[typtr3.ID] = typtr3
        tid = ref_id(typtr3.ID)
        if tid is not None:
            typtr3_dict[tid] = typtr3
        else:
            pass
    return typtr3_dict


def build_typtr4_dict(dgs_grid: DgsCircuit) -> Dict[str, TypTr4]:
    """
    Build typtr4 dict.

    :param dgs_grid: dgs_grid parameter.
    :return: Function result.
    """
    typtr4_dict: Dict[str, TypTr4] = dict()
    for typtr4 in dgs_grid.typtr4s:
        typtr4_dict[typtr4.ID] = typtr4
        tid = ref_id(typtr4.ID)
        if tid is not None:
            typtr4_dict[tid] = typtr4
        else:
            pass
    return typtr4_dict


def build_typsind_dict(dgs_grid: DgsCircuit) -> Dict[str, TypSind]:
    """
    Build typsind dict.

    :param dgs_grid: dgs_grid parameter.
    :return: Function result.
    """
    typsind_raw_dict: Dict[str, TypSind] = dict()
    for typsind in dgs_grid.typsinds:
        typsind_raw_dict[typsind.ID] = typsind
        tid = ref_id(typsind.ID)
        if tid is not None:
            typsind_raw_dict[tid] = typsind
        else:
            pass
    return typsind_raw_dict


def build_line_section_type_maps(dgs_grid: DgsCircuit,
                                  logger: Logger) -> Tuple[Dict[str, str], Dict[str, List[ElmLnesec]]]:
    """
    Build line section type maps.

    :param dgs_grid: dgs_grid parameter.
    :param logger: logger parameter.
    :return: Function result.
    """
    line_type_by_line_id: Dict[str, str] = dict()
    line_sections_by_line_id: Dict[str, List[ElmLnesec]] = dict()

    line_ids: Set[str] = set()
    for elmlne in dgs_grid.elmlnes:
        if elmlne.ID != "":
            line_ids.add(elmlne.ID)
            rid = ref_id(elmlne.ID)
            if rid is not None and rid != "":
                line_ids.add(rid)
            else:
                pass

    folder_parent: Dict[str, str] = dict()
    for folder in dgs_grid.intfolders:
        if folder.ID != "":
            folder_parent[folder.ID] = folder.fold_id
            fid = ref_id(folder.ID)
            if fid is not None and fid != "":
                folder_parent[fid] = folder.fold_id
            else:
                pass
        else:
            pass

    line_id_by_loc_name: Dict[str, str] = get_unique_name_mapping(
        lines=dgs_grid.elmlnes,
        use_characteristic_name=False
    )
    line_id_by_chr_name: Dict[str, str] = get_unique_name_mapping(
        lines=dgs_grid.elmlnes,
        use_characteristic_name=True
    )

    for sec in dgs_grid.elmlnesecs:
        if sec.typ_id != "":
            owner_line_id = resolve_line_section_owner_id(
                section=sec,
                line_ids=line_ids,
                folder_parent=folder_parent,
                line_id_by_loc_name=line_id_by_loc_name,
                line_id_by_chr_name=line_id_by_chr_name
            )
            if owner_line_id != "":
                typ_id = ref_id(sec.typ_id) or sec.typ_id
                line_type_by_line_id[owner_line_id] = typ_id

                normalized_owner_id = ref_id(owner_line_id) or owner_line_id
                line_type_by_line_id[normalized_owner_id] = typ_id

                owned_sections = line_sections_by_line_id.get(normalized_owner_id, None)
                if owned_sections is None:
                    line_sections_by_line_id[normalized_owner_id] = list()
                    owned_sections = line_sections_by_line_id[normalized_owner_id]
                else:
                    pass

                owned_sections.append(sec)
            else:
                logger.add_warning(
                    "Could not resolve owning line for line section.",
                    device=sec.loc_name,
                    device_class="ElmLnesec",
                    value=str(sec.ID)
                )
    return line_type_by_line_id, line_sections_by_line_id


def build_tower_template_by_line_id(dgs_grid: DgsCircuit,
                                     overhead_line_type_dict: Dict[str, dev.OverheadLineType]) -> Dict[
    str, dev.OverheadLineType]:
    """
    Build tower template by line id.

    :param dgs_grid: dgs_grid parameter.
    :param overhead_line_type_dict: overhead_line_type_dict parameter.
    :return: Function result.
    """
    tower_template_by_line_id: Dict[str, dev.OverheadLineType] = dict()
    for elmtow in dgs_grid.elmtows:
        if len(elmtow.pGeo) != 0:
            geo_ptr = elmtow.pGeo[0]
            if geo_ptr is not None and geo_ptr != "":
                geo_id = ref_id(geo_ptr)
                if geo_id is not None:
                    ohl_type = overhead_line_type_dict.get(geo_id, None)
                    if ohl_type is None:
                        ohl_type = overhead_line_type_dict.get(geo_ptr, None)
                    if ohl_type is not None:
                        for line_ptr in elmtow.plines:
                            if line_ptr is not None and line_ptr != "":
                                tower_template_by_line_id[line_ptr] = ohl_type
                                lid = ref_id(line_ptr)
                                if lid is not None and lid != "":
                                    tower_template_by_line_id[lid] = ohl_type
                            else:
                                pass
                    else:
                        pass
                else:
                    pass
            else:
                pass
        else:
            pass
    return tower_template_by_line_id


def add_elmlne_lines(dgs_grid: DgsCircuit,
                      grid: dev.MultiCircuit,
                      stacubic_dict: Dict[str, List[int]],
                      typlne_dict: Dict[str, dev.SequenceLineType],
                      dc_cable_type_dict: Dict[str, dev.UndergroundLineType],
                      source_line_type_dict: Dict[str, TypLne],
                      overhead_line_type_dict: Dict[str, dev.OverheadLineType],
                      underground_line_type_dict: Dict[str, dev.UndergroundLineType],
                      line_type_by_line_id: Dict[str, str],
                      line_sections_by_line_id: Dict[str, List[ElmLnesec]],
                      tower_template_by_line_id: Dict[str, dev.OverheadLineType],
                      frequency: float,
                      baseMVA: float,
                      logger: Logger,
                      cubics_by_objid: Dict[str, List[StaCubic]],
                      bus_by_term_id: Dict[str, dev.Bus],
                      branch_group_by_id: Dict[str, dev.BranchGroup],
                      phase_map: PhaseMap) -> Dict[str, List[dev.Line]]:
    """
    Add elmlne lines.

    :param dgs_grid: dgs_grid parameter.
    :param grid: grid parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param typlne_dict: typlne_dict parameter.
    :param dc_cable_type_dict: Complete physical DC cable types by source pointer.
    :param source_line_type_dict: Parsed line types for resistive fallback.
    :param overhead_line_type_dict: overhead_line_type_dict parameter.
    :param underground_line_type_dict: Physical cable systems by source pointer.
    :param line_type_by_line_id: line_type_by_line_id parameter.
    :param line_sections_by_line_id: line_sections_by_line_id parameter.
    :param tower_template_by_line_id: tower_template_by_line_id parameter.
    :param frequency: frequency parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param branch_group_by_id: branch_group_by_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :return: Function result.
    """
    line_by_dgs_id: Dict[str, List[dev.Line]] = dict()
    for elmlne in dgs_grid.elmlnes:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            term_ids: List[str] = get_terminal_ids(element_id=elmlne.ID, cubics_by_objid=cubics_by_objid)
            if len(term_ids) != 2:
                bus_ids: List[int] | None = stacubic_dict.get(ref_id(elmlne.ID), None)
                if bus_ids is None or len(bus_ids) != 2:
                    if len(term_ids) == 1:
                        # A one-ended line is a disconnected source artefact rather
                        # than a partially constructible VeraGrid branch. Record the
                        # intentional omission without presenting it as an import
                        # warning because no invalid object enters the final circuit.
                        logger.add_info(
                            msg="Skipped disconnected one-terminal line",
                            device=f"{elmlne.loc_name}' (ID={elmlne.ID}) ",
                            device_class="ElmLne",
                            value=len(term_ids),
                            expected_value="2",
                        )
                    else:
                        # Zero-ended and over-connected branches remain suspicious
                        # source states that users need to review explicitly.
                        logger.add_warning(
                            msg="not connected to exactly 2 terminals",
                            device=f"{elmlne.loc_name}' (ID={elmlne.ID}) ",
                            device_class="ElmLne",
                            value=len(term_ids),
                            expected_value="2",
                        )
                    continue
                else:
                    pass

            parallel_count = get_parallel_device_count(count=int(elmlne.nlnum))
            for parallel_index in range(parallel_count):
                line: dev.Line | dev.DcLine = convert_dgs_to_line(
                    lne=elmlne,
                    buses=grid.buses,
                    stacubic_dict=stacubic_dict,
                    sequence_templates_dict=typlne_dict,
                    dc_cable_type_dict=dc_cable_type_dict,
                    source_line_type_dict=source_line_type_dict,
                    overhead_line_type_dict=overhead_line_type_dict,
                    underground_line_type_dict=underground_line_type_dict,
                    line_type_by_line_id=line_type_by_line_id,
                    line_sections_by_line_id=line_sections_by_line_id,
                    tower_template_by_line_id=tower_template_by_line_id,
                    freq=frequency,
                    baseMVA=baseMVA,
                    logger=logger,
                    cubics_by_objid=cubics_by_objid,
                    bus_by_term_id=bus_by_term_id,
                    phase_map=phase_map,
                    parallel_index=parallel_index,
                    parallel_count=parallel_count
                )
                fold_id = ref_id(elmlne.fold_id)
                if fold_id is not None and fold_id != "":
                    branch_group = branch_group_by_id.get(fold_id)
                    if branch_group is not None:
                        line.group = branch_group
                if isinstance(line, dev.DcLine):
                    grid.add_dc_line(obj=line)
                else:
                    grid.add_line(obj=line, logger=logger)

                lid_raw = elmlne.ID
                lid = ref_id(lid_raw)
                if isinstance(line, dev.Line):
                    if lid is not None:
                        line_by_dgs_id.setdefault(lid, list()).append(line)
                    else:
                        pass
                    if lid_raw is not None and lid_raw != "":
                        line_by_dgs_id.setdefault(lid_raw, list()).append(line)
                    else:
                        pass
                else:
                    pass
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmlne.loc_name, device_class=elmlne.element_type,
                value=elmlne.ID,
            )
    return line_by_dgs_id


def apply_elmtow_tower_coupling(dgs_grid: DgsCircuit,
                                 line_by_dgs_id: Dict[str, List[dev.Line]],
                                 overhead_line_type_dict: Dict[str, dev.OverheadLineType],
                                 baseMVA: float,
                                 frequency: float,
                                 logger: Logger,
                                 grid: dev.MultiCircuit | None = None) -> None:
    """
    Apply elmtow tower coupling.

    :param dgs_grid: dgs_grid parameter.
    :param line_by_dgs_id: line_by_dgs_id parameter.
    :param overhead_line_type_dict: overhead_line_type_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param frequency: frequency parameter.
    :param logger: logger parameter.
    :param grid: Catalogue receiving physical phase-layout variants.
    :return: Function result.
    """
    for elmtow in dgs_grid.elmtows:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            if int(elmtow.outserv) != 0:
                continue
            if len(elmtow.pGeo) == 0:
                logger.add_warning(
                    f"no pGeo specified, skipping tower binding",
                    device=f"{elmtow.loc_name}' (ID={elmtow.ID}) ",
                    device_class="ElmTow"
                )
                continue

            geo_ptr = elmtow.pGeo[0]
            if geo_ptr is None:
                logger.add_warning(
                    f"pGeo[0] is empty, skipping tower binding",
                    device=f"{elmtow.loc_name}' (ID={elmtow.ID}) ",
                    device_class="ElmTow"
                )
                continue

            geo_id = ref_id(geo_ptr)
            ohl_type = overhead_line_type_dict.get(geo_id)
            if ohl_type is None:
                ohl_type = overhead_line_type_dict.get(geo_ptr)
            if ohl_type is None:
                logger.add_warning(
                    f"referenced tower type not found",
                    device=f"{elmtow.loc_name}' (ID={elmtow.ID}) ",
                    device_class="ElmTow",
                    value=str(geo_ptr)
                )
                continue

            if len(elmtow.dphasing) < len(elmtow.plines):
                logger.add_warning("Missing tower phase arrangement; assuming ABC. Export ElmTow e:dphasing.",
                                   device=elmtow.loc_name, device_class="ElmTow")
            else:
                pass
            if any(code < 0 or code > 5 for code in elmtow.dphasing):
                raise ValueError(f"{elmtow.loc_name}: unsupported ElmTow dphasing {elmtow.dphasing}")
            else:
                pass
            complete_section: bool = not any(value != 0 for value in elmtow.ctransp) and len(elmtow.pGeo) == 1
            if not complete_section:
                logger.add_warning("Transposed or multi-section tower coupling is not supported; "
                                   "retaining independent line templates.",
                                   device=elmtow.loc_name, device_class="ElmTow")
            else:
                pass
            if any(code != 0 for code in elmtow.dphasing):
                # Relabel a catalogue variant; never change the geometry shared by other sections.
                phase_labels: tuple[tuple[int, int, int], ...] = (
                    (1, 2, 3), (1, 3, 2), (2, 1, 3), (2, 3, 1), (3, 1, 2), (3, 2, 1))
                original: dev.OverheadLineType = ohl_type
                ohl_type = ohl_type.copy(forced_new_idtag=True)
                ohl_type.wires_in_tower.data.clear()
                ohl_type.name = f"{ohl_type.name} ({elmtow.loc_name})"
                for relationship in original.wires_in_tower.data:
                    new_phase: int = relationship.phase
                    if relationship.phase > 0:
                        circuit: int = (relationship.phase - 1) // 3
                        phase: int = (relationship.phase - 1) % 3
                        code: int = elmtow.dphasing[circuit] if circuit < len(elmtow.dphasing) else 0
                        new_phase = 3 * circuit + phase_labels[code][phase]
                    else:
                        pass
                    ohl_type.add_wire_relationship(wire=relationship.wire, xpos=relationship.xpos,
                                                   ypos=relationship.ypos, phase=new_phase)
                # Existing per-circuit template accessors expect N, then electrical ABC blocks.
                order: np.ndarray = np.argsort([wire.phase for wire in ohl_type.wires_in_tower.data], kind='stable')
                ohl_type.wires_in_tower.data = [ohl_type.wires_in_tower.data[i] for i in order]
                ohl_type.compute()
                if grid is not None:
                    grid.overhead_line_types.append(ohl_type)
                else:
                    pass
            else:
                pass

            for idx, line_ptr in enumerate(elmtow.plines):
                if line_ptr is None:
                    continue
                line_id = ref_id(line_ptr)
                api_lines = line_by_dgs_id.get(line_id, list())
                if len(api_lines) == 0:
                    api_lines = line_by_dgs_id.get(line_ptr, list())
                if len(api_lines) == 0:
                    logger.add_warning(
                        f"referenced line type not found",
                        device=f"{elmtow.loc_name}' (ID={elmtow.ID}) ",
                        device_class="ElmTow",
                        value=str(line_ptr)
                    )
                    continue

                circuit_idx = int(idx) + 1
                for api_line in api_lines:
                    try:
                        api_line.set_circuit_idx(val=circuit_idx, obj=ohl_type)
                        api_line.apply_template(obj=ohl_type, Sbase=baseMVA, freq=frequency, logger=logger)
                        if complete_section:
                            api_line.coupling_group = str(elmtow.ID)
                            api_line.coupling_reversed = idx < len(elmtow.dpolar) and elmtow.dpolar[idx] != 0
                        else:
                            pass
                    except ValueError as e:
                        logger.add_warning(
                            str(e).strip() or "Failed to apply tower template.",
                            device_class="ElmLne",
                            device=api_line.name
                        )
        except (ValueError, NotImplementedError) as error:
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=elmtow.loc_name, device_class=elmtow.element_type,
                value=elmtow.ID,
            )


def bind_dgs_vsc_remote_reactive_control(
        dgs_grid: DgsCircuit,
        grid: dev.MultiCircuit,
        bus_by_term_id: Dict[str, dev.Bus],
        logger: Logger,
) -> None:
    """Resolve a switch flow by KCL at a unique passive-branch boundary.

    :param dgs_grid: Native converter and cubicle declarations.
    :param grid: Complete canonical topology, including transformers.
    :param bus_by_term_id: Canonical buses keyed by native terminal FID.
    :param logger: Import summary receiving unsupported control warnings.
    :return: None.
    """
    cubic_by_id: Dict[str, StaCubic] = dict((str(ref_id(cubic.ID)), cubic)
                                          for cubic in dgs_grid.stacubics)
    converter_by_id: Dict[str, dev.VSC] = dict((converter.idtag, converter)
                                              for converter in grid.vsc_devices)
    switch_by_id: Dict[str, dev.Switch] = dict((switch.idtag, switch)
                                              for switch in grid.get_switches())
    source: ElmVsc
    for source in dgs_grid.elmvscs:
        # Isolate native conversion failures so independent equipment still imports.
        try:
            if source.p_pctrl is not None and ref_id(source.p_pctrl) not in (None, ''):
                # The measured cubicle fixes both the flow device and its side;
                # names and solved Q outputs never determine the control target.
                if source.iQorient != 0:
                    raise ValueError(f"{source.loc_name}: unsupported native reactive-flow orientation")
                else:
                    pass
                converter: dev.VSC | None = converter_by_id.get(str(ref_id(source.ID)), None)
                cubic: StaCubic | None = cubic_by_id.get(str(ref_id(source.p_pctrl)), None)
                if converter is None or cubic is None or converter.control2 != ConverterControlType.Qac:
                    raise ValueError(f"{source.loc_name}: unresolved native reactive-flow control")
                else:
                    measured_bus: dev.Bus | None = bus_by_term_id.get(str(ref_id(cubic.fold_id)), None)
                    measured_switch: dev.Switch | None = switch_by_id.get(str(ref_id(cubic.obj_id)), None)
                    if (measured_bus is None or measured_switch is None or not measured_switch.active
                            or measured_bus not in (measured_switch.bus_from, measured_switch.bus_to)):
                        raise ValueError(f"{source.loc_name}: controlled flow requires a closed, resolved switch")
                    else:
                        passive_candidates: List[dev.Transformer2W] = list()
                        connected_branch_count: int = 0
                        branch: BRANCH_TYPES
                        for branch in grid.get_branches_iter(add_vsc=True, add_hvdc=True, add_switch=True):
                            if (branch.active and branch is not measured_switch
                                    and measured_bus in (branch.bus_from, branch.bus_to)):
                                connected_branch_count += 1
                                if isinstance(branch, dev.Transformer2W) and branch.bus_from is measured_bus:
                                    passive_candidates.append(branch)
                                else:
                                    pass
                            else:
                                pass
                        has_injection: bool = False
                        injection: INJECTION_DEVICE_TYPES
                        for injection in grid.get_injection_devices_iter():
                            if injection.active and injection.bus is measured_bus:
                                has_injection = True
                            else:
                                pass
                        if connected_branch_count != 1 or len(passive_candidates) != 1 or has_injection:
                            raise ValueError(f"{source.loc_name}: remote Q flow lacks a unique passive KCL boundary")
                        else:
                            # At the otherwise empty POI, Q_switch + Q_transformer=0.
                            converter.control2_dev = passive_candidates[0]
                            converter.control2_dev_prof.fill(passive_candidates[0])
                            converter.control2_val = -float(source.qsetp)
            else:
                pass
        except (ValueError, NotImplementedError) as error:
            # A converter with an unresolved control target must not survive
            # as an apparently valid device using a different control law.
            rejected_converter: dev.VSC | None = converter_by_id.get(str(ref_id(source.ID)), None)
            if rejected_converter is not None:
                grid.delete_vsc_converter(obj=rejected_converter)
            else:
                pass
            logger.add_warning(
                msg="DGS equipment skipped: " + str(error),
                device=source.loc_name, device_class=source.element_type,
                value=source.ID,
            )
