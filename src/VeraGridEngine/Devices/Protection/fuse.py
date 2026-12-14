# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistent fuse settings for a monitored branch terminal."""

import math

from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Devices.Parents.pointer_device_parent import PointerDeviceParent
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.enumerations import DeviceType, SubObjectType, PrpCat


class FuseDevice(PointerDeviceParent):
    """Fuse settings with a phase characteristic and controlled switch."""

    __slots__ = ('_terminal_to', '_rated_current', '_delay', '_curve', '_clearing_curve', '_breaker', '_active')
    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name='terminal_to', tpe=bool, definition='Monitor the to terminal', cat=[PrpCat.REL]),
        GCProp(prop_name='rated_current', tpe=float, units='A', definition='Current multiplier for the fuse curve', cat=[PrpCat.REL]),
        GCProp(prop_name='delay', tpe=float, units='s', definition='Additional clearing delay', cat=[PrpCat.REL]),
        GCProp(prop_name='curve', tpe=SubObjectType.TimeCurrentCurve, definition='Minimum melting time-current curve', cat=[PrpCat.REL]),
        GCProp(prop_name='clearing_curve', tpe=SubObjectType.TimeCurrentCurve, definition='Total clearing time-current curve; empty uses melting curve', cat=[PrpCat.REL]),
        GCProp(prop_name='breaker', tpe=DeviceType.BranchDevice, definition='Controlled switch', cat=[PrpCat.REL]),
        GCProp(prop_name='active', tpe=bool, definition='Fuse enabled', cat=[PrpCat.REL]),
    )

    def __init__(self, device: BranchParent | None = None, name: str = 'Fuse', idtag: str | None = None,
                 code: str = '', comment: str = '', terminal_to: bool = False, rated_current: float = 100.0,
                 delay: float = 0.0, breaker: BranchParent | None = None, active: bool = True) -> None:
        """Create a fuse, whose per-phase curve is scaled by its rated current.

        :param device: Monitored branch.
        :param name: Fuse name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :param terminal_to: Monitor the branch to terminal.
        :param rated_current: Curve current multiplier in amperes.
        :param delay: Additional clearing time in seconds.
        :param breaker: Controlled switch, if represented.
        :param active: Fuse enabled state.
        :return: None.
        """
        if device is not None and not isinstance(device, BranchParent):
            raise ValueError('The monitored device must be a branch')
        else:
            pass
        PointerDeviceParent.__init__(self, idtag=idtag, device=device, name=name, code=code, comment=comment,
                                     device_type=DeviceType.FuseDevice,
                                     pointer_dev_tpes=[DeviceType.LineDevice, DeviceType.Transformer2WDevice,
                                                       DeviceType.WindingDevice, DeviceType.SwitchDevice,
                                                       DeviceType.SeriesReactanceDevice])
        self.terminal_to: bool = terminal_to
        self.rated_current: float = rated_current
        self.delay: float = delay
        self.curve: TimeCurrentCurve = TimeCurrentCurve()
        self.clearing_curve: TimeCurrentCurve = TimeCurrentCurve()
        self.breaker: BranchParent | None = breaker
        self.active: bool = active

    @property
    def device(self) -> BranchParent | None:
        """Return the monitored branch.

        :return: Branch or None.
        """
        return self._device

    @device.setter
    def device(self, value: BranchParent | None) -> None:
        """Update the monitored branch and serialized identity.

        :param value: Branch or None.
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
    def rated_current(self) -> float:
        """Return rated current.

        :return: Current value.
        """
        return self._rated_current

    @rated_current.setter
    def rated_current(self, value: float) -> None:
        """Validate and set rated current.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0.0:
            self._rated_current = float(value)
        else:
            raise ValueError("Invalid rated current")

    @property
    def delay(self) -> float:
        """Return delay.

        :return: Current value.
        """
        return self._delay

    @delay.setter
    def delay(self, value: float) -> None:
        """Validate and set delay.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._delay = float(value)
        else:
            raise ValueError("Invalid delay")

    @property
    def curve(self) -> TimeCurrentCurve:
        """Return curve.

        :return: Current value.
        """
        return self._curve

    @curve.setter
    def curve(self, value: TimeCurrentCurve) -> None:
        """Validate and set curve.

        :param value: New value.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._curve = value
        else:
            raise ValueError("Invalid curve")

    @property
    def clearing_curve(self) -> TimeCurrentCurve:
        """Return the optional total clearing characteristic.

        :return: Total clearing curve, or an empty curve when unspecified.
        """
        return self._clearing_curve

    @clearing_curve.setter
    def clearing_curve(self, value: TimeCurrentCurve) -> None:
        """Set the total clearing characteristic.

        :param value: Time-current curve.
        :return: None.
        """
        if isinstance(value, TimeCurrentCurve):
            self._clearing_curve = value
        else:
            raise ValueError('Invalid total clearing curve')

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
