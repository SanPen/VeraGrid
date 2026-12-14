# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Loaded-network checks for imported hydro and steam governor records."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import PsseDynamicBinding, build_controller, dynamic_binding
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import DynamicIntegrationMethod, RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


@pytest.mark.parametrize('governor', (
    "1 'WPIDHY' '01' 1 -.05 2 .5 0 .025 .1 .1 -.132 1 0 2.3 1 0 2 .08 .3 .25 .75 .75 1 /",
    "1 'WSIEG1' '01' 30.32 .5 0 .1 .4 -.4 1.5 0 .25 .3 0 10 .3 0 .588 .2 0 "
    ".1 .2 0 .0006 0 0 0 0 .25 .25 .5 .5 .75 .75 2 2 0 /",
))
def test_imported_governor_runs_on_loaded_network(governor: str) -> None:
    """Use actual DYR parameters and power-flow initialization in compiled RMS.

    :param governor: Complete source governor record.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    source: str = "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n" + governor
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    assert grid.generators[0].rms_template is not None
    grid.add_rms_events_group(gce.RmsEventsGroup(name='baseline'))
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=2.))
    bus: gce.Bus
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.001, simulation_time=.03, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    values: np.ndarray = driver.results.values
    assert np.isfinite(values).all()


def test_wsieg1_cross_compound_output_is_not_silently_discarded() -> None:
    """An independently weighted second shaft cannot attach to one machine.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    source: str = (
        "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
        "1 'WSIEG1' '01' 30.32 .5 0 .1 .4 -.4 1.5 0 .25 .3 .1 10 .3 0 .588 .2 0 "
        ".1 .2 0 .0006 0 .001 0 0 .25 .25 .5 .5 .75 .75 2 2 0 /"
    )
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status is PsseConversionStatus.UNSUPPORTED for entry in case.conversion_report.entries)


@pytest.mark.parametrize('integration_method', (DynamicIntegrationMethod.DaeBackEuler,
                                               DynamicIntegrationMethod.DaeAdaptiveBdf12,
                                               DynamicIntegrationMethod.DaeAdaptiveBdf15))
def test_imported_wsieg1_backlash_responds_to_load_rejection(integration_method: DynamicIntegrationMethod) -> None:
    """The imported valve backlash participates in a connected RMS disturbance.

    :param integration_method: Implicit integration method under test.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    source: str = (
        "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
        "1 'WSIEG1' '01' 30.32 .5 0 .1 .4 -.4 1.5 0 .25 .3 0 10 .3 0 .588 .2 0 "
        ".1 .2 0 .0006 0 .001 0 0 .25 .25 .5 .5 .75 .75 2 2 0 /"
    )
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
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
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.25, value=.2, group=group,
                                    force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=2., integration_method=integration_method,
        initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    assert driver.problem is not None
    compiled_limits: list[Var] = [state for block in driver.problem.sys_block.get_all_blocks()
                                  for state in block.state_limits]
    assert any(state.name.startswith('ValvePosition_') for state in compiled_limits)
    backlash: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                         for variable in block.algebraic_vars if variable.name.startswith('ValveBacklash_'))
    values: np.ndarray = driver.results.get_vars_data([backlash])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(np.abs(values - values[0])) > 1e-5
    gate: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                     for variable in block.state_vars if variable.name.startswith('ValvePosition_'))
    gate_values: np.ndarray = driver.results.get_vars_data([gate])[:, 0]
    assert np.min(gate_values) >= -1e-7
    assert np.min(np.abs(gate_values)) < 1e-7
    assert gate_values[-1] > 1e-3


@pytest.mark.parametrize('model,source,expected', (
    ('WPIDHY', "1 'WPIDHY' '01' 1 -.05 2 .5 0 .025 .1 .1 -.132 1 0 2.3 1 0 2 .08 .3 .25 .75 .75 1 /",
     (('K_P', 2.), ('T_B', .1), ('T_W', 2.3), ('VELMN', -.132))),
    ('WSIEG1', "1 'WSIEG1' '01' 30.32 .5 0 .1 .4 -.4 1.5 0 .25 .3 0 10 .3 0 .588 .2 0 "
     ".1 .2 0 .0006 0 0 0 0 .25 .25 .5 .5 .75 .75 2 2 0 /",
     (('K', 30.32), ('T_1', .5), ('T_6', .588), ('K_5', .2))),
))
def test_source_constants_reach_governor_parameters(
        model: str, source: str, expected: tuple[tuple[str, float], ...],
) -> None:
    """Distinct source fields populate the corresponding native parameters.

    :param model: Source governor identifier.
    :param source: Complete source record.
    :param expected: Native parameter names and expected values.
    :return: None.
    """
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    binding: PsseDynamicBinding | None = dynamic_binding(model)
    assert binding is not None
    template: RmsModelTemplate = build_controller(record, binding, VarFactory(), 'mapping', .5)
    parameters: dict[str, float] = dict((variable.name, expression.value)
                                        for variable, expression in template.block.event_dict.items()
                                        if isinstance(expression, Const))
    for parameter, value in expected:
        assert parameters[parameter + '_mapping'] == pytest.approx(value)
