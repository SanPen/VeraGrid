# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Voltage source behind impedance with grid-forming measurements."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.v_source_io import build_v_source_io_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_vsi_ofor_gfm_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_a: float = .001, X_d: float = .2, P_0: float = 40e6, Q_0: float = 5.416582e6,
        v_0: float = 1.,
) -> RmsModelTemplate:
    """Expose the grid-forming source's measurements and operating-point constants.

    Active and reactive measurements are on system base; P_0 and Q_0 are
    absolute power values, matching the source's constant output signals.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System power base in VA.
    :param M_b: Source rating in VA.
    :param R_a: Machine-base source resistance.
    :param X_d: Machine-base source reactance.
    :param P_0: Initial active-power constant in watts.
    :param Q_0: Initial reactive-power constant in vars.
    :param v_0: Initial voltage-magnitude constant.
    :return: Network source with its grid-forming measurement outputs.
    :raises ValueError: A nonfinite power or invalid starting voltage is supplied.
    """
    if not all(math.isfinite(value) for value in (P_0, Q_0, v_0)) or v_0 <= 0.:
        raise ValueError('Grid-forming voltage source requires finite powers and positive initial voltage')
    else:
        pass
    label: str = 'VSIOforGFM' if name is None else name
    template: RmsModelTemplate = build_v_source_io_template(
        vf, label, S_b, M_b, R_a, X_d, useEphasorInternalAsInput=False)
    block: Block = template.block
    p0: Var = vf.add_var('P0_' + label)
    q0: Var = vf.add_var('Q0_' + label)
    vt0: Var = vf.add_var('Vt0_' + label)
    block.event_dict[p0] = Const(P_0)
    block.event_dict[q0] = Const(Q_0)
    block.event_dict[vt0] = Const(v_0)
    # The first four output signals describe injection; V and angle are inputs.
    block.out_vars = list((block.out_vars[0], block.out_vars[1], block.out_vars[4], block.out_vars[5],
                           block.in_vars[0], block.in_vars[1], block.out_vars[6], block.out_vars[7],
                           p0, q0, vt0))
    template.comment = 'OpenIPSL grid-forming controlled voltage source'
    return template
