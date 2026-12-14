# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Decode exact PowerFactory machine rows for native block construction."""

from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.injections.elmsym import ElmSym
from VeraGridEngine.IO.dgs.devices.types.typsym import TypSym

import math
from typing import Iterable, List, Tuple


from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import DgsElmSymMachineParameters
from VeraGridEngine.enumerations import (SynchronousMachineSpeedVariationMode, SynchronousMachineModelType,
                                         SynchronousMachineSaturationType, SynchronousMachineRotorType)


class DgsRotorTypeResolution:
    """Rotor model chosen for one ``TypSym`` and the diagnostic explaining it."""

    __slots__ = ("round_rotor", "warning")

    def __init__(self, round_rotor: bool, warning: str | None) -> None:
        """Store the chosen rotor model.

        :param round_rotor: True builds the 1q+2q round-rotor q axis; False the 1q salient-pole axis.
        :param warning: Message for the user, or None when the exported data are consistent.
        :return: None.
        """
        self.round_rotor: bool = round_rotor
        self.warning: str | None = warning


def resolve_dgs_rotor_type(source_type: TypSym) -> DgsRotorTypeResolution:
    """Choose the q-axis rotor model of a native synchronous machine type.

    PowerFactory selects the q-axis model with ``iturbo`` (TechRef Synchronous
    Machine, section 6): a round rotor has the 1q and 2q damper windings and a
    salient pole only the 1q winding, with t'q0 = 0. A round-rotor q axis can
    only be built with a positive transient short-circuit time ``tqs``.

    :param source_type: Exact type referenced by the machine instance.
    :return: Chosen rotor model and, when needed, the warning for the user.
    """
    # The exported transient q-axis time is what the round-rotor circuit needs.
    has_quadrature_transient: bool = source_type.tqs is not None and float(source_type.tqs) > 0.0
    # Decode iturbo at this boundary; an absent or unknown code means no rotor type.
    rotor_type: SynchronousMachineRotorType | None = None
    if source_type.iturbo in (SynchronousMachineRotorType.SalientPole.value,
                              SynchronousMachineRotorType.RoundRotor.value):
        rotor_type = SynchronousMachineRotorType(source_type.iturbo)
    else:
        pass

    if rotor_type is None:
        # Without iturbo the only evidence is tqs: this is the default model.
        default_model: str = "round rotor" if has_quadrature_transient else "salient pole"
        return DgsRotorTypeResolution(
            round_rotor=has_quadrature_transient,
            warning=("Synchronous machine rotor type (TypSym.iturbo) is missing or unknown; "
                     "the default q-axis model is built from tqs: " + default_model))
    elif rotor_type == SynchronousMachineRotorType.SalientPole:
        if has_quadrature_transient:
            # PowerFactory ignores t'q for a salient pole, so the stored tqs is not used.
            return DgsRotorTypeResolution(
                round_rotor=False,
                warning="iturbo (salient pole) and tqs > 0 do not agree; imported as salient pole, tqs is ignored")
        else:
            return DgsRotorTypeResolution(round_rotor=False, warning=None)
    else:
        if has_quadrature_transient:
            return DgsRotorTypeResolution(round_rotor=True, warning=None)
        else:
            # The 2q damper winding has no time constant without tqs, so the
            # round-rotor circuit cannot be reconstructed: keep the buildable model.
            return DgsRotorTypeResolution(
                round_rotor=False,
                warning=("iturbo (round rotor) and tqs = 0 do not agree; a round-rotor q axis cannot be "
                         "built without tqs, imported as salient pole"))


def _open_circuit_time_constant(
        short_circuit_time: float,
        numerator_reactance: float,
        denominator_reactance: float,
) -> float:
    """Convert a short-circuit time constant to its open-circuit value.

    :param short_circuit_time: Exported short-circuit time in seconds.
    :param numerator_reactance: Reactance before the associated transient.
    :param denominator_reactance: Reactance after the associated transient.
    :return: Open-circuit time, or zero for an inactive circuit.
    """
    if short_circuit_time > 0.0 and denominator_reactance > 0.0:
        return short_circuit_time * numerator_reactance / denominator_reactance
    else:
        return 0.0


