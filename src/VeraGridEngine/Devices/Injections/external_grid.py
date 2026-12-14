# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union, Tuple
import numpy as np
import pandas as pd
from VeraGridEngine.enumerations import DeviceType, BuildStatus, ExternalGridMode, PrpCat, ParamPowerFlowReferenceType
from VeraGridEngine.Devices.Parents.load_parent import LoadParent
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.Devices.Parents.editable_device import get_at, GCProp


class ExternalGrid(LoadParent):
    """
    External grid / boundary equivalent injection device.

    Depending on ``mode`` and the series impedance ``(r, x)``:

    - ``ExternalGridMode.VD`` with ``r = 0, x = 0``: ideal slack bus (fixes ``Vm``, ``Va``).
    - ``ExternalGridMode.PV`` with ``r = 0, x = 0``: ideal PV bus (fixes ``Vm``).
    - ``ExternalGridMode.PQ`` with ``r = 0, x = 0`` (and ``g = 0, b = 0``): constant ``(P, Q)`` injection.
    - ``ExternalGridMode.PQ`` with non-zero ``r, x`` (or ``g, b``): IIDM ``DanglingLine`` equivalent
      (pi-section ``r, x, g, b`` terminated by constant ``P, Q``), compiled as a 1-port ZIP model
      in ``LoadData``.
    - ``ExternalGridMode.PV`` or ``ExternalGridMode.VD`` with non-zero ``r, x``: Norton equivalent
      of a voltage source ``E_eq = Vm * exp(j * Va)`` behind ``Z_eq = r + j*x`` without adding a
      calculation bus (``Y_eq = 1 / Z_pu`` in ``BusData.Y_shunt`` / ``Ybus`` diagonal and
      ``I_norton = E_eq * Y_eq`` in ``BusData.I_norton``).
    """

    __slots__ = (
        'mode',
        'substituted_device_id',
        '_Vm',
        '_Va',
        '_Vm_prof',
        '_Va_prof',
        '_r',
        '_x',
        '_g',
        '_b',
        '_pairing_key',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='mode',
            units='',
            tpe=ExternalGridMode,
            definition='Operation mode of the external grid (voltage or load)',
            cat=[PrpCat.PF],
            dyn_ref=ParamPowerFlowReferenceType.external_grid_mode_code,
        ),
        GCProp(
            prop_name='substituted_device_id',
            units='',
            tpe=str,
            definition='idtag of the device that was substituted by this external grid equivalent',
        ),
        GCProp(
            prop_name='Vm',
            units='p.u.',
            tpe=float,
            definition='Active power',
            profile_name='Vm_prof',
            cat=[PrpCat.PF],
            dyn_ref=ParamPowerFlowReferenceType.external_grid_vm_pu,
        ),
        GCProp(
            prop_name='Va',
            units='radians',
            tpe=float,
            definition='Reactive power',
            profile_name='Va_prof',
            cat=[PrpCat.PF],
            dyn_ref=ParamPowerFlowReferenceType.external_grid_va_rad,
        ),
        GCProp(
            prop_name='r',
            units='p.u.',
            tpe=float,
            definition='Equivalent series resistance in p.u.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='x',
            units='p.u.',
            tpe=float,
            definition='Equivalent series reactance in p.u.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='g',
            units='p.u.',
            tpe=float,
            definition='Equivalent shunt conductance in p.u.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='b',
            units='p.u.',
            tpe=float,
            definition='Equivalent shunt susceptance in p.u.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='pairing_key',
            units='',
            tpe=str,
            definition='Boundary pairing key (e.g. IIDM pairingKey)',
        ),
    )

    def __init__(self, name='External grid', idtag=None, code='', active=True, substituted_device_id: str = '',
                 Vm=1.0, Va=0.0, P=0.0, Q=0.0,
                 P1=0.0, P2=0.0, P3=0.0, Q1=0.0, Q2=0.0, Q3=0.0,
                 r: float = 0.0, x: float = 0.0, g: float = 0.0, b: float = 0.0,
                 pairing_key: str = '',
                 mttf=0.0, mttr=0.0, mode: ExternalGridMode = ExternalGridMode.PQ,
                 capex=0, opex=0, build_status: BuildStatus = BuildStatus.Commissioned):
        """
        External grid device
        In essence, this is a slack-enforcer device
        :param name:
        :param idtag:
        :param code:
        :param active:
        :param substituted_device_id:
        :param Vm:
        :param Va:
        :param P:
        :param Q:
        :param mttf:
        :param mttr:
        :param mode:
        :param capex:
        :param opex:
        :param build_status:
        """

        LoadParent.__init__(self,
                            name=name,
                            idtag=idtag,
                            code=code,
                            bus=None,
                            active=active,
                            P=P,
                            P1=P1,
                            P2=P2,
                            P3=P3,
                            Q=Q,
                            Q1=Q1,
                            Q2=Q2,
                            Q3=Q3,
                            Cost=0,
                            mttf=mttf,
                            mttr=mttr,
                            capex=capex,
                            opex=opex,
                            build_status=build_status,
                            device_type=DeviceType.ExternalGridDevice)

        self.mode: ExternalGridMode = mode

        self.substituted_device_id: str = str(substituted_device_id)

        # Impedance in equivalent MVA
        self.Vm = float(Vm)
        self.Va = float(Va)
        self._Vm_prof = ProfileFloat(default_value=self.Vm)
        self._Va_prof = ProfileFloat(default_value=self.Va)
        self._r: float = float(r)
        self._x: float = float(x)
        self._g: float = float(g)
        self._b: float = float(b)
        self._pairing_key: str = str(pairing_key)


    @property
    def Vm_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Vm_prof

    @Vm_prof.setter
    def Vm_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Vm_prof = val
        elif isinstance(val, np.ndarray):
            self._Vm_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Vm_prof')

    def get_Vm_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :param scn_idx: Scenario index
        :return:
        """
        return get_at(self.Vm, self.Vm_prof, t, scn_idx)

    @property
    def Va_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Va_prof

    @Va_prof.setter
    def Va_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Va_prof = val
        elif isinstance(val, np.ndarray):
            self._Va_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Va_prof')

    def get_Va_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :param scn_idx: Scenario index
        :return:
        """
        return get_at(self.Va, self.Va_prof, t, scn_idx)


    # Scalar property accessors coerce assignments to the declared schema types.

    @property
    def Vm(self) -> float:
        """
        Get ``Vm``.

        :return: float
        """
        return self._Vm

    @Vm.setter
    def Vm(self, val: float) -> None:
        """
        Set ``Vm``.

        :param val: Value to assign.
        :return: None
        """
        self._Vm = float(val)

    @property
    def Va(self) -> float:
        """
        Get ``Va``.

        :return: float
        """
        return self._Va

    @Va.setter
    def Va(self, val: float) -> None:
        """
        Set ``Va``.

        :param val: Value to assign.
        :return: None
        """
        self._Va = float(val)

    @property
    def r(self) -> float:
        """
        Get ``r`` in p.u.

        :return: float
        """
        return self._r

    @r.setter
    def r(self, val: float) -> None:
        """
        Set ``r`` in p.u.

        :param val: Value to assign.
        :return: None
        """
        self._r = float(val)

    @property
    def x(self) -> float:
        """
        Get ``x`` in p.u.

        :return: float
        """
        return self._x

    @x.setter
    def x(self, val: float) -> None:
        """
        Set ``x`` in p.u.

        :param val: Value to assign.
        :return: None
        """
        self._x = float(val)

    @property
    def g(self) -> float:
        """
        Get ``g`` in p.u.

        :return: float
        """
        return self._g

    @g.setter
    def g(self, val: float) -> None:
        """
        Set ``g`` in p.u.

        :param val: Value to assign.
        :return: None
        """
        self._g = float(val)

    @property
    def b(self) -> float:
        """
        Get ``b`` in p.u.

        :return: float
        """
        return self._b

    @b.setter
    def b(self, val: float) -> None:
        """
        Set ``b`` in p.u.

        :param val: Value to assign.
        :return: None
        """
        self._b = float(val)

    @property
    def pairing_key(self) -> str:
        """
        Get ``pairing_key``.

        :return: str
        """
        return self._pairing_key

    @pairing_key.setter
    def pairing_key(self, val: str) -> None:
        """
        Set ``pairing_key``.

        :param val: Value to assign.
        :return: None
        """
        self._pairing_key = str(val)
