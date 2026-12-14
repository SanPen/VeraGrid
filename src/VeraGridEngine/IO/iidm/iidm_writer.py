# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import bz2
from typing import Dict
import xml.etree.ElementTree as ET
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.iidm.devices import (
    IidmAlias,
    IidmArea,
    IidmAreaBoundary,
    IidmBattery,
    IidmBus,
    IidmBusbarSection,
    IidmCircuit,
    IidmDanglingLine,
    IidmDcGround,
    IidmDcLine,
    IidmDcNode,
    IidmDcSwitch,
    IidmDroopCurveSegment,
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
    ShuntModelType,
    TopologyKind,
)


def _bool_str(val: bool) -> str:
    """
    Convert boolean to lowercase XML string.

    :param val: Boolean value.
    :return: 'true' or 'false'.
    """
    return "true" if val else "false"


def _set_opt_attr(attrs: Dict[str, str], key: str, value: str | float | int | None) -> None:
    """
    Set an attribute in a dictionary if the value is not None and not empty string.

    :param attrs: Target attribute dictionary.
    :param key: Attribute name.
    :param value: Attribute value.
    """
    if value is not None:
        if isinstance(value, str):
            if value != "":
                attrs[key] = value
            else:
                pass
        else:
            attrs[key] = str(value)
    else:
        pass


def _write_reactive_limits(parent: ET.Element, limits: IidmReactiveLimits) -> None:
    """
    Append reactive limits XML child element to an injection element.

    :param parent: Parent XML element.
    :param limits: IidmReactiveLimits instance.
    """
    if limits.is_curve and len(limits.points) >= 2:
        curve_el: ET.Element = ET.SubElement(parent, "iidm:reactiveCapabilityCurve")
        pt: IidmPoint
        for pt in limits.points:
            ET.SubElement(
                curve_el,
                "iidm:point",
                {
                    "p": str(pt.p),
                    "minQ": str(pt.minQ),
                    "maxQ": str(pt.maxQ),
                },
            )
    else:
        ET.SubElement(
            parent,
            "iidm:minMaxReactiveLimits",
            {
                "minQ": str(limits.minQ),
                "maxQ": str(limits.maxQ),
            },
        )


def _write_ratio_tap_changer(parent: ET.Element, tag_name: str, rtc: IidmRatioTapChanger) -> None:
    """
    Append a ratioTapChanger XML element.

    :param parent: Parent transformer XML element.
    :param tag_name: Element tag name.
    :param rtc: IidmRatioTapChanger instance.
    """
    attrs: Dict[str, str] = {
        "lowTapPosition": str(rtc.lowTapPosition),
        "tapPosition": str(rtc.tapPosition),
        "loadTapChangingCapabilities": _bool_str(rtc.loadTapChangingCapabilities),
        "regulating": _bool_str(rtc.regulating),
        "regulationMode": rtc.regulationMode.value,
        "targetDeadband": str(rtc.targetDeadband),
    }
    _set_opt_attr(attrs, "regulationValue", rtc.regulationValue)
    rtc_el: ET.Element = ET.SubElement(parent, tag_name, attrs)
    if rtc.terminalRef is not None:
        t_attrs: Dict[str, str] = {"id": rtc.terminalRef.id}
        if rtc.terminalRef.side is not None:
            t_attrs["side"] = rtc.terminalRef.side.value
        else:
            pass
        ET.SubElement(rtc_el, "iidm:terminalRef", t_attrs)
    else:
        pass
    step: IidmRatioTapChangerStep
    for step in rtc.steps:
        ET.SubElement(
            rtc_el,
            "iidm:step",
            {
                "rho": str(step.rho),
                "r": str(step.r),
                "x": str(step.x),
                "g": str(step.g),
                "b": str(step.b),
            },
        )


def _write_phase_tap_changer(parent: ET.Element, tag_name: str, ptc: IidmPhaseTapChanger) -> None:
    """
    Append a phaseTapChanger XML element.

    :param parent: Parent transformer XML element.
    :param tag_name: Element tag name.
    :param ptc: IidmPhaseTapChanger instance.
    """
    attrs: Dict[str, str] = {
        "lowTapPosition": str(ptc.lowTapPosition),
        "tapPosition": str(ptc.tapPosition),
        "loadTapChangingCapabilities": _bool_str(ptc.loadTapChangingCapabilities),
        "regulating": _bool_str(ptc.regulating),
        "regulationMode": ptc.regulationMode.value,
        "targetDeadband": str(ptc.targetDeadband),
    }
    _set_opt_attr(attrs, "regulationValue", ptc.regulationValue)
    ptc_el: ET.Element = ET.SubElement(parent, tag_name, attrs)
    if ptc.terminalRef is not None:
        t_attrs: Dict[str, str] = {"id": ptc.terminalRef.id}
        if ptc.terminalRef.side is not None:
            t_attrs["side"] = ptc.terminalRef.side.value
        else:
            pass
        ET.SubElement(ptc_el, "iidm:terminalRef", t_attrs)
    else:
        pass
    step: IidmPhaseTapChangerStep
    for step in ptc.steps:
        ET.SubElement(
            ptc_el,
            "iidm:step",
            {
                "rho": str(step.rho),
                "alpha": str(step.alpha),
                "r": str(step.r),
                "x": str(step.x),
                "g": str(step.g),
                "b": str(step.b),
            },
        )


