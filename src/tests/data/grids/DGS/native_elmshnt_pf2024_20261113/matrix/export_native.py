import os,sys,json,traceback,hashlib,itertools
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024');dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
import powerfactory
out=Path('output');out.mkdir(exist_ok=True);report={'files':[],'rejected':[],'powerfactory_version':'24.0.2.0'};app=powerfactory.GetApplicationExt('PC');op,oc=app.GetActiveProject(),app.GetActiveStudyCase()
try:
 user=app.GetCurrentUser();project=next(p for p in user.GetContents('*.IntPrj') if p.loc_name=='VeraGrid Native ElmShnt 20261113');project.Activate();project.GetContents('*.IntCase',1)[0].Activate()
 baseline=app.GetCalcRelevantObjects('*.ElmShnt')[0];baseline.outserv=1;bus=baseline.bus1.GetParent()
 foldername='VeraGrid ElmShnt Export 20261113';matches=[f for f in user.GetContents('*.IntFolder') if f.loc_name==foldername]
 definition=matches[0] if matches else user.AddCopy(next(f for f in user.GetContents('*.IntFolder') if f.loc_name=='VeraGrid ElmLod Export 20261110'),foldername)
 fields=['loc_name','fold_id','bus1','outserv','shtype','ushnm','systp','ctech','phtech','nshph','ilcph','rrea','xrea','ccap','c1','c2','rpara','gparac','bcap','qtotn','qcapn','qrean','fres','nres','pgrad','ncapa','ncapx','i_cont','iswitch','iIntTapCtrl','Tctrl','Kctrl','usetp_mn','usetp_mx','qsetp_mn','qsetp_mx','uset_mode','itrmt','iFit','iHyster','iLimb','iResFlux','iInterPol','iFinalSlope','psi0','xmair','xreapu','cknee','ksat','satvol','satcue','satcur','satflux','smoothfac','Lwidth','PsiresA','PsiresB','PsiresC','ignd','cgnd','iintgnd','iZeConfig','Re','Xe','B0toB1','G0toG1','R0toR1','X0toX1']
 fields=[f for f in fields if baseline.HasAttribute(f)];report['exported_fields']=fields
 monitors=[m for m in definition.GetContents('*.IntMon') if m.classnm=='ElmShnt'];mon=monitors[0] if monitors else definition.CreateObject('IntMon','ElmShnt');mon.classnm='ElmShnt';mon.iopt_all=1;mon.vars=['e:'+f for f in fields]
 report['descriptions']={f:{'description':baseline.GetAttributeDescription(f),'unit':baseline.GetAttributeUnit(f)} for f in fields}
 configs=[];seen=set()
 def add(changes,group):
  row={'shtype':0,'ctech':1,'nshph':3,'ncapa':1,'ncapx':3,'i_cont':0,'iswitch':0,'iIntTapCtrl':0,'itrmt':0,'ignd':0,'cgnd':0,'iintgnd':0,'iZeConfig':0};row.update(changes);key=tuple(sorted(row.items()))
  if key not in seen:seen.add(key);configs.append((row,group))
 for topo,conn in itertools.product(range(5),range(3)):add({'shtype':topo,'ctech':conn},'topology_connection')
 for topo in range(5):
  for field,values in [('ncapa',[0,1,2,3]),('i_cont',[0,1]),('iswitch',[0,1]),('iIntTapCtrl',[0,1])]:
   for v in values:add({'shtype':topo,field:v},field)
 for field,values in [('itrmt',range(4)),('iFit',range(3)),('iHyster',[0,1]),('iLimb',[3,5]),('iResFlux',[0,1]),('iInterPol',[0,1]),('iFinalSlope',[0,1])]:
  for v in values:add({'shtype':1,field:v},field)
 for v in [0,1,2]:add({'ctech':2,'ignd':v},'grounding')
 for v in [0,1]:add({'ctech':2,'cgnd':v,'Re':1.,'Xe':1.},'star_point_connection')
 report['planned_cases']=len(configs)
 for i,(settings,group) in enumerate(configs):
  label=f'shnt_{i:03d}_type{settings["shtype"]}';r={'file':label+'.dgs','requested':settings,'group':group};obj=None
  try:
   obj=baseline.GetParent().AddCopy(baseline,'Contract shunt');obj.bus1=bus.CreateObject('StaCubic',label);obj.outserv=0
   for f,v in [('ushnm',bus.uknom),('rrea',.1),('xrea',100.),('ccap',1.),('c1',.5),('c2',1.),('rpara',1000.)]:obj.SetAttribute(f,v)
   for f,v in settings.items():
    obj.SetAttribute(f,v)
    if abs(obj.GetAttribute(f)-v)>1e-5:raise ValueError(f'Selector coerced {f}: requested {v}, actual {obj.GetAttribute(f)}')
   r['settings']={f:obj.GetAttribute(f) for f in fields if f not in ['fold_id','bus1']}
   app.GetOutputWindow().Clear();r['native_load_flow_code']=app.GetFromStudyCase('ComLdf').Execute();inc=app.GetFromStudyCase('ComInc');inc.iopt_sim='rms';inc.tstart=0.;inc.dtgrd=.001;r['native_initialization_code']=inc.Execute() if r['native_load_flow_code']==0 else None;r['native_messages']=app.GetOutputWindow().GetContent()
   if r['native_load_flow_code']!=0 or r['native_initialization_code']!=0 or any('err ' in x.lower() for x in r['native_messages']):raise RuntimeError('Native calculation failed')
   cmd=app.GetFromStudyCase('ComExport');cmd.dgsVer='V7.00';cmd.dgsFormat='ASCII File';cmd.pPer=definition;cmd.addoptions='/external';cmd.fFile=str((out/r['file']).resolve());app.GetOutputWindow().Clear();r['export_code']=cmd.Execute();r['export_messages']=app.GetOutputWindow().GetContent()
   if r['export_code']!=0:raise RuntimeError('Native export failed')
   r['sha256']=hashlib.sha256((out/r['file']).read_bytes()).hexdigest();report['files'].append(r)
  except Exception as e:r.update(error=str(e),traceback=traceback.format_exc());report['rejected'].append(r)
  finally:
   if obj:
    cub=obj.bus1;obj.Delete();cub.Delete()
  (out/'manifest.json').write_text(json.dumps(report,indent=2))
except Exception as e:report.update(error=str(e),traceback=traceback.format_exc())
finally:
 if op:
  op.Activate()
  if oc:oc.Activate()
 (out/'manifest.json').write_text(json.dumps(report,indent=2));del app
