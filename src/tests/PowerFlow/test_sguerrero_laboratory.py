# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression cases from Sguerrero94's VeraGrid power-system laboratory."""

from pathlib import Path

import numpy as np
import pytest
import VeraGridEngine.api as vg
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import evaluate_device_fault


def load_laboratory_grid(name: str) -> vg.MultiCircuit:
    """Load a local copy of one published laboratory model.

    :param name: Model name without extension.
    :return: Independent circuit instance.
    """
    source: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'sguerrero94' / (name + '.veragrid')
    return vg.open_file(str(source))


@pytest.mark.parametrize('load_factor,solver,losses,slack,voltage', [
    (1.0, vg.SolverType.NR, 4.6410, 71.6410, 1.0258),
    (1.3, vg.SolverType.NR, 5.3576, 166.8576, 1.0142),
    (1.0, vg.SolverType.Linear, 0.0, 67.0, 1.0),
    (1.3, vg.SolverType.Linear, 0.0, 161.5, 1.0),
])
def test_ieee9_ac_dc_demand(load_factor: float, solver: vg.SolverType,
                            losses: float, slack: float, voltage: float) -> None:
    """Reproduce practice 03's AC/DC base and increased-demand results.

    :param load_factor: Multiplier applied to active and reactive loads.
    :param solver: AC or linear power-flow method.
    :param losses: Reference active losses in MW.
    :param slack: Reference slack active power in MW.
    :param voltage: Reference voltage at N4 in p.u.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('03-sistema-9-nodos')
    for load in grid.loads:
        load.P *= load_factor
        load.Q *= load_factor
    result: vg.PowerFlowResults = vg.power_flow(grid, vg.PowerFlowOptions(solver_type=solver))
    assert result.converged
    # The linear method's bus injection is not its calculated slack output;
    # TR1's high-to-low flow supplies the slack measurement used in the exercise.
    tr1_index: int = list(result.branch_names).index('TR1')
    slack_output: float = float(-result.Sf[tr1_index].real)
    np.testing.assert_allclose([result.losses.real.sum(), slack_output, abs(result.voltage[3])],
                               [losses, slack, voltage], atol=0.005)


@pytest.mark.parametrize('generator,limit,reference', [
    ('G2', 3.0, [29.4237, 3.0, -8.1733, 1.0245, .9925, 4.6912]),
    ('G3', 7.0, [24.7365, 3.9811, -7.0, 1.0271, .9971, 4.6163]),
])
def test_ieee9_generator_reactive_limits(generator: str, limit: float, reference: list[float]) -> None:
    """Check PV-to-PQ switching against the practice 04 reference values.

    :param generator: Generator whose reactive range is tightened.
    :param limit: Symmetrical reactive limit in MVAr.
    :param reference: Reactive outputs, bus voltages and active losses.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('03-sistema-9-nodos')
    unit: vg.Generator = next(item for item in grid.generators if item.name == generator)
    unit.Qmin = -limit
    unit.Qmax = limit
    result: vg.PowerFlowResults = vg.power_flow(grid, vg.PowerFlowOptions(control_q=True))
    assert result.converged
    actual: list[float] = [result.Sbus[0].imag, result.Sbus[1].imag, result.Sbus[2].imag,
                           abs(result.voltage[3]), abs(result.voltage[4]), result.losses.real.sum()]
    np.testing.assert_allclose(actual[:3], reference[:3], atol=0.02)
    np.testing.assert_allclose(actual[3:5], reference[3:5], atol=0.001)
    assert actual[5] == pytest.approx(reference[5], abs=0.02)


