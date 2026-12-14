# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Connected WT4 converter and electrical-control initialization."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4e1 import build_wt4e1_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4g1 import build_wt4g1_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4g1_wt4e1 import connect_wt4g1_wt4e1
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('machine_base, power, reactive, voltage',
                         ((80., 50., 10., 1.05), (80., 20., -5., .98),
                          (50., 25., 5., 1.), (150., 75., 15., 1.)))
def test_connected_wt4_uses_generator_operating_point(machine_base: float, power: float,
                                                      reactive: float, voltage: float) -> None:
    """The assembled current commands and controller references initialize from the host.

    :param power: Initial MW injection.
    :param machine_base: Generator rating in MVA.
    :param reactive: Initial MVAr injection.
    :param voltage: Initial per-unit terminal voltage.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    generator: RmsModelTemplate = build_wt4g1_template(vf, 'generator', M_b=machine_base, S_b=100.,
                                                       P_0=power, Q_0=reactive, v_0=voltage)
    controller: RmsModelTemplate = build_wt4e1_template(vf, 'controller')
    controller_limited_states: set[Var] = {variable for variable in controller.block.state_limits}
    block: Block = connect_wt4g1_wt4e1(generator, controller).block
    assert controller_limited_states.issubset(block.state_limits)
    values: dict[int, float] = initialized_values(block)
    variables: dict[str, Var] = dict((variable.name, variable) for variable in block.event_dict)
    assert values[variables['p0_controller'].uid] == pytest.approx(power / machine_base)
    assert values[variables['q0_controller'].uid] == pytest.approx(reactive / machine_base)
    assert values[variables['v0_controller'].uid] == pytest.approx(voltage)
    assert values[block.out_vars[0].uid] == pytest.approx(power / 100.)
    assert values[block.out_vars[1].uid] == pytest.approx(reactive / 100.)
    assert values[block.out_vars[2].uid] == pytest.approx(power / machine_base)
    assert values[block.out_vars[3].uid] == pytest.approx(reactive / machine_base)
    assert len(block.in_vars) == 2
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0., atol=1e-10)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-10)


@pytest.mark.parametrize('machine_base', (50., 150.))
def test_connected_wt4_unequal_bases_on_network(machine_base: float) -> None:
    """The native machine-base feedback initializes on a solved network.

    :param machine_base: Machine base in MVA, differing from system base.
    :return: None.
    """
    case = make_raw_case()
    case.generators[0].MBASE = machine_base
    case.generators[0].PG = .2 * machine_base
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    vf: VarFactory = grid.var_factory
    generator: RmsModelTemplate = build_wt4g1_template(vf, 'wt4', M_b=machine_base, S_b=case.SBASE)
    controller: RmsModelTemplate = build_wt4e1_template(vf, 'control')
    grid.generators[0].rms_template = connect_wt4g1_wt4e1(generator, controller)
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
