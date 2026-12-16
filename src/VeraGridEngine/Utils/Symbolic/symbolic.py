# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations
import copy
import json
import math
import ast
import os
import builtins
import numpy as np
from enum import Enum
import numba as nb

from typing import Any, Dict, Mapping, Union, List, Sequence, Tuple, Set, Optional

from VeraGridEngine.enumerations import VarPowerFlowReferenceType

# Todo: this type has to be defined somewhere else
NUMBER = Union[int, float, complex]


# -----------------------------------------------------------------------------
# UUID helper
# -----------------------------------------------------------------------------

def _new_uid() -> int:
    """Generate a fresh UUID-v4 value as an integer.

    Large imports create millions of variables, and building a ``uuid.UUID``
    object only to read its ``int`` dominated that cost. This sets the same
    variant and version bits that ``uuid.uuid4().int`` sets, on 16 random bytes.

    :return: UUID-v4 in integer format.
    """
    value: int = int.from_bytes(os.urandom(16), "big")
    # RFC 4122 variant (10xx in bits 62-63) and version 4 (bits 76-79).
    value = (value & ~(0xC000 << 48)) | (0x8000 << 48)
    value = (value & ~(0xF000 << 64)) | (4 << 76)
    return value


# -----------------------------------------------------------------------------
# Generic helpers
# -----------------------------------------------------------------------------


def to_expr(val: "Expr | NUMBER | None") -> "Expr":
    """

    returns an expression

    :param val:
    :type val: Union[VeraGridEngine.Utils.Symbolic.symbolic.Const, VeraGridEngine.Utils.Symbolic.symbolic.Var, int, float, VeraGridEngine.Utils.Symbolic.symbolic.Func, complex, VeraGridEngine.Utils.Symbolic.symbolic.BinOp, VeraGridEngine.Utils.Symbolic.symbolic.DiffVar, VeraGridEngine.Utils.Symbolic.symbolic.UnOp]
    :return:
    :rtype: Union[VeraGridEngine.Utils.Symbolic.symbolic.Const, VeraGridEngine.Utils.Symbolic.symbolic.Var, VeraGridEngine.Utils.Symbolic.symbolic.Func, VeraGridEngine.Utils.Symbolic.symbolic.BinOp, VeraGridEngine.Utils.Symbolic.symbolic.DiffVar, VeraGridEngine.Utils.Symbolic.symbolic.UnOp]
    """
    if isinstance(val, Expr):
        return val
    if isinstance(val, (int, float, complex)):
        return Const(val)
    if val is None:
        return Const(None)
    raise TypeError(f"Cannot convert {val!r} to Expr")


# ----------------------------------------------------------------------------
# Function helpers
# ----------------------------------------------------------------------------


class SharedVarReferenceType:
    __slots__ = ("name", "uid")
    # this class is related to var factory, and a dictionary contains all the "shared vars" that have a certain reference.
    def __init__(self, name: str, uid: int| None = None):
        """Create an identity shared by variables that represent one signal.

        :param name: Human-readable name of the shared signal reference.
        :param uid: Existing reference identifier, or ``None`` to allocate one.
        """
        self.uid: int = _new_uid() if uid is None else uid
        self.name = name

    def __str__(self):
        return self.name

    def __repr__(self):
        return str(self)

    def __eq__(self, other):
        if not isinstance(other, SharedVarReferenceType):
            return NotImplemented
        return self.uid == other.uid

    def __hash__(self):
        return hash(self.uid)


class CmpOp(Enum):
    """
    comparisons
    """
    __slots__ = ()

    LE = "≤"  # ≤
    GE = "≥"  # ≥
    LT = "<"
    GT = ">"
    EQ = "="  # =


class Comparison:
    """
    Symbolic comparison wrapper.

    :param lhs: Left-hand side symbolic expression.
    :param op: Comparison operator.
    :param rhs: Right-hand side symbolic expression or numeric value.
    """

    __slots__ = ("lhs", "op", "rhs")

    def __init__(self, lhs: "Expr", op: CmpOp, rhs: "Expr | NUMBER"):
        """
        Comparison constructor
        :param lhs: Left-hand side
        :param op: operator
        :param rhs: Right-hand side
        """
        self.lhs: Expr = lhs
        self.op: CmpOp = op
        self.rhs: Expr | NUMBER = rhs

    def to_expression(self) -> "Expr":
        """
        Convert the comparison into a heaviside-based 0/1 symbolic expression.

        Strict and inclusive comparisons are exact: ``a < b`` is ``heaviside(b - a)``, ``a <= b`` is
        ``1 - heaviside(a - b)``, ``a > b`` is ``heaviside(a - b)`` and ``a >= b`` is ``1 - heaviside(b - a)``, so
        ``(a < b) + (a >= b)`` and ``(a > b) + (a <= b)`` are 1 for every finite value. This relies on
        ``heaviside(0) = 0`` in every evaluator (see :func:`heaviside`). A NaN operand makes ``<`` and ``>`` 0 and
        ``<=`` and ``>=`` 1. ``a == b`` keeps a two-sided band of 1e-6. Do not shift the strict or inclusive forms: a
        tolerance that a model needs belongs in that model as a named parameter.

        A time comparison such as ``t >= ts`` is evaluated on the solver grid ``t0 + (i + 1) h``, whose points can
        land one rounding unit below ``ts``; it therefore fires at the first grid point not below ``ts``, at most one
        step after the grid point nearest to ``ts``. A saved model stores the lowered expression, so a model saved with
        an earlier lowering keeps it until it is imported again.

        :return: Equivalent symbolic expression.
        """
        rhs_expr: Expr = to_expr(self.rhs)
        if self.op == CmpOp.LT:
            return heaviside(rhs_expr - self.lhs)
        elif self.op == CmpOp.LE:
            return Const(1.0) - heaviside(self.lhs - rhs_expr)
        elif self.op == CmpOp.GT:
            return heaviside(self.lhs - rhs_expr)
        elif self.op == CmpOp.GE:
            return Const(1.0) - heaviside(rhs_expr - self.lhs)
        elif self.op == CmpOp.EQ:
            equality_band: Const = Const(1e-6)
            return heaviside(self.lhs - rhs_expr + equality_band) * heaviside(rhs_expr - self.lhs + equality_band)
        else:
            raise ValueError(f"operator not supported {self.op}")

    def __repr__(self) -> str:
        return f"Comparison(lhs={self.lhs!r}, op={self.op!r}, rhs={self.rhs!r})"

    def subs(self, mapping: Dict["Expr | str", "Expr"]) -> "Comparison":
        rhs_expr: Expr = to_expr(self.rhs)
        return Comparison(self.lhs.subs(mapping), self.op, rhs_expr.subs(mapping))

    def to_residual(self) -> "Expr":
        rhs_expr: Expr = to_expr(self.rhs)
        if self.op in (CmpOp.LE, CmpOp.LT):
            return self.lhs - rhs_expr
        elif self.op in (CmpOp.GE, CmpOp.GT):
            return rhs_expr - self.lhs
        elif self.op == CmpOp.EQ:
            return self.lhs - rhs_expr
        else:
            raise ValueError(f"operator not supported {self.op}")


class Expr:
    """
    Abstract base class for all expression nodes.
    """

    __slots__ = ("uid",)

    def __init__(self, uid: int | None = None):
        """

        :param uid: (optional UID)
        """
        self.uid: int = _new_uid() if uid is None else uid

    def eval(self, **bindings: float | int) -> float | int:  # pragma: no cover – abstract
        """
        Numeric evaluation
        :param bindings:
        :return:
        """
        raise NotImplementedError

    def eval_uid(self, uid_bindings: Dict[int, float]) -> NUMBER:  # pragma: no cover – abstract
        """

        :param uid_bindings:
        :return:
        """
        raise NotImplementedError

    __call__ = eval  # allow f(x=…)

    def diff(self, var: Var | str, order: int = 1, dt: Var | None = None) -> "Expr":
        """
        Differentiation (higher‑order)
        :param var:
        :param order:
        :param dt:
        :return:
        """
        if order < 0:
            raise ValueError("order must be >= 0")
        expr: Expr = self
        for _ in range(order):
            # A controller equation is a shared graph. Keep one derivative per
            # source node, then simplify the resulting graph with the same rule.
            expr = _simplify_expression(
                _differentiate_expression(expr, var, dt, dict()), dict())
        return expr

    def _diff1(self, var: Var | str, dt: Var | None,
               memory: Dict[int, Expr] | None = None) -> Expr:
        raise NotImplementedError

    def simplify(self, memory: Dict[int, Expr] | None = None) -> "Expr":
        """
        Simplification & substitution (no‑ops by default)
        :return:
        """
        return self

    def subs(self, mapping: Dict["Expr | str", "Expr"]) -> "Expr":
        """Substitute expressions while preserving shared subexpressions.

        :param mapping: Expressions or variable names and their replacements.
        :return: Substituted expression with each source node copied once.
        """
        return _substitute_expression(self, mapping, dict())

    def contains_var(self, var: Var) -> bool:
        """
        Check if this expression contains the given variable.
        :param var: Variable to search for.
        :return: True if var is in this expression.
        """
        return False

    def to_dict(self) -> Dict[str, Any]:
        """
        returns a dictionary

        :return:
        :rtype:
        """
        return expr_to_dict(self)

    def to_json(self, **json_kwargs: Any) -> str:
        return json.dumps(self.to_dict(), **json_kwargs)

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Expr | Comparison":
        return dict_to_expr(data)

    @staticmethod
    def from_json(blob: str) -> "Expr | Comparison":
        return dict_to_expr(json.loads(blob))

    # ------------------------------------------------------------------
    # Operator helpers
    # ------------------------------------------------------------------
    def __add__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(self, "+", to_expr(other))

    def __radd__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(to_expr(other), "+", self)

    def __sub__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(self, "-", to_expr(other))

    def __rsub__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(to_expr(other), "-", self)

    def __mul__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(self, "*", to_expr(other))

    def __rmul__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(to_expr(other), "*", self)

    def __truediv__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(self, "/", to_expr(other))

    def __rtruediv__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(to_expr(other), "/", self)

    def __pow__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(self, "**", to_expr(other))

    def __rpow__(self, other: "Expr | NUMBER | None") -> Expr:
        return BinOp(to_expr(other), "**", self)

    def __neg__(self) -> "Expr":
        return UnOp("-", self)

    def __le__(self, other: Expr | NUMBER) -> Comparison:
        return Comparison(self, CmpOp.LE, other)

    def __ge__(self, other: Expr | NUMBER) -> Comparison:
        return Comparison(self, CmpOp.GE, other)

    def __eq__(self, other: Expr | NUMBER) -> Comparison:  # type: ignore[override]
        return Comparison(self, CmpOp.EQ, other)

    def __lt__(self, other: Expr | NUMBER) -> Comparison:
        return Comparison(self, CmpOp.LT, other)

    def __gt__(self, other: Expr | NUMBER) -> Comparison:
        return Comparison(self, CmpOp.GT, other)

    def __str__(self) -> str:  # pragma: no cover – abstract
        """
        Display helper
        :return:
        """
        raise NotImplementedError

    def __repr__(self) -> str:
        return self.__str__()

    def __hash__(self) -> int:
        return hash(self.uid)

    def get_vars(self) -> List["Var"]:
        """
        Get all variables in this expression.
        :return: List of Var objects
        """
        result: Set[Var] = set()
        _collect_vars(self, result)
        return list(result)


# ----------------------------------------------------------------------------------------------------------------------
# Atomic nodes
# ----------------------------------------------------------------------------------------------------------------------


class Const(Expr):
    __slots__ = (
        "value",
        "name",
    )

    # class to represent constants symbolically

    def __init__(self, value: NUMBER | None = None, uid: int | None = None, name: str = ""):
        """Create a symbolic constant node.

        :param value: Numeric constant value, or ``None`` for an undefined constant.
        :param uid: Existing expression identifier, or ``None`` to allocate one.
        :param name: Optional descriptive name used by editors and serializers.
        """
        super().__init__(uid=uid)
        self.value: NUMBER | None = value
        self.name: str = name

    def __deepcopy__(self, memo: Dict[int, Any]) -> "Const":
        """
        Copy the constant while preserving its symbolic UID.

        :param memo: Standard deepcopy memo table.
        :return: Copied constant.
        """
        if id(self) in memo:
            return memo[id(self)]
        else:
            result: Const = Const(self.value, self.uid, self.name)
            memo[id(self)] = result
            return result

    def eval(self, **bindings: NUMBER) -> NUMBER | None:
        return self.value

    def eval_uid(self, uid_bindings: Dict[int, float]) -> NUMBER | None:
        return self.value

    def _diff1(self, var: Var | str, dt: Var | None = None,
               memory: Dict[int, Expr] | None = None) -> "Expr":
        return Const(0)

    def subs(self, mapping: Dict["Expr | str", Expr]) -> Expr:
        if self in mapping:
            return mapping[self]
        if self.name in mapping:
            return mapping[self.name]
        if self.value is None:
            # has_none = False
            # for key in mapping.keys():
            #     if isinstance(key, Const) and key.value is None:
            #         has_none = True
            #         none_key = key
            # if has_none:
            #     return mapping[none_key]

            for key in mapping.keys():
                if isinstance(key, Const) and key.value is None:
                    return mapping[key]

        return self

    def contains_var(self, var: Var) -> bool:
        return False

    def __str__(self) -> str:
        return str(self.value)

    def __repr__(self) -> str:
        return self.__str__()

    def to_dict(self) -> Dict[str, Any]:

        d = super().to_dict()

        d["type"] = "Const"

        if isinstance(self.value, complex):
            d["value"] = [self.value.real, self.value.imag]
            d["kind"] = "complex"
            return d

        if self.value is None:
            d["value"] = None
            d["kind"] = "undefined"
            return d

        d["value"] = self.value
        d["kind"] = "float"
        return d


class VarType(Enum):
    __slots__ = ()

    Parameter = "parameter"
    State = "state"
    Algebraic = "algebraic"
    Differential = "differential"


