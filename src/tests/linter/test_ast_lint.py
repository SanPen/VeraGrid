# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import ast
from pathlib import Path
from typing import Iterator

SRC_ROOT: Path = Path(__file__).resolve().parents[2]
ENGINE_ROOT: Path = SRC_ROOT / "VeraGridEngine"
GUI_ROOT: Path = SRC_ROOT / "VeraGrid"

# Files in Simulations/ where getattr/setattr are genuinely required for generic results serialization
GETATTR_ALLOWLIST: frozenset[str] = frozenset({
    "VeraGridEngine/Simulations/results_template.py",
})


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


def test_no_keyword_only_star_comma() -> None:
    """
    Forbid ``*,`` keyword-only separators in function signatures across engine and GUI code.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.args.kwonlyargs and node.args.vararg is None:
                    violations.append(f"{rel}:{node.lineno}: {node.name}")

    assert not violations, "Keyword-only '*' separator found:\n" + "\n".join(violations)


def test_no_getattr_setattr_hasattr_in_engine_core() -> None:
    """
    Forbid getattr/setattr/hasattr in Compilers, DataStructures, and Simulations
    (outside documented legacy allowlist). Dynamic attribute access belongs in
    EditableDevice, serialization/IO, or explicit infrastructure.
    """
    core_roots: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers",
        ENGINE_ROOT / "DataStructures",
        ENGINE_ROOT / "Simulations",
    )
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files(core_roots):
        if rel in GETATTR_ALLOWLIST:
            continue
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in ("getattr", "setattr", "hasattr"):
                    violations.append(f"{rel}:{node.lineno}: {node.func.id}()")

    assert not violations, "Disallowed getattr/setattr/hasattr in engine core:\n" + "\n".join(violations)


def test_no_lambdas_in_engine_core() -> None:
    """
    Forbid lambda expressions in Compilers, DataStructures, and Simulations,
    keeping lambdas restricted to GUI Qt action wiring, plugins, and IO helpers.
    """
    core_roots: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers",
        ENGINE_ROOT / "DataStructures",
        ENGINE_ROOT / "Simulations",
    )
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files(core_roots):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Lambda):
                violations.append(f"{rel}:{node.lineno}: lambda")

    assert not violations, "Disallowed lambda in engine core:\n" + "\n".join(violations)


def test_no_nested_functions() -> None:
    """
    Forbid nested function definitions across engine and GUI code.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                child: ast.AST
                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        violations.append(f"{rel}:{child.lineno}: nested {child.name} inside {node.name}")

    assert not violations, "Nested function definition found:\n" + "\n".join(violations)


def test_no_any_in_opf_nc_applier_and_power_flow_drivers() -> None:
    """
    Ensure OPF-to-NC application, circuit compilers, and power flow drivers avoid ``Any``.
    """
    checked_files: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers" / "opf_nc_applier.py",
        ENGINE_ROOT / "Compilers" / "circuit_to_data.py",
        ENGINE_ROOT / "Compilers" / "update_data.py",
        ENGINE_ROOT / "Simulations" / "PowerFlow" / "power_flow_worker.py",
        ENGINE_ROOT / "Simulations" / "PowerFlow" / "power_flow_driver.py",
        ENGINE_ROOT / "Simulations" / "PowerFlow" / "power_flow_ts_driver.py",
    )
    violations: list[str] = list()
    p: Path
    for p in checked_files:
        rel: str = p.relative_to(SRC_ROOT).as_posix()
        tree: ast.AST = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id == "Any":
                violations.append(f"{rel}:{node.lineno}: Any")

    assert not violations, "Disallowed Any annotation/import:\n" + "\n".join(violations)


def test_no_private_problem_attribute_access() -> None:
    """
    Forbid accessing private/protected ``.problem._*`` attributes from outside the problem class;
    use public properties or methods on the problem instead.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr.startswith("_") and not node.attr.startswith("__"):
                if isinstance(node.value, ast.Attribute) and node.value.attr == "problem":
                    violations.append(f"{rel}:{node.lineno}: .problem.{node.attr}")

    assert not violations, "Disallowed private .problem._* access:\n" + "\n".join(violations)


# Documented circular/lazy-driver imports inside functions in Simulations/
def test_no_in_function_imports() -> None:
    """
    Forbid imports inside functions across ``VeraGridEngine`` and ``VeraGrid``.
    """
    violations: list[str] = list()
    rel: str
    tree: ast.AST
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                child: ast.AST
                for child in ast.walk(node):
                    if isinstance(child, (ast.Import, ast.ImportFrom)):
                        violations.append(f"{rel}:{child.lineno}: import inside {node.name}()")
                    else:
                        pass
            else:
                pass

    assert not violations, "In-function import found:\n" + "\n".join(violations)


def test_no_private_symbol_imports() -> None:
    """
    Forbid importing private symbols (starting with ``_``, excluding dunder names)
    across ``VeraGridEngine`` and ``VeraGrid`` modules.
    """
    violations: list[str] = list()
    rel: str
    tree: ast.AST
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module is not None:
                if node.module.startswith(("VeraGridEngine", "VeraGrid")):
                    alias: ast.alias
                    for alias in node.names:
                        if alias.name.startswith("_") and not alias.name.startswith("__"):
                            violations.append(
                                f"{rel}:{node.lineno}: private symbol import '{alias.name}' from '{node.module}'"
                            )
                        else:
                            pass
                else:
                    pass
            else:
                pass

    assert not violations, "Private symbol imports found:\n" + "\n".join(violations)


def test_no_external_private_attribute_access_in_compilers_and_datastructures() -> None:
    """
    Forbid accessing private/protected ``obj._*`` attributes from outside ``self``/``cls``
    (or same-class helper methods inside the owning class) in ``Compilers`` and ``DataStructures``.
    """
    core_roots: tuple[Path, ...] = (
        ENGINE_ROOT / "Compilers",
        ENGINE_ROOT / "DataStructures",
    )
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files(core_roots):
        class_private_methods: dict[ast.ClassDef, set[str]] = dict()
        parent_map: dict[ast.AST, ast.AST] = dict()
        parent_node: ast.AST
        for parent_node in ast.walk(tree):
            child_node: ast.AST
            for child_node in ast.iter_child_nodes(parent_node):
                parent_map[child_node] = parent_node
            if isinstance(parent_node, ast.ClassDef):
                priv: set[str] = set()
                stmt: ast.stmt
                for stmt in parent_node.body:
                    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name.startswith("_"):
                        priv.add(stmt.name)
                    else:
                        pass
                class_private_methods[parent_node] = priv
            else:
                pass

        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr.startswith("_") and not node.attr.startswith("__"):
                if isinstance(node.value, ast.Name) and node.value.id in ("self", "cls"):
                    continue
                cur: ast.AST | None = parent_map.get(node, None)
                in_owning_class: bool = False
                while cur is not None:
                    if isinstance(cur, ast.ClassDef) and node.attr in class_private_methods.get(cur, set()):
                        in_owning_class = True
                        break
                    else:
                        cur = parent_map.get(cur, None)
                if not in_owning_class:
                    violations.append(f"{rel}:{node.lineno}: .{node.attr}")
                else:
                    pass
            else:
                pass

    assert not violations, "Disallowed external private attribute access:\n" + "\n".join(violations)
