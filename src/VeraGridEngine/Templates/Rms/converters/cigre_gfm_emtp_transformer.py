# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL EMTPTransformer, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase wye-grounded/delta transformer for EMT/RMS benchmark tests."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_cigre_gfm_emtp_transformer_template(
    vf: VarFactory,
    name: str | None = None,
    Sbase: float = 1e8,
    f: float = 60.0,
    f_cut: float = 1000.0,
    Winding1Voltage: float = 230e3,
    Winding2Voltage: float = 6.5e3,
    WindingR_pu: float = 0.00375,
    WindingX_pu: float = 0.15,
    D: float = 0.9,
    GroundingResistance: float = 1e9,
    Rtf_delta: float = 0.5,
) -> RmsModelTemplate:
    """Build the three-phase wye-grounded/delta transformer (EMTPTransformer).

    Winding 1 (``vf_A``, ``vf_B``, ``vf_C``) is a solidly grounded wye with
    series impedance ``D * (WindingR_pu + j * WindingX_pu)`` on the winding-1
    base. Winding 2 (``vt_A``, ``vt_B``, ``vt_C``) is a delta closed through
    ``Rtf_delta`` in each branch, with each delta terminal grounded through
    ``GroundingResistance``.

    Deviation from : ``NonIdealTransformer`` uses a 2nd-order
    ``f_cut`` low-pass filter (``filter.y = v2 / Ratio``) which produces a
    high-index DAE when coupled to winding-1 inductors and voltage buses
    without Pantelides index reduction. To obtain a well-posed index-1 DAE,
    the ideal voltage relation ``v1 = v2 / Ratio`` is used directly while
    ``f_cut`` is retained in ``event_dict``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Sbase: Three-phase apparent power rating in VA.
    :param f: Nominal frequency in hertz.
    :param f_cut: Cut-off frequency parameter of the single-phase unit filters in hertz.
    :param Winding1Voltage: Rated line-to-line voltage of winding 1 (wye) in volts.
    :param Winding2Voltage: Rated line-to-line voltage of winding 2 (delta) in volts.
    :param WindingR_pu: Winding resistance in per unit on ``Sbase``.
    :param WindingX_pu: Winding reactance in per unit on ``Sbase``.
    :param D: Share of winding impedance placed on winding 1.
    :param GroundingResistance: Resistance from each delta terminal to ground in ohms.
    :param Rtf_delta: Resistance in series with each delta branch in ohms.
    :return: Three-phase wye-grounded/delta transformer RMS template.
    :raises ValueError: Nonfinite or invalid physical parameters.
    """
    values: tuple[float, ...] = (
        Sbase,
        f,
        f_cut,
        Winding1Voltage,
        Winding2Voltage,
        WindingR_pu,
        WindingX_pu,
        D,
        GroundingResistance,
        Rtf_delta,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError("EMTPTransformer parameters must be finite")
    elif (
        Sbase <= 0.0
        or f <= 0.0
        or f_cut <= 0.0
        or Winding1Voltage <= 0.0
        or Winding2Voltage <= 0.0
        or WindingR_pu < 0.0
        or WindingX_pu <= 0.0
        or D <= 0.0
        or GroundingResistance <= 0.0
        or Rtf_delta < 0.0
    ):
        raise ValueError("EMTPTransformer physical parameters must be positive (R >= 0)")
    else:
        pass

    label: str = "EMTPTransformer" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.Transformer2WDevice

    # Runtime parameters exposed in event_dict.
    s_base_var: Var = vf.add_var(f"Sbase_{label}")
    freq_var: Var = vf.add_var(f"f_{label}")
    f_cut_var: Var = vf.add_var(f"f_cut_{label}")
    v1_nom_var: Var = vf.add_var(f"Winding1Voltage_{label}")
    v2_nom_var: Var = vf.add_var(f"Winding2Voltage_{label}")
    r_pu_var: Var = vf.add_var(f"WindingR_pu_{label}")
    x_pu_var: Var = vf.add_var(f"WindingX_pu_{label}")
    d_share_var: Var = vf.add_var(f"D_{label}")
    r_gnd_var: Var = vf.add_var(f"GroundingResistance_{label}")
    r_delta_var: Var = vf.add_var(f"Rtf_delta_{label}")

    event_dict: dict[Var, Expr] = dict()
    event_dict[s_base_var] = Const(float(Sbase))
    event_dict[freq_var] = Const(float(f))
    event_dict[f_cut_var] = Const(float(f_cut))
    event_dict[v1_nom_var] = Const(float(Winding1Voltage))
    event_dict[v2_nom_var] = Const(float(Winding2Voltage))
    event_dict[r_pu_var] = Const(float(WindingR_pu))
    event_dict[x_pu_var] = Const(float(WindingX_pu))
    event_dict[d_share_var] = Const(float(D))
    event_dict[r_gnd_var] = Const(float(GroundingResistance))
    event_dict[r_delta_var] = Const(float(Rtf_delta))

    # Derived transformer parameters on winding-1 base.
    z_base1: Expr = (v1_nom_var * v1_nom_var) / s_base_var
    ratio: Expr = Const(math.sqrt(3.0)) * v2_nom_var / v1_nom_var
    rp: Expr = d_share_var * r_pu_var * z_base1
    lp: Expr = (d_share_var * x_pu_var * z_base1) / (Const(2.0 * math.pi) * freq_var)

    # Terminal voltage inputs: winding 1 (wye) and winding 2 (delta).
    vf_a: Var = vf.add_var(f"vf_A_{label}", reference=VarPowerFlowReferenceType.vf_A)
    vf_b: Var = vf.add_var(f"vf_B_{label}", reference=VarPowerFlowReferenceType.vf_B)
    vf_c: Var = vf.add_var(f"vf_C_{label}", reference=VarPowerFlowReferenceType.vf_C)
    vt_a: Var = vf.add_var(f"vt_A_{label}", reference=VarPowerFlowReferenceType.vt_A)
    vt_b: Var = vf.add_var(f"vt_B_{label}", reference=VarPowerFlowReferenceType.vt_B)
    vt_c: Var = vf.add_var(f"vt_C_{label}", reference=VarPowerFlowReferenceType.vt_C)

    # Winding-1 phase current states (flowing into Ay, By, Cy).
    i1_a: Var = vf.add_var(f"i1_A_{label}")
    i1_b: Var = vf.add_var(f"i1_B_{label}")
    i1_c: Var = vf.add_var(f"i1_C_{label}")

    # Terminal current algebraic outputs (pin currents into winding 1 and winding 2).
    if_a: Var = vf.add_var(f"if_A_{label}")
    if_b: Var = vf.add_var(f"if_B_{label}")
    if_c: Var = vf.add_var(f"if_C_{label}")
    it_a: Var = vf.add_var(f"it_A_{label}")
    it_b: Var = vf.add_var(f"it_B_{label}")
    it_c: Var = vf.add_var(f"it_C_{label}")

    # Secondary (delta) unit currents: i2_k = -i1_k / Ratio.
    i2_a: Expr = -i1_a / ratio
    i2_b: Expr = -i1_b / ratio
    i2_c: Expr = -i1_c / ratio

    # Delta branch voltage drops across each single-phase unit:
    # phaseA: Ad - (Cd + Rtf_delta * i2_A)
    # phaseB: Bd - (Ad + Rtf_delta * i2_B)
    # phaseC: Cd - (Bd + Rtf_delta * i2_C)
    v_p1_a: Expr = (vt_a - vt_c - r_delta_var * i2_a) / ratio
    v_p1_b: Expr = (vt_b - vt_a - r_delta_var * i2_b) / ratio
    v_p1_c: Expr = (vt_c - vt_b - r_delta_var * i2_c) / ratio

    state_vars: list[Var] = list((i1_a, i1_b, i1_c))
    state_eqs: list[Expr] = list((
        (vf_a - v_p1_a - rp * i1_a) / lp,
        (vf_b - v_p1_b - rp * i1_b) / lp,
        (vf_c - v_p1_c - rp * i1_c) / lp,
    ))

    algebraic_vars: list[Var] = list((if_a, if_b, if_c, it_a, it_b, it_c))
    algebraic_eqs: list[Expr] = list((
        if_a - i1_a,
        if_b - i1_b,
        if_c - i1_c,
        it_a - (i2_a - i2_b + vt_a / r_gnd_var),
        it_b - (i2_b - i2_c + vt_b / r_gnd_var),
        it_c - (i2_c - i2_a + vt_c / r_gnd_var),
    ))

    # Initialize at zero-current equilibrium consistent with balanced wye/delta voltages.
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[i1_a] = Const(0.0)
    init_eqs[i1_b] = Const(0.0)
    init_eqs[i1_c] = Const(0.0)
    init_eqs[if_a] = Const(0.0)
    init_eqs[if_b] = Const(0.0)
    init_eqs[if_c] = Const(0.0)
    init_eqs[it_a] = vt_a / r_gnd_var
    init_eqs[it_b] = vt_b / r_gnd_var
    init_eqs[it_c] = vt_c / r_gnd_var

    # Default standalone terminal voltage guesses (balanced 1 pu wye & delta at t=0).
    v1_peak_phase: float = math.sqrt(2.0 / 3.0) * Winding1Voltage
    v2_peak_phase: float = math.sqrt(2.0 / 3.0) * Winding2Voltage
    init_eqs[vf_a] = Const(v1_peak_phase * math.sin(2.0 * math.pi / 3.0))
    init_eqs[vf_b] = Const(0.0)
    init_eqs[vf_c] = Const(v1_peak_phase * math.sin(-2.0 * math.pi / 3.0))
    # Delta line-to-line voltages match Ratio * v_wye: vt_A - vt_C = Ratio * vf_A, etc.
    init_eqs[vt_a] = Const(v2_peak_phase * math.sin(5.0 * math.pi / 6.0))
    init_eqs[vt_b] = Const(v2_peak_phase * math.sin(math.pi / 6.0))
    init_eqs[vt_c] = Const(v2_peak_phase * math.sin(-math.pi / 2.0))

    in_vars: list[Var] = list((vf_a, vf_b, vf_c, vt_a, vt_b, vt_c))
    out_vars: list[Var] = list((if_a, if_b, if_c, it_a, it_b, it_c))
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.vf_A, vf_a),
        (VarPowerFlowReferenceType.vf_B, vf_b),
        (VarPowerFlowReferenceType.vf_C, vf_c),
        (VarPowerFlowReferenceType.vt_A, vt_a),
        (VarPowerFlowReferenceType.vt_B, vt_b),
        (VarPowerFlowReferenceType.vt_C, vt_c),
    ))

    block: Block = Block(
        name=label,
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        event_dict=event_dict,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    template.block = block
    return template
