# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL GridWithFault, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase grounded voltage source whose amplitude dips for a given time."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_cigre_gfm_grid_with_fault_template(
    vf: VarFactory,
    name: str | None = None,
    Vbase: float = 6500.0,
    Vgrid: float = 1.0,
    FaultVoltage: float = 0.7,
    FaultTime: float = 5.0,
    FaultDuration: float = 0.1,
) -> RmsModelTemplate:
    """Build the three-phase grounded voltage source with a timed amplitude dip.

    Three ideal 60 Hz sinusoidal voltage sources of peak value
    ``sqrt(2) * Vbase / sqrt(3)`` (phase angles +120 deg for A, 0 deg for B,
    -120 deg for C) are multiplied by a per-unit amplitude factor that starts
    at ``Vgrid``, steps to ``FaultVoltage`` at ``FaultTime``, and returns to
    ``Vgrid`` at ``FaultTime + FaultDuration`` through a 0.1 ms first-order lag.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Vbase: Base line-to-line RMS voltage in volts.
    :param Vgrid: Pre- and post-dip per-unit source voltage.
    :param FaultVoltage: Per-unit source voltage during the dip.
    :param FaultTime: Start time of the voltage dip in seconds.
    :param FaultDuration: Duration of the voltage dip in seconds.
    :return: Three-phase voltage-dip source RMS template.
    :raises ValueError: Nonfinite or invalid physical parameters.
    """
    values: tuple[float, ...] = (Vbase, Vgrid, FaultVoltage, FaultTime, FaultDuration)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("GridWithFault parameters must be finite")
    elif Vbase <= 0.0 or Vgrid < 0.0 or FaultVoltage < 0.0 or FaultTime < 0.0 or FaultDuration < 0.0:
        raise ValueError("GridWithFault requires Vbase > 0 and nonnegative voltages/times")
    else:
        pass

    label: str = "GridWithFault" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Runtime parameters exposed in event_dict.
    v_base_var: Var = vf.add_var(f"Vbase_{label}")
    v_grid_var: Var = vf.add_var(f"Vgrid_{label}")
    fault_v_var: Var = vf.add_var(f"FaultVoltage_{label}")
    fault_t_var: Var = vf.add_var(f"FaultTime_{label}")
    fault_dur_var: Var = vf.add_var(f"FaultDuration_{label}")
    t_lag_var: Var = vf.add_var(f"Tlag_{label}")

    event_dict: dict[Var, Expr] = dict()
    event_dict[v_base_var] = Const(float(Vbase))
    event_dict[v_grid_var] = Const(float(Vgrid))
    event_dict[fault_v_var] = Const(float(FaultVoltage))
    event_dict[fault_t_var] = Const(float(FaultTime))
    event_dict[fault_dur_var] = Const(float(FaultDuration))
    event_dict[t_lag_var] = Const(0.0001)

    # Global simulation time variable resolved by the RMS problem compiler.
    time_var: Var = Var("glob_time")

    # Per-unit voltage dip envelope smoothed by the 0.1 ms first-order lag.
    amp_cmd: Expr = v_grid_var + (fault_v_var - v_grid_var) * (
        sym.heaviside(time_var - fault_t_var)
        - sym.heaviside(time_var - (fault_t_var + fault_dur_var))
    )
    amp_state: Var = vf.add_var(f"amp_{label}")
    d_amp_dt: Expr = (amp_cmd - amp_state) / t_lag_var

    two_pi_f: Expr = Const(2.0 * math.pi * 60.0)
    v_peak: Expr = Const(math.sqrt(2.0 / 3.0)) * v_base_var

    phase_specs: tuple[tuple[str, float, VarPowerFlowReferenceType, VarPowerFlowReferenceType], ...] = (
        ("A", 2.0943951023932, VarPowerFlowReferenceType.v_A, VarPowerFlowReferenceType.i_A),
        ("B", 0.0, VarPowerFlowReferenceType.v_B, VarPowerFlowReferenceType.i_B),
        ("C", -2.0943951023932, VarPowerFlowReferenceType.v_C, VarPowerFlowReferenceType.i_C),
    )

    in_vars: list[Var] = list()
    out_vars: list[Var] = list()
    state_vars: list[Var] = list((amp_state,))
    state_eqs: list[Expr] = list((d_amp_dt,))
    algebraic_vars: list[Var] = list()
    algebraic_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()

    init_eqs[amp_state] = v_grid_var

    for phase_name, phase_angle, v_ref, i_ref in phase_specs:
        v_term: Var = vf.add_var(f"v_{phase_name}_{label}", reference=v_ref)
        i_inj: Var = vf.add_var(f"i_{phase_name}_{label}", reference=i_ref)

        in_vars.append(v_term)
        out_vars.append(i_inj)
        external_mapping[v_ref] = v_term
        external_mapping[i_ref] = i_inj

        # Ideal voltage source enforces terminal voltage; i_inj is solved by KCL.
        v_src: Expr = amp_state * v_peak * sym.sin(two_pi_f * time_var + Const(phase_angle))
        algebraic_vars.append(i_inj)
        algebraic_eqs.append(v_term - v_src)

        init_eqs[v_term] = v_grid_var * v_peak * Const(math.sin(phase_angle))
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
