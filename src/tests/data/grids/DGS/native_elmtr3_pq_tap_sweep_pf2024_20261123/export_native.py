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
report: dict[str, Any] = dict(cases=list())
project: Any = None
definition: Any = None
try:
    user: Any = app.GetCurrentUser()
    source: Any = next(item for item in user.GetContents('*.IntPrj') if item.loc_name == 'VeraGrid Native ElmTr3 20261120')
    project = user.AddCopy(source, 'VG ElmTr3 PQ tap sweep 20261123')
    project.Activate()
    transformer: Any = next(item for item in app.GetCalcRelevantObjects('*.ElmTr3'))
    transformer_type: Any = transformer.typ_id.GetParent().AddCopy(transformer.typ_id, 'VG ElmTr3 PQ sweep type')
    transformer.typ_id = transformer_type
    transformer_type.n3tmn_h = -3
    transformer_type.n3tmx_h = 3
    transformer_type.n3tp0_h = 0
    transformer_type.du3tp_h = 1.0
    transformer.n3tap_m = 0
    transformer.n3tap_l = 0
    transformer.iIntTapCtrl = 1
    transformer.Tctrl = 0.05
    transformer.ictrlside = 0
    lf: Any = app.GetFromStudyCase('ComLdf')
    lf.iopt_at = 1
    definition_source: Any = next(item for item in user.GetContents('*.IntFolder') if item.loc_name == 'VeraGrid DGS Dynamic Export 20261109')
    definition = user.AddCopy(definition_source, 'VG ElmTr3 PQ tap sweep profile 20261123')
    monitor: Any = next(item for item in definition.GetContents('*.IntMon') if item.classnm == 'ElmTr3')
    monitor.vars = list(dict.fromkeys(list(monitor.vars) + ['e:imldc', 'e:psetp', 'e:qsetp', 'e:psp_low', 'e:psp_up', 'e:qsp_low', 'e:qsp_up', 'e:iIntTapCtrl', 'e:Tctrl', 'e:ntrcn', 'e:ictrlside', 'e:n3tap_h']))
    exporter: Any = app.GetFromStudyCase('ComExport')
    exporter.dgsVer = 'V7.00'
    exporter.dgsFormat = 'ASCII File'
    exporter.addoptions = '/external'
    exporter.pPer = definition
    for mode in ('P', 'Q'):
        record: dict[str, Any] = dict(mode=mode, sweep=list())
        report['cases'].append(record)
        transformer.imldc = mode
        transformer.ntrcn = 0
        for tap in (-2, -1, 0, 1, 2):
            transformer.n3tap_h = tap
            code: int = lf.Execute()
            sample: dict[str, Any] = dict(tap=tap, lf_code=code)
            if code == 0:
                for field in ('m:P:bushv', 'm:Q:bushv', 'm:P:busmv', 'm:Q:busmv', 'm:P:buslv', 'm:Q:buslv'):
                    sample[field] = str(transformer.GetAttribute(field))
            else:
                pass
            record['sweep'].append(sample)
        transformer.n3tap_h = 0
        lf.Execute()
        samples: list[dict[str, Any]] = [item for item in record['sweep'] if item['lf_code'] == 0]
        if len(samples) == 5:
            field = 'm:P:bushv' if mode == 'P' else 'm:Q:bushv'
            target: float = float(samples[3][field])
            delta: float = abs(float(samples[3][field]) - float(samples[2][field]))
            if mode == 'P':
                transformer.psetp = target
                transformer.psp_low = target - 0.2 * delta
                transformer.psp_up = target + 0.2 * delta
            else:
                transformer.qsetp = target
                transformer.qsp_low = target - 0.2 * delta
                transformer.qsp_up = target + 0.2 * delta
            transformer.ntrcn = 1
            record['target'] = target
            record['controlled_lf_code'] = lf.Execute()
            record['controlled_tap'] = str(transformer.GetAttribute('c:n3tap_h'))
            record['controlled_measurement'] = str(transformer.GetAttribute(field))
            exporter.fFile = str((output / (mode.lower() + '_target.dgs')).resolve())
            record['export_code'] = exporter.Execute()
            record['messages'] = app.GetOutputWindow().GetContent()[-12:]
        else:
            record['target_error'] = 'Manual sweep did not converge for every tap.'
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
