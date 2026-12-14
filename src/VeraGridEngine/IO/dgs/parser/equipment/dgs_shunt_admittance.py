# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Fundamental-frequency admittance of the explicit native ElmShnt circuits."""

from VeraGridEngine.IO.dgs.devices.injections.elmshnt import ElmShnt
import math
from enum import IntEnum

from VeraGridEngine.basic_structures import Logger



class DgsShuntTopology(IntEnum):
    """Electrical circuit selected by the native shunt topology field."""
    SeriesRlc = 0
    Reactor = 1
    Capacitor = 2
    DampedRlc = 3
    CtypeFilter = 4


def get_elmshnt_step_admittance(element: ElmShnt, frequency: float, logger: Logger) -> complex | None:
    """Reduce one native R/L/C step to its positive-sequence admittance.

    :param element: Parsed source shunt with optional explicit component fields.
    :param frequency: Network frequency in hertz.
    :param logger: Import diagnostics for invalid explicit electrical data.
    :return: Positive-sequence step admittance in siemens, or None for legacy exports.
    """
    # An unspecified connection cannot determine the phase scaling of components.
    if element.ctech is None:
        logger.add_warning('ElmShnt connection is unknown; using available rated power', device=element.loc_name)
        return None
    else:
        pass
    # Missing component columns select the existing rating-based legacy conversion.
    if element.shtype not in tuple(DgsShuntTopology):
        return None
    else:
        topology: DgsShuntTopology = DgsShuntTopology(element.shtype)
    if frequency <= 0.0 or not math.isfinite(frequency):
        logger.add_error('ElmShnt requires a positive finite frequency', device=element.loc_name)
        return 0j
    else:
        angular_frequency: float = 2.0 * math.pi * frequency
    branch_admittance: complex
    if topology == DgsShuntTopology.Capacitor:
        if element.ccap is None:
            return None
        else:
            # Native microfarads and microsiemens are SI-scaled before circuit reduction.
            conductance: float = 0.0 if element.gparac is None else element.gparac * 1e-6
            branch_admittance = complex(conductance, angular_frequency * element.ccap * 1e-6)
    else:
        if element.rrea is None or element.xrea is None:
            return None
        else:
            impedance: complex = complex(element.rrea, element.xrea)
        if topology == DgsShuntTopology.SeriesRlc or topology == DgsShuntTopology.DampedRlc:
            if element.ccap is None or element.ccap <= 0.0:
                return None
            else:
                if topology == DgsShuntTopology.DampedRlc:
                    # The damping resistor shunts the R-L branch, not the whole bank.
                    denominator: complex = impedance + element.rpara
                    if abs(denominator) > 1e-20:
                        impedance = impedance * element.rpara / denominator
                    else:
                        impedance = 0j
                else:
                    pass
                impedance += complex(0.0, -1.0 / (angular_frequency * element.ccap * 1e-6))
        elif topology == DgsShuntTopology.CtypeFilter:
            if element.c1 is None or element.c2 is None or element.c1 <= 0.0 or element.c2 <= 0.0:
                return None
            else:
                # C1 compensates the reactor inside the damped branch; C2 is in series.
                impedance += complex(0.0, -1.0 / (angular_frequency * element.c1 * 1e-6))
                denominator = impedance + element.rpara
                if abs(denominator) > 1e-20:
                    impedance = impedance * element.rpara / denominator
                else:
                    impedance = 0j
                impedance += complex(0.0, -1.0 / (angular_frequency * element.c2 * 1e-6))
        else:
            pass
        if abs(impedance) > 1e-20:
            branch_admittance = 1.0 / impedance
        else:
            logger.add_error('ElmShnt has zero explicit branch impedance', device=element.loc_name)
            return 0j
    # A delta branch sees line voltage; a star branch sees line-to-neutral voltage.
    # The equivalent star admittance is consequently three times a delta branch.
    factor: float = 3.0 if element.ctech == 0 else 1.0
    return factor * branch_admittance
