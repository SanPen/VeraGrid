# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from VeraGridEngine.Devices.harmonic_spectrum import HarmonicSpectrum


def get_harmonic_spectrum_templates() -> list[HarmonicSpectrum]:
    """Build idealized and OpenDSS default current spectra for the catalogue.

    Magnitudes use the ideal 1/h approximation and angles are zero; actual
    equipment measurements or manufacturer data should replace these examples.
    OpenDSS values come from Executive/Executive.cpp CreateDefaultDSSItems;
    its SetMultArray subtracts order times the fundamental angle.

    :return: Independent editable spectrum objects.
    """
    spectra: list[HarmonicSpectrum] = list()
    for pulses in (6, 12):
        ideal_orders: list[int] = [order for order in range(2, 51) if order % pulses in (1, pulses - 1)]
        entries: str = ';'.join(f'{order},{1.0 / order:.8g},0' for order in ideal_orders)
        spectra.append(HarmonicSpectrum(name=f'Ideal {pulses}-pulse converter', entries=entries))
    # OpenDSS percentages are converted to pu and angles to the fundamental reference.
    defaults: tuple = (
        ('default', (3, 5, 7, 9, 11, 13), (33, 20, 14, 11, 9, 7), (0, 0, 0, 0, 0, 0), 0),
        ('defaultload', (3, 5, 7, 9, 11, 13), (1.5, 20, 14, 1, 9, 7), (180, 180, 180, 180, 180, 180), 0),
        ('defaultgen', (3, 5, 7, 9, 11, 13), (5, 3, 1.5, 1, .7, .5), (0, 0, 0, 0, 0, 0), 0),
        ('pwm6', (3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25),
         (4.4, 76.5, 62.7, 2.9, 24.8, 12.7, .5, 7.1, 8.4, .9, 4.4, 3.3),
         (-5, 28, -180, -33, -59, 79, 36, -253, -124, 3, -30, 86), -103),
        ('dc6', (3, 5, 7, 9, 11, 13, 15, 17, 19),
         (1.2, 33.6, 1.6, .4, 8.7, 1.2, .3, 4.5, 1.3),
         (28, 156, 29, -91, 49, 54, 148, -57, -46), -75),
        ('linear', (), (), (), 0),
    )
    for name, orders, magnitudes, angles, fundamental_angle in defaults:
        entries = ';'.join(f'{order},{magnitude / 100:g},{angle - order * fundamental_angle:g}'
                           for order, magnitude, angle in zip(orders, magnitudes, angles))
        spectra.append(HarmonicSpectrum(name=name, entries=entries))
    return spectra
