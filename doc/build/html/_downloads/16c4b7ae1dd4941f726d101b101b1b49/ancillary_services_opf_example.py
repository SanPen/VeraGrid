# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""
Example demonstrating 168-hour energy and ancillary services co-optimization on the
40-bus Iberian training grid (ES and PT bidding zones), including time-varying
AncillaryServiceOffer profiles, system-wide aFRR Up/Down, and ES-scoped mFRR Up.
"""
from __future__ import annotations

import os
import numpy as np
import VeraGridEngine.api as gce
import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import (
    MIPSolvers,
    OpfDispatchMode,
    ZonalGrouping,
)
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.OPF.opf_ts_driver import OptimalPowerFlowTimeSeriesDriver
from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults


def main() -> None:
    """
    Load the 40-bus Iberian ancillary services grid, run 168-hour UC + AS OPF,
    and print a summary of reserve procurement, clearing prices, and shortages.

    :return: None
    """
    repo_root: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    grid_path: str = os.path.join(
        repo_root,
        "Grids_and_profiles",
        "grids",
        "ancillary_services_opf_example.veragrid",
    )
    grid: dev.MultiCircuit = gce.open_file(grid_path)

    options: OptimalPowerFlowOptions = OptimalPowerFlowOptions(
        mip_solver=MIPSolvers.HIGHS,
        dispatch_mode=OpfDispatchMode.UnitCommitment,
        zonal_grouping=ZonalGrouping.BiddingZone,
        consider_ancillary_services=True,
    )
    driver: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=options,
    )
    driver.run()

    res: OptimalPowerFlowTimeSeriesResults = driver.results
    print("Grid:", grid.name)
    print("Buses:", len(grid.buses), "| Time steps:", grid.get_time_number())
    print("Converged:", np.all(res.converged))
    print("Ancillary services:", list(res.ancillary_service_names))
    print("Total reserve procured (MWh):", np.round(np.sum(res.ancillary_service_allocation, axis=0), 2))
    print("Total reserve shortage (MWh):", np.round(np.sum(res.ancillary_service_shortage, axis=0), 2))
    print("Mean AS clearing price (Currency/MWh):", np.round(np.mean(res.ancillary_service_prices, axis=0), 2))
    print("Max AS clearing price (Currency/MWh):", np.round(np.max(res.ancillary_service_prices, axis=0), 2))


if __name__ == "__main__":
    main()
