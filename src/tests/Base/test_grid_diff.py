# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
import os
from pathlib import Path

import numpy as np
import pandas as pd
import VeraGridEngine.api as vge
import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen


def test_add_stuff_roundtrip() -> None:
    """
    This test does the following:
    We open IEEE57 twice, one for modification and another as baseline
    We open Lynn5bus and add it to the IEEE57 for modification
    We compute the difference between the modified grid and the baseline,
    The difference should be equal to what we added: i.e Lynn5bus
    """
    original = vge.open_file(filename=os.path.join("data", "grids", "IEEE57.gridcal"))  # we use this for diff

    # NOTE: it may fail if new properties are added, just save the original file
    # vge.save_file(original, os.path.join("data", "grids", "IEEE57.gridcal"))

    grid1 = vge.open_file(filename=os.path.join("data", "grids", "IEEE57.gridcal"))  # we modify this one in place

    # add stuff
    lynn_original = vge.open_file(filename=os.path.join("data", "grids", "lynn5node.gridcal"))

    # add elements one by one
    for elm in lynn_original.items():
        grid1.add_element(obj=elm)

    # calculate the difference of the modified grid with the original
    ok_diff, diff_logger, diff = grid1.differentiate_circuits(base_grid=original)

    # Align the comparison grid to the diff time axis so profile-aware comparisons stay valid.
    if diff.time_profile is not None:
        lynn_original.time_profile = diff.time_profile.copy()
        lynn_original.ensure_profiles_exist()

    # the calculated difference should be equal to the grid we added
    ok_compare, comp_logger = diff.compare_circuits(grid2=lynn_original, skip_internals=True)

    if not ok_compare:
        comp_logger.print()

    assert ok_compare


def test_compare_circuits_checks_every_profile_scenario() -> None:
    """Check circuit comparison detects a difference outside scenario zero.

    :return: None.
    """
    grid1: MultiCircuit = MultiCircuit(name="grid 1")
    grid2: MultiCircuit = MultiCircuit(name="grid 2")
    time_index: pd.DatetimeIndex = pd.to_datetime(["2024-01-01 00:00:00"])
    bus1: dev.Bus = dev.Bus(name="bus", idtag="bus")
    bus2: dev.Bus = dev.Bus(name="bus", idtag="bus")
    scenario1: dev.StochasticScenario = dev.StochasticScenario(name="alternative", probability=0.5,
                                                                idtag="alternative")
    scenario2: dev.StochasticScenario = dev.StochasticScenario(name="alternative", probability=0.5,
                                                                idtag="alternative")

    grid1.time_profile = time_index
    grid2.time_profile = time_index
    grid1.add_bus(obj=bus1)
    grid2.add_bus(obj=bus2)
    grid1.ensure_profiles_exist()
    grid2.ensure_profiles_exist()
    grid1.add_scenario(scenario=scenario1)
    grid2.add_scenario(scenario=scenario2)
    bus1.active_prof.set(np.array([[True, True]], dtype=bool))
    bus2.active_prof.set(np.array([[True, False]], dtype=bool))

    equal, logger = grid1.compare_circuits(grid2=grid2, skip_internals=True)
    assert not equal
    assert logger.error_count() > 0

    bus2.active_prof.set_at(time_index=0, scn_idx=1, value=True)
    equal, logger = grid1.compare_circuits(grid2=grid2, skip_internals=True)
    assert equal
    assert logger.error_count() == 0


