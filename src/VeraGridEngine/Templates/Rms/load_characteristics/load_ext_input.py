# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Load_ExtInput, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSS/E voltage-dependent load with timed variation and external input."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.load import (
    PsseLoadCharacteristic,
    build_base_load_block,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType


def build_load_ext_input_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    P_0: float = 1e6,
    Q_0: float = 0.0,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    S_p: complex | None = None,
    S_i: complex = complex(0.0, 0.0),
    S_y: complex = complex(0.0, 0.0),
    a: complex = complex(1.0, 0.0),
    b: complex = complex(0.0, 1.0),
    PQBRAK: float = 0.7,
    characteristic: PsseLoadCharacteristic | int = PsseLoadCharacteristic.CHARACTERISTIC_1,
    d_P: float = 0.0,
    t1: float = 0.0,
    d_t: float = 0.0,
) -> RmsModelTemplate:
    """Build the PSS/E ``Load_ExtInput`` RMS template.

    Applies a timed active/reactive power step ``(d_P, d_Q)`` over
    ``t1 <= time <= t1 + d_t`` together with an additive active-power
    external input ``u``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System base power in VA.
    :param P_0: Initial active power in W when ``S_p`` is omitted.
    :param Q_0: Initial reactive power in var when ``S_p`` is omitted.
    :param v_0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in rad.
    :param S_p: Original constant-power complex load in VA, or ``None`` for ``P_0 + j*Q_0``.
    :param S_i: Original constant-current complex load in VA.
    :param S_y: Original constant-admittance complex load in VA.
    :param a: Complex transfer fraction from ``S_p`` to constant-current load.
    :param b: Complex transfer fraction from ``S_p`` to constant-admittance load.
    :param PQBRAK: Low-voltage characteristic threshold in pu.
    :param characteristic: Voltage-dependency characteristic (1 or 2).
    :param d_P: Active load variation in pu.
    :param t1: Start time of the load variation in seconds.
    :param d_t: Duration of the load variation in seconds.
    :return: Configured ``RmsModelTemplate`` for ``DeviceType.LoadDevice``.
    :raises ValueError: Nonfinite variation parameters or zero-active-power ratio singularity.
    """
    if not all(math.isfinite(val) for val in (d_P, t1, d_t)):
        raise ValueError("Load_ExtInput variation parameters must be finite")
    else:
        pass

    instance_name: str = "Load_ExtInput" if name is None else name
    (
        block,
        voltage_magnitude,
        _voltage_angle,
        active_power,
        reactive_power,
        k_p,
        k_i,
        s_p_re_var,
        s_p_im_var,
        s_i_re_var,
        s_i_im_var,
        s_y_re_var,
        s_y_im_var,
        p0_pu,
        q0_pu,
    ) = build_base_load_block(
        vf=vf,
        instance_name=instance_name,
        S_b=S_b,
        P_0=P_0,
        Q_0=Q_0,
        v_0=v_0,
        angle_0=angle_0,
        S_p=S_p,
        S_i=S_i,
        S_y=S_y,
        a=a,
        b=b,
        PQBRAK=PQBRAK,
        characteristic=characteristic,
    )

    eps: float = math.ulp(1.0)
    pf_ratio: float
    if q0_pu <= eps:
        pf_ratio = 1.0
    elif p0_pu == 0.0:
        raise ValueError("Load_ExtInput PF ratio is singular when p0 == 0 and q0 > eps")
    else:
        pf_ratio = p0_pu / q0_pu
    d_q: float = (p0_pu + d_P) / pf_ratio - q0_pu

    u_input: Var = vf.add_var(f"u_{instance_name}")
    block.in_vars.append(u_input)
    block.init_eqs[u_input] = Const(0.0)

    d_p_var: Var = vf.add_var(f"d_P_{instance_name}")
    d_q_var: Var = vf.add_var(f"d_Q_{instance_name}")
    t1_var: Var = vf.add_var(f"t1_{instance_name}")
    d_t_var: Var = vf.add_var(f"d_t_{instance_name}")
    block.event_dict[d_p_var] = vf.add_const(d_P)
    block.event_dict[d_q_var] = vf.add_const(d_q)
    block.event_dict[t1_var] = vf.add_const(t1)
    block.event_dict[d_t_var] = vf.add_const(d_t)

    glob_time: Var = vf.add_var(name="glob_time")
    # Closed interval indicator: 1 for t1 <= time <= t1 + d_t, 0 otherwise.
    pulse_active: Expr = (
        (Const(1.0) - sym.heaviside(t1_var - glob_time))
        * (Const(1.0) - sym.heaviside(glob_time - (t1_var + d_t_var)))
    )
    pulse_init: Expr = (
        (Const(1.0) - sym.heaviside(t1_var - Const(0.0)))
        * (Const(1.0) - sym.heaviside(Const(0.0) - (t1_var + d_t_var)))
    )

    p_expr: Expr = (
        k_i * s_i_re_var * voltage_magnitude
        + s_y_re_var * (voltage_magnitude ** 2)
        + k_p * (s_p_re_var + pulse_active * d_p_var)
        + u_input
    )
    q_expr: Expr = (
        k_i * s_i_im_var * voltage_magnitude
        + s_y_im_var * (voltage_magnitude ** 2)
        + k_p * (s_p_im_var + pulse_active * d_q_var)
    )
    p_init_expr: Expr = (
        k_i * s_i_re_var * voltage_magnitude
        + s_y_re_var * (voltage_magnitude ** 2)
        + k_p * (s_p_re_var + pulse_init * d_p_var)
        + u_input
    )
    q_init_expr: Expr = (
        k_i * s_i_im_var * voltage_magnitude
        + s_y_im_var * (voltage_magnitude ** 2)
        + k_p * (s_p_im_var + pulse_init * d_q_var)
    )

    block.algebraic_eqs.append(active_power - p_expr)
    block.algebraic_eqs.append(reactive_power - q_expr)
    block.init_eqs[active_power] = p_init_expr
    block.init_eqs[reactive_power] = q_init_expr

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LoadDevice
    template.block = block
    template.comment = "OpenIPSL PSS/E load with timed variation and external active-power input"
    return template
