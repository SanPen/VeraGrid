# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import pytest

import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import ZonalGrouping, ResultTypes, OpfDispatchMode
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver
from VeraGridEngine.Simulations.OPF.opf_ts_driver import OptimalPowerFlowTimeSeriesDriver


def _build_two_country_grid() -> dev.MultiCircuit:
    """
    Build a 3-bus, 2-country grid with an intra-country bottleneck and an inter-country tie.

    :return: MultiCircuit
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=2, step_length=1, step_unit="h")

    country_a: dev.Country = dev.Country(name="Country A")
    country_b: dev.Country = dev.Country(name="Country B")
    grid.add_country(country_a)
    grid.add_country(country_b)

    bus1: dev.Bus = grid.add_bus(dev.Bus(name="A1", Vnom=110.0, is_slack=True, country=country_a))
    bus2: dev.Bus = grid.add_bus(dev.Bus(name="A2", Vnom=110.0, country=country_a))
    bus3: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, country=country_b))

    # Tight intra-country line (10 MW) vs 30 MW inter-country tie.
    grid.add_line(dev.Line(bus_from=bus1, bus_to=bus2, r=0.01, x=0.1, rate=10.0))
    grid.add_line(dev.Line(bus_from=bus2, bus_to=bus3, r=0.01, x=0.1, rate=30.0))

    # Two generators in Country A (cheap + mid-cost) and one expensive generator in Country B.
    grid.add_generator(bus1, dev.Generator(name="Gen_A_cheap", enabled_dispatch=True, Pmax=50.0, Cost=10.0))
    grid.add_generator(bus2, dev.Generator(name="Gen_A_mid", enabled_dispatch=True, Pmax=40.0, Cost=20.0))
    grid.add_generator(bus3, dev.Generator(name="Gen_B_exp", enabled_dispatch=True, Pmax=100.0, Cost=50.0))

    load_a: dev.Load = dev.Load(name="Load_A", P=20.0, Cost=1000.0)
    load_a.P_prof = np.array([20.0, 20.0])
    grid.add_load(bus2, load_a)

    load_b: dev.Load = dev.Load(name="Load_B", P=50.0, Cost=1000.0)
    load_b.P_prof = np.array([50.0, 50.0])
    grid.add_load(bus3, load_b)

    return grid


def test_zonal_grouping_country_preserves_generators_and_collapses_intrazone() -> None:
    """
    Verify Country grouping collapses intra-country lines, keeps inter-country flow,
    preserves individual generator dispatch/curtailment, and yields zonal prices.

    :return: None
    """
    grid: dev.MultiCircuit = _build_two_country_grid()

    # Nodal OPF: intra-country line binds at 10 MW, forcing Gen_A_mid to dispatch.
    nodal_driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.NoGrouping),
    )
    nodal_driver.run()
    assert np.all(nodal_driver.results.converged)
    assert np.isclose(nodal_driver.results.Sf[0, 0], 10.0)

    # Country-grouped OPF: intra-country line is collapsed (flow=0),
    # Gen_A_cheap sends 50 MW (20 MW local + 30 MW export to Country B),
    # Gen_A_mid is economically curtailed (0 MW out of 40 MW), and Gen_B_exp covers 20 MW.
    zonal_driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.Country),
    )
    zonal_driver.run()
    assert np.all(zonal_driver.results.converged)

    # Intra-country branch flow is 0; inter-country branch flow is at 30 MW limit.
    assert np.allclose(zonal_driver.results.Sf[:, 0], 0.0)
    assert np.allclose(zonal_driver.results.Sf[:, 1], 30.0)

    # Individual generator dispatch is preserved (3 generators).
    assert zonal_driver.results.generator_power.shape == (2, 3)
    assert np.allclose(zonal_driver.results.generator_power[0, :], [50.0, 0.0, 20.0])

    # Buses in Country A share the same zonal marginal price; Country B has its own price.
    prices: np.ndarray = zonal_driver.results.bus_shadow_prices[0, :]
    assert np.isclose(prices[0], prices[1])
    assert np.isclose(prices[2], 50.0)
    assert prices[0] < prices[2]

    # Snapshot driver also works with Country grouping.
    snap_driver: OptimalPowerFlowDriver = OptimalPowerFlowDriver(
        grid=grid,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.Country),
    )
    snap_driver.run()
    assert snap_driver.results.converged
    assert np.allclose(snap_driver.results.generator_power, [50.0, 0.0, 20.0])


@pytest.mark.parametrize(
    "grouping",
    [
        ZonalGrouping.Area,
        ZonalGrouping.Zone,
        ZonalGrouping.Country,
        ZonalGrouping.Region,
        ZonalGrouping.Community,
        ZonalGrouping.Municipality,
        ZonalGrouping.Substation,
        ZonalGrouping.VoltageLevel,
    ],
)
def test_zonal_grouping_supports_all_groupable_entities(grouping: ZonalGrouping) -> None:
    """
    Verify every groupable entity in ZonalGrouping runs cleanly in Linear OPF.

    :param grouping: ZonalGrouping mode to test
    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    area1: dev.Area = dev.Area(name="Area1")
    area2: dev.Area = dev.Area(name="Area2")
    zone1: dev.Zone = dev.Zone(name="Zone1")
    zone2: dev.Zone = dev.Zone(name="Zone2")
    country1: dev.Country = dev.Country(name="Country1")
    country2: dev.Country = dev.Country(name="Country2")
    comm1: dev.Community = dev.Community(name="Comm1", country=country1)
    comm2: dev.Community = dev.Community(name="Comm2", country=country2)
    reg1: dev.Region = dev.Region(name="Reg1", community=comm1)
    reg2: dev.Region = dev.Region(name="Reg2", community=comm2)
    mun1: dev.Municipality = dev.Municipality(name="Mun1", region=reg1)
    mun2: dev.Municipality = dev.Municipality(name="Mun2", region=reg2)
    sub1: dev.Substation = dev.Substation(name="Sub1", area=area1, zone=zone1, country=country1,
                                        community=comm1, region=reg1, municipality=mun1)
    sub2: dev.Substation = dev.Substation(name="Sub2", area=area2, zone=zone2, country=country2,
                                        community=comm2, region=reg2, municipality=mun2)
    vl1: dev.VoltageLevel = dev.VoltageLevel(name="VL1", substation=sub1)
    vl2: dev.VoltageLevel = dev.VoltageLevel(name="VL2", substation=sub2)

    grid.add_area(area1)
    grid.add_area(area2)
    grid.add_zone(zone1)
    grid.add_zone(zone2)
    grid.add_country(country1)
    grid.add_country(country2)
    grid.add_community(comm1)
    grid.add_community(comm2)
    grid.add_region(reg1)
    grid.add_region(reg2)
    grid.add_municipality(mun1)
    grid.add_municipality(mun2)
    grid.add_substation(sub1)
    grid.add_substation(sub2)
    grid.add_voltage_level(vl1)
    grid.add_voltage_level(vl2)

    bus1: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, is_slack=True, substation=sub1, voltage_level=vl1))
    bus2: dev.Bus = grid.add_bus(dev.Bus(name="B2", Vnom=110.0, substation=sub2, voltage_level=vl2))
    grid.add_hvdc(dev.HvdcLine(bus_from=bus1, bus_to=bus2, rate=25.0))

    grid.add_generator(bus1, dev.Generator(name="G1", enabled_dispatch=True, Pmax=100.0, Cost=10.0))
    grid.add_generator(bus2, dev.Generator(name="G2", enabled_dispatch=True, Pmax=100.0, Cost=40.0))
    load2: dev.Load = dev.Load(name="L2", P=40.0, Cost=1000.0)
    load2.P_prof = np.array([40.0])
    grid.add_load(bus2, load2)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=grouping),
    )
    driver.run()
    assert np.all(driver.results.converged)
    assert np.allclose(driver.results.generator_power[0, :], [25.0, 15.0])
    assert np.allclose(driver.results.hvdc_Pf[0, :], [25.0])


