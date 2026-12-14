# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Iterator

SRC_ROOT: Path = Path(__file__).resolve().parents[2]
ENGINE_ROOT: Path = SRC_ROOT / "VeraGridEngine"
GUI_ROOT: Path = SRC_ROOT / "VeraGrid"
PLACEHOLDER_RE: re.Pattern[str] = re.compile(r"(?<!\{)\{([A-Za-z_][A-Za-z0-9_]*)(?:[!:=][^}]*)?\}(?!\})")


def _iter_python_files(roots: tuple[Path, ...]) -> Iterator[tuple[Path, str, ast.AST]]:
    """
    Yield ``(path, relative_posix_path, parsed_ast)`` for all Python files under ``roots``,
    excluding ``ThirdParty`` directories.

    :param roots: Root directories to walk.
    :return: Iterator of parsed module tuples.
    """
    root: Path
    for root in roots:
        if not root.exists():
            continue
        p: Path
        for p in sorted(root.rglob("*.py")):
            if "ThirdParty" in p.parts:
                continue
            rel: str = p.relative_to(SRC_ROOT).as_posix()
            tree: ast.AST = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
            yield p, rel, tree


def _is_property_or_overload(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """
    Return True if ``node`` is decorated with ``@overload``, ``@property``,
    or ``@<name>.setter``/``deleter``.

    :param node: Function AST node.
    :return: True if legitimately repeated.
    """
    dec: ast.expr
    for dec in node.decorator_list:
        if isinstance(dec, ast.Name) and dec.id in ("overload", "property"):
            return True
        elif isinstance(dec, ast.Attribute) and dec.attr in ("setter", "deleter", "getter", "overload"):
            return True
        else:
            pass
    return False


def test_no_duplicate_definitions() -> None:
    """
    Forbid duplicate function/class definitions in the same module or class body,
    and duplicate literal keys in dictionary literals.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        if not isinstance(tree, ast.Module):
            continue

        # Module-level duplicate def / class
        seen_mod: dict[str, int] = dict()
        stmt: ast.stmt
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if _is_property_or_overload(stmt):
                    continue
                if stmt.name in seen_mod:
                    violations.append(
                        f"{rel}:{stmt.lineno}: duplicate definition '{stmt.name}' (first at line {seen_mod[stmt.name]})"
                    )
                else:
                    seen_mod[stmt.name] = stmt.lineno
            elif isinstance(stmt, ast.ClassDef):
                if stmt.name in seen_mod:
                    violations.append(
                        f"{rel}:{stmt.lineno}: duplicate class '{stmt.name}' (first at line {seen_mod[stmt.name]})"
                    )
                else:
                    seen_mod[stmt.name] = stmt.lineno
            else:
                pass

        # Class-level duplicate methods & dict literal duplicate keys
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                seen_cls: dict[str, int] = dict()
                cls_stmt: ast.stmt
                for cls_stmt in node.body:
                    if isinstance(cls_stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if _is_property_or_overload(cls_stmt):
                            continue
                        if cls_stmt.name in seen_cls:
                            violations.append(
                                f"{rel}:{cls_stmt.lineno}: duplicate method '{node.name}.{cls_stmt.name}' "
                                f"(first at line {seen_cls[cls_stmt.name]})"
                            )
                        else:
                            seen_cls[cls_stmt.name] = cls_stmt.lineno
                    else:
                        pass
            elif isinstance(node, ast.Dict):
                seen_keys: dict[object, int] = dict()
                k: ast.expr | None
                for k in node.keys:
                    if isinstance(k, ast.Constant) and isinstance(k.value, (str, int, float, bytes, bool)):
                        typed_key: tuple[type, object] = (type(k.value), k.value)
                        if typed_key in seen_keys:
                            violations.append(
                                f"{rel}:{k.lineno}: duplicate dict key {k.value!r} (first at line {seen_keys[typed_key]})"
                            )
                        else:
                            seen_keys[typed_key] = k.lineno
                    else:
                        pass
            else:
                pass

    assert not violations, "Duplicate definitions / dict keys found:\n" + "\n".join(violations)


def _extract_slots(cls_node: ast.ClassDef) -> set[str]:
    """
    Extract literal string slot names declared in ``__slots__`` on ``cls_node``.

    :param cls_node: ClassDef AST node.
    :return: Set of slot names.
    """
    slots: set[str] = set()
    stmt: ast.stmt
    for stmt in cls_node.body:
        val: ast.expr | None = None
        if isinstance(stmt, ast.Assign):
            t: ast.expr
            for t in stmt.targets:
                if isinstance(t, ast.Name) and t.id == "__slots__":
                    val = stmt.value
                else:
                    pass
        elif isinstance(stmt, ast.AnnAssign):
            if isinstance(stmt.target, ast.Name) and stmt.target.id == "__slots__":
                val = stmt.value
            else:
                pass
        else:
            pass

        if isinstance(val, (ast.Tuple, ast.List, ast.Set)):
            elt: ast.expr
            for elt in val.elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    slots.add(elt.value)
                else:
                    pass
        elif isinstance(val, ast.Constant) and isinstance(val.value, str):
            slots.add(val.value)
        else:
            pass
    return slots


def _rel_path_to_module_name(rel: str) -> str:
    """
    Convert a relative POSIX path to a dotted Python module name.

    :param rel: Relative POSIX path under ``SRC_ROOT``.
    :return: Dotted module name.
    """
    if rel.endswith("/__init__.py"):
        return rel[:-12].replace("/", ".")
    elif rel.endswith(".py"):
        return rel[:-3].replace("/", ".")
    else:
        return rel.replace("/", ".")


def test_no_shadowed_slots() -> None:
    """
    Forbid subclasses from re-declaring a ``__slots__`` attribute already owned by an
    ancestor class (which creates a second descriptor and silently shadows the parent slot).
    """
    classes_by_fqn: dict[str, tuple[set[str], list[str]]] = dict()
    module_imports: dict[str, dict[str, str]] = dict()
    class_locations: list[tuple[str, str, ast.ClassDef]] = list()

    core_roots: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers",
        ENGINE_ROOT / "DataStructures",
        ENGINE_ROOT / "Simulations",
    )
    for _, rel, tree in _iter_python_files(core_roots):
        if not isinstance(tree, ast.Module):
            continue
        mod_name: str = _rel_path_to_module_name(rel)
        imp_map: dict[str, str] = dict()
        stmt: ast.stmt
        for stmt in tree.body:
            if isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module is not None:
                if stmt.module.startswith(("VeraGridEngine", "VeraGrid")):
                    alias: ast.alias
                    for alias in stmt.names:
                        if alias.name != "*":
                            bound: str = alias.asname if alias.asname is not None else alias.name
                            imp_map[bound] = f"{stmt.module}.{alias.name}"
                        else:
                            pass
                else:
                    pass
            elif isinstance(stmt, ast.ClassDef):
                imp_map[stmt.name] = f"{mod_name}.{stmt.name}"
                class_locations.append((rel, mod_name, stmt))
            else:
                pass
        module_imports[mod_name] = imp_map

    for rel, mod_name, cls_node in class_locations:
        fqn: str = f"{mod_name}.{cls_node.name}"
        own_slots: set[str] = _extract_slots(cls_node)
        base_fqns: list[str] = list()
        base: ast.expr
        for base in cls_node.bases:
            if isinstance(base, ast.Name):
                resolved: str | None = module_imports.get(mod_name, {}).get(base.id, None)
                if resolved is not None:
                    base_fqns.append(resolved)
                else:
                    pass
            else:
                pass
        classes_by_fqn[fqn] = (own_slots, base_fqns)

    violations: list[str] = list()
    for rel, mod_name, cls_node in class_locations:
        fqn_cur: str = f"{mod_name}.{cls_node.name}"
        own_slots_cur, base_fqns_cur = classes_by_fqn.get(fqn_cur, (set(), list()))
        if not own_slots_cur or not base_fqns_cur:
            continue

        ancestor_slots: set[str] = set()
        queue: list[str] = list(base_fqns_cur)
        visited: set[str] = set()
        while queue:
            b_fqn: str = queue.pop()
            if b_fqn in visited:
                continue
            visited.add(b_fqn)
            b_info: tuple[set[str], list[str]] | None = classes_by_fqn.get(b_fqn, None)
            if b_info is not None:
                ancestor_slots.update(b_info[0])
                queue.extend(b_info[1])
            else:
                pass

        overlap: list[str] = sorted(own_slots_cur & ancestor_slots)
        if overlap:
            violations.append(f"{rel}:{cls_node.lineno}: {cls_node.name} re-declares parent slots {overlap}")
        else:
            pass

    assert not violations, "Shadowed __slots__ found in subclasses:\n" + "\n".join(violations)


def test_no_mutable_default_arguments() -> None:
    """
    Forbid mutable literal or constructor default argument values (``[]``, ``{}``,
    ``list()``, ``dict()``, ``set()``) across engine and GUI code.
    """
    violations: list[str] = list()
    core_roots: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers",
        ENGINE_ROOT / "DataStructures",
        ENGINE_ROOT / "Simulations",
    )
    for _, rel, tree in _iter_python_files(core_roots):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                defaults: list[ast.expr] = list(node.args.defaults)
                kd: ast.expr | None
                for kd in node.args.kw_defaults:
                    if kd is not None:
                        defaults.append(kd)
                    else:
                        pass
                d: ast.expr
                for d in defaults:
                    is_mutable: bool = False
                    if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                        is_mutable = True
                    elif isinstance(d, ast.Call) and isinstance(d.func, ast.Name):
                        if d.func.id in ("list", "dict", "set"):
                            is_mutable = True
                        else:
                            pass
                    else:
                        pass
                    if is_mutable:
                        fn_name: str = "<lambda>" if isinstance(node, ast.Lambda) else node.name
                        violations.append(f"{rel}:{d.lineno}: mutable default argument in {fn_name}")
                    else:
                        pass
            else:
                pass

    assert not violations, "Mutable default arguments found:\n" + "\n".join(violations)


def test_no_wildcard_imports() -> None:
    """
    Forbid ``from ... import *`` wildcard imports across ``Compilers``, ``DataStructures``,
    and ``Simulations`` (outside ``__init__.py`` package barrels).
    """
    core_roots: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers",
        ENGINE_ROOT / "DataStructures",
        ENGINE_ROOT / "Simulations",
    )
    violations: list[str] = list()
    p: Path
    for p, rel, tree in _iter_python_files(core_roots):
        if p.name == "__init__.py":
            continue
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                alias: ast.alias
                for alias in node.names:
                    if alias.name == "*":
                        mod: str = node.module or ""
                        violations.append(f"{rel}:{node.lineno}: from {mod} import *")
                    else:
                        pass
            else:
                pass

    assert not violations, "Wildcard imports found:\n" + "\n".join(violations)


def _check_unreachable_in_block(rel: str, stmts: list[ast.stmt], violations: list[str]) -> None:
    """
    Recursively check statement lists for dead code after ``return``/``raise``/``break``/``continue``.

    :param rel: Relative file path.
    :param stmts: Statement list.
    :param violations: Output violation list.
    """
    terminated: bool = False
    stmt: ast.stmt
    for stmt in stmts:
        if terminated:
            violations.append(f"{rel}:{stmt.lineno}: unreachable statement after terminal control flow")
            break
        if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
            terminated = True
        elif isinstance(stmt, ast.If):
            _check_unreachable_in_block(rel, stmt.body, violations)
            _check_unreachable_in_block(rel, stmt.orelse, violations)
        elif isinstance(stmt, (ast.For, ast.AsyncFor, ast.While)):
            _check_unreachable_in_block(rel, stmt.body, violations)
            _check_unreachable_in_block(rel, stmt.orelse, violations)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            _check_unreachable_in_block(rel, stmt.body, violations)
        elif isinstance(stmt, ast.Try):
            _check_unreachable_in_block(rel, stmt.body, violations)
            h: ast.ExceptHandler
            for h in stmt.handlers:
                _check_unreachable_in_block(rel, h.body, violations)
            _check_unreachable_in_block(rel, stmt.orelse, violations)
            _check_unreachable_in_block(rel, stmt.finalbody, violations)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            _check_unreachable_in_block(rel, stmt.body, violations)
        else:
            pass


def test_no_unreachable_code() -> None:
    """
    Forbid statements immediately following ``return``, ``raise``, ``break``, or ``continue``
    in the same block.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        if isinstance(tree, ast.Module):
            _check_unreachable_in_block(rel, tree.body, violations)
        else:
            pass

    assert not violations, "Unreachable statements found:\n" + "\n".join(violations)


def test_no_identity_or_none_comparison_traps() -> None:
    """
    Forbid ``is`` / ``is not`` against non-bool/non-None literals and ``== None`` / ``!= None``.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                left: ast.expr = node.left
                op: ast.cmpop
                right: ast.expr
                for op, right in zip(node.ops, node.comparators):
                    if isinstance(op, (ast.Is, ast.IsNot)):
                        bad_left: bool = isinstance(left, ast.Constant) and not isinstance(left.value, (bool, type(None)))
                        bad_right: bool = isinstance(right, ast.Constant) and not isinstance(right.value, (bool, type(None)))
                        if bad_left or bad_right:
                            violations.append(f"{rel}:{node.lineno}: 'is'/'is not' with literal")
                        else:
                            pass
                    elif isinstance(op, (ast.Eq, ast.NotEq)):
                        none_left: bool = isinstance(left, ast.Constant) and left.value is None
                        none_right: bool = isinstance(right, ast.Constant) and right.value is None
                        if none_left or none_right:
                            violations.append(f"{rel}:{node.lineno}: use 'is None' / 'is not None' instead of == / !=")
                        else:
                            pass
                    else:
                        pass
                    left = right

    assert not violations, "Identity / None comparison traps found:\n" + "\n".join(violations)


def test_no_mutating_collection_during_iteration() -> None:
    """
    Forbid mutating a named collection (``del coll[...]``, ``pop``, ``remove``, ``clear``,
    ``append``, ``extend``, ``add``, ``discard``) directly while iterating over ``for ... in coll:``.
    """
    mutating_methods: frozenset[str] = frozenset({
        "pop", "remove", "clear", "append", "extend", "add", "discard", "update",
    })
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.AsyncFor)) and isinstance(node.iter, ast.Name):
                coll_name: str = node.iter.id
                body_node: ast.AST
                for body_node in node.body:
                    inner: ast.AST
                    for inner in ast.walk(body_node):
                        if isinstance(inner, ast.Delete):
                            t: ast.expr
                            for t in inner.targets:
                                if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id == coll_name:
                                    violations.append(
                                        f"{rel}:{inner.lineno}: 'del {coll_name}[...]' while iterating over '{coll_name}'"
                                    )
                                else:
                                    pass
                        elif isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute):
                            if isinstance(inner.func.value, ast.Name) and inner.func.value.id == coll_name:
                                if inner.func.attr in mutating_methods:
                                    violations.append(
                                        f"{rel}:{inner.lineno}: '{coll_name}.{inner.func.attr}(...)' while iterating over '{coll_name}'"
                                    )
                                else:
                                    pass
                            else:
                                pass
                        else:
                            pass
            else:
                pass

    assert not violations, "Collection mutated during iteration:\n" + "\n".join(violations)


def test_no_duplicate_elif_conditions() -> None:
    """
    Forbid duplicate conditions within the same ``if`` / ``elif`` chain.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        seen_if_nodes: set[int] = set()
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.If) and id(node) not in seen_if_nodes:
                seen_if_nodes.add(id(node))
                seen_conds: dict[str, int] = {ast.dump(node.test): node.lineno}
                cur: ast.If = node
                while len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If):
                    nxt: ast.If = cur.orelse[0]
                    seen_if_nodes.add(id(nxt))
                    dumped: str = ast.dump(nxt.test)
                    if dumped in seen_conds:
                        violations.append(
                            f"{rel}:{nxt.lineno}: duplicate elif condition (first at line {seen_conds[dumped]})"
                        )
                    else:
                        seen_conds[dumped] = nxt.lineno
                    cur = nxt

    assert not violations, "Duplicate if/elif conditions found:\n" + "\n".join(violations)


