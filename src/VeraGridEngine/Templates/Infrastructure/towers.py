# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Published overhead-line configurations."""

from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.wire import Wire


def get_tower_catalogue() -> list[OverheadLineType]:
    """Create the EPRI three-phase distribution pole example.

    :return: Independent tower and conductor objects.
    """
    # Convert the source's miles, feet and inches to the units used by Wire.
    phase: Wire = Wire(name='EPRI Linnet phase', r=0.306 / 1.609344, max_current=0.530,
                       diameter=0.721 * 25.4, gmr=0.0244 * 304.8)
    neutral: Wire = Wire(name='EPRI 4/0 ACSR neutral', r=0.592 / 1.609344, max_current=0.340,
                         diameter=0.563 * 25.4, gmr=0.00814 * 304.8)
    tower: OverheadLineType = OverheadLineType(name='EPRI 13.8 kV Linnet distribution pole',
                                              Vnom=13.8, frequency=60.0)
    tower.comment = ('Source: EPRI OpenDSS WireData and LineGeometry tutorial, Kersting pole example: '
                     'https://www.youtube.com/watch?v=s8c9xq8IxUQ. '
                     'Positions and conductor properties from the published example; earth resistivity '
                     'defaults to 100 ohm-m and must be checked for the installation.')
    # The source positions are in feet above ground and relative to the pole.
    tower.add_wire_relationship(phase, -4.0 * 0.3048, 29.0 * 0.3048, 1)
    tower.add_wire_relationship(phase, -1.5 * 0.3048, 29.0 * 0.3048, 2)
    tower.add_wire_relationship(phase, 3.0 * 0.3048, 29.0 * 0.3048, 3)
    tower.add_wire_relationship(neutral, 0.0, 25.0 * 0.3048, 0)
    tower.compute()
    return [tower]
