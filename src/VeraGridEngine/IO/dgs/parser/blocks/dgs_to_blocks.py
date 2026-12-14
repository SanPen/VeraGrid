# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsdslinterface import DgsDslInterface
from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices.branches.staswitch import StaSwitch
from VeraGridEngine.IO.dgs.devices.controls.blkdef import BlkDef
from VeraGridEngine.IO.dgs.devices.controls.blkdiv import BlkDiv
from VeraGridEngine.IO.dgs.devices.controls.blkfrom import BlkFrom
from VeraGridEngine.IO.dgs.devices.controls.blkgoto import BlkGoto
from VeraGridEngine.IO.dgs.devices.controls.blkmul import BlkMul
from VeraGridEngine.IO.dgs.devices.controls.blkref import BlkRef
from VeraGridEngine.IO.dgs.devices.controls.blksig import BlkSig
from VeraGridEngine.IO.dgs.devices.controls.blkslot import BlkSlot
from VeraGridEngine.IO.dgs.devices.controls.blksum import BlkSum
from VeraGridEngine.IO.dgs.devices.controls.blkswt import BlkSwt
from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl
from VeraGridEngine.IO.dgs.devices.internal.intmat import IntMat
from VeraGridEngine.IO.dgs.devices.injections.elmgenstat import ElmGenstat
from VeraGridEngine.IO.dgs.devices.substations.stacubic import StaCubic

from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import build_dynamic_connection_map

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import ast
import keyword
import math
import re
from enum import IntEnum
from typing import Dict, Iterable, List, Sequence, Set, Tuple

import VeraGridEngine.Utils.Symbolic.symbolic as symbolic
from VeraGridEngine.Devices.Dynamic.var_factory import Connection, VarFactory

from VeraGridEngine.IO.dgs.parser.blocks.dgs_cartesian_rotation import simplify_dgs_cartesian_rotations
from VeraGridEngine.IO.dgs.parser.graphical.dgs_graphical_interfaces import (
    DgsGraphicalConnectorKind, normalize_graph_signal_name, normalize_dgs_pointer_id,
    blk_sum_slot_mode, blk_sum_signal_specs, build_sum_runtime_input_index_by_connector,
    collect_graphical_operator_signal_specs, get_graphical_switch_signal_specs,
)
from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import (
    DgsConnectionIssue, DgsDynamicConnectionMap, DgsDynamicRelation, DgsDynamicVariable, DgsRelationKind, DgsVariableCategory, get_reference_alias_pairs,
)
from VeraGridEngine.IO.dgs.parser.bindings.dgs_variable_bindings import DgsVariableBinding, DgsVariableBindings
from VeraGridEngine.IO.dgs.parser.bindings.dgs_shared_instance_binding import (
    DgsSharedInstance, DgsSharedInstanceRole, build_dgs_shared_instances)
from VeraGridEngine.IO.dgs.devices.dgs_events import (
    DgsEventAdapter, DgsEventDeclaration, DgsEventSource, DgsEventTemporalTrigger,
    read_dgs_event, split_dgs_call_arguments,
)

from VeraGridEngine.IO.dgs.parser.events.dgs_discrete_event import (
    DgsDiscreteEventCommand,
    get_dgs_switch_command,
)

