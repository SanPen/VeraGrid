# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Type-3 wind turbine aerodynamic and one- or two-mass shaft dynamics."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_wt3t1_template(vf: VarFactory, name: str | None = None,
                         vw: float = 1.25, inertia: float = 4.95, damping: float = 0.,
                         kaero: float = .007, theta2: float = 21.98,
                         turbine_fraction: float = 0., shaft_frequency: float = 1.8,
                         shaft_damping: float = 1.5, frequency: float = 60.,
                         initial_speed: float = 0., initial_pitch: float | None = None,
                         initial_power: float = .5,
                         aerodynamic_reference_pitch: float | None = None) -> RmsModelTemplate:
    """Build the aerodynamic torque and selected mechanical shaft representation.

    Speeds are deviations from synchronous speed. The caller supplies the
    operating-point speed, blade angle and electrical power; deriving initial
    pitch from ``vw`` and ``theta2`` requires the host's wind operating-point
    calculation. Both wind initialization parameters are retained as model
    parameters so an assembly can use their source values.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param vw: Initial wind speed on rated-wind base.
    :param inertia: Total turbine and generator inertia in seconds.
    :param damping: Generator speed damping coefficient.
    :param kaero: Aerodynamic pitch-to-power coefficient.
    :param theta2: Blade pitch at twice rated wind speed in degrees.
    :param turbine_fraction: Turbine fraction of total inertia; zero selects one mass.
    :param shaft_frequency: Two-mass torsional natural frequency in hertz.
    :param shaft_damping: Two-mass relative-speed damping coefficient.
    :param frequency: Electrical base frequency in hertz.
    :param initial_speed: Initial rotor-speed deviation in per unit.
    :param initial_pitch: Explicit initial blade angle in degrees, required.
    :param initial_power: Initial electrical power on the machine base.
    :param aerodynamic_reference_pitch: Optional separate aerodynamic pitch reference in degrees.
    :return: Two-input mechanical model with generator and turbine speed outputs.
    :raises ValueError: Invalid physical coefficients or operating point.
    """
    if initial_pitch is None:
        raise ValueError('WT3T1 requires an explicit initial pitch operating point')
    else:
        pass
    reference_pitch: float = initial_pitch if aerodynamic_reference_pitch is None else aerodynamic_reference_pitch
    values: tuple[float, ...] = (reference_pitch, vw, inertia, damping, kaero, theta2, turbine_fraction,
                                 shaft_frequency, shaft_damping, frequency,
                                 initial_speed, initial_pitch, initial_power)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('WT3T1 coefficients must be finite')
    elif not math.isclose((initial_pitch - reference_pitch) * initial_pitch, 0., abs_tol=1e-12):
        raise ValueError('WT3T1 initial pitch must preserve the initial aerodynamic power')
    elif vw < 0 or inertia <= 0 or min(damping, kaero, theta2, shaft_frequency, shaft_damping) < 0:
        raise ValueError('WT3T1 inertia must be positive and physical coefficients nonnegative')
    elif not 0 <= turbine_fraction < 1 or frequency <= 0 or initial_speed <= -1:
        raise ValueError('WT3T1 inertia fraction, base frequency or initial speed is invalid')
    elif turbine_fraction > 0 and shaft_frequency <= 0:
        raise ValueError('WT3T1 two-mass shaft requires positive torsional frequency')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'WT3T1' if name is None else name)
    electrical_power: Var = control.input('ElectricalPowerPu', Const(initial_power))
    pitch: Var = control.input('BladePitchDeg', Const(initial_pitch))
    control.parameter('InitialWindPu', vw)
    control.parameter('PitchAtDoubleWindDeg', theta2)
    h: Var = control.parameter('Inertia', inertia)
    d: Var = control.parameter('Damping', damping)
    aero_gain: Var = control.parameter('AerodynamicGain', kaero)
    fraction: Var = control.parameter('TurbineInertiaFraction', turbine_fraction)
    shaft_freq: Var = control.parameter('ShaftFrequencyHz', shaft_frequency)
    shaft_damp: Var = control.parameter('ShaftDamping', shaft_damping)
    base_frequency: Var = control.parameter('BaseFrequencyHz', frequency)
    speed_start: Var = control.parameter('InitialSpeedDeviationPu', initial_speed)
    control.parameter('InitialPitchDeg', initial_pitch)
    pitch_reference: Var = control.parameter('AerodynamicReferencePitchDeg', reference_pitch)
    power_start: Var = control.parameter('InitialElectricalPowerPu', initial_power)
    # Mechanical input balances the electrical and damping torques at startup.
    torque_start: Expr = power_start / (Const(1.) + speed_start) + d * speed_start
    power_mech_start: Expr = torque_start * (Const(1.) + speed_start)
    generator_speed: Var = vf.add_var('GeneratorSpeedDeviationPu_' + control.name)
    rotor_angle: Var = vf.add_var('RotorAngleDeviationRad_' + control.name)
    turbine_speed: Var
    if turbine_fraction == 0:
        turbine_speed = control.algebraic('TurbineSpeedDeviationPu', generator_speed, speed_start)
        mechanical_power: Expr = power_mech_start - aero_gain * (pitch - pitch_reference) * pitch
        torque: Expr = mechanical_power / (Const(1.) + generator_speed)
        electric_torque: Expr = electrical_power / (Const(1.) + generator_speed)
        control.differential(generator_speed, (torque - electric_torque - d * generator_speed) / (Const(2.) * h), speed_start)
    else:
        turbine_speed = vf.add_var('TurbineSpeedDeviationPu_' + control.name)
        shaft_torque: Var = vf.add_var('ShaftTorquePu_' + control.name)
        relative_speed: Expr = turbine_speed - generator_speed
        mechanical_power = power_mech_start - aero_gain * (pitch - pitch_reference) * pitch
        torque = mechanical_power / (Const(1.) + turbine_speed)
        electric_torque = electrical_power / (Const(1.) + generator_speed)
        turbine_h: Expr = h * fraction
        generator_h: Expr = h * (Const(1.) - fraction)
        stiffness_rate: Expr = (Const(2.) * (Const(2. * math.pi) * shaft_freq) ** Const(2.)
                                * turbine_h * generator_h / h)
        control.differential(generator_speed,
                             (shaft_torque + shaft_damp * relative_speed - electric_torque - d * generator_speed)
                             / (Const(2.) * generator_h), speed_start)
        control.differential(turbine_speed,
                             (torque - shaft_torque - shaft_damp * relative_speed) / (Const(2.) * turbine_h), speed_start)
        control.differential(shaft_torque, stiffness_rate * relative_speed, torque_start)
    control.differential(rotor_angle, Const(2. * math.pi) * base_frequency * (generator_speed - speed_start), Const(0.))
    return control.finish((generator_speed, turbine_speed, rotor_angle), 'Type-3 wind turbine mechanical dynamics')
