# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

import numpy as np

from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block, VarPowerFlowReferenceType
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType

if TYPE_CHECKING:
    from VeraGridEngine.Devices.Substation.bus import Bus
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit

class BusEmtTemplate(EmtModelTemplate):
    __slots__ = (
        "tpe",
        "_block",
        "v_DC",
        "v_N",
        "v_A",
        "v_B",
        "v_C",
    )

    def __init__(self,
                 vf: VarFactory,
                 mask: list[bool],
                 is_dc: bool = False,
                 name: str = "emt_bus_template"):
        """
        Created the EMT Template of a Bus
        :param vf: VarFactory
        :param mask: list[bool] with true if the phase exist and false if it doesn't in the order [N,A,B,C]
        :param is_dc: True if it is a DC bus, else False
        :param name: Name of the EMT Model
        """
        super().__init__(name=name)

        self.tpe: DeviceType = DeviceType.BusDevice
        self._block.name = name
        if is_dc:
            # For a DC bus in EMT, we track the instantaneous DC voltage.
            self.v_DC = vf.add_var(name=f"v_DC", reference=VarPowerFlowReferenceType.Vdc)

            self._block = Block(
                algebraic_vars=[self.v_DC],
                out_vars=[self.v_DC]
            )

            # Map the instantaneous DC voltage. P and Q are None because
            # EMT simulations compute power implicitly from v(t) and i(t).
            # Include v_N, v_A, v_B, v_C as None so that the loop in emt_problem_dae
            # can iterate over all phases without errors.
            self._block.external_mapping = {
                VarPowerFlowReferenceType.Vdc: self.v_DC,
                VarPowerFlowReferenceType.v_N: None,
                VarPowerFlowReferenceType.v_A: None,
                VarPowerFlowReferenceType.v_B: None,
                VarPowerFlowReferenceType.v_C: None,
                VarPowerFlowReferenceType.P: None,
                VarPowerFlowReferenceType.Q: None
            }

        else:
            self.v_N = vf.add_var(name=f"v_N", reference=VarPowerFlowReferenceType.v_N) if mask[0] else None
            self.v_A = vf.add_var(name=f"v_A", reference=VarPowerFlowReferenceType.v_A) if mask[1] else None
            self.v_B = vf.add_var(name=f"v_B", reference=VarPowerFlowReferenceType.v_B) if mask[2] else None
            self.v_C = vf.add_var(name=f"v_C", reference=VarPowerFlowReferenceType.v_C) if mask[3] else None

            v_list = [v for v in (self.v_N, self.v_A, self.v_B, self.v_C) if v is not None]
            if not v_list:
                raise ValueError("Bus has no enabled phases")

            self._block = Block(
                algebraic_vars=v_list,
                out_vars=v_list
            )

            self._block.external_mapping = {
                VarPowerFlowReferenceType.Vdc: None,
                VarPowerFlowReferenceType.v_N: self.v_N,
                VarPowerFlowReferenceType.v_A: self.v_A,
                VarPowerFlowReferenceType.v_B: self.v_B,
                VarPowerFlowReferenceType.v_C: self.v_C,
                VarPowerFlowReferenceType.P: None,
                VarPowerFlowReferenceType.Q: None
            }

    @property
    def block(self) -> Block:
        """
        block
        :return: Block
        """
        return self._block

