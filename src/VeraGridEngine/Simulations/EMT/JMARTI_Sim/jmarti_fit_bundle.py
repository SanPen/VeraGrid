# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from typing import Sequence

import numpy as np

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_model_data import (
    JMartiFitBundle,
    JMartiModeDelayEstimate,
    JMartiModePassivityReport,
    JMartiPassivityReport,
    JMartiRationalModeFit,
)
from VeraGridEngine.Simulations.EMT.JMARTI_Sim.jmarti_modal_processing import JMartiModalSamples


def build_jmarti_fit_bundle(modal_samples: JMartiModalSamples,
                            mode_delays: Sequence[JMartiModeDelayEstimate],
                            yc_fits: Sequence[JMartiRationalModeFit],
                            hres_fits: Sequence[JMartiRationalModeFit],
                            passivity_report: JMartiPassivityReport | None = None,
                            logger: Logger | None = None) -> JMartiFitBundle:
    """
    Build one validated JMARTI fit bundle.

    :param modal_samples: Modal preprocessing output.
    :param mode_delays: Per-mode delay estimates.
    :param yc_fits: Per-mode ``Yc`` rational fits.
    :param hres_fits: Per-mode ``Hres`` rational fits.
    :param passivity_report: Optional sampled passivity-like report, not a global certificate.
    :param logger: Optional caller-owned log for existing numerical diagnostics.
    :return: Structurally validated fit bundle; diagnostic warnings do not reject it.
    :raises ValueError: If the per-mode objects do not align.
    """
    mode_count: int = modal_samples.get_mode_count()
    yc_index: int = 0
    hres_index: int = 0

    if len(mode_delays) == mode_count and len(yc_fits) == mode_count and len(hres_fits) == mode_count:
        pass
    else:
        raise ValueError("JMARTI fit bundle requires exactly one delay, Yc fit and Hres fit per mode")

    yc_index = 0
    while yc_index < mode_count:
        if mode_delays[yc_index].get_mode_index() == yc_index and yc_fits[yc_index].get_mode_index() == yc_index:
            pass
        else:
            raise ValueError("JMARTI delay/Yc fit ordering is inconsistent with the modal indices")

        yc_index += 1

    hres_index = 0
    while hres_index < mode_count:
        if hres_fits[hres_index].get_mode_index() == hres_index:
            pass
        else:
            raise ValueError("JMARTI Hres fit ordering is inconsistent with the modal indices")

        hres_index += 1

    bundle: JMartiFitBundle = JMartiFitBundle(
        frequency_hz=modal_samples.get_frequency_hz(),
        line_length_m=modal_samples.get_line_length_m(),
        phase_labels=modal_samples.get_phase_labels(),
        modal_transform=modal_samples.get_modal_transform(),
        modal_transform_inv=modal_samples.get_modal_transform_inv(),
        reference_frequency_hz=modal_samples.get_reference_frequency_hz(),
        decoupling_error_z=modal_samples.get_decoupling_error_z(),
        decoupling_error_y=modal_samples.get_decoupling_error_y(),
        mode_delays=mode_delays,
        yc_fits=yc_fits,
        hres_fits=hres_fits,
        passivity_report=passivity_report,
        sample_source=modal_samples.get_sample_source(),
    )

    # Diagnostics consume the same declared records, never a second fit or acceptance policy.
    if logger is not None:
        frequency_hz: np.ndarray = modal_samples.get_frequency_hz()
        reference_hz: float = modal_samples.get_reference_frequency_hz()
        # Declared bundles may have no diagnostic grid; logging must not add validation.
        if frequency_hz.size > 0:
            reference_index: int = int(np.argmin(np.abs(frequency_hz - reference_hz)))
            logger.add_info(
                "JMARTI fitting band and modal reference",
                device_class="JMARTI fitting", device_property="frequency_band",
                value=(f"low_hz={float(frequency_hz[0])}; high_hz={float(frequency_hz[-1])}; "
                       f"sample_count={frequency_hz.size}; reference_hz={reference_hz}; "
                       f"actual_sample_hz={float(frequency_hz[reference_index])}"),
            )
        else:
            logger.add_info(
                "JMARTI fitted frequency samples unavailable",
                device_class="JMARTI fitting", device_property="frequency_band",
                value=f"sample_count=0; reference_hz={reference_hz}",
            )
        target: str
        errors: np.ndarray
        for target, errors in (("Z", modal_samples.get_decoupling_error_z()),
                               ("Y", modal_samples.get_decoupling_error_y())):
            if errors.size > 0:
                peak_index: int = int(np.argmax(errors))
                peak_frequency: str = "unavailable"
                if peak_index < frequency_hz.size:
                    peak_frequency = str(float(frequency_hz[peak_index]))
                else:
                    pass
                logger.add_info(
                    "JMARTI modal decoupling", device=target,
                    device_class="JMARTI fitting", device_property="decoupling",
                    value=f"maximum_error={float(errors[peak_index])}; frequency_hz={peak_frequency}",
                )
            else:
                logger.add_info(
                    "JMARTI modal decoupling samples unavailable", device=target,
                    device_class="JMARTI fitting", device_property="decoupling", value="sample_count=0",
                )
        fit: JMartiRationalModeFit
        fits: Sequence[JMartiRationalModeFit]
        for fits in (yc_fits, hres_fits):
            for fit in fits:
                channel: str = f"{fit.get_target_name()} mode {fit.get_mode_index()}"
                logger.add_info(
                    "JMARTI rational fit diagnostics", device=channel,
                    device_class="JMARTI fitting", device_property="rational_fit",
                    value=(f"relative_rms={fit.get_fit_error_rms()}; relative_max={fit.get_max_relative_error()}; "
                           f"iterations={fit.get_iterations_completed()}; converged={fit.get_converged()}; "
                           f"stable={fit.get_stable()}"),
                )
                if fit.get_converged():
                    pass
                else:
                    logger.add_warning(
                        "JMARTI rational fit did not converge", device=channel,
                        device_class="JMARTI fitting", device_property="converged",
                        value=False, expected_value=True,
                    )
                if fit.get_stable():
                    pass
                else:
                    logger.add_warning(
                        "JMARTI rational fit has unstable poles", device=channel,
                        device_class="JMARTI fitting", device_property="stable",
                        value=False, expected_value=True,
                    )
        if (passivity_report is None
                or len(passivity_report.get_mode_reports()) == 0
                or passivity_report.get_frequency_hz().size == 0):
            logger.add_info(
                "JMARTI passivity-like checks not evaluated",
                device_class="JMARTI fitting", device_property="passivity_like",
            )
        else:
            check_frequency_hz: np.ndarray = passivity_report.get_frequency_hz()
            logger.add_info(
                "JMARTI sampled passivity-like check band",
                device_class="JMARTI fitting", device_property="passivity_like",
                value=(f"low_hz={float(check_frequency_hz[0])}; high_hz={float(check_frequency_hz[-1])}; "
                       f"sample_count={check_frequency_hz.size}"),
            )
            mode_report: JMartiModePassivityReport
            for mode_report in passivity_report.get_mode_reports():
                channel = f"{mode_report.get_target_name()} mode {mode_report.get_mode_index()}"
                logger.add_info(
                    "JMARTI sampled passivity-like diagnostics", device=channel,
                    device_class="JMARTI fitting", device_property="passivity_like",
                    value=(f"minimum_real={mode_report.get_minimum_real_part()}; "
                           f"minimum_real_frequency_hz={mode_report.get_minimum_real_frequency_hz()}; "
                           f"maximum_gain={mode_report.get_maximum_gain()}; "
                           f"maximum_gain_frequency_hz={mode_report.get_maximum_gain_frequency_hz()}; "
                           f"real_part_check={mode_report.get_passes_real_part_check()}; "
                           f"gain_check={mode_report.get_passes_gain_check()}"),
                )
                if mode_report.get_passes_real_part_check() and mode_report.get_passes_gain_check():
                    pass
                else:
                    logger.add_warning(
                        "JMARTI sampled passivity-like check failed", device=channel,
                        device_class="JMARTI fitting", device_property="passivity_like",
                        value=False, expected_value=True,
                    )
    else:
        pass

    return bundle
