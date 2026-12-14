# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Import a CSVGN1/STBSVC pair with a live machine measurement."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.versioned.v35.generator import RawGeneratorV35
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Simulations.Rms.deferred_branch_signals import resolve_deferred_branch_signals
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


def make_case(first_selector: int = 1, second_selector: int = 1, remote_bus: int = 0,
              duplicate_svc: bool = False) -> PsseCircuit:
    """Prepare two source machines and the SVC controller records.

    :param first_selector: First stabilizer signal selector.
    :param second_selector: Second stabilizer signal selector.
    :param remote_bus: Second signal's selected bus.
    :param duplicate_svc: Add a second SVC observing the same remote machine.
    :return: Source case with attached records.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].PG = 0.
    case.generators[0].QG = 0.
    remote: RawGeneratorV35 = RawGeneratorV35()
    remote.I = 2
    remote.ID = '02'
    remote.MBASE = 50.
    remote.ZR = .01
    remote.ZX = .2
    remote.PG = 20.
    remote.QG = 5.
    remote.QT = 30.
    remote.QB = -20.
    remote.PT = 50.
    remote.PB = 0.
    remote.STAT = 1
    case.generators.append(remote)
    first_reference: str = "1 2 'A'" if first_selector == 2 else "2 0 '02'"
    source: str = (
        "1 'CSVGN1' '01' 2 0 0 0 0 .1 -10 2 -1 50 /\n"
        + f"1 'STBSVC' '01' {first_selector} {second_selector} {first_reference} {remote_bus} "
        '1 .1 .1 .2 .3 1 1 .2 1 .1 .1 .2 /\n'
        "2 'GENROU' '02' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /"
    )
    if duplicate_svc:
        extra: RawGeneratorV35 = RawGeneratorV35()
        extra.I = 1
        extra.ID = '03'
        extra.MBASE = 50.
        extra.PG = 0.
        extra.QG = 0.
        extra.QT = 30.
        extra.QB = -20.
        extra.PT = 50.
        extra.PB = 0.
        extra.STAT = 1
        case.generators.append(extra)
        source += ("\n1 'CSVGN1' '03' 2 0 0 0 0 .1 -10 2 -1 50 /\n"
                   "1 'STBSVC' '03' 1 1 2 0 '02' 0 1 .1 .1 .2 .3 1 1 .2 1 .1 .1 .2 /")
    else:
        pass
    assert case.add_auxiliary(parse_dyr(source, version=33))
    return case


@pytest.mark.parametrize('first,second,remote', ((3, 1, 0), (1, 3, 0), (1, 1, 999)))
def test_unreviewed_stbsvc_selectors_reject_the_whole_assembly(first: int, second: int, remote: int) -> None:
    """Unwired first signals and remote/current second signals never activate a partial SVC.

    :param first: First selector.
    :param second: Second selector.
    :param remote: Selected second-signal bus.
    :return: None.
    """
    case: PsseCircuit = make_case(first, second, remote)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert sum(entry.status is PsseConversionStatus.UNRESOLVED for entry in case.conversion_report.entries) == 2


def test_svc_infeasible_reactive_operating_point_is_rejected() -> None:
    """The converter must not start a regulator beyond its physical capability.

    :return: None.
    """
    case: PsseCircuit = make_case()
    case.generators[0].QG = 100.
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any('outside regulator or reactor limits' in entry.message for entry in case.conversion_report.entries)


@pytest.mark.parametrize('selector', (0, 2))
def test_stbsvc_other_local_input_modes_are_imported(selector: int) -> None:
    """The no-signal and local-reactive-power modes remain available.

    :param selector: Second-input source selector.
    :return: None.
    """
    case: PsseCircuit = make_case(second_selector=selector)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


@pytest.mark.parametrize('backend,duplicate,remote_bus,first', ((RmsProblemTypes.PowerBalance, False, 0, 1),
                                                (RmsProblemTypes.PowerBalance, False, 2, 1),
                                                (RmsProblemTypes.PowerBalanceVectorized, True, 2, 1),
                                                (RmsProblemTypes.PowerBalance, False, 2, 2),
                                                (RmsProblemTypes.PowerBalanceVectorized, False, 2, 2)))
def test_stbsvc_import_runs_with_live_remote_acceleration(backend: RmsProblemTypes, duplicate: bool, remote_bus: int, first: int) -> None:
    """A loaded network step drives the imported remote accelerating-power signal.

    :param backend: RMS equation backend.
    :param duplicate: Exercise two SVCs observing the same remote machine.
    :return: None.
    """
    case: PsseCircuit = make_case(duplicate_svc=duplicate, remote_bus=remote_bus, first_selector=first)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group = gce.RmsEventsGroup(name='load rejection')
    grid.add_rms_events_group(group)
    load_power: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                           for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.03, value=0., group=group,
                                    force_step_alignment=True))
    power_flow = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.1, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=backend, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    if first == 1:
        signal: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                           for variable in block.algebraic_vars if variable.name.startswith('STBSVCSignal1_'))
    else:
        signal = grid.lines[0].rms_model.external_mapping[VarPowerFlowReferenceType.Pf]
    values: np.ndarray = driver.results.get_vars_data([signal])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(np.abs(values - values[0])) > 1e-6
    machine = grid.generators[1].rms_model.children[0]
    torque = machine.in_vars[2]
    electrical_torque = machine.out_vars[4]
    speed = machine.out_vars[2]
    selected_bus = grid.buses[0] if remote_bus == 0 else grid.buses[1]
    remote_voltage: Var = selected_bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    second_signal: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                              for variable in block.algebraic_vars if variable.name.startswith('STBSVCSignal2_'))
    remote_values: np.ndarray = driver.results.get_vars_data([remote_voltage, second_signal])
    np.testing.assert_allclose(remote_values[:, 0], remote_values[:, 1], atol=1e-7, rtol=1e-6)
    assert np.max(np.abs(remote_values[:, 0] - remote_values[0, 0])) > 1e-6
    physical: np.ndarray = driver.results.get_vars_data([torque, electrical_torque, speed])
    if first == 1:
        np.testing.assert_allclose(values, (physical[:, 0] - physical[:, 1]) * physical[:, 2],
                                   atol=1e-7, rtol=1e-6)
    else:
        marker = next(block for block in grid.generators[0].rms_model.get_all_blocks()
                      if block.name.startswith('STBSVC_BRANCH_'))
        assert marker.in_vars[0].uid == signal.uid
        controller = next(block for block in grid.generators[0].rms_model.get_all_blocks()
                          if block.name.endswith('_STBSVC'))
        assert controller.in_vars[0].uid == signal.uid
    if duplicate:
        other_signal: Var = next(variable for block in grid.generators[2].rms_model.get_all_blocks()
                                 for variable in block.algebraic_vars if variable.name.startswith('STBSVCSignal1_'))
        np.testing.assert_allclose(driver.results.get_vars_data([other_signal])[:, 0], values, atol=1e-7, rtol=1e-6)
        problem = driver.problem
        initial: np.ndarray = problem.get_x0()
        derivatives: np.ndarray = problem.get_dx0()
        problem.update_input_matrices_by_model(initial, derivatives)
        row: int = next(index for index, equation in enumerate(problem._algebraic_eqs)
                        if isinstance(equation, BinOp) and isinstance(equation.left, Var)
                        and equation.left.uid == signal.uid)
        jacobian = problem.get_j22_vec(initial, derivatives, .005)
        state_count: int = problem.get_states_number()
        speed_value: float = initial[problem.get_var_idx(speed)]
        assert jacobian[row, problem.get_var_idx(torque) - state_count] == pytest.approx(-speed_value)
        assert jacobian[row, problem.get_var_idx(electrical_torque) - state_count] == pytest.approx(speed_value)
    else:
        pass


def test_deferred_branch_signal_requires_model_and_rebinds_replacement() -> None:
    """The saved source identity is resolved only after a branch model exists.

    :return: None.
    """
    case: PsseCircuit = make_case(first_selector=2)
    grid = psse_to_veragrid(case, logger=Logger())
    marker = next(block for block in grid.generators[0].rms_model.get_all_blocks()
                  if block.name.startswith('STBSVC_BRANCH_'))
    with pytest.raises(ValueError, match='requires its source branch RMS model'):
        resolve_deferred_branch_signals(grid)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    resolve_deferred_branch_signals(grid)
    first_power: Var = grid.lines[0].rms_model.external_mapping[VarPowerFlowReferenceType.Pf]
    assert marker.in_vars[0].uid == first_power.uid
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    resolve_deferred_branch_signals(grid)
    replacement_power: Var = grid.lines[0].rms_model.external_mapping[VarPowerFlowReferenceType.Pf]
    assert replacement_power.uid != first_power.uid
    assert marker.in_vars[0].uid == replacement_power.uid


def test_deferred_branch_signal_respects_reverse_terminal() -> None:
    """Reversed source endpoints select the opposite physical terminal flow.

    :return: None.
    """
    case: PsseCircuit = make_case(first_selector=2)
    record = next(record for record in case.dyr_files[0].records if record.model == 'STBSVC')
    record.icons = (2, 1, 2, 1, 'A', 0)
    grid = psse_to_veragrid(case, logger=Logger())
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    resolve_deferred_branch_signals(grid)
    marker = next(block for block in grid.generators[0].rms_model.get_all_blocks()
                  if block.name.startswith('STBSVC_BRANCH_'))
    power: Var = grid.lines[0].rms_model.external_mapping[VarPowerFlowReferenceType.Pt]
    assert marker.in_vars[0].uid == power.uid


@pytest.mark.parametrize('backend', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized))
def test_standalone_csvgn1_runs_with_zero_supplement(backend: RmsProblemTypes) -> None:
    """An SVC without STBSVC remains connected and regulates a loaded network.

    :param backend: RMS power-balance evaluator.
    :return: None.
    """
    case: PsseCircuit = make_case()
    document = case.dyr_files[0]
    document.records = tuple(record for record in document.records if record.model != 'STBSVC')
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group = gce.RmsEventsGroup(name='load rejection')
    grid.add_rms_events_group(group)
    load_power: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                           for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.03, value=0., group=group,
                                    force_step_alignment=True))
    power_flow = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.1, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=backend, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    blocks = grid.generators[0].rms_model.get_all_blocks()
    supplement: Var = next(variable for block in blocks for variable in block.algebraic_vars
                           if variable.name.startswith('SupplementarySignal_'))
    reactive: Var = grid.generators[0].rms_model.external_mapping[VarPowerFlowReferenceType.Q]
    values: np.ndarray = driver.results.get_vars_data([supplement, reactive])
    np.testing.assert_allclose(values[:, 0], 0., atol=1e-10)
    assert np.max(np.abs(values[:, 1] - values[0, 1])) > 1e-6
