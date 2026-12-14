# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PwShunt controllable reactive shunt RMS template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.voltage_compensators.pw_shunt import build_pw_shunt_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_algebraics(block: Block, bindings: dict[int, float]) -> None:
    """Solve explicit algebraic equations in dependency order.

    :param block: Symbolic block under test.
    :param bindings: Mutable variable-value mapping indexed by UID.
    :return: None.
    """
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)


def _var_by_prefix(block: Block, prefix: str) -> Var:
    """Find a block variable whose name starts with ``prefix``.

    :param block: Symbolic block to inspect.
    :param prefix: Expected variable name prefix.
    :return: Matching symbolic variable.
    """
    for var in (*block.in_vars, *block.algebraic_vars):
        if var.name.startswith(prefix):
            return var
        else:
            pass
    raise KeyError(f"Variable starting with {prefix!r} not found")


def test_pw_shunt_defaults_and_equilibrium() -> None:
    """Default build initializes cleanly at zero current and zero algebraic residual."""
    template: RmsModelTemplate = build_pw_shunt_template(VarFactory())
    assert template.tpe == DeviceType.ShuntDevice
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Ir].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Ii].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[_var_by_prefix(block, "c_").uid] == pytest.approx(0.0, abs=1e-12)
    assert values[_var_by_prefix(block, "l_").uid] == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize("q_val", (0.45, -0.35))
def test_pw_shunt_capacitive_and_inductive_modes(q_val: float) -> None:
    """Injected currents, capacitance/inductance, and phase angles match OpenIPSL PwShunt."""
    fn_val: float = 60.0
    template: RmsModelTemplate = build_pw_shunt_template(VarFactory(), fn=fn_val)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    vr_val: float = 0.96
    vi_val: float = -0.28
    q_var: Var = _var_by_prefix(block, "Q_")
    values[block.external_mapping[VarPowerFlowReferenceType.Vr].uid] = vr_val
    values[block.external_mapping[VarPowerFlowReferenceType.Vi].uid] = vi_val
    values[q_var.uid] = q_val
    _evaluate_algebraics(block, values)

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    ir_inj: float = values[block.external_mapping[VarPowerFlowReferenceType.Ir].uid]
    ii_inj: float = values[block.external_mapping[VarPowerFlowReferenceType.Ii].uid]
    v_sq: float = vr_val ** 2 + vi_val ** 2
    v_mag: float = math.sqrt(v_sq)
    omega: float = 2.0 * math.pi * fn_val

    # Power-flow consistency: injected reactive power equals Q.
    p_inj: float = vr_val * ir_inj + vi_val * ii_inj
    q_inj: float = vi_val * ir_inj - vr_val * ii_inj
    assert p_inj == pytest.approx(0.0, abs=1e-12)
    assert q_inj == pytest.approx(q_val, abs=1e-12)

    # Magnitude and branch capacitance/inductance check.
    assert values[_var_by_prefix(block, "v_").uid] == pytest.approx(v_mag, abs=1e-12)
    assert values[_var_by_prefix(block, "i_").uid] == pytest.approx(abs(q_val) / v_mag, abs=1e-12)
    c_val: float = values[_var_by_prefix(block, "c_").uid]
    l_val: float = values[_var_by_prefix(block, "l_").uid]
    anglev_val: float = values[_var_by_prefix(block, "anglev_").uid]
    anglei_val: float = values[_var_by_prefix(block, "anglei_").uid]

    if q_val > 0.0:
        assert c_val == pytest.approx(q_val / (v_sq * omega), abs=1e-12)
        assert l_val == pytest.approx(0.0, abs=1e-12)
        assert anglei_val == pytest.approx(anglev_val + 0.5 * math.pi, abs=1e-12)
    else:
        assert c_val == pytest.approx(0.0, abs=1e-12)
        assert l_val == pytest.approx(v_sq / (omega * (-q_val)), abs=1e-12)
        assert anglei_val == pytest.approx(anglev_val - 0.5 * math.pi, abs=1e-12)
