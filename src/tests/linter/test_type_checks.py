# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path
from typing import TypedDict

import pyright
import pytest


class PyrightPosition(TypedDict):
    """Source position reported by Pyright JSON diagnostics."""

    line: int
    character: int


class PyrightRange(TypedDict):
    """Source range reported by Pyright JSON diagnostics."""

    start: PyrightPosition
    end: PyrightPosition


class PyrightDiagnostic(TypedDict, total=False):
    """Single diagnostic entry emitted by Pyright ``--outputjson``."""

    file: str
    severity: str
    message: str
    rule: str
    range: PyrightRange


class PyrightReport(TypedDict, total=False):
    """Top-level JSON payload emitted by Pyright ``--outputjson``."""

    version: str
    generalDiagnostics: list[PyrightDiagnostic]

REPO_ROOT: Path = Path(__file__).resolve().parents[3]
SRC_ROOT: Path = REPO_ROOT / "src"
PYRIGHT_CONFIG: Path = REPO_ROOT / "pyrightconfig.json"

EXCLUDED_DIRS: frozenset[str] = frozenset({"ThirdParty", "__pycache__", "data", "dist"})
EXCLUDED_FILES: frozenset[str] = frozenset({"setup.py"})


def _discover_package_targets() -> tuple[str, ...]:
    """
    Discover all ``VeraGridEngine`` and ``VeraGrid`` subpackages and top-level modules.

    ``VeraGrid/Gui`` is expanded one level deeper into its subpackages so each
    parametrized test item remains fast and localized.

    :return: Sorted tuple of repository-relative target paths.
    """
    targets: list[str] = list()
    roots: tuple[Path, ...] = (SRC_ROOT / "VeraGridEngine", SRC_ROOT / "VeraGrid")

    root: Path
    for root in roots:
        if not root.exists():
            continue
        else:
            pass

        entry: Path
        for entry in sorted(root.iterdir()):
            if entry.name in EXCLUDED_DIRS:
                continue
            elif entry.is_file() and entry.suffix == ".py" and entry.name not in EXCLUDED_FILES:
                targets.append(entry.relative_to(REPO_ROOT).as_posix())
            elif entry.is_dir():
                if entry.name == "Gui" and root.name == "VeraGrid":
                    gui_entry: Path
                    for gui_entry in sorted(entry.iterdir()):
                        if gui_entry.name in EXCLUDED_DIRS:
                            continue
                        elif gui_entry.is_file() and gui_entry.suffix == ".py":
                            targets.append(gui_entry.relative_to(REPO_ROOT).as_posix())
                        elif gui_entry.is_dir() and any(gui_entry.rglob("*.py")):
                            targets.append(gui_entry.relative_to(REPO_ROOT).as_posix())
                        else:
                            pass
                elif any(entry.rglob("*.py")):
                    targets.append(entry.relative_to(REPO_ROOT).as_posix())
                else:
                    pass
            else:
                pass

    return tuple(targets)


PYRIGHT_TARGETS: tuple[str, ...] = _discover_package_targets()


def _iter_target_python_files(target_path: Path) -> list[Path]:
    """
    Collect Python source files under ``target_path``, excluding ``ThirdParty``.

    :param target_path: File or directory path to inspect.
    :return: Sorted list of Python file paths.
    """
    if target_path.is_file():
        return [target_path]
    else:
        files: list[Path] = list()
        py_file: Path
        for py_file in sorted(target_path.rglob("*.py")):
            if "ThirdParty" in py_file.parts or "__pycache__" in py_file.parts:
                continue
            elif py_file.name.endswith(("_ui.py", "_rc.py")):
                continue
            else:
                files.append(py_file)
        return files


# @pytest.mark.parametrize("target", PYRIGHT_TARGETS)
@pytest.mark.skip("Skipping hardcore type testing")
def test_pyright_package_type_checks(target: str) -> None:
    """
    Run ``pyright`` static type analysis on ``target`` via the Python API.

    :param target: Repository-relative package or module path under ``VeraGrid`` or ``VeraGridEngine``.
    :return: None.
    """
    assert PYRIGHT_CONFIG.exists(), f"Missing pyright configuration at {PYRIGHT_CONFIG}"

    target_path: Path = REPO_ROOT / target
    completed: subprocess.CompletedProcess[str] | subprocess.CompletedProcess[bytes] = pyright.run(
        "--project",
        str(PYRIGHT_CONFIG),
        "--threads",
        "--outputjson",
        str(target_path),
        capture_output=True,
        text=True,
    )

    stdout_text: str = completed.stdout if isinstance(completed.stdout, str) else completed.stdout.decode("utf-8")
    assert stdout_text.strip(), (
        f"pyright produced no JSON output for {target} (exit={completed.returncode})"
    )

    payload: PyrightReport = json.loads(stdout_text)
    diagnostics: list[PyrightDiagnostic] = payload.get("generalDiagnostics", list())
    errors: list[str] = list()
    diag: PyrightDiagnostic
    for diag in diagnostics:
        if diag.get("severity") == "error":
            file_path: str = diag.get("file", "<unknown>")
            range_info: PyrightRange = diag.get("range", PyrightRange(
                start=PyrightPosition(line=0, character=0),
                end=PyrightPosition(line=0, character=0),
            ))
            start: PyrightPosition = range_info["start"]
            line: int = start["line"] + 1
            col: int = start["character"] + 1
            rule: str = diag.get("rule", "pyright")
            message: str = diag.get("message", "")
            errors.append(f"{file_path}:{line}:{col}: [{rule}] {message}")
        else:
            pass

    assert not errors, f"Pyright found {len(errors)} static type error(s) in {target}:\n" + "\n".join(errors)