def get_bus_mask(grid: MultiCircuit,
                 bus: Bus,
                 logger: Logger|None = None):
    """
    Get de bus mask according to the branch phases that are connected to that bus.
    :param grid: Multicircuit
    :param bus: Bus
    :param logger: logger
    :return: mask [bool,bool,bool,bool]
    """

    mask = [False, False, False, False]  # [N, A, B, C]
    if not bus.is_dc:
        ys_phase_device_types = {
            DeviceType.LineDevice,
        }
        transformer_phase_device_types = {
            DeviceType.Transformer2WDevice,
            DeviceType.WindingDevice,
        }
        abc_phase_device_types = {
            DeviceType.SeriesReactanceDevice,
            DeviceType.UpfcDevice,
            DeviceType.SwitchDevice,
        }

        for branch in grid.get_branches_iter(add_vsc=True, add_switch=True, add_hvdc=True):
            if bus == branch.bus_from or bus == branch.bus_to:
                if branch.device_type in ys_phase_device_types and branch.ys is not None:
                    mask[0] |= bool(branch.ys.phN)
                    mask[1] |= bool(branch.ys.phA)
                    mask[2] |= bool(branch.ys.phB)
                    mask[3] |= bool(branch.ys.phC)
                elif branch.device_type in transformer_phase_device_types:
                    mask[0] = branch.transformer_phases(logger=logger)[0]
                    mask[1] = branch.transformer_phases(logger=logger)[1]
                    mask[2] = branch.transformer_phases(logger=logger)[2]
                    mask[3] = branch.transformer_phases(logger=logger)[3]
                elif branch.device_type == DeviceType.VscDevice:
                    mask[0] = branch.phN
                    mask[1] = branch.phA
                    mask[2] = branch.phB
                    mask[3] = branch.phC
                else:
                    pass
            else:
                pass
        if mask == [False, False, False, False]:
            # if no mask applied, we assume 3ph for other cases
            mask[1] = True
            mask[2] = True
            mask[3] = True

    return mask


def get_bus_emt_template(grid: MultiCircuit,
                         bus: Bus,
                         logger: Logger|None = None):
    """
    Initialize 3ph bus block
    A bus will have the phases of the branches connected to it
    :param grid: Multicircuit
    :param bus: Bus
    :param logger: logger
    :return:
    """

    vf = grid.var_factory
    mask = get_bus_mask(grid=grid,
                        bus=bus,
                        logger= logger)
    # choose template depending on the number of phases
    bus.emt_model = BusEmtTemplate(vf=vf, mask=mask, is_dc=bus.is_dc, name=f"{bus.name}_emt").block

def get_bus_emt_algebraic_vars(bus_emt_model: Block) -> Tuple[
    Optional[Var], Optional[Var], Optional[Var], Optional[Var]]:
    """
    Return the EMT bus algebraic voltage variables.

    For AC buses:
        returns (v_N, v_A, v_B, v_C)
        Missing phases are returned as None.

    For DC buses:
        returns (Vdc, None, None, None)

    :param bus_emt_model: EMT bus block
    :return: Tuple with four positions to preserve a stable API
    """
    external_mapping = bus_emt_model.external_mapping

    # DC bus
    vdc = external_mapping.get(VarPowerFlowReferenceType.Vdc, None)
    if vdc is not None:
        return vdc, None, None, None

    # AC bus
    v_n = external_mapping.get(VarPowerFlowReferenceType.v_N, None)
    v_a = external_mapping.get(VarPowerFlowReferenceType.v_A, None)
    v_b = external_mapping.get(VarPowerFlowReferenceType.v_B, None)
    v_c = external_mapping.get(VarPowerFlowReferenceType.v_C, None)

    if v_n is None and v_a is None and v_b is None and v_c is None:
        raise ValueError("Invalid EMT bus model: no voltage algebraic variables found")

    return v_n, v_a, v_b, v_c



class RmsBusVoltageBoundary:
    """Keep one fixed-voltage residual and its numeric target together."""

    __slots__ = ("variable", "initial_value", "equation")

    def __init__(self, variable: Var, initial_value: float) -> None:
        """Describe one detached algebraic voltage coordinate.

        :param variable: Bus voltage coordinate to retain in the DAE.
        :param initial_value: Finite operating-point value of that coordinate.
        :return: None.
        """
        self.variable: Var = variable
        self.initial_value: float = initial_value
        self.equation: Expr = variable - Const(initial_value)


