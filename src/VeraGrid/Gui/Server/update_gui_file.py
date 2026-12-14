# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Regenerate the server window UI."""

from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    convert_ui_file(source='server_window_ui.ui', target_file_name='server_window_ui.py')
