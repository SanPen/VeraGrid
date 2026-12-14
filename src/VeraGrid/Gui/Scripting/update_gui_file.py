# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Regenerate the scripting window UI."""

from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    convert_ui_file(source='scripting_window.ui', target_file_name='scripting_window_ui.py')
