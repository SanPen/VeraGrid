# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_model_data import JMartiRationalModeFit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_options import JMartiFitOptions
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_loewner_seed import JMartiModeLoewnerSeed, build_jmarti_mode_loewner_seed
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import build_jmarti_mode_vector_fit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import evaluate_jmarti_rational_mode_fit


def _evaluate_scalar_rational_response(frequency_hz: np.ndarray,
                                       poles_s: np.ndarray,
                                       residues: np.ndarray,
                                       constant_term: complex = 0.0 + 0.0j,
                                       proportional_term: complex = 0.0 + 0.0j) -> np.ndarray:
    """
    Evaluate one scalar rational response on the imaginary axis.

    :param frequency_hz: Frequency grid in Hz.
    :param poles_s: Continuous-time poles.
    :param residues: Residues paired with ``poles_s``.
    :param constant_term: Optional constant term.
    :param proportional_term: Optional proportional ``s`` term.
    :return: Complex response samples.
    """
    angular_frequency: np.ndarray = 2.0 * np.pi * frequency_hz
    response: np.ndarray = np.zeros(frequency_hz.size, dtype=np.complex128)
    sample_index: int = 0
    pole_index: int
    s_value: complex

    while sample_index < frequency_hz.size:
        s_value = 1j * angular_frequency[sample_index]
        response[sample_index] = complex(constant_term) + complex(proportional_term) * s_value
        pole_index = 0

        while pole_index < poles_s.size:
            response[sample_index] = response[sample_index] + residues[pole_index] / (s_value - poles_s[pole_index])
            pole_index += 1

        sample_index += 1

    return response


def test_jmarti_vector_fit_recovers_first_order_mode() -> None:
    frequency_hz: np.ndarray = np.logspace(0.0, 3.0, 64, dtype=np.float64)
    exact_poles_s: np.ndarray = np.asarray([-50.0 + 0.0j], dtype=np.complex128)
    residues: np.ndarray = np.asarray([3.0 + 0.0j], dtype=np.complex128)
    response: np.ndarray = _evaluate_scalar_rational_response(frequency_hz, exact_poles_s, residues, constant_term=0.2 + 0.0j)
    options = JMartiFitOptions(
        loewner_relative_tolerance=1.0e-10,
        maximum_model_order=3,
        vf_max_iterations=10,
        vf_pole_shift_tolerance=1.0e-8,
        vf_include_constant_term=True,
        vf_include_proportional_term=False,
    )
    loewner_seed = build_jmarti_mode_loewner_seed(
        frequency_hz=frequency_hz,
        response_values=response,
        target_name="Yc",
        mode_index=0,
        options=options,
    )
    fit = build_jmarti_mode_vector_fit(
        frequency_hz=frequency_hz,
        response_values=response,
        loewner_seed=loewner_seed,
        options=options,
    )
    fitted_response: np.ndarray = evaluate_jmarti_rational_mode_fit(fit, frequency_hz)

    assert fit.get_stable() is True
    assert fit.get_fit_error_rms() < 1.0e-8
    assert fit.get_max_relative_error() < 1.0e-7
    assert np.isclose(float(np.real(fit.get_poles_s()[0])), -50.0, atol=1.0e-6)
    assert np.allclose(fitted_response, response, atol=1.0e-8)


