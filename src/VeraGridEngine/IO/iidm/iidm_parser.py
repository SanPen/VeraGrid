# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import bz2
from typing import Dict, List
import xml.etree.ElementTree as ET
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.iidm.devices import (
    AcDcConverterControlMode,
    ConvertersMode,
    EnergySource,
    IidmAlias,
    IidmArea,
    IidmAreaBoundary,
    IidmBattery,
    IidmBus,
    IidmBusbarSection,
    IidmCalculatedBus,
    IidmCircuit,
    IidmDanglingLine,
    IidmDcGround,
    IidmDcLine,
    IidmDcNode,
    IidmDcSwitch,
    IidmDroopCurve,
    IidmDroopCurveSegment,
    IidmExponentialLoadModel,
    IidmFictitiousInjection,
    IidmGenerator,
    IidmGround,
    IidmHvdcLine,
    IidmInternalConnection,
    IidmLccConverterStation,
    IidmLine,
    IidmLineCommutatedConverter,
    IidmLinePosition,
    IidmLoad,
    IidmObject,
    IidmOverloadManagementSystem,
    IidmPhaseTapChanger,
    IidmPhaseTapChangerStep,
    IidmPoint,
    IidmProperty,
    IidmRatioTapChanger,
    IidmRatioTapChangerStep,
    IidmRawExtension,
    IidmReactiveLimits,
    IidmShunt,
    IidmShuntSection,
    IidmStaticVarCompensator,
    IidmSubstation,
    IidmSubstationPosition,
    IidmSwitch,
    IidmTerminalRef,
    IidmThreeWindingsTransformer,
    IidmTieLine,
    IidmTripping,
    IidmTwoWindingsTransformer,
    IidmVoltageAngleLimit,
    IidmVoltageLevel,
    IidmVoltageSourceConverter,
    IidmVscConverterStation,
    IidmZipLoadModel,
    LineCommutatedConverterReactiveModel,
    LoadType,
    PhaseRegulationMode,
    RatioRegulationMode,
    ShuntModelType,
    Side,
    StaticVarCompensatorRegulationMode,
    SwitchKind,
    TopologyKind,
)


def _strip_ns(tag: str) -> str:
    """
    Strip XML namespace prefix from a tag name.

    :param tag: XML element tag.
    :return: Local tag name without namespace.
    """
    if "}" in tag:
        return tag.split("}")[-1]
    else:
        return tag


def _extract_version(tag: str) -> str:
    """
    Extract IIDM version string from root XML namespace URI.

    :param tag: Root XML element tag.
    :return: Version string such as '1_12', or '1_12' if absent.
    """
    if tag.startswith("{") and "}" in tag:
        ns: str = tag[1:].split("}")[0]
        parts: List[str] = ns.rstrip("/").split("/")
        if len(parts) > 0 and "_" in parts[-1]:
            return parts[-1]
        else:
            return "1_12"
    else:
        return "1_12"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    """
    Parse an XML boolean attribute string.

    :param value: Attribute string or None.
    :param default: Default value when attribute is None.
    :return: Parsed boolean.
    """
    if value is None:
        return default
    else:
        return value.strip().lower() == "true"


def _parse_opt_float(value: str | None) -> float | None:
    """
    Parse an optional float attribute string.

    :param value: Attribute string or None.
    :return: Float value or None.
    """
    if value is None or value == "":
        return None
    else:
        return float(value)


def _parse_float(value: str | None, default: float = 0.0) -> float:
    """
    Parse a float attribute string with a fallback default.

    :param value: Attribute string or None.
    :param default: Default float value.
    :return: Parsed float.
    """
    if value is None or value == "":
        return default
    else:
        return float(value)


def _parse_opt_int(value: str | None) -> int | None:
    """
    Parse an optional integer attribute string.

    :param value: Attribute string or None.
    :return: Integer value or None.
    """
    if value is None or value == "":
        return None
    else:
        return int(value)


def _parse_int(value: str | None, default: int = 0) -> int:
    """
    Parse an integer attribute string with a fallback default.

    :param value: Attribute string or None.
    :param default: Default integer value.
    :return: Parsed integer.
    """
    if value is None or value == "":
        return default
    else:
        return int(value)


def _parse_side(value: str | None) -> Side | None:
    """
    Parse an IIDM Side enum from string.

    :param value: Side string or None.
    :return: Side enum or None.
    """
    if value == "ONE":
        return Side.ONE
    elif value == "TWO":
        return Side.TWO
    elif value == "THREE":
        return Side.THREE
    else:
        return None


def _parse_topology_kind(value: str | None) -> TopologyKind:
    """
    Parse an IIDM TopologyKind enum from string.

    :param value: Topology kind string.
    :return: TopologyKind enum.
    """
    if value == "NODE_BREAKER":
        return TopologyKind.NODE_BREAKER
    else:
        return TopologyKind.BUS_BREAKER


def _parse_switch_kind(value: str | None) -> SwitchKind:
    """
    Parse an IIDM SwitchKind enum from string.

    :param value: Switch kind string.
    :return: SwitchKind enum.
    """
    if value == "DISCONNECTOR":
        return SwitchKind.DISCONNECTOR
    elif value == "LOAD_BREAK_SWITCH":
        return SwitchKind.LOAD_BREAK_SWITCH
    else:
        return SwitchKind.BREAKER


def _parse_energy_source(value: str | None) -> EnergySource:
    """
    Parse an IIDM EnergySource enum from string.

    :param value: Energy source string.
    :return: EnergySource enum.
    """
    if value == "HYDRO":
        return EnergySource.HYDRO
    elif value == "NUCLEAR":
        return EnergySource.NUCLEAR
    elif value == "WIND":
        return EnergySource.WIND
    elif value == "THERMAL":
        return EnergySource.THERMAL
    elif value == "SOLAR":
        return EnergySource.SOLAR
    else:
        return EnergySource.OTHER


def _parse_load_type(value: str | None) -> LoadType:
    """
    Parse an IIDM LoadType enum from string.

    :param value: Load type string.
    :return: LoadType enum.
    """
    if value == "AUXILIARY":
        return LoadType.AUXILIARY
    elif value == "FICTITIOUS":
        return LoadType.FICTITIOUS
    else:
        return LoadType.UNDEFINED


def _parse_ratio_regulation_mode(value: str | None) -> RatioRegulationMode:
    """
    Parse an IIDM RatioRegulationMode enum from string.

    :param value: Regulation mode string.
    :return: RatioRegulationMode enum.
    """
    if value == "REACTIVE_POWER":
        return RatioRegulationMode.REACTIVE_POWER
    else:
        return RatioRegulationMode.VOLTAGE


def _parse_phase_regulation_mode(value: str | None) -> PhaseRegulationMode:
    """
    Parse an IIDM PhaseRegulationMode enum from string.

    :param value: Regulation mode string.
    :return: PhaseRegulationMode enum.
    """
    if value == "ACTIVE_POWER_CONTROL":
        return PhaseRegulationMode.ACTIVE_POWER_CONTROL
    elif value == "FIXED_TAP":
        return PhaseRegulationMode.FIXED_TAP
    else:
        return PhaseRegulationMode.CURRENT_LIMITER


def _parse_svc_regulation_mode(value: str | None) -> StaticVarCompensatorRegulationMode:
    """
    Parse an IIDM StaticVarCompensatorRegulationMode enum from string.

    :param value: Regulation mode string.
    :return: StaticVarCompensatorRegulationMode enum.
    """
    if value == "VOLTAGE":
        return StaticVarCompensatorRegulationMode.VOLTAGE
    elif value == "REACTIVE_POWER":
        return StaticVarCompensatorRegulationMode.REACTIVE_POWER
    else:
        return StaticVarCompensatorRegulationMode.OFF


