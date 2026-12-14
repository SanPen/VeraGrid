# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PSAT TCSC RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.tcsc import (
    TcscControlType,
    build_tcsc_template,
    initial_firing_angle,
    susceptance,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_tcsc(
    block: Block,
    values: dict[int, float],
    states: np.ndarray,
    vmf: float,
    vaf: float,
    vmt: float,
    vat: float,
    vs_pod: float,
) -> tuple[np.ndarray, dict[int, float]]:
    """Evaluate TCSC state derivatives and algebraic variables.

    :param block: TCSC symbolic block.
    :param values: Base parameter and equilibrium bindings.
    :param states: Ordered continuous-state values.
    :param vmf: From-bus voltage magnitude in pu.
    :param vaf: From-bus voltage angle in radians.
    :param vmt: To-bus voltage magnitude in pu.
    :param vat: To-bus voltage angle in radians.
    :param vs_pod: Supplementary POD input in pu.
    :return: Tuple ``(derivatives, bindings)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vmf
    bindings[block.in_vars[1].uid] = vaf
    bindings[block.in_vars[2].uid] = vmt
    bindings[block.in_vars[3].uid] = vat
    bindings[block.in_vars[4].uid] = vs_pod
    for variable, value in zip(block.state_vars, states):
        bindings[variable.uid] = float(value)
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivatives: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs], dtype=float)
    return derivatives, bindings


def test_tcsc_initial_firing_angle_matches_susceptance() -> None:
    """Initial firing angle search reproduces the target series susceptance."""
    for x_tcsc0 in (0.0, 0.02):
        xl_line: float = 0.1
        b0: float = x_tcsc0 / xl_line / (xl_line * (1.0 - x_tcsc0 / xl_line))
        alpha0: float = initial_firing_angle(b0=b0, x_l=0.2, x_c=0.1, tol=1e-5)
        b_calc, _ = susceptance(alpha0, 0.2, 0.1)
        assert b_calc == pytest.approx(b0, abs=1e-5)


@pytest.mark.parametrize("ctrl_mode", (TcscControlType.ALPHA, TcscControlType.XTCSC))
def test_tcsc_equilibrium(ctrl_mode: TcscControlType) -> None:
    """TCSC initializes at exact equilibrium with Pf=pref and Pt=-pref."""
    pref: float = 0.080101913348342
    xl_line: float = 0.1
    templ: RmsModelTemplate = build_tcsc_template(
        VarFactory(), pref=pref, XL=xl_line, ctrl=ctrl_mode, alpha_max=1.0
    )
    assert templ.tpe == DeviceType.LineDevice
    assert VarPowerFlowReferenceType.Vmf in templ.block.external_mapping
    assert VarPowerFlowReferenceType.Pf in templ.block.external_mapping
    assert VarPowerFlowReferenceType.Qt in templ.block.external_mapping

    block: Block = templ.block
    values: dict[int, float] = initialized_values(block)
    # With xTCSC0=0, b0=0, G=0, B=0: Pf = (1/XL)*sin(Vaf - Vat) = pref.
    vaf_eq: float = math.asin(pref * xl_line)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars], dtype=float)
    derivs, bindings = _evaluate_tcsc(block, values, states, 1.0, vaf_eq, 1.0, 0.0, 0.0)

    assert len(block.state_vars) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose(derivs, 0.0, atol=1e-9)
    np.testing.assert_allclose([eq.eval_uid(bindings) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert bindings[block.out_vars[0].uid] == pytest.approx(pref, abs=1e-6)
    assert bindings[block.out_vars[2].uid] == pytest.approx(-pref, abs=1e-6)


def test_tcsc_reactance_mode_branch_flow_and_limits() -> None:
    """In XTCSC mode, Pf equals sin(delta)/(X - x1) and x1 is clipped with anti-windup."""
    pref: float = 0.5
    xl_line: float = 0.2
    x_comp: float = 0.04
    block: Block = build_tcsc_template(
        VarFactory(),
        pref=pref,
        XL=xl_line,
        ctrl=TcscControlType.XTCSC,
        xTCSC_min=-0.05,
        xTCSC_max=0.05,
        xTCSC0=x_comp,
    ).block
    values: dict[int, float] = initialized_values(block)
    # Equilibrium angle for X_eff = 0.2 - 0.04 = 0.16
    vaf_eq: float = math.asin(pref * (xl_line - x_comp))
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars], dtype=float)
    derivs, bindings = _evaluate_tcsc(block, values, states, 1.0, vaf_eq, 1.0, 0.0, 0.0)
    np.testing.assert_allclose(derivs, 0.0, atol=1e-12)
    assert bindings[block.out_vars[0].uid] == pytest.approx(pref, abs=1e-12)

    # At upper limit x1 = 0.05, positive Vs_pod pushes outward -> x1_state derivative == 0
    at_max_states: np.ndarray = np.array([states[0], 0.05])
    deriv_out, _ = _evaluate_tcsc(block, values, at_max_states, 1.0, vaf_eq, 1.0, 0.0, 1.0)
    assert deriv_out[1] == pytest.approx(0.0, abs=1e-12)

    # Negative Vs_pod pulls inward -> x1_state derivative < 0
    deriv_in, _ = _evaluate_tcsc(block, values, at_max_states, 1.0, vaf_eq, 1.0, 0.0, -1.0)
    assert deriv_in[1] < 0.0


def test_tcsc_zero_time_constant() -> None:
    """Zero Tr reduces the regulator lag to an algebraic path leaving only PIState."""
    block: Block = build_tcsc_template(VarFactory(), Tr=0.0, ctrl=TcscControlType.XTCSC).block
    assert len(block.state_vars) == 1
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars], dtype=float)
    vaf_eq: float = math.asin(0.080101913348342 * 0.1)
    derivs, _ = _evaluate_tcsc(block, values, states, 1.0, vaf_eq, 1.0, 0.0, 0.0)
    np.testing.assert_allclose(derivs, 0.0, atol=1e-12)
