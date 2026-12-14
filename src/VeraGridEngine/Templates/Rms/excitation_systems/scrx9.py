# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL SCRX9, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""IEEE/CIGRE SCRX9 bus-fed or solid-fed static excitation system.

Deviations from ``Controls/IEEE_CIGRE/SCRX9/SCRX9.mo``:
- Continuous-time DAE realization via ``ControlRealization`` instead of the
  discrete fixed-step (``Ts = 0.005`` s) trapezoidal integration and zero-order
  hold (``when sample(0, Ts)``) of the compiled C DLL.
- ``T_E`` and ``T_B`` are not clamped up to ``2 * Ts = 0.01`` s when smaller;
  zero time constants reduce algebraically via ``ControlRealization``.
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_scrx9_template(
    vf: VarFactory,
    name: str | None = None,
    T_AT_B: float = 0.1,
    T_B: float = 1.0,
    K: float = 100.0,
    T_E: float = 0.005,
    E_MIN: float = -10.0,
    E_MAX: float = 10.0,
    C_SWITCH: bool = False,
    r_cr_fd: float = 10.0,
) -> RmsModelTemplate:
    """Build the IEEE/CIGRE SCRX9 static excitation system template.

    Reproduces the control structure of ``SCRX9.mo`` and ``SCRX9.c``:
    additive voltage error ``V_REF - ECOMP + VOTHSG + VUEL + VOEL`` passes
    through an unlimited lead-lag ``(1 + s * T_AT_B * T_B) / (1 + s * T_B)``
    and a non-windup bounded first-order regulator ``K / (1 + s * T_E)``
    clamped to ``[E_MIN, E_MAX]``. When ``C_SWITCH`` is False (bus-fed), the
    regulator output is multiplied by ``ECOMP``; when True (solid-fed), it is
    used directly. Negative field current ``XADIFD < 0`` with ``r_cr_fd > 1e-8``
    activates the crowbar discharge path ``EFD = -XADIFD * r_cr_fd``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T_AT_B: Ratio between regulator lead and lag time constants.
    :param T_B: Regulator denominator (lag) time constant in seconds.
    :param K: Excitation power source output gain in per unit.
    :param T_E: Excitation power source output time constant in seconds.
    :param E_MIN: Minimum regulator output in per unit.
    :param E_MAX: Maximum regulator output in per unit.
    :param C_SWITCH: Feeding selection; False for bus-fed, True for solid-fed.
    :param r_cr_fd: Ratio between crowbar resistance and field resistance.
    :return: Six-input, one-output native RMS controller template.
    :raises ValueError: Invalid, nonfinite, or out-of-domain parameters.
    """
    # Validate all numeric parameters before constructing symbolic nodes.
    values: tuple[float, ...] = (T_AT_B, T_B, K, T_E, E_MIN, E_MAX, r_cr_fd)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('SCRX9 parameters must be finite')
    elif T_AT_B < 0.0 or T_B < 0.0 or T_E < 0.0 or K <= 0.0 or r_cr_fd < 0.0:
        raise ValueError('SCRX9 time constants and r_cr_fd must be nonnegative and K positive')
    elif E_MAX <= E_MIN:
        raise ValueError('SCRX9 requires E_MAX > E_MIN')
    else:
        pass

    label: str = 'SCRX9' if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters matching the SCRX9 parameter surface.
    t_at_b_var: Var = c.parameter('T_AT_B', T_AT_B)
    t_b_var: Var = c.parameter('T_B', T_B)
    k_var: Var = c.parameter('K', K)
    t_e_var: Var = c.parameter('T_E', T_E)
    e_min_var: Var = c.parameter('E_MIN', E_MIN)
    e_max_var: Var = c.parameter('E_MAX', E_MAX)
    r_cr_fd_var: Var = c.parameter('r_cr_fd', r_cr_fd)

    # Declare BaseExciter input ports; ECOMP is first for terminal-voltage linearization.
    ecomp: Var = c.input('ECOMP', Const(1.0))
    vothsg: Var = c.input('VOTHSG', Const(0.0))
    vuel: Var = c.input('VUEL', Const(0.0))
    voel: Var = c.input('VOEL', Const(0.0))
    xadifd: Var = c.input('XADIFD', Const(0.0))
    efd0: Var = c.input('EFD0', Const(1.0))

    # Compute equilibrium regulator output VR0 and fixed reference V_REF at t = 0.
    vr0_init: Expr
    if C_SWITCH:
        vr0_init = efd0
    else:
        vr0_init = efd0 / ecomp

    v_ref: Var = vf.add_var(f'V_REF_{label}')
    c.block.event_dict[v_ref] = vf.add_const(value=None)
    c.block.init_eqs[v_ref] = vr0_init / k_var + ecomp

    # Form the voltage error signal; SCRX9 adds VOEL per the IEEE/CIGRE DLL convention.
    v_err_init: Expr = vr0_init / k_var
    v_err: Var = c.algebraic('Verr', v_ref - ecomp + vothsg + vuel + voel, v_err_init)

    # Realize the unlimited lead-lag compensator (1 + s * T_AT_B * T_B) / (1 + s * T_B).
    t_a_val: float = T_AT_B * T_B
    t_a_expr: Expr = t_at_b_var * t_b_var
    o_lead_lag: Var = c.lead_lag('LeadLag', v_err, t_a_expr, t_b_var, t_a_val, T_B, v_err_init)

    # Realize the non-windup bounded first-order regulator K / (1 + s * T_E).
    o_control: Var = c.lag(
        'Regulator',
        k_var * o_lead_lag,
        t_e_var,
        T_E,
        vr0_init,
        lower=e_min_var,
        upper=e_max_var,
    )

    # Select bus-fed (multiplied by ECOMP) or solid-fed supply path.
    o_control_2: Expr
    if C_SWITCH:
        o_control_2 = o_control
    else:
        o_control_2 = o_control * ecomp

    # Apply negative field-current crowbar logic when XADIFD < 0 and r_cr_fd > 1e-8.
    neg_current_active: Expr = sym.heaviside(-xadifd) * sym.heaviside(r_cr_fd_var - Const(1.0e-8))
    efd_expr: Expr = neg_current_active * (-xadifd * r_cr_fd_var) + (Const(1.0) - neg_current_active) * o_control_2
    efd: Var = c.algebraic('EFD', efd_expr, efd0)

    return c.finish((efd,), 'OpenIPSL IEEE/CIGRE SCRX9 static excitation system')