def _parse_converters_mode(value: str | None) -> ConvertersMode:
    """
    Parse an IIDM ConvertersMode enum from string.

    :param value: Converters mode string.
    :return: ConvertersMode enum.
    """
    if value == "SIDE_1_INVERTER_SIDE_2_RECTIFIER":
        return ConvertersMode.SIDE_1_INVERTER_SIDE_2_RECTIFIER
    else:
        return ConvertersMode.SIDE_1_RECTIFIER_SIDE_2_INVERTER


def _parse_ac_dc_control_mode(value: str | None) -> AcDcConverterControlMode:
    """
    Parse an IIDM AcDcConverterControlMode enum from string.

    :param value: Control mode string.
    :return: AcDcConverterControlMode enum.
    """
    if value == "V_DC":
        return AcDcConverterControlMode.V_DC
    elif value == "P_PCC_DROOP":
        return AcDcConverterControlMode.P_PCC_DROOP
    else:
        return AcDcConverterControlMode.P_PCC


def _parse_lcc_reactive_model(value: str | None) -> LineCommutatedConverterReactiveModel:
    """
    Parse an IIDM LineCommutatedConverterReactiveModel enum from string.

    :param value: Reactive model string.
    :return: LineCommutatedConverterReactiveModel enum.
    """
    if value == "CALCULATED_POWER_FACTOR":
        return LineCommutatedConverterReactiveModel.CALCULATED_POWER_FACTOR
    else:
        return LineCommutatedConverterReactiveModel.FIXED_POWER_FACTOR


def _parse_aliases_and_properties(elem: ET.Element, target: IidmObject) -> None:
    """
    Parse alias and property child elements into an IidmObject.

    :param elem: Parent XML element.
    :param target: Destination IidmObject.
    """
    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "alias":
            target.aliases.append(
                IidmAlias(
                    value=child.text if child.text is not None else "",
                    alias_type=child.attrib.get("type", ""),
                )
            )
        elif tag == "property":
            target.properties.append(
                IidmProperty(
                    name=child.attrib.get("name", ""),
                    value=child.attrib.get("value", ""),
                )
            )
        else:
            pass


def _parse_load(elem: ET.Element) -> IidmLoad:
    """
    Parse a load XML element including optional zipModel or exponentialModel.

    :param elem: Load XML element.
    :return: IidmLoad instance.
    """
    zip_model: IidmZipLoadModel | None = None
    exp_model: IidmExponentialLoadModel | None = None
    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "zipModel":
            zip_model = IidmZipLoadModel(
                c0p=_parse_float(child.attrib.get("c0p", None), 1.0),
                c1p=_parse_float(child.attrib.get("c1p", None), 0.0),
                c2p=_parse_float(child.attrib.get("c2p", None), 0.0),
                c0q=_parse_float(child.attrib.get("c0q", None), 1.0),
                c1q=_parse_float(child.attrib.get("c1q", None), 0.0),
                c2q=_parse_float(child.attrib.get("c2q", None), 0.0),
            )
        elif tag == "exponentialModel":
            exp_model = IidmExponentialLoadModel(
                np_val=_parse_float(child.attrib.get("np", None), 0.0),
                nq_val=_parse_float(child.attrib.get("nq", None), 0.0),
            )
        else:
            pass

    ld: IidmLoad = IidmLoad(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        bus=elem.attrib.get("bus", ""),
        connectable_bus=elem.attrib.get("connectableBus", ""),
        node=_parse_opt_int(elem.attrib.get("node", None)),
        load_type=_parse_load_type(elem.attrib.get("loadType", None)),
        p0=_parse_float(elem.attrib.get("p0", None), 0.0),
        q0=_parse_float(elem.attrib.get("q0", None), 0.0),
        p=_parse_opt_float(elem.attrib.get("p", None)),
        q=_parse_opt_float(elem.attrib.get("q", None)),
        zip_model=zip_model,
        exponential_model=exp_model,
    )
    _parse_aliases_and_properties(elem, ld)
    return ld


def _parse_droop_curve(elem: ET.Element) -> IidmDroopCurve:
    """
    Parse a droopCurve XML element.

    :param elem: droopCurve XML element.
    :return: IidmDroopCurve instance.
    """
    curve: IidmDroopCurve = IidmDroopCurve()
    child: ET.Element
    for child in elem:
        if _strip_ns(child.tag) == "segment":
            curve.segments.append(
                IidmDroopCurveSegment(
                    min_v=_parse_float(child.attrib.get("minV", None), 0.0),
                    max_v=_parse_float(child.attrib.get("maxV", None), 0.0),
                    k=_parse_float(child.attrib.get("k", None), 0.0),
                )
            )
        else:
            pass
    return curve


def _parse_detailed_vsc(elem: ET.Element) -> IidmVoltageSourceConverter:
    """
    Parse a detailed voltageSourceConverter XML element.

    :param elem: voltageSourceConverter XML element.
    :return: IidmVoltageSourceConverter instance.
    """
    pcc_term: IidmTerminalRef | None = None
    droop_curve: IidmDroopCurve | None = None
    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "pccTerminal":
            pcc_term = _parse_terminal_ref(child)
        elif tag == "droopCurve":
            droop_curve = _parse_droop_curve(child)
        else:
            pass

    vsc: IidmVoltageSourceConverter = IidmVoltageSourceConverter(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        dc_node1=elem.attrib.get("dcNode1", ""),
        dc_connected1=_parse_bool(elem.attrib.get("dcConnected1", None), True),
        dc_node2=elem.attrib.get("dcNode2", ""),
        dc_connected2=_parse_bool(elem.attrib.get("dcConnected2", None), True),
        idle_loss=_parse_float(elem.attrib.get("idleLoss", None), 0.0),
        switching_loss=_parse_float(elem.attrib.get("switchingLoss", None), 0.0),
        resistive_loss=_parse_float(elem.attrib.get("resistiveLoss", None), 0.0),
        control_mode=_parse_ac_dc_control_mode(elem.attrib.get("controlMode", None)),
        target_p=_parse_opt_float(elem.attrib.get("targetP", None)),
        target_vdc=_parse_opt_float(elem.attrib.get("targetVdc", None)),
        node1=_parse_opt_int(elem.attrib.get("node1", None)),
        bus1=elem.attrib.get("bus1", ""),
        connectable_bus1=elem.attrib.get("connectableBus1", ""),
        node2=_parse_opt_int(elem.attrib.get("node2", None)),
        bus2=elem.attrib.get("bus2", ""),
        connectable_bus2=elem.attrib.get("connectableBus2", ""),
        voltage_regulator_on=_parse_bool(elem.attrib.get("voltageRegulatorOn", None), False),
        voltage_setpoint=_parse_opt_float(elem.attrib.get("voltageSetpoint", None)),
        reactive_power_setpoint=_parse_opt_float(elem.attrib.get("reactivePowerSetpoint", None)),
        pcc_terminal=pcc_term,
        droop_curve=droop_curve,
        reactive_limits=_parse_reactive_limits(elem),
        p1=_parse_opt_float(elem.attrib.get("p1", None)),
        q1=_parse_opt_float(elem.attrib.get("q1", None)),
        p2=_parse_opt_float(elem.attrib.get("p2", None)),
        q2=_parse_opt_float(elem.attrib.get("q2", None)),
        dc_p1=_parse_opt_float(elem.attrib.get("dcP1", None)),
        dc_i1=_parse_opt_float(elem.attrib.get("dcI1", None)),
        dc_p2=_parse_opt_float(elem.attrib.get("dcP2", None)),
        dc_i2=_parse_opt_float(elem.attrib.get("dcI2", None)),
    )
    _parse_aliases_and_properties(elem, vsc)
    return vsc


