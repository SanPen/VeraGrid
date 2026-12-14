import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any

root: Path = Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
dll: Any = os.add_dll_directory(str(root))
sys.path.insert(0, str(root / 'Python/3.12'))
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
    source: Any = next(item for item in user.GetContents('*.IntPrj') if item.loc_name == 'VeraGrid Native ElmTr3 20261120')
    project = user.AddCopy(source, 'VG ElmTr3 PQ probe 20261123')
    project.Activate()
    transformer: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTr3'))
    definition_source: Any = next(item for item in user.GetContents('*.IntFolder') if item.loc_name == 'VeraGrid DGS Dynamic Export 20261109')
    definition = user.AddCopy(definition_source, 'VG ElmTr3 PQ export profile 20261123')
    monitor: Any = next(item for item in definition.GetContents('*.IntMon') if item.classnm == 'ElmTr3')
    monitor.vars = list(dict.fromkeys(list(monitor.vars) + ['e:imldc', 'e:iIntTapCtrl', 'e:Tctrl', 'e:ntrcn', 'e:ictrlside', 'e:psetp', 'e:qsetp', 'e:psp_low', 'e:psp_up', 'e:qsp_low', 'e:qsp_up', 'e:n3tap_h']))
    exporter: Any = app.GetFromStudyCase('ComExport')
    exporter.dgsVer = 'V7.00'
    exporter.dgsFormat = 'ASCII File'
    exporter.addoptions = '/external'
    exporter.pPer = definition
    lf: Any = app.GetFromStudyCase('ComLdf')
    report['attribute_probe'] = dict()
    for field in ('imldc', 'psetp', 'qsetp', 'psp_low', 'psp_up', 'qsp_low', 'qsp_up', 'iIntTapCtrl', 'Tctrl', 'ntrcn', 'ictrlside'):
        try:
            report['attribute_probe'][field] = str(transformer.GetAttribute(field))
        except Exception as exc:
            report['attribute_probe'][field] = 'ERROR ' + str(exc)
    report['cases'] = list()
    for label, mode in (('p_control', 'P'), ('q_control', 'Q')):
        record: dict[str, Any] = dict(label=label, mode=mode)
        report['cases'].append(record)
        try:
            transformer.imldc = mode
            transformer.iIntTapCtrl = 1
            transformer.Tctrl = 0.05
            transformer.ntrcn = 1
            transformer.ictrlside = 0
            if mode == 'P':
                transformer.psetp = 1.0
                transformer.psp_low = 0.9
                transformer.psp_up = 1.1
            else:
                transformer.qsetp = 1.0
                transformer.qsp_low = 0.9
                transformer.qsp_up = 1.1
            record['accepted_mode'] = str(transformer.GetAttribute('imldc'))
            record['lf_code'] = lf.Execute()
            exporter.fFile = str((output / (label + '.dgs')).resolve())
            record['export_code'] = exporter.Execute()
            record['tap'] = str(transformer.GetAttribute('n3tap_h'))
            record['messages'] = app.GetOutputWindow().GetContent()[-15:]
        except Exception as exc:
            record['error'] = str(exc)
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
