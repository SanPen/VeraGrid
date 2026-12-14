"""Regenerate ``picture_settings.py`` after editing ``picture_settings.ui`` in Qt Designer."""
import os

from VeraGrid.Gui.update_gui_common import convert_ui_file


if __name__ == '__main__':
    uic_cmd: str = 'pyside6-uic.exe' if os.name == 'nt' else 'pyside6-uic'
    convert_ui_file(source='picture_settings.ui', uic_cmd=uic_cmd)
