# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Electrical.Controls.Simulink.PSS.PSS,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.Simulink.PSS.PSS speed-input power system stabilizer."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_simulink_pss_template(vf: VarFactory,
                                name: str | None = None,
                                Kp: float = 10.0,
                                Tw: float = 10.0,
                                T1: float = 0.2,
                                T2: float = 0.05,
                                C: float = 0.1,
                                init_PSS_Leadlag1: float = 0.0,
                                init_PSS_Leadlag2: float = 0.0) -> RmsModelTemplate:
    """Build the Simulink PSS (washout, two identical lead-lags, output limiter).

    Implements the transfer path
    ``Upss = sat( ((1 + s*T1)/(1 + s*T2))^2 * (Kp*s/(1 + s*Tw)) * omega, -C, C )``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Kp: Washout gain.
    :param Tw: Washout time constant in seconds (must be positive).
    :param T1: Lead time constant for both lead-lag stages in seconds.
    :param T2: Lag time constant for both lead-lag stages in seconds.
    :param C: Symmetric PSS output limit magnitude (must be nonnegative).
    :param init_PSS_Leadlag1: Initial output value for the first lead-lag stage.
    :param init_PSS_Leadlag2: Initial output value for the second lead-lag stage.
    :return: Single-input, single-output power system stabilizer template.
    :raises ValueError: If any parameter is nonfinite or violates physical bounds.
    """
    # Validate all numeric parameters upfront so invalid dynamics are rejected before graph construction.
    values: tuple[float, ...] = (Kp, Tw, T1, T2, C, init_PSS_Leadlag1, init_PSS_Leadlag2)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Simulink PSS parameters must be finite')
    elif Tw <= 0.0 or T1 < 0.0 or T2 < 0.0 or C < 0.0:
        raise ValueError('Simulink PSS requires Tw > 0 and T1, T2, C >= 0')
    else:
        pass

    instance_name: str = 'SimulinkPSS' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare open speed input and runtime parameter symbols.
    omega: Var = c.input('omega', Const(0.0))
    kp: Var = c.parameter('Kp', Kp)
    tw: Var = c.parameter('Tw', Tw)
    t1: Var = c.parameter('T1', T1)
    t2: Var = c.parameter('T2', T2)
    c_lim: Var = c.parameter('C', C)
    init_ll1: Var = c.parameter('init_PSS_Leadlag1', init_PSS_Leadlag1)
    init_ll2: Var = c.parameter('init_PSS_Leadlag2', init_PSS_Leadlag2)

    # Washout stage: (Kp / Tw) * (omega - omega / (1 + s*Tw)) = Kp*s / (1 + s*Tw) * omega.
    # Initializing the lag memory to omega ensures zero steady-state washout output at any equilibrium speed.
    washed: Var = c.washout('Washout', omega, tw, Tw, kp / tw, omega)

    # Two identical cascaded lead-lag stages: ((1 + s*T1) / (1 + s*T2))^2.
    leadlag1: Var = c.lead_lag('Leadlag1', washed, t1, t2, T1, T2, init_ll1)
    leadlag2: Var = c.lead_lag('Leadlag2', leadlag1, t1, t2, T1, T2, init_ll2)

    # Symmetric output limiter [-C, C] producing Upss.
    upss: Var = c.algebraic('Upss', sym.hard_sat(leadlag2, -c_lim, c_lim), sym.hard_sat(init_ll2, -c_lim, c_lim))
    return c.finish((upss,), 'OpenIPSL Simulink speed-input power system stabilizer')
