# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL STATCOM, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Static Synchronous Compensator (STATCOM) RMS template.

The non-guarded lag resets its wound-up state at the first accepted step
after reversal. Event localization within a step is not yet available.
"""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.common.simple_lag import add_lag_recovery
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_statcom_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    V_b: float = 400e3,
    Sn: float | None = None,
    Vn: float | None = None,
    Q_0: float = 0.0,
    v_0: float = 1.0,
    Kr: float = 0.1,
    Tr: float = 0.01,
    i_Max: float = 0.7,
    i_Min: float = -0.1,
    useWindupGuard: bool = True,
) -> RmsModelTemplate:
    """Build the PSAT current-injection STATCOM RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System base power in VA.
    :param V_b: System base voltage in V.
    :param Sn: Device apparent power rating in VA (defaults to ``S_b``).
    :param Vn: Device voltage rating in V (defaults to ``V_b``).
    :param Q_0: Initial injected reactive power in var.
    :param v_0: Initial bus voltage magnitude in pu.
    :param Kr: Regulator gain in pu/pu.
    :param Tr: Regulator time constant in seconds.
    :param i_Max: Maximum current on device base in pu.
    :param i_Min: Minimum current on device base in pu.
    :param useWindupGuard: Select the directional guard or reversal-reset lag.
    :return: Shunt-connected STATCOM RMS model template.
    :raises ValueError: Invalid base ratings, gains, time constant, or limits.
    """
    sn_val: float = S_b if Sn is None else Sn
    vn_val: float = V_b if Vn is None else Vn
    numeric_values: tuple[float, ...] = (S_b, V_b, sn_val, vn_val, Q_0, v_0, Kr, Tr, i_Max, i_Min)
    if not all(math.isfinite(value) for value in numeric_values):
        raise ValueError("STATCOM parameters must be finite")
    elif S_b <= 0.0 or V_b <= 0.0 or sn_val <= 0.0 or vn_val <= 0.0 or v_0 <= 0.0:
        raise ValueError("STATCOM base ratings and initial voltage must be positive")
    elif Kr == 0.0 or Tr < 0.0 or i_Min > i_Max:
        raise ValueError("STATCOM requires nonzero Kr, nonnegative Tr, and i_Min <= i_Max")
    else:
        pass

    # Convert device-base current limits to system base as in the source model
    i_n: float = sn_val / vn_val
    i_b: float = S_b / V_b
    i_max_sys: float = i_Max * i_n / i_b
    i_min_sys: float = i_Min * i_n / i_b

    # Compute steady-state shunt current and internal voltage reference.
    i0_val: float = (Q_0 / S_b) / v_0
    v_ref_val: float = i0_val / Kr + v_0

    model_name: str = "STATCOM" if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, model_name)

    # Declare bus voltage inputs with power-flow references and POD input.
    vm_var: Var = vf.add_var(f"Vm_{model_name}", reference=VarPowerFlowReferenceType.Vm)
    va_var: Var = vf.add_var(f"Va_{model_name}", reference=VarPowerFlowReferenceType.Va)
    ctrl.block.in_vars.append(vm_var)
    ctrl.block.in_vars.append(va_var)
    v_pod: Var = ctrl.input("v_POD", Const(0.0))

    # Declare runtime parameters in the block event dictionary.
    kr_param: Var = ctrl.parameter("Kr", Kr)
    tr_param: Var = ctrl.parameter("Tr", Tr)
    i_max_param: Var = ctrl.parameter("i_max", i_max_sys)
    i_min_param: Var = ctrl.parameter("i_min", i_min_sys)
    v_ref_param: Var = ctrl.parameter("v_ref", v_ref_val)
    i0_param: Var = ctrl.parameter("i0", i0_val)

    # Voltage error feeds the non-windup first-order regulator lag.
    error_expr: Expr = v_ref_param - vm_var + v_pod
    lag_input: Expr = kr_param * error_expr
    i_sh_raw: Var
    if useWindupGuard:
        i_sh_raw = ctrl.lag("i_SH_state", lag_input, tr_param, Tr, i0_param,
                            lower=i_min_param, upper=i_max_param)
    else:
        i_sh_raw = ctrl.lag("i_SH_state", lag_input, tr_param, Tr, i0_param)
        if Tr > 0.0:
            add_lag_recovery(ctrl.block, i_sh_raw, lag_input, i_min_param, i_max_param,
                             'RegulatorRecovery_' + model_name)
        else:
            pass
    i_sh: Var = ctrl.algebraic(
        "i_SH",
        sym.hard_sat(i_sh_raw, i_min_param, i_max_param),
        i0_param,
    )

    # The STATCOM injects purely reactive power in quadrature with bus voltage.
    p_var: Var = vf.add_var(f"P_{model_name}", reference=VarPowerFlowReferenceType.P)
    q_var: Var = vf.add_var(f"Q_{model_name}", reference=VarPowerFlowReferenceType.Q)
    ctrl.block.algebraic_vars.append(p_var)
    ctrl.block.algebraic_vars.append(q_var)
    ctrl.block.algebraic_eqs.append(p_var - Const(0.0))
    ctrl.block.algebraic_eqs.append(q_var - i_sh * vm_var)
    ctrl.block.init_eqs[p_var] = Const(0.0)
    ctrl.block.init_eqs[q_var] = i0_param * Const(v_0)

    # Expose shunt power-flow mappings so the template attaches to a bus.
    ctrl.block.external_mapping = dict([
        (VarPowerFlowReferenceType.Vm, vm_var),
        (VarPowerFlowReferenceType.Va, va_var),
        (VarPowerFlowReferenceType.P, p_var),
        (VarPowerFlowReferenceType.Q, q_var),
    ])

    template: RmsModelTemplate = ctrl.finish((p_var, q_var), "OpenIPSL PSAT STATCOM model")
    template.tpe = DeviceType.ShuntDevice
    return template
