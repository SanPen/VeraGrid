# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""WSIEG1 two-shaft steam governor."""
from __future__ import annotations

import math
import sys

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.governors.wehgov_turbine import piecewise_linear_expr
from VeraGridEngine.Utils.procedural_logic import sampled_value
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wsieg1_template(
        vf: VarFactory, name: str | None = None, K: float = 30.32,
        T_1: float = .5, T_2: float = 1e-8, T_3: float = .1,
        U_o: float = .4, U_c: float = -.4, P_MAX: float = 1.5, P_MIN: float = 0.,
        T_4: float = .25, K_1: float = .307, K_2: float = 0., T_5: float = 10.,
        K_3: float = 0., K_4: float = .23, T_6: float = .588,
        K_5: float = .2315, K_6: float = .2315, T_7: float = 1e-8,
        K_7: float = 0., K_8: float = 0., db1: float = .0006,
        err: float = 0., db2: float = 0., GV1: float = 0., GV2: float = .25,
        GV3: float = .5, GV4: float = .75, GV5: float = 2., PGV1: float = 0.,
        PGV2: float = .25, PGV3: float = .5, PGV4: float = .75, PGV5: float = 2.,
        Iblock: int = 0, HP_LP: int = 1,
) -> RmsModelTemplate:
    """Build the source valve, backlash and four turbine-stage model.

    The nonzero valve deadband retains the last accepted output and clamps it
    to the moving gate interval; the retained sample updates at step boundaries.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param K: Speed regulation gain.
    :param T_1: Speed compensator lag time.
    :param T_2: Speed compensator lead time.
    :param T_3: Valve servo time.
    :param U_o: Maximum valve opening rate.
    :param U_c: Minimum valve closing rate.
    :param P_MAX: Maximum valve position.
    :param P_MIN: Minimum valve position.
    :param T_4: First turbine-stage time.
    :param K_1: First-stage high-pressure fraction.
    :param K_2: First-stage low-pressure fraction.
    :param T_5: Second turbine-stage time.
    :param K_3: Second-stage high-pressure fraction.
    :param K_4: Second-stage low-pressure fraction.
    :param T_6: Third turbine-stage time.
    :param K_5: Third-stage high-pressure fraction.
    :param K_6: Third-stage low-pressure fraction.
    :param T_7: Fourth turbine-stage time.
    :param K_7: Fourth-stage high-pressure fraction.
    :param K_8: Fourth-stage low-pressure fraction.
    :param db1: Speed deadband.
    :param err: Deadband output step.
    :param db2: Valve backlash half-width.
    :param GV1: First gate-curve position.
    :param GV2: Second gate-curve position.
    :param GV3: Third gate-curve position.
    :param GV4: Fourth gate-curve position.
    :param GV5: Fifth gate-curve position.
    :param PGV1: First gate-curve power.
    :param PGV2: Second gate-curve power.
    :param PGV3: Third gate-curve power.
    :param PGV4: Fourth gate-curve power.
    :param PGV5: Fifth gate-curve power.
    :param Iblock: Initial-position limit selector.
    :param HP_LP: Initial power normalization selector.
    :return: Two-input, two-output steam governor.
    :raises ValueError: Invalid parameter values or curves.
    """
    values: tuple[float, ...] = (K, T_1, T_2, T_3, U_o, U_c, P_MAX, P_MIN, T_4, K_1, K_2,
                                 T_5, K_3, K_4, T_6, K_5, K_6, T_7, K_7, K_8, db1, err, db2,
                                 GV1, GV2, GV3, GV4, GV5, PGV1, PGV2, PGV3, PGV4, PGV5)
    high_gain: float = K_1 + K_3 + K_5 + K_7
    low_gain: float = K_2 + K_4 + K_6 + K_8
    if not all(math.isfinite(value) for value in values):
        raise ValueError('WSIEG1 parameters must be finite')
    elif min(T_1, T_2, T_4, T_5, T_6, T_7, db1, db2) < 0 or T_3 <= 0:
        raise ValueError('WSIEG1 requires nonnegative times/deadbands and positive servo time')
    elif (T_1 == 0 and T_2 != 0) or U_c > U_o or P_MIN > P_MAX:
        raise ValueError('WSIEG1 requires a proper compensator and ordered limits')
    elif not (GV1 < GV2 < GV3 < GV4 < GV5 and PGV1 < PGV2 < PGV3 < PGV4 < PGV5):
        raise ValueError('WSIEG1 gate and power curve points must increase')
    elif HP_LP not in (1, 2, 3) or (HP_LP == 1 and high_gain == 0) or (HP_LP == 2 and low_gain == 0):
        raise ValueError('WSIEG1 power selector requires a nonzero selected shaft gain')
    else:
        pass
    c: ControlRealization = ControlRealization(vf, 'WSIEG1' if name is None else name)
    speed: Var = c.input('SPEED_HP', Const(0.))
    initial_power: Var = c.input('PMECH0', Const(.5))
    normalized: Expr = initial_power / Const(high_gain if HP_LP == 1 else low_gain if HP_LP == 2 else 1.)
    gate_start: Expr = piecewise_linear_expr(normalized, (PGV1, PGV2, PGV3, PGV4, PGV5),
                                              (GV1, GV2, GV3, GV4, GV5))
    kp: Var = c.parameter('K', K)
    lag: Var = c.parameter('T_1', T_1)
    lead: Var = c.parameter('T_2', T_2)
    servo: Var = c.parameter('T_3', T_3)
    rate_low: Var = c.parameter('U_c', U_c)
    rate_high: Var = c.parameter('U_o', U_o)
    speed_high: Expr = Const(1.) - sym.heaviside(Const(db1) - speed)
    speed_low: Expr = Const(1.) - sym.heaviside(speed + Const(db1))
    offset: float = db1 if err < sys.float_info.epsilon else err
    deadband: Expr = speed_high * (speed - Const(offset)) + (Const(1.) - speed_high) * speed_low * (speed + Const(offset))
    compensated: Var = c.lead_lag('SpeedLeadLag', kp * deadband, lead, lag, T_2, T_1, Const(0.))
    gate: Var = vf.add_var('ValvePosition_' + c.name)
    gate_feedback: Expr = gate
    if db2 > 0:
        previous: Var = vf.add_var('PreviousValveOutput_' + c.name)
        c.block.mode_dict[previous] = gate_start
        gate_output: Var = c.algebraic('ValveBacklash', sym.hard_sat(previous, gate - Const(db2), gate + Const(db2)), gate_start)
        c.block.procedural_logic.append(sampled_value(previous, gate_output))
        gate_feedback = gate_output
    else:
        pass
    lower: Expr = Const(P_MIN)
    upper: Expr = Const(P_MAX)
    if Iblock == 1 and P_MIN < sys.float_info.epsilon:
        lower = normalized
    elif Iblock == 2 and P_MAX < sys.float_info.epsilon:
        upper = normalized
    elif Iblock not in (0, 1, 2) and P_MIN < sys.float_info.epsilon and P_MAX < sys.float_info.epsilon:
        lower = normalized
        upper = normalized
    else:
        pass
    velocity: Expr = sym.hard_sat((gate_start - compensated - gate_feedback) / servo, rate_low, rate_high)
    c.differential(gate, velocity, gate_start, lower, upper)
    gate_power: Expr = piecewise_linear_expr(gate_feedback, (GV1, GV2, GV3, GV4, GV5),
                                              (PGV1, PGV2, PGV3, PGV4, PGV5))
    stage: Expr = gate_power
    high_power: Expr = Const(0.)
    low_power: Expr = Const(0.)
    times: tuple[float, ...] = (T_4, T_5, T_6, T_7)
    high_fractions: tuple[float, ...] = (K_1, K_3, K_5, K_7)
    low_fractions: tuple[float, ...] = (K_2, K_4, K_6, K_8)
    for index in range(4):
        stage_time: Var = c.parameter('T_' + str(index + 4), times[index])
        stage = c.lag('Stage' + str(index + 1), stage, stage_time, times[index], normalized)
        high_power = high_power + c.parameter('K_' + str(2 * index + 1), high_fractions[index]) * stage
        low_power = low_power + c.parameter('K_' + str(2 * index + 2), low_fractions[index]) * stage
    high: Var = c.algebraic('PMECH_HP', high_power, normalized * Const(high_gain))
    low: Var = c.algebraic('PMECH_LP', low_power, normalized * Const(low_gain))
    return c.finish((high, low), 'WSIEG1 two-shaft steam governor')
