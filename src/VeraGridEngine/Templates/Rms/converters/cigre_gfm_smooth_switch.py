# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL SmoothSwitch, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Switch modelled as a variable resistor smoothed by a low-pass filter."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType


def build_cigre_gfm_smooth_switch_template(
    vf: VarFactory,
    name: str | None = None,
    Ron: float = 1e-5,
    Goff: float = 1e-5,
    f_cut: float = 1e3,
) -> RmsModelTemplate:
    """Build the smooth switch component (SmoothSwitch).

    The Boolean command ``u`` (``>= 0.5`` for closed, ``< 0.5`` for open)
    selects ``Ron`` or ``1 / Goff``, which passes through a second-order
    critically damped normalized low-pass filter with cut-off frequency
    ``f_cut`` to set the resistance between ``pin`` and ``pin1``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Ron: Closed switch resistance in ohms.
    :param Goff: Opened switch conductance in siemens.
    :param f_cut: Cut-off frequency of the resistance filter in hertz.
    :return: Smooth switch RMS model template.
    :raises ValueError: Nonfinite or nonpositive parameters.
    """
    values: tuple[float, ...] = (Ron, Goff, f_cut)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("SmoothSwitch parameters must be finite")
    elif Ron <= 0.0 or Goff <= 0.0 or f_cut <= 0.0:
        raise ValueError("SmoothSwitch requires Ron > 0, Goff > 0, and f_cut > 0")
    else:
        pass

    label: str = "SmoothSwitch" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.BranchDevice

    # Runtime parameters exposed in event_dict.
    r_on_var: Var = vf.add_var(f"Ron_{label}")
    g_off_var: Var = vf.add_var(f"Goff_{label}")
    f_cut_var: Var = vf.add_var(f"f_cut_{label}")
    event_dict: dict[Var, Expr] = dict()
    event_dict[r_on_var] = Const(float(Ron))
    event_dict[g_off_var] = Const(float(Goff))
    event_dict[f_cut_var] = Const(float(f_cut))

    # Inputs: Boolean command u and terminal voltages v_pin, v_pin1.
    u_var: Var = vf.add_var(f"u_{label}")
    v_pin_var: Var = vf.add_var(f"v_pin_{label}")
    v_pin1_var: Var = vf.add_var(f"v_pin1_{label}")

    # Outputs: terminal currents i_pin, i_pin1 (into device) and filtered R.
    i_pin_var: Var = vf.add_var(f"i_pin_{label}")
    i_pin1_var: Var = vf.add_var(f"i_pin1_{label}")
    x1_var: Var = vf.add_var(f"filter_x1_{label}")
    r_filt_var: Var = vf.add_var(f"R_{label}")

    # BooleanToReal: Ron when u >= 0.5, 1/Goff when u < 0.5.
    r_off: Expr = Const(1.0) / g_off_var
    r_target: Expr = r_off + (r_on_var - r_off) * sym.heaviside(u_var - Const(0.5))

    # Second-order critically damped normalized low-pass filter.
    norm_factor: float = math.sqrt(math.sqrt(2.0) - 1.0) / (2.0 * math.pi)
    tau: Expr = Const(norm_factor) / f_cut_var

    state_vars: list[Var] = list((x1_var, r_filt_var))
    state_eqs: list[Expr] = list((
        (r_target - x1_var) / tau,
        (x1_var - r_filt_var) / tau,
    ))

    # VariableResistor: v_pin - v_pin1 = R * i_pin, i_pin1 = -i_pin.
    algebraic_vars: list[Var] = list((i_pin_var, i_pin1_var))
    algebraic_eqs: list[Expr] = list((
        v_pin_var - v_pin1_var - r_filt_var * i_pin_var,
        i_pin1_var + i_pin_var,
    ))

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[u_var] = Const(0.0)
    init_eqs[v_pin_var] = Const(0.0)
    init_eqs[v_pin1_var] = Const(0.0)
    init_eqs[x1_var] = r_off
    init_eqs[r_filt_var] = r_off
    init_eqs[i_pin_var] = Const(0.0)
    init_eqs[i_pin1_var] = Const(0.0)

    block: Block = Block(
        name=label,
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=list((u_var, v_pin_var, v_pin1_var)),
        out_vars=list((i_pin_var, i_pin1_var, r_filt_var)),
        event_dict=event_dict,
        init_eqs=init_eqs,
    )
    template.block = block
    return template
