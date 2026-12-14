"""Regenerate the schematic editor view after editing it in Qt Designer."""
import os
from pathlib import Path

from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    uic_cmd: str = 'pyside6-uic.exe' if os.name == 'nt' else 'pyside6-uic'
    if convert_ui_file(source='schematic_widget.ui', uic_cmd=uic_cmd, target_file_name='ui_schematic_widget.py'):
        output: Path = Path('ui_schematic_widget.py')
        output.write_text(output.read_text(encoding='utf-8').rstrip() + '\n', encoding='utf-8')
    else:
        pass
