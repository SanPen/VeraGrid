# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import math
from bisect import bisect_right
from enum import Enum

from typing import Callable, Dict, Iterable, List, Optional, Protocol, Tuple

import numpy as np

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory, find_var_by_persisted_identity
from VeraGridEngine.Utils.emt_boundary_update_wrapper import BoundaryUpdateWrapper
from VeraGridEngine.Utils.procedural_logic_contract import ProceduralLogicData, ManufacturerNativeRuntimeSessionProtocol
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.jit_compiler import ProceduralExpressionCompiler
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, CmpOp, Comparison, Const, Expr, Func, Func2, UnOp, Var, heaviside
from VeraGridEngine.basic_structures import Vec
from VeraGridEngine.enumerations import ProceduralLogicType

VarRemap = Dict[Expr | str, Expr]


def _read_procedural_expression_record(
        data: ProceduralLogicData,
        field_name: str,
) -> ProceduralLogicData:
    """Read one required declarative symbolic-expression record.

    Field names are normalized into an independent typed mapping so arbitrary
    imported keys cannot cross the procedural reconstruction boundary.

    :param data: Declarative procedural-logic entry.
    :param field_name: Required field containing one symbolic record.
    :return: Validated symbolic record with string field names.
    """
    raw_record: object = data.get(field_name, None)
    if isinstance(raw_record, dict):
        record: ProceduralLogicData = dict()
        raw_key: object
        raw_value: object
        for raw_key, raw_value in raw_record.items():
            if isinstance(raw_key, str):
                record[raw_key] = raw_value
            else:
                raise TypeError(
                    f"Procedural field '{field_name}' must use string keys"
                )
        else:
            pass
        return record
    else:
        raise TypeError(
            f"Procedural field '{field_name}' must be a declarative mapping"
        )


def _read_finite_procedural_float(
        data: ProceduralLogicData,
        field_name: str,
) -> float:
    """Read one required finite numeric procedural declaration.

    :param data: Declarative procedural-logic entry.
    :param field_name: Required numeric field.
    :return: Finite floating-point value.
    """
    raw_value: object = data.get(field_name, None)
    if isinstance(raw_value, (float, int)) and not isinstance(raw_value, bool):
        numeric_value: float = float(raw_value)
        if math.isfinite(numeric_value):
            return numeric_value
        else:
            raise ValueError(
                f"Procedural field '{field_name}' must be finite"
            )
    else:
        raise TypeError(
            f"Procedural field '{field_name}' must be numeric"
        )


def _read_procedural_integer(
        data: ProceduralLogicData,
        field_name: str,
) -> int:
    """Read one required integer procedural declaration.

    :param data: Declarative procedural-logic entry.
    :param field_name: Required integer field.
    :return: Exact integer value.
    """
    raw_value: object = data.get(field_name, None)
    if isinstance(raw_value, int) and not isinstance(raw_value, bool):
        return raw_value
    else:
        raise TypeError(
            f"Procedural field '{field_name}' must be an integer"
        )


def _read_procedural_var_uid(
        data: ProceduralLogicData,
        field_name: str,
) -> int | None:
    """Read one optional variable UID of a procedural declaration.

    Legacy declarations carry only variable names, so a missing or ``None`` UID
    reads as ``None`` and the entry binds by name; any other non-integer value is
    corrupt data and raises.

    :param data: Declarative procedural-logic entry.
    :param field_name: Optional UID field.
    :return: Variable UID or ``None``.
    """
    raw_value: object = data.get(field_name, None)
    if raw_value is None:
        return None
    elif isinstance(raw_value, int) and not isinstance(raw_value, bool):
        return raw_value
    else:
        raise TypeError(f"Procedural field '{field_name}' must be an integer variable UID")


class ProceduralExpressionMode(Enum):
    """Select procedural evaluation explicitly at the solver boundary."""

    Compiled = 1
    Interpreted = 2


class ProceduralProblem(Protocol):
    """Declare the runtime surface required by procedural logic."""

    __slots__ = ()

    @property
    def uid2idx_vars(self) -> Dict[int, int]:
        """Return compiled state-variable indexes keyed by symbolic UID.

        :return: State-vector indexes keyed by stable symbolic UID.
        """
        ...

    @property
    def uid2idx_event_params(self) -> Dict[int, int]:
        """Return mutable runtime-parameter indexes keyed by symbolic UID.

        :return: Runtime-parameter indexes keyed by stable symbolic UID.
        """
        ...

    @property
    def uid2idx_params(self) -> Dict[int, int]:
        """Return constant-parameter indexes keyed by symbolic UID.

        :return: Constant-parameter indexes keyed by stable symbolic UID.
        """
        ...

    @property
    def event_params_values(self) -> Vec:
        """Return the current mutable runtime-parameter vector.

        :return: Runtime values updated by procedural boundary logic.
        """
        ...

    @property
    def glob_time(self) -> Var:
        """Return the symbolic variable representing global solver time.

        :return: Canonical symbolic solver-time variable.
        """
        ...

    @property
    def sys_block(self) -> Block:
        """Return the canonical root block compiled by the runtime problem.

        :return: Root block owning all attached procedural declarations.
        """
        ...

    def get_parameters_values(self) -> List[Const]:
        """Return constant parameter values in compiled order."""
        ...

    def get_variable_parameter_number(self) -> int:
        """Return the number of mutable runtime parameters."""
        ...

    def get_x0(self) -> Vec:
        """Return the current initialization vector."""
        ...

    def get_var_idx(self, variable: Var) -> int:
        """Return the compiled index for one symbolic variable.

        :param variable: Symbolic variable whose solver-vector index is needed.
        :return: Zero-based index in the compiled solver vector.
        """
        ...

    def get_procedural_expression_compiler(self) -> ProceduralExpressionCompiler:
        """Return the shared problem-local expression compiler."""
        ...


def _expr_like_to_dict(expr: Expr | Comparison | float | int | bool) -> ProceduralLogicData:
    """
    Serialize a symbolic expression or comparison used by procedural logic.

    :param expr: Procedural expression to serialize.
    :return: Dictionary with enough information to rebuild the expression later.
    """
    if isinstance(expr, Comparison):
        rhs: Expr | float | int = expr.rhs
        if isinstance(rhs, Expr):
            rhs_expr: Expr = rhs
            rhs_data: object = rhs_expr.to_dict()
        else:
            rhs_data = rhs
        return {
            "kind": "Comparison",
            "lhs": expr.lhs.to_dict(),
            "op": expr.op.value,
            "rhs": rhs_data,
            "rhs_is_expr": isinstance(rhs, Expr),
        }
    if isinstance(expr, Expr):
        return {
            "kind": "Expr",
            "expr": expr.to_dict(),
        }
    return {
        "kind": "Scalar",
        "value": float(expr),
    }


def _expr_like_from_dict(data: ProceduralLogicData) -> Expr | Comparison:
    """
    Deserialize a symbolic expression or comparison used by procedural logic.

    :param data: Serialized expression dictionary.
    :return: Reconstructed symbolic expression or comparison.
    """
    raw_kind: object = data.get("kind", "Expr")
    if isinstance(raw_kind, str):
        kind: str = raw_kind
    else:
        raise TypeError("Procedural expression kind must be a string")
    if kind == "Expr":
        return Expr.from_dict(
            _read_procedural_expression_record(data, "expr")
        )

    if kind == "Scalar":
        return Const(_read_finite_procedural_float(data, "value"))

    if kind == "Comparison":
        rhs_is_expr_raw: object = data.get("rhs_is_expr", None)
        if isinstance(rhs_is_expr_raw, bool):
            rhs_is_expr: bool = rhs_is_expr_raw
        else:
            raise TypeError("Procedural comparison expression flag must be boolean")
        if rhs_is_expr:
            rhs: Expr | float | int = Expr.from_dict(
                _read_procedural_expression_record(data, "rhs")
            )
        else:
            rhs = _read_finite_procedural_float(data, "rhs")

        op_raw: object = data.get("op", None)
        if isinstance(op_raw, str):
            op_text: str = op_raw
        else:
            raise TypeError("Procedural comparison operator must be a string")

        return Comparison(
            lhs=Expr.from_dict(
                _read_procedural_expression_record(data, "lhs")
            ),
            op=CmpOp(op_text),
            rhs=rhs,
        )

    raise ValueError(f"Unsupported procedural expression kind '{kind}'")


def _subs_expr_like(expr: Expr | Comparison | float | int | bool, mapping: VarRemap) -> Expr | Comparison:
    """
    Apply a variable substitution to a procedural expression.

    :param expr: Expression or comparison to remap.
    :param mapping: Variable substitution map.
    :return: Remapped expression.
    """
    if isinstance(expr, Comparison):
        rhs: Expr | float | int = expr.rhs.subs(mapping) if isinstance(expr.rhs, Expr) else expr.rhs
        return Comparison(lhs=expr.lhs.subs(mapping), op=expr.op, rhs=rhs)
    if isinstance(expr, Expr):
        return expr.subs(mapping)
    return Const(float(expr))


def _build_name_mapping(var_mapping: VarRemap) -> Dict[str, str]:
    """
    Build a name-to-name remapping from a generic variable substitution map.

    :param var_mapping: Mapping used to substitute symbolic variables.
    :return: Mapping from old variable names to new variable names.
    """
    mapping: Dict[str, str] = dict()
    for old, new in var_mapping.items():
        if isinstance(old, Var) and isinstance(new, Var):
            old_var: Var = old
            new_var: Var = new
            mapping[old_var.name] = new_var.name
        elif isinstance(old, str) and isinstance(new, Var):
            new_var = new
            mapping[old] = new_var.name
    return mapping


def _remap_var_uid(var_uid: int | None, var_mapping: VarRemap) -> int | None:
    """Resolve one stored variable UID through a symbolic remapping.

    :param var_uid: Original variable UID or ``None`` for legacy name lookup.
    :param var_mapping: Symbolic variable replacement map.
    :return: Remapped UID or the original value when no mapping applies.
    """
    if var_uid is None:
        return None
    else:
        pass

    source: Expr | str
    replacement: Expr
    for source, replacement in var_mapping.items():
        if isinstance(source, Expr) and source.uid == var_uid:
            return replacement.uid
        else:
            pass

    return var_uid


def _collect_comparison_args(expr: Expr, comparison_args_by_uid: Dict[int, Expr], args: List[Expr]) -> None:
    """Collect the arguments of the threshold comparisons that decide a boolean expression.

    A logic condition is a product, sum or negation of comparisons, either written
    inline as ``heaviside(arg)`` or read through a variable defined as one
    comparison. The arguments are the signed distances to the thresholds, and
    the condition can only change where one of them changes sign.

    :param expr: Normalized boolean expression of a logic condition.
    :param comparison_args_by_uid: Comparison arguments of variables defined as one comparison.
    :param args: Output list receiving the comparison arguments.
    :return: None.
    """
    if isinstance(expr, Func):
        if expr.op == "heaviside":
            args.append(expr.arg)
        else:
            pass
    elif isinstance(expr, BinOp):
        # Boolean combinations are arithmetic on 0/1 values, so both operands may hold comparisons.
        _collect_comparison_args(expr.left, comparison_args_by_uid, args)
        _collect_comparison_args(expr.right, comparison_args_by_uid, args)
    elif isinstance(expr, UnOp):
        _collect_comparison_args(expr.operand, comparison_args_by_uid, args)
    elif isinstance(expr, Var):
        comparison_arg: Expr | None = comparison_args_by_uid.get(expr.uid, None)
        if comparison_arg is None:
            pass
        else:
            args.append(comparison_arg)
    else:
        pass


class _ProceduralVarIndex:
    """
    Variables reachable from one block tree, indexed once per procedural binding.

    Binding resolves every procedural reference against the same tree, so the tree
    is walked once and each lookup is a dictionary access.
    """

    __slots__ = ["vars_by_uid", "vars_by_name", "comparison_args_by_uid"]

    def __init__(self, block: Block) -> None:
        """
        Index the variables of one block tree by UID and by name.

        :param block: Root block whose variable tree is indexed.
        :return: None.
        """
        self.vars_by_uid: Dict[int, Var] = dict()
        self.vars_by_name: Dict[str, List[Var]] = dict()
        # Algebraic variables defined as one comparison, ``v = heaviside(arg)``, keyed to ``arg``.
        self.comparison_args_by_uid: Dict[int, Expr] = dict()
        var: Var
        for var in _iter_block_vars(block):
            if var.uid in self.vars_by_uid:
                pass
            else:
                self.vars_by_uid[var.uid] = var
                if var.name in self.vars_by_name:
                    self.vars_by_name[var.name].append(var)
                else:
                    named_vars: List[Var] = list()
                    named_vars.append(var)
                    self.vars_by_name[var.name] = named_vars

        # A DSL boolean such as ``set = Vdc > limit`` becomes the residual
        # ``set - heaviside(Vdc - limit)``. Recording its argument lets the logic
        # that reads ``set`` find where the comparison changes inside a step.
        pending_blocks: List[Block] = [block]
        while len(pending_blocks) > 0:
            current_block: Block = pending_blocks.pop()
            equation: Expr
            for equation in current_block.algebraic_eqs:
                if (isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
                        and isinstance(equation.right, Func) and equation.right.op == "heaviside"):
                    self.comparison_args_by_uid[equation.left.uid] = equation.right.arg
                else:
                    pass
            child_block: Block
            for child_block in current_block.children:
                pending_blocks.append(child_block)


def _get_expr_like_field(data: ProceduralLogicData, key: str) -> ProceduralLogicData:
    """
    Return one serialized procedural-expression field as a dictionary.

    :param data: Serialized procedural logic dictionary.
    :param key: Field name containing one serialized expression.
    :return: Serialized expression dictionary.
    """
    return _read_procedural_expression_record(data, key)


def _coerce_var_name(var_or_name: Var | str) -> str:
    """
    Normalize a variable reference to its string name.

    :param var_or_name: Symbolic variable or plain string name.
    :return: Variable name.
    """
    if isinstance(var_or_name, Var):
        symbolic_var: Var = var_or_name
        return symbolic_var.name
    else:
        name_text: str = str(var_or_name)
        return name_text


def _coerce_var_uid(var_or_name: Var | str | None) -> int | None:
    """
    Return the canonical UID of a variable reference given as a live variable.

    :param var_or_name: Symbolic variable, plain string name or ``None``.
    :return: Variable UID, or ``None`` when only a name (or nothing) was given.
    """
    if isinstance(var_or_name, Var):
        symbolic_var: Var = var_or_name
        return symbolic_var.uid
    else:
        return None


def _append_history_sample(history: List[Tuple[float, float]], sample_time: float, value: float) -> None:
    """
    Append or overwrite one time-stamped sample in a monotonic history buffer.

    :param history: In-place sample buffer.
    :param sample_time: Accepted sample time.
    :param value: Sampled value.
    :return: None.
    """
    if len(history) > 0 and abs(history[-1][0] - sample_time) <= 1e-12:
        history[-1] = (sample_time, value)
    else:
        history.append((sample_time, value))


def _history_sample_at_or_before(history: List[Tuple[float, float]], target_time: float) -> float:
    """
    Return the latest history sample not newer than ``target_time``.

    :param history: Monotonic time-stamped samples.
    :param target_time: Requested delayed lookup time.
    :return: Sampled value.
    """
    if len(history) == 0:
        return 0.0

    selected_value: float = history[0][1]
    for sample_time, sample_value in history:
        if sample_time <= target_time:
            selected_value = sample_value
        else:
            break
    return selected_value


def _prune_history_keep_last_before(history: List[Tuple[float, float]], cutoff_time: float) -> None:
    """
    Drop stale history samples while keeping the last one before ``cutoff_time``.

    :param history: Monotonic time-stamped samples.
    :param cutoff_time: Oldest time worth keeping for future delayed lookups.
    :return: None.
    """
    if len(history) <= 2:
        return

    keep_from: int = 0
    for idx, (sample_time, _sample_value) in enumerate(history):
        if sample_time <= cutoff_time:
            keep_from = idx
        else:
            break

    if keep_from > 0:
        del history[:keep_from]


def _bool_expr(expr: Expr | Comparison | float | int) -> Expr:
    """
    Convert a boolean-like procedural input into a symbolic expression.

    :param expr: Comparison, expression, or scalar encoded as 0/1.
    :return: Symbolic expression representing the boolean quantity.
    """
    if isinstance(expr, Comparison):
        comparison_expr: Comparison = expr
        return comparison_expr.to_expression()
    elif isinstance(expr, Expr):
        symbolic_expr: Expr = expr
        return symbolic_expr
    else:
        scalar_value: float = float(expr)
        return Const(scalar_value)


def _value_expr(expr: Expr | Comparison | float | int) -> Expr:
    """
    Convert a procedural scalar input into a symbolic expression.

    :param expr: Comparison, expression, or scalar value.
    :return: Symbolic expression representing the input value.
    """
    if isinstance(expr, Comparison):
        comparison_expr: Comparison = expr
        return comparison_expr.to_expression()
    elif isinstance(expr, Expr):
        symbolic_expr: Expr = expr
        return symbolic_expr
    else:
        scalar_value: float = float(expr)
        return Const(scalar_value)


def bool_and(*args: Expr | Comparison | float | int) -> Expr:
    """
    Build the boolean AND of one or more procedural expressions.

    :param args: Boolean-like expressions encoded as 0/1 values.
    :return: Expression equal to 1.0 only when all inputs are true.
    """
    if len(args) == 0:
        return Const(1.0)

    result = _bool_expr(args[0])
    for arg in args[1:]:
        result = result * _bool_expr(arg)
    return result


def bool_or(*args: Expr | Comparison | float | int) -> Expr:
    """
    Build the boolean OR of one or more procedural expressions.

    :param args: Boolean-like expressions encoded as 0/1 values.
    :return: Expression equal to 1.0 when at least one input is true.
    """
    if len(args) == 0:
        return Const(0.0)

    result = _bool_expr(args[0])
    for arg in args[1:]:
        arg_expr = _bool_expr(arg)
        result = Const(1.0) - (Const(1.0) - result) * (Const(1.0) - arg_expr)
    return result


def bool_not(arg: Expr | Comparison | float | int) -> Expr:
    """
    Build the boolean NOT of one procedural expression.

    :param arg: Boolean-like expression encoded as 0/1.
    :return: Expression equal to 1.0 when the input is false.
    """
    return Const(1.0) - _bool_expr(arg)


def bool_nand(*args: Expr | Comparison | float | int) -> Expr:
    """
    Build the boolean NAND of one or more procedural expressions.

    :param args: Boolean-like expressions encoded as 0/1 values.
    :return: Expression equal to the negated AND of the inputs.
    """
    return bool_not(bool_and(*args))


def bool_nor(*args: Expr | Comparison | float | int) -> Expr:
    """
    Build the boolean NOR of one or more procedural expressions.

    :param args: Boolean-like expressions encoded as 0/1 values.
    :return: Expression equal to the negated OR of the inputs.
    """
    return bool_not(bool_or(*args))


def bool_eor(left: Expr | Comparison | float | int, right: Expr | Comparison | float | int) -> Expr:
    """
    Build the exclusive-OR of two procedural expressions.

    :param left: Left boolean-like expression.
    :param right: Right boolean-like expression.
    :return: Expression equal to 1.0 only when exactly one input is true.
    """
    left_expr = _bool_expr(left)
    right_expr = _bool_expr(right)
    return left_expr + right_expr - Const(2.0) * left_expr * right_expr


def select(
    boolexpr: Expr | Comparison | float | int,
    when_true: Expr | Comparison | float | int,
    when_false: Expr | Comparison | float | int,
) -> Expr:
    """
    Reject equation-level select usage in the public procedural API.

    :param boolexpr: Switching condition.
    :param when_true: Value chosen for the true branch.
    :param when_false: Value chosen for the false branch.
    :return: Never returns because public equation-level selection is blocked.
    """
    _unused = (boolexpr, when_true, when_false)
    raise RuntimeError(
        "`select()` is blocked in equation expressions. Move the switching decision to "
        "`block.procedural_logic` and consume the resulting mode/flag inside the equations."
    )


def ifelse(
    boolexpr: Expr | Comparison | float | int,
    when_true: Expr | Comparison | float | int,
    when_false: Expr | Comparison | float | int,
) -> Expr:
    """
    Reject equation-level ifelse usage in the public procedural API.

    :param boolexpr: Switching condition.
    :param when_true: Value chosen for the true branch.
    :param when_false: Value chosen for the false branch.
    :return: Never returns because public equation-level selection is blocked.
    """
    _unused = (boolexpr, when_true, when_false)
    raise RuntimeError(
        "`ifelse()` is blocked in equation expressions. Move the switching decision to "
        "`block.procedural_logic` and consume the resulting mode/flag inside the equations."
    )


class ProceduralNumericEvaluator:
    """Evaluate one procedural expression against an accepted solver snapshot.

    :param logic: Bound procedural state machine that owns sample-time rules.
    :param expression: Declarative expression evaluated by the wrapper.
    """

    __slots__ = ("_logic", "_expression")

    def __init__(
            self,
            logic: "ProceduralLogicBase",
            expression: Expr | Comparison | float | int | bool,
    ) -> None:
        """Store one evaluator without creating executable source code.

        :param logic: Bound procedural state machine.
        :param expression: Declarative expression or scalar.
        :return: None.
        """
        self._logic: ProceduralLogicBase = logic
        self._expression: Expr | Comparison | float | int | bool = expression

    def __call__(self, t: float, x: Vec, params: Vec) -> float:
        """Evaluate the stored expression using one accepted runtime snapshot.

        :param t: Solver time supplied to the procedural update.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: Numeric expression value.
        """
        return self._logic.evaluate_numeric_expression(
            expr=self._expression,
            t=t,
            x=x,
            params=params,
        )


class ProceduralLogicBase:
    """
    Base class for procedural logic objects attached to symbolic blocks.

    Procedural logic is evaluated outside the compiled residual kernels and is intended
    to drive runtime modes, retained flags, timers, or event scheduling in a structured way.
    """

    __slots__ = [
        "name",
        "_problem",
        "_sample_time",
        "_expr_plan_cache",
        "_comparison_expr_cache",
        "_expr_binding_cache",
        "_compiled_expr_cache",
        "_compiled_expressions_enabled",
        "_output_parameter_indices",
        "_var_index",
    ]
    logic_tpe = ProceduralLogicType.Base

    def __init__(self, name: str = "") -> None:
        self.name = name
        self._problem: Optional[ProceduralProblem] = None
        self._sample_time: Optional[float] = None
        self._expr_plan_cache: Dict[int, List[Tuple[int, int, int]]] = dict()
        self._comparison_expr_cache: Dict[int, Expr] = dict()
        self._expr_binding_cache: Dict[int, Dict[int, float]] = dict()
        self._compiled_expr_cache: Dict[int, Callable[..., float]] = dict()
        self._compiled_expressions_enabled: bool = True
        self._output_parameter_indices: List[int] = list()
        self._var_index: _ProceduralVarIndex | None = None

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Bind the logic to a concrete RMS or EMT problem.

        Variable references resolve against the index lent by the updater that
        binds this entry; an entry bound on its own indexes ``problem.sys_block``
        on each lookup, so overrides resolve their variables after this call.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: RMS or EMT problem owning the block and variable maps.
        :return: None
        """
        self._problem = problem
        self._sample_time = None
        self._expr_plan_cache = dict()
        self._comparison_expr_cache = dict()
        self._expr_binding_cache = dict()
        self._compiled_expr_cache = dict()
        self._compiled_expressions_enabled = expression_mode == ProceduralExpressionMode.Compiled
        self._output_parameter_indices = list()

    def _bind_with_var_index(self, problem: ProceduralProblem, expression_mode: ProceduralExpressionMode,
                             var_index: _ProceduralVarIndex) -> None:
        """
        Bind the logic resolving its variable references in an index shared by many entries.

        :param problem: RMS or EMT problem owning the block and variable maps.
        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param var_index: Index of ``problem.sys_block`` built once for the whole binding.
        :return: None
        """
        self._var_index = var_index
        try:
            self.bind(problem, expression_mode)
        finally:
            self._var_index = None

    def _find_bound_var(self, var_uid: int | None, var_name: str) -> Var:
        """
        Resolve one referenced variable of the bound problem, by UID when stored, else by name.

        The name path serves legacy data without UIDs and rejects a name shared by
        two different variables.

        :param var_uid: Canonical variable UID or ``None`` for a legacy name reference.
        :param var_name: Variable name used when no UID is stored.
        :return: Referenced symbolic variable.
        """
        var_index: _ProceduralVarIndex = self._get_bound_var_index()
        if var_uid is None:
            named_vars: List[Var] | None = var_index.vars_by_name.get(var_name, None)
            if named_vars is None:
                raise KeyError(f"Variable '{var_name}' not found in block tree")
            elif len(named_vars) > 1:
                raise KeyError(f"Variable name '{var_name}' is ambiguous in block tree")
            else:
                return named_vars[0]
        else:
            uid_var: Var | None = var_index.vars_by_uid.get(var_uid, None)
            if uid_var is None:
                raise KeyError(f"Procedural variable UID '{var_uid}' was not found")
            else:
                return uid_var

    def _find_bound_var_optional(self, var_uid: int | None, var_name: str | None) -> Var | None:
        """
        Resolve one optional referenced variable of the bound problem.

        A stored UID must exist; a legacy name returns its first match or ``None``.

        :param var_uid: Canonical variable UID or ``None`` for a legacy name reference.
        :param var_name: Variable name used when no UID is stored, or ``None``.
        :return: Referenced symbolic variable or ``None``.
        """
        if var_uid is not None:
            return self._find_bound_var(var_uid, "" if var_name is None else var_name)
        elif var_name is None:
            return None
        else:
            named_vars: List[Var] | None = self._get_bound_var_index().vars_by_name.get(var_name, None)
            if named_vars is None:
                return None
            else:
                return named_vars[0]

    def _get_bound_var_index(self) -> _ProceduralVarIndex:
        """
        Return the variable index lent for the current binding, or index the bound problem.

        The lent index lives only while :meth:`_bind_with_var_index` runs, so no entry
        keeps the block tree alive or resolves against a previous problem.

        :return: Index shared by the binding updater, or a fresh index of ``problem.sys_block``.
        """
        if self._var_index is None:
            return _ProceduralVarIndex(block=self._get_problem().sys_block)
        else:
            return self._var_index

    def _register_output_parameter_index(self, parameter_index: int) -> None:
        """Register one runtime-parameter slot written by this logic entry.

        The declaration is populated during :meth:`bind` so the numerical
        problem can distinguish a deliberately deferred procedural output from
        an unresolved ``mode_dict`` parameter.

        :param parameter_index: Flat runtime-parameter index written by the entry.
        :return: None.
        """
        if parameter_index < 0:
            pass
        elif parameter_index in self._output_parameter_indices:
            pass
        else:
            self._output_parameter_indices.append(parameter_index)

    def get_output_parameter_indices(self) -> Tuple[int, ...]:
        """Return the bound runtime-parameter slots written by this entry.

        :return: Immutable tuple of flat runtime-parameter indices.
        """
        return tuple(self._output_parameter_indices)

    def _get_normalized_expr(self, expr: Expr | Comparison) -> Expr:
        if isinstance(expr, Comparison):
            key = id(expr)
            if key in self._comparison_expr_cache:
                return self._comparison_expr_cache[key]

            expr_eval = expr.to_expression()
            self._comparison_expr_cache[key] = expr_eval
            return expr_eval

        return expr

    def _build_expr_plan(self, expr_eval: Expr, problem: ProceduralProblem) -> List[Tuple[int, int, int]]:
        """Resolve every expression variable to its procedural runtime source.

        Time variables deliberately retain separate source kinds because the
        accepted sample clock and the target solver boundary have different
        semantics during an implicit step. All other variables resolve through
        the typed state, runtime-parameter, or constant-parameter mappings.

        :param expr_eval: Normalized symbolic expression to bind.
        :param problem: Procedural runtime mapping provider.
        :return: Unique ``(uid, source kind, source index)`` bindings.
        """
        # Plan tuple layout: (uid, source_kind, source_idx)
        # source_kind: 0 -> x/state-algebraic vars, 1 -> runtime params,
        # 2 -> const params, 3 -> accepted sample time, 4 -> target global time
        refs_by_uid: Dict[int, Tuple[int, int, int]] = dict()

        var: Var
        for var in expr_eval.get_vars():
            if var.name == "glob_time" or var.uid == problem.glob_time.uid:
                refs_by_uid[var.uid] = (var.uid, 4, -1)
            elif var.name == "time":
                refs_by_uid[var.uid] = (var.uid, 3, -1)
            else:
                idx_var: int | None = problem.uid2idx_vars.get(var.uid, None)
                if idx_var is not None:
                    refs_by_uid[var.uid] = (var.uid, 0, int(idx_var))
                else:
                    idx_runtime: int | None = problem.uid2idx_event_params.get(
                        var.uid,
                        None,
                    )
                    if idx_runtime is not None:
                        refs_by_uid[var.uid] = (var.uid, 1, int(idx_runtime))
                    else:
                        idx_const: int | None = problem.uid2idx_params.get(
                            var.uid,
                            None,
                        )
                        if idx_const is not None:
                            refs_by_uid[var.uid] = (var.uid, 2, int(idx_const))
                        else:
                            raise KeyError(
                                f"Unknown procedural variable '{var.name}'"
                            )

        return list(refs_by_uid.values())

    def _get_expr_plan(self, expr_eval: Expr, problem: ProceduralProblem) -> List[Tuple[int, int, int]]:
        """Return the cached runtime-reference plan for an expression.

        :param expr_eval: Symbolic expression whose variable references are needed.
        :param problem: Runtime problem that maps symbolic UIDs to storage indices.
        :return: Ordered variable UID, storage kind, and storage index tuples.
        """
        key = id(expr_eval)
        if key in self._expr_plan_cache:
            return self._expr_plan_cache[key]

        plan = self._build_expr_plan(expr_eval, problem)
        self._expr_plan_cache[key] = plan
        return plan

    def _prepare_numeric_expression(
            self,
            expr: Expr | Comparison | float | int | bool,
    ) -> None:
        """Eagerly compile one compound expression during logic binding.

        Scalars, constants, and single variables retain their cheaper direct
        access paths. Compound expressions and comparisons are compiled once
        before the first boundary update.

        :param expr: Declarative expression used by this logic entry.
        :return: None.
        """
        if not self._compiled_expressions_enabled or isinstance(expr, (float, int)):
            pass
        else:
            expr_eval: Expr = self._get_normalized_expr(expr)
            if isinstance(expr_eval, (Const, Var)):
                pass
            else:
                compiler: ProceduralExpressionCompiler = self._get_problem().get_procedural_expression_compiler()
                self._compiled_expr_cache[id(expr_eval)] = compiler.compile(expr_eval)

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Update mode or event parameters before the Newton step.

        :param t: Current solver time.
        :param x: Current accepted state.
        :param params: Runtime parameter vector to mutate in place.
        :return: None
        """
        _unused = (t, x, params)

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Return the next exact event time inside the interval if known.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: Event time or None.
        """
        self._sample_time = float(t_prev)
        _unused = t_target
        return None

    def get_condition_exprs(self) -> List[Expr | Comparison]:
        """
        Return the boolean conditions whose changes this entry reacts to.

        The solver places a step boundary where a threshold comparison inside
        one of them changes, so the entry is refreshed right after the change.

        :return: Conditions read by the entry; none by default.
        """
        return list()

    def can_change_output(self, t: float, x: Vec, params: Vec) -> bool:
        """
        Tell whether a refresh at this point could change the entry output.

        A located threshold crossing only needs a step boundary when the entry
        would react to it. Entries without a cheap answer react to every crossing.

        :param t: Time of the point.
        :param x: Solution at the point.
        :param params: Runtime parameter vector.
        :return: True unless the entry knows its output would stay unchanged.
        """
        return True

    def remap(self, var_mapping: VarRemap) -> "ProceduralLogicBase":
        """
        Clone one logic entry under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped procedural logic entry.
        """
        _unused = var_mapping
        return build_procedural_logic_entry(procedural_logic_entry_to_dict(self))

    def remap_with_structural_vars(
            self,
            var_mapping: VarRemap,
            structural_var_mapping: Dict[int, Var],
    ) -> "ProceduralLogicBase":
        """Clone one entry with symbolic and stable structural mappings.

        Ordinary procedural entries contain expressions or names and therefore
        use their established symbolic remapping. Entries holding live variable
        references override this method to consume the stable structural map.

        :param var_mapping: Variable and name substitution map.
        :param structural_var_mapping: Stable source identities mapped to cloned variables.
        :return: Remapped procedural logic entry.
        """
        _unused: Dict[int, Var] = structural_var_mapping
        return self.remap(var_mapping)

    def to_data(self) -> ProceduralLogicData:
        """Return the version-independent declarative logic representation.

        :return: Typed declarative logic data.
        """
        return procedural_logic_entry_to_dict(self)

    def _get_problem(self) -> ProceduralProblem:
        """
        Return the bound EMT problem.

        :return: Bound EMT problem.
        """
        if self._problem is None:
            raise RuntimeError("Procedural logic must be bound to an EMT problem before runtime evaluation")
        return self._problem

    def _get_sample_time(self, t: float) -> float:
        """
        Return the accepted sample time associated with the current update.

        :param t: Current solver time.
        :return: Accepted sample time.
        """
        return float(t if self._sample_time is None else self._sample_time)

    def evaluate_numeric_expression(
            self,
            expr: Expr | Comparison | float | int | bool,
            t: float,
            x: Vec,
            params: Vec,
    ) -> float:
        """
        Evaluate a procedural expression against the accepted EMT state.

        :param expr: Expression or comparison to evaluate.
        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: Numeric value of the expression.
        """
        # The evaluator always resolves symbols against the accepted state, not the Newton iterate.
        problem = self._get_problem()
        sample_time = self._get_sample_time(t)

        if isinstance(expr, (float, int)):
            return float(expr)

        expr_eval: Expr = self._get_normalized_expr(expr)

        if isinstance(expr_eval, Const):
            return 0.0 if expr_eval.value is None else float(expr_eval.value)

        if isinstance(expr_eval, Var):
            # Fast-path single variables because they dominate the procedural runtime workload.
            if expr_eval.name == "glob_time":
                # Global time belongs to the target boundary being evaluated.
                # The accepted state may still come from the previous boundary,
                # but delaying this clock would postpone time-driven selectors
                # by one complete integration step.
                return float(t)
            elif expr_eval.name == "time":
                return sample_time
            else:
                pass

            idx_var = problem.uid2idx_vars.get(expr_eval.uid, None)
            if idx_var is not None:
                return float(x[idx_var])

            idx_runtime = problem.uid2idx_event_params.get(expr_eval.uid, None)
            if idx_runtime is not None:
                return float(params[idx_runtime])

            idx_const = problem.uid2idx_params.get(expr_eval.uid, None)
            if idx_const is not None:
                n_runtime = problem.get_variable_parameter_number()
                if len(params) >= n_runtime + len(problem.get_parameters_values()):
                    return float(params[n_runtime + idx_const])
                return float(problem.get_parameters_values()[idx_const].value)

            raise KeyError(f"Unknown procedural variable '{expr_eval.name}'")

        if self._compiled_expressions_enabled:
            compiled_kernel: Callable[..., float] | None = self._compiled_expr_cache.get(
                id(expr_eval),
                None,
            )
            if compiled_kernel is None:
                raise RuntimeError(
                    "Procedural expression was not compiled during bind: "
                    + repr(expr_eval)
                )
            else:
                compiler: ProceduralExpressionCompiler = problem.get_procedural_expression_compiler()
                return float(compiled_kernel(
                    x,
                    params,
                    compiler.fixed_values,
                    sample_time,
                    float(t),
                ))
        else:
            pass

        plan: List[Tuple[int, int, int]] = self._get_expr_plan(
            expr_eval=expr_eval,
            problem=problem,
        )
        n_runtime: int = problem.get_variable_parameter_number()
        const_values: List[Const] = problem.get_parameters_values()
        params_has_consts: bool = len(params) >= n_runtime + len(const_values)
        binding_key: int = id(expr_eval)
        uid_bindings: Dict[int, float] | None = self._expr_binding_cache.get(
            binding_key,
            None,
        )
        if uid_bindings is None:
            uid_bindings = dict()
            self._expr_binding_cache[binding_key] = uid_bindings
        else:
            pass

        uid: int
        source_kind: int
        source_idx: int
        for uid, source_kind, source_idx in plan:
            if source_kind == 0:
                uid_bindings[uid] = float(x[source_idx])
            else:
                if source_kind == 1:
                    uid_bindings[uid] = float(params[source_idx])
                else:
                    if source_kind == 2:
                        if params_has_consts:
                            uid_bindings[uid] = float(
                                params[n_runtime + source_idx]
                            )
                        else:
                            uid_bindings[uid] = float(
                                const_values[source_idx].value
                            )
                    elif source_kind == 3:
                        uid_bindings[uid] = sample_time
                    else:
                        uid_bindings[uid] = float(t)

        # Declarative global time is the current solver boundary even though
        # ordinary state variables are sampled from the accepted snapshot.
        uid_bindings[problem.glob_time.uid] = float(t)

        return float(expr_eval.eval_uid(uid_bindings))

    def _eval_bool(self, expr: Expr | Comparison, t: float, x: Vec, params: Vec) -> bool:
        """
        Evaluate one procedural condition using the accepted EMT state.

        :param expr: Expression or comparison to evaluate.
        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: True when the expression evaluates above 0.5.
        """
        return self.evaluate_numeric_expression(expr, t, x, params) > 0.5

    def _build_numeric_evaluator(
            self,
            expr: Expr | Comparison | float | int | bool,
    ) -> ProceduralNumericEvaluator:
        """Build one typed evaluator without nested or generated functions.

        :param expr: Declarative procedural expression or scalar.
        :return: Evaluator bound to this procedural state machine.
        """
        self._get_problem()
        self._prepare_numeric_expression(expr)
        return ProceduralNumericEvaluator(logic=self, expression=expr)



class ConditionalDiagnosticLogic(ProceduralLogicBase):
    """Preserve one conditional source-model diagnostic declaratively.

    The entry deliberately owns no presentation side effect. Solver or UI code
    may later consume the typed condition and exact message according to its
    logging policy without making import-time data executable.

    :param condition_expr: Boolean expression that activates the diagnostic.
    :param message: Exact source diagnostic text.
    :param initialization_only: Whether PowerFactory evaluates it only during initialization.
    :param name: Optional diagnostic display name.
    """

    __slots__ = ("condition_expr", "message", "initialization_only")
    logic_tpe = ProceduralLogicType.ConditionalDiagnostic

    def __init__(
            self,
            condition_expr: Expr | Comparison,
            message: str,
            initialization_only: bool,
            name: str = "",
    ) -> None:
        """Store one source-model diagnostic without executing it.

        :param condition_expr: Boolean expression that activates the diagnostic.
        :param message: Exact diagnostic text.
        :param initialization_only: Whether this is an initialization-only ``outfix`` declaration.
        :param name: Optional diagnostic display name.
        :return: None.
        """
        super().__init__(name=name)
        self.condition_expr: Expr | Comparison = condition_expr
        self.message: str = message
        self.initialization_only: bool = initialization_only

    def remap(self, var_mapping: VarRemap) -> "ConditionalDiagnosticLogic":
        """Clone the diagnostic under a symbolic variable mapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped diagnostic declaration.
        """
        remapped_condition: Expr | Comparison = _subs_expr_like(
            expr=self.condition_expr,
            mapping=var_mapping,
        )
        return ConditionalDiagnosticLogic(
            condition_expr=remapped_condition,
            message=self.message,
            initialization_only=self.initialization_only,
            name=self.name,
        )


class DelayedSwitchEventLogic(ProceduralLogicBase):
    """Apply one delayed switch command on a guarded rising trigger edge."""

    __slots__ = (
        "output_var_name",
        "guard_expr",
        "trigger_expr",
        "delay_expr",
        "target_device_idtag",
        "target_switch_idtag",
        "target_terminal_index",
        "initial_closed",
        "command_closed",
        "output_idx",
        "state",
        "initialized",
        "trigger_was_high",
        "pending_event_time",
        "fired",
    )
    logic_tpe = ProceduralLogicType.DelayedSwitchEvent

    def __init__(
        self,
        output_var_name: str,
        guard_expr: Expr | Comparison,
        trigger_expr: Expr | Comparison,
        delay_expr: Expr | Comparison,
        target_device_idtag: str,
        target_switch_idtag: str,
        target_terminal_index: int,
        initial_closed: bool,
        command_closed: bool,
        name: str = "",
    ) -> None:
        """Store one executable switch-event declaration.

        :param output_var_name: Runtime mode representing the switch position.
        :param guard_expr: Event enable expression; values at least ``0.5`` enable it.
        :param trigger_expr: Expression whose rising zero crossing arms the event.
        :param delay_expr: Non-negative delay evaluated when the trigger rises.
        :param target_device_idtag: Exact physical equipment identifier.
        :param target_switch_idtag: Exact switch identifier resolved from the source slot.
        :param target_terminal_index: Physical equipment terminal containing the switch.
        :param initial_closed: Exported initial switch position.
        :param command_closed: Switch position applied when the event fires.
        :param name: Human-readable event name.
        :return: None.
        """
        super().__init__(name=name)
        self.output_var_name: str = output_var_name
        self.guard_expr: Expr | Comparison = guard_expr
        self.trigger_expr: Expr | Comparison = trigger_expr
        self.delay_expr: Expr | Comparison = delay_expr
        self.target_device_idtag: str = target_device_idtag
        self.target_switch_idtag: str = target_switch_idtag
        self.target_terminal_index: int = target_terminal_index
        self.initial_closed: bool = initial_closed
        self.command_closed: bool = command_closed
        self.output_idx: int = -1
        self.state: float = 1.0 if initial_closed else 0.0
        self.initialized: bool = False
        self.trigger_was_high: bool = False
        self.pending_event_time: Optional[float] = None
        self.fired: bool = False

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Resolve the local switch-position mode and clear runtime state.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound RMS or EMT problem.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(None, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.guard_expr)
        self._prepare_numeric_expression(self.trigger_expr)
        self._prepare_numeric_expression(self.delay_expr)
        self.state = 1.0 if self.initial_closed else 0.0
        self.initialized = False
        self.trigger_was_high = False
        self.pending_event_time = None
        self.fired = False

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """Return the exact delayed command boundary inside the next step.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: Pending event time inside the interval, if any.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        if (
            self.pending_event_time is not None
            and t_prev < self.pending_event_time <= t_target
        ):
            return self.pending_event_time
        else:
            return None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Detect a guarded rising edge and apply its delayed command once.

        :param t: Current accepted solver time.
        :param x: Current accepted state vector.
        :param params: Runtime parameter vector updated in place.
        :return: None.
        """
        trigger_high: bool = self.evaluate_numeric_expression(self.trigger_expr, t, x, params) > 0.0
        if not self.initialized:
            self.initialized = True
            self.trigger_was_high = trigger_high
        else:
            rising_edge: bool = trigger_high and not self.trigger_was_high
            guard_enabled: bool = self.evaluate_numeric_expression(self.guard_expr, t, x, params) >= 0.5
            if rising_edge and guard_enabled and not self.fired and self.pending_event_time is None:
                effective_delay_seconds: float = max(
                    0.0,
                    self.evaluate_numeric_expression(self.delay_expr, t, x, params),
                )
                self.pending_event_time = (
                    self._get_sample_time(t) + effective_delay_seconds
                )
            else:
                pass
            self.trigger_was_high = trigger_high

        if self.pending_event_time is not None and t >= self.pending_event_time - 1.0e-15:
            self.state = 1.0 if self.command_closed else 0.0
            self.pending_event_time = None
            self.fired = True
        else:
            pass
        params[self.output_idx] = self.state

    def remap(self, var_mapping: VarRemap) -> "DelayedSwitchEventLogic":
        """Clone the event under one symbolic variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped switch event.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return DelayedSwitchEventLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            guard_expr=_subs_expr_like(self.guard_expr, var_mapping),
            trigger_expr=_subs_expr_like(self.trigger_expr, var_mapping),
            delay_expr=_subs_expr_like(self.delay_expr, var_mapping),
            target_device_idtag=self.target_device_idtag,
            target_switch_idtag=self.target_switch_idtag,
            target_terminal_index=self.target_terminal_index,
            initial_closed=self.initial_closed,
            command_closed=self.command_closed,
            name=self.name,
        )


