# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.equipment.dgs_network_conversions import convert_dgs_series_capacitor_to_reactance
from pathlib import Path
import numpy as np
import pytest
import VeraGridEngine.api as vge
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev



@pytest.mark.parametrize('z1,z0,z2', ((0.02+0.06j, 0.04+0.12j, 0.03+0.07j),
    (0.02+0.06j, 1e-20+1e-20j, 0j), (-0.06j, -0.08j, -0.07j), (-0.06j, 1e-20+1e-20j, 0j)))
def test_reactor_sequence_stamps_and_phase_kcl(z1: complex, z0: complex, z2: complex) -> None:
    """Check sequence eigenvalues, no charging and solved unbalanced phase KCL.

    :param z1: Positive-sequence inductive or capacitive impedance.
    :param z0: Homopolar impedance or legacy missing value.
    :param z2: Negative-sequence impedance or missing value.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit()
    source: vge.Bus = grid.add_bus(vge.Bus(Vnom=33, is_slack=True))
    target: vge.Bus = grid.add_bus(vge.Bus(Vnom=33))
    grid.add_generator(source, vge.Generator())
    grid.add_series_reactance(vge.SeriesReactance(bus_from=source, bus_to=target, r=z1.real, x=z1.imag,
        r0=z0.real, x0=z0.imag, r2=z2.real, x2=z2.imag))
    grid.add_load(target, vge.Load(P=6, Q=2, P1=3, P2=2, P3=1, Q1=1, Q2=0.7, Q3=0.3))
    nc: NumericalCircuit = compile_numerical_circuit_at(grid, fill_three_phase=True)
    a: complex = np.exp(2j*np.pi/3)
    transform: np.ndarray = np.array(((1, 1, 1), (1, a*a, a), (1, a, a*a)))
    expected: np.ndarray = np.diag(1 / np.array((z0 if abs(z0)>1e-10 else z1,
                                                 z1, z2 if abs(z2)>1e-10 else z1)))
    ys: np.ndarray = nc.passive_branch_data.Yff3[1:, 1:]
    np.testing.assert_allclose(np.linalg.solve(transform, ys @ transform), expected, atol=1e-12)
    np.testing.assert_allclose(nc.passive_branch_data.Yff3 + nc.passive_branch_data.Yft3, 0)
    np.testing.assert_allclose(nc.passive_branch_data.Ytt3, nc.passive_branch_data.Yff3)
    assert nc.passive_branch_data.phA[0] and nc.passive_branch_data.phB[0] and nc.passive_branch_data.phC[0]
    result: vge.PowerFlowResults3Ph = vge.power_flow3ph(grid, options=vge.PowerFlowOptions(tolerance=1e-9))
    assert result.converged
    voltage: np.ndarray = np.array((result.voltage_A[1], result.voltage_B[1], result.voltage_C[1]))
    source_voltage: np.ndarray = np.array((result.voltage_A[0], result.voltage_B[0], result.voltage_C[0]))
    np.testing.assert_allclose(ys @ (voltage-source_voltage),
        -np.conj(np.array((3+1j, 2+0.7j, 1+0.3j)) / voltage) * 3/100, atol=1e-9)


@pytest.mark.parametrize('sbase', (100.0, 200.0))
@pytest.mark.parametrize('balanced', (True, False))
@pytest.mark.parametrize('solver', (vge.SolverType.NR, vge.SolverType.LM, vge.SolverType.PowellDogLeg))
def test_imported_series_capacitor_phase_currents(sbase: float, balanced: bool,
                                                solver: vge.SolverType) -> None:
    """Check capacitor current in physical units and the balanced positive-sequence limit.

    :param sbase: Network power base in MVA.
    :param balanced: Use equal or unequal phase powers.
    :param solver: Existing power-flow algorithm, without fallback.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit(Sbase=sbase)
    source: vge.Bus = grid.add_bus(vge.Bus(name='Source', Vnom=400, is_slack=True))
    target: vge.Bus = grid.add_bus(vge.Bus(name='Target', Vnom=400))
    grid.add_generator(source, vge.Generator())
    capacitor: dgs_dev.ElmScap = dgs_dev.ElmScap()
    capacitor.ID = 'capacitor'
    capacitor.loc_name = 'Series capacitor'
    capacitor.ucn = 400.0
    capacitor.Curn = 4.0
    capacitor.xcap = 9.2
    from_cubic: dgs_dev.StaCubic = dgs_dev.StaCubic()
    from_cubic.fold_id = 'source'
    from_cubic.obj_bus = 0
    to_cubic: dgs_dev.StaCubic = dgs_dev.StaCubic()
    to_cubic.fold_id = 'target'
    to_cubic.obj_bus = 1
    logger: vge.Logger = vge.Logger()
    branch: vge.SeriesReactance = convert_dgs_series_capacitor_to_reactance(
        element=capacitor, buses=grid.buses,
        bus_by_terminal_id=dict((('source', source), ('target', target))),
        stacubic_dict=dict(),
        cubics_by_obj_id=dict((('capacitor', list((from_cubic, to_cubic))),)),
        logger=logger, sbase_mva=sbase)
    grid.add_series_reactance(branch)
    if balanced:
        power: np.ndarray = np.full(3, 100+30j, dtype=complex)
    else:
        power: np.ndarray = np.array((150+45j, 100+30j, 50+15j))
    grid.add_load(target, vge.Load(P=float(power.real.sum()), Q=float(power.imag.sum()),
        P1=power[0].real, P2=power[1].real, P3=power[2].real,
        Q1=power[0].imag, Q2=power[1].imag, Q3=power[2].imag))
    options: vge.PowerFlowOptions = vge.PowerFlowOptions(solver_type=solver, tolerance=1e-9,
        max_iter=100, retry_with_other_methods=False, control_q=False)
    result: vge.PowerFlowResults3Ph = vge.power_flow3ph(grid, options=options)
    assert result.converged
    voltage: np.ndarray = np.column_stack((result.voltage_A, result.voltage_B, result.voltage_C))
    # The load and the capacitor must draw the same phase current in kA.
    physical_voltage: np.ndarray = voltage * 400 / np.sqrt(3)
    current: np.ndarray = (physical_voltage[0]-physical_voltage[1]) / (-9.2j)
    np.testing.assert_allclose(current, np.conj(power/physical_voltage[1]), atol=1e-9)
    absorbed: complex = np.sum((physical_voltage[0]-physical_voltage[1])*np.conj(current))
    assert abs(absorbed.real) < 1e-10 and absorbed.imag < 0
    assert branch.R == 0 and branch.X < 0
    if balanced:
        # Both formulations must represent the same balanced physical branch.
        positive: vge.PowerFlowResults = vge.power_flow(grid, options=options)
        assert positive.converged
        np.testing.assert_allclose(result.voltage_A, positive.voltage, atol=1e-8)
    else:
        pass


