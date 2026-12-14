"""Compare positive-sequence VSC power flow through the public engines."""

import numpy as np
import pytest
import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from tests.PowerFlow.test_vsc_pdc_droop import _build_case_study


@pytest.mark.skipif(not GSLV_AVAILABLE, reason="Licensed pygslv is required")
@pytest.mark.parametrize("droop", (1.0, 3.0))
def test_positive_sequence_multiterminal_vsc_droop(droop: float) -> None:
    """Match the reference multiterminal VSC network and its droop response.

    :param droop: First onshore converter droop percentage.
    :return: None.
    """
    grid: vg.MultiCircuit
    grid, _ = _build_case_study()
    grid.vsc_devices[0].control2_val_droop = droop
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(retry_with_other_methods=False, max_iter=100,
                                                        tolerance=1e-8)
    reference: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.VeraGrid)
    native: vg.PowerFlowDriver = vg.PowerFlowDriver(grid, options, engine=vg.EngineType.GSLV)
    reference.run()
    native.run()
    assert reference.results.converged and native.results.converged
    np.testing.assert_allclose(native.results.voltage, reference.results.voltage, atol=1e-6, rtol=0.0)
    np.testing.assert_allclose(native.results.Pfp_vsc, reference.results.Pfp_vsc, atol=1e-4, rtol=0.0)
    np.testing.assert_allclose(native.results.St_vsc, reference.results.St_vsc, atol=1e-4, rtol=0.0)
