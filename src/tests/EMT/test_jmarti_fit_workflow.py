# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
import VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_model_data as line_data
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import LogSeverity
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_bundle import build_jmarti_fit_bundle
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_modal_processing import (
    JMartiModalSamples, JMartiModeDelayEstimate,
)
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import JMartiRationalModeFit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import evaluate_jmarti_rational_mode_fit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_vector_fit import build_jmarti_mode_vector_fit
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_loewner_seed import build_jmarti_mode_loewner_seed
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import find_jmarti_unit_gain_crossings_hz
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import find_jmarti_real_part_crossings_hz
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_passivity import (
    JMartiPassivityReport, evaluate_jmarti_passivity_report,
)
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_options import JMartiFitOptions
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_workflow import build_jmarti_fit_bundle_from_frequency_samples
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_workflow import build_jmarti_frequency_samples_from_line
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_frequency_samples import (
    JMartiFrequencySamples, build_jmarti_frequency_samples, build_jmarti_frequency_subset,
)
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_modal_processing import build_jmarti_modal_samples
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_fit_workflow import load_jmarti_frequency_samples_from_npz


def test_jmarti_default_fit_preserves_imported_dc_sample(tmp_path: Path) -> None:
    """Keep valid positive-loss DC data in the automatic physical fit.

    :param tmp_path: Isolated directory for the public imported-data workflow.
    :return: None; source bytes, sample identity and declared order are checked.
    """
    source: Path = tmp_path / "dc-rlgc.npz"
    frequency: np.ndarray = np.linspace(0.0, 600.0, 13)
    omega: np.ndarray = 2.0 * np.pi * frequency
    # Positive shunt conductance keeps both modal roots finite at DC, so a
    # rejection here cannot be attributed to a lossless zero-frequency limit.
    z: np.ndarray = (2.0e-7 + 1j * omega * 4.0e-9)[:, None, None]
    y: np.ndarray = (4.0e-8 + 1j * omega * 5.0e-9)[:, None, None]
    np.savez(source, frequency_hz=frequency, z_per_length=z, y_per_length=y,
             phase_labels=np.asarray(("A",)), line_length_m=1000.0)
    original: bytes = source.read_bytes()
    samples: JMartiFrequencySamples = load_jmarti_frequency_samples_from_npz(
        str(source), phase_n=False, phase_a=True, phase_b=False, phase_c=False)
    options: JMartiFitOptions = JMartiFitOptions(
        forced_model_order=1, maximum_model_order=1,
        passivity_frequency_sample_count=8)
    bundle: line_data.JMartiFitBundle
    try:
        bundle = build_jmarti_fit_bundle_from_frequency_samples(samples, options)
    finally:
        # Import and fitting must not rewrite the user's archive, including
        # when an intermediate numerical stage rejects an otherwise valid grid.
        assert source.read_bytes() == original
    np.testing.assert_array_equal(samples.get_frequency_hz(), frequency)
    np.testing.assert_array_equal(bundle.get_frequency_hz(), frequency)
    assert bundle.get_sample_source() is samples.get_sample_source()
    assert not np.any(bundle.get_modal_transform().imag)
    fit: JMartiRationalModeFit
    for fit in (bundle.get_yc_fits()[0], bundle.get_hres_fits()[0]):
        assert fit.get_poles_s().size == 1
        assert np.all(np.isfinite(fit.get_poles_s()))
        assert not np.any(fit.get_poles_s().imag)
        assert not np.any(fit.get_residues().imag)
        assert np.all(np.isfinite(fit.get_residues()))
        assert np.isfinite(fit.get_constant_term())
        assert np.isfinite(fit.get_proportional_term())
        assert fit.get_constant_term().imag == 0.0
        assert fit.get_proportional_term().imag == 0.0


