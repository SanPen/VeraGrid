# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
RUNNER = Path(__file__).with_name("diagram_widget_storage_runner.py")


def _run_gui_scenario(tmp_path: Path, scenario: str) -> None:
    """
    Run one real GUI regression scenario in an isolated child process.
    """
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = env.get("QT_QPA_PLATFORM", "offscreen")

    python_path_entries = [
        str(REPO_ROOT / "src"),
        str(REPO_ROOT / "src" / "tests"),
    ]
    existing_pythonpath = env.get("PYTHONPATH", "")
    if existing_pythonpath:
        python_path_entries.append(existing_pythonpath)
    else:
        pass
    env["PYTHONPATH"] = os.pathsep.join(python_path_entries)

    result = subprocess.run(
        [sys.executable, str(RUNNER), scenario, str(tmp_path)],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )

    if result.returncode != 0:
        raise AssertionError(
            f"Scenario {scenario!r} failed with exit code {result.returncode}\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )


def test_create_circuit_stored_diagrams_keeps_only_widgets(tmp_path: Path) -> None:
    """
    Verify stored circuit diagrams are materialized into real schematic widgets on load.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="create_stored_diagrams")


def test_diagram_time_and_study_controls_are_independent(tmp_path: Path) -> None:
    """Verify schematic and map controls retain separate selections.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="independent_diagram_controls")


def test_remove_diagram_deletes_selected_non_active_stored_diagram(tmp_path: Path) -> None:
    """
    Verify removing a selected non-active stored diagram updates both the widget list and the circuit.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="remove_non_active_diagram")


def test_delete_selected_db_table_objects_updates_all_open_diagrams(tmp_path: Path) -> None:
    """
    Verify deleting a DB-selected object propagates through every open diagram widget.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="delete_db_object")


def test_diagram_removal_preserves_circuit_and_invalidates_compiled_arrays(tmp_path: Path) -> None:
    """Keep diagram-only deletion separate and clear arrays after replacement.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="diagram_removal_and_compiled_arrays")


def test_diagram_confirmation_ignores_replaced_project(tmp_path: Path) -> None:
    """Do not remove diagrams selected before a project replacement.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="diagram_confirmation_project_change")


def test_activate_scenario_does_not_create_schematic_when_scenario_has_no_diagrams(tmp_path: Path) -> None:
    """
    Verify activating a scenario with no stored diagrams leaves the GUI diagram-free.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="activate_scenario_without_diagrams")


def test_map_sources_survive_project_replacement(tmp_path: Path) -> None:
    """New projects keep the shared map tile workers alive.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="map_sources_survive_project_replacement")


def test_replacement_guard_and_selection_model_cleanup(tmp_path: Path) -> None:
    """Protect the circuit during a file operation and release replaced models.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="replacement_and_selection_cleanup")


def test_toolbar_selection_stays_with_original_diagram(tmp_path: Path) -> None:
    """A diagram switch during selection cannot retarget the toolbar action.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="toolbar_selects_original_diagram")


def test_map_toolbar_stays_with_original_diagram(tmp_path: Path) -> None:
    """Map toolbar actions target their own map and persist label visibility.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="map_toolbar")


def test_designer_preserves_diagram_toolbar_actions(tmp_path: Path) -> None:
    """Save both forms through Qt and retain their toolbar action declarations.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="designer_action_roundtrip")


def test_imported_power_lines_draw_on_map(tmp_path: Path) -> None:
    """Render imported line waypoints in the real map editor.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="imported_power_map")


def test_assembled_power_import_keeps_one_active_island(tmp_path: Path) -> None:
    """Transfer an assembled OSM grid and its tower into the GUI project.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="assembled_power_import")


def test_merge_substations_requests_missing_voltages(tmp_path: Path) -> None:
    """A cancelled merge leaves voltages untouched; an accepted one repairs them.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="merge_zero_voltage")


def test_map_colours_substations_and_lines_by_voltage(tmp_path: Path) -> None:
    """Use the map actions to colour known AC, DC and station voltages.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="map_voltage_colouring")


def test_map_connects_islands_and_displays_repair_log(tmp_path: Path) -> None:
    """Connect mapped islands and display the resulting repair log.

    :param tmp_path: Temporary workspace for the GUI subprocess.
    :return: None.
    """
    _run_gui_scenario(tmp_path=tmp_path, scenario="connect_islands")
