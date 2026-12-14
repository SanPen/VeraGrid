# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Wind.PSSE.WT3G.WT3G1 template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt3g1 import build_wt3g1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_wt3g1(
        block: Block,
        values: dict[int, float],
        vm: float,
        va: float,
        eqcmd: float,
        ipcmd: float,
) -> tuple[np.ndarray, dict[int, float]]:
    """Evaluate WT3G1 algebraic equations and state derivatives for supplied inputs.

    :param block: Compiled WT3G1 block.
    :param values: Initialized parameter and state bindings.
    :param vm: Terminal voltage magnitude in p.u.
    :param va: Terminal voltage angle in rad.
    :param eqcmd: Reactive voltage command in p.u.
    :param ipcmd: Active current command in p.u.
    :return: Tuple of state derivatives array and updated bindings dictionary.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vm
    bindings[block.in_vars[1].uid] = va
    bindings[block.in_vars[2].uid] = eqcmd
    bindings[block.in_vars[3].uid] = ipcmd
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivatives: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs])
    return derivatives, bindings


def test_wt3g1_defaults_and_equilibrium() -> None:
    """Default WT3G1 builds as a generator device and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_wt3g1_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.GeneratorDevice
    assert len(block.state_vars) == len(block.state_eqs) == len(block.diff_vars) == 4
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_wt3g1_power_flow_consistency() -> None:
    """Non-trivial power-flow operating point initializes P, Q, V, delta, and commands consistently.

    :return: None.
    """
    template: RmsModelTemplate = build_wt3g1_template(
        VarFactory(),
        X_eq=0.8,
        M_b=80.0,
        S_b=100.0,
        P_0=60.0,
        Q_0=-20.0,
        v_0=1.05,
        angle_0=0.25,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    p_sys_var: Var = block.external_mapping[VarPowerFlowReferenceType.P]
    q_sys_var: Var = block.external_mapping[VarPowerFlowReferenceType.Q]
    assert values[p_sys_var.uid] == pytest.approx(0.60, abs=1e-12)
    assert values[q_sys_var.uid] == pytest.approx(-0.20, abs=1e-12)

    # out_vars: (p_sys, q_sys, p_mach, q_mach, vt, iterm, ix, iy, delta, ipcmd0, eqcmd0)
    assert values[block.out_vars[2].uid] == pytest.approx(60.0 / 80.0, abs=1e-12)
    assert values[block.out_vars[3].uid] == pytest.approx(-20.0 / 80.0, abs=1e-12)
    assert values[block.out_vars[4].uid] == pytest.approx(1.05, abs=1e-12)
    assert values[block.out_vars[8].uid] == pytest.approx(0.25, abs=1e-12)
    assert values[block.out_vars[6].uid] == pytest.approx(values[block.out_vars[9].uid], abs=1e-12)
    assert values[block.out_vars[7].uid] == pytest.approx(-values[block.out_vars[10].uid] / 0.8, abs=1e-12)


def test_wt3g1_command_lags_and_pll_clipping() -> None:
    """Command lags follow 0.02 s time constant and PLL frequency deviation clips at P_llmax.

    :return: None.
    """
    fn: float = 60.0
    p_llmax: float = 0.05
    block: Block = build_wt3g1_template(
        VarFactory(), X_eq=0.8, K_pll=50.0, K_ipll=10.0, P_llmax=p_llmax, fn=fn,
        P_0=50.0, Q_0=0.0, v_0=1.0, angle_0=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)

    eqcmd0: float = values[block.in_vars[2].uid]
    ipcmd0: float = values[block.in_vars[3].uid]

    # Step Eqcmd by +0.1 and Ipcmd by +0.2; derivatives should be +0.1/0.02 and +0.2/0.02.
    derivs, _ = _evaluate_wt3g1(block, values, vm=1.0, va=0.0, eqcmd=eqcmd0 + 0.1, ipcmd=ipcmd0 + 0.2)
    assert derivs[0] == pytest.approx(0.1 / 0.02, rel=1e-12)
    assert derivs[1] == pytest.approx(0.2 / 0.02, rel=1e-12)
    assert derivs[2] == pytest.approx(0.0, abs=1e-12)
    assert derivs[3] == pytest.approx(0.0, abs=1e-12)

    # Large terminal voltage phase jump (+0.5 rad) saturates PLL frequency deviation at P_llmax.
    derivs_pll, _ = _evaluate_wt3g1(block, values, vm=1.0, va=0.5, eqcmd=eqcmd0, ipcmd=ipcmd0)
    wbase: float = 2.0 * math.pi * fn
    assert derivs_pll[3] == pytest.approx(wbase * p_llmax, rel=1e-12)