def _aligned_saturation_points(
        coordinates: Iterable[float | None],
        values: Iterable[float | None],
) -> Tuple[Tuple[float, ...], Tuple[float, ...]]:
    """Keep aligned finite points from an exported saturation curve.

    :param coordinates: Exported voltage coordinates.
    :param values: Corresponding excitation values.
    :return: Aligned coordinates and values usable by the physical builder.
    """
    result_coordinates: List[float] = list()
    result_values: List[float] = list()
    coordinate: float | None
    value: float | None
    for coordinate, value in zip(coordinates, values):
        if coordinate is None or value is None:
            pass
        elif math.isfinite(float(coordinate)) and math.isfinite(float(value)):
            result_coordinates.append(float(coordinate))
            result_values.append(float(value))
        else:
            pass
    return tuple(result_coordinates), tuple(result_values)


def build_dgs_elmsym_machine_parameters(
        source_machine: ElmSym,
        source_type: TypSym,
        operating_power_factor: float,
        round_rotor: bool,
) -> DgsElmSymMachineParameters:
    """Decode the exact machine and type rows into physical parameters.

    :param source_machine: Native machine instance owning the dynamic model.
    :param source_type: Exact type referenced by the machine instance.
    :param operating_power_factor: Fallback for an absent rated power factor.
    :param round_rotor: Rotor model chosen by ``resolve_dgs_rotor_type``.
    :return: Parameters consumed by the native synchronous-machine builder.
    """
    # Preserve curve alignment before converting machine time constants and bases.
    d_voltage: Tuple[float, ...]
    d_excitation: Tuple[float, ...]
    q_voltage: Tuple[float, ...]
    q_excitation: Tuple[float, ...]
    acceleration_time: float
    speed_mode: SynchronousMachineSpeedVariationMode
    d_voltage, d_excitation = _aligned_saturation_points(
        source_type.saturation_voltage_points,
        source_type.saturation_excitation_points,
    )
    q_voltage, q_excitation = _aligned_saturation_points(
        source_type.saturation_q_voltage_points,
        source_type.saturation_q_excitation_points,
    )
    if source_type.calculated_tag is not None and float(source_type.calculated_tag) > 0.0:
        acceleration_time = float(source_type.calculated_tag)
    elif source_type.tag is not None:
        acceleration_time = float(source_type.tag)
    else:
        acceleration_time = 0.0
    speed_mode_raw: int = int(source_type.speed_variation_mode or 0)
    if speed_mode_raw == 1:
        speed_mode = SynchronousMachineSpeedVariationMode.Considered
    elif speed_mode_raw == 2:
        speed_mode = SynchronousMachineSpeedVariationMode.PartiallyNeglected
    else:
        speed_mode = SynchronousMachineSpeedVariationMode.Neglected
    rated_power_factor: float = abs(float(source_type.cosn))
    if rated_power_factor <= 0.0:
        rated_power_factor = abs(float(operating_power_factor))
    else:
        pass
    excitation_current_base: float = float(source_machine.excitation_current_base or 1.0)
    excitation_voltage_base_ratio: float = float(source_machine.excitation_voltage_base_ratio or 1.0)
    # RMS main-flux saturation belongs to isat. The similarly named satur
    # selects an IEC short-circuit machine category and cannot disable RMS
    # saturation. Translate native codes to the equation builder's contract
    # (-1 none, 0 quadratic, 1 exponential, 2 table) at this boundary.
    saturation_curve_type: int = -1
    saturation_type: SynchronousMachineSaturationType = SynchronousMachineSaturationType(source_type.isat or 0)
    if saturation_type == SynchronousMachineSaturationType.Quadratic:
        saturation_curve_type = 0
    elif saturation_type == SynchronousMachineSaturationType.Exponential:
        saturation_curve_type = 1
    elif saturation_type == SynchronousMachineSaturationType.Tabular:
        saturation_curve_type = 2
    else:
        pass
    # Missing selectors retain compatibility with older exports; an explicit
    # selector chooses the corresponding electrical state representation.
    model_type: SynchronousMachineModelType = SynchronousMachineModelType.Detailed
    if source_type.model_inp is not None:
        model_type = SynchronousMachineModelType(source_type.model_inp)
    else:
        pass
    # The block builder derives the q-axis topology from Tq0_prime > 0. A
    # salient pole has no 2q winding (t'q0 = 0) and its t''q0 uses xq instead
    # of x'q (TechRef Synchronous Machine, eq. 42), whatever tqs was stored.
    quadrature_transient_short_time: float = float(source_type.tqs) if round_rotor else 0.0
    quadrature_subtransient_numerator: float = float(source_type.xqs) if round_rotor else float(source_type.xq)
    return DgsElmSymMachineParameters(
        model_type=model_type,
        classical_reactance=float(source_type.xstr or 0.0),
        Snom=float(source_type.sgn),
        rated_power_factor=rated_power_factor,
        Rs=float(source_type.rstr),
        Xd=float(source_type.xd),
        Xq=float(source_type.xq),
        Xd_prime=float(source_type.xds),
        Xq_prime=float(source_type.xqs),
        Xd_2prime=float(source_type.xdss),
        Xq_2prime=float(source_type.xqss),
        Xl=float(source_type.xl),
        Td0_prime=_open_circuit_time_constant(float(source_type.tds), float(source_type.xd), float(source_type.xds)),
        Tq0_prime=_open_circuit_time_constant(quadrature_transient_short_time, float(source_type.xq),
                                              float(source_type.xqs)),
        Td0_2prime=_open_circuit_time_constant(float(source_type.tdss), float(source_type.xds), float(source_type.xdss)),
        Tq0_2prime=_open_circuit_time_constant(
            float(source_type.tqss),
            quadrature_subtransient_numerator,
            float(source_type.xqss),
        ),
        rms_acceleration_time_constant=acceleration_time,
        rms_dpu=float(source_type.dpu or 0.0),
        rms_dkd=float(source_type.dkd or 0.0),
        rms_dpe=float(source_type.dpe or 0.0),
        rms_rotor_coupling_reactance_d=float(source_type.xrl or 0.0),
        rms_rotor_coupling_reactance_q=float(source_type.xrlq),
        rms_td_prime_short_circuit=float(source_type.tds),
        rms_tq_prime_short_circuit=quadrature_transient_short_time,
        rms_td_2prime_short_circuit=float(source_type.tdss),
        rms_tq_2prime_short_circuit=float(source_type.tqss),
        rms_excitation_current_base=max(1.0e-12, excitation_current_base),
        rms_excitation_voltage_base_ratio=max(1.0e-12, excitation_voltage_base_ratio),
        rms_excitation_gain=0.0,
        rms_rated_field_voltage=float(source_machine.rated_field_voltage or 0.0),
        rms_saturation_curve_type=saturation_curve_type,
        rms_saturation_axis_mode=int(source_type.isat_salient or 0),
        rms_saturation_smoothing_factor=float(source_type.saturation_smoothing_factor or 0.0),
        rms_speed_variation_mode=speed_mode,
        rms_saturation_sg10=float(source_type.sg10 or 0.0),
        rms_saturation_sg12=float(source_type.sg12 or 0.0),
        rms_saturation_sg10q=float(source_type.sg10q or 0.0),
        rms_saturation_sg12q=float(source_type.sg12q or 0.0),
        rms_saturation_voltage_points=d_voltage,
        rms_saturation_excitation_points=d_excitation,
        rms_saturation_q_voltage_points=q_voltage,
        rms_saturation_q_excitation_points=q_excitation,
        # A PowerFactory motor drives a load torque instead of receiving turbine power.
        rms_motor=source_machine.i_mot == 1,
    )
