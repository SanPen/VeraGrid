# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ShortFault, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase-to-ground fault through a resistance, cleared at current zero."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Utils.procedural_logic import ProceduralLogicBase, aflipflop, bool_and, flipflop
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_cigre_gfm_short_fault_template(
    vf: VarFactory,
    name: str | None = None,
    R: float = 5.0,
    faultTime: float = 5.0,
    faultDuration: float = 0.1,
    Ron: float = 1e-5,
    Goff: float = 0.0006,
) -> RmsModelTemplate:
    """Build the three-phase-to-ground fault with current-zero clearing (ShortFault).

    Each phase connects pass-through pins ``k`` (``vf_k``) and ``k_n``
    (``vt_k``) through an ideal current sensor, with a series combination of
    an ideal closing switch (``Ron``, ``Goff``) and fault resistance ``R`` from
    ``vf_k`` to ground. The fault command turns on at ``faultTime`` and turns
    off at ``faultTime + faultDuration``; each phase switch opens at the next
    zero crossing of its pass-through current ``it_k`` via ``flipflop`` and
    ``aflipflop`` procedural logic.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R: Fault resistance from each phase to ground in ohms.
    :param faultTime: Time the fault is applied in seconds.
    :param faultDuration: Duration the fault command stays on in seconds.
    :param Ron: Closed switch resistance in ohms.
    :param Goff: Opened switch conductance in siemens.
    :return: Three-phase-to-ground fault RMS model template.
    :raises ValueError: Nonfinite or invalid physical parameters.
    """
    values: tuple[float, ...] = (R, faultTime, faultDuration, Ron, Goff)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("ShortFault parameters must be finite")
    elif R < 0.0 or faultTime < 0.0 or faultDuration < 0.0 or Ron <= 0.0 or Goff <= 0.0:
        raise ValueError("ShortFault requires R >= 0, nonnegative times, Ron > 0, and Goff > 0")
    else:
        pass

    label: str = "ShortFault" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.LineDevice

    # Runtime parameters exposed in event_dict.
    r_var: Var = vf.add_var(f"R_{label}")
    fault_t_var: Var = vf.add_var(f"faultTime_{label}")
    fault_dur_var: Var = vf.add_var(f"faultDuration_{label}")
    r_on_var: Var = vf.add_var(f"Ron_{label}")
    g_off_var: Var = vf.add_var(f"Goff_{label}")

    event_dict: dict[Var, Expr] = dict()
    event_dict[r_var] = Const(float(R))
    event_dict[fault_t_var] = Const(float(faultTime))
    event_dict[fault_dur_var] = Const(float(faultDuration))
    event_dict[r_on_var] = Const(float(Ron))
    event_dict[g_off_var] = Const(float(Goff))

    # Global simulation time variable resolved by the RMS problem compiler.
    time_var: Var = Var("glob_time")
    zero: Const = Const(0.0)
    half: Const = Const(0.5)
    r_off: Expr = Const(1.0) / g_off_var

    # BooleanTable fault command: active in [faultTime, faultTime + faultDuration].
    fault_active_cmd: Expr = (
        sym.heaviside(time_var - fault_t_var)
        - sym.heaviside(time_var - (fault_t_var + fault_dur_var))
    )
    fault_clear_cmd: Expr = sym.heaviside(time_var - (fault_t_var + fault_dur_var))

    phase_specs: tuple[
        tuple[
            str,
            VarPowerFlowReferenceType,
            VarPowerFlowReferenceType,
            VarPowerFlowReferenceType,
            VarPowerFlowReferenceType,
        ],
        ...,
    ] = (
        (
            "A",
            VarPowerFlowReferenceType.vf_A,
            VarPowerFlowReferenceType.vt_A,
            VarPowerFlowReferenceType.if_A,
            VarPowerFlowReferenceType.it_A,
        ),
        (
            "B",
            VarPowerFlowReferenceType.vf_B,
            VarPowerFlowReferenceType.vt_B,
            VarPowerFlowReferenceType.if_B,
            VarPowerFlowReferenceType.it_B,
        ),
        (
            "C",
            VarPowerFlowReferenceType.vf_C,
            VarPowerFlowReferenceType.vt_C,
            VarPowerFlowReferenceType.if_C,
            VarPowerFlowReferenceType.it_C,
        ),
    )

    in_vars: list[Var] = list()
    out_vars: list[Var] = list()
    algebraic_vars: list[Var] = list()
    algebraic_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()
    mode_dict: dict[Var, Expr] = dict()
    procedural_logic: list[ProceduralLogicBase] = list()
    external_mapping: dict[VarPowerFlowReferenceType, Var | None] = dict()

    for phase_name, vf_ref, vt_ref, if_ref, it_ref in phase_specs:
        v_from: Var = vf.add_var(f"vf_{phase_name}_{label}", reference=vf_ref)
        v_to: Var = vf.add_var(f"vt_{phase_name}_{label}", reference=vt_ref)
        i_from: Var = vf.add_var(f"if_{phase_name}_{label}", reference=if_ref)
        i_to: Var = vf.add_var(f"it_{phase_name}_{label}", reference=it_ref)

        switch_cmd: Var = vf.add_var(f"switch_cmd_{phase_name}_{label}")
        i_clear_ref: Var = vf.add_var(f"i_clear_ref_{phase_name}_{label}")

        in_vars.append(v_from)
        in_vars.append(v_to)
        out_vars.append(i_from)
        out_vars.append(i_to)

        external_mapping[vf_ref] = v_from
        external_mapping[vt_ref] = v_to
        external_mapping[if_ref] = i_from
        external_mapping[it_ref] = i_to

        mode_dict[switch_cmd] = zero
        mode_dict[i_clear_ref] = zero

        # Capture pass-through current at clearing command and reset switch at zero crossing.
        procedural_logic.append(
            aflipflop(
                x=i_to,
                boolset=fault_clear_cmd > half,
                boolreset=fault_active_cmd > half,
                output=i_clear_ref,
                name=f"zero_cross_ref_{phase_name}_{label}",
            )
        )
        procedural_logic.append(
            flipflop(
                boolset=fault_active_cmd > half,
                boolreset=bool_and(fault_clear_cmd > half, i_to * i_clear_ref <= zero),
                output=switch_cmd,
                name=f"zero_cross_cmd_{phase_name}_{label}",
            )
        )

        # Ideal switch resistance + fault resistance R to ground.
        r_switch: Expr = r_off + (r_on_var - r_off) * switch_cmd
        algebraic_vars.append(i_from)
        algebraic_vars.append(i_to)
        algebraic_eqs.append(v_from - v_to)
        algebraic_eqs.append(i_from + i_to - v_from / (r_var + r_switch))

        init_eqs[v_from] = zero
        init_eqs[v_to] = zero
        init_eqs[i_from] = zero
        init_eqs[i_to] = zero

    block: Block = Block(
        name=label,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        event_dict=event_dict,
        mode_dict=mode_dict,
        procedural_logic=procedural_logic,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    template.block = block
    return template
