# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL QVdrpCntrlSchemeQLim, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Reactive power-voltage droop control scheme with Q limiter for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.converters.regfma1_lp_filter import build_regfma1_lp_filter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp import build_regfma1_q_vdrp_template
from VeraGridEngine.Templates.Rms.converters.regfma1_qlimiter import build_regfma1_qlimiter_template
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


def build_regfma1_q_vdrp_cntrl_scheme_q_lim_template(
    vf: VarFactory,
    name: str | None = None,
    Tr: float = 0.01,
    Tvf: float | None = None,
    EMax: float = 1.15,
    EMin: float = 0.0,
    QVFlag_val_k: bool = True,
    VFlag_val_k: bool = True,
    kpv: float = 0.01,
    kiv: float = 5.86,
    mq: float = 0.05,
    Qmax: float = 0.44,
    Qmin: float = -0.44,
    kpqmax: float = 1.0,
    kiqmax: float = 20.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 QVdrpCntrlSchemeQLim Q-v droop control scheme with Q limiter.

    Composes ``LPFilter`` for reactive power and voltage measurements,
    ``Qlimiter`` for reactive power overload mitigation, and ``QVdrp`` for
    the droop stage. When ``VFlag_val_k`` is ``True``, a limited PI voltage
    regulator drives ``Edroop``; when ``False``, the droop command passes
    through ``EMin..EMax`` saturation directly without the voltage PI state.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tr: Reactive power measurement filter time constant in seconds.
    :param Tvf: Voltage measurement filter time constant in seconds; defaults to ``Tr``.
    :param EMax: Maximum internal voltage magnitude in pu.
    :param EMin: Minimum internal voltage magnitude in pu.
    :param QVFlag_val_k: ``True`` sets ``Qref = 0``; ``False`` holds ``Qref = Qout0``.
    :param VFlag_val_k: ``True`` enables PI voltage control; ``False`` uses direct limited droop.
    :param kpv: Proportional gain of the voltage PI controller.
    :param kiv: Integral gain of the voltage PI controller.
    :param mq: Q-v droop gain in pu.
    :param Qmax: Upper reactive power limit in pu.
    :param Qmin: Lower reactive power limit in pu.
    :param kpqmax: Proportional gain of the reactive power limiter in pu.
    :param kiqmax: Integral gain of the reactive power limiter in pu/s.
    :return: Q-v droop control scheme template with reactive power limiter.
    :raises ValueError: Invalid parameter values or inconsistent limits.
    """
    tvf_val: float = Tr if Tvf is None else Tvf
    numeric_params: tuple[float, ...] = (
        Tr, tvf_val, EMax, EMin, kpv, kiv, mq, Qmax, Qmin, kpqmax, kiqmax
    )
    if not all(math.isfinite(val) for val in numeric_params):
        raise ValueError('QVdrpCntrlSchemeQLim parameters must be finite')
    elif Tr < 0.0 or tvf_val < 0.0:
        raise ValueError('QVdrpCntrlSchemeQLim filter time constants must be nonnegative')
    elif EMin > EMax:
        raise ValueError('QVdrpCntrlSchemeQLim requires EMin <= EMax')
    elif Qmin > Qmax:
        raise ValueError('QVdrpCntrlSchemeQLim requires Qmin <= Qmax')
    elif kpqmax < 0.0 or kiqmax < 0.0:
        raise ValueError('QVdrpCntrlSchemeQLim limiter gains must be nonnegative')
    else:
        pass

    instance_name: str = 'QVdrpCntrlSchemeQLim' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare scheme parameters.
    tr_var: Var = c.parameter('Tr', Tr)
    tvf_var: Var = c.parameter('Tvf', tvf_val)
    e_max_var: Var = c.parameter('EMax', EMax)
    e_min_var: Var = c.parameter('EMin', EMin)
    kpv_var: Var = c.parameter('kpv', kpv)
    kiv_var: Var = c.parameter('kiv', kiv)
    mq_var: Var = c.parameter('mq', mq)
    q_max_var: Var = c.parameter('Qmax', Qmax)
    q_min_var: Var = c.parameter('Qmin', Qmin)
    kpqmax_var: Var = c.parameter('kpqmax', kpqmax)
    kiqmax_var: Var = c.parameter('kiqmax', kiqmax)

    # Declare initialization reference inputs and compute initial Vref0.
    q_out0: Var = c.input('Qout0', Const(0.0))
    e_mag0: Var = c.input('Emag0', Const(1.0))
    v_t0: Var = c.input('Vt0', Const(1.0))

    base_v: Expr = v_t0 if VFlag_val_k else e_mag0
    q_ref_init: Expr = Const(0.0) if QVFlag_val_k else q_out0
    v_ref0_expr: Expr = base_v - mq_var * (q_ref_init - q_out0)
    v_ref0: Var = c.algebraic('Vref0', v_ref0_expr, v_ref0_expr)

    # Expose measurement and voltage reference inputs initialized at equilibrium.
    q_meas: Var = c.input('Qmeas', q_out0)
    v_meas: Var = c.input('Vmeas', v_t0)
    v_ref: Var = c.input('Vref', v_ref0)

    # Filter reactive power measurement with LPFilter(Tr=Tr, y0val=Q0).
    qfilt_block: Block = build_regfma1_lp_filter_template(
        vf,
        name=f'{instance_name}_Qfilt',
        Tr=Tr,
        y0val=0.0,
    ).block
    qfilt_params: list[Var] = list(qfilt_block.event_dict.keys())
    _absorb_subblock(
        c,
        qfilt_block,
        input_map=[(qfilt_block.in_vars[0], q_meas)],
        param_map=[(qfilt_params[0], tr_var), (qfilt_params[1], q_out0)],
    )
    q_filt_out: Var = qfilt_block.out_vars[0]

    # Filter terminal voltage measurement with LPFilter(Tr=Tvf, y0val=V0).
    vfilt_block: Block = build_regfma1_lp_filter_template(
        vf,
        name=f'{instance_name}_Vfilt',
        Tr=tvf_val,
        y0val=1.0,
    ).block
    vfilt_params: list[Var] = list(vfilt_block.event_dict.keys())
    _absorb_subblock(
        c,
        vfilt_block,
        input_map=[(vfilt_block.in_vars[0], v_meas)],
        param_map=[(vfilt_params[0], tvf_var), (vfilt_params[1], v_t0)],
    )
    v_filt_out: Var = vfilt_block.out_vars[0]

    # Instantiate and absorb Qlimiter fed by Qfilt and Q0_ini = Qout0.
    qlim_block: Block = build_regfma1_qlimiter_template(
        vf,
        name=f'{instance_name}_qlimiter',
        Qmax=Qmax,
        Qmin=Qmin,
        kpqmax=kpqmax,
        kiqmax=kiqmax,
    ).block
    qlim_params: list[Var] = list(qlim_block.event_dict.keys())
    _absorb_subblock(
        c,
        qlim_block,
        input_map=[
            (qlim_block.in_vars[0], q_filt_out),
            (qlim_block.in_vars[1], q_out0),
        ],
        param_map=[
            (qlim_params[0], q_max_var),
            (qlim_params[1], q_min_var),
            (qlim_params[2], kpqmax_var),
            (qlim_params[3], kiqmax_var),
        ],
    )
    q_lim_out: Var = qlim_block.out_vars[0]

    # Instantiate QVdrp with Qlim = Qlim_out and Qref selected by QVFlag_val_k.
    qv_block: Block = build_regfma1_q_vdrp_template(
        vf,
        name=f'{instance_name}_qv_drp1',
        k=mq,
    ).block
    qv_params: list[Var] = list(qv_block.event_dict.keys())
    _absorb_subblock(
        c,
        qv_block,
        input_map=[
            (qv_block.in_vars[0], q_ref_init),
            (qv_block.in_vars[1], q_filt_out),
            (qv_block.in_vars[2], v_ref),
            (qv_block.in_vars[3], q_lim_out),
        ],
        param_map=[(qv_params[0], mq_var)],
    )
    v_cmd: Var = qv_block.out_vars[0]

    # Select limited PI voltage control (VFlag=True) or direct limited droop (VFlag=False).
    e_droop: Var
    if VFlag_val_k:
        v_err: Expr = v_cmd - v_filt_out
        kiv_int: Var = vf.add_var(name=f'kivInt_{instance_name}')
        c.differential(kiv_int, kiv_var * v_err, e_mag0, e_min_var, e_max_var)
        pi_sum: Expr = kpv_var * v_err + kiv_int
        e_droop = c.algebraic('Edroop', sym.hard_sat(pi_sum, e_min_var, e_max_var), e_mag0)
    else:
        e_droop = c.algebraic('Edroop', sym.hard_sat(v_cmd, e_min_var, e_max_var), e_mag0)

    return c.finish((e_droop, v_ref0), 'REGFMA1 Q-v droop control scheme with reactive power limiter')
