# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""No engine module keeps a copy of the old shifted comparison forms ``heaviside((a - b) +- 1e-6)``.

Comparison.to_expression owns the lowering of ``<``, ``<=``, ``>`` and ``>=``; a module that writes the lowered form
by hand must write the exact one. Only the two-sided band of ``==`` keeps ``1e-6``: ``heaviside((a - b) + 1e-6) *
heaviside((b - a) + 1e-6)``. The catalog floor ``max(u, 1e-6)``, lowered as ``u * heaviside(u - 1e-6) + 1e-6 * (1 -
heaviside(u - 1e-6))``, compares ``u`` with its own floor value and is not a shift. Any other symbolic heaviside whose
argument holds ``1e-6`` (a float literal of that value, or ``Const``/``add_const`` with that value) is reported. A
shift spelled through a named constant (``EPS = 1e-6`` and then ``heaviside(a - b - EPS)``) or a computed constant
(``10 ** -6``, ``float("1e-6")``) is outside what this static check can see.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List

import VeraGridEngine

SHIFT: float = 1e-6
CONSTANT_WRAPPERS = ("Const", "add_const")


def _is_shift(node: ast.AST) -> bool:
    """
    1e-6 as a float literal or as a constant wrapper whose value (first positional argument or ``value=``) is it.

    :param node: Expression node.
    :return: True when the node is the shift constant.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, float):
        return node.value == SHIFT
    if isinstance(node, ast.Call):
        func = node.func
        name: str = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else "")
        values: List[ast.AST] = node.args[:1] + [keyword.value for keyword in node.keywords if keyword.arg == "value"]
        return name in CONSTANT_WRAPPERS and any(_is_shift(value) for value in values)
    return False


def _is_symbolic_heaviside(node: ast.AST) -> bool:
    """
    True for a ``heaviside(...)`` or ``<x>.heaviside(...)`` call that is not numpy's.

    :param node: Expression node.
    :return: True for a symbolic heaviside call.
    """
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == "heaviside") or (
        isinstance(func, ast.Attribute) and func.attr == "heaviside"
        and not (isinstance(func.value, ast.Name) and func.value.id in ("np", "numpy")))


def _holds_shift(node: ast.AST) -> bool:
    """
    True when 1e-6 appears in ``node`` outside nested symbolic heaviside calls (those are checked on their own).

    :param node: Expression node.
    :return: True when the node holds the shift constant.
    """
    if _is_shift(node):
        return True
    if _is_symbolic_heaviside(node):
        return False
    return any(_holds_shift(child) for child in ast.iter_child_nodes(node))


def _shifted_difference(node: ast.AST) -> tuple[str, ast.BinOp] | None:
    """
    The sign and the difference of a symbolic ``heaviside((a - b) +- 1e-6)`` call.

    :param node: Expression node.
    :return: ("+" or "-", the ``a - b`` node), or None when the node is not such a call.
    """
    if not (_is_symbolic_heaviside(node) and len(node.args) == 1 and not node.keywords):
        return None
    argument: ast.AST = node.args[0]
    if (isinstance(argument, ast.BinOp) and isinstance(argument.op, (ast.Add, ast.Sub))
            and _is_shift(argument.right) and isinstance(argument.left, ast.BinOp)
            and isinstance(argument.left.op, ast.Sub)):
        return ("-" if isinstance(argument.op, ast.Sub) else "+"), argument.left
    return None


def _is_one(node: ast.AST) -> bool:
    """
    True for the constant one: a numeric literal or ``Const(1)`` / ``Const(1.0)``.

    :param node: Expression node.
    :return: True for one.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value == 1
    if isinstance(node, ast.Call) and node.args and not node.keywords:
        func = node.func
        name: str = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else "")
        return name in CONSTANT_WRAPPERS and _is_one(node.args[0])
    return False


def _floor_threshold(node: ast.AST) -> ast.AST | None:
    """
    The ``u`` of a symbolic ``heaviside(u - 1e-6)`` call whose ``u`` holds no shift, or None.

    :param node: Expression node.
    :return: The ``u`` node, or None.
    """
    if not (_is_symbolic_heaviside(node) and len(node.args) == 1 and not node.keywords):
        return None
    argument: ast.AST = node.args[0]
    if (isinstance(argument, ast.BinOp) and isinstance(argument.op, ast.Sub) and _is_shift(argument.right)
            and not _holds_shift(argument.left)):
        return argument.left
    return None


