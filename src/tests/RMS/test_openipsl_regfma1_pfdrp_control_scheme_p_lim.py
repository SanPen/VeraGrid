# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 PfdrpControlSchemePLim template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_pfdrp_control_scheme_p_lim import (
    build_regfma1_pfdrp_control_scheme_p_lim_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def test_pfdrp_control_scheme_p_lim_equilibrium() -> None:
    """Default PfdrpControlSchemePLim initializes at equilibrium with zero residuals.

    :return: None.
    """
    block: Block = build_regfma1_pfdrp_control_scheme_p_lim_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(2.0 * np.pi * 50.0, abs=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0, abs=1e-12)


def test_pfdrp_control_scheme_p_lim_droop_and_overload() -> None:
    """Droop responds to Pref step and P limiter activates when Pfilt exceeds Pmax.

    :return: None.
    """
    mp: float = 0.02
    f0: float = 50.0
    p_max: float = 0.9
    kppmax: float = 0.05
    kipmax: float = 0.1
    block: Block = build_regfma1_pfdrp_control_scheme_p_lim_template(
        VarFactory(),
        f0=f0,
        mp=mp,
        Tr=0.0,
        Pmax=p_max,
        Pmin=0.0,
        kppmax=kppmax,
        kipmax=kipmax,
    ).block
    base: dict[int, float] = initialized_values(block)

    # Inside [Pmin, Pmax]: Plim_out = 0, so omega_dev = mp * (Pref - Pmeas).
    step_pref: dict[int, float] = dict(base)
    step_pref[block.in_vars[2].uid] = 0.5  # Pmeas
    step_pref[block.in_vars[3].uid] = 0.7  # Pref
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            step_pref[eq.left.uid] = float(eq.right.eval_uid(step_pref))
    assert step_pref[block.out_vars[1].uid] == pytest.approx(mp * (0.7 - 0.5), rel=1e-12)
    assert step_pref[block.out_vars[0].uid] == pytest.approx(2.0 * np.pi * f0 * (1.0 + mp * (0.7 - 0.5)), rel=1e-12)

    # Above Pmax: Pmeas = 1.1 > Pmax = 0.9, Plim_out = kppmax * (Pmax - Pmeas) < 0.
    overload: dict[int, float] = dict(base)
    overload[block.in_vars[2].uid] = 1.1  # Pmeas
    overload[block.in_vars[3].uid] = 0.9  # Pref
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            overload[eq.left.uid] = float(eq.right.eval_uid(overload))
    expected_plim: float = kppmax * (p_max - 1.1)
    expected_omega_dev: float = mp * (0.9 - 1.1) + expected_plim
    assert overload[block.out_vars[1].uid] == pytest.approx(expected_omega_dev, rel=1e-12)
