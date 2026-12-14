"""Time-dependent residuals and derivatives in the vectorized RMS compiler."""

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.jit_compiler import RMSCompilerVec

import VeraGridEngine.api as gce
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.synchronous_machines.gencls_rms_template import get_gencls_rms_template
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_variation import build_load_variation_template
from VeraGridEngine.Templates.Rms import InternationalStandardModel
from VeraGridEngine.Templates.template_catalogue import (
    RMS_TEMPLATE_CATALOGUE, InternationalStandardTemplateDescriptor, load_international_standard_template,
)
from VeraGridEngine.Templates.Rms.load_characteristics.load_switch import build_load_switch_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import DynamicIntegrationMethod, RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType

def test_vectorized_time_in_residual_and_jacobian() -> None:
    """Evaluate both kernels at distinct times with two parallel instances."""
    vf: VarFactory = VarFactory()
    x = vf.add_var("x")
    time = vf.add_var("glob_time")
    compiler = RMSCompilerVec(
        variables=[x], diff_vars=[], v_params=[], c_params=[],
        compiler_names_dict={x.uid: "vars[0]", time.uid: "glob_time"},
    )
    equation = x * time
    rhs = compiler.compile_rhs([equation], "time_dependent_rhs_regression")
    jac = compiler.compile_sparse_jacobian([equation], [x], "time_dependent_jac_regression")
    variables = np.array([[2.0, 3.0]])
    empty = np.empty((0, 2))
    np.testing.assert_allclose(rhs(variables, empty, empty, empty, 2.0), [[4.0, 6.0]])
    np.testing.assert_allclose(rhs(variables, empty, empty, empty, 3.0), [[6.0, 9.0]])
    np.testing.assert_allclose(jac(variables, empty, empty, empty, 0.1, 2.0), [[2.0, 2.0]])
    np.testing.assert_allclose(jac(variables, empty, empty, empty, 0.1, 3.0), [[3.0, 3.0]])


