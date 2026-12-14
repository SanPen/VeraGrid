# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Single normalization boundary for PowerFactory event rows and DSL calls."""
from __future__ import annotations

import ast
import math
import re
from enum import Enum, IntEnum
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Comparison, Const, Expr, Var


class DgsEventKind(Enum):
    """Identify recognized native event families independently of their origin."""

    Generator = "EvtGen"
    Load = "EvtLod"
    Outage = "EvtOutage"
    Parameter = "EvtParam"
    ShortCircuit = "EvtShc"
    SynchronousMachine = "EvtSym"
    Switch = "EvtSwitch"


class DgsShortCircuitType(Enum):
    """PowerFactory EvtShc ``i_shc`` selector."""

    ThreePhase = 0
    TwoPhase = 1
    SinglePhaseToGround = 2
    TwoPhaseToGround = 3
    Clear = 4


class DgsEventOrigin(Enum):
    """Identify the external syntax used to declare an event."""

    Table = "table"
    Dsl = "dsl"


class DgsEventInvocation(Enum):
    """Distinguish construction, local assignments and named definitions."""

    Table = "table"
    Create = "create"
    Local = "local"
    Reference = "reference"
    SlotAssignment = "slot_assignment"
    Invalid = "invalid"


class DgsEventAdapter(Enum):
    """Select a construction implementation after common normalization."""

    LocalAssignment = "local_assignment"
    Switch = "switch"
    ValueChange = "value_change"
    Reference = "reference"
    ShortCircuit = "short_circuit"
    Unsupported = "unsupported"


class DgsEventTemporalTrigger(Enum):
    """Retain recognized clock boundaries without reparsing them during construction."""

    NoClock = "no_clock"
    Greater = "greater"
    GreaterEqual = "greater_equal"
    OtherClock = "other_clock"


class DgsPowerChangeMode(IntEnum):
    """Identify incremental and absolute native power changes."""

    Incremental = 0
    Absolute = 1


class DgsEventProfile(IntEnum):
    """Identify native load-event transition profiles."""

    Step = 0
    Ramp = 1


