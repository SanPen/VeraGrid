# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression coverage against untouched native PowerFactory 2024 exports."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import DgsExpressionParser
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import DynamicModelImport, convert_and_add_dgs_dynamic_templates_to_circuit, get_unsupported_dgs_vsc_options



from pathlib import Path

import pytest

from VeraGridEngine.Devices.multi_circuit import MultiCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit

from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType, DynamicSimulationMode


ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'src/tests/data/grids/DGS'


@pytest.mark.parametrize('kind', [dgs_dev.ElmVsc, dgs_dev.ElmVscmono])
def test_legacy_vsc_missing_selectors_remain_unknown(kind):
    value = kind.parse_line('1;VSC', {'FID': 0, 'loc_name': 1})
    assert value.i_ctrl is None and value.i_mod is None and value.iVIsource is None
    assert not get_unsupported_dgs_vsc_options(value)


def test_scalar_and_vector_symbol_fields_preserve_order_and_declared_size():
    scalar = dgs_dev.BlkDef.parse_line('1;u;y;x;a,b;z', {
        'FID': 0, 'cInput': 1, 'cOutput': 2, 'cStates': 3, 'cParams': 4, 'cIntern': 5})
    vector = dgs_dev.BlkDef.parse_line('1;u;y;x;2;a;b;ignored;z', {
        'FID': 0, 'cInput:0': 1, 'cOutput:0': 2, 'cStates:0': 3,
        'cParams:SIZEROW': 4, 'cParams:0': 5, 'cParams:1': 6, 'cParams:2': 7, 'cIntern:0': 8})
    assert (scalar.inputs, scalar.outputs, scalar.states, scalar.params, scalar.internals) == (
        vector.inputs, vector.outputs, vector.states, vector.params, vector.internals)
    legacy = dgs_dev.ElmDsl.parse_line('1;a,b;2;3;4', {
        'FID': 0, 'parameterNames': 1, 'params:SIZEROW': 2, 'params:0': 3, 'params:1': 4})
    assert legacy.get_parameter_map() == {'a': 3., 'b': 4.}


def test_native_current_limit_symbols_keep_distinct_underscores():

    names = ['idpos_', 'idpos_sat', 'Iq_max', 'Iq_max_', 'Iq_max_0']
    symbols = {name: Var(name) for name in names}
    parser = DgsExpressionParser(symbols)
    values = {symbols[name].uid: float(index + 1) for index, name in enumerate(names)}
    for index, name in enumerate(names):
        assert parser.parse(name).eval_uid(values) == index + 1
    assert parser.parse('idpos_sat-Iq_max_+Iq_max_0').eval_uid(values) == 3.


@pytest.mark.parametrize('field,selection', [('i_mod', 2), ('iVIsource', 1)])
def test_explicit_unsupported_vsc_option_prevents_physical_runtime_assignment(field, selection):
    """Exercise the importer gate using a known complete graph, changed in memory."""

    path = DATA / 'hvdc_vsc_v1_complete_static_dynamic.dgs'
    circuit = DgsCircuit()
    circuit.parse_dgs(str(path))
    for converter in circuit.elmvscmonos:
        setattr(converter, field, selection)
    destination = dgs_to_circuit(path=str(path))
    logger = Logger()
    result = convert_and_add_dgs_dynamic_templates_to_circuit(
        circuit, destination, DynamicSimulationMode.RMS, logger)
    assert result.templates_by_root_dgs_id
    assert all(template.tpe == DeviceType.DynamicModelHostDevice
               for template in result.templates_by_root_dgs_id.values())
    warnings = [entry for entry in logger.entries
                if entry.msg == 'DGS converter options require an unsupported RMS equipment model']
    assert len(warnings) == len(circuit.elmvscmonos)
    assert all(field + '=' + str(selection) in str(entry.value) for entry in warnings)


@pytest.mark.parametrize('selected_root,outserv,expected', [
    ('selected', 0, True), ('other', 0, False), ('selected', 1, False),
])
def test_elmgenstat_native_model_selection_preserves_ownership(selected_root, outserv, expected):
    """Keep the incoming native workflow's class import and source selection."""

    source = dgs_dev.ElmGenstat()
    source.ID = 'static-generator'
    source.c_pmod = selected_root
    source.outserv = outserv
    root = dgs_dev.ElmComp()
    root.ID = 'selected'
    root.outserv = 0
    circuit = DgsCircuit()
    circuit.elmgenstats.append(source)
    circuit.elmcomps.append(root)
    importer = DynamicModelImport(circuit, MultiCircuit(), DynamicSimulationMode.RMS, Logger())
    identity = (source.ID, DeviceType.GeneratorDevice, 'ElmGenstat', 'Static generator')
    assert importer._is_selected_dgs_root_for_host(root, identity) is expected
