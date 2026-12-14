import csv
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
dll=os.add_dll_directory(str(root))
sys.path.insert(0,str(root/'Python/3.12'))
app=importlib.import_module('powerfactory').GetApplicationExt('PC')
previous=app.GetActiveProject(); previous_case=app.GetActiveStudyCase()
output=Path('output'); output.mkdir(exist_ok=True)
report={'cases':[]}
project=None
try:
 user=app.GetCurrentUser()
 source=next(x for x in user.GetContents('*.IntPrj') if x.loc_name=='VeraGrid Native ElmTr3 20261120')
 project=user.AddCopy(source,'VG ElmTr3 controller harvest 20261120'); project.Activate()
 tr=next(x for x in app.GetCalcRelevantObjects('*.ElmTr3'))
 hv=tr.bushv.GetParent(); mv=tr.busmv.GetParent(); lv=tr.buslv.GetParent()
 typ=tr.typ_id.GetParent().AddCopy(tr.typ_id,'VG ElmTr3 control type'); tr.typ_id=typ
 typ.n3tmn_h=-3; typ.n3tmx_h=3; typ.n3tp0_h=0; typ.du3tp_h=1.0
 typ.n3tmn_m=-3;typ.n3tmx_m=3;typ.n3tp0_m=0;typ.du3tp_m=1.0
 tr.n3tap_h=0;tr.n3tap_m=0;tr.n3tap_l=0
 signals=[('v_hv_pu',hv,'m:u'),('v_mv_pu',mv,'m:u'),('v_lv_pu',lv,'m:u'),('p_hv_mw',tr,'m:P:bushv'),('q_hv_mvar',tr,'m:Q:bushv'),('p_mv_mw',tr,'m:P:busmv'),('q_mv_mvar',tr,'m:Q:busmv'),('p_lv_mw',tr,'m:P:buslv'),('q_lv_mvar',tr,'m:Q:buslv')]
 definition_source=next(x for x in user.GetContents('*.IntFolder') if x.loc_name=='VeraGrid DGS Dynamic Export 20261109')
 definition=user.AddCopy(definition_source,'VG ElmTr3 control export profile 20261120')
 monitor=next(x for x in definition.GetContents('*.IntMon') if x.classnm=='ElmTr3')
 monitor.vars=list(dict.fromkeys(list(monitor.vars)+['e:iIntTapCtrl','e:Tctrl','e:ntrcn','e:ictrlside','e:usetp','e:usp_low','e:usp_up','e:n3tap_h','e:n3tap_m','e:n3tap_l']))
 exporter=app.GetFromStudyCase('ComExport');exporter.dgsVer='V7.00';exporter.dgsFormat='ASCII File';exporter.addoptions='/external';exporter.pPer=definition
 lf=app.GetFromStudyCase('ComLdf');lf.errlf=1e-8;lf.iopt_at=1
 inc=app.GetFromStudyCase('ComInc');inc.iopt_sim='rms';inc.iopt_net='sym';inc.tstart=0.;inc.dtgrd=.001
 sim=app.GetFromStudyCase('ComSim');sim.tstop=1.2
 result=app.GetFromStudyCase('ElmRes')
 events=app.GetFromStudyCase('IntEvt')
 for attr in ('ntrcn','ictrlside','usetp','usp_low','usp_up','iIntTapCtrl','Tctrl','n3tap_h','c:n3tap_h'):
  try: report[attr]=str(tr.GetAttribute(attr))
  except Exception as exc: report[attr]='ERROR '+str(exc)
 for label,ctrl_side,setpoint in [('hv_event',0,1.0),('mv_event',1,1.0)]:
  rec={'label':label,'side':ctrl_side,'setpoint':setpoint};report['cases'].append(rec)
  tr.n3tap_h=0;tr.n3tap_m=0;tr.n3tap_l=0;tr.ntrcn=0
  tr.ictrlside=ctrl_side;tr.usetp=setpoint;tr.usp_low=setpoint-.005;tr.usp_up=setpoint+.005
  try:tr.iIntTapCtrl=0;tr.Tctrl=.05;rec['integrated_attrs']=True
  except Exception as exc:rec['integrated_attrs']=str(exc)
  app.GetOutputWindow().Clear()
  rec['offtarget_lf_code']=lf.Execute()
  rec['initial']={name:str(obj.GetAttribute(field)) for name,obj,field in signals}
  tr.ntrcn=0
  exporter.fFile=str((output/(label+'.dgs')).resolve())
  rec['export_code']=exporter.Execute()
  rec['controlled_lf_code']=lf.Execute()
  rec['controlled_taps']={name:str(tr.GetAttribute(name)) for name in ('n3tap_h','n3tap_m','n3tap_l','c:n3tap_h','c:n3tap_m','c:n3tap_l')}
  tr.ntrcn=0;lf.Execute()
  for old in events.GetContents():old.Delete()
  for time,value in ((.1,1),(.3,0)):
   ev=events.CreateObject('EvtParam','Tap movement');ev.p_target=tr;ev.time=time;ev.variable='n3tap_h' if ctrl_side==0 else 'n3tap_m';ev.value=str(value)
  result.Clear()
  for name,obj,field in signals:result.AddVariable(obj,field)
  inc.p_resvar=result;rec['inc_code']=inc.Execute()
  if rec['inc_code']==0:
   rec['sim_code']=sim.Execute()
   if rec['sim_code']==0:
    app.ResLoadData(result)
    indices=[app.ResGetIndex(result,obj,field) for name,obj,field in signals]
    rec['indices']=indices;rec['samples']=app.ResGetValueCount(result,0)
    if min(indices)>=0:
     with (output/(label+'_tap_powerfactory.csv')).open('w',newline='') as stream:
      writer=csv.writer(stream);writer.writerow(['time_s']+[name for name,obj,field in signals])
      for index in range(rec['samples']):writer.writerow([app.ResGetData(result,index,-1)[1]]+[app.ResGetData(result,index,col)[1] for col in indices])
    app.ResReleaseData(result)
  rec['final_taps']={name:str(tr.GetAttribute(name)) for name in ('n3tap_h','n3tap_m','n3tap_l')}
  rec['messages']=app.GetOutputWindow().GetContent()[-25:]
except Exception as exc:
 report['error']=str(exc);report['traceback']=traceback.format_exc()
finally:
 if previous is not None:
  previous.Activate()
  if previous_case is not None:previous_case.Activate()
 if project is not None:project.Delete()
 if 'definition' in locals():definition.Delete()
 (output/'manifest.json').write_text(json.dumps(report,indent=2))
 del app;dll.close()