@pytest.mark.parametrize("switch", [False, True])
def test_connected_timed_load_matches_power_flow_and_changes_voltage(switch: bool) -> None:
    """The source consumption maps to negative injection through a timed pulse."""

    grid = gce.MultiCircuit(Sbase=100.0)
    source = gce.Bus(name="source", Vnom=110.0, is_slack=True)
    bus = gce.Bus(name="load", Vnom=110.0)
    grid.add_bus(source)
    grid.add_bus(bus)
    gen = gce.Generator(name="generator", P=50.0)
    grid.add_generator(source, gen)
    load = gce.Load(name="load", P=50.0, Q=10.0)
    grid.add_load(bus, load)
    line = gce.Line(bus_from=source, bus_to=bus, r=.001, x=.2)
    grid.add_line(line)
    pf = gce.power_flow(grid)
    assert pf.converged
    for item in grid.buses:
        initialize_bus_rms(item, grid.var_factory)
    set_rms_model(gen, get_gencls_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(line, get_line_rms_template(grid.var_factory).block, grid.var_factory)
    if switch:
        template = build_load_switch_template(
            grid.var_factory, P_0=50e6, Q_0=10e6, v_0=abs(pf.voltage[1]),
            characteristic=2, t1=-1., t2=.02,
        )
    else:
        template = build_load_variation_template(
            grid.var_factory, P_0=50e6, Q_0=10e6, v_0=abs(pf.voltage[1]),
            characteristic=2, d_P=.1, t1=.02, d_t=.02,
        )
    set_rms_model(load, template.block, grid.var_factory)
    grid.add_rms_events_group(gce.RmsEventsGroup(name="baseline"))
    options = gce.RmsOptions(time_step=.005, simulation_time=.05,
        integration_method=DynamicIntegrationMethod.DaeBackEuler,
        initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0)
    driver = RmsSimulationDriver(grid, options, pf_results=pf)
    driver.run()
    assert driver.results.well_initialized[0]
    assert driver.results.converged[0]
    vm = bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    voltage = driver.results.get_vars_data([vm], 0)[:, 0]
    np.testing.assert_allclose(voltage[0], abs(pf.voltage[1]), atol=1e-6)
    if switch:
        assert voltage[6] > voltage[1] + .001
    else:
        assert voltage[6] < voltage[1] - .001
        assert abs(voltage[10] - voltage[0]) < 1e-5


@pytest.mark.parametrize(('kind', 'source_voltage'), (('load', 1.), ('switch', 1.), ('variation', 1.),
                                                        ('psat_voltage', 1.), ('psat_pq', 1.), ('psat_pq', .75), ('psat_pq', 1.3),
                                                        ('psat_mixed', 1.), ('psat_recovery', 1.), ('psat_frequency', 1.), ('psat_zip', 1.)))
def test_catalogue_loads_initialize_from_assigned_solved_load(kind: str, source_voltage: float) -> None:
    """The catalogue source models retain the assigned load's solved P/Q and voltage."""
    grid = gce.MultiCircuit(Sbase=50.0, fbase=60.0)
    source = gce.Bus(name='source', Vnom=110., is_slack=True, Vm0=source_voltage)
    bus = gce.Bus(name='load', Vnom=110.)
    grid.add_bus(source)
    grid.add_bus(bus)
    gen = gce.Generator(name='generator', P=12., vset=source_voltage)
    grid.add_generator(source, gen)
    load = gce.Load(name='load', P=12., Q=4., Ir=1., Ii=.3, G=.5, B=.2)
    grid.add_load(bus, load)
    line = gce.Line(bus_from=source, bus_to=bus, r=.01, x=.1)
    grid.add_line(line)
    pf = gce.power_flow(grid)
    assert pf.converged
    if kind == 'psat_pq' and source_voltage < .8:
        assert abs(pf.voltage[1]) < .8
    elif kind == 'psat_pq' and source_voltage > 1.2:
        assert abs(pf.voltage[1]) > 1.2
    else:
        pass
    for item in grid.buses:
        initialize_bus_rms(item, grid.var_factory)
    set_rms_model(gen, get_gencls_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(line, get_line_rms_template(grid.var_factory).block, grid.var_factory)
    if kind == 'load':
        model = InternationalStandardModel.OpenIPSL_PSSE_LOAD
    elif kind == 'switch':
        model = InternationalStandardModel.OpenIPSL_PSSE_LOAD_SWITCH
    elif kind == 'variation':
        model = InternationalStandardModel.OpenIPSL_PSSE_LOAD_VARIATION
    elif kind == 'psat_voltage':
        model = InternationalStandardModel.OpenIPSL_PSAT_VOLTAGE_DEPENDENT_LOAD
    elif kind == 'psat_pq':
        model = InternationalStandardModel.OpenIPSL_PSAT_PQ_LIMITED_LOAD
    elif kind == 'psat_mixed':
        model = InternationalStandardModel.OpenIPSL_PSAT_MIXED_LOAD
    elif kind == 'psat_recovery':
        model = InternationalStandardModel.LoadGenericNonLinear
    elif kind == 'psat_frequency':
        model = InternationalStandardModel.OpenIPSL_PSAT_FREQUENCY_DEPENDENT_LOAD
    else:
        model = InternationalStandardModel.OpenIPSL_PSAT_ZIP_LOAD
    descriptor = next(entry.source for entries in RMS_TEMPLATE_CATALOGUE.values() for entry in entries
                      if isinstance(entry.source, InternationalStandardTemplateDescriptor) and entry.source.model == model)
    template = load_international_standard_template(descriptor, grid.var_factory)
    if kind == 'psat_zip':
        fractions = {'Pz_': .4, 'Pi_': .4, 'Pp_': .4, 'Qz_': .2, 'Qi_': .3, 'Qp_': .5}
        for prefix, value in fractions.items():
            parameter = next(variable for variable in template.block.event_dict if variable.name.startswith(prefix))
            template.block.event_dict[parameter] = grid.var_factory.add_const(value)
    else:
        pass
    set_rms_model(load, template.block, grid.var_factory)
    group = gce.RmsEventsGroup(name='baseline')
    grid.add_rms_events_group(group)
    if kind in ('psat_voltage', 'psat_mixed', 'psat_recovery', 'psat_zip') or (kind == 'psat_pq' and (source_voltage < .8 or source_voltage > 1.2)):
        field = next(variable for block in gen.rms_model.get_all_blocks() for variable in block.event_dict
                     if variable.name == 'Vf_hold')
        grid.add_rms_event(gce.RmsEvent(device=gen, parameter=field, time=.005, value=1.1,
                                        group=group, force_step_alignment=True))
    elif kind == 'psat_frequency':
        torque = next(variable for block in gen.rms_model.get_all_blocks() for variable in block.event_dict
                      if variable.name == 'Tm_hold')
        grid.add_rms_event(gce.RmsEvent(device=gen, parameter=torque, time=.005,
                                        value=1.5 * pf.Sbus[0].real / gen.Snom,
                                        group=group, force_step_alignment=True))
    else:
        pass
    options = gce.RmsOptions(time_step=.005, simulation_time=.05 if kind == 'psat_frequency' else .01,
        integration_method=DynamicIntegrationMethod.DaeBackEuler,
        initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0)
    driver = RmsSimulationDriver(grid, options, pf_results=pf)
    driver.run()
    assert driver.results.well_initialized[0]
    assert driver.results.converged[0]
    vm = bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    voltage = driver.results.get_vars_data([vm], 0)[:, 0]
    if kind == 'psat_voltage':
        assert voltage[0] == pytest.approx(abs(pf.voltage[1]), abs=1e-6)
        assert abs(voltage[-1] - voltage[0]) > 1e-4
        active = load.rms_model.external_mapping[VarPowerFlowReferenceType.P]
        reactive = load.rms_model.external_mapping[VarPowerFlowReferenceType.Q]
        power = driver.results.get_vars_data([active, reactive], 0)
        expected_ratio = (voltage[-1] / voltage[0]) ** 2
        assert power[-1, 0] / power[0, 0] == pytest.approx(expected_ratio, rel=1e-5)
        assert power[-1, 1] / power[0, 1] == pytest.approx(expected_ratio, rel=1e-5)
    elif kind == 'psat_zip':
        assert voltage[0] == pytest.approx(abs(pf.voltage[1]), abs=1e-6)
        assert voltage[-1] > voltage[0] + 1e-4
        active = load.rms_model.external_mapping[VarPowerFlowReferenceType.P]
        reactive = load.rms_model.external_mapping[VarPowerFlowReferenceType.Q]
        power = driver.results.get_vars_data([active, reactive], 0)
        ratio = voltage[-1] / voltage[0]
        assert power[-1, 0] / power[0, 0] == pytest.approx((.4 * ratio ** 2 + .4 * ratio + .4) / 1.2, rel=1e-5)
        assert power[-1, 1] / power[0, 1] == pytest.approx(.2 * ratio ** 2 + .3 * ratio + .5, rel=1e-5)
    elif kind == 'psat_frequency':
        assert voltage[0] == pytest.approx(abs(pf.voltage[1]), abs=1e-6)
        frequency = next(variable for block in load.rms_model.get_all_blocks() for variable in block.event_dict
                         if variable.name.startswith('fn_'))
        assert driver.problem is not None
        assert driver.problem.variable_parameters_values[driver.problem._uid2idx_event_params[frequency.uid]] == pytest.approx(60.)
        delta = next(variable for block in load.rms_model.get_all_blocks() for variable in block.algebraic_vars
                     if variable.name.startswith('deltaw_'))
        active = load.rms_model.external_mapping[VarPowerFlowReferenceType.P]
        reactive = load.rms_model.external_mapping[VarPowerFlowReferenceType.Q]
        response = driver.results.get_vars_data([delta, active, reactive], 0)
        assert abs(response[-1, 0]) > 1e-7
        expected_ratio = (1. + response[-1, 0]) ** 1.3
        assert response[-1, 1] / response[0, 1] == pytest.approx(expected_ratio, rel=1e-5)
        assert response[-1, 2] / response[0, 2] == pytest.approx(expected_ratio, rel=1e-5)
    elif kind == 'psat_recovery':
        assert voltage[0] == pytest.approx(abs(pf.voltage[1]), abs=1e-6)
        assert voltage[-1] > voltage[0] + 1e-4
        xp = next(variable for block in load.rms_model.get_all_blocks() for variable in block.state_vars
                  if variable.name.startswith('ActiveRecovery_'))
        xq = next(variable for block in load.rms_model.get_all_blocks() for variable in block.state_vars
                  if variable.name.startswith('ReactiveRecovery_'))
        recovery = driver.results.get_vars_data([xp, xq], 0)
        assert recovery[0, 0] == pytest.approx(0., abs=1e-8)
        assert recovery[0, 1] == pytest.approx(0., abs=1e-8)
        assert recovery[-1, 0] < 0.
        assert recovery[-1, 1] < 0.
    elif kind == 'psat_mixed':
        frequency = next(variable for block in load.rms_model.get_all_blocks() for variable in block.event_dict
                         if variable.name.startswith('fn_'))
        assert driver.problem is not None
        assert driver.problem.variable_parameters_values[driver.problem._uid2idx_event_params[frequency.uid]] == pytest.approx(60.)
        assert voltage[0] == pytest.approx(abs(pf.voltage[1]), abs=1e-6)
        assert voltage[-1] > voltage[0] + 1e-4
        active = load.rms_model.external_mapping[VarPowerFlowReferenceType.P]
        reactive = load.rms_model.external_mapping[VarPowerFlowReferenceType.Q]
        power = driver.results.get_vars_data([active, reactive], 0)
        assert power[-1, 0] < power[0, 0]
        assert power[-1, 1] < power[0, 1]
    elif kind == 'psat_pq' and (source_voltage < .8 or source_voltage > 1.2):
        assert voltage[0] == pytest.approx(abs(pf.voltage[1]), abs=1e-6)
        assert .8 < voltage[-1] < 1.2
        active = load.rms_model.external_mapping[VarPowerFlowReferenceType.P]
        reactive = load.rms_model.external_mapping[VarPowerFlowReferenceType.Q]
        power = driver.results.get_vars_data([active, reactive], 0)
        threshold = .8 if source_voltage < .8 else 1.2
        expected_ratio = 1. / (voltage[0] / threshold) ** 2
        assert power[-1, 0] / power[0, 0] == pytest.approx(expected_ratio, rel=1e-5)
        assert power[-1, 1] / power[0, 1] == pytest.approx(expected_ratio, rel=1e-5)
    else:
        np.testing.assert_allclose(voltage, abs(pf.voltage[1]), atol=1e-6)
