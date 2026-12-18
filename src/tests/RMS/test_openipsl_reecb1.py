# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL REECB1 template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.reecb1 import (
    Reecb1RampConvention, Reecb1ReactivePiConvention, Reecb1VoltagePiConvention, build_reecb1_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Var


def _collect_initialized_values(root: Block) -> dict[int, float]:
    """Resolve parameter and equilibrium values across a composite block hierarchy.

    :param root: Root controller block.
    :return: Variable bindings indexed by symbolic UID.
    """
    blocks: list[Block] = root.get_all_blocks()
    expressions: dict[Var, Expr] = dict()
    for blk in blocks:
        expressions.update(blk.parameters)
        expressions.update(blk.event_dict)
        expressions.update(blk.init_eqs)
    values: dict[int, float] = dict()
    for _ in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in values and all(item.uid in values for item in expression.get_vars()):
                values[variable.uid] = expression.eval_uid(values)
            else:
                pass
    assert all(variable.uid in values for variable in expressions)
    return values


def _evaluate_composite(
    root: Block,
    values: dict[int, float],
    overrides: dict[int, float],
) -> tuple[np.ndarray, float, float]:
    """Evaluate all algebraic and state equations across a composite block.

    :param root: Root controller block.
    :param values: Equilibrium bindings.
    :param overrides: Input or state value overrides by UID.
    :return: Tuple of state derivatives array, ``Iqcmd``, and ``Ipcmd``.
    """
    blocks: list[Block] = root.get_all_blocks()
    bindings: dict[int, float] = dict(values)
    bindings.update(overrides)
    alg_eqs: list[Expr] = list()
    state_eqs: list[Expr] = list()
    for blk in blocks:
        alg_eqs.extend(blk.algebraic_eqs)
        state_eqs.extend(blk.state_eqs)
    for _ in range(len(alg_eqs) + 1):
        for eq in alg_eqs:
            assert isinstance(eq, BinOp) and eq.op == '-' and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    derivs: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in state_eqs], dtype=float)
    return derivs, bindings[root.out_vars[0].uid], bindings[root.out_vars[1].uid]


