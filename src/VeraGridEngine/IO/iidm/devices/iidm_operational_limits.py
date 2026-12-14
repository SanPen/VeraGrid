# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_enums import LimitType


class IidmTemporaryLimit:
    """
    IIDM temporary operational limit entry.
    """

    __slots__ = (
        "name",
        "acceptableDuration",
        "value",
        "fictitious",
    )

    def __init__(
        self,
        name: str = "",
        acceptable_duration: int | None = None,
        value: float | None = None,
        fictitious: bool = False,
    ) -> None:
        """
        Initialize a temporary limit.

        :param name: Limit name.
        :param acceptable_duration: Acceptable duration in seconds.
        :param value: Limit value.
        :param fictitious: Fictitious flag.
        """
        self.name: str = name
        self.acceptableDuration: int | None = acceptable_duration
        self.value: float | None = value
        self.fictitious: bool = fictitious


class IidmLoadingLimit:
    """
    IIDM loading limits (current, activePower, or apparentPower).
    """

    __slots__ = (
        "limitType",
        "permanentLimit",
        "temporaryLimits",
    )

    def __init__(
        self,
        limit_type: LimitType = LimitType.CURRENT,
        permanent_limit: float | None = None,
        temporary_limits: List[IidmTemporaryLimit] | None = None,
    ) -> None:
        """
        Initialize a loading limit.

        :param limit_type: LimitType enum.
        :param permanent_limit: Permanent limit value.
        :param temporary_limits: List of temporary limits.
        """
        self.limitType: LimitType = limit_type
        self.permanentLimit: float | None = permanent_limit
        self.temporaryLimits: List[IidmTemporaryLimit] = list() if temporary_limits is None else temporary_limits


class IidmOperationalLimitsGroup:
    """
    IIDM operational limits group containing current, active power, and apparent power limits.
    """

    __slots__ = (
        "id",
        "currentLimits",
        "activePowerLimits",
        "apparentPowerLimits",
    )

    def __init__(
        self,
        id_: str = "DEFAULT",
        current_limits: IidmLoadingLimit | None = None,
        active_power_limits: IidmLoadingLimit | None = None,
        apparent_power_limits: IidmLoadingLimit | None = None,
    ) -> None:
        """
        Initialize an operational limits group.

        :param id_: Group ID.
        :param current_limits: Optional current limits (in A).
        :param active_power_limits: Optional active power limits (in MW).
        :param apparent_power_limits: Optional apparent power limits (in MVA).
        """
        self.id: str = id_
        self.currentLimits: IidmLoadingLimit | None = current_limits
        self.activePowerLimits: IidmLoadingLimit | None = active_power_limits
        self.apparentPowerLimits: IidmLoadingLimit | None = apparent_power_limits
