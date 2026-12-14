# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PFdrpScheme, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Active power-frequency droop control scheme without P limiters for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.converters.regfma1_lp_filter import build_regfma1_lp_filter_template
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp import build_regfma1_p_fdrp_template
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


def build_regfma1_p_fdrp_scheme_template(
    vf: VarFactory,
    name: str | None = None,
    f0: float = 50.0,
    mp: float = 0.005,
    Tr: float = 0.01,
) -> RmsModelTemplate:
    """Build the REGFMA1 PFdrpScheme P-f droop control scheme without P limiters.

    Composes ``LPFilter`` for active power measurement filtering and ``PFdrp``
    for frequency droop and angle integration, with ``Plim_in`` fixed to zero
    and ``Pref0 = Pout0``. Note that ``f0`` defaults to ``50.0`` Hz matching
    ``Electrical.SystemBase.fn``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param f0: Nominal system frequency in Hz.
    :param mp: P-f droop gain in pu.
    :param Tr: Active power measurement filter time constant in seconds.
    :return: P-f droop control scheme template.
    :raises ValueError: Nonfinite parameters, nonpositive frequency, or negative time constant.
    """
    if not (math.isfinite(f0) and math.isfinite(mp) and math.isfinite(Tr)):
        raise ValueError('PFdrpScheme parameters must be finite')
    elif f0 <= 0.0:
        raise ValueError('PFdrpScheme nominal frequency f0 must be positive')
    elif Tr < 0.0:
        raise ValueError('PFdrpScheme filter time constant Tr must be nonnegative')
    else:
        pass

    instance_name: str = 'PFdrpScheme' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare scheme-level parameters matching PFdrpCntrlSchemeBase.
    f0_var: Var = c.parameter('f0', f0)
    mp_var: Var = c.parameter('mp', mp)
    tr_var: Var = c.parameter('Tr', Tr)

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

    # Instantiate and absorb PFdrp(f0=f0, mp=mp) with Plim_in = 0.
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
            (pfdroop_block.in_vars[2], Const(0.0)),
            (pfdroop_block.in_vars[3], e_delta0),
        ],
        param_map=[(pfdroop_params[0], f0_var), (pfdroop_params[1], mp_var)],
    )

    omega_droop: Var = pfdroop_block.out_vars[0]
    omega_dev: Var = pfdroop_block.out_vars[1]
    delta_droop: Var = pfdroop_block.out_vars[2]

    return c.finish(
        (omega_droop, omega_dev, delta_droop, p_ref0),
        'REGFMA1 P-f droop control scheme without P limiters',
    )
