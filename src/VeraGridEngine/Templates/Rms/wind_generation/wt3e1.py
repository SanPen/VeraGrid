# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.WT3G.WT3E1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Wind.PSSE.WT3G.WT3E1 electrical control for Type 3 wind generator."""
from __future__ import annotations

from enum import IntEnum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.synchronous_machines.genrou_exc_gov_rms_template import anti_windup_state_derivative
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class Wt3e1VarFlag(IntEnum):
    """Reactive power control mode selector for WT3E1."""

    CONSTANT_PF = -1
    CONSTANT_Q = 0
    REACTIVE_POWER_CONTROL = 1


class Wt3e1VlrFlag(IntEnum):
    """Terminal voltage control mode selector for WT3E1."""

    BYPASS_V_CONTROL = 0
    WT3G1_EQCMD_LIMITS = 1
    WT3G2_EQCMD_LIMITS = 2


def _speed_reference_expr(
        pelec: Expr,
        pmn: Var,
        w_min: Var,
        w_20: Var,
        w_40: Var,
        w_60: Var,
        w_100: Var,
        p_min: Var,
) -> Expr:
    """Build the piecewise-linear speed-deviation reference ``Speed(PELEC)``.

    :param pelec: Measured electrical active power in p.u.
    :param pmn: Minimum power breakpoint in p.u.
    :param w_min: Shaft speed at ``PMN``.
    :param w_20: Shaft speed at 20% rated power.
    :param w_40: Shaft speed at 40% rated power.
    :param w_60: Shaft speed at 60% rated power.
    :param w_100: Shaft speed at ``Pmin`` (100% speed).
    :param p_min: Minimum power for operating at ``wP100`` speed.
    :return: Reference speed deviation ``omega_ref - 1`` in p.u.
    """
    k1: Expr = (w_20 - w_min) / (Const(0.2) - pmn)
    k2: Expr = (w_40 - w_20) / Const(0.2)
    k3: Expr = (w_60 - w_40) / Const(0.2)
    k4: Expr = (w_100 - w_60) / (p_min - Const(0.6))

    # Saturated increments keep the curve continuous at every breakpoint,
    # including when the symbolic step function is zero at its origin.
    speed_pu: Expr = (
        w_min
        + k1 * sym.hard_sat(pelec - pmn, Const(0.0), Const(0.2) - pmn)
        + k2 * sym.hard_sat(pelec - Const(0.2), Const(0.0), Const(0.2))
        + k3 * sym.hard_sat(pelec - Const(0.4), Const(0.0), Const(0.2))
        + k4 * sym.hard_sat(pelec - Const(0.6), Const(0.0), p_min - Const(0.6))
    )
    return speed_pu - Const(1.0)


