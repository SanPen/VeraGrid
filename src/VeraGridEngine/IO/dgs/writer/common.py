# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.branches.elmsind import ElmSind
from VeraGridEngine.IO.dgs.devices.branches.elmtr2 import ElmTr2
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.substations.elmterm import ElmTerm
from VeraGridEngine.IO.dgs.devices.types.typswitch import TypSwitch
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
import math
from typing import Dict, List, Tuple

import numpy as np

import VeraGridEngine.Devices as dev
from VeraGridEngine.basic_structures import Logger


from VeraGridEngine.enumerations import SwitchGraphicType, TapChangerTypes, TapModuleControl, WindingType



SQRT3 = np.sqrt(3)


def winding_type_to_pf_code(winding_type: WindingType) -> str:
    """
    Convert a VeraGrid winding connection to the PowerFactory/DGS code.

    :param winding_type: VeraGrid winding connection
    :return: PowerFactory connection code
    """
    conversion_dict: Dict[WindingType, str] = {
        WindingType.FloatingStar: "Y",
        WindingType.NeutralStar: "Y",
        WindingType.GroundedStar: "YN",
        WindingType.Delta: "D",
        WindingType.FloatingZigZag: "Z",
        WindingType.NeutralZigZag: "ZN",
    }
    return conversion_dict.get(winding_type, "Y")


def switch_graphic_type_to_pf_usage(graphic_type: SwitchGraphicType) -> Tuple[int, str]:
    """
    Convert a VeraGrid switch graphic type into PowerFactory usage fields.

    :param graphic_type: VeraGrid graphic type
    :return: Tuple with iUse and aUsage
    """
    if graphic_type == SwitchGraphicType.Disconnector:
        return 1, "DIS"
    else:
        return 0, "CBK"


def add_element_cubicles_with_state(
        dgs_grid: DgsCircuit,
        element_id: str,
        dgs_buses: List[ElmTerm],
        switch_state: int | None = None,
        switch_type_id: str = "",
        switch_iuse: int = 0,
        switch_usage: str = "CBK",
) -> None:
    """
    Add cubicles and patch the generated StaSwitch state metadata.

    :param dgs_grid: Target DGS circuit
    :param element_id: DGS element ID
    :param dgs_buses: Connected buses
    :param switch_state: Optional cubicle switch state
    :param switch_type_id: Optional TypSwitch pointer
    :param switch_iuse: StaSwitch use code
    :param switch_usage: StaSwitch usage string
    :return: None
    """
    switch_count_before: int = len(dgs_grid.staswitchs)
    dgs_grid.add_element_cubicles(element_id=element_id, dgs_buses=dgs_buses)
    if switch_state is None:
        return
    else:
        pass

    new_switches: List[StaSwitch] = dgs_grid.staswitchs[switch_count_before:]
    for sta_switch in new_switches:
        sta_switch.on_off = int(switch_state)
        sta_switch.typ_id = switch_type_id
        sta_switch.iUse = int(switch_iuse)
        sta_switch.aUsage = switch_usage


def get_bus_voltage_for_branch(bus_from: dev.Bus, bus_to: dev.Bus) -> float:
    """
    Return the representative nominal voltage for a two-terminal branch.

    :param bus_from: From bus
    :param bus_to: To bus
    :return: Nominal voltage in kV
    """
    return max(float(bus_from.Vnom), float(bus_to.Vnom))


def get_bus_voltage_for_injection(bus: dev.Bus) -> float:
    """
    Return the nominal voltage of an injection bus.

    :param bus: Connection bus
    :return: Nominal voltage in kV
    """
    return float(bus.Vnom)


def get_tap_phase_step_angle(tc_type: TapChangerTypes, asymmetry_angle_deg: float) -> float:
    """
    Convert a VeraGrid tap changer mode into the PowerFactory ``phitr`` angle.

    :param tc_type: VeraGrid tap changer type
    :param asymmetry_angle_deg: VeraGrid asymmetry angle in degrees
    :return: PowerFactory tap phase step angle in degrees
    """
    if tc_type == TapChangerTypes.Asymmetrical:
        return float(asymmetry_angle_deg)
    elif tc_type == TapChangerTypes.Symmetrical:
        return 180.0
    else:
        return 0.0


