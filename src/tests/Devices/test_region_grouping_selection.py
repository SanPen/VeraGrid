# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import DeviceType


def _build_grouped_grid() -> tuple[
    dev.MultiCircuit,
    dev.Country,
    dev.Community,
    dev.Region,
    dev.Municipality,
    list[dev.Substation],
    list[dev.Bus],
]:
    """
    Build a MultiCircuit with multiple substations sharing country, community, region, and municipality.

    :return: Tuple of (grid, country, community, region, municipality, substations_in_group, buses_in_group).
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()

    country_es: dev.Country = dev.Country(name="España")
    country_fr: dev.Country = dev.Country(name="France")
    grid.add_country(country_es)
    grid.add_country(country_fr)

    comm_cat: dev.Community = dev.Community(name="Catalunya", country=country_es)
    comm_mad: dev.Community = dev.Community(name="Madrid", country=country_es)
    grid.add_community(comm_cat)
    grid.add_community(comm_mad)

    reg_bcn: dev.Region = dev.Region(name="Barcelona", community=comm_cat)
    reg_gir: dev.Region = dev.Region(name="Girona", community=comm_cat)
    grid.add_region(reg_bcn)
    grid.add_region(reg_gir)

    mun_bcn: dev.Municipality = dev.Municipality(name="Barcelona City", region=reg_bcn)
    mun_sab: dev.Municipality = dev.Municipality(name="Sabadell", region=reg_bcn)
    grid.add_municipality(mun_bcn)
    grid.add_municipality(mun_sab)

    se1: dev.Substation = dev.Substation(
        name="SE1", country=country_es, community=comm_cat, region=reg_bcn, municipality=mun_bcn
    )
    se2: dev.Substation = dev.Substation(
        name="SE2", country=country_es, community=comm_cat, region=reg_bcn, municipality=mun_bcn
    )
    se3: dev.Substation = dev.Substation(
        name="SE3", country=country_es, community=comm_cat, region=reg_bcn, municipality=mun_sab
    )
    se4: dev.Substation = dev.Substation(
        name="SE4", country=country_es, community=comm_mad
    )
    se_fr: dev.Substation = dev.Substation(
        name="SE_FR", country=country_fr
    )

    for se in [se1, se2, se3, se4, se_fr]:
        grid.add_substation(se)

    bus1: dev.Bus = dev.Bus(name="B1", substation=se1)
    bus2: dev.Bus = dev.Bus(name="B2", substation=se2)
    bus3: dev.Bus = dev.Bus(name="B3", substation=se3)
    bus4: dev.Bus = dev.Bus(name="B4", substation=se4)
    bus_fr: dev.Bus = dev.Bus(name="B_FR", substation=se_fr)

    for bus in [bus1, bus2, bus3, bus4, bus_fr]:
        grid.add_bus(bus)

    return grid, country_es, comm_cat, reg_bcn, mun_bcn, [se1, se2, se3, se4], [bus1, bus2, bus3, bus4]


def test_get_substations_set_from_grouping_returns_all_matches() -> None:
    """
    Verify get_substations_set_from_grouping returns all substations for country, community, region, and municipality.

    :return: None
    """
    grid, country_es, comm_cat, reg_bcn, mun_bcn, se_es, _ = _build_grouped_grid()

    assert grid.get_substations_set_from_grouping([country_es]) == set(se_es)
    assert grid.get_substations_set_from_grouping([comm_cat]) == set(se_es[:3])
    assert grid.get_substations_set_from_grouping([reg_bcn]) == set(se_es[:3])
    assert grid.get_substations_set_from_grouping([mun_bcn]) == set(se_es[:2])


def test_get_buses_from_objects_and_slice_buses_for_groupings() -> None:
    """
    Verify get_buses_from_objects and slice_buses preserve all substations and buses in a selected grouping.

    :return: None
    """
    grid, country_es, comm_cat, reg_bcn, mun_bcn, se_es, buses_es = _build_grouped_grid()

    buses_country: set[dev.Bus] = grid.get_buses_from_objects(
        elements=[country_es], dtype=DeviceType.CountryDevice
    )
    assert buses_country == set(buses_es)

    buses_comm: set[dev.Bus] = grid.get_buses_from_objects(
        elements=[comm_cat], dtype=DeviceType.CommunityDevice
    )
    assert buses_comm == set(buses_es[:3])

    buses_reg: set[dev.Bus] = grid.get_buses_from_objects(
        elements=[reg_bcn], dtype=DeviceType.RegionDevice
    )
    assert buses_reg == set(buses_es[:3])

    buses_mun: set[dev.Bus] = grid.get_buses_from_objects(
        elements=[mun_bcn], dtype=DeviceType.MunicipalityDevice
    )
    assert buses_mun == set(buses_es[:2])

    subgrid: dev.MultiCircuit = grid.slice_buses(buses=list(buses_country))
    assert set(subgrid.get_buses()) == set(buses_es)
    assert set(subgrid.get_substations()) == set(se_es)
