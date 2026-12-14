# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Sequence

import numpy as np
import pytest
import scipy.linalg as la

from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_model_data import JMartiFitBundle, JMartiRationalModeFit
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_options import JMartiFitOptions
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_workflow import build_jmarti_fit_bundle_from_frequency_samples
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import evaluate_jmarti_rational_mode_fit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_frequency_samples import JMartiFrequencySamples, build_jmarti_frequency_samples
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_modal_processing import JMartiModalSamples, build_jmarti_modal_samples
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_runtime import (
    JMartiHistoryRuntime,
)
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_runtime_data import (
    JMartiModeRuntimeData, JMartiRuntimeData, is_jmarti_phase_real_runtime_data,
)
from VeraGridEngine.Templates.Emt.line.jmarti_line_emt_template import get_jmarti_line_emt_template
from VeraGridEngine.Utils.Symbolic.block import Block, Var


def _discrete_phase_admittance(runtime: JMartiHistoryRuntime, frequency: float) -> np.ndarray:
    """Evaluate the discrete JMARTI phase-port admittance independently of the runtime stepping.

    This oracle rebuilds the two-port operator from the discretized modal filters and
    delays, so a test can compare it with the time-domain history runtime without
    importing the trunk admittance auditor (tests must run without the lab folder).

    :param runtime: Initialized JMARTI realization providing modal filters and delays.
    :param frequency: Harmonic frequency in Hz at which the realization is evaluated.
    :return: Complex admittance ordered from phases then to phases, both currents inward.
    """
    modes: tuple[JMartiModeRuntimeData, ...] = runtime.runtime_data.get_mode_data()
    count: int = len(modes)
    inverse: np.ndarray = runtime.runtime_data.get_modal_transform_inv()
    modal_stamps: np.ndarray = np.empty((count, 2, 2), dtype=complex)
    phase_stamp: np.ndarray = np.empty((2 * count, 2 * count), dtype=complex)
    response: np.ndarray = np.zeros((2 * count, 2 * count), dtype=complex)
    sign: int
    index: int
    mode: JMartiModeRuntimeData
    row: int
    column: int
    # Evaluate both signed frequencies because the runtime keeps only the real output projection.
    for sign in (1, -1):
        advance: complex = np.exp(sign * 2j * np.pi * frequency * runtime.h)
        for index, mode in enumerate(modes):
            # Discrete characteristic admittance and residual propagation of this mode.
            characteristic: complex = mode.get_yc_constant_term() + np.sum(
                mode.get_yc_beta() / (advance - mode.get_yc_alpha()))
            residual: complex = mode.get_hres_constant_term() + np.sum(
                mode.get_hres_beta() / (advance - mode.get_hres_alpha()))
            # Integer delay plus the runtime's linear fractional-delay interpolation.
            fraction: float = mode.get_residual_delay_s() / runtime.h
            delay: complex = advance ** (-mode.get_delay_step_count()) * (1 - fraction + fraction / advance)
            propagation: complex = residual * delay
            # Eliminate the outgoing waves to obtain the modal two-port admittance.
            modal_stamps[index] = characteristic / (1 - propagation ** 2) * np.asarray(
                ((1 + propagation ** 2, -2 * propagation),
                 (-2 * propagation, 1 + propagation ** 2)), dtype=complex)
        # Vmodal = Tv^-1 Vphase and Iphase = Tv^-T Imodal: the phase map is a congruence.
        for row in range(2):
            for column in range(2):
                phase_stamp[row * count:(row + 1) * count, column * count:(column + 1) * count] = (
                    inverse.T @ np.diag(modal_stamps[:, row, column]) @ inverse)
        if sign == 1:
            response += phase_stamp
        else:
            response += phase_stamp.conj()
    return response / 2