class FixedSampleLogic(ProceduralLogicBase):
    """
    Retain the initial truth value of one condition in a runtime mode variable.
    """

    __slots__ = ["output_var_name", "output_var_uid", "condition_expr", "output_idx", "initialized"]
    logic_tpe = ProceduralLogicType.FixedSample

    def __init__(self, output_var_name: str, condition_expr: Expr | Comparison, name: str = "",
                 output_var_uid: int | None = None) -> None:
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid = output_var_uid
        self.condition_expr = condition_expr
        self.output_idx = -1
        self.initialized = False

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the runtime output slot for this logic entry.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        output_var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.condition_expr)
        self.initialized = False

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Sample the condition once and keep it fixed afterward.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        if self.initialized:
            return

        params[self.output_idx] = 1.0 if self._eval_bool(self.condition_expr, t, x, params) else 0.0
        self.initialized = True

    def remap(self, var_mapping: VarRemap) -> "FixedSampleLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped fixed-sample logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return FixedSampleLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            condition_expr=_subs_expr_like(self.condition_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class SampledValueLogic(ProceduralLogicBase):
    """
    Sample one expression at each accepted step and store it in a runtime mode variable.
    """

    __slots__ = [
        "output_var_name",
        "output_var_uid",
        "source_expr",
        "output_idx",
        "_source_eval",
        "retain_until_accepted",
        "trial_dependent",
    ]
    logic_tpe = ProceduralLogicType.SampledValue

    def __init__(
            self,
            output_var_name: str,
            source_expr: Expr | Comparison,
            name: str = "",
            output_var_uid: int | None = None,
            retain_until_accepted: bool = False,
            trial_dependent: bool = False,
    ) -> None:
        """Create one accepted-state projection into a runtime parameter.

        :param output_var_name: Persisted output name for legacy compatibility.
        :param source_expr: Declarative source expression.
        :param name: Optional logic name.
        :param output_var_uid: Exact canonical output UID when available.
        :param retain_until_accepted: Read only the retained sample until the solver accepts a boundary.
        :param trial_dependent: Recompute for each internal solver trial using its own preceding state.
        :return: None.
        """
        if retain_until_accepted and trial_dependent:
            raise ValueError('A trial-dependent sample cannot be held until acceptance')
        else:
            pass
        super().__init__(name=name)
        self.output_var_name: str = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.source_expr: Expr | Comparison = source_expr
        self.output_idx: int = -1
        self._source_eval: ProceduralNumericEvaluator | None = None
        self.retain_until_accepted: bool = retain_until_accepted
        self.trial_dependent: bool = trial_dependent

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the runtime output slot for this sampled value.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        if self.output_var_uid is None:
            output_var: Var = self._find_bound_var(None, self.output_var_name)
            output_uid = output_var.uid
        else:
            output_uid = self.output_var_uid
            if output_uid not in problem.uid2idx_event_params:
                raise KeyError(
                    f"Procedural output UID '{self.output_var_uid}' was not found"
                )
        self.output_idx = int(problem.uid2idx_event_params[output_uid])
        self._register_output_parameter_index(self.output_idx)
        self._source_eval = self._build_numeric_evaluator(self.source_expr)

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Refresh the sampled value using the accepted state.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        if self.retain_until_accepted:
            # The explicit initializer or an accepted boundary owns this slot.
            pass
        else:
            params[self.output_idx] = self.evaluate_sample(t, x, params)

    def evaluate_sample(self, t: float, x: Vec, params: Vec) -> float:
        """Read a sample from the state at the supplied boundary.

        :param t: Boundary time.
        :param x: State being sampled.
        :param params: Runtime parameters at the supplied boundary.
        :return: Value of the sampling expression.
        """
        if self._source_eval is None:
            self._source_eval = self._build_numeric_evaluator(self.source_expr)
        else:
            pass
        return self._source_eval(t, x, params)

    def remap(self, var_mapping: VarRemap) -> "SampledValueLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped sampled-value logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return SampledValueLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            name=self.name,
            retain_until_accepted=self.retain_until_accepted,
            trial_dependent=self.trial_dependent,
            output_var_uid=_remap_var_uid(
                var_uid=self.output_var_uid,
                var_mapping=var_mapping,
            ),
        )


class ScheduledBoundaryLogic(ProceduralLogicBase):
    """Request exact solver boundaries at a finite set of known times."""

    __slots__ = ('times',)
    logic_tpe = ProceduralLogicType.ScheduledBoundary

    def __init__(self, times: tuple[float, ...], name: str = '') -> None:
        """Store strictly increasing event times.

        :param times: Finite, strictly increasing simulation times.
        :param name: Diagnostic declaration name.
        :raises ValueError: Nonfinite or unordered event times.
        """
        super().__init__(name=name)
        if (any(not math.isfinite(value) for value in times)
                or any(times[index] >= times[index + 1] for index in range(len(times) - 1))):
            raise ValueError('Scheduled boundaries must be finite and strictly increasing')
        else:
            self.times: tuple[float, ...] = times

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Return the earliest scheduled time within the proposed solver step.

        :param t_prev: Previous accepted time.
        :param t_target: Proposed end time.
        :return: Next boundary or None.
        """
        index: int = bisect_right(self.times, t_prev)
        if index < len(self.times) and self.times[index] <= t_target:
            return self.times[index]
        else:
            return None


class PeriodicSampleLogic(ProceduralLogicBase):
    """Hold one sampled expression at a fixed positive interval."""

    __slots__ = [
        'output_var_name', 'output_var_uid', 'source_expr', 'sample_period',
        'output_idx', 'source_eval', 'sample_origin', 'sample_index',
        'next_sample_time', 'last_sample_time',
    ]
    logic_tpe = ProceduralLogicType.PeriodicSample

    def __init__(
            self,
            output_var_name: str,
            source_expr: Expr | Comparison,
            sample_period: float,
            name: str = '',
            output_var_uid: int | None = None,
    ) -> None:
        """Create one periodic sample-and-hold declaration.

        :param output_var_name: Runtime event-parameter output name.
        :param source_expr: Signal sampled at each clock boundary.
        :param sample_period: Positive interval between samples, in seconds.
        :param name: Optional procedural entry name.
        :param output_var_uid: Stable output UID when the template provides it.
        :raises ValueError: The sample interval is not positive and finite.
        """
        super().__init__(name=name)
        if not math.isfinite(sample_period) or sample_period <= 0.0:
            raise ValueError('Periodic sample interval must be finite and positive')
        else:
            pass
        self.output_var_name: str = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.source_expr: Expr | Comparison = source_expr
        self.sample_period: float = sample_period
        self.output_idx: int = -1
        self.source_eval: Callable[..., float] | None = None
        self.sample_origin: float | None = None
        self.sample_index: int = 1
        self.next_sample_time: float | None = None
        self.last_sample_time: float | None = None

    def bind(
            self,
            problem: ProceduralProblem,
            expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled,
    ) -> None:
        """Bind the output and source evaluator to the compiled RMS problem.

        :param problem: Runtime problem that owns this sample-and-hold.
        :param expression_mode: Compiled or interpreted expression binding.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self.source_eval = self._build_numeric_evaluator(self.source_expr)
        self.sample_origin = None
        self.sample_index = 1
        self.next_sample_time = None
        self.last_sample_time = None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Update the held output only at its initial or scheduled sample.

        :param t: Current accepted solver time.
        :param x: Accepted state vector.
        :param params: Mutable runtime parameter vector.
        :return: None.
        """
        sample_time: float = float(t)
        if self.source_eval is None:
            self.source_eval = self._build_numeric_evaluator(self.source_expr)
        else:
            pass
        if self.sample_origin is None:
            self.sample_origin = sample_time
        else:
            pass
        if self.last_sample_time is None:
            self.last_sample_time = sample_time
            if self.next_sample_time is None:
                self.next_sample_time = self.sample_origin + self.sample_period
            else:
                pass
            params[self.output_idx] = self.source_eval(sample_time, x, params)
        elif self.next_sample_time is not None and sample_time >= self.next_sample_time - 1.0e-12:
            params[self.output_idx] = self.source_eval(sample_time, x, params)
            self.last_sample_time = sample_time
            self.sample_index = int(math.floor(
                (sample_time - self.sample_origin) / self.sample_period + 1.0e-12,
            )) + 1
            self.next_sample_time = self.sample_origin + self.sample_index * self.sample_period
        else:
            pass

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Schedule the next exact sample boundary inside the requested step.

        :param t_prev: Previous accepted solver time.
        :param t_target: Nominal target time.
        :return: Next sample time when it lies inside the interval.
        """
        if self.next_sample_time is None:
            self.sample_origin = float(t_prev)
            self.sample_index = 1
            self.next_sample_time = self.sample_origin + self.sample_period
        else:
            pass
        if t_prev < self.next_sample_time <= t_target:
            return self.next_sample_time
        else:
            return None

    def remap(self, var_mapping: VarRemap) -> 'PeriodicSampleLogic':
        """Clone the sample-and-hold under a symbolic variable mapping.

        :param var_mapping: Old-to-new symbolic variable relationships.
        :return: Remapped periodic sample entry.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return PeriodicSampleLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            sample_period=self.sample_period,
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


def advance_sustained_timer(active: bool, sample_time: float, current_time: float,
                            delay: float, pickup_time: float | None) -> tuple[float | None, bool]:
    """Share continuous-condition timing between Genstat protection and step controls.

    :param active: Whether the triggering condition remains satisfied.
    :param sample_time: Accepted boundary at which the condition was sampled.
    :param current_time: Time at which timer expiry is evaluated.
    :param delay: Required uninterrupted duration in seconds.
    :param pickup_time: Start of the current sustained interval, or None.
    :return: Updated pickup time and whether the delay has elapsed.
    """
    if not active:
        return None, False
    else:
        start: float = sample_time if pickup_time is None else pickup_time
        ready: bool = delay <= 0.0 or current_time >= start + delay - 1e-15
        return start, ready


class DelayedStepControlLogic(ProceduralLogicBase):
    """Commit one bounded step after a persistent directional violation."""

    __slots__ = ('output_var_name', 'output_var_uid', 'direction_expr', 'step_delay',
                 'maximum_step', 'output_idx', 'direction_eval', 'direction', 'pickup_time',
                 'pickup_margin_expr', 'pickup_margin_eval', 'last_sample_time', 'last_margin',
                 'last_step_time', 'pause_timer', 'paused_elapsed')
    logic_tpe = ProceduralLogicType.DelayedStepControl

    def __init__(self, output_var_name: str, direction_expr: Expr,
                 step_delay: float, maximum_step: int, name: str = '',
                 output_var_uid: int | None = None,
                 pickup_margin_expr: Expr | None = None, pause_timer: bool = False) -> None:
        """Declare the controller without allocating runtime history.

        :param output_var_name: Held event parameter containing the connected step count.
        :param direction_expr: Signed increase/decrease request, zero within the band.
        :param step_delay: Required continuous violation time between step changes.
        :param maximum_step: Largest permissible connected-step count.
        :param name: Diagnostic declaration name.
        :param output_var_uid: Stable symbolic output identity.
        :param pickup_margin_expr: Signed deadband violation for interpolating pickup time.
        :param pause_timer: Preserve elapsed delay while no directional request is active.
        :return: None.
        """
        super().__init__(name=name)
        self.output_var_name: str = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.direction_expr: Expr = direction_expr
        if not math.isfinite(step_delay) or step_delay <= 0.0 or maximum_step < 1:
            raise ValueError('Delayed step control requires positive delay and maximum step')
        else:
            pass
        self.step_delay: float = step_delay
        self.maximum_step: int = maximum_step
        self.output_idx: int = -1
        self.direction_eval: ProceduralNumericEvaluator | None = None
        self.direction: int = 0
        self.pickup_time: float | None = None
        self.pickup_margin_expr: Expr | None = pickup_margin_expr
        self.pickup_margin_eval: ProceduralNumericEvaluator | None = None
        self.last_sample_time: float | None = None
        self.last_margin: float | None = None
        self.last_step_time: float | None = None
        self.pause_timer: bool = pause_timer
        self.paused_elapsed: float = 0.0

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Resolve the held output and reset the per-run controller timer.

        :param problem: Owning numerical problem.
        :param expression_mode: Compiled or interpreted expression evaluation.
        :return: None.
        """
        super().bind(problem, expression_mode)
        variable: Var
        variable = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[variable.uid])
        self._register_output_parameter_index(self.output_idx)
        self.direction_eval = self._build_numeric_evaluator(self.direction_expr)
        if self.pickup_margin_expr is not None:
            self.pickup_margin_eval = self._build_numeric_evaluator(self.pickup_margin_expr)
        else:
            self.pickup_margin_eval = None
        self.direction = 0
        self.pickup_time = None
        self.last_sample_time = None
        self.last_margin = None
        self.last_step_time = None
        self.paused_elapsed = 0.0

    def commit_boundary(self, t: float, x: Vec, params: Vec) -> None:
        """Change at most one step using only the accepted numerical snapshot.

        :param t: Accepted simulation time.
        :param x: Accepted network solution.
        :param params: Held runtime parameters.
        :return: None.
        """
        if self.direction_eval is not None:
            sample_time: float = float(t)
            self._sample_time = sample_time
            request: float = self.direction_eval(t, x, params)
            requested_direction: int = 1 if request > 0.5 else -1 if request < -0.5 else 0
            margin: float | None = None
            if self.pickup_margin_eval is not None:
                margin = self.pickup_margin_eval(t, x, params)
            else:
                pass
            step: int = int(round(float(params[self.output_idx])))
            if (requested_direction > 0 and step >= self.maximum_step) or (requested_direction < 0 and step <= 0):
                requested_direction = 0
            else:
                pass
            if self.pause_timer and requested_direction != self.direction:
                boundary: float = sample_time
                if (margin is not None and self.last_margin is not None and self.last_sample_time is not None
                        and self.last_sample_time < sample_time and self.last_margin * margin < 0.0):
                    boundary = self.last_sample_time + (-self.last_margin / (margin - self.last_margin)) * (
                        sample_time - self.last_sample_time)
                else:
                    pass
                if requested_direction == 0 and self.pickup_time is not None:
                    self.paused_elapsed = max(0.0, boundary - self.pickup_time)
                    self.pickup_time = None
                elif requested_direction != 0 and self.direction == 0:
                    self.pickup_time = boundary - self.paused_elapsed
                else:
                    pass
            elif not self.pause_timer and requested_direction != self.direction:
                self.pickup_time = None
                if (requested_direction != 0 and self.direction != 0
                        and self.last_step_time is not None
                        and self.last_sample_time == self.last_step_time):
                    # A tap can immediately drive the measurement beyond the
                    # opposite edge. Its new timer starts at that tap boundary.
                    self.pickup_time = self.last_step_time
                elif (requested_direction != 0 and self.direction == 0 and margin is not None
                        and self.last_margin is not None and self.last_sample_time is not None
                        and self.last_margin < 0.0 < margin and self.last_sample_time < sample_time):
                    # The accepted samples bracket the deadband edge. Start the
                    # continuous delay at its linearly interpolated crossing.
                    fraction: float = -self.last_margin / (margin - self.last_margin)
                    self.pickup_time = self.last_sample_time + fraction * (sample_time - self.last_sample_time)
                else:
                    pass
            else:
                pass
            self.direction = requested_direction
            due: bool
            self.pickup_time, due = advance_sustained_timer(
                active=requested_direction != 0, sample_time=sample_time, current_time=sample_time,
                delay=self.step_delay, pickup_time=self.pickup_time)
            if due:
                params[self.output_idx] = float(min(self.maximum_step, max(0, step + self.direction)))
                # The next whole step requires a new uninterrupted delay interval.
                self.pickup_time = sample_time
                self.last_step_time = sample_time
                self.paused_elapsed = 0.0
            else:
                pass
            self.last_sample_time = sample_time
            self.last_margin = margin
        else:
            pass

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Prevent an integration step from skipping the pending switch boundary.

        :param t_prev: Last accepted time.
        :param t_target: Proposed next time.
        :return: Due timer boundary, or None.
        """
        if self.pickup_time is not None:
            expiry: float = self.pickup_time + self.step_delay
            if t_prev < expiry <= t_target:
                return expiry
            else:
                return None
        else:
            return None

    def remap(self, var_mapping: VarRemap) -> 'DelayedStepControlLogic':
        """Clone the declaration while preserving the canonical held-output identity.

        :param var_mapping: Symbolic variable substitutions.
        :return: Independent, unbound controller declaration.
        """
        names: Dict[str, str] = _build_name_mapping(var_mapping)
        return DelayedStepControlLogic(
            output_var_name=names.get(self.output_var_name, self.output_var_name),
            direction_expr=self.direction_expr.subs(var_mapping),
            step_delay=self.step_delay, maximum_step=self.maximum_step, name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
            pickup_margin_expr=(self.pickup_margin_expr.subs(var_mapping)
                                if self.pickup_margin_expr is not None else None),
            pause_timer=self.pause_timer)


class SampledPiLimiterLogic(ProceduralLogicBase):
    """Update a sampled PI command with a bounded change at fixed intervals."""

    __slots__ = [
        'output_var_name', 'output_var_uid', 'error_expr', 'sample_period',
        'proportional_gain', 'integral_time', 'maximum_change', 'output_idx',
        'error_eval', 'sample_origin', 'sample_index', 'next_sample_time',
        'last_sample_time', 'previous_error', 'integral_value',
    ]
    logic_tpe = ProceduralLogicType.SampledPiLimiter

    def __init__(
            self,
            output_var_name: str,
            error_expr: Expr | Comparison,
            sample_period: float,
            proportional_gain: float,
            integral_time: float,
            maximum_change: float,
            name: str = '',
            output_var_uid: int | None = None,
    ) -> None:
        """Declare the source sampled PI and per-sample output-change limit.

        :param output_var_name: Runtime parameter holding the sampled PI output.
        :param error_expr: Error evaluated at each control sample.
        :param sample_period: Positive interval between controller updates.
        :param proportional_gain: Proportional PI gain.
        :param integral_time: Positive integral time constant.
        :param maximum_change: Maximum absolute command change per sample.
        :param name: Optional procedural declaration name.
        :param output_var_uid: Stable event-parameter UID, when available.
        :raises ValueError: A period/time is invalid or a gain/limit is nonfinite.
        """
        super().__init__(name=name)
        scalars: tuple[float, ...] = (
            sample_period, proportional_gain, integral_time, maximum_change,
        )
        if not all(math.isfinite(value) for value in scalars):
            raise ValueError('Sampled PI parameters must be finite')
        elif sample_period <= 0.0 or integral_time <= 0.0 or maximum_change < 0.0:
            raise ValueError('Sampled PI period and integral time must be positive; limit nonnegative')
        else:
            pass
        self.output_var_name: str = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.error_expr: Expr | Comparison = error_expr
        self.sample_period: float = sample_period
        self.proportional_gain: float = proportional_gain
        self.integral_time: float = integral_time
        self.maximum_change: float = maximum_change
        self.output_idx: int = -1
        self.error_eval: ProceduralNumericEvaluator | None = None
        self.sample_origin: float | None = None
        self.sample_index: int = 1
        self.next_sample_time: float | None = None
        self.last_sample_time: float | None = None
        self.previous_error: float = 0.0
        self.integral_value: float | None = None

    def bind(
            self,
            problem: ProceduralProblem,
            expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled,
    ) -> None:
        """Bind the sampled controller to its event output and compiled error.

        :param problem: Runtime problem owning the event parameter.
        :param expression_mode: Compiled or interpreted expression binding.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self.error_eval = self._build_numeric_evaluator(self.error_expr)
        self.sample_origin = None
        self.sample_index = 1
        self.next_sample_time = None
        self.last_sample_time = None
        self.previous_error = 0.0
        self.integral_value = None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Integrate held error and apply one bounded PI command update.

        The first accepted sample seeds the accumulator from the initialized
        output. Subsequent intervals integrate the previously held error, which
        is exact for the source sample-and-hold signal entering the integrator.

        :param t: Current accepted solver time.
        :param x: Accepted state vector.
        :param params: Mutable runtime parameter vector.
        :return: None.
        """
        sample_time: float = float(t)
        if self.error_eval is None:
            self.error_eval = self._build_numeric_evaluator(self.error_expr)
        else:
            pass
        if self.sample_origin is None:
            self.sample_origin = sample_time
            self.next_sample_time = sample_time + self.sample_period
        else:
            pass
        if self.last_sample_time is None:
            self.integral_value = float(params[self.output_idx])
            self.previous_error = self.error_eval(sample_time, x, params)
            self.last_sample_time = sample_time
        elif self.next_sample_time is not None and sample_time >= self.next_sample_time - 1.0e-12:
            elapsed: float = sample_time - self.last_sample_time
            integral: float = 0.0 if self.integral_value is None else self.integral_value
            integral += self.previous_error * elapsed / self.integral_time
            error: float = self.error_eval(sample_time, x, params)
            command: float = self.proportional_gain * error + integral
            previous_output: float = float(params[self.output_idx])
            change: float = float(np.clip(
                command - previous_output,
                -self.maximum_change,
                self.maximum_change,
            ))
            params[self.output_idx] = previous_output + change
            self.integral_value = integral
            self.previous_error = error
            self.last_sample_time = sample_time
            self.sample_index = int(math.floor(
                (sample_time - self.sample_origin) / self.sample_period + 1.0e-12,
            )) + 1
            self.next_sample_time = self.sample_origin + self.sample_index * self.sample_period
        else:
            pass

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Return a due controller sample boundary inside the proposed step.

        :param t_prev: Previous accepted time.
        :param t_target: Proposed next integration time.
        :return: Earliest due sample time, or ``None``.
        """
        if self.next_sample_time is None:
            self.sample_origin = float(t_prev)
            self.sample_index = 1
            self.next_sample_time = self.sample_origin + self.sample_period
        else:
            pass
        if t_prev < self.next_sample_time <= t_target:
            return self.next_sample_time
        else:
            return None

    def remap(self, var_mapping: VarRemap) -> 'SampledPiLimiterLogic':
        """Clone the declaration with its error and stable output remapped.

        :param var_mapping: Old-to-new symbolic variable relationships.
        :return: Remapped sampled PI logic.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return SampledPiLimiterLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            error_expr=_subs_expr_like(self.error_expr, var_mapping),
            sample_period=self.sample_period,
            proportional_gain=self.proportional_gain,
            integral_time=self.integral_time,
            maximum_change=self.maximum_change,
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class PssPTIST3SampledOutputLogic(ProceduralLogicBase):
    """Apply PTIST3 tap averaging and time-at-limit behavior at controller clicks."""

    __slots__ = [
        'output_var_name', 'output_var_uid', 'source_expr', 'sample_period',
        'average_count', 'average_threshold', 'limit_threshold', 'limit_count',
        'reset_count', 'sample_origin', 'sample_index', 'next_sample_time',
        'last_sample_time',
        'output_idx', 'source_eval', 'average_buffer', 'average_cursor',
        'average_size', 'average_total', 'limit_counter', 'limit_active', 'limit_ramp_count',
        'limit_origin',
    ]
    logic_tpe = ProceduralLogicType.PssPTIST3SampledOutput

    def __init__(
            self,
            output_var_name: str,
            source_expr: Expr | Comparison,
            sample_period: float | None,
            average_count: int,
            average_threshold: float,
            limit_threshold: float,
            limit_count: int,
            reset_count: int,
            name: str = '',
            output_var_uid: int | None = None,
    ) -> None:
        """Create one stateful PTIST3 sampled-output stage.

        :param output_var_name: Persisted runtime output name.
        :param source_expr: Continuous filtered output entering Figure 151 blocks.
        :param sample_period: Controller click interval, or None for accepted-step updates.
        :param average_count: Number of control outputs in the running average.
        :param average_threshold: Magnitude above which averaging is bypassed and cleared.
        :param limit_threshold: Magnitude that starts the consecutive-count limit function.
        :param limit_count: Consecutive over-limit clicks before ramp activation.
        :param reset_count: Clicks over which the output ramps to neutral.
        :param name: Optional procedural entry name.
        :param output_var_uid: Stable output variable identifier when available.
        """
        super().__init__(name=name)
        if average_count < 1 or average_count > 16:
            raise ValueError('PTIST3 NAV must be between one and sixteen')
        elif limit_count < 0 or reset_count < 0:
            raise ValueError('PTIST3 NCL and NCR must be nonnegative')
        elif not math.isfinite(average_threshold) or not math.isfinite(limit_threshold):
            raise ValueError('PTIST3 thresholds must be finite')
        elif average_threshold < 0.0 or limit_threshold < 0.0:
            raise ValueError('PTIST3 thresholds must be nonnegative')
        else:
            pass
        self.output_var_name: str = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.source_expr: Expr | Comparison = source_expr
        self.sample_period: float | None = sample_period
        self.average_count: int = average_count
        self.average_threshold: float = average_threshold
        self.limit_threshold: float = limit_threshold
        self.limit_count: int = limit_count
        self.reset_count: int = reset_count
        self.sample_origin: float | None = None
        self.sample_index: int = 1
        self.next_sample_time: float | None = None
        self.last_sample_time: float | None = None
        self.output_idx: int = -1
        self.source_eval: Callable[..., float] | None = None
        self.average_buffer: list[float] = [0.0] * average_count
        self.average_cursor: int = 0
        self.average_size: int = 0
        self.average_total: float = 0.0
        self.limit_counter: int = 0
        self.limit_active: bool = False
        self.limit_ramp_count: int = 0
        self.limit_origin: float = 0.0

    def bind(
            self,
            problem: ProceduralProblem,
            expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled,
    ) -> None:
        """Bind output and expression references to the selected RMS problem.

        :param problem: Runtime problem owning the compiled template.
        :param expression_mode: Compiled or interpreted expression evaluation.
        :return: None.
        """
        super().bind(problem, expression_mode)
        if self.sample_period is not None and (
                not math.isfinite(self.sample_period) or self.sample_period <= 0.0
        ):
            raise ValueError('PTIST3 sample interval must be finite and positive')
        else:
            pass
        output_var: Var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self.source_eval = self._build_numeric_evaluator(self.source_expr)
        self.sample_origin = None
        self.sample_index = 1
        self.next_sample_time = None
        self.last_sample_time = None
        self.average_buffer = [0.0] * self.average_count
        self.average_cursor = 0
        self.average_size = 0
        self.average_total = 0.0
        self.limit_counter = 0
        self.limit_active = False
        self.limit_ramp_count = 0
        self.limit_origin = 0.0

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Update averaging and time-at-limit state on each controller click.

        :param t: Current accepted solver time.
        :param x: Accepted state vector.
        :param params: Mutable runtime parameter values.
        :return: None.
        """
        sample_clock: float = float(t)
        should_sample: bool = self.sample_period is None or self.next_sample_time is None
        if self.sample_period is not None and self.next_sample_time is not None:
            should_sample = sample_clock >= self.next_sample_time - 1.0e-12
        else:
            pass
        is_new_click: bool = (
            self.last_sample_time is None
            or sample_clock > self.last_sample_time + 1.0e-12
        )
        if should_sample and is_new_click:
            self._sample_time = sample_clock
            if self.source_eval is None:
                self.source_eval = self._build_numeric_evaluator(self.source_expr)
            else:
                pass
            source_value: float = self.source_eval(sample_clock, x, params)
            if abs(source_value) > self.average_threshold:
                for buffer_index in range(self.average_count):
                    self.average_buffer[buffer_index] = 0.0
                self.average_cursor = 0
                self.average_size = 0
                self.average_total = 0.0
                averaged_value: float = source_value
            else:
                if self.average_size == self.average_count:
                    self.average_total -= self.average_buffer[self.average_cursor]
                else:
                    self.average_size += 1
                self.average_buffer[self.average_cursor] = source_value
                self.average_total += source_value
                self.average_cursor = (self.average_cursor + 1) % self.average_count
                averaged_value = self.average_total / self.average_size
            if abs(averaged_value) > self.limit_threshold and self.limit_count > 0 and self.reset_count > 0:
                self.limit_counter += 1
                if self.limit_active:
                    pass
                elif self.limit_counter >= self.limit_count:
                    self.limit_active = True
                    self.limit_ramp_count = 0
                    self.limit_origin = averaged_value
                else:
                    pass
            else:
                self.limit_counter = 0
                self.limit_active = False
                self.limit_ramp_count = 0
                self.limit_origin = averaged_value
            if self.limit_active:
                self.limit_ramp_count = min(self.limit_ramp_count + 1, self.reset_count)
                limited_value: float = self.limit_origin * (
                    1.0 - self.limit_ramp_count / self.reset_count
                )
            else:
                limited_value = averaged_value
            params[self.output_idx] = limited_value
            self.last_sample_time = sample_clock
            if self.sample_period is not None:
                if self.next_sample_time is None:
                    self.sample_origin = sample_clock
                    self.sample_index = 1
                else:
                    self.sample_index = int(round(
                        (self.next_sample_time - self.sample_origin) / self.sample_period
                    )) + 1
                self.next_sample_time = self.sample_origin + self.sample_index * self.sample_period
            else:
                pass
        else:
            pass

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Schedule the next controller click at its exact sample boundary.

        :param t_prev: Previous accepted integration time.
        :param t_target: Requested integration target time.
        :return: Due controller click time, if inside this interval.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        if self.sample_period is None:
            return None
        elif self.next_sample_time is None:
            self.sample_origin = float(t_prev)
            self.next_sample_time = self.sample_origin + self.sample_index * self.sample_period
            if t_prev < self.next_sample_time <= t_target:
                return self.next_sample_time
            else:
                return None
        elif t_prev < self.next_sample_time <= t_target:
            return self.next_sample_time
        else:
            return None

    def remap(self, var_mapping: VarRemap) -> 'PssPTIST3SampledOutputLogic':
        """Clone the sampled controller entry under a symbolic variable mapping.

        :param var_mapping: Old-to-new symbolic variable relationships.
        :return: Recreated PTIST3 procedural entry.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return PssPTIST3SampledOutputLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            sample_period=self.sample_period,
            average_count=self.average_count,
            average_threshold=self.average_threshold,
            limit_threshold=self.limit_threshold,
            limit_count=self.limit_count,
            reset_count=self.reset_count,
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )

class HardSaturationLogic(ProceduralLogicBase):
    """
    Sample one input and apply hard saturation to a runtime mode variable.
    """

    __slots__ = ["output_var_name", "output_var_uid", "u_expr", "u_min_expr", "u_max_expr", "output_idx",
                 "_u_eval", "_u_min_eval", "_u_max_eval"]
    logic_tpe = ProceduralLogicType.HardSaturation

    def __init__(
        self,
        output_var_name: str,
        u_expr: Expr | Comparison,
        u_min_expr: Expr | Comparison,
        u_max_expr: Expr | Comparison,
        name: str = "",
        output_var_uid: int | None = None,
    ) -> None:
        """
        Declare one hard-saturated runtime output.

        :param output_var_name: Runtime mode variable receiving the saturated value.
        :param u_expr: Input expression.
        :param u_min_expr: Lower limit expression.
        :param u_max_expr: Upper limit expression.
        :param name: Optional logic name.
        :param output_var_uid: Canonical UID of the output variable, or ``None`` to resolve it by name.
        :return: None.
        """
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.u_expr = u_expr
        self.u_min_expr = u_min_expr
        self.u_max_expr = u_max_expr
        self.output_idx = -1
        self._u_eval: ProceduralNumericEvaluator | None = None
        self._u_min_eval: ProceduralNumericEvaluator | None = None
        self._u_max_eval: ProceduralNumericEvaluator | None = None

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Bind the saturation output and numeric evaluators to a problem.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Runtime problem that owns variables and parameter indices.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._u_eval = self._build_numeric_evaluator(self.u_expr)
        self._u_min_eval = self._build_numeric_evaluator(self.u_min_expr)
        self._u_max_eval = self._build_numeric_evaluator(self.u_max_expr)

    def update(self, t: float, x: Vec, params: Vec) -> None:
        if self._u_eval is None:
            self._u_eval = self._build_numeric_evaluator(self.u_expr)
        if self._u_min_eval is None:
            self._u_min_eval = self._build_numeric_evaluator(self.u_min_expr)
        if self._u_max_eval is None:
            self._u_max_eval = self._build_numeric_evaluator(self.u_max_expr)

        assert self._u_eval is not None
        assert self._u_min_eval is not None
        assert self._u_max_eval is not None

        u_val: float = float(self._u_eval(t, x, params))
        u_min_val: float = float(self._u_min_eval(t, x, params))
        u_max_val: float = float(self._u_max_eval(t, x, params))
        if u_min_val <= u_max_val:
            params[self.output_idx] = min(max(u_val, u_min_val), u_max_val)
        else:
            params[self.output_idx] = min(max(u_val, u_max_val), u_min_val)

    def remap(self, var_mapping: VarRemap) -> "HardSaturationLogic":
        name_mapping = _build_name_mapping(var_mapping)
        return HardSaturationLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            u_expr=_subs_expr_like(self.u_expr, var_mapping),
            u_min_expr=_subs_expr_like(self.u_min_expr, var_mapping),
            u_max_expr=_subs_expr_like(self.u_max_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class TimeDelayLogic(ProceduralLogicBase):
    """Expose either a history-delayed signal or sustained-on-delay flag."""

    __slots__ = [
        "output_var_name", "source_expr", "delay_expr", "output_idx", "history",
        "continuous", "pickup_time", "timer_delay", "output_var_uid"
    ]
    logic_tpe = ProceduralLogicType.TimeDelay

    def __init__(
        self,
        output_var_name: str,
        source_expr: Expr | Comparison | float | int | bool,
        delay_expr: Expr | Comparison | float | int | bool,
        name: str = "",
        output_var_uid: int | None = None,
        continuous: bool = False,
    ) -> None:
        """Declare one history delay or continuous-source timer.

        :param output_var_name: Mutable runtime parameter receiving the output.
        :param source_expr: Signal stored in history or held high to time.
        :param delay_expr: Delay interval in seconds.
        :param name: Optional human-readable logic name.
        :param output_var_uid: Canonical UID of the output variable, or ``None`` to resolve it by name.
        :param continuous: Cancel timing immediately when the source falls.
        """
        super().__init__(name=name)

        self.output_var_name = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.source_expr = source_expr
        self.delay_expr = delay_expr
        self.output_idx = -1
        self.history: List[Tuple[float, float]] = list()
        self.continuous: bool = continuous
        self.pickup_time: Optional[float] = None
        self.timer_delay: float = 0.0

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Bind the delayed output and reset its sample history.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Runtime problem that owns variables and parameter indices.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.source_expr)
        self._prepare_numeric_expression(self.delay_expr)
        self.history = list()
        self.pickup_time = None
        self.timer_delay = 0.0

    def get_next_forced_event_time(
            self,
            t_prev: float,
            t_target: float,
    ) -> Optional[float]:
        """Schedule expiry when continuous-source timing is enabled.

        :param t_prev: Previous accepted time.
        :param t_target: Requested next time.
        :return: Timer expiry when it falls within the requested step.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        if self.continuous and self.pickup_time is not None:
            expiry_time: float = self.pickup_time + self.timer_delay
            if t_prev < expiry_time <= t_target:
                return expiry_time
            else:
                return None
        else:
            return None

    def get_condition_exprs(self) -> List[Expr | Comparison]:
        """
        Return the delayed signal, whose comparisons start and cancel the timer.

        :return: Delayed signal.
        """
        if isinstance(self.source_expr, (Expr, Comparison)):
            return [self.source_expr]
        else:
            return list()

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Advance either a history delay or a cancellable sustained timer.

        :param t: Current accepted solver time.
        :param x: Current accepted state vector.
        :param params: Runtime parameter vector.
        :return: None.
        """
        sample_time = self._get_sample_time(t)
        source_value = self.evaluate_numeric_expression(self.source_expr, t, x, params)
        delay_value = max(
            0.0,
            self.evaluate_numeric_expression(self.delay_expr, t, x, params),
        )
        self.timer_delay = delay_value

        if self.continuous:
            ready: bool
            self.pickup_time, ready = advance_sustained_timer(
                active=source_value > 0.0, sample_time=sample_time, current_time=t,
                delay=delay_value, pickup_time=self.pickup_time)
            params[self.output_idx] = 1.0 if ready else 0.0
            return
        else:
            pass

        _append_history_sample(self.history, sample_time, source_value)

        if delay_value <= 0.0:
            params[self.output_idx] = source_value
            return

        target_time = sample_time - delay_value
        params[self.output_idx] = _history_sample_at_or_before(self.history, target_time)
        _prune_history_keep_last_before(self.history, target_time)

    def remap(self, var_mapping: VarRemap) -> "TimeDelayLogic":
        name_mapping = _build_name_mapping(var_mapping)
        return TimeDelayLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            delay_expr=_subs_expr_like(self.delay_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(var_uid=self.output_var_uid, var_mapping=var_mapping),
            continuous=self.continuous,
        )


class MovingAverageLogic(ProceduralLogicBase):
    """
    Buffer-based moving average with optional delay before the averaging window.
    """

    __slots__ = ["output_var_name", "output_var_uid", "source_expr", "delay_expr", "window_expr", "output_idx", "history"]
    logic_tpe = ProceduralLogicType.MovingAverage

    def __init__(
        self,
        output_var_name: str,
        source_expr: Expr | Comparison | float | int | bool,
        delay_expr: Expr | Comparison | float | int | bool,
        window_expr: Expr | Comparison | float | int | bool,
        name: str = "",
        output_var_uid: int | None = None,
    ) -> None:
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid = output_var_uid
        self.source_expr = source_expr
        self.delay_expr = delay_expr
        self.window_expr = window_expr
        self.output_idx = -1
        self.history: List[Tuple[float, float]] = list()

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Bind the moving-average output and reset its sample history.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Runtime problem that owns variables and parameter indices.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.source_expr)
        self._prepare_numeric_expression(self.delay_expr)
        self._prepare_numeric_expression(self.window_expr)
        self.history = list()

    def update(self, t: float, x: Vec, params: Vec) -> None:
        sample_time = self._get_sample_time(t)
        source_value = self.evaluate_numeric_expression(self.source_expr, t, x, params)
        delay_value = max(
            0.0,
            self.evaluate_numeric_expression(self.delay_expr, t, x, params),
        )
        window_value = max(
            0.0,
            self.evaluate_numeric_expression(self.window_expr, t, x, params),
        )

        _append_history_sample(self.history, sample_time, source_value)

        target_end = sample_time - delay_value
        if window_value <= 0.0:
            params[self.output_idx] = _history_sample_at_or_before(self.history, target_end)
            _prune_history_keep_last_before(self.history, target_end)
            return

        target_start = target_end - window_value
        values_in_window: List[float] = [value for ts, value in self.history if target_start <= ts <= target_end]
        if len(values_in_window) == 0:
            params[self.output_idx] = _history_sample_at_or_before(self.history, target_end)
        else:
            params[self.output_idx] = float(sum(values_in_window) / len(values_in_window))
        _prune_history_keep_last_before(self.history, target_start)

    def remap(self, var_mapping: VarRemap) -> "MovingAverageLogic":
        name_mapping = _build_name_mapping(var_mapping)
        return MovingAverageLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            delay_expr=_subs_expr_like(self.delay_expr, var_mapping),
            window_expr=_subs_expr_like(self.window_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class GradientLimiterLogic(ProceduralLogicBase):
    """
    Clamp the rate of change of one procedural value between lower and upper slopes.
    """

    __slots__ = ["output_var_name", "output_var_uid", "source_expr", "lower_rate_expr", "upper_rate_expr", "output_idx", "last_time", "held_value", "initialized"]
    logic_tpe = ProceduralLogicType.GradientLimiter

    def __init__(
        self,
        output_var_name: str,
        source_expr: Expr | Comparison | float | int | bool,
        lower_rate_expr: Expr | Comparison | float | int | bool,
        upper_rate_expr: Expr | Comparison | float | int | bool,
        name: str = "",
        output_var_uid: int | None = None,
    ) -> None:
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid = output_var_uid
        self.source_expr = source_expr
        self.lower_rate_expr = lower_rate_expr
        self.upper_rate_expr = upper_rate_expr
        self.output_idx = -1
        self.last_time: Optional[float] = None
        self.held_value = 0.0
        self.initialized = False

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Bind the gradient-limited output and reset its runtime state.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Runtime problem that owns variables and parameter indices.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.source_expr)
        self._prepare_numeric_expression(self.lower_rate_expr)
        self._prepare_numeric_expression(self.upper_rate_expr)
        self.last_time = None
        self.held_value = 0.0
        self.initialized = False

    def update(self, t: float, x: Vec, params: Vec) -> None:
        sample_time = self._get_sample_time(t)
        source_value = self.evaluate_numeric_expression(self.source_expr, t, x, params)
        lower_rate = self.evaluate_numeric_expression(self.lower_rate_expr, t, x, params)
        upper_rate = self.evaluate_numeric_expression(self.upper_rate_expr, t, x, params)

        if not self.initialized or self.last_time is None:
            self.held_value = source_value
            self.last_time = sample_time
            self.initialized = True
            params[self.output_idx] = self.held_value
            return

        dt = max(0.0, sample_time - self.last_time)
        lower_bound = self.held_value + lower_rate * dt
        upper_bound = self.held_value + upper_rate * dt
        if lower_bound > upper_bound:
            lower_bound, upper_bound = upper_bound, lower_bound

        self.held_value = min(max(source_value, lower_bound), upper_bound)
        self.last_time = sample_time
        params[self.output_idx] = self.held_value

    def remap(self, var_mapping: VarRemap) -> "GradientLimiterLogic":
        name_mapping = _build_name_mapping(var_mapping)
        return GradientLimiterLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            lower_rate_expr=_subs_expr_like(self.lower_rate_expr, var_mapping),
            upper_rate_expr=_subs_expr_like(self.upper_rate_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class WrappedDerivativeLogic(ProceduralLogicBase):
    """Differentiate a periodic angle while removing its 2π discontinuity."""

    __slots__ = [
        'output_var_name', 'source_expr', 'maximum_rate_expr', 'output_idx',
        'last_angle', 'last_time', 'held_rate',
    ]
    logic_tpe = ProceduralLogicType.WrappedDerivative

    def __init__(
            self,
            output_var_name: str,
            source_expr: Expr | Comparison | float | int | bool,
            maximum_rate_expr: Expr | Comparison | float | int | bool | None,
            name: str = '',
    ) -> None:
        """Create an accepted-sample angular-rate estimator.

        :param output_var_name: Runtime parameter receiving the angle rate.
        :param source_expr: Periodic source angle in radians.
        :param maximum_rate_expr: Optional nonnegative symmetric output-rate bound.
        :param name: Optional procedural entry name.
        """
        super().__init__(name=name)
        self.output_var_name: str = output_var_name
        self.source_expr: Expr | Comparison | float | int | bool = source_expr
        self.maximum_rate_expr: Expr | Comparison | float | int | bool | None = maximum_rate_expr
        self.output_idx: int = -1
        self.last_angle: float | None = None
        self.last_time: float | None = None
        self.held_rate: float = 0.0

    def bind(
            self,
            problem: ProceduralProblem,
            expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled,
    ) -> None:
        """Bind output storage and clear the prior accepted sample.

        :param problem: Runtime problem that owns the parameter slot.
        :param expression_mode: Compiled or interpreted expression binding.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(None, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.source_expr)
        if self.maximum_rate_expr is not None:
            self._prepare_numeric_expression(self.maximum_rate_expr)
        else:
            pass
        self.last_angle = None
        self.last_time = None
        self.held_rate = 0.0

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Write the wrapped finite-difference rate at an accepted solver step.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None.
        """
        sample_time: float = self._get_sample_time(t)
        angle: float = self.evaluate_numeric_expression(self.source_expr, t, x, params)
        maximum_rate: float | None
        if self.maximum_rate_expr is None:
            maximum_rate = None
        else:
            maximum_rate = abs(self.evaluate_numeric_expression(
                self.maximum_rate_expr, t, x, params,
            ))
        if self.last_angle is None or self.last_time is None:
            self.last_angle = angle
            self.last_time = sample_time
            self.held_rate = 0.0
        else:
            elapsed_time: float = sample_time - self.last_time
            if elapsed_time > 0.0:
                angle_delta: float = angle - self.last_angle
                if angle_delta > math.pi:
                    angle_delta -= 2.0 * math.pi
                elif angle_delta < -math.pi:
                    angle_delta += 2.0 * math.pi
                else:
                    pass
                requested_rate: float = angle_delta / elapsed_time
                if maximum_rate is None:
                    self.held_rate = requested_rate
                else:
                    self.held_rate = min(max(requested_rate, -maximum_rate), maximum_rate)
                self.last_angle = angle
                self.last_time = sample_time
            else:
                pass
        params[self.output_idx] = self.held_rate

    def remap(self, var_mapping: VarRemap) -> 'WrappedDerivativeLogic':
        """Clone the estimator under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped angular-rate estimator.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return WrappedDerivativeLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            source_expr=_subs_expr_like(self.source_expr, var_mapping),
            maximum_rate_expr=(
                None if self.maximum_rate_expr is None
                else _subs_expr_like(self.maximum_rate_expr, var_mapping)
            ),
            name=self.name,
        )