# @pytest.mark.parametrize("target", PYRIGHT_TARGETS)
@pytest.mark.skip("Skipping hardcore type testing")
def test_function_annotations_complete(target: str) -> None:
    """
    Verify every function in ``target`` declares parameter and return type annotations.

    :param target: Repository-relative package or module path under ``VeraGrid`` or ``VeraGridEngine``.
    :return: None.
    """
    target_path: Path = REPO_ROOT / target
    py_files: list[Path] = _iter_target_python_files(target_path)
    missing: list[str] = list()

    py_file: Path
    for py_file in py_files:
        rel: str = py_file.relative_to(REPO_ROOT).as_posix()
        tree: ast.AST = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))

        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                all_args: list[ast.arg] = list()
                all_args.extend(node.args.posonlyargs)
                all_args.extend(node.args.args)
                all_args.extend(node.args.kwonlyargs)

                arg: ast.arg
                for arg in all_args:
                    if arg.arg in ("self", "cls"):
                        pass
                    elif arg.annotation is None:
                        missing.append(f"{rel}:{node.lineno}: {node.name}() missing annotation on '{arg.arg}'")
                    else:
                        pass

                if node.args.vararg is not None and node.args.vararg.annotation is None:
                    missing.append(f"{rel}:{node.lineno}: {node.name}() missing annotation on '*{node.args.vararg.arg}'")
                else:
                    pass

                if node.args.kwarg is not None and node.args.kwarg.annotation is None:
                    missing.append(f"{rel}:{node.lineno}: {node.name}() missing annotation on '**{node.args.kwarg.arg}'")
                else:
                    pass

                if node.returns is None:
                    missing.append(f"{rel}:{node.lineno}: {node.name}() missing return annotation")
                else:
                    pass
            else:
                pass

    assert not missing, f"Missing {len(missing)} type annotation(s) in {target}:\n" + "\n".join(missing)


def _find_forbidden_type_names(annotation: ast.AST | None) -> list[str]:
    """
    Find forbidden ``Any`` or ``object`` type references inside an annotation AST node.

    :param annotation: Annotation AST expression, or ``None``.
    :return: List of forbidden type names found.
    """
    if annotation is None:
        return list()
    else:
        found: list[str] = list()
        node: ast.AST
        for node in ast.walk(annotation):
            if isinstance(node, ast.Name) and node.id in ("Any", "object"):
                found.append(node.id)
            elif isinstance(node, ast.Attribute) and node.attr == "Any":
                found.append("Any")
            else:
                pass
        return found


# @pytest.mark.parametrize("target", PYRIGHT_TARGETS)
@pytest.mark.skip("Skipping hardcore type testing")
def test_no_any_or_object_annotations(target: str) -> None:
    """
    Forbid ``Any`` and ``object`` in function and variable type annotations under ``target``.

    :param target: Repository-relative package or module path under ``VeraGrid`` or ``VeraGridEngine``.
    :return: None.
    """
    target_path: Path = REPO_ROOT / target
    py_files: list[Path] = _iter_target_python_files(target_path)
    violations: list[str] = list()

    py_file: Path
    for py_file in py_files:
        rel: str = py_file.relative_to(REPO_ROOT).as_posix()
        tree: ast.AST = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))

        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                all_args: list[ast.arg] = list()
                all_args.extend(node.args.posonlyargs)
                all_args.extend(node.args.args)
                all_args.extend(node.args.kwonlyargs)
                if node.args.vararg is not None:
                    all_args.append(node.args.vararg)
                else:
                    pass
                if node.args.kwarg is not None:
                    all_args.append(node.args.kwarg)
                else:
                    pass

                arg: ast.arg
                for arg in all_args:
                    bad: list[str] = _find_forbidden_type_names(arg.annotation)
                    name: str
                    for name in bad:
                        violations.append(
                            f"{rel}:{node.lineno}: {node.name}() parameter '{arg.arg}' uses forbidden '{name}'"
                        )

                bad_ret: list[str] = _find_forbidden_type_names(node.returns)
                ret_name: str
                for ret_name in bad_ret:
                    violations.append(
                        f"{rel}:{node.lineno}: {node.name}() return annotation uses forbidden '{ret_name}'"
                    )
            elif isinstance(node, ast.AnnAssign):
                bad_var: list[str] = _find_forbidden_type_names(node.annotation)
                var_name: str
                for var_name in bad_var:
                    violations.append(
                        f"{rel}:{node.lineno}: variable annotation uses forbidden '{var_name}'"
                    )
            else:
                pass

    assert not violations, (
        f"Found {len(violations)} forbidden Any/object annotation(s) in {target}:\n" + "\n".join(violations)
    )
