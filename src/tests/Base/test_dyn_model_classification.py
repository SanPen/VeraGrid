"""Regressions for deterministic, read-only dynamic model classification."""

import cProfile
from _lsprof import profiler_entry
from typing import Dict, List, Tuple

from VeraGridEngine.Utils.Symbolic.block import Block, compare_n_blocks_structurally
from VeraGridEngine.Utils.Symbolic.compare_expressions_structure import _hash_expr, structural_hash
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Expr, Func, Func2, UnOp, Var
from VeraGridEngine.Utils.Symbolic.variable_alignment_engine import (
    VariableAlignmentData, VariableAlignmentEngine, align_variables,
)


class _Model:
    """Keep model coordinates available for independent grouping assertions."""

    __slots__ = ("root", "child", "state", "output", "input", "parameter", "factor")

    def __init__(self, factor: float = 2.0, runtime_parameter: bool = False) -> None:
        """Build a hierarchical model with repeated limiter subexpressions.

        :param factor: Literal coefficient that changes the equation structure.
        :param runtime_parameter: Whether the parameter has the event-parameter role.
        :return: None.
        """
        self.state: Var = Var("x")
        self.output: Var = Var("y")
        self.input: Var = Var("u")
        self.parameter: Var = Var("p")
        self.factor: Const = Const(factor)
        command: Expr = BinOp(BinOp(self.parameter, "*", self.state), "+", self.input)
        limited: Expr = Func2("min", Func2("max", command, Const(0.0)), self.factor)
        self.child: Block = Block(
            state_vars=list((self.state,)), state_eqs=list((limited,)),
            in_vars=list((self.state,)),
        )
        self.root: Block = Block(
            algebraic_vars=list((self.output,)),
            algebraic_eqs=list((BinOp(self.output, "-", self.state),)),
            children=list((self.child,)), in_vars=list((self.input,)),
        )
        if runtime_parameter:
            self.root.event_dict[self.parameter] = Const(1.0)
        else:
            self.root.parameters[self.parameter] = Const(1.0)


def test_structural_hash_preserves_legacy_digests() -> None:
    """Keep golden digests captured before optimizing the hash traversal.

    :return: None.
    """
    x: Var = Var("x")
    y: Var = Var("y")
    # These constants independently freeze persisted structural equivalence semantics.
    cases: Tuple[Tuple[Expr, str], ...] = (
        (Const(None), "c299efd77f0d06aa6a5761444b7fb15c53505c708213938d64b871bcd373ac02"),
        (Const(1.0 + 2.0j), "f5fb5bb988d35bad7a6cec4bbfce386e0ec1b4cd4d9d3e759bc9b6332ece803a"),
        (BinOp(x, "+", y), "2281bf358a2f73ce52ee56b4694af9f1f804f2f9bfa40b71919551736b6c3dc0"),
        (BinOp(x, "/", y), "071b011746f0522b13b1c63e1282203e776048d1336b82b9c315cf0d0376f040"),
        (UnOp("-", x), "769a2e9949f403ba40f47b2e94264775acc8af2787cd8d7753ff25cb76c8225d"),
        (Func(x, "sin"), "2191734d53a1ceafa69224cf3b0b4c24a412f5c1cf67b2e52656a20919a7e0a3"),
        (Func2("min", x, y), "e79ed485bcc111aa43a3a657bd21487341e4734a47a3416e91778aa8703e7b29"),
        (Func2("max", x, y), "b1e6626226746fd1ad00617b483bcd2e6e9a0bb7cedd419210ba5874658cbf40"),
        (Func2("atan2", x, y), "3ba8057ab523da48c9eb8555418daebaff0396034f2d0be805cfc54a4547ae07"),
    )
    expression: Expr
    expected: str
    for expression, expected in cases:
        assert structural_hash(expression) == expected


def test_limiter_hash_traversal_has_linear_call_count() -> None:
    """Guard algorithmic work rather than relying on unstable wall-clock timings.

    :return: None.
    """
    depth: int = 24
    expression: Expr = Var("x")
    index: int
    for index in range(depth):
        expression = Func2("max", expression, Const(index))
    profiler: cProfile.Profile = cProfile.Profile()
    profiler.runcall(_hash_expr, expression)
    call_count: int = 0
    entry: profiler_entry
    # Code objects identify the real recursion without replacing production functions.
    for entry in profiler.getstats():
        if isinstance(entry.code, str):
            pass
        else:
            if entry.code.co_name == "_hash_expr":
                call_count += entry.callcount
            else:
                pass
    assert 0 < call_count <= 2 * depth + 1


def test_shared_hash_nodes_are_reused_only_within_one_traversal() -> None:
    """Preserve mutable constants while reusing a repeated expression operand.

    :return: None.
    """
    value: Const = Const(2.0)
    expression: Expr = Func2("max", value, value)
    before: str = _hash_expr(expression)
    value.value = 3.0
    assert _hash_expr(expression) != before


