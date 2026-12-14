import csv
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
app=importlib.import_module('powerfactory').GetApplicationExt('PC')
previous=app.GetActiveProject();previous_case=app.GetActiveStudyCase()
output=Path('output');output.mkdir(exist_ok=True)
report={};copy=None
try:
 user=app.GetCurrentUser()
 source=next(x for x in user.GetContents('*.IntPrj') if x.loc_name=='VeraGrid Native HVDC_Offshore_Wind 20261')
 copy=user.AddCopy(source,'VG Offshore gap harvest 20261120');copy.Activate()
 cases=copy.GetContents('*.IntCase',1)
 study=next((x for x in cases if x.loc_name=='01_Base_Case'),cases[0]);study.Activate()
 tr3=app.GetCalcRelevantObjects('*.ElmTr3');vsc=app.GetCalcRelevantObjects('*.ElmVsc');tr2=app.GetCalcRelevantObjects('*.ElmTr2')
 report['counts']={'tr3':len(tr3),'vsc':len(vsc),'tr2':len(tr2)}
 report['names']={'tr3':[x.loc_name for x in tr3],'vsc':[x.loc_name for x in vsc]}
 definition=next(x for x in user.GetContents('*.IntFolder') if x.loc_name=='VeraGrid DGS Dynamic Export 20261109')
 exporter=app.GetFromStudyCase('ComExport');exporter.dgsVer='V7.00';exporter.dgsFormat='ASCII File';exporter.addoptions='/external';exporter.pPer=definition;exporter.fFile=str((output/'offshore_base.dgs').resolve())
 report['export_code']=exporter.Execute()
 lf=app.GetFromStudyCase('ComLdf');lf.errlf=1e-8;report['lf_code']=lf.Execute()
 signals=[]
 for index,tr in enumerate(tr3):
  for side,attr,field in [('hv','bushv','m:P:bushv'),('mv','busmv','m:P:busmv'),('lv','buslv','m:P:buslv')]:
   try:
    bus=tr.GetAttribute(attr).GetParent()
    signals.append((f'tr3_{index}_{side}_v_pu',bus,'m:u'))
    signals.append((f'tr3_{index}_{side}_p_mw',tr,field))
    signals.append((f'tr3_{index}_{side}_q_mvar',tr,field.replace('m:P:','m:Q:')))
   except Exception as exc:report[f'tr3_{index}_{side}_error']=str(exc)
 report['signals']=[name for name,obj,field in signals]
 report['initial']={name:str(obj.GetAttribute(field)) for name,obj,field in signals if obj is not None}
 inc=app.GetFromStudyCase('ComInc');inc.iopt_sim='rms';inc.iopt_net='sym';inc.tstart=0.;inc.dtgrd=.001
 sim=app.GetFromStudyCase('ComSim');sim.tstop=.5
 result=app.GetFromStudyCase('ElmRes');result.Clear()
 for name,obj,field in signals:
  try:result.AddVariable(obj,field)
  except Exception as exc:report.setdefault('signal_errors',[]).append([name,str(exc)])
 inc.p_resvar=result;report['inc_code']=inc.Execute()
 if report['inc_code']==0:
  report['sim_code']=sim.Execute()
  if report['sim_code']==0:
   app.ResLoadData(result);indices=[app.ResGetIndex(result,obj,field) for name,obj,field in signals]
   report['indices']=indices;count=app.ResGetValueCount(result,0);report['samples']=count
   selected=[(name,index) for (name,obj,field),index in zip(signals,indices) if index>=0]
   with (output/'offshore_base_powerfactory.csv').open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['time_s']+[name for name,index in selected])
    for row in range(count):writer.writerow([app.ResGetData(result,row,-1)[1]]+[app.ResGetData(result,row,index)[1] for name,index in selected])
   app.ResReleaseData(result)
 report['messages']=app.GetOutputWindow().GetContent()[-40:]
except Exception as exc:
 report['error']=str(exc);report['traceback']=traceback.format_exc()
finally:
 if previous is not None:
  previous.Activate()
  if previous_case is not None:previous_case.Activate()
 if copy is not None:copy.Delete()
 (output/'manifest.json').write_text(json.dumps(report,indent=2))
 del app;dll.close()
