# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Load_switch, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSS/E voltage-dependent load with timed switching."""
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


def build_load_switch_template(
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
    t1: float = 0.0,
    t2: float = 1e6,
) -> RmsModelTemplate:
    """Build the PSS/E ``Load_switch`` RMS template.

    Energizes the load over ``t1 <= time < t2`` and disconnects it (zero current,
    ``P = 0``, ``Q = 0``) outside that window.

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
    :param t1: Switch-on time in seconds.
    :param t2: Switch-off time in seconds.
    :return: Configured ``RmsModelTemplate`` for ``DeviceType.LoadDevice``.
    :raises ValueError: Nonfinite switching times.
    """
    if not (math.isfinite(t1) and math.isfinite(t2)):
        raise ValueError("Load_switch times t1 and t2 must be finite")
    else:
        pass

    instance_name: str = "Load_switch" if name is None else name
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
        _p0_pu,
        _q0_pu,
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

    t1_var: Var = vf.add_var(f"t1_{instance_name}")
    t2_var: Var = vf.add_var(f"t2_{instance_name}")
    block.event_dict[t1_var] = vf.add_const(t1)
    block.event_dict[t2_var] = vf.add_const(t2)

    glob_time: Var = vf.add_var(name="glob_time")
    # Half-open interval indicator: 1 for t1 <= time < t2, 0 otherwise.
    switch_on: Expr = (Const(1.0) - sym.heaviside(t1_var - glob_time)) * sym.heaviside(t2_var - glob_time)
    switch_on_init: Expr = (Const(1.0) - sym.heaviside(t1_var - Const(0.0))) * sym.heaviside(t2_var - Const(0.0))

    p_on: Expr = (
        k_i * s_i_re_var * voltage_magnitude
        + s_y_re_var * (voltage_magnitude ** 2)
        + k_p * s_p_re_var
    )
    q_on: Expr = (
        k_i * s_i_im_var * voltage_magnitude
        + s_y_im_var * (voltage_magnitude ** 2)
        + k_p * s_p_im_var
    )

    block.algebraic_eqs.append(active_power - switch_on * p_on)
    block.algebraic_eqs.append(reactive_power - switch_on * q_on)
    block.init_eqs[active_power] = switch_on_init * p_on
    block.init_eqs[reactive_power] = switch_on_init * q_on

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LoadDevice
    template.block = block
    template.comment = "OpenIPSL PSS/E load with timed switch-on/switch-off"
    return template
