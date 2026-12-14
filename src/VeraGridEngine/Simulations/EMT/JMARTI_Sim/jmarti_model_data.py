# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from enum import Enum
from typing import Sequence

import numpy as np


class JMartiSampleSource(Enum):
    """Acquisition route of declared samples, not a certificate of their physics."""

    Unspecified = "Unspecified"
    OverheadGeometrySweep = "Overhead geometry sweep"
    NominalPhaseRlgc = "Nominal phase RLGC"
    SequenceRlgc = "Sequence RLGC"
    UndergroundSequenceRlgc = "Underground sequence RLGC"
    ImportedFrequencyMatrices = "Imported frequency matrices"


class JMartiRationalModeFit:
    """
    Scalar rational fit of one JMARTI modal target.

    The first JMARTI implementation fits each modal channel independently. The
    object stores the resulting pole-residue form together with explicit error
    metrics so later passivity and runtime stages can inspect the fit quality.
    """

    __slots__ = (
        '_mode_index',
        '_target_name',
        '_poles_s',
        '_residues',
        '_constant_term',
        '_proportional_term',
        '_fit_error_rms',
        '_max_relative_error',
        '_iterations_completed',
        '_converged',
        '_stable',
    )

    def __init__(self,
                 mode_index: int,
                 target_name: str,
                 poles_s: np.ndarray,
                 residues: np.ndarray,
                 constant_term: complex,
                 proportional_term: complex,
                 fit_error_rms: float,
                 max_relative_error: float,
                 iterations_completed: int,
                 converged: bool,
                 stable: bool) -> None:
        """
        Store one scalar rational fit.

        :param mode_index: Modal channel index.
        :param target_name: Modal target name.
        :param poles_s: Fitted continuous-time poles.
        :param residues: Fitted residues paired with ``poles_s``.
        :param constant_term: Constant term of the rational fit.
        :param proportional_term: Proportional ``s`` term of the rational fit.
        :param fit_error_rms: Global relative RMS fit error.
        :param max_relative_error: Maximum pointwise relative fit error.
        :param iterations_completed: Iterations of the selected offline fitting algorithm.
        :param converged: Whether that algorithm met its numerical stopping criterion.
        :param stable: Whether every fitted pole lies in the left half-plane.
        :return: None.
        """
        self._mode_index: int = int(mode_index)
        self._target_name: str = str(target_name)
        self._poles_s: np.ndarray = np.asarray(poles_s, dtype=np.complex128)
        self._residues: np.ndarray = np.asarray(residues, dtype=np.complex128)
        self._constant_term: complex = complex(constant_term)
        self._proportional_term: complex = complex(proportional_term)
        self._fit_error_rms: float = float(fit_error_rms)
        self._max_relative_error: float = float(max_relative_error)
        self._iterations_completed: int = int(iterations_completed)
        self._converged: bool = bool(converged)
        self._stable: bool = bool(stable)

    def get_mode_index(self) -> int:
        """
        Return the modal channel index.

        :return: Modal channel index.
        """
        return self._mode_index

    def get_target_name(self) -> str:
        """
        Return the modal target name.

        :return: Modal target name.
        """
        return self._target_name

    def get_poles_s(self) -> np.ndarray:
        """
        Return the fitted continuous-time poles.

        :return: Complex pole vector.
        """
        return self._poles_s

    def get_residues(self) -> np.ndarray:
        """
        Return the fitted residues.

        :return: Complex residue vector.
        """
        return self._residues

    def get_constant_term(self) -> complex:
        """
        Return the fitted constant term.

        :return: Complex constant term.
        """
        return self._constant_term

    def get_proportional_term(self) -> complex:
        """
        Return the fitted proportional term.

        :return: Complex proportional term.
        """
        return self._proportional_term

    def get_fit_error_rms(self) -> float:
        """
        Return the relative RMS fit error.

        :return: Relative RMS fit error.
        """
        return self._fit_error_rms

    def get_max_relative_error(self) -> float:
        """
        Return the maximum pointwise relative fit error.

        :return: Maximum relative fit error.
        """
        return self._max_relative_error

    def get_iterations_completed(self) -> int:
        """
        Return the iterations performed by the selected offline fitting algorithm.

        :return: Completed iteration count.
        """
        return self._iterations_completed

    def get_converged(self) -> bool:
        """
        Return whether the selected offline fitting algorithm converged.

        :return: Boolean convergence flag.
        """
        return self._converged

    def get_stable(self) -> bool:
        """
        Return whether every fitted pole is stable.

        :return: Boolean stability flag.
        """
        return self._stable


