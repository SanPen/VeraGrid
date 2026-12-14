# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for CurrentLimitLogicREECB."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reecb import (
    build_current_limit_logic_reecb_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_algebraic(
    block: Block,
    values: dict[int, float],
    iqcmd: float,
    ipcmd: float,
    pqflag: float,
) -> tuple[float, float, float, float]:
    """Evaluate all algebraic equations for supplied inputs.

    :param block: CurrentLimitLogicREECB block.
    :param values: Parameter bindings.
    :param iqcmd: Reactive current command.
    :param ipcmd: Active current command.
    :param pqflag: Priority flag (0.0 for Q priority, 1.0 for P priority).
    :return: Tuple (Iqmin, Iqmax, Ipmin, Ipmax).
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = iqcmd
    bindings[block.in_vars[1].uid] = ipcmd
    bindings[block.in_vars[2].uid] = pqflag
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return (
        bindings[block.out_vars[0].uid],
        bindings[block.out_vars[1].uid],
        bindings[block.out_vars[2].uid],
        bindings[block.out_vars[3].uid],
    )


def test_current_limit_logic_reecb_equilibrium() -> None:
    """Default template builds cleanly and initializes with zero residuals."""
    block: Block = build_current_limit_logic_reecb_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize(
    'pqflag,iqcmd,ipcmd,expected',
    (
        # Q priority: Iqmax = Imax, Ipmax = sqrt(Imax^2 - Iqcmd^2), Ipmin = 0
        (0.0, 0.6, 0.2, (-1.0, 1.0, 0.0, 0.8)),
        # Q priority beyond Imax: Ipmax clamps to 0.0
        (0.0, 1.2, 0.2, (-1.0, 1.0, 0.0, 0.0)),
        # P priority: Ipmax = Imax, Iqmax = sqrt(Imax^2 - Ipcmd^2), Ipmin = 0
        (1.0, 0.2, 0.8, (-0.6, 0.6, 0.0, 1.0)),
        # P priority beyond Imax: Iqmax clamps to 0.0
        (1.0, 0.2, 1.1, (0.0, 0.0, 0.0, 1.0)),
    ),
)
def test_current_limit_logic_reecb_limits(
    pqflag: float,
    iqcmd: float,
    ipcmd: float,
    expected: tuple[float, float, float, float],
) -> None:
    """Verify circular current limits in both Q and P priority modes."""
    block: Block = build_current_limit_logic_reecb_template(VarFactory(), Imax=1.0).block
    values: dict[int, float] = initialized_values(block)
    result: tuple[float, float, float, float] = _evaluate_algebraic(
        block, values, iqcmd, ipcmd, pqflag
    )
    np.testing.assert_allclose(result, expected, atol=1e-12)
