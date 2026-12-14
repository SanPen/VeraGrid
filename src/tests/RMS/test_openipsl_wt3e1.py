# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Wind.PSSE.WT3G.WT3E1 template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt3e1 import (
    Wt3e1VarFlag,
    Wt3e1VlrFlag,
    build_wt3e1_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_wt3e1(
        block: Block,
        values: dict[int, float],
        pelec: float | None = None,
        vterm: float | None = None,
        qelec: float | None = None,
        iterm: float | None = None,
        speed: float | None = None,
) -> tuple[np.ndarray, dict[int, float]]:
    """Evaluate WT3E1 algebraic equations and state derivatives for supplied inputs.

    :param block: Compiled WT3E1 block.
    :param values: Initialized parameter and state bindings.
    :param pelec: Optional active power input override.
    :param vterm: Optional terminal voltage input override.
    :param qelec: Optional reactive power input override.
    :param iterm: Optional terminal current input override.
    :param speed: Optional shaft speed deviation input override.
    :return: Tuple of state derivatives array and updated bindings dictionary.
    """
    bindings: dict[int, float] = dict(values)
    # in_vars order: (PELEC, VTERM, Qelec, ITERM, WEQCMD0, WIPCMD0, SPEED)
    if pelec is not None:
        bindings[block.in_vars[0].uid] = pelec
    else:
        pass
    if vterm is not None:
        bindings[block.in_vars[1].uid] = vterm
    else:
        pass
    if qelec is not None:
        bindings[block.in_vars[2].uid] = qelec
    else:
        pass
    if iterm is not None:
        bindings[block.in_vars[3].uid] = iterm
    else:
        pass
    if speed is not None:
        bindings[block.in_vars[6].uid] = speed
    else:
        pass

    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivatives: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs])
    return derivatives, bindings


@pytest.mark.parametrize("var_flag", (-1, 0, 1))
@pytest.mark.parametrize("vlr_flag", (0, 1, 2))
def test_wt3e1_equilibrium_across_modes(var_flag: int, vlr_flag: int) -> None:
    """WT3E1 initializes at exact equilibrium across all VARFLG and VLRFLG modes.

    :param var_flag: Reactive power control mode.
    :param vlr_flag: Terminal voltage control mode.
    :return: None.
    """
    block: Block = build_wt3e1_template(
        VarFactory(),
        VARFLG=Wt3e1VarFlag(var_flag),
        VLRFLG=Wt3e1VlrFlag(vlr_flag),
    ).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == len(block.state_eqs) == len(block.diff_vars) == 11
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_wt3e1_zero_tfp_algebraic_reduction() -> None:
    """Zero torque filter time constant TFP reduces K2 to an algebraic path.

    :return: None.
    """
    block: Block = build_wt3e1_template(VarFactory(), TFP=0.0).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == len(block.state_eqs) == 10
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_wt3e1_active_power_rate_limit_and_speed_curve() -> None:
    """Active power loop clips torque rate at RPMX/TFP and evaluates piecewise Speed(PELEC).

    :return: None.
    """
    tfp: float = 0.05
    rpmx: float = 0.45
    kip: float = 0.6
    block: Block = build_wt3e1_template(
        VarFactory(), TFP=tfp, RPMX=rpmx, Kpp=3.0, KIP=kip, p0=0.5,
    ).block
    values: dict[int, float] = initialized_values(block)

    # At PELEC=0.5, Speed(0.5) = 0.98 + (1.12 - 0.98)/0.2 * (0.5 - 0.4) - 1 = 0.05.
    sp0: float = values[block.in_vars[6].uid]
    assert sp0 == pytest.approx(0.05, abs=1e-12)

    # Step SPEED by +0.3: torque_cmd jumps by > RPMX, so dK2/dt clips at RPMX / TFP.
    derivs, _ = _evaluate_wt3e1(block, values, speed=sp0 + 0.3)
    # State order: K0_PF (0), K4 (1), K10 (2), K1 (3), K8 (4), Q_ord_RPC (5), K6 (6), K7 (7), K5 (8), K3 (9), K2 (10)
    # Wait: T_Power=5.0, so K5 is state 8, K3 is state 9, K2 is state 10? Let's locate by name or check K3/K2.
    state_names: list[str] = [var.name for var in block.state_vars]
    k3_idx: int = next(i for i, n in enumerate(state_names) if n.startswith("K3_"))
    k2_idx: int = next(i for i, n in enumerate(state_names) if n.startswith("K2_"))
    assert derivs[k3_idx] == pytest.approx(kip * 0.3, rel=1e-12)
    assert derivs[k2_idx] == pytest.approx(rpmx / tfp, rel=1e-12)


