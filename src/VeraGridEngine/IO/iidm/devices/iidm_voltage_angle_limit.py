# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmVoltageAngleLimit:
    """
    IIDM voltage angle difference limit between two terminals.
    """

    __slots__ = (
        "id",
        "from_terminal",
        "to_terminal",
        "highLimit",
        "lowLimit",
    )

    def __init__(
        self,
        id_: str = "",
        from_terminal: IidmTerminalRef | None = None,
        to_terminal: IidmTerminalRef | None = None,
        high_limit: float | None = None,
        low_limit: float | None = None,
    ) -> None:
        """
        Initialize a voltage angle limit.

        :param id_: Limit ID.
        :param from_terminal: Source terminal reference.
        :param to_terminal: Target terminal reference.
        :param high_limit: Upper angle difference limit in degrees.
        :param low_limit: Lower angle difference limit in degrees.
        """
        self.id: str = id_
        self.from_terminal: IidmTerminalRef = IidmTerminalRef() if from_terminal is None else from_terminal
        self.to_terminal: IidmTerminalRef = IidmTerminalRef() if to_terminal is None else to_terminal
        self.highLimit: float | None = high_limit
        self.lowLimit: float | None = low_limit