def test_grid_modifications() -> None:
    """
    This test does the following:
    We open IEEE14 as if we were modifying the grid in two different computers.
    We add stuff, delete_with_dialogue stuff and modify stuff, including some collisions when editing.
    We compute the difference between the modified grids and the base, and we merge
    We should get a file with the independent modifications, and some sort of message for colliding modifications
    """
    original = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))  # we use this for diff

    # NOTE: it may fail if new properties are added, just save the original file
    # vge.save_file(original, os.path.join("data", "grids", "case14.gridcal"))

    grid1 = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))
    grid2 = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))

    grid1.remove_diagram(diagram=grid1.diagrams[0])
    grid2.remove_diagram(diagram=grid2.diagrams[0])

    # add stuff

    busPC1 = vge.Bus(name='Bus_addedPC1', Vnom=0.0)
    busPC2 = vge.Bus(name='Bus_addedPC2', Vnom=0.0)

    linePC1 = vge.Line(name='AddedLinePC1', bus_from=busPC1, bus_to=grid1.buses[5])

    grid1.add_bus(busPC1)
    grid2.add_bus(busPC2)
    grid1.add_line(linePC1)

    # Modify stuff

    grid1.loads[8].bus = busPC1
    grid2.lines[15].bus_from = busPC2

    # drop stuff

    grid1.delete_bus(obj=grid1.buses[11], delete_associated=True)

    # If it was done in a single PC:

    merged_grid = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))

    merged_grid.add_bus(busPC1)
    merged_grid.add_line(linePC1)
    merged_grid.loads[8].bus = busPC1

    merged_grid.add_bus(busPC2)
    merged_grid.lines[15].bus_from = busPC2
    lin = merged_grid.lines[15]
    merged_grid.delete_line(obj=lin)
    merged_grid.delete_bus(obj=merged_grid.buses[11], delete_associated=False)
    merged_grid.delete_line(obj=merged_grid.lines[8])
    merged_grid.add_line(obj=lin)

    # calculate the difference of the modified grid with the original
    ok_diff1, diff_logger1, diff1 = grid1.differentiate_circuits(base_grid=original)
    ok_diff2, diff_logger2, diff2 = grid2.differentiate_circuits(base_grid=original)

    merge_logger1 = original.merge_circuit(diff1)
    f1 = os.path.join("data", "grids", "case14_merge1.gridcal")
    vge.save_file(grid=original, filename=f1)

    merge_logger2 = original.merge_circuit(diff2)
    f2 = os.path.join("data", "grids", "case14_merge2.gridcal")
    vge.save_file(grid=original, filename=f2)

    # the calculated difference should be equal to the grid we added
    ok_compare, comp_logger = original.compare_circuits(grid2=merged_grid, skip_internals=True)
    #
    if not ok_compare:
        comp_logger.print()
    #
    assert ok_compare

    if os.path.exists(f1):
        os.remove(f1)
    if os.path.exists(f2):
        os.remove(f2)
    return


def test_grid_collisions() -> None:
    """
    This test does the following:
    We open IEEE14 as if we were modifying the grid in two different computers.
    We add stuff, delete_with_dialogue stuff and modify stuff, including some collisions when editing.
    We compute the difference between the modified grids and the base, and we merge
    We should get a file with the independent modifications, and some sort of message for colliding modifications
    """
    original = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))  # we use this for diff
    original_moded = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))  # we use this for diff

    # NOTE: it may fail if new properties are added, just save the original file
    # gce.save_file(original, os.path.join("data", "grids", "case14.gridcal"))

    grid1 = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))
    grid2 = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))

    grid1.lines[0].name = 'TEST_LINE1'
    grid2.lines[0].comment = 'TEST_LINE2'

    original_moded.lines[0].name = 'TEST_LINE1'
    original_moded.lines[0].comment = 'TEST_LINE2'

    # calculate the difference of the modified grid with the original
    ok_diff1, diff_logger1, diff1 = grid1.differentiate_circuits(base_grid=original)
    ok_diff2, diff_logger2, diff2 = grid2.differentiate_circuits(base_grid=original)

    merge_logger1 = original.merge_circuit(diff1)
    merge_logger2 = original.merge_circuit(diff2)
    ok_compare, comp_logger = original.compare_circuits(grid2=original_moded, skip_internals=True)
    #
    if not ok_compare:
        comp_logger.print()
    #
    assert ok_compare

def test_grid_collisions_with_save_load() -> None:
    """
    This test does the following:
    We open IEEE14 as if we were modifying the grid in two different computers.
    We add stuff, delete_with_dialogue stuff and modify stuff, including some collisions when editing.
    We compute the difference between the modified grids and the base, and we merge
    We should get a file with the independent modifications, and some sort of message for colliding modifications
    """
    original = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))  # we use this for diff
    original_moded = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))  # we use this for diff

    # NOTE: it may fail if new properties are added, just save the original file
    # gce.save_file(original, os.path.join("data", "grids", "case14.gridcal"))

    grid1 = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))
    grid2 = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))

    grid1.lines[0].name = 'TEST_LINE1'
    grid2.lines[0].comment = 'TEST_LINE2'

    original_moded.lines[0].name = 'TEST_LINE1'
    original_moded.lines[0].comment = 'TEST_LINE2'

    # calculate the difference of the modified grid with the original
    ok_diff1, diff_logger1, diff1 = grid1.differentiate_circuits(base_grid=original)
    ok_diff2, diff_logger2, diff2 = grid2.differentiate_circuits(base_grid=original)

    vge.save_file(grid=diff1, filename=os.path.join("data", "grids", "differential1.dgridcal"))
    vge.save_file(grid=diff2, filename=os.path.join("data", "grids", "differential2.dgridcal"))

    diff1_load = vge.open_file(filename=os.path.join("data", "grids", "differential1.dgridcal"))
    diff2_load = vge.open_file(filename=os.path.join("data", "grids", "differential2.dgridcal"))

    merge_logger1 = original.merge_circuit(diff1_load)
    merge_logger2 = original.merge_circuit(diff2_load)
    ok_compare, comp_logger = original.compare_circuits(grid2=original_moded, skip_internals=True)
    #
    if not ok_compare:
        comp_logger.print()
    #
    assert ok_compare