def test_ieee9_doubled_demand_and_compensator() -> None:
    """Check voltage and reactive output with a compensator at a loaded bus.

    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('03-sistema-9-nodos')
    for load in grid.loads:
        load.P *= 2.0
        load.Q *= 2.0
    result: vg.PowerFlowResults = vg.power_flow(grid, vg.PowerFlowOptions())
    assert result.converged
    assert abs(result.voltage[4]) == pytest.approx(.8711, abs=0.001)
    # The original exercise models the compensator as a PV generator.
    grid.add_generator(grid.buses[4], vg.Generator(name='SVC', P=0.0, vset=0.92, Qmin=-50.0, Qmax=100.0))
    result = vg.power_flow(grid, vg.PowerFlowOptions())
    assert result.converged
    assert abs(result.voltage[4]) == pytest.approx(.92, abs=1e-5)
    assert -50.0 <= result.Sbus[4].imag + 100.0 <= 100.0
    assert result.losses.real.sum() == pytest.approx(15.1362, abs=0.03)


@pytest.mark.parametrize('tap_tr1,tap_tr3,parallel,tap_parallel,v4,v5,loss', [
    (13, 0, False, 0, 1.0000, .9145, 14.9839),
    (16, 0, False, 0, 1.0108, .9239, 14.6050),
    (4, 0, True, 0, 1.0086, .9220, 14.6794),
    (3, 0, True, 1, 1.0132, .9260, 14.5254),
    (0, 3, False, 0, .9762, .9027, 17.5840),
])
def test_ieee9_transformer_taps(tap_tr1: int, tap_tr3: int, parallel: bool, tap_parallel: int,
                                 v4: float, v5: float, loss: float) -> None:
    """Check manual, remote and parallel-transformer settings from practice 04.

    :param tap_tr1: TR1 tap in 0.5 percent steps.
    :param tap_tr3: TR3 tap in 5 percent steps.
    :param parallel: Add the parallel transformer.
    :param tap_parallel: Parallel transformer tap in 1.5 percent steps.
    :param v4: Reference N4 voltage in p.u.
    :param v5: Reference N5 voltage in p.u.
    :param loss: Reference active losses in MW.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('03-sistema-9-nodos')
    for load in grid.loads:
        load.P *= 2.0
        load.Q *= 2.0
    next(trafo for trafo in grid.transformers2w if trafo.name == 'TR1').tap_module = 1.0 + tap_tr1 * .005
    next(trafo for trafo in grid.transformers2w if trafo.name == 'TR3').tap_module = 1.0 + tap_tr3 * .05
    if parallel:
        transformer: vg.Transformer2W = vg.Transformer2W(bus_from=grid.buses[3], bus_to=grid.buses[0],
            name='TR1_parallel', HV=230.0, LV=16.5, nominal_power=250.0, rate=250.0)
        transformer.fill_design_properties(Pcu=0.0, Pfe=0.0, I0=0.0, Vsc=14.4, Sbase=100.0)
        transformer.tap_module = 1.0 + tap_parallel * .015
        grid.add_transformer2w(transformer)
    else:
        pass
    result: vg.PowerFlowResults = vg.power_flow(grid, vg.PowerFlowOptions())
    assert result.converged
    np.testing.assert_allclose([abs(result.voltage[3]), abs(result.voltage[4])], [v4, v5], atol=0.001)
    assert result.losses.real.sum() == pytest.approx(loss, abs=0.03)


