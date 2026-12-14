# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np

import VeraGridEngine.Devices as dev
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_jsons, parse_veragrid_data
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver
from VeraGridEngine.Simulations.OPF.opf_ts_driver import OptimalPowerFlowTimeSeriesDriver


def test_line_branch_angle_limits_in_linear_opf() -> None:
    """
    Verify Line.angle_min / Line.angle_max are enforced only when
    OptimalPowerFlowOptions.consider_branch_angle_limits is True.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    grid.create_profiles(steps=1, step_length=1, step_unit="h")

    bus1: dev.Bus = grid.add_bus(dev.Bus(name="B1", Vnom=110.0, is_slack=True))
    bus2: dev.Bus = grid.add_bus(dev.Bus(name="B2", Vnom=110.0))

    # x = 0.2 p.u. at Sbase = 100 MVA -> P = (Va1 - Va2) / 0.2 * 100 = 500 * dtheta MW.
    # For P = 50 MW, dtheta = 0.10 rad. With angle_max = 0.05 rad, max transfer is 25 MW.
    line: dev.Line = dev.Line(
        bus_from=bus1,
        bus_to=bus2,
        r=0.01,
        x=0.2,
        rate=200.0,
        angle_min=-0.05,
        angle_max=0.05,
    )
    grid.add_line(line)

    grid.add_generator(bus1, dev.Generator(name="G1_cheap", enabled_dispatch=True, Pmax=200.0, Cost=10.0))
    grid.add_generator(bus2, dev.Generator(name="G2_exp", enabled_dispatch=True, Pmax=200.0, Cost=50.0))

    load2: dev.Load = dev.Load(name="L2", P=50.0, Cost=1000.0)
    load2.P_prof = np.array([50.0])
    grid.add_load(bus2, load2)

    # 1. With consider_branch_angle_limits=False (default), full 50 MW flows from G1 to L2.
    off_ts: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(consider_branch_angle_limits=False),
    )
    off_ts.run()
    assert np.all(off_ts.results.converged)
    assert np.allclose(off_ts.results.generator_power[0, :], [50.0, 0.0])

    # 2. With consider_branch_angle_limits=True, angle_max=0.05 rad caps flow at 25 MW.
    on_ts: OptimalPowerFlowTimeSeriesDriver = OptimalPowerFlowTimeSeriesDriver(
        grid=grid,
        scn_idx=0,
        options=OptimalPowerFlowOptions(consider_branch_angle_limits=True),
    )
    on_ts.run()
    assert np.all(on_ts.results.converged)
    assert np.allclose(on_ts.results.Sf[0, 0].real, 25.0)
    assert np.allclose(on_ts.results.generator_power[0, :], [25.0, 25.0])
    angles: np.ndarray = np.angle(on_ts.results.voltage[0, :])
    assert np.isclose(angles[0] - angles[1], 0.05)

    # 3. Snapshot OPF also enforces the branch angle limit.
    on_snap: OptimalPowerFlowDriver = OptimalPowerFlowDriver(
        grid=grid,
        options=OptimalPowerFlowOptions(consider_branch_angle_limits=True),
    )
    on_snap.run()
    assert on_snap.results.converged
    assert np.allclose(on_snap.results.generator_power, [25.0, 25.0])

    # 4. JSON pack/unpack round-trip preserves Line.angle_min and Line.angle_max.
    restored: dev.MultiCircuit = parse_veragrid_data(data=gather_model_as_jsons(circuit=grid))
    assert np.isclose(restored.lines[0].angle_min, -0.05)
    assert np.isclose(restored.lines[0].angle_max, 0.05)

    # 5. BranchParentData.copy() and slice() preserve angle_min and angle_max.
    from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
    nc = compile_numerical_circuit_at(circuit=grid, t_idx=0, scn_idx=0)
    copied_branch = nc.passive_branch_data.copy()
    assert np.allclose(copied_branch.angle_min, [-0.05])
    assert np.allclose(copied_branch.angle_max, [0.05])
    sliced_branch = nc.passive_branch_data.slice(
        elm_idx=np.array([0], dtype=int),
        bus_idx=np.array([0, 1], dtype=int),
        bus_map=np.array([0, 1], dtype=int),
        logger=None,
    )
    assert np.allclose(sliced_branch.angle_min, [-0.05])
    assert np.allclose(sliced_branch.angle_max, [0.05])
