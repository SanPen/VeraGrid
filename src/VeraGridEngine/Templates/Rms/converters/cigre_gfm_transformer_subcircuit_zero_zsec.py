# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""One-phase filtered transformer with primary series impedance."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_non_ideal_transformer import build_cigre_gfm_non_ideal_transformer_template
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import DeviceType


def build_cigre_gfm_transformer_subcircuit_zero_zsec_template(
        vf: VarFactory, name: str | None = None, n: float = 1., Lp: float = 1.,
        Rp: float = 1., f_cut: float = 1000.,
) -> RmsModelTemplate:
    """Build the filtered ideal transformer behind a primary series R-L branch.

    Inputs are the primary differential voltage and secondary current entering
    its positive terminal. Outputs are secondary differential voltage and
    primary current entering its positive terminal. The surrounding
    instantaneous network owns both winding connections. For positive Lp the
    primary current is constrained by the secondary network, producing a DAE.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param n: Secondary-to-primary voltage ratio.
    :param Lp: Primary series inductance in henries.
    :param Rp: Primary series resistance in ohms.
    :param f_cut: Inner voltage-filter cutoff frequency in hertz.
    :return: One-phase filtered transformer and winding impedance template.
    :raises ValueError: Parameters are nonfinite or physically invalid.
    """
    if not all(math.isfinite(value) for value in (n, Lp, Rp, f_cut)):
        raise ValueError('Transformer parameters must be finite')
    elif n <= 0 or f_cut <= 0 or Lp < 0 or Rp < 0:
        raise ValueError('Transformer ratio/cutoff must be positive and impedance nonnegative')
    else:
        pass
    label: str = 'TransformerSubcircuitZeroZsec' if name is None else name
    template: RmsModelTemplate = build_cigre_gfm_non_ideal_transformer_template(vf, label, 1. / n, f_cut)
    template.tpe = DeviceType.NoDevice
    block: Block = template.block
    inner_ratio: Var = next(variable for variable in block.event_dict if variable.name == 'n_' + label)
    ratio: Var = vf.add_var('TurnRatio_' + label)
    block.event_dict[ratio] = Const(n)
    block.event_dict[inner_ratio] = Const(1.) / ratio
    primary_voltage: Var = vf.add_var('PrimaryVoltage_' + label)
    inner_voltage: Var = vf.add_var('InnerVoltage_' + label)
    resistance: Var = vf.add_var('PrimaryResistance_' + label)
    block.event_dict[resistance] = Const(Rp)
    substitute_component_input(block, block.in_vars[0], inner_voltage)
    primary_current: Var = block.out_vars[1]
    block.in_vars.insert(0, primary_voltage)
    block.algebraic_vars.append(inner_voltage)
    block.init_eqs[primary_voltage] = Const(0.)
    block.init_eqs[inner_voltage] = primary_voltage - resistance * primary_current
    if Lp == 0:
        block.algebraic_eqs.append(inner_voltage - primary_voltage + resistance * primary_current)
    else:
        inductance: Var = vf.add_var('PrimaryInductance_' + label)
        winding_current: Var = vf.add_var('WindingCurrent_' + label)
        block.event_dict[inductance] = Const(Lp)
        block.state_vars.append(winding_current)
        block.diff_vars.append(vf.add_diff_var('d_' + winding_current.name, base_var=winding_current))
        block.state_eqs.append((primary_voltage - resistance * winding_current - inner_voltage) / inductance)
        block.algebraic_eqs.append(winding_current - primary_current)
        block.init_eqs[winding_current] = primary_current
    template.comment = 'One-phase filtered transformer with primary series R-L impedance'
    return template
