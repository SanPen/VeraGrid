# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ULTC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""discrete under-load tap-changing transformer (ULTC) RMS template.

Models an ideal variable-ratio transformer ``n.v = m * p.v``, ``p.i + m * n.i = 0``
with a delayed discrete tap controller regulating the secondary-side voltage
magnitude ``vm`` (``Vmt``) within ``[vlow, vhigh]``.

Deviations from ``Electrical.Branches.Generic.ULTC``:
- The paused timer observes accepted solver boundaries and interpolates
  deadband crossings, rather than using a continuous Modelica integrator.
- Terminal connections follow VeraGrid's polar branch interface
  (``Vmf, Vaf, Vmt, Vat`` inputs and ``Pf, Qf, Pt, Qt`` outputs) instead of
  rectangular ``PwPin`` currents and voltages.
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Utils.procedural_logic import DelayedStepControlLogic
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_ultc_template(
    vf: VarFactory,
    name: str | None = None,
    m0: float = 1.0375,
    Ttap: float = 20.0,
    vlow: float = 1.04,
    vhigh: float = 1.06,
    m_max: float = 1.1,
    m_min: float = 0.9,
    m_step: float = 0.0125,
) -> RmsModelTemplate:
    """Build the ULTC ideal transformer with delayed discrete tap control.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param m0: Initial tap ratio from power flow.
    :param Ttap: Time delay between tap changes in seconds.
    :param vlow: Lower secondary voltage deadband in per unit.
    :param vhigh: Upper secondary voltage deadband in per unit.
    :param m_max: Maximum tap ratio.
    :param m_min: Minimum tap ratio.
    :param m_step: Discrete tap step size.
    :return: Transformer RMS model template with discrete tap-changer logic.
    :raises ValueError: Invalid, nonfinite, or inconsistent parameters.
    """
    values: tuple[float, ...] = (m0, Ttap, vlow, vhigh, m_max, m_min, m_step)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('ULTC parameters must be finite')
    elif Ttap <= 0.0 or m_step <= 0.0:
        raise ValueError('ULTC Ttap and m_step must be positive')
    elif m_max <= m_min or vhigh < vlow:
        raise ValueError('ULTC requires m_max > m_min and vhigh >= vlow')
    elif m0 < m_min or m0 > m_max:
        raise ValueError('ULTC initial tap m0 must lie within [m_min, m_max]')
    else:
        pass

    # Source limits act before each step and allow the last step to cross a limit.
    step0: int = max(0, math.ceil((m0 - m_min + m_step / 2.0) / m_step - 1e-12))
    upper_steps: int = max(0, math.ceil((m_max - m_step / 2.0 - m0) / m_step - 1e-12))
    max_step: int = step0 + upper_steps
    if max_step < 1:
        raise ValueError('ULTC tap range must span at least one step')
    else:
        pass
    m_base: float = m0 - float(step0) * m_step

    block_name: str = 'ULTC' if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=block_name)
    template.tpe = DeviceType.Transformer2WDevice
    template.comment = 'OpenIPSL discrete under-load tap-changing transformer (ULTC)'

    # Polar bus voltage inputs: primary (from) and secondary (to).
    vmf: Var = vf.add_var('Vmf', reference=VarPowerFlowReferenceType.Vmf)
    vaf: Var = vf.add_var('Vaf', reference=VarPowerFlowReferenceType.Vaf)
    vmt: Var = vf.add_var('Vmt', reference=VarPowerFlowReferenceType.Vmt)
    vat: Var = vf.add_var('Vat', reference=VarPowerFlowReferenceType.Vat)

    # Terminal power-flow outputs and active tap ratio.
    pf: Var = vf.add_var('Pf', reference=VarPowerFlowReferenceType.Pf)
    qf: Var = vf.add_var('Qf', reference=VarPowerFlowReferenceType.Qf)
    pt: Var = vf.add_var('Pt', reference=VarPowerFlowReferenceType.Pt)
    qt: Var = vf.add_var('Qt', reference=VarPowerFlowReferenceType.Qt)
    tap: Var = vf.add_var('m')

    # Deadband and tap-grid parameters plus retained integer tap step.
    vlow_var: Var = vf.add_var('vlow')
    vhigh_var: Var = vf.add_var('vhigh')
    m_base_var: Var = vf.add_var('m_base')
    m_step_var: Var = vf.add_var('m_step')
    m_min_var: Var = vf.add_var('m_min')
    m_max_var: Var = vf.add_var('m_max')
    t_tap_var: Var = vf.add_var('Ttap')
    step: Var = vf.add_var('tap_step')

    # Ideal transformer equations: n.v = m * p.v and p.i + m * n.i = 0 imply
    # Pf + Pt = 0, Qf + Qt = 0, Vmt = m * Vmf, and Vaf = Vat.
    block: Block = Block(
        name=block_name,
        algebraic_vars=[pf, qf, pt, qt, tap],
        algebraic_eqs=[
            pf + pt,
            qf + qt,
            vmt - tap * vmf,
            vaf - vat,
            tap - (m_base_var + step * m_step_var),
        ],
        in_vars=[vmf, vaf, vmt, vat],
        out_vars=[pf, qf, pt, qt],
    )

    block.external_mapping = dict({
        VarPowerFlowReferenceType.Pf: pf,
        VarPowerFlowReferenceType.Pt: pt,
        VarPowerFlowReferenceType.Qf: qf,
        VarPowerFlowReferenceType.Qt: qt,
        VarPowerFlowReferenceType.Vmf: vmf,
        VarPowerFlowReferenceType.Vaf: vaf,
        VarPowerFlowReferenceType.Vmt: vmt,
        VarPowerFlowReferenceType.Vat: vat,
    })

    block.parameters[m_min_var] = vf.add_const(m_min)
    block.parameters[m_max_var] = vf.add_const(m_max)
    block.parameters[t_tap_var] = vf.add_const(Ttap)
    block.event_dict[vlow_var] = vf.add_const(vlow)
    block.event_dict[vhigh_var] = vf.add_const(vhigh)
    block.event_dict[m_base_var] = vf.add_const(m_base)
    block.event_dict[m_step_var] = vf.add_const(m_step)
    block.mode_dict[step] = vf.add_const(float(step0))
    block.init_eqs[tap] = m_base_var + Const(float(step0)) * m_step_var

    # Step up (+1) when Vmt < vlow, step down (-1) when Vmt > vhigh, hold otherwise.
    direction_expr: Expr = sym.heaviside(vlow_var - vmt) - sym.heaviside(vmt - vhigh_var)
    pickup_margin_expr: Expr = sym.max(vlow_var - vmt, vmt - vhigh_var)
    block.procedural_logic.append(
        DelayedStepControlLogic(
            output_var_name=step.name,
            direction_expr=direction_expr,
            step_delay=Ttap,
            maximum_step=max_step,
            name=block_name + '_tap_controller',
            output_var_uid=step.uid,
            pickup_margin_expr=pickup_margin_expr,
            pause_timer=True,
        )
    )

    template.block = block
    return template
