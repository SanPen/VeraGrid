# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Regenerate the settings window and page UI modules."""

import glob
import os
from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    dir_path = os.path.dirname(os.path.realpath(__file__))
    for ui_file in sorted(glob.glob(os.path.join(dir_path, '*.ui'))):
        convert_ui_file(source=ui_file)
