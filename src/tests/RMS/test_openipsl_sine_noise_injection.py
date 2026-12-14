# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL SineNoiseInjection native RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.sine_noise_injection import (
    build_sine_noise_injection_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.Utils.procedural_logic import PeriodicSampleLogic
from tests.RMS.test_native_turbine_governors import initialized_values


def _find_time_uid(block: Block) -> int | None:
    """Locate the global-time variable UID referenced by algebraic equations.

    :param block: Symbolic block to inspect.
    :return: UID of ``glob_time`` if referenced, else ``None``.
    """
    for eq in block.algebraic_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                return var.uid
            else:
                pass
    return None


def _evaluate_algebraic(block: Block, bindings: dict[int, float]) -> dict[int, float]:
    """Solve explicit algebraic equations in declaration order.

    :param block: Symbolic block with explicit ``var - expr`` algebraic equations.
    :param bindings: Variable UID bindings.
    :return: Updated UID-to-value mapping.
    """
    values: dict[int, float] = dict(bindings)
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            values[eq.left.uid] = float(eq.right.eval_uid(values))
    return values


@pytest.mark.parametrize(
    "offset,phase,start_time,expected_y0",
    [
        (0.0, 0.0, 0.0, 0.0),
        (1.5, np.pi / 2.0, 0.0, 2.5),
        (1.5, np.pi / 2.0, 0.5, 1.5),
    ],
)
def test_sine_noise_injection_equilibrium(
    offset: float,
    phase: float,
    start_time: float,
    expected_y0: float,
) -> None:
    """Template initializes at exact equilibrium at t = 0."""
    template: RmsModelTemplate = build_sine_noise_injection_template(
        VarFactory(),
        amplitude=1.0,
        freq_hz=1.0,
        phase=float(phase),
        offset=offset,
        start_time=start_time,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    time_uid: int | None = _find_time_uid(block)
    assert time_uid is not None
    values[time_uid] = 0.0

    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.procedural_logic) == 1
    assert isinstance(block.procedural_logic[0], PeriodicSampleLogic)
    np.testing.assert_allclose(
        [float(eq.eval_uid(values)) for eq in block.algebraic_eqs],
        0.0,
        atol=1e-12,
    )
    assert values[block.out_vars[0].uid] == pytest.approx(expected_y0, abs=1e-12)


def test_sine_noise_injection_waveform_and_noise_sum() -> None:
    """Output equals noise_gen.y + sine.y across start_time and oscillation."""
    block: Block = build_sine_noise_injection_template(
        VarFactory(),
        active_mu=0.3,
        active_sigma=0.0,
        amplitude=2.0,
        freq_hz=1.0,
        phase=0.0,
        offset=0.5,
        start_time=0.2,
    ).block
    values: dict[int, float] = initialized_values(block)
    time_uid: int | None = _find_time_uid(block)
    assert time_uid is not None

    # Set held noise sample to active_mu = 0.3 as PeriodicSampleLogic would.
    sample_var: Var = next(v for v in block.event_dict if v.name.startswith("noise_gen_sample"))
    values[sample_var.uid] = 0.3

    # For t < start_time (0.1 < 0.2), sine.y = offset = 0.5, so y = 0.3 + 0.5 = 0.8.
    values[time_uid] = 0.1
    solved_before: dict[int, float] = _evaluate_algebraic(block, values)
    assert solved_before[block.out_vars[0].uid] == pytest.approx(0.8)

    # At t = 0.45, t - start_time = 0.25 -> sin(2*pi*1*0.25) = 1.0 -> y = 0.3 + 0.5 + 2.0 = 2.8.
    values[time_uid] = 0.45
    solved_after: dict[int, float] = _evaluate_algebraic(block, values)
    assert solved_after[block.out_vars[0].uid] == pytest.approx(2.8)


def test_sine_noise_injection_gaussian_distribution() -> None:
    """Box-Muller source expression produces N(active_mu, active_sigma^2) draws."""
    np.random.seed(42)
    block: Block = build_sine_noise_injection_template(
        VarFactory(), active_mu=0.25, active_sigma=0.1
    ).block
    values: dict[int, float] = initialized_values(block)
    logic: PeriodicSampleLogic = block.procedural_logic[0]
    assert isinstance(logic, PeriodicSampleLogic)
    samples: np.ndarray = np.asarray(
        [float(logic.source_expr.eval_uid(values)) for _ in range(2000)],
        dtype=np.float64,
    )
    assert np.mean(samples) == pytest.approx(0.25, abs=0.015)
    assert np.std(samples) == pytest.approx(0.1, abs=0.015)
