"""Protect workflow integration points affected by the parser merge."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import DgsDirectRootBuildResult, ElmCompInstanceEntry
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_native_model_workflow import NativeDgsEquipmentPlan, NativeDgsStaticSourceModel, construct_native_dgs_equipment, detect_native_dgs_equipment



from pathlib import Path

from VeraGridEngine.Devices.Injections.generator import Generator

import VeraGridEngine.IO.dgs.devices as dgs_dev


from VeraGridEngine.Utils.Symbolic.block import Block


def test_genstat_schema_exports_each_selector_once(tmp_path: Path) -> None:
    """Do not emit conflicting duplicate column declarations after a merge.

    :param tmp_path: Temporary export directory.
    :return: None.
    """
    source: dgs_dev.ElmGenstat = dgs_dev.ElmGenstat()
    source.ID = 'source'
    source.iSimModel = 1
    source.iDelay = 1
    source.Tdelay = 0.02
    circuit: DgsCircuit = DgsCircuit()
    circuit.elmgenstats.append(source)
    path: Path = tmp_path / 'selector.dgs'
    circuit.write_dgs(str(path))
    header: str = next(row for row in path.read_text().splitlines() if row.startswith('$$ElmGenstat;'))
    columns: list[str] = list(column.split('(')[0] for column in header.split(';')[1:])
    assert len(columns) == len(set(columns))
    restored: DgsCircuit = DgsCircuit()
    restored.parse_dgs(str(path))
    assert restored.elmgenstats[0].iSimModel == 1
    assert restored.elmgenstats[0].iDelay == 1
    assert restored.elmgenstats[0].Tdelay == 0.02


def test_auto_genstat_detection_and_builder_agree_when_both_orders_are_connected() -> None:
    """Current orders take precedence consistently before and during assembly.

    :return: None.
    """
    source: dgs_dev.ElmGenstat = dgs_dev.ElmGenstat()
    source.ID = 'source'
    source.iSimModel = 0
    source.sgn = 50.0
    circuit: DgsCircuit = DgsCircuit()
    circuit.elmgenstats.append(source)
    entry: ElmCompInstanceEntry = ElmCompInstanceEntry(
        slot_id='slot', slot_name='slot', element_id='source', element_name='source',
        element_kind='ElmGenstat', element_outserv=0, type_id=None, type_name=None,
        slot_inputs=list(('id_ref', 'iq_ref', 'u1r_in', 'u1i_in')),
        connected_inputs=list(('id_ref', 'iq_ref', 'u1r_in', 'u1i_in')),
        slot_reference_is_resolved=True, element_reference_is_resolved=True)
    direct: DgsDirectRootBuildResult = DgsDirectRootBuildResult(Block(), dict(), dict(), list((entry,)))
    plan: NativeDgsEquipmentPlan = detect_native_dgs_equipment(direct, circuit)[0]
    assert plan.static_source_model == NativeDgsStaticSourceModel.Current
    block: Block = construct_native_dgs_equipment(plan, Generator(Snom=50.0), circuit, 100.0, 50.0)
    assert set(variable.name for variable in block.in_vars[2:]) == {'id_ref', 'iq_ref'}
