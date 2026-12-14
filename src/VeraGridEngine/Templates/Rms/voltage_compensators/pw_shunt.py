# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Banks.PwShunt, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PwShunt thyristor-controlled shunt reactor/capacitor RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_shunt_template(
    vf: VarFactory,
    name: str | None = None,
    fn: float = 50.0,
) -> RmsModelTemplate:
    """Build the ``PwShunt`` RMS template.

    Reproduces ``Electrical.Banks.PwShunt``: given the bus voltage
    phasor ``V = Vr + j*Vi`` and the reactive power input ``Q`` produced by the
    shunt (in per unit, positive for capacitive and negative for inductive), the
    equivalent capacitance ``c`` (for ``Q >= 0``) or inductance ``l`` (for
    ``Q < 0``) is computed together with the polar voltage and current
    quantities ``v``, ``anglev``, ``i``, and ``anglei``. In VeraGrid's
    bus-injection convention, the exported nodal currents are
    ``Ir = (Q / |V|^2) * Vi`` and ``Ii = -(Q / |V|^2) * Vr`` so the shunt
    injects reactive power ``Q`` into the bus.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``PwShunt``.
    :param fn: Rated system frequency in Hz (must be positive and finite).
    :return: Configured controllable-shunt RMS model template.
    :raises ValueError: Nonfinite or nonpositive frequency rating ``fn``.
    """
    if not math.isfinite(fn) or fn <= 0.0:
        raise ValueError("PwShunt frequency rating fn must be finite and positive")
    else:
        pass

    instance_name: str = "PwShunt" if name is None else name

    # Bus voltage phasor inputs and reactive power setpoint input (pu produced).
    vr: Var = vf.add_var(name=f"Vr_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var(name=f"Vi_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    q_in: Var = vf.add_var(name=f"Q_{instance_name}")

    # Injected shunt currents and internal electrical quantities.
    ir: Var = vf.add_var(name=f"Ir_{instance_name}")
    ii: Var = vf.add_var(name=f"Ii_{instance_name}")
    c_var: Var = vf.add_var(name=f"c_{instance_name}")
    l_var: Var = vf.add_var(name=f"l_{instance_name}")
    v_mag: Var = vf.add_var(name=f"v_{instance_name}")
    anglev: Var = vf.add_var(name=f"anglev_{instance_name}")
    i_mag: Var = vf.add_var(name=f"i_{instance_name}")
    anglei: Var = vf.add_var(name=f"anglei_{instance_name}")

    # Rated frequency parameter exposed as a runtime event constant.
    fn_var: Var = vf.add_var(name=f"fn_{instance_name}")
    event_dict: dict[Var, Expr | Const] = dict()
    event_dict[fn_var] = vf.add_const(value=float(fn), name=f"fn_{instance_name}")

    # Bus voltage magnitude, squared magnitude, and phase angle.
    v_sq: Expr = vr ** 2 + vi ** 2
    v_expr: Expr = sym.sqrt(v_sq)
    anglev_expr: Expr = sym.atan2(vi, vr)

    # Bus-injected currents corresponding to reactive power Q produced by the shunt.
    ir_expr: Expr = (q_in / v_sq) * vi
    ii_expr: Expr = -(q_in / v_sq) * vr
    i_expr: Expr = sym.sqrt(ir ** 2 + ii ** 2)

    # Branch selection: capacitive (c > 0, l = 0) for Q >= 0, inductive (c = 0, l > 0) for Q < 0.
    omega: Expr = Const(2.0 * math.pi) * fn_var
    is_cap_strict: Expr = sym.heaviside(q_in)
    is_ind_strict: Expr = sym.heaviside(-q_in)
    is_nonneg_q: Expr = Const(1.0) - is_ind_strict

    c_expr: Expr = is_cap_strict * q_in / (v_sq * omega)
    l_expr: Expr = is_ind_strict * sym.safe_divide(v_sq, omega * (-q_in), Const(1.0))
    anglei_expr: Expr = anglev + (Const(2.0) * is_nonneg_q - Const(1.0)) * Const(0.5 * math.pi)

    # Initialize at nominal 1.0 pu voltage and zero reactive power injection.
    init_eqs: dict[Var, Expr | Const] = dict()
    init_eqs[vr] = Const(1.0)
    init_eqs[vi] = Const(0.0)
    init_eqs[q_in] = Const(0.0)
    init_eqs[ir] = ir_expr
    init_eqs[ii] = ii_expr
    init_eqs[v_mag] = v_expr
    init_eqs[anglev] = anglev_expr
    init_eqs[i_mag] = i_expr
    init_eqs[c_var] = c_expr
    init_eqs[l_var] = l_expr
    init_eqs[anglei] = anglei_expr

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr
    external_mapping[VarPowerFlowReferenceType.Vi] = vi
    external_mapping[VarPowerFlowReferenceType.Ir] = ir
    external_mapping[VarPowerFlowReferenceType.Ii] = ii

    algebraic_vars: list[Var] = list((ir, ii, v_mag, anglev, i_mag, c_var, l_var, anglei))
    algebraic_eqs: list[Expr] = list((
        ir - ir_expr,
        ii - ii_expr,
        v_mag - v_expr,
        anglev - anglev_expr,
        i_mag - i_expr,
        c_var - c_expr,
        l_var - l_expr,
        anglei - anglei_expr,
    ))

    block: Block = Block(
        name=instance_name,
        in_vars=list((vr, vi, q_in)),
        out_vars=list((ir, ii)),
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.ShuntDevice
    template.block = block
    template.comment = "OpenIPSL PwShunt controllable reactive shunt RMS realization"
    return template
