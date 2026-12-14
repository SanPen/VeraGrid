# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.branches.elmlne import ElmLne
from VeraGridEngine.IO.dgs.devices.branches.elmlnesec import ElmLnesec
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2

import math
import re
from typing import Dict, List, Set, Tuple, TypeVar
import VeraGridEngine.Devices as dev

from VeraGridEngine.enumerations import TapChangerTypes

TDgsObject = TypeVar("TDgsObject")

PhaseMap = Dict[Tuple[str, int], int]

_PHASE_NAME_PATTERN = re.compile(r"SP1|SP2|DP1|DP2|SP|[ABCN]")
LOCAL_PHASE_INDEX: Dict[str, int] = {
    "A": 0,
    "B": 1,
    "C": 2,
    "N": 3,
    "SP": 0,
    "SP1": 0,
    "SP2": 1,
    "DP1": 0,
    "DP2": 1,
}


GLOBAL_PHASE_INDEX: Dict[str, int] = {
    "N": 0,
    "A": 1,
    "B": 2,
    "C": 3,
}


def is_element_closed_by_cubicle_switches(
        element_id: str,
        cubics_by_objid: Dict[str, List[StaCubic]],
        switch_by_cubic_id: Dict[str, StaSwitch],
) -> bool:
    """
    Is element closed by cubicle switches.

    :param element_id: element_id parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :return: Function result.
    """
    cbs = cubics_by_objid.get(ref_id(element_id), [])
    if not cbs:
        return True  # no cubicles found -> keep legacy behavior
    found_switch = False
    for cb in cbs:
        cb_id = ref_id(cb.ID)
        if not cb_id:
            continue
        sw = switch_by_cubic_id.get(cb_id)
        if sw is None:
            continue
        found_switch = True
        if int(sw.on_off) == 0:
            return False
    # if no StaSwitch rows for those cubicles, keep backward-compatible behavior
    return True if not found_switch else True

def apply_cubicle_switch_state(device: dev.DynamicDevice,
                                element_id: str,
                                cubics_by_objid: Dict[str, List[StaCubic]],
                                switch_by_cubic_id: Dict[str, StaSwitch] | None) -> None:
    """
    Take an injection out of service when an open breaker sits in its cubicle, as for branches.

    :param device: Imported device of the source element.
    :param element_id: Source element identifier.
    :param cubics_by_objid: Cubicles by connected object identifier.
    :param switch_by_cubic_id: Cubicle switches by cubicle identifier, None when not available.
    :return: None.
    """
    if switch_by_cubic_id is None:
        pass
    elif is_element_closed_by_cubicle_switches(element_id=element_id,
                                                cubics_by_objid=cubics_by_objid,
                                                switch_by_cubic_id=switch_by_cubic_id):
        pass
    else:
        device.active = False

def get_tr3_winding_closed_states(
        tr3_id: str,
        cubics_by_objid: Dict[str, List[StaCubic]],
        switch_by_cubic_id: Dict[str, StaSwitch],
        bus_by_term_id: Dict[str, dev.Bus],
        bus_hv: dev.Bus,
        bus_mv: dev.Bus,
        bus_lv: dev.Bus,
) -> tuple[bool, bool, bool]:
    """
    Get tr3 winding closed states.

    :param tr3_id: tr3_id parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param bus_hv: bus_hv parameter.
    :param bus_mv: bus_mv parameter.
    :param bus_lv: bus_lv parameter.
    :return: Function result.
    """
    hv_closed = True
    mv_closed = True
    lv_closed = True
    for cb in cubics_by_objid.get(ref_id(tr3_id), []):
        cb_id = ref_id(cb.ID)
        term_id = ref_id(cb.fold_id)
        if not cb_id or not term_id:
            continue
        sw = switch_by_cubic_id.get(cb_id)
        if sw is None:
            continue  # no StaSwitch => keep default True
        is_closed = int(sw.on_off) != 0
        bus = bus_by_term_id.get(term_id)
        if bus is bus_hv:
            hv_closed = hv_closed and is_closed
        elif bus is bus_mv:
            mv_closed = mv_closed and is_closed
        elif bus is bus_lv:
            lv_closed = lv_closed and is_closed
    return hv_closed, mv_closed, lv_closed

