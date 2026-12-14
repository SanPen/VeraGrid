# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Two-terminal per-phase series R-L, C or R-L-C EMT network of a series element."""

from typing import Tuple

from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Emt.load_characteristics.load_RLC_emt_template import add_series_impedance_branch
from VeraGridEngine.Utils.Symbolic.block import Block, Expr, Var

# Terminal references of the phases A, B and C, in that order.
SERIES_PHASES: Tuple[str, str, str] = ("A", "B", "C")
FROM_VOLTAGE_KEYS: Tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.vf_A, VarPowerFlowReferenceType.vf_B, VarPowerFlowReferenceType.vf_C)
TO_VOLTAGE_KEYS: Tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.vt_A, VarPowerFlowReferenceType.vt_B, VarPowerFlowReferenceType.vt_C)
FROM_CURRENT_KEYS: Tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.if_A, VarPowerFlowReferenceType.if_B, VarPowerFlowReferenceType.if_C)
TO_CURRENT_KEYS: Tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.it_A, VarPowerFlowReferenceType.it_B, VarPowerFlowReferenceType.it_C)
FROM_DERIVATIVE_KEYS: Tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.d_v_A_f, VarPowerFlowReferenceType.d_v_B_f, VarPowerFlowReferenceType.d_v_C_f)
TO_DERIVATIVE_KEYS: Tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.d_v_A_t, VarPowerFlowReferenceType.d_v_B_t, VarPowerFlowReferenceType.d_v_C_t)


def get_series_impedance_emt_template(vf: VarFactory,
                                      resistance_pu: float | None,
                                      inductance_pu: float | None,
                                      capacitance_pu: float | None,
                                      name: str) -> EmtModelTemplate:
    """
    Build the per-phase series R-L-C network between the two terminals of a series element.

    Each phase carries the branch voltage ``v = vf - vt`` across the series
    path ``v = R i + L di/dt + vC`` of :func:`add_series_impedance_branch`,
    the same law and periodic PF start as the constant-impedance load. The
    terminal currents are ``if = i`` and ``it = -i``. The terminal voltage
    derivatives are seeded by the EMT problem from the PF phasors, so the
    branch derivative ``d_vf - d_vt`` fixes the start phasor of ``i``.

    :param vf: EMT variable factory.
    :param resistance_pu: Resistance in pu, or ``None`` without resistor.
    :param inductance_pu: Inductance in pu/(rad/s), or ``None`` without inductor.
    :param capacitance_pu: Capacitance in pu*s, or ``None`` without capacitor.
    :param name: Symbolic block name.
    :return: EMT template of the series network.
    :raises ValueError: If no element is given.
    """
    if resistance_pu is None and inductance_pu is None and capacitance_pu is None:
        raise ValueError("Select at least one of R, L, or C for the EMT series impedance")
    else:
        pass

    templ: EmtModelTemplate = EmtModelTemplate()
    templ.tpe = DeviceType.SeriesReactanceDevice
    templ.name = name
    block: Block = Block()
    block.name = name

    # The base angular frequency comes from the grid through the static mapping.
    omega: Var = vf.add_var("w_base_" + name)
    block.parameters[omega] = vf.add_const(None)
    block.api_obj_mapping[ParamPowerFlowReferenceType.omega_base] = omega
    energized: Expr = vf.add_const(1.0)

    in_vars: list[Var] = list()
    out_vars: list[Var] = list()
    phase_index: int
    phase_label: str
    for phase_index, phase_label in enumerate(SERIES_PHASES):
        # Terminal voltages connected to the from and to buses.
        from_voltage: Var = vf.add_var(name=f"vf_{phase_label}", reference=FROM_VOLTAGE_KEYS[phase_index])
        to_voltage: Var = vf.add_var(name=f"vt_{phase_label}", reference=TO_VOLTAGE_KEYS[phase_index])
        in_vars.append(from_voltage)
        in_vars.append(to_voltage)

        # Terminal voltage derivatives seeded by the EMT problem from the PF.
        from_derivative: Var = vf.add_var(name=f"d_vf_{phase_label}")
        to_derivative: Var = vf.add_var(name=f"d_vt_{phase_label}")
        block.event_dict[from_derivative] = vf.add_const(None)
        block.event_dict[to_derivative] = vf.add_const(None)
        block.external_mapping[FROM_DERIVATIVE_KEYS[phase_index]] = from_derivative
        block.external_mapping[TO_DERIVATIVE_KEYS[phase_index]] = to_derivative

        # Branch voltage and its derivative, the inputs of the series law.
        branch_voltage: Var = vf.add_var(name=f"v_ser_{phase_label}")
        branch_derivative: Var = vf.add_var(name=f"d_v_ser_{phase_label}")
        block.algebraic_vars.append(branch_voltage)
        block.algebraic_eqs.append(branch_voltage - (from_voltage - to_voltage))
        block.init_eqs[branch_voltage] = from_voltage - to_voltage
        block.event_dict[branch_derivative] = from_derivative - to_derivative

        # Elements of this phase as runtime parameters addressable by events.
        resistance: Var | None = None
        inductance: Var | None = None
        capacitance: Var | None = None
        if resistance_pu is not None:
            resistance = vf.add_var(f"R_{phase_label}")
            block.event_dict[resistance] = vf.add_const(float(resistance_pu))
        else:
            pass
        if inductance_pu is not None:
            inductance = vf.add_var(f"L_{phase_label}")
            block.event_dict[inductance] = vf.add_const(float(inductance_pu))
        else:
            pass
        if capacitance_pu is not None:
            capacitance = vf.add_var(f"C_{phase_label}")
            block.event_dict[capacitance] = vf.add_const(float(capacitance_pu))
        else:
            pass

        series_current: Expr
        series_init: Expr
        series_current, series_init = add_series_impedance_branch(
            vf=vf, block=block, branch_name=phase_label, branch_voltage=branch_voltage,
            branch_derivative=branch_derivative, resistance=resistance, inductance=inductance,
            capacitance=capacitance, omega=omega, energized=energized,
        )

        # The series current leaves the from bus and enters the to bus.
        from_current: Var = vf.add_var(name=f"if_{phase_label}", reference=FROM_CURRENT_KEYS[phase_index])
        to_current: Var = vf.add_var(name=f"it_{phase_label}", reference=TO_CURRENT_KEYS[phase_index])
        block.algebraic_vars.append(from_current)
        block.algebraic_eqs.append(from_current - series_current)
        block.init_eqs[from_current] = series_init
        block.algebraic_vars.append(to_current)
        block.algebraic_eqs.append(to_current + series_current)
        block.init_eqs[to_current] = -series_init
        out_vars.append(from_current)
        out_vars.append(to_current)

        block.external_mapping[FROM_VOLTAGE_KEYS[phase_index]] = from_voltage
        block.external_mapping[TO_VOLTAGE_KEYS[phase_index]] = to_voltage
        block.external_mapping[FROM_CURRENT_KEYS[phase_index]] = from_current
        block.external_mapping[TO_CURRENT_KEYS[phase_index]] = to_current

    block.in_vars = in_vars
    block.out_vars = out_vars
    templ.block = block
    return templ