def set_tr2_type_connections_from_branch(tr: dev.Transformer2W, tpe: TypTr2) -> None:
    """
    Fill the DGS 2W transformer connection fields from the branch orientation.

    :param tr: VeraGrid transformer
    :param tpe: DGS type to populate
    :return: None
    """
    from_voltage, to_voltage, hv_at_from = tr.get_from_to_nominal_voltages()
    if abs(float(from_voltage) - float(to_voltage)) <= 1e-9:
        hv_at_from = True
    else:
        pass
    if hv_at_from:
        hv_connection: WindingType = tr.conn_f
        lv_connection: WindingType = tr.conn_t
    else:
        hv_connection = tr.conn_t
        lv_connection = tr.conn_f

    tpe.tr2cn_h = winding_type_to_pf_code(hv_connection)
    tpe.tr2cn_l = winding_type_to_pf_code(lv_connection)
    tpe.nt2ag = float(tr.vector_group_number)


def set_tr2_tap_control_fields_from_vgrid(tr: dev.Transformer2W, element: ElmTr2, t: int | None,
                                           scn_idx: int) -> None:
    """
    Fill the DGS transformer control fields from the VeraGrid branch control state.

    :param tr: VeraGrid transformer
    :param element: DGS transformer element
    :return: None
    """
    if tr.get_tap_module_control_mode_at(t, scn_idx=scn_idx) == TapModuleControl.Vm:
        element.ntrcn = 1
        element.usetp = float(tr.get_vset_at(t, scn_idx=scn_idx))
    else:
        element.ntrcn = 0
        element.usetp = 1.0

    element.usp_low = 0.99
    element.usp_up = 1.01
    element.t2ldc = 0


def get_table_tap_law(tr: dev.Transformer2W, logger: Logger) -> Tuple[float, int, bool]:
    """
    Recover the PowerFactory law behind an exact tap table: 1 + (position - neutral) * step,
    or its reciprocal when the tap sits on the to bus.

    A table with no such law keeps its current module, which is the operating point, on a line
    through the neutral. A neutral whose module is not 1 cannot carry it, so the position beside
    becomes the neutral, on the side that keeps the direction of the table when it is in range.

    :param tr: VeraGrid transformer whose tap changer has an exact table and more than one position
    :param logger: Logger of the export
    :return: Signed step in per unit, neutral position, and whether the tap sits on the to bus
    """
    tap_changer: dev.TapChanger = tr.tap_changer
    neutral: int = int(tap_changer.neutral_position)
    position: int = int(tap_changer.tap_position)
    positions: np.ndarray = np.arange(tap_changer.total_positions) - neutral
    modules: np.ndarray = tap_changer.tap_modules_array
    span: float = float(positions[-1] - positions[0])

    step: float = float(modules[-1] - modules[0]) / span
    inverse: np.ndarray = 1.0 / modules
    inverse_step: float = float(inverse[-1] - inverse[0]) / span
    if np.allclose(modules, 1.0 + positions * step, rtol=0.0, atol=1e-9):
        return step, neutral, False
    elif np.allclose(inverse, 1.0 + positions * inverse_step, rtol=0.0, atol=1e-9):
        return inverse_step, neutral, True
    else:
        logger.add_warning(msg="Tap table with no PowerFactory law, only its current module is exported",
                           device=tr.name)
        module: float = float(modules[position])
        if position != neutral:
            return (module - 1.0) / (position - neutral), neutral, False
        elif np.isclose(module, 1.0, rtol=0.0, atol=1e-9):
            return step, neutral, False
        elif position == 0:
            return 1.0 - module, 1, False
        elif position == len(modules) - 1 or (module > 1.0) == (step > 0.0):
            return module - 1.0, position - 1, False
        else:
            return 1.0 - module, position + 1, False


def get_tr3_winding_tap_fields_from_vgrid(winding: dev.Winding) -> Tuple[int, int, int, int, float, float]:
    """
    Export a VeraGrid winding tap changer into PowerFactory 3W winding tap fields.

    :param winding: VeraGrid internal winding
    :return: ``(current_position, minimum_position, maximum_position, neutral_position, step_percent, phase_angle)``
    """
    total_positions: int = int(winding.tap_changer.total_positions)
    if total_positions <= 0:
        minimum_position: int = 0
        maximum_position: int = 0
        neutral_position: int = 0
        current_position: int = 0
    else:
        minimum_position = 0
        maximum_position = total_positions - 1
        neutral_position = int(winding.tap_changer.neutral_position)
        current_position = int(winding.tap_changer.tap_position)

    step_percent: float = float(winding.tap_changer.dV) * 100.0
    phase_angle: float = get_tap_phase_step_angle(
        tc_type=winding.tap_changer.tc_type,
        asymmetry_angle_deg=float(winding.tap_changer.asymmetry_angle),
    )
    return int(current_position), int(minimum_position), int(maximum_position), int(
        neutral_position), step_percent, phase_angle