def test_jmarti_vector_fit_recovers_two_poles_with_constant_and_proportional_terms() -> None:
    frequency_hz: np.ndarray = np.logspace(0.0, 4.0, 96, dtype=np.float64)
    exact_poles_s: np.ndarray = np.asarray([-30.0 + 0.0j, -200.0 + 0.0j], dtype=np.complex128)
    residues: np.ndarray = np.asarray([2.0 + 0.0j, 0.5 + 0.0j], dtype=np.complex128)
    response: np.ndarray = _evaluate_scalar_rational_response(
        frequency_hz,
        exact_poles_s,
        residues,
        constant_term=0.1 + 0.0j,
        proportional_term=1.0e-4 + 0.0j,
    )
    options = JMartiFitOptions(
        loewner_relative_tolerance=1.0e-10,
        maximum_model_order=4,
        forced_model_order=2,
        vf_max_iterations=12,
        vf_pole_shift_tolerance=1.0e-8,
        vf_include_constant_term=True,
        vf_include_proportional_term=True,
    )
    loewner_seed = build_jmarti_mode_loewner_seed(
        frequency_hz=frequency_hz,
        response_values=response,
        target_name="Hres",
        mode_index=1,
        options=options,
    )
    fit = build_jmarti_mode_vector_fit(
        frequency_hz=frequency_hz,
        response_values=response,
        loewner_seed=loewner_seed,
        options=options,
    )
    fitted_response: np.ndarray = evaluate_jmarti_rational_mode_fit(fit, frequency_hz)
    fitted_poles_s: np.ndarray = np.sort(np.real(fit.get_poles_s()))

    assert fit.get_stable() is True
    assert fit.get_fit_error_rms() < 1.0e-6
    assert fit.get_max_relative_error() < 1.0e-5
    assert np.isclose(fitted_poles_s[0], -200.0, atol=1.0e-2)
    assert np.isclose(fitted_poles_s[1], -30.0, atol=1.0e-4)
    assert np.allclose(fitted_response, response, atol=1.0e-6)


@pytest.mark.parametrize('order', (1, 2, 3))
def test_jmarti_real_vector_fit_preserves_order_and_conjugacy(order: int) -> None:
    """Recover real rational systems without increasing the requested order.

    :param order: One real pole, one conjugate pair, or a pair and real pole.
    :return: None; verify both frequency signs and immutable source/seed data.
    """
    frequency: np.ndarray = np.geomspace(1.0, 1000.0, 64)
    poles: np.ndarray
    residues: np.ndarray
    if order == 1:
        poles = np.array((-20.0 + 0j,))
        residues = np.array((3.0 + 0j,))
    else:
        if order == 2:
            poles = np.array((-20.0 + 80j, -20.0 - 80j))
            residues = np.array((3.0 + 2j, 3.0 - 2j))
        else:
            poles = np.array((-20.0 + 80j, -20.0 - 80j, -200.0 + 0j))
            residues = np.array((3.0 + 2j, 3.0 - 2j, 0.5 + 0j))
    response: np.ndarray = _evaluate_scalar_rational_response(frequency, poles, residues, 0.2 + 0j, 1e-5 + 0j)
    retained: np.ndarray = response.copy()
    options: JMartiFitOptions = JMartiFitOptions(forced_model_order=order, maximum_model_order=order,
        vf_max_iterations=12, vf_include_proportional_term=True)
    seed: JMartiModeLoewnerSeed = build_jmarti_mode_loewner_seed(
        frequency, response, 'Yc', 0, options, real_model=True)
    retained_poles: np.ndarray = seed.get_initial_poles_s().copy()
    fit: JMartiRationalModeFit = build_jmarti_mode_vector_fit(
        frequency, response, seed, options, real_model=True)
    assert seed.get_estimated_order() == order
    assert fit.get_poles_s().size == order
    assert fit.get_stable()
    np.testing.assert_array_equal(np.sort_complex(fit.get_poles_s()), np.sort_complex(fit.get_poles_s().conj()))
    assert fit.get_constant_term().imag == 0.0
    assert fit.get_proportional_term().imag == 0.0
    np.testing.assert_allclose(evaluate_jmarti_rational_mode_fit(fit, frequency), response, rtol=1e-8, atol=1e-10)
    np.testing.assert_allclose(evaluate_jmarti_rational_mode_fit(fit, -frequency),
        _evaluate_scalar_rational_response(-frequency, poles, residues, 0.2 + 0j, 1e-5 + 0j), rtol=1e-8, atol=1e-10)
    np.testing.assert_array_equal(response, retained)
    np.testing.assert_array_equal(seed.get_initial_poles_s(), retained_poles)


