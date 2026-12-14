"""Probe and export native ElmSind AC impedance-entry fields on VM100."""
import csv
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import traceback
from typing import Any


def main() -> None:
    """Copy the existing two-bus bench and retain native DGS and RMS evidence.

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
        source_project: Any = next(project for project in user.GetContents('*.IntPrj')
                                   if project.loc_name == 'VeraGrid ElmLod Bench 20261110')
        project: Any = user.AddCopy(source_project, 'VeraGrid ElmSind Impedance Modes 20261120')
        project.Activate()
        study_case: Any = project.GetContents('*.IntCase', 1)[0]
        study_case.Activate()
        load: Any = app.GetCalcRelevantObjects('*.ElmLod')[0]
        load.plini = 10.0
        load.qlini = 3.0
        load.typ_id = None
        source: Any = app.GetCalcRelevantObjects('*.ElmVac')[0]
        source.itype = 0
        source.Unom = source.bus1.GetParent().uknom
        source.usetp = 0.97
        source.phisetp = 0.0
        bus: Any = load.bus1.GetParent()
        line: Any = app.GetCalcRelevantObjects('*.ElmLne')[0]
        from_bus: Any = line.bus1.GetParent()
        to_bus: Any = line.bus2.GetParent()
        line.outserv = 1
        network: Any = load.GetParent()
        reactor: Any = network.CreateObject('ElmSind', 'Native series reactor')
        reactor.bus1 = from_bus.CreateObject('StaCubic', 'Reactor from cubicle')
        reactor.bus2 = to_bus.CreateObject('StaCubic', 'Reactor to cubicle')
        reactor.ucn = 110.0
        reactor.Sn = 100.0
        definition_source: Any = next(folder for folder in user.GetContents('*.IntFolder')
                                      if folder.loc_name == 'VeraGrid ElmLod Export 20261110')
        definition: Any = user.AddCopy(definition_source, 'VeraGrid ElmSind Impedance Export 20261120')
        matches: list[Any] = list(entry for entry in definition.GetContents('*.IntMon')
                                  if entry.classnm == 'ElmSind')
        monitor: Any = matches[0] if matches else definition.CreateObject('IntMon', 'Series reactor data')
        monitor.classnm = 'ElmSind'
        monitor.iopt_all = 1
        monitor.vars = list(('e:loc_name', 'e:fold_id', 'e:for_name', 'e:outserv',
                             'e:ucn', 'e:Sn', 'e:uk', 'e:ukr', 'e:Pcu',
                             'e:Zd', 'e:rrea', 'e:xrea', 'e:lrea'))
        events: Any = app.GetFromStudyCase('IntEvt')
        cases: tuple[str, ...] = (
            'explicit_rx', 'inductance_resistance', 'absolute_impedance',
            'uk_real_part',
        )
        label: str
        for label in cases:
            reactor.uk = 5.0
            reactor.Pcu = 500.0
            if label == 'explicit_rx':
                reactor.rrea = 0.5
                reactor.xrea = 5.0
            elif label == 'inductance_resistance':
                reactor.rrea = 0.5
                reactor.lrea = 15.915494309189533
            elif label == 'absolute_impedance':
                reactor.Zd = 5.0
                reactor.Pcu = 500.0
            else:
                reactor.uk = 5.0
                reactor.ukr = 1.0
            record: dict[str, Any] = dict(label=label)
            report['cases'].append(record)
            for event in events.GetContents():
                event.Delete()
            for instant, kind in ((0.1, 0), (0.2, 4)):
                event = events.CreateObject('EvtShc', 'Fault ' + str(instant))
                event.p_target = bus
                event.time = instant
                event.i_shc = kind
                if kind == 0:
                    event.R_f = 0.0
                    event.X_f = 50.0
                else:
                    pass
            result: Any = app.GetFromStudyCase('ElmRes')
            result.Clear()
            signals: tuple[tuple[str, Any, str], ...] = (
                ('load_p_mw', load, 'm:P:bus1'),
                ('load_q_mvar', load, 'm:Q:bus1'),
                ('voltage_pu', bus, 'm:u'),
            )
            for signal_name, element, variable in signals:
                result.AddVariable(element, variable)
            power_flow: Any = app.GetFromStudyCase('ComLdf')
            record['load_flow_code'] = power_flow.Execute()
            record['readback'] = dict(uk=float(reactor.uk), ukr=float(reactor.ukr),
                                      Pcu=float(reactor.Pcu), Zd=float(reactor.Zd),
                                      rrea=float(reactor.rrea), xrea=float(reactor.xrea),
                                      lrea=float(reactor.lrea))
            initializer: Any = app.GetFromStudyCase('ComInc')
            initializer.iopt_sim = 'rms'
            initializer.tstart = 0.0
            initializer.dtgrd = 0.001
            initializer.iopt_adapt = 0
            initializer.p_resvar = result
            record['initialization_code'] = initializer.Execute() if record['load_flow_code'] == 0 else None
            exporter: Any = app.GetFromStudyCase('ComExport')
            exporter.dgsVer = 'V7.00'
            exporter.dgsFormat = 'ASCII File'
            exporter.pPer = definition
            exporter.addoptions = '/external'
            dgs_path: Path = output / (label + '.dgs')
            exporter.fFile = str(dgs_path.resolve())
            record['export_code'] = exporter.Execute()
            if record['export_code'] == 0:
                record['sha256'] = hashlib.sha256(dgs_path.read_bytes()).hexdigest()
            else:
                pass
            simulation: Any = app.GetFromStudyCase('ComSim')
            simulation.tstop = 0.4
            record['simulation_code'] = simulation.Execute() if record['initialization_code'] == 0 else None
            if record['simulation_code'] == 0:
                app.ResLoadData(result)
                columns: list[int] = list(app.ResGetIndex(result, element, variable)
                                          for signal_name, element, variable in signals)
                csv_path: Path = output / (label + '_powerfactory.csv')
                with csv_path.open('w', newline='') as stream:
                    writer: Any = csv.writer(stream)
                    writer.writerow(list(('time_s',)) + list(name for name, element, variable in signals))
                    for row in range(app.ResGetValueCount(result, 0)):
                        writer.writerow(list((app.ResGetData(result, row, -1)[1],))
                                        + list(app.ResGetData(result, row, column)[1] for column in columns))
                app.ResReleaseData(result)
                record['trace_sha256'] = hashlib.sha256(csv_path.read_bytes()).hexdigest()
            else:
                pass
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
        (output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
