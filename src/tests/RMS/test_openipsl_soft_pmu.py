# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL SoftPMU phasor measurement unit template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.soft_pmu import build_soft_pmu_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_soft_pmu_defaults_and_equilibrium() -> None:
    """The SoftPMU template builds with defaults and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_soft_pmu_template(VarFactory())
    block: Block = template.block
    assert template.tpe is DeviceType.LineDevice
    assert len(block.state_vars) == 2
    assert len(block.diff_vars) == 2
    assert len(block.state_eqs) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    for ref in (
        VarPowerFlowReferenceType.Vrf,
        VarPowerFlowReferenceType.Vif,
        VarPowerFlowReferenceType.Vrt,
        VarPowerFlowReferenceType.Vit,
        VarPowerFlowReferenceType.Irf,
        VarPowerFlowReferenceType.Iif,
        VarPowerFlowReferenceType.Irt,
        VarPowerFlowReferenceType.Iit,
    ):
        assert ref in block.external_mapping

    values: dict[int, float] = initialized_values(block)
    state_residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.state_eqs]
    alg_residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(state_residuals, 0.0, atol=1e-12)
    np.testing.assert_allclose(alg_residuals, 0.0, atol=1e-12)
    assert values[block.out_vars[4].uid] == pytest.approx(50.0)


def test_soft_pmu_nonzero_initial_angle_equilibrium() -> None:
    """The SoftPMU initializes cleanly at non-default voltage magnitude, angle, and frequency.

    :return: None.
    """
    block: Block = build_soft_pmu_template(
        VarFactory(),
        v_0=1.05,
        angle_0=0.4,
        ts=0.02,
        fn=60.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    state_residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.state_eqs]
    alg_residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(state_residuals, 0.0, atol=1e-12)
    np.testing.assert_allclose(alg_residuals, 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.05 * math.cos(0.4))
    assert values[block.out_vars[1].uid] == pytest.approx(1.05 * math.sin(0.4))
    assert values[block.out_vars[4].uid] == pytest.approx(60.0)


def _eval_freq_and_dvi_state(
    block: Block,
    values: dict[int, float],
    v_0: float,
    ts: float,
    vi_state: int,
    vif_uid: int,
    vit_uid: int,
    vi_state_val: float,
    vif_val: float,
) -> tuple[float, float]:
    """Evaluate imaginary filter state derivative and frequency estimate.

    :param block: SoftPMU symbolic block.
    :param values: Base equilibrium bindings.
    :param v_0: Nominal real voltage in per unit.
    :param ts: Smoothing filter time constant in seconds.
    :param vi_state: UID of imaginary filter state.
    :param vif_uid: UID of from-side imaginary voltage.
    :param vit_uid: UID of to-side imaginary voltage.
    :param vi_state_val: Imaginary filter state value.
    :param vif_val: Imaginary voltage input value.
    :return: Tuple of ``(d_vi_filter, freq_est)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[vi_state] = vi_state_val
    bindings[vif_uid] = vif_val
    bindings[vit_uid] = vif_val
    d_state: float = float(block.state_eqs[1].eval_uid(bindings))
    dvi_filt: float = (vif_val - vi_state_val) / ts
    omega_dev: float = (v_0 * dvi_filt) / (v_0 * v_0 + vif_val * vif_val)
    freq_val: float = omega_dev / (2.0 * math.pi) + 50.0
    return d_state, freq_val


@pytest.mark.parametrize('frequency', (0.5, 2.0, 10.0))
def test_soft_pmu_linearized_frequency_transfer(frequency: float) -> None:
    """Small-signal Vif-to-freq response matches s / (1 + s*Ts) / (2*pi*v_0).

    :param frequency: Perturbation frequency in hertz.
    :return: None.
    """
    v_0: float = 1.05
    ts: float = 0.015
    block: Block = build_soft_pmu_template(VarFactory(), v_0=v_0, angle_0=0.0, ts=ts, fn=50.0).block
    values: dict[int, float] = initialized_values(block)

    # At angle_0 = 0, Vrf = v_0 and Vif = 0; perturb vi_filter_state (state 1) and Vif.
    vi_state: int = block.state_vars[1].uid
    vif_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vif].uid
    vit_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vit].uid
    step: float = 1e-6

    x0: float = values[vi_state]
    dx_p, f_p = _eval_freq_and_dvi_state(block, values, v_0, ts, vi_state, vif_uid, vit_uid, x0 + step, 0.0)
    dx_m, f_m = _eval_freq_and_dvi_state(block, values, v_0, ts, vi_state, vif_uid, vit_uid, x0 - step, 0.0)
    a_mat: float = (dx_p - dx_m) / (2.0 * step)
    c_vec: float = (f_p - f_m) / (2.0 * step)

    dx_ip, f_ip = _eval_freq_and_dvi_state(block, values, v_0, ts, vi_state, vif_uid, vit_uid, x0, step)
    dx_im, f_im = _eval_freq_and_dvi_state(block, values, v_0, ts, vi_state, vif_uid, vit_uid, x0, -step)
    b_vec: float = (dx_ip - dx_im) / (2.0 * step)
    d_val: float = (f_ip - f_im) / (2.0 * step)

    s: complex = 2j * math.pi * frequency
    measured: complex = c_vec * b_vec / (s - a_mat) + d_val
    expected: complex = (s / (1.0 + s * ts)) / (2.0 * math.pi * v_0)
    assert measured == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_soft_pmu_tracks_rotating_phasor_frequency() -> None:
    """Filtered phasor differentiation tracks a steady frequency offset df.

    :return: None.
    """
    ts: float = 0.01
    fn: float = 50.0
    df: float = 0.5
    v_mag: float = 1.0
    omega: float = 2.0 * math.pi * df

    block: Block = build_soft_pmu_template(VarFactory(), v_0=v_mag, angle_0=0.0, ts=ts, fn=fn).block
    values: dict[int, float] = initialized_values(block)

    vrf_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vrf].uid
    vif_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vif].uid
    xr_uid: int = block.state_vars[0].uid
    xi_uid: int = block.state_vars[1].uid

    # Integrate the two filter states using small explicit Euler steps for 0.2 s (20 * Ts).
    dt: float = 1e-4
    steps: int = 2000
    xr: float = values[xr_uid]
    xi: float = values[xi_uid]
    bindings: dict[int, float] = dict(values)
    for k in range(steps):
        t: float = k * dt
        vrf: float = v_mag * math.cos(omega * t)
        vif: float = v_mag * math.sin(omega * t)
        bindings[vrf_uid] = vrf
        bindings[vif_uid] = vif
        bindings[xr_uid] = xr
        bindings[xi_uid] = xi
        xr += dt * float(block.state_eqs[0].eval_uid(bindings))
        xi += dt * float(block.state_eqs[1].eval_uid(bindings))

    t_end: float = steps * dt
    vrf_end: float = v_mag * math.cos(omega * t_end)
    vif_end: float = v_mag * math.sin(omega * t_end)
    dvr_filt: float = (vrf_end - xr) / ts
    dvi_filt: float = (vif_end - xi) / ts
    omega_dev: float = (vrf_end * dvi_filt - vif_end * dvr_filt) / (vrf_end * vrf_end + vif_end * vif_end)
    freq_est: float = omega_dev / (2.0 * math.pi) + fn

    # Steady-state gain of s / (1 + s*Ts) at s = j*omega has real projection 1 / (1 + (omega*Ts)^2).
    expected_freq: float = fn + df / (1.0 + (omega * ts) ** 2)
    assert freq_est == pytest.approx(expected_freq, abs=1e-4)