def _parse_detailed_lcc(elem: ET.Element) -> IidmLineCommutatedConverter:
    """
    Parse a detailed lineCommutatedConverter XML element.

    :param elem: lineCommutatedConverter XML element.
    :return: IidmLineCommutatedConverter instance.
    """
    pcc_term: IidmTerminalRef | None = None
    droop_curve: IidmDroopCurve | None = None
    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "pccTerminal":
            pcc_term = _parse_terminal_ref(child)
        elif tag == "droopCurve":
            droop_curve = _parse_droop_curve(child)
        else:
            pass

    lcc: IidmLineCommutatedConverter = IidmLineCommutatedConverter(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        dc_node1=elem.attrib.get("dcNode1", ""),
        dc_connected1=_parse_bool(elem.attrib.get("dcConnected1", None), True),
        dc_node2=elem.attrib.get("dcNode2", ""),
        dc_connected2=_parse_bool(elem.attrib.get("dcConnected2", None), True),
        idle_loss=_parse_float(elem.attrib.get("idleLoss", None), 0.0),
        switching_loss=_parse_float(elem.attrib.get("switchingLoss", None), 0.0),
        resistive_loss=_parse_float(elem.attrib.get("resistiveLoss", None), 0.0),
        control_mode=_parse_ac_dc_control_mode(elem.attrib.get("controlMode", None)),
        target_p=_parse_opt_float(elem.attrib.get("targetP", None)),
        target_vdc=_parse_opt_float(elem.attrib.get("targetVdc", None)),
        node1=_parse_opt_int(elem.attrib.get("node1", None)),
        bus1=elem.attrib.get("bus1", ""),
        connectable_bus1=elem.attrib.get("connectableBus1", ""),
        node2=_parse_opt_int(elem.attrib.get("node2", None)),
        bus2=elem.attrib.get("bus2", ""),
        connectable_bus2=elem.attrib.get("connectableBus2", ""),
        reactive_model=_parse_lcc_reactive_model(elem.attrib.get("reactiveModel", None)),
        power_factor=_parse_float(elem.attrib.get("powerFactor", None), 1.0),
        pcc_terminal=pcc_term,
        droop_curve=droop_curve,
        p1=_parse_opt_float(elem.attrib.get("p1", None)),
        q1=_parse_opt_float(elem.attrib.get("q1", None)),
        p2=_parse_opt_float(elem.attrib.get("p2", None)),
        q2=_parse_opt_float(elem.attrib.get("q2", None)),
        dc_p1=_parse_opt_float(elem.attrib.get("dcP1", None)),
        dc_i1=_parse_opt_float(elem.attrib.get("dcI1", None)),
        dc_p2=_parse_opt_float(elem.attrib.get("dcP2", None)),
        dc_i2=_parse_opt_float(elem.attrib.get("dcI2", None)),
    )
    _parse_aliases_and_properties(elem, lcc)
    return lcc


def _parse_overload_management_system(elem: ET.Element) -> IidmOverloadManagementSystem:
    """
    Parse an overloadManagementSystem XML element.

    :param elem: overloadManagementSystem XML element.
    :return: IidmOverloadManagementSystem instance.
    """
    oms: IidmOverloadManagementSystem = IidmOverloadManagementSystem(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        enabled=_parse_bool(elem.attrib.get("enabled", None), True),
        monitored_element_id=elem.attrib.get("monitoredElementId", ""),
        side=_parse_side(elem.attrib.get("side", None)),
    )
    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "branchTripping":
            oms.trippings.append(
                IidmTripping(
                    tripping_type="branchTripping",
                    key=child.attrib.get("key", ""),
                    name=child.attrib.get("name", ""),
                    current_limit=_parse_float(child.attrib.get("currentLimit", None), 0.0),
                    open_action=_parse_bool(child.attrib.get("openAction", None), True),
                    target_id=child.attrib.get("branchId", ""),
                    side=_parse_side(child.attrib.get("side", None)),
                )
            )
        elif tag == "switchTripping":
            oms.trippings.append(
                IidmTripping(
                    tripping_type="switchTripping",
                    key=child.attrib.get("key", ""),
                    name=child.attrib.get("name", ""),
                    current_limit=_parse_float(child.attrib.get("currentLimit", None), 0.0),
                    open_action=_parse_bool(child.attrib.get("openAction", None), True),
                    target_id=child.attrib.get("switchId", ""),
                )
            )
        elif tag == "threeWindingsTransformerTripping":
            oms.trippings.append(
                IidmTripping(
                    tripping_type="threeWindingsTransformerTripping",
                    key=child.attrib.get("key", ""),
                    name=child.attrib.get("name", ""),
                    current_limit=_parse_float(child.attrib.get("currentLimit", None), 0.0),
                    open_action=_parse_bool(child.attrib.get("openAction", None), True),
                    target_id=child.attrib.get("threeWindingsTransformerId", ""),
                    side=_parse_side(child.attrib.get("side", None)),
                )
            )
        else:
            pass
    return oms


def _parse_terminal_ref(elem: ET.Element) -> IidmTerminalRef:
    """
    Parse a terminalRef XML element.

    :param elem: XML element.
    :return: IidmTerminalRef instance.
    """
    return IidmTerminalRef(
        id_=elem.attrib.get("id", ""),
        side=_parse_side(elem.attrib.get("side", None)),
    )


def _parse_reactive_limits(parent: ET.Element) -> IidmReactiveLimits:
    """
    Parse minMaxReactiveLimits or reactiveCapabilityCurve child elements.

    :param parent: Parent XML element.
    :return: IidmReactiveLimits instance.
    """
    limits: IidmReactiveLimits = IidmReactiveLimits()
    child: ET.Element
    for child in parent:
        tag: str = _strip_ns(child.tag)
        if tag == "minMaxReactiveLimits":
            limits.is_curve = False
            limits.minQ = _parse_float(child.attrib.get("minQ", None), -9999.99)
            limits.maxQ = _parse_float(child.attrib.get("maxQ", None), 9999.99)
        elif tag == "reactiveCapabilityCurve":
            limits.is_curve = True
            limits.points = list()
            pt_elem: ET.Element
            for pt_elem in child:
                if _strip_ns(pt_elem.tag) == "point":
                    limits.points.append(
                        IidmPoint(
                            p=_parse_float(pt_elem.attrib.get("p", None), 0.0),
                            min_q=_parse_float(pt_elem.attrib.get("minQ", None), -9999.99),
                            max_q=_parse_float(pt_elem.attrib.get("maxQ", None), 9999.99),
                        )
                    )
                else:
                    pass
            if len(limits.points) > 0:
                limits.minQ = min([pt.minQ for pt in limits.points])
                limits.maxQ = max([pt.maxQ for pt in limits.points])
            else:
                pass
        else:
            pass
    return limits


def _parse_ratio_tap_changer(elem: ET.Element) -> IidmRatioTapChanger:
    """
    Parse a ratioTapChanger XML element.

    :param elem: ratioTapChanger XML element.
    :return: IidmRatioTapChanger instance.
    """
    reg_val: float | None = _parse_opt_float(elem.attrib.get("regulationValue", None))
    if reg_val is None:
        reg_val = _parse_opt_float(elem.attrib.get("targetV", None))
    else:
        pass

    rtc: IidmRatioTapChanger = IidmRatioTapChanger(
        low_tap_position=_parse_int(elem.attrib.get("lowTapPosition", None), 0),
        tap_position=_parse_int(elem.attrib.get("tapPosition", None), 0),
        load_tap_changing_capabilities=_parse_bool(elem.attrib.get("loadTapChangingCapabilities", None), False),
        regulating=_parse_bool(elem.attrib.get("regulating", None), False),
        regulation_mode=_parse_ratio_regulation_mode(elem.attrib.get("regulationMode", None)),
        regulation_value=reg_val,
        target_deadband=_parse_float(elem.attrib.get("targetDeadband", None), 0.0),
    )

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "terminalRef":
            rtc.terminalRef = _parse_terminal_ref(child)
        elif tag == "step":
            rtc.steps.append(
                IidmRatioTapChangerStep(
                    rho=_parse_float(child.attrib.get("rho", None), 1.0),
                    r=_parse_float(child.attrib.get("r", None), 0.0),
                    x=_parse_float(child.attrib.get("x", None), 0.0),
                    g=_parse_float(child.attrib.get("g", None), 0.0),
                    b=_parse_float(child.attrib.get("b", None), 0.0),
                )
            )
        else:
            pass

    return rtc


