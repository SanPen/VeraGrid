# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Construct value events only after exact RMS device instances exist."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import math
from typing import Iterable

import numpy as np

from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.IO.dgs.parser.core.dgs_import_metadata import assign_import_template
from VeraGridEngine.Simulations.ShortCircuitStudies.NumericalMethods.short_circuit_sequences import (
    compute_rms_negative_sequence_ybus, compute_zero_sequence_admittances, get_converter_ac_buses,
    get_driving_point_impedance, get_fault_equivalent_impedance,
)
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template



from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import (
    DgsExpressionParser, UnsupportedDgsExpression,
    get_dgs_event_declarations,
)
from VeraGridEngine.IO.dgs.devices.dgs_events import (
    DgsEventAdapter, DgsEventProfile, DgsPowerChangeMode, DgsEventKind,
    DgsEventDeclaration, DgsEventSource, DgsEventInvocation, DgsShortCircuitType,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Comparison, Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import ResetOnRisingEdgeLogic
from VeraGridEngine.basic_structures import IntVec, Logger
from VeraGridEngine.enumerations import DynamicEventTransitionType, FaultType, ParamPowerFlowReferenceType


class DgsEventScope:
    """Associate one DSL source FID with its definitive runtime instance."""

    __slots__ = ("source_id", "block", "slots", "variables", "device", "definition_id", "declarations")

    def __init__(self, source_id: str, block: Block, slots: dict[str, str],
                 variables: dict[str, Var], device: DynamicDevice,
                 definition_id: str | None = None) -> None:
        """Retain exact source identity instead of using model display names.

        :param source_id: ElmDsl FID owning local event definitions.
        :param block: Activated source model.
        :param slots: Composite slot names mapped to exact source element FIDs.
        :param variables: Source DSL names mapped to activated symbolic variables.
        :param device: Physical host owning the activated source instance.
        :param definition_id: Exact nested macro type, or None for the ElmDsl type.
        :return: None.
        """
        self.source_id: str = source_id
        self.block: Block = block
        self.slots: dict[str, str] = dict(slots)
        self.variables: dict[str, Var] = dict(variables)
        self.device: DynamicDevice = device
        self.definition_id: str | None = definition_id
        self.declarations: list[DgsEventDeclaration] | None = None


def bind_dgs_event_source(occurrence: DgsEventSource, scope: DgsEventScope) -> None:
    """Rebind canonical expressions without reading the DSL source again.

    :param occurrence: Exact template occurrence with interpreted declarations.
    :param scope: Activated model occurrence with resolved variables.
    :return: None.
    """
    mapping: dict[Expr | str, Expr] = dict()
    name: str
    canonical: Var
    for name, canonical in occurrence.symbols.items():
        runtime: Var | None = scope.variables.get(name, None)
        if runtime is not None:
            mapping[canonical] = runtime
        else:
            pass
    scope.declarations = list(declaration.remap(mapping) for declaration in occurrence.declarations)


def resolve_dgs_event(declaration: DgsEventDeclaration, definitions: list[DgsEventDeclaration],
                      owners: dict[str, str | None], source_id: str | None) -> DgsEventDeclaration:
    """Resolve a common declaration before selecting its construction adapter.

    :param declaration: Normalized row or DSL invocation.
    :param definitions: Exported named definitions.
    :param owners: Definition FIDs mapped to exact owning common models.
    :param source_id: Calling common model, absent for programmed rows.
    :return: Resolved declaration retaining the invocation's interpreted overrides.
    :raises ValueError: A reference has no unique local definition.
    """
    if declaration.adapter == DgsEventAdapter.Reference:
        candidates: list[DgsEventDeclaration] = list(candidate for candidate in definitions
            if owners[candidate.fields["ID"]] == source_id
            and declaration.fields["name"] in (candidate.fields.get("loc_name", None), candidate.fields["ID"]))
        if len(candidates) != 1:
            raise ValueError("Named event has no unique definition in the calling ElmDsl")
        else:
            definition: DgsEventDeclaration = candidates[0]
            fields: dict[str, str] = dict(definition.fields)
            fields.update(declaration.fields)
            return DgsEventDeclaration(definition.kind, fields, declaration.origin,
                declaration.invocation, declaration.enable, declaration.trigger,
                declaration.statement, declaration.expressions, declaration.temporal_trigger, declaration.trigger_time)
    elif declaration.adapter == DgsEventAdapter.Unsupported:
        raise ValueError("Unsupported event declaration")
    else:
        return declaration


def find_event_variable(block: Block, name: str) -> Var:
    """Resolve a unique variable inside an already identified model instance.

    :param block: Exact target model, never an unrelated catalogue template.
    :param name: Native variable name or explicit DSL-local name.
    :return: Unique canonical variable.
    :raises ValueError: The target name is absent or ambiguous.
    """
    matches: dict[int, Var] = dict()
    child: Block
    variable: Var
    collection: Iterable[Var]
    for child in block.get_all_blocks():
        for collection in (child.in_vars, child.out_vars, child.state_vars,
                           child.algebraic_vars, child.parameters, child.event_dict, child.mode_dict):
            for variable in collection:
                if variable.name == name or variable.name.endswith("__" + name):
                    matches[variable.uid] = variable
                else:
                    pass
    if len(matches) == 1:
        return next(iter(matches.values()))
    else:
        raise ValueError(f"Event variable '{name}' is missing or ambiguous ({len(matches)} matches)")


def _event_number(fields: dict[str, str], name: str, default: float | None = None) -> float:
    """Read finite native event data without silently repairing invalid values.

    :param fields: Exported attributes.
    :param name: Required numeric attribute.
    :param default: Explicit fallback for an optional attribute.
    :return: Finite value.
    :raises ValueError: A required attribute is missing or not finite.
    """
    raw: str | None = fields.get(name, None)
    if raw is None or raw in ("", "*"):
        if default is None:
            raise ValueError(f"Missing event attribute '{name}'")
        else:
            return default
    else:
        value: float = float(raw.replace(",", "."))
        if math.isfinite(value):
            return value
        else:
            raise ValueError(f"Nonfinite event attribute '{name}'")


def _mapped_power(block: Block, active: bool, load: bool) -> Var:
    """Select a changeable power parameter through its public API mapping.

    :param block: Exact physical RMS model.
    :param active: Select active rather than reactive power.
    :param load: Select the load rather than generator mapping.
    :return: Unique parameter initialized in system-base per unit.
    :raises ValueError: No unique power parameter is exposed by the model.
    """
    key: ParamPowerFlowReferenceType
    if load:
        key = ParamPowerFlowReferenceType.Pl0 if active else ParamPowerFlowReferenceType.Ql0
    else:
        key = ParamPowerFlowReferenceType.generator_p_pu if active else ParamPowerFlowReferenceType.generator_q_pu
    matches: dict[int, Var] = dict()
    child: Block
    for child in block.get_all_blocks():
        parameter: Var | None = child.api_obj_mapping.get(key, None)
        if parameter is not None:
            matches[parameter.uid] = parameter
        else:
            pass
    if len(matches) == 1:
        return next(iter(matches.values()))
    else:
        raise ValueError(f"Event target has no unique {key.name} parameter")


def _parameter_owner(block: Block, variable: Var) -> tuple[Block, Expr]:
    """Locate the declaration whose runtime value an event can change.

    :param block: Exact target model.
    :param variable: Resolved destination variable.
    :return: Owning block and initial expression.
    :raises ValueError: The variable is computed rather than changeable.
    """
    child: Block
    declarations: dict[Var, Expr]
    for child in block.get_all_blocks():
        for declarations in (child.event_dict, child.mode_dict, child.parameters):
            expression: Expr | None = declarations.get(variable, None)
            if expression is not None:
                return child, expression
            else:
                pass
    raise ValueError(f"Event destination '{variable.name}' is not a changeable parameter")


def _event_owner(parent: str | None, folders: dict[str, str | None],
                 dsl_ids: set[str], queues: set[str]) -> tuple[str | None, str | None]:
    """Distinguish local definitions from queues even through nested folders.

    :param parent: Exported event container reference.
    :param folders: Exact parent references for IntFolder and IntEvt objects.
    :param dsl_ids: Known common-model identities.
    :param queues: Exported IntEvt identities, including DSL-local containers.
    :return: Owning common model and nearest IntEvt, when identifiable.
    :raises ValueError: Exported folder containment contains a cycle.
    """
    visited: set[str] = set()
    queue: str | None = None
    current: str | None = parent
    while current not in (None, "", "*"):
        current = current.rsplit("\\", 1)[-1]
        if current in visited:
            raise ValueError("Cyclic DGS event folder ownership")
        elif current in dsl_ids:
            return current, queue
        else:
            visited.add(current)
            if current in queues and queue is None:
                queue = current
            else:
                pass
            current = folders.get(current, None)
    return None, queue


def construct_dgs_event(
        record: DgsEventDeclaration, device: DynamicDevice, grid: MultiCircuit,
        group: RmsEventsGroup, source: DgsEventScope | None = None,
        event_time: float | None = None,
        target_block: Block | None = None,
) -> list[RmsEvent | ResetOnRisingEdgeLogic]:
    """Build programmed RMS events or conditional assignments for one native event.

    :param record: Resolved native event definition and optional call overrides.
    :param device: Exact physical destination.
    :param grid: Destination network supplying the system power base.
    :param group: Group owning programmed events.
    :param source: Calling DSL instance, absent for a programmed event.
    :param event_time: Absolute execution time for a programmed event.
    :param target_block: Exact DSL target when the event addresses a controller.
    :return: Constructed declarations, also installed in the destination circuit/model.
    :raises ValueError: Unsupported native options or unresolved model parameters.
    """
    fields: dict[str, str] = record.fields
    if record.adapter != DgsEventAdapter.ValueChange or record.kind is None:
        raise ValueError("Event requires an unsupported construction adapter in this context")
    else:
        pass
    if _event_number(fields, "outserv", 0.0) != 0.0 or fields.get("OP", "C") in ("D", "I"):
        return list()
    else:
        pass
    profile_code: float = _event_number(fields, "opt_evt", 0.0)
    if profile_code not in (0.0, 1.0):
        raise ValueError("Unknown native event transition profile")
    else:
        profile: DgsEventProfile = DgsEventProfile(int(profile_code))
    block: Block = device.rms_model if target_block is None else target_block
    changes: list[tuple[Var, Expr, float | None]] = list()
    family: DgsEventKind = record.kind
    if family == DgsEventKind.Parameter:
        name: str | None = fields.get("variable", None)
        raw_value: str | None = fields.get("value", None)
        if name is None or raw_value is None:
            raise ValueError("EvtParam requires variable and value")
        else:
            parameter: Var = find_event_variable(block, name)
            value: Expr = record.numeric_expression("value")
            changes.append((parameter, value, None))
    elif family == DgsEventKind.SynchronousMachine:
        # PowerFactory's addmt is an additive torque on the machine base. The
        # native machine exposes this channel independently of governor power.
        if _event_number(fields, "outNgnum", 0.0) != 0.0 or _event_number(fields, "newS", 100.0) != 100.0:
            raise ValueError("EvtSym machine outages and rating changes are not implemented")
        else:
            parameter = find_event_variable(block, "DGS_additional_torque")
            increment: Expr = record.numeric_expression("addmt", 0.0)
            changes.append((parameter, parameter + increment, 0.0))
    else:
        is_load: bool = family == DgsEventKind.Load
        mode_code: float = _event_number(fields, "iopt_type" if is_load else "powerChange", 0.0)
        if mode_code not in (0.0, 1.0):
            raise ValueError("Only incremental and absolute power events are implemented")
        else:
            mode: DgsPowerChangeMode = DgsPowerChangeMode(int(mode_code))
        active: bool
        for active in (True, False):
            field: str = "dP" if active else "dQ"
            if is_load and mode == DgsPowerChangeMode.Absolute:
                field = "newP" if active else "newQ"
            else:
                pass
            raw: str | None = fields.get(field, None)
            if raw is None:
                pass
            else:
                parameter = _mapped_power(block, active, is_load)
                amount: Expr = record.numeric_expression(field)
                baseline: float = float(device.P if active else device.Q) / grid.Sbase
                if is_load:
                    value = parameter * (Const(1.0) + amount / Const(100.0)) if mode == DgsPowerChangeMode.Incremental else Const(baseline) * amount / Const(100.0)
                else:
                    value = parameter + amount / Const(grid.Sbase) if mode == DgsPowerChangeMode.Incremental else amount / Const(grid.Sbase)
                changes.append((parameter, value, baseline))
    if len(changes) == 0:
        raise ValueError("Event contains no supported value changes")
    else:
        pass

    # Resolve every destination before installing any part of a multi-P/Q event.
    owners: list[tuple[Block, Expr]] = list(_parameter_owner(block, change[0]) for change in changes)
    result: list[RmsEvent | ResetOnRisingEdgeLogic] = list()
    index: int
    for index, (parameter, value, baseline) in enumerate(changes):
        name = fields.get("loc_name", fields.get("name", record.kind.value))
        if source is None:
            initial: Expr = owners[index][1]
            if event_time is None or not math.isfinite(event_time) or event_time < 0.0:
                raise ValueError("Programmed event requires a finite nonnegative time")
            else:
                pass
            bindings: dict[int, float] = dict()
            if baseline is not None:
                bindings[parameter.uid] = baseline
            elif isinstance(initial, Const) and initial.value is not None:
                bindings[parameter.uid] = float(initial.value)
            else:
                pass
            target_value: float = float(value.eval_uid(bindings))
            duration: float = _event_number(fields, "t_ramp") if profile == DgsEventProfile.Ramp else 0.0
            if duration < 0.0 or not math.isfinite(target_value):
                raise ValueError("Invalid event value or ramp duration")
            else:
                event: RmsEvent = RmsEvent(device=device, parameter=parameter, time=event_time,
                    end_time=event_time + duration, value=target_value, group=group,
                    force_step_alignment=True, name=name,
                    transition_type=DynamicEventTransitionType.Ramp if duration > 0.0 else DynamicEventTransitionType.Step)
                result.append(event)
        else:
            guard: Expr | Comparison = record.expressions["enable"]
            trigger_value: Expr | Comparison = record.expressions["trigger"]
            condition: Expr | Comparison = trigger_value if isinstance(trigger_value, Comparison) else trigger_value > Const(0.0)
            delay_value: Expr = record.numeric_expression("dtime", 0.0)
            ramp_value: Expr = record.numeric_expression("t_ramp", 0.0) if profile == DgsEventProfile.Ramp else Const(0.0)
            logic: ResetOnRisingEdgeLogic = ResetOnRisingEdgeLogic(
                target_var_name=parameter.name, target_var_uid=parameter.uid,
                reset_expr=condition, value_expr=value, guard_expr=guard,
                delay_expr=delay_value, ramp_expr=ramp_value,
                accepted_boundary_only=True, name=name)
            if record.trigger_time is not None:
                logic.forced_event_time = record.trigger_time
                if isinstance(trigger_value, Comparison):
                    logic.reset_expr = trigger_value.lhs >= trigger_value.rhs
                else:
                    pass
            else:
                pass
            result.append(logic)
    # Commit construction only after the entire source event passed validation.
    declaration: RmsEvent | ResetOnRisingEdgeLogic
    owner: Block
    for index, declaration in enumerate(result):
        parameter = changes[index][0]
        owner = owners[index][0]
        if isinstance(declaration, RmsEvent):
            if parameter in owner.parameters:
                owner.event_dict[parameter] = owner.parameters.pop(parameter)
            else:
                pass
            grid.add_rms_event(declaration)
        else:
            initial = owners[index][1]
            owner.parameters.pop(parameter, None)
            owner.event_dict.pop(parameter, None)
            owner.mode_dict[parameter] = initial
            source.block.procedural_logic.append(declaration)
    return result


def _get_fault_shunt(grid: MultiCircuit, bus: Bus, fault_shunts: dict[str, Shunt]) -> Shunt:
    """Return the fault shunt of a bus, creating it on first use.

    The shunt starts with zero admittance, so the load flow and the RMS start
    are unchanged; short-circuit events later step its conductance and
    susceptance.

    :param grid: Destination network.
    :param bus: Faulted bus.
    :param fault_shunts: Fault shunts already created, by bus idtag.
    :return: The bus fault shunt with its polar constant-admittance RMS model.
    """
    shunt: Shunt | None = fault_shunts.get(bus.idtag, None)
    if shunt is None:
        shunt = Shunt(name=f"Short circuit at {bus.name}", G=0.0, B=0.0)
        grid.add_shunt(bus, shunt)
        template: RmsModelTemplate = get_shunt_template(vfactory=grid.var_factory,
                                                        name="DGS short-circuit fault shunt", phasor=False)
        assign_import_template(shunt, template)
        grid.add_rms_model(template)
        fault_shunts[bus.idtag] = shunt
    else:
        pass
    return shunt


def get_dgs_fault_admittance(grid: MultiCircuit, bus: Bus, fields: dict[str, str]) -> complex:
    """Admittance (system p.u.) that one EvtShc presents to the positive sequence.

    The zero- and negative-sequence networks are linear (passive branches, loads
    as impedances, converters as balanced voltage sources), so their connection
    at the faulted bus reduces to the shunt impedance get_fault_equivalent_impedance
    returns, using the driving-point impedances of the bus electrical island.

    :param grid: Network holding the sequence data.
    :param bus: Faulted bus.
    :param fields: Native EvtShc fields (i_shc, R_f and X_f in Ohm).
    :return: Fault admittance, zero for a clearing event.
    :raises ValueError: Unsupported selector or a bolted balanced fault.
    """
    shc_type: DgsShortCircuitType = DgsShortCircuitType(int(_event_number(fields, "i_shc", 0.0)))
    if shc_type == DgsShortCircuitType.Clear:
        return complex(0.0, 0.0)
    else:
        fault_types: dict[DgsShortCircuitType, FaultType] = {
            DgsShortCircuitType.ThreePhase: FaultType.LLL,
            DgsShortCircuitType.TwoPhase: FaultType.LL,
            DgsShortCircuitType.SinglePhaseToGround: FaultType.LG,
            DgsShortCircuitType.TwoPhaseToGround: FaultType.LLG,
        }
        fault_type: FaultType = fault_types[shc_type]
        zbase: float = float(bus.Vnom) ** 2 / float(grid.Sbase)
        zf: complex = complex(_event_number(fields, "R_f", 0.0), _event_number(fields, "X_f", 0.0)) / zbase

        # Locate the faulted bus inside its electrical island, after zero-impedance
        # links are merged (their zero-sequence admittance would be infinite).
        nc: NumericalCircuit = compile_numerical_circuit_at(grid, t_idx=None)
        islands: list[NumericalCircuit] = nc.split_into_islands()
        reduced_idx: int = int(nc.get_reduction_bus_mapping()[grid.buses.index(bus)])
        z0: complex | None = None
        z2: complex | None = None
        island: NumericalCircuit
        for island in islands:
            local: IntVec = np.flatnonzero(island.bus_data.original_idx == reduced_idx)
            if len(local) == 1:
                # Zero sequence: three-wire converters carry none, so nothing is held.
                z0 = get_driving_point_impedance(compute_zero_sequence_admittances(island).Ybus, int(local[0]),
                                                 np.zeros(island.nbus, dtype=bool))
                # Negative sequence: loads as impedances, converters as balanced sources.
                z2 = get_driving_point_impedance(compute_rms_negative_sequence_ybus(island), int(local[0]),
                                                 get_converter_ac_buses(island))
            else:
                pass
        if z0 is None or z2 is None:
            raise ValueError("Short-circuit bus belongs to no energised island")
        else:
            z_fault: complex = get_fault_equivalent_impedance(z0=z0, z2=z2, zf=zf, fault_type=fault_type)
            if abs(z_fault) == 0.0:
                raise ValueError("A bolted balanced fault has no finite shunt admittance; give R_f or X_f")
            else:
                return 1.0 / z_fault


def construct_dgs_short_circuit_event(record: DgsEventDeclaration, bus: Bus, grid: MultiCircuit,
                                      group: RmsEventsGroup, event_time: float,
                                      fault_shunts: dict[str, Shunt]) -> list[RmsEvent]:
    """Build the programmed steps of one EvtShc on the bus fault shunt.

    :param record: Resolved native EvtShc.
    :param bus: Faulted bus.
    :param grid: Destination network.
    :param group: Group owning the programmed events.
    :param event_time: Absolute execution time.
    :param fault_shunts: Fault shunts already created, by bus idtag.
    :return: Conductance and susceptance events, also installed in the circuit.
    :raises ValueError: Unsupported native options.
    """
    if _event_number(record.fields, "outserv", 0.0) != 0.0:
        return list()
    else:
        admittance: complex = get_dgs_fault_admittance(grid, bus, record.fields)
        shunt: Shunt = _get_fault_shunt(grid, bus, fault_shunts)
        name: str = record.fields.get("loc_name", record.kind.value)
        result: list[RmsEvent] = list()
        parameter_name: str
        value: float
        for parameter_name, value in (("g", admittance.real), ("b", admittance.imag)):
            parameter: Var = find_event_variable(shunt.rms_model, parameter_name)
            owner: Block = _parameter_owner(shunt.rms_model, parameter)[0]
            if parameter in owner.parameters:
                owner.event_dict[parameter] = owner.parameters.pop(parameter)
            else:
                pass
            event: RmsEvent = RmsEvent(device=shunt, parameter=parameter, time=event_time, end_time=event_time,
                                       value=float(value), group=group, force_step_alignment=True, name=name,
                                       transition_type=DynamicEventTransitionType.Step)
            grid.add_rms_event(event)
            result.append(event)
        return result


def import_dgs_events(dgs: DgsCircuit, grid: MultiCircuit,
                            scopes: list[DgsEventScope], logger: Logger) -> int:
    """Import both event representations while preserving ownership and identity.

    :param dgs: Source records, including local definitions and IntEvt folders.
    :param grid: Network whose final dynamic instances have been assigned.
    :param scopes: Exact activated DSL occurrences available for expression binding.
    :param logger: Import diagnostic destination.
    :return: Number of installed value changes.
    """
    devices: dict[str, DynamicDevice] = dict()
    candidate: object
    for candidate in grid.get_all_elements_dict()[0].values():
        if isinstance(candidate, DynamicDevice):
            devices[candidate.idtag] = candidate
        else:
            pass
    buses: dict[str, Bus] = dict((bus.idtag, bus) for bus in grid.buses)
    fault_shunts: dict[str, Shunt] = dict()
    device: DynamicDevice | None
    scope_by_id: dict[str, list[DgsEventScope]] = dict()
    dsl_by_id: dict[str, ElmDsl] = dict((element.ID, element) for element in dgs.elmdsls)
    definition_by_id: dict[str, BlkDef] = dict((element.ID, element) for element in dgs.blkdefs)
    dsl_ids: set[str] = set(dsl_by_id)
    scope: DgsEventScope
    for scope in scopes:
        if scope.definition_id is not None and scope.definition_id != dsl_by_id[scope.source_id].typ_id:
            pass
        else:
            occurrences: list[DgsEventScope] | None = scope_by_id.get(scope.source_id, None)
            if occurrences is None:
                scope_by_id[scope.source_id] = list((scope,))
            else:
                occurrences.append(scope)
    records_by_id: dict[str, DgsEventDeclaration] = dict()
    folders: dict[str, str | None] = dict((item.ID, item.fold_id) for item in dgs.intfolders)
    folders.update(dgs.event_folder_parents)
    local_owners: dict[str, str | None] = dict()
    queues_by_event: dict[str, str | None] = dict()
    record: DgsEventDeclaration
    for record in dgs.events:
        identity: str | None = record.fields.get("ID", None)
        if identity is None or identity in records_by_id:
            raise ValueError("Missing or duplicate DGS event FID")
        else:
            records_by_id[identity] = record
            local_owners[identity], queues_by_event[identity] = _event_owner(
                record.fields.get("fold_id", None), folders, dsl_ids, dgs.simulation_event_folders)

    group: RmsEventsGroup = RmsEventsGroup(name="DGS conditional events")
    scheduled_groups: dict[str, RmsEventsGroup] = dict()
    referenced: set[str] = set()
    created_relations: set[tuple[str, DgsEventKind, str, str]] = set()
    count: int = 0
    for scope in scopes:
        dsl: ElmDsl = dsl_by_id[scope.source_id]
        definition: BlkDef = definition_by_id[dsl.typ_id if scope.definition_id is None else scope.definition_id]
        if scope.declarations is None:
            # Direct API callers can enter before definition compilation. They
            # use the same cached normalizer and symbolic interpreter as FileOpen.
            parser: DgsExpressionParser = DgsExpressionParser(scope.variables)
            scope.declarations = list()
            normalized: DgsEventDeclaration
            for normalized in get_dgs_event_declarations(definition):
                if normalized.adapter in (DgsEventAdapter.ValueChange, DgsEventAdapter.Reference):
                    try:
                        interpreted: DgsEventDeclaration = parser.interpret_event(normalized)
                    except UnsupportedDgsExpression as error:
                        logger.add_warning("DGS event could not be interpreted", device=scope.source_id,
                                           value=f"{normalized.statement}: {error}")
                    else:
                        scope.declarations.append(interpreted)
                else:
                    pass
        else:
            pass
        declaration: DgsEventDeclaration
        for declaration in scope.declarations:
            try:
                record = resolve_dgs_event(declaration, dgs.events, local_owners, scope.source_id)
                if declaration.invocation == DgsEventInvocation.Reference:
                    referenced.add(record.fields["ID"])
                else:
                    pass
                target_name: str | None = record.fields.get("target", None)
                target_id: str | None = record.fields.get("p_target", None)
                if target_name == "this":
                    target_id = scope.source_id
                elif target_name is not None:
                    target_id = scope.slots.get(target_name, None)
                else:
                    pass
                if target_id is not None:
                    target_id = target_id.rsplit("\\", 1)[-1]
                else:
                    pass
                target_scope_list: list[DgsEventScope] = scope_by_id.get(target_id, list())
                target_scope: DgsEventScope | None = (
                    scope if target_name == "this" else
                    target_scope_list[0] if len(target_scope_list) == 1 else None)
                device = devices.get(target_id, None) if target_scope is None else target_scope.device
                if device is None:
                    raise ValueError("Event target is missing or ambiguous")
                else:
                    if record.kind is None or target_id is None:
                        raise ValueError("Event family or target is unresolved")
                    else:
                        created_relations.add((scope.source_id, record.kind,
                            record.fields.get("loc_name", record.fields.get("name", record.kind.value)), target_id))
                    count += len(construct_dgs_event(record, device, grid, group, scope,
                        target_block=None if target_scope is None else target_scope.block))
            except (ValueError, KeyError, TypeError, UnsupportedDgsExpression) as error:
                logger.add_warning("DGS event could not be constructed", device=scope.source_id,
                                   value=f"{declaration.statement}: {error}")
            else:
                pass

    # Only IntEvt members are scheduled. A same-named local definition is never
    # an independent scheduled execution. FIDs, not names, decide identity.
    for identity, record in records_by_id.items():
        parent: str | None = queues_by_event[identity]
        generated_by: str | None = record.fields.get("p_from", None)
        if generated_by is not None:
            generated_by = generated_by.rsplit("\\", 1)[-1]
        else:
            pass
        related_target: str = record.fields.get("p_target", "").rsplit("\\", 1)[-1]
        generated_relation: tuple[str, DgsEventKind, str, str] = (
            "" if generated_by is None else generated_by, record.kind,
            record.fields.get("loc_name", ""), related_target)
        if identity in referenced or local_owners[identity] is not None:
            pass
        elif parent not in dgs.simulation_event_folders:
            logger.add_warning("DGS event ownership is unresolved; event not scheduled", device=identity, value=parent)
        elif generated_relation in created_relations:
            logger.add_warning("DGS generated event retained as a definition, not scheduled again",
                               device=identity, value=generated_by)
        elif generated_by in dsl_ids:
            logger.add_warning("DGS event references an unresolved DSL origin; event not replayed",
                               device=identity, value=generated_by)
        else:
            try:
                if _event_number(record.fields, "outserv", 0.0) != 0.0:
                    pass
                else:
                    target_id = record.fields.get("p_target", None)
                    if target_id is not None:
                        target_id = target_id.rsplit("\\", 1)[-1]
                    else:
                        pass
                    target_scope_list = scope_by_id.get(target_id, list())
                    target_scope = target_scope_list[0] if len(target_scope_list) == 1 else None
                    device = devices.get(target_id, None) if target_scope is None else target_scope.device
                    scheduled_group: RmsEventsGroup | None = scheduled_groups.get(parent, None)
                    if scheduled_group is None:
                        scheduled_group = RmsEventsGroup(name=f"DGS simulation events {parent}")
                        scheduled_groups[parent] = scheduled_group
                    else:
                        pass
                    if record.kind == DgsEventKind.ShortCircuit:
                        # A short circuit targets a terminal, which is a bus, not a dynamic device.
                        fault_bus: Bus | None = buses.get(target_id, None)
                        if fault_bus is None:
                            raise ValueError("Short-circuit target is not a bus (line faults are not implemented)")
                        else:
                            count += len(construct_dgs_short_circuit_event(
                                resolve_dgs_event(record, dgs.events, local_owners, None), fault_bus, grid,
                                scheduled_group, _event_number(record.fields, "time"), fault_shunts))
                    elif device is None:
                        raise ValueError("Programmed event target is missing or ambiguous")
                    else:
                        resolved_record: DgsEventDeclaration = resolve_dgs_event(record, dgs.events, local_owners, None)
                        count += len(construct_dgs_event(resolved_record, device, grid, scheduled_group,
                            event_time=_event_number(record.fields, "time"),
                            target_block=None if target_scope is None else target_scope.block))
            except (ValueError, KeyError, TypeError) as error:
                logger.add_warning("DGS programmed event could not be constructed", device=identity, value=str(error))
            else:
                pass
    for scheduled_group in scheduled_groups.values():
        if any(event.group is scheduled_group for event in grid.rms_events):
            grid.add_rms_events_group(scheduled_group)
        else:
            pass
    return count
