# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Tuple
import numpy as np

from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Devices.Profiles import ProfileBool, ProfileFloat
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import BuildStatus, DeviceType, PrpCat


class SVC(InjectionParent):
    """Static Var Compensator (SVC) variable-susceptance shunt device."""

    __slots__ = (
        "_Vset",
        "_Vset_prof",
        "_Bmin",
        "_Bmax",
        "_Bset",
        "_Bset_prof",
        "_droop",
        "_is_controlled",
        "_is_controlled_prof",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name="is_controlled",
            units="",
            tpe=bool,
            definition="If true, regulate bus voltage magnitude to Vset; otherwise inject fixed susceptance Bset.",
            profile_name="is_controlled_prof",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Vset",
            units="p.u.",
            tpe=float,
            definition="Target bus voltage magnitude.",
            profile_name="Vset_prof",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Bset",
            units="MVAr",
            tpe=float,
            definition="Fixed shunt susceptance at 1.0 p.u. voltage when voltage control is disabled.",
            profile_name="Bset_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Bmin",
            units="MVAr",
            tpe=float,
            definition="Minimum shunt susceptance at 1.0 p.u. voltage (inductive limit).",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Bmax",
            units="MVAr",
            tpe=float,
            definition="Maximum shunt susceptance at 1.0 p.u. voltage (capacitive limit).",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="droop",
            units="p.u.",
            tpe=float,
            definition="Voltage-reactive droop slope Xs (0.0 for zero-slope constant Vset).",
            cat=[PrpCat.PF],
        ),
    )

    def __init__(
        self,
        name: str = "SVC",
        idtag: str | None = None,
        code: str = "",
        bus: Bus | None = None,
        active: bool = True,
        Vset: float = 1.0,
        Bset: float = 0.0,
        Bmin: float = -100.0,
        Bmax: float = 100.0,
        droop: float = 0.0,
        is_controlled: bool = True,
        mttf: float = 0.0,
        mttr: float = 0.0,
        Cost: float = 0.0,
        capex: float = 0.0,
        opex: float = 0.0,
        build_status: BuildStatus = BuildStatus.Commissioned,
    ) -> None:
        """
        Initialize an SVC device.

        :param name: Device name.
        :param idtag: Unique identifier.
        :param code: Secondary code.
        :param bus: Connection bus.
        :param active: Active status.
        :param Vset: Target voltage magnitude in p.u.
        :param Bset: Fixed susceptance in MVAr at 1.0 p.u. when uncontrolled.
        :param Bmin: Minimum susceptance in MVAr at 1.0 p.u.
        :param Bmax: Maximum susceptance in MVAr at 1.0 p.u.
        :param is_controlled: Enable voltage regulation.
        :param mttf: Mean time to failure.
        :param mttr: Mean time to repair.
        :param Cost: Operating cost.
        :param capex: Capital expenditure.
        :param opex: Operational expenditure.
        :param build_status: Build status.
        """
        InjectionParent.__init__(
            self,
            name=name,
            idtag=idtag,
            code=code,
            bus=bus,
            active=active,
            Cost=Cost,
            mttf=mttf,
            mttr=mttr,
            capex=capex,
            opex=opex,
            build_status=build_status,
            device_type=DeviceType.SvcDevice,
        )
        self._Vset: float = float(Vset)
        self._Vset_prof: ProfileFloat = ProfileFloat(default_value=self._Vset)
        self._Bset: float = float(Bset)
        self._Bset_prof: ProfileFloat = ProfileFloat(default_value=self._Bset)
        self._Bmin: float = float(Bmin)
        self._Bmax: float = float(Bmax)
        self._droop: float = float(droop)
        self._is_controlled: bool = bool(is_controlled)
        self._is_controlled_prof: ProfileBool = ProfileBool(default_value=self._is_controlled)

    @property
    def Vset(self) -> float:
        """Get target voltage magnitude in p.u."""
        return self._Vset

    @Vset.setter
    def Vset(self, val: float) -> None:
        """Set target voltage magnitude in p.u."""
        self._Vset = float(val)

    @property
    def Vset_prof(self) -> ProfileFloat:
        """Get Vset profile."""
        return self._Vset_prof

    @Vset_prof.setter
    def Vset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """Set Vset profile."""
        if isinstance(val, ProfileFloat):
            self._Vset_prof = val
        elif isinstance(val, np.ndarray):
            self._Vset_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for Vset_prof: {type(val)}")

    @property
    def Bset(self) -> float:
        """Get fixed susceptance setpoint in MVAr at 1.0 p.u."""
        return self._Bset

    @Bset.setter
    def Bset(self, val: float) -> None:
        """Set fixed susceptance setpoint in MVAr at 1.0 p.u."""
        self._Bset = float(val)

    @property
    def Bset_prof(self) -> ProfileFloat:
        """Get Bset profile."""
        return self._Bset_prof

    @Bset_prof.setter
    def Bset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """Set Bset profile."""
        if isinstance(val, ProfileFloat):
            self._Bset_prof = val
        elif isinstance(val, np.ndarray):
            self._Bset_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for Bset_prof: {type(val)}")

    @property
    def Bmin(self) -> float:
        """Get minimum susceptance in MVAr at 1.0 p.u."""
        return self._Bmin

    @Bmin.setter
    def Bmin(self, val: float) -> None:
        """Set minimum susceptance in MVAr at 1.0 p.u."""
        self._Bmin = float(val)

    @property
    def Bmax(self) -> float:
        """Get maximum susceptance in MVAr at 1.0 p.u."""
        return self._Bmax

    @Bmax.setter
    def Bmax(self, val: float) -> None:
        """Set maximum susceptance in MVAr at 1.0 p.u."""
        self._Bmax = float(val)

    @property
    def droop(self) -> float:
        """Get voltage-reactive droop slope in p.u."""
        return self._droop

    @droop.setter
    def droop(self, val: float) -> None:
        """Set voltage-reactive droop slope in p.u."""
        self._droop = float(val)

    @property
    def is_controlled(self) -> bool:
        """Get voltage control flag."""
        return self._is_controlled

    @is_controlled.setter
    def is_controlled(self, val: bool) -> None:
        """Set voltage control flag."""
        self._is_controlled = bool(val)

    @property
    def is_controlled_prof(self) -> ProfileBool:
        """Get is_controlled profile."""
        return self._is_controlled_prof

    @is_controlled_prof.setter
    def is_controlled_prof(self, val: ProfileBool | np.ndarray) -> None:
        """Set is_controlled profile."""
        if isinstance(val, ProfileBool):
            self._is_controlled_prof = val
        elif isinstance(val, np.ndarray):
            self._is_controlled_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for is_controlled_prof: {type(val)}")

    def get_Vset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get Vset at time t and scenario scn_idx."""
        return self._Vset if t is None else float(self._Vset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_Bset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get Bset at time t and scenario scn_idx."""
        return self._Bset if t is None else float(self._Bset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_is_controlled_at(self, t: int | None = None, scn_idx: int = 0) -> bool:
        """Get is_controlled at time t and scenario scn_idx."""
        return self._is_controlled if t is None else bool(self._is_controlled_prof.at(time_index=t, scn_idx=scn_idx))