def _write_voltage_level(parent: ET.Element, vl: IidmVoltageLevel) -> None:
    """
    Append a voltageLevel XML element and all its children.

    :param parent: Parent substation or network XML element.
    :param vl: IidmVoltageLevel instance.
    """
    vl_attrs: Dict[str, str] = {
        "id": vl.id,
        "nominalV": str(vl.nominalV),
        "topologyKind": vl.topologyKind.value,
    }
    _set_opt_attr(vl_attrs, "name", vl.name)
    _set_opt_attr(vl_attrs, "lowVoltageLimit", vl.lowVoltageLimit)
    _set_opt_attr(vl_attrs, "highVoltageLimit", vl.highVoltageLimit)
    vl_el: ET.Element = ET.SubElement(parent, "iidm:voltageLevel", vl_attrs)

    if vl.topologyKind == TopologyKind.BUS_BREAKER:
        bb_el: ET.Element = ET.SubElement(vl_el, "iidm:busBreakerTopology")
        b: IidmBus
        for b in vl.buses:
            b_attrs: Dict[str, str] = {"id": b.id}
            _set_opt_attr(b_attrs, "name", b.name)
            _set_opt_attr(b_attrs, "v", b.v)
            _set_opt_attr(b_attrs, "angle", b.angle)
            ET.SubElement(bb_el, "iidm:bus", b_attrs)
        sw: IidmSwitch
        for sw in vl.switches:
            sw_attrs: Dict[str, str] = {
                "id": sw.id,
                "kind": sw.kind.value,
                "retained": _bool_str(sw.retained),
                "open": _bool_str(sw.open),
                "bus1": sw.bus1,
                "bus2": sw.bus2,
            }
            _set_opt_attr(sw_attrs, "name", sw.name)
            ET.SubElement(bb_el, "iidm:switch", sw_attrs)
    else:
        nb_el: ET.Element = ET.SubElement(vl_el, "iidm:nodeBreakerTopology")
        bbs: IidmBusbarSection
        for bbs in vl.busbar_sections:
            bbs_attrs: Dict[str, str] = {"id": bbs.id, "node": str(bbs.node)}
            _set_opt_attr(bbs_attrs, "name", bbs.name)
            ET.SubElement(nb_el, "iidm:busbarSection", bbs_attrs)
        sw_nb: IidmSwitch
        for sw_nb in vl.switches:
            sw_nb_attrs: Dict[str, str] = {
                "id": sw_nb.id,
                "kind": sw_nb.kind.value,
                "retained": _bool_str(sw_nb.retained),
                "open": _bool_str(sw_nb.open),
                "node1": str(sw_nb.node1 if sw_nb.node1 is not None else 0),
                "node2": str(sw_nb.node2 if sw_nb.node2 is not None else 0),
            }
            _set_opt_attr(sw_nb_attrs, "name", sw_nb.name)
            ET.SubElement(nb_el, "iidm:switch", sw_nb_attrs)
        ic: IidmInternalConnection
        for ic in vl.internal_connections:
            ET.SubElement(
                nb_el,
                "iidm:internalConnection",
                {"node1": str(ic.node1), "node2": str(ic.node2)},
            )
        f_inj: IidmFictitiousInjection
        for f_inj in vl.fictitious_injections:
            ET.SubElement(
                nb_el,
                "iidm:inj",
                {
                    "node": str(f_inj.node),
                    "fictitiousP0": str(f_inj.fictitiousP0),
                    "fictitiousQ0": str(f_inj.fictitiousQ0),
                },
            )

    gen: IidmGenerator
    for gen in vl.generators:
        g_attrs: Dict[str, str] = {
            "id": gen.id,
            "energySource": gen.energySource.value,
            "minP": str(gen.minP),
            "maxP": str(gen.maxP),
            "voltageRegulatorOn": _bool_str(gen.voltageRegulatorOn),
            "targetP": str(gen.targetP),
            "targetQ": str(gen.targetQ),
        }
        _set_opt_attr(g_attrs, "name", gen.name)
        _set_opt_attr(g_attrs, "ratedS", gen.ratedS)
        _set_opt_attr(g_attrs, "targetV", gen.targetV)
        _set_opt_attr(g_attrs, "bus", gen.bus)
        _set_opt_attr(g_attrs, "connectableBus", gen.connectableBus)
        _set_opt_attr(g_attrs, "node", gen.node)
        g_el: ET.Element = ET.SubElement(vl_el, "iidm:generator", g_attrs)
        if gen.regulatingTerminal is not None:
            rt_attrs: Dict[str, str] = {"id": gen.regulatingTerminal.id}
            if gen.regulatingTerminal.side is not None:
                rt_attrs["side"] = gen.regulatingTerminal.side.value
            else:
                pass
            ET.SubElement(g_el, "iidm:regulatingTerminal", rt_attrs)
        else:
            pass
        _write_reactive_limits(g_el, gen.reactiveLimits)

    batt: IidmBattery
    for batt in vl.batteries:
        bt_attrs: Dict[str, str] = {
            "id": batt.id,
            "p0": str(batt.targetP),
            "q0": str(batt.targetQ),
            "minP": str(batt.minP),
            "maxP": str(batt.maxP),
        }
        _set_opt_attr(bt_attrs, "name", batt.name)
        _set_opt_attr(bt_attrs, "bus", batt.bus)
        _set_opt_attr(bt_attrs, "connectableBus", batt.connectableBus)
        _set_opt_attr(bt_attrs, "node", batt.node)
        bt_el: ET.Element = ET.SubElement(vl_el, "iidm:battery", bt_attrs)
        _write_reactive_limits(bt_el, batt.reactiveLimits)

    ld: IidmLoad
    for ld in vl.loads:
        l_attrs: Dict[str, str] = {
            "id": ld.id,
            "loadType": ld.loadType.value,
            "p0": str(ld.p0),
            "q0": str(ld.q0),
        }
        _set_opt_attr(l_attrs, "name", ld.name)
        _set_opt_attr(l_attrs, "bus", ld.bus)
        _set_opt_attr(l_attrs, "connectableBus", ld.connectableBus)
        _set_opt_attr(l_attrs, "node", ld.node)
        ld_el: ET.Element = ET.SubElement(vl_el, "iidm:load", l_attrs)
        if ld.zipModel is not None:
            ET.SubElement(
                ld_el,
                "iidm:zipModel",
                {
                    "c0p": str(ld.zipModel.c0p),
                    "c1p": str(ld.zipModel.c1p),
                    "c2p": str(ld.zipModel.c2p),
                    "c0q": str(ld.zipModel.c0q),
                    "c1q": str(ld.zipModel.c1q),
                    "c2q": str(ld.zipModel.c2q),
                },
            )
        elif ld.exponentialModel is not None:
            ET.SubElement(
                ld_el,
                "iidm:exponentialModel",
                {
                    "np": str(ld.exponentialModel.np),
                    "nq": str(ld.exponentialModel.nq),
                },
            )
        else:
            pass

    sh: IidmShunt
    for sh in vl.shunts:
        sh_attrs: Dict[str, str] = {
            "id": sh.id,
            "sectionCount": str(sh.sectionCount),
            "voltageRegulatorOn": _bool_str(sh.voltageRegulatorOn),
        }
        _set_opt_attr(sh_attrs, "name", sh.name)
        _set_opt_attr(sh_attrs, "targetV", sh.targetV)
        _set_opt_attr(sh_attrs, "bus", sh.bus)
        _set_opt_attr(sh_attrs, "connectableBus", sh.connectableBus)
        _set_opt_attr(sh_attrs, "node", sh.node)
        sh_el: ET.Element = ET.SubElement(vl_el, "iidm:shunt", sh_attrs)
        if sh.modelType == ShuntModelType.LINEAR:
            ET.SubElement(
                sh_el,
                "iidm:shuntLinearModel",
                {
                    "bPerSection": str(sh.bPerSection),
                    "gPerSection": str(sh.gPerSection),
                    "maximumSectionCount": str(sh.maximumSectionCount),
                },
            )
        else:
            nl_el: ET.Element = ET.SubElement(sh_el, "iidm:shuntNonLinearModel")
            sec: IidmShuntSection
            for sec in sh.sections:
                ET.SubElement(nl_el, "iidm:section", {"b": str(sec.b), "g": str(sec.g)})

    svc: IidmStaticVarCompensator
    for svc in vl.svcs:
        svc_attrs: Dict[str, str] = {
            "id": svc.id,
            "bMin": str(svc.bMin),
            "bMax": str(svc.bMax),
            "regulationMode": svc.regulationMode.value,
            "regulating": _bool_str(svc.regulating),
        }
        _set_opt_attr(svc_attrs, "name", svc.name)
        _set_opt_attr(svc_attrs, "voltageSetpoint", svc.voltageSetpoint)
        _set_opt_attr(svc_attrs, "reactivePowerSetpoint", svc.reactivePowerSetpoint)
        _set_opt_attr(svc_attrs, "bus", svc.bus)
        _set_opt_attr(svc_attrs, "connectableBus", svc.connectableBus)
        _set_opt_attr(svc_attrs, "node", svc.node)
        ET.SubElement(vl_el, "iidm:staticVarCompensator", svc_attrs)

    dl: IidmDanglingLine
    for dl in vl.dangling_lines:
        dl_attrs: Dict[str, str] = {
            "id": dl.id,
            "p0": str(dl.p0),
            "q0": str(dl.q0),
            "r": str(dl.r),
            "x": str(dl.x),
            "g": str(dl.g),
            "b": str(dl.b),
        }
        _set_opt_attr(dl_attrs, "name", dl.name)
        _set_opt_attr(dl_attrs, "bus", dl.bus)
        _set_opt_attr(dl_attrs, "connectableBus", dl.connectableBus)
        _set_opt_attr(dl_attrs, "node", dl.node)
        _set_opt_attr(dl_attrs, "pairingKey", dl.pairingKey)
        ET.SubElement(vl_el, "iidm:danglingLine", dl_attrs)

    vsc: IidmVscConverterStation
    for vsc in vl.vsc_converter_stations:
        vsc_attrs: Dict[str, str] = {
            "id": vsc.id,
            "lossFactor": str(vsc.lossFactor),
            "voltageRegulatorOn": _bool_str(vsc.voltageRegulatorOn),
        }
        _set_opt_attr(vsc_attrs, "name", vsc.name)
        _set_opt_attr(vsc_attrs, "voltageSetpoint", vsc.voltageSetpoint)
        _set_opt_attr(vsc_attrs, "reactivePowerSetpoint", vsc.reactivePowerSetpoint)
        _set_opt_attr(vsc_attrs, "bus", vsc.bus)
        _set_opt_attr(vsc_attrs, "connectableBus", vsc.connectableBus)
        _set_opt_attr(vsc_attrs, "node", vsc.node)
        vsc_el: ET.Element = ET.SubElement(vl_el, "iidm:vscConverterStation", vsc_attrs)
        _write_reactive_limits(vsc_el, vsc.reactiveLimits)

    lcc: IidmLccConverterStation
    for lcc in vl.lcc_converter_stations:
        lcc_attrs: Dict[str, str] = {
            "id": lcc.id,
            "lossFactor": str(lcc.lossFactor),
            "powerFactor": str(lcc.powerFactor),
        }
        _set_opt_attr(lcc_attrs, "name", lcc.name)
        _set_opt_attr(lcc_attrs, "bus", lcc.bus)
        _set_opt_attr(lcc_attrs, "connectableBus", lcc.connectableBus)
        _set_opt_attr(lcc_attrs, "node", lcc.node)
        ET.SubElement(vl_el, "iidm:lccConverterStation", lcc_attrs)

    gnd: IidmGround
    for gnd in vl.grounds:
        gnd_attrs: Dict[str, str] = {"id": gnd.id}
        _set_opt_attr(gnd_attrs, "name", gnd.name)
        _set_opt_attr(gnd_attrs, "bus", gnd.bus)
        _set_opt_attr(gnd_attrs, "connectableBus", gnd.connectableBus)
        _set_opt_attr(gnd_attrs, "node", gnd.node)
        ET.SubElement(vl_el, "iidm:ground", gnd_attrs)

    dvsc: IidmVoltageSourceConverter
    for dvsc in vl.voltage_source_converters:
        dv_attrs: Dict[str, str] = {
            "id": dvsc.id,
            "dcNode1": dvsc.dcNode1,
            "dcConnected1": _bool_str(dvsc.dcConnected1),
            "dcNode2": dvsc.dcNode2,
            "dcConnected2": _bool_str(dvsc.dcConnected2),
            "idleLoss": str(dvsc.idleLoss),
            "switchingLoss": str(dvsc.switchingLoss),
            "resistiveLoss": str(dvsc.resistiveLoss),
            "controlMode": dvsc.controlMode.value,
            "voltageRegulatorOn": _bool_str(dvsc.voltageRegulatorOn),
        }
        _set_opt_attr(dv_attrs, "name", dvsc.name)
        _set_opt_attr(dv_attrs, "targetP", dvsc.targetP)
        _set_opt_attr(dv_attrs, "targetVdc", dvsc.targetVdc)
        _set_opt_attr(dv_attrs, "voltageSetpoint", dvsc.voltageSetpoint)
        _set_opt_attr(dv_attrs, "reactivePowerSetpoint", dvsc.reactivePowerSetpoint)
        _set_opt_attr(dv_attrs, "bus1", dvsc.bus1)
        _set_opt_attr(dv_attrs, "connectableBus1", dvsc.connectableBus1)
        _set_opt_attr(dv_attrs, "node1", dvsc.node1)
        _set_opt_attr(dv_attrs, "bus2", dvsc.bus2)
        _set_opt_attr(dv_attrs, "connectableBus2", dvsc.connectableBus2)
        _set_opt_attr(dv_attrs, "node2", dvsc.node2)
        dv_el: ET.Element = ET.SubElement(vl_el, "iidm:voltageSourceConverter", dv_attrs)
        if dvsc.pccTerminal is not None:
            pcc_attrs: Dict[str, str] = {"id": dvsc.pccTerminal.id}
            if dvsc.pccTerminal.side is not None:
                pcc_attrs["side"] = dvsc.pccTerminal.side.value
            else:
                pass
            ET.SubElement(dv_el, "iidm:pccTerminal", pcc_attrs)
        else:
            pass
        if dvsc.droopCurve is not None and len(dvsc.droopCurve.segments) > 0:
            dc_el: ET.Element = ET.SubElement(dv_el, "iidm:droopCurve")
            seg: IidmDroopCurveSegment
            for seg in dvsc.droopCurve.segments:
                ET.SubElement(dc_el, "iidm:segment", {"minV": str(seg.minV), "maxV": str(seg.maxV), "k": str(seg.k)})
        else:
            pass
        _write_reactive_limits(dv_el, dvsc.reactiveLimits)

    dlcc: IidmLineCommutatedConverter
    for dlcc in vl.line_commutated_converters:
        dl_attrs_c: Dict[str, str] = {
            "id": dlcc.id,
            "dcNode1": dlcc.dcNode1,
            "dcConnected1": _bool_str(dlcc.dcConnected1),
            "dcNode2": dlcc.dcNode2,
            "dcConnected2": _bool_str(dlcc.dcConnected2),
            "idleLoss": str(dlcc.idleLoss),
            "switchingLoss": str(dlcc.switchingLoss),
            "resistiveLoss": str(dlcc.resistiveLoss),
            "controlMode": dlcc.controlMode.value,
            "reactiveModel": dlcc.reactiveModel.value,
            "powerFactor": str(dlcc.powerFactor),
        }
        _set_opt_attr(dl_attrs_c, "name", dlcc.name)
        _set_opt_attr(dl_attrs_c, "targetP", dlcc.targetP)
        _set_opt_attr(dl_attrs_c, "targetVdc", dlcc.targetVdc)
        _set_opt_attr(dl_attrs_c, "bus1", dlcc.bus1)
        _set_opt_attr(dl_attrs_c, "connectableBus1", dlcc.connectableBus1)
        _set_opt_attr(dl_attrs_c, "node1", dlcc.node1)
        _set_opt_attr(dl_attrs_c, "bus2", dlcc.bus2)
        _set_opt_attr(dl_attrs_c, "connectableBus2", dlcc.connectableBus2)
        _set_opt_attr(dl_attrs_c, "node2", dlcc.node2)
        dl_el_c: ET.Element = ET.SubElement(vl_el, "iidm:lineCommutatedConverter", dl_attrs_c)
        if dlcc.pccTerminal is not None:
            pcc_attrs_l: Dict[str, str] = {"id": dlcc.pccTerminal.id}
            if dlcc.pccTerminal.side is not None:
                pcc_attrs_l["side"] = dlcc.pccTerminal.side.value
            else:
                pass
            ET.SubElement(dl_el_c, "iidm:pccTerminal", pcc_attrs_l)
        else:
            pass