def convert_capacitor_between(capacitor: dgs_dev.ElmScap, from_dc: bool, to_dc: bool,
                              logger: vge.Logger) -> vge.SeriesReactance | vge.Switch:
    """Convert one exported capacitor between two buses of the given domains.

    :param capacitor: Exported series capacitor.
    :param from_dc: The from terminal is DC.
    :param to_dc: The to terminal is DC.
    :param logger: Import logger.
    :return: Imported branch.
    """
    plus: vge.Bus = vge.Bus(name='DC+', Vnom=0.575, is_dc=from_dc)
    minus: vge.Bus = vge.Bus(name='DC-', Vnom=0.575, is_dc=to_dc)
    from_cubic: dgs_dev.StaCubic = dgs_dev.StaCubic()
    from_cubic.fold_id = 'plus'
    from_cubic.obj_bus = 0
    to_cubic: dgs_dev.StaCubic = dgs_dev.StaCubic()
    to_cubic.fold_id = 'minus'
    to_cubic.obj_bus = 1
    return convert_dgs_series_capacitor_to_reactance(
        element=capacitor, buses=list((plus, minus)),
        bus_by_terminal_id=dict((('plus', plus), ('minus', minus))),
        stacubic_dict=dict(),
        cubics_by_obj_id=dict(((capacitor.ID, list((from_cubic, to_cubic))),)),
        logger=logger)


def test_dc_link_capacitor_without_conductance_export_stays_open(tmp_path: Path) -> None:
    """Keep the exported DC link capacitor open and ask for its missing gcap.

    :param tmp_path: Temporary export directory.
    """
    path: Path = tmp_path / 'dc_link.dgs'
    path.write_text('$$ElmScap;FID(a:40);OP(a:1);loc_name(a:80);fold_id(p);ucn(r);outserv(i);'
                    'xcap(r);Curn(r);for_name(a:100)\n'
                    '1151;C;Series Capacitor;1150;1.15;0;0;65.21739;\n')
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(str(path))
    capacitor: dgs_dev.ElmScap = circuit.elmscaps[0]
    assert (capacitor.ccap, capacitor.gcap, capacitor.nphases) == (None, None, None)
    logger: vge.Logger = vge.Logger()
    branch: vge.Switch = convert_capacitor_between(capacitor, True, True, logger)
    assert isinstance(branch, vge.Switch) and not branch.active and branch.normal_open
    assert len(logger.entries) == 1 and 'gcap' in logger.entries[0].msg
    assert logger.entries[0].device == 'Series Capacitor'