def test_radial_balanced_and_unbalanced() -> None:
    """Reproduce practice 05's balanced and unbalanced feeder loss results.

    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('05-sistemas-radiales')
    balanced: vg.PowerFlowResults = vg.power_flow(grid, vg.PowerFlowOptions())
    assert balanced.converged
    np.testing.assert_allclose([balanced.losses.real.sum() * 1000, balanced.losses.imag.sum() * 1000],
                               [21.2856, 36.8477], atol=0.01)
    unbalanced = vg.power_flow3ph(grid, vg.PowerFlowOptions())
    assert unbalanced.converged
    loss: complex = ((unbalanced.Sf_A + unbalanced.St_A).sum() + (unbalanced.Sf_B + unbalanced.St_B).sum()
                     + (unbalanced.Sf_C + unbalanced.St_C).sum()) * 1000
    np.testing.assert_allclose([loss.real, loss.imag], [24.0114, 46.0669], atol=0.01)


def test_radial_24_hour_profile() -> None:
    """Reproduce the 24-hour unbalanced ZIP feeder demand and loss profile.

    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('05-sistemas-radiales')
    residential: tuple[float, ...] = (.3, .3, .4, .4, .5, .6, .6, .65, .6, .7, .5, .45,
                                       .5, .7, .75, .75, .7, .75, .8, .9, 1., .9, .7, .5)
    industrial: tuple[float, ...] = (0.6,) * 11 + (1.0,) * 10 + (0.65,) * 3
    expected_power: list[float] = [2082.135, 2082.135, 2238.788, 2238.788, 2395.372, 2551.886,
        2551.886, 2630.117, 2551.886, 2708.330, 2395.372, 3380.704, 3458.788, 3770.949,
        3848.946, 3848.946, 3770.949, 3848.946, 3926.926, 4082.834, 4238.673, 3154.134, 2841.553, 2528.694]
    expected_loss: list[float] = [6.745, 6.745, 7.346, 7.346, 7.995, 8.691, 8.691, 9.058,
        8.691, 9.436, 7.995, 18.165, 18.638, 20.645, 21.177, 21.177, 20.645, 21.177,
        21.720, 22.843, 24.013, 12.292, 10.589, 9.077]
    phase_mva: list[tuple[str, tuple[float, float, float]]] = [
        ('C1', (.20, .15, .40)), ('C5', (1.0, .50, 1.50)),
        ('C6', (.40, .20, .15)), ('C7', (.05, .15, .05))]
    for hour in range(24):
        # Preserve the exercise's 20% constant-power / 80% admittance ZIP mix
        # while applying the residential and industrial factors by load.
        for name, powers in phase_mva:
            load: vg.Load = next(item for item in grid.loads if item.name == name)
            factor: float = industrial[hour] if name == 'C5' else residential[hour]
            p: np.ndarray = np.asarray(powers) * factor * 0.9
            q: np.ndarray = np.asarray(powers) * factor * np.sqrt(1.0 - 0.9 ** 2)
            load.P, load.Q, load.G, load.B = p.sum() * .2, q.sum() * .2, p.sum() * .8, -q.sum() * .8
            load.Pa, load.Pb, load.Pc = p * .2
            load.Qa, load.Qb, load.Qc = q * .2
            load.G1, load.G2, load.G3 = p * .8
            load.B1, load.B2, load.B3 = -q * .8
        result = vg.power_flow3ph(grid, vg.PowerFlowOptions())
        assert result.converged
        power: float = float((result.Sbus_A[0] + result.Sbus_B[0] + result.Sbus_C[0]).real * 1000)
        loss: float = float(((result.Sf_A + result.St_A).real.sum() + (result.Sf_B + result.St_B).real.sum()
                             + (result.Sf_C + result.St_C).real.sum()) * 1000)
        assert power == pytest.approx(expected_power[hour], abs=0.03)
        assert loss == pytest.approx(expected_loss[hour], abs=0.01)


