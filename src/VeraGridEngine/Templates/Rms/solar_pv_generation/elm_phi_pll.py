# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Algebraic unit-phasor measurement from the ElmPhi block."""
from __future__ import annotations

import math
from enum import Enum

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class ElmPhiPllMode(Enum):
    """Retain the upstream selector, which does not change its equations."""

    DISABLED = 0
    ENABLED = 1


def build_elm_phi_pll_template(vf: VarFactory, name: str | None = None,
                               angle_0rad: float = 0., omega_0: float = 1., v_0: float = 1.,
                               pll_mode: ElmPhiPllMode = ElmPhiPllMode.DISABLED) -> RmsModelTemplate:
    """Compute the sine and cosine of a measured voltage phasor.

    The source exposes a PLL selector but implements the same algebraic
    equations for both settings. A zero voltage has no phase; this component
    returns zeros instead of evaluating a division by zero.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param angle_0rad: Initial voltage phase in radians.
    :param omega_0: Initial frequency retained from the source parameter list.
    :param v_0: Initial voltage magnitude.
    :param pll_mode: Source selector, retained even though no PLL is implemented.
    :return: Two-input, two-output algebraic phasor measurement.
    :raises ValueError: Invalid initial values or selector.
    """
    if not all(math.isfinite(value) for value in (angle_0rad, omega_0, v_0)) or v_0 <= 0.:
        raise ValueError('ElmPhi needs finite values and positive initial voltage')
    elif not isinstance(pll_mode, ElmPhiPllMode):
        raise ValueError('ElmPhi mode must be an ElmPhiPllMode')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'ElmPhi' if name is None else name)
    vr: Var = control.input('VoltageRealPu', Const(v_0 * math.cos(angle_0rad)))
    vi: Var = control.input('VoltageImagPu', Const(v_0 * math.sin(angle_0rad)))
    control.parameter('InitialAngle', angle_0rad)
    control.parameter('InitialFrequency', omega_0)
    control.parameter('InitialVoltage', v_0)
    magnitude: Expr = sym.sqrt(vr * vr + vi * vi)
    # The fallback denominator matters only at zero, where phase is undefined.
    sine_expr: Expr = sym.safe_divide(vi, magnitude, Const(1.))
    cosine_expr: Expr = sym.safe_divide(vr, magnitude, Const(1.))
    sine: Var = control.algebraic('SinPhi', sine_expr, sine_expr)
    cosine: Var = control.algebraic('CosPhi', cosine_expr, cosine_expr)
    return control.finish((sine, cosine), 'OpenIPSL ElmPhi unit-phasor measurement')
