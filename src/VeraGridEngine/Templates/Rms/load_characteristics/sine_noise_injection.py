# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL SineNoiseInjection, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""SineNoiseInjection model (white Gaussian noise plus sine wave)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.load_characteristics.white_noise_injection import (
    add_normal_noise_stage,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_sine_noise_injection_template(
    vf: VarFactory,
    name: str | None = None,
    active_mu: float = 0.0,
    active_sigma: float = 0.01,
    sample_period: float = 0.02,
    amplitude: float = 1.0,
    freq_hz: float = 1.0,
    phase: float = 0.0,
    offset: float = 0.0,
    start_time: float = 0.0,
) -> RmsModelTemplate:
    """Build the SineNoiseInjection RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param active_mu: Expectation value of active power noise.
    :param active_sigma: Standard deviation of active power noise.
    :param sample_period: Noise sample period in seconds.
    :param amplitude: Amplitude of the sine wave.
    :param freq_hz: Frequency of the sine wave in hertz.
    :param phase: Phase of the sine wave in radians.
    :param offset: Constant offset of the sine wave.
    :param start_time: Start time of the sine wave in seconds.
    :return: SineNoiseInjection signal-generator template with output ``y``.
    :raises ValueError: Nonfinite or invalid parameters.
    """
    # Validate sine-wave parameters before constructing symbolic nodes.
    sine_params: tuple[float, ...] = (amplitude, freq_hz, phase, offset, start_time)
    if not all(math.isfinite(value) for value in sine_params):
        raise ValueError("SineNoiseInjection sine parameters must be finite")
    elif freq_hz < 0.0:
        raise ValueError("SineNoiseInjection frequency freq_hz must be nonnegative")
    else:
        pass

    instance_name: str = "SineNoiseInjection" if name is None else name
    control: ControlRealization = ControlRealization(vf, instance_name)
    glob_time: Var = vf.add_var("glob_time")
    # BaseClass uses NormalNoise with default startTime = 0.0.
    noise_y: Var = add_normal_noise_stage(
        control=control,
        glob_time=glob_time,
        active_mu=active_mu,
        active_sigma=active_sigma,
        sample_period=sample_period,
        noise_start_time=0.0,
    )

    amp_var: Var = control.parameter("amplitude", amplitude)
    freq_var: Var = control.parameter("freqHz", freq_hz)
    phase_var: Var = control.parameter("phase", phase)
    offset_var: Var = control.parameter("offset", offset)
    start_var: Var = control.parameter("startTime", start_time)

    # Modelica.Blocks.Sources.Sine:
    # y = offset + (if time < startTime then 0 else amplitude * sin(2*pi*f*(time - startTime) + phase))
    sine_gate: Expr = Const(1.0) - sym.heaviside(start_var - glob_time)
    sine_expr: Expr = offset_var + sine_gate * amp_var * sym.sin(
        Const(2.0 * math.pi) * freq_var * (glob_time - start_var) + phase_var
    )
    init_gate: Expr = Const(1.0) - sym.heaviside(start_var - Const(0.0))
    init_sine: Expr = offset_var + init_gate * amp_var * sym.sin(
        Const(2.0 * math.pi) * freq_var * (Const(0.0) - start_var) + phase_var
    )
    sine_y: Var = control.algebraic("sine_y", sine_expr, init_sine)

    # SineNoiseInjection equation: y = noise_gen.y + sine.y.
    y: Var = control.algebraic("y", noise_y + sine_y, init_sine)
    return control.finish((y,), "OpenIPSL SineNoiseInjection")
