# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Import coverage for the reviewed WT3 operating-point subset."""
from pathlib import Path
import copy

import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.raw_parser_writer import read_raw
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source, VoltageSourceBuild
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from tests.RMS.test_native_turbine_governors import initialized_values


def wt3_records(vw: float = 1., turbines: int = 1, rated: float = 100., remote: int = 0,
                theta_min: float = 0., xc: float = 0., voltage_mode: int = 1) -> str:
    """Return a four-record Type-3 wind source assignment.

    :param vw: Initial wind speed in per unit.
    :param turbines: Number of aggregated turbines.
    :param rated: Individual rated power in MW.
    :param remote: Voltage measurement bus.
    :param theta_min: Minimum pitch angle.
    :param xc: Line drop compensation reactance.
    :param voltage_mode: Generator voltage-controller selector.
    :return: DYR text.
    """
    return (
        f"1 'WT3G1' '01' {turbines} .8 30 0 .1 {rated} /\n"
        f"1 'WT3E1' '01' {remote} 1 {voltage_mode} 0 0 0 .15 18 5 {xc} .05 3 .6 1.12 .04 .436 -.436 1.7 "
        ".02 .45 -.45 60 .1 .9 1.1 40 .5 1.45 .05 .05 1 .69 .78 .98 1.12 .74 1.2 /\n"
        f"1 'WT3T1' '01' {vw} 4.95 0 .007 21.98 0 1.8 2.3 /\n"
        f"1 'WT3P1' '01' .3 150 25 3 30 {theta_min} 27 10 1 /\n"
    )


def test_wt3_import_complete_rated_wind_assembly() -> None:
    """A complete local source assignment produces a connected RMS generator.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = case.SBASE
    assert case.add_auxiliary(parse_dyr(wt3_records(), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    events = grid.generators[0].rms_template.block.event_dict
    by_name = {variable.name: expression for variable, expression in events.items()}
    assert by_name['X_eq_WT3_1_01'].eval_uid({}) == pytest.approx(.8)
    assert by_name['Kpv_WT3_1_01_control'].eval_uid({}) == pytest.approx(18.)
    assert by_name['IntegralVoltageControl_WT3_1_01_control'].eval_uid({}) == pytest.approx(1.)
    assert by_name['PMN_WT3_1_01_control'].eval_uid({}) == pytest.approx(.04)
    assert by_name['PitchAtDoubleWindDeg_WT3_1_01_turbine'].eval_uid({}) == pytest.approx(21.98)
    assert by_name['ShaftDamping_WT3_1_01_turbine'].eval_uid({}) == pytest.approx(2.3)
    assert by_name['KIC_WT3_1_01_pitch'].eval_uid({}) == pytest.approx(30.)


def test_wt3_above_rated_wind_at_rated_output() -> None:
    """The verified rated-output branch initializes the wind-dependent pitch.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = case.SBASE
    case.generators[0].PG = case.SBASE
    assert case.add_auxiliary(parse_dyr(wt3_records(vw=1.25), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    events = grid.generators[0].rms_template.block.event_dict
    by_name = {variable.name: expression for variable, expression in events.items()}
    expected: float = 21.98 / .75 * (1. - 1. / 1.25 ** 2)
    assert by_name['InitialPitchDeg_WT3_1_01_turbine'].eval_uid({}) == pytest.approx(expected)
    assert by_name['InitialPitchDeg_WT3_1_01_pitch'].eval_uid({}) == pytest.approx(expected)
    standalone = copy.deepcopy(grid.generators[0].rms_template.block)
    standalone.init_eqs[standalone.external_mapping[VarPowerFlowReferenceType.Vm]] = Const(1.)
    standalone.init_eqs[standalone.external_mapping[VarPowerFlowReferenceType.Va]] = Const(0.)
    standalone.init_eqs[standalone.external_mapping[VarPowerFlowReferenceType.P]] = Const(1.)
    standalone.init_eqs[standalone.external_mapping[VarPowerFlowReferenceType.Q]] = Const(.05)
    values: dict[int, float] = initialized_values(standalone)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in standalone.state_eqs],
                               0., atol=1e-10)


