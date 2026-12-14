"""Create native induction-machine fixtures in a dedicated project copy."""
import os,sys,json,hashlib,traceback
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024');dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
import powerfactory
out=Path('output');out.mkdir(exist_ok=True);report={'files':[],'powerfactory_version':'24.0.2.0'}
app=powerfactory.GetApplicationExt('PC');original_project,original_case=app.GetActiveProject(),app.GetActiveStudyCase()
try:
 user=app.GetCurrentUser();name='VeraGrid Native ElmAsm 20261113';projects=user.GetContents('*.IntPrj')
 matches=[p for p in projects if p.loc_name==name]
 project=matches[0] if matches else user.AddCopy(next(p for p in projects if p.loc_name=='VeraGrid ElmLod Bench 20261110'),name)
 project.Activate();case=project.GetContents('*.IntCase',1)[0];case.Activate()
 for e in app.GetFromStudyCase('IntEvt').GetContents():e.Delete()
 machines=app.GetCalcRelevantObjects('*.ElmAsm')
 if machines:machine=machines[0]
 else:
  load=app.GetCalcRelevantObjects('*.ElmLod')[0];bus=load.bus1.GetParent();net=load.GetParent()
  machine=net.CreateObject('ElmAsm','Native asynchronous machine');machine.bus1=bus.CreateObject('StaCubic','Machine cubicle')
  typ=app.GetProjectFolder('equip').CreateObject('TypAsmo','Native asynchronous type');machine.typ_id=typ
  for load in app.GetCalcRelevantObjects('*.ElmLod'):load.Delete()
 typ=machine.typ_id;unit=typ.GetAttributeUnit('sgn');typ.sgn=20000. if unit.lower()=='kva' else 20.
 typ.pgn=20000. if typ.GetAttributeUnit('pgn').lower()=='kw' else 20.
 typ.ugn=machine.bus1.GetParent().uknom
 for field,value in [('rstr',.01),('xstr',.1),('xm',3.),('rrtrA',.02),('xrtrA',.1)]:
  if typ.HasAttribute(field):typ.SetAttribute(field,value)
 for field,value in [('bustp','AS'),('idfig',0),('pgini',5.),('pmode',0)]:
  if machine.HasAttribute(field):machine.SetAttribute(field,value)
 report['rating_unit']=unit
 report['rated_mechanical_power']={'value':typ.pgn,'unit':typ.GetAttributeUnit('pgn')}
 report['rated_apparent_power']={'value':typ.sgn,'unit':unit}
 report['source_project']=project.loc_name
 fields=json.loads(Path('input/data/schema.json').read_text())
 foldername='VeraGrid ElmAsm Export 20261113';matches=[f for f in user.GetContents('*.IntFolder') if f.loc_name==foldername]
 definition=matches[0] if matches else user.AddCopy(next(f for f in user.GetContents('*.IntFolder') if f.loc_name=='VeraGrid ElmLod Export 20261110'),foldername)
 report['attributes']={}
 for cls,target in [('ElmAsm',machine),('TypAsmo',typ)]:
  monitors=[m for m in definition.GetContents('*.IntMon') if m.classnm==cls]
  mon=monitors[0] if monitors else definition.CreateObject('IntMon',cls);mon.classnm=cls;mon.iopt_all=1
  available=[f for f in fields[cls] if target.HasAttribute(f)]
  mon.vars=['e:'+f for f in available]
  report['attributes'][cls]={f:{'value':str(target.GetAttribute(f)) if f in ('fold_id','typ_id') else target.GetAttribute(f),'unit':target.GetAttributeUnit(f),'description':target.GetAttributeDescription(f)} for f in available}
 for label,mode,count,power_mode in [('generator',0,1,0),('motor',1,1,0),('parallel_generator',0,2,0),('mechanical_power',0,1,1)]:
  row={'file':'elmasm_'+label+'.dgs','label':label,'i_mot':mode,'ngnum':count,'pmode':power_mode};report['files'].append(row)
  try:
   machine.i_mot=mode;machine.ngnum=count;machine.pmode=power_mode;machine.pgini=5.
   app.GetOutputWindow().Clear();row['native_load_flow_code']=app.GetFromStudyCase('ComLdf').Execute()
   inc=app.GetFromStudyCase('ComInc');inc.iopt_sim='rms';inc.tstart=0.;inc.dtgrd=.001
   row['native_initialization_code']=inc.Execute() if row['native_load_flow_code']==0 else None
   row['native_messages']=app.GetOutputWindow().GetContent()
   cmd=app.GetFromStudyCase('ComExport');cmd.dgsVer='V7.00';cmd.dgsFormat='ASCII File';cmd.pPer=definition;cmd.addoptions='/external';cmd.fFile=str((out/row['file']).resolve())
   app.GetOutputWindow().Clear();row['export_code']=cmd.Execute();row['export_messages']=app.GetOutputWindow().GetContent()
   if row['export_code']==0:row['sha256']=hashlib.sha256((out/row['file']).read_bytes()).hexdigest()
   print(label,row['native_load_flow_code'],row['native_initialization_code'],row['export_code'],flush=True)
  except Exception as e:row.update(error=str(e),traceback=traceback.format_exc())
  (out/'manifest.json').write_text(json.dumps(report,indent=2))
except Exception as e:report.update(error=str(e),traceback=traceback.format_exc())
finally:
 if original_project:
  original_project.Activate()
  if original_case:original_case.Activate()
 (out/'manifest.json').write_text(json.dumps(report,indent=2));del app
