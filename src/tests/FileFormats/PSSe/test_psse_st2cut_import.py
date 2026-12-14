# SPDX-License-Identifier: MPL-2.0
"""ST2CUT DYR conversion and selected live measurements."""

import pytest
import numpy as np
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import (
    make_raw_case, test_adapter_initializes_at_a_real_power_flow_equilibrium as verify_equilibrium,
)


@pytest.mark.parametrize('revision', (33, 34, 35, 36))
@pytest.mark.parametrize('header', ('1 0 3 0', '0 0 5 2', '4 0 0 0'))
def test_st2cut_import_connects_both_reviewed_inputs(revision: int, header: str) -> None:
    """Import both selectors and retain torque rather than terminal power."""
    case: PsseCircuit = make_raw_case()
    case.REV = revision
    data: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                 "1 'EXST1' '01' .02 .2 -.2 1 5 20 .02 5 -5 .01 .1 1 /\n"
                 f"1 'ST2CUT' '01' {header} .01 -.02 .02 .1 5 5 .2 .05 .3 .1 .1 .05 .1 -.1 0 0 /")
    assert case.add_auxiliary(parse_dyr(data, version=revision))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    root: Block = grid.generators[0].rms_template.block
    stabilizer: Block = next(block for block in root.children if 'ST2CUT' in block.name)
    if header.startswith('1'):
        signal_names: set[str] = {variable.name for equation in root.algebraic_eqs
                                  if stabilizer.in_vars[1] in equation.get_vars()
                                  for variable in equation.get_vars()}
        assert 'Te' in signal_names
        assert 'Pg' not in signal_names
    else:
        pass


@pytest.mark.parametrize('header,cutoffs', (('2 0 0 0', '0 0'), ('1 0 0 0', '-.1 .1')))
def test_st2cut_unsupported_inputs_do_not_partially_convert(header: str, cutoffs: str) -> None:
    """Reject unresolved frequency and invalid relative voltage cutoffs atomically."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    data: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                 "1 'EXST1' '01' .02 .2 -.2 1 5 20 .02 5 -5 .01 .1 1 /\n"
                 f"1 'ST2CUT' '01' {header} .01 -.02 .02 .1 5 5 .2 .05 .3 .1 .1 .05 .1 -.1 {cutoffs} /")
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status != PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


def test_st2cut_relative_cutoffs_bind_initial_terminal_voltage() -> None:
    """A DYR cutoff uses the host terminal voltage at initialization as its reference."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    data: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                 "1 'EXST1' '01' .02 .2 -.2 1 5 20 .02 5 -5 .01 .1 1 /\n"
                 "1 'ST2CUT' '01' 1 0 3 0 .01 -.02 .02 .1 5 5 .2 .05 .3 .1 .1 .05 .1 -.1 .1 -.1 /")
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    root: Block = grid.generators[0].rms_template.block
    stabilizer: Block = next(block for block in root.children if 'ST2CUT' in block.name)
    reference: Var = next(variable for variable in stabilizer.event_dict
                          if variable.name.startswith('InitialTerminalVoltagePu_'))
    assert root.in_vars[0] in stabilizer.event_dict[reference].get_vars()


def test_st2cut_accelerating_power_uses_machine_base() -> None:
    """The selected signal is shaft accelerating power on the machine base."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = 50.
    data: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                 "1 'EXST1' '01' .02 .2 -.2 1 5 20 .02 5 -5 .01 .1 1 /\n"
                 "1 'ST2CUT' '01' 4 0 0 0 1 0 .02 .1 5 5 .2 .05 .3 .1 .1 .05 .1 -.1 0 0 /")
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    root: Block = grid.generators[0].rms_template.block
    machine: Block = root.children[0]
    stabilizer: Block = next(block for block in root.children if 'ST2CUT' in block.name)
    equation: Expr = next(item for item in root.algebraic_eqs if stabilizer.in_vars[0] in item.get_vars())
    torque: Var = next(variable for variable in machine.out_vars if variable.name == 'Te')
    values: dict[int, float] = dict(((stabilizer.in_vars[0].uid, .22), (machine.in_vars[2].uid, .6),
                                    (torque.uid, .5), (machine.out_vars[2].uid, 1.1)))
    assert equation.eval_uid(values) == pytest.approx(0.)


@pytest.mark.parametrize('use_runtime', (False, True))
@pytest.mark.parametrize('cutoffs', ('0 0', '.1 -.1'))
def test_st2cut_connected_equilibrium(use_runtime: bool, cutoffs: str) -> None:
    """Both paths initialize in a solved network and its duplicated runtime model."""
    controller: str = ("1 'EXST1' '01' .02 .2 -.2 1 5 20 .02 5 -5 .01 .1 1 /\n"
                       f"1 'ST2CUT' '01' 1 0 3 0 .01 -.02 .02 .1 5 5 .2 .05 .3 .1 .1 .05 .1 -.1 {cutoffs} /")
    verify_equilibrium('GENROU', '8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0', controller, use_runtime)


@pytest.mark.parametrize('header', ('1 0 3 0', '4 0 0 0'))
def test_st2cut_responds_to_connected_load_change(header: str) -> None:
    """The imported dual-input controller responds to a solved-network disturbance."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    data: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                 "1 'EXST1' '01' .02 .2 -.2 1 5 20 .02 5 -5 .01 .1 1 /\n"
                 f"1 'ST2CUT' '01' {header} 1 1 .02 .1 5 5 .2 .05 .3 .1 .1 .05 .1 -.1 0 0 /")
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    bus: gce.Bus
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='load rejection')
    grid.add_rms_events_group(group)
    load_power: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                           for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.03, value=0., group=group,
                                    force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.1, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    signal: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                       for variable in block.algebraic_vars if variable.name.startswith('VsPu_'))
    values: np.ndarray = driver.results.get_vars_data([signal])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(np.abs(values - values[0])) > 1e-6