def build_isolated_bus_voltage_boundaries(
        bus: Bus,
        init_guess: Dict[int, float | int | complex | None],
) -> List[RmsBusVoltageBoundary]:
    """Resolve isolated algebraic voltage targets using the scalar RMS rules.

    :param bus: Detached bus whose voltage variables need boundary equations.
    :param init_guess: Global operating-point values keyed by symbolic UID.
    :return: One DC boundary or two AC boundaries, or none for an invalid model.
    """
    # Read the mapping directly: get_bus_rms_algebraic_vars raises for a bus model without
    # voltage variables, which the callers report as an invalid model instead.
    mapping: Dict[VarPowerFlowReferenceType, Var] = bus.rms_model.external_mapping
    vdc: Var | None = mapping.get(VarPowerFlowReferenceType.Vdc)
    vm: Var | None = mapping.get(VarPowerFlowReferenceType.Vm)
    va: Var | None = mapping.get(VarPowerFlowReferenceType.Va)
    coordinates: Tuple[Tuple[Var, float], ...]
    if vdc is not None and vm is None and va is None:
        coordinates = ((vdc, 1.0),)
    elif vdc is None and vm is not None and va is not None:
        coordinates = ((vm, 1.0), (va, 0.0))
    else:
        coordinates = tuple()

    boundaries: List[RmsBusVoltageBoundary] = list()
    variable: Var
    fallback: float
    for variable, fallback in coordinates:
        raw_value: float | int | complex | None = init_guess.get(variable.uid, fallback)
        # Preserve the same finite-value fallback for scalar and vectorized paths.
        initial_value: float
        if raw_value is None or not np.isfinite(raw_value):
            initial_value = fallback
        else:
            initial_value = float(np.real(raw_value))
        boundaries.append(RmsBusVoltageBoundary(variable, initial_value))
    return boundaries


def build_isolated_bus_boundary_equations(
        bus: Bus,
        init_guess: Dict[int, float | int | complex | None],
) -> List[Expr]:
    """Expose shared boundary residuals to the scalar RMS assemblers.

    :param bus: Isolated bus owning the voltage coordinates.
    :param init_guess: Global operating-point values keyed by symbolic UID.
    :return: Boundary equations in DC or AC magnitude/angle order.
    """
    boundaries: List[RmsBusVoltageBoundary] = build_isolated_bus_voltage_boundaries(bus, init_guess)
    boundary: RmsBusVoltageBoundary
    return list(boundary.equation for boundary in boundaries)


def promote_dc_bus_voltage_to_capacitive_state(
        bus_rms_model: Block,
        vf: VarFactory,
        dc_shunt_capacitance_pu_seconds: float,
) -> None:
    """Promote one algebraic DC-bus voltage to its capacitive energy state.

    The bus-local active-power variable bridges the network nodal balance to
    the state equation without persisting a second representation of the
    network. RMS problem builders bind that variable to their final nodal sum.

    :param bus_rms_model: Replaceable algebraic DC-bus block.
    :param vf: Variable factory that owns the bus variables.
    :param dc_shunt_capacitance_pu_seconds: Positive nodal capacitance in p.u. seconds.
    :return: None.
    """
    capacitance_is_valid: bool = (
        math.isfinite(dc_shunt_capacitance_pu_seconds)
        and dc_shunt_capacitance_pu_seconds > 0.0
    )
    vdc: Var | None = bus_rms_model.external_mapping.get(
        VarPowerFlowReferenceType.Vdc,
        None,
    )
    active_power: Var | None = bus_rms_model.external_mapping.get(
        VarPowerFlowReferenceType.P,
        None,
    )
    has_replaceable_topology: bool = (
        isinstance(vdc, Var)
        and isinstance(active_power, Var)
        and len(bus_rms_model.state_vars) == 0
        and len(bus_rms_model.algebraic_vars) == 1
        and bus_rms_model.algebraic_vars[0] is vdc
        and len(bus_rms_model.algebraic_eqs) == 0
        and len(bus_rms_model.children) == 0
    )
    if not capacitance_is_valid:
        raise ValueError("DC bus shunt capacitance must be finite and positive.")
    else:
        pass
    if not has_replaceable_topology or vdc is None or active_power is None:
        raise ValueError("DC bus RMS block cannot be promoted to a capacitive state.")
    else:
        pass

    vdc_derivative: Var = vf.add_diff_var(
        name="dVdc_dt",
        base_var=vdc,
    )
    capacitance: Const = Const(float(dc_shunt_capacitance_pu_seconds))
    bus_rms_model.algebraic_vars = list([active_power])
    bus_rms_model.state_vars = list([vdc])
    bus_rms_model.state_eqs = list([active_power / (capacitance * vdc)])
    bus_rms_model.diff_vars = list([vdc_derivative])
    bus_rms_model.external_mapping[
        VarPowerFlowReferenceType.d_Vdc
    ] = vdc_derivative


