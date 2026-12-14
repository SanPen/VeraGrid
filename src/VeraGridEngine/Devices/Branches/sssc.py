# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Tuple
import numpy as np

from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import DeviceType, GCProp
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.enumerations import BuildStatus, PrpCat, TapModuleControl, TapPhaseControl


class SSSC(BranchParent):
    """Static Synchronous Series Compensator (SSSC) branch device."""

    __slots__ = (
        "_R",
        "_X",
        "_Pfset",
        "_Pfset_prof",
        "_Vcr_max",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(prop_name="R", units="p.u.", tpe=float, definition="Series resistance.", cat=[PrpCat.PF]),
        GCProp(prop_name="X", units="p.u.", tpe=float, definition="Series reactance.", cat=[PrpCat.PF]),
        GCProp(
            prop_name="Pfset",
            units="MW",
            tpe=float,
            definition="Target active power flow from bus_from to bus_to.",
            profile_name="Pfset_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Vcr_max",
            units="p.u.",
            tpe=float,
            definition="Maximum series injected voltage magnitude.",
            cat=[PrpCat.PF],
        ),
    )

    def __init__(
        self,
        bus_from: Bus | None = None,
        bus_to: Bus | None = None,
        name: str = "SSSC",
        code: str = "",
        idtag: str | None = None,
        active: bool = True,
        r: float = 0.0,
        x: float = 0.05,
        Pfset: float = 0.0,
        Vcr_max: float = 9999.0,
        design_rate: float = 9999.0,
        rate: float = 9999.0,
        mttf: float = 0.0,
        mttr: float = 0.0,
        cost: float = 100.0,
        contingency_factor: float = 1.0,
        protection_rating_factor: float = 1.4,
        contingency_enabled: bool = True,
        monitor_loading: bool = True,
        capex: float = 0.0,
        opex: float = 0.0,
        build_status: BuildStatus = BuildStatus.Commissioned,
    ) -> None:
        """
        Initialize an SSSC branch device.

        :param bus_from: Sending bus.
        :param bus_to: Receiving bus.
        :param name: Device name.
        :param code: Secondary ID.
        :param idtag: Unique ID.
        :param active: Active flag.
        :param r: Series resistance (p.u.).
        :param x: Series reactance (p.u.).
        :param Pfset: Target active power flow (MW).
        :param Vcr_max: Maximum series injected voltage (p.u.).
        :param design_rate: Design MVA rating.
        :param rate: Operational MVA rating.
        :param mttf: Mean time to failure.
        :param mttr: Mean time to repair.
        :param cost: Overload cost.
        :param contingency_factor: Contingency rating multiplier.
        :param protection_rating_factor: Protection rating multiplier.
        :param contingency_enabled: Contingency flag.
        :param monitor_loading: Loading monitor flag.
        :param capex: Capital expenditure.
        :param opex: Operational expenditure.
        :param build_status: Build status.
        """
        BranchParent.__init__(
            self,
            name=name,
            idtag=idtag,
            code=code,
            bus_from=bus_from,
            bus_to=bus_to,
            active=active,
            reducible=False,
            design_rate=design_rate,
            rate=rate,
            contingency_factor=contingency_factor,
            protection_rating_factor=protection_rating_factor,
            contingency_enabled=contingency_enabled,
            monitor_loading=monitor_loading,
            mttf=mttf,
            mttr=mttr,
            build_status=build_status,
            capex=capex,
            opex=opex,
            cost=cost,
            temp_base=25.0,
            temp_oper=25.0,
            alpha=0.0033,
            device_type=DeviceType.SsscDevice,
        )
        self._R: float = float(r)
        self._X: float = float(x)
        self._Pfset: float = float(Pfset)
        self._Pfset_prof: ProfileFloat = ProfileFloat(default_value=self._Pfset)
        self._Vcr_max: float = float(Vcr_max)

    @property
    def R(self) -> float:
        """Get series resistance in p.u."""
        return self._R

    @R.setter
    def R(self, val: float) -> None:
        """Set series resistance in p.u."""
        self._R = float(val)

    @property
    def X(self) -> float:
        """Get series reactance in p.u."""
        return self._X

    @X.setter
    def X(self, val: float) -> None:
        """Set series reactance in p.u."""
        self._X = float(val)

    @property
    def Pfset(self) -> float:
        """Get active power setpoint in MW."""
        return self._Pfset

    @Pfset.setter
    def Pfset(self, val: float) -> None:
        """Set active power setpoint in MW."""
        self._Pfset = float(val)

    @property
    def Pfset_prof(self) -> ProfileFloat:
        """Get Pfset profile."""
        return self._Pfset_prof

    @Pfset_prof.setter
    def Pfset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """Set Pfset profile."""
        if isinstance(val, ProfileFloat):
            self._Pfset_prof = val
        elif isinstance(val, np.ndarray):
            self._Pfset_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for Pfset_prof: {type(val)}")

    @property
    def Vcr_max(self) -> float:
        """Get maximum series injected voltage in p.u."""
        return self._Vcr_max

    @Vcr_max.setter
    def Vcr_max(self, val: float) -> None:
        """Set maximum series injected voltage in p.u."""
        self._Vcr_max = float(val)

    @property
    def regulation_bus(self) -> Bus | None:
        """Compiler compatibility property."""
        return self.bus_from

    @property
    def vset(self) -> float:
        """Compiler compatibility property."""
        return 1.0

    @property
    def tap_module_min(self) -> float:
        """Compiler compatibility property."""
        return 1.0

    @property
    def tap_module_max(self) -> float:
        """Compiler compatibility property."""
        return 1.0

    @property
    def tap_phase_min(self) -> float:
        """Compiler compatibility property."""
        return 0.0

    @property
    def tap_phase_max(self) -> float:
        """Compiler compatibility property."""
        return 0.0

    def get_tap_phase_control_mode_at(self, t: int | None = None, scn_idx: int = 0) -> TapPhaseControl:
        """Compiler compatibility getter."""
        return TapPhaseControl.fixed

    def get_tap_module_control_mode_at(self, t: int | None = None, scn_idx: int = 0) -> TapModuleControl:
        """Compiler compatibility getter."""
        return TapModuleControl.fixed

    def get_Pset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get active power setpoint at time t and scenario scn_idx."""
        return self._Pfset if t is None else float(self._Pfset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_Qset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 0.0

    def get_vset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 1.0

    def get_tap_module_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 1.0

    def get_tap_phase_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 0.0
