# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""Generate native colored AD sweeps over equivalent RMS model instances."""

import ast
import hashlib
import inspect
from types import FunctionType
import numba as nb
import numpy as np
from numba.core.registry import CPUDispatcher
from numba.core.typing.templates import Signature

from VeraGridEngine.Utils.Symbolic.jit_compiler import compile_to_file
from VeraGridEngine.Utils.Symbolic.jit_compiler_rms_numba_comp import RmsEagerEquationCompiler
from VeraGridEngine.Utils.Symbolic.native_kernel_call import call_native_kernel
from VeraGridEngine.Utils.Symbolic.sparse_ad_jacobian import greedy_color_columns
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Func, Func2, UnOp, Var


_CATEGORY_BODY_CACHE: dict[tuple[str, int], list[str]] = dict()
_CATEGORY_RESIDUAL_KERNEL_CACHE: dict[str, CPUDispatcher] = dict()
_CATEGORY_AD_KERNEL_CACHE: dict[str, CPUDispatcher] = dict()


class CategoryAdArrayBindings(ast.NodeTransformer):
    """Convert scalar residual/AD input slots to per-instance matrix slots."""

    __slots__ = ("_runtime_count",)

    def __init__(self, runtime_count: int) -> None:
        """Record the boundary between variable and constant parameters.

        :param runtime_count: Number of variable parameter rows.
        :return: None.
        """
        self._runtime_count: int = runtime_count

    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
        """Rewrite only the known scalar kernel inputs, preserving the expression tree.

        :param node: Original scalar array access.
        :return: Equivalent access for the current color and instance.
        """
        if isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Constant):
            name: str = node.value.id
            index: int = int(node.slice.value)
            source: str | None = None
            if name == "states":
                source = f"values[{index}, instance]"
            elif name == "d_history":
                source = f"derivatives[{index}, instance]"
            elif name == "params":
                if index < self._runtime_count:
                    source = f"runtime[{index}, instance]"
                else:
                    source = f"constants[{index - self._runtime_count}, instance]"
            elif name == "seeds":
                source = f"seed_matrix[color, {index}]"
            else:
                pass
            if source is not None:
                return ast.copy_location(ast.parse(source, mode="eval").body, node)
            else:
                pass
        else:
            pass
        return self.generic_visit(node)


def build_category_instance_body(python_function: FunctionType, runtime_count: int) -> list[str]:
    """Reuse scalar code generation while retaining its exact expression parentheses.

    :param python_function: Generated scalar residual or directional derivative.
    :param runtime_count: Boundary between variable and constant parameter slots.
    :return: Statements accessing the current instance's input column.
    """
    cache_key: tuple[str, int] = (python_function.__name__, runtime_count)
    cached_body: list[str] | None = _CATEGORY_BODY_CACHE.get(cache_key, None)
    if cached_body is not None:
        return cached_body
    else:
        pass
    definition: ast.stmt = ast.parse(inspect.getsource(python_function)).body[0]
    if isinstance(definition, ast.FunctionDef):
        pass
    else:
        raise ValueError("The generated RMS kernel must be a function definition")
    transformer: CategoryAdArrayBindings = CategoryAdArrayBindings(runtime_count)
    body: list[str] = list()
    statement: ast.stmt
    # Transform array bindings rather than rewriting mathematical expressions as text.
    for statement in definition.body:
        transformed: ast.AST = transformer.visit(statement)
        body.append(ast.unparse(ast.fix_missing_locations(transformed)))
    _CATEGORY_BODY_CACHE[cache_key] = body
    return body


