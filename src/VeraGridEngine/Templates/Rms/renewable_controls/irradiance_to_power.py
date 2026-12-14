# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL IrradianceToPower, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PV array active power output from irradiance and cell temperature.

The source's internal time tables can be supplied directly, or either signal
can be supplied by an external RMS input port.
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import ScheduledBoundaryLogic
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _time_table(time: Expr, table: tuple[tuple[float, float], ...]) -> Expr:
    """Build the source's linear table with last-two-point extrapolation.

    :param time: Simulation time in seconds.
    :param table: Nonempty time/value pairs; repeated times represent jumps.
    :return: Profile expression with zero output before time zero.
    :raises ValueError: Nonfinite values or unordered time points.
    """
    if not table or any(not math.isfinite(value) for pair in table for value in pair):
        raise ValueError('Irradiance profile table must contain finite values')
    elif any(table[index][0] > table[index + 1][0] for index in range(len(table) - 1)):
        raise ValueError('Irradiance profile times must be nondecreasing')
    elif any(table[index][0] == table[index + 2][0] for index in range(len(table) - 2)):
        raise ValueError('Irradiance profile times may occur at most twice')
    else:
        pass
    # Each time has a left and a right value; adjacent intervals use the
    # right value at their start and the left value at their end.
    times: list[float] = list()
    left: list[float] = list()
    right: list[float] = list()
    for point_time, value in table:
        if times and point_time == times[-1]:
            right[-1] = value
        else:
            times.append(point_time)
            left.append(value)
            right.append(value)
    slopes: list[float] = list((left[index + 1] - right[index]) / (times[index + 1] - times[index])
                               for index in range(len(times) - 1))
    first_slope: float = slopes[0] if slopes else 0.0
    previous_line: Expr = Const(left[0]) + Const(first_slope) * (time - Const(times[0]))
    profile: Expr = previous_line
    for index, point_time in enumerate(times):
        slope: float = slopes[min(index, len(slopes) - 1)] if slopes else 0.0
        next_line: Expr = Const(right[index]) + Const(slope) * (time - Const(point_time))
        # A step at the sample instant selects the post-event value.
        profile = profile + (Const(1.0) - sym.heaviside(Const(point_time) - time)) * (next_line - previous_line)
        previous_line = next_line
    return (Const(1.0) - sym.heaviside(-time)) * profile


def build_irradiance_to_power_template(
    vf: VarFactory,
    name: str | None = None,
    M_b: float = 100000000.0,
    Ypv: float = 1000.0,
    Tcstc: float = 25.0,
    fpv: float = 0.9,
    ap: float = -0.48,
    Gtstc: float = 1000.0,
    solar_radiation_table: tuple[tuple[float, float], ...] | None = None,
    solar_temperature_table: tuple[tuple[float, float], ...] | None = None,
) -> RmsModelTemplate:
    """Build the IrradianceToPower PV power conversion block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param M_b: Equipment apparent power base in VA.
    :param Ypv: Rated capacity of the PV array in W.
    :param Tcstc: PV cell temperature under standard test conditions in degC.
    :param fpv: PV derating factor.
    :param ap: Temperature coefficient of power in 1/degC.
    :param Gtstc: Standard test condition irradiance in W/m^2.
    :param solar_radiation_table: Optional (time, irradiance) profile.
    :param solar_temperature_table: Optional (time, temperature) profile.
    :return: PV power conversion template with ports for profiles not supplied.
    :raises ValueError: Nonfinite parameters or nonpositive ``M_b`` / ``Gtstc``.
    """
    values: tuple[float, float, float, float, float, float] = (M_b, Ypv, Tcstc, fpv, ap, Gtstc)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('IrradianceToPower parameters must be finite')
    elif M_b <= 0.0 or Gtstc <= 0.0:
        raise ValueError('IrradianceToPower requires positive M_b and Gtstc')
    else:
        pass

    instance_name: str = 'IrradianceToPower' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare PV array rating, base, derating, and STC reference parameters.
    m_b: Var = c.parameter('M_b', M_b)
    ypv: Var = c.parameter('Ypv', Ypv)
    tcstc: Var = c.parameter('Tcstc', Tcstc)
    p_fpv: Var = c.parameter('fpv', fpv)
    p_ap: Var = c.parameter('ap', ap)
    gtstc: Var = c.parameter('Gtstc', Gtstc)

    # Keep external ports for unspecified profiles and embed supplied source tables.
    time: Var = vf.add_var('glob_time')
    solar_radiation: Expr
    radiation_initial: Expr
    if solar_radiation_table is None:
        solar_radiation = c.input('SolarRadiation', gtstc)
        radiation_initial = solar_radiation
    else:
        solar_radiation = _time_table(time, solar_radiation_table)
        radiation_initial = _time_table(Const(0.0), solar_radiation_table)
    solar_temperature: Expr
    temperature_initial: Expr
    if solar_temperature_table is None:
        solar_temperature = c.input('SolarArrayTemperature', tcstc)
        temperature_initial = solar_temperature
    else:
        solar_temperature = _time_table(time, solar_temperature_table)
        temperature_initial = _time_table(Const(0.0), solar_temperature_table)

    # Modelica emits time events at table knots, including discontinuities.
    event_times: set[float] = set()
    if solar_radiation_table is not None:
        event_times.update(row[0] for row in solar_radiation_table)
    else:
        pass
    if solar_temperature_table is not None:
        event_times.update(row[0] for row in solar_temperature_table)
    else:
        pass
    if event_times:
        c.block.procedural_logic.append(ScheduledBoundaryLogic(tuple(sorted(event_times)), name=instance_name + '_table'))
    else:
        pass

    # Compute per-unit PV active power output from irradiance ratio and temperature derating.
    p_pv_expr: Expr = (
        (ypv / m_b)
        * p_fpv
        * (solar_radiation / gtstc)
        * (Const(1.0) + p_ap * (solar_temperature - tcstc))
    )
    initial_power: Expr = ((ypv / m_b) * p_fpv * (radiation_initial / gtstc)
                           * (Const(1.0) + p_ap * (temperature_initial - tcstc)))
    p_pv: Var = c.algebraic('Ppv', p_pv_expr, initial_power)

    return c.finish((p_pv,), 'PV array power output from irradiance')
