# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import ast
import builtins
import subprocess
import sys
from pathlib import Path
from typing import Iterator

SRC_ROOT: Path = Path(__file__).resolve().parents[2]
ENGINE_ROOT: Path = SRC_ROOT / "VeraGridEngine"
GUI_ROOT: Path = SRC_ROOT / "VeraGrid"

BUILTIN_NAMES: frozenset[str] = frozenset(dir(builtins)) | frozenset({
    "__name__",
    "__file__",
    "__doc__",
    "__package__",
    "__spec__",
    "__loader__",
    "__cached__",
    "__builtins__",
    "__all__",
    "__annotations__",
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


def _collect_target_names(target: ast.AST, out: set[str]) -> None:
    """
    Collect all variable names bound by an assignment or loop target AST node.

    :param target: Assignment target AST node.
    :param out: Destination set of bound names.
    """
    if isinstance(target, ast.Name):
        out.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        elt: ast.AST
        for elt in target.elts:
            _collect_target_names(elt, out)
    elif isinstance(target, ast.Starred):
        _collect_target_names(target.value, out)
    else:
        pass


def _collect_pattern_names(pattern: ast.AST, out: set[str]) -> None:
    """
    Collect all variable names bound by a structural ``match`` pattern node.

    :param pattern: Pattern AST node.
    :param out: Destination set of bound names.
    """
    if isinstance(pattern, ast.MatchAs):
        if pattern.name is not None:
            out.add(pattern.name)
        else:
            pass
        if pattern.pattern is not None:
            _collect_pattern_names(pattern.pattern, out)
        else:
            pass
    elif isinstance(pattern, ast.MatchStar):
        if pattern.name is not None:
            out.add(pattern.name)
        else:
            pass
    elif isinstance(pattern, ast.MatchMapping):
        if pattern.rest is not None:
            out.add(pattern.rest)
        else:
            pass
        p: ast.AST
        for p in pattern.patterns:
            _collect_pattern_names(p, out)
    elif isinstance(pattern, ast.MatchSequence):
        p_seq: ast.AST
        for p_seq in pattern.patterns:
            _collect_pattern_names(p_seq, out)
    elif isinstance(pattern, ast.MatchClass):
        p_cls: ast.AST
        for p_cls in pattern.patterns:
            _collect_pattern_names(p_cls, out)
        p_kw: ast.AST
        for p_kw in pattern.kwd_patterns:
            _collect_pattern_names(p_kw, out)
    elif isinstance(pattern, ast.MatchOr):
        p_or: ast.AST
        for p_or in pattern.patterns:
            _collect_pattern_names(p_or, out)
    else:
        pass


def _collect_bindings_in_block(stmts: list[ast.stmt], out: set[str], stop_at_defs: bool) -> bool:
    """
    Collect all names bound directly in a statement block (without descending into
    nested function/class bodies when ``stop_at_defs`` is ``True``).

    :param stmts: List of AST statements.
    :param out: Destination set of bound names.
    :param stop_at_defs: Whether to stop descending into inner ``def``/``class`` bodies.
    :return: ``True`` if a wildcard import ``from ... import *`` was encountered.
    """
    has_star_import: bool = False
    stack: list[ast.AST] = list(stmts)
    while stack:
        node: ast.AST = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(node.name)
            if stop_at_defs:
                continue
            else:
                pass
        elif isinstance(node, ast.Import):
            alias: ast.alias
            for alias in node.names:
                bound: str = alias.asname if alias.asname is not None else alias.name.split(".")[0]
                out.add(bound)
        elif isinstance(node, ast.ImportFrom):
            alias_from: ast.alias
            for alias_from in node.names:
                if alias_from.name == "*":
                    has_star_import = True
                else:
                    bound_from: str = alias_from.asname if alias_from.asname is not None else alias_from.name
                    out.add(bound_from)
        elif isinstance(node, ast.Assign):
            t: ast.AST
            for t in node.targets:
                _collect_target_names(t, out)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            _collect_target_names(node.target, out)
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            _collect_target_names(node.target, out)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            item: ast.withitem
            for item in node.items:
                if item.optional_vars is not None:
                    _collect_target_names(item.optional_vars, out)
                else:
                    pass
        elif isinstance(node, ast.ExceptHandler):
            if node.name is not None:
                out.add(node.name)
            else:
                pass
        elif isinstance(node, ast.Global):
            out.update(node.names)
        elif isinstance(node, ast.Nonlocal):
            out.update(node.names)
        elif isinstance(node, ast.NamedExpr):
            out.add(node.target.id)
        elif isinstance(node, ast.TypeAlias):
            out.add(node.name.id)
        elif isinstance(node, ast.match_case):
            _collect_pattern_names(node.pattern, out)
        else:
            pass

        child: ast.AST
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.add(child.name)
                else:
                    out.add(child.name)
            else:
                stack.append(child)
    return has_star_import


def _collect_arg_names(args: ast.arguments, out: set[str]) -> None:
    """
    Collect parameter names from a function or lambda ``ast.arguments`` node.

    :param args: Function arguments AST node.
    :param out: Destination set of parameter names.
    """
    a: ast.arg
    for a in args.posonlyargs:
        out.add(a.arg)
    for a in args.args:
        out.add(a.arg)
    for a in args.kwonlyargs:
        out.add(a.arg)
    if args.vararg is not None:
        out.add(args.vararg.arg)
    else:
        pass
    if args.kwarg is not None:
        out.add(args.kwarg.arg)
    else:
        pass


class _UndefinedNameChecker(ast.NodeVisitor):
    """AST visitor that tracks lexical scopes and records undefined name loads."""

    __slots__ = ("_rel", "_scopes", "_violations", "_has_star_import")

    def __init__(self, rel: str, module_bindings: set[str], has_star_import: bool) -> None:
        self._rel: str = rel
        self._scopes: list[set[str]] = [set(BUILTIN_NAMES) | module_bindings]
        self._violations: list[str] = list()
        self._has_star_import: bool = has_star_import

    def get_violations(self) -> list[str]:
        """Return collected undefined-name violation strings."""
        return self._violations

    def _is_bound(self, name: str) -> bool:
        """Return True if ``name`` is bound in any active lexical scope."""
        scope: set[str]
        for scope in reversed(self._scopes):
            if name in scope:
                return True
            else:
                pass
        return False

    def visit_Name(self, node: ast.Name) -> None:
        """Check ``Load`` name references against active lexical scopes."""
        if isinstance(node.ctx, ast.Load) and not self._has_star_import:
            if not self._is_bound(node.id):
                self._violations.append(f"{self._rel}:{node.lineno}: undefined name '{node.id}'")
            else:
                pass
        else:
            pass

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visit a function definition with its own local parameter/body scope."""
        self._visit_func(node, hidden_class_scope=None)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Visit an async function definition with its own local parameter/body scope."""
        self._visit_func(node, hidden_class_scope=None)

    def _visit_func(self, node: ast.FunctionDef | ast.AsyncFunctionDef, hidden_class_scope: set[str] | None) -> None:
        """Evaluate decorators/defaults/annotations in outer scope, then body in function scope."""
        dec: ast.expr
        for dec in node.decorator_list:
            self.visit(dec)
        d: ast.expr | None
        for d in node.args.defaults:
            self.visit(d)
        for d in node.args.kw_defaults:
            if d is not None:
                self.visit(d)
            else:
                pass

        func_scope: set[str] = set()
        _collect_arg_names(node.args, func_scope)
        tp: ast.type_param
        for tp in getattr(node, "type_params", []):
            func_scope.add(tp.name)
        _collect_bindings_in_block(node.body, func_scope, stop_at_defs=True)

        self._scopes.append(func_scope)
        a: ast.arg
        for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            if a.annotation is not None:
                self.visit(a.annotation)
            else:
                pass
        if node.args.vararg is not None and node.args.vararg.annotation is not None:
            self.visit(node.args.vararg.annotation)
        else:
            pass
        if node.args.kwarg is not None and node.args.kwarg.annotation is not None:
            self.visit(node.args.kwarg.annotation)
        else:
            pass
        if node.returns is not None:
            self.visit(node.returns)
        else:
            pass

        if hidden_class_scope is not None:
            # Methods do not close over their enclosing class body bindings.
            idx: int = len(self._scopes) - 2
            self._scopes.pop(idx)
            stmt: ast.stmt
            for stmt in node.body:
                self.visit(stmt)
            self._scopes.pop()
            self._scopes.append(hidden_class_scope)
        else:
            stmt_plain: ast.stmt
            for stmt_plain in node.body:
                self.visit(stmt_plain)
            self._scopes.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Evaluate class bases/decorators in outer scope and class body in temporary class scope."""
        dec: ast.expr
        for dec in node.decorator_list:
            self.visit(dec)
        base: ast.expr
        for base in node.bases:
            self.visit(base)
        kw: ast.keyword
        for kw in node.keywords:
            self.visit(kw.value)

        class_scope: set[str] = set()
        tp: ast.type_param
        for tp in getattr(node, "type_params", []):
            class_scope.add(tp.name)
        _collect_bindings_in_block(node.body, class_scope, stop_at_defs=True)

        self._scopes.append(class_scope)
        stmt: ast.stmt
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._visit_func(stmt, hidden_class_scope=class_scope)
            elif isinstance(stmt, ast.ClassDef):
                saved: set[str] = self._scopes.pop()
                self.visit(stmt)
                self._scopes.append(saved)
            else:
                self.visit(stmt)
        self._scopes.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        """Visit a lambda expression with its own parameter scope."""
        d: ast.expr
        for d in node.args.defaults:
            self.visit(d)
        kd: ast.expr | None
        for kd in node.args.kw_defaults:
            if kd is not None:
                self.visit(kd)
            else:
                pass
        lam_scope: set[str] = set()
        _collect_arg_names(node.args, lam_scope)
        self._scopes.append(lam_scope)
        self.visit(node.body)
        self._scopes.pop()

    def _visit_comprehension(self, generators: list[ast.comprehension], exprs: list[ast.expr]) -> None:
        """Visit comprehension generators left-to-right and element expressions in generator scope."""
        comp_scope: set[str] = set()
        self._scopes.append(comp_scope)
        gen: ast.comprehension
        for gen in generators:
            self.visit(gen.iter)
            _collect_target_names(gen.target, comp_scope)
            cond: ast.expr
            for cond in gen.ifs:
                self.visit(cond)
        e: ast.expr
        for e in exprs:
            self.visit(e)
        self._scopes.pop()

    def visit_ListComp(self, node: ast.ListComp) -> None:
        """Visit list comprehension."""
        self._visit_comprehension(node.generators, [node.elt])

    def visit_SetComp(self, node: ast.SetComp) -> None:
        """Visit set comprehension."""
        self._visit_comprehension(node.generators, [node.elt])

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> None:
        """Visit generator expression."""
        self._visit_comprehension(node.generators, [node.elt])

    def visit_DictComp(self, node: ast.DictComp) -> None:
        """Visit dict comprehension."""
        self._visit_comprehension(node.generators, [node.key, node.value])


def test_no_undefined_names() -> None:
    """
    Check all Python modules in ``VeraGridEngine`` and ``VeraGrid`` for undefined
    variables, missing imports, or unimported type names.
    """
    violations: list[str] = list()
    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        if not isinstance(tree, ast.Module):
            continue
        module_bindings: set[str] = set()
        has_star: bool = _collect_bindings_in_block(tree.body, module_bindings, stop_at_defs=True)
        checker: _UndefinedNameChecker = _UndefinedNameChecker(rel, module_bindings, has_star)
        checker.visit(tree)
        violations.extend(checker.get_violations())

    assert not violations, "Undefined names / missing imports found:\n" + "\n".join(violations)


def _resolve_local_module_file(module_name: str) -> Path | None:
    """
    Resolve a ``VeraGridEngine.*`` or ``VeraGrid.*`` module name to its source file.

    :param module_name: Dotted Python module path.
    :return: Matching ``.py`` or ``__init__.py`` path, or ``None`` if not found.
    """
    rel_parts: list[str] = module_name.split(".")
    py_candidate: Path = SRC_ROOT.joinpath(*rel_parts).with_suffix(".py")
    if py_candidate.is_file():
        return py_candidate
    init_candidate: Path = SRC_ROOT.joinpath(*rel_parts, "__init__.py")
    if init_candidate.is_file():
        return init_candidate
    return None


def _collect_import_error_guarded_lines(tree: ast.AST) -> set[int]:
    """
    Return line numbers of import statements guarded by a ``try ... except ImportError`` block.

    :param tree: Parsed module AST.
    :return: Set of guarded statement line numbers.
    """
    guarded: set[int] = set()
    node: ast.AST
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            catches_import_error: bool = False
            handler: ast.ExceptHandler
            for handler in node.handlers:
                if handler.type is None:
                    catches_import_error = True
                elif isinstance(handler.type, ast.Name) and handler.type.id in ("ImportError", "ModuleNotFoundError"):
                    catches_import_error = True
                elif isinstance(handler.type, ast.Tuple):
                    elt: ast.expr
                    for elt in handler.type.elts:
                        if isinstance(elt, ast.Name) and elt.id in ("ImportError", "ModuleNotFoundError"):
                            catches_import_error = True
                        else:
                            pass
                else:
                    pass
            if catches_import_error:
                stmt: ast.stmt
                for stmt in node.body:
                    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                        guarded.add(stmt.lineno)
                    else:
                        pass
            else:
                pass
        else:
            pass
    return guarded


def test_no_missing_local_imports() -> None:
    """
    Verify that all ``VeraGridEngine.*`` and ``VeraGrid.*`` module imports resolve
    to existing files and exported symbols.
    """
    export_cache: dict[Path, set[str]] = dict()
    violations: list[str] = list()

    for path, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        guarded_lines: set[int] = _collect_import_error_guarded_lines(tree)
        node: ast.AST
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                if node.lineno in guarded_lines:
                    continue
                alias: ast.alias
                for alias in node.names:
                    if alias.name.startswith(("VeraGridEngine", "VeraGrid")):
                        if _resolve_local_module_file(alias.name) is None:
                            violations.append(f"{rel}:{node.lineno}: missing module '{alias.name}'")
                        else:
                            pass
                    else:
                        pass
            elif isinstance(node, ast.ImportFrom):
                if node.lineno in guarded_lines:
                    continue
                if node.module is None or node.level != 0:
                    continue
                if not node.module.startswith(("VeraGridEngine", "VeraGrid")):
                    continue
                target_file: Path | None = _resolve_local_module_file(node.module)
                if target_file is None:
                    violations.append(f"{rel}:{node.lineno}: missing module '{node.module}'")
                    continue
                exports: set[str] | None = export_cache.get(target_file, None)
                if exports is None:
                    target_tree: ast.AST = ast.parse(target_file.read_text(encoding="utf-8"), filename=str(target_file))
                    exports = set()
                    if isinstance(target_tree, ast.Module):
                        has_star: bool = _collect_bindings_in_block(target_tree.body, exports, stop_at_defs=True)
                        if has_star:
                            exports.add("*")
                        else:
                            pass
                    else:
                        pass
                    export_cache[target_file] = exports
                else:
                    pass
                if "*" in exports:
                    continue
                alias_from: ast.alias
                for alias_from in node.names:
                    if alias_from.name == "*":
                        continue
                    submod_path: Path | None = _resolve_local_module_file(f"{node.module}.{alias_from.name}")
                    if alias_from.name not in exports and submod_path is None:
                        violations.append(
                            f"{rel}:{node.lineno}: '{alias_from.name}' not found in '{node.module}'"
                        )
                    else:
                        pass

    assert not violations, "Missing local imports found:\n" + "\n".join(violations)


def _has_decorator(node: ast.FunctionDef | ast.AsyncFunctionDef, names: tuple[str, ...]) -> bool:
    """
    Return True if ``node`` has a decorator matching any name in ``names``.

    :param node: Function AST node.
    :param names: Decorator identifier names to check.
    :return: True when matched.
    """
    dec: ast.expr
    for dec in node.decorator_list:
        if isinstance(dec, ast.Name) and dec.id in names:
            return True
        elif isinstance(dec, ast.Attribute) and dec.attr in names:
            return True
        else:
            pass
    return False


def _validate_call_against_signature(
    rel: str,
    call: ast.Call,
    callee_name: str,
    sig: ast.arguments,
    strip_self: bool,
    violations: list[str],
) -> None:
    """
    Validate static positional and keyword arguments of ``call`` against ``sig``.

    :param rel: Relative file path for error reporting.
    :param call: Call AST node.
    :param callee_name: Display name of the called function or method.
    :param sig: Target ``ast.arguments`` signature.
    :param strip_self: Whether to drop the leading ``self`` parameter.
    :param violations: Output list of violation messages.
    """
    posonly: list[ast.arg] = list(sig.posonlyargs)
    regular: list[ast.arg] = list(sig.args)
    if strip_self:
        if posonly:
            posonly = posonly[1:]
        elif regular:
            regular = regular[1:]
        else:
            return
    else:
        pass

    all_pos: list[ast.arg] = posonly + regular
    n_pos_params: int = len(all_pos)
    n_pos_defaults: int = len(sig.defaults)
    n_pos_required: int = max(0, n_pos_params - n_pos_defaults)

    has_star_arg: bool = any(isinstance(a, ast.Starred) for a in call.args)
    has_double_star: bool = any(kw.arg is None for kw in call.keywords)

    n_positional_given: int = len(call.args)
    if not has_star_arg and sig.vararg is None and n_positional_given > n_pos_params:
        violations.append(
            f"{rel}:{call.lineno}: call to '{callee_name}' passes {n_positional_given} positional args (max {n_pos_params})"
        )
    else:
        pass

    kw_names_seen: set[str] = set()
    allowed_kw: set[str] = {a.arg for a in regular} | {a.arg for a in sig.kwonlyargs}
    posonly_names: set[str] = {a.arg for a in posonly}
    positional_param_names: list[str] = [a.arg for a in all_pos]
    covered_positional: set[str] = set(positional_param_names[:n_positional_given])

    kw: ast.keyword
    for kw in call.keywords:
        if kw.arg is None:
            continue
        if kw.arg in kw_names_seen:
            violations.append(f"{rel}:{call.lineno}: duplicate keyword '{kw.arg}' in call to '{callee_name}'")
        else:
            kw_names_seen.add(kw.arg)
        if kw.arg in covered_positional and not has_star_arg:
            violations.append(f"{rel}:{call.lineno}: multiple values for '{kw.arg}' in call to '{callee_name}'")
        else:
            pass
        if sig.kwarg is None and kw.arg not in allowed_kw:
            if kw.arg in posonly_names:
                violations.append(
                    f"{rel}:{call.lineno}: positional-only arg '{kw.arg}' passed by keyword to '{callee_name}'"
                )
            else:
                violations.append(
                    f"{rel}:{call.lineno}: unexpected keyword '{kw.arg}' in call to '{callee_name}'"
                )
        else:
            pass

    if not has_star_arg and not has_double_star:
        idx: int
        for idx in range(n_pos_required):
            req_name: str = positional_param_names[idx]
            if idx >= n_positional_given and req_name not in kw_names_seen:
                violations.append(
                    f"{rel}:{call.lineno}: missing required argument '{req_name}' in call to '{callee_name}'"
                )
            else:
                pass
        kw_idx: int
        for kw_idx, kw_arg in enumerate(sig.kwonlyargs):
            if kw_idx < len(sig.kw_defaults) and sig.kw_defaults[kw_idx] is None:
                if kw_arg.arg not in kw_names_seen:
                    violations.append(
                        f"{rel}:{call.lineno}: missing required keyword-only argument '{kw_arg.arg}' in call to '{callee_name}'"
                    )
                else:
                    pass
            else:
                pass
    else:
        pass


def _collect_top_level_inits(tree: ast.Module) -> dict[str, ast.arguments]:
    """
    Collect unambiguous top-level class ``__init__`` signatures from a module AST.

    :param tree: Parsed module AST.
    :return: Mapping of class name to ``__init__`` ``ast.arguments``.
    """
    class_inits: dict[str, ast.arguments] = dict()
    counts: dict[str, int] = dict()
    stmt: ast.stmt
    for stmt in tree.body:
        if isinstance(stmt, ast.ClassDef):
            counts[stmt.name] = counts.get(stmt.name, 0) + 1
            cls_stmt: ast.stmt
            for cls_stmt in stmt.body:
                if isinstance(cls_stmt, ast.FunctionDef) and cls_stmt.name == "__init__":
                    if not _has_decorator(cls_stmt, ("overload",)):
                        class_inits[stmt.name] = cls_stmt.args
                    else:
                        pass
                else:
                    pass
        else:
            pass
    name: str
    cnt: int
    for name, cnt in counts.items():
        if cnt > 1:
            class_inits.pop(name, None)
        else:
            pass
    return class_inits


class _CallSignatureChecker(ast.NodeVisitor):
    """AST visitor checking calls to module functions, constructors, ``mod.fn``, and ``self.method``."""

    __slots__ = ("_rel", "_module_funcs", "_class_inits", "_module_aliases", "_class_stack", "_shadow_stack", "_violations")

    def __init__(
        self,
        rel: str,
        module_funcs: dict[str, ast.arguments],
        class_inits: dict[str, ast.arguments],
        module_aliases: dict[str, dict[str, ast.arguments]],
    ) -> None:
        self._rel: str = rel
        self._module_funcs: dict[str, ast.arguments] = module_funcs
        self._class_inits: dict[str, ast.arguments] = class_inits
        self._module_aliases: dict[str, dict[str, ast.arguments]] = module_aliases
        self._class_stack: list[dict[str, ast.arguments]] = list()
        self._shadow_stack: list[set[str]] = list()
        self._violations: list[str] = list()

    def get_violations(self) -> list[str]:
        """Return collected call-signature violation strings."""
        return self._violations

    def _is_shadowed(self, name: str) -> bool:
        """Return True if ``name`` is locally bound/imported in an enclosing function scope."""
        s: set[str]
        for s in self._shadow_stack:
            if name in s:
                return True
            else:
                pass
        return False

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Track local bindings inside function scopes so shadowed module names are skipped."""
        local_names: set[str] = set()
        _collect_arg_names(node.args, local_names)
        _collect_bindings_in_block(node.body, local_names, stop_at_defs=True)
        self._shadow_stack.append(local_names)
        self.generic_visit(node)
        self._shadow_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Track local bindings inside async function scopes so shadowed module names are skipped."""
        local_names: set[str] = set()
        _collect_arg_names(node.args, local_names)
        _collect_bindings_in_block(node.body, local_names, stop_at_defs=True)
        self._shadow_stack.append(local_names)
        self.generic_visit(node)
        self._shadow_stack.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Collect unambiguous instance-method signatures on ``node`` and check its body."""
        methods: dict[str, ast.arguments] = dict()
        counts: dict[str, int] = dict()
        stmt: ast.stmt
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                counts[stmt.name] = counts.get(stmt.name, 0) + 1
                if not _has_decorator(stmt, ("staticmethod", "classmethod", "overload")):
                    methods[stmt.name] = stmt.args
                else:
                    pass
            else:
                pass
        ambiguous: list[str] = [name for name, cnt in counts.items() if cnt > 1]
        for name in ambiguous:
            methods.pop(name, None)

        self._class_stack.append(methods)
        self.generic_visit(node)
        self._class_stack.pop()

    def visit_Call(self, node: ast.Call) -> None:
        """Validate calls to known module functions, constructors, ``mod.fn``, or ``self.<method>``."""
        if isinstance(node.func, ast.Name):
            if not self._is_shadowed(node.func.id):
                fn_sig: ast.arguments | None = self._module_funcs.get(node.func.id, None)
                if fn_sig is not None:
                    _validate_call_against_signature(
                        self._rel, node, node.func.id, fn_sig, strip_self=False, violations=self._violations
                    )
                else:
                    init_sig: ast.arguments | None = self._class_inits.get(node.func.id, None)
                    if init_sig is not None:
                        _validate_call_against_signature(
                            self._rel, node, f"{node.func.id}.__init__", init_sig, strip_self=True, violations=self._violations
                        )
                    else:
                        pass
            else:
                pass
        elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            if node.func.value.id == "self" and self._class_stack:
                meth_sig: ast.arguments | None = self._class_stack[-1].get(node.func.attr, None)
                if meth_sig is not None:
                    _validate_call_against_signature(
                        self._rel, node, f"self.{node.func.attr}", meth_sig, strip_self=True, violations=self._violations
                    )
                else:
                    pass
            elif not self._is_shadowed(node.func.value.id):
                mod_funcs: dict[str, ast.arguments] | None = self._module_aliases.get(node.func.value.id, None)
                if mod_funcs is not None:
                    mod_fn_sig: ast.arguments | None = mod_funcs.get(node.func.attr, None)
                    if mod_fn_sig is not None:
                        _validate_call_against_signature(
                            self._rel, node, f"{node.func.value.id}.{node.func.attr}", mod_fn_sig, strip_self=False, violations=self._violations
                        )
                    else:
                        pass
                else:
                    pass
            else:
                pass
        else:
            pass
        self.generic_visit(node)


def _rel_path_to_module_name(rel: str) -> str:
    """
    Convert a relative POSIX path like ``VeraGridEngine/IO/file_save.py`` to a dotted module name.

    :param rel: Relative POSIX path under ``SRC_ROOT``.
    :return: Dotted Python module name.
    """
    if rel.endswith("/__init__.py"):
        return rel[:-12].replace("/", ".")
    elif rel.endswith(".py"):
        return rel[:-3].replace("/", ".")
    else:
        return rel.replace("/", ".")


def _collect_top_level_funcs(tree: ast.Module) -> dict[str, ast.arguments]:
    """
    Collect unambiguous top-level function signatures from a module AST.

    :param tree: Parsed module AST.
    :return: Mapping of function name to ``ast.arguments``.
    """
    module_funcs: dict[str, ast.arguments] = dict()
    counts: dict[str, int] = dict()
    stmt: ast.stmt
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            counts[stmt.name] = counts.get(stmt.name, 0) + 1
            if not _has_decorator(stmt, ("overload", "intrinsic")):
                module_funcs[stmt.name] = stmt.args
            else:
                pass
        else:
            pass
    name: str
    cnt: int
    for name, cnt in counts.items():
        if cnt > 1:
            module_funcs.pop(name, None)
        else:
            pass
    return module_funcs


def test_no_invalid_call_arguments() -> None:
    """
    Check calls to same-module functions, cross-module imported functions, constructors,
    module-qualified ``mod.fn`` calls, and ``self.<method>`` for wrong argument counts,
    unexpected keyword arguments, duplicate keywords, or missing required arguments.
    """
    parsed_modules: list[tuple[str, ast.Module]] = list()
    funcs_by_module: dict[str, dict[str, ast.arguments]] = dict()
    inits_by_module: dict[str, dict[str, ast.arguments]] = dict()

    for _, rel, tree in _iter_python_files((ENGINE_ROOT, GUI_ROOT)):
        if not isinstance(tree, ast.Module):
            continue
        mod_name: str = _rel_path_to_module_name(rel)
        funcs_by_module[mod_name] = _collect_top_level_funcs(tree)
        inits_by_module[mod_name] = _collect_top_level_inits(tree)
        parsed_modules.append((rel, tree))

    violations: list[str] = list()
    for rel, tree in parsed_modules:
        mod_name_cur: str = _rel_path_to_module_name(rel)
        resolved_funcs: dict[str, ast.arguments] = dict()
        resolved_inits: dict[str, ast.arguments] = dict()
        module_aliases: dict[str, dict[str, ast.arguments]] = dict()

        stmt: ast.stmt
        for stmt in tree.body:
            if isinstance(stmt, ast.Import):
                imp_alias: ast.alias
                for imp_alias in stmt.names:
                    if imp_alias.asname is not None and imp_alias.name.startswith(("VeraGridEngine", "VeraGrid")):
                        mod_target: dict[str, ast.arguments] | None = funcs_by_module.get(imp_alias.name, None)
                        if mod_target is not None:
                            module_aliases[imp_alias.asname] = mod_target
                        else:
                            pass
                    else:
                        pass
            elif isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module is not None:
                if stmt.module.startswith(("VeraGridEngine", "VeraGrid")):
                    target_funcs: dict[str, ast.arguments] | None = funcs_by_module.get(stmt.module, None)
                    target_inits: dict[str, ast.arguments] | None = inits_by_module.get(stmt.module, None)
                    alias: ast.alias
                    for alias in stmt.names:
                        if alias.name == "*":
                            continue
                        bound_name: str = alias.asname if alias.asname is not None else alias.name
                        if target_funcs is not None:
                            fn_sig: ast.arguments | None = target_funcs.get(alias.name, None)
                            if fn_sig is not None:
                                resolved_funcs[bound_name] = fn_sig
                            else:
                                pass
                        else:
                            pass
                        if target_inits is not None:
                            init_sig: ast.arguments | None = target_inits.get(alias.name, None)
                            if init_sig is not None:
                                resolved_inits[bound_name] = init_sig
                            else:
                                pass
                        else:
                            pass
                        submod_funcs: dict[str, ast.arguments] | None = funcs_by_module.get(f"{stmt.module}.{alias.name}", None)
                        if submod_funcs is not None:
                            module_aliases[bound_name] = submod_funcs
                        else:
                            pass
                else:
                    pass
            else:
                pass

        resolved_funcs.update(funcs_by_module.get(mod_name_cur, {}))
        resolved_inits.update(inits_by_module.get(mod_name_cur, {}))
        checker: _CallSignatureChecker = _CallSignatureChecker(rel, resolved_funcs, resolved_inits, module_aliases)
        checker.visit(tree)
        violations.extend(checker.get_violations())

    assert not violations, "Invalid function/method call arguments found:\n" + "\n".join(violations)


def test_no_circular_import_failures() -> None:
    """
    Verify in a clean Python subprocess that importing ``VeraGridEngine`` and its
    major subpackages succeeds without circular-import or ``NameError`` failures.
    """
    probe_code: str = (
        "import importlib, sys\n"
        f"sys.path.insert(0, {str(SRC_ROOT)!r})\n"
        "import VeraGridEngine\n"
        "assert VeraGridEngine.PROPERLY_LOADED_API is True, 'VeraGridEngine.PROPERLY_LOADED_API is False'\n"
        "from VeraGridEngine import LinearAnalysis\n"
        "assert LinearAnalysis is not None\n"
        "for mod in (\n"
        "    'VeraGridEngine.api',\n"
        "    'VeraGridEngine.Compilers',\n"
        "    'VeraGridEngine.Simulations',\n"
        "    'VeraGridEngine.IO.sienna',\n"
        "    'VeraGridEngine.Templates.Rms',\n"
        "    'VeraGridEngine.Templates.Emt',\n"
        "    'VeraGridEngine.Utils.Symbolic.templates_common_functions',\n"
        "):\n"
        "    importlib.import_module(mod)\n"
    )
    result: subprocess.CompletedProcess[str] = subprocess.run(
        [sys.executable, "-c", probe_code],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        "Circular/broken import detected during clean package load:\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
