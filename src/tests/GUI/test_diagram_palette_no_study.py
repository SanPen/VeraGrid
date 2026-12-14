# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Palette changes before a study is selected must use design colouring."""

from types import SimpleNamespace
from unittest.mock import Mock

from VeraGrid.Gui.Diagrams.diagram_colouring import DiagramColouring


def test_grid_colour_without_selected_study_uses_design_colouring():
    palette = object()
    diagram = SimpleNamespace(
        diagram=SimpleNamespace(
            use_flow_based_width=True,
            min_branch_width=2,
            max_branch_width=5,
            min_bus_width=3,
            max_bus_width=6,
            palette=palette,
        )
    )
    diagram.default_colouring = Mock()
    DiagramColouring.grid_colour_function(diagram, current_study=None, t_idx=None)
    diagram.default_colouring.assert_called_once_with(
        t_idx=None,
        cmap=palette,
        use_flow_based_width=True,
        min_branch_width=2,
        max_branch_width=5,
        min_bus_width=3,
        max_bus_width=6,
    )