def test_jmarti_fit_workflow_builds_one_bundle_from_frequency_samples() -> None:
    frequency_hz: np.ndarray = np.asarray([10.0, 40.0, 80.0, 160.0, 320.0, 640.0], dtype=np.float64)
    angular_frequency: np.ndarray = 2.0 * np.pi * frequency_hz
    z_per_length: np.ndarray = np.zeros((frequency_hz.size, 3, 3), dtype=np.complex128)
    y_per_length: np.ndarray = np.zeros((frequency_hz.size, 3, 3), dtype=np.complex128)
    resistance_values: np.ndarray = np.asarray([0.20, 0.24, 0.28], dtype=np.float64)
    inductance_values: np.ndarray = np.asarray([1.0e-3, 1.2e-3, 1.4e-3], dtype=np.float64)
    capacitance_values: np.ndarray = np.asarray([9.0e-9, 8.0e-9, 7.0e-9], dtype=np.float64)
    sample_index: int = 0
    options: JMartiFitOptions = JMartiFitOptions(forced_model_order=1, vf_max_iterations=6)

    while sample_index < frequency_hz.size:
        z_per_length[sample_index, :, :] = np.diag(
            resistance_values + 1j * angular_frequency[sample_index] * inductance_values
        )
        y_per_length[sample_index, :, :] = np.diag(
            1j * angular_frequency[sample_index] * capacitance_values
        )
        sample_index += 1

    fit_bundle = build_jmarti_fit_bundle_from_frequency_samples(
        samples=build_jmarti_frequency_samples(
            frequency_hz=frequency_hz,
            z_per_length=z_per_length,
            y_per_length=y_per_length,
            line_length_m=1000.0,
            phase_labels=("A", "B", "C"),
        ),
        options=options,
    )

    assert fit_bundle.get_mode_count() == 3
    assert fit_bundle.get_sample_source() is line_data.JMartiSampleSource.Unspecified
    assert fit_bundle.get_frequency_hz().shape == frequency_hz.shape
    assert fit_bundle.get_passivity_report() is not None
    assert fit_bundle.get_passivity_report().get_all_checks_pass()
    assert len(fit_bundle.get_yc_fits()) == 3
    assert len(fit_bundle.get_hres_fits()) == 3

    # Opt-in reporting must not change the physical preparation or fitted coefficients.
    logger: Logger = Logger()
    logged_bundle = build_jmarti_fit_bundle_from_frequency_samples(
        samples=build_jmarti_frequency_samples(
            frequency_hz=frequency_hz,
            z_per_length=z_per_length,
            y_per_length=y_per_length,
            line_length_m=1000.0,
            phase_labels=("A", "B", "C"),
        ),
        options=options,
        logger=logger,
    )
    np.testing.assert_array_equal(logged_bundle.get_modal_transform(), fit_bundle.get_modal_transform())
    np.testing.assert_array_equal(logged_bundle.get_decoupling_error_z(), fit_bundle.get_decoupling_error_z())
    np.testing.assert_array_equal(logged_bundle.get_decoupling_error_y(), fit_bundle.get_decoupling_error_y())
    mode_index: int = 0
    while mode_index < fit_bundle.get_mode_count():
        for original, reported in (
            (fit_bundle.get_yc_fits()[mode_index], logged_bundle.get_yc_fits()[mode_index]),
            (fit_bundle.get_hres_fits()[mode_index], logged_bundle.get_hres_fits()[mode_index]),
        ):
            np.testing.assert_array_equal(reported.get_poles_s(), original.get_poles_s())
            np.testing.assert_array_equal(reported.get_residues(), original.get_residues())
            assert reported.get_constant_term() == original.get_constant_term()
            assert reported.get_proportional_term() == original.get_proportional_term()
            assert reported.get_fit_error_rms() == original.get_fit_error_rms()
            assert reported.get_max_relative_error() == original.get_max_relative_error()
            assert reported.get_converged() == original.get_converged()
            assert reported.get_stable() == original.get_stable()
        assert logged_bundle.get_mode_delays()[mode_index].get_tau_s() == fit_bundle.get_mode_delays()[mode_index].get_tau_s()
        mode_index += 1
    assert any(entry.msg == "JMARTI fitting band and modal reference" for entry in logger.entries)
    assert sum(entry.msg == "JMARTI rational fit diagnostics" for entry in logger.entries) == 6
    assert sum(entry.msg == "JMARTI sampled passivity-like diagnostics" for entry in logger.entries) == 6
    assert any(entry.msg == "JMARTI sampled passivity-like check limits" for entry in logger.entries)
    selection_entries = [entry for entry in logger.entries if entry.msg == "JMARTI modal reference selection"]
    assert len(selection_entries) == 1
    assert selection_entries[0].value == (
        f"mode=automatic; requested_reference_hz=0.0; resolved_reference_hz={logged_bundle.get_reference_frequency_hz()}"
    )
    assert not logger.has_errors()


