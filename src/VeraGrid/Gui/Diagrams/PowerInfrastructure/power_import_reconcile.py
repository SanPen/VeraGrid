# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Reuse existing OSM-derived devices without changing the live circuit."""

import json
import math
from typing import Any

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.Substation.voltage_level import VoltageLevel
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import active_topology


def osm_source_id(device: EditableDevice) -> str:
    """Read an OSM identifier from the original imported properties.

    :param device: Existing or newly imported device.
    :return: Source identifier, or an empty string if provenance is unavailable.
    """
    try:
        properties: Any = json.loads(device.comment)
    except (ValueError, TypeError):
        properties = None
    if isinstance(properties, dict):
        value: Any = properties.get('osm_id', None)
        if isinstance(value, (str, int)) and not isinstance(value, bool):
            return str(value)
        else:
            return ''
    else:
        return ''


class PowerImportPlan:
    """References to existing objects and incoming objects to skip."""

    __slots__ = ('existing', 'skipped')

    def __init__(self) -> None:
        """Initialize an empty reconciliation result.

        :return: None.
        """
        self.existing: dict[str, EditableDevice] = dict()
        self.skipped: set[str] = set()

    def reuse(self, source: EditableDevice, target: EditableDevice) -> None:
        """Mark an incoming object as already present in the target circuit.

        :param source: Object from the temporary imported circuit.
        :param target: Existing target object, never modified by this plan.
        :return: None.
        """
        self.existing[source.idtag] = target
        self.skipped.add(source.idtag)


def validate_assembled_power_import(imported: MultiCircuit, target: MultiCircuit, plan: PowerImportPlan) -> None:
    """Reject an assembled import if the resulting project would have multiple active islands.

    :param imported: Reconciled assembled circuit.
    :param target: Existing project, which is not modified.
    :param plan: Reconciliation plan describing reused devices.
    :return: None.
    :raises ValueError: If the proposed merge would leave multiple electrical islands.
    """
    topology = active_topology(target, False, False)
    eligible: set[str] = {bus.idtag for bus in target.buses if bus.active}
    for bus in imported.buses:
        if bus.idtag not in plan.skipped and bus.active:
            eligible.add(bus.idtag)
            topology[bus.idtag]
        else:
            pass
    for group in (imported.get_lines(), imported.get_transformers2w()):
        for branch in group:
            if (branch.idtag not in plan.skipped and branch.active and branch.bus_from is not None
                    and branch.bus_to is not None and branch.bus_from.idtag in eligible
                    and branch.bus_to.idtag in eligible):
                topology.union(branch.bus_from.idtag, branch.bus_to.idtag)
            else:
                pass
    components: int = len({topology[bus_id] for bus_id in eligible})
    if components != 1:
        raise ValueError(f'The existing project and imported grid would contain {components} active electrical islands. '
                         'Import into a new empty project or connect the existing network first; existing data was not changed.')
    else:
        pass


def resolve_import_bus(plan: PowerImportPlan, bus: Bus) -> Bus:
    """Resolve a new device's bus without overriding a changed nominal voltage.

    :param plan: Existing-object mappings.
    :param bus: Temporary imported bus.
    :return: Existing bus when compatible, otherwise the temporary bus.
    :raises ValueError: If an existing bus was edited to a conflicting voltage.
    """
    mapped: EditableDevice | None = plan.existing.get(bus.idtag, None)
    if isinstance(mapped, Bus):
        if bus.is_dc != mapped.is_dc:
            raise ValueError(f'Existing bus {mapped.name} has a different AC/DC type than new OSM equipment')
        elif bus.Vnom > 0.0 and mapped.Vnom > 0.0 and not math.isclose(bus.Vnom, mapped.Vnom, rel_tol=0.001, abs_tol=0.001):
            raise ValueError(f'Existing bus {mapped.name} has {mapped.Vnom:g} kV, but new OSM equipment needs {bus.Vnom:g} kV')
        else:
            return mapped
    else:
        return bus