def test_inter_zonal_exchange_with_and_without_market_grouping() -> None:
    """
    Verify InterZonalExchange works for any grouping (e.g. Country) regardless of
    whether the OPF was solved with NoGrouping or Country grouping.

    :return: None
    """
    grid: dev.MultiCircuit = _build_two_country_grid()

    # 1. Solve with NoGrouping (full nodal DC-OPF), then query Country exchange.
    nodal_ts: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.NoGrouping),
    )
    nodal_ts.run()
    assert np.all(nodal_ts.results.converged)

    nodal_country_tbl = nodal_ts.results.get_inter_spatial_grouping_exchange_by_grouping(
        grid=grid,
        grouping=ZonalGrouping.Country,
    )
    assert list(nodal_country_tbl.cols_c) == ["Country A -> Country B"]
    assert np.allclose(nodal_country_tbl.data[:, 0], [30.0, 30.0])

    # Snapshot with NoGrouping -> query Country exchange matrix.
    nodal_snap: OptimalPowerFlowDriver = OptimalPowerFlowDriver(
        grid=grid,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.NoGrouping),
    )
    nodal_snap.run()
    snap_country_tbl = nodal_snap.results.get_inter_spatial_grouping_exchange_by_grouping(
        grid=grid,
        grouping=ZonalGrouping.Country,
    )
    assert np.allclose(np.asarray(snap_country_tbl.data, dtype=float), [[0.0, 30.0], [-30.0, 0.0]])

    # 2. Solve with Country grouping, then check mdl(ResultTypes.InterSpatialGroupingExchange).
    zonal_ts: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.Country),
    )
    zonal_ts.run()
    zonal_tbl = zonal_ts.results.mdl(ResultTypes.InterSpatialGroupingExchange)
    assert list(zonal_tbl.cols_c) == ["Country A -> Country B"]
    assert np.allclose(zonal_tbl.data[:, 0], [30.0, 30.0])

    zonal_snap: OptimalPowerFlowDriver = OptimalPowerFlowDriver(
        grid=grid,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.Country),
    )
    zonal_snap.run()
    zonal_snap_tbl = zonal_snap.results.mdl(ResultTypes.InterSpatialGroupingExchange)
    assert np.allclose(np.asarray(zonal_snap_tbl.data, dtype=float), [[0.0, 30.0], [-30.0, 0.0]])


