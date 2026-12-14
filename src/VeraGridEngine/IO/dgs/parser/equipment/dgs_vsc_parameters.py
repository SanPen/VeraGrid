# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.powerfactoryvsctype import PowerFactoryVscType
from VeraGridEngine.IO.dgs.devices.injections.elmvsc import ElmVsc
from VeraGridEngine.IO.dgs.devices.injections.elmvscmono import ElmVscmono

import math
from typing import Tuple


def get_powerfactory_vsc_loss_coefficients(
        source: ElmVsc | ElmVscmono,
        system_base_mva: float,
) -> Tuple[float, float, float]:
    """Convert native converter loss data to VeraGrid's per-unit polynomial.

    PowerFactory stores the configured loss parameters independently from its
    solved ``m:*`` outputs. Only the configured parameters enter this mapping.

    :param source: Native monopolar or three-terminal converter row.
    :param system_base_mva: VeraGrid system power base in MVA.
    :return: Idle, linear-current and quadratic-current loss coefficients.
    """
    if system_base_mva > 0.0:
        alpha1: float = float(source.Pnold) / (1000.0 * system_base_mva)
    else:
        alpha1 = 0.0

    nominal_voltage_kv: float = abs(float(source.Unom))
    switching_loss_factor: float = (
        0.0 if source.swtLossFactor is None else float(source.swtLossFactor)
    )
    resistive_loss_factor: float = (
        0.0 if source.resLossFactor is None else float(source.resLossFactor)
    )
    if nominal_voltage_kv > 0.0:
        alpha2: float = switching_loss_factor / (
                math.sqrt(3.0) * nominal_voltage_kv
        )
        alpha3: float = (
                resistive_loss_factor
                * system_base_mva
                / (3.0 * nominal_voltage_kv * nominal_voltage_kv)
        )
    else:
        alpha2 = 0.0
        alpha3 = 0.0

    rated_power_mva: float = (
        0.0 if source.Snom is None else abs(float(source.Snom))
    )
    copper_loss_kw: float = 0.0 if source.Pcu is None else float(source.Pcu)
    if rated_power_mva > 0.0 and system_base_mva > 0.0:
        alpha3 += (
                copper_loss_kw
                * system_base_mva
                / (1000.0 * rated_power_mva * rated_power_mva)
        )
    else:
        pass

    arm_resistance_ohm: float = (
        0.0 if source.Rarm is None else max(float(source.Rarm), 0.0)
    )
    if (
            isinstance(source, ElmVsc)
            and source.vsctype != int(PowerFactoryVscType.TwoLevel)
            and nominal_voltage_kv > 0.0
            and system_base_mva > 0.0
            and arm_resistance_ohm > 0.0
    ):
        alpha3 += (
                arm_resistance_ohm
                * system_base_mva
                / (2.0 * nominal_voltage_kv * nominal_voltage_kv)
        )
    else:
        pass
    return alpha1, alpha2, alpha3

def get_powerfactory_vsc_series_impedance(
        source: ElmVsc | ElmVscmono,
        frequency_hz: float,
) -> Tuple[float, float]:
    """Convert configured converter-reactor data to per unit.

    :param source: Native monopolar or three-terminal converter row.
    :param frequency_hz: Network nominal frequency in Hz.
    :return: Series resistance and reactance on the converter power base.
    """
    rated_power_mva: float = (
        0.0 if source.Snom is None else abs(float(source.Snom))
    )
    copper_loss_kw: float = (
        0.0 if source.Pcu is None else max(float(source.Pcu), 0.0)
    )
    impedance_magnitude_pu: float = (
        0.0 if source.uk is None else max(float(source.uk) / 100.0, 0.0)
    )
    if rated_power_mva > 0.0:
        resistance_pu: float = copper_loss_kw / (1000.0 * rated_power_mva)
    else:
        resistance_pu = 0.0
    reactance_squared: float = max(
        impedance_magnitude_pu * impedance_magnitude_pu
        - resistance_pu * resistance_pu,
        0.0,
    )
    reactance_pu: float = math.sqrt(reactance_squared)

    arm_resistance_ohm: float = (
        0.0 if source.Rarm is None else max(float(source.Rarm), 0.0)
    )
    arm_inductance_mh: float = (
        0.0 if source.Larm is None else max(float(source.Larm), 0.0)
    )
    nominal_voltage_kv: float = abs(float(source.Unom))
    if (
            isinstance(source, ElmVsc)
            and source.vsctype != int(PowerFactoryVscType.TwoLevel)
            and rated_power_mva > 0.0
            and nominal_voltage_kv > 0.0
            and frequency_hz > 0.0
            and (arm_resistance_ohm > 0.0 or arm_inductance_mh > 0.0)
    ):
        impedance_base_ohm: float = (
                nominal_voltage_kv * nominal_voltage_kv / rated_power_mva
        )
        resistance_pu += arm_resistance_ohm / (2.0 * impedance_base_ohm)
        reactance_pu += (
                2.0
                * math.pi
                * frequency_hz
                * arm_inductance_mh
                * 1.0e-3
                / (2.0 * impedance_base_ohm)
        )
    else:
        pass
    return resistance_pu, reactance_pu