class JMartiModeDelayEstimate:
    """
    Delay estimate of one modal propagation channel.
    """

    __slots__ = (
        '_mode_index',
        '_tau_s',
        '_rms_phase_error_rad',
    )

    def __init__(self, mode_index: int, tau_s: float, rms_phase_error_rad: float) -> None:
        """
        Store one modal delay estimate.

        :param mode_index: Modal channel index.
        :param tau_s: Estimated pure delay in seconds.
        :param rms_phase_error_rad: RMS residual of the affine phase fit.
        :return: None.
        """
        self._mode_index: int = int(mode_index)
        self._tau_s: float = float(tau_s)
        self._rms_phase_error_rad: float = float(rms_phase_error_rad)

    def get_mode_index(self) -> int:
        """
        Return the modal channel index.

        :return: Modal channel index.
        """
        return self._mode_index

    def get_tau_s(self) -> float:
        """
        Return the estimated delay in seconds.

        :return: Delay in seconds.
        """
        return self._tau_s

    def get_rms_phase_error_rad(self) -> float:
        """
        Return the RMS residual of the affine phase fit.

        :return: RMS residual in radians.
        """
        return self._rms_phase_error_rad


class JMartiModePassivityReport:
    """
    Passivity-like and boundedness metrics for one scalar JMARTI mode.

    The first JMARTI implementation treats the modal channels independently. For
    that reason the physical admissibility checks are also scalar per mode:
    ``Re(Yc)`` must remain non-negative within tolerance and ``|Hres|`` must not
    exceed one beyond the configured slack.
    """

    __slots__ = (
        '_mode_index',
        '_target_name',
        '_minimum_real_part',
        '_maximum_gain',
        '_minimum_real_frequency_hz',
        '_maximum_gain_frequency_hz',
        '_passes_real_part_check',
        '_passes_gain_check',
    )

    def __init__(self,
                 mode_index: int,
                 target_name: str,
                 minimum_real_part: float,
                 maximum_gain: float,
                 minimum_real_frequency_hz: float,
                 maximum_gain_frequency_hz: float,
                 passes_real_part_check: bool,
                 passes_gain_check: bool) -> None:
        """
        Store one scalar passivity/boundedness report.

        :param mode_index: Modal channel index.
        :param target_name: Scalar target name.
        :param minimum_real_part: Minimum sampled real part.
        :param maximum_gain: Maximum sampled magnitude.
        :param minimum_real_frequency_hz: Frequency where the minimum real part occurs.
        :param maximum_gain_frequency_hz: Frequency where the maximum gain occurs.
        :param passes_real_part_check: Whether the real-part test passes.
        :param passes_gain_check: Whether the gain test passes.
        :return: None.
        """
        self._mode_index: int = int(mode_index)
        self._target_name: str = str(target_name)
        self._minimum_real_part: float = float(minimum_real_part)
        self._maximum_gain: float = float(maximum_gain)
        self._minimum_real_frequency_hz: float = float(minimum_real_frequency_hz)
        self._maximum_gain_frequency_hz: float = float(maximum_gain_frequency_hz)
        self._passes_real_part_check: bool = bool(passes_real_part_check)
        self._passes_gain_check: bool = bool(passes_gain_check)

    def get_mode_index(self) -> int:
        """
        Return the modal channel index.

        :return: Modal channel index.
        """
        return self._mode_index

    def get_target_name(self) -> str:
        """
        Return the scalar target name.

        :return: Scalar target name.
        """
        return self._target_name

    def get_minimum_real_part(self) -> float:
        """
        Return the minimum sampled real part.

        :return: Minimum sampled real part.
        """
        return self._minimum_real_part

    def get_maximum_gain(self) -> float:
        """
        Return the maximum sampled magnitude.

        :return: Maximum sampled magnitude.
        """
        return self._maximum_gain

    def get_minimum_real_frequency_hz(self) -> float:
        """
        Return the frequency where the minimum real part occurs.

        :return: Frequency in Hz.
        """
        return self._minimum_real_frequency_hz

    def get_maximum_gain_frequency_hz(self) -> float:
        """
        Return the frequency where the maximum magnitude occurs.

        :return: Frequency in Hz.
        """
        return self._maximum_gain_frequency_hz

    def get_passes_real_part_check(self) -> bool:
        """
        Return whether the real-part admissibility test passes.

        :return: Boolean state.
        """
        return self._passes_real_part_check

    def get_passes_gain_check(self) -> bool:
        """
        Return whether the gain admissibility test passes.

        :return: Boolean state.
        """
        return self._passes_gain_check


