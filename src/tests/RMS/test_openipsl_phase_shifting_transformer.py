# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL PSAT PhaseShiftingTransformer RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.phase_shifting_transformer import (
    build_phase_shifting_transformer_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType


def _eval_pst_with_inputs(
    block: Block,
    vmf: float,
    vaf: float,
    vmt: float,
    vat: float,
) -> dict[int, float]:
    """Initialize all variables of the PST block for given terminal voltages.

    :param block: Symbolic DAE block of the PST.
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


def test_phase_shifting_transformer_defaults_and_equilibrium() -> None:
    """At Pf == pref == pmes0, all state derivatives and algebraic residuals vanish.

    :return: None.
    """
    # Choose angle difference such that Pf is close to default pref = 0.01 pu, then match pref/pmes0.
    templ_probe = build_phase_shifting_transformer_template(VarFactory())
    assert templ_probe.tpe == DeviceType.Transformer2WDevice
    probe_vals: dict[int, float] = _eval_pst_with_inputs(templ_probe.block, 1.0, 0.001, 1.0, 0.0)
    pf_eq: float = probe_vals[templ_probe.block.out_vars[0].uid]

    templ = build_phase_shifting_transformer_template(
        VarFactory(),
        pref=pf_eq,
        pmes0=pf_eq,
    )
    block: Block = templ.block
    values: dict[int, float] = _eval_pst_with_inputs(block, 1.0, 0.001, 1.0, 0.0)

    alg_res: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    state_der: list[float] = [eq.eval_uid(values) for eq in block.state_eqs]
    np.testing.assert_allclose(alg_res, 0.0, atol=1e-12)
    np.testing.assert_allclose(state_der, 0.0, atol=1e-12)


def test_phase_shifting_transformer_angle_shift_and_clamping() -> None:
    """Verify phase-shift power flow and upper/lower anti-windup clamping of alpha.

    :return: None.
    """
    alpha0: float = 0.15
    templ = build_phase_shifting_transformer_template(
        VarFactory(),
        rT=0.0,
        xT=0.1,
        m=1.0,
        alpha0=alpha0,
    )
    block: Block = templ.block
    values: dict[int, float] = _eval_pst_with_inputs(block, 1.0, 0.0, 1.0, 0.0)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # With Vaf=0, Vat=0, and phase shift alpha0, mid_v has angle +alpha0, so Pf = -sin(alpha0) / xT.
    expected_pf: float = -np.sin(alpha0) / 0.1
    assert values[block.out_vars[0].uid] == pytest.approx(expected_pf, rel=1e-10, abs=1e-12)

    # Test upper clamp: alpha > alpha_max and dpmes > 0 -> der(alpha) == 0.
    templ_upper = build_phase_shifting_transformer_template(
        VarFactory(),
        alpha_max=0.2,
        alpha0=0.25,
        pmes0=0.0,
    )
    vals_upper: dict[int, float] = _eval_pst_with_inputs(templ_upper.block, 1.0, 0.5, 1.0, 0.0)
    # der(alpha) is state_eqs[0], der(pmes) is state_eqs[1].
    assert templ_upper.block.state_eqs[1].eval_uid(vals_upper) > 0.0
    assert templ_upper.block.state_eqs[0].eval_uid(vals_upper) == pytest.approx(0.0, abs=1e-12)

    # Test lower clamp: alpha < alpha_min and dpmes < 0 -> der(alpha) == 0.
    templ_lower = build_phase_shifting_transformer_template(
        VarFactory(),
        alpha_min=-0.2,
        alpha0=-0.25,
        pmes0=0.0,
    )
    vals_lower: dict[int, float] = _eval_pst_with_inputs(templ_lower.block, 1.0, -0.5, 1.0, 0.0)
    assert templ_lower.block.state_eqs[1].eval_uid(vals_lower) < 0.0
    assert templ_lower.block.state_eqs[0].eval_uid(vals_lower) == pytest.approx(0.0, abs=1e-12)


def test_phase_shifting_transformer_zero_tm() -> None:
    """Zero measurement time constant collapses pmes to an algebraic equation.

    :return: None.
    """
    templ = build_phase_shifting_transformer_template(VarFactory(), Tm=0.0)
    block: Block = templ.block
    assert len(block.state_vars) == 1
    values: dict[int, float] = _eval_pst_with_inputs(block, 1.0, 0.001, 1.0, 0.0)
    # pmes_init is pmes0 (0.01), while Pf != 0.01; algebraic residual for pmes - pf reflects difference.
    assert len(block.algebraic_eqs) == 9
