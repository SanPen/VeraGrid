# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL FRQTPATStage, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls.PSSE.Relays.BaseClasses.FRQTPATStage single-stage frequency relay."""
from __future__ import annotations

from enum import Enum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Utils.procedural_logic import (
    ProceduralLogicBase,
    bool_and,
    bool_or,
    flipflop,
    pickup_dropoff,
)
from VeraGridEngine.enumerations import DeviceType


class ZeroDelayTrip(Enum):
    """Behavior of a relay stage with ``TP = 0`` and ``TB = 0`` on pickup."""

    PSSE = 1
    Immediate = 2
    NextStep = 3


def build_band_trip_stage_template(
    vf: VarFactory,
    instance_name: str,
    input_name: str,
    lower_name: str,
    upper_name: str,
    lower_default: float,
    upper_default: float,
    pickup_time_s: float,
    breaker_time_s: float,
    zero_delay_trip: ZeroDelayTrip,
    t_step: float,
    du_step: float,
    description: str,
) -> RmsModelTemplate:
    """Build a single-stage under/over-threshold trip relay with PSS/E timing.

    Shared realization for ``FRQTPATStage`` and ``VTGTPATStage``.

    :param vf: Shared symbolic variable factory.
    :param instance_name: Unique template instance name.
    :param input_name: Monitored input signal name (``f_in`` or ``V_in``).
    :param lower_name: Lower threshold parameter name (``FL`` or ``VL``).
    :param upper_name: Upper threshold parameter name (``FU`` or ``VU``).
    :param lower_default: Lower threshold value.
    :param upper_default: Upper threshold value.
    :param pickup_time_s: Relay pickup delay ``TP`` in seconds (>= 0).
    :param breaker_time_s: Breaker opening delay ``TB`` in seconds (>= 0).
    :param zero_delay_trip: Zero-delay pickup mode (``ZeroDelayTrip``).
    :param t_step: Step delay used when ``zero_delay_trip`` is ``NextStep`` (>= 0).
    :param du_step: Pre-event margin inside bounds for ``PSSE`` event-step rejection (>= 0).
    :param description: Human-readable template description.
    :return: Two-input (monitored signal, ``uPre``), one-output (``trip``) template.
    :raises ValueError: If thresholds or timing parameters are invalid.
    """
    values: tuple[float, ...] = (
        lower_default,
        upper_default,
        pickup_time_s,
        breaker_time_s,
        t_step,
        du_step,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError(f"{instance_name} parameters must all be finite")
    elif lower_default >= upper_default:
        raise ValueError(f"{instance_name} lower threshold must be strictly less than upper threshold")
    elif min(pickup_time_s, breaker_time_s, t_step, du_step) < 0.0:
        raise ValueError(f"{instance_name} times and margin must be nonnegative")
    elif not isinstance(zero_delay_trip, ZeroDelayTrip):
        raise ValueError(f"{instance_name} zeroDelayTrip must be a ZeroDelayTrip enum")
    else:
        pass

    # Effective breaker time TBe matches Modelica's final parameter equation.
    use_next_step: bool = (
        pickup_time_s <= 0.0
        and breaker_time_s <= 0.0
        and zero_delay_trip is ZeroDelayTrip.NextStep
    )
    tbe_value: float = t_step if use_next_step else breaker_time_s

    # Inputs: monitored signal and pre-event fast-tracked signal uPre.
    signal_in: Var = vf.add_var(f"{input_name}_{instance_name}")
    u_pre: Var = vf.add_var(f"uPre_{instance_name}")

    # Parameters stored in event_dict.
    lower_var: Var = vf.add_var(f"{lower_name}_{instance_name}")
    upper_var: Var = vf.add_var(f"{upper_name}_{instance_name}")
    tp_var: Var = vf.add_var(f"TP_{instance_name}")
    tb_var: Var = vf.add_var(f"TB_{instance_name}")
    t_step_var: Var = vf.add_var(f"tStep_{instance_name}")
    tbe_var: Var = vf.add_var(f"TBe_{instance_name}")
    du_step_var: Var = vf.add_var(f"duStep_{instance_name}")

    # Procedural mode variables.
    pickup_mode: Var = vf.add_var(f"PickupMode_{instance_name}")
    timeout_mode: Var = vf.add_var(f"TimeoutMode_{instance_name}")
    breaker_mode: Var = vf.add_var(f"BreakerMode_{instance_name}")
    blocked_mode: Var = vf.add_var(f"BlockedMode_{instance_name}")
    trip_mode: Var = vf.add_var(f"TripMode_{instance_name}")

    # Algebraic status and trip output variables.
    out_of_bounds: Var = vf.add_var(f"outOfBounds_{instance_name}")
    delay_flag: Var = vf.add_var(f"delayFlag_{instance_name}")
    timeout_flag: Var = vf.add_var(f"timeoutFlag_{instance_name}")
    timer_status: Var = vf.add_var(f"timerStatus_{instance_name}")
    trip: Var = vf.add_var(f"trip_{instance_name}")

    zero: Const = vf.add_const(value=0.0)
    half: Const = vf.add_const(value=0.5)
    one: Const = vf.add_const(value=1.0)
    never_reset: sym.Comparison = zero > half

    out_expr: Expr = bool_or(signal_in < lower_var, signal_in > upper_var)
    in_pre_margin: Expr = bool_and(
        u_pre >= lower_var + du_step_var,
        u_pre <= upper_var - du_step_var,
    )

    mode_dict: dict[Var, Expr] = dict()
    procedural_logic: list[ProceduralLogicBase] = list()

    is_psse_zero_delay: bool = (
        pickup_time_s <= 0.0
        and tbe_value <= 0.0
        and zero_delay_trip is ZeroDelayTrip.PSSE
    )
    if is_psse_zero_delay:
        # With TP = TBe = 0 and PSSE mode, an event step inside duStep locks out tripping.
        mode_dict[timeout_mode] = zero
        mode_dict[blocked_mode] = zero
        mode_dict[trip_mode] = zero
        procedural_logic.append(
            flipflop(
                boolset=bool_and(out_expr, bool_and(in_pre_margin, trip_mode < half)),
                boolreset=never_reset,
                output=blocked_mode,
                name=f"event_block_{instance_name}",
            )
        )
        procedural_logic.append(
            flipflop(
                boolset=out_expr,
                boolreset=never_reset,
                output=timeout_mode,
                name=f"timeout_latch_{instance_name}",
            )
        )
        procedural_logic.append(
            flipflop(
                boolset=bool_and(out_expr, blocked_mode < half),
                boolreset=never_reset,
                output=trip_mode,
                name=f"trip_latch_{instance_name}",
            )
        )
        blocked_expr: Expr = blocked_mode
    else:
        # Timed pickup latches timeoutFlag, which then drives the unconditional breaker timer.
        mode_dict[pickup_mode] = zero
        mode_dict[timeout_mode] = zero
        mode_dict[breaker_mode] = zero
        mode_dict[trip_mode] = zero
        procedural_logic.append(
            pickup_dropoff(
                output=pickup_mode,
                boolexpr=out_expr,
                Tpick=tp_var,
                Tdrop=zero,
                name=f"pickup_timer_{instance_name}",
            )
        )
        procedural_logic.append(
            flipflop(
                boolset=pickup_mode > half,
                boolreset=never_reset,
                output=timeout_mode,
                name=f"timeout_latch_{instance_name}",
            )
        )
        procedural_logic.append(
            pickup_dropoff(
                output=breaker_mode,
                boolexpr=timeout_mode > half,
                Tpick=tbe_var,
                Tdrop=zero,
                name=f"breaker_timer_{instance_name}",
            )
        )
        procedural_logic.append(
            flipflop(
                boolset=breaker_mode > half,
                boolreset=never_reset,
                output=trip_mode,
                name=f"trip_latch_{instance_name}",
            )
        )
        blocked_expr = zero

    delay_expr: Expr = (
        sym.heaviside(tp_var) * out_expr * (one - timeout_mode)
        + sym.heaviside(tbe_var) * timeout_mode * (one - trip_mode)
    )
    status_expr: Expr = (
        Const(3.0) * trip_mode
        + Const(4.0) * blocked_expr
        + Const(2.0) * timeout_mode * (one - trip_mode) * (one - blocked_expr)
        + out_expr * (one - timeout_mode)
    )

    event_dict: dict[Var, Expr] = dict()
    event_dict[lower_var] = vf.add_const(value=lower_default)
    event_dict[upper_var] = vf.add_const(value=upper_default)
    event_dict[tp_var] = vf.add_const(value=pickup_time_s)
    event_dict[tb_var] = vf.add_const(value=breaker_time_s)
    event_dict[t_step_var] = vf.add_const(value=t_step)
    event_dict[tbe_var] = vf.add_const(value=tbe_value)
    event_dict[du_step_var] = vf.add_const(value=du_step)

    midpoint: Const = vf.add_const(value=0.5 * (lower_default + upper_default))
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[signal_in] = midpoint
    init_eqs[u_pre] = midpoint
    init_eqs[out_of_bounds] = zero
    init_eqs[delay_flag] = zero
    init_eqs[timeout_flag] = zero
    init_eqs[timer_status] = zero
    init_eqs[trip] = zero

    block: Block = Block(
        name=instance_name,
        algebraic_vars=list((out_of_bounds, delay_flag, timeout_flag, timer_status, trip)),
        algebraic_eqs=list((
            out_of_bounds - out_expr,
            delay_flag - delay_expr,
            timeout_flag - timeout_mode,
            timer_status - status_expr,
            trip - trip_mode,
        )),
        in_vars=list((signal_in, u_pre)),
        out_vars=list((trip,)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        mode_dict=mode_dict,
        procedural_logic=procedural_logic,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.NoDevice
    template.block = block
    template.comment = description
    return template


def build_frqtpat_stage_template(
    vf: VarFactory,
    name: str | None = None,
    FL: float = 0.0,
    FU: float = 100.0,
    TP: float = 0.0,
    TB: float = 0.05,
    zeroDelayTrip: ZeroDelayTrip = ZeroDelayTrip.PSSE,
    tStep: float = 0.001,
    duStep: float = 0.005,
) -> RmsModelTemplate:
    """Build a single-stage under/over-frequency trip relay (PSS/E FRQTPAT stage).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param FL: Lower frequency threshold in Hz.
    :param FU: Upper frequency threshold in Hz.
    :param TP: Relay pickup time in seconds.
    :param TB: Breaker opening time in seconds.
    :param zeroDelayTrip: Behavior when ``TP = 0`` and ``TB = 0``.
    :param tStep: Trip delay in seconds for ``ZeroDelayTrip.NextStep``.
    :param duStep: Pre-event frequency margin in Hz for ``ZeroDelayTrip.PSSE``.
    :return: Single-stage frequency trip relay template.
    :raises ValueError: If thresholds or timing parameters are invalid.
    """
    instance_name: str = "FRQTPATStage" if name is None else name
    return build_band_trip_stage_template(
        vf=vf,
        instance_name=instance_name,
        input_name="f_in",
        lower_name="FL",
        upper_name="FU",
        lower_default=FL,
        upper_default=FU,
        pickup_time_s=TP,
        breaker_time_s=TB,
        zero_delay_trip=zeroDelayTrip,
        t_step=tStep,
        du_step=duStep,
        description="Single-stage under/over-frequency trip logic for PSS/E FRQTPAT",
    )