@pytest.mark.parametrize('orthogonal', (False, True, pytest.param(None, id='complex')))
def test_jmarti_modal_port_matches_phase_telegrapher_equations(orthogonal: bool | None) -> None:
    """Verify the full terminal admittance against a phase-space exponential.

    :param orthogonal: Use an orthonormal control, real dual maps, or complex dual maps (None).
    :return: None; check Z/Y reconstruction, full ports and both parity ports.
    """
    length: float = 10000.0
    frequency: np.ndarray
    z: np.ndarray
    y: np.ndarray
    indices: range
    if orthogonal is None:
        frequency = np.array((50.0, 60.0, 70.0, 80.0))
        # The phase R, L, G and C are positive definite, but the complex
        # reciprocal basis produces a negative Zm/Ym pair at the reference.
        z_ref: np.ndarray = 1e-3 * (1.0 + 1j) * np.array(((0.25, -1j / 16), (-1j / 16, 11 / 64)))
        y_ref: np.ndarray = 1e-6 * (1.0 + 1j) * np.diag((3.0, 8.0))
        frequency_ratio: np.ndarray = (frequency / 60.0)[:, None, None]
        z = z_ref.real + 1j * frequency_ratio * z_ref.imag
        y = y_ref.real + 1j * frequency_ratio * y_ref.imag
        # Decoupling is exact at 60 Hz, where the voltage basis was frozen.
        indices = range(1, 2)
    else:
        frequency = np.array((10.0, 60.0, 300.0, 1000.0, 10000.0))
        voltage_map: np.ndarray
        if orthogonal:
            voltage_map = np.array(((0.8, -0.6), (0.6, 0.8)))
        else:
            voltage_map = np.array(((1.0, 0.35), (0.2, 1.1)))
        current_map: np.ndarray = np.linalg.inv(voltage_map).T
        factor: np.ndarray = 20.0 + 2j * np.pi * frequency
        # These reciprocal phase matrices share one ZY eigenbasis across the band.
        z = factor[:, None, None] * (voltage_map @ np.diag((1e-6, 2e-6)) @ voltage_map.T)
        y = factor[:, None, None] * (current_map @ np.diag((1e-11, 8e-11)) @ current_map.T)
        indices = range(frequency.size)
    samples: JMartiFrequencySamples = build_jmarti_frequency_samples(frequency, z, y, length, ('A', 'B'))
    modal: JMartiModalSamples = build_jmarti_modal_samples(samples, JMartiFitOptions(reference_frequency_hz=60.0))
    transform: np.ndarray = modal.get_modal_transform()
    inverse: np.ndarray = modal.get_modal_transform_inv()
    np.testing.assert_allclose(transform.T @ inverse.T, np.eye(2), rtol=0.0, atol=1e-14)
    index: int
    for index in indices:
        # The oracle uses only physical inputs and inward terminal signs.
        generator: np.ndarray = np.zeros((4, 4), dtype=complex)
        generator[:2, 2:], generator[2:, :2] = z[index], y[index]
        transfer: np.ndarray = la.expm(-length * generator)
        inv_b: np.ndarray = np.linalg.solve(transfer[:2, 2:], np.eye(2))
        reference: np.ndarray = np.empty((4, 4), dtype=complex)
        reference[:2, :2] = -inv_b @ transfer[:2, :2]
        reference[:2, 2:] = inv_b
        reference[2:, :2] = -transfer[2:, :2] - transfer[2:, 2:] @ reference[:2, :2]
        reference[2:, 2:] = -transfer[2:, 2:] @ inv_b
        gamma: np.ndarray = modal.get_gamma_modal()[index]
        propagation: np.ndarray = np.exp(-length * gamma)
        yc: np.ndarray = modal.get_yc_modal()[index]
        diagonal: np.ndarray = yc * (1.0 + propagation ** 2) / (1.0 - propagation ** 2)
        mutual: np.ndarray = -2.0 * yc * propagation / (1.0 - propagation ** 2)
        actual: np.ndarray = np.empty_like(reference)
        actual[:2, :2] = inverse.T @ np.diag(diagonal) @ inverse
        actual[2:, 2:] = actual[:2, :2]
        actual[:2, 2:] = inverse.T @ np.diag(mutual) @ inverse
        actual[2:, :2] = actual[:2, 2:]
        assert np.linalg.norm(np.linalg.solve(reference.T, actual.T).T - np.eye(4), 2) < 1e-8
        parity: int
        for parity in (1, -1):
            ref: np.ndarray = reference[:2, :2] + parity * reference[:2, 2:]
            value: np.ndarray = actual[:2, :2] + parity * actual[:2, 2:]
            assert np.linalg.norm(np.linalg.solve(ref.T, value.T).T - np.eye(2), 2) < 1e-8
        np.testing.assert_allclose(transform @ modal.get_z_modal()[index] @ transform.T,
                                   z[index], rtol=1e-12, atol=1e-14)
        np.testing.assert_allclose(inverse.T @ modal.get_y_modal()[index] @ inverse,
                                   y[index], rtol=1e-12, atol=1e-18)
        if orthogonal is None:
            assert np.all(gamma.real > 0.0)
            np.testing.assert_allclose(modal.get_z_modal_diag()[index] * yc, gamma, rtol=1e-12, atol=0.0)
        else:
            pass