def _parse_phase_tap_changer(elem: ET.Element) -> IidmPhaseTapChanger:
    """
    Parse a phaseTapChanger XML element.

    :param elem: phaseTapChanger XML element.
    :return: IidmPhaseTapChanger instance.
    """
    ptc: IidmPhaseTapChanger = IidmPhaseTapChanger(
        low_tap_position=_parse_int(elem.attrib.get("lowTapPosition", None), 0),
        tap_position=_parse_int(elem.attrib.get("tapPosition", None), 0),
        load_tap_changing_capabilities=_parse_bool(elem.attrib.get("loadTapChangingCapabilities", None), False),
        regulating=_parse_bool(elem.attrib.get("regulating", None), False),
        regulation_mode=_parse_phase_regulation_mode(elem.attrib.get("regulationMode", None)),
        regulation_value=_parse_opt_float(elem.attrib.get("regulationValue", None)),
        target_deadband=_parse_float(elem.attrib.get("targetDeadband", None), 0.0),
    )

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "terminalRef":
            ptc.terminalRef = _parse_terminal_ref(child)
        elif tag == "step":
            ptc.steps.append(
                IidmPhaseTapChangerStep(
                    rho=_parse_float(child.attrib.get("rho", None), 1.0),
                    alpha=_parse_float(child.attrib.get("alpha", None), 0.0),
                    r=_parse_float(child.attrib.get("r", None), 0.0),
                    x=_parse_float(child.attrib.get("x", None), 0.0),
                    g=_parse_float(child.attrib.get("g", None), 0.0),
                    b=_parse_float(child.attrib.get("b", None), 0.0),
                )
            )
        else:
            pass

    return ptc


def _extract_current_limit(parent: ET.Element, side_idx: int, selected_group_id: str) -> float | None:
    """
    Extract permanent current limit for a branch side from currentLimits or operationalLimitsGroup.

    :param parent: Branch XML element.
    :param side_idx: Side index (1 or 2).
    :param selected_group_id: Selected operational limits group ID.
    :return: Permanent current limit in A, or None.
    """
    legacy_tag: str = f"currentLimits{side_idx}"
    group_tag: str = f"operationalLimitsGroup{side_idx}"
    fallback_limit: float | None = None

    child: ET.Element
    for child in parent:
        tag: str = _strip_ns(child.tag)
        if tag == legacy_tag:
            perm: float | None = _parse_opt_float(child.attrib.get("permanentLimit", None))
            if perm is not None:
                return perm
            else:
                pass
        elif tag == group_tag:
            group_id: str = child.attrib.get("id", "")
            sub: ET.Element
            for sub in child:
                if _strip_ns(sub.tag) == "currentLimits":
                    perm = _parse_opt_float(sub.attrib.get("permanentLimit", None))
                    if perm is not None:
                        if selected_group_id == "" or group_id == selected_group_id:
                            return perm
                        elif fallback_limit is None:
                            fallback_limit = perm
                        else:
                            pass
                    else:
                        pass
                else:
                    pass
        else:
            pass

    return fallback_limit


def _parse_generator(elem: ET.Element) -> IidmGenerator:
    """
    Parse a generator XML element.

    :param elem: Generator XML element.
    :return: IidmGenerator instance.
    """
    reg_term: IidmTerminalRef | None = None
    child: ET.Element
    for child in elem:
        if _strip_ns(child.tag) == "regulatingTerminal":
            reg_term = _parse_terminal_ref(child)
        else:
            pass

    return IidmGenerator(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        bus=elem.attrib.get("bus", ""),
        connectable_bus=elem.attrib.get("connectableBus", ""),
        node=_parse_opt_int(elem.attrib.get("node", None)),
        energy_source=_parse_energy_source(elem.attrib.get("energySource", None)),
        min_p=_parse_float(elem.attrib.get("minP", None), -9999.99),
        max_p=_parse_float(elem.attrib.get("maxP", None), 9999.99),
        rated_s=_parse_opt_float(elem.attrib.get("ratedS", None)),
        voltage_regulator_on=_parse_bool(elem.attrib.get("voltageRegulatorOn", None), False),
        target_p=_parse_float(elem.attrib.get("targetP", None), 0.0),
        target_q=_parse_float(elem.attrib.get("targetQ", None), 0.0),
        target_v=_parse_opt_float(elem.attrib.get("targetV", None)),
        is_condenser=_parse_bool(elem.attrib.get("isCondenser", None), False),
        p=_parse_opt_float(elem.attrib.get("p", None)),
        q=_parse_opt_float(elem.attrib.get("q", None)),
        regulating_terminal=reg_term,
        reactive_limits=_parse_reactive_limits(elem),
    )


def _parse_battery(elem: ET.Element) -> IidmBattery:
    """
    Parse a battery XML element.

    :param elem: Battery XML element.
    :return: IidmBattery instance.
    """
    return IidmBattery(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        bus=elem.attrib.get("bus", ""),
        connectable_bus=elem.attrib.get("connectableBus", ""),
        node=_parse_opt_int(elem.attrib.get("node", None)),
        min_p=_parse_float(elem.attrib.get("minP", None), -9999.99),
        max_p=_parse_float(elem.attrib.get("maxP", None), 9999.99),
        target_p=_parse_float(elem.attrib.get("p0", elem.attrib.get("targetP", None)), 0.0),
        target_q=_parse_float(elem.attrib.get("q0", elem.attrib.get("targetQ", None)), 0.0),
        p=_parse_opt_float(elem.attrib.get("p", None)),
        q=_parse_opt_float(elem.attrib.get("q", None)),
        reactive_limits=_parse_reactive_limits(elem),
    )


def _parse_shunt(elem: ET.Element) -> IidmShunt:
    """
    Parse a shunt compensator XML element.

    :param elem: Shunt XML element.
    :return: IidmShunt instance.
    """
    model_type: ShuntModelType = ShuntModelType.LINEAR
    g_per_sec: float = _parse_float(elem.attrib.get("gPerSection", None), 0.0)
    b_per_sec: float = _parse_float(elem.attrib.get("bPerSection", None), 0.0)
    max_sec: int = _parse_int(elem.attrib.get("maximumSectionCount", None), 1)
    sections: List[IidmShuntSection] = list()
    reg_term: IidmTerminalRef | None = None

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "shuntLinearModel":
            model_type = ShuntModelType.LINEAR
            g_per_sec = _parse_float(child.attrib.get("gPerSection", None), 0.0)
            b_per_sec = _parse_float(child.attrib.get("bPerSection", None), 0.0)
            max_sec = _parse_int(child.attrib.get("maximumSectionCount", None), 1)
        elif tag == "shuntNonLinearModel":
            model_type = ShuntModelType.NON_LINEAR
            sec_elem: ET.Element
            for sec_elem in child:
                if _strip_ns(sec_elem.tag) == "section":
                    sections.append(
                        IidmShuntSection(
                            g=_parse_float(sec_elem.attrib.get("g", None), 0.0),
                            b=_parse_float(sec_elem.attrib.get("b", None), 0.0),
                        )
                    )
                else:
                    pass
            max_sec = len(sections)
        elif tag == "regulatingTerminal":
            reg_term = _parse_terminal_ref(child)
        else:
            pass

    sec_count: int = _parse_int(
        elem.attrib.get("sectionCount", elem.attrib.get("currentSectionCount", None)),
        1,
    )

    return IidmShunt(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        bus=elem.attrib.get("bus", ""),
        connectable_bus=elem.attrib.get("connectableBus", ""),
        node=_parse_opt_int(elem.attrib.get("node", None)),
        model_type=model_type,
        section_count=sec_count,
        maximum_section_count=max_sec,
        g_per_section=g_per_sec,
        b_per_section=b_per_sec,
        sections=sections,
        voltage_regulator_on=_parse_bool(elem.attrib.get("voltageRegulatorOn", None), False),
        target_v=_parse_opt_float(elem.attrib.get("targetV", None)),
        target_deadband=_parse_float(elem.attrib.get("targetDeadband", None), 0.0),
        regulating_terminal=reg_term,
        p=_parse_opt_float(elem.attrib.get("p", None)),
        q=_parse_opt_float(elem.attrib.get("q", None)),
    )