class FlipFlopLogic(ProceduralLogicBase):
    """
    Store a binary set/reset latch in a runtime mode variable.
    """

    __slots__ = ["output_var_name", "output_var_uid", "set_expr", "reset_expr", "output_idx", "state", "initialized"]
    logic_tpe = ProceduralLogicType.FlipFlop

    def __init__(
        self,
        output_var_name: str,
        set_expr: Expr | Comparison,
        reset_expr: Expr | Comparison,
        name: str = "",
        output_var_uid: int | None = None,
    ) -> None:
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid = output_var_uid
        self.set_expr = set_expr
        self.reset_expr = reset_expr
        self.output_idx = -1
        self.state = 0.0
        self.initialized = False

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the runtime output slot for the latch state.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        output_var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.set_expr)
        self._prepare_numeric_expression(self.reset_expr)
        self.state = 0.0
        self.initialized = False

    def get_condition_exprs(self) -> List[Expr | Comparison]:
        """
        Return the set and reset inputs of the latch.

        :return: Set and reset conditions.
        """
        return [self.set_expr, self.reset_expr]

    def can_change_output(self, t: float, x: Vec, params: Vec) -> bool:
        """
        Tell whether the latch would move if refreshed at this point.

        A latch only moves on a pure SET while low or a pure RESET while high, so
        a SET input falling back while the latch is already high changes nothing.

        :param t: Time of the point.
        :param x: Solution at the point.
        :param params: Runtime parameter vector.
        :return: True when the refresh rules of ``update`` would change the state.
        """
        set_on: bool = self._eval_bool(self.set_expr, t, x, params)
        reset_on: bool = self._eval_bool(self.reset_expr, t, x, params)
        if not self.initialized:
            return True
        elif set_on and not reset_on:
            return self.state != 1.0
        elif (not set_on) and reset_on:
            return self.state != 0.0
        else:
            return False

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Apply set/reset semantics and write the resulting latch state.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        # First evaluate the two boolean inputs at the accepted sample state.
        set_on = self._eval_bool(self.set_expr, t, x, params)
        reset_on = self._eval_bool(self.reset_expr, t, x, params)

        if not self.initialized:
            # The initial state follows the SET input, but conflicting SET/RESET is invalid.
            if set_on and reset_on:
                raise ValueError(f"flipflop '{self.name or self.output_var_name}' cannot initialize with set=1 and reset=1")
            self.state = 1.0 if set_on else 0.0
            self.initialized = True
        elif set_on and not reset_on:
            # A pure SET edge drives the latched state high.
            self.state = 1.0
        elif (not set_on) and reset_on:
            # A pure RESET edge drives the latched state low.
            self.state = 0.0

        # The runtime parameter vector always exposes the latest latch state.
        params[self.output_idx] = self.state

    def remap(self, var_mapping: VarRemap) -> "FlipFlopLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped flip-flop logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return FlipFlopLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            set_expr=_subs_expr_like(self.set_expr, var_mapping),
            reset_expr=_subs_expr_like(self.reset_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class AnalogFlipFlopLogic(ProceduralLogicBase):
    """
    Store an analog value when a set/reset latch enters the high state.
    """

    __slots__ = [
        "output_var_name",
        "output_var_uid",
        "input_expr",
        "set_expr",
        "reset_expr",
        "output_idx",
        "state",
        "initialized",
        "held_value",
    ]
    logic_tpe = ProceduralLogicType.AnalogFlipFlop

    def __init__(
        self,
        output_var_name: str,
        input_expr: Expr | Comparison,
        set_expr: Expr | Comparison,
        reset_expr: Expr | Comparison,
        name: str = "",
        output_var_uid: int | None = None,
    ) -> None:
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid = output_var_uid
        self.input_expr = input_expr
        self.set_expr = set_expr
        self.reset_expr = reset_expr
        self.output_idx = -1
        self.state = 0.0
        self.initialized = False
        self.held_value = 0.0

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the runtime output slot and reset the analog latch state.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        output_var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.input_expr)
        self._prepare_numeric_expression(self.set_expr)
        self._prepare_numeric_expression(self.reset_expr)
        self.state = 0.0
        self.initialized = False
        self.held_value = 0.0

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Apply analog set/reset semantics and update the held value.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        # Evaluate the analog input and the set/reset conditions first.
        input_value = self.evaluate_numeric_expression(self.input_expr, t, x, params)
        set_on = self._eval_bool(self.set_expr, t, x, params)
        reset_on = self._eval_bool(self.reset_expr, t, x, params)

        if not self.initialized:
            # Initialization captures the current analog value only if the latch starts set.
            if set_on and reset_on:
                raise ValueError(f"aflipflop '{self.name or self.output_var_name}' cannot initialize with set=1 and reset=1")
            self.state = 1.0 if set_on else 0.0
            self.held_value = input_value
            self.initialized = True
        elif set_on and not reset_on and self.state < 0.5:
            # The analog value is captured only on the transition from 0 -> 1.
            self.state = 1.0
            self.held_value = input_value
        elif (not set_on) and reset_on and self.state > 0.5:
            # Reset releases the latch and the output follows the live input again.
            self.state = 0.0

        # Expose the held value when latched high, otherwise expose the live input.
        params[self.output_idx] = self.held_value if self.state > 0.5 else input_value

    def remap(self, var_mapping: VarRemap) -> "AnalogFlipFlopLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped analog flip-flop logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return AnalogFlipFlopLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            input_expr=_subs_expr_like(self.input_expr, var_mapping),
            set_expr=_subs_expr_like(self.set_expr, var_mapping),
            reset_expr=_subs_expr_like(self.reset_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(self.output_var_uid, var_mapping),
        )


class PickupDropoffLogic(ProceduralLogicBase):
    """
    Implement a delayed pickup/dropoff relay with retained binary state.
    """

    __slots__ = [
        "output_var_name",
        "output_var_uid",
        "bool_expr",
        "pickup_delay_expr",
        "drop_delay_expr",
        "output_idx",
        "state",
        "initialized",
        "pickup_started_at",
        "drop_started_at",
        "pending_pickup_time",
        "pending_drop_time",
    ]
    logic_tpe = ProceduralLogicType.PickupDropoff

    def __init__(
        self,
        output_var_name: str,
        bool_expr: Expr | Comparison,
        pickup_delay_expr: Expr | Comparison,
        drop_delay_expr: Expr | Comparison,
        name: str = "",
        output_var_uid: int | None = None,
    ) -> None:
        """Create one delayed pickup/dropoff relay state machine.

        :param output_var_name: Persisted output name for legacy lookup.
        :param bool_expr: Boolean pickup/dropoff driving expression.
        :param pickup_delay_expr: Delay before the output changes to one.
        :param drop_delay_expr: Delay before the output returns to zero.
        :param name: Optional user-facing logic name.
        :param output_var_uid: Exact canonical output UID when available.
        :return: None.
        """
        super().__init__(name=name)
        self.output_var_name = output_var_name
        self.output_var_uid: int | None = output_var_uid
        self.bool_expr = bool_expr
        self.pickup_delay_expr = pickup_delay_expr
        self.drop_delay_expr = drop_delay_expr
        self.output_idx = -1
        self.state = 0.0
        self.initialized = False
        self.pickup_started_at: Optional[float] = None
        self.drop_started_at: Optional[float] = None
        self.pending_pickup_time: Optional[float] = None
        self.pending_drop_time: Optional[float] = None

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the runtime output slot and clear the relay timers.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        output_var: Var = self._find_bound_var(self.output_var_uid, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output_var.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.bool_expr)
        self._prepare_numeric_expression(self.pickup_delay_expr)
        self._prepare_numeric_expression(self.drop_delay_expr)
        self.state = 0.0
        self.initialized = False
        self.pickup_started_at = None
        self.drop_started_at = None
        self.pending_pickup_time = None
        self.pending_drop_time = None

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Return the next exact pickup or dropoff event inside one step.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: First pending relay event in the interval, if any.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        candidates: List[float] = list()
        if self.pending_pickup_time is not None and t_prev < self.pending_pickup_time <= t_target:
            candidates.append(float(self.pending_pickup_time))
        if self.pending_drop_time is not None and t_prev < self.pending_drop_time <= t_target:
            candidates.append(float(self.pending_drop_time))
        if len(candidates) == 0:
            return None
        else:
            return min(candidates)

    def _eval_delay(self, expr: Expr | Comparison, t: float, x: Vec, params: Vec) -> float:
        """
        Evaluate one relay delay expression and clamp it to a non-negative value.

        :param expr: Delay expression.
        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: Non-negative evaluated delay.
        """
        return max(0.0, self.evaluate_numeric_expression(expr, t, x, params))

    def get_condition_exprs(self) -> List[Expr | Comparison]:
        """
        Return the driving condition of the relay.

        :return: Pickup/dropoff condition.
        """
        return [self.bool_expr]

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Advance the relay timers and binary state.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        tol = 1.0e-15
        sample_time = self._get_sample_time(t)
        bool_on = self._eval_bool(self.bool_expr, t, x, params)

        if not self.initialized:
            # Retain the declared startup output before advancing its timers.
            # In particular inc(output)=1 must survive a positive pickup delay.
            self.state = 1.0 if float(params[self.output_idx]) > 0.5 else 0.0
            self.initialized = True
            if bool_on:
                pickup_delay = self._eval_delay(self.pickup_delay_expr, t, x, params)
                if pickup_delay <= tol:
                    self.state = 1.0
                else:
                    self.pickup_started_at = sample_time
                    self.pending_pickup_time = sample_time + pickup_delay

        if self.state < 0.5:
            # While the relay is low, only the pickup path can arm a pending event.
            self.drop_started_at = None
            self.pending_drop_time = None

            if bool_on:
                if self.pickup_started_at is None:
                    self.pickup_started_at = sample_time
                self.pending_pickup_time = self.pickup_started_at + self._eval_delay(self.pickup_delay_expr, t, x, params)
            else:
                self.pickup_started_at = None
                self.pending_pickup_time = None

            if self.pending_pickup_time is not None and t >= (self.pending_pickup_time - tol):
                self.state = 1.0
                self.pickup_started_at = None
                self.pending_pickup_time = None

        else:
            # While the relay is high, only the dropoff path can arm a pending event.
            self.pickup_started_at = None
            self.pending_pickup_time = None

            if not bool_on:
                if self.drop_started_at is None:
                    self.drop_started_at = sample_time
                self.pending_drop_time = self.drop_started_at + self._eval_delay(self.drop_delay_expr, t, x, params)
            else:
                self.drop_started_at = None
                self.pending_drop_time = None

            if self.pending_drop_time is not None and t >= (self.pending_drop_time - tol):
                self.state = 0.0
                self.drop_started_at = None
                self.pending_drop_time = None

        params[self.output_idx] = self.state

    def remap(self, var_mapping: VarRemap) -> "PickupDropoffLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped pickup/dropoff logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return PickupDropoffLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            bool_expr=_subs_expr_like(self.bool_expr, var_mapping),
            pickup_delay_expr=_subs_expr_like(self.pickup_delay_expr, var_mapping),
            drop_delay_expr=_subs_expr_like(self.drop_delay_expr, var_mapping),
            name=self.name,
            output_var_uid=_remap_var_uid(
                var_uid=self.output_var_uid,
                var_mapping=var_mapping,
            ),
        )


class TimedPulseLogic(ProceduralLogicBase):
    """Raise one retained mode on a qualifying edge for a sampled duration."""

    __slots__ = ("output_var_name", "trigger_expr", "duration_expr", "output_idx",
                 "state", "initialized", "trigger_was_high", "pending_end_time")
    logic_tpe = ProceduralLogicType.TimedPulse

    def __init__(self, output_var_name: str, trigger_expr: Expr | Comparison,
                 duration_expr: Expr | Comparison, name: str = "") -> None:
        """Declare an edge-triggered pulse with duration sampled only at pickup.

        :param output_var_name: Retained runtime mode written by the pulse.
        :param trigger_expr: Boolean qualification; a rising edge starts a pulse.
        :param duration_expr: Nonnegative pulse duration sampled at that edge.
        :param name: Human-readable procedural entry name.
        :return: None.
        """
        super().__init__(name=name)
        self.output_var_name: str = output_var_name
        self.trigger_expr: Expr | Comparison = trigger_expr
        self.duration_expr: Expr | Comparison = duration_expr
        self.output_idx: int = -1
        self.state: float = 0.0
        self.initialized: bool = False
        self.trigger_was_high: bool = False
        self.pending_end_time: float | None = None

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """Resolve the mode and reset retained edge and timer state.

        :param problem: Runtime problem that owns the mode variable.
        :param expression_mode: Compiled or interpreted expression evaluation.
        :return: None.
        """
        super().bind(problem, expression_mode)
        output: Var = self._find_bound_var(None, self.output_var_name)
        self.output_idx = int(problem.uid2idx_event_params[output.uid])
        self._register_output_parameter_index(self.output_idx)
        self._prepare_numeric_expression(self.trigger_expr)
        self._prepare_numeric_expression(self.duration_expr)
        self.state = 0.0
        self.initialized = False
        self.trigger_was_high = False
        self.pending_end_time = None

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Place the pulse end exactly on a solver boundary.

        :param t_prev: Previous accepted solver time.
        :param t_target: Requested next solver time.
        :return: Pending pulse end inside the interval, if any.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        if self.pending_end_time is not None and t_prev < self.pending_end_time <= t_target:
            return self.pending_end_time
        else:
            return None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Start once on a rising edge and clear after the sampled duration.

        :param t: Current accepted solver time.
        :param x: Current accepted state vector.
        :param params: Mutable runtime parameter vector.
        :return: None.
        :raises ValueError: Nonfinite duration at a qualifying edge.
        """
        trigger_high: bool = self._eval_bool(self.trigger_expr, t, x, params)
        if self.pending_end_time is not None and t >= self.pending_end_time - 1.0e-15:
            self.state = 0.0
            self.pending_end_time = None
        else:
            pass
        if not self.initialized:
            # A pre-existing startup dip is an operating-point condition, not an event.
            self.initialized = True
        elif trigger_high and not self.trigger_was_high and self.pending_end_time is None:
            sampled_duration: float = self.evaluate_numeric_expression(self.duration_expr, t, x, params)
            if not math.isfinite(sampled_duration):
                raise ValueError('Timed pulse duration must be finite')
            else:
                sampled_duration = max(0.0, sampled_duration)
                if sampled_duration > 0.0:
                    self.state = 1.0
                    self.pending_end_time = float(t) + sampled_duration
                else:
                    self.state = 0.0
        else:
            pass
        self.trigger_was_high = trigger_high
        params[self.output_idx] = self.state

    def remap(self, var_mapping: VarRemap) -> "TimedPulseLogic":
        """Clone the declaration with updated model variable identities.

        :param var_mapping: Symbolic variable substitutions.
        :return: Independent timed-pulse declaration.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return TimedPulseLogic(
            output_var_name=name_mapping.get(self.output_var_name, self.output_var_name),
            trigger_expr=_subs_expr_like(self.trigger_expr, var_mapping),
            duration_expr=_subs_expr_like(self.duration_expr, var_mapping),
            name=self.name,
        )

