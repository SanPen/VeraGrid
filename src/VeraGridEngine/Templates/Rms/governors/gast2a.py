# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""PSS/E GAST2A gas-turbine governor equations."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import ResetOnRisingEdgeLogic, delay, reset
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class Gast2aParameters:
    """Store the 31 ordered GAST2A source constants."""

    __slots__ = (
        'w', 'x', 'y', 'z', 'etd', 'tcd', 'trate', 't', 'maximum', 'minimum',
        'ecr', 'k3', 'a', 'b', 'c', 'tauf', 'kf', 'k5', 'k4', 't3', 't4',
        'taut', 't5', 'af1', 'bf1', 'af2', 'bf2', 'cf2', 'tr', 'k6', 'tc',
    )

    def __init__(
            self,
            w: float = 20.0,
            x: float = 0.1,
            y: float = 0.2,
            z: int = 1,
            etd: float = 0.04,
            tcd: float = 0.1,
            trate: float = 100.0,
            t: float = 0.04,
            maximum: float = 1.0,
            minimum: float = 0.0,
            ecr: float = 0.04,
            k3: float = 1.0,
            a: float = 1.0,
            b: float = 0.1,
            c: float = 1.0,
            tauf: float = 0.3,
            kf: float = 0.0,
            k5: float = 0.5,
            k4: float = 0.5,
            t3: float = 0.5,
            t4: float = 0.1,
            taut: float = 0.2,
            t5: float = 0.1,
            af1: float = 0.0,
            bf1: float = 0.0,
            af2: float = 1.6,
            bf2: float = 1.0,
            cf2: float = 0.0,
            tr: float = 1.0,
            k6: float = 0.0,
            tc: float = 1.0,
    ) -> None:
        """Store constants in source record order.

        :param w: Governor gain on turbine base.
        :param x: Governor lead time in seconds.
        :param y: Governor lag time in seconds.
        :param z: Governor selector, one for droop or zero for isochronous.
        :param etd: Turbine exhaust delay in seconds.
        :param tcd: Gas-turbine dynamic lag in seconds.
        :param trate: Turbine rating in MW.
        :param t: Fuel-controller delay in seconds.
        :param maximum: Speed-governor maximum on turbine base.
        :param minimum: Speed-governor minimum on turbine base.
        :param ecr: Combustor delay in seconds.
        :param k3: Fuel-control gain.
        :param a: Valve-positioner numerator gain.
        :param b: Valve-positioner derivative coefficient.
        :param c: Valve-positioner proportional coefficient.
        :param tauf: Fuel-system lag in seconds.
        :param kf: Fuel-flow feedback gain.
        :param k5: Dynamic radiation-shield gain.
        :param k4: Direct radiation-shield gain.
        :param t3: Radiation-shield lag in seconds.
        :param t4: Thermocouple lag in seconds.
        :param taut: Temperature-controller integral time in seconds.
        :param t5: Temperature-controller lead time in seconds.
        :param af1: Turbine f1 fuel coefficient.
        :param bf1: Turbine f1 speed coefficient.
        :param af2: Turbine f2 fuel intercept.
        :param bf2: Turbine f2 fuel coefficient.
        :param cf2: Turbine f2 speed coefficient.
        :param tr: Rated turbine exhaust temperature.
        :param k6: Minimum fuel-flow term.
        :param tc: Temperature-control reference.
        """
        self.w: float = w
        self.x: float = x
        self.y: float = y
        self.z: int = z
        self.etd: float = etd
        self.tcd: float = tcd
        self.trate: float = trate
        self.t: float = t
        self.maximum: float = maximum
        self.minimum: float = minimum
        self.ecr: float = ecr
        self.k3: float = k3
        self.a: float = a
        self.b: float = b
        self.c: float = c
        self.tauf: float = tauf
        self.kf: float = kf
        self.k5: float = k5
        self.k4: float = k4
        self.t3: float = t3
        self.t4: float = t4
        self.taut: float = taut
        self.t5: float = t5
        self.af1: float = af1
        self.bf1: float = bf1
        self.af2: float = af2
        self.bf2: float = bf2
        self.cf2: float = cf2
        self.tr: float = tr
        self.k6: float = k6
        self.tc: float = tc


