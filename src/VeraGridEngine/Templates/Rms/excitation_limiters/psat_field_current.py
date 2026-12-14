# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.PSAT.OEL.FieldCurrent, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT field-current estimator from terminal voltage and active/reactive power."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def add_psat_field_current_stage(
    control: ControlRealization,
    v: Expr,
    p: Expr,
    q: Expr,
    xd: Expr,
    xq: Expr,
    prefix: str = '',
) -> Var:
    """Append the PSAT field-current estimation algebraic equations to a controller.

    :param control: Controller realization owning the algebraic variables.
    :param v: Generator terminal voltage in per unit.
    :param p: Generator active power in per unit.
    :param q: Generator reactive power in per unit.
    :param xd: Direct-axis reactance in system-base per unit.
    :param xq: Quadrature-axis reactance in system-base per unit.
    :param prefix: Optional prefix for generated intermediate variable names.
    :return: Estimated field current variable ``ifield`` in per unit.
    """
    # Compute intermediate projections gamma_p and gamma_q normalized by terminal voltage
    # so the saliency correction term can be assembled cleanly.
    gamma_p_expr: Expr = xq * p / v
    gamma_p: Var = control.algebraic(prefix + 'gamma_p', gamma_p_expr, gamma_p_expr)
    gamma_q_expr: Expr = xq * q / v
    gamma_q: Var = control.algebraic(prefix + 'gamma_q', gamma_q_expr, gamma_q_expr)

    # Assemble the field-current magnitude from the quadrature-axis voltage term and
    # the d/q-axis saliency correction factor.
    v_plus_gamma_q: Expr = v + gamma_q
    base_norm: Expr = sym.sqrt(v_plus_gamma_q ** 2 + p ** 2)
    saliency_term: Expr = (xd / xq - Const(1.0)) * (gamma_q * v_plus_gamma_q + gamma_p ** 2) / base_norm
    ifield_expr: Expr = base_norm + saliency_term
    ifield: Var = control.algebraic(prefix + 'ifield', ifield_expr, ifield_expr)
    return ifield


def build_psat_field_current_template(
    vf: VarFactory,
    name: str | None = None,
    xd: float = 1.8,
    xq: float = 1.7,
) -> RmsModelTemplate:
    """Build the PSAT FieldCurrent algebraic estimator template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param xd: Direct-axis synchronous reactance in per unit.
    :param xq: Quadrature-axis synchronous reactance in per unit.
    :return: Three-input, one-output field-current estimator template.
    :raises ValueError: Nonfinite reactances, negative xd, or nonpositive xq.
    """
    if not (math.isfinite(xd) and math.isfinite(xq)):
        raise ValueError('PSAT FieldCurrent reactances xd and xq must be finite')
    elif xd < 0.0 or xq <= 0.0:
        raise ValueError('PSAT FieldCurrent requires xd >= 0 and xq > 0')
    else:
        pass

    # Initialize the realization and declare parameters and terminal inputs.
    instance_name: str = 'FieldCurrent' if name is None else name
    control: ControlRealization = ControlRealization(vf, instance_name)
    xd_param: Var = control.parameter('xd', xd)
    xq_param: Var = control.parameter('xq', xq)

    v: Var = control.input('v', Const(1.0))
    p: Var = control.input('p', Const(0.0))
    q: Var = control.input('q', Const(0.0))

    # Build the algebraic field-current estimation stage and expose ifield as output.
    ifield: Var = add_psat_field_current_stage(control, v, p, q, xd_param, xq_param)
    return control.finish((ifield,), 'PSAT field-current estimator from V, P, Q')
