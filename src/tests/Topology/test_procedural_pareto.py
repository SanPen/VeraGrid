# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np

import VeraGridEngine as vg
import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import ProceduralGridMethods
from VeraGridEngine.Topology.Procedural.procedural_grid_engine import (ProceduralGridComputationEngine,
                                                                      ProceduralGridAlternative,
                                                                      attach_alternative,
                                                                      detach_alternative,
                                                                      instantiate_branch_from_template,
                                                                      procedural_branch_capex)
from VeraGridEngine.Utils.GeographicalMethods.haversine_distance import haversine_distance


def gb_grid_with_humber_targets() -> tuple[vg.MultiCircuit, List[dev.Substation], List[dev.Substation]]:
    """
    Open the GB 99-bus grid and add the three Humber demo substations (2 generators, 1 load).

    :return: grid, target substations, the 2 nearest existing substations (candidates)
    """
    path: Path = (Path(__file__).resolve().parents[3] / "Grids_and_profiles" / "grids"
                  / "pypsa-eur-great-britain-99-bus.veragrid")
    grid: vg.MultiCircuit = vg.open_file(str(path))

    sites: List[tuple[str, float, float, float, bool]] = [("Creyke Beck", 53.82, -0.43, 1200.0, True),
                                                           ("Killingholme", 53.65, -0.25, 1300.0, True),
                                                           ("Saltend", 53.74, -0.24, 600.0, False)]
    targets: List[dev.Substation] = list()
    for name, lat, lon, p, is_gen in sites:
        substation = dev.Substation(name=name, latitude=lat, longitude=lon)
        grid.add_substation(substation)
        bus = dev.Bus(name=name, Vnom=380.0, substation=substation, latitude=lat, longitude=lon)
        grid.add_bus(bus)
        if is_gen:
            grid.add_generator(bus=bus, api_obj=dev.Generator(name=name, P=p, Pmax=p, Snom=p))
        else:
            grid.add_load(bus=bus, api_obj=dev.Load(name=name, P=p, Q=0.2 * p))
        targets.append(substation)

    # nearest existing substations first, as the dialog does
    others: List[dev.Substation] = [se for se in grid.substations if se not in targets]
    distances: np.ndarray = np.array([min(haversine_distance(lat1=se.latitude, lon1=se.longitude,
                                                             lat2=t.latitude, lon2=t.longitude)
                                          for t in targets) for se in others])
    candidates: List[dev.Substation] = [others[i] for i in np.argsort(distances, kind="stable")[:2]]
    return grid, targets, candidates


def test_branch_capex_grows_with_length_and_rating() -> None:
    """
    The procedural CAPEX increases with the line length and with the rated power.
    """
    b1 = dev.Bus(Vnom=380.0)
    b2 = dev.Bus(Vnom=380.0)
    short_line = dev.Line(bus_from=b1, bus_to=b2, length=10.0, rate=1000.0)
    long_line = dev.Line(bus_from=b1, bus_to=b2, length=20.0, rate=1000.0)
    strong_line = dev.Line(bus_from=b1, bus_to=b2, length=10.0, rate=2000.0)

    assert procedural_branch_capex(branch=long_line) > procedural_branch_capex(branch=short_line)
    assert procedural_branch_capex(branch=strong_line) > procedural_branch_capex(branch=short_line)

    # 2000 MVA line: 2 MEUR/km with the default coefficients
    assert np.isclose(procedural_branch_capex(branch=strong_line), 10.0 * 2.0e6)


def test_template_impedance_scaled_with_length_only_when_requested() -> None:
    """
    New segments copy the template totals unless scaling is requested (legacy behaviour kept).
    """
    b1 = dev.Bus(Vnom=380.0)
    b2 = dev.Bus(Vnom=380.0)
    template = dev.Line(bus_from=b1, bus_to=b2, length=100.0, r=0.01, x=0.1, b=0.2, rate=1000.0)

    legacy = instantiate_branch_from_template(template_branch=template, current_bus=b1, next_bus=b2, length=25.0)
    assert np.isclose(legacy.R, 0.01) and np.isclose(legacy.X, 0.1) and np.isclose(legacy.B, 0.2)

    scaled = instantiate_branch_from_template(template_branch=template, current_bus=b1, next_bus=b2, length=25.0,
                                              scale_impedance_with_length=True)
    assert np.isclose(scaled.R, 0.0025) and np.isclose(scaled.X, 0.025) and np.isclose(scaled.B, 0.05)


def test_run_pareto_leaves_grid_unchanged_and_flags_front() -> None:
    """
    The Pareto method returns evaluated alternatives with a non-empty front, does not modify the
    grid, and its alternatives can be attached and detached cleanly.
    """
    grid, targets, candidates = gb_grid_with_humber_targets()
    n_buses: int = len(grid.buses)
    n_lines: int = len(grid.lines)
    n_transformers: int = len(grid.transformers2w)

    engine = ProceduralGridComputationEngine(grid=grid,
                                             method=ProceduralGridMethods.Pareto,
                                             targets=targets,
                                             candidates=candidates)
    alternatives: List[ProceduralGridAlternative] = engine.run_pareto(pf_options=vg.PowerFlowOptions(), n_seeds=1)

    # the grid is left exactly as it was
    assert (len(grid.buses), len(grid.lines), len(grid.transformers2w)) == (n_buses, n_lines, n_transformers)

    # one alternative per candidate subset, evaluated, with at least one Pareto member
    assert len(alternatives) >= 1
    assert any(a.get_is_pareto() for a in alternatives)
    for alternative in alternatives:
        assert len(alternative.get_new_lines()) > 0
        assert alternative.get_capex() > 0.0
        assert np.isfinite(alternative.get_losses_mw())
        for line in alternative.get_new_lines():
            # the CAPEX field is populated (per MW of rating, as declared by the property)
            assert line.capex > 0.0

    # attach / detach round trip
    alternative: ProceduralGridAlternative = alternatives[0]
    attach_alternative(grid=grid, alternative=alternative)
    assert len(grid.lines) == n_lines + len(alternative.get_new_lines())
    assert len(grid.buses) == n_buses + len(alternative.get_new_buses())
    detach_alternative(grid=grid, alternative=alternative)
    assert (len(grid.buses), len(grid.lines), len(grid.transformers2w)) == (n_buses, n_lines, n_transformers)
