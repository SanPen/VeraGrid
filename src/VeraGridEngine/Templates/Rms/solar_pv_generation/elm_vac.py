# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Controllable ideal AC voltage phasor source."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_elm_vac_template(vf: VarFactory, name: str | None = None,
                           fn: float = 50., v_0: float = 1., angle_0: float = 0.) -> RmsModelTemplate:
    """Build the ideal voltage source as a signal-level component.

    Current inputs use the source's passive pin convention; power outputs use
    generator-injection signs. The output phasor must be connected as an
    ideal voltage constraint by its electrical host.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param fn: Nominal system frequency in hertz.
    :param v_0: Initial commanded voltage magnitude in per unit.
    :param angle_0: Initial voltage phase in radians.
    :return: Frequency-controlled ideal voltage and power signals.
    :raises ValueError: Invalid initial values.
    """
    if not all(math.isfinite(value) for value in (fn, v_0, angle_0)) or fn <= 0. or v_0 < 0.:
        raise ValueError('ElmVac requires positive frequency and nonnegative initial voltage')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'ElmVac' if name is None else name)
    frequency: Var = control.input('FrequencyInput', Const(fn / 50.))
    voltage: Var = control.input('VoltageMagnitudePu', Const(v_0))
    current_real: Var = control.input('PinCurrentRealPu', Const(0.))
    current_imag: Var = control.input('PinCurrentImagPu', Const(0.))
    nominal_frequency: Var = control.parameter('fn', fn)
    phase: Var = vf.add_var('VoltageAngle_' + control.name)
    # Retain the source's 50 Hz normalization, including for non-50 Hz bases.
    control.differential(phase, Const(2. * math.pi) * nominal_frequency *
                         (frequency - nominal_frequency / Const(50.)), Const(angle_0))
    vr_expr: Expr = voltage * sym.cos(phase)
    vi_expr: Expr = voltage * sym.sin(phase)
    p_expr: Expr = -(vr_expr * current_real + vi_expr * current_imag)
    q_expr: Expr = -(vi_expr * current_real - vr_expr * current_imag)
    vr: Var = control.algebraic('VoltageRealPu', vr_expr, vr_expr)
    vi: Var = control.algebraic('VoltageImagPu', vi_expr, vi_expr)
    active: Var = control.algebraic('ActivePowerPu', p_expr, p_expr)
    reactive: Var = control.algebraic('ReactivePowerPu', q_expr, q_expr)
    return control.finish((vr, vi, active, reactive), 'OpenIPSL ElmVac ideal voltage source component')
