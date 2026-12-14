# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union, Tuple, TYPE_CHECKING
import numpy as np
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.Devices.Parents.editable_device import DeviceType, GCProp, get_at, PrpCat
from VeraGridEngine.Devices.Parents.pointer_device_parent import PointerDeviceParent
from VeraGridEngine.Devices.Associations.ancillary_service import AncillaryService

if TYPE_CHECKING:
    from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent


class AncillaryServiceOffer(PointerDeviceParent):
    """
    Time-varying ancillary service reserve offer linking a Generator or Battery
    to an AncillaryService product with an offer price profile.
    """

    __slots__ = (
        '_ancillary_service',
        '_offer_price',
        '_offer_price_prof',
        'color',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='ancillary_service',
            units='',
            tpe=DeviceType.AncillaryServiceDevice,
            definition='Ancillary service product for this offer',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='offer_price',
            units='Currency/MWh',
            tpe=float,
            definition='Reserve offer price in Currency/MWh',
            profile_name='offer_price_prof',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='color',
            units='',
            tpe=str,
            definition='Color to paint',
            is_color=True,
        ),
    )

    def __init__(self,
                 device: Union[InjectionParent, None] = None,
                 ancillary_service: Union[AncillaryService, None] = None,
                 offer_price: float = 0.0,
                 idtag: Union[str, None] = None,
                 name: str = 'Ancillary service offer',
                 code: str = '',
                 color: Union[str, None] = None,
                 comment: str = '') -> None:
        """
        Initialize an AncillaryServiceOffer device.

        :param device: Participating Generator or Battery device
        :param ancillary_service: Target AncillaryService product
        :param offer_price: Static reserve offer price (Currency/MWh)
        :param idtag: UUID code
        :param name: Name of the offer
        :param code: Secondary identifier
        :param color: Hexadecimal color string
        :param comment: Optional comment
        """
        PointerDeviceParent.__init__(
            self,
            idtag=idtag,
            device=device,
            name=name,
            code=code,
            comment=comment,
            device_type=DeviceType.AncillaryServiceOfferDevice,
            pointer_dev_tpes=[DeviceType.GeneratorDevice, DeviceType.BatteryDevice],
        )

        self._ancillary_service: Union[AncillaryService, None] = ancillary_service
        self._offer_price: float = float(offer_price)
        self._offer_price_prof: ProfileFloat = ProfileFloat(
            default_value=self._offer_price,
            arr=None,
        )
        self.color: str = color if color is not None else self.rnd_color()

    @property
    def ancillary_service(self) -> Union[AncillaryService, None]:
        """
        Get the target AncillaryService product.

        :return: AncillaryService or None
        """
        return self._ancillary_service

    @ancillary_service.setter
    def ancillary_service(self, val: Union[AncillaryService, None]) -> None:
        """
        Set the target AncillaryService product.

        :param val: AncillaryService or None
        :return: None
        """
        if val is None or isinstance(val, AncillaryService):
            self._ancillary_service = val
        else:
            raise TypeError(f"{type(val)} not supported for ancillary_service")

    @property
    def offer_price(self) -> float:
        """
        Get static reserve offer price in Currency/MWh.

        :return: float
        """
        return self._offer_price

    @offer_price.setter
    def offer_price(self, val: float) -> None:
        """
        Set static reserve offer price in Currency/MWh.

        :param val: Value to assign
        :return: None
        """
        self._offer_price = float(val)

    @property
    def offer_price_prof(self) -> ProfileFloat:
        """
        Get reserve offer price time profile.

        :return: ProfileFloat
        """
        return self._offer_price_prof

    @offer_price_prof.setter
    def offer_price_prof(self, val: Union[ProfileFloat, np.ndarray]) -> None:
        """
        Set reserve offer price time profile.

        :param val: ProfileFloat or ndarray
        :return: None
        """
        if isinstance(val, ProfileFloat):
            self._offer_price_prof = val
        elif isinstance(val, np.ndarray):
            self._offer_price_prof.set(arr=val)
        else:
            raise TypeError(f"{type(val)} not supported for offer_price_prof")

    def get_offer_price_at(self, t: Union[int, None], scn_idx: int) -> float:
        """
        Get reserve offer price at time step ``t`` and scenario ``scn_idx``.

        :param t: Time step index or None for snapshot
        :param scn_idx: Stochastic scenario index
        :return: float
        """
        return float(get_at(self.offer_price, self.offer_price_prof, t, scn_idx))