def test_reecb1_equilibrium() -> None:
    """Default REECB1 template builds cleanly and initializes at zero-residual equilibrium."""
    block: Block = build_reecb1_template(VarFactory()).block
    values: dict[int, float] = _collect_initialized_values(block)
    blocks: list[Block] = block.get_all_blocks()
    for blk in blocks:
        np.testing.assert_allclose([eq.eval_uid(values) for eq in blk.state_eqs], 0.0, atol=1e-12)
        np.testing.assert_allclose([eq.eval_uid(values) for eq in blk.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)
    assert values[block.out_vars[1].uid] == pytest.approx(0.8)


@pytest.mark.parametrize('voltage_flag', (False, True))
def test_reecb1_fixed_q_disables_voltage_regulator_states(voltage_flag: bool) -> None:
    """With QFLAG zero the two unused PI integrators stay frozen under disturbances.

    :param voltage_flag: VFLAG input, ignored in fixed-Q mode.
    :return: None.
    """
    block: Block = build_reecb1_template(
        VarFactory(), pfflag=False, vflag=voltage_flag, qflag=False, pqflag=False,
        Kqp=2., Kqi=3., Kvp=10., Kvi=60., Vdip=.5, Vup=1.5).block
    values: dict[int, float] = _collect_initialized_values(block)
    overrides: dict[int, float] = {block.in_vars[5].uid: .95, block.in_vars[7].uid: .2,
                                   block.in_vars[8].uid: -.1}
    derivative: np.ndarray
    iq: float
    ip: float
    derivative, iq, ip = _evaluate_composite(block, values, overrides)
    q_index: int = next(index for index, state in enumerate(block.state_vars) if state.name.startswith('Xq_'))
    v_index: int = next(index for index, state in enumerate(block.state_vars) if state.name.startswith('Xv_'))
    assert values[block.state_vars[q_index].uid] == 0.
    assert values[block.state_vars[v_index].uid] == 0.
    assert derivative[q_index] == 0.
    assert derivative[v_index] == 0.
    assert np.isfinite(iq) and np.isfinite(ip)


def test_reecb1_fixed_q_disables_power_factor_measurement() -> None:
    """The unused power-factor measurement state remains zero in fixed-Q mode.

    :return: None.
    """
    block: Block = build_reecb1_template(VarFactory(), pfflag=False, qflag=False, Tp=.1).block
    values: dict[int, float] = _collect_initialized_values(block)
    pe_filter: Var = next(state for state in block.state_vars if state.name.startswith('PeFilt_'))
    derivative: np.ndarray
    iq: float
    ip: float
    derivative, iq, ip = _evaluate_composite(block, values, {block.in_vars[6].uid: 1.})
    assert values[pe_filter.uid] == 0.
    assert derivative[block.state_vars.index(pe_filter)] == 0.
    assert np.isfinite(iq) and np.isfinite(ip)


def test_reecb1_voltage_mode_freezes_unused_reactive_pi() -> None:
    """The outer Q regulator is inactive when VFLAG selects the voltage reference.

    :return: None.
    """
    block: Block = build_reecb1_template(
        VarFactory(), pfflag=False, vflag=False, qflag=True, Kqp=2., Kqi=3.).block
    values: dict[int, float] = _collect_initialized_values(block)
    q_state: Var = next(state for state in block.state_vars if state.name.startswith('Xq_'))
    derivative: np.ndarray
    iq: float
    ip: float
    derivative, iq, ip = _evaluate_composite(block, values, {block.in_vars[7].uid: .2,
                                                               block.in_vars[8].uid: -.1})
    assert values[q_state.uid] == 0.
    assert derivative[block.state_vars.index(q_state)] == 0.
    assert np.isfinite(iq) and np.isfinite(ip)


def test_reecb1_wecc_voltage_integral_releases_at_both_current_bounds() -> None:
    """Block outward integral motion at either current limit and release inward motion.

    :return: None.
    """
    block: Block = build_reecb1_template(
        VarFactory(), pfflag=False, vflag=True, qflag=True, pqflag=False,
        Vdip=.5, Vup=1.5, Kqp=0., Kqi=0., Kvp=.2, Kvi=2., Imax=1.2,
        voltage_pi_convention=Reecb1VoltagePiConvention.WECC_NON_WINDUP,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    voltage: Var = block.in_vars[5]
    state: Var = next(variable for variable in block.state_vars if variable.name.startswith('Xv_'))
    index: int = block.state_vars.index(state)
    high_outward, _, _ = _evaluate_composite(block, values, {voltage.uid: .95, state.uid: 1.2})
    high_inward, _, _ = _evaluate_composite(block, values, {voltage.uid: 1.05, state.uid: 1.2})
    low_outward, _, _ = _evaluate_composite(block, values, {voltage.uid: 1.05, state.uid: -1.2})
    low_inward, _, _ = _evaluate_composite(block, values, {voltage.uid: .95, state.uid: -1.2})
    assert high_outward[index] == pytest.approx(0.)
    assert high_inward[index] < 0.
    assert low_outward[index] == pytest.approx(0.)
    assert low_inward[index] > 0.


def test_reecb1_wecc_reactive_integral_releases_at_both_voltage_bounds() -> None:
    """Block outward Q-integral motion at its voltage limits and release it inward.

    :return: None.
    """
    block: Block = build_reecb1_template(
        VarFactory(), pfflag=False, vflag=True, qflag=True, pqflag=False,
        Vdip=.5, Vup=1.5, Kqp=.2, Kqi=2., Kvp=.2, Kvi=0.,
        reactive_pi_convention=Reecb1ReactivePiConvention.WECC_NON_WINDUP,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    qgen: Var = block.in_vars[8]
    qref: Var = block.in_vars[7]
    state: Var = next(variable for variable in block.state_vars if variable.name.startswith('Xq_'))
    index: int = block.state_vars.index(state)
    high_outward, _, _ = _evaluate_composite(block, values, {qgen.uid: 0., qref.uid: .1, state.uid: 1.1})
    high_inward, _, _ = _evaluate_composite(block, values, {qgen.uid: .1, qref.uid: 0., state.uid: 1.1})
    low_outward, _, _ = _evaluate_composite(block, values, {qgen.uid: .1, qref.uid: 0., state.uid: .9})
    low_inward, _, _ = _evaluate_composite(block, values, {qgen.uid: 0., qref.uid: .1, state.uid: .9})
    assert high_outward[index] == pytest.approx(0.)
    assert high_inward[index] < 0.
    assert low_outward[index] == pytest.approx(0.)
    assert low_inward[index] > 0.


@pytest.mark.parametrize('inner_state,voltage,qref,expected', (
    (1.2, .95, .1, 0.),
    (1.2, .95, -.1, -.2),
    (1.2, 1.05, .1, .2),
    (-1.2, 1.05, -.1, 0.),
    (-1.2, 1.05, .1, .2),
    (-1.2, .95, -.1, -.2),
))
def test_reecb1_linked_integrals_block_only_shared_outward_motion(
        inner_state: float, voltage: float, qref: float, expected: float) -> None:
    """Block the outer integral only when both integrators drive into the inner bound.

    :param inner_state: Voltage-integral state at either current limit.
    :param voltage: Terminal voltage setting the inner derivative direction.
    :param qref: Reactive reference setting the outer derivative direction.
    :param expected: Expected outer derivative.
    :return: None.
    """
    block: Block = build_reecb1_template(
        VarFactory(), pfflag=False, vflag=True, qflag=True, pqflag=False,
        Vdip=.5, Vup=1.5, Kqp=0., Kqi=2., Kvp=.2, Kvi=2., Imax=1.2,
        voltage_pi_convention=Reecb1VoltagePiConvention.WECC_NON_WINDUP,
        reactive_pi_convention=Reecb1ReactivePiConvention.WECC_NON_WINDUP,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    xq: Var = next(variable for variable in block.state_vars if variable.name.startswith('Xq_'))
    xv: Var = next(variable for variable in block.state_vars if variable.name.startswith('Xv_'))
    derivatives, _, _ = _evaluate_composite(block, values, {
        block.in_vars[5].uid: voltage, block.in_vars[7].uid: qref,
        block.in_vars[8].uid: 0., xq.uid: 1., xv.uid: inner_state,
    })
    assert derivatives[block.state_vars.index(xq)] == pytest.approx(expected)


def test_reecb1_active_priority_couples_outer_integrator_to_moving_bound() -> None:
    """Use the instantaneous P-priority current circle for linked antiwindup.

    :return: None.
    """
    block: Block = build_reecb1_template(
        VarFactory(), pfflag=False, vflag=True, qflag=True, pqflag=True,
        Vdip=.5, Vup=1.5, Kqp=0., Kqi=2., Kvp=.2, Kvi=2., Imax=1.2,
        voltage_pi_convention=Reecb1VoltagePiConvention.WECC_NON_WINDUP,
        reactive_pi_convention=Reecb1ReactivePiConvention.WECC_NON_WINDUP,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    xq: Var = next(variable for variable in block.state_vars if variable.name.startswith('Xq_'))
    xv: Var = next(variable for variable in block.state_vars if variable.name.startswith('Xv_'))
    pord: Var = next(variable for variable in block.state_vars if variable.name.startswith('PordState_'))
    voltage: float = .95
    active_command: float = .8
    current_bound: float = math.sqrt(1.2 ** 2 - active_command ** 2)
    derivatives, _, actual_ip = _evaluate_composite(block, values, {
        block.in_vars[5].uid: voltage, block.in_vars[7].uid: .1,
        block.in_vars[8].uid: 0., pord.uid: active_command * voltage,
        xq.uid: 1., xv.uid: current_bound,
    })
    assert actual_ip == pytest.approx(active_command)
    assert derivatives[block.state_vars.index(xq)] == pytest.approx(0.)
    assert derivatives[block.state_vars.index(xv)] == pytest.approx(0.)


def test_reecb1_voltage_dip_freeze_and_iq_injection() -> None:
    """Voltage dip freezes integrators while fast reactive injection responds outside deadband."""
    block: Block = build_reecb1_template(
        VarFactory(),
        Vdip=0.85,
        Vup=1.15,
        dbd1=-0.05,
        dbd2=0.05,
        Kqv=2.0,
        Iqh1=0.5,
        Iql1=-0.5,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    vt_var: Var = block.in_vars[5]
    pref_var: Var = block.in_vars[9]

    # At Vt = 0.7 (< Vdip): integrators freeze (all state derivatives = 0 except PeFilt = 0).
    # Vref0 - Vt = 1.0 - 0.7 = 0.3 -> deadband out = 0.3 - 0.05 = 0.25 -> Iqinj = 2.0 * 0.25 = 0.5.
    derivs_dip, iq_dip, _ = _evaluate_composite(
        block,
        values,
        {vt_var.uid: 0.7, pref_var.uid: 1.0},
    )
    np.testing.assert_allclose(derivs_dip, 0.0, atol=1e-12)
    assert iq_dip == pytest.approx(0.5)


def test_reecb1_pord_ramp_limit() -> None:
    """Power order integrator respects dPmax ramp-rate limit."""
    block: Block = build_reecb1_template(
        VarFactory(),
        dPmax=0.5,
        dPmin=-0.5,
        Tpord=0.1,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    pref_var: Var = block.in_vars[9]

    # Large positive Pref step: PordState derivative saturates at dPmax / Tpord = 0.5 / 0.1 = 5.0.
    derivs, _, _ = _evaluate_composite(block, values, {pref_var.uid: 2.0})
    assert derivs[-1] == pytest.approx(5.0)


def test_reecb1_wecc_power_order_rate_and_bounds() -> None:
    """The WECC convention limits the power-order derivative in pu/s and blocks outward motion."""
    block: Block = build_reecb1_template(VarFactory(), dPmax=.5, dPmin=-.3, Tpord=.1,
                                         Pmax=1., Pmin=0., ramp_convention=Reecb1RampConvention.WECC).block
    values: dict[int, float] = _collect_initialized_values(block)
    pref: Var = block.in_vars[9]
    order: Var = next(variable for variable in block.state_vars if variable.name.startswith('PordState_'))
    derivatives, _, _ = _evaluate_composite(block, values, {pref.uid: 2.})
    assert derivatives[-1] == pytest.approx(.5)
    derivatives, _, _ = _evaluate_composite(block, values, {pref.uid: 2., order.uid: 1.})
    assert derivatives[-1] == pytest.approx(0.)
    derivatives, _, _ = _evaluate_composite(block, values, {pref.uid: 0., order.uid: 1.})
    assert derivatives[-1] == pytest.approx(-.3)


def test_reecb1_fault_freezes_pi_memory_but_not_proportional_response() -> None:
    """The freeze signal stops PI states while proportional voltage control stays live."""
    block: Block = build_reecb1_template(VarFactory(), pfflag=False, vflag=False, qflag=True,
                                         Vdip=.85, Vup=1.15, Trv=0., Kqv=0., Kvp=.2, Kvi=1.).block
    values: dict[int, float] = _collect_initialized_values(block)
    derivatives, iq_command, _ = _evaluate_composite(block, values, {block.in_vars[5].uid: .7})
    voltage_state_index: int = next(index for index, variable in enumerate(block.state_vars)
                                    if variable.name.startswith('Xv_'))
    assert derivatives[voltage_state_index] == pytest.approx(0.)
    assert iq_command == pytest.approx(.06)


def test_reecb1_proportional_voltage_control_obeys_current_limit() -> None:
    """The active proportional path is clipped at the selected reactive-current limit."""
    block: Block = build_reecb1_template(VarFactory(), pfflag=False, vflag=True, qflag=True,
                                         pqflag=False, Vdip=.85, Vup=1.15, Trv=0., Kqv=0.,
                                         Kqp=0., Kqi=0., Kvp=1., Kvi=0., Imax=.05).block
    values: dict[int, float] = _collect_initialized_values(block)
    derivatives, iq_command, _ = _evaluate_composite(block, values, {block.in_vars[5].uid: .7})
    voltage_state_index: int = next(index for index, variable in enumerate(block.state_vars)
                                    if variable.name.startswith('Xv_'))
    assert derivatives[voltage_state_index] == pytest.approx(0.)
    assert iq_command == pytest.approx(.05)
