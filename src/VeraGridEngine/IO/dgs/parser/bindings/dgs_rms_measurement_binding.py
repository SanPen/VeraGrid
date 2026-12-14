# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.blksig import BlkSig
from VeraGridEngine.IO.dgs.devices.controls.blkslot import BlkSlot
from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.controls.elmphi import ElmPhi
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.measurements.staimea import StaImea
from VeraGridEngine.IO.dgs.devices.measurements.stapqmea import StaPqmea
from VeraGridEngine.IO.dgs.devices.measurements.stavmea import StaVmea
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import math
import re
from typing import Dict, List, Set, Tuple

from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice
from VeraGridEngine.Devices.Substation.bus import Bus


from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import ElmCompInstanceEntry
from VeraGridEngine.Templates.Rms.buses.rms_meter_templates import (
    build_rms_current_meter_outputs_from_pq,
    build_rms_power_meter_outputs_from_pq,
    build_rms_voltage_meter_outputs_from_dc,
    build_rms_voltage_meter_outputs_from_polar,
)
from VeraGridEngine.Utils.Symbolic.block import Block, RmsPhysicalMeterKind, build_name_to_vars_lookup
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import get_bus_rms_algebraic_vars
from VeraGridEngine.Utils.Symbolic.symbolic import (
    BinOp,
    Const,
    Expr,
    Func,
    Func2,
    UnOp,
    Var,
)
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from VeraGridEngine.IO.dgs.parser.core.dgs_import_metadata import DgsImportMetadata


def _split_slot_signal_labels(signal_labels: List[str]) -> List[str]:
    """
    Expand PowerFactory vector labels into ordered scalar signal names.

    PowerFactory writes vector connections such as ``u1r;u1i`` in one BlkSig
    label. The symbolic runtime uses one scalar variable per component.

    :param signal_labels: Raw normalized BlkSig labels.
    :return: Ordered non-empty scalar signal names.
    """
    scalar_names: List[str] = list()
    signal_label: str
    component_name: str

    for signal_label in signal_labels:
        # Both separators are native PowerFactory list delimiters. Parenthesized
        # graphical duplicate suffixes were already removed by the DGS parser.
        for component_name in re.split(r"[;,]", signal_label):
            component_name = component_name.strip()
            if component_name == "":
                pass
            else:
                scalar_names.append(component_name)
    return scalar_names


def get_veragrid_meter_name(
        meter_kind: RmsPhysicalMeterKind,
        source_fid: str,
) -> str:
    """Return one source-independent visible physical-meter name.

    :param meter_kind: Physical quantity family produced by the meter.
    :param source_fid: Stable source identity used only as a disambiguator.
    :return: VeraGrid-facing block name.
    """
    if meter_kind is RmsPhysicalMeterKind.PHASE_LOCKED_LOOP:
        quantity_name: str = "Phase"
    else:
        quantity_name = meter_kind.value.title()
    return f"{quantity_name} meter {source_fid}"


def get_native_source_target_signal_names(
        dgs_circuit: DgsCircuit,
        source_slot_id: str,
) -> List[str]:
    """
    Resolve the consumer-side names fed by one native source slot.

    A BlkSig display label records the producer symbol (for example ``p``),
    while the consuming DSL port can use a different name (for example
    ``P_act``). Runtime binding must follow the exported endpoint indices, not
    assume that the two labels are equal.

    :param dgs_circuit: Parsed DGS signal graph.
    :param source_slot_id: Native source BlkSlot FID.
    :return: Ordered consumer-side scalar signal names.
    """
    slot_by_id: Dict[str, BlkSlot] = dict()
    slot: BlkSlot
    signal: BlkSig
    target_names: List[str] = list()

    for slot in dgs_circuit.blkslots:
        slot_by_id[slot.ID] = slot

    for signal in dgs_circuit.blksigs:
        producer_slot_id: str = str(signal.pnodfrom).strip()
        if producer_slot_id != source_slot_id:
            pass
        else:
            consumer_slot_id: str = str(signal.pnodto).strip()
            consumer_slot: BlkSlot | None = slot_by_id.get(
                consumer_slot_id,
                None,
            )
            consumer_port_index: int = int(signal.inodto)
            if (
                    consumer_slot is None
                    or consumer_port_index < 0
                    or consumer_port_index >= len(consumer_slot.inputs)
            ):
                pass
            else:
                consumer_components: List[str] = _split_slot_signal_labels(
                    signal_labels=list([
                        consumer_slot.inputs[consumer_port_index],
                    ]),
                )
                component_name: str
                for component_name in consumer_components:
                    if component_name in target_names:
                        pass
                    else:
                        target_names.append(component_name)
    return target_names


def _measurement_entry_sort_key(entry: ElmCompInstanceEntry) -> int:
    """
    Return the stable positional key of one composite measurement slot.

    :param entry: Direct ElmComp slot entry.
    :return: Exported pblk/pelm ordinal or ``-1`` when absent.
    """
    if entry.slot_index is None:
        result: int = -1
    else:
        result = entry.slot_index
    return result