def ref_id(x: str | None) -> str | None:
    """
    Ref id.

    :param x: x parameter.
    :return: Function result.
    """
    if x is None:
        return None
    s = str(x)
    if "\\" in s:
        return s.split("\\")[-1]
    else:
        return s

def get_cubic_phase_names(cubic: StaCubic) -> List[str]:
    """
    Parse the local phase names stored in ``StaCubic.cPhInfo``.

    Examples: ``aN`` becomes ``[A, N]`` and ``SPN`` becomes ``[SP, N]``.

    :param cubic: PowerFactory cubicle.
    :return: Local phase names in their displayed order.
    """
    return _PHASE_NAME_PATTERN.findall((cubic.cPhInfo or "").upper())

def _get_cubic_active_phase_indices(cubic: StaCubic) -> Set[int]:
    """
    Return the local conductor indices that are connected in a cubicle.

    The ``it2p`` fields may contain default values for disconnected conductors,
    so ``cPhInfo`` is used to determine which values are meaningful.

    :param cubic: PowerFactory cubicle.
    :return: Connected local conductor indices.
    """
    return {LOCAL_PHASE_INDEX[name] for name in get_cubic_phase_names(cubic)}

def get_cubic_phases(cubic: StaCubic, phase_map: PhaseMap) -> List[int]:
    """
    Return the resolved N/A/B/C phases used by a cubicle.

    The returned order follows the element phase order ``it2p1``, ``it2p2``
    and ``it2p3``. Active conductors without an ``it2p`` slot, normally the
    neutral of an ABCN cubicle, are appended. Unresolved conductors are omitted.

    :param cubic: PowerFactory cubicle.
    :param phase_map: Resolved terminal-conductor phase map.
    :return: Global phase indices (0=N, 1=A, 2=B, 3=C).
    """
    terminal_id = ref_id(cubic.fold_id)
    if terminal_id is None:
        return []

    active_indices = _get_cubic_active_phase_indices(cubic)
    used_indices: Set[int] = set()
    phases: List[int] = []

    for local_index in (cubic.it2p1, cubic.it2p2, cubic.it2p3):
        local_index = int(local_index)
        if local_index in active_indices and local_index not in used_indices:
            used_indices.add(local_index)
            phase = phase_map.get((terminal_id, local_index))
            if phase is not None:
                phases.append(phase)

    # StaCubic has only three it2p fields. In a four-wire ABCN cubicle the
    # neutral is present in cPhInfo but has no explicit it2p slot.
    for local_index in sorted(active_indices - used_indices):
        phase = phase_map.get((terminal_id, local_index))
        if phase is not None:
            phases.append(phase)

    return phases

def get_element_phases(element_id: str,
                        cubics_by_objid: Dict[str, List[StaCubic]],
                        phase_map: PhaseMap) -> List[int]:
    """
    Return all resolved phases connected to an element.

    :param element_id: DGS element identifier.
    :param cubics_by_objid: Cubicles grouped by connected element.
    :param phase_map: Resolved terminal-conductor phase map.
    :return: Sorted unique global phase indices.
    """
    phases: Set[int] = set()
    for cubic in cubics_by_objid.get(ref_id(element_id), []):
        phases.update(get_cubic_phases(cubic=cubic, phase_map=phase_map))
    return sorted(phases)

def stacubic_obj_bus_sort_key(cubic: StaCubic) -> int:
    """
    Stacubic obj bus sort key.

    :param cubic: cubic parameter.
    :return: Function result.
    """
    return int(cubic.obj_bus)

def bus_vnom_sort_key(bus: dev.Bus) -> float:
    """
    Bus vnom sort key.

    :param bus: bus parameter.
    :return: Function result.
    """
    return float(bus.Vnom)