def _is_floor_term(node: ast.AST, u_dump: str, complement: bool) -> bool:
    """
    True for ``u * heaviside(u - 1e-6)`` (``complement`` False) or ``1e-6 * (1 - heaviside(u - 1e-6))`` (True), in
    either factor order.

    :param node: Expression node.
    :param u_dump: AST dump of ``u``.
    :param complement: Which of the two floor terms to match.
    :return: True when the node is that term.
    """
    if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)):
        return False
    for first, second in ((node.left, node.right), (node.right, node.left)):
        if complement:
            if (_is_shift(first) and isinstance(second, ast.BinOp) and isinstance(second.op, ast.Sub)
                    and _is_one(second.left)):
                threshold = _floor_threshold(second.right)
                if threshold is not None and ast.dump(threshold) == u_dump:
                    return True
        else:
            threshold = _floor_threshold(second)
            if threshold is not None and ast.dump(threshold) == u_dump and ast.dump(first) == u_dump:
                return True
    return False


def _is_floor(node: ast.Call, parents: Dict[int, ast.AST]) -> bool:
    """
    True when ``node`` is one of the two heaviside calls of the floor ``u * heaviside(u - 1e-6) + 1e-6 * (1 -
    heaviside(u - 1e-6))``.

    :param node: Symbolic heaviside call.
    :param parents: Parent of every node.
    :return: True for a floor site.
    """
    threshold = _floor_threshold(node)
    if threshold is None:
        return False
    u_dump: str = ast.dump(threshold)
    term: ast.AST | None = parents.get(id(node))
    if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Sub) and term.right is node:
        term = parents.get(id(term))
    total: ast.AST | None = parents.get(id(term)) if term is not None else None
    return (isinstance(total, ast.BinOp) and isinstance(total.op, ast.Add)
            and ((_is_floor_term(total.left, u_dump, False) and _is_floor_term(total.right, u_dump, True))
                 or (_is_floor_term(total.right, u_dump, False) and _is_floor_term(total.left, u_dump, True))))


def _product_factors(node: ast.AST, parents: Dict[int, ast.AST]) -> List[ast.AST]:
    """
    Factors of the ``*`` chain that holds ``node``.

    :param node: Expression node.
    :param parents: Parent of every node.
    :return: The factors, ``node`` included.
    """
    top: ast.AST = node
    while isinstance(parents.get(id(top)), ast.BinOp) and isinstance(parents[id(top)].op, ast.Mult):
        top = parents[id(top)]
    factors: List[ast.AST] = list()
    stack: List[ast.AST] = [top]
    while stack:
        item: ast.AST = stack.pop()
        if isinstance(item, ast.BinOp) and isinstance(item.op, ast.Mult):
            stack.extend((item.left, item.right))
        else:
            factors.append(item)
    return factors


def _is_equality_band(node: ast.Call, difference: ast.BinOp, parents: Dict[int, ast.AST]) -> bool:
    """
    True when the product that holds a ``+`` site also holds its mirror ``heaviside((b - a) + 1e-6)``.

    :param node: The ``+`` site.
    :param difference: Its ``a - b`` node.
    :param parents: Parent of every node.
    :return: True for the two-sided band of ``==``.
    """
    for factor in _product_factors(node, parents):
        other = _shifted_difference(factor) if factor is not node else None
        if (other is not None and other[0] == "+" and ast.dump(other[1].left) == ast.dump(difference.right)
                and ast.dump(other[1].right) == ast.dump(difference.left)):
            return True
    return False


def test_no_engine_module_keeps_a_shifted_comparison() -> None:
    """
    Every hand-written lowered comparison under VeraGridEngine is exact; only equality bands keep 1e-6.

    :return: None.
    """
    package: Path = Path(VeraGridEngine.__file__).parent
    offenders: List[str] = list()
    for path in sorted(package.rglob("*.py")):
        source: str = path.read_bytes().decode("utf-8")
        if "heaviside" not in source:
            continue
        tree: ast.AST = ast.parse(source)
        parents: Dict[int, ast.AST] = dict()
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[id(child)] = node
        for node in ast.walk(tree):
            if not (_is_symbolic_heaviside(node) and any(_holds_shift(child) for child in ast.iter_child_nodes(node))):
                continue
            site = _shifted_difference(node)
            if site is not None and site[0] == "+" and _is_equality_band(node, site[1], parents):
                continue
            if _is_floor(node, parents):
                continue
            offenders.append(f"{path.relative_to(package).as_posix()}:{node.lineno}: {ast.unparse(node)[:120]}")
    assert offenders == list(), f"{len(offenders)} shifted comparison copies:\n" + "\n".join(offenders[:40])