def test_zonal_grouping_ungrouped_fallback_and_vsc() -> None:
    """
    Verify unassigned buses fall back to an Ungrouped zone with warning and VSC links transfer power.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    country_a: dev.Country = dev.Country(name="Country A")
    grid.add_country(country_a)

    bus_ac1: dev.Bus = grid.add_bus(dev.Bus(name="AC1", Vnom=110.0, is_slack=True, country=country_a))
    bus_dc1: dev.Bus = grid.add_bus(dev.Bus(name="DC1", Vnom=110.0, is_dc=True, country=country_a))
    # bus_ac2 has no country -> placed in "Ungrouped" zone.
    bus_ac2: dev.Bus = grid.add_bus(dev.Bus(name="AC2", Vnom=110.0))

    grid.add_vsc(dev.VSC(bus_from=bus_ac1, bus_to=bus_dc1, rate=50.0))
    grid.add_vsc(dev.VSC(bus_from=bus_dc1, bus_to=bus_ac2, rate=20.0))

    grid.add_generator(bus_ac1, dev.Generator(name="G1", enabled_dispatch=True, Pmax=100.0, Cost=10.0))
    grid.add_generator(bus_ac2, dev.Generator(name="G2", enabled_dispatch=True, Pmax=100.0, Cost=60.0))
    load2: dev.Load = dev.Load(name="L2", P=35.0, Cost=1000.0)
    load2.P_prof = np.array([35.0])
    grid.add_load(bus_ac2, load2)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.Country),
    )
    driver.run()
    assert np.all(driver.results.converged)
    # Intra-zone VSC (AC1->DC1) is collapsed (0 MW); inter-zone VSC (DC1->AC2) transfers 20 MW.
    assert np.allclose(driver.results.vsc_Pf[0, :], [0.0, 20.0])
    assert np.allclose(driver.results.generator_power[0, :], [20.0, 15.0])

    exch_tbl = driver.results.mdl(ResultTypes.InterSpatialGroupingExchange)
    assert list(exch_tbl.cols_c) == ["Country A -> Ungrouped"]
    assert np.allclose(exch_tbl.data[:, 0], [20.0])


def test_zonal_grouping_unit_commitment_and_battery() -> None:
    """
    Verify UnitCommitment conditional zonal shadow prices and Battery storage under Country grouping.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=2, step_length=1, step_unit="h")

    country_a: dev.Country = dev.Country(name="Country A")
    country_b: dev.Country = dev.Country(name="Country B")
    grid.add_country(country_a)
    grid.add_country(country_b)

    bus1: dev.Bus = grid.add_bus(dev.Bus(name="A1", Vnom=110.0, is_slack=True, country=country_a))
    bus2: dev.Bus = grid.add_bus(dev.Bus(name="A2", Vnom=110.0, country=country_a))
    bus3: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, country=country_b))

    grid.add_line(dev.Line(bus_from=bus1, bus_to=bus2, r=0.01, x=0.1, rate=5.0))
    grid.add_line(dev.Line(bus_from=bus2, bus_to=bus3, r=0.01, x=0.1, rate=15.0))

    grid.add_generator(bus1, dev.Generator(name="G_A", enabled_dispatch=True, Pmin=5.0, Pmax=50.0, Cost=12.0))
    grid.add_generator(bus3, dev.Generator(name="G_B", enabled_dispatch=True, Pmin=0.0, Pmax=100.0, Cost=45.0))

    batt: dev.Battery = dev.Battery(
        name="Batt_A",
        enabled_dispatch=True,
        Pmax=10.0,
        Pmin=-10.0,
        Enom=20.0,
        min_soc=0.0,
        max_soc=1.0,
        charge_efficiency=1.0,
        discharge_efficiency=1.0,
    )
    batt.soc_0 = 0.0
    grid.add_battery(bus2, batt)

    load_b: dev.Load = dev.Load(name="Load_B", P=25.0, Cost=1000.0)
    load_b.P_prof = np.array([25.0, 25.0])
    grid.add_load(bus3, load_b)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(
            zonal_grouping=ZonalGrouping.Country,
            dispatch_mode=OpfDispatchMode.UnitCommitment,
        ),
    )
    driver.run()
    assert np.all(driver.results.converged)
    # Country A buses share conditional shadow price; Country B has its own shadow price.
    assert np.isclose(driver.results.bus_shadow_prices[0, 0], driver.results.bus_shadow_prices[0, 1])
    assert np.isclose(driver.results.bus_shadow_prices[0, 2], 45.0)
    # Inter-country tie is at 15 MW limit.
    assert np.allclose(driver.results.Sf[:, 1], 15.0)


