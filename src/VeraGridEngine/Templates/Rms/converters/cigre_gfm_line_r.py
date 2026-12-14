# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Line_R, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase series resistance for EMT/RMS benchmark tests."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_cigre_gfm_line_r_template(
    vf: VarFactory,
    name: str | None = None,
    Resistance: float = 0.0,
) -> RmsModelTemplate:
    """Build the three-phase series resistance branch (Line_R).

    Three resistors of value ``Resistance`` connect phases A, B, and C between
    the from-side terminals (``vf_A``, ``vf_B``, ``vf_C``) and to-side
    terminals (``vt_A``, ``vt_B``, ``vt_C``). Terminal currents ``if_k`` and
    ``it_k`` follow the into-device sign convention (``it_k = -if_k``).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Resistance: Series resistance of each phase in ohms.
    :return: Three-phase series resistance RMS model template.
    :raises ValueError: Nonfinite or negative resistance.
    """
    if not math.isfinite(Resistance):
        raise ValueError("Line_R Resistance must be finite")
    elif Resistance < 0.0:
        raise ValueError("Line_R Resistance must be nonnegative")
    else:
        pass

    label: str = "Line_R" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.LineDevice

    # Runtime resistance parameter exposed in event_dict.
    r_var: Var = vf.add_var(f"Resistance_{label}")
    event_dict: dict[Var, Expr] = dict()
    event_dict[r_var] = Const(float(Resistance))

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
    external_mapping: dict[VarPowerFlowReferenceType, Var | None] = dict()

    for phase_name, vf_ref, vt_ref, if_ref, it_ref in phase_specs:
        v_from: Var = vf.add_var(f"vf_{phase_name}_{label}", reference=vf_ref)
        v_to: Var = vf.add_var(f"vt_{phase_name}_{label}", reference=vt_ref)
        i_from: Var = vf.add_var(f"if_{phase_name}_{label}", reference=if_ref)
        i_to: Var = vf.add_var(f"it_{phase_name}_{label}", reference=it_ref)

        in_vars.append(v_from)
        in_vars.append(v_to)
        out_vars.append(i_from)
        out_vars.append(i_to)

        external_mapping[vf_ref] = v_from
        external_mapping[vt_ref] = v_to
        external_mapping[if_ref] = i_from
        external_mapping[it_ref] = i_to

        # Ohm's law written in residual form so Resistance=0 remains well-posed.
        algebraic_vars.append(i_from)
        algebraic_vars.append(i_to)
        algebraic_eqs.append(v_from - v_to - r_var * i_from)
        algebraic_eqs.append(i_to + i_from)

        init_eqs[v_from] = Const(0.0)
        init_eqs[v_to] = Const(0.0)
        init_eqs[i_from] = Const(0.0)
        init_eqs[i_to] = Const(0.0)

    block: Block = Block(
        name=label,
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
