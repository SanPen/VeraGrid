# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WhiteNoiseInjection, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""WhiteNoiseInjection model (direct white Gaussian noise signal)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Utils.procedural_logic import PeriodicSampleLogic


def add_normal_noise_stage(
    control: ControlRealization,
    glob_time: Var,
    active_mu: float,
    active_sigma: float,
    sample_period: float,
    noise_start_time: float,
) -> Var:
    """Build the BaseClass Modelica.Blocks.Noise.NormalNoise stage.

    A periodic sample-and-hold updates a Box-Muller Gaussian draw every
    ``sample_period`` seconds, while a Heaviside gate keeps the output at zero
    for ``time < noise_start_time``.

    :param control: Control realization owning parameters and equations.
    :param glob_time: Shared global simulation time variable.
    :param active_mu: Expectation value of the Gaussian noise.
    :param active_sigma: Standard deviation of the Gaussian noise.
    :param sample_period: Positive sampling interval in seconds.
    :param noise_start_time: Start time of noise generation in seconds.
    :return: Algebraic noise output signal ``noise_gen.y``.
    :raises ValueError: Nonfinite parameters, negative sigma, or nonpositive period.
    """
    # Validate noise parameters up front so runtime sampling never sees NaN or zero period.
    if not (
        math.isfinite(active_mu)
        and math.isfinite(active_sigma)
        and math.isfinite(sample_period)
        and math.isfinite(noise_start_time)
    ):
        raise ValueError("Noise parameters must be finite")
    elif active_sigma < 0.0:
        raise ValueError("Noise standard deviation active_sigma must be nonnegative")
    elif sample_period <= 0.0:
        raise ValueError("Noise sample_period must be positive")
    else:
        pass

    mu_var: Var = control.parameter("active_mu", active_mu)
    sigma_var: Var = control.parameter("active_sigma", active_sigma)
    start_var: Var = control.parameter("noise_startTime", noise_start_time)
    # PeriodicSampleLogic mutates this held parameter only at sample boundaries,
    # keeping Newton-Raphson residuals smooth within every time step.
    sampled_noise: Var = control.parameter("noise_gen_sample", 0.0)

    # Box-Muller transform maps two independent uniform draws in [0, 1) to N(0, 1);
    # clamping u1 away from zero avoids log(0).
    u1: Expr = sym.max(sym.rand(Const(0.0)), Const(1.0e-15))
    u2: Expr = sym.rand(Const(0.0))
    standard_normal: Expr = sym.sqrt(Const(-2.0) * sym.log(u1)) * sym.cos(
        Const(2.0 * math.pi) * u2
    )
    gaussian_draw: Expr = mu_var + sigma_var * standard_normal

    control.block.procedural_logic.append(
        PeriodicSampleLogic(
            output_var_name=sampled_noise.name,
            output_var_uid=sampled_noise.uid,
            source_expr=gaussian_draw,
            sample_period=sample_period,
            name="NormalNoise_" + control.name,
        )
    )

    # heaviside(start - t) is 1 for t < start and 0 for t >= start (since heaviside(0) = 0).
    active_gate: Expr = Const(1.0) - sym.heaviside(start_var - glob_time)
    initial_gate: Expr = Const(1.0) - sym.heaviside(start_var - Const(0.0))
    noise_y: Var = control.algebraic(
        "noise_gen_y",
        active_gate * sampled_noise,
        initial_gate * Const(0.0),
    )
    return noise_y


def build_white_noise_injection_template(
    vf: VarFactory,
    name: str | None = None,
    active_mu: float = 0.0,
    active_sigma: float = 0.01,
    sample_period: float = 0.02,
    start_time: float = 0.1,
) -> RmsModelTemplate:
    """Build the WhiteNoiseInjection RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param active_mu: Expectation value of active power noise.
    :param active_sigma: Standard deviation of active power noise.
    :param sample_period: Noise sample period in seconds.
    :param start_time: Noise generator start time in seconds (default 0.1).
    :return: WhiteNoiseInjection signal-generator template with output ``y``.
    :raises ValueError: Invalid noise parameters.
    """
    instance_name: str = "WhiteNoiseInjection" if name is None else name
    control: ControlRealization = ControlRealization(vf, instance_name)
    glob_time: Var = vf.add_var("glob_time")
    noise_y: Var = add_normal_noise_stage(
        control=control,
        glob_time=glob_time,
        active_mu=active_mu,
        active_sigma=active_sigma,
        sample_period=sample_period,
        noise_start_time=start_time,
    )
    # WhiteNoiseInjection equation: y = noise_gen.y.
    y: Var = control.algebraic("y", noise_y, Const(0.0))
    return control.finish((y,), "OpenIPSL WhiteNoiseInjection")
