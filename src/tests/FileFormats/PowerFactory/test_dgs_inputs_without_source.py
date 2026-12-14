# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Report the inputs of imported DGS models that nothing provides, and only those."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.dyn_dgs_parser import DynDgsParser
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import DynamicModelImport, get_dgs_driven_interface_inputs, get_dgs_inputs_without_source

import VeraGridEngine.IO.dgs.devices as dgs_dev


from pathlib import Path
from typing import Callable

import pytest

from VeraGridEngine.Devices.Parents.dynamic_parent import DynamicDevice
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit


from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.basic_structures import LogEntry, Logger
from VeraGridEngine.enumerations import DynamicSimulationMode

FIXTURE: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/hvdc_vsc_v1_complete_static_dynamic.dgs"
MESSAGE: str = "DGS dynamic model inputs without source"
DRIVEN: str = "DGS dynamic model interface inputs also driven inside the model"


def test_only_inputs_without_producer_holder_or_network_are_reported() -> None:
    """Produced, held and network-bound inputs have a source; the remaining one does not.

    :return: None.
    """
    network: Var = Var("network")
    produced: Var = Var("produced")
    held: Var = Var("held")
    orphan: Var = Var("orphan")
    result: Var = Var("result")
    producer: Block = Block(algebraic_vars=list((produced,)), algebraic_eqs=list((produced - 2.0 * network,)),
                            in_vars=list((network,)), out_vars=list((produced,)))
    consumer: Block = Block(algebraic_vars=list((result,)), algebraic_eqs=list((result - produced - held - orphan,)),
                            in_vars=list((produced, held, orphan, network)), event_dict={held: Const(1.0)})
    model: Block = Block(children=list((producer, consumer)), in_vars=list((network,)))
    assert get_dgs_inputs_without_source(model) == list(("orphan",))
    assert get_dgs_driven_interface_inputs(model) == list()
    consumer.parameters[orphan] = Const(0.0)
    assert get_dgs_inputs_without_source(model) == list()
    del consumer.parameters[orphan]
    consumer.event_dict[orphan] = Const(0.0)
    assert get_dgs_inputs_without_source(model) == list()


def test_an_interface_input_computed_inside_the_model_is_reported() -> None:
    """A root input is bound by the network; a child block that also computes it gives it a second source.

    The root declaring its own interface variable, as native machine roots do with Vm, is not a second source.

    :return: None.
    """
    network: Var = Var("network")
    controller: Block = Block(algebraic_vars=list((network,)), algebraic_eqs=list((network - 1.0,)),
                              out_vars=list((network,)))
    model: Block = Block(children=list((controller,)), in_vars=list((network,)))
    assert get_dgs_driven_interface_inputs(model) == list(("network",))
    assert get_dgs_inputs_without_source(model) == list()
    native: Block = Block(algebraic_vars=list((network,)), algebraic_eqs=list((network - 1.0,)),
                          in_vars=list((network,)), out_vars=list((network,)))
    assert get_dgs_driven_interface_inputs(native) == list()


def import_hvdc(logger: Logger) -> DynDgsParser:
    """Run the DGS dynamic import steps on the small HVDC fixture up to the final bindings.

    :param logger: Import logger.
    :return: Parser holding the installed models.
    """
    source: DgsCircuit = DgsCircuit()
    source.parse_dgs(str(FIXTURE))
    grid: MultiCircuit = dgs_to_circuit(path=str(FIXTURE), use_dynamic_information=False)
    parser: DynDgsParser = DynDgsParser(source, grid, DynamicSimulationMode.RMS, logger)
    parser.classify_static_dev_and_build_missing_models()
    parser.prepare_dgs_logical_actuator_topology()
    parser.dynamic_model_import.convert_and_add_templates()
    parser.dynamic_model_import.apply_templates_to_devices()
    parser.prepare_dgs_circuit_for_rms()
    parser.complete_model_references()
    parser.bind_dgs_logical_actuator_runtime()
    parser.bind_dgs_switch_event_runtime()
    return parser


def test_one_warning_per_device_with_an_input_without_source() -> None:
    """A complete import warns about nothing; an input left without source warns once, on its device.

    :return: None.
    """
    logger: Logger = Logger()
    parser: DynDgsParser = import_hvdc(logger)
    assert parser.dynamic_model_import.report_inputs_without_source() == 0
    assert not any(entry.msg == MESSAGE for entry in logger.entries)
    assert any(entry.startswith("DGS bindings") for entry in logger.debug_entries)
    hosts: list[DynamicDevice] = list(
        device for device in parser.grid.get_generators() + parser.grid.get_vsc()
        if isinstance(device, DynamicDevice) and device.rms_template is not None
        and len(device.rms_model.get_all_blocks()) > 1)
    assert len(hosts) > 0
    host: DynamicDevice = hosts[0]
    host.rms_model.get_all_blocks()[-1].in_vars.append(Var("unbound_meter"))
    assert parser.dynamic_model_import.report_inputs_without_source() == 1
    warnings: list[LogEntry] = list(entry for entry in logger.entries if entry.msg == MESSAGE)
    assert len(warnings) == 1
    assert warnings[0].device == host.name
    assert warnings[0].value == "unbound_meter"
    assert not any(entry.msg == DRIVEN for entry in logger.entries)
    terminal: Var = host.rms_model.in_vars[0]
    host.rms_model.get_all_blocks()[-1].algebraic_vars.append(terminal)
    parser.dynamic_model_import.report_inputs_without_source()
    driven: list[LogEntry] = list(entry for entry in logger.entries if entry.msg == DRIVEN)
    assert len(driven) == 1
    assert driven[0].device == host.name
    assert driven[0].value == terminal.name


def test_the_dynamic_import_reports_once_after_the_final_bindings(monkeypatch: pytest.MonkeyPatch) -> None:
    """The full DGS import asks for the report once, when every link of the installed models is final.

    :param monkeypatch: Pytest fixture recording the calls.
    :return: None.
    """
    calls: list[int] = list()
    original: Callable[[DynamicModelImport], int] = DynamicModelImport.report_inputs_without_source

    def record(conversion: DynamicModelImport) -> int:
        """Count the call and keep the original report.

        :param conversion: DGS conversion of the import.
        :return: Number of devices reported.
        """
        calls.append(original(conversion))
        return calls[-1]

    monkeypatch.setattr(DynamicModelImport, "report_inputs_without_source", record)
    dgs_to_circuit(path=str(FIXTURE), use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS,
                   logger_=Logger())
    assert calls == list((0,))
