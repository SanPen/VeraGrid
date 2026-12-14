"""Verify that DGS branch template reuse preserves configured device blocks."""

from pathlib import Path

from VeraGridEngine import api
from VeraGridEngine.Devices import Bus, Line, MultiCircuit, Transformer2W
from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import find_unique_rms_conduction_parameter
from VeraGridEngine.IO.dgs.parser.dynamics.dyn_dgs_parser import DynDgsParser
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode


def test_dgs_shared_branch_templates_round_trip(tmp_path: Path) -> None:
    """Keep branch service states independent through import preparation and reopen.

    :param tmp_path: Directory for the saved VeraGrid case.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = list(grid.add_bus(Bus(name=str(index), Vnom=110.0)) for index in range(3))

    # Give each template two owners whose service states differ.
    index: int
    active: bool
    for index, active in enumerate((True, False)):
        grid.add_line(Line(bus_from=buses[index], bus_to=buses[index + 1], r=0.01, x=0.1, active=active))
        grid.add_transformer2w(
            Transformer2W(bus_from=buses[index], bus_to=buses[index + 1], r=0.02, x=0.1, active=active))

    parser: DynDgsParser = DynDgsParser(DgsCircuit(), grid, DynamicSimulationMode.RMS, Logger())
    parser.prepare_dgs_circuit_for_rms()
    filename: str = str(tmp_path / "shared_branches.veragrid")
    api.save_file(grid, filename)
    restored: MultiCircuit = api.open_file(filename)

    # Both the shared assignment and the distinct blocks are part of the archive.
    case: MultiCircuit
    for case in (grid, restored):
        assert len(case.rms_models) == 2
        for first, second in (case.lines, case.transformers2w):
            assert first.rms_template is not None
            assert first.rms_template is second.rms_template
            assert first.rms_model.uid != second.rms_model.uid
            assert first.rms_template.block.uid not in (first.rms_model.uid, second.rms_model.uid)
            for device, expected in ((first, 1.0), (second, 0.0)):
                owner, conduction = find_unique_rms_conduction_parameter(device.rms_model)
                assert owner is not None
                assert conduction is not None
                assert owner.event_dict[conduction].value == expected