from VeraGridEngine.IO.dgs.parser.blocks.dgs_lookup_arrays import linear_lookup_expression
from VeraGridEngine.Templates.basic_block_runtime import (
    build_clipped_lookup_expression,
)
from VeraGridEngine.Templates.template_catalogue import (
    get_basic_block_catalog_descriptors,
)
from VeraGridEngine.Utils.procedural_logic import (
    AnalogFlipFlopLogic,
    ConditionalDiagnosticLogic,
    DelayedSwitchEventLogic,
    FixedSampleLogic,
    FlipFlopLogic,
    GradientLimiterLogic,
    MovingAverageLogic,
    ProceduralLogicBase,
    PickupDropoffLogic,
    ResetOnRisingEdgeLogic,
    SampledValueLogic,
    TimeDelayLogic,
    clone_procedural_logic_entries,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import (
    acos,
    atan,
    CmpOp,
    Comparison,
    Const,
    Expr,
    Func2,
    Var,
    abs,
    cos,
    exp,
    hard_sat,
    heaviside,
    log,
    safe_divide,
    sin,
    sqrt,
    tan,
)
from VeraGridEngine.enumerations import BlockScopeMode, DynamicSimulationMode


class DgsSlotSignalDirection(IntEnum):
    """Select one declared DGS slot-signal direction."""

    Input = 1
    Output = 2


def _safe_name(name: str) -> str:
    """

    :param name:
    :return:
    """
    cleaned: str = re.sub(r"[^0-9a-zA-Z_]", "_", name)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if cleaned == "":
        cleaned = "unnamed"
    if cleaned[0].isdigit():
        cleaned = f"v_{cleaned}"
    return cleaned


def _strip_dgs_inline_comment(statement: str) -> str:
    """Remove a DGS ``!`` comment only when it is outside quoted data.

    Diagnostic messages legitimately contain exclamation marks, so a plain
    string split would corrupt the literal before the safe diagnostic parser
    can validate it.

    :param statement: One unsplit DGS statement surface.
    :return: Statement prefix before the first unquoted comment marker.
    """
    in_single_quote: bool = False
    in_double_quote: bool = False
    character_index: int
    character: str
    for character_index, character in enumerate(statement):
        if character == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
        elif character == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
        elif character == '!' and not in_single_quote and not in_double_quote:
            return statement[:character_index]
        else:
            pass
    return statement


def _find_dgs_continuation_end(
        blob: str,
        semicolon_index: int,
) -> int | None:
    """Locate the end of one exported continuation after a semicolon.

    PowerFactory may insert one or more ``!`` comment fields between the
    expression and the final ``&`` marker. Comments end at their next
    semicolon, so only that exact bounded shape is accepted as continuation.

    :param blob: Raw exported equation field.
    :param semicolon_index: Index of the semicolon ending data or a comment.
    :return: Index after ``&`` when this is a continuation, otherwise ``None``.
    """
    probe_index: int = semicolon_index + 1
    while probe_index < len(blob):
        while probe_index < len(blob) and blob[probe_index].isspace():
            probe_index += 1
        if probe_index < len(blob) and blob[probe_index] == '&':
            return probe_index + 1
        elif probe_index < len(blob) and blob[probe_index] == '!':
            comment_end_index: int = blob.find(';', probe_index + 1)
            if comment_end_index < 0:
                return None
            else:
                probe_index = comment_end_index + 1
        else:
            return None
    return None


def _remove_dgs_line_continuations(blob: str) -> str:
    """Normalize exact PowerFactory equation-continuation surfaces.

    Comments bounded by their exported semicolon are discarded only while
    joining a continued equation. The semicolon remains an ordinary statement
    delimiter everywhere else. Quoted diagnostic and metadata text is data and
    therefore never rewritten.

    :param blob: Raw exported equation field.
    :return: Equation field with exact continuation surfaces replaced by spaces.
    """
    normalized: List[str] = list()
    in_single_quote: bool = False
    in_double_quote: bool = False
    character_index: int = 0
    while character_index < len(blob):
        character: str = blob[character_index]
        if character == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
            normalized.append(character)
            character_index += 1
        elif character == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
            normalized.append(character)
            character_index += 1
        elif character == '!' and not in_single_quote and not in_double_quote:
            comment_end_index: int = blob.find(';', character_index + 1)
            if comment_end_index < 0:
                character_index = len(blob)
            else:
                continuation_end_index: int | None = (
                    _find_dgs_continuation_end(
                        blob=blob,
                        semicolon_index=comment_end_index,
                    )
                )
                if continuation_end_index is None:
                    normalized.append(';')
                    character_index = comment_end_index + 1
                else:
                    normalized.append(' ')
                    character_index = continuation_end_index
        elif character == ';' and not in_single_quote and not in_double_quote:
            continuation_end_index = _find_dgs_continuation_end(
                blob=blob,
                semicolon_index=character_index,
            )
            if continuation_end_index is not None:
                normalized.append(' ')
                character_index = continuation_end_index
            else:
                normalized.append(character)
                character_index += 1
        else:
            normalized.append(character)
            character_index += 1
    return ''.join(normalized)


def _split_equation_statements(raw_equations: Iterable[str]) -> List[str]:
    """

    :param raw_equations:
    :return:
    """
    # A DSL ``!`` comment runs to the end of its line, and each exported
    # equation row is one line, so a semicolon inside an inline comment is
    # comment text. Whole-line comment rows keep their continuation handling.
    source_rows: List[str] = list()
    raw_row: str
    for raw_row in raw_equations:
        if raw_row.lstrip().startswith('!'):
            source_rows.append(raw_row)
        else:
            source_rows.append(_strip_dgs_inline_comment(raw_row))
    joined_rows: List[str] = list()
    row_index: int = 0
    while row_index < len(source_rows):
        source_row: str = source_rows[row_index]
        stripped_row: str = source_row.lstrip()
        if stripped_row.startswith('&'):
            if len(joined_rows) == 0:
                joined_rows.append(source_row)
            else:
                joined_rows[-1] = (
                    joined_rows[-1] + ';&' + stripped_row[1:]
                )
            row_index += 1
        elif stripped_row.startswith('!'):
            comment_rows: List[str] = list()
            comment_index: int = row_index
            while (
                    comment_index < len(source_rows)
                    and source_rows[comment_index].lstrip().startswith('!')
            ):
                comment_rows.append(source_rows[comment_index].lstrip())
                comment_index += 1
            follows_continuation: bool = bool(
                comment_index < len(source_rows)
                and source_rows[comment_index].lstrip().startswith('&')
            )
            if follows_continuation and len(joined_rows) > 0:
                joined_rows[-1] = (
                    joined_rows[-1]
                    + ';'
                    + ';'.join(comment_rows)
                    + ';&'
                    + source_rows[comment_index].lstrip()[1:]
                )
                row_index = comment_index + 1
            else:
                joined_rows.extend(comment_rows)
                row_index = comment_index
        else:
            joined_rows.append(source_row)
            row_index += 1

    statements: List[str] = list()
    blob: str
    ch: str
    stmt: str

    for blob in joined_rows:
        normalized_blob: str = _remove_dgs_line_continuations(blob=blob)
        token: List[str] = list()
        in_single_quote: bool = False
        in_double_quote: bool = False

        for ch in normalized_blob:
            if ch == "'" and not in_double_quote:
                in_single_quote = not in_single_quote
                token.append(ch)
            elif ch == '"' and not in_single_quote:
                in_double_quote = not in_double_quote
                token.append(ch)
            elif ch == ';' and not in_single_quote and not in_double_quote:
                stmt = _strip_dgs_inline_comment(
                    ''.join(token)
                ).strip().strip('"')
                if stmt != "" and not stmt.startswith('!'):
                    statements.append(stmt)
                token = list()
            else:
                token.append(ch)

        stmt = _strip_dgs_inline_comment(
            ''.join(token)
        ).strip().strip('"')
        if stmt != "" and not stmt.startswith('!'):
            statements.append(stmt)

    return statements


def classify_dgs_statement(statement: str) -> tuple[str, str | None]:
    """
    Classify a single DGS equation statement.

    :param statement: One normalized statement.
    :return: Pair ``(kind, lhs_name_or_none)``.
    """
    stmt = statement.strip()

    if stmt == "" or stmt.startswith('!'):
        return 'ignored', None

    if (stmt.startswith("'") and stmt.endswith("'")) or (stmt.startswith('"') and stmt.endswith('"')):
        return 'ignored', None

    if stmt.startswith('vardef('):
        return 'ignored', None

    unit_metadata_match: re.Match[str] | None = re.match(
        r"^\[(?P<lhs>[A-Za-z_][A-Za-z0-9_]*)]\s*=\s*(?P<unit>.+)$",
        stmt,
    )
    if unit_metadata_match is not None:
        return 'unit_metadata', unit_metadata_match.group('lhs')
    else:
        pass

    parameter_limit_match: re.Match[str] | None = re.match(
        r'^limfix\((?P<lhs>[^)]+)\)\s*=\s*(?P<interval>.+)$',
        stmt,
    )
    if parameter_limit_match is not None:
        return 'parameter_limit', parameter_limit_match.group('lhs').strip()
    else:
        pass

    runtime_limit_match: re.Match[str] | None = re.match(
        r'^limits\((?P<lhs>[^)]+)\)\s*=\s*(?P<interval>.+)$',
        stmt,
    )
    if runtime_limit_match is not None:
        return 'runtime_limit', runtime_limit_match.group('lhs').strip()
    else:
        pass

    init_match = re.match(r'^(?P<kind>inc0?|inc)\((?P<lhs>[^)]+)\)\s*=\s*(?P<rhs>.+)$', stmt)
    if init_match is not None:
        return init_match.group('kind').strip(), init_match.group('lhs').strip()

    diff_match = re.match(r'^(?P<lhs>.+?)\.\s*=\s*(?P<rhs>.+)$', stmt)
    if diff_match is not None:
        return 'state', diff_match.group('lhs').strip()

    if re.match(r'^reset\s*\(.+\)\s*$', stmt) is not None:
        return 'procedural', None

    if re.match(r'^(output|outfix)\s*\(.+\)\s*$', stmt) is not None:
        return 'diagnostic', None
    else:
        pass

    if re.match(r'^event\s*\(.+\)\s*$', stmt) is not None:
        return 'discrete_event', None
    else:
        pass

    alg_match = re.match(r'^(?P<lhs>[^=]+?)\s*=\s*(?P<rhs>.+)$', stmt)
    if alg_match is not None:
        return 'algebraic', alg_match.group('lhs').strip()

    return 'unsupported', None


def _split_dgs_call_arguments(argument_text: str) -> List[str]:
    """Adapt common call tokenization to the symbolic parser diagnostic contract.

    :param argument_text: Text between the outer call parentheses.
    :return: Ordered arguments from the shared tokenizer.
    :raises UnsupportedDgsExpression: The source has malformed delimiters.
    """
    try:
        arguments: List[str] = split_dgs_call_arguments(argument_text)
    except ValueError as error:
        raise UnsupportedDgsExpression(str(error)) from error
    else:
        return arguments


def _parse_dgs_quoted_literal(literal_text: str) -> str:
    """Decode a plain DGS quoted literal without evaluating source text.

    PowerFactory documents diagnostic message strings with single-quote
    delimiters. The observed bracket-unit surface uses the same representation.
    Ambiguous embedded delimiters fail closed.

    :param literal_text: Candidate quoted source literal.
    :return: Exact text inside the matching delimiters.
    """
    text: str = literal_text.strip()
    if len(text) < 2 or text[0] != "'" or text[-1] != "'":
        raise UnsupportedDgsExpression(
            "DGS text must be a single-quoted literal"
        )
    else:
        message: str = text[1:-1]
    if "'" in message:
        raise UnsupportedDgsExpression(
            "Embedded diagnostic quote syntax is unsupported"
        )
    else:
        return message


def _parse_dgs_unit_metadata(
        statement: str,
        symbol_table: Dict[str, Var],
) -> Tuple[str, str]:
    """Parse one exact bracket-form DGS variable-unit declaration.

    :param statement: Normalized metadata statement.
    :param symbol_table: Symbols declared by the owning block definition.
    :return: Exact source symbol and unit text.
    """
    match: re.Match[str] | None = re.match(
        r"^\[(?P<lhs>[A-Za-z_][A-Za-z0-9_]*)]\s*=\s*(?P<unit>.+)$",
        statement.strip(),
    )
    if match is None:
        raise UnsupportedDgsExpression("Malformed DGS unit metadata")
    else:
        symbol_name: str = match.group('lhs')
    if symbol_name not in symbol_table:
        raise UnsupportedDgsExpression(
            f"Unknown unit-metadata symbol '{symbol_name}'"
        )
    else:
        unit_text: str = _parse_dgs_quoted_literal(match.group('unit'))
    return symbol_name, unit_text


def _build_statement_report_entry(index: int,
                                  statement: str,
                                  kind: str,
                                  lhs: str | None,
                                  status: str,
                                  detail: str) -> DgsStatementReportEntry:
    """
    Build one DGS statement report entry.

    :param index: 1-based statement index.
    :param statement: Normalized source statement.
    :param kind: Statement kind.
    :param lhs: Left-hand side symbol when available.
    :param status: Statement status.
    :param detail: Additional detail.
    :returns: Statement report entry.
    """
    return DgsStatementReportEntry(index, statement, kind, lhs, status, detail)


def _extract_rhs_text_for_support_report(kind: str, statement: str) -> str | None:
    """
    Extract the right-hand side text for one supported statement shape.

    :param kind: Statement kind.
    :param statement: Normalized source statement.
    :returns: Right-hand side text when the shape is supported.
    """
    rhs_text: str | None = None

    if kind in {'inc', 'inc0'}:
        match = re.match(r'^(?P<kind>inc0?|inc)\((?P<lhs>[^)]+)\)\s*=\s*(?P<rhs>.+)$', statement)
        if match is not None:
            rhs_text = match.group('rhs').strip()
        else:
            pass
    elif kind == 'state':
        match = re.match(r'^(?P<lhs>.+?)\.\s*=\s*(?P<rhs>.+)$', statement)
        if match is not None:
            rhs_text = match.group('rhs').strip()
        else:
            pass
    elif kind == 'algebraic':
        match = re.match(r'^(?P<lhs>[^=]+?)\s*=\s*(?P<rhs>.+)$', statement)
        if match is not None:
            rhs_text = match.group('rhs').strip()
        else:
            pass
    else:
        pass

    return rhs_text


def _ensure_support_report_lhs_symbol(lhs: str | None,
                                      blkdef: BlkDef,
                                      symbol_table: Dict[str, Var],
                                      parser: "DgsExpressionParser") -> None:
    """
    Ensure the left-hand side symbol exists in the parser symbol table.

    :param lhs: Left-hand side symbol when available.
    :param blkdef: Source block definition.
    :param symbol_table: Parser symbol table.
    :param parser: DGS expression parser.
    :returns: None.
    """
    if lhs is not None and lhs not in symbol_table:
        parser.register_symbol(
            original_name=lhs,
            variable=Var(name=f"{blkdef.loc_name}__{lhs}"),
        )
    else:
        pass


def _build_procedural_support_report_entry(index: int,
                                           statement: str,
                                           kind: str,
                                           lhs: str | None,
                                           parser: "DgsExpressionParser") -> DgsStatementReportEntry:
    """
    Build the report entry for one procedural statement.

    :param index: 1-based statement index.
    :param statement: Normalized source statement.
    :param kind: Statement kind.
    :param lhs: Left-hand side symbol when available.
    :param parser: DGS expression parser.
    :returns: Statement report entry.
    """
    try:
        parser.parse_procedural_statement(statement)
    except UnsupportedDgsExpression as exc:
        return _build_statement_report_entry(index, statement, kind, lhs, 'unsupported', str(exc))

    return _build_statement_report_entry(index, statement, kind, lhs, 'supported', 'parsed successfully')


def _build_diagnostic_support_report_entry(
        index: int,
        statement: str,
        kind: str,
        lhs: str | None,
        parser: "DgsExpressionParser",
) -> DgsStatementReportEntry:
    """Build the report entry for one conditional diagnostic declaration.

    :param index: 1-based statement index.
    :param statement: Normalized source statement.
    :param kind: Statement classification.
    :param lhs: Always ``None`` for a diagnostic declaration.
    :param parser: DGS expression parser owning the block symbols.
    :return: Statement support report entry.
    """
    try:
        parser.parse_diagnostic_statement(statement)
    except UnsupportedDgsExpression as exc:
        return _build_statement_report_entry(
            index,
            statement,
            kind,
            lhs,
            'unsupported',
            str(exc),
        )
    else:
        return _build_statement_report_entry(
            index,
            statement,
            kind,
            lhs,
            'supported',
            'preserved as a declarative conditional diagnostic',
        )


def _build_nonprocedural_support_report_entry(index: int,
                                              statement: str,
                                              kind: str,
                                              lhs: str | None,
                                              blkdef: BlkDef,
                                              symbol_table: Dict[str, Var],
                                              parser: "DgsExpressionParser",
                                              init_seen: Set[str]) -> DgsStatementReportEntry:
    """
    Build the report entry for one non-procedural statement.

    :param index: 1-based statement index.
    :param statement: Normalized source statement.
    :param kind: Statement kind.
    :param lhs: Left-hand side symbol when available.
    :param blkdef: Source block definition.
    :param symbol_table: Parser symbol table.
    :param parser: DGS expression parser.
    :param init_seen: Initialization surfaces already assigned by ``inc0`` or ``inc``.
    :returns: Statement report entry.
    """
    if kind in {'parameter_limit', 'runtime_limit'}:
        try:
            _validate_dgs_variable_limit(statement=statement, parser=parser)
        except UnsupportedDgsExpression as exc:
            return _build_statement_report_entry(
                index, statement, kind, lhs, 'unsupported', str(exc)
            )
        else:
            return _build_statement_report_entry(
                index, statement, kind, lhs, 'supported',
                'validated as a variable-domain constraint or runtime diagnostic',
            )
    else:
        pass

    rhs_text: str | None = _extract_rhs_text_for_support_report(kind, statement)

    if rhs_text is None:
        if kind in {'inc', 'inc0', 'state', 'algebraic'}:
            return _build_statement_report_entry(index, statement, kind, lhs, 'unsupported', 'could not isolate RHS')
        else:
            return _build_statement_report_entry(index, statement, kind, lhs, 'unsupported', 'statement shape unsupported')

    _ensure_support_report_lhs_symbol(lhs, blkdef, symbol_table, parser)

    try:
        parser.parse(rhs_text)
    except UnsupportedDgsExpression as exc:
        return _build_statement_report_entry(index, statement, kind, lhs, 'unsupported', str(exc))

    if kind == 'inc0' and lhs is not None and lhs in init_seen:
        return _build_statement_report_entry(index, statement, kind, lhs, 'ignored', 'inc0 skipped because init already exists')
    else:
        pass

    if kind in {'inc', 'inc0'} and lhs is not None:
        init_seen.add(lhs)
    else:
        pass

    return _build_statement_report_entry(index, statement, kind, lhs, 'supported', 'parsed successfully')


def build_blkdef_statement_support_report(blkdef: BlkDef) -> List[DgsStatementReportEntry]:
    """
    Build a line-by-line support report for one DGS block definition.

    :param blkdef: Block definition to inspect.
    :return: Ordered support report entries.
    """
    shared_signals: Dict[str, Var] = dict()
    symbol_table, _state_vars, _state_var_map, _diff_var_map, _param_var_map = _build_symbol_table(blkdef, shared_signals)
    _predeclare_statement_lhs_symbols(blkdef, symbol_table)
    parser = DgsExpressionParser(
        symbol_table, block_name=blkdef.loc_name,
        declared_state_uids={variable.uid for variable in _state_vars},
        boundary_parameter_uids={variable.uid for variable in _param_var_map.values()},
        is_macro=blkdef.isMacro == 1)

    report: List[DgsStatementReportEntry] = list()
    init_seen: Set[str] = set()
    events: List[DgsEventDeclaration] = get_dgs_event_declarations(blkdef)
    event_cursor: int = 0

    for idx, stmt in enumerate(_split_equation_statements(blkdef.equations_raw), start=1):
        kind, lhs = classify_dgs_statement(stmt)
        entry: DgsStatementReportEntry

        if kind == 'ignored':
            entry = _build_statement_report_entry(idx, stmt, kind, lhs, 'ignored', 'ignored by parser policy')
        elif kind == 'procedural':
            entry = _build_procedural_support_report_entry(idx, stmt, kind, lhs, parser)
        elif kind == 'diagnostic':
            entry = _build_diagnostic_support_report_entry(
                idx,
                stmt,
                kind,
                lhs,
                parser,
            )
        elif kind == 'discrete_event':
            try:
                parser.interpret_event(events[event_cursor])
            except UnsupportedDgsExpression as error:
                entry = _build_statement_report_entry(idx, stmt, kind, lhs, 'unsupported', str(error))
            else:
                entry = _build_statement_report_entry(idx, stmt, kind, lhs, 'supported', 'normalized event declaration')
            event_cursor += 1
        elif kind == 'unit_metadata':
            try:
                _parse_dgs_unit_metadata(stmt, symbol_table)
            except UnsupportedDgsExpression as exc:
                entry = _build_statement_report_entry(
                    idx,
                    stmt,
                    kind,
                    lhs,
                    'unsupported',
                    str(exc),
                )
            else:
                entry = _build_statement_report_entry(
                    idx,
                    stmt,
                    kind,
                    lhs,
                    'supported',
                    'preserved as exact variable-unit metadata',
                )
        else:
            entry = _build_nonprocedural_support_report_entry(idx, stmt, kind, lhs, blkdef, symbol_table, parser, init_seen)

        report.append(entry)

    return report

def _comparison_to_expr(obj: Expr | Comparison) -> Expr:
    if isinstance(obj, Comparison):
        return obj.to_expression()
    return obj


def _dgs_logical_negation(operand: Expr | Comparison) -> Expr:
    """Negate one DSL operand as PowerFactory does: ``.not.z`` is ``z <= 0.5`` (User Manual 30.4.8.1).

    :param operand: Parsed operand, numeric or comparison.
    :return: Zero-or-one symbolic expression.
    """
    return Comparison(lhs=_comparison_to_expr(operand), op=CmpOp.LE, rhs=Const(0.5)).to_expression()


def _require_dgs_numeric_expression(
        obj: Expr | Comparison,
        context: str,
) -> Expr:
    """Return a numeric expression or reject a misplaced comparison.

    :param obj: Parsed DGS expression candidate.
    :param context: Helper name used in the fail-closed diagnostic.
    :return: Numeric symbolic expression.
    """
    if isinstance(obj, Comparison):
        raise UnsupportedDgsExpression(
            f"DGS helper '{context}' received a comparison in a numeric position"
        )
    else:
        return obj


def _split_dgs_parameter_limit_bounds(interval_body: str) -> Tuple[str, str]:
    """Split a ``limfix`` interval at its single top-level comma.

    :param interval_body: Interval text without its outer delimiters.
    :return: Stripped lower-bound and upper-bound expressions.
    """
    delimiter_stack: List[str] = list()
    separator_index: int | None = None
    character_index: int
    character: str
    for character_index, character in enumerate(interval_body):
        if character in {'(', '['}:
            delimiter_stack.append(character)
        elif character in {')', ']'}:
            if character == ')':
                expected_opening: str = '('
            else:
                expected_opening = '['
            if (
                    len(delimiter_stack) == 0
                    or delimiter_stack[-1] != expected_opening
            ):
                raise UnsupportedDgsExpression(
                    "Malformed nested delimiters in a limfix bound"
                )
            else:
                delimiter_stack.pop()
        elif character == ',' and len(delimiter_stack) == 0:
            if separator_index is None:
                separator_index = character_index
            else:
                raise UnsupportedDgsExpression(
                    "A limfix interval must contain one top-level comma"
                )
        else:
            pass

    if len(delimiter_stack) > 0:
        raise UnsupportedDgsExpression(
            "Malformed nested delimiters in a limfix bound"
        )
    elif separator_index is None:
        raise UnsupportedDgsExpression(
            "A limfix interval must contain one top-level comma"
        )
    else:
        pass

    lower_bound_text: str = interval_body[:separator_index].strip()
    upper_bound_text: str = interval_body[separator_index + 1:].strip()
    return lower_bound_text, upper_bound_text


def _validate_dgs_variable_limit(
        statement: str,
        parser: "DgsExpressionParser",
) -> List[Comparison]:
    """Build exact inequalities for one PowerFactory interval declaration.

    :param statement: Normalized DGS statement.
    :param parser: Expression parser owning the exact block symbol table.
    :return: Lower and upper inequalities declared by the interval.
    """
    limit_match: re.Match[str] | None = re.match(
        r'^(?P<helper>limfix|limits)\((?P<target>[^)]+)\)\s*=\s*(?P<interval>.+)$',
        statement.strip(),
    )
    if limit_match is None:
        raise UnsupportedDgsExpression("Malformed DGS interval declaration")
    else:
        pass

    target_name: str = limit_match.group('target').strip()
    helper_name: str = limit_match.group('helper')
    interval_text: str = limit_match.group('interval').strip()
    target_is_known: bool = target_name in parser.symbol_table
    interval_delimiters_are_valid: bool = bool(
        len(interval_text) >= 3
        and interval_text[0] in {'(', '['}
        and interval_text[-1] in {')', ']'}
    )
    if not target_is_known:
        raise UnsupportedDgsExpression(
            f"Unknown {helper_name} target '{target_name}'"
        )
    elif not interval_delimiters_are_valid:
        raise UnsupportedDgsExpression(
            f"Malformed {helper_name} interval delimiters"
        )
    else:
        pass

    interval_body: str = interval_text[1:-1]
    lower_bound_text: str
    upper_bound_text: str
    lower_bound_text, upper_bound_text = _split_dgs_parameter_limit_bounds(
        interval_body=interval_body,
    )
    bound_texts: List[str] = [lower_bound_text, upper_bound_text]
    if bound_texts[0] == "" and bound_texts[1] == "":
        raise UnsupportedDgsExpression(
            "A limfix interval must declare at least one bound"
        )
    else:
        pass

    bound_expressions: List[Expr | None] = [None, None]
    bound_index: int
    for bound_index in range(2):
        bound_text: str = bound_texts[bound_index]
        if bound_text == "":
            pass
        else:
            parsed_bound: Expr | Comparison = parser.parse(bound_text)
            if isinstance(parsed_bound, Comparison):
                raise UnsupportedDgsExpression(
                    "A limfix bound must be a scalar expression"
                )
            else:
                bound_expressions[bound_index] = parsed_bound

    # Empty endpoints denote real infinity and therefore produce no artificial
    # finite inequality. Brackets preserve inclusive PowerFactory endpoints.
    constraints: List[Comparison] = list()
    target_var: Var = parser.symbol_table[target_name]
    lower_bound: Expr | None = bound_expressions[0]
    upper_bound: Expr | None = bound_expressions[1]
    if lower_bound is None:
        pass
    elif interval_text[0] == '[':
        constraints.append(target_var >= lower_bound)
    else:
        constraints.append(target_var > lower_bound)

    if upper_bound is None:
        pass
    elif interval_text[-1] == ']':
        constraints.append(target_var <= upper_bound)
    else:
        constraints.append(target_var < upper_bound)

    return constraints

class ElmCompInstanceEntry:
    """
    One direct instance declared inside an ElmComp through pblk/pelm.

    :param slot_id: Slot identifier.
    :param slot_name: Slot display name.
    :param element_id: Instantiated element identifier.
    :param element_name: Instantiated element display name.
    :param element_kind: Element kind, for example ElmDsl or ElmComp.
    :param element_outserv: Exact dynamic-instance service flag when available.
    :param type_id: Underlying BlkDef identifier if available.
    :param type_name: Underlying BlkDef display name if available.
    :param parameter_values: Instance parameter values keyed by declared name.
    :param slot_index: Ordinal index of the paired pblk/pelm relation.
    :param slot_element: Raw BlkSlot compatible-element reference.
    :param slot_filter: Raw BlkSlot model filter text.
    :param slot_outputs: Signals produced by the typed source slot.
    :param slot_inputs: Signals consumed by the typed source slot.
    :param slot_reference_is_resolved: Whether pblk resolves to a BlkSlot.
    :param element_reference_is_resolved: Whether pelm resolves to a DGS object.
    :param lookup_tables: Instance ``array_``/``oarray_`` characteristics keyed
        by declared parameter name.
    """

    __slots__ = (
        "slot_id",
        "slot_name",
        "element_id",
        "element_name",
        "element_kind",
        "element_outserv",
        "type_id",
        "type_name",
        "definition",
        "parameter_values",
        "slot_index",
        "slot_element",
        "slot_filter",
        "slot_outputs",
        "slot_inputs",
        "connected_outputs",
        "connected_inputs",
        "slot_reference_is_resolved",
        "element_reference_is_resolved",
        "lookup_tables",
        "ignored_parameter_names",
        "parameter_problems",
    )

    def __init__(
        self,
        slot_id: str | None,
        slot_name: str | None,
        element_id: str | None,
        element_name: str | None,
        element_kind: str | None,
        element_outserv: int | None,
        type_id: str | None,
        type_name: str | None,
        parameter_values: Dict[str, float | int | bool | str | complex | None] | None = None,
        slot_index: int | None = None,
        slot_element: str | None = None,
        slot_filter: str | None = None,
        slot_outputs: List[str] | None = None,
        slot_inputs: List[str] | None = None,
        connected_outputs: List[str] | None = None,
        connected_inputs: List[str] | None = None,
        slot_reference_is_resolved: bool = False,
        element_reference_is_resolved: bool = False,
        lookup_tables: Dict[str, DgsLookupTable] | None = None,
        definition: BlkDef | None = None,
        ignored_parameter_names: Tuple[str, ...] = tuple(),
        parameter_problems: Tuple[str, ...] = tuple(),
    ) -> None:
        """Store one exact composite slot relation.

        :param slot_id: Slot identifier.
        :param slot_name: Slot display name.
        :param element_id: Instantiated element identifier.
        :param element_name: Instantiated element display name.
        :param element_kind: Instantiated DGS class.
        :param element_outserv: Dynamic-instance service flag when available.
        :param type_id: Dynamic BlkDef identifier, when applicable.
        :param type_name: Dynamic BlkDef display name, when applicable.
        :param definition: Exact associated BlkDef used when the slot omits its interface.
        :param parameter_values: Instance parameter values.
        :param slot_index: Ordinal pblk/pelm index.
        :param slot_element: Raw BlkSlot compatible-element reference.
        :param slot_filter: Raw BlkSlot model filter text.
        :param slot_outputs: Signals produced by the declared slot contract.
        :param slot_inputs: Signals consumed by the declared slot contract.
        :param slot_reference_is_resolved: Whether pblk resolves to a BlkSlot.
        :param element_reference_is_resolved: Whether pelm resolves to a DGS object.
        :param lookup_tables: Instance lookup characteristics by parameter name.
        :param ignored_parameter_names: Instance parameter names its definition does not declare (PowerFactory
            ignores them too).
        :param parameter_problems: Reasons why the instance values cannot be bound; consumers fail closed.
        :return: None.
        """
        self.slot_id: str | None = slot_id
        self.slot_name: str | None = slot_name
        self.element_id: str | None = element_id
        self.element_name: str | None = element_name
        self.element_kind: str | None = element_kind
        self.element_outserv: int | None = element_outserv
        self.type_id: str | None = type_id
        self.type_name: str | None = type_name
        self.definition: BlkDef | None = definition
        if parameter_values is None:
            self.parameter_values: Dict[
                str,
                float | int | bool | str | complex | None,
            ] = dict()
        else:
            self.parameter_values = dict(parameter_values)
        if lookup_tables is None:
            self.lookup_tables: Dict[str, DgsLookupTable] = dict()
        else:
            self.lookup_tables = dict(lookup_tables)
        self.slot_index: int | None = slot_index
        self.slot_element: str | None = slot_element
        self.slot_filter: str | None = slot_filter
        if slot_outputs is None:
            self.slot_outputs: List[str] = list()
        else:
            self.slot_outputs = slot_outputs
        if slot_inputs is None:
            self.slot_inputs: List[str] = list()
        else:
            self.slot_inputs = slot_inputs
        if connected_outputs is None:
            self.connected_outputs: List[str] = list()
        else:
            self.connected_outputs = connected_outputs
        if connected_inputs is None:
            self.connected_inputs: List[str] = list()
        else:
            self.connected_inputs = connected_inputs
        self.slot_reference_is_resolved: bool = slot_reference_is_resolved
        self.element_reference_is_resolved: bool = (
            element_reference_is_resolved
        )
        self.ignored_parameter_names: Tuple[str, ...] = ignored_parameter_names
        self.parameter_problems: Tuple[str, ...] = parameter_problems

    def require_parameter_values(self) -> Dict[str, float | int | bool | str | complex | None]:
        """Instance values bound by name, or a fail-closed error naming the instance.

        :return: Values keyed by declared parameter name.
        """
        if len(self.parameter_problems) > 0:
            raise ValueError(f"{self.element_kind} {self.element_name} ({self.element_id}) of {self.type_name}: "
                             + "; ".join(self.parameter_problems))
        else:
            return self.parameter_values

    def accepts_element_kind(self, element_kind: str) -> bool:
        """Return whether this slot contract accepts one exact DGS class.

        PowerFactory slot filters may contain wildcard class names such as
        ``ElmVsc*``. All consumers share this one parser-owned interpretation.

        :param element_kind: Exact referenced DGS element class.
        :return: ``True`` when the declared slot patterns accept the class.
        """
        element_kind_patterns: List[str] = (
            _extract_slot_contract_element_kinds(entry=self)
        )
        return _slot_contract_accepts_element_kind(
            element_kind_patterns=element_kind_patterns,
            element_kind=element_kind,
        )

    def get_slot_signal_components(
            self,
            direction: DgsSlotSignalDirection,
    ) -> List[str]:
        """Normalize one ordered DGS slot-signal declaration.

        :param direction: Exact declared input or output side to normalize.
        :return: Ordered non-empty component names.
        """
        components: List[str] = list()
        signal_groups: List[List[str]] = self.get_slot_signal_groups(
            direction=direction,
        )
        signal_group: List[str]
        signal_component: str
        for signal_group in signal_groups:
            for signal_component in signal_group:
                components.append(signal_component)
            else:
                pass
        else:
            pass
        return components

    def get_slot_signal_groups(
            self,
            direction: DgsSlotSignalDirection,
    ) -> List[List[str]]:
        """Normalize ordered DGS connector groups without losing vector width.

        Commas delimit graphical connector ordinals, while semicolons delimit
        the scalar components carried by one vector connector. Retaining both
        levels is required to translate ``BlkSig`` ordinals without confusing
        a vector group with several independent graphical pins. When this side
        of the slot is undeclared, the exact associated BlkDef supplies its
        scalar port order; the original slot fields remain unchanged.

        :param direction: Exact declared input or output side to normalize.
        :return: Ordered connector groups containing ordered scalar names.
        """
        if direction == DgsSlotSignalDirection.Input:
            raw_signals: List[str] = self.slot_inputs
        else:
            if direction == DgsSlotSignalDirection.Output:
                raw_signals = self.slot_outputs
            else:
                raw_signals = list()
        signal_groups: List[List[str]] = list()
        raw_signal: str
        raw_group: str
        raw_component: str
        normalized_component: str
        for raw_signal in raw_signals:
            for raw_group in raw_signal.split(","):
                group_components: List[str] = list()
                for raw_component in raw_group.split(";"):
                    normalized_component = raw_component.strip()
                    if normalized_component == "":
                        pass
                    else:
                        group_components.append(normalized_component)
                else:
                    pass
                if len(group_components) == 0:
                    pass
                else:
                    signal_groups.append(group_components)
            else:
                pass
        else:
            pass
        if len(signal_groups) == 0 and self.definition is not None:
            # A missing slot interface delegates scalar port order to the exact
            # instantiated definition. Never replace a nonempty slot contract.
            if direction == DgsSlotSignalDirection.Input:
                signal_groups = list(list((name,)) for name in self.definition.inputs)
            elif direction == DgsSlotSignalDirection.Output:
                signal_groups = list(list((name,)) for name in self.definition.outputs)
            else:
                pass
        else:
            pass
        return signal_groups

    def get_connected_signal_components(
            self,
            direction: DgsSlotSignalDirection,
    ) -> List[str]:
        """Return canonical cable labels connected to this slot boundary.

        ``BlkSlot`` names describe the private equipment interface, whereas
        ``BlkSig.loc_name`` describes the public signal carried between slots.
        PowerFactory commonly connects names such as ``pgt`` to ``RPOWER`` and
        ``xspeed`` to ``speed``.  Runtime-adapter classification must inspect
        the latter without changing the positional private interface used to
        wire the child blocks.

        :param direction: Whether this slot produces or consumes the cable.
        :return: Ordered canonical scalar cable labels from exact BlkSig edges.
        """
        if direction == DgsSlotSignalDirection.Input:
            return list(self.connected_inputs)
        if direction == DgsSlotSignalDirection.Output:
            return list(self.connected_outputs)
        return list()


class DgsBlockInstanceSelection:
    """
    Selection result for a block resolved from the root ElmComp slots.

    :param instance_entry: Matched root instance entry.
    :param parsed_block: Parsed block definition associated to the entry.
    """

    __slots__ = ("instance_entry", "parsed_block")

    def __init__(
        self,
        instance_entry: ElmCompInstanceEntry,
        parsed_block: "ParsedDgsBlockDefinition",
    ) -> None:
        """Store the matched root entry and its parsed block definition.

        :param instance_entry: Matched instance entry from the root ElmComp.
        :param parsed_block: Parsed block definition selected for that entry.
        :return: None.
        """
        self.instance_entry: ElmCompInstanceEntry = instance_entry
        self.parsed_block: ParsedDgsBlockDefinition = parsed_block

class UnsupportedDgsExpression(Exception):
    pass


def _split_top_level_dsl_operator(expr: str, token: str) -> Tuple[str, str] | None:
    """Split an expression at the first matching top-level DSL operator.

    Parenthesized occurrences are ignored so that nested expressions remain
    intact. Incomplete operands are rejected instead of returning a partial
    expression.

    :param expr: DGS expression to inspect.
    :param token: Case-insensitive operator token to locate.
    :return: Stripped left and right operands, or ``None`` when no complete
        top-level occurrence exists.
    """
    depth: int = 0
    text = expr.strip()
    token_len = len(token)
    idx: int = 0

    while idx <= len(text) - token_len:
        ch = text[idx]
        if ch == '(':
            depth += 1
            idx += 1
        elif ch == ')':
            depth = max(0, depth - 1)
            idx += 1
        else:
            if depth == 0 and text[idx:idx + token_len].lower() == token:
                left = text[:idx].strip()
                right = text[idx + token_len:].strip()
                if left and right:
                    return left, right
                else:
                    return None
            else:
                idx += 1

    return None


def _predeclare_statement_lhs_symbols(blkdef: BlkDef, symbol_table: Dict[str, Var]) -> None:
    for stmt in _split_equation_statements(blkdef.equations_raw):
        kind, lhs = classify_dgs_statement(stmt)
        if kind in {'inc', 'inc0', 'state', 'algebraic'} and lhs is not None and lhs not in symbol_table:
            symbol_table[lhs] = Var(name=f"{blkdef.loc_name}__{lhs}")


class DgsExpressionParser(ast.NodeVisitor):
    __slots__ = (
        "symbol_table",
        "block_name",
        "simulation_domain",
        "_boundary_parameter_uids",
        "_boundary_expression_by_name",
        "_replacement_map",
        "_symbol_aliases",
        "_symbol_pattern",
        "_procedural_mode_defaults",
        "_procedural_logic_entries",
        "_deferred_assignment_logic",
        "_host_scope_symbols",
        "_procedural_counter",
        "_selector_branch_depth",
        "_time_var",
        "_declared_state_uids",
        "_pi_state_gates", "_limited_states",
        "_lookup_calls",
    )

    def __init__(self,
                 symbol_table: Dict[str, Var],
                 block_name: str = "",
                 simulation_domain: DynamicSimulationMode = DynamicSimulationMode.RMS,
                 boundary_parameter_uids: Set[int] | None = None,
                 declared_state_uids: Set[int] | None = None,
                 is_macro: bool = False):
        self._declared_state_uids = set(declared_state_uids or ())
        self._pi_state_gates: Dict[int, Expr] = {}
        self._limited_states: Dict[int, Tuple[Var, Expr, Expr]] = {}
        self.symbol_table: Dict[str, Var] = symbol_table
        self.block_name: str = block_name
        self.simulation_domain: DynamicSimulationMode = simulation_domain
        if boundary_parameter_uids is None:
            self._boundary_parameter_uids: Set[int] = set()
        else:
            self._boundary_parameter_uids = set(boundary_parameter_uids)
        self._boundary_expression_by_name: Dict[str, Expr] = dict()
        self._replacement_map: Dict[str, str] = dict()
        self._symbol_aliases: Dict[str, str] = dict()
        self._symbol_pattern: re.Pattern[str] | None = None
        original_name: str
        variable: Var
        for original_name, variable in tuple(symbol_table.items()):
            self.register_symbol(original_name, variable)
        self._procedural_mode_defaults: Dict[Var, Expr | Const] = dict()
        self._procedural_logic_entries: List[ProceduralLogicBase] = list()
        self._deferred_assignment_logic: List[ResetOnRisingEdgeLogic] = list()
        # Only a macro reads names of its calling block (User Manual 30.4.10.1).
        self._host_scope_symbols: Dict[str, Var] | None = dict() if is_macro else None
        self._procedural_counter: int = 0
        self._selector_branch_depth: int = 0
        self._time_var: Var | None = None
        self._lookup_calls: Dict[str, DgsLookupCall] = dict()

    def get_lookup_calls(self) -> Dict[str, DgsLookupCall]:
        """Return the pending lookup calls compiled so far.

        :return: Lookup calls keyed by their placeholder variable name.
        """
        return dict(self._lookup_calls)

    def register_algebraic_boundary_expression(
            self,
            lhs_name: str,
            rhs_expr: Expr,
    ) -> None:
        """Register one algebraic expression safe for boundary evaluation.

        PowerFactory evaluates a selector from values at the target boundary.
        An algebraic helper made solely from time, parameters, and previously
        registered boundary helpers can therefore be expanded safely before the
        procedural selector samples it. Expressions that retain an ordinary
        state or algebraic dependency deliberately keep accepted-state sampling.

        :param lhs_name: DGS algebraic output receiving the expression.
        :param rhs_expr: Parsed algebraic right-hand side.
        :return: None.
        """
        expanded_rhs: Expr = rhs_expr.subs(self._boundary_expression_by_name)
        expression_is_boundary_safe: bool = True
        dependency_var: Var
        for dependency_var in expanded_rhs.get_vars():
            dependency_is_time: bool = (
                self._time_var is not None
                and dependency_var.uid == self._time_var.uid
            )
            dependency_is_parameter: bool = dependency_var.uid in self._boundary_parameter_uids
            if dependency_is_time or dependency_is_parameter:
                pass
            else:
                expression_is_boundary_safe = False

        if expression_is_boundary_safe:
            lhs_var: Var | None = self.symbol_table.get(lhs_name, None)
            if lhs_var is not None:
                self._boundary_expression_by_name[lhs_var.name] = expanded_rhs
            else:
                pass
        else:
            pass

    @property
    def procedural_mode_defaults(self) -> Dict[Var, Expr | Const]:
        return self._procedural_mode_defaults

    @property
    def procedural_logic_entries(self) -> List[ProceduralLogicBase]:
        return self._procedural_logic_entries

    def register_symbol(self, original_name: str, variable: Var) -> None:
        """
        Register one DGS symbol and its parser-safe replacement.

        :param original_name: Original DGS symbol name.
        :param variable: Symbolic variable representing the DGS symbol.
        :return: None.
        """
        self.symbol_table[original_name] = variable
        alias: str | None = self._symbol_aliases.get(original_name, None)
        if alias is None:
            alias = _safe_name(original_name)
            if (keyword.iskeyword(alias)
                    or alias in self._replacement_map
                    or (alias != original_name and alias in self.symbol_table)):
                # Reserve original names too, including names registered later
                # in this table. Aliases belong to parsing, never to model Vars.
                index: int = len(self._symbol_aliases)
                alias = f"__dgs_var_{index}"
                while alias in self.symbol_table or alias in self._replacement_map:
                    index += 1
                    alias = f"__dgs_var_{index}"
            else:
                pass
            self._symbol_aliases[original_name] = alias
            self._replacement_map[alias] = original_name
            self._symbol_pattern = None
        else:
            pass

    def _new_procedural_mode_var(self, prefix: str) -> Var:
        base_name = f"{self.block_name}__proc_{prefix}_{self._procedural_counter}" if self.block_name else f"proc_{prefix}_{self._procedural_counter}"
        self._procedural_counter += 1
        var = Var(name=base_name)
        self.register_symbol(base_name, var)
        self._procedural_mode_defaults[var] = Const(0.0)
        return var

    def _get_time_var(self) -> Var:
        if self._time_var is None:
            self._time_var = Var(name='glob_time')
        return self._time_var

    def parse_procedural_statement(self, statement: str) -> None:
        try:
            tree = ast.parse(self.preprocess(statement), mode='eval')
        except SyntaxError as exc:
            raise UnsupportedDgsExpression(str(exc)) from exc

        node = tree.body
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            raise UnsupportedDgsExpression("Unsupported procedural statement")

        if node.func.id != 'reset' or len(node.args) != 3:
            raise UnsupportedDgsExpression(f"Unsupported procedural helper '{node.func.id}'")

        target_node = node.args[0]
        if not isinstance(target_node, ast.Name):
            raise UnsupportedDgsExpression("reset target must be a DSL variable name")

        target_original = self._replacement_map.get(target_node.id)
        if target_original is None or target_original not in self.symbol_table:
            raise UnsupportedDgsExpression(f"Unknown reset target '{target_node.id}'")

        target_var = self.symbol_table[target_original]
        reset_expr: Expr = self._visit_boolean_expression(node.args[1])
        value_expr: Expr = _require_dgs_numeric_expression(
            obj=self.visit(node.args[2]),
            context='reset',
        )

        self._procedural_logic_entries.append(
            ResetOnRisingEdgeLogic(
                target_var_name=target_var.name,
                reset_expr=reset_expr,
                value_expr=value_expr,
                name=f"{target_var.name}_reset",
                target_var_uid=target_var.uid,
            )
        )

    def interpret_event(self, declaration: DgsEventDeclaration,
                        known_event_names: Set[str] | None = None) -> DgsEventDeclaration:
        """Interpret and dispatch every normalized DSL event through one workflow.

        :param declaration: Shared syntax-level declaration.
        :param known_event_names: Available named definitions, when known.
        :return: Interpreted declaration with its construction adapter selected.
        :raises UnsupportedDgsExpression: Syntax, references or features are unsupported.
        """
        if declaration.adapter == DgsEventAdapter.Unsupported:
            raise UnsupportedDgsExpression("Unsupported event declaration")
        elif declaration.adapter == DgsEventAdapter.ShortCircuit:
            # Only programmed (simulation-folder) short circuits are imported.
            raise UnsupportedDgsExpression("DSL-created short-circuit events are not implemented")
        elif (declaration.adapter == DgsEventAdapter.Reference and known_event_names is not None
              and declaration.fields["name"] not in known_event_names):
            raise UnsupportedDgsExpression("Named event definition is unavailable")
        else:
            pass
        interpreted: DgsEventDeclaration = declaration.remap(dict())
        interpreted.expressions["enable"] = self.parse(declaration.enable)
        interpreted.expressions["trigger"] = self.parse(declaration.trigger)
        delay_text: str | None = declaration.fields.get("dtime", None)
        if delay_text is not None:
            interpreted.expressions["dtime"] = self.parse(delay_text)
        else:
            # A named definition may supply its own delay. Defaults must be
            # applied after resolution, without overwriting native attributes.
            pass
        attribute: str
        for attribute in ("value", "dP", "dQ", "addmt", "t_ramp", "newP", "newQ"):
            text: str | None = declaration.fields.get(attribute, None)
            if text is None:
                pass
            else:
                interpreted.expressions[attribute] = self.parse(text)
        if interpreted.adapter == DgsEventAdapter.LocalAssignment:
            self.build_local_assignment_event(interpreted)
        elif interpreted.adapter == DgsEventAdapter.Switch:
            if get_dgs_switch_command(interpreted) is None:
                raise UnsupportedDgsExpression("Unsupported switch event features")
            else:
                pass
        else:
            # Exact physical instances do not exist at definition-parse time.
            # Retain expressions for the same workflow's instance-binding stage.
            pass
        return interpreted

    def build_local_assignment_event(self, declaration: DgsEventDeclaration) -> ResetOnRisingEdgeLogic:
        """Construct the local-assignment adapter from a common declaration.

        :param declaration: Normalized and interpreted parameter event.
        :return: Local or deferred reset preserving the legacy state-alias rules.
        """
        fields: Dict[str, str] = declaration.fields
        if (set(fields) - {"name", "target", "value", "variable"}
                or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", fields["variable"]) is None):
            raise UnsupportedDgsExpression("Unsupported local assignment configuration")
        else:
            pass
        if self.simulation_domain != DynamicSimulationMode.RMS:
            raise UnsupportedDgsExpression("Accepted-boundary assignment events currently require RMS")
        else:
            pass
        # Limit this translation to explicit constant enabling. Arbitrary guards
        # need their own rearming semantics and must not be silently combined.
        guard: Expr | Comparison = declaration.expressions["enable"]
        if not isinstance(guard, Const) or guard.value != 1:
            raise UnsupportedDgsExpression("Local assignment events require constant enable 1")
        else:
            pass
        target_name: str = fields["variable"]
        target: Var | None = self.symbol_table.get(target_name, None)
        condition: Expr | Comparison = declaration.expressions["trigger"]
        if isinstance(condition, Comparison):
            pass
        else:
            condition = condition > Const(0.0)
        source: Expr = _require_dgs_numeric_expression(declaration.expressions["value"], "event value")
        event_time: float | None = None
        if declaration.temporal_trigger == DgsEventTemporalTrigger.GreaterEqual:
            event_time = declaration.trigger_time
            if event_time is None or not math.isfinite(event_time) or event_time <= 0.0:
                raise UnsupportedDgsExpression("Local timed assignment requires a finite positive boundary")
            else:
                pass
        elif declaration.temporal_trigger != DgsEventTemporalTrigger.NoClock:
            raise UnsupportedDgsExpression("Local timed assignments require time() >= a positive constant")
        else:
            pass
        logic: ResetOnRisingEdgeLogic = ResetOnRisingEdgeLogic(
            target_var_name=target_name if target is None else target.name,
            reset_expr=condition, value_expr=source,
            name=f"{self.block_name}__{target_name}_event",
            target_var_uid=None if target is None else target.uid,
            accepted_boundary_only=True, forced_event_time=event_time,
        )
        if target is None:
            # A graphical instance may export a parent alias through sStates.
            # Preserve the declaration without inventing a definition-local Var.
            self._deferred_assignment_logic.append(logic)
        else:
            self._procedural_logic_entries.append(logic)
        return logic

    @property
    def deferred_assignment_logic(self) -> List[ResetOnRisingEdgeLogic]:
        """Return assignments awaiting exact instance state bindings.

        :return: Unbound source declarations, never executable runtime entries.
        """
        return self._deferred_assignment_logic

    @property
    def host_scope_symbols(self) -> Dict[str, Var]:
        """Return the macro names awaiting a variable of each calling block.

        :return: Placeholder variables keyed by their DGS names; empty outside macros.
        """
        return dict() if self._host_scope_symbols is None else dict(self._host_scope_symbols)



    def parse_diagnostic_statement(
            self,
            statement: str,
    ) -> ConditionalDiagnosticLogic:
        """Parse one declarative PowerFactory ``output`` or ``outfix`` call.

        The message stays inert source data. Only the condition is converted to
        the canonical boolean symbolic surface, and no import-time side effect
        is performed.

        :param statement: Exact normalized diagnostic statement.
        :return: Canonical conditional diagnostic entry.
        """
        match: re.Match[str] | None = re.match(
            r'^(?P<helper>output|outfix)\s*\((?P<body>.*)\)\s*$',
            statement.strip(),
        )
        if match is None:
            raise UnsupportedDgsExpression(
                "Malformed PowerFactory diagnostic statement"
            )
        else:
            helper_name: str = match.group('helper')
            arguments: List[str] = _split_dgs_call_arguments(
                match.group('body')
            )
        if len(arguments) != 2:
            raise UnsupportedDgsExpression(
                f"PowerFactory diagnostic '{helper_name}' requires two arguments"
            )
        else:
            condition_text: str = arguments[0]
            message: str = _parse_dgs_quoted_literal(arguments[1])
        if condition_text == "":
            raise UnsupportedDgsExpression(
                "PowerFactory diagnostic condition must not be empty"
            )
        else:
            try:
                tree: ast.Expression = ast.parse(
                    self.preprocess(condition_text),
                    mode='eval',
                )
            except SyntaxError as exc:
                raise UnsupportedDgsExpression(str(exc)) from exc
        condition_expr: Expr = self._visit_boolean_expression(tree.body)
        if self.block_name == "":
            diagnostic_name: str = (
                f"{helper_name}_{self._procedural_counter}"
            )
        else:
            diagnostic_name = (
                f"{self.block_name}__{helper_name}_{self._procedural_counter}"
            )
        self._procedural_counter += 1
        diagnostic: ConditionalDiagnosticLogic = ConditionalDiagnosticLogic(
            condition_expr=condition_expr,
            message=message,
            initialization_only=(helper_name == 'outfix'),
            name=diagnostic_name,
        )
        self._procedural_logic_entries.append(diagnostic)
        return diagnostic

    def parse_runtime_limit_statement(
            self,
            statement: str,
    ) -> List[ConditionalDiagnosticLogic]:
        """Preserve one PowerFactory ``limits`` declaration as diagnostics.

        Unlike ``limfix``, PowerFactory evaluates ``limits`` throughout the
        simulation and reports each interval violation. The valid interval is
        therefore inverted into declarative runtime diagnostic conditions
        instead of becoming a solver feasibility constraint.

        :param statement: Exact normalized ``limits`` declaration.
        :return: One diagnostic for every finite interval endpoint.
        """
        valid_constraints: List[Comparison] = _validate_dgs_variable_limit(
            statement=statement,
            parser=self,
        )
        diagnostics: List[ConditionalDiagnosticLogic] = list()
        valid_constraint: Comparison
        for valid_constraint in valid_constraints:
            if valid_constraint.op == CmpOp.GE:
                violation_condition: Comparison = (
                    valid_constraint.lhs < valid_constraint.rhs
                )
            elif valid_constraint.op == CmpOp.GT:
                violation_condition = (
                    valid_constraint.lhs <= valid_constraint.rhs
                )
            elif valid_constraint.op == CmpOp.LE:
                violation_condition = (
                    valid_constraint.lhs > valid_constraint.rhs
                )
            elif valid_constraint.op == CmpOp.LT:
                violation_condition = (
                    valid_constraint.lhs >= valid_constraint.rhs
                )
            else:
                raise UnsupportedDgsExpression(
                    "Unsupported DGS runtime interval comparison"
                )
            if self.block_name == "":
                diagnostic_name: str = f"limits_{self._procedural_counter}"
            else:
                diagnostic_name = (
                    f"{self.block_name}__limits_{self._procedural_counter}"
                )
            self._procedural_counter += 1
            diagnostic: ConditionalDiagnosticLogic = (
                ConditionalDiagnosticLogic(
                    condition_expr=violation_condition,
                    message=statement,
                    initialization_only=False,
                    name=diagnostic_name,
                )
            )
            diagnostics.append(diagnostic)
            self._procedural_logic_entries.append(diagnostic)

        return diagnostics

    def preprocess(self, expr: str) -> str:
        """Translate DSL tokens without renaming Vars or rewriting substrings.

        :param expr: Original PowerFactory expression or procedural statement.
        :return: Python-compatible expression with reversible symbol aliases.
        """
        text: str = expr.strip()
        if self._symbol_pattern is None:
            # Match strings and DSL operators before symbols. In particular,
            # '.and.' must stay an operator if a variable is named 'and'.
            pattern: str = (
                r"(?P<quoted>'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")"
                r"|(?P<operator>\.(?:and|or|not|nor|nand|eor)\.|<>|\^|(?<![<>=!])=(?!=))"
            )
            if len(self._symbol_aliases) > 0:
                alternatives: str = '|'.join(re.escape(name) for name in
                                             sorted(self._symbol_aliases, key=len, reverse=True))
                pattern += r"|(?P<symbol>(?<!\w)(?:" + alternatives + r")(?!\w))"
            else:
                pass
            self._symbol_pattern = re.compile(pattern)
        else:
            pass
        operators: Dict[str, str] = dict((
            ('^', '**'), ('<>', '!='), ('=', '=='),
            ('.and.', ' and '), ('.or.', ' or '), ('.not.', ' not '),
        ))
        parts: List[str] = list()
        position: int = 0
        match: re.Match[str]
        for match in self._symbol_pattern.finditer(text):
            parts.append(text[position:match.start()])
            token: str = match.group()
            if match.lastgroup == 'symbol':
                if token.isidentifier() and text[match.end():].lstrip().startswith('('):
                    # A declared variable may share a built-in function name.
                    # Calls keep their DSL spelling; bare symbols use aliases.
                    parts.append(token)
                else:
                    parts.append(self._symbol_aliases[token])
            elif match.lastgroup == 'operator':
                parts.append(operators.get(token, token))
            else:
                parts.append(token)
            position = match.end()
        parts.append(text[position:])
        # Operators are padded with spaces; a leading one (an expression that
        # starts with .not.) would read as indentation to the Python parser.
        return ''.join(parts).strip()

    def parse(self, expr: str) -> Expr | Comparison:
        for token in ['.nor.', '.nand.', '.eor.']:
            split_parts = _split_top_level_dsl_operator(expr, token)
            if split_parts is not None:
                left_raw, right_raw = split_parts
                left_expr = _comparison_to_expr(self.parse(left_raw))
                right_expr = _comparison_to_expr(self.parse(right_raw))

                if token == '.nor.':
                    return (Const(1.0) - left_expr) * (Const(1.0) - right_expr)
                if token == '.nand.':
                    return Const(1.0) - left_expr * right_expr
                return left_expr + right_expr - Const(2.0) * left_expr * right_expr

        try:
            tree = ast.parse(self.preprocess(expr), mode='eval')
        except SyntaxError as exc:
            raise UnsupportedDgsExpression(str(exc)) from exc
        return self.visit(tree.body)

    def visit_Name(self, node: ast.Name) -> Expr:
        original: str | None = self._replacement_map.get(node.id)
        if original is not None and original in self.symbol_table:
            return self.symbol_table[original]
        elif self._host_scope_symbols is not None:
            # PowerFactory substitutes the macro code into each calling model, so an undeclared
            # name belongs to the caller and is bound per BlkRef occurrence.
            placeholder: Var | None = self._host_scope_symbols.get(node.id, None)
            if placeholder is None:
                placeholder = Var(name=f"{self.block_name}__host__{node.id}")
                self._host_scope_symbols[node.id] = placeholder
            else:
                pass
            return placeholder
        else:
            raise UnsupportedDgsExpression(f"Unknown symbol '{node.id}'")

    def visit_Constant(self, node: ast.Constant) -> Expr:
        if isinstance(node.value, (int, float)):
            return Const(float(node.value))
        raise UnsupportedDgsExpression(f"Unsupported constant '{node.value}'")

    def visit_Set(self, node: ast.Set) -> Expr | Comparison:
        """Interpret one-element braces as PowerFactory expression grouping.

        PowerFactory uses braces to group boolean subexpressions. Python parses
        that exact surface syntax as a set literal, so cardinality must be one;
        accepting a real multi-element set would weaken the numeric DSL.

        :param node: Python AST set node produced by a braced DGS expression.
        :return: The single grouped symbolic expression.
        """
        if len(node.elts) != 1:
            raise UnsupportedDgsExpression(
                "PowerFactory expression braces must contain one expression"
            )
        else:
            return self.visit(node.elts[0])

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Expr:
        parsed_operand: Expr | Comparison = self.visit(node.operand)
        if isinstance(node.op, ast.Not):
            return _dgs_logical_negation(parsed_operand)
        else:
            operand: Expr = _require_dgs_numeric_expression(
                obj=parsed_operand,
                context='unary arithmetic',
            )

        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return operand
        raise UnsupportedDgsExpression(ast.dump(node))

    def visit_BinOp(self, node: ast.BinOp) -> Expr:
        left: Expr = _require_dgs_numeric_expression(
            obj=self.visit(node.left),
            context='binary arithmetic',
        )
        right: Expr = _require_dgs_numeric_expression(
            obj=self.visit(node.right),
            context='binary arithmetic',
        )
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if self._selector_branch_depth > 0:
                return safe_divide(
                    numerator=left,
                    denominator=right,
                    zero_denominator_value=Const(1e-6),
                )
            else:
                # PF24 User Manual 29.4.8: the interpreted DSL solver
                # replaces an exactly zero denominator with 1e-6.
                return safe_divide(left, right, Const(1e-6))
        if isinstance(node.op, ast.Pow):
            return left ** right
        raise UnsupportedDgsExpression(ast.dump(node))

    def visit_Compare(self, node: ast.Compare) -> Expr | Comparison:
        """Convert one supported simple comparison into symbolic data.

        :param node: Python AST comparison produced from one DGS expression.
        :return: Symbolic comparison expression.
        """
        if len(node.ops) != 1 or len(node.comparators) != 1:
            raise UnsupportedDgsExpression("Only simple comparisons are supported")
        left: Expr = _require_dgs_numeric_expression(
            obj=self.visit(node.left),
            context='comparison',
        )
        right: Expr = _require_dgs_numeric_expression(
            obj=self.visit(node.comparators[0]),
            context='comparison',
        )
        op: ast.cmpop = node.ops[0]
        if isinstance(op, ast.Gt):
            return left > right
        elif isinstance(op, ast.GtE):
            return left >= right
        elif isinstance(op, ast.Lt):
            return left < right
        elif isinstance(op, ast.LtE):
            return left <= right
        elif isinstance(op, ast.Eq):
            return left == right
        elif isinstance(op, ast.NotEq):
            equality_expression: Expr = Comparison(
                lhs=left,
                op=CmpOp.EQ,
                rhs=right,
            ).to_expression()
            return Const(1.0) - equality_expression
        else:
            raise UnsupportedDgsExpression(ast.dump(node))

    def visit_BoolOp(self, node: ast.BoolOp) -> Expr:
        values = [_comparison_to_expr(self.visit(v)) for v in node.values]
        if isinstance(node.op, ast.And):
            result = values[0]
            for value in values[1:]:
                result = result * value
            return result
        if isinstance(node.op, ast.Or):
            result = values[0]
            for value in values[1:]:
                result = Const(1.0) - (Const(1.0) - result) * (Const(1.0) - value)
            return result
        raise UnsupportedDgsExpression(ast.dump(node))

    def _build_selector_expression(
            self,
            name: str,
            condition_expr: Expr,
            selected_expr: Expr,
            alternate_expr: Expr,
    ) -> Expr:
        """Build one sampled or fixed PowerFactory selector expression.

        :param name: Exact selector helper name.
        :param condition_expr: Numeric PowerFactory selector condition.
        :param selected_expr: Expression returned above the 0.5 selector threshold.
        :param alternate_expr: Expression returned at or below the threshold.
        :return: Canonical symbolic selector expression.
        """
        if isinstance(condition_expr, Const) and condition_expr.value is not None:
            result: Expr
            if float(condition_expr.value) > 0.5:
                result = selected_expr
            else:
                result = alternate_expr
        else:
            boundary_condition_expr: Expr = condition_expr.subs(
                self._boundary_expression_by_name
            )
            selector: Var = self._new_procedural_mode_var(name)
            if name in {'select', 'select_const', 'ifelse'}:
                self._procedural_logic_entries.append(
                    SampledValueLogic(
                        output_var_name=selector.name,
                        output_var_uid=selector.uid,
                        source_expr=Comparison(
                            lhs=boundary_condition_expr,
                            op=CmpOp.GT,
                            rhs=Const(0.5),
                        ).to_expression(),
                        name=selector.name,
                    )
                )
            else:
                self._procedural_logic_entries.append(
                    FixedSampleLogic(
                        output_var_name=selector.name,
                        output_var_uid=selector.uid,
                        condition_expr=condition_expr,
                        name=selector.name,
                    )
                )
            result = (
                selector * selected_expr
                + (Const(1.0) - selector) * alternate_expr
            )
        return result

    def _visit_selector_numeric_branch(self, node: ast.AST, name: str) -> Expr:
        """Parse one selector branch with lazy-division numerical semantics.

        PowerFactory does not evaluate the inactive selector branch. The
        symbolic backend represents selectors arithmetically, so divisions in
        either branch need a finite zero-denominator substitute before the
        sampled selector multiplier is applied.

        :param node: Branch expression AST.
        :param name: Selector helper name used in diagnostics.
        :return: Parsed numeric branch expression.
        """
        self._selector_branch_depth += 1
        try:
            result: Expr = _require_dgs_numeric_expression(
                obj=self.visit(node),
                context=name,
            )
        finally:
            self._selector_branch_depth -= 1
        return result

    def _visit_boolean_expression(self, node: ast.AST) -> Expr:
        """Visit a comparison-capable expression in a declared boolean slot.

        Boolean-valued branches propagate only through selector helpers reached
        from a known boolean consumer. Numeric calls keep their ordinary strict
        visitor and therefore still reject misplaced comparisons.

        :param node: Python AST node produced from one DGS expression.
        :return: Canonical zero-or-one symbolic expression.
        """
        if isinstance(node, ast.Set):
            if len(node.elts) != 1:
                raise UnsupportedDgsExpression(
                    "PowerFactory boolean braces must contain one expression"
                )
            else:
                result: Expr = self._visit_boolean_expression(node.elts[0])
        elif isinstance(node, ast.BoolOp):
            values: List[Expr] = [
                self._visit_boolean_expression(value_node)
                for value_node in node.values
            ]
            result = values[0]
            value: Expr
            for value in values[1:]:
                if isinstance(node.op, ast.And):
                    result = result * value
                elif isinstance(node.op, ast.Or):
                    result = (
                        Const(1.0)
                        - (Const(1.0) - result) * (Const(1.0) - value)
                    )
                else:
                    raise UnsupportedDgsExpression(ast.dump(node))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            result = _dgs_logical_negation(self._visit_boolean_expression(node.operand))
        elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in {
                    'select',
                    'select_const',
                    'ifelse',
                    'selfix',
                    'selfix_const',
                }
                and len(node.args) == 3
        ):
            condition_expr: Expr = self._visit_boolean_expression(node.args[0])
            selected_expr: Expr = self._visit_boolean_expression(node.args[1])
            alternate_expr: Expr = self._visit_boolean_expression(node.args[2])
            result = self._build_selector_expression(
                name=node.func.id,
                condition_expr=condition_expr,
                selected_expr=selected_expr,
                alternate_expr=alternate_expr,
            )
        else:
            result = _comparison_to_expr(self.visit(node))
        return result

    def _parse_lookup_argument(self, argument: Expr, table: ast.AST) -> Expr:
        """Keep one lapprox call pending until its instance supplies the characteristic.

        A characteristic belongs to the instance, not to the type, so its size is
        unknown here (see _expand_dgs_lookup_calls). A native selector between two
        characteristics selects between their two pending calls.

        :param argument: Lookup input expression.
        :param table: Characteristic name or selector between characteristics.
        :return: Placeholder of the pending call, or a selector between placeholders.
        """
        if isinstance(table, ast.Name) and is_dgs_lookup_array_parameter(
                self._replacement_map.get(table.id, table.id)):
            placeholder: Var = Var(name=f"{self.block_name}__lapprox_{len(self._lookup_calls) + 1}")
            self._lookup_calls[placeholder.name] = DgsLookupCall(
                placeholder=placeholder,
                argument=argument,
                table_name=self._replacement_map.get(table.id, table.id),
            )
            return placeholder
        elif (isinstance(table, ast.Call) and isinstance(table.func, ast.Name)
              and table.func.id in {'select', 'select_const', 'selfix', 'selfix_const'}
              and len(table.args) == 3):
            return self._build_selector_expression(
                table.func.id, self._visit_boolean_expression(table.args[0]),
                self._parse_lookup_argument(argument, table.args[1]),
                self._parse_lookup_argument(argument, table.args[2]))
        else:
            raise UnsupportedDgsExpression('Lookup array must be a declared table or table selector')

    def visit_Call(self, node: ast.Call) -> Expr:
        if not isinstance(node.func, ast.Name):
            raise UnsupportedDgsExpression(ast.dump(node))
        else:
            pass

        name: str = node.func.id
        if name == 'lapprox' and len(node.args) == 2:
            argument: Expr = _require_dgs_numeric_expression(self.visit(node.args[0]), context=name)
            return self._parse_lookup_argument(argument, node.args[1])
        else:
            pass

        # These helpers declare boolean positions explicitly. A comparison is
        # converted only there, never silently inside a numeric helper.
        if (
                name in {
                    'select',
                    'select_const',
                    'ifelse',
                    'selfix',
                    'selfix_const',
                }
                and len(node.args) == 3
        ):
            condition_expr: Expr = self._visit_boolean_expression(node.args[0])
            selected_expr: Expr = self._visit_selector_numeric_branch(
                node=node.args[1],
                name=name,
            )
            alternate_expr: Expr = self._visit_selector_numeric_branch(
                node=node.args[2],
                name=name,
            )
            return self._build_selector_expression(
                name=name,
                condition_expr=condition_expr,
                selected_expr=selected_expr,
                alternate_expr=alternate_expr,
            )
        elif name == 'flipflop' and len(node.args) == 2:
            latch: Var = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                FlipFlopLogic(
                    output_var_name=latch.name,
                    output_var_uid=latch.uid,
                    set_expr=self._visit_boolean_expression(node.args[0]),
                    reset_expr=self._visit_boolean_expression(node.args[1]),
                    name=latch.name,
                )
            )
            return latch
        elif name == 'aflipflop' and len(node.args) == 3:
            latch = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                AnalogFlipFlopLogic(
                    output_var_name=latch.name,
                    output_var_uid=latch.uid,
                    input_expr=_require_dgs_numeric_expression(
                        obj=self.visit(node.args[0]),
                        context=name,
                    ),
                    set_expr=self._visit_boolean_expression(node.args[1]),
                    reset_expr=self._visit_boolean_expression(node.args[2]),
                    name=latch.name,
                )
            )
            return latch
        elif name in {'picdro', 'picdro_const'} and len(node.args) == 3:
            latch = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                PickupDropoffLogic(
                    output_var_name=latch.name,
                    output_var_uid=latch.uid,
                    bool_expr=self._visit_boolean_expression(node.args[0]),
                    pickup_delay_expr=_require_dgs_numeric_expression(
                        obj=self.visit(node.args[1]),
                        context=name,
                    ),
                    drop_delay_expr=_require_dgs_numeric_expression(
                        obj=self.visit(node.args[2]),
                        context=name,
                    ),
                    name=latch.name,
                )
            )
            return latch
        else:
            pass

        args: List[Expr] = [
            _require_dgs_numeric_expression(
                obj=self.visit(arg),
                context=name,
            )
            for arg in node.args
        ]

        if name == 'sin' and len(args) == 1:
            return sin(args[0])
        else:
            pass
        if name == 'cos' and len(args) == 1:
            return cos(args[0])
        else:
            pass
        if name == 'acos' and len(args) == 1:
            return acos(args[0])
        else:
            pass
        if name == 'atan' and len(args) == 1:
            return atan(args[0])
        else:
            pass
        if name == 'round' and len(args) == 1:
            # PF DSL round is the closest integer; the manual gives no tie rule.
            return symbolic.round(args[0])
        else:
            pass
        if name == 'tan' and len(args) == 1:
            return tan(args[0])
        else:
            pass
        if name == 'sqrt' and len(args) == 1:
            return sqrt(args[0])
        else:
            pass
        if name == 'abs' and len(args) == 1:
            return abs(args[0])
        if name == 'exp' and len(args) == 1:
            return exp(args[0])
        if name == 'log' and len(args) == 1:
            return log(args[0])
        if name == 'atan2' and len(args) == 2:
            return Func2('atan2', args[0], args[1])
        if name == 'max' and len(args) >= 2:
            maximum_expr: Expr = args[0]
            maximum_arg: Expr
            for maximum_arg in args[1:]:
                maximum_expr = symbolic.max(maximum_expr, maximum_arg)
            return maximum_expr
        else:
            pass
        if name == 'min' and len(args) >= 2:
            minimum_expr: Expr = args[0]
            minimum_arg: Expr
            for minimum_arg in args[1:]:
                minimum_expr = symbolic.min(minimum_expr, minimum_arg)
            return minimum_expr
        else:
            pass
        if name == 'modulo' and len(args) == 2:
            # PowerFactory uses modulo to wrap angles into a positive period;
            # retain that exact floor-based remainder as symbolic data.
            return args[0] - symbolic.floor(args[0] / args[1]) * args[1]
        else:
            pass
        if name == 'sqr' and len(args) == 1:
            return args[0] * args[0]
        if name == 'pow' and len(args) == 2:
            return args[0] ** args[1]
        if name in {'picontrol', 'picontrol_const'} and len(args) == 4:
            state, lower, upper, proportional = args
            if not isinstance(state, Var) or state.uid not in self._declared_state_uids:
                raise UnsupportedDgsExpression(f'{name} requires a declared integral state')
            if name == 'picontrol_const' and any(
                    variable.uid not in self._boundary_parameter_uids
                    for bound in (lower, upper) for variable in bound.get_vars()):
                raise UnsupportedDgsExpression('picontrol_const bounds must be time-independent parameters')
            if isinstance(lower, Const) and isinstance(upper, Const):
                if lower.value is not None and upper.value is not None and lower.value > upper.value:
                    raise UnsupportedDgsExpression('PI controller lower bound exceeds upper bound')
            total = state + proportional
            # PF 2024 User Manual 29.16: freeze the integral state strictly
            # outside the output limits. Equality retains the declared RHS.
            gate = (Const(1.) - symbolic.heaviside(lower - total)) * (
                Const(1.) - symbolic.heaviside(total - upper))
            previous = self._pi_state_gates.get(state.uid, Const(1.))
            self._pi_state_gates[state.uid] = previous * gate
            return hard_sat(total, lower, upper)
        if name in {'lim', 'lim_const'} and len(args) == 3:
            return hard_sat(args[0], args[1], args[2])
        if name in {'limstate', 'limstate_const'} and len(args) == 3:
            state, lower, upper = args
            if not isinstance(state, Var) or state.uid not in self._declared_state_uids:
                raise UnsupportedDgsExpression(f'{name} requires a declared integral state')
            if name == 'limstate_const' and any(
                    variable.uid not in self._boundary_parameter_uids
                    for bound in (lower, upper) for variable in bound.get_vars()):
                raise UnsupportedDgsExpression('limstate_const bounds must be time-independent parameters')
            if isinstance(lower, Const) and isinstance(upper, Const):
                if lower.value is not None and upper.value is not None and lower.value > upper.value:
                    raise UnsupportedDgsExpression('Limited state lower bound exceeds upper bound')
            previous = self._limited_states.get(state.uid)
            if previous is not None and (str(previous[1]) != str(lower) or str(previous[2]) != str(upper)):
                raise UnsupportedDgsExpression('A limited state has conflicting bounds')
            self._limited_states[state.uid] = (state, lower, upper)
            return hard_sat(state, lower, upper)
        else:
            pass
        if name == 'lastvalue' and len(args) == 1:
            sampled = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                SampledValueLogic(
                    output_var_name=sampled.name,
                    output_var_uid=sampled.uid,
                    source_expr=args[0],
                    name=sampled.name,
                    retain_until_accepted=True,
                )
            )
            return sampled
        if name == 'delay' and len(args) == 2:
            delayed = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                TimeDelayLogic(
                    output_var_name=delayed.name,
                    output_var_uid=delayed.uid,
                    source_expr=args[0],
                    delay_expr=args[1],
                    name=delayed.name,
                )
            )
            return delayed
        if name == 'movingavg' and len(args) == 3:
            averaged = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                MovingAverageLogic(
                    output_var_name=averaged.name,
                    output_var_uid=averaged.uid,
                    source_expr=args[0],
                    delay_expr=args[1],
                    window_expr=args[2],
                    name=averaged.name,
                )
            )
            return averaged
        if name == 'gradlim_const' and len(args) == 3:
            limited = self._new_procedural_mode_var(name)
            self._procedural_logic_entries.append(
                GradientLimiterLogic(
                    output_var_name=limited.name,
                    output_var_uid=limited.uid,
                    source_expr=args[0],
                    lower_rate_expr=args[1],
                    upper_rate_expr=args[2],
                    name=limited.name,
                )
            )
            return limited
        if name == 'pi' and len(args) == 0:
            return Const(math.pi)
        if name == 'twopi' and len(args) == 0:
            return Const(2.0 * math.pi)
        if name == 'time' and len(args) == 0:
            return self._get_time_var()
        if name == 'rms' and len(args) == 0:
            if self.simulation_domain == DynamicSimulationMode.RMS:
                return Const(1.0)
            else:
                return Const(0.0)
        if name == 'balanced' and len(args) == 0:
            if self.simulation_domain == DynamicSimulationMode.RMS:
                return Const(1.0)
            else:
                return Const(0.0)
        else:
            pass

        if (name == 'lapprox' and self.block_name == 'VDL' and len(args) == 2
                and isinstance(node.args[1], ast.Name)
                and node.args[1].id in {'oarray_vdl', 'array_vdl'}):
            # Missing WECC VDL curves: leave the downstream Imax limit active.
            return Const(1e6)
        if name in {'inc', 'reset', 'lapprox', 'vardef'}:
            raise UnsupportedDgsExpression(f"Unsupported PowerFactory helper '{name}'")

        raise UnsupportedDgsExpression(f"Unsupported function '{name}'")

    def generic_visit(self, node: ast.AST):
        raise UnsupportedDgsExpression(ast.dump(node))


