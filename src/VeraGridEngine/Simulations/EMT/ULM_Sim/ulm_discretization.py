"""Discretize delayed ULM pole states against piecewise-linear input history."""

import math

import numpy as np


class UlmDelayedPoleStep:
    """Pole multipliers and input weights for one delayed convolution step.

    ``input_weights[k]`` multiplies the input at ``n - delay_steps - k``;
    each column corresponds to one pole, before applying its phase residues.
    """

    __slots__ = ('pole_multipliers', 'input_weights', 'delay_steps')

    def __init__(self, pole_multipliers: np.ndarray, input_weights: np.ndarray, delay_steps: int) -> None:
        """Store the coefficients for a bank of poles sharing one delay.

        :param pole_multipliers: Step-to-step state multipliers in pole order.
        :param input_weights: Three input tap rows, in descending time order.
        :param delay_steps: Whole number of history steps before the first tap.
        :return: None.
        """
        self.pole_multipliers: np.ndarray = pole_multipliers
        self.input_weights: np.ndarray = input_weights
        self.delay_steps: int = delay_steps


def _linear_hold_weights(poles_s: np.ndarray, duration_s: float) -> tuple[np.ndarray, np.ndarray]:
    """Integrate a linear input over one segment against each exponential pole.

    :param poles_s: Continuous poles in inverse seconds.
    :param duration_s: Segment length in seconds.
    :return: Weights of the segment's ending and starting input samples.
    """
    argument: np.ndarray = poles_s * duration_s
    small: np.ndarray = np.abs(argument) < 1e-3
    weighted_end: np.ndarray = np.empty_like(argument)
    integral: np.ndarray = np.empty_like(argument)

    # The Taylor forms avoid losing the quadratic term when subtracting a
    # nearly zero argument from expm1. They also cover zero-length limits.
    x: np.ndarray = argument[small]
    integral[small] = 1.0 + x * (0.5 + x * (1.0 / 6.0 + x * (1.0 / 24.0 + x * (1.0 / 120.0 + x / 720.0))))
    weighted_end[small] = 0.5 + x * (1.0 / 6.0 + x * (1.0 / 24.0 + x * (1.0 / 120.0 + x / 720.0)))
    remaining: np.ndarray = argument[~small]
    integral[~small] = np.expm1(remaining) / remaining
    weighted_end[~small] = (integral[~small] - 1.0) / remaining
    return duration_s * weighted_end, duration_s * (integral - weighted_end)


def build_ulm_delayed_pole_step(poles_s: np.ndarray, time_step_s: float, delay_s: float) -> UlmDelayedPoleStep:
    """Discretize stable poles with exact integration of interpolated history.

    A fractional transport delay moves the history knot inside the integration
    step. Integrate on both sides of that knot to preserve the change of slope.

    :param poles_s: Nonempty vector of stable continuous poles in inverse seconds.
    :param time_step_s: Positive, finite integration step in seconds.
    :param delay_s: Nonnegative, finite transport delay in seconds.
    :return: Pole and input coefficients for one recurrence step.
    :raises ValueError: If the poles, step, or delay are outside the model domain.
    """
    if poles_s.ndim != 1 or poles_s.size == 0 or not np.all(np.isfinite(poles_s)) or np.any(poles_s.real >= 0.0):
        raise ValueError('ULM requires a nonempty vector of finite, stable poles')
    else:
        pass
    if not math.isfinite(time_step_s) or time_step_s <= 0.0 or not math.isfinite(delay_s) or delay_s < 0.0:
        raise ValueError('ULM requires a positive finite step and a nonnegative finite delay')
    else:
        pass
    delay_ratio: float = delay_s / time_step_s
    if not math.isfinite(delay_ratio):
        raise ValueError('ULM delay in simulation steps must be finite')
    else:
        pass

    delay_steps: int = math.floor(delay_ratio)
    fraction: float = delay_ratio - delay_steps
    poles: np.ndarray = np.asarray(poles_s, dtype=np.result_type(poles_s.dtype, np.float64))
    input_weights: np.ndarray = np.empty((3, poles.size), dtype=poles.dtype)
    if fraction == 0.0:
        # No interior knot: a single segment uses only the two closest samples.
        input_weights[0], input_weights[1] = _linear_hold_weights(poles, time_step_s)
        input_weights[2] = 0.0
    else:
        # Collapse end, knot, and start values into three original-grid taps.
        # The first segment's contribution decays during the second segment.
        second_duration: float = (1.0 - fraction) * time_step_s
        first_end: np.ndarray
        first_start: np.ndarray
        second_end: np.ndarray
        second_start: np.ndarray
        first_end, first_start = _linear_hold_weights(poles, fraction * time_step_s)
        second_end, second_start = _linear_hold_weights(poles, second_duration)
        decay: np.ndarray = np.exp(poles * second_duration)
        input_weights[0] = (1.0 - fraction) * second_end
        input_weights[1] = decay * (first_end + (1.0 - fraction) * first_start) + fraction * second_end + second_start
        input_weights[2] = decay * fraction * first_start
    return UlmDelayedPoleStep(np.exp(poles * time_step_s), input_weights, delay_steps)
