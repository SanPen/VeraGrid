# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""A DSL instance in slots of several composites is built once, in its owner, and read by the others."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.bindings.dgs_shared_instance_binding import DgsSharedInstanceRole, bind_dgs_shared_instances, build_dgs_shared_instances
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import get_dgs_inputs_without_source



from pathlib import Path
from typing import Dict, List, Tuple

import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DynamicSimulationMode

import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit

from VeraGridEngine.Utils.Symbolic.block import Block

HVDC: Path = Path(__file__).parents[2] / 'data' / 'grids' / 'DGS' / 'hvdc_vsc_v3_complete_static_dynamic.dgs'


def _shared_source(owner: str, cabled: Tuple[str, ...], out_of_service: Tuple[str, ...] = tuple()) -> DgsCircuit:
    """Two composites listing one DSL instance, each in its own slot.

    :param owner: Composite named by the instance fold_id.
    :param cabled: Composites whose slot receives an input cable.
    :param out_of_service: Composites out of service.
    :return: Parsed-like DGS circuit.
    """
    source: DgsCircuit = DgsCircuit()
    name: str
    for name in ('first', 'second'):
        composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
        composite.ID = name
        composite.loc_name = name
        composite.outserv = 1 if name in out_of_service else 0
        composite.pblk = [f'{name}_slot']
        composite.pelm = ['shared']
        source.elmcomps.append(composite)
        if name in cabled:
            cable: dgs_dev.BlkSig = dgs_dev.BlkSig()
            cable.ID = f'{name}_cable'
            cable.pnodfrom = f'{name}_source'
            cable.pnodto = f'{name}_slot'
            source.blksigs.append(cable)
        else:
            pass
    element: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    element.ID = 'shared'
    element.loc_name = 'shared'
    element.fold_id = owner
    source.elmdsls.append(element)
    return source


@pytest.mark.parametrize(('owner', 'cabled', 'out_of_service', 'expected'), [
    # The owner wires the inputs: the other composite reads it.
    ('first', ('first',), tuple(), {'second': DgsSharedInstanceRole.Reference}),
    # An owner out of service still owns it; the reader builds no copy.
    ('first', ('first',), ('first',), {'second': DgsSharedInstanceRole.Reference}),
    # The only wiring composite is not the fold_id owner.
    ('first', ('second',), tuple(), {'first': DgsSharedInstanceRole.OwnerMismatch}),
    # Both composites wire it: each keeps its own instance, reported.
    ('first', ('first', 'second'), tuple(),
     {'first': DgsSharedInstanceRole.WiredTwice, 'second': DgsSharedInstanceRole.WiredTwice}),
    # Nobody wires it: today's construction, nothing to classify.
    ('first', tuple(), tuple(), dict()),
])
def test_shared_instance_roles(owner: str, cabled: Tuple[str, ...], out_of_service: Tuple[str, ...],
                               expected: Dict[str, DgsSharedInstanceRole]) -> None:
    """Each reading composite gets the rule outcome; owners and unshared instances are absent.

    :return: None.
    """
    outcomes = build_dgs_shared_instances(_shared_source(owner, cabled, out_of_service))
    assert dict((composite, shared.role) for (composite, element), shared in outcomes.items()) == expected
    for shared in outcomes.values():
        assert shared.owner_id == owner and 'shared' in shared.describe()


def test_instance_in_one_composite_is_not_shared() -> None:
    """A DSL listed by a single composite is ordinary.

    :return: None.
    """
    source: DgsCircuit = _shared_source('first', ('first',))
    source.elmcomps[1].pelm = ['other']
    assert build_dgs_shared_instances(source) == dict()


