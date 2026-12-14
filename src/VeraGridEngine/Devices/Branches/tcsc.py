# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Tuple
import numpy as np

from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import DeviceType, GCProp
from VeraGridEngine.Devices.Profiles import ProfileEnum, ProfileFloat
from VeraGridEngine.enumerations import BuildStatus, PrpCat, TapModuleControl, TapPhaseControl, TcscControlMode


class TCSC(BranchParent):
    """Thyristor-Controlled Series Capacitor (TCSC) branch device."""

    __slots__ = (
        "_R",
        "_X",
        "_X_prof",
        "_X_min",
        "_X_max",
        "_Pfset",
        "_Pfset_prof",
        "_control_mode",
        "_control_mode_prof",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(prop_name="R", units="p.u.", tpe=float, definition="Series resistance.", cat=[PrpCat.PF]),
        GCProp(
            prop_name="X",
            units="p.u.",
            tpe=float,
            definition="Initial or fixed series reactance.",
            profile_name="X_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(prop_name="X_min", units="p.u.", tpe=float, definition="Minimum effective series reactance.", cat=[PrpCat.PF]),
        GCProp(prop_name="X_max", units="p.u.", tpe=float, definition="Maximum effective series reactance.", cat=[PrpCat.PF]),
        GCProp(
            prop_name="Pfset",
            units="MW",
            tpe=float,
            definition="Target active power flow from bus_from to bus_to.",
            profile_name="Pfset_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="control_mode",
            units="",
            tpe=TcscControlMode,
            definition="TCSC steady-state control mode (ActivePower or FixedReactance).",
            profile_name="control_mode_prof",
            cat=[PrpCat.PF],
        ),
    )

    def __init__(
        self,
        bus_from: Bus | None = None,
        bus_to: Bus | None = None,
        name: str = "TCSC",
        code: str = "",
        idtag: str | None = None,
        active: bool = True,
        r: float = 0.0,
        x: float = 0.02,
        x_min: float = -0.05,
        x_max: float = 0.1,
        Pfset: float = 0.0,
        control_mode: TcscControlMode = TcscControlMode.ActivePower,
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
        Initialize a TCSC branch device.

        :param bus_from: Sending bus.
        :param bus_to: Receiving bus.
        :param name: Device name.
        :param code: Secondary ID.
        :param idtag: Unique ID.
        :param active: Active flag.
        :param r: Series resistance (p.u.).
        :param x: Initial/fixed series reactance (p.u.).
        :param x_min: Minimum reactance (p.u.).
        :param x_max: Maximum reactance (p.u.).
        :param Pfset: Target active power flow (MW).
        :param control_mode: TCSC control mode.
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
            device_type=DeviceType.TcscDevice,
        )
        self._R: float = float(r)
        self._X: float = float(x)
        self._X_prof: ProfileFloat = ProfileFloat(default_value=self._X)
        self._X_min: float = float(x_min)
        self._X_max: float = float(x_max)
        self._Pfset: float = float(Pfset)
        self._Pfset_prof: ProfileFloat = ProfileFloat(default_value=self._Pfset)
        self._control_mode: TcscControlMode = control_mode
        self._control_mode_prof: ProfileEnum = ProfileEnum(
            default_value=self._control_mode,
            enum_type=TcscControlMode,
        )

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
    def X_prof(self) -> ProfileFloat:
        """Get X profile."""
        return self._X_prof

    @X_prof.setter
    def X_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """Set X profile."""
        if isinstance(val, ProfileFloat):
            self._X_prof = val
        elif isinstance(val, np.ndarray):
            self._X_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for X_prof: {type(val)}")

    @property
    def X_min(self) -> float:
        """Get minimum series reactance in p.u."""
        return self._X_min

    @X_min.setter
    def X_min(self, val: float) -> None:
        """Set minimum series reactance in p.u."""
        self._X_min = float(val)

    @property
    def X_max(self) -> float:
        """Get maximum series reactance in p.u."""
        return self._X_max

    @X_max.setter
    def X_max(self, val: float) -> None:
        """Set maximum series reactance in p.u."""
        self._X_max = float(val)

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
    def control_mode(self) -> TcscControlMode:
        """Get TCSC control mode."""
        return self._control_mode

    @control_mode.setter
    def control_mode(self, val: TcscControlMode) -> None:
        """Set TCSC control mode."""
        self._control_mode = val

    @property
    def control_mode_prof(self) -> ProfileEnum:
        """Get control_mode profile."""
        return self._control_mode_prof

    @control_mode_prof.setter
    def control_mode_prof(self, val: ProfileEnum | np.ndarray) -> None:
        """Set control_mode profile."""
        if isinstance(val, ProfileEnum):
            self._control_mode_prof = val
        elif isinstance(val, np.ndarray):
            self._control_mode_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for control_mode_prof: {type(val)}")

    def get_X_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get series reactance at time t and scenario scn_idx."""
        return self._X if t is None else float(self._X_prof.at(time_index=t, scn_idx=scn_idx))

    def get_control_mode_at(self, t: int | None = None, scn_idx: int = 0) -> TcscControlMode:
        """Get control mode at time t and scenario scn_idx."""
        return self._control_mode if t is None else self._control_mode_prof.at(time_index=t, scn_idx=scn_idx)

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