class DgsVariableUnitMetadata:
    """Preserve one exact bracket-form variable-unit declaration.

    :param symbol_name: Source variable name declared by the block.
    :param unit_text: Exact unit text inside the DGS literal delimiters.
    """

    __slots__ = ("symbol_name", "unit_text")

    def __init__(self, symbol_name: str, unit_text: str) -> None:
        """Store one validated source unit declaration.

        :param symbol_name: Source variable name declared by the block.
        :param unit_text: Exact source unit text.
        :return: None.
        """
        self.symbol_name: str = symbol_name
        self.unit_text: str = unit_text


class ParsedDgsBlockDefinition:
    """
    Parsed symbolic representation of one DGS block definition.
    """

    __slots__ = (
        "blkdef",
        "simulation_domain",
        "symbol_table",
        "state_rhs",
        "algebraic_rhs",
        "init_rhs",
        "parameter_limits",
        "mode_dict",
        "procedural_logic",
        "event_declarations",
        "variable_units",
        "unsupported_lines",
        "signal_dependencies",
        "lookup_calls",
        "deferred_assignment_logic",
        "host_scope_symbols",
        "limited_states",
    )

    def __init__(self,
                 blkdef: BlkDef,
                 symbol_table: Dict[str, Var],
                 state_rhs: Dict[str, Expr],
                 algebraic_rhs: Dict[str, Expr],
                 init_rhs: Dict[str, Expr],
                 parameter_limits: List[Comparison],
                 mode_dict: Dict[Var, Expr | Const],
                 procedural_logic: List[ProceduralLogicBase],
                 event_declarations: List[DgsEventDeclaration],
                 variable_units: List[DgsVariableUnitMetadata],
                 unsupported_lines: List[str],
                 signal_dependencies: Dict[str, Set[str]],
                 lookup_calls: Dict[str, DgsLookupCall] | None = None,
                 deferred_assignment_logic: List[ResetOnRisingEdgeLogic] | None = None,
                 simulation_domain: DynamicSimulationMode = DynamicSimulationMode.RMS,
                 host_scope_symbols: Dict[str, Var] | None = None,
                 limited_states: Dict[int, Tuple[Var, Expr, Expr]] | None = None) -> None:
        """
        Store one parsed DGS block definition.

        :param blkdef: Source block definition.
        :param symbol_table: Symbol table used during parsing.
        :param state_rhs: Differential equations by state name.
        :param algebraic_rhs: Algebraic equations by signal name.
        :param init_rhs: Initialization equations by signal name.
        :param parameter_limits: Exact open or closed parameter-domain inequalities.
        :param mode_dict: Procedural runtime defaults.
        :param procedural_logic: Retained procedural logic entries.
        :param event_declarations: Common interpreted declarations for every event family.
        :param variable_units: Validated exact source variable-unit declarations.
        :param unsupported_lines: Unsupported source statements.
        :param signal_dependencies: Signal dependency graph.
        :param lookup_calls: Pending lookup calls keyed by placeholder name.
        :param deferred_assignment_logic: Local events awaiting BlkRef state aliases.
        :param simulation_domain: Explicit RMS-balanced or EMT parser context.
        :param host_scope_symbols: Macro names awaiting a variable of each calling block.
        :param limited_states: Parsed RMS state limits used to assemble startup expressions.
        :returns: None.
        """
        self.limited_states: Dict[int, Tuple[Var, Expr, Expr]] = dict() if limited_states is None else limited_states
        if deferred_assignment_logic is None:
            self.deferred_assignment_logic: List[ResetOnRisingEdgeLogic] = list()
        else:
            self.deferred_assignment_logic = list(deferred_assignment_logic)
        if host_scope_symbols is None:
            self.host_scope_symbols: Dict[str, Var] = dict()
        else:
            self.host_scope_symbols = dict(host_scope_symbols)
        self.simulation_domain = simulation_domain
        self.blkdef = blkdef
        self.symbol_table = symbol_table
        self.state_rhs = state_rhs
        self.algebraic_rhs = algebraic_rhs
        self.init_rhs = init_rhs
        self.parameter_limits = parameter_limits
        self.mode_dict = mode_dict
        self.procedural_logic = procedural_logic
        self.event_declarations: List[DgsEventDeclaration] = list(event_declarations)
        self.variable_units = variable_units
        self.unsupported_lines = unsupported_lines
        self.signal_dependencies = signal_dependencies
        if lookup_calls is None:
            self.lookup_calls: Dict[str, DgsLookupCall] = dict()
        else:
            self.lookup_calls = dict(lookup_calls)



class DgsResolvedSwitchTarget:
    """Store one exact source switch-to-equipment resolution during import."""

    __slots__ = (
        "switch_id",
        "device_id",
        "terminal_index",
        "initial_closed",
    )

    def __init__(
        self,
        switch_id: str,
        device_id: str,
        terminal_index: int,
        initial_closed: bool,
    ) -> None:
        """Store a resolved physical switching chain.

        :param switch_id: Exact ``StaSwitch`` FID.
        :param device_id: Exact actuated equipment FID.
        :param terminal_index: Equipment terminal containing the switch.
        :param initial_closed: Exported initial switch position.
        :return: None.
        """
        self.switch_id: str = switch_id
        self.device_id: str = device_id
        self.terminal_index: int = terminal_index
        self.initial_closed: bool = initial_closed


class DgsRootBlockResult:
    """
    Root DGS block parse result.
    """

    __slots__ = (
        "root_block",
        "root_blkdef",
        "root_element",
        "parsed_blocks",
        "dependency_graph",
        "producer_map",
        "consumer_map",
    )

    def __init__(self,
                 root_block: Block,
                 root_blkdef: ParsedDgsBlockDefinition,
                 root_element: ElmComp,
                 parsed_blocks: Dict[str, ParsedDgsBlockDefinition],
                 dependency_graph: Dict[str, Set[str]],
                 producer_map: Dict[str, Set[str]],
                 consumer_map: Dict[str, Set[str]]) -> None:
        """
        Store the root DGS parse result.

        :param root_block: Root symbolic block.
        :param root_blkdef: Root parsed block definition.
        :param root_element: Root ElmComp element.
        :param parsed_blocks: Parsed blocks by identifier.
        :param dependency_graph: Dependency graph between parsed blocks.
        :param producer_map: Producers by signal name.
        :param consumer_map: Consumers by signal name.
        :returns: None.
        """
        self.root_block = root_block
        self.root_blkdef = root_blkdef
        self.root_element = root_element
        self.parsed_blocks = parsed_blocks
        self.dependency_graph = dependency_graph
        self.producer_map = producer_map
        self.consumer_map = consumer_map


class DgsBlockSubgraphResult:
    """
    Selected DGS block subgraph result.
    """

    __slots__ = (
        "selected_block",
        "view_block",
        "node_ids",
        "dependency_graph",
        "upstream",
        "downstream",
    )

    def __init__(self,
                 selected_block: ParsedDgsBlockDefinition,
                 view_block: Block,
                 node_ids: Set[str],
                 dependency_graph: Dict[str, Set[str]],
                 upstream: Dict[str, Set[str]],
                 downstream: Dict[str, Set[str]]) -> None:
        """
        Store one selected DGS block subgraph.

        :param selected_block: Selected parsed block definition.
        :param view_block: View block built for export or analysis.
        :param node_ids: Node identifiers in the subgraph.
        :param dependency_graph: Dependency graph restricted to the subgraph.
        :param upstream: Upstream closure graph.
        :param downstream: Downstream closure graph.
        :returns: None.
        """
        self.selected_block = selected_block
        self.view_block = view_block
        self.node_ids = node_ids
        self.dependency_graph = dependency_graph
        self.upstream = upstream
        self.downstream = downstream


class GraphicConnectionInstruction:
    """
    One resolved graphical connection instruction used during template export.
    """

    __slots__ = (
        "consumer_node_id",
        "consumer_input_name",
        "source_kind",
        "consumer_input_index",
        "source_output_name",
        "source_output_index",
        "source_node_id",
        "source_root_name",
    )

    def __init__(self,
                 consumer_node_id: str,
                 consumer_input_name: str,
                 source_kind: str,
                 consumer_input_index: int | None = None,
                 source_output_name: str | None = None,
                 source_output_index: int | None = None,
                 source_node_id: str | None = None,
                 source_root_name: str | None = None) -> None:
        """
        Store one resolved graphical connection instruction.

        :param consumer_node_id: Consumer node identifier.
        :param consumer_input_name: Consumer input name.
        :param source_kind: Source-kind discriminator.
        :param consumer_input_index: Consumer input index.
        :param source_output_name: Source output name.
        :param source_output_index: Source output index.
        :param source_node_id: Source node identifier.
        :param source_root_name: Source root-input name.
        :returns: None.
        """
        self.consumer_node_id = consumer_node_id
        self.consumer_input_name = consumer_input_name
        self.source_kind = source_kind
        self.consumer_input_index = consumer_input_index
        self.source_output_name = source_output_name
        self.source_output_index = source_output_index
        self.source_node_id = source_node_id
        self.source_root_name = source_root_name


class DgsGraphicalParentBindingResult:
    """Describe how graphical children satisfy parent internal signals.

    :param resolved_internal_names: Parent internals replaced by exact child
        variables.
    :param disconnected_input_names: Parent internals bound to intentional
        zero-valued graphical inputs.
    :param unresolved_input_names: Live routed signals whose producer topology
        is absent from the DGS export.
    """

    __slots__ = (
        "resolved_internal_names",
        "disconnected_input_names",
        "unresolved_input_names",
    )

    def __init__(
        self,
        resolved_internal_names: List[str],
        disconnected_input_names: List[str],
        unresolved_input_names: List[str],
    ) -> None:
        """Store one fail-closed parent-to-child binding result.

        :param resolved_internal_names: Internals replaced by exact child
            variables.
        :param disconnected_input_names: Internals assigned the explicit DGS
            disconnected-input value.
        :param unresolved_input_names: Live internals left unresolved because
            their producer was not exported.
        :return: None.
        """
        self.resolved_internal_names: List[str] = resolved_internal_names
        self.disconnected_input_names: List[str] = disconnected_input_names
        self.unresolved_input_names: List[str] = unresolved_input_names


class DgsGraphicTreeResult:
    """
    Graphical internal tree reconstruction result.

    :param selected_block: Parsed selected block definition.
    :param view_block: Reconstructed block tree view.
    :param node_ids: Internal graphical node identifiers.
    :param adjacency: Undirected adjacency between graphical nodes.
    :param node_labels: Display label per graphical node.
    :param node_kinds: DGS object kind per graphical node.
    :param parent_bindings: Parent internal-signal binding outcome.
    """

    __slots__ = (
        "selected_block",
        "view_block",
        "node_ids",
        "adjacency",
        "node_labels",
        "node_kinds",
        "child_node_ids",
        "connections",
        "parent_bindings",
        "variable_bindings",
    )

    def __init__(
        self,
        selected_block: ParsedDgsBlockDefinition,
        view_block: Block,
        node_ids: Set[str],
        adjacency: Dict[str, Set[str]],
        node_labels: Dict[str, str],
        node_kinds: Dict[str, str],
        child_node_ids: List[str],
        connections: List[GraphicConnectionInstruction],
        parent_bindings: DgsGraphicalParentBindingResult | None = None,
        variable_bindings: DgsVariableBindings | None = None,
    ) -> None:
        """Store one reconstructed graphical tree.

        :param selected_block: Selected parent block definition.
        :param view_block: Runtime graphical tree.
        :param node_ids: Selected graphical node identifiers.
        :param adjacency: Selected graphical adjacency.
        :param node_labels: Display labels keyed by node identifier.
        :param node_kinds: DGS element kinds keyed by node identifier.
        :param child_node_ids: Materialized child identifiers.
        :param connections: Resolved directed child connections.
        :param parent_bindings: Parent internal-signal binding outcome.
        :param variable_bindings: Transient parser correspondence, never a template field.
        :return: None.
        """
        self.selected_block = selected_block
        self.view_block = view_block
        self.node_ids = node_ids
        self.adjacency = adjacency
        self.node_labels = node_labels
        self.node_kinds = node_kinds
        self.child_node_ids = child_node_ids
        self.connections = connections
        self.variable_bindings: DgsVariableBindings | None = variable_bindings
        if parent_bindings is None:
            self.parent_bindings: DgsGraphicalParentBindingResult = (
                DgsGraphicalParentBindingResult(
                    resolved_internal_names=list(),
                    disconnected_input_names=list(),
                    unresolved_input_names=list(),
                )
            )
        else:
            self.parent_bindings = parent_bindings


class DgsGraphicalIndexes:
    """Store graphical indexes shared across one DGS import.

    :param adjacency: Undirected graphical adjacency keyed by DGS identifier.
    :param node_by_id: Graphical objects keyed by DGS identifier.
    :param node_signals: Signal names attached to each graphical object.
    :param element_by_id: Parsed DGS elements keyed by identifier.
    :param shared_instances: DSL instances read by composites that do not own them, keyed by (composite FID,
        element FID).
    :param cable_node_ids: Identifiers of every node that a BlkSig starts or ends at.
    """

    __slots__ = (
        "adjacency",
        "node_by_id",
        "node_signals",
        "element_by_id",
        "connection_map",
        "shared_instances",
        "cable_node_ids",
    )

    def __init__(
        self,
        adjacency: Dict[str, Set[str]],
        node_by_id: Dict[str, object],
        node_signals: Dict[str, Set[str]],
        element_by_id: Dict[str, object],
        shared_instances: Dict[Tuple[str, str], DgsSharedInstance] | None = None,
        cable_node_ids: Set[str] | None = None,
    ) -> None:
        """Store the indexes reused by graphical slot materialization.

        :param adjacency: Undirected graphical adjacency keyed by DGS
            identifier.
        :param node_by_id: Graphical objects keyed by DGS identifier.
        :param node_signals: Signal names attached to each graphical object.
        :param element_by_id: Parsed DGS elements keyed by identifier.
        :param shared_instances: DSL instances read by composites that do not own them.
        :param cable_node_ids: Identifiers of every node that a BlkSig starts or ends at.
        :return: None.
        """
        self.adjacency: Dict[str, Set[str]] = adjacency
        self.node_by_id: Dict[str, object] = node_by_id
        self.node_signals: Dict[str, Set[str]] = node_signals
        self.element_by_id: Dict[str, object] = element_by_id
        self.connection_map: DgsDynamicConnectionMap | None = None
        self.shared_instances: Dict[Tuple[str, str], DgsSharedInstance] = (
            dict() if shared_instances is None else shared_instances)
        self.cable_node_ids: Set[str] = set() if cable_node_ids is None else cable_node_ids


class DgsDirectRootBuildResult:
    """Store one direct root and its reusable slot materializations.

    :param root_block: Materialized direct root block.
    :param child_block_by_slot_id: Direct child blocks keyed by slot FID.
    :param graphical_tree_by_slot_id: Typed graphical results keyed by slot
        FID.
    :param direct_entries: Exact typed slot relations used for fail-closed
        adapter classification during this conversion only.
    :param equipment_block_by_slot_id: Built-in element port blocks keyed by
        slot FID.
    """

    __slots__ = (
        "event_sources", "nested_results", "instance_path",
        "root_block",
        "child_block_by_slot_id",
        "graphical_tree_by_slot_id",
        "direct_entries",
        "equipment_block_by_slot_id",
        "variable_bindings",
    )

    def __init__(
        self,
        root_block: Block,
        child_block_by_slot_id: Dict[str, Block],
        graphical_tree_by_slot_id: Dict[str, DgsGraphicTreeResult],
        direct_entries: List[ElmCompInstanceEntry],
        equipment_block_by_slot_id: Dict[str, Block] | None = None,
        variable_bindings: DgsVariableBindings | None = None,
        event_sources: List[DgsEventSource] | None = None,
    ) -> None:
        """Store the root and exact direct-child lookup tables.

        :param root_block: Materialized direct root block.
        :param child_block_by_slot_id: Direct child blocks keyed by slot FID.
        :param graphical_tree_by_slot_id: Typed graphical results keyed by slot
            FID.
        :param direct_entries: Validated direct source-slot relations.
        :param equipment_block_by_slot_id: Built-in element port blocks keyed
            by slot FID.
        :param variable_bindings: Correspondence belonging to this parser assembly.
        :param event_sources: Exact nested formula occurrences containing value events.
        :return: None.
        """
        self.event_sources: List[DgsEventSource] = list() if event_sources is None else list(event_sources)
        self.instance_path: Tuple[str, ...] = tuple()
        self.nested_results: List[Tuple[ElmComp, DgsDirectRootBuildResult]] = []
        self.root_block: Block = root_block
        self.child_block_by_slot_id: Dict[str, Block] = child_block_by_slot_id
        self.graphical_tree_by_slot_id: Dict[
            str,
            DgsGraphicTreeResult,
        ] = graphical_tree_by_slot_id
        self.direct_entries: List[ElmCompInstanceEntry] = direct_entries
        self.variable_bindings: DgsVariableBindings | None = variable_bindings
        if equipment_block_by_slot_id is None:
            self.equipment_block_by_slot_id: Dict[str, Block] = dict()
        else:
            self.equipment_block_by_slot_id = equipment_block_by_slot_id


class DgsStatementReportEntry:
    """
    One line-by-line parsing report entry for a DGS block statement.

    :param index: 1-based statement index.
    :type index: int
    :param statement: Original normalized statement.
    :type statement: str
    :param kind: Classified statement kind.
    :type kind: str
    :param lhs: Left-hand side symbol when available.
    :type lhs: str | None
    :param status: Parsing result status.
    :type status: str
    :param detail: Additional explanation.
    :type detail: str
    """

    __slots__ = ("index", "statement", "kind", "lhs", "status", "detail")

    def __init__(
        self,
        index: int,
        statement: str,
        kind: str,
        lhs: str | None,
        status: str,
        detail: str,
    ) -> None:
        """Store one normalized DGS statement parsing result.

        :param index: One-based statement index in the source block.
        :param statement: Original normalized statement text.
        :param kind: Classified statement kind.
        :param lhs: Left-hand symbol when the statement declares one.
        :param status: Parsing result status.
        :param detail: Additional diagnostic explanation.
        :return: None.
        """
        self.index = index
        self.statement = statement
        self.kind = kind
        self.lhs = lhs
        self.status = status
        self.detail = detail


class DgsStandaloneBlockOccurrence:
    """
    One standalone block occurrence extracted from a DGS catalog.
    """

    __slots__ = ("blkref_id", "typ_id", "blkdef_name", "sample_display_name", "connected")

    def __init__(self,
                 blkref_id: str,
                 typ_id: str,
                 blkdef_name: str,
                 sample_display_name: str,
                 connected: bool) -> None:
        """
        Store one standalone block occurrence.

        :param blkref_id: BlkRef identifier.
        :param typ_id: Referenced BlkDef identifier.
        :param blkdef_name: Referenced BlkDef display name.
        :param sample_display_name: Human-facing occurrence label.
        :param connected: Whether the occurrence belongs to a connected graphical component.
        :returns: None.
        """
        self.blkref_id = blkref_id
        self.typ_id = typ_id
        self.blkdef_name = blkdef_name
        self.sample_display_name = sample_display_name
        self.connected = connected


class DgsStandaloneBlockCatalogEntry:
    """
    Aggregated standalone block catalog entry built from DGS occurrences.
    """

    __slots__ = (
        "typ_id",
        "blkdef_name",
        "sample_display_name",
        "occurrence_count",
        "isolated_occurrence_count",
        "connected_occurrence_count",
        "unsupported_lines",
        "build_error",
    )

    def __init__(self,
                 typ_id: str,
                 blkdef_name: str,
                 sample_display_name: str,
                 occurrence_count: int,
                 isolated_occurrence_count: int,
                 connected_occurrence_count: int,
                 unsupported_lines: List[str],
                 build_error: str | None) -> None:
        """
        Store one aggregated standalone block catalog entry.

        :param typ_id: Referenced BlkDef identifier.
        :param blkdef_name: Referenced BlkDef display name.
        :param sample_display_name: Representative human-facing occurrence label.
        :param occurrence_count: Number of occurrences included in this view.
        :param isolated_occurrence_count: Number of isolated occurrences included in this view.
        :param connected_occurrence_count: Number of connected occurrences included in this view.
        :param unsupported_lines: Unsupported DGS source statements.
        :param build_error: Build error when materialization fails.
        :returns: None.
        """
        self.typ_id = typ_id
        self.blkdef_name = blkdef_name
        self.sample_display_name = sample_display_name
        self.occurrence_count = occurrence_count
        self.isolated_occurrence_count = isolated_occurrence_count
        self.connected_occurrence_count = connected_occurrence_count
        self.unsupported_lines = unsupported_lines
        self.build_error = build_error


def _append_to_string_set_map(mapping: Dict[str, Set[str]], key: str, value: str) -> None:
    """
    Append one string value into one ``dict[str, set[str]]`` map.

    :param mapping: Target mapping.
    :param key: Mapping key.
    :param value: Value to append.
    :returns: None.
    """
    if key not in mapping:
        mapping[key] = set()
    else:
        pass
    mapping[key].add(value)


def _filter_graph_edges_to_node_ids(graph: Dict[str, Set[str]], node_ids: Set[str]) -> Dict[str, Set[str]]:
    """
    Filter one graph so every adjacency set only contains nodes inside ``node_ids``.

    :param graph: Source graph.
    :param node_ids: Allowed node identifiers.
    :returns: Filtered graph.
    """
    filtered_graph: Dict[str, Set[str]] = dict()
    node_id: str
    for node_id in node_ids:
        filtered_graph[node_id] = set()
        dst: str
        for dst in graph.get(node_id, set()):
            if dst in node_ids:
                filtered_graph[node_id].add(dst)
            else:
                pass
    return filtered_graph


def _build_reverse_neighbor_subset(graph: Dict[str, Set[str]], node_id: str, node_ids: Set[str]) -> Set[str]:
    """
    Build the reverse-neighbor subset of one node restricted to ``node_ids``.

    :param graph: Source reverse graph.
    :param node_id: Node identifier.
    :param node_ids: Allowed node identifiers.
    :returns: Filtered reverse-neighbor set.
    """
    filtered_neighbors: Set[str] = set()
    src: str
    for src in graph.get(node_id, set()):
        if src in node_ids:
            filtered_neighbors.add(src)
        else:
            pass
    return filtered_neighbors


def _build_expr_signal_name_set(expr: Expr) -> Set[str]:
    """
    Build the set of variable names referenced by one expression.

    :param expr: Symbolic expression.
    :returns: Referenced variable names.
    """
    names: Set[str] = set()
    var: Var
    for var in expr.get_vars():
        names.add(var.name)
    return names


def _build_filtered_neighbor_set(graph: Dict[str, Set[str]], node_id: str, node_ids: Set[str]) -> Set[str]:
    """
    Build the neighbor subset of one node restricted to ``node_ids``.

    :param graph: Source graph.
    :param node_id: Node identifier.
    :param node_ids: Allowed node identifiers.
    :returns: Filtered neighbor set.
    """
    filtered_neighbors: Set[str] = set()
    dst: str
    for dst in graph.get(node_id, set()):
        if dst in node_ids:
            filtered_neighbors.add(dst)
        else:
            pass
    return filtered_neighbors


def _build_instance_entry_lookup_by_slot_name(
        entries: List[ElmCompInstanceEntry],
) -> Dict[str, ElmCompInstanceEntry | None]:
    """
    Build the direct-instance lookup by slot name.

    :param entries: Direct instance entries.
    :returns: Unique instance lookup, with ``None`` marking an ambiguity.
    """
    mapping: Dict[str, ElmCompInstanceEntry | None] = dict()
    entry: ElmCompInstanceEntry
    for entry in entries:
        if entry.slot_name is not None:
            existing_entry: ElmCompInstanceEntry | None = mapping.get(
                entry.slot_name,
                None,
            )
            if existing_entry is None and entry.slot_name not in mapping:
                mapping[entry.slot_name] = entry
            else:
                mapping[entry.slot_name] = None
        else:
            pass
    return mapping


def _build_instance_entry_lookup_by_type_name(
        entries: List[ElmCompInstanceEntry],
) -> Dict[str, ElmCompInstanceEntry | None]:
    """
    Build the direct-instance lookup by type name.

    :param entries: Direct instance entries.
    :returns: Unique instance lookup, with ``None`` marking an ambiguity.
    """
    mapping: Dict[str, ElmCompInstanceEntry | None] = dict()
    entry: ElmCompInstanceEntry
    for entry in entries:
        if entry.type_name is not None:
            existing_entry: ElmCompInstanceEntry | None = mapping.get(
                entry.type_name,
                None,
            )
            if existing_entry is None and entry.type_name not in mapping:
                mapping[entry.type_name] = entry
            else:
                mapping[entry.type_name] = None
        else:
            pass
    return mapping


def get_blkslot_signal_interface(
        circuit: DgsCircuit,
        slot_id: str | None,
) -> Tuple[List[str], List[str]]:
    """Return the normalized signal interface attached to one DGS slot.

    Signal rows can repeat a name at several graphical pins. The catalogue and
    runtime association layers need the semantic interface, so this boundary
    deduplicates names and returns a deterministic order.

    :param circuit: Parsed DGS circuit containing the graphical signal rows.
    :param slot_id: Exact ``BlkSlot`` identifier, or ``None`` for no slot.
    :return: Pair ``(incoming_signals, outgoing_signals)``.
    """
    slot_key: str = normalize_dgs_pointer_id(slot_id)
    incoming_names: Set[str] = set()
    outgoing_names: Set[str] = set()
    signal: BlkSig

    if slot_key == "":
        incoming_result: List[str] = list()
        outgoing_result: List[str] = list()
    else:
        # Inspect both endpoints because PowerFactory stores slot direction on
        # the signal row rather than duplicating it on the ``BlkSlot`` object.
        for signal in circuit.blksigs:
            signal_name: str = normalize_graph_signal_name(signal.loc_name)
            if signal_name == "":
                pass
            else:
                source_id: str = normalize_dgs_pointer_id(signal.pnodfrom)
                target_id: str = normalize_dgs_pointer_id(signal.pnodto)
                if target_id == slot_key:
                    incoming_names.add(signal_name)
                else:
                    pass
                if source_id == slot_key:
                    outgoing_names.add(signal_name)
                else:
                    pass
        incoming_result = sorted(incoming_names)
        outgoing_result = sorted(outgoing_names)

    return incoming_result, outgoing_result

def _collect_block_vars_recursive(block: Block, vars_out: Dict[int, Var], consts_out: Dict[int, Const]) -> None:
    var_lists = [block.state_vars, block.algebraic_vars, block.diff_vars, block.in_vars, block.out_vars]
    for var_list in var_lists:
        for var in var_list:
            vars_out[var.uid] = var

    dict_like = [block.event_dict, block.mode_dict, block.init_eqs, block.diff_init_eqs, block.parameters, block.init_values]
    for mapping in dict_like:
        for key, value in mapping.items():
            if isinstance(key, Var):
                vars_out[key.uid] = key
            if isinstance(value, Var):
                vars_out[value.uid] = value
            if isinstance(value, Const):
                consts_out[value.uid] = value
            if isinstance(value, Expr):
                for var in value.get_vars():
                    vars_out[var.uid] = var

    expr_lists = [block.state_eqs, block.algebraic_eqs, block.differential_eqs]
    for expr_list in expr_lists:
        for expr in expr_list:
            if isinstance(expr, Expr):
                for var in expr.get_vars():
                    vars_out[var.uid] = var

    for child in block.children:
        _collect_block_vars_recursive(child, vars_out, consts_out)

def _build_symbol_table(
    blkdef: BlkDef,
    shared_signals: Dict[str, Var],
) -> Tuple[Dict[str, Var], List[Var], Dict[str, Var], Dict[str, Var], Dict[str, Var]]:
    symbol_table: Dict[str, Var] = dict()
    shared_names: Set[str] = set(
        blkdef.inputs
        + blkdef.upper_limit_inputs
        + blkdef.lower_limit_inputs
        + blkdef.outputs
    )

    # Only declared signal ports participate in the enclosing graphical
    # interface. BlkDef internals are lexically local: sharing generic names
    # such as ``o3`` or ``yi`` across unrelated controller definitions merges
    # their algebraic columns while retaining both defining equations.
    for name in shared_names:
        if name not in shared_signals:
            shared_signals[name] = Var(name=name)
        symbol_table[name] = shared_signals[name]

    internal_name: str
    for internal_name in blkdef.internals:
        if internal_name in symbol_table:
            pass
        else:
            symbol_table[internal_name] = Var(
                name=f"{blkdef.loc_name}__{internal_name}"
            )

    state_vars: List[Var] = list()
    state_var_map: Dict[str, Var] = dict()
    diff_var_map: Dict[str, Var] = dict()
    param_var_map: Dict[str, Var] = dict()

    for state_name in blkdef.states:
        state_var = Var(name=f"{blkdef.loc_name}__{state_name}")
        diff_var = Var(name=f"d_{blkdef.loc_name}__{state_name}", base_var=state_var)
        symbol_table[state_name] = state_var
        state_vars.append(state_var)
        state_var_map[state_name] = state_var
        diff_var_map[state_name] = diff_var

    for param_name in blkdef.params:
        param_var = Var(name=f"{blkdef.loc_name}__{param_name}")
        symbol_table[param_name] = param_var
        param_var_map[param_name] = param_var

    return symbol_table, state_vars, state_var_map, diff_var_map, param_var_map


