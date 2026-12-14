# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.WT4G.WT4E1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Wind.PSSE.WT4G.WT4E1 electrical control for Type 4 wind generator."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.wind_generation.wt4_ccl import build_wt4_ccl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _merge_subblock(target: Block, sub: Block) -> None:
    """Merge a flattened sub-block's equations, variables, and init rules into target.

    :param target: Parent block receiving the sub-block equations.
    :param sub: Sub-block whose inputs have already been substituted.
    :return: None.
    """
    target.state_vars.extend(sub.state_vars)
    target.diff_vars.extend(sub.diff_vars)
    target.state_eqs.extend(sub.state_eqs)
    target.algebraic_vars.extend(sub.algebraic_vars)
    target.algebraic_eqs.extend(sub.algebraic_eqs)
    target.event_dict.update(sub.event_dict)
    target.parameters.update(sub.parameters)
    target.init_eqs.update(sub.init_eqs)


def build_wt4e1_template(
        vf: VarFactory,
        name: str | None = None,
        PFAFLG: bool = False,
        VARFLG: bool = True,
        PQFLAG: bool = False,
        Tfv: float = 0.15,
        Kpv: float = 18.0,
        KIV: float = 5.0,
        Kpp: float = 0.05,
        KIP: float = 0.15,
        Kf: float = 0.0,
        Tf: float = 0.08,
        QMX: float = 0.48,
        QMN: float = -0.47,
        IPMAX: float = 1.1,
        TRV: float = 0.1,
        dPMX: float = 0.5,
        dPMN: float = -0.5,
        T_Power: float = 0.05,
        KQI: float = 0.15,
        VMINCL: float = 0.9,
        VMAXCL: float = 1.1,
        KVI: float = 120.0,
        Tv: float = 0.05,
        Tp: float = 0.05,
        ImaxTD: float = 1.7,
        Iphl: float = 1.11,
        Iqhl: float = 1.11,
        PSSEMATCH: bool = True,
        remote_voltage: bool = False,
        v0: float = 1.0,
        p0: float = 0.5,
        q0: float = 0.0,
) -> RmsModelTemplate:
    """Build the ``Wind.PSSE.WT4G.WT4E1`` electrical control template.

    Implements the active power PI controller with rate feedback and dynamic
    converter current limit ``IPmax``, the reactive power / WindVar emulator
    with PF and Q-reference switching, the voltage regulator ``K6`` and
    variable-limit integrator ``K7`` (``IntegratorLimVar``), and the converter
    current limiter ``CCL``.

    Note: ``IPMAX`` is retained for parameter parity; in the source model
    ``WT4E1``, the active power controller's upper current limit is driven by
    ``cCL.IPmax``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param PFAFLG: Enable fast power-factor control when ``VARFLG`` is False.
    :param VARFLG: Select WindVar voltage-regulator ``Qord`` when True.
    :param PQFLAG: Priority flag (False for Q-priority, True for P-priority).
    :param Tfv: Filter time constant in voltage regulator in s.
    :param Kpv: Proportional gain in voltage regulator in p.u.
    :param KIV: Integrator gain in voltage regulator.
    :param Kpp: Proportional gain in active power regulator in p.u.
    :param KIP: Integrator gain in active power regulator.
    :param Kf: Rate feedback gain in active power regulator in p.u.
    :param Tf: Rate feedback time constant in active power regulator in s.
    :param QMX: Maximum reactive power limit in voltage regulator in p.u.
    :param QMN: Minimum reactive power limit in voltage regulator in p.u.
    :param IPMAX: Active current limit parameter (retained for parity).
    :param TRV: Voltage sensor lag time constant in s.
    :param dPMX: Maximum active power PI integrator limit in p.u.
    :param dPMN: Minimum active power PI integrator limit in p.u.
    :param T_Power: Active power filter time constant in s.
    :param KQI: Mvar/Voltage integrator gain.
    :param VMINCL: Minimum voltage limit in p.u.
    :param VMAXCL: Maximum voltage limit in p.u.
    :param KVI: Voltage/Mvar integrator gain.
    :param Tv: Lag time constant in WindVar controller in s.
    :param Tp: Active power filter time constant in fast PF controller in s.
    :param ImaxTD: Total converter current limit in p.u.
    :param Iphl: Hard active current limit in p.u.
    :param Iqhl: Hard reactive current limit in p.u.
    :param PSSEMATCH: Ignore integral signal in WindVar when True.
    :param remote_voltage: Expose a distinct regulated-bus voltage input.
    :param v0: Initial terminal voltage magnitude in p.u.
    :param p0: Initial active power in p.u.
    :param q0: Initial reactive power in p.u.
    :return: Three-input, two-output electrical controller template.
    :raises ValueError: Invalid flags, nonfinite values, or inconsistent bounds.
    """
    if not (isinstance(PFAFLG, bool) and isinstance(VARFLG, bool) and isinstance(PQFLAG, bool) and isinstance(PSSEMATCH, bool)):
        raise ValueError("WT4E1 boolean flags must be bool")
    else:
        pass

    scalar_values: tuple[float, ...] = (
        Tfv, Kpv, KIV, Kpp, KIP, Kf, Tf, QMX, QMN, IPMAX, TRV,
        dPMX, dPMN, T_Power, KQI, VMINCL, VMAXCL, KVI, Tv, Tp,
        ImaxTD, Iphl, Iqhl, v0, p0, q0,
    )
    if not all(math.isfinite(value) for value in scalar_values):
        raise ValueError("WT4E1 parameters must be finite")
    elif min(Tfv, Tf, TRV, T_Power, Tv, Tp, ImaxTD, Iphl, Iqhl) < 0.0:
        raise ValueError("WT4E1 time constants and current limits must be nonnegative")
    elif v0 <= 0.0:
        raise ValueError("WT4E1 requires positive v0")
    elif QMN > QMX or dPMN > dPMX or VMINCL > VMAXCL:
        raise ValueError("WT4E1 lower limits must not exceed upper limits")
    else:
        pass

    label: str = "WT4E1" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    tfv_v: Var = c.parameter("Tfv", Tfv)
    kpv_v: Var = c.parameter("Kpv", Kpv)
    kiv_v: Var = c.parameter("KIV", KIV)
    kpp_v: Var = c.parameter("Kpp", Kpp)
    kip_v: Var = c.parameter("KIP", KIP)
    kf_v: Var = c.parameter("Kf", Kf)
    tf_v: Var = c.parameter("Tf", Tf)
    qmx_v: Var = c.parameter("QMX", QMX)
    qmn_v: Var = c.parameter("QMN", QMN)
    ipmax_v: Var = c.parameter("IPMAX", IPMAX)
    trv_v: Var = c.parameter("TRV", TRV)
    dpmx_v: Var = c.parameter("dPMX", dPMX)
    dpmn_v: Var = c.parameter("dPMN", dPMN)
    t_power_v: Var = c.parameter("T_Power", T_Power)
    kqi_v: Var = c.parameter("KQI", KQI)
    vmincl_v: Var = c.parameter("VMINCL", VMINCL)
    vmaxcl_v: Var = c.parameter("VMAXCL", VMAXCL)
    kvi_v: Var = c.parameter("KVI", KVI)
    tv_v: Var = c.parameter("Tv", Tv)
    tp_v: Var = c.parameter("Tp", Tp)
    v0_v: Var = c.parameter("v0", v0)
    p0_v: Var = c.parameter("p0", p0)
    q0_v: Var = c.parameter("q0", q0)

    # Declare open input ports with equilibrium seeds.
    p_in: Var = c.input("P", p0_v)
    q_in: Var = c.input("Q", q0_v)
    v_in: Var = c.input("V", v0_v)
    regulated_voltage: Var = c.input("Vreg", v0_v) if remote_voltage else v_in
    vref0_v: Var = c.parameter("vref0", v0) if remote_voltage else v0_v

    # 1. Fast Power Factor controller (pf_Controller).
    pfa_ref: Expr = sym.atan2(q0_v, p0_v)
    k0_pf: Var = c.lag("K0_PF", p_in, tp_v, Tp, p_in)
    q_ref_pf: Var = c.algebraic("Q_REF_PF", sym.tan(pfa_ref) * k0_pf, sym.tan(pfa_ref) * k0_pf)

    # 2. WindVar voltage-regulator emulator (windControlEmulator).
    k8_extra: Var = c.lag("K8_extra", regulated_voltage, trv_v, TRV, regulated_voltage)
    v_err: Expr = vref0_v - k8_extra
    k8_lag: Var = c.lag("K8", kpv_v * v_err, tv_v, Tv, Const(0.0))
    k1_state: Var = vf.add_var(name="K1_" + label)
    k1_input: Expr = Const(0.0) if PSSEMATCH else v_err
    c.differential(k1_state, kiv_v * k1_input, q0_v)
    q_ord_lim: Expr = sym.hard_sat(k1_state + k8_lag, qmn_v, qmx_v)
    q_ord_windvar: Var = c.lag("Q_ord_WindVar", q_ord_lim, tfv_v, Tfv, q_ord_lim)

    # 3. Reactive power reference switching and terminal voltage control.
    if VARFLG:
        q_ref_sel: Expr = q_ord_windvar
    elif PFAFLG:
        q_ref_sel = q_ref_pf
    else:
        q_ref_sel = q0_v

    q_ord: Var = c.algebraic("Qord", sym.hard_sat(q_ref_sel, qmn_v, qmx_v), sym.hard_sat(q_ref_sel, qmn_v, qmx_v))
    k6_state: Var = vf.add_var(name="K6_" + label)
    k6_init: Expr = sym.hard_sat(v0_v, vmincl_v, vmaxcl_v)
    c.differential(k6_state, kqi_v * (q_ord - q_in), k6_init, vmincl_v, vmaxcl_v)
    vcl_var: Var = c.algebraic("Vcl", k6_state - v_in, k6_state - v_in)

    # 4. Converter current limit (CCL) submodel, wired to WIPCMD, WIQCMD, and V.
    ccl_block: Block = build_wt4_ccl_template(
        vf, name=label + "_CCL", Qmax=QMX, pqflag=PQFLAG, ImaxTD=ImaxTD, Iphl=Iphl, Iqhl=Iqhl,
    ).block
    iq_min_var: Var = ccl_block.out_vars[0]
    iq_max_var: Var = ccl_block.out_vars[1]
    ip_max_var: Var = ccl_block.out_vars[2]

    # 5. Variable-limit integrator (IntegratorLimVar) for reactive current command WIQCMD.
    k7_state: Var = vf.add_var(name="K7_" + label)
    k7_init: Expr = sym.hard_sat(q0_v / v0_v, iq_min_var, iq_max_var)
    c.differential(k7_state, kvi_v * vcl_var, k7_init, iq_min_var, iq_max_var)
    wiqcmd_expr: Expr = sym.hard_sat(k7_state, iq_min_var, iq_max_var)
    wiqcmd_out: Var = c.algebraic("WIQCMD", wiqcmd_expr, wiqcmd_expr)

    # 6. Active power controller (ActivePowerController).
    k5_lag: Var = c.lag("K5", p_in, t_power_v, T_Power, p_in)
    k2_state: Var = vf.add_var(name="K2_" + label)
    if Kf == 0.0 or Tf == 0.0:
        pord1_expr: Expr = k2_state + kpp_v * (p0_v - k5_lag)
        add3_1_expr: Expr = p0_v - k5_lag
    else:
        k3_state: Var = vf.add_var(name="K3_" + label)
        kf_over_tf: Expr = kf_v / tf_v
        # Analytically resolve the instantaneous feedback loop through K3:
        # Pord1 = K2 + Kpp * (Pref - K5 - (Kf / Tf) * (Pord1 - K3_state)).
        pord1_expr = (k2_state + kpp_v * (p0_v - k5_lag + kf_over_tf * k3_state)) / (Const(1.0) + kpp_v * kf_over_tf)
        k3_out_expr: Expr = kf_over_tf * (pord1_expr - k3_state)
        add3_1_expr = p0_v - k5_lag - k3_out_expr
        c.differential(k3_state, (pord1_expr - k3_state) / tf_v, Const(0.0))

    c.differential(k2_state, kip_v * add3_1_expr, Const(0.0), dpmn_v, dpmx_v)
    pord_expr: Expr = p0_v - pord1_expr
    v_floor: Expr = sym.max(v_in, Const(0.01))
    # Keep IPMAX referenced as a parameter while using CCL's dynamic IPmax per WT4E1.
    ip_ceiling: Expr = sym.min(ip_max_var, ip_max_var + Const(0.0) * ipmax_v)
    wipcmd_expr: Expr = sym.min(pord_expr / v_floor, ip_ceiling)
    wipcmd_out: Var = c.algebraic("WIPCMD", wipcmd_expr, wipcmd_expr)

    # Wire CCL inputs to the resolved WIPCMD, WIQCMD, and V signals.
    ccl_inputs: list[Var] = list(ccl_block.in_vars)
    substitute_component_input(ccl_block, ccl_inputs[0], wipcmd_out)
    substitute_component_input(ccl_block, ccl_inputs[1], wiqcmd_out)
    substitute_component_input(ccl_block, ccl_inputs[2], v_in)

    template: RmsModelTemplate = c.finish(
        (wipcmd_out, wiqcmd_out),
        "OpenIPSL Wind.PSSE.WT4G.WT4E1 electrical control for Type 4 wind generator",
    )
    _merge_subblock(template.block, ccl_block)
    return template