def build_dc_bus_nodal_power_equation(
        bus_rms_model: Block,
        nodal_power_balance: Expr | Const,
) -> Expr | Const:
    """Build the algebraic DC nodal equation for one RMS bus topology.

    Algebraic buses retain the historical zero-power balance. Capacitive buses
    instead bind that balance to their local power variable, whose state
    equation advances ``Vdc`` from the same canonical nodal sum.

    :param bus_rms_model: DC-bus RMS block.
    :param nodal_power_balance: Final network active-power sum at the bus.
    :return: Algebraic nodal equation compatible with the bus topology.
    """
    has_capacitive_state: bool = dc_bus_rms_model_has_capacitive_state(
        bus_rms_model=bus_rms_model,
    )
    if has_capacitive_state:
        active_power: Var | None = bus_rms_model.external_mapping.get(
            VarPowerFlowReferenceType.P,
            None,
        )
        has_active_power_variable: bool = (
            active_power is not None
            and len(bus_rms_model.algebraic_vars) == 1
            and bus_rms_model.algebraic_vars[0] is active_power
        )
        if not has_active_power_variable or active_power is None:
            raise ValueError("Capacitive DC bus lacks its nodal active-power variable.")
        else:
            nodal_equation: Expr | Const = active_power - nodal_power_balance
    else:
        nodal_equation = nodal_power_balance
    return nodal_equation


def dc_bus_rms_model_has_capacitive_state(bus_rms_model: Block) -> bool:
    """Return whether one DC-bus RMS block owns a complete voltage state.

    :param bus_rms_model: DC-bus RMS block to inspect.
    :return: Whether ``Vdc`` has a complete capacitive-state topology.
    :raises ValueError: If a mapped derivative has an incomplete topology.
    """
    vdc_derivative: Var | None = bus_rms_model.external_mapping.get(
        VarPowerFlowReferenceType.d_Vdc,
        None,
    )
    if vdc_derivative is None:
        has_capacitive_state: bool = False
    else:
        vdc: Var | None = bus_rms_model.external_mapping.get(
            VarPowerFlowReferenceType.Vdc,
            None,
        )
        active_power: Var | None = bus_rms_model.external_mapping.get(
            VarPowerFlowReferenceType.P,
            None,
        )
        has_complete_topology: bool = (
            isinstance(vdc_derivative, Var)
            and isinstance(vdc, Var)
            and isinstance(active_power, Var)
            and len(bus_rms_model.state_vars) == 1
            and bus_rms_model.state_vars[0] is vdc
            and len(bus_rms_model.state_eqs) == 1
            and len(bus_rms_model.diff_vars) == 1
            and bus_rms_model.diff_vars[0] is vdc_derivative
            and vdc_derivative.base_var is vdc
            and len(bus_rms_model.algebraic_vars) == 1
            and bus_rms_model.algebraic_vars[0] is active_power
        )
        if has_complete_topology:
            has_capacitive_state = True
        else:
            raise ValueError("DC bus has an incomplete capacitive-state topology.")
    return has_capacitive_state