class JMartiPassivityReport:
    """
    Aggregate passivity-like report for a set of scalar JMARTI fits.
    """

    __slots__ = (
        '_frequency_hz',
        '_mode_reports',
    )

    def __init__(self, frequency_hz: np.ndarray, mode_reports: Sequence[JMartiModePassivityReport]) -> None:
        """
        Store one aggregate passivity report.

        :param frequency_hz: Dense frequency grid used for the checks.
        :param mode_reports: Per-mode admissibility reports.
        :return: None.
        """
        self._frequency_hz: np.ndarray = np.asarray(frequency_hz, dtype=np.float64)
        self._mode_reports: tuple[JMartiModePassivityReport, ...] = tuple(mode_reports)

    def get_frequency_hz(self) -> np.ndarray:
        """
        Return the dense frequency grid used for the checks.

        :return: Dense frequency grid in Hz.
        """
        return self._frequency_hz

    def get_mode_reports(self) -> tuple[JMartiModePassivityReport, ...]:
        """
        Return the per-mode reports.

        :return: Per-mode report tuple.
        """
        return self._mode_reports

    def get_all_checks_pass(self) -> bool:
        """
        Return whether every mode passes its admissibility checks.

        :return: Boolean global status.
        """
        report_index: int = 0

        while report_index < len(self._mode_reports):
            report: JMartiModePassivityReport = self._mode_reports[report_index]

            if report.get_passes_real_part_check() and report.get_passes_gain_check():
                pass
            else:
                return False

            report_index += 1

        return True


