# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_enums import PhaseRegulationMode
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmPhaseTapChangerStep:
    """
    Step of an IIDM phase tap changer.
    """

    __slots__ = (
        "rho",
        "alpha",
        "r",
        "x",
        "g",
        "b",
    )

    def __init__(
        self,
        rho: float = 1.0,
        alpha: float = 0.0,
        r: float = 0.0,
        x: float = 0.0,
        g: float = 0.0,
        b: float = 0.0,
    ) -> None:
        """
        Initialize a phase tap changer step.

        :param rho: Voltage ratio multiplier.
        :param alpha: Phase shift angle in degrees.
        :param r: Step resistance correction in %.
        :param x: Step reactance correction in %.
        :param g: Step conductance correction in %.
        :param b: Step susceptance correction in %.
        """
        self.rho: float = rho
        self.alpha: float = alpha
        self.r: float = r
        self.x: float = x
        self.g: float = g
        self.b: float = b


class IidmPhaseTapChanger:
    """
    IIDM phase tap changer.
    """

    __slots__ = (
        "lowTapPosition",
        "tapPosition",
        "loadTapChangingCapabilities",
        "regulating",
        "regulationMode",
        "regulationValue",
        "targetDeadband",
        "terminalRef",
        "steps",
    )

    def __init__(
        self,
        low_tap_position: int = 0,
        tap_position: int = 0,
        load_tap_changing_capabilities: bool = False,
        regulating: bool = False,
        regulation_mode: PhaseRegulationMode = PhaseRegulationMode.CURRENT_LIMITER,
        regulation_value: float | None = None,
        target_deadband: float = 0.0,
        terminal_ref: IidmTerminalRef | None = None,
        steps: List[IidmPhaseTapChangerStep] | None = None,
    ) -> None:
        """
        Initialize a phase tap changer.

        :param low_tap_position: Lowest tap index.
        :param tap_position: Current tap index.
        :param load_tap_changing_capabilities: OLTC capability flag.
        :param regulating: Regulating active flag.
        :param regulation_mode: PhaseRegulationMode enum.
        :param regulation_value: Regulation target value.
        :param target_deadband: Deadband.
        :param terminal_ref: Regulated terminal reference.
        :param steps: Ordered list of tap steps.
        """
        self.lowTapPosition: int = low_tap_position
        self.tapPosition: int = tap_position
        self.loadTapChangingCapabilities: bool = load_tap_changing_capabilities
        self.regulating: bool = regulating
        self.regulationMode: PhaseRegulationMode = regulation_mode
        self.regulationValue: float | None = regulation_value
        self.targetDeadband: float = target_deadband
        self.terminalRef: IidmTerminalRef | None = terminal_ref
        self.steps: List[IidmPhaseTapChangerStep] = list() if steps is None else steps
