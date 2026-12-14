# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls/PSSE/OEL/OEL, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/OEL/OEL over-excitation limiter template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_limiters.psse_if_comparisor import add_if_comparisor_stage
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_oel_template(
    vf: VarFactory,
    name: str | None = None,
    ifd1: float = 1.1,
    ifd2: float = 1.2,
    ifd3: float = 1.5,
    time1: float = 60.0,
    time2: float = 30.0,
    time3: float = 15.0,
    ifd_des: float = 1.0,
    vmax: float = 0.0,
    vmin: float = -0.05,
    kmx: float = 1.0,
) -> RmsModelTemplate:
    """Build the PSS/E OEL over-excitation limiter template.

    Reproduces ``Controls.PSSE.OEL.OEL``: an adder ``p = IFD - IFDdes``
    (from ``Add(k1=-1)`` with ``u1 = IFDdes`` and ``u2 = IFD``), the four-branch
    ``IF_comparisor`` stage, four anti-windup limited integrators initialized to
    ``(0.0, 6.0, 6.0, 7.5)``, and their sum ``VOEL``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ifd1: Low OEL field-current limit (pu).
    :param ifd2: Medium OEL field-current limit (pu).
    :param ifd3: High OEL field-current limit (pu).
    :param time1: Timing parameter for low OEL (s), preserved from interface.
    :param time2: Timing parameter for medium OEL (s), preserved from interface.
    :param time3: Timing parameter for high OEL (s), preserved from interface.
    :param ifd_des: Desired field-current setpoint (pu).
    :param vmax: Maximum limited-integrator output (pu).
    :param vmin: Minimum limited-integrator output (pu).
    :param kmx: Integrator gain constant.
    :return: One-input, one-output over-excitation limiter template.
    :raises ValueError: Nonfinite parameters or inverted integrator bounds.
    """
    values: tuple[float, ...] = (
        ifd1,
        ifd2,
        ifd3,
        time1,
        time2,
        time3,
        ifd_des,
        vmax,
        vmin,
        kmx,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError('PSSE OEL parameters must be finite')
    elif vmin > vmax:
        raise ValueError('PSSE OEL requires vmin <= vmax')
    else:
        pass

    model_name: str = 'OEL' if name is None else name
    c: ControlRealization = ControlRealization(vf, model_name)

    # Declare parameters matching OEL.mo.
    ifd1_var: Var = c.parameter('IFD1', ifd1)
    ifd2_var: Var = c.parameter('IFD2', ifd2)
    ifd3_var: Var = c.parameter('IFD3', ifd3)
    c.parameter('TIME1', time1)
    c.parameter('TIME2', time2)
    c.parameter('TIME3', time3)
    ifd_des_var: Var = c.parameter('IFDdes', ifd_des)
    vmax_var: Var = c.parameter('Vmax', vmax)
    vmin_var: Var = c.parameter('Vmin', vmin)
    kmx_var: Var = c.parameter('KMX', kmx)

    # Input field current initializes at the setpoint so p = 0 >= HL at equilibrium.
    ifd_in: Var = c.input('IFD', ifd_des_var)

    # Modelica.Blocks.Math.Add(k1=-1) with u1 = IFDSetpoint (IFDdes) and u2 = IFD.
    p_signal: Expr = ifd_in - ifd_des_var

    # Reuse the IF_comparisor stage to drive the four limited integrators.
    n1: Var
    n2: Var
    n3: Var
    n4: Var
    n1, n2, n3, n4 = add_if_comparisor_stage(
        c,
        p_signal,
        ifd3_var,
        ifd2_var,
        ifd1_var,
        prefix='comparisor_',
    )

    # Four Modelica.Blocks.Continuous.LimIntegrator blocks with y_start = 0, 6, 6, 7.5.
    integrator_inputs: tuple[Var, Var, Var, Var] = (n1, n2, n3, n4)
    y_starts: tuple[float, float, float, float] = (0.0, 6.0, 6.0, 7.5)
    integrator_names: tuple[str, str, str, str] = (
        'imLimitedIntegrator',
        'imLimitedIntegrator1',
        'imLimitedIntegrator2',
        'imLimitedIntegrator3',
    )
    integrator_states: list[Var] = list()
    for int_name, u_var, y_init in zip(integrator_names, integrator_inputs, y_starts):
        state: Var = vf.add_var(name=f'{int_name}_{model_name}')
        # LimIntegrator blocks outward derivatives at vmin/vmax while allowing recovery.
        c.differential(state, kmx_var * u_var, Const(y_init), lower=vmin_var, upper=vmax_var)
        integrator_states.append(state)

    # MultiSum(nu=4) sums the four limited integrator outputs into VOEL.
    voel_expr: Expr = (
        integrator_states[0]
        + integrator_states[1]
        + integrator_states[2]
        + integrator_states[3]
    )
    voel: Var = c.algebraic('VOEL', voel_expr, voel_expr)
    return c.finish((voel,), 'PSS/E over-excitation limiter')
