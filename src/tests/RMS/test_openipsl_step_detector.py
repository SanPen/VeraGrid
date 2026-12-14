# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL StepDetector template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.protection_relays.step_detector import build_step_detector_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_step_detector_equilibrium_and_validation() -> None:
    """Default StepDetector initializes at equilibrium and validates Tj."""
    block: Block = build_step_detector_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    with pytest.raises(ValueError):
        build_step_detector_template(VarFactory(), Tj=1e-7)


@pytest.mark.parametrize("frequency", (0.5, 50.0, 500.0))
def test_step_detector_first_order_transfer(frequency: float) -> None:
    """StepDetector reproduces 1 / (1 + s * Tj) across frequencies."""
    tj: float = 2e-4
    block: Block = build_step_detector_template(VarFactory(), Tj=tj).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = 1.0 / (1.0 + s * tj)
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-8)
