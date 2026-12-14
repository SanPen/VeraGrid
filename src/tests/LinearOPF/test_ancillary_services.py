# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np

import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import AncillaryServiceDirection, ZonalGrouping, ResultTypes
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_jsons, parse_veragrid_data
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver
from VeraGridEngine.Simulations.OPF.opf_ts_driver import OptimalPowerFlowTimeSeriesDriver


def test_ancillary_service_cooptimization_and_opportunity_cost() -> None:
    """
    Verify energy-reserve co-optimization: holding upward reserve on a cheap unit
    displaces energy to a more expensive unit and sets the AS clearing price.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    bus: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, is_slack=True))

    # G_cheap: Pmax=100, Cost=10/MWh; G_exp: Pmax=100, Cost=40/MWh; Load=80 MW.
    # SpinUp requirement=30 MW (offer=0 on G_cheap) -> G_cheap can produce at most 70 MW,
    # G_exp produces 10 MW -> opportunity cost of SpinUp = 40 - 10 = 30 Currency/MWh!
    g_cheap: dev.Generator = dev.Generator(name="G_cheap", enabled_dispatch=True, Pmax=100.0, Cost=10.0)
    g_exp: dev.Generator = dev.Generator(name="G_exp", enabled_dispatch=True, Pmax=100.0, Cost=40.0)
    grid.add_generator(bus, g_cheap)
    grid.add_generator(bus, g_exp)

    load: dev.Load = dev.Load(name="L1", P=80.0, Cost=1000.0)
    load.P_prof = np.array([80.0])
    grid.add_load(bus, load)

    spin_up: dev.AncillaryService = dev.AncillaryService(
        name="SpinUp",
        direction=AncillaryServiceDirection.Up,
        response_time_min=60.0,
        requirement=30.0,
        shortage_cost=5000.0,
    )
    grid.add_ancillary_service(spin_up)
    g_cheap.associate_ancillary_service(service=spin_up, offer_price=0.0)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(consider_ancillary_services=True),
    )
    driver.run()
    assert np.all(driver.results.converged)
    assert np.allclose(driver.results.generator_power[0, :], [70.0, 10.0])
    assert np.allclose(driver.results.ancillary_service_allocation[0, :], [30.0])
    assert np.allclose(driver.results.ancillary_service_shortage[0, :], [0.0])
    assert np.allclose(driver.results.ancillary_service_prices[0, :], [30.0])

    # Snapshot driver also produces identical co-optimized results.
    snap: OptimalPowerFlowDriver = OptimalPowerFlowDriver(
        grid=grid,
        options=OptimalPowerFlowOptions(consider_ancillary_services=True),
    )
    snap.run()
    assert snap.results.converged
    assert np.allclose(snap.results.generator_power, [70.0, 10.0])
    assert np.allclose(snap.results.ancillary_service_allocation, [30.0])
    assert np.allclose(snap.results.ancillary_service_prices, [30.0])

    # ResultsTable endpoints work cleanly.
    alloc_tbl = driver.results.mdl(ResultTypes.AncillaryServiceAllocation)
    price_tbl = driver.results.mdl(ResultTypes.AncillaryServicePrices)
    short_tbl = driver.results.mdl(ResultTypes.AncillaryServiceShortage)
    assert np.allclose(alloc_tbl.data[:, 0], [30.0])
    assert np.allclose(price_tbl.data[:, 0], [30.0])
    assert np.allclose(short_tbl.data[:, 0], [0.0])


def test_ancillary_service_bidding_zone_scope_ramp_and_shortage() -> None:
    """
    Verify BiddingZone spatial scoping, response-time ramp limit, and shortage slack.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    bz_a: dev.BiddingZone = dev.BiddingZone(name="BZ_A")
    bz_b: dev.BiddingZone = dev.BiddingZone(name="BZ_B")
    grid.add_bidding_zone(bz_a)
    grid.add_bidding_zone(bz_b)

    b_a: dev.Bus = grid.add_bus(dev.Bus(name="BusA", Vnom=110.0, is_slack=True, bidding_zone=bz_a))
    b_b: dev.Bus = grid.add_bus(dev.Bus(name="BusB", Vnom=110.0, bidding_zone=bz_b))
    grid.add_line(dev.Line(bus_from=b_a, bus_to=b_b, r=0.01, x=0.1, rate=100.0))

    # GenA has ramp_up=60 MW/h; with response_time_min=15 min -> max 15 MW reserve.
    # GenB is in BZ_B so it cannot supply BZ_A's zonal reserve.
    g_a: dev.Generator = dev.Generator(name="G_A", enabled_dispatch=True, Pmax=100.0, Cost=10.0, ramp_up=60.0)
    g_b: dev.Generator = dev.Generator(name="G_B", enabled_dispatch=True, Pmax=100.0, Cost=10.0, ramp_up=600.0)
    grid.add_generator(b_a, g_a)
    grid.add_generator(b_b, g_b)

    load_b: dev.Load = dev.Load(name="L_B", P=10.0, Cost=1000.0)
    load_b.P_prof = np.array([10.0])
    grid.add_load(b_b, load_b)

    as_a: dev.AncillaryService = dev.AncillaryService(
        name="aFRR_A",
        direction=AncillaryServiceDirection.Up,
        response_time_min=15.0,
        requirement=25.0,
        shortage_cost=2000.0,
        bidding_zone=bz_a,
    )
    grid.add_ancillary_service(as_a)
    g_a.associate_ancillary_service(service=as_a, offer_price=2.0)
    g_b.associate_ancillary_service(service=as_a, offer_price=1.0)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(
            zonal_grouping=ZonalGrouping.BiddingZone,
            consider_ancillary_services=True,
        ),
    )
    driver.run()
    assert np.all(driver.results.converged)
    # G_A capped at 15 MW by 15-min ramp; remaining 10 MW is shortage priced at 2000.
    assert np.allclose(driver.results.ancillary_service_allocation[0, :], [15.0])
    assert np.allclose(driver.results.ancillary_service_shortage[0, :], [10.0])
    assert np.allclose(driver.results.ancillary_service_prices[0, :], [2000.0])


