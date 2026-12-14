# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import numpy as np
import pytest

import VeraGridEngine.api as vg


def _build_opendss_benchmark_grid() -> tuple[vg.MultiCircuit, vg.Bus, float]:
    """
    Build the 4-bus 115/20 kV Dyn1 benchmark network matching the OpenDSS-C 10.0.0.1 reference.

    :return: Tuple of (grid, faulted_bus, zbase_20kv).
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    b1: vg.Bus = grid.add_bus(vg.Bus(name="B1", Vnom=115.0, is_slack=True))
    b2: vg.Bus = grid.add_bus(vg.Bus(name="B2", Vnom=115.0))
    b3: vg.Bus = grid.add_bus(vg.Bus(name="B3", Vnom=20.0))
    b4: vg.Bus = grid.add_bus(vg.Bus(name="B4", Vnom=20.0))

    zbase_115: float = 115.0 ** 2 / 100.0
    zbase_20: float = 20.0 ** 2 / 100.0

    # Source at B1: R1=0.66125, X1=6.6125, R0=1.3225, X0=13.225 Ohm
    grid.add_generator(
        b1,
        vg.Generator(
            r1=0.66125 / zbase_115,
            x1=6.6125 / zbase_115,
            r2=0.66125 / zbase_115,
            x2=6.6125 / zbase_115,
            r0=1.3225 / zbase_115,
            x0=13.225 / zbase_115,
        ),
    )

    # Line L12 (115 kV): R1=1.3225, X1=13.225, R0=3.9675, X0=39.675 Ohm
    grid.add_line(
        vg.Line(
            bus_from=b1,
            bus_to=b2,
            r=1.3225 / zbase_115,
            x=13.225 / zbase_115,
            r2=1.3225 / zbase_115,
            x2=13.225 / zbase_115,
            r0=3.9675 / zbase_115,
            x0=39.675 / zbase_115,
        )
    )

    # Transformer T23 (115/20 kV Dyn1, 100 MVA, R=0.8%, X=8%)
    tr: vg.Transformer2W = vg.Transformer2W(
        bus_from=b2,
        bus_to=b3,
        HV=115.0,
        LV=20.0,
        rate=100.0,
        r=0.008,
        x=0.08,
        r2=0.008,
        x2=0.08,
        r0=0.008,
        x0=0.08,
        conn_f=vg.WindingType.Delta,
        conn_t=vg.WindingType.GroundedStar,
    )
    tr.vector_group_number = 1
    grid.add_transformer2w(tr)

    # Line L34 (20 kV): R1=0.08, X1=0.60, R0=0.24, X0=1.80 Ohm
    grid.add_line(
        vg.Line(
            bus_from=b3,
            bus_to=b4,
            r=0.08 / zbase_20,
            x=0.60 / zbase_20,
            r2=0.08 / zbase_20,
            x2=0.60 / zbase_20,
            r0=0.24 / zbase_20,
            x0=1.80 / zbase_20,
        )
    )

    return grid, b4, zbase_20


@pytest.mark.parametrize(
    'fault_type,phases,phase_index,reference_ka,reference_angle,fault_resistance_ohm',
    [(vg.FaultType.LLLG, vg.PhasesShortCircuit.abc, 0, 7.54854, -113.54, 0.0),
     (vg.FaultType.LLLG, vg.PhasesShortCircuit.abc, 0, 7.54854, -113.54, 0.0001),
     (vg.FaultType.LLLG, vg.PhasesShortCircuit.abc, 0, 4.35566, -64.98, 2.0),
     (vg.FaultType.LG, vg.PhasesShortCircuit.a, 0, 6.66604, -113.19, 0.0),
     (vg.FaultType.LG, vg.PhasesShortCircuit.a, 0, 6.66604, -113.19, 0.0001),
     (vg.FaultType.LG, vg.PhasesShortCircuit.b, 1, 6.66604, 126.81, 0.0),
     (vg.FaultType.LG, vg.PhasesShortCircuit.c, 2, 6.66604, 6.81, 0.0),
     (vg.FaultType.LL, vg.PhasesShortCircuit.bc, 1, 6.53723, 156.46, 0.0),
     (vg.FaultType.LL, vg.PhasesShortCircuit.bc, 1, 6.53723, 156.46, 0.0001),
     (vg.FaultType.LL, vg.PhasesShortCircuit.ca, 2, 6.53723, 36.46, 0.0),
     (vg.FaultType.LL, vg.PhasesShortCircuit.ab, 0, 6.53723, -83.54, 0.0),
     (vg.FaultType.LLG, vg.PhasesShortCircuit.bc, 1, 7.21587, 132.03, 0.0),
     (vg.FaultType.LLG, vg.PhasesShortCircuit.bc, 1, 7.21587, 132.03, 0.0001),
     (vg.FaultType.LLG, vg.PhasesShortCircuit.ca, 2, 7.21587, 12.03, 0.0),
     (vg.FaultType.LLG, vg.PhasesShortCircuit.ab, 0, 7.21587, -107.97, 0.0)],
)
def test_phase_fault_current_and_power_against_opendss(fault_type: vg.FaultType,
                                                        phases: vg.PhasesShortCircuit,
                                                        phase_index: int,
                                                        reference_ka: float,
                                                        reference_angle: float,
                                                        fault_resistance_ohm: float) -> None:
    """Compare phase currents and prefault-voltage-based power with OpenDSS.

    :param fault_type: Fault configuration.
    :param phases: Faulted conductors.
    :param phase_index: Phase of the published OpenDSS reference current.
    :param reference_ka: Reference current magnitude in kA.
    :param reference_angle: Reference current angle in degrees.
    :param fault_resistance_ohm: Bolted or near-bolted fault resistance.
    :return: None.
    """
    grid, bus, zbase = _build_opendss_benchmark_grid()
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False)
    prefault = vg.power_flow3ph(grid, options)
    assert prefault.converged
    grid.add_short_circuit_event(vg.ShortCircuitEvent(device=bus, fault_type=fault_type,
        method=vg.MethodShortCircuit.phases, phases=phases, r_fault=fault_resistance_ohm / zbase))
    study: vg.ShortCircuitDriver = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), options, None, prefault)
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.results.fault_solved[0] == 1
    currents: np.ndarray = np.array([study.results.ICurrentA[3, 0], study.results.ICurrentB[3, 0],
                                    study.results.ICurrentC[3, 0]])
    powers: np.ndarray = np.array([study.results.SCpowerA[3, 0], study.results.SCpowerB[3, 0],
                                  study.results.SCpowerC[3, 0]])
    reference_current: complex = reference_ka * np.exp(1j * np.deg2rad(reference_angle))
    assert currents[phase_index] == pytest.approx(reference_current, rel=0.001)
    voltage: np.ndarray = np.array([prefault.voltage_A[3], prefault.voltage_B[3], prefault.voltage_C[3]])
    reference_power: complex = (20.0 / np.sqrt(3.0)) * voltage[phase_index] * np.conj(reference_current)
    assert powers[phase_index] == pytest.approx(reference_power, rel=0.001)
    np.testing.assert_allclose(powers, (20.0 / np.sqrt(3.0)) * voltage * np.conj(currents), rtol=1e-6, atol=1e-5)
    assert study.results.SCpower[3, 0] == pytest.approx(sum(powers), rel=1e-6)
    assert abs(study.results.ICurrent[3, 0]) == pytest.approx(max(abs(currents)), rel=1e-6)
    assert np.all(study.results.ICurrentA[:3, 0] == 0)
    # Each phase uses one third of the three-phase power base.
    assert study.results.SfA[1, 0] == pytest.approx(
        study.results.voltageA[2, 0] * np.conj(study.results.IfA[1, 0]) * grid.Sbase / 3.0, rel=1e-6)
    if fault_type == vg.FaultType.LL:
        assert currents[phase_index] == pytest.approx(-currents[(phase_index + 1) % 3], rel=1e-6)
    else:
        pass
    if fault_type == vg.FaultType.LLLG:
        assert abs(study.results.SCpower[3, 0]) == pytest.approx(np.sqrt(3.0) * 20.0 * reference_ka, rel=0.001)
    else:
        pass


@pytest.mark.parametrize(
    "fault_type,phases,rf_ohm,opendss_mag_ka,opendss_ang_deg",
    [
        (vg.FaultType.LLL, vg.PhasesShortCircuit.abc, 0.0, 7.54854, -113.54),
        (vg.FaultType.LLL, vg.PhasesShortCircuit.abc, 2.0, 4.35566, -64.98),
        (vg.FaultType.LG, vg.PhasesShortCircuit.a, 0.0, 6.66604, -113.19),
        (vg.FaultType.LL, vg.PhasesShortCircuit.bc, 0.0, 6.53723, 156.46),
        (vg.FaultType.LLG, vg.PhasesShortCircuit.bc, 0.0, 7.21587, 132.03),
    ],
)
def test_sequence_short_circuit_matches_opendss_reference(
    fault_type: vg.FaultType,
    phases: vg.PhasesShortCircuit,
    rf_ohm: float,
    opendss_mag_ka: float,
    opendss_ang_deg: float,
) -> None:
    """
    Compare sequence short-circuit fault current (magnitude and angle) against OpenDSS-C 10.0.0.1.

    :param fault_type: Short-circuit fault type.
    :param phases: Faulted phase selection.
    :param rf_ohm: Fault resistance in Ohm.
    :param opendss_mag_ka: Reference fault current magnitude from OpenDSS-C in kA.
    :param opendss_ang_deg: Reference fault current angle from OpenDSS-C in degrees.
    :return: None.
    """
    grid, fault_bus, zbase_20 = _build_opendss_benchmark_grid()
    pf_options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False)
    pf = vg.power_flow(grid, pf_options)
    assert pf.converged

    grid.add_short_circuit_event(
        vg.ShortCircuitEvent(
            device=fault_bus,
            fault_type=fault_type,
            method=vg.MethodShortCircuit.sequences,
            phases=phases,
            r_fault=rf_ohm / zbase_20,
            x_fault=0.0,
        )
    )
    sc = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), pf_options, pf, None)
    sc.run()

    assert not sc.logger.has_errors(), str(sc.logger)
    assert sc.results.fault_solved[0] == 1

    i_fault_ka: complex = sc.results.ICurrent[3, 0]
    np.testing.assert_allclose(abs(i_fault_ka), opendss_mag_ka, rtol=1e-4)
    np.testing.assert_allclose(np.angle(i_fault_ka, deg=True), opendss_ang_deg, atol=0.05)


@pytest.mark.parametrize(
    "fault_type,phases,opendss_mag_ka,opendss_ang_deg,rtol_mag,atol_ang",
    [
        (vg.FaultType.LG, vg.PhasesShortCircuit.a, 0.044816, -80.20, 1e-3, 0.05),
        (vg.FaultType.LL, vg.PhasesShortCircuit.bc, 0.064866, -170.32, 1e-3, 0.05),
        (vg.FaultType.LLG, vg.PhasesShortCircuit.bc, 0.066696, 176.08, 5e-3, 0.5),
    ],
)
def test_sequence_capacitive_line_with_rf_matches_opendss_reference(
    fault_type: vg.FaultType,
    phases: vg.PhasesShortCircuit,
    opendss_mag_ka: float,
    opendss_ang_deg: float,
    rtol_mag: float,
    atol_ang: float,
) -> None:
    """
    Compare a 20 kV 50 km capacitive feeder with Rf = 1.5 Ohm against OpenDSS-C 10.0.0.1.

    :param fault_type: Short-circuit fault type.
    :param phases: Faulted phase selection.
    :param opendss_mag_ka: Reference fault current magnitude from OpenDSS-C in kA.
    :param opendss_ang_deg: Reference fault current angle from OpenDSS-C in degrees.
    :param rtol_mag: Relative magnitude tolerance.
    :param atol_ang: Absolute angle tolerance in degrees.
    :return: None.
    """
    zbase_20: float = 20.0 ** 2 / 100.0
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    grid.fBase = 60.0
    b1: vg.Bus = grid.add_bus(vg.Bus(name="B1", Vnom=20.0, is_slack=True))
    b2: vg.Bus = grid.add_bus(vg.Bus(name="B2", Vnom=20.0))

    grid.add_generator(
        b1,
        vg.Generator(
            r1=0.2 / zbase_20,
            x1=2.0 / zbase_20,
            r2=0.2 / zbase_20,
            x2=2.0 / zbase_20,
            r0=0.4 / zbase_20,
            x0=4.0 / zbase_20,
        ),
    )

    b1_pu: float = 2.0 * np.pi * 60.0 * (12.0 * 50.0 * 1e-9) * zbase_20
    b0_pu: float = 2.0 * np.pi * 60.0 * (6.0 * 50.0 * 1e-9) * zbase_20
    grid.add_line(
        vg.Line(
            bus_from=b1,
            bus_to=b2,
            r=25.0 / zbase_20,
            x=150.0 / zbase_20,
            b=b1_pu,
            r2=25.0 / zbase_20,
            x2=150.0 / zbase_20,
            b2=b1_pu,
            r0=75.0 / zbase_20,
            x0=450.0 / zbase_20,
            b0=b0_pu,
        )
    )

    pf_options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False)
    pf = vg.power_flow(grid, pf_options)
    assert pf.converged

    grid.add_short_circuit_event(
        vg.ShortCircuitEvent(
            device=b2,
            fault_type=fault_type,
            method=vg.MethodShortCircuit.sequences,
            phases=phases,
            r_fault=1.5 / zbase_20,
            x_fault=0.0,
        )
    )
    sc = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), pf_options, pf, None)
    sc.run()

    assert not sc.logger.has_errors(), str(sc.logger)
    assert sc.results.fault_solved[0] == 1

    i_fault_ka: complex = sc.results.ICurrent[1, 0]
    np.testing.assert_allclose(abs(i_fault_ka), opendss_mag_ka, rtol=rtol_mag)
    np.testing.assert_allclose(np.angle(i_fault_ka, deg=True), opendss_ang_deg, atol=atol_ang)


@pytest.mark.parametrize(
    "fault_type,phases,opendss_mag_ka,opendss_ang_deg",
    [
        (vg.FaultType.LLL, vg.PhasesShortCircuit.abc, 3.28403, -84.58),
        (vg.FaultType.LG, vg.PhasesShortCircuit.a, 2.17668, -84.61),
        (vg.FaultType.LL, vg.PhasesShortCircuit.bc, 2.84405, -174.58),
        (vg.FaultType.LLG, vg.PhasesShortCircuit.bc, 2.95881, 21.39),
    ],
)
def test_sequence_meshed_two_source_matches_opendss_reference(
    fault_type: vg.FaultType,
    phases: vg.PhasesShortCircuit,
    opendss_mag_ka: float,
    opendss_ang_deg: float,
) -> None:
    """
    Compare a 138 kV meshed 3-bus 2-source network against OpenDSS-C 10.0.0.1.

    :param fault_type: Short-circuit fault type.
    :param phases: Faulted phase selection.
    :param opendss_mag_ka: Reference fault current magnitude from OpenDSS-C in kA.
    :param opendss_ang_deg: Reference fault current angle from OpenDSS-C in degrees.
    :return: None.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    grid.fBase = 60.0
    b1: vg.Bus = grid.add_bus(vg.Bus(name="B1", Vnom=138.0, is_slack=True))
    b2: vg.Bus = grid.add_bus(vg.Bus(name="B2", Vnom=138.0, is_slack=True))
    b3: vg.Bus = grid.add_bus(vg.Bus(name="B3", Vnom=138.0))

    grid.add_generator(
        b1,
        vg.Generator(vset=1.0, r1=0.01, x1=0.10, r2=0.01, x2=0.10, r0=0.02, x0=0.20),
    )
    grid.add_generator(
        b2,
        vg.Generator(vset=1.0, r1=0.015, x1=0.15, r2=0.015, x2=0.15, r0=0.03, x0=0.30),
    )

    grid.add_line(vg.Line(bus_from=b1, bus_to=b2, r=0.02, x=0.20, r2=0.02, x2=0.20, r0=0.06, x0=0.60))
    grid.add_line(vg.Line(bus_from=b1, bus_to=b3, r=0.01, x=0.12, r2=0.01, x2=0.12, r0=0.03, x0=0.36))
    grid.add_line(vg.Line(bus_from=b2, bus_to=b3, r=0.015, x=0.15, r2=0.015, x2=0.15, r0=0.045, x0=0.45))

    pf_options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False)
    pf = vg.power_flow(grid, pf_options)
    assert pf.converged

    grid.add_short_circuit_event(
        vg.ShortCircuitEvent(
            device=b3,
            fault_type=fault_type,
            method=vg.MethodShortCircuit.sequences,
            phases=phases,
            r_fault=0.0,
            x_fault=0.0,
        )
    )
    sc = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), pf_options, pf, None)
    sc.run()

    assert not sc.logger.has_errors(), str(sc.logger)
    assert sc.results.fault_solved[0] == 1

    i_fault_ka: complex = sc.results.ICurrent[2, 0]
    np.testing.assert_allclose(abs(i_fault_ka), opendss_mag_ka, rtol=1e-4)
    np.testing.assert_allclose(np.angle(i_fault_ka, deg=True), opendss_ang_deg, atol=0.05)
