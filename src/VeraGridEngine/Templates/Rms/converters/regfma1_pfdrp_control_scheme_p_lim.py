# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PfdrpControlSchemePLim, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Active power-frequency droop control scheme with P limiter for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.converters.regfma1_lp_filter import build_regfma1_lp_filter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp import build_regfma1_p_fdrp_template
from VeraGridEngine.Templates.Rms.converters.regfma1_plimiter import build_regfma1_plimiter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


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


def build_regfma1_pfdrp_control_scheme_p_lim_template(
    vf: VarFactory,
    name: str | None = None,
    f0: float = 50.0,
    mp: float = 0.005,
    Tr: float = 0.01,
    Pmax: float = 0.9,
    Pmin: float = 0.0,
    kppmax: float = 0.01,
    kipmax: float = 0.1,
) -> RmsModelTemplate:
    """Build the REGFMA1 PfdrpControlSchemePLim P-f droop control scheme with P limiter.

    Composes ``LPFilter`` for active power measurement filtering, ``Plimiter``
    for active power overload mitigation, and ``PFdrp`` for frequency droop
    and angle integration. Note that ``f0`` defaults to ``50.0`` Hz matching
    ``Electrical.SystemBase.fn``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param f0: Nominal system frequency in Hz.
    :param mp: P-f droop gain in pu.
    :param Tr: Active power measurement filter time constant in seconds.
    :param Pmax: Upper active power limit in pu.
    :param Pmin: Lower active power limit in pu.
    :param kppmax: Proportional gain of the active power limiter in pu.
    :param kipmax: Integral gain of the active power limiter in pu/s.
    :return: P-f droop control scheme template with active power limiter.
    :raises ValueError: Invalid parameter values or inconsistent power limits.
    """
    params: tuple[float, ...] = (f0, mp, Tr, Pmax, Pmin, kppmax, kipmax)
    if not all(math.isfinite(val) for val in params):
        raise ValueError('PfdrpControlSchemePLim parameters must be finite')
    elif f0 <= 0.0:
        raise ValueError('PfdrpControlSchemePLim nominal frequency f0 must be positive')
    elif Tr < 0.0 or kppmax < 0.0 or kipmax < 0.0:
        raise ValueError('PfdrpControlSchemePLim time constant and limiter gains must be nonnegative')
    elif Pmin > Pmax:
        raise ValueError('PfdrpControlSchemePLim requires Pmin <= Pmax')
    else:
        pass

    instance_name: str = 'PfdrpControlSchemePLim' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare scheme-level parameters matching PFdrpCntrlSchemeBase and Plimiter.
    f0_var: Var = c.parameter('f0', f0)
    mp_var: Var = c.parameter('mp', mp)
    tr_var: Var = c.parameter('Tr', Tr)
    p_max_var: Var = c.parameter('Pmax', Pmax)
    p_min_var: Var = c.parameter('Pmin', Pmin)
    kppmax_var: Var = c.parameter('kppmax', kppmax)
    kipmax_var: Var = c.parameter('kipmax', kipmax)

    # Declare external inputs; Pout0 seeds the initial operating point.
    p_out0: Var = c.input('Pout0', Const(0.0))
    e_delta0: Var = c.input('Edelta0', Const(0.0))
    p_meas: Var = c.input('Pmeas', p_out0)
    p_ref: Var = c.input('Pref', p_out0)

    # Expose initial active power reference Pref0 = P0 = Pout0.
    p_ref0: Var = c.algebraic('Pref0', p_out0, p_out0)

    # Instantiate and absorb LPFilter(Tr=Tr, y0val=P0) for active power measurement.
    pfilt_block: Block = build_regfma1_lp_filter_template(
        vf,
        name=f'{instance_name}_Pfilt',
        Tr=Tr,
        y0val=0.0,
    ).block
    pfilt_params: list[Var] = list(pfilt_block.event_dict.keys())
    _absorb_subblock(
        c,
        pfilt_block,
        input_map=[(pfilt_block.in_vars[0], p_meas)],
        param_map=[(pfilt_params[0], tr_var), (pfilt_params[1], p_out0)],
    )
    p_filt_out: Var = pfilt_block.out_vars[0]

    # Instantiate and absorb Plimiter fed by Pfilt and P0_ini = Pout0.
    plim_block: Block = build_regfma1_plimiter_template(
        vf,
        name=f'{instance_name}_plimiter',
        Pmax=Pmax,
        Pmin=Pmin,
        kppmax=kppmax,
        kipmax=kipmax,
    ).block
    plim_params: list[Var] = list(plim_block.event_dict.keys())
    _absorb_subblock(
        c,
        plim_block,
        input_map=[
            (plim_block.in_vars[0], p_filt_out),
            (plim_block.in_vars[1], p_out0),
        ],
        param_map=[
            (plim_params[0], p_max_var),
            (plim_params[1], p_min_var),
            (plim_params[2], kppmax_var),
            (plim_params[3], kipmax_var),
        ],
    )
    p_lim_out: Var = plim_block.out_vars[0]

    # Instantiate and absorb PFdrp(f0=f0, mp=mp) driven by Pfilt, Pref, and Plim_out.
    pfdroop_block: Block = build_regfma1_p_fdrp_template(
        vf,
        name=f'{instance_name}_pfdroop',
        f0=f0,
        mp=mp,
    ).block
    pfdroop_params: list[Var] = list(pfdroop_block.event_dict.keys())
    _absorb_subblock(
        c,
        pfdroop_block,
        input_map=[
            (pfdroop_block.in_vars[0], p_filt_out),
            (pfdroop_block.in_vars[1], p_ref),
            (pfdroop_block.in_vars[2], p_lim_out),
            (pfdroop_block.in_vars[3], e_delta0),
        ],
        param_map=[(pfdroop_params[0], f0_var), (pfdroop_params[1], mp_var)],
    )

    omega_droop: Var = pfdroop_block.out_vars[0]
    omega_dev: Var = pfdroop_block.out_vars[1]
    delta_droop: Var = pfdroop_block.out_vars[2]

    return c.finish(
        (omega_droop, omega_dev, delta_droop, p_ref0),
        'REGFMA1 P-f droop control scheme with active power limiter',
    )