def reconcile_power_import(imported: MultiCircuit, target: MultiCircuit, logger: Logger) -> PowerImportPlan:
    """Rebind new equipment to existing imported objects without changing them.

    Stable import IDs are preferred. Legacy OSM records are matched by their
    original source ID stored in the comment; unknown provenance is not guessed.
    Time axes and time-series profiles are never read or compared.
    Line IDs identify a whole OSM way. If geometry differs and an existing
    fragment has that source ID, the new fragment is conservatively skipped.

    :param imported: Temporary circuit; its new objects may be rebound.
    :param target: Current circuit, which is never modified by reconciliation.
    :param logger: Import log.
    :return: Objects to reuse and skip during the subsequent transfer.
    :raises ValueError: If existing matches are ambiguous or IDs conflict.
    """
    plan: PowerImportPlan = PowerImportPlan()
    target_ids, target_ids_valid = target.get_all_elements_dict()
    if not target_ids_valid:
        raise ValueError('The current circuit contains duplicate device IDs')
    else:
        pass
    target_groups = (target.substations, target.get_generators(), target.get_lines(), target.get_hvdc(),
                     target.get_transformers2w(), target.get_transformers3w(), target.get_switches(),
                     target.get_shunts(), target.get_controllable_shunts())
    imported_groups = (imported.substations, imported.get_generators(), imported.get_lines(), imported.get_hvdc(),
                       imported.get_transformers2w(), imported.get_transformers3w(), imported.get_switches(),
                       imported.get_shunts(), imported.get_controllable_shunts())
    legacy: dict[tuple[DeviceType, str], list[EditableDevice]] = dict()
    legacy_endpoints: dict[tuple[float, float], list[Substation]] = dict()
    for site in target.substations:
        if site.comment == 'Synthetic geographic endpoint; electrical connectivity requires verification.':
            position: tuple[float, float] = (round(site.longitude, 7), round(site.latitude, 7))
            legacy_endpoints.setdefault(position, list()).append(site)
        else:
            pass
    for group in target_groups:
        for device in group:
            source_id: str = osm_source_id(device)
            if source_id:
                legacy.setdefault((device.device_type, source_id), list()).append(device)
            else:
                pass
    # The map's substation merge keeps source codes on the surviving object.
    for site in target.substations:
        if osm_source_id(site):
            for token in site.code.split(','):
                code: str = token.strip()
                if code.isdecimal():
                    candidates = legacy.setdefault((DeviceType.SubstationDevice, code), list())
                    if site not in candidates:
                        candidates.append(site)
                    else:
                        pass
                else:
                    pass
        else:
            pass
    for group in imported_groups:
        for device in group:
            existing: EditableDevice | None = target_ids.get(device.idtag, None)
            if existing is not None and existing.device_type != device.device_type:
                raise ValueError(f'Import ID conflicts with an existing {existing.device_type.value}')
            else:
                pass
            source_id = osm_source_id(device)
            candidates: list[EditableDevice] = legacy.get((device.device_type, source_id), list()) if source_id else list()
            if existing is None and candidates:
                if len(candidates) == 1 or device.device_type in (DeviceType.LineDevice, DeviceType.HVDCLineDevice):
                    existing = candidates[0]
                    if device.device_type in (DeviceType.LineDevice, DeviceType.HVDCLineDevice):
                        logger.add_warning('OSM line has existing fragments; possible new or changed geometry was skipped',
                                           device=source_id)
                    else:
                        pass
                else:
                    raise ValueError(f'Multiple existing OSM objects match {device.device_type.value} {source_id}')
            else:
                pass
            if (existing is None and isinstance(device, Substation)
                    and device.comment == 'Synthetic geographic endpoint; electrical connectivity requires verification.'):
                position = (round(device.longitude, 7), round(device.latitude, 7))
                endpoint_matches: list[Substation] = legacy_endpoints.get(position, list())
                if len(endpoint_matches) == 1:
                    existing = endpoint_matches[0]
                elif len(endpoint_matches) > 1:
                    raise ValueError('Multiple existing OSM endpoints have the same coordinates')
                else:
                    pass
            else:
                pass
            if existing is not None:
                plan.reuse(device, existing)
                logger.add_info('Retained existing OSM object', device=existing.name, value=source_id)
                if device.device_type in (DeviceType.LineDevice, DeviceType.HVDCLineDevice):
                    for location in device.locations.data:
                        plan.skipped.add(location.idtag)
                elif device.device_type == DeviceType.Transformer3WDevice:
                    plan.skipped.add(device.bus0.idtag)
                    for winding in (device.winding1, device.winding2, device.winding3):
                        plan.skipped.add(winding.idtag)
                else:
                    pass
            else:
                pass
    # Reuse levels and buses associated with an existing imported station.
    for level in imported.voltage_levels:
        site: Substation | None = plan.existing.get(level.substation.idtag, None) if level.substation is not None else None
        old: EditableDevice | None = target_ids.get(level.idtag, None)
        if old is not None and not isinstance(old, VoltageLevel):
            raise ValueError('Import voltage-level ID conflicts with an existing device')
        elif old is None and isinstance(site, Substation):
            matches: list[VoltageLevel] = [item for item in target.voltage_levels
                                           if item.substation is site and item.Vnom == level.Vnom]
            if len(matches) == 1:
                old = matches[0]
            elif len(matches) > 1:
                raise ValueError(f'Multiple existing voltage levels match {site.name} at {level.Vnom:g} kV')
            else:
                pass
        else:
            pass
        if isinstance(old, VoltageLevel):
            plan.reuse(level, old)
        elif isinstance(site, Substation):
            level.substation = site
        else:
            pass
    for bus in imported.buses:
        if bus.idtag not in plan.skipped:
            site = plan.existing.get(bus.substation.idtag, None) if bus.substation is not None else None
            level = plan.existing.get(bus.voltage_level.idtag, None) if bus.voltage_level is not None else None
            old = target_ids.get(bus.idtag, None)
            if old is not None and not isinstance(old, Bus):
                raise ValueError('Import bus ID conflicts with an existing device')
            elif old is None and isinstance(level, VoltageLevel):
                matches_bus: list[Bus] = [item for item in target.buses
                                          if item.voltage_level is level and item.is_dc == bus.is_dc]
                if len(matches_bus) == 1:
                    old = matches_bus[0]
                elif len(matches_bus) > 1:
                    raise ValueError(f'Multiple existing buses match voltage level {level.name}')
                else:
                    pass
            else:
                pass
            if isinstance(old, Bus):
                plan.reuse(bus, old)
            else:
                if isinstance(site, Substation):
                    bus.substation = site
                else:
                    pass
                if isinstance(level, VoltageLevel):
                    bus.voltage_level = level
                else:
                    pass
        else:
            pass
    # Inferred transformers have no OSM ID; preserve an existing connection
    # before checking whether newly connected equipment has matching voltages.
    for transformer in imported.get_transformers2w():
        if transformer.idtag not in plan.skipped and transformer.comment.startswith('Inferred from line voltage levels'):
            mapped_from = plan.existing.get(transformer.bus_from.idtag, transformer.bus_from)
            mapped_to = plan.existing.get(transformer.bus_to.idtag, transformer.bus_to)
            for existing_transformer in target.get_transformers2w():
                if ((mapped_from is existing_transformer.bus_from and mapped_to is existing_transformer.bus_to)
                        or (mapped_from is existing_transformer.bus_to and mapped_to is existing_transformer.bus_from)):
                    plan.reuse(transformer, existing_transformer)
                    break
                else:
                    pass
            if transformer.idtag not in plan.skipped:
                for existing_transformer3 in target.get_transformers3w():
                    terminals: tuple[Bus, Bus, Bus] = (existing_transformer3.bus1, existing_transformer3.bus2,
                                                       existing_transformer3.bus3)
                    if mapped_from in terminals and mapped_to in terminals:
                        plan.reuse(transformer, existing_transformer3)
                        break
                    else:
                        pass
            else:
                pass
        else:
            pass
    # Rebind only new devices; existing objects retain all of their edits.
    for group in (imported.get_lines(), imported.get_hvdc(), imported.get_transformers2w(), imported.get_switches()):
        for branch in group:
            if branch.idtag not in plan.skipped:
                if branch.bus_from is not None:
                    branch.bus_from = resolve_import_bus(plan, branch.bus_from)
                else:
                    pass
                if branch.bus_to is not None:
                    branch.bus_to = resolve_import_bus(plan, branch.bus_to)
                else:
                    pass
            else:
                pass
    for transformer in imported.get_transformers3w():
        if transformer.idtag not in plan.skipped:
            for index in (1, 2, 3):
                bus = (transformer.bus1, transformer.bus2, transformer.bus3)[index - 1]
                if bus is not None:
                    mapped: Bus = resolve_import_bus(plan, bus)
                    if index == 1:
                        transformer.bus1 = mapped
                    elif index == 2:
                        transformer.bus2 = mapped
                    else:
                        transformer.bus3 = mapped
                else:
                    pass
        else:
            pass
    for group in (imported.get_generators(), imported.get_shunts(), imported.get_controllable_shunts()):
        for injection in group:
            if injection.idtag not in plan.skipped and injection.bus is not None:
                injection.bus = resolve_import_bus(plan, injection.bus)
            else:
                pass
    for technology in imported.technologies:
        matches_technology = [item for item in target.technologies if item.code == technology.code and item.code]
        if len(matches_technology) == 1:
            plan.reuse(technology, matches_technology[0])
        else:
            pass
    for generator in imported.get_generators():
        if generator.idtag not in plan.skipped:
            for association in list(generator.technologies.data.values()):
                mapped = plan.existing.get(association.api_object.idtag, None)
                if mapped is not None:
                    generator.technologies.remove(association)
                    association.api_object = mapped
                    generator.technologies.add(association)
                else:
                    pass
        else:
            pass
    used_technologies: set[str] = set()
    for generator in imported.get_generators():
        if generator.idtag not in plan.skipped:
            for association in generator.technologies.data.values():
                if association.api_object is not None:
                    used_technologies.add(association.api_object.idtag)
                else:
                    pass
        else:
            pass
    for technology in imported.technologies:
        if technology.idtag not in used_technologies:
            plan.skipped.add(technology.idtag)
        else:
            pass
    # Do not add orphan synthetic endpoints for fragments that were skipped.
    referenced_buses: set[str] = set()
    for group in (imported.get_lines(), imported.get_hvdc(), imported.get_transformers2w(), imported.get_switches()):
        for branch in group:
            if branch.idtag not in plan.skipped:
                if branch.bus_from is not None:
                    referenced_buses.add(branch.bus_from.idtag)
                else:
                    pass
                if branch.bus_to is not None:
                    referenced_buses.add(branch.bus_to.idtag)
                else:
                    pass
            else:
                pass
    for transformer in imported.get_transformers3w():
        if transformer.idtag not in plan.skipped:
            for bus in (transformer.bus0, transformer.bus1, transformer.bus2, transformer.bus3):
                if bus is not None:
                    referenced_buses.add(bus.idtag)
                else:
                    pass
        else:
            pass
    for group in (imported.get_generators(), imported.get_shunts(), imported.get_controllable_shunts()):
        for injection in group:
            if injection.idtag not in plan.skipped and injection.bus is not None:
                referenced_buses.add(injection.bus.idtag)
            else:
                pass
    buses_by_site: dict[str, list[Bus]] = dict()
    levels_by_site: dict[str, list[VoltageLevel]] = dict()
    for bus in imported.buses:
        if bus.substation is not None:
            buses_by_site.setdefault(bus.substation.idtag, list()).append(bus)
        else:
            pass
    for level in imported.voltage_levels:
        if level.substation is not None:
            levels_by_site.setdefault(level.substation.idtag, list()).append(level)
        else:
            pass
    for site in imported.substations:
        if (site.idtag not in plan.skipped
                and site.comment == 'Synthetic geographic endpoint; electrical connectivity requires verification.'):
            site_buses: list[Bus] = buses_by_site.get(site.idtag, list())
            for bus in site_buses:
                if bus.substation is site and bus.idtag not in referenced_buses:
                    plan.skipped.add(bus.idtag)
                else:
                    pass
            for level in levels_by_site.get(site.idtag, list()):
                if (level.substation is site and not any(bus.voltage_level is level and bus.idtag not in plan.skipped
                                                         for bus in site_buses)):
                    plan.skipped.add(level.idtag)
                else:
                    pass
            if not any(bus.substation is site and bus.idtag not in plan.skipped for bus in site_buses):
                plan.skipped.add(site.idtag)
            else:
                pass
        else:
            pass
    return plan
