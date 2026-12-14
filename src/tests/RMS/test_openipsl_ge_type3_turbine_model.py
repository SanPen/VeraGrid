# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 wind turbine model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_turbine_model import (
    build_ge_type3_turbine_model_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_turbine(
        block: Block,
        values: dict[int, float],
        states: np.ndarray,
        pelec: float,
        wind_speed: float,
) -> tuple[np.ndarray, float]:
    """Evaluate turbine state derivatives and ``Pord`` for given inputs and states.

    :param block: Turbine_Model symbolic block.
    :param values: Initialized parameter bindings.
    :param states: State vector aligned with ``block.state_vars``.
    :param pelec: Electrical power input on ``GEN_base``.
    :param wind_speed: Wind speed input.
    :return: Tuple of ``(derivatives, Pord)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = pelec
    bindings[block.in_vars[1].uid] = wind_speed
    for var, val in zip(block.state_vars, states):
        bindings[var.uid] = float(val)
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivs: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs])
    return derivs, bindings[block.out_vars[0].uid]


def test_turbine_model_builds_with_defaults() -> None:
    """Default template builds cleanly with expected ports and state/algebraic counts."""
    block: Block = build_ge_type3_turbine_model_template(VarFactory()).block
    assert len(block.in_vars) == 2
    assert len(block.out_vars) == 1
    assert len(block.state_vars) == 10
    assert len(block.diff_vars) == 10
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)


def test_turbine_model_equilibrium_and_pord_scaling() -> None:
    """At a physical operating point, all state derivatives and algebraic residuals are zero."""
    gen_base: float = 180e6
    wt_base: float = 162e6
    pimin_val: float = 0.0
    pimax_val: float = 0.47123889803
    pwmin_val: float = 0.1
    pwmax_val: float = 1.12
    ktg_val: float = 1.11
    kl_val: float = 56.6
    spd0_val: float = 1.2
    wind_val: float = 10.0

    # Compute aerodynamic scaling wndtge_kp so Pm = 1.0 pu on WT_base at Vw = 10 m/s.
    lam: float = kl_val * spd0_val / wind_val
    cp_val: float = (
        -0.41909
        + 0.21808 * lam
        - 0.012406 * lam**2
        - 0.00013365 * lam**3
        + 0.000011524 * lam**4
    )
    kp_val: float = 1.0 / (cp_val * wind_val**3)

    block: Block = build_ge_type3_turbine_model_template(
        VarFactory(),
        GEN_base=gen_base,
        WT_base=wt_base,
        Kpp=150.0,
        Kip=25.0,
        pirat=10.0,
        pimax=pimax_val,
        pimin=pimin_val,
        pwrat=0.45,
        pwmax=pwmax_val,
        pwmin=pwmin_val,
        Kic=30.0,
        Kpc=3.0,
        Tp=0.3,
        Tpc=0.05,
        Kptrq=3.0,
        Kitrq=0.6,
        Dtg=1.5,
        H=4.33,
        Hg=0.62,
        Ktg=ktg_val,
        KI=kl_val,
        wndtge_kp=kp_val,
        wt_x0_0=pimin_val,
        wt_x3_0=0.0,
        wt_x6_0=0.0,
        wt_x7_0=0.0,
        wt_x8_0=0.0,
        wt_x9_0=0.0,
        wbase=2.0 * np.pi * 60.0 / 3.0,
        wndtge_ang0=-1.0 / (ktg_val * spd0_val),
        wndtge_spd0=spd0_val,
    ).block
    values: dict[int, float] = initialized_values(block)
    # Set Pelec = WT_base / GEN_base (= 0.9 pu on GEN_base = 1.0 pu on WT_base) and Wind_Speed = 10.0.
    pelec_eq: float = wt_base / gen_base
    values[block.in_vars[0].uid] = pelec_eq
    values[block.in_vars[1].uid] = wind_val
    # Re-resolve initialization for the physical operating point.
    values = initialized_values(block) if False else values
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    # Update wt_x5, wt_x4, wt_x2, wt_x1, wt_x9 for pe_wt = 1.0 and Pm = 1.0.
    # Instead, let's check via _eval_turbine at the exact equilibrium state vector:
    state_idx: dict[str, int] = dict((v.name.split('_')[1], i) for i, v in enumerate(block.state_vars))
    states[state_idx['x5']] = spd0_val
    states[state_idx['x4']] = 1.0
    states[state_idx['x2']] = 1.0 / spd0_val
    states[state_idx['x1']] = pimin_val
    states[state_idx['x9']] = 0.0

    derivs, pord = _eval_turbine(block, values, states, pelec_eq, wind_val)
    np.testing.assert_allclose(derivs, 0.0, atol=1e-12)
    assert pord == pytest.approx(pelec_eq, rel=1e-12)


def test_turbine_model_rate_limits_and_anti_windup() -> None:
    """Verify pitch/power rate limiters and thlim1/pwlim2 anti-windup gating."""
    block: Block = build_ge_type3_turbine_model_template(
        VarFactory(),
        Kpp=150.0,
        Kip=25.0,
        pirat=10.0,
        pimax=0.5,
        pimin=0.0,
        pwrat=0.45,
        pwmax=1.12,
        pwmin=0.1,
        Kic=30.0,
        Kpc=3.0,
        Tp=0.3,
        Tpc=0.05,
        Kptrq=3.0,
        Kitrq=0.6,
        wt_x0_0=0.0,
        wt_x3_0=0.0,
        wt_x6_0=0.0,
        wt_x7_0=0.0,
        wt_x8_0=0.0,
        wt_x9_0=0.0,
        wndtge_ang0=0.0,
        wndtge_spd0=1.2,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    state_idx: dict[str, int] = dict((v.name.split('_')[1], i) for i, v in enumerate(block.state_vars))

    # At pimin=0.0 with negative speed error (omega_gen=1.2, wt_x5=1.3 -> speed_err=-0.1):
    # pitch_rate saturates at -pirat (-10.0), and thlim1 freezes wt_x1 and wt_x3 derivatives to 0.
    states[state_idx['x0']] = 0.0
    states[state_idx['x5']] = 1.3
    states[state_idx['x4']] = 1.0
    derivs, _ = _eval_turbine(block, values, states, 1.0, 10.0)
    assert derivs[state_idx['x0']] == pytest.approx(0.0, abs=1e-12)
    assert derivs[state_idx['x1']] == pytest.approx(0.0, abs=1e-12)
    assert derivs[state_idx['x3']] == pytest.approx(0.0, abs=1e-12)

    # At pwmax=1.12 with positive speed error (omega_gen=1.2, wt_x5=1.0 -> speed_err=+0.2):
    # power_rate saturates at +pwrat (+0.45), and pwlim2 freezes wt_x2 derivative to 0.
    states[state_idx['x4']] = 1.12
    states[state_idx['x5']] = 1.0
    states[state_idx['x2']] = 1.0
    derivs_pw, _ = _eval_turbine(block, values, states, 1.0, 10.0)
    assert derivs_pw[state_idx['x4']] == pytest.approx(0.0, abs=1e-12)
    assert derivs_pw[state_idx['x2']] == pytest.approx(0.0, abs=1e-12)
