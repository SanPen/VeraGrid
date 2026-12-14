import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any

pf_root: Path = Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
dll: Any = os.add_dll_directory(str(pf_root))
sys.path.insert(0, str(pf_root / 'Python/3.12'))
app: Any = importlib.import_module('powerfactory').GetApplicationExt('PC')
previous: Any = app.GetActiveProject()
previous_case: Any = app.GetActiveStudyCase()
output: Path = Path('output')
output.mkdir(exist_ok=True)
report: dict[str, Any] = dict()
project: Any = None
definition: Any = None
try:
    user: Any = app.GetCurrentUser()
    source: Any = next(item for item in user.GetContents('*.IntPrj') if item.loc_name == 'VG GB DGS 512048a87ba2')
    project = user.AddCopy(source, 'VG GB ElmScap native harvest 20261120')
    project.Activate()
    cases: list[Any] = list(project.GetContents('*.IntCase', 1))
    report['cases'] = [item.loc_name for item in cases]
    if len(cases) > 0:
        cases[0].Activate()
    else:
        report['case_error'] = 'No study case'
    capacitors: list[Any] = list(app.GetCalcRelevantObjects('*.ElmScap'))
    report['capacitors'] = list()
    fields: tuple[str, ...] = ('outserv', 'bus1', 'bus2', 'ucn', 'Curn', 'xcap', 'ccap', 'gcap', 'nphases', 'systp')
    for capacitor in capacitors:
        row: dict[str, str] = dict()
        row['name'] = capacitor.loc_name
        for field in fields:
            try:
                row[field] = str(capacitor.GetAttribute(field))
            except Exception as exc:
                row[field + '_error'] = str(exc)
        report['capacitors'].append(row)
    lf: Any = app.GetFromStudyCase('ComLdf')
    report['lf_code'] = lf.Execute()
    for capacitor in capacitors:
        row = next(item for item in report['capacitors'] if item['name'] == capacitor.loc_name)
        for field in ('m:Q:bus1', 'm:P:bus1', 'm:u:bus1'):
            try:
                row[field] = str(capacitor.GetAttribute(field))
            except Exception as exc:
                row[field + '_error'] = str(exc)
    definition_source: Any = next(item for item in user.GetContents('*.IntFolder') if item.loc_name == 'VeraGrid DGS Dynamic Export 20261109')
    definition = user.AddCopy(definition_source, 'VG GB ElmScap export profile 20261120')
    monitor: Any = definition.CreateObject('IntMon', 'Native series capacitor data')
    monitor.classnm = 'ElmScap'
    monitor.vars = ['e:loc_name', 'e:fold_id', 'e:for_name', 'e:outserv', 'e:ucn', 'e:Curn', 'e:xcap', 'e:ccap', 'e:gcap', 'e:nphases', 'e:systp']
    exporter: Any = app.GetFromStudyCase('ComExport')
    exporter.dgsVer = 'V7.00'
    exporter.dgsFormat = 'ASCII File'
    exporter.addoptions = '/external'
    exporter.pPer = definition
    exporter.fFile = str((output / 'gb_elm_scap.dgs').resolve())
    report['export_code'] = exporter.Execute()
    report['messages'] = app.GetOutputWindow().GetContent()[-35:]
except Exception as exc:
    report['error'] = str(exc)
    report['traceback'] = traceback.format_exc()
finally:
    if previous is not None:
        previous.Activate()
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
    if definition is not None:
        definition.Delete()
    else:
        pass
    (output / 'manifest.json').write_text(json.dumps(report, indent=2))
    del app
    dll.close()
