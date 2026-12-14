# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check imported DERA1 against the solved generator operating point."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import VoltageSourceBuild
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


@pytest.mark.parametrize('mode', ((0, 0., 0.), (0, 5., 0.), (0, 5., 1.1), (1, 0., 0.)))
@pytest.mark.parametrize('backend', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized))
@pytest.mark.parametrize('machine_base', (50., 100.))
@pytest.mark.parametrize('controlled', (False, True))
def test_dera1_initializes_from_solved_generator_allocation(backend: RmsProblemTypes, machine_base: float,
                                                           controlled: bool, mode: tuple[int, float, float]) -> None:
    """Fixed-Q and PV hosts start from their own solved P/Q on either base.

    :param backend: RMS power-balance evaluator.
    :param machine_base: Generator rating in MVA.
    :param controlled: Whether power flow controls generator voltage.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 35
    case.generators[0].MBASE = machine_base
    case.generators[0].PG = 20.
    case.generators[0].QG = 5.
    case.buses[0].IDE = 2
    case.buses[1].IDE = 3
    parameters: tuple[float, ...] = (.02, .02, -.02, .02, mode[1], mode[2], .02, .02, 0., 0.,
        -.01, .01, 1., -1., 1., 0., 10., -10., .02, 1., 1., 1.3, .4, .8,
        1.3, 1.2, .1, .1, .1, .1, .5, 57., 63., .1, .1, .02, 10., .02, .8, 1., -1.)
    source: str = "1 'DERA1' '01' " + str(mode[0]) + " 0 0 1 0 0 " + ' '.join(str(value) for value in parameters) + ' /'
    assert case.add_auxiliary(parse_dyr(source, version=35))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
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
    power = next(var for block in grid.loads[0].rms_model.get_all_blocks()
                 for var in block.event_dict if var.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=power, time=.005, value=-.12,
                                    group=group, force_step_alignment=True))
    pf: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert pf.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.001, simulation_time=.01, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=backend, verbose=0), pf_results=pf)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    host = grid.generators[0].rms_model
    assert any(var.name.startswith('ActivePowerOrderPu_') for var in host.state_limits)
    values: np.ndarray = driver.results.get_vars_data([host.external_mapping[VarPowerFlowReferenceType.P],
                                                       host.external_mapping[VarPowerFlowReferenceType.Q],
                                                       host.external_mapping[VarPowerFlowReferenceType.Vm],
                                                       host.out_vars[2], host.out_vars[3]])
    assert values[0, 0] == pytest.approx(pf.gen_p[0] / grid.Sbase, abs=1e-5)
    assert values[0, 1] == pytest.approx(pf.gen_q[0] / grid.Sbase, abs=1e-5)
    np.testing.assert_allclose(values[:, 0], machine_base / grid.Sbase * values[:, 2] * values[:, 3],
                               atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(values[:, 1], machine_base / grid.Sbase * values[:, 2] * values[:, 4],
                               atol=1e-7, rtol=1e-6)
    if controlled:
        assert abs(pf.gen_q[0] - case.generators[0].QG) > .1
    else:
        assert pf.gen_q[0] == pytest.approx(case.generators[0].QG, abs=1e-5)
    assert np.max(np.abs(values[:, 2] - values[0, 2])) > 1e-6


@pytest.mark.parametrize('frequency_flag', (0, 1))
def test_dera1_dyr_frequency_flag_selects_frequency_loop(frequency_flag: int) -> None:
    """The parsed switch selects the correct DERA1 active-power demand path.

    :param frequency_flag: DYR FreqFlag selector.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 35
    parameters: tuple[float, ...] = (.02, .02, -.02, .02, 0., 0., .02, .02, 0., 0.,
        -.01, .01, 1., -1., 1., 0., 10., -10., .02, 1., 1., 1.3, .4, .8,
        1.3, 1.2, .1, .1, .1, .1, .5, 57., 63., .1, .1, .02, 10., .02, .8, 1., -1.)
    source: str = "1 'DERA1' '01' 0 " + str(frequency_flag) + " 0 1 0 0 " + ' '.join(str(v) for v in parameters) + ' /'
    assert case.add_auxiliary(parse_dyr(source, version=35))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    block = grid.generators[0].rms_template.block
    index: int = next(i for i, var in enumerate(block.state_vars)
                      if var.name.startswith('RateLimitedPowerCommandPu_'))
    variables: set[str] = {var.name for var in block.state_eqs[index].get_vars()}
    uses_integrator: bool = any(name.startswith('FrequencyPowerIntegral_') for name in variables)
    assert uses_integrator == bool(frequency_flag)


def test_dera1_rejects_nonbinary_frequency_flag() -> None:
    """An invalid frequency selector does not activate a dynamic model."""
    case: PsseCircuit = make_raw_case()
    case.REV = 35
    parameters: tuple[float, ...] = (.02, .02, -.02, .02, 0., 0., .02, .02, 0., 0.,
        -.01, .01, 1., -1., 1., 0., 10., -10., .02, 1., 1., 1.3, .4, .8,
        1.3, 1.2, .1, .1, .1, .1, .5, 57., 63., .1, .1, .02, 10., .02, .8, 1., -1.)
    source: str = "1 'DERA1' '01' 0 2 0 1 0 0 " + ' '.join(str(v) for v in parameters) + ' /'
    assert case.add_auxiliary(parse_dyr(source, version=35))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any('binary' in entry.message for entry in case.conversion_report.entries)