def _write_two_windings_transformer(parent: ET.Element, tr: IidmTwoWindingsTransformer) -> None:
    """
    Append a twoWindingsTransformer XML element.

    :param parent: Parent substation or network XML element.
    :param tr: IidmTwoWindingsTransformer instance.
    """
    attrs: Dict[str, str] = {
        "id": tr.id,
        "r": str(tr.r),
        "x": str(tr.x),
        "g": str(tr.g),
        "b": str(tr.b),
        "ratedU1": str(tr.ratedU1),
        "ratedU2": str(tr.ratedU2),
        "voltageLevelId1": tr.voltageLevelId1,
        "voltageLevelId2": tr.voltageLevelId2,
    }
    _set_opt_attr(attrs, "name", tr.name)
    _set_opt_attr(attrs, "ratedS", tr.ratedS)
    _set_opt_attr(attrs, "bus1", tr.bus1)
    _set_opt_attr(attrs, "connectableBus1", tr.connectableBus1)
    _set_opt_attr(attrs, "node1", tr.node1)
    _set_opt_attr(attrs, "bus2", tr.bus2)
    _set_opt_attr(attrs, "connectableBus2", tr.connectableBus2)
    _set_opt_attr(attrs, "node2", tr.node2)
    tr_el: ET.Element = ET.SubElement(parent, "iidm:twoWindingsTransformer", attrs)

    if tr.ratioTapChanger is not None:
        _write_ratio_tap_changer(tr_el, "iidm:ratioTapChanger", tr.ratioTapChanger)
    else:
        pass
    if tr.phaseTapChanger is not None:
        _write_phase_tap_changer(tr_el, "iidm:phaseTapChanger", tr.phaseTapChanger)
    else:
        pass


