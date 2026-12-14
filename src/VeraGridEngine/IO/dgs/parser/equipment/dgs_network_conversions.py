# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.powerfactorygeneratortechnology import PowerFactoryGeneratorTechnology
from VeraGridEngine.IO.dgs.devices.base.powerfactorylineinstallationtype import PowerFactoryLineInstallationType
from VeraGridEngine.IO.dgs.devices.branches.elmcoup import ElmCoup
from VeraGridEngine.IO.dgs.devices.branches.elmlne import ElmLne
from VeraGridEngine.IO.dgs.devices.branches.elmlnesec import ElmLnesec
from VeraGridEngine.IO.dgs.devices.branches.elmscap import ElmScap
from VeraGridEngine.IO.dgs.devices.branches.elmsind import ElmSind
from VeraGridEngine.IO.dgs.devices.branches.elmtr2 import ElmTr2
from VeraGridEngine.IO.dgs.devices.branches.elmtr3 import ElmTr3
from VeraGridEngine.IO.dgs.devices.branches.elmtr4 import ElmTr4
from VeraGridEngine.IO.dgs.devices.branches.elmzpu import ElmZpu
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.commands.comldf import ComLdf
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.injections.elmlod import ElmLod
from VeraGridEngine.IO.dgs.devices.injections.elmvac import ElmVac
from VeraGridEngine.IO.dgs.devices.substations.elmterm import ElmTerm
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic
from VeraGridEngine.IO.dgs.devices.types.typcon import TypCon
from VeraGridEngine.IO.dgs.devices.types.typlne import TypLne
from VeraGridEngine.IO.dgs.devices.types.typlod import TypLod
from VeraGridEngine.IO.dgs.devices.types.typsind import TypSind
from VeraGridEngine.IO.dgs.devices.types.typswitch import TypSwitch
from VeraGridEngine.IO.dgs.devices.types.typtow import TypTow
from VeraGridEngine.IO.dgs.devices.types.typtr2 import TypTr2
from VeraGridEngine.IO.dgs.devices.types.typtr3 import TypTr3
from VeraGridEngine.IO.dgs.devices.types.typtr4 import TypTr4

import math
import numpy as np
from scipy.interpolate import CubicSpline
from typing import Tuple, Dict, List

from VeraGridEngine.enumerations import SwitchGraphicType, TapChangerTypes, TapModuleControl, WindingType, GeneratorControlMode, StaticGeneratorControlMode, BusGraphicType, ShuntConnectionType

import VeraGridEngine.Devices as dev


from VeraGridEngine.Devices.Branches.wire import Wire
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType, WireInTower

from VeraGridEngine.basic_structures import Logger




from VeraGridEngine.IO.dgs.parser.equipment.dgs_conversion_common import GLOBAL_PHASE_INDEX, apply_cubicle_switch_state
from VeraGridEngine.IO.dgs.parser.equipment.dgs_conversion_common import PhaseMap, is_element_closed_by_cubicle_switches, get_tr3_winding_closed_states, ref_id, get_cubic_phase_names, get_cubic_phases, get_element_phases, stacubic_obj_bus_sort_key, bus_vnom_sort_key, resolve_pointer_dict_value, get_non_empty_name, get_parallel_device_name, get_parallel_device_idtag, get_transformer_tap_changer_type, sanitize_tap_window, apply_branch_tap_state, get_switch_impedance_in_pu, line_section_index_sort_key, get_terminal_ids, get_branch_buses, get_injection_bus

























































def convert_dgs_to_bus(elmterm: ElmTerm,
                       pos_by_objid: Dict[str, Tuple[float, float]]) -> dev.Bus:
    """
    Convert dgs to bus.

    :param elmterm: elmterm parameter.
    :param pos_by_objid: pos_by_objid parameter.
    :return: Function result.
    """
    tid = ref_id(elmterm.ID)
    x, y = pos_by_objid.get(tid, (0.0, 0.0))
    # Preserve a solved DGS snapshot as a numerical seed while keeping the
    # configured voltage target independent from optional measured results.
    measured_voltage_magnitude: float = float(elmterm.m_u)
    measured_voltage_angle_radians: float = math.radians(float(elmterm.m_phiu))
    if int(elmterm.systype or 0) == 1:
        # DC voltage has a signed axis; the negative pole must not become +1 pu.
        if math.isfinite(measured_voltage_magnitude) and measured_voltage_magnitude != 0.0:
            initial_voltage_magnitude: float = abs(measured_voltage_magnitude)
            initial_voltage_angle: float = math.pi if measured_voltage_magnitude < 0.0 else 0.0
        else:
            initial_voltage_magnitude = 1.0
            initial_voltage_angle = math.pi if elmterm.iminus == 1 else 0.0
    elif measured_voltage_magnitude > 0.0 and math.isfinite(measured_voltage_magnitude):
        initial_voltage_magnitude: float = measured_voltage_magnitude
        initial_voltage_angle: float = measured_voltage_angle_radians
    else:
        initial_voltage_magnitude = 1.0
        initial_voltage_angle = 0.0

    bus = dev.Bus(
        name=elmterm.loc_name or f"Bus_{tid}",
        idtag=tid,
        Vnom=float(elmterm.uknom),
        # Alex review required: preserve the native AC/DC domain used to resolve VSC terminals.
        is_dc=(int(elmterm.systype or 0) == 1),
        vmin=0.9,
        vmax=1.1,
        xpos=float(x) * 5,
        ypos=float(-y) * 5,
        active=(int(elmterm.outserv or 0) == 0),
        Vm0=initial_voltage_magnitude,
        Va0=initial_voltage_angle,
        graphic_type=(
            BusGraphicType.BusBar
            if int(elmterm.iUsage or 0) == 0
            else BusGraphicType.Connectivity
        ),
    )

    if int(elmterm.systype or 0) == 1:
        pass
    elif measured_voltage_magnitude > 0.0 and math.isfinite(measured_voltage_magnitude):
        pass
    elif float(elmterm.vtarget) > 0.0:
        bus.Vm0 = float(elmterm.vtarget)
    else:
        pass

    return bus


def convert_dgs_to_sequence_line(typlne: TypLne) -> dev.SequenceLineType:
    """
    Convert dgs to sequence line.

    :param typlne: typlne parameter.
    :return: Function result.
    """
    resistance: float = 0.0 if typlne.rline is None else float(typlne.rline)
    reactance: float = 0.0 if typlne.xline is None else float(typlne.xline)
    susceptance: float = 0.0 if typlne.bline is None else float(typlne.bline)
    capacitance_uf: float = 0.0 if typlne.cline is None else float(typlne.cline)
    nominal_voltage: float = 0.0 if typlne.uline is None else float(typlne.uline)
    rated_current: float = 0.0 if typlne.sline is None else float(typlne.sline)
    elm = dev.SequenceLineType(
        name=typlne.loc_name,
        R=resistance,
        X=reactance,
        B=susceptance,
        CnF=capacitance_uf * 1000.0,
        R0=typlne.rline0,
        X0=typlne.xline0,
        B0=typlne.bline0,
        CnF0=typlne.cline0 * 1000,
        Vnom=nominal_voltage,
        Imax=rated_current,
        use_conductance=capacitance_uf != 0.0,
    )

    return elm


def _get_dgs_line_installation_type(
        typlne: TypLne,
) -> PowerFactoryLineInstallationType:
    """Resolve cable or overhead evidence without guessing a source default.

    Older PowerFactory DGS files declare ``aohl_`` as ``cab`` or ``ohl``.
    Current files declare ``cohl_`` as 0 or 1. When both are present they must
    agree; an absent, invalid, or contradictory declaration remains explicit
    uncertainty and cannot authorize creation of a physical cable asset.

    :param typlne: Parsed PowerFactory line type.
    :return: Resolved installation classification.
    """
    legacy_declared: bool = typlne.aohl_declared
    legacy_valid: bool = not legacy_declared
    legacy_type: PowerFactoryLineInstallationType = (
        PowerFactoryLineInstallationType.Unknown
    )
    if legacy_declared:
        if typlne.aohl_ is None:
            legacy_valid = False
        else:
            legacy_code: str = str(typlne.aohl_).strip().lower()
            if legacy_code == 'cab':
                legacy_type = PowerFactoryLineInstallationType.Cable
                legacy_valid = True
            else:
                if legacy_code == 'ohl':
                    legacy_type = PowerFactoryLineInstallationType.Overhead
                    legacy_valid = True
                else:
                    legacy_valid = False
    else:
        pass

    current_declared: bool = typlne.cohl_declared
    current_valid: bool = not current_declared
    current_type: PowerFactoryLineInstallationType = (
        PowerFactoryLineInstallationType.Unknown
    )
    if current_declared:
        if typlne.cohl_ is None:
            current_valid = False
        else:
            current_code: int = int(typlne.cohl_)
            if current_code == 0:
                current_type = PowerFactoryLineInstallationType.Cable
                current_valid = True
            else:
                if current_code == 1:
                    current_type = PowerFactoryLineInstallationType.Overhead
                    current_valid = True
                else:
                    current_valid = False
    else:
        pass

    # A malformed declared field is source ambiguity even if the other field
    # happens to look usable. Silently ignoring it could hide an edited file.
    has_invalid_declaration: bool = not legacy_valid or not current_valid
    if has_invalid_declaration:
        result = PowerFactoryLineInstallationType.Unknown
    else:
        if legacy_declared and current_declared:
            if legacy_type == current_type:
                result = legacy_type
            else:
                result = PowerFactoryLineInstallationType.Conflict
        else:
            if legacy_declared:
                result = legacy_type
            else:
                if current_declared:
                    result = current_type
                else:
                    result = PowerFactoryLineInstallationType.Unknown
    return result


def convert_dgs_to_dc_cable_type(typlne: TypLne,
                                 logger: Logger) -> dev.UndergroundLineType | None:
    """
    Convert one physically complete PowerFactory DC cable declaration.

    Reactance is converted to frequency-neutral inductance. PowerFactory can
    export capacitance directly or as susceptance at the nominal frequency;
    direct capacitance is canonical when both representations are available.
    A type with missing or zero energy data is not materialized because those
    parser values do not prove that the physical cable has zero stored energy.

    :param typlne: PowerFactory line type explicitly marked as a DC cable.
    :param logger: Import logger receiving the resistive-fallback warning.
    :return: Physical DC cable type, or ``None`` when evidence is incomplete.
    """
    installation_type: PowerFactoryLineInstallationType = (
        _get_dgs_line_installation_type(typlne=typlne)
    )
    is_dc_system_type: bool = int(typlne.systp) == 1

    # The electrical system code and the physical installation code answer
    # different questions. Both must support a DC cable before creating the
    # reusable asset that will later be assigned to DcLine.
    if not is_dc_system_type:
        logger.add_warning(
            msg='Line type is not declared as DC; not creating Cable System',
            device=typlne.loc_name,
            device_class='TypLne',
            device_property='systp',
        )
        return None
    else:
        pass

    if installation_type == PowerFactoryLineInstallationType.Cable:
        pass
    else:
        if installation_type == PowerFactoryLineInstallationType.Overhead:
            logger.add_info(
                msg='DC line type is explicitly overhead; keeping resistive DcLine without a cable template',
                device=typlne.loc_name,
                device_class='TypLne',
                device_property='aohl_/cohl_',
            )
        else:
            if installation_type == PowerFactoryLineInstallationType.Conflict:
                logger.add_warning(
                    msg='DGS line installation fields disagree; not creating Cable System',
                    device=typlne.loc_name,
                    device_class='TypLne',
                    device_property='aohl_/cohl_',
                )
            else:
                logger.add_warning(
                    msg='DGS line type does not explicitly identify a cable; not creating Cable System',
                    device=typlne.loc_name,
                    device_class='TypLne',
                    device_property='aohl_/cohl_',
                )
        return None

    rated_current_source: float | None
    if typlne.sline is not None:
        rated_current_source = float(typlne.sline)
    else:
        if typlne.InomAir is not None:
            rated_current_source = float(typlne.InomAir)
        else:
            rated_current_source = None

    has_required_fields: bool = (
            typlne.uline is not None
            and rated_current_source is not None
            and typlne.rline is not None
            and typlne.xline is not None
            and (typlne.cline is not None or typlne.bline is not None)
            and typlne.frnom is not None
    )
    if has_required_fields:
        nominal_voltage: float = float(typlne.uline)
        rated_current: float = float(rated_current_source)
        resistance_ohm_per_km: float = float(typlne.rline)
        reactance_ohm_per_km: float = float(typlne.xline)
        frequency_hz: float = float(typlne.frnom)

        # The frequency is needed to recover physical inductance and to
        # interpret susceptance when direct capacitance was not exported.
        angular_frequency: float = 2.0 * math.pi * frequency_hz
        if typlne.cline is not None:
            capacitance_uf_per_km: float = float(typlne.cline)

            # Both fields describe the same cable quantity. Keep the physical
            # capacitance and report externally edited or incoherent DGS data.
            if typlne.bline is not None:
                susceptance_us_per_km: float = float(typlne.bline)
                expected_susceptance_us_per_km: float = (
                        angular_frequency * capacitance_uf_per_km
                )
                has_comparable_capacitance_fields: bool = (
                        math.isfinite(capacitance_uf_per_km)
                        and math.isfinite(susceptance_us_per_km)
                        and math.isfinite(expected_susceptance_us_per_km)
                )
                if has_comparable_capacitance_fields:
                    capacitance_fields_match: bool = math.isclose(
                        susceptance_us_per_km,
                        expected_susceptance_us_per_km,
                        rel_tol=1.0e-6,
                        abs_tol=1.0e-9,
                    )
                    if capacitance_fields_match:
                        pass
                    else:
                        logger.add_warning(
                            msg='DC cable capacitance and susceptance are inconsistent; using capacitance',
                            device=typlne.loc_name,
                            device_class='TypLne',
                            value=susceptance_us_per_km,
                            expected_value=expected_susceptance_us_per_km,
                            device_property='bline',
                        )
                else:
                    pass
            else:
                susceptance_us_per_km = 0.0
        else:
            # DGS export definitions may omit cline. In that case bline still
            # carries the same capacitance at the declared nominal frequency.
            susceptance_us_per_km = float(typlne.bline)
            if math.isfinite(angular_frequency) and angular_frequency > 0.0:
                capacitance_uf_per_km = (
                        susceptance_us_per_km / angular_frequency
                )
            else:
                capacitance_uf_per_km = 0.0

        has_valid_values: bool = (
                math.isfinite(nominal_voltage)
                and nominal_voltage > 0.0
                and math.isfinite(rated_current)
                and rated_current >= 0.0
                and math.isfinite(resistance_ohm_per_km)
                and resistance_ohm_per_km >= 0.0
                and math.isfinite(reactance_ohm_per_km)
                and reactance_ohm_per_km > 0.0
                and math.isfinite(capacitance_uf_per_km)
                and capacitance_uf_per_km > 0.0
                and math.isfinite(frequency_hz)
                and frequency_hz > 0.0
        )
    else:
        nominal_voltage = 0.0
        rated_current = 0.0
        resistance_ohm_per_km = 0.0
        reactance_ohm_per_km = 0.0
        susceptance_us_per_km = 0.0
        capacitance_uf_per_km = 0.0
        frequency_hz = 0.0
        angular_frequency = 0.0
        has_valid_values = False

    if has_required_fields and has_valid_values:
        inductance_h_per_km: float = reactance_ohm_per_km / angular_frequency
        capacitance_f_per_km: float = capacitance_uf_per_km * 1.0e-6
        return dev.UndergroundLineType(
            name=typlne.loc_name,
            Vnom=nominal_voltage,
            Imax=rated_current,
            R=resistance_ohm_per_km,
            X=angular_frequency * inductance_h_per_km,
            C=capacitance_f_per_km * 1.0e6,
            B=angular_frequency * capacitance_f_per_km * 1.0e6,
            freq=frequency_hz,
        )
    else:
        logger.add_warning(
            msg='DC cable type lacks complete physical L/C evidence; using resistive DcLine fallback',
            device=typlne.loc_name,
            device_class='TypLne',
            value='X, C or B, and frequency must be present and positive',
        )
        return None


def _get_dc_resistance_pu(source_type: TypLne,
                          length: float,
                          line_voltage: float,
                          base_mva: float) -> float | None:
    """
    Convert the resistive part of one source DC cable type to per unit.

    This helper deliberately consumes only the independently known resistance.
    It does not use missing inductance or capacitance as a reason to discard a
    usable stationary DC branch.

    :param source_type: Parsed PowerFactory line type.
    :param length: Installed cable length in kilometres.
    :param line_voltage: Connected DC bus voltage base in kV.
    :param base_mva: VeraGrid system power base in MVA.
    :return: Total resistance in p.u., or ``None`` when it cannot be derived.
    """
    has_required_values: bool = (
            source_type.rline is not None
            and math.isfinite(float(source_type.rline))
            and float(source_type.rline) >= 0.0
            and math.isfinite(length)
            and length > 0.0
            and math.isfinite(line_voltage)
            and line_voltage > 0.0
            and math.isfinite(base_mva)
            and base_mva > 0.0
    )
    if has_required_values:
        impedance_base: float = line_voltage * line_voltage / base_mva
        return float(source_type.rline) * length / impedance_base
    else:
        return None


def _get_dc_sections_resistance_pu(
        sections: List[ElmLnesec],
        source_line_type_dict: Dict[str, TypLne],
        line_voltage: float,
        base_mva: float,
) -> float | None:
    """
    Sum the independently known resistance of a sectioned DC cable.

    :param sections: Ordered or unordered PowerFactory line sections.
    :param source_line_type_dict: Parsed line types keyed by source pointer.
    :param line_voltage: Connected DC bus voltage base in kV.
    :param base_mva: VeraGrid system power base in MVA.
    :return: Total resistance in p.u., or ``None`` if any section is incomplete.
    """
    total_resistance_pu: float = 0.0
    complete_resistance: bool = True
    section: ElmLnesec
    for section in sections:
        source_type: TypLne | None = resolve_pointer_dict_value(
            key=section.typ_id,
            mapping=source_line_type_dict,
        )
        if source_type is not None:
            section_resistance_pu: float | None = _get_dc_resistance_pu(
                source_type=source_type,
                length=float(section.dline),
                line_voltage=line_voltage,
                base_mva=base_mva,
            )
            if section_resistance_pu is not None:
                total_resistance_pu += section_resistance_pu
            else:
                complete_resistance = False
        else:
            complete_resistance = False

    if complete_resistance:
        return total_resistance_pu
    else:
        return None


