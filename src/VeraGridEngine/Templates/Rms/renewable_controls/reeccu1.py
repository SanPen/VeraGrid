# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL REECCU1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Electrical control model REECCU1 for utility-scale battery energy storage."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reecc import (
    build_current_limit_logic_reecc_template,
)
from VeraGridEngine.Templates.Rms.renewable_controls.state_of_charge_logic import (
    build_state_of_charge_logic_template,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _piecewise_linear_hold(
    u: Expr,
    points: tuple[tuple[Expr, Expr], tuple[Expr, Expr], tuple[Expr, Expr], tuple[Expr, Expr]],
) -> Expr:
    """Evaluate a 4-point piecewise-linear curve with endpoint hold extrapolation.

    :param u: Input signal expression.
    :param points: Ordered ``(x, y)`` pairs with strictly increasing ``x``.
    :return: Continuous piecewise-linear output expression.
    """
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = points
    t1: Expr = sym.hard_sat((u - x1) / (x2 - x1), Const(0.0), Const(1.0))
    t2: Expr = sym.hard_sat((u - x2) / (x3 - x2), Const(0.0), Const(1.0))
    t3: Expr = sym.hard_sat((u - x3) / (x4 - x3), Const(0.0), Const(1.0))
    return y1 + (y2 - y1) * t1 + (y3 - y2) * t2 + (y4 - y3) * t3


def build_reeccu1_template(
    vf: VarFactory,
    name: str | None = None,
    pfflag: bool = True,
    vflag: bool = True,
    qflag: bool = True,
    pqflag: bool = True,
    Vdip: float = -99.0,
    Vup: float = 99.0,
    Trv: float = 0.01,
    dbd1: float = 0.0,
    dbd2: float = 0.0,
    Kqv: float = 0.0,
    Iqh1: float = 1.0,
    Iql1: float = -1.0,
    vref0: float = 1.0,
    Tp: float = 0.01,
    Qmax: float = 1.0,
    Qmin: float = -1.0,
    Vmax: float = 1.1,
    Vmin: float = 0.9,
    Kqp: float = 0.0,
    Kqi: float = 0.1,
    Kvp: float = 0.0,
    Kvi: float = 40.0,
    Tiq: float = 0.01,
    dPmax: float = 99.0,
    dPmin: float = -99.0,
    Pmax: float = 1.0,
    Pmin: float = 0.0,
    Imax: float = 1.1,
    Tpord: float = 0.02,
    Vq1: float = 0.2,
    Iq1: float = 0.75,
    Vq2: float = 0.5,
    Iq2: float = 0.75,
    Vq3: float = 0.75,
    Iq3: float = 0.75,
    Vq4: float = 1.0,
    Iq4: float = 0.75,
    Vp1: float = 0.2,
    Ip1: float = 1.11,
    Vp2: float = 0.5,
    Ip2: float = 1.11,
    Vp3: float = 0.75,
    Ip3: float = 1.11,
    Vp4: float = 1.0,
    Ip4: float = 1.11,
    T: float = 999.0,
    SOCini: float = 0.5,
    SOCmax: float = 0.8,
    SOCmin: float = 0.2,
) -> RmsModelTemplate:
    """Build the REECCU1 battery energy storage electrical controller template.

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
    :param Vq1: Reactive power V-I curve voltage point 1 in per unit.
    :param Iq1: Reactive power V-I curve current point 1 in per unit.
    :param Vq2: Reactive power V-I curve voltage point 2 in per unit.
    :param Iq2: Reactive power V-I curve current point 2 in per unit.
    :param Vq3: Reactive power V-I curve voltage point 3 in per unit.
    :param Iq3: Reactive power V-I curve current point 3 in per unit.
    :param Vq4: Reactive power V-I curve voltage point 4 in per unit.
    :param Iq4: Reactive power V-I curve current point 4 in per unit.
    :param Vp1: Real power V-I curve voltage point 1 in per unit.
    :param Ip1: Real power V-I curve current point 1 in per unit.
    :param Vp2: Real power V-I curve voltage point 2 in per unit.
    :param Ip2: Real power V-I curve current point 2 in per unit.
    :param Vp3: Real power V-I curve voltage point 3 in per unit.
    :param Ip3: Real power V-I curve current point 3 in per unit.
    :param Vp4: Real power V-I curve voltage point 4 in per unit.
    :param Ip4: Real power V-I curve current point 4 in per unit.
    :param T: Battery discharge time constant in seconds.
    :param SOCini: Initial state of charge in per unit.
    :param SOCmax: Maximum allowable state of charge in per unit.
    :param SOCmin: Minimum allowable state of charge in per unit.
    :return: REECCU1 electrical controller template with Iqcmd and Ipcmd outputs.
    :raises ValueError: Invalid, nonfinite, or inconsistent parameter values.
    """
    values: tuple[float, ...] = (
        Vdip, Vup, Trv, dbd1, dbd2, Kqv, Iqh1, Iql1, vref0, Tp,
        Qmax, Qmin, Vmax, Vmin, Kqp, Kqi, Kvp, Kvi, Tiq, dPmax,
        dPmin, Pmax, Pmin, Imax, Tpord,
        Vq1, Iq1, Vq2, Iq2, Vq3, Iq3, Vq4, Iq4,
        Vp1, Ip1, Vp2, Ip2, Vp3, Ip3, Vp4, Ip4,
        T, SOCini, SOCmax, SOCmin,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('REECCU1 parameters must be finite')
    elif min(Trv, Tp, Tiq, Tpord, Imax) < 0.0 or T <= 0.0:
        raise ValueError('REECCU1 time constants and Imax must be nonnegative and T must be positive')
    elif dbd1 > dbd2 or Iql1 > Iqh1 or Qmin > Qmax or Vmin > Vmax or dPmin > dPmax or Pmin > Pmax or SOCmin > SOCmax:
        raise ValueError('REECCU1 lower limits must not exceed upper limits')
    elif not (Vq1 < Vq2 < Vq3 < Vq4) or not (Vp1 < Vp2 < Vp3 < Vp4):
        raise ValueError('REECCU1 VDL voltage breakpoints must be strictly increasing')
    else:
        pass

    instance_name: str = 'REECCU1' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare controller parameters.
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
    p_t_soc: Var = c.parameter('T', T)
    p_soc_ini: Var = c.parameter('SOCini', SOCini)
    p_soc_max: Var = c.parameter('SOCmax', SOCmax)
    p_soc_min: Var = c.parameter('SOCmin', SOCmin)
    p_pqflag: Var = c.parameter('pqflag', 1.0 if pqflag else 0.0)

    # Declare VDL1 and VDL2 table breakpoint parameters.
    p_vq1: Var = c.parameter('Vq1', Vq1)
    p_iq1: Var = c.parameter('Iq1', Iq1)
    p_vq2: Var = c.parameter('Vq2', Vq2)
    p_iq2: Var = c.parameter('Iq2', Iq2)
    p_vq3: Var = c.parameter('Vq3', Vq3)
    p_iq3: Var = c.parameter('Iq3', Iq3)
    p_vq4: Var = c.parameter('Vq4', Vq4)
    p_iq4: Var = c.parameter('Iq4', Iq4)
    p_vp1: Var = c.parameter('Vp1', Vp1)
    p_ip1: Var = c.parameter('Ip1', Ip1)
    p_vp2: Var = c.parameter('Vp2', Vp2)
    p_ip2: Var = c.parameter('Ip2', Ip2)
    p_vp3: Var = c.parameter('Vp3', Vp3)
    p_ip3: Var = c.parameter('Ip3', Ip3)
    p_vp4: Var = c.parameter('Vp4', Vp4)
    p_ip4: Var = c.parameter('Ip4', Ip4)

    # Expose BaseREECC initial-condition ports with zero-power equilibrium seeds.
    p0: Var = c.input('p0', Const(0.0))
    q0: Var = c.input('q0', Const(0.0))
    v0: Var = c.input('v0', Const(1.0))
    ip0: Var = c.input('ip0', Const(0.0))
    iq0: Var = c.input('iq0', Const(0.0))

    # Expose BaseREECC runtime inputs initialized at equilibrium.
    vt: Var = c.input('Vt', v0)
    pe: Var = c.input('Pe', p0)
    qext: Var = c.input('Qext', q0)
    qgen: Var = c.input('Qgen', q0)
    pref: Var = c.input('Pref', ip0 * v0)
    paux: Var = c.input('Paux', Const(0.0))

    v_ref0: Expr = p_vref0 if vref0 != 0.0 else v0

    # Voltage measurement filter and voltage-dip integrator freeze indicator.
    vt_filt: Var = c.lag('VtFilt', vt, p_trv, Trv, v0)
    vt_safe: Expr = sym.max(vt_filt, Const(0.01))
    is_dip: Expr = sym.min(
        Const(1.0),
        sym.heaviside(p_vdip - vt) + sym.heaviside(vt - p_vup),
    )
    not_frozen: Expr = Const(1.0) - is_dip

    # Fast reactive current injection branch.
    v_err_inj: Expr = v_ref0 - vt_filt
    dbd_out: Expr = sym.max(v_err_inj - p_dbd2, Const(0.0)) + sym.min(v_err_inj - p_dbd1, Const(0.0))
    iq_inj: Var = c.algebraic(
        'Iqinj',
        sym.hard_sat(p_kqv * dbd_out, p_iql1, p_iqh1),
        sym.hard_sat(p_kqv * (sym.max(v_ref0 - v0 - p_dbd2, Const(0.0)) + sym.min(v_ref0 - v0 - p_dbd1, Const(0.0))), p_iql1, p_iqh1),
    )

    # Power-factor or external Q reference selection.
    pe_filt: Var = c.lag('PeFilt', pe, p_tp, Tp, p0)
    tan_pf: Expr = sym.safe_divide(q0, p0, Const(1.0))
    q_ref_unlim: Expr = (pe_filt * tan_pf) if pfflag else qext
    q_ref: Var = c.algebraic(
        'Qref',
        sym.hard_sat(q_ref_unlim, p_qmin, p_qmax),
        sym.hard_sat(q0, p_qmin, p_qmax),
    )

    # Voltage-dependent current limit curves VDL1 (reactive) and VDL2 (active).
    vdl1_expr: Expr = _piecewise_linear_hold(
        vt_safe, ((p_vq1, p_iq1), (p_vq2, p_iq2), (p_vq3, p_iq3), (p_vq4, p_iq4)),
    )
    vdl2_expr: Expr = _piecewise_linear_hold(
        vt_safe, ((p_vp1, p_ip1), (p_vp2, p_ip2), (p_vp3, p_ip3), (p_vp4, p_ip4)),
    )
    vdl1_out: Var = c.algebraic('VDL1', vdl1_expr, vdl1_expr)
    vdl2_out: Var = c.algebraic('VDL2', vdl2_expr, vdl2_expr)

    # Instantiate REECC current limit logic sub-block (outputs: Iqmax, Iqmin, Ipmax, Ipmin).
    ccl_tpl: RmsModelTemplate = build_current_limit_logic_reecc_template(
        vf, name=f'{instance_name}_ccl', Imax=Imax,
    )
    iq_max_ccl: Var = ccl_tpl.block.out_vars[0]
    iq_min_ccl: Var = ccl_tpl.block.out_vars[1]
    ip_max_ccl: Var = ccl_tpl.block.out_vars[2]
    ip_min_ccl: Var = ccl_tpl.block.out_vars[3]

    # Reactive power PI regulator -> VFlag -> voltage PI regulator.
    q_err_frozen: Expr = (q_ref - qgen) * not_frozen
    x_q: Var = vf.add_var(name=f'Xq_{instance_name}')
    c.differential(x_q, p_kqi * q_err_frozen, v0)
    v_q_out: Expr = sym.hard_sat(p_kqp * q_err_frozen + x_q, p_vmin, p_vmax)

    v_cmd_raw: Expr = v_q_out if vflag else v_ref0
    v_cmd: Expr = sym.hard_sat(v_cmd_raw, p_vmin, p_vmax)
    v_err_frozen: Expr = (v_cmd - vt_filt) * not_frozen
    iq_start: Expr = -iq0 - (-v0 + v_ref0) * p_kqv
    x_v: Var = vf.add_var(name=f'Xv_{instance_name}')
    c.differential(x_v, p_kvi * v_err_frozen, iq_start)
    iq_v_out: Expr = sym.hard_sat(p_kvp * v_err_frozen + x_v, iq_min_ccl, iq_max_ccl)

    # Direct Q/V lag path.
    iq_direct_target: Expr = q_ref_unlim / vt_safe
    if Tiq == 0.0:
        x_iq: Var = c.algebraic('Xiq', iq_direct_target, iq_start)
    else:
        x_iq_state: Var = vf.add_var(name=f'Xiq_{instance_name}')
        x_iq = c.differential(x_iq_state, (not_frozen / p_tiq) * (iq_direct_target - x_iq_state), iq_start)

    iq_qflag: Expr = iq_v_out if qflag else x_iq
    iq_cmd: Var = c.algebraic('Iqcmd', sym.hard_sat(iq_inj + iq_qflag, iq_min_ccl, iq_max_ccl), -iq0)

    # Battery state-of-charge integrator and StateOfChargeLogic sub-block.
    e_dis_state: Var = vf.add_var(name=f'Edis_{instance_name}')
    e_dis: Var = c.differential(e_dis_state, pe / p_t_soc, p0)
    soc_expr: Expr = sym.hard_sat(p_soc_ini - e_dis, p_soc_min, p_soc_max)
    soc: Var = c.algebraic('SOC', soc_expr, soc_expr)

    soc_tpl: RmsModelTemplate = build_state_of_charge_logic_template(
        vf, name=f'{instance_name}_soc', SOCmin=SOCmin, SOCmax=SOCmax,
    )
    ipmax_soc: Var = soc_tpl.block.out_vars[0]
    ipmin_soc: Var = soc_tpl.block.out_vars[1]

    # Active power ramp-rate limiter, Paux addition, and SOC-gated current limits.
    if Tpord == 0.0:
        x_pord: Var = c.algebraic('PordState', pref, ip0 * v0)
    else:
        x_pord_state: Var = vf.add_var(name=f'PordState_{instance_name}')
        dp_rate: Expr = sym.hard_sat(pref - x_pord_state, p_dpmin, p_dpmax)
        x_pord = c.differential(x_pord_state, (not_frozen / p_tpord) * dp_rate, ip0 * v0)

    p_ord: Expr = sym.hard_sat(x_pord, p_pmin, p_pmax)
    ip_unlim: Expr = p_ord / vt_safe + paux
    ip_max_eff: Expr = ip_max_ccl * ipmax_soc
    ip_min_eff: Expr = ip_min_ccl * ipmin_soc
    ip_cmd: Var = c.algebraic('Ipcmd', sym.hard_sat(ip_unlim, ip_min_eff, ip_max_eff), ip0)

    # Connect sub-block inputs and attach both sub-blocks as children.
    for in_var in ccl_tpl.block.in_vars:
        ccl_tpl.block.init_eqs.pop(in_var, None)
    ccl_tpl.block.connect(
        list(ccl_tpl.block.in_vars),
        [vdl1_out, p_pqflag, vdl2_out, iq_cmd, ip_cmd],
    )
    ccl_tpl.block.in_vars.clear()
    c.block.add(ccl_tpl.block)

    for in_var in soc_tpl.block.in_vars:
        soc_tpl.block.init_eqs.pop(in_var, None)
    soc_tpl.block.connect(list(soc_tpl.block.in_vars), [soc])
    soc_tpl.block.in_vars.clear()
    c.block.add(soc_tpl.block)

    return c.finish((iq_cmd, ip_cmd), 'REECCU1 battery energy storage electrical controller')