def _gast2a_transport(control: ControlRealization, name: str, source: Expr,
                      duration: float, initial: Expr) -> Expr:
    """Delay a signal using accepted-step history, or bypass a zero delay.

    :param control: Controller owning the signal and its procedural history.
    :param name: Unique local identifier for this transport path.
    :param source: Signal entering the transport delay.
    :param duration: Delay in seconds.
    :param initial: Initial steady signal value.
    :return: Delayed signal expression.
    """
    if duration == 0.0:
        return source
    else:
        source_var: Var = control.algebraic(name + 'Input', source, initial)
        duration_var: Var = control.parameter(name + 'Time', duration)
        output: Var = control.vf.add_var(name + 'Output_' + control.name)
        control.block.mode_dict[output] = initial
        control.block.init_eqs[output] = initial
        control.block.procedural_logic.append(delay(source_var, duration_var, output, name=name))
        return output


def build_gast2a_template(
        vf: VarFactory,
        name: str,
        parameters: Gast2aParameters | None = None,
        initial_mechanical_power_pu: float = 0.8,
        initial_speed_deviation_pu: float = 0.0,
        initial_power_input: Var | None = None,
        sampled_transport_delays: bool = False,
) -> RmsModelTemplate:
    """Build the GAST2A speed, fuel, temperature and turbine chain.

    The source transport-delay option uses accepted-step sampled signal history
    and holds the last sample at or before the delayed time; it does not
    interpolate between samples, so timing accuracy depends on the solver step.
    The default catalogue realization uses two first-order lag stages per delay.
    Temperature-control takeover is applied on the
    first accepted step after the error changes sign, without event localization.
    With a symbolic shaft-power input, the host must verify fuel-flow, governor
    limits and the temperature equilibrium after resolving the operating point.

    :param sampled_transport_delays: Use sampled transport delays instead of the legacy lag approximation.
    :param vf: Symbol factory owning the model equations.
    :param name: Unique model instance name.
    :param parameters: The 31 source constants; defaults form a test operating point.
    :param initial_mechanical_power_pu: Solved shaft power on turbine rating.
    :param initial_speed_deviation_pu: Solved speed minus synchronous speed.
    :param initial_power_input: Optional symbolic shaft power on turbine base.
    :return: A two-input, one-output governor on turbine power base.
    :raises ValueError: Source values or the requested equilibrium are infeasible.
    """
    p: Gast2aParameters = Gast2aParameters() if parameters is None else parameters
    values: tuple[float, ...] = (
        p.w, p.x, p.y, float(p.z), p.etd, p.tcd, p.trate, p.t, p.maximum,
        p.minimum, p.ecr, p.k3, p.a, p.b, p.c, p.tauf, p.kf, p.k5, p.k4,
        p.t3, p.t4, p.taut, p.t5, p.af1, p.bf1, p.af2, p.bf2, p.cf2,
        p.tr, p.k6, p.tc, initial_mechanical_power_pu,
        initial_speed_deviation_pu,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('GAST2A constants and operating point must be finite')
    elif p.w <= 0.0 or p.y <= 0.0 or p.z not in (0, 1):
        raise ValueError('GAST2A requires positive W/Y and Z equal to zero or one')
    elif p.trate <= 0.0 or p.minimum >= p.maximum:
        raise ValueError('GAST2A turbine rating and governor limits are invalid')
    elif min(p.etd, p.tcd, p.t, p.ecr, p.x) < 0.0:
        raise ValueError('GAST2A governor and delay times must be nonnegative')
    elif min(p.k3, p.a, p.b, p.c, p.tauf, p.t3, p.t4, p.taut, p.t5) <= 0.0:
        raise ValueError('GAST2A fuel, valve and temperature time constants must be positive')
    elif initial_mechanical_power_pu <= 0.0 or 1.0 + initial_speed_deviation_pu <= 0.0:
        raise ValueError('GAST2A initial mechanical power and absolute speed must be positive')
    else:
        pass

    # The turbine f2 relation uniquely determines steady fuel when BF2 is nonzero.
    absolute_speed: float = 1.0 + initial_speed_deviation_pu
    if p.bf2 == 0.0 and initial_power_input is not None:
        raise ValueError('Symbolic GAST2A initialization requires nonzero BF2')
    elif p.bf2 == 0.0:
        if not math.isclose(
                initial_mechanical_power_pu / absolute_speed,
                p.af2 - p.cf2 * initial_speed_deviation_pu,
                rel_tol=0.0, abs_tol=1e-9):
            raise ValueError('GAST2A BF2=0 cannot match the requested shaft power')
        else:
            initial_fuel_flow: float = 1.0
    else:
        initial_fuel_flow = (
            p.af2 - p.cf2 * initial_speed_deviation_pu
            - initial_mechanical_power_pu / absolute_speed
        ) / p.bf2
    if initial_power_input is None and (not math.isfinite(initial_fuel_flow) or initial_fuel_flow < 0.0):
        raise ValueError('GAST2A requested power implies an invalid steady fuel flow')
    else:
        pass

    # Back-solve the bounded governor demand through the valve and fuel feedback.
    initial_governor_output: float = (
        initial_fuel_flow * p.c / p.a - p.k6 + p.kf * initial_fuel_flow
    ) / (p.k3 * absolute_speed)
    if initial_power_input is None and not p.minimum <= initial_governor_output <= p.maximum:
        raise ValueError('GAST2A shaft power is outside the source governor limits')
    else:
        pass

    # The steady temperature chain must agree with the recorded TC reference.
    initial_f1: float = (
        p.tr - p.af1 * (1.0 - initial_fuel_flow)
        - p.bf1 * initial_speed_deviation_pu
    )
    initial_temperature: float = (p.k4 + p.k5) * initial_f1
    if initial_power_input is None and not math.isclose(initial_temperature, p.tc, rel_tol=0.0, abs_tol=1e-7):
        raise ValueError('GAST2A initial turbine temperature must match TC')
    else:
        pass

    control: ControlRealization = ControlRealization(vf, name)
    speed: Var = control.input('SpeedDeviationPu', Const(initial_speed_deviation_pu))
    initial_power: Expr = Const(initial_mechanical_power_pu)
    if initial_power_input is not None:
        control.block.in_vars.append(initial_power_input)
        control.block.init_eqs[initial_power_input] = Const(initial_mechanical_power_pu)
        initial_power = initial_power_input
    else:
        pass
    fuel_initial: Expr = ((Const(p.af2 - p.cf2 * initial_speed_deviation_pu)
                           - initial_power / Const(absolute_speed)) / Const(p.bf2)
                          if p.bf2 != 0.0 else Const(initial_fuel_flow))
    governor_initial: Expr = ((fuel_initial * Const(p.c / p.a + p.kf) - Const(p.k6))
                              / Const(p.k3 * absolute_speed))
    f1_initial: Expr = (Const(p.tr - p.bf1 * initial_speed_deviation_pu)
                        - Const(p.af1) * (Const(1.0) - fuel_initial))
    temperature_initial: Expr = Const(p.k4 + p.k5) * f1_initial
    reference_value: float = (
        initial_speed_deviation_pu
        if p.z == 0 else initial_speed_deviation_pu + initial_governor_output / p.w
    )
    reference: Var = control.input('GovernorReferencePu', Const(reference_value))
    control.block.init_eqs[reference] = (Const(initial_speed_deviation_pu) if p.z == 0 else
                                        Const(initial_speed_deviation_pu) + governor_initial / Const(p.w))
    governor_error: Expr = reference - speed
    if p.z == 0:
        governor_integrator: Var = vf.add_var(f'GAST2AGovernorIntegralPu_{name}')
        control.differential(
            governor_integrator, p.w / p.y * governor_error,
            governor_initial, Const(p.minimum), Const(p.maximum),
        )
        governor_output: Var = control.algebraic(
            'SpeedGovernorPu',
            sym.hard_sat(
                governor_integrator + Const(p.w * p.x / p.y) * governor_error,
                Const(p.minimum), Const(p.maximum),
            ),
            governor_initial,
        )
    else:
        governor_output = control.bounded_lead_lag(
            'SpeedGovernorPu', Const(p.w) * governor_error,
            Const(p.x), Const(p.y), p.x, p.y,
            governor_initial, Const(p.minimum), Const(p.maximum),
        )

    # Temperature control is a feedback override, so declare its memory before
    # the fuel chain that it controls.
    thermocouple: Var = vf.add_var(f'GAST2AThermocoupleTemperature_{name}')
    temperature_integrator: Var = vf.add_var(f'GAST2ATemperatureIntegratorPu_{name}')
    temperature_error: Expr = Const(p.tc) - thermocouple
    control.differential(
        temperature_integrator, temperature_error / Const(p.taut),
        governor_initial,
    )
    # On a falling temperature error, align the PI output with the speed
    # governor before temperature control takes over the low-value selector.
    takeover: ResetOnRisingEdgeLogic = reset(
        temperature_integrator, temperature_error < Const(0.0),
        governor_output - Const(p.t5 / p.taut) * temperature_error,
        name='TemperatureTakeover_' + name)
    takeover.accepted_boundary_only = True
    control.block.procedural_logic.append(takeover)
    temperature_command: Expr = sym.min(
        temperature_integrator + Const(p.t5 / p.taut) * temperature_error,
        Const(p.maximum),
    )
    selected_control: Var = control.algebraic(
        'SelectedFuelControlPu', sym.min(governor_output, temperature_command),
        governor_initial,
    )

    # Keep the legacy catalogue realization while DYR uses transport history.
    fuel_control_delay_2: Expr
    if sampled_transport_delays:
        fuel_control_delay_2 = _gast2a_transport(
            control, 'FuelControlDelay', selected_control * (Const(1.0) + speed),
            p.t, governor_initial * Const(absolute_speed))
    else:
        fuel_control_delay_1: Var = control.lag(
            'FuelControlDelay1Pu',
            selected_control * (Const(1.0) + speed), Const(p.t / 2.0), p.t / 2.0,
            governor_initial * Const(absolute_speed),
        )
        fuel_control_delay_2 = control.lag(
            'FuelControlDelay2Pu', fuel_control_delay_1,
            Const(p.t / 2.0), p.t / 2.0,
            governor_initial * Const(absolute_speed),
        )
    valve_input: Expr = Const(p.k3) * fuel_control_delay_2 + Const(p.k6)
    fuel_flow: Var = vf.add_var(f'FuelFlowPu_{name}')
    valve_input = valve_input - Const(p.kf) * fuel_flow
    valve_positioner: Var = vf.add_var(f'GAST2AValvePositionerPu_{name}')
    control.differential(
        valve_positioner,
        (Const(p.a) * valve_input - Const(p.c) * valve_positioner) / Const(p.b),
        fuel_initial,
    )
    control.lag(
        'FuelFlowPu', valve_positioner, Const(p.tauf), p.tauf,
        fuel_initial, output=fuel_flow,
    )

    combustor_delay_2: Expr
    if sampled_transport_delays:
        combustor_delay_2 = _gast2a_transport(control, 'CombustorDelay', fuel_flow, p.ecr, fuel_initial)
    else:
        combustor_delay_1: Var = control.lag(
            'CombustorDelay1Pu', fuel_flow, Const(p.ecr / 2.0), p.ecr / 2.0,
            fuel_initial,
        )
        combustor_delay_2 = control.lag(
            'CombustorDelay2Pu', combustor_delay_1,
            Const(p.ecr / 2.0), p.ecr / 2.0,
            fuel_initial,
        )
    turbine_fuel: Var = control.lag(
        'TurbineDynamicsFuelPu', combustor_delay_2,
        Const(p.tcd), p.tcd, fuel_initial,
    )
    turbine_power_function: Expr = (
        Const(p.af2) - Const(p.bf2) * turbine_fuel
        - Const(p.cf2) * speed
    )
    turbine_output: Var = control.algebraic(
        'TurbinePowerFunctionPu', turbine_power_function,
        initial_power / Const(absolute_speed),
    )
    mechanical_power: Var = control.algebraic(
        'MechanicalPowerPu', turbine_output * (Const(1.0) + speed),
        initial_power,
    )

    turbine_temperature_expr: Expr
    if sampled_transport_delays:
        undelayed_temperature: Expr = (Const(p.tr) - Const(p.af1) * (Const(1.0) - combustor_delay_2)
                                       - Const(p.bf1) * speed)
        turbine_temperature_expr = _gast2a_transport(
            control, 'TurbineExhaustDelay', undelayed_temperature, p.etd, f1_initial)
    else:
        exhaust_delay_1: Var = control.lag(
            'TurbineExhaustDelay1Pu', combustor_delay_2,
            Const(p.etd / 2.0), p.etd / 2.0, fuel_initial,
        )
        exhaust_delay_2: Var = control.lag(
            'TurbineExhaustDelay2Pu', exhaust_delay_1,
            Const(p.etd / 2.0), p.etd / 2.0, fuel_initial,
        )
        turbine_temperature_expr = (Const(p.tr) - Const(p.af1) * (Const(1.0) - exhaust_delay_2)
                                    - Const(p.bf1) * speed)
    turbine_temperature: Var = control.algebraic(
        'TurbineTemperature',
        turbine_temperature_expr,
        f1_initial,
    )
    radiation_memory: Var = control.lag(
        'RadiationShieldMemory', turbine_temperature,
        Const(p.t3), p.t3, f1_initial,
    )
    radiation_temperature: Var = control.algebraic(
        'RadiationShieldTemperature',
        Const(p.k4) * turbine_temperature + Const(p.k5) * radiation_memory,
        temperature_initial,
    )
    control.lag(
        'ThermocoupleTemperature', radiation_temperature,
        Const(p.t4), p.t4, temperature_initial, output=thermocouple,
    )
    return control.finish(
        (mechanical_power,),
        'PSS/E GAST2A gas turbine, fuel control and exhaust-temperature limits.',
    )
