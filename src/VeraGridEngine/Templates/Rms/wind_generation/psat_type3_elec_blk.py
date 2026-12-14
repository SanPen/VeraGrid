# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ElecBlk, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ElecBlk algebraic DFIG electrical circuit for PSAT Type 3 wind turbines."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_psat_type3_elec_blk_template(
        vf: VarFactory,
        name: str | None = None,
        Sbase: float = 100000000.0,
        Vbus0: float = 1.0,
        angle_0: float = -0.00243,
        Pc: float = 0.0160000000000082,
        Qc: float = 0.030527374471207,
        omega_m0: float | None = None,
        Pnom: float = 10.0,
        Vbase: float = 400000.0,
        freq: float = 50.0,
        Rs: float = 0.1,
        Xs: float = 1.0,
        Rr: float = 0.1,
        Xr: float = 0.8,
        Xm: float = 30.0,
        Hm: float = 0.3,
        poles: int = 2,
) -> RmsModelTemplate:
    """Build the PSAT Type-3 algebraic stator/rotor electrical block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Sbase: System base apparent power in VA.
    :param Vbus0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in radians.
    :param Pc: Initial active power in pu.
    :param Qc: Initial reactive power in pu.
    :param omega_m0: Optional initial rotor speed in pu.
    :param Pnom: Nominal machine power in VA.
    :param Vbase: Nominal voltage in V.
    :param freq: Nominal frequency in Hz.
    :param Rs: Stator resistance in pu.
    :param Xs: Stator reactance in pu.
    :param Rr: Rotor resistance in pu.
    :param Xr: Rotor reactance in pu.
    :param Xm: Magnetizing reactance in pu.
    :param Hm: Inertia constant in seconds.
    :param poles: Number of pole pairs.
    :return: Network-connected generator electrical circuit template.
    :raises ValueError: Invalid parameters or zero reactances.
    """
    eff_omega_m0: float = (
        min(max(0.5 * Pc * Sbase / Pnom + 0.5, 0.5), 1.0)
        if omega_m0 is None
        else omega_m0
    )
    values: tuple[float, ...] = (
        Sbase, Vbus0, angle_0, Pc, Qc, eff_omega_m0, Pnom, Vbase, freq,
        Rs, Xs, Rr, Xr, Xm, Hm, float(poles),
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('ElecBlk parameters must be finite')
    elif min(Sbase, Vbus0, eff_omega_m0, Pnom, Vbase, freq, Xm, Hm, float(poles)) <= 0.0:
        raise ValueError('ElecBlk base ratings, Xm, Hm, and poles must be positive')
    else:
        pass

    x1_val: float = Xm + Xs
    vds0: float = -Vbus0 * math.sin(angle_0)
    vqs0: float = Vbus0 * math.cos(angle_0)
    denom0: float = Rs * vds0 - x1_val * vqs0
    if denom0 == 0.0 or (Rs * Rs + x1_val * x1_val) == 0.0:
        raise ValueError('ElecBlk steady-state impedance denominator is zero')
    else:
        pass

    iqr0_val: float = -x1_val * Pnom * (2.0 * eff_omega_m0 - 1.0) / Vbus0 / Xm / Sbase / eff_omega_m0
    ids0_val: float = (-(vds0 * vds0) + vds0 * Xm * iqr0_val - x1_val * Qc) / denom0
    iqs0_val: float = (-(vds0 * vqs0) + vqs0 * Xm * iqr0_val - Rs * Qc) / denom0
    idr0_val: float = -(vqs0 + Rs * iqs0_val + x1_val * ids0_val) / Xm

    template_name: str = 'ElecBlk' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    rs_var: Var = c.parameter('Rs', Rs)
    rr_var: Var = c.parameter('Rr', Rr)
    xm_var: Var = c.parameter('Xm', Xm)
    x1_var: Var = c.parameter('x1', x1_val)

    # Declare control inputs from mechanical and rotor-current blocks.
    omega_m: Var = c.input('omega_m', Const(eff_omega_m0))
    idr: Var = c.input('idr', Const(idr0_val))
    iqr: Var = c.input('iqr', Const(iqr0_val))

    # Declare bus voltage ports mapped to the VeraGrid network.
    vm: Var = vf.add_var(name=f'Vm_{template_name}', reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var(name=f'Va_{template_name}', reference=VarPowerFlowReferenceType.Va)
    c.block.in_vars.extend((vm, va))
    c.block.init_eqs[vm] = Const(Vbus0)
    c.block.init_eqs[va] = Const(angle_0)

    # Convert network polar voltage to dq stator voltage (vqs = vr, vds = -vi).
    vds_expr: Expr = -vm * sym.sin(va)
    vqs_expr: Expr = vm * sym.cos(va)
    vds: Var = c.algebraic('vds', vds_expr, vds_expr)
    vqs: Var = c.algebraic('vqs', vqs_expr, vqs_expr)

    vbus_expr: Expr = sym.sqrt(vds * vds + vqs * vqs)
    vbus: Var = c.algebraic('Vbus', vbus_expr, vbus_expr)

    anglebus_expr: Expr = sym.atan2(vm * sym.sin(va), vm * sym.cos(va))
    anglebus: Var = c.algebraic('Anglebus', anglebus_expr, anglebus_expr)

    # Solve stator currents explicitly from vds = -Rs*ids + x1*iqs + Xm*iqr, vqs = -Rs*iqs - x1*ids - Xm*idr.
    z_sq: Expr = rs_var * rs_var + x1_var * x1_var
    ids_expr: Expr = (rs_var * (xm_var * iqr - vds) - x1_var * (xm_var * idr + vqs)) / z_sq
    iqs_expr: Expr = (x1_var * (vds - xm_var * iqr) - rs_var * (xm_var * idr + vqs)) / z_sq
    ids: Var = c.algebraic('ids', ids_expr, ids_expr)
    iqs: Var = c.algebraic('iqs', iqs_expr, iqs_expr)

    slip_expr: Expr = Const(1.0) - omega_m
    slip: Var = c.algebraic('slip', slip_expr, slip_expr)

    # Rotor voltages follow ElecBlk runtime equations (using x1).
    vdr_expr: Expr = -rr_var * idr + slip * (x1_var * iqr + xm_var * iqs)
    vqr_expr: Expr = -rr_var * iqr - slip * (x1_var * idr + xm_var * ids)
    vdr: Var = c.algebraic('vdr', vdr_expr, vdr_expr)
    vqr: Var = c.algebraic('vqr', vqr_expr, vqr_expr)

    # Active and reactive power injections into the bus and electromagnetic torque.
    p_expr: Expr = vds * ids + vqs * iqs + vdr * idr + vqr * iqr
    p_var: Var = vf.add_var(name=f'P_{template_name}', reference=VarPowerFlowReferenceType.P)
    c.block.algebraic_vars.append(p_var)
    c.block.algebraic_eqs.append(p_var - p_expr)
    c.block.init_eqs[p_var] = p_expr

    q_expr: Expr = (-xm_var * vbus * idr / x1_var) - (vbus * vbus / xm_var)
    q_var: Var = vf.add_var(name=f'Q_{template_name}', reference=VarPowerFlowReferenceType.Q)
    c.block.algebraic_vars.append(q_var)
    c.block.algebraic_eqs.append(q_var - q_expr)
    c.block.init_eqs[q_var] = q_expr

    tel_expr: Expr = xm_var * (iqr * ids - idr * iqs)
    tel: Var = c.algebraic('Tel', tel_expr, tel_expr)

    c.block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_var),
        (VarPowerFlowReferenceType.Q, q_var),
    ))

    template: RmsModelTemplate = c.finish(
        (tel, vbus, p_var, q_var, anglebus),
        'OpenIPSL PSAT Type 3 ElecBlk DFIG electrical circuit',
    )
    template.tpe = DeviceType.GeneratorDevice
    return template