def _parse_svc(elem: ET.Element) -> IidmStaticVarCompensator:
    """
    Parse a staticVarCompensator XML element.

    :param elem: SVC XML element.
    :return: IidmStaticVarCompensator instance.
    """
    reg_term: IidmTerminalRef | None = None
    child: ET.Element
    for child in elem:
        if _strip_ns(child.tag) == "regulatingTerminal":
            reg_term = _parse_terminal_ref(child)
        else:
            pass

    v_sp: float | None = _parse_opt_float(elem.attrib.get("voltageSetpoint", None))
    if v_sp is None:
        v_sp = _parse_opt_float(elem.attrib.get("voltageSetPoint", None))
    else:
        pass

    q_sp: float | None = _parse_opt_float(elem.attrib.get("reactivePowerSetpoint", None))
    if q_sp is None:
        q_sp = _parse_opt_float(elem.attrib.get("reactivePowerSetPoint", None))
    else:
        pass

    # IIDM normally expresses SVC regulation through the mode alone. Some
    # extensions also provide an explicit flag; retain it when present.
    regulation_mode: StaticVarCompensatorRegulationMode = _parse_svc_regulation_mode(
        elem.attrib.get("regulationMode", None))
    regulating: bool = _parse_bool(elem.attrib.get("regulating", None),
                                   regulation_mode == StaticVarCompensatorRegulationMode.VOLTAGE)

    return IidmStaticVarCompensator(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        bus=elem.attrib.get("bus", ""),
        connectable_bus=elem.attrib.get("connectableBus", ""),
        node=_parse_opt_int(elem.attrib.get("node", None)),
        b_min=_parse_float(elem.attrib.get("bMin", None), 0.0),
        b_max=_parse_float(elem.attrib.get("bMax", None), 0.0),
        voltage_setpoint=v_sp,
        reactive_power_setpoint=q_sp,
        regulation_mode=regulation_mode,
        regulating=regulating,
        regulating_terminal=reg_term,
        p=_parse_opt_float(elem.attrib.get("p", None)),
        q=_parse_opt_float(elem.attrib.get("q", None)),
    )


def _parse_vsc_station(elem: ET.Element) -> IidmVscConverterStation:
    """
    Parse a vscConverterStation XML element.

    :param elem: VSC converter station XML element.
    :return: IidmVscConverterStation instance.
    """
    reg_term: IidmTerminalRef | None = None
    child: ET.Element
    for child in elem:
        if _strip_ns(child.tag) == "regulatingTerminal":
            reg_term = _parse_terminal_ref(child)
        else:
            pass

    v_sp: float | None = _parse_opt_float(elem.attrib.get("voltageSetpoint", None))
    if v_sp is None:
        v_sp = _parse_opt_float(elem.attrib.get("voltageSetPoint", None))
    else:
        pass

    q_sp: float | None = _parse_opt_float(elem.attrib.get("reactivePowerSetpoint", None))
    if q_sp is None:
        q_sp = _parse_opt_float(elem.attrib.get("reactivePowerSetPoint", None))
    else:
        pass

    return IidmVscConverterStation(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        bus=elem.attrib.get("bus", ""),
        connectable_bus=elem.attrib.get("connectableBus", ""),
        node=_parse_opt_int(elem.attrib.get("node", None)),
        loss_factor=_parse_float(elem.attrib.get("lossFactor", None), 0.0),
        voltage_regulator_on=_parse_bool(elem.attrib.get("voltageRegulatorOn", None), False),
        voltage_setpoint=v_sp,
        reactive_power_setpoint=q_sp,
        regulating_terminal=reg_term,
        reactive_limits=_parse_reactive_limits(elem),
        p=_parse_opt_float(elem.attrib.get("p", None)),
        q=_parse_opt_float(elem.attrib.get("q", None)),
    )