def get_dgs_event_declarations(blkdef: BlkDef) -> List[DgsEventDeclaration]:
    """Normalize source calls once and invalidate only when source equations change.

    :param blkdef: Native definition owning the event source.
    :return: Cached common declarations, including explicit invalid declarations.
    """
    signature: Tuple[str, ...] = tuple(blkdef.equations_raw)
    if blkdef.event_source_signature != signature:
        declarations: List[DgsEventDeclaration] = list()
        statement: str
        for statement in _split_equation_statements(blkdef.equations_raw):
            kind: str = classify_dgs_statement(statement)[0]
            if kind == "discrete_event":
                declarations.append(read_dgs_event(statement))
            else:
                pass
        blkdef.normalized_events = declarations
        blkdef.event_source_signature = signature
    else:
        pass
    return blkdef.normalized_events


def parse_blkdef(
        blkdef: BlkDef,
        shared_signals: Dict[str, Var],
        simulation_domain: DynamicSimulationMode = DynamicSimulationMode.RMS,
        known_event_names: Set[str] | None = None,
) -> ParsedDgsBlockDefinition:
    """Parse one DGS block definition into its typed symbolic contract.

    :param blkdef: Source DGS block definition.
    :param shared_signals: Shared symbolic signals available to the block.
    :param simulation_domain: Dynamic simulation domain used by domain helpers.
    :param known_event_names: Names and FIDs exported for named event resolution.
    :return: Parsed symbolic definition and its fail-closed diagnostics.
    """
    normalized_events: List[DgsEventDeclaration] = get_dgs_event_declarations(blkdef)
    event_cursor: int = 0
    symbol_table, state_vars, state_var_map, diff_var_map, _param_var_map = _build_symbol_table(blkdef, shared_signals)
    _predeclare_statement_lhs_symbols(blkdef, symbol_table)
    boundary_parameter_uids: Set[int] = set()
    parameter_name: str
    for parameter_name in blkdef.params:
        parameter_var: Var | None = symbol_table.get(parameter_name, None)
        if parameter_var is not None:
            boundary_parameter_uids.add(parameter_var.uid)
        else:
            pass
    parser = DgsExpressionParser(
        symbol_table,
        block_name=blkdef.loc_name,
        simulation_domain=simulation_domain,
        boundary_parameter_uids=boundary_parameter_uids,
        declared_state_uids={variable.uid for variable in state_vars},
        is_macro=blkdef.isMacro == 1,
    )

    state_rhs: Dict[str, Expr] = dict()
    algebraic_rhs: Dict[str, Expr] = dict()
    init_rhs: Dict[str, Expr] = dict()
    parameter_limits: List[Comparison] = list()
    variable_units: List[DgsVariableUnitMetadata] = list()
    event_declarations: List[DgsEventDeclaration] = list()
    # An inconsistent parameter contract makes the definition unusable, like an unsupported statement.
    unsupported_lines: List[str] = list(f"parameter contract: {problem}"
                                        for problem in blkdef.get_dsl_interface().problems)
    signal_dependencies: Dict[str, Set[str]] = dict()

    for stmt in _split_equation_statements(blkdef.equations_raw):
        stmt_kind, lhs_hint = classify_dgs_statement(stmt)

        if stmt_kind == 'ignored':
            pass
        elif stmt_kind == 'parameter_limit':
            try:
                parameter_limits.extend(
                    _validate_dgs_variable_limit(
                        statement=stmt,
                        parser=parser,
                    )
                )
            except UnsupportedDgsExpression:
                unsupported_lines.append(stmt)
            else:
                pass
        elif stmt_kind == 'runtime_limit':
            try:
                runtime_limit_diagnostics: List[ConditionalDiagnosticLogic] = (
                    parser.parse_runtime_limit_statement(statement=stmt)
                )
            except UnsupportedDgsExpression:
                unsupported_lines.append(stmt)
            else:
                runtime_limit_diagnostic: ConditionalDiagnosticLogic
                for runtime_limit_diagnostic in runtime_limit_diagnostics:
                    signal_dependencies[runtime_limit_diagnostic.name] = (
                        _build_expr_signal_name_set(
                            _comparison_to_expr(
                                runtime_limit_diagnostic.condition_expr
                            )
                        )
                    )
        elif stmt_kind == 'procedural':
            try:
                parser.parse_procedural_statement(stmt)
            except UnsupportedDgsExpression:
                unsupported_lines.append(stmt)
            else:
                signal_dependencies[stmt] = set()
        elif stmt_kind == 'diagnostic':
            try:
                diagnostic: ConditionalDiagnosticLogic = (
                    parser.parse_diagnostic_statement(stmt)
                )
            except UnsupportedDgsExpression:
                unsupported_lines.append(stmt)
            else:
                signal_dependencies[stmt] = _build_expr_signal_name_set(
                    _comparison_to_expr(diagnostic.condition_expr)
                )
        elif stmt_kind == 'discrete_event':
            declaration: DgsEventDeclaration = normalized_events[event_cursor]
            event_cursor += 1
            try:
                interpreted_event: DgsEventDeclaration = parser.interpret_event(declaration, known_event_names)
            except UnsupportedDgsExpression:
                unsupported_lines.append(stmt)
            else:
                event_declarations.append(interpreted_event)
                dependencies: Set[str] = set()
                expression: Expr | Comparison
                for expression in interpreted_event.expressions.values():
                    dependencies.update(_build_expr_signal_name_set(_comparison_to_expr(expression)))
                signal_dependencies[stmt] = dependencies
        elif stmt_kind == 'unit_metadata':
            try:
                symbol_name: str
                unit_text: str
                symbol_name, unit_text = _parse_dgs_unit_metadata(
                    stmt,
                    symbol_table,
                )
            except UnsupportedDgsExpression:
                unsupported_lines.append(stmt)
            else:
                variable_units.append(
                    DgsVariableUnitMetadata(
                        symbol_name=symbol_name,
                        unit_text=unit_text,
                    )
                )
        else:
            rhs_text: str | None = _extract_rhs_text_for_support_report(stmt_kind, stmt)

            if rhs_text is None:
                unsupported_lines.append(stmt)
            else:
                lhs_name: str | None = lhs_hint
                _ensure_support_report_lhs_symbol(lhs_name, blkdef, symbol_table, parser)

                try:
                    rhs_expr = parser.parse(rhs_text)
                except UnsupportedDgsExpression:
                    unsupported_lines.append(stmt)
                else:
                    if isinstance(rhs_expr, Comparison):
                        rhs_expr = rhs_expr.to_expression()
                    else:
                        pass

                    if stmt_kind == 'state':
                        if isinstance(rhs_expr, Expr):
                            assert lhs_name is not None
                            state_rhs[lhs_name] = rhs_expr
                            signal_dependencies[lhs_name] = _build_expr_signal_name_set(rhs_expr)
                        else:
                            unsupported_lines.append(stmt)
                    elif stmt_kind in {'inc', 'inc0'}:
                        assert lhs_name is not None
                        if stmt_kind == 'inc0' and lhs_name in init_rhs:
                            pass
                        else:
                            init_rhs[lhs_name] = rhs_expr
                            signal_dependencies[f"{stmt_kind}({lhs_name})"] = _build_expr_signal_name_set(rhs_expr)
                    elif stmt_kind == 'algebraic':
                        assert lhs_name is not None
                        algebraic_rhs[lhs_name] = rhs_expr
                        parser.register_algebraic_boundary_expression(
                            lhs_name=lhs_name,
                            rhs_expr=rhs_expr,
                        )
                        signal_dependencies[lhs_name] = _build_expr_signal_name_set(rhs_expr)
                    else:
                        unsupported_lines.append(stmt)

    for state_name, state_variable in state_var_map.items():
        gate = parser._pi_state_gates.get(state_variable.uid)
        if gate is not None:
            if state_name not in state_rhs:
                unsupported_lines.append(f'PI integral state {state_name!r} has no derivative equation')
            else:
                state_rhs[state_name] = state_rhs[state_name] * gate
                signal_dependencies[state_name] = _build_expr_signal_name_set(state_rhs[state_name])

    # Normal-cone DAE for a bounded integral state:
    # x' = f - reaction, x = clip(x + reaction, lower, upper).
    # Inside the interval reaction=0; at a bound it cancels only outward
    # integration. Implicit integration lands on the bound without windup,
    # an artificial tracking time constant, or solver-specific projection.
    for state_name, state_variable in state_var_map.items():
        limited = parser._limited_states.get(state_variable.uid)
        if limited is None:
            continue
        if state_name not in state_rhs:
            unsupported_lines.append(f'Limited state {state_name!r} has no derivative equation')
            continue
        _, lower, upper = limited
        reaction_name = f'__limstate_reaction_{state_name}'
        if reaction_name in symbol_table:
            raise UnsupportedDgsExpression('Limited-state reaction name collides with a source symbol')
        reaction = Var(name=f'{blkdef.loc_name}{reaction_name}')
        symbol_table[reaction_name] = reaction
        state_rhs[state_name] = state_rhs[state_name] - reaction
        algebraic_rhs[reaction_name] = reaction - state_variable + hard_sat(state_variable + reaction, lower, upper)
        init_rhs[reaction_name] = Const(0.)
        signal_dependencies[state_name] = _build_expr_signal_name_set(state_rhs[state_name])
        signal_dependencies[reaction_name] = _build_expr_signal_name_set(algebraic_rhs[reaction_name])

    # Imported assignments own retained modes only when no equation or state
    # already owns the destination. Inc() remains authoritative for startup.
    assignment_logic: ProceduralLogicBase
    for assignment_logic in parser.procedural_logic_entries:
        if isinstance(assignment_logic, ResetOnRisingEdgeLogic) and assignment_logic.accepted_boundary_only:
            target_name: str = next(
                source_name for source_name, source_variable in symbol_table.items()
                if source_variable.uid == assignment_logic.target_var_uid
            )
            target_variable: Var = symbol_table[target_name]
            if target_name in algebraic_rhs:
                unsupported_lines.append(f"Local event destination '{target_name}' already has an algebraic producer")
            elif target_name in blkdef.states:
                pass
            elif target_name in blkdef.params:
                parser.procedural_mode_defaults[target_variable] = init_rhs.get(target_name, Const(None))
            elif target_name in init_rhs:
                parser.procedural_mode_defaults[target_variable] = init_rhs[target_name]
            else:
                unsupported_lines.append(f"Local event destination '{target_name}' has no initial value")
        else:
            pass

    # A pending lookup output depends on its argument, which the placeholder
    # hides from the expression scan.
    lookup_calls: Dict[str, DgsLookupCall] = parser.get_lookup_calls()
    dependency_names: Set[str]
    for dependency_names in signal_dependencies.values():
        lookup_call: DgsLookupCall
        for lookup_call in lookup_calls.values():
            if lookup_call.placeholder.name in dependency_names:
                dependency_names.update(_build_expr_signal_name_set(lookup_call.argument))
            else:
                pass
        else:
            pass
    else:
        pass

    return ParsedDgsBlockDefinition(
        blkdef=blkdef,
        symbol_table=dict(symbol_table),
        state_rhs=state_rhs,
        algebraic_rhs=algebraic_rhs,
        init_rhs=init_rhs,
        parameter_limits=parameter_limits,
        mode_dict=dict(parser.procedural_mode_defaults),
        procedural_logic=list(parser.procedural_logic_entries),
        event_declarations=event_declarations,
        variable_units=variable_units,
        unsupported_lines=unsupported_lines,
        signal_dependencies=signal_dependencies,
        lookup_calls=lookup_calls,
        deferred_assignment_logic=parser.deferred_assignment_logic,
        simulation_domain=simulation_domain,
        host_scope_symbols=parser.host_scope_symbols,
        limited_states=parser._limited_states if simulation_domain == DynamicSimulationMode.RMS else None,
    )


def parse_dgs_block_definitions_from_circuit(
        circuit: DgsCircuit,
        simulation_domain: DynamicSimulationMode = DynamicSimulationMode.RMS,
) -> Dict[str, ParsedDgsBlockDefinition]:
    """
    Parse every block definition from one already loaded DGS circuit.

    All definitions share the same signal table so equal DGS signal names map
    to the same symbolic variables when blocks are composed later.

    :param circuit: Already loaded DGS circuit.
    :param simulation_domain: Explicit RMS-balanced or EMT parser context.
    :return: Parsed block definitions indexed by their exact DGS identifiers.
    """
    shared_signals: Dict[str, Var] = dict()
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition] = dict()
    known_event_names: Set[str] = set()
    for event_record in circuit.events:
        for event_name_field in ("ID", "loc_name"):
            event_name: str | None = event_record.fields.get(event_name_field, None)
            if event_name is not None:
                known_event_names.add(event_name)
            else:
                pass
    blkdef: BlkDef

    for blkdef in circuit.blkdefs:
        existing_block: ParsedDgsBlockDefinition | None = parsed_blocks.get(
            blkdef.ID,
            None,
        )
        if existing_block is None:
            parsed_blocks[blkdef.ID] = parse_blkdef(
                blkdef=blkdef,
                shared_signals=shared_signals,
                simulation_domain=simulation_domain,
                known_event_names=known_event_names,
            )
        else:
            raise ValueError(
                f"DGS BlkDef FID is duplicated: {blkdef.ID}"
            )

    return parsed_blocks


def _select_root_element(
    circuit: DgsCircuit,
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition],
    root_name: str | None,
    root_typ_id: str | None,
    root_dgs_id: str | None = None,
) -> Tuple[ElmComp, ParsedDgsBlockDefinition]:
    """Select one exact composite root from an already parsed DGS circuit.

    :param circuit: Parsed DGS circuit.
    :param parsed_blocks: Parsed block definitions keyed by DGS identifier.
    :param root_name: Optional root display name.
    :param root_typ_id: Optional root frame identifier.
    :param root_dgs_id: Optional exact root ``ElmComp`` identifier.
    :return: Selected root element and parsed frame definition.
    """
    candidates: List[ElmComp] = list(circuit.elmcomps)
    if root_name is not None:
        candidates = [elm for elm in candidates if elm.loc_name == root_name]
    else:
        pass

    if root_typ_id is not None:
        candidates = [elm for elm in candidates if str(elm.typ_id).strip() == str(root_typ_id).strip()]
    else:
        pass

    if root_dgs_id is not None:
        candidates = [elm for elm in candidates if str(elm.ID) == str(root_dgs_id)]
    else:
        pass

    if len(candidates) == 0:
        raise ValueError("No matching ElmComp root candidate found in the DGS file")
    else:
        pass

    resolved_candidates: List[
        Tuple[ElmComp, ParsedDgsBlockDefinition]
    ] = list()
    elm: ElmComp
    blk: ParsedDgsBlockDefinition | None

    for elm in candidates:
        blk = parsed_blocks.get(str(elm.typ_id).strip(), None)
        if blk is None:
            pass
        else:
            resolved_candidates.append((elm, blk))

    if len(resolved_candidates) == 0:
        raise ValueError("No ElmComp candidate could be resolved to a parsed BlkDef")
    else:
        if len(resolved_candidates) != 1:
            raise ValueError(
                "Several ElmComp roots match the available selectors; provide "
                "an exact root selector"
            )
        else:
            pass

    selected_element: ElmComp
    selected_block: ParsedDgsBlockDefinition
    selected_element, selected_block = resolved_candidates[0]
    return selected_element, selected_block


# A structural ElmComp frame must not discard executable semantics.
def _validate_structural_root_definition(
        root_blkdef: ParsedDgsBlockDefinition,
) -> None:
    """Reject a root ``BlkDef`` that is not a purely structural frame.

    Root executable behavior belongs to exact ``pblk``/``pelm`` children.  The
    root shell therefore accepts only its input, output and internal signal
    declarations; every other runtime declaration must fail closed before any
    child is materialized.

    :param root_blkdef: Parsed definition selected by the exact root FID.
    :return: None.
    """
    if len(root_blkdef.unsupported_lines) > 0:
        unsupported_syntax: str = "; ".join(root_blkdef.unsupported_lines)
        raise UnsupportedDgsExpression(
            "DGS block contains unsupported source statements: "
            f"{unsupported_syntax}"
        )
    else:
        pass

    # A structural frame cannot own declarations or source statements that
    # the root shell would otherwise omit while assembling its exact children.
    has_runtime_declarations: bool = (
        len(root_blkdef.blkdef.states) > 0
        or len(root_blkdef.blkdef.params) > 0
        or len(root_blkdef.blkdef.upper_limit_params) > 0
        or len(root_blkdef.blkdef.lower_limit_params) > 0
    )
    has_parsed_runtime_semantics: bool = (
        len(root_blkdef.state_rhs) > 0
        or len(root_blkdef.algebraic_rhs) > 0
        or len(root_blkdef.init_rhs) > 0
        or len(root_blkdef.parameter_limits) > 0
        or len(root_blkdef.mode_dict) > 0
        or len(root_blkdef.procedural_logic) > 0
        or any(declaration.adapter == DgsEventAdapter.Switch for declaration in root_blkdef.event_declarations)
        or len(root_blkdef.deferred_assignment_logic) > 0
    )
    if (
            has_runtime_declarations
            or has_parsed_runtime_semantics
    ):
        raise UnsupportedDgsExpression(
            "DGS root BlkDef must be a purely structural frame without "
            "runtime declarations or source statements"
        )
    else:
        pass


def _parameter_entries_by_type_id(
        entries: Iterable[ElmCompInstanceEntry],
) -> Dict[str, ElmCompInstanceEntry]:
    """
    Build a unique instance lookup keyed by block-definition identifier.

    The values are read (and validated) only by the block that uses them, so an unbindable instance fails its
    consumer, not every block of the composite.

    :param entries: Direct instance entries extracted from one ElmComp.
    :return: The instance holding parameters, keyed by BlkDef identifier when the type appears only once.
    """
    parameter_values_by_type: Dict[str, ElmCompInstanceEntry] = dict()
    duplicated_type_ids: Set[str] = set()

    unambiguous_entries: List[ElmCompInstanceEntry] = (
        get_unambiguous_elmcomp_direct_instances(entries=entries)
    )
    entry: ElmCompInstanceEntry
    for entry in unambiguous_entries:
        # We only propagate values when one block type appears once inside the parent ElmComp.
        if entry.type_id is None or (len(entry.parameter_values) == 0 and len(entry.parameter_problems) == 0):
            pass
        else:
            if entry.type_id in parameter_values_by_type:
                duplicated_type_ids.add(entry.type_id)
            else:
                parameter_values_by_type[entry.type_id] = entry

    for type_id in duplicated_type_ids:
        parameter_values_by_type.pop(type_id, None)

    return parameter_values_by_type


class DgsLookupTable:
    """One PowerFactory ``array_``/``oarray_`` characteristic of an instance.

    :param x_points: Strictly increasing x values.
    :param y_points: Matching y values.
    """

    __slots__ = ("x_points", "y_points")

    def __init__(self, x_points: Sequence[float], y_points: Sequence[float]) -> None:
        """Store one characteristic.

        :param x_points: Strictly increasing x values.
        :param y_points: Matching y values.
        :return: None.
        """
        self.x_points: Tuple[float, ...] = tuple(x_points)
        self.y_points: Tuple[float, ...] = tuple(y_points)


class DgsLookupCall:
    """One DSL ``lapprox`` call awaiting the characteristic of its instance.

    :param placeholder: Variable standing for the call in the parsed equations.
    :param argument: Lookup input expression.
    :param table_name: Declared ``array_``/``oarray_`` parameter name.
    """

    __slots__ = ("placeholder", "argument", "table_name")

    def __init__(self, placeholder: Var, argument: Expr, table_name: str) -> None:
        """Store one pending call.

        :param placeholder: Variable standing for the call.
        :param argument: Lookup input expression.
        :param table_name: Declared characteristic parameter name.
        :return: None.
        """
        self.placeholder: Var = placeholder
        self.argument: Expr = argument
        self.table_name: str = table_name


def is_dgs_lookup_array_parameter(parameter_name: str) -> bool:
    """Tell whether a DSL parameter declares a one-dimensional characteristic.

    :param parameter_name: Declared parameter name.
    :return: ``True`` for ``array_`` (internal) and ``oarray_`` (IntMat) names.
    """
    return parameter_name.startswith("array_") or parameter_name.startswith("oarray_")


def build_dgs_lookup_table(rows: Sequence[Sequence[float | None]]) -> DgsLookupTable | None:
    """Build one characteristic from exported two-column point rows.

    :param rows: Point rows ``(x, y)``.
    :return: The characteristic, or ``None`` when a point is missing or malformed.
    """
    x_points: List[float] = list()
    y_points: List[float] = list()
    row: Sequence[float | None]
    for row in rows:
        if len(row) != 2 or row[0] is None or row[1] is None:
            return None
        else:
            x_points.append(float(row[0]))
            y_points.append(float(row[1]))
    # lapprox needs at least one segment over finite, nondecreasing x values with distinct endpoints.
    if (
            len(x_points) < 2
            or not all(math.isfinite(value) for value in x_points + y_points)
            or not all(x_points[i + 1] >= x_points[i] for i in range(len(x_points) - 1))
            or x_points[0] == x_points[-1]
    ):
        return None
    else:
        return DgsLookupTable(x_points=x_points, y_points=y_points)


def bind_elmdsl_parameter_values(
        element: ElmDsl,
        blkdef: BlkDef | None,
) -> Tuple[Dict[str, float | int | bool | str | complex | None], Tuple[str, ...], Tuple[str, ...]]:
    """Bind a DSL Model's values by name: ``params:i`` belongs to ``parameterNames:i``.

    The instance names its values; its definition (DgsDslInterface) says which scalars exist. A name the definition
    does not declare is ignored, as PowerFactory ignores it; a declared scalar without a named value, names and
    values of different length, or an inconsistent definition make the instance unbindable (consumers fail closed).

    :param element: DSL Model instance.
    :param blkdef: Its definition, when the export contains it.
    :return: Values by name, ignored names, and the problems that prevent binding.
    """
    names: List[str] = list(element.parameter_names)
    values: List[float | str | None] = list(element.params)
    problems: List[str] = list()
    ignored: Tuple[str, ...] = tuple()
    bound: Dict[str, float | int | bool | str | complex | None] = dict()
    if len(names) != len(values):
        problems.append(f"{len(values)} parameter values but {len(names)} parameter names {names}")
    elif blkdef is None:
        bound = dict(zip(names, values))
    else:
        interface: DgsDslInterface = blkdef.get_dsl_interface()
        problems.extend(f"BlkDef {blkdef.ID} ({blkdef.loc_name}): {problem}" for problem in interface.problems)
        ignored = tuple(name for name in names if name not in interface.scalars)
        missing: List[str] = sorted(interface.scalars - set(names))
        if len(missing) > 0:
            problems.append(f"no value named for the scalars {missing} declared by BlkDef {blkdef.ID} "
                            f"({blkdef.loc_name}); named: {names}")
        else:
            pass
        bound = dict((name, value) for name, value in zip(names, values) if name not in ignored)
    return bound, ignored, tuple(problems)


def get_elmdsl_lookup_tables(
        element: ElmDsl,
        blkdef: BlkDef | None,
        intmats: Iterable[IntMat],
) -> Dict[str, DgsLookupTable]:
    """Resolve the characteristics declared by one DSL model instance.

    PowerFactory stores ``array_K`` in the model's internal matrix, two
    adjacent columns per array in declaration order, with the point count in
    the left cell of row 0, and ``oarray_K`` in a child ``IntMat`` named ``K``
    (User Manual, chapter 30). A characteristic that cannot be read exactly is
    left out, so a call that needs it fails closed for its root.

    :param element: DSL model instance.
    :param blkdef: Its block definition, giving the declaration order.
    :param intmats: Every IntMat of the circuit.
    :return: Characteristics keyed by declared parameter name.
    """
    tables: Dict[str, DgsLookupTable] = dict()
    if blkdef is None:
        return tables
    else:
        pass
    internal_names: List[str] = list(name for name in blkdef.params if name.startswith("array_"))
    array_index: int
    array_name: str
    for array_index, array_name in enumerate(internal_names):
        x_column: int = 2 * array_index
        if len(element.matrix) == 0 or len(element.matrix[0]) < x_column + 2:
            pass
        else:
            raw_count: float | None = element.matrix[0][x_column]
            if (
                    raw_count is None
                    or not math.isfinite(raw_count)
                    or raw_count != int(raw_count)
                    or not 0 < int(raw_count) < len(element.matrix)
            ):
                pass
            else:
                table: DgsLookupTable | None = build_dgs_lookup_table(list(
                    (element.matrix[row_index][x_column], element.matrix[row_index][x_column + 1])
                    for row_index in range(1, int(raw_count) + 1)
                ))
                if table is None:
                    pass
                else:
                    tables[array_name] = table
    # Native PowerFactory 24.0.2 exports confirm the declaration-order column
    # rule for distinct arrays: each pair states its own point count in row 0,
    # and a protection's HVRT pair precedes its LVRT pair as declared.
    children_by_name: Dict[str, List[IntMat]] = dict()
    intmat: IntMat
    for intmat in intmats:
        if normalize_dgs_pointer_id(intmat.fold_id) == element.ID:
            children_by_name.setdefault(intmat.loc_name, list()).append(intmat)
        else:
            pass
    for array_name in blkdef.params:
        if array_name.startswith("oarray_"):
            matches: List[IntMat] = children_by_name.get(array_name[len("oarray_"):], list())
            if len(matches) == 1:
                external_table: DgsLookupTable | None = build_dgs_lookup_table(matches[0].matrix)
                if external_table is None:
                    pass
                else:
                    tables[array_name] = external_table
            else:
                pass
        else:
            pass
    return tables


def expand_dgs_lookup_calls(
        parsed: ParsedDgsBlockDefinition,
        lookup_tables: Dict[str, DgsLookupTable] | None,
        var_mapping: Dict[Var | Const | str, Expr | Const],
) -> Dict[Var, Const]:
    """Replace each pending ``lapprox`` call by the catalog lookup expression.

    The points become runtime parameters of this instance, exactly as in the
    catalog "Lookup array" templates, and the call holds the end values outside
    the table as PowerFactory's ``lapprox`` does.

    :param parsed: Parsed definition holding the pending calls.
    :param lookup_tables: Characteristics of this instance by parameter name.
    :param var_mapping: Parsed-to-runtime substitution, extended in place.
    :return: Point parameters with their values.
    """
    point_values: Dict[Var, Const] = dict()
    lookup_call: DgsLookupCall
    for lookup_call in parsed.lookup_calls.values():
        table: DgsLookupTable | None = None
        if lookup_tables is not None:
            table = lookup_tables.get(lookup_call.table_name, None)
        else:
            pass
        if table is None:
            raise UnsupportedDgsExpression(
                f"Characteristic {lookup_call.table_name} of {parsed.blkdef.loc_name} is not available"
            )
        else:
            pass
        x_vars: List[Var] = list()
        y_vars: List[Var] = list()
        point_index: int
        for point_index in range(len(table.x_points)):
            x_var: Var = Var(name=f"{lookup_call.placeholder.name}__x{point_index + 1}")
            y_var: Var = Var(name=f"{lookup_call.placeholder.name}__y{point_index + 1}")
            point_values[x_var] = Const(table.x_points[point_index], name=x_var.name)
            point_values[y_var] = Const(table.y_points[point_index], name=y_var.name)
            x_vars.append(x_var)
            y_vars.append(y_var)
        if any(right == left for left, right in zip(table.x_points, table.x_points[1:])):
            # Native lapprox permits jumps at repeated knots; the shared
            # editable-table builder requires strictly increasing coordinates.
            lookup_expr = linear_lookup_expression(
                lookup_call.argument.subs(var_mapping),
                list(map(list, zip(table.x_points, table.y_points))))
        else:
            lookup_expr = build_clipped_lookup_expression(
                yi_var=lookup_call.argument.subs(var_mapping), x_vars=x_vars, y_vars=y_vars)
        var_mapping[lookup_call.placeholder] = lookup_expr
        var_mapping[lookup_call.placeholder.name] = lookup_expr
    return point_values


def reference_parameter_bindings(reference: BlkRef, parsed_child: ParsedDgsBlockDefinition) -> List[Tuple[str, str]]:
    """Pair a Block Reference's bindings with its type's declared parameters, by position and in equal number.

    PowerFactory 2025 User Manual, section 30.6.1.2, page 799: the Parameters, Upper Limitation and Lower Limitation
    fields of a Block Reference must match the order and number of the declared parameters of the referenced DSL
    Model Type. Any other count cannot be paired by position, so the root fails closed.

    :param reference: Graphical child reference owning ``sParams``, ``sUpLimPar`` and ``sLowLimPar``.
    :param parsed_child: Parsed definition referenced by ``reference``.
    :return: Pairs of child parameter name and raw binding: parameters, then upper and lower limitation.
    """
    interface: DgsDslInterface = parsed_child.blkdef.get_dsl_interface()
    pairs: List[Tuple[str, str]] = list()
    field: str
    names: Tuple[str, ...]
    bindings: List[str]
    for field, names, bindings in (("Parameters", interface.declared_parameters, reference.params),
                                   ("Upper Limitation", interface.upper_limit_parameters,
                                    reference.upper_limit_params),
                                   ("Lower Limitation", interface.lower_limit_parameters,
                                    reference.lower_limit_params)):
        if len(bindings) == len(names):
            pairs.extend(zip(names, bindings))
        else:
            raise ValueError(
                f"BlkRef {reference.ID} ({reference.cdisName}) binds {len(bindings)} {field} values {bindings} but "
                f"BlkDef {parsed_child.blkdef.ID} ({parsed_child.blkdef.loc_name}) declares {len(names)}: "
                f"{list(names)}")
    return pairs


def bind_graphical_reference_lookup_tables(
        reference: BlkRef,
        parsed_child: ParsedDgsBlockDefinition,
        root_lookup_tables: Dict[str, DgsLookupTable],
) -> Dict[str, DgsLookupTable]:
    """Pass the enclosing block's characteristics to one graphical child.

    ``BlkRef.sParams`` binds each child parameter to an expression of the
    enclosing block; for a characteristic it names the enclosing parameter.

    :param reference: Graphical child reference owning ``sParams``.
    :param parsed_child: Parsed definition referenced by ``reference``.
    :param root_lookup_tables: Characteristics of the enclosing instance.
    :return: Characteristics of the child keyed by its own parameter names.
    """
    tables: Dict[str, DgsLookupTable] = dict()
    parameter_name: str
    raw_binding: str
    for parameter_name, raw_binding in reference_parameter_bindings(reference, parsed_child):
        bound_table: DgsLookupTable | None = root_lookup_tables.get(raw_binding.strip(), None)
        if is_dgs_lookup_array_parameter(parameter_name) and bound_table is not None:
            tables[parameter_name] = bound_table
        else:
            pass
    return tables


def resolve_graphical_child_lookup_tables(
        reference: BlkRef,
        parsed_child: ParsedDgsBlockDefinition,
        instance_entry: ElmCompInstanceEntry | None,
        root_lookup_tables: Dict[str, DgsLookupTable],
) -> Dict[str, DgsLookupTable]:
    """Choose the characteristics of one graphical macro child.

    As for scalar parameters, the ``sParams`` binding of this exact occurrence
    takes precedence over an optional nested instance.

    :param reference: Graphical child reference owning ``sParams``.
    :param parsed_child: Parsed definition referenced by ``reference``.
    :param instance_entry: Nested DSL instance of the child, if any.
    :param root_lookup_tables: Characteristics of the enclosing instance.
    :return: Characteristics of the child keyed by its own parameter names.
    """
    tables: Dict[str, DgsLookupTable] = dict()
    if instance_entry is not None:
        tables.update(instance_entry.lookup_tables)
    else:
        pass
    tables.update(bind_graphical_reference_lookup_tables(
        reference=reference,
        parsed_child=parsed_child,
        root_lookup_tables=root_lookup_tables,
    ))
    return tables


def _graphical_host_scope(
    host: ParsedDgsBlockDefinition,
    host_block: Block,
    host_parameter_vars: Dict[str, Var],
    initialization: DgsGraphicalInitialization | None = None,
) -> Dict[str, Var]:
    """Return the names a macro occurrence reads from its calling block.

    PowerFactory substitutes the macro code into the calling model (User Manual
    30.4.10.1), so an undeclared macro name is an input or a parameter of the
    caller. Declared intermediates of that exact caller are also in scope.
    Outputs stay out: their producer is resolved only after the
    children are built. A name that is both input and parameter stays out
    too, so the macro fails closed.

    :param host: Parsed definition of the calling block.
    :param host_block: Materialized calling block.
    :param host_parameter_vars: Runtime parameters of the calling block by DGS name.
    :return: Calling-block variables keyed by their DGS names.
    """
    input_names: Set[str] = set(
        host.blkdef.inputs
        + host.blkdef.upper_limit_inputs
        + host.blkdef.lower_limit_inputs
    )
    scope: Dict[str, Var] = {
        variable.name: variable
        for variable in host_block.in_vars
        if variable.name in input_names
    }
    # Macros are lexical substitutions and can read a declared intermediate
    # computed by their caller, such as IEEET3's Ki1. Never borrow a sibling's
    # same-name signal or invent a missing variable.
    for name in host.blkdef.internals:
        parsed_variable = host.symbol_table.get(name)
        if parsed_variable is not None:
            matches = _find_block_vars_by_name(host_block, parsed_variable.name)
            if len(matches) == 1:
                scope[name] = matches[0]
            elif not matches and initialization is not None:
                variable = initialization.symbols.get(id(host_block), {}).get(name)
                if variable is not None:
                    scope[name] = variable
    ambiguous: Set[str] = set(scope).intersection(host_parameter_vars)
    scope.update(host_parameter_vars)
    name: str
    for name in ambiguous:
        del scope[name]
    return scope


def _bind_graphical_reference_parameters(
    reference: BlkRef,
    parsed_child: ParsedDgsBlockDefinition,
    child_block: Block,
    root_parameter_vars: Dict[str, Var],
) -> None:
    """Apply the parameter expressions stored directly on one ``BlkRef``.

    PowerFactory graphical macros put child parameter bindings in
    ``BlkRef.sParams``.  A token can be a number or the name of a parameter on
    the enclosing block.  These bindings take precedence over an optional
    nested ``ElmDsl`` instance because they describe this exact graphical
    occurrence of the child.

    :param reference: Graphical child reference owning ``sParams``.
    :param parsed_child: Parsed definition referenced by ``reference``.
    :param child_block: Materialized child updated in place.
    :param root_parameter_vars: Runtime parameters of the enclosing block,
        keyed by their raw DGS names.
    :return: None.
    """
    child_parameter_vars: Dict[str, Var] = {
        parameter_var.name.rsplit("__", 1)[-1]: parameter_var
        for parameter_var in child_block.event_dict.keys()
    }
    declared_bindings: List[Tuple[str, str]] = reference_parameter_bindings(reference, parsed_child)

    parameter_name: str
    raw_binding: str
    for parameter_name, raw_binding in declared_bindings:
        if is_dgs_lookup_array_parameter(parameter_name):
            # Characteristics are bound as tables before the child is built.
            continue
        child_parameter_var: Var | None = child_parameter_vars.get(
            parameter_name,
            None,
        )
        if child_parameter_var is None:
            raise ValueError(
                "Graphical BlkRef parameter is absent from the referenced "
                f"runtime block: {reference.ID}.{parameter_name}"
            )

        normalized_binding: str = raw_binding.strip()
        root_parameter_var: Var | None = root_parameter_vars.get(
            normalized_binding,
            None,
        )
        if root_parameter_var is not None:
            child_block.event_dict[child_parameter_var] = root_parameter_var
            continue

        try:
            numeric_binding: float = float(normalized_binding.replace(",", "."))
        except ValueError as exc:
            raise ValueError(
                "Graphical BlkRef parameter binding cannot be resolved: "
                f"{reference.ID}.{parameter_name}={raw_binding!r}"
            ) from exc
        child_block.event_dict[child_parameter_var] = Const(numeric_binding)


def _find_block_vars_by_name(block: Block, name: str) -> List[Var]:
    """Find the runtime variables of a block, with its descendants, carrying a name.

    :param block: Materialized block.
    :param name: Exact runtime variable name.
    :return: Matching variables with distinct UIDs.
    """
    vars_by_uid: Dict[int, Var] = dict()
    _collect_block_vars_recursive(block, vars_by_uid, dict())
    return list(var for var in vars_by_uid.values() if var.name == name)


def _get_block_computed_uids(block: Block) -> Set[int]:
    """Collect the UIDs a block computes with its own runtime equations.

    :param block: Materialized block.
    :return: State and algebraic variable UIDs.
    """
    return set(var.uid for collection in (block.state_vars, block.algebraic_vars) for var in collection)


