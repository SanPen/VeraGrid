# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Import native AC voltage sources with the same physical PF and RMS circuit."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import prepare_dgs_circuit_for_rms
from VeraGridEngine.IO.dgs.parser.equipment.dgs_injection_conversions import add_elmvac_loads, add_elmvac_voltage_source



import math
from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus

import VeraGridEngine.IO.dgs.devices as dgs_dev
import VeraGridEngine.IO.dgs.devices as dgs_dev



from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.basic_structures import Logger


def make_source() -> dgs_dev.ElmVac:
    """Declare an exported finite voltage source with nontrivial units.

    :return: Voltage source in its native units.
    """
    source: dgs_dev.ElmVac = dgs_dev.ElmVac()
    source.ID = 'source'
    source.loc_name = 'AC source'
    source.usetp = 1.03
    source.phisetp = 12.0
    source.Unom = 120.0
    source.R1 = 1.0
    source.X1 = 9.0
    source.R0 = 3.0
    source.X0 = 30.0
    source.R2 = 2.0
    source.X2 = 10.0
    source.freq = 50.0
    return source


def test_elmvac_parser_retains_source_fields(tmp_path: Path) -> None:
    """Read physical source fields rather than discarding unregistered columns.

    :param tmp_path: Temporary export directory.
    :return: None.
    """
    path: Path = tmp_path / 'source.dgs'
    path.write_text('$$ElmVac;FID(a:40);itype(i);usetp(r);phisetp(r);R1(r);X1(r);R0(r);X0(r);R2(r);X2(r);Unom(r);freq(r);contbar(p);c_pmod(p)\n'
                    'source;0;1.03;12;1;9;3;30;2;10;120;50;terminal;model\n')
    circuit: DgsCircuit = DgsCircuit()
    circuit.parse_dgs(str(path))
    source: dgs_dev.ElmVac = circuit.elmvacs[0]
    assert source.usetp == 1.03 and source.phisetp == 12.0
    assert (source.R1, source.X1, source.R0, source.X0, source.R2, source.X2) == (1, 9, 3, 30, 2, 10)
    assert source.Unom == 120.0 and source.freq == 50.0
    assert source.contbar == 'terminal' and source.c_pmod == 'model'


@pytest.mark.parametrize('active', (True, False))
def test_elmvac_impedance_and_boundary_preserve_units_and_service(active: bool) -> None:
    """Keep the terminal distinct from the internal ideal source voltage.

    :param active: Exported source service state.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(name='Terminal', Vnom=110.0)
    grid.add_bus(terminal)
    source: dgs_dev.ElmVac = make_source()
    source.outserv = 0 if active else 1
    add_elmvac_voltage_source(source, grid, terminal, None, Logger())
    assert len(grid.buses) == 2 and len(grid.external_grids) == 1 and len(grid.series_reactances) == 1
    assert grid.external_grids[0].active == active
    assert grid.external_grids[0].Vm == pytest.approx(1.03 * 120 / 110)
    assert grid.external_grids[0].Va == pytest.approx(math.radians(12.0))
    assert grid.external_grids[0].bus is not terminal
    assert not terminal.is_slack
    assert grid.external_grids[0].bus.is_slack == active
    assert grid.series_reactances[0].active == active
    assert grid.series_reactances[0].bus_to is terminal
    assert grid.series_reactances[0].R == pytest.approx(1 / 121)
    assert grid.series_reactances[0].X == pytest.approx(9 / 121)
    assert grid.series_reactances[0].X2 == pytest.approx(10 / 121)


def test_elmvac_ideal_source_does_not_manufacture_impedance() -> None:
    """Attach a truly ideal source directly to its physical terminal.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(Vnom=120.0)
    grid.add_bus(terminal)
    source: dgs_dev.ElmVac = make_source()
    source.R1 = 0.0
    source.X1 = 0.0
    add_elmvac_voltage_source(source, grid, terminal, None, Logger())
    assert len(grid.buses) == 1 and len(grid.series_reactances) == 0
    assert grid.external_grids[0].bus is terminal