class Var(Expr):
    """
    Any variable
    """

    __slots__ = ("name", "_ref", "_network_conn", "_shared_ref", "uid", "non_mutable_uid", "diff_var", "base_var", "_origin_var")

    def __init__(self, name: str,
                 reference: VarPowerFlowReferenceType | None = None,
                 network_conn: bool = False,
                 shared_reference: SharedVarReferenceType | None = None,
                 non_mutable_uid: int | None = None,
                 uid: int | None = None,
                 diff_var: Var | None = None,
                 base_var: Var | None = None):

        """
        Create a symbolic variable and its optional identity relationships.

        :param name: Symbol name used in equations and user interfaces.
        :param reference: Optional power-flow reference represented by the variable.
        :param network_conn: Whether the variable belongs to a network connection interface.
        :param shared_reference: Optional identity shared with equivalent signal variables.
        :param non_mutable_uid: Stable physical variable identity.
        :param uid: Current symbolic identifier, or ``None`` to allocate one.
        :param diff_var: Optional derivative variable associated with this base variable.
        :param base_var: Optional state variable associated with this derivative variable.
        """
        super().__init__(uid=uid)
        # Preserve the physical variable identity independently from the
        # mutable UID used to represent the currently connected signal.

        resolved_non_mutable_uid: int

        if non_mutable_uid is None:
            resolved_non_mutable_uid = self.uid
        else:
            resolved_non_mutable_uid = non_mutable_uid

        self.non_mutable_uid: int = resolved_non_mutable_uid
        self.name: str = name
        self._ref: VarPowerFlowReferenceType | None = reference
        self._network_conn: bool = network_conn
        self._shared_ref: SharedVarReferenceType | None = shared_reference

        self.diff_var = diff_var
        self.base_var: Var | None = base_var  # assign reference to base var
        self._origin_var: Var | None = None

        if base_var is not None:
            self.base_var.diff_var = self  # assign reference to me in the base var

    def __deepcopy__(self, memo: Dict[int, Any]) -> "Var":
        """
        Copy a symbolic variable without reusing derivative-chain pointers.

        :param memo: Standard deepcopy memo table.
        :return: Copied variable.
        """
        if id(self) in memo:
            return memo[id(self)]
        else:
            result: Var = Var.__new__(Var)
            memo[id(self)] = result
            if isinstance(self._shared_ref, bool):
                print("")

            result.uid = self.uid
            result.non_mutable_uid = self.non_mutable_uid
            result.name = self.name
            result._shared_ref = self._shared_ref
            result._ref = self._ref
            result._network_conn = self._network_conn
            result.diff_var = copy.deepcopy(self.diff_var, memo)
            result.base_var = copy.deepcopy(self.base_var, memo)
            result._origin_var = None
            if isinstance(result._shared_ref, bool):
                print("")
            return result

    def eval(self, **bindings: float) -> float:
        """
        Evaluate this variable
        :param bindings: dictionary like mapping Var: float
        :return:
        """
        try:
            return bindings[self.name]
        except KeyError as exc:
            raise ValueError(f"No value for variable '{self.name}'.") from exc

    def eval_uid(self, uid_bindings: Dict[int, float]) -> float:
        """
        Evaluate using the uid
        :param uid_bindings:
        :return:
        """
        try:
            return uid_bindings[self.uid]
        except KeyError as exc:
            raise ValueError(f"No value for uid '{self.uid}'.") from exc

    def subs(self, mapping: Dict[Expr | str, Expr]) -> Expr:
        """
        Substitute this variable
        :param mapping:
        :return:
        """
        if self in mapping:
            return mapping[self]
        if self.name in mapping:
            return mapping[self.name]
        return self

    def contains_var(self, var: Var) -> bool:
        return self.uid == var.uid

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return self.name

    def set_name(self, name: str) -> None:
        """
        Change the variable name without changing the symbolic identity.

        :param name: New variable name.
        :return: None.
        """
        # Only the display and serialization name changes here. The variable
        # identity remains tied to the existing uid fields.
        self.name = name

    def __eq__(self, other: Any) -> bool | Comparison:
        # Var comparison using the uid
        if isinstance(other, Var):
            return self.uid == other.uid

        # Symbolic comparison between any expression Expr or float or int
        if isinstance(other, Expr) or isinstance(other, (int, float)):
            return Comparison(self, CmpOp.EQ, other)

        return NotImplemented

    @staticmethod
    def parse(data: Dict[str, Any]) -> "Var":
        """
        Parse the data
        :param data:
        :return:
        """
        # reconstruct base_var
        base_data = data["base_var"]
        base_var = dict_to_expr(base_data)
        if not isinstance(base_var, Var):
            raise TypeError("base_var must be a Var")

        obj = Var(name=data["name"], base_var=base_var)
        obj.uid = data["uid"]
        return obj

    @property
    def network_conn(self) -> bool:
        return self._network_conn

    @property
    def diff_order(self) -> int:
        order = 0
        var = self
        while var.base_var is not None:
            var = var.base_var
            order += 1
        return order

    @property
    def origin_var(self) -> Var:

        if self._origin_var is None:
            # lazy evaluation, since this is tied to the base var, we do it only once
            self._origin_var = self.base_var
            while self._origin_var.base_var is not None:
                self._origin_var = self._origin_var.base_var

        return self._origin_var

    @property
    def shared_ref(self) -> SharedVarReferenceType | None:
        return self._shared_ref

    @shared_ref.setter
    def shared_ref(self, val: SharedVarReferenceType) -> None:
        if isinstance(val, SharedVarReferenceType):
            self._shared_ref = val
        else:
            raise ValueError(f"RMS model cannot accept {val}")

    @property
    def ref(self) -> VarPowerFlowReferenceType | None:
        return self._ref

    @ref.setter
    def ref(self, val: VarPowerFlowReferenceType) -> None:
        """Set the typed physical-network reference of this variable.

        :param val: Physical-network reference to assign.
        :return: None.
        """
        if isinstance(val, VarPowerFlowReferenceType):
            self._ref = val
        else:
            raise ValueError(f"Symbolic variable cannot accept reference {val}")

    def _diff1(self, var: Var | str, dt: Var | None = None,
               memory: Dict[int, Expr] | None = None) -> Expr:
        """
        differentiation
        :param var:
        :type var: VeraGridEngine.Utils.Symbolic.symbolic.Var
        :param dt:
        :type dt: Union[None, VeraGridEngine.Utils.Symbolic.symbolic.Var]
        :return:
        :rtype: Union[VeraGridEngine.Utils.Symbolic.symbolic.Const, None, VeraGridEngine.Utils.Symbolic.symbolic.BinOp]
        """
        target_uid: int | None = None
        target_name: str | None = None
        if isinstance(var, Var):
            target_uid = var.uid
            target_name = var.name
        else:
            target_name = var

        if dt is None or self.base_var is None:
            if target_uid is not None:
                return Const(1 if self.uid == target_uid else 0)
            else:
                return Const(1 if self.name == target_name else 0)
        elif self.base_var is not None:
            # ∂(dx/dt)/∂x = 1/h
            if target_uid is not None and target_uid == self.uid:
                return Const(1)
            elif target_uid is not None and target_uid == self.base_var.uid:
                # Differentiating by immediate base: return 1/dt
                return Const(1) / dt
            elif target_uid is not None and target_uid == self.origin_var.uid:
                # Differentiating by origin (root) variable: apply chain rule
                # This happens for nested diff vars like d2x when diff'ing by x
                result = (Const(1) / dt) * self.base_var.diff(var, dt=dt)
                return result
            elif target_uid is None and target_name == self.name:
                return Const(1)
            elif target_uid is None and target_name == self.base_var.name:
                return Const(1) / dt
            elif target_uid is None and target_name == self.origin_var.name:
                result = (Const(1) / dt) * self.base_var.diff(var, dt=dt)
                return result
            else:
                return Const(0)

    def populate_initial_lag(self, x0: float, dx0: np.ndarray, lag_x: float, dt: Const) -> NUMBER:
        """

        Populate the numeric lag state for the current derivative order.

        :param x0: Initial state value.
        :param dx0:
        :param lag_x: Current lag value used as accumulation base.
        :param dt:
        :return: Numeric lag initialization value.
        """
        # Initialize the lag from the supplied state and derivative samples.
        diff_order: int = self.diff_order
        result: float = x0 if lag_x == 0.0 else lag_x
        if dt is None or dt.value is None:
            dt_value: float = 1.0
        else:
            dt_value = dt.value

        index: int
        for index in range(diff_order):
            result += (dt_value ** (index + 1)) * ((-1.0) ** (index + 1)) * float(dx0[index])

        return result

    def approximation_expr(self, dt: Optional[Var | None], central: bool = False) -> Tuple[Expr, int]:
        """
        Computes the n-th backward finite difference approximation of the derivative
        using the closed-form backward difference formula.
        """
        origin_name = self.origin_var.name
        lag_var_0 = self.origin_var
        if dt is None:
            dt = Const(1.0)
        origin_name = self.origin_var.name
        lag_total = self.diff_order
        if self.diff_order == 1 and central:
            lag_var_2 = Var("aux_2")
            return (lag_var_0 - lag_var_2) / (2 * dt), lag_total

        # Compute the sum: ∑_{i=0}^{n} (-1)^i * C(n, i) * f(x - i*dt)
        terms: List[Expr] = list()
        minus1: Const = Const(-1)

        for i in range(lag_total + 1):
            if i == 0:
                lag_var = lag_var_0
            else:
                lag_var = Var(name=f"{origin_name}_lag_{i}")
            coeff = minus1 ** i * Const(math.comb(lag_total, i))
            terms.append(coeff * lag_var)

        finite_diff_sum = sum(terms)

        # Divide by dt^n for n-th derivative
        result = finite_diff_sum / (dt ** lag_total)
        return result.simplify(), lag_total

    def __hash__(self) -> int:
        return hash(self.uid)


def get_expr_factors(expr: Expr, memory: Dict[int, Expr] | None = None) -> List[Expr]:
    """
    Extract multiplicative factors of an expression.

    :param expr: Expression to factorize.
    :param memory: Optional simplification memoization table keyed by node identity.
    :return: List of multiplicative factor expressions.
    """
    cache: Dict[int, Expr] = dict() if memory is None else memory
    if isinstance(expr, BinOp) and expr.op == '*':
        # Use _simplify_expression with the shared cache so DAG subexpressions
        # are not re-traversed exponentially without memoization.
        return (
            get_expr_factors(_simplify_expression(expr.left, cache), cache)
            + get_expr_factors(_simplify_expression(expr.right, cache), cache)
        )
    # Limited expansion of integer powers
    elif isinstance(expr, BinOp) and expr.op == '**':
        base: Expr = _simplify_expression(expr.left, cache)
        exp_: Expr = _simplify_expression(expr.right, cache)

        if isinstance(exp_, Const):
            n = exp_.value
            if isinstance(n, int) and n >= 1:
                return get_expr_factors(base, cache) * n
            else:
                pass
        else:
            pass

        # otherwise: keep power atomic
        return [expr]
    else:
        return [expr]


def build_mul(factors: List[Expr]) -> Expr:
    """

    :param factors:
    :type factors: List[Expr]
    :return:Expr
    """
    if not factors:
        return Const(1)
    expr = factors[0]
    for f in factors[1:]:
        expr = expr * f
    return expr


