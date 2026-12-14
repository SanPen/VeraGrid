# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL GeneratorBreaker RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.generator_breaker import build_generator_breaker_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _base_bindings(block: Block, time_val: float, trigger_val: float | None = None) -> dict[int, float]:
    """Build parameter and time bindings for evaluating generator breaker equations.

    :param block: GeneratorBreaker symbolic block.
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


def test_generator_breaker_default_equilibrium() -> None:
    """Default generator breaker initializes at equilibrium with zero residuals."""
    template: RmsModelTemplate = build_generator_breaker_template(VarFactory())
    block: Block = template.block
    assert template.tpe == DeviceType.SwitchDevice
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    open_var: Var = block.out_vars[0]
    p_bus_out: Var = block.out_vars[1]
    q_bus_out: Var = block.out_vars[2]

    bindings: dict[int, float] = _base_bindings(block, time_val=0.0)
    bindings[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.0
    bindings[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.0
    bindings[mapping[VarPowerFlowReferenceType.Vat].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Pt].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    bindings[mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0
    bindings[open_var.uid] = 0.0
    bindings[p_bus_out.uid] = 0.0
    bindings[q_bus_out.uid] = 0.0

    residuals: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


@pytest.mark.parametrize("is_current_source", [False, True])
def test_generator_breaker_open_and_closed_modes(is_current_source: bool) -> None:
    """Voltage-source and current-source modes behave faithfully when closed and open."""
    template: RmsModelTemplate = build_generator_breaker_template(
        VarFactory(),
        isCurrentSource=is_current_source,
        t_o=1.0,
        vIsolated=1.05,
    )
    block: Block = template.block
    mapping: dict[VarPowerFlowReferenceType, Var] = block.external_mapping
    open_var: Var = block.out_vars[0]
    p_bus_out: Var = block.out_vars[1]
    q_bus_out: Var = block.out_vars[2]

    # Closed at t = 0.5 s: P_bus = -Pt = Pf.
    b_closed: dict[int, float] = _base_bindings(block, time_val=0.5)
    b_closed[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.01
    b_closed[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.04
    b_closed[mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.01
    b_closed[mapping[VarPowerFlowReferenceType.Vat].uid] = 0.04
    b_closed[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.6
    b_closed[mapping[VarPowerFlowReferenceType.Pt].uid] = -0.6
    b_closed[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.2
    b_closed[mapping[VarPowerFlowReferenceType.Qt].uid] = -0.2
    b_closed[open_var.uid] = 0.0
    b_closed[p_bus_out.uid] = 0.6
    b_closed[q_bus_out.uid] = 0.2
    res_closed: np.ndarray = np.asarray([eq.eval_uid(b_closed) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(res_closed, 0.0, atol=1e-12)

    # Open at t = 1.5 s: bus side draws zero; gen side depends on isCurrentSource.
    b_open: dict[int, float] = _base_bindings(block, time_val=1.5)
    b_open[mapping[VarPowerFlowReferenceType.Vmt].uid] = 0.98
    b_open[mapping[VarPowerFlowReferenceType.Vat].uid] = -0.05
    b_open[mapping[VarPowerFlowReferenceType.Pt].uid] = 0.0
    b_open[mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0
    b_open[open_var.uid] = 1.0
    b_open[p_bus_out.uid] = 0.0
    b_open[q_bus_out.uid] = 0.0
    if is_current_source:
        b_open[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.05
        b_open[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.0
        b_open[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.5
        b_open[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.1
    else:
        b_open[mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.1
        b_open[mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.3
        b_open[mapping[VarPowerFlowReferenceType.Pf].uid] = 0.0
        b_open[mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    res_open: np.ndarray = np.asarray([eq.eval_uid(b_open) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(res_open, 0.0, atol=1e-12)
