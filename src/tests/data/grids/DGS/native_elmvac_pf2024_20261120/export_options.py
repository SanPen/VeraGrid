"""Export native ElmVac voltage, angle, rating, and sequence option cases."""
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
        project: Any = user.AddCopy(source_project, 'VeraGrid Native ElmVac Options 20261120')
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
        definition_source: Any = next(folder for folder in user.GetContents('*.IntFolder')
                                      if folder.loc_name == 'VeraGrid ElmLod Export 20261110')
        definition: Any = user.AddCopy(definition_source, 'VeraGrid Native ElmVac Options Export 20261120')
        monitor: Any = next(entry for entry in definition.GetContents('*.IntMon')
                            if entry.classnm == 'ElmVac')
        monitor.vars = list('e:' + name for name in (
            'loc_name', 'fold_id', 'outserv', 'itype', 'Unom', 'usetp',
            'phisetp', 'R1', 'X1', 'R0', 'X0', 'R2', 'X2') if source.HasAttribute(name))
        events: Any = app.GetFromStudyCase('IntEvt')
        cases: tuple[tuple[str, float, float, float, float, float, float, float, float, float], ...] = (
            ('voltage_102', 110.0, 1.02, 0.0, 1.0, 9.0, 0.0, 0.0, 0.0, 0.0),
            ('phase_10', 110.0, 0.97, 10.0, 1.0, 9.0, 0.0, 0.0, 0.0, 0.0),
            ('nominal_120', 120.0, 0.97, 0.0, 1.0, 9.0, 0.0, 0.0, 0.0, 0.0),
            ('sequence', 110.0, 0.97, 0.0, 1.0, 9.0, 3.0, 30.0, 2.0, 10.0),
        )
        label: str
        nominal_voltage: float
        voltage_setpoint: float
        phase_setpoint: float
        resistance: float
        reactance: float
        zero_resistance: float
        zero_reactance: float
        negative_resistance: float
        negative_reactance: float
        for (label, nominal_voltage, voltage_setpoint, phase_setpoint,
             resistance, reactance, zero_resistance, zero_reactance,
             negative_resistance, negative_reactance) in cases:
            source.Unom = nominal_voltage
            source.usetp = voltage_setpoint
            source.phisetp = phase_setpoint
            source.R1 = resistance
            source.X1 = reactance
            if source.HasAttribute('R0') and source.HasAttribute('X0'):
                source.R0 = zero_resistance
                source.X0 = zero_reactance
            else:
                pass
            if source.HasAttribute('R2') and source.HasAttribute('X2'):
                source.R2 = negative_resistance
                source.X2 = negative_reactance
            else:
                pass
            record: dict[str, Any] = dict(label=label, Unom_kv=nominal_voltage,
                                          usetp_pu=voltage_setpoint, phisetp_deg=phase_setpoint,
                                          R1_ohm=resistance, X1_ohm=reactance,
                                          R0_ohm=zero_resistance, X0_ohm=zero_reactance,
                                          R2_ohm=negative_resistance, X2_ohm=negative_reactance)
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
                ('voltage_angle_deg', bus, 'm:phiu'),
            )
            for signal_name, element, variable in signals:
                result.AddVariable(element, variable)
            power_flow: Any = app.GetFromStudyCase('ComLdf')
            record['load_flow_code'] = power_flow.Execute()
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
