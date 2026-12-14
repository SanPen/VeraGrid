# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 PFdrpScheme template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp_scheme import (
    build_regfma1_p_fdrp_scheme_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def _swap_in_out_for_linearization(block: Block, in_idx: int, out_idx: int) -> None:
    """Reorder block input/output lists so linearized_response probes desired ports.

    :param block: Symbolic block under test.
    :param in_idx: Index of the input port to move to position 0.
    :param out_idx: Index of the output port to move to position 0.
    :return: None.
    """
    block.in_vars[0], block.in_vars[in_idx] = block.in_vars[in_idx], block.in_vars[0]
    block.out_vars[0], block.out_vars[out_idx] = block.out_vars[out_idx], block.out_vars[0]


def test_p_fdrp_scheme_equilibrium() -> None:
    """Default template builds and satisfies equilibrium at initialization.

    :return: None.
    """
    f0: float = 50.0
    block: Block = build_regfma1_p_fdrp_scheme_template(VarFactory(), f0=f0).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 2
    assert len(block.diff_vars) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert values[block.out_vars[0].uid] == pytest.approx(2.0 * math.pi * f0, rel=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.out_vars[2].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.out_vars[3].uid] == pytest.approx(0.0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 5.0))
def test_p_fdrp_scheme_frequency_response(frequency: float) -> None:
    """Linearized transfer from Pmeas to delta_droop matches -mp*omega0/(s*(1+s*Tr)).

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    f0: float = 60.0
    mp: float = 0.02
    tr: float = 0.05
    omega0: float = 2.0 * math.pi * f0
    block: Block = build_regfma1_p_fdrp_scheme_template(
        VarFactory(),
        f0=f0,
        mp=mp,
        Tr=tr,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Probe Pmeas (in_vars[2]) -> delta_droop (out_vars[2]).
    _swap_in_out_for_linearization(block, 2, 2)
    s: complex = 2j * np.pi * frequency
    expected: complex = -mp * omega0 / (s * (1.0 + s * tr))
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(
        expected,
        rel=1e-5,
        abs=1e-8,
    )


def test_p_fdrp_scheme_zero_tr_algebraic_filter() -> None:
    """Setting Tr=0 reduces the power filter to an algebraic pass-through.

    :return: None.
    """
    block: Block = build_regfma1_p_fdrp_scheme_template(VarFactory(), Tr=0.0).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and eq.op == '-' and isinstance(eq.left, Var)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
