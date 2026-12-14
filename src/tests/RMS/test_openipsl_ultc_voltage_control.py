# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL PSAT ULTC_VoltageControl RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.ultc_voltage_control import (
    build_ultc_voltage_control_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType


def _eval_ultc_with_inputs(
    block: Block,
    vmf: float,
    vaf: float,
    vmt: float,
    vat: float,
) -> dict[int, float]:
    """Initialize all variables of the ULTC block for given terminal voltages.

    :param block: Symbolic DAE block of the ULTC transformer.
    :param vmf: Sending-end voltage magnitude in p.u.
    :param vaf: Sending-end voltage angle in rad.
    :param vmt: Receiving-end voltage magnitude in p.u.
    :param vat: Receiving-end voltage angle in rad.
    :return: Dictionary mapping variable UIDs to evaluated values.
    """
    values: dict[int, float] = dict()
    for var, const in block.parameters.items():
        values[var.uid] = const.eval_uid(values)

    values[block.in_vars[0].uid] = vmf
    values[block.in_vars[1].uid] = vaf
    values[block.in_vars[2].uid] = vmt
    values[block.in_vars[3].uid] = vat

    for iteration in range(len(block.init_eqs) + 1):
        for var, expr in block.init_eqs.items():
            if var.uid not in values and all(item.uid in values for item in expr.get_vars()):
                values[var.uid] = expr.eval_uid(values)
            else:
                pass

    return values


def test_ultc_defaults_and_equilibrium() -> None:
    """At Vmt == vref + (H / K) * m0, state derivative and algebraic residuals are zero.

    :return: None.
    """
    templ = build_ultc_voltage_control_template(VarFactory())
    assert templ.tpe == DeviceType.Transformer2WDevice
    block: Block = templ.block

    # Default vref = 1.0, H = 0.001, K = 0.10, m0 = 0.98 -> equilibrium Vmt = 1.0098.
    vmt_eq: float = 1.0 + (0.001 / 0.10) * 0.98
    values: dict[int, float] = _eval_ultc_with_inputs(block, 1.0, 0.05, vmt_eq, 0.0)

    alg_res: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    state_der: list[float] = [eq.eval_uid(values) for eq in block.state_eqs]
    np.testing.assert_allclose(alg_res, 0.0, atol=1e-12)
    np.testing.assert_allclose(state_der, 0.0, atol=1e-12)


def test_ultc_tap_dynamics_and_clamping() -> None:
    """Verify tap derivative law and upper/lower clamping at m_max and m_min.

    :return: None.
    """
    templ = build_ultc_voltage_control_template(
        VarFactory(),
        m0=0.979,
        m_max=0.98,
        m_min=0.9785,
        H=0.001,
        K=0.10,
    )
    block: Block = templ.block
    # Inside limits: der(m) = -H * m + K * (Vmt - vref).
    vmt_test: float = 1.05
    values: dict[int, float] = _eval_ultc_with_inputs(block, 1.0, 0.0, vmt_test, 0.0)
    expected_dm: float = -0.001 * 0.979 + 0.10 * (vmt_test - 1.0)
    assert block.state_eqs[0].eval_uid(values) == pytest.approx(expected_dm, rel=1e-10, abs=1e-12)

    # Upper clamp: m > m_max and dm_unlim > 0 -> der(m) == 0.
    templ_up = build_ultc_voltage_control_template(
        VarFactory(),
        m0=0.985,
        m_max=0.98,
        m_min=0.9785,
    )
    vals_up: dict[int, float] = _eval_ultc_with_inputs(templ_up.block, 1.0, 0.0, 1.05, 0.0)
    assert templ_up.block.state_eqs[0].eval_uid(vals_up) == pytest.approx(0.0, abs=1e-12)

    # Lower clamp: m < m_min and dm_unlim < 0 -> der(m) == 0.
    templ_low = build_ultc_voltage_control_template(
        VarFactory(),
        m0=0.975,
        m_max=0.98,
        m_min=0.9785,
    )
    vals_low: dict[int, float] = _eval_ultc_with_inputs(templ_low.block, 1.0, 0.0, 0.95, 0.0)
    assert templ_low.block.state_eqs[0].eval_uid(vals_low) == pytest.approx(0.0, abs=1e-12)
