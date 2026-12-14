# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Build a static circuit from an already parsed PLEXOS project."""

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Aggregation.zone import Zone
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.others.plx_parser import PlxModel, PlxNode, PlxRegion, PlxZone


def import_plexos_model(model: PlxModel, logger: Logger) -> MultiCircuit:
    """Convert project topology and static values without inventing result profiles.

    :param model: Parsed PLEXOS model.
    :param logger: Destination for limitations and missing connections.
    :return: Circuit containing the supported project objects.
    """
    circuit: MultiCircuit = MultiCircuit(name=model.name or "Grid from PLEXOS model")
    buses: dict[str, Bus] = dict()
    areas: dict[str, Area] = dict()
    zones: dict[str, Zone] = dict()
    logger.add_warning("PLEXOS results were not supplied; dispatch and time-series profiles are unavailable")
    logger.add_warning("PLEXOS model-only import uses static values; project input profiles are not imported")
    for name, node in model.nodes.items():
        area_name: str = node.region.name if isinstance(node.region, PlxRegion) else str(node.region)
        zone_name: str = node.zone.name if isinstance(node.zone, PlxZone) else str(node.zone)
        area: Area | None = areas.get(area_name, None)
        if area is None and area_name:
            area = Area(name=area_name)
            areas[area_name] = area
            circuit.add_area(area)
        else:
            pass
        zone: Zone | None = zones.get(zone_name, None)
        if zone is None and zone_name:
            zone = Zone(name=zone_name)
            zones[zone_name] = zone
            circuit.add_zone(zone)
        else:
            pass
        bus: Bus = Bus(name=name, Vnom=node.voltage, latitude=node.latitude, longitude=node.longitude,
                       area=area, zone=zone)
        buses[name] = bus
        circuit.add_bus(bus)
        if node.load != 0:
            circuit.add_load(bus, Load(name="Load@" + name, P=node.load, Q=0.0))
        else:
            pass

    if circuit.loads:
        logger.add_warning("PLEXOS fixed loads have no reactive power value; imported load Q is set to zero")
    else:
        pass

    for name, generator in model.generators.items():
        node: PlxNode | None = generator.node
        bus = buses.get(node.name, None) if isinstance(node, PlxNode) else None
        if bus is None:
            logger.add_warning("PLEXOS generator has no connected node", device=name)
        else:
            circuit.add_generator(bus, Generator(name=name, Pmin=generator.p_min, Pmax=generator.p_max))

    for name, line in model.lines.items():
        bus_from: Bus | None = buses.get(line.node_from.name, None) if isinstance(line.node_from, PlxNode) else None
        bus_to: Bus | None = buses.get(line.node_to.name, None) if isinstance(line.node_to, PlxNode) else None
        if bus_from is None or bus_to is None:
            logger.add_warning("PLEXOS line has missing endpoints", device=name)
        else:
            circuit.add_line(Line(bus_from=bus_from, bus_to=bus_to, name=name, active=bool(line.units),
                                  r=line.r, x=line.x, rate=line.rate_max))

    for name, transformer in model.transformers.items():
        bus_from = buses.get(transformer.node_from.name, None) if isinstance(transformer.node_from, PlxNode) else None
        bus_to = buses.get(transformer.node_to.name, None) if isinstance(transformer.node_to, PlxNode) else None
        if bus_from is None or bus_to is None:
            logger.add_warning("PLEXOS transformer has missing endpoints", device=name)
        else:
            circuit.add_transformer2w(Transformer2W(bus_from=bus_from, bus_to=bus_to, name=name,
                                                    active=bool(transformer.units), r=transformer.r,
                                                    x=transformer.x, rate=transformer.rate_max))
    return circuit