def build_wt3e1_template(
        vf: VarFactory,
        name: str | None = None,
        VARFLG: Wt3e1VarFlag | int = Wt3e1VarFlag.REACTIVE_POWER_CONTROL,
        VLRFLG: Wt3e1VlrFlag | int = Wt3e1VlrFlag.WT3G1_EQCMD_LIMITS,
        Tfv: float = 0.15,
        Kpv: float = 18.0,
        KIV: float = 5.0,
        Xc: float = 0.0,
        TFP: float = 0.05,
        Kpp: float = 3.0,
        KIP: float = 0.6,
        PMX: float = 1.12,
        PMN: float = 0.10,
        QMX: float = 0.296,
        QMN: float = -0.436,
        IPMAX: float = 1.10,
        TRV: float = 0.05,
        RPMX: float = 0.45,
        RPMN: float = -0.45,
        T_Power: float = 5.0,
        Kqi: float = 0.05,
        VMINCL: float = 0.90,
        VMAXCL: float = 1.20,
        Kqv: float = 40.0,
        XIQmin: float = -0.50,
        XIQmax: float = 0.40,
        Tv: float = 0.05,
        Tp: float = 0.05,
        Fn: float = 1.0,
        wPmin: float = 0.69,
        wP20: float = 0.78,
        wP40: float = 0.98,
        wP60: float = 1.12,
        Pmin: float = 0.74,
        wP100: float = 1.20,
        Vref: float = 1.0,
        v0: float = 1.0,
        p0: float = 0.5,
        q0: float = 0.0,
        integral_voltage_control: bool = False,
        corrected_bypass: bool = False,
        remote_voltage: bool = False,
) -> RmsModelTemplate:
    """Build the ``Wind.PSSE.WT3G.WT3E1`` electrical control template.

    Implements the active power/torque PI controller with speed-power lookup
    and rate/power limits, the reactive power/voltage PI controller (with
    constant-Q, reactive-power, and constant-PF modes via ``VARFLG``), and
    the terminal voltage limiter loop (controlled via ``VLRFLG``).

    Note: ``WT3E1.Speed`` contains a typo in its second branch
    (``x > Pmin and x <= 0.2``); this realization uses the intended
    ``x > PMN and x <= 0.2`` so the speed-power curve is continuous.
    The torque PI integrator also blocks outward motion at the power-order
    limits; this adds the documented takeover behavior absent in that source.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param VARFLG: Reactive control mode (-1=PF, 0=Const Q, 1=Q control).
    :param VLRFLG: Terminal voltage control mode (0=Bypass, 1=WT3G1, 2=WT3G2).
    :param Tfv: Filter time constant in voltage regulator in s.
    :param Kpv: Proportional gain in voltage regulator in p.u.
    :param KIV: Integrator gain in voltage regulator.
    :param Xc: Line drop compensation reactance in p.u.
    :param TFP: Filter time constant in torque regulator in s.
    :param Kpp: Proportional gain in torque regulator in p.u.
    :param KIP: Integrator gain in torque regulator.
    :param PMX: Maximum active power limit in torque regulator in p.u.
    :param PMN: Minimum active power limit in torque regulator in p.u.
    :param QMX: Maximum reactive power limit in voltage regulator in p.u.
    :param QMN: Minimum reactive power limit in voltage regulator in p.u.
    :param IPMAX: Maximum active current limit in p.u.
    :param TRV: Voltage sensor lag time constant in s.
    :param RPMX: Maximum power order derivative in p.u./s.
    :param RPMN: Minimum power order derivative in p.u./s.
    :param T_Power: Power filter time constant in s.
    :param Kqi: Mvar/Voltage integrator gain.
    :param VMINCL: Minimum voltage limit in p.u.
    :param VMAXCL: Maximum voltage limit in p.u.
    :param Kqv: Voltage/Mvar integrator gain.
    :param XIQmin: Minimum ``WEQCMD`` offset (lower bound ``XIQmin - 1``).
    :param XIQmax: Maximum ``WEQCMD`` offset (upper bound ``1 + XIQmax``).
    :param Tv: Lag time constant in WindVar controller in s.
    :param Tp: Active power filter time constant in fast PF controller in s.
    :param Fn: Fraction of online wind turbines.
    :param wPmin: Shaft speed at ``PMN`` in p.u.
    :param wP20: Shaft speed at 20% rated power in p.u.
    :param wP40: Shaft speed at 40% rated power in p.u.
    :param wP60: Shaft speed at 60% rated power in p.u.
    :param Pmin: Minimum power for operating at ``wP100`` speed in p.u.
    :param wP100: Shaft speed at 100% rated power in p.u.
    :param Vref: Remote bus reference voltage in p.u.
    :param v0: Initial terminal voltage magnitude in p.u.
    :param p0: Initial active power in p.u.
    :param q0: Initial reactive power in p.u.
    :param integral_voltage_control: Use the integral voltage-control branch.
    :param corrected_bypass: Route the reactive voltage reference directly to the generator in bypass mode.
    :param remote_voltage: Expose a distinct regulated-bus voltage input.
    :return: Seven-input, three-output electrical controller template.
    :raises ValueError: Invalid mode flags, nonfinite values, or inconsistent bounds.
    """
    var_mode: Wt3e1VarFlag = Wt3e1VarFlag(VARFLG)
    vlr_mode: Wt3e1VlrFlag = Wt3e1VlrFlag(VLRFLG)
    scalar_values: tuple[float, ...] = (
        Tfv, Kpv, KIV, Xc, TFP, Kpp, KIP, PMX, PMN, QMX, QMN, IPMAX,
        TRV, RPMX, RPMN, T_Power, Kqi, VMINCL, VMAXCL, Kqv, XIQmin, XIQmax,
        Tv, Tp, Fn, wPmin, wP20, wP40, wP60, Pmin, wP100, Vref, v0, p0, q0,
    )
    if (not isinstance(integral_voltage_control, bool) or not isinstance(corrected_bypass, bool)
            or not isinstance(remote_voltage, bool)):
        raise ValueError("WT3E1 voltage-control modes must be boolean")
    elif not all(math.isfinite(value) for value in scalar_values):
        raise ValueError("WT3E1 parameters must be finite")
    elif min(Tfv, TFP, TRV, T_Power, Tv, Tp) < 0.0:
        raise ValueError("WT3E1 time constants must be nonnegative")
    elif Fn <= 0.0 or v0 <= 0.0:
        raise ValueError("WT3E1 requires positive Fn and v0")
    elif PMN > PMX or QMN > QMX or RPMN > RPMX or VMINCL > VMAXCL or (XIQmin - 1.0) > (1.0 + XIQmax):
        raise ValueError("WT3E1 lower limits must not exceed upper limits")
    elif PMN >= 0.2 or Pmin <= 0.6:
        raise ValueError("WT3E1 speed-power breakpoints require PMN < 0.2 and Pmin > 0.6")
    else:
        pass

    label: str = "WT3E1" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    tfv_v: Var = c.parameter("Tfv", Tfv)
    kpv_v: Var = c.parameter("Kpv", Kpv)
    kiv_v: Var = c.parameter("KIV", KIV)
    xc_v: Var = c.parameter("Xc", Xc)
    tfp_v: Var = c.parameter("TFP", TFP)
    kpp_v: Var = c.parameter("Kpp", Kpp)
    kip_v: Var = c.parameter("KIP", KIP)
    pmx_v: Var = c.parameter("PMX", PMX)
    pmn_v: Var = c.parameter("PMN", PMN)
    qmx_v: Var = c.parameter("QMX", QMX)
    qmn_v: Var = c.parameter("QMN", QMN)
    ipmax_v: Var = c.parameter("IPMAX", IPMAX)
    trv_v: Var = c.parameter("TRV", TRV)
    rpmx_v: Var = c.parameter("RPMX", RPMX)
    rpmn_v: Var = c.parameter("RPMN", RPMN)
    t_power_v: Var = c.parameter("T_Power", T_Power)
    kqi_v: Var = c.parameter("Kqi", Kqi)
    vmincl_v: Var = c.parameter("VMINCL", VMINCL)
    vmaxcl_v: Var = c.parameter("VMAXCL", VMAXCL)
    kqv_v: Var = c.parameter("Kqv", Kqv)
    xiqmin_v: Var = c.parameter("XIQmin", XIQmin)
    xiqmax_v: Var = c.parameter("XIQmax", XIQmax)
    tv_v: Var = c.parameter("Tv", Tv)
    tp_v: Var = c.parameter("Tp", Tp)
    fn_v: Var = c.parameter("Fn", Fn)
    wpmin_v: Var = c.parameter("wPmin", wPmin)
    wp20_v: Var = c.parameter("wP20", wP20)
    wp40_v: Var = c.parameter("wP40", wP40)
    wp60_v: Var = c.parameter("wP60", wP60)
    pmin_v: Var = c.parameter("Pmin", Pmin)
    wp100_v: Var = c.parameter("wP100", wP100)
    vref_v: Var = c.parameter("Vref", Vref)
    v0_v: Var = c.parameter("v0", v0)
    p0_v: Var = c.parameter("p0", p0)
    q0_v: Var = c.parameter("q0", q0)
    integral_mode_v: Var = c.parameter("IntegralVoltageControl", float(integral_voltage_control))

    # Declare open input ports with equilibrium seeds.
    pelec_in: Var = c.input("PELEC", p0_v)
    vterm_in: Var = c.input("VTERM", v0_v)
    qelec_in: Var = c.input("Qelec", q0_v)
    iterm_in: Var = c.input("ITERM", sym.sqrt(p0_v * p0_v + q0_v * q0_v) / v0_v)
    weqcmd0_in: Var = c.input("WEQCMD0", Const(0.0))
    wipcmd0_in: Var = c.input("WIPCMD0", p0_v / v0_v)

    sp0_expr: Expr = _speed_reference_expr(
        pelec_in, pmn_v, wpmin_v, wp20_v, wp40_v, wp60_v, wp100_v, pmin_v,
    )
    speed_in: Var = c.input("SPEED", sp0_expr)
    regulated_voltage: Var = c.input("VREG", v0_v) if remote_voltage else vterm_in

    # 1. Fast Power Factor controller (pf_Controller1).
    pfa_ref: Expr = sym.atan2(q0_v, p0_v)
    k0_pf: Var = c.lag("K0_PF", pelec_in, tp_v, Tp, pelec_in)
    q_ref_pf: Var = c.algebraic("Q_REF_PF", sym.tan(pfa_ref) * k0_pf, sym.tan(pfa_ref) * k0_pf)

    # 2. Reactive Power Control (reactivePowerControl).
    v_comp: Expr = regulated_voltage - xc_v * iterm_in
    k4_lag: Var = c.lag("K4", v_comp, trv_v, TRV, v_comp)
    v_err_scaled: Expr = (vref_v - k4_lag) / fn_v
    k1_lag: Var
    if integral_voltage_control:
        k1_lag = vf.add_var("K1_" + label)
        c.differential(k1_lag, kiv_v * v_err_scaled, q0_v)
    else:
        k10_lag: Var = c.lag("K10", v_err_scaled, tv_v, Tv, v_err_scaled)
        k1_lag = c.lag("K1", kiv_v * k10_lag, tv_v, Tv, kiv_v * k10_lag)
    k8_lag: Var = c.lag("K8", kpv_v * v_err_scaled, tv_v, Tv, kpv_v * v_err_scaled)
    q_ord_lim: Expr = sym.hard_sat(k1_lag + k8_lag, qmn_v, qmx_v)
    q_ord_rpc: Var = c.lag("Q_ord_RPC", q_ord_lim, tfv_v, Tfv, q_ord_lim)

    # 3. VARFLG selection and inner voltage loop (Qord, K6, Vcl, K7, WEQCMD).
    q_ord_sel: Expr
    if var_mode == Wt3e1VarFlag.REACTIVE_POWER_CONTROL:
        q_ord_sel = q_ord_rpc
    elif var_mode == Wt3e1VarFlag.CONSTANT_PF:
        q_ord_sel = q_ref_pf
    else:
        q_ord_sel = q0_v

    q_ord: Var = c.algebraic("Qord", sym.hard_sat(q_ord_sel, qmn_v, qmx_v), sym.hard_sat(q_ord_sel, qmn_v, qmx_v))
    q_feedback: Expr = q_ord - qelec_in
    k6_state: Var = vf.add_var(name="K6_" + label)
    k6_init: Expr
    if corrected_bypass and vlr_mode == Wt3e1VlrFlag.BYPASS_V_CONTROL:
        k6_init = weqcmd0_in
    else:
        k6_init = sym.hard_sat(vterm_in, vmincl_v, vmaxcl_v)
    c.differential(k6_state, kqi_v * q_feedback, k6_init, vmincl_v, vmaxcl_v)

    vcl_var: Var = c.algebraic("Vcl", k6_state - vterm_in, k6_state - vterm_in)
    weqcmd_expr: Expr
    if vlr_mode == Wt3e1VlrFlag.BYPASS_V_CONTROL and corrected_bypass:
        weqcmd_expr = k6_state
    else:
        k7_state: Var = vf.add_var(name="K7_" + label)
        k7_min: Expr = xiqmin_v - Const(1.0)
        k7_max: Expr = Const(1.0) + xiqmax_v
        c.differential(k7_state, kqv_v * vcl_var, weqcmd0_in, k7_min, k7_max)
        if vlr_mode != Wt3e1VlrFlag.BYPASS_V_CONTROL:
            weqcmd_expr = k7_state
        else:
            weqcmd_expr = vcl_var
    weqcmd_out: Var = c.algebraic("WEQCMD", weqcmd_expr, weqcmd_expr)

    # 4. Active Power Control (activePowerControl).
    wndsp_1: Var = c.algebraic("WNDSP_1", sp0_expr, sp0_expr)
    k5_lag: Var = c.lag("K5", wndsp_1, t_power_v, T_Power, wndsp_1)
    speed_err: Expr = speed_in - k5_lag

    k3_state: Var = vf.add_var(name="K3_" + label)
    k2_init: Expr = sym.hard_sat(wipcmd0_in * vterm_in, pmn_v, pmx_v)
    k3_init: Expr = k2_init / (speed_in + Const(1.0))
    torque_cmd: Expr = (speed_in + Const(1.0)) * (k3_state + kpp_v * speed_err)
    k2_state: Var = vf.add_var(name="K2_" + label)
    if TFP == 0.0:
        wpcmnd_out: Var = c.algebraic("WPCMND", sym.hard_sat(torque_cmd, pmn_v, pmx_v), k2_init)
        c.differential(k3_state, anti_windup_state_derivative(wpcmnd_out, kip_v * speed_err, pmn_v, pmx_v), k3_init)
    else:
        c.differential(k3_state, anti_windup_state_derivative(k2_state, kip_v * speed_err, pmn_v, pmx_v), k3_init)
        rate_cmd: Expr = sym.hard_sat(torque_cmd - k2_state, rpmn_v, rpmx_v)
        c.differential(k2_state, rate_cmd / tfp_v, k2_init, pmn_v, pmx_v)
        wpcmnd_out = c.algebraic("WPCMND", k2_state, k2_state)

    vterm_floor: Expr = sym.max(vterm_in, Const(0.01))
    wipcmd_expr: Expr = sym.min(wpcmnd_out / vterm_floor, ipmax_v)
    wipcmd_out: Var = c.algebraic("WIPCMD", wipcmd_expr, wipcmd_expr)

    return c.finish(
        (wipcmd_out, weqcmd_out, wpcmnd_out),
        "OpenIPSL Wind.PSSE.WT3G.WT3E1 electrical control for Type 3 wind generator",
    )
