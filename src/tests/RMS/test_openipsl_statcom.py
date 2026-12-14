# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PSAT STATCOM RMS template."""
from __future__ import annotations

import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.statcom import build_statcom_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_statcom(
    block: Block,
    values: dict[int, float],
    states: np.ndarray,
    vm_val: float,
    v_pod_val: float,
) -> tuple[np.ndarray, float, float, float]:
    """Evaluate STATCOM state derivatives and outputs at a given operating point.

    :param block: STATCOM symbolic block.
    :param values: Base parameter and equilibrium bindings.
    :param states: Ordered continuous-state values.
    :param vm_val: Bus voltage magnitude in pu.
    :param v_pod_val: Supplementary POD input in pu.
    :return: Tuple ``(derivatives, P, Q, i_SH)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vm_val
    bindings[block.in_vars[1].uid] = 0.0
    bindings[block.in_vars[2].uid] = v_pod_val
    for variable, value in zip(block.state_vars, states):
        bindings[variable.uid] = float(value)
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivatives: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs], dtype=float)
    p_val: float = bindings[block.out_vars[0].uid]
    q_val: float = bindings[block.out_vars[1].uid]
    i_sh_val: float = bindings[block.algebraic_vars[0].uid]
    return derivatives, p_val, q_val, i_sh_val


@pytest.mark.parametrize("q0_mvar,v0", [(0.0, 1.0), (25.0, 1.02), (-5.0, 0.98)])
def test_statcom_equilibrium(q0_mvar: float, v0: float) -> None:
    """STATCOM initializes at exact equilibrium with P=0 and Q=Q_0/S_b."""
    s_b: float = 100e6
    q_0: float = q0_mvar * 1e6
    templ: RmsModelTemplate = build_statcom_template(VarFactory(), S_b=s_b, Q_0=q_0, v_0=v0)
    assert templ.tpe == DeviceType.ShuntDevice
    assert VarPowerFlowReferenceType.Vm in templ.block.external_mapping
    assert VarPowerFlowReferenceType.Q in templ.block.external_mapping

    block: Block = templ.block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[0].uid] = v0
    values[block.in_vars[1].uid] = 0.0

    assert len(block.state_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(q_0 / s_b, abs=1e-12)


@pytest.mark.parametrize("frequency", (0.1, 1.0, 5.0))
def test_statcom_linearized_response(frequency: float) -> None:
    """Small-signal transfer from v_POD to Q matches v_0 * Kr / (1 + s*Tr)."""
    kr: float = 0.25
    tr: float = 0.02
    v0: float = 1.03
    block: Block = build_statcom_template(VarFactory(), Kr=kr, Tr=tr, v_0=v0).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[0].uid] = v0
    values[block.in_vars[1].uid] = 0.0
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars], dtype=float)

    step: float = 1e-6
    n_states: int = states.size
    a_mat: np.ndarray = np.zeros((n_states, n_states))
    c_vec: np.ndarray = np.zeros(n_states)
    for col in range(n_states):
        pert: np.ndarray = np.zeros(n_states)
        pert[col] = step
        d_plus, _, q_plus, _ = _evaluate_statcom(block, values, states + pert, v0, 0.0)
        d_minus, _, q_minus, _ = _evaluate_statcom(block, values, states - pert, v0, 0.0)
        a_mat[:, col] = (d_plus - d_minus) / (2.0 * step)
        c_vec[col] = (q_plus - q_minus) / (2.0 * step)

    d_plus, _, q_plus, _ = _evaluate_statcom(block, values, states, v0, step)
    d_minus, _, q_minus, _ = _evaluate_statcom(block, values, states, v0, -step)
    b_vec: np.ndarray = (d_plus - d_minus) / (2.0 * step)
    d_val: float = (q_plus - q_minus) / (2.0 * step)

    s: complex = 2j * np.pi * frequency
    tf: complex = complex((c_vec @ np.linalg.solve(s * np.eye(n_states) - a_mat, b_vec) + d_val).item())
    expected: complex = v0 * kr / (1.0 + s * tr)
    assert tf == pytest.approx(expected, rel=1e-6, abs=1e-9)


def test_statcom_current_limits_and_anti_windup() -> None:
    """Base-converted current limits clamp Q and block outward state motion."""
    block: Block = build_statcom_template(
        VarFactory(), S_b=100e6, V_b=400e3, Sn=200e6, Vn=400e3, i_Max=0.5, i_Min=-0.2
    ).block
    # Sn/S_b = 2, Vn/V_b = 1 -> i_max_sys = 1.0, i_min_sys = -0.4
    values: dict[int, float] = initialized_values(block)

    # At upper limit i_max_sys = 1.0, positive v_POD pushes outward -> derivative == 0
    deriv_out, _, q_max, i_max = _evaluate_statcom(block, values, np.array([1.0]), 1.0, 15.0)
    assert deriv_out[0] == pytest.approx(0.0, abs=1e-12)
    assert i_max == pytest.approx(1.0)
    assert q_max == pytest.approx(1.0)

    # At upper limit i_max_sys = 1.0, negative v_POD pulls inward -> derivative < 0
    deriv_in, _, _, _ = _evaluate_statcom(block, values, np.array([1.0]), 1.0, -5.0)
    assert deriv_in[0] < 0.0

    # At lower limit i_min_sys = -0.4, negative v_POD pushes outward -> derivative == 0
    deriv_low, _, q_min, i_min = _evaluate_statcom(block, values, np.array([-0.4]), 1.0, -5.0)
    assert deriv_low[0] == pytest.approx(0.0, abs=1e-12)
    assert i_min == pytest.approx(-0.4)
    assert q_min == pytest.approx(-0.4)


def test_statcom_zero_time_constant() -> None:
    """Zero Tr reduces the regulator lag to an algebraic saturated gain."""
    block: Block = build_statcom_template(VarFactory(), Kr=2.0, Tr=0.0, i_Max=0.5, i_Min=-0.2).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    _, _, q_high, _ = _evaluate_statcom(block, values, np.array([]), 1.0, 1.0)
    _, _, q_low, _ = _evaluate_statcom(block, values, np.array([]), 1.0, -1.0)
    assert q_high == pytest.approx(0.5)
    assert q_low == pytest.approx(-0.2)