class JMartiFitBundle:
    """
    Aggregated offline JMARTI fitting product ready for runtime conversion.

    The fitting pipeline produces modal preprocessing, per-mode delay estimates,
    per-mode rational fits and optional passivity diagnostics. This object keeps
    those pieces together under one typed interface before the EMT runtime layer
    discretizes and consumes them.
    """

    __slots__ = (
        '_frequency_hz',
        '_line_length_m',
        '_phase_labels',
        '_modal_transform',
        '_modal_transform_inv',
        '_reference_frequency_hz',
        '_decoupling_error_z',
        '_decoupling_error_y',
        '_mode_delays',
        '_yc_fits',
        '_hres_fits',
        '_passivity_report',
        '_sample_source',
    )

    def __init__(self,
                 frequency_hz: np.ndarray,
                 line_length_m: float,
                 phase_labels: tuple[str, ...],
                 modal_transform: np.ndarray,
                 modal_transform_inv: np.ndarray,
                 reference_frequency_hz: float,
                 decoupling_error_z: np.ndarray,
                 decoupling_error_y: np.ndarray,
                 mode_delays: Sequence[JMartiModeDelayEstimate],
                 yc_fits: Sequence[JMartiRationalModeFit],
                 hres_fits: Sequence[JMartiRationalModeFit],
                 passivity_report: JMartiPassivityReport | None,
                 sample_source: JMartiSampleSource = JMartiSampleSource.Unspecified) -> None:
        """
        Store one complete offline JMARTI fitting bundle.

        :param frequency_hz: Frequency grid in Hz.
        :param line_length_m: Line length in meters.
        :param phase_labels: Ordered phase labels.
        :param modal_transform: Frozen modal transform.
        :param modal_transform_inv: Inverse frozen modal transform.
        :param reference_frequency_hz: Frequency used to freeze the modal basis.
        :param decoupling_error_z: Off-diagonal Z decoupling errors.
        :param decoupling_error_y: Off-diagonal Y decoupling errors.
        :param mode_delays: Modal delay estimates.
        :param yc_fits: Scalar rational fits of ``Yc`` per mode.
        :param hres_fits: Scalar rational fits of ``Hres`` per mode.
        :param passivity_report: Optional passivity report.
        :param sample_source: Declared acquisition route, without implied physical validation.
        :return: None.
        """
        self._frequency_hz: np.ndarray = np.asarray(frequency_hz, dtype=np.float64)
        self._line_length_m: float = float(line_length_m)
        self._phase_labels: tuple[str, ...] = phase_labels
        self._modal_transform: np.ndarray = np.asarray(modal_transform, dtype=np.complex128)
        self._modal_transform_inv: np.ndarray = np.asarray(modal_transform_inv, dtype=np.complex128)
        self._reference_frequency_hz: float = float(reference_frequency_hz)
        self._decoupling_error_z: np.ndarray = np.asarray(decoupling_error_z, dtype=np.float64)
        self._decoupling_error_y: np.ndarray = np.asarray(decoupling_error_y, dtype=np.float64)
        self._mode_delays: tuple[JMartiModeDelayEstimate, ...] = tuple(mode_delays)
        self._yc_fits: tuple[JMartiRationalModeFit, ...] = tuple(yc_fits)
        self._hres_fits: tuple[JMartiRationalModeFit, ...] = tuple(hres_fits)
        self._passivity_report: JMartiPassivityReport | None = passivity_report
        self._sample_source: JMartiSampleSource = sample_source

    def get_frequency_hz(self) -> np.ndarray:
        """
        Return the fitted frequency grid.

        :return: Frequency grid in Hz.
        """
        return self._frequency_hz

    def get_line_length_m(self) -> float:
        """
        Return the line length in meters.

        :return: Line length in meters.
        """
        return self._line_length_m

    def get_phase_labels(self) -> tuple[str, ...]:
        """
        Return the ordered phase labels.

        :return: Ordered phase-label tuple.
        """
        return self._phase_labels

    def get_modal_transform(self) -> np.ndarray:
        """
        Return the frozen modal transform.

        :return: Complex modal transform.
        """
        return self._modal_transform

    def get_modal_transform_inv(self) -> np.ndarray:
        """
        Return the inverse frozen modal transform.

        :return: Inverse modal transform.
        """
        return self._modal_transform_inv

    def get_reference_frequency_hz(self) -> float:
        """
        Return the frequency used to freeze the modal basis.

        :return: Reference frequency in Hz.
        """
        return self._reference_frequency_hz

    def get_decoupling_error_z(self) -> np.ndarray:
        """
        Return the off-diagonal Z decoupling errors.

        :return: Real-valued Z decoupling error vector.
        """
        return self._decoupling_error_z

    def get_decoupling_error_y(self) -> np.ndarray:
        """
        Return the off-diagonal Y decoupling errors.

        :return: Real-valued Y decoupling error vector.
        """
        return self._decoupling_error_y

    def get_mode_delays(self) -> tuple[JMartiModeDelayEstimate, ...]:
        """
        Return the modal delay estimates.

        :return: Per-mode delay tuple.
        """
        return self._mode_delays

    def get_yc_fits(self) -> tuple[JMartiRationalModeFit, ...]:
        """
        Return the scalar ``Yc`` fits.

        :return: Per-mode ``Yc`` fit tuple.
        """
        return self._yc_fits

    def get_hres_fits(self) -> tuple[JMartiRationalModeFit, ...]:
        """
        Return the scalar ``Hres`` fits.

        :return: Per-mode ``Hres`` fit tuple.
        """
        return self._hres_fits

    def get_passivity_report(self) -> JMartiPassivityReport | None:
        """
        Return the optional passivity report.

        :return: Passivity report or ``None``.
        """
        return self._passivity_report

    def get_mode_count(self) -> int:
        """
        Return the modal order of the fit bundle.

        :return: Number of modes.
        """
        return int(len(self._mode_delays))

    def get_sample_source(self) -> JMartiSampleSource:
        """Return the declared sample acquisition route, not a validation status.

        :return: Acquisition category retained from preprocessing or native input.
        """
        return self._sample_source