def test_jmarti_physical_workflow_matches_its_real_output_response() -> None:
    """Fit real coupled RLCG without a positive/negative realization gap.

    :return: None; verify real dual maps, conjugate responses and unchanged input data.
    """
    frequency: np.ndarray = np.geomspace(20.0, 2000.0, 16)
    z_reference: np.ndarray = 1e-3 * (1.0 + 1j) * np.array(((0.25, -1j / 16), (-1j / 16, 11 / 64)))
    y_reference: np.ndarray = 1e-6 * (1.0 + 1j) * np.diag((3.0, 8.0))
    ratio: np.ndarray = (frequency / 60.0)[:, None, None]
    z: np.ndarray = z_reference.real + 1j * ratio * z_reference.imag
    y: np.ndarray = y_reference.real + 1j * ratio * y_reference.imag
    retained_z: np.ndarray = z.copy()
    retained_y: np.ndarray = y.copy()
    samples: JMartiFrequencySamples = build_jmarti_frequency_samples(frequency, z, y, 1000.0, ('A', 'B'))
    options: JMartiFitOptions = JMartiFitOptions(reference_frequency_hz=60.0,
        forced_model_order=4, maximum_model_order=4)
    bundle: JMartiFitBundle = build_jmarti_fit_bundle_from_frequency_samples(samples, options)
    transform: np.ndarray = bundle.get_modal_transform()
    inverse: np.ndarray = bundle.get_modal_transform_inv()
    np.testing.assert_array_equal(transform.imag, np.zeros((2, 2)))
    np.testing.assert_array_equal(inverse.imag, np.zeros((2, 2)))
    np.testing.assert_allclose(transform.T @ inverse.T, np.eye(2), rtol=0.0, atol=1e-13)
    heldout: np.ndarray = np.geomspace(25.0, 1800.0, 19)
    fit: JMartiRationalModeFit
    fits: Sequence[JMartiRationalModeFit]
    for fits in (bundle.get_yc_fits(), bundle.get_hres_fits()):
        for fit in fits:
            assert fit.get_constant_term().imag == 0.0
            assert fit.get_proportional_term().imag == 0.0
            np.testing.assert_allclose(evaluate_jmarti_rational_mode_fit(fit, -heldout),
                evaluate_jmarti_rational_mode_fit(fit, heldout).conj(), rtol=1e-12, atol=1e-13)
    # With real dual maps and real scalar kernels, eliminating the two-port
    # waves commutes with conjugation: the fitted and real-output operators agree.
    phase_response: list[np.ndarray] = list()
    sign: int
    for sign in (1, -1):
        yc: np.ndarray = np.empty((heldout.size, 2), dtype=complex)
        propagation: np.ndarray = np.empty_like(yc)
        mode: int
        for mode in range(2):
            yc[:, mode] = evaluate_jmarti_rational_mode_fit(bundle.get_yc_fits()[mode], sign * heldout)
            propagation[:, mode] = evaluate_jmarti_rational_mode_fit(bundle.get_hres_fits()[mode], sign * heldout) * np.exp(
                -2j * np.pi * sign * heldout * bundle.get_mode_delays()[mode].get_tau_s())
        diagonal: np.ndarray = yc * (1.0 + propagation ** 2) / (1.0 - propagation ** 2)
        phase_response.append(np.einsum('im,fm,mj->fij', inverse.T, diagonal, inverse))
    np.testing.assert_allclose(phase_response[0], 0.5 * (phase_response[0] + phase_response[1].conj()),
        rtol=1e-12, atol=1e-13)
    np.testing.assert_array_equal(samples.get_z_per_length(), retained_z)
    np.testing.assert_array_equal(samples.get_y_per_length(), retained_y)


