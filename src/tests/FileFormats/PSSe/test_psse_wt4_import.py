# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Import and connected simulation of the WT4 wind-model assembly."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source, VoltageSourceBuild
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


def wt4_records(remote: int = 0, pf: int = 0, var: int = 1, priority: int = 0,
                kf: float = 0., tf: float = .08) -> str:
    """Return a complete WT4 assignment with adjustable source selectors.

    :param remote: Voltage-regulation bus selector.
    :param pf: Power-factor control selector.
    :param var: WindVar selector.
    :param priority: Current-priority selector.
    :param kf: Rate-feedback gain.
    :param tf: Rate-feedback time constant.
    :return: Complete two-record DYR text.
    """
    return (
        "1 'WT4G1' '01' .02 .03 .4 .9 1.11 1.2 2 10 .04 /\n"
        f"1 'WT4E1' '01' {remote} {pf} {var} {priority} .15 18 5 .05 .1 {kf} {tf} .47 -.47 1.1 "
        "0 .5 -.5 .05 .1 .9 1.1 120 .05 .05 1.7 1.11 1.11 /\n"
    )


@pytest.mark.parametrize('pf,var,priority', ((0, 0, 0), (1, 0, 1), (0, 1, 0), (1, 1, 1)))
def test_wt4_import_maps_flags_and_source_parameters(pf: int, var: int, priority: int) -> None:
    """Install the WT4 assembly and retain the actual converter settings.

    :param pf: Power-factor flag.
    :param var: WindVar flag.
    :param priority: Current-priority flag.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = case.SBASE
    assert case.add_auxiliary(parse_dyr(wt4_records(pf=pf, var=var, priority=priority), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    template = grid.generators[0].rms_template
    assert template is not None
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    parameters: dict[str, float] = dict()
    variable: Var
    expression: Expr
    for variable, expression in template.block.event_dict.items():
        if isinstance(expression, Const) and expression.value is not None:
            parameters[variable.name] = float(expression.value)
        else:
            pass
    assert parameters['T_IQCmd_WT4_1_01'] == pytest.approx(.02)
    assert parameters['T_IPCmd_WT4_1_01'] == pytest.approx(.03)
    assert parameters['T_LVPL_WT4_1_01'] == pytest.approx(.04)
    assert parameters['Kpv_WT4_1_01_control'] == pytest.approx(18.)
    assert parameters['KVI_WT4_1_01_control'] == pytest.approx(120.)
    q_order: Var = next(variable for variable in template.block.algebraic_vars
                        if variable.name == 'Qord_WT4_1_01_control')
    q_equation: Expr = template.block.algebraic_eqs[template.block.algebraic_vars.index(q_order)]
    q_inputs: set[str] = set(variable.name for variable in q_equation.get_vars())
    if var:
        assert 'Q_ord_WindVar_WT4_1_01_control' in q_inputs
    elif pf:
        assert 'Q_REF_PF_WT4_1_01_control' in q_inputs
    else:
        assert 'q0_WT4_1_01_control' in q_inputs
    reactive_cap: Var = next(variable for variable in template.block.algebraic_vars
                             if variable.name == 'IQmax_WT4_1_01_control_CCL')
    cap_equation: Expr = template.block.algebraic_eqs[template.block.algebraic_vars.index(reactive_cap)]
    cap_inputs: set[str] = set(variable.name for variable in cap_equation.get_vars())
    assert ('WIPCMD_WT4_1_01_control' in cap_inputs) == bool(priority)


@pytest.mark.parametrize('source', (
    wt4_records(remote=999), wt4_records(pf=2), wt4_records(kf=.1, tf=0.),
    "1 'WT4G1' '01' .02 .03 .4 .9 1.11 1.2 2 10 .04 /\n",
))
def test_wt4_rejects_unconnected_or_invalid_combinations(source: str) -> None:
    """Reject the whole assignment when any WT4 input cannot be represented.

    :param source: Unsupported or incomplete WT4 assignment.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = case.SBASE
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert all(entry.status is not PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


@pytest.mark.parametrize('machine_base', (50., 100.))
@pytest.mark.parametrize('controlled', (False, True))
def test_imported_wt4_runs_on_solved_network(machine_base: float, controlled: bool) -> None:
    """Run the imported converter and control on an actual solved network.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = machine_base
    case.buses[0].IDE = 2
    case.buses[1].IDE = 3
    assert case.add_auxiliary(parse_dyr(wt4_records(), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    grid.generators[0].is_controlled = controlled
    grid.add_load(grid.buses[0], gce.Load(name='load', P=10., Q=2.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[1], reference)
    bus: gce.Bus
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, VoltageSourceBuild(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='load step')
    grid.add_rms_events_group(group)
    load_power: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                           for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.005, value=-.12,
                                    group=group, force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(
        grid, gce.RmsOptions(time_step=.001, simulation_time=.01,
                             initialization_method=RmsInitializationMethod.Explicit,
                             problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0),
        pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    assert np.isfinite(driver.results.values).all()
    model = grid.generators[0].rms_model
    signals: np.ndarray = driver.results.get_vars_data([model.out_vars[0], model.out_vars[1],
                                                        model.out_vars[2], model.out_vars[3],
                                                        model.out_vars[4], model.out_vars[5], model.out_vars[6]])
    ratio: float = machine_base / grid.Sbase
    np.testing.assert_allclose(signals[:, 0], ratio * signals[:, 2], atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(signals[:, 1], ratio * signals[:, 3], atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(signals[:, 2], signals[:, 4] * signals[:, 5], atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(signals[:, 3], signals[:, 4] * signals[:, 6], atol=1e-7, rtol=1e-6)
    assert signals[0, 0] == pytest.approx(power_flow.gen_p[0] / grid.Sbase, abs=1e-5)
    assert signals[0, 1] == pytest.approx(power_flow.gen_q[0] / grid.Sbase, abs=1e-5)
    if controlled:
        assert abs(power_flow.gen_q[0] - case.generators[0].QG) > .1
    else:
        assert power_flow.gen_q[0] == pytest.approx(case.generators[0].QG, abs=1e-5)
    assert np.max(np.abs(signals[:, 4] - signals[0, 4])) > 1e-6


@pytest.mark.parametrize('backend', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized))
def test_wt4_remote_voltage_uses_remote_regulation_and_local_terminal(backend: RmsProblemTypes) -> None:
    """The remote regulator and terminal-current paths use different live buses.

    :param backend: RMS power-balance evaluator.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = case.SBASE
    assert case.add_auxiliary(parse_dyr(wt4_records(remote=2), version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=5.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='reactive load rejection')
    grid.add_rms_events_group(group)
    load_q: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                       for variable in block.event_dict if variable.name == 'Ql0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_q, time=.03, value=0., group=group,
                                    force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(
        grid, gce.RmsOptions(time_step=.005, simulation_time=.1,
                             initialization_method=RmsInitializationMethod.Explicit,
                             problem_type=backend, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    block = grid.generators[0].rms_model
    local: Var = grid.buses[0].rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    remote: Var = grid.buses[1].rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    regulator: Var = next(var for var in block.algebraic_vars if var.name == 'K8_extra_WT4_1_01_control')
    voltage_error: Var = next(var for var in block.algebraic_vars if var.name == 'Vcl_WT4_1_01_control')
    k6: Var = next(var for var in block.state_vars if var.name == 'K6_WT4_1_01_control')
    values: np.ndarray = driver.results.get_vars_data([local, remote, regulator, voltage_error, k6])
    assert abs(values[0, 0] - values[0, 1]) > 1e-4
    assert np.max(np.abs(values[:, 1] - values[0, 1])) > 1e-5
    np.testing.assert_allclose(values[:, 2], values[:, 1], atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(values[:, 3], values[:, 4] - values[:, 0], atol=1e-7, rtol=1e-6)
    reference_parameter: Var = next(var for var in block.event_dict if var.name == 'vref0_WT4_1_01_control')
    parameter_index: int = driver.problem.uid2idx_event_params[reference_parameter.uid]
    assert driver.problem._variable_parameters_values[parameter_index] == pytest.approx(abs(power_flow.voltage[1]), abs=1e-6)
