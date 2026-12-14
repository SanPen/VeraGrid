# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.PSSE.SVC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSS/E SVC static var compensator RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_svc_template(
    vf: VarFactory,
    name: str | None = None,
    Vref: float = 1.0,
    Bref: float = 0.0,
    K: float = 150.0,
    T1: float = 0.0,
    T2: float = 0.0,
    T3: float = 0.0,
    T4: float = 0.0,
    T5: float = 0.03,
    Vmax: float = 1.0,
    Vmin: float = -1.0,
    Vov: float = 0.5,
    Sbase: float = 100.0e6,
    OtherSignals: float = 0.0,
    var_C: float = 100.0e6,
    var_R: float = -50.0e6,
) -> RmsModelTemplate:
    """Build the PSS/E ``SVC`` static var compensator RMS template.

    Reproduces ``Electrical.Banks.PSSE.SVC``: the terminal voltage
    error ``Verr = Vref - |V|`` is combined with ``Bref`` and ``OtherSignals``
    as ``Verr - Bref - OtherSignals``, passed through two lead-lag stages, a
    static limiter ``[Vmin, Vmax]``, and a non-windup thyristor bridge lag
    ``1/(1 + s*T5)``. A three-way override relay selects ``var_C`` when
    ``Verr > Vov``, ``var_R`` when ``Verr < -Vov``, and the lag output
    otherwise. Note: in ``SVC.mo``, ``outMin=var_C`` and
    ``outMax=var_R`` are swapped relative to their default signs
    (``var_C=+100e6, var_R=-50e6``); this implementation orders the lag bounds
    as ``[min(var_C, var_R), max(var_C, var_R)]`` so the physical capability
    range is enforced cleanly.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``SVC``.
    :param Vref: Reference voltage magnitude in per unit.
    :param Bref: Reference susceptance bias in per unit.
    :param K: Steady-state regulator gain.
    :param T1: First lead time constant in seconds.
    :param T2: Second lead time constant in seconds.
    :param T3: First lag time constant in seconds.
    :param T4: Second lag time constant in seconds.
    :param T5: Thyristor bridge lag time constant in seconds.
    :param Vmax: Upper intermediate limiter bound.
    :param Vmin: Lower intermediate limiter bound.
    :param Vov: Override voltage threshold in per unit.
    :param Sbase: System apparent-power base in VA.
    :param OtherSignals: Supplementary input signal.
    :param var_C: Capacitive reactive power limit in var.
    :param var_R: Inductive reactive power limit in var.
    :return: Configured SVC RMS model template.
    :raises ValueError: Invalid or nonfinite parameters or improper lead-lag times.
    """
    all_values: tuple[float, ...] = (
        Vref, Bref, K, T1, T2, T3, T4, T5, Vmax, Vmin, Vov, Sbase, OtherSignals, var_C, var_R
    )
    if not all(math.isfinite(val) for val in all_values):
        raise ValueError("SVC parameters must be finite")
    elif Sbase <= 0.0 or Vov < 0.0 or Vmin > Vmax:
        raise ValueError("SVC requires positive Sbase, nonnegative Vov, and Vmin <= Vmax")
    elif min(T1, T2, T3, T4, T5) < 0.0:
        raise ValueError("SVC time constants must be nonnegative")
    elif T3 == 0.0 and T1 != 0.0:
        raise ValueError("SVC requires T3 > 0 when T1 > 0")
    elif T4 == 0.0 and T2 != 0.0:
        raise ValueError("SVC requires T4 > 0 when T2 > 0")
    else:
        pass

    instance_name: str = "SVC" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    vref_var: Var = c.parameter("Vref", Vref)
    bref_var: Var = c.parameter("Bref", Bref)
    k_var: Var = c.parameter("K", K)
    t1_var: Var = c.parameter("T1", T1)
    t2_var: Var = c.parameter("T2", T2)
    t3_var: Var = c.parameter("T3", T3)
    t4_var: Var = c.parameter("T4", T4)
    t5_var: Var = c.parameter("T5", T5)
    vmax_var: Var = c.parameter("Vmax", Vmax)
    vmin_var: Var = c.parameter("Vmin", Vmin)
    vov_var: Var = c.parameter("Vov", Vov)
    sbase_var: Var = c.parameter("Sbase", Sbase)
    other_var: Var = c.parameter("OtherSignals", OtherSignals)
    var_c_var: Var = c.parameter("var_C", var_C)
    var_r_var: Var = c.parameter("var_R", var_R)

    # Network bus voltage phasor inputs.
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    c.block.in_vars.append(vr)
    c.block.in_vars.append(vi)
    c.block.init_eqs[vr] = Const(1.0)
    c.block.init_eqs[vi] = Const(0.0)

    # Terminal voltage magnitude and voltage error.
    v_sq: Expr = vr ** 2 + vi ** 2
    v_mag: Var = c.algebraic("V", sym.sqrt(v_sq), sym.sqrt(v_sq))
    verr: Var = c.algebraic("Verr", vref_var - v_mag, vref_var - v_mag)

    # Cascaded lead-lag stages, static limiter, and thyristor bridge lag.
    u_ctrl: Expr = verr - bref_var - other_var
    ll_init: Expr = k_var * u_ctrl
    ll1: Var = c.lead_lag("LeadLag1", k_var * u_ctrl, t1_var, t3_var, T1, T3, ll_init)
    ll2: Var = c.lead_lag("LeadLag2", ll1, t2_var, t4_var, T2, T4, ll_init)
    lim_init: Expr = sym.hard_sat(ll_init, vmin_var, vmax_var)
    limited: Var = c.algebraic("Limiter", sym.hard_sat(ll2, vmin_var, vmax_var), lim_init)

    q_min: Expr = sym.min(var_c_var, var_r_var)
    q_max: Expr = sym.max(var_c_var, var_r_var)
    lag_init: Expr = sym.hard_sat(lim_init, q_min, q_max)
    lag_out: Var = c.lag("ThyristorLag", limited, t5_var, T5, lag_init, lower=q_min, upper=q_max)

    # Three-way override relay (Relay3): capacitive override if Verr > Vov, inductive if Verr < -Vov.
    over_cap: Expr = sym.heaviside(verr - vov_var)
    over_ind: Expr = sym.heaviside(-vov_var - verr)
    normal: Expr = Const(1.0) - over_cap - over_ind
    q_relay_expr: Expr = over_cap * var_c_var + over_ind * var_r_var + normal * lag_out
    q_relay_init: Expr = over_cap * var_c_var + over_ind * var_r_var + normal * lag_init
    q_relay: Var = c.algebraic("RelayQ", q_relay_expr, q_relay_init)

    # Per-unit reactive power produced by the shunt and injected bus currents.
    q_pu: Var = c.algebraic("Q", q_relay / sbase_var, q_relay_init / sbase_var)
    ir: Var = c.algebraic("Ir", (q_pu / v_sq) * vi, (q_pu / v_sq) * vi)
    ii: Var = c.algebraic("Ii", -(q_pu / v_sq) * vr, -(q_pu / v_sq) * vr)

    c.block.external_mapping[VarPowerFlowReferenceType.Vr] = vr
    c.block.external_mapping[VarPowerFlowReferenceType.Vi] = vi
    c.block.external_mapping[VarPowerFlowReferenceType.Ir] = ir
    c.block.external_mapping[VarPowerFlowReferenceType.Ii] = ii

    template: RmsModelTemplate = c.finish(
        (q_pu, ir, ii), "OpenIPSL PSS/E SVC static var compensator"
    )
    template.tpe = DeviceType.ShuntDevice
    return template
