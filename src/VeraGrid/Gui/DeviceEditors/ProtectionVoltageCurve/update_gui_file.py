# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regenerate this dialog's Python form from its Qt Designer source."""

from pathlib import Path
from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    source: Path = Path(__file__).with_name('protection_voltage_curve_dialog_gui.ui')
    if convert_ui_file(source=str(source)):
        generated: Path = source.with_suffix('.py')
        generated.write_text(generated.read_text(encoding='utf-8').rstrip() + '\n', encoding='utf-8')
    else:
        raise SystemExit(1)
