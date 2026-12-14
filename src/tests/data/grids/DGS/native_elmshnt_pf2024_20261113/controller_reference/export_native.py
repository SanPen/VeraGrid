"""Native ElmShnt controller baseline and fault references on a copied fixture."""
import csv
import hashlib
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any


def main() -> None:
    """Preserve exact controller settings, exports and native time traces.

    :return: None.
    """
    root: Path = Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
    dll: Any = os.add_dll_directory(str(root))
    sys.path.insert(0, str(root / 'Python/3.12'))
    module: Any = importlib.import_module('powerfactory')
    app: Any = module.GetApplicationExt('PC')
    previous_project: Any = app.GetActiveProject()
    previous_case: Any = app.GetActiveStudyCase()
    output: Path = Path('output')
    output.mkdir(exist_ok=True)
    report: dict[str, Any] = dict(files=list(), step_s=.001, duration_s=1.2)
    try:
        user: Any = app.GetCurrentUser()
        source: Any = next(p for p in user.GetContents('*.IntPrj') if p.loc_name == 'VeraGrid Native ElmShnt 20261113')
        project: Any = user.AddCopy(source, 'VeraGrid Shunt Controller Validation 20261113')
        project.Activate()
        project.GetContents('*.IntCase', 1)[0].Activate()
        baseline: Any = app.GetCalcRelevantObjects('*.ElmShnt')[0]
        baseline.outserv = 1
        bus: Any = baseline.bus1.GetParent()
        definition: Any = next(f for f in user.GetContents('*.IntFolder') if f.loc_name == 'VeraGrid ElmShnt Export 20261113')
        monitor: Any = next(m for m in definition.GetContents('*.IntMon') if m.classnm == 'ElmShnt')
        fields: tuple[str, ...] = ('imldc','iIntTapCtrl','Tctrl','Kctrl','uset_mode','i_rem','p_rem','p_cub','qsetp_mn','qsetp_mx','iQorient','pfsetp_mn','pfsetp_mx','pf_recap_mn','pf_recap_mx')
        monitor.vars = list(dict.fromkeys(list(monitor.vars) + list('e:' + f for f in fields if baseline.HasAttribute(f))))
        for label, enabled, switchable, continuous, reactor, remote, reset, delay, sensitivity in (
            ('voltage_discrete',1,1,0,False,False,False,.05,.1),
            ('voltage_disabled',0,1,0,False,False,False,.05,.1),
            ('voltage_locked',1,0,0,False,False,False,.05,.1),
            ('voltage_continuous',1,1,1,False,False,False,.05,.1),
            ('voltage_reactor',1,1,0,True,False,False,.05,.1),
            ('voltage_remote',1,1,0,False,True,False,.05,.1),
            ('voltage_reset',1,1,0,False,False,True,.05,.1),
            ('voltage_fast',1,1,0,False,False,False,.02,.1),
            ('voltage_sensitivity',1,1,0,False,False,False,.05,.5)):

            obj: Any = baseline.GetParent().AddCopy(baseline, 'Controlled shunt')
            cubic: Any = bus.CreateObject('StaCubic', 'Controlled shunt cubicle')
            obj.bus1 = cubic
            obj.outserv = 0
            obj.shtype = 2
            obj.ushnm = bus.uknom
            obj.ctech = 1
            obj.ncapx = 3
            obj.ncapa = 1
            obj.qcapn = 1.
            obj.i_cont = continuous
            obj.iswitch = switchable
            obj.iIntTapCtrl = enabled
            obj.imldc = 'V'
            obj.Tctrl = delay
            obj.Kctrl = sensitivity
            if reactor:
                obj.shtype = 1
                obj.qrean = 1.
            else:
                pass
            if remote:
                obj.i_rem = 1
                obj.p_rem = next(terminal for terminal in app.GetCalcRelevantObjects('*.ElmTerm') if terminal != bus)
            else:
                obj.i_rem = 0
            obj.usetp_mn = .969
            obj.usetp_mx = .971
            fault_events: tuple = ((.1,0),(.12,4),(.2,0),(.5,4)) if reset else ((.1,0),(.5,4))
            row: dict[str, Any] = dict(label=label, runs=list(), fault_events=fault_events, reactor=reactor)
            report['files'].append(row)
            for disturbed in (False, True):
                events: Any = app.GetFromStudyCase('IntEvt')
                for old in events.GetContents():
                    old.Delete()
                if disturbed:
                    for instant, code in fault_events:
                        event: Any = events.CreateObject('EvtShc', 'Controller voltage disturbance')
                        event.p_target = bus
                        event.time = instant
                        event.i_shc = code
                        event.R_f = 0.
                        event.X_f = 200.
                else:
                    pass
                result: Any = app.GetFromStudyCase('ElmRes')
                result.Clear()
                signals: tuple = (('p_mw_consumed',obj,'m:P:bus1'),('q_mvar_consumed',obj,'m:Q:bus1'),('voltage_pu',bus,'m:u'))
                for signal, target, variable in signals:
                    result.AddVariable(target, variable)
                run: dict[str, Any] = dict(disturbed=disturbed)
                row['runs'].append(run)
                app.GetOutputWindow().Clear()
                load_flow: Any = app.GetFromStudyCase('ComLdf')
                load_flow.iopt_net = 0
                load_flow.errlf = 1e-8
                run['lf_code'] = load_flow.Execute()
                inc: Any = app.GetFromStudyCase('ComInc')
                inc.iopt_sim = 'rms'
                inc.iopt_net = 'sym'
                inc.tstart = 0.
                inc.dtgrd = .001
                inc.p_resvar = result
                run['inc_code'] = inc.Execute() if run['lf_code'] == 0 else None
                if not disturbed:
                    row['settings'] = dict((field,obj.GetAttribute(field)) for field in ('ncapa','ncapx','i_cont','iswitch','iIntTapCtrl','imldc','Tctrl','Kctrl','usetp_mn','usetp_mx','qcapn','ushnm'))
                    command: Any = app.GetFromStudyCase('ComExport')
                    command.dgsVer = 'V7.00'
                    command.dgsFormat = 'ASCII File'
                    command.pPer = definition
                    command.addoptions = '/external'
                    command.fFile = str((output / (label + '.dgs')).resolve())
                    row['export_code'] = command.Execute()
                    row['sha256'] = hashlib.sha256((output / (label + '.dgs')).read_bytes()).hexdigest()
                    controller: Any = obj.c_pctrl
                    row['controller_type'] = controller.GetClassName() if controller else None
                    row['controller_members'] = list(dir(controller)) if controller else list()
                else:
                    pass
                if run['inc_code'] == 0:
                    simulation: Any = app.GetFromStudyCase('ComSim')
                    simulation.tstop = 1.2
                    run['sim_code'] = simulation.Execute()
                    if run['sim_code'] == 0:
                        app.ResLoadData(result)
                        indices: list[int] = list(app.ResGetIndex(result,target,variable) for signal,target,variable in signals)
                        filename: str = label + ('_fault' if disturbed else '_baseline') + '.csv'
                        count: int = app.ResGetValueCount(result,0)
                        with (output / filename).open('w',newline='') as stream:
                            writer: Any = csv.writer(stream)
                            writer.writerow(('time_s','p_mw_consumed','q_mvar_consumed','voltage_pu'))
                            for index in range(count):
                                writer.writerow((app.ResGetData(result,index,-1)[1],app.ResGetData(result,index,indices[0])[1],app.ResGetData(result,index,indices[1])[1],app.ResGetData(result,index,indices[2])[1]))
                        run['trace'] = filename
                        run['samples'] = count
                        run['final_ncapa'] = obj.ncapa
                        app.ResReleaseData(result)
                    else:
                        pass
                else:
                    pass
                run['messages'] = app.GetOutputWindow().GetContent()
            obj.Delete()
            cubic.Delete()
            (output / 'manifest.json').write_text(json.dumps(report,indent=2))
    except Exception as error:
        report['error'] = str(error)
        report['traceback'] = traceback.format_exc()
    finally:
        if previous_project:
            previous_project.Activate()
            if previous_case:
                previous_case.Activate()
            else:
                pass
        else:
            pass
        (output / 'manifest.json').write_text(json.dumps(report,indent=2))
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
