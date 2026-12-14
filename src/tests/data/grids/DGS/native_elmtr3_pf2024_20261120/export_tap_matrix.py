"""Export native ElmTr3 fixed-tap DGS and MV-fault RMS trajectories."""
import csv
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any


def main() -> None:
    """Sweep one non-neutral tap on each native three-winding side.

    :return: None.
    """
    root: Path = Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
    dll: Any = os.add_dll_directory(str(root))
    sys.path.insert(0, str(root / 'Python/3.12'))
    app: Any = importlib.import_module('powerfactory').GetApplicationExt('PC')
    previous_project: Any = app.GetActiveProject()
    previous_case: Any = app.GetActiveStudyCase()
    output: Path = Path('output')
    output.mkdir(exist_ok=True)
    report: dict[str, Any] = dict(cases=list())
    project: Any = None
    try:
        user: Any = app.GetCurrentUser()
        source: Any = next(item for item in user.GetContents('*.IntPrj')
                           if item.loc_name == 'VeraGrid Native ElmTr3 20261120')
        project = user.AddCopy(source, 'VeraGrid ElmTr3 Tap Matrix 20261120')
        project.Activate()
        report['project_copy'] = project.loc_name
        transformer: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTr3'))
        original_type: Any = transformer.typ_id
        hv: Any = transformer.bushv.GetParent()
        mv: Any = transformer.busmv.GetParent()
        lv: Any = transformer.buslv.GetParent()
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
        definition: Any = next(item for item in user.GetContents('*.IntFolder')
                               if item.loc_name == 'VeraGrid DGS Dynamic Export 20261109')
        exporter: Any = app.GetFromStudyCase('ComExport')
        exporter.dgsVer = 'V7.00'
        exporter.dgsFormat = 'ASCII File'
        exporter.addoptions = '/external'
        exporter.pPer = definition
        for side in ('hv', 'mv', 'lv'):
            transformer.typ_id = original_type
            transformer.n3tap_h = 0
            transformer.n3tap_m = 0
            transformer.n3tap_l = 0
            modified_type: Any = original_type.GetParent().AddCopy(original_type, 'VeraGrid Tr3 ' + side + ' tap')
            transformer.typ_id = modified_type
            if side == 'hv':
                modified_type.n3tmn_h = -2
                modified_type.n3tmx_h = 2
                modified_type.n3tp0_h = 0
                modified_type.du3tp_h = 1.0
                transformer.n3tap_h = 1
            elif side == 'mv':
                modified_type.n3tmn_m = -2
                modified_type.n3tmx_m = 2
                modified_type.n3tp0_m = 0
                modified_type.du3tp_m = 1.0
                transformer.n3tap_m = 1
            else:
                modified_type.n3tmn_l = -2
                modified_type.n3tmx_l = 2
                modified_type.n3tp0_l = 0
                modified_type.du3tp_l = 1.0
                transformer.n3tap_l = 1
            record: dict[str, Any] = dict(side=side)
            report['cases'].append(record)
            app.GetOutputWindow().Clear()
            record['lf_code'] = load_flow.Execute()
            if record['lf_code'] == 0:
                record['initial'] = dict((label, str(target.GetAttribute(variable)))
                                         for label, target, variable in signals)
                exporter.fFile = str((output / ('tap_' + side + '.dgs')).resolve())
                record['export_code'] = exporter.Execute()
                for old_event in events.GetContents():
                    old_event.Delete()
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
                result.Clear()
                for label, target, variable in signals:
                    result.AddVariable(target, variable)
                initializer.p_resvar = result
                record['inc_code'] = initializer.Execute()
                if record['inc_code'] == 0:
                    record['sim_code'] = simulation.Execute()
                    if record['sim_code'] == 0:
                        app.ResLoadData(result)
                        indices: list[int] = list(app.ResGetIndex(result, target, variable)
                                                  for label, target, variable in signals)
                        count: int = app.ResGetValueCount(result, 0)
                        record['indices'] = indices
                        record['samples'] = count
                        if min(indices) >= 0:
                            with (output / ('tap_' + side + '_fault_powerfactory.csv')).open('w', newline='') as stream:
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
                else:
                    record['sim_code'] = None
            else:
                record['export_code'] = None
                record['inc_code'] = None
                record['sim_code'] = None
            record['messages'] = app.GetOutputWindow().GetContent()[-30:]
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
        (output / 'tap_manifest.json').write_text(json.dumps(report, indent=2))
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
