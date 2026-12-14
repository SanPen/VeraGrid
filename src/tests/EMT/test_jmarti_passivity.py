# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_options import JMartiFitOptions
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import evaluate_jmarti_mode_passivity
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import evaluate_jmarti_passivity_report
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import enforce_jmarti_hres_passivity
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import find_jmarti_unit_gain_crossings_hz
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import enforce_jmarti_yc_passivity
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import find_jmarti_real_part_crossings_hz
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import evaluate_jmarti_rational_mode_fit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import JMartiRationalModeFit


def _build_constant_mode_fit(mode_index: int,
                             target_name: str,
                             constant_term: complex) -> JMartiRationalModeFit:
    """
    Build one constant scalar fit for passivity tests.

    :param mode_index: Modal channel index.
    :param target_name: Scalar target name.
    :param constant_term: Constant response value.
    :return: Constant scalar fit.
    """
    return JMartiRationalModeFit(
        mode_index=mode_index,
        target_name=target_name,
        poles_s=np.zeros(0, dtype=np.complex128),
        residues=np.zeros(0, dtype=np.complex128),
        constant_term=constant_term,
        proportional_term=0.0 + 0.0j,
        fit_error_rms=0.0,
        max_relative_error=0.0,
        iterations_completed=0,
        converged=True,
        stable=True,
    )


def test_jmarti_mode_passivity_accepts_positive_real_yc() -> None:
    fit = _build_constant_mode_fit(mode_index=0, target_name='Yc', constant_term=0.2 + 0.0j)
    options = JMartiFitOptions(passivity_minimum_real_yc_tolerance=1.0e-8)
    report = evaluate_jmarti_mode_passivity(fit, np.asarray([10.0, 100.0, 1000.0], dtype=np.float64), options)

    assert report.get_passes_real_part_check() is True
    assert report.get_minimum_real_part() > 0.0


def test_jmarti_mode_passivity_rejects_negative_real_yc() -> None:
    fit = _build_constant_mode_fit(mode_index=0, target_name='Yc', constant_term=-0.2 + 0.0j)
    options = JMartiFitOptions(passivity_minimum_real_yc_tolerance=1.0e-8)
    report = evaluate_jmarti_mode_passivity(fit, np.asarray([10.0, 100.0, 1000.0], dtype=np.float64), options)

    assert report.get_passes_real_part_check() is False
    assert report.get_minimum_real_part() < 0.0


def test_jmarti_mode_passivity_accepts_bounded_hres() -> None:
    fit = _build_constant_mode_fit(mode_index=1, target_name='Hres', constant_term=0.95 + 0.0j)
    options = JMartiFitOptions(passivity_maximum_hres_gain_tolerance=1.0e-6)
    report = evaluate_jmarti_mode_passivity(fit, np.asarray([10.0, 100.0, 1000.0], dtype=np.float64), options)

    assert report.get_passes_gain_check() is True
    assert report.get_maximum_gain() < 1.0


def test_jmarti_mode_passivity_rejects_amplifying_hres() -> None:
    fit = _build_constant_mode_fit(mode_index=1, target_name='Hres', constant_term=1.05 + 0.0j)
    options = JMartiFitOptions(passivity_maximum_hres_gain_tolerance=1.0e-6)
    report = evaluate_jmarti_mode_passivity(fit, np.asarray([10.0, 100.0, 1000.0], dtype=np.float64), options)

    assert report.get_passes_gain_check() is False
    assert report.get_maximum_gain() > 1.0


def test_jmarti_passivity_report_aggregates_mode_status() -> None:
    fits = [
        _build_constant_mode_fit(mode_index=0, target_name='Yc', constant_term=0.2 + 0.0j),
        _build_constant_mode_fit(mode_index=1, target_name='Hres', constant_term=0.95 + 0.0j),
    ]
    options = JMartiFitOptions(passivity_frequency_sample_count=32)
    report = evaluate_jmarti_passivity_report(fits=fits, low_hz=10.0, high_hz=1000.0, options=options)

    assert report.get_frequency_hz().size == 32
    assert len(report.get_mode_reports()) == 2
    assert report.get_all_checks_pass() is True


