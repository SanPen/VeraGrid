# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Union, Tuple
import numpy as np
import pandas as pd
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import (BuildStatus, DeviceType, SubObjectType, PrpCat, ParamPowerFlowReferenceType,
                                         EmtImpedanceEquivalent)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent
from VeraGridEngine.Devices.admittance_matrix import AdmittanceMatrix
from VeraGridEngine.Devices.Parents.editable_device import get_at, GCProp


class ShuntParent(InjectionParent):
    """
    Template for objects that behave like shunts
    """

    __slots__ = (
        '_G',
        '_G_prof',
        '_B',
        '_B_prof',
        '_G0',
        '_G0_prof',
        '_B0',
        '_B0_prof',
        '_Ga',
        '_Ga_prof',
        '_Ba',
        '_Ba_prof',
        '_Gb',
        '_Gb_prof',
        '_Bb',
        '_Bb_prof',
        '_Gc',
        '_Gc_prof',
        '_Bc',
        '_Bc_prof',
        '_ysh',
        '_emt_equivalent',
        '_emt_equivalent_model',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='G',
            units='MW',
            tpe=float,
            definition='Active power',
            profile_name='G_prof',
            cat=[PrpCat.PF],
            dyn_ref=ParamPowerFlowReferenceType.shunt_g_pu,
        ),
        GCProp(
            prop_name='G0',
            units='MW',
            tpe=float,
            definition='Zero sequence active power of the impedance component at V=1.0 p.u.',
            profile_name='G0_prof',
            cat=[PrpCat.PF3, PrpCat.SC],
            dyn_ref=ParamPowerFlowReferenceType.shunt_g0_pu,
        ),
        GCProp(
            prop_name='Ga',
            units='MW',
            tpe=float,
            definition='Active power',
            profile_name='Ga_prof',
            cat=[PrpCat.PF3],
            dyn_ref=ParamPowerFlowReferenceType.shunt_ga_pu,
        ),
        GCProp(
            prop_name='Gb',
            units='MW',
            tpe=float,
            definition='Active power',
            profile_name='Gb_prof',
            cat=[PrpCat.PF3],
            dyn_ref=ParamPowerFlowReferenceType.shunt_gb_pu,
        ),
        GCProp(
            prop_name='Gc',
            units='MW',
            tpe=float,
            definition='Active power',
            profile_name='Gc_prof',
            cat=[PrpCat.PF3],
            dyn_ref=ParamPowerFlowReferenceType.shunt_gc_pu,
        ),
        GCProp(
            prop_name='B',
            units='MVAr',
            tpe=float,
            definition='Reactive power',
            profile_name='B_prof',
            cat=[PrpCat.PF],
            dyn_ref=ParamPowerFlowReferenceType.shunt_b_pu,
        ),
        GCProp(
            prop_name='B0',
            units='MVAr',
            tpe=float,
            definition='Zero sequence reactive power of the impedance component at V=1.0 p.u.',
            profile_name='B0_prof',
            cat=[PrpCat.PF3, PrpCat.SC],
            dyn_ref=ParamPowerFlowReferenceType.shunt_b0_pu,
        ),
        GCProp(
            prop_name='Ba',
            units='MVAr',
            tpe=float,
            definition='Reactive power',
            profile_name='Ba_prof',
            cat=[PrpCat.PF3],
            dyn_ref=ParamPowerFlowReferenceType.shunt_ba_pu,
        ),
        GCProp(
            prop_name='Bb',
            units='MVAr',
            tpe=float,
            definition='Reactive power',
            profile_name='Bb_prof',
            cat=[PrpCat.PF3],
            dyn_ref=ParamPowerFlowReferenceType.shunt_bb_pu,
        ),
        GCProp(
            prop_name='Bc',
            units='MVAr',
            tpe=float,
            definition='Reactive power',
            profile_name='Bc_prof',
            cat=[PrpCat.PF3],
            dyn_ref=ParamPowerFlowReferenceType.shunt_bc_pu,
        ),
        GCProp(
            prop_name='ysh',
            units="p.u.",
            tpe=SubObjectType.AdmittanceMatrix,
            definition='Shunt admittance matrix of the branch',
            editable=False,
            display=False,
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='emt_equivalent',
            units='',
            tpe=EmtImpedanceEquivalent,
            definition='EMT model source. Template uses the assigned EMT template. Constant Z parallel/series '
                       'derive an R-C (B>0), R-L (B<0) or R (B=0) impedance from this shunt per-phase G/B '
                       'and connection at every EMT run.',
            cat=[PrpCat.EMT],
        ),
    )

    def __init__(self,
                 name: str,
                 idtag: Union[str, None],
                 code: str,
                 bus: Union[Bus, None],
                 active: bool,
                 G: float,
                 G1: float,
                 G2: float,
                 G3: float,
                 B: float,
                 B1: float,
                 B2: float,
                 B3: float,
                 G0: float,
                 B0: float,
                 Cost: float,
                 mttf: float,
                 mttr: float,
                 capex: float,
                 opex: float,
                 build_status: BuildStatus,
                 device_type: DeviceType):
        """
        ShuntLikeTemplate
        :param name: Name of the device
        :param idtag: unique id of the device (if None or "" a new one is generated)
        :param code: secondary code for compatibility
        :param bus: snapshot bus object
        :param active:active state
        :param G: positive conductance (MW @ v=1 p.u.)
        :param G1: positive conductance (MW @ v=1 p.u.)
        :param G2: positive conductance (MW @ v=1 p.u.)
        :param G3: positive conductance (MW @ v=1 p.u.)
        :param B: positive conductance (MVAr @ v=1 p.u.)
        :param B1: positive conductance (MVAr @ v=1 p.u.)
        :param B2: positive conductance (MVAr @ v=1 p.u.)
        :param B3: positive conductance (MVAr @ v=1 p.u.)
        :param G0: zero-sequence conductance (MW @ v=1 p.u.)
        :param B0: zero-sequence conductance (MVAr @ v=1 p.u.)
        :param Cost: cost associated with various actions (dispatch or shedding)
        :param mttf: mean time to failure (h)
        :param mttr: mean time to recovery (h)
        :param capex: capital expenditures (investment cost)
        :param opex: operational expenditures (maintenance cost)
        :param build_status: BuildStatus
        :param device_type: DeviceType
        """
        # The EMT model selection is declared first because the EMT model
        # accessors of this class read it.
        self._emt_equivalent: EmtImpedanceEquivalent = EmtImpedanceEquivalent.Template
        self._emt_equivalent_model: Block | None = None

        InjectionParent.__init__(self,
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
                                 device_type=device_type)

        self.G = float(G)
        self._G_prof = ProfileFloat(default_value=self.G)

        self.B = float(B)
        self._B_prof = ProfileFloat(default_value=self.B)

        self.G0 = float(G0)
        self._G0_prof = ProfileFloat(default_value=self.G0)

        self.B0 = float(B0)
        self._B0_prof = ProfileFloat(default_value=self.B0)

        self.Ga = float(G1)
        self._Ga_prof = ProfileFloat(default_value=self.Ga)

        self.Gb = float(G2)
        self._Gb_prof = ProfileFloat(default_value=self.Gb)

        self.Gc = float(G3)
        self._Gc_prof = ProfileFloat(default_value=self.Gc)

        self.Ba = float(B1)
        self._Ba_prof = ProfileFloat(default_value=self.Ba)

        self.Bb = float(B2)
        self._Bb_prof = ProfileFloat(default_value=self.Bb)

        self.Bc = float(B3)
        self._Bc_prof = ProfileFloat(default_value=self.Bc)

        self._ysh = AdmittanceMatrix()

    @property
    def G_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._G_prof

    @G_prof.setter
    def G_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._G_prof = val
        elif isinstance(val, np.ndarray):
            self._G_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a G_prof')

    def get_G_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :param scn_idx: Scenario index
        :return:
        """
        return get_at(self.G, self.G_prof, t, scn_idx)

    @property
    def Ga_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Ga_prof

    @Ga_prof.setter
    def Ga_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Ga_prof = val
        elif isinstance(val, np.ndarray):
            self._Ga_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Ga_prof')

    def get_Ga_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.Ga, self.Ga_prof, t, scn_idx)

    @property
    def Gb_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Gb_prof

    @Gb_prof.setter
    def Gb_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Gb_prof = val
        elif isinstance(val, np.ndarray):
            self._Gb_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Gb_prof')

    def get_Gb_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.Gb, self.Gb_prof, t, scn_idx)

    @property
    def Gc_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Gc_prof

    @Gc_prof.setter
    def Gc_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Gc_prof = val
        elif isinstance(val, np.ndarray):
            self._Gc_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Gc_prof')

    def get_Gc_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.Gc, self.Gc_prof, t, scn_idx)

    @property
    def B_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._B_prof

    @B_prof.setter
    def B_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._B_prof = val
        elif isinstance(val, np.ndarray):
            self._B_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a B_prof')

    def get_B_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.B, self.B_prof, t, scn_idx)

    @property
    def Ba_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Ba_prof

    @Ba_prof.setter
    def Ba_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Ba_prof = val
        elif isinstance(val, np.ndarray):
            self._Ba_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Ba_prof')

    def get_Ba_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.Ba, self.Ba_prof, t, scn_idx)

    @property
    def Bb_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Bb_prof

    @Bb_prof.setter
    def Bb_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Bb_prof = val
        elif isinstance(val, np.ndarray):
            self._Bb_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Bb_prof')

    def get_Bb_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.Bb, self.Bb_prof, t, scn_idx)

    @property
    def Bc_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._Bc_prof

    @Bc_prof.setter
    def Bc_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._Bc_prof = val
        elif isinstance(val, np.ndarray):
            self._Bc_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a Bc_prof')

    def get_Bc_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.Bc, self.Bc_prof, t, scn_idx)

    @property
    def G0_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._G0_prof

    @G0_prof.setter
    def G0_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._G0_prof = val
        elif isinstance(val, np.ndarray):
            self._G0_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a G_prof')

    def get_G0_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.G0, self.G0_prof, t, scn_idx)

    @property
    def B0_prof(self) -> ProfileFloat:
        """
        Cost profile
        :return: Profile
        """
        return self._B0_prof

    @B0_prof.setter
    def B0_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._B0_prof = val
        elif isinstance(val, np.ndarray):
            self._B0_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a B_prof')

    def get_B0_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.B0, self.B0_prof, t, scn_idx)

    @property
    def ysh(self) -> AdmittanceMatrix:
        """
        Shunt admittance matrix (4x4)
        :return:
        """
        if self._ysh.size <= 0:
            if self.is_simulation_read_only():
                return self._build_3_phase_ysh_from_sequence()
            else:
                self.fill_3_phase_from_sequence()
        else:
            pass

        return self._ysh

    @ysh.setter
    def ysh(self, val: AdmittanceMatrix):
        if isinstance(val, AdmittanceMatrix):
            self._ysh = val
        else:
            raise ValueError(f'{val} is not a AdmittanceMatrix')

    def get_Y_at(self, t: int | None, scn_idx: int) -> complex:
        """
        :param t:
        :return:
        """
        return complex(self.get_G_at(t, scn_idx), self.get_B_at(t, scn_idx))

    def get_Ya_at(self, t: int | None, scn_idx: int) -> complex:
        """
        :param t:
        :return:
        """
        return complex(self.get_Ga_at(t, scn_idx), self.get_Ba_at(t, scn_idx))

    def get_Yb_at(self, t: int | None, scn_idx: int) -> complex:
        """
        :param t:
        :return:
        """
        return complex(self.get_Gb_at(t, scn_idx), self.get_Bb_at(t, scn_idx))

    def get_Yc_at(self, t: int | None, scn_idx: int) -> complex:
        """
        :param t:
        :return:
        """
        return complex(self.get_Gc_at(t, scn_idx), self.get_Bc_at(t, scn_idx))

    @property
    def emt_equivalent(self) -> EmtImpedanceEquivalent:
        """
        Return the EMT model source of this shunt.

        :return: Selected EMT equivalent.
        """
        return self._emt_equivalent

    @emt_equivalent.setter
    def emt_equivalent(self, val: EmtImpedanceEquivalent) -> None:
        """
        Select the EMT model source of this shunt.

        A constant-impedance equivalent is rebuilt from the shunt data by every
        EMT problem. Returning to ``Template`` discards that derived model; the
        template or user EMT model, which the derived model never replaced,
        becomes the EMT model again.

        :param val: EMT equivalent selection.
        :return: None.
        """
        if isinstance(val, EmtImpedanceEquivalent):
            self._emt_equivalent = val
            if val == EmtImpedanceEquivalent.Template:
                self._emt_equivalent_model = None
            else:
                pass
        else:
            raise ValueError(f"EMT equivalent cannot accept {val}")

    @property
    def emt_model(self) -> Block:
        """
        Return the EMT model used by simulations.

        While a constant-impedance equivalent is selected and an EMT problem
        has derived it, that derived model is returned; otherwise the template
        or user model.

        :return: EMT symbolic block.
        """
        if self._emt_equivalent != EmtImpedanceEquivalent.Template and self._emt_equivalent_model is not None:
            return self._emt_equivalent_model
        else:
            return self._emt_model

    @emt_model.setter
    def emt_model(self, val: Block) -> None:
        """
        Store the template or user EMT model.

        A new model invalidates any derived equivalent, which the next EMT
        problem rebuilds from the shunt data.

        :param val: EMT symbolic block.
        :return: None.
        """
        if isinstance(val, Block):
            self._emt_model = val
            self._emt_equivalent_model = None
        else:
            raise ValueError(f"EMT model cannot accept {val}")

    def set_emt_equivalent_model(self, model: Block | None) -> None:
        """
        Store the constant-impedance EMT model derived by an EMT problem.

        :param model: Derived EMT block, or ``None`` when the problem keeps the
            template or user model for this shunt.
        :return: None.
        """
        self._emt_equivalent_model = model

    def get_snapshot_value(self, prop: GCProp) -> Any:
        """
        Return the stored value of one registered property.

        The persisted EMT model is always the template or user model: the
        derived constant-impedance block is rebuilt from the shunt data and
        must not be saved as a second source of truth.

        :param prop: Registered property.
        :return: Stored value.
        """
        if prop.name == 'emt_model':
            return self._emt_model
        else:
            return InjectionParent.get_snapshot_value(self, prop)

    def _build_3_phase_ysh_from_sequence(self) -> AdmittanceMatrix:
        """
        Compute the 3-phase shunt admittance matrix from sequence parameters without mutating self.

        :return: AdmittanceMatrix
        """
        ysh_mat: AdmittanceMatrix = AdmittanceMatrix(size=4)

        y1: complex = self.G + 1j * self.B
        y0: complex = self.G0 + 1j * self.B0

        diag: complex = (2.0 * y1 + y0) / 3.0
        off_diag: complex = (y0 - y1) / 3.0

        yabc: np.ndarray = np.full((4, 4), off_diag)
        np.fill_diagonal(yabc, diag)

        ysh_mat.values = yabc
        ysh_mat.phA = True
        ysh_mat.phB = True
        ysh_mat.phC = True
        return ysh_mat

    def fill_3_phase_from_sequence(self) -> None:
        """
        Fill the admittance
        :return:
        """
        self.ysh = self._build_3_phase_ysh_from_sequence()

    # Scalar property accessors coerce assignments to the declared schema types.

    @property
    def G(self) -> float:
        """
        Get ``G``.

        :return: float
        """
        return self._G

    @G.setter
    def G(self, val: float) -> None:
        """
        Set ``G``.

        :param val: Value to assign.
        :return: None
        """
        self._G = float(val)

    @property
    def G0(self) -> float:
        """
        Get ``G0``.

        :return: float
        """
        return self._G0

    @G0.setter
    def G0(self, val: float) -> None:
        """
        Set ``G0``.

        :param val: Value to assign.
        :return: None
        """
        self._G0 = float(val)

    @property
    def Ga(self) -> float:
        """
        Get ``Ga``.

        :return: float
        """
        return self._Ga

    @Ga.setter
    def Ga(self, val: float) -> None:
        """
        Set ``Ga``.

        :param val: Value to assign.
        :return: None
        """
        self._Ga = float(val)

    @property
    def Gb(self) -> float:
        """
        Get ``Gb``.

        :return: float
        """
        return self._Gb

    @Gb.setter
    def Gb(self, val: float) -> None:
        """
        Set ``Gb``.

        :param val: Value to assign.
        :return: None
        """
        self._Gb = float(val)

    @property
    def Gc(self) -> float:
        """
        Get ``Gc``.

        :return: float
        """
        return self._Gc

    @Gc.setter
    def Gc(self, val: float) -> None:
        """
        Set ``Gc``.

        :param val: Value to assign.
        :return: None
        """
        self._Gc = float(val)

    @property
    def B(self) -> float:
        """
        Get ``B``.

        :return: float
        """
        return self._B

    @B.setter
    def B(self, val: float) -> None:
        """
        Set ``B``.

        :param val: Value to assign.
        :return: None
        """
        self._B = float(val)

    @property
    def B0(self) -> float:
        """
        Get ``B0``.

        :return: float
        """
        return self._B0

    @B0.setter
    def B0(self, val: float) -> None:
        """
        Set ``B0``.

        :param val: Value to assign.
        :return: None
        """
        self._B0 = float(val)

    @property
    def Ba(self) -> float:
        """
        Get ``Ba``.

        :return: float
        """
        return self._Ba

    @Ba.setter
    def Ba(self, val: float) -> None:
        """
        Set ``Ba``.

        :param val: Value to assign.
        :return: None
        """
        self._Ba = float(val)

    @property
    def Bb(self) -> float:
        """
        Get ``Bb``.

        :return: float
        """
        return self._Bb

    @Bb.setter
    def Bb(self, val: float) -> None:
        """
        Set ``Bb``.

        :param val: Value to assign.
        :return: None
        """
        self._Bb = float(val)

    @property
    def Bc(self) -> float:
        """
        Get ``Bc``.

        :return: float
        """
        return self._Bc

    @Bc.setter
    def Bc(self, val: float) -> None:
        """
        Set ``Bc``.

        :param val: Value to assign.
        :return: None
        """
        self._Bc = float(val)