def test_zonal_grouping_with_hydro() -> None:
    """
    Verify hydro reservoirs and turbines work with Country zonal grouping.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=2, step_length=1, step_unit="h")

    country_a: dev.Country = dev.Country(name="Country A")
    country_b: dev.Country = dev.Country(name="Country B")
    grid.add_country(country_a)
    grid.add_country(country_b)

    bus1: dev.Bus = grid.add_bus(dev.Bus(name="A1", Vnom=110.0, is_slack=True, country=country_a))
    bus2: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, country=country_b))
    grid.add_line(dev.Line(bus_from=bus1, bus_to=bus2, r=0.01, x=0.1, rate=20.0))

    plant: dev.FluidNode = dev.FluidNode(name="Res1", min_level=0.0, max_level=1000.0, current_level=500.0, bus=bus1)
    grid.add_fluid_node(plant)

    gen_hydro: dev.Generator = dev.Generator(name="HydroGen", enabled_dispatch=True, Pmax=40.0, Cost=5.0)
    grid.add_generator(bus1, gen_hydro)
    grid.add_fluid_turbine(dev.FluidTurbine(name="Turb1", plant=plant, generator=gen_hydro, max_flow_rate=10.0, efficiency=1.0))

    grid.add_generator(bus2, dev.Generator(name="ThermalB", enabled_dispatch=True, Pmax=100.0, Cost=50.0))
    load_b: dev.Load = dev.Load(name="LoadB", P=30.0, Cost=1000.0)
    load_b.P_prof = np.array([30.0, 30.0])
    grid.add_load(bus2, load_b)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.Country),
    )
    driver.run()
    assert np.all(driver.results.converged)
    assert np.allclose(driver.results.Sf[:, 0], 20.0)
    assert np.allclose(driver.results.generator_power[:, 0], 20.0)
    assert np.allclose(driver.results.generator_power[:, 1], 10.0)


def test_bidding_zone_device_crud_pack_and_opf() -> None:
    """
    Verify BiddingZone CRUD, Substation->Bus fallback, pack/unpack round-trip,
    and ZonalGrouping.BiddingZone OPF + InterSpatialGroupingExchange.

    :return: None
    """
    from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_jsons, parse_veragrid_data

    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    bz_north: dev.BiddingZone = dev.BiddingZone(name="BZ_North", code="BZN")
    bz_south: dev.BiddingZone = dev.BiddingZone(name="BZ_South", code="BZS")
    grid.add_bidding_zone(bz_north)
    grid.add_element(bz_south)
    assert grid.get_bidding_zone_number() == 2

    sub_north: dev.Substation = dev.Substation(name="SubN", bidding_zone=bz_north)
    sub_south: dev.Substation = dev.Substation(name="SubS", bidding_zone=bz_south)
    grid.add_substation(sub_north)
    grid.add_substation(sub_south)

    # bus1 inherits bz_north from sub_north; bus2 overrides to bz_south; bus3 inherits bz_south.
    bus1: dev.Bus = grid.add_bus(dev.Bus(name="N1", Vnom=110.0, is_slack=True, substation=sub_north))
    bus2: dev.Bus = grid.add_bus(dev.Bus(name="S1", Vnom=110.0, substation=sub_north, bidding_zone=bz_south))
    bus3: dev.Bus = grid.add_bus(dev.Bus(name="S2", Vnom=110.0, substation=sub_south))

    assert bus1.get_bidding_zone() is bz_north
    assert bus2.get_bidding_zone() is bz_south
    assert bus3.get_bidding_zone() is bz_south

    grid.add_line(dev.Line(bus_from=bus1, bus_to=bus2, r=0.01, x=0.1, rate=25.0))
    grid.add_line(dev.Line(bus_from=bus2, bus_to=bus3, r=0.01, x=0.1, rate=5.0))

    grid.add_generator(bus1, dev.Generator(name="G_N", enabled_dispatch=True, Pmax=100.0, Cost=10.0))
    grid.add_generator(bus3, dev.Generator(name="G_S", enabled_dispatch=True, Pmax=100.0, Cost=50.0))
    load_s: dev.Load = dev.Load(name="L_S", P=40.0, Cost=1000.0)
    load_s.P_prof = np.array([40.0])
    grid.add_load(bus3, load_s)

    # Solve with BiddingZone grouping: intra-BZ_South 5 MW line is collapsed,
    # inter-BZ line transfers 25 MW, G_N produces 25 MW, G_S produces 15 MW.
    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(zonal_grouping=ZonalGrouping.BiddingZone),
    )
    driver.run()
    assert np.all(driver.results.converged)
    assert np.allclose(driver.results.Sf[0, :], [25.0, 0.0])
    assert np.allclose(driver.results.generator_power[0, :], [25.0, 15.0])

    exch = driver.results.mdl(ResultTypes.InterSpatialGroupingExchange)
    assert list(exch.cols_c) == ["BZ_North -> BZ_South"]
    assert np.allclose(exch.data[:, 0], [25.0])

    # JSON pack/unpack round-trip preserves BiddingZone and Substation/Bus pointers.
    restored: dev.MultiCircuit = parse_veragrid_data(data=gather_model_as_jsons(circuit=grid))
    assert restored.get_bidding_zone_number() == 2
    assert restored.buses[0].get_bidding_zone().name == "BZ_North"
    assert restored.buses[1].get_bidding_zone().name == "BZ_South"

    # Deleting a BiddingZone clears references on both Substation and Bus.
    grid.delete_bidding_zone(bz_south)
    assert grid.get_bidding_zone_number() == 1
    assert bus2.bidding_zone is None
    assert sub_south.bidding_zone is None
