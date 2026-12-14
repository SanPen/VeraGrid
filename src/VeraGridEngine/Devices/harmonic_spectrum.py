# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from typing import Tuple
import numpy as np
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice, GCProp
from VeraGridEngine.enumerations import DeviceType, PrpCat


class HarmonicSpectrum(EditableDevice):
    """Reusable harmonic current spectrum relative to the fundamental current."""

    __slots__ = ('entries',)

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(prop_name='entries', tpe=str, units='', cat=[PrpCat.PF3, PrpCat.Harmonics],
               definition='Semicolon-separated order, magnitude (pu), angle (degrees) entries.'),
    )

    def __init__(self, name: str = 'Harmonic spectrum', idtag: str | None = None,
                 code: str = '', entries: str = '') -> None:
        """Create a spectrum.

        :param name: Spectrum name.
        :param idtag: Unique identifier.
        :param code: Optional external identifier.
        :param entries: Harmonic order, magnitude and angle records.
        """
        EditableDevice.__init__(self, name=name, idtag=idtag, code=code,
                                device_type=DeviceType.HarmonicSpectrumDevice)
        self.entries: str = entries

    def get_values(self) -> Tuple[np.ndarray, np.ndarray]:
        """Parse the spectrum, rejecting ambiguous or non-physical records.

        :return: Harmonic orders and complex current multipliers.
        """
        records: list[str] = self.entries.split(';') if self.entries.strip() else list()
        orders: np.ndarray = np.empty(len(records), dtype=float)
        values: np.ndarray = np.empty(len(records), dtype=complex)
        for index, record in enumerate(records):
            fields: list[str] = record.split(',')
            if len(fields) != 3:
                raise ValueError('Spectrum entries must be order, magnitude, angle.')
            else:
                order: float = float(fields[0])
                magnitude: float = float(fields[1])
                angle: float = float(fields[2])
                if not np.isfinite(order) or order <= 1.0 or not np.isfinite(magnitude) or magnitude < 0.0 or not np.isfinite(angle):
                    raise ValueError('Spectrum orders must exceed one and values must be finite with non-negative magnitude.')
                else:
                    orders[index] = order
                    values[index] = magnitude * np.exp(1j * np.deg2rad(angle))
        if np.unique(orders).size != orders.size:
            raise ValueError('Spectrum contains duplicate orders.')
        else:
            return orders, values
