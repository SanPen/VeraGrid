"""Check RMS residual and Jacobian evaluation of shared expression graphs."""
from pathlib import Path
from typing import Callable

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.blocks_cache import BlockStringCache
from VeraGridEngine.Utils.Symbolic.jit_compiler import RMSCompiler
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


@pytest.mark.parametrize("use_cache", (False, True))
def test_shared_rms_residual_and_jacobian_with_persistent_cache(tmp_path: Path, use_cache: bool) -> None:
    """Check residual values and finite-difference Jacobians across cache reloads.

    :param tmp_path: Isolated persistent source-cache directory.
    :param use_cache: Exercise direct generation or persistent source reloads.
    :return: None.
    """
    factory: VarFactory = VarFactory()
    x: Var = factory.add_var('x')
    shared: Expr = x
    level: int
    for level in range(18):
        shared = (shared * shared + x) * 0.5
    equations: list[Expr] = list((shared + x, shared - x))
    empty: np.ndarray = np.zeros(0, dtype=float)
    values: np.ndarray = np.array([0.2])
    cache_path: Path = tmp_path / 'source.sqlite'
    iteration: int
    cache: BlockStringCache
    for iteration in range(2):
        with BlockStringCache(cache_path) as cache:
            compiler: RMSCompiler = RMSCompiler(
                variables=list((x,)), diff_vars=list(), v_params=list(), c_params=list(),
                compiler_names_dict=dict(((x.uid, 'vars[0]'),)),
                block_string_cache=cache if use_cache else None)
            residual: Callable[[np.ndarray, np.ndarray, np.ndarray, np.ndarray], np.ndarray] = compiler.compile_rhs(equations, 'shared_rhs', list(('first', 'second')))
            jacobian: Callable[[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float], csc_matrix] = compiler.compile_sparse_jacobian(
                equations, list((x,)), 'shared_jacobian', independent_partials=True,
                source_ids=list(('first', 'second')))
            # An independent scalar recurrence defines the expected residual.
            expected: float = float(values[0])
            for level in range(18):
                expected = (expected * expected + float(values[0])) * 0.5
            np.testing.assert_allclose(residual(values, empty, empty, empty),
                                       np.array([expected + values[0], expected - values[0]]))
            # Check the complete generated sparse Jacobian, not its source layout.
            step: float = 1e-6
            plus: np.ndarray = values + step
            minus: np.ndarray = values - step
            numerical: np.ndarray = (residual(plus, empty, empty, empty)
                                     - residual(minus, empty, empty, empty)) / (2 * step)
            actual: csc_matrix = jacobian(values, empty, empty, empty, 0.01)
            np.testing.assert_allclose(actual.toarray()[:, 0], numerical, rtol=1e-7, atol=1e-9)
            values[0] = 0.3


def test_persistent_expression_cache_preserves_variable_binding_order(tmp_path: Path) -> None:
    """Keep physical input roles when a cached equation uses the same array slots.

    :param tmp_path: Isolated persistent source-cache directory.
    :return: None.
    """
    factory: VarFactory = VarFactory()
    from_voltage: Var = factory.add_var('from_voltage')
    to_voltage: Var = factory.add_var('to_voltage')
    equation: Expr = from_voltage - to_voltage
    values: np.ndarray = np.array([2.0, 5.0])
    empty: np.ndarray = np.zeros(0, dtype=float)
    cache_path: Path = tmp_path / 'binding.sqlite'
    source_id: list[str] = list(('same-physical-equation',))
    first_bindings: dict[int, str] = dict(((from_voltage.uid, 'vrs[0]'), (to_voltage.uid, 'vrs[1]')))
    reversed_bindings: dict[int, str] = dict(((from_voltage.uid, 'vrs[1]'), (to_voltage.uid, 'vrs[0]')))
    bindings: dict[int, str]
    expected: float
    for bindings, expected in ((first_bindings, -3.0), (reversed_bindings, 3.0)):
        # Reopen the same cache to exercise a persisted expression source hit.
        with BlockStringCache(cache_path) as cache:
            compiler: RMSCompiler = RMSCompiler(
                variables=list((from_voltage, to_voltage)), diff_vars=list(),
                v_params=list(), c_params=list(), compiler_names_dict=bindings,
                block_string_cache=cache)
            residual: Callable[[np.ndarray, np.ndarray, np.ndarray, np.ndarray], np.ndarray] = (
                compiler.compile_rhs(list((equation,)), 'binding_rhs', source_id))
            np.testing.assert_allclose(residual(values, empty, empty, empty),
                                       np.array([expected]))
