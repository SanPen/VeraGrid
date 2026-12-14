"""Export PowerFactory ElmTr3 load flow and RMS reference trajectories."""
import csv
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any


def main() -> None:
    """Run baseline and MV fault on a private copy of the imported DGS project.

    :return: None.
    """
    root: Path = Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
    dll: Any = os.add_dll_directory(str(root))
    sys.path.insert(0, str(root / 'Python/3.12'))
    powerfactory: Any = importlib.import_module('powerfactory')
    app: Any = powerfactory.GetApplicationExt('PC')
    previous_project: Any = app.GetActiveProject()
    previous_case: Any = app.GetActiveStudyCase()
    output: Path = Path('output')
    output.mkdir(exist_ok=True)
    report: dict[str, Any] = dict(runs=list())
    project: Any = None
    try:
        user: Any = app.GetCurrentUser()
        source: Any = next(item for item in user.GetContents('*.IntPrj')
                           if item.loc_name == 'VeraGrid Native ElmTr3 20261120')
        project = user.AddCopy(source, 'VeraGrid ElmTr3 Validation 20261120')
        project.Activate()
        study_case: Any = app.GetActiveStudyCase()
        if study_case is None:
            study_case = next(item for item in project.GetContents('*.IntCase', 1))
            study_case.Activate()
        else:
            pass
        report['project_copy'] = project.loc_name
        transformer: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTr3')
                                if item.loc_name == '3-Winding Transformer')
        hv: Any = transformer.bushv.GetParent()
        mv: Any = transformer.busmv.GetParent()
        lv: Any = transformer.buslv.GetParent()
        report['buses'] = dict(hv=hv.loc_name, mv=mv.loc_name, lv=lv.loc_name)
        signals: tuple[tuple[str, Any, str], ...] = (
            ('v_hv_pu', hv, 'm:u'), ('v_mv_pu', mv, 'm:u'), ('v_lv_pu', lv, 'm:u'),
            ('p_hv_mw', transformer, 'm:P:bushv'), ('q_hv_mvar', transformer, 'm:Q:bushv'),
            ('p_mv_mw', transformer, 'm:P:busmv'), ('q_mv_mvar', transformer, 'm:Q:busmv'),
            ('p_lv_mw', transformer, 'm:P:buslv'), ('q_lv_mvar', transformer, 'm:Q:buslv'))
        load_flow: Any = app.GetFromStudyCase('ComLdf')
        load_flow.errlf = 1e-8
        initializer: Any = app.GetFromStudyCase('ComInc')
        initializer.iopt_sim = 'rms'
        initializer.iopt_net = 'sym'
        initializer.tstart = 0.0
        initializer.dtgrd = .001
        simulation: Any = app.GetFromStudyCase('ComSim')
        simulation.tstop = .5
        events: Any = app.GetFromStudyCase('IntEvt')
        result: Any = app.GetFromStudyCase('ElmRes')
        for disturbed in (False, True):
            for old_event in events.GetContents():
                old_event.Delete()
            if disturbed:
                for instant, kind in ((.1, 0), (.3, 4)):
                    event: Any = events.CreateObject('EvtShc', 'MV comparison fault')
                    event.p_target = mv
                    event.time = instant
                    event.i_shc = kind
                    if kind == 0:
                        event.R_f = 0.0
                        event.X_f = 100.0
                    else:
                        pass
            else:
                pass
            result.Clear()
            for label, target, variable in signals:
                result.AddVariable(target, variable)
            initializer.p_resvar = result
            app.GetOutputWindow().Clear()
            run: dict[str, Any] = dict(disturbed=disturbed)
            report['runs'].append(run)
            run['lf_code'] = load_flow.Execute()
            if run['lf_code'] == 0:
                run['initial'] = dict((label, str(target.GetAttribute(variable)))
                                      for label, target, variable in signals)
                run['inc_code'] = initializer.Execute()
            else:
                run['inc_code'] = None
            if run['inc_code'] == 0:
                run['sim_code'] = simulation.Execute()
            else:
                run['sim_code'] = None
            if run['sim_code'] == 0:
                app.ResLoadData(result)
                indices: list[int] = list(app.ResGetIndex(result, target, variable)
                                          for label, target, variable in signals)
                run['indices'] = indices
                count: int = app.ResGetValueCount(result, 0)
                run['samples'] = count
                if min(indices) >= 0:
                    filename: str = 'elmtr3_fault_powerfactory.csv' if disturbed else 'elmtr3_baseline_powerfactory.csv'
                    with (output / filename).open('w', newline='') as stream:
                        writer: Any = csv.writer(stream)
                        writer.writerow(('time_s',) + tuple(label for label, target, variable in signals))
                        for index in range(count):
                            row: list[float] = [app.ResGetData(result, index, -1)[1]]
                            for signal_index in indices:
                                row.append(app.ResGetData(result, index, signal_index)[1])
                            writer.writerow(row)
                else:
                    pass
                app.ResReleaseData(result)
            else:
                pass
            run['messages'] = app.GetOutputWindow().GetContent()[-45:]
    except Exception as error:
        report['error'] = str(error)
        report['traceback'] = traceback.format_exc()
    finally:
        if previous_project is not None:
            previous_project.Activate()
            if previous_case is not None:
                previous_case.Activate()
            else:
                pass
        else:
            pass
        if project is not None:
            project.Delete()
        else:
            pass
        (output / 'manifest.json').write_text(json.dumps(report, indent=2))
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
