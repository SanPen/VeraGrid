# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Load, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSS/E voltage-dependent ZIP load model."""
from __future__ import annotations

from enum import Enum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class PsseLoadCharacteristic(Enum):
    """Voltage-dependency characteristic selector for PSS/E loads."""

    CHARACTERISTIC_1 = 1
    CHARACTERISTIC_2 = 2


def parse_load_characteristic(characteristic: PsseLoadCharacteristic | int) -> PsseLoadCharacteristic:
    """Normalize an integer or enum characteristic selector.

    :param characteristic: Characteristic enum or integer code (1 or 2).
    :return: Validated characteristic enum member.
    :raises ValueError: Unsupported characteristic code.
    """
    if isinstance(characteristic, PsseLoadCharacteristic):
        return characteristic
    elif characteristic == 1:
        return PsseLoadCharacteristic.CHARACTERISTIC_1
    elif characteristic == 2:
        return PsseLoadCharacteristic.CHARACTERISTIC_2
    else:
        raise ValueError("PSS/E load characteristic must be 1 or 2")


def validate_base_load_params(
    S_b: float,
    P_0: float,
    Q_0: float,
    v_0: float,
    angle_0: float,
    S_p: complex | None,
    S_i: complex,
    S_y: complex,
    a: complex,
    b: complex,
    PQBRAK: float,
) -> complex:
    """Validate base PSS/E load parameters and resolve nominal constant-power load.

    :param S_b: System base power in VA.
    :param P_0: Initial active power in W when ``S_p`` is omitted.
    :param Q_0: Initial reactive power in var when ``S_p`` is omitted.
    :param v_0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in rad.
    :param S_p: Original constant-power complex load in VA, or ``None`` for ``P_0 + j*Q_0``.
    :param S_i: Original constant-current complex load in VA.
    :param S_y: Original constant-admittance complex load in VA.
    :param a: Complex transfer fraction from ``S_p`` to constant-current load.
    :param b: Complex transfer fraction from ``S_p`` to constant-admittance load.
    :param PQBRAK: Low-voltage characteristic threshold in pu.
    :return: Resolved complex ``S_p`` in VA.
    :raises ValueError: Nonfinite values or nonpositive base/threshold parameters.
    """
    resolved_sp: complex = complex(P_0, Q_0) if S_p is None else S_p
    scalars: tuple[float, ...] = (
        S_b, P_0, Q_0, v_0, angle_0, PQBRAK,
        resolved_sp.real, resolved_sp.imag,
        S_i.real, S_i.imag,
        S_y.real, S_y.imag,
        a.real, a.imag,
        b.real, b.imag,
    )
    if not all(math.isfinite(val) for val in scalars):
        raise ValueError("PSS/E load parameters must be finite")
    elif S_b <= 0.0 or v_0 <= 0.0 or PQBRAK <= 0.0:
        raise ValueError("PSS/E load S_b, v_0 and PQBRAK must be positive")
    else:
        return resolved_sp


def build_characteristic_exprs(
    voltage_magnitude: Var,
    pqbrak_var: Var,
    characteristic: PsseLoadCharacteristic,
) -> tuple[Expr, Expr]:
    """Build symbolic voltage-scaling factors ``(kP, kI)`` from ``baseLoad``.

    :param voltage_magnitude: Bus voltage magnitude variable in pu.
    :param pqbrak_var: Threshold parameter variable ``PQBRAK`` in pu.
    :param characteristic: Selected PSS/E low-voltage characteristic.
    :return: Tuple of symbolic expressions ``(kP_expr, kI_expr)``.
    """
    if characteristic == PsseLoadCharacteristic.CHARACTERISTIC_1:
        # Characteristic 1 uses a quadratic blend below PQBRAK and unity above.
        is_positive: Expr = sym.heaviside(voltage_magnitude)
        below_half: Expr = sym.heaviside(Const(0.5) * pqbrak_var - voltage_magnitude)
        below_brak: Expr = sym.heaviside(pqbrak_var - voltage_magnitude)
        region_1: Expr = is_positive * below_half
        region_2: Expr = (Const(1.0) - below_half) * below_brak
        region_3: Expr = Const(1.0) - region_1 - region_2
        kp_expr: Expr = (
            region_1 * (Const(2.0) * (voltage_magnitude / pqbrak_var) ** 2)
            + region_2 * (Const(1.0) - Const(2.0) * ((voltage_magnitude - pqbrak_var) / pqbrak_var) ** 2)
            + region_3 * Const(1.0)
        )
        ki_expr: Expr = Const(1.0)
        return kp_expr, ki_expr
    else:
        # Characteristic 2 uses trigonometric decay for kP and exponential decay for kI.
        below_brak_2: Expr = sym.heaviside(pqbrak_var - voltage_magnitude)
        kp_low: Expr = (
            Const(0.4881)
            + Const(-0.4999) * sym.cos(voltage_magnitude * Const(3.964))
            + Const(0.1389) * sym.sin(voltage_magnitude * Const(3.964))
        )
        kp_expr_2: Expr = below_brak_2 * kp_low + (Const(1.0) - below_brak_2) * Const(1.0)

        below_half_2: Expr = sym.heaviside(Const(0.5) - voltage_magnitude)
        v_nonneg: Expr = sym.max(voltage_magnitude, Const(0.0))
        ki_low: Expr = (
            Const(1.502 * 1.769)
            * (v_nonneg ** Const(1.769 - 1.0))
            * sym.exp(Const(-1.502) * (v_nonneg ** Const(1.769)))
        )
        ki_expr_2: Expr = below_half_2 * ki_low + (Const(1.0) - below_half_2) * Const(1.0)
        return kp_expr_2, ki_expr_2