@pytest.mark.parametrize("include_report", [False, True])
def test_jmarti_fit_diagnostics_report_declared_quality_without_rejecting_bundle(include_report: bool) -> None:
    """Report declared fit quality and sampled checks without claiming acceptance."""
    frequency_hz: np.ndarray = np.asarray([10.0, 40.0, 80.0, 160.0], dtype=np.float64)
    tau_s: float = 2.0e-4
    gamma: np.ndarray = (1.0e-5 + 1j * 2.0 * np.pi * frequency_hz * tau_s / 1000.0)[:, None]
    modal: JMartiModalSamples = JMartiModalSamples(
        frequency_hz=frequency_hz, line_length_m=1000.0, phase_labels=("A",),
        modal_transform=np.eye(1, dtype=np.complex128),
        modal_transform_inv=np.eye(1, dtype=np.complex128),
        z_modal=gamma[:, :, None], y_modal=gamma[:, :, None],
        z_modal_diag=gamma, y_modal_diag=gamma, gamma_modal=gamma,
        yc_modal=np.ones((4, 1), dtype=np.complex128),
        decoupling_error_z=np.zeros(4), decoupling_error_y=np.zeros(4),
        reference_frequency_hz=75.0,
    )
    yc_fit: JMartiRationalModeFit = JMartiRationalModeFit(
        mode_index=0, target_name="Yc", poles_s=np.asarray([1.0 + 0j]),
        residues=np.asarray([0j]), constant_term=-0.2 + 0j, proportional_term=0j,
        fit_error_rms=0.125, max_relative_error=0.25,
        iterations_completed=1, converged=False, stable=False,
    )
    hres_fit: JMartiRationalModeFit = JMartiRationalModeFit(
        mode_index=0, target_name="Hres", poles_s=np.empty(0, dtype=np.complex128),
        residues=np.empty(0, dtype=np.complex128), constant_term=1.05 + 0j, proportional_term=0j,
        fit_error_rms=0.0625, max_relative_error=0.125,
        iterations_completed=2, converged=True, stable=True,
    )
    logger: Logger = Logger()
    report = None
    if include_report:
        report = evaluate_jmarti_passivity_report(
            fits=[yc_fit, hres_fit], low_hz=10.0, high_hz=160.0,
            options=JMartiFitOptions(passivity_frequency_sample_count=32),
        )
    else:
        pass
    bundle = build_jmarti_fit_bundle(
        modal_samples=modal,
        mode_delays=[JMartiModeDelayEstimate(mode_index=0, tau_s=tau_s, rms_phase_error_rad=0.003)],
        yc_fits=[yc_fit], hres_fits=[hres_fit], passivity_report=report, logger=logger,
    )
    assert bundle.get_yc_fits()[0] is yc_fit
    assert bundle.get_hres_fits()[0] is hres_fit
    assert bundle.get_passivity_report() is report
    band_entries = [entry for entry in logger.entries if entry.msg == "JMARTI fitting band and modal reference"]
    assert len(band_entries) == 1
    assert band_entries[0].value == (
        "low_hz=10.0; high_hz=160.0; sample_count=4; reference_hz=75.0; actual_sample_hz=80.0"
    )
    fit_entries = [entry for entry in logger.entries if entry.msg == "JMARTI rational fit diagnostics"]
    assert len(fit_entries) == 2
    assert fit_entries[0].device == "Yc mode 0"
    assert fit_entries[0].value == (
        "relative_rms=0.125; relative_max=0.25; iterations=1; converged=False; stable=False"
    )
    for message in ("JMARTI rational fit did not converge", "JMARTI rational fit has unstable poles"):
        matches = [entry for entry in logger.entries if entry.msg == message]
        assert len(matches) == 1
        assert matches[0].device == "Yc mode 0"
        assert matches[0].severity == LogSeverity.Warning
    if include_report:
        assert report is not None
        assert not report.get_all_checks_pass()
        for mode_report in report.get_mode_reports():
            matches = [entry for entry in logger.entries
                       if entry.msg == "JMARTI sampled passivity-like diagnostics"
                       and entry.device == f"{mode_report.get_target_name()} mode {mode_report.get_mode_index()}"]
            assert len(matches) == 1
            assert matches[0].value == (
                f"minimum_real={mode_report.get_minimum_real_part()}; "
                f"minimum_real_frequency_hz={mode_report.get_minimum_real_frequency_hz()}; "
                f"maximum_gain={mode_report.get_maximum_gain()}; "
                f"maximum_gain_frequency_hz={mode_report.get_maximum_gain_frequency_hz()}; "
                f"real_part_check={mode_report.get_passes_real_part_check()}; "
                f"gain_check={mode_report.get_passes_gain_check()}"
            )
        failures = [entry for entry in logger.entries if entry.msg == "JMARTI sampled passivity-like check failed"]
        assert len(failures) == 2
        assert all(entry.severity == LogSeverity.Warning for entry in failures)
        assert not any(entry.msg == "JMARTI passivity-like checks not evaluated" for entry in logger.entries)
    else:
        assert any(entry.msg == "JMARTI passivity-like checks not evaluated" for entry in logger.entries)
        assert not any(entry.msg == "JMARTI sampled passivity-like diagnostics" for entry in logger.entries)
    assert not logger.has_errors()


