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


class SynchronousCompensator(InjectionParent):
    """Synchronous compensator (synchronous condenser) rotating reactive power device."""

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
        "_R1",
        "_X1",
        "_R0",
        "_X0",
        "_R2",
        "_X2",
        "_H",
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
            definition="Minimum reactive power injection (under-excited limit).",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Qmax",
            units="MVAr",
            tpe=float,
            definition="Maximum reactive power injection (over-excited limit).",
            cat=[PrpCat.PF, PrpCat.OPF],
        ),
        GCProp(
            prop_name="Snom",
            units="MVA",
            tpe=float,
            definition="Machine nominal apparent power rating.",
            cat=[PrpCat.PF, PrpCat.OPF, PrpCat.SC],
        ),
        GCProp(
            prop_name="R1",
            units="p.u.",
            tpe=float,
            definition="Positive-sequence resistance in machine base.",
            cat=[PrpCat.SC],
        ),
        GCProp(
            prop_name="X1",
            units="p.u.",
            tpe=float,
            definition="Positive-sequence subtransient reactance in machine base.",
            cat=[PrpCat.SC],
        ),
        GCProp(
            prop_name="R0",
            units="p.u.",
            tpe=float,
            definition="Zero-sequence resistance in machine base.",
            cat=[PrpCat.SC],
        ),
        GCProp(
            prop_name="X0",
            units="p.u.",
            tpe=float,
            definition="Zero-sequence reactance in machine base.",
            cat=[PrpCat.SC],
        ),
        GCProp(
            prop_name="R2",
            units="p.u.",
            tpe=float,
            definition="Negative-sequence resistance in machine base.",
            cat=[PrpCat.SC],
        ),
        GCProp(
            prop_name="X2",
            units="p.u.",
            tpe=float,
            definition="Negative-sequence reactance in machine base.",
            cat=[PrpCat.SC],
        ),
        GCProp(
            prop_name="H",
            units="s",
            tpe=float,
            definition="Inertia constant in seconds on machine MVA base.",
            cat=[PrpCat.PF],
        ),
    )

    def __init__(
        self,
        name: str = "SyncComp",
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
        R1: float = 0.0,
        X1: float = 0.2,
        R0: float = 0.0,
        X0: float = 0.1,
        R2: float = 0.0,
        X2: float = 0.2,
        H: float = 1.5,
        mttf: float = 0.0,
        mttr: float = 0.0,
        Cost: float = 0.0,
        capex: float = 0.0,
        opex: float = 0.0,
        build_status: BuildStatus = BuildStatus.Commissioned,
    ) -> None:
        """
        Initialize a SynchronousCompensator device.

        :param name: Device name.
        :param idtag: Unique identifier.
        :param code: Secondary code.
        :param bus: Connection bus.
        :param active: Active status.
        :param Vset: Target voltage magnitude in p.u.
        :param Qset: Fixed reactive power in MVAr when uncontrolled.
        :param Qmin: Minimum reactive power in MVAr.
        :param Qmax: Maximum reactive power in MVAr.
        :param Snom: Machine MVA rating.
        :param is_controlled: Enable voltage regulation.
        :param R1: Positive-sequence resistance (p.u. on Snom).
        :param X1: Positive-sequence subtransient reactance (p.u. on Snom).
        :param R0: Zero-sequence resistance (p.u. on Snom).
        :param X0: Zero-sequence reactance (p.u. on Snom).
        :param R2: Negative-sequence resistance (p.u. on Snom).
        :param X2: Negative-sequence reactance (p.u. on Snom).
        :param H: Inertia constant (s).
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
            device_type=DeviceType.SynchronousCompensatorDevice,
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
        self._R1: float = float(R1)
        self._X1: float = float(X1)
        self._R0: float = float(R0)
        self._X0: float = float(X0)
        self._R2: float = float(R2)
        self._X2: float = float(X2)
        self._H: float = float(H)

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

    @property
    def R1(self) -> float:
        """Get positive-sequence resistance."""
        return self._R1

    @R1.setter
    def R1(self, val: float) -> None:
        """Set positive-sequence resistance."""
        self._R1 = float(val)

    @property
    def X1(self) -> float:
        """Get positive-sequence subtransient reactance."""
        return self._X1

    @X1.setter
    def X1(self, val: float) -> None:
        """Set positive-sequence subtransient reactance."""
        self._X1 = float(val)

    @property
    def R0(self) -> float:
        """Get zero-sequence resistance."""
        return self._R0

    @R0.setter
    def R0(self, val: float) -> None:
        """Set zero-sequence resistance."""
        self._R0 = float(val)

    @property
    def X0(self) -> float:
        """Get zero-sequence reactance."""
        return self._X0

    @X0.setter
    def X0(self, val: float) -> None:
        """Set zero-sequence reactance."""
        self._X0 = float(val)

    @property
    def R2(self) -> float:
        """Get negative-sequence resistance."""
        return self._R2

    @R2.setter
    def R2(self, val: float) -> None:
        """Set negative-sequence resistance."""
        self._R2 = float(val)

    @property
    def X2(self) -> float:
        """Get negative-sequence reactance."""
        return self._X2

    @X2.setter
    def X2(self, val: float) -> None:
        """Set negative-sequence reactance."""
        self._X2 = float(val)

    @property
    def H(self) -> float:
        """Get inertia constant in seconds."""
        return self._H

    @H.setter
    def H(self, val: float) -> None:
        """Set inertia constant in seconds."""
        self._H = float(val)

    def get_Vset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get Vset at time t and scenario scn_idx."""
        return self._Vset if t is None else float(self._Vset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_Qset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """Get Qset at time t and scenario scn_idx."""
        return self._Qset if t is None else float(self._Qset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_is_controlled_at(self, t: int | None = None, scn_idx: int = 0) -> bool:
        """Get is_controlled at time t and scenario scn_idx."""
        return self._is_controlled if t is None else bool(self._is_controlled_prof.at(time_index=t, scn_idx=scn_idx))
