"""Export native two-terminal DC current-source cases from PowerFactory 2024."""

import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import traceback
from typing import Any


def main() -> None:
    """Copy an HVDC study, solve two currents, and export untouched DGS files.

    :return: None.
    """
    root: Path = Path(r"C:\Program Files\DIgSILENT\PowerFactory 2024")
    dll: Any = os.add_dll_directory(str(root))
    sys.path.insert(0, str(root / "Python/3.12"))
    powerfactory: Any = importlib.import_module("powerfactory")
    app: Any = powerfactory.GetApplicationExt("PC")
    previous_project: Any = app.GetActiveProject()
    previous_case: Any = app.GetActiveStudyCase()
    output: Path = Path("output")
    output.mkdir(exist_ok=True)
    report: dict[str, Any] = dict(cases=list())
    project: Any = None
    definition: Any = None
    try:
        user: Any = app.GetCurrentUser()
        source_project: Any = next(item for item in user.GetContents("*.IntPrj")
                                   if str(item.loc_name).startswith("VeraGrid Native HVDC_Offshore_Wind"))
        project = user.AddCopy(source_project, "VeraGrid ElmDcibi Validation 20261120")
        project.Activate()
        case: Any = project.GetContents("*.IntCase", 1)[0]
        case.Activate()
        positive: Any = next(term for term in app.GetCalcRelevantObjects("*.ElmTerm")
                             if term.loc_name == "T_DC_Onshore_pos")
        negative: Any = next(term for term in app.GetCalcRelevantObjects("*.ElmTerm")
                             if term.loc_name == "T_DC_Onshore_neg")
        converter: Any = next(item for item in app.GetCalcRelevantObjects("*.ElmVsc")
                              if item.loc_name == "Conv_Onshore")
        source: Any = converter.GetParent().CreateObject("ElmDcibi", "Native DC current source")
        cubic_positive: Any = positive.CreateObject("StaCubic", "Current source positive")
        cubic_negative: Any = negative.CreateObject("StaCubic", "Current source negative")
        source.bus1 = cubic_positive
        source.bus2 = cubic_negative
        cubic_positive.obj_id = source
        cubic_negative.obj_id = source
        source.Inom = 100.0
        source.Gi = 0.0
        source.Ci = 0.0
        report["source_project"] = str(source_project.loc_name)
        report["terminals"] = list((str(positive.loc_name), str(negative.loc_name)))

        # Preserve the native class's electrical fields alongside the usual
        # network, cubicle and calculation-result tables in the DGS export.
        definition_source: Any = next(folder for folder in user.GetContents("*.IntFolder")
                                      if folder.loc_name == "VeraGrid DGS Dynamic Export 20261109")
        definition = user.AddCopy(definition_source, "VeraGrid ElmDcibi Export 20261120")
        monitor: Any = definition.CreateObject("IntMon", "Native DC current source")
        monitor.classnm = "ElmDcibi"
        monitor.vars = list(("e:loc_name", "e:for_name", "e:fold_id", "e:outserv",
                             "e:Inom", "e:isetp", "e:Gi", "e:Ci", "e:iBlock", "e:c_pmod"))
        # The copied definition omits the native two-pole converters. Export
        # their electrical data so the DC network can be solved after import.
        converter_monitor: Any = definition.CreateObject("IntMon", "Native two-pole VSC")
        converter_monitor.classnm = "ElmVsc"
        converter_monitor.vars = list((
            "e:c_pmod", "e:loc_name", "e:for_name", "e:fold_id", "e:outserv",
            "e:Unom", "e:usetp", "e:psetp", "e:qsetp", "e:Pnold", "e:P_max",
            "e:Snom", "e:Pcu", "e:uk", "e:Rarm", "e:Larm", "e:mmcCmod",
            "e:NmmcSM", "e:iZarmDCside", "e:swtLossFactor", "e:resLossFactor",
            "e:usetpdc", "e:Unomdc", "e:vsctype", "e:Cdc", "e:i_acdc",
            "e:i_ctrl", "e:i_mod", "e:iVIsource", "e:iVacMax", "e:Pmmax",
            "e:Kd", "e:Td", "e:Kq", "e:Tq", "e:i_det", "e:phisetp",
        ))
        load_flow: Any = app.GetFromStudyCase("ComLdf")
        initializer: Any = app.GetFromStudyCase("ComInc")
        initializer.iopt_sim = "rms"
        initializer.iopt_net = "sym"
        exporter: Any = app.GetFromStudyCase("ComExport")
        exporter.dgsVer = "V7.00"
        exporter.dgsFormat = "ASCII File"
        exporter.pPer = definition
        exporter.addoptions = "/external"
        cases: tuple[tuple[str, float, float, float, int, int], ...] = (
            ("zero", 0.0, 0.0, 0.0, 0, 1),
            ("ten_ampere", 0.1, 0.0, 0.0, 0, 1),
            ("negative_ten_ampere", -0.1, 0.0, 0.0, 0, 1),
            ("conductance", 0.1, 0.00001, 0.0, 0, 1),
            ("capacitance", 0.1, 0.0, 1.0, 0, 1),
            ("conductance_capacitance", 0.1, 0.00001, 1.0, 0, 1),
            ("out_of_service", 0.1, 0.0, 0.0, 1, 1),
            ("block_disabled", 0.1, 0.0, 0.0, 0, 0),
        )
        for label, setpoint, conductance, capacitance, outserv, block in cases:
            source.isetp = setpoint
            source.Gi = conductance
            source.Ci = capacitance
            source.outserv = outserv
            source.iBlock = block
            record: dict[str, Any] = dict(label=label, Inom_A=100.0, isetp_pu=setpoint)
            record["Gi_S"] = conductance
            record["Ci_uF"] = capacitance
            record["outserv"] = outserv
            record["iBlock"] = block
            report["cases"].append(record)
            record["load_flow_code"] = int(load_flow.Execute())
            if record["load_flow_code"] == 0:
                record["initialization_code"] = int(initializer.Execute())
                record["positive_m_u"] = float(positive.GetAttribute("m:u"))
                record["negative_m_u"] = float(negative.GetAttribute("m:u"))
            else:
                record["initialization_code"] = None
            dgs_path: Path = output / (label + ".dgs")
            exporter.fFile = str(dgs_path.resolve())
            record["export_code"] = int(exporter.Execute())
            if record["export_code"] == 0:
                record["sha256"] = hashlib.sha256(dgs_path.read_bytes()).hexdigest()
            else:
                pass
            record["messages"] = app.GetOutputWindow().GetContent()
    except Exception as error:
        report["error"] = str(error)
        report["traceback"] = traceback.format_exc()
    finally:
        if previous_project is not None:
            previous_project.Activate()
        else:
            pass
        if previous_case is not None:
            previous_case.Activate()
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
        (output / "manifest.json").write_text(json.dumps(report, indent=2))
        dll.close()


if __name__ == "__main__":
    main()
else:
    pass
