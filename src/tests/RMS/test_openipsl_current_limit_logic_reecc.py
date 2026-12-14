# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for CurrentLimitLogicREECC."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.current_limit_logic_reecc import (
    build_current_limit_logic_reecc_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_algebraic(
    block: Block,
    values: dict[int, float],
    vdl1: float,
    pqflag: float,
    vdl2: float,
    iqcmd: float,
    ipcmd: float,
) -> tuple[float, float, float, float]:
    """Evaluate all algebraic equations for supplied inputs.

    :param block: CurrentLimitLogicREECC block.
    :param values: Parameter bindings.
    :param vdl1: VDL1_out input.
    :param pqflag: Priority flag (0.0 for Q priority, 1.0 for P priority).
    :param vdl2: VDL2_out input.
    :param iqcmd: Reactive current command.
    :param ipcmd: Active current command.
    :return: Tuple (Iqmax, Iqmin, Ipmax, Ipmin).
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vdl1
    bindings[block.in_vars[1].uid] = pqflag
    bindings[block.in_vars[2].uid] = vdl2
    bindings[block.in_vars[3].uid] = iqcmd
    bindings[block.in_vars[4].uid] = ipcmd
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


def test_current_limit_logic_reecc_equilibrium() -> None:
    """Default template builds cleanly and initializes with zero residuals."""
    block: Block = build_current_limit_logic_reecc_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize(
    'pqflag,iqcmd,ipcmd,vdl1,vdl2,expected',
    (
        # Q priority inside circle: Ipmin = -Ipmax = -0.8
        (0.0, 0.6, 0.2, 1.2, 0.9, (1.0, -1.0, 0.8, -0.8)),
        # Q priority with VDL2 tighter than circular remainder
        (0.0, 0.6, 0.2, 0.9, 0.5, (0.9, -0.9, 0.5, -0.5)),
        # P priority inside circle: Iqmax = 0.6, Ipmin = -Ipmax = -1.0
        (1.0, 0.1, 0.8, 0.7, 1.1, (0.6, -0.6, 1.0, -1.0)),
        # P priority beyond Imax: Iqmax clamps to 0.0
        (1.0, 0.1, 1.2, 0.7, 0.9, (0.0, 0.0, 0.9, -0.9)),
    ),
)
def test_current_limit_logic_reecc_limits(
    pqflag: float,
    iqcmd: float,
    ipcmd: float,
    vdl1: float,
    vdl2: float,
    expected: tuple[float, float, float, float],
) -> None:
    """Verify circular, VDL, and symmetric bidirectional Ipmin limits."""
    block: Block = build_current_limit_logic_reecc_template(VarFactory(), Imax=1.0).block
    values: dict[int, float] = initialized_values(block)
    result: tuple[float, float, float, float] = _evaluate_algebraic(
        block, values, vdl1, pqflag, vdl2, iqcmd, ipcmd
    )
    np.testing.assert_allclose(result, expected, atol=1e-12)