def _build_hres_fit(poles_s: np.ndarray, residues: np.ndarray, constant_term: complex) -> JMartiRationalModeFit:
    """
    Build one scalar propagation fit from explicit poles and residues.

    :param poles_s: Stable real poles and exact conjugate pairs.
    :param residues: Residues aligned with ``poles_s``.
    :param constant_term: Direct term.
    :return: Scalar Hres fit.
    """
    return JMartiRationalModeFit(
        mode_index=0, target_name="Hres", poles_s=poles_s, residues=residues,
        constant_term=constant_term, proportional_term=0.0 + 0.0j, fit_error_rms=0.0,
        max_relative_error=0.0, iterations_completed=0, converged=True, stable=True)


def _resonant_hres_fit() -> JMartiRationalModeFit:
    """
    Build an in-band bounded fit whose lightly damped pair amplifies out of band.

    :return: Fit with a peak gain near 1.5 at about 20 kHz and DC gain 0.9.
    """
    real_pole: float = -2.0 * np.pi * 100.0
    pair: complex = complex(-2.0 * np.pi * 200.0, 2.0 * np.pi * 2.0e4)
    poles: np.ndarray = np.asarray((real_pole, pair, pair.conjugate()), dtype=np.complex128)
    pair_residue: complex = complex(1.5 * 2.0 * np.pi * 200.0, 0.0)
    residues: np.ndarray = np.asarray((-0.9 * real_pole, pair_residue, pair_residue.conjugate()), dtype=np.complex128)
    return _build_hres_fit(poles, residues, 0.0 + 0.0j)


def test_jmarti_unit_gain_crossings_bracket_the_out_of_band_peak() -> None:
    """Locate |H(jw)|=1 analytically, consistent with a dense sampled response."""
    fit: JMartiRationalModeFit = _resonant_hres_fit()
    crossings: np.ndarray = find_jmarti_unit_gain_crossings_hz(fit)
    assert crossings.size == 2
    dense: np.ndarray = np.geomspace(1.0e3, 1.0e6, 200001)
    gain: np.ndarray = np.abs(evaluate_jmarti_rational_mode_fit(fit, dense))
    above: np.ndarray = dense[gain > 1.0]
    np.testing.assert_allclose(crossings, (above[0], above[-1]), rtol=1.0e-3)
    assert find_jmarti_unit_gain_crossings_hz(_build_hres_fit(
        fit.get_poles_s()[:1], fit.get_residues()[:1], 0.0 + 0.0j)).size == 0


def test_jmarti_hres_passivity_enforcement_removes_out_of_band_gain() -> None:
    """Enforce |H(jw)|<=1 for all w with minimal in-band change and fixed poles."""
    fit: JMartiRationalModeFit = _resonant_hres_fit()
    frequency: np.ndarray = np.geomspace(1.0, 1.0e3, 120)
    response: np.ndarray = evaluate_jmarti_rational_mode_fit(fit, frequency)
    enforced: JMartiRationalModeFit = enforce_jmarti_hres_passivity(fit, frequency, response, JMartiFitOptions())
    np.testing.assert_array_equal(enforced.get_poles_s(), fit.get_poles_s())
    assert enforced.get_constant_term() == 0.0 and enforced.get_proportional_term() == 0.0
    check: np.ndarray = np.concatenate((np.zeros(1), np.geomspace(1.0e-3, 1.0e9, 400001)))
    assert np.max(np.abs(evaluate_jmarti_rational_mode_fit(enforced, check))) <= 1.0
    assert find_jmarti_unit_gain_crossings_hz(enforced).size == 0
    in_band_change: float = float(np.max(np.abs(evaluate_jmarti_rational_mode_fit(enforced, frequency) - response)))
    assert in_band_change <= 0.02
    assert enforced.get_fit_error_rms() <= 0.02
    np.testing.assert_array_equal(response, evaluate_jmarti_rational_mode_fit(fit, frequency))


def test_jmarti_hres_passivity_enforcement_keeps_an_already_passive_fit() -> None:
    """Return an already bounded fit with identical coefficients."""
    fit: JMartiRationalModeFit = _resonant_hres_fit()
    passive: JMartiRationalModeFit = _build_hres_fit(fit.get_poles_s()[:1], fit.get_residues()[:1], 0.0 + 0.0j)
    frequency: np.ndarray = np.geomspace(1.0, 1.0e3, 50)
    response: np.ndarray = evaluate_jmarti_rational_mode_fit(passive, frequency)
    enforced: JMartiRationalModeFit = enforce_jmarti_hres_passivity(passive, frequency, response, JMartiFitOptions())
    np.testing.assert_array_equal(enforced.get_residues(), passive.get_residues())
    np.testing.assert_array_equal(enforced.get_poles_s(), passive.get_poles_s())