@pytest.mark.parametrize('closed,opened,loss_kw', [
    ((), (), 43.2271),
    (('L13-6',), ('L3-6',), 52.655), (('L13-5',), ('L2-5',), 114.3633),
    (('L12-5',), ('L2-5',), 75.1617), (('L12-7',), ('L4-7',), 43.741),
    (('L13-6',), ('L11-13',), 43.1066), (('L13-5',), ('L11-13',), 49.0651),
    (('L12-5',), ('L10-12',), 49.1297), (('L12-7',), ('L10-12',), 47.9202),
    (('L13-6', 'L13-5'), ('L3-6', 'L2-5'), 142.1861),
    (('L13-6', 'L12-5'), ('L3-6', 'L2-5'), 94.2284),
    (('L13-6', 'L12-7'), ('L3-6', 'L4-7'), 53.9396),
    (('L13-5', 'L12-7'), ('L2-5', 'L4-7'), 117.9556),
    (('L12-5', 'L12-7'), ('L2-5', 'L4-7'), 78.96),
    (('L13-6', 'L12-5'), ('L11-13', 'L10-12'), 54.1624),
    (('L13-5', 'L12-5'), ('L11-13', 'L10-12'), 61.5905),
    (('L13-5', 'L12-7'), ('L11-13', 'L10-12'), 59.8768),
    (('L13-6', 'L12-7'), ('L11-13', 'L10-12'), 52.9613),
    (('L13-6', 'L12-5'), ('L11-13', 'L2-5'), 52.462),
    (('L13-6', 'L12-7'), ('L11-13', 'L4-7'), 42.8459),
    (('L13-6', 'L12-5'), ('L3-6', 'L10-12'), 56.4409),
    (('L13-6', 'L12-7'), ('L3-6', 'L10-12'), 55.2308),
    (('L13-5', 'L12-7'), ('L2-5', 'L10-12'), 101.2136),
])
def test_operational_reconfiguration(closed: tuple[str, ...], opened: tuple[str, ...], loss_kw: float) -> None:
    """Run the single and grouped transfers and compare practice 06's active losses.

    :param closed: Normally open ties to close.
    :param opened: Branches to open.
    :param loss_kw: Reference active losses in kW.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('06-medidas-operativas')
    for name in closed:
        next(line for line in grid.lines if line.name == name).active = True
    for name in opened:
        next(line for line in grid.lines if line.name == name).active = False
    result = vg.power_flow3ph(grid, vg.PowerFlowOptions())
    assert result.converged
    loss: float = float(((result.Sf_A + result.St_A).real.sum() + (result.Sf_B + result.St_B).real.sum()
                         + (result.Sf_C + result.St_C).real.sum()) * 1000)
    assert loss == pytest.approx(loss_kw, abs=0.05)


def test_operational_restoration() -> None:
    """Check the exercise's restoration supplied by substation 2 with C5 disconnected.

    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid('06-medidas-operativas')
    # Reconfigure the ties, disconnect the failed source and shed C5; the
    # disconnected buses must be inactive to avoid creating spurious islands.
    for line in grid.lines:
        line.active = line.name not in ('L0-1', 'L13-5', 'L12-5', 'L3-6', 'L2-5')
    for bus in grid.buses:
        if bus.name in ('N0', 'N5'):
            bus.active = False
        else:
            pass
    next(gen for gen in grid.generators if gen.name == 'S/E 1').active = False
    next(load for load in grid.loads if load.name == 'C5').active = False
    result = vg.power_flow3ph(grid, vg.PowerFlowOptions())
    assert result.converged
    loss: complex = ((result.Sf_A + result.St_A).sum() + (result.Sf_B + result.St_B).sum()
                     + (result.Sf_C + result.St_C).sum()) * 1000
    np.testing.assert_allclose([loss.real, loss.imag], [47.9091, 39.3643], atol=0.05)
    source: int = list(result.bus_names).index('N8')
    supplied: complex = (result.Sbus_A[source] + result.Sbus_B[source] + result.Sbus_C[source]) * 1000
    np.testing.assert_allclose([supplied.real, supplied.imag], [3929.18, 1919.14], atol=0.5)