def build_implicit_meter_target_by_slot(
        dgs_circuit: DgsCircuit,
        root_element: ElmComp,
        entries: List[ElmCompInstanceEntry],
) -> Dict[str, str]:
    """
    Infer unwired native-meter targets from the declared frame interface order.

    Some PowerFactory equipment frames omit ``BlkSig`` rows because their slots
    are wired positionally. The controller slot still declares its complete
    input vector, while the root frame declares the external subset. The ordered
    remainder maps one-to-one to the ordered native measurement slots.

    :param dgs_circuit: Parsed DGS circuit.
    :param root_element: Owning ElmComp instance.
    :param entries: Ordered direct root slot instances.
    :return: Meter slot FID to consumer input name.
    """
    slot_by_id: Dict[str, BlkSlot] = dict()
    slot: BlkSlot
    for slot in dgs_circuit.blkslots:
        slot_by_id[slot.ID] = slot

    root_type_id: str = str(root_element.typ_id)
    root_input_names: set[str] = set()
    block_definition: BlkDef
    for block_definition in dgs_circuit.blkdefs:
        if str(block_definition.ID) == root_type_id:
            root_input_names.update(block_definition.inputs)
        else:
            pass

    controller_input_names: List[str] = list()
    entry: ElmCompInstanceEntry
    for entry in entries:
        if entry.slot_id is None or entry.element_kind not in ("ElmDsl", "ElmComp"):
            pass
        else:
            controller_slot: BlkSlot | None = slot_by_id.get(entry.slot_id, None)
            if controller_slot is None or len(controller_slot.inputs) == 0:
                pass
            else:
                if len(controller_input_names) == 0:
                    controller_input_names = _split_slot_signal_labels(
                        signal_labels=controller_slot.inputs,
                    )
                else:
                    # More than one controller consumer makes positional
                    # ownership ambiguous, so no implicit mapping is emitted.
                    controller_input_names = list()
                    break

    internal_controller_inputs: List[str] = list(
        input_name
        for input_name in controller_input_names
        if input_name not in root_input_names
    )
    measurement_entries: List[ElmCompInstanceEntry] = list(
        entry
        for entry in entries
        if entry.element_kind in ("StaVmea", "StaImea", "StaPqmea")
        and entry.slot_id is not None
    )
    measurement_entries.sort(key=_measurement_entry_sort_key)

    target_by_slot: Dict[str, str] = dict()
    mapping_index: int
    if len(internal_controller_inputs) == len(measurement_entries):
        for mapping_index in range(len(measurement_entries)):
            meter_slot_id: str | None = measurement_entries[mapping_index].slot_id
            if meter_slot_id is None:
                pass
            else:
                target_by_slot[meter_slot_id] = internal_controller_inputs[mapping_index]
    else:
        pass
    return target_by_slot


def build_dgs_element_index(dgs_circuit: DgsCircuit) -> Dict[str, DGSElement]:
    """
    Build an exact FID lookup over every parsed DGS class.

    :param dgs_circuit: Parsed source DGS.
    :return: DGS element lookup keyed by FID.
    """
    # The circuit keeps one shared FID index; copy it so the caller owns it.
    return dgs_circuit.build_dgs_element_index()


def build_dynamic_device_index(circuit: MultiCircuit) -> Dict[str, DynamicDevice]:
    """
    Index physical dynamic-capable devices by authoritative DGS idtag.

    :param circuit: Imported VeraGrid circuit.
    :return: Dynamic-device lookup keyed by exact source FID.
    """
    device_by_id: Dict[str, DynamicDevice] = dict()
    api_object: object

    for api_object in circuit.get_all_elements_iter():
        if isinstance(api_object, DynamicDevice):
            device_by_id[str(api_object.idtag)] = api_object
        else:
            pass
    return device_by_id


def build_bus_index(circuit: MultiCircuit) -> Dict[str, Bus]:
    """
    Index VeraGrid buses by authoritative DGS terminal FID.

    :param circuit: Imported VeraGrid circuit.
    :return: Bus lookup keyed by exact source FID.
    """
    bus_by_id: Dict[str, Bus] = dict()
    bus: Bus

    for bus in circuit.buses:
        bus_by_id[str(bus.idtag)] = bus
    return bus_by_id


def resolve_terminal_id(
        pointer_id: str,
        dgs_element_by_id: Dict[str, DGSElement],
) -> str | None:
    """
    Resolve an ElmTerm or StaCubic pointer to its terminal FID.

    :param pointer_id: DGS pointer exported by a native meter.
    :param dgs_element_by_id: Exact DGS element lookup.
    :return: Terminal FID or ``None`` when the pointer is unresolved.
    """
    pointed_element: DGSElement | None = dgs_element_by_id.get(pointer_id, None)

    if isinstance(pointed_element, StaCubic):
        terminal_id: str | None = pointed_element.fold_id
    else:
        if pointed_element is None:
            terminal_id = None
        else:
            # StaVmea may point directly to ElmTerm. The class is deliberately
            # not inferred from a display name; only its authoritative FID is used.
            terminal_id = pointed_element.ID
    return terminal_id


def _get_bus_voltage_expressions(bus: Bus) -> Tuple[Expr, Expr, Expr | None]:
    """
    Return voltage magnitude, angle and optional DC voltage expressions.

    :param bus: Exact measured VeraGrid bus.
    :return: Tuple ``(Vm, Va, Vdc_or_none)``.
    """
    dc_voltage: Var | None
    voltage_magnitude: Var
    voltage_angle: Var
    dc_voltage, voltage_magnitude, voltage_angle = get_bus_rms_algebraic_vars(
        bus_rms_model=bus.rms_model,
    )
    return voltage_magnitude, voltage_angle, dc_voltage


def resolve_cubicle_source(
        cubicle_id: str,
        dgs_element_by_id: Dict[str, DGSElement],
        device_by_id: Dict[str, DynamicDevice],
        bus_by_id: Dict[str, Bus],
) -> Tuple[DynamicDevice | None, Bus | None, int | None]:
    """
    Resolve one measured cubicle to its physical device, bus and terminal side.

    :param cubicle_id: Exact measured StaCubic FID.
    :param dgs_element_by_id: Exact DGS element lookup.
    :param device_by_id: VeraGrid physical-device lookup.
    :param bus_by_id: VeraGrid bus lookup.
    :return: Tuple ``(device, bus, source_terminal_index)``.
    """
    pointed_element: DGSElement | None = dgs_element_by_id.get(cubicle_id, None)

    if isinstance(pointed_element, StaCubic):
        source_device: DynamicDevice | None = device_by_id.get(
            str(pointed_element.obj_id),
            None,
        )
        source_bus: Bus | None = bus_by_id.get(str(pointed_element.fold_id), None)
        source_terminal_index: int | None = int(pointed_element.obj_bus)
        # Resolve only native physical terminals. Unsupported ordinals must
        # not silently become another side's P/Q signal during construction.
        if isinstance(source_device, VSC):
            valid_terminal: bool = source_terminal_index == 0
        elif isinstance(source_device, BranchParent):
            valid_terminal = source_terminal_index in (0, 1)
        else:
            valid_terminal = source_terminal_index == 0
        if valid_terminal:
            pass
        else:
            return None, None, None
    else:
        source_device = None
        source_bus = None
        source_terminal_index = None
    return source_device, source_bus, source_terminal_index


