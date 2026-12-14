# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the WECC PVD1 PQPriority template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_pq_priority import (
    build_pvd1_pq_priority_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_pq(block: Block, values: dict[int, float], ip_in: float, iq_in: float) -> tuple[float, float]:
    """Evaluate (Ipcmd, Iqcmd) for given (Ip, Iq) inputs."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = ip_in
    bindings[block.in_vars[1].uid] = iq_in
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_pvd1_pq_priority_equilibrium() -> None:
    """PQPriority initializes with zero algebraic residuals."""
    block: Block = build_pvd1_pq_priority_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.8)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0)


def test_pvd1_pq_priority_p_and_q_modes() -> None:
    """Verify P-priority and Q-priority saturation behavior."""
    i_max: float = 1.1
    # P priority: Ip=1.0 -> Ipcmd=1.0, Iq limited to +/-(1.1^2 - 1.0^2) = +/-0.21.
    block_p: Block = build_pvd1_pq_priority_template(VarFactory(), pq_flag=True, i_max=i_max).block
    vals_p: dict[int, float] = initialized_values(block_p)
    ip_cmd, iq_cmd = _evaluate_pq(block_p, vals_p, 1.0, 0.8)
    assert ip_cmd == pytest.approx(1.0)
    assert iq_cmd == pytest.approx(i_max ** 2 - 1.0 ** 2)

    # Q priority: Iq=-1.0 -> Iqcmd=-1.0, Ip limited to [0, 1.1^2 - 1.0^2] = [0, 0.21].
    block_q: Block = build_pvd1_pq_priority_template(VarFactory(), pq_flag=False, i_max=i_max).block
    vals_q: dict[int, float] = initialized_values(block_q)
    ip_cmd_q, iq_cmd_q = _evaluate_pq(block_q, vals_q, 0.8, -1.0)
    assert iq_cmd_q == pytest.approx(-1.0)
    assert ip_cmd_q == pytest.approx(i_max ** 2 - 1.0 ** 2)