def compile_category_residual(compiler: RmsEagerEquationCompiler,
                              equations: list[Expr], runtime_count: int) -> CPUDispatcher:
    """Compile value evaluation and signed row accumulation for every instance.

    :param compiler: Representative's established scalar slot bindings.
    :param equations: Differential, device and mapped-terminal expressions.
    :param runtime_count: Number of variable parameter rows.
    :return: Native dispatcher with a fixed in-place signature.
    """
    python_residual: FunctionType
    scalar_signature: Signature
    python_residual, scalar_signature = compiler.compile(equations, use_cse=True)
    body: list[str] = build_category_instance_body(python_residual, runtime_count)
    arguments: str = (
        "values, derivatives, runtime, constants, h, pointers, source_rows, "
        "positions, weights, data_out, output"
    )
    lines: list[str] = list((
        f"def category_residual({arguments}):",
        "    instance: int",
        "    entry: int",
        "    for instance in range(values.shape[1]):",
    ))
    source: str
    for source in body:
        lines.extend("        " + line for line in source.splitlines())
    lines.extend((
        "        for entry in range(pointers[instance], pointers[instance + 1]):",
        "            output[positions[entry]] += weights[entry] * data_out[source_rows[entry]]",
    ))
    source = "\n".join(lines)
    digest: str = hashlib.sha256(source.encode()).hexdigest()[:16]
    cached_kernel: CPUDispatcher | None = _CATEGORY_RESIDUAL_KERNEL_CACHE.get(digest, None)
    if cached_kernel is not None:
        return cached_kernel
    else:
        pass
    name: str = f"rms_category_rhs_{digest}"
    source = source.replace("def category_residual(", f"def {name}(", 1)
    python_kernel: FunctionType = compile_to_file(source, name)
    vector: nb.types.Array = nb.float64[::1]
    matrix: nb.types.Array = nb.float64[:, ::1]
    integers: nb.types.Array = nb.int64[::1]
    signature: Signature = nb.void(matrix, matrix, matrix, matrix, nb.float64,
                              integers, integers, integers, vector, vector, vector)
    # NumPy error semantics allow the existing solver guards to reject invalid candidates.
    native_kernel: CPUDispatcher = nb.njit(signature, cache=True, fastmath=False, error_model="numpy")(python_kernel)
    _CATEGORY_RESIDUAL_KERNEL_CACHE[digest] = native_kernel
    return native_kernel


class RmsCategoryAdCompiler:
    """Compile a representative's residual and colored AD instance loops."""

    __slots__ = ("rows", "columns", "colors", "seeds", "equation_count", "kernel", "residual_kernel")

    def __init__(self, equations: list[Expr], variables: list[Var],
                 derivatives: list[Var], runtime: list[Var], constants: list[Var]) -> None:
        """Prepare one kernel reused by all members of a structural category.

        :param equations: State, device algebraic and mapped terminal equations.
        :param variables: Local inputs in gather-matrix row order.
        :param derivatives: Local derivative slots.
        :param runtime: Local variable parameter slots.
        :param constants: Local constant parameter slots.
        :return: None.
        """
        variable_positions: dict[int, int] = dict()
        column_rows: list[list[int]] = list(list() for _ in variables)
        index: int
        variable: Var
        for index, variable in enumerate(variables):
            variable_positions[variable.uid] = index
        row: int
        equation: Expr
        # A local pattern includes external inputs and complete derivative base chains.
        for row, equation in enumerate(equations):
            pending: list[Expr] = list((equation,))
            seen: set[int] = set()
            columns: set[int] = set()
            while pending:
                expression: Expr = pending.pop()
                if id(expression) not in seen:
                    seen.add(id(expression))
                    if isinstance(expression, Var):
                        base: Var | None = expression
                        while base is not None:
                            column: int | None = variable_positions.get(base.uid, None)
                            if column is not None:
                                columns.add(column)
                            else:
                                pass
                            base = base.base_var
                    elif isinstance(expression, BinOp):
                        pending.append(expression.left)
                        pending.append(expression.right)
                    elif isinstance(expression, UnOp):
                        pending.append(expression.operand)
                    elif isinstance(expression, Func):
                        pending.append(expression.arg)
                    elif isinstance(expression, Func2):
                        pending.append(expression.arg1)
                        pending.append(expression.arg2)
                    else:
                        pass
                else:
                    pass
            for index in sorted(columns):
                column_rows[index].append(row)

        color_count: int
        self.colors, color_count = greedy_color_columns(column_rows, len(equations))
        nnz: int = sum(len(entries) for entries in column_rows)
        self.rows: np.ndarray = np.empty(nnz, dtype=np.int64)
        self.columns: np.ndarray = np.empty(nnz, dtype=np.int64)
        position: int = 0
        for index, entries in enumerate(column_rows):
            for row in entries:
                self.rows[position] = row
                self.columns[position] = index
                position += 1
        self.seeds: np.ndarray = np.zeros((color_count, len(variables)), dtype=np.float64)
        for index in range(len(variables)):
            self.seeds[self.colors[index], index] = 1.0
        self.equation_count: int = len(equations)

        parameters: list[Var] = list(runtime)
        parameters.extend(constants)
        compiler: RmsEagerEquationCompiler = RmsEagerEquationCompiler(variables, parameters, derivatives)
        python_ad: FunctionType
        scalar_signature: Signature
        python_ad, scalar_signature = compiler.compile_ad_kernel(equations)
        body: list[str] = build_category_instance_body(python_ad, len(runtime))

        # One native call covers every local color and every equivalent instance.
        arguments: str = (
            "values, derivatives, runtime, constants, h, seed_matrix, pointers, "
            "source_rows, block_ids, positions, weights, data_out, j11, j12, j21, j22"
        )
        lines: list[str] = list((
            f"def category_kernel({arguments}):",
            "    for color in range(seed_matrix.shape[0]):",
            "        for instance in range(values.shape[1]):",
        ))
        for source in body:
            lines.extend("            " + line for line in source.splitlines())
        lines.extend((
            "            for entry in range(pointers[color, instance], pointers[color, instance + 1]):",
            "                value = weights[entry] * data_out[source_rows[entry]]",
            "                position = positions[entry]",
            "                block = block_ids[entry]",
            "                if block == 0:",
            "                    j11[position] += value",
            "                elif block == 1:",
            "                    j12[position] += value",
            "                elif block == 2:",
            "                    j21[position] += value",
            "                else:",
            "                    j22[position] += value",
        ))
        source: str = "\n".join(lines)
        digest: str = hashlib.sha256(source.encode()).hexdigest()[:16]
        cached_ad_kernel: CPUDispatcher | None = _CATEGORY_AD_KERNEL_CACHE.get(digest, None)
        if cached_ad_kernel is not None:
            self.kernel: CPUDispatcher = cached_ad_kernel
        else:
            name: str = f"rms_category_ad_{digest}"
            source = source.replace("def category_kernel(", f"def {name}(", 1)
            python_kernel: FunctionType = compile_to_file(source, name)
            vector: nb.types.Array = nb.float64[::1]
            matrix: nb.types.Array = nb.float64[:, ::1]
            integers: nb.types.Array = nb.int64[::1]
            signature: Signature = nb.void(
                matrix, matrix, matrix, matrix, nb.float64, matrix, nb.int64[:, ::1],
                integers, nb.int8[::1], integers, vector, vector, vector, vector, vector, vector,
            )
            self.kernel = nb.njit(signature, cache=True, fastmath=False, error_model="numpy")(python_kernel)
            _CATEGORY_AD_KERNEL_CACHE[digest] = self.kernel
        self.residual_kernel: CPUDispatcher = compile_category_residual(compiler, equations, len(runtime))


