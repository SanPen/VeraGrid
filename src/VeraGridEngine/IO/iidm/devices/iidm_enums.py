# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from enum import Enum


class TopologyKind(Enum):
    """IIDM voltage level topology kind."""
    BUS_BREAKER = "BUS_BREAKER"
    NODE_BREAKER = "NODE_BREAKER"


class SwitchKind(Enum):
    """IIDM switch kind."""
    BREAKER = "BREAKER"
    DISCONNECTOR = "DISCONNECTOR"
    LOAD_BREAK_SWITCH = "LOAD_BREAK_SWITCH"


class EnergySource(Enum):
    """IIDM generator energy source."""
    HYDRO = "HYDRO"
    NUCLEAR = "NUCLEAR"
    WIND = "WIND"
    THERMAL = "THERMAL"
    SOLAR = "SOLAR"
    OTHER = "OTHER"


class LoadType(Enum):
    """IIDM load type."""
    UNDEFINED = "UNDEFINED"
    AUXILIARY = "AUXILIARY"
    FICTITIOUS = "FICTITIOUS"


class RatioRegulationMode(Enum):
    """IIDM ratio tap changer regulation mode."""
    VOLTAGE = "VOLTAGE"
    REACTIVE_POWER = "REACTIVE_POWER"


class PhaseRegulationMode(Enum):
    """IIDM phase tap changer regulation mode."""
    CURRENT_LIMITER = "CURRENT_LIMITER"
    ACTIVE_POWER_CONTROL = "ACTIVE_POWER_CONTROL"
    FIXED_TAP = "FIXED_TAP"


class StaticVarCompensatorRegulationMode(Enum):
    """IIDM SVC regulation mode."""
    VOLTAGE = "VOLTAGE"
    REACTIVE_POWER = "REACTIVE_POWER"
    OFF = "OFF"


class ConvertersMode(Enum):
    """IIDM HVDC line converters operating mode."""
    SIDE_1_RECTIFIER_SIDE_2_INVERTER = "SIDE_1_RECTIFIER_SIDE_2_INVERTER"
    SIDE_1_INVERTER_SIDE_2_RECTIFIER = "SIDE_1_INVERTER_SIDE_2_RECTIFIER"


class Side(Enum):
    """IIDM terminal side."""
    ONE = "ONE"
    TWO = "TWO"
    THREE = "THREE"


class ShuntModelType(Enum):
    """IIDM shunt compensator model type."""
    LINEAR = "LINEAR"
    NON_LINEAR = "NON_LINEAR"


class AcDcConverterControlMode(Enum):
    """IIDM detailed AC/DC converter control mode."""
    P_PCC = "P_PCC"
    V_DC = "V_DC"
    P_PCC_DROOP = "P_PCC_DROOP"


class LineCommutatedConverterReactiveModel(Enum):
    """IIDM detailed LCC converter reactive model."""
    FIXED_POWER_FACTOR = "FIXED_POWER_FACTOR"
    CALCULATED_POWER_FACTOR = "CALCULATED_POWER_FACTOR"


class LimitType(Enum):
    """IIDM operational limit type."""
    CURRENT = "CURRENT"
    ACTIVE_POWER = "ACTIVE_POWER"
    APPARENT_POWER = "APPARENT_POWER"
