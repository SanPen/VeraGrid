"""Native two-level rectangular modulation changes physical voltage gain."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmvsc_two_level_block, build_dgs_elmvscmono_block
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_vsc_interfaces import get_native_vsc_modulation_factor


import hashlib
import json
import math
from pathlib import Path

import pytest


import VeraGridEngine.IO.dgs.devices as dgs_dev
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit


from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode
from tests.FileFormats.PowerFactory.dgs_export_rows import read_rows_by_path

DATA = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_vsc_modulation_pf2024'
MANIFEST = json.loads((DATA/'manifest.json').read_text())


@pytest.mark.parametrize('record', MANIFEST['files'], ids=[r['file'] for r in MANIFEST['files']])
def test_native_modulation_fixture_is_untouched_and_changes_only_recorded_settings(record):
    path = DATA/record['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    assert record['export_code'] == 0
    source = DgsCircuit()
    source.parse_dgs(str(path))
    assert len(source.elmphis) == 30
    if record['change'] is None:
        return
    before = read_rows_by_path(DATA/MANIFEST['baseline'])
    after = read_rows_by_path(path)
    assert before.keys() == after.keys()
    changes = [(key[0], field, value, after[key].get(field))
               for key, row in before.items() for field, value in row.items() if after[key].get(field) != value]
    expected = [('ElmVsc', 'i_mod', '0', str(record['change']['after']))]
    expected.extend((change['class'], change['field'], str(change['before']), str(change['after']))
                    for change in record.get('automatic_changes', []))
    assert sorted(changes) == sorted(expected)


def test_native_rectangular_startup_commands_confirm_documented_voltage_gain():
    provenance = json.loads((DATA/'native_modulation_provenance.json').read_text())
    baseline, rectangular, no_modulation = provenance['exports']
    assert baseline['initialization_code'] == rectangular['initialization_code'] == 0
    for name in ('s:Pmd', 's:Pmq'):
        assert rectangular['runtime_values'][name]/baseline['runtime_values'][name] == pytest.approx(math.pi/4.)
    assert no_modulation['initialization_code'] != 0


@pytest.mark.parametrize('kind', [0, 1, 2])
def test_modulation_selection_is_topology_specific(kind):
    source = dgs_dev.ElmVsc()
    source.vsctype, source.i_mod = kind, 1
    expected = math.sqrt(6.)/math.pi if kind == int(dgs_dev.PowerFactoryVscType.TwoLevel) else math.sqrt(3./8.)
    assert get_native_vsc_modulation_factor(source) == pytest.approx(expected)
    source.i_mod = 2
    assert (get_native_vsc_modulation_factor(source) is None) is (kind == int(dgs_dev.PowerFactoryVscType.TwoLevel))


@pytest.mark.parametrize('monopolar', [False, True])
def test_rectangular_gain_changes_both_startup_modulation_and_runtime_voltage(monopolar):
    seeds = []
    for factor in (math.sqrt(3./8.), math.sqrt(6.)/math.pi):
        if monopolar:
            block = build_dgs_elmvscmono_block(100., 100., 1., 1., 1., 0., .1,
                                             modulation_factor=factor)
            variables = {variable.name: variable for variable in block.in_vars+block.out_vars}
            values = {variable.uid: 0. for variable in variables.values()}
            values.update({variables[name].uid: value for name, value in
                           [('Vm', 1.), ('Va', 0.), ('Vdc', 2.), ('uDC', 2.), ('cosref', 1.), ('sinref', 0.)]})
            command = variables['Pmd']
        else:
            block = build_dgs_elmvsc_two_level_block(100., 100., 1., 1., 1., 0., .1,
                                                   modulation_factor=factor)
            variables = {variable.name: variable for variable in block.in_vars+block.out_vars}
            values = {variable.uid: 0. for variable in variables.values()}
            values.update({variables[name].uid: value for name, value in
                           [('Vm', 1.), ('Va', 0.), ('Vdc_positive', 1.), ('Vdc_negative', -1.)]})
            command = variables['Pmr']
        seed = block.init_eqs[command].eval_uid(values)
        seeds.append(seed)
        values[command.uid] = seed
        assert block.algebraic_eqs[0].eval_uid(values) == pytest.approx(0., abs=1e-10)
        # A real command perturbation changes voltage with the selected K0.
        assert abs(block.algebraic_eqs[0].diff(command).eval_uid(values)) == pytest.approx(2.*factor)
    assert seeds[1]/seeds[0] == pytest.approx(math.pi/4.)


def test_native_rectangular_converter_attaches_with_its_exact_controller():
    logger = Logger()
    grid = dgs_to_circuit(str(DATA/'vsc_two_level_mod_variant_1.dgs'), use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    converter = next(device for device in grid.vsc_devices if device.name == 'Conv_Onshore')
    assert converter.active and converter.rms_template.name == 'Onshore Controller'
    assert not any('i_mod=1' in str(entry.value) and 'unsupported' in entry.msg for entry in logger.entries)


def test_native_internal_voltage_and_current_outputs_confirm_physical_equations():
    oracle = json.loads((DATA/'native_equation_oracle_20261110.json').read_text())
    assert oracle['ok'] and oracle['restored'] == {'vsctype': 1, 'i_mod': 0, 'i_acdc': 3}
    for case in oracle['cases']:
        assert case['initialization_code'] == 0
        values = case['values']
        cosine, sine = values['s:cosref'], values['s:sinref']
        voltage_d = values['s:uAC_r']*cosine + values['s:uAC_i']*sine
        voltage_q = -values['s:uAC_r']*sine + values['s:uAC_i']*cosine
        expected = math.sqrt(3./8.) if case['i_mod'] == 0 else math.sqrt(6.)/math.pi
        assert voltage_d*values['Unom']/(values['s:yUcell']*values['s:Pmd']) == pytest.approx(expected)
        assert voltage_q*values['Unom']/(values['s:yUcell']*values['s:Pmq']) == pytest.approx(expected)
        # Native current outputs use generator orientation and the equipment base.
        assert values['Snom']*values['m:u:busac']*values['s:id'] == pytest.approx(values['m:P:busac'])
        assert -values['Snom']*values['m:u:busac']*values['s:iq'] == pytest.approx(values['m:Q:busac'])