def get_transformer3w_side_sort_key(
        side_data: Tuple[dev.Bus, dev.Winding, float, float, float, float, float, float]
) -> float:
    """
    Return the nominal-voltage sort key for a 3W transformer side.

    :param side_data: 3W side tuple used by the exporter
    :return: Connected bus nominal voltage in kV
    """
    return float(side_data[0].Vnom)


def get_line_export_length(line: dev.Line) -> float:
    """
    Return the DGS-exported line length.

    :param line: VeraGrid line
    :return: Export length in km
    """
    if float(line.length) > 0.0:
        return float(line.length)
    else:
        return 1.0


def get_transformer_export_nominal_power(transformer: dev.Transformer2W, sbase_mva: float, t: int | None,
                                          scn_idx: int) -> float:
    """
    Return the nominal transformer rating to use when exporting short-circuit data.

    :param transformer: VeraGrid transformer
    :param sbase_mva: Circuit base power in MVA
    :param t: Optional time index
    :return: Nominal transformer power in MVA
    """
    nominal_power: float = float(transformer.Sn)
    if nominal_power <= 0.0:
        nominal_power = float(transformer.get_rate_at(t, scn_idx=scn_idx))
    else:
        pass
    if nominal_power <= 0.0:
        nominal_power = float(sbase_mva)
    else:
        pass

    return nominal_power


def convert_branch_impedance_to_elm_sind(
        branch: dev.SeriesReactance,
        new_id: str,
        fold_id: str,
        sbase_mva: float,
        t: int | None,
        scn_idx: int,
) -> ElmSind:
    """
    Convert a VeraGrid series reactance into a DGS ``ElmSind``.

    :param branch: VeraGrid series reactance
    :param new_id: DGS element ID
    :param fold_id: Parent folder ID
    :param sbase_mva: Circuit base power in MVA
    :return: DGS series impedance element
    """
    element = ElmSind()
    element.ID = new_id
    element.loc_name = branch.name
    element.fold_id = fold_id

    bus_voltage_kv: float = get_bus_voltage_for_branch(branch.bus_from, branch.bus_to)
    z_pu: float = math.sqrt(float(branch.R) * float(branch.R) + float(branch.X) * float(branch.X))

    element.ucn = bus_voltage_kv
    element.Sn = float(sbase_mva)
    element.uk = 100.0 * z_pu
    element.Pcu = float(branch.R) * float(sbase_mva) * 1000.0
    element.outserv = 0 if branch.get_active_at(t, scn_idx=scn_idx) else 1

    return element


def convert_switch_to_dgs_type(
        switch: dev.Switch,
        new_id: str,
        fold_id: str,
        sbase_mva: float,
        t: int | None,
        scn_idx: int,
) -> TypSwitch:
    """
    Convert a VeraGrid switch electrical data into a DGS ``TypSwitch``.

    :param switch: VeraGrid switch
    :param new_id: DGS type ID
    :param fold_id: Parent folder ID
    :param sbase_mva: Circuit base power in MVA
    :param t: Optional time index
    :return: DGS switch type
    """
    typ_switch = TypSwitch()
    typ_switch.ID = new_id
    typ_switch.loc_name = f"{switch.name} type"
    typ_switch.fold_id = fold_id

    bus_voltage_kv: float = get_bus_voltage_for_branch(switch.bus_from, switch.bus_to)
    zbase: float
    if bus_voltage_kv > 0.0:
        zbase = (bus_voltage_kv * bus_voltage_kv) / float(sbase_mva)
    else:
        zbase = 0.0

    if zbase > 0.0:
        typ_switch.Ron = float(switch.R) * zbase
        typ_switch.Xon = float(switch.X) * zbase
    else:
        typ_switch.Ron = 0.0
        typ_switch.Xon = 0.0

    rated_current: float = float(switch.rated_current)
    if rated_current <= 0.0 and bus_voltage_kv > 0.0:
        rated_current = float(switch.get_rate_at(t, scn_idx=scn_idx)) / (SQRT3 * bus_voltage_kv)
    else:
        pass

    typ_switch.InomA = rated_current
    typ_switch.InomB = rated_current
    return typ_switch
