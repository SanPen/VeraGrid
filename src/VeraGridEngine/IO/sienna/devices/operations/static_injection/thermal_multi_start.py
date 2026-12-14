# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Statically typed Sienna ThermalMultiStart schema object."""

from __future__ import annotations
from VeraGridEngine.IO.sienna.devices.schema_object import SiennaObjectKind, SiennaSchemaModel

from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from VeraGridEngine.IO.sienna.devices.core.common.import_export_time_series_cost import SiennaImportExportTimeSeriesCost
    from VeraGridEngine.IO.sienna.devices.core.common.market_bid_cost import SiennaMarketBidCost
    from VeraGridEngine.IO.sienna.devices.core.common.market_bid_time_series_cost import SiennaMarketBidTimeSeriesCost
    from VeraGridEngine.IO.sienna.devices.core.common.min_max import SiennaMinMax
    from VeraGridEngine.IO.sienna.devices.core.common.prime_movers import SiennaPrimeMovers
    from VeraGridEngine.IO.sienna.devices.core.common.start_up_shut_down import SiennaStartUpShutDown
    from VeraGridEngine.IO.sienna.devices.core.common.start_up_stages import SiennaStartUpStages
    from VeraGridEngine.IO.sienna.devices.core.common.thermal_fuels import SiennaThermalFuels
    from VeraGridEngine.IO.sienna.devices.core.common.thermal_generation_cost import SiennaThermalGenerationCost
    from VeraGridEngine.IO.sienna.devices.core.common.unit_system import SiennaUnitSystem
    from VeraGridEngine.IO.sienna.devices.core.common.up_down import SiennaUpDown
    from VeraGridEngine.IO.sienna.devices.operations.common.commitment_modes import SiennaCommitmentModes
    from VeraGridEngine.IO.sienna.devices.operations.common.operational_states import SiennaOperationalStates

from VeraGridEngine.IO.sienna.devices.common import get_required_value
from VeraGridEngine.IO.sienna.devices.schema_object import SiennaObjectKind
from VeraGridEngine.IO.sienna.devices.core.common.import_export_time_series_cost import parse_sienna_import_export_time_series_cost
from VeraGridEngine.IO.sienna.devices.core.common.import_export_time_series_cost import sienna_import_export_time_series_cost_to_json
from VeraGridEngine.IO.sienna.devices.core.common.market_bid_cost import parse_sienna_market_bid_cost
from VeraGridEngine.IO.sienna.devices.core.common.market_bid_cost import sienna_market_bid_cost_to_json
from VeraGridEngine.IO.sienna.devices.core.common.market_bid_time_series_cost import parse_sienna_market_bid_time_series_cost
from VeraGridEngine.IO.sienna.devices.core.common.market_bid_time_series_cost import sienna_market_bid_time_series_cost_to_json
from VeraGridEngine.IO.sienna.devices.core.common.min_max import parse_sienna_min_max
from VeraGridEngine.IO.sienna.devices.core.common.min_max import sienna_min_max_to_json
from VeraGridEngine.IO.sienna.devices.core.common.prime_movers import parse_sienna_prime_movers
from VeraGridEngine.IO.sienna.devices.core.common.prime_movers import sienna_prime_movers_to_json
from VeraGridEngine.IO.sienna.devices.core.common.start_up_shut_down import parse_sienna_start_up_shut_down
from VeraGridEngine.IO.sienna.devices.core.common.start_up_shut_down import sienna_start_up_shut_down_to_json
from VeraGridEngine.IO.sienna.devices.core.common.start_up_stages import parse_sienna_start_up_stages
from VeraGridEngine.IO.sienna.devices.core.common.start_up_stages import sienna_start_up_stages_to_json
from VeraGridEngine.IO.sienna.devices.core.common.thermal_fuels import parse_sienna_thermal_fuels
from VeraGridEngine.IO.sienna.devices.core.common.thermal_fuels import sienna_thermal_fuels_to_json
from VeraGridEngine.IO.sienna.devices.core.common.thermal_generation_cost import parse_sienna_thermal_generation_cost
from VeraGridEngine.IO.sienna.devices.core.common.thermal_generation_cost import sienna_thermal_generation_cost_to_json
from VeraGridEngine.IO.sienna.devices.core.common.unit_system import parse_sienna_unit_system
from VeraGridEngine.IO.sienna.devices.core.common.unit_system import sienna_unit_system_to_json
from VeraGridEngine.IO.sienna.devices.core.common.up_down import parse_sienna_up_down
from VeraGridEngine.IO.sienna.devices.core.common.up_down import sienna_up_down_to_json
from VeraGridEngine.IO.sienna.devices.operations.common.commitment_modes import parse_sienna_commitment_modes
from VeraGridEngine.IO.sienna.devices.operations.common.commitment_modes import sienna_commitment_modes_to_json
from VeraGridEngine.IO.sienna.devices.operations.common.operational_states import parse_sienna_operational_states
from VeraGridEngine.IO.sienna.devices.operations.common.operational_states import sienna_operational_states_to_json
from VeraGridEngine.IO.sienna.devices.schema_object import try_parse_sienna_union, try_write_sienna_union