def test_elmvac_controlled_ideal_source_stays_external_grid() -> None:
    """Keep an ideal source on its controlled terminal as an ExternalGrid.

    Without impedance the internal and terminal voltages coincide, so no
    generator is needed.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(Vnom=120.0)
    grid.add_bus(terminal)
    source: dgs_dev.ElmVac = make_source()
    source.R1 = 0.0
    source.X1 = 0.0
    add_elmvac_voltage_source(source, grid, terminal, terminal, Logger())
    assert len(grid.generators) == 0 and len(grid.series_reactances) == 0
    assert grid.external_grids[0].bus is terminal


def test_elmvac_controlled_terminal_source_initializes_thevenin_from_pf() -> None:
    """Hold the controlled terminal and derive E = V + Z I from the power flow.

    PowerFactory fixes the terminal of an ElmVac whose controlled node is its
    own terminal. The power flow must hold that terminal at the setpoint, and
    RMS must start from the internal voltage behind R1 + jX1.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(name='Terminal', Vnom=110.0)
    grid.add_bus(terminal)
    source: dgs_dev.ElmVac = make_source()
    add_elmvac_voltage_source(source, grid, terminal, terminal, Logger())
    grid.add_load(terminal, gce.Load(P=10.0, Q=3.0))

    # One generator on the terminal, which is the slack; no internal bus.
    assert len(grid.buses) == 1 and len(grid.external_grids) == 0 and len(grid.series_reactances) == 0
    generator: gce.Generator = grid.generators[0]
    assert generator.bus is terminal and terminal.is_slack
    assert generator.R1 == pytest.approx(1 / 121) and generator.X1 == pytest.approx(9 / 121)
    assert generator.R0 == pytest.approx(3 / 121) and generator.X2 == pytest.approx(10 / 121)

    prepare_dgs_circuit_for_rms(grid, set(('source',)), Logger())
    assert generator.rms_template.name == "DGS external grid Thevenin RMS shell"

    pf: gce.PowerFlowResults = gce.power_flow(
        grid, options=gce.PowerFlowOptions(use_stored_guess=True))
    assert pf.converged
    setpoint: complex = (1.03 * 120 / 110) * np.exp(1j * math.radians(12.0))
    assert pf.voltage[0] == pytest.approx(setpoint, abs=1e-9)
    assert pf.gen_p[0] == pytest.approx(10.0, abs=1e-6)
    assert pf.gen_q[0] == pytest.approx(3.0, abs=1e-6)

    problem: RmsProblemDae = RmsProblemDae(grid, RmsOptions(), pf, logger=Logger())
    problem.set_events_group(None)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.01, h=0.001, max_iter=25)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert np.all(np.isfinite(values))

    # The Thevenin internal voltage must be the one behind the impedance.
    current: complex = np.conj(complex(pf.gen_p[0], pf.gen_q[0]) / grid.Sbase / setpoint)
    expected: complex = setpoint + complex(1 / 121, 9 / 121) * current
    internal: dict[str, float] = dict()
    for block in generator.rms_model.get_all_blocks():
        for variable in block.event_dict:
            if variable.name in ('E_internal', 'A_internal'):
                internal[variable.name] = problem.event_params_init_dict[variable.uid]
            else:
                pass
    assert internal['E_internal'] == pytest.approx(abs(expected), abs=1e-9)
    assert internal['A_internal'] == pytest.approx(np.angle(expected), abs=1e-9)


