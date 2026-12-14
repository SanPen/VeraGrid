# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""
Example comparing Linear OPF time-series dispatch with and without
BiddingZone market grouping, including economic curtailment and
inter-bidding-zone power exchange.
"""
from __future__ import annotations

import numpy as np
import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import ZonalGrouping, ResultTypes, MIPSolvers
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.OPF.opf_ts_driver import OptimalPowerFlowTimeSeriesDriver


def build_example_grid() -> dev.MultiCircuit:
    """
    Build a 4-bus, 2-bidding-zone grid with an intra-zone bottleneck and inter-zone ties.

    :return: MultiCircuit instance
    """
    grid: dev.MultiCircuit = dev.MultiCircuit(name="Two Bidding Zones Example")
    grid.create_profiles(steps=3, step_length=1, step_unit="h")

    bz_north: dev.BiddingZone = dev.BiddingZone(name="BZ_North", code="BZN")
    bz_south: dev.BiddingZone = dev.BiddingZone(name="BZ_South", code="BZS")
    grid.add_bidding_zone(bz_north)
    grid.add_bidding_zone(bz_south)

    sub_north: dev.Substation = dev.Substation(name="Sub_North", bidding_zone=bz_north)
    sub_south: dev.Substation = dev.Substation(name="Sub_South", bidding_zone=bz_south)
    grid.add_substation(sub_north)
    grid.add_substation(sub_south)

    # Buses inherit BiddingZone from their parent Substation.
    n1: dev.Bus = grid.add_bus(dev.Bus(name="N1", Vnom=220.0, is_slack=True, substation=sub_north))
    n2: dev.Bus = grid.add_bus(dev.Bus(name="N2", Vnom=220.0, substation=sub_north))
    s1: dev.Bus = grid.add_bus(dev.Bus(name="S1", Vnom=220.0, substation=sub_south))
    s2: dev.Bus = grid.add_bus(dev.Bus(name="S2", Vnom=220.0, substation=sub_south))

    # Intra-zone lines (North has a tight 15 MW internal line that congests only in nodal OPF).
    grid.add_line(dev.Line(name="N1-N2_intra", bus_from=n1, bus_to=n2, r=0.01, x=0.1, rate=15.0))
    grid.add_line(dev.Line(name="S1-S2_intra", bus_from=s1, bus_to=s2, r=0.01, x=0.1, rate=100.0))

    # Inter-zone ties: 40 MW AC corridor + 20 MW HVDC link.
    grid.add_line(dev.Line(name="N2-S1_tie", bus_from=n2, bus_to=s1, r=0.01, x=0.1, rate=40.0))
    grid.add_hvdc(dev.HvdcLine(name="N1-S2_hvdc", bus_from=n1, bus_to=s2, rate=20.0))

    # Generators (individual units remain unaggregated in both modes).
    gen_n1: dev.Generator = dev.Generator(name="Gen_North_Cheap", enabled_dispatch=True, Pmax=90.0, Cost=10.0)
    gen_n2: dev.Generator = dev.Generator(name="Gen_North_Mid", enabled_dispatch=True, Pmax=50.0, Cost=25.0)
    gen_s1: dev.Generator = dev.Generator(name="Gen_South_Peak", enabled_dispatch=True, Pmax=120.0, Cost=60.0)
    grid.add_generator(n1, gen_n1)
    grid.add_generator(n2, gen_n2)
    grid.add_generator(s1, gen_s1)

    # Loads varying across the 3 hours.
    load_n2: dev.Load = dev.Load(name="Load_North", P=20.0, Cost=1000.0)
    load_n2.P_prof = np.array([20.0, 25.0, 30.0])
    grid.add_load(n2, load_n2)

    load_s2: dev.Load = dev.Load(name="Load_South", P=70.0, Cost=1000.0)
    load_s2.P_prof = np.array([70.0, 85.0, 95.0])
    grid.add_load(s2, load_s2)

    return grid


def run_and_print(grid: dev.MultiCircuit, grouping: ZonalGrouping, label: str) -> None:
    """
    Run Linear OPF time-series with the requested grouping and print dispatch,
    curtailment, shadow prices, and inter-bidding-zone exchange.

    :param grid: MultiCircuit instance
    :param grouping: ZonalGrouping mode
    :param label: Display header
    :return: None
    """
    options: OptimalPowerFlowOptions = OptimalPowerFlowOptions(
        mip_solver=MIPSolvers.HIGHS,
        zonal_grouping=grouping,
    )
    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=options,
    )
    driver.run()

    res = driver.results
    exch_tbl = res.get_inter_spatial_grouping_exchange_by_grouping(
        grid=grid,
        grouping=ZonalGrouping.BiddingZone,
    )

    print(f"\n=== {label} (zonal_grouping={grouping.value}) ===")
    print("Converged:", np.all(res.converged))
    print("Generator names:", list(res.generator_names))
    print("Generator power (MW):\n", res.generator_power)
    print("Generator shedding / curtailment (MW):\n", res.generator_shedding)
    print("Bus shadow prices (Currency/MWh):\n", res.bus_shadow_prices)
    print("Inter-BiddingZone exchange columns:", list(exch_tbl.cols_c))
    print("Inter-BiddingZone exchange (MW):\n", exch_tbl.data)


def main() -> None:
    """
    Run the comparison between nodal OPF and BiddingZone-grouped OPF.

    :return: None
    """
    grid: dev.MultiCircuit = build_example_grid()
    run_and_print(grid=grid, grouping=ZonalGrouping.NoGrouping, label="Nodal OPF (Full Detail)")
    run_and_print(grid=grid, grouping=ZonalGrouping.BiddingZone, label="Market OPF (Bidding Zones)")


if __name__ == "__main__":
    main()
