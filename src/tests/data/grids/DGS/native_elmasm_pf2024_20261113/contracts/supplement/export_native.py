"""Collect a native selector matrix; never rewrite a DGS or silently repair a rejected option."""
import os,sys,json,hashlib,traceback,itertools,re
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024');dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
import powerfactory
out=Path('output');out.mkdir(exist_ok=True)
report={'powerfactory_version':'24.0.2.0','files':[],'rejected':[],'scope':'Categorical native contracts, not all continuous parameter combinations'}
app=powerfactory.GetApplicationExt('PC');original_project,original_case=app.GetActiveProject(),app.GetActiveStudyCase()
try:
 user=app.GetCurrentUser();projects=user.GetContents('*.IntPrj');name='VeraGrid ASM Contracts 20261113'
 matches=[p for p in projects if p.loc_name==name]
 project=matches[0] if matches else user.AddCopy(next(p for p in projects if p.loc_name=='VeraGrid Native ElmAsm 20261113'),name)
 project.Activate();project.GetContents('*.IntCase',1)[0].Activate()
 machine=app.GetCalcRelevantObjects('*.ElmAsm')[0];baseline=machine.typ_id
 for event in app.GetFromStudyCase('IntEvt').GetContents():event.Delete()
 fields=json.loads(Path('input/data/schema.json').read_text())
 fields['ElmAsm']=list(dict.fromkeys(fields['ElmAsm']+['iAstabint','iconfed','iopt_slip','iUseStart','iStartMethod']))
 fields['TypAsmo']=list(dict.fromkeys(fields['TypAsmo']+['rrtrB','xrtrB','rrtrA0','xrtrA0','rrtrB0','xrtrB0','sg10','sg12','i_sat','nphase','sat','satcurve','saturation','sgcurve','satV','satIm','satSmoothFac','i_1pModel','i_cdisp','i_freqVar','i_trans','i_optpn','puSI','n_cdisp']))
 report['native_typasmo_members']=[n for n in dir(baseline) if any(w in n.lower() for w in ['sat','curve','flux','array','matrix','attrib'])]
 report['type_contents']=[{'class':x.GetClassName(),'name':x.loc_name} for x in baseline.GetContents()]
 foldername='VeraGrid ASM Contracts Export 20261113';folders=user.GetContents('*.IntFolder');matches=[f for f in folders if f.loc_name==foldername]
 definition=matches[0] if matches else user.AddCopy(next(f for f in folders if f.loc_name=='VeraGrid ElmAsm Export 20261113'),foldername)
 for cls,obj in [('ElmAsm',machine),('TypAsmo',baseline)]:
  monitors=[m for m in definition.GetContents('*.IntMon') if m.classnm==cls]
  mon=monitors[0] if monitors else definition.CreateObject('IntMon',cls);mon.classnm=cls;mon.iopt_all=1
  mon.vars=['e:'+f for f in fields[cls] if obj.HasAttribute(f)]
 report['additional_selector_attributes']={}
 for cls,obj in [('ElmAsm',machine),('TypAsmo',baseline)]:
  attrs={}
  for f in dir(obj):
   if f.startswith('_') or not obj.HasAttribute(f):continue
   try:
    value=obj.GetAttribute(f);description=obj.GetAttributeDescription(f)
    if (isinstance(value,int) or (isinstance(value,str) and ':' in description)) and f not in ['outserv']:
     attrs[f]={'value':value,'description':description,'unit':obj.GetAttributeUnit(f)}
   except Exception:pass
  report['additional_selector_attributes'][cls]=attrs
 report['selector_descriptions']={}
 for cls,obj,names in [('ElmAsm',machine,['i_mot','idfig','bustp','pmode','iAstabint']),('TypAsmo',baseline,['i_mode','i_cage','i_sat','nslty','nphase'])]:
  report['selector_descriptions'][cls]={f:obj.GetAttributeDescription(f) for f in names if obj.HasAttribute(f)}
 base={'i_mot':0,'idfig':0,'bustp':'AS','pmode':0,'ngnum':1,'iAstabint':0,'i_mode':1,'i_cage':0,'i_sat':0,'nslty':0,'nphase':3}
 configs=[];seen=set()
 def add(settings,group):
  row=dict(base);row.update(settings);key=tuple(sorted(row.items()))
  if key not in seen:seen.add(key);configs.append((row,group))
 for motor,rotor in itertools.product([0,1],range(4)):add({'i_mot':motor,'i_cage':rotor,'i_sat':3},'tabular_saturation')
 for motor in [0,1]:
  for field,values in [('i_cdisp',[0,1]),('i_trans',[0,1]),('i_freqVar',[0,1]),('iconfed',[0,1]),('iopt_slip',[0,1])]:
   for value in values:add({'i_mot':motor,field:value,'idfig':1 if field=='i_freqVar' else 0},field)
 for value in range(3):add({'i_mot':1,'nphase':1,'i_1pModel':value},'single_phase_startup')
 report['planned_cases']=len(configs)
 for number,(settings,group) in enumerate(configs):
  label=f'asm_{number:03d}_mot{settings["i_mot"]}_rot{settings["i_cage"]}_p{settings["pmode"]}_sat{settings["i_sat"]}'
  record={'label':label,'group':group,'requested':settings,'file':label+'.dgs'}
  typ=None
  try:
   typ=baseline.GetParent().AddCopy(baseline,'Contract type');machine.typ_id=typ
   for field,value in settings.items():
    obj=machine if field in ['i_mot','idfig','bustp','pmode','ngnum','iAstabint','iconfed','iopt_slip','iUseStart','iStartMethod'] else typ
    obj.SetAttribute(field,value)
    if obj.GetAttribute(field)!=value:raise ValueError(f'Native selector rejected/coerced {field}={value}: actual {obj.GetAttribute(field)}')
   machine.pgini=5.
   if settings['i_sat'] in (1,2):typ.sg10=.1;typ.sg12=.4
   if settings['i_sat']==3:
    voltages=[.5,.8,1.,1.1,1.2]
    currents=[.5/3.,.8/3.,1.1/3.,1.4/3.,1.8/3.]
    unit=typ.GetAttributeUnit('satIm')
    if '%' in (unit or ''):currents=[v*100. for v in currents]
    typ.satV=voltages;typ.satIm=currents;typ.satSmoothFac=1.
    record['saturation_table_units']={'satV':typ.GetAttributeUnit('satV'),'satIm':unit}

   record['settings']={cls:{f:obj.GetAttribute(f) for f in fields[cls] if obj.HasAttribute(f) and f not in ['fold_id','typ_id']} for cls,obj in [('ElmAsm',machine),('TypAsmo',typ)]}
   app.GetOutputWindow().Clear();record['native_load_flow_code']=app.GetFromStudyCase('ComLdf').Execute()
   inc=app.GetFromStudyCase('ComInc');inc.iopt_sim='rms';inc.tstart=0.;inc.dtgrd=.001
   record['native_initialization_code']=inc.Execute() if record['native_load_flow_code']==0 else None
   record['native_messages']=app.GetOutputWindow().GetContent()
   native_errors=[m for m in record['native_messages'] if 'err ' in m.lower()]
   if record['native_load_flow_code']!=0 or record['native_initialization_code']!=0 or native_errors:
    raise RuntimeError('Native load flow or initialization rejected this contract')
   cmd=app.GetFromStudyCase('ComExport');cmd.dgsVer='V7.00';cmd.dgsFormat='ASCII File';cmd.pPer=definition;cmd.addoptions='/external';cmd.fFile=str((out/record['file']).resolve())
   app.GetOutputWindow().Clear();record['export_code']=cmd.Execute();record['export_messages']=app.GetOutputWindow().GetContent()
   if record['export_code']!=0:raise RuntimeError('Native DGS export failed')
   record['sha256']=hashlib.sha256((out/record['file']).read_bytes()).hexdigest();report['files'].append(record)
   print(label,'EXPORTED',flush=True)
  except Exception as e:
   record.update(error=str(e),traceback=traceback.format_exc());report['rejected'].append(record);print(label,'REJECTED',str(e),flush=True)
  finally:
   machine.typ_id=baseline
   if typ:typ.Delete()
  (out/'manifest.json').write_text(json.dumps(report,indent=2))
except Exception as e:report.update(error=str(e),traceback=traceback.format_exc())
finally:
 if original_project:
  original_project.Activate()
  if original_case:original_case.Activate()
 (out/'manifest.json').write_text(json.dumps(report,indent=2));del app