@pytest.mark.parametrize("window_low, window_high, selected_count", [(1000.0, 2000.0, 0), (80.0, 90.0, 1)])
def test_jmarti_fit_workflow_reports_decoupling_and_delay_fallback(
    window_low: float, window_high: float, selected_count: int,
) -> None:
    """Expose existing approximation/fallback without changing the no-logger result."""
    frequency_hz: np.ndarray = np.asarray([10.0, 40.0, 80.0, 160.0], dtype=np.float64)
    angles: np.ndarray = np.asarray([0.0, 0.2, 0.5, 0.8], dtype=np.float64)
    z_per_length: np.ndarray = np.empty((4, 2, 2), dtype=np.complex128)
    y_per_length: np.ndarray = np.empty((4, 2, 2), dtype=np.complex128)
    index: int = 0
    while index < frequency_hz.size:
        rotation: np.ndarray = np.asarray([
            [np.cos(angles[index]), -np.sin(angles[index])],
            [np.sin(angles[index]), np.cos(angles[index])],
        ])
        z_per_length[index] = (1.0 + 0.01j * 2.0 * np.pi * frequency_hz[index]) * (
            rotation @ np.diag([1.0, 4.0]) @ rotation.T
        )
        y_per_length[index] = np.diag([0.2, 0.5])
        index += 1
    samples = build_jmarti_frequency_samples(
        frequency_hz=frequency_hz, z_per_length=z_per_length, y_per_length=y_per_length,
        line_length_m=1.0, phase_labels=("A", "B"),
    )
    options: JMartiFitOptions = JMartiFitOptions(
        forced_model_order=1, reference_frequency_hz=40.0,
        use_delay_fit_window=True, delay_fit_low_hz=window_low, delay_fit_high_hz=window_high,
        passivity_frequency_sample_count=32,
    )
    logger: Logger = Logger()
    bundle = build_jmarti_fit_bundle_from_frequency_samples(samples=samples, options=options, logger=logger)
    assert any(entry.msg == "JMARTI modal reference selection"
               and entry.value == "mode=manual; requested_reference_hz=40.0; resolved_reference_hz=40.0"
               for entry in logger.entries)
    assert max(float(np.max(bundle.get_decoupling_error_z())),
               float(np.max(bundle.get_decoupling_error_y()))) > options.get_decoupling_warning_tolerance()
    assert any(entry.msg == "JMARTI modal decoupling exceeds configured warning tolerance"
               and entry.severity == LogSeverity.Warning for entry in logger.entries)
    fallback_entries = [entry for entry in logger.entries
                        if entry.msg == "JMARTI delay-fit window contains fewer than two samples; using full fitted band"]
    assert len(fallback_entries) == 1
    assert fallback_entries[0].severity == LogSeverity.Warning
    assert fallback_entries[0].value == (
        f"requested_low_hz={window_low}; requested_high_hz={window_high}; selected_count={selected_count}"
    )
    assert fallback_entries[0].expected_value == "effective_low_hz=10.0; effective_high_hz=160.0; sample_count=4"
    # The fallback remains the existing full-band estimate, not a new fitting rule.
    baseline = build_jmarti_fit_bundle_from_frequency_samples(samples=samples, options=options)
    for mode_index in range(bundle.get_mode_count()):
        assert bundle.get_mode_delays()[mode_index].get_tau_s() == baseline.get_mode_delays()[mode_index].get_tau_s()
        np.testing.assert_array_equal(bundle.get_yc_fits()[mode_index].get_poles_s(),
                                      baseline.get_yc_fits()[mode_index].get_poles_s())
    assert not logger.has_errors()


@pytest.mark.parametrize("case", ["empty_report_grid", "no_checks", "empty_fit_grid"])
def test_jmarti_logging_accepts_declarations_with_missing_diagnostic_samples(case: str) -> None:
    """Keep accepted declarations when diagnostic grids or checks are absent.

    :param case: Missing-data condition in an otherwise aligned declared bundle.
    :return: None.
    """
    frequency_hz: np.ndarray = (
        np.empty(0) if case == "empty_fit_grid" else np.asarray([10.0, 40.0, 80.0, 160.0])
    )
    values: np.ndarray = np.ones((frequency_hz.size, 1), dtype=np.complex128)
    transform: np.ndarray = np.eye(1, dtype=np.complex128)
    errors: np.ndarray = np.zeros(frequency_hz.size)
    modal: JMartiModalSamples = JMartiModalSamples(
        frequency_hz=frequency_hz, line_length_m=1000.0, phase_labels=("A",),
        modal_transform=transform, modal_transform_inv=transform,
        z_modal=values[:, :, None], y_modal=values[:, :, None],
        z_modal_diag=values, y_modal_diag=values, gamma_modal=values, yc_modal=values,
        decoupling_error_z=errors, decoupling_error_y=errors, reference_frequency_hz=75.0,
    )
    terms: np.ndarray = np.empty(0, dtype=np.complex128)
    yc: JMartiRationalModeFit = JMartiRationalModeFit(
        0, "Yc", terms, terms, 1 + 0j, 0j, 0.0, 0.0, 0, True, True,
    )
    hres: JMartiRationalModeFit = JMartiRationalModeFit(
        0, "Hres", terms, terms, 0.9 + 0j, 0j, 0.0, 0.0, 0, True, True,
    )
    delays: list[JMartiModeDelayEstimate] = [JMartiModeDelayEstimate(0, 0.0, 0.0)]
    report: JMartiPassivityReport | None = None
    if case == "empty_report_grid":
        report = JMartiPassivityReport(np.empty(0), list())
    elif case == "no_checks":
        report = JMartiPassivityReport(frequency_hz, list())
    else:
        pass
    before: bytes = frequency_hz.tobytes()
    baseline = build_jmarti_fit_bundle(modal, delays, [yc], [hres], report)
    logger: Logger = Logger()
    logged = build_jmarti_fit_bundle(modal, delays, [yc], [hres], report, logger)
    assert logged.get_passivity_report() is baseline.get_passivity_report() is report
    assert logged.get_yc_fits()[0] is baseline.get_yc_fits()[0] is yc
    assert logged.get_hres_fits()[0] is baseline.get_hres_fits()[0] is hres
    assert frequency_hz.tobytes() == before
    assert sum(entry.msg == "JMARTI passivity-like checks not evaluated" for entry in logger.entries) == 1
    assert not any(entry.msg == "JMARTI sampled passivity-like diagnostics" for entry in logger.entries)
    assert not logger.has_errors()