@nb.njit(cache=True, fastmath=False, error_model="numpy")
def category_residual_coordinator(addresses: np.ndarray, values: np.ndarray, derivatives: np.ndarray,
                                  previous: np.ndarray, h: float, categories: tuple, runtime_global: np.ndarray,
                                  raw: np.ndarray, output: np.ndarray, fixed_rows: np.ndarray,
                                  fixed_columns: np.ndarray, fixed_weights: np.ndarray, constant_rhs: np.ndarray,
                                  state_count: int, refresh_runtime: bool, gather_values: bool,
                                  evaluate_values: bool, implicit: bool) -> None:
    """Gather persistent category inputs and evaluate the requested equations.

    One binary serves every grid: each category kernel is called through its
    address (``call_native_kernel``) instead of being compiled into this function,
    so a new set of categories compiles only its new kernels, never the coordinator.

    :param addresses: Native address of each category residual kernel, in category order.
    :param values: Candidate global variables.
    :param derivatives: Candidate global derivatives.
    :param previous: Previous accepted variables (implicit residual only).
    :param h: Effective step size.
    :param categories: One record of input buffers and gather maps per category.
    :param runtime_global: Current global runtime parameters.
    :param raw: Raw equation accumulator.
    :param output: Backward Euler residual output.
    :param fixed_rows: Rows of direct nodal terms.
    :param fixed_columns: Columns of direct nodal terms.
    :param fixed_weights: Weights of direct nodal terms.
    :param constant_rhs: Constant equation offsets.
    :param state_count: Number of differential states.
    :param refresh_runtime: Whether to gather runtime parameters again.
    :param gather_values: Whether to gather variables and derivatives.
    :param evaluate_values: Whether to evaluate the equations.
    :param implicit: Whether to form the Backward Euler residual.
    :return: None.
    """
    # The kernels are compiled for a float64 step; never pass them an integer.
    step: float = float(h)
    if evaluate_values:
        raw[:] = constant_rhs
    else:
        pass
    # Records share one type, so the tuple can be indexed with the loop counter.
    for index in range(addresses.size):
        data = categories[index]
        if gather_values:
            for row in range(data[4].shape[0]):
                for instance in range(data[4].shape[1]):
                    data[0][row, instance] = values[data[4][row, instance]]
            for row in range(data[5].shape[0]):
                for instance in range(data[5].shape[1]):
                    data[1][row, instance] = derivatives[data[5][row, instance]]
        else:
            pass
        if refresh_runtime:
            for row in range(data[6].shape[0]):
                for instance in range(data[6].shape[1]):
                    data[2][row, instance] = runtime_global[data[6][row, instance]]
        else:
            pass
        if evaluate_values:
            call_native_kernel(addresses[index], (data[0], data[1], data[2], data[3], step,
                                                  data[7], data[8], data[9], data[10], data[11], raw))
        else:
            pass
    if evaluate_values:
        for entry in range(fixed_rows.size):
            raw[fixed_rows[entry]] += fixed_weights[entry] * values[fixed_columns[entry]]
        if implicit:
            for row in range(state_count):
                output[row] = values[row] - previous[row] - h * raw[row]
            for row in range(state_count, raw.size):
                output[row] = raw[row]
        else:
            pass
    else:
        pass