def test_elmvac_source_runs_pf_and_rms_under_load() -> None:
    """Solve a loaded source circuit with real convergence reports and RMS.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(name='Terminal', Vnom=110.0)
    grid.add_bus(terminal)
    source: dgs_dev.ElmVac = make_source()
    add_elmvac_voltage_source(source, grid, terminal, None, Logger())
    grid.add_load(terminal, gce.Load(P=10.0, Q=3.0))
    prepare_dgs_circuit_for_rms(grid, set(), Logger())
    pf: gce.PowerFlowResults = gce.power_flow(grid, scn_idx=0)
    assert len(pf.convergence_reports) > 0 and pf.converged
    assert np.all(np.abs(pf.voltage) > 0.5)
    assert abs(pf.Sf[0]) > 0.0
    assert abs(pf.voltage[0]) < abs(pf.voltage[1])
    problem: RmsProblemDae = RmsProblemDae(grid, RmsOptions(), pf, logger=Logger())
    problem.set_events_group(None)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.01, h=0.001, max_iter=25)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert times[-1] == pytest.approx(0.01)
    assert np.all(np.isfinite(values))


def test_inactive_elmvac_source_is_excluded_from_loaded_pf_and_rms() -> None:
    """Keep an out-of-service source from changing a supplied network.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(name='Terminal', Vnom=110.0)
    grid.add_bus(terminal)
    supplied: dgs_dev.ElmVac = make_source()
    supplied.ID = 'supplied'
    supplied.loc_name = 'Supplied source'
    supplied.R1 = 1.0
    supplied.X1 = 9.0
    supplied.usetp = 1.0
    supplied.phisetp = 0.0
    supplied.Unom = 110.0
    add_elmvac_voltage_source(supplied, grid, terminal, None, Logger())
    inactive: dgs_dev.ElmVac = make_source()
    inactive.ID = 'inactive'
    inactive.loc_name = 'Inactive source'
    inactive.outserv = 1
    add_elmvac_voltage_source(inactive, grid, terminal, None, Logger())
    grid.add_load(terminal, gce.Load(P=10.0, Q=3.0))
    prepare_dgs_circuit_for_rms(grid, set(), Logger())
    assert len(grid.external_grids) == 2
    assert len(grid.series_reactances) == 2
    assert not grid.external_grids[1].active
    assert grid.series_reactances[0].active
    assert not grid.series_reactances[1].active
    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    terminal_index: int = grid.buses.index(terminal)
    assert abs(pf.voltage[terminal_index]) > 0.5
    problem: RmsProblemDae = RmsProblemDae(grid, RmsOptions(), pf, logger=Logger())
    problem.set_events_group(None)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.01, h=0.001, max_iter=25)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert times[-1] == pytest.approx(0.01)
    assert np.isfinite(values).all()


def test_elmvac_ward_equivalent_remains_a_load() -> None:
    """Retain existing Ward net power and shunt conversion.

    :return: None.
    """
    source: dgs_dev.ElmVac = make_source()
    source.itype = 2
    source.Pload = 10.0
    source.Pgen = 2.0
    source.Qload = 4.0
    source.Qgen = 1.0
    dgs: DgsCircuit = DgsCircuit()
    dgs.elmvacs.append(source)
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(Vnom=120.0)
    grid.add_bus(terminal)
    add_elmvac_loads(dgs, grid, dict(((source.ID, list((0,))),)), Logger(), dict(), dict())
    assert len(grid.loads) == 1 and len(grid.external_grids) == 0
    assert grid.loads[0].P == 8.0 and grid.loads[0].Q == 3.0


def test_elmvac_ward_equivalent_runs_loaded_pf_and_rms() -> None:
    """Exercise the Ward P/Q and admittance host through PF and RMS.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    terminal: Bus = Bus(name='Ward terminal', Vnom=110.0)
    grid.add_bus(terminal)
    supply: dgs_dev.ElmVac = make_source()
    supply.ID = 'supply'
    supply.loc_name = 'Supply'
    supply.Unom = 110.0
    add_elmvac_voltage_source(supply, grid, terminal, None, Logger())
    ward: dgs_dev.ElmVac = make_source()
    ward.ID = 'ward'
    ward.loc_name = 'Ward equivalent'
    ward.itype = 2
    ward.Pload = 10.0
    ward.Pgen = 2.0
    ward.Qload = 4.0
    ward.Qgen = 1.0
    ward.Pzload = 1.0
    ward.Qzload = 0.5
    dgs: DgsCircuit = DgsCircuit()
    dgs.elmvacs.append(ward)
    add_elmvac_loads(dgs, grid, dict((('ward', list((0,))),)), Logger(),
                      dict(), dict())
    prepare_dgs_circuit_for_rms(grid, set(), Logger())
    assert len(grid.loads) == 1
    assert grid.loads[0].P == pytest.approx(8.0)
    assert grid.loads[0].Q == pytest.approx(3.0)
    assert grid.loads[0].G == pytest.approx(1.0)
    assert grid.loads[0].B == pytest.approx(-0.5)
    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    problem: RmsProblemDae = RmsProblemDae(grid, RmsOptions(), pf, logger=Logger())
    problem.set_events_group(None)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.01, h=0.001, max_iter=25)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert times[-1] == pytest.approx(0.01)
    assert np.isfinite(values).all()