def test_jmarti_geometric_sample_source_survives_subset_modal_and_fit() -> None:
    """Preserve the effective acquisition route without retaining a source graph.

    :return: None.
    """
    # Reuse the existing LineConfig605 physical conductor geometry and its units.
    conductor: gce.Wire = gce.Wire(name="LineConfig605 conductor", r=0.6959, max_current=0.23, diameter=8.8392)
    template: gce.OverheadLineType = gce.OverheadLineType(
        name="LineConfig605", Vnom=4.16, earth_resistivity=100.0, frequency=60.0,
    )
    template.add_wire_relationship(wire=conductor, xpos=0.1524, ypos=7.3152, phase=3)
    line: gce.Line = gce.Line(
        bus_from=gce.Bus(name="684", Vnom=4.16), bus_to=gce.Bus(name="611", Vnom=4.16),
        length=0.0914, template=template,
    )
    samples = build_jmarti_frequency_samples_from_line(
        line=line, phase_n=False, phase_a=False, phase_b=False, phase_c=True,
        low_hz=10.0, high_hz=640.0, sample_count=6, sbase_mva=100.0,
    )
    assert samples.get_sample_source() is line_data.JMartiSampleSource.OverheadGeometrySweep
    subset = build_jmarti_frequency_subset(samples, low_hz=20.0, high_hz=400.0)
    assert subset.get_sample_source() is samples.get_sample_source()
    options: JMartiFitOptions = JMartiFitOptions(forced_model_order=1, passivity_frequency_sample_count=32)
    modal: JMartiModalSamples = build_jmarti_modal_samples(subset, options=options)
    assert modal.get_sample_source() is samples.get_sample_source()
    bundle = build_jmarti_fit_bundle_from_frequency_samples(subset, options=options)
    assert bundle.get_sample_source() is samples.get_sample_source()
    assert bundle.get_phase_labels() == ("C",)
    assert bundle.get_line_length_m() == pytest.approx(91.4)
    np.testing.assert_array_equal(bundle.get_frequency_hz(), subset.get_frequency_hz())
    # Re-declaring identical matrices without an acquisition claim keeps numerics, not provenance.
    manual = build_jmarti_frequency_samples(
        subset.get_frequency_hz(), subset.get_z_per_length(), subset.get_y_per_length(),
        subset.get_line_length_m(), subset.get_phase_labels(),
    )
    assert manual.get_sample_source() is line_data.JMartiSampleSource.Unspecified
    manual_bundle = build_jmarti_fit_bundle_from_frequency_samples(manual, options=options)
    np.testing.assert_array_equal(manual_bundle.get_modal_transform(), bundle.get_modal_transform())
    np.testing.assert_array_equal(manual_bundle.get_yc_fits()[0].get_residues(), bundle.get_yc_fits()[0].get_residues())
    assert manual_bundle.get_mode_delays()[0].get_tau_s() == bundle.get_mode_delays()[0].get_tau_s()


