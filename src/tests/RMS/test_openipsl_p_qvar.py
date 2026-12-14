# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL PQvar load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.p_qvar import build_p_qvar_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_pqvar(block: Block, values: dict[int, float], vm: float, t: float) -> tuple[float, float]:
    """Evaluate PQvar algebraic equations at a given voltage magnitude and time.

    :param block: Built PQvar block.
    :param values: Initialized parameter/variable bindings.
    :param vm: Bus voltage magnitude in per unit.
    :param t: Simulation time in seconds.
    :return: Active and reactive power in per unit.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vm
    for eq in block.algebraic_eqs:
        for var in eq.get_vars():
            if var.name == 'glob_time':
                bindings[var.uid] = t
            else:
                pass
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_p_qvar_equilibrium_and_ports() -> None:
    """Default PQvar initializes at equilibrium with LoadDevice ports."""
    template = build_p_qvar_template(VarFactory(), P_0=40e6, Q_0=10e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    p_val, q_val = _eval_pqvar(block, values, 1.0, 0.0)
    assert p_val == pytest.approx(0.4)
    assert q_val == pytest.approx(0.1)


def test_p_qvar_time_windows_and_priority() -> None:
    """Time windows apply dP1/dQ1 and dP2/dQ2 with window 1 taking priority on overlap."""
    block: Block = build_p_qvar_template(
        VarFactory(),
        t_start_1=1.0,
        t_end_1=2.5,
        dP1=20e6,
        dQ1=5e6,
        t_start_2=2.0,
        t_end_2=3.0,
        dP2=-10e6,
        dQ2=-2e6,
        P_0=50e6,
        Q_0=10e6,
        S_b=100e6,
    ).block
    values: dict[int, float] = initialized_values(block)

    assert _eval_pqvar(block, values, 1.0, 0.5) == pytest.approx((0.5, 0.1))
    assert _eval_pqvar(block, values, 1.0, 1.0) == pytest.approx((0.7, 0.15))
    # Overlap at t=2.2: window 1 wins (elseif priority).
    assert _eval_pqvar(block, values, 1.0, 2.2) == pytest.approx((0.7, 0.15))
    # At t=2.5: window 1 ended (< 2.5), window 2 active.
    assert _eval_pqvar(block, values, 1.0, 2.5) == pytest.approx((0.4, 0.08))
    # At t=3.0: window 2 ended (< 3.0), back to base.
    assert _eval_pqvar(block, values, 1.0, 3.0) == pytest.approx((0.5, 0.1))
