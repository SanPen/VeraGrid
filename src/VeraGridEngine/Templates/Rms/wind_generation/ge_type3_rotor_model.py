# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Turbine.Rotor_Model,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Two-mass shaft and rotor model for GE Type 3 wind turbine."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_ge_type3_rotor_model_template(
        vf: VarFactory,
        name: str | None = None,
        H: float = 0.3,
        Hg: float = 0.3,
        wbase: float = 1.0,
        Dtg: float = 1.0,
        Ktg: float = 1.0,
        wt_x6_0: float = 1.0,
        wt_x7_0: float = 1.0,
        wt_x8_0: float = 1.0,
        wt_x9_0: float = 1.0,
        wndtge_ang0: float = 1.0,
        wndtge_spd0: float = 1.0,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Turbine.Rotor_Model`` template.

    Models the two-mass turbine-generator shaft dynamics with spring stiffness
    ``Ktg`` and mutual damping ``Dtg``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param H: Turbine inertia constant in seconds.
    :param Hg: Generator inertia constant in seconds.
    :param wbase: Base angular frequency in rad/s.
    :param Dtg: Shaft mutual damping coefficient in pu.
    :param Ktg: Shaft torsional stiffness coefficient in pu.
    :param wt_x6_0: Initial turbine speed deviation state parameter.
    :param wt_x7_0: Initial turbine angle state parameter.
    :param wt_x8_0: Initial generator speed deviation state parameter.
    :param wt_x9_0: Initial generator angle state parameter.
    :param wndtge_ang0: Initial shaft angle offset.
    :param wndtge_spd0: Initial shaft speed offset in pu.
    :return: Two-input, two-output rotor model template.
    :raises ValueError: Nonfinite parameters, nonpositive inertias, or zero speed offset.
    """
    values: tuple[float, ...] = (
        H, Hg, wbase, Dtg, Ktg, wt_x6_0, wt_x7_0, wt_x8_0, wt_x9_0, wndtge_ang0, wndtge_spd0,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Rotor_Model parameters must be finite')
    elif H <= 0.0 or Hg <= 0.0:
        raise ValueError('Rotor_Model requires positive H and Hg')
    elif wndtge_spd0 == 0.0:
        raise ValueError('Rotor_Model requires nonzero wndtge_spd0')
    else:
        pass

    template_name: str = 'Rotor_Model' if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, template_name)

    h_var: Var = ctrl.parameter('H', H)
    hg_var: Var = ctrl.parameter('Hg', Hg)
    wbase_var: Var = ctrl.parameter('wbase', wbase)
    dtg_var: Var = ctrl.parameter('Dtg', Dtg)
    ktg_var: Var = ctrl.parameter('Ktg', Ktg)
    ctrl.parameter('wt_x6_0', wt_x6_0)
    wt_x7_0_var: Var = ctrl.parameter('wt_x7_0', wt_x7_0)
    ctrl.parameter('wt_x8_0', wt_x8_0)
    ctrl.parameter('wt_x9_0', wt_x9_0)
    ang0_var: Var = ctrl.parameter('wndtge_ang0', wndtge_ang0)
    spd0_var: Var = ctrl.parameter('wndtge_spd0', wndtge_spd0)

    # Seed Pm and Pe equal at standalone equilibrium so net shaft acceleration is zero.
    pm_in: Var = ctrl.input('Pm', Const(0.0))
    pe_in: Var = ctrl.input('Pe', Const(0.0))

    wt_x6_state: Var = vf.add_var(name=f'wt_x6_{template_name}')
    wt_x7_state: Var = vf.add_var(name=f'wt_x7_{template_name}')
    wt_x8_state: Var = vf.add_var(name=f'wt_x8_{template_name}')
    wt_x9_state: Var = vf.add_var(name=f'wt_x9_{template_name}')

    omega_turb_expr: Expr = spd0_var + wt_x6_state
    omega_gen_expr: Expr = spd0_var + wt_x8_state
    omega_turb_out: Var = ctrl.algebraic('omega_turb', omega_turb_expr, omega_turb_expr)
    omega_gen_out: Var = ctrl.algebraic('omega_gen', omega_gen_expr, omega_gen_expr)

    # Torsional spring torque and mutual damping torque between turbine and generator masses.
    shaft_torque: Expr = ktg_var * (ang0_var + wt_x9_state - wt_x7_state)
    damping_torque: Expr = dtg_var * (wt_x8_state - wt_x6_state)

    wt_x6_deriv: Expr = (pm_in / omega_turb_out + shaft_torque + damping_torque) / (Const(2.0) * h_var)
    wt_x8_deriv: Expr = (-pe_in / omega_gen_out - shaft_torque - damping_torque) / (Const(2.0) * hg_var)
    wt_x7_deriv: Expr = wbase_var * wt_x6_state
    wt_x9_deriv: Expr = wbase_var * wt_x8_state

    # Initialize speed deviations at zero and twist angle to balance mechanical torque.
    wt_x9_init: Expr
    if Ktg != 0.0:
        wt_x9_init = wt_x7_state - ang0_var - pm_in / (ktg_var * spd0_var)
    else:
        wt_x9_init = wt_x7_state - ang0_var

    ctrl.differential(wt_x6_state, wt_x6_deriv, Const(0.0))
    ctrl.differential(wt_x7_state, wt_x7_deriv, wt_x7_0_var)
    ctrl.differential(wt_x8_state, wt_x8_deriv, Const(0.0))
    ctrl.differential(wt_x9_state, wt_x9_deriv, wt_x9_init)

    return ctrl.finish((omega_gen_out, omega_turb_out), 'GE Type 3 wind turbine two-mass rotor model')