def _get_device_pq_expressions(
        source_device: DynamicDevice,
        source_terminal_index: int,
        source_model: Block | None = None,
) -> Tuple[Expr | None, Expr | None]:
    """
    Resolve P/Q expressions at one exact physical-device terminal.

    :param source_device: Measured physical VeraGrid device.
    :param source_terminal_index: DGS StaCubic terminal ordinal.
    :param source_model: Resolved physical interface before device instantiation.
    :return: Pair ``(P, Q)`` with ``None`` for unavailable channels.
    """
    mapping: Dict[VarPowerFlowReferenceType, Var] = (
        source_device.rms_model.external_mapping if source_model is None else source_model.external_mapping)

    if isinstance(source_device, VSC):
        # ElmVsc cubicle zero is its AC terminal in the DGS topology, whereas
        # the VeraGrid adapter uses Pt/Qt for the same AC-side power.
        active_power: Expr | None = mapping.get(VarPowerFlowReferenceType.Pt, None)
        reactive_power: Expr | None = mapping.get(VarPowerFlowReferenceType.Qt, None)
    else:
        if source_terminal_index == 0:
            active_power = mapping.get(VarPowerFlowReferenceType.Pf, None)
            reactive_power = mapping.get(VarPowerFlowReferenceType.Qf, None)
        else:
            active_power = mapping.get(VarPowerFlowReferenceType.Pt, None)
            reactive_power = mapping.get(VarPowerFlowReferenceType.Qt, None)

        if active_power is None:
            active_power = mapping.get(VarPowerFlowReferenceType.P, None)
        else:
            pass
        if reactive_power is None:
            reactive_power = mapping.get(VarPowerFlowReferenceType.Q, None)
        else:
            pass
    return active_power, reactive_power


def _get_ideal_transformer_relay_pq_expressions(
        circuit: MultiCircuit,
        source_device: DynamicDevice,
        source_terminal_index: int,
        host_device: DynamicDevice,
        import_metadata: DgsImportMetadata | None = None,
        host_model: Block | None = None,
) -> Tuple[Expr | None, Expr | None]:
    """Relay ideal-transformer terminal power from one unique adjacent VSC.

    Topology reduction merges the buses of a zero-impedance transformer, so a
    static power-flow result cannot retain that transformer's internal branch
    flow. When an equipment controller owns the only VSC on the opposite side,
    lossless terminal balance makes the VSC AC power the exact physical signal
    measured at the remote transformer terminal. The meter identity and
    terminal declaration remain attached to the transformer.

    :param circuit: Canonical circuit used to validate unique adjacency.
    :param source_device: Physical device selected by the native meter.
    :param source_terminal_index: Measured transformer terminal ordinal.
    :param host_device: Dynamic equipment root that consumes the meter signal.
    :param import_metadata: Shared metadata registry for an owned DGS import.
    :param host_model: Physical host interface before template instantiation.
    :return: Relayed active/reactive expressions, or two ``None`` values.
    """
    if (
            isinstance(source_device, Transformer2W)
            and isinstance(host_device, VSC)
            and float(source_device.R_corrected) ** 2 + float(source_device.X) ** 2 <= 1.0e-24
            and source_terminal_index in (0, 1)
    ):
        pass
    else:
        return None, None

    host_ac_bus: Bus | None
    if host_device.bus_to is not None and not host_device.bus_to.is_dc:
        host_ac_bus = host_device.bus_to
    else:
        if host_device.bus_from is not None and not host_device.bus_from.is_dc:
            host_ac_bus = host_device.bus_from
        else:
            host_ac_bus = None

    if host_ac_bus is None:
        return None, None
    else:
        pass

    transformer_from_is_host: bool = source_device.bus_from is host_ac_bus
    transformer_to_is_host: bool = source_device.bus_to is host_ac_bus
    if transformer_from_is_host or transformer_to_is_host:
        pass
    else:
        return None, None

    # The relay is valid only for a two-device junction. Any additional active
    # branch or injection would contribute power that the VSC terminal alone
    # cannot represent.
    connected_devices_are_exact: bool = True
    connected_device_count: int = 0
    candidate_branch: object
    for candidate_branch in circuit.get_branches_iter(
            add_vsc=True,
            add_hvdc=True,
            add_switch=True,
    ):
        if isinstance(candidate_branch, BranchParent) and candidate_branch.active:
            candidate_is_connected: bool = (
                candidate_branch.bus_from is host_ac_bus
                or candidate_branch.bus_to is host_ac_bus
            )
            if candidate_is_connected:
                connected_device_count += 1
                if candidate_branch is source_device or candidate_branch is host_device:
                    pass
                else:
                    connected_devices_are_exact = False
            else:
                pass
        else:
            pass

    candidate_injection: object
    for candidate_injection in circuit.get_injection_devices_iter():
        if isinstance(candidate_injection, DynamicDevice) and candidate_injection.active:
            if candidate_injection.bus is host_ac_bus:
                connected_devices_are_exact = False
            else:
                pass
        else:
            pass

    if connected_devices_are_exact and connected_device_count == 2:
        pass
    else:
        return None, None

    host_mapping: Dict[VarPowerFlowReferenceType, Var] = (
        host_device.rms_model.external_mapping if host_model is None else host_model.external_mapping
    )
    host_active_power: Expr | None = host_mapping.get(
        VarPowerFlowReferenceType.Pt,
        None,
    )
    host_reactive_power: Expr | None = host_mapping.get(
        VarPowerFlowReferenceType.Qt,
        None,
    )
    if host_active_power is None or host_reactive_power is None:
        return None, None
    else:
        pass

    measured_terminal_is_host: bool = (
        (source_terminal_index == 0 and transformer_from_is_host)
        or (source_terminal_index == 1 and transformer_to_is_host)
    )
    if measured_terminal_is_host:
        return Const(-1.0) * host_active_power, Const(-1.0) * host_reactive_power
    else:
        return host_active_power, host_reactive_power


def _get_dc_branch_current_expression(
        source_device: DynamicDevice,
        source_terminal_index: int,
) -> Expr | None:
    """Return the signed DC current entering one measured branch terminal.

    RMS DC branches expose their series current through ``If_dc``. Some
    three-terminal devices also expose the explicit opposite-terminal
    ``It_dc`` channel. The retained from-current must be negated at the
    opposite terminal when no side-specific channel exists. Cable shunt
    current is added separately by the meter builder.

    :param source_device: Exact measured physical branch.
    :param source_terminal_index: Retained branch terminal ordinal.
    :return: Signed per-unit DC current, or ``None`` when unavailable.
    """
    mapping: Dict[VarPowerFlowReferenceType, Var] = (
        source_device.rms_model.external_mapping
    )
    from_current: Expr | None = mapping.get(
        VarPowerFlowReferenceType.If_dc,
        None,
    )
    to_current: Expr | None = mapping.get(
        VarPowerFlowReferenceType.It_dc,
        None,
    )

    if source_terminal_index == 0:
        current_expression: Expr | None = from_current
    else:
        if to_current is not None:
            current_expression = to_current
        else:
            if from_current is not None:
                current_expression = Const(-1.0) * from_current
            else:
                current_expression = None
    return current_expression


