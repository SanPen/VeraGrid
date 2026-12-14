# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL IEEEVC voltage regulator current compensator."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.ieeevc import build_ieeevc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values
from tests.RMS.test_native_voltage_compensators import evaluate_measurement


def test_ieeevc_defaults_and_equilibrium() -> None:
    """The default IEEEVC template builds and initializes at zero residual."""
    # Build the template with default parameters (rc=0.0, xc=0.0).
    template: RmsModelTemplate = build_ieeevc_template(VarFactory())
    block: Block = template.block
    assert not block.state_vars
    assert len(block.in_vars) == 4
    assert len(block.out_vars) == 1

    # Evaluate the initialization dictionary and verify equilibrium residuals are zero.
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize('rc', (-0.05, 0.0, 0.08))
@pytest.mark.parametrize('xc', (-0.2, 0.0, 0.15))
@pytest.mark.parametrize('angle', (-0.9, 0.0, 1.2))
def test_ieeevc_complex_compensation_and_rotation_invariance(
    rc: float,
    xc: float,
    angle: float,
) -> None:
    """VCT matches |V_T + (RC + j*XC)*I_T| and is invariant under phasor rotation."""
    # Define an arbitrary terminal voltage and current phasor.
    voltage: complex = 1.03 + 0.12j
    current: complex = 0.45 - 0.25j
    rotation: complex = np.exp(1j * angle)
    rotated_voltage: complex = voltage * rotation
    rotated_current: complex = current * rotation

    # Build and evaluate the IEEEVC block at the rotated phasor inputs.
    block: Block = build_ieeevc_template(VarFactory(), rc=rc, xc=xc).block
    result: tuple[float, ...] = evaluate_measurement(
        block,
        (rotated_voltage.real, rotated_voltage.imag, rotated_current.real, rotated_current.imag),
    )

    # Compare against the exact complex magnitude from OpenIPSL IEEEVC.mo.
    expected: float = abs(voltage + (rc + 1j * xc) * current)
    assert result[0] == pytest.approx(expected, rel=1e-12, abs=1e-12)
