# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""URST5T RAW+DYR conversion and connected RMS simulation."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


def test_urst5t_import_preserves_parameters_and_runs_connected() -> None:
    """Import all coefficients and hold the initial field on a solved network.

    :return: None.
    """
    source: PsseCircuit = make_raw_case()
    source.REV = 33
    dyr: str = (
        "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
        "1 'URST5T' '01' .025 .063 .16 .029 .017 40 4 -4 .058 .3 /\n"
    )
    assert source.add_auxiliary(parse_dyr(dyr, version=33))
    grid: MultiCircuit = psse_to_veragrid(source, logger=Logger())
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in source.conversion_report.entries)
    template: RmsModelTemplate | None = grid.generators[0].rms_template
    assert template is not None
    exciter: Block = next(block for block in template.block.children if 'URST5T' in block.name)
    expected: dict[str, float] = dict((('T_R', .025), ('T_C1', .063), ('T_B1', .16),
        ('T_C2', .029), ('T_B2', .017), ('KR', 40.), ('V_RMAX', 4.),
        ('V_RMIN', -4.), ('T_1', .058), ('K_C', .3)))
    prefix: str
    value: float
    for prefix, value in expected.items():
        parameter: Var = next(variable for variable in exciter.event_dict
                              if variable.name == prefix + '_' + exciter.name)
        expression: Const = exciter.event_dict[parameter]
        assert isinstance(expression, Const) and expression.value == value
    grid.add_rms_events_group(gce.RmsEventsGroup(name='baseline'))
    grid.add_load(grid.buses[1], gce.Load(name='load', P=10., Q=2.))
    initialize_bus_rms(grid.buses[1], vf=grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    power_flow: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert power_flow.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.001, simulation_time=.03, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=RmsProblemTypes.PowerBalanceVectorized, verbose=0), pf_results=power_flow)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    runtime_exciter: Block = grid.generators[0].rms_model.children[-1]
    field: np.ndarray = driver.results.get_vars_data([runtime_exciter.out_vars[0]])[:, 0]
    assert field.size == 31 and np.all(np.isfinite(field)) and field[0] > 0.
    np.testing.assert_allclose(field, field[0], atol=1e-7, rtol=0.)


@pytest.mark.parametrize('constants', (
    '.025 .063 0 .029 .017 40 4 -4 .058 .3',
    '.025 .063 .16 .029 .017 0 4 -4 .058 .3',
    '.025 .063 .16 .029 .017 40 -4 4 .058 .3',
))
def test_urst5t_invalid_parameters_do_not_install_machine(constants: str) -> None:
    """Invalid gain, bounds or an improper lead-lag reject the whole assembly.

    :param constants: Invalid source coefficients.
    :return: None.
    """
    source: PsseCircuit = make_raw_case()
    source.REV = 33
    dyr: str = "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
    dyr += "1 'URST5T' '01' " + constants + ' /'
    assert source.add_auxiliary(parse_dyr(dyr, version=33))
    grid: MultiCircuit = psse_to_veragrid(source, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert all(entry.status is PsseConversionStatus.UNSUPPORTED for entry in source.conversion_report.entries)