def _parse_voltage_level(elem: ET.Element, substation_id: str) -> IidmVoltageLevel:
    """
    Parse a voltageLevel XML element and all its topology and injection children.

    :param elem: voltageLevel XML element.
    :param substation_id: Parent substation ID (empty if standalone).
    :return: IidmVoltageLevel instance.
    """
    vl: IidmVoltageLevel = IidmVoltageLevel(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        substation_id=substation_id,
        nominal_v=_parse_float(elem.attrib.get("nominalV", None), 0.0),
        topology_kind=_parse_topology_kind(elem.attrib.get("topologyKind", None)),
        low_voltage_limit=_parse_opt_float(elem.attrib.get("lowVoltageLimit", None)),
        high_voltage_limit=_parse_opt_float(elem.attrib.get("highVoltageLimit", None)),
    )

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "busBreakerTopology":
            bb_child: ET.Element
            for bb_child in child:
                bb_tag: str = _strip_ns(bb_child.tag)
                if bb_tag == "bus":
                    vl.buses.append(
                        IidmBus(
                            id_=bb_child.attrib.get("id", ""),
                            name=bb_child.attrib.get("name", ""),
                            fictitious=_parse_bool(bb_child.attrib.get("fictitious", None), False),
                            v=_parse_opt_float(bb_child.attrib.get("v", None)),
                            angle=_parse_opt_float(bb_child.attrib.get("angle", None)),
                            fictitious_p0=_parse_float(bb_child.attrib.get("fictitiousP0", None), 0.0),
                            fictitious_q0=_parse_float(bb_child.attrib.get("fictitiousQ0", None), 0.0),
                        )
                    )
                elif bb_tag == "switch":
                    vl.switches.append(
                        IidmSwitch(
                            id_=bb_child.attrib.get("id", ""),
                            name=bb_child.attrib.get("name", ""),
                            fictitious=_parse_bool(bb_child.attrib.get("fictitious", None), False),
                            kind=_parse_switch_kind(bb_child.attrib.get("kind", None)),
                            retained=_parse_bool(bb_child.attrib.get("retained", None), False),
                            open_=_parse_bool(bb_child.attrib.get("open", None), False),
                            bus1=bb_child.attrib.get("bus1", ""),
                            bus2=bb_child.attrib.get("bus2", ""),
                        )
                    )
                else:
                    pass
        elif tag == "nodeBreakerTopology":
            nb_child: ET.Element
            for nb_child in child:
                nb_tag: str = _strip_ns(nb_child.tag)
                if nb_tag == "busbarSection":
                    vl.busbar_sections.append(
                        IidmBusbarSection(
                            id_=nb_child.attrib.get("id", ""),
                            name=nb_child.attrib.get("name", ""),
                            fictitious=_parse_bool(nb_child.attrib.get("fictitious", None), False),
                            node=_parse_int(nb_child.attrib.get("node", None), -1),
                            v=_parse_opt_float(nb_child.attrib.get("v", None)),
                            angle=_parse_opt_float(nb_child.attrib.get("angle", None)),
                        )
                    )
                elif nb_tag == "switch":
                    vl.switches.append(
                        IidmSwitch(
                            id_=nb_child.attrib.get("id", ""),
                            name=nb_child.attrib.get("name", ""),
                            fictitious=_parse_bool(nb_child.attrib.get("fictitious", None), False),
                            kind=_parse_switch_kind(nb_child.attrib.get("kind", None)),
                            retained=_parse_bool(nb_child.attrib.get("retained", None), False),
                            open_=_parse_bool(nb_child.attrib.get("open", None), False),
                            node1=_parse_opt_int(nb_child.attrib.get("node1", None)),
                            node2=_parse_opt_int(nb_child.attrib.get("node2", None)),
                        )
                    )
                elif nb_tag == "internalConnection":
                    vl.internal_connections.append(
                        IidmInternalConnection(
                            node1=_parse_int(nb_child.attrib.get("node1", None), -1),
                            node2=_parse_int(nb_child.attrib.get("node2", None), -1),
                        )
                    )
                elif nb_tag == "bus":
                    nodes_raw: str = nb_child.attrib.get("nodes", "")
                    nodes_list: List[int] = list()
                    if nodes_raw != "":
                        tok: str
                        for tok in nodes_raw.split(","):
                            tok_stripped: str = tok.strip()
                            if tok_stripped != "":
                                nodes_list.append(int(tok_stripped))
                            else:
                                pass
                    else:
                        pass
                    vl.calculated_buses.append(
                        IidmCalculatedBus(
                            nodes=nodes_list,
                            v=_parse_opt_float(nb_child.attrib.get("v", None)),
                            angle=_parse_opt_float(nb_child.attrib.get("angle", None)),
                        )
                    )
                elif nb_tag == "inj":
                    vl.fictitious_injections.append(
                        IidmFictitiousInjection(
                            node=_parse_int(nb_child.attrib.get("node", None), -1),
                            fictitious_p0=_parse_float(nb_child.attrib.get("fictitiousP0", None), 0.0),
                            fictitious_q0=_parse_float(nb_child.attrib.get("fictitiousQ0", None), 0.0),
                        )
                    )
                else:
                    pass
        elif tag == "generator":
            vl.generators.append(_parse_generator(child))
        elif tag == "battery":
            vl.batteries.append(_parse_battery(child))
        elif tag == "load":
            vl.loads.append(_parse_load(child))
        elif tag == "ground":
            vl.grounds.append(
                IidmGround(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    bus=child.attrib.get("bus", ""),
                    connectable_bus=child.attrib.get("connectableBus", ""),
                    node=_parse_opt_int(child.attrib.get("node", None)),
                    p=_parse_opt_float(child.attrib.get("p", None)),
                    q=_parse_opt_float(child.attrib.get("q", None)),
                )
            )
        elif tag == "voltageSourceConverter":
            vl.voltage_source_converters.append(_parse_detailed_vsc(child))
        elif tag == "lineCommutatedConverter":
            vl.line_commutated_converters.append(_parse_detailed_lcc(child))
        elif tag == "shunt":
            vl.shunts.append(_parse_shunt(child))
        elif tag == "danglingLine":
            vl.dangling_lines.append(
                IidmDanglingLine(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    bus=child.attrib.get("bus", ""),
                    connectable_bus=child.attrib.get("connectableBus", ""),
                    node=_parse_opt_int(child.attrib.get("node", None)),
                    p0=_parse_float(child.attrib.get("p0", None), 0.0),
                    q0=_parse_float(child.attrib.get("q0", None), 0.0),
                    r=_parse_float(child.attrib.get("r", None), 0.0),
                    x=_parse_float(child.attrib.get("x", None), 0.0),
                    g=_parse_float(child.attrib.get("g", None), 0.0),
                    b=_parse_float(child.attrib.get("b", None), 0.0),
                    pairing_key=child.attrib.get("pairingKey", ""),
                    generation_min_p=_parse_opt_float(child.attrib.get("generationMinP", None)),
                    generation_max_p=_parse_opt_float(child.attrib.get("generationMaxP", None)),
                    generation_voltage_regulation_on=_parse_bool(
                        child.attrib.get("generationVoltageRegulationOn", None), False
                    ),
                    generation_target_p=_parse_opt_float(child.attrib.get("generationTargetP", None)),
                    generation_target_q=_parse_opt_float(child.attrib.get("generationTargetQ", None)),
                    generation_target_v=_parse_opt_float(child.attrib.get("generationTargetV", None)),
                    p=_parse_opt_float(child.attrib.get("p", None)),
                    q=_parse_opt_float(child.attrib.get("q", None)),
                )
            )
        elif tag == "staticVarCompensator":
            vl.svcs.append(_parse_svc(child))
        elif tag == "vscConverterStation":
            vl.vsc_converter_stations.append(_parse_vsc_station(child))
        elif tag == "lccConverterStation":
            vl.lcc_converter_stations.append(
                IidmLccConverterStation(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    bus=child.attrib.get("bus", ""),
                    connectable_bus=child.attrib.get("connectableBus", ""),
                    node=_parse_opt_int(child.attrib.get("node", None)),
                    loss_factor=_parse_float(child.attrib.get("lossFactor", None), 0.0),
                    power_factor=_parse_float(child.attrib.get("powerFactor", None), 1.0),
                    p=_parse_opt_float(child.attrib.get("p", None)),
                    q=_parse_opt_float(child.attrib.get("q", None)),
                )
            )
        else:
            pass

    return vl


def _parse_two_windings_transformer(elem: ET.Element) -> IidmTwoWindingsTransformer:
    """
    Parse a twoWindingsTransformer XML element.

    :param elem: twoWindingsTransformer XML element.
    :return: IidmTwoWindingsTransformer instance.
    """
    rtc: IidmRatioTapChanger | None = None
    ptc: IidmPhaseTapChanger | None = None
    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "ratioTapChanger":
            rtc = _parse_ratio_tap_changer(child)
        elif tag == "phaseTapChanger":
            ptc = _parse_phase_tap_changer(child)
        else:
            pass

    sel1: str = elem.attrib.get("selectedOperationalLimitsGroupId1", "")
    sel2: str = elem.attrib.get("selectedOperationalLimitsGroupId2", "")

    return IidmTwoWindingsTransformer(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        voltage_level_id1=elem.attrib.get("voltageLevelId1", ""),
        bus1=elem.attrib.get("bus1", ""),
        connectable_bus1=elem.attrib.get("connectableBus1", ""),
        node1=_parse_opt_int(elem.attrib.get("node1", None)),
        voltage_level_id2=elem.attrib.get("voltageLevelId2", ""),
        bus2=elem.attrib.get("bus2", ""),
        connectable_bus2=elem.attrib.get("connectableBus2", ""),
        node2=_parse_opt_int(elem.attrib.get("node2", None)),
        r=_parse_float(elem.attrib.get("r", None), 0.0),
        x=_parse_float(elem.attrib.get("x", None), 0.0),
        g=_parse_float(elem.attrib.get("g", None), 0.0),
        b=_parse_float(elem.attrib.get("b", None), 0.0),
        rated_u1=_parse_float(elem.attrib.get("ratedU1", None), 0.0),
        rated_u2=_parse_float(elem.attrib.get("ratedU2", None), 0.0),
        rated_s=_parse_opt_float(elem.attrib.get("ratedS", None)),
        ratio_tap_changer=rtc,
        phase_tap_changer=ptc,
        permanent_limit1=_extract_current_limit(elem, 1, sel1),
        permanent_limit2=_extract_current_limit(elem, 2, sel2),
        p1=_parse_opt_float(elem.attrib.get("p1", None)),
        q1=_parse_opt_float(elem.attrib.get("q1", None)),
        p2=_parse_opt_float(elem.attrib.get("p2", None)),
        q2=_parse_opt_float(elem.attrib.get("q2", None)),
    )


