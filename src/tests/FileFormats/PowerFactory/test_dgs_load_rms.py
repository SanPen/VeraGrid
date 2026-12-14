"""Independent native-reference equations for general-load model selections."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_load import RMS_FIELDS, build_dgs_load_template


import math
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref
from pathlib import Path
import hashlib
import json

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.enumerations import DynamicSimulationMode


def settings(**options):
    typ=dgs_dev.TypLod()
    for key in RMS_FIELDS:setattr(typ,key,0.)
    typ.lodst=0.;typ.i_nln=1;typ.udmin=.8;typ.udmax=1.2
    for key,value in options.items():setattr(typ,key,value)
    return typ


def response(typ,voltage,initial_voltage=1.,frequency=1.,states=None):
    source=dgs_dev.ElmLod();source.loc_name='Test';source.phtech="3PH-'D'"
    b=build_dgs_load_template(VarFactory(),source,typ,50.).block
    values={v.uid:initial_voltage if v.name=='V0' else 2. if v.name=='P0' else 3. for v in b.event_dict}
    values.update({v.uid:voltage if v.name=='Vm' else 0. for v in b.in_vars})
    values.update({v.uid:0. for v in b.out_vars})
    values.update({v.uid:(states or {}).get(v.name,0.) for v in b.state_vars})
    values.update({v.uid:(frequency-1.)*2.*math.pi*50. if v.name=='dVa_ElmLod' else 0. for v in b.diff_vars})
    return [-eq.eval_uid(values) for eq in b.algebraic_eqs], b,values


@pytest.mark.parametrize('exponent',[0.,1.,2.,1.3])
@pytest.mark.parametrize('voltage',[.85,1.,1.15])
def test_independent_exponential_voltage_laws(exponent,voltage):
    result,_,_=response(settings(kpu=exponent,kqu=2.7),voltage)
    assert result==pytest.approx([2.*voltage**exponent,3.*voltage**2.7])


def test_static_dynamic_share_and_independent_zip_terms():
    typ=settings(lodst=40.,aP=.2,bP=.3,kpu0=2.,kpu1=1.,kpu=0.,kqu=1.)
    result,_,_=response(typ,.9)
    assert result==pytest.approx([2.*(.4*.9**2+.6*(.2*.9**2+.3*.9+.5)),3.*(.4*.9**2+.6*.9)])


@pytest.mark.parametrize('voltage,adjustment',[(0.,0.),(.3,2.*(.3/.8)**2),(.6,1.-2.*((.6-.8)/.8)**2),(.8,1.),(1.2,1.),(1.4,1.+.2**2)])
def test_documented_voltage_adjustment_is_continuous(voltage,adjustment):
    result,_,_=response(settings(),voltage)
    assert result==pytest.approx([2.*adjustment,3.*adjustment])


@pytest.mark.parametrize('mode',[0,1,2])
def test_frequency_law_and_algebraic_angle_derivative(mode):
    result,_,_=response(settings(i_nln=mode,kpf=1.2,kqf=-.8),1.,frequency=.98)
    expected=[2.*.98**1.2,3.*.98**(-.8)] if mode==2 else [2.*(1.+1.2*(-.02)),3.*(1.-.8*(-.02))]
    assert result==pytest.approx(expected)


def test_shared_voltage_delay_initialization_and_lead_lag():
    result,b,values=response(settings(i_nln=0,kpu=1.3,kqu=2.7,t1=.05,tpu=.02,tqu=.03),.9,states={'xu':-.04})
    assert len(b.state_vars)==1
    assert b.init_eqs[b.state_vars[0]].eval_uid(values)==0.
    assert b.state_eqs[0].eval_uid(values)==pytest.approx((-.1+.04)/.05)
    assert result==pytest.approx([2.*(1.+1.3*(-.04)+.02/.05*(-.1+.04)),3.*(1.+2.7*(-.04)+.03/.05*(-.1+.04))])


def test_regulated_model_uses_limited_delayed_voltage():
    result,b,_=response(settings(i_nln=3,t1=.1),.7,states={'xu':.6})
    assert result==pytest.approx([2.*(.7/.8)**2,3.*(.7/.8)**2])
    assert len(b.state_vars)==1


def test_missing_dynamic_fields_are_not_assumed_zero():
    typ=dgs_dev.TypLod();typ.lodst=0.
    with pytest.raises(ValueError,match='Missing TypLod RMS settings'):response(typ,1.)


@pytest.mark.parametrize('options',[{'lodst':-1.},{'i_nln':9},{'t1':-1.,'kpu':1.},{'udmin':0.},{'udmin':1.3},{'tqu':float('nan'),'t1':.1,'kqu':1.}])
def test_invalid_native_parameters_are_rejected(options):
    with pytest.raises(ValueError):response(settings(**options),1.)



NATIVE = Path(__file__).resolve().parents[4]/'src/tests/data/grids/DGS/native_elmlod_pf2024'
RECORDS = [r for r in json.loads((NATIVE/'manifest.json').read_text())['files'] if r.get('code')==0]


@pytest.mark.parametrize('record',RECORDS,ids=lambda r:r['label'])
def test_native_load_export_preserves_identity_settings_and_state_topology(record):
    path=NATIVE/record['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']
    assert record['native_load_flow_code']==record['native_initialization_code']==record['simulation_code']==0
    source=DgsCircuit();source.parse_dgs(str(path))
    native=source.elmlods[0]
    grid=dgs_to_circuit(str(path),use_dynamic_information=True,dynamic_simulation_mode=DynamicSimulationMode.RMS)
    load=next(d for d in grid.loads if d.idtag==native.ID)
    assert load.active and load.rms_template is not None
    states=[v for block in load.rms_model.get_all_blocks() for v in block.state_vars]
    label=record['label']
    expected=(2 if label=='nonlinear_frequency' else 1 if 'delay' in label or 'lead_lag' in label or label=='regulated' else 0)
    assert len(states)==expected
    if record['parameters'] is not None:
        typ=next(t for t in source.typlods if t.ID==native.typ_id)
        values = (typ.lodst,typ.i_nln,typ.t1,typ.tpu,typ.tqu,typ.tpf,typ.tqf,
                  typ.kpf,typ.kqf,typ.udmin,typ.udmax)
        for field,value in zip(RMS_FIELDS,values):
            assert value==pytest.approx(record['parameters'][field])


def test_signed_frequency_lead_coefficient_is_retained():
    result,b,values=response(settings(i_nln=0,kqf=-1.82,t1=.1,tqf=-1.59),1.,frequency=.98,states={'xf':-.01})
    assert result[1]==pytest.approx(3.*(1.+(-1.82)*(-.01)+(-1.59)/.1*(-.02+.01)))