def _build_dc_current_alias_expressions(
        meter: StaImea,
        signal_names: List[str],
        measured_bus: Bus,
        source_device: DynamicDevice,
        source_terminal_index: int,
        system_base_mva: float,
) -> Dict[str, Expr]:
    """Map a native DC current meter without introducing AC voltage inputs.

    PowerFactory ``StaImea`` mode 2 exposes the physical current in kA. The
    VeraGrid RMS DC network stores branch current in per unit on the circuit
    MVA base, whose corresponding kA base is ``Sbase / Vnom``. Mode 1 remains
    per unit. The imaginary component of a scalar DC current is identically
    zero.

    :param meter: Parsed native current meter carrying its unit mode.
    :param signal_names: Scalar outgoing BlkSig aliases.
    :param measured_bus: Exact measured DC terminal.
    :param source_device: Exact retained DC branch.
    :param source_terminal_index: Retained branch terminal ordinal.
    :param system_base_mva: VeraGrid circuit power base in MVA.
    :return: Alias-to-expression mapping, empty when current is unavailable.
    """
    dc_current: Expr | None = _get_dc_branch_current_expression(
        source_device=source_device,
        source_terminal_index=source_terminal_index,
    )
    if dc_current is None:
        return dict()
    else:
        pass

    # PowerFactory reports the current entering the measured cable cubicle.
    # For a lumped pi cable that is the series current plus the local C/2
    # charging current. Keep If_dc itself unchanged because nodal power balance
    # and line energy use the series branch current.
    terminal_current: Expr = dc_current
    if isinstance(source_device, Line):
        terminal_capacitance: float = 0.5 * max(
            0.0,
            float(source_device.dc_shunt_capacitance_pu_seconds),
        )
        voltage_derivative: Var | None = measured_bus.rms_model.external_mapping.get(
            VarPowerFlowReferenceType.d_Vdc,
            None,
        )
        if terminal_capacitance > 0.0 and voltage_derivative is not None:
            terminal_current = (
                terminal_current
                + Const(terminal_capacitance) * voltage_derivative
            )
        else:
            pass
    else:
        pass

    if (
            meter.i_mode == 2
            and system_base_mva > 0.0
            and measured_bus.Vnom > 0.0
    ):
        # MVA / kV is kA, so this converts the DC network per-unit current to
        # the physical unit declared by the PowerFactory DSL interface.
        current_scale: float = system_base_mva / float(measured_bus.Vnom)
    else:
        current_scale = 1.0

    scaled_current: Expr = Const(current_scale) * terminal_current
    alias_expressions: Dict[str, Expr] = dict()
    signal_name: str
    normalized_name: str
    for signal_name in signal_names:
        normalized_name = signal_name.lower()
        if "ii" in normalized_name or normalized_name.endswith("imag"):
            alias_expressions[signal_name] = Const(0.0)
        else:
            alias_expressions[signal_name] = scaled_current
    return alias_expressions


def _get_device_power_base_mva(source_device: DynamicDevice) -> float | None:
    """
    Return the explicit nominal MVA base of a measured physical device.

    :param source_device: Exact device referenced by the native meter cubicle.
    :return: Positive device power base or ``None`` when the class has no such base.
    """
    power_base_mva: float | None

    if isinstance(source_device, VSC):
        power_base_mva = float(source_device.rate)
    else:
        if isinstance(source_device, (Transformer2W, Line, SeriesReactance)):
            power_base_mva = float(source_device.rate)
        else:
            if isinstance(source_device, (Generator, StaticGenerator)):
                power_base_mva = float(source_device.Snom)
            else:
                power_base_mva = None

    if power_base_mva is None or power_base_mva <= 0.0:
        return None
    else:
        return power_base_mva


def get_ac_current_meter_unit_scale(meter: StaImea, measured_bus: Bus,
                                     system_base_mva: float) -> float:
    """Convert network AC current to native physical/user-defined output units.

    PF2024 current measurement section 2: mode 0 outputs kA, mode 1 uses
    the connected equipment rating, and mode 2 uses Inom (in kA). The latter
    two physical-unit selections must not inherit the system per-unit base.
    Mode 1 is resolved separately from the exact measured equipment contract.
    """
    if meter.i_mode == 1:
        return 1.0
    if meter.i_mode not in (0, 2):
        raise ValueError('Unsupported native AC current meter output base')
    if (not math.isfinite(system_base_mva) or system_base_mva <= 0.0
            or not math.isfinite(measured_bus.Vnom) or measured_bus.Vnom <= 0.0):
        raise ValueError('Native AC current meter requires positive system and voltage bases')
    scale = system_base_mva/(math.sqrt(3.0)*float(measured_bus.Vnom))
    if meter.i_mode == 2:
        if not math.isfinite(meter.Inom) or meter.Inom <= 0.0:
            raise ValueError('Native user-defined current meter requires positive Inom')
        scale /= float(meter.Inom)
    return scale

def native_meter_output_aliases(circuit: DgsCircuit, source_slot_id: str) -> Dict[str, str]:
    """Use both native connector ordinals to map receiver names to native outputs."""
    slots = {slot.ID: slot for slot in circuit.blkslots}
    source = slots[source_slot_id]
    aliases: Dict[str, str] = {}
    for cable in circuit.blksigs:
        if str(cable.pnodfrom).lstrip('#') != source_slot_id:
            continue
        target = slots.get(str(cable.pnodto).lstrip('#'))
        if target is None:
            continue
        source_port, target_port = int(cable.inodfrom), int(cable.inodto)
        if not 0 <= source_port < len(source.outputs) or not 0 <= target_port < len(target.inputs):
            raise ValueError('Native meter cable has an invalid source or target port')
        outputs = [name.strip() for name in source.outputs[source_port].split(';')]
        inputs = [name.strip() for name in target.inputs[target_port].split(';')]
        if len(outputs) != len(inputs):
            raise ValueError('Native meter cable has mismatched vector sizes')
        for name, output in zip(inputs, outputs):
            if name in aliases and aliases[name] != output:
                raise ValueError('Native meter receiver alias has conflicting output ports')
            aliases[name] = output
    return aliases


