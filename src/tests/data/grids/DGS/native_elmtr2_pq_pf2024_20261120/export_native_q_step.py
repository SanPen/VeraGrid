"""Probe native PowerFactory P/Q tap controls in an isolated nine-bus copy."""
import csv
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any


def main() -> None:
    """Export native P/Q DGS variants and report load-flow behavior.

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
    report: dict[str, Any] = dict(cases=list())
    try:
        user: Any = app.GetCurrentUser()
        source: Any = next(item for item in user.GetContents('*.IntPrj')
                           if item.loc_name == 'VeraGrid DGS Fixtures nine_bus 20261109')
        project: Any = user.AddCopy(source, 'VeraGrid ElmTr2 PQ Validation 20261120')
        project.Activate()
        study_case: Any = next(item for item in project.GetContents('*.IntCase', 1)
                               if item.loc_name == '01- Load Flow')
        study_case.Activate()
        transformer: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTr2')
                                if item.loc_name == 'T1')
        transformer_type: Any = transformer.typ_id.GetParent().AddCopy(transformer.typ_id,
                                                                        'VeraGrid PQ tap type')
        transformer.typ_id = transformer_type
        transformer_type.itapch = 1
        transformer_type.tap_side = 0
        transformer_type.ntpmn = -3
        transformer_type.ntpmx = 3
        transformer_type.nntap0 = 0
        transformer.nntap = 0
        transformer.iIntTapCtrl = 1
        transformer.Tctrl = .05
        definition_source: Any = next(item for item in user.GetContents('*.IntFolder')
                                      if item.loc_name == 'VeraGrid DGS Dynamic Export 20261109')
        definition: Any = user.AddCopy(definition_source, 'VeraGrid ElmTr2 PQ Export 20261120')
        monitor: Any = next(item for item in definition.GetContents('*.IntMon')
                            if item.classnm == 'ElmTr2')
        monitor.vars = list(dict.fromkeys(list(monitor.vars) + list((
            'e:psetp', 'e:psp_low', 'e:psp_up', 'e:qsetp', 'e:qsp_low',
            'e:qsp_up', 'e:Kpctrl', 'e:Kqctrl', 'e:imldc', 'e:iIntTapCtrl',
            'e:Tctrl', 'e:iMeasLoc', 'e:ntrcn', 'e:nntap'))))
        load_flow: Any = app.GetFromStudyCase('ComLdf')
        load_flow.errlf = 1e-8
        load_flow.iopt_at = 1
        report['load_flow_options'] = dict()
        for field in ('iopt_at', 'iopt_net', 'iopt_lim', 'iopt_pq', 'iopt_tap'):
            try:
                report['load_flow_options'][field] = str(load_flow.GetAttribute(field))
            except Exception as error:
                report['load_flow_options'][field] = str(error)
        original_transformer: Any = transformer
        for label, control_mode in (('tap_q', 'Q'),):
            if control_mode == 'P':
                original_transformer.ntrcn = 0
                original_transformer.iIntTapCtrl = 0
                bus_hv: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTerm')
                                   if item.loc_name == 'Bus 4')
                bus_lv: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTerm')
                                   if item.loc_name == 'Bus 5')
                original_hv: Any = original_transformer.bushv
                original_lv: Any = original_transformer.buslv
                transformer = original_transformer.GetParent().AddCopy(original_transformer, 'P phase shifter')
                original_transformer.bushv = original_hv
                original_transformer.buslv = original_lv
                original_hv.obj_id = original_transformer
                original_lv.obj_id = original_transformer
                cubic_hv: Any = bus_hv.CreateObject('StaCubic', 'P phase shifter HV')
                cubic_lv: Any = bus_lv.CreateObject('StaCubic', 'P phase shifter LV')
                transformer.bushv = cubic_hv
                transformer.buslv = cubic_lv
                cubic_hv.obj_id = transformer
                cubic_lv.obj_id = transformer
                transformer_type = original_transformer.typ_id.GetParent().AddCopy(
                    original_transformer.typ_id, 'VeraGrid phase shifter type')
                transformer_type.utrn_h = float(bus_hv.uknom)
                transformer_type.utrn_l = float(bus_lv.uknom)
                transformer_type.tr2cn_h = 'YN'
                transformer_type.tr2cn_l = 'YN'
                transformer_type.nt2ag = 0
                transformer.typ_id = transformer_type
                transformer.iIntTapCtrl = 1
            else:
                pass
            transformer.ntrcn = 0
            transformer.nntap = 0
            transformer_type.dutap = 1.0
            transformer_type.phitr = 0.0 if control_mode == 'Q' else 90.0
            transformer_type.dphitap = 0.0
            transformer.imldc = control_mode
            app.GetOutputWindow().Clear()
            initial_code: int = load_flow.Execute()
            record: dict[str, Any] = dict(label=label, mode=control_mode,
                                          initial_lf_code=initial_code)
            report['cases'].append(record)
            if control_mode == 'P':
                record['original_bus_hv'] = str(original_transformer.bushv.GetParent().loc_name)
                record['original_bus_lv'] = str(original_transformer.buslv.GetParent().loc_name)
                record['new_bus_hv'] = str(transformer.bushv.GetParent().loc_name)
                record['new_bus_lv'] = str(transformer.buslv.GetParent().loc_name)
            else:
                pass
            if initial_code == 0:
                measured_field: str = 'm:Q:bushv' if control_mode == 'Q' else 'm:P:bushv'
                measured: float = float(transformer.GetAttribute(measured_field))
                record['measured_field'] = measured_field
                record['initial_measured'] = measured
                record['manual_sweep'] = list()
                for position in (-2, -1, 0, 1, 2):
                    transformer.nntap = position
                    sweep_code: int = load_flow.Execute()
                    record['manual_sweep'].append(dict(position=position, code=sweep_code,
                                                       measured=str(transformer.GetAttribute(measured_field))))
                transformer.nntap = 0
                load_flow.Execute()
                target: float = float(record['manual_sweep'][3]['measured'])
                delta: float = abs(target - measured)
                record['target_delta'] = delta
                if control_mode == 'Q':
                    transformer.qsetp = target
                    transformer.qsp_low = target - delta * .25
                    transformer.qsp_up = target + delta * .25
                else:
                    transformer.psetp = target
                    transformer.psp_low = target - delta * .25
                    transformer.psp_up = target + delta * .25
                transformer.ntrcn = 1
                load_flow.iopt_at = 0
                record['controlled_lf_code'] = load_flow.Execute()
                record['lf_messages'] = app.GetOutputWindow().GetContent()[-50:]
                record['tap_type'] = dict(dutap=transformer_type.dutap, phitr=transformer_type.phitr,
                                          dphitap=transformer_type.dphitap, ntpmn=transformer_type.ntpmn,
                                          ntpmx=transformer_type.ntpmx)
                record['controlled_tap'] = int(transformer.nntap)
                record['solved_tap'] = str(transformer.GetAttribute('c:nntap'))
                record['controlled_measured'] = str(transformer.GetAttribute(measured_field))
                result: Any = app.GetFromStudyCase('ElmRes')
                result.Clear()
                monitored_bus: Any = transformer.bushv.GetParent()
                signals: tuple[tuple[str, Any, str], ...] = ((
                    'p_mw_bushv', transformer, 'm:P:bushv'),
                    ('q_mvar_bushv', transformer, 'm:Q:bushv'),
                    ('voltage_pu_bushv', monitored_bus, 'm:u'))
                for signal, target_object, variable in signals:
                    result.AddVariable(target_object, variable)
                # Export the operating point before RMS changes the native tap.
                exporter: Any = app.GetFromStudyCase('ComExport')
                exporter.dgsVer = 'V7.00'
                exporter.dgsFormat = 'ASCII File'
                exporter.pPer = definition
                exporter.addoptions = '/external'
                exporter.fFile = str((output / (label + '.dgs')).resolve())
                record['export_code'] = exporter.Execute()
                initializer: Any = app.GetFromStudyCase('ComInc')
                initializer.iopt_sim = 'rms'
                initializer.iopt_net = 'sym'
                initializer.tstart = 0.0
                initializer.dtgrd = .001
                initializer.p_resvar = result
                record['inc_code'] = initializer.Execute() if record['controlled_lf_code'] == 0 else None
                if record['inc_code'] == 0:
                    simulation: Any = app.GetFromStudyCase('ComSim')
                    simulation.tstop = 1.2
                    record['sim_code'] = simulation.Execute()
                    record['final_nntap'] = str(transformer.GetAttribute('c:nntap'))
                    if record['sim_code'] == 0:
                        app.ResLoadData(result)
                        indices: list[int] = list(app.ResGetIndex(result, target_object, variable)
                                                  for signal, target_object, variable in signals)
                        count: int = app.ResGetValueCount(result, 0)
                        with (output / (label + '_offtarget.csv')).open('w', newline='') as stream:
                            writer: Any = csv.writer(stream)
                            writer.writerow(('time_s', 'p_mw_bushv', 'q_mvar_bushv', 'voltage_pu_bushv'))
                            for index in range(count):
                                writer.writerow((app.ResGetData(result, index, -1)[1],
                                                 app.ResGetData(result, index, indices[0])[1],
                                                 app.ResGetData(result, index, indices[1])[1],
                                                 app.ResGetData(result, index, indices[2])[1]))
                        record['samples'] = count
                        app.ResReleaseData(result)
                    else:
                        pass
                else:
                    pass
                exporter: Any = app.GetFromStudyCase('ComExport')
                exporter.dgsVer = 'V7.00'
                exporter.dgsFormat = 'ASCII File'
                exporter.pPer = definition
                exporter.addoptions = '/external'
                exporter.fFile = str((output / (label + '.dgs')).resolve())
                record['messages'] = app.GetOutputWindow().GetContent()[-80:]
            else:
                record['messages'] = app.GetOutputWindow().GetContent()[-80:]
        report['project_copy'] = project.loc_name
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
        (output / 'probe.json').write_text(json.dumps(report, indent=2))
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
