# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL WindGenerator wind speed signal model."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wind_generator import (
    WindGeneratorType,
    build_wind_generator_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_vw_at_time(block: Block, values: dict[int, float], t: float) -> float:
    """Evaluate the WindGenerator output ``Vw`` at simulation time ``t``.

    :param block: Built WindGenerator symbolic block.
    :param values: Initialized parameter and variable bindings.
    :param t: Simulation time in seconds.
    :return: Wind speed ``Vw`` in m/s.
    """
    bindings: dict[int, float] = dict(values)
    for eq in block.algebraic_eqs:
        for var in eq.get_vars():
            if var.name == 'glob_time':
                bindings[var.uid] = t
            else:
                pass
    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and eq.op == '-' and isinstance(eq.left, Var)
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_wind_generator_constant_default() -> None:
    """Default WindGenerator (typ=1) initializes at v0 and stays constant."""
    block: Block = build_wind_generator_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == 0
    assert len(block.in_vars) == 0
    assert len(block.out_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(14.0)

    for t in (0.0, 5.0, 7.5, 12.0):
        assert _eval_vw_at_time(block, values, t) == pytest.approx(14.0)


@pytest.mark.parametrize('t,expected', (
    (0.0, 14.0),
    (5.0, 14.0),
    (6.25, 12.0),
    (7.5, 10.0),
    (8.75, 12.0),
    (10.0, 14.0),
    (12.0, 14.0),
))
def test_wind_generator_gust_profile(t: float, expected: float) -> None:
    """Gust mode (typ=2) reproduces the cosine wind gust over (tstart, tstop)."""
    block: Block = build_wind_generator_template(
        VarFactory(),
        tstart=5.0,
        tstop=10.0,
        v0=14.0,
        wmag=-4.0,
        typ=2,
    ).block
    values: dict[int, float] = initialized_values(block)
    bindings_t0: dict[int, float] = dict(values)
    for eq in block.algebraic_eqs:
        for var in eq.get_vars():
            if var.name == 'glob_time':
                bindings_t0[var.uid] = 0.0
            else:
                pass
    np.testing.assert_allclose([eq.eval_uid(bindings_t0) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert _eval_vw_at_time(block, values, t) == pytest.approx(expected, rel=1e-12, abs=1e-12)


def test_wind_generator_gust_active_at_t0_equilibrium() -> None:
    """Gust mode initializes consistently when t=0 lies inside (tstart, tstop)."""
    block: Block = build_wind_generator_template(
        VarFactory(),
        tstart=-2.0,
        tstop=2.0,
        v0=14.0,
        wmag=-4.0,
        typ=WindGeneratorType.GUST,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert values[block.out_vars[0].uid] == pytest.approx(10.0, rel=1e-12)
    assert _eval_vw_at_time(block, values, 0.0) == pytest.approx(10.0, rel=1e-12)


@pytest.mark.parametrize('t,expected', (
    (7.5, 25.0),
    (6.5, 14.0),
    (5.5, 14.0 + 11.0 * (1.0 - 4.0) * math.exp(-2.0)),
    (0.0, 14.0 + 11.0 * (1.0 - 56.25) * math.exp(-28.125)),
))
def test_wind_generator_mexican_hat_profile(t: float, expected: float) -> None:
    """Mexican Hat mode (typ=3) matches the analytical wavelet formula."""
    block: Block = build_wind_generator_template(
        VarFactory(),
        tstart=5.0,
        tstop=10.0,
        v0=14.0,
        vmax=25.0,
        sigma=1.0,
        typ=WindGeneratorType.MEXICAN_HAT,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert values[block.out_vars[0].uid] == pytest.approx(
        14.0 + 11.0 * (1.0 - 56.25) * math.exp(-28.125),
        rel=1e-12,
        abs=1e-12,
    )
    assert _eval_vw_at_time(block, values, t) == pytest.approx(expected, rel=1e-12, abs=1e-12)


def test_wind_generator_validation() -> None:
    """Invalid selector, gust window, shape factor, or nonfinite inputs raise ValueError."""
    with pytest.raises(ValueError):
        build_wind_generator_template(VarFactory(), typ=99)
    with pytest.raises(ValueError):
        build_wind_generator_template(VarFactory(), tstart=10.0, tstop=5.0, typ=WindGeneratorType.GUST)
    with pytest.raises(ValueError):
        build_wind_generator_template(VarFactory(), sigma=0.0, typ=WindGeneratorType.MEXICAN_HAT)
    with pytest.raises(ValueError):
        build_wind_generator_template(VarFactory(), v0=float('nan'))
