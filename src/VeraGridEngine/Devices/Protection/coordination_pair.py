# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistent primary and backup relay relationship."""

import math

from VeraGridEngine.Devices.Parents.editable_device import EditableDevice, GCProp
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.enumerations import DeviceType, PrpCat


class ProtectionCoordinationPair(EditableDevice):
    """An explicitly configured primary and backup coordination relationship."""

    __slots__ = ('_primary', '_backup', '_minimum_margin', '_active')
    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name='primary', tpe=DeviceType.PhysicalDeviceType, definition='Primary protection device', cat=[PrpCat.REL]),
        GCProp(prop_name='backup', tpe=DeviceType.PhysicalDeviceType, definition='Backup protection device', cat=[PrpCat.REL]),
        GCProp(prop_name='minimum_margin', tpe=float, units='s', definition='Minimum grading margin', cat=[PrpCat.REL]),
        GCProp(prop_name='active', tpe=bool, definition='Include in coordination studies', cat=[PrpCat.REL]),
    )

    def __init__(self, primary: OvercurrentRelayDevice | FuseDevice | None = None,
                 backup: OvercurrentRelayDevice | FuseDevice | None = None,
                 minimum_margin: float = 0.3, active: bool = True, name: str = 'Coordination pair',
                 idtag: str | None = None, code: str = '', comment: str = '') -> None:
        """Create a relationship, allowing incomplete references during project loading.

        :param primary: Primary relay.
        :param backup: Backup relay.
        :param minimum_margin: Required margin in seconds.
        :param active: Whether the pair is included in studies.
        :param name: Pair name.
        :param idtag: Unique identifier.
        :param code: Secondary identifier.
        :param comment: User comment.
        :return: None.
        """
        EditableDevice.__init__(self, name=name, idtag=idtag, code=code,
                                device_type=DeviceType.ProtectionCoordinationPairDevice, comment=comment)
        self.primary = primary
        self.backup = backup
        self.minimum_margin = minimum_margin
        self.active = active

    @property
    def primary(self) -> OvercurrentRelayDevice | FuseDevice | None:
        """Return the primary relay.

        :return: Primary relay or None.
        """
        return self._primary

    @primary.setter
    def primary(self, value: OvercurrentRelayDevice | FuseDevice | None) -> None:
        """Validate and set the primary relay.

        :param value: Relay or None.
        :return: None.
        """
        if value is None or isinstance(value, (OvercurrentRelayDevice, FuseDevice)):
            self._primary = value
        else:
            raise ValueError('Primary must be an overcurrent relay or fuse')

    @property
    def backup(self) -> OvercurrentRelayDevice | FuseDevice | None:
        """Return the backup relay.

        :return: Backup relay or None.
        """
        return self._backup

    @backup.setter
    def backup(self, value: OvercurrentRelayDevice | FuseDevice | None) -> None:
        """Validate and set the backup relay.

        :param value: Relay or None.
        :return: None.
        """
        if value is None or isinstance(value, (OvercurrentRelayDevice, FuseDevice)):
            self._backup = value
        else:
            raise ValueError('Backup must be an overcurrent relay or fuse')

    @property
    def minimum_margin(self) -> float:
        """Return the minimum grading margin in seconds.

        :return: Minimum margin.
        """
        return self._minimum_margin

    @minimum_margin.setter
    def minimum_margin(self, value: float) -> None:
        """Validate and set the minimum grading margin.

        :param value: Nonnegative finite time in seconds.
        :return: None.
        """
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0.0:
            self._minimum_margin = float(value)
        else:
            raise ValueError('Minimum margin must be finite and nonnegative')

    @property
    def active(self) -> bool:
        """Return whether the pair is active.

        :return: Active state.
        """
        return self._active

    @active.setter
    def active(self, value: bool) -> None:
        """Validate and set the active state.

        :param value: Active state.
        :return: None.
        """
        if isinstance(value, bool):
            self._active = value
        else:
            raise ValueError('Active state must be a boolean')
