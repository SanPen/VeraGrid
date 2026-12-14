# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Turbine.Turbine_Model,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Pitch, torque/power control, rotor, and aerodynamic wind turbine model for GE Type 3."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_rotor_model import (
    build_ge_type3_rotor_model_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_wind_power_model import (
    build_ge_type3_wind_power_model_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_ge_type3_turbine_model_template(
        vf: VarFactory,
        name: str | None = None,
        GEN_base: float = 1000000.0,
        WT_base: float = 1000000.0,
        Kpp: float = 1.0,
        Kip: float = 1.0,
        pirat: float = 1.0,
        pimax: float = 1.0,
        pimin: float = 1.0,
        pwrat: float = 1.0,
        pwmax: float = 1.0,
        pwmin: float = 1.0,
        Kic: float = 1.0,
        Kpc: float = 1.0,
        Tp: float = 1.0,
        Tpc: float = 1.0,
        Kptrq: float = 1.0,
        Kitrq: float = 1.0,
        Dtg: float = 1.0,
        H: float = 1.0,
        Hg: float = 1.0,
        Ktg: float = 1.0,
        KI: float = 1.0,
        wndtge_kp: float = 1.0,
        wt_x0_0: float = 1.0,
        wt_x1_0: float = 1.0,
        wt_x2_0: float = 1.0,
        wt_x3_0: float = 1.0,
        wt_x4_0: float = 1.0,
        wt_x5_0: float = 1.0,
        wt_x6_0: float = 1.0,
        wt_x7_0: float = 1.0,
        wt_x8_0: float = 1.0,
        wt_x9_0: float = 1.0,
        wbase: float = 1.0,
        wndtge_ang0: float = 1.0,
        wndtge_spd0: float = 1.0,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Turbine.Turbine_Model`` template.

    Combines the two-mass rotor shaft, aerodynamic wind-power conversion,
    pitch controller with pitch compensation and anti-windup, and torque/power
    command controller with rate and magnitude limits.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param GEN_base: Generator apparent power base in VA.
    :param WT_base: Wind turbine power base in VA.
    :param Kpp: Pitch proportional gain.
    :param Kip: Pitch integral gain.
    :param pirat: Symmetric pitch rate limit in rad/s.
    :param pimax: Maximum pitch angle in rad.
    :param pimin: Minimum pitch angle in rad.
    :param pwrat: Symmetric active-power command rate limit in pu/s.
    :param pwmax: Maximum active-power command in pu on WT base.
    :param pwmin: Minimum active-power command in pu on WT base.
    :param Kic: Pitch compensation integral gain.
    :param Kpc: Pitch compensation proportional gain.
    :param Tp: Pitch actuator time constant in seconds.
    :param Tpc: Power-order lag time constant in seconds.
    :param Kptrq: Torque controller proportional gain.
    :param Kitrq: Torque controller integral gain.
    :param Dtg: Two-mass shaft damping coefficient in pu.
    :param H: Turbine inertia constant in seconds.
    :param Hg: Generator inertia constant in seconds.
    :param Ktg: Two-mass shaft stiffness coefficient in pu.
    :param KI: Tip-speed ratio scaling constant.
    :param wndtge_kp: Aerodynamic power coefficient scaling constant.
    :param wt_x0_0: Initial pitch angle state parameter.
    :param wt_x1_0: Initial pitch integrator state parameter.
    :param wt_x2_0: Initial torque integrator state parameter.
    :param wt_x3_0: Initial pitch-compensation integrator state parameter.
    :param wt_x4_0: Initial power-order state parameter.
    :param wt_x5_0: Initial speed-reference filter state parameter.
    :param wt_x6_0: Initial turbine speed deviation state parameter.
    :param wt_x7_0: Initial turbine angle state parameter.
    :param wt_x8_0: Initial generator speed deviation state parameter.
    :param wt_x9_0: Initial generator angle state parameter.
    :param wbase: Base angular frequency in rad/s.
    :param wndtge_ang0: Initial shaft twist angle offset.
    :param wndtge_spd0: Initial shaft speed offset in pu.
    :return: Two-input, one-output wind turbine template.
    :raises ValueError: Invalid, nonfinite, or inconsistent parameters.
    """
    values: tuple[float, ...] = (
        GEN_base, WT_base, Kpp, Kip, pirat, pimax, pimin, pwrat, pwmax, pwmin,
        Kic, Kpc, Tp, Tpc, Kptrq, Kitrq, Dtg, H, Hg, Ktg, KI, wndtge_kp,
        wt_x0_0, wt_x1_0, wt_x2_0, wt_x3_0, wt_x4_0, wt_x5_0, wt_x6_0, wt_x7_0,
        wt_x8_0, wt_x9_0, wbase, wndtge_ang0, wndtge_spd0,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Turbine_Model parameters must be finite')
    elif GEN_base <= 0.0 or WT_base <= 0.0 or Tp <= 0.0 or Tpc <= 0.0 or H <= 0.0 or Hg <= 0.0:
        raise ValueError('Turbine_Model requires positive bases, Tp, Tpc, H, and Hg')
    elif pimin > pimax or pwmin > pwmax or pirat < 0.0 or pwrat < 0.0:
        raise ValueError('Turbine_Model requires consistent pitch/power limits and nonnegative rates')
    elif wndtge_spd0 == 0.0:
        raise ValueError('Turbine_Model requires nonzero wndtge_spd0')
    else:
        pass

    template_name: str = 'Turbine_Model' if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, template_name)

    gen_base_var: Var = ctrl.parameter('GEN_base', GEN_base)
    wt_base_var: Var = ctrl.parameter('WT_base', WT_base)
    kpp_var: Var = ctrl.parameter('Kpp', Kpp)
    kip_var: Var = ctrl.parameter('Kip', Kip)
    pirat_var: Var = ctrl.parameter('pirat', pirat)
    pimax_var: Var = ctrl.parameter('pimax', pimax)
    pimin_var: Var = ctrl.parameter('pimin', pimin)
    pwrat_var: Var = ctrl.parameter('pwrat', pwrat)
    pwmax_var: Var = ctrl.parameter('pwmax', pwmax)
    pwmin_var: Var = ctrl.parameter('pwmin', pwmin)
    kic_var: Var = ctrl.parameter('Kic', Kic)
    kpc_var: Var = ctrl.parameter('Kpc', Kpc)
    tp_var: Var = ctrl.parameter('Tp', Tp)
    tpc_var: Var = ctrl.parameter('Tpc', Tpc)
    kptrq_var: Var = ctrl.parameter('Kptrq', Kptrq)
    kitrq_var: Var = ctrl.parameter('Kitrq', Kitrq)
    wt_x0_0_var: Var = ctrl.parameter('wt_x0_0', wt_x0_0)
    ctrl.parameter('wt_x1_0', wt_x1_0)
    ctrl.parameter('wt_x2_0', wt_x2_0)
    wt_x3_0_var: Var = ctrl.parameter('wt_x3_0', wt_x3_0)
    ctrl.parameter('wt_x4_0', wt_x4_0)
    ctrl.parameter('wt_x5_0', wt_x5_0)

    # Open inputs: electrical power on GEN_base and wind speed.
    pelec_in: Var = ctrl.input('Pelec', Const(0.0))
    wind_speed_in: Var = ctrl.input('Wind_Speed', Const(0.0))

    # Predeclare pitch angle and power-order states so sub-blocks can reference them.
    wt_x0_state: Var = vf.add_var(name=f'wt_x0_{template_name}')
    wt_x1_state: Var = vf.add_var(name=f'wt_x1_{template_name}')
    wt_x2_state: Var = vf.add_var(name=f'wt_x2_{template_name}')
    wt_x3_state: Var = vf.add_var(name=f'wt_x3_{template_name}')
    wt_x4_state: Var = vf.add_var(name=f'wt_x4_{template_name}')
    wt_x5_state: Var = vf.add_var(name=f'wt_x5_{template_name}')

    # Instantiate Rotor_Model and Wind_Power_Model sub-blocks.
    rotor_block: Block = build_ge_type3_rotor_model_template(
        vf,
        name=f'{template_name}_rotor',
        H=H,
        Hg=Hg,
        wbase=wbase,
        Dtg=Dtg,
        Ktg=Ktg,
        wt_x6_0=wt_x6_0,
        wt_x7_0=wt_x7_0,
        wt_x8_0=wt_x8_0,
        wt_x9_0=wt_x9_0,
        wndtge_ang0=wndtge_ang0,
        wndtge_spd0=wndtge_spd0,
    ).block
    wind_block: Block = build_ge_type3_wind_power_model_template(
        vf,
        name=f'{template_name}_wind',
        KI=KI,
        wndtge_kp=wndtge_kp,
    ).block

    # Convert electrical power from generator base to wind-turbine base.
    pe_wt: Expr = (gen_base_var / wt_base_var) * pelec_in
    omega_gen_out: Var = rotor_block.out_vars[0]
    omega_turb_out: Var = rotor_block.out_vars[1]
    pm_out: Var = wind_block.out_vars[0]

    # Wire Rotor_Model and Wind_Power_Model in closed loop.
    rotor_pm_port: Var = rotor_block.in_vars[0]
    rotor_pe_port: Var = rotor_block.in_vars[1]
    substitute_component_input(rotor_block, rotor_pm_port, pm_out)
    substitute_component_input(rotor_block, rotor_pe_port, pe_wt)

    wind_speed_port: Var = wind_block.in_vars[0]
    wind_theta_port: Var = wind_block.in_vars[1]
    wind_omega_port: Var = wind_block.in_vars[2]
    substitute_component_input(wind_block, wind_speed_port, wind_speed_in)
    substitute_component_input(wind_block, wind_theta_port, wt_x0_state)
    substitute_component_input(wind_block, wind_omega_port, omega_turb_out)

    # Speed reference schedule: 1.2 pu above 0.75 pu power, quadratic curve below.
    ge_075: Expr = Const(1.0) - sym.heaviside(Const(0.75) - pe_wt)
    spd_ref_low: Expr = (Const(-0.67) * pe_wt + Const(1.42)) * pe_wt + Const(0.51)
    spd_ref: Expr = ge_075 * Const(1.2) + (Const(1.0) - ge_075) * spd_ref_low

    # 5 s lag on speed reference (integrator1 with k=1/5) and speed/power errors.
    ctrl.differential(wt_x5_state, (spd_ref - wt_x5_state) / Const(5.0), spd_ref)
    speed_err: Expr = omega_gen_out - wt_x5_state
    power_err: Expr = wt_x4_state - Const(1.0)

    # Pitch actuator demand and rate/position limits.
    pitch_cmd: Expr = kpp_var * speed_err + wt_x1_state + kpc_var * power_err + wt_x3_state
    pitch_rate: Expr = sym.hard_sat((pitch_cmd - wt_x0_state) / tp_var, -pirat_var, pirat_var)
    wt_x0_init: Expr = sym.hard_sat(wt_x0_0_var, pimin_var, pimax_var)
    ctrl.differential(wt_x0_state, pitch_rate, wt_x0_init, pimin_var, pimax_var)

    # Pitch anti-windup gate thlim1: freeze pitch/compensation integrators at pimin when closing.
    at_pimin: Expr = Const(1.0) - sym.heaviside(wt_x0_state - (pimin_var + Const(1e-12)))
    neg_pitch_rate: Expr = sym.heaviside(-pitch_rate)
    thlim1: Expr = Const(1.0) - at_pimin * neg_pitch_rate

    wt_x1_init: Expr = wt_x0_state - wt_x3_state - kpc_var * power_err
    ctrl.differential(wt_x1_state, kip_var * thlim1 * speed_err, wt_x1_init)
    ctrl.differential(wt_x3_state, kic_var * thlim1 * power_err, wt_x3_0_var)

    # Torque/power-order path with rate/magnitude limits and pwlim2 anti-windup gate.
    torque_cmd: Expr = kptrq_var * speed_err + wt_x2_state
    power_demand: Expr = omega_gen_out * torque_cmd
    power_rate: Expr = sym.hard_sat((power_demand - wt_x4_state) / tpc_var, -pwrat_var, pwrat_var)
    wt_x4_init: Expr = sym.hard_sat(pe_wt, pwmin_var, pwmax_var)
    ctrl.differential(wt_x4_state, power_rate, wt_x4_init, pwmin_var, pwmax_var)

    at_pwmax: Expr = Const(1.0) - sym.heaviside(pwmax_var - wt_x4_state)
    pos_power_rate: Expr = sym.heaviside(power_rate)
    pwlim2: Expr = Const(1.0) - at_pwmax * pos_power_rate

    ctrl.differential(wt_x2_state, kitrq_var * pwlim2 * speed_err, wt_x4_state / omega_gen_out)

    # Convert active-power command back from wind-turbine base to generator base.
    pord_expr: Expr = (wt_base_var / gen_base_var) * wt_x4_state
    pord_out: Var = ctrl.algebraic('Pord', pord_expr, pord_expr)

    # Unify sub-blocks while preserving Turbine_Model external inputs.
    ctrl.block.children.append(rotor_block)
    ctrl.block.children.append(wind_block)
    in_vars_saved: list[Var] = list(ctrl.block.in_vars)
    ctrl.block.unify_blocks()
    ctrl.block.in_vars = in_vars_saved

    return ctrl.finish((pord_out,), 'GE Type 3 wind turbine mechanical and pitch/torque control model')