def test_declared_ideal_dc_capacitor_stays_open_without_warning(tmp_path: Path) -> None:
    """Accept a DC capacitor exported with C, zero conductance and one phase.

    :param tmp_path: Temporary export directory.
    """
    path: Path = tmp_path / 'dc_link_declared.dgs'
    path.write_text('$$ElmScap;FID(a:40);OP(a:1);loc_name(a:80);fold_id(p);ucn(r);outserv(i);'
                    'xcap(r);Curn(r);for_name(a:100);ccap(r);gcap(r);nphases(i);systp(i)\n'
                    '1537;C;Cdc;1536;1.15;0;0;65.21739;;1.701323;0;1;1\n')
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(str(path))
    capacitor: dgs_dev.ElmScap = circuit.elmscaps[0]
    assert (capacitor.ccap, capacitor.gcap, capacitor.nphases) == (1.701323, 0.0, 1)
    logger: vge.Logger = vge.Logger()
    branch: vge.Switch = convert_capacitor_between(capacitor, True, True, logger)
    assert isinstance(branch, vge.Switch) and not branch.active and branch.normal_open
    assert branch.rate == pytest.approx(1.15 * 65.21739)
    assert len(logger.entries) == 0


@pytest.mark.parametrize('field,value,message', (
    ('gcap', 1e-3, 'leakage'), ('gcap', -1e-3, 'non-negative gcap'), ('gcap', float('nan'), 'non-negative gcap'),
    ('ccap', 0.0, 'ccap'), ('ccap', -1.0, 'ccap'), ('ccap', float('inf'), 'ccap'),
    ('nphases', 3, 'nphases')))
def test_declared_dc_capacitor_data_fails_closed(field: str, value: float, message: str) -> None:
    """Reject declared leakage, capacitance or phase data the open circuit cannot honour.

    :param field: Exported capacitor field.
    :param value: Declared field value.
    :param message: Diagnostic fragment.
    """
    capacitor: dgs_dev.ElmScap = dgs_dev.ElmScap()
    capacitor.ID = 'cdc'
    capacitor.loc_name = 'Cdc'
    capacitor.ucn = 1.15
    capacitor.Curn = 65.21739
    capacitor.ccap = 1.70132
    capacitor.gcap = 0.0
    capacitor.nphases = 1
    setattr(capacitor, field, value)
    with pytest.raises(ValueError, match=message):
        convert_capacitor_between(capacitor, True, True, vge.Logger())


@pytest.mark.parametrize('from_dc,to_dc', ((True, False), (False, True)))
def test_capacitor_between_ac_and_dc_fails(from_dc: bool, to_dc: bool) -> None:
    """Reject a capacitor joining AC and DC domains.

    :param from_dc: The from terminal is DC.
    :param to_dc: The to terminal is DC.
    """
    capacitor: dgs_dev.ElmScap = dgs_dev.ElmScap()
    capacitor.ID = 'cdc'
    capacitor.loc_name = 'Cdc'
    capacitor.ucn = 1.15
    capacitor.Curn = 65.21739
    with pytest.raises(ValueError, match='AC and DC'):
        convert_capacitor_between(capacitor, from_dc, to_dc, vge.Logger())


@pytest.mark.parametrize("frequency_hz", (50.0, 60.0))
def test_ac_series_capacitor_uses_configured_capacitance_in_power_flow(frequency_hz: float) -> None:
    """Match physical capacitor current when exported reactance is stale.

    :param frequency_hz: AC grid frequency in Hz.
    :return: None.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit(Sbase=100.0)
    grid.fBase = frequency_hz
    source: vge.Bus = grid.add_bus(vge.Bus(name="Source", Vnom=400.0, is_slack=True))
    target: vge.Bus = grid.add_bus(vge.Bus(name="Target", Vnom=400.0))
    grid.add_generator(source, vge.Generator(vset=1.0))
    grid.add_load(target, vge.Load(P=300.0, Q=90.0))
    capacitor: dgs_dev.ElmScap = dgs_dev.ElmScap()
    capacitor.ID, capacitor.loc_name = "capacitor", "Capacitor"
    capacitor.ucn, capacitor.Curn = 400.0, 4.0
    capacitor.ccap, capacitor.xcap = 0.000511, 6.22175
    first: dgs_dev.StaCubic = dgs_dev.StaCubic()
    first.fold_id, first.obj_bus = "source", 0
    second: dgs_dev.StaCubic = dgs_dev.StaCubic()
    second.fold_id, second.obj_bus = "target", 1
    branch: vge.SeriesReactance | vge.Switch = convert_dgs_series_capacitor_to_reactance(
        element=capacitor, buses=grid.buses,
        bus_by_terminal_id=dict((("source", source), ("target", target))),
        stacubic_dict=dict(),
        cubics_by_obj_id=dict((("capacitor", list((first, second))),)),
        logger=vge.Logger(), sbase_mva=grid.Sbase, frequency_hz=frequency_hz)
    assert isinstance(branch, vge.SeriesReactance)
    grid.add_series_reactance(branch)
    result: vge.PowerFlowResults = vge.power_flow(grid, vge.PowerFlowOptions(tolerance=1e-10))
    assert result.converged

    # Verify KCL against physical C and frequency, independently of imported X.
    impedance: complex = -1j / (2.0 * np.pi * frequency_hz * 0.000511) / 1600.0
    current: complex = (result.voltage[0] - result.voltage[1]) / impedance
    expected: complex = np.conj((3.0 + 0.9j) / result.voltage[1])
    np.testing.assert_allclose(current, expected, atol=1e-8)