class ResetOnRisingEdgeLogic(ProceduralLogicBase):
    """
    Apply one value reset on the rising edge of a procedural condition.
    """

    __slots__ = [
        "target_var_name",
        "reset_expr",
        "value_expr",
        "target_state_idx",
        "target_param_idx",
        "initialized",
        "last_reset_high",
        "target_var_uid",
        "accepted_boundary_only",
        "forced_event_time",
        "guard_expr", "delay_expr", "ramp_expr", "pending_time", "pending_value",
        "ramp_start", "ramp_end", "ramp_initial", "ramp_value",
    ]
    logic_tpe = ProceduralLogicType.ResetOnRisingEdge

    def __init__(
        self,
        target_var_name: str,
        reset_expr: Expr | Comparison,
        value_expr: Expr | Comparison,
        name: str = "",
        target_var_uid: int | None = None,
        accepted_boundary_only: bool = False,
        forced_event_time: float | None = None,
        guard_expr: Expr | Comparison | None = None,
        delay_expr: Expr | None = None,
        ramp_expr: Expr | None = None,
    ) -> None:
        """Declare a retained assignment on a condition's rising edge.

        :param target_var_name: Persisted target name for older declarations.
        :param reset_expr: Condition whose rising edge performs the assignment.
        :param value_expr: Expression sampled at the event boundary.
        :param name: Display name.
        :param target_var_uid: Exact target identity when available.
        :param accepted_boundary_only: Commit only after an accepted RMS step.
        :param forced_event_time: Known temporal boundary requiring step alignment.
        :param guard_expr: Optional enable evaluated on each trigger edge.
        :param delay_expr: Optional execution delay sampled at the trigger edge.
        :param ramp_expr: Optional ramp duration sampled at execution.
        :return: None.
        """
        super().__init__(name=name)
        self.target_var_uid: int | None = target_var_uid
        self.accepted_boundary_only: bool = accepted_boundary_only
        self.forced_event_time: float | None = forced_event_time
        self.target_var_name = target_var_name
        self.reset_expr = reset_expr
        self.value_expr = value_expr
        self.target_state_idx = -1
        self.target_param_idx = -1
        self.initialized = False
        self.last_reset_high = False
        self.guard_expr: Expr | Comparison | None = guard_expr
        self.delay_expr: Expr | None = delay_expr
        self.ramp_expr: Expr | None = ramp_expr
        self.pending_time: float | None = None
        self.pending_value: float = 0.0
        self.ramp_start: float = 0.0
        self.ramp_end: float | None = None
        self.ramp_initial: float = 0.0
        self.ramp_value: float = 0.0

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve whether the reset target is a state variable or a runtime parameter.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        target_var: Var
        target_var = self._find_bound_var(self.target_var_uid, self.target_var_name)
        self.target_state_idx = int(problem.uid2idx_vars.get(target_var.uid, -1))
        self.target_param_idx = int(problem.uid2idx_event_params.get(target_var.uid, -1))
        self._prepare_numeric_expression(self.reset_expr)
        self._prepare_numeric_expression(self.value_expr)
        # New event expressions share the same compiled/interpreted contract
        # as ordinary resets, without a second numerical expression engine.
        optional_expression: Expr | Comparison | None
        for optional_expression in (self.guard_expr, self.delay_expr, self.ramp_expr):
            if optional_expression is not None:
                self._prepare_numeric_expression(optional_expression)
            else:
                pass

        if self.target_state_idx < 0 and self.target_param_idx < 0:
            raise KeyError(f"Reset target '{self.target_var_name}' is not a state/algebraic variable nor a runtime parameter")

        if self.accepted_boundary_only and self.target_param_idx >= 0:
            self._register_output_parameter_index(self.target_param_idx)
        else:
            pass
        self.initialized = False
        self.last_reset_high = False
        self.pending_time = None
        self.ramp_end = None

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Align a known assignment time without sampling a provisional state.

        :param t_prev: Previous accepted time.
        :param t_target: Requested step boundary.
        :return: Known event boundary inside the requested interval.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        if self.forced_event_time is not None and t_prev < self.forced_event_time <= t_target:
            return self.forced_event_time
        else:
            candidates: list[float] = list()
            boundary: float | None
            for boundary in (self.pending_time, self.ramp_end):
                if boundary is not None and t_prev < boundary <= t_target:
                    candidates.append(boundary)
                else:
                    pass
            return min(candidates) if len(candidates) > 0 else None

    def commit_boundary(self, t: float, x: Vec, params: Vec) -> None:
        """Capture an imported assignment from the accepted boundary snapshot.

        :param t: Accepted boundary time.
        :param x: Accepted state vector.
        :param params: Retained runtime parameters.
        :return: None.
        """
        if self.accepted_boundary_only:
            # Time and state must describe the same accepted solution.
            self._sample_time = float(t)
            self._apply_assignment(t, x, params)
        else:
            pass

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Apply the reset value only on the rising edge of the reset condition.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        if self.accepted_boundary_only and self.initialized:
            # Newton retries and pre-step updates cannot consume this event.
            # An already committed ramp is a pure function of target time;
            # evaluating it during Newton does not consume a trigger or timer.
            if self.ramp_end is not None and self.target_param_idx >= 0:
                progress: float = min(1.0, max(0.0, (t - self.ramp_start) / (self.ramp_end - self.ramp_start)))
                params[self.target_param_idx] = self.ramp_initial + progress * (self.ramp_value - self.ramp_initial)
            else:
                pass
        else:
            self._apply_assignment(t, x, params)

    def _apply_assignment(self, t: float, x: Vec, params: Vec) -> None:
        """Apply one edge while leaving the destination unchanged otherwise.

        :param t: Evaluation time.
        :param x: State snapshot corresponding to that time.
        :param params: Mutable runtime parameter values.
        :return: None.
        """
        reset_high: bool = self._eval_bool(self.reset_expr, t, x, params)

        if not self.initialized:
            self.initialized = True
            self.last_reset_high = reset_high
            return

        if (not self.last_reset_high) and reset_high:
            enabled: bool = self.guard_expr is None or self.evaluate_numeric_expression(self.guard_expr, t, x, params) > 0.5
            if enabled:
                delay: float = 0.0 if self.delay_expr is None else self.evaluate_numeric_expression(self.delay_expr, t, x, params)
                if not math.isfinite(delay) or delay < 0.0:
                    raise ValueError("Event delay must be finite and nonnegative")
                else:
                    self.pending_time = t + delay
                    self.pending_value = self.evaluate_numeric_expression(self.value_expr, t, x, params)
            else:
                pass
        else:
            pass

        # Commit effects only at an accepted boundary. Delayed calls retain the
        # value captured at triggering, instead of reading a later Newton iterate.
        if self.pending_time is not None and t >= self.pending_time:
            duration: float = 0.0 if self.ramp_expr is None else self.evaluate_numeric_expression(self.ramp_expr, t, x, params)
            if not math.isfinite(duration) or duration < 0.0:
                raise ValueError("Event ramp duration must be finite and nonnegative")
            elif duration > 0.0 and self.target_state_idx >= 0:
                raise ValueError("A ramp event requires a runtime parameter destination")
            else:
                pass
            self.ramp_start = t
            self.ramp_end = t + duration if duration > 0.0 else None
            self.ramp_initial = float(x[self.target_state_idx] if self.target_state_idx >= 0 else params[self.target_param_idx])
            self.ramp_value = self.pending_value
            if self.target_state_idx >= 0:
                x[self.target_state_idx] = self.pending_value
            elif self.ramp_end is None:
                params[self.target_param_idx] = self.pending_value
            else:
                pass
            self.pending_time = None
        else:
            pass
        if self.ramp_end is not None:
            progress: float = min(1.0, max(0.0, (t - self.ramp_start) / (self.ramp_end - self.ramp_start)))
            params[self.target_param_idx] = self.ramp_initial + progress * (self.ramp_value - self.ramp_initial)
            if progress >= 1.0:
                self.ramp_end = None
            else:
                pass
        else:
            pass

        self.last_reset_high = reset_high

    def remap(self, var_mapping: VarRemap) -> "ResetOnRisingEdgeLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped reset logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return ResetOnRisingEdgeLogic(
            target_var_name=name_mapping.get(self.target_var_name, self.target_var_name),
            reset_expr=_subs_expr_like(self.reset_expr, var_mapping),
            value_expr=_subs_expr_like(self.value_expr, var_mapping),
            name=self.name,
            target_var_uid=_remap_var_uid(self.target_var_uid, var_mapping),
            accepted_boundary_only=self.accepted_boundary_only,
            forced_event_time=self.forced_event_time,
            guard_expr=None if self.guard_expr is None else _subs_expr_like(self.guard_expr, var_mapping),
            delay_expr=None if self.delay_expr is None else self.delay_expr.subs(var_mapping),
            ramp_expr=None if self.ramp_expr is None else self.ramp_expr.subs(var_mapping),
        )


def get_steady_state_source(logic: ProceduralLogicBase) -> Tuple[int, Expr] | None:
    """Return the input a memory logic output equals at a steady state.

    These logics remember their input across accepted steps: a sample, a delay, a moving average or a rate limit.
    At a steady state the input does not change, so the remembered value equals the present input and the output
    is the identity of its source. Between steps of a pseudo-transient they would instead act as a lag that nothing
    updates, so a steady-state solve replaces the output by this source. Logics that hold a discrete decision
    (latches, flip-flops, initial samples) return None and keep their present value.

    :param logic: Procedural logic entry of an RMS block.
    :return: The runtime output UID and its source expression, or None when the output is not a delayed copy.
    """
    output_uid: int | None = None
    source: Expr | Comparison | None = None
    if isinstance(logic, SampledValueLogic):
        output_uid = logic.output_var_uid
        source = logic.source_expr
    elif isinstance(logic, PeriodicSampleLogic):
        output_uid = logic.output_var_uid
        source = logic.source_expr
    elif isinstance(logic, MovingAverageLogic):
        output_uid = logic.output_var_uid
        source = logic.source_expr
    elif isinstance(logic, GradientLimiterLogic):
        output_uid = logic.output_var_uid
        source = logic.source_expr
    elif isinstance(logic, TimeDelayLogic):
        # Only the continuous form delays a signal; the other form is an on-delay timer flag.
        if logic.continuous:
            output_uid = logic.output_var_uid
            source = logic.source_expr
        else:
            pass
    else:
        pass

    # A comparison source is a decision, not a value that settles, and an output without a UID cannot be addressed.
    if output_uid is not None and isinstance(source, Expr):
        return output_uid, source
    else:
        return None


def fixed_sample(output: Var | str, when: Expr | Comparison, name: str = "") -> FixedSampleLogic:
    """
    Build a fixed-sample selector that stores a boolean condition at initialization.

    :param output: Runtime mode variable receiving the retained value.
    :param when: Condition sampled at initialization time.
    :param name: Optional logic name.
    :return: Fixed-sample procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return FixedSampleLogic(
        output_var_name=output_name,
        condition_expr=when,
        name=output_name if name == "" else name,
        output_var_uid=output.uid if isinstance(output, Var) else None,
    )


def selfix(boolexpr: Expr | Comparison, output: Var | str, name: str = "") -> FixedSampleLogic:
    """
    Build the procedural equivalent of PowerFactory ``selfix``.

    :param boolexpr: Condition sampled at initialization time.
    :param output: Runtime mode variable receiving the retained value.
    :param name: Optional logic name.
    :return: Fixed-sample procedural logic entry.
    """
    return fixed_sample(output=output, when=boolexpr, name=name)


def selfix_const(boolexpr: Expr | Comparison, output: Var | str, name: str = "") -> FixedSampleLogic:
    """
    Build the procedural equivalent of PowerFactory ``selfix_const``.

    :param boolexpr: Condition sampled at initialization time.
    :param output: Runtime mode variable receiving the retained value.
    :param name: Optional logic name.
    :return: Fixed-sample procedural logic entry.
    """
    return fixed_sample(output=output, when=boolexpr, name=name)


def sampled_value(output: Var | str, source: Expr | Comparison, name: str = "",
                  trial_dependent: bool = False) -> SampledValueLogic:
    """
    Build a sampled runtime value updated outside the Newton residual.

    :param output: Runtime mode variable receiving the sampled value.
    :param source: Source expression to be evaluated at the accepted sample time.
    :param name: Optional logic name.
    :param trial_dependent: Recompute for internal solver trials.
    :return: Sampled-value procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    output_uid: int | None = output.uid if isinstance(output, Var) else None
    return SampledValueLogic(
        output_var_name=output_name,
        source_expr=source,
        name=output_name if name == "" else name,
        output_var_uid=output_uid,
        trial_dependent=trial_dependent,
    )


def hard_saturation(
    output: Var | str,
    u: Expr | Comparison,
    u_min: Expr | Comparison,
    u_max: Expr | Comparison,
    name: str = "",
) -> HardSaturationLogic:
    """
    Build one procedural hard-saturation entry updated outside Newton residuals.

    :param output: Runtime mode variable receiving saturated value.
    :param u: Unsaturated input expression.
    :param u_min: Lower saturation bound.
    :param u_max: Upper saturation bound.
    :param name: Optional logic name.
    :return: Hard-saturation procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return HardSaturationLogic(
        output_var_name=output_name,
        u_expr=u,
        u_min_expr=u_min,
        u_max_expr=u_max,
        name=output_name if name == "" else name,
        output_var_uid=_coerce_var_uid(output),
    )


def lastvalue(input_expr: Expr | Comparison, output: Var | str, name: str = "") -> SampledValueLogic:
    """
    Build the procedural equivalent of PowerFactory ``lastvalue``.

    :param input_expr: Source expression to be sampled.
    :param output: Runtime mode variable receiving the sampled value.
    :param name: Optional logic name.
    :return: Sampled-value procedural logic entry.
    """
    return sampled_value(output=output, source=input_expr, name=name)


def delay(
    input_expr: Expr | Comparison | float | int | bool,
    T: Expr | Comparison | float | int | bool,
    output: Var | str,
    name: str = "",
) -> TimeDelayLogic:
    """
    Build the procedural equivalent of PowerFactory ``delay``.

    :param input_expr: Source expression to be delayed.
    :param T: Delay in seconds.
    :param output: Runtime mode variable receiving the delayed value.
    :param name: Optional logic name.
    :return: Time-delay procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return TimeDelayLogic(
        output_var_name=output_name,
        source_expr=input_expr,
        delay_expr=T,
        name=output_name if name == "" else name,
        output_var_uid=output.uid if isinstance(output, Var) else None,
    )


def movingavg(
    input_expr: Expr | Comparison | float | int | bool,
    Tdel: Expr | Comparison | float | int | bool,
    Tlength: Expr | Comparison | float | int | bool,
    output: Var | str,
    name: str = "",
) -> MovingAverageLogic:
    """
    Build the procedural equivalent of PowerFactory ``movingavg``.

    :param input_expr: Source expression to be averaged.
    :param Tdel: Delay before the averaging window.
    :param Tlength: Averaging window length in seconds.
    :param output: Runtime mode variable receiving the averaged value.
    :param name: Optional logic name.
    :return: Moving-average procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return MovingAverageLogic(
        output_var_name=output_name,
        source_expr=input_expr,
        delay_expr=Tdel,
        window_expr=Tlength,
        name=output_name if name == "" else name,
        output_var_uid=_coerce_var_uid(output),
    )


def wrapped_derivative(
    input_expr: Expr | Comparison | float | int | bool,
    maximum_rate_expr: Expr | Comparison | float | int | bool | None,
    output: Var | str,
    name: str = "",
) -> WrappedDerivativeLogic:
    """Create an accepted-sample derivative for a periodic angle.

    :param input_expr: Periodic input angle in radians.
    :param maximum_rate_expr: Optional nonnegative symmetric angular-rate bound.
    :param output: Runtime parameter receiving the estimated angular rate.
    :param name: Optional procedural entry name.
    :return: Wrapped finite-difference logic.
    """
    output_name: str = _coerce_var_name(output)
    return WrappedDerivativeLogic(
        output_var_name=output_name,
        source_expr=input_expr,
        maximum_rate_expr=maximum_rate_expr,
        name=output_name if name == "" else name,
    )


def gradlim_const(
    input_expr: Expr | Comparison | float | int | bool,
    gradmin: Expr | Comparison | float | int | bool,
    gradmax: Expr | Comparison | float | int | bool,
    output: Var | str,
    name: str = "",
) -> GradientLimiterLogic:
    """
    Build the procedural equivalent of PowerFactory ``gradlim_const``.

    :param input_expr: Source expression to be rate-limited.
    :param gradmin: Lower slope limit.
    :param gradmax: Upper slope limit.
    :param output: Runtime mode variable receiving the limited value.
    :param name: Optional logic name.
    :return: Gradient-limiter procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return GradientLimiterLogic(
        output_var_name=output_name,
        source_expr=input_expr,
        lower_rate_expr=gradmin,
        upper_rate_expr=gradmax,
        name=output_name if name == "" else name,
        output_var_uid=_coerce_var_uid(output),
    )


def flipflop(boolset: Expr | Comparison, boolreset: Expr | Comparison, output: Var | str, name: str = "") -> FlipFlopLogic:
    """
    Build the procedural equivalent of PowerFactory ``flipflop``.

    :param boolset: Set condition.
    :param boolreset: Reset condition.
    :param output: Runtime mode variable storing the logical state.
    :param name: Optional logic name.
    :return: Flip-flop procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return FlipFlopLogic(
        output_var_name=output_name,
        set_expr=boolset,
        reset_expr=boolreset,
        name=output_name if name == "" else name,
        output_var_uid=_coerce_var_uid(output),
    )


def aflipflop(
    x: Expr | Comparison,
    boolset: Expr | Comparison,
    boolreset: Expr | Comparison,
    output: Var | str,
    name: str = "",
) -> AnalogFlipFlopLogic:
    """
    Build the procedural equivalent of PowerFactory ``aflipflop``.

    :param x: Analog expression to store while the internal state is high.
    :param boolset: Set condition.
    :param boolreset: Reset condition.
    :param output: Runtime mode variable receiving the held analog value.
    :param name: Optional logic name.
    :return: Analog flip-flop procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    return AnalogFlipFlopLogic(
        output_var_name=output_name,
        input_expr=x,
        set_expr=boolset,
        reset_expr=boolreset,
        name=output_name if name == "" else name,
        output_var_uid=_coerce_var_uid(output),
    )


def pickup_dropoff(
    output: Var | str,
    boolexpr: Expr | Comparison,
    Tpick: Expr | Comparison,
    Tdrop: Expr | Comparison,
    name: str = "",
) -> PickupDropoffLogic:
    """
    Build a pickup/dropoff relay-style procedural logic entry.

    :param output: Runtime mode variable storing the relay state.
    :param boolexpr: Pickup/reset driving condition.
    :param Tpick: Pickup delay.
    :param Tdrop: Dropoff delay.
    :param name: Optional logic name.
    :return: Pickup/dropoff procedural logic entry.
    """
    output_name = _coerce_var_name(output)
    output_uid: int | None = output.uid if isinstance(output, Var) else None
    return PickupDropoffLogic(
        output_var_name=output_name,
        bool_expr=boolexpr,
        pickup_delay_expr=Tpick,
        drop_delay_expr=Tdrop,
        name=output_name if name == "" else name,
        output_var_uid=output_uid,
    )


def picdro(
    boolexpr: Expr | Comparison,
    Tpick: Expr | Comparison,
    Tdrop: Expr | Comparison,
    output: Var | str,
    name: str = "",
) -> PickupDropoffLogic:
    """
    Build the procedural equivalent of PowerFactory ``picdro``.

    :param boolexpr: Relay driving condition.
    :param Tpick: Pickup delay.
    :param Tdrop: Dropoff delay.
    :param output: Runtime mode variable storing the relay state.
    :param name: Optional logic name.
    :return: Pickup/dropoff procedural logic entry.
    """
    return pickup_dropoff(output=output, boolexpr=boolexpr, Tpick=Tpick, Tdrop=Tdrop, name=name)


def picdro_const(
    boolexpr: Expr | Comparison,
    Tpick: Expr | Comparison,
    Tdrop: Expr | Comparison,
    output: Var | str,
    name: str = "",
) -> PickupDropoffLogic:
    """
    Build the procedural equivalent of PowerFactory ``picdro_const``.

    :param boolexpr: Relay driving condition.
    :param Tpick: Pickup delay.
    :param Tdrop: Dropoff delay.
    :param output: Runtime mode variable storing the relay state.
    :param name: Optional logic name.
    :return: Pickup/dropoff procedural logic entry.
    """
    return pickup_dropoff(output=output, boolexpr=boolexpr, Tpick=Tpick, Tdrop=Tdrop, name=name)


def reset(var: Var | str, rst: Expr | Comparison, val: Expr | Comparison, name: str = "") -> ResetOnRisingEdgeLogic:
    """
    Build the procedural equivalent of PowerFactory ``reset``.

    :param var: Target runtime/state variable name.
    :param rst: Reset trigger condition.
    :param val: Value applied on the rising edge.
    :param name: Optional logic name.
    :return: Reset-on-rising-edge procedural logic entry.
    """
    target_name = _coerce_var_name(var)
    return ResetOnRisingEdgeLogic(
        target_var_name=target_name,
        reset_expr=rst,
        value_expr=val,
        name=f"{target_name}_reset" if name == "" else name,
        target_var_uid=_coerce_var_uid(var),
    )


def startup_handover(
        mode: Var | str,
        t_enable: Var | str,
        name: str = "",
        on_value: Var | str | None = None,
) -> StartupHandoverLogic:
    """
    Build one exact-time startup-handover logic entry.

    :param mode: Retained mode variable that becomes ``1`` after the handover time.
    :param t_enable: Runtime parameter storing the switching-enable time.
    :param name: Optional logic name.
    :param on_value: Optional runtime parameter whose value is copied after handover.
    :return: Startup-handover procedural logic entry.
    """
    mode_name: str = _coerce_var_name(mode)
    enable_name: str = _coerce_var_name(t_enable)
    return StartupHandoverLogic(
        mode_var_name=mode_name,
        enable_time_var_name=enable_name,
        on_value_var_name=None if on_value is None else _coerce_var_name(on_value),
        name=mode_name if name == "" else name,
        mode_var_uid=_coerce_var_uid(mode),
        enable_time_var_uid=_coerce_var_uid(t_enable),
        on_value_var_uid=_coerce_var_uid(on_value),
    )

def _iter_block_vars(block: Block) -> List[Var]:
    """
    Collect all variables reachable from one block tree.

    :param block: Root block to inspect.
    :return: Flat list of variables reachable from the tree.
    """
    vars_found: List[Var] = list()
    vars_found.extend(block.state_vars)
    vars_found.extend(block.algebraic_vars)
    vars_found.extend(block.diff_vars)
    vars_found.extend(block.in_vars)
    vars_found.extend(block.out_vars)
    vars_found.extend(list(block.event_dict.keys()))
    vars_found.extend(list(block.mode_dict.keys()))

    for child in block.children:
        vars_found.extend(_iter_block_vars(child))

    return vars_found


class DelayedThresholdLatchLogic(ProceduralLogicBase):
    """
    Comparator + timer + latch procedural logic for runtime modes.

    The logic watches one state variable, arms a timer when a threshold is crossed,
    applies a mode change after a delay, and optionally resets after a second delay.
    """

    __slots__ = [
        "monitored_var_name",
        "mode_var_name",
        "monitored_var_uid",
        "mode_var_uid",
        "threshold",
        "delay",
        "reset_delay",
        "mode_idx",
        "monitored_idx",
        "pickup_time",
        "pending_trip_time",
        "pending_reset_time",
        "tripped",
        "trip_applied_time",
        "trip_applied_solver_time",
        "reset_applied_time",
        "reset_applied_solver_time",
        "last_t_prev",
        "trace_t",
        "trace_measure",
        "trace_comparator",
        "trace_timer_armed",
        "trace_latched",
        "trace_mode",
    ]
    logic_tpe = ProceduralLogicType.DelayedThresholdLatch

    def __init__(
        self,
        monitored_var_name: str,
        mode_var_name: str,
        threshold: float,
        delay: float,
        reset_delay: Optional[float] = None,
        name: str = "",
        monitored_var_uid: int | None = None,
        mode_var_uid: int | None = None,
    ) -> None:
        """
        Declare one delayed threshold latch.

        :param monitored_var_name: Monitored state variable name.
        :param mode_var_name: Runtime mode variable written by the latch.
        :param threshold: Comparator threshold.
        :param delay: Pickup delay in seconds.
        :param reset_delay: Optional reset delay in seconds.
        :param name: Optional logic name.
        :param monitored_var_uid: Canonical UID of the monitored variable, or ``None`` to resolve it by name.
        :param mode_var_uid: Canonical UID of the mode variable, or ``None`` to resolve it by name.
        :return: None.
        """
        super().__init__(name=name)
        self.monitored_var_name = monitored_var_name
        self.mode_var_name = mode_var_name
        self.monitored_var_uid: int | None = monitored_var_uid
        self.mode_var_uid: int | None = mode_var_uid
        self.threshold = float(threshold)
        self.delay = float(delay)
        self.reset_delay = None if reset_delay is None else float(reset_delay)

        self.mode_idx = -1
        self.monitored_idx = -1
        self.pickup_time: Optional[float] = None
        self.pending_trip_time: Optional[float] = None
        self.pending_reset_time: Optional[float] = None
        self.tripped = False
        self.trip_applied_time: Optional[float] = None
        self.trip_applied_solver_time: Optional[float] = None
        self.reset_applied_time: Optional[float] = None
        self.reset_applied_solver_time: Optional[float] = None
        self.last_t_prev: Optional[float] = None

        self.trace_t: List[float] = list()
        self.trace_measure: List[float] = list()
        self.trace_comparator: List[float] = list()
        self.trace_timer_armed: List[float] = list()
        self.trace_latched: List[float] = list()
        self.trace_mode: List[float] = list()

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the monitored state and runtime mode indices.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None
        """
        super().bind(problem, expression_mode)
        mode_var: Var = self._find_bound_var(self.mode_var_uid, self.mode_var_name)
        monitored_var: Var = self._find_bound_var(self.monitored_var_uid, self.monitored_var_name)
        self.mode_idx = int(problem.uid2idx_event_params[mode_var.uid])
        self._register_output_parameter_index(self.mode_idx)
        self.monitored_idx = int(problem.get_var_idx(monitored_var))

    def _append_trace_point(
        self,
        trace_time: float,
        measured_value: float,
        comparator: float,
        timer_armed: float,
        latched: float,
        mode_value: float,
    ) -> None:
        """
        Append one point to the internal tracing arrays.

        :param trace_time: Trace time.
        :param measured_value: Monitored value.
        :param comparator: Comparator state.
        :param timer_armed: Timer state.
        :param latched: Latch state.
        :param mode_value: Runtime mode state.
        :return: None
        """
        self.trace_t.append(float(trace_time))
        self.trace_measure.append(float(measured_value))
        self.trace_comparator.append(float(comparator))
        self.trace_timer_armed.append(float(timer_armed))
        self.trace_latched.append(float(latched))
        self.trace_mode.append(float(mode_value))

    def _record_sample_trace(self, sample_time: float, measured_value: float, params: np.ndarray) -> None:
        """
        Record one trace point at the accepted physical sample time.

        :param sample_time: Accepted sample time.
        :param measured_value: Monitored value.
        :param params: Runtime parameter vector.
        :return: None
        """
        comparator = 1.0 if measured_value >= self.threshold else 0.0
        timer_armed = 1.0 if self.pending_trip_time is not None else 0.0
        latched = 1.0 if self.tripped else 0.0
        mode_value = float(params[self.mode_idx])
        self._append_trace_point(sample_time, measured_value, comparator, timer_armed, latched, mode_value)

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Return the next exact trip or reset event inside one solver step.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: First pending event in the interval, if any.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        self.last_t_prev = float(t_prev)
        candidates: List[float] = list()
        if self.pending_trip_time is not None and t_prev < self.pending_trip_time <= t_target:
            candidates.append(float(self.pending_trip_time))
        if self.pending_reset_time is not None and t_prev < self.pending_reset_time <= t_target:
            candidates.append(float(self.pending_reset_time))
        if len(candidates) == 0:
            return None
        else:
            return min(candidates)

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Advance the delayed-threshold latch logic and tracing state.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        tol = 1.0e-15
        sample_time = float(self.last_t_prev if self.last_t_prev is not None else t)
        measured_value = float(x[self.monitored_idx])
        comparator_on = measured_value >= self.threshold
        comparator_value = 1.0 if comparator_on else 0.0

        if self.tripped:
            # When already tripped, only the optional delayed reset can change the state.
            params[self.mode_idx] = 0.0
            if self.pending_reset_time is not None and t >= (self.pending_reset_time - tol):
                self.tripped = False
                self.reset_applied_time = float(self.pending_reset_time)
                self.reset_applied_solver_time = float(t)
                self.pickup_time = None
                self.pending_trip_time = None
                self.pending_reset_time = None
                params[self.mode_idx] = 1.0
                self._append_trace_point(t, measured_value, comparator_value, 0.0, 0.0, 1.0)
                return
            self._record_sample_trace(sample_time, measured_value, params)
            return

        if comparator_on:
            # Arm the pickup timer only once on the first threshold crossing.
            if self.pickup_time is None:
                self.pickup_time = sample_time
                self.pending_trip_time = sample_time + self.delay
        else:
            # Clearing the comparator also clears any unfinished pickup timer.
            self.pickup_time = None
            self.pending_trip_time = None

        if self.pending_trip_time is not None and t >= (self.pending_trip_time - tol):
            self.tripped = True
            self.trip_applied_time = float(self.pending_trip_time)
            self.trip_applied_solver_time = float(t)
            params[self.mode_idx] = 0.0
            if self.reset_delay is not None:
                self.pending_reset_time = self.trip_applied_time + self.reset_delay
            self.pending_trip_time = None
            self._append_trace_point(t, measured_value, comparator_value, 0.0, 1.0, 0.0)
            return

        params[self.mode_idx] = 1.0
        self._record_sample_trace(sample_time, measured_value, params)

    def get_trace_arrays(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Return the internal trace arrays as dense numpy arrays.

        :return: Tuple with times, measurements, comparator, timer, latch, and mode traces.
        """
        return (
            np.asarray(self.trace_t, dtype=float),
            np.asarray(self.trace_measure, dtype=float),
            np.asarray(self.trace_comparator, dtype=float),
            np.asarray(self.trace_timer_armed, dtype=float),
            np.asarray(self.trace_latched, dtype=float),
            np.asarray(self.trace_mode, dtype=float),
        )

    def remap(self, var_mapping: VarRemap) -> "DelayedThresholdLatchLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped delayed-threshold latch logic.
        """
        name_mapping = _build_name_mapping(var_mapping)
        return DelayedThresholdLatchLogic(
            monitored_var_name=name_mapping.get(self.monitored_var_name, self.monitored_var_name),
            mode_var_name=name_mapping.get(self.mode_var_name, self.mode_var_name),
            threshold=self.threshold,
            delay=self.delay,
            reset_delay=self.reset_delay,
            name=self.name,
            monitored_var_uid=_remap_var_uid(self.monitored_var_uid, var_mapping),
            mode_var_uid=_remap_var_uid(self.mode_var_uid, var_mapping),
        )


class StartupHandoverLogic(ProceduralLogicBase):
    """
    One-shot startup handover for hybrid EMT converter models.

    The logic keeps one retained runtime mode at ``0`` during the averaged-startup
    interval and flips it to ``1`` exactly at ``t_enable``. This lets the DAE stay
    continuous before the handover while still forcing an exact solver split when
    the switched bridge becomes electrically active.
    """

    __slots__ = [
        "mode_var_name",
        "enable_time_var_name",
        "on_value_var_name",
        "mode_var_uid",
        "enable_time_var_uid",
        "on_value_var_uid",
        "mode_idx",
        "enable_time_idx",
        "on_value_idx",
    ]
    logic_tpe = ProceduralLogicType.StartupHandover

    def __init__(
            self,
            mode_var_name: str,
            enable_time_var_name: str,
            on_value_var_name: str | None = None,
            name: str = "",
            mode_var_uid: int | None = None,
            enable_time_var_uid: int | None = None,
            on_value_var_uid: int | None = None,
    ) -> None:
        """
        Build one startup-handover procedural logic entry.

        :param mode_var_name: Retained runtime mode variable name.
        :param enable_time_var_name: Runtime parameter storing the handover time in seconds.
        :param on_value_var_name: Optional runtime parameter copied into the mode after handover.
        :param name: Logic entry name.
        :param mode_var_uid: Canonical UID of the mode variable, or ``None`` to resolve it by name.
        :param enable_time_var_uid: Canonical UID of the enable-time parameter, or ``None`` to resolve it by name.
        :param on_value_var_uid: Canonical UID of the on-value parameter, or ``None`` to resolve it by name.
        :return: None.
        """
        super().__init__(name=name)
        self.mode_var_name = mode_var_name
        self.enable_time_var_name = enable_time_var_name
        self.on_value_var_name = on_value_var_name
        self.mode_var_uid: int | None = mode_var_uid
        self.enable_time_var_uid: int | None = enable_time_var_uid
        self.on_value_var_uid: int | None = on_value_var_uid
        self.mode_idx = -1
        self.enable_time_idx = -1
        self.on_value_idx = -1

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the retained mode and enable-time runtime indices.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None.
        """
        mode_var: Var
        enable_time_var: Var

        super().bind(problem, expression_mode)
        mode_var = self._find_bound_var(self.mode_var_uid, self.mode_var_name)
        enable_time_var = self._find_bound_var(self.enable_time_var_uid, self.enable_time_var_name)
        self.mode_idx = int(problem.uid2idx_event_params[mode_var.uid])
        self._register_output_parameter_index(self.mode_idx)
        self.enable_time_idx = int(problem.uid2idx_event_params[enable_time_var.uid])
        if self.on_value_var_name is not None:
            on_value_var: Var = self._find_bound_var(self.on_value_var_uid, self.on_value_var_name)
            self.on_value_idx = int(problem.uid2idx_event_params[on_value_var.uid])
        else:
            self.on_value_idx = -1

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Return the exact startup-handover time when it falls inside one solver step.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: Exact handover time or ``None``.
        """
        problem: ProceduralProblem
        enable_time: float

        super().get_next_forced_event_time(t_prev, t_target)
        problem = self._get_problem()
        enable_time = float(problem.event_params_values[self.enable_time_idx])

        if t_prev < enable_time <= t_target:
            return enable_time
        else:
            return None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Update the retained startup mode from the current solver time.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None.
        """
        _unused_x: Vec = x
        tol: float = 1.0e-15
        enable_time: float = float(params[self.enable_time_idx])

        if t >= (enable_time - tol):
            params[self.mode_idx] = 1.0 if self.on_value_idx < 0 else float(params[self.on_value_idx])
        else:
            params[self.mode_idx] = 0.0

    def remap(self, var_mapping: VarRemap) -> "StartupHandoverLogic":
        """
        Clone the logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped startup-handover logic.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return StartupHandoverLogic(
            mode_var_name=name_mapping.get(self.mode_var_name, self.mode_var_name),
            enable_time_var_name=name_mapping.get(self.enable_time_var_name, self.enable_time_var_name),
            on_value_var_name=(None if self.on_value_var_name is None
                               else name_mapping.get(self.on_value_var_name, self.on_value_var_name)),
            name=self.name,
            mode_var_uid=_remap_var_uid(self.mode_var_uid, var_mapping),
            enable_time_var_uid=_remap_var_uid(self.enable_time_var_uid, var_mapping),
            on_value_var_uid=_remap_var_uid(self.on_value_var_uid, var_mapping),
        )


class ValveStateLogic(ProceduralLogicBase):
    """
    Retained conduction-state logic for generic EMT valve blocks.

    The logic updates a single retained runtime mode that encodes the active path:

    - ``+1``: forward conduction
    - ``0``: blocked state
    - ``-1``: reverse conduction through the antiparallel path
    """

    __slots__ = [
        "mode_var_name",
        "valve_type_var_name",
        "gate_var_name",
        "antiparallel_var_name",
        "voltage_eps_var_name",
        "current_eps_var_name",
        "valve_voltage_var_name",
        "valve_current_var_name",
        "mode_var_uid",
        "valve_type_var_uid",
        "gate_var_uid",
        "antiparallel_var_uid",
        "voltage_eps_var_uid",
        "current_eps_var_uid",
        "valve_voltage_var_uid",
        "valve_current_var_uid",
        "mode_idx",
        "valve_type_idx",
        "gate_idx",
        "antiparallel_idx",
        "voltage_eps_idx",
        "current_eps_idx",
        "valve_voltage_idx",
        "valve_current_idx",
    ]
    logic_tpe = ProceduralLogicType.ValveState

    def __init__(
            self,
            mode_var_name: str,
            valve_type_var_name: str,
            gate_var_name: str,
            antiparallel_var_name: str,
            voltage_eps_var_name: str,
            current_eps_var_name: str,
            valve_voltage_var_name: str,
            valve_current_var_name: str,
            name: str = "",
            mode_var_uid: int | None = None,
            valve_type_var_uid: int | None = None,
            gate_var_uid: int | None = None,
            antiparallel_var_uid: int | None = None,
            voltage_eps_var_uid: int | None = None,
            current_eps_var_uid: int | None = None,
            valve_voltage_var_uid: int | None = None,
            valve_current_var_uid: int | None = None,
    ) -> None:
        """
        Build one retained valve-state procedural logic entry.

        :param mode_var_name: Retained runtime mode variable name.
        :param valve_type_var_name: Runtime parameter storing the valve type code.
        :param gate_var_name: Runtime parameter storing the gate command.
        :param antiparallel_var_name: Runtime parameter enabling the reverse path.
        :param voltage_eps_var_name: Runtime parameter with the voltage deadband.
        :param current_eps_var_name: Runtime parameter with the current deadband.
        :param valve_voltage_var_name: Algebraic valve-voltage variable name.
        :param valve_current_var_name: Algebraic valve-current variable name.
        :param name: Logic entry name.
        :param mode_var_uid: Canonical UID of the retained mode variable, or ``None`` to resolve it by name.
        :param valve_type_var_uid: Canonical UID of the valve-type parameter, or ``None`` to resolve it by name.
        :param gate_var_uid: Canonical UID of the gate parameter, or ``None`` to resolve it by name.
        :param antiparallel_var_uid: Canonical UID of the antiparallel parameter, or ``None`` to resolve it by name.
        :param voltage_eps_var_uid: Canonical UID of the voltage-deadband parameter, or ``None`` to resolve it by name.
        :param current_eps_var_uid: Canonical UID of the current-deadband parameter, or ``None`` to resolve it by name.
        :param valve_voltage_var_uid: Canonical UID of the valve-voltage variable, or ``None`` to resolve it by name.
        :param valve_current_var_uid: Canonical UID of the valve-current variable, or ``None`` to resolve it by name.
        :return: None.
        """
        super().__init__(name=name)
        self.mode_var_name = mode_var_name
        self.valve_type_var_name = valve_type_var_name
        self.gate_var_name = gate_var_name
        self.antiparallel_var_name = antiparallel_var_name
        self.voltage_eps_var_name = voltage_eps_var_name
        self.current_eps_var_name = current_eps_var_name
        self.valve_voltage_var_name = valve_voltage_var_name
        self.valve_current_var_name = valve_current_var_name
        self.mode_var_uid: int | None = mode_var_uid
        self.valve_type_var_uid: int | None = valve_type_var_uid
        self.gate_var_uid: int | None = gate_var_uid
        self.antiparallel_var_uid: int | None = antiparallel_var_uid
        self.voltage_eps_var_uid: int | None = voltage_eps_var_uid
        self.current_eps_var_uid: int | None = current_eps_var_uid
        self.valve_voltage_var_uid: int | None = valve_voltage_var_uid
        self.valve_current_var_uid: int | None = valve_current_var_uid
        self.mode_idx = -1
        self.valve_type_idx = -1
        self.gate_idx = -1
        self.antiparallel_idx = -1
        self.voltage_eps_idx = -1
        self.current_eps_idx = -1
        self.valve_voltage_idx = -1
        self.valve_current_idx = -1

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the runtime and algebraic indices required by the valve logic.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None.
        """
        mode_var: Var
        valve_type_var: Var
        gate_var: Var
        antiparallel_var: Var
        voltage_eps_var: Var
        current_eps_var: Var
        valve_voltage_var: Var
        valve_current_var: Var

        super().bind(problem, expression_mode)
        mode_var = self._find_bound_var(self.mode_var_uid, self.mode_var_name)
        valve_type_var = self._find_bound_var(self.valve_type_var_uid, self.valve_type_var_name)
        gate_var = self._find_bound_var(self.gate_var_uid, self.gate_var_name)
        antiparallel_var = self._find_bound_var(self.antiparallel_var_uid, self.antiparallel_var_name)
        voltage_eps_var = self._find_bound_var(self.voltage_eps_var_uid, self.voltage_eps_var_name)
        current_eps_var = self._find_bound_var(self.current_eps_var_uid, self.current_eps_var_name)
        valve_voltage_var = self._find_bound_var(self.valve_voltage_var_uid, self.valve_voltage_var_name)
        valve_current_var = self._find_bound_var(self.valve_current_var_uid, self.valve_current_var_name)

        self.mode_idx = int(problem.uid2idx_event_params[mode_var.uid])
        self._register_output_parameter_index(self.mode_idx)
        self.valve_type_idx = int(problem.uid2idx_event_params[valve_type_var.uid])
        self.gate_idx = int(problem.uid2idx_event_params[gate_var.uid])
        self.antiparallel_idx = int(problem.uid2idx_event_params[antiparallel_var.uid])
        self.voltage_eps_idx = int(problem.uid2idx_event_params[voltage_eps_var.uid])
        self.current_eps_idx = int(problem.uid2idx_event_params[current_eps_var.uid])
        self.valve_voltage_idx = int(problem.get_var_idx(valve_voltage_var))
        self.valve_current_idx = int(problem.get_var_idx(valve_current_var))

    def _get_mode_value(self, params: Vec) -> float:
        """
        Return the retained valve path mode stored in the runtime parameter vector.

        :param params: Runtime parameter vector.
        :return: Retained conduction-path mode.
        """
        return float(params[self.mode_idx])

    def _coerce_path_mode(self, raw_mode: float) -> float:
        """
        Quantize the retained path mode to ``-1``, ``0`` or ``+1``.

        :param raw_mode: Raw runtime value.
        :return: Quantized retained mode.
        """
        if raw_mode > 0.5:
            return 1.0
        else:
            pass

        if raw_mode < -0.5:
            return -1.0
        else:
            pass

        return 0.0

    def _compute_diode_mode(
            self,
            old_mode: float,
            valve_voltage: float,
            valve_current: float,
            antiparallel_enabled: bool,
            voltage_eps: float,
            current_eps: float,
    ) -> float:
        """
        Compute the retained path mode for a diode valve.

        :param old_mode: Previous retained path mode.
        :param valve_voltage: Accepted valve voltage.
        :param valve_current: Accepted valve current.
        :param antiparallel_enabled: Reverse path enable flag.
        :param voltage_eps: Voltage deadband.
        :param current_eps: Current deadband.
        :return: Updated retained path mode.
        """
        if valve_voltage > voltage_eps:
            return 1.0
        else:
            pass

        if old_mode > 0.5 and valve_current > -current_eps:
            return 1.0
        else:
            pass

        if antiparallel_enabled:
            if valve_voltage < -voltage_eps:
                return -1.0
            else:
                pass

            if old_mode < -0.5 and valve_current < current_eps:
                return -1.0
            else:
                pass
        else:
            pass

        return 0.0

    def _compute_igbt_mode(
            self,
            old_mode: float,
            valve_voltage: float,
            valve_current: float,
            gate_fired: bool,
            antiparallel_enabled: bool,
            voltage_eps: float,
            current_eps: float,
    ) -> float:
        """
        Compute the retained path mode for an IGBT valve.

        :param old_mode: Previous retained path mode.
        :param valve_voltage: Accepted valve voltage.
        :param valve_current: Accepted valve current.
        :param gate_fired: Gate command.
        :param antiparallel_enabled: Reverse path enable flag.
        :param voltage_eps: Voltage deadband.
        :param current_eps: Current deadband.
        :return: Updated retained path mode.
        """
        if gate_fired:
            if valve_voltage > -voltage_eps:
                return 1.0
            else:
                pass

            if old_mode > 0.5 and valve_current > -current_eps:
                return 1.0
            else:
                pass
        else:
            pass

        if antiparallel_enabled:
            if valve_voltage < -voltage_eps:
                return -1.0
            else:
                pass

            if old_mode < -0.5 and valve_current < current_eps:
                return -1.0
            else:
                pass

            return 0.0
        else:
            return 0.0

    def _compute_thyristor_mode(
            self,
            old_mode: float,
            valve_voltage: float,
            valve_current: float,
            gate_fired: bool,
            antiparallel_enabled: bool,
            voltage_eps: float,
            current_eps: float,
    ) -> float:
        """
        Compute the retained path mode for a thyristor valve.

        :param old_mode: Previous retained path mode.
        :param valve_voltage: Accepted valve voltage.
        :param valve_current: Accepted valve current.
        :param gate_fired: Gate command.
        :param antiparallel_enabled: Reverse path enable flag.
        :param voltage_eps: Voltage deadband.
        :param current_eps: Current deadband.
        :return: Updated retained path mode.
        """
        if old_mode > 0.5:
            if valve_current > current_eps and valve_voltage > -voltage_eps:
                return 1.0
            else:
                pass
        else:
            pass

        if gate_fired and valve_voltage > -voltage_eps:
            return 1.0
        else:
            pass

        if antiparallel_enabled:
            if valve_voltage < -voltage_eps:
                return -1.0
            else:
                pass

            if old_mode < -0.5 and valve_current < current_eps:
                return -1.0
            else:
                pass

            return 0.0
        else:
            return 0.0

    def _compute_path_mode(
            self,
            old_mode: float,
            valve_type_code: float,
            valve_voltage: float,
            valve_current: float,
            gate_fired: bool,
            antiparallel_enabled: bool,
            voltage_eps: float,
            current_eps: float,
    ) -> float:
        """
        Compute the updated retained conduction-path mode.

        :param old_mode: Previous retained path mode.
        :param valve_type_code: Runtime code describing the valve type.
        :param valve_voltage: Accepted valve voltage.
        :param valve_current: Accepted valve current.
        :param gate_fired: Gate command.
        :param antiparallel_enabled: Reverse path enable flag.
        :param voltage_eps: Voltage deadband.
        :param current_eps: Current deadband.
        :return: Updated retained path mode.
        """
        if valve_type_code < 0.5:
            return self._compute_diode_mode(
                old_mode=old_mode,
                valve_voltage=valve_voltage,
                valve_current=valve_current,
                antiparallel_enabled=antiparallel_enabled,
                voltage_eps=voltage_eps,
                current_eps=current_eps,
            )
        else:
            pass

        if valve_type_code < 1.5:
            return self._compute_igbt_mode(
                old_mode=old_mode,
                valve_voltage=valve_voltage,
                valve_current=valve_current,
                gate_fired=gate_fired,
                antiparallel_enabled=antiparallel_enabled,
                voltage_eps=voltage_eps,
                current_eps=current_eps,
            )
        else:
            pass

        return self._compute_thyristor_mode(
            old_mode=old_mode,
            valve_voltage=valve_voltage,
            valve_current=valve_current,
            gate_fired=gate_fired,
            antiparallel_enabled=antiparallel_enabled,
            voltage_eps=voltage_eps,
            current_eps=current_eps,
        )

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Update the retained conduction-path mode from the accepted EMT state.

        :param t: Current solver time.
        :param x: Accepted EMT state vector.
        :param params: Flat runtime parameter vector.
        :return: None.
        """
        old_mode: float
        valve_type_code: float
        gate_fired: bool
        antiparallel_enabled: bool
        voltage_eps: float
        current_eps: float
        valve_voltage: float
        valve_current: float
        new_mode: float

        _unused_t: float = float(t)
        old_mode = self._coerce_path_mode(self._get_mode_value(params))
        valve_type_code = float(params[self.valve_type_idx])
        gate_fired = float(params[self.gate_idx]) > 0.5
        antiparallel_enabled = float(params[self.antiparallel_idx]) > 0.5
        voltage_eps = abs(float(params[self.voltage_eps_idx]))
        current_eps = abs(float(params[self.current_eps_idx]))
        valve_voltage = float(x[self.valve_voltage_idx])
        valve_current = float(x[self.valve_current_idx])

        # The conduction mode depends on the accepted electrical state and the retained latch history.
        new_mode = self._compute_path_mode(
            old_mode=old_mode,
            valve_type_code=valve_type_code,
            valve_voltage=valve_voltage,
            valve_current=valve_current,
            gate_fired=gate_fired,
            antiparallel_enabled=antiparallel_enabled,
            voltage_eps=voltage_eps,
            current_eps=current_eps,
        )
        params[self.mode_idx] = new_mode

    def remap(self, var_mapping: VarRemap) -> "ValveStateLogic":
        """
        Clone the valve logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped valve logic.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return ValveStateLogic(
            mode_var_name=name_mapping.get(self.mode_var_name, self.mode_var_name),
            valve_type_var_name=name_mapping.get(self.valve_type_var_name, self.valve_type_var_name),
            gate_var_name=name_mapping.get(self.gate_var_name, self.gate_var_name),
            antiparallel_var_name=name_mapping.get(self.antiparallel_var_name, self.antiparallel_var_name),
            voltage_eps_var_name=name_mapping.get(self.voltage_eps_var_name, self.voltage_eps_var_name),
            current_eps_var_name=name_mapping.get(self.current_eps_var_name, self.current_eps_var_name),
            valve_voltage_var_name=name_mapping.get(self.valve_voltage_var_name, self.valve_voltage_var_name),
            valve_current_var_name=name_mapping.get(self.valve_current_var_name, self.valve_current_var_name),
            name=self.name,
            mode_var_uid=_remap_var_uid(self.mode_var_uid, var_mapping),
            valve_type_var_uid=_remap_var_uid(self.valve_type_var_uid, var_mapping),
            gate_var_uid=_remap_var_uid(self.gate_var_uid, var_mapping),
            antiparallel_var_uid=_remap_var_uid(self.antiparallel_var_uid, var_mapping),
            voltage_eps_var_uid=_remap_var_uid(self.voltage_eps_var_uid, var_mapping),
            current_eps_var_uid=_remap_var_uid(self.current_eps_var_uid, var_mapping),
            valve_voltage_var_uid=_remap_var_uid(self.valve_voltage_var_uid, var_mapping),
            valve_current_var_uid=_remap_var_uid(self.valve_current_var_uid, var_mapping),
        )


