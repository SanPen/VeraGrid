# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Line_MT hybrid positive-sequence/three-phase line template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.line_mt import MonoTriModelType, build_line_mt_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_currents(block: Block, bindings: dict[int, float]) -> np.ndarray:
    """Evaluate the 8 RHS current expressions in ``block`` for given voltage/parameter bindings.

    :param block: Line_MT or Transformer_MT symbolic block.
    :param bindings: Mapping of symbolic UIDs to numeric values.
    :return: Array of [p_ir, p_ii, A_ir, A_ii, B_ir, B_ii, C_ir, C_ii].
    """
    currents: list[float] = list()
    for eq in block.algebraic_eqs:
        # Each algebraic equation has the form ``i_var - rhs_expr``.
        currents.append(float(-eq.right.eval_uid(bindings) * (-1.0)))
    return np.asarray(currents, dtype=float)


def test_line_mt_defaults_and_equilibrium() -> None:
    """Line_MT builds with OpenIPSL defaults and initializes at zero algebraic residual.

    :return: None.
    """
    template: RmsModelTemplate = build_line_mt_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 8
    assert len(block.out_vars) == 8
    assert len(block.algebraic_vars) == 8
    assert len(block.parameters) == 32

    values: dict[int, float] = initialized_values(block)
    residuals: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_line_mt_balanced_series_and_shunt() -> None:
    """Balanced series and shunt admittances reproduce positive-sequence PI currents.

    :return: None.
    """
    g_ser: float = 1.0
    b_ser: float = -10.0
    b_sht: float = 0.05
    template: RmsModelTemplate = build_line_mt_template(
        VarFactory(),
        g_ser_aa=g_ser,
        b_ser_aa=b_ser,
        g_ser_bb=g_ser,
        b_ser_bb=b_ser,
        g_ser_cc=g_ser,
        b_ser_cc=b_ser,
        b_sht_aa=b_sht,
        b_sht_bb=b_sht,
        b_sht_cc=b_sht,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    # At flat 1.0 p.u. balanced voltage, only shunt charging current j*b_sht*V flows.
    sqrt3_half: float = 0.5 * math.sqrt(3.0)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(b_sht, abs=1e-12)
    assert values[block.out_vars[2].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.out_vars[3].uid] == pytest.approx(b_sht, abs=1e-12)
    assert values[block.out_vars[4].uid] == pytest.approx(b_sht * sqrt3_half, abs=1e-12)
    assert values[block.out_vars[5].uid] == pytest.approx(-0.5 * b_sht, abs=1e-12)

    # Perturb positive-sequence p_vr by +0.1 p.u. and check series current injection.
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = 1.1
    currents: np.ndarray = _evaluate_currents(block, bindings)
    assert currents[0] == pytest.approx(0.1 * g_ser, abs=1e-12)
    assert currents[1] == pytest.approx(1.1 * b_sht + 0.1 * b_ser, abs=1e-12)
    assert currents[2] == pytest.approx(-0.1 * g_ser, abs=1e-12)
    assert currents[3] == pytest.approx(b_sht - 0.1 * b_ser, abs=1e-12)


def test_line_mt_finite_impedance_mode() -> None:
    """Line_MT finite Norton impedance mode initializes cleanly and filters sequences.

    :return: None.
    """
    template: RmsModelTemplate = build_line_mt_template(
        VarFactory(),
        model_type=MonoTriModelType.FINITE_IMPEDANCE,
        g_ser_aa=1.0,
        b_ser_aa=-10.0,
        g_ser_bb=1.0,
        b_ser_bb=-10.0,
        g_ser_cc=1.0,
        b_ser_cc=-10.0,
        b_sht_aa=0.02,
        b_sht_bb=0.02,
        b_sht_cc=0.02,
        g_0=0.5,
        b_0=-2.0,
        g_1=0.2,
        b_1=-5.0,
        g_2=0.3,
        b_2=-4.0,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    # A pure zero-sequence voltage on A, B, C must produce zero current on positive-sequence port p.
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = 0.0
    bindings[block.in_vars[1].uid] = 0.0
    bindings[block.in_vars[2].uid] = 1.0
    bindings[block.in_vars[3].uid] = 0.0
    bindings[block.in_vars[4].uid] = 1.0
    bindings[block.in_vars[5].uid] = 0.0
    bindings[block.in_vars[6].uid] = 1.0
    bindings[block.in_vars[7].uid] = 0.0
    currents: np.ndarray = _evaluate_currents(block, bindings)
    assert currents[0] == pytest.approx(0.0, abs=1e-12)
    assert currents[1] == pytest.approx(0.0, abs=1e-12)