@pytest.mark.parametrize(('vw', 'power', 'machine_base', 'turbines', 'rated', 'mode', 'reactive', 'theta_min'),
                         ((1., 20., 100., 1, 100., 1, 0., 0.), (1.25, 100., 100., 1, 100., 1, 0., 0.),
                          (1., 10., 50., 1, 50., 1, 0., 0.), (1., 10., 50., 2, 25., 1, 0., 0.),
                          (1.25, 10., 50., 2, 25., 1, 0., 0.), (1.25, 7.495, 9., 3, 2.75, 1, 0., 0.),
                          (1.25, 7.495, 9., 3, 2.75, 0, 1., 0.),
                          (1.25, 7.495, 9., 3, 2.75, 0, -1., 0.), (1., 20., 100., 1, 100., 1, 0., -1.),
                          (1.25, 7.495, 9., 3, 2.75, 0, 1., -4.)))
def test_imported_wt3_runs_on_solved_network(vw: float, power: float,
                                               machine_base: float, turbines: int, rated: float, mode: int, reactive: float, theta_min: float) -> None:
    """The converted four-record assignment initializes on a solved network.

    :param vw: Initial wind speed on rated-wind base.
    :param power: Generator active power in MW.
    :param machine_base: Machine rating in MVA.
    :param turbines: Number of turbines in the aggregate.
    :param rated: Individual turbine MW rating.
    :param mode: Voltage-controller selector.
    :param reactive: Initial reactive power in MVAr.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = machine_base
    case.generators[0].PG = power
    case.generators[0].QG = reactive
    case.generators[0].PT = 120.
    case.buses[0].IDE = 2
    case.buses[1].IDE = 3
    assert case.add_auxiliary(parse_dyr(wt3_records(vw=vw, turbines=turbines, rated=rated, voltage_mode=mode, theta_min=theta_min), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    if theta_min < 0. and vw == 1.:
        event_parameters = grid.generators[0].rms_template.block.event_dict
        reference = next(expression for variable, expression in event_parameters.items()
                         if variable.name == 'AerodynamicReferencePitchDeg_WT3_1_01_turbine')
        pitch_start = next(expression for variable, expression in event_parameters.items()
                           if variable.name == 'InitialPitchDeg_WT3_1_01_turbine')
        assert reference.eval_uid({}) == pytest.approx(theta_min)
        assert pitch_start.eval_uid({}) == pytest.approx(0.)
    else:
        pass
    if mode == 0:
        grid.generators[0].is_controlled = False
    else:
        pass
    if vw > 1.:
        event_parameters = grid.generators[0].rms_template.block.event_dict
        initial_pitch = next(expression for variable, expression in event_parameters.items()
                             if variable.name == 'InitialPitchDeg_WT3_1_01_turbine')
        assert initial_pitch.eval_uid({}) == pytest.approx(21.98 / .75 * (1. - 1. / vw ** 2))
    else:
        pass
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=2.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[1], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    event_group = gce.RmsEventsGroup(name='load step')
    grid.add_rms_events_group(event_group)
    active_power = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                        for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=active_power, time=.005,
                                    value=-.12, group=event_group, force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    if mode == 0:
        assert power_flow.Sbus[0].imag == pytest.approx(reactive, abs=1e-5)
    else:
        pass
    driver: RmsSimulationDriver = RmsSimulationDriver(
        grid, gce.RmsOptions(time_step=.001, simulation_time=.01,
                             initialization_method=RmsInitializationMethod.Explicit,
                             problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0),
        pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    assert np.isfinite(driver.results.values).all()
    voltage = grid.buses[1].rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    voltage_data = driver.results.get_vars_data([voltage], 0)[:, 0]
    assert np.max(np.abs(voltage_data[-4:] - voltage_data[0])) > 1e-5


@pytest.mark.parametrize('records,base', ((wt3_records(turbines=0), 100.),
                                          (wt3_records(rated=0.), 100.),
                                          (wt3_records(remote=999), 100.),
                                          (wt3_records(remote=2, xc=.1), 100.),
                                          (wt3_records(theta_min=1.), 100.),
                                          (wt3_records(rated=50., xc=.1), 50.)))
def test_wt3_rejects_unverified_configurations(records: str, base: float) -> None:
    """Unsupported source options reject the whole assembly without dropping data.

    :param records: Four source records.
    :param base: Machine base in MVA.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = base
    assert case.add_auxiliary(parse_dyr(records, version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert len(case.conversion_report.entries) == 4
    assert all(entry.status is PsseConversionStatus.UNRESOLVED for entry in case.conversion_report.entries)


def test_wt3_rejects_initial_power_above_pitch_setpoint() -> None:
    """The pitch compensation cannot initialize at zero with a positive power error.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = case.SBASE
    case.generators[0].PG = 101.
    assert case.add_auxiliary(parse_dyr(wt3_records(), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert all(entry.status is PsseConversionStatus.UNRESOLVED for entry in case.conversion_report.entries)
    assert all('setpoint' in entry.message for entry in case.conversion_report.entries)


def test_activsg25k_real_records_convert_to_two_wt3_assemblies() -> None:
    """Real source records keep both equipment IDs and attach all WT3 components."""
    fixture: Path = Path(__file__).resolve().parents[2] / 'data/grids/activsg25k_wt3_reduced'
    logger: Logger = Logger()
    case: PsseCircuit = read_raw(fixture / 'reduced.raw', logger=logger)
    case.read_auxiliary_file(fixture / 'reduced.dyr')
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=logger)
    assert logger.error_count() == 0
    assert len(case.branches) == 1
    assert {generator.code for generator in grid.generators} == {'14762_1', '14762_2'}
    assert all(generator.rms_template is not None for generator in grid.generators)
    assert len(case.conversion_report.entries) == 8
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


def test_activsg70k_real_bypass_records_convert() -> None:
    """The real 70k WT3 assignment selects the corrected bypass branch."""
    fixture: Path = Path(__file__).resolve().parents[2] / 'data/grids/activsg70k_wt3_reduced'
    logger: Logger = Logger()
    case: PsseCircuit = read_raw(fixture / 'reduced.raw', logger=logger)
    case.read_auxiliary_file(fixture / 'reduced.dyr')
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=logger)
    assert logger.error_count() == 0
    assert len(case.branches) == 1
    assert [generator.code for generator in grid.generators] == ['895_1']
    assert grid.generators[0].rms_template is not None
    assert len(case.conversion_report.entries) == 4
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


def test_activsg70k_negative_pitch_records_convert() -> None:
    """The original bus 891 source records retain a negative pitch limit."""
    fixture: Path = Path(__file__).resolve().parents[2] / 'data/grids/activsg70k_wt3_negative_pitch/records.dyr'
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.buses[0].I = 891
    case.generators[0].I = 891
    case.generators[0].ID = '1'
    case.generators[0].MBASE = 5.4
    case.generators[0].PG = 4.499
    case.generators[0].QG = -.648
    case.branches[0].I = 891
    case.read_auxiliary_file(fixture)
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert all(entry.status == PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


@pytest.mark.parametrize('backend', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized))
def test_wt3_remote_regulated_voltage_is_distinct_from_terminal(backend: RmsProblemTypes) -> None:
    """The imported WT3 voltage regulator measures the selected remote bus."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = 100.
    case.generators[0].PG = 20.
    case.generators[0].QG = 0.
    case.generators[0].VS = 1.01
    case.buses[0].IDE = 2
    case.buses[1].IDE = 3
    assert case.add_auxiliary(parse_dyr(wt3_records(remote=2), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=2.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[1], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='load step')
    grid.add_rms_events_group(group)
    active: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                       for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=active, time=.005, value=-.12, group=group,
                                    force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.001, simulation_time=.01, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=backend, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    block = grid.generators[0].rms_model
    local: Var = grid.buses[0].rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    remote: Var = grid.buses[1].rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    signal: Var = next(var for var in block.state_vars if var.name == 'K4_WT3_1_01_control')
    error: Var = next(var for var in block.algebraic_vars if var.name == 'Vcl_WT3_1_01_control')
    k6: Var = next(var for var in block.state_vars if var.name == 'K6_WT3_1_01_control')
    values: np.ndarray = driver.results.get_vars_data([local, remote, signal, error, k6])
    assert abs(values[0, 0] - values[0, 1]) > 1e-4
    assert np.max(np.abs(values[:, 1] - values[0, 1])) > 1e-5
    assert values[0, 2] == pytest.approx(abs(power_flow.voltage[1]), abs=1e-5)
    assert np.max(np.abs(values[:, 2] - values[0, 2])) > 1e-6
    np.testing.assert_allclose(values[:, 3], values[:, 4] - values[:, 0], atol=1e-7, rtol=1e-6)
    vref: Var = next(var for var in block.event_dict if var.name == 'Vref_WT3_1_01_control')
    idx: int = driver.problem.uid2idx_event_params[vref.uid]
    assert driver.problem._variable_parameters_values[idx] == pytest.approx(abs(power_flow.voltage[1]), abs=1e-6)


@pytest.mark.parametrize('backend', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized))
@pytest.mark.parametrize('machine_base', (50., 100.))
@pytest.mark.parametrize('controlled', (False, True))
def test_wt3_initializes_from_individual_solved_power(machine_base: float, controlled: bool, backend: RmsProblemTypes) -> None:
    """The WT3 source uses solved per-generator P/Q for PQ and PV buses.

    :param machine_base: Machine MVA rating on a 100 MVA system.
    :param controlled: Whether power flow controls generator voltage.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = machine_base
    case.generators[0].PG = 20.
    case.generators[0].QG = 5.
    case.buses[0].IDE = 2
    case.buses[1].IDE = 3
    assert case.add_auxiliary(parse_dyr(wt3_records(rated=machine_base), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    grid.generators[0].is_controlled = controlled
    grid.add_load(grid.buses[0], gce.Load(name='load', P=10., Q=2.))
    reference: gce.Generator = gce.Generator(name='reference', P=0.)
    grid.add_generator(grid.buses[1], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(reference, VoltageSourceBuild(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='load step')
    grid.add_rms_events_group(group)
    load_power = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                      for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.005, value=-.12,
                                    group=group, force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.001, simulation_time=.01, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=backend, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    model = grid.generators[0].rms_model
    values: np.ndarray = driver.results.get_vars_data([model.out_vars[0], model.out_vars[1],
                                                       model.out_vars[2], model.out_vars[3], model.out_vars[4]])
    assert values[0, 0] == pytest.approx(power_flow.gen_p[0] / grid.Sbase, abs=1e-5)
    assert values[0, 1] == pytest.approx(power_flow.gen_q[0] / grid.Sbase, abs=1e-5)
    np.testing.assert_allclose(values[:, 0], machine_base / grid.Sbase * values[:, 2], atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(values[:, 1], machine_base / grid.Sbase * values[:, 3], atol=1e-7, rtol=1e-6)
    if controlled:
        assert abs(power_flow.gen_q[0] - case.generators[0].QG) > .1
    else:
        assert power_flow.gen_q[0] == pytest.approx(case.generators[0].QG, abs=1e-5)
    assert np.max(np.abs(values[:, 4] - values[0, 4])) > 1e-6