class BinOp(Expr):
    """
    Binary operation expression
    """

    __slots__ = ("op", "left", "right")

    def __init__(self, left: Expr, op: str, right: Expr, uid: int | None = None):
        """
        Create a symbolic binary-operation node.

        :param left: Symbolic expression on the left-hand side.
        :param op: Supported binary operator token.
        :param right: Symbolic expression on the right-hand side.
        :param uid: Existing expression identifier, or ``None`` to allocate one.
        """
        super().__init__(uid=uid)
        self.op: str = op
        self.left: Expr = left
        self.right: Expr = right

    def eval(self, **bindings: NUMBER) -> NUMBER:
        """
        Evaluation using names
        :param bindings:
        :return:
        """
        # return self._impl[self.op](self.left.eval(**bindings), self.right.eval(**bindings))
        if self.op == "+":
            return self.left.eval(**bindings) + self.right.eval(**bindings)
        elif self.op == "-":
            return self.left.eval(**bindings) - self.right.eval(**bindings)
        elif self.op == "*":
            return self.left.eval(**bindings) * self.right.eval(**bindings)
        elif self.op == "/":
            return self.left.eval(**bindings) / self.right.eval(**bindings)
        elif self.op == "**":
            return self.left.eval(**bindings) ** self.right.eval(**bindings)
        else:
            raise ValueError(f"operation {self.op} not implemented")

    def __deepcopy__(self, memo: Dict[int, Any]) -> "BinOp":
        """
        Copy the binary operation while preserving shared child identity.

        :param memo: Standard deepcopy memo table.
        :return: Copied binary operation.
        """
        if id(self) in memo:
            return memo[id(self)]
        else:
            result: BinOp = BinOp(
                left=copy.deepcopy(self.left, memo),
                op=self.op,
                right=copy.deepcopy(self.right, memo),
                uid=self.uid,
            )
            memo[id(self)] = result
            return result

    def eval_uid(self, uid_bindings: Dict[int, float]) -> NUMBER:
        """
        Evaluate using uuid's
        :param uid_bindings:
        :return:
        """
        # return self._impl[self.op](self.left.eval_uid(uid_bindings), self.right.eval_uid(uid_bindings))
        return _eval_uid_graph(self, uid_bindings, dict())

    def _diff1(self, var: Var | str, dt: Var | None = None,
               memory: Dict[int, Expr] | None = None) -> Expr:
        """
        Differentiation of this expression w.r.t var
        :param var: variable to differentiate with respect to
        :return: Expression
        """
        u, v = self.left, self.right
        cache: Dict[int, Expr] = dict() if memory is None else memory
        du: Expr = _differentiate_expression(u, var, dt, cache)
        dv: Expr = _differentiate_expression(v, var, dt, cache)
        du_zero: bool = isinstance(du, Const) and du.value == 0
        dv_zero: bool = isinstance(dv, Const) and dv.value == 0
        # Short-circuit zero derivatives before building BinOp nodes so we avoid
        # allocating dead expressions and UIDs that simplify() would discard.
        if self.op == "+":
            if du_zero and dv_zero:
                return Const(0)
            elif du_zero:
                return dv
            elif dv_zero:
                return du
            else:
                return du + dv
        if self.op == "-":
            if du_zero and dv_zero:
                return Const(0)
            elif du_zero:
                return -dv
            elif dv_zero:
                return du
            else:
                return du - dv
        if self.op == "*":
            if du_zero and dv_zero:
                return Const(0)
            elif du_zero:
                if isinstance(u, Const) and u.value == 1:
                    return dv
                else:
                    return u * dv
            elif dv_zero:
                if isinstance(v, Const) and v.value == 1:
                    return du
                else:
                    return du * v
            else:
                return du * v + u * dv
        if self.op == "/":
            if du_zero and dv_zero:
                return Const(0)
            elif du_zero:
                return (-u * dv) / (v ** Const(2))
            elif dv_zero:
                return du / v
            else:
                return (du * v - u * dv) / (v ** Const(2))
        if self.op == "**":
            # Share one simplification cache between du and dv and skip already
            # constant derivatives to avoid redundant DAG traversals.
            simp_cache: Dict[int, Expr] = dict()
            if not isinstance(du, Const):
                du = _simplify_expression(du, simp_cache)
            else:
                pass
            if not isinstance(dv, Const):
                dv = _simplify_expression(dv, simp_cache)
            else:
                pass
            if isinstance(v, Const) and v.value is not None:
                # numeric exponent
                return Const(v.value) * (u ** Const(v.value - 1)) * du
            elif isinstance(dv, Const) and dv.value == 0:
                # A parameter-valued exponent is constant with respect to a
                # state derivative. Avoid the removable log(0) and 0/0 terms.
                if isinstance(du, Const) and du.value == 0:
                    return Const(0)
                else:
                    return v * (u ** (v - Const(1))) * du
            else:
                # exponent depending on var: d(u**v) = v*u**(v-1)*du + u**v*log(u)*dv;
                # the base partial has no log or division, so it stays finite at negative
                # and zero bases wherever u**v is real
                return v * (u ** (v - Const(1))) * du + self * log(u) * dv
        raise ValueError("Unsupported operator for diff")

    def simplify(self, memory: Dict[int, Expr] | None = None) -> Expr:
        """
        Simplify expression
        :return: Simplified expression
        """
        cache: Dict[int, Expr] = dict() if memory is None else memory
        l: Expr = _simplify_expression(self.left, cache)
        r: Expr = _simplify_expression(self.right, cache)
        if isinstance(l, Const) and isinstance(r, Const):
            if self.op == "+":
                return Const(r.value + l.value)
            elif self.op == "-":
                return Const(l.value - r.value)
            elif self.op == "*":
                return Const(r.value * l.value)
            elif self.op == "/":
                if r.value != 0:
                    return Const(l.value / r.value)
                else:
                    raise ZeroDivisionError("Division by zero")
            elif self.op == "**":
                return Const(l.value ** r.value)
            else:
                raise ValueError(f"operation {self.op} not implemented")

        if self.op == "+":
            if isinstance(l, Const) and l.value == 0:
                return r
            if isinstance(r, Const) and r.value == 0:
                return l

        if self.op == "-":
            if isinstance(l, Const) and l.value == 0:
                return -r
            if isinstance(r, Const) and r.value == 0:
                return l
            if l.uid == r.uid:
                return Const(0)

        if self.op == "*":
            for a, b in ((l, r), (r, l)):
                if isinstance(a, Const):
                    if a.value == 0:
                        return Const(0)
                    if a.value == 1:
                        return b

        if self.op == "**" and isinstance(r, Const):
            if r.value == 1:
                return l
            if r.value == 0:
                return Const(1)

        if self.op == '/':
            if isinstance(l, Const) and l.value == 0:
                return Const(0)
            elif isinstance(r, Const) and r.value == 1:
                return l
            elif l.uid == r.uid:
                return Const(1)
            else:
                num_factors = get_expr_factors(l, cache)
                den_factors = get_expr_factors(r, cache)

                new_num: List[Expr] = list()
                new_den = den_factors.copy()

                for f in num_factors:
                    for idx_g, g in enumerate(new_den):
                        if f.uid == g.uid:  # or f == g if structural equality
                            new_den.pop(idx_g)
                            break
                    else:
                        new_num.append(f)

                num_expr = build_mul(new_num)
                den_expr = build_mul(new_den)

                if isinstance(den_expr, Const) and den_expr.value == 1:
                    return num_expr
                else:
                    pass
                # Preserve existing nodes when no factor cancelled and children
                # are unchanged so simplify() does not allocate redundant UIDs.
                if len(new_num) == len(num_factors):
                    if l is self.left and r is self.right:
                        return self
                    else:
                        return BinOp(l, "/", r)
                else:
                    return BinOp(num_expr, '/', den_expr)

        if l is self.left and r is self.right:
            return self
        else:
            return BinOp(l, self.op, r)

    def contains_var(self, var: Var) -> bool:
        return _contains_var(self, var)

    def __str__(self) -> str:
        return f"({self.left}) {self.op} ({self.right})"

    def __repr__(self) -> str:
        return self.__str__()

    def __print__(self) -> str:
        return self.__str__()

class UnOp(Expr):
    """
    Unary operation expression
    """

    __slots__ = ("op", "operand",)

    def __init__(self, op: str, operand: Expr, uid: int | None = None):
        """
        Create a symbolic unary-operation node.

        :param op: Supported unary operator token.
        :param operand: Symbolic expression to which the operator is applied.
        :param uid: Existing expression identifier, or ``None`` to allocate one.
        """
        super().__init__(uid=uid)
        self.op: str = op
        self.operand = operand

    def eval(self, **bindings: NUMBER) -> NUMBER:
        """

        :param bindings:
        :return:
        """
        val = self.operand.eval(**bindings)
        return -val if self.op == "-" else math.nan

    def __deepcopy__(self, memo: Dict[int, Any]) -> "UnOp":
        """
        Copy the unary operation while preserving shared child identity.

        :param memo: Standard deepcopy memo table.
        :return: Copied unary operation.
        """
        if id(self) in memo:
            return memo[id(self)]
        else:
            result: UnOp = UnOp(
                op=self.op,
                operand=copy.deepcopy(self.operand, memo),
                uid=self.uid,
            )
            memo[id(self)] = result
            return result

    def eval_uid(self, uid_bindings: Dict[int, NUMBER]) -> NUMBER:
        """
        Evaluate using node UIDs with DAG memoization.

        :param uid_bindings: Mapping from variable UID to numeric value.
        :return: Numeric evaluation result.
        """
        return _eval_uid_graph(self, uid_bindings, dict())

    def _diff1(self, var: Var | str, dt: Var | None = None,
               memory: Dict[int, Expr] | None = None) -> "Expr":
        """

        :param var:
        :return:
        """
        if self.op == "-":
            cache: Dict[int, Expr] = dict() if memory is None else memory
            return -_differentiate_expression(self.operand, var, dt, cache)
        else:
            raise ValueError(f"Unknown operand {self.op}")

    def simplify(self, memory: Dict[int, Expr] | None = None) -> Expr:
        """

        :return:
        """
        cache: Dict[int, Expr] = dict() if memory is None else memory
        opr: Expr = _simplify_expression(self.operand, cache)
        if isinstance(opr, Const):
            return Const(-opr.value)
        elif self.op == "-" and isinstance(opr, UnOp) and opr.op == "-":
            # Fold double negation (-(-x) -> x) produced by repeated diff() passes.
            return opr.operand
        else:
            pass
        # Reuse self when the operand did not change to avoid allocating a new node.
        if opr is self.operand:
            return self
        else:
            return UnOp(self.op, opr)

    def contains_var(self, var: Var) -> bool:
        return _contains_var(self, var)

    def __str__(self) -> str:
        return f"{self.op}({self.operand})"

    def __repr__(self) -> str:
        return self.__str__()

    @staticmethod
    def parse(data: Dict[str, Any]) -> Expr:
        obj = UnOp(data["op"], dict_to_expr(data["operand"]))
        obj.uid = data["uid"]
        return obj

    def to_dict(self) -> Dict[str, Any]:
        """

        :return:
        """
        d = super().to_dict()
        d["type"] = "UnOp"
        d["op"] = self.op
        d["operand"] = self.operand.to_dict()
        return d


# ----------------------------------------------------------------------------------------------------------------------
# Functional nodes
# ----------------------------------------------------------------------------------------------------------------------
@nb.jit
def heaviside_num(x):
    """
    Numeric heaviside: 1 for x > 0, else 0 (also at x = 0 and for NaN).

    Comparison.to_expression relies on heaviside(0) = 0; the JIT header, the FMU C runtimes (vg_heaviside) and the
    GSLV native EMT evaluator (opcode Heaviside) implement the same rule.
    """
    return (x > 0) * 1.0


def get_namespace() -> Dict[str, Any]:
    """
    Build the evaluation namespace used by generated expressions.

    :return: Namespace dictionary for generated expressions.
    """
    namespace: Dict[str, Any] = dict()
    namespace["math"] = math
    namespace["np"] = np
    namespace["nb"] = nb
    namespace["_heaviside"] = heaviside_num
    return namespace


def _evaluate_unary_function(op: str, value: NUMBER) -> NUMBER:
    """
    Evaluate a unary symbolic function explicitly by operator name.

    :param op: Function operator name.
    :param value: Numeric argument.
    :return: Numeric function result.
    """
    if op == "sin":
        return math.sin(value)
    elif op == "cos":
        return math.cos(value)
    elif op == "tan":
        return math.tan(value)
    elif op == "exp":
        return np.exp(value)
    elif op == "log":
        if np.iscomplexobj(value):
            return np.log(value)
        else:
            return math.log(value)
    elif op == "log10":
        if np.iscomplexobj(value):
            return np.log10(value)
        else:
            return math.log10(value)
    elif op == "sqrt":
        return math.sqrt(value)
    elif op == "asin":
        return math.asin(value)
    elif op == "acos":
        return math.acos(value)
    elif op == "atan":
        return math.atan(value)
    elif op == "sinh":
        return math.sinh(value)
    elif op == "cosh":
        return math.cosh(value)
    elif op == "tanh":
        return math.tanh(value)
    elif op == "floor":
        return math.floor(value)
    elif op == "ceil":
        return math.ceil(value)
    elif op == "round":
        return builtins.round(value)
    elif op == "real":
        return np.real(value)
    elif op == "imag":
        return np.imag(value)
    elif op == "conj":
        return np.conj(value)
    elif op == "angle":
        return np.angle(value)
    elif op == "abs":
        return builtins.abs(value)
    elif op == "heaviside":
        return heaviside_num(float(value))
    elif op == "rand":
        return np.random.rand()
    else:
        raise ValueError(f"Unknown unary function '{op}'")


def _differentiate_unary_function(op: str, u: Expr, du: Expr) -> Expr:
    """
    Differentiate a unary symbolic function explicitly by operator name.

    :param op: Function operator name.
    :param u: Original symbolic argument.
    :param du: Derivative of the symbolic argument.
    :return: Symbolic derivative.
    """
    if op == "sin":
        return sin_diff(u, du)
    elif op == "cos":
        return cos_diff(u, du)
    elif op == "tan":
        return tan_diff(u, du)
    elif op == "exp":
        return exp_diff(u, du)
    elif op == "log":
        return log_diff(u, du)
    elif op == "log10":
        return log10_diff(u, du)
    elif op == "sqrt":
        return sqrt_diff(u, du)
    elif op == "asin":
        return asin_diff(u, du)
    elif op == "acos":
        return acos_diff(u, du)
    elif op == "atan":
        return atan_diff(u, du)
    elif op == "sinh":
        return sinh_diff(u, du)
    elif op == "cosh":
        return cosh_diff(u, du)
    elif op == "tanh":
        return tanh_diff(u, du)
    elif op in {"floor", "ceil", "round", "rand"}:
        # Stepwise and stochastic functions have zero symbolic derivative.
        return Const(0.0)
    elif op == "abs":
        return abs_diff(u, du)
    elif op == "heaviside":
        return heaviside_diff(u, du)
    elif op == "real":
        # RMS unknowns are real coordinates even when intermediate power and
        # voltage expressions are complex, so projection commutes with d/dx.
        return real(du)
    elif op == "imag":
        return imag(du)
    elif op == "conj":
        # Conjugation commutes with a real-coordinate derivative. This is not
        # a holomorphic derivative with respect to a complex unknown.
        return conj(du)
    else:
        raise ValueError(f"No derivative defined for {op}")


def _evaluate_binary_function(name: str, arg1: NUMBER | None, arg2: NUMBER | None) -> NUMBER:
    """
    Evaluate a binary symbolic function explicitly by function name.

    :param name: Function name.
    :param arg1: First numeric argument.
    :param arg2: Second numeric argument.
    :return: Numeric function result.
    """
    if arg1 is None:
        raise ValueError(f"Argument '{arg1}' cannot be None")
    if arg2 is None:
        raise ValueError(f"Argument '{arg2}' cannot be None")
    if name == "atan2":
        return np.arctan2(arg1, arg2)
    elif name == "min":
        return np.minimum(arg1, arg2)
    elif name == "max":
        return np.maximum(arg1, arg2)
    else:
        raise ValueError(f"Unknown binary function '{name}'")