def _parse_three_windings_transformer(elem: ET.Element) -> IidmThreeWindingsTransformer:
    """
    Parse a threeWindingsTransformer XML element.

    :param elem: threeWindingsTransformer XML element.
    :return: IidmThreeWindingsTransformer instance.
    """
    rtc1: IidmRatioTapChanger | None = None
    ptc1: IidmPhaseTapChanger | None = None
    rtc2: IidmRatioTapChanger | None = None
    ptc2: IidmPhaseTapChanger | None = None
    rtc3: IidmRatioTapChanger | None = None
    ptc3: IidmPhaseTapChanger | None = None

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "ratioTapChanger1":
            rtc1 = _parse_ratio_tap_changer(child)
        elif tag == "phaseTapChanger1":
            ptc1 = _parse_phase_tap_changer(child)
        elif tag == "ratioTapChanger2":
            rtc2 = _parse_ratio_tap_changer(child)
        elif tag == "phaseTapChanger2":
            ptc2 = _parse_phase_tap_changer(child)
        elif tag == "ratioTapChanger3":
            rtc3 = _parse_ratio_tap_changer(child)
        elif tag == "phaseTapChanger3":
            ptc3 = _parse_phase_tap_changer(child)
        else:
            pass

    return IidmThreeWindingsTransformer(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        rated_u0=_parse_float(elem.attrib.get("ratedU0", None), 0.0),
        voltage_level_id1=elem.attrib.get("voltageLevelId1", ""),
        bus1=elem.attrib.get("bus1", ""),
        connectable_bus1=elem.attrib.get("connectableBus1", ""),
        node1=_parse_opt_int(elem.attrib.get("node1", None)),
        r1=_parse_float(elem.attrib.get("r1", None), 0.0),
        x1=_parse_float(elem.attrib.get("x1", None), 0.0),
        g1=_parse_float(elem.attrib.get("g1", None), 0.0),
        b1=_parse_float(elem.attrib.get("b1", None), 0.0),
        rated_u1=_parse_float(elem.attrib.get("ratedU1", None), 0.0),
        rated_s1=_parse_opt_float(elem.attrib.get("ratedS1", None)),
        voltage_level_id2=elem.attrib.get("voltageLevelId2", ""),
        bus2=elem.attrib.get("bus2", ""),
        connectable_bus2=elem.attrib.get("connectableBus2", ""),
        node2=_parse_opt_int(elem.attrib.get("node2", None)),
        r2=_parse_float(elem.attrib.get("r2", None), 0.0),
        x2=_parse_float(elem.attrib.get("x2", None), 0.0),
        g2=_parse_float(elem.attrib.get("g2", None), 0.0),
        b2=_parse_float(elem.attrib.get("b2", None), 0.0),
        rated_u2=_parse_float(elem.attrib.get("ratedU2", None), 0.0),
        rated_s2=_parse_opt_float(elem.attrib.get("ratedS2", None)),
        voltage_level_id3=elem.attrib.get("voltageLevelId3", ""),
        bus3=elem.attrib.get("bus3", ""),
        connectable_bus3=elem.attrib.get("connectableBus3", ""),
        node3=_parse_opt_int(elem.attrib.get("node3", None)),
        r3=_parse_float(elem.attrib.get("r3", None), 0.0),
        x3=_parse_float(elem.attrib.get("x3", None), 0.0),
        g3=_parse_float(elem.attrib.get("g3", None), 0.0),
        b3=_parse_float(elem.attrib.get("b3", None), 0.0),
        rated_u3=_parse_float(elem.attrib.get("ratedU3", None), 0.0),
        rated_s3=_parse_opt_float(elem.attrib.get("ratedS3", None)),
        ratio_tap_changer1=rtc1,
        phase_tap_changer1=ptc1,
        ratio_tap_changer2=rtc2,
        phase_tap_changer2=ptc2,
        ratio_tap_changer3=rtc3,
        phase_tap_changer3=ptc3,
    )


def _parse_line(elem: ET.Element) -> IidmLine:
    """
    Parse a line XML element.

    :param elem: line XML element.
    :return: IidmLine instance.
    """
    sel1: str = elem.attrib.get("selectedOperationalLimitsGroupId1", "")
    sel2: str = elem.attrib.get("selectedOperationalLimitsGroupId2", "")

    return IidmLine(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        voltage_level_id1=elem.attrib.get("voltageLevelId1", ""),
        bus1=elem.attrib.get("bus1", ""),
        connectable_bus1=elem.attrib.get("connectableBus1", ""),
        node1=_parse_opt_int(elem.attrib.get("node1", None)),
        voltage_level_id2=elem.attrib.get("voltageLevelId2", ""),
        bus2=elem.attrib.get("bus2", ""),
        connectable_bus2=elem.attrib.get("connectableBus2", ""),
        node2=_parse_opt_int(elem.attrib.get("node2", None)),
        r=_parse_float(elem.attrib.get("r", None), 0.0),
        x=_parse_float(elem.attrib.get("x", None), 0.0),
        g1=_parse_float(elem.attrib.get("g1", None), 0.0),
        b1=_parse_float(elem.attrib.get("b1", None), 0.0),
        g2=_parse_float(elem.attrib.get("g2", None), 0.0),
        b2=_parse_float(elem.attrib.get("b2", None), 0.0),
        permanent_limit1=_extract_current_limit(elem, 1, sel1),
        permanent_limit2=_extract_current_limit(elem, 2, sel2),
        p1=_parse_opt_float(elem.attrib.get("p1", None)),
        q1=_parse_opt_float(elem.attrib.get("q1", None)),
        p2=_parse_opt_float(elem.attrib.get("p2", None)),
        q2=_parse_opt_float(elem.attrib.get("q2", None)),
    )


def _parse_area(elem: ET.Element) -> IidmArea:
    """
    Parse an area XML element.

    :param elem: area XML element.
    :return: IidmArea instance.
    """
    area: IidmArea = IidmArea(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", elem.attrib.get("Name", "")),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        area_type=elem.attrib.get("areaType", elem.attrib.get("AreaType", "")),
        interchange_target=_parse_opt_float(elem.attrib.get("interchangeTarget", None)),
    )

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "voltageLevelRef":
            vl_id: str = child.attrib.get("id", "")
            if vl_id != "":
                area.voltage_level_ids.append(vl_id)
            else:
                pass
        elif tag == "areaBoundary":
            area.boundaries.append(
                IidmAreaBoundary(
                    boundary_type=child.attrib.get("type", ""),
                    id_=child.attrib.get("id", ""),
                    side=_parse_side(child.attrib.get("side", None)),
                    ac=_parse_bool(child.attrib.get("ac", None), True),
                )
            )
        else:
            pass

    return area


def _parse_substation(elem: ET.Element) -> IidmSubstation:
    """
    Parse a substation XML element and its child voltage levels and transformers.

    :param elem: substation XML element.
    :return: IidmSubstation instance.
    """
    sub: IidmSubstation = IidmSubstation(
        id_=elem.attrib.get("id", ""),
        name=elem.attrib.get("name", ""),
        fictitious=_parse_bool(elem.attrib.get("fictitious", None), False),
        country=elem.attrib.get("country", ""),
        tso=elem.attrib.get("tso", ""),
        geographical_tags=elem.attrib.get("geographicalTags", ""),
    )

    child: ET.Element
    for child in elem:
        tag: str = _strip_ns(child.tag)
        if tag == "voltageLevel":
            sub.voltage_levels.append(_parse_voltage_level(child, sub.id))
        elif tag == "twoWindingsTransformer":
            sub.two_windings_transformers.append(_parse_two_windings_transformer(child))
        elif tag == "threeWindingsTransformer":
            sub.three_windings_transformers.append(_parse_three_windings_transformer(child))
        elif tag == "overloadManagementSystem":
            sub.overload_management_systems.append(_parse_overload_management_system(child))
        else:
            pass

    return sub