class DgsEventDeclaration:
    """Preserve the exported event identity, ownership and attribute text."""

    __slots__ = ("kind", "fields", "origin", "invocation", "enable", "trigger", "statement", "expressions",
                 "temporal_trigger", "trigger_time", "field_types")

    def __init__(self, kind: DgsEventKind | None, fields: dict[str, str],
                 origin: DgsEventOrigin = DgsEventOrigin.Table,
                 invocation: DgsEventInvocation = DgsEventInvocation.Table,
                 enable: str = "1", trigger: str = "0", statement: str = "",
                 expressions: dict[str, Expr | Comparison] | None = None,
                 temporal_trigger: DgsEventTemporalTrigger | None = None,
                 trigger_time: float | None = None, field_types: dict[str, str] | None = None) -> None:
        """Retain source fields without substituting absent numeric values.

        :param kind: Native event family.
        :param fields: Attributes from a DGS row or a DSL configuration string.
        :param origin: External representation, retained only as provenance.
        :param invocation: Normalized invocation mode.
        :param enable: Caller-scope enabling expression.
        :param trigger: Caller-scope trigger expression.
        :param statement: Original source for diagnostics.
        :param expressions: Already interpreted symbolic expressions.
        :param temporal_trigger: Previously normalized clock form when rebinding.
        :param trigger_time: Previously normalized clock boundary.
        :param field_types: DGS type declarations for table fields, when available.
        :return: None.
        """
        self.kind: DgsEventKind | None = kind
        self.fields: dict[str, str] = dict(fields)
        self.field_types: dict[str, str] = dict() if field_types is None else dict(field_types)
        self.origin: DgsEventOrigin = origin
        self.invocation: DgsEventInvocation = invocation
        self.enable: str = enable
        self.trigger: str = trigger
        self.statement: str = statement
        self.expressions: dict[str, Expr | Comparison] = dict() if expressions is None else dict(expressions)
        self.temporal_trigger: DgsEventTemporalTrigger = DgsEventTemporalTrigger.NoClock
        self.trigger_time: float | None = trigger_time
        if temporal_trigger is not None:
            self.temporal_trigger = temporal_trigger
        else:
            temporal_match: re.Match[str] | None = re.fullmatch(
                r"time\(\)\s*(>=|>)\s*([+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)", trigger.strip())
            if temporal_match is not None:
                self.temporal_trigger = (DgsEventTemporalTrigger.GreaterEqual
                    if temporal_match.group(1) == ">=" else DgsEventTemporalTrigger.Greater)
                self.trigger_time = float(temporal_match.group(2))
            elif "time()" in trigger.replace(" ", ""):
                self.temporal_trigger = DgsEventTemporalTrigger.OtherClock
            else:
                pass

    @property
    def adapter(self) -> DgsEventAdapter:
        """Select the implementation from normalized semantics.

        :return: Required construction adapter.
        """
        if self.invocation == DgsEventInvocation.Invalid:
            return DgsEventAdapter.Unsupported
        elif self.invocation == DgsEventInvocation.Local:
            return DgsEventAdapter.LocalAssignment
        elif self.kind == DgsEventKind.ShortCircuit:
            return DgsEventAdapter.ShortCircuit
        elif self.kind == DgsEventKind.Outage:
            return DgsEventAdapter.Unsupported
        elif self.kind == DgsEventKind.Switch:
            return DgsEventAdapter.Switch
        elif self.kind is not None:
            return DgsEventAdapter.ValueChange
        else:
            return DgsEventAdapter.Reference

    def remap(self, mapping: dict[Expr | str, Expr]) -> DgsEventDeclaration:
        """Bind interpreted expressions to another exact model occurrence.

        :param mapping: Canonical-to-instance symbolic substitutions.
        :return: Independent declaration sharing no mutable expression mapping.
        """
        expressions: dict[str, Expr | Comparison] = dict()
        key: str
        expression: Expr | Comparison
        for key, expression in self.expressions.items():
            expressions[key] = expression.subs(mapping)
        return DgsEventDeclaration(self.kind, self.fields, self.origin, self.invocation,
                                   self.enable, self.trigger, self.statement, expressions,
                                   self.temporal_trigger, self.trigger_time, self.field_types)

    def numeric_expression(self, attribute: str, default: float | None = None) -> Expr:
        """Read an interpreted DSL value or convert a native numeric default.

        :param attribute: Native value field.
        :param default: Explicit fallback for an optional native field.
        :return: Numeric expression without invoking a DSL parser.
        :raises ValueError: The required value is absent, boolean or nonfinite.
        """
        expression: Expr | Comparison | None = self.expressions.get(attribute, None)
        if isinstance(expression, Comparison):
            raise ValueError(f"Event attribute '{attribute}' must be numeric")
        elif isinstance(expression, Expr):
            return expression
        else:
            raw: str | None = self.fields.get(attribute, None)
            if raw in (None, "", "*"):
                if default is None:
                    raise ValueError(f"Missing event attribute '{attribute}'")
                else:
                    numeric: float = default
            else:
                numeric = float(raw.replace(",", "."))
            if math.isfinite(numeric):
                return Const(numeric)
            else:
                raise ValueError(f"Nonfinite event attribute '{attribute}'")


class DgsEventSource:
    """Keep transient exact occurrence evidence until final templates are installed."""

    __slots__ = ("path", "definition_id", "block", "declarations", "symbols")

    def __init__(self, path: tuple[str, ...], definition_id: str, block: Block,
                 declarations: list[DgsEventDeclaration],
                 symbols: dict[str, Var]) -> None:
        """Identify a formula occurrence, including nested graphical macros.

        :param path: Root, owning ElmDsl and nested BlkRef FIDs.
        :param definition_id: Source BlkDef FID.
        :param block: Canonical block to translate into the activated instance.
        :param declarations: Interpreted pending declarations for this occurrence.
        :param symbols: Exact canonical source symbols needed for final rebinding.
        :return: None.
        """
        self.path: tuple[str, ...] = path
        self.definition_id: str = definition_id
        self.block: Block = block
        self.declarations: list[DgsEventDeclaration] = list(declarations)
        self.symbols: dict[str, Var] = dict(symbols)


def get_dgs_event_kind(name: str) -> DgsEventKind | None:
    """Resolve a native class name without treating arbitrary classes as events.

    :param name: Exact exported PowerFactory class name.
    :return: Supported family or None.
    """
    kind: DgsEventKind
    for kind in DgsEventKind:
        if name == kind.value:
            return kind
        else:
            pass
    return None


