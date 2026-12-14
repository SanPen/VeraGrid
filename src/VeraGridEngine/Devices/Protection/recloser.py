# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistent recloser settings."""

import math

from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import DeviceType, SubObjectType, PrpCat, RecloseVoltageMode


class RecloserDevice(OvercurrentRelayDevice):
    """Overcurrent recloser with fast and delayed characteristics."""

    __slots__ = ('_fast_shots', '_reclose_count', '_reset_time', '_interval_1', '_interval_2', '_interval_3', '_interval_4', '_phase_delayed_curve', '_ground_delayed_curve', '_phase_delayed_multiplier', '_ground_delayed_multiplier', '_voltage_reclose_enabled', '_voltage_reclose_bus', '_voltage_reclose_threshold', '_voltage_reclose_mode')
    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name='fast_shots', tpe=int, definition='Number of fast shots', cat=[PrpCat.REL]),
        GCProp(prop_name='reclose_count', tpe=int, definition='Number of reclose attempts (maximum four)', cat=[PrpCat.REL]),
        GCProp(prop_name='reset_time', tpe=float, units='s', definition='Closed time below pickup before shot counter resets', cat=[PrpCat.REL]),
        GCProp(prop_name='interval_1', tpe=float, units='s', definition='First reclose interval', cat=[PrpCat.REL]),
        GCProp(prop_name='interval_2', tpe=float, units='s', definition='Second reclose interval', cat=[PrpCat.REL]),
        GCProp(prop_name='interval_3', tpe=float, units='s', definition='Third reclose interval', cat=[PrpCat.REL]),
        GCProp(prop_name='interval_4', tpe=float, units='s', definition='Fourth reclose interval', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_delayed_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Delayed phase curve', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_delayed_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Delayed ground curve', cat=[PrpCat.REL]),
        GCProp(prop_name='phase_delayed_multiplier', tpe=float, definition='Delayed phase time multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='ground_delayed_multiplier', tpe=float, definition='Delayed ground time multiplier', cat=[PrpCat.REL]),
        GCProp(prop_name='voltage_reclose_enabled', tpe=bool, definition='Require voltage restoration before reclosing', cat=[PrpCat.REL]),
        GCProp(prop_name='voltage_reclose_bus', tpe=DeviceType.BusDevice, definition='Voltage supervision bus; empty uses monitored terminal', cat=[PrpCat.REL]),
        GCProp(prop_name='voltage_reclose_threshold', units='p.u.', tpe=float, definition='Minimum restored phase voltage for reclosing', cat=[PrpCat.REL]),
        GCProp(prop_name='voltage_reclose_mode', tpe=RecloseVoltageMode, definition='Require voltage on any or all phases', cat=[PrpCat.REL]),
    )

    def __init__(self, device: BranchParent | None = None, name: str = 'Recloser', idtag: str | None = None,
                 code: str = '', comment: str = '') -> None:
        """Create a recloser with three default reclose intervals.

        :param device: Monitored branch.
        :param name: Device name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :return: None.
        """
        OvercurrentRelayDevice.__init__(self, device=device, name=name, idtag=idtag, code=code, comment=comment)
        self.device_type = DeviceType.RecloserDevice
        self.fast_shots: int = 1
        self.reclose_count: int = 3
        self.reset_time: float = 15.0
        self.interval_1: float = 0.5
        self.interval_2: float = 2.0
        self.interval_3: float = 2.0
        self.interval_4: float = 2.0
        self.phase_delayed_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.ground_delayed_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.phase_delayed_multiplier: float = 1.0
        self.ground_delayed_multiplier: float = 1.0
        self.voltage_reclose_enabled: bool = False
        self.voltage_reclose_bus: Bus | None = None
        self.voltage_reclose_threshold: float = 0.9
        self.voltage_reclose_mode: RecloseVoltageMode = RecloseVoltageMode.AnyPhase

    @property
    def voltage_reclose_enabled(self) -> bool:
        """Return whether reclosing requires restored voltage.

        :return: Voltage supervision state.
        """
        return self._voltage_reclose_enabled

    @voltage_reclose_enabled.setter
    def voltage_reclose_enabled(self, value: bool) -> None:
        """Set whether reclosing requires restored voltage.

        :param value: Voltage supervision state.
        :return: None.
        """
        if isinstance(value, bool):
            self._voltage_reclose_enabled = value
        else:
            raise ValueError('Voltage reclose enabled must be a boolean')

    @property
    def voltage_reclose_bus(self) -> Bus | None:
        """Return the voltage supervision bus.

        :return: Explicit bus, or None for the monitored terminal.
        """
        return self._voltage_reclose_bus

    @voltage_reclose_bus.setter
    def voltage_reclose_bus(self, value: Bus | None) -> None:
        """Set the voltage supervision bus.

        :param value: Explicit bus, or None for the monitored terminal.
        :return: None.
        """
        if value is None or isinstance(value, Bus):
            self._voltage_reclose_bus = value
        else:
            raise ValueError('Voltage reclose bus must be a bus or None')

    @property
    def voltage_reclose_threshold(self) -> float:
        """Return the minimum phase voltage for reclosing.

        :return: Voltage in per unit.
        """
        return self._voltage_reclose_threshold

    @voltage_reclose_threshold.setter
    def voltage_reclose_threshold(self, value: float) -> None:
        """Set the minimum phase voltage for reclosing.

        :param value: Positive finite per-unit voltage.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._voltage_reclose_threshold = float(value)
        else:
            raise ValueError('Voltage reclose threshold must be positive and finite')

    @property
    def voltage_reclose_mode(self) -> RecloseVoltageMode:
        """Return the phase-voltage criterion for reclosing.

        :return: Phase criterion.
        """
        return self._voltage_reclose_mode

    @voltage_reclose_mode.setter
    def voltage_reclose_mode(self, value: RecloseVoltageMode) -> None:
        """Set the phase-voltage criterion for reclosing.

        :param value: Phase criterion.
        :return: None.
        """
        if isinstance(value, RecloseVoltageMode):
            self._voltage_reclose_mode = value
        else:
            raise ValueError('Invalid voltage reclose mode')

    @property
    def reset_time(self) -> float:
        """Return the reset delay in seconds.

        :return: Time below pickup while closed before returning to the first shot.
        """
        return self._reset_time

    @reset_time.setter
    def reset_time(self, value: float) -> None:
        """Validate the time required to reset the shot counter.

        :param value: Nonnegative finite seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._reset_time = float(value)
        else:
            raise ValueError('Reset time must be finite and nonnegative')

    @property
    def fast_shots(self) -> int:
        """Return fast shots.

        :return: Current value.
        """
        return self._fast_shots

    @fast_shots.setter
    def fast_shots(self, value: int) -> None:
        """Validate and set fast shots.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 5:
            self._fast_shots = value
        else:
            raise ValueError("Invalid fast shots")

    @property
    def reclose_count(self) -> int:
        """Return reclose count.

        :return: Current value.
        """
        return self._reclose_count

    @reclose_count.setter
    def reclose_count(self, value: int) -> None:
        """Validate and set reclose count.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 4:
            self._reclose_count = value
        else:
            raise ValueError("Invalid reclose count")

    @property
    def interval_1(self) -> float:
        """Return interval 1.

        :return: Current value.
        """
        return self._interval_1

    @interval_1.setter
    def interval_1(self, value: float) -> None:
        """Validate and set interval 1.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._interval_1 = float(value)
        else:
            raise ValueError("Invalid interval 1")

    @property
    def interval_2(self) -> float:
        """Return interval 2.

        :return: Current value.
        """
        return self._interval_2

    @interval_2.setter
    def interval_2(self, value: float) -> None:
        """Validate and set interval 2.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._interval_2 = float(value)
        else:
            raise ValueError("Invalid interval 2")

    @property
    def interval_3(self) -> float:
        """Return interval 3.

        :return: Current value.
        """
        return self._interval_3

    @interval_3.setter
    def interval_3(self, value: float) -> None:
        """Validate and set interval 3.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._interval_3 = float(value)
        else:
            raise ValueError("Invalid interval 3")

    @property
    def interval_4(self) -> float:
        """Return interval 4.

        :return: Current value.
        """
        return self._interval_4

    @interval_4.setter
    def interval_4(self, value: float) -> None:
        """Validate and set interval 4.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._interval_4 = float(value)
        else:
            raise ValueError("Invalid interval 4")

    @property
    def phase_delayed_curve(self) -> TimeCurrentCurve:
        """Return phase delayed curve.

        :return: Current value.
        """
        return self._phase_delayed_curve

    @phase_delayed_curve.setter
    def phase_delayed_curve(self, value: TimeCurrentCurve) -> None:
        """Validate and set phase delayed curve.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._phase_delayed_curve = value
        else:
            raise ValueError("Invalid phase delayed curve")

    @property
    def ground_delayed_curve(self) -> TimeCurrentCurve:
        """Return ground delayed curve.

        :return: Current value.
        """
        return self._ground_delayed_curve

    @ground_delayed_curve.setter
    def ground_delayed_curve(self, value: TimeCurrentCurve) -> None:
        """Validate and set ground delayed curve.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._ground_delayed_curve = value
        else:
            raise ValueError("Invalid ground delayed curve")

    @property
    def phase_delayed_multiplier(self) -> float:
        """Return phase delayed multiplier.

        :return: Current value.
        """
        return self._phase_delayed_multiplier

    @phase_delayed_multiplier.setter
    def phase_delayed_multiplier(self, value: float) -> None:
        """Validate and set phase delayed multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._phase_delayed_multiplier = float(value)
        else:
            raise ValueError("Invalid phase delayed multiplier")

    @property
    def ground_delayed_multiplier(self) -> float:
        """Return ground delayed multiplier.

        :return: Current value.
        """
        return self._ground_delayed_multiplier

    @ground_delayed_multiplier.setter
    def ground_delayed_multiplier(self, value: float) -> None:
        """Validate and set ground delayed multiplier.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._ground_delayed_multiplier = float(value)
        else:
            raise ValueError("Invalid ground delayed multiplier")
