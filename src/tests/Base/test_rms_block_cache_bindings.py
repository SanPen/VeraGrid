# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Binding identity of RMS source cached under a shared block content hash."""

from pathlib import Path
from typing import Callable, Dict, List

import numpy as np

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.blocks_cache import BlockStringCache
from VeraGridEngine.Utils.Symbolic.jit_compiler import RMSCompiler
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _evaluate_template_instance(compiler_names: List[str],
                                cache_path: Path | None,
                                func_suffix: str) -> tuple[np.ndarray, np.ndarray]:
    """
    Compile one instance of a two-terminal template and evaluate RHS and Jacobian.

    :param compiler_names: Runtime bindings of the from and to terminal variables.
    :param cache_path: SQLite block-cache path, or None for a fresh render.
    :param func_suffix: Suffix keeping generated function names distinct.
    :return: Residual vector and dense Jacobian at a fixed runtime point.
    """
    v_from: sym.Var = sym.Var("v_from")
    v_to: sym.Var = sym.Var("v_to")
    p_from: sym.Var = sym.Var("p_from")
    # Asymmetric terminal coefficients make every swapped binding observable.
    equations: List[sym.Expr] = list((
        p_from - (v_from - sym.Const(2.0) * v_to),
        v_from * v_from - sym.Const(3.0) * v_to,
    ))
    block: Block = Block(algebraic_vars=list((p_from,)), algebraic_eqs=equations)
    source_ids: List[str | None] = list(block.content_hash for _ in equations)
    names_dict: Dict[int, str] = {
        v_from.uid: compiler_names[0],
        v_to.uid: compiler_names[1],
        p_from.uid: compiler_names[2],
    }
    cache: BlockStringCache | None = None if cache_path is None else BlockStringCache(cache_path)
    compiler: RMSCompiler = RMSCompiler(
        variables=list((v_from, v_to, p_from)),
        diff_vars=list(),
        v_params=list(),
        c_params=list(),
        compiler_names_dict=names_dict,
        block_string_cache=cache,
    )
    rhs_fn: Callable = compiler.compile_rhs(equations, f"rhs_bind_{func_suffix}", source_ids)
    jacobian_fn: Callable = compiler.compile_sparse_jacobian(
        equations, list((v_from, v_to)), f"jac_bind_{func_suffix}", source_ids=source_ids)
    if cache is not None:
        cache.close()
    else:
        pass

    vrs: np.ndarray = np.array((1.5, -0.25, 7.0), dtype=np.float64)
    empty: np.ndarray = np.zeros(0, dtype=np.float64)
    rhs: np.ndarray = rhs_fn(vrs, empty, empty, empty)
    jacobian: np.ndarray = jacobian_fn(vrs, empty, empty, empty, 0.01).toarray()
    return rhs, jacobian


def test_permuted_template_bindings_never_reuse_cached_source(tmp_path: Path) -> None:
    """
    Verify a shared block cache keeps instance bindings apart, like a line with swapped buses.

    :param tmp_path: Temporary directory provided by pytest.
    :return: None.
    """
    cache_path: Path = tmp_path / "block_cache.sqlite"
    direct_names: List[str] = list(("vrs[0]", "vrs[1]", "vrs[2]"))
    swapped_names: List[str] = list(("vrs[1]", "vrs[0]", "vrs[2]"))

    # The first problem fills the persistent cache under the shared template hash.
    _evaluate_template_instance(direct_names, cache_path, "direct_warm")
    cached_rhs: np.ndarray
    cached_jacobian: np.ndarray
    cached_rhs, cached_jacobian = _evaluate_template_instance(swapped_names, cache_path, "swapped_warm")
    fresh_rhs: np.ndarray
    fresh_jacobian: np.ndarray
    fresh_rhs, fresh_jacobian = _evaluate_template_instance(swapped_names, None, "swapped_fresh")

    # Same variable set, different slots: the cached source must match a fresh render.
    np.testing.assert_array_equal(cached_rhs, fresh_rhs)
    np.testing.assert_array_equal(cached_jacobian, fresh_jacobian)


def _binding_digest(names_dict: Dict[int, str], expression: sym.Expr,
                    binding_names_memo: Dict[str, tuple[str, ...]] | None) -> str:
    """
    Build one RMS compiler over the given bindings and return the bound identity of an expression.

    :param names_dict: Compiler bindings; the compiler adds its own time-step binding to it.
    :param expression: Expression whose source-binding digest is requested.
    :param binding_names_memo: Optional memo shared between compilers of one problem build.
    :return: Source-binding digest, which includes the reserved binding names.
    """
    compiler: RMSCompiler = RMSCompiler(
        variables=list(),
        diff_vars=list(),
        v_params=list(),
        c_params=list(),
        compiler_names_dict=names_dict,
        binding_names_memo=binding_names_memo,
    )
    return compiler.get_expression_binding_digest(expression)


def test_shared_binding_names_memo_keeps_every_binding_name_reserved() -> None:
    """
    Verify that a compiler reusing a problem-wide binding memo reserves the same names as a fresh compiler.

    Generated temporaries must never overwrite a name read by any binding, such as
    an alias of another variable, even when the memo was filled by an earlier device.

    :return: None.
    """
    v: sym.Var = sym.Var("v")
    alias_owner: sym.Var = sym.Var("alias_owner")
    expression: sym.Expr = v * v + v
    memo: Dict[str, tuple[str, ...]] = dict()

    # The first device fills the memo; the second reuses every parsed binding.
    _binding_digest({v.uid: "vrs[0]", alias_owner.uid: "alias_0"}, expression, memo)
    shared_digest: str = _binding_digest({v.uid: "vrs[0]", alias_owner.uid: "alias_0"}, expression, memo)
    fresh_digest: str = _binding_digest({v.uid: "vrs[0]", alias_owner.uid: "alias_0"}, expression, None)
    plain_digest: str = _binding_digest({v.uid: "vrs[0]"}, expression, None)

    # Reuse is invisible, and the alias name really takes part in the reserved namespace.
    assert shared_digest == fresh_digest
    assert fresh_digest != plain_digest
