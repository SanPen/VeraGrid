# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL GridFrequencyStep, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase grounded voltage source whose frequency steps at a given time."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_cigre_gfm_grid_frequency_step_template(
    vf: VarFactory,
    name: str | None = None,
    Vbase: float = 6500.0,
    FstepTime: float = 6.0,
    fnorm: float = 60.0,
    deltaF: float = -0.5,
) -> RmsModelTemplate:
    """Build the three-phase grounded voltage source with frequency step.

    Each phase is an ideal voltage source with constant peak amplitude
    ``sqrt(2) * Vbase / sqrt(3)`` and instantaneous frequency stepping from
    ``fnorm`` to ``fnorm + deltaF`` at ``FstepTime``. Integrating the
    instantaneous frequency into per-phase angle states ``phi_A``, ``phi_B``,
    ``phi_C`` (initialized at +120, 0, -120 degrees) keeps the phase angle
    continuous across the frequency step.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Vbase: Base line-to-line RMS voltage in volts.
    :param FstepTime: Time of the frequency step in seconds.
    :param fnorm: Source frequency before the step in hertz.
    :param deltaF: Frequency change at the step in hertz.
    :return: Three-phase frequency-step voltage source RMS template.
    :raises ValueError: Nonfinite or invalid physical parameters.
    """
    values: tuple[float, ...] = (Vbase, FstepTime, fnorm, deltaF)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("GridFrequencyStep parameters must be finite")
    elif Vbase <= 0.0 or FstepTime < 0.0 or fnorm <= 0.0:
        raise ValueError("GridFrequencyStep requires Vbase > 0, FstepTime >= 0, fnorm > 0")
    else:
        pass

    label: str = "GridFrequencyStep" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Runtime parameters exposed in event_dict.
    v_base_var: Var = vf.add_var(f"Vbase_{label}")
    f_step_time_var: Var = vf.add_var(f"FstepTime_{label}")
    f_norm_var: Var = vf.add_var(f"fnorm_{label}")
    delta_f_var: Var = vf.add_var(f"deltaF_{label}")

    event_dict: dict[Var, Expr] = dict()
    event_dict[v_base_var] = Const(float(Vbase))
    event_dict[f_step_time_var] = Const(float(FstepTime))
    event_dict[f_norm_var] = Const(float(fnorm))
    event_dict[delta_f_var] = Const(float(deltaF))

    # Global simulation time variable resolved by the RMS problem compiler.
    time_var: Var = Var("glob_time")

    two_pi: Expr = Const(2.0 * math.pi)
    v_peak: Expr = Const(math.sqrt(2.0 / 3.0)) * v_base_var
    freq_inst: Expr = f_norm_var + delta_f_var * sym.heaviside(time_var - f_step_time_var)

    phase_specs: tuple[tuple[str, float, VarPowerFlowReferenceType, VarPowerFlowReferenceType], ...] = (
        ("A", 2.0943951023932, VarPowerFlowReferenceType.v_A, VarPowerFlowReferenceType.i_A),
        ("B", 0.0, VarPowerFlowReferenceType.v_B, VarPowerFlowReferenceType.i_B),
        ("C", -2.0943951023932, VarPowerFlowReferenceType.v_C, VarPowerFlowReferenceType.i_C),
    )

    in_vars: list[Var] = list()
    out_vars: list[Var] = list()
    state_vars: list[Var] = list()
    state_eqs: list[Expr] = list()
    algebraic_vars: list[Var] = list()
    algebraic_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()

    for phase_name, phase_angle, v_ref, i_ref in phase_specs:
        v_term: Var = vf.add_var(f"v_{phase_name}_{label}", reference=v_ref)
        i_inj: Var = vf.add_var(f"i_{phase_name}_{label}", reference=i_ref)
        phi_state: Var = vf.add_var(f"phi_{phase_name}_{label}")

        in_vars.append(v_term)
        out_vars.append(i_inj)
        external_mapping[v_ref] = v_term
        external_mapping[i_ref] = i_inj

        # Continuous phase angle integration: d(phi)/dt = 2*pi*f(t).
        state_vars.append(phi_state)
        state_eqs.append(two_pi * freq_inst)

        # Ideal voltage source enforces terminal voltage; i_inj is solved by KCL.
        algebraic_vars.append(i_inj)
        algebraic_eqs.append(v_term - v_peak * sym.sin(phi_state))

        init_eqs[phi_state] = Const(phase_angle)
        init_eqs[v_term] = v_peak * Const(math.sin(phase_angle))
        init_eqs[i_inj] = Const(0.0)

    block: Block = Block(
        name=label,
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        event_dict=event_dict,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    template.block = block
    return template
