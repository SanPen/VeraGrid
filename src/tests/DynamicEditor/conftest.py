# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from collections.abc import Generator

import pytest
from PySide6 import QtWidgets


@pytest.fixture(scope="session", autouse=True)
def dynamic_editor_qt_application() -> Generator[QtWidgets.QApplication, None, None]:
    """Keep the Dynamic Editor's QApplication alive for the full test session.

    :return: The process-wide Qt application.
    """
    application: QtWidgets.QApplication | None = QtWidgets.QApplication.instance()
    if application is None:
        application = QtWidgets.QApplication(list())
    else:
        pass

    # PySide must retain this Python wrapper while widgets are created and
    # destroyed across tests; otherwise its C++ application can outlive it.
    yield application
