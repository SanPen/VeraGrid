# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL NonIdealTransformer, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Single-phase ideal transformer with a low-pass filter in its voltage relation."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType


def build_cigre_gfm_non_ideal_transformer_template(
    vf: VarFactory,
    name: str | None = None,
    n: float = 1.0,
    f_cut: float = 1000.0,
) -> RmsModelTemplate:
    """Build the single-phase non-ideal transformer (NonIdealTransformer).

    The primary voltage ``v1`` passes through a second-order critically damped
    normalized low-pass filter (``Modelica.Blocks.Continuous.Filter`` with
    cut-off frequency ``f_cut``), yielding ``n * v2 = filter.y`` while the
    terminal currents satisfy ``i1 = -i2 / n``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param n: Turns ratio (primary:secondary voltage).
    :param f_cut: Cut-off frequency of the voltage filter in hertz.
    :return: Single-phase non-ideal transformer RMS model template.
    :raises ValueError: Nonfinite or nonpositive parameters.
    """
    if not (math.isfinite(n) and math.isfinite(f_cut)):
        raise ValueError("NonIdealTransformer parameters must be finite")
    elif n <= 0.0 or f_cut <= 0.0:
        raise ValueError("NonIdealTransformer requires n > 0 and f_cut > 0")
    else:
        pass

    label: str = "NonIdealTransformer" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.Transformer2WDevice

    # Runtime parameters exposed in event_dict.
    n_var: Var = vf.add_var(f"n_{label}")
    f_cut_var: Var = vf.add_var(f"f_cut_{label}")
    event_dict: dict[Var, Expr] = dict()
    event_dict[n_var] = Const(float(n))
    event_dict[f_cut_var] = Const(float(f_cut))

    # Port inputs: primary voltage v1 and secondary current i2.
    v1_var: Var = vf.add_var(f"v1_{label}")
    i2_var: Var = vf.add_var(f"i2_{label}")

    # Port outputs: primary current i1 and secondary voltage v2.
    i1_var: Var = vf.add_var(f"i1_{label}")
    v2_var: Var = vf.add_var(f"v2_{label}")

    # Second-order critically damped normalized low-pass filter states:
    # H(s) = 1 / (1 + T*s)^2 with T = sqrt(sqrt(2) - 1) / (2 * pi * f_cut).
    x1_var: Var = vf.add_var(f"filter_x1_{label}")
    y_filt_var: Var = vf.add_var(f"filter_y_{label}")

    norm_factor: float = math.sqrt(math.sqrt(2.0) - 1.0) / (2.0 * math.pi)
    tau: Expr = Const(norm_factor) / f_cut_var

    state_vars: list[Var] = list((x1_var, y_filt_var))
    state_eqs: list[Expr] = list((
        (v1_var - x1_var) / tau,
        (x1_var - y_filt_var) / tau,
    ))

    # Transformer relations: v2 = filter.y / n and i1 = -i2 / n.
    algebraic_vars: list[Var] = list((v2_var, i1_var))
    algebraic_eqs: list[Expr] = list((
        v2_var - y_filt_var / n_var,
        i1_var - (-i2_var / n_var),
    ))

    # Initialize at steady-state equilibrium.
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[v1_var] = Const(0.0)
    init_eqs[i2_var] = Const(0.0)
    init_eqs[x1_var] = v1_var
    init_eqs[y_filt_var] = v1_var
    init_eqs[v2_var] = v1_var / n_var
    init_eqs[i1_var] = -i2_var / n_var

    block: Block = Block(
        name=label,
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=list((v1_var, i2_var)),
        out_vars=list((v2_var, i1_var)),
        event_dict=event_dict,
        init_eqs=init_eqs,
    )
    template.block = block
    return template
