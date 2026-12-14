# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.PSAT.OEL.OEL, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT over-excitation limiter (OEL) with field-current estimator and limited integrator."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_limiters.psat_field_current import add_psat_field_current_stage
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_psat_oel_template(
    vf: VarFactory,
    name: str | None = None,
    T0: float = 10.0,
    xd: float = 1.8,
    xq: float = 1.7,
    if_lim: float = 3.0,
    vOEL_max: float = 1.0,
    Sn: float = 100e6,
    Vn: float = 400e3,
    V_b: float = 400e3,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT Over-Excitation Limiter (OEL) template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T0: Integrator time constant in seconds.
    :param xd: Direct-axis estimated generator reactance on machine base in per unit.
    :param xq: Quadrature-axis estimated generator reactance on machine base in per unit.
    :param if_lim: Maximum field current on system base in per unit.
    :param vOEL_max: Maximum OEL output signal on machine base in per unit.
    :param Sn: Machine apparent power rating in VA.
    :param Vn: Machine voltage rating in V.
    :param V_b: Bus base voltage in V.
    :param S_b: System base apparent power in VA.
    :return: Four-input, one-output PSAT OEL controller template.
    :raises ValueError: Nonfinite parameters or invalid time constant, reactances, limits, or bases.
    """
    numeric_values: tuple[float, ...] = (T0, xd, xq, if_lim, vOEL_max, Sn, Vn, V_b, S_b)
    if not all(math.isfinite(value) for value in numeric_values):
        raise ValueError('PSAT OEL parameters must be finite')
    elif T0 <= 0.0:
        raise ValueError('PSAT OEL integrator time constant T0 must be positive')
    elif xd < 0.0 or xq <= 0.0:
        raise ValueError('PSAT OEL requires xd >= 0 and xq > 0')
    elif vOEL_max < 0.0:
        raise ValueError('PSAT OEL maximum output vOEL_max must be nonnegative')
    elif Sn <= 0.0 or Vn <= 0.0 or V_b <= 0.0 or S_b <= 0.0:
        raise ValueError('PSAT OEL base quantities Sn, Vn, V_b, S_b must be positive')
    else:
        pass

    # Initialize the realization and declare all runtime parameters.
    instance_name: str = 'OEL' if name is None else name
    control: ControlRealization = ControlRealization(vf, instance_name)
    t0_param: Var = control.parameter('T0', T0)
    xd_param: Var = control.parameter('xd', xd)
    xq_param: Var = control.parameter('xq', xq)
    if_lim_param: Var = control.parameter('if_lim', if_lim)
    v_oel_max_param: Var = control.parameter('vOEL_max', vOEL_max)
    sn_param: Var = control.parameter('Sn', Sn)
    vn_param: Var = control.parameter('Vn', Vn)
    v_b_param: Var = control.parameter('V_b', V_b)
    s_b_param: Var = control.parameter('S_b', S_b)

    # Declare open input ports matching the OEL interface.
    v: Var = control.input('v', Const(1.0))
    p: Var = control.input('p', Const(0.0))
    q: Var = control.input('q', Const(0.0))
    v_ref0: Var = control.input('v_ref0', Const(1.0))

    # Convert machine-base reactances to system base and estimate field current.
    z_mb_to_sb: Expr = (s_b_param * (vn_param ** 2)) / (sn_param * (v_b_param ** 2))
    ifield: Var = add_psat_field_current_stage(
        control,
        v,
        p,
        q,
        z_mb_to_sb * xd_param,
        z_mb_to_sb * xq_param,
        prefix='field_current_',
    )

    # Integrate the field-current excess with a non-windup limiter bounded to [0, vOEL_max].
    lim_integrator_y: Var = vf.add_var(f'limIntegrator_y_{instance_name}')
    control.differential(
        state=lim_integrator_y,
        derivative=(ifield - if_lim_param) / t0_param,
        initial=Const(0.0),
        lower=Const(0.0),
        upper=v_oel_max_param,
    )

    # Subtract the OEL correction signal from the AVR voltage reference input.
    v_ref: Var = control.algebraic('v_ref', v_ref0 - lim_integrator_y, v_ref0 - lim_integrator_y)
    return control.finish((v_ref,), 'PSAT Over-Excitation Limiter (OEL)')
