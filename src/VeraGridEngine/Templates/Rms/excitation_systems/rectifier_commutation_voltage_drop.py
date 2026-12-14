# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL RectifierCommutationVoltageDrop, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""RectifierCommutationVoltageDrop rectifier commutation loading block."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_rectifier_commutation_voltage_drop_template(
    vf: VarFactory,
    name: str | None = None,
    K_C: float = 0.2,
) -> RmsModelTemplate:
    """Build the RectifierCommutationVoltageDrop algebraic block.

    Computes the delivered generator field voltage ``EFD = V_EX * FEX(I_N)``
    where ``I_N = K_C * XADIFD / V_EX`` is the normalized rectifier load current
    and ``FEX`` is the IEEE piecewise rectifier regulation characteristic.
    Negative or zero ``I_N`` is clamped to zero before evaluating ``sym.f_exc``
    so that ``FEX(I_N <= 0) = 1`` matches ``NonElectrical.Nonlinear.FEX``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param K_C: Rectifier loading factor proportional to commutating reactance.
    :return: Two-input, one-output algebraic rectifier voltage drop template.
    :raises ValueError: Nonfinite or negative rectifier load factor.
    """
    if not math.isfinite(K_C) or K_C < 0.0:
        raise ValueError("RectifierCommutationVoltageDrop K_C must be finite and nonnegative")
    else:
        pass

    label: str = "RectifierCommutationVoltageDrop" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Parameter: rectifier commutation load factor K_C.
    k_c: Var = c.parameter("K_C", K_C)

    # Open input ports: internal exciter voltage V_EX and field current XADIFD.
    # V_EX is seeded at 1.0 pu so the normalized ratio K_C * XADIFD / V_EX is
    # well-defined at standalone initialization.
    v_ex: Var = c.input("V_EX", Const(1.0))
    xadifd: Var = c.input("XADIFD", Const(0.0))

    # Normalized rectifier load current I_N = K_C * XADIFD / V_EX, guarded
    # against an exact zero V_EX via safe_divide.
    i_n: Expr = sym.safe_divide(k_c * xadifd, v_ex, Const(1.0))

    # Clamp I_N at zero so FEX(u <= 0) = 1.0 matches FEX.mo exactly.
    f_ex_val: Expr = sym.f_exc(sym.max(i_n, Const(0.0)))
    efd_expr: Expr = v_ex * f_ex_val

    # Delivered field voltage output EFD.
    efd: Var = c.algebraic("EFD", efd_expr, efd_expr)

    return c.finish((efd,), "Rectifier commutation voltage drop")