def build_base_load_block(
    vf: VarFactory,
    instance_name: str,
    S_b: float,
    P_0: float,
    Q_0: float,
    v_0: float,
    angle_0: float,
    S_p: complex | None,
    S_i: complex,
    S_y: complex,
    a: complex,
    b: complex,
    PQBRAK: float,
    characteristic: PsseLoadCharacteristic | int,
) -> tuple[
    Block,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    Var,
    float,
    float,
]:
    """Create the shared ``baseLoad`` symbolic variables, parameters and characteristic equations.

    :param vf: Shared symbolic variable factory.
    :param instance_name: Unique template instance name.
    :param S_b: System base power in VA.
    :param P_0: Initial active power in W when ``S_p`` is omitted.
    :param Q_0: Initial reactive power in var when ``S_p`` is omitted.
    :param v_0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in rad.
    :param S_p: Original constant-power complex load in VA.
    :param S_i: Original constant-current complex load in VA.
    :param S_y: Original constant-admittance complex load in VA.
    :param a: Complex transfer fraction to constant-current load.
    :param b: Complex transfer fraction to constant-admittance load.
    :param PQBRAK: Low-voltage characteristic threshold in pu.
    :param characteristic: Characteristic selector (1 or 2).
    :return: Tuple containing the partially populated block, port/internal vars,
        parameter vars, and initial per-unit active/reactive power ``(p0, q0)``.
    """
    resolved_sp: complex = validate_base_load_params(
        S_b=S_b,
        P_0=P_0,
        Q_0=Q_0,
        v_0=v_0,
        angle_0=angle_0,
        S_p=S_p,
        S_i=S_i,
        S_y=S_y,
        a=a,
        b=b,
        PQBRAK=PQBRAK,
    )
    selected_char: PsseLoadCharacteristic = parse_load_characteristic(characteristic)

    # Convert complex load components to system-base per-unit parameters.
    s_p_re_pu: float = (1.0 - a.real - b.real) * resolved_sp.real / S_b
    s_p_im_pu: float = (1.0 - a.imag - b.imag) * resolved_sp.imag / S_b
    s_i_re_pu: float = (S_i.real + a.real * resolved_sp.real / v_0) / S_b
    s_i_im_pu: float = (S_i.imag + a.imag * resolved_sp.imag / v_0) / S_b
    s_y_re_pu: float = (S_y.real + b.real * resolved_sp.real / (v_0 * v_0)) / S_b
    s_y_im_pu: float = (S_y.imag + b.imag * resolved_sp.imag / (v_0 * v_0)) / S_b
    p0_pu: float = (S_i.real * v_0 + S_y.real * v_0 * v_0 + resolved_sp.real) / S_b
    q0_pu: float = (S_i.imag * v_0 + S_y.imag * v_0 * v_0 + resolved_sp.imag) / S_b

    voltage_magnitude: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    voltage_angle: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    active_power: Var = vf.add_var("P")
    reactive_power: Var = vf.add_var("Q")
    network_active_power: Var = vf.add_var("P_injection", reference=VarPowerFlowReferenceType.P)
    network_reactive_power: Var = vf.add_var("Q_injection", reference=VarPowerFlowReferenceType.Q)

    k_p: Var = vf.add_var(f"kP_{instance_name}")
    k_i: Var = vf.add_var(f"kI_{instance_name}")

    s_p_re_var: Var = vf.add_var(f"S_P_re_{instance_name}")
    s_p_im_var: Var = vf.add_var(f"S_P_im_{instance_name}")
    s_i_re_var: Var = vf.add_var(f"S_I_re_{instance_name}")
    s_i_im_var: Var = vf.add_var(f"S_I_im_{instance_name}")
    s_y_re_var: Var = vf.add_var(f"S_Y_re_{instance_name}")
    s_y_im_var: Var = vf.add_var(f"S_Y_im_{instance_name}")
    pqbrak_var: Var = vf.add_var(f"PQBRAK_{instance_name}")

    event_dict: dict[Var, Expr] = dict()
    event_dict[s_p_re_var] = vf.add_const(s_p_re_pu)
    event_dict[s_p_im_var] = vf.add_const(s_p_im_pu)
    event_dict[s_i_re_var] = vf.add_const(s_i_re_pu)
    event_dict[s_i_im_var] = vf.add_const(s_i_im_pu)
    event_dict[s_y_re_var] = vf.add_const(s_y_re_pu)
    event_dict[s_y_im_var] = vf.add_const(s_y_im_pu)
    event_dict[pqbrak_var] = vf.add_const(PQBRAK)

    kp_expr, ki_expr = build_characteristic_exprs(
        voltage_magnitude=voltage_magnitude,
        pqbrak_var=pqbrak_var,
        characteristic=selected_char,
    )

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[voltage_magnitude] = Const(v_0)
    init_eqs[voltage_angle] = Const(angle_0)
    init_eqs[k_p] = kp_expr
    init_eqs[k_i] = ki_expr
    init_eqs[network_active_power] = -active_power
    init_eqs[network_reactive_power] = -reactive_power

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vm] = voltage_magnitude
    external_mapping[VarPowerFlowReferenceType.Va] = voltage_angle
    external_mapping[VarPowerFlowReferenceType.P] = network_active_power
    external_mapping[VarPowerFlowReferenceType.Q] = network_reactive_power

    block: Block = Block(
        name=instance_name,
        in_vars=list([voltage_magnitude, voltage_angle]),
        out_vars=list([active_power, reactive_power]),
        algebraic_vars=list([k_p, k_i, active_power, reactive_power, network_active_power, network_reactive_power]),
        algebraic_eqs=list([
            k_p - kp_expr,
            k_i - ki_expr,
            network_active_power - (-active_power),
            network_reactive_power - (-reactive_power),
        ]),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )
    return (
        block,
        voltage_magnitude,
        voltage_angle,
        active_power,
        reactive_power,
        k_p,
        k_i,
        s_p_re_var,
        s_p_im_var,
        s_i_re_var,
        s_i_im_var,
        s_y_re_var,
        s_y_im_var,
        p0_pu,
        q0_pu,
    )