def _write_three_windings_transformer(parent: ET.Element, tr: IidmThreeWindingsTransformer) -> None:
    """
    Append a threeWindingsTransformer XML element.

    :param parent: Parent substation or network XML element.
    :param tr: IidmThreeWindingsTransformer instance.
    """
    attrs: Dict[str, str] = {
        "id": tr.id,
        "ratedU0": str(tr.ratedU0),
        "ratedU1": str(tr.ratedU1),
        "ratedU2": str(tr.ratedU2),
        "ratedU3": str(tr.ratedU3),
        "r1": str(tr.r1),
        "x1": str(tr.x1),
        "g1": str(tr.g1),
        "b1": str(tr.b1),
        "r2": str(tr.r2),
        "x2": str(tr.x2),
        "g2": str(tr.g2),
        "b2": str(tr.b2),
        "r3": str(tr.r3),
        "x3": str(tr.x3),
        "g3": str(tr.g3),
        "b3": str(tr.b3),
        "voltageLevelId1": tr.voltageLevelId1,
        "voltageLevelId2": tr.voltageLevelId2,
        "voltageLevelId3": tr.voltageLevelId3,
    }
    _set_opt_attr(attrs, "name", tr.name)
    _set_opt_attr(attrs, "ratedS1", tr.ratedS1)
    _set_opt_attr(attrs, "ratedS2", tr.ratedS2)
    _set_opt_attr(attrs, "ratedS3", tr.ratedS3)
    _set_opt_attr(attrs, "bus1", tr.bus1)
    _set_opt_attr(attrs, "connectableBus1", tr.connectableBus1)
    _set_opt_attr(attrs, "node1", tr.node1)
    _set_opt_attr(attrs, "bus2", tr.bus2)
    _set_opt_attr(attrs, "connectableBus2", tr.connectableBus2)
    _set_opt_attr(attrs, "node2", tr.node2)
    _set_opt_attr(attrs, "bus3", tr.bus3)
    _set_opt_attr(attrs, "connectableBus3", tr.connectableBus3)
    _set_opt_attr(attrs, "node3", tr.node3)
    tr_el: ET.Element = ET.SubElement(parent, "iidm:threeWindingsTransformer", attrs)

    if tr.ratioTapChanger1 is not None:
        _write_ratio_tap_changer(tr_el, "iidm:ratioTapChanger1", tr.ratioTapChanger1)
    else:
        pass
    if tr.phaseTapChanger1 is not None:
        _write_phase_tap_changer(tr_el, "iidm:phaseTapChanger1", tr.phaseTapChanger1)
    else:
        pass
    if tr.ratioTapChanger2 is not None:
        _write_ratio_tap_changer(tr_el, "iidm:ratioTapChanger2", tr.ratioTapChanger2)
    else:
        pass
    if tr.phaseTapChanger2 is not None:
        _write_phase_tap_changer(tr_el, "iidm:phaseTapChanger2", tr.phaseTapChanger2)
    else:
        pass
    if tr.ratioTapChanger3 is not None:
        _write_ratio_tap_changer(tr_el, "iidm:ratioTapChanger3", tr.ratioTapChanger3)
    else:
        pass
    if tr.phaseTapChanger3 is not None:
        _write_phase_tap_changer(tr_el, "iidm:phaseTapChanger3", tr.phaseTapChanger3)
    else:
        pass


