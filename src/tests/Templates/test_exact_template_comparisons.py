# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Templates evaluate their comparisons exactly at the threshold, as Comparison.to_expression does."""
from __future__ import annotations

from typing import Callable, Dict

import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Functions.logic_and_events.comparator.typ_45__yi_greater_than_c_eps import (
    build_typ_45__yi_greater_than_c_eps_template,
)
from VeraGridEngine.Templates.Functions.logic_and_events.comparator.typ_46__yi_less_than_c_eps import (
    build_typ_46__yi_less_than_c_eps_template,
)
from VeraGridEngine.Templates.Functions.logic_and_events.comparator.typ_47__yi1_greater_than_yi2_eps import (
    build_typ_47__yi1_greater_than_yi2_eps_template,
)
from VeraGridEngine.Templates.Functions.logic_and_events.comparator.typ_48__yi1_less_than_yi2_eps import (
    build_typ_48__yi1_less_than_yi2_eps_template,
)
from VeraGridEngine.Templates.Rms.excitation_limiters.oel2c import build_oel2c_template
from VeraGridEngine.Templates.Rms.excitation_limiters.scl1c import build_scl1c_template
from VeraGridEngine.Templates.Rms.excitation_limiters.scl2c import build_scl2c_template
from VeraGridEngine.Templates.Rms.excitation_limiters.uel2c import build_uel2c_template
from VeraGridEngine.Templates.Rms.excitation_systems.st6b import build_st6b_template
from VeraGridEngine.Templates.Rms.renewable_controls.reecc import build_reecc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Comparison, Const, Expr, Var


def _right_hand_sides(block: Block) -> Dict[str, Expr]:
    """Index explicit algebraic right-hand sides ``y - f`` by the name of ``y``.

    :param block: Template block.
    :return: Right-hand sides keyed by variable name.
    """
    sides: Dict[str, Expr] = dict()
    for equation in block.algebraic_eqs:
        if isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var):
            sides[equation.left.name] = equation.right
        else:
            pass
    return sides


def _variable(block: Block, fragment: str) -> Var:
    """Find the single block variable whose name contains ``fragment``.

    :param block: Template block.
    :param fragment: Name fragment.
    :return: Matching variable.
    """
    candidates = {var.uid: var for var in list(block.event_dict.keys()) + block.in_vars + block.algebraic_vars
                  + block.state_vars if fragment in var.name}
    assert len(candidates) == 1, (fragment, [var.name for var in candidates.values()])
    return next(iter(candidates.values()))


@pytest.mark.parametrize("builder,first,second,expected_set", [
    (build_typ_45__yi_greater_than_c_eps_template, 1.3, None, 1.0),
    (build_typ_45__yi_greater_than_c_eps_template, -0.7, None, 0.0),
    (build_typ_46__yi_less_than_c_eps_template, -0.7, None, 1.0),
    (build_typ_46__yi_less_than_c_eps_template, 1.3, None, 0.0),
    (build_typ_47__yi1_greater_than_yi2_eps_template, 1.0, 0.0, 1.0),
    (build_typ_47__yi1_greater_than_yi2_eps_template, 0.0, 1.0, 0.0),
    (build_typ_48__yi1_less_than_yi2_eps_template, 0.0, 1.0, 1.0),
    (build_typ_48__yi1_less_than_yi2_eps_template, 1.0, 0.0, 0.0),
])
def test_comparator_with_a_small_hysteresis_follows_its_input(builder: Callable, first: float,
                                                               second: float | None, expected_set: float) -> None:
    """A PowerFactory comparator with 0 < eps < 1e-6 sets or resets its flip-flop from a clear input.

    Its procedural sources and its selfix conditions must agree on ``eps > 0``; with a shifted copy of the old
    comparison semantics the sources read ``eps > 1e-6`` and the flip-flop never switches.

    :param builder: Comparator template builder.
    :param first: Value of yi (or yi1).
    :param second: Value of yi2, or None for the yi-versus-C comparators.
    :param expected_set: Expected set signal (the reset signal is its complement).
    :return: None.
    """
    block: Block = builder(VarFactory()).block
    values: Dict[int, float] = dict()
    values[_variable(block, "_eps__eps_").uid] = 5e-7
    if second is None:
        values[_variable(block, "_eps__C_").uid] = 0.3
        values[_variable(block, "yi_").uid] = first
    else:
        values[_variable(block, "yi1_").uid] = first
        values[_variable(block, "yi2_").uid] = second
    for entry in block.procedural_logic:
        expression = getattr(entry, "source_expr", None)
        if expression is None:
            expression = getattr(entry, "condition_expr", None)
        else:
            pass
        if expression is not None:
            if isinstance(expression, Comparison):
                expression = expression.to_expression()
            else:
                pass
            values[entry.output_var_uid] = expression.eval_uid(values)
        else:
            pass
    sides: Dict[str, Expr] = _right_hand_sides(block)
    set_signal: float = next(side for name, side in sides.items() if "_eps_set_" in name).eval_uid(values)
    reset_signal: float = next(side for name, side in sides.items() if "_eps_rst_" in name).eval_uid(values)
    assert (set_signal, reset_signal) == (expected_set, 1.0 - expected_set)


@pytest.mark.parametrize("signal,expected", [(1.0 + 5e-7, 1.0), (1.0, 1.0), (1.0 - 5e-7, 1.0 - 5e-7),
                                             (-1.0 - 5e-7, -1.0)])
