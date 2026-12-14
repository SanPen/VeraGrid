# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Controlled voltage source with an external virtual-resistance input."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.v_source_io import build_v_source_io_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_vsi_ow_v_re_input_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_a: float = .001, X_d: float = .2, use_phasor_input: bool = True,
) -> RmsModelTemplate:
    """Build the source with independently controlled series resistance.

    In incremental mode the source reports magnitude and angle increments
    relative to their initial values while its rectangular phasor follows the
    source's rectangular increment convention.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System power base in VA.
    :param M_b: Source rating in VA.
    :param R_a: Machine-base source resistance.
    :param X_d: Machine-base source reactance.
    :param use_phasor_input: Select absolute polar inputs instead of increments.
    :return: Network source with virtual-resistance and voltage commands.
    """
    label: str = 'VSIOwVReInput' if name is None else name
    template: RmsModelTemplate = build_v_source_io_template(
        vf, label, S_b, M_b, R_a, X_d, useEphasorInternalAsInput=not use_phasor_input)
    block: Block = template.block
    resistance: Var = next(variable for variable in block.parameters if variable.name == 'R_a')
    additional: Var = vf.add_var('R_e_' + label)
    block.in_vars.append(additional)
    block.init_eqs[additional] = Const(0.)
    # Resistance changes the live impedance; the starting phasor assumes R_e=0.
    substitution: dict[Expr | str, Expr] = dict(((resistance, resistance + additional),))
    block.algebraic_eqs = list(equation.subs(substitution) for equation in block.algebraic_eqs)
    magnitude: Var = block.out_vars[4]
    angle: Var = block.out_vars[5]
    magnitude_input: Var = block.in_vars[2]
    angle_input: Var = block.in_vars[3]
    real_voltage: Var = vf.add_var('Ereal_' + label)
    imag_voltage: Var = vf.add_var('Eimag_' + label)
    real_expr: Expr = magnitude_input * sym.cos(angle_input)
    imag_expr: Expr = magnitude_input * sym.sin(angle_input)
    magnitude_expr: Expr = magnitude_input
    angle_expr: Expr = angle_input
    if not use_phasor_input:
        initial_real: Var = next(variable for variable in block.event_dict if variable.name == 'Er0')
        initial_imag: Var = next(variable for variable in block.event_dict if variable.name == 'Ei0')
        real_expr = real_expr + initial_real
        imag_expr = imag_expr + initial_imag
        magnitude_expr = magnitude_input + block.out_vars[6]
        angle_expr = angle_input + block.out_vars[7]
    else:
        pass
    block.algebraic_eqs[4] = magnitude - magnitude_expr
    block.algebraic_eqs[5] = angle - angle_expr
    block.algebraic_vars.extend((real_voltage, imag_voltage))
    block.algebraic_eqs.extend((real_voltage - real_expr, imag_voltage - imag_expr))
    block.init_eqs[real_voltage] = real_expr
    block.init_eqs[imag_voltage] = imag_expr
    block.out_vars = list((magnitude, angle, real_voltage, imag_voltage))
    template.comment = 'OpenIPSL voltage source with external virtual resistance'
    return template
