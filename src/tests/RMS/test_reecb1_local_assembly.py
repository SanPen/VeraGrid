# SPDX-License-Identifier: MPL-2.0
"""Local REGCA1/REECB1 source assembly initialization."""

import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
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
from VeraGridEngine.Templates.Rms.renewable_controls.irradiance_to_power import build_irradiance_to_power_template
from VeraGridEngine.Templates.Rms.renewable_controls.reecb1_assembly import connect_reecb1_irradiance
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.Utils.Symbolic.block import flatten_block, Block
from VeraGridEngine.Utils.Symbolic.explicit_initialization_symbolic import collect_direct_algebraic_initializers
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


def build_imported_reecb1_grid(priority: int = 1, power_factor: int = 0,
                               filter_time: float = 0., injection_gain: float = 0.,
                               ramp_limit: float = 99., voltage_control: int = 0,
                               plant: bool = False, voltage_integral: float = 0.,
                               reactive_proportional: float = 0., reactive_integral: float = 0.,
                               reactive_limit: float = .4) -> MultiCircuit:
    """Import one reviewed local fixed-Q source assembly."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    source: str = ("1 'REGCA1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
                   f"1 'REECB1' '01' 0 {power_factor} {voltage_control} {voltage_control} {priority} .8 1.2 {filter_time} -.05 .05 {injection_gain} 1 -1 0 .05 "
                   f"{reactive_limit} {-reactive_limit} 1.1 .9 {reactive_proportional} {reactive_integral} {0.2 * voltage_control} "
                   f"{voltage_integral} .02 {ramp_limit} {-ramp_limit} 1 0 1.2 .02 /")
    if plant:
        source += ("\n1 'USRMDL' '01' 'REPCAU1' 107 0 7 27 7 9 0 0 0 '1' 0 0 0 "
                   ".02 .5 0 0 .1 .7 0 0 0 1 -1 -.01 .01 .5 -.5 0 0 .02 -.01 .01 1 -1 1 0 .02 0 0 /")
    else:
        pass
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    return grid


def test_irradiance_profile_drives_imported_pv_network() -> None:
    """An embedded irradiance step changes the imported PV power order in a solved network."""
    grid: MultiCircuit = build_imported_reecb1_grid(ramp_limit=99.)
    generator: gce.Generator = grid.generators[0]
    generator.bus = grid.buses[1]
    template: RmsModelTemplate = generator.rms_template
    irradiance: RmsModelTemplate = build_irradiance_to_power_template(
        grid.var_factory, M_b=50e6, Ypv=50e6, fpv=1., ap=0.,
        solar_radiation_table=((0., 400.), (.03, 400.), (.03, 600.), (.1, 600.)),
        solar_temperature_table=((0., 25.),))
    connect_reecb1_irradiance(template, irradiance)
    generator.rms_template = template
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
    grid.add_rms_events_group(gce.RmsEventsGroup(name='irradiance'))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.1, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    p_order: Var = next(variable for block in generator.rms_model.get_all_blocks()
                        for variable in block.state_vars if variable.name.startswith('PordState_REECB1_'))
    orders: np.ndarray = driver.results.get_vars_data([p_order])[:, 0]
    assert orders[0] == pytest.approx(.4, abs=1e-6)
    assert orders[-1] > .55


def test_imported_voltage_integral_saturates_and_releases() -> None:
    """The imported Q-priority PI hits its current bound and releases after voltage recovery.

    :return: None.
    """
    grid: MultiCircuit = build_imported_reecb1_grid(priority=0, voltage_control=1, voltage_integral=250.)
    generator: gce.Generator = grid.generators[0]
    generator.bus = grid.buses[1]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference: gce.Generator = grid.add_generator(grid.buses[0], gce.Generator(name='reference', P=0., r1=.01, x1=.1))
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='voltage excursion')
    grid.add_rms_events_group(group)
    source_voltage: Var = next(variable for block in reference.rms_model.get_all_blocks()
                               for variable in block.event_dict if variable.name == 'E_internal')
    grid.add_rms_event(gce.RmsEvent(device=reference, parameter=source_voltage, time=.03, value=.85,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=reference, parameter=source_voltage, time=.4, value=1.1,
                                    group=group, force_step_alignment=True))
    pf: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert pf.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.8, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=pf)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    state: Var = next(variable for block in generator.rms_model.get_all_blocks()
                      for variable in block.state_vars if variable.name.startswith('Xv_REECB1_'))
    values: np.ndarray = driver.results.get_vars_data([state])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(values) == pytest.approx(1.2, abs=1e-6)
    assert values[-1] < np.max(values) - .1


def test_imported_reactive_integral_saturates_and_releases() -> None:
    """The outer Q PI reaches its voltage bound and recovers when its reference reverses.

    :return: None.
    """
    grid: MultiCircuit = build_imported_reecb1_grid(
        priority=0, voltage_control=1, reactive_proportional=.2, reactive_integral=20.)
    generator: gce.Generator = grid.generators[0]
    generator.bus = grid.buses[1]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference: gce.Generator = grid.add_generator(grid.buses[0], gce.Generator(name='reference', P=0., r1=.01, x1=.1))
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='reactive reference')
    grid.add_rms_events_group(group)
    q_reference: Var = next(variable for variable in generator.rms_model.event_dict
                            if variable.name.startswith('InitialQ_'))
    grid.add_rms_event(gce.RmsEvent(device=generator, parameter=q_reference, time=.03, value=.4,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=generator, parameter=q_reference, time=.3, value=-.4,
                                    group=group, force_step_alignment=True))
    pf: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert pf.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.6, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=pf)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    state: Var = next(variable for block in generator.rms_model.get_all_blocks()
                      for variable in block.state_vars if variable.name.startswith('Xq_REECB1_'))
    values: np.ndarray = driver.results.get_vars_data([state])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(values) == pytest.approx(1.1, abs=1e-6)
    assert values[-1] < np.max(values) - .1


def test_imported_linked_integrals_hold_and_release() -> None:
    """The inner current stop holds the outer integral until its error reverses.

    :return: None.
    """
    grid: MultiCircuit = build_imported_reecb1_grid(
        priority=0, voltage_control=1, voltage_integral=250., reactive_integral=.2, reactive_limit=2.)
    generator: gce.Generator = grid.generators[0]
    generator.bus = grid.buses[1]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference: gce.Generator = grid.add_generator(grid.buses[0], gce.Generator(name='reference', P=0., r1=.01, x1=.1))
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='linked integral recovery')
    grid.add_rms_events_group(group)
    source_voltage: Var = next(variable for block in reference.rms_model.get_all_blocks()
                               for variable in block.event_dict if variable.name == 'E_internal')
    q_reference: Var = next(variable for variable in generator.rms_model.event_dict
                            if variable.name.startswith('InitialQ_'))
    grid.add_rms_event(gce.RmsEvent(device=reference, parameter=source_voltage, time=.03, value=.85,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=generator, parameter=q_reference, time=.03, value=1.5,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=generator, parameter=q_reference, time=.25, value=-1.5,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=reference, parameter=source_voltage, time=.4, value=1.1,
                                    group=group, force_step_alignment=True))
    pf: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert pf.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.6, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=pf)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    outer: Var = next(variable for block in generator.rms_model.get_all_blocks()
                      for variable in block.state_vars if variable.name.startswith('Xq_REECB1_'))
    inner: Var = next(variable for block in generator.rms_model.get_all_blocks()
                      for variable in block.state_vars if variable.name.startswith('Xv_REECB1_'))
    outer_values: np.ndarray = driver.results.get_vars_data([outer])[:, 0]
    inner_values: np.ndarray = driver.results.get_vars_data([inner])[:, 0]
    assert np.isfinite(outer_values).all() and np.isfinite(inner_values).all()
    assert np.max(inner_values) == pytest.approx(1.2, abs=1e-6)
    plateau: np.ndarray = np.flatnonzero(inner_values[:50] >= 1.2 - 1e-6)
    assert plateau.size >= 3
    assert np.ptp(outer_values[plateau]) < 1e-6
    assert inner_values[-1] < 1.1
    assert outer_values[-1] < np.max(outer_values) - .01


@pytest.mark.parametrize('reactive_integral', (0., .2))
def test_imported_active_priority_integral_tracks_moving_current_limit(reactive_integral: float) -> None:
    """The voltage PI follows a shrinking and expanding reactive-current circle.

    :param reactive_integral: Optional active outer reactive-power integral gain.
    :return: None.
    """
    grid: MultiCircuit = build_imported_reecb1_grid(
        priority=1, voltage_control=1, voltage_integral=250., reactive_integral=reactive_integral)
    generator: gce.Generator = grid.generators[0]
    generator.bus = grid.buses[1]
    grid.add_load(grid.buses[1], gce.Load(name='load', P=20., Q=5.))
    reference: gce.Generator = grid.add_generator(grid.buses[0], gce.Generator(name='reference', P=0., r1=.01, x1=.1))
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='moving current limit')
    grid.add_rms_events_group(group)
    source_voltage: Var = next(variable for block in reference.rms_model.get_all_blocks()
                               for variable in block.event_dict if variable.name == 'E_internal')
    power_reference: Var = next(variable for variable in generator.rms_model.event_dict
                                if variable.name.startswith('PowerReference_'))
    grid.add_rms_event(gce.RmsEvent(device=reference, parameter=source_voltage, time=.03, value=.85,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=generator, parameter=power_reference, time=.2, value=.9,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=generator, parameter=power_reference, time=.4, value=.4,
                                    group=group, force_step_alignment=True))
    grid.add_rms_event(gce.RmsEvent(device=reference, parameter=source_voltage, time=.6, value=1.1,
                                    group=group, force_step_alignment=True))
    pf: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert pf.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.8, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=pf)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    state: Var = next(variable for block in generator.rms_model.get_all_blocks()
                      for variable in block.state_vars if variable.name.startswith('Xv_REECB1_'))
    ip_command: Var = next(variable for block in generator.rms_model.get_all_blocks()
                           for variable in block.algebraic_vars if variable.name.startswith('Ipcmd_REECB1_'))
    values: np.ndarray = driver.results.get_vars_data([state])[:, 0]
    ip_values: np.ndarray = driver.results.get_vars_data([ip_command])[:, 0]
    upper: np.ndarray = np.sqrt(np.maximum(1.2 ** 2 - ip_values ** 2, 0.))
    assert np.isfinite(values).all() and np.isfinite(ip_values).all()
    assert np.max(values - upper) < 1e-6
    assert values[70] < values[35] - .1
    assert values[110] > values[70] + .1
    assert values[-1] < values[110] - .1


def test_irradiance_connection_rejects_open_profiles() -> None:
    """An incomplete profile cannot partially replace the plant reference."""
    grid: MultiCircuit = build_imported_reecb1_grid()
    template: RmsModelTemplate = grid.generators[0].rms_template
    open_profile: RmsModelTemplate = build_irradiance_to_power_template(grid.var_factory)
    with pytest.raises(ValueError, match='embedded profiles'):
        connect_reecb1_irradiance(template, open_profile)
    assert any(variable.name.startswith('PowerReference_') for variable in template.block.event_dict)


@pytest.mark.parametrize('reactive_power', (.05, -.05))
@pytest.mark.parametrize('priority', (0, 1))
@pytest.mark.parametrize('power_factor,filter_time,injection_gain,voltage_control,plant',
                         ((0, 0., 0., 0, False), (1, .05, 2., 0, False),
                          (0, .05, 2., 1, False), (0, 0., 0., 0, True)))
def test_reecb1_local_assembly_initializes_at_nonunit_voltage(reactive_power: float, priority: int,
                                                              power_factor: int, filter_time: float,
                                                              injection_gain: float, voltage_control: int,
                                                              plant: bool) -> None:
    """The complete physical model has zero residual and drift at a supplied operating point."""
    grid: MultiCircuit = build_imported_reecb1_grid(priority, power_factor, filter_time, injection_gain,
                                                    voltage_control=voltage_control, plant=plant)
    template: RmsModelTemplate = grid.generators[0].rms_template
    root: Block = template.block
    flat: Block = flatten_block(root)
    bindings: dict[int, float] = {
        root.external_mapping[VarPowerFlowReferenceType.Vm].uid: 1.15 if voltage_control else 1.03,
        root.external_mapping[VarPowerFlowReferenceType.P].uid: .2,
        root.external_mapping[VarPowerFlowReferenceType.Q].uid: reactive_power,
        root.api_obj_mapping[ParamPowerFlowReferenceType.Sbase].uid: 100.,
        root.api_obj_mapping[ParamPowerFlowReferenceType.generator_snom_mva].uid: 50.,
    }
    expressions: dict[Var, Expr] = {}
    collect_direct_algebraic_initializers(flat, expressions)
    expressions.update(flat.parameters)
    expressions.update(flat.event_dict)
    expressions.update(flat.init_eqs)
    for _ in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in bindings:
                try:
                    value: float | None = expression.eval_uid(bindings)
                except ValueError:
                    value = None
                if value is not None:
                    bindings[variable.uid] = value
                else:
                    pass
            else:
                pass
    missing: list[str] = [variable.name for variable in expressions if variable.uid not in bindings]
    assert not missing, missing
    residuals: np.ndarray = np.asarray([equation.eval_uid(bindings) for equation in flat.algebraic_eqs])
    derivatives: np.ndarray = np.asarray([equation.eval_uid(bindings) for equation in flat.state_eqs])
    np.testing.assert_allclose(residuals, 0., atol=1e-10)
    np.testing.assert_allclose(derivatives, 0., atol=1e-10)


@pytest.mark.parametrize('power_factor,filter_time,injection_gain,change_pref,voltage_control,plant',
                         ((0, 0., 0., False, 0, False), (1, .05, 2., False, 0, False),
                          (0, 0., 0., True, 0, False), (0, .05, 2., False, 1, False),
                          (0, 0., 0., False, 0, True)))
def test_reecb1_local_network_disturbance(power_factor: int, filter_time: float, injection_gain: float,
                                         change_pref: bool, voltage_control: int, plant: bool) -> None:
    """Initialize connected generator and exercise reactive-current response."""
    grid: MultiCircuit = build_imported_reecb1_grid(power_factor=power_factor, filter_time=filter_time,
                                                    injection_gain=injection_gain,
                                                    ramp_limit=.5 if change_pref else 99.,
                                                    voltage_control=voltage_control, plant=plant)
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
    if change_pref:
        power_reference: Var = next(variable for variable in grid.generators[0].rms_model.event_dict
                                    if variable.name.startswith('PowerReference_'))
        grid.add_rms_event(gce.RmsEvent(device=grid.generators[0], parameter=power_reference,
                                        time=.05, value=.9, group=group, force_step_alignment=True))
    else:
        pass
    if plant:
        plant_reference: Var = next(variable for variable in grid.generators[0].rms_model.event_dict
                                    if variable.name.startswith('PlantReactiveOrder_'))
        grid.add_rms_event(gce.RmsEvent(device=grid.generators[0], parameter=plant_reference,
                                        time=.05, value=.2, group=group, force_step_alignment=True))
    else:
        pass
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.1, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    current: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                        for variable in block.algebraic_vars if variable.name.startswith('Iqcmd_'))
    values: np.ndarray = driver.results.get_vars_data([current])[:, 0]
    assert np.isfinite(values).all()
    assert np.max(np.abs(values - values[0])) > 1e-8
    converter_iq: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                             for variable in block.algebraic_vars if variable.name.startswith('Iq_REGCA1_REECB1_'))
    actual_iq: np.ndarray = driver.results.get_vars_data([converter_iq])[:, 0]
    np.testing.assert_allclose(values[0], actual_iq[0], atol=1e-6)
    voltage: Var = grid.generators[0].rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    measured_voltage: np.ndarray = driver.results.get_vars_data([voltage])[:, 0]
    initial_q: Var = next(variable for variable in grid.generators[0].rms_model.event_dict
                          if variable.name.startswith('InitialQ_'))
    assert driver.problem is not None
    q_reference: float = float(driver.problem.variable_parameters_values[driver.problem._uid2idx_event_params[initial_q.uid]])
    if voltage_control == 1:
        filtered_voltage: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                                     for variable in block.state_vars if variable.name.startswith('VtFilt_REECB1_'))
        proportional_state: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                                       for variable in block.state_vars if variable.name.startswith('Xv_REECB1_'))
        injection: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                              for variable in block.algebraic_vars if variable.name.startswith('Iqinj_REECB1_'))
        q_memory: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                             for variable in block.state_vars if variable.name.startswith('Xq_REECB1_'))
        vf_values: np.ndarray = driver.results.get_vars_data([filtered_voltage])[:, 0]
        memory_values: np.ndarray = driver.results.get_vars_data([proportional_state])[:, 0]
        iq_values: np.ndarray = driver.results.get_vars_data([injection])[:, 0]
        reference_values: np.ndarray = driver.results.get_vars_data([q_memory])[:, 0]
        expected_voltage_control: np.ndarray = memory_values + .2 * (np.clip(reference_values, .9, 1.1) - vf_values)
        np.testing.assert_allclose(values, expected_voltage_control + iq_values, atol=1e-6)
        assert np.max(np.abs(vf_values - vf_values[0])) > 1e-4
    elif plant:
        plant_qext: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                               for variable in block.algebraic_vars if variable.name.startswith('PlantQextPu_'))
        qext_values: np.ndarray = driver.results.get_vars_data([plant_qext])[:, 0]
        assert np.max(np.abs(qext_values - qext_values[0])) > 1e-4
        expected_plant: np.ndarray = (values[:-1] + .005 / .02 * qext_values[1:] / measured_voltage[1:]) / (1. + .005 / .02)
        np.testing.assert_allclose(values[1:], expected_plant, atol=2e-6, rtol=2e-5)
    elif power_factor == 0:
        expected: np.ndarray = (values[:-1] + .005 / .02 * q_reference / measured_voltage[1:]) / (1. + .005 / .02)
        np.testing.assert_allclose(values[1:], expected, atol=2e-6, rtol=2e-5)
    else:
        filtered_voltage: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                                     for variable in block.state_vars if variable.name.startswith('VtFilt_REECB1_'))
        injection: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                              for variable in block.algebraic_vars if variable.name.startswith('Iqinj_REECB1_'))
        initial_voltage: Var = next(variable for variable in grid.generators[0].rms_model.event_dict
                                    if variable.name.startswith('InitialV_'))
        v0: float = float(driver.problem.variable_parameters_values[driver.problem._uid2idx_event_params[initial_voltage.uid]])
        vf_values: np.ndarray = driver.results.get_vars_data([filtered_voltage])[:, 0]
        iq_values: np.ndarray = driver.results.get_vars_data([injection])[:, 0]
        error: np.ndarray = v0 - vf_values
        expected_injection: np.ndarray = injection_gain * (np.maximum(error - .05, 0.) + np.minimum(error + .05, 0.))
        np.testing.assert_allclose(iq_values, np.clip(expected_injection, -1., 1.), atol=1e-6)
        assert np.max(np.abs(iq_values)) > 1e-4
        initial_p: Var = next(variable for variable in grid.generators[0].rms_model.event_dict
                              if variable.name.startswith('InitialP_'))
        p0: float = float(driver.problem.variable_parameters_values[driver.problem._uid2idx_event_params[initial_p.uid]])
        p_filtered: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                               for variable in block.state_vars if variable.name.startswith('PeFilt_REECB1_'))
        q_command: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                              for variable in block.algebraic_vars if variable.name.startswith('Qref_REECB1_'))
        p_values: np.ndarray = driver.results.get_vars_data([p_filtered])[:, 0]
        q_values: np.ndarray = driver.results.get_vars_data([q_command])[:, 0]
        np.testing.assert_allclose(q_values, np.clip(p_values * q_reference / p0, -.4, .4), atol=1e-6)
    if change_pref:
        p_order: Var = next(variable for block in grid.generators[0].rms_model.get_all_blocks()
                            for variable in block.state_vars if variable.name.startswith('PordState_REECB1_'))
        orders: np.ndarray = driver.results.get_vars_data([p_order])[:, 0]
        assert orders[-1] > orders[0] + .01
        assert np.max(np.diff(orders)) <= .5 * .005 + 1e-7
    else:
        pass