def write_xiidm_file(circuit: IidmCircuit, file_path: str, logger: Logger | None = None) -> None:
    """
    Serialize an IidmCircuit to an XIIDM (.iidm, .xiidm, .xiidm.bz2) XML file.

    :param circuit: IidmCircuit to serialize.
    :param file_path: Destination file path.
    :param logger: Optional VeraGrid Logger.
    """
    ns_uri: str = f"http://www.powsybl.org/schema/iidm/{circuit.iidm_version}"
    root_attrs: Dict[str, str] = {
        "xmlns:iidm": ns_uri,
        "xmlns:slt": "http://www.powsybl.org/schema/iidm/ext/slack_terminal/1_5",
        "id": circuit.id if circuit.id != "" else "sim1",
        "caseDate": circuit.caseDate,
        "forecastDistance": str(circuit.forecastDistance),
        "sourceFormat": circuit.sourceFormat,
        "minimumValidationLevel": circuit.minimumValidationLevel,
    }
    _set_opt_attr(root_attrs, "name", circuit.name)
    root: ET.Element = ET.Element("iidm:network", root_attrs)

    dcn: IidmDcNode
    for dcn in circuit.dc_nodes:
        dcn_attrs: Dict[str, str] = {"id": dcn.id, "nominalV": str(dcn.nominalV)}
        _set_opt_attr(dcn_attrs, "name", dcn.name)
        _set_opt_attr(dcn_attrs, "v", dcn.v)
        ET.SubElement(root, "iidm:dcNode", dcn_attrs)

    dcsw: IidmDcSwitch
    for dcsw in circuit.dc_switches:
        dcsw_attrs: Dict[str, str] = {
            "id": dcsw.id,
            "kind": dcsw.kind.value,
            "open": _bool_str(dcsw.open),
            "dcNode1": dcsw.dcNode1,
            "dcNode2": dcsw.dcNode2,
        }
        _set_opt_attr(dcsw_attrs, "name", dcsw.name)
        ET.SubElement(root, "iidm:dcSwitch", dcsw_attrs)

    dcg: IidmDcGround
    for dcg in circuit.dc_grounds:
        dcg_attrs: Dict[str, str] = {
            "id": dcg.id,
            "dcNode": dcg.dcNode,
            "r": str(dcg.r),
            "connected": _bool_str(dcg.connected),
        }
        _set_opt_attr(dcg_attrs, "name", dcg.name)
        ET.SubElement(root, "iidm:dcGround", dcg_attrs)

    dcl: IidmDcLine
    for dcl in circuit.dc_lines:
        dcl_attrs: Dict[str, str] = {
            "id": dcl.id,
            "dcNode1": dcl.dcNode1,
            "dcNode2": dcl.dcNode2,
            "r": str(dcl.r),
            "connected1": _bool_str(dcl.connected1),
            "connected2": _bool_str(dcl.connected2),
        }
        _set_opt_attr(dcl_attrs, "name", dcl.name)
        ET.SubElement(root, "iidm:dcLine", dcl_attrs)

    vl_st: IidmVoltageLevel
    for vl_st in circuit.voltage_levels:
        _write_voltage_level(root, vl_st)

    sub: IidmSubstation
    for sub in circuit.substations:
        sub_attrs: Dict[str, str] = {"id": sub.id}
        _set_opt_attr(sub_attrs, "name", sub.name)
        _set_opt_attr(sub_attrs, "country", sub.country)
        _set_opt_attr(sub_attrs, "tso", sub.tso)
        _set_opt_attr(sub_attrs, "geographicalTags", sub.geographicalTags)
        sub_el: ET.Element = ET.SubElement(root, "iidm:substation", sub_attrs)

        vl: IidmVoltageLevel
        for vl in sub.voltage_levels:
            _write_voltage_level(sub_el, vl)
        tr2: IidmTwoWindingsTransformer
        for tr2 in sub.two_windings_transformers:
            _write_two_windings_transformer(sub_el, tr2)
        tr3: IidmThreeWindingsTransformer
        for tr3 in sub.three_windings_transformers:
            _write_three_windings_transformer(sub_el, tr3)

    for tr2 in circuit.two_windings_transformers:
        _write_two_windings_transformer(root, tr2)
    for tr3 in circuit.three_windings_transformers:
        _write_three_windings_transformer(root, tr3)

    line: IidmLine
    for line in circuit.lines:
        ln_attrs: Dict[str, str] = {
            "id": line.id,
            "r": str(line.r),
            "x": str(line.x),
            "g1": str(line.g1),
            "b1": str(line.b1),
            "g2": str(line.g2),
            "b2": str(line.b2),
            "voltageLevelId1": line.voltageLevelId1,
            "voltageLevelId2": line.voltageLevelId2,
        }
        _set_opt_attr(ln_attrs, "name", line.name)
        _set_opt_attr(ln_attrs, "bus1", line.bus1)
        _set_opt_attr(ln_attrs, "connectableBus1", line.connectableBus1)
        _set_opt_attr(ln_attrs, "node1", line.node1)
        _set_opt_attr(ln_attrs, "bus2", line.bus2)
        _set_opt_attr(ln_attrs, "connectableBus2", line.connectableBus2)
        _set_opt_attr(ln_attrs, "node2", line.node2)
        ln_el: ET.Element = ET.SubElement(root, "iidm:line", ln_attrs)
        if line.permanentLimit1 is not None:
            grp1: ET.Element = ET.SubElement(ln_el, "iidm:operationalLimitsGroup1", {"id": "DEFAULT"})
            ET.SubElement(grp1, "iidm:currentLimits", {"permanentLimit": str(line.permanentLimit1)})
        else:
            pass
        if line.permanentLimit2 is not None:
            grp2: ET.Element = ET.SubElement(ln_el, "iidm:operationalLimitsGroup2", {"id": "DEFAULT"})
            ET.SubElement(grp2, "iidm:currentLimits", {"permanentLimit": str(line.permanentLimit2)})
        else:
            pass

    tl: IidmTieLine
    for tl in circuit.tie_lines:
        tl_attrs: Dict[str, str] = {
            "id": tl.id,
            "danglingLineId1": tl.danglingLineId1,
            "danglingLineId2": tl.danglingLineId2,
        }
        _set_opt_attr(tl_attrs, "name", tl.name)
        ET.SubElement(root, "iidm:tieLine", tl_attrs)

    hvdc: IidmHvdcLine
    for hvdc in circuit.hvdc_lines:
        hv_attrs: Dict[str, str] = {
            "id": hvdc.id,
            "r": str(hvdc.r),
            "nominalV": str(hvdc.nominalV),
            "activePowerSetpoint": str(hvdc.activePowerSetpoint),
            "maxP": str(hvdc.maxP),
            "convertersMode": hvdc.convertersMode.value,
            "converterStation1": hvdc.converterStation1,
            "converterStation2": hvdc.converterStation2,
        }
        _set_opt_attr(hv_attrs, "name", hvdc.name)
        ET.SubElement(root, "iidm:hvdcLine", hv_attrs)

    area: IidmArea
    for area in circuit.areas:
        ar_attrs: Dict[str, str] = {
            "id": area.id,
            "areaType": area.area_type if area.area_type != "" else "ControlArea",
        }
        _set_opt_attr(ar_attrs, "name", area.name)
        _set_opt_attr(ar_attrs, "interchangeTarget", area.interchange_target)
        ar_el: ET.Element = ET.SubElement(root, "iidm:area", ar_attrs)
        vl_id_ref: str
        for vl_id_ref in area.voltage_level_ids:
            ET.SubElement(ar_el, "iidm:voltageLevelRef", {"id": vl_id_ref})
        bnd: IidmAreaBoundary
        for bnd in area.boundaries:
            b_attrs_a: Dict[str, str] = {
                "type": bnd.boundary_type,
                "id": bnd.id,
                "ac": _bool_str(bnd.ac),
            }
            if bnd.side is not None:
                b_attrs_a["side"] = bnd.side.value
            else:
                pass
            ET.SubElement(ar_el, "iidm:areaBoundary", b_attrs_a)

    if len(circuit.slack_terminals) > 0:
        vl_by_gen_id: Dict[str, str] = dict()
        for sub_s in circuit.substations:
            for vl_s in sub_s.voltage_levels:
                for g_s in vl_s.generators:
                    vl_by_gen_id[g_s.id] = vl_s.id
        for vl_s in circuit.voltage_levels:
            for g_s in vl_s.generators:
                vl_by_gen_id[g_s.id] = vl_s.id

        st_ref: IidmTerminalRef
        for st_ref in circuit.slack_terminals:
            ext_id: str = vl_by_gen_id.get(st_ref.id, st_ref.id)
            ext_el: ET.Element = ET.SubElement(root, "iidm:extension", {"id": ext_id})
            st_attrs: Dict[str, str] = {"id": st_ref.id}
            if st_ref.side is not None:
                st_attrs["side"] = st_ref.side.value
            else:
                pass
            ET.SubElement(ext_el, "slt:slackTerminal", st_attrs)
    else:
        pass

    if len(circuit.substation_positions) > 0:
        sp: IidmSubstationPosition
        for sp in circuit.substation_positions:
            ext_sp: ET.Element = ET.SubElement(root, "iidm:extension", {"id": sp.substation_id})
            sp_el: ET.Element = ET.SubElement(ext_sp, "iidm:substationPosition")
            ET.SubElement(sp_el, "iidm:coordinate", {"latitude": str(sp.lat), "longitude": str(sp.lon)})
    else:
        pass

    if len(circuit.line_positions) > 0:
        lp: IidmLinePosition
        for lp in circuit.line_positions:
            ext_lp: ET.Element = ET.SubElement(root, "iidm:extension", {"id": lp.line_id})
            lp_el: ET.Element = ET.SubElement(ext_lp, "iidm:linePosition")
            for coord_pair in lp.coordinates:
                ET.SubElement(
                    lp_el,
                    "iidm:coordinate",
                    {"latitude": str(coord_pair[0]), "longitude": str(coord_pair[1])},
                )
    else:
        pass

    ET.indent(root, space="    ")
    xml_bytes: bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if file_path.endswith(".bz2"):
        with bz2.open(file_path, mode="wb") as handle:
            handle.write(xml_bytes)
    else:
        with open(file_path, mode="wb") as handle:
            handle.write(xml_bytes)

    if logger is not None:
        logger.add_info("Saved XIIDM file", value=file_path)
    else:
        pass