def build_load_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    P_0: float = 1e6,
    Q_0: float = 0.0,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    S_p: complex | None = None,
    S_i: complex = complex(0.0, 0.0),
    S_y: complex = complex(0.0, 0.0),
    a: complex = complex(1.0, 0.0),
    b: complex = complex(0.0, 1.0),
    PQBRAK: float = 0.7,
    characteristic: PsseLoadCharacteristic | int = PsseLoadCharacteristic.CHARACTERISTIC_1,
) -> RmsModelTemplate:
    """Build the PSS/E static voltage-dependent ``Load`` RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System base power in VA.
    :param P_0: Initial active power in W when ``S_p`` is omitted.
    :param Q_0: Initial reactive power in var when ``S_p`` is omitted.
    :param v_0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in rad.
    :param S_p: Original constant-power complex load in VA, or ``None`` for ``P_0 + j*Q_0``.
    :param S_i: Original constant-current complex load in VA.
    :param S_y: Original constant-admittance complex load in VA.
    :param a: Complex transfer fraction from ``S_p`` to constant-current load.
    :param b: Complex transfer fraction from ``S_p`` to constant-admittance load.
    :param PQBRAK: Low-voltage characteristic threshold in pu.
    :param characteristic: Voltage-dependency characteristic (1 or 2).
    :return: Configured ``RmsModelTemplate`` for ``DeviceType.LoadDevice``.
    """
    instance_name: str = "Load" if name is None else name
    (
        block,
        voltage_magnitude,
        _voltage_angle,
        active_power,
        reactive_power,
        k_p,
        k_i,
        s_p_re_var,
        s_p_im_var,
        s_i_re_var,
        s_i_im_var,
        s_y_re_var,
        s_y_im_var,
        _p0_pu,
        _q0_pu,
    ) = build_base_load_block(
        vf=vf,
        instance_name=instance_name,
        S_b=S_b,
        P_0=P_0,
        Q_0=Q_0,
        v_0=v_0,
        angle_0=angle_0,
        S_p=S_p,
        S_i=S_i,
        S_y=S_y,
        a=a,
        b=b,
        PQBRAK=PQBRAK,
        characteristic=characteristic,
    )

    p_expr: Expr = (
        k_i * s_i_re_var * voltage_magnitude
        + s_y_re_var * (voltage_magnitude ** 2)
        + k_p * s_p_re_var
    )
    q_expr: Expr = (
        k_i * s_i_im_var * voltage_magnitude
        + s_y_im_var * (voltage_magnitude ** 2)
        + k_p * s_p_im_var
    )

    block.algebraic_eqs.append(active_power - p_expr)
    block.algebraic_eqs.append(reactive_power - q_expr)
    block.init_eqs[active_power] = p_expr
    block.init_eqs[reactive_power] = q_expr

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LoadDevice
    template.block = block
    template.comment = "OpenIPSL PSS/E static voltage-dependent load"
    return template
