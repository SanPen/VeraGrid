"""Build a small ElmTr4 case in PowerFactory 2024 and export DGS and RMS references.

Runs on VM100. Copies ``VeraGrid Native ElmTr3 20261120`` to
``VeraGrid Native ElmTr4 20261202`` and replaces its three-winding transformer by
one four-winding transformer (110/33/10/0.4 kV, 20/10/5/2 MVA), keeping the
external grid on the HV terminal and one load on each LV terminal. For the neutral tap and for a
+1 tap on each winding it runs a load flow, exports the case as DGS, and records
0.5 s RMS baseline and fault trajectories (100-ohm inductive fault on the 33-kV
bus from 0.1 to 0.3 s). The created project is kept as the native source, as for
ElmTr3; the previously active project and study case are restored.
"""
import csv
import importlib
import json
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any

PROJECT_NAME: str = "VeraGrid Native ElmTr4 20261202"
BASE_PROJECT: str = "VeraGrid Native ElmTr3 20261120"
DEFINITION_NAME: str = "VeraGrid DGS Dynamic Export 20261109"
TR4_DEFINITION_NAME: str = "VeraGrid ElmTr4 DGS Export 20261202"
# Monitor variables for ElmTr4 and TypTr4, from pf_reference_bench/export_definition_vars_parser.json.
TR4_MONITORS: str = "tr4_monitors.json"
# Winding suffix in TypTr4/ElmTr4 attributes, nominal kV, rated MVA.
WINDINGS: tuple[tuple[str, float, float], ...] = (
    ("h0", 110.0, 20.0),
    ("l1", 33.0, 10.0),
    ("l2", 10.0, 5.0),
    ("l3", 0.4, 2.0),
)
# Terminal attribute of ElmTr4 for each winding.
BUS_ATTRIBUTE: dict[str, str] = dict(h0="bush0", l1="busl1", l2="busl2", l3="busl3")
# Pairwise short-circuit voltage (%) and copper losses (kW) on the smaller rating of the pair.
PAIR_UK: dict[str, float] = dict(h0l1=10.0, h0l2=12.0, h0l3=14.0, l1l2=6.0, l1l3=9.0, l2l3=7.0)
PAIR_PCU: dict[str, float] = dict(h0l1=40.0, h0l2=25.0, h0l3=12.0, l1l2=15.0, l1l3=8.0, l2l3=6.0)
# LV loads (MW, Mvar), kept within each winding rating.
LOADS: dict[str, tuple[float, float]] = dict(l1=(6.0, 2.0), l2=(3.0, 1.0), l3=(1.0, 0.3))
CASES: tuple[tuple[str, str | None], ...] = (
    ("neutral", None),
    ("tap_h0", "h0"),
    ("tap_l1", "l1"),
    ("tap_l2", "l2"),
    ("tap_l3", "l3"),
)


def log(start: float, message: str) -> None:
    """Print one progress line immediately, so a timeout still shows the last step.

    :param start: perf_counter value at job start.
    :param message: Step description.
    :return: None.
    """
    print(f"[{time.perf_counter() - start:7.1f} s] {message}", flush=True)


def set_checked(obj: Any, attribute: str, value: Any, failures: list[str]) -> None:
    """Set a PowerFactory attribute and record it when PowerFactory rejects it.

    :param obj: PowerFactory object.
    :param attribute: Attribute name.
    :param value: New value.
    :param failures: Collected "Class.attribute" names that could not be set.
    :return: None.
    """
    # SetAttribute does not report rejection reliably, so read the value back.
    obj.SetAttribute(attribute, value)
    stored: Any = obj.GetAttribute(attribute)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        matches: bool = isinstance(stored, (int, float)) and abs(float(stored) - float(value)) <= 1e-6 * max(1.0, abs(float(value)))
    elif isinstance(value, str):
        matches = stored == value
    else:
        matches = stored is not None
    if not matches:
        failures.append(obj.GetClassName() + "." + attribute + "=" + str(stored))
    else:
        pass


