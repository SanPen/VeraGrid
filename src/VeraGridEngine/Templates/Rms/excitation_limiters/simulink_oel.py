# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.Simulink.OEL.OEL, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.Simulink.OEL.OEL overexcitation limiter template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_simulink_oel_template(
    vf: VarFactory,
    name: str | None = None,
    ifd_lim: float = 2.0,
    r: float = 0.5,
    f: float = 0.0,
    l1: float = 0.0,
    init_oel_timer: float | None = None,
) -> RmsModelTemplate:
    """Build the Simulink-style overexcitation limiter (OEL).

    Implements ``Electrical.Controls.Simulink.OEL.OEL``:
    a field-current excess ``p1 = ifd - ifd_lim`` drives a piecewise
    ``SaturationBlockTan`` into a bounded ``LimIntegrator`` timer
    (``[L1, 10000.0]``). A ``Relay`` switches between the negated excess
    ``ifd_lim - ifd`` (when ``Timer > 0``) and ``VolContinput`` (when
    ``Timer <= 0``), and a ``Min`` gate clamps the voltage control input.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ifd_lim: Field current limit threshold in per unit.
    :param r: Exciter slope angle parameter in radians for ``tan(r)``.
    :param f: Exciter offset parameter for ``SaturationBlockTan``.
    :param l1: Lower bound of the OEL timer integrator (must be < 10000.0).
    :param init_oel_timer: Initial output of the timer integrator; defaults to ``l1``.
    :return: Two-input, one-output OEL controller template.
    :raises ValueError: Nonfinite parameters, singular ``tan(r)``, or invalid timer bounds.
    """
    # Resolve the default initial timer output to L1 as in the Modelica model.
    resolved_init_timer: float = l1 if init_oel_timer is None else init_oel_timer
    timer_max_value: float = 10000.0

    # Validate all numeric parameters before constructing symbolic nodes.
    numeric_values: tuple[float, ...] = (ifd_lim, r, f, l1, resolved_init_timer)
    if not all(math.isfinite(value) for value in numeric_values):
        raise ValueError('Simulink OEL parameters must be finite')
    elif abs(math.cos(r)) <= 1e-12:
        raise ValueError('Simulink OEL parameter r must not be an odd multiple of pi/2')
    elif l1 >= timer_max_value:
        raise ValueError('Simulink OEL parameter L1 must be strictly less than 10000.0')
    elif resolved_init_timer < l1 or resolved_init_timer > timer_max_value:
        raise ValueError('Simulink OEL init_oel_timer must lie within [L1, 10000.0]')
    else:
        pass

    instance_name: str = 'SimulinkOEL' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching the OEL interface.
    ifd_lim_param: Var = c.parameter('ifd_lim', ifd_lim)
    r_param: Var = c.parameter('r', r)
    f_param: Var = c.parameter('f', f)
    l1_param: Var = c.parameter('L1', l1)
    init_timer_param: Var = c.parameter('init_OEL_Timer', resolved_init_timer)
    timer_upper: Const = Const(timer_max_value)

    # Expose open input ports; default ifd is below the -0.1 deadband so the
    # timer discharges against its lower limit L1 with zero equilibrium derivative.
    ifd: Var = c.input('ifd', ifd_lim_param - Const(0.1))
    vol_cont_input: Var = c.input('VolContinput', Const(1.0))

    # Compute field-current excess over the limit: p1 = ifd - ifd_lim.
    excess_expr: Expr = ifd - ifd_lim_param
    p1: Var = c.algebraic('FieldCurrentExcess', excess_expr, excess_expr)

    # Piecewise SaturationBlockTan:
    #   n1 = -1               if p1 <= -0.1
    #   n1 = 0                if -0.1 < p1 < 0
    #   n1 = tan(r)*p1 + f    if p1 >= 0
    # Using heaviside(x) = 1 for x > 0 else 0:
    #   1 - heaviside(p1 + 0.1) = 1 iff p1 <= -0.1
    #   1 - heaviside(-p1)      = 1 iff p1 >= 0
    below_deadband: Expr = Const(1.0) - sym.heaviside(p1 + Const(0.1))
    above_zero: Expr = Const(1.0) - sym.heaviside(-p1)
    n1_expr: Expr = -below_deadband + (sym.tan(r_param) * p1 + f_param) * above_zero
    n1: Var = c.algebraic('SaturationBlockTanOut', n1_expr, n1_expr)

    # Non-windup limited integrator Timer with gain k=1 and bounds [L1, 10000.0].
    timer_y: Var = vf.add_var(f'Timer_{instance_name}')
    c.differential(
        state=timer_y,
        derivative=n1,
        initial=init_timer_param,
        lower=l1_param,
        upper=timer_upper,
    )

    # Negated excess path imGain(k=-1): im_gain_y = ifd_lim - ifd.
    im_gain_expr: Expr = -p1
    im_gain_y: Var = c.algebraic('InvertedExcess', im_gain_expr, im_gain_expr)

    # Relay: y = im_gain_y if Timer > 0 else VolContinput.
    timer_active: Expr = sym.heaviside(timer_y)
    relay_expr: Expr = timer_active * im_gain_y + (Const(1.0) - timer_active) * vol_cont_input
    relay_y: Var = c.algebraic('RelayOut', relay_expr, relay_expr)

    # Min gate: OEL_output = min(relay.y, VolContinput).
    oel_out_expr: Expr = sym.min(relay_y, vol_cont_input)
    oel_output: Var = c.algebraic('OEL_output', oel_out_expr, oel_out_expr)

    return c.finish(
        (oel_output,),
        'OpenIPSL Simulink-style Over Excitation Limiter (OEL)',
    )
