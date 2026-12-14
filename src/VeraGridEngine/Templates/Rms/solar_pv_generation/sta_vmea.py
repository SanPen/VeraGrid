# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Voltage magnitude and filtered phasor frequency measurement."""
from __future__ import annotations

import math
from enum import Enum

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class StaVmeaReference(Enum):
    """Select the source measurement reference frame."""

    SYSTEM = 0
    MACHINE = 1


def build_stavmea_template(vf: VarFactory, name: str | None = None,
                            tfe: float = .06, fn: float = 50., angle_0: float = 0.,
                            reference: StaVmeaReference = StaVmeaReference.SYSTEM) -> RmsModelTemplate:
    """Measure magnitude and frequency from the real and imaginary phasor.

    Frequency output is in per unit, as in the source equations. In machine
    reference mode the third input is the machine's per-unit frequency.
    Zero voltage has no defined phasor angle; safe division prevents an
    undefined numerical operation and produces a zero unit-phasor input.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param tfe: Phasor measurement delay in seconds.
    :param fn: Nominal frequency in hertz.
    :param angle_0: Initial phasor angle in radians.
    :param reference: System or reference-machine frame.
    :return: Frequency and voltage measurement template.
    :raises ValueError: Invalid frequency, delay, or reference mode.
    """
    if not all(math.isfinite(value) for value in (tfe, fn, angle_0)) or tfe <= 0. or fn <= 0.:
        raise ValueError('StaVmea requires finite angle and positive delay and frequency')
    elif not isinstance(reference, StaVmeaReference):
        raise ValueError('StaVmea reference must be a StaVmeaReference')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'StaVmea' if name is None else name)
    vr: Var = control.input('VoltageRealPu', Const(math.cos(angle_0)))
    vi: Var = control.input('VoltageImagPu', Const(math.sin(angle_0)))
    delay: Var = control.parameter('Tfe', tfe)
    base_frequency: Var = control.parameter('fn', fn)
    magnitude: Expr = sym.sqrt(vr * vr + vi * vi)
    reference_frequency: Expr = Const(1.)
    vx: Expr = vr
    vy: Expr = vi
    if reference is StaVmeaReference.MACHINE:
        omega: Var = control.input('ReferenceFrequencyPu', Const(1.))
        phase: Var = vf.add_var('ReferenceAngle_' + control.name)
        control.differential(phase, Const(2. * math.pi) * base_frequency * (omega - Const(1.)), Const(0.))
        vx = vr * sym.cos(phase) + vi * sym.sin(phase)
        vy = -vr * sym.sin(phase) + vi * sym.cos(phase)
        reference_frequency = omega
    else:
        pass
    cosphi: Var = vf.add_var('CosPhi_' + control.name)
    sinphi: Var = vf.add_var('SinPhi_' + control.name)
    # The source chooses the larger phasor component as denominator to avoid
    # the zero crossing of the other component.
    dcos: Expr = (sym.safe_divide(vx, magnitude, Const(1.)) - cosphi) / delay
    dsin: Expr = (sym.safe_divide(vy, magnitude, Const(1.)) - sinphi) / delay
    control.differential(cosphi, dcos, Const(math.cos(angle_0)))
    control.differential(sinphi, dsin, Const(math.sin(angle_0)))
    use_cos: Expr = sym.heaviside(sym.abs(cosphi) - sym.abs(sinphi))
    deviation: Expr = (use_cos * sym.safe_divide(dsin, cosphi, Const(1.))
                       + (Const(1.) - use_cos) * sym.safe_divide(-dcos, sinphi, Const(1.)))
    deviation = deviation / (Const(2. * math.pi) * base_frequency)
    measured_voltage: Var = control.algebraic('VoltageMagnitudePu', magnitude, magnitude)
    measured_frequency: Var = control.algebraic('FrequencyPu', reference_frequency + deviation,
                                                 reference_frequency + deviation)
    return control.finish((measured_voltage, measured_frequency), 'OpenIPSL StaVmea voltage and frequency measurement')
