# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Volts/Hertz controller template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.volts_hertz_controller import (
    build_volts_hertz_controller_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_volts_hertz_controller_equilibrium() -> None:
    """Default VoltsHertzController builds and initializes at DAE equilibrium.

    :return: None.
    """
    block: Block = build_volts_hertz_controller_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.in_vars) == 3
    assert len(block.out_vars) == 2
    assert len(block.state_vars) == 3
    assert len(block.diff_vars) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(2.0 * math.pi * 45.0)
    assert values[block.out_vars[1].uid] == pytest.approx(0.9)


def test_volts_hertz_controller_zero_time_constants() -> None:
    """Zero filter time constants reduce lag stages to exact algebraic equations.

    :return: None.
    """
    block: Block = build_volts_hertz_controller_template(VarFactory(), Tr=0.0, Tm=0.0).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.2, 1.5, 8.0))
def test_volts_hertz_controller_frequency_response(frequency: float) -> None:
    """Linearized frequency responses match the analytical PI and filter transfers.

    :param frequency: Sinusoidal test frequency in Hz.
    :return: None.
    """
    tr: float = 0.02
    tm: float = 0.03
    kp: float = 5.0
    ki: float = 0.4
    fn: float = 50.0
    kf: float = 1.0 / (2.0 * math.pi * fn)
    s: complex = 2j * np.pi * frequency

    # Channel 1: motor_speed -> we.
    block_speed: Block = build_volts_hertz_controller_template(
        VarFactory(), Tr=tr, Tm=tm, Kp=kp, Ki=ki, fn=fn
    ).block
    values_speed: dict[int, float] = initialized_values(block_speed)
    w0: float = values_speed[block_speed.in_vars[0].uid]
    expected_we_over_speed: complex = (1.0 - kp - ki / s) / (1.0 + tr * s)
    assert linearized_response(block_speed, values_speed, w0, frequency) == pytest.approx(
        expected_we_over_speed, rel=2e-6, abs=1e-8
    )

    # Channel 2: W_ref -> m.
    block_ref: Block = build_volts_hertz_controller_template(
        VarFactory(), Tr=tr, Tm=tm, Kp=kp, Ki=ki, fn=fn
    ).block
    values_ref: dict[int, float] = initialized_values(block_ref)
    block_ref.in_vars[0], block_ref.in_vars[2] = block_ref.in_vars[2], block_ref.in_vars[0]
    block_ref.out_vars[0], block_ref.out_vars[1] = block_ref.out_vars[1], block_ref.out_vars[0]
    expected_m_over_ref: complex = kf * (kp + ki / s) / (1.0 + tm * s)
    assert linearized_response(block_ref, values_ref, w0, frequency) == pytest.approx(
        expected_m_over_ref, rel=2e-6, abs=1e-8
    )


def test_volts_hertz_controller_limits() -> None:
    """Synchronous speed clamps to [we_min, we_max] and modulation clamps to [0, 1].

    :return: None.
    """
    f_min: float = 20.0
    f_max: float = 80.0
    block: Block = build_volts_hertz_controller_template(
        VarFactory(), f_min=f_min, f_max=f_max, Tr=0.0, Tm=0.0
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])

    # High motor_speed with Kp=5 drives we_unclamped below we_min -> we = we_min, m = Kf * we_min.
    _, we_low = evaluate_controller(block, values, states, 1000.0)
    assert we_low == pytest.approx(2.0 * math.pi * f_min)

    # Low motor_speed with Kp=5 drives we_unclamped above we_max -> we = we_max, m = 1.0 (clamped).
    block.out_vars[0], block.out_vars[1] = block.out_vars[1], block.out_vars[0]
    _, m_high = evaluate_controller(block, values, states, 0.0)
    assert m_high == pytest.approx(1.0)

    # Restore output order and check we_max directly.
    block.out_vars[0], block.out_vars[1] = block.out_vars[1], block.out_vars[0]
    _, we_high = evaluate_controller(block, values, states, 0.0)
    assert we_high == pytest.approx(2.0 * math.pi * f_max)