@nb.njit(cache=True, fastmath=False, error_model="numpy")
def category_jacobian_coordinator(addresses: np.ndarray, categories: tuple, blocks: tuple,
                                  fixed_blocks: np.ndarray, fixed_positions: np.ndarray,
                                  fixed_weights: np.ndarray, h: float, assemble: bool, positions: np.ndarray,
                                  offsets: np.ndarray, diagonal: np.ndarray, output: np.ndarray) -> None:
    """Evaluate all category AD sweeps and optionally assemble the Newton CSC matrix.

    Like ``category_residual_coordinator``, the category kernels are called by
    address, so this binary is compiled once and reused for every grid.

    :param addresses: Native address of each category AD kernel, in category order.
    :param categories: One record of inputs, seeds and scatter maps per category.
    :param blocks: J11, J12, J21 and J22 value arrays.
    :param fixed_blocks: Block of each direct nodal derivative.
    :param fixed_positions: Position of each direct nodal derivative in its block.
    :param fixed_weights: Value of each direct nodal derivative.
    :param h: Effective integration step.
    :param assemble: Whether to fill the Newton matrix.
    :param positions: Newton CSC position of every block entry.
    :param offsets: Start of each block in ``positions``.
    :param diagonal: Newton CSC positions of the identity diagonal.
    :param output: Newton CSC values.
    :return: None.
    """
    # The kernels are compiled for a float64 step; never pass them an integer.
    step: float = float(h)
    # Clear persistent derivative arrays before accumulating.
    blocks[0][:] = 0.0
    blocks[1][:] = 0.0
    blocks[2][:] = 0.0
    blocks[3][:] = 0.0
    # Add direct nodal derivative terms (e.g. fixed-voltage / capacitive DC).
    for entry in range(fixed_weights.size):
        blocks[fixed_blocks[entry]][fixed_positions[entry]] += fixed_weights[entry]
    # Evaluate each category through its kernel address.
    for index in range(addresses.size):
        data = categories[index]
        call_native_kernel(addresses[index], (data[0], data[1], data[2], data[3], step, data[4], data[5],
                                              data[6], data[7], data[8], data[9], data[10],
                                              blocks[0], blocks[1], blocks[2], blocks[3]))
    # Assemble global Backward Euler Newton CSC storage when requested.
    if assemble:
        output[:] = 0.0
        for entry in range(blocks[0].size):
            output[positions[offsets[0] + entry]] = -h * blocks[0][entry]
        for entry in range(blocks[1].size):
            output[positions[offsets[1] + entry]] = -h * blocks[1][entry]
        for entry in range(blocks[2].size):
            output[positions[offsets[2] + entry]] = blocks[2][entry]
        for entry in range(blocks[3].size):
            output[positions[offsets[3] + entry]] = blocks[3][entry]
        for entry in range(diagonal.size):
            output[diagonal[entry]] += 1.0
    else:
        pass
