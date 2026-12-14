"""Record native ElmShnt electrical operating points on a dedicated fixture copy."""
import hashlib
import importlib
import itertools
import json
import os
import sys
import traceback
from enum import IntEnum
from pathlib import Path
from typing import Any


class ShuntTopology(IntEnum):
    """Native topology codes retained without assuming other menu mappings."""
    SeriesRlc = 0
    Reactor = 1
    Capacitor = 2
    DampedRlc = 3
    CtypeFilter = 4


def main() -> None:
    """Calculate and export every case, preserving native result evidence.

    :return: None.
    """
    root: Path = Path(r'C:\Program Files\DIgSILENT\PowerFactory 2024')
    dll: Any = os.add_dll_directory(str(root))
    sys.path.insert(0, str(root / 'Python/3.12'))
    powerfactory: Any = importlib.import_module('powerfactory')
    app: Any = powerfactory.GetApplicationExt('PC')
    former_project: Any = app.GetActiveProject()
    former_case: Any = app.GetActiveStudyCase()
    output: Path = Path('output')
    output.mkdir(exist_ok=True)
    report: dict[str, Any] = dict(files=list(), version='24.0.2.0')
    try:
        user: Any = app.GetCurrentUser()
        source: Any = next(p for p in user.GetContents('*.IntPrj') if p.loc_name == 'VeraGrid Native ElmShnt 20261113')
        project: Any = user.AddCopy(source, 'VeraGrid ElmShnt Electrical Validation 20261113')
        project.Activate()
        project.GetContents('*.IntCase', 1)[0].Activate()
        baseline: Any = app.GetCalcRelevantObjects('*.ElmShnt')[0]
        baseline.outserv = 1
        bus: Any = baseline.bus1.GetParent()
        definition: Any = next(f for f in user.GetContents('*.IntFolder') if f.loc_name == 'VeraGrid ElmShnt Export 20261113')
        for topology, connection, connected in itertools.product(tuple(ShuntTopology), (0, 1), (0, 1, 3)):
            # Reuse the original collector's design setters to obtain matching native circuit data.
            obj: Any = baseline.GetParent().AddCopy(baseline, 'Contract shunt')
            cubic: Any = bus.CreateObject('StaCubic', 'Validation shunt')
            obj.bus1 = cubic
            obj.outserv = 0
            obj.ushnm = bus.uknom
            obj.rrea = .1
            obj.xrea = 100.
            obj.ccap = 1.
            obj.c1 = .5
            obj.c2 = 1.
            obj.rpara = 1000.
            obj.shtype = int(topology)
            obj.ctech = connection
            obj.nshph = 3
            obj.ncapx = 3
            obj.ncapa = connected
            obj.i_cont = 0
            obj.iswitch = 0
            obj.iIntTapCtrl = 0
            label: str = f'shunt_t{int(topology)}_c{connection}_n{connected}'
            row: dict[str, Any] = dict(file=label + '.dgs', topology=int(topology), connection=connection, connected=connected)
            report['files'].append(row)
            app.GetOutputWindow().Clear()
            load_flow: Any = app.GetFromStudyCase('ComLdf')
            load_flow.iopt_net = 0
            if load_flow.HasAttribute('errlf'):
                load_flow.errlf = 1e-8
                row['native_load_flow_tolerance'] = load_flow.errlf
            else:
                row['native_load_flow_tolerance'] = None
            row['load_flow_code'] = load_flow.Execute()
            row['messages'] = app.GetOutputWindow().GetContent()
            row['fields'] = dict()
            for field in ('shtype','ushnm','ctech','rrea','xrea','ccap','c1','c2','rpara','gparac','bcap','qtotn','qcapn','qrean','fres','ncapa','ncapx','i_cont'):
                row['fields'][field] = obj.GetAttribute(field)
            if row['load_flow_code'] == 0:
                row['native_p_mw_consumed'] = obj.GetAttribute('m:P:bus1')
                row['native_q_mvar_consumed'] = obj.GetAttribute('m:Q:bus1')
                row['native_voltage_pu'] = bus.GetAttribute('m:u')
                row['native_angle_deg'] = bus.GetAttribute('m:phiu')
                command: Any = app.GetFromStudyCase('ComExport')
                command.dgsVer = 'V7.00'
                command.dgsFormat = 'ASCII File'
                command.pPer = definition
                command.addoptions = '/external'
                command.fFile = str((output / row['file']).resolve())
                row['export_code'] = command.Execute()
                if row['export_code'] == 0:
                    row['sha256'] = hashlib.sha256((output / row['file']).read_bytes()).hexdigest()
                else:
                    pass
            else:
                pass
            obj.Delete()
            cubic.Delete()
            (output / 'manifest.json').write_text(json.dumps(report, indent=2))
    except Exception as error:
        report['error'] = str(error)
        report['traceback'] = traceback.format_exc()
    finally:
        if former_project is not None:
            former_project.Activate()
            if former_case is not None:
                former_case.Activate()
            else:
                pass
        else:
            pass
        (output / 'manifest.json').write_text(json.dumps(report, indent=2))
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
