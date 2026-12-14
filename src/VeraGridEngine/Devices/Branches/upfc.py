# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0

from typing import Tuple

import pandas as pd
import numpy as np

from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.enumerations import BuildStatus, PrpCat, TapModuleControl, TapPhaseControl, UpfcControlMode
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import DeviceType, GCProp


class UPFC(BranchParent):
    __slots__ = (
        '_R',
        '_X',
        '_Rsh',
        '_Xsh',
        '_R0',
        '_X0',
        '_Rsh0',
        '_Xsh0',
        '_R2',
        '_X2',
        '_Rsh2',
        '_Xsh2',
        '_Vsh',
        '_Pfset',
        '_Qfset',
        '_Qsh_min',
        '_Qsh_max',
        '_Vcr_max',
        '_control_mode',
        '_Vcr_mag',
        '_Vcr_angle',
        '_Vsh_prof',
        '_Pfset_prof',
        '_Qfset_prof',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='R',
            units='p.u.',
            tpe=float,
            definition='Series positive sequence resistance.',
            old_names=['Rs'],
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='X',
            units='p.u.',
            tpe=float,
            definition='Series positive sequence reactance.',
            old_names=['Xs'],
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Rsh',
            units='p.u.',
            tpe=float,
            definition='Shunt positive sequence resistance.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Xsh',
            units='p.u.',
            tpe=float,
            definition='Shunt positive sequence resistance.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='R0',
            units='p.u.',
            tpe=float,
            definition='Series zero sequence resistance.',
            old_names=['Rs0'],
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='X0',
            units='p.u.',
            tpe=float,
            definition='Series zero sequence reactance.',
            old_names=['Xs0'],
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='Rsh0',
            units='p.u.',
            tpe=float,
            definition='Shunt zero sequence resistance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='Xsh0',
            units='p.u.',
            tpe=float,
            definition='Shunt zero sequence resistance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='R2',
            units='p.u.',
            tpe=float,
            definition='Series negative sequence resistance.',
            old_names=['Rs2'],
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='X2',
            units='p.u.',
            tpe=float,
            definition='Series negative sequence reactance.',
            old_names=['Xs2'],
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='Rsh2',
            units='p.u.',
            tpe=float,
            definition='Shunt negative sequence resistance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='Xsh2',
            units='p.u.',
            tpe=float,
            definition='Shunt negative sequence resistance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='Vsh',
            units='p.u.',
            tpe=float,
            definition='Shunt voltage set point.',
            profile_name='Vsh_prof',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Pfset',
            units='MW',
            tpe=float,
            definition='Active power set point.',
            profile_name='Pfset_prof',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Qfset',
            units='MVAr',
            tpe=float,
            definition='Reactive power set point.',
            profile_name='Qfset_prof',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Qsh_min',
            units='MVAr',
            tpe=float,
            definition='Minimum shunt converter reactive power.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Qsh_max',
            units='MVAr',
            tpe=float,
            definition='Maximum shunt converter reactive power.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Vcr_max',
            units='p.u.',
            tpe=float,
            definition='Maximum series converter injected voltage magnitude.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='control_mode',
            units='',
            tpe=UpfcControlMode,
            definition='Series converter steady-state control mode.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Vcr_mag',
            units='p.u.',
            tpe=float,
            definition='Series converter injected voltage magnitude setpoint (SeriesVoltage mode).',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='Vcr_angle',
            units='deg',
            tpe=float,
            definition='Series converter injected voltage angle setpoint (SeriesVoltage mode).',
            cat=[PrpCat.PF],
        ),
    )

    def __init__(self,
                 bus_from: Bus = None,
                 bus_to: Bus = None,
                 name='UPFC',
                 code='',
                 idtag=None,
                 active=True,
                 rs=0.0, xs=0.00001,
                 rp=0.0, xp=0.0,
                 vp=1.0,
                 Pset=0.0, Qset=0.0,
                 Qsh_min: float = -9999.0,
                 Qsh_max: float = 9999.0,
                 Vcr_max: float = 9999.0,
                 control_mode: UpfcControlMode = UpfcControlMode.PowerFlow,
                 Vcr_mag: float = 0.0,
                 Vcr_angle: float = 0.0,
                 design_rate: float = 9999,
                 rate=9999,
                 mttf=0, mttr=0, cost=100,
                 contingency_factor=1.0,
                 protection_rating_factor: float = 1.4,
                 contingency_enabled=True,
                 monitor_loading=True,
                 rs0=0.0, xs0=0.00001,
                 rp0=0.0, xp0=0.0,
                 rs2=0.0, xs2=0.00001,
                 rp2=0.0, xp2=0.0,
                 capex=0, opex=0,
                 build_status: BuildStatus = BuildStatus.Commissioned):
        """
        Unified Power Flow Converter (UPFC)
        :param bus_from:
        :param bus_to:
        :param name:
        :param code:
        :param idtag:
        :param active:
        :param rs: series resistance (p.u.)
        :param xs: series reactance (p.u.)
        :param rp: shunt resistance (p.u.)
        :param xp: shunt reactance (p.u.)
        :param vp: shunt voltage set point (p.u.)
        :param Pset: Power set point (MW)
        :param Qset:
        :param design_rate: Design rate (MVA)
        :param rate: Power rating (MVA)
        :param mttf:
        :param mttr:
        :param cost:
        :param contingency_factor:
        :param contingency_enabled:
        :param monitor_loading:
        :param rs0:
        :param xs0:
        :param rp0:
        :param xp0:
        :param rs2:
        :param xs2:
        :param rp2:
        :param xp2:
        :param capex:
        :param opex:
        :param build_status:
        """

        BranchParent.__init__(self,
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
                              temp_base=25,
                              temp_oper=25,
                              alpha=0.0033,
                              device_type=DeviceType.UpfcDevice)

        # total impedance and admittance in p.u.
        self.R = float(rs)
        self.X = float(xs)
        self.Rsh = float(rp)
        self.Xsh = float(xp)

        self.R0 = float(rs0)
        self.X0 = float(xs0)
        self.Rsh0 = float(rp0)
        self.Xsh0 = float(xp0)

        self.R2 = float(rs2)
        self.X2 = float(xs2)
        self.Rsh2 = float(rp2)
        self.Xsh2 = float(xp2)

        self.Vsh = float(vp)
        self.Pfset = float(Pset)
        self.Qfset = float(Qset)
        self.Qsh_min = float(Qsh_min)
        self.Qsh_max = float(Qsh_max)
        self.Vcr_max = float(Vcr_max)
        self.control_mode = control_mode
        self.Vcr_mag = float(Vcr_mag)
        self.Vcr_angle = float(Vcr_angle)
        self._Vsh_prof: ProfileFloat = ProfileFloat(default_value=self._Vsh)
        self._Pfset_prof: ProfileFloat = ProfileFloat(default_value=self._Pfset)
        self._Qfset_prof: ProfileFloat = ProfileFloat(default_value=self._Qfset)

    def get_ysh1(self):
        """

        :return:
        """
        return 1.0 / complex(self.Rsh + 1e-20, self.Xsh)

    def get_ysh0(self):
        """

        :return:
        """
        return 1.0 / complex(self.Rsh0 + 1e-20, self.Xsh0)

    def get_ysh2(self):
        """

        :return:
        """
        return 1.0 / complex(self.Rsh2 + 1e-20, self.Xsh2)

    def get_max_bus_nominal_voltage(self):
        return max(self.bus_from.Vnom, self.bus_to.Vnom)

    def get_min_bus_nominal_voltage(self):
        return min(self.bus_from.Vnom, self.bus_to.Vnom)

    def change_base(self, Sbase_old: float, Sbase_new: float):
        """

        :param Sbase_old:
        :param Sbase_new:
        :return:
        """
        b = Sbase_new / Sbase_old

        self.R *= b
        self.X *= b
        self.Rsh *= b
        self.X *= b


    # Scalar property accessors coerce assignments to the declared schema types.

    @property
    def R(self) -> float:
        """
        Get ``R``.

        :return: float
        """
        return self._R

    @R.setter
    def R(self, val: float) -> None:
        """
        Set ``R``.

        :param val: Value to assign.
        :return: None
        """
        self._R = float(val)

    @property
    def X(self) -> float:
        """
        Get ``X``.

        :return: float
        """
        return self._X

    @X.setter
    def X(self, val: float) -> None:
        """
        Set ``X``.

        :param val: Value to assign.
        :return: None
        """
        self._X = float(val)

    @property
    def Rsh(self) -> float:
        """
        Get ``Rsh``.

        :return: float
        """
        return self._Rsh

    @Rsh.setter
    def Rsh(self, val: float) -> None:
        """
        Set ``Rsh``.

        :param val: Value to assign.
        :return: None
        """
        self._Rsh = float(val)

    @property
    def Xsh(self) -> float:
        """
        Get ``Xsh``.

        :return: float
        """
        return self._Xsh

    @Xsh.setter
    def Xsh(self, val: float) -> None:
        """
        Set ``Xsh``.

        :param val: Value to assign.
        :return: None
        """
        self._Xsh = float(val)

    @property
    def R0(self) -> float:
        """
        Get ``R0``.

        :return: float
        """
        return self._R0

    @R0.setter
    def R0(self, val: float) -> None:
        """
        Set ``R0``.

        :param val: Value to assign.
        :return: None
        """
        self._R0 = float(val)

    @property
    def X0(self) -> float:
        """
        Get ``X0``.

        :return: float
        """
        return self._X0

    @X0.setter
    def X0(self, val: float) -> None:
        """
        Set ``X0``.

        :param val: Value to assign.
        :return: None
        """
        self._X0 = float(val)

    @property
    def Rsh0(self) -> float:
        """
        Get ``Rsh0``.

        :return: float
        """
        return self._Rsh0

    @Rsh0.setter
    def Rsh0(self, val: float) -> None:
        """
        Set ``Rsh0``.

        :param val: Value to assign.
        :return: None
        """
        self._Rsh0 = float(val)

    @property
    def Xsh0(self) -> float:
        """
        Get ``Xsh0``.

        :return: float
        """
        return self._Xsh0

    @Xsh0.setter
    def Xsh0(self, val: float) -> None:
        """
        Set ``Xsh0``.

        :param val: Value to assign.
        :return: None
        """
        self._Xsh0 = float(val)

    @property
    def R2(self) -> float:
        """
        Get ``R2``.

        :return: float
        """
        return self._R2

    @R2.setter
    def R2(self, val: float) -> None:
        """
        Set ``R2``.

        :param val: Value to assign.
        :return: None
        """
        self._R2 = float(val)

    @property
    def X2(self) -> float:
        """
        Get ``X2``.

        :return: float
        """
        return self._X2

    @X2.setter
    def X2(self, val: float) -> None:
        """
        Set ``X2``.

        :param val: Value to assign.
        :return: None
        """
        self._X2 = float(val)

    @property
    def Rsh2(self) -> float:
        """
        Get ``Rsh2``.

        :return: float
        """
        return self._Rsh2

    @Rsh2.setter
    def Rsh2(self, val: float) -> None:
        """
        Set ``Rsh2``.

        :param val: Value to assign.
        :return: None
        """
        self._Rsh2 = float(val)

    @property
    def Xsh2(self) -> float:
        """
        Get ``Xsh2``.

        :return: float
        """
        return self._Xsh2

    @Xsh2.setter
    def Xsh2(self, val: float) -> None:
        """
        Set ``Xsh2``.

        :param val: Value to assign.
        :return: None
        """
        self._Xsh2 = float(val)

    @property
    def Vsh(self) -> float:
        """
        Get ``Vsh``.

        :return: float
        """
        return self._Vsh

    @Vsh.setter
    def Vsh(self, val: float) -> None:
        """
        Set ``Vsh``.

        :param val: Value to assign.
        :return: None
        """
        self._Vsh = float(val)

    @property
    def Pfset(self) -> float:
        """
        Get ``Pfset``.

        :return: float
        """
        return self._Pfset

    @Pfset.setter
    def Pfset(self, val: float) -> None:
        """
        Set ``Pfset``.

        :param val: Value to assign.
        :return: None
        """
        self._Pfset = float(val)

    @property
    def Qfset(self) -> float:
        """
        Get ``Qfset``.

        :return: float
        """
        return self._Qfset

    @Qfset.setter
    def Qfset(self, val: float) -> None:
        """
        Set ``Qfset``.

        :param val: Value to assign.
        :return: None
        """
        self._Qfset = float(val)

    @property
    def regulation_bus(self) -> Bus | None:
        """
        Get the controlled bus for compiler compatibility.

        :return: From-side bus.
        """
        return self.bus_from

    @property
    def vset(self) -> float:
        """
        Get the shunt voltage set point for compiler compatibility.

        :return: Shunt voltage set point in p.u.
        """
        return self._Vsh

    @property
    def tap_module_min(self) -> float:
        """
        Get minimum tap module for compiler compatibility.

        :return: Minimum tap module in p.u.
        """
        return 1.0

    @property
    def tap_module_max(self) -> float:
        """
        Get maximum tap module for compiler compatibility.

        :return: Maximum tap module in p.u.
        """
        return 1.0

    @property
    def tap_phase_min(self) -> float:
        """
        Get minimum tap phase angle for compiler compatibility.

        :return: Minimum tap phase angle in rad.
        """
        return 0.0

    @property
    def tap_phase_max(self) -> float:
        """
        Get maximum tap phase angle for compiler compatibility.

        :return: Maximum tap phase angle in rad.
        """
        return 0.0

    def get_tap_phase_control_mode_at(self, t: int | None = None, scn_idx: int = 0) -> TapPhaseControl:
        """
        Get tap phase control mode at time ``t`` and scenario ``scn_idx``.

        :param t: Time index (unused for UPFC).
        :param scn_idx: Scenario index (unused for UPFC).
        :return: Fixed tap phase control mode.
        """
        return TapPhaseControl.fixed

    def get_tap_module_control_mode_at(self, t: int | None = None, scn_idx: int = 0) -> TapModuleControl:
        """
        Get tap module control mode at time ``t`` and scenario ``scn_idx``.

        :param t: Time index (unused for UPFC).
        :param scn_idx: Scenario index (unused for UPFC).
        :return: Fixed tap module control mode.
        """
        return TapModuleControl.fixed

    @property
    def Qsh_min(self) -> float:
        """
        Get ``Qsh_min``.

        :return: float
        """
        return self._Qsh_min

    @Qsh_min.setter
    def Qsh_min(self, val: float) -> None:
        """
        Set ``Qsh_min``.

        :param val: Value to assign.
        :return: None
        """
        self._Qsh_min = float(val)

    @property
    def Qsh_max(self) -> float:
        """
        Get ``Qsh_max``.

        :return: float
        """
        return self._Qsh_max

    @Qsh_max.setter
    def Qsh_max(self, val: float) -> None:
        """
        Set ``Qsh_max``.

        :param val: Value to assign.
        :return: None
        """
        self._Qsh_max = float(val)

    @property
    def Vcr_max(self) -> float:
        """
        Get ``Vcr_max``.

        :return: float
        """
        return self._Vcr_max

    @Vcr_max.setter
    def Vcr_max(self, val: float) -> None:
        """
        Set ``Vcr_max``.

        :param val: Value to assign.
        :return: None
        """
        self._Vcr_max = float(val)

    @property
    def control_mode(self) -> UpfcControlMode:
        """
        Get ``control_mode``.

        :return: UpfcControlMode
        """
        return self._control_mode

    @control_mode.setter
    def control_mode(self, val: UpfcControlMode) -> None:
        """
        Set ``control_mode``.

        :param val: Value to assign.
        :return: None
        """
        self._control_mode = val

    @property
    def Vcr_mag(self) -> float:
        """
        Get ``Vcr_mag``.

        :return: float
        """
        return self._Vcr_mag

    @Vcr_mag.setter
    def Vcr_mag(self, val: float) -> None:
        """
        Set ``Vcr_mag``.

        :param val: Value to assign.
        :return: None
        """
        self._Vcr_mag = float(val)

    @property
    def Vcr_angle(self) -> float:
        """
        Get ``Vcr_angle``.

        :return: float
        """
        return self._Vcr_angle

    @Vcr_angle.setter
    def Vcr_angle(self, val: float) -> None:
        """
        Set ``Vcr_angle``.

        :param val: Value to assign.
        :return: None
        """
        self._Vcr_angle = float(val)

    @property
    def Vsh_prof(self) -> ProfileFloat:
        """
        Get ``Vsh_prof``.

        :return: ProfileFloat
        """
        return self._Vsh_prof

    @Vsh_prof.setter
    def Vsh_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """
        Set ``Vsh_prof``.

        :param val: Profile or array to assign.
        :return: None
        """
        if isinstance(val, ProfileFloat):
            self._Vsh_prof = val
        elif isinstance(val, np.ndarray):
            self._Vsh_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Vsh_prof')

    @property
    def Pfset_prof(self) -> ProfileFloat:
        """
        Get ``Pfset_prof``.

        :return: ProfileFloat
        """
        return self._Pfset_prof

    @Pfset_prof.setter
    def Pfset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """
        Set ``Pfset_prof``.

        :param val: Profile or array to assign.
        :return: None
        """
        if isinstance(val, ProfileFloat):
            self._Pfset_prof = val
        elif isinstance(val, np.ndarray):
            self._Pfset_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Pfset_prof')

    @property
    def Qfset_prof(self) -> ProfileFloat:
        """
        Get ``Qfset_prof``.

        :return: ProfileFloat
        """
        return self._Qfset_prof

    @Qfset_prof.setter
    def Qfset_prof(self, val: ProfileFloat | np.ndarray) -> None:
        """
        Set ``Qfset_prof``.

        :param val: Profile or array to assign.
        :return: None
        """
        if isinstance(val, ProfileFloat):
            self._Qfset_prof = val
        elif isinstance(val, np.ndarray):
            self._Qfset_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Qfset_prof')

    def get_Pset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """
        Get active power set point at time ``t`` and scenario ``scn_idx``.

        :param t: Time index.
        :param scn_idx: Scenario index.
        :return: Active power set point in MW.
        """
        return self._Pfset if t is None else float(self._Pfset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_Qset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """
        Get reactive power set point at time ``t`` and scenario ``scn_idx``.

        :param t: Time index.
        :param scn_idx: Scenario index.
        :return: Reactive power set point in MVAr.
        """
        return self._Qfset if t is None else float(self._Qfset_prof.at(time_index=t, scn_idx=scn_idx))

    def get_vset_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """
        Get shunt voltage set point at time ``t`` and scenario ``scn_idx``.

        :param t: Time index.
        :param scn_idx: Scenario index.
        :return: Shunt voltage set point in p.u.
        """
        return self._Vsh if t is None else float(self._Vsh_prof.at(time_index=t, scn_idx=scn_idx))

    def get_tap_module_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """
        Get tap module at time ``t`` and scenario ``scn_idx``.

        :param t: Time index (unused for UPFC).
        :param scn_idx: Scenario index (unused for UPFC).
        :return: Nominal tap module (1.0 p.u.).
        """
        return 1.0

    def get_tap_phase_at(self, t: int | None = None, scn_idx: int = 0) -> float:
        """
        Get tap phase angle at time ``t`` and scenario ``scn_idx``.

        :param t: Time index (unused for UPFC).
        :param scn_idx: Scenario index (unused for UPFC).
        :return: Nominal tap phase angle (0.0 rad).
        """
        return 0.0