def _has_graphical_initialization(block: Block, variable: Var,
                                  initialization: DgsGraphicalInitialization | None) -> bool:
    """Read initialization ownership without prematurely materializing init_eqs.

    :param block: Exact instance that may own an initial condition.
    :param variable: Instance variable being bound.
    :param initialization: Pending conditions, or None for materialized callers.
    :return: Whether this instance initializes the variable.
    """
    if variable in block.init_eqs or variable in block.diff_init_eqs or variable in block.event_dict:
        return True
    elif initialization is not None:
        return any(target.uid == variable.uid for owner, conditions in initialization.pending
                   if owner is block for target, expression in conditions)
    else:
        return False


def bind_graphical_reference_internals(
    reference: BlkRef,
    parsed_child: ParsedDgsBlockDefinition,
    child_block: Block,
    parsed_parent: ParsedDgsBlockDefinition,
    parent_block: Block,
    initialization: DgsGraphicalInitialization | None = None,
    child_path: Tuple[str, ...] | None = None,
) -> None:
    """Identify child internals with the enclosing variables named on ``BlkRef``.

    PowerFactory graphical macros list in ``BlkRef.sIntern`` one enclosing
    variable name per internal of the referenced definition, in its declared
    order. Both names denote one variable, computed by either side: a REEC_C
    ``inc(Vref)`` feeds its ``Vref0_select`` child, while an SVS undervoltage
    trip child computes the ``uv1`` its enclosing block initialises.

    A name absent from the runtime equations of either side has nothing to
    share and is left as it is. Every other conflict fails closed.

    :param reference: Graphical child reference owning ``sIntern``.
    :param parsed_child: Parsed definition referenced by ``reference``.
    :param child_block: Materialized child updated in place.
    :param parsed_parent: Parsed enclosing definition.
    :param parent_block: Materialized enclosing block updated in place.
    :param initialization: Shared pending symbolic conditions during graphical assembly.
    :param child_path: Exact occurrence whose aliases the central map resolved.
    :return: None.
    """
    pairs: Tuple[Tuple[str, str], ...]
    if initialization is not None and initialization.bindings is not None and child_path is not None:
        pairs = initialization.bindings.reference_alias_pairs(child_path, DgsRelationKind.INTERNAL_ALIAS)
    else:
        pairs = get_reference_alias_pairs(reference, parsed_child.blkdef, DgsVariableCategory.INTERNAL)

    # Each token names a different variable, so one snapshot of the computed
    # variables of both sides is valid for the whole reference.
    child_computed_uids: Set[int] = _get_block_computed_uids(block=child_block)
    parent_computed_uids: Set[int] = _get_block_computed_uids(block=parent_block)
    parent_port_uids: Set[int] = set(var.uid for var in list(parent_block.in_vars) + list(parent_block.out_vars))
    child_internal_name: str
    parent_name: str
    for child_internal_name, parent_name in pairs:
        binding_label: str = f"{reference.ID}.{child_internal_name.strip()}={parent_name.strip()}"
        parsed_child_var: Var | None = parsed_child.symbol_table.get(child_internal_name.strip(), None)
        parsed_parent_var: Var | None = parsed_parent.symbol_table.get(parent_name.strip(), None)
        if parsed_child_var is None or parsed_parent_var is None:
            continue
        else:
            pass
        child_matches: List[Var]
        parent_matches: List[Var]
        if initialization is None:
            child_matches = _find_block_vars_by_name(block=child_block, name=parsed_child_var.name)
            parent_matches = _find_block_vars_by_name(block=parent_block, name=parsed_parent_var.name)
        else:
            # Raw aliases are scoped by the exact BlkRef, not by globally unique labels.
            child_symbol: Var | None = initialization.symbols[id(child_block)].get(child_internal_name.strip(), None)
            parent_symbol: Var | None = initialization.symbols[id(parent_block)].get(parent_name.strip(), None)
            child_matches = list() if child_symbol is None else list((child_symbol,))
            parent_matches = list() if parent_symbol is None else list((parent_symbol,))
        if len(child_matches) > 1 or len(parent_matches) > 1:
            raise ValueError(f"Graphical BlkRef internal binding is ambiguous: {binding_label}")
        elif len(child_matches) == 0 or len(parent_matches) == 0:
            continue
        else:
            pass
        child_var: Var = child_matches[0]
        parent_var: Var = parent_matches[0]
        if child_var.uid == parent_var.uid:
            continue
        elif parent_var.uid in parent_port_uids:
            # Ports are bound by cables; rebinding one here would bypass the
            # resolved macro outputs.
            raise ValueError(f"Graphical BlkRef internal names an enclosing port: {binding_label}")
        else:
            pass

        child_computes: bool = child_var.uid in child_computed_uids
        parent_computes: bool = parent_var.uid in parent_computed_uids
        child_initializes: bool = _has_graphical_initialization(child_block, child_var, initialization)
        parent_initializes: bool = _has_graphical_initialization(parent_block, parent_var, initialization)
        if child_computes and parent_computes:
            raise ValueError(
                "Graphical BlkRef internal is computed by both the child and "
                f"the enclosing block: {binding_label}"
            )
        elif child_initializes and parent_initializes:
            raise ValueError(
                "Graphical BlkRef internal is initialized by both the child "
                f"and the enclosing block: {binding_label}"
            )
        elif child_computes:
            # An enclosing ``inc()`` of a child-computed internal is its
            # initial value, not a second runtime parameter.
            parent_initial_value: Expr | Const | None = parent_block.event_dict.pop(parent_var, None)
            if initialization is None:
                parent_block.update_model(parent_var, child_var)
            else:
                initialization.connect(parent_var, child_var)
            if parent_initial_value is None:
                pass
            else:
                if initialization is None:
                    parent_block.init_eqs[child_var] = parent_initial_value
                else:
                    initialization.pending.append((parent_block, list(((child_var, parent_initial_value),))))
        elif parent_computes and child_initializes:
            raise ValueError(
                "Graphical BlkRef internal is initialized by the child but "
                f"computed by the enclosing block: {binding_label}"
            )
        else:
            if initialization is None:
                child_block.update_model(child_var, parent_var)
            else:
                initialization.connect(child_var, parent_var)


def bind_graphical_reference_states(
    reference: BlkRef,
    parsed_child: ParsedDgsBlockDefinition,
    child_block: Block,
    parsed_parent: ParsedDgsBlockDefinition,
    parent_block: Block,
    initialization: DgsGraphicalInitialization | None = None,
    child_path: Tuple[str, ...] | None = None,
) -> None:
    """Identify child states with the enclosing states named on ``BlkRef``.

    PowerFactory graphical macros list in ``BlkRef.sStates`` one enclosing
    state name per state of the referenced definition, in its declared order.
    The enclosing macro declares the state and its ``inc()``, while the child
    integrates it: REGC_C initialises ``xp`` with
    ``inc(xp)=selfix(RateFlag>0.5,Ipcmd*Vt,Ipcmd)`` and its ``[{1/(1+sT)}]``
    child integrates it as ``x``. The enclosing ``inc()`` becomes the initial
    value of the child state.

    A name absent from the runtime of either side has nothing to share and is
    left as it is. Every other conflict fails closed.

    :param reference: Graphical child reference owning ``sStates``.
    :param parsed_child: Parsed definition referenced by ``reference``.
    :param child_block: Materialized child updated in place.
    :param parsed_parent: Parsed enclosing definition.
    :param parent_block: Materialized enclosing block updated in place.
    :param initialization: Shared pending symbolic conditions during graphical assembly.
    :param child_path: Exact occurrence whose aliases the central map resolved.
    :return: None.
    """
    pairs: Tuple[Tuple[str, str], ...]
    if initialization is not None and initialization.bindings is not None and child_path is not None:
        pairs = initialization.bindings.reference_alias_pairs(child_path, DgsRelationKind.STATE_ALIAS)
    else:
        pairs = get_reference_alias_pairs(reference, parsed_child.blkdef, DgsVariableCategory.STATE)

    child_state_uids: Set[int] = set(var.uid for owner in child_block.get_all_blocks() for var in owner.state_vars)
    parent_computed_uids: Set[int] = _get_block_computed_uids(block=parent_block)
    parent_port_uids: Set[int] = set(var.uid for var in list(parent_block.in_vars) + list(parent_block.out_vars))
    child_state_name: str
    parent_name: str
    for child_state_name, parent_name in pairs:
        binding_label: str = f"{reference.ID}.{child_state_name.strip()}={parent_name.strip()}"
        parsed_child_var: Var | None = parsed_child.symbol_table.get(child_state_name.strip(), None)
        parsed_parent_var: Var | None = parsed_parent.symbol_table.get(parent_name.strip(), None)
        if parsed_child_var is None or parsed_parent_var is None:
            continue
        else:
            pass
        child_matches: List[Var]
        parent_matches: List[Var]
        if initialization is None:
            child_matches = _find_block_vars_by_name(block=child_block, name=parsed_child_var.name)
            parent_matches = _find_block_vars_by_name(block=parent_block, name=parsed_parent_var.name)
        else:
            # Raw aliases are scoped by the exact BlkRef, not by globally unique labels.
            child_symbol: Var | None = initialization.symbols[id(child_block)].get(child_state_name.strip(), None)
            parent_symbol: Var | None = initialization.symbols[id(parent_block)].get(parent_name.strip(), None)
            child_matches = list() if child_symbol is None else list((child_symbol,))
            parent_matches = list() if parent_symbol is None else list((parent_symbol,))
        if len(child_matches) > 1 or len(parent_matches) > 1:
            raise ValueError(f"Graphical BlkRef state binding is ambiguous: {binding_label}")
        elif len(child_matches) == 0 or len(parent_matches) == 0:
            continue
        else:
            pass
        child_var: Var = child_matches[0]
        parent_var: Var = parent_matches[0]
        if child_var.uid == parent_var.uid:
            continue
        elif child_var.uid not in child_state_uids:
            # Only the referenced definition's own states are bound; a state
            # owned by a nested child of a macro child fails closed as well.
            raise ValueError(f"Graphical BlkRef state names a child variable that is not a state: {binding_label}")
        elif parent_var.uid in parent_port_uids:
            raise ValueError(f"Graphical BlkRef state names an enclosing port: {binding_label}")
        elif parent_var.uid in parent_computed_uids:
            raise ValueError(
                "Graphical BlkRef state is integrated by the child but computed "
                f"by the enclosing block: {binding_label}"
            )
        elif parent_var in parent_block.event_dict:
            raise ValueError(f"Graphical BlkRef state names an enclosing parameter: {binding_label}")
        elif _has_graphical_initialization(parent_block, parent_var, initialization) and _has_graphical_initialization(
                child_block, child_var, initialization):
            raise ValueError(
                "Graphical BlkRef state is initialized by both the child and "
                f"the enclosing block: {binding_label}"
            )
        else:
            pass

        if initialization is not None:
            previous: Var | None
            previous, _ = initialization.factory.find_var_conn_upstream(parent_var)
            if previous is not None and previous.uid != child_var.uid:
                raise ValueError(f"Ambiguous state alias '{parent_name}' in BlkRef {reference.ID}")
            else:
                initialization.connect(parent_var, child_var)
        else:
            # update_model re-keys initial values by object identity, while the
            # enclosing inc() may be keyed by another object with the same UID, so
            # each initial value is moved by UID and its own reference rewritten.
            # update_model also rebuilds both dictionaries, so they are read back
            # by name afterwards.
            initial_values: Tuple[Dict[Var, Expr], Dict[Var, Expr]] = (
                parent_block.init_eqs, parent_block.diff_init_eqs)
            moved_values: List[Expr | Const | None] = list(
                values.pop(parent_var, None) for values in initial_values)
            parent_block.update_model(parent_var, child_var)
            updated_values: Tuple[Dict[Var, Expr], Dict[Var, Expr]] = (
                parent_block.init_eqs, parent_block.diff_init_eqs)
            values: Dict[Var, Expr]
            moved_value: Expr | Const | None
            for values, moved_value in zip(updated_values, moved_values):
                if moved_value is None:
                    pass
                else:
                    values[child_var] = moved_value.subs({parent_var: child_var})
            _initialize_circular_state_at_equilibrium(child_block=child_block, child_var=child_var,
                                                      parent_block=parent_block)


def _initialize_circular_state_at_equilibrium(child_block: Block, child_var: Var, parent_block: Block) -> None:
    """Start a bound child state at its own equilibrium when its ``inc()`` is circular.

    The enclosing ``inc()`` may name a signal the child computes from that very
    state: REGC_C ``vol_stator_voltage_REGC_C`` declares
    ``inc(x_lpf_d)=ur_ref`` while its bypassable lag computes
    ``ur_ref = select(is_not_blocked,x,yi)``, so the declared value is the state
    itself. A lag then starts where its own equation is at rest, ``x = yi``, as
    the REGC ElmGenstat adapter does for the protected export. An integrator,
    a non-affine state or one without a symbolic derivative keeps the declared
    value.

    :param child_block: Child that integrates ``child_var``.
    :param child_var: Child state bound to the enclosing state.
    :param parent_block: Enclosing block owning the initial value, updated in place.
    :return: None.
    """
    initial_value: Expr | Const | None = parent_block.init_eqs.get(child_var, None)
    if not isinstance(initial_value, Expr):
        return
    else:
        pass

    feedback_uids: Set[int] = set(
        var.uid for var, eq in zip(child_block.algebraic_vars, child_block.algebraic_eqs)
        if any(dependency.uid == child_var.uid for dependency in eq.get_vars())
    )
    if not any(var.uid in feedback_uids for var in initial_value.get_vars()):
        return
    else:
        pass

    state_eq: Expr = child_block.state_eqs[[var.uid for var in child_block.state_vars].index(child_var.uid)]
    try:
        slope: Expr = state_eq.diff(child_var).simplify()
    except ValueError:
        # A function without a symbolic derivative is treated as non-affine.
        return
    if (any(var.uid == child_var.uid for var in slope.get_vars())
            or (isinstance(slope, Const) and slope.value == 0.0)):
        # An integrator (PI, 1/sT) has no rest point of its own: equilibrium
        # fixes its input, and its output is seeded from outside the child.
        return
    else:
        pass
    # A slope that vanishes only at runtime (a bypassed lag with T=0) has no
    # rest point either; the declared value would close the cycle again, so
    # the division only stays finite there.
    equilibrium: Expr = safe_divide(-state_eq.subs({child_var: Const(0.0)}), slope, Const(1.0)).simplify()
    if any(var.uid in feedback_uids for var in equilibrium.get_vars()):
        # The root still reads a variable the state feeds, so it would close
        # the same cycle; the declared value is kept.
        return
    else:
        parent_block.init_eqs[child_var] = equilibrium


def _resolve_deferred_dgs_state_events(
        parsed: ParsedDgsBlockDefinition, reference: BlkRef | None,
        symbol_table: Dict[str, Var], var_mapping: Dict[Var | Const | str, Expr | Const],
) -> List[ResetOnRisingEdgeLogic]:
    """Resolve event destinations only through this reference's ordered states.

    :param parsed: Shared definition retaining unresolved event declarations.
    :param reference: Exact graphical occurrence supplying sStates aliases.
    :param symbol_table: Newly materialized variables owned by this occurrence.
    :param var_mapping: Definition-to-instance symbolic substitutions.
    :return: Executable assignments targeting canonical local state UIDs.
    """
    resolved: List[ResetOnRisingEdgeLogic] = list()
    if len(parsed.deferred_assignment_logic) == 0:
        return resolved
    elif reference is None:
        raise UnsupportedDgsExpression(
            f"Unresolved local event destination in {parsed.blkdef.loc_name}: "
            "an exact BlkRef state binding is required")
    elif reference.typ_id != parsed.blkdef.ID:
        raise ValueError(f"State event reference {reference.ID} belongs to another BlkDef")
    elif len(reference.states) != len(parsed.blkdef.states):
        raise ValueError(f"State event reference {reference.ID} has an incomplete sStates binding")
    else:
        pass
    aliases: Dict[str, str] = dict()
    alias: str
    local_name: str
    for alias, local_name in zip(reference.states, parsed.blkdef.states):
        if alias in aliases:
            raise ValueError(f"State event reference {reference.ID} has an ambiguous state alias '{alias}'")
        else:
            aliases[alias] = local_name
    declaration: ResetOnRisingEdgeLogic
    for declaration in parsed.deferred_assignment_logic:
        target_name: str | None = aliases.get(declaration.target_var_name, None)
        if target_name is None:
            raise UnsupportedDgsExpression(
                f"Unknown local event destination '{declaration.target_var_name}' "
                f"in BlkRef {reference.ID}: no matching sStates alias")
        elif target_name not in parsed.state_rhs:
            raise UnsupportedDgsExpression(
                f"State event destination '{target_name}' has no executable state in BlkRef {reference.ID}")
        else:
            target: Var = symbol_table[target_name]
            resolved.append(ResetOnRisingEdgeLogic(
                target_var_name=target.name, target_var_uid=target.uid,
                reset_expr=_comparison_to_expr(declaration.reset_expr).subs(var_mapping),
                value_expr=_comparison_to_expr(declaration.value_expr).subs(var_mapping),
                name=declaration.name, accepted_boundary_only=declaration.accepted_boundary_only,
                forced_event_time=declaration.forced_event_time,
            ))
    return resolved


def _get_dgs_startup_parameter_uids(owners: Sequence[Block]) -> Set[int]:
    """Find retained scalar parameters that do not depend on RMS unknowns.

    :param owners: Wired blocks owning parameters, aliases and simulation variables.
    :returns: Effective UIDs with a numerical value sourced from instance parameters.
    """
    # A wired parameter can be represented as an event-dictionary alias. Resolve
    # its dependency chain, but never mistake a state, equation or mode for a parameter.
    runtime_uids: Set[int] = set()
    sources: Dict[int, Expr] = dict()
    known: Set[int] = set()
    for owner in owners:
        for collection in (owner.state_vars, owner.diff_vars, owner.algebraic_vars, owner.mode_dict):
            runtime_uids.update(variable.uid for variable in collection)
        for variable, value in owner.event_dict.items():
            sources[variable.uid] = value
    pending: Dict[int, Set[int]] = dict()
    for uid, value in sources.items():
        if uid not in runtime_uids:
            if isinstance(value, Const):
                if isinstance(value.value, (int, float)):
                    known.add(uid)
                else:
                    pass
            else:
                pending[uid] = set(variable.uid for variable in value.get_vars())
        else:
            pass
    # Only admit aliases once every source is known; cycles and unresolved
    # or state-dependent bounds keep their previous initialization behavior.
    resolved: Set[int] = set(uid for uid, deps in pending.items() if deps <= known)
    while resolved:
        known.update(resolved)
        for uid in resolved:
            del pending[uid]
        resolved = set(uid for uid, deps in pending.items() if deps <= known)
    return known


def _project_dgs_startup_seed(state: Var, seed: Expr, lower: Expr, upper: Expr, parameter_uids: Set[int]) -> Expr:
    """Clip an explicit state seed when both bounds are independent of simulation unknowns.

    :param state: Wired state whose initialization expression is being processed.
    :param seed: Declared source startup expression for the integral state.
    :param lower: Instance lower bound used in the runtime normal cone.
    :param upper: Instance upper bound used in the runtime normal cone.
    :param parameter_uids: Effective UIDs of established startup parameters.
    :returns: Seed constrained to the closed interval, or the original seed for unresolved bounds.
    """
    # Clipping an implicit RHS changes its roots instead of clipping the seed.
    if (all(variable.uid in parameter_uids for bound in (lower, upper) for variable in bound.get_vars())
            and all(variable.uid != state.uid for variable in seed.get_vars())):
        # Select the actual endpoint. Arithmetic saturation can round slightly outside it.
        return Func2('min', Func2('max', seed, lower), upper)
    else:
        return seed


def _build_dgs_connection_sources(factory: VarFactory) -> Dict[int, int]:
    """Invert the factory connection graph into one source per substituted variable.

    The factory stores each edge under its incoming (source) variable. Walking
    a connected chain upstream needs the opposite direction, so the map is
    built once for the whole materialization instead of scanning the graph at
    every step.

    :param factory: Assembly factory holding every applied connection.
    :return: Stable identity of the source keyed by the stable identity of its substituted target.
    """
    sources_by_target: Dict[int, int] = dict()
    source_non_mutable_uid: int
    connections: List[Connection]
    connection: Connection
    for source_non_mutable_uid, connections in factory.get_connections_dict().items():
        for connection in connections:
            # Keep the first registered source, matching the upstream walk of
            # VarFactory.get_connection_source_non_mutable_uid().
            if connection.non_mutable_uid in sources_by_target:
                pass
            else:
                sources_by_target[connection.non_mutable_uid] = source_non_mutable_uid
    return sources_by_target


def _find_dgs_connection_root(non_mutable_uid: int, sources_by_target: Dict[int, int]) -> Tuple[int, int]:
    """Locate the uppermost variable of a connected chain and the distance to it.

    The root is the only variable of the chain whose identity was never
    substituted. Its distance orders competing inc() declarations: the
    smaller the distance, the higher the declaring variable sits in the chain.

    :param non_mutable_uid: Stable identity of the variable carrying an inc().
    :param sources_by_target: Inverted connection graph from _build_dgs_connection_sources().
    :return: Stable identity of the chain root and number of edges from the variable up to it.
    """
    current: int = non_mutable_uid
    depth: int = 0
    visited: Set[int] = set()
    source: int | None = sources_by_target.get(current, None)
    # A malformed cycle has no unique root; stopping at the first repeated
    # identity keeps the walk finite, as in the factory's own upstream walk.
    while source is not None and current not in visited:
        visited.add(current)
        current = source
        depth += 1
        source = sources_by_target.get(current, None)
    return current, depth


class DgsGraphicalInitialization:
    """Keep instance initialization expressions pending until wiring is complete."""

    __slots__ = ("factory", "pending", "symbols", "held_candidates", "held_inputs", "bindings", "event_sources",
                 "limited_states")

    def __init__(self, connection_map: DgsDynamicConnectionMap | None = None,
                 instance_path: Tuple[str, ...] = tuple()) -> None:
        """Allocate transient assembly state.

        :param connection_map: Optional source identities for parser-built assemblies.
        :param instance_path: Source root owned by this assembly.
        :return: None.
        """
        self.factory: VarFactory = VarFactory()
        self.event_sources: List[DgsEventSource] = list()
        self.bindings: DgsVariableBindings | None
        if connection_map is None:
            self.bindings = None
        else:
            self.bindings = DgsVariableBindings(connection_map, self.factory, instance_path)
        self.pending: List[Tuple[Block, List[Tuple[Var, Expr]]]] = list()
        self.limited_states: List[Tuple[Var, Expr, Expr]] = list()
        self.symbols: Dict[int, Dict[str, Var]] = dict()
        self.held_candidates: Set[int] = set()
        # Slot-omitted inputs already held in event_dict, by stable identity.
        self.held_inputs: Dict[int, Var] = dict()

    def connect(self, target: Var, source: Var) -> None:
        """Align existing symbolic objects through the ordinary factory graph.

        :param target: Provisional alias receiving the executable identity.
        :param source: Executable variable providing that identity.
        :return: None.
        """
        # These are the actual objects referenced by pending expressions, rather
        # than newly allocated copies with the same identity.
        variable: Var
        for variable in (target, source):
            self.factory.get_vars_dict()[variable.non_mutable_uid] = variable
        self.factory.add_connection(var_to_subs=target, incoming_var=source)

    def materialize(self, root: Block) -> None:
        """Build initialization dictionaries only after every alias is wired.

        :param root: Completed hierarchy including graphical arithmetic blocks.
        :return: None.
        """
        owner: Block
        conditions: List[Tuple[Var, Expr]]
        variable: Var
        expression: Expr
        canonical_variables: Dict[int, Var] = dict()
        collection: List[Var]
        held_helpers: List[Var] = list()
        # Reuse executable objects, not only their effective UIDs: later template
        # duplication allocates variables by their stable identities.
        owners: List[Block] = root.get_all_blocks()
        for owner in owners:
            for collection in (owner.state_vars, owner.algebraic_vars, owner.diff_vars):
                for variable in collection:
                    canonical_variables[variable.uid] = variable
        for owner in owners:
            for collection in (owner.in_vars, owner.out_vars, list(owner.event_dict), list(owner.mode_dict)):
                for variable in collection:
                    canonical_variables.setdefault(variable.uid, variable)
        # Retained inputs own their runtime values. Structural frame aliases may
        # share their effective UID while keeping a different stable identity;
        # using those aliases in inc() expressions would split the signal when
        # the structural declaration is removed and the template is duplicated.
        for variable in self.held_inputs.values():
            canonical_variables[variable.uid] = variable
        # The limiter can live in a child whose state seed is declared by its parent.
        # Index bounds by the wired state UID, not its provisional instance UID.
        limits_by_uid: Dict[int, Tuple[Expr, Expr]] = dict(
            (state.uid, (lower, upper)) for state, lower, upper in self.limited_states)
        parameter_uids: Set[int] = _get_dgs_startup_parameter_uids(owners) if limits_by_uid else set()
        # Connected variables share one effective UID, so an inc() declared by
        # several models of one chain (e.g. producer output and consumer input)
        # would seed one signal more than once. Only the inc() of the uppermost
        # declaring variable of each chain is kept, keyed by the chain root.
        sources_by_target: Dict[int, int] = _build_dgs_connection_sources(self.factory)
        selected_conditions: Dict[int, Tuple[int, Block, Var, Expr]] = dict()
        chain_root: int
        depth: int
        for owner, conditions in self.pending:
            # Materialize both sides using the final executable variables. The
            # pending lists never used mutable-UID variables as dictionary keys.
            for variable, expression in conditions:
                canonical: Var = canonical_variables.get(variable.uid, variable)
                bounds: Tuple[Expr, Expr] | None = limits_by_uid.get(canonical.uid, None)
                if bounds is not None:
                    # Make the declared seed feasible without changing the derivative or reaction.
                    lower, upper = bounds
                    expression = _project_dgs_startup_seed(canonical, expression, lower, upper, parameter_uids)
                else:
                    pass
                operands: Dict[Var, Var] = dict()
                dependency: Var
                for dependency in expression.get_vars():
                    operands[dependency] = canonical_variables.get(dependency.uid, dependency)
                held_key: Var | None = self.held_inputs.get(variable.non_mutable_uid, None)
                if held_key is not None:
                    # A slot setpoint internalized before wiring keeps its held
                    # role; only its operands become the executable variables.
                    # Use the same executable object for the held key and all
                    # dependent expressions. Template duplication follows stable
                    # identities, so retaining a provisional alias here would
                    # split one held signal into a parameter and an unknown.
                    owner.event_dict.pop(held_key, None)
                    owner.event_dict[canonical] = expression.subs(operands)
                    self.held_inputs[variable.non_mutable_uid] = canonical
                    if self.bindings is not None:
                        self.bindings.replace_variables(list(((held_key, canonical),)))
                    else:
                        pass
                elif variable.non_mutable_uid in self.held_candidates and variable.uid not in canonical_variables:
                    # A truly private initialized helper has no executable
                    # producer. Wired internal signals remain initial conditions.
                    owner.event_dict[canonical] = expression.subs(operands)
                    held_helpers.append(canonical)
                else:
                    # Compete with the other inc() declarations of the same
                    # chain. At equal distance the later declaration replaces
                    # the earlier one, preserving the previous overwrite order.
                    chain_root, depth = _find_dgs_connection_root(variable.non_mutable_uid, sources_by_target)
                    selected: Tuple[int, Block, Var, Expr] | None = selected_conditions.get(chain_root, None)
                    if selected is None or depth <= selected[0]:
                        selected_conditions[chain_root] = (depth, owner, canonical, expression.subs(operands))
                    else:
                        pass

        # Each chain seeds its signal once, in the model of its winning declaration.
        selected_depth: int
        selected_owner: Block
        selected_variable: Var
        selected_expression: Expr
        for selected_depth, selected_owner, selected_variable, selected_expression in selected_conditions.values():
            selected_owner.init_eqs[selected_variable] = selected_expression

        if held_helpers:
            # A child may read a held helper only inside its equations, through
            # an alias connected by sIntern (REEC_C Vref read by Vref0_select).
            # Nothing owns that alias, so duplication by stable identity would
            # clone it apart from the held key: read the key object itself.
            helper_mapping: Dict[Var, Var] = dict((helper, helper) for helper in held_helpers)
            for owner in owners:
                owner.update_equations_bulk(helper_mapping)
        else:
            pass

        # Graphical aliases can change a timer's effective UID after the
        # reset was cloned. Resolve its target before duplicating the model.
        wired_variables: Dict[int, Var] = self.factory.get_vars_dict()
        logic: ProceduralLogicBase
        for owner in owners:
            for logic in owner.procedural_logic:
                if isinstance(logic, ResetOnRisingEdgeLogic) and logic.target_var_uid is not None:
                    wired_target: Var | None = wired_variables.get(logic.target_var_uid, None)
                    if wired_target is not None:
                        logic.target_var_uid = wired_target.uid
                        logic.target_var_name = wired_target.name
                    else:
                        pass
                else:
                    pass

        # Keep the declared inc() expressions. Physical equipment assembly can
        # supply an output's startup value later; replacing a state initializer
        # with a local equilibrium here would discard that operating point.

        # Private inc() helpers can be read by nested macros without owning a
        # runtime column. Wiring aligned their effective UIDs, but provisional
        # readers still have different stable identities. Use one actual object
        # before template duplication allocates independent device variables.
        for owner in owners:
            for collection in (list(owner.event_dict), list(owner.init_eqs), list(owner.diff_init_eqs)):
                for variable in collection:
                    canonical_variables.setdefault(variable.uid, variable)
        canonical_mapping: Dict[Var, Var] = dict((variable, variable)
                                               for variable in canonical_variables.values())
        root.update_model_bulk(canonical_mapping)
        if self.bindings is not None:
            alias_pairs: List[Tuple[Var, Var]] = list()
            for variable in self.factory.get_vars_dict().values():
                replacement: Var | None = canonical_variables.get(variable.uid, None)
                if replacement is not None:
                    alias_pairs.append((variable, replacement))
                else:
                    pass
            self.bindings.replace_variables(alias_pairs)
        else:
            pass

        # A held input is owned by the block holding it, so no enclosing frame
        # receives it through a port: PowerFactory runs an uncabled frame input
        # at the inc() value of the definitions reading it.
        held_uids: Set[int] = set(variable.uid for variable in self.held_inputs.values())
        if len(held_uids) > 0:
            for owner in owners:
                held_below: Set[int] = set()
                descendant: Block
                for descendant in owner.get_all_blocks():
                    if descendant is owner:
                        pass
                    else:
                        held_below.update(variable.uid for variable in descendant.event_dict
                                          if variable.uid in held_uids)
                if len(held_below) > 0:
                    owner.in_vars = list(variable for variable in owner.in_vars if variable.uid not in held_below)
                else:
                    pass
        else:
            pass


