# SPDX-License-Identifier: MPL-2.0
"""GAST2A source conversion and connected equilibrium checks."""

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
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import (
    make_raw_case, test_adapter_initializes_at_a_real_power_flow_equilibrium as verify_equilibrium,
)


def gast2a_record(delay: float = 0.) -> str:
    """Return a source record with a temperature-independent equilibrium.

    :param delay: Fuel, combustor and exhaust transport delays in seconds.
    :return: Complete DYR record.
    """
    return (f"1 'GAST2A' '01' 20 .1 .2 1 {delay} .1 50 {delay} 1 0 {delay} "
            "1 1 .1 1 .3 0 .5 .5 .5 .1 .2 .1 0 .2 1.2 1 0 1 0 1 /")


@pytest.mark.parametrize('revision', (33, 35))
def test_gast2a_dyr_import(revision: int) -> None:
    """The delay-free governor and machine convert in each supported revision."""
    case: PsseCircuit = make_raw_case()
    case.REV = revision
    data: str = "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n" + gast2a_record()
    assert case.add_auxiliary(parse_dyr(data, version=revision))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    assert grid.generators[0].rms_template is not None


def test_gast2a_transport_delay_imports_as_history() -> None:
    """The three source delays use transport history instead of lag states."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    data: str = "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n" + gast2a_record(.04)
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    blocks = grid.generators[0].rms_template.block.get_all_blocks()
    names = {logic.name for block in blocks for logic in block.procedural_logic}
    assert {'FuelControlDelay', 'CombustorDelay', 'TurbineExhaustDelay'} <= names
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


@pytest.mark.parametrize('field_index', (7, 10, 13))
def test_gast2a_rejects_negative_transport_delay(field_index: int) -> None:
    """Reject negative exhaust, fuel or combustion delays in the source record.

    :param field_index: Token position of the delay to make invalid.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    tokens: list[str] = gast2a_record().split()
    tokens[field_index] = '-.04'
    data: str = "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n" + ' '.join(tokens)
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any('delay times must be nonnegative' in entry.message for entry in case.conversion_report.entries)


@pytest.mark.parametrize('runtime_copy', (False, True))
@pytest.mark.parametrize('delay', (0., .04))
def test_gast2a_connected_equilibrium(runtime_copy: bool, delay: float) -> None:
    """The imported controller initializes with the solved shaft power."""
    verify_equilibrium('GENROU', '8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0',
                       gast2a_record(delay), runtime_copy)


@pytest.mark.parametrize('delay', (0., .04))
def test_gast2a_responds_to_network_load_change(delay: float) -> None:
    """The imported governor responds to a load step on a solved network."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.add_auxiliary(parse_dyr("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                                 + gast2a_record(delay), version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    grid.generators[0].bus = grid.buses[1]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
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
        time_step=.005, simulation_time=.2, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    fuel: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                     for variable in block.state_vars if variable.name.startswith('FuelFlowPu_'))
    values: np.ndarray = driver.results.get_vars_data([fuel])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(np.abs(values - values[0])) > 1e-8
    if delay > 0.:
        delay_source: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                                 for variable in block.algebraic_vars
                                 if variable.name.startswith('FuelControlDelayInput_'))
        delayed_input: np.ndarray = driver.results.get_vars_data([delay_source])[:, 0]
        assert abs(delayed_input[1] - delayed_input[0]) > 1e-5
        assert np.max(np.abs(values[:9] - values[0])) < 1e-8
        assert np.max(np.abs(values[10:] - values[0])) > 1e-6
        turbine_fuel: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                                 for variable in block.state_vars
                                 if variable.name.startswith('TurbineDynamicsFuelPu_'))
        turbine_values: np.ndarray = driver.results.get_vars_data([turbine_fuel])[:, 0]
        assert np.max(np.abs(turbine_values[:18] - turbine_values[0])) < 1e-8
        assert np.max(np.abs(turbine_values[20:] - turbine_values[0])) > 1e-7
        temperature: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                                for variable in block.algebraic_vars
                                if variable.name.startswith('TurbineTemperature_'))
        temperatures: np.ndarray = driver.results.get_vars_data([temperature])[:, 0]
        assert np.max(np.abs(temperatures[:9] - temperatures[0])) < 1e-8
        assert np.max(np.abs(temperatures[10:] - temperatures[0])) > 1e-7
    else:
        pass
