# SPDX-License-Identifier: MPL-2.0
"""Native coupled PWM current-controller realization (PF2024 PWM section 5.5)."""
import math

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def add_native_vsc_current_controller(equipment: Block, gain_d: float, time_d: float,
                                      gain_q: float, time_q: float) -> Block:
    """Close the documented dq PI loops around the existing physical bridge.

    The electrical equations and AC/DC power coupling remain owned by the
    bridge. A zero integration time selects the native ideal current-source
    realization for that axis, rather than dividing by a zero time constant.

    :param equipment: Monopolar bridge with dq current and modulation variables.
    :param gain_d: Native Kd proportional gain.
    :param time_d: Native Td integration time in seconds.
    :param gain_q: Native Kq proportional gain.
    :param time_q: Native Tq integration time in seconds.
    :return: Same physical bridge with current-reference command inputs.
    """
    if all(math.isfinite(value) and value >= 0. for value in (gain_d, time_d, gain_q, time_q)):
        pass
    else:
        raise ValueError('Native PWM current-controller gains and times must be finite and nonnegative')
    signals: dict[str, Var] = dict((variable.name, variable) for variable in equipment.in_vars)
    signals.update((variable.name, variable) for variable in equipment.out_vars)
    axis: str
    gain: float
    integration_time: float
    for axis, gain, integration_time in (('d', gain_d, time_d), ('q', gain_q, time_q)):
        command: Var = Var('i' + axis + '_ref')
        measured: Var = signals['i' + axis]
        modulation: Var = signals['Pm' + axis]
        error: Expr = command - measured
        # Modulation is now solved by the built-in controller. It cannot also
        # remain a held input or receive the external modulation command law.
        equipment.in_vars.remove(modulation)
        equipment.in_vars.append(command)
        equipment.algebraic_vars.append(modulation)
        equipment.out_vars.append(modulation)
        equipment.init_eqs[command] = measured
        equipment.post_init_seed_eqs[command] = measured
        if integration_time > 0.:
            integral: Var = Var('current_' + axis + '_integral')
            equipment.state_vars.append(integral)
            equipment.diff_vars.append(Var('dcurrent_' + axis + '_integral_dt', base_var=integral))
            equipment.state_eqs.append(Const(gain / integration_time) * error)
            equipment.algebraic_eqs.append(modulation - integral - Const(gain) * error)
            # Initialize the integral at the load-flow modulation, giving zero
            # reference error and no artificial modulation step at t=0.
            equipment.init_eqs[integral] = modulation
            equipment.post_init_seed_eqs[integral] = modulation
        else:
            # Keep the voltage equations to solve the modulation needed by the
            # commanded current; preserve losses and the coupled DC power law.
            equipment.algebraic_eqs.append(measured - command)
    return equipment