def build_block_from_parsed(
    parsed: ParsedDgsBlockDefinition,
    shared_signals: Dict[str, Var],
    parameter_values: Dict[str, float | int | bool | str | complex | None] | None = None,
    event_targets_by_slot_name: Dict[str, DgsResolvedSwitchTarget] | None = None,
    instance_dgs_id: str | None = None,
    lookup_tables: Dict[str, DgsLookupTable] | None = None,
    reference: BlkRef | None = None,
    initialization: DgsGraphicalInitialization | None = None,
    instance_path: Tuple[str, ...] = tuple(),
    host_scope: Dict[str, Var] | None = None,
) -> Block:
    """
    Materialize one parsed DGS block into a runtime Block.

    :param parsed: Parsed DGS block definition.
    :param shared_signals: Shared signal table reused across sibling blocks.
    :param parameter_values: Optional instance values obtained from ElmDsl rows.
    :param event_targets_by_slot_name: Exact physical switch targets for this root instance.
    :param instance_dgs_id: Exact dynamic instance FID used to own event modes.
    :param lookup_tables: Characteristics of this instance by parameter name.
    :param initialization: Optional pending graphical initialization assembly.
    :param reference: Exact graphical occurrence used for deferred state-event aliases.
    :param instance_path: Exact occurrence used only by parser-side correspondence.
    :param host_scope: Variables of the calling block that a macro occurrence may read.
    :return: Runtime block ready to be composed or exported.
    """
    if len(parsed.unsupported_lines) > 0:
        unsupported_syntax: str = "; ".join(parsed.unsupported_lines)
        raise UnsupportedDgsExpression(
            "DGS block contains unsupported source statements: "
            f"{unsupported_syntax}"
        )
    else:
        pass

    symbol_table, state_vars, _state_map, diff_var_map, param_var_map = _build_symbol_table(parsed.blkdef, shared_signals)

    for name, old_var in parsed.symbol_table.items():
        if name not in symbol_table:
            symbol_table[name] = Var(name=old_var.name)

    var_mapping: Dict[Var | Const | str, Expr | Const] = dict()
    for name, old_var in parsed.symbol_table.items():
        new_var = symbol_table.get(name, None)
        if new_var is not None:
            var_mapping[old_var] = new_var
            var_mapping[old_var.name] = new_var

    free_name: str
    placeholder: Var
    for free_name, placeholder in parsed.host_scope_symbols.items():
        host_var: Var | None = None if host_scope is None else host_scope.get(free_name, None)
        if host_var is None:
            raise UnsupportedDgsExpression(
                f"Macro {parsed.blkdef.loc_name} reads '{free_name}', which is neither declared by the macro "
                "nor a unique input or parameter of its calling block (including declared internals)")
        else:
            var_mapping[placeholder] = host_var
            var_mapping[placeholder.name] = host_var

    lookup_point_values: Dict[Var, Const] = expand_dgs_lookup_calls(
        parsed=parsed,
        lookup_tables=lookup_tables,
        var_mapping=var_mapping,
    )

    algebraic_pairs: List[Tuple[Var, Expr]] = list()
    used_alg_names: Set[str] = set()
    for lhs_name, rhs_expr in parsed.algebraic_rhs.items():
        if lhs_name in symbol_table:
            lhs_var = symbol_table[lhs_name]
        else:
            lhs_var = Var(name=f"{parsed.blkdef.loc_name}__{lhs_name}")
            symbol_table[lhs_name] = lhs_var

        old_lhs_var = parsed.symbol_table.get(lhs_name, None)
        if old_lhs_var is not None:
            var_mapping[old_lhs_var] = lhs_var
            var_mapping[old_lhs_var.name] = lhs_var

        algebraic_pairs.append((lhs_var, lhs_var - rhs_expr.subs(var_mapping)))
        used_alg_names.add(lhs_name)

    algebraic_vars: List[Var] = [pair[0] for pair in algebraic_pairs]
    algebraic_eqs: List[Expr] = [pair[1] for pair in algebraic_pairs]

    state_eqs: List[Expr] = list()
    effective_state_vars: List[Var] = list()
    effective_diff_vars: List[Var] = list()
    for state_name in parsed.blkdef.states:
        if state_name in parsed.state_rhs:
            effective_state_vars.append(symbol_table[state_name])
            effective_diff_vars.append(diff_var_map[state_name])
            state_eqs.append(parsed.state_rhs[state_name].subs(var_mapping))

    # The BlkDef stores the parameter names, while the ElmDsl instance stores the concrete numbers.
    resolved_parameter_values: Dict[
        str,
        float | int | bool | str | complex | None,
    ] = dict(parameter_values or {})
    # PowerFactory accepts an inactive scripted step with both zero amplitude
    # and zero duration. Preserve its identically zero output while providing
    # a finite denominator to the numerical expression backend.
    amplitude_value: float | int | bool | str | complex | None = (
        resolved_parameter_values.get("Amplitude", None)
    )
    step_duration_value: float | int | bool | str | complex | None = (
        resolved_parameter_values.get("T_step", None)
    )
    inactive_zero_duration_step: bool = bool(
        isinstance(amplitude_value, (float, int))
        and not isinstance(amplitude_value, bool)
        and isinstance(step_duration_value, (float, int))
        and not isinstance(step_duration_value, bool)
        and float(amplitude_value) == 0.0
        and float(step_duration_value) == 0.0
    )
    if inactive_zero_duration_step:
        resolved_parameter_values["T_step"] = 1.0
    else:
        pass
    event_dict: Dict[Var, Const] = dict()
    param_name: str
    param_var: Var
    for param_name, param_var in param_var_map.items():
        if is_dgs_lookup_array_parameter(param_name):
            # A characteristic is not a scalar: its points are the parameters.
            pass
        else:
            event_dict[param_var] = Const(resolved_parameter_values.get(param_name, None), name=param_name)
    event_dict.update(lookup_point_values)

    initial_conditions: List[Tuple[Var, Expr]] = list()
    for lhs_name, rhs_expr in parsed.init_rhs.items():
        lhs_var: Var
        if lhs_name in symbol_table:
            lhs_var = symbol_table[lhs_name]
        else:
            lhs_var = Var(name=f"{parsed.blkdef.loc_name}__{lhs_name}")
            symbol_table[lhs_name] = lhs_var

        old_lhs_var = parsed.symbol_table.get(lhs_name, None)
        if old_lhs_var is not None:
            var_mapping[old_lhs_var] = lhs_var
            var_mapping[old_lhs_var.name] = lhs_var

        initial_conditions.append((lhs_var, rhs_expr.subs(var_mapping)))

    mode_dict: Dict[Var, Expr | Const] = dict()
    for mode_var, rhs_expr in parsed.mode_dict.items():
        mapped_var = var_mapping.get(mode_var, None)
        if not isinstance(mapped_var, Var):
            mapped_var = symbol_table.get(mode_var.name, None)
        if not isinstance(mapped_var, Var):
            mapped_var = Var(name=mode_var.name)
            symbol_table[mode_var.name] = mapped_var
        if isinstance(rhs_expr, Const) and rhs_expr.value is None and mapped_var in event_dict:
            # A declared DSL parameter supplies its instance value through
            # event_dict, but procedural ownership makes subsequent values latch.
            mode_dict[mapped_var] = event_dict[mapped_var]
        else:
            mode_dict[mapped_var] = rhs_expr.subs(var_mapping) if isinstance(rhs_expr, Expr) else rhs_expr

    # ``inc()`` can initialize a private helper that is subsequently read by
    # a runtime equation without owning an algebraic equation of its own. Such
    # values are retained runtime parameters, not free compiler variables.
    declared_runtime_uids: Set[int] = set(
        variable.uid
        for variable in (
            effective_state_vars
            + algebraic_vars
            + list(event_dict.keys())
            + list(mode_dict.keys())
        )
    )
    internal_init_uids: Set[int] = set(
        symbol_table[internal_name].uid
        for internal_name in parsed.blkdef.internals
        if internal_name in symbol_table
    )
    init_only_var: Var
    init_only_expression: Expr
    retained_initial_conditions: List[Tuple[Var, Expr]] = list()
    for init_only_var, init_only_expression in initial_conditions:
        if (
                init_only_var.uid in internal_init_uids
                and init_only_var.uid not in declared_runtime_uids
        ):
            if initialization is None:
                event_dict[init_only_var] = init_only_expression
                declared_runtime_uids.add(init_only_var.uid)
            else:
                # Whether this is a held helper or a child-produced signal is
                # known only after the graphical cables have been connected.
                initialization.held_candidates.add(init_only_var.non_mutable_uid)
                retained_initial_conditions.append((init_only_var, init_only_expression))
        else:
            retained_initial_conditions.append((init_only_var, init_only_expression))

    procedural_logic = clone_procedural_logic_entries(parsed.procedural_logic, var_mapping)
    procedural_logic.extend(_resolve_deferred_dgs_state_events(parsed, reference, symbol_table, var_mapping))
    event_parameter_bindings: Dict[int, float] = dict()
    event_parameter_name: str
    event_parameter_value: float | int | bool | str | complex | None
    for event_parameter_name, event_parameter_value in resolved_parameter_values.items():
        parsed_parameter_var: Var | None = parsed.symbol_table.get(
            event_parameter_name,
            None,
        )
        if (
                parsed_parameter_var is not None
                and isinstance(event_parameter_value, (float, int, bool))
        ):
            event_parameter_bindings[parsed_parameter_var.uid] = float(
                event_parameter_value
            )
        else:
            pass

    switch_events: List[DgsEventDeclaration] = list(
        declaration for declaration in parsed.event_declarations
        if declaration.adapter == DgsEventAdapter.Switch)
    event_index: int
    event_declaration: DgsEventDeclaration
    for event_index, event_declaration in enumerate(switch_events):
        command: DgsDiscreteEventCommand | None = get_dgs_switch_command(event_declaration)
        if command is None:
            raise UnsupportedDgsExpression("Unsupported switch event features")
        else:
            pass
        guard_expression: Expr = _comparison_to_expr(event_declaration.expressions["enable"])
        trigger_expression: Expr = _comparison_to_expr(event_declaration.expressions["trigger"])
        delay_expression: Expr = _comparison_to_expr(event_declaration.expressions["dtime"])
        event_target: DgsResolvedSwitchTarget | None
        if event_targets_by_slot_name is None:
            event_target = None
        else:
            event_target = event_targets_by_slot_name.get(event_declaration.fields["target"], None)

        if event_target is None:
            guard_variables: List[Var] = guard_expression.get_vars()
            guard_is_static: bool = all(
                guard_variable.uid in event_parameter_bindings
                for guard_variable in guard_variables
            )
            guard_is_disabled: bool = (
                guard_is_static
                and float(guard_expression.eval_uid(event_parameter_bindings)) < 0.5
            )
            if guard_is_disabled:
                # A missing optional breaker remains valid only when the exact
                # instance parameters prove that its event can never be enabled.
                pass
            else:
                raise UnsupportedDgsExpression(
                    "DGS switch event target is unresolved or is not a StaSwitch: "
                    f"{event_declaration.fields['target']}"
                )
        else:
            if instance_dgs_id is None:
                raise UnsupportedDgsExpression(
                    "DGS switch event requires an exact dynamic instance FID"
                )
            else:
                pass
            switch_mode: Var = Var(
                name=(
                    f"dgs_switch_{instance_dgs_id}_"
                    f"{event_target.switch_id}_{event_index}"
                )
            )
            mode_dict[switch_mode] = Const(
                1.0 if event_target.initial_closed else 0.0
            )
            procedural_logic.append(
                DelayedSwitchEventLogic(
                    output_var_name=switch_mode.name,
                    guard_expr=guard_expression.subs(var_mapping),
                    trigger_expr=trigger_expression.subs(var_mapping),
                    delay_expr=delay_expression.subs(var_mapping),
                    target_device_idtag=event_target.device_id,
                    target_switch_idtag=event_target.switch_id,
                    target_terminal_index=event_target.terminal_index,
                    initial_closed=event_target.initial_closed,
                    command_closed=(
                        command
                        == DgsDiscreteEventCommand.Close
                    ),
                    name=event_declaration.fields["name"],
                )
            )
    parameter_limits: List[Comparison] = [
        parameter_limit.subs(var_mapping)
        for parameter_limit in parsed.parameter_limits
    ]

    runtime_block: Block = Block(
        name=parsed.blkdef.loc_name,
        state_vars=effective_state_vars,
        state_eqs=state_eqs,
        diff_vars=effective_diff_vars,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        inequalities=parameter_limits,
        # Limit parameters are not ports: PowerFactory draws no pin for them
        # and their resolved value already lives in event_dict.
        in_vars=[
            shared_signals[name]
            for name in parsed.blkdef.inputs
            if name in shared_signals
        ] + [
            shared_signals[name]
            for name in parsed.blkdef.upper_limit_inputs
            if name in shared_signals
        ] + [
            shared_signals[name]
            for name in parsed.blkdef.lower_limit_inputs
            if name in shared_signals
        ],
        out_vars=[shared_signals[name] for name in parsed.blkdef.outputs if name in shared_signals],
        event_dict=event_dict,
        mode_dict=mode_dict,
        init_eqs=None,
        procedural_logic=procedural_logic,
    )

    if initialization is not None and initialization.bindings is not None and instance_path:
        initialization.bindings.register_symbols(instance_path, runtime_block, symbol_table,
            set(variable.non_mutable_uid for variable, expression in retained_initial_conditions))
    else:
        pass
    # Carry the same bounds used by the normal cone through instance substitution.
    # Formula-only callers have no subsequent graphical wiring stage.
    limited_states: List[Tuple[Var, Expr, Expr]] = list()
    source_state: Var
    source_lower: Expr
    source_upper: Expr
    for source_state, source_lower, source_upper in parsed.limited_states.values():
        instance_state: Expr | Const = var_mapping[source_state]
        if isinstance(instance_state, Var):
            limited_states.append((instance_state, source_lower.subs(var_mapping), source_upper.subs(var_mapping)))
        else:
            pass
    if initialization is None:
        runtime_block.init_eqs = dict(retained_initial_conditions)
        parameter_uids: Set[int] = _get_dgs_startup_parameter_uids((runtime_block,)) if limited_states else set()
        state: Var
        lower: Expr
        upper: Expr
        for state, lower, upper in limited_states:
            seed: Expr | None = runtime_block.init_eqs.get(state, None)
            if seed is not None:
                runtime_block.init_eqs[state] = _project_dgs_startup_seed(state, seed, lower, upper, parameter_uids)
            else:
                pass
    else:
        initialization.limited_states.extend(limited_states)
        initialization.pending.append((runtime_block, retained_initial_conditions))
        initialization.symbols[id(runtime_block)] = symbol_table
        pending_events: List[DgsEventDeclaration] = list(
            declaration.remap(var_mapping) for declaration in parsed.event_declarations
            if declaration.adapter in (DgsEventAdapter.ValueChange, DgsEventAdapter.Reference))
        if len(pending_events) > 0:
            event_symbols: Dict[str, Var] = dict(symbol_table)
            if host_scope is not None:
                for host_name, host_variable in host_scope.items():
                    if host_name not in event_symbols:
                        event_symbols[host_name] = host_variable
                    else:
                        pass
            else:
                pass
            initialization.event_sources.append(DgsEventSource(
                instance_path, parsed.blkdef.ID, runtime_block, pending_events, event_symbols))
        else:
            pass
    return runtime_block


def internalize_initialized_dgs_slot_inputs(
    block: Block,
    parsed: ParsedDgsBlockDefinition,
    entry: ElmCompInstanceEntry,
    initialization: DgsGraphicalInitialization | None = None,
    instance_path: Tuple[str, ...] | None = None,
) -> None:
    """Internalize initialized definition inputs omitted by one DGS slot.

    A ``BlkDef`` declares every symbol required to parse its equations, while
    the owning ``BlkSlot`` declares the public interface of the concrete
    instance. PowerFactory uses ``inc()`` assignments for held setpoints that
    remain definition inputs but are deliberately absent from the slot. Move
    those values to the runtime-parameter store so they retain their startup
    expression without becoming unconnected graphical ports.

    Inputs omitted by the slot without an ``inc()`` assignment remain public.
    Their semantics are not sufficient to classify them as internal values,
    and silently removing them would create an unowned equation dependency.

    :param block: Materialized formula block for the concrete slot instance.
    :param parsed: Parsed block definition supplying declarations and ``inc()``.
    :param entry: Concrete DGS slot contract supplying the public inputs.
    :param initialization: Conditions still pending until inter-block wiring finishes.
    :param instance_path: Exact native occurrence when a nested assembly supplies it.
    :return: None.
    """
    slot_input_names: Set[str] = set(
        entry.get_slot_signal_components(
            direction=DgsSlotSignalDirection.Input,
        )
    )
    if not any(group.strip(" ,;") for group in entry.slot_inputs):
        # Only wired definition ports are public here. Unwired initialized
        # setpoints keep the existing held-value semantics, even if preceding
        # definition ports were removed from the executable input vector.
        if initialization is not None and initialization.bindings is not None:
            slot_input_names = initialization.bindings.connected_input_names(
                initialization.bindings.assembly_path + (str(entry.element_id),))
        else:
            slot_input_names = set()
    else:
        pass
    if initialization is not None and initialization.bindings is not None:
        bindings = initialization.bindings
        path = instance_path or bindings.assembly_path + (str(entry.element_id),)
        # Resolve ownership per live signal. A frame slot may expose extra
        # ports absent from this concrete controller definition; diagnostics on
        # those unused ports must not disable inc() defaults for every input.
        # Explicit unresolved live inputs still remain public and cannot hide
        # a broken reference behind a held startup value.
        slot_input_names = bindings.connected_input_names(path)
        slot_input_names.update(bindings.connection_map.unresolved_inputs.get(path, ()))
    else:
        pass
    definition_input_names: Set[str] = set(parsed.blkdef.inputs)
    pending_conditions: Dict[int, Expr] = dict()
    if initialization is not None:
        pending_owner: Block
        conditions: List[Tuple[Var, Expr]]
        for pending_owner, conditions in initialization.pending:
            if pending_owner is block:
                pending_conditions.update((variable.non_mutable_uid, expression) for variable, expression in conditions)
            else:
                pass
    else:
        pass
    retained_inputs: List[Var] = list()
    held_by_uid: Dict[int, Var] = dict()
    input_var: Var
    for input_var in block.in_vars:
        is_definition_input: bool = input_var.name in definition_input_names
        is_public_slot_input: bool = input_var.name in slot_input_names
        initial_expression: Expr | None = block.init_eqs.get(input_var, None)
        if initial_expression is None:
            initial_expression = pending_conditions.get(input_var.non_mutable_uid, None)
        else:
            pass
        if (
                is_definition_input
                and not is_public_slot_input
                and initial_expression is not None
        ):
            # This value is sampled from the startup operating point and then
            # retained as an internal controller setpoint during simulation.
            if input_var in block.mode_dict:
                pass
            else:
                block.event_dict[input_var] = initial_expression
                block.init_eqs.pop(input_var, None)
                held_by_uid[input_var.uid] = input_var
                if initialization is not None:
                    initialization.held_inputs[input_var.non_mutable_uid] = input_var
                    if initialization.bindings is not None:
                        initialization.bindings.internalize_input(input_var)
                    else:
                        pass
                else:
                    pass
        else:
            # Public slot inputs and ambiguous omissions must remain visible
            # until an authoritative producer or outer interface owns them.
            retained_inputs.append(input_var)
    else:
        pass
    # Pending held conditions stay pending: materialize replaces their operands
    # with the executable variables once every alias is wired.
    block.in_vars = retained_inputs

    # Inside a macro, the cable from a held input port to its consumers carries
    # the held value, not a signal, so their copy of it is no input port either.
    # The consumers first adopt the held Var itself: their copy is a distinct
    # object joined only by a connection, which would be lost once it is no
    # longer declared and the template is duplicated.
    if len(held_by_uid) > 0:
        substitutions: Dict[Var, Var] = dict()
        descendant: Block
        for descendant in block.get_all_blocks():
            if descendant is block:
                pass
            else:
                consumer_var: Var
                for consumer_var in descendant.in_vars:
                    held_var: Var | None = held_by_uid.get(consumer_var.uid, None)
                    if held_var is not None and consumer_var is not held_var:
                        substitutions[consumer_var] = held_var
                    else:
                        pass
        child: Block
        for child in block.children:
            child.update_model_bulk(substitutions)
        for descendant in block.get_all_blocks():
            if descendant is block:
                pass
            else:
                descendant.in_vars = list(
                    variable for variable in descendant.in_vars if variable.uid not in held_by_uid)
    else:
        pass


def _build_dependency_graph(parsed_blocks: Dict[str, ParsedDgsBlockDefinition]) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]], Dict[str, Set[str]]]:
    producer_map: Dict[str, Set[str]] = dict()
    consumer_map: Dict[str, Set[str]] = dict()

    for block_id, parsed in parsed_blocks.items():
        produced_names = set(parsed.blkdef.outputs) | set(parsed.algebraic_rhs.keys()) | set(parsed.state_rhs.keys())
        for name in produced_names:
            _append_to_string_set_map(producer_map, name, block_id)

        for dep_names in parsed.signal_dependencies.values():
            for name in dep_names:
                _append_to_string_set_map(consumer_map, name, block_id)

    dependency_graph: Dict[str, Set[str]] = dict()
    block_id: str
    for block_id in parsed_blocks.keys():
        dependency_graph[block_id] = set()

    for signal_name, producers in producer_map.items():
        consumers = consumer_map.get(signal_name, set())
        for producer in producers:
            for consumer in consumers:
                if producer != consumer:
                    dependency_graph[producer].add(consumer)

    return dependency_graph, producer_map, consumer_map


def dgs_to_root_block(
    path: str,
    root_name: str | None = None,
    root_typ_id: str | None = None,
    root_dgs_id: str | None = None,
) -> DgsRootBlockResult:
    """Parse one DGS file and materialize one selected composite root.

    :param path: Source DGS path.
    :param root_name: Optional root ``ElmComp`` display name.
    :param root_typ_id: Optional exact frame identifier.
    :param root_dgs_id: Optional exact root ``ElmComp`` identifier.
    :return: Parsed root hierarchy and dependency metadata.
    """
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(path)
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition] = (
        parse_dgs_block_definitions_from_circuit(circuit=circuit)
    )
    return build_dgs_root_block_from_circuit(
        circuit=circuit,
        parsed_blocks=parsed_blocks,
        root_name=root_name,
        root_typ_id=root_typ_id,
        root_dgs_id=root_dgs_id,
    )


def build_dgs_root_block_from_circuit(
    circuit: DgsCircuit,
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition],
    root_name: str | None,
    root_typ_id: str | None = None,
    root_dgs_id: str | None = None,
) -> DgsRootBlockResult:
    """Build one structural root shell from an already parsed DGS circuit.

    This stage deliberately creates no executable children.  The following
    direct builder owns child selection through exact typed ``pblk``/``pelm``
    relations.

    :param circuit: Parsed DGS circuit.
    :param parsed_blocks: Parsed block definitions shared by the import.
    :param root_name: Optional root display name.
    :param root_typ_id: Optional exact frame identifier.
    :param root_dgs_id: Optional exact root ``ElmComp`` identifier.
    :return: Parsed root hierarchy and dependency metadata.
    """
    shared_signals: Dict[str, Var] = dict()
    root_element: ElmComp
    root_blkdef: ParsedDgsBlockDefinition
    root_element, root_blkdef = _select_root_element(
        circuit=circuit,
        parsed_blocks=parsed_blocks,
        root_name=root_name,
        root_typ_id=root_typ_id,
        root_dgs_id=root_dgs_id,
    )
    _validate_structural_root_definition(root_blkdef=root_blkdef)

    # Allocate the structural interface directly from the selected frame.  No
    # sibling BlkDef may become a child merely because it reuses a signal name.
    root_signal_names: List[str] = list(root_blkdef.blkdef.inputs)
    root_signal_names.extend(root_blkdef.blkdef.outputs)
    root_signal_names.extend(root_blkdef.blkdef.internals)
    signal_name: str
    for signal_name in root_signal_names:
        if signal_name not in shared_signals:
            shared_signals[signal_name] = Var(name=signal_name)
        else:
            pass

    root_block: Block = Block(
        name=root_element.loc_name,
        children=list(),
        in_vars=[shared_signals[name] for name in root_blkdef.blkdef.inputs],
        out_vars=[shared_signals[name] for name in root_blkdef.blkdef.outputs],
        algebraic_vars=[shared_signals[name] for name in root_blkdef.blkdef.internals],
    )

    # Retain the already parsed catalogue only for exact downstream lookups.
    # Executable children are selected later from typed pblk/pelm relations.
    combined_blocks: Dict[str, ParsedDgsBlockDefinition] = dict(parsed_blocks)
    dependency_graph: Dict[str, Set[str]]
    producer_map: Dict[str, Set[str]]
    consumer_map: Dict[str, Set[str]]
    dependency_graph, producer_map, consumer_map = _build_dependency_graph(
        combined_blocks
    )

    return DgsRootBlockResult(
        root_block=root_block,
        root_blkdef=root_blkdef,
        root_element=root_element,
        parsed_blocks=combined_blocks,
        dependency_graph=dependency_graph,
        producer_map=producer_map,
        consumer_map=consumer_map,
    )


# Dynamic validation: BlkSlot filters match exact classes, never substrings.
def _extract_slot_contract_element_kinds(
        entry: ElmCompInstanceEntry,
) -> List[str]:
    """Extract explicit DGS class patterns from one slot contract.

    :param entry: Direct relation carrying the source ``BlkSlot`` contract.
    :return: Declared class patterns, including the unrestricted ``*`` filter.
    """
    element_kind_patterns: List[str] = list()
    contract_value: str | None
    for contract_value in (entry.slot_element, entry.slot_filter):
        if contract_value is None:
            pass
        else:
            # An unrestricted filter must survive extraction. The existing
            # prefix matcher accepts '*' without inventing a list of classes.
            matched_kinds: List[str]
            if contract_value.strip() == "*":
                matched_kinds = list(("*",))
            else:
                matched_kinds = re.findall(
                    r"\b(?:Elm|Sta)[A-Za-z0-9_]+\*?",
                    contract_value,
                )
            matched_kind: str
            for matched_kind in matched_kinds:
                if matched_kind not in element_kind_patterns:
                    element_kind_patterns.append(matched_kind)
                else:
                    pass

    return element_kind_patterns


def _slot_contract_accepts_element_kind(
        element_kind_patterns: List[str],
        element_kind: str,
) -> bool:
    """Check one resolved DGS class against explicit slot patterns.

    PowerFactory may place a generic ``ElmDsl`` or ``ElmComp`` container in a
    slot whose filter names its specialized ``Elm*`` role.  That declarative
    indirection is accepted only when an actual role pattern is present.

    :param element_kind_patterns: Declared class names or prefix wildcards.
    :param element_kind: Exact class of the resolved ``pElm`` object.
    :return: Whether one declared pattern accepts the resolved class.
    """
    accepts_element_kind: bool = False
    element_kind_pattern: str
    for element_kind_pattern in element_kind_patterns:
        if element_kind_pattern.endswith("*"):
            element_kind_prefix: str = element_kind_pattern[:-1]
            if element_kind.startswith(element_kind_prefix):
                accepts_element_kind = True
            else:
                pass
        else:
            if element_kind == element_kind_pattern:
                accepts_element_kind = True
            else:
                pass

    if (
            not accepts_element_kind
            and (element_kind == "ElmDsl" or element_kind == "ElmComp")
    ):
        # Specialized Elm filters describe the model role while pElm resolves
        # to the generic dynamic container that owns the exact BlkDef FID.
        for element_kind_pattern in element_kind_patterns:
            normalized_kind: str = element_kind_pattern.rstrip("*")
            targets_registered_kind: bool = (
                _slot_pattern_targets_registered_element_kind(
                    element_kind_pattern=element_kind_pattern,
                )
            )
            if (
                    normalized_kind.startswith("Elm")
                    and not targets_registered_kind
            ):
                accepts_element_kind = True
            else:
                pass
    else:
        pass

    return accepts_element_kind


def slot_filter_names_a_registered_class(
        element_kind_patterns: List[str],
) -> bool:
    """Check whether a slot filter can be verified against the DGS registry.

    PowerFactory already applied the filter when the component was assigned
    (User Manual, chapter 30.2). The importer can only repeat that check for
    classes it knows: an unparsed class, a filter built from a model name or an
    empty filter leave nothing to compare.

    :param element_kind_patterns: Declared class names or prefix wildcards.
    :return: Whether one pattern is exactly a registered class.
    """
    names_registered_class: bool = False
    element_kind_pattern: str
    for element_kind_pattern in element_kind_patterns:
        if element_kind_pattern.rstrip("*") in DgsCircuit.ELEMENT_CLASS_BY_KIND:
            names_registered_class = True
        else:
            pass
    return names_registered_class


def _slot_pattern_targets_registered_element_kind(
        element_kind_pattern: str,
) -> bool:
    """Check whether a slot pattern names a concrete parsed DGS class.

    :param element_kind_pattern: Declared literal or prefix wildcard.
    :return: Whether the DGS registry contains a matching concrete class.
    """
    normalized_kind: str = element_kind_pattern.rstrip("*")
    pattern_has_wildcard: bool = element_kind_pattern.endswith("*")
    targets_registered_kind: bool = False
    registered_element_kind: str
    for registered_element_kind in DgsCircuit.ELEMENT_CLASS_BY_KIND.keys():
        if pattern_has_wildcard:
            if registered_element_kind.startswith(normalized_kind):
                targets_registered_kind = True
            else:
                pass
        else:
            if registered_element_kind == normalized_kind:
                targets_registered_kind = True
            else:
                pass

    return targets_registered_kind


def _slot_contract_requires_dynamic_instance(
        element_kind_patterns: List[str],
) -> bool:
    """Determine whether every allowed slot class is a dynamic instance.

    :param element_kind_patterns: Declared class names or prefix wildcards.
    :return: Whether the contract requires one generic dynamic wrapper.
    """
    requires_dynamic_instance: bool = len(element_kind_patterns) > 0
    element_kind_pattern: str
    for element_kind_pattern in element_kind_patterns:
        normalized_kind: str = element_kind_pattern.rstrip("*")
        targets_registered_kind: bool = (
            _slot_pattern_targets_registered_element_kind(
                element_kind_pattern=element_kind_pattern,
            )
        )
        pattern_requires_dynamic_wrapper: bool = (
            normalized_kind == "ElmDsl"
            or normalized_kind == "ElmComp"
            or (
                normalized_kind.startswith("Elm")
                and element_kind_pattern.endswith("*")
                and not targets_registered_kind
            )
        )
        if pattern_requires_dynamic_wrapper:
            pass
        else:
            requires_dynamic_instance = False

    return requires_dynamic_instance


def _resolve_switch_event_targets(
    circuit: DgsCircuit,
    direct_entries: List[ElmCompInstanceEntry],
) -> Dict[str, DgsResolvedSwitchTarget]:
    """Resolve direct switch slots through ``StaSwitch`` and ``StaCubic`` FIDs.

    :param circuit: Parsed DGS circuit containing the authoritative references.
    :param direct_entries: Exact direct root slot relations.
    :return: Resolved switch targets keyed by slot name.
    """
    element_by_id: Dict[str, object] = build_dgs_element_index(circuit=circuit)
    targets_by_slot_name: Dict[str, DgsResolvedSwitchTarget] = dict()
    direct_entry: ElmCompInstanceEntry

    for direct_entry in direct_entries:
        if direct_entry.slot_name is None or direct_entry.element_id is None:
            pass
        else:
            switch_element: object | None = element_by_id.get(
                direct_entry.element_id,
                None,
            )
            if isinstance(switch_element, StaSwitch):
                cubicle_element: object | None = element_by_id.get(
                    str(switch_element.fold_id),
                    None,
                )
                if isinstance(cubicle_element, StaCubic):
                    targets_by_slot_name[direct_entry.slot_name] = (
                        DgsResolvedSwitchTarget(
                            switch_id=switch_element.ID,
                            device_id=str(cubicle_element.obj_id),
                            terminal_index=int(cubicle_element.obj_bus),
                            initial_closed=bool(switch_element.on_off),
                        )
                    )
                else:
                    pass
            else:
                pass

    return targets_by_slot_name


def build_direct_root_elmcomp_block(
    circuit: DgsCircuit,
    result: DgsRootBlockResult,
    graphical_indexes: DgsGraphicalIndexes | None = None,
    initialization: DgsGraphicalInitialization | None = None,
    instance_path: Tuple[str, ...] = tuple(),
    ancestor_ids: Tuple[str, ...] = tuple(),
) -> DgsDirectRootBuildResult:
    """Build a root ElmComp block using only its direct DGS child instances.

    :param circuit: Parsed DGS circuit.
    :param result: Root selection result.
    :param graphical_indexes: Optional shared graphical indexes.
    :param initialization: Shared factory and pending conditions for a nested composite.
    :param instance_path: Exact composite occurrence in the central source map.
    :param ancestor_ids: Enclosing composites, used to reject recursive containment.
    :return: Root runtime block and exact reusable slot materializations.
    """
    if graphical_indexes is None:
        graphical_indexes = build_dgs_graphical_indexes(circuit=circuit)
    else:
        pass
    if result.root_element.ID in ancestor_ids:
        raise ValueError(f"Recursive DGS composite: {ancestor_ids} -> {result.root_element.ID}")
    ancestor_ids = ancestor_ids + (result.root_element.ID,)
    root_path: Tuple[str, ...] = instance_path or (result.root_element.ID,)
    owns_initialization = initialization is None
    if initialization is None:
        initialization = DgsGraphicalInitialization(
            _get_dgs_connection_map(circuit, graphical_indexes), root_path)
    nested_results: List[Tuple[ElmComp, DgsDirectRootBuildResult]] = []
    variable_bindings: DgsVariableBindings | None = initialization.bindings
    if variable_bindings is not None:
        root_symbols: Dict[str, Var] = dict((variable.name, variable) for collection in (
            result.root_block.in_vars, result.root_block.out_vars, result.root_block.algebraic_vars)
            for variable in collection)
        variable_bindings.register_symbols(root_path, result.root_block, root_symbols)
    else:
        pass
    shared_signals: Dict[str, Var] = dict()
    root_interface_vars: List[Var] = list(result.root_block.in_vars)
    root_interface_vars.extend(result.root_block.out_vars)
    # Frame internals are cable labels, not shared child ports. Their exact
    # source and destination are established by the direct BlkSig wiring.
    root_var: Var
    for root_var in root_interface_vars:
        existing_root_var: Var | None = shared_signals.get(root_var.name, None)
        if existing_root_var is None:
            shared_signals[root_var.name] = root_var
        else:
            if existing_root_var.uid != root_var.uid:
                raise ValueError(
                    "DGS structural root exposes conflicting variable "
                    f"identities for signal {root_var.name}"
                )
            else:
                pass

    child_blocks: List[Block] = list()
    child_block_by_slot_id: Dict[str, Block] = dict()
    equipment_block_by_slot_id: Dict[str, Block] = dict()
    graphical_tree_by_slot_id: Dict[str, DgsGraphicTreeResult] = dict()
    raw_direct_entries: List[ElmCompInstanceEntry] = (
        extract_elmcomp_direct_instances(
            circuit,
            result.root_element,
        )
    )
    direct_entries: List[ElmCompInstanceEntry] = get_unique_elmcomp_slot_entries(
        entries=raw_direct_entries,
    )
    if len(direct_entries) != len(raw_direct_entries):
        raise ValueError(
            "Direct ElmComp relations contain a missing, unresolved or duplicated BlkSlot"
        )
    else:
        pass
    entry: ElmCompInstanceEntry
    for entry in direct_entries:
        slot_path: Tuple[str, ...] = root_path + (str(entry.slot_id),)
        if variable_bindings is not None:
            entry.connected_inputs = list(variable_bindings.connection_map.slot_signals.get(
                (slot_path, DgsVariableCategory.INPUT), tuple()))
            entry.connected_outputs = list(variable_bindings.connection_map.slot_signals.get(
                (slot_path, DgsVariableCategory.OUTPUT), tuple()))
        else:
            pass
    event_targets_by_slot_name: Dict[str, DgsResolvedSwitchTarget] = (
        _resolve_switch_event_targets(
            circuit=circuit,
            direct_entries=direct_entries,
        )
    )

    entry: ElmCompInstanceEntry
    for entry in direct_entries:
        slot_contract_element_kinds: List[str] = (
            _extract_slot_contract_element_kinds(entry=entry)
        )
        slot_requires_dynamic_instance: bool = (
            _slot_contract_requires_dynamic_instance(
                element_kind_patterns=slot_contract_element_kinds,
            )
        )
        entry_is_dynamic_instance: bool = (
            entry.element_kind == "ElmDsl"
            or entry.element_kind == "ElmComp"
        )
        entry_matches_slot_contract: bool = False
        if entry.element_kind is None:
            pass
        else:
            entry_matches_slot_contract = _slot_contract_accepts_element_kind(
                element_kind_patterns=slot_contract_element_kinds,
                element_kind=entry.element_kind,
            )
        if not entry_matches_slot_contract and entry.element_kind == "ElmGenstat":
            # Native PV composites can reference an ElmGenstat marked as Solar.
            solar_source: ElmGenstat | None = next(
                (source for source in circuit.elmgenstats if source.ID == entry.element_id), None)
            if (solar_source is not None and solar_source.cCategory.casefold() == "solar"
                    and any(pattern in ("ElmPvsys", "ElmPvsys*") for pattern in slot_contract_element_kinds)):
                entry_matches_slot_contract = True
            else:
                pass
        else:
            pass
        # PowerFactory exports pelm only up to the last filled slot, so a slot past
        # its end is as explicitly empty as a blank pointer (User Manual, 30.2)
        explicitly_empty_slot = (
            entry.slot_index is not None
            and entry.element_id is None
            and (entry.slot_index >= len(result.root_element.pelm)
                 or normalize_dgs_pointer_id(result.root_element.pelm[entry.slot_index]) == '')
        )
        if slot_requires_dynamic_instance and not explicitly_empty_slot and (
                not entry.element_reference_is_resolved
                or (
                    not entry_is_dynamic_instance
                    and slot_filter_names_a_registered_class(
                        element_kind_patterns=slot_contract_element_kinds,
                    )
                )
        ):
            raise ValueError(
                "Direct dynamic BlkSlot has no resolved ElmDsl or ElmComp instance"
            )
        else:
            pass
        if (
                entry.element_reference_is_resolved
                and not entry_matches_slot_contract
                and slot_filter_names_a_registered_class(
                    element_kind_patterns=slot_contract_element_kinds,
                )
        ):
            raise ValueError(
                "Direct instance does not satisfy its typed BlkSlot filter"
            )
        else:
            pass

        if not entry_is_dynamic_instance:
            if entry.slot_id is None:
                pass
            else:
                # The built-in element occupies its slot like any DSL, so the
                # BlkSig ordinals wire it regardless of the cable labels. A slot
                # left empty by the export still ends the frame cables drawn to
                # it, so it gets the same ports under its own slot identity.
                port_block: Block | None = _build_dgs_equipment_slot_port_block(
                    entry=entry,
                )
                if port_block is None:
                    pass
                else:
                    equipment_block_by_slot_id[entry.slot_id] = port_block
                    if variable_bindings is None:
                        pass
                    elif entry.element_reference_is_resolved and entry.element_id is not None:
                        variable_bindings.register_interface(root_path + (entry.element_id,), port_block)
                    elif not entry.element_reference_is_resolved:
                        variable_bindings.register_interface(root_path + (entry.slot_id,), port_block)
                    else:
                        pass
        else:
            shared: DgsSharedInstance | None = graphical_indexes.shared_instances.get(
                (normalize_dgs_pointer_id(result.root_element.ID), str(entry.element_id)), None)
            if shared is not None and shared.role == DgsSharedInstanceRole.OwnerMismatch:
                raise ValueError(f"Shared DSL instance owner differs from the composite wiring it: "
                                 f"{shared.describe()}")
            elif shared is not None and shared.role == DgsSharedInstanceRole.Reference:
                # The owner builds the instance; bind_dgs_shared_instances links its outputs here.
                continue
            else:
                pass
            if entry.type_id is None:
                raise ValueError(
                    "Direct dynamic instance has no resolved BlkDef FID"
                )
            else:
                pass
            parsed_block: ParsedDgsBlockDefinition | None = (
                result.parsed_blocks.get(entry.type_id, None)
            )
            if parsed_block is None:
                raise ValueError(
                    "Direct dynamic instance references a missing parsed BlkDef"
                )
            else:
                # Some PowerFactory exports set ``isMacro=0`` on definitions
                # that still own a complete BlkRef/BlkSig graphical network.
                # The concrete graph is authoritative; formula-only blocks
                # naturally return no graphical tree and use the fallback.
                source_instance = graphical_indexes.element_by_id.get(entry.element_id)
                if isinstance(source_instance, ElmComp) and not (
                        parsed_block.blkdef.equations_raw or parsed_block.blkdef.states):
                    nested_root = build_dgs_root_block_from_circuit(
                        circuit=circuit, parsed_blocks=result.parsed_blocks,
                        root_name=None, root_dgs_id=source_instance.ID)
                    nested_build = build_direct_root_elmcomp_block(
                        circuit, nested_root, graphical_indexes,
                        initialization=initialization, instance_path=root_path + (source_instance.ID,),
                        ancestor_ids=ancestor_ids)
                    nested_results.append((source_instance, nested_build))
                    child_block = nested_build.root_block
                    internalize_initialized_dgs_slot_inputs(
                        child_block, parsed_block, entry, initialization,
                        instance_path=root_path + (str(entry.element_id),))
                    child_blocks.append(child_block)
                    if entry.slot_id is not None:
                        child_block_by_slot_id[entry.slot_id] = child_block
                    continue

                graphical_tree: DgsGraphicTreeResult | None = (
                    extract_root_slot_graphical_tree_from_circuit(
                        circuit=circuit,
                        result=result,
                        slot_name=str(entry.slot_name or entry.type_name or ""),
                        slot_dgs_id=entry.slot_id,
                        graphical_indexes=graphical_indexes,
                        initialization=initialization,
                        instance_path=root_path + (str(entry.element_id),),
                    )
                )

                if graphical_tree is None:
                    # Seed only the explicit root interface. Each slot gets its
                    # own table: identical local port names in sibling instances
                    # do not establish a cable or a shared measurement.
                    child_block: Block = build_block_from_parsed(
                        parsed_block,
                        dict(shared_signals),
                        parameter_values=entry.require_parameter_values(),
                        event_targets_by_slot_name=event_targets_by_slot_name,
                        instance_dgs_id=entry.element_id,
                        lookup_tables=entry.lookup_tables,
                        initialization=initialization,
                        instance_path=root_path + (str(entry.element_id),),
                    )
                else:
                    if len(
                            graphical_tree.parent_bindings.unresolved_input_names
                    ) > 0:
                        unresolved_input_names: str = ", ".join(
                            graphical_tree.parent_bindings.unresolved_input_names
                        )
                        raise ValueError(
                            "Direct graphical dynamic instance has unresolved "
                            f"live inputs: {unresolved_input_names}"
                        )
                    else:
                        pass
                    child_block = graphical_tree.view_block
                    interface_var: Var
                    interface_vars: List[Var] = list(child_block.in_vars)
                    interface_vars.extend(child_block.out_vars)
                    for interface_var in interface_vars:
                        shared_interface_var: Var | None = shared_signals.get(
                            interface_var.name,
                            None,
                        )
                        if shared_interface_var is None:
                            pass
                        else:
                            # The root and its graphical child must expose one
                            # variable identity for every shared public port.
                            initialization.connect(interface_var, shared_interface_var)
                            child_block.update_model(
                                interface_var,
                                shared_interface_var,
                            )
                            if variable_bindings is not None:
                                variable_bindings.replace_variables(list(((interface_var, shared_interface_var),)))
                            else:
                                pass

                    if entry.slot_id is None:
                        pass
                    else:
                        graphical_tree_by_slot_id[entry.slot_id] = (
                            graphical_tree
                        )

                # A type definition may declare private initialized setpoints
                # as inputs even though the concrete slot omits them from its
                # public interface. Apply the same typed slot rule to formula
                # and graphical children; adapters must not special-case names.
                internalize_initialized_dgs_slot_inputs(
                    block=child_block,
                    parsed=parsed_block,
                    entry=entry,
                    initialization=initialization,
                )

                child_blocks.append(child_block)
                if entry.slot_id is None:
                    pass
                else:
                    child_block_by_slot_id[entry.slot_id] = child_block

    # Every source endpoint has already been resolved by DgsCircuit. Runtime
    # construction only registers concrete variables and applies that plan.
    if variable_bindings is not None:
        variable_bindings.apply_connections(root_path)
    else:
        pass

    # The importer completes the sole root Block without cloning its Var objects.
    if len(result.root_block.children) > 0:
        raise ValueError("DGS root Block was already materialized")
    else:
        result.root_block.children = child_blocks
    root_block: Block = result.root_block
    if owns_initialization:
        initialization.materialize(root_block)
    if variable_bindings is not None and owns_initialization:
        variable_bindings.validate(root_path)
    else:
        pass

    # The outer ElmComp frame is also a structural projection. Retain only
    # internals reached by executable child semantics so graphical cable labels
    # cannot create free solver columns after the direct children are attached.
    root_block.algebraic_vars = (
        _retain_referenced_structural_algebraic_vars(
            parent_block=root_block,
        )
    )
    # Only a complete root exposes all consumers of private polar intermediates.
    simplify_dgs_cartesian_rotations(root_block)
    build_result = DgsDirectRootBuildResult(
        root_block=root_block,
        child_block_by_slot_id=child_block_by_slot_id,
        graphical_tree_by_slot_id=graphical_tree_by_slot_id,
        direct_entries=direct_entries,
        equipment_block_by_slot_id=equipment_block_by_slot_id,
        variable_bindings=variable_bindings,
        event_sources=initialization.event_sources,
    )
    build_result.instance_path = root_path
    build_result.nested_results = nested_results
    return build_result


