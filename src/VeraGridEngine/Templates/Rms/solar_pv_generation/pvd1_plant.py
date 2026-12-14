# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PlantPVD1 (WECC.PVD1), copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""WECC PVD1 solar PV plant template combining Controller, ElmGenstat, and StaVmea."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_controller import (
    build_pvd1_controller_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _find_event_var(block: Block, prefix: str) -> Var:
    """Locate a parameter variable in ``block.event_dict`` by name prefix.

    :param block: Symbolic block whose event dictionary contains the parameter.
    :param prefix: Variable name prefix to match.
    :return: Matching symbolic variable.
    :raises KeyError: No variable with the requested prefix exists.
    """
    var: Var
    for var in block.event_dict:
        if var.name.startswith(prefix):
            return var
        else:
            pass
    raise KeyError(f"Parameter with prefix '{prefix}' not found in block '{block.name}'")


def build_pvd1_plant_template(
    vf: VarFactory,
    name: str | None = None,
    m_b: float = 100.0,
    s_b: float = 100.0,
    fn: float = 50.0,
    tfe: float = 0.06,
    p_0: float = 1.0,
    q_0: float = 0.0,
    v_0: float = 1.0,
    angle_0: float = 0.0,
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
) -> RmsModelTemplate:
    """Build the WECC PlantPVD1 network-connected solar PV plant template.

    Combines the PVD1 controller, the ElmGenstat current-source network interface,
    and the StaVmea voltage and frequency measurement block. Active and reactive
    power references initialize from the solved power-flow ``P`` and ``Q`` scaled
    by ``S_b / M_b``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param m_b: PV plant base apparent power in MVA.
    :param s_b: System base apparent power in MVA.
    :param fn: Nominal system frequency in Hz.
    :param tfe: StaVmea frequency measurement filter time constant in seconds.
    :param p_0: Default initial active power in MW (or same base units as m_b).
    :param q_0: Default initial reactive power in MVAr (or same base units as m_b).
    :param v_0: Default initial terminal voltage magnitude in per unit.
    :param angle_0: Default initial terminal voltage angle in radians.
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
    :return: Network-connected WECC PVD1 solar PV plant template.
    :raises ValueError: Invalid base powers, frequency, time constants, or controller limits.
    """
    values: tuple[float, ...] = (m_b, s_b, fn, tfe, p_0, q_0, v_0, angle_0)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("PlantPVD1 parameters must be finite")
    elif m_b <= 0.0 or s_b <= 0.0 or fn <= 0.0 or v_0 <= 0.0:
        raise ValueError("PlantPVD1 base powers, frequency, and initial voltage must be positive")
    elif tfe <= 0.0:
        raise ValueError("PlantPVD1 StaVmea filter time Tfe must be positive")
    else:
        pass

    label: str = "PlantPVD1" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Terminal interface variables mapped to the RMS network solver.
    vm: Var = vf.add_var(f"Vm_{label}", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var(f"Va_{label}", reference=VarPowerFlowReferenceType.Va)
    p: Var = vf.add_var(f"P_{label}", reference=VarPowerFlowReferenceType.P)
    q: Var = vf.add_var(f"Q_{label}", reference=VarPowerFlowReferenceType.Q)

    # Plant and measurement parameters.
    m_b_var: Var = vf.add_var(f"M_b_{label}")
    s_b_var: Var = vf.add_var(f"S_b_{label}")
    fn_var: Var = vf.add_var(f"fn_{label}")
    tfe_var: Var = vf.add_var(f"Tfe_{label}")

    # Build the inner WECC PVD1 controller and bind its references to power-flow P, Q, Vm.
    ctrl_template: RmsModelTemplate = build_pvd1_controller_template(
        vf,
        name=f"{label}_pvd1",
        i_max=i_max,
        pq_flag=pq_flag,
        tg=tg,
        xc=xc,
        qmx=qmx,
        qmn=qmn,
        v0=v0,
        v1=v1,
        dqdv=dqdv,
        fdbd=fdbd,
        ddn=ddn,
        vr_recov=vr_recov,
        fr_recov=fr_recov,
        ft0=ft0,
        ft1=ft1,
        ft2=ft2,
        ft3=ft3,
        vt0=vt0,
        vt1=vt1,
        vt2=vt2,
        vt3=vt3,
        qref=q_0 / m_b,
        pref=p_0 / m_b,
        u_0=v_0,
    )
    ctrl_block: Block = ctrl_template.block
    pref_param: Var = _find_event_var(ctrl_block, "Pref_")
    qref_param: Var = _find_event_var(ctrl_block, "Qref_")
    u0_param: Var = _find_event_var(ctrl_block, "u_0_")
    ctrl_block.event_dict[pref_param] = p * (s_b_var / m_b_var)
    ctrl_block.event_dict[qref_param] = q * (s_b_var / m_b_var)
    ctrl_block.event_dict[u0_param] = vm

    # ElmGenstat network interface variables (rectangular voltage/current and terminal magnitude).
    p_vr: Var = vf.add_var(f"p_vr_{label}")
    p_vi: Var = vf.add_var(f"p_vi_{label}")
    p_ir: Var = vf.add_var(f"p_ir_{label}")
    p_ii: Var = vf.add_var(f"p_ii_{label}")
    v_gen: Var = vf.add_var(f"v_gen_{label}")
    i_gen: Var = vf.add_var(f"i_gen_{label}")

    # StaVmea frequency measurement states and algebraic frequency output.
    cosphi: Var = vf.add_var(f"cosphi_{label}")
    sinphi: Var = vf.add_var(f"sinphi_{label}")
    df: Var = vf.add_var(f"df_{label}")
    fe: Var = vf.add_var(f"fe_{label}")

    # Connect controller inputs (Vt, It, freq) to ElmGenstat and StaVmea signals.
    in_var: Var
    for in_var in ctrl_block.in_vars:
        if in_var in ctrl_block.init_eqs:
            del ctrl_block.init_eqs[in_var]
        else:
            pass
    ctrl_block.connect(list(ctrl_block.in_vars), [v_gen, i_gen, fe])
    ip_out: Var = ctrl_block.out_vars[0]
    iq_out: Var = ctrl_block.out_vars[1]

    # ElmGenstat equations: phasor conversion, current injection, and power balance.
    p_vr_expr: Expr = vm * sym.cos(va)
    p_vi_expr: Expr = vm * sym.sin(va)
    v_gen_expr: Expr = sym.sqrt(p_vr * p_vr + p_vi * p_vi)
    v_safe: Expr = sym.max(v_gen, Const(1e-6))
    cosu_expr: Expr = p_vr / v_safe
    sinu_expr: Expr = p_vi / v_safe
    p_ir_expr: Expr = -(m_b_var / s_b_var) * (ip_out * cosu_expr - iq_out * sinu_expr)
    p_ii_expr: Expr = -(m_b_var / s_b_var) * (ip_out * sinu_expr + iq_out * cosu_expr)
    i_gen_expr: Expr = sym.sqrt(p_ir * p_ir + p_ii * p_ii) * (s_b_var / m_b_var)
    p_expr: Expr = -(p_vr * p_ir + p_vi * p_ii)
    q_expr: Expr = -(p_vi * p_ir - p_vr * p_ii)

    # StaVmea equations: filtered unit phasor derivatives and frequency deviation df.
    d_cosphi_expr: Expr = (cosu_expr - cosphi) / tfe_var
    d_sinphi_expr: Expr = (sinu_expr - sinphi) / tfe_var
    use_cos: Expr = sym.heaviside(sym.abs(cosphi) - sym.abs(sinphi))
    df_cos: Expr = sym.safe_divide(d_sinphi_expr, cosphi, Const(1.0))
    df_sin: Expr = sym.safe_divide(-d_cosphi_expr, sinphi, Const(1.0))
    df_expr: Expr = (use_cos * df_cos + (Const(1.0) - use_cos) * df_sin) / (
        Const(2.0 * math.pi) * fn_var
    )
    fe_expr: Expr = Const(1.0) + df

    algebraic_vars: list[Var] = list((p, q, p_vr, p_vi, v_gen, p_ir, p_ii, i_gen, df, fe))
    algebraic_eqs: list[Expr] = list((
        p - p_expr,
        q - q_expr,
        p_vr - p_vr_expr,
        p_vi - p_vi_expr,
        v_gen - v_gen_expr,
        p_ir - p_ir_expr,
        p_ii - p_ii_expr,
        i_gen - i_gen_expr,
        df - df_expr,
        fe - fe_expr,
    ))
    state_vars: list[Var] = list((cosphi, sinphi))
    diff_vars: list[Var] = list((
        vf.add_diff_var(name=f"d_cosphi_{label}", base_var=cosphi),
        vf.add_diff_var(name=f"d_sinphi_{label}", base_var=sinphi),
    ))
    state_eqs: list[Expr] = list((d_cosphi_expr, d_sinphi_expr))

    init_eqs: dict[Var, Expr] = dict((
        (p_vr, p_vr_expr),
        (p_vi, p_vi_expr),
        (v_gen, v_gen_expr),
        (cosphi, cosu_expr),
        (sinphi, sinu_expr),
        (df, Const(0.0)),
        (fe, Const(1.0)),
        (p_ir, p_ir_expr),
        (p_ii, p_ii_expr),
        (i_gen, i_gen_expr),
    ))

    event_dict: dict[Var, Expr] = dict((
        (m_b_var, vf.add_const(m_b)),
        (s_b_var, vf.add_const(s_b)),
        (fn_var, vf.add_const(fn)),
        (tfe_var, vf.add_const(tfe)),
    ))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p),
        (VarPowerFlowReferenceType.Q, q),
    ))

    block: Block = Block(
        state_vars=state_vars,
        diff_vars=diff_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va)),
        out_vars=list((p, q)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
        name=label,
    )
    block.add(ctrl_block)
    template.block = block
    template.comment = "OpenIPSL WECC PlantPVD1 solar PV plant"
    return template
