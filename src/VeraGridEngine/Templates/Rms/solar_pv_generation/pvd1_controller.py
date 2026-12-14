# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controller (WECC.PVD1), copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""WECC PVD1 plant controller."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_generation_tripping import (
    build_pvd1_generation_tripping_template,
)
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_pq_priority import (
    build_pvd1_pq_priority_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _attach_subblock(parent: Block, sub_block: Block, inputs: list[Var]) -> list[Var]:
    """Connect a child template block's inputs to parent signals and attach it.

    :param parent: Parent composite block.
    :param sub_block: Child template block to connect and attach.
    :param inputs: Parent variables matching sub_block.in_vars.
    :return: Child block output variables.
    """
    in_var: Var
    for in_var in sub_block.in_vars:
        if in_var in sub_block.init_eqs:
            del sub_block.init_eqs[in_var]
        else:
            pass
    sub_block.connect(list(sub_block.in_vars), inputs)
    parent.add(sub_block)
    return list(sub_block.out_vars)


def build_pvd1_controller_template(
    vf: VarFactory,
    name: str | None = None,
    i_max: float = 1.1,
    pq_flag: bool = True,
    tg: float = 0.02,
    xc: float = 0.0,
    qmx: float = 0.328,
    qmn: float = -0.328,
    v0: float = 0.9,
    v1: float = 1.1,
    dqdv: float = 0.0,
    fdbd: float = -99.0,
    ddn: float = 0.0,
    vr_recov: float = 1.0,
    fr_recov: float = 1.0,
    ft0: float = 0.99,
    ft1: float = 0.995,
    ft2: float = 1.005,
    ft3: float = 1.01,
    vt0: float = 0.88,
    vt1: float = 0.9,
    vt2: float = 1.1,
    vt3: float = 1.2,
    qref: float = 0.0,
    pref: float = 0.8,
    u_0: float = 1.0,
) -> RmsModelTemplate:
    """Build the WECC PVD1 plant controller with Volt/Var, frequency droop, PQ priority, and V/f tripping.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param i_max: Maximum allowable total converter current in per unit.
    :param pq_flag: Current priority flag (True for P priority, False for Q priority).
    :param tg: Inverter current regulator lag time constant in seconds.
    :param xc: Line drop compensation reactance in per unit.
    :param qmx: Maximum reactive power limit in per unit.
    :param qmn: Minimum reactive power limit in per unit.
    :param v0: Low voltage threshold for Volt/Var control in per unit.
    :param v1: High voltage threshold for Volt/Var control in per unit.
    :param dqdv: Voltage/Var droop gain.
    :param fdbd: Over-frequency deadband threshold in per unit.
    :param ddn: Down-regulation droop gain.
    :param vr_recov: Voltage reconnection recovery fraction.
    :param fr_recov: Frequency reconnection recovery fraction.
    :param ft0: Frequency tripping curve point 0 in per unit.
    :param ft1: Frequency tripping curve point 1 in per unit.
    :param ft2: Frequency tripping curve point 2 in per unit.
    :param ft3: Frequency tripping curve point 3 in per unit.
    :param vt0: Voltage tripping curve point 0 in per unit.
    :param vt1: Voltage tripping curve point 1 in per unit.
    :param vt2: Voltage tripping curve point 2 in per unit.
    :param vt3: Voltage tripping curve point 3 in per unit.
    :param qref: Reactive power reference in per unit.
    :param pref: Active power reference in per unit.
    :param u_0: Initial terminal voltage magnitude in per unit.
    :return: Three-input (Vt, It, freq), two-output (Ip, Iq) controller template.
    :raises ValueError: Invalid parameter values or thresholds.
    """
    values: tuple[float, ...] = (
        i_max, tg, xc, qmx, qmn, v0, v1, dqdv, fdbd, ddn, vr_recov, fr_recov,
        ft0, ft1, ft2, ft3, vt0, vt1, vt2, vt3, qref, pref, u_0,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("PVD1 Controller parameters must be finite")
    elif tg < 0.0 or i_max < 0.0:
        raise ValueError("PVD1 Controller tg and i_max must be nonnegative")
    elif qmn > qmx or v0 > v1:
        raise ValueError("PVD1 Controller qmn <= qmx and v0 <= v1 required")
    elif u_0 <= 0.0:
        raise ValueError("PVD1 Controller initial voltage u_0 must be positive")
    else:
        pass

    instance_name: str = "PVD1Controller" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    tg_var: Var = c.parameter("Tg", tg)
    xc_var: Var = c.parameter("Xc", xc)
    qmx_var: Var = c.parameter("Qmx", qmx)
    qmn_var: Var = c.parameter("Qmn", qmn)
    v0_var: Var = c.parameter("v0", v0)
    v1_var: Var = c.parameter("v1", v1)
    dqdv_var: Var = c.parameter("dqdv", dqdv)
    fdbd_var: Var = c.parameter("fdbd", fdbd)
    ddn_var: Var = c.parameter("Ddn", ddn)
    qref_var: Var = c.parameter("Qref", qref)
    pref_var: Var = c.parameter("Pref", pref)
    u0_var: Var = c.parameter("u_0", u_0)

    # Open inputs: terminal voltage Vt, terminal current It, and frequency freq.
    vt: Var = c.input("Vt", u0_var)
    it: Var = c.input("It", Const(0.0))
    freq: Var = c.input("freq", Const(1.0))

    # Volt/Var control with line drop compensation and reactive power limits.
    v_comp: Expr = vt + xc_var * it
    v_db: Expr = sym.max(v_comp - v1_var, Const(0.0)) + sym.min(v_comp - v0_var, Const(0.0))
    q_lim_expr: Expr = sym.hard_sat(qref_var - dqdv_var * v_db, qmn_var, qmx_var)
    q_lim: Var = c.algebraic("Qlim", q_lim_expr, q_lim_expr)

    # Underfrequency / overfrequency down-regulation droop control.
    df: Expr = Const(1.0) - freq
    df_db: Expr = sym.min(df - fdbd_var, Const(0.0))
    p_dem_expr: Expr = pref_var + ddn_var * df_db
    p_dem: Var = c.algebraic("Pdem", p_dem_expr, p_dem_expr)

    # Numerical voltage floor (0.01 pu) before converting power commands to current commands.
    v_eff: Expr = sym.max(vt, Const(0.01))
    ip_unlim: Var = c.algebraic("Ipunlim", p_dem / v_eff, pref_var / sym.max(u0_var, Const(0.01)))
    iq_unlim: Var = c.algebraic("Iqunlim", q_lim / v_eff, q_lim / sym.max(u0_var, Const(0.01)))

    # PQ priority current limiter sub-model.
    pq_prio: RmsModelTemplate = build_pvd1_pq_priority_template(
        vf,
        name=f"{instance_name}_qppriority",
        pq_flag=pq_flag,
        i_max=i_max,
    )
    pq_outputs: list[Var] = _attach_subblock(c.block, pq_prio.block, [ip_unlim, iq_unlim])
    ip_cmd_pq: Var = pq_outputs[0]
    iq_cmd_pq: Var = pq_outputs[1]

    # Frequency and voltage tripping sub-models.
    freq_trip: RmsModelTemplate = build_pvd1_generation_tripping_template(
        vf,
        name=f"{instance_name}_frequency_tripping",
        lv0=ft0,
        lv1=ft1,
        lv2=ft2,
        lv3=ft3,
        recov=fr_recov,
    )
    f_trp_out: list[Var] = _attach_subblock(c.block, freq_trip.block, [freq])

    volt_trip: RmsModelTemplate = build_pvd1_generation_tripping_template(
        vf,
        name=f"{instance_name}_voltage_tripping",
        lv0=vt0,
        lv1=vt1,
        lv2=vt2,
        lv3=vt3,
        recov=vr_recov,
    )
    v_trp_out: list[Var] = _attach_subblock(c.block, volt_trip.block, [vt])

    # Inverter disconnects (multiplier -> 0) if the combined tripping product drops to <= 0.
    trip_product: Expr = f_trp_out[0] * f_trp_out[1] * v_trp_out[0] * v_trp_out[1]
    trip_mult: Var = c.algebraic("TripMult", sym.heaviside(trip_product), Const(1.0))

    # First-order current regulators: Ip has gain +1, Iq has gain -1 per Controller.mo.
    ip_out: Var = c.lag("Ip", trip_mult * ip_cmd_pq, tg_var, tg, pref_var / u0_var)
    iq_out: Var = c.lag("Iq", -trip_mult * iq_cmd_pq, tg_var, tg, -qref_var / u0_var)

    return c.finish((ip_out, iq_out), "WECC PVD1 plant controller")
