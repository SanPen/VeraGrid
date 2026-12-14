# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.PwCapacitorBankWithModification, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PwCapacitorBankWithModification RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import TimedPulseLogic
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_capacitor_bank_with_modification_template(
    vf: VarFactory,
    name: str | None = None,
    nsteps: int = 1,
    Go: float = 0.0,
    Bo: float = 0.0,
    t1: float = 1.0,
    nmod: int = 0,
) -> RmsModelTemplate:
    """Build the ``PwCapacitorBankWithModification`` RMS template.

    Reproduces ``Electrical.Banks.PwCapacitorBankWithModification``,
    where the active step count switches from ``nsteps`` to ``nsteps + nmod``
    when simulation time exceeds ``t1``, scaling ``G = nt * Go`` and
    ``B = nt * Bo``. The step transition is implemented via a retained runtime
    mode ``modified_active`` driven by ``TimedPulseLogic`` watching
    ``glob_time > t1``. As in ``PwCapacitorBank``, the terminal admittance is
    expressed directly in bus-injected currents ``Ir = -G*Vr + B*Vi`` and
    ``Ii = -B*Vr - G*Vi`` so zero-admittance states remain nonsingular.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``PwCapacitorBankWithModification``.
    :param nsteps: Initial number of connected capacitor steps.
    :param Go: Per-step conductance in per unit.
    :param Bo: Per-step susceptance in per unit.
    :param t1: Modification switching time in seconds.
    :param nmod: Signed step-count modification applied for ``time > t1``.
    :return: Configured time-modified capacitor-bank RMS model template.
    :raises ValueError: Nonfinite parameters.
    """
    if not math.isfinite(Go) or not math.isfinite(Bo) or not math.isfinite(t1):
        raise ValueError("PwCapacitorBankWithModification Go, Bo, and t1 must be finite")
    else:
        pass

    instance_name: str = "PwCapacitorBankWithModification" if name is None else name
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    nt_var: Var = vf.add_var(name=f"nt_{instance_name}")
    g_var: Var = vf.add_var(name=f"G_{instance_name}")
    b_var: Var = vf.add_var(name=f"B_{instance_name}")
    ir: Var = vf.add_var(name=f"Ir_{instance_name}")
    ii: Var = vf.add_var(name=f"Ii_{instance_name}")

    nsteps_var: Var = vf.add_var(name=f"nsteps_{instance_name}")
    go_var: Var = vf.add_var(name=f"Go_{instance_name}")
    bo_var: Var = vf.add_var(name=f"Bo_{instance_name}")
    t1_var: Var = vf.add_var(name=f"t1_{instance_name}")
    nmod_var: Var = vf.add_var(name=f"nmod_{instance_name}")
    modified_active: Var = vf.add_var(name=f"modified_active_{instance_name}")

    event_dict: dict[Var, Expr | Const] = dict()
    event_dict[nsteps_var] = vf.add_const(value=float(nsteps), name=f"nsteps_{instance_name}")
    event_dict[go_var] = vf.add_const(value=float(Go), name=f"Go_{instance_name}")
    event_dict[bo_var] = vf.add_const(value=float(Bo), name=f"Bo_{instance_name}")
    event_dict[t1_var] = vf.add_const(value=float(t1), name=f"t1_{instance_name}")
    event_dict[nmod_var] = vf.add_const(value=float(nmod), name=f"nmod_{instance_name}")

    initial_mode_value: float = 1.0 if t1 < 0.0 else 0.0
    mode_dict: dict[Var, Expr | Const] = dict()
    mode_dict[modified_active] = Const(initial_mode_value)

    procedural_logic: list[TimedPulseLogic] = list()
    if t1 >= 0.0:
        # Latch the modification permanently once global simulation time passes t1.
        glob_time: Var = Var("glob_time")
        procedural_logic.append(
            TimedPulseLogic(
                output_var_name=modified_active.name,
                trigger_expr=glob_time > t1_var,
                duration_expr=Const(1.0e12),
                name=f"ModifySteps_{instance_name}",
            )
        )
    else:
        pass

    nt_expr: Expr = nsteps_var + modified_active * nmod_var
    g_expr: Expr = nt_var * go_var
    b_expr: Expr = nt_var * bo_var
    ir_expr: Expr = -g_var * vr + b_var * vi
    ii_expr: Expr = -b_var * vr - g_var * vi

    nt_init: Expr = nsteps_var + Const(initial_mode_value) * nmod_var
    g_init: Expr = nt_init * go_var
    b_init: Expr = nt_init * bo_var

    init_eqs: dict[Var, Expr | Const] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[nt_var] = nt_init
    init_eqs[g_var] = g_init
    init_eqs[b_var] = b_init
    init_eqs[ir] = -g_init * vr + b_init * vi
    init_eqs[ii] = -b_init * vr - g_init * vi

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi
    external_mapping[VarPowerFlowReferenceType.Ir] = ir
    external_mapping[VarPowerFlowReferenceType.Ii] = ii

    block: Block = Block(
        name=instance_name,
        in_vars=list((vr, vi)),
        out_vars=list((ir, ii)),
        algebraic_vars=list((nt_var, g_var, b_var, ir, ii)),
        algebraic_eqs=list((
            nt_var - nt_expr,
            g_var - g_expr,
            b_var - b_expr,
            ir - ir_expr,
            ii - ii_expr,
        )),
        init_eqs=init_eqs,
        event_dict=event_dict,
        mode_dict=mode_dict,
        procedural_logic=procedural_logic,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.ShuntDevice
    template.block = block
    template.comment = "OpenIPSL PwCapacitorBankWithModification RMS realization"
    return template
