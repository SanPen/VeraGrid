# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL REECB1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Electrical control model REECB1 for large-scale photovoltaic generation."""
from __future__ import annotations

import math
from enum import Enum

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reecb import (
    build_current_limit_logic_reecb_template,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class Reecb1RampConvention(Enum):
    """Select 's input clamp or WECC's power-order rate limits.

    WECC specifies ``dPmax`` and ``dPmin`` in pu/s on the power-order lag;
    clamps the lag input difference before division by its time.
    """

    OPENIPSL = 'openipsl'
    WECC = 'wecc'


class Reecb1VoltagePiConvention(Enum):
    """Select the source convention for the voltage PI integral state."""

    OPENIPSL = 'openipsl'
    WECC_NON_WINDUP = 'wecc_non_windup'


class Reecb1ReactivePiConvention(Enum):
    """Select the source convention for the reactive-power PI integral state."""

    OPENIPSL = 'openipsl'
    WECC_NON_WINDUP = 'wecc_non_windup'


def build_reecb1_template(
    vf: VarFactory,
    name: str | None = None,
    pfflag: bool = True,
    vflag: bool = True,
    qflag: bool = True,
    pqflag: bool = True,
    Vdip: float = -99.0,
    Vup: float = 99.0,
    Trv: float = 0.0,
    dbd1: float = -0.05,
    dbd2: float = 0.05,
    Kqv: float = 0.0,
    Iqh1: float = 1.05,
    Iql1: float = -1.05,
    vref0: float = 1.0,
    Tp: float = 0.05,
    Qmax: float = 0.4360,
    Qmin: float = -0.4360,
    Vmax: float = 1.1,
    Vmin: float = 0.9,
    Kqp: float = 0.0,
    Kqi: float = 0.1,
    Kvp: float = 0.0,
    Kvi: float = 40.0,
    Tiq: float = 0.02,
    dPmax: float = 99.0,
    dPmin: float = -99.0,
    Pmax: float = 1.0,
    Pmin: float = 0.0,
    Imax: float = 1.82,
    Tpord: float = 0.02,
    ramp_convention: Reecb1RampConvention = Reecb1RampConvention.OPENIPSL,
    voltage_pi_convention: Reecb1VoltagePiConvention = Reecb1VoltagePiConvention.OPENIPSL,
    reactive_pi_convention: Reecb1ReactivePiConvention = Reecb1ReactivePiConvention.OPENIPSL,
) -> RmsModelTemplate:
    """Build the REECB1 photovoltaic electrical controller template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param pfflag: True for power-factor control, False for external Q reference.
    :param vflag: True for Q-regulator voltage control, False for fixed Vref0.
    :param qflag: True for voltage/Q PI control, False for Q/V lag current control.
    :param pqflag: True for active-current priority, False for reactive-current priority.
    :param Vdip: Low-voltage threshold to freeze integrators in per unit.
    :param Vup: High-voltage threshold to freeze integrators in per unit.
    :param Trv: Voltage measurement filter time constant in seconds.
    :param dbd1: Lower voltage-error deadband threshold in per unit.
    :param dbd2: Upper voltage-error deadband threshold in per unit.
    :param Kqv: Reactive current injection gain during voltage deviations.
    :param Iqh1: Upper limit on reactive current injection in per unit.
    :param Iql1: Lower limit on reactive current injection in per unit.
    :param vref0: User-defined voltage reference (0.0 selects initial terminal voltage v0).
    :param Tp: Active power filter time constant in seconds.
    :param Qmax: Upper reactive power reference limit in per unit.
    :param Qmin: Lower reactive power reference limit in per unit.
    :param Vmax: Upper voltage control limit in per unit.
    :param Vmin: Lower voltage control limit in per unit.
    :param Kqp: Reactive power regulator proportional gain.
    :param Kqi: Reactive power regulator integral gain.
    :param Kvp: Voltage regulator proportional gain.
    :param Kvi: Voltage regulator integral gain.
    :param Tiq: Reactive current lag time constant in seconds.
    :param dPmax: Active power reference maximum ramp rate in pu/s.
    :param dPmin: Active power reference minimum ramp rate in pu/s.
    :param Pmax: Maximum active power limit in per unit.
    :param Pmin: Minimum active power limit in per unit.
    :param Imax: Maximum total converter current in per unit.
    :param Tpord: Power order filter time constant in seconds.
    :param ramp_convention: Interpretation of power-order ramp limits.
    :param voltage_pi_convention: Integral-state treatment of the voltage PI.
    :param reactive_pi_convention: Integral-state treatment of the reactive-power PI.
    :return: REECB1 electrical controller template with Iqcmd and Ipcmd outputs.
    :raises ValueError: Invalid, nonfinite, or inverted parameter bounds/times.
    """
    values: tuple[float, ...] = (
        Vdip, Vup, Trv, dbd1, dbd2, Kqv, Iqh1, Iql1, vref0, Tp,
        Qmax, Qmin, Vmax, Vmin, Kqp, Kqi, Kvp, Kvi, Tiq, dPmax,
        dPmin, Pmax, Pmin, Imax, Tpord,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('REECB1 parameters must be finite')
    elif min(Trv, Tp, Tiq, Tpord, Imax) < 0.0:
        raise ValueError('REECB1 time constants and Imax must be nonnegative')
    elif dbd1 > dbd2 or Iql1 > Iqh1 or Qmin > Qmax or Vmin > Vmax or dPmin > dPmax or Pmin > Pmax:
        raise ValueError('REECB1 lower limits must not exceed upper limits')
    elif not isinstance(ramp_convention, Reecb1RampConvention):
        raise ValueError('REECB1 ramp convention must be explicit')
    elif not isinstance(voltage_pi_convention, Reecb1VoltagePiConvention):
        raise ValueError('REECB1 voltage PI convention must be explicit')
    elif not isinstance(reactive_pi_convention, Reecb1ReactivePiConvention):
        raise ValueError('REECB1 reactive PI convention must be explicit')
    else:
        pass

    instance_name: str = 'REECB1' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare continuous parameters.
    p_vdip: Var = c.parameter('Vdip', Vdip)
    p_vup: Var = c.parameter('Vup', Vup)
    p_trv: Var = c.parameter('Trv', Trv)
    p_dbd1: Var = c.parameter('dbd1', dbd1)
    p_dbd2: Var = c.parameter('dbd2', dbd2)
    p_kqv: Var = c.parameter('Kqv', Kqv)
    p_iqh1: Var = c.parameter('Iqh1', Iqh1)
    p_iql1: Var = c.parameter('Iql1', Iql1)
    p_vref0: Var = c.parameter('vref0', vref0)
    p_tp: Var = c.parameter('Tp', Tp)
    p_qmax: Var = c.parameter('Qmax', Qmax)
    p_qmin: Var = c.parameter('Qmin', Qmin)
    p_vmax: Var = c.parameter('Vmax', Vmax)
    p_vmin: Var = c.parameter('Vmin', Vmin)
    p_kqp: Var = c.parameter('Kqp', Kqp)
    p_kqi: Var = c.parameter('Kqi', Kqi)
    p_kvp: Var = c.parameter('Kvp', Kvp)
    p_kvi: Var = c.parameter('Kvi', Kvi)
    p_tiq: Var = c.parameter('Tiq', Tiq)
    p_dpmax: Var = c.parameter('dPmax', dPmax)
    p_dpmin: Var = c.parameter('dPmin', dPmin)
    p_pmax: Var = c.parameter('Pmax', Pmax)
    p_pmin: Var = c.parameter('Pmin', Pmin)
    p_tpord: Var = c.parameter('Tpord', Tpord)
    p_pqflag: Var = c.parameter('pqflag', 1.0 if pqflag else 0.0)

    # Expose BaseREECB initial-condition ports with consistent standalone equilibrium seeds.
    p0: Var = c.input('p0', Const(0.8))
    q0: Var = c.input('q0', Const(0.0))
    v0: Var = c.input('v0', Const(1.0))
    ip0: Var = c.input('ip0', Const(0.8))
    iq0: Var = c.input('iq0', Const(0.0))

    # Expose BaseREECB runtime inputs initialized at equilibrium.
    vt: Var = c.input('Vt', v0)
    pe: Var = c.input('Pe', p0)
    qext: Var = c.input('Qext', q0)
    qgen: Var = c.input('Qgen', q0)
    pref: Var = c.input('Pref', ip0 * v0)

    # Select Vref0 = vref0 if nonzero, else V0.
    v_ref0: Expr = p_vref0 if vref0 != 0.0 else v0

    # Voltage measurement filter and voltage-dip integrator freeze indicator.
    vt_filt: Var = c.lag('VtFilt', vt, p_trv, Trv, v0)
    is_dip: Expr = sym.min(
        Const(1.0),
        sym.heaviside(p_vdip - vt) + sym.heaviside(vt - p_vup),
    )
    not_frozen: Expr = Const(1.0) - is_dip

    # Fast reactive current injection branch: DeadZone(Vref0 - Vt_filt) * Kqv, clamped to [Iql1, Iqh1].
    v_err_inj: Expr = v_ref0 - vt_filt
    dbd_out: Expr = sym.max(v_err_inj - p_dbd2, Const(0.0)) + sym.min(v_err_inj - p_dbd1, Const(0.0))
    iq_inj: Var = c.algebraic(
        'Iqinj',
        sym.hard_sat(p_kqv * dbd_out, p_iql1, p_iqh1),
        sym.hard_sat(p_kqv * (sym.max(v_ref0 - v0 - p_dbd2, Const(0.0)) + sym.min(v_ref0 - v0 - p_dbd1, Const(0.0))), p_iql1, p_iqh1),
    )

    # Power-factor or external Q reference selection; tan(pfangle) equals q0 / p0.
    pe_filt: Var = c.lag('PeFilt', pe if pfflag else Const(0.), p_tp, Tp, p0 if pfflag else Const(0.))
    tan_pf: Expr = sym.safe_divide(q0, p0, Const(1.0))
    q_pf: Expr = pe_filt * tan_pf
    q_ref_unlim: Expr = q_pf if pfflag else qext
    q_ref: Var = c.algebraic(
        'Qref',
        sym.hard_sat(q_ref_unlim, p_qmin, p_qmax),
        sym.hard_sat(q0, p_qmin, p_qmax),
    )

    # Instantiate REECB circular current limit logic sub-block before Iqcmd/Ipcmd limiters.
    ccl_tpl: RmsModelTemplate = build_current_limit_logic_reecb_template(
        vf, name=f'{instance_name}_ccl', Imax=Imax,
    )
    iq_min_ccl: Var = ccl_tpl.block.out_vars[0]
    iq_max_ccl: Var = ccl_tpl.block.out_vars[1]
    ip_min_ccl: Var = ccl_tpl.block.out_vars[2]
    ip_max_ccl: Var = ccl_tpl.block.out_vars[3]
    voltage_integral_lower: Expr = iq_min_ccl if pqflag else Const(-Imax)
    voltage_integral_upper: Expr = iq_max_ccl if pqflag else Const(Imax)

    # Reactive power PI regulator -> VFlag -> voltage PI regulator (active when QFlag is True).
    q_err: Expr = q_ref - qgen
    q_err_frozen: Expr = q_err * not_frozen
    x_q: Var = vf.add_var(name=f'Xq_{instance_name}')
    x_v: Var = vf.add_var(name=f'Xv_{instance_name}')
    v_q_out: Expr = sym.hard_sat(p_kqp * q_err + x_q, p_vmin, p_vmax)

    v_cmd_raw: Expr = v_q_out if vflag else v_ref0
    v_cmd: Expr = sym.hard_sat(v_cmd_raw, p_vmin, p_vmax)
    v_err: Expr = v_cmd - vt_filt
    v_err_frozen: Expr = v_err * not_frozen
    # The source freezes both PI states when the direct Q/current path is selected.
    q_derivative: Expr = p_kqi * q_err_frozen if qflag and vflag else Const(0.)
    v_derivative: Expr = p_kvi * v_err_frozen if qflag else Const(0.)
    if (reactive_pi_convention is Reecb1ReactivePiConvention.WECC_NON_WINDUP
            and voltage_pi_convention is Reecb1VoltagePiConvention.WECC_NON_WINDUP):
        # A saturated inner integral blocks the outer integral only while both
        # derivatives would drive farther into the same current limit.
        upper_block: Expr = ((Const(1.) - sym.heaviside(voltage_integral_upper - x_v))
                             * sym.heaviside(v_derivative) * sym.heaviside(q_derivative))
        lower_block: Expr = ((Const(1.) - sym.heaviside(x_v - voltage_integral_lower))
                             * sym.heaviside(-v_derivative) * sym.heaviside(-q_derivative))
        q_derivative = q_derivative * (Const(1.) - upper_block) * (Const(1.) - lower_block)
    else:
        pass
    if qflag and vflag and reactive_pi_convention is Reecb1ReactivePiConvention.WECC_NON_WINDUP:
        c.differential(x_q, q_derivative, v0, p_vmin, p_vmax)
    else:
        c.differential(x_q, q_derivative, v0 if qflag and vflag else Const(0.))
    iq_start: Expr
    if qflag:
        # Preserve the solved current even when the initial voltage command
        # is clamped or the voltage-injection deadband is active.
        iq_start = -iq0 - iq_inj - p_kvp * (v_cmd - v0)
    else:
        iq_start = -iq0 - (-v0 + v_ref0) * p_kqv
    if qflag and voltage_pi_convention is Reecb1VoltagePiConvention.WECC_NON_WINDUP:
        c.differential(x_v, v_derivative, iq_start, voltage_integral_lower, voltage_integral_upper)
    else:
        c.differential(x_v, v_derivative, iq_start if qflag else Const(0.))
    iq_v_out: Expr = sym.hard_sat(p_kvp * v_err + x_v, iq_min_ccl, iq_max_ccl)

    # Direct Q/V lag path (active when QFlag is False).
    vt_safe: Expr = sym.max(vt_filt, Const(0.01))
    iq_direct_target: Expr = q_ref_unlim / vt_safe
    direct_initial: Expr = q_ref_unlim / sym.max(v0, Const(.01)) if qflag else iq_start
    if Tiq == 0.0:
        x_iq: Var = c.algebraic('Xiq', iq_direct_target, direct_initial)
    else:
        x_iq_state: Var = vf.add_var(name=f'Xiq_{instance_name}')
        x_iq = c.differential(x_iq_state, (not_frozen / p_tiq) * (iq_direct_target - x_iq_state), direct_initial)

    # Combine QFlag output with fast reactive current injection and clamp to converter Iq limits.
    iq_qflag: Expr = iq_v_out if qflag else x_iq
    iq_cmd_expr: Expr = sym.hard_sat(iq_inj + iq_qflag, iq_min_ccl, iq_max_ccl)
    iq_cmd: Var = c.algebraic('Iqcmd', iq_cmd_expr, -iq0)

    # Active power ramp-rate limiter and Pord filter -> active current command.
    if Tpord == 0.0:
        x_pord: Var = c.algebraic('PordState', pref, ip0 * v0)
    else:
        x_pord_state: Var = vf.add_var(name=f'PordState_{instance_name}')
        if ramp_convention is Reecb1RampConvention.WECC:
            dp_rate: Expr = sym.hard_sat((pref - x_pord_state) / p_tpord, p_dpmin, p_dpmax)
            x_pord = c.differential(x_pord_state, not_frozen * dp_rate, ip0 * v0, p_pmin, p_pmax)
        else:
            dp_rate = sym.hard_sat(pref - x_pord_state, p_dpmin, p_dpmax)
            x_pord = c.differential(x_pord_state, (not_frozen / p_tpord) * dp_rate, ip0 * v0)

    p_ord: Expr = sym.hard_sat(x_pord, p_pmin, p_pmax)
    ip_unlim: Expr = p_ord / vt_safe
    ip_cmd: Var = c.algebraic('Ipcmd', sym.hard_sat(ip_unlim, ip_min_ccl, ip_max_ccl), ip0)

    # Connect REECB current limit logic sub-block inputs and attach as child block.
    for in_var in ccl_tpl.block.in_vars:
        ccl_tpl.block.init_eqs.pop(in_var, None)
    ccl_tpl.block.connect(list(ccl_tpl.block.in_vars), [iq_cmd, ip_cmd, p_pqflag])
    ccl_tpl.block.in_vars.clear()
    c.block.add(ccl_tpl.block)

    return c.finish((iq_cmd, ip_cmd), 'REECB1 photovoltaic electrical controller')
