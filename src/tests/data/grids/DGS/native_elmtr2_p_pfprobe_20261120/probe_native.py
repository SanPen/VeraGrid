import importlib,json,os,sys,traceback
from pathlib import Path
root=Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024');dll=os.add_dll_directory(str(root));sys.path.insert(0,str(root/'Python/3.12'))
app=importlib.import_module('powerfactory').GetApplicationExt('PC')
previous=app.GetActiveProject();previous_case=app.GetActiveStudyCase();output=Path('output');output.mkdir(exist_ok=True)
report={'cases':[]};project=None;definition=None
try:
 user=app.GetCurrentUser();source=next(x for x in user.GetContents('*.IntPrj') if x.loc_name=='VeraGrid DGS Fixtures nine_bus 20261109')
 project=user.AddCopy(source,'VG ElmTr2 P PF only 20261120');project.Activate()
 study=next(x for x in project.GetContents('*.IntCase',1) if x.loc_name=='01- Load Flow');study.Activate()
 original=next(x for x in app.GetCalcRelevantObjects('*.ElmTr2') if x.loc_name=='T1')
 original.ntrcn=0;original.iIntTapCtrl=0
 bus_hv=next(x for x in app.GetCalcRelevantObjects('*.ElmTerm') if x.loc_name=='Bus 4')
 bus_lv=next(x for x in app.GetCalcRelevantObjects('*.ElmTerm') if x.loc_name=='Bus 5')
 tr=original.GetParent().AddCopy(original,'P phase shifter probe')
 cubic_hv=bus_hv.CreateObject('StaCubic','P probe HV');cubic_lv=bus_lv.CreateObject('StaCubic','P probe LV')
 tr.bushv=cubic_hv;tr.buslv=cubic_lv;cubic_hv.obj_id=tr;cubic_lv.obj_id=tr
 typ=original.typ_id.GetParent().AddCopy(original.typ_id,'VG P phase tap probe')
 typ.utrn_h=float(bus_hv.uknom);typ.utrn_l=float(bus_lv.uknom);typ.tr2cn_h='YN';typ.tr2cn_l='YN';typ.nt2ag=0
 typ.itapch=1;typ.tap_side=0;typ.ntpmn=-3;typ.ntpmx=3;typ.nntap0=0;tr.typ_id=typ
 tr.iIntTapCtrl=1;tr.Tctrl=.05;tr.imldc='P';tr.Kpctrl=.01
 definition_source=next(x for x in user.GetContents('*.IntFolder') if x.loc_name=='VeraGrid DGS Dynamic Export 20261109')
 definition=user.AddCopy(definition_source,'VG ElmTr2 P probe profile')
 monitor=next(x for x in definition.GetContents('*.IntMon') if x.classnm=='ElmTr2')
 monitor.vars=list(dict.fromkeys(list(monitor.vars)+['e:psetp','e:psp_low','e:psp_up','e:imldc','e:iIntTapCtrl','e:Tctrl','e:Kpctrl','e:i_rem','e:p_cub','e:ntrcn','e:nntap']))
 lf=app.GetFromStudyCase('ComLdf');lf.errlf=1e-8;lf.iopt_at=1
 exporter=app.GetFromStudyCase('ComExport');exporter.dgsVer='V7.00';exporter.dgsFormat='ASCII File';exporter.addoptions='/external';exporter.pPer=definition
 variants=[('magnitude_local',1.,90.,0.,0),('phase_local',0.,0.,5.,0),('mixed_local',1.,0.,5.,0),('phase_remote',0.,0.,5.,1)]
 for label,dutap,phitr,dphitap,remote in variants:
  rec={'label':label,'dutap':dutap,'phitr':phitr,'dphitap':dphitap,'remote':remote};report['cases'].append(rec)
  tr.ntrcn=0;tr.nntap=0;typ.dutap=dutap;typ.phitr=phitr;typ.dphitap=dphitap
  tr.i_rem=remote
  if remote:tr.p_cub=tr.bushv
  app.GetOutputWindow().Clear()
  rec['initial_lf_code']=lf.Execute()
  if rec['initial_lf_code']==0:
   rec['sweep']=[]
   for pos in (-2,-1,0,1,2):
    tr.nntap=pos;code=lf.Execute();rec['sweep'].append({'tap':pos,'lf_code':code,'p_mw':str(tr.GetAttribute('m:P:bushv'))})
   tr.nntap=0;lf.Execute()
   p0=float(rec['sweep'][2]['p_mw']);p1=float(rec['sweep'][3]['p_mw']);delta=abs(p1-p0)
   tr.psetp=p1;tr.psp_low=p1-.2*delta;tr.psp_up=p1+.2*delta;tr.ntrcn=1
   rec['target_p_mw']=p1;rec['initial_p_mw']=p0
   rec['controlled_lf_code']=lf.Execute()
   rec['solved_tap']=str(tr.GetAttribute('c:nntap'));rec['stored_tap']=str(tr.nntap)
   rec['controlled_p_mw']=str(tr.GetAttribute('m:P:bushv'))
   rec['control_messages']=app.GetOutputWindow().GetContent()[-30:]
   exporter.fFile=str((output/(label+'.dgs')).resolve());rec['export_code']=exporter.Execute()
except Exception as exc:report['error']=str(exc);report['traceback']=traceback.format_exc()
finally:
 if previous is not None:
  previous.Activate()
  if previous_case is not None:previous_case.Activate()
 if project is not None:project.Delete()
 if definition is not None:definition.Delete()
 (output/'manifest.json').write_text(json.dumps(report,indent=2));del app;dll.close()