@pytest.mark.parametrize(('cabled', 'message'), [
    (('first',), 'owner not materialized'),
    (('first', 'second'), 'wired in several composites'),
])
def test_unlinkable_instances_are_reported_by_name(cabled: Tuple[str, ...], message: str) -> None:
    """A reference without a materialized owner, and a twice-wired instance, are named in the log.

    :return: None.
    """
    logger: Logger = Logger()
    templates: Dict[str, RmsModelTemplate] = dict((('second', RmsModelTemplate(name='reader')),))
    linked: int = bind_dgs_shared_instances(MultiCircuit(), _shared_source('first', cabled), templates, dict(),
                                            logger)
    assert linked == 0
    assert any(message in entry.msg and 'shared (shared)' in str(entry.value) for entry in logger.entries)


def _blocks(model: Block, name: str) -> List[Block]:
    return list(block for block in model.get_all_blocks() if block.name == name)


def _check_hvdc(grid: MultiCircuit) -> None:
    """Each converter holds one Signal Calculation and one Protection, and reads the other's outputs.

    :param grid: Imported or reopened hvdc grid.
    :return: None.
    """
    models: Dict[str, Block] = dict((device.name, device.rms_model) for device in grid.vsc_devices
                                    if device.name.startswith('HVDC Converter'))
    assert sorted(models) == ['HVDC Converter A', 'HVDC Converter B']
    # Every installed model produces network quantities (bus voltages, branch flows) read by the meters.
    producers = set(variable.uid for element in grid.get_all_elements_iter() if hasattr(element, 'rms_model')
                    for block in element.rms_model.get_all_blocks()
                    for collection in (block.out_vars, block.algebraic_vars, block.state_vars)
                    for variable in collection)
    for name, model in models.items():
        assert len(_blocks(model, 'Signal Calculation (RMS balanced) BlkDef')) == 1, name
        assert len(_blocks(model, 'Protection ACDC (Pos Seq) BlkDef')) == 1, name
        unsourced = set(get_dgs_inputs_without_source(model, producers))
        assert unsourced <= {'dPmarge_up', 'dPmarge_down'}, (name, sorted(unsourced))
    # A link replaces the reader's identity with the owner's: the FSM block of each converter reads the other
    # converter's slow frequency, besides its own.
    owners = dict((name, next(variable for block in _blocks(model, 'Signal Calculation (RMS balanced) BlkDef')
                              for variable in block.out_vars if variable.name == 'f_slow'))
                  for name, model in models.items())
    readers = dict((name, set(variable.uid for block in _blocks(model, 'fsm_Freq Sensitive Mode HVDC Link BlkDef')
                              for variable in block.in_vars)) for name, model in models.items())
    assert owners['HVDC Converter B'].uid in readers['HVDC Converter A']
    assert owners['HVDC Converter A'].uid in readers['HVDC Converter B']
    assert owners['HVDC Converter A'].uid in readers['HVDC Converter A']


def test_hvdc_converters_read_each_other_once_and_survive_reopen(tmp_path: Path) -> None:
    """The remote Signal Calculation and Protection slots link the other converter's instance, also after reopen.

    :return: None.
    """
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(path=str(HVDC), use_dynamic_information=True,
                                        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    _check_hvdc(grid)
    assert not any('shared DSL' in entry.msg for entry in logger.entries)
    filename: Path = tmp_path / 'hvdc_shared.veragrid'
    gce.save_file(grid, str(filename))
    _check_hvdc(gce.open_file(str(filename)))


def test_owner_differing_from_wiring_composite_fails_closed_by_name(tmp_path: Path) -> None:
    """Moving Signal Calculation B under HVDC Control A while Control B wires it rejects Control A by name.

    :return: None.
    """
    text: str = HVDC.read_bytes().decode('latin-1')
    row: str = '  237;C;Signal Calculation B;206;'
    assert text.count(row) == 1
    variant: Path = tmp_path / 'hvdc_owner_mismatch.dgs'
    variant.write_bytes(text.replace(row, '  237;C;Signal Calculation B;205;').encode('latin-1'))
    logger: Logger = Logger()
    dgs_to_circuit(path=str(variant), use_dynamic_information=True,
                   dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    assert any('Shared DSL instance owner differs' in str(entry.value) + str(entry.msg)
               and 'Signal Calculation B (237)' in str(entry.value) + str(entry.msg) for entry in logger.entries)