def test_jmarti_frequency_samples_from_line_uses_nominal_overhead_data_and_selected_phases() -> None:
    bus0 = gce.Bus(name="Bus0", Vnom=13.8)
    bus1 = gce.Bus(name="Bus1", Vnom=13.8)
    line_template = gce.create_known_abc_overhead_template(
        name="KnownOverhead",
        z_nabc=np.asarray([
            [0.12 + 1j * 0.31, 0.01 + 1j * 0.02, 0.00 + 1j * 0.01],
            [0.01 + 1j * 0.02, 0.13 + 1j * 0.33, 0.02 + 1j * 0.02],
            [0.00 + 1j * 0.01, 0.02 + 1j * 0.02, 0.14 + 1j * 0.35],
        ], dtype=np.complex128),
        ysh_nabc=np.asarray([
            [0.0 + 1j * 3.0e-6, 0.0 - 1j * 2.0e-7, 0.0 - 1j * 1.0e-7],
            [0.0 - 1j * 2.0e-7, 0.0 + 1j * 3.2e-6, 0.0 - 1j * 2.0e-7],
            [0.0 - 1j * 1.0e-7, 0.0 - 1j * 2.0e-7, 0.0 + 1j * 3.4e-6],
        ], dtype=np.complex128),
        phases=np.asarray([1, 2, 3], dtype=np.int64),
        frequency=60.0,
    )
    line = gce.Line(name="LineForGuiFit", bus_from=bus0, bus_to=bus1, length=2.5, template=line_template)

    samples = build_jmarti_frequency_samples_from_line(
        line=line,
        phase_n=False,
        phase_a=True,
        phase_b=False,
        phase_c=True,
        low_hz=10.0,
        high_hz=640.0,
        sample_count=6,
        sbase_mva=25.0,
    )

    assert samples.get_sample_source() is line_data.JMartiSampleSource.NominalPhaseRlgc
    assert samples.get_phase_labels() == ("A", "C")
    assert samples.get_line_length_m() == 2500.0
    assert samples.get_z_per_length().shape == (6, 2, 2)
    assert samples.get_y_per_length().shape == (6, 2, 2)
    assert float(np.imag(samples.get_z_per_length()[0, 0, 0])) < float(np.imag(samples.get_z_per_length()[-1, 0, 0]))
    assert float(np.imag(samples.get_y_per_length()[0, 0, 0])) < float(np.imag(samples.get_y_per_length()[-1, 0, 0]))


def test_jmarti_frequency_samples_from_line_supports_sequence_line_templates() -> None:
    bus0 = gce.Bus(name="BusSeq0", Vnom=110.0)
    bus1 = gce.Bus(name="BusSeq1", Vnom=110.0)
    line = gce.Line(
        name="SequenceLineForGuiFit",
        bus_from=bus0,
        bus_to=bus1,
        length=5.0,
        template=gce.SequenceLineType(
            R=0.12,
            X=0.35,
            B=3.0,
            R0=0.28,
            X0=0.78,
            B0=1.8,
        ),
    )

    samples = build_jmarti_frequency_samples_from_line(
        line=line,
        phase_n=False,
        phase_a=True,
        phase_b=True,
        phase_c=True,
        low_hz=10.0,
        high_hz=640.0,
        sample_count=6,
        nominal_frequency_hz=50.0,
        sbase_mva=100.0,
    )

    assert samples.get_sample_source() is line_data.JMartiSampleSource.SequenceRlgc
    assert samples.get_phase_labels() == ("A", "B", "C")
    assert samples.get_z_per_length().shape == (6, 3, 3)
    assert samples.get_y_per_length().shape == (6, 3, 3)
    assert float(np.imag(samples.get_z_per_length()[0, 0, 0])) < float(np.imag(samples.get_z_per_length()[-1, 0, 0]))
    assert float(np.imag(samples.get_y_per_length()[0, 0, 0])) < float(np.imag(samples.get_y_per_length()[-1, 0, 0]))


def test_jmarti_frequency_samples_from_line_supports_underground_line_templates() -> None:
    bus0 = gce.Bus(name="BusCable0", Vnom=33.0)
    bus1 = gce.Bus(name="BusCable1", Vnom=33.0)
    line = gce.Line(
        name="CableLineForGuiFit",
        bus_from=bus0,
        bus_to=bus1,
        length=3.0,
        template=gce.UndergroundLineType(
            R=0.09,
            X=0.22,
            C=0.25,
            R0=0.17,
            X0=0.52,
            C0=0.12,
            freq=60.0,
        ),
    )

    samples = build_jmarti_frequency_samples_from_line(
        line=line,
        phase_n=False,
        phase_a=True,
        phase_b=False,
        phase_c=True,
        low_hz=10.0,
        high_hz=640.0,
        sample_count=6,
        sbase_mva=100.0,
    )

    assert samples.get_sample_source() is line_data.JMartiSampleSource.UndergroundSequenceRlgc
    assert samples.get_phase_labels() == ("A", "C")
    assert samples.get_z_per_length().shape == (6, 2, 2)
    assert samples.get_y_per_length().shape == (6, 2, 2)
    assert float(np.imag(samples.get_z_per_length()[0, 0, 0])) < float(np.imag(samples.get_z_per_length()[-1, 0, 0]))
    assert float(np.imag(samples.get_y_per_length()[0, 0, 0])) < float(np.imag(samples.get_y_per_length()[-1, 0, 0]))