@pytest.mark.parametrize('name,currents,times,relay_delay', [
    ('08-reles-de-distancia', None,
     [[None, None, None], [.41, None, None], [.71, .41, None], [.71, None, .41]], 0.0),
    ('09-reles-de-sobrecorriente', [2361.887, 1956.267, 1800.498, 1451.616, 1667.273, 1500.206],
     [[None, None, None, None, None], [None, None, None, None, .7669],
      [None, None, None, .6055, .8138], [None, None, .4670, .6855, .9684],
      [None, .4913, None, None, .8628], [.3532, .5148, None, None, .9409]], .03),
])
def test_laboratory_protection(name: str, currents: list[float] | None,
                               times: list[list[float | None]], relay_delay: float) -> None:
    """Evaluate the saved distance and overcurrent relays for bus faults.

    :param name: Laboratory network fixture.
    :param currents: Reference short-circuit currents in A, if supplied.
    :param times: Relay clearing times by bus and relay, in seconds.
    :param relay_delay: Relay operating delay added in the overcurrent exercise.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid(name)
    # The reference fault calculations remove loads and use an equivalent
    # 1.1 pu source in the overcurrent exercise.
    for load in grid.loads:
        load.active = False
    if currents is not None:
        grid.generators[0].Vset = 1.1
    else:
        pass
    for event in list(grid.short_circuit_event):
        grid.delete_short_circuit_event(event)
    for bus in grid.buses:
        grid.add_short_circuit_event(vg.ShortCircuitEvent(device=bus, fault_type=vg.FaultType.LLLG))
    options: vg.PowerFlowOptions = vg.PowerFlowOptions()
    prefault: vg.PowerFlowResults = vg.power_flow(grid, options)
    assert prefault.converged
    driver: vg.ShortCircuitDriver = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), options, prefault, None)
    driver.run()
    assert not driver.logger.has_errors(), str(driver.logger)
    assert np.all(driver.results.fault_solved == 1)
    if currents is not None:
        actual: np.ndarray = np.abs(np.diag(driver.results.ICurrent)) * 1000.0
        np.testing.assert_allclose(actual, currents, atol=0.01)
    else:
        pass
    relays: list = grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    for index, expected_times in enumerate(times):
        for relay, expected in zip(relays, expected_times):
            measured: float | None = evaluate_device_fault(driver, relay, index).clearing_time
            if expected is None:
                assert measured is None
            else:
                assert measured is not None
                assert measured + relay_delay == pytest.approx(expected, abs=0.0002)


@pytest.mark.parametrize('name,fractions,reference,delay', [
    ('08-reles-de-distancia', (.5, .85),
     [[.02, None, None], [.41, None, None], [.71, .02, None], [.71, .41, None],
      [.41, None, .02], [.71, None, .41]], 0.0),
    ('09-reles-de-sobrecorriente', (.5,),
     [[None, None, None, None, .7219], [None, None, None, .5925, .7901],
      [None, None, .44, .645, .8882], [None, .4755, None, None, .8138],
      [.3454, .503, None, None, .9011]], .03),
])
def test_laboratory_line_fault_protection(name: str, fractions: tuple[float, ...],
                                          reference: list[list[float | None]], delay: float) -> None:
    """Check relay operation for the published faults inside each line.

    :param name: Protection exercise network.
    :param fractions: Fault distances as fractions from each line's sending end.
    :param reference: Expected relay clearing times in seconds.
    :param delay: Additional relay operating delay in seconds.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid(name)
    for load in grid.loads:
        load.active = False
    if delay > 0.0:
        grid.generators[0].Vset = 1.1
    else:
        pass
    for event in list(grid.short_circuit_event):
        grid.delete_short_circuit_event(event)
    relays: list = grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    # Split each protected line at the published fault locations and move
    # its relay to the first section, preserving all sequence impedances.
    for line in list(grid.lines):
        middle: list[vg.Bus] = [grid.add_bus(vg.Bus(name=f'{line.name}_{fraction}', Vnom=line.bus_from.Vnom))
                                 for fraction in fractions]
        buses: list[vg.Bus] = [line.bus_from, *middle, line.bus_to]
        positions: tuple[float, ...] = (0.0, *fractions, 1.0)
        for index in range(len(buses) - 1):
            length: float = positions[index + 1] - positions[index]
            section: vg.Line = vg.Line(bus_from=buses[index], bus_to=buses[index + 1],
                name=f'{line.name}_{index}', r=line.R * length, x=line.X * length, b=line.B * length,
                r0=line.R0 * length, x0=line.X0 * length, b0=line.B0 * length,
                r2=line.R2 * length, x2=line.X2 * length, b2=line.B2 * length)
            grid.add_line(section)
            if index == 0:
                for relay in relays:
                    if relay.device is line:
                        relay.device = section
                    else:
                        pass
            else:
                pass
        grid.delete_line(line)
        for bus in middle:
            grid.add_short_circuit_event(vg.ShortCircuitEvent(device=bus, fault_type=vg.FaultType.LLLG))
    options: vg.PowerFlowOptions = vg.PowerFlowOptions()
    prefault: vg.PowerFlowResults = vg.power_flow(grid, options)
    assert prefault.converged
    driver: vg.ShortCircuitDriver = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), options, prefault, None)
    driver.run()
    assert not driver.logger.has_errors(), str(driver.logger)
    assert np.all(driver.results.fault_solved == 1)
    for index, expected_times in enumerate(reference):
        for relay, expected in zip(relays, expected_times):
            measured: float | None = evaluate_device_fault(driver, relay, index).clearing_time
            if expected is None:
                assert measured is None
            else:
                assert measured is not None
                assert measured + delay == pytest.approx(expected, abs=0.0002)


