# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Revision-33 ST8C source record and conversion coverage."""

import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord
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


# NREL-Sienna PowerSimulationsDynamics.jl, test/benchmarks/psse/ST8C;
# names follow PowerWorld's independently published ST8C parameter list.
ST8C_RECORD: str = ("1 'ST8C' 1 0 0 0 0 .01 5 5 99.99 0 4 .1 99.9962 -99.866 "
                    "1.35 .003 99.3449 -99.1691 .5 .005 .1 4 0 0 0 99 0 0 99 /")


def test_version33_st8c_preserves_all_fields() -> None:
    """Keep every source option and constant at its original position."""
    record: DyrRecord = parse_dyr(ST8C_RECORD, version=33).records[0]
    actual: dict[str, float] = {parameter.name: parameter.value for parameter in record.parameters}
    assert record.status is RecordStatus.VALID
    assert record.icons == (0, 0, 0, 0)
    assert len(record.parameters) == 24
    assert actual == {'TR': .01, 'KPR': 5., 'KIR': 5., 'VPIMAX': 99.99, 'VPIMIN': 0.,
                      'KPA': 4., 'KIA': .1, 'VAMAX': 99.9962, 'VAMIN': -99.866,
                      'KA': 1.35, 'TA': .003, 'VRMAX': 99.3449, 'VRMIN': -99.1691,
                      'KF': .5, 'TF': .005, 'KC1': .1, 'KP': 4., 'KI1': 0., 'XL': 0.,
                      'THETAP': 0., 'VB1MAX': 99., 'KC2': 0., 'KI2': 0., 'VB2MAX': 99.}


@pytest.mark.parametrize('version', (34, 35, 36))
def test_existing_later_st8c_layout_matches(version: int) -> None:
    """The later-release schemas preserve the same field positions.

    Revision 34 uses the shared layout; a separate revision-34 source record
    has not yet been checked.
    """
    original: DyrRecord = parse_dyr(ST8C_RECORD, version=33).records[0]
    later: DyrRecord = parse_dyr(ST8C_RECORD, version=version).records[0]
    assert later.status is RecordStatus.VALID
    assert later.icons == original.icons
    assert [(p.name, p.value) for p in later.parameters] == [(p.name, p.value) for p in original.parameters]


def test_st8c_parse_does_not_claim_conversion() -> None:
    """Preserving a model record does not claim to implement its dynamics."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    assert case.add_auxiliary(parse_dyr(ST8C_RECORD, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert case.conversion_report.entries[0].status is PsseConversionStatus.UNSUPPORTED


@pytest.mark.parametrize('runtime_copy', (False, True))
def test_st8c_imported_machine_equilibrium(runtime_copy: bool) -> None:
    """The supported DYR assembly initializes the field-current feedback.

    :param runtime_copy: Check the copied runtime block when true.
    :return: None.
    """
    controller: str = ST8C_RECORD.replace('1 0 0 0 0 .01', "'01' 1 1 1 1 .01", 1)
    verify_equilibrium('GENROU', '8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0',
                       controller, runtime_copy, version=35)


def test_st8c_imported_machine_runs_on_network() -> None:
    """Initialize and run a network with the imported ST8C controller.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 35
    controller: str = ST8C_RECORD.replace('1 0 0 0 0 .01', "'01' 1 1 1 1 .01", 1)
    data: str = "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n" + controller
    assert case.add_auxiliary(parse_dyr(data, version=35))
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
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='load step')
    grid.add_rms_events_group(group)
    load_power: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                           for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=load_power, time=.03, value=0., group=group,
                                    force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.005, simulation_time=.05, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
