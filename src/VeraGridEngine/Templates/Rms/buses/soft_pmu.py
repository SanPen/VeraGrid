# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL SoftPMU, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""SoftPMU phasor measurement unit RMS template.

Deviation from :
``NonElectrical.Nonlinear.FrequencyCalc`` declares ``Ts`` as a
smoothing filter time constant while instantiating ideal
``Modelica.Blocks.Continuous.Der`` blocks. Because causal DAE blocks cannot
differentiate algebraic bus-voltage inputs directly, this template implements
causal first-order filtered derivatives ``s / (1 + s * Ts)`` using ``Ts``.
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_soft_pmu_template(
    vf: VarFactory,
    name: str | None = None,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    ts: float = 0.01,
    fn: float = 50.0,
) -> RmsModelTemplate:
    """Build the SoftPMU phasor measurement unit template.

    The model connects two rectangular-phasor terminals ``p`` (from) and
    ``n`` (to) with zero impedance (``connect(p, n)``), exposes the voltage
    and current phasor components ``(Vr, Vi, Ir, Ii)``, and estimates the
    local electrical frequency ``freq`` from the filtered time derivatives of
    ``Vr`` and ``Vi``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param v_0: Initial voltage magnitude in per unit.
    :param angle_0: Initial voltage angle in radians.
    :param ts: Derivative smoothing filter time constant in seconds.
    :param fn: Nominal system base frequency in hertz.
    :return: Two-terminal SoftPMU RMS model template.
    :raises ValueError: Nonfinite parameter or nonpositive ``v_0``, ``ts``, or ``fn``.
    """
    values: tuple[float, ...] = (v_0, angle_0, ts, fn)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('SoftPMU parameters must be finite')
    elif v_0 <= 0.0 or ts <= 0.0 or fn <= 0.0:
        raise ValueError('SoftPMU v_0, ts, and fn must be strictly positive')
    else:
        pass

    instance_name: str = 'SoftPMU' if name is None else name

    # Declare rectangular-phasor terminal voltages as open host inputs.
    vrf: Var = vf.add_var('Vrf_' + instance_name, VarPowerFlowReferenceType.Vrf)
    vif: Var = vf.add_var('Vif_' + instance_name, VarPowerFlowReferenceType.Vif)
    vrt: Var = vf.add_var('Vrt_' + instance_name, VarPowerFlowReferenceType.Vrt)
    vit: Var = vf.add_var('Vit_' + instance_name, VarPowerFlowReferenceType.Vit)
    inputs: list[Var] = list((vrf, vif, vrt, vit))

    # Declare runtime parameters matching SoftPMU.
    v0_param: Var = vf.add_var('v_0_' + instance_name)
    angle0_param: Var = vf.add_var('angle_0_' + instance_name)
    ts_param: Var = vf.add_var('Ts_' + instance_name)
    fn_param: Var = vf.add_var('fn_' + instance_name)

    event_dict: dict[Var, Expr | Const] = dict()
    event_dict[v0_param] = vf.add_const(v_0)
    event_dict[angle0_param] = vf.add_const(angle_0)
    event_dict[ts_param] = vf.add_const(ts)
    event_dict[fn_param] = vf.add_const(fn)

    # Declare terminal current injections (p.ir, p.ii, n.ir, n.ii).
    irf: Var = vf.add_var('Irf_' + instance_name)
    iif: Var = vf.add_var('Iif_' + instance_name)
    irt: Var = vf.add_var('Irt_' + instance_name)
    iit: Var = vf.add_var('Iit_' + instance_name)

    # Declare causal low-pass states for filtered phasor differentiation s / (1 + s * Ts).
    vr_filter_state: Var = vf.add_var('vr_filter_' + instance_name)
    vi_filter_state: Var = vf.add_var('vi_filter_' + instance_name)
    d_vr_filter: Var = vf.add_diff_var('d_vr_filter_' + instance_name, base_var=vr_filter_state)
    d_vi_filter: Var = vf.add_diff_var('d_vi_filter_' + instance_name, base_var=vi_filter_state)

    d_vr_expr: Expr = (vrf - vr_filter_state) / ts_param
    d_vi_expr: Expr = (vif - vi_filter_state) / ts_param

    state_vars: list[Var] = list((vr_filter_state, vi_filter_state))
    diff_vars: list[Var] = list((d_vr_filter, d_vi_filter))
    state_eqs: list[Expr] = list((d_vr_expr, d_vi_expr))

    # Declare algebraic signals for filtered derivatives, angular deviation, and outputs.
    dvr_filt: Var = vf.add_var('dVr_' + instance_name)
    dvi_filt: Var = vf.add_var('dVi_' + instance_name)
    omega_dev: Var = vf.add_var('omega_dev_' + instance_name)

    vr_out: Var = vf.add_var('Vr_' + instance_name)
    vi_out: Var = vf.add_var('Vi_' + instance_name)
    ir_out: Var = vf.add_var('Ir_' + instance_name)
    ii_out: Var = vf.add_var('Ii_' + instance_name)
    freq_out: Var = vf.add_var('freq_' + instance_name)

    denom_expr: Expr = vrf * vrf + vif * vif
    omega_dev_expr: Expr = (vrf * dvi_filt - vif * dvr_filt) / denom_expr
    freq_expr: Expr = omega_dev / Const(2.0 * math.pi) + fn_param

    algebraic_vars: list[Var] = list((
        irf,
        iif,
        irt,
        iit,
        dvr_filt,
        dvi_filt,
        omega_dev,
        vr_out,
        vi_out,
        ir_out,
        ii_out,
        freq_out,
    ))
    algebraic_eqs: list[Expr] = list((
        vrf - vrt,
        vif - vit,
        irf + irt,
        iif + iit,
        dvr_filt - d_vr_expr,
        dvi_filt - d_vi_expr,
        omega_dev - omega_dev_expr,
        vr_out - vrf,
        vi_out - vif,
        ir_out - irf,
        ii_out - iif,
        freq_out - freq_expr,
    ))

    # Initialize phasor filter states from the operating-point voltage so derivatives start at zero.
    vr_seed: Expr = v0_param * sym.cos(angle0_param)
    vi_seed: Expr = v0_param * sym.sin(angle0_param)

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vrf] = vr_seed
    init_eqs[vif] = vi_seed
    init_eqs[vrt] = vr_seed
    init_eqs[vit] = vi_seed
    init_eqs[irf] = Const(0.0)
    init_eqs[iif] = Const(0.0)
    init_eqs[irt] = -irf
    init_eqs[iit] = -iif
    init_eqs[vr_filter_state] = vrf
    init_eqs[vi_filter_state] = vif
    init_eqs[dvr_filt] = Const(0.0)
    init_eqs[dvi_filt] = Const(0.0)
    init_eqs[omega_dev] = Const(0.0)
    init_eqs[vr_out] = vrf
    init_eqs[vi_out] = vif
    init_eqs[ir_out] = irf
    init_eqs[ii_out] = iif
    init_eqs[freq_out] = fn_param

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vrf] = vrf
    external_mapping[VarPowerFlowReferenceType.Vif] = vif
    external_mapping[VarPowerFlowReferenceType.Vrt] = vrt
    external_mapping[VarPowerFlowReferenceType.Vit] = vit
    external_mapping[VarPowerFlowReferenceType.Irf] = irf
    external_mapping[VarPowerFlowReferenceType.Iif] = iif
    external_mapping[VarPowerFlowReferenceType.Irt] = irt
    external_mapping[VarPowerFlowReferenceType.Iit] = iit

    block: Block = Block(
        name=instance_name,
        state_vars=state_vars,
        diff_vars=diff_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=inputs,
        out_vars=list((vr_out, vi_out, ir_out, ii_out, freq_out)),
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    block.event_dict = event_dict

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LineDevice
    template.block = block
    template.comment = 'OpenIPSL SoftPMU phasor measurement unit'
    return template
