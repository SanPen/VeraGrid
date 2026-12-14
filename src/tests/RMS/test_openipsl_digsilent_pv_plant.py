# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Connected OpenIPSL DIgSILENT PV plant initialization."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_plant import build_pv_plant_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from tests.RMS.test_openipsl_digsilent_controller import _collect_all_initialized_values


@pytest.mark.parametrize('p_0,q_0', ((.44884, 0.), (.25, .05)))
def test_pv_plant_initializes_dc_and_network_equilibrium(p_0: float, q_0: float) -> None:
    """The DC link balances PV current and AC power at two operating points.

    :param p_0: Initial generated active power in MW.
    :param q_0: Initial generated reactive power in MVAr.
    :return: None.
    """
    template: RmsModelTemplate = build_pv_plant_template(
        VarFactory(), m_b=1., s_b=100., p_0=p_0, q_0=q_0, v_0=1., angle_0=.2)
    block: Block = template.block
    values: dict[int, float] = _collect_all_initialized_values(block)
    equations: list[Expr] = list()
    child: Block
    for child in block.get_all_blocks():
        equations.extend(child.state_eqs)
        equations.extend(child.algebraic_eqs)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in equations], 0., atol=1e-8)
    assert values[block.external_mapping[VarPowerFlowReferenceType.P].uid] == pytest.approx(p_0 / 100.)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] == pytest.approx(q_0 / 100.)
    dc_voltage: Var = next(variable for child in block.get_all_blocks() for variable in child.state_vars
                           if variable.name == 'Udc_PVPlant_dc')
    assert values[dc_voltage.uid] > 200.


def test_pv_plant_runs_on_solved_network() -> None:
    """The complete PV, DC link and controller initialize and run together.

    :return: None.
    """
    grid: gce.MultiCircuit = psse_to_veragrid(make_raw_case(), logger=Logger())
    grid.add_load(grid.buses[1], gce.Load(name='load', P=.4, Q=.05))
    bus: gce.Bus
    for bus in grid.buses:
        initialize_bus_rms(bus, vf=grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    grid.add_rms_events_group(gce.RmsEventsGroup(name='baseline'))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    generator_power: complex = power_flow.Sbus[0]
    generator_voltage: complex = power_flow.voltage[0]
    template: RmsModelTemplate = build_pv_plant_template(
        grid.var_factory, p_0=generator_power.real, q_0=generator_power.imag,
        m_b=grid.generators[0].Snom, s_b=grid.Sbase, v_0=abs(generator_voltage),
        angle_0=float(np.angle(generator_voltage)))
    grid.generators[0].rms_template = template
    grid.add_rms_model(template)
    driver: RmsSimulationDriver = RmsSimulationDriver(
        grid, gce.RmsOptions(time_step=.001, simulation_time=.01,
                             initialization_method=RmsInitializationMethod.Explicit,
                             problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0),
        pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0]
    assert driver.results.converged[0]
    assert np.isfinite(driver.results.values).all()