class JMartiDiscretization(Enum):
    """Convention used by stored modal coefficients and direct terms."""

    ZeroOrderHold = "Zero-order hold"
    Trapezoidal = "Trapezoidal"


class JMartiModeRuntimeData:
    """
    Discrete-time runtime coefficients of one scalar JMARTI modal channel.

    The EMT runtime will later consume these coefficients directly instead of
    re-discretizing every pole on the fly. This keeps the time-stepping loop as
    lean as possible.
    """

    __slots__ = (
        '_mode_index',
        '_tau_s',
        '_delay_step_count',
        '_residual_delay_s',
        '_yc_poles_s',
        '_yc_residues',
        '_yc_constant_term',
        '_yc_proportional_term',
        '_hres_poles_s',
        '_hres_residues',
        '_hres_constant_term',
        '_hres_proportional_term',
        '_yc_alpha',
        '_yc_beta',
        '_hres_alpha',
        '_hres_beta',
    )

    def __init__(self,
                 mode_index: int,
                 tau_s: float,
                 delay_step_count: int,
                 residual_delay_s: float,
                 yc_poles_s: np.ndarray,
                 yc_residues: np.ndarray,
                 yc_constant_term: complex,
                 yc_proportional_term: complex,
                 hres_poles_s: np.ndarray,
                 hres_residues: np.ndarray,
                 hres_constant_term: complex,
                 hres_proportional_term: complex,
                 yc_alpha: np.ndarray,
                 yc_beta: np.ndarray,
                 hres_alpha: np.ndarray,
                 hres_beta: np.ndarray) -> None:
        """
        Store one discretized modal runtime record.

        :param mode_index: Modal channel index.
        :param tau_s: Estimated pure delay in seconds.
        :param delay_step_count: Integer delay in EMT steps.
        :param residual_delay_s: Remaining sub-step delay in seconds.
        :param yc_poles_s: Continuous-time poles of ``Yc``.
        :param yc_residues: Residues of ``Yc``.
        :param yc_constant_term: Constant term of ``Yc``.
        :param yc_proportional_term: Proportional term of ``Yc``.
        :param hres_poles_s: Continuous-time poles of ``Hres``.
        :param hres_residues: Residues of ``Hres``.
        :param hres_constant_term: Constant term of ``Hres``.
        :param hres_proportional_term: Proportional term of ``Hres``.
        :param yc_alpha: Trapezoidal discrete state-transition multipliers of ``Yc``.
        :param yc_beta: Trapezoidal discrete input gains of ``Yc``.
        :param hres_alpha: Trapezoidal discrete state-transition multipliers of ``Hres``.
        :param hres_beta: Trapezoidal discrete input gains of ``Hres``.
        :return: None.
        """
        self._mode_index: int = int(mode_index)
        self._tau_s: float = float(tau_s)
        self._delay_step_count: int = int(delay_step_count)
        self._residual_delay_s: float = float(residual_delay_s)
        self._yc_poles_s: np.ndarray = np.asarray(yc_poles_s, dtype=np.complex128)
        self._yc_residues: np.ndarray = np.asarray(yc_residues, dtype=np.complex128)
        self._yc_constant_term: complex = complex(yc_constant_term)
        self._yc_proportional_term: complex = complex(yc_proportional_term)
        self._hres_poles_s: np.ndarray = np.asarray(hres_poles_s, dtype=np.complex128)
        self._hres_residues: np.ndarray = np.asarray(hres_residues, dtype=np.complex128)
        self._hres_constant_term: complex = complex(hres_constant_term)
        self._hres_proportional_term: complex = complex(hres_proportional_term)
        self._yc_alpha: np.ndarray = np.asarray(yc_alpha, dtype=np.complex128)
        self._yc_beta: np.ndarray = np.asarray(yc_beta, dtype=np.complex128)
        self._hres_alpha: np.ndarray = np.asarray(hres_alpha, dtype=np.complex128)
        self._hres_beta: np.ndarray = np.asarray(hres_beta, dtype=np.complex128)

    def get_mode_index(self) -> int:
        """
        Return the modal channel index.

        :return: Modal channel index.
        """
        return self._mode_index

    def get_tau_s(self) -> float:
        """
        Return the pure delay in seconds.

        :return: Pure delay in seconds.
        """
        return self._tau_s

    def get_delay_step_count(self) -> int:
        """
        Return the integer delay in EMT steps.

        :return: Integer delay in EMT steps.
        """
        return self._delay_step_count

    def get_residual_delay_s(self) -> float:
        """
        Return the unresolved sub-step delay in seconds.

        :return: Residual delay in seconds.
        """
        return self._residual_delay_s

    def get_yc_poles_s(self) -> np.ndarray:
        """
        Return the continuous-time poles of ``Yc``.

        :return: Complex pole vector of ``Yc``.
        """
        return self._yc_poles_s

    def get_yc_residues(self) -> np.ndarray:
        """
        Return the residues of ``Yc``.

        :return: Complex residue vector of ``Yc``.
        """
        return self._yc_residues

    def get_yc_constant_term(self) -> complex:
        """
        Return the constant term of ``Yc``.

        :return: Complex constant term of ``Yc``.
        """
        return self._yc_constant_term

    def get_yc_proportional_term(self) -> complex:
        """
        Return the proportional term of ``Yc``.

        :return: Complex proportional term of ``Yc``.
        """
        return self._yc_proportional_term

    def get_hres_poles_s(self) -> np.ndarray:
        """
        Return the continuous-time poles of ``Hres``.

        :return: Complex pole vector of ``Hres``.
        """
        return self._hres_poles_s

    def get_hres_residues(self) -> np.ndarray:
        """
        Return the residues of ``Hres``.

        :return: Complex residue vector of ``Hres``.
        """
        return self._hres_residues

    def get_hres_constant_term(self) -> complex:
        """
        Return the constant term of ``Hres``.

        :return: Complex constant term of ``Hres``.
        """
        return self._hres_constant_term

    def get_hres_proportional_term(self) -> complex:
        """
        Return the proportional term of ``Hres``.

        :return: Complex proportional term of ``Hres``.
        """
        return self._hres_proportional_term

    def get_yc_alpha(self) -> np.ndarray:
        """
        Return the stored discrete state-transition multipliers of ``Yc``.

        :return: Complex transition multipliers.
        """
        return self._yc_alpha

    def get_yc_beta(self) -> np.ndarray:
        """
        Return the stored discrete input gains of ``Yc``.

        :return: Complex input gains.
        """
        return self._yc_beta

    def get_hres_alpha(self) -> np.ndarray:
        """
        Return the stored discrete state-transition multipliers of ``Hres``.

        :return: Complex transition multipliers.
        """
        return self._hres_alpha

    def get_hres_beta(self) -> np.ndarray:
        """
        Return the stored discrete input gains of ``Hres``.

        :return: Complex input gains.
        """
        return self._hres_beta


