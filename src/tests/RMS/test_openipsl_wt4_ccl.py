# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Wind.PSSE.Submodels.CCL template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt4_ccl import build_wt4_ccl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_ccl(
        block: Block,
        values: dict[int, float],
        ip_cmd: float,
        iq_cmd: float,
        vt: float,
) -> tuple[float, float, float]:
    """Evaluate CCL algebraic outputs for given command and voltage inputs.

    :param block: Compiled CCL block.
    :param values: Parameter and initialization bindings.
    :param ip_cmd: Active current command in per unit.
    :param iq_cmd: Reactive current command in per unit.
    :param vt: Terminal voltage magnitude in per unit.
    :return: Tuple of ``(IQmin, IQmax, IPmax)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = ip_cmd
    bindings[block.in_vars[1].uid] = iq_cmd
    bindings[block.in_vars[2].uid] = vt
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return (
        bindings[block.out_vars[0].uid],
        bindings[block.out_vars[1].uid],
        bindings[block.out_vars[2].uid],
    )


@pytest.mark.parametrize('pqflag', (False, True))
def test_wt4_ccl_equilibrium(pqflag: bool) -> None:
    """Initialized operating point satisfies all algebraic and state residuals.

    :param pqflag: Priority flag to test both Q-priority and P-priority modes.
    :return: None.
    """
    block: Block = build_wt4_ccl_template(VarFactory(), pqflag=pqflag).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_wt4_ccl_q_priority_limits() -> None:
    """In Q-priority mode, IQmax is bounded by Iqhl/Iqmax(Vt)/ImaxTD and IPmax by remaining capacity.

    :return: None.
    """
    block: Block = build_wt4_ccl_template(
        VarFactory(), Qmax=0.6, pqflag=False, ImaxTD=1.5, Iphl=1.1, Iqhl=0.8,
    ).block
    values: dict[int, float] = initialized_values(block)

    # At Vt=1.0, Iqmax = Qmax = 0.6 < Iqhl=0.8 < ImaxTD=1.5 -> IQmax = 0.6, IQmin = -0.6.
    # At IqCMD=0.9, Available_remain2 = sqrt(1.5^2 - 0.9^2) = 1.2 > Iphl=1.1 -> IPmax = 1.1.
    iq_min, iq_max, ip_max = _evaluate_ccl(block, values, ip_cmd=0.5, iq_cmd=0.9, vt=1.0)
    assert iq_max == pytest.approx(0.6)
    assert iq_min == pytest.approx(-0.6)
    assert ip_max == pytest.approx(1.1)

    # At IqCMD=1.2, Available_remain2 = sqrt(1.5^2 - 1.2^2) = 0.9 < Iphl=1.1 -> IPmax = 0.9.
    # At Vt=0.5, Iqmax = (0.6 - 1.6)*(0.5 - 1.0) + 0.6 = 1.1 > Iqhl=0.8 -> IQmax = 0.8.
    iq_min_2, iq_max_2, ip_max_2 = _evaluate_ccl(block, values, ip_cmd=0.5, iq_cmd=1.2, vt=0.5)
    assert iq_max_2 == pytest.approx(0.8)
    assert iq_min_2 == pytest.approx(-0.8)
    assert ip_max_2 == pytest.approx(0.9)


def test_wt4_ccl_p_priority_limits() -> None:
    """In P-priority mode, IPmax is bounded by min(Iphl, ImaxTD) and IQmax by remaining capacity.

    :return: None.
    """
    block: Block = build_wt4_ccl_template(
        VarFactory(), Qmax=0.8, pqflag=True, ImaxTD=1.5, Iphl=1.1, Iqhl=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)

    # At IpCMD=1.2, Available_remain1 = sqrt(1.5^2 - 1.2^2) = 0.9.
    # At Vt=1.0, Iqmax = 0.8 < 0.9 and < Iqhl=1.0 -> IQmax = 0.8, IPmax = min(1.1, 1.5) = 1.1.
    iq_min, iq_max, ip_max = _evaluate_ccl(block, values, ip_cmd=1.2, iq_cmd=0.2, vt=1.0)
    assert iq_max == pytest.approx(0.8)
    assert iq_min == pytest.approx(-0.8)
    assert ip_max == pytest.approx(1.1)

    # At IpCMD=1.4, Available_remain1 = sqrt(1.5^2 - 1.4^2) = sqrt(0.29).
    iq_min_2, iq_max_2, ip_max_2 = _evaluate_ccl(block, values, ip_cmd=1.4, iq_cmd=0.2, vt=1.0)
    expected_q: float = math.sqrt(1.5 ** 2 - 1.4 ** 2)
    assert iq_max_2 == pytest.approx(expected_q)
    assert iq_min_2 == pytest.approx(-expected_q)
    assert ip_max_2 == pytest.approx(1.1)
