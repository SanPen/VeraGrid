# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Generator.Generator,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""GE Type 3 wind turbine generator and PLL current-injection model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_ge_type3_generator_template(
        vf: VarFactory,
        name: str | None = None,
        freq: float = 50.0,
        Kpllp: float = 1.0,
        ge_x0_0: float = 1.0,
        ge_x1_0: float = 1.0,
        ge_x2_0: float = 1.0,
        GEN_base: float = 1.0,
        SYS_base: float = 1.0,
        Lpp: float = 1.0,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Generator.Generator`` template.

    Represents the Type 3 doubly-fed induction generator equivalent behind
    subtransient reactance ``Lpp`` with a proportional phase-locked loop (PLL)
    tracking terminal voltage angle and first-order converter lags on ``Efd``
    and ``Ipcmd``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param freq: Nominal system frequency in hertz.
    :param Kpllp: PLL proportional gain.
    :param ge_x0_0: Initial internal voltage state parameter.
    :param ge_x1_0: Initial active current state parameter.
    :param ge_x2_0: Initial PLL angle state parameter.
    :param GEN_base: Generator apparent power base in VA.
    :param SYS_base: System apparent power base in VA.
    :param Lpp: Subtransient reactance in pu on generator base.
    :return: Network-connected generator template.
    :raises ValueError: Nonfinite parameters or nonpositive frequency, bases, or reactance.
    """
    values: tuple[float, ...] = (freq, Kpllp, ge_x0_0, ge_x1_0, ge_x2_0, GEN_base, SYS_base, Lpp)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Generator parameters must be finite')
    elif freq <= 0.0 or GEN_base <= 0.0 or SYS_base <= 0.0 or Lpp <= 0.0:
        raise ValueError('Generator requires positive freq, GEN_base, SYS_base, and Lpp')
    else:
        pass

    template_name: str = 'GE_Type3_Generator' if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, template_name)

    freq_var: Var = ctrl.parameter('freq', freq)
    kpllp_var: Var = ctrl.parameter('Kpllp', Kpllp)
    ctrl.parameter('ge_x0_0', ge_x0_0)
    ctrl.parameter('ge_x1_0', ge_x1_0)
    ctrl.parameter('ge_x2_0', ge_x2_0)
    gen_base_var: Var = ctrl.parameter('GEN_base', GEN_base)
    sys_base_var: Var = ctrl.parameter('SYS_base', SYS_base)
    lpp_var: Var = ctrl.parameter('Lpp', Lpp)

    omega_0: Expr = Const(2.0 * math.pi) * freq_var

    # Network terminal phasor ports and power-flow interface variables.
    vm_var: Var = vf.add_var(name=f'Vm_{template_name}', reference=VarPowerFlowReferenceType.Vm)
    va_var: Var = vf.add_var(name=f'Va_{template_name}', reference=VarPowerFlowReferenceType.Va)
    pg_var: Var = vf.add_var(name=f'Pg_{template_name}', reference=VarPowerFlowReferenceType.P)
    qg_var: Var = vf.add_var(name=f'Qg_{template_name}', reference=VarPowerFlowReferenceType.Q)
    ctrl.block.in_vars.append(vm_var)
    ctrl.block.in_vars.append(va_var)

    # Control inputs from Electrical_Control.
    efd_in: Var = vf.add_var(name=f'Efd_{template_name}')
    ipcmd_in: Var = vf.add_var(name=f'Ipcmd_{template_name}')
    ctrl.block.in_vars.append(efd_in)
    ctrl.block.in_vars.append(ipcmd_in)

    # States: ge_x0 (internal voltage), ge_x1 (active current), ge_x2 (PLL angle).
    ge_x0_state: Var = vf.add_var(name=f'ge_x0_{template_name}')
    ge_x1_state: Var = vf.add_var(name=f'ge_x1_{template_name}')
    ge_x2_state: Var = vf.add_var(name=f'ge_x2_{template_name}')

    vt_re: Expr = vm_var * sym.cos(va_var)
    vt_im: Expr = vm_var * sym.sin(va_var)

    # Power-flow initialization: solve initial states and control inputs from (Vm, Va, Pg, Qg).
    pgen_init: Expr = pg_var * sys_base_var / gen_base_var
    qgen_init: Expr = qg_var * sys_base_var / gen_base_var
    ge_x1_init: Expr = pgen_init / vm_var
    ge_x0_init: Expr = vm_var + lpp_var * qgen_init / vm_var

    # PLL tracks terminal voltage angle via sin(Va - ge_x2) * Vm, rate-limited to +/-0.1 pu.
    pll_error: Expr = vt_im * sym.cos(ge_x2_state) - vt_re * sym.sin(ge_x2_state)
    pll_rate: Expr = sym.hard_sat((kpllp_var / omega_0) * pll_error, Const(-0.1), Const(0.1))

    ctrl.differential(ge_x0_state, (efd_in - ge_x0_state) / Const(0.01), ge_x0_init)
    ctrl.differential(ge_x1_state, (ipcmd_in - ge_x1_state) / Const(0.01), ge_x1_init)
    ctrl.differential(ge_x2_state, omega_0 * pll_rate, va_var)

    # Stator current injection in network (re, im) frame on generator base.
    ir_gen: Expr = (
        ge_x1_state * sym.cos(ge_x2_state)
        + (ge_x0_state / lpp_var) * sym.sin(ge_x2_state)
        - vt_im / lpp_var
    )
    ii_gen: Expr = (
        -(ge_x0_state / lpp_var) * sym.cos(ge_x2_state)
        + ge_x1_state * sym.sin(ge_x2_state)
        + vt_re / lpp_var
    )

    vt_out: Var = ctrl.algebraic('Vt', sym.sqrt(vt_re * vt_re + vt_im * vt_im), vm_var)
    anglet_out: Var = ctrl.algebraic('Anglet', sym.atan(vt_im / vt_re), va_var)
    pgen_out: Var = ctrl.algebraic(
        'Pgen',
        vt_re * ir_gen + vt_im * ii_gen,
        pg_var * sys_base_var / gen_base_var,
    )
    qgen_out: Var = ctrl.algebraic(
        'Qgen',
        vt_im * ir_gen - vt_re * ii_gen,
        qg_var * sys_base_var / gen_base_var,
    )

    # System-base power balance equations for network attachment.
    ctrl.block.algebraic_vars.append(pg_var)
    ctrl.block.algebraic_eqs.append(pg_var - pgen_out * gen_base_var / sys_base_var)
    ctrl.block.algebraic_vars.append(qg_var)
    ctrl.block.algebraic_eqs.append(qg_var - qgen_out * gen_base_var / sys_base_var)

    ctrl.block.init_eqs[efd_in] = ge_x0_init
    ctrl.block.init_eqs[ipcmd_in] = ge_x1_init

    template: RmsModelTemplate = ctrl.finish(
        (vt_out, pgen_out, qgen_out, anglet_out),
        'GE Type 3 wind generator with PLL and subtransient reactance',
    )
    template.tpe = DeviceType.GeneratorDevice
    block: Block = template.block
    block.external_mapping[VarPowerFlowReferenceType.Vm] = vm_var
    block.external_mapping[VarPowerFlowReferenceType.Va] = va_var
    block.external_mapping[VarPowerFlowReferenceType.P] = pg_var
    block.external_mapping[VarPowerFlowReferenceType.Q] = qg_var
    return template