def connect(terminal: Any, name: str) -> Any:
    """Create a cubicle in a terminal for one element connection.

    :param terminal: ElmTerm.
    :param name: Cubicle name.
    :return: StaCubic.
    """
    cubicle: Any = terminal.CreateObject("StaCubic", name)
    return cubicle


def build_case(app: Any, user: Any, report: dict[str, Any], start: float) -> tuple[Any, dict[str, Any]]:
    """Copy the native ElmTr3 project and replace its transformer with an ElmTr4.

    The ElmTr3 project already holds a working study case, the 110-kV source and
    the 33-kV and 0.4-kV terminals with their loads. A 10-kV terminal and load are
    added, and the new transformer connects h0=HV, l1=MV, l2=10 kV and l3=LV.

    :param app: PowerFactory application.
    :param user: Current PowerFactory user.
    :param report: Report receiving rejected attributes.
    :param start: perf_counter value at job start.
    :return: The ElmTr4 and the terminal of each winding.
    """
    failures: list[str] = list()
    source_project: Any = next(item for item in user.GetContents("*.IntPrj") if item.loc_name == BASE_PROJECT)
    project: Any = user.AddCopy(source_project, PROJECT_NAME)
    log(start, "base project copied as " + project.loc_name)
    project.Activate()
    study_case: Any = app.GetActiveStudyCase()
    if study_case is None:
        study_case = project.GetContents("*.IntCase", 1)[0]
        study_case.Activate()
    else:
        pass
    log(start, "copy activated with study case " + study_case.loc_name)
    old_transformer: Any = app.GetCalcRelevantObjects("*.ElmTr3")[0]
    terminals: dict[str, Any] = dict()
    terminals["h0"] = old_transformer.bushv.GetParent()
    terminals["l1"] = old_transformer.busmv.GetParent()
    terminals["l3"] = old_transformer.buslv.GetParent()
    grid: Any = terminals["h0"].GetParent()
    # Remove the three-winding transformer and the cubicles it used.
    old_cubicles: list[Any] = [old_transformer.bushv, old_transformer.busmv, old_transformer.buslv]
    old_transformer.Delete()
    for cubicle in old_cubicles:
        cubicle.Delete()
    log(start, "ElmTr3 removed")
    # Build the four-winding type: ratings, voltages, pairwise impedances and a
    # five-position 1 % tap changer on every winding.
    library: Any = app.GetProjectFolder("equip")
    tr_type: Any = library.CreateObject("TypTr4", "Tr4 probe type")
    for suffix, voltage, rating in WINDINGS:
        set_checked(tr_type, "sn_" + suffix, rating, failures)
        set_checked(tr_type, "un_" + suffix, voltage, failures)
        set_checked(tr_type, "ntapmin_" + suffix, -2, failures)
        set_checked(tr_type, "ntapmax_" + suffix, 2, failures)
        set_checked(tr_type, "ntapneu_" + suffix, 0, failures)
        set_checked(tr_type, "dutap_" + suffix, 1.0, failures)
    for pair, value in PAIR_UK.items():
        set_checked(tr_type, "uk_" + pair, value, failures)
    for pair, value in PAIR_PCU.items():
        set_checked(tr_type, "pcu_" + pair, value, failures)
    for suffix, voltage, rating in WINDINGS:
        set_checked(tr_type, "trcon_" + suffix, "YN", failures)
    set_checked(tr_type, "curmag", 0.0, failures)
    set_checked(tr_type, "pfe", 0.0, failures)
    log(start, "TypTr4 created")
    # The ElmTr3 case has no 10-kV level: add its terminal and load.
    terminals["l2"] = grid.CreateObject("ElmTerm", "10kV Bus")
    set_checked(terminals["l2"], "uknom", 10.0, failures)
    new_load: Any = grid.CreateObject("ElmLod", "10kV Load")
    new_load.bus1 = connect(terminals["l2"], "Cub_load")
    loads: dict[str, Any] = dict(l2=new_load)
    for load in app.GetCalcRelevantObjects("*.ElmLod"):
        if load.loc_name == "MV Load":
            loads["l1"] = load
        elif load.loc_name == "LV Load":
            loads["l3"] = load
        else:
            pass
    for suffix, power in LOADS.items():
        set_checked(loads[suffix], "plini", power[0], failures)
        set_checked(loads[suffix], "qlini", power[1], failures)
    log(start, "10-kV terminal and loads set")
    # The transformer connects all four terminals.
    transformer: Any = grid.CreateObject("ElmTr4", "4-Winding Transformer")
    transformer.typ_id = tr_type
    for suffix, voltage, rating in WINDINGS:
        set_checked(transformer, BUS_ATTRIBUTE[suffix], connect(terminals[suffix], "Cub_tr4"), failures)
        set_checked(transformer, "ntap_" + suffix, 0, failures)
    log(start, "ElmTr4 connected")
    report["rejected_attributes"] = failures
    report["terminals"] = dict((suffix, terminal.loc_name) for suffix, terminal in terminals.items())
    return transformer, terminals


