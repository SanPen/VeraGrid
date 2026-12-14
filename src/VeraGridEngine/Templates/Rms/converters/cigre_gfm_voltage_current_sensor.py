# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Ideal single-phase voltage and series-current sensor."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType


def build_cigre_gfm_voltage_current_sensor_template(
        vf: VarFactory, name: str | None = None,
) -> RmsModelTemplate:
    """Build an ideal series current and phase-to-ground voltage sensor.

    This is a one-phase instantaneous electrical component, not a balanced
    phasor branch. Its host must connect both terminal voltages and terminal
    currents to a network that determines the series current. The first current
    is positive from terminal p to terminal n; both terminal currents are
    positive into the component.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Four-residual ideal sensor template.
    """
    label: str = 'VoltageCurrentSensor' if name is None else name
    p_voltage: Var = vf.add_var('p_voltage_' + label)
    n_voltage: Var = vf.add_var('n_voltage_' + label)
    p_current: Var = vf.add_var('p_current_' + label)
    n_current: Var = vf.add_var('n_current_' + label)
    measured_current: Var = vf.add_var('current_' + label)
    measured_voltage: Var = vf.add_var('voltage_' + label)
    variables: tuple[Var, ...] = (p_voltage, n_voltage, p_current, n_current, measured_current, measured_voltage)
    initial: dict[Var, Expr] = dict((variable, Const(0.)) for variable in variables)
    block: Block = Block(name=label,
        in_vars=list((p_voltage, n_voltage)),
        out_vars=list((p_current, n_current, measured_current, measured_voltage)),
        algebraic_vars=list((p_current, n_current, measured_current, measured_voltage)),
        algebraic_eqs=list((p_voltage - n_voltage, p_current + n_current,
                            measured_current - p_current, measured_voltage - n_voltage)),
        init_eqs=initial)
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.NoDevice
    template.block = block
    template.comment = 'Single-phase ideal series-current and voltage-to-ground sensor'
    return template