def test_jmarti_hres_passivity_enforcement_rejects_improper_or_amplifying_feedthrough() -> None:
    """A feedthrough |D|>=1 cannot be bounded by residue changes alone."""
    fit: JMartiRationalModeFit = _resonant_hres_fit()
    improper: JMartiRationalModeFit = _build_hres_fit(fit.get_poles_s(), fit.get_residues(), 1.2 + 0.0j)
    frequency: np.ndarray = np.geomspace(1.0, 1.0e3, 50)
    with pytest.raises(ValueError, match=r"JMARTI passivity enforcement requires a proper fit with \|D\| < 1"):
        enforce_jmarti_hres_passivity(improper, frequency, evaluate_jmarti_rational_mode_fit(improper, frequency), JMartiFitOptions())


def test_jmarti_hres_passivity_enforcement_reports_non_convergence() -> None:
    """Raise the documented error when the correction budget is exhausted."""
    fit: JMartiRationalModeFit = _resonant_hres_fit()
    frequency: np.ndarray = np.geomspace(1.0, 1.0e3, 50)
    with pytest.raises(ValueError, match="JMARTI passivity enforcement did not converge"):
        enforce_jmarti_hres_passivity(fit, frequency, evaluate_jmarti_rational_mode_fit(fit, frequency),
                                      JMartiFitOptions(), max_iterations=0)


def _negative_real_yc_fit() -> JMartiRationalModeFit:
    """
    Build an admittance whose lightly damped pair drives Re Y negative near 20 kHz.

    :return: Yc fit with D = 0.5 and real part near -1 at the pair frequency.
    """
    pair: complex = complex(-2.0 * np.pi * 200.0, 2.0 * np.pi * 2.0e4)
    residue: complex = complex(-1.5 * 2.0 * np.pi * 200.0, 0.0)
    return JMartiRationalModeFit(
        mode_index=0, target_name="Yc", poles_s=np.asarray((pair, pair.conjugate())),
        residues=np.asarray((residue, residue.conjugate())), constant_term=0.5 + 0.0j,
        proportional_term=0.0 + 0.0j, fit_error_rms=0.0, max_relative_error=0.0,
        iterations_completed=0, converged=True, stable=True)


def test_jmarti_real_part_crossings_bracket_the_negative_band() -> None:
    """Locate Re Y(jw)=0 analytically, consistent with a dense sampled response."""
    fit: JMartiRationalModeFit = _negative_real_yc_fit()
    crossings: np.ndarray = find_jmarti_real_part_crossings_hz(fit)
    dense: np.ndarray = np.geomspace(1.0e3, 1.0e6, 200001)
    real_part: np.ndarray = np.real(evaluate_jmarti_rational_mode_fit(fit, dense))
    below: np.ndarray = dense[real_part < 0.0]
    np.testing.assert_allclose(crossings, (below[0], below[-1]), rtol=1.0e-3)


def test_jmarti_yc_passivity_enforcement_restores_positive_real_part() -> None:
    """Enforce Re Y(jw) >= 0 everywhere with fixed poles and feedthrough."""
    fit: JMartiRationalModeFit = _negative_real_yc_fit()
    frequency: np.ndarray = np.geomspace(1.0, 1.0e3, 120)
    response: np.ndarray = evaluate_jmarti_rational_mode_fit(fit, frequency)
    enforced: JMartiRationalModeFit = enforce_jmarti_yc_passivity(fit, frequency, response, JMartiFitOptions())
    np.testing.assert_array_equal(enforced.get_poles_s(), fit.get_poles_s())
    assert enforced.get_constant_term() == fit.get_constant_term()
    check: np.ndarray = np.concatenate((np.zeros(1), np.geomspace(1.0e-3, 1.0e9, 400001)))
    assert np.min(np.real(evaluate_jmarti_rational_mode_fit(enforced, check))) >= 0.0
    assert find_jmarti_real_part_crossings_hz(enforced).size == 0
    passive: JMartiRationalModeFit = _build_hres_fit(np.asarray((-10.0 + 0.0j,)), np.asarray((5.0 + 0.0j,)), 0.5 + 0.0j)
    assert enforce_jmarti_yc_passivity(passive, frequency, evaluate_jmarti_rational_mode_fit(passive, frequency)) is passive
    with pytest.raises(ValueError, match="JMARTI Yc passivity requires a proper fit with D > 0"):
        enforce_jmarti_yc_passivity(_build_hres_fit(fit.get_poles_s(), fit.get_residues(), 0.0 + 0.0j), frequency, response)