def find_existing_case(app: Any, project: Any, report: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """Activate the ElmTr4 project built by an earlier run and locate its elements.

    :param app: PowerFactory application.
    :param project: Existing ElmTr4 project.
    :param report: Report receiving the terminal names.
    :return: The ElmTr4 and the terminal of each winding.
    """
    project.Activate()
    study_case: Any = app.GetActiveStudyCase()
    if study_case is None:
        study_case = project.GetContents("*.IntCase", 1)[0]
        study_case.Activate()
    else:
        pass
    transformer: Any = app.GetCalcRelevantObjects("*.ElmTr4")[0]
    terminals: dict[str, Any] = dict()
    for suffix, voltage, rating in WINDINGS:
        terminals[suffix] = transformer.GetAttribute(BUS_ATTRIBUTE[suffix]).GetParent()
    report["rejected_attributes"] = list()
    report["terminals"] = dict((suffix, terminal.loc_name) for suffix, terminal in terminals.items())
    return transformer, terminals


def tr4_definition(user: Any, report: dict[str, Any]) -> Any:
    """Return an export definition that also exports ElmTr4 and TypTr4.

    The standard definition has no monitors for these classes, so the DGS would
    leave the transformer out. A copy is made once and kept for later runs.

    :param user: Current PowerFactory user.
    :param report: Report receiving the monitor details.
    :return: The definition folder.
    """
    folders: dict[str, Any] = dict((item.loc_name, item) for item in user.GetContents("*.IntFolder"))
    existing: Any = folders.get(TR4_DEFINITION_NAME, None)
    if existing is not None:
        report["definition"] = "reused " + TR4_DEFINITION_NAME
        return existing
    else:
        definition: Any = user.AddCopy(folders[DEFINITION_NAME], TR4_DEFINITION_NAME)
        wanted: dict[str, Any] = json.loads(Path(__file__).with_name(TR4_MONITORS).read_text(encoding="utf-8"))
        monitors: dict[str, Any] = dict((item.classnm, item) for item in definition.GetContents("*.IntMon"))
        report["definition_monitors"] = dict()
        for name, entry in wanted.items():
            monitor: Any = monitors.get(entry["classnm"], None)
            if monitor is None:
                monitor = definition.CreateObject("IntMon", name)
                monitor.classnm = entry["classnm"]
                report["definition_monitors"][entry["classnm"]] = "created"
            else:
                report["definition_monitors"][entry["classnm"]] = "updated " + monitor.loc_name
            monitor.vars = entry["vars"]
            report["definition_monitors"][entry["classnm"] + "_vars"] = len(list(monitor.vars))
        return definition


def write_trace(app: Any, result: Any, signals: list[tuple[str, Any, str]], path: Path) -> dict[str, Any]:
    """Write the loaded RMS result to a CSV with one column per signal.

    :param app: PowerFactory application.
    :param result: ElmRes holding the run.
    :param signals: (column, object, variable) triples.
    :param path: CSV file.
    :return: Signal indices and sample count.
    """
    app.ResLoadData(result)
    indices: list[int] = [app.ResGetIndex(result, target, variable) for label, target, variable in signals]
    count: int = app.ResGetValueCount(result, 0)
    with path.open("w", newline="") as stream:
        writer: Any = csv.writer(stream)
        writer.writerow(["time_s"] + [label for label, target, variable in signals])
        for index in range(count):
            row: list[Any] = [app.ResGetData(result, index, -1)[1]]
            for column in indices:
                row.append(app.ResGetData(result, index, column)[1] if column >= 0 else None)
            writer.writerow(row)
    app.ResReleaseData(result)
    return dict(indices=indices, samples=count)


def run_case(app: Any, label: str, transformer: Any, terminals: dict[str, Any],
             exporter: Any, output: Path, start: float) -> dict[str, Any]:
    """Load flow, DGS export, and RMS baseline and fault runs for one tap setting.

    :param app: PowerFactory application.
    :param label: Case name used for file names.
    :param transformer: ElmTr4.
    :param terminals: Terminal of each winding.
    :param exporter: Configured ComExport.
    :param output: Output folder.
    :param start: perf_counter value at job start.
    :return: Return codes, load-flow values and trace information.
    """
    record: dict[str, Any] = dict(label=label, taps=dict())
    for suffix, voltage, rating in WINDINGS:
        record["taps"][suffix] = transformer.GetAttribute("ntap_" + suffix)
    signals: list[tuple[str, Any, str]] = list()
    for suffix, voltage, rating in WINDINGS:
        signals.append(("v_" + suffix + "_pu", terminals[suffix], "m:u"))
    for suffix, voltage, rating in WINDINGS:
        signals.append(("p_" + suffix + "_mw", transformer, "m:P:" + BUS_ATTRIBUTE[suffix]))
        signals.append(("q_" + suffix + "_mvar", transformer, "m:Q:" + BUS_ATTRIBUTE[suffix]))
    load_flow: Any = app.GetFromStudyCase("ComLdf")
    load_flow.errlf = 1e-8
    app.ClearOutputWindow()
    record["lf_code"] = load_flow.Execute()
    log(start, f"{label}: load flow code {record['lf_code']}")
    if record["lf_code"] == 0:
        record["load_flow"] = dict()
        for suffix, voltage, rating in WINDINGS:
            record["load_flow"][suffix] = dict(
                voltage_pu=float(terminals[suffix].GetAttribute("m:u")),
                angle_deg=float(terminals[suffix].GetAttribute("m:phiu")),
                p_mw=float(transformer.GetAttribute("m:P:" + BUS_ATTRIBUTE[suffix])),
                q_mvar=float(transformer.GetAttribute("m:Q:" + BUS_ATTRIBUTE[suffix])))
        exporter.fFile = str((output / (label + ".dgs")).resolve())
        record["export_code"] = exporter.Execute()
        log(start, f"{label}: DGS export code {record['export_code']}")
    else:
        record["export_code"] = None
    initializer: Any = app.GetFromStudyCase("ComInc")
    initializer.iopt_sim = "rms"
    initializer.iopt_net = "sym"
    initializer.tstart = 0.0
    initializer.dtgrd = 0.001
    simulation: Any = app.GetFromStudyCase("ComSim")
    simulation.tstop = 0.5
    events: Any = app.GetFromStudyCase("IntEvt")
    result: Any = app.GetFromStudyCase("ElmRes")
    record["runs"] = list()
    for disturbed in (False, True):
        for old_event in events.GetContents():
            old_event.Delete()
        if disturbed:
            for instant, kind in ((0.1, 0), (0.3, 4)):
                event: Any = events.CreateObject("EvtShc", "L1 comparison fault")
                event.p_target = terminals["l1"]
                event.time = instant
                event.i_shc = kind
                if kind == 0:
                    event.R_f = 0.0
                    event.X_f = 100.0
                else:
                    pass
        else:
            pass
        result.Clear()
        for name, target, variable in signals:
            result.AddVariable(target, variable)
        initializer.p_resvar = result
        run: dict[str, Any] = dict(disturbed=disturbed)
        record["runs"].append(run)
        run["lf_code"] = load_flow.Execute()
        run["inc_code"] = initializer.Execute() if run["lf_code"] == 0 else None
        run["sim_code"] = simulation.Execute() if run["inc_code"] == 0 else None
        kind_name: str = "fault" if disturbed else "baseline"
        log(start, f"{label}: {kind_name} RMS codes lf={run['lf_code']} inc={run['inc_code']} sim={run['sim_code']}")
        if run["sim_code"] == 0:
            run.update(write_trace(app, result, signals, output / (label + "_" + kind_name + "_powerfactory.csv")))
        else:
            pass
    record["messages"] = app.GetOutputWindow().GetContent()[-40:]
    return record


def main() -> None:
    """Build the case, run every tap setting and write the manifest.

    :return: None.
    """
    start: float = time.perf_counter()
    log(start, "starting PowerFactory 2024")
    root: Path = Path(r"C:\Program Files\DIgSILENT\PowerFactory 2024")
    dll: Any = os.add_dll_directory(str(root))
    sys.path.insert(0, str(root / "Python/3.12"))
    app: Any = importlib.import_module("powerfactory").GetApplicationExt("PC")
    log(start, "PowerFactory started")
    previous_project: Any = app.GetActiveProject()
    previous_case: Any = app.GetActiveStudyCase()
    output: Path = Path("output")
    output.mkdir(exist_ok=True)
    report: dict[str, Any] = dict(project=PROJECT_NAME, cases=list())
    try:
        user: Any = app.GetCurrentUser()
        projects: dict[str, Any] = dict((item.loc_name, item) for item in user.GetContents("*.IntPrj"))
        existing: Any = projects.get(PROJECT_NAME, None)
        transformer: Any
        terminals: dict[str, Any]
        if existing is not None:
            transformer, terminals = find_existing_case(app, existing, report)
            log(start, "reusing " + PROJECT_NAME)
        else:
            transformer, terminals = build_case(app, user, report, start)
            log(start, f"case built; rejected attributes: {report['rejected_attributes']}")
        type_values: dict[str, Any] = dict()
        for suffix, voltage, rating in WINDINGS:
            for name in ("sn_", "un_", "ntapmin_", "ntapmax_", "dutap_"):
                type_values[name + suffix] = transformer.typ_id.GetAttribute(name + suffix)
        for pair in PAIR_UK:
            type_values["uk_" + pair] = transformer.typ_id.GetAttribute("uk_" + pair)
            type_values["pcu_" + pair] = transformer.typ_id.GetAttribute("pcu_" + pair)
        report["type_values"] = type_values
        definition: Any = tr4_definition(user, report)
        log(start, "export definition " + definition.loc_name)
        exporter: Any = app.GetFromStudyCase("ComExport")
        exporter.dgsVer = "V7.00"
        exporter.dgsFormat = "ASCII File"
        exporter.addoptions = "/external"
        exporter.pPer = definition
        for label, tapped in CASES:
            for suffix, voltage, rating in WINDINGS:
                transformer.SetAttribute("ntap_" + suffix, 1 if suffix == tapped else 0)
            report["cases"].append(run_case(app, label, transformer, terminals, exporter, output, start))
        for suffix, voltage, rating in WINDINGS:
            transformer.SetAttribute("ntap_" + suffix, 0)
    except Exception as error:
        report["error"] = str(error)
        report["traceback"] = traceback.format_exc()
        log(start, "error: " + str(error))
    finally:
        if previous_project is not None:
            previous_project.Activate()
            if previous_case is not None:
                previous_case.Activate()
            else:
                pass
        else:
            current: Any = app.GetActiveProject()
            if current is not None:
                current.Deactivate()
            else:
                pass
        (output / "manifest.json").write_text(json.dumps(report, indent=2, default=str))
        log(start, "manifest written")
        del app
        dll.close()


if __name__ == "__main__":
    main()
else:
    pass