class BusRmsTemplate(RmsModelTemplate):
    __slots__ = (
        "tpe",
        "_block",
        "Vm",
        "Va",
        "Vdc",
    )

    def __init__(
            self,
            vf: VarFactory,
            is_dc: bool = False,
            name: str = "rms_bus_template",
            dc_shunt_capacitance_pu_seconds: float = 0.0,
    ) -> None:
        """
        Create the RMS template of one AC or DC bus.

        A positive DC shunt-capacitance coefficient promotes ``Vdc`` to a
        state while preserving its canonical variable identity and exposing
        the matching differential variable to connected RMS models.

        :param vf: Variable factory that owns the bus variables.
        :param is_dc: Whether the bus belongs to a DC network.
        :param name: Name of the RMS model.
        :param dc_shunt_capacitance_pu_seconds: DC nodal capacitance in p.u. seconds.
        :return: None.
        """
        super().__init__(name=name)

        self.tpe: DeviceType = DeviceType.BusDevice
        capacitance_is_valid: bool = (
            math.isfinite(dc_shunt_capacitance_pu_seconds)
            and dc_shunt_capacitance_pu_seconds >= 0.0
        )
        if not capacitance_is_valid:
            raise ValueError("DC bus shunt capacitance must be finite and non-negative.")
        else:
            pass

        if is_dc:
            vdc: Var = vf.add_var("Vdc", reference=VarPowerFlowReferenceType.Vdc)
            active_power: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
            self._block = Block(
                algebraic_vars=list([vdc]),
                out_vars=list([vdc]),
            )

            self._block.external_mapping = dict()
            self._block.external_mapping[VarPowerFlowReferenceType.Vdc] = vdc
            self._block.external_mapping[VarPowerFlowReferenceType.d_Vdc] = None
            self._block.external_mapping[VarPowerFlowReferenceType.Vm] = None
            self._block.external_mapping[VarPowerFlowReferenceType.Va] = None
            self._block.external_mapping[VarPowerFlowReferenceType.P] = active_power
            self._block.external_mapping[VarPowerFlowReferenceType.Q] = None
            if dc_shunt_capacitance_pu_seconds > 0.0:
                promote_dc_bus_voltage_to_capacitive_state(
                    bus_rms_model=self._block,
                    vf=vf,
                    dc_shunt_capacitance_pu_seconds=dc_shunt_capacitance_pu_seconds,
                )
            else:
                pass

        else:
            if dc_shunt_capacitance_pu_seconds > 0.0:
                raise ValueError("An AC bus cannot own a DC shunt capacitance.")
            else:
                pass
            vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
            va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
            active_power: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
            reactive_power: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)

            self._block = Block(
                algebraic_vars=list([vm, va]),
                out_vars=list([vm, va]),
            )

            self._block.external_mapping = dict()
            self._block.external_mapping[VarPowerFlowReferenceType.Vdc] = None
            self._block.external_mapping[VarPowerFlowReferenceType.d_Vdc] = None
            self._block.external_mapping[VarPowerFlowReferenceType.Vm] = vm
            self._block.external_mapping[VarPowerFlowReferenceType.Va] = va
            self._block.external_mapping[VarPowerFlowReferenceType.P] = active_power
            self._block.external_mapping[VarPowerFlowReferenceType.Q] = reactive_power


def initialize_bus_rms(
        bus: Bus,
        vf: VarFactory,
        dc_shunt_capacitance_pu_seconds: float = 0.0,
) -> None:
    """
    Initialize the canonical RMS voltage block owned by one bus.

    :param bus: Bus that receives the RMS block.
    :param vf: Variable factory that owns the block variables.
    :param dc_shunt_capacitance_pu_seconds: DC nodal capacitance in p.u. seconds.
    :return: None.
    """
    bus.rms_model = BusRmsTemplate(
        vf=vf,
        is_dc=bus.is_dc,
        dc_shunt_capacitance_pu_seconds=dc_shunt_capacitance_pu_seconds,
    ).block

def get_bus_rms_algebraic_vars(bus_rms_model: Block) ->Tuple[Var | None, Var | None, Var | None]:
    """
    Return the RMS bus algebraic voltage variables.

    For AC buses:
        returns (None, Vm, Va)

    For DC buses:
        returns (Vdc, None, None)

    :param bus_rms_model: RMS bus block
    :return: Tuple with two positions to preserve the project API
    """
    mapping = bus_rms_model.external_mapping
    Vdc = mapping.get(VarPowerFlowReferenceType.Vdc)
    Vm = mapping.get(VarPowerFlowReferenceType.Vm)
    Va = mapping.get(VarPowerFlowReferenceType.Va)
    if Vdc is not None and Vm is None and Va is  None:
        return Vdc, None, None
    elif Vdc is None and Vm is not None and Va is not None:
        return None, Vm, Va
    else:
        raise ValueError("Invalid RMS bus model: expected either (Vdc) or (Vm, Va)")


