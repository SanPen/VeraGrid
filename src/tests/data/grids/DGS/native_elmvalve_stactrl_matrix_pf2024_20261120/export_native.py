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
previous=app.GetActiveProject();previous_case=app.GetActiveStudyCase()
output=Path('output');output.mkdir(exist_ok=True)
report={'cases':[]};project=None;definition=None
try:
 user=app.GetCurrentUser()
 source=next(x for x in user.GetContents('*.IntPrj') if x.loc_name=='VeraGrid Native HVDC_Offshore_Wind 20261')
 project=user.AddCopy(source,'VG Valve station control matrix 20261120');project.Activate()
 case=next(x for x in project.GetContents('*.IntCase',1) if x.loc_name=='01_Base_Case');case.Activate()
 valve=next(x for x in app.GetCalcRelevantObjects('*.ElmValve') if x.loc_name=='DCp Valve')
 control=next(x for x in app.GetCalcRelevantObjects('*.ElmStactrl') if x.loc_name=='A1')
 report['baseline']={'valve':{k:str(valve.GetAttribute(k)) for k in ('swtch','iblock','igate','iopt_apdiode','iopt_snubber','Ron','Uf','Goff','Cp','Gp','inom')},'control':{k:str(control.GetAttribute(k)) for k in ('i_ctrl','usetp','qsetp','pfsetp','Tctrl')}}
 definition_source=next(x for x in user.GetContents('*.IntFolder') if x.loc_name=='VeraGrid DGS Dynamic Export 20261109')
 definition=user.AddCopy(definition_source,'VG Valve control matrix export 20261120')
 valve_monitor=definition.CreateObject('IntMon','Valve option matrix');valve_monitor.classnm='ElmValve';valve_monitor.vars=['e:loc_name','e:fold_id','e:for_name','e:outserv','e:swtch','e:iblock','e:igate','e:iopt_apdiode','e:iopt_snubber','e:Ron','e:Uf','e:Goff','e:Cp','e:Gp','e:inom']
 control_monitor=definition.CreateObject('IntMon','Station control matrix');control_monitor.classnm='ElmStactrl';control_monitor.vars=['e:loc_name','e:fold_id','e:outserv','e:i_ctrl','e:psym:SIZEROW','e:psym:0','e:psym:1','e:psym:2','e:psym:3','e:usetp','e:qsetp','e:pfsetp','e:Tctrl']
 exporter=app.GetFromStudyCase('ComExport');exporter.dgsVer='V7.00';exporter.dgsFormat='ASCII File';exporter.addoptions='/external';exporter.pPer=definition
 lf=app.GetFromStudyCase('ComLdf');lf.errlf=1e-8
 variants=[('baseline',None,None),('valve_unblocked','iblock',0),('valve_gated','igate',1),('valve_diode','iopt_apdiode',1),('valve_no_snubber','iopt_snubber',0),('station_voltage','i_ctrl',0),('station_reactive','i_ctrl',1)]
 for name,field,value in variants:
  for key,old in report['baseline']['valve'].items():valve.SetAttribute(key,float(old) if key in ('Ron','Uf','Goff','Cp','Gp','inom') else int(old))
  for key,old in report['baseline']['control'].items():control.SetAttribute(key,float(old) if key in ('usetp','qsetp','pfsetp','Tctrl') else int(old))
  rec={'label':name};report['cases'].append(rec)
  if field is not None:
   try:
    (valve if name.startswith('valve') else control).SetAttribute(field,value)
    rec['selection_accepted']=True
   except Exception as exc:rec['selection_accepted']=False;rec['selection_error']=str(exc)
  rec['valve']={key:str(valve.GetAttribute(key)) for key in ('swtch','iblock','igate','iopt_apdiode','iopt_snubber','Cp')}
  rec['control']={key:str(control.GetAttribute(key)) for key in ('i_ctrl','usetp','qsetp','pfsetp')}
  app.GetOutputWindow().Clear();rec['lf_code']=lf.Execute()
  exporter.fFile=str((output/(name+'.dgs')).resolve());rec['export_code']=exporter.Execute()
  rec['messages']=app.GetOutputWindow().GetContent()[-25:]
except Exception as exc:report['error']=str(exc);report['traceback']=traceback.format_exc()
finally:
 if previous is not None:
  previous.Activate()
  if previous_case is not None:previous_case.Activate()
 if project is not None:project.Delete()
 if definition is not None:definition.Delete()
 (output/'manifest.json').write_text(json.dumps(report,indent=2));del app;dll.close()