def carrier_half_interval_index(shifted_phase: float) -> int:
    """Select a carrier half-period robustly at floating-point clock boundaries.

    :param shifted_phase: Carrier phase shifted so extrema are multiples of pi.
    :return: Half-period containing the phase, with near-integer clocks snapped.
    """
    position: float = shifted_phase / np.pi
    nearest: int = round(position)
    tolerance: float = 4.0 * np.finfo(np.float64).eps * max(1.0, abs(position))
    if abs(position - nearest) <= tolerance:
        result: int = nearest
    else:
        result = int(math.floor(position))
    return result


class ThreePhaseCarrierPwmLogic(ProceduralLogicBase):
    """
    Regularly sampled three-phase carrier PWM logic.

    The logic samples the modulation references at each carrier half-period,
    computes the exact gate transitions inside that interval, and stores the gate
    values as retained runtime modes. The symbolic DAE therefore sees piecewise
    constant gate parameters instead of symbolic comparator expressions.
    """

    __slots__ = [
        "mod_a_var_name",
        "mod_b_var_name",
        "mod_c_var_name",
        "gate_a_mode_var_name",
        "gate_b_mode_var_name",
        "gate_c_mode_var_name",
        "omega_sw_var_name",
        "carrier_phase_var_name",
        "mod_a_var_uid",
        "mod_b_var_uid",
        "mod_c_var_uid",
        "gate_a_mode_var_uid",
        "gate_b_mode_var_uid",
        "gate_c_mode_var_uid",
        "omega_sw_var_uid",
        "carrier_phase_var_uid",
        "mod_a_idx",
        "mod_b_idx",
        "mod_c_idx",
        "gate_a_idx",
        "gate_b_idx",
        "gate_c_idx",
        "omega_sw_idx",
        "carrier_phase_idx",
        "last_omega_sw",
        "initialized",
        "interval_end_time",
        "pending_transition_time",
        "pending_transition_gate",
        "current_gate",
    ]
    logic_tpe = ProceduralLogicType.ThreePhaseCarrierPwm

    def __init__(
            self,
            mod_a_var_name: str,
            mod_b_var_name: str,
            mod_c_var_name: str,
            gate_a_mode_var_name: str,
            gate_b_mode_var_name: str,
            gate_c_mode_var_name: str,
            omega_sw_var_name: str,
            carrier_phase_var_name: str,
            name: str = "",
            mod_a_var_uid: int | None = None,
            mod_b_var_uid: int | None = None,
            mod_c_var_uid: int | None = None,
            gate_a_mode_var_uid: int | None = None,
            gate_b_mode_var_uid: int | None = None,
            gate_c_mode_var_uid: int | None = None,
            omega_sw_var_uid: int | None = None,
            carrier_phase_var_uid: int | None = None,
    ) -> None:
        """
        Build one three-phase PWM logic entry.

        :param mod_a_var_name: Phase-A modulation variable name.
        :param mod_b_var_name: Phase-B modulation variable name.
        :param mod_c_var_name: Phase-C modulation variable name.
        :param gate_a_mode_var_name: Retained phase-A gate mode name.
        :param gate_b_mode_var_name: Retained phase-B gate mode name.
        :param gate_c_mode_var_name: Retained phase-C gate mode name.
        :param omega_sw_var_name: Switching angular-frequency parameter name.
        :param carrier_phase_var_name: Carrier phase-shift parameter name.
        :param name: Logic entry name.
        :param mod_a_var_uid: Canonical UID of the phase-A modulation variable, or ``None`` to resolve it by name.
        :param mod_b_var_uid: Canonical UID of the phase-B modulation variable, or ``None`` to resolve it by name.
        :param mod_c_var_uid: Canonical UID of the phase-C modulation variable, or ``None`` to resolve it by name.
        :param gate_a_mode_var_uid: Canonical UID of the phase-A gate mode, or ``None`` to resolve it by name.
        :param gate_b_mode_var_uid: Canonical UID of the phase-B gate mode, or ``None`` to resolve it by name.
        :param gate_c_mode_var_uid: Canonical UID of the phase-C gate mode, or ``None`` to resolve it by name.
        :param omega_sw_var_uid: Canonical UID of the switching angular-frequency parameter, or ``None`` to resolve it by name.
        :param carrier_phase_var_uid: Canonical UID of the carrier phase-shift parameter, or ``None`` to resolve it by name.
        :return: None.
        """
        super().__init__(name=name)
        self.mod_a_var_name = mod_a_var_name
        self.mod_b_var_name = mod_b_var_name
        self.mod_c_var_name = mod_c_var_name
        self.gate_a_mode_var_name = gate_a_mode_var_name
        self.gate_b_mode_var_name = gate_b_mode_var_name
        self.gate_c_mode_var_name = gate_c_mode_var_name
        self.omega_sw_var_name = omega_sw_var_name
        self.carrier_phase_var_name = carrier_phase_var_name
        self.mod_a_var_uid: int | None = mod_a_var_uid
        self.mod_b_var_uid: int | None = mod_b_var_uid
        self.mod_c_var_uid: int | None = mod_c_var_uid
        self.gate_a_mode_var_uid: int | None = gate_a_mode_var_uid
        self.gate_b_mode_var_uid: int | None = gate_b_mode_var_uid
        self.gate_c_mode_var_uid: int | None = gate_c_mode_var_uid
        self.omega_sw_var_uid: int | None = omega_sw_var_uid
        self.carrier_phase_var_uid: int | None = carrier_phase_var_uid

        self.mod_a_idx = -1
        self.mod_b_idx = -1
        self.mod_c_idx = -1
        self.gate_a_idx = -1
        self.gate_b_idx = -1
        self.gate_c_idx = -1
        self.omega_sw_idx = -1
        self.carrier_phase_idx = -1
        self.last_omega_sw: float | None = None

        self.initialized = False
        self.interval_end_time: Optional[float] = None
        self.pending_transition_time = np.full(3, np.nan, dtype=float)
        self.pending_transition_gate = np.zeros(3, dtype=float)
        self.current_gate = np.zeros(3, dtype=float)

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve the variable indices and initialize the first PWM interval.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Bound EMT problem.
        :return: None.
        """
        mod_a_var: Var
        mod_b_var: Var
        mod_c_var: Var
        gate_a_var: Var
        gate_b_var: Var
        gate_c_var: Var
        omega_sw_var: Var
        carrier_phase_var: Var | None
        x0: Vec
        params0: Vec

        super().bind(problem, expression_mode)
        mod_a_var = self._find_bound_var(self.mod_a_var_uid, self.mod_a_var_name)
        mod_b_var = self._find_bound_var(self.mod_b_var_uid, self.mod_b_var_name)
        mod_c_var = self._find_bound_var(self.mod_c_var_uid, self.mod_c_var_name)
        gate_a_var = self._find_bound_var(self.gate_a_mode_var_uid, self.gate_a_mode_var_name)
        gate_b_var = self._find_bound_var(self.gate_b_mode_var_uid, self.gate_b_mode_var_name)
        gate_c_var = self._find_bound_var(self.gate_c_mode_var_uid, self.gate_c_mode_var_name)
        omega_sw_var = self._find_bound_var(self.omega_sw_var_uid, self.omega_sw_var_name)
        carrier_phase_var = self._find_bound_var_optional(self.carrier_phase_var_uid, self.carrier_phase_var_name)

        self.mod_a_idx = int(problem.get_var_idx(mod_a_var))
        self.mod_b_idx = int(problem.get_var_idx(mod_b_var))
        self.mod_c_idx = int(problem.get_var_idx(mod_c_var))
        self.gate_a_idx = int(problem.uid2idx_event_params[gate_a_var.uid])
        self.gate_b_idx = int(problem.uid2idx_event_params[gate_b_var.uid])
        self.gate_c_idx = int(problem.uid2idx_event_params[gate_c_var.uid])
        self._register_output_parameter_index(self.gate_a_idx)
        self._register_output_parameter_index(self.gate_b_idx)
        self._register_output_parameter_index(self.gate_c_idx)
        self.omega_sw_idx = int(problem.uid2idx_event_params[omega_sw_var.uid])

        if carrier_phase_var is None:
            self.carrier_phase_idx = -1
        else:
            self.carrier_phase_idx = int(problem.uid2idx_event_params[carrier_phase_var.uid])

        x0 = problem.get_x0().copy()
        params0 = problem.event_params_values

        # Binding initializes the retained gates so the very first EMT step starts from a consistent PWM state.
        self._rebuild_interval_schedule(sample_time=0.0, x=x0, params=params0)
        self._write_gate_modes(params0)
        self.initialized = True

    def _get_half_period(self, params: Vec) -> float:
        """
        Return the PWM carrier half-period.

        :param params: Runtime parameter vector.
        :return: Carrier half-period.
        """
        omega_sw: float = abs(float(params[self.omega_sw_idx]))

        if omega_sw > 1.0e-12:
            return float(np.pi / omega_sw)
        else:
            return 1.0e12

    def _get_interval_descriptor(self, sample_time: float, params: Vec) -> Tuple[float, bool]:
        """
        Return the end time and slope direction of the current carrier interval.

        :param sample_time: Accepted sample time.
        :param params: Runtime parameter vector.
        :return: Tuple ``(interval_end_time, carrier_rising)``.
        """
        omega_sw: float = float(params[self.omega_sw_idx])
        carrier_phase: float
        shifted_phase: float
        interval_index: int
        interval_start_time: float
        interval_end_time: float
        carrier_rising: bool
        half_period: float

        if abs(omega_sw) <= 1.0e-12:
            interval_end_time = sample_time + 1.0e12
            carrier_rising = True
        else:
            if self.carrier_phase_idx >= 0:
                carrier_phase = float(params[self.carrier_phase_idx])
            else:
                carrier_phase = 0.0

            half_period = self._get_half_period(params)
            shifted_phase = omega_sw * sample_time + carrier_phase + 0.5 * np.pi
            interval_index = carrier_half_interval_index(shifted_phase)
            interval_start_time = (float(interval_index) * np.pi - carrier_phase - 0.5 * np.pi) / omega_sw
            interval_end_time = interval_start_time + half_period

            if interval_index % 2 == 0:
                carrier_rising = True
            else:
                carrier_rising = False

        return float(interval_end_time), carrier_rising

    def _read_modulation_values(self, x: Vec) -> np.ndarray:
        """
        Return the accepted per-phase modulation references.

        :param x: Accepted EMT state vector.
        :return: Three-phase modulation reference vector.
        """
        modulation_values: np.ndarray = np.zeros(3, dtype=float)
        modulation_values[0] = float(x[self.mod_a_idx])
        modulation_values[1] = float(x[self.mod_b_idx])
        modulation_values[2] = float(x[self.mod_c_idx])
        return modulation_values

    def _compute_phase_schedule(
            self,
            sample_time: float,
            interval_start_time: float,
            interval_end_time: float,
            carrier_rising: bool,
            modulation_value: float,
    ) -> Tuple[float, float, float]:
        """
        Compute the current gate and the next transition of one phase.

        :param sample_time: Accepted sample time.
        :param interval_start_time: Start time of the carrier interval.
        :param interval_end_time: End time of the carrier interval.
        :param carrier_rising: ``True`` when the carrier is rising in this interval.
        :param modulation_value: Held modulation reference.
        :return: Tuple ``(gate_now, transition_time_or_nan, gate_after_transition)``.
        """
        tol: float = 1.0e-12
        clipped_value: float
        transition_time: float
        gate_now: float
        gate_after: float
        interval_width: float = interval_end_time - interval_start_time

        if modulation_value > 1.0:
            clipped_value = 1.0
        else:
            if modulation_value < -1.0:
                clipped_value = -1.0
            else:
                clipped_value = modulation_value

        if carrier_rising:
            if clipped_value <= -1.0 + tol:
                gate_now = 0.0
                transition_time = np.nan
                gate_after = 0.0
            else:
                if clipped_value >= 1.0 - tol:
                    gate_now = 1.0
                    transition_time = np.nan
                    gate_after = 1.0
                else:
                    transition_time = interval_start_time + 0.5 * (clipped_value + 1.0) * interval_width
                    gate_after = 0.0
                    if sample_time < transition_time - tol:
                        gate_now = 1.0
                    else:
                        gate_now = 0.0
                        transition_time = np.nan
        else:
            if clipped_value <= -1.0 + tol:
                gate_now = 0.0
                transition_time = np.nan
                gate_after = 0.0
            else:
                if clipped_value >= 1.0 - tol:
                    gate_now = 1.0
                    transition_time = np.nan
                    gate_after = 1.0
                else:
                    transition_time = interval_start_time + 0.5 * (1.0 - clipped_value) * interval_width
                    gate_after = 1.0
                    if sample_time < transition_time - tol:
                        gate_now = 0.0
                    else:
                        gate_now = 1.0
                        transition_time = np.nan

        return gate_now, transition_time, gate_after

    def _write_gate_modes(self, params: Vec) -> None:
        """
        Store the retained gate values into the runtime parameter vector.

        :param params: Runtime parameter vector.
        :return: None.
        """
        params[self.gate_a_idx] = self.current_gate[0]
        params[self.gate_b_idx] = self.current_gate[1]
        params[self.gate_c_idx] = self.current_gate[2]

    def _rebuild_interval_schedule(self, sample_time: float, x: Vec, params: Vec) -> None:
        """
        Recompute the PWM switching schedule for the current carrier interval.

        :param sample_time: Accepted sample time.
        :param x: Accepted EMT state vector.
        :param params: Runtime parameter vector.
        :return: None.
        """
        interval_end_time: float
        carrier_rising: bool
        interval_start_time: float
        modulation_values: np.ndarray
        phase_idx: int
        gate_now: float
        transition_time: float
        gate_after: float
        half_period: float

        interval_end_time, carrier_rising = self._get_interval_descriptor(sample_time, params)
        self.last_omega_sw = float(params[self.omega_sw_idx])
        half_period = self._get_half_period(params)
        interval_start_time = interval_end_time - half_period
        modulation_values = self._read_modulation_values(x)

        self.interval_end_time = float(interval_end_time)
        self.pending_transition_time.fill(np.nan)

        phase_idx = 0
        while phase_idx < 3:
            gate_now, transition_time, gate_after = self._compute_phase_schedule(
                sample_time=sample_time,
                interval_start_time=interval_start_time,
                interval_end_time=interval_end_time,
                carrier_rising=carrier_rising,
                modulation_value=float(modulation_values[phase_idx]),
            )
            self.current_gate[phase_idx] = gate_now
            self.pending_transition_time[phase_idx] = transition_time
            self.pending_transition_gate[phase_idx] = gate_after
            phase_idx += 1

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Return the next PWM gate transition or carrier-boundary event.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: Earliest event in the interval, if any.
        """
        candidates: List[float] = list()
        transition_idx: int = 0

        super().get_next_forced_event_time(t_prev, t_target)

        if self.interval_end_time is not None and t_prev < self.interval_end_time <= t_target:
            candidates.append(float(self.interval_end_time))
        else:
            pass

        while transition_idx < 3:
            transition_time: float = float(self.pending_transition_time[transition_idx])
            if not np.isnan(transition_time) and t_prev < transition_time <= t_target:
                candidates.append(transition_time)
            else:
                pass
            transition_idx += 1

        if len(candidates) == 0:
            return None
        else:
            return min(candidates)

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Advance the PWM gate states from the accepted modulation references.

        :param t: Current solver time.
        :param x: Accepted EMT state vector.
        :param params: Runtime parameter vector.
        :return: None.
        """
        tol: float = 1.0e-12
        # The supplied boundary time owns the gate transition. EMT interval
        # preparation defers this call until that endpoint has been accepted;
        # startup and standalone callers may still update gates immediately.
        sample_time: float = float(t)
        omega_sw_now: float = float(params[self.omega_sw_idx])
        transition_idx: int = 0

        if not self.initialized:
            self._rebuild_interval_schedule(sample_time=sample_time, x=x, params=params)
            self.initialized = True
        else:
            if self.last_omega_sw is None or abs(omega_sw_now - self.last_omega_sw) > tol:
                # Hybrid converter startup can change the effective carrier frequency from
                # zero to its nominal value.  A zero-frequency schedule has an effectively
                # infinite interval end, so it must be discarded immediately when the
                # runtime frequency changes.
                self._rebuild_interval_schedule(sample_time=sample_time, x=x, params=params)
            elif self.interval_end_time is not None and sample_time >= self.interval_end_time - tol:
                # A new carrier interval starts here, so the phase schedules are rebuilt from fresh modulation samples.
                self._rebuild_interval_schedule(sample_time=sample_time, x=x, params=params)
            else:
                while transition_idx < 3:
                    transition_time: float = float(self.pending_transition_time[transition_idx])
                    if not np.isnan(transition_time) and sample_time >= transition_time - tol:
                        # Inside the current interval, only the already scheduled edge flips the gate state.
                        self.current_gate[transition_idx] = self.pending_transition_gate[transition_idx]
                        self.pending_transition_time[transition_idx] = np.nan
                    else:
                        pass
                    transition_idx += 1

        self._write_gate_modes(params)

    def remap(self, var_mapping: VarRemap) -> "ThreePhaseCarrierPwmLogic":
        """
        Clone the PWM logic under a variable remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped PWM logic.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return ThreePhaseCarrierPwmLogic(
            mod_a_var_name=name_mapping.get(self.mod_a_var_name, self.mod_a_var_name),
            mod_b_var_name=name_mapping.get(self.mod_b_var_name, self.mod_b_var_name),
            mod_c_var_name=name_mapping.get(self.mod_c_var_name, self.mod_c_var_name),
            gate_a_mode_var_name=name_mapping.get(self.gate_a_mode_var_name, self.gate_a_mode_var_name),
            gate_b_mode_var_name=name_mapping.get(self.gate_b_mode_var_name, self.gate_b_mode_var_name),
            gate_c_mode_var_name=name_mapping.get(self.gate_c_mode_var_name, self.gate_c_mode_var_name),
            omega_sw_var_name=name_mapping.get(self.omega_sw_var_name, self.omega_sw_var_name),
            carrier_phase_var_name=name_mapping.get(self.carrier_phase_var_name, self.carrier_phase_var_name),
            name=self.name,
            mod_a_var_uid=_remap_var_uid(self.mod_a_var_uid, var_mapping),
            mod_b_var_uid=_remap_var_uid(self.mod_b_var_uid, var_mapping),
            mod_c_var_uid=_remap_var_uid(self.mod_c_var_uid, var_mapping),
            gate_a_mode_var_uid=_remap_var_uid(self.gate_a_mode_var_uid, var_mapping),
            gate_b_mode_var_uid=_remap_var_uid(self.gate_b_mode_var_uid, var_mapping),
            gate_c_mode_var_uid=_remap_var_uid(self.gate_c_mode_var_uid, var_mapping),
            omega_sw_var_uid=_remap_var_uid(self.omega_sw_var_uid, var_mapping),
            carrier_phase_var_uid=_remap_var_uid(self.carrier_phase_var_uid, var_mapping),
        )


