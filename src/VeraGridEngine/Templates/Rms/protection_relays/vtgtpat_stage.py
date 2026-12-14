# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VTGTPATStage, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.PSSE.Relays.BaseClasses.VTGTPATStage single-stage voltage relay."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.protection_relays.frqtpat_stage import (
    ZeroDelayTrip,
    build_band_trip_stage_template,
)


def build_vtgtpat_stage_template(
    vf: VarFactory,
    name: str | None = None,
    VL: float = 0.0,
    VU: float = 999.0,
    TP: float = 0.0,
    TB: float = 0.05,
    zeroDelayTrip: ZeroDelayTrip = ZeroDelayTrip.PSSE,
    tStep: float = 0.001,
    duStep: float = 0.005,
) -> RmsModelTemplate:
    """Build a single-stage under/over-voltage trip relay (PSS/E VTGTPAT stage).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param VL: Lower voltage threshold in pu.
    :param VU: Upper voltage threshold in pu.
    :param TP: Relay pickup time in seconds.
    :param TB: Breaker opening time in seconds.
    :param zeroDelayTrip: Behavior when ``TP = 0`` and ``TB = 0``.
    :param tStep: Trip delay in seconds for ``ZeroDelayTrip.NextStep``.
    :param duStep: Pre-event voltage margin in pu for ``ZeroDelayTrip.PSSE``.
    :return: Single-stage voltage trip relay template.
    :raises ValueError: If thresholds or timing parameters are invalid.
    """
    instance_name: str = "VTGTPATStage" if name is None else name
    return build_band_trip_stage_template(
        vf=vf,
        instance_name=instance_name,
        input_name="V_in",
        lower_name="VL",
        upper_name="VU",
        lower_default=VL,
        upper_default=VU,
        pickup_time_s=TP,
        breaker_time_s=TB,
        zero_delay_trip=zeroDelayTrip,
        t_step=tStep,
        du_step=duStep,
        description="Single-stage under/over-voltage trip logic for PSS/E VTGTPAT",
    )
