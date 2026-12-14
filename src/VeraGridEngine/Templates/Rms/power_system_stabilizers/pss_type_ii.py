# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PSSTypeII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Power System Stabilizer Type II (PSSTypeII)."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_pss_type_ii_template(
    vf: VarFactory,
    name: str | None = None,
    vsmax: float = 0.05,
    vsmin: float = -0.05,
    Kw: float = 5.0,
    Tw: float = 10.0,
    T1: float = 0.1,
    T2: float = 0.02,
    T3: float = 0.1,
    T4: float = 0.02,
) -> RmsModelTemplate:
    """Build the PSAT Type II single-input dual lead-lag power system stabilizer template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param vsmax: Upper stabilizer output limit in pu.
    :param vsmin: Lower stabilizer output limit in pu.
    :param Kw: Stabilizer gain in pu/pu.
    :param Tw: Washout time constant in seconds.
    :param T1: First lead time constant in seconds.
    :param T2: First lag time constant in seconds.
    :param T3: Second lead time constant in seconds.
    :param T4: Second lag time constant in seconds.
    :return: Single-input, one-output PSS Type II template.
    :raises ValueError: Nonfinite parameters, invalid time constants, or inverted limits.
    """
    values: tuple[float, ...] = (vsmax, vsmin, Kw, Tw, T1, T2, T3, T4)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PSSTypeII parameters must be finite')
    elif Tw <= 0.0 or min(T1, T2, T3, T4) < 0.0 or vsmin > vsmax:
        raise ValueError('PSSTypeII requires Tw > 0, nonnegative lead/lag times, and vsmin <= vsmax')
    else:
        pass

    instance_name: str = 'PSSTypeII' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Expose the stabilizer input signal.
    v_si: Var = c.input('vSI', Const(0.0))

    # Declare runtime parameters.
    vs_max: Var = c.parameter('vsmax', vsmax)
    vs_min: Var = c.parameter('vsmin', vsmin)
    kw: Var = c.parameter('Kw', Kw)
    tw: Var = c.parameter('Tw', Tw)
    t1: Var = c.parameter('T1', T1)
    t2: Var = c.parameter('T2', T2)
    t3: Var = c.parameter('T3', T3)
    t4: Var = c.parameter('T4', T4)

    # Washout stage: Kw * Tw * s / (1 + Tw * s).
    washed: Var = c.washout('Washout', v_si, tw, Tw, kw, v_si)

    # Cascaded lead-lag phase compensation stages: (1 + T1*s)/(1 + T2*s) and (1 + T3*s)/(1 + T4*s).
    lead_lag_1: Var = c.lead_lag('LeadLag1', washed, t1, t2, T1, T2, Const(0.0))
    lead_lag_2: Var = c.lead_lag('LeadLag2', lead_lag_1, t3, t4, T3, T4, Const(0.0))

    # Static output limiter.
    initial_out: Expr = sym.hard_sat(Const(0.0), vs_min, vs_max)
    vs: Var = c.algebraic('vs', sym.hard_sat(lead_lag_2, vs_min, vs_max), initial_out)
    return c.finish((vs,), 'PSAT Power System Stabilizer Type II')
