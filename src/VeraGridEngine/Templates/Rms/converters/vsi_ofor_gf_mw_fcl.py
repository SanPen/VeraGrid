# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Grid-forming voltage source with a selectable fault current limiter."""
from __future__ import annotations

import math
from enum import Enum

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.v_source_io import build_v_source_io_template
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_or_virtual_resistor import build_regfma1_clamp_or_virtual_resistor_template
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


class FaultCurrentLimitMode(Enum):
    """Select the source's clamp or virtual-resistance current limiter."""

    CLAMP = 0
    VIRTUAL_RESISTOR = 1


def build_vsi_ofor_gf_mw_fcl_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_a: float = .001, X_d: float = .2, Imax: float = 2., P_0: float = 40e6,
        Q_0: float = 5.416582e6, v_0: float = 1.,
        mode: FaultCurrentLimitMode = FaultCurrentLimitMode.CLAMP,
) -> RmsModelTemplate:
    """Connect source voltage commands through the selected current limiter.

    The source asserts that its specified power-flow current is below Imax.
    The caller must pass the same initial power and voltage used by the solved
    power flow; a later changed operating point must be validated again.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System power base in VA.
    :param M_b: Source rating in VA.
    :param R_a: Machine-base source resistance.
    :param X_d: Machine-base source reactance.
    :param Imax: Maximum machine-base output current.
    :param P_0: Initial active-power injection in watts.
    :param Q_0: Initial reactive-power injection in vars.
    :param v_0: Initial terminal voltage magnitude.
    :param mode: Clamp or virtual-resistor limiting.
    :return: Network voltage source with fault-current limiting.
    :raises ValueError: Invalid initial operating point, current limit or mode.
    """
    values: tuple[float, ...] = (S_b, M_b, R_a, X_d, Imax, P_0, Q_0, v_0)
    if not all(math.isfinite(value) for value in values) or min(S_b, M_b, Imax, v_0) <= 0.:
        raise ValueError('Fault-limited source requires finite values and positive bases, voltage and current limit')
    elif not isinstance(mode, FaultCurrentLimitMode):
        raise ValueError('Fault current limiter mode is invalid')
    elif math.hypot(P_0, Q_0) / (M_b * v_0) >= Imax:
        raise ValueError('Initial source current must be below its fault current limit')
    else:
        pass
    label: str = 'VSIOforGFMwFCL' if name is None else name
    template: RmsModelTemplate = build_v_source_io_template(
        vf, label, S_b, M_b, R_a, X_d, useEphasorInternalAsInput=False)
    host: Block = template.block
    initial_inputs: list[Var] = list(host.in_vars)
    command_mag: Var = initial_inputs[2]
    command_angle: Var = initial_inputs[3]
    initial_mag: Expr = host.init_eqs[command_mag]
    initial_angle: Expr = host.init_eqs[command_angle]
    limiter: Block = build_regfma1_clamp_or_virtual_resistor_template(
        vf, label + '_fault_limiter', R_a, X_d, Imax,
        useVirtualResistor=mode is FaultCurrentLimitMode.VIRTUAL_RESISTOR).block
    limiter_inputs: list[Var] = list(limiter.in_vars)
    # Keep command inputs independent; the network source receives limited voltage.
    substitute_component_input(host, command_mag, limiter.out_vars[0])
    substitute_component_input(host, command_angle, limiter.out_vars[1])
    host.in_vars.extend((command_mag, command_angle))
    host.init_eqs[command_mag] = initial_mag
    host.init_eqs[command_angle] = initial_angle
    substitute_component_input(limiter, limiter_inputs[0], command_mag)
    substitute_component_input(limiter, limiter_inputs[1], command_angle)
    substitute_component_input(limiter, limiter_inputs[2], initial_inputs[0])
    substitute_component_input(limiter, limiter_inputs[3], initial_inputs[1])
    # The source exposes commanded E and delta, while the applied phasor is limited.
    host.algebraic_eqs[4] = host.out_vars[4] - command_mag
    host.algebraic_eqs[5] = host.out_vars[5] - command_angle
    host.algebraic_vars.extend(limiter.algebraic_vars)
    host.algebraic_eqs.extend(limiter.algebraic_eqs)
    host.event_dict.update(limiter.event_dict)
    host.parameters.update(limiter.parameters)
    host.init_eqs.update(limiter.init_eqs)
    template.comment = 'OpenIPSL grid-forming voltage source with fault current limiter'
    return template
