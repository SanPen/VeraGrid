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


class STATCOM(InjectionParent):
    """Static Synchronous Compensator (STATCOM) shunt VSC device."""

    __slots__ = (
        "_Vset",
        "_Vset_prof",
        "_Qmin",
        "_Qmax",
        "_Qset",
        "_Qset_prof",
        "_Snom",
        "_is_controlled",
        "_is_controlled_prof",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name="is_controlled",
            units="",
            tpe=bool,
            definition="If true, regulate bus voltage magnitude to Vset; otherwise inject fixed Qset.",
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
            prop_name="Qset",
            units="MVAr",
            tpe=float,
            definition="Fixed reactive power injection when voltage control is disabled.",
            profile_name="Qset_prof",
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name="Qmin",
            units="MVAr",
            tpe=float,
            definition="Minimum reactive power injection.",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Qmax",
            units="MVAr",
            tpe=float,
            definition="Maximum reactive power injection.",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Snom",
            units="MVA",
            tpe=float,
            definition="Converter apparent power / current rating at 1.0 p.u. voltage.",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
    )

    def __init__(
        self,
        name: str = "STATCOM",
        idtag: str | None = None,
        code: str = "",
        bus: Bus | None = None,
        active: bool = True,
        Vset: float = 1.0,
        Qset: float = 0.0,
        Qmin: float = -100.0,
        Qmax: float = 100.0,
        Snom: float = 100.0,
        is_controlled: bool = True,
        mttf: float = 0.0,
        mttr: float = 0.0,
        Cost: float = 0.0,
        capex: float = 0.0,
        opex: float = 0.0,
        build_status: BuildStatus = BuildStatus.Commissioned,
    ) -> None:
        """
        Initialize a STATCOM device.

        :param name: Device name.
        :param idtag: Unique identifier.
        :param code: Secondary code.
        :param bus: Connection bus.
        :param active: Active status.
        :param Vset: Target voltage magnitude in p.u.
        :param Qset: Fixed reactive power in MVAr when uncontrolled.
        :param Qmin: Minimum reactive power in MVAr.
        :param Qmax: Maximum reactive power in MVAr.
        :param Snom: Converter MVA rating (current limit at 1.0 p.u.).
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
            device_type=DeviceType.StatcomDevice,
        )
        self._Vset: float = float(Vset)
        self._Vset_prof: ProfileFloat = ProfileFloat(default_value=self._Vset)
        self._Qset: float = float(Qset)
        self._Qset_prof: ProfileFloat = ProfileFloat(default_value=self._Qset)
        self._Qmin: float = float(Qmin)
        self._Qmax: float = float(Qmax)
        self._Snom: float = float(Snom)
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
    def Qset(self) -> float:
        """Get fixed reactive power setpoint in MVAr."""
        return self._Qset

    @Qset.setter
    def Qset(self, val: float) -> None:
        """Set fixed reactive power setpoint in MVAr."""
        self._Qset = float(val)

    @property
    def Qset_prof(self) -> ProfileFloat:
        """Get Qset profile."""
        return self._Qset_prof

    @Qset_prof.setter
    def Qset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """Set Qset profile."""
        if isinstance(val, ProfileFloat):
            self._Qset_prof = val
        elif isinstance(val, np.ndarray):
            self._Qset_prof.set(arr=val)
        else:
            raise TypeError(f"Unsupported type for Qset_prof: {type(val)}")

    @property
    def Qmin(self) -> float:
        """Get minimum reactive power in MVAr."""
        return self._Qmin

    @Qmin.setter
    def Qmin(self, val: float) -> None:
        """Set minimum reactive power in MVAr."""
        self._Qmin = float(val)

    @property
    def Qmax(self) -> float:
        """Get maximum reactive power in MVAr."""
        return self._Qmax

    @Qmax.setter
    def Qmax(self, val: float) -> None:
        """Set maximum reactive power in MVAr."""
        self._Qmax = float(val)

    @property
    def Snom(self) -> float:
        """Get nominal MVA rating."""
        return self._Snom

    @Snom.setter
    def Snom(self, val: float) -> None:
        """Set nominal MVA rating."""
        self._Snom = float(val)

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

    def get_Qset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get Qset at time t and scenario scn_idx."""
        return self._Qset if t is None else float(self._Qset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_is_controlled_at(self, t: int | None = None, scn_idx: int = 0) -> bool:
        """Get is_controlled at time t and scenario scn_idx."""
        return self._is_controlled if t is None else bool(self._is_controlled_prof.at(time_index=t, scn_idx=scn_idx))
