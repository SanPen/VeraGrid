# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Tuple

from VeraGridEngine.enumerations import (DeviceType, BuildStatus, PrpCat, ShuntConnectionType, ShuntFilterInput,
                                         ShuntFilterLayout)
from VeraGridEngine.Devices.Parents.shunt_parent import ShuntParent
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Utils.Symbolic.block import Block, Var, Const, VarPowerFlowReferenceType


class Shunt(ShuntParent):
    """
    Fixed shunt, optionally described by an ElmShnt-like filter layout.

    Without a layout (``NoLayout``, the default) the directly entered G/B
    govern every analysis. With a layout, the branch elements come from the
    design data (``filter_Q`` at Unom, tuning order ``filter_nres`` and
    quality factor ``filter_quality`` at fnom) or from the layout data
    (``filter_R``, ``filter_X``, ``filter_B`` at fnom), plus ``filter_Rp``.
    G/B (totals and per phase) are then derived at fnom from that network and
    are read-only: the stored values are kept and come back when the layout
    returns to ``NoLayout``.
    """
    __slots__ = (
        "g", "b",
        "filter_layout",
        "filter_input",
        "filter_Q",
        "filter_nres",
        "filter_quality",
        "filter_R",
        "filter_X",
        "filter_B",
        "filter_Rp",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(prop_name='filter_layout', units='', tpe=ShuntFilterLayout,
               definition='Filter layout of each branch, like PowerFactory ElmShnt. None uses G/B; '
                          'any other layout derives G/B at fnom from the layout network.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_input', units='', tpe=ShuntFilterInput,
               definition='Filter sizing: Design (Q, tuning order, quality factor) or Layout (R, X, B).',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_Q', units='MVAr', tpe=float,
               definition='Design: rated reactive power magnitude of the three phases at the bus Vnom '
                          '(R-L absorbs it; C and R-L-C supply it at fnom).',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_nres', units='', tpe=float,
               definition='Design: tuning order fres/fnom of the R-L-C layouts (must exceed 1).',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_quality', units='', tpe=float,
               definition='Design: quality factor X/R of the reactor at fnom (0 gives R = 0).',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_R', units='Ohm', tpe=float,
               definition='Layout: series resistance of each branch.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_X', units='Ohm', tpe=float,
               definition='Layout: inductive reactance of each branch at fnom.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_B', units='uS', tpe=float,
               definition='Layout: capacitive susceptance of each branch at fnom.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='filter_Rp', units='Ohm', tpe=float,
               definition='R-L-C-Rp: resistance in parallel with the R-L part of each branch (0 = not considered).',
               cat=[PrpCat.PF, PrpCat.EMT]),
    )

    def __init__(self, name='shunt', idtag=None, code='',
                 G=0.0, B=0.0, active=True,
                 G1=0.0, G2=0.0, G3=0.0, B1=0.0, B2=0.0, B3=0.0,
                 mttf=0.0, mttr=0.0,
                 G0=0, B0=0,
                 capex=0, opex=0, build_status: BuildStatus = BuildStatus.Commissioned):
        """
        Fixed shunt, not controllable

        :param name: Name of the device
        :param idtag: unique id of the device (if None or "" a new one is generated)
        :param code: secondary code for compatibility
        :param active:active state
        :param G: positive conductance (MW @ v=1 p.u.)
        :param G1: phase 1 conductance (MW @ v=1 p.u.)
        :param G2: phase 2 conductance (MW @ v=1 p.u.)
        :param G3: phase 3 conductance (MW @ v=1 p.u.)
        :param B: positive conductance (MVAr @ v=1 p.u.)
        :param B1: phase 1 conductance (MVAr @ v=1 p.u.)
        :param B2: phase 2 conductance (MVAr @ v=1 p.u.)
        :param B3: phase 3 conductance (MVAr @ v=1 p.u.)
        :param G0: zero-sequence conductance (MW @ v=1 p.u.)
        :param B0: zero-sequence conductance (MVAr @ v=1 p.u.)
        :param mttf: mean time to failure (h)
        :param mttr: mean time to recovery (h)
        :param capex: capital expenditures (investment cost)
        :param opex: operational expenditures (maintenance cost)
        :param build_status: BuildStatus
        """
        # The filter data is declared first because the G/B accessors of this
        # class read the layout while the parent initializes the stored values.
        self.filter_layout: ShuntFilterLayout = ShuntFilterLayout.NoLayout
        self.filter_input: ShuntFilterInput = ShuntFilterInput.Design
        self.filter_Q: float = 0.0
        self.filter_nres: float = 0.0
        self.filter_quality: float = 0.0
        self.filter_R: float = 0.0
        self.filter_X: float = 0.0
        self.filter_B: float = 0.0
        self.filter_Rp: float = 0.0

        ShuntParent.__init__(self,
                             name=name,
                             idtag=idtag,
                             code=code,
                             bus=None,
                             active=active,
                             G=G,
                             G1=G1,
                             G2=G2,
                             G3=G3,
                             B=B,
                             B1=B1,
                             B2=B2,
                             B3=B3,
                             G0=G0,
                             B0=B0,
                             Cost=0.0,
                             mttf=mttf,
                             mttr=mttr,
                             capex=capex,
                             opex=opex,
                             build_status=build_status,
                             device_type=DeviceType.ShuntDevice)

    def get_filter_branch_voltage_squared(self) -> float:
        """
        Return the squared nominal voltage across one filter branch.

        A star branch sees the phase voltage ``Vnom/sqrt(3)`` and a delta branch
        the line voltage ``Vnom`` of the bus, so the three-phase power of the
        filter is three times the branch power at this voltage.

        :return: Squared branch voltage in kV^2 (0 without a bus).
        """
        if self.bus is None:
            return 0.0
        else:
            vnom: float = float(self.bus.Vnom)
            if self.conn == ShuntConnectionType.Delta:
                return vnom * vnom
            else:
                return vnom * vnom / 3.0

    def get_filter_elements(self) -> Tuple[float, float, float, float]:
        """
        Return the elements of one filter branch from the selected input data.

        Design data follows PowerFactory ElmShnt r1031 with one third of
        ``filter_Q`` per branch at the nominal branch voltage ``Vb``:

        * R-L: ``X = Vb^2/(Q/3)``; C: ``B = (Q/3)/Vb^2``;
        * R-L-C(-Rp): ``Qcap = Q (1 - 1/n^2)``, ``Qrea = Q (n^2 - 1)``,
          ``X = Vb^2/(Qrea/3)``, ``B = (Qcap/3)/Vb^2``, which resonates at
          ``fres = n fnom``;
        * ``R = X/q``, with ``q = 0`` giving ``R = 0``.

        For a delta this is the ElmShnt 3PH-D row ``X = 3 Un^2/Qrea`` and
        ``B = Qcap/(3 Un^2)``. A non-positive Q, or ``n <= 1`` for an R-L-C,
        leaves the branch open. Layout data is used directly, except that a
        non-positive X or B means no inductor or capacitor (so a C or R-L-C
        without a positive B is open). Elements that the layout does not
        contain are returned as zero, and ``Rp`` only for the R-L-C-Rp layout.

        :return: ``(R in ohm, X in ohm at fnom, B in S at fnom, Rp in ohm)``.
        """
        resistance: float = 0.0
        reactance: float = 0.0
        susceptance: float = 0.0
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            pass
        elif self.filter_input == ShuntFilterInput.Layout:
            # Direct layout values; the layout selects which ones exist, and a
            # non-positive X or B is no inductor or capacitor at all.
            if self.filter_layout != ShuntFilterLayout.C:
                resistance = self.filter_R
                if self.filter_X > 0.0:
                    reactance = self.filter_X
                else:
                    pass
            else:
                pass
            if self.filter_layout != ShuntFilterLayout.RL and self.filter_B > 0.0:
                susceptance = self.filter_B * 1.0e-6
            else:
                pass
        else:
            # Design: split the rated power over the reactor and the capacitor.
            branch_q: float = self.filter_Q / 3.0
            reactor_q: float
            capacitor_q: float
            if self.filter_layout == ShuntFilterLayout.RL:
                reactor_q = branch_q
                capacitor_q = 0.0
            elif self.filter_layout == ShuntFilterLayout.C:
                reactor_q = 0.0
                capacitor_q = branch_q
            elif self.filter_nres > 1.0:
                order_squared: float = self.filter_nres * self.filter_nres
                capacitor_q = branch_q * (1.0 - 1.0 / order_squared)
                reactor_q = branch_q * (order_squared - 1.0)
            else:
                # No capacitive tuned filter exists at or below fnom (the
                # default n = 0 included).
                reactor_q = 0.0
                capacitor_q = 0.0

            voltage_squared: float = self.get_filter_branch_voltage_squared()
            if reactor_q > 0.0 and voltage_squared > 0.0:
                reactance = voltage_squared / reactor_q
            else:
                pass
            if capacitor_q > 0.0 and voltage_squared > 0.0:
                susceptance = capacitor_q / voltage_squared
            else:
                pass
            if self.filter_quality > 0.0:
                resistance = reactance / self.filter_quality
            else:
                pass

        if self.filter_layout == ShuntFilterLayout.RLCRp:
            parallel_resistance: float = self.filter_Rp
        else:
            parallel_resistance = 0.0
        return resistance, reactance, susceptance, parallel_resistance

    def get_filter_admittance(self, harmonic: float) -> complex:
        """
        Return the admittance of one filter branch at ``harmonic * fnom``.

        R-L is ``R + j h X``; C is ``j h B``; R-L-C adds ``-j/(h B)`` in series;
        R-L-C-Rp places ``Rp`` (when positive) in parallel with the R-L part
        before the capacitor. An open branch (no capacitor in an R-L-C, no
        layout, or a zero series impedance that cannot be represented) gives
        zero.

        :param harmonic: Frequency over the nominal frequency.
        :return: Complex admittance in S (B > 0 capacitive).
        """
        resistance: float
        reactance: float
        susceptance: float
        parallel_resistance: float
        resistance, reactance, susceptance, parallel_resistance = self.get_filter_elements()
        admittance: complex = complex(0.0, 0.0)
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            pass
        elif self.filter_layout == ShuntFilterLayout.C:
            admittance = complex(0.0, harmonic * susceptance)
        else:
            # R-L part, optionally damped by Rp.
            impedance: complex = complex(resistance, harmonic * reactance)
            if self.filter_layout == ShuntFilterLayout.RLCRp and parallel_resistance > 0.0:
                impedance = parallel_resistance * impedance / (parallel_resistance + impedance)
            else:
                pass
            branch_closed: bool = True
            if self.filter_layout == ShuntFilterLayout.RL:
                pass
            elif susceptance > 0.0:
                impedance = impedance - 1j / (harmonic * susceptance)
            else:
                branch_closed = False
            if branch_closed and impedance != 0.0:
                admittance = 1.0 / impedance
            else:
                pass
        return admittance

    def get_filter_phase_admittance(self) -> complex:
        """
        Return the derived per-phase G + jB of the filter at fnom.

        This is the branch power at its nominal voltage, in MW/MVAr (or kW/kvar
        with ``use_kw``), the unit of the stored G/B; the total is three times
        this value.

        :return: Per-phase admittance power.
        """
        unit_scale: float = 1000.0 if self.use_kw else 1.0
        return self.get_filter_admittance(1.0) * self.get_filter_branch_voltage_squared() * unit_scale

    def is_property_editable(self, prop: GCProp) -> bool:
        """
        Return whether one property is an active input of this shunt.

        G/B are derived while a layout is set; the design or layout data is
        editable only when it sizes the selected layout, and Rp only for the
        R-L-C-Rp layout.

        :param prop: Registered property.
        :return: Editability in the GUI.
        """
        has_layout: bool = self.filter_layout != ShuntFilterLayout.NoLayout
        if prop.name in ('G', 'B', 'Ga', 'Gb', 'Gc', 'Ba', 'Bb', 'Bc'):
            return not has_layout
        elif prop.name in ('filter_Q', 'filter_nres', 'filter_quality'):
            return has_layout and self.filter_input == ShuntFilterInput.Design
        elif prop.name in ('filter_R', 'filter_X', 'filter_B'):
            return has_layout and self.filter_input == ShuntFilterInput.Layout
        elif prop.name == 'filter_Rp':
            return self.filter_layout == ShuntFilterLayout.RLCRp
        else:
            return ShuntParent.is_property_editable(self, prop)

    def set_value(self, prop: GCProp, t_idx: int | None, scn_idx: int, value: Any) -> None:
        """
        Apply an interactive edit, rejecting an editable property that is not an active input.

        Snapshot setters used by file loading bypass this check, so the stored
        values are restored independently of the property order.

        :param prop: Registered property.
        :param t_idx: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :param value: New value.
        :return: None.
        :raises ValueError: If the property is derived from the filter layout or not used by it.
        """
        if prop.editable and not self.is_property_editable(prop):
            raise ValueError(f'{prop.name} is not an active input')
        else:
            ShuntParent.set_value(self, prop, t_idx, scn_idx, value)

    def get_snapshot_value(self, prop: GCProp) -> Any:
        """
        Return the stored value of one registered property for persistence.

        The stored G/B are saved, not the values derived from the layout: the
        layout fields carry the filter, and the stored G/B come back when the
        layout returns to None after reopening.

        :param prop: Registered property.
        :return: Stored value.
        """
        if prop.name == 'G':
            return self._G
        elif prop.name == 'B':
            return self._B
        elif prop.name == 'Ga':
            return self._Ga
        elif prop.name == 'Gb':
            return self._Gb
        elif prop.name == 'Gc':
            return self._Gc
        elif prop.name == 'Ba':
            return self._Ba
        elif prop.name == 'Bb':
            return self._Bb
        elif prop.name == 'Bc':
            return self._Bc
        else:
            return ShuntParent.get_snapshot_value(self, prop)

    def copy(self, forced_new_idtag: bool = False) -> Shunt:
        """
        Copy this shunt, keeping the stored G/B rather than the layout-derived ones.

        The generic copy reads every property through its getter, which returns
        the derived G/B while a layout is set; the stored values are restored
        on the copy through the persistence snapshot.

        :param forced_new_idtag: Give the copy a new idtag.
        :return: Copied shunt.
        """
        new_obj: Shunt = ShuntParent.copy(self, forced_new_idtag=forced_new_idtag)
        name: str
        for name in ('G', 'B', 'Ga', 'Gb', 'Gc', 'Ba', 'Bb', 'Bc'):
            new_obj.set_snapshot_value(name, self.get_snapshot_value(self.registered_properties[name]))
        return new_obj

    # G/B accessors: the layout governs them when set; otherwise the stored values.

    @property
    def G(self) -> float:
        """
        Get ``G``: stored, or three times the derived phase conductance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._G
        else:
            return 3.0 * self.get_filter_phase_admittance().real

    @G.setter
    def G(self, val: float) -> None:
        """
        Store ``G``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._G = float(val)

    @property
    def B(self) -> float:
        """
        Get ``B``: stored, or three times the derived phase susceptance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._B
        else:
            return 3.0 * self.get_filter_phase_admittance().imag

    @B.setter
    def B(self, val: float) -> None:
        """
        Store ``B``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._B = float(val)

    @property
    def Ga(self) -> float:
        """
        Get ``Ga``: stored, or the derived phase conductance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._Ga
        else:
            return self.get_filter_phase_admittance().real

    @Ga.setter
    def Ga(self, val: float) -> None:
        """
        Store ``Ga``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._Ga = float(val)

    @property
    def Gb(self) -> float:
        """
        Get ``Gb``: stored, or the derived phase conductance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._Gb
        else:
            return self.get_filter_phase_admittance().real

    @Gb.setter
    def Gb(self, val: float) -> None:
        """
        Store ``Gb``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._Gb = float(val)

    @property
    def Gc(self) -> float:
        """
        Get ``Gc``: stored, or the derived phase conductance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._Gc
        else:
            return self.get_filter_phase_admittance().real

    @Gc.setter
    def Gc(self, val: float) -> None:
        """
        Store ``Gc``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._Gc = float(val)

    @property
    def Ba(self) -> float:
        """
        Get ``Ba``: stored, or the derived phase susceptance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._Ba
        else:
            return self.get_filter_phase_admittance().imag

    @Ba.setter
    def Ba(self, val: float) -> None:
        """
        Store ``Ba``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._Ba = float(val)

    @property
    def Bb(self) -> float:
        """
        Get ``Bb``: stored, or the derived phase susceptance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._Bb
        else:
            return self.get_filter_phase_admittance().imag

    @Bb.setter
    def Bb(self, val: float) -> None:
        """
        Store ``Bb``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._Bb = float(val)

    @property
    def Bc(self) -> float:
        """
        Get ``Bc``: stored, or the derived phase susceptance with a layout.

        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return self._Bc
        else:
            return self.get_filter_phase_admittance().imag

    @Bc.setter
    def Bc(self, val: float) -> None:
        """
        Store ``Bc``; it is used again when the layout returns to None.

        :param val: Value to assign.
        :return: None
        """
        self._Bc = float(val)

    # Time-dependent accessors: with a layout the derived value holds at every
    # time step, because the layout data has no profiles.

    def get_G_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``G`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_G_at(self, t, scn_idx)
        else:
            return self.G

    def get_B_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``B`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_B_at(self, t, scn_idx)
        else:
            return self.B

    def get_Ga_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``Ga`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_Ga_at(self, t, scn_idx)
        else:
            return self.Ga

    def get_Gb_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``Gb`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_Gb_at(self, t, scn_idx)
        else:
            return self.Gb

    def get_Gc_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``Gc`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_Gc_at(self, t, scn_idx)
        else:
            return self.Gc

    def get_Ba_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``Ba`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_Ba_at(self, t, scn_idx)
        else:
            return self.Ba

    def get_Bb_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``Bb`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_Bb_at(self, t, scn_idx)
        else:
            return self.Bb

    def get_Bc_at(self, t: int | None, scn_idx: int) -> float:
        """
        Return ``Bc`` at one time step: the profile value, or the derived value with a layout.

        :param t: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :return: float
        """
        if self.filter_layout == ShuntFilterLayout.NoLayout:
            return ShuntParent.get_Bc_at(self, t, scn_idx)
        else:
            return self.Bc
