# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from enum import Enum
from typing import Sequence

import numpy as np
from scipy.optimize import nnls

from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_model_data import (
    JMartiModePassivityReport,
    JMartiPassivityReport,
    JMartiRationalModeFit,
)
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_options import JMartiFitOptions
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import evaluate_jmarti_rational_mode_fit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import JMartiRealPoleBasis
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import build_jmarti_real_pole_basis
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import build_jmarti_complex_frequency_points


def _build_jmarti_real_realization(fit: JMartiRationalModeFit) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Return the real state-space matrices ``(A, B, C)`` of a scalar real fit.

    The shared real pole basis provides the block-diagonal state matrix and the
    input vector; the output row holds the real residue coordinates.

    :param fit: Scalar fit with real poles and exact conjugate pairs.
    :return: State matrix, input column and output row.
    """
    realization: JMartiRealPoleBasis = build_jmarti_real_pole_basis(
        np.empty(0, dtype=np.complex128), fit.get_poles_s())
    state: np.ndarray = realization.get_state()
    input_column: np.ndarray = realization.get_input_vector()[:, None]
    output_row: np.ndarray = np.real(np.linalg.solve(realization.get_residue_map(), fit.get_residues()))[None, :]
    return state, input_column, output_row


def _keep_imaginary_axis_crossings(fit: JMartiRationalModeFit, hamiltonian: np.ndarray,
                                   target_real_part: bool, level: float) -> np.ndarray:
    """
    Turn purely imaginary Hamiltonian eigenvalues into confirmed crossing frequencies.

    Near-axis rounding cannot invent a crossing: every candidate is confirmed on
    the response itself, ``|H| = level`` or ``Re H = 0``.

    :param fit: Scalar fit whose crossings are searched.
    :param hamiltonian: Bounded-real or positive-real Hamiltonian of the fit.
    :param target_real_part: True to confirm ``Re H = 0``, False for ``|H| = level``.
    :param level: Gain level for the bounded-real confirmation; scale for the real part.
    :return: Sorted positive crossing frequencies in Hz.
    """
    eigenvalues: np.ndarray = np.linalg.eigvals(hamiltonian)
    imaginary: np.ndarray = eigenvalues[(eigenvalues.imag > 0.0) &
                                        (np.abs(eigenvalues.real) <= 1.0e-6 * np.abs(eigenvalues) + 1.0e-9)]
    crossings: list[float] = list()
    frequency: float
    value: complex
    confirmed: bool
    for frequency in np.sort(imaginary.imag) / (2.0 * np.pi):
        value = complex(evaluate_jmarti_rational_mode_fit(fit, np.asarray((frequency,)))[0])
        if target_real_part:
            confirmed = abs(value.real) <= 1.0e-3 * max(abs(value), level)
        else:
            confirmed = abs(abs(value) / level - 1.0) <= 1.0e-3
        if confirmed and (len(crossings) == 0 or frequency > crossings[-1] * (1.0 + 1.0e-9)):
            crossings.append(float(frequency))
        else:
            pass
    return np.asarray(crossings, dtype=np.float64)


def find_jmarti_unit_gain_crossings_hz(fit: JMartiRationalModeFit, gain: float = 1.0) -> np.ndarray:
    """
    Find every frequency where a proper scalar fit reaches ``|H(jw)| = gain``.

    The real state-space realization (A, B, C, D) of the stored poles and
    residues defines the bounded-real Hamiltonian matrix

    ``M = [[A + B D C / R, B B^T / R], [-C^T C / R, -A^T - C^T D B^T / R]]``

    with ``R = 1 - D^2`` after scaling C and D by ``1/gain``. Its purely
    imaginary eigenvalues ``j w`` are exactly the unit-gain crossings, so the
    check covers all frequencies, including those outside the fitted band
    (Grivet-Talocia; Gustavsen and Semlyen).

    :param fit: Proper scalar fit with real poles and exact conjugate pairs.
    :param gain: Positive gain level whose crossings are requested.
    :return: Sorted positive crossing frequencies in Hz, empty if none.
    :raises ValueError: If the fit is improper or its feedthrough reaches ``gain``.
    """
    direct: float = float(np.real(fit.get_constant_term())) / gain
    if fit.get_proportional_term() == 0.0 and abs(direct) < 1.0:
        pass
    else:
        raise ValueError("JMARTI passivity enforcement requires a proper fit with |D| < 1")
    if fit.get_poles_s().size == 0:
        return np.empty(0, dtype=np.float64)
    else:
        pass
    state: np.ndarray
    b_column: np.ndarray
    c_row: np.ndarray
    state, b_column, c_row = _build_jmarti_real_realization(fit)
    c_row = c_row / gain
    scale: float = 1.0 - direct * direct
    hamiltonian: np.ndarray = np.block([
        [state + (b_column @ c_row) * direct / scale, (b_column @ b_column.T) / scale],
        [-(c_row.T @ c_row) / scale, -state.T - (c_row.T @ b_column.T) * direct / scale],
    ])
    return _keep_imaginary_axis_crossings(fit, hamiltonian, False, gain)


def find_jmarti_real_part_crossings_hz(fit: JMartiRationalModeFit) -> np.ndarray:
    """
    Find every frequency where a proper scalar admittance has ``Re Y(jw) = 0``.

    The zeros of ``Y(s) + Y(-s)`` are the eigenvalues of the positive-real
    Hamiltonian ``[[A - B C / R, -B B^T / R], [C^T C / R, -A^T + C^T B^T / R]]``
    with ``R = 2 D``; its purely imaginary eigenvalues are the crossings at
    every frequency, out of the fitted band too (Grivet-Talocia).

    :param fit: Proper scalar fit with a positive feedthrough ``D``.
    :return: Sorted positive crossing frequencies in Hz, empty if none.
    :raises ValueError: If the fit is improper or ``D <= 0``.
    """
    direct: float = float(np.real(fit.get_constant_term()))
    if fit.get_proportional_term() == 0.0 and direct > 0.0:
        pass
    else:
        raise ValueError("JMARTI Yc passivity requires a proper fit with D > 0")
    if fit.get_poles_s().size == 0:
        return np.empty(0, dtype=np.float64)
    else:
        pass
    state: np.ndarray
    b_column: np.ndarray
    c_row: np.ndarray
    state, b_column, c_row = _build_jmarti_real_realization(fit)
    scale: float = 2.0 * direct
    hamiltonian: np.ndarray = np.block([
        [state - (b_column @ c_row) / scale, -(b_column @ b_column.T) / scale],
        [(c_row.T @ c_row) / scale, -state.T + (c_row.T @ b_column.T) / scale],
    ])
    return _keep_imaginary_axis_crossings(fit, hamiltonian, True, direct)


def _copy_jmarti_fit_with_residues(fit: JMartiRationalModeFit, residues: np.ndarray,
                                   fitted_values: np.ndarray, response_values: np.ndarray) -> JMartiRationalModeFit:
    """
    Copy a fit with corrected residues and errors recomputed on the fitted samples.

    :param fit: Original fit; poles, direct terms and VF metadata are kept.
    :param residues: Corrected residues aligned with the poles.
    :param fitted_values: Corrected response on the fitted samples.
    :param response_values: Fitted target samples.
    :return: Corrected copy; the original fit is not modified.
    """
    target: np.ndarray = np.asarray(response_values, dtype=np.complex128)
    return JMartiRationalModeFit(
        mode_index=fit.get_mode_index(), target_name=fit.get_target_name(), poles_s=fit.get_poles_s(),
        residues=residues, constant_term=fit.get_constant_term(), proportional_term=fit.get_proportional_term(),
        fit_error_rms=float(np.linalg.norm(fitted_values - target) / max(np.linalg.norm(target), 1.0e-16)),
        max_relative_error=float(np.max(np.abs(fitted_values - target) / (np.abs(target) + 1.0e-16))),
        iterations_completed=fit.get_iterations_completed(), converged=fit.get_converged(),
        stable=fit.get_stable())


def _build_jmarti_minimal_change_metric(frequency_hz: Sequence[float], poles_s: np.ndarray
                                        ) -> tuple[JMartiRealPoleBasis, np.ndarray, np.ndarray]:
    """
    Build the response basis over the fitted samples and its minimal-change metric.

    The response change over the fitted samples is linear in the real residue
    coordinates; its Gram matrix (with a tiny ridge) defines the smallest change.

    :param frequency_hz: Fitted sample frequencies in Hz.
    :param poles_s: Fixed poles.
    :return: Basis over the fitted samples, Gram matrix and its Cholesky factor.
    """
    basis: JMartiRealPoleBasis = build_jmarti_real_pole_basis(
        build_jmarti_complex_frequency_points(frequency_hz), poles_s)
    stacked: np.ndarray = np.concatenate((basis.get_basis().real, basis.get_basis().imag), axis=0)
    gram: np.ndarray = stacked.T @ stacked
    gram = gram + 1.0e-12 * max(float(np.trace(gram)) / gram.shape[0], 1.0e-300) * np.eye(gram.shape[0])
    return basis, gram, np.linalg.cholesky(gram)


def _sample_jmarti_bands(fit: JMartiRationalModeFit, crossings_hz: np.ndarray,
                         pole_scale_hz: float) -> list[tuple[np.ndarray, np.ndarray]]:
    """
    Sample the response densely inside every band delimited by crossings.

    Bands run from 0 Hz to the first crossing, between crossings, and from the
    last crossing to three decades above the largest pole scale.

    :param fit: Scalar fit to sample.
    :param crossings_hz: Sorted crossing frequencies in Hz.
    :param pole_scale_hz: Largest pole magnitude in Hz.
    :return: One ``(frequency_hz, response)`` pair per band.
    """
    edges: np.ndarray = np.concatenate((np.zeros(1), crossings_hz))
    bands: list[tuple[np.ndarray, np.ndarray]] = list()
    band: int
    low_hz: float
    high_hz: float
    grid: np.ndarray
    for band in range(edges.size):
        low_hz = float(edges[band])
        if band + 1 < edges.size:
            high_hz = float(edges[band + 1])
        else:
            high_hz = 1.0e3 * max(low_hz, pole_scale_hz)
        grid = np.concatenate((np.asarray((low_hz,)), np.geomspace(
            max(low_hz, 1.0e-6 * max(high_hz, pole_scale_hz)), high_hz, 512)))
        bands.append((grid, evaluate_jmarti_rational_mode_fit(fit, grid)))
    return bands


def _solve_jmarti_minimal_residue_change(lower: np.ndarray, gram: np.ndarray,
                                        gradients: np.ndarray, bounds: np.ndarray) -> np.ndarray:
    """
    Solve ``min d^T Q d`` subject to ``G d <= b`` exactly through its dual.

    With ``P = G Q^-1 G^T = U^T U`` the nonnegative multipliers minimize
    ``||(U/2) lambda + U^-T b||^2`` (an NNLS problem) and the primal step is
    ``d = -Q^-1 G^T lambda / 2``. ``Q`` is the Gram matrix of the response
    change over the fitted samples, so ``d`` is the smallest response change.

    :param lower: Cholesky factor of ``gram``.
    :param gram: Minimal-change metric ``Q``.
    :param gradients: Constraint rows ``G``, one per constraint frequency.
    :param bounds: Constraint right-hand sides ``b``.
    :return: Real coordinate change ``d``.
    """
    whitened: np.ndarray = np.linalg.solve(lower, gradients.T)
    dual: np.ndarray = whitened.T @ whitened
    dual = dual + 1.0e-12 * max(float(np.trace(dual)) / dual.shape[0], 1.0e-300) * np.eye(dual.shape[0])
    upper: np.ndarray = np.linalg.cholesky(dual).T
    multipliers: np.ndarray = nnls(0.5 * upper, -np.linalg.solve(upper.T, bounds))[0]
    return -0.5 * np.linalg.solve(gram, gradients.T @ multipliers)


class JMartiPassivityCriterion(Enum):
    """Scalar passivity property enforced on one modal rational fit."""

    # |H(jw)| <= 1 at every frequency, for propagation functions (Hres).
    BoundedGain = "bounded_gain"
    # Re Y(jw) >= 0 at every frequency, for admittances (Yc).
    PositiveRealPart = "positive_real_part"


def _enforce_jmarti_scalar_passivity(fit: JMartiRationalModeFit,
                                     frequency_hz: Sequence[float],
                                     response_values: np.ndarray,
                                     criterion: JMartiPassivityCriterion,
                                     tolerance: float,
                                     max_iterations: int) -> JMartiRationalModeFit:
    """
    Shared residue-perturbation loop (Gustavsen and Semlyen 2001) for both criteria.

    Poles and direct terms stay fixed. Each iteration locates the bands that
    violate the criterion with the Hamiltonian crossings, takes the worst point
    of every band as a constraint frequency, and applies the smallest change of
    the response over the fitted samples that satisfies the accumulated
    constraints (exact dual NNLS). The bounded gain is checked at
    ``1 - tolerance`` and targeted at ``1 - 2 * tolerance`` (its linearization
    is repeated because ``|H|`` is convex); the real part is checked at ``0``
    and targeted exactly at ``2 * tolerance`` (it is linear in the residues).

    :param fit: Proper scalar fit already validated for the criterion.
    :param frequency_hz: Fitted sample frequencies in Hz.
    :param response_values: Fitted target samples, used for the reported errors.
    :param criterion: Property to enforce.
    :param tolerance: Configured tolerance of that property, used as the margin.
    :param max_iterations: Maximum number of corrections.
    :return: The same fit if it already satisfies the criterion, otherwise a corrected copy.
    :raises ValueError: If the correction does not converge.
    """
    poles: np.ndarray = fit.get_poles_s()
    metric: JMartiRealPoleBasis
    gram: np.ndarray
    lower: np.ndarray
    metric, gram, lower = _build_jmarti_minimal_change_metric(frequency_hz, poles)
    coordinates: np.ndarray = np.real(np.linalg.solve(metric.get_residue_map(), fit.get_residues()))
    direct: complex = complex(fit.get_constant_term())
    pole_scale_hz: float = float(np.max(np.abs(poles))) / (2.0 * np.pi)
    bounded: bool = criterion == JMartiPassivityCriterion.BoundedGain
    check_level: float = 1.0 - tolerance
    constraint_hz: list[float] = list()
    candidate: JMartiRationalModeFit = fit
    iteration: int = 0
    crossings: np.ndarray
    violated: bool
    grid: np.ndarray
    values: np.ndarray
    worst: int
    peak_basis: np.ndarray
    peak_values: np.ndarray
    gradients: np.ndarray
    bounds: np.ndarray
    while True:
        if bounded:
            crossings = find_jmarti_unit_gain_crossings_hz(candidate, check_level)
        else:
            crossings = find_jmarti_real_part_crossings_hz(candidate)
        violated = False
        for grid, values in _sample_jmarti_bands(candidate, crossings, pole_scale_hz):
            if bounded:
                worst = int(np.argmax(np.abs(values)))
                if float(np.abs(values[worst])) > check_level:
                    violated = True
                    constraint_hz.append(float(grid[worst]))
                else:
                    pass
            else:
                worst = int(np.argmin(values.real))
                if float(values[worst].real) < 0.0:
                    violated = True
                    constraint_hz.append(float(grid[worst]))
                else:
                    pass
        if not violated:
            return candidate
        elif iteration == max_iterations:
            if bounded:
                raise ValueError("JMARTI passivity enforcement did not converge; widen the fitting band "
                                 "(for example 0.1 Hz to 100 MHz)")
            else:
                raise ValueError("JMARTI Yc passivity enforcement did not converge; widen the fitting band "
                                 "(for example 0.1 Hz to 100 MHz)")
        else:
            pass
        peak_basis = build_jmarti_real_pole_basis(
            build_jmarti_complex_frequency_points(np.asarray(constraint_hz)), poles).get_basis()
        peak_values = peak_basis @ coordinates + direct
        if bounded:
            # d|H| = Re(conj(H)/|H| phi) d, so |H| + g d <= 1 - 2 tol.
            gradients = np.real(np.conj(peak_values / np.abs(peak_values))[:, None] * peak_basis)
            bounds = (1.0 - 2.0 * tolerance) - np.abs(peak_values)
        else:
            # Re Y is linear in the coordinates: -Re(phi) d <= Re(Y) - 2 tol is exact.
            gradients = -np.real(peak_basis)
            bounds = np.real(peak_values) - 2.0 * tolerance
        coordinates = coordinates + _solve_jmarti_minimal_residue_change(lower, gram, gradients, bounds)
        candidate = _copy_jmarti_fit_with_residues(
            fit, metric.get_residue_map() @ coordinates, metric.get_basis() @ coordinates + direct, response_values)
        iteration += 1


def enforce_jmarti_hres_passivity(fit: JMartiRationalModeFit,
                                  frequency_hz: Sequence[float],
                                  response_values: np.ndarray,
                                  options: JMartiFitOptions | None = None,
                                  max_iterations: int = 20) -> JMartiRationalModeFit:
    """
    Enforce ``|Hres(jw)| <= 1`` for all frequencies by minimal residue changes.

    The configured Hres gain tolerance is the slack of the sampled check and the
    margin kept below unity here (checked at ``1 - tol``, targeted at ``1 - 2 tol``).

    :param fit: Proper scalar Hres fit with ``|D| < 1``.
    :param frequency_hz: Fitted sample frequencies in Hz.
    :param response_values: Fitted target samples, used for the reported errors.
    :param options: Optional user-configurable JMARTI fitting options.
    :param max_iterations: Maximum number of linearized corrections.
    :return: The same fit if already bounded, otherwise a corrected copy.
    :raises ValueError: If the fit is improper or the correction does not converge.
    """
    resolved_options: JMartiFitOptions = JMartiFitOptions() if options is None else options
    tolerance: float = resolved_options.get_passivity_maximum_hres_gain_tolerance()
    if fit.get_proportional_term() == 0.0 and abs(fit.get_constant_term()) < 1.0 - tolerance:
        pass
    else:
        raise ValueError("JMARTI passivity enforcement requires a proper fit with |D| < 1")
    if fit.get_poles_s().size == 0:
        return fit
    else:
        return _enforce_jmarti_scalar_passivity(fit, frequency_hz, response_values,
                                                JMartiPassivityCriterion.BoundedGain, tolerance, max_iterations)


def enforce_jmarti_yc_passivity(fit: JMartiRationalModeFit,
                                frequency_hz: Sequence[float],
                                response_values: np.ndarray,
                                options: JMartiFitOptions | None = None,
                                max_iterations: int = 20) -> JMartiRationalModeFit:
    """
    Enforce ``Re Yc(jw) >= 0`` for all frequencies by minimal residue changes.

    The configured Yc tolerance is the negativity slack of the sampled check and
    the margin kept above zero here (checked at ``0``, targeted at ``2 tol``).

    :param fit: Proper scalar Yc fit with ``D > 0``.
    :param frequency_hz: Fitted sample frequencies in Hz.
    :param response_values: Fitted target samples, used for the reported errors.
    :param options: Optional user-configurable JMARTI fitting options.
    :param max_iterations: Maximum number of corrections.
    :return: The same fit if already positive-real, otherwise a corrected copy.
    :raises ValueError: If the fit is improper, ``D <= 0`` or no convergence.
    """
    resolved_options: JMartiFitOptions = JMartiFitOptions() if options is None else options
    if fit.get_proportional_term() == 0.0 and float(np.real(fit.get_constant_term())) > 0.0:
        pass
    else:
        raise ValueError("JMARTI Yc passivity requires a proper fit with D > 0")
    if fit.get_poles_s().size == 0:
        return fit
    else:
        return _enforce_jmarti_scalar_passivity(fit, frequency_hz, response_values,
                                                JMartiPassivityCriterion.PositiveRealPart,
                                                resolved_options.get_passivity_minimum_real_yc_tolerance(),
                                                max_iterations)


def build_jmarti_passivity_frequency_grid(low_hz: float,
                                          high_hz: float,
                                          sample_count: int) -> np.ndarray:
    """
    Build one dense frequency grid for passivity checks.

    :param low_hz: Lower frequency in Hz.
    :param high_hz: Upper frequency in Hz.
    :param sample_count: Number of samples requested by the user.
    :return: Dense logarithmic or affine frequency grid.
    """
    if low_hz > 0.0:
        return np.logspace(np.log10(low_hz), np.log10(high_hz), sample_count, dtype=np.float64)
    else:
        return np.linspace(low_hz, high_hz, sample_count, dtype=np.float64)


def evaluate_jmarti_mode_passivity(fit: JMartiRationalModeFit,
                                   frequency_hz: Sequence[float],
                                   options: JMartiFitOptions | None = None) -> JMartiModePassivityReport:
    """
    Evaluate one scalar JMARTI mode on a dense frequency grid.

    ``Yc`` is checked through its minimum real part, while propagation-like
    targets such as ``Hres`` are checked through their maximum gain.

    :param fit: Scalar rational fit.
    :param frequency_hz: Dense frequency grid in Hz.
    :param options: Optional user-configurable JMARTI fitting options.
    :return: Scalar passivity/boundedness report.
    """
    resolved_options: JMartiFitOptions = JMartiFitOptions() if options is None else options
    response_values: np.ndarray = evaluate_jmarti_rational_mode_fit(fit, frequency_hz)
    real_part: np.ndarray = np.real(response_values)
    gain: np.ndarray = np.abs(response_values)
    minimum_real_index: int = int(np.argmin(real_part))
    maximum_gain_index: int = int(np.argmax(gain))
    minimum_real_part: float = float(real_part[minimum_real_index])
    maximum_gain: float = float(gain[maximum_gain_index])
    passes_real_part_check: bool = minimum_real_part >= -resolved_options.get_passivity_minimum_real_yc_tolerance()
    passes_gain_check: bool = maximum_gain <= 1.0 + resolved_options.get_passivity_maximum_hres_gain_tolerance()

    if fit.get_target_name() == 'Yc':
        passes_gain_check = True
    else:
        pass

    if fit.get_target_name() == 'Hres':
        passes_real_part_check = True
    else:
        pass

    return JMartiModePassivityReport(
        mode_index=fit.get_mode_index(),
        target_name=fit.get_target_name(),
        minimum_real_part=minimum_real_part,
        maximum_gain=maximum_gain,
        minimum_real_frequency_hz=float(np.asarray(frequency_hz, dtype=np.float64)[minimum_real_index]),
        maximum_gain_frequency_hz=float(np.asarray(frequency_hz, dtype=np.float64)[maximum_gain_index]),
        passes_real_part_check=passes_real_part_check,
        passes_gain_check=passes_gain_check,
    )


def evaluate_jmarti_passivity_report(fits: Sequence[JMartiRationalModeFit],
                                     low_hz: float,
                                     high_hz: float,
                                     options: JMartiFitOptions | None = None) -> JMartiPassivityReport:
    """
    Evaluate passivity-like metrics for a set of scalar JMARTI fits.

    :param fits: Scalar rational fits to inspect.
    :param low_hz: Lower frequency of the dense check grid.
    :param high_hz: Upper frequency of the dense check grid.
    :param options: Optional user-configurable JMARTI fitting options.
    :return: Aggregate passivity report.
    """
    resolved_options: JMartiFitOptions = JMartiFitOptions() if options is None else options
    frequency_hz: np.ndarray = build_jmarti_passivity_frequency_grid(
        low_hz=float(low_hz),
        high_hz=float(high_hz),
        sample_count=resolved_options.get_passivity_frequency_sample_count(),
    )
    reports: list[JMartiModePassivityReport] = list()
    fit_index: int = 0

    while fit_index < len(fits):
        reports.append(
            evaluate_jmarti_mode_passivity(
                fit=fits[fit_index],
                frequency_hz=frequency_hz,
                options=resolved_options,
            )
        )
        fit_index += 1

    return JMartiPassivityReport(frequency_hz=frequency_hz, mode_reports=reports)
