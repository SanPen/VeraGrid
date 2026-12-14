# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Clamp, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Clamp fault current limiter for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_limited_voltage import (
    build_regfma1_clamp_limited_voltage_template,
)
from VeraGridEngine.Templates.Rms.converters.regfma1_current_limit_value import (
    build_regfma1_current_limit_value_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _absorb_subblock(
    control: ControlRealization,
    sub_block: Block,
    input_map: list[tuple[Var, Expr]],
    param_map: list[tuple[Var, Expr]],
) -> None:
    """Connect and flatten a sub-block into the parent control realization.

    :param control: Parent controller realization receiving the equations.
    :param sub_block: Child block whose equations and states are absorbed.
    :param input_map: Pairs of child input ports and parent expressions.
    :param param_map: Pairs of child parameter symbols and parent expressions.
    :return: None.
    """
    sub_in: Var
    target_expr: Expr
    for sub_in, target_expr in input_map:
        sub_block.init_eqs.pop(sub_in, None)
        sub_block.update_equations(sub_in, target_expr)

    sub_param: Var
    for sub_param, target_expr in param_map:
        sub_block.event_dict.pop(sub_param, None)
        sub_block.update_equations(sub_param, target_expr)

    control.block.event_dict.update(sub_block.event_dict)
    control.block.parameters.update(sub_block.parameters)
    control.block.state_vars.extend(sub_block.state_vars)
    control.block.diff_vars.extend(sub_block.diff_vars)
    control.block.state_eqs.extend(sub_block.state_eqs)
    control.block.algebraic_vars.extend(sub_block.algebraic_vars)
    control.block.algebraic_eqs.extend(sub_block.algebraic_eqs)

    var: Var
    for var in sub_block.state_vars:
        if var in sub_block.init_eqs:
            control.block.init_eqs[var] = sub_block.init_eqs[var]
        else:
            pass
    for var in sub_block.algebraic_vars:
        if var in sub_block.init_eqs:
            control.block.init_eqs[var] = sub_block.init_eqs[var]
        else:
            pass


def build_regfma1_clamp_template(
    vf: VarFactory,
    name: str | None = None,
    R_a: float = 1e-3,
    X_d: float = 0.2,
    Imax: float = 2.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 Clamp fault current limiter.

    Composes ``CurrentLimitValue`` (with ``R_e = 0``) and
    ``ClampLimitedVoltage``. When the unlimited current
    ``(Edroop - V) / (R_a + j*X_d)`` exceeds ``Imax``, the current magnitude
    is clamped to ``Imax`` at the angle of the unlimited current and the
    internal voltage is recomputed as ``V + (R_a + j*X_d) * Imax_phasor``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R_a: Internal source resistance in pu on machine base.
    :param X_d: Internal source d-axis reactance in pu on machine base.
    :param Imax: Maximum transient current magnitude in pu on machine base.
    :return: Algebraic clamp current limiter template.
    :raises ValueError: Nonfinite parameters or negative current limit.
    """
    if not (math.isfinite(R_a) and math.isfinite(X_d) and math.isfinite(Imax)):
        raise ValueError('Clamp parameters must be finite')
    elif Imax < 0.0:
        raise ValueError('Clamp Imax must be nonnegative')
    else:
        pass

    instance_name: str = 'Clamp' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare source impedance and current limit parameters.
    r_a: Var = c.parameter('R_a', R_a)
    x_d: Var = c.parameter('X_d', X_d)
    i_max: Var = c.parameter('Imax', Imax)

    # Expose droop voltage command and terminal voltage inputs.
    e_mag: Var = c.input('Emag', Const(1.0))
    e_ang: Var = c.input('Eang', Const(0.0))
    v_mag: Var = c.input('V', Const(1.0))
    v_ang: Var = c.input('anglev', Const(0.0))

    # Instantiate CurrentLimitValue with R_e = 0 (no virtual resistance).
    clv_block: Block = build_regfma1_current_limit_value_template(
        vf,
        name=f'{instance_name}_clampedCurrent',
        R_a=R_a,
        X_d=X_d,
        Imax=Imax,
    ).block
    clv_params: list[Var] = list(clv_block.event_dict.keys())
    _absorb_subblock(
        c,
        clv_block,
        input_map=[
            (clv_block.in_vars[0], v_mag),
            (clv_block.in_vars[1], v_ang),
            (clv_block.in_vars[2], e_mag),
            (clv_block.in_vars[3], e_ang),
            (clv_block.in_vars[4], Const(0.0)),
        ],
        param_map=[
            (clv_params[0], r_a),
            (clv_params[1], x_d),
            (clv_params[2], i_max),
        ],
    )
    i_max_re: Var = clv_block.out_vars[0]
    i_max_im: Var = clv_block.out_vars[1]

    # Instantiate ClampLimitedVoltage fed by the clamped current phasor.
    lim_v_block: Block = build_regfma1_clamp_limited_voltage_template(
        vf,
        name=f'{instance_name}_limitedVoltage',
        R_a=R_a,
        X_d=X_d,
        Imax=Imax,
    ).block
    lim_v_params: list[Var] = list(lim_v_block.event_dict.keys())
    _absorb_subblock(
        c,
        lim_v_block,
        input_map=[
            (lim_v_block.in_vars[0], e_mag),
            (lim_v_block.in_vars[1], e_ang),
            (lim_v_block.in_vars[2], v_mag),
            (lim_v_block.in_vars[3], v_ang),
            (lim_v_block.in_vars[4], i_max_re),
            (lim_v_block.in_vars[5], i_max_im),
        ],
        param_map=[
            (lim_v_params[0], r_a),
            (lim_v_params[1], x_d),
            (lim_v_params[2], i_max),
        ],
    )
    e_lim_mag: Var = lim_v_block.out_vars[0]
    e_lim_ang: Var = lim_v_block.out_vars[1]

    # Compute PartialCurrentLimiter diagnostic currents I_unlim and I_mag.
    z_a: Expr = sym.sqrt(r_a ** 2 + x_d ** 2)
    d_er_u: Expr = e_mag * sym.cos(e_ang) - v_mag * sym.cos(v_ang)
    d_ei_u: Expr = e_mag * sym.sin(e_ang) - v_mag * sym.sin(v_ang)
    i_unlim_expr: Expr = sym.safe_divide(sym.sqrt(d_er_u ** 2 + d_ei_u ** 2), z_a, Const(1.0))
    c.algebraic('I_unlim', i_unlim_expr, i_unlim_expr)

    d_er_l: Expr = e_lim_mag * sym.cos(e_lim_ang) - v_mag * sym.cos(v_ang)
    d_ei_l: Expr = e_lim_mag * sym.sin(e_lim_ang) - v_mag * sym.sin(v_ang)
    i_mag_expr: Expr = sym.safe_divide(sym.sqrt(d_er_l ** 2 + d_ei_l ** 2), z_a, Const(1.0))
    c.algebraic('I_mag', i_mag_expr, i_unlim_expr)

    return c.finish((e_lim_mag, e_lim_ang), 'REGFMA1 clamp fault current limiter')