def test_jmarti_frequency_samples_can_be_imported_from_npz(tmp_path: Path) -> None:
    frequency_hz: np.ndarray = np.asarray([5.0, 25.0, 125.0], dtype=np.float64)
    z_per_length: np.ndarray = np.zeros((3, 4, 4), dtype=np.complex128)
    y_per_length: np.ndarray = np.zeros((3, 4, 4), dtype=np.complex128)
    sample_index: int = 0
    npz_path: Path = tmp_path / "jmarti_import_samples.npz"

    while sample_index < 3:
        z_per_length[sample_index, :, :] = np.diag(
            np.asarray([
                0.01 + 1j * (0.05 + 0.01 * sample_index),
                0.02 + 1j * (0.06 + 0.01 * sample_index),
                0.03 + 1j * (0.07 + 0.01 * sample_index),
                0.04 + 1j * (0.08 + 0.01 * sample_index),
            ], dtype=np.complex128)
        )
        y_per_length[sample_index, :, :] = np.diag(
            np.asarray([
                1j * (1.0e-6 + 1.0e-7 * sample_index),
                1j * (1.1e-6 + 1.0e-7 * sample_index),
                1j * (1.2e-6 + 1.0e-7 * sample_index),
                1j * (1.3e-6 + 1.0e-7 * sample_index),
            ], dtype=np.complex128)
        )
        sample_index += 1

    np.savez(
        npz_path,
        frequency_hz=frequency_hz,
        z_per_length=z_per_length,
        y_per_length=y_per_length,
        phase_labels=np.asarray(["N", "A", "B", "C"]),
    )

    samples = load_jmarti_frequency_samples_from_npz(
        file_path=str(npz_path),
        phase_n=False,
        phase_a=True,
        phase_b=False,
        phase_c=True,
        fallback_line_length_m=1800.0,
    )

    assert samples.get_phase_labels() == ("A", "C")
    assert samples.get_sample_source() is line_data.JMartiSampleSource.ImportedFrequencyMatrices
    assert samples.get_line_length_m() == 1800.0
    assert samples.get_z_per_length().shape == (3, 2, 2)
    assert samples.get_y_per_length().shape == (3, 2, 2)


def test_jmarti_default_wide_geometry_sweep_gives_bounded_propagation() -> None:
    """Fit the product geometry sweep over the default 0.1 Hz-100 MHz band.

    :return: None; every Hres is bounded at all frequencies.
    """
    conductor: gce.Wire = gce.Wire(name="LineConfig605 conductor", r=0.6959, max_current=0.23, diameter=8.8392)
    template: gce.OverheadLineType = gce.OverheadLineType(
        name="LineConfig605", Vnom=4.16, earth_resistivity=100.0, frequency=60.0,
    )
    template.add_wire_relationship(wire=conductor, xpos=0.1524, ypos=7.3152, phase=3)
    line: gce.Line = gce.Line(
        bus_from=gce.Bus(name="684", Vnom=4.16), bus_to=gce.Bus(name="611", Vnom=4.16),
        length=10.0, template=template,
    )
    options: JMartiFitOptions = JMartiFitOptions(passivity_frequency_sample_count=32)
    # The automatic sweep defaults are the single source used by templates and the GUI.
    assert (options.sweep_low_hz, options.sweep_high_hz, options.sweep_sample_count) == (0.1, 1.0e8, 181)
    samples = build_jmarti_frequency_samples_from_line(
        line=line, phase_n=False, phase_a=False, phase_b=False, phase_c=True,
        low_hz=options.sweep_low_hz, high_hz=options.sweep_high_hz,
        sample_count=options.sweep_sample_count, sbase_mva=100.0,
    )
    logger: Logger = Logger()
    bundle = build_jmarti_fit_bundle_from_frequency_samples(samples, options=options, logger=logger)
    dense: np.ndarray = np.concatenate((np.zeros(1), np.geomspace(1.0e-3, 1.0e10, 20001)))
    fit: JMartiRationalModeFit
    for fit in bundle.get_hres_fits():
        assert fit.get_constant_term() == 0.0 and fit.get_proportional_term() == 0.0
        assert find_jmarti_unit_gain_crossings_hz(fit).size == 0
        assert np.max(np.abs(evaluate_jmarti_rational_mode_fit(fit, dense))) <= 1.0
    for fit in bundle.get_yc_fits():
        assert find_jmarti_real_part_crossings_hz(fit).size == 0
        assert np.min(np.real(evaluate_jmarti_rational_mode_fit(fit, dense))) >= 0.0
    assert not logger.has_errors()