def resolve_pointer_dict_value(key: str | None, mapping: Dict[str, TDgsObject]) -> TDgsObject | None:
    """
    Resolve pointer dict value.

    :param key: key parameter.
    :param mapping: mapping parameter.
    :return: Function result.
    """
    if key is None:
        return None
    value = mapping.get(key, None)
    if value is not None:
        return value
    normalized_key = ref_id(key)
    if normalized_key is not None:
        return mapping.get(normalized_key, None)
    else:
        return None

def get_non_empty_name(name: str | None, default_value: str) -> str:
    """
    Get non empty name.

    :param name: name parameter.
    :param default_value: default_value parameter.
    :return: Function result.
    """
    if name is not None and str(name).strip() != "":
        return str(name)
    else:
        return default_value

def get_parallel_device_count(count: int) -> int:
    """
    Get parallel device count.

    :param count: count parameter.
    :return: Function result.
    """
    if count > 1:
        return int(count)
    else:
        return 1

def get_parallel_device_name(base_name: str, parallel_index: int, parallel_count: int) -> str:
    """
    Get parallel device name.

    :param base_name: base_name parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """
    if parallel_count <= 1:
        return base_name
    else:
        return f"{base_name} ({parallel_index + 1})"

def get_parallel_device_idtag(base_id: str | None, parallel_index: int, parallel_count: int) -> str | None:
    """
    Get parallel device idtag.

    :param base_id: base_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """
    if base_id is None or base_id == "":
        return None
    else:
        if parallel_count <= 1:
            return base_id
        else:
            return f"{base_id}:{parallel_index + 1}"

def get_transformer_tap_changer_type(typtr2: TypTr2) -> TapChangerTypes:
    """
    Get transformer tap changer type.

    :param typtr2: typtr2 parameter.
    :return: Function result.
    """
    if int(typtr2.itapch) == 0:
        return TapChangerTypes.NoRegulation
    else:
        pass

    phase_deg = float(typtr2.phitr)
    phase_mod = math.fmod(abs(phase_deg), 180.0)
    if abs(phase_mod) < 1e-9:
        return TapChangerTypes.VoltageRegulation
    else:
        if abs(phase_mod - 90.0) < 1e-6:
            return TapChangerTypes.Asymmetrical
        else:
            return TapChangerTypes.Symmetrical

def _get_safe_tap_value(value: float, fallback_value: float) -> float:
    """
    Get safe tap value.

    :param value: value parameter.
    :param fallback_value: fallback_value parameter.
    :return: Function result.
    """
    minimum_positive_value: float = 1e-6
    fallback: float = float(fallback_value)
    if not math.isfinite(fallback) or fallback <= 0.0:
        fallback = 1.0
    else:
        pass

    candidate: float = float(value)
    if not math.isfinite(candidate):
        return fallback
    else:
        pass

    if candidate <= 0.0:
        return fallback
    else:
        pass

    if candidate < minimum_positive_value:
        return minimum_positive_value
    else:
        return candidate

def sanitize_tap_window(
        tap_value: float,
        tap_min_value: float,
        tap_max_value: float,
        fallback_tap_value: float,
        fallback_tap_min_value: float,
        fallback_tap_max_value: float,
) -> Tuple[float, float, float]:
    """
    Sanitize tap window.

    :param tap_value: tap_value parameter.
    :param tap_min_value: tap_min_value parameter.
    :param tap_max_value: tap_max_value parameter.
    :param fallback_tap_value: fallback_tap_value parameter.
    :param fallback_tap_min_value: fallback_tap_min_value parameter.
    :param fallback_tap_max_value: fallback_tap_max_value parameter.
    :return: Function result.
    """
    safe_tap_min: float = _get_safe_tap_value(tap_min_value, fallback_tap_min_value)
    safe_tap_max: float = _get_safe_tap_value(tap_max_value, fallback_tap_max_value)

    if safe_tap_min > safe_tap_max:
        original_minimum: float = safe_tap_min
        safe_tap_min = safe_tap_max
        safe_tap_max = original_minimum
    else:
        pass

    safe_tap: float = _get_safe_tap_value(tap_value, fallback_tap_value)
    if safe_tap < safe_tap_min:
        safe_tap = safe_tap_min
    else:
        pass

    if safe_tap > safe_tap_max:
        safe_tap = safe_tap_max
    else:
        pass

    return safe_tap, safe_tap_min, safe_tap_max

