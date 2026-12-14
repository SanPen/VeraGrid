import os,sys,json,traceback
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024');dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
import powerfactory
out=Path('output');out.mkdir(exist_ok=True);report={};app=powerfactory.GetApplicationExt('PC');op,oc=app.GetActiveProject(),app.GetActiveStudyCase()
try:
 user=app.GetCurrentUser();name='VeraGrid Native ElmShnt 20261113';projects=user.GetContents('*.IntPrj');matches=[p for p in projects if p.loc_name==name]
 project=matches[0] if matches else user.AddCopy(next(p for p in projects if p.loc_name=='VeraGrid ElmLod Bench 20261110'),name)
 project.Activate();project.GetContents('*.IntCase',1)[0].Activate()
 shunts=app.GetCalcRelevantObjects('*.ElmShnt')
 if shunts:obj=shunts[0]
 else:
  load=app.GetCalcRelevantObjects('*.ElmLod')[0];obj=load.GetParent().CreateObject('ElmShnt','Native shunt');obj.bus1=load.bus1.GetParent().CreateObject('StaCubic','Shunt cubicle')
 for load in app.GetCalcRelevantObjects('*.ElmLod'):load.Delete()
 for event in app.GetFromStudyCase('IntEvt').GetContents():event.Delete()
 report['attributes']={}
 for f in dir(obj):
  if f.startswith('_') or not obj.HasAttribute(f):continue
  try:
   v=obj.GetAttribute(f)
   if isinstance(v,(int,float,str,list)) or v is None:report['attributes'][f]={'value':v,'description':obj.GetAttributeDescription(f),'unit':obj.GetAttributeUnit(f),'type':str(obj.GetAttributeType(f))}
  except Exception:pass
 report['project']=project.loc_name
except Exception as e:report.update(error=str(e),traceback=traceback.format_exc())
finally:
 if op:
  op.Activate()
  if oc:oc.Activate()
 (out/'discovery.json').write_text(json.dumps(report,indent=2));del app
