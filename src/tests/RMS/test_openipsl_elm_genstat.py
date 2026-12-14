# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Source-equation checks for the ElmGenstat current injector."""
import math
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.elm_genstat import build_elm_genstat_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import DeviceType, RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('external_orientation', (False, True))
def test_elm_genstat_initializes_power_flow(external_orientation: bool) -> None:
    """Both orientation modes reproduce the machine and system base conversion.

    :param external_orientation: Use the optional external angle input.
    :return: None.
    """
    template: RmsModelTemplate = build_elm_genstat_template(
        VarFactory(), M_b=80., S_b=100., P_0=48., Q_0=16., v_0=1.05,
        angle_0=.3, pll_connected=external_orientation)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    assert template.tpe == DeviceType.GeneratorDevice
    assert values[block.external_mapping[VarPowerFlowReferenceType.P].uid] == pytest.approx(.48)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] == pytest.approx(.16)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)
    assert values[block.out_vars[2].uid] == pytest.approx(math.hypot(48., 16.) / (80. * 1.05))


def test_elm_genstat_external_orientation_changes_power() -> None:
    """A 90-degree external reference rotates both pin current and power.

    :return: None.
    """
    block: Block = build_elm_genstat_template(VarFactory(), pll_connected=True).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[4].uid] = 1.
    values[block.in_vars[5].uid] = 0.
    assert block.algebraic_eqs[0].right.eval_uid(values) == pytest.approx(0., abs=1e-12)
    assert block.algebraic_eqs[1].right.eval_uid(values) == pytest.approx(-.5)


def test_elm_genstat_runs_connected_to_polar_rms_network() -> None:
    """The generator initializes from solved power flow and runs at steady state.

    :return: None.
    """
    source: PsseCircuit = make_raw_case()
    grid: gce.MultiCircuit = psse_to_veragrid(source, logger=Logger())
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=2.))
    reference_generator: gce.Generator = gce.Generator(name='Reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference_generator)
    grid.add_rms_events_group(gce.RmsEventsGroup(name='baseline'))
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(reference_generator, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    template: RmsModelTemplate = build_elm_genstat_template(grid.var_factory, 'connected', M_b=50.)
    command_inputs: tuple[Var, ...] = tuple(template.block.in_vars[2:4])
    command: Var
    for command in command_inputs:
        initial: Expr = template.block.init_eqs[command]
        reference: Var = grid.var_factory.add_var('Reference_' + command.name)
        template.block.event_dict[reference] = initial
        substitute_component_input(template.block, command, reference)
    grid.generators[0].rms_template = template
    grid.add_rms_model(template)
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(
        grid, gce.RmsOptions(time_step=.001, simulation_time=.01,
                             initialization_method=RmsInitializationMethod.Explicit,
                             problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0),
        pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    power: Var = grid.generators[0].rms_model.external_mapping[VarPowerFlowReferenceType.P]
    samples: np.ndarray = driver.results.get_vars_data([power])[:, 0]
    assert samples.size == 11 and np.isfinite(samples).all()
    np.testing.assert_allclose(samples, samples[0], atol=1e-8, rtol=0.)