def test_hierarchical_classification_preserves_groups_roles_and_models() -> None:
    """Group equivalent models without flattening or changing their originals.

    :return: None.
    """
    first: _Model = _Model()
    second: _Model = _Model()
    different_equation: _Model = _Model(factor=3.0)
    different_role: _Model = _Model(runtime_parameter=True)
    # Parameter values are inputs to vectorized instances, not equation identities.
    second.root.parameters[second.parameter].value = 7.0
    children_before: List[Block] = first.root.children
    states_before: List[Var] = first.child.state_vars
    equations_before: List[Expr] = first.child.state_eqs
    blocks: List[Block] = list((first.root, second.root, different_equation.root, different_role.root))
    groups: Dict[int, List[int]]
    variables: Dict[int, List[int]]
    groups, variables = compare_n_blocks_structurally(blocks)
    assert groups == dict((
        (first.root.uid, list((second.root.uid,))),
        (different_equation.root.uid, list()),
        (different_role.root.uid, list()),
    ))
    assert list(groups) == list((first.root.uid, different_equation.root.uid, different_role.root.uid))
    assert variables == dict((
        (first.state.uid, list((second.state.uid,))),
        (first.output.uid, list((second.output.uid,))),
        (first.input.uid, list((second.input.uid,))),
        (first.parameter.uid, list((second.parameter.uid,))),
    ))
    # The state equation visits p, x and u before the algebraic equation introduces y.
    assert list(variables) == list((first.parameter.uid, first.state.uid, first.input.uid, first.output.uid))
    assert first.root.children is children_before
    assert first.child.state_vars is states_before
    assert first.child.state_eqs is equations_before
    assert first.root.state_vars == list()
    assert first.child.in_vars[0] is first.state


def test_classification_refreshes_after_model_mutation() -> None:
    """Reject stale per-model caches after changing a model between invocations.

    :return: None.
    """
    first: _Model = _Model()
    second: _Model = _Model()
    blocks: List[Block] = list((first.root, second.root))
    before: Tuple[Dict[int, List[int]], Dict[int, List[int]]] = compare_n_blocks_structurally(blocks)
    assert before[0][first.root.uid] == list((second.root.uid,))
    second.factor.value = 5.0
    after: Tuple[Dict[int, List[int]], Dict[int, List[int]]] = compare_n_blocks_structurally(blocks)
    assert after == (dict(((first.root.uid, list()), (second.root.uid, list()))), dict())


def test_empty_and_singleton_model_classification_preserves_legacy_layout() -> None:
    """Keep empty mappings distinct from successful nonempty alignments.

    :return: None.
    """
    first: Block = Block()
    second: Block = Block()
    assert compare_n_blocks_structurally(list()) == (dict(), dict())
    assert compare_n_blocks_structurally(list((first,))) == (dict(((first.uid, list()),)), dict())
    assert compare_n_blocks_structurally(list((first, second))) == (
        dict(((first.uid, list()), (second.uid, list()))), dict(),
    )


def test_signature_index_preserves_equal_names_occurrences_and_order() -> None:
    """Distinguish variable positions even when their display names are equal.

    :return: None.
    """
    first: Var = Var("same")
    second: Var = Var("same")
    target_first: Var = Var("same")
    target_second: Var = Var("same")
    source: List[Expr] = list((BinOp(first, "-", second), BinOp(first, "*", first)))
    target: List[Expr] = list((BinOp(target_second, "*", target_second),
                             BinOp(target_second, "-", target_first)))
    expected: Dict[int, int] = dict(((first.uid, target_second.uid), (second.uid, target_first.uid)))
    assert align_variables(source, target) == expected
    assert align_variables(source, target, VariableAlignmentData(source), VariableAlignmentData(target)) == expected


def test_unprepared_alignment_engine_refreshes_mutated_equations() -> None:
    """Rebuild signatures for ordinary callers that do not supply snapshots.

    :return: None.
    """
    first: Var = Var("x")
    second: Var = Var("x")
    source: List[Expr] = list((first,))
    target: List[Expr] = list((second,))
    engine: VariableAlignmentEngine = VariableAlignmentEngine(source, target)
    assert engine.compute_mapping() == dict(((first.uid, second.uid),))
    target[0] = Const(1.0)
    assert engine.compute_mapping() == dict()


def test_ambiguous_signatures_keep_the_legacy_uid_tie_break() -> None:
    """Retain deterministic matching when equation occurrences are indistinguishable.

    :return: None.
    """
    source_vars: List[Var] = list((Var("same"), Var("same")))
    target_vars: List[Var] = list((Var("same"), Var("same")))
    variable: Var
    source_uids: List[int] = sorted(variable.uid for variable in source_vars)
    target_uids: List[int] = sorted(variable.uid for variable in target_vars)
    expected: Dict[int, int] = dict(zip(source_uids, target_uids))
    assert align_variables(list(source_vars), list(reversed(target_vars))) == expected


def test_duplicate_equations_keep_their_multiplicity() -> None:
    """Prevent multiset bucketing from merging models with different equation counts.

    :return: None.
    """
    first: _Model = _Model()
    second: _Model = _Model()
    second.root.algebraic_eqs.append(second.root.algebraic_eqs[0])
    groups: Dict[int, List[int]]
    variables: Dict[int, List[int]]
    groups, variables = compare_n_blocks_structurally(list((first.root, second.root)))
    assert groups == dict(((first.root.uid, list()), (second.root.uid, list())))
    assert variables == dict()
