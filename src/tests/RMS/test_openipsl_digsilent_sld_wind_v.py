# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT SLDWindV template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_sld_wind_v import (
    build_sld_wind_v_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_sld_wind_v_equilibrium() -> None:
    """At duac=0, the algebraic residual and output are zero."""
    block: Block = build_sld_wind_v_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize(
    "duac,deadband,k_frt,expected",
    (
        (0.25, 0.1, 2.0, 0.3),
        (-0.25, 0.1, 2.0, -0.3),
        (0.05, 0.1, 2.0, -0.05),
        (0.0, 0.0, 2.0, 0.0),
    ),
)
def test_sld_wind_v_characteristic(
    duac: float, deadband: float, k_frt: float, expected: float
) -> None:
    """SLDWindV reproduces K_FRT * (|duac| - Deadband) * duac / max(|duac|, Deadband)."""
    block: Block = build_sld_wind_v_template(
        VarFactory(), deadband=deadband, k_frt=k_frt
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    assert evaluate_controller(block, values, states, duac)[1] == pytest.approx(expected)