def test_jmarti_real_vector_fit_handles_constant_target_without_dropping_order() -> None:
    """Keep forced order for a rank-zero pencil while fitting a real constant.

    :return: None; verify finite paired seed/fit, exact response and source preservation.
    """
    frequency: np.ndarray = np.geomspace(1.0, 1000.0, 32)
    response: np.ndarray = np.full(frequency.size, 0.2 + 0j)
    options: JMartiFitOptions = JMartiFitOptions(forced_model_order=3, maximum_model_order=3)
    seed: JMartiModeLoewnerSeed = build_jmarti_mode_loewner_seed(
        frequency, response, 'Yc', 0, options, real_model=True)
    fit: JMartiRationalModeFit = build_jmarti_mode_vector_fit(
        frequency, response, seed, options, real_model=True)
    assert seed.get_estimated_order() == 3
    assert fit.get_poles_s().size == 3
    assert np.all(np.isfinite(seed.get_initial_poles_s()))
    assert np.all(np.isfinite(fit.get_poles_s()))
    np.testing.assert_array_equal(np.sort_complex(fit.get_poles_s()), np.sort_complex(fit.get_poles_s().conj()))
    np.testing.assert_allclose(evaluate_jmarti_rational_mode_fit(fit, frequency), response, rtol=1e-12, atol=1e-13)
    np.testing.assert_allclose(evaluate_jmarti_rational_mode_fit(fit, -frequency), response, rtol=1e-12, atol=1e-13)
    np.testing.assert_array_equal(response, np.full(frequency.size, 0.2 + 0j))


def test_jmarti_generic_vector_fit_preserves_complex_coefficients() -> None:
    """Retain the unconstrained public mathematical path for complex systems.

    :return: None; recover a nonconjugate pole, residue and complex direct terms.
    """
    frequency: np.ndarray = np.geomspace(1.0, 1000.0, 64)
    poles: np.ndarray = np.array((-12.0 + 40j,))
    residues: np.ndarray = np.array((1.0 + 0.3j,))
    response: np.ndarray = _evaluate_scalar_rational_response(frequency, poles, residues, 0.2 + 0.1j, 1e-5 + 2e-5j)
    options: JMartiFitOptions = JMartiFitOptions(forced_model_order=1, maximum_model_order=1,
        vf_max_iterations=12, vf_include_proportional_term=True)
    seed: JMartiModeLoewnerSeed = build_jmarti_mode_loewner_seed(frequency, response, 'Yc', 0, options)
    fit: JMartiRationalModeFit = build_jmarti_mode_vector_fit(frequency, response, seed, options)
    np.testing.assert_allclose(fit.get_poles_s(), poles, rtol=1e-8, atol=1e-8)
    np.testing.assert_allclose(fit.get_residues(), residues, rtol=1e-8, atol=1e-8)
    np.testing.assert_allclose(fit.get_constant_term(), 0.2 + 0.1j, rtol=1e-8, atol=1e-10)
    np.testing.assert_allclose(fit.get_proportional_term(), 1e-5 + 2e-5j, rtol=1e-8, atol=1e-12)
    np.testing.assert_allclose(evaluate_jmarti_rational_mode_fit(fit, frequency), response, rtol=1e-8, atol=1e-10)


def test_jmarti_strictly_proper_fit_drops_direct_terms_even_when_options_allow_them() -> None:
    """Fit a propagation-like response without D or E, as Marti/Gustavsen do.

    :return: None; the default call keeps its previous direct-term behaviour.
    """
    frequency: np.ndarray = np.geomspace(1.0, 1.0e4, 80)
    s_values: np.ndarray = 1j * 2.0 * np.pi * frequency
    # A response with a real feedthrough: only the opt-in proper fit must drop it.
    response: np.ndarray = 32.0 / (s_values + 40.0) + 0.3
    options: JMartiFitOptions = JMartiFitOptions(
        forced_model_order=1, maximum_model_order=1,
        vf_include_constant_term=True, vf_include_proportional_term=True)
    seed: JMartiModeLoewnerSeed = build_jmarti_mode_loewner_seed(
        frequency, response, "Hres", 0, options, real_model=True)
    general: JMartiRationalModeFit = build_jmarti_mode_vector_fit(
        frequency, response, seed, options, real_model=True)
    assert abs(general.get_constant_term()) > 0.1
    proper: JMartiRationalModeFit = build_jmarti_mode_vector_fit(
        frequency, response, seed, options, real_model=True, strictly_proper=True)
    assert proper.get_constant_term() == 0.0
    assert proper.get_proportional_term() == 0.0
    assert np.all(proper.get_poles_s().real < 0.0)
    assert np.all(np.isfinite(proper.get_residues()))
