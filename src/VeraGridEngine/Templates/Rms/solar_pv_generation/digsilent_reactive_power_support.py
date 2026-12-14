# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ReactivePowerSupport, copyright 2016-2026
# Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Reactive power support for FRT in PV plants."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_sld_wind_v import (
    build_sld_wind_v_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import pickup_dropoff
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _attach_subblock(parent: Block, sub_block: Block, inputs: list[Var]) -> list[Var]:
    """Connect a child template block's inputs to parent signals and attach it.

    :param parent: Parent composite block.
    :param sub_block: Child template block to connect and attach.
    :param inputs: Parent expressions/variables matching sub_block.in_vars.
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


def build_reactive_power_support_template(
    vf: VarFactory,
    name: str | None = None,
    iq_max: float = 1.0,
    iq_min: float = -1.0,
    i_eeg: bool = False,
    deadband: float = 0.1,
    k_frt: float = 2.0,
    i0: float = -0.2,
) -> RmsModelTemplate:
    """Build the PV reactive power FRT support controller.

    Instantiates SLDWindV for the SDLWindV characteristic and implements the
    Picdro pickup and dropoff timer cascade.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param iq_max: Maximum reactive current limit in per unit.
    :param iq_min: Minimum reactive current limit in per unit.
    :param i_eeg: Characteristic selection (True for TC2007, False for SDLWindV).
    :param deadband: Voltage deviation deadband in per unit.
    :param k_frt: Proportional gain for dynamic AC voltage support.
    :param i0: Initial reactive current in per unit.
    :return: Single-input (duac), single-output (iq) controller template.
    :raises ValueError: Nonfinite parameters, negative deadband, or invalid limits.
    """
    values: tuple[float, ...] = (iq_max, iq_min, deadband, k_frt, i0)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("ReactivePowerSupport parameters must be finite")
    elif deadband < 0.0:
        raise ValueError("ReactivePowerSupport deadband must be nonnegative")
    elif iq_min > iq_max:
        raise ValueError("ReactivePowerSupport iq_min must not exceed iq_max")
    else:
        pass

    instance_name: str = "ReactivePowerSupport" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    iq_max_var: Var = c.parameter("iq_max", iq_max)
    iq_min_var: Var = c.parameter("iq_min", iq_min)
    deadband_var: Var = c.parameter("Deadband", deadband)
    k_frt_var: Var = c.parameter("K_FRT", k_frt)
    i0_var: Var = c.parameter("i0", i0)
    t_drop: float = 0.0 if i_eeg else 0.5
    t_drop_var: Var = c.parameter("Tdrop", t_drop)

    # Open input: AC voltage deviation duac (zero at equilibrium).
    duac: Var = c.input("duac", Const(0.0))

    # Voltage deadband and pickup/dropoff relay (Picdro with Tpick=0).
    dead_zone: Var = c.algebraic(
        "DeadZone",
        sym.max(duac - deadband_var, Const(0.0)) + sym.min(duac + deadband_var, Const(0.0)),
        Const(0.0),
    )
    trip_var: Var = vf.add_var(name=f"picdro_trip_{instance_name}")
    picked_up: Var = vf.add_var(name=f"picdro_pickup_{instance_name}")
    c.block.mode_dict[picked_up] = Const(0.0)
    c.block.mode_dict[trip_var] = Const(0.0)
    # Match the source's cascaded pickup and dropoff timers.
    c.block.procedural_logic.append(pickup_dropoff(
        picked_up, sym.abs(dead_zone) >= Const(0.0), Const(1e-8), Const(0.0)))
    c.block.procedural_logic.append(pickup_dropoff(
        trip_var, picked_up, Const(0.0), t_drop_var + Const(1e-8)))

    # Sub-model SLDWindV for the SDLWindV FRT characteristic.
    sld_wind_v: RmsModelTemplate = build_sld_wind_v_template(
        vf,
        name=f"{instance_name}_sLDWindV",
        deadband=deadband,
        k_frt=k_frt,
    )
    sld_outputs: list[Var] = _attach_subblock(c.block, sld_wind_v.block, [duac])
    sld_diq: Var = sld_outputs[0]

    # Select between TC2007 (i_EEG=True) and SDLWindV (i_EEG=False), gated by Picdro trip.
    if i_eeg:
        frt_support: Expr = trip_var * (k_frt_var * dead_zone)
    else:
        frt_support = trip_var * sld_diq

    # Add initial reactive current i0 and clip to [iq_min, iq_max].
    iq_expr: Expr = sym.hard_sat(frt_support + i0_var, iq_min_var, iq_max_var)
    iq: Var = c.algebraic("iq", iq_expr, sym.hard_sat(i0_var, iq_min_var, iq_max_var))

    return c.finish((iq,), "DIgSILENT PV reactive power FRT support")
