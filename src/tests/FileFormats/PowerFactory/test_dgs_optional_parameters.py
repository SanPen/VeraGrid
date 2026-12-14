"""Missing source fields remain unknown; inactive model branches need no data."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import ElmCompInstanceEntry
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_load import build_dgs_load_template
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_native_model_workflow import NativeDgsEquipmentKind, NativeDgsEquipmentPlan, construct_native_dgs_equipment


import csv
import io
from pathlib import Path

import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Injections.generator import Generator

import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode



LOAD_FIELDS = ('lodst','loddy','i_nln','t1','tpf','tqf','tpu','tqu','kpf','kqf','udmin','udmax')
VSC_FIELDS = ('vsctype','i_ctrl','i_mod','iVIsource','iVacMax','phisetp')


def _load_values(source):
    return dict(zip(LOAD_FIELDS, (source.lodst,source.loddy,source.i_nln,source.t1,
                                 source.tpf,source.tqf,source.tpu,source.tqu,
                                 source.kpf,source.kqf,source.udmin,source.udmax)))


def _vsc_values(source):
    return dict(zip(VSC_FIELDS,(source.vsctype,source.i_ctrl,source.i_mod,
                               source.iVIsource,source.iVacMax,source.phisetp)))


@pytest.mark.parametrize('field',LOAD_FIELDS)
@pytest.mark.parametrize('representation',('absent','truncated','blank','star'))
def test_missing_load_fields_are_never_fabricated_zero(field,representation):
    header = {'FID':0} if representation=='absent' else {'FID':0,field:1}
    row = '1' if representation in ('absent','truncated') else '1;'+('*' if representation=='star' else '')
    source = dgs_dev.TypLod.parse_line(row,header)
    assert _load_values(source)[field] is None


@pytest.mark.parametrize('kind',(dgs_dev.ElmVsc,dgs_dev.ElmVscmono))
@pytest.mark.parametrize('field',VSC_FIELDS)
@pytest.mark.parametrize('raw',('', '*', '0'))
def test_optional_vsc_fields_distinguish_unknown_from_explicit_zero(kind,field,raw):
    source = kind.parse_line('1;'+raw,{'FID':0,field:1})
    value = _vsc_values(source)[field]
    assert value == 0 if raw=='0' else value is None


def _load_settings(mode=1,tau=.1):
    source = dgs_dev.TypLod()
    source.lodst=0.;source.i_nln=mode;source.t1=tau
    source.kpu=1.3;source.kqu=2.7
    source.kpf=source.kqf=0.
    source.tpu=source.tqu=source.tpf=source.tqf=0.
    source.udmin=.8;source.udmax=1.2
    return source


def _load_response(typ,voltage=.9):
    source = dgs_dev.ElmLod();source.phtech="3PH-'D'"
    block = build_dgs_load_template(VarFactory(),source,typ,50.).block
    values = {variable.uid:1. for variable in block.event_dict}
    values.update({variable.uid:voltage if variable.name=='Vm' else 0. for variable in block.in_vars})
    values.update({variable.uid:0. for variable in block.out_vars})
    values.update({variable.uid:voltage if variable.name=='xu' and typ.i_nln==3 else 0.
                   for variable in block.state_vars})
    values.update({variable.uid:0. for variable in block.diff_vars})
    return [-equation.eval_uid(values) for equation in block.algebraic_eqs],block


@pytest.mark.parametrize('raw',('', '*'))
def test_absent_static_dynamic_share_keeps_the_documented_impedance_fallback(raw):
    typ = dgs_dev.TypLod.parse_line('1;'+raw,{'FID':0,'lodst':1})
    values,block = _load_response(typ)
    assert values == pytest.approx([.9**2,.9**2])
    assert not block.state_vars


@pytest.mark.parametrize('mode',(0,1,2))
def test_disabled_frequency_channels_do_not_require_frequency_lead_parameters(mode):
    typ = _load_settings(mode)
    expected,_ = _load_response(typ)
    typ.tpf=typ.tqf=None
    values,_ = _load_response(typ)
    assert values == pytest.approx(expected)


@pytest.mark.parametrize('mode',(0,1,2))
def test_zero_lag_does_not_require_unused_lead_parameters(mode):
    typ = _load_settings(mode,0.)
    typ.kpf=.2;typ.kqf=-.1
    expected,_ = _load_response(typ)
    typ.tpu=typ.tqu=typ.tpf=typ.tqf=None
    values,block = _load_response(typ)
    assert values == pytest.approx(expected)
    assert not block.state_vars


def test_regulated_load_does_not_require_unselected_lead_parameters():
    typ = _load_settings(3)
    typ.tpu=typ.tqu=typ.tpf=typ.tqf=None
    values,block = _load_response(typ)
    assert values == pytest.approx([1.,1.])
    assert len(block.state_vars)==1


def test_constant_power_channels_do_not_require_an_unused_time_constant():
    typ = _load_settings()
    typ.kpu=typ.kqu=0.
    typ.t1=typ.tpu=typ.tqu=typ.tpf=typ.tqf=None
    values,block = _load_response(typ)
    assert values == pytest.approx([1.,1.])
    assert not block.state_vars


@pytest.mark.parametrize('channel,parameter',(('voltage','tpu'),('frequency','tpf')))
def test_selected_lag_channel_requires_its_actual_lead_parameter(channel,parameter):
    typ = _load_settings()
    if channel=='voltage':
        typ.tpu=None
    else:
        typ.kpf=.2;typ.tpf=None
    with pytest.raises(ValueError,match='Missing TypLod RMS settings: '+parameter):
        _load_response(typ)


def test_missing_dynamic_selector_is_not_interpreted_as_mode_zero():
    typ = _load_settings();typ.i_nln=None
    with pytest.raises(ValueError,match='Missing TypLod RMS settings: i_nln'):
        _load_response(typ)


def _genstat(delay_flag,time_constant,external=False):
    source = dgs_dev.ElmGenstat();source.ID='generator';source.sgn=25.;source.ngnum=1
    source.iSimModel=1;source.iDelay=delay_flag;source.Tdelay=time_constant
    circuit = DgsCircuit();circuit.elmgenstats.append(source)
    entry = ElmCompInstanceEntry('slot','generator',source.ID,'generator','ElmGenstat',0,None,None,
                                 connected_inputs=['cosref','sinref'] if external else [])
    plan = NativeDgsEquipmentPlan(NativeDgsEquipmentKind.StaticGenerator,entry)
    return construct_native_dgs_equipment(plan,Generator(Snom=25.),circuit,100.,50.)


@pytest.mark.parametrize('flag',(None,0))
@pytest.mark.parametrize('time_constant',(None,0.,float('nan')))
def test_disabled_genstat_delay_does_not_require_a_time_constant(flag,time_constant):
    assert not _genstat(flag,time_constant).state_vars


@pytest.mark.parametrize('time_constant',(None,0.,float('nan')))
def test_external_reference_does_not_require_unused_internal_delay_data(time_constant):
    assert not _genstat(1,time_constant,external=True).state_vars


def test_enabled_internal_genstat_delay_requires_a_time_constant():
    with pytest.raises(ValueError,match='positive finite Tdelay'):
        _genstat(1,None)


def _dgs_record(values):
    buffer = io.StringIO()
    csv.writer(buffer,delimiter=';',lineterminator='').writerow(values)
    return buffer.getvalue()


def _partial_native_load_fixture(destination,omitted=(),replacements=None):
    source = Path(__file__).resolve().parents[2]/'data/grids/DGS/native_elmlod_pf2024/load_nonlinear_delay.dgs'
    lines = []
    columns = []
    selected = False
    kept = []
    for text in source.read_text(encoding='utf-8-sig').splitlines():
        if text.startswith('$$'):
            cells = next(csv.reader([text[2:]],delimiter=';'))
            selected = cells[0]=='TypLod'
            if selected:
                columns = [column.split('(',1)[0] for column in cells[1:]]
                kept = [index for index,name in enumerate(columns) if name not in omitted]
                text = '$$'+_dgs_record([cells[0]]+[cells[index+1] for index in kept])
        elif selected and text.startswith('  '):
            cells = next(csv.reader([text.strip()],delimiter=';'))
            for index,name in enumerate(columns):
                if replacements and name in replacements:
                    cells[index] = replacements[name]
            text = '  '+_dgs_record([cells[index] for index in kept])
        lines.append(text)
    destination.write_text('\n'.join(lines)+'\n')
    return destination


@pytest.mark.parametrize('frequency_enabled',(False,True))
def test_full_import_requires_frequency_leads_only_for_selected_frequency_response(tmp_path,frequency_enabled):
    path = _partial_native_load_fixture(tmp_path/'load.dgs',('tpf','tqf'),
                                       {'kpf':'.2'} if frequency_enabled else None)
    logger = Logger()
    grid = dgs_to_circuit(str(path),use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS,logger_=logger)
    load = next(device for device in grid.loads if device.name=='ElmLod bench')
    assert load.active is not frequency_enabled
    errors = [entry for entry in logger.entries if 'DGS ElmLod RMS model unsupported' in entry.msg]
    if frequency_enabled:
        assert len(errors)==1 and 'tpf' in str(errors[0].value)
    else:
        assert not errors and load.rms_template is not None
        assert len(load.rms_model.state_vars)==1


def test_blank_static_share_uses_the_same_logged_fallback_as_an_absent_column(tmp_path):
    for label,omitted,replacements in (('absent',('lodst',),None),('blank',(),{'lodst':'*'})):
        path = _partial_native_load_fixture(tmp_path/(label+'.dgs'),omitted,replacements)
        logger = Logger()
        grid = dgs_to_circuit(str(path),use_dynamic_information=True,
                              dynamic_simulation_mode=DynamicSimulationMode.RMS,logger_=logger)
        load = next(device for device in grid.loads if device.name=='ElmLod bench')
        assert load.active and load.rms_template is not None
        assert not load.rms_model.state_vars
        assert any('RMS settings absent; using static impedance fallback' in entry.msg for entry in logger.entries)


@pytest.mark.parametrize('raw',('', '*', '0'))
def test_optional_genstat_solved_outputs_do_not_fabricate_a_zero_operating_point(raw):
    source = dgs_dev.ElmGenstat.parse_line('generator;12;5;'+raw+';'+raw,
        {'FID':0,'pgini':1,'qgini':2,'m:P:bus1':3,'m:Q:bus1':4})
    assert source.pgini==12. and source.qgini==5.
    if raw=='0':
        assert source.load_flow_p_mw==source.load_flow_q_mvar==0.
    else:
        assert source.load_flow_p_mw is None and source.load_flow_q_mvar is None
