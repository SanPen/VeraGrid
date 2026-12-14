# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise the EXAC2 source fit on nonmonotone ACTIVS saturation points."""
import math

import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import build_controller, dynamic_binding
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Var
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import (
    make_raw_case, test_adapter_initializes_at_a_real_power_flow_equilibrium as check_connected_equilibrium,
)
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize('points', ('4.5931 .0022 3.4448 .0125', '3.4448 .0125 4.5931 .0022'))
def test_nonmonotone_exac2_source_curve(points: str) -> None:
    """The source knee puts both supplied samples below the active curve.

    :param points: The same ACTIVS pair in either voltage order.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    source: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 .09 .38 /\n"
                   "1 'EXAC2' '01' .02 1 1 200 .02 8 -8 10 5 -5 .5 1 .2 .05 1 .1 .1 1 10 "
                   + points + ' /')
    document = parse_dyr(source, version=35)
    assert case.add_auxiliary(document)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert any('does not interpolate' in entry.message for entry in case.conversion_report.entries)
    block: Block = build_controller(document.records[1], dynamic_binding('EXAC2'), VarFactory(), 'test', .5).block
    values: dict[int, float] = initialized_values(block)
    parameters: dict[str, Var] = {variable.name.removesuffix('_test'): variable for variable in block.event_dict}
    low: float = 3.4448
    high: float = 4.5931
    ratio: float = math.sqrt(high * .0022 / (low * .0125))
    knee: float = low - (high - low) / (ratio - 1.0)
    gain: float = low * .0125 / (low - knee) ** 2
    assert knee > high
    assert values[parameters['avr_VExcLowPu'].uid] == pytest.approx(low)
    assert values[parameters['avr_VExcHighPu'].uid] == pytest.approx(high)
    assert values[parameters['avr_VExcSatLowPu'].uid] == pytest.approx(.0125)
    assert values[parameters['avr_VExcSatHighPu'].uid] == pytest.approx(.0022)
    assert values[parameters['avr_VExcThresholdPu'].uid] == pytest.approx(knee)
    assert values[parameters['avr_Bsq'].uid] == pytest.approx(gain)
    saturation: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('avr_satChar_y_'))
    voltage: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('avr_limiter_y_'))
    equation: BinOp = next(equation for equation in block.algebraic_eqs
                           if isinstance(equation, BinOp) and equation.left == saturation)
    for input_voltage in (low, high, knee + 1.0):
        values[voltage.uid] = input_voltage
        values[saturation.uid] = 0.0
        actual: float = -equation.eval_uid(values)
        expected: float = gain * max(input_voltage - knee, 0.0) ** 2
        assert actual == pytest.approx(expected)
    assert gain > 0
    block.event_dict[parameters['avr_VExcSatHighPu']] = Const(.003)
    updated: dict[int, float] = initialized_values(block)
    updated_ratio: float = math.sqrt(high * .003 / (low * .0125))
    updated_knee: float = low - (high - low) / (updated_ratio - 1.0)
    assert updated[parameters['avr_Bsq'].uid] == pytest.approx(low * .0125 / (low - updated_knee) ** 2)
    assert updated[parameters['avr_Bsq'].uid] != pytest.approx(gain)


def test_nonmonotone_exac2_connected_runtime() -> None:
    """The imported curve initializes and runs with a loaded synchronous generator.

    :return: None.
    """
    check_connected_equilibrium(
        'GENROU', '8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 .09 .38',
        "1 'EXAC2' '01' .02 1 1 200 .02 8 -8 10 5 -5 .5 1 .2 .05 1 .1 .1 2 10 "
        '4.5931 .0022 3.4448 .0125 /', True)


def test_esdc2a_activs_descending_saturation_samples() -> None:
    """The descending ACTIVS samples interpolate and the fit tracks parameter edits.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    source: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 .09 .38 /\n"
                   "1 'ESDC2A' '01' .025 9.3 .05 .11 .75 1.17 -1.17 1 1 0 1 0 2.36 2.36 .2246 3.1467 /")
    document = parse_dyr(source, version=35)
    assert case.add_auxiliary(document)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert not any('does not interpolate' in entry.message for entry in case.conversion_report.entries)
    assert any('descending voltage order' in entry.message for entry in case.conversion_report.entries)
    block: Block = build_controller(document.records[1], dynamic_binding('ESDC2A'), VarFactory(), 'dc', .5).block
    variables: dict[str, Var] = {variable.name.removesuffix('_dc'): variable for variable in block.event_dict}
    values: dict[int, float] = initialized_values(block)
    assert [values[variables[name].uid] for name in ('E1', 'SE1', 'E2', 'SE2')] == pytest.approx(
        [2.36, 2.36, .2246, 3.1467])
    field: Var = next(variable for variable in block.state_vars if variable.name == 'EfdPu_dc')
    regulator: Var = next(variable for variable in block.algebraic_vars if variable.name == 'RegulatorPu_dc')
    field_derivative = block.state_eqs[block.state_vars.index(field)]
    values[regulator.uid] = 0.0
    for field_value, saturation in ((-1.0, 0.0), (0.0, 0.0), (.2246, 3.1467), (2.36, 2.36)):
        values[field.uid] = field_value
        loss: float = -field_derivative.eval_uid(values) - field_value
        assert loss == pytest.approx(field_value * saturation)
    block.event_dict[variables['SE1']] = Const(2.5)
    values = initialized_values(block)
    values[regulator.uid] = 0.0
    values[field.uid] = 2.36
    assert -field_derivative.eval_uid(values) - 2.36 == pytest.approx(2.36 * 2.5)


@pytest.mark.parametrize('model,prefix', (
    ('IEEET1', '.02 100 .05 5 -5 1 .5 .05 1 0'),
    ('IEEET2', '.02 100 .05 5 -5 1 .5 .05 1 .3'),
    ('IEEEX1', '.02 100 .05 .2 .1 5 -5 1 .5 .05 1 0'),
    ('ESDC1A', '.02 100 .05 .2 .1 5 -5 1 .5 .05 1 0'),
))
def test_other_dc_exciters_accept_descending_samples(model: str, prefix: str) -> None:
    """The source-equivalent fit preserves both samples for either voltage order.

    :param model: Reviewed rotating-exciter model.
    :param prefix: Constants preceding the saturation pairs.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    source: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 .09 .38 /\n"
                   + "1 '" + model + "' '01' " + prefix + ' 3 .3 2 .1 /')
    document = parse_dyr(source, version=35)
    assert case.add_auxiliary(document)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    assert any('descending voltage order' in entry.message for entry in case.conversion_report.entries)
    block: Block = build_controller(document.records[1], dynamic_binding(model), VarFactory(), 'dc', .5).block
    variables: dict[str, Var] = {variable.name.removesuffix('_dc'): variable for variable in block.event_dict}
    values: dict[int, float] = initialized_values(block)
    assert [values[variables[name].uid] for name in ('E1', 'SE1', 'E2', 'SE2')] == pytest.approx([3., .3, 2., .1])
    field: Var = next(variable for variable in block.state_vars if variable.name == 'EfdPu_dc')
    regulator: Var = next(variable for variable in block.algebraic_vars if variable.name == 'RegulatorPu_dc')
    derivative = block.state_eqs[block.state_vars.index(field)]
    values[regulator.uid] = 0.0
    for field_value, saturation in ((2., .1), (3., .3)):
        values[field.uid] = field_value
        assert -derivative.eval_uid(values) * .5 - field_value == pytest.approx(field_value * saturation)