@pytest.mark.parametrize('voltage_map', (
    pytest.param(np.array((1.0,)), id='vector'),
    pytest.param(np.array(((np.nan,),)), id='nan'),
    pytest.param(np.array(((np.inf,),)), id='inf'),
))
def test_jmarti_causal_runtime_rejects_invalid_voltage_map(voltage_map: np.ndarray) -> None:
    """Reject invalid Tv even when no instantaneous coupling is needed.

    :param voltage_map: Vector-shaped or nonfinite square voltage map; Tv^-1 is finite.
    :return: None; the public constructor rejects without changing its attached source.
    """
    h: float = 1e-4
    empty: np.ndarray = np.empty(0, dtype=complex)
    mode: JMartiModeRuntimeData = JMartiModeRuntimeData(0, 2 * h, 2, 0.0, empty, empty, 0.1 + 0j, 0j,
        empty, empty, 0.8 + 0j, 0j, empty, empty, empty, empty)
    data: JMartiRuntimeData = JMartiRuntimeData(h, 1000.0, ('A',), voltage_map, np.eye(1), 60.0, (mode,))
    line: Line = Line(bus_from=Bus(Vnom=110.0), bus_to=Bus(Vnom=110.0), length=1.0)
    line.ys.phN, line.ys.phA, line.ys.phB, line.ys.phC = False, True, False, False
    block: Block = get_jmarti_line_emt_template(VarFactory(), phN=False, phA=True, phB=False, phC=False).block

    # The positive delay bypasses the coupled-kernel proof; this check must
    # hold when the public constructor only needs a causal history runtime.
    retained_map: np.ndarray = data.get_modal_transform().copy()
    retained_inverse: np.ndarray = data.get_modal_transform_inv().copy()
    with pytest.raises(ValueError) as error:
        JMartiHistoryRuntime(line, block, h, model=data)
    np.testing.assert_array_equal(data.get_modal_transform(), retained_map)
    np.testing.assert_array_equal(data.get_modal_transform_inv(), retained_inverse)
    assert str(error.value) == 'JMARTI computed phase admittance is not representable'