def apply_branch_tap_state(
        branch: dev.Transformer2W,
        tap_value: float,
        tap_phase: float,
        tap_min_value: float,
        tap_max_value: float,
        tap_phase_min: float,
        tap_phase_max: float,
) -> None:
    """
    Apply branch tap state.

    :param branch: branch parameter.
    :param tap_value: tap_value parameter.
    :param tap_phase: tap_phase parameter.
    :param tap_min_value: tap_min_value parameter.
    :param tap_max_value: tap_max_value parameter.
    :param tap_phase_min: tap_phase_min parameter.
    :param tap_phase_max: tap_phase_max parameter.
    :return: Function result.
    """
    branch.tap_module = float(tap_value)
    branch.tap_phase = float(tap_phase)
    branch.tap_module_min = float(tap_min_value)
    branch.tap_module_max = float(tap_max_value)
    branch.tap_phase_min = float(tap_phase_min)
    branch.tap_phase_max = float(tap_phase_max)

def get_switch_impedance_in_pu(r_ohm: float, x_ohm: float, vnom_kv: float, sbase_mva: float) -> Tuple[float, float]:
    """
    Get switch impedance in pu.

    :param r_ohm: r_ohm parameter.
    :param x_ohm: x_ohm parameter.
    :param vnom_kv: vnom_kv parameter.
    :param sbase_mva: sbase_mva parameter.
    :return: Function result.
    """
    if vnom_kv <= 0.0 or sbase_mva <= 0.0:
        return 1e-20, 1e-20
    else:
        pass

    zbase_ohm = (vnom_kv * vnom_kv) / sbase_mva
    if zbase_ohm <= 0.0:
        return 1e-20, 1e-20
    else:
        pass

    r_pu = float(r_ohm) / zbase_ohm
    x_pu = float(x_ohm) / zbase_ohm

    return r_pu, x_pu

def line_section_index_sort_key(section: ElmLnesec) -> float:
    """
    Line section index sort key.

    :param section: section parameter.
    :return: Function result.
    """
    return float(section.index)

def get_unique_name_mapping(lines: List[ElmLne], use_characteristic_name: bool) -> Dict[str, str]:
    """
    Get unique name mapping.

    :param lines: lines parameter.
    :param use_characteristic_name: use_characteristic_name parameter.
    :return: Function result.
    """
    counts: Dict[str, int] = dict()
    values: Dict[str, str] = dict()
    for line in lines:
        if use_characteristic_name:
            name = str(line.chr_name)
        else:
            name = str(line.loc_name)
        if name == "":
            continue
        counts[name] = counts.get(name, 0) + 1
        values[name] = ref_id(line.ID) or line.ID

    mapping: Dict[str, str] = dict()
    for name, count in counts.items():
        if count == 1:
            mapping[name] = values[name]
        else:
            pass
    return mapping

