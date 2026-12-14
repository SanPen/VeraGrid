# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Validate the saved 60-bus protection tutorial and its study results."""
from pathlib import Path

import numpy as np
import pytest

from VeraGrid.Session.session import SimulationSession
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType, SimulationTypes
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.veragrid.zip_interface import load_session_driver_objects
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import ProtectionCoordinationResults
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceResults


def test_tutorial_studies_restore_and_explain_their_outcomes() -> None:
    """Check network, saved studies and permanent/temporary protection behavior.

    :return: None.
    """
    root: Path = Path(__file__).resolve().parents[3]
    project: Path = root / 'examples' / 'protection' / 'zero_to_hero_60.veragrid'
    opener: FileOpen = FileOpen(str(project))
    grid: MultiCircuit = opener.open()
    assert not opener.logger.has_errors(), str(opener.logger)
    assert (len(grid.buses), len(grid.lines), len(grid.switch_devices), len(grid.loads)) == (60, 53, 6, 59)
    assert len(grid.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)) == 5
    assert len(grid.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)) == 5
    assert len(grid.short_circuit_event) == 4
    assert len(grid.diagrams) == 1
    session: SimulationSession = SimulationSession()
    for name, study in (('Short Circuit', SimulationTypes.ShortCircuit_run),
                        ('Protection coordination', SimulationTypes.ProtectionCoordination_run),
                        ('Protection operation sequence', SimulationTypes.ProtectionSequence_run)):
        data = load_session_driver_objects(file_name_zip=str(project), session_name=name, study_name=study.value)
        logger = session.register_driver_from_disk_data(grid, study.value, data)
        assert not logger.has_errors(), str(logger)
    coordination = session.get_results(SimulationTypes.ProtectionCoordination_run)
    sequence = session.get_results(SimulationTypes.ProtectionSequence_run)
    assert isinstance(coordination, ProtectionCoordinationResults)
    assert isinstance(sequence, ProtectionSequenceResults)
    assert len(coordination.case_status) == 20 and all(status == 'success' for status in coordination.case_status)
    assert len(sequence.case_status) == 5 and all(status == 'success' for status in sequence.case_status)
    devices, valid_ids = grid.get_all_elements_dict()
    assert valid_ids
    matches: list[int] = [index for index, (fault_id, pair_id) in enumerate(zip(coordination.fault_idtags, coordination.pair_idtags))
                          if devices[fault_id].name == 'B10 phase A-ground' and devices[pair_id].name == 'B fuse / recloser']
    assert len(matches) == 1
    index: int = matches[0]
    assert coordination.values_valid[index, 8]
    assert coordination.values[index, 4] == pytest.approx(0.25, abs=1e-4)
    assert coordination.values[index, 5] == pytest.approx(0.10, abs=1e-4)
    assert coordination.values[index, 6] == pytest.approx(-0.15, abs=1e-4)
    assert coordination.values[index, 8] == 0.0
    assert len(coordination.plot_curve_currents) > 0
    permanent: int = int(np.flatnonzero(sequence.case_names == 'B10 phase A-ground permanent')[0])
    temporary: int = int(np.flatnonzero(sequence.case_names == 'B10 temporary, clears at 0.30 s')[0])
    permanent_events: np.ndarray = np.flatnonzero(sequence.event_case_indices == permanent)
    temporary_events: np.ndarray = np.flatnonzero(sequence.event_case_indices == temporary)
    assert sequence.event_actions[permanent_events].tolist() == ['trip', 'open', 'close', 'fuse phase A open', 'reset']
    assert sequence.times[permanent_events].tolist() == pytest.approx([0.1, 0.15, 0.65, 0.9, 15.9], abs=1e-4)
    assert sequence.event_actions[temporary_events].tolist() == ['trip', 'open', 'fault clears', 'close', 'reset']
    assert sequence.times[temporary_events].tolist() == pytest.approx([0.1, 0.15, 0.3, 0.65, 15.65], abs=1e-4)
    fuse_id: str = next(switch.idtag for switch in grid.switch_devices if switch.name == 'Lateral B fuse switch')
    for case_index, expected in ((permanent, [0.0, 1.0, 1.0]), (temporary, [1.0, 1.0, 1.0])):
        rows: np.ndarray = np.flatnonzero((sequence.switch_case_indices == case_index) & (sequence.switch_idtags == fuse_id))
        assert len(rows) == 1
        assert sequence.switch_states[rows[0]].tolist() == expected
    assert sequence.case_fault_states[permanent].tolist() == [1.0, 1.0]
    assert sequence.case_fault_states[temporary].tolist() == [0.0, 0.0]