@pytest.mark.parametrize(('power', 'speed'), [
    (0.10, 0.69), (0.20, 0.78), (0.40, 0.98), (0.60, 1.12), (0.74, 1.20),
])
def test_wt3e1_speed_reference_at_breakpoints(power: float, speed: float) -> None:
    """The speed reference equals its configured value at every breakpoint.

    :param power: Initial electrical power in per unit.
    :param speed: Expected reference speed in per unit.
    :return: None.
    """
    block: Block = build_wt3e1_template(VarFactory(), p0=power).block
    values: dict[int, float] = initialized_values(block)
    assert values[block.in_vars[6].uid] == pytest.approx(speed - 1.0)


@pytest.mark.parametrize('reactive', (-.1, .1))
def test_wt3e1_integral_voltage_control(reactive: float) -> None:
    """The independent integral branch holds initial Q and integrates voltage error.

    :param reactive: Initial reactive output on the machine base.
    :return: None.
    """
    block: Block = build_wt3e1_template(VarFactory(), q0=reactive, KIV=5., Fn=.8,
                                       integral_voltage_control=True).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-12)
    index: int = next(index for index, variable in enumerate(block.state_vars) if variable.name.startswith('K1_'))
    assert values[block.state_vars[index].uid] == pytest.approx(reactive)
    sensor: Var = next(variable for variable in block.state_vars if variable.name.startswith('K4_'))
    values[sensor.uid] -= .02
    derivatives, _ = _evaluate_wt3e1(block, values)
    assert derivatives[index] == pytest.approx(5. * .02 / .8)


@pytest.mark.parametrize('upper', (False, True))
def test_wt3e1_torque_integrator_tracks_power_order_limit(upper: bool) -> None:
    """The speed PI blocks outward windup and permits recovery at a power stop.

    :param upper: Exercise the upper rather than lower power limit.
    :return: None.
    """
    block: Block = build_wt3e1_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    power_state: Var = next(variable for variable in block.state_vars if variable.name.startswith('K2_'))
    integral_index: int = next(index for index, variable in enumerate(block.state_vars)
                               if variable.name.startswith('K3_'))
    values[power_state.uid] = 1.12 if upper else .1
    reference: float = values[block.in_vars[6].uid]
    outward: float = .1 if upper else -.1
    derivatives, bindings = _evaluate_wt3e1(block, values, speed=reference + outward)
    assert derivatives[integral_index] == pytest.approx(0.)
    derivatives, bindings = _evaluate_wt3e1(block, values, speed=reference - outward)
    assert derivatives[integral_index] == pytest.approx(-.6 * outward)


def test_wt3e1_reactive_and_voltage_modes() -> None:
    """Bypass VLRFLG=0 outputs Vcl directly while VLRFLG=1 integrates Kqv * Vcl.

    :return: None.
    """
    kqv: float = 40.0
    block_bypass: Block = build_wt3e1_template(
        VarFactory(), VARFLG=Wt3e1VarFlag.CONSTANT_Q, VLRFLG=Wt3e1VlrFlag.BYPASS_V_CONTROL, Kqv=kqv,
    ).block
    vals_bypass: dict[int, float] = initialized_values(block_bypass)
    _, out_bypass = _evaluate_wt3e1(block_bypass, vals_bypass, vterm=0.9)
    # K6 = 1.0, VTERM = 0.9 -> Vcl = 0.1 -> WEQCMD = 0.1 when VLRFLG = 0.
    assert out_bypass[block_bypass.out_vars[1].uid] == pytest.approx(0.1, abs=1e-12)

    block_k7: Block = build_wt3e1_template(
        VarFactory(), VARFLG=Wt3e1VarFlag.CONSTANT_Q, VLRFLG=Wt3e1VlrFlag.WT3G1_EQCMD_LIMITS, Kqv=kqv,
    ).block
    vals_k7: dict[int, float] = initialized_values(block_k7)
    derivs_k7, out_k7 = _evaluate_wt3e1(block_k7, vals_k7, vterm=0.9)
    state_names: list[str] = [var.name for var in block_k7.state_vars]
    k7_idx: int = next(i for i, n in enumerate(state_names) if n.startswith("K7_"))
    assert derivs_k7[k7_idx] == pytest.approx(kqv * 0.1, rel=1e-12)
    assert out_k7[block_k7.out_vars[1].uid] == pytest.approx(0.0, abs=1e-12)
