# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controller (DIgSILENT), copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Composite controller for PV plants."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_active_power_controller import (
    build_active_power_controller_template,
)
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_current_limiter import (
    build_current_limiter_template,
)
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_reactive_power_support import (
    build_reactive_power_support_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _attach_subblock(parent: Block, sub_block: Block, inputs: list[Var]) -> list[Var]:
    """Connect a child template block's inputs to parent signals and attach it.

    :param parent: Parent composite block.
    :param sub_block: Child template block to connect and attach.
    :param inputs: Parent variables matching ``sub_block.in_vars``.
    :return: Child block output variables.
    """
    in_var: Var
    for in_var in sub_block.in_vars:
        if in_var in sub_block.init_eqs:
            del sub_block.init_eqs[in_var]
        else:
            pass
    sub_block.connect(list(sub_block.in_vars), inputs)
    parent.add(sub_block)
    return list(sub_block.out_vars)


def build_controller_template(
    vf: VarFactory,
    name: str | None = None,
    kp: float = 0.005,
    tip: float = 0.03,
    tr: float = 0.001,
    tmpp: float = 5.0,
    id_min: float = 0.0,
    id_max: float = 1.0,
    u_min: float = 200.0,
    iq_min: float = -1.0,
    iq_max: float = 1.0,
    deadband: float = 0.1,
    k_frt: float = 2.0,
    i_eeg: bool = False,
    max_abs_cur: float = 1.0,
    max_iq: float = 1.0,
    uac0: float = 1.0,
    iq0: float = -0.2,
    id0: float = 0.6,
) -> RmsModelTemplate:
    """Build the PV plant controller.

    Combines MPP DC-voltage tracking delay, AC voltage measurement delay,
    ``ActivePowerController``, ``ReactivePowerSupport``, and ``CurrentLimiter``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param kp: Gain of the active power PI controller.
    :param tip: Integration time constant of the active power PI controller in seconds.
    :param tr: Measurement delay time constant in seconds.
    :param tmpp: MPP tracking delay time constant in seconds.
    :param id_min: Minimum active current limit in per unit.
    :param id_max: Maximum active current limit in per unit.
    :param u_min: Minimum allowed DC voltage in volts.
    :param iq_min: Minimum reactive current limit in per unit.
    :param iq_max: Maximum reactive current limit in per unit.
    :param deadband: Deadband for dynamic AC voltage support in per unit.
    :param k_frt: Gain for dynamic AC voltage support.
    :param i_eeg: Characteristic selection (False for TC2007, True for SDLWindV in Controller.mo).
    :param max_abs_cur: Maximum allowed absolute current in per unit.
    :param max_iq: Maximum absolute reactive current in normal operation in per unit.
    :param uac0: Initial AC voltage magnitude in per unit.
    :param iq0: Initial q-axis current in per unit.
    :param id0: Initial d-axis current in per unit.
    :return: Four-input (vdcref, uac, pred, vdcin), two-output (id_ref, iq_ref) template.
    :raises ValueError: Invalid time constants, limits, or nonfinite parameters.
    """
    values: tuple[float, ...] = (
        kp, tip, tr, tmpp, id_min, id_max, u_min, iq_min, iq_max,
        deadband, k_frt, max_abs_cur, max_iq, uac0, iq0, id0,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("DIgSILENT Controller parameters must be finite")
    elif tr < 0.0 or tmpp < 0.0 or tip < 0.0:
        raise ValueError("DIgSILENT Controller time constants must be nonnegative")
    elif id_min > id_max or iq_min > iq_max:
        raise ValueError("DIgSILENT Controller current limits must be ordered")
    elif deadband < 0.0 or max_abs_cur < 0.0 or max_iq < 0.0:
        raise ValueError("DIgSILENT Controller deadband and current ceilings must be nonnegative")
    else:
        pass

    instance_name: str = "DIgSILENTController" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    tr_var: Var = c.parameter("Tr", tr)
    tmpp_var: Var = c.parameter("Tmpp", tmpp)
    u_min_var: Var = c.parameter("U_min", u_min)
    uac0_var: Var = c.parameter("uac0", uac0)

    # Open inputs: DC voltage reference, AC voltage, FRT power reduction factor, measured DC voltage.
    vdcref: Var = c.input("vdcref", u_min_var)
    uac: Var = c.input("uac", uac0_var)
    pred: Var = c.input("pred", Const(1.0))
    vdcin: Var = c.input("vdcin", u_min_var)

    # DC voltage MPP tracking delay, lower limit U_min, and measurement filter.
    mpp_delay: Var = c.lag("MPPDelay", vdcref, tmpp_var, tmpp, vdcref)
    mpp_lim: Expr = sym.max(mpp_delay, u_min_var)
    dc_err_filter: Var = c.lag("DCErrorFilter", vdcin - mpp_lim, tr_var, tr, Const(0.0))

    # AC voltage measurement delay and deviation from uac0.
    v_meas: Var = c.lag("VoltageMeasurementDelay", uac, tr_var, tr, uac0_var)
    duac: Var = c.algebraic("duac", v_meas - uac0_var, Const(0.0))

    # Sub-model ActivePowerController.
    apc_template: RmsModelTemplate = build_active_power_controller_template(
        vf,
        name=f"{instance_name}_activePowerController",
        k=kp,
        t=tip,
        yo_min=id_min,
        yo_max=id_max,
        id0=id0,
    )
    apc_outputs: list[Var] = _attach_subblock(c.block, apc_template.block, [dc_err_filter, pred])
    id_cmd: Var = apc_outputs[0]

    # Sub-model ReactivePowerSupport.
    rps_template: RmsModelTemplate = build_reactive_power_support_template(
        vf,
        name=f"{instance_name}_reactivePowerSupport",
        iq_max=iq_max,
        iq_min=iq_min,
        i_eeg=i_eeg,
        deadband=deadband,
        k_frt=k_frt,
        i0=iq0,
    )
    rps_outputs: list[Var] = _attach_subblock(c.block, rps_template.block, [duac])
    iq_cmd: Var = rps_outputs[0]

    # Sub-model CurrentLimiter.
    lim_template: RmsModelTemplate = build_current_limiter_template(
        vf,
        name=f"{instance_name}_currentLimiter",
        max_abs_cur=max_abs_cur,
        max_iq=max_iq,
        deadband=deadband,
        i_eeg=i_eeg,
    )
    lim_outputs: list[Var] = _attach_subblock(c.block, lim_template.block, [id_cmd, iq_cmd, duac])
    id_ref: Var = lim_outputs[0]
    iq_ref: Var = lim_outputs[1]

    return c.finish((id_ref, iq_ref), "DIgSILENT PV plant controller")