def get_powerfactory_mmc_arm_capacitance_uf(
        source: ElmVsc | ElmVscmono,
) -> float:
    """Return the equivalent capacitance of one MMC arm.

    PowerFactory exports the capacitance of one submodule and the number of
    series submodules per arm.  Every downstream physical representation uses
    only their quotient, so the source pair is reduced before the transient
    DGS row is discarded.

    :param source: Native monopolar or three-terminal converter row.
    :return: Equivalent arm capacitance in microfarads, or zero when incomplete.
    """
    # Normalize the physical source value without inventing missing equipment data.
    submodule_capacitance_uf: float = (
        0.0 if source.mmcCmod is None else max(float(source.mmcCmod), 0.0)
    )
    # Prefer the current PowerFactory field while retaining declarative legacy compatibility.
    if source.NmmcSM is None:
        if source.MmmcSM is None:
            submodules_per_arm: int = 0
        else:
            submodules_per_arm = max(int(source.MmmcSM), 0)
    else:
        submodules_per_arm = max(int(source.NmmcSM), 0)
    # Reduce the pair only when both native values establish a physical capacitance.
    if (source.vsctype in (PowerFactoryVscType.HalfBridgeMmc, PowerFactoryVscType.FullBridgeMmc)
            and submodule_capacitance_uf > 0.0 and submodules_per_arm > 0):
        arm_capacitance_uf: float = (
                submodule_capacitance_uf / float(submodules_per_arm)
        )
    else:
        arm_capacitance_uf = 0.0
    return arm_capacitance_uf

def get_powerfactory_dc_link_capacitance_uf(
        source: ElmVsc | ElmVscmono,
) -> float:
    """Return the capacitance owned directly by the native DC terminals.

    A two-level converter uses ``Cdc``. MMC rows may still export a stale
    ``Cdc`` value, so their arm capacitance remains owned by the separate MMC
    field and is never interpreted as a terminal capacitor here.

    :param source: Native PowerFactory converter row.
    :return: Applicable two-level DC-link capacitance in microfarads.
    """
    source_type_value: int | None = source.vsctype
    source_type: PowerFactoryVscType | None
    if source_type_value == int(PowerFactoryVscType.TwoLevel):
        source_type = PowerFactoryVscType.TwoLevel
    elif source_type_value == int(PowerFactoryVscType.HalfBridgeMmc):
        source_type = PowerFactoryVscType.HalfBridgeMmc
    elif source_type_value == int(PowerFactoryVscType.FullBridgeMmc):
        source_type = PowerFactoryVscType.FullBridgeMmc
    else:
        source_type = None

    configured_capacitance_uf: float = (
        0.0 if source.Cdc is None else max(float(source.Cdc), 0.0)
    )
    if source_type is PowerFactoryVscType.TwoLevel:
        dc_link_capacitance_uf: float = configured_capacitance_uf
    else:
        dc_link_capacitance_uf = 0.0
    return dc_link_capacitance_uf