def _build_dgs_equipment_slot_port_block(
        entry: ElmCompInstanceEntry,
) -> Block | None:
    """Materialize the ports of one built-in element slot.

    The ports are the signals the BlkSlot declares, so no element class is named
    here. They carry no equations: the element adapter owns the physics. A port
    left without a cable keeps its own variable, so the adapter can tell an
    open input from one fed by a controller. Only a slot that just receives
    commands gets ports: signals an element feeds back keep the controller
    names, and a repeated signal has ambiguous ordinals.

    :param entry: Direct relation of a resolved built-in element slot.
    :return: Port block whose inputs follow the slot connector order, or
        ``None`` when the slot feeds signals back or repeats one.
    """
    signal_names: List[str] = entry.get_slot_signal_components(direction=DgsSlotSignalDirection.Input)
    if (
            len(signal_names) == 0
            or len(set(signal_names)) != len(signal_names)
            or len(entry.get_slot_signal_components(direction=DgsSlotSignalDirection.Output)) > 0
    ):
        return None
    else:
        pass

    return Block(
        name=str(entry.slot_name or entry.element_kind or ""),
        in_vars=list([Var(name=signal_name) for signal_name in signal_names]),
    )


def build_dgs_element_index(
        circuit: DgsCircuit,
        excluded_element_ids: Set[str] | None = None,
) -> dict[str, object]:
    """
    Build a flat DGS object index by identifier.

    :param circuit: Parsed DGS circuit.
    :param excluded_element_ids: Ambiguous root identifiers already rejected
        by the owning import stage.
    :return: Dictionary from identifier to object.
    """
    effective_excluded_element_ids: Set[str]
    if excluded_element_ids is None:
        effective_excluded_element_ids = set()
    else:
        effective_excluded_element_ids = excluded_element_ids

    # pElm can reference dynamic or physical objects. The circuit keeps one
    # shared FID index, so this call costs a copy instead of a full walk.
    shared_index: Dict[str, DGSElement]
    duplicates: List[str]
    shared_index, duplicates = circuit.get_shared_element_index()

    # A duplicated FID is ambiguous unless the import stage already rejected it.
    duplicate_id: str
    for duplicate_id in duplicates:
        if duplicate_id in effective_excluded_element_ids:
            pass
        else:
            raise ValueError(f"DGS element FID is duplicated: {duplicate_id}")

    element_by_id: dict[str, object]
    if len(effective_excluded_element_ids) == 0:
        element_by_id = dict(shared_index)
    else:
        element_by_id = dict()
        element_id: str
        element: DGSElement
        for element_id, element in shared_index.items():
            if element_id in effective_excluded_element_ids:
                pass
            else:
                element_by_id[element_id] = element

    return element_by_id


def _build_blkdef_index(circuit: DgsCircuit) -> dict[str, BlkDef]:
    """
    Build a BlkDef index by identifier.

    :param circuit: Parsed DGS circuit.
    :return: Dictionary from BlkDef identifier to BlkDef.
    """
    blkdef_by_id: dict[str, BlkDef] = dict()

    for blkdef in circuit.blkdefs:
        existing_blkdef: BlkDef | None = blkdef_by_id.get(blkdef.ID, None)
        if existing_blkdef is None:
            blkdef_by_id[blkdef.ID] = blkdef
        else:
            raise ValueError(
                f"DGS BlkDef FID is duplicated: {blkdef.ID}"
            )

    return blkdef_by_id


def _build_graphic_node_index(circuit: DgsCircuit) -> dict[str, object]:
    """
    Build index of graphical-model DGS nodes by identifier.

    :param circuit: Parsed DGS circuit.
    :return: Mapping from node id to graphic object.
    """
    node_by_id: dict[str, object] = dict()

    for obj in circuit.blkdefs:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkrefs:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkslots:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkfroms:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkgotos:
        node_by_id[obj.ID] = obj
    for obj in circuit.blksums:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkdivs:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkmuls:
        node_by_id[obj.ID] = obj
    for obj in circuit.blkswts:
        node_by_id[obj.ID] = obj

    return node_by_id


def _build_standalone_block_occurrence(blkref: BlkRef,
                                       blkdef_by_id: dict[str, BlkDef],
                                       adjacency: dict[str, set[str]]) -> DgsStandaloneBlockOccurrence | None:
    """
    Build one standalone block occurrence from one BlkRef object.

    :param blkref: Source BlkRef occurrence.
    :param blkdef_by_id: BlkDef lookup by identifier.
    :param adjacency: Graphical adjacency by node id.
    :returns: Standalone block occurrence or None when the BlkRef is invalid.
    """
    if blkref.typ_id not in blkdef_by_id:
        return None
    else:
        blkdef: BlkDef = blkdef_by_id[blkref.typ_id]
        component: set[str] = _graphic_connected_component(adjacency, blkref.ID)
        connected: bool = len(component) > 1
        sample_display_name: str = blkref.cdisName if blkref.cdisName != '' else blkdef.loc_name
        return DgsStandaloneBlockOccurrence(
            blkref_id=blkref.ID,
            typ_id=blkref.typ_id,
            blkdef_name=blkdef.loc_name,
            sample_display_name=sample_display_name,
            connected=connected,
        )


def _extract_typ_id_from_catalog_module_filename(module_filename: str) -> str | None:
    """
    Extract the typ_id prefix from one catalog module filename.

    :param module_filename: Catalog module filename.
    :returns: Extracted typ_id or None when the filename does not match the expected pattern.
    """
    match_obj = re.fullmatch(r"typ_(\d+)__.+\.py", module_filename)
    if match_obj is None:
        return None
    else:
        return match_obj.group(1)


def _build_catalog_entry_info_by_typ_id() -> Dict[str, tuple[Sequence[str], str | None]]:
    """
    Build the standalone catalog metadata lookup by typ_id from the shipped basic block catalog.

    :returns: Unsupported-lines and build-error tuple by typ_id.
    """
    info_by_typ_id: Dict[str, tuple[Sequence[str], str | None]] = dict()
    descriptor: object
    for descriptor in get_basic_block_catalog_descriptors():
        module_filename: str = descriptor.module_filename
        typ_id: str | None = _extract_typ_id_from_catalog_module_filename(module_filename)
        if typ_id is None:
            pass
        else:
            info_by_typ_id[typ_id] = (tuple(descriptor.unsupported_lines), None)

    return info_by_typ_id


def list_dgs_blkref_catalog_occurrences_from_circuit(
        circuit: DgsCircuit,
) -> List[DgsStandaloneBlockOccurrence]:
    """
    List standalone block occurrences from one already loaded DGS circuit.

    :param circuit: Already loaded DGS circuit.
    :return: Valid ``BlkRef`` occurrences with their connection state.
    """
    adjacency: Dict[str, Set[str]] = _build_blksig_adjacency(circuit=circuit)
    blkdef_by_id: Dict[str, BlkDef] = _build_blkdef_index(circuit=circuit)
    occurrences: List[DgsStandaloneBlockOccurrence] = list()
    blkref: BlkRef

    for blkref in circuit.blkrefs:
        occurrence: DgsStandaloneBlockOccurrence | None = (
            _build_standalone_block_occurrence(
                blkref=blkref,
                blkdef_by_id=blkdef_by_id,
                adjacency=adjacency,
            )
        )
        if occurrence is None:
            pass
        else:
            occurrences.append(occurrence)

    return occurrences


def list_dgs_blkref_catalog_occurrences(dgs_path: str) -> List[DgsStandaloneBlockOccurrence]:
    """
    List every BlkRef occurrence that belongs to the standalone DGS block catalog.

    :param dgs_path: Source DGS file.
    :returns: Standalone block occurrences.
    """
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(dgs_path)
    return list_dgs_blkref_catalog_occurrences_from_circuit(circuit=circuit)


def _build_standalone_catalog_entry(typ_id: str,
                                    occurrences: List[DgsStandaloneBlockOccurrence],
                                    parsed_blocks: Dict[str, ParsedDgsBlockDefinition],
                                    catalog_info_by_typ_id: Dict[str, tuple[Sequence[str], str | None]]) -> DgsStandaloneBlockCatalogEntry:
    """
    Build one aggregated standalone block catalog entry.

    :param typ_id: Referenced BlkDef identifier.
    :param occurrences: Occurrences for the given type id.
    :param parsed_blocks: Parsed blocks by identifier.
    :returns: Aggregated catalog entry.
    """
    parsed_block: ParsedDgsBlockDefinition = parsed_blocks[typ_id]
    build_error: str | None = None
    unsupported_lines: List[str] = list(parsed_block.unsupported_lines)

    if typ_id in catalog_info_by_typ_id:
        stored_unsupported_lines, stored_build_error = catalog_info_by_typ_id[typ_id]
        unsupported_lines = list(stored_unsupported_lines)
        build_error = stored_build_error
    else:
        shared_signals: Dict[str, Var] = dict()
        try:
            build_block_from_parsed(parsed_block, shared_signals)
        except Exception as exc:
            build_error = str(exc)

    connected_occurrence_count: int = 0
    isolated_occurrence_count: int = 0
    occurrence: DgsStandaloneBlockOccurrence
    for occurrence in occurrences:
        if occurrence.connected:
            connected_occurrence_count += 1
        else:
            isolated_occurrence_count += 1

    return DgsStandaloneBlockCatalogEntry(
        typ_id=typ_id,
        blkdef_name=parsed_block.blkdef.loc_name,
        sample_display_name=occurrences[0].sample_display_name,
        occurrence_count=len(occurrences),
        isolated_occurrence_count=isolated_occurrence_count,
        connected_occurrence_count=connected_occurrence_count,
        unsupported_lines=unsupported_lines,
        build_error=build_error,
    )


def _get_standalone_catalog_entry_numeric_type_id(
        entry: DgsStandaloneBlockCatalogEntry,
) -> int:
    """Return the numeric DGS type identifier used for catalogue ordering.

    :param entry: Standalone catalogue entry to order.
    :return: Numeric DGS type identifier.
    """
    return int(entry.typ_id)


def build_dgs_standalone_block_catalog_from_circuit(
        circuit: DgsCircuit,
        parsed_blocks: Dict[str, ParsedDgsBlockDefinition],
        isolated_only: bool = True,
) -> List[DgsStandaloneBlockCatalogEntry]:
    """
    Build the standalone block catalogue from one already loaded DGS circuit.

    :param circuit: Already loaded DGS circuit.
    :param parsed_blocks: Definitions previously parsed from ``circuit``.
    :param isolated_only: Exclude occurrences connected to a graphical model.
    :return: Aggregated catalogue entries ordered by numeric DGS type id.
    """
    catalog_info_by_type_id: Dict[str, tuple[Sequence[str], str | None]] = (
        _build_catalog_entry_info_by_typ_id()
    )
    occurrences: List[DgsStandaloneBlockOccurrence] = (
        list_dgs_blkref_catalog_occurrences_from_circuit(circuit=circuit)
    )
    occurrences_by_type_id: Dict[str, List[DgsStandaloneBlockOccurrence]] = dict()
    occurrence: DgsStandaloneBlockOccurrence

    for occurrence in occurrences:
        if isolated_only and occurrence.connected:
            pass
        else:
            if occurrence.typ_id not in occurrences_by_type_id:
                occurrences_by_type_id[occurrence.typ_id] = list()
            else:
                pass
            occurrences_by_type_id[occurrence.typ_id].append(occurrence)

    entries: List[DgsStandaloneBlockCatalogEntry] = list()
    type_id: str
    grouped_occurrences: List[DgsStandaloneBlockOccurrence]
    for type_id, grouped_occurrences in occurrences_by_type_id.items():
        entries.append(
            _build_standalone_catalog_entry(
                typ_id=type_id,
                occurrences=grouped_occurrences,
                parsed_blocks=parsed_blocks,
                catalog_info_by_typ_id=catalog_info_by_type_id,
            )
        )

    entries.sort(key=_get_standalone_catalog_entry_numeric_type_id)
    return entries


def build_dgs_standalone_block_catalog(
        dgs_path: str,
        isolated_only: bool = True,
) -> List[DgsStandaloneBlockCatalogEntry]:
    """
    Build the aggregated standalone DGS block catalog.

    :param dgs_path: Source DGS file.
    :param isolated_only: Keep only isolated occurrences when ``True``.
    :returns: Aggregated catalog entries.
    """
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(dgs_path)
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition] = (
        parse_dgs_block_definitions_from_circuit(circuit=circuit)
    )
    return build_dgs_standalone_block_catalog_from_circuit(
        circuit=circuit,
        parsed_blocks=parsed_blocks,
        isolated_only=isolated_only,
    )


def build_standalone_blkdef_block(
        dgs_path: str,
        typ_id: str,
        block_name: str | None = None,
) -> Block:
    """
    Build one domain-neutral symbolic block from a DGS block definition.

    :param dgs_path: Source DGS file.
    :param typ_id: Exact DGS identifier of the required ``BlkDef``.
    :param block_name: Optional block name overriding the DGS name.
    :return: Materialized symbolic block.
    :raises ValueError: When the requested ``BlkDef`` does not exist.
    """
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(dgs_path)
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition] = (
        parse_dgs_block_definitions_from_circuit(circuit=circuit)
    )

    if typ_id not in parsed_blocks:
        raise ValueError(
            f"DGS block definition '{typ_id}' was not found in '{dgs_path}'."
        )

    return build_standalone_blkdef_block_from_parsed_block(
        parsed_block=parsed_blocks[typ_id],
        block_name=block_name,
    )


def build_standalone_blkdef_block_from_parsed_block(
        parsed_block: ParsedDgsBlockDefinition,
        block_name: str | None = None,
) -> Block:
    """
    Build one domain-neutral symbolic block from a parsed DGS definition.

    A standalone ``BlkDef`` contains equations but does not establish whether
    they will be used by an RMS or EMT simulation. The importer selects and
    validates that target domain after this parser boundary.

    :param parsed_block: Parsed DGS block definition.
    :param block_name: Optional block name overriding the DGS name.
    :return: Materialized symbolic block containing the parsed equations.
    :raises UnsupportedDgsExpression: When any source statement was not parsed.
    """
    if len(parsed_block.unsupported_lines) > 0:
        unsupported_syntax: str = "; ".join(parsed_block.unsupported_lines)
        raise UnsupportedDgsExpression(
            f"DGS block definition '{parsed_block.blkdef.loc_name}' contains "
            f"unsupported syntax: {unsupported_syntax}"
        )

    resolved_block_name: str
    if block_name is None:
        resolved_block_name = parsed_block.blkdef.loc_name
    else:
        resolved_block_name = str(block_name)

    runtime_block: Block = build_block_from_parsed(
        parsed=parsed_block,
        shared_signals=dict(),
    )
    runtime_block.name = resolved_block_name
    return runtime_block


def _build_blksig_adjacency(circuit: DgsCircuit) -> dict[str, set[str]]:
    """
    Build undirected adjacency graph over graphical nodes connected by BlkSig.

    :param circuit: Parsed DGS circuit.
    :return: Undirected adjacency map.
    """
    adjacency: dict[str, set[str]] = dict()

    for sig in circuit.blksigs:
        src = sig.pnodfrom.strip() if isinstance(sig.pnodfrom, str) else ''
        dst = sig.pnodto.strip() if isinstance(sig.pnodto, str) else ''

        if src == '' or dst == '':
            pass
        else:
            _append_to_string_set_map(adjacency, src, dst)
            _append_to_string_set_map(adjacency, dst, src)

    return adjacency


def _graphic_connected_component(adjacency: dict[str, set[str]], root_id: str) -> set[str]:
    """
    Return the connected component of a root graphical node.

    :param adjacency: Undirected graphical adjacency.
    :param root_id: Root node identifier.
    :return: Connected component node ids.
    """
    visited: set[str] = set()
    frontier: list[str] = [root_id]

    while frontier:
        node_id = frontier.pop()
        if node_id in visited:
            pass
        else:
            visited.add(node_id)
            for nxt in adjacency.get(node_id, set()):
                if nxt not in visited:
                    frontier.append(nxt)
                else:
                    pass

    return visited


def _graphic_node_label(node: object) -> str:
    """
    Return a human-readable label for a graphical node.

    :param node: DGS graphical node.
    :return: Display label.
    """
    if isinstance(node, BlkRef):
        return node.cdisName if node.cdisName != '' else node.typ_id
    if isinstance(node, BlkSum):
        return node.loc_name
    if isinstance(node, BlkDiv):
        return node.loc_name
    if isinstance(node, BlkMul):
        return node.loc_name
    if isinstance(node, BlkSwt):
        return node.loc_name
    if isinstance(node, BlkFrom):
        return node.loc_name
    if isinstance(node, BlkGoto):
        return node.loc_name
    if isinstance(node, BlkSlot):
        return node.loc_name
    if isinstance(node, BlkDef):
        return node.loc_name
    return str(node)


def _graphic_node_kind(node: object) -> str:
    """
    Return a short kind label for a graphical node.

    :param node: DGS graphical node.
    :return: Kind label.
    """
    if isinstance(node, BlkRef):
        return 'BlkRef'
    if isinstance(node, BlkSum):
        return 'BlkSum'
    if isinstance(node, BlkDiv):
        return 'BlkDiv'
    if isinstance(node, BlkMul):
        return 'BlkMul'
    if isinstance(node, BlkSwt):
        return 'BlkSwt'
    if isinstance(node, BlkFrom):
        return 'BlkFrom'
    if isinstance(node, BlkGoto):
        return 'BlkGoto'
    if isinstance(node, BlkSlot):
        return 'BlkSlot'
    if isinstance(node, BlkDef):
        return 'BlkDef'
    return type(node).__name__


def _build_graphic_node_signal_map(circuit: DgsCircuit) -> dict[str, set[str]]:
    """
    Collect normalized signal labels attached to each graphical node through BlkSig and BlkFrom definitions.

    :param circuit: Parsed DGS circuit.
    :return: Mapping from node id to normalized signal labels.
    """
    node_signals: dict[str, set[str]] = dict()

    for sig in circuit.blksigs:
        sig_name = normalize_graph_signal_name(sig.loc_name)
        if sig_name == '':
            pass
        else:
            if isinstance(sig.pnodfrom, str) and sig.pnodfrom.strip() != '':
                _append_to_string_set_map(node_signals, sig.pnodfrom.strip(), sig_name)
            else:
                pass

            if isinstance(sig.pnodto, str) and sig.pnodto.strip() != '':
                _append_to_string_set_map(node_signals, sig.pnodto.strip(), sig_name)
            else:
                pass

    for blk_from in circuit.blkfroms:
        for sig_name in blk_from.signals:
            clean = normalize_graph_signal_name(sig_name)
            if clean != '':
                _append_to_string_set_map(node_signals, blk_from.ID, clean)

    for blk_goto in circuit.blkgotos:
        for sig_name in blk_goto.signals:
            clean = normalize_graph_signal_name(sig_name)
            if clean != '':
                _append_to_string_set_map(node_signals, blk_goto.ID, clean)

    return node_signals


def _get_dgs_connection_map(circuit: DgsCircuit, indexes: DgsGraphicalIndexes) -> DgsDynamicConnectionMap:
    """Share one source map across parser assemblies in this import.

    :param circuit: Authoritative parsed source.
    :param indexes: Import-local source indexes.
    :return: Lazily constructed source map.
    """
    if indexes.connection_map is None:
        indexes.connection_map = build_dynamic_connection_map(circuit)
    else:
        pass
    return indexes.connection_map


def build_dgs_graphical_indexes(
    circuit: DgsCircuit,
    excluded_element_ids: Set[str] | None = None,
) -> DgsGraphicalIndexes:
    """Build graphical indexes once for every slot in one DGS import.

    :param circuit: Already parsed DGS circuit.
    :param excluded_element_ids: Ambiguous roots rejected before indexing.
    :return: Immutable graphical lookup indexes.
    """
    return DgsGraphicalIndexes(
        adjacency=_build_blksig_adjacency(circuit=circuit),
        node_by_id=_build_graphic_node_index(circuit=circuit),
        node_signals=_build_graphic_node_signal_map(circuit=circuit),
        element_by_id=build_dgs_element_index(
            circuit=circuit,
            excluded_element_ids=excluded_element_ids,
        ),
        shared_instances=build_dgs_shared_instances(circuit=circuit),
        cable_node_ids=_build_cable_node_ids(circuit=circuit),
    )


def _build_cable_node_ids(circuit: DgsCircuit) -> Set[str]:
    """Collect every node a graphical signal starts or ends at.

    Each graphical occurrence asks whether a cable touches its definition;
    answering from this set avoids scanning every BlkSig per occurrence.

    :param circuit: Already parsed DGS circuit.
    :return: Normalised pnodfrom and pnodto identifiers of all BlkSigs.
    """
    node_ids: Set[str] = set()
    for signal in circuit.blksigs:
        node_ids.add(normalize_dgs_pointer_id(signal.pnodfrom))
        node_ids.add(normalize_dgs_pointer_id(signal.pnodto))
    return node_ids


def _materialize_graphical_parent_initialization(
        initialization: DgsGraphicalInitialization,
        instance_path: Tuple[str, ...],
) -> DgsGraphicalParentBindingResult:
    """Apply disconnected defaults from the central plan to pending initialization.

    :param initialization: Registered runtime variables and pending conditions.
    :param instance_path: Exact macro occurrence.
    :return: Resolved, disconnected and unresolved parent signal names.
    """
    resolved: Set[str] = set()
    disconnected: Set[str] = set()
    if initialization.bindings is None:
        raise ValueError("Graphical initialization requires the central DGS connection map")
    else:
        bindings: DgsVariableBindings = initialization.bindings
        relation: DgsDynamicRelation
        for relation in bindings.connection_map.relations:
            if relation.instance_path != instance_path or relation.kind not in (
                    DgsRelationKind.INTERNAL_SIGNAL, DgsRelationKind.DISCONNECTED_INPUT):
                pass
            else:
                target: DgsDynamicVariable = bindings.connection_map.variables[relation.right]
                resolved.add(target.name)
                if relation.kind == DgsRelationKind.DISCONNECTED_INPUT:
                    source: DgsVariableBinding | None = bindings.bindings.get(relation.left, None)
                    if source is not None:
                        source.owner.event_dict[source.variable] = Const(0.0)
                        disconnected.add(target.name)
                    else:
                        pass
                else:
                    pass
        return DgsGraphicalParentBindingResult(sorted(resolved), sorted(disconnected),
            list(bindings.connection_map.unresolved_inputs.get(instance_path, tuple())))


def _mapped_graphical_connections(
        bindings: DgsVariableBindings,
        instance_path: Tuple[str, ...],
        parent: Block,
        child_blocks: Dict[str, Block],
) -> Tuple[List[GraphicConnectionInstruction], List[Var]]:
    """Project the central source plan onto the constructed graphical interface.

    :param bindings: Registered variables and their authoritative source map.
    :param instance_path: Exact macro occurrence.
    :param parent: Constructed macro boundary.
    :param child_blocks: Materialized children by source FID.
    :return: View instructions and the mapped public output variables.
    """
    connections: List[GraphicConnectionInstruction] = list()
    outputs: List[Var] = list(parent.out_vars)
    source_binding: DgsVariableBinding
    target_binding: DgsVariableBinding
    kind: DgsRelationKind
    for source_binding, target_binding, kind in bindings.mapped_connections(instance_path, include_aliases=False):
        if kind not in (DgsRelationKind.CABLE, DgsRelationKind.ROUTE, DgsRelationKind.SIGNAL_ALIAS):
            pass
        else:
            source: DgsDynamicVariable = bindings.connection_map.variables[source_binding.declaration_index]
            target: DgsDynamicVariable = bindings.connection_map.variables[target_binding.declaration_index]
            if target.instance_path == instance_path and target.category == DgsVariableCategory.OUTPUT:
                outputs[target.position] = source_binding.variable
            elif len(target.instance_path) == len(instance_path) + 1 and target.instance_path[-1] in child_blocks:
                consumer_id: str = target.instance_path[-1]
                consumer: Block = child_blocks[consumer_id]
                runtime_index: int | None = None
                position: int
                variable: Var
                for position, variable in enumerate(consumer.in_vars):
                    if variable is target_binding.variable:
                        runtime_index = position
                    else:
                        pass
                if runtime_index is None:
                    pass
                elif source.instance_path == instance_path and source.category == DgsVariableCategory.INPUT:
                    connections.append(GraphicConnectionInstruction(consumer_id, target.name,
                        'root_input', runtime_index, source_root_name=source.name))
                elif source.instance_path[:-1] == instance_path and source.category == DgsVariableCategory.OUTPUT:
                    connections.append(GraphicConnectionInstruction(consumer_id, target.name,
                        'block_output', runtime_index, source.name, source.position, source.instance_path[-1]))
                else:
                    pass
            else:
                pass
    return connections, outputs


def _build_sum_block_from_graphic_node(blk_sum: BlkSum, circuit: DgsCircuit) -> Tuple[Block, List[str], List[str]]:
    input_terms, outputs = blk_sum_signal_specs(blk_sum, circuit)

    if len(outputs) == 0:
        output_name = _safe_name(blk_sum.loc_name if blk_sum.loc_name != '' else blk_sum.ID)
        outputs = [output_name]

    out_var = Var(name=outputs[0])
    in_vars: List[Var] = list()
    rhs: Expr = Const(0.0)
    input_names: List[str] = list()

    for input_name, coeff in input_terms:
        in_var = Var(name=input_name)
        in_vars.append(in_var)
        input_names.append(input_name)
        rhs = rhs + (Const(coeff) * in_var)

    block = Block(
        algebraic_eqs=[out_var - rhs],
        algebraic_vars=[out_var],
        in_vars=in_vars,
        out_vars=[out_var],
        name=blk_sum.loc_name if blk_sum.loc_name != '' else 'Sum',
    )
    return block, input_names, outputs


def build_graphical_arithmetic_block(
        node: BlkMul | BlkDiv,
        circuit: DgsCircuit,
) -> Tuple[
    Block,
    List[str],
    List[str],
    Dict[Tuple[DgsGraphicalConnectorKind, int], int],
]:
    """
    Materialize one native multiplication or left-associative division node.

    Multiplication consumes every ordered input. Division treats port zero as
    the numerator and divides successively by the remaining input ports,
    matching PowerFactory graphical-block semantics.

    :param node: Parsed native arithmetic record.
    :param circuit: Parsed DGS circuit containing its signal rows.
    :return: Symbolic block, ordered interface names and exact input-port map.
    """
    incoming_signals: List[Tuple[int, str]]
    outgoing_signals: List[Tuple[int, str]]
    incoming_signals, outgoing_signals = collect_graphical_operator_signal_specs(
        node=node,
        circuit=circuit,
    )
    input_vars: List[Var] = list()
    input_names: List[str] = list()
    input_index_by_connector: Dict[
        Tuple[DgsGraphicalConnectorKind, int],
        int,
    ] = dict()
    input_port_index: int
    input_name: str

    # Compact runtime inputs while retaining each raw graphical port index.
    for input_port_index, input_name in incoming_signals:
        runtime_input_index: int = len(input_vars)
        input_vars.append(Var(name=input_name))
        input_names.append(input_name)
        input_index_by_connector[
            (DgsGraphicalConnectorKind.Input, input_port_index)
        ] = runtime_input_index

    # Build the deterministic arithmetic expression in exported port order.
    if len(input_vars) == 0:
        operator_rhs: Expr = Const(0.0)
    else:
        operator_rhs = input_vars[0]
        following_input: Var
        for following_input in input_vars[1:]:
            if isinstance(node, BlkMul):
                operator_rhs = operator_rhs * following_input
            else:
                operator_rhs = operator_rhs / following_input

    output_names: List[str] = list()
    output_vars: List[Var] = list()
    _output_port_index: int
    output_name: str

    # Multiple graphical output dots expose the same arithmetic result.
    for _output_port_index, output_name in outgoing_signals:
        if output_name in output_names:
            pass
        else:
            output_names.append(output_name)
            output_vars.append(Var(name=output_name))
    if len(output_vars) == 0:
        fallback_output_name: str = _safe_name(
            node.loc_name if node.loc_name != '' else node.ID
        )
        output_names.append(fallback_output_name)
        output_vars.append(Var(name=fallback_output_name))
    else:
        pass

    algebraic_equations: List[Expr] = list()
    post_init_seed_eqs: Dict[Var, Expr] = dict()
    output_var: Var

    # Seed and steady-state equations must share the exact same expression.
    for output_var in output_vars:
        algebraic_equations.append(output_var - operator_rhs)
        post_init_seed_eqs[output_var] = operator_rhs

    if node.loc_name != '':
        operator_name: str = node.loc_name
    elif isinstance(node, BlkMul):
        operator_name = 'Multiplication'
    else:
        operator_name = 'Division'
    block: Block = Block(
        algebraic_eqs=algebraic_equations,
        algebraic_vars=output_vars,
        in_vars=input_vars,
        out_vars=output_vars,
        post_init_seed_eqs=post_init_seed_eqs,
        name=operator_name,
    )
    return block, input_names, output_names, input_index_by_connector


def build_graphical_switch_block(
        node: BlkSwt,
        circuit: DgsCircuit,
) -> Tuple[
    Block,
    List[str],
    List[str],
    Dict[Tuple[DgsGraphicalConnectorKind, int], int],
]:
    """
    Materialize one native two-input graphical switch.

    A control value up to ``0.5`` retains the default input; a larger value
    selects the changed input. ``iNeg`` swaps those two positions.

    :param node: Parsed native switch record.
    :param circuit: Parsed DGS circuit containing its signal rows.
    :return: Symbolic block, ordered interface names and exact input-port map.
    """
    ordered_data_inputs, control_connector, control_name, outputs_by_port = get_graphical_switch_signal_specs(node, circuit)

    input_vars: List[Var] = list()
    data_input_vars: List[Var] = list()
    input_names: List[str] = list()
    input_index_by_connector: Dict[
        Tuple[DgsGraphicalConnectorKind, int],
        int,
    ] = dict()
    data_port: int
    data_name: str

    # Preserve the raw data-pin identity while compacting runtime inputs.
    for data_port, data_name in ordered_data_inputs[:2]:
        input_index_by_connector[
            (DgsGraphicalConnectorKind.Input, data_port)
        ] = len(input_vars)
        data_input_var: Var = Var(name=data_name)
        input_vars.append(data_input_var)
        data_input_vars.append(data_input_var)
        input_names.append(data_name)
    if control_name == '':
        control_expression: Expr = Const(0.0)
    else:
        input_index_by_connector[control_connector] = len(input_vars)
        control_var: Var = Var(name=control_name)
        input_vars.append(control_var)
        input_names.append(control_name)
        control_expression = control_var

    # Missing data pins remain deterministic instead of creating a partial block.
    if len(data_input_vars) == 0:
        default_expression: Expr = Const(0.0)
        changed_expression: Expr = Const(0.0)
    else:
        default_expression = data_input_vars[0]
        if len(data_input_vars) >= 2:
            changed_expression = data_input_vars[1]
        else:
            changed_expression = default_expression
    # Inversion changes the default position without changing control polarity.
    if int(node.iNeg) == 0:
        pass
    else:
        swapped_expression: Expr = default_expression
        default_expression = changed_expression
        changed_expression = swapped_expression

    switched_position: Expr = heaviside(control_expression - Const(0.5))
    switch_rhs: Expr = (
        (Const(1.0) - switched_position) * default_expression
        + switched_position * changed_expression
    )
    ordered_outputs: List[Tuple[int, str]] = sorted(outputs_by_port.items())
    if len(ordered_outputs) == 0:
        output_name: str = _safe_name(
            node.loc_name if node.loc_name != '' else node.ID
        )
    else:
        output_name = ordered_outputs[0][1]
    output_var: Var = Var(name=output_name)
    block_name: str = node.loc_name if node.loc_name != '' else 'Switch'
    block: Block = Block(
        algebraic_eqs=list([output_var - switch_rhs]),
        algebraic_vars=list([output_var]),
        in_vars=input_vars,
        out_vars=list([output_var]),
        post_init_seed_eqs=dict([(output_var, switch_rhs)]),
        name=block_name,
    )
    return block, input_names, list([output_name]), input_index_by_connector


