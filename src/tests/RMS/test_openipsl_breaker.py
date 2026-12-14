# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Breaker RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.breaker import build_breaker_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _eval_breaker_residuals(
        block: Block,
        bindings: dict[int, float],
) -> np.ndarray:
    """Evaluate all algebraic residuals of the breaker block.

    :param block: Breaker symbolic block.
    :param bindings: Variable UID to float value mapping.
    :return: Array of algebraic residual values.
    """
    return np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)


def _base_bindings(block: Block, time_val: float, trigger_val: float | None = None) -> dict[int, float]:
    """Build parameter and time bindings for evaluating breaker equations.

    :param block: Breaker symbolic block.
    :param time_val: Simulation time in seconds.
    :param trigger_val: Optional external trigger value.
    :return: Bindings dictionary keyed by variable UID.
    """
    bindings: dict[int, float] = dict()
    for var, expr in block.event_dict.items():
        bindings[var.uid] = expr.eval_uid(bindings)
    for var in block.in_vars:
        if var.name == "Trigger" and trigger_val is not None:
            bindings[var.uid] = trigger_val
        else:
            bindings[var.uid] = 0.0
    for eq in block.algebraic_eqs + block.state_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                bindings[var.uid] = time_val
            else:
                pass
    return bindings


def test_breaker_default_equilibrium() -> None:
    """Default breaker initializes at equilibrium with zero residuals."""
    template: RmsModelTemplate = build_breaker_template(VarFactory())
    block: Block = template.block
    assert template.tpe == DeviceType.SwitchDevice
    bindings: dict[int, float] = _base_bindings(block, time_val=0.0)
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    bindings[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.0
    bindings[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.1
    bindings[mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.0
    bindings[mapping[VarPowerFlowReferenceType.Vat].uid] = 0.1
    bindings[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Pt].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0
    open_var: Var = block.out_vars[4]
    bindings[open_var.uid] = 0.0
    np.testing.assert_allclose(_eval_breaker_residuals(block, bindings), 0.0, atol=1e-12)


def test_breaker_timed_opening_and_reclosure() -> None:
    """Timed breaker opens at t_o and recloses at t_rc."""
    template: RmsModelTemplate = build_breaker_template(
        VarFactory(), t_o=1.0, rc_enabled=True, t_rc=2.0
    )
    block: Block = template.block
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    open_var: Var = block.out_vars[4]

    # Closed at t = 0.5 s: equal voltages and conserved power satisfy residuals.
    b_closed: dict[int, float] = _base_bindings(block, time_val=0.5)
    b_closed[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.02
    b_closed[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.05
    b_closed[mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.02
    b_closed[mapping[VarPowerFlowReferenceType.Vat].uid] = 0.05
    b_closed[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.4
    b_closed[mapping[VarPowerFlowReferenceType.Pt].uid] = -0.4
    b_closed[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.1
    b_closed[mapping[VarPowerFlowReferenceType.Qt].uid] = -0.1
    b_closed[open_var.uid] = 0.0
    np.testing.assert_allclose(_eval_breaker_residuals(block, b_closed), 0.0, atol=1e-12)

    # Open at t = 1.5 s: decoupled voltages and zero flows satisfy residuals.
    b_open: dict[int, float] = _base_bindings(block, time_val=1.5)
    b_open[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.05
    b_open[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.2
    b_open[mapping[VarPowerFlowReferenceType.Vmt].uid] = 0.95
    b_open[mapping[VarPowerFlowReferenceType.Vat].uid] = -0.1
    b_open[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.0
    b_open[mapping[VarPowerFlowReferenceType.Pt].uid] = 0.0
    b_open[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    b_open[mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0
    b_open[open_var.uid] = 1.0
    np.testing.assert_allclose(_eval_breaker_residuals(block, b_open), 0.0, atol=1e-12)

    # Reclosed at t = 2.5 s: equal voltages and conserved power satisfy residuals again.
    b_reclosed: dict[int, float] = _base_bindings(block, time_val=2.5)
    b_reclosed[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.0
    b_reclosed[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.0
    b_reclosed[mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.0
    b_reclosed[mapping[VarPowerFlowReferenceType.Vat].uid] = 0.0
    b_reclosed[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.3
    b_reclosed[mapping[VarPowerFlowReferenceType.Pt].uid] = -0.3
    b_reclosed[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    b_reclosed[mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0
    b_reclosed[open_var.uid] = 0.0
    np.testing.assert_allclose(_eval_breaker_residuals(block, b_reclosed), 0.0, atol=1e-12)


@pytest.mark.parametrize("trigger_val,expected_open", [(0.0, 0.0), (1.0, 1.0)])
def test_breaker_external_trigger(trigger_val: float, expected_open: float) -> None:
    """External Trigger input controls breaker open state."""
    template: RmsModelTemplate = build_breaker_template(VarFactory(), enableTrigger=True)
    block: Block = template.block
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    open_var: Var = block.out_vars[4]

    bindings: dict[int, float] = _base_bindings(block, time_val=0.0, trigger_val=trigger_val)
    bindings[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.0
    bindings[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.0 if expected_open == 0.0 else 0.9
    bindings[mapping[VarPowerFlowReferenceType.Vat].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.25 if expected_open == 0.0 else 0.0
    bindings[mapping[VarPowerFlowReferenceType.Pt].uid] = -0.25 if expected_open == 0.0 else 0.0
    bindings[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0
    bindings[open_var.uid] = expected_open
    np.testing.assert_allclose(_eval_breaker_residuals(block, bindings), 0.0, atol=1e-12)