def build_voltage_alias_expressions(
        meter: StaVmea,
        signal_names: List[str],
        measured_bus: Bus,
        output_channels: Dict[str, str] | None = None,
) -> Dict[str, Expr]:
    """
    Map exported voltage-slot aliases to physical bus expressions.

    :param meter: Parsed native voltage meter.
    :param signal_names: Scalar outgoing BlkSig aliases.
    :param measured_bus: Exact measured VeraGrid bus.
    :param output_channels: Receiver-to-native output names proved by cable ordinals.
    :return: Alias-to-expression mapping.
    """
    if meter.outserv != 0:
        return dict()
    else:
        pass

    voltage_magnitude: Expr
    voltage_angle: Expr
    dc_voltage: Expr | None
    voltage_magnitude, voltage_angle, dc_voltage = _get_bus_voltage_expressions(
        bus=measured_bus,
    )
    nominal_frequency_hz: Const = Const(
        meter.nominalFreq if meter.nominalFreq > 0.0 else 50.0
    )
    if dc_voltage is None:
        native_outputs: Dict[str, Expr] = build_rms_voltage_meter_outputs_from_polar(
            vm=voltage_magnitude,
            va=voltage_angle,
            measured_frequency_hz=nominal_frequency_hz,
            nominal_frequency_hz=nominal_frequency_hz,
        )
    else:
        native_outputs = build_rms_voltage_meter_outputs_from_dc(
            vdc=dc_voltage,
            nominal_frequency_hz=nominal_frequency_hz,
        )
        # For a single terminal on its nominal voltage base, the standard
        # StaVmea output u is the RMS magnitude. The real output ur still
        # uses the signed bus voltage, as do the DC network equations.
        if (meter.i_mode == 1 and meter.iOutput == 0 and meter.iUdcOutput == 0
                and not meter.pbusbar2):
            native_outputs["u"] = sym.abs(dc_voltage)
        else:
            pass

    alias_expressions: Dict[str, Expr] = dict()
    signal_name: str
    normalized_name: str
    source_expression: Expr

    for signal_name in signal_names:
        native_channel = output_channels.get(signal_name, signal_name) if output_channels else signal_name
        normalized_name = native_channel.lower()
        native_name = next((name for name in native_outputs if name.lower() == normalized_name), None)
        if native_name is not None and normalized_name not in ("fe", "fref"):
            alias_expressions[signal_name] = native_outputs[native_name]
            continue
        if "u1r" in normalized_name or normalized_name in ("ur", "xr_pos", "alpha"):
            source_expression = native_outputs["ur"]
        else:
            if "u1i" in normalized_name or normalized_name in ("ui", "xi_pos", "beta"):
                source_expression = native_outputs["ui"]
            else:
                if normalized_name.startswith("cosphi") or normalized_name == "cosref":
                    source_expression = sym.cos(voltage_angle)
                else:
                    if normalized_name.startswith("sinphi") or normalized_name == "sinref":
                        source_expression = sym.sin(voltage_angle)
                    else:
                        if "phi" in normalized_name:
                            source_expression = voltage_angle
                        else:
                            if normalized_name in ("fe", "fref"):
                                # PowerFactory StaVmea exports ``fe`` and
                                # ``fref`` as per-unit electrical/reference
                                # frequency. They are distinct from ``Fnom``
                                # and explicit ``*_Hz`` channels routed through
                                # the same native voltage-measurement slot.
                                source_expression = Const(1.0)
                            else:
                                if (
                                        normalized_name.startswith("f")
                                        or "_hz" in normalized_name
                                ):
                                    source_expression = nominal_frequency_hz
                                else:
                                    if dc_voltage is None:
                                        source_expression = native_outputs["u"]
                                    else:
                                        source_expression = dc_voltage
        alias_expressions[signal_name] = source_expression
    return alias_expressions


def build_current_alias_expressions(
        meter: StaImea,
        signal_names: List[str],
        measured_bus: Bus,
        source_device: DynamicDevice,
        source_terminal_index: int,
        system_base_mva: float,
        host_model: Block | None = None,
        output_channels: Dict[str, str] | None = None,
        source_model: Block | None = None,
) -> Dict[str, Expr]:
    """
    Map exported current-slot aliases to physical terminal expressions.

    :param meter: Parsed native current meter carrying its output-unit mode.
    :param signal_names: Scalar outgoing BlkSig aliases.
    :param measured_bus: Exact measured VeraGrid bus.
    :param source_device: Exact measured physical device.
    :param source_terminal_index: Measured DGS terminal ordinal.
    :param system_base_mva: VeraGrid circuit power base in MVA.
    :param host_model: Imported consumer model declaring any input-base conversion.
    :param output_channels: Receiver-to-native output names proved by cable ordinals.
    :param source_model: Physical signal endpoints retained across instantiation.
    :return: Alias-to-expression mapping.
    """
    if meter.outserv != 0:
        return dict()
    else:
        pass

    if measured_bus.is_dc:
        return _build_dc_current_alias_expressions(
            meter=meter,
            signal_names=signal_names,
            measured_bus=measured_bus,
            source_device=source_device,
            source_terminal_index=source_terminal_index,
            system_base_mva=system_base_mva,
        )
    else:
        pass

    voltage_magnitude: Expr
    voltage_angle: Expr
    dc_voltage: Expr | None
    voltage_magnitude, voltage_angle, dc_voltage = _get_bus_voltage_expressions(
        bus=measured_bus,
    )
    active_power: Expr | None
    reactive_power: Expr | None
    active_power, reactive_power = _get_device_pq_expressions(
        source_device=source_device,
        source_terminal_index=source_terminal_index,
        source_model=source_model,
    )
    if active_power is None:
        return dict()
    else:
        pass
    if reactive_power is None:
        reactive_power = Const(0.0)
    else:
        pass
    native_outputs: Dict[str, Expr] = build_rms_current_meter_outputs_from_pq(
        vm=voltage_magnitude,
        va=voltage_angle,
        p=active_power,
        q=reactive_power,
    )
    current_scale: float = get_ac_current_meter_unit_scale(meter, measured_bus, system_base_mva)
    device_power_base_mva: float | None = _get_device_power_base_mva(
        source_device=source_device,
    )
    if (
            meter.i_mode == 1
            and device_power_base_mva is not None
            and system_base_mva > 0.0
    ):
        # RMS network currents use the circuit MVA base. PowerFactory's
        # per-unit current meter uses the explicit nominal base of the device
        # referenced by its cubicle, so convert before feeding the DSL.
        current_scale = system_base_mva / device_power_base_mva
        if host_model is None:
            pass
        else:
            # Some OEM controllers receive the native meter on a declared
            # rated-voltage base and immediately convert it to their common
            # controller base. Reconstruct that input base from the exported
            # symbolic division itself. This keeps the DSL conversion intact
            # and avoids project- or signal-name-specific scale factors.
            current_scale *= _infer_current_meter_input_voltage_gain(
                host_model=host_model,
                signal_names=signal_names,
                measured_voltage_base_kv=float(measured_bus.Vnom),
            )
    else:
        pass
    if isinstance(source_device, VSC):
        # ElmVsc's native busac current points from the AC network into the
        # converter. VeraGrid's Pt/Qt terminal current uses the opposite branch
        # orientation, so the complete Cartesian current must be reversed.
        current_scale = -current_scale
    else:
        pass
    alias_expressions: Dict[str, Expr] = dict()
    signal_name: str
    normalized_name: str

    for signal_name in signal_names:
        native_channel = output_channels.get(signal_name, signal_name) if output_channels else signal_name
        normalized_name = native_channel.lower()
        native_name = next((name for name in native_outputs if name.lower() == normalized_name), None)
        if native_name is not None:
            alias_expressions[signal_name] = Const(current_scale) * native_outputs[native_name]
            continue
        if "i1r" in normalized_name or normalized_name in ("ir", "xr_pos", "alpha"):
            alias_expressions[signal_name] = Const(current_scale) * native_outputs["ir"]
        else:
            if "i1i" in normalized_name or normalized_name in ("ii", "xi_pos", "beta"):
                alias_expressions[signal_name] = Const(current_scale) * native_outputs["ii"]
            else:
                alias_expressions[signal_name] = Const(current_scale) * native_outputs["i"]
    return alias_expressions