def extract_elmcomp_direct_instances(
    circuit: DgsCircuit,
    root_element: ElmComp,
) -> list[ElmCompInstanceEntry]:
    """
    Extract direct root instances from ElmComp pblk/pelm relations.

    Unpaired rows remain in the result as source evidence. Consumers must use
    :func:`get_unambiguous_elmcomp_direct_instances` before materialization.

    :param circuit: Parsed DGS circuit.
    :param root_element: Root ElmComp.
    :return: Direct instance list, including incomplete source relations.
    """
    element_by_id: dict[str, object] = build_dgs_element_index(circuit)
    blkdef_by_id: dict[str, BlkDef] = _build_blkdef_index(circuit)

    entries: list[ElmCompInstanceEntry] = list()

    len_pblk: int = len(root_element.pblk)
    len_pelm: int = len(root_element.pelm)

    if len_pblk >= len_pelm:
        n_pairs: int = len_pblk
    else:
        n_pairs = len_pelm

    idx: int
    for idx in range(n_pairs):
        if idx < len_pblk:
            slot_id: str | None = root_element.pblk[idx]
        else:
            slot_id = None
        if idx < len_pelm:
            element_id: str | None = root_element.pelm[idx]
        else:
            element_id = None

        slot_name: str | None
        element_name: str | None
        element_kind: str | None
        element_outserv: int | None
        type_id: str | None
        type_name: str | None
        parameter_values: Dict[
            str,
            float | int | bool | str | complex | None,
        ]
        slot_element: str | None
        slot_filter: str | None
        slot_outputs: List[str]
        slot_inputs: List[str]
        slot_reference_is_resolved: bool
        element_reference_is_resolved: bool
        lookup_tables: Dict[str, DgsLookupTable] = dict()
        ignored_parameter_names: Tuple[str, ...] = tuple()
        parameter_problems: Tuple[str, ...] = tuple()

        if slot_id is not None:
            slot_obj: object | None = element_by_id.get(slot_id, None)
            if isinstance(slot_obj, BlkSlot):
                slot_name = slot_obj.loc_name
                slot_element = slot_obj.element
                slot_filter = slot_obj.filtmod
                slot_outputs = slot_obj.outputs
                slot_inputs = slot_obj.inputs
                slot_reference_is_resolved = True
            elif isinstance(slot_obj, DGSElement):
                slot_name = slot_obj.loc_name
                slot_element = None
                slot_filter = None
                slot_outputs = list()
                slot_inputs = list()
                slot_reference_is_resolved = False
            else:
                slot_name = None
                slot_element = None
                slot_filter = None
                slot_outputs = list()
                slot_inputs = list()
                slot_reference_is_resolved = False
        else:
            slot_name = None
            slot_element = None
            slot_filter = None
            slot_outputs = list()
            slot_inputs = list()
            slot_reference_is_resolved = False

        if element_id is not None:
            element_obj: object | None = element_by_id.get(element_id, None)
            if isinstance(element_obj, ElmDsl):
                element_reference_is_resolved = True
                element_name = element_obj.loc_name
                element_kind = "ElmDsl"
                element_outserv = element_obj.outserv
                if element_obj.typ_id != "":
                    type_id = element_obj.typ_id
                else:
                    type_id = None
                parameter_values, ignored_parameter_names, parameter_problems = bind_elmdsl_parameter_values(
                    element=element_obj, blkdef=blkdef_by_id.get(element_obj.typ_id, None))
                lookup_tables = get_elmdsl_lookup_tables(
                    element=element_obj,
                    blkdef=blkdef_by_id.get(element_obj.typ_id, None),
                    intmats=circuit.intmats,
                )
            elif isinstance(element_obj, ElmComp):
                element_reference_is_resolved = True
                element_name = element_obj.loc_name
                element_kind = "ElmComp"
                element_outserv = element_obj.outserv
                if element_obj.typ_id != "":
                    type_id = element_obj.typ_id
                else:
                    type_id = None
                parameter_values = dict()
            elif isinstance(element_obj, DGSElement):
                # Physical pElm targets are provenance, not dynamic BlkDefs.
                element_reference_is_resolved = True
                element_name = element_obj.loc_name
                element_kind = element_obj.element_type
                element_outserv = None
                type_id = None
                parameter_values = dict()
            else:
                element_reference_is_resolved = False
                element_name = None
                element_kind = None
                element_outserv = None
                type_id = None
                parameter_values = dict()
        else:
            element_reference_is_resolved = False
            element_name = None
            element_kind = None
            element_outserv = None
            type_id = None
            parameter_values = dict()

        blkdef_obj: BlkDef | None = None
        if type_id is not None:
            blkdef_obj = blkdef_by_id.get(type_id, None)
            if blkdef_obj is not None:
                type_name = blkdef_obj.loc_name
            else:
                type_name = None
        else:
            type_name = None

        if slot_name is None:
            if type_name is not None:
                slot_name = type_name
            else:
                slot_name = element_name
        else:
            pass

        entry: ElmCompInstanceEntry = ElmCompInstanceEntry(
            slot_id=slot_id,
            slot_name=slot_name,
            element_id=element_id,
            element_name=element_name,
            element_kind=element_kind,
            element_outserv=element_outserv,
            type_id=type_id,
            type_name=type_name,
            parameter_values=parameter_values,
            slot_index=idx,
            slot_element=slot_element,
            slot_filter=slot_filter,
            slot_outputs=slot_outputs,
            slot_inputs=slot_inputs,
            slot_reference_is_resolved=slot_reference_is_resolved,
            element_reference_is_resolved=element_reference_is_resolved,
            definition=blkdef_obj,
            lookup_tables=lookup_tables,
            ignored_parameter_names=ignored_parameter_names,
            parameter_problems=parameter_problems,
        )

        entries.append(entry)

    return entries


def get_unique_elmcomp_slot_entries(
        entries: Iterable[ElmCompInstanceEntry],
) -> List[ElmCompInstanceEntry]:
    """Select relations whose pblk resolves to one unique BlkSlot.

    This slot-only envelope supports native equipment such as ``ElmPhi`` whose
    owned object can be resolved from its exact DGS topology even when ``pelm``
    is empty. It never accepts a missing, unresolved or repeated ``pblk``.

    :param entries: Extracted direct relations, including source gaps.
    :return: Relations whose resolved slot identifier occurs exactly once.
    """
    entry_list: List[ElmCompInstanceEntry] = list(entries)
    slot_occurrences: Dict[str, int] = dict()
    entry: ElmCompInstanceEntry
    for entry in entry_list:
        if entry.slot_id is None:
            pass
        else:
            previous_count: int | None = slot_occurrences.get(
                entry.slot_id,
                None,
            )
            if previous_count is None:
                slot_occurrences[entry.slot_id] = 1
            else:
                slot_occurrences[entry.slot_id] = previous_count + 1

    selected_entries: List[ElmCompInstanceEntry] = list()
    for entry in entry_list:
        if (
                entry.slot_id is None
                or not entry.slot_reference_is_resolved
        ):
            pass
        else:
            slot_count: int | None = slot_occurrences.get(entry.slot_id, None)
            if slot_count == 1:
                selected_entries.append(entry)
            else:
                pass

    return selected_entries


def get_unambiguous_elmcomp_direct_instances(
        entries: Iterable[ElmCompInstanceEntry],
) -> List[ElmCompInstanceEntry]:
    """Select complete pblk/pelm relations with one unique slot identifier.

    Incomplete relations remain available in the source catalogue, but cannot
    become executable children or provide runtime parameter values.

    :param entries: Extracted direct relations, including source gaps.
    :return: Complete relations whose slot identifier occurs exactly once.
    """
    unique_slot_entries: List[ElmCompInstanceEntry] = (
        get_unique_elmcomp_slot_entries(entries=entries)
    )
    selected_entries: List[ElmCompInstanceEntry] = list()
    entry: ElmCompInstanceEntry
    for entry in unique_slot_entries:
        if (
                entry.element_id is None
                or not entry.element_reference_is_resolved
        ):
            pass
        else:
            selected_entries.append(entry)

    return selected_entries


def select_block_instance_from_root(
    circuit: DgsCircuit,
    result: DgsRootBlockResult,
    slot_name: str,
    slot_dgs_id: str | None = None,
) -> DgsBlockInstanceSelection | None:
    """
    Resolve a parsed block from the explicit root ElmComp slot mapping.

    :param circuit: Parsed DGS circuit.
    :param result: Root block parsing result.
    :param slot_name: Slot name in the root ElmComp.
    :param slot_dgs_id: Optional exact ``BlkSlot`` identifier.
    :return: Unique block selection, or ``None`` when absent or ambiguous.
    """
    entries: list[ElmCompInstanceEntry] = (
        get_unambiguous_elmcomp_direct_instances(
            entries=extract_elmcomp_direct_instances(
                circuit,
                result.root_element,
            )
        )
    )
    matching_entries: List[ElmCompInstanceEntry] = list()
    entry: ElmCompInstanceEntry

    for entry in entries:
        if slot_dgs_id is not None:
            if entry.slot_id == slot_dgs_id:
                matching_entries.append(entry)
            else:
                pass
        else:
            if entry.slot_name == slot_name or entry.type_name == slot_name:
                matching_entries.append(entry)
            else:
                pass

    if len(matching_entries) == 1:
        selected_entry: ElmCompInstanceEntry = matching_entries[0]
    else:
        return None

    if selected_entry.type_id is None:
        return None
    else:
        pass

    parsed_block: ParsedDgsBlockDefinition | None = result.parsed_blocks.get(selected_entry.type_id, None)

    if parsed_block is None:
        return None
    else:
        selection = DgsBlockInstanceSelection(
            instance_entry=selected_entry,
            parsed_block=parsed_block,
        )
        return selection



def _reverse_dependency_graph(graph: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    reverse_graph: Dict[str, Set[str]] = dict()
    node_id: str
    for node_id in graph.keys():
        reverse_graph[node_id] = set()
    for src, dsts in graph.items():
        for dst in dsts:
            _append_to_string_set_map(reverse_graph, dst, src)
    return reverse_graph


def _closure_from_node(graph: Dict[str, Set[str]], start_node: str) -> Set[str]:
    visited: Set[str] = set()
    frontier: List[str] = [start_node]

    while frontier:
        node = frontier.pop()
        if node in visited:
            pass
        else:
            visited.add(node)
            for nxt in graph.get(node, set()):
                if nxt not in visited:
                    frontier.append(nxt)
                else:
                    pass

    return visited


def _select_named_block(
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition],
    block_name: str,
    block_id: str | None = None,
) -> Tuple[str, ParsedDgsBlockDefinition]:
    """Select one block by exact identifier or unique display name.

    :param parsed_blocks: Parsed block definitions keyed by DGS identifier.
    :param block_name: Expected block display name.
    :param block_id: Optional exact DGS block identifier.
    :return: Exact block identifier and parsed block definition.
    """
    if block_id is not None:
        selected: ParsedDgsBlockDefinition | None = parsed_blocks.get(
            block_id,
            None,
        )
        if selected is None:
            raise ValueError(f"Block id '{block_id}' not found")
        else:
            pass
        if selected.blkdef.loc_name != block_name:
            raise ValueError(
                f"Block id '{block_id}' does not match block name "
                f"'{block_name}'"
            )
        else:
            pass
        return block_id, selected
    else:
        candidates: List[Tuple[str, ParsedDgsBlockDefinition]] = [
            (candidate_id, parsed_block)
            for candidate_id, parsed_block in parsed_blocks.items()
            if parsed_block.blkdef.loc_name == block_name
        ]
        if len(candidates) == 0:
            raise ValueError(f"Block name '{block_name}' not found")
        else:
            pass
        if len(candidates) != 1:
            raise ValueError(
                f"Several blocks use name '{block_name}'; provide an exact "
                "block identifier"
            )
        else:
            pass
        return candidates[0]


def extract_named_block_subgraph(
    result: DgsRootBlockResult,
    block_name: str,
    block_id: str | None = None,
    mode: BlockScopeMode = BlockScopeMode.InternalOnly) -> DgsBlockSubgraphResult:

    selected_id, selected_block = _select_named_block(result.parsed_blocks, block_name, block_id)
    reverse_graph: Dict[str, Set[str]] = _reverse_dependency_graph(result.dependency_graph)

    node_ids: Set[str] = set()
    node_ids.add(selected_id)

    upstream: Dict[str, Set[str]] = dict()
    downstream: Dict[str, Set[str]] = dict()

    if mode == BlockScopeMode.DownstreamOnly:
        downstream_nodes: Set[str] = _closure_from_node(result.dependency_graph, selected_id)
        node_ids |= downstream_nodes
    elif mode == BlockScopeMode.UpstreamOnly:
        upstream_nodes: Set[str] = _closure_from_node(reverse_graph, selected_id)
        node_ids |= upstream_nodes
    elif mode == BlockScopeMode.FullDependency:
        upstream_nodes = _closure_from_node(reverse_graph, selected_id)
        downstream_nodes = _closure_from_node(result.dependency_graph, selected_id)
        node_ids |= upstream_nodes
        node_ids |= downstream_nodes
    else:
        pass

    sub_children: List[Block] = list()
    shared_signals: Dict[str, Var] = dict()
    ordered_node_ids: List[tuple[str, str]] = list()
    node_id: str
    for node_id in node_ids:
        ordered_node_ids.append((result.parsed_blocks[node_id].blkdef.loc_name, node_id))
    ordered_node_ids.sort()

    _node_label: str
    for _node_label, node_id in ordered_node_ids:
        sub_children.append(build_block_from_parsed(result.parsed_blocks[node_id], shared_signals))

    for node_id in node_ids:
        if mode == BlockScopeMode.DownstreamOnly:
            downstream[node_id] = _build_filtered_neighbor_set(result.dependency_graph, node_id, node_ids)
        elif mode == BlockScopeMode.UpstreamOnly:
            upstream[node_id] = _build_reverse_neighbor_subset(reverse_graph, node_id, node_ids)
        elif mode == BlockScopeMode.FullDependency:
            upstream[node_id] = _build_reverse_neighbor_subset(reverse_graph, node_id, node_ids)
            downstream[node_id] = _build_filtered_neighbor_set(result.dependency_graph, node_id, node_ids)
        else:
            pass

    selected_runtime_block = build_block_from_parsed(selected_block, shared_signals)

    if mode == BlockScopeMode.InternalOnly:
        view_block = selected_runtime_block
        view_block.name = selected_block.blkdef.loc_name
    else:
        view_block_name = f"{selected_block.blkdef.loc_name}_{str(mode)}"
        view_block = Block(
            name=view_block_name,
            children=sub_children,
            in_vars=selected_runtime_block.in_vars,
            out_vars=selected_runtime_block.out_vars,
            algebraic_vars=selected_runtime_block.algebraic_vars,
        )

    subgraph = _filter_graph_edges_to_node_ids(result.dependency_graph, node_ids)

    return DgsBlockSubgraphResult(
        selected_block=selected_block,
        view_block=view_block,
        node_ids=node_ids,
        dependency_graph=subgraph,
        upstream=upstream,
        downstream=downstream,
    )


def _retain_referenced_structural_algebraic_vars(
        parent_block: Block,
) -> List[Var]:
    """Keep only parent algebraic variables used by executable semantics.

    A graphical macro frame declares cable labels as DGS internals. Child
    blocks own the equations and variables carried by those cables, while the
    parent retains only initialization or external-interface dependencies.
    Registering an unused cable label as a parent algebraic variable creates a
    solver degree of freedom without a physical equation.

    :param parent_block: Parsed graphical parent before its children are added.
    :return: Parent algebraic variables referenced by executable semantics.
    """
    retained_vars: List[Var] = list()
    candidate_var: Var

    # Preserve initialization and external mappings owned by the parent, but
    # discard labels whose producer-consumer edge already lives in the child
    # graph and therefore needs no second algebraic owner in the frame.
    for candidate_var in parent_block.algebraic_vars:
        if parent_block.find_var_in_block(candidate_var):
            retained_vars.append(candidate_var)
        else:
            pass

    return retained_vars


def extract_root_slot_block_graphical_tree(
    dgs_path: str,
    slot_name: str,
    root_name: str | None = None,
    root_typ_id: str | None = None,
) -> DgsGraphicTreeResult | None:
    """
    Extract the exact graphical internal tree of a root slot.

    The materialized tree includes referenced blocks, native summations,
    arithmetic division and multiplication nodes, and threshold switches
    connected through ``BlkSig`` and ``BlkFrom``/``BlkGoto`` routes.

    :param dgs_path: Source DGS path.
    :param slot_name: Root slot name or type-name fallback.
    :param root_name: Optional root ElmComp name.
    :param root_typ_id: Optional root type identifier.
    :return: Graphical tree result or None.
    """
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(dgs_path)
    parsed_blocks: Dict[str, ParsedDgsBlockDefinition] = (
        parse_dgs_block_definitions_from_circuit(circuit=circuit)
    )
    result: DgsRootBlockResult = build_dgs_root_block_from_circuit(
        circuit=circuit,
        parsed_blocks=parsed_blocks,
        root_name=root_name,
        root_typ_id=root_typ_id,
    )
    graphical_indexes: DgsGraphicalIndexes = (
        build_dgs_graphical_indexes(circuit=circuit)
    )
    return extract_root_slot_graphical_tree_from_circuit(
        circuit=circuit,
        result=result,
        slot_name=slot_name,
        graphical_indexes=graphical_indexes,
    )


def extract_root_slot_graphical_tree_from_circuit(
    circuit: DgsCircuit,
    result: DgsRootBlockResult,
    slot_name: str,
    slot_dgs_id: str | None = None,
    graphical_indexes: DgsGraphicalIndexes | None = None,
    initialization: DgsGraphicalInitialization | None = None,
    instance_path: Tuple[str, ...] = tuple(),
) -> DgsGraphicTreeResult | None:
    """Extract one graphical slot from an already parsed DGS circuit.

    :param circuit: Parsed DGS circuit.
    :param result: Parsed root selection result.
    :param slot_name: Slot name or type-name fallback.
    :param slot_dgs_id: Optional exact ``BlkSlot`` identifier.
    :param graphical_indexes: Optional shared graphical indexes.
    :param initialization: Shared parser assembly and pending initial conditions.
    :param instance_path: Exact source occurrence when assembling a whole root.
    :return: Graphical tree result or ``None`` for a non-graphical slot.
    """
    selection: DgsBlockInstanceSelection | None = select_block_instance_from_root(
        circuit=circuit,
        result=result,
        slot_name=slot_name,
        slot_dgs_id=slot_dgs_id,
    )

    if selection is None or selection.instance_entry.type_id is None:
        return None
    else:
        return _extract_graphical_instance_tree(circuit, result, selection, graphical_indexes,
                                               initialization=initialization, instance_path=instance_path)


def _extract_graphical_instance_tree(
        circuit: DgsCircuit,
        result: DgsRootBlockResult,
        selection: DgsBlockInstanceSelection,
        graphical_indexes: DgsGraphicalIndexes | None,
        reference: BlkRef | None = None,
        active_definition_ids: Tuple[str, ...] = tuple(),
        initialization: DgsGraphicalInitialization | None = None,
        instance_path: Tuple[str, ...] = tuple(),
) -> DgsGraphicTreeResult | None:
    """Materialize an exact graphical occurrence, including nested BlkRefs.

    Each occurrence owns fresh variables and its own parameter bindings. Only
    immutable source indexes are shared; the active definition path rejects
    recursive containment while allowing independent instances of one type.

    :param circuit: Parsed source circuit.
    :param result: Shared parsed definitions and source root context.
    :param selection: Exact definition and instance to materialize.
    :param graphical_indexes: Reusable source topology indexes.
    :param reference: Graphical occurrence supplying local state aliases.
    :param initialization: Shared pending conditions across nested occurrences.
    :param active_definition_ids: Definitions enclosing this occurrence.
    :param instance_path: Source expansion identity, independent of definition names.
    :return: Executable hierarchy, or None for a formula-only occurrence.
    """

    owns_initialization: bool = initialization is None
    resolved_graphical_indexes: DgsGraphicalIndexes
    if graphical_indexes is None:
        resolved_graphical_indexes = build_dgs_graphical_indexes(
            circuit=circuit
        )
    else:
        resolved_graphical_indexes = graphical_indexes

    if not instance_path:
        instance_path = (result.root_element.ID, str(selection.instance_entry.element_id or selection.instance_entry.slot_id))
    else:
        pass
    if initialization is None:
        initialization = DgsGraphicalInitialization(
            _get_dgs_connection_map(circuit, resolved_graphical_indexes), instance_path)
    else:
        pass

    adjacency: dict[str, set[str]] = resolved_graphical_indexes.adjacency
    root_node_id: str = str(selection.instance_entry.type_id)
    explicit_component: set[str] = _graphic_connected_component(adjacency, root_node_id)
    has_boundary_cable: bool = root_node_id in resolved_graphical_indexes.cable_node_ids
    if len(explicit_component) <= 1 and not has_boundary_cable:
        # Formula leaves can have isMacro=1 too. Their equations must be built
        # by the ordinary parser rather than replaced by an empty graph shell.
        return None
    elif root_node_id in active_definition_ids:
        raise ValueError(f"Recursive graphical BlkRef containment: {' -> '.join(active_definition_ids)} -> {root_node_id}; references an enclosing macro definition")
    else:
        pass
    occurrence_path: Tuple[str, ...] = active_definition_ids + (root_node_id,)

    node_by_id: dict[str, object] = resolved_graphical_indexes.node_by_id
    connection_map: DgsDynamicConnectionMap = _get_dgs_connection_map(circuit, resolved_graphical_indexes)
    node_ids: Set[str] = set(connection_map.get_graphical_nodes(instance_path))
    # A formula can touch its caller's drawing without owning any children.
    # Conversely, an initialization-only wrapper can own a single dynamic
    # child even when PowerFactory exports isMacro=0. Source-scoped ownership,
    # rather than graph size or the macro flag, selects graphical assembly.
    if not any(node_id != root_node_id for node_id in node_ids):
        return None
    else:
        pass
    node_labels: dict[str, str] = dict()
    node_kinds: dict[str, str] = dict()
    child_blocks: list[Block] = list()
    child_blocks_by_node: dict[str, Block] = dict()
    child_input_index_by_connector: Dict[
        str,
        Dict[Tuple[DgsGraphicalConnectorKind, int], int],
    ] = dict()
    child_node_ids: list[str] = list()

    local_adj: Dict[str, Set[str]] = dict(
        (node_id, set(neighbor for neighbor in adjacency.get(node_id, set()) if neighbor in node_ids))
        for node_id in node_ids)
    element_by_id: Dict[str, object] = resolved_graphical_indexes.element_by_id
    selected_element_obj: object | None = element_by_id.get(
        selection.instance_entry.element_id or "",
        None,
    )
    nested_entries_by_label: Dict[
        str,
        ElmCompInstanceEntry | None,
    ] = dict()
    nested_entries_by_type_name: Dict[
        str,
        ElmCompInstanceEntry | None,
    ] = dict()
    nested_parameter_entries_by_type_id: Dict[str, ElmCompInstanceEntry] = dict()
    if isinstance(selected_element_obj, ElmComp):
        nested_entries: List[ElmCompInstanceEntry] = (
            get_unambiguous_elmcomp_direct_instances(
                entries=extract_elmcomp_direct_instances(
                    circuit,
                    selected_element_obj,
                )
            )
        )
        nested_entries_by_label = _build_instance_entry_lookup_by_slot_name(nested_entries)
        nested_entries_by_type_name = _build_instance_entry_lookup_by_type_name(nested_entries)
        nested_parameter_entries_by_type_id = _parameter_entries_by_type_id(nested_entries)
    else:
        pass

    selected_runtime_block = build_block_from_parsed(
        selection.parsed_block,
        dict(),
        parameter_values=selection.instance_entry.require_parameter_values(),
        reference=reference,
        instance_dgs_id=selection.instance_entry.element_id,
        initialization=initialization,
        lookup_tables=selection.instance_entry.lookup_tables,
        instance_path=instance_path,
    )
    root_parameter_vars: Dict[str, Var] = dict()
    root_parameter_name: str
    root_parameter_var: Var
    for root_parameter_name in selection.parsed_block.blkdef.params:
        expected_runtime_name: str = (
            f"{selection.parsed_block.blkdef.loc_name}__{root_parameter_name}"
        )
        for root_parameter_var in selected_runtime_block.event_dict.keys():
            if root_parameter_var.name == expected_runtime_name:
                root_parameter_vars[root_parameter_name] = root_parameter_var
                break
            else:
                pass
    host_scope: Dict[str, Var] = _graphical_host_scope(
        selection.parsed_block, selected_runtime_block, root_parameter_vars, initialization)

    ordered_node_ids: list[tuple[str, str]] = list()
    for node_id in node_ids:
        ordered_node_ids.append((_graphic_node_label(node_by_id.get(node_id, node_id)), node_id))
    ordered_node_ids.sort()

    # Validate every reached child before materializing any equation. This
    # prevents unsupported syntax in one sibling from hiding a broken exact
    # BlkRef relation elsewhere in the same macro.
    _node_label: str
    for _node_label, node_id in ordered_node_ids:
        node_obj: object | None = node_by_id.get(node_id, None)
        if node_obj is None:
            raise ValueError(
                "Graphical DGS component references a missing child FID: "
                f"{node_id}"
            )
        elif node_id == root_node_id:
            pass
        elif isinstance(node_obj, BlkRef):
            if result.parsed_blocks.get(node_obj.typ_id, None) is None:
                raise ValueError(
                    f"Graphical BlkRef {node_obj.ID} references missing "
                    f"BlkDef FID {node_obj.typ_id}"
                )
            else:
                pass
        elif isinstance(
                node_obj,
                (BlkSum, BlkDiv, BlkMul, BlkSwt, BlkFrom, BlkGoto),
        ):
            pass
        else:
            if isinstance(node_obj, DGSElement):
                unsupported_child_kind: str = node_obj.element_type
            else:
                unsupported_child_kind = "non-DGS object"
            raise ValueError(
                "Graphical DGS component contains an unsupported child "
                f"type: {node_id} ({unsupported_child_kind})"
            )

    for _node_label, node_id in ordered_node_ids:
        node_obj = node_by_id.get(node_id, None)
        if node_obj is None:
            raise ValueError(
                "Graphical DGS component references a missing child FID: "
                f"{node_id}"
            )
        else:
            node_labels[node_id] = _graphic_node_label(node_obj)
            node_kinds[node_id] = _graphic_node_kind(node_obj)

            if node_id == root_node_id:
                pass
            elif isinstance(node_obj, BlkRef):
                parsed = result.parsed_blocks.get(node_obj.typ_id, None)
                if parsed is None:
                    raise ValueError(
                        f"Graphical BlkRef {node_obj.ID} references missing "
                        f"BlkDef FID {node_obj.typ_id}"
                    )
                else:
                    label_is_ambiguous: bool = (
                        node_obj.cdisName in nested_entries_by_label
                        and nested_entries_by_label[node_obj.cdisName] is None
                    )
                    if label_is_ambiguous:
                        raise ValueError(
                            "Graphical BlkRef instance label is ambiguous: "
                            f"{node_obj.cdisName}"
                        )
                    else:
                        instance_entry: ElmCompInstanceEntry | None = (
                            nested_entries_by_label.get(
                                node_obj.cdisName,
                                None,
                            )
                        )
                    if instance_entry is None:
                        type_name_is_ambiguous: bool = (
                            parsed.blkdef.loc_name in nested_entries_by_type_name
                            and nested_entries_by_type_name[
                                parsed.blkdef.loc_name
                            ] is None
                        )
                        if type_name_is_ambiguous:
                            raise ValueError(
                                "Graphical BlkRef type-name relation is "
                                f"ambiguous: {parsed.blkdef.loc_name}"
                            )
                        else:
                            instance_entry = nested_entries_by_type_name.get(
                                parsed.blkdef.loc_name,
                                None,
                            )
                    else:
                        pass

                    if (
                            instance_entry is not None
                            and instance_entry.type_id != parsed.blkdef.ID
                    ):
                        raise ValueError(
                            f"Graphical BlkRef {node_obj.ID} resolved parameters "
                            "from a different BlkDef FID"
                        )
                    else:
                        pass

                    type_entry: ElmCompInstanceEntry | None = nested_parameter_entries_by_type_id.get(
                        parsed.blkdef.ID, None)
                    parameter_values = None if type_entry is None else type_entry.require_parameter_values()
                    if instance_entry is not None and len(instance_entry.require_parameter_values()) > 0:
                        parameter_values = instance_entry.require_parameter_values()
                    else:
                        pass

                    lookup_tables: Dict[str, DgsLookupTable] = resolve_graphical_child_lookup_tables(
                        reference=node_obj,
                        parsed_child=parsed,
                        instance_entry=instance_entry,
                        root_lookup_tables=selection.instance_entry.lookup_tables,
                    )
                    nested_entry: ElmCompInstanceEntry = ElmCompInstanceEntry(
                        slot_id=node_obj.ID, slot_name=node_obj.cdisName,
                        element_id=node_obj.ID if instance_entry is None else instance_entry.element_id,
                        element_name=node_obj.cdisName, element_kind="BlkRef" if instance_entry is None else instance_entry.element_kind,
                        element_outserv=None if instance_entry is None else instance_entry.element_outserv,
                        type_id=parsed.blkdef.ID, type_name=parsed.blkdef.loc_name,
                        parameter_values=parameter_values, lookup_tables=lookup_tables)
                    nested_tree: DgsGraphicTreeResult | None = _extract_graphical_instance_tree(
                        circuit, result, DgsBlockInstanceSelection(nested_entry, parsed),
                        resolved_graphical_indexes, reference=node_obj, active_definition_ids=occurrence_path,
                        initialization=initialization, instance_path=instance_path + (node_id,))
                    if nested_tree is None:
                        blk = build_block_from_parsed(parsed, dict(), parameter_values=parameter_values, reference=node_obj,
                                                       initialization=initialization, lookup_tables=lookup_tables,
                                                       instance_path=instance_path + (node_id,), host_scope=host_scope)
                    else:
                        if len(nested_tree.parent_bindings.unresolved_input_names) > 0:
                            raise ValueError(f"Nested graphical BlkRef {node_obj.ID} has unresolved live inputs: "
                                             + ", ".join(nested_tree.parent_bindings.unresolved_input_names))
                        else:
                            pass
                        blk = nested_tree.view_block
                    _bind_graphical_reference_parameters(
                        reference=node_obj,
                        parsed_child=parsed,
                        child_block=blk,
                        root_parameter_vars=root_parameter_vars,
                    )
                    blk.name = _graphic_node_label(node_obj)
                    child_blocks.append(blk)
                    child_blocks_by_node[node_id] = blk
                    child_node_ids.append(node_id)
            elif isinstance(node_obj, BlkSum):
                blk, input_specs, output_specs = _build_sum_block_from_graphic_node(node_obj, circuit)
                child_blocks.append(blk)
                child_blocks_by_node[node_id] = blk
                child_input_index_by_connector[node_id] = (
                    build_sum_runtime_input_index_by_connector(
                        blk_sum=node_obj,
                        circuit=circuit,
                    )
                )
                child_node_ids.append(node_id)
            elif isinstance(node_obj, (BlkDiv, BlkMul)):
                arithmetic_input_index_by_connector: Dict[
                    Tuple[DgsGraphicalConnectorKind, int],
                    int,
                ]
                (
                    blk,
                    input_specs,
                    output_specs,
                    arithmetic_input_index_by_connector,
                ) = build_graphical_arithmetic_block(
                    node=node_obj,
                    circuit=circuit,
                )
                child_blocks.append(blk)
                child_blocks_by_node[node_id] = blk
                child_input_index_by_connector[node_id] = (
                    arithmetic_input_index_by_connector
                )
                child_node_ids.append(node_id)
            elif isinstance(node_obj, BlkSwt):
                switch_input_index_by_connector: Dict[
                    Tuple[DgsGraphicalConnectorKind, int],
                    int,
                ]
                (
                    blk,
                    input_specs,
                    output_specs,
                    switch_input_index_by_connector,
                ) = build_graphical_switch_block(
                    node=node_obj,
                    circuit=circuit,
                )
                child_blocks.append(blk)
                child_blocks_by_node[node_id] = blk
                child_input_index_by_connector[node_id] = (
                    switch_input_index_by_connector
                )
                child_node_ids.append(node_id)
            elif isinstance(node_obj, (BlkFrom, BlkGoto)):
                pass
            else:
                if isinstance(node_obj, DGSElement):
                    unsupported_child_kind: str = node_obj.element_type
                else:
                    unsupported_child_kind = "non-DGS object"
                raise ValueError(
                    "Graphical DGS component contains an unsupported child "
                    f"type: {node_id} ({unsupported_child_kind})"
                )

    # Native arithmetic constructors remain DGS-independent. Register only
    # their public pins here, using the exact sparse connector translation.
    if initialization.bindings is not None:
        operator_id: str
        for operator_id in child_node_ids:
            if isinstance(node_by_id.get(operator_id, None), (BlkSum, BlkDiv, BlkMul, BlkSwt)):
                operator_block: Block = child_blocks_by_node[operator_id]
                connector: Tuple[DgsGraphicalConnectorKind, int]
                runtime_index: int
                for connector, runtime_index in child_input_index_by_connector[operator_id].items():
                    category: DgsVariableCategory
                    if connector[0] == DgsGraphicalConnectorKind.LowerLimitInput:
                        category = DgsVariableCategory.LOWER_LIMIT
                    elif connector[0] == DgsGraphicalConnectorKind.UpperLimitInput:
                        category = DgsVariableCategory.UPPER_LIMIT
                    else:
                        category = DgsVariableCategory.INPUT
                    if runtime_index < len(operator_block.in_vars):
                        initialization.bindings.register(instance_path + (operator_id,), category, connector[1],
                                                         operator_block.in_vars[runtime_index], operator_block)
                    else:
                        pass
                output_index: int
                output_var: Var
                for output_index, output_var in enumerate(operator_block.out_vars):
                    initialization.bindings.register(instance_path + (operator_id,), DgsVariableCategory.OUTPUT,
                                                     output_index, output_var, operator_block)
            else:
                pass
    else:
        pass
    parent_symbols: Dict[str, Var] = initialization.symbols[id(selected_runtime_block)]

    if initialization.bindings is None:
        raise ValueError("Graphical construction requires the central DGS connection map")
    else:
        connections, resolved_outputs = _mapped_graphical_connections(
            initialization.bindings, instance_path, selected_runtime_block,
            child_blocks_by_node)

    initialization.bindings.apply_connections(instance_path, include_aliases=False)

    # A unique mapped producer retains the public macro label. Naming is
    # presentation metadata; it never changes which endpoints share identity.
    output_counts: Dict[int, int] = dict()
    output: Var
    for output in resolved_outputs:
        output_counts[output.uid] = output_counts.get(output.uid, 0) + 1
    root_input_uids: Set[int] = set(variable.uid for variable in selected_runtime_block.in_vars)
    output_index: int
    for output_index, output in enumerate(resolved_outputs):
        if output_counts[output.uid] == 1 and output.uid not in root_input_uids:
            output.name = selection.parsed_block.blkdef.outputs[output_index]
        else:
            pass

    child_lookup: dict[str, Block] = dict()
    node_id: str
    for node_id in child_node_ids:
        child_lookup[node_id] = child_blocks_by_node[node_id]
    # Initial values are materialized separately from source connectivity.
    parent_bindings: DgsGraphicalParentBindingResult = _materialize_graphical_parent_initialization(
        initialization, instance_path)

    # Internals and states shared through BlkRef.sIntern and BlkRef.sStates
    # are bound once every cable and parent inc() dependency has its final UID.
    for node_id in child_node_ids:
        internal_reference: object = node_by_id.get(node_id, None)
        if isinstance(internal_reference, BlkRef):
            bind_graphical_reference_internals(
                reference=internal_reference,
                child_path=instance_path + (node_id,),
                parsed_child=result.parsed_blocks[internal_reference.typ_id],
                child_block=child_lookup[node_id],
                parsed_parent=selection.parsed_block,
                parent_block=selected_runtime_block,
                initialization=initialization,
            )
            bind_graphical_reference_states(
                reference=internal_reference,
                child_path=instance_path + (node_id,),
                parsed_child=result.parsed_blocks[internal_reference.typ_id],
                child_block=child_lookup[node_id],
                parsed_parent=selection.parsed_block,
                parent_block=selected_runtime_block,
                initialization=initialization,
            )
        else:
            pass

    view_block = Block(
        name=selection.parsed_block.blkdef.loc_name,
        children=child_blocks,
        in_vars=selected_runtime_block.in_vars,
        out_vars=resolved_outputs,
        algebraic_eqs=selected_runtime_block.algebraic_eqs,
        state_vars=selected_runtime_block.state_vars,
        state_eqs=selected_runtime_block.state_eqs,
        diff_vars=selected_runtime_block.diff_vars,
        algebraic_vars=_retain_referenced_structural_algebraic_vars(
            parent_block=selected_runtime_block,
        ),
        event_dict=selected_runtime_block.event_dict,
        mode_dict=selected_runtime_block.mode_dict,
        init_eqs=None,
        procedural_logic=selected_runtime_block.procedural_logic,
    )

    # The view replaces the structural parent; retain its pending declarations
    # under the final owner, and expose its state aliases to enclosing macros.
    initialization.symbols[id(view_block)] = parent_symbols
    if initialization.bindings is not None:
        initialization.bindings.replace_owner(selected_runtime_block, view_block)
        output_index: int
        output_var: Var
        for output_index, output_var in enumerate(view_block.out_vars):
            initialization.bindings.register(instance_path, DgsVariableCategory.OUTPUT,
                                             output_index, output_var, view_block)
    else:
        pass
    pending_index: int
    for pending_index in range(len(initialization.pending)):
        pending_owner: Block
        pending_conditions: List[Tuple[Var, Expr]]
        pending_owner, pending_conditions = initialization.pending[pending_index]
        if pending_owner is selected_runtime_block:
            initialization.pending[pending_index] = (view_block, pending_conditions)
        else:
            pass
    if owns_initialization:
        if initialization.bindings is not None:
            initialization.bindings.apply_connections(instance_path)
            initialization.bindings.validate(instance_path)
        else:
            pass
        initialization.materialize(view_block)
    else:
        pass

    return DgsGraphicTreeResult(
        selected_block=selection.parsed_block,
        view_block=view_block,
        node_ids=node_ids,
        adjacency=local_adj,
        node_labels=node_labels,
        node_kinds=node_kinds,
        child_node_ids=child_node_ids,
        connections=connections,
        parent_bindings=parent_bindings,
        variable_bindings=initialization.bindings,
    )
