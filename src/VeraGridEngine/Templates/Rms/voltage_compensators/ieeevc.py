# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL IEEEVC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Voltage regulator current compensating model (IEEEVC)."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_ieeevc_template(
    vf: VarFactory,
    name: str | None = None,
    rc: float = 0.0,
    xc: float = 0.0,
) -> RmsModelTemplate:
    """Build the IEEEVC voltage regulator current compensator.

    Computes the compensated terminal voltage magnitude
    ``VCT = |V_T + (RC + j*XC) * I_T|`` from rectangular terminal voltage and
    current phasor inputs without introducing dynamic states.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``IEEEVC``.
    :param rc: Resistive compensation coefficient in per unit.
    :param xc: Reactive compensation coefficient in per unit.
    :return: Stateless four-input, one-output voltage compensator template.
    :raises ValueError: If ``rc`` or ``xc`` is not finite.
    """
    # Create the controller realization container with a unique instance label.
    instance_name: str = 'IEEEVC' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare compensation impedance parameters (validated finite by ControlRealization).
    rc_var: Var = c.parameter('RC', rc)
    xc_var: Var = c.parameter('XC', xc)

    # Expose terminal voltage (vr, vi) and current (ir, ii) rectangular phasor inputs.
    vr: Var = c.input('vr', Const(1.0))
    vi: Var = c.input('vi', Const(0.0))
    ir: Var = c.input('ir', Const(0.0))
    ii: Var = c.input('ii', Const(0.0))

    # Expand V_C = (vr + j*vi) + (RC + j*XC)*(ir + j*ii) into real and imaginary parts
    # so the magnitude equation uses only real symbolic arithmetic.
    vc_real_expr: Expr = vr + rc_var * ir - xc_var * ii
    vc_imag_expr: Expr = vi + rc_var * ii + xc_var * ir
    vct_expr: Expr = sym.sqrt(vc_real_expr * vc_real_expr + vc_imag_expr * vc_imag_expr)

    # Register VCT as an algebraic output initialized at the operating-point expression.
    vct: Var = c.algebraic('VCT', vct_expr, vct_expr)
    return c.finish((vct,), 'OpenIPSL IEEEVC voltage regulator current compensator')