class JMartiRuntimeData:
    """
    Runtime-ready discrete JMARTI data built from one offline fit bundle.
    """

    __slots__ = (
        '_time_step_s',
        '_line_length_m',
        '_phase_labels',
        '_modal_transform',
        '_modal_transform_inv',
        '_reference_frequency_hz',
        '_mode_data',
        '_discretization',
    )

    def __init__(self,
                 time_step_s: float,
                 line_length_m: float,
                 phase_labels: tuple[str, ...],
                 modal_transform: np.ndarray,
                 modal_transform_inv: np.ndarray,
                 reference_frequency_hz: float,
                 mode_data: tuple[JMartiModeRuntimeData, ...],
                 discretization: JMartiDiscretization = JMartiDiscretization.ZeroOrderHold) -> None:
        """
        Store one runtime-ready JMARTI dataset.

        :param time_step_s: EMT time step in seconds.
        :param line_length_m: Line length in meters.
        :param phase_labels: Ordered phase labels.
        :param modal_transform: Frozen modal transform.
        :param modal_transform_inv: Inverse frozen modal transform.
        :param reference_frequency_hz: Frequency used to freeze the modal basis.
        :param mode_data: Discrete modal runtime data.
        :param discretization: Stored coefficient convention; legacy records use ZOH.
        :return: None.
        """
        self._time_step_s: float = float(time_step_s)
        self._line_length_m: float = float(line_length_m)
        self._phase_labels: tuple[str, ...] = phase_labels
        self._modal_transform: np.ndarray = np.asarray(modal_transform, dtype=np.complex128)
        self._modal_transform_inv: np.ndarray = np.asarray(modal_transform_inv, dtype=np.complex128)
        self._reference_frequency_hz: float = float(reference_frequency_hz)
        self._mode_data: tuple[JMartiModeRuntimeData, ...] = mode_data
        self._discretization: JMartiDiscretization = discretization

    def get_discretization(self) -> JMartiDiscretization:
        """Return the stored coefficient convention.

        :return: Discretization used for the modal coefficients and direct terms.
        """
        return self._discretization

    def get_time_step_s(self) -> float:
        """
        Return the EMT time step in seconds.

        :return: EMT time step in seconds.
        """
        return self._time_step_s

    def get_mode_data(self) -> tuple[JMartiModeRuntimeData, ...]:
        """
        Return the discrete modal runtime records.

        :return: Modal runtime tuple.
        """
        return self._mode_data

    def get_modal_transform(self) -> np.ndarray:
        """
        Return Tv, the map from modal to phase voltages.

        :return: Complex modal transform.
        """
        return self._modal_transform

    def get_modal_transform_inv(self) -> np.ndarray:
        """
        Return Tv^-1; its transpose maps modal currents to phase currents.

        :return: Inverse modal transform.
        """
        return self._modal_transform_inv

    def get_line_length_m(self) -> float:
        """
        Return the line length in meters.

        :return: Line length in meters.
        """
        return self._line_length_m

    def get_phase_labels(self) -> tuple[str, ...]:
        """
        Return the ordered phase labels.

        :return: Ordered phase-label tuple.
        """
        return self._phase_labels

    def get_reference_frequency_hz(self) -> float:
        """
        Return the modal-reference frequency.

        :return: Reference frequency in Hz.
        """
        return self._reference_frequency_hz

    def get_mode_count(self) -> int:
        """
        Return the number of modes.

        :return: Number of modes.
        """
        return int(len(self._mode_data))