def parse_dgs_event_configuration(literal: str) -> dict[str, str] | None:
    """Read a quoted configuration without evaluating user expressions.

    :param literal: Quoted third argument of ``event``.
    :return: Unique nonempty assignments, or None for malformed text.
    """
    try:
        configuration: object = ast.literal_eval(literal)
    except (ValueError, SyntaxError):
        return None
    else:
        pass
    if not isinstance(configuration, str):
        return None
    else:
        pass
    matches: list[re.Match[str]] = list(re.finditer(
        r"(?:^|\s)([A-Za-z_][A-Za-z0-9_]*)=", configuration))
    if len(matches) == 0 or configuration[:matches[0].start()].strip() != "":
        return None
    else:
        pass
    fields: dict[str, str] = dict()
    index: int
    match: re.Match[str]
    for index, match in enumerate(matches):
        end: int = matches[index + 1].start() if index + 1 < len(matches) else len(configuration)
        key: str = match.group(1)
        value: str = configuration[match.end():end].strip()
        if key in fields or value == "":
            return None
        else:
            fields[key] = value
    return fields


def split_dgs_call_arguments(argument_text: str) -> list[str]:
    """Split arguments once while respecting quoted strings and nested expressions.

    :param argument_text: Text between the call's outer parentheses.
    :return: Ordered argument surfaces.
    :raises ValueError: Quotes or delimiters are malformed.
    """
    arguments: list[str] = list()
    token: list[str] = list()
    stack: list[str] = list()
    quote: str | None = None
    closing: dict[str, str] = dict(((")", "("), ("}", "{"), ("]", "[")))
    character: str
    for character in argument_text:
        if quote is not None:
            token.append(character)
            if character == quote:
                quote = None
            else:
                pass
        elif character in ("'", '"'):
            quote = character
            token.append(character)
        elif character in ("(", "{", "["):
            stack.append(character)
            token.append(character)
        elif character in closing:
            if len(stack) == 0 or stack[-1] != closing[character]:
                raise ValueError("Malformed delimiters in DGS call arguments")
            else:
                stack.pop()
                token.append(character)
        elif character == "," and len(stack) == 0:
            arguments.append("".join(token).strip())
            token = list()
        else:
            token.append(character)
    if quote is not None or len(stack) != 0:
        raise ValueError("Unterminated DGS call argument")
    else:
        arguments.append("".join(token).strip())
    return arguments


def read_dgs_event(statement: str) -> DgsEventDeclaration:
    """Normalize every DSL event family through the same syntax reader.

    :param statement: Complete normalized DSL event call.
    :return: Common declaration; malformed or unknown calls remain explicitly invalid.
    """
    invalid: DgsEventDeclaration = DgsEventDeclaration(None, dict(), DgsEventOrigin.Dsl,
        DgsEventInvocation.Invalid, statement=statement)
    if not statement.startswith("event(") or not statement.endswith(")"):
        return invalid
    else:
        pass
    try:
        arguments: list[str] = split_dgs_call_arguments(statement[statement.index("(") + 1:-1])
    except ValueError:
        return invalid
    else:
        pass
    if len(arguments) != 3:
        return invalid
    else:
        fields: dict[str, str] | None = parse_dgs_event_configuration(arguments[2])
    if fields is None or fields.get("name", None) is None:
        return invalid
    else:
        pass
    family_name: str | None = fields.get("create", None)
    family: DgsEventKind | None = None
    invocation: DgsEventInvocation
    if family_name is not None:
        family = get_dgs_event_kind(family_name)
        if family is None or fields.get("target", None) is None:
            return invalid
        else:
            invocation = DgsEventInvocation.Create
    elif fields["name"] == "this":
        if "value" not in fields or "variable" not in fields:
            return invalid
        else:
            family = DgsEventKind.Parameter
            invocation = DgsEventInvocation.Local
            fields["target"] = "this"
    elif all(key in fields for key in ("target", "variable", "value")):
        family = DgsEventKind.Parameter
        invocation = DgsEventInvocation.SlotAssignment
    else:
        invocation = DgsEventInvocation.Reference
    return DgsEventDeclaration(family, fields, DgsEventOrigin.Dsl, invocation,
                               arguments[0], arguments[1], statement)