def resolve_line_section_owner_id(section: ElmLnesec,
                                   line_ids: Set[str],
                                   folder_parent: Dict[str, str],
                                   line_id_by_loc_name: Dict[str, str],
                                   line_id_by_chr_name: Dict[str, str]) -> str:
    """
    Resolve line section owner id.

    :param section: section parameter.
    :param line_ids: line_ids parameter.
    :param folder_parent: folder_parent parameter.
    :param line_id_by_loc_name: line_id_by_loc_name parameter.
    :param line_id_by_chr_name: line_id_by_chr_name parameter.
    :return: Function result.
    """
    current = ref_id(section.fold_id) or str(section.fold_id)
    if current != "":
        for _ in range(25):
            if current in line_ids:
                return current
            parent_ptr = folder_parent.get(current, "")
            if parent_ptr == "":
                break
            current = ref_id(parent_ptr) or parent_ptr
    else:
        pass

    if section.loc_name != "":
        owner_line_id = line_id_by_loc_name.get(section.loc_name, "")
        if owner_line_id != "":
            return owner_line_id
        else:
            pass
    else:
        pass

    if section.chr_name != "":
        return line_id_by_chr_name.get(section.chr_name, "")
    else:
        return ""

def get_terminal_ids(element_id: str, cubics_by_objid: Dict[str, List[StaCubic]]) -> List[str]:
    """
    Get terminal ids.

    :param element_id: element_id parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :return: Function result.
    """
    cbs: List[StaCubic] = list()
    cbs_raw: List[StaCubic] = cubics_by_objid.get(ref_id(element_id), list())
    for cubic in cbs_raw:
        fold_id = ref_id(cubic.fold_id)
        if fold_id is not None and fold_id != "":
            cbs.append(cubic)
        else:
            pass

    if len(cbs) == 2:
        cbs = sorted(cbs, key=stacubic_obj_bus_sort_key)
    else:
        pass

    terminal_ids: List[str] = list()
    for cubic in cbs:
        fold_id = ref_id(cubic.fold_id)
        if fold_id is not None and fold_id != "":
            terminal_ids.append(fold_id)
        else:
            pass

    return terminal_ids

def get_branch_buses(elm_id: str,
                     stacubic_dict: Dict[str, List[int]],
                     buses: List[dev.Bus],
                     cubics_by_objid: Dict[str, List[StaCubic]],
                     bus_by_term_id: Dict[str, dev.Bus]) -> Tuple[dev.Bus, dev.Bus]:
    """
    Get branch buses.

    :param elm_id: elm_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    # Prefer robust mapping using StaCubic.fold_id -> ElmTerm.ID -> Bus
    term_ids = get_terminal_ids(element_id=elm_id, cubics_by_objid=cubics_by_objid)
    if len(term_ids) == 2:
        return bus_by_term_id[term_ids[0]], bus_by_term_id[term_ids[1]]

    # Legacy fallback (index-based), kept for backward compatibility
    elm_id_ref = ref_id(elm_id)
    bus_ids = stacubic_dict.get(elm_id_ref, None)
    if bus_ids is None:
        raise ValueError(f"No buses for the line {elm_id}")

    if len(bus_ids) != 2:
        raise ValueError(f"Not exactly 2 buses for the line {elm_id}")

    bus_from = buses[bus_ids[0]]
    bus_to = buses[bus_ids[1]]

    return bus_from, bus_to

def get_injection_bus(elm_id: str,
                      stacubic_dict: Dict[str, List[int]],
                      buses: List[dev.Bus],
                      cubics_by_objid: Dict[str, List[StaCubic]],
                      bus_by_term_id: Dict[str, dev.Bus]) -> dev.Bus:
    """
    Get injection bus.

    :param elm_id: elm_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    # Prefer robust mapping using StaCubic.fold_id -> ElmTerm.ID -> Bus
    term_ids = get_terminal_ids(element_id=elm_id, cubics_by_objid=cubics_by_objid)
    if len(term_ids) == 1:
        return bus_by_term_id[term_ids[0]]

    # Legacy fallback (index-based), kept for backward compatibility
    elm_id_ref = ref_id(elm_id)
    bus_ids = stacubic_dict.get(elm_id_ref, None)
    if bus_ids is None or len(bus_ids) == 0:
        raise ValueError(f"No buses for the element {elm_id}")

    if len(bus_ids) != 1:
        raise ValueError(f"Not exactly 1 bus for the element {elm_id}")

    return buses[bus_ids[0]]
