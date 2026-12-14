# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import Tuple, Optional
import numpy as np

from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import DeviceType, GCProp
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.enumerations import BuildStatus, PrpCat, TapModuleControl, TapPhaseControl, UpfcControlMode


class IPFC(BranchParent):
    """Interline Power Flow Controller (IPFC) series converter branch device."""

    __slots__ = (
        "_R",
        "_X",
        "_Pfset",
        "_Qfset",
        "_Pfset_prof",
        "_Qfset_prof",
        "_Vcr_max",
        "_control_mode",
        "_Vcr_mag",
        "_Vcr_angle",
        "_master_ipfc",
        "_is_master",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(prop_name="R", units="p.u.", tpe=float, definition="Series resistance.", cat=[PrpCat.PF]),
        GCProp(prop_name="X", units="p.u.", tpe=float, definition="Series reactance.", cat=[PrpCat.PF]),
        GCProp(
            prop_name="Pfset",
            units="MW",
            tpe=float,
            definition="Active power flow setpoint (used by master IPFC; slave balances DC link).",
            profile_name="Pfset_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Qfset",
            units="MVAr",
            tpe=float,
            definition="Reactive power flow setpoint.",
            profile_name="Qfset_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Vcr_max",
            units="p.u.",
            tpe=float,
            definition="Maximum series injected voltage magnitude.",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="control_mode",
            units="",
            tpe=UpfcControlMode,
            definition="IPFC control mode (PowerFlow or SeriesVoltage).",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Vcr_mag",
            units="p.u.",
            tpe=float,
            definition="Fixed series injected voltage magnitude (SeriesVoltage mode).",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Vcr_angle",
            units="rad",
            tpe=float,
            definition="Fixed series injected voltage angle (SeriesVoltage mode).",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="is_master",
            units="",
            tpe=bool,
            definition="True if this converter is the master in an IPFC pair.",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="master_ipfc",
            units="",
            tpe=DeviceType.IpfcDevice,
            definition="Master IPFC branch sharing the DC link (for slave converters).",
            cat=[PrpCat.PF],
        ),
    )

    def __init__(
        self,
        bus_from: Bus | None = None,
        bus_to: Bus | None = None,
        name: str = "IPFC",
        code: str = "",
        idtag: str | None = None,
        active: bool = True,
        r: float = 0.0,
        x: float = 0.05,
        Pfset: float = 0.0,
        Qfset: float = 0.0,
        Vcr_max: float = 9999.0,
        control_mode: UpfcControlMode = UpfcControlMode.PowerFlow,
        Vcr_mag: float = 0.0,
        Vcr_angle: float = 0.0,
        is_master: bool = True,
        master_ipfc: Optional["IPFC"] = None,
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
        Initialize an IPFC branch device.

        :param bus_from: Sending bus.
        :param bus_to: Receiving bus.
        :param name: Device name.
        :param code: Secondary ID.
        :param idtag: Unique ID.
        :param active: Active flag.
        :param r: Series resistance (p.u.).
        :param x: Series reactance (p.u.).
        :param Pfset: Active power setpoint (MW).
        :param Qfset: Reactive power setpoint (MVAr).
        :param Vcr_max: Maximum series injected voltage (p.u.).
        :param is_master: Whether this converter is the master converter.
        :param master_ipfc: Reference to master IPFC when this is a slave converter.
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
            device_type=DeviceType.IpfcDevice,
        )
        self._R: float = float(r)
        self._X: float = float(x)
        self._Pfset: float = float(Pfset)
        self._Qfset: float = float(Qfset)
        self._Pfset_prof: ProfileFloat = ProfileFloat(default_value=self._Pfset)
        self._Qfset_prof: ProfileFloat = ProfileFloat(default_value=self._Qfset)
        self._Vcr_max: float = float(Vcr_max)
        self._control_mode: UpfcControlMode = control_mode
        self._Vcr_mag: float = float(Vcr_mag)
        self._Vcr_angle: float = float(Vcr_angle)
        self._is_master: bool = bool(is_master)
        self._master_ipfc: Optional["IPFC"] = master_ipfc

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
    def Qfset(self) -> float:
        """Get reactive power setpoint in MVAr."""
        return self._Qfset

    @Qfset.setter
    def Qfset(self, val: float) -> None:
        """Set reactive power setpoint in MVAr."""
        self._Qfset = float(val)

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
    def Qfset_prof(self) -> ProfileFloat:
        """Get Qfset profile."""
        return self._Qfset_prof

    @Qfset_prof.setter
    def Qfset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """Set Qfset profile."""
        if isinstance(val, ProfileFloat):
            self._Qfset_prof = val
        elif isinstance(val, np.ndarray):
            self._Qfset_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for Qfset_prof: {type(val)}")

    @property
    def Vcr_max(self) -> float:
        """Get maximum series injected voltage in p.u."""
        return self._Vcr_max

    @Vcr_max.setter
    def Vcr_max(self, val: float) -> None:
        """Set maximum series injected voltage in p.u."""
        self._Vcr_max = float(val)

    @property
    def control_mode(self) -> UpfcControlMode:
        """Get IPFC control mode."""
        return self._control_mode

    @control_mode.setter
    def control_mode(self, val: UpfcControlMode) -> None:
        """Set IPFC control mode."""
        self._control_mode = val

    @property
    def Vcr_mag(self) -> float:
        """Get fixed series voltage magnitude in p.u."""
        return self._Vcr_mag

    @Vcr_mag.setter
    def Vcr_mag(self, val: float) -> None:
        """Set fixed series voltage magnitude in p.u."""
        self._Vcr_mag = float(val)

    @property
    def Vcr_angle(self) -> float:
        """Get fixed series voltage angle in rad."""
        return self._Vcr_angle

    @Vcr_angle.setter
    def Vcr_angle(self, val: float) -> None:
        """Set fixed series voltage angle in rad."""
        self._Vcr_angle = float(val)

    @property
    def is_master(self) -> bool:
        """Get master flag."""
        return self._is_master

    @is_master.setter
    def is_master(self, val: bool) -> None:
        """Set master flag."""
        self._is_master = bool(val)

    @property
    def master_ipfc(self) -> Optional["IPFC"]:
        """Get master IPFC reference."""
        return self._master_ipfc

    @master_ipfc.setter
    def master_ipfc(self, val: Optional["IPFC"]) -> None:
        """Set master IPFC reference."""
        self._master_ipfc = val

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
        """Get reactive power setpoint at time t and scenario scn_idx."""
        return self._Qfset if t is None else float(self._Qfset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_vset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 1.0

    def get_tap_module_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 1.0

    def get_tap_phase_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Compiler compatibility getter."""
        return 0.0
