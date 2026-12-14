# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL BusFrequency, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.PSSE.Relays.BaseClasses.BusFrequency bus frequency monitor."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Utils.procedural_logic import ProceduralLogicBase, reset
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_bus_frequency_template(
    vf: VarFactory,
    name: str | None = None,
    fn: float = 50.0,
    Tf: float = 0.04,
    Tj: float = 1e-4,
    dthJump: float = 0.005,
) -> RmsModelTemplate:
    """Build PSS/E BSFREQ bus frequency measurement with event-step rejection.

    Computes bus frequency ``f = fn + df`` from the filtered derivative of the
    monitored bus voltage angle, while excluding instantaneous phase jumps
    exceeding ``dthJump`` via a fast angle tracker ``psi`` and state reinit.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param fn: Nominal system frequency in Hz (must be positive).
    :param Tf: Frequency filter time constant in seconds (must be >= 1e-4).
    :param Tj: Fast angle tracker time constant in seconds (must be >= 1e-6).
    :param dthJump: Minimum angle step in radians treated as an event jump (>= 0).
    :return: Two-input (``vr``, ``vi``), one-output (``f``) frequency template.
    :raises ValueError: If any parameter is nonfinite or outside its valid range.
    """
    if not math.isfinite(fn) or fn <= 0.0:
        raise ValueError("BusFrequency nominal frequency fn must be finite and positive")
    elif not math.isfinite(Tf) or Tf < 1e-4:
        raise ValueError("BusFrequency filter time constant Tf must be finite and >= 1e-4")
    elif not math.isfinite(Tj) or Tj < 1e-6:
        raise ValueError("BusFrequency tracker time constant Tj must be finite and >= 1e-6")
    elif not math.isfinite(dthJump) or dthJump < 0.0:
        raise ValueError("BusFrequency jump threshold dthJump must be finite and nonnegative")
    else:
        pass

    instance_name: str = "BusFrequency" if name is None else name

    # Monitored bus rectangular voltage inputs, initialized at 1.0 + j0.0 pu.
    vr: Var = vf.add_var(f"vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(f"vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)

    # Parameters stored in event_dict for runtime configurability.
    fn_var: Var = vf.add_var(f"fn_{instance_name}")
    tf_var: Var = vf.add_var(f"Tf_{instance_name}")
    tj_var: Var = vf.add_var(f"Tj_{instance_name}")
    dth_jump_var: Var = vf.add_var(f"dthJump_{instance_name}")

    # Continuous states: filtered angle phi and fast tracker angle psi.
    phi: Var = vf.add_var(f"phi_{instance_name}")
    psi: Var = vf.add_var(f"psi_{instance_name}")
    d_phi: Var = vf.add_diff_var(name=f"d_{phi.name}", base_var=phi)
    d_psi: Var = vf.add_diff_var(name=f"d_{psi.name}", base_var=psi)

    # Algebraic frequency deviation and total frequency outputs.
    df: Var = vf.add_var(f"df_{instance_name}")
    f_out: Var = vf.add_var(f"f_{instance_name}")

    # Wrapped angle errors relative to the filter state and fast tracker.
    e_expr: Expr = sym.atan2(
        vi * sym.cos(phi) - vr * sym.sin(phi),
        vr * sym.cos(phi) + vi * sym.sin(phi),
    )
    ej_expr: Expr = sym.atan2(
        vi * sym.cos(psi) - vr * sym.sin(psi),
        vr * sym.cos(psi) + vi * sym.sin(psi),
    )

    # Remove the instantaneous step ej from df whenever |ej| > dthJump.
    jump_active: Expr = sym.heaviside(sym.abs(ej_expr) - dth_jump_var)
    df_expr: Expr = (e_expr - jump_active * ej_expr) / (Const(2.0 * math.pi) * tf_var)
    f_expr: Expr = fn_var + df

    # Reinitialize phi before psi so ej remains unchanged while updating phi.
    jump_cond: sym.Comparison = sym.abs(ej_expr) > dth_jump_var
    procedural_logic: list[ProceduralLogicBase] = list((
        reset(phi, jump_cond, phi + ej_expr, name=f"reinit_phi_{instance_name}"),
        reset(psi, jump_cond, psi + ej_expr, name=f"reinit_psi_{instance_name}"),
    ))

    initial_angle: Expr = sym.atan2(vi, vr)
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[phi] = initial_angle
    init_eqs[psi] = initial_angle
    init_eqs[df] = Const(0.0)
    init_eqs[f_out] = fn_var

    event_dict: dict[Var, Expr] = dict()
    event_dict[fn_var] = vf.add_const(value=fn)
    event_dict[tf_var] = vf.add_const(value=Tf)
    event_dict[tj_var] = vf.add_const(value=Tj)
    event_dict[dth_jump_var] = vf.add_const(value=dthJump)

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi

    block: Block = Block(
        name=instance_name,
        state_vars=list((phi, psi)),
        diff_vars=list((d_phi, d_psi)),
        state_eqs=list((e_expr / tf_var, ej_expr / tj_var)),
        algebraic_vars=list((df, f_out)),
        algebraic_eqs=list((df - df_expr, f_out - f_expr)),
        in_vars=list((vr, vi)),
        out_vars=list((f_out,)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
        procedural_logic=procedural_logic,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.NoDevice
    template.block = block
    template.comment = "Bus frequency at a zero-current pin (PSS/E BSFREQ)"
    return template
