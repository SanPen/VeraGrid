"""Complete native VSC exports distinguish connected commands from menu toggles."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import get_unsupported_dgs_vsc_options, native_vsc_connected_input_names

import VeraGridEngine.IO.dgs.devices as dgs_dev

import hashlib
import json
from pathlib import Path

import pytest


from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit

from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode
from tests.FileFormats.PowerFactory.dgs_export_rows import read_rows_by_path

DATA = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_vsc_toggle_pf2024'
MANIFEST = json.loads((DATA / 'manifest.json').read_text())


@pytest.mark.parametrize('record', MANIFEST['files'], ids=[r['file'] for r in MANIFEST['files']])
def test_complete_vsc_export_keeps_native_bytes_and_measurements(record):
    path = DATA / record['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    assert record['export_code'] == 0
    source = DgsCircuit()
    source.parse_dgs(str(path))
    assert len(source.elmphis) == 30 and len(source.stapqmeas) == 16
    if record['change'] is None:
        return
    before = read_rows_by_path(DATA / 'vsc_baseline.dgs')
    after = read_rows_by_path(path)
    assert before.keys() == after.keys()
    changes = [(key, field, value, after[key].get(field))
               for key, row in before.items() for field, value in row.items() if after[key].get(field) != value]
    assert len(changes) == 1
    key, field, old, new = changes[0]
    assert key[0] == 'ElmVsc' and field == record['change']['field']
    assert float(old) == record['change']['before']
    assert float(new) == record['change']['after']


@pytest.mark.parametrize('inputs,supported', [
    (None, False), ({'Pmd'}, False), ({'Pmd', 'Pmq'}, True),
    ({'Pmr', 'Pmi'}, True), ({'Pmd', 'Pmq', 'id_ref'}, False),
    ({'id_ref', 'iq_ref'}, False)])
def test_enabled_internal_controller_requires_exact_external_modulation_to_bypass(inputs, supported):
    source = DgsCircuit()
    source.parse_dgs(str(DATA / 'vsc_current_controller.dgs'))
    converter = next(device for device in source.elmvscs if device.loc_name == 'Conv_Onshore')
    assert converter.i_ctrl == 1
    assert (get_unsupported_dgs_vsc_options(converter, inputs) == []) is supported


def test_native_controller_toggle_is_selected_from_actual_wires():
    source = DgsCircuit()
    source.parse_dgs(str(DATA / 'vsc_current_controller.dgs'))
    root = next(root for root in source.elmcomps if root.loc_name == 'Onshore Controller')
    converter = next(device for device in source.elmvscs if device.loc_name == 'Conv_Onshore')
    assert native_vsc_connected_input_names(source, root, converter.ID) == {'cosref', 'sinref', 'Pmd', 'Pmq'}
    # An unresolved source cannot establish an implemented modulation contract.
    for cable in source.blksigs:
        if cable.fold_id == root.typ_id and cable.loc_name == 'Pmq':
            cable.pnodfrom = 'missing'
    assert get_unsupported_dgs_vsc_options(
        converter, native_vsc_connected_input_names(source, root, converter.ID))


@pytest.mark.parametrize('filename,default_bias', [('vsc_baseline.dgs', True),
                                                  ('vsc_full_bridge.dgs', True),
                                                  ('vsc_two_level.dgs', False),
                                                  ('vsc_current_controller.dgs', True)])
def test_complete_native_supported_toggle_attaches_its_equipment(filename, default_bias):
    logger = Logger()
    grid = dgs_to_circuit(str(DATA / filename), use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    converter = next(device for device in grid.vsc_devices if device.name == 'Conv_Onshore')
    assert converter.active and converter.rms_template.name == 'Onshore Controller'
    # The converter equations are the first child of the model, beside its controllers.
    equipment = converter.rms_template.block.children[0]
    bias = [expression for variable, expression in equipment.event_dict.items() if variable.name == 'mdc']
    assert bool(bias) is default_bias
    if filename == 'vsc_full_bridge.dgs':
        assert not isinstance(bias[0], Const)
        assert {variable.name for variable in bias[0].get_vars()} == {'Vdc_positive', 'Vdc_negative'}
    elif bias:
        assert bias[0].value == 1.
    assert not any(entry.device == 'Conv_Onshore' and 'unsupported RMS equipment' in entry.msg
                   for entry in logger.entries)


def test_independent_source_toggle_is_not_a_valid_reference_for_unchanged_controller():
    provenance = json.loads((DATA / 'vsc_toggle_provenance.json').read_text())
    records = {record['file']: record for record in provenance['exports']}
    assert all(records[name]['initialization_code'] == 0 for name in records
               if name != 'vsc_independent_sources.dgs')
    invalid = records['vsc_independent_sources.dgs']
    assert invalid['initialization_code'] == 2
    assert any('not initialised' in message for message in invalid['initialization_messages'])
    logger = Logger()
    grid = dgs_to_circuit(str(DATA / invalid['file']), use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    converter = next(device for device in grid.vsc_devices if device.name == 'Conv_Onshore')
    assert not converter.active
    assert any('iVIsource=1' in str(entry.value) for entry in logger.entries)