class SiennaThermalMultiStart(SiennaSchemaModel):
    """Expose every declared ThermalMultiStart property through fixed slots."""

    __slots__ = ('id', 'name', 'available', 'status', 'commitment_mode', 'bus', 'active_power', 'reactive_power', 'rating', 'prime_mover_type', 'fuel', 'active_power_limits', 'reactive_power_limits', 'ramp_limits', 'power_trajectory', 'time_limits', 'start_time_limits', 'start_types', 'operation_cost', 'base_power', 'power_units', 'time_at_status', 'dynamic_injector', 'switching_times',)

    def __init__(self, id: int, name: str, available: bool, status: SiennaOperationalStates, commitment_mode: SiennaCommitmentModes, bus: int, active_power: float, reactive_power: float, rating: float, prime_mover_type: SiennaPrimeMovers, fuel: SiennaThermalFuels, active_power_limits: SiennaMinMax, reactive_power_limits: SiennaMinMax, ramp_limits: SiennaUpDown, power_trajectory: SiennaStartUpShutDown, time_limits: SiennaUpDown, start_time_limits: SiennaStartUpStages, start_types: int, operation_cost: SiennaThermalGenerationCost | SiennaMarketBidCost | SiennaMarketBidTimeSeriesCost | SiennaImportExportTimeSeriesCost, base_power: float, power_units: SiennaUnitSystem, time_at_status: float, dynamic_injector: int | None, switching_times: SiennaUpDown) -> None:
        """Store schema properties without a dynamic payload dictionary.

        :return: None.
        """
        self.id: int = id
        self.name: str = name
        self.available: bool = available
        self.status: SiennaOperationalStates = status
        self.commitment_mode: SiennaCommitmentModes = commitment_mode
        self.bus: int = bus
        self.active_power: float = active_power
        self.reactive_power: float = reactive_power
        self.rating: float = rating
        self.prime_mover_type: SiennaPrimeMovers = prime_mover_type
        self.fuel: SiennaThermalFuels = fuel
        self.active_power_limits: SiennaMinMax = active_power_limits
        self.reactive_power_limits: SiennaMinMax = reactive_power_limits
        self.ramp_limits: SiennaUpDown = ramp_limits
        self.power_trajectory: SiennaStartUpShutDown = power_trajectory
        self.time_limits: SiennaUpDown = time_limits
        self.start_time_limits: SiennaStartUpStages = start_time_limits
        self.start_types: int = start_types
        self.operation_cost: SiennaThermalGenerationCost | SiennaMarketBidCost | SiennaMarketBidTimeSeriesCost | SiennaImportExportTimeSeriesCost = operation_cost
        self.base_power: float = base_power
        self.power_units: SiennaUnitSystem = power_units
        self.time_at_status: float = time_at_status
        self.dynamic_injector: int | None = dynamic_injector
        self.switching_times: SiennaUpDown = switching_times


