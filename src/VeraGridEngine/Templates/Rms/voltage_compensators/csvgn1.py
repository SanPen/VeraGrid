# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.PSSE.CSVGN1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSS/E CSVGN1 static shunt compensator RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.common.simple_lag import add_lag_recovery
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_csvgn1_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100.0e6,
    Q_0: float = 0.0,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    K: float = 1.0,
    T1: float = 0.0,
    T2: float = 0.0,
    T3: float = 0.0,
    T4: float = 0.0,
    T5: float = 0.0,
    RMIN: float = 0.0,
    VMAX: float = 0.5,
    VMIN: float = 0.0,
    CBASE: float = 100.0e6,
    MBASE: float = 100.0e6,
) -> RmsModelTemplate:
    """Build the PSS/E ``CSVGN1`` static shunt compensator RMS template.

    Reproduces ``Electrical.Banks.PSSE.CSVGN1``: the bus voltage error
    ``V - Vref - VOTHSG`` passes through the lead-lag ``K * (1 + s*T1)/(1 + s*T3)``,
    the non-windup bounded lead-lag ``(1 + s*T2)/(1 + s*T4)`` with limits
    ``[VMIN, VMAX]``, and the thyristor lag ``1/(1 + s*T5)`` with limits
    ``[RMIN/MBASE, 1]``. The resulting susceptance ``Y = CBASE/S_b - (MBASE/S_b)*u_thy``
    injects purely reactive current ``Ir = Y * Vi`` and ``Ii = -Y * Vr`` into the bus.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``CSVGN1``.
    :param S_b: System apparent-power base in VA.
    :param Q_0: Initial reactive power output in var.
    :param v_0: Initial terminal voltage magnitude in per unit.
    :param angle_0: Initial terminal voltage angle in radians.
    :param K: Regulator steady-state gain.
    :param T1: First lead time constant in seconds.
    :param T2: Second lead time constant in seconds.
    :param T3: First lag time constant in seconds.
    :param T4: Second lag time constant in seconds.
    :param T5: Thyristor bridge lag time constant in seconds.
    :param RMIN: Reactor minimum var output in var.
    :param VMAX: Upper limit on the second lead-lag stage in per unit.
    :param VMIN: Lower limit on the second lead-lag stage in per unit.
    :param CBASE: Capacitor bank rating in var.
    :param MBASE: SVC power range in VA.
    :return: Configured CSVGN1 RMS model template.
    :raises ValueError: Invalid or nonfinite parameters or improper lead-lag times.
    """
    all_values: tuple[float, ...] = (
        S_b, Q_0, v_0, angle_0, K, T1, T2, T3, T4, T5, RMIN, VMAX, VMIN, CBASE, MBASE
    )
    if not all(math.isfinite(val) for val in all_values):
        raise ValueError("CSVGN1 parameters must be finite")
    elif S_b <= 0.0 or MBASE <= 0.0 or v_0 <= 0.0 or K == 0.0:
        raise ValueError("CSVGN1 requires positive S_b, MBASE, v_0 and nonzero K")
    elif min(T1, T2, T3, T4, T5) < 0.0:
        raise ValueError("CSVGN1 time constants must be nonnegative")
    elif T3 == 0.0 and T1 != 0.0:
        raise ValueError("CSVGN1 requires T3 > 0 when T1 > 0")
    elif T2 > 0.0 and T4 == 0.0:
        raise ValueError("CSVGN1 requires T4 > 0 when T2 > 0")
    elif VMIN > VMAX or RMIN / MBASE > 1.0:
        raise ValueError("CSVGN1 limits must be ordered (VMIN <= VMAX, RMIN/MBASE <= 1)")
    else:
        pass

    instance_name: str = "CSVGN1" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare system and device parameters.
    s_b_var: Var = c.parameter("S_b", S_b)
    q_0_var: Var = c.parameter("Q_0", Q_0)
    v_0_var: Var = c.parameter("v_0", v_0)
    k_var: Var = c.parameter("K", K)
    t1_var: Var = c.parameter("T1", T1)
    t2_var: Var = c.parameter("T2", T2)
    t3_var: Var = c.parameter("T3", T3)
    t4_var: Var = c.parameter("T4", T4)
    t5_var: Var = c.parameter("T5", T5)
    rmin_var: Var = c.parameter("RMIN", RMIN)
    vmax_var: Var = c.parameter("VMAX", VMAX)
    vmin_var: Var = c.parameter("VMIN", VMIN)
    cbase_var: Var = c.parameter("CBASE", CBASE)
    mbase_var: Var = c.parameter("MBASE", MBASE)

    # Network bus voltage phasor inputs.
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    c.block.in_vars.append(vr)
    c.block.in_vars.append(vi)
    c.block.init_eqs[vr] = Const(v_0 * math.cos(angle_0))
    c.block.init_eqs[vi] = Const(v_0 * math.sin(angle_0))

    # Measured voltage magnitude and auxiliary stabilizer signal inputs.
    v_in: Var = c.input("V", sym.sqrt(vr ** 2 + vi ** 2))
    vothsg: Var = c.input("VOTHSG", Const(0.0))

    # Compute equilibrium operating point from initial reactive power Q_0.
    y0: Expr = (q_0_var / s_b_var) / (v_0_var * v_0_var)
    k50: Expr = (cbase_var / s_b_var - y0) / (mbase_var / s_b_var)
    k30: Expr = k50
    k0: Expr = k30 / k_var

    # Hold reference voltage Vref so the regulator starts at zero derivative.
    vref_var: Var = vf.add_var(name=f"Vref_{instance_name}")
    c.block.event_dict[vref_var] = v_in - k0

    # Voltage error and cascaded lead-lag / thyristor lag control path.
    verr: Var = c.algebraic("Verr", v_in - vref_var - vothsg, k0)
    lead_lag_out: Var = c.lead_lag("LeadLag", k_var * verr, t1_var, t3_var, T1, T3, k30)
    lim_lead_lag_out: Var
    if T2 > 0.0:
        lim_lead_lag_out = c.bounded_lead_lag(
            "LeadLagLim", lead_lag_out, t2_var, t4_var, T2, T4, k30, vmin_var, vmax_var)
    else:
        regulator_memory: Var = c.lag("LeadLagLimMemory", lead_lag_out, t4_var, T4, k30)
        if T4 > 0.0:
            add_lag_recovery(c.block, regulator_memory, lead_lag_out, vmin_var, vmax_var,
                             'RegulatorRecovery_' + instance_name)
        else:
            pass
        lim_lead_lag_out = c.algebraic("LeadLagLim", sym.hard_sat(regulator_memory, vmin_var, vmax_var), k30)
    thyristor_memory: Var = c.lag("LagLimMemory", lim_lead_lag_out, t5_var, T5, k50)
    if T5 > 0.0:
        add_lag_recovery(c.block, thyristor_memory, lim_lead_lag_out, rmin_var / mbase_var,
                         Const(1.0), 'ThyristorRecovery_' + instance_name)
    else:
        pass
    thyristor_out: Var = c.algebraic("LagLim", sym.hard_sat(thyristor_memory, rmin_var / mbase_var,
                                                              Const(1.0)), k50)
    y_out: Var = c.algebraic(
        "Y", cbase_var / s_b_var - (mbase_var / s_b_var) * thyristor_out, y0
    )

    # Shunt current injected into the bus: Ir + j*Ii = -j * Y * (Vr + j*Vi).
    ir: Var = c.algebraic("Ir", y_out * vi, y0 * vi)
    ii: Var = c.algebraic("Ii", -y_out * vr, -y0 * vr)

    c.block.external_mapping[VarPowerFlowReferenceType.Vr] = vr
    c.block.external_mapping[VarPowerFlowReferenceType.Vi] = vi
    c.block.external_mapping[VarPowerFlowReferenceType.Ir] = ir
    c.block.external_mapping[VarPowerFlowReferenceType.Ii] = ii

    template: RmsModelTemplate = c.finish(
        (y_out, ir, ii), "OpenIPSL PSS/E CSVGN1 static shunt compensator"
    )
    template.tpe = DeviceType.ShuntDevice
    return template
