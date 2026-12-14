import numpy as np

import VeraGridEngine.api as gce


def test_fixed_transformer_tap_is_used_when_tap_control_is_disabled() -> None:
    grid = gce.MultiCircuit()
    sending = gce.Bus(name="sending", Vnom=110.0, is_slack=True)
    receiving = gce.Bus(name="receiving", Vnom=110.0)
    grid.add_bus(sending)
    grid.add_bus(receiving)
    grid.add_generator(sending, gce.Generator(name="source", vset=1.0))
    grid.add_load(receiving, gce.Load(name="demand", P=40.0, Q=12.0))
    branch = gce.Transformer2W(
        bus_from=sending,
        bus_to=receiving,
        name="fixed tap",
        r=0.01,
        x=0.08,
        tap_module=0.94,
    )
    grid.add_transformer2w(branch)

    options = gce.PowerFlowOptions(
        control_taps_modules=False,
        control_taps_phase=False,
    )
    driver = gce.PowerFlowDriver(grid, options)
    driver.run()

    assert driver.results.converged
    voltage_from, voltage_to = driver.results.voltage
    admittance = 1.0 / complex(branch.R, branch.X)
    tap = branch.tap_module
    expected_from = voltage_from * np.conj(
        (voltage_from / tap - voltage_to) * admittance / tap
    ) * grid.Sbase
    expected_to = voltage_to * np.conj(
        (voltage_to - voltage_from / tap) * admittance
    ) * grid.Sbase

    np.testing.assert_allclose(driver.results.Sf[0], expected_from, atol=1e-7)
    np.testing.assert_allclose(driver.results.St[0], expected_to, atol=1e-7)
