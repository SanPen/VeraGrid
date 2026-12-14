# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.Simulink.ES.ExcitationSystemKp0,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Simulink-style excitation system with OEL and without PSS (Controls.Simulink.ES.ExcitationSystemKp0)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.simulink_excitation_system import (
    build_exciter_stage,
    build_oel_stage,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_simulink_excitation_system_kp0_template(
    vf: VarFactory,
    name: str | None = None,
    V0: float = 1.0,
    L2: float = 4.0,
    G: float = 70.0,
    Ta: float = 10.0,
    Tb: float = 20.0,
    vfd0: float = 1.0,
    r: float = 1.0,
    f: float = 0.0,
    L1: float = 0.0,
    ifd_lim: float = 2.0,
) -> RmsModelTemplate:
    """Build the Simulink-style excitation system with OEL and without PSS.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param V0: Reference terminal voltage in pu.
    :param L2: Upper field voltage limit in pu.
    :param G: Exciter steady-state gain.
    :param Ta: Transient gain reduction lead time constant in seconds.
    :param Tb: Transient gain reduction lag time constant in seconds.
    :param vfd0: Initial field voltage in pu.
    :param r: OEL tangent slope angle in radians.
    :param f: OEL tangent offset.
    :param L1: OEL timer lower limit.
    :param ifd_lim: OEL field current limit in pu.
    :return: Two-input (``ifd``, ``V``), one-output (``vfd``) template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    if not math.isfinite(V0):
        raise ValueError('Reference voltage V0 must be finite')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'SimulinkExcitationSystemKp0' if name is None else name)
    v0_param: Var = c.parameter('V0', V0)

    # Standalone initialization places ifd below pickup and V at V0 - vfd0 / G for zero steady-state error.
    ifd: Var = c.input('ifd', Const(ifd_lim - 1.0))
    v_term: Var = c.input('V', v0_param - Const(vfd0 / G))

    vol_cont_input: Expr = v0_param - v_term
    oel_out: Var = build_oel_stage(c, ifd, vol_cont_input, ifd_lim, r, f, L1)
    vfd: Var = build_exciter_stage(c, oel_out, vfd0, G, Ta, Tb, L2, vol_cont_input)

    return c.finish((vfd,), 'Simulink-style excitation system with OEL and without PSS')
