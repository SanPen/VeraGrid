# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL WhiteNoiseInjection native RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Templates.Rms.load_characteristics.white_noise_injection import (
    build_white_noise_injection_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Var
from VeraGridEngine.Utils.procedural_logic import (
    BlockProceduralLogicUpdater,
    PeriodicSampleLogic,
    ProceduralExpressionMode,
    build_boundary_updater_from_block,
)
from tests.RMS.test_native_turbine_governors import initialized_values


def _find_time_uid(block: Block) -> int | None:
    """Locate the global-time variable UID referenced by algebraic or state equations.

    :param block: Symbolic block to inspect.
    :return: UID of ``glob_time`` if referenced, else ``None``.
    """
    for eq in block.algebraic_eqs + block.state_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                return var.uid
            else:
                pass
    return None


def _evaluate_algebraic(block: Block, bindings: dict[int, float]) -> dict[int, float]:
    """Solve explicit algebraic equations in declaration order.

    :param block: Symbolic block with explicit ``var - expr`` algebraic equations.
    :param bindings: Variable UID bindings, updated in place on a copy.
    :return: Updated UID-to-value mapping.
    """
    values: dict[int, float] = dict(bindings)
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            values[eq.left.uid] = float(eq.right.eval_uid(values))
    return values


def test_white_noise_injection_equilibrium() -> None:
    """Default template builds and satisfies equilibrium at t = 0."""
    template: RmsModelTemplate = build_white_noise_injection_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    time_uid: int | None = _find_time_uid(block)
    assert time_uid is not None
    values[time_uid] = 0.0

    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.procedural_logic) == 1
    assert isinstance(block.procedural_logic[0], PeriodicSampleLogic)
    np.testing.assert_allclose(
        [float(eq.eval_uid(values)) for eq in block.algebraic_eqs],
        0.0,
        atol=1e-12,
    )
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


def test_white_noise_injection_start_time_gate_and_sampling() -> None:
    """Noise is gated to zero before start_time=0.1 and sampled periodically after."""
    vf: VarFactory = VarFactory()
    block: Block = build_white_noise_injection_template(
        vf, active_mu=2.5, active_sigma=0.0, sample_period=0.02, start_time=0.1
    ).block
    values: dict[int, float] = initialized_values(block)
    time_uid: int | None = _find_time_uid(block)
    assert time_uid is not None

    # Wire a minimal RmsProblemDae shell to exercise PeriodicSampleLogic binding.
    problem: RmsProblemDae = RmsProblemDae.__new__(RmsProblemDae)
    problem.sys_block = block
    problem._glob_time = Var("glob_time")
    problem._uid2idx_vars = dict()
    problem._uid2idx_params = dict()
    problem._uid2idx_event_params = dict(
        (var.uid, idx) for idx, var in enumerate(block.event_dict.keys())
    )
    problem._parameters_values = list()
    problem._variable_parameters = list(block.event_dict.keys())
    problem._procedural_expression_compiler = None
    problem._runtime_continuous_parameters = list(block.event_dict.keys())
    problem._runtime_continuous_eqs = list(block.event_dict.values())
    problem._continuous_event_parameter_uids = set(v.uid for v in block.event_dict.keys())
    problem._continuous_runtime_events = dict()
    problem._clock_boundaries = set()
    problem._manufacturer_native_runtime_session = None

    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(
        problem=problem, expression_mode=ProceduralExpressionMode.Interpreted
    )
    assert updater is not None

    state: np.ndarray = np.zeros(0, dtype=np.float64)
    params: np.ndarray = np.asarray(
        [float(expr.eval_uid(values)) for expr in block.event_dict.values()],
        dtype=np.float64,
    )

    # Before start_time = 0.1, output must remain 0.0 even after a sample update.
    updater.update(0.0, state, params)
    step_bindings: dict[int, float] = dict(values)
    for var_uid, idx in problem._uid2idx_event_params.items():
        step_bindings[var_uid] = float(params[idx])
    step_bindings[time_uid] = 0.05
    solved_before: dict[int, float] = _evaluate_algebraic(block, step_bindings)
    assert solved_before[block.out_vars[0].uid] == pytest.approx(0.0)

    # At t = 0.1 >= start_time, noise_gen.y becomes active_mu = 2.5.
    updater.update(0.1, state, params)
    for var_uid, idx in problem._uid2idx_event_params.items():
        step_bindings[var_uid] = float(params[idx])
    step_bindings[time_uid] = 0.1
    solved_after: dict[int, float] = _evaluate_algebraic(block, step_bindings)
    assert solved_after[block.out_vars[0].uid] == pytest.approx(2.5)


def test_white_noise_injection_validation() -> None:
    """Invalid sigma or sample period raises ValueError."""
    with pytest.raises(ValueError, match="active_sigma"):
        build_white_noise_injection_template(VarFactory(), active_sigma=-0.1)
    with pytest.raises(ValueError, match="sample_period"):
        build_white_noise_injection_template(VarFactory(), sample_period=0.0)
