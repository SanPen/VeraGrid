# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import copy
from typing import Tuple

from VeraGridEngine.Devices.Parents.pointer_device_parent import PointerDeviceParent
from VeraGridEngine.Utils.Symbolic.block import Block, normalize_event_parameter_initialization
from VeraGridEngine.enumerations import DeviceType, SubObjectType
from VeraGridEngine.Devices.Parents.editable_device import GCProp


class RmsModelTemplate(PointerDeviceParent):
    """
    Store a reusable RMS model and the type of network device it can model.

    ``tpe`` is the compatible network device type. The dynamic editor uses it to
    offer the template only for matching devices; ``DeviceType.NoDevice`` marks a
    generic template.
    """

    __slots__ = (
        '_block',
        '_device_type',
        '_is_user_defined',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='block',
            units="",
            tpe=SubObjectType.DaeBlockType,
            definition='DAE block',
            editable=False,
            display=False,
        ),
        GCProp(
            prop_name='is_user_defined',
            units="",
            tpe=bool,
            definition='Whether the template was imported by the user',
            editable=False,
            display=False,
        ),
    )

    def __init__(self, idtag="", name: str = ""):
        super().__init__(name=name,
                         idtag=idtag,
                         code="",
                         device=None,
                         comment="",
                         device_type=DeviceType.RmsModelTemplateDevice,
                         pointer_dev_tpes=[
                             DeviceType.PhysicalDeviceType  # Signifies all physical devices
                         ])

        self.tpe: DeviceType = DeviceType.NoDevice
        self._block: Block = Block()
        # Provenance controls the library group without changing the symbolic block.
        self._is_user_defined: bool = False

    def __deepcopy__(self, memo):
        """

        :param memo:
        :return:
        """
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result

        result._idtag = self._idtag
        result._name = self._name
        result._code = self._code
        result._rdfid = self._rdfid
        result.device_type = self.device_type
        result.comment = self.comment
        result.action = self.action
        result.selected_to_merge = self.selected_to_merge
        result.diff_changes = copy.deepcopy(self.diff_changes, memo)

        if self.auto_update_enabled:
            result.enable_auto_updates()
        else:
            result.disable_auto_updates()

        result._device_idtag = self._device_idtag
        result._tpe = self._tpe
        result._device_name = self._device_name
        result._device = self._device
        result._pointer_dev_tpes = self._pointer_dev_tpes.copy()

        result._block = copy.deepcopy(self._block, memo)
        result._is_user_defined = self._is_user_defined

        return result

    @property
    def block(self) -> Block:
        """Return the normalized symbolic block owned by this RMS template.

        :return: RMS symbolic block using one initialization source per event parameter.
        """
        normalize_event_parameter_initialization(block=self._block)
        return self._block

    @block.setter
    def block(self, obj: Block) -> None:
        """Replace the RMS block and normalize legacy event initialization.

        :param obj: Complete symbolic block assigned to the template.
        :return: None.
        """
        self._block = obj
        normalize_event_parameter_initialization(block=self._block)

    @property
    def is_user_defined(self) -> bool:
        """Return whether this RMS template was imported by the user.

        :return: ``True`` for an imported user template; otherwise ``False``.
        """
        return self._is_user_defined

    @is_user_defined.setter
    def is_user_defined(self, value: bool) -> None:
        """Set whether this RMS template was imported by the user.

        :param value: User-template provenance flag.
        :return: None.
        """
        self._is_user_defined = value
