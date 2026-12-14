# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL QVdrp, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Reactive power-voltage droop controller for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_regfma1_q_vdrp_template(
    vf: VarFactory,
    name: str | None = None,
    k: float = 0.05,
) -> RmsModelTemplate:
    """Build the REGFMA1 QVdrp algebraic reactive power-voltage droop block.

    Computes ``Vout_qv_droop = Vref + k * (Qref - Qfilt) + Qlim``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param k: Q-v droop gain in pu.
    :return: Algebraic Q-v droop controller template.
    :raises ValueError: Nonfinite droop gain.
    """
    if not math.isfinite(k):
        raise ValueError('QVdrp gain k must be finite')
    else:
        pass

    instance_name: str = 'QVdrp' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare Q-v droop gain parameter.
    k_var: Var = c.parameter('k', k)

    # Expose reactive power reference, filtered reactive power, voltage reference, and Q limiter input.
    q_ref: Var = c.input('Qref', Const(0.0))
    q_filt: Var = c.input('Qfilt', Const(0.0))
    v_ref: Var = c.input('Vref', Const(1.0))
    q_lim: Var = c.input('Qlim', Const(0.0))

    # Compute Vout_qv_droop = Vref + k * (Qref - Qfilt) + Qlim.
    v_out_expr: Expr = v_ref + k_var * (q_ref - q_filt) + q_lim
    v_out: Var = c.algebraic('Vout_qv_droop', v_out_expr, v_out_expr)

    return c.finish((v_out,), 'REGFMA1 reactive power-voltage droop controller')
