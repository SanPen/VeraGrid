# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import numpy as np
from typing import Any, Tuple
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import (BuildStatus, DeviceType, PrpCat, SeriesLayout, SeriesLayoutInput,
                                         EmtImpedanceEquivalent)
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Utils.Symbolic.block import Block

# Sequence impedances at or below this magnitude are not explicit data, so a
# layout gives them its positive-sequence value (the PF3 compiler uses the same
# threshold to let Z0/Z2 inherit Z1).
EXPLICIT_SEQUENCE_IMPEDANCE: float = 1e-10

# Names of the stored impedances that a layout governs, saved and copied as
# stored data rather than through their layout-aware getters.
STORED_IMPEDANCE_NAMES: Tuple[str, ...] = ('R', 'X', 'R0', 'X0', 'R2', 'X2')


class SeriesReactance(BranchParent):
    __slots__ = (
        '_tolerance',
        '_r_fault',
        '_x_fault',
        '_fault_pos',
        '_R',
        '_X',
        '_R0',
        '_X0',
        '_R2',
        '_X2',
        '_layout',
        '_layout_input',
        '_layout_R_ohm',
        '_layout_L_mH',
        '_layout_C_uF',
        '_rated_Sn',
        '_rated_uk',
        '_rated_Pcu',
        '_rated_Q',
        '_rated_Ur',
        '_layout_R',
        '_layout_X',
        '_layout_XC',
        '_emt_equivalent',
        '_emt_equivalent_model',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='R',
            units='p.u.',
            tpe=float,
            definition='Total positive sequence resistance.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='X',
            units='p.u.',
            tpe=float,
            definition='Total positive sequence reactance.',
            cat=[PrpCat.PF],
        ),
        GCProp(
            prop_name='R0',
            units='p.u.',
            tpe=float,
            definition='Total zero sequence resistance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='X0',
            units='p.u.',
            tpe=float,
            definition='Total zero sequence reactance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='R2',
            units='p.u.',
            tpe=float,
            definition='Total negative sequence resistance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='X2',
            units='p.u.',
            tpe=float,
            definition='Total negative sequence reactance.',
            cat=[PrpCat.SC, PrpCat.PF3],
        ),
        GCProp(
            prop_name='tolerance',
            units='%',
            tpe=float,
            definition='Tolerance expected for the impedance values % is expected '
                                 'for transformers0% for lines.',
            cat=[PrpCat.PF],
        ),
        GCProp(prop_name='layout', units='', tpe=SeriesLayout,
               definition='Series element layout, like PowerFactory ElmSind (R-L) and ElmScap (C). None uses '
                          'R/X; any other layout materializes R/X at the grid fBase and Sbase on the from-bus '
                          'Vnom base.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='layout_input', units='', tpe=SeriesLayoutInput,
               definition='Layout sizing: Physical (R, L, C) or Rated (reactor Sn, uk, Pcu; capacitor Q at Ur).',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='layout_R_ohm', units='Ohm', tpe=float,
               definition='Physical: series resistance of the reactor. A negative value is taken as zero.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='layout_L_mH', units='mH', tpe=float,
               definition='Physical: series inductance. A non-positive value means no inductor.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='layout_C_uF', units='uF', tpe=float,
               definition='Physical: series capacitance. A non-positive value means no capacitor.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='rated_Sn', units='MVA', tpe=float,
               definition='Rated: reactor rated power (ElmSind Sn). A non-positive value means no reactor.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='rated_uk', units='%', tpe=float,
               definition='Rated: reactor short-circuit voltage (ElmSind uk). A non-positive value means no '
                          'reactor.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='rated_Pcu', units='kW', tpe=float,
               definition='Rated: reactor copper losses at rated current (ElmSind Pcu).',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='rated_Q', units='MVAr', tpe=float,
               definition='Rated: capacitor reactive power at Ur (ElmScap Qcap). A non-positive value means no '
                          'capacitor.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='rated_Ur', units='kV', tpe=float,
               definition='Rated: rated voltage of the reactor and capacitor ratings.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='layout_R', units='p.u.', tpe=float, editable=False,
               definition='Total resistance materialized from the layout on Sbase and the from-bus Vnom.',
               cat=[PrpCat.PF]),
        GCProp(prop_name='layout_X', units='p.u.', tpe=float, editable=False,
               definition='Total reactance at fBase materialized from the layout on Sbase and the from-bus '
                          'Vnom.',
               cat=[PrpCat.PF]),
        GCProp(prop_name='layout_XC', units='p.u.', tpe=float, editable=False,
               definition='Capacitor reactance at fBase materialized with layout_X; the inductor reactance is '
                          'layout_X + layout_XC. EMT splits L and C with it.',
               cat=[PrpCat.PF, PrpCat.EMT]),
        GCProp(prop_name='emt_equivalent', units='', tpe=EmtImpedanceEquivalent,
               definition='EMT model source. Template uses the assigned EMT template. Constant Z derives the '
                          'per-phase series network from the layout, or R-L (X>0) / R-C (X<0) from R/X without '
                          'layout, at every EMT run.',
               cat=[PrpCat.EMT]),
    )

    def __init__(self,
                 bus_from: Bus = None,
                 bus_to: Bus = None,
                 name='SeriesReactance',
                 idtag=None, code='',
                 r=1e-20, x=1e-5,
                 design_rate: float = 9999.0,
                 rate=9999.0,
                 active=True,
                 tolerance=0,
                 cost=100.0,
                 mttf=0, mttr=0,
                 r_fault=0.0,
                 x_fault=0.0,
                 fault_pos=0.5,
                 temp_base=20,
                 temp_oper=20,
                 alpha=0.00330,
                 contingency_factor=1.0,
                 protection_rating_factor: float = 1.4,
                 contingency_enabled=True,
                 monitor_loading=True,
                 r0=1e-20, x0=1e-20,
                 r2=1e-20, x2=1e-20,
                 capex=0,
                 opex=0,
                 build_status: BuildStatus = BuildStatus.Commissioned):
        """
        AC current Line
        :param bus_from: "From" :ref:`bus<Bus>` object
        :param bus_to: "To" :ref:`bus<Bus>` object
        :param name: Name of the branch
        :param idtag: UUID code
        :param code: secondary ID
        :param r: Branch resistance in per unit
        :param x: Branch reactance in per unit
        :param design_rate: Design rate (MVA)
        :param rate: Branch rate in MVA
        :param active: Is the branch active?
        :param tolerance: Tolerance specified for the branch impedance in %
        :param cost: overload cost
        :param mttf: Mean time to failure in hours
        :param mttr: Mean time to recovery in hours
        :param r_fault: Mid-line fault resistance in per unit (SC only)
        :param x_fault: Mid-line fault reactance in per unit (SC only)
        :param fault_pos: Mid-line fault position in per unit (0.0 = `bus_from`, 0.5 = middle, 1.0 = `bus_to`)
        :param temp_base: Base temperature at which `r` is measured in °C
        :param temp_oper: Operating temperature in °C
        :param alpha: Thermal constant of the material in °C
        :param contingency_factor: Rating factor in case of contingency
        :param protection_rating_factor: Rating factor before the protections tripping
        :param contingency_enabled: enabled for contingencies (Legacy)
        :param monitor_loading: monitor the loading (used in OPF)
        :param r0: zero-sequence resistence (p.u.)
        :param x0: zero-sequence reactance (p.u.)
        :param r2: negative-sequence resistence (p.u.)
        :param x2: negative-sequence reactance (p.u.)
        :param capex: Cost of investment (e/MW)
        :param opex: Cost of operation (e/MWh)
        :param build_status: build status (now time)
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
                              temp_base=temp_base,
                              temp_oper=temp_oper,
                              alpha=alpha,
                              device_type=DeviceType.SeriesReactanceDevice)

        # line impedance tolerance
        self.tolerance = tolerance

        # short circuit impedance
        self.r_fault = r_fault
        self.x_fault = x_fault
        self.fault_pos = fault_pos

        # total impedance and admittance in p.u.
        self.R = r
        self.X = x

        self.R0 = r0
        self.X0 = x0

        self.R2 = r2
        self.X2 = x2

        # Series element layout: None keeps the directly entered R/X above.
        self._layout: SeriesLayout = SeriesLayout.NoLayout
        self._layout_input: SeriesLayoutInput = SeriesLayoutInput.Physical
        self._layout_R_ohm: float = 0.0
        self._layout_L_mH: float = 0.0
        self._layout_C_uF: float = 0.0
        self._rated_Sn: float = 0.0
        self._rated_uk: float = 0.0
        self._rated_Pcu: float = 0.0
        self._rated_Q: float = 0.0
        self._rated_Ur: float = 0.0

        # Totals materialized by apply_layout. None means not materialized (never
        # applied, invalidated by a layout input edit, or an invalid layout): the
        # R/X getters then fall back to the stored values, never to a zero branch.
        self._layout_R: float | None = None
        self._layout_X: float | None = None
        self._layout_XC: float | None = None

        # EMT model source and the constant-impedance model derived by an EMT problem.
        self._emt_equivalent: EmtImpedanceEquivalent = EmtImpedanceEquivalent.Template
        self._emt_equivalent_model: Block | None = None

    def invalidate_layout(self) -> None:
        """
        Discard the materialized layout totals after a layout input changed.

        Until ``apply_layout`` runs again the R/X getters return the stored
        values, so a pending edit never leaves a zero-impedance branch.

        :return: None.
        """
        self._layout_R = None
        self._layout_X = None
        self._layout_XC = None

    def is_layout_applied(self) -> bool:
        """
        Return whether a layout is set and its totals are materialized.

        :return: True when every R/X consumer reads the materialized layout totals.
        """
        return (self._layout != SeriesLayout.NoLayout and self._layout_R is not None
                and self._layout_X is not None and self._layout_XC is not None)

    def is_sequence_balanced(self) -> bool:
        """
        Return whether the effective Z0 and Z2 equal Z1, as the PF3 compiler stamps them.

        The PF3 compiler lets a sequence impedance at or below
        ``EXPLICIT_SEQUENCE_IMPEDANCE`` inherit Z1 and stamps the phase
        admittance from Z0, Z1 and Z2 through Fortescue. Only when both
        effective Z0 and Z2 equal Z1 is that matrix diagonal, so a per-phase
        series network reproduces it.

        :return: True when the effective Z0 and Z2 equal Z1.
        """
        positive: complex = complex(self.R, self.X)
        zero: complex = complex(self.R0, self.X0)
        negative: complex = complex(self.R2, self.X2)
        if abs(zero) <= EXPLICIT_SEQUENCE_IMPEDANCE:
            zero = positive
        else:
            pass
        if abs(negative) <= EXPLICIT_SEQUENCE_IMPEDANCE:
            negative = positive
        else:
            pass
        return (abs(zero - positive) <= EXPLICIT_SEQUENCE_IMPEDANCE
                and abs(negative - positive) <= EXPLICIT_SEQUENCE_IMPEDANCE)

    def get_layout_elements(self, fbase: float, logger: Logger) -> Tuple[float, float, float]:
        """
        Return the series elements of the layout in ohm at one frequency.

        Physical data gives ``R``, ``X_L = w L`` and ``X_C = 1/(w C)``. Rated
        data follows PowerFactory ElmSind for the reactor,
        ``Zk = uk/100 Ur^2/Sn``, ``R = Pcu/1000 Ur^2/Sn^2`` and
        ``X_L = sqrt(Zk^2 - R^2)``, and ElmScap for the capacitor,
        ``X_C = Ur^2/Q``. A non-positive L, C, Sn, uk or Q means that element
        is absent (bypassed); a negative R is taken as zero. Elements that the
        layout does not contain are returned as zero. A rated reactor whose
        copper losses give ``R > Zk`` keeps only ``R``, with a warning.

        :param fbase: Frequency in Hz at which the reactances are evaluated.
        :param logger: Logger receiving the rated-reactor clamp warning.
        :return: ``(R, X_L, X_C)`` in ohm.
        """
        resistance: float = 0.0
        inductive: float = 0.0
        capacitive: float = 0.0
        has_reactor: bool = self.layout in (SeriesLayout.RL, SeriesLayout.RLC)
        has_capacitor: bool = self.layout in (SeriesLayout.C, SeriesLayout.RLC)
        omega: float = 2.0 * np.pi * fbase
        if self.layout_input == SeriesLayoutInput.Physical:
            # Direct elements: the layout selects which exist.
            if has_reactor:
                resistance = max(self.layout_R_ohm, 0.0)
                if self.layout_L_mH > 0.0:
                    inductive = omega * self.layout_L_mH * 1.0e-3
                else:
                    pass
            else:
                pass
            if has_capacitor and self.layout_C_uF > 0.0 and omega > 0.0:
                capacitive = 1.0 / (omega * self.layout_C_uF * 1.0e-6)
            else:
                pass
        else:
            # Rated data at the rated voltage Ur, which fixes the ohmic values.
            voltage_squared: float = self.rated_Ur * self.rated_Ur
            if has_reactor and self.rated_Sn > 0.0 and self.rated_uk > 0.0:
                short_circuit: float = self.rated_uk / 100.0 * voltage_squared / self.rated_Sn
                resistance = max(self.rated_Pcu, 0.0) / 1000.0 * voltage_squared / (self.rated_Sn * self.rated_Sn)
                if resistance > short_circuit:
                    # Losses above the short-circuit impedance: no reactance is left.
                    logger.add_warning("Series reactor Pcu gives R above Zk; the reactor reactance is clamped to zero",
                                       self.name, resistance, short_circuit)
                else:
                    pass
                inductive = float(np.sqrt(max(short_circuit * short_circuit - resistance * resistance, 0.0)))
            else:
                pass
            if has_capacitor and self.rated_Q > 0.0:
                capacitive = voltage_squared / self.rated_Q
            else:
                pass
        return resistance, inductive, capacitive

    def apply_layout(self, Sbase: float, fbase: float, logger: Logger) -> None:
        """
        Materialize the layout into the total R/X, like ``Line.apply_template``.

        The layout ohms are evaluated at the grid base frequency and put in pu
        on ``Zbase = Vnom_from^2 / Sbase``. The stored R/X are not touched, so
        they come back when the layout returns to None. Without a layout this
        does nothing. Missing bases or a layout without any element leave the
        layout not materialized, with a warning, so R/X keep the stored values.

        :param Sbase: System base power in MVA.
        :param fbase: System base frequency in Hz.
        :param logger: Logger receiving the invalid-input warnings.
        :return: None.
        """
        if self.layout == SeriesLayout.NoLayout:
            pass
        elif self.bus_from is None or self.bus_from.Vnom <= 0.0 or Sbase <= 0.0:
            # Without a voltage base the ohms cannot be put in pu.
            self.invalidate_layout()
            logger.add_warning("Series reactance layout needs a from-bus Vnom and Sbase; R/X keep the stored values",
                               self.name, Sbase)
        else:
            resistance: float
            inductive: float
            capacitive: float
            resistance, inductive, capacitive = self.get_layout_elements(fbase, logger)
            if resistance == 0.0 and inductive == 0.0 and capacitive == 0.0:
                # Every element bypassed: a zero-impedance branch would be singular.
                self.invalidate_layout()
                logger.add_warning("Series reactance layout has no series element; R/X keep the stored values",
                                   self.name, self.layout.value)
            else:
                impedance_base: float = self.bus_from.Vnom * self.bus_from.Vnom / Sbase
                self._layout_R = resistance / impedance_base
                self._layout_X = (inductive - capacitive) / impedance_base
                self._layout_XC = capacitive / impedance_base

    def is_property_editable(self, prop: GCProp) -> bool:
        """
        Return whether one property is an active input of this series reactance.

        R/X are derived while a layout is set. The physical or rated data is
        editable only for the elements of the selected layout and input, and
        the materialized R/X never.

        :param prop: Registered property.
        :return: Editability in the GUI.
        """
        has_layout: bool = self.layout != SeriesLayout.NoLayout
        has_reactor: bool = self.layout in (SeriesLayout.RL, SeriesLayout.RLC)
        has_capacitor: bool = self.layout in (SeriesLayout.C, SeriesLayout.RLC)
        is_physical: bool = self.layout_input == SeriesLayoutInput.Physical
        if prop.name in ('R', 'X'):
            return not has_layout
        elif prop.name in ('layout_R_ohm', 'layout_L_mH'):
            return has_reactor and is_physical
        elif prop.name == 'layout_C_uF':
            return has_capacitor and is_physical
        elif prop.name in ('rated_Sn', 'rated_uk', 'rated_Pcu'):
            return has_reactor and not is_physical
        elif prop.name == 'rated_Q':
            return has_capacitor and not is_physical
        elif prop.name == 'rated_Ur':
            return has_layout and not is_physical
        elif prop.name in ('layout_R', 'layout_X', 'layout_XC'):
            return False
        else:
            return BranchParent.is_property_editable(self, prop)

    def set_value(self, prop: GCProp, t_idx: int | None, scn_idx: int, value: Any) -> None:
        """
        Apply an interactive edit, rejecting a property that is not an active input.

        Snapshot setters used by file loading bypass this check, so the stored
        values are restored independently of the property order.

        :param prop: Registered property.
        :param t_idx: Time index, or ``None`` for the snapshot.
        :param scn_idx: Scenario index.
        :param value: New value.
        :return: None.
        :raises ValueError: If the property is derived from the layout or not used by it.
        """
        is_materialized: bool = prop.name in ('layout_R', 'layout_X', 'layout_XC')
        if (prop.editable or is_materialized) and not self.is_property_editable(prop):
            raise ValueError(f'{prop.name} is not an active input')
        else:
            BranchParent.set_value(self, prop, t_idx, scn_idx, value)

    def get_snapshot_value(self, prop: GCProp) -> Any:
        """
        Return the stored value of one registered property for persistence.

        The stored R/X and sequence impedances are saved, not the values that a
        layout governs: the layout fields and the materialized ``layout_R`` /
        ``layout_X`` carry the layout. The persisted EMT model is the template
        or user model, never the derived constant-impedance block.

        :param prop: Registered property.
        :return: Stored value.
        """
        if prop.name == 'R':
            return self._R
        elif prop.name == 'X':
            return self._X
        elif prop.name == 'R0':
            return self._R0
        elif prop.name == 'X0':
            return self._X0
        elif prop.name == 'R2':
            return self._R2
        elif prop.name == 'X2':
            return self._X2
        elif prop.name == 'emt_model':
            return self._emt_model
        else:
            return BranchParent.get_snapshot_value(self, prop)

    def copy(self, forced_new_idtag: bool = False) -> SeriesReactance:
        """
        Copy this series reactance, keeping the stored R/X rather than the layout ones.

        The generic copy reads every property through its getter, which returns
        the layout values and the derived EMT model; the stored values are
        restored on the copy through the persistence snapshot.

        :param forced_new_idtag: Give the copy a new idtag.
        :return: Copied series reactance.
        """
        new_obj: SeriesReactance = BranchParent.copy(self, forced_new_idtag=forced_new_idtag)
        name: str
        for name in STORED_IMPEDANCE_NAMES:
            new_obj.set_snapshot_value(name, self.get_snapshot_value(self.registered_properties[name]))
        if self._emt_equivalent_model is not None:
            # The generic copy took the derived block: copy the template or user model instead.
            new_obj.emt_model = self._emt_model.copy()
        else:
            pass
        return new_obj

    @property
    def emt_equivalent(self) -> EmtImpedanceEquivalent:
        """
        Return the EMT model source of this series reactance.

        :return: Selected EMT equivalent.
        """
        return self._emt_equivalent

    @emt_equivalent.setter
    def emt_equivalent(self, val: EmtImpedanceEquivalent) -> None:
        """
        Select the EMT model source of this series reactance.

        Returning to ``Template`` discards the derived model, so the template
        or user model becomes the EMT model again.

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
        Store the template or user EMT model, invalidating any derived equivalent.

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
            template or user model.
        :return: None.
        """
        self._emt_equivalent_model = model

    @property
    def R_corrected(self):
        """
        Returns a temperature corrected resistance based on a formula provided by:
        NFPA 70-2005, National Electrical Code, Table 8, footnote #2; and
        https://en.wikipedia.org/wiki/Electrical_resistivity_and_conductivity#Linear_approximation
        (version of 2019-01-03 at 15:20 EST).
        """
        return self.R * (1 + self.alpha * (self.temp_oper - self.temp_base))

    def change_base(self, Sbase_old, Sbase_new):
        """
        Change the impedance base
        :param Sbase_old: old base (MVA)
        :param Sbase_new: new base (MVA)
        """
        b = Sbase_new / Sbase_old

        # Scale the stored and the materialized values alike: pu impedances are
        # proportional to Sbase, so this equals reapplying the layout. Totals
        # not materialized stay pending for the next apply.
        self._R *= b
        self._X *= b
        if self.is_layout_applied():
            self._layout_R *= b
            self._layout_X *= b
            self._layout_XC *= b
        else:
            pass

    def get_weight(self) -> float:
        """
        Get a weight of this line for graph purposes
        the weight is the impedance module (sqrt(r^2 + x^2))
        :return: weight value
        """
        return np.sqrt(self.R * self.R + self.X * self.X)

    def fix_inconsistencies(self, logger: Logger):
        """
        Fix the inconsistencies
        :param logger:
        :return:
        """
        errors = False

        if self.R < 0.0:
            logger.add_warning("Corrected transformer R<0", self.name, self.R, -self.R)
            self.R = -self.R
            errors = True

        return errors

    def fill_design_properties(self, r_ohm, x_ohm, length, Imax, Sbase):
        """
        Fill R, X, B from not-in-per-unit parameters
        :param r_ohm: Resistance per km in OHM
        :param x_ohm: Reactance per km in OHM
        :param length: length in kn
        :param Imax: Maximum current in kA
        :param Sbase: Base power in MVA (take always 100 MVA)
        """
        R = r_ohm * length
        X = x_ohm * length
        Vf = self.get_max_bus_nominal_voltage()

        Zbase = (Vf * Vf) / Sbase

        self.R = np.round(R / Zbase, 6)
        self.X = np.round(X / Zbase, 6)
        self.rate = np.round(Imax * Vf * 1.73205080757, 6)  # nominal power in MVA = kA * kV * sqrt(3)

    # Scalar property accessors coerce assignments to the declared schema types.

    @property
    def R(self) -> float:
        """
        Get ``R``: the materialized layout resistance while a layout is applied, else the stored one.

        :return: float
        """
        if self.is_layout_applied():
            return self._layout_R
        else:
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
        Get ``X``: the materialized layout reactance while a layout is applied, else the stored one.

        :return: float
        """
        if self.is_layout_applied():
            return self._layout_X
        else:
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
    def layout_R(self) -> float | None:
        """
        Get the total resistance materialized from the layout.

        :return: Resistance in pu, or None when not materialized.
        """
        return self._layout_R

    @layout_R.setter
    def layout_R(self, val: float | None) -> None:
        """
        Restore the materialized layout resistance (file loading and copies).

        :param val: Resistance in pu, or None when not materialized.
        :return: None
        """
        if val is None:
            self._layout_R = None
        else:
            self._layout_R = float(val)

    @property
    def layout_X(self) -> float | None:
        """
        Get the total reactance materialized from the layout.

        :return: Reactance in pu, or None when not materialized.
        """
        return self._layout_X

    @layout_X.setter
    def layout_X(self, val: float | None) -> None:
        """
        Restore the materialized layout reactance (file loading and copies).

        :param val: Reactance in pu, or None when not materialized.
        :return: None
        """
        if val is None:
            self._layout_X = None
        else:
            self._layout_X = float(val)

    @property
    def layout_XC(self) -> float | None:
        """
        Get the capacitor reactance materialized with ``layout_X``.

        :return: Capacitor reactance in pu at fBase, or None when not materialized.
        """
        return self._layout_XC

    @layout_XC.setter
    def layout_XC(self, val: float | None) -> None:
        """
        Restore the materialized capacitor reactance (file loading and copies).

        :param val: Capacitor reactance in pu, or None when not materialized.
        :return: None
        """
        if val is None:
            self._layout_XC = None
        else:
            self._layout_XC = float(val)

    # Layout inputs: every assignment invalidates the materialized totals.

    @property
    def layout(self) -> SeriesLayout:
        """
        Get the series element layout.

        :return: Series layout.
        """
        return self._layout

    @layout.setter
    def layout(self, val: SeriesLayout) -> None:
        """
        Set the series element layout and invalidate the materialized totals.

        :param val: Series layout.
        :return: None
        """
        if isinstance(val, SeriesLayout):
            self._layout = val
            self.invalidate_layout()
        else:
            raise ValueError(f"Series layout cannot accept {val}")

    @property
    def layout_input(self) -> SeriesLayoutInput:
        """
        Get the layout sizing mode.

        :return: Layout input mode.
        """
        return self._layout_input

    @layout_input.setter
    def layout_input(self, val: SeriesLayoutInput) -> None:
        """
        Set the layout sizing mode and invalidate the materialized totals.

        :param val: Layout input mode.
        :return: None
        """
        if isinstance(val, SeriesLayoutInput):
            self._layout_input = val
            self.invalidate_layout()
        else:
            raise ValueError(f"Series layout input cannot accept {val}")

    @property
    def layout_R_ohm(self) -> float:
        """
        Get the physical reactor resistance.

        :return: Resistance in ohm.
        """
        return self._layout_R_ohm

    @layout_R_ohm.setter
    def layout_R_ohm(self, val: float) -> None:
        """
        Set the physical reactor resistance and invalidate the materialized totals.

        :param val: Resistance in ohm.
        :return: None
        """
        self._layout_R_ohm = float(val)
        self.invalidate_layout()

    @property
    def layout_L_mH(self) -> float:
        """
        Get the physical series inductance.

        :return: Inductance in mH.
        """
        return self._layout_L_mH

    @layout_L_mH.setter
    def layout_L_mH(self, val: float) -> None:
        """
        Set the physical series inductance and invalidate the materialized totals.

        :param val: Inductance in mH.
        :return: None
        """
        self._layout_L_mH = float(val)
        self.invalidate_layout()

    @property
    def layout_C_uF(self) -> float:
        """
        Get the physical series capacitance.

        :return: Capacitance in uF.
        """
        return self._layout_C_uF

    @layout_C_uF.setter
    def layout_C_uF(self, val: float) -> None:
        """
        Set the physical series capacitance and invalidate the materialized totals.

        :param val: Capacitance in uF.
        :return: None
        """
        self._layout_C_uF = float(val)
        self.invalidate_layout()

    @property
    def rated_Sn(self) -> float:
        """
        Get the reactor rated power.

        :return: Rated power in MVA.
        """
        return self._rated_Sn

    @rated_Sn.setter
    def rated_Sn(self, val: float) -> None:
        """
        Set the reactor rated power and invalidate the materialized totals.

        :param val: Rated power in MVA.
        :return: None
        """
        self._rated_Sn = float(val)
        self.invalidate_layout()

    @property
    def rated_uk(self) -> float:
        """
        Get the reactor short-circuit voltage.

        :return: Short-circuit voltage in %.
        """
        return self._rated_uk

    @rated_uk.setter
    def rated_uk(self, val: float) -> None:
        """
        Set the reactor short-circuit voltage and invalidate the materialized totals.

        :param val: Short-circuit voltage in %.
        :return: None
        """
        self._rated_uk = float(val)
        self.invalidate_layout()

    @property
    def rated_Pcu(self) -> float:
        """
        Get the reactor copper losses.

        :return: Copper losses in kW.
        """
        return self._rated_Pcu

    @rated_Pcu.setter
    def rated_Pcu(self, val: float) -> None:
        """
        Set the reactor copper losses and invalidate the materialized totals.

        :param val: Copper losses in kW.
        :return: None
        """
        self._rated_Pcu = float(val)
        self.invalidate_layout()

    @property
    def rated_Q(self) -> float:
        """
        Get the capacitor reactive power at the rated voltage.

        :return: Reactive power in Mvar.
        """
        return self._rated_Q

    @rated_Q.setter
    def rated_Q(self, val: float) -> None:
        """
        Set the capacitor reactive power and invalidate the materialized totals.

        :param val: Reactive power in Mvar.
        :return: None
        """
        self._rated_Q = float(val)
        self.invalidate_layout()

    @property
    def rated_Ur(self) -> float:
        """
        Get the rated voltage of the reactor and capacitor ratings.

        :return: Rated voltage in kV.
        """
        return self._rated_Ur

    @rated_Ur.setter
    def rated_Ur(self, val: float) -> None:
        """
        Set the rated voltage and invalidate the materialized totals.

        :param val: Rated voltage in kV.
        :return: None
        """
        self._rated_Ur = float(val)
        self.invalidate_layout()

    @property
    def R0(self) -> float:
        """
        Get ``R0``: with an applied layout, the layout ``R`` unless Z0 was entered explicitly.

        :return: float
        """
        if not self.is_layout_applied() or abs(complex(self._R0, self._X0)) > EXPLICIT_SEQUENCE_IMPEDANCE:
            return self._R0
        else:
            return self._layout_R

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
        Get ``X0``: with an applied layout, the layout ``X`` unless Z0 was entered explicitly.

        :return: float
        """
        if not self.is_layout_applied() or abs(complex(self._R0, self._X0)) > EXPLICIT_SEQUENCE_IMPEDANCE:
            return self._X0
        else:
            return self._layout_X

    @X0.setter
    def X0(self, val: float) -> None:
        """
        Set ``X0``.

        :param val: Value to assign.
        :return: None
        """
        self._X0 = float(val)

    @property
    def R2(self) -> float:
        """
        Get ``R2``: with an applied layout, the layout ``R`` unless Z2 was entered explicitly.

        :return: float
        """
        if not self.is_layout_applied() or abs(complex(self._R2, self._X2)) > EXPLICIT_SEQUENCE_IMPEDANCE:
            return self._R2
        else:
            return self._layout_R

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
        Get ``X2``: with an applied layout, the layout ``X`` unless Z2 was entered explicitly.

        :return: float
        """
        if not self.is_layout_applied() or abs(complex(self._R2, self._X2)) > EXPLICIT_SEQUENCE_IMPEDANCE:
            return self._X2
        else:
            return self._layout_X

    @X2.setter
    def X2(self, val: float) -> None:
        """
        Set ``X2``.

        :param val: Value to assign.
        :return: None
        """
        self._X2 = float(val)

    @property
    def tolerance(self) -> float:
        """
        Get ``tolerance``.

        :return: float
        """
        return self._tolerance

    @tolerance.setter
    def tolerance(self, val: float) -> None:
        """
        Set ``tolerance``.

        :param val: Value to assign.
        :return: None
        """
        self._tolerance = float(val)

    @property
    def r_fault(self) -> float:
        """
        Get ``r_fault``.

        :return: float
        """
        return self._r_fault

    @r_fault.setter
    def r_fault(self, val: float) -> None:
        """
        Set ``r_fault``.

        :param val: Value to assign.
        :return: None
        """
        self._r_fault = float(val)

    @property
    def x_fault(self) -> float:
        """
        Get ``x_fault``.

        :return: float
        """
        return self._x_fault

    @x_fault.setter
    def x_fault(self, val: float) -> None:
        """
        Set ``x_fault``.

        :param val: Value to assign.
        :return: None
        """
        self._x_fault = float(val)

    @property
    def fault_pos(self) -> float:
        """
        Get ``fault_pos``.

        :return: float
        """
        return self._fault_pos

    @fault_pos.setter
    def fault_pos(self, val: float) -> None:
        """
        Set ``fault_pos``.

        :param val: Value to assign.
        :return: None
        """
        self._fault_pos = float(val)

