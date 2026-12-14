"""Inspect native ElmSind selectors and type support on isolated VM100 copy."""
import importlib
import json
import os
from pathlib import Path
import sys
import traceback
from typing import Any


def main() -> None:
    """Record installed PowerFactory 2024 ElmSind option contracts.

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
    report: dict[str, Any] = dict()
    try:
        user: Any = app.GetCurrentUser()
        source: Any = next(project for project in user.GetContents('*.IntPrj')
                           if project.loc_name == 'VeraGrid ElmLod Bench 20261110')
        project: Any = user.AddCopy(source, 'VeraGrid ElmSind Option Probe 20261120')
        project.Activate()
        study_case: Any = project.GetContents('*.IntCase', 1)[0]
        study_case.Activate()
        load: Any = app.GetCalcRelevantObjects('*.ElmLod')[0]
        network: Any = load.GetParent()
        reactor: Any = network.CreateObject('ElmSind', 'Option probe reactor')
        fields: tuple[str, ...] = (
            'typ_id', 'systp', 'nphase', 'ucn', 'Sn', 'Curn', 'uk', 'ukr', 'Pcu',
            'Zd', 'rrea', 'xrea', 'lrea', 'R0toR1', 'X0toX1', 'outserv',
            'iopt_z', 'iopt_input', 'iopt_rating', 'iopt_sat', 'iVariable')
        attributes: dict[str, Any] = dict()
        field: str
        for field in fields:
            if reactor.HasAttribute(field):
                attributes[field] = dict(value=str(reactor.GetAttribute(field)),
                                         description=str(reactor.GetAttributeDescription(field)),
                                         unit=str(reactor.GetAttributeUnit(field)))
            else:
                attributes[field] = None
        report['ElmSind'] = attributes
        equipment: Any = app.GetProjectFolder('equip')
        try:
            reactor_type: Any = equipment.CreateObject('TypSind', 'Option probe type')
            report['TypSind_creation'] = str(reactor_type)
            if reactor_type is not None:
                type_attributes: dict[str, Any] = dict()
                for field in fields:
                    if reactor_type.HasAttribute(field):
                        type_attributes[field] = dict(value=str(reactor_type.GetAttribute(field)),
                                                      description=str(reactor_type.GetAttributeDescription(field)))
                    else:
                        type_attributes[field] = None
                report['TypSind'] = type_attributes
            else:
                pass
        except Exception as error:
            report['TypSind_error'] = str(error)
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
        (output / 'options.json').write_text(json.dumps(report, indent=2) + '\n')
        del app
        dll.close()


if __name__ == '__main__':
    main()
else:
    pass
