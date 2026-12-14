# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for the OpenIPSL PSAT PSS Type II template."""
from __future__ import annotations

import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_ii import build_pss_type_ii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_pss_type_ii_equilibrium() -> None:
    """Default PSSTypeII template initializes at exact equilibrium with zero output.

    :return: None.
    """
    block: Block = build_pss_type_ii_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.5))
def test_pss_type_ii_frequency_response(frequency: float) -> None:
    """Linearized frequency response matches washout and cascaded lead-lag stages.

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    kw: float = 8.0
    tw: float = 3.0
    t1: float = 0.25
    t2: float = 0.04
    t3: float = 0.4
    t4: float = 0.08
    block: Block = build_pss_type_ii_template(
        VarFactory(),
        vsmax=2.0,
        vsmin=-2.0,
        Kw=kw,
        Tw=tw,
        T1=t1,
        T2=t2,
        T3=t3,
        T4=t4,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (
        kw
        * (tw * s / (1.0 + tw * s))
        * ((1.0 + t1 * s) / (1.0 + t2 * s))
        * ((1.0 + t3 * s) / (1.0 + t4 * s))
    )
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_pss_type_ii_output_limits() -> None:
    """Output clips asymmetrically at vsmin and vsmax for large inputs.

    :return: None.
    """
    block: Block = build_pss_type_ii_template(
        VarFactory(), vsmax=0.06, vsmin=-0.04, Kw=10.0, Tw=5.0, T1=0.0, T2=0.0, T3=0.0, T4=0.0
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    assert evaluate_controller(block, values, states, 1.0)[1] == pytest.approx(0.06)
    assert evaluate_controller(block, values, states, -1.0)[1] == pytest.approx(-0.04)
