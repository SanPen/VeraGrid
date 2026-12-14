# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM ShortFault model."""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_short_fault import (
    build_cigre_gfm_short_fault_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.Utils.procedural_logic import ProceduralExpressionMode
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


@dataclass
class _MockProblem:
    """Minimal ProceduralProblem stub for unit testing procedural logic."""

    sys_block: Block
    vars_list: list[Var]
    params_list: list[Var]
    uid2idx_vars: dict[int, int] = field(default_factory=dict)
    uid2idx_event_params: dict[int, int] = field(default_factory=dict)
    uid2idx_diff_vars: dict[int, int] = field(default_factory=dict)
    glob_time: Var = field(init=False)

    def __post_init__(self) -> None:
        """Populate UID-to-index maps.

        :return: None.
        """
        self.glob_time = VarFactory().add_var('glob_time')
        for idx, var in enumerate(self.vars_list):
            self.uid2idx_vars[var.uid] = idx
        for idx, var in enumerate(self.params_list):
            self.uid2idx_event_params[var.uid] = idx

    def get_all_vars(self) -> list[Var]:
        """Return all state and algebraic variables.

        :return: Variable list.
        """
        return self.vars_list

    def get_event_params(self) -> list[Var]:
        """Return all event and mode parameters.

        :return: Parameter list.
        """
        return self.params_list

    def get_variable_parameter_number(self) -> int:
        """Return the number of runtime parameters.

        :return: Runtime parameter count.
        """
        return len(self.params_list)

    def get_parameters_values(self) -> list[Expr]:
        """Return the fixed parameter values.

        :return: Empty fixed parameter list.
        """
        return list()


def _full_bindings(block: Block) -> dict[int, float]:
    """Resolve parameters, mode_dict, and init_eqs for a block.

    :param block: Symbolic DAE block.
    :return: Variable bindings indexed by UID.
    """
    values: dict[int, float] = initialized_values(block)
    for var, expr in block.mode_dict.items():
        values[var.uid] = float(expr.eval_uid(values))
    return values


def test_short_fault_equilibrium() -> None:
    """The ShortFault template builds with 3-phase ports and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_short_fault_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 6
    assert len(block.algebraic_vars) == 6
    assert len(block.procedural_logic) == 6
    assert VarPowerFlowReferenceType.vf_A in block.external_mapping
    assert VarPowerFlowReferenceType.vt_C in block.external_mapping

    values: dict[int, float] = _full_bindings(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_short_fault_open_and_closed_conductance() -> None:
    """Fault current matches v / (R + 1/Goff) when open and v / (R + Ron) when closed.

    :return: None.
    """
    r_fault: float = 5.0
    r_on: float = 1e-5
    g_off: float = 0.0006
    block: Block = build_cigre_gfm_short_fault_template(
        VarFactory(), R=r_fault, Ron=r_on, Goff=g_off
    ).block
    values: dict[int, float] = _full_bindings(block)

    v_test: float = 1000.0
    values[block.in_vars[0].uid] = v_test
    values[block.in_vars[1].uid] = v_test
    values[block.out_vars[0].uid] = v_test / (r_fault + 1.0 / g_off)
    values[block.out_vars[1].uid] = 0.0
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Close phase-A switch (switch_cmd_A = 1.0).
    switch_cmd_a: Var = next(v for v in block.mode_dict if v.name.startswith("switch_cmd_A"))
    values[switch_cmd_a.uid] = 1.0
    values[block.out_vars[0].uid] = v_test / (r_fault + r_on)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_short_fault_zero_crossing_clearing() -> None:
    """Switch closes at faultTime, holds past faultDuration, and clears at current zero.

    :return: None.
    """
    t_fault: float = 5.0
    dur: float = 0.1
    block: Block = build_cigre_gfm_short_fault_template(
        VarFactory(), faultTime=t_fault, faultDuration=dur
    ).block
    values: dict[int, float] = _full_bindings(block)

    vars_list: list[Var] = list(block.state_vars) + list(block.algebraic_vars)
    params_list: list[Var] = list(block.event_dict.keys()) + list(block.mode_dict.keys())
    problem: _MockProblem = _MockProblem(sys_block=block, vars_list=vars_list, params_list=params_list)

    x_vec: np.ndarray = np.array([values.get(v.uid, 0.0) for v in vars_list], dtype=float)
    p_vec: np.ndarray = np.array([values.get(v.uid, 0.0) for v in params_list], dtype=float)

    for logic in block.procedural_logic:
        logic.bind(problem, ProceduralExpressionMode.Interpreted)

    idx_it_a: int = problem.uid2idx_vars[block.out_vars[1].uid]
    idx_cmd_a: int = problem.uid2idx_event_params[
        next(v for v in block.mode_dict if v.name.startswith("switch_cmd_A")).uid
    ]

    # Before fault: switch stays open.
    x_vec[idx_it_a] = 10.0
    for logic in block.procedural_logic:
        logic.update(4.5, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(0.0)

    # During fault: switch closes.
    for logic in block.procedural_logic:
        logic.update(5.05, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(1.0)

    # After faultDuration with same-sign current: switch stays closed waiting for zero crossing.
    x_vec[idx_it_a] = 8.0
    for logic in block.procedural_logic:
        logic.update(5.11, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(1.0)

    # Current crosses zero (changes sign): switch opens!
    x_vec[idx_it_a] = -0.1
    for logic in block.procedural_logic:
        logic.update(5.12, x_vec, p_vec)
    assert p_vec[idx_cmd_a] == pytest.approx(0.0)
