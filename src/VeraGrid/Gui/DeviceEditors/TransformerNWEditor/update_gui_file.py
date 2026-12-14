# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regenerate the Transformer NW editor UI after editing it in Qt Designer."""
import os

from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == "__main__":
    uic_cmd: str = "pyside6-uic.exe" if os.name == "nt" else "pyside6-uic"
    convert_ui_file(source="transformer_nw_impedances_editor.ui", uic_cmd=uic_cmd)