def _collect_dgs_divisions(expression: Expr,
                           divisions: List[Func2]) -> None:
    """
    Collect every native ``dgs_divide`` node below one expression.

    :param expression: Symbolic expression to inspect.
    :param divisions: Output list updated in traversal order.
    :return: None.
    """
    if isinstance(expression, BinOp):
        _collect_dgs_divisions(expression=expression.left, divisions=divisions)
        _collect_dgs_divisions(expression=expression.right, divisions=divisions)
    else:
        if isinstance(expression, UnOp):
            _collect_dgs_divisions(
                expression=expression.operand,
                divisions=divisions,
            )
        else:
            if isinstance(expression, Func):
                _collect_dgs_divisions(expression=expression.arg, divisions=divisions)
            else:
                if isinstance(expression, Func2):
                    if expression.name == "dgs_divide":
                        divisions.append(expression)
                    else:
                        pass
                    _collect_dgs_divisions(
                        expression=expression.arg1,
                        divisions=divisions,
                    )
                    _collect_dgs_divisions(
                        expression=expression.arg2,
                        divisions=divisions,
                    )
                else:
                    pass


def _build_constant_parameter_value_lookup(host_model: Block) -> Dict[int, float]:
    """
    Build the constant parameter values declared by one imported model tree.

    :param host_model: Imported root block.
    :return: Constant values keyed by symbolic variable UID.
    """
    values_by_uid: Dict[int, float] = dict()
    block: Block
    parameter_var: Var
    parameter_value: object

    for block in host_model.get_all_blocks():
        # Event parameters preserve the concrete ElmDsl instance values.
        for parameter_var, parameter_value in block.event_dict.items():
            if isinstance(parameter_value, Const) and parameter_value.value is not None:
                values_by_uid[parameter_var.uid] = float(parameter_value.value)
            else:
                pass

        # Immutable parameters may also participate in a generated base ratio.
        for parameter_var, parameter_value in block.parameters.items():
            if isinstance(parameter_value, Const) and parameter_value.value is not None:
                values_by_uid[parameter_var.uid] = float(parameter_value.value)
            else:
                pass

    return values_by_uid


def _get_declared_values(expression: Expr,
                         values_by_uid: Dict[int, float]) -> List[float]:
    """
    Return constant parameter values referenced by one expression.

    :param expression: Symbolic expression whose dependencies are inspected.
    :param values_by_uid: Known constant parameter values.
    :return: Constant values referenced by the expression.
    """
    declared_values: List[float] = list()
    expression_vars: List[Var] = expression.get_vars()
    expression_var: Var

    for expression_var in expression_vars:
        declared_value: float | None = values_by_uid.get(expression_var.uid, None)
        if declared_value is None:
            pass
        else:
            declared_values.append(declared_value)
    return declared_values


