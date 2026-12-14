import importlib,json,os,sys,traceback
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024');dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
app=importlib.import_module('powerfactory').GetApplicationExt('PC');previous=app.GetActiveProject();previous_case=app.GetActiveStudyCase()
output=Path('output');output.mkdir(exist_ok=True);report={};copy=None;definition=None
try:
 user=app.GetCurrentUser();source=next(x for x in user.GetContents('*.IntPrj') if x.loc_name=='VeraGrid Native HVDC_Offshore_Wind 20261')
 copy=user.AddCopy(source,'VG Valve station-control harvest 20261120');copy.Activate()
 case=next(x for x in copy.GetContents('*.IntCase',1) if x.loc_name=='01_Base_Case');case.Activate()
 valves=app.GetCalcRelevantObjects('*.ElmValve');controls=app.GetCalcRelevantObjects('*.ElmStactrl')
 report['counts']={'valves':len(valves),'station_controls':len(controls)}
 report['valves']=[];report['station_controls']=[]
 for device,fields,target in ((valves,('swtch','iblock','igate','iopt_apdiode','iopt_snubber','Ron','Uf','Goff','Cp','Gp','inom','outserv'),report['valves']),(controls,('i_ctrl','usetp','qsetp','pfsetp','i_droop','ddroop','Tctrl','TctrlShnt','outserv'),report['station_controls'])):
  for obj in device:
   row={'name':obj.loc_name}
   for field in fields:
    try:row[field]=str(obj.GetAttribute(field))
    except Exception as exc:row[field+'_error']=str(exc)
   target.append(row)
 lf=app.GetFromStudyCase('ComLdf');report['lf_code']=lf.Execute()
 definition_source=next(x for x in user.GetContents('*.IntFolder') if x.loc_name=='VeraGrid DGS Dynamic Export 20261109')
 definition=user.AddCopy(definition_source,'VG Valve station-control export profile 20261120')
 valve_monitor=definition.CreateObject('IntMon','Native valve data');valve_monitor.classnm='ElmValve';valve_monitor.vars=['e:loc_name','e:fold_id','e:for_name','e:outserv','e:swtch','e:iblock','e:igate','e:iopt_apdiode','e:iopt_snubber','e:Ron','e:Uf','e:Goff','e:Cp','e:Gp','e:inom']
 control_monitor=definition.CreateObject('IntMon','Native station control data');control_monitor.classnm='ElmStactrl';control_monitor.vars=['e:loc_name','e:fold_id','e:outserv','e:i_ctrl','e:psym:SIZEROW','e:psym:0','e:psym:1','e:psym:2','e:psym:3','e:usetp','e:qsetp','e:Tctrl','e:TctrlShnt']
 exporter=app.GetFromStudyCase('ComExport');exporter.dgsVer='V7.00';exporter.dgsFormat='ASCII File';exporter.addoptions='/external';exporter.pPer=definition;exporter.fFile=str((output/'offshore_valve_stactrl.dgs').resolve())
 report['export_code']=exporter.Execute();report['messages']=app.GetOutputWindow().GetContent()[-35:]
except Exception as exc:report['error']=str(exc);report['traceback']=traceback.format_exc()
finally:
 if previous is not None:
  previous.Activate()
  if previous_case is not None:previous_case.Activate()
 if copy is not None:copy.Delete()
 if definition is not None:definition.Delete()
 (output/'manifest.json').write_text(json.dumps(report,indent=2));del app;dll.close()
