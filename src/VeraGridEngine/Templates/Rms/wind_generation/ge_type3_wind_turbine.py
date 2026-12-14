# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.GE_WT,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Complete GE Type 3 doubly-fed induction generator (DFIG) wind turbine template.

Deviations from ``Wind.GE.Type_3.GE_WT``:
- ``GE_WT.mo`` passes ``qgen = _Q0 / GEN_base`` to ``electrical_Control1.Qord``
  while ``Electrical_Control`` divides ``Qord`` by ``Qbase`` (default ``50e6``). To
  preserve power-flow equilibrium (``der(ex_x0) == 0``), ``Qord`` is initialized to
  ``qgen_pf * Qbase``.
- ``GE_WT.mo`` uses iterative ``while`` loops (``get_Vw``, ``get_theta``)
  to solve initial wind speed and pitch angle; here ``Wind_Speed`` is seeded at
  ``10.0`` m/s and ``wndtge_kp`` is solved symbolically from power-flow active power
  so ``Pm == Pe`` at equilibrium without procedural loops.
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_electrical_control import (
    build_ge_type3_electrical_control_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_generator import (
    build_ge_type3_generator_template,
)
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_multi_powers import (
    build_multi_powers_expressions,
)
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_turbine_model import (
    build_ge_type3_turbine_model_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _eval_cp_symbolic(lambda_expr: Expr, theta_expr: Expr) -> Expr:
    """Build the symbolic GE Type 3 ``Cp(Lambda, Theta)`` polynomial expression.

    :param lambda_expr: Tip-speed ratio expression.
    :param theta_expr: Pitch angle expression.
    :return: Symbolic aerodynamic power coefficient expression.
    """
    lambda_powers: tuple[Expr, Expr, Expr, Expr, Expr] = build_multi_powers_expressions(lambda_expr)
    theta_powers: tuple[Expr, Expr, Expr, Expr, Expr] = build_multi_powers_expressions(theta_expr)
    k_matrix: tuple[tuple[float, ...], ...] = (
        (-0.41909, 0.21808, -0.012406, -0.00013365, 0.000011524),
        (-0.067606, 0.060405, -0.013934, 0.0010683, -0.000023895),
        (0.015727, -0.010996, 0.0021495, -0.00014855, 0.0000027937),
        (-0.00086018, 0.00057051, -0.00010479, 0.0000059924, -0.000000089194),
        (0.000014788, -0.0000094839, 0.0000016167, -0.000000071535, 0.00000000049686),
    )
    cp_expr: Expr = Const(0.0)
    for row_idx, row in enumerate(k_matrix):
        row_sum: Expr = Const(0.0)
        for col_idx, coeff in enumerate(row):
            row_sum = row_sum + Const(coeff) * lambda_powers[col_idx]
        cp_expr = cp_expr + row_sum * theta_powers[row_idx]
    return cp_expr


def _find_event_var(block: Block, prefix: str) -> Var | None:
    """Locate an event parameter variable in ``block.event_dict`` by name prefix.

    :param block: Symbolic block owning ``event_dict``.
    :param prefix: Parameter name prefix.
    :return: Matching variable or ``None``.
    """
    for var in block.event_dict:
        if var.name.startswith(prefix):
            return var
        else:
            pass
    return None


def build_ge_type3_wind_turbine_template(
        vf: VarFactory,
        name: str | None = None,
        _V0: float = 1.03,
        _Ang0: float = 0.00735136412,
        _P0: float = 162000000.0,
        _Q0: float = -37049223.1185345,
        GEN_base: float = 180000000.0,
        WT_base: float = 162000000.0,
        SYS_base: float = 100000000.0,
        Qbase: float = 50000000.0,
        freq: float = 60.0,
        poles: int = 3,
        Tp: float = 0.3,
        Kpp: float = 150.0,
        Kip: float = 25.0,
        Kpc: float = 3.0,
        Kic: float = 30.0,
        pimax: float = 0.47123889803,
        pimin: float = 0.0,
        pirat: float = 10.0,
        pwmax: float = 1.12,
        pwmin: float = 0.1,
        pwrat: float = 0.45,
        Kptrq: float = 3.0,
        Kitrq: float = 0.6,
        Tpc: float = 0.05,
        KQi: float = 0.1,
        KVi: float = 0.4,
        xiqmax: float = 0.4,
        xiqmin: float = -0.5,
        Kpllp: float = 30.0,
        Xpp: float = 0.8,
        qmax: float = 0.312,
        qmin: float = -0.436,
        nmass: int = 2,
        Hg: float = 0.62,
        H: float = 4.33,
        Ktg: float = 1.11,
        Dtg: float = 1.5,
        Kl: float = 56.6,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.GE_WT`` composite wind turbine template.

    Integrates ``Generator``, ``Electrical_Control``, and ``Turbine_Model``
    with power-flow initialization from VeraGrid bus/generator references.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param _V0: Reference terminal voltage magnitude in pu.
    :param _Ang0: Reference terminal voltage angle in rad.
    :param _P0: Reference active power in W.
    :param _Q0: Reference reactive power in var.
    :param GEN_base: Generator apparent power base in VA.
    :param WT_base: Wind turbine power base in VA.
    :param SYS_base: System apparent power base in VA.
    :param Qbase: Reactive-power base for ``Qord`` scaling in var.
    :param freq: Nominal system frequency in hertz.
    :param poles: Number of generator pole pairs.
    :param Tp: Pitch actuator time constant in seconds.
    :param Kpp: Pitch proportional gain.
    :param Kip: Pitch integral gain.
    :param Kpc: Pitch compensation proportional gain.
    :param Kic: Pitch compensation integral gain.
    :param pimax: Maximum pitch angle in rad.
    :param pimin: Minimum pitch angle in rad.
    :param pirat: Symmetric pitch rate limit in rad/s.
    :param pwmax: Maximum active-power command in pu on WT base.
    :param pwmin: Minimum active-power command in pu on WT base.
    :param pwrat: Symmetric active-power command rate limit in pu/s.
    :param Kptrq: Torque controller proportional gain.
    :param Kitrq: Torque controller integral gain.
    :param Tpc: Power-order lag time constant in seconds.
    :param KQi: Reactive-power integrator gain.
    :param KVi: Voltage-error integrator gain.
    :param xiqmax: Upper excitation offset limit in pu.
    :param xiqmin: Lower excitation offset limit in pu.
    :param Kpllp: PLL proportional gain.
    :param Xpp: Subtransient reactance in pu on generator base.
    :param qmax: Maximum reactive power command in pu.
    :param qmin: Minimum reactive power command in pu.
    :param nmass: Shaft mass model selector (1 or 2).
    :param Hg: Generator inertia constant in seconds.
    :param H: Turbine inertia constant in seconds.
    :param Ktg: Two-mass shaft stiffness coefficient in pu.
    :param Dtg: Two-mass shaft damping coefficient in pu.
    :param Kl: Tip-speed ratio scaling constant.
    :return: Network-connected GE Type 3 wind turbine template.
    :raises ValueError: Invalid, nonfinite, or inconsistent parameters.
    """
    values: tuple[float, ...] = (
        _V0, _Ang0, _P0, _Q0, GEN_base, WT_base, SYS_base, Qbase, freq,
        Tp, Kpp, Kip, Kpc, Kic, pimax, pimin, pirat, pwmax, pwmin, pwrat,
        Kptrq, Kitrq, Tpc, KQi, KVi, xiqmax, xiqmin, Kpllp, Xpp, qmax, qmin,
        Hg, H, Ktg, Dtg, Kl,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('GE_WT parameters must be finite')
    elif poles <= 0 or nmass not in (1, 2):
        raise ValueError('GE_WT requires positive poles and nmass in {1, 2}')
    elif GEN_base <= 0.0 or WT_base <= 0.0 or SYS_base <= 0.0 or Qbase == 0.0:
        raise ValueError('GE_WT requires positive power bases and nonzero Qbase')
    elif freq <= 0.0 or Xpp <= 0.0 or Tp <= 0.0 or Tpc <= 0.0 or H <= 0.0 or Hg <= 0.0:
        raise ValueError('GE_WT requires positive freq, Xpp, Tp, Tpc, H, and Hg')
    else:
        pass

    template_name: str = 'GE_WT' if name is None else name
    wbase_val: float = 2.0 * math.pi * freq / float(poles)

    # Build the three component blocks: Generator, Electrical_Control, and Turbine_Model.
    gen_block: Block = build_ge_type3_generator_template(
        vf,
        name=f'{template_name}_gen',
        freq=freq,
        Kpllp=Kpllp,
        GEN_base=GEN_base,
        SYS_base=SYS_base,
        Lpp=Xpp,
    ).block
    elec_block: Block = build_ge_type3_electrical_control_template(
        vf,
        name=f'{template_name}_ec',
        qmax=qmax,
        qmin=qmin,
        KQi=KQi,
        Qbase=Qbase,
        KVi=KVi,
        xiqmax=xiqmax,
        xiqmin=xiqmin,
    ).block
    turb_block: Block = build_ge_type3_turbine_model_template(
        vf,
        name=f'{template_name}_turb',
        GEN_base=GEN_base,
        WT_base=WT_base,
        Kpp=Kpp,
        Kip=Kip,
        pirat=pirat,
        pimax=pimax,
        pimin=pimin,
        pwrat=pwrat,
        pwmax=pwmax,
        pwmin=pwmin,
        Kic=Kic,
        Kpc=Kpc,
        Tp=Tp,
        Tpc=Tpc,
        Kptrq=Kptrq,
        Kitrq=Kitrq,
        Dtg=Dtg,
        H=H,
        Hg=Hg,
        Ktg=Ktg,
        KI=Kl,
        wt_x0_0=pimin,
        wt_x3_0=0.0,
        wt_x6_0=0.0,
        wt_x7_0=0.0,
        wt_x8_0=0.0,
        wt_x9_0=0.0,
        wbase=wbase_val,
    ).block

    # Locate network power-flow variables owned by Generator.
    vm_var: Var = gen_block.external_mapping[VarPowerFlowReferenceType.Vm]
    va_var: Var = gen_block.external_mapping[VarPowerFlowReferenceType.Va]
    pg_var: Var = gen_block.external_mapping[VarPowerFlowReferenceType.P]
    qg_var: Var = gen_block.external_mapping[VarPowerFlowReferenceType.Q]

    # Declare external Wind_Speed input and constant reactive-power command Qord.
    wind_speed_in: Var = vf.add_var(name=f'Wind_Speed_{template_name}')
    qord_ref: Var = vf.add_var(name=f'Qord_{template_name}')

    # Extract shared parameter symbols from the unified sub-blocks for power-flow init.
    gen_base_var: Var | None = _find_event_var(gen_block, 'GEN_base_')
    sys_base_var: Var | None = _find_event_var(gen_block, 'SYS_base_')
    lpp_var: Var | None = _find_event_var(gen_block, 'Lpp_')
    wt_base_var: Var | None = _find_event_var(turb_block, 'WT_base_')
    ktg_var: Var | None = _find_event_var(turb_block, 'Ktg_')
    kl_var: Var | None = _find_event_var(turb_block, 'KI_')
    pimin_var: Var | None = _find_event_var(turb_block, 'pimin_')
    qbase_var: Var | None = _find_event_var(elec_block, 'Qbase_')

    if (
        gen_base_var is None or sys_base_var is None or lpp_var is None
        or wt_base_var is None or ktg_var is None or kl_var is None
        or pimin_var is None or qbase_var is None
    ):
        raise RuntimeError('Missing expected sub-block parameter symbol in GE_WT')
    else:
        pass

    # Compute power-flow-consistent initial equilibrium expressions.
    pmech_pf: Expr = pg_var * sys_base_var / wt_base_var
    qgen_pf: Expr = qg_var * sys_base_var / gen_base_var
    ge_075: Expr = Const(1.0) - sym.heaviside(Const(0.75) - pmech_pf)
    spd0_pf: Expr = ge_075 * Const(1.2) + (Const(1.0) - ge_075) * (
        (Const(-0.67) * pmech_pf + Const(1.42)) * pmech_pf + Const(0.51)
    )
    ang0_pf: Expr = -pmech_pf / (ktg_var * spd0_pf)

    lam_init: Expr = sym.max(kl_var * (spd0_pf / sym.max(wind_speed_in, Const(0.1))), Const(0.1))
    cp_init_expr: Expr = _eval_cp_symbolic(lam_init, pimin_var)
    kp_pf: Expr = pmech_pf / (cp_init_expr * (wind_speed_in * wind_speed_in * wind_speed_in))

    # Override sub-block initialization parameters with power-flow-derived values.
    for event_var in turb_block.event_dict:
        if event_var.name.startswith('wndtge_spd0_'):
            turb_block.event_dict[event_var] = spd0_pf
        elif event_var.name.startswith('wndtge_ang0_'):
            turb_block.event_dict[event_var] = ang0_pf
        elif event_var.name.startswith('wndtge_kp_'):
            turb_block.event_dict[event_var] = kp_pf
        else:
            pass

    for event_var in elec_block.event_dict:
        if event_var.name.startswith('ex_x0_0_'):
            elec_block.event_dict[event_var] = vm_var
        elif event_var.name.startswith('ex_x1_0_'):
            elec_block.event_dict[event_var] = vm_var + lpp_var * qgen_pf / vm_var
        else:
            pass

    # Wire Generator <-> Electrical_Control <-> Turbine_Model closed-loop signals.
    efd_port: Var = gen_block.in_vars[2]
    ipcmd_port: Var = gen_block.in_vars[3]
    substitute_component_input(gen_block, efd_port, elec_block.out_vars[1])
    substitute_component_input(gen_block, ipcmd_port, elec_block.out_vars[0])

    qgen_port: Var = elec_block.in_vars[0]
    qord_port: Var = elec_block.in_vars[1]
    pord_ec_port: Var = elec_block.in_vars[2]
    vterm_port: Var = elec_block.in_vars[3]
    substitute_component_input(elec_block, qgen_port, gen_block.out_vars[2])
    substitute_component_input(elec_block, qord_port, qord_ref)
    substitute_component_input(elec_block, pord_ec_port, turb_block.out_vars[0])
    substitute_component_input(elec_block, vterm_port, gen_block.out_vars[0])

    pelec_port: Var = turb_block.in_vars[0]
    wind_port: Var = turb_block.in_vars[1]
    substitute_component_input(turb_block, pelec_port, gen_block.out_vars[1])
    substitute_component_input(turb_block, wind_port, wind_speed_in)

    # Assemble and unify the composite GE_WT block.
    root: Block = Block(name=template_name)
    root.children = list((gen_block, elec_block, turb_block))
    root.unify_blocks()
    root.event_dict[qord_ref] = qgen_pf * qbase_var
    root.init_eqs[wind_speed_in] = Const(10.0)
    root.in_vars = list((vm_var, va_var, wind_speed_in))
    root.out_vars = list((pg_var, qg_var, gen_block.out_vars[0], turb_block.out_vars[0]))

    template: RmsModelTemplate = RmsModelTemplate(name=template_name)
    template.tpe = DeviceType.GeneratorDevice
    template.block = root
    return template