def _infer_current_meter_input_voltage_gain(
        host_model: Block,
        signal_names: List[str],
        measured_voltage_base_kv: float,
) -> float:
    """
    Infer a native current-meter input voltage-base conversion from its consumer.

    A PowerFactory controller may declare ``Un / Ur`` in the first equation
    consuming a per-unit current meter. The meter itself is then expressed on
    ``Ur`` while the VeraGrid network current uses the measured bus base ``Un``.
    This routine identifies that exported ratio structurally and returns
    ``Ur / Un``. Missing or conflicting declarations safely retain unity.

    :param host_model: Imported model consuming the native meter aliases.
    :param signal_names: Exact scalar aliases produced by the meter slot.
    :param measured_voltage_base_kv: VeraGrid bus nominal voltage in kV.
    :return: Unique inferred input-base gain, or one when absent or ambiguous.
    """
    if measured_voltage_base_kv <= 0.0:
        return 1.0
    else:
        pass

    vars_by_name: Dict[str, List[Var]] = build_name_to_vars_lookup(
        block=host_model,
    )
    target_uids: Set[int] = set()
    signal_name: str
    target_var: Var
    for signal_name in signal_names:
        for target_var in vars_by_name.get(signal_name, list()):
            target_uids.add(target_var.uid)

    if len(target_uids) == 0:
        return 1.0
    else:
        pass

    values_by_uid: Dict[int, float] = _build_constant_parameter_value_lookup(
        host_model=host_model,
    )
    candidate_gains: List[float] = list()
    block: Block
    equation: Expr
    equation_uids: Set[int]
    divisions: List[Func2]
    division: Func2

    for block in host_model.get_all_blocks():
        for equation in block.algebraic_eqs:
            equation_uids = set(variable.uid for variable in equation.get_vars())
            if len(target_uids.intersection(equation_uids)) == 0:
                pass
            else:
                divisions = list()
                _collect_dgs_divisions(
                    expression=equation,
                    divisions=divisions,
                )
                for division in divisions:
                    numerator_values: List[float] = _get_declared_values(
                        expression=division.arg1,
                        values_by_uid=values_by_uid,
                    )
                    denominator_values: List[float] = _get_declared_values(
                        expression=division.arg2,
                        values_by_uid=values_by_uid,
                    )
                    numerator_matches_bus: bool = any(
                        abs(value - measured_voltage_base_kv)
                        <= 1.0e-9 * max(1.0, measured_voltage_base_kv)
                        for value in numerator_values
                    )
                    denominator_value: float
                    if numerator_matches_bus:
                        for denominator_value in denominator_values:
                            candidate_gain: float = (
                                denominator_value / measured_voltage_base_kv
                            )
                            is_plausible_voltage_ratio: bool = (
                                candidate_gain >= 0.5
                                and candidate_gain <= 2.0
                                and abs(candidate_gain - 1.0) > 1.0e-9
                            )
                            if is_plausible_voltage_ratio:
                                candidate_gains.append(candidate_gain)
                            else:
                                pass
                    else:
                        pass

    unique_gains: List[float] = list()
    candidate_gain = 1.0
    for candidate_gain in candidate_gains:
        gain_already_present: bool = any(
            abs(candidate_gain - existing_gain) <= 1.0e-9
            for existing_gain in unique_gains
        )
        if gain_already_present:
            pass
        else:
            unique_gains.append(candidate_gain)

    if len(unique_gains) == 1:
        return unique_gains[0]
    else:
        return 1.0


def _get_ideal_switch_junction_pq_expressions(
        circuit: MultiCircuit,
        source_device: DynamicDevice,
        source_terminal_index: int,
) -> Tuple[Expr | None, Expr | None]:
    """Recover ideal-switch power at an exact two-branch junction by KCL.

    Load flow merges ideal switch buses and does not retain the switch flow.
    The adjacent finite branch retains its solved terminal power, making this
    relay valid both during initialization and during dynamic execution.
    """
    if not isinstance(source_device, Switch) or not source_device.active:
        return None, None
    if source_terminal_index not in (0, 1) or source_device.R ** 2 + source_device.X ** 2 > 1e-24:
        return None, None
    bus = source_device.bus_from if source_terminal_index == 0 else source_device.bus_to
    if any(device.active and device.bus is bus for device in circuit.get_injection_devices_iter()):
        return None, None
    neighbors = [branch for branch in circuit.get_branches_iter(add_switch=True)
                 if branch is not source_device and branch.active
                 and (branch.bus_from is bus or branch.bus_to is bus)]
    if len(neighbors) != 1 or isinstance(neighbors[0], Switch):
        return None, None
    neighbor = neighbors[0]
    active, reactive = _get_device_pq_expressions(neighbor, 0 if neighbor.bus_from is bus else 1)
    if active is None or reactive is None:
        return None, None
    return -active, -reactive


def build_power_alias_expressions(
        meter: StaPqmea,
        signal_names: List[str],
        source_device: DynamicDevice,
        source_terminal_index: int,
        system_base_mva: float,
        circuit: MultiCircuit,
        host_device: DynamicDevice,
        import_metadata: DgsImportMetadata | None = None,
        native_source: DGSElement | None = None,
        source_model: Block | None = None,
        host_model: Block | None = None,
) -> Dict[str, Expr]:
    """
    Map exported P/Q-slot aliases to physical terminal power expressions.

    :param meter: Parsed native P/Q meter.
    :param signal_names: Scalar outgoing BlkSig aliases.
    :param source_device: Exact measured physical device.
    :param source_terminal_index: Measured DGS terminal ordinal.
    :param system_base_mva: VeraGrid circuit power base in MVA.
    :param circuit: Canonical circuit used for exact topology validation.
    :param host_device: Dynamic equipment root consuming the measurement.
    :param import_metadata: Shared metadata registry for an owned DGS import.
    :param native_source: Exact source row supplying a rating absent from the host class.
    :param source_model: Physical source interface before template instantiation.
    :param host_model: Physical consumer interface for ideal-transformer relays.
    :return: Alias-to-expression mapping.
    """
    if meter.outserv != 0:
        return dict()
    else:
        pass

    active_power: Expr | None
    reactive_power: Expr | None
    active_power, reactive_power = _get_ideal_transformer_relay_pq_expressions(
        circuit=circuit,
        source_device=source_device,
        source_terminal_index=source_terminal_index,
        host_device=host_device,
        import_metadata=import_metadata,
        host_model=host_model,
    )
    if active_power is None or reactive_power is None:
        active_power, reactive_power = _get_ideal_switch_junction_pq_expressions(
            circuit, source_device, source_terminal_index)
    if active_power is None or reactive_power is None:
        active_power, reactive_power = _get_device_pq_expressions(
            source_device=source_device,
            source_terminal_index=source_terminal_index,
            source_model=source_model,
        )
    else:
        pass
    if active_power is None or reactive_power is None:
        return dict()
    else:
        pass
    # Injection P/Q is positive into the network; branch terminal P/Q is
    # positive from the bus into the element.
    injection = not isinstance(source_device, BranchParent)
    if meter.i_orient == 2:
        orientation = 1.0
    else:
        orientation = (-1.0 if injection else 1.0) * (1.0 if meter.i_orient == 0 else -1.0)
    if meter.i_mode == 0:
        power_scale = system_base_mva  # physical MW/Mvar
    elif meter.i_mode == 1:
        device_base = _get_device_power_base_mva(source_device)
        if isinstance(native_source, ElmGenstat):
            device_base = float(native_source.sgn) * max(1, int(native_source.ngnum))
        if device_base is None or device_base <= 0.0:
            return dict()
        power_scale = system_base_mva / device_base
    elif meter.i_mode == 2 and meter.Snom > 0.0:
        power_scale = system_base_mva / float(meter.Snom)
    else:
        return dict()
    native_outputs: Dict[str, Expr] = build_rms_power_meter_outputs_from_pq(
        p=Const(orientation * power_scale) * active_power,
        q=Const(orientation * power_scale) * reactive_power,
    )
    alias_expressions: Dict[str, Expr] = dict()
    signal_name: str

    for signal_name in signal_names:
        if signal_name.lower().startswith("q") or signal_name.lower().endswith("_q"):
            alias_expressions[signal_name] = native_outputs["q"]
        else:
            alias_expressions[signal_name] = native_outputs["p"]
    return alias_expressions


