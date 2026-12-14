# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise scheduled and DSL value events with exact source ownership."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import DgsExpressionParser, build_blkdef_statement_support_report, get_dgs_event_declarations
from VeraGridEngine.IO.dgs.parser.events.dgs_event_import import DgsEventScope, import_dgs_events
from VeraGridEngine.IO.dgs.devices.dgs_events import DgsEventAdapter, DgsEventDeclaration, DgsEventKind, DgsEventOrigin, read_dgs_event


from pathlib import Path
import csv
from io import StringIO
from typing import Any

import pytest

from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.dgs.devices.dgs_circuit import parse_header
import VeraGridEngine.IO.dgs.devices as dgs_dev
import VeraGridEngine.IO.dgs.devices as dgs_dev
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.IO.file_save import FileSave




from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.procedural_logic import ResetOnRisingEdgeLogic, procedural_logic_from_dict, ProceduralLogicBase
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicEventTransitionType, DynamicSimulationMode, ParamPowerFlowReferenceType


def build_event_grid() -> tuple[MultiCircuit, Generator, Load, Var]:
    """Provide explicit runtime parameter contracts without name-based guessing.

    :return: Grid, physical targets and a controller parameter.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name="Bus", Vnom=110.0))
    generator: Generator = Generator(name="Generator", idtag="101", P=50.0, Q=10.0)
    load: Load = Load(name="Load", idtag="102", P=20.0, Q=5.0)
    grid.add_generator(bus, generator)
    grid.add_load(bus, load)
    gp: Var = Var("gp")
    gq: Var = Var("gq")
    lp: Var = Var("lp")
    lq: Var = Var("lq")
    gain: Var = Var("gain")
    torque: Var = Var("DGS_additional_torque")
    generator.rms_model = Block(event_dict=dict(((gp, Const(0.5)), (gq, Const(0.1)),
        (torque, Const(0.0)))), parameters=dict(((gain, Const(1.0)),)),
        api_obj_mapping=dict(((ParamPowerFlowReferenceType.generator_p_pu, gp),
                              (ParamPowerFlowReferenceType.generator_q_pu, gq))))
    load.rms_model = Block(event_dict=dict(((lp, Const(0.2)), (lq, Const(0.05)))),
        api_obj_mapping=dict(((ParamPowerFlowReferenceType.Pl0, lp), (ParamPowerFlowReferenceType.Ql0, lq))))
    return grid, generator, load, gain


def test_all_scheduled_value_event_tables(tmp_path: Path) -> None:
    """Read all native tables and construct real RMS event objects.

    :param tmp_path: Isolated native file destination.
    :return: None.
    """
    path: Path = tmp_path / "events.dgs"
    path.write_text(
        "$$IntEvt;FID(a);OP(a);loc_name(a)\nqueue;C;Simulation Events\n"
        "$$EvtGen;FID(a);OP(a);loc_name(a);fold_id(p);p_target(p);time(r);dP(r);dQ(r);powerChange(i)\n"
        "e1;C;Dispatch;queue;101;1;10;5;0\n"
        "$$EvtLod;FID(a);OP(a);loc_name(a);fold_id(p);p_target(p);time(r);dP(r);dQ(r);iopt_type(i);t_ramp(r);opt_evt(i)\n"
        "e2;C;Load ramp;queue;102;2;10;-20;0;0.5;1\n"
        "$$EvtParam;FID(a);OP(a);loc_name(a);fold_id(p);p_target(p);time(r);variable(a);value(a)\n"
        "e3;C;Gain;queue;101;3;gain;2\n"
        "$$EvtSym;FID(a);OP(a);loc_name(a);fold_id(p);p_target(p);time(r);addmt(r)\n"
        "e4;C;Torque;queue;101;4;0.1\n", encoding="utf-8")
    dgs: DgsCircuit = DgsCircuit()
    dgs.parse_dgs(str(path))
    round_trip: Path = tmp_path / "events_round_trip.dgs"
    dgs.write_dgs(str(round_trip))
    dgs = DgsCircuit()
    dgs.parse_dgs(str(round_trip))
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    logger: Logger = Logger()
    count: int = import_dgs_events(dgs, grid, list(), logger)
    assert len(dgs.events) == 4
    assert all(isinstance(event, DgsEventDeclaration) and event.origin == DgsEventOrigin.Table
               for event in dgs.events)
    assert count == 6, str(logger)
    assert len(logger.entries) == 0
    assert [event.value for event in grid.rms_events] == pytest.approx((0.6, 0.15, 0.22, 0.04, 2.0, 0.1))
    assert grid.rms_events[2].transition_type == DynamicEventTransitionType.Ramp
    assert grid.rms_events[2].end_time == pytest.approx(2.5)
    assert gain in generator.rms_model.event_dict
    assert gain not in generator.rms_model.parameters
    assert len(grid.rms_events_groups) == 1


def test_unsupported_fault_and_outage_are_not_scheduled() -> None:
    """Retain unsupported events (an outage, a fault on a non-bus target) without
    creating misleading RMS events.

    :return: None.
    """
    dgs: DgsCircuit = DgsCircuit()
    dgs.simulation_event_folders.add("queue")
    dgs.events.append(DgsEventDeclaration(DgsEventKind.Outage,
                                           {"ID": "outage", "fold_id": "queue", "p_target": "101", "time": "1"}))
    dgs.events.append(DgsEventDeclaration(DgsEventKind.ShortCircuit,
                                           {"ID": "fault", "fold_id": "queue", "p_target": "101", "time": "2"}))
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list(), logger) == 0
    assert len(grid.rms_events) == 0
    assert len(logger.entries) == 2
    assert [event.adapter for event in dgs.events] == [DgsEventAdapter.Unsupported, DgsEventAdapter.ShortCircuit]


def build_source(dgs: DgsCircuit, generator: Generator, gain: Var,
                 statement: str) -> DgsEventScope:
    """Construct one exact calling DSL instance for relation tests.

    :param dgs: Source graph receiving its definition and instance.
    :param generator: Physical host.
    :param gain: Canonical parameter visible to the source.
    :param statement: Source event instruction.
    :return: Activated source context.
    """
    definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
    definition.ID = "type"
    definition.equations_raw = list((statement,))
    dgs.blkdefs.append(definition)
    source: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    source.ID = "controller"
    source.typ_id = definition.ID
    dgs.elmdsls.append(source)
    return DgsEventScope(source.ID, generator.rms_model,
                         dict((("Generator", generator.idtag),)), dict((("gain", gain),)), generator)


def test_named_local_definition_is_not_also_scheduled() -> None:
    """Resolve the caller-owned object while retaining a same-named queue event.

    :return: None.
    """
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    dgs: DgsCircuit = DgsCircuit()
    dgs.simulation_event_folders.add("queue")
    dgs.simulation_event_folders.add("local_queue")
    dgs.event_folder_parents["local_queue"] = "controller"
    dgs.events.append(DgsEventDeclaration(DgsEventKind.Parameter, dict(
        ID="local", loc_name="SetGain", fold_id="local_queue", p_target="101", variable="gain", value="2")))
    dgs.events.append(DgsEventDeclaration(DgsEventKind.Parameter, dict(
        ID="scheduled", loc_name="SetGain", fold_id="queue", p_target="101", variable="gain", value="3", time="2")))
    scope: DgsEventScope = build_source(dgs, generator, gain,
        "event(1,time()>=1,'name=SetGain dtime=0.2')")
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list((scope,)), logger) == 2, str(logger)
    assert len(grid.rms_events) == 1
    assert grid.rms_events[0].value == 3.0
    assert len(scope.block.procedural_logic) == 1
    logic: ResetOnRisingEdgeLogic = scope.block.procedural_logic[0]
    assert logic.target_var_uid == gain.uid
    assert logic.forced_event_time == 1.0
    assert logic.delay_expr.eval() == pytest.approx(0.2)


@pytest.mark.parametrize("family,attributes,target", (
    ("EvtGen", "dP=10", "Generator"),
    ("EvtLod", "dP=10", "Load"),
    ("EvtParam", "variable=gain value=2", "Generator"),
    ("EvtSym", "addmt=0.1", "Generator"),
))
def test_created_value_events_and_serialization(family: str, attributes: str, target: str) -> None:
    """Build and persist each DSL event family without programming a duplicate.

    :param family: Native class.
    :param attributes: Native value fields.
    :param target: Composite target slot.
    :return: None.
    """
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    dgs: DgsCircuit = DgsCircuit()
    scope: DgsEventScope = build_source(dgs, generator, gain,
        f"event(1,time()>1,'create={family} target={target} name=Change {attributes} dtime=0.1')")
    scope.slots["Load"] = load.idtag
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list((scope,)), logger) == 1, str(logger)
    assert len(grid.rms_events) == 0
    logic: ResetOnRisingEdgeLogic = scope.block.procedural_logic[0]
    restored: list[ProceduralLogicBase] = procedural_logic_from_dict(entries=list((logic.to_data(),)))
    assert len(restored) == 1
    assert restored[0].target_var_uid == logic.target_var_uid
    assert restored[0].delay_expr.eval() == pytest.approx(0.1)


def test_ambiguous_local_name_has_no_effect() -> None:
    """Diagnose duplicated caller-local names instead of choosing the first row.

    :return: None.
    """
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    dgs: DgsCircuit = DgsCircuit()
    identity: str
    for identity in ("first", "second"):
        dgs.events.append(DgsEventDeclaration(DgsEventKind.Parameter, dict(
            ID=identity, loc_name="SetGain", fold_id="controller", p_target="101", variable="gain", value="2")))
    scope: DgsEventScope = build_source(dgs, generator, gain, "event(1,time()>1,'name=SetGain')")
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list((scope,)), logger) == 0
    assert len(logger.entries) == 1
    assert len(grid.rms_events) == 0
    assert len(scope.block.procedural_logic) == 0


def test_generated_queue_row_is_not_replayed_but_independent_namesake_is_kept() -> None:
    """Use p_from identity to distinguish a generated row from a new schedule.

    :return: None.
    """
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    dgs: DgsCircuit = DgsCircuit()
    dgs.simulation_event_folders.add("queue")
    dgs.events.append(DgsEventDeclaration(DgsEventKind.Parameter, dict(
        ID="generated", loc_name="Shared", fold_id="queue", p_from="controller",
        p_target="101", variable="gain", value="2", time="1")))
    dgs.events.append(DgsEventDeclaration(DgsEventKind.Parameter, dict(
        ID="independent", loc_name="Shared", fold_id="queue",
        p_target="101", variable="gain", value="3", time="2")))
    scope: DgsEventScope = build_source(dgs, generator, gain,
        "event(1,time()>1,'create=EvtParam target=Generator name=Shared variable=gain value=2')")
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list((scope,)), logger) == 2
    assert len(grid.rms_events) == 1
    assert grid.rms_events[0].value == 3.0
    assert len(scope.block.procedural_logic) == 1
    assert len(logger.entries) == 1


def test_file_open_installs_programmed_load_event(tmp_path: Path) -> None:
    """Exercise the public file-open route, including standard RMS shell creation.

    :param tmp_path: Destination for a reference grid with an exported queue.
    :return: None.
    """
    reference: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/IEEE14_test.dgs"
    path: Path = tmp_path / "grid_with_events.dgs"
    path.write_text(reference.read_text(encoding="utf-8") +
        "\n$$IntEvt;FID(a);OP(a);loc_name(a)\nqueue;C;Simulation Events\n"
        "$$EvtLod;FID(a);OP(a);loc_name(a);fold_id(p);p_target(p);time(r);dP(r)\n"
        "event;C;Load step;queue;ElmLod_10_1;1;10\n", encoding="utf-8")
    opener: FileOpen = FileOpen(str(path), options=FileOpenOptions(
        dgs_use_dynamic_information=True, dgs_dynamic_simulation_mode=DynamicSimulationMode.RMS))
    grid: MultiCircuit = opener.open()
    assert len(grid.rms_events) == 1, str(opener.logger)
    assert grid.rms_events[0].device.name == "lod_10_1"
    assert grid.rms_events[0].time == 1.0
    assert grid.rms_events[0].value == pytest.approx(0.099)
    archive: Path = tmp_path / "events.veragrid"
    FileSave(grid, str(archive)).save()
    restored_grid: MultiCircuit = FileOpen(str(archive)).open()
    assert len(restored_grid.rms_events) == 1
    assert restored_grid.rms_events[0].value == pytest.approx(0.099)
    assert any(restored_grid.rms_events[0].parameter.uid == parameter.uid
        for block in restored_grid.rms_events[0].device.rms_model.get_all_blocks()
        for parameter in block.event_dict)


def test_file_open_constructs_created_event_on_final_dsl_instance(tmp_path: Path) -> None:
    """Bind an injected DSL event through the complete native equipment importer.

    :param tmp_path: Destination for an otherwise unchanged native reference export.
    :return: None.
    """
    reference: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/hvdc_vsc_v3_complete_static_dynamic.dgs"
    path: Path = tmp_path / "created_event.dgs"
    # Preserve every original vendor field; modify only the chosen equation
    # cell instead of round-tripping through an unrelated export schema.
    stream: StringIO = StringIO()
    writer: Any = csv.writer(stream, delimiter=";", lineterminator="\n")
    header: dict[str, int] = dict()
    table: str = ""
    line: str
    for line in reference.read_text(encoding="utf-8").splitlines():
        if line.startswith("$$"):
            table, header = parse_header(line)
            stream.write(line + "\n")
        elif table == "BlkDef" and line.strip() != "" and not line.startswith("*"):
            parts: list[str] = dgs_dev.split_dgs_line(line)
            if parts[header["ID"]].strip() == "2":
                count: int = int(parts[header["sAddEquat:SIZEROW"]])
                parts[header["sAddEquat:SIZEROW"]] = str(count + 1)
                parts[header[f"sAddEquat:{count}"]] = (
                    "event(1,time()>1,'create=EvtParam target=this name=UpdateTopo variable=Topo value=1')")
                writer.writerow(parts)
            else:
                stream.write(line + "\n")
        else:
            stream.write(line + "\n")
    path.write_text(stream.getvalue(), encoding="utf-8")
    opener: FileOpen = FileOpen(str(path), options=FileOpenOptions(
        dgs_use_dynamic_information=True, dgs_dynamic_simulation_mode=DynamicSimulationMode.RMS))
    grid: MultiCircuit = opener.open()
    matches: list[ResetOnRisingEdgeLogic] = list()
    # Logical chopper controls may be installed on a passive branch host.
    for device in grid.get_branches_iter(add_switch=True):
        for block in device.rms_model.get_all_blocks():
            for logic in block.procedural_logic:
                if isinstance(logic, ResetOnRisingEdgeLogic) and logic.name == "UpdateTopo":
                    matches.append(logic)
                else:
                    pass
    assert len(matches) == 1, str(opener.logger)
    assert len(grid.rms_events) == 0
    archive: Path = tmp_path / "created_event.veragrid"
    FileSave(grid, str(archive)).save()
    restored_grid: MultiCircuit = FileOpen(str(archive)).open()
    restored_matches: list[ResetOnRisingEdgeLogic] = list()
    for device in restored_grid.get_branches_iter(add_switch=True):
        for block in device.rms_model.get_all_blocks():
            for logic in block.procedural_logic:
                if isinstance(logic, ResetOnRisingEdgeLogic) and logic.name == "UpdateTopo":
                    restored_matches.append(logic)
                else:
                    pass
    assert len(restored_matches) == 1


@pytest.mark.parametrize("configuration,adapter,family", (
    ("name=this value=gain variable=gain", DgsEventAdapter.LocalAssignment, DgsEventKind.Parameter),
    ("create=EvtSwitch target=CB name=Trip i_switch=0 dtime=0", DgsEventAdapter.Switch, DgsEventKind.Switch),
    ("create=EvtGen target=Generator name=Change dP=10", DgsEventAdapter.ValueChange, DgsEventKind.Generator),
    ("create=EvtLod target=Load name=Change dP=10", DgsEventAdapter.ValueChange, DgsEventKind.Load),
    ("create=EvtParam target=this name=Change value=2 variable=gain", DgsEventAdapter.ValueChange, DgsEventKind.Parameter),
    ("create=EvtSym target=Generator name=Change addmt=0.1", DgsEventAdapter.ValueChange, DgsEventKind.SynchronousMachine),
    ("name=Preconfigured dtime=0.2", DgsEventAdapter.Reference, None),
))
def test_single_reader_identifies_every_event_adapter(configuration: str, adapter: DgsEventAdapter,
                                                     family: DgsEventKind | None) -> None:
    """Normalize all legacy and new calls through one syntax reader.

    :param configuration: Native event configuration.
    :param adapter: Required implementation after normalization.
    :param family: Native family, deferred for named references.
    :return: None.
    """
    declaration: DgsEventDeclaration = read_dgs_event(f"event(1,time()>=1,'{configuration}')")
    assert declaration.adapter == adapter
    assert declaration.kind == family
    assert declaration.origin == DgsEventOrigin.Dsl
    assert declaration.trigger_time == 1.0


def test_normalized_calls_are_cached_until_source_changes() -> None:
    """Invalidate syntax declarations only when the source equations change.

    :return: None.
    """
    definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
    definition.equations_raw = list(("event(1,time()>1,'create=EvtParam target=this name=Change variable=gain value=2')",))
    declarations: list[DgsEventDeclaration] = get_dgs_event_declarations(definition)
    assert get_dgs_event_declarations(definition) is declarations
    definition.equations_raw.append("event(1,time()>2,'create=EvtGen target=Generator name=Dispatch dP=10')")
    updated: list[DgsEventDeclaration] = get_dgs_event_declarations(definition)
    assert updated is not declarations
    assert len(updated) == 2


def test_reference_keeps_native_defaults_until_resolution() -> None:
    """Do not replace a preconfigured delay with an interpreter-generated zero.

    :return: None.
    """
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    dgs: DgsCircuit = DgsCircuit()
    dgs.events.append(DgsEventDeclaration(DgsEventKind.Parameter, dict(
        ID="local", loc_name="SetGain", fold_id="controller", p_target="101",
        variable="gain", value="2,5", dtime="0,4")))
    scope: DgsEventScope = build_source(dgs, generator, gain, "event(1,time()>=1,'name=SetGain')")
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list((scope,)), logger) == 1, str(logger)
    logic: ResetOnRisingEdgeLogic = scope.block.procedural_logic[0]
    assert logic.delay_expr.eval() == pytest.approx(0.4)
    assert logic.value_expr.eval() == pytest.approx(2.5)


def test_construction_uses_interpreted_declarations_without_reading_source() -> None:
    """Construct from a prepared declaration after the original source is unavailable.

    :return: None.
    """
    grid: MultiCircuit
    generator: Generator
    load: Load
    gain: Var
    grid, generator, load, gain = build_event_grid()
    dgs: DgsCircuit = DgsCircuit()
    scope: DgsEventScope = build_source(dgs, generator, gain,
        "event(1,time()>=1,'create=EvtParam target=Generator name=Change variable=gain value=gain+1')")
    normalized: DgsEventDeclaration = get_dgs_event_declarations(dgs.blkdefs[0])[0]
    parser: DgsExpressionParser = DgsExpressionParser(scope.variables)
    scope.declarations = list((parser.interpret_event(normalized),))
    assert normalized.expressions == dict()
    # An interpreted instance must no longer depend on the source text reader.
    dgs.blkdefs[0].equations_raw = list(("event(invalid source)",))
    logger: Logger = Logger()
    assert import_dgs_events(dgs, grid, list((scope,)), logger) == 1, str(logger)
    logic: ResetOnRisingEdgeLogic = scope.block.procedural_logic[0]
    assert logic.value_expr.eval_uid(dict(((gain.uid, 3.0),))) == 4.0


def test_support_report_uses_the_common_event_interpreter() -> None:
    """Report events using the same syntax and expression rules as import.

    :return: None.
    """
    definition: dgs_dev.BlkDef = dgs_dev.BlkDef()
    definition.params = list(("gain",))
    definition.equations_raw = list((
        "event(1,time()>=1,'name=this value=2 variable=gain')",
        "event(1,time()>=1,'create=EvtParam target=this name=Change value=2 variable=gain')",
    ))
    assert all(entry.status == "supported" for entry in build_blkdef_statement_support_report(definition))
