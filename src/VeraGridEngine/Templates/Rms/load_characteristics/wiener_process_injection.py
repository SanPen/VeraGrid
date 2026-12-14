# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WienerProcessInjection, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""WienerProcessInjection model (integrated white Gaussian noise)."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.load_characteristics.white_noise_injection import (
    add_normal_noise_stage,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_wiener_process_injection_template(
    vf: VarFactory,
    name: str | None = None,
    active_mu: float = 0.0,
    active_sigma: float = 0.01,
    sample_period: float = 0.02,
) -> RmsModelTemplate:
    """Build the WienerProcessInjection RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param active_mu: Expectation value of active power noise.
    :param active_sigma: Standard deviation of active power noise.
    :param sample_period: Noise sample period in seconds.
    :return: WienerProcessInjection signal-generator template with output ``y``.
    :raises ValueError: Invalid noise parameters.
    """
    instance_name: str = "WienerProcessInjection" if name is None else name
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
    # WienerProcessInjection equations:
    #   initial equation: y = 0;
    #   equation: der(y) = noise_gen.y;
    y: Var = vf.add_var(f"y_{instance_name}")
    control.differential(state=y, derivative=noise_y, initial=Const(0.0))
    return control.finish((y,), "OpenIPSL WienerProcessInjection")
