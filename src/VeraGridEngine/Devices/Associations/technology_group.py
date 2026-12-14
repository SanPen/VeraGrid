# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union, Tuple
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice, DeviceType, GCProp


class TechnologyGroup(EditableDevice):
    """
    Technology group device used to classify technologies.
    """
    __slots__ = ('color',)

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='color',
            units='',
            tpe=str,
            definition='Color to paint',
            is_color=True,
        ),
    )

    def __init__(self,
                 name: str = '',
                 code: str = '',
                 idtag: Union[str, None] = None,
                 color: Union[str, None] = None) -> None:
        """
        Initialize a TechnologyGroup device.

        :param name: Name of the technology group
        :param code: Secondary identifier
        :param idtag: UUID code
        :param color: Hexadecimal color string (i.e. #AA00FF)
        """
        EditableDevice.__init__(self,
                                name=name,
                                code=code,
                                idtag=idtag,
                                device_type=DeviceType.TechnologyGroup)

        # Assign an explicit color or generate a random one for display.
        if color is not None:
            self.color: str = color
        else:
            self.color: str = self.rnd_color()