@pytest.mark.parametrize('name,filtered,reference', [
    ('10-armonicos-carga', False, [2.680249, 2.057286, 5.711571, 4.654332, 7.318851,
                                   4.395869, 3.289189, 6.141974, 7.797701]),
    ('10-armonicos-carga', True, [1.150634, 1.770539, 3.289547, 1.997438, 1.570462,
                                  3.820629, 2.830108, 3.888852, 4.490589]),
    ('10-armonicos-motor', False, [.117425, .090777, .143972, .204959, .160768, .151535,
                                   .145294, .212843, .196756, .204806, 3.411125, 5.523511]),
    ('10-armonicos-motor', True, [.210578, .181231, .294314, .367314, .313520, .303013,
                                  .290031, .436870, .402167, .375145, 2.695679, 4.193757]),
])
def test_laboratory_harmonics(name: str, filtered: bool, reference: list[float]) -> None:
    """Compare node voltage distortion with the exercise's saved reference tables.

    :param name: Load or motor harmonic network fixture.
    :param filtered: Enable the filter supplied in the model.
    :param reference: Phase-A voltage THD percentages at the numbered buses.
    :return: None.
    """
    grid: vg.MultiCircuit = load_laboratory_grid(name)
    # The published files omit the unregistered spectrum objects. Recreate
    # their specified harmonic orders before running the native driver.
    if name.endswith('carga'):
        spectrum: vg.HarmonicSpectrum = vg.HarmonicSpectrum(
            'Spectrum N5', entries='5,0.05,0;7,0.01,0;11,0.005,0;13,0.0025,0')
        next(load for load in grid.loads if load.name == 'C5').harmonic_spectrum = spectrum
    else:
        entries: str = ';'.join(f'{order},{1 / order},{180 if order % 6 == 5 else 0}'
                                for k in range(1, 9) for order in (6 * k - 1, 6 * k + 1))
        spectrum = vg.HarmonicSpectrum('Six-pulse spectrum', entries=entries)
        next(load for load in grid.loads if load.name == 'Rectificador+motor').harmonic_spectrum = spectrum
    grid.add_element(spectrum)
    # Disable the disconnected filter buses as well as their branches so
    # that the unfiltered case does not create floating harmonic islands.
    for bus in grid.buses:
        if bus.name in ('F5', 'F12a', 'F12b', 'F12t'):
            bus.active = filtered
        else:
            pass
    for collection in (grid.lines, grid.shunts, grid.series_reactances):
        for item in collection:
            if item.name.startswith('Filtro'):
                item.active = filtered
            else:
                pass
    driver = vg.Harmonics3phaseDriver(grid, vg.PowerFlowOptions())
    driver.run()
    assert not driver.logger.has_errors(), str(driver.logger)
    result = driver.results
    indices: list[int] = [list(result.bus_names).index(f'N{idx}') for idx in range(1, len(reference) + 1)]
    fundamental: np.ndarray = result.fundamental[indices, 1]
    harmonics: np.ndarray = result.voltage.reshape(len(result.orders), len(result.bus_names), 4)[:, indices, 1]
    thd: np.ndarray = np.sqrt((np.abs(harmonics / fundamental) ** 2).sum(axis=0)) * 100.0
    np.testing.assert_allclose(thd, reference, atol=0.01)