def binary_function_to_ad_python(name: str, arg1: str, derivative1: str,
                                 arg2: str, derivative2: str) -> Tuple[str, str]:
    """Emit binary values and JVPs using the symbolic derivative conventions.

    :param name: Supported binary symbolic function name.
    :param arg1: Source for the first argument value.
    :param derivative1: Source for its directional derivative.
    :param arg2: Source for the second argument value.
    :param derivative2: Source for its directional derivative.
    :return: Value source and directional derivative source.
    """
    if name not in ("min", "max", "atan2"):
        raise NotImplementedError(f"Binary function '{name}' is not supported in AD")
    else:
        pass
    value: str = binary_function_to_python(name, arg1, arg2)
    zero_sources: Tuple[str, ...] = ("0.0", "0", "0.00", "(-0.0)")
    first_zero: bool = derivative1 in zero_sources
    second_zero: bool = derivative2 in zero_sources
    derivative: str
    if first_zero and second_zero:
        # Constant arguments do not evaluate a possibly singular derivative formula.
        derivative = "0.0"
    elif name == "atan2":
        numerator: str
        if first_zero:
            numerator = f"(-({arg1}) * ({derivative2}))"
        elif second_zero:
            numerator = f"(({arg2}) * ({derivative1}))"
        else:
            numerator = f"(({arg2}) * ({derivative1}) - ({arg1}) * ({derivative2}))"
        # Match Func2._diff1(): keep the exact analytical derivative for nonzero
        # (arg1, arg2), and replace an exact zero denominator with 1.0 (not an
        # epsilon) so (0, 0) yields 0.0 instead of 0/0 = NaN.
        denom_raw: str = f"(({arg1}) ** 2 + ({arg2}) ** 2)"
        denom_nonzero: str = f"(_heaviside({denom_raw}) + _heaviside(-({denom_raw})))"
        effective_denom: str = f"({denom_nonzero} * {denom_raw} + (1.0 - {denom_nonzero}) * 1.0)"
        derivative = f"({numerator} / {effective_denom})"
    else:
        first_gate: str
        second_gate: str
        if name == "min":
            first_gate = f"_heaviside(({arg2}) - ({arg1}))"
            second_gate = f"_heaviside(({arg1}) - ({arg2}))"
        else:
            first_gate = f"_heaviside(({arg1}) - ({arg2}))"
            second_gate = f"_heaviside(({arg2}) - ({arg1}))"
        # H(0)=0 matches Func2._diff1(), including equal limiter arguments.
        if first_zero:
            derivative = f"({second_gate} * ({derivative2}))"
        elif second_zero:
            derivative = f"({first_gate} * ({derivative1}))"
        else:
            derivative = f"({first_gate} * ({derivative1}) + {second_gate} * ({derivative2}))"
    return value, derivative


def binary_function_to_python(name: str, arg1: str, arg2: str) -> str:
    """
    Emit the NumPy source for one binary symbolic function.

    Legacy files may contain ``Func2`` nodes named ``min`` or ``max``.  Those
    names represent two-operand element-wise operations, whereas ``np.min``
    and ``np.max`` interpret their second positional argument as an axis.
    Keeping the mapping here shared by every code-generation path prevents the
    same persisted expression from acquiring different runtime semantics.

    :param name: Symbolic binary function name.
    :param arg1: Generated source for the first argument.
    :param arg2: Generated source for the second argument.
    :return: NumPy-compatible Python expression source.
    """
    if name == "atan2":
        source: str = f"np.arctan2({arg1}, {arg2})"
    elif name == "min":
        source = f"np.minimum({arg1}, {arg2})"
    elif name == "max":
        source = f"np.maximum({arg1}, {arg2})"
    else:
        source = f"np.{name}({arg1}, {arg2})"

    return source


class Func(Expr):
    __slots__ = ("op", "arg")

    def __init__(self, arg: Expr, op: str = "", uid: int | None = None):
        """
        Create a symbolic single-argument function node.

        :param arg: Symbolic argument passed to the function.
        :param op: Supported function name.
        :param uid: Existing expression identifier, or ``None`` to allocate one.
        """
        super().__init__(uid=uid)
        self.op: str = op
        self.arg: Expr = arg

    # --- evaluation ----------------------------------------------------------
    def eval(self, **bindings: NUMBER) -> NUMBER:
        return _evaluate_unary_function(self.op, self.arg.eval(**bindings))

    def __deepcopy__(self, memo: Dict[int, Any]) -> "Func":
        """
        Copy the unary function node while preserving shared child identity.

        :param memo: Standard deepcopy memo table.
        :return: Copied unary function node.
        """
        if id(self) in memo:
            return memo[id(self)]
        else:
            result: Func = Func(
                arg=copy.deepcopy(self.arg, memo),
                op=self.op,
                uid=self.uid,
            )
            memo[id(self)] = result
            return result

    def eval_uid(self, uid_bindings: Dict[int, NUMBER]) -> NUMBER:
        return _eval_uid_graph(self, uid_bindings, dict())

    @staticmethod
    def parse(data: Dict[str, Any]) -> Expr:
        op = data["op"]
        if op is None:
            op = data["name"]
        obj = Func(dict_to_expr(data["arg"]), op)
        obj.uid = data["uid"]
        return obj

    def to_dict(self) -> Dict[str, Any]:
        """

        :return:
        """
        d = super().to_dict()
        d["type"] = "Func"
        d["op"] = self.op
        d["arg"] = self.arg.to_dict()
        return d

    # --- differentiation (chain rule) ---------------------------------------
    def _diff1(self, var: Var | str, dt: Var | None = None,
               memory: Dict[int, Expr] | None = None) -> "Expr":
        u = self.arg
        cache: Dict[int, Expr] = dict() if memory is None else memory
        du: Expr = _differentiate_expression(u, var, dt, cache)
        if isinstance(du, Const) and du.value == 0:
            return Const(0)
        else:
            return _differentiate_unary_function(self.op, u, du)

    def simplify(self, memory: Dict[int, Expr] | None = None) -> "Expr":
        """
        Simplify the unary function argument and fold constant operands.

        :param memory: Optional memoization table keyed by node identity.
        :return: Folded constant or simplified unary function node.
        """
        cache: Dict[int, Expr] = dict() if memory is None else memory
        # Simplify the child first so constant subexpressions can fold upward.
        arg_s: Expr = _simplify_expression(self.arg, cache)

        if isinstance(arg_s, Const) and arg_s.value is not None and self.op != "rand":
            # Fold deterministic constant arguments, keeping domain errors symbolic.
            try:
                return Const(_evaluate_unary_function(self.op, arg_s.value))
            except (ValueError, ZeroDivisionError):
                pass
        else:
            pass

        # Reuse self when the argument did not change to avoid allocating a new node.
        if arg_s is self.arg:
            return self
        else:
            return Func(arg_s, self.op)

    def contains_var(self, var: Var) -> bool:
        return _contains_var(self, var)

    def __str__(self) -> str:
        return f"{self.op}({self.arg})"

    def __repr__(self) -> str:
        return self.__str__()


def _symbolic_abs(x: Expr) -> Expr:
    """
    Create a symbolic absolute-value expression.

    :param x: Symbolic argument.
    :return: Symbolic absolute-value node.
    """
    return Func(to_expr(x), "abs")


def abs_diff(u: Expr, du: Expr) -> Expr:
    """Differentiate absolute value with zero slope at the origin.

    :param u: Absolute-value argument.
    :param du: Derivative of the argument.
    :return: Signed analytic derivative.
    """
    return (heaviside(u) - heaviside(-u)) * du


def real(x: Expr) -> Expr:
    return Func(to_expr(x), "real")


def imag(x: Expr) -> Expr:
    return Func(to_expr(x), "imag")


def conj(x: Expr) -> Expr:
    return Func(to_expr(x), "conj")


def angle(x: Expr) -> Expr:
    return Func(to_expr(x), "angle")


def sin(x: Expr) -> Expr:
    return Func(to_expr(x), "sin")


def sin_diff(u: Expr, du: Expr) -> Expr:
    return cos(u) * du


def cos(x: Expr) -> Expr:
    return Func(x, "cos")


def cos_diff(u: Expr, du: Expr) -> Expr:
    return -sin(u) * du


def sec(x: Expr) -> Expr:
    return Const(1) / cos(x)


def tan(x: Expr) -> Expr:
    return Func(to_expr(x), "tan")


def tan_diff(u: Expr, du: Expr) -> Expr:
    return (sec(u) ** Const(2)) * du


def exp(x: Expr) -> Expr:
    return Func(to_expr(x), "exp")


def exp_diff(u: Expr, du: Expr) -> Expr:
    return exp(u) * du


def log(x: Expr) -> Expr:
    return Func(to_expr(x), "log")


def log_diff(u: Expr, du: Expr) -> Expr:
    return du / u


def log10(x: Expr) -> Expr:
    return Func(to_expr(x), "log10")


def log10_diff(u: Expr, du: Expr) -> Expr:
    return du / (u * Const(math.log(10.0)))


def sqrt(x: Expr) -> Expr:
    return Func(to_expr(x), "sqrt")


def sqrt_diff(u: Expr, du: Expr) -> Expr:
    """Differentiate a square root with a finite boundary convention.

    The analytical derivative is retained for strictly positive arguments.
    At zero, where the derivative is not finite, the symbolic runtime uses a
    zero slope. This is the deterministic boundary convention required by
    limited expressions such as ``sqrt(max(x, 0))``.

    :param u: Square-root argument.
    :param du: Derivative of the argument.
    :return: Symbolic derivative that remains finite at zero.
    """
    protected_derivative: Expr = safe_divide(
        numerator=du,
        denominator=Const(2) * sqrt(u),
        zero_denominator_value=Const(1.0),
    )
    return protected_derivative * heaviside(u)


def asin(x: Expr) -> Expr:
    return Func(to_expr(x), "asin")


def asin_diff(u: Expr, du: Expr) -> Expr:
    return du / sqrt(Const(1) - u ** Const(2))


def acos(x: Expr) -> Expr:
    return Func(to_expr(x), "acos")


def acos_diff(u: Expr, du: Expr) -> Expr:
    return -du / sqrt(Const(1) - u ** Const(2))


def atan(x: Expr) -> Expr:
    return Func(to_expr(x), "atan")


def atan_diff(u: Expr, du: Expr) -> Expr:
    return du / (Const(1) + u ** Const(2))


def sinh(x: Expr) -> Expr:
    return Func(to_expr(x), "sinh")


def cosh(x: Expr) -> Expr:
    return Func(to_expr(x), "cosh")


def sinh_diff(u: Expr, du: Expr) -> Expr:
    return cosh(u) * du


def cosh_diff(u: Expr, du: Expr) -> Expr:
    return sinh(u) * du


def tanh(x: Expr) -> Expr:
    return Func(to_expr(x), "tanh")


def tanh_diff(u: Expr, du: Expr) -> Expr:
    return (Const(1) - tanh(u) ** Const(2)) * du


def floor(x: Expr) -> Expr:
    return Func(to_expr(x), "floor")


def ceil(x: Expr) -> Expr:
    return Func(to_expr(x), "ceil")


def round_expr(x: Expr) -> Expr:
    return Func(to_expr(x), "round")


def round(x: Expr) -> Expr:
    return round_expr(x)


def frac(x: Expr) -> Expr:
    expr = to_expr(x)
    return expr - floor(expr)


def heaviside(x: Expr) -> Expr:
    """
    Symbolic heaviside: 1 for x > 0, else 0 (heaviside(0) = 0 in every evaluator; see heaviside_num).

    :param x: Argument expression.
    :return: Heaviside expression.
    """
    return Func(to_expr(x), "heaviside")


def rand(x: Expr) -> Expr:
    return Func(to_expr(x), "rand")


#
# def heaviside(x: Expr):
#     return  _heaviside(x)


def heaviside_diff(u: Expr, du: Expr) -> Expr:
    return Const(0)


def _symbolic_max(x: Expr | NUMBER, y: Expr | NUMBER) -> Expr:
    """
    Build a symbolic maximum expression.

    :param x: First operand.
    :param y: Second operand.
    :return: Symbolic maximum expression.
    """
    x_expr: Expr = to_expr(x)
    y_expr: Expr = to_expr(y)
    return x_expr * heaviside((x_expr - y_expr)) + y_expr * (Const(1) - heaviside((x_expr - y_expr)))


def _symbolic_min(x: Expr | NUMBER, y: Expr | NUMBER) -> Expr:
    """
    Build a symbolic minimum expression.

    :param x: First operand.
    :param y: Second operand.
    :return: Symbolic minimum expression.
    """
    x_expr: Expr = to_expr(x)
    y_expr: Expr = to_expr(y)
    return x_expr * heaviside(y_expr - x_expr) + y_expr * (Const(1) - heaviside(y_expr - x_expr))


def abs(x: Expr) -> Expr:
    """
    Public symbolic absolute-value helper kept for API compatibility.

    :param x: Symbolic argument.
    :return: Symbolic absolute-value node.
    """
    return _symbolic_abs(x)


def max(x: Expr | NUMBER, y: Expr | NUMBER) -> Expr:
    """
    Public symbolic maximum helper kept for API compatibility.

    :param x: First operand.
    :param y: Second operand.
    :return: Symbolic maximum expression.
    """
    return _symbolic_max(x, y)


def min(x: Expr | NUMBER, y: Expr | NUMBER) -> Expr:
    """
    Public symbolic minimum helper kept for API compatibility.

    :param x: First operand.
    :param y: Second operand.
    :return: Symbolic minimum expression.
    """
    return _symbolic_min(x, y)


def atan2(x: Expr, y: Expr) -> Expr:
    return Func2("atan2", to_expr(x), to_expr(y))


def safe_divide(
        numerator: Expr | NUMBER,
        denominator: Expr | NUMBER,
        zero_denominator_value: Expr | NUMBER,
) -> Expr:
    """Build a division that remains defined for an exact zero denominator.

    Non-zero denominators retain ordinary division. The caller must state the
    value that replaces an exact zero denominator so the complete numerical
    rule remains visible at every equation site.

    :param numerator: Dividend expression.
    :param denominator: Divisor expression.
    :param zero_denominator_value: Explicit replacement for an exact zero.
    :return: Symbolic division with an explicit zero-denominator branch.
    """
    numerator_expression: Expr = to_expr(numerator)
    denominator_expression: Expr = to_expr(denominator)
    zero_denominator_expression: Expr = to_expr(zero_denominator_value)
    if (
            isinstance(zero_denominator_expression, Const)
            and zero_denominator_expression.value == 0
    ):
        raise ValueError("zero_denominator_value must be non-zero")
    else:
        pass

    denominator_is_nonzero: Expr = (
        heaviside(denominator_expression)
        + heaviside(-denominator_expression)
    )
    effective_denominator: Expr = (
        denominator_is_nonzero * denominator_expression
        + (Const(1.0) - denominator_is_nonzero)
        * zero_denominator_expression
    )
    return numerator_expression / effective_denominator