class ThreePhaseCarrierSampledModulationLogic(ProceduralLogicBase):
    """
    Regular-sampled three-phase modulation holder using carrier half-period boundaries.

    The sampling instants intentionally follow ``ThreePhaseCarrierPwmLogic`` so a symbolic soft
    comparator can consume the same held ``m_a/m_b/m_c`` values as the procedural PWM scheduler.
    """

    __slots__ = [
        "mod_a_var_name",
        "mod_b_var_name",
        "mod_c_var_name",
        "sample_a_mode_var_name",
        "sample_b_mode_var_name",
        "sample_c_mode_var_name",
        "omega_sw_var_name",
        "carrier_phase_var_name",
        "mod_a_var_uid",
        "mod_b_var_uid",
        "mod_c_var_uid",
        "sample_a_mode_var_uid",
        "sample_b_mode_var_uid",
        "sample_c_mode_var_uid",
        "omega_sw_var_uid",
        "carrier_phase_var_uid",
        "mod_a_idx",
        "mod_b_idx",
        "mod_c_idx",
        "sample_a_idx",
        "sample_b_idx",
        "sample_c_idx",
        "omega_sw_idx",
        "carrier_phase_idx",
        "initialized",
        "interval_end_time",
    ]
    logic_tpe = ProceduralLogicType.ThreePhaseCarrierSampledModulation

    def __init__(
            self,
            mod_a_var_name: str,
            mod_b_var_name: str,
            mod_c_var_name: str,
            sample_a_mode_var_name: str,
            sample_b_mode_var_name: str,
            sample_c_mode_var_name: str,
            omega_sw_var_name: str,
            carrier_phase_var_name: str,
            name: str = "",
            mod_a_var_uid: int | None = None,
            mod_b_var_uid: int | None = None,
            mod_c_var_uid: int | None = None,
            sample_a_mode_var_uid: int | None = None,
            sample_b_mode_var_uid: int | None = None,
            sample_c_mode_var_uid: int | None = None,
            omega_sw_var_uid: int | None = None,
            carrier_phase_var_uid: int | None = None,
    ) -> None:
        """
        Build one carrier-synchronized three-phase sampled modulation holder.

        :param mod_a_var_name: Phase-A source modulation variable name.
        :param mod_b_var_name: Phase-B source modulation variable name.
        :param mod_c_var_name: Phase-C source modulation variable name.
        :param sample_a_mode_var_name: Retained phase-A sampled modulation mode name.
        :param sample_b_mode_var_name: Retained phase-B sampled modulation mode name.
        :param sample_c_mode_var_name: Retained phase-C sampled modulation mode name.
        :param omega_sw_var_name: Switching angular-frequency parameter name.
        :param carrier_phase_var_name: Carrier phase-shift parameter name.
        :param name: Logic entry name.
        :param mod_a_var_uid: Canonical UID of the phase-A modulation variable, or ``None`` to resolve it by name.
        :param mod_b_var_uid: Canonical UID of the phase-B modulation variable, or ``None`` to resolve it by name.
        :param mod_c_var_uid: Canonical UID of the phase-C modulation variable, or ``None`` to resolve it by name.
        :param sample_a_mode_var_uid: Canonical UID of the phase-A sampled modulation, or ``None`` to resolve it by name.
        :param sample_b_mode_var_uid: Canonical UID of the phase-B sampled modulation, or ``None`` to resolve it by name.
        :param sample_c_mode_var_uid: Canonical UID of the phase-C sampled modulation, or ``None`` to resolve it by name.
        :param omega_sw_var_uid: Canonical UID of the switching angular-frequency parameter, or ``None`` to resolve it by name.
        :param carrier_phase_var_uid: Canonical UID of the carrier phase-shift parameter, or ``None`` to resolve it by name.
        :return: None.
        """
        super().__init__(name=name)
        self.mod_a_var_name = mod_a_var_name
        self.mod_b_var_name = mod_b_var_name
        self.mod_c_var_name = mod_c_var_name
        self.sample_a_mode_var_name = sample_a_mode_var_name
        self.sample_b_mode_var_name = sample_b_mode_var_name
        self.sample_c_mode_var_name = sample_c_mode_var_name
        self.omega_sw_var_name = omega_sw_var_name
        self.carrier_phase_var_name = carrier_phase_var_name
        self.mod_a_var_uid: int | None = mod_a_var_uid
        self.mod_b_var_uid: int | None = mod_b_var_uid
        self.mod_c_var_uid: int | None = mod_c_var_uid
        self.sample_a_mode_var_uid: int | None = sample_a_mode_var_uid
        self.sample_b_mode_var_uid: int | None = sample_b_mode_var_uid
        self.sample_c_mode_var_uid: int | None = sample_c_mode_var_uid
        self.omega_sw_var_uid: int | None = omega_sw_var_uid
        self.carrier_phase_var_uid: int | None = carrier_phase_var_uid
        self.mod_a_idx = -1
        self.mod_b_idx = -1
        self.mod_c_idx = -1
        self.sample_a_idx = -1
        self.sample_b_idx = -1
        self.sample_c_idx = -1
        self.omega_sw_idx = -1
        self.carrier_phase_idx = -1
        self.initialized = False
        self.interval_end_time = None

    def bind(self, problem: ProceduralProblem,
             expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Resolve modulation, sampled-mode and carrier parameter indices.

        :param expression_mode: Explicit compiled or interpreted expression binding.
        :param problem: Concrete EMT problem.
        :return: None.
        """
        super().bind(problem, expression_mode)
        mod_a_var: Var = self._find_bound_var(self.mod_a_var_uid, self.mod_a_var_name)
        mod_b_var: Var = self._find_bound_var(self.mod_b_var_uid, self.mod_b_var_name)
        mod_c_var: Var = self._find_bound_var(self.mod_c_var_uid, self.mod_c_var_name)
        sample_a_var: Var = self._find_bound_var(self.sample_a_mode_var_uid, self.sample_a_mode_var_name)
        sample_b_var: Var = self._find_bound_var(self.sample_b_mode_var_uid, self.sample_b_mode_var_name)
        sample_c_var: Var = self._find_bound_var(self.sample_c_mode_var_uid, self.sample_c_mode_var_name)
        omega_sw_var: Var = self._find_bound_var(self.omega_sw_var_uid, self.omega_sw_var_name)
        carrier_phase_var: Var | None = self._find_bound_var_optional(self.carrier_phase_var_uid, self.carrier_phase_var_name)
        self.mod_a_idx = int(problem.uid2idx_vars[mod_a_var.uid])
        self.mod_b_idx = int(problem.uid2idx_vars[mod_b_var.uid])
        self.mod_c_idx = int(problem.uid2idx_vars[mod_c_var.uid])
        self.sample_a_idx = int(problem.uid2idx_event_params[sample_a_var.uid])
        self.sample_b_idx = int(problem.uid2idx_event_params[sample_b_var.uid])
        self.sample_c_idx = int(problem.uid2idx_event_params[sample_c_var.uid])
        self._register_output_parameter_index(self.sample_a_idx)
        self._register_output_parameter_index(self.sample_b_idx)
        self._register_output_parameter_index(self.sample_c_idx)
        self.omega_sw_idx = int(problem.uid2idx_event_params[omega_sw_var.uid])
        if carrier_phase_var is None:
            self.carrier_phase_idx = -1
        else:
            self.carrier_phase_idx = int(problem.uid2idx_event_params[carrier_phase_var.uid])
        self.initialized = False
        self.interval_end_time = None

    def _get_half_period(self, params: Vec) -> float:
        """
        Return the carrier half-period from the retained switching angular frequency.

        :param params: Runtime parameter vector.
        :return: Carrier half-period in seconds.
        """
        omega_sw: float = abs(float(params[self.omega_sw_idx]))
        if omega_sw > 1.0e-12:
            return float(np.pi / omega_sw)
        else:
            return 1.0e12

    def _get_interval_end_time(self, sample_time: float, params: Vec) -> float:
        """
        Return the end time of the current carrier half-period interval.

        :param sample_time: Accepted sample time.
        :param params: Runtime parameter vector.
        :return: Current interval end time.
        """
        omega_sw: float = float(params[self.omega_sw_idx])
        carrier_phase: float
        shifted_phase: float
        interval_index: int
        interval_start_time: float

        if abs(omega_sw) <= 1.0e-12:
            return sample_time + 1.0e12
        else:
            if self.carrier_phase_idx >= 0:
                carrier_phase = float(params[self.carrier_phase_idx])
            else:
                carrier_phase = 0.0
            shifted_phase = omega_sw * sample_time + carrier_phase + 0.5 * np.pi
            interval_index = carrier_half_interval_index(shifted_phase)
            interval_start_time = (float(interval_index) * np.pi - carrier_phase - 0.5 * np.pi) / omega_sw
            return float(interval_start_time + self._get_half_period(params))

    def _sample_modulation(self, x: Vec, params: Vec) -> None:
        """
        Store accepted modulation values into retained sampled runtime modes.

        :param x: Accepted EMT state vector.
        :param params: Runtime parameter vector to mutate.
        :return: None.
        """
        params[self.sample_a_idx] = float(x[self.mod_a_idx])
        params[self.sample_b_idx] = float(x[self.mod_b_idx])
        params[self.sample_c_idx] = float(x[self.mod_c_idx])

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Force a solver event at each carrier half-period boundary.

        :param t_prev: Previous accepted solver time.
        :param t_target: Nominal target time.
        :return: Next half-period boundary if it lies inside the step.
        """
        super().get_next_forced_event_time(t_prev, t_target)
        if self.interval_end_time is not None and t_prev < self.interval_end_time <= t_target:
            return float(self.interval_end_time)
        else:
            return None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Sample modulation at initialization and at carrier half-period boundaries.

        :param t: Current solver time.
        :param x: Accepted EMT state vector.
        :param params: Runtime parameter vector to mutate.
        :return: None.
        """
        # The sampled values come from accepted ``x``; the interval clock must
        # nevertheless advance at the boundary currently being prepared.
        sample_time: float = float(t)
        if not self.initialized:
            self._sample_modulation(x=x, params=params)
            self.interval_end_time = self._get_interval_end_time(sample_time=sample_time, params=params)
            self.initialized = True
        else:
            if self.interval_end_time is not None and self.interval_end_time > 1.0e11 and abs(float(params[self.omega_sw_idx])) > 1.0e-12:
                self._sample_modulation(x=x, params=params)
                self.interval_end_time = self._get_interval_end_time(sample_time=sample_time, params=params)
            elif self.interval_end_time is not None and sample_time + 1.0e-12 >= self.interval_end_time:
                self._sample_modulation(x=x, params=params)
                self.interval_end_time = self._get_interval_end_time(sample_time=sample_time, params=params)
            else:
                pass

    def remap(self, var_mapping: VarRemap) -> "ThreePhaseCarrierSampledModulationLogic":
        """
        Clone this logic under a variable-name remapping.

        :param var_mapping: Variable substitution map.
        :return: Remapped sampled-modulation logic.
        """
        name_mapping: Dict[str, str] = _build_name_mapping(var_mapping)
        return ThreePhaseCarrierSampledModulationLogic(
            mod_a_var_name=name_mapping.get(self.mod_a_var_name, self.mod_a_var_name),
            mod_b_var_name=name_mapping.get(self.mod_b_var_name, self.mod_b_var_name),
            mod_c_var_name=name_mapping.get(self.mod_c_var_name, self.mod_c_var_name),
            sample_a_mode_var_name=name_mapping.get(self.sample_a_mode_var_name, self.sample_a_mode_var_name),
            sample_b_mode_var_name=name_mapping.get(self.sample_b_mode_var_name, self.sample_b_mode_var_name),
            sample_c_mode_var_name=name_mapping.get(self.sample_c_mode_var_name, self.sample_c_mode_var_name),
            omega_sw_var_name=name_mapping.get(self.omega_sw_var_name, self.omega_sw_var_name),
            carrier_phase_var_name=name_mapping.get(self.carrier_phase_var_name, self.carrier_phase_var_name),
            name=self.name,
            mod_a_var_uid=_remap_var_uid(self.mod_a_var_uid, var_mapping),
            mod_b_var_uid=_remap_var_uid(self.mod_b_var_uid, var_mapping),
            mod_c_var_uid=_remap_var_uid(self.mod_c_var_uid, var_mapping),
            sample_a_mode_var_uid=_remap_var_uid(self.sample_a_mode_var_uid, var_mapping),
            sample_b_mode_var_uid=_remap_var_uid(self.sample_b_mode_var_uid, var_mapping),
            sample_c_mode_var_uid=_remap_var_uid(self.sample_c_mode_var_uid, var_mapping),
            omega_sw_var_uid=_remap_var_uid(self.omega_sw_var_uid, var_mapping),
            carrier_phase_var_uid=_remap_var_uid(self.carrier_phase_var_uid, var_mapping),
        )


class IeeeCigreDllSignalBinding:
    """Stable connection between one ABI signal element and one symbolic variable."""

    __slots__ = ("is_input", "port_ordinal", "element_ordinal", "_variable")

    def __init__(self,
                 is_input: bool,
                 port_ordinal: int,
                 element_ordinal: int,
                 variable: Var) -> None:
        """Create one signal-element connection.

        :param is_input: ``True`` for an input port and ``False`` for an output port.
        :param port_ordinal: Zero-based stable port ordinal from ModelInfo.
        :param element_ordinal: Zero-based element ordinal inside the signal width.
        :param variable: Live symbolic variable connected to the ABI signal element.
        :return: None.
        """
        if not isinstance(variable, Var):
            raise TypeError("IEEE/CIGRE signal binding variable must be a Var")
        else:
            pass
        if port_ordinal < 0 or element_ordinal < 0:
            raise ValueError("IEEE/CIGRE signal binding ordinals must be nonnegative")
        else:
            pass
        self.is_input: bool = is_input
        self.port_ordinal: int = port_ordinal
        self.element_ordinal: int = element_ordinal
        self._variable: Var = variable

    def get_variable(self) -> Var:
        """Return the live variable connected to this ABI signal element.

        :return: Canonical symbolic variable owned by the controller block.
        """
        return self._variable


class IeeeCigreDllParameterOverride:
    """Typed per-instance override for one manufacturer parameter ordinal."""

    __slots__ = ("parameter_ordinal", "data_type", "fixed_value", "value")

    def __init__(self,
                 parameter_ordinal: int,
                 data_type: int,
                 fixed_value: bool,
                 value: int | float | str) -> None:
        """Create one typed parameter override.

        :param parameter_ordinal: Zero-based stable parameter ordinal.
        :param data_type: Exact official IEEE/CIGRE primitive type number.
        :param fixed_value: Exact manufacturer FixedValue declaration.
        :param value: Typed override value.
        :return: None.
        """
        if parameter_ordinal < 0 or data_type < 1 or data_type > 10:
            raise ValueError("IEEE/CIGRE parameter override ordinal or data type is invalid")
        else:
            pass
        if isinstance(value, str):
            encoded: bytes = value.encode("utf-8", errors="strict")
            if "\x00" in value or len(encoded) > 16 * 1024:
                raise ValueError("IEEE/CIGRE string override must be NUL-free and at most 16 KiB")
            else:
                pass
        else:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if isinstance(value, float) and not math.isfinite(value):
                    raise ValueError("IEEE/CIGRE numeric override must be finite")
                else:
                    pass
            else:
                raise TypeError("IEEE/CIGRE parameter override must be int, float or str")
        self.parameter_ordinal: int = parameter_ordinal
        self.data_type: int = data_type
        self.fixed_value: bool = fixed_value
        self.value: int | float | str = value


class ManufacturerNativeRebindPlan:
    """Transient, complete replacement plan for one consumer Block hierarchy."""

    __slots__ = (
        "consumer_idtag", "source_provider_idtag", "destination_provider_idtag",
        "source_model_info_sha256", "destination_model_info_sha256",
        "source_occurrence_fingerprints", "replacement_signal_records",
        "replacement_override_records",
    )

    def __init__(
            self,
            consumer_idtag: str,
            source_provider_idtag: str,
            destination_provider_idtag: str,
            source_model_info_sha256: str,
            destination_model_info_sha256: str,
            source_occurrence_fingerprints: Tuple[str, ...],
            replacement_signal_records: Tuple[
                Tuple[Tuple[bool, int, int, str, int], ...], ...
            ],
            replacement_override_records: Tuple[
                Tuple[Tuple[int, int, bool, int | float | str], ...], ...
            ],
    ) -> None:
        """Store an IO-validated plan without retaining decoded ModelInfo.

        :param consumer_idtag: Stable template identity to be rebound.
        :param source_provider_idtag: Current provider identity.
        :param destination_provider_idtag: Replacement provider identity.
        :param source_model_info_sha256: Current canonical metadata digest.
        :param destination_model_info_sha256: Replacement metadata digest.
        :param source_occurrence_fingerprints: Canonical precondition per occurrence.
        :param replacement_signal_records: Complete primitive signal replacements.
        :param replacement_override_records: Complete primitive override replacements.
        :return: None.
        """
        occurrence_count: int = len(source_occurrence_fingerprints)
        if (
                len(consumer_idtag) == 0
                or len(source_provider_idtag) == 0
                or len(destination_provider_idtag) == 0
                or occurrence_count == 0
        ):
            raise ValueError("Manufacturer native rebind plan identities are incomplete")
        else:
            pass
        if (
                len(source_model_info_sha256) != 64
                or len(destination_model_info_sha256) != 64
        ):
            raise ValueError("Manufacturer native rebind plan digests are invalid")
        else:
            pass
        if (
                len(replacement_signal_records) != occurrence_count
                or len(replacement_override_records) != occurrence_count
        ):
            raise ValueError("Manufacturer native rebind plan occurrence counts differ")
        else:
            pass
        self.consumer_idtag: str = consumer_idtag
        self.source_provider_idtag: str = source_provider_idtag
        self.destination_provider_idtag: str = destination_provider_idtag
        self.source_model_info_sha256: str = source_model_info_sha256.lower()
        self.destination_model_info_sha256: str = destination_model_info_sha256.lower()
        self.source_occurrence_fingerprints: Tuple[str, ...] = (
            source_occurrence_fingerprints
        )
        self.replacement_signal_records: Tuple[
            Tuple[Tuple[bool, int, int, str, int], ...], ...
        ] = replacement_signal_records
        self.replacement_override_records: Tuple[
            Tuple[Tuple[int, int, bool, int | float | str], ...], ...
        ] = replacement_override_records


class ManufacturerNativeControllerLogic(ProceduralLogicBase):
    """Declarative Block reference to one manufacturer native model provider."""

    __slots__ = ("provider_idtag", "model_info_sha256", "signal_bindings", "parameter_overrides")
    logic_tpe = ProceduralLogicType.ManufacturerNativeController

    def __init__(self,
                 provider_idtag: str,
                 model_info_sha256: str,
                 signal_bindings: Tuple[IeeeCigreDllSignalBinding, ...],
                 parameter_overrides: Tuple[IeeeCigreDllParameterOverride, ...],
                 name: str = "") -> None:
        """Create one provider binding without duplicating ModelInfo.

        :param provider_idtag: Stable provider identity owned by Assets.
        :param model_info_sha256: Expected canonical metadata digest.
        :param signal_bindings: Ordered signal-element graph connections.
        :param parameter_overrides: Ordered typed instance overrides.
        :param name: Optional display name.
        :return: None.
        """
        super().__init__(name=name)
        normalized_digest: str = model_info_sha256.lower()
        if len(provider_idtag) == 0:
            raise ValueError("Manufacturer native provider idtag cannot be empty")
        else:
            pass
        if len(normalized_digest) != 64 or any(char not in "0123456789abcdef" for char in normalized_digest):
            raise ValueError("Manufacturer native ModelInfo digest is invalid")
        else:
            pass
        self.provider_idtag: str = provider_idtag
        self.model_info_sha256: str = normalized_digest
        self.signal_bindings: Tuple[IeeeCigreDllSignalBinding, ...] = signal_bindings
        self.parameter_overrides: Tuple[IeeeCigreDllParameterOverride, ...] = parameter_overrides

    def to_data(self) -> ProceduralLogicData:
        """Serialize the provider binding as versioned declarative data.

        :return: Serialized provider binding without ModelInfo duplication.
        """
        signal_data: List[object] = list()
        signal_binding: IeeeCigreDllSignalBinding
        for signal_binding in self.signal_bindings:
            variable: Var = signal_binding.get_variable()
            signal_data.append([
                signal_binding.is_input,
                signal_binding.port_ordinal,
                signal_binding.element_ordinal,
                variable.name,
                variable.non_mutable_uid,
            ])
        override_data: List[object] = list()
        parameter_override: IeeeCigreDllParameterOverride
        for parameter_override in self.parameter_overrides:
            override_data.append([
                parameter_override.parameter_ordinal,
                parameter_override.data_type,
                parameter_override.fixed_value,
                parameter_override.value,
            ])
        return {
            "logic_type": self.logic_tpe.value,
            "name": self.name,
            "provider_idtag": self.provider_idtag,
            "model_info_sha256": self.model_info_sha256,
            "signal_bindings": signal_data,
            "parameter_overrides": override_data,
        }

    def remap(self, var_mapping: VarRemap) -> "ManufacturerNativeControllerLogic":
        """Clone the binding under the Block variable substitution map.

        :param var_mapping: Symbolic variable replacement map.
        :return: Remapped provider binding preserving provider identity and ordinals.
        """
        remapped_bindings: List[IeeeCigreDllSignalBinding] = list()
        binding: IeeeCigreDllSignalBinding
        for binding in self.signal_bindings:
            source_variable: Var = binding.get_variable()
            replacement_expr: Expr | None = var_mapping.get(source_variable, None)
            if isinstance(replacement_expr, Var):
                remapped_variable: Var = replacement_expr
            else:
                # A live binding already observes UID and name changes on the
                # same object. Only an explicit object replacement needs the
                # symbolic mapping; otherwise retain the canonical reference.
                remapped_variable = source_variable
            remapped_bindings.append(IeeeCigreDllSignalBinding(
                is_input=binding.is_input,
                port_ordinal=binding.port_ordinal,
                element_ordinal=binding.element_ordinal,
                variable=remapped_variable,
            ))
        return ManufacturerNativeControllerLogic(
            provider_idtag=self.provider_idtag,
            model_info_sha256=self.model_info_sha256,
            signal_bindings=tuple(remapped_bindings),
            parameter_overrides=self.parameter_overrides,
            name=self.name,
        )

    def remap_with_structural_vars(
            self,
            var_mapping: VarRemap,
            structural_var_mapping: Dict[int, Var],
    ) -> "ManufacturerNativeControllerLogic":
        """Clone native bindings through stable variable identities.

        :param var_mapping: Symbolic mapping retained for the common procedural contract.
        :param structural_var_mapping: Stable source identities mapped to cloned variables.
        :return: Remapped provider binding pointing to the cloned block variables.
        """
        _unused: VarRemap = var_mapping
        remapped_bindings: List[IeeeCigreDllSignalBinding] = list()
        binding: IeeeCigreDllSignalBinding
        for binding in self.signal_bindings:
            source_variable: Var = binding.get_variable()
            remapped_variable: Var | None = structural_var_mapping.get(
                source_variable.non_mutable_uid,
                None,
            )
            if remapped_variable is None:
                raise ValueError("IEEE/CIGRE signal binding lost its structural variable during remap")
            else:
                remapped_bindings.append(IeeeCigreDllSignalBinding(
                    is_input=binding.is_input,
                    port_ordinal=binding.port_ordinal,
                    element_ordinal=binding.element_ordinal,
                    variable=remapped_variable,
                ))
        return ManufacturerNativeControllerLogic(
            provider_idtag=self.provider_idtag,
            model_info_sha256=self.model_info_sha256,
            signal_bindings=tuple(remapped_bindings),
            parameter_overrides=self.parameter_overrides,
            name=self.name,
        )

class CompiledProceduralBoundaryPlan:
    """Own one fused procedural kernel and its fixed-size retained state."""

    __slots__ = [
        "_kernel",
        "_fixed_values",
        "_initial_memory",
        "_memory",
        "_pickup_pending_offsets",
        "_sample_time",
        "_logic_error_names",
    ]

    def __init__(
            self,
            kernel: Callable[..., int],
            fixed_values: np.ndarray,
            initial_memory: np.ndarray,
            pickup_pending_offsets: Tuple[Tuple[int, int], ...],
            logic_error_names: Tuple[str, ...],
    ) -> None:
        """Store a compiled model-specific update plan.

        :param kernel: Eagerly compiled fused update function.
        :param fixed_values: Problem-local immutable parameter values.
        :param initial_memory: Initial retained state for every compiled entry.
        :param pickup_pending_offsets: Memory slots containing pending relay times.
        :param logic_error_names: User-facing names keyed by source logic order.
        :return: None.
        """
        self._kernel: Callable[..., int] = kernel
        self._fixed_values: np.ndarray = fixed_values
        self._initial_memory: np.ndarray = initial_memory
        self._memory: np.ndarray = initial_memory.copy()
        self._pickup_pending_offsets: Tuple[Tuple[int, int], ...] = pickup_pending_offsets
        self._sample_time: float | None = None
        self._logic_error_names: Tuple[str, ...] = logic_error_names

    def reset(self) -> None:
        """Restore the retained state used at the beginning of a simulation.

        :return: None.
        """
        self._memory[:] = self._initial_memory
        self._sample_time = None

    def update(self, target_time: float, states: Vec, runtime_values: Vec) -> None:
        """Execute the entire ordered procedural update with one Python call.

        :param target_time: Current solver boundary time.
        :param states: Accepted state and algebraic vector.
        :param runtime_values: Mutable runtime-parameter vector.
        :return: None.
        """
        if self._sample_time is None:
            sample_time: float = target_time
        else:
            sample_time = self._sample_time

        error_index: int = int(self._kernel(
            states,
            runtime_values,
            self._fixed_values,
            sample_time,
            target_time,
            self._memory,
        ))
        if error_index > 0:
            logic_name: str = self._logic_error_names[error_index - 1]
            raise ValueError(
                f"flipflop '{logic_name}' cannot initialize with set=1 and reset=1"
            )
        else:
            pass

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> float | None:
        """Return the earliest compiled relay event inside one solver step.

        :param t_prev: Previous accepted solver time.
        :param t_target: Nominal target solver time.
        :return: Earliest pending relay event, if any.
        """
        # Procedural timers arm from the previous accepted boundary.
        self._sample_time = float(t_prev)
        next_time: float | None = None
        pickup_offset: int
        drop_offset: int
        for pickup_offset, drop_offset in self._pickup_pending_offsets:
            pickup_time: float = float(self._memory[pickup_offset])
            drop_time: float = float(self._memory[drop_offset])
            if not np.isnan(pickup_time) and t_prev < pickup_time <= t_target:
                if next_time is None or pickup_time < next_time:
                    next_time = pickup_time
                else:
                    pass
            else:
                pass
            if not np.isnan(drop_time) and t_prev < drop_time <= t_target:
                if next_time is None or drop_time < next_time:
                    next_time = drop_time
                else:
                    pass
            else:
                pass
        return next_time


def _append_gradient_limiter_source(
        source_lines: List[str],
        logic: GradientLimiterLogic,
        logic_index: int,
        memory_offset: int,
        compiler: ProceduralExpressionCompiler,
) -> int:
    """Append one gradient-limiter operation to a fused kernel.

    :param source_lines: Generated source accumulated in execution order.
    :param logic: Bound gradient limiter.
    :param logic_index: Stable source-logic ordinal.
    :param memory_offset: First free retained-memory slot.
    :param compiler: Problem-local symbolic renderer.
    :return: First free retained-memory slot after this operation.
    """
    suffix: str = str(logic_index)
    source_lines.extend([
        f"    source_{suffix} = float({compiler.render(_value_expr(logic.source_expr))})",
        f"    lower_rate_{suffix} = float({compiler.render(_value_expr(logic.lower_rate_expr))})",
        f"    upper_rate_{suffix} = float({compiler.render(_value_expr(logic.upper_rate_expr))})",
        f"    if memory[{memory_offset}] < 0.5:",
        f"        memory[{memory_offset + 1}] = sample_time",
        f"        memory[{memory_offset + 2}] = source_{suffix}",
        f"        memory[{memory_offset}] = 1.0",
        "    else:",
        f"        dt_{suffix} = max(0.0, sample_time - memory[{memory_offset + 1}])",
        f"        lower_bound_{suffix} = memory[{memory_offset + 2}] + lower_rate_{suffix} * dt_{suffix}",
        f"        upper_bound_{suffix} = memory[{memory_offset + 2}] + upper_rate_{suffix} * dt_{suffix}",
        f"        if lower_bound_{suffix} > upper_bound_{suffix}:",
        f"            swap_{suffix} = lower_bound_{suffix}",
        f"            lower_bound_{suffix} = upper_bound_{suffix}",
        f"            upper_bound_{suffix} = swap_{suffix}",
        f"        memory[{memory_offset + 2}] = min(max(source_{suffix}, lower_bound_{suffix}), upper_bound_{suffix})",
        f"        memory[{memory_offset + 1}] = sample_time",
        f"    runtime_values[{logic.output_idx}] = memory[{memory_offset + 2}]",
    ])
    return memory_offset + 3


def _append_flip_flop_source(
        source_lines: List[str],
        logic: FlipFlopLogic,
        logic_index: int,
        memory_offset: int,
        compiler: ProceduralExpressionCompiler,
) -> int:
    """Append one set/reset latch to a fused kernel.

    :param source_lines: Generated source accumulated in execution order.
    :param logic: Bound set/reset latch.
    :param logic_index: Stable source-logic ordinal and error code basis.
    :param memory_offset: First free retained-memory slot.
    :param compiler: Problem-local symbolic renderer.
    :return: First free retained-memory slot after this operation.
    """
    suffix: str = str(logic_index)
    source_lines.extend([
        f"    set_on_{suffix} = float({compiler.render(_bool_expr(logic.set_expr))}) > 0.5",
        f"    reset_on_{suffix} = float({compiler.render(_bool_expr(logic.reset_expr))}) > 0.5",
        f"    if memory[{memory_offset}] < 0.5:",
        f"        if set_on_{suffix} and reset_on_{suffix}:",
        f"            return {logic_index + 1}",
        f"        memory[{memory_offset + 1}] = 1.0 if set_on_{suffix} else 0.0",
        f"        memory[{memory_offset}] = 1.0",
        f"    elif set_on_{suffix} and not reset_on_{suffix}:",
        f"        memory[{memory_offset + 1}] = 1.0",
        f"    elif not set_on_{suffix} and reset_on_{suffix}:",
        f"        memory[{memory_offset + 1}] = 0.0",
        "    else:",
        "        pass",
        f"    runtime_values[{logic.output_idx}] = memory[{memory_offset + 1}]",
    ])
    return memory_offset + 2


def _append_pickup_dropoff_source(
        source_lines: List[str],
        logic: PickupDropoffLogic,
        logic_index: int,
        memory_offset: int,
        compiler: ProceduralExpressionCompiler,
) -> int:
    """Append one delayed relay state machine to a fused kernel.

    :param source_lines: Generated source accumulated in execution order.
    :param logic: Bound delayed pickup/dropoff relay.
    :param logic_index: Stable source-logic ordinal.
    :param memory_offset: First free retained-memory slot.
    :param compiler: Problem-local symbolic renderer.
    :return: First free retained-memory slot after this operation.
    """
    suffix: str = str(logic_index)
    initialized: int = memory_offset
    state: int = memory_offset + 1
    pickup_started: int = memory_offset + 2
    drop_started: int = memory_offset + 3
    pending_pickup: int = memory_offset + 4
    pending_drop: int = memory_offset + 5
    pickup_delay_code: str = compiler.render(_value_expr(logic.pickup_delay_expr))
    drop_delay_code: str = compiler.render(_value_expr(logic.drop_delay_expr))
    source_lines.extend([
        f"    bool_on_{suffix} = float({compiler.render(_bool_expr(logic.bool_expr))}) > 0.5",
        f"    if memory[{initialized}] < 0.5:",
        f"        memory[{initialized}] = 1.0",
        f"        memory[{state}] = 1.0 if runtime_values[{logic.output_idx}] > 0.5 else 0.0",
        f"        if bool_on_{suffix}:",
        f"            pickup_delay_{suffix} = max(0.0, float({pickup_delay_code}))",
        f"            if pickup_delay_{suffix} <= 1.0e-15:",
        f"                memory[{state}] = 1.0",
        "            else:",
        f"                memory[{pickup_started}] = sample_time",
        f"                memory[{pending_pickup}] = sample_time + pickup_delay_{suffix}",
        "        else:",
        "            pass",
        "    else:",
        "        pass",
        f"    if memory[{state}] < 0.5:",
        f"        memory[{drop_started}] = np.nan",
        f"        memory[{pending_drop}] = np.nan",
        f"        if bool_on_{suffix}:",
        f"            if np.isnan(memory[{pickup_started}]):",
        f"                memory[{pickup_started}] = sample_time",
        "            else:",
        "                pass",
        f"            memory[{pending_pickup}] = memory[{pickup_started}] + max(0.0, float({pickup_delay_code}))",
        "        else:",
        f"            memory[{pickup_started}] = np.nan",
        f"            memory[{pending_pickup}] = np.nan",
        f"        if not np.isnan(memory[{pending_pickup}]) and target_time >= memory[{pending_pickup}] - 1.0e-15:",
        f"            memory[{state}] = 1.0",
        f"            memory[{pickup_started}] = np.nan",
        f"            memory[{pending_pickup}] = np.nan",
        "        else:",
        "            pass",
        "    else:",
        f"        memory[{pickup_started}] = np.nan",
        f"        memory[{pending_pickup}] = np.nan",
        f"        if not bool_on_{suffix}:",
        f"            if np.isnan(memory[{drop_started}]):",
        f"                memory[{drop_started}] = sample_time",
        "            else:",
        "                pass",
        f"            memory[{pending_drop}] = memory[{drop_started}] + max(0.0, float({drop_delay_code}))",
        "        else:",
        f"            memory[{drop_started}] = np.nan",
        f"            memory[{pending_drop}] = np.nan",
        f"        if not np.isnan(memory[{pending_drop}]) and target_time >= memory[{pending_drop}] - 1.0e-15:",
        f"            memory[{state}] = 0.0",
        f"            memory[{drop_started}] = np.nan",
        f"            memory[{pending_drop}] = np.nan",
        "        else:",
        "            pass",
        f"    runtime_values[{logic.output_idx}] = memory[{state}]",
    ])
    return memory_offset + 6


def _append_valve_state_source(
        source_lines: List[str],
        logic: ValveStateLogic,
        logic_index: int,
) -> None:
    """Append one retained EMT valve transition to a fused kernel.

    :param source_lines: Generated source accumulated in execution order.
    :param logic: Bound valve-state entry.
    :param logic_index: Stable source-logic ordinal.
    :return: None.
    """
    suffix: str = str(logic_index)
    source_lines.extend([
        f"    raw_mode_{suffix} = runtime_values[{logic.mode_idx}]",
        f"    old_mode_{suffix} = 1.0 if raw_mode_{suffix} > 0.5 else (-1.0 if raw_mode_{suffix} < -0.5 else 0.0)",
        f"    valve_type_{suffix} = runtime_values[{logic.valve_type_idx}]",
        f"    gate_{suffix} = runtime_values[{logic.gate_idx}] > 0.5",
        f"    antiparallel_{suffix} = runtime_values[{logic.antiparallel_idx}] > 0.5",
        f"    voltage_eps_{suffix} = abs(runtime_values[{logic.voltage_eps_idx}])",
        f"    current_eps_{suffix} = abs(runtime_values[{logic.current_eps_idx}])",
        f"    voltage_{suffix} = states[{logic.valve_voltage_idx}]",
        f"    current_{suffix} = states[{logic.valve_current_idx}]",
        f"    new_mode_{suffix} = 0.0",
        f"    if valve_type_{suffix} < 0.5:",
        f"        if voltage_{suffix} > voltage_eps_{suffix} or (old_mode_{suffix} > 0.5 and current_{suffix} > -current_eps_{suffix}):",
        f"            new_mode_{suffix} = 1.0",
        f"        elif antiparallel_{suffix} and (voltage_{suffix} < -voltage_eps_{suffix} or (old_mode_{suffix} < -0.5 and current_{suffix} < current_eps_{suffix})):",
        f"            new_mode_{suffix} = -1.0",
        "        else:",
        "            pass",
        f"    elif valve_type_{suffix} < 1.5:",
        f"        if gate_{suffix} and (voltage_{suffix} > -voltage_eps_{suffix} or (old_mode_{suffix} > 0.5 and current_{suffix} > -current_eps_{suffix})):",
        f"            new_mode_{suffix} = 1.0",
        f"        elif antiparallel_{suffix} and (voltage_{suffix} < -voltage_eps_{suffix} or (old_mode_{suffix} < -0.5 and current_{suffix} < current_eps_{suffix})):",
        f"            new_mode_{suffix} = -1.0",
        "        else:",
        "            pass",
        "    else:",
        f"        if (old_mode_{suffix} > 0.5 and current_{suffix} > current_eps_{suffix} and voltage_{suffix} > -voltage_eps_{suffix}) or (gate_{suffix} and voltage_{suffix} > -voltage_eps_{suffix}):",
        f"            new_mode_{suffix} = 1.0",
        f"        elif antiparallel_{suffix} and (voltage_{suffix} < -voltage_eps_{suffix} or (old_mode_{suffix} < -0.5 and current_{suffix} < current_eps_{suffix})):",
        f"            new_mode_{suffix} = -1.0",
        "        else:",
        "            pass",
        f"    runtime_values[{logic.mode_idx}] = new_mode_{suffix}",
    ])


def build_compiled_procedural_boundary_plan(
        problem: ProceduralProblem,
        logic_entries: List[ProceduralLogicBase],
) -> CompiledProceduralBoundaryPlan | None:
    """Build one model-specific kernel when every entry has fused support.

    The all-or-nothing fallback preserves declaration order: a mixed model never
    runs some entries in a compiled batch and others through Python around it.

    :param problem: Bound runtime problem.
    :param logic_entries: Bound procedural declarations in execution order.
    :return: Compiled plan, or ``None`` when the model requires the fallback path.
    """
    if len(logic_entries) == 0:
        return None
    else:
        pass

    logic: ProceduralLogicBase
    for logic in logic_entries:
        if isinstance(logic, (SampledValueLogic, GradientLimiterLogic, FlipFlopLogic, PickupDropoffLogic, ValveStateLogic)):
            pass
        else:
            return None

    compiler: ProceduralExpressionCompiler = problem.get_procedural_expression_compiler()
    source_lines: List[str] = [
        "def procedural_boundary_update(states, runtime_values, fixed_values, sample_time, target_time, memory):"
    ]
    initial_memory_values: List[float] = list()
    pickup_pending_offsets: List[Tuple[int, int]] = list()
    logic_error_names: List[str] = list()
    memory_offset: int = 0
    logic_index: int

    # Emit operations in declaration order because later entries may read earlier outputs.
    for logic_index, logic in enumerate(logic_entries):
        if isinstance(logic, FlipFlopLogic) and len(logic.name) == 0:
            logic_error_names.append(logic.output_var_name)
        else:
            logic_error_names.append(logic.name)
        if isinstance(logic, SampledValueLogic):
            if logic.retain_until_accepted:
                pass
            else:
                source_lines.append(
                    f"    runtime_values[{logic.output_idx}] = float({compiler.render(_value_expr(logic.source_expr))})"
                )
        elif isinstance(logic, GradientLimiterLogic):
            initial_memory_values.extend([0.0, np.nan, 0.0])
            memory_offset = _append_gradient_limiter_source(
                source_lines=source_lines,
                logic=logic,
                logic_index=logic_index,
                memory_offset=memory_offset,
                compiler=compiler,
            )
        elif isinstance(logic, FlipFlopLogic):
            initial_memory_values.extend([0.0, 0.0])
            memory_offset = _append_flip_flop_source(
                source_lines=source_lines,
                logic=logic,
                logic_index=logic_index,
                memory_offset=memory_offset,
                compiler=compiler,
            )
        elif isinstance(logic, PickupDropoffLogic):
            initial_memory_values.extend([0.0, 0.0, np.nan, np.nan, np.nan, np.nan])
            pickup_pending_offsets.append((memory_offset + 4, memory_offset + 5))
            memory_offset = _append_pickup_dropoff_source(
                source_lines=source_lines,
                logic=logic,
                logic_index=logic_index,
                memory_offset=memory_offset,
                compiler=compiler,
            )
        elif isinstance(logic, ValveStateLogic):
            _append_valve_state_source(
                source_lines=source_lines,
                logic=logic,
                logic_index=logic_index,
            )
        else:
            return None

    source_lines.append("    return 0")
    kernel: Callable[..., int] = compiler.compile_boundary_kernel("\n".join(source_lines))
    initial_memory: np.ndarray = np.asarray(initial_memory_values, dtype=np.float64)
    return CompiledProceduralBoundaryPlan(
        kernel=kernel,
        fixed_values=compiler.fixed_values,
        initial_memory=initial_memory,
        pickup_pending_offsets=tuple(pickup_pending_offsets),
        logic_error_names=tuple(logic_error_names),
    )


class BlockProceduralLogicUpdater(BoundaryUpdateWrapper):
    """
    Boundary updater that delegates runtime decisions to block-attached procedural logic entries.
    """

    __slots__ = [
        "problem",
        "logic_entries",
        "runtime_session",
        "model_mode",
        "runtime_initialized",
        "_output_parameter_indices",
        "_compiled_plan",
        "_expression_mode",
        "_preparing_interval",
        "_pwm_pending_commit",
        "_event_indicators",
        "_indicator_owners",
        "_indicator_compiler",
        "_pending_event_time",
    ]

    def __init__(self,
                 problem: ProceduralProblem,
                 logic_entries: List[ProceduralLogicBase],
                 runtime_session: ManufacturerNativeRuntimeSessionProtocol | None = None,
                 model_mode: int | None = None,
                 expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled) -> None:
        """
        Bind all procedural logic entries to one RMS or EMT problem.

        :param problem: Bound EMT problem.
        :param logic_entries: Procedural logic entries attached to the root block.
        :param runtime_session: Optional driver-owned manufacturer-native session.
        :param expression_mode: Solver-selected procedural expression execution mode.
        :param model_mode: Exact IEEE/CIGRE RMS or EMT mode number.
        :return: None
        """
        self.problem: ProceduralProblem = problem
        self._expression_mode: ProceduralExpressionMode = expression_mode
        self.logic_entries: List[ProceduralLogicBase] = logic_entries
        self.runtime_session: ManufacturerNativeRuntimeSessionProtocol | None = runtime_session
        self.model_mode: int | None = model_mode
        self.runtime_initialized: bool = False
        self._preparing_interval: bool = False
        self._pwm_pending_commit: bool = False
        # Compiled threshold distances of the conditions read by the entries.
        self._event_indicators: List[Callable[..., float]] = list()
        # Entries reading each indicator, asked whether a crossing would move them.
        self._indicator_owners: List[List[ProceduralLogicBase]] = list()
        self._indicator_compiler: ProceduralExpressionCompiler | None = None
        # Step boundary placed just past the earliest located indicator sign change.
        self._pending_event_time: float | None = None
        self._output_parameter_indices: set[int] = set()
        if self.runtime_session is not None:
            if self.model_mode is None:
                raise ValueError("Native runtime session requires an exact model mode")
            else:
                self.runtime_session.preflight(problem, self.logic_entries, self.model_mode)
        else:
            pass

        fused_candidate: bool = self.runtime_session is None and len(self.logic_entries) > 0
        logic: ProceduralLogicBase
        for logic in self.logic_entries:
            if isinstance(logic, (SampledValueLogic, GradientLimiterLogic, FlipFlopLogic, PickupDropoffLogic, ValveStateLogic)):
                pass
            else:
                fused_candidate = False

        # Fused kernels own expression execution; binding only resolves their indexes.
        binding_mode: ProceduralExpressionMode = expression_mode
        if fused_candidate and expression_mode == ProceduralExpressionMode.Compiled:
            binding_mode = ProceduralExpressionMode.Interpreted
        else:
            pass
        # One index of the block tree serves every entry of this binding.
        var_index: _ProceduralVarIndex = _ProceduralVarIndex(block=problem.sys_block)
        for logic in self.logic_entries:
            logic._bind_with_var_index(problem, binding_mode, var_index)

        # Every threshold comparison an entry reacts to is an event indicator: the
        # entry's conditions can only change where one of them changes sign.
        # Clock comparisons are excluded, the clock boundaries already place them.
        # The updater compiles its own kernels: an entry's compiled expressions are
        # reset whenever another updater binds the same entry.
        indicator_index_by_code: Dict[str, int] = dict()
        for logic in self.logic_entries:
            condition: Expr | Comparison
            for condition in logic.get_condition_exprs():
                comparison_args: List[Expr] = list()
                _collect_comparison_args(logic._get_normalized_expr(condition), var_index.comparison_args_by_uid,
                                         comparison_args)
                comparison_arg: Expr
                for comparison_arg in comparison_args:
                    reads_clock: bool = False
                    arg_var: Var
                    for arg_var in comparison_arg.get_vars():
                        if arg_var.name == "glob_time" or arg_var.uid == problem.glob_time.uid:
                            reads_clock = True
                        else:
                            pass
                    if reads_clock:
                        pass
                    else:
                        if self._indicator_compiler is None:
                            self._indicator_compiler = problem.get_procedural_expression_compiler()
                        else:
                            pass
                        indicator_code: str = self._indicator_compiler.render(comparison_arg)
                        known_index: int | None = indicator_index_by_code.get(indicator_code, None)
                        if known_index is None:
                            indicator_index_by_code[indicator_code] = len(self._event_indicators)
                            self._event_indicators.append(self._indicator_compiler.compile(comparison_arg))
                            self._indicator_owners.append([logic])
                        elif logic in self._indicator_owners[known_index]:
                            pass
                        else:
                            self._indicator_owners[known_index].append(logic)

        self._refresh_output_parameter_indices()
        if self.runtime_session is None and expression_mode == ProceduralExpressionMode.Compiled:
            self._compiled_plan: CompiledProceduralBoundaryPlan | None = build_compiled_procedural_boundary_plan(
                problem=self.problem,
                logic_entries=self.logic_entries,
            )
        else:
            # RMS uses interpreted expressions; native sessions retain their ordered dispatcher.
            self._compiled_plan = None

    def _refresh_output_parameter_indices(self) -> None:
        """Collect and validate every runtime slot owned by procedural logic.

        A retained mode has one runtime owner. Detecting duplicate procedural
        owners here prevents update order from silently deciding its value.
        Edge-triggered reset entries deliberately do not claim ownership of
        their target; they only mutate another declaration after startup.
        Native controller outputs participate in the ownership check.

        :return: None.
        """
        output_indices: set[int] = set()
        logic: ProceduralLogicBase

        for logic in self.logic_entries:
            logic_output_index: int
            for logic_output_index in logic.get_output_parameter_indices():
                if logic_output_index in output_indices:
                    raise ValueError(
                        "Multiple procedural logic entries write runtime parameter "
                        + f"index {logic_output_index}."
                    )
                else:
                    output_indices.add(logic_output_index)

            if isinstance(logic, ManufacturerNativeControllerLogic):
                signal_binding: IeeeCigreDllSignalBinding
                for signal_binding in logic.signal_bindings:
                    if signal_binding.is_input:
                        pass
                    else:
                        output_var: Var = signal_binding.get_variable()
                        native_output_index: int | None = self.problem.uid2idx_event_params.get(
                            output_var.uid,
                            None,
                        )
                        if native_output_index is None:
                            pass
                        elif native_output_index in output_indices:
                            raise ValueError(
                                "Multiple procedural logic entries write runtime parameter "
                                + f"'{output_var.name}' (index {native_output_index})."
                            )
                        else:
                            output_indices.add(native_output_index)
            else:
                pass

        self._output_parameter_indices = output_indices

    def get_output_parameter_indices(self) -> Tuple[int, ...]:
        """Return the runtime slots owned by the bound procedural entries.

        :return: Sorted immutable runtime-parameter indices.
        """
        return tuple(sorted(self._output_parameter_indices))

    def reset(self) -> None:
        """Reset all solver-owned procedural state for a new event group.

        Canonical block entries remain untouched. The cloned runtime entries are
        rebound to clear latches, timers, histories and expression caches while
        retaining the problem-local parameter storage.

        :return: None.
        """
        self.runtime_initialized = False
        self._preparing_interval = False
        self._pwm_pending_commit = False

        if self._compiled_plan is not None:
            # All retained state belongs to the fixed-size kernel memory; the
            # bound indexes and ownership set remain valid for the same problem.
            self._compiled_plan.reset()
        else:
            logic: ProceduralLogicBase
            var_index: _ProceduralVarIndex = _ProceduralVarIndex(block=self.problem.sys_block)
            for logic in self.logic_entries:
                logic._bind_with_var_index(self.problem, self._expression_mode, var_index)
            self._refresh_output_parameter_indices()

    def prepare_interval(self, t: float, x: Vec, params: Vec) -> None:
        """Prepare an interval without advancing its retained PWM gates.

        :param t: Target endpoint of the continuous interval.
        :param x: Previous accepted continuous solution.
        :param params: Mutable runtime parameter vector.
        :return: None.
        """
        self._preparing_interval = True
        try:
            self.update(t, x, params)
        finally:
            self._preparing_interval = False
        self._pwm_pending_commit = True

    def resolve_step(self, accepted: bool, params: Vec) -> None:
        """Discard a rejected PWM preparation without consuming any edge.

        :param accepted: Whether the continuous solve was accepted.
        :param params: Runtime parameters, unchanged on rejection.
        :return: None.
        """
        if not accepted:
            self._pwm_pending_commit = False
        else:
            pass

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """
        Forward one runtime update to all procedural logic entries.

        :param t: Current solver time.
        :param x: Accepted state vector.
        :param params: Runtime parameter vector.
        :return: None
        """
        update_time: float = float(t)
        if self._compiled_plan is not None:
            self._compiled_plan.update(
                target_time=update_time,
                states=x,
                runtime_values=params,
            )
        else:
            logic: ProceduralLogicBase
            for logic in self.logic_entries:
                if isinstance(logic, ManufacturerNativeControllerLogic):
                    pass
                elif self._preparing_interval and isinstance(logic, ThreePhaseCarrierPwmLogic):
                    # The incoming interval retains the old gates. Only an
                    # accepted endpoint may consume edges or sample modulation.
                    pass
                else:
                    # Repeated calls at one timestamp can contain a newer nonlinear
                    # iterate or accepted state. Each procedural entry owns its own
                    # retention semantics, so the dispatcher must not discard that
                    # updated snapshot globally.
                    logic.update(update_time, x, params)
        if self.runtime_session is not None and not self.runtime_initialized:
            if abs(update_time) <= 1e-12:
                self.runtime_session.initialize(update_time, x, params)
                self.runtime_initialized = True
            else:
                raise RuntimeError("Native runtime must initialize from the t=0 operating-point guess")
        else:
            pass

    def prepare_internal_trial(self, t_prev: float, t_target: float, x: Vec, params: Vec) -> None:
        """Refresh trial-dependent samples without advancing other procedural logic.

        :param t_prev: Preceding trial boundary.
        :param t_target: Endpoint of the internal trial.
        :param x: State at the preceding trial boundary.
        :param params: Mutable runtime parameters.
        :return: None.
        """
        logic: ProceduralLogicBase
        for logic in self.logic_entries:
            if isinstance(logic, SampledValueLogic) and logic.trial_dependent:
                logic.get_next_forced_event_time(t_prev, t_target)
                logic.update(t_target, x, params)
            else:
                pass

    def has_trial_dependent_samples(self) -> bool:
        """Return whether any sampled value changes with the numerical trial interval.

        :return: True when at least one trial-dependent sample exists.
        """
        return any(isinstance(logic, SampledValueLogic) and logic.trial_dependent for logic in self.logic_entries)

    def initialize_modes(self, t: float, x: Vec, params: Vec) -> None:
        """
        Initialize retained procedural mode outputs at startup.

        The generic EMT runtime-parameter initialization seeds ``mode_dict``
        values before the procedural layer is active. For procedural outputs such
        as sampled values and saturations, the correct startup value is the
        value produced by the procedural logic itself when evaluated at the
        initialized operating point. This startup pass applies the same update
        logic once after the continuous initialization has populated the state,
        algebraic, and differential guesses, so retained mode outputs start from
        the exact operating-point sample that the runtime layer will hold.

        :param t: Startup simulation time.
        :param x: Initialized state/algebraic vector.
        :param params: Runtime parameter vector updated in place.
        :return: None.
        """
        # Reuse the ordinary runtime rule so startup follows the semantics owned
        # by each entry. Memoryless entries may be reevaluated later at the same
        # timestamp with a corrected state, while retained entries protect their
        # own latch, timer or sample history.
        self.update(t=float(t), x=x, params=params)
        logic: ProceduralLogicBase
        for logic in self.logic_entries:
            if isinstance(logic, DelayedStepControlLogic):
                logic.commit_boundary(float(t), x, params)
            else:
                pass

    def get_next_forced_event_time(self, t_prev: float, t_target: float) -> Optional[float]:
        """
        Return the earliest forced event requested by any procedural logic entry.

        :param t_prev: Previous solver time.
        :param t_target: Nominal target time.
        :return: Earliest event in the interval, if any.
        """
        candidates: List[float] = list()
        if self._compiled_plan is not None:
            compiled_candidate: float | None = self._compiled_plan.get_next_forced_event_time(
                t_prev=t_prev,
                t_target=t_target,
            )
            if compiled_candidate is not None:
                candidates.append(compiled_candidate)
            else:
                pass
        else:
            logic: ProceduralLogicBase
            for logic in self.logic_entries:
                candidate: float | None = logic.get_next_forced_event_time(t_prev, t_target)
                if candidate is not None:
                    candidates.append(candidate)
                else:
                    pass
        # A located condition change ends a step just past it.
        if self._pending_event_time is not None and t_prev < self._pending_event_time <= t_target:
            candidates.append(self._pending_event_time)
        else:
            pass
        if self.runtime_session is not None:
            native_candidate: float | None = self.runtime_session.get_next_sample_time(t_prev, t_target)
            if native_candidate is not None:
                candidates.append(native_candidate)
            else:
                pass
        else:
            pass
        if len(candidates) == 0:
            return None
        else:
            return min(candidates)

    def locate_condition_change(self, t_prev: float, t_curr: float, x_prev: Vec, x_new: Vec, params: Vec,
                                time_tolerance: float) -> bool:
        """
        Locate the earliest threshold crossing of the entries' conditions inside a converged step.

        The entries were refreshed at the step start and held through it. When a
        threshold distance changed sign inside the step, the crossing time is
        interpolated linearly between both ends; up to the crossing the solved
        trajectory is valid, so the interpolation lies on it. A step boundary is
        then placed ``time_tolerance`` past the crossing, so the step is solved
        again up to just after it and the entries are refreshed there by their
        own rules. A crossing that none of its entries would react to at the step
        end (a latch input falling back while the latch holds) needs no boundary,
        and neither does one the step end already lies close past.

        :param t_prev: Time of the accepted point at the start of the step.
        :param t_curr: Time at the end of the step.
        :param x_prev: Accepted solution at the start of the step.
        :param x_new: Converged solution at the end of the step.
        :param params: Runtime parameter vector of the step.
        :param time_tolerance: Time (s) placed between a crossing and its boundary.
        :return: True when the step must be solved again up to the new boundary.
        """
        # A boundary placed for an earlier attempt was either reached by this step or replaced below.
        self._pending_event_time = None

        # heaviside(distance) is on for a positive distance, so a condition can only
        # change where a distance crosses zero.
        earliest: float | None = None
        if self._indicator_compiler is None:
            fixed_values: Vec = np.zeros(0, dtype=float)
        else:
            fixed_values = self._indicator_compiler.fixed_values
        indicator_index: int
        for indicator_index in range(len(self._event_indicators)):
            indicator: Callable[..., float] = self._event_indicators[indicator_index]
            distance_prev: float = float(indicator(x_prev, params, fixed_values, float(t_prev), float(t_prev)))
            distance_new: float = float(indicator(x_new, params, fixed_values, float(t_curr), float(t_curr)))
            if (distance_prev > 0.0) != (distance_new > 0.0):
                # Only a crossing that moves an entry output needs the logic refreshed at it.
                reacts: bool = False
                owner: ProceduralLogicBase
                for owner in self._indicator_owners[indicator_index]:
                    if owner.can_change_output(float(t_curr), x_new, params):
                        reacts = True
                    else:
                        pass
                if reacts:
                    crossing: float = t_prev + distance_prev / (distance_prev - distance_new) * (t_curr - t_prev)
                    if earliest is None or crossing < earliest:
                        earliest = crossing
                    else:
                        pass
                else:
                    pass
            else:
                pass

        if earliest is None:
            return False
        elif t_curr - earliest <= 2.0 * time_tolerance:
            # The step end already lies just past the crossing (a re-solved step re-estimates
            # it a few nanoseconds apart): refresh there instead of solving the step again.
            return False
        else:
            self._pending_event_time = earliest + time_tolerance
            return True

    def commit_boundary(self, t: float, x: Vec, params: Vec) -> None:
        """Commit retained assignments and native controllers after an accepted step.

        :param t: Accepted solver boundary.
        :param x: Accepted network state.
        :param params: Mutable runtime parameter vector.
        :return: None.
        """
        # Cascaded samples all read the same accepted parameter snapshot.
        samples: List[Tuple[int, float]] = list()
        logic: ProceduralLogicBase
        for logic in self.logic_entries:
            if isinstance(logic, SampledValueLogic) and logic.retain_until_accepted:
                samples.append((logic.output_idx, logic.evaluate_sample(t, x, params)))
            else:
                pass
        for logic in self.logic_entries:
            if isinstance(logic, (ResetOnRisingEdgeLogic, DelayedStepControlLogic)):
                logic.commit_boundary(t, x, params)
            else:
                pass
        # PWM updates use the accepted endpoint state, not a previous state
        # labelled with a future timestamp. Rejection leaves the scheduler intact.
        if self._pwm_pending_commit:
            pwm_logic: ProceduralLogicBase
            for pwm_logic in self.logic_entries:
                if isinstance(pwm_logic, ThreePhaseCarrierPwmLogic):
                    pwm_logic.update(t, x, params)
                else:
                    pass
            self._pwm_pending_commit = False
        else:
            pass
        # Publish retained samples only after evaluating accepted-boundary
        # controllers, so cascaded samples share the original snapshot.
        output_idx: int
        sample: float
        for output_idx, sample in samples:
            params[output_idx] = sample
        if self.runtime_session is not None:
            self.runtime_session.commit_boundary(t, x, params)
        else:
            pass

    def close(self) -> None:
        """Release the driver-owned native session through its single owner.

        :return: None.
        """
        if self.runtime_session is not None:
            self.runtime_session.close()
            self.runtime_session = None
        else:
            pass


def _base_logic_data(entry: ProceduralLogicBase) -> ProceduralLogicData:
    """
    Serialize the common metadata shared by all procedural logic entries.

    :param entry: Procedural logic entry.
    :return: Serialized common metadata.
    """
    return {
        "logic_type": entry.logic_tpe.value,
        "name": entry.name,
    }


def procedural_logic_entry_to_dict(entry: ProceduralLogicBase) -> ProceduralLogicData:
    """
    Serialize one procedural logic entry.

    :param entry: Procedural logic entry.
    :return: Serialized logic dictionary.
    """
    data: ProceduralLogicData = _base_logic_data(entry)

    if isinstance(entry, ManufacturerNativeControllerLogic):
        return entry.to_data()
    elif isinstance(entry, ConditionalDiagnosticLogic):
        data.update({
            "condition_expr": _expr_like_to_dict(entry.condition_expr),
            "message": entry.message,
            "initialization_only": entry.initialization_only,
        })
        return data
    elif isinstance(entry, DelayedSwitchEventLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "guard_expr": _expr_like_to_dict(entry.guard_expr),
            "trigger_expr": _expr_like_to_dict(entry.trigger_expr),
            "delay_expr": _expr_like_to_dict(entry.delay_expr),
            "target_device_idtag": entry.target_device_idtag,
            "target_switch_idtag": entry.target_switch_idtag,
            "target_terminal_index": entry.target_terminal_index,
            "initial_closed": entry.initial_closed,
            "command_closed": entry.command_closed,
        })
        return data
    elif isinstance(entry, FixedSampleLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "condition_expr": _expr_like_to_dict(entry.condition_expr),
        })
        return data
    elif isinstance(entry, SampledValueLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "source_expr": _expr_like_to_dict(entry.source_expr),
        })
        if entry.retain_until_accepted:
            data["retain_until_accepted"] = True
        else:
            pass
        if entry.trial_dependent:
            data["trial_dependent"] = True
        else:
            pass
        return data
    elif isinstance(entry, ScheduledBoundaryLogic):
        data['times'] = list(entry.times)
        return data
    elif isinstance(entry, PeriodicSampleLogic):
        data.update({
            'output_var_name': entry.output_var_name,
            'output_var_uid': entry.output_var_uid,
            'source_expr': _expr_like_to_dict(entry.source_expr),
            'sample_period': entry.sample_period,
        })
        return data
    elif isinstance(entry, DelayedStepControlLogic):
        data.update(dict(output_var_name=entry.output_var_name, output_var_uid=entry.output_var_uid,
                         direction_expr=_expr_like_to_dict(entry.direction_expr),
                         step_delay=entry.step_delay, maximum_step=entry.maximum_step,
                         pickup_margin_expr=(_expr_like_to_dict(entry.pickup_margin_expr)
                                             if entry.pickup_margin_expr is not None else None),
                         pause_timer=entry.pause_timer))
        return data
    elif isinstance(entry, SampledPiLimiterLogic):
        data.update({
            'output_var_name': entry.output_var_name,
            'output_var_uid': entry.output_var_uid,
            'error_expr': _expr_like_to_dict(entry.error_expr),
            'sample_period': entry.sample_period,
            'proportional_gain': entry.proportional_gain,
            'integral_time': entry.integral_time,
            'maximum_change': entry.maximum_change,
        })
        return data
    elif isinstance(entry, PssPTIST3SampledOutputLogic):
        data.update({
            'output_var_name': entry.output_var_name,
            'output_var_uid': entry.output_var_uid,
            'source_expr': _expr_like_to_dict(entry.source_expr),
            'sample_period': entry.sample_period,
            'average_count': entry.average_count,
            'average_threshold': entry.average_threshold,
            'limit_threshold': entry.limit_threshold,
            'limit_count': entry.limit_count,
            'reset_count': entry.reset_count,
        })
        return data
    elif isinstance(entry, HardSaturationLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "u_expr": _expr_like_to_dict(entry.u_expr),
            "u_min_expr": _expr_like_to_dict(entry.u_min_expr),
            "u_max_expr": _expr_like_to_dict(entry.u_max_expr),
        })
        return data
    elif isinstance(entry, TimeDelayLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "source_expr": _expr_like_to_dict(entry.source_expr),
            "delay_expr": _expr_like_to_dict(entry.delay_expr),
            "continuous": entry.continuous,
        })
        return data
    elif isinstance(entry, MovingAverageLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "source_expr": _expr_like_to_dict(entry.source_expr),
            "delay_expr": _expr_like_to_dict(entry.delay_expr),
            "window_expr": _expr_like_to_dict(entry.window_expr),
        })
        return data
    elif isinstance(entry, WrappedDerivativeLogic):
        data.update({
            'output_var_name': entry.output_var_name,
            'source_expr': _expr_like_to_dict(entry.source_expr),
            'maximum_rate_expr': (
                None if entry.maximum_rate_expr is None
                else _expr_like_to_dict(entry.maximum_rate_expr)
            ),
        })
        return data
    elif isinstance(entry, GradientLimiterLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "source_expr": _expr_like_to_dict(entry.source_expr),
            "lower_rate_expr": _expr_like_to_dict(entry.lower_rate_expr),
            "upper_rate_expr": _expr_like_to_dict(entry.upper_rate_expr),
        })
        return data
    elif isinstance(entry, FlipFlopLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "set_expr": _expr_like_to_dict(entry.set_expr),
            "reset_expr": _expr_like_to_dict(entry.reset_expr),
        })
        return data
    elif isinstance(entry, AnalogFlipFlopLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "input_expr": _expr_like_to_dict(entry.input_expr),
            "set_expr": _expr_like_to_dict(entry.set_expr),
            "reset_expr": _expr_like_to_dict(entry.reset_expr),
        })
        return data
    elif isinstance(entry, PickupDropoffLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "output_var_uid": entry.output_var_uid,
            "bool_expr": _expr_like_to_dict(entry.bool_expr),
            "pickup_delay_expr": _expr_like_to_dict(entry.pickup_delay_expr),
            "drop_delay_expr": _expr_like_to_dict(entry.drop_delay_expr),
        })
        return data
    elif isinstance(entry, TimedPulseLogic):
        data.update({
            "output_var_name": entry.output_var_name,
            "trigger_expr": _expr_like_to_dict(entry.trigger_expr),
            "duration_expr": _expr_like_to_dict(entry.duration_expr),
        })
        return data
    elif isinstance(entry, ResetOnRisingEdgeLogic):
        data.update({
            "target_var_name": entry.target_var_name,
            "target_var_uid": entry.target_var_uid,
            "accepted_boundary_only": entry.accepted_boundary_only,
            "forced_event_time": entry.forced_event_time,
            "reset_expr": _expr_like_to_dict(entry.reset_expr),
            "value_expr": _expr_like_to_dict(entry.value_expr),
            "guard_expr": None if entry.guard_expr is None else _expr_like_to_dict(entry.guard_expr),
            "delay_expr": None if entry.delay_expr is None else _expr_like_to_dict(entry.delay_expr),
            "ramp_expr": None if entry.ramp_expr is None else _expr_like_to_dict(entry.ramp_expr),
        })
        return data
    elif isinstance(entry, DelayedThresholdLatchLogic):
        data.update({
            "monitored_var_name": entry.monitored_var_name,
            "monitored_var_uid": entry.monitored_var_uid,
            "mode_var_name": entry.mode_var_name,
            "mode_var_uid": entry.mode_var_uid,
            "threshold": entry.threshold,
            "delay": entry.delay,
            "reset_delay": entry.reset_delay,
        })
        return data
    elif isinstance(entry, StartupHandoverLogic):
        data.update({
            "mode_var_name": entry.mode_var_name,
            "mode_var_uid": entry.mode_var_uid,
            "enable_time_var_name": entry.enable_time_var_name,
            "enable_time_var_uid": entry.enable_time_var_uid,
            "on_value_var_name": entry.on_value_var_name,
            "on_value_var_uid": entry.on_value_var_uid,
        })
        return data
    elif isinstance(entry, ValveStateLogic):
        data.update({
            "mode_var_name": entry.mode_var_name,
            "mode_var_uid": entry.mode_var_uid,
            "valve_type_var_name": entry.valve_type_var_name,
            "valve_type_var_uid": entry.valve_type_var_uid,
            "gate_var_name": entry.gate_var_name,
            "gate_var_uid": entry.gate_var_uid,
            "antiparallel_var_name": entry.antiparallel_var_name,
            "antiparallel_var_uid": entry.antiparallel_var_uid,
            "voltage_eps_var_name": entry.voltage_eps_var_name,
            "voltage_eps_var_uid": entry.voltage_eps_var_uid,
            "current_eps_var_name": entry.current_eps_var_name,
            "current_eps_var_uid": entry.current_eps_var_uid,
            "valve_voltage_var_name": entry.valve_voltage_var_name,
            "valve_voltage_var_uid": entry.valve_voltage_var_uid,
            "valve_current_var_name": entry.valve_current_var_name,
            "valve_current_var_uid": entry.valve_current_var_uid,
        })
        return data
    elif isinstance(entry, ThreePhaseCarrierPwmLogic):
        data.update({
            "mod_a_var_name": entry.mod_a_var_name,
            "mod_a_var_uid": entry.mod_a_var_uid,
            "mod_b_var_name": entry.mod_b_var_name,
            "mod_b_var_uid": entry.mod_b_var_uid,
            "mod_c_var_name": entry.mod_c_var_name,
            "mod_c_var_uid": entry.mod_c_var_uid,
            "gate_a_mode_var_name": entry.gate_a_mode_var_name,
            "gate_a_mode_var_uid": entry.gate_a_mode_var_uid,
            "gate_b_mode_var_name": entry.gate_b_mode_var_name,
            "gate_b_mode_var_uid": entry.gate_b_mode_var_uid,
            "gate_c_mode_var_name": entry.gate_c_mode_var_name,
            "gate_c_mode_var_uid": entry.gate_c_mode_var_uid,
            "omega_sw_var_name": entry.omega_sw_var_name,
            "omega_sw_var_uid": entry.omega_sw_var_uid,
            "carrier_phase_var_name": entry.carrier_phase_var_name,
            "carrier_phase_var_uid": entry.carrier_phase_var_uid,
        })
        return data
    elif isinstance(entry, ThreePhaseCarrierSampledModulationLogic):
        data.update({
            "mod_a_var_name": entry.mod_a_var_name,
            "mod_a_var_uid": entry.mod_a_var_uid,
            "mod_b_var_name": entry.mod_b_var_name,
            "mod_b_var_uid": entry.mod_b_var_uid,
            "mod_c_var_name": entry.mod_c_var_name,
            "mod_c_var_uid": entry.mod_c_var_uid,
            "sample_a_mode_var_name": entry.sample_a_mode_var_name,
            "sample_a_mode_var_uid": entry.sample_a_mode_var_uid,
            "sample_b_mode_var_name": entry.sample_b_mode_var_name,
            "sample_b_mode_var_uid": entry.sample_b_mode_var_uid,
            "sample_c_mode_var_name": entry.sample_c_mode_var_name,
            "sample_c_mode_var_uid": entry.sample_c_mode_var_uid,
            "omega_sw_var_name": entry.omega_sw_var_name,
            "omega_sw_var_uid": entry.omega_sw_var_uid,
            "carrier_phase_var_name": entry.carrier_phase_var_name,
            "carrier_phase_var_uid": entry.carrier_phase_var_uid,
        })
        return data
    else:
        raise ValueError(f"Unsupported procedural logic entry '{type(entry).__name__}'")


def _fixed_sample_logic_from_dict(data: ProceduralLogicData) -> FixedSampleLogic:
    """
    Deserialize one fixed-sample procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Fixed-sample procedural logic entry.
    """
    return FixedSampleLogic(
        output_var_name=str(data["output_var_name"]),
        condition_expr=_expr_like_from_dict(_get_expr_like_field(data, "condition_expr")),
        name=str(data.get("name", "")),
        output_var_uid=data.get("output_var_uid") if isinstance(data.get("output_var_uid"), int) else None,
    )


def _conditional_diagnostic_logic_from_dict(
        data: ProceduralLogicData,
) -> ConditionalDiagnosticLogic:
    """Deserialize one conditional diagnostic declaration.

    :param data: Serialized logic dictionary.
    :return: Conditional diagnostic declaration.
    """
    return ConditionalDiagnosticLogic(
        condition_expr=_expr_like_from_dict(
            _get_expr_like_field(data, "condition_expr")
        ),
        message=str(data["message"]),
        initialization_only=bool(data["initialization_only"]),
        name=str(data.get("name", "")),
    )


def _delayed_switch_event_logic_from_dict(
        data: ProceduralLogicData,
) -> DelayedSwitchEventLogic:
    """Deserialize one guarded delayed switch event.

    :param data: Serialized logic dictionary.
    :return: Executable switch event.
    """
    return DelayedSwitchEventLogic(
        output_var_name=str(data["output_var_name"]),
        guard_expr=_expr_like_from_dict(_get_expr_like_field(data, "guard_expr")),
        trigger_expr=_expr_like_from_dict(_get_expr_like_field(data, "trigger_expr")),
        delay_expr=_expr_like_from_dict(_get_expr_like_field(data, "delay_expr")),
        target_device_idtag=str(data["target_device_idtag"]),
        target_switch_idtag=str(data["target_switch_idtag"]),
        target_terminal_index=_read_procedural_integer(
            data,
            "target_terminal_index",
        ),
        initial_closed=bool(data["initial_closed"]),
        command_closed=bool(data["command_closed"]),
        name=str(data.get("name", "")),
    )


def _sampled_value_logic_from_dict(data: ProceduralLogicData) -> SampledValueLogic:
    """
    Deserialize one sampled-value procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Sampled-value procedural logic entry.
    """
    output_var_uid_raw: object = data.get("output_var_uid", None)
    if output_var_uid_raw is None:
        output_var_uid: int | None = None
    else:
        if (
                isinstance(output_var_uid_raw, int)
                and not isinstance(output_var_uid_raw, bool)
        ):
            output_var_uid = output_var_uid_raw
        else:
            raise TypeError("Sampled-value output UID must be an integer")

    return SampledValueLogic(
        output_var_name=str(data["output_var_name"]),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, "source_expr")),
        name=str(data.get("name", "")),
        output_var_uid=output_var_uid,
        retain_until_accepted=data.get("retain_until_accepted", False) is True,
        trial_dependent=data.get("trial_dependent", False) is True,
    )


def _periodic_sample_logic_from_dict(data: ProceduralLogicData) -> PeriodicSampleLogic:
    """Recreate one fixed-period sample-and-hold declaration.

    :param data: Serialized procedural declaration.
    :return: Reconstructed periodic sample entry.
    """
    output_var_uid_raw: object = data.get('output_var_uid', None)
    if output_var_uid_raw is None:
        output_var_uid: int | None = None
    elif isinstance(output_var_uid_raw, int) and not isinstance(output_var_uid_raw, bool):
        output_var_uid = output_var_uid_raw
    else:
        raise TypeError('Periodic sample output UID must be an integer')
    return PeriodicSampleLogic(
        output_var_name=str(data['output_var_name']),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, 'source_expr')),
        sample_period=_read_finite_procedural_float(data, 'sample_period'),
        name=str(data.get('name', '')),
        output_var_uid=output_var_uid,
    )


def _sampled_pi_limiter_logic_from_dict(data: ProceduralLogicData) -> SampledPiLimiterLogic:
    """Recreate a fixed-period PI update with its per-sample change bound.

    :param data: Serialized procedural declaration.
    :return: Reconstructed sampled PI logic.
    """
    output_var_uid_raw: object = data.get('output_var_uid', None)
    if output_var_uid_raw is None:
        output_var_uid: int | None = None
    elif isinstance(output_var_uid_raw, int) and not isinstance(output_var_uid_raw, bool):
        output_var_uid = output_var_uid_raw
    else:
        raise TypeError('Sampled PI output UID must be an integer')
    return SampledPiLimiterLogic(
        output_var_name=str(data['output_var_name']),
        error_expr=_expr_like_from_dict(_get_expr_like_field(data, 'error_expr')),
        sample_period=_read_finite_procedural_float(data, 'sample_period'),
        proportional_gain=_read_finite_procedural_float(data, 'proportional_gain'),
        integral_time=_read_finite_procedural_float(data, 'integral_time'),
        maximum_change=_read_finite_procedural_float(data, 'maximum_change'),
        name=str(data.get('name', '')),
        output_var_uid=output_var_uid,
    )


def _pss_ptist3_sampled_output_logic_from_dict(
        data: ProceduralLogicData,
) -> PssPTIST3SampledOutputLogic:
    """Recreate PTIST3 sampled output behavior from its persistent declaration.

    :param data: Serialized procedural declaration.
    :return: PTIST3 sampled averaging and limiter state entry.
    """
    output_var_uid_raw: object = data.get('output_var_uid', None)
    if output_var_uid_raw is None:
        output_var_uid: int | None = None
    elif isinstance(output_var_uid_raw, int) and not isinstance(output_var_uid_raw, bool):
        output_var_uid = output_var_uid_raw
    else:
        raise TypeError('PTIST3 output UID must be an integer')
    sample_period_raw: object = data.get('sample_period', None)
    if sample_period_raw is None:
        sample_period: float | None = None
    else:
        sample_period = _read_finite_procedural_float(data, 'sample_period')
    return PssPTIST3SampledOutputLogic(
        output_var_name=str(data['output_var_name']),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, 'source_expr')),
        sample_period=sample_period,
        average_count=_read_procedural_integer(data, 'average_count'),
        average_threshold=_read_finite_procedural_float(data, 'average_threshold'),
        limit_threshold=_read_finite_procedural_float(data, 'limit_threshold'),
        limit_count=_read_procedural_integer(data, 'limit_count'),
        reset_count=_read_procedural_integer(data, 'reset_count'),
        name=str(data.get('name', '')),
        output_var_uid=output_var_uid,
    )

def _hard_saturation_logic_from_dict(data: ProceduralLogicData) -> HardSaturationLogic:
    return HardSaturationLogic(
        output_var_name=str(data["output_var_name"]),
        u_expr=_expr_like_from_dict(_get_expr_like_field(data, "u_expr")),
        u_min_expr=_expr_like_from_dict(_get_expr_like_field(data, "u_min_expr")),
        u_max_expr=_expr_like_from_dict(_get_expr_like_field(data, "u_max_expr")),
        name=str(data.get("name", "")),
        output_var_uid=_read_procedural_var_uid(data, "output_var_uid"),
    )


def _time_delay_logic_from_dict(data: ProceduralLogicData) -> TimeDelayLogic:
    output_var_uid_raw: object = data.get("output_var_uid", None)
    output_var_uid: int | None = (
        int(output_var_uid_raw)
        if isinstance(output_var_uid_raw, int)
        and not isinstance(output_var_uid_raw, bool)
        else None
    )
    continuous_raw: object = data.get("continuous", False)
    if isinstance(continuous_raw, bool):
        continuous: bool = continuous_raw
    else:
        raise TypeError("Procedural field 'continuous' must be boolean")
    return TimeDelayLogic(
        output_var_name=str(data["output_var_name"]),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, "source_expr")),
        delay_expr=_expr_like_from_dict(_get_expr_like_field(data, "delay_expr")),
        name=str(data.get("name", "")),
        output_var_uid=output_var_uid,
        continuous=continuous,
    )


def _moving_average_logic_from_dict(data: ProceduralLogicData) -> MovingAverageLogic:
    return MovingAverageLogic(
        output_var_name=str(data["output_var_name"]),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, "source_expr")),
        delay_expr=_expr_like_from_dict(_get_expr_like_field(data, "delay_expr")),
        window_expr=_expr_like_from_dict(_get_expr_like_field(data, "window_expr")),
        name=str(data.get("name", "")),
        output_var_uid=data.get("output_var_uid") if isinstance(data.get("output_var_uid"), int) else None,
    )


def _wrapped_derivative_logic_from_dict(data: ProceduralLogicData) -> WrappedDerivativeLogic:
    """Recreate a periodic-angle derivative from its persistent declaration.

    :param data: Serialized procedural declaration.
    :return: Reconstructed wrapped derivative entry.
    """
    return WrappedDerivativeLogic(
        output_var_name=str(data['output_var_name']),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, 'source_expr')),
        maximum_rate_expr=(
            None if data.get('maximum_rate_expr', None) is None
            else _expr_like_from_dict(
                _get_expr_like_field(data, 'maximum_rate_expr'),
            )
        ),
        name=str(data.get('name', '')),
    )


def _gradient_limiter_logic_from_dict(data: ProceduralLogicData) -> GradientLimiterLogic:
    return GradientLimiterLogic(
        output_var_name=str(data["output_var_name"]),
        source_expr=_expr_like_from_dict(_get_expr_like_field(data, "source_expr")),
        lower_rate_expr=_expr_like_from_dict(_get_expr_like_field(data, "lower_rate_expr")),
        upper_rate_expr=_expr_like_from_dict(_get_expr_like_field(data, "upper_rate_expr")),
        name=str(data.get("name", "")),
        output_var_uid=data.get("output_var_uid") if isinstance(data.get("output_var_uid"), int) else None,
    )


def _flipflop_logic_from_dict(data: ProceduralLogicData) -> FlipFlopLogic:
    """
    Deserialize one flip-flop procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Flip-flop procedural logic entry.
    """
    return FlipFlopLogic(
        output_var_name=str(data["output_var_name"]),
        set_expr=_expr_like_from_dict(_get_expr_like_field(data, "set_expr")),
        reset_expr=_expr_like_from_dict(_get_expr_like_field(data, "reset_expr")),
        name=str(data.get("name", "")),
        output_var_uid=data.get("output_var_uid") if isinstance(data.get("output_var_uid"), int) else None,
    )


def _analog_flipflop_logic_from_dict(data: ProceduralLogicData) -> AnalogFlipFlopLogic:
    """
    Deserialize one analog flip-flop procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Analog flip-flop procedural logic entry.
    """
    return AnalogFlipFlopLogic(
        output_var_name=str(data["output_var_name"]),
        input_expr=_expr_like_from_dict(_get_expr_like_field(data, "input_expr")),
        set_expr=_expr_like_from_dict(_get_expr_like_field(data, "set_expr")),
        reset_expr=_expr_like_from_dict(_get_expr_like_field(data, "reset_expr")),
        name=str(data.get("name", "")),
        output_var_uid=data.get("output_var_uid") if isinstance(data.get("output_var_uid"), int) else None,
    )


def _pickup_dropoff_logic_from_dict(data: ProceduralLogicData) -> PickupDropoffLogic:
    """
    Deserialize one pickup/dropoff procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Pickup/dropoff procedural logic entry.
    """
    output_var_uid_raw: object = data.get("output_var_uid", None)
    if output_var_uid_raw is None:
        output_var_uid: int | None = None
    else:
        if (
                isinstance(output_var_uid_raw, int)
                and not isinstance(output_var_uid_raw, bool)
        ):
            output_var_uid = output_var_uid_raw
        else:
            raise TypeError("Pickup/dropoff output UID must be an integer")

    return PickupDropoffLogic(
        output_var_name=str(data["output_var_name"]),
        bool_expr=_expr_like_from_dict(_get_expr_like_field(data, "bool_expr")),
        pickup_delay_expr=_expr_like_from_dict(_get_expr_like_field(data, "pickup_delay_expr")),
        drop_delay_expr=_expr_like_from_dict(_get_expr_like_field(data, "drop_delay_expr")),
        name=str(data.get("name", "")),
        output_var_uid=output_var_uid,
    )


def _timed_pulse_logic_from_dict(data: ProceduralLogicData) -> TimedPulseLogic:
    """Deserialize an edge-triggered pulse and sampled duration.

    :param data: Serialized timed-pulse declaration.
    :return: Reconstructed timed-pulse procedural entry.
    """
    return TimedPulseLogic(
        output_var_name=str(data["output_var_name"]),
        trigger_expr=_expr_like_from_dict(_get_expr_like_field(data, "trigger_expr")),
        duration_expr=_expr_like_from_dict(_get_expr_like_field(data, "duration_expr")),
        name=str(data.get("name", "")),
    )

def _reset_on_rising_edge_logic_from_dict(data: ProceduralLogicData) -> ResetOnRisingEdgeLogic:
    """
    Deserialize one reset-on-rising-edge procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Reset-on-rising-edge procedural logic entry.
    """
    target_uid: object = data.get("target_var_uid", None)
    accepted_only: object = data.get("accepted_boundary_only", False)
    event_time: object = data.get("forced_event_time", None)
    if target_uid is not None and (not isinstance(target_uid, int) or isinstance(target_uid, bool)):
        raise TypeError("Reset target UID must be an integer")
    else:
        pass
    if not isinstance(accepted_only, bool):
        raise TypeError("Reset accepted-boundary flag must be boolean")
    else:
        pass
    if event_time is not None and (isinstance(event_time, bool) or not isinstance(event_time, (int, float)) or not math.isfinite(float(event_time))):
        raise TypeError("Reset boundary time must be finite")
    else:
        pass
    optional_expressions: list[Expr | Comparison | None] = list()
    field_name: str
    for field_name in ("guard_expr", "delay_expr", "ramp_expr"):
        expression_record: object = data.get(field_name, None)
        if expression_record is None:
            optional_expressions.append(None)
        elif isinstance(expression_record, dict):
            optional_expressions.append(_expr_like_from_dict(expression_record))
        else:
            raise TypeError("Event expressions must use symbolic records")
    if isinstance(optional_expressions[1], Comparison) or isinstance(optional_expressions[2], Comparison):
        raise TypeError("Event timing expressions must be numeric")
    else:
        pass
    return ResetOnRisingEdgeLogic(
        target_var_name=str(data["target_var_name"]),
        reset_expr=_expr_like_from_dict(_get_expr_like_field(data, "reset_expr")),
        value_expr=_expr_like_from_dict(_get_expr_like_field(data, "value_expr")),
        name=str(data.get("name", "")),
        target_var_uid=target_uid,
        accepted_boundary_only=accepted_only,
        forced_event_time=None if event_time is None else float(event_time),
        guard_expr=optional_expressions[0],
        delay_expr=optional_expressions[1],
        ramp_expr=optional_expressions[2],
    )


def _delayed_threshold_latch_logic_from_dict(data: ProceduralLogicData) -> DelayedThresholdLatchLogic:
    """
    Deserialize one delayed-threshold-latch procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Delayed-threshold-latch procedural logic entry.
    """
    reset_delay_raw: object = data.get("reset_delay", None)
    if reset_delay_raw is None:
        reset_delay_value: Optional[float] = None
    else:
        reset_delay_value = _read_finite_procedural_float(
            data,
            "reset_delay",
        )
    threshold_value: float = _read_finite_procedural_float(data, "threshold")
    delay_value: float = _read_finite_procedural_float(data, "delay")
    return DelayedThresholdLatchLogic(
        monitored_var_name=str(data["monitored_var_name"]),
        mode_var_name=str(data["mode_var_name"]),
        threshold=threshold_value,
        delay=delay_value,
        reset_delay=reset_delay_value,
        name=str(data.get("name", "")),
        monitored_var_uid=_read_procedural_var_uid(data, "monitored_var_uid"),
        mode_var_uid=_read_procedural_var_uid(data, "mode_var_uid"),
    )


def _startup_handover_logic_from_dict(data: ProceduralLogicData) -> StartupHandoverLogic:
    """
    Deserialize one startup-handover procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Startup-handover procedural logic entry.
    """
    return StartupHandoverLogic(
        mode_var_name=str(data["mode_var_name"]),
        enable_time_var_name=str(data["enable_time_var_name"]),
        on_value_var_name=(None if data.get("on_value_var_name", None) is None
                           else str(data["on_value_var_name"])),
        name=str(data.get("name", "")),
        mode_var_uid=_read_procedural_var_uid(data, "mode_var_uid"),
        enable_time_var_uid=_read_procedural_var_uid(data, "enable_time_var_uid"),
        on_value_var_uid=_read_procedural_var_uid(data, "on_value_var_uid"),
    )


def _valve_state_logic_from_dict(data: ProceduralLogicData) -> ValveStateLogic:
    """
    Deserialize one retained valve-state procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Valve-state procedural logic entry.
    """
    return ValveStateLogic(
        mode_var_name=str(data["mode_var_name"]),
        valve_type_var_name=str(data["valve_type_var_name"]),
        gate_var_name=str(data["gate_var_name"]),
        antiparallel_var_name=str(data["antiparallel_var_name"]),
        voltage_eps_var_name=str(data["voltage_eps_var_name"]),
        current_eps_var_name=str(data["current_eps_var_name"]),
        valve_voltage_var_name=str(data["valve_voltage_var_name"]),
        valve_current_var_name=str(data["valve_current_var_name"]),
        name=str(data.get("name", "")),
        mode_var_uid=_read_procedural_var_uid(data, "mode_var_uid"),
        valve_type_var_uid=_read_procedural_var_uid(data, "valve_type_var_uid"),
        gate_var_uid=_read_procedural_var_uid(data, "gate_var_uid"),
        antiparallel_var_uid=_read_procedural_var_uid(data, "antiparallel_var_uid"),
        voltage_eps_var_uid=_read_procedural_var_uid(data, "voltage_eps_var_uid"),
        current_eps_var_uid=_read_procedural_var_uid(data, "current_eps_var_uid"),
        valve_voltage_var_uid=_read_procedural_var_uid(data, "valve_voltage_var_uid"),
        valve_current_var_uid=_read_procedural_var_uid(data, "valve_current_var_uid"),
    )


def _three_phase_carrier_pwm_logic_from_dict(data: ProceduralLogicData) -> ThreePhaseCarrierPwmLogic:
    """
    Deserialize one three-phase carrier PWM procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Three-phase carrier PWM procedural logic entry.
    """
    return ThreePhaseCarrierPwmLogic(
        mod_a_var_name=str(data["mod_a_var_name"]),
        mod_b_var_name=str(data["mod_b_var_name"]),
        mod_c_var_name=str(data["mod_c_var_name"]),
        gate_a_mode_var_name=str(data["gate_a_mode_var_name"]),
        gate_b_mode_var_name=str(data["gate_b_mode_var_name"]),
        gate_c_mode_var_name=str(data["gate_c_mode_var_name"]),
        omega_sw_var_name=str(data["omega_sw_var_name"]),
        carrier_phase_var_name=str(data["carrier_phase_var_name"]),
        name=str(data.get("name", "")),
        mod_a_var_uid=_read_procedural_var_uid(data, "mod_a_var_uid"),
        mod_b_var_uid=_read_procedural_var_uid(data, "mod_b_var_uid"),
        mod_c_var_uid=_read_procedural_var_uid(data, "mod_c_var_uid"),
        gate_a_mode_var_uid=_read_procedural_var_uid(data, "gate_a_mode_var_uid"),
        gate_b_mode_var_uid=_read_procedural_var_uid(data, "gate_b_mode_var_uid"),
        gate_c_mode_var_uid=_read_procedural_var_uid(data, "gate_c_mode_var_uid"),
        omega_sw_var_uid=_read_procedural_var_uid(data, "omega_sw_var_uid"),
        carrier_phase_var_uid=_read_procedural_var_uid(data, "carrier_phase_var_uid"),
    )


def _three_phase_carrier_sampled_modulation_logic_from_dict(data: ProceduralLogicData) -> ThreePhaseCarrierSampledModulationLogic:
    """
    Deserialize one three-phase carrier sampled-modulation procedural logic entry.

    :param data: Serialized logic dictionary.
    :return: Three-phase sampled-modulation logic entry.
    """
    return ThreePhaseCarrierSampledModulationLogic(
        mod_a_var_name=str(data["mod_a_var_name"]),
        mod_b_var_name=str(data["mod_b_var_name"]),
        mod_c_var_name=str(data["mod_c_var_name"]),
        sample_a_mode_var_name=str(data["sample_a_mode_var_name"]),
        sample_b_mode_var_name=str(data["sample_b_mode_var_name"]),
        sample_c_mode_var_name=str(data["sample_c_mode_var_name"]),
        omega_sw_var_name=str(data["omega_sw_var_name"]),
        carrier_phase_var_name=str(data["carrier_phase_var_name"]),
        name=str(data.get("name", "")),
        mod_a_var_uid=_read_procedural_var_uid(data, "mod_a_var_uid"),
        mod_b_var_uid=_read_procedural_var_uid(data, "mod_b_var_uid"),
        mod_c_var_uid=_read_procedural_var_uid(data, "mod_c_var_uid"),
        sample_a_mode_var_uid=_read_procedural_var_uid(data, "sample_a_mode_var_uid"),
        sample_b_mode_var_uid=_read_procedural_var_uid(data, "sample_b_mode_var_uid"),
        sample_c_mode_var_uid=_read_procedural_var_uid(data, "sample_c_mode_var_uid"),
        omega_sw_var_uid=_read_procedural_var_uid(data, "omega_sw_var_uid"),
        carrier_phase_var_uid=_read_procedural_var_uid(data, "carrier_phase_var_uid"),
    )


def build_procedural_logic_entry(
        data: ProceduralLogicData,
        var_factory: VarFactory | None = None,
) -> ProceduralLogicBase:
    """
    Deserialize one procedural logic entry.

    :param data: Serialized logic config.
    :param var_factory: Optional factory required by entries holding live variables.
    :return: Procedural logic object.
    """
    logic_tpe_text: str = str(data.get("logic_type", data.get("logic_tpe", "")))
    logic_tpe: ProceduralLogicType = ProceduralLogicType(logic_tpe_text)

    if logic_tpe == ProceduralLogicType.ManufacturerNativeController:
        if var_factory is None:
            raise ValueError("Manufacturer native procedural logic requires a VarFactory")
        else:
            pass
        raw_bindings: object = data.get("signal_bindings", None)
        raw_overrides: object = data.get("parameter_overrides", None)
        if not isinstance(raw_bindings, list) or not isinstance(raw_overrides, list):
            raise TypeError("Manufacturer native bindings and overrides must be lists")
        else:
            pass
        signal_bindings: List[IeeeCigreDllSignalBinding] = list()
        raw_binding: object
        for raw_binding in raw_bindings:
            if not isinstance(raw_binding, list) or len(raw_binding) != 5:
                raise TypeError("Manufacturer native signal binding must contain five fields")
            else:
                pass
            is_input_raw: object = raw_binding[0]
            port_ordinal_raw: object = raw_binding[1]
            element_ordinal_raw: object = raw_binding[2]
            var_name_raw: object = raw_binding[3]
            var_uid_raw: object = raw_binding[4]
            if (
                    not isinstance(is_input_raw, bool)
                    or not isinstance(port_ordinal_raw, int)
                    or isinstance(port_ordinal_raw, bool)
                    or not isinstance(element_ordinal_raw, int)
                    or isinstance(element_ordinal_raw, bool)
                    or not isinstance(var_name_raw, str)
                    or not isinstance(var_uid_raw, int)
                    or isinstance(var_uid_raw, bool)
            ):
                raise TypeError("Manufacturer native signal binding has invalid field types")
            else:
                variable: Var | None = find_var_by_persisted_identity(
                    var_dict=var_factory.get_vars_dict(),
                    persisted_uid=var_uid_raw,
                )
                if variable is None:
                    variable = find_var_by_persisted_identity(
                        var_dict=var_factory.get_diff_var_dict(),
                        persisted_uid=var_uid_raw,
                    )
                else:
                    pass
                if variable is None:
                    raise ValueError(
                        f"Manufacturer native signal variable '{var_name_raw}' was not found in VarFactory"
                    )
                else:
                    signal_bindings.append(IeeeCigreDllSignalBinding(
                        is_input=is_input_raw,
                        port_ordinal=port_ordinal_raw,
                        element_ordinal=element_ordinal_raw,
                        variable=variable,
                    ))
        parameter_overrides: List[IeeeCigreDllParameterOverride] = list()
        raw_override: object
        for raw_override in raw_overrides:
            if not isinstance(raw_override, list) or len(raw_override) != 4:
                raise TypeError("Manufacturer native parameter override must contain four fields")
            else:
                pass
            parameter_ordinal_raw: object = raw_override[0]
            data_type_raw: object = raw_override[1]
            fixed_value_raw: object = raw_override[2]
            override_value_raw: object = raw_override[3]
            if (
                    not isinstance(parameter_ordinal_raw, int)
                    or isinstance(parameter_ordinal_raw, bool)
                    or not isinstance(data_type_raw, int)
                    or isinstance(data_type_raw, bool)
                    or not isinstance(fixed_value_raw, bool)
                    or not isinstance(override_value_raw, (int, float, str))
                    or isinstance(override_value_raw, bool)
            ):
                raise TypeError("Manufacturer native parameter override has invalid field types")
            else:
                parameter_overrides.append(IeeeCigreDllParameterOverride(
                    parameter_ordinal=parameter_ordinal_raw,
                    data_type=data_type_raw,
                    fixed_value=fixed_value_raw,
                    value=override_value_raw,
                ))
        return ManufacturerNativeControllerLogic(
            provider_idtag=str(data["provider_idtag"]),
            model_info_sha256=str(data["model_info_sha256"]),
            signal_bindings=tuple(signal_bindings),
            parameter_overrides=tuple(parameter_overrides),
            name=str(data.get("name", "")),
        )
    elif logic_tpe == ProceduralLogicType.ConditionalDiagnostic:
        return _conditional_diagnostic_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.DelayedSwitchEvent:
        return _delayed_switch_event_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.FixedSample:
        return _fixed_sample_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.SampledValue:
        return _sampled_value_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.ScheduledBoundary:
        boundary_data: object = data.get('times', None)
        if not isinstance(boundary_data, list) or any(
                not isinstance(value, (int, float)) or isinstance(value, bool) for value in boundary_data):
            raise TypeError('Scheduled boundaries must be a list of numbers')
        else:
            return ScheduledBoundaryLogic(tuple(float(value) for value in boundary_data), name=str(data.get('name', '')))
    elif logic_tpe == ProceduralLogicType.PeriodicSample:
        return _periodic_sample_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.DelayedStepControl:
        margin_data: object = data.get('pickup_margin_expr', None)
        margin_expr: Expr | None = None
        pause_timer_data: object = data.get('pause_timer', False)
        if not isinstance(pause_timer_data, bool):
            raise TypeError('Delayed step pause_timer must be a boolean')
        else:
            pass
        if isinstance(margin_data, dict):
            decoded_margin: Expr | Comparison = _expr_like_from_dict(margin_data)
            if isinstance(decoded_margin, Expr):
                margin_expr = decoded_margin
            else:
                raise ValueError('Delayed step pickup margin must be a symbolic expression')
        elif margin_data is None:
            pass
        else:
            raise ValueError('Delayed step pickup margin must be a serialized expression')
        return DelayedStepControlLogic(
            output_var_name=str(data['output_var_name']),
            direction_expr=_expr_like_from_dict(_get_expr_like_field(data, 'direction_expr')),
            step_delay=_read_finite_procedural_float(data, 'step_delay'),
            maximum_step=int(_read_finite_procedural_float(data, 'maximum_step')),
            name=str(data.get('name', '')),
            output_var_uid=int(data['output_var_uid']) if data.get('output_var_uid', None) is not None else None,
            pickup_margin_expr=margin_expr, pause_timer=pause_timer_data)
    elif logic_tpe == ProceduralLogicType.SampledPiLimiter:
        return _sampled_pi_limiter_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.PssPTIST3SampledOutput:
        return _pss_ptist3_sampled_output_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.HardSaturation:
        return _hard_saturation_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.TimeDelay:
        return _time_delay_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.MovingAverage:
        return _moving_average_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.WrappedDerivative:
        return _wrapped_derivative_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.GradientLimiter:
        return _gradient_limiter_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.FlipFlop:
        return _flipflop_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.AnalogFlipFlop:
        return _analog_flipflop_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.PickupDropoff:
        return _pickup_dropoff_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.TimedPulse:
        return _timed_pulse_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.ResetOnRisingEdge:
        return _reset_on_rising_edge_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.DelayedThresholdLatch:
        return _delayed_threshold_latch_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.StartupHandover:
        return _startup_handover_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.ValveState:
        return _valve_state_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.ThreePhaseCarrierPwm:
        return _three_phase_carrier_pwm_logic_from_dict(data)
    elif logic_tpe == ProceduralLogicType.ThreePhaseCarrierSampledModulation:
        return _three_phase_carrier_sampled_modulation_logic_from_dict(data)
    else:
        raise ValueError(f"Unsupported procedural logic type '{logic_tpe_text}'")


def procedural_logic_to_dict(entries: List[ProceduralLogicBase]) -> List[ProceduralLogicData]:
    """
    Serialize a list of procedural logic entries.

    :param entries: Logic entries.
    :return: Serialized representation.
    """
    return [procedural_logic_entry_to_dict(entry) for entry in entries]


def procedural_logic_from_dict(
        entries: List[ProceduralLogicData | ProceduralLogicBase],
        var_factory: VarFactory | None = None,
) -> List[ProceduralLogicBase]:
    """
    Deserialize a list of procedural logic entries.

    :param entries: Serialized entries.
    :param var_factory: Optional factory required by entries holding live variables.
    :return: Procedural logic objects.
    """
    normalized_entries: List[ProceduralLogicBase] = list()
    item: object
    raw_key: object
    raw_value: object

    for item in entries:
        if isinstance(item, ProceduralLogicBase):
            normalized_entries.append(item)
        else:
            if isinstance(item, dict):
                normalized_data: ProceduralLogicData = dict()
                for raw_key, raw_value in item.items():
                    if isinstance(raw_key, str):
                        normalized_data[raw_key] = raw_value
                    else:
                        raise TypeError(
                            "Procedural logic keys must be strings"
                        )
                else:
                    pass
                normalized_entries.append(
                    build_procedural_logic_entry(
                        data=normalized_data,
                        var_factory=var_factory,
                    )
                )
            else:
                raise TypeError(
                    "Procedural logic entries must be typed objects or mappings"
                )

    return normalized_entries


def clone_procedural_logic_entries(
        entries: Iterable[ProceduralLogicBase],
        var_mapping: VarRemap,
) -> List[ProceduralLogicBase]:
    """Clone procedural logic entries under a variable remapping.

    :param entries: Source procedural logic entries.
    :param var_mapping: Mapping from old variables/names to remapped expressions.
    :return: Remapped procedural logic entries.
    """
    remapped_entries: List[ProceduralLogicBase] = list()
    entry: ProceduralLogicBase
    for entry in entries:
        remapped_entries.append(entry.remap(var_mapping))
    else:
        pass
    return remapped_entries

def _expand_clock_expression(
        expression: Expr,
        assignments: Dict[int, Expr],
        runtime_parameters: Dict[int, Const | None],
        resolved: Dict[int, Expr | None],
) -> Expr | None:
    """Expand a direct expression whose inputs can be read at the target time.

    :param expression: Expression to resolve through connected variable UIDs.
    :param assignments: Stateless algebraic and selector producers.
    :param runtime_parameters: Parameters already updated at the target time.
    :param resolved: Cache of expanded producers, including failed or cyclic paths.
    :return: Expanded expression, or None if accepted-state data is required.
    """
    substitutions: VarRemap = dict()
    dependency: Var
    for dependency in expression.get_vars():
        if dependency.name == "glob_time":
            # Use the procedural evaluator's target clock rather than an algebraic sample.
            pass
        else:
            if dependency.uid not in resolved:
                # A pending producer is unsafe if it is visited again through feedback.
                resolved[dependency.uid] = None
                producer: Expr | None = assignments.get(dependency.uid, None)
                if producer is not None:
                    resolved[dependency.uid] = _expand_clock_expression(
                        producer, assignments, runtime_parameters, resolved)
                elif dependency.uid in runtime_parameters:
                    # Preserve the live parameter read in the compiled expression.
                    resolved[dependency.uid] = dependency
                else:
                    pass
            else:
                pass
            replacement: Expr | None = resolved[dependency.uid]
            if replacement is None:
                return None
            else:
                substitutions[dependency] = replacement
    return expression.subs(substitutions)


def _align_clock_conditions(
        expression: Expr,
        runtime_parameters: Dict[int, Const | None],
        boundaries: set[float],
) -> Expr:
    """Evaluate direct clock crossings on their right side at aligned RMS boundaries.

    :param expression: Expanded clock-driven selector condition.
    :param runtime_parameters: Current parameter UIDs and known constant baselines.
    :param boundaries: Set receiving the finite clock thresholds.
    :return: Expression using the right-side value at each crossing.
    """
    pending: list[Expr] = list((expression,))
    visited: set[int] = set()
    replacements: VarRemap = dict()
    accepted_time: Var = Var("time")
    node: Expr
    while pending:
        node = pending.pop()
        if id(node) in visited:
            pass
        else:
            visited.add(id(node))
            if isinstance(node, BinOp):
                pending.extend((node.left, node.right))
            elif isinstance(node, UnOp):
                pending.append(node.operand)
            elif isinstance(node, Func2):
                pending.extend((node.arg1, node.arg2))
            elif isinstance(node, Func):
                arg: Expr = node.arg
                if node.op == "heaviside" and isinstance(arg, BinOp) and arg.op == "-":
                    # Comparison.to_expression lowers strict and inclusive predicates
                    # to this sign test, sometimes with an outer complement.
                    rising: bool = isinstance(arg.left, Var) and arg.left.name == "glob_time"
                    clock: Expr = arg.left if rising else arg.right
                    limit: Expr = arg.right if rising else arg.left
                    if isinstance(clock, Var) and clock.name == "glob_time":
                        declared_limit: Expr | None = (
                            runtime_parameters.get(limit.uid, None)
                            if isinstance(limit, Var) else limit.simplify()
                        )
                    else:
                        declared_limit = None
                    if (isinstance(declared_limit, Const)
                            and isinstance(declared_limit.value, (int, float))
                            and math.isfinite(declared_limit.value)):
                        threshold: float = float(declared_limit.value)
                        boundaries.add(threshold)
                        # Match RMS grid alignment when nominal step arithmetic lands a few ulps left.
                        tolerance: float = 10.0 * math.ulp(1.0) * max(1.0, abs(threshold))
                        # The accepted clock equals the target during startup. This
                        # preserves strict PowerFactory predicates at the initial sample.
                        crossing: Expr = (
                            (Const(1.0) - heaviside(Func(clock - limit, "abs") - Const(tolerance)))
                            * heaviside(limit - accepted_time)
                        )
                        replacements[node] = node + (Const(1.0) - node) * crossing if rising else (
                            node * (Const(1.0) - crossing)
                        )
                    else:
                        pass
                else:
                    pass
                pending.append(arg)
            else:
                pass
    return expression.subs(replacements)


def _bind_clock_driven_samples(
        problem: ProceduralProblem,
        entries: list[ProceduralLogicBase],
        direct_algebraics: Dict[Var, Expr],
        runtime_parameters: Dict[int, Const | None],
        boundaries: set[float],
) -> None:
    """Resolve clock-driven sampled logic across already connected RMS blocks.

    :param problem: RMS problem providing finalized constant parameter indexes.
    :param entries: Solver-owned procedural logic copies.
    :param direct_algebraics: Direct assignments from the connected block hierarchy.
    :param runtime_parameters: Parameters already updated at the target time.
    :param boundaries: Set receiving the clock-driven step boundaries.
    :return: None.
    """
    assignments: Dict[int, Expr] = {
        variable.uid: expr for variable, expr in direct_algebraics.items()
    }
    resolved: Dict[int, Expr | None] = dict()
    constants: list[Const] = problem.get_parameters_values()
    uid: int
    index: int
    for uid, index in problem.uid2idx_params.items():
        constant: Const = constants[index]
        if constant.value is not None:
            resolved[uid] = constant
        else:
            pass

    # Expose only memoryless samples as producers. Cascades can use their
    # current conditions regardless of how the blocks were ordered in the DGS.
    samples: list[SampledValueLogic] = list()
    entry: ProceduralLogicBase
    for entry in entries:
        if (isinstance(entry, SampledValueLogic) and not entry.retain_until_accepted
                and entry.output_var_uid is not None):
            source: Expr | Comparison = entry.source_expr
            assignments[entry.output_var_uid] = (
                source.to_expression() if isinstance(source, Comparison) else source
            )
            samples.append(entry)
        else:
            pass

    sample: SampledValueLogic
    for sample in samples:
        sample_uid: int | None = sample.output_var_uid
        assert sample_uid is not None
        expanded: Expr | None = _expand_clock_expression(
            assignments[sample_uid], assignments, runtime_parameters, resolved)
        if expanded is not None and any(var.name == "glob_time" for var in expanded.get_vars()):
            sample.source_expr = _align_clock_conditions(expanded, runtime_parameters, boundaries)
        else:
            pass


def build_boundary_updater_from_block(
        problem: ProceduralProblem,
        runtime_session: ManufacturerNativeRuntimeSessionProtocol | None = None,
        model_mode: int | None = None,
        expression_mode: ProceduralExpressionMode = ProceduralExpressionMode.Compiled,
        direct_algebraics: Dict[Var, Expr] | None = None,
        clock_parameters: Dict[int, Const | None] | None = None,
        clock_boundaries: set[float] | None = None,
) -> Optional[BlockProceduralLogicUpdater]:
    """
    Build an isolated runtime updater from the logic attached to ``problem.sys_block``.

    The block hierarchy is canonical persistent model data. Runtime binding
    must therefore target reconstructed entries so solver-owned objects, such
    as progress signals, cannot become reachable from the persistent model.

    :param problem: Numerical problem containing the root block.
    :param runtime_session: Optional driver-owned manufacturer-native session.
    :param expression_mode: Solver-selected procedural expression execution mode.
    :param model_mode: Exact IEEE/CIGRE RMS or EMT mode number.
    :param direct_algebraics: Optional connected algebraic assignments used in RMS clock chains.
    :param clock_parameters: Optional RMS parameters already evaluated for the target time.
    :param clock_boundaries: Optional destination for aligned clock threshold times.
    :return: Boundary updater or None.
    """
    entries: List[ProceduralLogicBase] = list()
    block: Block
    contract_entry: ProceduralLogicBase
    for block in problem.sys_block.get_all_blocks():
        for contract_entry in block.procedural_logic:
            if isinstance(contract_entry, ProceduralLogicBase):
                entries.append(contract_entry)
            else:
                raise TypeError(
                    "Block procedural entries must be concrete state machines"
                )

    if len(entries) == 0:
        return None

    # Cross the declarative codec boundary for ordinary entries. Native bindings
    # retain live references to canonical model variables, so clone those entries
    # explicitly through an identity structural map instead of serializing them.
    runtime_entries: List[ProceduralLogicBase] = list()
    entry: ProceduralLogicBase
    for entry in entries:
        if isinstance(entry, ManufacturerNativeControllerLogic):
            structural_var_mapping: Dict[int, Var] = dict()
            signal_binding: IeeeCigreDllSignalBinding
            for signal_binding in entry.signal_bindings:
                binding_var: Var = signal_binding.get_variable()
                structural_var_mapping[binding_var.non_mutable_uid] = binding_var
            runtime_entries.append(entry.remap_with_structural_vars(
                var_mapping=dict(),
                structural_var_mapping=structural_var_mapping,
            ))
        else:
            serialized_entry: ProceduralLogicData = procedural_logic_entry_to_dict(entry)
            runtime_entries.append(build_procedural_logic_entry(data=serialized_entry))
    if direct_algebraics is not None and clock_parameters is not None and clock_boundaries is not None:
        _bind_clock_driven_samples(
            problem, runtime_entries, direct_algebraics, clock_parameters, clock_boundaries)
    else:
        pass
    return BlockProceduralLogicUpdater(
        problem=problem,
        logic_entries=runtime_entries,
        runtime_session=runtime_session,
        model_mode=model_mode,
        expression_mode=expression_mode,
    )
