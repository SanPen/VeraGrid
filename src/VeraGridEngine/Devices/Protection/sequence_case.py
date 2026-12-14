# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistent cases and device groups for protection operation sequences."""

import math
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice, GCProp
from VeraGridEngine.Devices.Events.short_cirtcuit_event import ShortCircuitEvent
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.enumerations import DeviceType, PrpCat


class ProtectionDeviceGroup(EditableDevice):
    """Reusable set of protection devices selected through membership records."""

    __slots__ = ()

    def __init__(self, name: str = 'Protection device group', idtag: str | None = None,
                 code: str = '', comment: str = '') -> None:
        """Create a group.

        :param name: Group name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :return: None.
        """
        EditableDevice.__init__(self, name=name, idtag=idtag, code=code, comment=comment,
                                device_type=DeviceType.ProtectionDeviceGroupDevice)


class ProtectionGroupMember(EditableDevice):
    """Associate one protection device with a reusable group."""

    __slots__ = ('_group', '_device', '_active')
    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name='group', tpe=DeviceType.ProtectionDeviceGroupDevice, definition='Protection device group', cat=[PrpCat.REL]),
        GCProp(prop_name='device', tpe=DeviceType.PhysicalDeviceType, definition='Protection device', cat=[PrpCat.REL]),
        GCProp(prop_name='active', tpe=bool, definition='Include this device in the group', cat=[PrpCat.REL]),
    )

    def __init__(self, group: ProtectionDeviceGroup | None = None,
                 device: OvercurrentRelayDevice | FuseDevice | None = None, active: bool = True,
                 name: str = 'Protection group member', idtag: str | None = None,
                 code: str = '', comment: str = '') -> None:
        """Create a membership record.

        :param group: Parent group.
        :param device: Relay, recloser or fuse.
        :param active: Whether this membership is enabled.
        :param name: Record name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :return: None.
        """
        EditableDevice.__init__(self, name=name, idtag=idtag, code=code, comment=comment,
                                device_type=DeviceType.ProtectionGroupMemberDevice)
        self.group = group
        self.device = device
        self.active = active

    @property
    def group(self) -> ProtectionDeviceGroup | None:
        """Return the protection group.

        :return: Group or None.
        """
        return self._group

    @group.setter
    def group(self, value: ProtectionDeviceGroup | None) -> None:
        """Set the protection group.

        :param value: Group or None.
        :return: None.
        """
        if value is None or isinstance(value, ProtectionDeviceGroup):
            self._group = value
        else:
            raise ValueError('Group must be a protection device group')

    @property
    def device(self) -> OvercurrentRelayDevice | FuseDevice | None:
        """Return the protection device.

        :return: Device or None.
        """
        return self._device

    @device.setter
    def device(self, value: OvercurrentRelayDevice | FuseDevice | None) -> None:
        """Set the protection device.

        :param value: Device or None.
        :return: None.
        """
        if value is None or isinstance(value, (OvercurrentRelayDevice, FuseDevice)):
            self._device = value
        else:
            raise ValueError('Group member must be a relay, recloser or fuse')

    @property
    def active(self) -> bool:
        """Return whether the membership is enabled.

        :return: Active state.
        """
        return self._active

    @active.setter
    def active(self, value: bool) -> None:
        """Set whether the membership is enabled.

        :param value: Active state.
        :return: None.
        """
        if isinstance(value, bool):
            self._active = value
        else:
            raise ValueError('Active state must be a boolean')


class ProtectionSequenceCase(EditableDevice):
    """A declared fault and operating assumptions for one sequence run."""

    __slots__ = ('_fault', '_group', '_temporary_fault', '_clearing_time', '_active')
    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name='fault', tpe=DeviceType.ShortCircuitEvent, definition='Short-circuit event', cat=[PrpCat.REL]),
        GCProp(prop_name='group', tpe=DeviceType.ProtectionDeviceGroupDevice, definition='Device group; empty uses all active protections', cat=[PrpCat.REL]),
        GCProp(prop_name='temporary_fault', tpe=bool, definition='Fault clears at the configured time', cat=[PrpCat.REL]),
        GCProp(prop_name='clearing_time', tpe=float, units='s', definition='Time at which a temporary fault disappears', cat=[PrpCat.REL]),
        GCProp(prop_name='active', tpe=bool, definition='Include this case in sequence studies', cat=[PrpCat.REL]),
    )

    def __init__(self, fault: ShortCircuitEvent | None = None, group: ProtectionDeviceGroup | None = None,
                 temporary_fault: bool = False, clearing_time: float = 1.0, active: bool = True,
                 name: str = 'Protection sequence case', idtag: str | None = None,
                 code: str = '', comment: str = '') -> None:
        """Create a persistent sequence case.

        :param fault: Short-circuit event.
        :param group: Device group, or None for all active protections.
        :param temporary_fault: Whether the fault disappears independently.
        :param clearing_time: Temporary-fault duration in seconds.
        :param active: Whether to run the case.
        :param name: Case name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :return: None.
        """
        EditableDevice.__init__(self, name=name, idtag=idtag, code=code, comment=comment,
                                device_type=DeviceType.ProtectionSequenceCaseDevice)
        self.fault = fault
        self.group = group
        self.temporary_fault = temporary_fault
        self.clearing_time = clearing_time
        self.active = active

    @property
    def fault(self) -> ShortCircuitEvent | None:
        """Return the fault event.

        :return: Fault or None.
        """
        return self._fault

    @fault.setter
    def fault(self, value: ShortCircuitEvent | None) -> None:
        """Set the fault event.

        :param value: Fault or None.
        :return: None.
        """
        if value is None or isinstance(value, ShortCircuitEvent):
            self._fault = value
        else:
            raise ValueError('Fault must be a short-circuit event')

    @property
    def group(self) -> ProtectionDeviceGroup | None:
        """Return the selected protection group.

        :return: Group or None for all active protections.
        """
        return self._group

    @group.setter
    def group(self, value: ProtectionDeviceGroup | None) -> None:
        """Set the selected protection group.

        :param value: Group or None.
        :return: None.
        """
        if value is None or isinstance(value, ProtectionDeviceGroup):
            self._group = value
        else:
            raise ValueError('Group must be a protection device group')

    @property
    def temporary_fault(self) -> bool:
        """Return whether the fault disappears independently.

        :return: Temporary fault state.
        """
        return self._temporary_fault

    @temporary_fault.setter
    def temporary_fault(self, value: bool) -> None:
        """Set whether the fault disappears independently.

        :param value: Temporary fault state.
        :return: None.
        """
        if isinstance(value, bool):
            self._temporary_fault = value
        else:
            raise ValueError('Temporary fault state must be a boolean')

    @property
    def clearing_time(self) -> float:
        """Return the temporary-fault duration in seconds.

        :return: Clearing time.
        """
        return self._clearing_time

    @clearing_time.setter
    def clearing_time(self, value: float) -> None:
        """Set a finite nonnegative clearing time.

        :param value: Clearing time in seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._clearing_time = float(value)
        else:
            raise ValueError('Clearing time must be finite and nonnegative')

    @property
    def active(self) -> bool:
        """Return whether the case is enabled.

        :return: Active state.
        """
        return self._active

    @active.setter
    def active(self, value: bool) -> None:
        """Set whether the case is enabled.

        :param value: Active state.
        :return: None.
        """
        if isinstance(value, bool):
            self._active = value
        else:
            raise ValueError('Active state must be a boolean')