def hard_sat(x: Expr, x_min: Expr | NUMBER, x_max: Expr | NUMBER) -> Expr:
    """
    Apply a symbolic hard saturation to an expression.

    :param x: Input expression.
    :param x_min: Lower saturation limit.
    :param x_max: Upper saturation limit.
    :return: Symbolic saturation expression.
    """
    x_min_expr: Expr = to_expr(x_min)
    x_max_expr: Expr = to_expr(x_max)
    return x_min_expr + (x - x_min_expr) * heaviside(x - x_min_expr) - (x - x_max_expr) * heaviside(x - x_max_expr)


def f_exc(In: Expr) -> Expr:
    exp1 = (Const(1) - Const(0.577) * In)
    exp2 = sqrt(max(Const(1e-6), Const(0.75) - In ** 2))
    exp3 = (Const(1.732) - In * Const(1.732))
    b = (exp1 - exp2) * heaviside(Const(0.433) - In)
    c = (exp2 - exp3) * heaviside(Const(0.75) - In)
    d = exp3 * heaviside(Const(1.0) - In)
    return b + c + d


def piecewise(time_var: Expr, t_events: np.ndarray, new_values: np.ndarray, default_value: "Expr | NUMBER | None") -> Expr:
    """
    Symbolic piecewise function.
    Returns default_value before the first event, then switches to
    corresponding new_values after each t_event.

    Parameters
    ----------
    time_var : Expr
        Symbolic time expression
    t_events : np.ndarray
        1D array of event times (must be sorted ascending)
    new_values : np.ndarray
        1D array of values after each event time
    default_value : Any
        Value before the first event
    """
    t_expr = to_expr(time_var)
    result = to_expr(default_value)

    for t_event, new_value in zip(t_events, new_values):
        step = heaviside(t_expr - Const(t_event))
        result = step * to_expr(new_value) + (Const(1) - step) * result

    return result

class Func2(Expr):
    """
    Symbolic binary function node.

    :param name: Binary function name.
    :param arg1: First symbolic argument.
    :param arg2: Second symbolic argument.
    :param uid: Optional node uid.
    """

    __slots__ = ("name", "arg1", "arg2")

    def __init__(self, name: str, arg1: Expr, arg2: Expr, uid: int | None = None):
        """Create a symbolic two-argument function node.

        :param name: Supported binary function name.
        :param arg1: First symbolic function argument.
        :param arg2: Second symbolic function argument.
        :param uid: Existing expression identifier, or ``None`` to allocate one.
        """
        super().__init__(uid=uid)
        self.name: str = name
        self.arg1: Expr = arg1
        self.arg2: Expr = arg2

    def eval(self, **bindings: NUMBER) -> NUMBER:
        return _evaluate_binary_function(self.name, self.arg1.eval(**bindings), self.arg2.eval(**bindings))

    def __deepcopy__(self, memo: Dict[int, Any]) -> "Func2":
        """
        Copy the binary function node while preserving shared child identity.

        :param memo: Standard deepcopy memo table.
        :return: Copied binary function node.
        """
        if id(self) in memo:
            return memo[id(self)]
        else:
            result: Func2 = Func2(
                name=self.name,
                arg1=copy.deepcopy(self.arg1, memo),
                arg2=copy.deepcopy(self.arg2, memo),
                uid=self.uid,
            )
            memo[id(self)] = result
            return result

    def eval_uid(self, uid_bindings: Dict[int, NUMBER]) -> NUMBER:
        return _eval_uid_graph(self, uid_bindings, dict())

    def _diff1(self, var: Var | str, dt: Var | None,
               memory: Dict[int, Expr] | None = None) -> Expr:
        """

        differentiation

        :param var:
        :type var:
        :param dt:
        :type dt:
        :return:
        :rtype:
        """
        x = self.arg1
        y = self.arg2

        cache: Dict[int, Expr] = dict() if memory is None else memory
        dx: Expr = _differentiate_expression(x, var, dt, cache)
        dy: Expr = _differentiate_expression(y, var, dt, cache)

        # short-circuit: constant
        if (
                isinstance(dy, Const) and dy.value == 0 and
                isinstance(dx, Const) and dx.value == 0
        ):
            return Const(0)

        if self.name == "atan2":
            # The angle has no mathematical derivative at the origin. Match
            # the runtime's deterministic zero-angle convention with a zero
            # Newton slope there, as for sqrt at its singular boundary. Keep
            # the exact analytical derivative at every nonzero magnitude;
            # a balanced negative-sequence phasor must not create a NaN Jacobian.
            return safe_divide(
                numerator=y * dx - x * dy,
                denominator=x ** Const(2) + y ** Const(2),
                zero_denominator_value=Const(1.0),
            )
        if self.name == "min":
            return heaviside(y - x) * dx + heaviside(x - y) * dy
        if self.name == "max":
            return heaviside(x - y) * dx + heaviside(y - x) * dy
        raise ValueError(f"Unknown binary function '{self.name}'")

    # --- simplification ------------------------------------------------------
    def simplify(self, memory: Dict[int, Expr] | None = None) -> "Expr":
        """

        simplification

        :return:
        :rtype:
        """
        cache: Dict[int, Expr] = dict() if memory is None else memory
        a_s: Expr = _simplify_expression(self.arg1, cache)
        b_s: Expr = _simplify_expression(self.arg2, cache)

        # constant folding
        if isinstance(a_s, Const) and isinstance(b_s, Const):
            try:
                return Const(_evaluate_binary_function(self.name, a_s.value, b_s.value))
            except ValueError:
                pass  # domain error – keep symbolic

        # min(x, x) → x ; max(x, x) → x
        # Compare UIDs rather than `a_s == b_s` because Expr.__eq__ returns a
        # truthy Comparison node instead of a bool, which would collapse every
        # min/max expression to its first operand.
        if (a_s.uid == b_s.uid) and self.name in ("min", "max"):
            return a_s
        else:
            pass

        # Reuse self when neither argument changed to avoid allocating a new node.
        if a_s is self.arg1 and b_s is self.arg2:
            return self
        else:
            return Func2(self.name, a_s, b_s)

    def contains_var(self, var: Var) -> bool:
        return _contains_var(self, var)

    def __str__(self) -> str:
        return f"{self.name}({self.arg1}, {self.arg2})"

    def __repr__(self) -> str:
        return self.__str__()


# -----------------------------------------------------------------------------
# Public constructor helpers
# -----------------------------------------------------------------------------


def _substitute_expression(expression: Expr, mapping: Dict[Expr | str, Expr],
                           memo: Dict[int, Expr]) -> Expr:
    """Copy a substitution graph without expanding shared nodes into trees.

    :param expression: Source node in the expression graph.
    :param mapping: Simultaneous replacements, including variable names.
    :param memo: Replacements already built, indexed by source object identity.
    :return: Replaced node, retaining the source graph's shared children.
    """
    # Native equipment formulas reuse intermediate expressions. Visiting each
    # object once keeps connection substitution proportional to the graph size.
    cached: Expr | None = memo.get(id(expression), None)
    if cached is not None:
        return cached
    else:
        pass

    replacement: Expr | None = mapping.get(expression, None)
    result: Expr
    # Composite nodes are rebuilt only when a child changed. Expressions are
    # never edited after construction, so an untouched subtree is returned as
    # is: one connection then copies only the paths to the replaced variables
    # instead of every node of every equation in the block tree.
    if replacement is not None:
        # Replacements are simultaneous: do not substitute inside an incoming
        # expression, which may itself contain a source variable.
        result = replacement
    elif isinstance(expression, BinOp):
        left: Expr = _substitute_expression(expression.left, mapping, memo)
        right: Expr = _substitute_expression(expression.right, mapping, memo)
        if left is expression.left and right is expression.right:
            result = expression
        else:
            result = BinOp(left, expression.op, right)
    elif isinstance(expression, UnOp):
        operand: Expr = _substitute_expression(expression.operand, mapping, memo)
        if operand is expression.operand:
            result = expression
        else:
            result = UnOp(expression.op, operand)
    elif isinstance(expression, Func):
        argument: Expr = _substitute_expression(expression.arg, mapping, memo)
        if argument is expression.arg:
            result = expression
        else:
            result = Func(argument, expression.op)
    elif isinstance(expression, Func2):
        first: Expr = _substitute_expression(expression.arg1, mapping, memo)
        second: Expr = _substitute_expression(expression.arg2, mapping, memo)
        if first is expression.arg1 and second is expression.arg2:
            result = expression
        else:
            result = Func2(expression.name, first, second)
    elif isinstance(expression, (Var, Const)):
        # Atomic nodes retain their existing name and unbound-constant rules.
        result = expression.subs(mapping)
    else:
        result = expression
    memo[id(expression)] = result
    return result


def expr_to_dict(expr: Expr | Comparison) -> Dict[str, Any]:
    """
    Serialise any `Expr` tree into a plain Python dictionary that’s
    JSON-friendly.  Each node type becomes a small dict that records:

        • its own type      (\"Const\", \"Var\", \"BinOp\", …)
        • the data it carries (value, name, operator…)
        • its unique uid     (string, so it survives round-trip)
        • nested children    (recursively serialised)

    The reverse operation is handled by `_dict_to_expr`.
    """
    # ------------------------------------------------------------------
    # Atomic nodes
    # ------------------------------------------------------------------

    if isinstance(expr, Const):
        val = expr.value
        if isinstance(val, complex):
            return {"type": "Const", "value": [val.real, val.imag], "kind": "complex", "uid": expr.uid}
        return {"type": "Const", "value": val, "uid": expr.uid}

    if isinstance(expr, Var):
        if expr.base_var is None:
            return {
                "type": "Var",
                "name": expr.name,
                "uid": expr.uid,
                "non_mutable_uid": expr.non_mutable_uid,
                "reference": expr.ref.name if expr.ref is not None else None,
                "network_conn": expr.network_conn,
                "shared_reference": (
                    None
                    if expr.shared_ref is None
                    else {"name": expr.shared_ref.name, "uid": expr.shared_ref.uid}
                ),
                "base_var": "None"
            }
        else:
            return {
                "type": "Var",
                "name": expr.name,
                "uid": expr.uid,
                "non_mutable_uid": expr.non_mutable_uid,
                "reference": expr.ref.name if expr.ref is not None else None,
                "network_conn": expr.network_conn,
                "shared_reference": (
                    None
                    if expr.shared_ref is None
                    else {"name": expr.shared_ref.name, "uid": expr.shared_ref.uid}
                ),
                "base_var": expr_to_dict(expr.base_var),
            }

    # ------------------------------------------------------------------
    # Composite nodes
    # ------------------------------------------------------------------
    if isinstance(expr, BinOp):
        return {
            "type": "BinOp",
            "op": expr.op,
            "left": expr_to_dict(expr.left),
            "right": expr_to_dict(expr.right),
            "uid": expr.uid,
        }

    if isinstance(expr, UnOp):
        return {
            "type": "UnOp",
            "op": expr.op,  # only \"-\" for now
            "operand": expr_to_dict(expr.operand),
            "uid": expr.uid,
        }

    if isinstance(expr, Func):
        return {
            "type": "Func",
            "op": expr.op,
            "arg": expr_to_dict(expr.arg),
            "uid": expr.uid,
        }

    if isinstance(expr, Func2):
        return {
            "type": "Func2",
            "name": expr.name,
            "arg1": expr_to_dict(expr.arg1),
            "arg2": expr_to_dict(expr.arg2),
            "uid": expr.uid,
        }

    if isinstance(expr, Comparison):
        return {
            "type": "Comparison",
            "lhs": expr_to_dict(expr.lhs),
            "op": expr.op.value,
            "rhs": expr_to_dict(to_expr(expr.rhs)),
        }

    # ------------------------------------------------------------------
    # Anything else is an API bug
    # ------------------------------------------------------------------
    raise TypeError(f"Unsupported Expr subclass: {type(expr).__name__}")