def resolve_native_pll_element(
        root_element: ElmComp,
        dgs_circuit: DgsCircuit,
) -> ElmPhi | None:
    """
    Resolve an enriched native PLL row owned by one composite root.

    PowerFactory keeps the built-in measurement outside ``ElmComp.pElm`` in
    some export versions. Its authoritative ``fold_id`` still identifies the
    owning composite, which is sufficient without relying on display names.

    :param root_element: Composite model whose PLL slot is being bound.
    :param dgs_circuit: Parsed DGS containing optional ``ElmPhi`` rows.
    :return: Unique owned PLL row or ``None`` when unavailable or ambiguous.
    """
    matching_elements: List[ElmPhi] = list()
    meter: ElmPhi
    root_id: str = str(root_element.ID).strip()

    for meter in dgs_circuit.elmphis:
        if str(meter.fold_id).strip() == root_id:
            matching_elements.append(meter)
        else:
            pass

    if len(matching_elements) == 1:
        return matching_elements[0]
    else:
        return None


def remove_meter_target_fallback_ownership(
        host_model: Block,
        target_var: Var,
) -> None:
    """Remove imported receiver ownership superseded by a native meter.

    Graphical DGS inputs are exposed as algebraic variables on their root so
    an unconnected input can retain its imported startup value. Once an exact
    native meter is connected, that meter owns the only solved equation and
    the receiver remains an input alias rather than a second algebraic owner.

    :param host_model: Activated imported controller root.
    :param target_var: Exact receiver input connected to the native meter.
    :return: None.
    """
    target_block: Block
    target_event_var: Var
    target_initial_var: Var

    # Remove runtime and startup fallbacks from whichever imported child
    # declared them. The native meter owns both phases after connection.
    for target_block in host_model.get_all_blocks():
        target_event_vars: List[Var] = list(target_block.event_dict.keys())
        for target_event_var in target_event_vars:
            if target_event_var is target_var:
                target_block.event_dict.pop(target_event_var, None)
            else:
                pass
        target_initial_vars: List[Var] = list(target_block.init_eqs.keys())
        for target_initial_var in target_initial_vars:
            if target_initial_var is target_var:
                target_block.init_eqs.pop(target_initial_var, None)
            else:
                pass

    # Imported wrapper levels may re-expose the same unconnected graphical
    # input as an algebraic unknown without an equation. The physical meter now
    # supplies that equation, so the exact receiver object must no longer be
    # registered as a solved variable at any wrapper level.
    target_index: int
    candidate_index: int
    candidate_var: Var
    mapped_var: Var | None
    for target_block in host_model.get_all_blocks():
        target_index = len(target_block.algebraic_vars)
        for candidate_index, candidate_var in enumerate(target_block.algebraic_vars):
            if candidate_var is target_var:
                target_index = candidate_index
            else:
                pass
        if target_index < len(target_block.algebraic_vars):
            target_block.algebraic_vars.pop(target_index)
        else:
            pass
        mapped_var = target_block.var_mapping.get(target_var.name, None)
        if mapped_var is target_var:
            target_block.var_mapping.pop(target_var.name, None)
        else:
            pass








def build_exact_meter_targets(
        dgs_circuit: DgsCircuit,
        source_slot_id: str,
        child_block_by_slot_id: Dict[str, Block],
) -> Dict[str, List[Var]]:
    """
    Resolve native-meter consumers from exact ``BlkSig`` graph endpoints.

    Equal signal labels are local to their ``BlkSlot`` and do not imply cable
    identity. The source and consumer slot FIDs plus ``inodto`` select the
    authoritative consumer port, matching the graph connection used while the
    DGS composite is built.

    :param dgs_circuit: Parsed DGS signal graph.
    :param source_slot_id: Native meter producer-slot FID.
    :param child_block_by_slot_id: Transient lookup into the canonical block
        tree created during direct DGS conversion.
    :return: Consumer port names mapped to their exact runtime variables.
    """
    slot_by_id: Dict[str, BlkSlot] = dict()
    slot: BlkSlot
    for slot in dgs_circuit.blkslots:
        slot_by_id[slot.ID] = slot

    exact_targets: Dict[str, List[Var]] = dict()
    signal: BlkSig
    for signal in dgs_circuit.blksigs:
        producer_slot_id: str = str(signal.pnodfrom).strip()
        if producer_slot_id != source_slot_id:
            pass
        else:
            consumer_slot_id: str = str(signal.pnodto).strip()
            consumer_block: Block | None = child_block_by_slot_id.get(
                consumer_slot_id,
                None,
            )
            consumer_slot: BlkSlot | None = slot_by_id.get(
                consumer_slot_id,
                None,
            )
            consumer_port_index: int = int(signal.inodto)
            port_ready: bool = (
                consumer_block is not None
                and consumer_slot is not None
                and consumer_port_index >= 0
                and consumer_port_index < len(consumer_slot.inputs)
            )
            if port_ready:
                consumer_components: List[str] = _split_slot_signal_labels(
                    signal_labels=list([
                        consumer_slot.inputs[consumer_port_index],
                    ]),
                )
                input_var_by_name: Dict[str, Var] = dict()
                input_var: Var
                for input_var in consumer_block.in_vars:
                    if input_var.name in input_var_by_name:
                        pass
                    else:
                        input_var_by_name[input_var.name] = input_var

                component_name: str
                for component_name in consumer_components:
                    target_var: Var | None = input_var_by_name.get(
                        component_name,
                        None,
                    )
                    if target_var is None:
                        pass
                    else:
                        targets: List[Var] | None = exact_targets.get(component_name, None)
                        if targets is None:
                            exact_targets[component_name] = list([target_var])
                        else:
                            targets.append(target_var)
            else:
                pass
    return exact_targets