@pytest.mark.parametrize('delay_steps', (0.5, 3.5))
@pytest.mark.parametrize('orthogonal', (False, True))
def test_jmarti_runtime_transports_norton_current_in_dual_basis(delay_steps: float, orthogonal: bool) -> None:
    """Follow a prescribed discrete harmonic across accepted history steps.

    :param delay_steps: Fractional delay, with or without immediate coupling.
    :param orthogonal: Retain the prior audit evaluator's supported identity-basis control.
    :return: None; check the audit, stamp and current trajectory through ring wraps.
    """
    transform: np.ndarray = (np.eye(2, dtype=complex) if orthogonal
                             else np.array(((1.0, 0.35), (0.2, 1.1)), dtype=complex))
    inverse: np.ndarray = np.linalg.inv(transform)
    h: float = 1e-4
    frequency: float = 60.0
    lag: int = int(delay_steps)
    fraction: float = delay_steps - lag
    direct: np.ndarray = np.array((0.1, 0.08))
    propagation: np.ndarray = np.array((0.8, 0.7))
    pole: np.ndarray = np.array((-50.0,), dtype=complex)
    residue: np.ndarray = np.array((0.3,), dtype=complex)
    alpha: np.ndarray = np.exp(pole * h)
    beta: np.ndarray = residue * np.expm1(pole * h) / pole
    empty: np.ndarray = np.empty(0, dtype=complex)
    index: int
    modes: tuple[JMartiModeRuntimeData, ...] = tuple(
        JMartiModeRuntimeData(index, delay_steps * h, lag, fraction * h, pole, residue,
            complex(direct[index]), 0j, empty, empty, complex(propagation[index]), 0j,
            alpha, beta, empty, empty) for index in range(2))
    data: JMartiRuntimeData = JMartiRuntimeData(h, 1000.0, ('A', 'B'), transform, inverse, frequency, modes)
    line: Line = Line(bus_from=Bus(Vnom=110.0), bus_to=Bus(Vnom=110.0), length=1.0)
    line.ys.phN, line.ys.phA, line.ys.phB, line.ys.phC = False, True, True, False
    block: Block = get_jmarti_line_emt_template(VarFactory(), phN=False, phA=True, phB=True, phC=False).block
    runtime: JMartiHistoryRuntime = JMartiHistoryRuntime(line, block, h, model=data)
    runtime.bind_terminals(block.in_vars[:2], block.in_vars[2:])
    vars_order: list[Var] = block.in_vars.copy()
    params_order: list[Var] = runtime.Ih_f.copy()
    params_order.extend(runtime.Ih_t)
    assert (runtime.coupling_block is not None) == (lag == 0)
    if lag == 0:
        assert runtime.phase_real_kernel
        vars_order.extend(runtime.outgoing_wave_f_re)
        vars_order.extend(runtime.outgoing_wave_t_re)
        params_order.extend(runtime.incoming_voltage_f_re)
        params_order.extend(runtime.incoming_voltage_t_re)
    else:
        pass
    var: Var
    runtime.setup_indices(dict((var.uid, index) for index, var in enumerate(vars_order)),
                          dict((var.uid, index) for index, var in enumerate(params_order)))

    # Solve the discrete orbit with prescribed modal outgoing voltage waves;
    # no initialized runtime state enters the expected terminal currents.
    advance: complex = complex(np.exp(2j * np.pi * frequency * h))
    delayed: np.ndarray = propagation * advance ** (-lag) * (1.0 - fraction + fraction / advance)
    yc: np.ndarray = direct + np.sum(beta / (advance - alpha))
    wave: np.ndarray = np.array(((1.0 + 0.2j, -0.4 + 0.3j), (0.7 - 0.1j, 0.2 + 0.4j)))
    incoming: np.ndarray = delayed * wave[::-1]
    voltage: np.ndarray = (wave + incoming) @ transform.T
    current: np.ndarray = (yc * (wave - incoming)) @ inverse
    # An independent frequency-domain evaluation must describe the same current map as the runtime orbit.
    audited: np.ndarray = _discrete_phase_admittance(runtime, frequency)
    np.testing.assert_allclose(audited @ voltage.ravel(), current.ravel(), rtol=0.0, atol=1e-12)
    np.testing.assert_allclose(audited, audited.T, rtol=0.0, atol=1e-12)
    rms: complex = 1j / np.sqrt(2.0)
    history_f: np.ndarray
    history_t: np.ndarray
    history_f, history_t = runtime.initialize_from_fundamental_phasors(
        rms * voltage[0], rms * voltage[1], rms * current[0], rms * current[1], frequency)
    values: np.ndarray = np.zeros(len(vars_order))
    params: np.ndarray = np.zeros(len(params_order))
    params[:2], params[2:4] = history_f, history_t
    if lag == 0:
        params[4:] = runtime.initial_voltage_offsets.real.ravel()
    else:
        pass
    np.testing.assert_allclose(runtime.direct_yc_phase, inverse.T @ np.diag(direct) @ inverse,
                               rtol=0.0, atol=1e-14)
    step: int
    for step in range(32):
        rotation: complex = advance ** step
        values[:4] = (voltage * rotation).real.ravel()
        actual: np.ndarray = values[:4].reshape(2, 2) @ runtime.direct_yc_phase.T + params[:4].reshape(2, 2)
        if lag == 0:
            phase_wave: np.ndarray = (wave @ transform.T * rotation).real
            values[4:] = phase_wave.ravel()
            actual -= 2.0 * (phase_wave[::-1] @ runtime.phase_current_coupling.T).real
            np.testing.assert_allclose(values[:4].reshape(2, 2), phase_wave +
                (phase_wave[::-1] @ runtime.phase_coupling.T).real + params[4:].reshape(2, 2), rtol=0.0, atol=1e-12)
        else:
            pass
        np.testing.assert_allclose(actual, (current * rotation).real, rtol=0.0, atol=1e-12)
        runtime.update_history(step + 1, values, params)