def _dict_to_expr_memo(data: Dict[str, Any], memo: Dict[int, Expr | Var | Const]) -> Expr | Var | Const | Comparison:
    """
    Deserialize an expression dictionary while memoizing repeated UIDs into a DAG.

    :param data: Serialized expression dictionary.
    :param memo: Per-call cache keyed by node UID.
    :return: Reconstructed symbolic expression or comparison.
    """
    t = data["type"]
    raw_uid: Any = data.get("uid", None)
    node_uid: int | None = raw_uid if isinstance(raw_uid, int) and not isinstance(raw_uid, bool) else None
    if t != "Comparison" and node_uid is not None:
        cached: Expr | Var | Const | None = memo.get(node_uid, None)
        if cached is not None:
            return cached
        else:
            pass
    else:
        pass

    obj: Expr | Var | Const
    if t == "Const":
        if data.get("kind") == "complex":
            arr = data["value"]
            obj = Const(complex(arr[0], arr[1]), uid=node_uid)
        elif data.get("kind") == "undefined":
            obj = Const(uid=node_uid)
        else:
            obj = Const(data["value"], uid=node_uid)
    elif t == "Var":
        non_mutable_uid_value: Any = data.get("non_mutable_uid", data["uid"])
        if isinstance(non_mutable_uid_value, int) and not isinstance(non_mutable_uid_value, bool):
            non_mutable_uid: int = non_mutable_uid_value
        else:
            # Legacy dictionaries only persisted the mutable UID. At creation
            # time that value was also the physical variable identity.
            non_mutable_uid = data["uid"]

        # Preserve the optional physical-network meaning of every variable.
        # Missing fields keep legacy dictionaries readable.
        reference_name_data: Any = data.get("reference", None)
        if reference_name_data is None:
            reference: VarPowerFlowReferenceType | None = None
        elif (
                isinstance(reference_name_data, str)
                and reference_name_data in VarPowerFlowReferenceType.__members__
        ):
            reference = VarPowerFlowReferenceType.__members__[reference_name_data]
        else:
            raise ValueError(
                f"Unknown power-flow variable reference '{reference_name_data}'"
            )

        network_conn_data: Any = data.get("network_conn", False)
        if isinstance(network_conn_data, bool):
            network_conn: bool = network_conn_data
        else:
            raise TypeError("Variable network_conn must be a boolean")

        shared_reference_data: Any = data.get("shared_reference", None)
        if shared_reference_data is None:
            shared_reference: SharedVarReferenceType | None = None
        elif isinstance(shared_reference_data, dict):
            shared_reference_name: Any = shared_reference_data.get("name", None)
            shared_reference_uid: Any = shared_reference_data.get("uid", None)
            if (
                    isinstance(shared_reference_name, str)
                    and isinstance(shared_reference_uid, int)
                    and not isinstance(shared_reference_uid, bool)
            ):
                shared_reference = SharedVarReferenceType(
                    name=shared_reference_name,
                    uid=shared_reference_uid,
                )
            else:
                raise TypeError(
                    "Variable shared_reference must contain a string name and integer uid"
                )
        else:
            raise TypeError("Variable shared_reference must be a dictionary or None")

        if data["base_var"] == "None":
            obj = Var(
                name=data["name"],
                reference=reference,
                network_conn=network_conn,
                shared_reference=shared_reference,
                non_mutable_uid=non_mutable_uid,
                uid=node_uid,
            )
        else:
            # reconstruct base_var
            base_data = data["base_var"]
            base_var = _dict_to_expr_memo(base_data, memo)
            if not isinstance(base_var, Var):
                raise TypeError("base_var must be a Var")
            else:
                pass

            obj = Var(name=data["name"],
                      reference=reference,
                      network_conn=network_conn,
                      shared_reference=shared_reference,
                      non_mutable_uid=non_mutable_uid,
                      uid=node_uid,
                      base_var=base_var)

    elif t == "BinOp":
        left_expr = _dict_to_expr_memo(data["left"], memo)
        right_expr = _dict_to_expr_memo(data["right"], memo)
        obj = BinOp(left_expr, data["op"], right_expr, uid=node_uid)

    elif t == "UnOp":
        operand_expr = _dict_to_expr_memo(data["operand"], memo)
        obj = UnOp(data["op"], operand_expr, uid=node_uid)

    elif t == "Func":
        op = data.get("op", None)
        if op is None:
            op = data["name"]
        else:
            pass
        arg_expr = _dict_to_expr_memo(data["arg"], memo)
        obj = Func(arg_expr, op, uid=node_uid)

    elif t == "Func2":
        arg1_expr = _dict_to_expr_memo(data["arg1"], memo)
        arg2_expr = _dict_to_expr_memo(data["arg2"], memo)
        obj = Func2(data["name"], arg1_expr, arg2_expr, uid=node_uid)
    elif t == "Comparison":
        lhs_expr = _dict_to_expr_memo(data["lhs"], memo)
        rhs_expr = _dict_to_expr_memo(data["rhs"], memo)
        if not isinstance(lhs_expr, Expr) or not isinstance(rhs_expr, Expr):
            raise TypeError("Comparison serialization expects symbolic Expr operands")
        else:
            pass

        op_value = data["op"]
        if op_value == CmpOp.LE.value:
            op = CmpOp.LE
        elif op_value == CmpOp.GE.value:
            op = CmpOp.GE
        elif op_value == CmpOp.LT.value:
            op = CmpOp.LT
        elif op_value == CmpOp.GT.value:
            op = CmpOp.GT
        elif op_value == CmpOp.EQ.value:
            op = CmpOp.EQ
        else:
            raise ValueError(f"Unknown comparison operator '{op_value}'")
        return Comparison(lhs_expr, op, rhs_expr)

    else:
        raise ValueError(f"Unknown type '{t}' in deserialisation")

    if node_uid is not None:
        memo[node_uid] = obj
    else:
        obj.uid = data["uid"]
    return obj


def dict_to_expr(data: Dict[str, Any]) -> Expr | Var | Const | Comparison:
    """
    De-Serialize expression from dictionary
    :param data:
    :return:
    """
    return _dict_to_expr_memo(data, dict())


# ----------------------------------------------------------------------------------------------------------------------
# Convenience top‑level helpers
# ----------------------------------------------------------------------------------------------------------------------

def _differentiate_expression(expression: Expr, variable: Var | str, dt: Var | None,
                              memory: Dict[int, Expr]) -> Expr:
    """Differentiate each shared node once for one variable and time-step context.

    :param expression: Source expression, retained for the whole traversal.
    :param variable: Differentiation variable or its legacy name.
    :param dt: Optional discretization interval for derivative variables.
    :param memory: Source node identity to derivative, local to this traversal.
    :return: Derivative graph retaining shared intermediate expressions.
    """
    result: Expr | None = memory.get(id(expression), None)
    if result is None:
        # Reuse the existing derivative rules; only their traversal is shared.
        result = expression._diff1(variable, dt, memory)
        memory[id(expression)] = result
    else:
        pass
    return result


def _simplify_expression(expression: Expr, memory: Dict[int, Expr]) -> Expr:
    """Simplify a shared graph without expanding repeated operands into trees.

    :param expression: Expression retained by the caller during simplification.
    :param memory: Node identity to simplified expression for this traversal.
    :return: Simplified expression using the existing algebraic rules.
    """
    result: Expr | None = memory.get(id(expression), None)
    if result is None:
        result = expression.simplify(memory)
        memory[id(expression)] = result
    else:
        pass
    return result


def diff(expr: Expr, var: Var | str, order: int = 1) -> Expr:  # noqa: D401 – simple
    """
    Return ∂^order(expr)/∂var^order.
    :param expr: Expression
    :param var: Variable to differentiate against
    :param order: Derivative order
    :return: Derivative expression
    """
    return expr.diff(var, order)


def _eval_uid_graph(expr: Expr, uid_bindings: Dict[int, NUMBER], memo: Dict[int, NUMBER]) -> NUMBER:
    """
    Evaluate an expression DAG using UID bindings, memoizing each shared node.

    :param expr: Expression node to evaluate.
    :param uid_bindings: Mapping from variable UID to numeric value.
    :param memo: Per-call memoization table keyed by ``id(expr)``.
    :return: Numeric evaluation result.
    """
    expr_id: int = id(expr)
    cached: NUMBER | None = memo.get(expr_id, None)
    if cached is not None:
        return cached
    else:
        pass

    result: NUMBER
    if isinstance(expr, Const):
        result = expr.value  # type: ignore[assignment]
    elif isinstance(expr, Var):
        result = expr.eval_uid(uid_bindings)
    elif isinstance(expr, UnOp):
        val: NUMBER = _eval_uid_graph(expr.operand, uid_bindings, memo)
        if expr.op == "-":
            result = -val
        else:
            raise ValueError(f"Unknown operand {expr.op}")
    elif isinstance(expr, BinOp):
        left_val: NUMBER = _eval_uid_graph(expr.left, uid_bindings, memo)
        right_val: NUMBER = _eval_uid_graph(expr.right, uid_bindings, memo)
        if expr.op == "+":
            result = left_val + right_val
        elif expr.op == "-":
            result = left_val - right_val
        elif expr.op == "*":
            result = left_val * right_val
        elif expr.op == "/":
            result = left_val / right_val
        elif expr.op == "**":
            result = left_val ** right_val
        else:
            raise ValueError(f"operation {expr.op} not implemented")
    elif isinstance(expr, Func):
        arg_val: NUMBER = _eval_uid_graph(expr.arg, uid_bindings, memo)
        result = _evaluate_unary_function(expr.op, arg_val)
        if expr.op == "rand":
            # Stochastic nodes must not be memoized across occurrences.
            return result
        else:
            pass
    elif isinstance(expr, Func2):
        arg1_val: NUMBER = _eval_uid_graph(expr.arg1, uid_bindings, memo)
        arg2_val: NUMBER = _eval_uid_graph(expr.arg2, uid_bindings, memo)
        result = _evaluate_binary_function(expr.name, arg1_val, arg2_val)
    else:
        raise TypeError(f"Unsupported expression type in _eval_uid_graph: {type(expr)}")

    memo[expr_id] = result
    return result


def eval_uid(expr: Expr, uid_bindings: Dict[int, NUMBER]) -> NUMBER:  # noqa: D401 – simple
    """
    Evaluate *expr* with a mapping from node UID → numeric value.
    :param expr:
    :param uid_bindings:
    :return:
    """
    return _eval_uid_graph(expr, uid_bindings, dict())


def simplify_expressions(expressions: Sequence[Expr]) -> List[Expr]:
    """
    Simplify a sequence of expressions while sharing one memoization table.

    :param expressions: Expressions that may share common subgraphs.
    :return: List of simplified expressions in the same order.
    """
    shared_memory: Dict[int, Expr] = dict()
    result: List[Expr] = list()
    for expr in expressions:
        result.append(_simplify_expression(expr, shared_memory))
    return result


def _accumulate_adjoint(adjoints: Dict[int, Expr], node: Expr, contribution: Expr) -> None:
    """
    Accumulate an adjoint derivative contribution for one DAG node.

    :param adjoints: Mapping from ``id(node)`` to accumulated adjoint expression.
    :param node: Target child expression receiving the contribution.
    :param contribution: Adjoint contribution to add.
    :return: None.
    """
    node_id: int = id(node)
    existing: Expr | None = adjoints.get(node_id, None)
    if existing is None:
        adjoints[node_id] = contribution
    else:
        adjoints[node_id] = existing + contribution


def reverse_diff(expr: Expr, variables: Sequence[Var]) -> Dict[int, Expr]:
    """
    Compute symbolic derivatives of ``expr`` with respect to all ``variables``
    in a single reverse-mode pass over the expression DAG.

    :param expr: Output expression to differentiate.
    :param variables: Target variables to differentiate with respect to.
    :return: Mapping from ``var.uid`` to simplified derivative expression for
        each variable present in ``expr``.
    """
    # 1. Iterative post-order traversal to obtain a topological ordering.
    topo_order: List[Expr] = list()
    visited: Set[int] = set()
    stack: List[Tuple[Expr, bool]] = list(((expr, False),))
    while stack:
        current, expanded = stack.pop()
        current_id: int = id(current)
        if expanded:
            topo_order.append(current)
        elif current_id not in visited:
            visited.add(current_id)
            stack.append((current, True))
            if isinstance(current, UnOp):
                stack.append((current.operand, False))
            elif isinstance(current, BinOp):
                stack.append((current.right, False))
                stack.append((current.left, False))
            elif isinstance(current, Func):
                stack.append((current.arg, False))
            elif isinstance(current, Func2):
                stack.append((current.arg2, False))
                stack.append((current.arg1, False))
            else:
                pass
        else:
            pass

    # 2. Reverse pass from root to leaves, propagating adjoints once per node.
    adjoints: Dict[int, Expr] = dict()
    adjoints[id(expr)] = Const(1)

    for node in reversed(topo_order):
        adj: Expr | None = adjoints.get(id(node), None)
        if adj is None:
            pass
        elif isinstance(node, UnOp):
            if node.op == "-":
                _accumulate_adjoint(adjoints, node.operand, -adj)
            else:
                raise ValueError(f"Unknown operand {node.op}")
        elif isinstance(node, BinOp):
            u: Expr = node.left
            v: Expr = node.right
            if node.op == "+":
                _accumulate_adjoint(adjoints, u, adj)
                _accumulate_adjoint(adjoints, v, adj)
            elif node.op == "-":
                _accumulate_adjoint(adjoints, u, adj)
                _accumulate_adjoint(adjoints, v, -adj)
            elif node.op == "*":
                _accumulate_adjoint(adjoints, u, adj * v)
                _accumulate_adjoint(adjoints, v, adj * u)
            elif node.op == "/":
                _accumulate_adjoint(adjoints, u, adj / v)
                _accumulate_adjoint(adjoints, v, (-adj * u) / (v ** Const(2)))
            elif node.op == "**":
                if isinstance(v, Const) and v.value is not None:
                    _accumulate_adjoint(adjoints, u, adj * Const(v.value) * (u ** Const(v.value - 1)))
                else:
                    _accumulate_adjoint(adjoints, u, adj * v * (u ** (v - Const(1))))
                    _accumulate_adjoint(adjoints, v, adj * node * log(u))
            else:
                raise ValueError("Unsupported operator for diff")
        elif isinstance(node, Func):
            _accumulate_adjoint(adjoints, node.arg, _differentiate_unary_function(node.op, node.arg, adj))
        elif isinstance(node, Func2):
            x_arg: Expr = node.arg1
            y_arg: Expr = node.arg2
            if node.name == "atan2":
                denom: Expr = x_arg ** Const(2) + y_arg ** Const(2)
                _accumulate_adjoint(adjoints, x_arg, safe_divide(adj * y_arg, denom, Const(1.0)))
                _accumulate_adjoint(adjoints, y_arg, safe_divide(-adj * x_arg, denom, Const(1.0)))
            elif node.name == "min":
                _accumulate_adjoint(adjoints, x_arg, adj * heaviside(y_arg - x_arg))
                _accumulate_adjoint(adjoints, y_arg, adj * heaviside(x_arg - y_arg))
            elif node.name == "max":
                _accumulate_adjoint(adjoints, x_arg, adj * heaviside(x_arg - y_arg))
                _accumulate_adjoint(adjoints, y_arg, adj * heaviside(y_arg - x_arg))
            else:
                raise ValueError(f"Unknown binary function '{node.name}'")
        else:
            pass

    # 3. Collect and simplify derivatives for requested variables using one cache.
    target_uids: Set[int] = set(v.uid for v in variables)
    simp_cache: Dict[int, Expr] = dict()
    derivatives: Dict[int, Expr] = dict()
    for node in topo_order:
        if isinstance(node, Var) and node.uid in target_uids:
            var_adj: Expr | None = adjoints.get(id(node), None)
            if var_adj is not None:
                simplified_adj: Expr = _simplify_expression(var_adj, simp_cache)
                prev: Expr | None = derivatives.get(node.uid, None)
                if prev is None:
                    derivatives[node.uid] = simplified_adj
                else:
                    derivatives[node.uid] = _simplify_expression(prev + simplified_adj, simp_cache)
            else:
                pass
        else:
            pass

    return derivatives


