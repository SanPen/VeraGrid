# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL DCBusBar (DIgSILENT), copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""DC busbar capacitor dynamics between PV array and inverter."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_dc_bus_bar_template(
    vf: VarFactory,
    name: str | None = None,
    c: float = 1.5e-3,
) -> RmsModelTemplate:
    """Build the DC busbar capacitor model.

    Models the DC-link capacitor voltage ``Udc`` driven by the net current
    ``I_pv - P_conv / Udc`` with capacitance ``C``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param c: DC busbar capacitance in Farads (must be positive).
    :return: Two-input (P_conv, I_pv), single-output (Udc) template.
    :raises ValueError: Nonfinite or nonpositive capacitance.
    """
    if not math.isfinite(c) or c <= 0.0:
        raise ValueError("DCBusBar capacitance C must be finite and positive")
    else:
        pass

    instance_name: str = "DCBusBar" if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, instance_name)

    c_var: Var = ctrl.parameter("C", c)

    # Open inputs: converter active power P_conv and PV array current I_pv.
    p_conv: Var = ctrl.input("P_conv", Const(0.0))
    i_pv: Var = ctrl.input("I_pv", Const(0.0))

    # DC busbar voltage state: dUdc/dt = (I_pv - P_conv / Udc) / C.
    udc_raw: Var = vf.add_var(name=f"Udc_{instance_name}")
    udc_init: Expr = sym.max(sym.safe_divide(p_conv, i_pv, Const(1.0)), Const(1.0))
    udc_deriv: Expr = (i_pv - p_conv / sym.max(udc_raw, Const(1e-6))) / c_var
    udc: Var = ctrl.differential(udc_raw, udc_deriv, udc_init)

    return ctrl.finish((udc,), "DIgSILENT PV DC busbar")