def test_reecc_limiter_clamps_at_its_exact_limits(signal: float, expected: float) -> None:
    """The REEC_C output limiter clamps any value beyond uMax or uMin, however close.

    :param signal: Limiter input (ctrl.switch.y).
    :param expected: Limiter output.
    :return: None.
    """
    block: Block = build_reecc_template(VarFactory()).block
    values: Dict[int, float] = dict()
    values[_variable(block, "ctrl.limiter.uMax_").uid] = 1.0
    values[_variable(block, "ctrl.limiter.uMin_").uid] = -1.0
    values[_variable(block, "ctrl.switch.y_").uid] = signal
    limiter_output: Expr = next(side for name, side in _right_hand_sides(block).items()
                                if name.startswith("ctrl.limiter.y_"))
    assert limiter_output.eval_uid(values) == expected


def _evaluate_side(side: Expr, values_by_fragment: Dict[str, float]) -> float:
    """Evaluate a right-hand side whose every variable name contains exactly one of the given fragments.

    :param side: Right-hand side.
    :param values_by_fragment: Value for the variables whose name contains each fragment.
    :return: Value of the right-hand side.
    """
    values: Dict[int, float] = dict()
    for variable in side.get_vars():
        matches = [fragment for fragment in values_by_fragment if fragment in variable.name]
        assert len(matches) == 1, (variable.name, matches)
        values[variable.uid] = values_by_fragment[matches[0]]
    return side.eval_uid(values)


@pytest.mark.parametrize("builder,output,limiter", [
    (build_oel2c_template, "oel.pid.y_", "oel.pid.limiter."),
    (build_scl1c_template, "scl.limiterOel.y_", "scl.limiterOel."),
    (build_scl2c_template, "scl.pidOel.y_", "scl.pidOel.limiter."),
    (build_uel2c_template, "uel.limitedLeadLag.y_", "uel.limitedLeadLag.limiter."),
])
@pytest.mark.parametrize("signal,expected", [(1.0 + 5e-7, 1.0), (1.0, 1.0), (1.0 - 5e-7, 1.0 - 5e-7),
                                             (-1.0 - 5e-7, -1.0)])
def test_excitation_limiter_clamps_at_its_exact_limits(builder: Callable, output: str, limiter: str, signal: float,
                                                       expected: float) -> None:
    """The OEL2C, SCL1C, SCL2C and UEL2C output limiters clamp any value beyond uMax or uMin, however close.

    :param builder: Limiter template builder.
    :param output: Name prefix of the limited output variable.
    :param limiter: Name prefix of the limiter parameters.
    :param signal: Limiter input.
    :param expected: Limiter output.
    :return: None.
    """
    block: Block = builder(VarFactory()).block
    side: Expr = next(side for name, side in _right_hand_sides(block).items() if name.startswith(output))
    names = [variable.name for variable in side.get_vars()]
    signal_fragment: str = next(name for name in names if "uMax_" not in name and "uMin_" not in name)
    values: Dict[str, float] = {limiter + "uMax_": 1.0, limiter + "uMin_": -1.0, signal_fragment: signal}
    assert _evaluate_side(side, values) == expected


@pytest.mark.parametrize("builder,output,threshold,signal,inclusive_below", [
    (build_oel2c_template, "oel.oelReferenceCurrent.multiSwitch1.u[1]_",
     "greaterEqualThreshold.threshold_", "oelReferenceCurrent.tErr_", False),
    (build_uel2c_template, "uel.multiSwitch1.u[2]_", "lessEqualThreshold.threshold_", "uel.firstOrder.y_", True),
])
@pytest.mark.parametrize("offset", [-5e-7, 0.0, 5e-7])
def test_excitation_limiter_threshold_switch_is_inclusive_and_exact(builder: Callable, output: str, threshold: str,
                                                                    signal: str, inclusive_below: bool,
                                                                    offset: float) -> None:
    """OEL2C ``tErr >= threshold`` and UEL2C ``y <= threshold`` hold at the threshold and nowhere past it.

    :param builder: Limiter template builder.
    :param output: Name prefix of the switch input variable.
    :param threshold: Name fragment of the threshold parameter.
    :param signal: Name fragment of the compared signal.
    :param inclusive_below: True for ``<=``, False for ``>=``.
    :param offset: Signal minus threshold.
    :return: None.
    """
    block: Block = builder(VarFactory()).block
    side: Expr = next(side for name, side in _right_hand_sides(block).items() if name.startswith(output))
    holds: bool = offset <= 0.0 if inclusive_below else offset >= 0.0
    assert _evaluate_side(side, {threshold: 1.0, signal: 1.0 + offset}) == (1.0 if holds else 0.0)


def test_st6b_integrator_keeps_integrating_just_inside_its_limit() -> None:
    """The ST6B anti-windup integrator only stops once the unbounded PI output reaches the regulator limit.

    :return: None.
    """
    block: Block = build_st6b_template(VarFactory()).block
    values: Dict[int, float] = dict()
    for parameter, expression in block.event_dict.items():
        if isinstance(expression, Const):
            values[parameter.uid] = float(expression.value)
        else:
            pass
    for variable in block.in_vars:
        values[variable.uid] = 0.0
    values[_variable(block, "UsRefPu").uid] = 1.0
    values[_variable(block, "MeasuredVoltage").uid] = 0.9
    integral_state: Var = _variable(block, "IntegralChannel")
    # Kpa = 1, Kia = 10, VaMax = 5: the unbounded PI output is 0.1 + 10 x, 5e-7 below the limit.
    values[integral_state.uid] = (5.0 - 5e-7 - 0.1) / 10.0
    position: int = [variable.uid for variable in block.state_vars].index(integral_state.uid)
    rate: float = block.state_eqs[position].eval_uid(values)
    assert rate == pytest.approx(0.1)