def _parse_network_element(root: ET.Element, logger: Logger | None = None) -> IidmCircuit:
    """
    Parse a <network> XML element into an IidmCircuit (supports nested subnetworks).

    :param root: Root or subnetwork <network> XML element.
    :param logger: Optional VeraGrid Logger.
    :return: Populated IidmCircuit.
    """
    circuit: IidmCircuit = IidmCircuit(
        id_=root.attrib.get("id", "sim1"),
        name=root.attrib.get("name", ""),
        fictitious=_parse_bool(root.attrib.get("fictitious", None), False),
        case_date=root.attrib.get("caseDate", "2020-01-01T00:00:00.000+00:00"),
        forecast_distance=_parse_int(root.attrib.get("forecastDistance", None), 0),
        source_format=root.attrib.get("sourceFormat", "XIIDM"),
        minimum_validation_level=root.attrib.get("minimumValidationLevel", "STEADY_STATE_HYPOTHESIS"),
        iidm_version=_extract_version(root.tag),
    )

    child: ET.Element
    for child in root:
        tag: str = _strip_ns(child.tag)
        if tag == "alias":
            circuit.aliases.append(
                IidmAlias(
                    value=child.text if child.text is not None else "",
                    alias_type=child.attrib.get("type", ""),
                )
            )
        elif tag == "property":
            circuit.properties.append(
                IidmProperty(
                    name=child.attrib.get("name", ""),
                    value=child.attrib.get("value", ""),
                )
            )
        elif tag == "network":
            circuit.subnetworks.append(_parse_network_element(child, logger=logger))
        elif tag == "dcNode":
            circuit.dc_nodes.append(
                IidmDcNode(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    nominal_v=_parse_float(child.attrib.get("nominalV", None), 0.0),
                    v=_parse_opt_float(child.attrib.get("v", None)),
                )
            )
        elif tag == "dcGround":
            circuit.dc_grounds.append(
                IidmDcGround(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    dc_node=child.attrib.get("dcNode", ""),
                    r=_parse_float(child.attrib.get("r", None), 0.0),
                    connected=_parse_bool(child.attrib.get("connected", None), True),
                    dc_p=_parse_opt_float(child.attrib.get("dcP", None)),
                    dc_i=_parse_opt_float(child.attrib.get("dcI", None)),
                )
            )
        elif tag == "dcLine":
            circuit.dc_lines.append(
                IidmDcLine(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    dc_node1=child.attrib.get("dcNode1", ""),
                    dc_node2=child.attrib.get("dcNode2", ""),
                    r=_parse_float(child.attrib.get("r", None), 0.0),
                    connected1=_parse_bool(child.attrib.get("connected1", None), True),
                    connected2=_parse_bool(child.attrib.get("connected2", None), True),
                    dc_p1=_parse_opt_float(child.attrib.get("dcP1", None)),
                    dc_i1=_parse_opt_float(child.attrib.get("dcI1", None)),
                    dc_p2=_parse_opt_float(child.attrib.get("dcP2", None)),
                    dc_i2=_parse_opt_float(child.attrib.get("dcI2", None)),
                )
            )
        elif tag == "dcSwitch":
            circuit.dc_switches.append(
                IidmDcSwitch(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    kind=_parse_switch_kind(child.attrib.get("kind", None)),
                    open_=_parse_bool(child.attrib.get("open", None), False),
                    dc_node1=child.attrib.get("dcNode1", ""),
                    dc_node2=child.attrib.get("dcNode2", ""),
                )
            )
        elif tag == "voltageAngleLimit":
            from_ref: IidmTerminalRef = IidmTerminalRef()
            to_ref: IidmTerminalRef = IidmTerminalRef()
            va_child: ET.Element
            for va_child in child:
                va_tag: str = _strip_ns(va_child.tag)
                if va_tag == "from":
                    from_ref = _parse_terminal_ref(va_child)
                elif va_tag == "to":
                    to_ref = _parse_terminal_ref(va_child)
                else:
                    pass
            circuit.voltage_angle_limits.append(
                IidmVoltageAngleLimit(
                    id_=child.attrib.get("id", ""),
                    from_terminal=from_ref,
                    to_terminal=to_ref,
                    high_limit=_parse_opt_float(child.attrib.get("highLimit", None)),
                    low_limit=_parse_opt_float(child.attrib.get("lowLimit", None)),
                )
            )
        elif tag == "substation":
            circuit.substations.append(_parse_substation(child))
        elif tag == "voltageLevel":
            circuit.voltage_levels.append(_parse_voltage_level(child, ""))
        elif tag == "line":
            circuit.lines.append(_parse_line(child))
        elif tag == "tieLine":
            circuit.tie_lines.append(
                IidmTieLine(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    dangling_line_id1=child.attrib.get("danglingLineId1", ""),
                    dangling_line_id2=child.attrib.get("danglingLineId2", ""),
                )
            )
        elif tag == "twoWindingsTransformer":
            circuit.two_windings_transformers.append(_parse_two_windings_transformer(child))
        elif tag == "threeWindingsTransformer":
            circuit.three_windings_transformers.append(_parse_three_windings_transformer(child))
        elif tag == "hvdcLine":
            circuit.hvdc_lines.append(
                IidmHvdcLine(
                    id_=child.attrib.get("id", ""),
                    name=child.attrib.get("name", ""),
                    fictitious=_parse_bool(child.attrib.get("fictitious", None), False),
                    r=_parse_float(child.attrib.get("r", None), 0.0),
                    nominal_v=_parse_float(child.attrib.get("nominalV", None), 0.0),
                    active_power_setpoint=_parse_float(child.attrib.get("activePowerSetpoint", None), 0.0),
                    max_p=_parse_float(child.attrib.get("maxP", None), 0.0),
                    converters_mode=_parse_converters_mode(child.attrib.get("convertersMode", None)),
                    converter_station1=child.attrib.get("converterStation1", ""),
                    converter_station2=child.attrib.get("converterStation2", ""),
                )
            )
        elif tag == "area":
            circuit.areas.append(_parse_area(child))
        elif tag == "extension":
            ext_target_id: str = child.attrib.get("id", "")
            ext_child: ET.Element
            for ext_child in child:
                ext_tag: str = _strip_ns(ext_child.tag)
                if ext_tag == "slackTerminal":
                    term_id: str = ext_child.attrib.get("id", "")
                    if term_id != "":
                        circuit.slack_terminals.append(
                            IidmTerminalRef(
                                id_=term_id,
                                side=_parse_side(ext_child.attrib.get("side", None)),
                            )
                        )
                    else:
                        pass
                elif ext_tag == "substationPosition":
                    for coord_el in ext_child:
                        if _strip_ns(coord_el.tag) == "coordinate":
                            circuit.substation_positions.append(
                                IidmSubstationPosition(
                                    substation_id=ext_target_id,
                                    lat=_parse_float(coord_el.attrib.get("latitude", None), 0.0),
                                    lon=_parse_float(coord_el.attrib.get("longitude", None), 0.0),
                                )
                            )
                        else:
                            pass
                elif ext_tag == "linePosition":
                    coords_list = list()
                    for coord_el in ext_child:
                        if _strip_ns(coord_el.tag) == "coordinate":
                            coords_list.append(
                                (
                                    _parse_float(coord_el.attrib.get("latitude", None), 0.0),
                                    _parse_float(coord_el.attrib.get("longitude", None), 0.0),
                                )
                            )
                        else:
                            pass
                    circuit.line_positions.append(IidmLinePosition(line_id=ext_target_id, coordinates=coords_list))
                else:
                    attrs_list = [(k_a, v_a) for k_a, v_a in ext_child.attrib.items()]
                    circuit.raw_extensions.append(
                        IidmRawExtension(
                            identifiable_id=ext_target_id,
                            extension_name=ext_tag,
                            attributes=attrs_list,
                        )
                    )
        else:
            pass

    return circuit


def parse_xiidm_file(file_path: str, logger: Logger | None = None) -> IidmCircuit:
    """
    Parse an XIIDM (.iidm, .xiidm, .xiidm.bz2) XML file into an IidmCircuit.

    :param file_path: Path to the XIIDM file.
    :param logger: Optional VeraGrid Logger for warnings and errors.
    :return: Populated IidmCircuit.
    """
    if file_path.endswith(".bz2"):
        with bz2.open(file_path, mode="rt", encoding="utf-8") as handle:
            tree: ET.ElementTree = ET.parse(handle)
    else:
        tree = ET.parse(file_path)

    root: ET.Element = tree.getroot()
    if _strip_ns(root.tag) != "network":
        if logger is not None:
            logger.add_error("Invalid IIDM root element, expected 'network'", value=_strip_ns(root.tag))
        else:
            pass
        return IidmCircuit()
    else:
        pass

    return _parse_network_element(root, logger=logger)
