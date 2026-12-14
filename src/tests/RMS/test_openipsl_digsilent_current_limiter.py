# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT CurrentLimiter template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_current_limiter import (
    build_current_limiter_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Var
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, build_boundary_updater_from_block
from tests.RMS.test_native_turbine_governors import initialized_values
from tests.RMS.test_reeca1_voltage_support import RecoveryProblem


def _evaluate_limiter(
    block: Block,
    values: dict[int, float],
    idin: float,
    iqin: float,
    duac: float,
    trip: float,
) -> tuple[float, float]:
    """Evaluate algebraic outputs (idout, iqout) for given inputs and Picdro trip state."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = idin
    bindings[block.in_vars[1].uid] = iqin
    bindings[block.in_vars[2].uid] = duac
    trip_var: Var = next(iter(v for v in block.mode_dict if "picdro_trip" in v.name))
    bindings[trip_var.uid] = trip
    for _ in range(len(block.algebraic_eqs) + 1):
        eq: Expr
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = float(eq.right.eval_uid(bindings))
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_current_limiter_equilibrium() -> None:
    """At zero inputs, all algebraic residuals vanish and outputs are zero."""
    block: Block = build_current_limiter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    for mode in block.mode_dict:
        values[mode.uid] = 0.
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0)
    assert len(block.procedural_logic) == 2


def test_current_limiter_normal_and_frt_modes() -> None:
    """Verify normal-operation limits and FRT d-axis current reduction."""
    block: Block = build_current_limiter_template(
        VarFactory(), max_abs_cur=1.0, max_iq=0.4, deadband=0.1, i_eeg=False
    ).block
    values: dict[int, float] = initialized_values(block)

    # Normal mode (trip=0): id limited to 1.0, iq limited to min(maxIq=0.4, sqrt(1-iqin^2)).
    id_norm, iq_norm = _evaluate_limiter(block, values, idin=1.2, iqin=0.6, duac=0.0, trip=0.0)
    assert id_norm == pytest.approx(1.0)
    assert iq_norm == pytest.approx(0.4)

    # FRT mode (trip=1, duac=-0.3): d-axis limited to maxAbsCur - |duac| = 0.7, q-axis to 1.0.
    id_frt, iq_frt = _evaluate_limiter(block, values, idin=0.9, iqin=-0.8, duac=-0.3, trip=1.0)
    assert id_frt == pytest.approx(0.7)
    assert iq_frt == pytest.approx(-0.8)


def test_current_limiter_relay_pickup_and_delayed_recovery() -> None:
    """The actual relay enters and leaves FRT after its source timer delays.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_current_limiter_template(vf, deadband=.1, i_eeg=False).block
    voltage_deviation: Var = block.in_vars[2]
    trip: Var = next(variable for variable in block.mode_dict if variable.name.startswith('picdro_trip_'))
    runtime: Block = Block(name='Current limiter relay', state_vars=list((voltage_deviation,)),
                           diff_vars=list((vf.add_diff_var('dDeviation', base_var=voltage_deviation),)),
                           state_eqs=list((Const(0.),)), init_eqs=dict(((voltage_deviation, Const(0.)),)),
                           event_dict=block.event_dict, mode_dict=block.mode_dict,
                           procedural_logic=block.procedural_logic)
    problem: RecoveryProblem = RecoveryProblem(sys_block=runtime, glob_time=vf.add_var('RelayTime'),
                                                static_parameter_values_mapping=dict())
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem)
    assert updater is not None
    state: np.ndarray = problem.get_x0().copy()
    params: np.ndarray = problem.event_params_values.copy()
    state_index: int = problem.get_var_idx(voltage_deviation)
    trip_index: int = problem.uid2idx_event_params[trip.uid]
    updater.update(0., state, params)
    state[state_index] = .3
    updater.update(.1, state, params)
    assert params[trip_index] == pytest.approx(0.)
    updater.update(.10000002, state, params)
    assert params[trip_index] == pytest.approx(1.)
    state[state_index] = 0.
    updater.update(.2, state, params)
    updater.update(.6, state, params)
    assert params[trip_index] == pytest.approx(1.)
    updater.update(.70000002, state, params)
    assert params[trip_index] == pytest.approx(0.)