def _bundle_offsets(n_sub: int, spacing_m: float) -> List[Tuple[float, float]]:
    """
    Bundle offsets.

    :param n_sub: n_sub parameter.
    :param spacing_m: spacing_m parameter.
    :return: Function result.
    """
    if n_sub <= 1:
        default_offsets: List[Tuple[float, float]] = list()
        default_offsets.append((0.0, 0.0))
        return default_offsets
    else:
        pass
    if spacing_m <= 0.0:
        default_offsets = list()
        default_offsets.append((0.0, 0.0))
        return default_offsets
    else:
        pass

    # Radius of the circumcircle for a regular n-gon with side length = spacing.
    # r = s / (2*sin(pi/n))
    radius = spacing_m / (2.0 * math.sin(math.pi / float(n_sub)))

    offsets: List[Tuple[float, float]] = list()
    for k in range(n_sub):
        ang = 2.0 * math.pi * float(k) / float(n_sub)
        dx = radius * math.cos(ang)
        dy = radius * math.sin(ang)
        offsets.append((dx, dy))

    return offsets


def convert_dgs_to_wire(typcon: TypCon) -> Wire:
    """
    Convert dgs to wire.

    :param typcon: typcon parameter.
    :return: Function result.
    """
    tid = ref_id(typcon.ID)
    if typcon.loc_name is not None and str(typcon.loc_name).strip() != "":
        name = typcon.loc_name
    else:
        name = f"Wire_{tid}"

    # PowerFactory: diatub may be 0/empty for non-tubular conductors.
    diatub = float(typcon.diatub)

    # Conductor Model (Solid or Tubular)
    if typcon.iModel == 1:
        is_tube = True
    else:
        is_tube = False

    # Keep a compact but informative stranding label.
    stranding = f"ncsub={int(typcon.ncsub)}, dsubc={float(typcon.dsubc)}"

    wire = Wire(
        name=name,
        idtag=tid,
        r=float(typcon.rpha),
        max_current=float(typcon.sline),
        stranding=stranding,
        material=str(typcon.mlei),
        diameter=float(typcon.diaco),
        diameter_internal=diatub,
        is_tube=is_tube,
        code=str(typcon.loc_name),
    )

    return wire


def _convert_gearth_us_per_cm_to_resistivity_ohm_m(gearth_us_per_cm: float) -> float:
    """
    Convert gearth us per cm to resistivity ohm m.

    :param gearth_us_per_cm: gearth_us_per_cm parameter.
    :return: Function result.
    """
    # uS/cm -> S/m: 1 uS = 1e-6 S; 1/cm = 100/m
    conductivity_s_per_m = float(gearth_us_per_cm) * 1e-4
    if conductivity_s_per_m <= 0.0:
        return 100.0
    return 1.0 / conductivity_s_per_m


def convert_dgs_to_overhead_line_type_geometrical_parameters(
        typtow: TypTow,
        typcon_by_id: Dict[str, TypCon],
        wire_by_id: Dict[str, Wire],
        default_frequency_hz: float,
        phase_order: List[int] | None = None,
) -> dev.OverheadLineType:
    """
    Convert dgs to overhead line type geometrical parameters.

    :param typtow: typtow parameter.
    :param typcon_by_id: typcon_by_id parameter.
    :param wire_by_id: wire_by_id parameter.
    :param default_frequency_hz: default_frequency_hz parameter.
    :param phase_order: Resolved N/A/B/C phase of each physical conductor.
    :return: Function result.
    """

    tid = ref_id(typtow.ID)
    if typtow.loc_name is not None and str(typtow.loc_name).strip() != "":
        name = typtow.loc_name
    else:
        name = f"Tower_{tid}"

    # Frequency / earth parameters
    if typtow.frnom is not None and float(typtow.frnom) > 0.0:
        freq = float(typtow.frnom)
    else:
        freq = float(default_frequency_hz)

    earth_res = _convert_gearth_us_per_cm_to_resistivity_ohm_m(float(typtow.gearth))

    if typtow.iTransMode not in (0, 3) or (typtow.iTransMode == 3 and typtow.nlcir != 1):
        raise ValueError(f'{name}: unsupported TypTow transposition mode {typtow.iTransMode} '
                         f'with {typtow.nlcir} circuits; export electrical parameters instead.')

    # Determine nominal voltage from referenced conductor types.
    v_candidates: List[float] = list()
    for ptr in typtow.pcond_c:
        if ptr is not None:
            cid = ref_id(ptr)
            if cid is not None:
                tc = typcon_by_id.get(cid, None)
                if tc is not None:
                    v_candidates.append(float(tc.uline))

    for ptr in typtow.pcond_e:
        if ptr is not None:
            cid = ref_id(ptr)
            if cid is not None:
                tc = typcon_by_id.get(cid, None)
                if tc is not None:
                    v_candidates.append(float(tc.uline))

    if len(v_candidates) > 0:
        vnom = max(v_candidates)
    else:
        vnom = 0.0

    ohl_type = OverheadLineType(
        name=name,
        idtag=tid,
        Vnom=vnom,
        earth_resistivity=earth_res,
        frequency=freq,
        transposed=typtow.iTransMode == 3,
    )

    # Earth wires (phase 0)
    for ew_idx, ptr in enumerate(typtow.pcond_e):
        if ptr is not None:
            cid = ref_id(ptr)
            if cid is not None:
                wire = wire_by_id.get(cid, None)
                tc = typcon_by_id.get(cid, None)
                if wire is not None and tc is not None:
                    if ew_idx < len(typtow.xy_e) and len(typtow.xy_e[ew_idx]) >= 2:
                        x0 = float(typtow.xy_e[ew_idx][0])
                        y0 = float(typtow.xy_e[ew_idx][1])
                    else:
                        x0 = 0.0
                        y0 = 0.0

                    offsets = _bundle_offsets(n_sub=int(tc.ncsub), spacing_m=float(tc.dsubc))
                    for dx, dy in offsets:
                        ohl_type.wires_in_tower.append(WireInTower(wire=wire, xpos=x0 + dx, ypos=y0 + dy, phase=0))
                else:
                    pass
            else:
                pass
        else:
            pass

    # Phase wires per circuit. TypTow.xy_c always reserves coordinates for
    # three conductors, but nphas states how many of them actually exist.
    # Expected xy_c row format: [xA, xB, xC, yA, yB, yC]
    phase_cursor = 0
    for c_idx, ptr in enumerate(typtow.pcond_c):
        if c_idx < len(typtow.nphas):
            phase_count = int(typtow.nphas[c_idx])
        else:
            phase_count = 3
        phase_count = max(0, min(phase_count, 3))

        base_phase = 3 * int(c_idx)  # circuit 0 -> phases 1, 2, 3
        circuit_phases: List[int] = []
        for conductor_idx in range(phase_count):
            if phase_order is not None and phase_cursor < len(phase_order):
                circuit_phases.append(phase_order[phase_cursor])
            else:
                circuit_phases.append(base_phase + conductor_idx + 1)
            phase_cursor += 1

        if ptr is not None:

            cid = ref_id(ptr)
            if cid is not None:
                wire = wire_by_id.get(cid, None)
                tc = typcon_by_id.get(cid, None)
                if wire is not None and tc is not None:
                    if c_idx < len(typtow.xy_c) and len(typtow.xy_c[c_idx]) >= 6:
                        row = typtow.xy_c[c_idx]
                        xA, xB, xC = float(row[0]), float(row[1]), float(row[2])
                        yA, yB, yC = float(row[3]), float(row[4]), float(row[5])
                    else:
                        xA, xB, xC = 0.0, 0.0, 0.0
                        yA, yB, yC = 0.0, 0.0, 0.0

                    offsets = _bundle_offsets(n_sub=int(tc.ncsub), spacing_m=float(tc.dsubc))

                    x_positions = (xA, xB, xC)
                    y_positions = (yA, yB, yC)
                    for conductor_idx, phase in enumerate(circuit_phases):
                        for dx, dy in offsets:
                            ohl_type.wires_in_tower.append(
                                WireInTower(
                                    wire=wire,
                                    xpos=x_positions[conductor_idx] + dx,
                                    ypos=y_positions[conductor_idx] + dy,
                                    phase=phase,
                                )
                            )
                else:
                    pass
            else:
                pass
        else:
            pass

    return ohl_type


def convert_dgs_to_overhead_line_type_electrical_parameters(
        typtow: TypTow,
        typcon_by_id: Dict[str, TypCon],
        wire_by_id: Dict[str, Wire],
        default_frequency_hz: float,
) -> dev.SequenceLineType:
    """
    Convert dgs to overhead line type electrical parameters.

    :param typtow: typtow parameter.
    :param typcon_by_id: typcon_by_id parameter.
    :param wire_by_id: wire_by_id parameter.
    :param default_frequency_hz: default_frequency_hz parameter.
    :return: Function result.
    """

    tid = ref_id(typtow.ID)
    if typtow.loc_name is not None and str(typtow.loc_name).strip() != "":
        name = typtow.loc_name
    else:
        name = f"Tower_{tid}"

    # Frequency / earth parameters
    if typtow.frnom is not None and float(typtow.frnom) > 0.0:
        freq = float(typtow.frnom)
    else:
        freq = float(default_frequency_hz)

    earth_res = _convert_gearth_us_per_cm_to_resistivity_ohm_m(float(typtow.gearth))

    # Determine nominal voltage from referenced conductor types.
    v_candidates: List[float] = list()
    for ptr in typtow.pcond_c:
        if ptr is not None:
            cid = ref_id(ptr)
            if cid is not None:
                tc = typcon_by_id.get(cid, None)
                if tc is not None:
                    v_candidates.append(float(tc.uline))

    for ptr in typtow.pcond_e:
        if ptr is not None:
            cid = ref_id(ptr)
            if cid is not None:
                tc = typcon_by_id.get(cid, None)
                if tc is not None:
                    v_candidates.append(float(tc.uline))

    if len(v_candidates) > 0:
        vnom = max(v_candidates)
    else:
        vnom = 0.0

    ohl_type = dev.SequenceLineType(
        name=name,
        idtag=tid,
        Vnom=vnom,
        R=typtow.R_c1[0][0],
        R0=typtow.R_c0[0][0],
        X=typtow.X_c1[0][0],
        X0=typtow.X_c0[0][0],
    )

    return ohl_type


def _convert_pf_tr2_connection(code: str) -> WindingType | None:
    """
    Convert pf tr2 connection.

    :param code: code parameter.
    :return: Function result.
    """
    if code is None:
        return None

    c = str(code).strip().upper()
    if c == "":
        return None

    # Common PowerFactory 2-char winding codes in DGS: Y, YN, D, Z, ZN
    conversion_dict: Dict[str, WindingType] = {
        "D": WindingType.Delta,
        "Y": WindingType.NeutralStar,
        "YN": WindingType.GroundedStar,
        "Z": WindingType.FloatingZigZag,
        "ZN": WindingType.NeutralZigZag,
    }

    if c in conversion_dict:
        return conversion_dict[c]
    elif c.startswith("Y"):
        # Defensive fallback: any "Y*" treated as star (prefer grounded if it contains N)
        if "N" in c:
            return WindingType.GroundedStar
        return WindingType.NeutralStar
    else:
        return None


