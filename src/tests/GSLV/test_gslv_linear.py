# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os
import numpy as np
import pytest
import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from tests.Linear.test_phase_shifter import build_grid_with_shift


def test_gslv_linear():
    """

    :return:
    """

    if not GSLV_AVAILABLE:
        return

    fname = os.path.join('data', 'grids', "IEEE39_1W.gridcal")

    print(f"Testing: {fname}")

    grid_gc = vg.open_file(filename=fname)

    # Native engine
    driver1 = vg.LinearAnalysisDriver(grid=grid_gc, engine=vg.EngineType.VeraGrid)
    driver1.run()

    driver2 = vg.LinearAnalysisDriver(grid=grid_gc, engine=vg.EngineType.GSLV)
    driver2.run()

    ok_ptdf = np.allclose(driver1.results.PTDF, driver2.results.PTDF)
    ok_lodf = np.allclose(driver1.results.LODF, driver2.results.LODF)

    assert ok_ptdf
    assert ok_lodf


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("distributed_slack", (False, True))
def test_gslv_linear_phase_zip_flow_parity(distributed_slack: bool) -> None:
    """Preserve phase offsets, nominal ZIP demand and nodal balancing.

    :param distributed_slack: Whether PTDF balancing is distributed.
    :return: None.
    """
    grid, _ = build_grid_with_shift(angle=0.2, module=0.95)
    grid.loads[0].Ir += 30.0
    grid.loads[0].G += 10.0
    options: vg.LinearAnalysisOptions = vg.LinearAnalysisOptions(distribute_slack=distributed_slack)
    reference: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, options, engine=vg.EngineType.VeraGrid)
    external: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-6)
    np.testing.assert_allclose(external.results.Sbus, reference.results.Sbus, atol=1e-6)
    np.testing.assert_allclose(external.results.loading, reference.results.loading, atol=1e-8)
    np.testing.assert_array_equal(external.results.bus_types, reference.results.bus_types)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("rate", (5000.0, 50.0))
def test_gslv_linear_nonzero_converter_flow_parity(rate: float) -> None:
    """Use explicit converter transfers without counting droop twice.

    :param rate: Rating applied to angle-droop converters.
    :return: None.
    """
    grid: vg.MultiCircuit = vg.open_file(os.path.join("data", "grids", "NTC_8_bus_2pmode3_dc_bottleneck.veragrid"))
    grid.generators[0].P += 200.0
    grid.generators[1].P -= 200.0
    converter: vg.VSC
    for converter in grid.vsc_devices:
        if converter.control1 == vg.ConverterControlType.Pdc_angle_droop:
            converter.rate = rate
        else:
            pass
    reference: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, engine=vg.EngineType.VeraGrid)
    external: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert np.max(np.abs(reference.results.Sf)) > 10.0
    np.testing.assert_allclose(external.results.PTDF, reference.results.PTDF, atol=1e-8)
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    np.testing.assert_allclose(external.results.VscDF, reference.results.VscDF, atol=1e-8)


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("active", (False, True))
def test_gslv_linear_hvdc_flow_parity(active: bool) -> None:
    """Preserve scheduled HVDC transfers and inactive-link behavior.

    :param active: Whether the scheduled link participates.
    :return: None.
    """
    grid: vg.MultiCircuit = vg.open_file(os.path.join("data", "grids", "IEEE39_hvdc.gridcal"))
    grid.hvdc_lines[0].Pset = 100.0
    grid.hvdc_lines[0].control_mode = vg.HvdcControlType.type_1_Pset
    grid.hvdc_lines[0].active = active
    reference: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, engine=vg.EngineType.VeraGrid)
    external: vg.LinearAnalysisDriver = vg.LinearAnalysisDriver(grid, engine=vg.EngineType.GSLV)
    reference.run()
    external.run()
    assert external.engine == vg.EngineType.GSLV
    assert external.all_solved
    np.testing.assert_allclose(external.results.Sf, reference.results.Sf, atol=1e-5)
    np.testing.assert_allclose(external.results.HvdcDF, reference.results.HvdcDF, atol=1e-8)