def parse_sienna_thermal_multi_start(data: dict[str, Any]) -> SiennaThermalMultiStart:
    """Parse declared ThermalMultiStart properties into fixed slots.

    :param data: Schema-validated JSON object.
    :return: Typed ThermalMultiStart object.
    """
    return SiennaThermalMultiStart(id=get_required_value(data, 'id', 'ThermalMultiStart'), name=get_required_value(data, 'name', 'ThermalMultiStart'), available=get_required_value(data, 'available', 'ThermalMultiStart'), status=parse_sienna_operational_states(get_required_value(data, 'status', 'ThermalMultiStart')), commitment_mode=parse_sienna_commitment_modes(data.get('commitment_mode', 'UNDEFINED')), bus=get_required_value(data, 'bus', 'ThermalMultiStart'), active_power=get_required_value(data, 'active_power', 'ThermalMultiStart'), reactive_power=get_required_value(data, 'reactive_power', 'ThermalMultiStart'), rating=get_required_value(data, 'rating', 'ThermalMultiStart'), prime_mover_type=parse_sienna_prime_movers(get_required_value(data, 'prime_mover_type', 'ThermalMultiStart')), fuel=parse_sienna_thermal_fuels(get_required_value(data, 'fuel', 'ThermalMultiStart')), active_power_limits=parse_sienna_min_max(get_required_value(data, 'active_power_limits', 'ThermalMultiStart')), reactive_power_limits=parse_sienna_min_max(data.get('reactive_power_limits', dict())), ramp_limits=parse_sienna_up_down(data.get('ramp_limits', dict())), power_trajectory=parse_sienna_start_up_shut_down(data.get('power_trajectory', dict())), time_limits=parse_sienna_up_down(data.get('time_limits', dict())), start_time_limits=parse_sienna_start_up_stages(data.get('start_time_limits', dict())), start_types=get_required_value(data, 'start_types', 'ThermalMultiStart'), operation_cost=try_parse_sienna_union((parse_sienna_thermal_generation_cost, parse_sienna_market_bid_cost, parse_sienna_market_bid_time_series_cost, parse_sienna_import_export_time_series_cost), get_required_value(data, 'operation_cost', 'ThermalMultiStart')), base_power=get_required_value(data, 'base_power', 'ThermalMultiStart'), power_units=parse_sienna_unit_system(get_required_value(data, 'power_units', 'ThermalMultiStart')), time_at_status=data.get('time_at_status', None), dynamic_injector=data.get('dynamic_injector', None), switching_times=parse_sienna_up_down(data.get('switching_times', dict())))


def sienna_thermal_multi_start_to_json(value: SiennaThermalMultiStart) -> dict[str, Any]:
    """Write every ThermalMultiStart slot to explicit schema property names.

    :param value: Typed ThermalMultiStart object.
    :return: JSON object with declared schema properties.
    """
    return {'id': value.id, 'name': value.name, 'available': value.available,
            'status': sienna_operational_states_to_json(value.status),
            'commitment_mode': sienna_commitment_modes_to_json(value.commitment_mode), 'bus': value.bus,
            'active_power': value.active_power, 'reactive_power': value.reactive_power, 'rating': value.rating,
            'prime_mover_type': sienna_prime_movers_to_json(value.prime_mover_type),
            'fuel': sienna_thermal_fuels_to_json(value.fuel),
            'active_power_limits': sienna_min_max_to_json(value.active_power_limits),
            'reactive_power_limits': sienna_min_max_to_json(value.reactive_power_limits),
            'ramp_limits': sienna_up_down_to_json(value.ramp_limits),
            'power_trajectory': sienna_start_up_shut_down_to_json(value.power_trajectory),
            'time_limits': sienna_up_down_to_json(value.time_limits),
            'start_time_limits': sienna_start_up_stages_to_json(value.start_time_limits), 'start_types': value.start_types,
            'operation_cost': try_write_sienna_union((sienna_thermal_generation_cost_to_json, sienna_market_bid_cost_to_json, sienna_market_bid_time_series_cost_to_json, sienna_import_export_time_series_cost_to_json), value.operation_cost), 'base_power': value.base_power,
            'power_units': sienna_unit_system_to_json(value.power_units),
            'time_at_status': value.time_at_status, 'dynamic_injector': value.dynamic_injector,
            'switching_times': sienna_up_down_to_json(value.switching_times)}