def test_diff_addition_deselection_persists_across_save_load(tmp_path) -> None:
    """
    Deselecting an added element in a differential file must survive a save/load roundtrip.
    """
    original = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))
    modified = vge.open_file(filename=os.path.join("data", "grids", "case14.gridcal"))

    added_bus = vge.Bus(name="Bus_to_skip_from_diff", Vnom=0.0)
    modified.add_bus(added_bus)

    ok_diff, diff_logger, diff = modified.differentiate_circuits(base_grid=original)

    if not ok_diff:
        diff_logger.print()

    assert ok_diff

    diff_bus = next(bus for bus in diff.buses if bus.name == "Bus_to_skip_from_diff")
    diff_bus.selected_to_merge = False

    diff_path = tmp_path / "deselected_addition.dveragrid"
    vge.save_file(grid=diff, filename=str(diff_path))

    loaded_diff = vge.open_file(filename=str(diff_path))
    loaded_bus = next(bus for bus in loaded_diff.buses if bus.name == "Bus_to_skip_from_diff")

    assert loaded_bus.selected_to_merge is False

    original.merge_circuit(loaded_diff)

    assert all(bus.name != "Bus_to_skip_from_diff" for bus in original.buses)


def test_differential_pointer_objects_keep_unchanged_base_devices(tmp_path: Path) -> None:
    """
    Preserve differential pointer objects whose physical target is inherited from the base circuit.
    """
    base: MultiCircuit = MultiCircuit(name="base")
    bus_a: vge.Bus = vge.Bus(name="A", Vnom=220.0, is_slack=True)
    bus_b: vge.Bus = vge.Bus(name="B", Vnom=220.0)
    base.add_bus(bus_a)
    base.add_bus(bus_b)
    base.add_line(vge.Line(bus_from=bus_a, bus_to=bus_b, name="unchanged line"))

    target: MultiCircuit = base.copy()
    contingency_group: vge.ContingencyGroup = vge.ContingencyGroup(name="N-1 unchanged line")
    remedial_action_group: vge.RemedialActionGroup = vge.RemedialActionGroup(name="unchanged line action")
    investments_group: vge.InvestmentsGroup = vge.InvestmentsGroup(name="unchanged line investment")
    target.add_contingency_group(contingency_group)
    target.add_remedial_action_group(remedial_action_group)
    target.add_investments_group(investments_group)
    target.add_contingency(vge.Contingency(device=target.lines[0], group=contingency_group))
    target.add_remedial_action(vge.RemedialAction(device=target.lines[0], group=remedial_action_group))
    target.add_investment(vge.Investment(device=target.lines[0], group=investments_group))

    valid: bool
    logger: vge.Logger
    differential: MultiCircuit
    valid, logger, differential = target.differentiate_circuits(base_grid=base, force_second_pass=True)
    assert valid, logger

    output_file: Path = tmp_path / "pointer_loss.dveragrid"
    vge.save_file(grid=differential, filename=str(output_file))
    reopened: MultiCircuit | None = FileOpen(file_name=str(output_file), previous_circuit=base).open()
    assert reopened is not None

    merged: MultiCircuit = base.copy()
    merged.merge_circuit(new_grid=reopened)
    assert len(differential.contingencies) == 1
    assert len(differential.remedial_actions) == 1
    assert len(differential.investments) == 1
    assert len(reopened.contingencies) == 1
    assert len(reopened.remedial_actions) == 1
    assert len(reopened.investments) == 1
    assert len(merged.contingencies) == 1
    assert len(merged.remedial_actions) == 1
    assert len(merged.investments) == 1


def test_differentiate_circuits_preserves_time_profile_consistency() -> None:
    """
    Verify that a differential grid created from a time-series circuit keeps a valid time profile.

    This protects the case where a diff is produced from a time-series grid and later serialized
    or loaded through multiverse logic. The diff must carry the source time axis and keep its
    contained object profiles aligned with that axis.
    """
    original = vge.open_file(filename=os.path.join("data", "grids", "IEEE39_1W.gridcal"))
    modified = vge.open_file(filename=os.path.join("data", "grids", "IEEE39_1W.gridcal"))

    assert original.time_profile is not None
    assert modified.time_profile is not None

    modified.buses[0].active_prof[0] = not modified.buses[0].active_prof[0]
    modified.loads[0].P_prof[0] *= 1.1

    ok_diff, diff_logger, diff = modified.differentiate_circuits(base_grid=original)

    if not ok_diff:
        diff_logger.print()

    assert ok_diff
    assert diff.time_profile is not None
    assert diff.get_time_number() == modified.get_time_number()

    for bus in diff.buses:
        assert bus.active_prof.size() == diff.get_time_number()

    for load in diff.loads:
        assert load.active_prof.size() == diff.get_time_number()
        assert load.P_prof.size() == diff.get_time_number()
