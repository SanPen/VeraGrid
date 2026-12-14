# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Checks for a connected four-component Type-3 wind model."""
import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.wind_generation.wt3_assembly import connect_wt3_components
from VeraGridEngine.Templates.Rms.wind_generation.wt3e1 import build_wt3e1_template
from VeraGridEngine.Templates.Rms.wind_generation.wt3g1 import build_wt3g1_template
from VeraGridEngine.Templates.Rms.wind_generation.wt3p1 import build_wt3p1_template
from VeraGridEngine.Templates.Rms.wind_generation.wt3t1 import build_wt3t1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('fraction', (0., .75))
@pytest.mark.parametrize('reactive', (0., 10., -10.))
@pytest.mark.parametrize('integral_voltage_control', (False, True))
def test_wt3_assembly_equilibrium(fraction: float, reactive: float, integral_voltage_control: bool) -> None:
    """The components share a balanced solved operating point.

    :param fraction: Turbine fraction of the mechanical inertia.
    :param reactive: Initial reactive injection in MVAr.
    :param integral_voltage_control: Select the voltage PI source variant.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    generator = build_wt3g1_template(vf, 'gen', P_0=50., Q_0=reactive, M_b=100., S_b=100.)
    electrical = build_wt3e1_template(vf, 'electrical', integral_voltage_control=integral_voltage_control)
    turbine = build_wt3t1_template(vf, 'turbine', turbine_fraction=fraction, initial_pitch=5.)
    pitch = build_wt3p1_template(vf, 'pitch', initial_pitch=5.)
    block: Block = connect_wt3_components(generator, electrical, turbine, pitch).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.in_vars) == 2
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    pitch_state = next(variable for variable in block.state_vars if variable.name == 'BladePitchDeg_pitch')
    generator_speed_index = next(index for index, variable in enumerate(block.state_vars)
                                 if variable.name == 'GeneratorSpeedDeviationPu_turbine')
    turbine_speed_index = next(index for index, variable in enumerate(block.state_vars)
                               if variable.name == 'TurbineSpeedDeviationPu_turbine') if fraction else generator_speed_index
    values[pitch_state.uid] += 2.
    assert block.state_eqs[turbine_speed_index].eval_uid(values) < 0.


def test_wt3_assembly_rejects_mismatched_pitch() -> None:
    """The two blade operating points must agree before the components are joined.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    generator = build_wt3g1_template(vf, 'gen')
    electrical = build_wt3e1_template(vf, 'electrical')
    turbine = build_wt3t1_template(vf, 'turbine', initial_pitch=5.)
    pitch = build_wt3p1_template(vf, 'pitch', initial_pitch=0.)
    with pytest.raises(ValueError, match='matching explicit initial pitch'):
        connect_wt3_components(generator, electrical, turbine, pitch)


def test_wt3_activs_operating_point_with_supplied_pitch() -> None:
    """The assembled equations accept an explicitly supplied ACTIVS operating point.

    This test does not determine the source model's initial pitch; the selected
    angle exercises the explicit-pitch interface and is not an import rule.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    generator = build_wt3g1_template(vf, 'gen', M_b=9., S_b=100., P_0=7.495, Q_0=1.598,
                                      v_0=1.06781495, angle_0=-1.5664315,
                                      X_eq=.8, K_pll=30., K_ipll=0., P_llmax=.1, P_rated=2.75)
    electrical = build_wt3e1_template(vf, 'electrical', VARFLG=1, VLRFLG=1, PMN=.04,
                                      QMX=.436, QMN=-.436, IPMAX=1.7, TRV=.02,
                                      T_Power=60., Kqi=.1, XIQmin=.5, XIQmax=1.45)
    turbine = build_wt3t1_template(vf, 'turbine', vw=1.25, shaft_damping=2.3, initial_pitch=10.)
    pitch = build_wt3p1_template(vf, 'pitch', initial_pitch=10.)
    block: Block = connect_wt3_components(generator, electrical, turbine, pitch).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)


def test_component_input_substitution_updates_limit_metadata() -> None:
    """Connected input expressions are also replaced in state limiter metadata.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    state: Var = vf.add_var('state')
    port: Var = vf.add_var('port')
    signal: Var = vf.add_var('signal')
    block: Block = Block(in_vars=[port], state_limits={state: (port + Const(1.), port, port + Const(2.))})
    substitute_component_input(block, port, signal)
    parts: tuple[Expr, Expr, Expr] = block.state_limits[state]
    assert all(port not in expression.get_vars() and signal in expression.get_vars() for expression in parts)


@pytest.mark.parametrize('machine_base', (50., 100., 150.))
def test_wt3_assembly_on_solved_network(machine_base: float) -> None:
    """The complete model initializes and integrates on a connected network.

    :param machine_base: Machine rating in MVA.
    :return: None.
    """
    case = make_raw_case()
    case.generators[0].MBASE = machine_base
    case.generators[0].PG = .2 * machine_base
    case.generators[0].QG = 0.
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    vf: VarFactory = grid.var_factory
    generator = build_wt3g1_template(vf, 'gen', M_b=machine_base, S_b=case.SBASE)
    electrical = build_wt3e1_template(vf, 'electrical', VARFLG=1, integral_voltage_control=True)
    turbine = build_wt3t1_template(vf, 'turbine', initial_pitch=5.)
    pitch = build_wt3p1_template(vf, 'pitch', initial_pitch=5.)
    assembly = connect_wt3_components(generator, electrical, turbine, pitch)
    grid.generators[0].rms_template = assembly
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=2.))
    reference: gce.Generator = gce.Generator(name='reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=vf)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(vf, .01, .1).block, vf)
    set_rms_model(grid.lines[0], get_line_rms_template(vf).block, vf)
    set_rms_model(grid.loads[0], get_load_rms_template(vf).block, vf)
    grid.add_rms_events_group(gce.RmsEventsGroup(name='baseline'))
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


@pytest.mark.parametrize('reactive', (-10., 10.))
def test_wt3_corrected_bypass_matches_generator_command(reactive: float) -> None:
    """Bypass initializes Vr to generator Eqcmd and responds to reactive error.

    :param reactive: Initial reactive output in MVAr on a 100 MVA base.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    generator = build_wt3g1_template(vf, 'gen', P_0=50., Q_0=reactive, M_b=100., S_b=100.)
    electrical = build_wt3e1_template(vf, 'electrical', VLRFLG=0, corrected_bypass=True,
                                      integral_voltage_control=True)
    turbine = build_wt3t1_template(vf, 'turbine', initial_pitch=5.)
    pitch = build_wt3p1_template(vf, 'pitch', initial_pitch=5.)
    block: Block = connect_wt3_components(generator, electrical, turbine, pitch).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)
    vr = next(variable for variable in block.state_vars if variable.name == 'K6_electrical')
    eq0 = next(variable for variable in block.algebraic_vars if variable.name == 'eqcmd0_gen')
    assert values[vr.uid] == pytest.approx(values[eq0.uid])
    index = block.state_vars.index(vr)
    q = generator.block.out_vars[3]
    values[q.uid] += .01
    assert block.state_eqs[index].eval_uid(values) < 0.
