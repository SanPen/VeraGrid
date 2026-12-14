# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TCSC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Thyristor Controlled Series Compensator (TCSC) RMS template.

The non-guarded lag resets its wound-up state at the first accepted step
after reversal. Event localization within a step is not yet available.
"""
from __future__ import annotations

from enum import Enum
import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.common.simple_lag import add_lag_recovery
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class TcscControlType(Enum):
    """Control mode of the PSAT TCSC (``Types.Ctrl``)."""

    ALPHA = 1
    XTCSC = 2


def susceptance(alpha: float, x_l: float, x_c: float) -> tuple[float, float]:
    """Compute firing-angle TCSC susceptance and its derivative (PSAT ``balpha.m``).

    :param alpha: Thyristor firing angle in radians.
    :param x_l: Inductive reactance in system pu.
    :param x_c: Capacitive reactance in system pu.
    :return: Tuple ``(b, db)`` of susceptance and derivative w.r.t. ``alpha``.
    """
    kx1: float = math.sqrt(x_c / x_l)
    kx2: float = kx1 * kx1
    kx3: float = kx2 * kx1
    kx4: float = kx3 * kx1
    c2a: float = math.cos(2.0 * alpha)
    s2a: float = math.sin(2.0 * alpha)
    caf: float = math.cos(alpha)
    saf: float = math.sin(alpha)
    ca2: float = caf * caf
    pi_val: float = math.pi

    ckf: float = math.cos(kx1 * (pi_val - alpha))
    skf: float = math.sin(kx1 * (pi_val - alpha))
    denom_b: float = x_c * (
        (
            pi_val * kx4
            - pi_val
            - 2.0 * kx4 * alpha
            + 2.0 * alpha * kx2
            - kx4 * s2a
            + kx2 * s2a
            - 4.0 * kx2 * caf * saf
        )
        * ckf
        - 4.0 * kx3 * ca2 * skf
    )
    b_val: float = pi_val * (kx4 - 2.0 * kx2 + 1.0) * ckf / denom_b

    ckf_neg: float = math.cos(kx1 * (-pi_val + alpha))
    skf_neg: float = math.sin(kx1 * (-pi_val + alpha))
    ck2: float = ckf_neg * ckf_neg
    num_db: float = (
        2.0
        * pi_val
        * (-kx4 + 2.0 * kx2 - 1.0)
        * (
            2.0 * skf_neg * skf_neg * kx1 * kx3 * ca2
            - ck2 * kx4
            + ck2 * kx2
            - ck2 * kx4 * c2a
            + ck2 * kx2 * c2a
            + 2.0 * ck2 * kx2 * saf * saf
            - 2.0 * ck2 * kx2 * ca2
            - 4.0 * ckf_neg * kx3 * caf * skf_neg * saf
            + 2.0 * kx3 * ca2 * ck2 * kx1
        )
    )
    denom_db_inner: float = (
        ckf_neg * pi_val * kx4
        - ckf_neg * pi_val
        - 2.0 * ckf_neg * kx4 * alpha
        + 2.0 * ckf_neg * alpha * kx2
        - ckf_neg * kx4 * s2a
        + ckf_neg * kx2 * s2a
        - 4.0 * ckf_neg * kx2 * caf * saf
        + 4.0 * kx3 * ca2 * skf_neg
    )
    db_val: float = num_db / x_c / (denom_db_inner * denom_db_inner)
    return b_val, db_val


def initial_firing_angle(
    b0: float,
    x_l: float,
    x_c: float,
    tol: float = 1e-5,
) -> float:
    """Find initial firing angle matching ``b0`` as in PSAT ``TCclass/setx0.m``.

    :param b0: Target initial TCSC series susceptance in system pu.
    :param x_l: Inductive reactance in system pu.
    :param x_c: Capacitive reactance in system pu.
    :param tol: Susceptance convergence tolerance.
    :return: Initial firing angle in radians.
    """
    pi_val: float = math.pi
    alpha: float = -pi_val / 2.0
    best: float = math.inf
    b1: float = 0.0
    n_grid: int = int(math.floor(pi_val / 0.025)) + 1
    for idx in range(n_grid):
        cand: float = -pi_val / 2.0 + 0.025 * idx
        bk, _ = susceptance(cand, x_l, x_c)
        err: float = abs(bk - b0)
        if err < best:
            best = err
            alpha = cand
            b1 = bk
        else:
            pass

    iteration: int = 0
    while abs(b1 - b0) > tol and iteration <= 20:
        b1, dbk = susceptance(alpha, x_l, x_c)
        alpha = alpha - (b1 - b0) / dbk
        iteration += 1
    return alpha


def _symbolic_firing_angle_susceptance(alpha: Expr, kx: float, x_c: float) -> Expr:
    """Build symbolic susceptance expression for the firing-angle TCSC model.

    :param alpha: Symbolic firing angle variable or expression.
    :param kx: Square root of ``xC / xL``.
    :param x_c: Capacitive reactance on system base.
    :return: Symbolic series susceptance expression.
    """
    kx2: float = kx * kx
    kx3: float = kx2 * kx
    kx4: float = kx2 * kx2
    pi_val: float = math.pi
    arg: Expr = Const(kx) * (Const(pi_val) - alpha)
    cos_arg: Expr = sym.cos(arg)
    sin_arg: Expr = sym.sin(arg)
    cos_a: Expr = sym.cos(alpha)
    sin_a: Expr = sym.sin(alpha)
    sin_2a: Expr = sym.sin(Const(2.0) * alpha)

    numerator: Expr = Const(pi_val * (kx4 - 2.0 * kx2 + 1.0)) * cos_arg
    denominator: Expr = Const(x_c) * (
        Const(pi_val * kx4 - pi_val) * cos_arg
        - Const(2.0 * kx4) * alpha * cos_arg
        + Const(2.0 * kx2) * alpha * cos_arg
        - Const(kx4) * sin_2a * cos_arg
        + Const(kx2) * sin_2a * cos_arg
        - Const(4.0 * kx3) * (cos_a ** 2) * sin_arg
        - Const(4.0 * kx2) * cos_a * sin_a * cos_arg
    )
    return numerator / denominator


def build_tcsc_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    V_b: float = 400e3,
    pref: float = 0.080101913348342,
    Sn: float | None = None,
    Vn: float | None = None,
    ctrl: TcscControlType = TcscControlType.ALPHA,
    alpha_min: float = 0.7,
    alpha_max: float = 0.85,
    xTCSC_min: float = -0.05,
    xTCSC_max: float = 0.05,
    Tr: float = 0.5,
    Kp: float = 5.0,
    Ki: float = 1.0,
    useWindupGuard: bool = True,
    Kr: float = 10.0,
    x_L: float = 0.2,
    x_C: float = 0.1,
    XL: float = 0.1,
    G: float = 0.0,
    B: float = 0.0,
    xTCSC0: float = 0.0,
    alpha0: float | None = None,
    alphaTol: float = 1e-5,
) -> RmsModelTemplate:
    """Build the PSAT Thyristor Controlled Series Compensator template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System base power in VA.
    :param V_b: System base voltage in V.
    :param pref: Reference active power flow in system pu.
    :param Sn: Device apparent power rating in VA (defaults to ``S_b``).
    :param Vn: Device voltage rating in V (defaults to ``V_b``).
    :param ctrl: TCSC control mode (firing angle or reactance).
    :param alpha_min: Minimum firing angle in radians.
    :param alpha_max: Maximum firing angle in radians.
    :param xTCSC_min: Minimum reactance on device base in pu.
    :param xTCSC_max: Maximum reactance on device base in pu.
    :param Tr: Regulator lag time constant in seconds.
    :param Kp: PI controller proportional gain in pu/pu.
    :param Ki: PI controller integral gain in pu/pu.
    :param useWindupGuard: Select the directional guard or reversal-reset lag.
    :param Kr: Stabilizing POD signal gain in pu/pu.
    :param x_L: Inductive reactance on device base in pu.
    :param x_C: Capacitive reactance on device base in pu.
    :param XL: Line reactance on device base in pu.
    :param G: Shunt half conductance on system base in pu.
    :param B: Shunt half susceptance on system base in pu.
    :param xTCSC0: Initial series compensation reactance on device base in pu.
    :param alpha0: Optional initial firing angle in radians.
    :param alphaTol: Susceptance tolerance for initial firing-angle search.
    :return: Two-terminal AC branch TCSC RMS model template.
    :raises ValueError: Invalid base ratings, reactances, time constant, or limits.
    """
    sn_val: float = S_b if Sn is None else Sn
    vn_val: float = V_b if Vn is None else Vn
    numeric_values: tuple[float, ...] = (
        S_b, V_b, pref, sn_val, vn_val, alpha_min, alpha_max,
        xTCSC_min, xTCSC_max, Tr, Kp, Ki, Kr, x_L, x_C, XL, G, B,
        xTCSC0, alphaTol,
    )
    if not all(math.isfinite(value) for value in numeric_values):
        raise ValueError("TCSC parameters must be finite")
    elif S_b <= 0.0 or V_b <= 0.0 or sn_val <= 0.0 or vn_val <= 0.0:
        raise ValueError("TCSC base ratings must be positive")
    elif x_L <= 0.0 or x_C <= 0.0 or XL <= 0.0 or Tr < 0.0:
        raise ValueError("TCSC reactances must be positive and Tr nonnegative")
    elif alpha_min > alpha_max or xTCSC_min > xTCSC_max:
        raise ValueError("TCSC minimum limits must not exceed maximum limits")
    else:
        pass

    # Convert device-base reactances to system base.
    z_scale: float = (vn_val * vn_val / sn_val) * (S_b / (V_b * V_b))
    x_l_sys: float = x_L * z_scale
    x_c_sys: float = x_C * z_scale
    x_line_sys: float = XL * z_scale
    x0_sys: float = xTCSC0 * z_scale
    xmax_sys: float = xTCSC_max * z_scale
    xmin_sys: float = xTCSC_min * z_scale
    y_val: float = 1.0 / x_line_sys
    kx_val: float = math.sqrt(x_c_sys / x_l_sys)
    b0_val: float = x0_sys / x_line_sys / (x_line_sys * (1.0 - x0_sys / x_line_sys))

    alpha0_val: float
    if alpha0 is None:
        alpha0_val = initial_firing_angle(b0_val, x_l_sys, x_c_sys, alphaTol)
    else:
        alpha0_val = alpha0

    x1_min_val: float
    x1_max_val: float
    x10_val: float
    if ctrl == TcscControlType.ALPHA:
        x1_min_val = alpha_min
        x1_max_val = alpha_max
        x10_val = alpha0_val
    else:
        x1_min_val = xmin_sys
        x1_max_val = xmax_sys
        x10_val = x0_sys

    model_name: str = "TCSC" if name is None else name
    ctrl_builder: ControlRealization = ControlRealization(vf, model_name)

    # Declare terminal bus voltage inputs and supplementary POD input.
    vmf: Var = vf.add_var(f"Vmf_{model_name}", reference=VarPowerFlowReferenceType.Vmf)
    vaf: Var = vf.add_var(f"Vaf_{model_name}", reference=VarPowerFlowReferenceType.Vaf)
    vmt: Var = vf.add_var(f"Vmt_{model_name}", reference=VarPowerFlowReferenceType.Vmt)
    vat: Var = vf.add_var(f"Vat_{model_name}", reference=VarPowerFlowReferenceType.Vat)
    ctrl_builder.block.in_vars.extend([vmf, vaf, vmt, vat])
    vs_pod: Var = ctrl_builder.input("Vs_pod", Const(0.0))

    # Declare runtime parameters.
    pref_param: Var = ctrl_builder.parameter("pref", pref)
    tr_param: Var = ctrl_builder.parameter("Tr", Tr)
    kp_param: Var = ctrl_builder.parameter("Kp", Kp)
    ki_param: Var = ctrl_builder.parameter("Ki", Ki)
    kr_param: Var = ctrl_builder.parameter("Kr", Kr)
    x1_min_param: Var = ctrl_builder.parameter("x1_min", x1_min_val)
    x1_max_param: Var = ctrl_builder.parameter("x1_max", x1_max_val)
    x10_param: Var = ctrl_builder.parameter("x10", x10_val)
    y_param: Var = ctrl_builder.parameter("y", y_val)
    g_param: Var = ctrl_builder.parameter("G", G)
    b_sh_param: Var = ctrl_builder.parameter("B", B)
    x_line_param: Var = ctrl_builder.parameter("X", x_line_sys)

    # Declare terminal power variables and series susceptance.
    pf_var: Var = vf.add_var(f"Pf_{model_name}", reference=VarPowerFlowReferenceType.Pf)
    pt_var: Var = vf.add_var(f"Pt_{model_name}", reference=VarPowerFlowReferenceType.Pt)
    qf_var: Var = vf.add_var(f"Qf_{model_name}", reference=VarPowerFlowReferenceType.Qf)
    qt_var: Var = vf.add_var(f"Qt_{model_name}", reference=VarPowerFlowReferenceType.Qt)

    # PI controller on active power flow error: (Kp*s + Ki)/s = Kp + Ki/s.
    power_diff: Expr = pf_var - pref_param
    pi_state: Var = vf.add_var(f"PIState_{model_name}")
    ctrl_builder.differential(pi_state, ki_param * power_diff, -x10_param)
    pi_out: Var = ctrl_builder.algebraic(
        "PIOut",
        kp_param * power_diff + pi_state,
        -x10_param,
    )

    # Lag with non-windup limits driven by POD signal minus PI output.
    lag_input: Expr = kr_param * vs_pod - pi_out
    x1_raw: Var
    if useWindupGuard:
        x1_raw = ctrl_builder.lag("x1_state", lag_input, tr_param, Tr, x10_param,
                                  lower=x1_min_param, upper=x1_max_param)
    else:
        x1_raw = ctrl_builder.lag("x1_state", lag_input, tr_param, Tr, x10_param)
        if Tr > 0.0:
            add_lag_recovery(ctrl_builder.block, x1_raw, lag_input, x1_min_param, x1_max_param,
                             'RegulatorRecovery_' + model_name)
        else:
            pass
    x1: Var = ctrl_builder.algebraic(
        "x1",
        sym.hard_sat(x1_raw, x1_min_param, x1_max_param),
        x10_param,
    )

    # Compute series susceptance b from firing angle alpha or reactance xTCSC.
    b_expr: Expr
    if ctrl == TcscControlType.ALPHA:
        b_expr = _symbolic_firing_angle_susceptance(x1, kx_val, x_c_sys)
    else:
        b_expr = x1 / x_line_param / (x_line_param * (Const(1.0) - x1 / x_line_param))

    b_var: Var = ctrl_builder.algebraic("b", b_expr, Const(b0_val))

    # Branch power-flow equations (symmetric pi-equivalent with series y + b).
    y_total: Expr = y_param + b_var
    delta_f: Expr = vaf - vat
    delta_t: Expr = vat - vaf
    pf_expr: Expr = g_param * (vmf ** 2) + y_total * vmf * vmt * sym.sin(delta_f)
    pt_expr: Expr = g_param * (vmt ** 2) + y_total * vmt * vmf * sym.sin(delta_t)
    qf_expr: Expr = (y_total - b_sh_param) * (vmf ** 2) - y_total * vmf * vmt * sym.cos(delta_f)
    qt_expr: Expr = (y_total - b_sh_param) * (vmt ** 2) - y_total * vmt * vmf * sym.cos(delta_t)

    ctrl_builder.block.algebraic_vars.extend([pf_var, pt_var, qf_var, qt_var])
    ctrl_builder.block.algebraic_eqs.extend([
        pf_var - pf_expr,
        pt_var - pt_expr,
        qf_var - qf_expr,
        qt_var - qt_expr,
    ])
    ctrl_builder.block.init_eqs[pf_var] = pref_param
    ctrl_builder.block.init_eqs[pt_var] = -pref_param
    ctrl_builder.block.init_eqs[qf_var] = Const(0.0)
    ctrl_builder.block.init_eqs[qt_var] = Const(0.0)

    # Expose two-terminal line power-flow references.
    ctrl_builder.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vmf, vmf),
        (VarPowerFlowReferenceType.Vaf, vaf),
        (VarPowerFlowReferenceType.Vmt, vmt),
        (VarPowerFlowReferenceType.Vat, vat),
        (VarPowerFlowReferenceType.Pf, pf_var),
        (VarPowerFlowReferenceType.Pt, pt_var),
        (VarPowerFlowReferenceType.Qf, qf_var),
        (VarPowerFlowReferenceType.Qt, qt_var),
    ])

    template: RmsModelTemplate = ctrl_builder.finish(
        (pf_var, qf_var, pt_var, qt_var),
        "OpenIPSL PSAT TCSC model",
    )
    template.tpe = DeviceType.LineDevice
    return template