def _contains_var(expr: Expr, var: Var) -> bool:
    """Check whether ``var`` appears in an expression DAG, visiting each node once.

    :param expr: Root of the expression graph.
    :param var: Target variable to search for by UID.
    :return: ``True`` if ``var`` is reachable in ``expr``, else ``False``.
    """
    visited: Set[int] = set()
    pending: List[Expr] = list((expr,))
    target_uid: int = var.uid

    while pending:
        current: Expr = pending.pop()
        current_id: int = id(current)
        if current_id not in visited:
            visited.add(current_id)
            if isinstance(current, Var):
                if current.uid == target_uid:
                    return True
                else:
                    pass
            elif isinstance(current, UnOp):
                pending.append(current.operand)
            elif isinstance(current, BinOp):
                pending.append(current.left)
                pending.append(current.right)
            elif isinstance(current, Func):
                pending.append(current.arg)
            elif isinstance(current, Func2):
                pending.append(current.arg1)
                pending.append(current.arg2)
            else:
                pass
        else:
            pass

    return False


def _collect_vars(expr: Expr, out: Set[Var]) -> None:
    """Collect variables by visiting each expression object once.

    :param expr: Root of the expression graph.
    :param out: Set receiving the referenced variables.
    :return: None.
    """
    # Model duplication repeatedly discovers a block's symbols. Shared native
    # formulas must be scanned as graphs, otherwise even discovery revisits the
    # same intermediate expression exponentially many times.
    visited: Set[int] = set()
    pending: List[Expr] = list((expr,))
    current: Expr
    while pending:
        current = pending.pop()
        if id(current) in visited:
            pass
        else:
            visited.add(id(current))
            if isinstance(current, Var):
                out.add(current)
            elif isinstance(current, BinOp):
                pending.append(current.right)
                pending.append(current.left)
            elif isinstance(current, UnOp):
                pending.append(current.operand)
            elif isinstance(current, Func):
                pending.append(current.arg)
            elif isinstance(current, Func2):
                pending.append(current.arg2)
                pending.append(current.arg1)
            else:
                pass


def _all_vars(expressions: Sequence[Expr]) -> List[Var]:
    """
    Collect all variables in a list of expressions
    :param expressions: Any iterable of expressions
    :return: List of non-repeated variables
    """
    res: Set[Var] = set()
    for e in expressions:
        _collect_vars(e, res)
    return list(res)


def precedence(expr: Expr) -> int:
    """
    Return operator precedence for expression emission.

    :param expr: Symbolic expression.
    :return: Precedence value.
    """
    if isinstance(expr, BinOp):
        if expr.op == "+" or expr.op == "-":
            return 10
        elif expr.op == "*" or expr.op == "/":
            return 20
        elif expr.op == "**":
            return 30
        else:
            return 0
    elif isinstance(expr, UnOp):
        # Python exponentiation binds more tightly than unary negation.
        return 25
    elif isinstance(expr, Const):
        # A negative literal is a unary expression in Python, so a power operand
        # needs parentheses just as a symbolic negation does. Decide by the sign
        # of the value: numpy scalars print a call form in repr (np.float64(-2.0))
        # but keep the sign in str, and -0.0 keeps it in both.
        if str(expr.value).startswith("-") or repr(expr.value).startswith("-"):
            return 25
        else:
            return 100
    elif isinstance(expr, Var):
        return 100
    elif isinstance(expr, Func):
        return 50
    elif isinstance(expr, Func2):
        return 50
    else:
        return 0


def expression2numba(expr: Expr,
                     compiler_names_dict: Dict[int, str],
                     parent_prec: int = 0,
                     expression_names: Dict[int, str] | None = None) -> str:
    """Emit Python while retaining ordered symbolic operations and grouping.

    :param expr: Expression to render without modifying its graph.
    :param compiler_names_dict: Declared variable UID to runtime binding.
    :param parent_prec: Precedence required by the enclosing operator.
    :param expression_names: Optional node identity to previously emitted scalar temporary.
    :return: Numba-compatible source preserving operand order and parentheses.
    """
    if expression_names is not None:
        expression_name: str | None = expression_names.get(id(expr), None)
        if expression_name is not None:
            return expression_name
        else:
            pass
    else:
        pass

    my_prec = precedence(expr)

    if isinstance(expr, Const):
        s = repr(expr.value)

    elif isinstance(expr, Var):
        if expr.uid in compiler_names_dict:
            s = compiler_names_dict[expr.uid]
            # Finite initialization boundaries can bind a Var to a literal or
            # compound expression. Preserve that value as one operand instead
            # of letting its textual operators escape the symbolic grouping.
            if parent_prec > 0:
                # Fast-path plain identifiers to avoid invoking ast.parse() on every Var.
                if s.isidentifier():
                    pass
                else:
                    bound_expression: ast.expr = ast.parse(s, mode="eval").body
                    if isinstance(bound_expression, (ast.Name, ast.Subscript, ast.Attribute, ast.Call, ast.Constant)):
                        pass
                    else:
                        my_prec = 0
            else:
                pass
        elif expr.name in {"time", "glob_time"}:
            s = "glob_time"
        else:
            raise KeyError(f"Missing compiler name for var '{expr.name}' (uid={expr.uid})")

    elif isinstance(expr, UnOp):
        operand = expression2numba(expr.operand,
                                   compiler_names_dict,
                                   my_prec, expression_names)
        s = f"-{operand}"

    elif isinstance(expr, BinOp):
        # Power associates to the right; all other supported operators keep
        # their original left grouping. Preserve the AST rather than relying on
        # Python's implicit association for nested powers or negative bases.
        left_prec: int = my_prec + 1 if expr.op == "**" else my_prec
        right_prec: int = my_prec if expr.op == "**" else my_prec + 1
        left = expression2numba(expr.left, compiler_names_dict, left_prec, expression_names)
        right = expression2numba(expr.right, compiler_names_dict, right_prec, expression_names)

        s = f"{left} {expr.op} {right}"

    elif isinstance(expr, Func):
        arg = expression2numba(expr.arg,
                               compiler_names_dict,
                               0, expression_names)
        if expr.op == "heaviside":
            s = f"_heaviside({arg})"
        elif expr.op == "rand":
            s = "np.random.rand()"
        elif expr.op == "atan":
            s = f"np.arctan({arg})"
        else:
            s = f"np.{expr.op}({arg})"

    elif isinstance(expr, Func2):
        arg1 = expression2numba(expr.arg1, compiler_names_dict, 0, expression_names)
        arg2 = expression2numba(expr.arg2, compiler_names_dict, 0, expression_names)
        s = binary_function_to_python(name=expr.name, arg1=arg1, arg2=arg2)

    else:
        raise TypeError(type(expr))

    # Add parentheses only if this expression binds weaker than the parent
    if my_prec < parent_prec:
        return f"({s})"
    else:
        return s


def _emit_event_params_eq(expr: Expr, uid_map_t: Dict[int, str] | None = None) -> str:
    """
    Emit an event-parameter expression as pure Python source.

    :param expr: Symbolic expression to emit.
    :param uid_map_t: Optional uid-to-name mapping for event parameters.
    :return: Numba-friendly Python expression string.
    """
    if uid_map_t is None:
        uid_map_t = dict()

    if isinstance(expr, Const):
        return repr(expr.value)

    if isinstance(expr, Var):
        if expr.uid in uid_map_t:
            return uid_map_t[expr.uid]
        elif expr.name in {"time", "glob_time"}:
            return "glob_time"
        else:
            raise KeyError(expr.uid)

    if isinstance(expr, UnOp):
        return f"-({_emit_event_params_eq(expr.operand, uid_map_t)})"

    if isinstance(expr, BinOp):
        return f"({_emit_event_params_eq(expr.left, uid_map_t)} {expr.op} {_emit_event_params_eq(expr.right, uid_map_t)})"

    if isinstance(expr, Func):

        if expr.op == "heaviside":
            return f"_heaviside({_emit_event_params_eq(expr.arg, uid_map_t)})"
        elif expr.op == "rand":
            return "np.random.rand()"
        elif expr.op == "atan":
            return f"np.arctan({_emit_event_params_eq(expr.arg, uid_map_t)})"
        else:
            return f"np.{expr.op}({_emit_event_params_eq(expr.arg, uid_map_t)})"
    if isinstance(expr, Func2):
        arg1 = _emit_event_params_eq(expr.arg1, uid_map_t)
        arg2 = _emit_event_params_eq(expr.arg2, uid_map_t)
        return binary_function_to_python(name=expr.name, arg1=arg1, arg2=arg2)
    else:
        raise ValueError(f"Unsupported expression '{type(expr).__name__}' in _emit_params_eq")


def _emit_one(expr: Expr, uid_map_vars: Dict[int, str], uid_map_event_params: Dict[int, str],
              uid_map_params: Dict[int, str]) -> str:
    """
    Emit a pure-Python (Numba-friendly) expression string
    :param expr: Expr (expression)
    :param uid_map_vars:
    :return:
    """
    if isinstance(expr, Const):
        return repr(expr.value)

    if isinstance(expr, Var):
        if expr.uid in uid_map_vars:
            return uid_map_vars[expr.uid]  # positional variable
        elif expr.uid in uid_map_event_params:
            return uid_map_event_params[expr.uid]  # positional variable
        elif expr.name in {"time", "glob_time"}:
            return "glob_time"
        else:
            return uid_map_params[expr.uid]

    if isinstance(expr, UnOp):
        return f"-({_emit_one(expr.operand, uid_map_vars, uid_map_event_params, uid_map_params)})"

    if isinstance(expr, BinOp):
        return (f"({_emit_one(expr.left, uid_map_vars, uid_map_event_params, uid_map_params)} "
                f"{expr.op} {_emit_one(expr.right, uid_map_vars, uid_map_event_params, uid_map_params)})")

    if isinstance(expr, Func):

        if expr.op == "heaviside":
            return f"_heaviside({_emit_one(expr.arg, uid_map_vars, uid_map_event_params, uid_map_params)})"
        elif expr.op == "rand":
            return "np.random.rand()"
        elif expr.op == "atan":
            return f"np.arctan({_emit_one(expr.arg, uid_map_vars, uid_map_event_params, uid_map_params)})"
        else:
            return f"np.{expr.op}({_emit_one(expr.arg, uid_map_vars, uid_map_event_params, uid_map_params)})"

    if isinstance(expr, Func2):
        arg1 = _emit_one(expr.arg1, uid_map_vars, uid_map_event_params, uid_map_params)
        arg2 = _emit_one(expr.arg2, uid_map_vars, uid_map_event_params, uid_map_params)
        return binary_function_to_python(name=expr.name, arg1=arg1, arg2=arg2)

    raise TypeError(expr)


def find_vars_order(expressions: Union[Expr, Sequence[Expr]],
                    ordering: Sequence[Var] | None = None,
                    var_dict: Dict[int, Var] | None = None) -> List[Var]:
    """
    Return the variable list that positional JIT functions will expect.
    :param expressions: Single expression or any iterable of expressions.
    :param ordering: Is provided, it overrides the default left‑to‑right order.
                    Items in *ordering* can be Var objects or variable names (strings).
    :param var_dict: Dictionary of var uid to var ({v.uid: v for v in vars_list})
    :return:
    """

    if isinstance(expressions, Expr):

        vars_list = _all_vars([expressions])
    else:
        vars_list = _all_vars(expressions)

    if ordering is None:
        return vars_list

    if var_dict is None:
        var_dict: Dict[int, Var] = {v.uid: v for v in vars_list}

    return [v if isinstance(v, Var) else var_dict[v.uid] for v in ordering]


def get_expression_vars(expr: Expr | Comparison, vars_found: Optional[List[Var]] = None) -> List[Var]:
    """
    Get the list of variables from any expression.

    :param expr: Symbolic expression or comparison to inspect.
    :param vars_found: Already existing list of vars.
    :return: Final list of vars in discovery order.
    """
    if vars_found is None:
        vars_found = list()
    else:
        pass

    seen_vars: set[Var] = set(vars_found)
    visited_nodes: set[int] = set()
    stack: List[Expr | Comparison] = list()
    stack.append(expr)

    while stack:
        node: Expr | Comparison = stack.pop()
        node_id: int = id(node)
        if node_id in visited_nodes:
            pass
        else:
            visited_nodes.add(node_id)
            if isinstance(node, Var):
                if node not in seen_vars:
                    seen_vars.add(node)
                    vars_found.append(node)
                else:
                    pass
            elif isinstance(node, Comparison):
                # Push right-hand side before left-hand side so LIFO stack preserves left-to-right order.
                if isinstance(node.rhs, Expr):
                    stack.append(node.rhs)
                else:
                    pass
                stack.append(node.lhs)
            elif isinstance(node, BinOp):
                stack.append(node.right)
                stack.append(node.left)
            elif isinstance(node, UnOp):
                stack.append(node.operand)
            elif isinstance(node, Func):
                stack.append(node.arg)
            elif isinstance(node, Func2):
                stack.append(node.arg2)
                stack.append(node.arg1)
            else:
                # Constants and unsupported nodes contribute no symbolic variables.
                pass

    return vars_found


