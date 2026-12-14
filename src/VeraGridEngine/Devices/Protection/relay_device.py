# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistent overcurrent relay device."""

import math

from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Devices.Parents.pointer_device_parent import PointerDeviceParent
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.enumerations import DeviceType, PrpCat, SubObjectType, ProtectionTimeMode, DistanceCharacteristic, ProtectionResetMode
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Devices.Protection.time_voltage_curve import TimeVoltageCurve


class OvercurrentRelayDevice(PointerDeviceParent):
    """Definite-time phase and ground relay linked to a monitored branch."""

    __slots__ = ('_terminal_to', '_phase_enabled', '_phase_pickup', '_phase_delay', '_ground_enabled', '_ground_pickup', '_ground_delay', '_breaker', '_breaker_time', '_active', '_phase_mode', '_ground_mode', '_phase_curve', '_ground_curve', '_phase_time_multiplier', '_ground_time_multiplier', '_phase_instantaneous', '_ground_instantaneous', '_negative_enabled', '_negative_pickup', '_negative_base_current', '_negative_i2t', '_negative_delay', '_undervoltage_enabled', '_undervoltage_pickup', '_undervoltage_delay', '_overvoltage_enabled', '_overvoltage_pickup', '_overvoltage_delay', '_undervoltage_curve', '_overvoltage_curve', '_reverse_power_enabled', '_reverse_power_pickup', '_reverse_power_delay', '_negative_voltage_enabled', '_negative_voltage_pickup', '_negative_voltage_delay', '_directional_enabled', '_directional_low_angle', '_directional_high_angle', '_directional_low_current', '_directional_high_current', '_directional_magnitude', '_directional_delay', '_directional_inner_delay', '_directional_inner_pickup', '_directional_inner_multiplier', '_directional_inner_curve', '_directional_power_blocking', '_distance_enabled', '_distance_z1_magnitude', '_distance_z1_angle', '_distance_z0_magnitude', '_distance_z0_angle', '_distance_phase_reach', '_distance_ground_reach', '_distance_reverse', '_distance_delay', '_distance_zone2_enabled', '_distance_zone2_phase_reach', '_distance_zone2_ground_reach', '_distance_zone2_reverse', '_distance_zone2_delay', '_distance_zone3_enabled', '_distance_zone3_phase_reach', '_distance_zone3_ground_reach', '_distance_zone3_reverse', '_distance_zone3_delay', '_distance_characteristic', '_distance_zone2_characteristic', '_distance_zone3_characteristic', '_phase_reset_mode', '_ground_reset_mode', '_phase_reset_time', '_ground_reset_time', '_phase_reset_curve', '_ground_reset_curve')

    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name='terminal_to', tpe=bool, definition='Monitor the to terminal instead of from', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_enabled', tpe=bool, definition='Enable phase protection', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_pickup', units='A', tpe=float, definition='Phase pickup current', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_delay', units='s', tpe=float, definition='Phase operating time', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_enabled', tpe=bool, definition='Enable ground protection', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_pickup', units='A', tpe=float, definition='Residual pickup current', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_delay', units='s', tpe=float, definition='Ground operating time', cat=[PrpCat.REL]),
        GCProp(prop_name='breaker', tpe=DeviceType.BranchDevice, definition='Controlled circuit breaker', cat=[PrpCat.REL]),
        GCProp(prop_name='breaker_time', units='s', tpe=float, definition='Breaker clearing time', cat=[PrpCat.REL]),
        GCProp(prop_name='active', tpe=bool, definition='Relay enabled', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_mode', tpe=ProtectionTimeMode, definition='Phase timing mode', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_mode', tpe=ProtectionTimeMode, definition='Ground timing mode', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Phase time-current curve', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Ground time-current curve', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_time_multiplier', tpe=float, definition='Phase curve time multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_time_multiplier', tpe=float, definition='Ground curve time multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_instantaneous', units='A', tpe=float, definition='Phase instantaneous pickup; zero disables', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_instantaneous', units='A', tpe=float, definition='Ground instantaneous pickup; zero disables', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_enabled', tpe=bool, definition='Enable negative-sequence current protection (46)', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_pickup', units='A', tpe=float, definition='Negative-sequence pickup current', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_base_current', units='A', tpe=float, definition='I-squared-t base current', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_i2t', units='s', tpe=float, definition='Negative-sequence I-squared-t limit in per-unit squared seconds', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_delay', units='s', tpe=float, definition='Fixed delay; zero uses I-squared-t timing', cat=[PrpCat.REL]),
        GCProp(prop_name='undervoltage_enabled', tpe=bool, definition='Enable undervoltage protection (27)', cat=[PrpCat.REL]),
        GCProp(prop_name='undervoltage_pickup', units='p.u.', tpe=float, definition='Undervoltage pickup voltage', cat=[PrpCat.REL]),
        GCProp(prop_name='undervoltage_delay', units='s', tpe=float, definition='Undervoltage operating time when no curve is set', cat=[PrpCat.REL]),
        GCProp(prop_name='undervoltage_curve', tpe=SubObjectType.TimeVoltageCurve, definition='Stepped undervoltage characteristic; overrides pickup and delay when populated', cat=[PrpCat.REL]),
        GCProp(prop_name='overvoltage_enabled', tpe=bool, definition='Enable overvoltage protection (59)', cat=[PrpCat.REL]),
        GCProp(prop_name='overvoltage_pickup', units='p.u.', tpe=float, definition='Overvoltage pickup voltage', cat=[PrpCat.REL]),
        GCProp(prop_name='overvoltage_delay', units='s', tpe=float, definition='Overvoltage operating time when no curve is set', cat=[PrpCat.REL]),
        GCProp(prop_name='overvoltage_curve', tpe=SubObjectType.TimeVoltageCurve, definition='Stepped overvoltage characteristic; overrides pickup and delay when populated', cat=[PrpCat.REL]),
        GCProp(prop_name='reverse_power_enabled', tpe=bool, definition='Enable reverse active power protection (32R)', cat=[PrpCat.REL]),
        GCProp(prop_name='reverse_power_pickup', units='kW', tpe=float, definition='Reverse active power pickup at monitored terminal', cat=[PrpCat.REL]),
        GCProp(prop_name='reverse_power_delay', units='s', tpe=float, definition='Reverse active power operating time', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_voltage_enabled', tpe=bool, definition='Enable negative-sequence voltage protection (47)', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_voltage_pickup', units='p.u.', tpe=float, definition='Negative-sequence voltage pickup on terminal base', cat=[PrpCat.REL]),
        GCProp(prop_name='negative_voltage_delay', units='s', tpe=float, definition='Negative-sequence voltage operating time', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_enabled', tpe=bool, definition='Enable directional phase overcurrent protection (67)', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_low_angle', units='deg', tpe=float, definition='Low-current trip-line tilt angle', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_high_angle', units='deg', tpe=float, definition='High-current trip-line tilt angle', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_low_current', units='A', tpe=float, definition='Low-current resistive trip setting', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_high_current', units='A', tpe=float, definition='High-current trip setting; zero disables', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_magnitude', units='A', tpe=float, definition='Current magnitude boundary; zero disables', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_delay', units='s', tpe=float, definition='Outer-region delay; zero uses phase curve if populated', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_inner_delay', units='s', tpe=float, definition='Inner-region delay; negative disables, zero uses inner curve if populated', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_inner_pickup', units='A', tpe=float, definition='Inner-region curve current multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_inner_multiplier', tpe=float, definition='Inner-region curve time multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_power_blocking', tpe=bool, definition='Block directional operation when positive-sequence active power is forward', cat=[PrpCat.REL]),
        GCProp(prop_name='directional_inner_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Inner directional region time-current curve', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_enabled', tpe=bool, definition='Enable distance protection (21)', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_z1_magnitude', units='Ω', tpe=float, definition='Positive-sequence reach impedance magnitude', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_z1_angle', units='deg', tpe=float, definition='Positive-sequence reach impedance angle', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_z0_magnitude', units='Ω', tpe=float, definition='Zero-sequence reach impedance magnitude', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_z0_angle', units='deg', tpe=float, definition='Zero-sequence reach impedance angle', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_phase_reach', units='p.u.', tpe=float, definition='Phase-loop reach multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_ground_reach', units='p.u.', tpe=float, definition='Ground-loop reach multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_reverse', tpe=bool, definition='Reverse the distance protection direction', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_delay', units='s', tpe=float, definition='Distance protection operating delay', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone2_enabled', tpe=bool, definition='Enable distance zone 2', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone2_phase_reach', units='p.u.', tpe=float, definition='Zone 2 phase-loop reach multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone2_ground_reach', units='p.u.', tpe=float, definition='Zone 2 ground-loop reach multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone2_reverse', tpe=bool, definition='Reverse distance zone 2 direction', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone2_delay', units='s', tpe=float, definition='Distance zone 2 operating delay', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone3_enabled', tpe=bool, definition='Enable distance zone 3', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone3_phase_reach', units='p.u.', tpe=float, definition='Zone 3 phase-loop reach multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone3_ground_reach', units='p.u.', tpe=float, definition='Zone 3 ground-loop reach multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone3_reverse', tpe=bool, definition='Reverse distance zone 3 direction', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone3_delay', units='s', tpe=float, definition='Distance zone 3 operating delay', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_characteristic', tpe=DistanceCharacteristic, definition='Zone 1 distance characteristic', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone2_characteristic', tpe=DistanceCharacteristic, definition='Zone 2 distance characteristic', cat=[PrpCat.REL]),
        GCProp(prop_name='distance_zone3_characteristic', tpe=DistanceCharacteristic, definition='Zone 3 distance characteristic', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_reset_mode', tpe=ProtectionResetMode, definition='Phase inverse-time element reset behavior', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_reset_mode', tpe=ProtectionResetMode, definition='Ground inverse-time element reset behavior', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_reset_time', units='s', tpe=float, definition='Phase full-travel reset time at zero current; zero uses IEC/IEEE value', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_reset_time', units='s', tpe=float, definition='Ground full-travel reset time at zero current; zero uses IEC/IEEE value', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_reset_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Phase full-travel reset curve below pickup', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_reset_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Ground full-travel reset curve below pickup', cat=[PrpCat.REL]),
    )

    def __init__(self, device: BranchParent | None = None, name: str = 'Overcurrent relay',
                 idtag: str | None = None, code: str = '', comment: str = '',
                 terminal_to: bool = False, phase_enabled: bool = True, phase_pickup: float = 100.0,
                 phase_delay: float = 0.2, ground_enabled: bool = False, ground_pickup: float = 100.0,
                 ground_delay: float = 0.2, breaker: BranchParent | None = None, breaker_time: float = 0.0,
                 active: bool = True) -> None:
        """Create a relay with primary current settings in amperes.

        :param device: Monitored branch.
        :param name: Relay name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :param terminal_to: True for the branch to terminal.
        :param phase_enabled: Enable the phase element.
        :param phase_pickup: Phase pickup in amperes.
        :param phase_delay: Phase operating time in seconds.
        :param ground_enabled: Enable the residual current element.
        :param ground_pickup: Residual pickup in amperes.
        :param ground_delay: Ground operating time in seconds.
        :param breaker: Controlled switch, if represented.
        :param breaker_time: Breaker operating time in seconds.
        :param active: Whether the relay is enabled.
        :return: None.
        """
        # Restrict the monitored equipment before the parent stores its identity.
        if device is not None and not isinstance(device, BranchParent):
            raise ValueError('The monitored device must be a branch')
        else:
            pass
        PointerDeviceParent.__init__(self, idtag=idtag, device=device, name=name, code=code, comment=comment,
                                     device_type=DeviceType.OvercurrentRelayDevice,
                                     pointer_dev_tpes=[DeviceType.LineDevice, DeviceType.Transformer2WDevice,
                                                       DeviceType.WindingDevice, DeviceType.SwitchDevice,
                                                       DeviceType.SeriesReactanceDevice])
        self.terminal_to: bool = terminal_to
        self.phase_enabled: bool = phase_enabled
        self.phase_pickup: float = phase_pickup
        self.phase_delay: float = phase_delay
        self.ground_enabled: bool = ground_enabled
        self.ground_pickup: float = ground_pickup
        self.ground_delay: float = ground_delay
        self.breaker: BranchParent | None = breaker
        self.breaker_time: float = breaker_time
        self.active: bool = active
        self.phase_mode: ProtectionTimeMode = ProtectionTimeMode.Definite
        self.ground_mode: ProtectionTimeMode = ProtectionTimeMode.Definite
        self.phase_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.ground_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.phase_time_multiplier: float = 1.0
        self.ground_time_multiplier: float = 1.0
        self.phase_instantaneous: float = 0.0
        self.ground_instantaneous: float = 0.0
        self.negative_enabled: bool = False
        self.negative_pickup: float = 20.0
        self.negative_base_current: float = 100.0
        self.negative_i2t: float = 1.0
        self.negative_delay: float = 0.0
        self.undervoltage_enabled: bool = False
        self.undervoltage_pickup: float = 0.9
        self.undervoltage_delay: float = 0.2
        self.overvoltage_enabled: bool = False
        self.overvoltage_pickup: float = 1.1
        self.overvoltage_delay: float = 0.2
        self.undervoltage_curve: TimeVoltageCurve = TimeVoltageCurve()
        self.overvoltage_curve: TimeVoltageCurve = TimeVoltageCurve()
        self.reverse_power_enabled: bool = False
        self.reverse_power_pickup: float = 1.0
        self.reverse_power_delay: float = 0.1
        self.negative_voltage_enabled: bool = False
        self.negative_voltage_pickup: float = 0.02
        self.negative_voltage_delay: float = 0.1
        self.directional_enabled: bool = False
        self.directional_low_angle: float = 90.0
        self.directional_high_angle: float = 90.0
        self.directional_low_current: float = 0.0
        self.directional_high_current: float = 0.0
        self.directional_magnitude: float = 0.0
        self.directional_delay: float = 0.1
        self.directional_inner_delay: float = -1.0
        self.directional_inner_pickup: float = 1.0
        self.directional_inner_multiplier: float = 1.0
        self.directional_power_blocking: bool = True
        self.directional_inner_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.distance_enabled: bool = False
        self.distance_z1_magnitude: float = 0.7
        self.distance_z1_angle: float = 64.0
        self.distance_z0_magnitude: float = 2.1
        self.distance_z0_angle: float = 68.0
        self.distance_phase_reach: float = 0.7
        self.distance_ground_reach: float = 0.7
        self.distance_reverse: bool = False
        self.distance_delay: float = 0.1
        self.distance_zone2_enabled: bool = False
        self.distance_zone2_phase_reach: float = 1.2
        self.distance_zone2_ground_reach: float = 1.2
        self.distance_zone2_reverse: bool = False
        self.distance_zone2_delay: float = 0.3
        self.distance_zone3_enabled: bool = False
        self.distance_zone3_phase_reach: float = 1.5
        self.distance_zone3_ground_reach: float = 1.5
        self.distance_zone3_reverse: bool = False
        self.distance_zone3_delay: float = 0.6
        self.distance_characteristic: DistanceCharacteristic = DistanceCharacteristic.Rectangle
        self.distance_zone2_characteristic: DistanceCharacteristic = DistanceCharacteristic.Rectangle
        self.distance_zone3_characteristic: DistanceCharacteristic = DistanceCharacteristic.Rectangle
        self.phase_reset_mode: ProtectionResetMode = ProtectionResetMode.Instantaneous
        self.ground_reset_mode: ProtectionResetMode = ProtectionResetMode.Instantaneous
        self.phase_reset_time: float = 0.0
        self.ground_reset_time: float = 0.0
        self.phase_reset_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.ground_reset_curve: TimeCurrentCurve = TimeCurrentCurve()

    @property
    def phase_reset_curve(self) -> TimeCurrentCurve:
        """Return the phase full-travel reset characteristic.

        :return: Reset time versus pickup multiple.
        """
        return self._phase_reset_curve

    @phase_reset_curve.setter
    def phase_reset_curve(self, value: TimeCurrentCurve) -> None:
        """Set the phase full-travel reset characteristic.

        :param value: Time-current curve.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._phase_reset_curve = value
        else:
            raise ValueError('Invalid phase reset curve')

    @property
    def ground_reset_curve(self) -> TimeCurrentCurve:
        """Return the ground full-travel reset characteristic.

        :return: Reset time versus pickup multiple.
        """
        return self._ground_reset_curve

    @ground_reset_curve.setter
    def ground_reset_curve(self, value: TimeCurrentCurve) -> None:
        """Set the ground full-travel reset characteristic.

        :param value: Time-current curve.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._ground_reset_curve = value
        else:
            raise ValueError('Invalid ground reset curve')

    @property
    def phase_reset_time(self) -> float:
        """Return the phase full-travel reset time at zero current.

        :return: Seconds, or zero for the analytical default.
        """
        return self._phase_reset_time

    @phase_reset_time.setter
    def phase_reset_time(self, value: float) -> None:
        """Set the phase full-travel reset time at zero current.

        :param value: Nonnegative finite seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._phase_reset_time = float(value)
        else:
            raise ValueError('Invalid phase reset time')

    @property
    def ground_reset_time(self) -> float:
        """Return the ground full-travel reset time at zero current.

        :return: Seconds, or zero for the analytical default.
        """
        return self._ground_reset_time

    @ground_reset_time.setter
    def ground_reset_time(self, value: float) -> None:
        """Set the ground full-travel reset time at zero current.

        :param value: Nonnegative finite seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._ground_reset_time = float(value)
        else:
            raise ValueError('Invalid ground reset time')

    @property
    def phase_reset_mode(self) -> ProtectionResetMode:
        """Return the phase inverse-time reset behavior.

        :return: Reset mode.
        """
        return self._phase_reset_mode

    @phase_reset_mode.setter
    def phase_reset_mode(self, value: ProtectionResetMode) -> None:
        """Set the phase inverse-time reset behavior.

        :param value: Reset mode.
        :return: None.
        """
        if isinstance(value, ProtectionResetMode):
            self._phase_reset_mode = value
        else:
            raise ValueError('Invalid phase reset mode')

    @property
    def ground_reset_mode(self) -> ProtectionResetMode:
        """Return the ground inverse-time reset behavior.

        :return: Reset mode.
        """
        return self._ground_reset_mode

    @ground_reset_mode.setter
    def ground_reset_mode(self, value: ProtectionResetMode) -> None:
        """Set the ground inverse-time reset behavior.

        :param value: Reset mode.
        :return: None.
        """
        if isinstance(value, ProtectionResetMode):
            self._ground_reset_mode = value
        else:
            raise ValueError('Invalid ground reset mode')

    @property
    def distance_characteristic(self) -> DistanceCharacteristic:
        """Return the configured distance characteristic.

        :return: Characteristic type.
        """
        return self._distance_characteristic

    @distance_characteristic.setter
    def distance_characteristic(self, value: DistanceCharacteristic) -> None:
        """Set the distance characteristic.

        :param value: Characteristic type.
        :return: None.
        """
        if isinstance(value, DistanceCharacteristic):
            self._distance_characteristic = value
        else:
            raise ValueError('Invalid distance_characteristic')

    @property
    def distance_zone2_characteristic(self) -> DistanceCharacteristic:
        """Return the configured distance characteristic.

        :return: Characteristic type.
        """
        return self._distance_zone2_characteristic

    @distance_zone2_characteristic.setter
    def distance_zone2_characteristic(self, value: DistanceCharacteristic) -> None:
        """Set the distance characteristic.

        :param value: Characteristic type.
        :return: None.
        """
        if isinstance(value, DistanceCharacteristic):
            self._distance_zone2_characteristic = value
        else:
            raise ValueError('Invalid distance_zone2_characteristic')

    @property
    def distance_zone3_characteristic(self) -> DistanceCharacteristic:
        """Return the configured distance characteristic.

        :return: Characteristic type.
        """
        return self._distance_zone3_characteristic

    @distance_zone3_characteristic.setter
    def distance_zone3_characteristic(self, value: DistanceCharacteristic) -> None:
        """Set the distance characteristic.

        :param value: Characteristic type.
        :return: None.
        """
        if isinstance(value, DistanceCharacteristic):
            self._distance_zone3_characteristic = value
        else:
            raise ValueError('Invalid distance_zone3_characteristic')

    @property
    def distance_zone2_enabled(self) -> bool:
        """Return enable distance zone 2.

        :return: Configured value.
        """
        return self._distance_zone2_enabled

    @distance_zone2_enabled.setter
    def distance_zone2_enabled(self, value: bool) -> None:
        """Set enable distance zone 2.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._distance_zone2_enabled = value
        else:
            raise ValueError('Invalid distance_zone2_enabled')

    @property
    def distance_zone2_phase_reach(self) -> float:
        """Return zone 2 phase-loop reach multiplier.

        :return: Configured value.
        """
        return self._distance_zone2_phase_reach

    @distance_zone2_phase_reach.setter
    def distance_zone2_phase_reach(self, value: float) -> None:
        """Set zone 2 phase-loop reach multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_zone2_phase_reach = float(value)
        else:
            raise ValueError('Invalid distance_zone2_phase_reach')

    @property
    def distance_zone2_ground_reach(self) -> float:
        """Return zone 2 ground-loop reach multiplier.

        :return: Configured value.
        """
        return self._distance_zone2_ground_reach

    @distance_zone2_ground_reach.setter
    def distance_zone2_ground_reach(self, value: float) -> None:
        """Set zone 2 ground-loop reach multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_zone2_ground_reach = float(value)
        else:
            raise ValueError('Invalid distance_zone2_ground_reach')

    @property
    def distance_zone2_reverse(self) -> bool:
        """Return reverse distance zone 2 direction.

        :return: Configured value.
        """
        return self._distance_zone2_reverse

    @distance_zone2_reverse.setter
    def distance_zone2_reverse(self, value: bool) -> None:
        """Set reverse distance zone 2 direction.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._distance_zone2_reverse = value
        else:
            raise ValueError('Invalid distance_zone2_reverse')

    @property
    def distance_zone2_delay(self) -> float:
        """Return distance zone 2 operating delay.

        :return: Configured value.
        """
        return self._distance_zone2_delay

    @distance_zone2_delay.setter
    def distance_zone2_delay(self, value: float) -> None:
        """Set distance zone 2 operating delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._distance_zone2_delay = float(value)
        else:
            raise ValueError('Invalid distance_zone2_delay')

    @property
    def distance_zone3_enabled(self) -> bool:
        """Return enable distance zone 3.

        :return: Configured value.
        """
        return self._distance_zone3_enabled

    @distance_zone3_enabled.setter
    def distance_zone3_enabled(self, value: bool) -> None:
        """Set enable distance zone 3.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._distance_zone3_enabled = value
        else:
            raise ValueError('Invalid distance_zone3_enabled')

    @property
    def distance_zone3_phase_reach(self) -> float:
        """Return zone 3 phase-loop reach multiplier.

        :return: Configured value.
        """
        return self._distance_zone3_phase_reach

    @distance_zone3_phase_reach.setter
    def distance_zone3_phase_reach(self, value: float) -> None:
        """Set zone 3 phase-loop reach multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_zone3_phase_reach = float(value)
        else:
            raise ValueError('Invalid distance_zone3_phase_reach')

    @property
    def distance_zone3_ground_reach(self) -> float:
        """Return zone 3 ground-loop reach multiplier.

        :return: Configured value.
        """
        return self._distance_zone3_ground_reach

    @distance_zone3_ground_reach.setter
    def distance_zone3_ground_reach(self, value: float) -> None:
        """Set zone 3 ground-loop reach multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_zone3_ground_reach = float(value)
        else:
            raise ValueError('Invalid distance_zone3_ground_reach')

    @property
    def distance_zone3_reverse(self) -> bool:
        """Return reverse distance zone 3 direction.

        :return: Configured value.
        """
        return self._distance_zone3_reverse

    @distance_zone3_reverse.setter
    def distance_zone3_reverse(self, value: bool) -> None:
        """Set reverse distance zone 3 direction.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._distance_zone3_reverse = value
        else:
            raise ValueError('Invalid distance_zone3_reverse')

    @property
    def distance_zone3_delay(self) -> float:
        """Return distance zone 3 operating delay.

        :return: Configured value.
        """
        return self._distance_zone3_delay

    @distance_zone3_delay.setter
    def distance_zone3_delay(self, value: float) -> None:
        """Set distance zone 3 operating delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._distance_zone3_delay = float(value)
        else:
            raise ValueError('Invalid distance_zone3_delay')

    @property
    def distance_enabled(self) -> bool:
        """Return enable distance protection (21).

        :return: Configured value.
        """
        return self._distance_enabled

    @distance_enabled.setter
    def distance_enabled(self, value: bool) -> None:
        """Set enable distance protection (21).

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._distance_enabled = value
        else:
            raise ValueError('Invalid distance_enabled')

    @property
    def distance_z1_magnitude(self) -> float:
        """Return positive-sequence reach impedance magnitude.

        :return: Configured value.
        """
        return self._distance_z1_magnitude

    @distance_z1_magnitude.setter
    def distance_z1_magnitude(self, value: float) -> None:
        """Set positive-sequence reach impedance magnitude.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_z1_magnitude = float(value)
        else:
            raise ValueError('Invalid distance_z1_magnitude')

    @property
    def distance_z1_angle(self) -> float:
        """Return positive-sequence reach impedance angle.

        :return: Configured value.
        """
        return self._distance_z1_angle

    @distance_z1_angle.setter
    def distance_z1_angle(self, value: float) -> None:
        """Set positive-sequence reach impedance angle.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and -360.0 < value < 360.0:
            self._distance_z1_angle = float(value)
        else:
            raise ValueError('Invalid distance_z1_angle')

    @property
    def distance_z0_magnitude(self) -> float:
        """Return zero-sequence reach impedance magnitude.

        :return: Configured value.
        """
        return self._distance_z0_magnitude

    @distance_z0_magnitude.setter
    def distance_z0_magnitude(self, value: float) -> None:
        """Set zero-sequence reach impedance magnitude.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._distance_z0_magnitude = float(value)
        else:
            raise ValueError('Invalid distance_z0_magnitude')

    @property
    def distance_z0_angle(self) -> float:
        """Return zero-sequence reach impedance angle.

        :return: Configured value.
        """
        return self._distance_z0_angle

    @distance_z0_angle.setter
    def distance_z0_angle(self, value: float) -> None:
        """Set zero-sequence reach impedance angle.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and -360.0 < value < 360.0:
            self._distance_z0_angle = float(value)
        else:
            raise ValueError('Invalid distance_z0_angle')

    @property
    def distance_phase_reach(self) -> float:
        """Return phase-loop reach multiplier.

        :return: Configured value.
        """
        return self._distance_phase_reach

    @distance_phase_reach.setter
    def distance_phase_reach(self, value: float) -> None:
        """Set phase-loop reach multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_phase_reach = float(value)
        else:
            raise ValueError('Invalid distance_phase_reach')

    @property
    def distance_ground_reach(self) -> float:
        """Return ground-loop reach multiplier.

        :return: Configured value.
        """
        return self._distance_ground_reach

    @distance_ground_reach.setter
    def distance_ground_reach(self, value: float) -> None:
        """Set ground-loop reach multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._distance_ground_reach = float(value)
        else:
            raise ValueError('Invalid distance_ground_reach')

    @property
    def distance_reverse(self) -> bool:
        """Return reverse the distance protection direction.

        :return: Configured value.
        """
        return self._distance_reverse

    @distance_reverse.setter
    def distance_reverse(self, value: bool) -> None:
        """Set reverse the distance protection direction.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._distance_reverse = value
        else:
            raise ValueError('Invalid distance_reverse')

    @property
    def distance_delay(self) -> float:
        """Return distance protection operating delay.

        :return: Configured value.
        """
        return self._distance_delay

    @distance_delay.setter
    def distance_delay(self, value: float) -> None:
        """Set distance protection operating delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._distance_delay = float(value)
        else:
            raise ValueError('Invalid distance_delay')

    @property
    def directional_enabled(self) -> bool:
        """Return enable directional phase overcurrent protection (67).

        :return: Configured value.
        """
        return self._directional_enabled

    @directional_enabled.setter
    def directional_enabled(self, value: bool) -> None:
        """Set enable directional phase overcurrent protection (67).

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._directional_enabled = value
        else:
            raise ValueError('Invalid directional_enabled')

    @property
    def directional_low_angle(self) -> float:
        """Return low-current trip-line tilt angle.

        :return: Configured value.
        """
        return self._directional_low_angle

    @directional_low_angle.setter
    def directional_low_angle(self, value: float) -> None:
        """Set low-current trip-line tilt angle.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and 0.0 <= value < 360.0:
            self._directional_low_angle = float(value)
        else:
            raise ValueError('Invalid directional_low_angle')

    @property
    def directional_high_angle(self) -> float:
        """Return high-current trip-line tilt angle.

        :return: Configured value.
        """
        return self._directional_high_angle

    @directional_high_angle.setter
    def directional_high_angle(self, value: float) -> None:
        """Set high-current trip-line tilt angle.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and 0.0 <= value < 360.0:
            self._directional_high_angle = float(value)
        else:
            raise ValueError('Invalid directional_high_angle')

    @property
    def directional_low_current(self) -> float:
        """Return low-current resistive trip setting.

        :return: Configured value.
        """
        return self._directional_low_current

    @directional_low_current.setter
    def directional_low_current(self, value: float) -> None:
        """Set low-current resistive trip setting.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._directional_low_current = float(value)
        else:
            raise ValueError('Invalid directional_low_current')

    @property
    def directional_high_current(self) -> float:
        """Return high-current trip setting; zero disables.

        :return: Configured value.
        """
        return self._directional_high_current

    @directional_high_current.setter
    def directional_high_current(self, value: float) -> None:
        """Set high-current trip setting; zero disables.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._directional_high_current = float(value)
        else:
            raise ValueError('Invalid directional_high_current')

    @property
    def directional_magnitude(self) -> float:
        """Return current magnitude boundary; zero disables.

        :return: Configured value.
        """
        return self._directional_magnitude

    @directional_magnitude.setter
    def directional_magnitude(self, value: float) -> None:
        """Set current magnitude boundary; zero disables.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._directional_magnitude = float(value)
        else:
            raise ValueError('Invalid directional_magnitude')

    @property
    def directional_delay(self) -> float:
        """Return outer-region delay; zero uses phase curve if populated.

        :return: Configured value.
        """
        return self._directional_delay

    @directional_delay.setter
    def directional_delay(self, value: float) -> None:
        """Set outer-region delay; zero uses phase curve if populated.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._directional_delay = float(value)
        else:
            raise ValueError('Invalid directional_delay')

    @property
    def directional_inner_delay(self) -> float:
        """Return inner-region delay; negative disables, zero uses inner curve if populated.

        :return: Configured value.
        """
        return self._directional_inner_delay

    @directional_inner_delay.setter
    def directional_inner_delay(self, value: float) -> None:
        """Set inner-region delay; negative disables, zero uses inner curve if populated.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= -1.0:
            self._directional_inner_delay = float(value)
        else:
            raise ValueError('Invalid directional_inner_delay')

    @property
    def directional_inner_pickup(self) -> float:
        """Return inner-region curve current multiplier.

        :return: Configured value.
        """
        return self._directional_inner_pickup

    @directional_inner_pickup.setter
    def directional_inner_pickup(self, value: float) -> None:
        """Set inner-region curve current multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._directional_inner_pickup = float(value)
        else:
            raise ValueError('Invalid directional_inner_pickup')

    @property
    def directional_inner_multiplier(self) -> float:
        """Return inner-region curve time multiplier.

        :return: Configured value.
        """
        return self._directional_inner_multiplier

    @directional_inner_multiplier.setter
    def directional_inner_multiplier(self, value: float) -> None:
        """Set inner-region curve time multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._directional_inner_multiplier = float(value)
        else:
            raise ValueError('Invalid directional_inner_multiplier')

    @property
    def directional_power_blocking(self) -> bool:
        """Return block directional operation when positive-sequence active power is forward.

        :return: Configured value.
        """
        return self._directional_power_blocking

    @directional_power_blocking.setter
    def directional_power_blocking(self, value: bool) -> None:
        """Set block directional operation when positive-sequence active power is forward.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._directional_power_blocking = value
        else:
            raise ValueError('Invalid directional_power_blocking')

    @property
    def directional_inner_curve(self) -> TimeCurrentCurve:
        """Return the directional inner-region characteristic.

        :return: Time-current curve.
        """
        return self._directional_inner_curve

    @directional_inner_curve.setter
    def directional_inner_curve(self, value: TimeCurrentCurve) -> None:
        """Set the directional inner-region characteristic.

        :param value: Time-current curve.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._directional_inner_curve = value
        else:
            raise ValueError('Invalid directional inner curve')

    @property
    def negative_voltage_enabled(self) -> bool:
        """Return the negative-sequence voltage enabled.

        :return: Configured value.
        """
        return self._negative_voltage_enabled

    @negative_voltage_enabled.setter
    def negative_voltage_enabled(self, value: bool) -> None:
        """Set the negative-sequence voltage enabled.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._negative_voltage_enabled = value
        else:
            raise ValueError('Invalid negative-sequence voltage enabled')

    @property
    def negative_voltage_pickup(self) -> float:
        """Return the negative-sequence voltage pickup.

        :return: Configured value.
        """
        return self._negative_voltage_pickup

    @negative_voltage_pickup.setter
    def negative_voltage_pickup(self, value: float) -> None:
        """Set the negative-sequence voltage pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._negative_voltage_pickup = float(value)
        else:
            raise ValueError('Invalid negative-sequence voltage pickup')

    @property
    def negative_voltage_delay(self) -> float:
        """Return the negative-sequence voltage delay.

        :return: Configured value.
        """
        return self._negative_voltage_delay

    @negative_voltage_delay.setter
    def negative_voltage_delay(self, value: float) -> None:
        """Set the negative-sequence voltage delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._negative_voltage_delay = float(value)
        else:
            raise ValueError('Invalid negative-sequence voltage delay')

    @property
    def reverse_power_enabled(self) -> bool:
        """Return the reverse power enabled.

        :return: Configured value.
        """
        return self._reverse_power_enabled

    @reverse_power_enabled.setter
    def reverse_power_enabled(self, value: bool) -> None:
        """Set the reverse power enabled.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._reverse_power_enabled = value
        else:
            raise ValueError('Invalid reverse power enabled')

    @property
    def reverse_power_pickup(self) -> float:
        """Return the reverse power pickup.

        :return: Configured value.
        """
        return self._reverse_power_pickup

    @reverse_power_pickup.setter
    def reverse_power_pickup(self, value: float) -> None:
        """Set the reverse power pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._reverse_power_pickup = float(value)
        else:
            raise ValueError('Invalid reverse power pickup')

    @property
    def reverse_power_delay(self) -> float:
        """Return the reverse power delay.

        :return: Configured value.
        """
        return self._reverse_power_delay

    @reverse_power_delay.setter
    def reverse_power_delay(self, value: float) -> None:
        """Set the reverse power delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._reverse_power_delay = float(value)
        else:
            raise ValueError('Invalid reverse power delay')

    @property
    def undervoltage_curve(self) -> TimeVoltageCurve:
        """Return the undervoltage characteristic.

        :return: Voltage and time points.
        """
        return self._undervoltage_curve

    @undervoltage_curve.setter
    def undervoltage_curve(self, value: TimeVoltageCurve) -> None:
        """Set the undervoltage characteristic.

        :param value: Validated voltage characteristic.
        :return: None.
        """
        if isinstance(value, TimeVoltageCurve):
            self._undervoltage_curve = value
        else:
            raise ValueError('Invalid undervoltage curve')

    @property
    def overvoltage_curve(self) -> TimeVoltageCurve:
        """Return the overvoltage characteristic.

        :return: Voltage and time points.
        """
        return self._overvoltage_curve

    @overvoltage_curve.setter
    def overvoltage_curve(self, value: TimeVoltageCurve) -> None:
        """Set the overvoltage characteristic.

        :param value: Validated voltage characteristic.
        :return: None.
        """
        if isinstance(value, TimeVoltageCurve):
            self._overvoltage_curve = value
        else:
            raise ValueError('Invalid overvoltage curve')

    @property
    def undervoltage_enabled(self) -> bool:
        """Return the undervoltage enabled.

        :return: Configured value.
        """
        return self._undervoltage_enabled

    @undervoltage_enabled.setter
    def undervoltage_enabled(self, value: bool) -> None:
        """Set the undervoltage enabled.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._undervoltage_enabled = value
        else:
            raise ValueError('Invalid undervoltage enabled')

    @property
    def undervoltage_pickup(self) -> float:
        """Return the undervoltage pickup.

        :return: Configured value.
        """
        return self._undervoltage_pickup

    @undervoltage_pickup.setter
    def undervoltage_pickup(self, value: float) -> None:
        """Set the undervoltage pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._undervoltage_pickup = float(value)
        else:
            raise ValueError('Invalid undervoltage pickup')

    @property
    def undervoltage_delay(self) -> float:
        """Return the undervoltage delay.

        :return: Configured value.
        """
        return self._undervoltage_delay

    @undervoltage_delay.setter
    def undervoltage_delay(self, value: float) -> None:
        """Set the undervoltage delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._undervoltage_delay = float(value)
        else:
            raise ValueError('Invalid undervoltage delay')

    @property
    def overvoltage_enabled(self) -> bool:
        """Return the overvoltage enabled.

        :return: Configured value.
        """
        return self._overvoltage_enabled

    @overvoltage_enabled.setter
    def overvoltage_enabled(self, value: bool) -> None:
        """Set the overvoltage enabled.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._overvoltage_enabled = value
        else:
            raise ValueError('Invalid overvoltage enabled')

    @property
    def overvoltage_pickup(self) -> float:
        """Return the overvoltage pickup.

        :return: Configured value.
        """
        return self._overvoltage_pickup

    @overvoltage_pickup.setter
    def overvoltage_pickup(self, value: float) -> None:
        """Set the overvoltage pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._overvoltage_pickup = float(value)
        else:
            raise ValueError('Invalid overvoltage pickup')

    @property
    def overvoltage_delay(self) -> float:
        """Return the overvoltage delay.

        :return: Configured value.
        """
        return self._overvoltage_delay

    @overvoltage_delay.setter
    def overvoltage_delay(self, value: float) -> None:
        """Set the overvoltage delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._overvoltage_delay = float(value)
        else:
            raise ValueError('Invalid overvoltage delay')

    @property
    def negative_enabled(self) -> bool:
        """Return whether negative-sequence protection is enabled.

        :return: Element enabled state.
        """
        return self._negative_enabled

    @negative_enabled.setter
    def negative_enabled(self, value: bool) -> None:
        """Set the negative-sequence protection state.

        :param value: Element enabled state.
        :return: None.
        """
        if isinstance(value, bool):
            self._negative_enabled = value
        else:
            raise ValueError('Negative-sequence enabled state must be a boolean')

    @property
    def negative_pickup(self) -> float:
        """Return the negative-sequence pickup in amperes.

        :return: Pickup current.
        """
        return self._negative_pickup

    @negative_pickup.setter
    def negative_pickup(self, value: float) -> None:
        """Set the negative-sequence pickup in amperes.

        :param value: Positive finite current.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._negative_pickup = float(value)
        else:
            raise ValueError('Negative-sequence pickup must be positive and finite')

    @property
    def negative_base_current(self) -> float:
        """Return the I-squared-t base current in amperes.

        :return: Base current.
        """
        return self._negative_base_current

    @negative_base_current.setter
    def negative_base_current(self, value: float) -> None:
        """Set the I-squared-t base current in amperes.

        :param value: Positive finite current.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._negative_base_current = float(value)
        else:
            raise ValueError('Negative-sequence base current must be positive and finite')

    @property
    def negative_i2t(self) -> float:
        """Return the I-squared-t limit.

        :return: Limit in per-unit squared seconds.
        """
        return self._negative_i2t

    @negative_i2t.setter
    def negative_i2t(self, value: float) -> None:
        """Set the I-squared-t limit.

        :param value: Positive finite limit.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._negative_i2t = float(value)
        else:
            raise ValueError('Negative-sequence I-squared-t limit must be positive and finite')

    @property
    def negative_delay(self) -> float:
        """Return the fixed delay or zero for I-squared-t timing.

        :return: Delay in seconds.
        """
        return self._negative_delay

    @negative_delay.setter
    def negative_delay(self, value: float) -> None:
        """Set the fixed delay or zero for I-squared-t timing.

        :param value: Nonnegative finite delay in seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._negative_delay = float(value)
        else:
            raise ValueError('Negative-sequence delay must be nonnegative and finite')

    @property
    def device(self) -> BranchParent | None:
        """Return the monitored branch.

        :return: Branch, or None if unconfigured.
        """
        return self._device

    @device.setter
    def device(self, value: BranchParent | None) -> None:
        """Set the monitored branch and keep its serialized identity in sync.

        :param value: Branch, or None to clear the measurement connection.
        :return: None.
        """
        if isinstance(value, BranchParent):
            self._device = value
            self._device_idtag = value.idtag
            self._device_name = value.name
            self._tpe = value.device_type
        elif value is None:
            self._device = None
            self._device_idtag = ''
            self._device_name = 'No device'
            self._tpe = DeviceType.NoDevice
        else:
            raise ValueError('The monitored device must be a branch')

    @property
    def terminal_to(self) -> bool:
        """Return terminal to.

        :return: Current value.
        """
        return self._terminal_to

    @terminal_to.setter
    def terminal_to(self, value: bool) -> None:
        """Validate and set terminal to.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._terminal_to = value
        else:
            raise ValueError("Invalid terminal to")

    @property
    def phase_enabled(self) -> bool:
        """Return phase enabled.

        :return: Current value.
        """
        return self._phase_enabled

    @phase_enabled.setter
    def phase_enabled(self, value: bool) -> None:
        """Validate and set phase enabled.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._phase_enabled = value
        else:
            raise ValueError("Invalid phase enabled")

    @property
    def phase_pickup(self) -> float:
        """Return phase pickup.

        :return: Current value.
        """
        return self._phase_pickup

    @phase_pickup.setter
    def phase_pickup(self, value: float) -> None:
        """Validate and set phase pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._phase_pickup = float(value)
        else:
            raise ValueError("Invalid phase pickup")

    @property
    def phase_delay(self) -> float:
        """Return phase delay.

        :return: Current value.
        """
        return self._phase_delay

    @phase_delay.setter
    def phase_delay(self, value: float) -> None:
        """Validate and set phase delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._phase_delay = float(value)
        else:
            raise ValueError("Invalid phase delay")

    @property
    def ground_enabled(self) -> bool:
        """Return ground enabled.

        :return: Current value.
        """
        return self._ground_enabled

    @ground_enabled.setter
    def ground_enabled(self, value: bool) -> None:
        """Validate and set ground enabled.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._ground_enabled = value
        else:
            raise ValueError("Invalid ground enabled")

    @property
    def ground_pickup(self) -> float:
        """Return ground pickup.

        :return: Current value.
        """
        return self._ground_pickup

    @ground_pickup.setter
    def ground_pickup(self, value: float) -> None:
        """Validate and set ground pickup.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._ground_pickup = float(value)
        else:
            raise ValueError("Invalid ground pickup")

    @property
    def ground_delay(self) -> float:
        """Return ground delay.

        :return: Current value.
        """
        return self._ground_delay

    @ground_delay.setter
    def ground_delay(self, value: float) -> None:
        """Validate and set ground delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._ground_delay = float(value)
        else:
            raise ValueError("Invalid ground delay")

    @property
    def breaker(self) -> BranchParent | None:
        """Return breaker.

        :return: Current value.
        """
        return self._breaker

    @breaker.setter
    def breaker(self, value: BranchParent | None) -> None:
        """Validate and set breaker.

        :param value: New value.
        :return: None.
        """
        if value is None or isinstance(value, BranchParent):
            self._breaker = value
        else:
            raise ValueError("Invalid breaker")

    @property
    def breaker_time(self) -> float:
        """Return breaker time.

        :return: Current value.
        """
        return self._breaker_time

    @breaker_time.setter
    def breaker_time(self, value: float) -> None:
        """Validate and set breaker time.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._breaker_time = float(value)
        else:
            raise ValueError("Invalid breaker time")

    @property
    def active(self) -> bool:
        """Return active.

        :return: Current value.
        """
        return self._active

    @active.setter
    def active(self, value: bool) -> None:
        """Validate and set active.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, bool):
            self._active = value
        else:
            raise ValueError("Invalid active")

    @property
    def phase_mode(self) -> ProtectionTimeMode:
        """Return phase mode.

        :return: Current value.
        """
        return self._phase_mode

    @phase_mode.setter
    def phase_mode(self, value: ProtectionTimeMode) -> None:
        """Validate and set phase mode.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, ProtectionTimeMode):
            self._phase_mode = value
        else:
            raise ValueError("Invalid phase mode")

    @property
    def ground_mode(self) -> ProtectionTimeMode:
        """Return ground mode.

        :return: Current value.
        """
        return self._ground_mode

    @ground_mode.setter
    def ground_mode(self, value: ProtectionTimeMode) -> None:
        """Validate and set ground mode.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, ProtectionTimeMode):
            self._ground_mode = value
        else:
            raise ValueError("Invalid ground mode")

    @property
    def phase_curve(self) -> TimeCurrentCurve:
        """Return phase curve.

        :return: Current value.
        """
        return self._phase_curve

    @phase_curve.setter
    def phase_curve(self, value: TimeCurrentCurve) -> None:
        """Validate and set phase curve.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._phase_curve = value
        else:
            raise ValueError("Invalid phase curve")

    @property
    def ground_curve(self) -> TimeCurrentCurve:
        """Return ground curve.

        :return: Current value.
        """
        return self._ground_curve

    @ground_curve.setter
    def ground_curve(self, value: TimeCurrentCurve) -> None:
        """Validate and set ground curve.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._ground_curve = value
        else:
            raise ValueError("Invalid ground curve")

    @property
    def phase_time_multiplier(self) -> float:
        """Return phase time multiplier.

        :return: Current value.
        """
        return self._phase_time_multiplier

    @phase_time_multiplier.setter
    def phase_time_multiplier(self, value: float) -> None:
        """Validate and set phase time multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._phase_time_multiplier = float(value)
        else:
            raise ValueError("Invalid phase time multiplier")

    @property
    def ground_time_multiplier(self) -> float:
        """Return ground time multiplier.

        :return: Current value.
        """
        return self._ground_time_multiplier

    @ground_time_multiplier.setter
    def ground_time_multiplier(self, value: float) -> None:
        """Validate and set ground time multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._ground_time_multiplier = float(value)
        else:
            raise ValueError("Invalid ground time multiplier")

    @property
    def phase_instantaneous(self) -> float:
        """Return phase instantaneous.

        :return: Current value.
        """
        return self._phase_instantaneous

    @phase_instantaneous.setter
    def phase_instantaneous(self, value: float) -> None:
        """Validate and set phase instantaneous.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._phase_instantaneous = float(value)
        else:
            raise ValueError("Invalid phase instantaneous")

    @property
    def ground_instantaneous(self) -> float:
        """Return ground instantaneous.

        :return: Current value.
        """
        return self._ground_instantaneous

    @ground_instantaneous.setter
    def ground_instantaneous(self, value: float) -> None:
        """Validate and set ground instantaneous.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._ground_instantaneous = float(value)
        else:
            raise ValueError("Invalid ground instantaneous")
