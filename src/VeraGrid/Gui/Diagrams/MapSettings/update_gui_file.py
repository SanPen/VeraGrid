"""Regenerate ``map_settings.py`` after editing ``map_settings.ui`` in Qt Designer."""
import os

from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    uic_cmd: str = 'pyside6-uic'
    if os.name == 'nt':
        uic_cmd += '.exe'
    else:
        pass
    convert_ui_file(source='map_settings.ui', uic_cmd=uic_cmd)