def get_tap_dependent_impedance_factors(typtr2: TypTr2, total_positions: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    Get the resistance and reactance multipliers of every tap position of a two-winding transformer type.

    PowerFactory interpolates uk and the copper losses between the minimum, neutral and maximum positions with
    splines (TechRef 2-W Transformer 2.2.1.4); the natural cubic spline through those three points reproduces its
    load-flow results. Without tap-dependent impedance every factor is 1.

    :param typtr2: Transformer type.
    :param total_positions: Number of positions of the tap changer, the first one being ntpmn.
    :return: Resistance and reactance factors by position, relative to the neutral impedance.
    """
    correction_real: np.ndarray = np.ones(total_positions)
    correction_imag: np.ndarray = np.ones(total_positions)
    positions: List[float] = [float(typtr2.ntpmn), float(typtr2.nntap0), float(typtr2.ntpmx)]
    uk_values: List[float] = [float(typtr2.uktmn), float(typtr2.uktr), float(typtr2.uktmx)]
    pcu_values: List[float] = [float(typtr2.pcutmn), float(typtr2.pcutr), float(typtr2.pcutmx)]
    data_is_valid: bool = (int(typtr2.itapzdep) == 1 and float(typtr2.strn) > 0.0
                           and positions[0] < positions[1] < positions[2]
                           and min(uk_values) > 0.0 and min(pcu_values) >= 0.0)
    if data_is_valid:
        tap: np.ndarray = float(typtr2.ntpmn) + np.arange(total_positions, dtype=float)
        uk: np.ndarray = CubicSpline(positions, uk_values, bc_type="natural")(tap)
        # the spline may undershoot between two points; copper losses cannot be negative
        pcu: np.ndarray = np.maximum(CubicSpline(positions, pcu_values, bc_type="natural")(tap), 0.0)
        # r in percent of the rated impedance: pcu [kW] / (10 * strn [MVA])
        r_neutral: float = float(typtr2.pcutr) / (10.0 * float(typtr2.strn))
        r_tap: np.ndarray = pcu / (10.0 * float(typtr2.strn))
        x_neutral: float = float(np.sqrt(max(float(typtr2.uktr) ** 2 - r_neutral ** 2, 0.0)))
        x_tap: np.ndarray = np.sqrt(np.maximum(uk * uk - r_tap * r_tap, 0.0))
        if r_neutral > 0.0:
            correction_real = r_tap / r_neutral
        else:
            pass
        if x_neutral > 0.0:
            correction_imag = x_tap / x_neutral
        else:
            pass
    else:
        pass
    return correction_real, correction_imag


def convert_dgs_to_transformer_type(typtr2: TypTr2) -> dev.TransformerType:
    """
    Convert dgs to transformer type.

    :param typtr2: typtr2 parameter.
    :return: Function result.
    """
    tpe = dev.TransformerType(hv_nominal_voltage=float(typtr2.utrn_h),
                              lv_nominal_voltage=float(typtr2.utrn_l),
                              nominal_power=float(typtr2.strn),
                              copper_losses=float(typtr2.pcutr),
                              iron_losses=float(typtr2.pfe),
                              no_load_current=float(typtr2.curmg),
                              short_circuit_voltage=float(typtr2.uktr),
                              gr_hv1=0.5,
                              gx_hv1=0.5,
                              total_positions=max(1, int(typtr2.ntpmx) - int(typtr2.ntpmn) + 1),
                              neutral_position=max(0, int(typtr2.nntap0) - int(typtr2.ntpmn)),
                              dV=float(typtr2.dutap) / 100.0,
                              asymmetry_angle=float(typtr2.phitr),
                              tc_type=get_transformer_tap_changer_type(typtr2=typtr2),
                              name=typtr2.loc_name)

    conn_hv = _convert_pf_tr2_connection(typtr2.tr2cn_h)
    conn_lv = _convert_pf_tr2_connection(typtr2.tr2cn_l)

    if conn_hv is not None:
        tpe.conn_hv = conn_hv

    if conn_lv is not None:
        tpe.conn_lv = conn_lv
    else:
        pass

    vector_group_number = int(round(float(typtr2.nt2ag))) % 12
    tpe.vector_group_number = vector_group_number

    return tpe


def _order_hv_lv(bus_a: dev.Bus, bus_b: dev.Bus, logger: Logger, tr_name: str) -> Tuple[dev.Bus, dev.Bus]:
    """
    Order hv lv.

    :param bus_a: bus_a parameter.
    :param bus_b: bus_b parameter.
    :param logger: logger parameter.
    :param tr_name: tr_name parameter.
    :return: Function result.
    """
    va = float(bus_a.Vnom)
    vb = float(bus_b.Vnom)

    if va == 0.0 or vb == 0.0:
        logger.add_warning(f"Transformer '{tr_name}': one or both buses have Vnom=0.0 (va={va}, vb={vb}).")
        return bus_a, bus_b

    if va > vb:
        return bus_a, bus_b
    if vb > va:
        return bus_b, bus_a

    # Equal-Vnom transformers: HV/LV is ambiguous.
    # Use deterministic lexical ordering by bus name to keep import orientation stable.
    name_a: str = str(bus_a.name or "").strip()
    name_b: str = str(bus_b.name or "").strip()

    if name_a != "" and name_b != "":
        if name_a <= name_b:
            logger.add_warning(
                f"Transformer '{tr_name}': HV/LV ambiguous (equal Vnom={va}). Ordered lexically by bus name."
            )
            return bus_a, bus_b
        else:
            logger.add_warning(
                f"Transformer '{tr_name}': HV/LV ambiguous (equal Vnom={va}). Ordered lexically by bus name."
            )
            return bus_b, bus_a
    else:
        pass

    logger.add_warning(f"Transformer '{tr_name}': HV/LV ambiguous (equal Vnom={va}). Keeping original order.")
    return bus_a, bus_b


def _order_hv_mv_lv(bus_a: dev.Bus, bus_b: dev.Bus, bus_c: dev.Bus, logger: Logger, tr_name: str) -> Tuple[
    dev.Bus, dev.Bus, dev.Bus]:
    """
    Order hv mv lv.

    :param bus_a: bus_a parameter.
    :param bus_b: bus_b parameter.
    :param bus_c: bus_c parameter.
    :param logger: logger parameter.
    :param tr_name: tr_name parameter.
    :return: Function result.
    """
    va = float(bus_a.Vnom)
    vb = float(bus_b.Vnom)
    vc = float(bus_c.Vnom)

    if va == 0.0 or vb == 0.0 or vc == 0.0:
        logger.add_warning(
            f"one or more buses have Vnom=0.0",
            device=tr_name,
            device_class="Transformer3W",
            value=f"(va={va}, vb={vb}, vc={vc})"
        )

        return bus_a, bus_b, bus_c

    buses: List[dev.Bus] = list()
    buses.append(bus_a)
    buses.append(bus_b)
    buses.append(bus_c)
    buses_sorted: List[dev.Bus] = sorted(buses, key=bus_vnom_sort_key, reverse=True)

    v0 = float(buses_sorted[0].Vnom)
    v1 = float(buses_sorted[1].Vnom)
    v2 = float(buses_sorted[2].Vnom)

    if v0 == v1 or v1 == v2:
        logger.add_warning(
            f"HV/MV/LV ambiguous, keeping Vnom-based ordering ",
            device=tr_name,
            device_class="Transformer3W",
            value=f"(va={va}, vb={vb}, vc={vc})"
        )

    return buses_sorted[0], buses_sorted[1], buses_sorted[2]


def _order_tr4(bus_a: dev.Bus,
               bus_b: dev.Bus,
               bus_c: dev.Bus,
               bus_d: dev.Bus,
               logger: Logger,
               tr_name: str) -> Tuple[dev.Bus, dev.Bus, dev.Bus, dev.Bus, List[int]]:
    """
    Order tr4 buses by voltage and return the original DGS-side indices.

    DGS-side indices:
    0 = h0
    1 = l1
    2 = l2
    3 = l3

    :param bus_a: First DGS-side bus.
    :param bus_b: Second DGS-side bus.
    :param bus_c: Third DGS-side bus.
    :param bus_d: Fourth DGS-side bus.
    :param logger: Logger.
    :param tr_name: Transformer name.
    :return: Ordered buses plus original DGS-side indices.
    """
    va: float = float(bus_a.Vnom)
    vb: float = float(bus_b.Vnom)
    vc: float = float(bus_c.Vnom)
    vd: float = float(bus_d.Vnom)

    if va == 0.0 or vb == 0.0 or vc == 0.0 or vd == 0.0:
        logger.add_warning(
            f"one or more buses have Vnom=0.0",
            device=tr_name,
            device_class="Transformer4W",
            value=f"(va={va}, vb={vb}, vc={vc}, vd={vd})"
        )

        return bus_a, bus_b, bus_c, bus_d, [0, 1, 2, 3]
    else:
        pass

    indexed_buses: List[Tuple[dev.Bus, int]] = list()
    indexed_buses.append((bus_a, 0))
    indexed_buses.append((bus_b, 1))
    indexed_buses.append((bus_c, 2))
    indexed_buses.append((bus_d, 3))

    indexed_buses_sorted: List[Tuple[dev.Bus, int]] = sorted(
        indexed_buses,
        key=lambda item: float(item[0].Vnom),
        reverse=True
    )

    v0: float = float(indexed_buses_sorted[0][0].Vnom)
    v1: float = float(indexed_buses_sorted[1][0].Vnom)
    v2: float = float(indexed_buses_sorted[2][0].Vnom)
    v3: float = float(indexed_buses_sorted[3][0].Vnom)

    if v0 == v1 or v1 == v2 or v2 == v3:
        logger.add_warning(
            f"HV/LV1/LV2/LV3 ambiguous, keeping Vnom-based ordering",
            device=tr_name,
            device_class="Transformer4W",
            value=f"(va={va}, vb={vb}, vc={vc}, vd={vd})"
        )
    else:
        pass

    ordered_original_indices: List[int] = list()
    ordered_original_indices.append(indexed_buses_sorted[0][1])
    ordered_original_indices.append(indexed_buses_sorted[1][1])
    ordered_original_indices.append(indexed_buses_sorted[2][1])
    ordered_original_indices.append(indexed_buses_sorted[3][1])

    return (
        indexed_buses_sorted[0][0],
        indexed_buses_sorted[1][0],
        indexed_buses_sorted[2][0],
        indexed_buses_sorted[3][0],
        ordered_original_indices,
    )


def _apply_tr3_winding_connection_data(
        winding: dev.Winding,
        pf_connection_code: str,
        pf_vector_group_angle: float,
) -> None:
    """
    Apply tr3 winding connection data.

    :param winding: winding parameter.
    :param pf_connection_code: pf_connection_code parameter.
    :param pf_vector_group_angle: pf_vector_group_angle parameter.
    :return: Function result.
    """
    external_connection = _convert_pf_tr2_connection(code=pf_connection_code)
    if external_connection is not None:
        # These branches run from the physical terminal to the internal star.
        winding.conn_f = (WindingType.FloatingStar if pf_connection_code.strip().upper() == 'Y'
                          else external_connection)
        winding.conn_t = WindingType.GroundedStar
    else:
        pass

    winding.vector_group_number = int(round(float(pf_vector_group_angle))) % 12


def _apply_tr3_winding_tap_data(
        winding: dev.Winding,
        current_position: int,
        neutral_position: int,
        minimum_position: int,
        maximum_position: int,
        step_percent: float,
        phase_angle_deg: float,
) -> None:
    """
    Apply tr3 winding tap data.

    :param winding: winding parameter.
    :param current_position: current_position parameter.
    :param neutral_position: neutral_position parameter.
    :param minimum_position: minimum_position parameter.
    :param maximum_position: maximum_position parameter.
    :param step_percent: step_percent parameter.
    :param phase_angle_deg: phase_angle_deg parameter.
    :return: Function result.
    """
    total_positions = int(maximum_position) - int(minimum_position) + 1
    if total_positions <= 0:
        return
    else:
        pass

    tc_type = TapChangerTypes.VoltageRegulation
    if abs(float(phase_angle_deg)) > 1e-12:
        tc_type = TapChangerTypes.Symmetrical
        if abs(abs(float(phase_angle_deg)) % 180.0 - 90.0) < 1e-6:
            tc_type = TapChangerTypes.Asymmetrical
        else:
            pass
    else:
        pass

    winding.tap_changer.total_positions = int(total_positions)
    winding.tap_changer.neutral_position = max(0, int(neutral_position) - int(minimum_position))
    winding.tap_changer.dV = float(step_percent) / 100.0
    winding.tap_changer.asymmetry_angle = float(phase_angle_deg)
    winding.tap_changer.tc_type = tc_type

    tap_position = int(current_position) - int(minimum_position)
    if tap_position < 0:
        tap_position = 0
    else:
        pass
    if tap_position >= winding.tap_changer.total_positions:
        tap_position = winding.tap_changer.total_positions - 1
    else:
        pass
    winding.tap_changer.tap_position = tap_position

    fallback_tap: float = winding.tap_changer.get_tap_module()
    fallback_tap_min: float = winding.tap_changer.get_tap_module_min()
    fallback_tap_max: float = winding.tap_changer.get_tap_module_max()

    if tc_type == TapChangerTypes.VoltageRegulation:
        step = float(step_percent) / 100.0
        tap = 1.0 + (int(current_position) - int(neutral_position)) * step
        tap_min = 1.0 + (int(minimum_position) - int(neutral_position)) * step
        tap_max = 1.0 + (int(maximum_position) - int(neutral_position)) * step

        tap, tap_min, tap_max = sanitize_tap_window(
            tap_value=tap,
            tap_min_value=tap_min,
            tap_max_value=tap_max,
            fallback_tap_value=fallback_tap,
            fallback_tap_min_value=fallback_tap_min,
            fallback_tap_max_value=fallback_tap_max,
        )

        apply_branch_tap_state(
            branch=winding,
            tap_value=tap,
            tap_phase=0.0,
            tap_min_value=tap_min,
            tap_max_value=tap_max,
            tap_phase_min=0.0,
            tap_phase_max=0.0,
        )
    else:
        tap_value, tap_min_value, tap_max_value = sanitize_tap_window(
            tap_value=fallback_tap,
            tap_min_value=fallback_tap_min,
            tap_max_value=fallback_tap_max,
            fallback_tap_value=fallback_tap,
            fallback_tap_min_value=fallback_tap_min,
            fallback_tap_max_value=fallback_tap_max,
        )

        apply_branch_tap_state(
            branch=winding,
            tap_value=tap_value,
            tap_phase=winding.tap_changer.get_tap_phase(),
            tap_min_value=tap_min_value,
            tap_max_value=tap_max_value,
            tap_phase_min=winding.tap_changer.get_tap_phase_min(),
            tap_phase_max=winding.tap_changer.get_tap_phase_max(),
        )

    # Keep the type impedance on its nominal base. PowerFactory refers each
    # winding impedance through the selected tap, so install that conversion
    # as a per-position factor in the existing branch admittance compiler.
    tap_modules: np.ndarray
    if tc_type == TapChangerTypes.VoltageRegulation:
        tap_steps: np.ndarray = np.arange(total_positions, dtype=float)
        tap_modules = 1.0 + (tap_steps + minimum_position - neutral_position) * float(step_percent) / 100.0
    else:
        tap_modules = winding.tap_changer.tap_modules_array.copy()
    if np.all(np.isfinite(tap_modules)) and np.all(tap_modules > 0.0):
        impedance_factors: np.ndarray = 1.0 / (tap_modules * tap_modules)
        winding.tap_changer.set_impedance_correction_values(
            correction_real=impedance_factors,
            correction_imag=impedance_factors,
        )
    else:
        pass


def _fill_tr4w_simple_values(trafo4w: dev.TransformerNW,
                             nominal_voltages: Tuple[float, float, float, float],
                             nominal_powers: Tuple[float, float, float, float],
                             short_circuit_voltages: Tuple[float, float, float, float],
                             copper_losses: Tuple[float, float, float, float],
                             Pfe: float,
                             I0: float,
                             Sbase: float) -> None:
    """
    Fill four-winding transformer values from simplified per-winding input data.

    :param trafo4w: Four-winding transformer.
    :param nominal_voltages: DGS-side voltages in h0, l1, l2, l3 order.
    :param nominal_powers: DGS-side powers in h0, l1, l2, l3 order.
    :param short_circuit_voltages: DGS-side short-circuit voltages in h0, l1, l2, l3 order.
    :param copper_losses: DGS-side copper losses in h0, l1, l2, l3 order.
    :param ordered_original_indices: Mapping from transformer winding order to original DGS-side order.
    :param Pfe: Shared iron-core losses in kW.
    :param I0: Shared no-load current in percent.
    :param Sbase: System base power in MVA.
    :return: None.
    """

    for winding_index in range(4):
        winding: dev.Winding = trafo4w.windings[winding_index]

        winding.HV = nominal_voltages[winding_index]
        winding.LV = 1.0

        winding.Sn = nominal_powers[winding_index]
        winding.rate = nominal_powers[winding_index]
        winding.design_rate = nominal_powers[winding_index]

        winding.Pcu = copper_losses[winding_index]
        winding.Vsc = short_circuit_voltages[winding_index]

    trafo4w.Pfe = Pfe
    trafo4w.I0 = I0

    trafo4w.recalculate_windings_from_definition(Sbase=Sbase)


def _tr4w_pairwise_impedance(
        uk: float,
        pcu: float,
        Sr_a: float,
        Sr_b: float,
        Sr_hv: float,
) -> complex:
    """
    Compute the pairwise short-circuit impedance in p.u. on ``Sr_hv`` base.

    :param uk: Short-circuit voltage in percent.
    :param pcu: Copper losses in kW.
    :param Sr_a: First winding rated power in MVA.
    :param Sr_b: Second winding rated power in MVA.
    :param Sr_hv: High-voltage reference base power in MVA.
    :return: Pairwise short-circuit impedance in p.u.
    """
    Sr_pair: float = min(Sr_a, Sr_b)
    z_abs: float = (uk / 100.0) * (Sr_hv / Sr_pair)
    zr: float = (pcu / 1000.0) * (Sr_hv / (Sr_pair ** 2))
    zi_squared: float = z_abs ** 2 - zr ** 2

    if zi_squared < 0.0:
        zi: float = 0.0
    else:
        zi = math.sqrt(zi_squared)

    return complex(zr, zi)


def _parallel_impedance(z_a: complex, z_b: complex) -> complex:
    """
    Compute the parallel combination of two complex impedances.

    :param z_a: First complex impedance.
    :param z_b: Second complex impedance.
    :return: Parallel equivalent impedance.
    """
    if abs(z_a + z_b) < 1e-12:
        return complex(0.0, 0.0)
    else:
        return (z_a * z_b) / (z_a + z_b)


def _fill_tr4w_complete_values(
        trafo4w: dev.TransformerNW, V_h0: float, V_l1: float, V_l2: float, V_l3: float,
        Sn_h0: float, Sn_l1: float, Sn_l2: float, Sn_l3: float, Vsc_h0l1: float,
        Vsc_h0l2: float, Vsc_h0l3: float, Vsc_l1l2: float, Vsc_l1l3: float,
        Vsc_l2l3: float, Pcu_h0l1: float, Pcu_h0l2: float, Pcu_h0l3: float,
        Pcu_l1l2: float, Pcu_l1l3: float, Pcu_l2l3: float, Pfe: float,
        I0: float = 0.5, Sbase: float = 100,
) -> None:
    """
    Fill four-winding transformer values from simplified per-winding input data.

    :param trafo4w: Four-winding transformer.
    :param nominal_voltages: DGS-side voltages in h0, l1, l2, l3 order.
    :param nominal_powers: DGS-side powers in h0, l1, l2, l3 order.
    :param short_circuit_voltages: DGS-side short-circuit voltages in h0, l1, l2, l3 order.
    :param copper_losses: DGS-side copper losses in h0, l1, l2, l3 order.
    :param ordered_original_indices: Mapping from transformer winding order to original DGS-side order.
    :param Pfe: Shared iron-core losses in kW.
    :param I0: Shared no-load current in percent.
    :param Sbase: System base power in MVA.
    :return: None.
    """
    Sr_hv = Sn_h0

    # Pairwise impedances
    z_h0l1 = _tr4w_pairwise_impedance(
        uk=Vsc_h0l1,
        pcu=Pcu_h0l1,
        Sr_a=Sn_h0,
        Sr_b=Sn_l1,
        Sr_hv=Sr_hv,
    )

    z_h0l2 = _tr4w_pairwise_impedance(
        uk=Vsc_h0l2,
        pcu=Pcu_h0l2,
        Sr_a=Sn_h0,
        Sr_b=Sn_l2,
        Sr_hv=Sr_hv,
    )

    z_h0l3 = _tr4w_pairwise_impedance(
        uk=Vsc_h0l3,
        pcu=Pcu_h0l3,
        Sr_a=Sn_h0,
        Sr_b=Sn_l3,
        Sr_hv=Sr_hv,
    )

    z_l1l2 = _tr4w_pairwise_impedance(
        uk=Vsc_l1l2,
        pcu=Pcu_l1l2,
        Sr_a=Sn_l1,
        Sr_b=Sn_l2,
        Sr_hv=Sr_hv,
    )

    z_l1l3 = _tr4w_pairwise_impedance(
        uk=Vsc_l1l3,
        pcu=Pcu_l1l3,
        Sr_a=Sn_l1,
        Sr_b=Sn_l3,
        Sr_hv=Sr_hv,
    )

    z_l2l3 = _tr4w_pairwise_impedance(
        uk=Vsc_l2l3,
        pcu=Pcu_l2l3,
        Sr_a=Sn_l2,
        Sr_b=Sn_l3,
        Sr_hv=Sr_hv,
    )

    # Equivalent circuit impedances
    k1 = z_h0l2 + z_l1l3 - z_h0l1 - z_l2l3
    k2 = z_h0l2 + z_l1l3 - z_h0l3 - z_l1l2
    k_2 = np.abs(k1 * k2)
    k = math.sqrt(k_2)

    z_internal_i = k1 + k
    z_internal_j = k2 + k

    z_h0 = (z_h0l1 + z_h0l3 - z_l1l3 - k) / 2.0
    z_l1 = (z_h0l1 + z_l1l2 - z_h0l2 - k) / 2.0
    z_l2 = (z_l1l2 + z_l2l3 - z_l1l3 - k) / 2.0
    z_l3 = (z_l2l3 + z_h0l3 - z_h0l2 - k) / 2.0

    # Equivalent internal path impedances
    z_path_l1 = _parallel_impedance(
        z_internal_i,
        2.0 * z_internal_j + z_internal_i,
    )

    z_path_l2 = _parallel_impedance(
        z_internal_i + z_internal_j,
        z_internal_j + z_internal_i,
    )

    z_path_l3 = _parallel_impedance(
        z_internal_j,
        2.0 * z_internal_i + z_internal_j,
    )

    # Add path impedance to each branch impedance
    z_l1 += z_path_l1
    z_l2 += z_path_l2
    z_l3 += z_path_l3

    # Winding-side data in h0, l1, l2, l3 order
    nominal_voltages = [V_h0, V_l1, V_l2, V_l3]
    nominal_powers = [Sn_h0, Sn_l1, Sn_l2, Sn_l3]

    # Use equivalent branch impedances obtained from the complete-input model
    branch_impedances_hv_base = [z_h0, z_l1, z_l2, z_l3]

    # Optional reporting fields, expressed approximately on each winding base
    short_circuit_voltages = []
    copper_losses = []

    for z_branch, Sn_w in zip(branch_impedances_hv_base, nominal_powers):
        # Convert from HV-winding base to each winding rated-power base
        z_winding_base = z_branch * (Sn_w / Sr_hv)

        short_circuit_voltages.append(abs(z_winding_base) * 100.0)
        copper_losses.append(z_winding_base.real * (Sn_w ** 2 / Sn_w) * 1000.0)

    # Assign winding data
    for winding_index in range(4):
        winding: dev.Winding = trafo4w.windings[winding_index]

        z_branch = branch_impedances_hv_base[winding_index]

        # Convert impedance from transformer HV-rated-power base to VeraGrid system base
        z_system_base = z_branch * (Sbase / Sr_hv)

        winding.HV = nominal_voltages[winding_index]
        winding.LV = 1.0

        winding.Sn = nominal_powers[winding_index]
        winding.rate = nominal_powers[winding_index]
        winding.design_rate = nominal_powers[winding_index]

        winding.R = z_system_base.real
        winding.X = z_system_base.imag

        # Negative sequence is normally equal to positive sequence for passive transformer impedances
        winding.R2 = z_system_base.real
        winding.X2 = z_system_base.imag

        winding.Pcu = copper_losses[winding_index]
        winding.Vsc = short_circuit_voltages[winding_index]

    trafo4w.Pfe = Pfe
    trafo4w.I0 = I0


def _apply_tr4_winding_tap_data(
        windings: Tuple[dev.Winding, ...],
        current_positions: Tuple[int, int, int, int],
        neutral_positions: Tuple[int, int, int, int],
        minimum_positions: Tuple[int, int, int, int],
        maximum_positions: Tuple[int, int, int, int],
        step_percents: Tuple[float, float, float, float],
        phase_angle_degs: Tuple[float, float, float, float],
) -> None:
    """
    Apply tr4 winding tap data.

    :param windings: Four transformer windings.
    :param current_positions: Current tap positions for h0, l1, l2 and l3.
    :param neutral_positions: Neutral tap positions for h0, l1, l2 and l3.
    :param minimum_positions: Minimum tap positions for h0, l1, l2 and l3.
    :param maximum_positions: Maximum tap positions for h0, l1, l2 and l3.
    :param step_percents: Tap step percentages for h0, l1, l2 and l3.
    :param phase_angle_degs: Tap phase angles in degrees for h0, l1, l2 and l3.
    :return: None.
    """
    for winding_index in range(4):
        winding: dev.Winding = windings[winding_index]

        current_position: int = current_positions[winding_index]
        neutral_position: int = neutral_positions[winding_index]
        minimum_position: int = minimum_positions[winding_index]
        maximum_position: int = maximum_positions[winding_index]
        step_percent: float = step_percents[winding_index]
        phase_angle_deg: float = phase_angle_degs[winding_index]

        total_positions: int = maximum_position - minimum_position + 1
        if total_positions <= 0:
            pass
        else:
            tc_type: TapChangerTypes = TapChangerTypes.VoltageRegulation
            if abs(phase_angle_deg) > 1e-12:
                tc_type = TapChangerTypes.Symmetrical
                if abs(abs(phase_angle_deg) % 180.0 - 90.0) < 1e-6:
                    tc_type = TapChangerTypes.Asymmetrical
                else:
                    pass
            else:
                pass

            winding.tap_changer.total_positions = total_positions
            winding.tap_changer.neutral_position = max(0, neutral_position - minimum_position)
            winding.tap_changer.dV = step_percent / 100.0
            winding.tap_changer.asymmetry_angle = phase_angle_deg
            winding.tap_changer.tc_type = tc_type

            tap_position: int = current_position - minimum_position
            if tap_position < 0:
                tap_position = 0
            else:
                pass

            if tap_position >= winding.tap_changer.total_positions:
                tap_position = winding.tap_changer.total_positions - 1
            else:
                pass

            winding.tap_changer.tap_position = tap_position

            fallback_tap: float = winding.tap_changer.get_tap_module()
            fallback_tap_min: float = winding.tap_changer.get_tap_module_min()
            fallback_tap_max: float = winding.tap_changer.get_tap_module_max()

            if tc_type == TapChangerTypes.VoltageRegulation:
                step: float = step_percent / 100.0
                tap: float = 1.0 + (current_position - neutral_position) * step
                tap_min: float = 1.0 + (minimum_position - neutral_position) * step
                tap_max: float = 1.0 + (maximum_position - neutral_position) * step

                tap, tap_min, tap_max = sanitize_tap_window(
                    tap_value=tap,
                    tap_min_value=tap_min,
                    tap_max_value=tap_max,
                    fallback_tap_value=fallback_tap,
                    fallback_tap_min_value=fallback_tap_min,
                    fallback_tap_max_value=fallback_tap_max,
                )

                apply_branch_tap_state(
                    branch=winding,
                    tap_value=tap,
                    tap_phase=0.0,
                    tap_min_value=tap_min,
                    tap_max_value=tap_max,
                    tap_phase_min=0.0,
                    tap_phase_max=0.0,
                )
            else:
                tap_value: float
                tap_min_value: float
                tap_max_value: float

                tap_value, tap_min_value, tap_max_value = sanitize_tap_window(
                    tap_value=fallback_tap,
                    tap_min_value=fallback_tap_min,
                    tap_max_value=fallback_tap_max,
                    fallback_tap_value=fallback_tap,
                    fallback_tap_min_value=fallback_tap_min,
                    fallback_tap_max_value=fallback_tap_max,
                )

                apply_branch_tap_state(
                    branch=winding,
                    tap_value=tap_value,
                    tap_phase=winding.tap_changer.get_tap_phase(),
                    tap_min_value=tap_min_value,
                    tap_max_value=tap_max_value,
                    tap_phase_min=winding.tap_changer.get_tap_phase_min(),
                    tap_phase_max=winding.tap_changer.get_tap_phase_max(),
                )


def convert_dgs_to_transformer(tr2: ElmTr2,
                               buses: List[dev.Bus],
                               stacubic_dict: Dict[str, List[int]],
                               templates_dict: Dict[str, dev.TransformerType],
                               typtr2_dict: Dict[str, TypTr2],
                               freq: float,
                               baseMVA: float,
                               logger: Logger,
                               cubics_by_objid: Dict[str, List[StaCubic]],
                               bus_by_term_id: Dict[str, dev.Bus],
                               switch_by_cubic_id: Dict[str, StaSwitch],
                               phase_map: PhaseMap,
                               parallel_index: int = 0,
                               parallel_count: int = 1) -> dev.Transformer2W:
    """
    Convert dgs to transformer.

    :param tr2: tr2 parameter.
    :param buses: buses parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param templates_dict: templates_dict parameter.
    :param typtr2_dict: typtr2_dict parameter.
    :param freq: freq parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """
    template = templates_dict.get(tr2.typ_id, None)
    if template is None:
        template = templates_dict.get(ref_id(tr2.typ_id), None)

    if template is None:
        raise ValueError(f"No template for the transformer {tr2.ID}")

    # Resolve the raw TypTr2 (needed to parse tap settings: step/min/max/neutral)
    typtr2_raw = resolve_pointer_dict_value(key=tr2.typ_id, mapping=typtr2_dict)
    if typtr2_raw is None:
        raise ValueError(f"No raw TypTr2 data for the transformer {tr2.ID}")
    else:
        pass

    # Check connectivity through robust StaCubic.fold_id mapping first (preferred)
    term_ids = get_terminal_ids(element_id=tr2.ID, cubics_by_objid=cubics_by_objid)
    if len(term_ids) != 2:
        # Fall back to legacy check only if terminal mapping is not available
        bus_ids = stacubic_dict.get(ref_id(tr2.ID), None)
        if bus_ids is None:
            raise ValueError(f"No buses for the transformer {tr2.ID}")

        if len(bus_ids) != 2:
            raise ValueError(f"Not exactly 2 buses for the transformer {tr2.ID}")

    bus_from, bus_to = get_branch_buses(elm_id=tr2.ID,
                                        stacubic_dict=stacubic_dict,
                                        buses=buses,
                                        cubics_by_objid=cubics_by_objid,
                                        bus_by_term_id=bus_by_term_id)

    cbs = cubics_by_objid.get(ref_id(tr2.ID), [])
    has_dgs_from_to = (len(cbs) == 2) and ({int(cb.obj_bus) for cb in cbs} == {0, 1})

    if has_dgs_from_to:
        bus_vg_from, bus_vg_to = bus_from, bus_to
    else:
        bus_vg_from, bus_vg_to = _order_hv_lv(bus_a=bus_from, bus_b=bus_to, logger=logger, tr_name=tr2.loc_name)

    transformer_name = get_non_empty_name(tr2.loc_name, f"Transformer_{ref_id(tr2.ID)}")
    transformer_name = get_parallel_device_name(transformer_name, parallel_index, parallel_count)
    transformer_idtag = get_parallel_device_idtag(ref_id(tr2.ID), parallel_index, parallel_count)

    trafo = dev.Transformer2W(bus_from=bus_vg_from,
                              bus_to=bus_vg_to,
                              name=transformer_name,
                              idtag=transformer_idtag,
                              active=not tr2.outserv and is_element_closed_by_cubicle_switches(element_id=tr2.ID,
                                                                                                cubics_by_objid=cubics_by_objid,
                                                                                                switch_by_cubic_id=switch_by_cubic_id), )

    trafo.apply_template(obj=template, Sbase=baseMVA, logger=logger)
    trafo.vector_group_number = int(round(float(typtr2_raw.nt2ag))) % 12
    trafo.rate = float(trafo.rate) * float(tr2.ratfac)

    #   - TypTr2.dutap   : tap step in percent (%)
    #   - TypTr2.nntap0  : neutral position (integer)
    #   - TypTr2.ntpmn   : minimum position (integer)
    #   - TypTr2.ntpmx   : maximum position (integer)
    #   - TypTr2.tap_side: side where the tap-changer is located (typically 0=HV, 1=LV)
    #   - ElmTr2.nntap   : current position (integer)
    #   - TypTr2.tr2cn_h : high voltage side connection
    #   - TypTr2.tr2cn_l : low voltage side connection

    # From-side is the HV-side
    if bus_vg_from.Vnom > bus_vg_to.Vnom:

        # D-D (or Y-Y) Connection (non-auto transformer)
        if typtr2_raw.tr2cn_h == 'D' and typtr2_raw.tr2cn_l == 'D' and tr2.i_auto == 0 and typtr2_raw.nt2ph == 2:

            if tr2.i_eahv == 1:
                trafo.conn_f = WindingType.GroundedStar
            else:
                trafo.conn_f = WindingType.Delta

            if tr2.i_ealv == 1:
                trafo.conn_t = WindingType.GroundedStar
            else:
                trafo.conn_t = WindingType.Delta

        elif typtr2_raw.tr2cn_h == 'Y' and typtr2_raw.tr2cn_l == 'Y' and tr2.i_auto == 0 and typtr2_raw.nt2ph == 2:

            if tr2.i_eahv == 1:
                trafo.conn_f = WindingType.GroundedStar
            else:
                trafo.conn_f = WindingType.Delta

            if tr2.i_ealv == 1:
                trafo.conn_t = WindingType.GroundedStar
            else:
                trafo.conn_t = WindingType.Delta

    # To-side is the HV-side
    else:

        # D-D (or Y-Y) Connection (non-auto transformer)
        if typtr2_raw.tr2cn_h == 'D' and typtr2_raw.tr2cn_l == 'D' and tr2.i_auto == 0 and typtr2_raw.nt2ph == 2:

            if tr2.i_eahv == 1:
                trafo.conn_t = WindingType.GroundedStar
            else:
                trafo.conn_t = WindingType.Delta

            if tr2.i_ealv == 1:
                trafo.conn_f = WindingType.GroundedStar
            else:
                trafo.conn_f = WindingType.Delta

        elif typtr2_raw.tr2cn_h == 'Y' and typtr2_raw.tr2cn_l == 'Y' and tr2.i_auto == 0 and typtr2_raw.nt2ph == 2:

            if tr2.i_eahv == 1:
                trafo.conn_t = WindingType.GroundedStar
            else:
                trafo.conn_t = WindingType.Delta

            if tr2.i_ealv == 1:
                trafo.conn_f = WindingType.GroundedStar
            else:
                trafo.conn_f = WindingType.Delta

    cubicles = cubics_by_objid.get(ref_id(tr2.ID), [])
    cubicles = sorted(cubicles, key=stacubic_obj_bus_sort_key)
    phases = get_element_phases(
        element_id=tr2.ID,
        cubics_by_objid=cubics_by_objid,
        phase_map=phase_map,
    )

    # Keep the previous direct cPhInfo behaviour when no propagated mapping
    # could be built, for example in incomplete legacy DGS exports.
    if len(phases) == 0 and len(cubicles) > 0:
        phases = sorted({
            GLOBAL_PHASE_INDEX[name]
            for name in get_cubic_phase_names(cubicles[0])
            if name in GLOBAL_PHASE_INDEX
        })

    trafo.phases = np.array(phases, dtype=int)

    if int(typtr2_raw.itapch) != 0 and trafo.tap_changer.total_positions > 0:
        # A solved load flow holds the position PowerFactory reached with its
        # discrete band, which is the operating point to reproduce.
        operating_position: int
        if tr2.c_nntap is None:
            operating_position = int(tr2.nntap)
        else:
            operating_position = int(tr2.c_nntap)
        tap_position = operating_position - int(typtr2_raw.ntpmn)
        if tap_position < 0:
            tap_position = 0
        else:
            pass
        if tap_position >= trafo.tap_changer.total_positions:
            tap_position = trafo.tap_changer.total_positions - 1
        else:
            pass

        trafo.tap_changer.tap_position = tap_position

        correction_real: np.ndarray
        correction_imag: np.ndarray
        correction_real, correction_imag = get_tap_dependent_impedance_factors(
            typtr2=typtr2_raw, total_positions=trafo.tap_changer.total_positions)
        if trafo.tap_changer.set_impedance_correction_values(correction_real=correction_real,
                                                             correction_imag=correction_imag):
            pass
        else:
            logger.add_warning(msg="Tap-dependent impedance not applied, the neutral impedance stays",
                               device=trafo.name, value=typtr2_raw.loc_name)

        fallback_tap: float = trafo.tap_changer.get_tap_module()
        fallback_tap_min: float = trafo.tap_changer.get_tap_module_min()
        fallback_tap_max: float = trafo.tap_changer.get_tap_module_max()

        tc_type = get_transformer_tap_changer_type(typtr2=typtr2_raw)
        if tc_type == TapChangerTypes.VoltageRegulation:
            # A voltage tap has phitr 0 or 180 degrees, and 180 inverts its sign.
            step: float = float(typtr2_raw.dutap) / 100.0 * math.cos(math.radians(float(typtr2_raw.phitr)))
            neutral_position: int = int(typtr2_raw.nntap0)
            current_position: int = operating_position

            tap: float = 1.0 + (current_position - neutral_position) * step
            tap_min: float = 1.0 + (int(typtr2_raw.ntpmn) - neutral_position) * step
            tap_max: float = 1.0 + (int(typtr2_raw.ntpmx) - neutral_position) * step

            if tap_min > tap_max:
                old_tap_min = tap_min
                tap_min = tap_max
                tap_max = old_tap_min
            else:
                pass

            hv_bus: dev.Bus
            lv_bus: dev.Bus
            if float(bus_vg_from.Vnom) >= float(bus_vg_to.Vnom):
                hv_bus = bus_vg_from
                lv_bus = bus_vg_to
            else:
                hv_bus = bus_vg_to
                lv_bus = bus_vg_from

            if int(typtr2_raw.tap_side) == 0:
                tap_on_bus = hv_bus
            else:
                tap_on_bus = lv_bus

            position_modules: np.ndarray = 1.0 + (
                    int(typtr2_raw.ntpmn) + np.arange(trafo.tap_changer.total_positions) - neutral_position
            ) * step
            if tap_on_bus is not bus_vg_from:
                tap = 1.0 / tap
                tap_min_inverted = 1.0 / tap_min
                tap_max_inverted = 1.0 / tap_max
                tap_min = min(tap_min_inverted, tap_max_inverted)
                tap_max = max(tap_min_inverted, tap_max_inverted)
                position_modules = 1.0 / position_modules
            else:
                pass

            # The generic tap law has no sign, so the changer needs the exact table
            # to stay on the same module when a user moves the tap.
            table_accepted: bool = trafo.tap_changer.set_tap_module_phase_values(
                tap_modules=position_modules,
                tap_phases=np.zeros(trafo.tap_changer.total_positions),
            )
            if table_accepted:
                pass
            else:
                logger.add_warning(msg="DGS tap table rejected, moving this tap follows the generic law",
                                   device=trafo.name, value=str(position_modules.min()))

            tap, tap_min, tap_max = sanitize_tap_window(
                tap_value=tap,
                tap_min_value=tap_min,
                tap_max_value=tap_max,
                fallback_tap_value=fallback_tap,
                fallback_tap_min_value=fallback_tap_min,
                fallback_tap_max_value=fallback_tap_max,
            )

            apply_branch_tap_state(
                branch=trafo,
                tap_value=tap,
                tap_phase=0.0,
                tap_min_value=tap_min,
                tap_max_value=tap_max,
                tap_phase_min=0.0,
                tap_phase_max=0.0,
            )
        else:
            tap_value, tap_min_value, tap_max_value = sanitize_tap_window(
                tap_value=fallback_tap,
                tap_min_value=fallback_tap_min,
                tap_max_value=fallback_tap_max,
                fallback_tap_value=fallback_tap,
                fallback_tap_min_value=fallback_tap_min,
                fallback_tap_max_value=fallback_tap_max,
            )

            apply_branch_tap_state(
                branch=trafo,
                tap_value=tap_value,
                tap_phase=trafo.tap_changer.get_tap_phase(),
                tap_min_value=tap_min_value,
                tap_max_value=tap_max_value,
                tap_phase_min=trafo.tap_changer.get_tap_phase_min(),
                tap_phase_max=trafo.tap_changer.get_tap_phase_max(),
            )
    else:
        pass

    # A solved position is frozen: VeraGrid has no discrete band to reach it, and
    # its continuous control would move the transformer off the operating point.
    if int(tr2.ntrcn) != 0 and tr2.c_nntap is None:
        trafo.tap_module_control_mode = TapModuleControl.Vm
        if float(tr2.usetp) > 0.0:
            trafo.vset = float(tr2.usetp)
        else:
            pass
    else:
        pass

    if float(typtr2_raw.uk0tr) > 0.0:
        nominal_power = float(typtr2_raw.strn)
        if nominal_power > 0.0:
            z0_pu = (float(typtr2_raw.uk0tr) / 100.0) * (float(baseMVA) / nominal_power)
            r0_pu = (float(typtr2_raw.ur0tr) / 100.0) * (float(baseMVA) / nominal_power)
            x0_sq = max(0.0, z0_pu * z0_pu - r0_pu * r0_pu)
            trafo.R0 = r0_pu
            trafo.X0 = math.sqrt(x0_sq)
        else:
            pass
    else:
        pass

    trafo.R2 = trafo.R
    trafo.X2 = trafo.X
    # ---------------------------------------------------------------

    trafo.fix_inconsistencies(logger=logger, maximum_difference=0.1)

    return trafo


def tr3_zero_sequence_impedance(uk0: float, ur0: float, rated_power: float,
                                 base_mva: float) -> complex:
    """Convert a PF pairwise zero-sequence test to the system base.

    :param uk0: Impedance magnitude in percent on the smaller winding rating.
    :param ur0: Resistance in percent on the same base.
    :param rated_power: Smaller winding rating, MVA.
    :param base_mva: Network power base, MVA.
    :return: Pairwise impedance in system p.u.
    """
    if rated_power <= 0.0 or not np.isfinite(uk0) or not np.isfinite(ur0) or uk0 < abs(ur0):
        raise ValueError('Invalid TypTr3 zero-sequence test: check uk0, ur0 and winding ratings')
    else:
        return complex(ur0, np.sqrt(uk0 * uk0 - ur0 * ur0)) * base_mva / (100.0 * rated_power)


def convert_dgs_to_transformer3w(tr3: ElmTr3,
                                 buses: List[dev.Bus],
                                 stacubic_dict: Dict[str, List[int]],
                                 templates_dict: Dict[str, TypTr3],
                                 baseMVA: float,
                                 logger: Logger,
                                 cubics_by_objid: Dict[str, List[StaCubic]],
                                 bus_by_term_id: Dict[str, dev.Bus],
                                 switch_by_cubic_id: Dict[str, StaSwitch],
                                 parallel_index: int = 0,
                                 parallel_count: int = 1) -> dev.Transformer3W:
    """
    Convert dgs to transformer3w.

    :param tr3: tr3 parameter.
    :param buses: buses parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param templates_dict: templates_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """
    template = resolve_pointer_dict_value(key=tr3.typ_id, mapping=templates_dict)
    if template is None:
        raise ValueError(f"No TypTr3 data for transformer {tr3.ID}")
    else:
        pass

    # Check connectivity through robust StaCubic.fold_id mapping first (preferred)
    term_ids = get_terminal_ids(element_id=tr3.ID, cubics_by_objid=cubics_by_objid)
    if len(term_ids) == 3:
        bus_a = bus_by_term_id[term_ids[0]]
        bus_b = bus_by_term_id[term_ids[1]]
        bus_c = bus_by_term_id[term_ids[2]]
    else:
        bus_ids = stacubic_dict[ref_id(tr3.ID)]
        bus_a = buses[bus_ids[0]]
        bus_b = buses[bus_ids[1]]
        bus_c = buses[bus_ids[2]]

    bus_hv, bus_mv, bus_lv = _order_hv_mv_lv(bus_a=bus_a,
                                             bus_b=bus_b,
                                             bus_c=bus_c,
                                             logger=logger,
                                             tr_name=tr3.loc_name)

    # Graphic position not working right now
    x = (float(bus_hv.x) + float(bus_mv.x) + float(bus_lv.x)) / 3.0
    y = (float(bus_hv.y) + float(bus_mv.y) + float(bus_lv.y)) / 3.0

    transformer_name = get_non_empty_name(tr3.loc_name, f"Transformer3W_{ref_id(tr3.ID)}")
    transformer_name = get_parallel_device_name(transformer_name, parallel_index, parallel_count)
    transformer_idtag = get_parallel_device_idtag(ref_id(tr3.ID), parallel_index, parallel_count)

    trafo3w = dev.Transformer3W(name=transformer_name,
                                idtag=transformer_idtag,
                                bus1=bus_hv,
                                bus2=bus_mv,
                                bus3=bus_lv,
                                active=not tr3.outserv,
                                x=x,
                                y=y)

    trafo3w.fill_from_design_values(
        V1=float(template.utrn3_h),
        V2=float(template.utrn3_m),
        V3=float(template.utrn3_l),
        Sn1=float(template.strn3_h),
        Sn2=float(template.strn3_m),
        Sn3=float(template.strn3_l),
        Pcu12=float(template.pcut3_h),
        Pcu23=float(template.pcut3_m),
        Pcu31=float(template.pcut3_l),
        Vsc12=float(template.uktr3_h),
        Vsc23=float(template.uktr3_m),
        Vsc31=float(template.uktr3_l),
        Pfe=float(template.pfe),
        I0=float(template.curm3),
        Sbase=float(baseMVA),
    )

    # Reuse the validated pairwise-to-star conversion, retaining independent Z0.
    trafo3w.fill_zero_sequence(
        z12=tr3_zero_sequence_impedance(template.uk0hm, template.ur0hm,
                                         min(template.strn3_h, template.strn3_m), baseMVA),
        z23=tr3_zero_sequence_impedance(template.uk0ml, template.ur0ml,
                                         min(template.strn3_m, template.strn3_l), baseMVA),
        z31=tr3_zero_sequence_impedance(template.uk0hl, template.ur0hl,
                                         min(template.strn3_l, template.strn3_h), baseMVA))

    _apply_tr3_winding_tap_data(
        winding=trafo3w.winding1,
        current_position=int(tr3.n3tap_h),
        neutral_position=int(template.n3tp0_h),
        minimum_position=int(template.n3tmn_h),
        maximum_position=int(template.n3tmx_h),
        step_percent=float(template.du3tp_h),
        phase_angle_deg=float(template.ph3tr_h)
    )
    _apply_tr3_winding_tap_data(
        winding=trafo3w.winding2,
        current_position=int(tr3.n3tap_m),
        neutral_position=int(template.n3tp0_m),
        minimum_position=int(template.n3tmn_m),
        maximum_position=int(template.n3tmx_m),
        step_percent=float(template.du3tp_m),
        phase_angle_deg=float(template.ph3tr_m)
    )
    _apply_tr3_winding_tap_data(
        winding=trafo3w.winding3,
        current_position=int(tr3.n3tap_l),
        neutral_position=int(template.n3tp0_l),
        minimum_position=int(template.n3tmn_l),
        maximum_position=int(template.n3tmx_l),
        step_percent=float(template.du3tp_l),
        phase_angle_deg=float(template.ph3tr_l)
    )

    _apply_tr3_winding_connection_data(
        winding=trafo3w.winding1,
        pf_connection_code=str(template.tr3cn_h),
        pf_vector_group_angle=float(template.nt3ag_h)
    )
    _apply_tr3_winding_connection_data(
        winding=trafo3w.winding2,
        pf_connection_code=str(template.tr3cn_m),
        pf_vector_group_angle=float(template.nt3ag_m)
    )
    _apply_tr3_winding_connection_data(
        winding=trafo3w.winding3,
        pf_connection_code=str(template.tr3cn_l),
        pf_vector_group_angle=float(template.nt3ag_l)
    )

    hv_closed, mv_closed, lv_closed = get_tr3_winding_closed_states(
        tr3_id=tr3.ID,
        cubics_by_objid=cubics_by_objid,
        switch_by_cubic_id=switch_by_cubic_id,
        bus_by_term_id=bus_by_term_id,
        bus_hv=bus_hv,
        bus_mv=bus_mv,
        bus_lv=bus_lv,
    )
    trafo3w.winding1.active = hv_closed
    trafo3w.winding2.active = mv_closed
    trafo3w.winding3.active = lv_closed

    return trafo3w


def convert_dgs_to_transformer4w(tr4: ElmTr4,
                                 buses: List[dev.Bus],
                                 stacubic_dict: Dict[str, List[int]],
                                 templates_dict: Dict[str, TypTr4],
                                 baseMVA: float,
                                 logger: Logger,
                                 cubics_by_objid: Dict[str, List[StaCubic]],
                                 bus_by_term_id: Dict[str, dev.Bus],
                                 switch_by_cubic_id: Dict[str, StaSwitch],
                                 parallel_index: int = 0,
                                 parallel_count: int = 1) -> dev.TransformerNW:
    """
    Convert dgs to transformer4w.

    :param tr4: tr4 parameter.
    :param buses: buses parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param templates_dict: templates_dict parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """
    template = resolve_pointer_dict_value(key=tr4.typ_id, mapping=templates_dict)
    if template is None:
        raise ValueError(f"No TypTr4 data for transformer {tr4.ID}")
    else:
        pass

    # Check connectivity through robust StaCubic.fold_id mapping first (preferred)
    term_ids = get_terminal_ids(element_id=tr4.ID, cubics_by_objid=cubics_by_objid)
    if len(term_ids) == 4:
        bus_a = bus_by_term_id[term_ids[0]]
        bus_b = bus_by_term_id[term_ids[1]]
        bus_c = bus_by_term_id[term_ids[2]]
        bus_d = bus_by_term_id[term_ids[3]]
    else:
        bus_ids = stacubic_dict[ref_id(tr4.ID)]
        bus_a = buses[bus_ids[0]]
        bus_b = buses[bus_ids[1]]
        bus_c = buses[bus_ids[2]]
        bus_d = buses[bus_ids[3]]

    # bus_hv, bus_lv1, bus_lv2, bus_lv3, ordered_original_indices = _order_tr4(bus_a=bus_a, bus_b=bus_b, bus_c=bus_c, bus_d=bus_d, logger=logger, tr_name=tr4.loc_name)

    cubic_by_id: Dict[str, StaCubic] = dict()
    for cubic in cubics_by_objid.get(ref_id(tr4.ID), list()):
        cubic_id: str | None = ref_id(cubic.ID)
        if cubic_id is not None and cubic_id != "":
            cubic_by_id[cubic_id] = cubic
        else:
            pass

    cubic_hv: StaCubic | None = resolve_pointer_dict_value(key=tr4.bush0, mapping=cubic_by_id)
    cubic_lv1: StaCubic | None = resolve_pointer_dict_value(key=tr4.busl1, mapping=cubic_by_id)
    cubic_lv2: StaCubic | None = resolve_pointer_dict_value(key=tr4.busl2, mapping=cubic_by_id)
    cubic_lv3: StaCubic | None = resolve_pointer_dict_value(key=tr4.busl3, mapping=cubic_by_id)

    if cubic_hv is None or cubic_lv1 is None or cubic_lv2 is None or cubic_lv3 is None:
        raise ValueError(f"Missing one or more ElmTr4 side cubicles for transformer {tr4.ID}")
    else:
        pass

    term_hv: str | None = ref_id(cubic_hv.fold_id)
    term_lv1: str | None = ref_id(cubic_lv1.fold_id)
    term_lv2: str | None = ref_id(cubic_lv2.fold_id)
    term_lv3: str | None = ref_id(cubic_lv3.fold_id)

    if term_hv is None or term_lv1 is None or term_lv2 is None or term_lv3 is None:
        raise ValueError(f"Missing one or more ElmTr4 side terminals for transformer {tr4.ID}")
    else:
        pass

    bus_hv: dev.Bus = bus_by_term_id[term_hv]
    bus_lv1: dev.Bus = bus_by_term_id[term_lv1]
    bus_lv2: dev.Bus = bus_by_term_id[term_lv2]
    bus_lv3: dev.Bus = bus_by_term_id[term_lv3]

    # Graphic position not working right now
    x = (float(bus_hv.x) + float(bus_lv1.x) + float(bus_lv2.x) + float(bus_lv3.x)) / 4.0
    y = (float(bus_hv.y) + float(bus_lv1.y) + float(bus_lv2.y) + float(bus_lv3.y)) / 4.0

    transformer_name = get_non_empty_name(tr4.loc_name, f"Transformer4W_{ref_id(tr4.ID)}")
    transformer_name = get_parallel_device_name(transformer_name, parallel_index, parallel_count)
    transformer_idtag = get_parallel_device_idtag(ref_id(tr4.ID), parallel_index, parallel_count)

    trafo4w = dev.TransformerNW(
        idtag=transformer_idtag,
        code=ref_id(tr4.ID) or "",
        name=transformer_name,
        bus0=None,
        winding_count=4,
        buses=[
            bus_hv,
            bus_lv1,
            bus_lv2,
            bus_lv3,
        ],
        active=(int(tr4.outserv) == 0),
        Pfe=float(template.pfe),
        I0=float(template.curmag),
        x=x,
        y=y,
    )

    if template.inputData == 0:
        _fill_tr4w_complete_values(
            trafo4w=trafo4w,
            V_h0=template.un_h0,
            V_l1=template.un_l1,
            V_l2=template.un_l2,
            V_l3=template.un_l3,

            Sn_h0=template.sn_h0,
            Sn_l1=template.sn_l1,
            Sn_l2=template.sn_l2,
            Sn_l3=template.sn_l3,

            Vsc_h0l1=template.uk_h0l1,
            Vsc_h0l2=template.uk_h0l2,
            Vsc_h0l3=template.uk_h0l3,
            Vsc_l1l2=template.uk_l1l2,
            Vsc_l1l3=template.uk_l1l3,
            Vsc_l2l3=template.uk_l2l3,

            Pcu_h0l1=template.pcu_h0l1,
            Pcu_h0l2=template.pcu_h0l2,
            Pcu_h0l3=template.pcu_h0l3,
            Pcu_l1l2=template.pcu_l1l2,
            Pcu_l1l3=template.pcu_l1l3,
            Pcu_l2l3=template.pcu_l2l3,

            Pfe=template.pfe,
            I0=template.curmag,
            Sbase=baseMVA,
        )
    else:
        _fill_tr4w_simple_values(
            trafo4w=trafo4w,
            nominal_voltages=(
                template.un_h0,
                template.un_l1,
                template.un_l2,
                template.un_l3,
            ),
            nominal_powers=(
                template.sn_h0,
                template.sn_l1,
                template.sn_l2,
                template.sn_l3,
            ),
            short_circuit_voltages=(
                template.uk_h0,
                template.uk_l1,
                template.uk_l2,
                template.uk_l3,
            ),
            copper_losses=(
                template.pcu_h0,
                template.pcu_l1,
                template.pcu_l2,
                template.pcu_l3,
            ),
            Pfe=template.pfe,
            I0=template.curmag,
            Sbase=baseMVA,
        )

    _apply_tr4_winding_tap_data(
        windings=trafo4w.windings,
        current_positions=(
            tr4.ntap_h0,
            tr4.ntap_l1,
            tr4.ntap_l2,
            tr4.ntap_l3,
        ),
        neutral_positions=(
            template.ntapneu_h0,
            template.ntapneu_l1,
            template.ntapneu_l2,
            template.ntapneu_l3,
        ),
        minimum_positions=(
            template.ntapmin_h0,
            template.ntapmin_l1,
            template.ntapmin_l2,
            template.ntapmin_l3,
        ),
        maximum_positions=(
            template.ntapmax_h0,
            template.ntapmax_l1,
            template.ntapmax_l2,
            template.ntapmax_l3,
        ),
        step_percents=(
            template.dutap_h0,
            template.dutap_l1,
            template.dutap_l2,
            template.dutap_l3,
        ),
        phase_angle_degs=(
            template.phitr_h0,
            template.phitr_l1,
            template.phitr_l2,
            template.phitr_l3,
        ),
    )

    return trafo4w


def build_switch_by_cubic_id(staswitchs: List[StaSwitch]) -> Dict[str, StaSwitch]:
    """
    Build switch by cubic id.

    :param staswitchs: staswitchs parameter.
    :return: Function result.
    """
    d: Dict[str, StaSwitch] = dict()
    for sw in staswitchs:
        cubic_id: str | None = ref_id(sw.fold_id)
        if cubic_id is None or cubic_id == "":
            continue
        d[cubic_id] = sw
    return d


def convert_dgs_to_switches_from_elmcoup(elmcoups: List[ElmCoup],
                                         cubics_by_objid: Dict[str, List[StaCubic]],
                                         bus_by_term_id: Dict[str, dev.Bus],
                                         switch_by_cubic_id: Dict[str, StaSwitch],
                                         typ_switch_by_id: Dict[str, TypSwitch],
                                         sbase_mva: float,
                                         logger: Logger) -> List[dev.Switch]:
    """
    Convert dgs to switches from elmcoup.

    :param elmcoups: elmcoups parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param switch_by_cubic_id: switch_by_cubic_id parameter.
    :param typ_switch_by_id: typ_switch_by_id parameter.
    :param sbase_mva: sbase_mva parameter.
    :param logger: logger parameter.
    :return: Function result.
    """
    switches: List[dev.Switch] = list()

    for coup in elmcoups:
        coup_id: str | None = ref_id(coup.ID)
        if coup_id is None or coup_id == "":
            continue

        # Resolve connectivity
        term_ids_raw: List[str] = get_terminal_ids(element_id=coup_id, cubics_by_objid=cubics_by_objid)

        # Deduplicate terminals while preserving order
        term_ids: List[str] = list()
        for tid in term_ids_raw:
            if tid not in term_ids:
                term_ids.append(tid)

        if len(term_ids) != 2:
            logger.add_warning(
                f"Not exactly 2 terminals.",
                device=coup.ID,
                device_class="ElmCoup",
                value=str(len(term_ids)),
                expected_value="2"
            )
            continue

        bus_from: dev.Bus = bus_by_term_id[term_ids[0]]
        bus_to: dev.Bus = bus_by_term_id[term_ids[1]]

        # Skip degenerate cases
        if bus_from is bus_to:
            logger.add_warning(
                f"Both ends connect to the same bus.",
                device=coup.ID,
                device_class="ElmCoup"
            )
            continue

        # ElmCoup.on_off is the authoritative electrical state
        is_closed: bool = (int(coup.on_off) != 0)

        # Validation using StaSwitch on each cubicle
        # (StaSwitch.on_off may represent a cubicle-end representation, not the physical device state)
        cubics: List[StaCubic] = cubics_by_objid.get(coup_id, list())
        for cb in cubics:
            cb_id: str | None = ref_id(cb.ID)
            if cb_id is None or cb_id == "":
                continue

            stasw: StaSwitch | None = switch_by_cubic_id.get(cb_id, None)
            if stasw is None:
                continue

            stasw_closed: bool = (int(stasw.on_off) != 0)
            if stasw_closed != is_closed:
                logger.add_warning(
                    f"state differs from StaSwitch. Using ElmCoup.on_off as truth.",
                    device=coup.ID,
                    device_class="ElmCoup",
                    value=int(coup.on_off),
                    expected_value=int(stasw.on_off)
                )

        graphic_type: SwitchGraphicType = _convert_pf_switch_graphic_type(iuse=0, ausage=coup.aUsage)
        typ_switch = resolve_pointer_dict_value(key=coup.typ_id, mapping=typ_switch_by_id)
        rated_current = 0.0
        switch_r = 1e-20
        switch_x = 1e-20

        if typ_switch is not None:
            rated_current = max(float(typ_switch.InomA), float(typ_switch.InomB))
            bus_vnom = max(float(bus_from.Vnom), float(bus_to.Vnom))
            switch_r, switch_x = get_switch_impedance_in_pu(
                r_ohm=float(typ_switch.Ron),
                x_ohm=float(typ_switch.Xon),
                vnom_kv=bus_vnom,
                sbase_mva=sbase_mva
            )
        else:
            pass

        sw = dev.Switch(
            bus_from=bus_from,
            bus_to=bus_to,
            name=coup.loc_name or f"ElmCoup_{coup_id}",
            idtag=coup_id,
            code=coup.typ_id,
            r=switch_r,
            x=switch_x,
            active=is_closed,
            normal_open=not is_closed,
            retained=False,
            rated_current=rated_current,
            graphic_type=graphic_type
        )

        switches.append(sw)

    return switches


def _convert_pf_switch_graphic_type(iuse: int, ausage: str) -> SwitchGraphicType:
    """
    Convert pf switch graphic type.

    :param iuse: iuse parameter.
    :param ausage: ausage parameter.
    :return: Function result.
    """
    usage = str(ausage).strip().upper()

    usage_to_member: Dict[str, str] = {
        "CB": "CircuitBreaker",
        "BREAKER": "CircuitBreaker",
        "CBK": "CircuitBreaker",
        "DIS": "Disconnector",
        "DISCONNECTOR": "Disconnector",
        "LBS": "LoadBreakSwitch",
        "LOADBREAKSWITCH": "LoadBreakSwitch",
        "FUSE": "Fuse",
    }

    member_name = usage_to_member.get(usage, None)
    if member_name is not None and member_name in SwitchGraphicType.__members__:
        return SwitchGraphicType.__members__[member_name]

    iuse_to_member: Dict[int, str] = {
        0: "CircuitBreaker",
        1: "Disconnector",
        2: "LoadBreakSwitch",
        3: "Fuse",
    }

    member_name = iuse_to_member.get(int(iuse), "CircuitBreaker")
    if member_name in SwitchGraphicType.__members__:
        return SwitchGraphicType.__members__[member_name]

    return SwitchGraphicType.CircuitBreaker


def convert_dgs_to_switch(stasw: StaSwitch,
                          buses: List[dev.Bus],
                          stacubic_dict: Dict[str, List[int]],
                          logger: Logger,
                          cubics_by_objid: Dict[str, List[StaCubic]],
                          bus_by_term_id: Dict[str, dev.Bus]) -> dev.Switch | None:
    """
    Convert dgs to switch.

    :param stasw: stasw parameter.
    :param buses: buses parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    term_ids: List[str] = get_terminal_ids(element_id=stasw.ID, cubics_by_objid=cubics_by_objid)
    if len(term_ids) != 2:
        logger.add_warning(
            f"not connected to exactly 2 terminals.",
            device=f"'{stasw.loc_name}' (ID={stasw.ID})",
            device_class="StaSwitch",
        )
        return None

    bus_from = bus_by_term_id[term_ids[0]]
    bus_to = bus_by_term_id[term_ids[1]]

    # PowerFactory/DGS state: on_off (int)
    # We interpret on_off != 0 as "closed/connected" (active switch).
    is_closed: bool = (int(stasw.on_off) != 0)
    normal_open: bool = not is_closed

    graphic_type: SwitchGraphicType = _convert_pf_switch_graphic_type(iuse=stasw.iUse,
                                                                      ausage=stasw.aUsage)

    sw = dev.Switch(bus_from=bus_from,
                    bus_to=bus_to,
                    name=stasw.loc_name,
                    idtag=stasw.ID,
                    code=stasw.typ_id,
                    active=is_closed,
                    normal_open=normal_open,
                    retained=False,
                    rated_current=0.0,
                    graphic_type=graphic_type)

    return sw


def _get_dgs_distributed_pi_sequence(
        resistance_pu: float,
        reactance_pu: float,
        conductance_pu: float,
        susceptance_pu: float,
) -> Tuple[float, float, float, float]:
    """Reduce one uniform distributed sequence to its exact terminal pi.

    The hyperbolic factors depend on ZY, which is invariant under the existing
    voltage and power base conversion. The resulting charging conductance is
    retained even when the source line had only capacitive charging.

    :param resistance_pu: Total uncorrected series resistance.
    :param reactance_pu: Total uncorrected series reactance.
    :param conductance_pu: Total uncorrected shunt conductance.
    :param susceptance_pu: Total uncorrected shunt susceptance.
    :return: Equivalent series R/X and total parallel G/B in per unit.
    """
    impedance: complex = complex(resistance_pu, reactance_pu)
    admittance: complex = complex(conductance_pu, susceptance_pu)
    propagation: complex = complex(np.sqrt(impedance * admittance))
    if propagation == 0.0:
        # The analytic zero-product limit also covers ideal zero-length links.
        return resistance_pu, reactance_pu, conductance_pu, susceptance_pu
    else:
        equivalent_impedance: complex = complex(impedance * np.sinh(propagation) / propagation)
        half_propagation: complex = propagation / 2.0
        equivalent_admittance: complex = complex(admittance * np.tanh(half_propagation) / half_propagation)
        if not np.isfinite(equivalent_impedance) or not np.isfinite(equivalent_admittance):
            raise ValueError('Distributed line has nonfinite terminal pi parameters')
        else:
            return (equivalent_impedance.real, equivalent_impedance.imag,
                    equivalent_admittance.real, equivalent_admittance.imag)


def convert_dgs_to_line(
        lne: ElmLne,
        buses: List[dev.Bus],
        stacubic_dict: Dict[str, List[int]],
        sequence_templates_dict: Dict[str, dev.SequenceLineType],
        dc_cable_type_dict: Dict[str, dev.UndergroundLineType],
        source_line_type_dict: Dict[str, TypLne],
        overhead_line_type_dict: Dict[str, dev.OverheadLineType],
        underground_line_type_dict: Dict[str, dev.UndergroundLineType],
        line_type_by_line_id: Dict[str, str],
        line_sections_by_line_id: Dict[str, List[ElmLnesec]],
        tower_template_by_line_id: Dict[str, dev.OverheadLineType],
        freq: float,
        baseMVA: float,
        logger: Logger,
        cubics_by_objid: Dict[str, List[StaCubic]],
        bus_by_term_id: Dict[str, dev.Bus],
        phase_map: PhaseMap,
        parallel_index: int = 0,
        parallel_count: int = 1
) -> dev.Line | dev.DcLine:
    """
    Convert dgs to line.

    :param lne: lne parameter.
    :param buses: buses parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param sequence_templates_dict: sequence_templates_dict parameter.
    :param dc_cable_type_dict: Complete physical DC cable templates by source pointer.
    :param source_line_type_dict: Parsed line types used for resistive fallback.
    :param overhead_line_type_dict: overhead_line_type_dict parameter.
    :param underground_line_type_dict: Physical cable systems by source pointer.
    :param line_type_by_line_id: line_type_by_line_id parameter.
    :param line_sections_by_line_id: line_sections_by_line_id parameter.
    :param tower_template_by_line_id: tower_template_by_line_id parameter.
    :param freq: freq parameter.
    :param baseMVA: baseMVA parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :return: Function result.
    """

    # ------------------------------------------------------------
    # Connectivity via StaCubic.fold_id -> ElmTerm.ID (preferred)
    # ------------------------------------------------------------
    term_ids = get_terminal_ids(element_id=lne.ID, cubics_by_objid=cubics_by_objid)
    if len(term_ids) != 2:
        ref = ref_id(lne.ID)
        if ref is not None:
            bus_ids = stacubic_dict.get(ref, None)
            if bus_ids is None:
                raise ValueError(f"No buses for the line {lne.ID}")
            if len(bus_ids) != 2:
                raise ValueError(f"Not exactly 2 buses for the line {lne.ID}")
        else:
            pass

    bus_from, bus_to = get_branch_buses(
        elm_id=lne.ID,
        stacubic_dict=stacubic_dict,
        buses=buses,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id
    )

    line_name = get_non_empty_name(lne.loc_name, f"Line_{ref_id(lne.ID)}")
    line_name = get_parallel_device_name(line_name, parallel_index, parallel_count)
    line_idtag = get_parallel_device_idtag(ref_id(lne.ID), parallel_index, parallel_count)

    line_key = ref_id(lne.ID)
    if line_key is None or line_key == "":
        line_key = str(lne.ID)
    else:
        pass
    owned_sections = line_sections_by_line_id.get(line_key, list())
    line_length: float = float(lne.dline)
    if len(owned_sections) > 0:
        sections_length: float = 0.0
        section: ElmLnesec
        for section in owned_sections:
            sections_length += float(section.dline)
        if sections_length > 0.0:
            line_length = sections_length
        else:
            pass
    else:
        pass

    # ------------------------------------------------------------
    # Apply the resolved template
    # ------------------------------------------------------------

    # ------------------------------------------------------------
    # Resolve typ_id (some PF exports store the type in ElmLnesec instead of ElmLne).
    # If the line is part of an ElmTow (tower coupling), it may legitimately have no typ_id.
    # In that case, we defer the template to the tower mapping.
    # ------------------------------------------------------------
    typ_id: str | None = lne.typ_id
    if typ_id is None or typ_id == "":
        # Try raw line ID and normalized pointer ID
        typ_id = line_type_by_line_id.get(lne.ID, None)
        if typ_id is None or typ_id == "":
            lid = ref_id(lne.ID)
            if lid is not None and lid != "":
                typ_id = line_type_by_line_id.get(lid, None)

    is_dc_cable: bool = bus_from.is_dc and bus_to.is_dc
    if is_dc_cable:
        dc_line: dev.DcLine = dev.DcLine(
            bus_from=bus_from,
            bus_to=bus_to,
            name=line_name,
            idtag=line_idtag,
            active=not lne.outserv,
            length=line_length,
        )
        cable_type: dev.UndergroundLineType | None = None
        if len(owned_sections) > 0:
            first_section: ElmLnesec = owned_sections[0]
            first_type: dev.UndergroundLineType | None = resolve_pointer_dict_value(
                key=first_section.typ_id,
                mapping=dc_cable_type_dict,
            )
            same_type: bool = first_type is not None
            section: ElmLnesec
            for section in owned_sections:
                section_type: dev.UndergroundLineType | None = resolve_pointer_dict_value(
                    key=section.typ_id,
                    mapping=dc_cable_type_dict,
                )
                if section_type is first_type:
                    pass
                else:
                    same_type = False
            if same_type:
                cable_type = first_type
            else:
                # One DcLine can own one reusable cable type. Mixed or
                # incomplete source sections therefore retain only resistance
                # instead of fabricating an equivalent catalogue asset.
                cable_type = None
        else:
            cable_type = resolve_pointer_dict_value(
                key=typ_id,
                mapping=dc_cable_type_dict,
            )

        if cable_type is not None:
            dc_line.apply_template(
                obj=cable_type,
                Sbase=baseMVA,
                logger=logger,
            )
        else:
            line_voltage: float = dc_line.get_max_bus_nominal_voltage()
            resistance_pu: float | None
            if len(owned_sections) > 0:
                resistance_pu = _get_dc_sections_resistance_pu(
                    sections=owned_sections,
                    source_line_type_dict=source_line_type_dict,
                    line_voltage=line_voltage,
                    base_mva=baseMVA,
                )
            else:
                source_type: TypLne | None = resolve_pointer_dict_value(
                    key=typ_id,
                    mapping=source_line_type_dict,
                )
                if source_type is not None:
                    resistance_pu = _get_dc_resistance_pu(
                        source_type=source_type,
                        length=line_length,
                        line_voltage=line_voltage,
                        base_mva=baseMVA,
                    )
                else:
                    resistance_pu = None

            if resistance_pu is not None:
                dc_line.R = resistance_pu
            else:
                logger.add_warning(
                    msg='DC line resistance could not be derived from its source type',
                    device=dc_line.name,
                    device_class='ElmLne',
                )

        return dc_line
    else:
        pass

    line = dev.Line(
        bus_from=bus_from,
        bus_to=bus_to,
        name=line_name,
        idtag=line_idtag,
        active=not lne.outserv,
        length=line_length,
    )

    # Tower-derived template (ElmTow -> TypTow). This is used only when typ_id is missing.
    tower_template: dev.OverheadLineType | None = None
    if typ_id is None or typ_id == "":
        tower_template = tower_template_by_line_id.get(lne.ID, None)
        if tower_template is None:
            lid = ref_id(lne.ID)
            if lid is not None and lid != "":
                tower_template = tower_template_by_line_id.get(lid, None)

    # ------------------------------------------------------------
    # Resolve the line template (TypLne or TypTow)
    # ------------------------------------------------------------
    seq_template: dev.SequenceLineType | None = None
    ohl_template: dev.OverheadLineType | None = None
    underground_template: dev.UndergroundLineType | None = None

    ohl_template = overhead_line_type_dict.get(lne.ID, None)
    if ohl_template is None:
        line_id = ref_id(lne.ID)
        if line_id is not None:
            ohl_template = overhead_line_type_dict.get(line_id, None)

    if ohl_template is None and typ_id is not None and typ_id != "":
        underground_template = resolve_pointer_dict_value(
            key=typ_id,
            mapping=underground_line_type_dict,
        )
        seq_template = sequence_templates_dict.get(typ_id, None)
        if seq_template is None:
            tid = ref_id(typ_id)
            if tid is not None and tid != "":
                seq_template = sequence_templates_dict.get(tid, None)

        if seq_template is None:
            ohl_template = overhead_line_type_dict.get(typ_id, None)
            if ohl_template is None:
                tid = ref_id(typ_id)
                if tid is not None and tid != "":
                    ohl_template = overhead_line_type_dict.get(tid, None)
    elif ohl_template is None:
        # typ_id is missing: rely on tower coupling template
        ohl_template = tower_template

    applied_template = False
    if len(owned_sections) > 0:
        section_r = 0.0
        section_x = 0.0
        section_b = 0.0
        section_r0 = 0.0
        section_x0 = 0.0
        section_b0 = 0.0
        section_rate: float | None = None
        section_template_found = False
        section_templates_complete: bool = True
        bus_vnom = line.get_max_bus_nominal_voltage()

        ordered_sections = sorted(owned_sections, key=line_section_index_sort_key)
        for section in ordered_sections:
            seq_section_template = resolve_pointer_dict_value(key=section.typ_id, mapping=sequence_templates_dict)
            ohl_section_template = resolve_pointer_dict_value(key=section.typ_id, mapping=overhead_line_type_dict)

            if seq_section_template is not None:
                section_template_found = True
                # Sequence conversion includes G/G0; preserve the existing section
                # aggregation of series, charging and rating at their new positions.
                sequence_values: Tuple[
                    float, float, float, float, float, float, float, float, float] = seq_section_template.get_values(
                    Sbase=baseMVA,
                    freq=freq,
                    length=float(section.dline),
                    line_Vnom=bus_vnom,
                    decimals_rounding=16  # basically not rounding
                )
                section_r += sequence_values[0]
                section_x += sequence_values[1]
                section_b += sequence_values[2]
                section_r0 += sequence_values[4]
                section_x0 += sequence_values[5]
                section_b0 += sequence_values[6]
                current_rate = sequence_values[8]
            elif ohl_section_template is not None:
                if not ohl_section_template.is_computed():
                    ohl_section_template.compute()
                else:
                    pass
                section_template_found = True
                if not ohl_section_template.has_sequence_data():
                    section_templates_complete = False
                else:
                    pass
                values = ohl_section_template.get_values(
                    Sbase=baseMVA,
                    length=float(section.dline),
                    circuit_index=1,
                    Vnom=bus_vnom
                )
                section_r += float(values[0])
                section_x += float(values[1])
                section_b += float(values[2])
                section_r0 += float(values[3])
                section_x0 += float(values[4])
                section_b0 += float(values[5])
                current_rate = float(values[6])
            else:
                section_templates_complete = False
                current_rate = 0.0
                logger.add_warning(
                    "Line section type not found.",
                    device=section.loc_name,
                    device_class="ElmLnesec",
                    value=str(section.typ_id)
                )

            current_rate = current_rate * float(section.fline)
            if section_rate is None:
                section_rate = current_rate
            else:
                if current_rate > 0.0:
                    section_rate = min(section_rate, current_rate)
                else:
                    pass

        if section_template_found:
            line.R = section_r
            line.X = section_x
            line.B = section_b
            line.R0 = section_r0
            line.X0 = section_x0
            line.B0 = section_b0
            if section_rate is not None:
                line.rate = section_rate
            else:
                pass
            applied_template = True
        else:
            applied_template = False
    elif seq_template is not None:
        # Preserve the declarative series values on the canonical Line for every simulation domain.
        line.apply_template(
            obj=seq_template,
            Sbase=baseMVA,
            freq=freq,
            logger=logger,
            decimals_rounding=16,
        )
        applied_template = True
    elif ohl_template is not None:
        # OverheadLineType uses a 1-based circuit index. Default to circuit 1 here.
        line.set_circuit_idx(val=1, obj=ohl_template)
        line.apply_template(obj=ohl_template, Sbase=baseMVA, freq=freq, logger=logger)
        applied_template = True
    elif underground_template is not None:
        # TypCabsys uses the same one-based circuit convention as TypTow.
        line.set_circuit_idx(val=1, obj=underground_template)
        line.apply_template(obj=underground_template, Sbase=baseMVA, freq=freq, logger=logger)
        applied_template = True
    else:
        pass

    # Native total line parameters are authoritative for balanced sequence
    # calculations, including typeless cables and evaluated tower types.
    # These fields already include length; G/B are exported in microSiemens.
    positive = (lne.R1, lne.X1, lne.G1, lne.B1)
    if all(value is not None and math.isfinite(float(value)) for value in positive):
        zbase = line.get_max_bus_nominal_voltage() ** 2 / baseMVA
        if zbase <= 0.0:
            raise ValueError('Native line totals require a positive voltage base')
        # Native totals aggregate nlnum parallel circuits. The importer expands
        # them into physical lines, so undo aggregation on each instance.
        line.R, line.X = float(lne.R1) * parallel_count / zbase, float(lne.X1) * parallel_count / zbase
        line.G, line.B = float(lne.G1) * 1e-6 * zbase / parallel_count, float(lne.B1) * 1e-6 * zbase / parallel_count
        zero = (lne.R0, lne.X0, lne.G0, lne.B0)
        if all(value is not None and math.isfinite(float(value)) for value in zero):
            line.R0, line.X0 = float(lne.R0) * parallel_count / zbase, float(lne.X0) * parallel_count / zbase
            line.G0, line.B0 = float(lne.G0) * 1e-6 * zbase / parallel_count, float(lne.B0) * 1e-6 * zbase / parallel_count
    elif not applied_template:
        logger.add_warning('DGS line electrical parameters missing; default line is not a native equivalent',
                           device=line.name, device_class='ElmLne')

    if applied_template:
        line.rate = float(line.rate) * float(lne.fline)
    else:
        pass

    if lne.i_dist == 1:
        # Only a uniform scalar sequence declaration authorizes this reduction;
        # matrix/coupled geometry and cascaded sections need their own models.
        if len(owned_sections) != 0 or not isinstance(line.template, dev.SequenceLineType):
            raise ValueError(f"{line.name}: distributed line requires one uniform sequence type")
        else:
            line.R, line.X, line.G, line.B = _get_dgs_distributed_pi_sequence(
                line.R, line.X, line.G, line.B,
            )
            line.R0, line.X0, line.G0, line.B0 = _get_dgs_distributed_pi_sequence(
                line.R0, line.X0, line.G0, line.B0,
            )
            line.fill_3_phase_from_sequence()
    elif lne.i_dist in (None, 0):
        # Legacy exports did not declare a distributed model and retain their
        # existing ordinary-pi interpretation.
        pass
    else:
        raise ValueError(f"{line.name}: unsupported native distributed-line selector")

    # A passive line is symmetric under phase-sequence reversal, so its
    # negative-sequence parameters equal the final positive-sequence ones
    # (the transformer conversion already applies the same rule).
    line.R2, line.X2, line.G2, line.B2 = line.R, line.X, line.G, line.B

    phases = get_element_phases(
        element_id=lne.ID,
        cubics_by_objid=cubics_by_objid,
        phase_map=phase_map,
    )
    if len(phases) > 0:
        active_phases = set(phases)
        for admittance in (line.ys, line.ysh):
            admittance.phN = 0 in active_phases
            admittance.phA = 1 in active_phases
            admittance.phB = 2 in active_phases
            admittance.phC = 3 in active_phases

    # Physical line templates own phase matrices that remain authoritative even
    # when a single- or two-phase system has no sequence-scalar representation.
    is_physical_line: bool = isinstance(
        line.template,
        (dev.OverheadLineType, dev.UndergroundLineType),
    )

    # Preserve historical reduction only for scalar-defined ideal AC links.
    is_ac_topological_link: bool = (
            not is_physical_line
            and np.round(float(line.R), decimals=6) == 0.0
            and np.round(float(line.X), decimals=6) == 0.0
    )
    if is_ac_topological_link:
        line.reducible = True
    else:
        pass

    return line


def convert_dgs_common_impedance_to_series_reactance(
        element: ElmZpu,
        buses: List[dev.Bus],
        bus_by_terminal_id: Dict[str, dev.Bus],
        stacubic_dict: Dict[str, List[int]],
        cubics_by_obj_id: Dict[str, List[StaCubic]],
        logger: Logger,
        Sbase_vg: float
) -> dev.SeriesReactance:
    """
    Convert dgs common impedance to series reactance.

    :param element: element parameter.
    :param buses: buses parameter.
    :param bus_by_terminal_id: bus_by_terminal_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param cubics_by_obj_id: cubics_by_obj_id parameter.
    :param logger: logger parameter.
    :param Sbase_vg: Sbase_vg parameter.
    :return: Function result.
    """

    # Resolve buses via StaCubic.fold_id -> ElmTerm.ID -> Bus (same approach as lines/transformers)
    term_ids: List[str] = get_terminal_ids(element_id=element.ID, cubics_by_objid=cubics_by_obj_id)
    if len(term_ids) != 2:
        raise ValueError(
            f"ElmZpu '{element.loc_name}' (ID={element.ID}) is not connected to exactly 2 terminals.")

    bus_from, bus_to = get_branch_buses(
        elm_id=element.ID,
        stacubic_dict=stacubic_dict,
        buses=buses,
        cubics_by_objid=cubics_by_obj_id,
        bus_by_term_id=bus_by_terminal_id
    )

    name: str = element.loc_name

    r1 = element.r_pu * Sbase_vg / element.Sn
    x1 = element.x_pu * Sbase_vg / element.Sn

    sr = dev.SeriesReactance(
        bus_from=bus_from,
        bus_to=bus_to,
        name=name,
        idtag=ref_id(element.ID),
        active=not element.outserv,
        r=r1,
        x=x1,
        rate=element.Sn
    )

    # Reuse SeriesReactance's ABC sequence stamp; old exports retain its Z1 fallback.
    if element.iequalz == 0:
        logger.add_warning('Common impedance has unequal i-j/j-i data; SeriesReactance uses i-j values.',
                           device=name)
    else:
        pass
    if element.r0_pu is not None and element.x0_pu is not None:
        sr.R0 = element.r0_pu * Sbase_vg / element.Sn
        sr.X0 = element.x0_pu * Sbase_vg / element.Sn
    else:
        logger.add_warning('Common impedance Z0 missing: export r0_pu and x0_pu. ABC uses Z1.', device=name)
    if element.iz2eqz1 == 1:
        sr.R2, sr.X2 = r1, x1
    elif element.r2_pu is not None and element.x2_pu is not None:
        sr.R2 = element.r2_pu * Sbase_vg / element.Sn
        sr.X2 = element.x2_pu * Sbase_vg / element.Sn
    else:
        logger.add_warning('Common impedance Z2 missing: export r2_pu and x2_pu. ABC uses Z1.', device=name)

    return sr


def convert_dgs_series_capacitor_to_reactance(
        element: ElmScap,
        buses: List[dev.Bus],
        bus_by_terminal_id: Dict[str, dev.Bus],
        stacubic_dict: Dict[str, List[int]],
        cubics_by_obj_id: Dict[str, List[StaCubic]],
        logger: Logger,
        sbase_mva: float = 100.0,
        frequency_hz: float = 50.0
) -> dev.SeriesReactance | dev.Switch:
    """
    Convert dgs series capacitor to reactance.

    :param element: element parameter.
    :param buses: buses parameter.
    :param bus_by_terminal_id: bus_by_terminal_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param cubics_by_obj_id: cubics_by_obj_id parameter.
    :param logger: logger parameter.
    :param sbase_mva: Circuit apparent-power base in MVA.
    :param frequency_hz: Circuit frequency used to derive AC reactance from capacitance.
    :return: Function result.
    """

    # Resolve buses via StaCubic.fold_id -> ElmTerm.ID -> Bus (same approach as lines/transformers)
    term_ids: List[str] = get_terminal_ids(element_id=element.ID, cubics_by_objid=cubics_by_obj_id)
    if len(term_ids) != 2:
        raise ValueError(
            f"ElmSind '{element.loc_name}' (ID={element.ID}) is not connected to exactly 2 terminals.")

    bus_from, bus_to = get_branch_buses(
        elm_id=element.ID,
        stacubic_dict=stacubic_dict,
        buses=buses,
        cubics_by_objid=cubics_by_obj_id,
        bus_by_term_id=bus_by_terminal_id
    )

    name: str = element.loc_name

    if bus_from.is_dc and bus_to.is_dc:
        # A DC capacitor carries no stationary current: load flow sees only its
        # conductance gcap, and its zero xcap is never interpreted as a short.
        if element.ccap is not None and (not math.isfinite(element.ccap) or element.ccap <= 0.0):
            raise ValueError(f"{name}: DC capacitor requires finite positive ccap, got {element.ccap}")
        else:
            pass
        if element.nphases is not None and element.nphases != 1:
            raise ValueError(f"{name}: DC capacitor requires nphases 1, got {element.nphases}")
        else:
            pass
        if element.gcap is None:
            logger.add_warning('DC capacitor conductance missing: export ElmScap gcap '
                               '(PowerFactory DC link capacitors read gcap = 0). Open circuit assumes gcap = 0.',
                               device=name)
        elif not math.isfinite(element.gcap) or element.gcap < 0.0:
            raise ValueError(f"{name}: DC capacitor requires finite non-negative gcap, got {element.gcap}")
        elif element.gcap > 0.0:
            raise ValueError(f"{name}: DC capacitor leakage conductance gcap={element.gcap} S is not supported")
        else:
            pass
        return dev.Switch(
            bus_from=bus_from, bus_to=bus_to, name=name,
            idtag=ref_id(element.ID), code=element.for_name,
            active=False, normal_open=True, r=0.0, x=0.0,
            rated_current=element.Curn,
            rate=element.ucn * element.Curn,
        )
    elif bus_from.is_dc or bus_to.is_dc:
        raise ValueError(f"{name}: capacitor cannot connect AC and DC domains")
    else:
        pass

    # Rated power calculation [MVA]
    Ur = element.ucn
    Ir = element.Curn
    Sr = np.sqrt(3) * Ur * Ir

    # Series capacitive reactance [pu]
    Zbase = Ur ** 2 / sbase_mva
    reactance_ohm: float = float(element.xcap)
    if element.ccap is not None:
        # Native PF derives AC reactance from the configured capacitance.
        # An exported xcap can be a rounded or stale derived quantity.
        if (not math.isfinite(element.ccap) or element.ccap <= 0.0
                or not math.isfinite(frequency_hz) or frequency_hz <= 0.0):
            raise ValueError(f"{name}: AC capacitor requires positive finite capacitance and frequency")
        else:
            reactance_ohm = 1.0 / (2.0 * math.pi * frequency_hz * element.ccap)
    else:
        # Older DGS definitions export only the physical series reactance.
        pass
    x = -reactance_ohm / Zbase

    series_reactance = dev.SeriesReactance(
        bus_from=bus_from,
        bus_to=bus_to,
        name=name,
        idtag=ref_id(element.ID),
        active=not element.outserv,
        r=0.0,
        x=x,
        rate=Sr
    )

    return series_reactance


def convert_dgs_to_series_reactance(
        element: ElmSind,
        buses: List[dev.Bus],
        bus_by_terminal_id: Dict[str, dev.Bus],
        stacubic_dict: Dict[str, List[int]],
        cubics_by_obj_id: Dict[str, List[StaCubic]],
        typsind_dict: Dict[str, TypSind],
        logger: Logger,
        sbase_mva: float = 100.0
) -> dev.SeriesReactance | dev.DcLine:
    """
    Convert dgs to series reactance.

    :param element: element parameter.
    :param buses: buses parameter.
    :param bus_by_terminal_id: bus_by_terminal_id parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param cubics_by_obj_id: cubics_by_obj_id parameter.
    :param typsind_dict: typsind_dict parameter.
    :param logger: logger parameter.
    :param sbase_mva: sbase_mva parameter.
    :return: Function result.
    """

    # Resolve buses via StaCubic.fold_id -> ElmTerm.ID -> Bus (same approach as lines/transformers)
    term_ids: List[str] = get_terminal_ids(element_id=element.ID, cubics_by_objid=cubics_by_obj_id)
    if len(term_ids) != 2:
        raise ValueError(
            f"ElmSind '{element.loc_name}' (ID={element.ID}) is not connected to exactly 2 terminals.")

    bus_from, bus_to = get_branch_buses(
        elm_id=element.ID,
        stacubic_dict=stacubic_dict,
        buses=buses,
        cubics_by_objid=cubics_by_obj_id,
        bus_by_term_id=bus_by_terminal_id
    )

    name: str = element.loc_name

    if bus_from.is_dc and bus_to.is_dc:
        # DC resistors use their configured Ohm value; AC uk/Pcu may be zero
        # and must not erase the chopper resistance or change its voltage base.
        if (element.rrea is None and element.xrea is None
                and element.initial_resistance_column_declared
                and element.Rin is not None and math.isfinite(element.Rin)
                and element.Rin > 0.0 and element.ucn > 0.0):
            # Legacy enriched RMS exports declare the initialized resistance
            # as s:Rin. Keep their SeriesReactance shell: the existing logical
            # actuator completion resolves the omitted valve-side terminals.
            return dev.SeriesReactance(
                bus_from=bus_from, bus_to=bus_to, name=name,
                idtag=ref_id(element.ID), code=element.for_name,
                active=not bool(element.outserv),
                r=element.Rin * sbase_mva / (element.ucn * element.ucn),
                x=0.0, rate=element.Sn,
            )
        elif element.rrea is not None or element.xrea is not None:
            if (element.rrea is None or not math.isfinite(element.rrea)
                    or element.rrea <= 0.0 or element.xrea is None
                    or not math.isfinite(element.xrea) or element.xrea < 0.0
                    or bus_from.Vnom <= 0.0 or bus_from.Vnom != bus_to.Vnom):
                raise ValueError(f"{name}: DC reactor requires explicit resistance and compatible DC bases")
            resistance_pu: float = element.rrea * sbase_mva / (bus_from.Vnom * bus_from.Vnom)
            return dev.DcLine(
                bus_from=bus_from, bus_to=bus_to, name=name,
                idtag=ref_id(element.ID), code=element.for_name,
                active=not bool(element.outserv), r=resistance_pu,
                rate=element.Sn,
            )
        # Older exports without usable DC fields use the rated reactor data below.
    elif bus_from.is_dc or bus_to.is_dc:
        raise ValueError(f"{name}: reactor cannot connect AC and DC domains")
    else:
        pass

    # Initialize sequence impedances (p.u.)
    r_pu: float = 1e-20
    x_pu: float = 1e-20
    r0_pu: float = 1e-20
    x0_pu: float = 1e-20
    r2_pu: float = 1e-20
    x2_pu: float = 1e-20

    # --- ElmSind: series reactor / series reactance

    # Prefer the type/template if present (PowerFactory "Type" pattern)
    typ_id: str | None = ref_id(element.typ_id)
    if typ_id == "":
        typ_id = None

    src: ElmSind | TypSind = element
    if typ_id is not None and typ_id in typsind_dict:
        src = typsind_dict[typ_id]

    # PowerFactory ElmSind (as exported in test_export_v5.dgs):
    # - ucn: rated voltage (kV)
    # - Sn : rated power (MVA)
    # - uk : short-circuit voltage (%), gives |Z| in p.u. on device base (Sn, ucn)
    # - Pcu: copper losses (kW) at rated current, gives R in p.u. on device base
    sn_mva: float = float(src.Sn)
    uk_pu_dev: float = float(src.uk) / 100.0
    p_cu_mw: float = float(src.Pcu) / 1000.0

    r_pu_dev: float = p_cu_mw / sn_mva
    z_pu_dev: float = uk_pu_dev
    x_pu_dev: float = math.sqrt(max(0.0, z_pu_dev * z_pu_dev - r_pu_dev * r_pu_dev))

    # Convert from device base (Sn, ucn) to system base (sbase_mva, Vbase)
    v_dev_kv: float = float(src.ucn)
    v_base_kv: float = float(max(float(bus_from.Vnom), float(bus_to.Vnom)))
    v_ratio: float = v_dev_kv / v_base_kv

    scale: float = (sbase_mva / sn_mva) * (v_ratio * v_ratio)

    r_pu = r_pu_dev * scale
    x_pu = x_pu_dev * scale

    # A DC reactor without impedance has no current in its own equation: the
    # export lacks its DC resistance (rrea/xrea), which PowerFactory does use.
    if bus_from.is_dc and bus_to.is_dc and r_pu == 0.0 and x_pu == 0.0:
        logger.add_warning("DC ElmSind without impedance: the export has no rrea/xrea and uk = Pcu = 0; "
                           "export rrea/xrea to keep its DC resistance",
                           device=name, device_class="ElmSind", value=element.ID)
    else:
        pass

    # Exported zero-to-positive ratios define the zero sequence; without them it equals the positive sequence.
    # The alternate impedance fields (ukr, Zd, rrea, xrea, lrea) are readbacks of this same uk/Pcu impedance.
    r0_pu = r_pu * (1.0 if element.R0toR1 is None else float(element.R0toR1))
    x0_pu = x_pu * (1.0 if element.X0toX1 is None else float(element.X0toX1))
    r2_pu = r_pu
    x2_pu = x_pu

    series_reactance = dev.SeriesReactance(
        bus_from=bus_from,
        bus_to=bus_to,
        name=name,
        idtag=ref_id(element.ID),
        active=not element.outserv,
        r=r_pu,
        x=x_pu,
        r0=r0_pu,
        x0=x0_pu,
        r2=r2_pu,
        x2=x2_pu,
        rate=sn_mva
    )

    return series_reactance


def _get_scale_factor(scale0: float, logger: Logger, name: str) -> float:
    """
    Get scale factor.

    :param scale0: scale0 parameter.
    :param logger: logger parameter.
    :param name: name parameter.
    :return: Function result.
    """
    s = scale0
    if s == 0.0:
        return 1.0

    # Heuristic: values > 10 are very likely percentages (e.g., 100 = 100%)
    if s > 10.0:
        logger.add_warning(
            f"looks like percent.",
            device=name,
            device_class="ElmLod",
            value=s,
        )
        return s / 100.0

    return s


def _extract_load_pq(elmlod: ElmLod, logger: Logger) -> Tuple[float, float, float, float, float, float, float, float]:
    """
    Extract load pq.

    :param elmlod: elmlod parameter.
    :param logger: logger parameter.
    :return: Function result.
    """
    name = elmlod.loc_name or ref_id(elmlod.ID) or "Load"

    phase_technology = (elmlod.phtech or "").strip().upper()
    single_phase = phase_technology.startswith("1PH")

    if elmlod.i_sym == 1 and not single_phase:

        # Apply scaling
        scale = _get_scale_factor(scale0=elmlod.scale0, logger=logger, name=name)

        # Active Power [MW]
        pa = elmlod.plinir * scale
        pb = elmlod.plinis * scale
        pc = elmlod.plinit * scale
        p = pa + pb + pc

        # Reactive Power [MVAr]
        qa = elmlod.qlinir * scale
        qb = elmlod.qlinis * scale
        qc = elmlod.qlinit * scale
        q = qa + qb + qc

    elif elmlod.i_sym == 1 and single_phase:

        # Apply scaling
        scale = _get_scale_factor(scale0=elmlod.scale0, logger=logger, name=name)

        # Active Power [MW]
        pa = elmlod.plini * scale
        p = pa

        # Reactive Power [MVAr]
        qa = elmlod.qlini * scale
        q = qa

        # Not connected phases
        pb, pc = 0.0, 0.0
        qb, qc = 0.0, 0.0

    else:
        # Primary: direct P/Q
        p = elmlod.plini
        q = elmlod.qlini

        # Fallback: S + cos(phi)
        if p == 0.0 and q == 0.0:
            s = elmlod.slini
            cosphi = elmlod.coslini

            if s != 0.0 and cosphi != 0.0:
                cosphi = max(min(cosphi, 1.0), -1.0)
                p = s * cosphi
                sinphi = math.sqrt(max(0.0, 1.0 - cosphi * cosphi))
                q = s * sinphi
                logger.add_warning(
                    f"P/Q not provided, derived from slini/coslini.",
                    device=name,
                    device_class="ElmLod",
                    value=q,
                )

        # Apply scaling
        scale = _get_scale_factor(scale0=elmlod.scale0, logger=logger, name=name)
        p *= scale
        q *= scale

        if phase_technology.startswith("1PH"):
            phase_count = 1
        elif phase_technology.startswith("2PH"):
            phase_count = 2
        else:
            phase_count = 3

        # PowerFactory stores balanced P/Q as the total of all connected
        # phases. Keep explicit local phase values so they can be mapped to
        # the resolved N/A/B/C conductors below.
        local_p = p / phase_count
        local_q = q / phase_count
        pa = local_p
        pb = local_p if phase_count >= 2 else 0.0
        pc = local_p if phase_count == 3 else 0.0
        qa = local_q
        qb = local_q if phase_count >= 2 else 0.0
        qc = local_q if phase_count == 3 else 0.0

    return p, pa, pb, pc, q, qa, qb, qc


def map_load_pq_to_global_phases(
        elmlod: ElmLod,
        cubics_by_objid: Dict[str, List[StaCubic]],
        phase_map: PhaseMap,
        local_p: Tuple[float, float, float],
        local_q: Tuple[float, float, float],
        logger: Logger,
) -> Tuple[float, float, float, float, float, float]:
    """
    Map PowerFactory local load phases to VeraGrid A/B/C fields.

    The angular treatment of phase-to-phase loads is deliberately outside
    this mapping. If the DGS phase information is missing, the original local
    order is returned to preserve the previous behaviour.

    :param elmlod: PowerFactory load.
    :param cubics_by_objid: Cubicles grouped by connected element.
    :param phase_map: Resolved terminal-conductor phase map.
    :param local_p: Active power in PowerFactory Phase 1/2/3 order.
    :param local_q: Reactive power in PowerFactory Phase 1/2/3 order.
    :param logger: VeraGrid logger.
    :return: Active and reactive power in VeraGrid P1/P2/P3 order.
    """
    cubics = cubics_by_objid.get(ref_id(elmlod.ID), [])
    if len(cubics) == 0:
        return local_p + local_q

    phase_technology = (elmlod.phtech or "").strip().upper()
    phases = [
        phase
        for phase in get_cubic_phases(cubic=cubics[0], phase_map=phase_map)
        if phase != 0
    ]

    if phase_technology.startswith("1PH"):
        expected_phases = 1
    elif phase_technology.startswith("2PH"):
        expected_phases = 2
    else:
        expected_phases = 3

    if len(phases) < expected_phases:
        if len(phases) > 0:
            logger.add_warning(
                "Incomplete phase mapping for load; keeping local phase order.",
                device=elmlod.loc_name,
                device_class="ElmLod",
                value=phases,
                expected_value=expected_phases,
            )
        return local_p + local_q

    global_p = [0.0, 0.0, 0.0]
    global_q = [0.0, 0.0, 0.0]

    if phase_technology == "1PH PH-PH" and len(phases) >= 2:
        phase_pair = tuple(sorted(phases[:2]))
        branch_idx = {(1, 2): 0, (2, 3): 1, (1, 3): 2}[phase_pair]
        global_p[branch_idx] = local_p[0]
        global_q[branch_idx] = local_q[0]
        return (*global_p, *global_q)

    for local_index, phase in enumerate(phases[:expected_phases]):
        global_index = phase - 1
        global_p[global_index] = local_p[local_index]
        global_q[global_index] = local_q[local_index]

    return (*global_p, *global_q)


def convert_dgs_ward_equivalent_to_load(elmvac: ElmVac,
                                        stacubic_dict: Dict[str, List[int]],
                                        buses: List[dev.Bus],
                                        logger: Logger,
                                        cubics_by_objid: Dict[str, List[StaCubic]],
                                        bus_by_term_id: Dict[str, dev.Bus]) -> Tuple[dev.Bus, dev.Load]:
    """
    Convert dgs ward equivalent to load.

    :param elmvac: elmvac parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmvac.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    name: str = elmvac.loc_name

    constant_p = elmvac.Pload - elmvac.Pgen  # Net constant P active power [MW]
    constant_q = elmvac.Qload - elmvac.Qgen  # Net constant Q reactive power [Mvar]
    constant_g = elmvac.Pzload  # Constant Z active power [MW]
    constant_b = -1 * elmvac.Qzload  # Constant Z reactive power [Mvar]

    load = dev.Load(
        name=name,
        idtag=ref_id(elmvac.ID),
        P=constant_p,
        Q=constant_q,
        G=constant_g,
        B=constant_b,
        active=not bool(elmvac.outserv)
    )

    return bus, load


def convert_dgs_to_load(elmlod: ElmLod,
                        stacubic_dict: Dict[str, List[int]],
                        buses: List[dev.Bus],
                        logger: Logger,
                        cubics_by_objid: Dict[str, List[StaCubic]],
                        bus_by_term_id: Dict[str, dev.Bus],
                        phase_map: PhaseMap,
                        comldf: ComLdf | None,
                        typlod: TypLod | None) -> Tuple[dev.Bus, dev.Load]:
    """
    Convert dgs to load.

    :param elmlod: elmlod parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param phase_map: Resolved terminal-conductor phase map.
    :param comldf: PowerFactory load-flow configuration, if exported.
    :param typlod: PowerFactory type referenced by the load, if available.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmlod.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    p_mw, pa_mw, pb_mw, pc_mw, q_mvar, qa_mvar, qb_mvar, qc_mvar = _extract_load_pq(
        elmlod=elmlod,
        logger=logger,
    )
    pa_mw, pb_mw, pc_mw, qa_mvar, qb_mvar, qc_mvar = map_load_pq_to_global_phases(
        elmlod=elmlod,
        cubics_by_objid=cubics_by_objid,
        phase_map=phase_map,
        local_p=(pa_mw, pb_mw, pc_mw),
        local_q=(qa_mvar, qb_mvar, qc_mvar),
        logger=logger,
    )

    use_voltage_dependency = comldf is not None and int(comldf.iopt_pq) == 1
    is_constant_current = (
            typlod is not None
            and typlod.aP == 0.0
            and typlod.bP == 1.0
            and typlod.aQ == 0.0
            and typlod.bQ == 1.0
    )
    is_constant_impedance = (
            typlod is not None
            and typlod.aP == 0.0
            and typlod.bP == 0.0
            and typlod.aQ == 0.0
            and typlod.bQ == 0.0
    )

    # Use the voltage-dependent model only when PowerFactory enables it.
    if use_voltage_dependency and is_constant_current:

        load = dev.Load(
            name=elmlod.loc_name or f"Load_{ref_id(elmlod.ID)}",
            Ir=p_mw,
            Ir1=pa_mw,
            Ir2=pb_mw,
            Ir3=pc_mw,
            Ii=-1.0 * q_mvar,
            Ii1=-1.0 * qa_mvar,
            Ii2=-1.0 * qb_mvar,
            Ii3=-1.0 * qc_mvar,
            active=not bool(elmlod.outserv)
        )

    # Constant impedance loads
    elif use_voltage_dependency and is_constant_impedance:

        load = dev.Load(
            name=elmlod.loc_name or f"Load_{ref_id(elmlod.ID)}",
            G=p_mw,
            G1=pa_mw,
            G2=pb_mw,
            G3=pc_mw,
            B=-1.0 * q_mvar,
            B1=-1.0 * qa_mvar,
            B2=-1.0 * qb_mvar,
            B3=-1.0 * qc_mvar,
            active=not bool(elmlod.outserv)
        )

    else:

        load = dev.Load(
            name=elmlod.loc_name or f"Load_{ref_id(elmlod.ID)}",
            P=p_mw,
            P1=pa_mw,
            P2=pb_mw,
            P3=pc_mw,
            Q=q_mvar,
            Q1=qa_mvar,
            Q2=qb_mvar,
            Q3=qc_mvar,
            active=not bool(elmlod.outserv)
        )

    # Add the connection type
    if elmlod.phtech == "3PH-'D'":
        load.conn = ShuntConnectionType.Delta
    elif elmlod.phtech == "3PH PH-E":
        load.conn = ShuntConnectionType.GroundedStar
    elif elmlod.phtech == "3PH-'YN'":
        load.conn = ShuntConnectionType.NeutralStar
    elif elmlod.phtech == "2PH PH-E":
        load.conn = ShuntConnectionType.GroundedStar
    elif elmlod.phtech == "2PH-'YN'":
        load.conn = ShuntConnectionType.NeutralStar
    elif elmlod.phtech == "1PH PH-PH":
        load.conn = ShuntConnectionType.Delta
    elif elmlod.phtech == "1PH PH-N":
        load.conn = ShuntConnectionType.NeutralStar
    elif elmlod.phtech == "1PH PH-E":
        load.conn = ShuntConnectionType.GroundedStar
    else:
        load.conn = ShuntConnectionType.GroundedStar

    # Events reference the native FID, not the display name or a generated UUID.
    load.idtag = ref_id(elmlod.ID)
    return bus, load


def _set_generator_load_flow_sequences(gen: dev.Generator | dev.StaticGenerator, source: ElmGenstat,
                                       Sbase: float, logger: Logger) -> None:
    """Import the physical connection and available load-flow sequence impedances.

    :param gen: Voltage-controlled or fixed-power sequence injection to populate.
    :param source: ElmGenstat with optional advanced load-flow fields.
    :param Sbase: Circuit power base in MVA.
    :param logger: Import diagnostics; missing values must not become short circuits.
    """
    if source.phtech not in (PowerFactoryGeneratorTechnology.ThreePhase,
                             PowerFactoryGeneratorTechnology.ThreePhaseEarth):
        logger.add_warning('Generator sequence response not imported: missing or unsupported phase technology.',
                           device=gen.name)
        return
    else:
        technology: PowerFactoryGeneratorTechnology = PowerFactoryGeneratorTechnology(source.phtech)
    # Reuse the injection connection, which also governs manually created generators.
    if technology == PowerFactoryGeneratorTechnology.ThreePhase:
        gen.conn = ShuntConnectionType.FloatingStar
    elif source.nneutral == 0:
        gen.conn = ShuntConnectionType.GroundedStar
    elif source.nneutral in (1, 2):
        gen.conn = ShuntConnectionType.NeutralStar
        logger.add_warning('Generator has an explicit neutral connection unsupported by U1 power flow.',
                           device=gen.name)
    else:
        logger.add_warning('Generator sequence response not imported: export a valid nneutral connection.',
                           device=gen.name)
        return
    if not np.isfinite(source.sgn) or source.sgn <= 0.0 or not np.isfinite(Sbase) or Sbase <= 0.0:
        logger.add_warning('Generator sequence response not imported: invalid power base.', device=gen.name)
        return
    else:
        factor: float = Sbase / source.sgn

    # Preserve provided Z0 even when blocked; the connection determines whether it acts.
    if source.r0 is not None and source.x0 is not None:
        z0: complex = complex(source.r0, source.x0) * factor
        if np.isfinite(z0) and abs(z0) >= 1e-12:
            gen.R0, gen.X0 = z0.real, z0.imag
        else:
            logger.add_warning('Generator Z0 not imported: impedance must be finite and nonzero.', device=gen.name)
    elif technology == PowerFactoryGeneratorTechnology.ThreePhaseEarth:
        logger.add_warning('Generator Z0 response omitted: export both r0 and x0.', device=gen.name)
    else:
        pass
    if source.r2 is not None and source.x2 is not None:
        z2: complex = complex(source.r2, source.x2) * factor
        if np.isfinite(z2) and abs(z2) >= 1e-12:
            gen.R2, gen.X2 = z2.real, z2.imag
        else:
            logger.add_warning('Generator Z2 response omitted: impedance must be finite and nonzero.', device=gen.name)
    else:
        logger.add_warning('Generator Z2 response omitted: export both r2 and x2.', device=gen.name)


def set_dgs_genstat_qv_droop(gen: dev.Generator, elmgenstat: ElmGenstat, logger: Logger) -> None:
    """
    Give a generator imported from an ElmGenstat the PowerFactory percentage Q-V droop, with its Q limits.

    PF: Q = 100 sgn / ddroop (usetp - u) + qgini, clipped to the Q capability (TechRef Static Generator).
    VeraGrid's generator droop multiplies a gain by Qmax, is centred on Q=0 and clips to the Q limits,
    which the static generator Q-V droop does not. A capability curve applied later replaces the limits.

    :param gen: Generator converted from the ElmGenstat.
    :param elmgenstat: Source ElmGenstat in voltage-droop mode.
    :param logger: Logger receiving the units imported without exported Q limits.
    :return: None.
    """
    # Reactive limits of one unit: PF q_min/q_max are pu of that unit's sgn; cQ_min/cQ_max are the MVAr fallback.
    qmin: float
    qmax: float
    if elmgenstat.q_min is not None and elmgenstat.q_max is not None:
        qmin = float(elmgenstat.q_min) * float(elmgenstat.sgn)
        qmax = float(elmgenstat.q_max) * float(elmgenstat.sgn)
    elif elmgenstat.cQ_min != 0.0 or elmgenstat.cQ_max != 0.0:
        qmin = float(elmgenstat.cQ_min)
        qmax = float(elmgenstat.cQ_max)
    else:
        # Without exported limits the rated power bounds Q and is the droop gain base.
        qmin = -float(elmgenstat.sgn)
        qmax = float(elmgenstat.sgn)
        logger.add_warning("ElmGenstat Q limits not exported; the droop is clipped to +/- sgn",
                           device=gen.name, device_class="ElmGenstat", device_property="q_max")

    if (not math.isfinite(elmgenstat.ddroop) or elmgenstat.ddroop <= 0.0
            or not math.isfinite(elmgenstat.sgn) or elmgenstat.sgn <= 0.0):
        raise ValueError(f"{gen.name}: percentage Q-V droop requires positive ddroop and sgn")
    elif not math.isfinite(qmax) or qmax <= 0.0:
        raise ValueError(f"{gen.name}: converting voltage droop to k_droop requires a positive finite Qmax")
    else:
        # The PF slope in Mvar per pu becomes a gain on Qmax; the zero-Q voltage absorbs qgini.
        slope: float = 100.0 * float(elmgenstat.sgn) / float(elmgenstat.ddroop)
        gen.Qmin = qmin
        gen.Qmax = qmax
        gen.k_droop = slope / qmax
        gen.Vset = float(elmgenstat.usetp) + float(elmgenstat.qgini) / slope
        gen.control_mode = GeneratorControlMode.QVDroop


def convert_dgs_staticgen_to_gen(elmgenstat: ElmGenstat,
                                 stacubic_dict: Dict[str, List[int]],
                                 buses: List[dev.Bus],
                                 logger: Logger,
                                 cubics_by_objid: Dict[str, List[StaCubic]],
                                 bus_by_term_id: Dict[str, dev.Bus],
                                 parallel_index: int = 0,
                                 parallel_count: int = 1,
                                 Sbase: float = 100.0,
                                 switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> Tuple[dev.Bus, dev.Generator]:
    """
    Convert dgs staticgen to gen.

    :param elmgenstat: elmgenstat parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :param Sbase: Circuit base for imported sequence impedances.
    :param switch_by_cubic_id: Imported cubicle switches, or None when unavailable.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmgenstat.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    generator_name = get_non_empty_name(elmgenstat.loc_name, f"{ref_id(elmgenstat.ID)}")
    generator_name = get_parallel_device_name(generator_name, parallel_index, parallel_count)
    generator_idtag = get_parallel_device_idtag(ref_id(elmgenstat.ID), parallel_index, parallel_count)

    # Constant-Q terminals provide specified Q, rather than a voltage constraint.
    control_mode: GeneratorControlMode = (
        GeneratorControlMode.Q if elmgenstat.av_mode == "constq" else GeneratorControlMode.V)
    gen = dev.Generator(
        name=generator_name,
        idtag=generator_idtag,
        P=float(elmgenstat.pgini),
        Q=float(elmgenstat.qgini),
        control_mode=control_mode,
        vset=float(elmgenstat.usetp),
        Snom=float(elmgenstat.sgn),
        active=not bool(elmgenstat.outserv),
    )

    _set_generator_load_flow_sequences(gen=gen, source=elmgenstat, Sbase=Sbase, logger=logger)

    apply_cubicle_switch_state(device=gen, element_id=elmgenstat.ID,
                               cubics_by_objid=cubics_by_objid, switch_by_cubic_id=switch_by_cubic_id)
    # Only a connected, in-service source can declare a reference. Leave other declarations intact.
    if gen.active and int(elmgenstat.ip_ctrl) == 1:
        bus.set_is_slack_at(t=None, val=True, scn_idx=0)
    else:
        pass

    return bus, gen


def convert_dgs_staticgen_to_battery(elmgenstat: ElmGenstat,
                                     stacubic_dict: Dict[str, List[int]],
                                     buses: List[dev.Bus],
                                     logger: Logger,
                                     cubics_by_objid: Dict[str, List[StaCubic]],
                                     bus_by_term_id: Dict[str, dev.Bus],
                                     parallel_index: int = 0,
                                     parallel_count: int = 1,
                                     Sbase: float = 100.0) -> Tuple[dev.Bus, dev.Battery]:
    """
    Convert dgs staticgen to battery.

    :param elmgenstat: elmgenstat parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :param Sbase: Circuit power base in MVA.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmgenstat.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    name = get_non_empty_name(elmgenstat.loc_name, f"Storage_{ref_id(elmgenstat.ID)}")
    name = get_parallel_device_name(name, parallel_index, parallel_count)
    battery_idtag = get_parallel_device_idtag(ref_id(elmgenstat.ID), parallel_index, parallel_count)

    # Power Factor from P and Q
    P = float(elmgenstat.pgini)
    Q = float(elmgenstat.qgini)
    pf = np.cos(np.atan(Q / (P + 1e-20)))

    battery = dev.Battery(
        name=name,
        idtag=battery_idtag,
        P=P,
        Q=Q,
        control_mode=GeneratorControlMode.Q,
        Snom=float(elmgenstat.sgn),
        active=not bool(elmgenstat.outserv)
    )

    _set_generator_load_flow_sequences(gen=battery, source=elmgenstat, Sbase=Sbase, logger=logger)

    return bus, battery


def convert_dgs_to_static_gen(elmgenstat: ElmGenstat,
                              stacubic_dict: Dict[str, List[int]],
                              buses: List[dev.Bus],
                              logger: Logger,
                              cubics_by_objid: Dict[str, List[StaCubic]],
                              bus_by_term_id: Dict[str, dev.Bus],
                              parallel_index: int = 0,
                              parallel_count: int = 1,
                              Sbase: float = 100.0,
                              switch_by_cubic_id: Dict[str, StaSwitch] | None = None) -> Tuple[dev.Bus, dev.StaticGenerator]:
    """
    Convert dgs to static gen.

    :param elmgenstat: elmgenstat parameter.
    :param stacubic_dict: stacubic_dict parameter.
    :param buses: buses parameter.
    :param logger: logger parameter.
    :param cubics_by_objid: cubics_by_objid parameter.
    :param bus_by_term_id: bus_by_term_id parameter.
    :param parallel_index: parallel_index parameter.
    :param parallel_count: parallel_count parameter.
    :param Sbase: Circuit base for imported sequence impedances.
    :param switch_by_cubic_id: Imported cubicle switches, or None when unavailable.
    :return: Function result.
    """
    bus = get_injection_bus(elm_id=elmgenstat.ID,
                            stacubic_dict=stacubic_dict,
                            buses=buses,
                            cubics_by_objid=cubics_by_objid,
                            bus_by_term_id=bus_by_term_id)

    generator_name = get_non_empty_name(elmgenstat.loc_name, f"StaticGen_{ref_id(elmgenstat.ID)}")
    generator_name = get_parallel_device_name(generator_name, parallel_index, parallel_count)
    generator_idtag = get_parallel_device_idtag(ref_id(elmgenstat.ID), parallel_index, parallel_count)

    stagen = dev.StaticGenerator(
        name=generator_name,
        idtag=generator_idtag,
        P=float(elmgenstat.pgini),
        Q=float(elmgenstat.qgini),
        Snom=float(elmgenstat.sgn),
        active=not bool(elmgenstat.outserv)
    )

    # Storage droop uses the existing AC control unless VSC import was explicitly requested.
    # HVDC terminals are imported as generators (convert_dgs_staticgen_to_gen), whose droop has Q limits.
    if elmgenstat.cCategory == 'Storage' and elmgenstat.av_mode == 'vdroop':
        stagen.control_mode = StaticGeneratorControlMode.QVDroop
        stagen.Vset = float(elmgenstat.usetp)
        stagen.droop = float(elmgenstat.ddroop)
        stagen.Vset_min = float(elmgenstat.usp_min)
        stagen.Vset_max = float(elmgenstat.usp_max)
    else:
        pass

    _set_generator_load_flow_sequences(gen=stagen, source=elmgenstat, Sbase=Sbase, logger=logger)

    apply_cubicle_switch_state(device=stagen, element_id=elmgenstat.ID,
                               cubics_by_objid=cubics_by_objid, switch_by_cubic_id=switch_by_cubic_id)
    # Only a connected, in-service source can declare a reference. Leave other declarations intact.
    if stagen.active and int(elmgenstat.ip_ctrl) == 1:
        bus.set_is_slack_at(t=None, val=True, scn_idx=0)
    else:
        pass

    return bus, stagen