def test_jmarti_proportional_yc_option_skips_positive_real_enforcement_with_warning() -> None:
    """An improper Yc (E != 0) cannot use the positive-real test: skip and say why.

    :return: None; the fit completes and the warning names the actual cause.
    """
    conductor: gce.Wire = gce.Wire(name="LineConfig605 conductor", r=0.6959, max_current=0.23, diameter=8.8392)
    template: gce.OverheadLineType = gce.OverheadLineType(
        name="LineConfig605", Vnom=4.16, earth_resistivity=100.0, frequency=60.0,
    )
    template.add_wire_relationship(wire=conductor, xpos=0.1524, ypos=7.3152, phase=3)
    line: gce.Line = gce.Line(
        bus_from=gce.Bus(name="684", Vnom=4.16), bus_to=gce.Bus(name="611", Vnom=4.16),
        length=10.0, template=template,
    )
    options: JMartiFitOptions = JMartiFitOptions(passivity_frequency_sample_count=32, vf_include_proportional_term=True)
    samples = build_jmarti_frequency_samples_from_line(
        line=line, phase_n=False, phase_a=False, phase_b=False, phase_c=True,
        low_hz=options.sweep_low_hz, high_hz=options.sweep_high_hz,
        sample_count=options.sweep_sample_count, sbase_mva=100.0,
    )
    logger: Logger = Logger()
    bundle = build_jmarti_fit_bundle_from_frequency_samples(samples, options=options, logger=logger)
    assert len(bundle.get_yc_fits()) == 1
    assert any(entry.msg == "JMARTI Yc positive-real enforcement skipped: it requires a proper Yc fit with D > 0"
               for entry in logger.entries) == (bundle.get_yc_fits()[0].get_proportional_term() != 0.0)


def test_jmarti_workflow_makes_an_overshooting_yc_fit_positive_real() -> None:
    """A passive line whose low-order Yc fit overshoots must come out positive-real.

    The line is physical: series skin effect plus a lightly damped shunt RLC branch
    resonating near 50 kHz. A third-order real fit of its Yc overshoots below zero
    between poles, so the workflow has to apply its positive-real correction.

    :return: None; the precondition proves the raw fit needs correction, then the bundle
        Yc is positive-real with the same poles and D and corrected residues.
    """
    frequency_hz: np.ndarray = np.geomspace(1.0, 1.0e7, 24)
    omega: np.ndarray = 2.0 * np.pi * frequency_hz
    # Per-metre series impedance with skin effect and shunt admittance with a resonant branch.
    shunt_branch: np.ndarray = 1.0 / (10.0 + 1j * omega * 1.0e-3 + 1.0 / (1j * omega * 1.0e-8))
    z_per_length: np.ndarray = (5.0e-5 + 1j * omega * 1.0e-6 + 1.0e-5 * np.sqrt(1j * omega)).reshape(-1, 1, 1)
    y_per_length: np.ndarray = (1j * omega * 1.0e-11 + 1.0e-3 * shunt_branch).reshape(-1, 1, 1)
    options: JMartiFitOptions = JMartiFitOptions(forced_model_order=3, vf_max_iterations=8)
    samples: JMartiFrequencySamples = build_jmarti_frequency_samples(
        frequency_hz=frequency_hz, z_per_length=z_per_length, y_per_length=y_per_length,
        line_length_m=1000.0, phase_labels=("A",),
    )

    # Precondition: the raw real Yc fit, built as the workflow builds it, is proper with
    # D > 0 and crosses Re Yc = 0, so dropping the correction would leave it non-passive.
    modal_samples: JMartiModalSamples = build_jmarti_modal_samples(samples=samples, options=options, real_model=True)
    yc_values: np.ndarray = modal_samples.get_yc_modal()[:, 0]
    raw_fit: JMartiRationalModeFit = build_jmarti_mode_vector_fit(
        frequency_hz=frequency_hz, response_values=yc_values,
        loewner_seed=build_jmarti_mode_loewner_seed(
            frequency_hz=frequency_hz, response_values=yc_values, target_name="Yc", mode_index=0,
            options=options, real_model=True, logger=None,
        ),
        options=options, real_model=True,
    )
    assert raw_fit.get_proportional_term() == 0.0
    assert float(np.real(raw_fit.get_constant_term())) > 0.0
    assert find_jmarti_real_part_crossings_hz(raw_fit).size > 0

    # The public workflow returns a positive-real Yc: only the residues move.
    logger: Logger = Logger()
    bundle: line_data.JMartiFitBundle = build_jmarti_fit_bundle_from_frequency_samples(
        samples, options=options, logger=logger)
    fit: JMartiRationalModeFit = bundle.get_yc_fits()[0]
    dense: np.ndarray = np.concatenate((np.zeros(1), np.geomspace(1.0e-3, 1.0e10, 20001)))
    assert find_jmarti_real_part_crossings_hz(fit).size == 0
    assert np.min(np.real(evaluate_jmarti_rational_mode_fit(fit, dense))) >= 0.0
    np.testing.assert_array_equal(fit.get_poles_s(), raw_fit.get_poles_s())
    assert fit.get_constant_term() == raw_fit.get_constant_term()
    assert not np.array_equal(fit.get_residues(), raw_fit.get_residues())
    assert not any(entry.msg == "JMARTI Yc positive-real enforcement skipped: it requires a proper Yc fit with D > 0"
                   for entry in logger.entries)
    assert not logger.has_errors()
