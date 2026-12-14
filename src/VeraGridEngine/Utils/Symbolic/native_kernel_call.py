# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Call compiled Numba kernels by address from a fixed, disk-cached coordinator.

Why this exists:
A coordinator that calls each category kernel by name has every kernel compiled
into it, so any new grid composition compiles the coordinator and a copy of every
kernel again. Calling the kernels through their native addresses instead keeps a
single coordinator binary forever: each kernel is compiled once by itself (and
loaded from Numba's disk cache afterwards), and only its address changes.

The call uses Numba's own calling convention, so kernels keep their ordinary
NumPy array arguments and their exceptions propagate to Python exactly as with a
direct call. The price is that the kernel's argument types must match the types
the coordinator passes; ``require_kernel_argument_types`` checks this before the
coordinator runs, because a mismatch would otherwise read memory wrongly.
"""

from typing import Any, Tuple

import numba as nb
from llvmlite import ir
from numba.core import cgutils, types
from numba.core.base import BaseContext
from numba.core.callconv import excinfo_t
from numba.core.registry import CPUDispatcher
from numba.core.typing.templates import Signature
from numba.extending import intrinsic


def get_native_kernel_address(kernel: CPUDispatcher) -> int:
    """Return the native entry address of a kernel compiled for exactly one signature.

    The address is valid while ``kernel`` is alive in this process; it must be read
    again in every process and never stored on disk.

    :param kernel: Numba dispatcher compiled with one explicit signature.
    :return: Address of the compiled function in Numba's calling convention.
    """
    if len(kernel.signatures) == 1:
        overload: Any = kernel.overloads[kernel.signatures[0]]
        address: int = int(overload.library.get_pointer_to_function(overload.fndesc.llvm_func_name))
        return address
    else:
        raise ValueError("A kernel called by address must be compiled for exactly one signature")


def require_kernel_argument_types(kernel: CPUDispatcher, arguments: Tuple[Any, ...]) -> None:
    """Check that the values a coordinator will pass match the kernel's compiled signature.

    :param kernel: Numba dispatcher compiled with one explicit signature.
    :param arguments: Values in the exact order the coordinator passes them.
    :return: None.
    """
    expected: Tuple[types.Type, ...] = tuple(kernel.nopython_signatures[0].args)
    actual: Tuple[types.Type, ...] = tuple(nb.typeof(value) for value in arguments)
    if actual == expected:
        pass
    else:
        raise TypeError(f"Kernel {kernel.py_func.__name__} expects {expected}, but the coordinator passes {actual}")


def _emit_native_kernel_call(context: BaseContext, builder: ir.IRBuilder,
                             signature: Signature, args: Tuple[ir.Value, ...]) -> ir.Value:
    """Generate the call to a kernel address with Numba's calling convention.

    :param context: Numba target context of the calling coordinator.
    :param builder: LLVM builder positioned at the call.
    :param signature: ``void(address, arguments_tuple)``.
    :param args: LLVM values of the address and of the argument tuple.
    :return: The dummy value of a ``void`` call.
    """
    argument_types: Tuple[types.Type, ...] = tuple(signature.args[1].types)
    call_conv: Any = context.call_conv
    # Build the kernel's LLVM function type from the argument types and cast the address to it.
    function_type: ir.FunctionType = call_conv.get_function_type(types.void, argument_types)
    callee: ir.Value = builder.inttoptr(args[0], function_type.as_pointer())
    # Numba-compiled functions write a return value and exception information through two leading pointers.
    return_type: ir.Type = call_conv.get_return_type(types.void).pointee
    return_slot: ir.Value = cgutils.alloca_once(builder, return_type)
    builder.store(cgutils.get_null_value(return_type), return_slot)
    exception_slot: ir.Value = cgutils.alloca_once(builder, ir.PointerType(excinfo_t))
    # Unpack the tuple and flatten each argument (arrays become their structure fields).
    values: list[ir.Value] = list()
    index: int
    for index in range(len(argument_types)):
        values.append(builder.extract_value(args[1], index))
    packed: list[ir.Value] = list(call_conv._get_arg_packer(argument_types).as_arguments(builder, values))
    code: ir.Value = builder.call(callee, [return_slot, exception_slot] + packed)
    # Re-raise a kernel exception in the coordinator, exactly as a direct call would.
    status: Any = call_conv._get_return_status(builder, code, builder.load(exception_slot))
    with cgutils.if_unlikely(builder, status.is_error):
        call_conv.return_status_propagate(builder, status)
    return context.get_dummy_value()


@intrinsic
def call_native_kernel(typingctx: Any, address: types.Type, arguments: types.Type) -> Tuple[Signature, Any] | None:
    """Call the void kernel at ``address`` with the values of the tuple ``arguments``.

    Use only from Numba-compiled code, and only after ``require_kernel_argument_types``
    has accepted the same argument types for the kernel behind ``address``.

    :param typingctx: Numba typing context.
    :param address: Integer type of the kernel address.
    :param arguments: Tuple type of the kernel arguments.
    :return: Signature and code generator, or None for unsupported argument types.
    """
    if isinstance(address, types.Integer) and isinstance(arguments, types.BaseTuple):
        signature: Signature = types.void(address, arguments)
        return signature, _emit_native_kernel_call
    else:
        return None