def test_ancillary_service_battery_soc_and_pack_unpack() -> None:
    """
    Verify Battery SoC sustainability bounds upward reserve and pack/unpack preserves AS.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    bus: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, is_slack=True))
    g1: dev.Generator = dev.Generator(name="G1", enabled_dispatch=True, Pmax=100.0, Cost=20.0)
    grid.add_generator(bus, g1)

    # Battery has Enom=20 MWh, soc_0=0.5 (10 MWh), min_soc=0.2 (4 MWh) -> 6 MWh usable headroom.
    # For duration_hours=0.5 h -> max upward reserve from battery = 6 / 0.5 = 12 MW.
    batt: dev.Battery = dev.Battery(
        name="Batt1",
        enabled_dispatch=True,
        Pmax=50.0,
        Pmin=-50.0,
        Enom=20.0,
        min_soc=0.2,
        max_soc=0.9,
        charge_efficiency=1.0,
        discharge_efficiency=1.0,
        Cost=50.0,
    )
    batt.soc_0 = 0.5
    grid.add_battery(bus, batt)

    load: dev.Load = dev.Load(name="L1", P=10.0, Cost=1000.0)
    load.P_prof = np.array([10.0])
    grid.add_load(bus, load)

    as_batt: dev.AncillaryService = dev.AncillaryService(
        name="Spin_BESS",
        direction=AncillaryServiceDirection.Up,
        response_time_min=15.0,
        duration_hours=0.5,
        requirement=20.0,
        shortage_cost=5000.0,
    )
    grid.add_ancillary_service(as_batt)
    batt.associate_ancillary_service(service=as_batt, offer_price=1.0)
    g1.associate_ancillary_service(service=as_batt, offer_price=5.0)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(consider_ancillary_services=True),
    )
    driver.run()
    assert np.all(driver.results.converged)
    # Battery supplies 12 MW (limited by 6 MWh / 0.5 h), G1 supplies the remaining 8 MW.
    assert np.allclose(driver.results.ancillary_service_batt_allocation[0, 0, 0], 12.0)
    assert np.allclose(driver.results.ancillary_service_gen_allocation[0, 0, 0], 8.0)

    # JSON pack/unpack round-trip preserves AncillaryService and associations.
    restored: dev.MultiCircuit = parse_veragrid_data(data=gather_model_as_jsons(circuit=grid))
    assert restored.get_ancillary_service_number() == 1
    assert restored.ancillary_services[0].name == "Spin_BESS"
    assert len(restored.batteries[0].ancillary_services) == 1

    # Deleting AncillaryService clears injection associations.
    grid.delete_ancillary_service(as_batt)
    assert grid.get_ancillary_service_number() == 0
    assert len(batt.ancillary_services) == 0
    assert len(g1.ancillary_services) == 0


def test_ancillary_service_offer_time_varying_profile_and_round_trip() -> None:
    """
    Verify time-varying AncillaryServiceOffer profiles shift reserve merit order across hours
    and survive JSON pack/unpack round-trip.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=2, step_length=1, step_unit="h")

    bus: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, is_slack=True))
    g1: dev.Generator = dev.Generator(name="G1", enabled_dispatch=True, Pmax=100.0, Cost=10.0)
    g2: dev.Generator = dev.Generator(name="G2", enabled_dispatch=True, Pmax=100.0, Cost=10.0)
    grid.add_generator(bus, g1)
    grid.add_generator(bus, g2)

    load: dev.Load = dev.Load(name="L1", P=50.0, Cost=1000.0)
    load.P_prof = np.array([50.0, 50.0])
    grid.add_load(bus, load)

    as_var: dev.AncillaryService = dev.AncillaryService(
        name="Spin_Var",
        direction=AncillaryServiceDirection.Up,
        response_time_min=15.0,
        duration_hours=1.0,
        requirement=20.0,
        shortage_cost=5000.0,
    )
    grid.add_ancillary_service(as_var)

    offer1: dev.AncillaryServiceOffer = dev.AncillaryServiceOffer(
        name="Offer_G1",
        device=g1,
        ancillary_service=as_var,
        offer_price=3.0,
    )
    offer1.offer_price_prof = np.array([3.0, 12.0])
    grid.add_ancillary_service_offer(offer1)

    offer2: dev.AncillaryServiceOffer = dev.AncillaryServiceOffer(
        name="Offer_G2",
        device=g2,
        ancillary_service=as_var,
        offer_price=7.0,
    )
    offer2.offer_price_prof = np.array([7.0, 7.0])
    grid.add_ancillary_service_offer(offer2)

    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(consider_ancillary_services=True),
    )
    driver.run()
    assert np.all(driver.results.converged)

    # Hour 0: G1 is cheaper (3 < 7) -> G1 provides 20 MW, price = 3.0.
    # Hour 1: G2 is cheaper (7 < 12) -> G2 provides 20 MW, price = 7.0.
    assert np.allclose(driver.results.ancillary_service_gen_allocation[0, 0, :], [20.0, 0.0])
    assert np.allclose(driver.results.ancillary_service_gen_allocation[1, 0, :], [0.0, 20.0])
    assert np.allclose(driver.results.ancillary_service_prices[:, 0], [3.0, 7.0])

    # JSON pack/unpack round-trip preserves AncillaryServiceOffer, device pointer, and profile.
    restored: dev.MultiCircuit = parse_veragrid_data(data=gather_model_as_jsons(circuit=grid))
    assert restored.get_ancillary_service_offer_number() == 2
    restored_offer1: dev.AncillaryServiceOffer = restored.ancillary_service_offers[0]
    assert restored_offer1.device is restored.generators[0]
    assert restored_offer1.ancillary_service is restored.ancillary_services[0]
    assert np.allclose(restored_offer1.offer_price_prof.toarray(), [3.0, 12.0])
