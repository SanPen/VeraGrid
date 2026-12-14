# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PSAT_WT, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT_WT composite Type 3 DFIG wind turbine RMS model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_elec_blk import (
    build_psat_type3_elec_blk_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_elec_dyn_blk import (
    build_psat_type3_elec_dyn_blk_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_mecha_blk import (
    build_psat_type3_mecha_blk_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_pitch_control import (
    build_psat_type3_pitch_control_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_wind_blk import (
    build_psat_type3_wind_blk_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import DeviceType


def _connect_port(target_block: Block, in_var: Var, out_var: Var) -> None:
    """Connect an input port to an upstream output without clobbering upstream init_eqs.

    :param target_block: Downstream block owning ``in_var``.
    :param in_var: Input variable to substitute.
    :param out_var: Upstream output variable.
    :return: None.
    """
    if in_var in target_block.init_eqs:
        del target_block.init_eqs[in_var]
    else:
        pass
    target_block.connect(list((in_var,)), list((out_var,)))


def _solve_equilibrium_wind_speed(
        omega_m0: float,
        target_torque: float,
        vw_base: float,
        rho: float,
        S_b: float,
        l: float,
        ngb: float,
        wbase: float,
) -> float:
    """Find the per-unit wind speed where aerodynamic torque matches electrical torque.

    :param omega_m0: Initial rotor speed in pu.
    :param target_torque: Initial electromagnetic torque in pu.
    :param vw_base: Nominal wind speed in m/s.
    :param rho: Air density in kg/m^3.
    :param S_b: System base apparent power in VA.
    :param l: Blade length in m.
    :param ngb: Gearbox ratio.
    :param wbase: Angular speed basis in rad/s.
    :return: Equilibrium wind speed in pu of ``vw_base``.
    """
    radapt: float = ngb * l
    ar: float = math.pi * l * l

    low: float = 0.05
    high: float = 5.0
    mid: float = 1.0
    for _ in range(60):
        mid = 0.5 * (low + high)
        lam: float = omega_m0 * wbase * radapt / (mid * vw_base)
        inv_lami: float = 1.0 / lam - 0.035
        if inv_lami <= 0.0:
            low = mid
        else:
            lami: float = 1.0 / inv_lami
            cp: float = 0.22 * (116.0 / lami - 5.0) * math.exp(-12.5 / lami)
            pw: float = 0.5 * rho * cp * ar * ((mid * vw_base) ** 3) / S_b
            tm: float = pw / omega_m0
            if tm < target_torque:
                low = mid
            else:
                high = mid
    return mid


def build_psat_type3_wind_turbine_template(
        vf: VarFactory,
        name: str | None = None,
        V_0: float = 1.0,
        angle_0: float = -0.00243,
        P_0: float = 0.0160000000000082,
        Q_0: float = 0.030527374471207,
        S_b: float = 100000000.0,
        V_b: float = 400000.0,
        Pnom: float = 10000000.0,
        fn: float = 50.0,
        rho: float = 1.225,
        vw_base: float = 15.0,
        Rs_machine: float = 0.01,
        Xs_machine: float = 0.1,
        Rr_machine: float = 0.01,
        Xr_machine: float = 0.08,
        Xm_machine: float = 3.0,
        Hm_machine: float = 3.0,
        Kp: float = 10.0,
        Tp: float = 3.0,
        Kv: float = 10.0,
        Te: float = 0.01,
        l: float = 75.0,
        poles: int = 2,
        nblades: int = 3,
        ngb: float = 0.01123596,
) -> RmsModelTemplate:
    """Build the PSAT_WT Type-3 DFIG wind turbine composite template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param V_0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in radians.
    :param P_0: Initial active power in pu.
    :param Q_0: Initial reactive power in pu.
    :param S_b: System base apparent power in VA.
    :param V_b: Rated voltage in V.
    :param Pnom: Nominal turbine power in VA.
    :param fn: Nominal frequency in Hz.
    :param rho: Air density in kg/m^3.
    :param vw_base: Nominal wind speed in m/s.
    :param Rs_machine: Stator resistance on machine base in pu.
    :param Xs_machine: Stator reactance on machine base in pu.
    :param Rr_machine: Rotor resistance on machine base in pu.
    :param Xr_machine: Rotor reactance on machine base in pu.
    :param Xm_machine: Magnetizing reactance on machine base in pu.
    :param Hm_machine: Inertia constant on machine base in seconds.
    :param Kp: Pitch control proportional gain.
    :param Tp: Pitch control time constant in seconds.
    :param Kv: Voltage control gain.
    :param Te: Power control time constant in seconds.
    :param l: Blade length in m.
    :param poles: Number of pole pairs.
    :param nblades: Number of blades.
    :param ngb: Gearbox ratio.
    :return: Network-connected Type-3 DFIG wind turbine template.
    :raises ValueError: Invalid machine, aerodynamic, or control parameters.
    """
    values: tuple[float, ...] = (
        V_0, angle_0, P_0, Q_0, S_b, V_b, Pnom, fn, rho, vw_base,
        Rs_machine, Xs_machine, Rr_machine, Xr_machine, Xm_machine, Hm_machine,
        Kp, Tp, Kv, Te, l, float(poles), float(nblades), ngb,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PSAT_WT parameters must be finite')
    elif min(V_0, S_b, V_b, Pnom, fn, rho, vw_base, Xm_machine, Hm_machine, l, float(poles), float(nblades), ngb) <= 0.0:
        raise ValueError('PSAT_WT base ratings and physical dimensions must be positive')
    else:
        pass

    template_name: str = 'PSAT_WT' if name is None else name

    # Convert machine-base parameters to system-base parameters as in PSAT_WT.mo.
    base_ratio: float = S_b / Pnom
    rs: float = Rs_machine * base_ratio
    xs: float = Xs_machine * base_ratio
    rr: float = Rr_machine * base_ratio
    xr: float = Xr_machine * base_ratio
    xm: float = Xm_machine * base_ratio
    hm: float = Hm_machine * Pnom / S_b

    pmax: float = 1.0 * Pnom / S_b
    pmin: float = 0.0 * Pnom / S_b
    qmax: float = 0.7 * Pnom / S_b
    qmin: float = -0.7 * Pnom / S_b
    x1: float = xs + xm
    iqr_max: float = -x1 * pmin / xm
    iqr_min: float = -pmax * x1 / xm
    idr_min: float = (-qmax * x1 / xm) - x1 / (xm * xm)
    idr_max: float = (-qmin * x1 / xm) - x1 / (xm * xm)

    theta_max: float = 0.78539816339
    theta_min: float = 0.0
    theta_p0: float = 0.0
    omega_m0: float = min(max(0.5 * P_0 * S_b / Pnom + 0.5, 0.5), 1.0)
    wbase: float = 2.0 * math.pi * fn / float(poles)

    # Instantiate the five PSAT_WT sub-blocks.
    elec_dyn: RmsModelTemplate = build_psat_type3_elec_dyn_blk_template(
        vf=vf,
        name=f'{template_name}_elecDyn',
        Sbase=S_b,
        Vbus0=V_0,
        angle_0=angle_0,
        Pc=P_0,
        Qc=Q_0,
        omega_m0=omega_m0,
        Pnom=Pnom,
        Vbase=V_b,
        freq=fn,
        Rs=rs,
        Xs=xs,
        Rr=rr,
        Xr=xr,
        Xm=xm,
        Hm=hm,
        iqr_max=iqr_max,
        idr_max=idr_max,
        iqr_min=iqr_min,
        idr_min=idr_min,
        poles=poles,
        Kv=Kv,
        Te=Te,
    )
    elec_circuit: RmsModelTemplate = build_psat_type3_elec_blk_template(
        vf=vf,
        name=f'{template_name}_elecCircuit',
        Sbase=S_b,
        Vbus0=V_0,
        angle_0=angle_0,
        Pc=P_0,
        Qc=Q_0,
        omega_m0=omega_m0,
        Pnom=Pnom,
        Vbase=V_b,
        freq=fn,
        Rs=rs,
        Xs=xs,
        Rr=rr,
        Xr=xr,
        Xm=xm,
        Hm=hm,
        poles=poles,
    )
    wind_blk: RmsModelTemplate = build_psat_type3_wind_blk_template(
        vf=vf,
        name=f'{template_name}_windBlk1',
        vw_base=vw_base,
        rho=rho,
        Sbase=S_b,
        l=l,
        ngb=ngb,
        poles=poles,
        freq=fn,
        wbase=wbase,
    )
    mecha_blk: RmsModelTemplate = build_psat_type3_mecha_blk_template(
        vf=vf,
        name=f'{template_name}_mechaBlk1',
        Sbase=S_b,
        Pnom=Pnom,
        Hm=hm,
        Pc=P_0,
    )
    pitch_control: RmsModelTemplate = build_psat_type3_pitch_control_template(
        vf=vf,
        name=f'{template_name}_pitchControl1',
        Kp=Kp,
        Tp=Tp,
        theta_p0=theta_p0,
        theta_p_min=theta_min,
        theta_p_max=theta_max,
    )

    # Compute equilibrium electromagnetic torque to seed the wind-speed input at t=0.
    vds0: float = -V_0 * math.sin(angle_0)
    vqs0: float = V_0 * math.cos(angle_0)
    denom0: float = rs * vds0 - x1 * vqs0
    iqr0: float = -x1 * Pnom * (2.0 * omega_m0 - 1.0) / V_0 / xm / S_b / omega_m0
    ids0: float = (-(vds0 * vds0) + vds0 * xm * iqr0 - x1 * Q_0) / denom0
    iqs0: float = (-(vds0 * vqs0) + vqs0 * xm * iqr0 - rs * Q_0) / denom0
    idr0: float = -(vqs0 + rs * iqs0 + x1 * ids0) / xm
    tel0: float = xm * (iqr0 * ids0 - idr0 * iqs0)
    vw0: float = _solve_equilibrium_wind_speed(
        omega_m0=omega_m0,
        target_torque=tel0,
        vw_base=vw_base,
        rho=rho,
        S_b=S_b,
        l=l,
        ngb=ngb,
        wbase=wbase,
    )
    wind_blk.block.init_eqs[wind_blk.block.in_vars[0]] = Const(vw0)

    # Wire the five blocks according to PSAT_WT.mo connect() equations.
    omega_m_out: Var = mecha_blk.block.out_vars[0]
    idr_out: Var = elec_dyn.block.out_vars[0]
    iqr_out: Var = elec_dyn.block.out_vars[1]
    tel_out: Var = elec_circuit.block.out_vars[0]
    vbus_out: Var = elec_circuit.block.out_vars[1]
    p_out: Var = elec_circuit.block.out_vars[2]
    q_out: Var = elec_circuit.block.out_vars[3]
    anglebus_out: Var = elec_circuit.block.out_vars[4]
    tm_out: Var = wind_blk.block.out_vars[0]
    theta_p_out: Var = pitch_control.block.out_vars[0]

    _connect_port(elec_dyn.block, elec_dyn.block.in_vars[0], omega_m_out)
    _connect_port(elec_dyn.block, elec_dyn.block.in_vars[1], vbus_out)
    _connect_port(elec_circuit.block, elec_circuit.block.in_vars[0], omega_m_out)
    _connect_port(elec_circuit.block, elec_circuit.block.in_vars[1], idr_out)
    _connect_port(elec_circuit.block, elec_circuit.block.in_vars[2], iqr_out)
    _connect_port(mecha_blk.block, mecha_blk.block.in_vars[0], tm_out)
    _connect_port(mecha_blk.block, mecha_blk.block.in_vars[1], tel_out)
    _connect_port(wind_blk.block, wind_blk.block.in_vars[1], theta_p_out)
    _connect_port(wind_blk.block, wind_blk.block.in_vars[2], omega_m_out)
    _connect_port(pitch_control.block, pitch_control.block.in_vars[0], omega_m_out)

    # Merge all five sub-blocks into a single flat generator block.
    root_block: Block = Block(name=template_name)
    root_block.merge_incoming_block(elec_circuit.block)
    root_block.merge_incoming_block(elec_dyn.block)
    root_block.merge_incoming_block(mecha_blk.block)
    root_block.merge_incoming_block(wind_blk.block)
    root_block.merge_incoming_block(pitch_control.block)

    vm_var: Var = elec_circuit.block.in_vars[3]
    va_var: Var = elec_circuit.block.in_vars[4]
    vw_var: Var = wind_blk.block.in_vars[0]
    root_block.in_vars = list((vm_var, va_var, vw_var))
    root_block.out_vars = list((p_out, q_out, vbus_out, anglebus_out, omega_m_out, theta_p_out))

    template: RmsModelTemplate = RmsModelTemplate(name=template_name)
    template.tpe = DeviceType.GeneratorDevice
    template.block = root_block
    template.comment = 'OpenIPSL PSAT_WT Type 3 DFIG wind turbine composite model'
    return template