def test_jmarti_identical_real_modes_do_not_prove_real_phase_admittance() -> None:
    """Require the current map as well as propagation to preserve real coordinates.

    :return: None; reject real reduction and preserve current-resolved singular waves.
    """
    transform: np.ndarray = np.array(((1.0 + 1.0j,),))
    inverse: np.ndarray = np.linalg.inv(transform)
    empty: np.ndarray = np.empty(0, dtype=complex)
    mode: JMartiModeRuntimeData = JMartiModeRuntimeData(0, 0.0, 0, 0.0, empty, empty, 1.0 + 0j, 0j,
        empty, empty, 1.0 + 0j, 0j, empty, empty, empty, empty)
    h: float = 1e-4
    data: JMartiRuntimeData = JMartiRuntimeData(h, 1000.0, ('A',), transform, inverse, 60.0, (mode,))
    assert not is_jmarti_phase_real_runtime_data(data)
    line: Line = Line(bus_from=Bus(Vnom=110.0), bus_to=Bus(Vnom=110.0), length=1.0)
    line.ys.phN, line.ys.phA, line.ys.phB, line.ys.phC = False, True, False, False
    block: Block = get_jmarti_line_emt_template(VarFactory(), phN=False, phA=True, phB=False, phC=False).block
    runtime: JMartiHistoryRuntime = JMartiHistoryRuntime(line, block, h, model=data)
    runtime.bind_terminals(block.in_vars[:1], block.in_vars[1:])
    assert runtime.coupling_block is not None and not runtime.phase_real_kernel
    # With H=1 and zero terminal voltages, current fixes the free wave via
    # Tv.T. The opposing phase waves are purely imaginary, not disposable.
    zero: np.ndarray = np.zeros(1)
    one: np.ndarray = np.ones(1)
    history_f: np.ndarray
    history_t: np.ndarray
    history_f, history_t = runtime.initialize_from_initial_point(zero, zero, one, -one)
    np.testing.assert_allclose(runtime.initial_phase_waves[:, 0], np.array((1j, -1j)), rtol=0.0, atol=1e-14)
    np.testing.assert_allclose(history_f, zero, rtol=0.0, atol=1e-14)
    np.testing.assert_allclose(history_t, zero, rtol=0.0, atol=1e-14)
    np.testing.assert_allclose(runtime.phase_current_coupling, np.array(((-0.5j,),)), rtol=0.0, atol=1e-14)
