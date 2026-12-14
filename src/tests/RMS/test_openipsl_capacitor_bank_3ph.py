# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL CapacitorBank_3Ph RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.capacitor_bank_3ph import build_capacitor_bank_3ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_capacitor_bank_3ph_defaults_and_equilibrium() -> None:
    """Default three-phase template builds as a shunt device and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_capacitor_bank_3ph_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.ShuntDevice
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 6
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_capacitor_bank_3ph_unbalanced_per_phase_power() -> None:
    """Unbalanced three-phase reactive powers and voltages match OpenIPSL per-phase equations.

    :return: None.
    """
    s_b: float = 100e6
    q_phases: tuple[float, float, float] = (10e6, 20e6, -5e6)
    v_mags: tuple[float, float, float] = (1.0, 0.95, 1.05)
    v_angs: tuple[float, float, float] = (0.0, -2.0 * math.pi / 3.0 + 0.1, 2.0 * math.pi / 3.0 - 0.05)

    template: RmsModelTemplate = build_capacitor_bank_3ph_template(
        VarFactory(),
        S_b=s_b,
        VA=v_mags[0],
        AngA=v_angs[0],
        VB=v_mags[1],
        AngB=v_angs[1],
        VC=v_mags[2],
        AngC=v_angs[2],
        Q_a=q_phases[0],
        Q_b=q_phases[1],
        Q_c=q_phases[2],
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    for idx in range(3):
        vr_var: Var = block.in_vars[2 * idx]
        vi_var: Var = block.in_vars[2 * idx + 1]
        ir_var: Var = block.out_vars[2 * idx]
        ii_var: Var = block.out_vars[2 * idx + 1]

        vr_val: float = values[vr_var.uid]
        vi_val: float = values[vi_var.uid]
        ir_val: float = values[ir_var.uid]
        ii_val: float = values[ii_var.uid]

        expected_qp: float = q_phases[idx] / (s_b / 3.0)
        v2: float = vr_val ** 2 + vi_val ** 2
        assert v2 == pytest.approx(v_mags[idx] ** 2, rel=1e-12)
        assert vr_val * ir_val + vi_val * ii_val == pytest.approx(0.0, abs=1e-12)
        assert (vi_val * ir_val - vr_val * ii_val) / v2 == pytest.approx(expected_qp, rel=1e-12)