def event_parameter_assignments(eqs: List[Expr], names: Dict[int, str],
                                input_name: str) -> list[tuple[int, Dict[int, str]]]:
    """Return output indices and bindings for a single ordered evaluation.

    A parameter's reference to itself reads the incoming value. References to
    other parameters read their freshly computed values.
    """
    index_by_binding = {f"{input_name}[{i}]": i for i in range(len(eqs))}
    indices = {uid: index_by_binding[name] for uid, name in names.items()
               if name in index_by_binding}

    dependencies = []
    dependency_uids = []
    dependents = [[] for _ in eqs]
    for i, eq in enumerate(eqs):
        referenced = {var.uid: indices[var.uid] for var in get_expression_vars(eq)
                      if var.uid in indices and indices[var.uid] != i}
        deps = set(referenced.values())
        dependency_uids.append(referenced)
        dependencies.append(deps)
        for dep in deps:
            dependents[dep].append(i)

    ready = [i for i, deps in enumerate(dependencies) if not deps]
    order = []
    while ready:
        i = ready.pop()
        order.append(i)
        for dependent in dependents[i]:
            dependencies[dependent].remove(i)
            if not dependencies[dependent]:
                ready.append(dependent)

    if len(order) != len(eqs):
        cyclic = [i for i, deps in enumerate(dependencies) if deps]
        raise ValueError(f"Cyclic event-parameter dependencies at indices {cyclic}")

    return [(i, {uid: f"out[{index}]" for uid, index in dependency_uids[i].items()})
            for i in order]


def _get_binop_symbol(op_node: ast.operator) -> str | None:
    """
    Translate a Python AST binary operator into a symbolic operator token.

    :param op_node: Python AST operator node.
    :return: Symbolic operator token or ``None``.
    """
    if isinstance(op_node, ast.Add):
        return "+"
    elif isinstance(op_node, ast.Sub):
        return "-"
    elif isinstance(op_node, ast.Mult):
        return "*"
    elif isinstance(op_node, ast.Div):
        return "/"
    elif isinstance(op_node, ast.Pow):
        return "**"
    else:
        return None


def _get_unop_symbol(op_node: ast.unaryop) -> str | None:
    """
    Translate a Python AST unary operator into a symbolic operator token.

    :param op_node: Python AST unary operator node.
    :return: Symbolic operator token or ``None``.
    """
    if isinstance(op_node, ast.USub):
        return "-"
    else:
        return None


def _call_symbolic_parser_function(function_name: str, arg_expr: Expr) -> Expr:
    """
    Invoke a supported unary symbolic parser function by name.

    :param function_name: Public parser function name.
    :param arg_expr: Symbolic argument.
    :return: Parsed symbolic expression.
    """
    if function_name == "sin":
        return sin(arg_expr)
    elif function_name == "cos":
        return cos(arg_expr)
    elif function_name == "tan":
        return tan(arg_expr)
    elif function_name == "exp":
        return exp(arg_expr)
    elif function_name == "log":
        return log(arg_expr)
    elif function_name == "log10":
        return log10(arg_expr)
    elif function_name == "sqrt":
        return sqrt(arg_expr)
    elif function_name == "asin":
        return asin(arg_expr)
    elif function_name == "acos":
        return acos(arg_expr)
    elif function_name == "atan":
        return atan(arg_expr)
    elif function_name == "sinh":
        return sinh(arg_expr)
    elif function_name == "cosh":
        return cosh(arg_expr)
    elif function_name == "tanh":
        return tanh(arg_expr)
    elif function_name == "abs":
        return abs(arg_expr)
    elif function_name == "real":
        return real(arg_expr)
    elif function_name == "imag":
        return imag(arg_expr)
    elif function_name == "conj":
        return conj(arg_expr)
    elif function_name == "angle":
        return angle(arg_expr)
    elif function_name == "heaviside":
        return heaviside(arg_expr)
    elif function_name == "rand":
        return rand(arg_expr)
    elif function_name == "floor":
        return floor(arg_expr)
    elif function_name == "ceil":
        return ceil(arg_expr)
    elif function_name == "round":
        return round(arg_expr)
    elif function_name == "frac":
        # Register frac in the parser to match the public symbolic helper.
        return frac(arg_expr)
    else:
        raise ValueError(f"Unknown function '{function_name}'")


def _get_symbolic_parser_unary_function_names_internal() -> List[str]:
    """
    Return the public unary functions accepted by the symbolic parser.

    :return: Supported unary parser function names.
    """
    return list((
        "sin",
        "cos",
        "tan",
        "exp",
        "log",
        "log10",
        "sqrt",
        "asin",
        "acos",
        "atan",
        "sinh",
        "cosh",
        "tanh",
        "abs",
        "real",
        "imag",
        "conj",
        "angle",
        "heaviside",
        "rand",
        "floor",
        "ceil",
        "round",
        "frac",
    ))


def _get_symbolic_parser_binary_function_names_internal() -> List[str]:
    """Return the public binary functions accepted by the symbolic parser.

    :return: Supported two-argument parser function names.
    """
    return list((
        "atan2",
        "min",
        "max",
    ))


def _ast_to_symbolic(node: ast.AST, symbol_namespace: Mapping[str, Expr | NUMBER]) -> Expr | Comparison:
    """Convert one restricted Python AST node into a symbolic expression.

    :param node: Python syntax node belonging to the parsed expression.
    :param symbol_namespace: Explicit symbolic identities accepted by name.
    :return: Symbolic expression or comparison represented by ``node``.
    :raises ValueError: If the node uses unsupported syntax or identities.
    """
    left_expr: Expr | Comparison
    right_expr: Expr | Comparison
    function_name: str
    op_symbol: str | None

    if isinstance(node, ast.Expression):
        return _ast_to_symbolic(node.body, symbol_namespace)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float, complex)) or node.value is None:
            return Const(node.value)
        else:
            raise ValueError(f"Unsupported constant value {node.value!r}")
    elif isinstance(node, ast.Name):
        if node.id in symbol_namespace:
            return to_expr(symbol_namespace[node.id])
        else:
            raise ValueError(f"Unknown symbol '{node.id}'")
    elif isinstance(node, ast.BinOp):
        left_expr = _ast_to_symbolic(node.left, symbol_namespace)
        right_expr = _ast_to_symbolic(node.right, symbol_namespace)
        op_symbol = _get_binop_symbol(node.op)

        if isinstance(left_expr, Expr) and isinstance(right_expr, Expr):
            if op_symbol is not None:
                return BinOp(left_expr, op_symbol, right_expr)
            else:
                raise ValueError(f"Unsupported binary operator {type(node.op).__name__}")
        else:
            raise ValueError("Binary expressions require symbolic operands")
    elif isinstance(node, ast.UnaryOp):
        op_symbol = _get_unop_symbol(node.op)
        right_expr = _ast_to_symbolic(node.operand, symbol_namespace)

        if isinstance(right_expr, Expr):
            if op_symbol is not None:
                return UnOp(op_symbol, right_expr)
            else:
                raise ValueError(f"Unsupported unary operator {type(node.op).__name__}")
        else:
            raise ValueError("Unary expressions require a symbolic operand")
    elif isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name):
            if len(node.args) == 1 and len(node.keywords) == 0:
                function_name = node.func.id
                right_expr = _ast_to_symbolic(node.args[0], symbol_namespace)

                if isinstance(right_expr, Expr):
                    return _call_symbolic_parser_function(function_name, right_expr)
                else:
                    raise ValueError("Function calls require a symbolic argument")
            elif len(node.args) == 2 and len(node.keywords) == 0:
                function_name = node.func.id
                left_expr = _ast_to_symbolic(node.args[0], symbol_namespace)
                right_expr = _ast_to_symbolic(node.args[1], symbol_namespace)

                # Binary parser functions are kept in the same symbolic
                # catalogue as unary functions so every editor and importer
                # observes one authoritative language definition.
                binary_function_names: List[str] = (
                    _get_symbolic_parser_binary_function_names_internal()
                )
                if (function_name in binary_function_names
                        and isinstance(left_expr, Expr)
                        and isinstance(right_expr, Expr)):
                    return Func2(function_name, left_expr, right_expr)
                else:
                    raise ValueError(
                        f"Unknown two-argument function '{function_name}'"
                    )
            else:
                raise ValueError("Only supported one- or two-argument functions are allowed")
        else:
            raise ValueError("Only named functions are supported")
    elif isinstance(node, ast.Compare):
        if len(node.ops) == 1 and len(node.comparators) == 1:
            left_expr = _ast_to_symbolic(node.left, symbol_namespace)
            right_expr = _ast_to_symbolic(node.comparators[0], symbol_namespace)

            if isinstance(left_expr, Expr) and isinstance(right_expr, Expr):
                if isinstance(node.ops[0], ast.Lt):
                    return left_expr < right_expr
                elif isinstance(node.ops[0], ast.LtE):
                    return left_expr <= right_expr
                elif isinstance(node.ops[0], ast.Gt):
                    return left_expr > right_expr
                elif isinstance(node.ops[0], ast.GtE):
                    return left_expr >= right_expr
                elif isinstance(node.ops[0], ast.Eq):
                    return left_expr == right_expr
                else:
                    raise ValueError(f"Unsupported comparison operator {type(node.ops[0]).__name__}")
            else:
                raise ValueError("Comparisons require symbolic operands")
        else:
            raise ValueError("Only simple two-sided comparisons are supported")
    else:
        raise ValueError(f"Unsupported expression node {type(node).__name__}")


def string_to_symbolic(expression_text: str, symbol_namespace: Mapping[str, Expr | NUMBER]) -> Expr | Comparison:
    """Parse restricted source text into a symbolic expression tree.

    :param expression_text: Python-like symbolic expression without assignments.
    :param symbol_namespace: Explicit symbolic identities accepted by name.
    :return: Parsed symbolic expression or comparison.
    :raises SyntaxError: If ``expression_text`` is not valid Python expression syntax.
    :raises ValueError: If the expression uses unsupported syntax or identities.
    """
    expression_tree: ast.Expression = ast.parse(expression_text, mode="eval")
    return _ast_to_symbolic(expression_tree, symbol_namespace)


def get_symbolic_parser_function_names() -> List[str]:
    """
    Return every public function accepted by :func:`string_to_symbolic`.

    :return: Detached ordered list of unary and binary function names.
    """
    function_names: List[str] = _get_symbolic_parser_unary_function_names_internal()
    function_names.extend(_get_symbolic_parser_binary_function_names_internal())
    return function_names


def get_symbolic_parser_function_arity(function_name: str) -> int | None:
    """Return the positional arity of one public symbolic parser function.

    :param function_name: Function name obtained from symbolic source text.
    :return: Required positional argument count, or ``None`` when unsupported.
    """
    unary_function_names: List[str] = _get_symbolic_parser_unary_function_names_internal()
    binary_function_names: List[str] = _get_symbolic_parser_binary_function_names_internal()
    if function_name in unary_function_names:
        result: int | None = 1
    elif function_name in binary_function_names:
        result = 2
    else:
        result = None
    return result


def _symbolic_to_string_memo(expr: Expr | Comparison | NUMBER, memo: Dict[int, str]) -> str:
    """
    Convert a symbolic expression into a string while memoizing shared subgraphs.

    :param expr: Symbolic expression, comparison, or numeric constant.
    :param memo: Per-call memoization table keyed by ``id(expr)``.
    :return: String representation.
    """
    if isinstance(expr, NUMBER):
        return str(expr)
    else:
        pass

    expr_id: int = id(expr)
    cached: str | None = memo.get(expr_id, None)
    if cached is not None:
        return cached
    else:
        pass

    result: str
    if isinstance(expr, Const):
        result = str(expr.value)
    elif isinstance(expr, Var):
        result = expr.name
    elif isinstance(expr, UnOp):
        inner: str = _symbolic_to_string_memo(expr.operand, memo)
        if expr.op == "-":
            result = f"-({inner})"
        else:
            result = f"{expr.op}({inner})"
    elif isinstance(expr, BinOp):
        left: str = _symbolic_to_string_memo(expr.left, memo)
        right: str = _symbolic_to_string_memo(expr.right, memo)
        result = f"({left} {expr.op} {right})"
    elif isinstance(expr, Func):
        result = f"{expr.op}({_symbolic_to_string_memo(expr.arg, memo)})"
    elif isinstance(expr, Func2):
        result = f"{expr.name}({_symbolic_to_string_memo(expr.arg1, memo)}, {_symbolic_to_string_memo(expr.arg2, memo)})"
    elif isinstance(expr, Comparison):
        left_cmp: str = _symbolic_to_string_memo(expr.lhs, memo)
        right_cmp: str = _symbolic_to_string_memo(expr.rhs, memo)
        result = f"({left_cmp} {expr.op.value} {right_cmp})"
    else:
        raise TypeError(f"Unsupported expression type: {type(expr)}")

    memo[expr_id] = result
    return result


def symbolic_to_string(expr: Expr | Comparison | NUMBER) -> str:
    """
    Convert a symbolic expression into a string (parsable by parse_expr).
    """
    return _symbolic_to_string_memo(expr, dict())


# -----------------------------------------------------------------------------
# Public interface
# -----------------------------------------------------------------------------

__all__ = [
    "Expr", "Const", "Var", "BinOp", "UnOp", "Func", "CmpOp", "Comparison", "Func2",
    "sin", "cos", "tan", "exp", "log", "sqrt",
    "asin", "acos", "atan", "sinh", "cosh",
    "diff", "eval_uid",
    "simplify_expressions", "reverse_diff",
    "find_vars_order",
    "heaviside",
    "rand",
    "atan2",
    "safe_divide",
    "piecewise",
    "symbolic_to_string",
    "string_to_symbolic",
    "get_symbolic_parser_function_names",
    "get_symbolic_parser_function_arity",
    "hard_sat",
    "f_exc",
    'expression2numba',
    'heaviside_num',
    'get_expression_vars',
    'dict_to_expr',
    'expr_to_dict',
    'abs',
    'to_expr',
    'get_namespace',
    'SharedVarReferenceType',
    'get_expr_factors',
    'precedence',
    'event_parameter_assignments',
    'binary_function_to_python',
    'binary_function_to_ad_python',
]
