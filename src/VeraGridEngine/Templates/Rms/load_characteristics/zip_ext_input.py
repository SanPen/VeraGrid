# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ZIP_ExtInput, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT ZIP_ExtInput load model with external active power input."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_zip_ext_input_template(
        vf: VarFactory,
        name: str | None = None,
        Pz: float = 0.33,
        Pi: float = 0.33,
        Pp: float | None = None,
        Qz: float = 0.33,
        Qi: float = 0.33,
        Qp: float | None = None,
        P_0: float = 1e6,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
        S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PSAT ZIP_ExtInput load template.

    Extends the static ZIP polynomial load with an external real input ``u``
    added directly to the per-unit active power ``P``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Pz: Active power constant-impedance share.
    :param Pi: Active power constant-current share.
    :param Pp: Active power constant-power share; defaults to ``1 - Pz - Pi``.
    :param Qz: Reactive power constant-impedance share.
    :param Qi: Reactive power constant-current share.
    :param Qp: Reactive power constant-power share; defaults to ``1 - Qz - Qi``.
    :param P_0: Initial active power in watts.
    :param Q_0: Initial reactive power in vars.
    :param v_0: Initial bus voltage magnitude in per unit.
    :param angle_0: Initial bus voltage angle in radians.
    :param S_b: System base apparent power in volt-amperes.
    :return: Configured RMS load template.
    :raises ValueError: If parameters are nonfinite or voltage/base bounds are invalid.
    """
    pp_val: float = 1.0 - Pz - Pi if Pp is None else Pp
    qp_val: float = 1.0 - Qz - Qi if Qp is None else Qp
    values: tuple[float, ...] = (Pz, Pi, pp_val, Qz, Qi, qp_val, P_0, Q_0, v_0, angle_0, S_b)
    if not all(math.isfinite(val) for val in values):
        raise ValueError('ZIP_ExtInput parameters must be finite')
    elif v_0 <= 0.0 or S_b <= 0.0:
        raise ValueError('ZIP_ExtInput requires v_0 > 0 and S_b > 0')
    else:
        pass

    instance_name: str = 'ZIP_ExtInput' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare ZIP coefficients and power-flow base parameters.
    pz_var: Var = c.parameter('Pz', Pz)
    pi_var: Var = c.parameter('Pi', Pi)
    pp_var: Var = c.parameter('Pp', pp_val)
    qz_var: Var = c.parameter('Qz', Qz)
    qi_var: Var = c.parameter('Qi', Qi)
    qp_var: Var = c.parameter('Qp', qp_val)
    p0_var: Var = c.parameter('P_0', P_0)
    q0_var: Var = c.parameter('Q_0', Q_0)
    v0_var: Var = c.parameter('v_0', v_0)
    angle0_var: Var = c.parameter('angle_0', angle_0)
    sb_var: Var = c.parameter('S_b', S_b)

    # Terminal voltage magnitude and angle ports owned by the connected bus.
    vm: Var = vf.add_var('Vm_' + instance_name, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var('Va_' + instance_name, reference=VarPowerFlowReferenceType.Va)
    c.block.in_vars.append(vm)
    c.block.in_vars.append(va)
    c.block.init_eqs[vm] = v0_var
    c.block.init_eqs[va] = angle0_var

    # External active power modulation input u.
    u_in: Var = c.input('u', Const(0.0))

    # Normalized voltage ratio and per-unit base power.
    v_ratio: Expr = vm / v0_var
    p0_pu: Expr = p0_var / sb_var
    q0_pu: Expr = q0_var / sb_var

    # Active and reactive ZIP polynomial equations with external input u on P.
    p_poly: Expr = pz_var * (v_ratio ** Const(2.0)) + pi_var * v_ratio + pp_var
    q_poly: Expr = qz_var * (v_ratio ** Const(2.0)) + qi_var * v_ratio + qp_var

    p_out: Var = vf.add_var('P_' + instance_name, reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_out)
    c.block.algebraic_eqs.append(p_out - (p0_pu * p_poly + u_in))
    c.block.init_eqs[p_out] = p0_pu * (pz_var + pi_var + pp_var) + u_in

    q_out: Var = vf.add_var('Q_' + instance_name, reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_out)
    c.block.algebraic_eqs.append(q_out - q0_pu * q_poly)
    c.block.init_eqs[q_out] = q0_pu * (qz_var + qi_var + qp_var)

    template: RmsModelTemplate = c.finish((p_out, q_out), 'OpenIPSL PSAT ZIP_ExtInput load')
    template.tpe = DeviceType.LoadDevice
    template.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_out),
        (VarPowerFlowReferenceType.Q, q_out),
    ])
    return template
