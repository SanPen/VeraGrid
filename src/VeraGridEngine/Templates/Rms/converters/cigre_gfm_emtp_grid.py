# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL EMTPGrid, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase Thevenin equivalent of the grid for EMT/RMS benchmark tests."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_cigre_gfm_emtp_grid_template(
    vf: VarFactory,
    name: str | None = None,
    Vbase: float = 6500.0,
    f: float = 60.0,
    Rpos: float = 0.1953,
    Xpos: float = 3.3200,
) -> RmsModelTemplate:
    """Build the three-phase Thevenin grid equivalent (EMTPGrid).

    Per phase, an ideal voltage source driven by a sine of peak value
    ``sqrt(2) * Vbase / sqrt(3)`` and frequency ``f`` (phase angles +120 deg
    for A, 0 deg for B, -120 deg for C) passes through a 0.1 ms first-order
    lag behind series resistance ``Rpos`` and inductance
    ``Xpos / (2 * pi * f)`` with grounded neutral. Terminal currents ``i_A``,
    ``i_B``, ``i_C`` follow the device-to-bus injection convention.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Vbase: Base line-to-line RMS voltage in volts.
    :param f: Grid frequency in hertz.
    :param Rpos: Source positive-sequence resistance in ohms.
    :param Xpos: Source positive-sequence reactance at frequency ``f`` in ohms.
    :return: Three-phase Thevenin grid RMS model template.
    :raises ValueError: Nonfinite or invalid physical parameters.
    """
    values: tuple[float, ...] = (Vbase, f, Rpos, Xpos)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("EMTPGrid parameters must be finite")
    elif Vbase <= 0.0 or f <= 0.0 or Rpos < 0.0 or Xpos <= 0.0:
        raise ValueError("EMTPGrid requires Vbase > 0, f > 0, Rpos >= 0, Xpos > 0")
    else:
        pass

    label: str = "EMTPGrid" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Runtime parameters exposed in event_dict.
    v_base_var: Var = vf.add_var(f"Vbase_{label}")
    freq_var: Var = vf.add_var(f"f_{label}")
    r_pos_var: Var = vf.add_var(f"Rpos_{label}")
    x_pos_var: Var = vf.add_var(f"Xpos_{label}")
    t_lag_var: Var = vf.add_var(f"Tlag_{label}")

    event_dict: dict[Var, Expr] = dict()
    event_dict[v_base_var] = Const(float(Vbase))
    event_dict[freq_var] = Const(float(f))
    event_dict[r_pos_var] = Const(float(Rpos))
    event_dict[x_pos_var] = Const(float(Xpos))
    event_dict[t_lag_var] = Const(0.0001)

    # Global simulation time variable resolved by the RMS problem compiler.
    time_var: Var = Var("glob_time")

    two_pi: Expr = Const(2.0 * math.pi)
    v_peak: Expr = Const(math.sqrt(2.0 / 3.0)) * v_base_var
    inductance: Expr = x_pos_var / (two_pi * freq_var)

    phase_specs: tuple[tuple[str, float, VarPowerFlowReferenceType, VarPowerFlowReferenceType], ...] = (
        ("A", 2.0943951023932, VarPowerFlowReferenceType.v_A, VarPowerFlowReferenceType.i_A),
        ("B", 0.0, VarPowerFlowReferenceType.v_B, VarPowerFlowReferenceType.i_B),
        ("C", -2.0943951023932, VarPowerFlowReferenceType.v_C, VarPowerFlowReferenceType.i_C),
    )

    in_vars: list[Var] = list()
    out_vars: list[Var] = list()
    state_vars: list[Var] = list()
    state_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()

    for phase_name, phase_angle, v_ref, i_ref in phase_specs:
        v_term: Var = vf.add_var(f"v_{phase_name}_{label}", reference=v_ref)
        i_inj: Var = vf.add_var(f"i_{phase_name}_{label}", reference=i_ref)
        e_lag: Var = vf.add_var(f"e_{phase_name}_{label}")

        in_vars.append(v_term)
        out_vars.append(i_inj)
        external_mapping[v_ref] = v_term
        external_mapping[i_ref] = i_inj

        # Ideal sine wave excitation and 0.1 ms first-order lag state.
        u_sine: Expr = v_peak * sym.sin(two_pi * freq_var * time_var + Const(phase_angle))
        de_dt: Expr = (u_sine - e_lag) / t_lag_var

        # Series RL branch equation in injection sign convention:
        # L * di_inj/dt = e_lag - v_term - Rpos * i_inj.
        di_dt: Expr = (e_lag - v_term - r_pos_var * i_inj) / inductance

        state_vars.append(e_lag)
        state_eqs.append(de_dt)
        state_vars.append(i_inj)
        state_eqs.append(di_dt)

        # Initialize at t = 0 equilibrium so all state derivatives are zero.
        e_zero: Expr = v_peak * Const(math.sin(phase_angle))
        init_eqs[e_lag] = e_zero
        init_eqs[i_inj] = Const(0.0)
        init_eqs[v_term] = e_zero

    block: Block = Block(
        name=label,
        state_vars=state_vars,
        state_eqs=state_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        event_dict=event_dict,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    template.block = block
    return template