def _collect_local_names_in_fn(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """
    Collect all parameter and locally assigned variable names inside ``fn``.

    :param fn: Function AST node.
    :return: Set of local identifier names.
    """
    names: set[str] = set()
    arg: ast.arg
    for arg in [*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs]:
        names.add(arg.arg)
    if fn.args.vararg is not None:
        names.add(fn.args.vararg.arg)
    else:
        pass
    if fn.args.kwarg is not None:
        names.add(fn.args.kwarg.arg)
    else:
        pass

    node: ast.AST
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        else:
            pass
    return names


def _build_parent_map(tree: ast.AST) -> dict[int, ast.AST]:
    """
    Build a mapping from ``id(child)`` to its parent AST node.

    :param tree: Root AST node.
    :return: Parent lookup map.
    """
    parents: dict[int, ast.AST] = dict()
    parent: ast.AST
    for parent in ast.walk(tree):
        child: ast.AST
        for child in ast.iter_child_nodes(parent):
            parents[id(child)] = parent
    return parents


def _is_standalone_or_formatted_string(node: ast.Constant, parents: dict[int, ast.AST]) -> bool:
    """
    Return True if ``node`` is a docstring/standalone string expression or is
    passed into ``.format(...)`` (including via ``tr(...)`` / ``translate(...)``).

    :param node: String constant AST node.
    :param parents: Child-to-parent AST map.
    :return: True when the string should be ignored by the missing-f-string check.
    """
    direct_parent: ast.AST | None = parents.get(id(node), None)
    if isinstance(direct_parent, ast.Expr):
        return True
    else:
        pass

    cur: ast.AST = node
    while True:
        p: ast.AST | None = parents.get(id(cur), None)
        if p is None:
            return False
        else:
            pass
        if isinstance(p, ast.Attribute) and p.value is cur and p.attr == "format":
            return True
        else:
            pass
        if isinstance(p, ast.Call):
            if isinstance(p.func, ast.Attribute) and p.func.attr in ("tr", "translate", "format"):
                cur = p
            elif isinstance(p.func, ast.Name) and p.func.id in ("_", "_tr", "tr"):
                cur = p
            else:
                return False
        else:
            return False


def test_no_missing_f_string_prefix() -> None:
    """
    Catch plain string literals inside functions that contain ``{local_var}``
    placeholders matching a local variable or parameter without an ``f`` prefix
    and without ``.format(...)``.
    """
    violations: list[str] = list()

    rel: str
    tree: ast.AST
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        parents: dict[int, ast.AST] = _build_parent_map(tree)
        fn: ast.AST
        for fn in ast.walk(tree):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                local_names: set[str] = _collect_local_names_in_fn(fn)
                node: ast.AST
                for node in ast.walk(fn):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        if not _is_standalone_or_formatted_string(node, parents):
                            match: re.Match[str] | None
                            for match in PLACEHOLDER_RE.finditer(node.value):
                                ident: str = match.group(1)
                                if ident in local_names:
                                    violations.append(
                                        f"{rel}:{node.lineno}: plain string contains '{{{ident}}}' "
                                        f"(missing 'f' prefix or '.format(...)'?)"
                                    )
                                    break
                                else:
                                    pass
                        else:
                            pass
                    else:
                        pass
            else:
                pass

    assert not violations, "Possible missing f-string prefixes found:\n" + "\n".join(violations)
