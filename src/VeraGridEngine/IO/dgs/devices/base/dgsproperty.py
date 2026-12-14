# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations





class DgsProperty:
    """
    Dgs Property
    """

    __slots__ = (
        "name",
        "dgs_type",
        "description",
        "py_name",
        "optional",
        "py_type",
        "default_value",
    )

    def __init__(self,
                 name: str,
                 dgs_type: str,
                 description: str,
                 py_name: str,
                 optional: bool = False) -> None:
        """Describe one typed DGS column.

        :param name: Exact DGS header name.
        :param dgs_type: Native DGS scalar type declaration.
        :param description: Human-readable column description.
        :param py_name: Target Python attribute name.
        :param optional: Preserve missing placeholders as ``None``.
        :return: None.
        """
        self.name: str = name
        self.dgs_type: str = dgs_type
        self.description: str = description
        self.py_name: str = py_name
        self.optional: bool = bool(optional)
        self.py_type: type = str
        self.default_value: str | int | bool | float | None = None

        if dgs_type.startswith("b"):  # boolean
            self.py_type = bool
            self.default_value = False

        elif dgs_type.startswith("i"):  # integer
            self.py_type = int
            self.default_value = 0

        elif dgs_type.startswith("r"):  # real/float
            self.py_type = float
            self.default_value = 0.0

        elif dgs_type.startswith("a"):  # string
            self.py_type = str
            self.default_value = ""

        elif dgs_type.startswith("p"):  # object reference
            self.py_type = str
            self.default_value = None

        else:
            # Unknown/rare types: keep as string by default
            self.py_type = str
            self.default_value = None

    def parse(self, raw: str | None) -> str | int | bool | float | None:
        """

        :param raw: incoming value
        :return:
        """
        if raw is None:
            if self.optional:
                return None
            else:
                return self.default_value

        raw = raw.strip()

        # PowerFactory placeholders / missing values
        if raw == "" or raw == "*":
            if self.optional:
                return None
            else:
                return self.default_value

        # Boolean parsing
        if self.py_type is bool:
            v = raw.strip().lower()
            if v in {"1", "true", "t", "yes", "y"}:
                return True
            elif v in {"0", "false", "f", "no", "n"}:
                return False
            else:
                # Unexpected encoding → fallback
                return self.default_value

        # Numeric parsing (int/float) with decimal comma
        if self.py_type in (int, float):
            raw_norm = raw.replace(",", ".")
            try:
                if self.py_type is int:
                    # Preserve exact 64-bit integers before accepting decimal text.
                    try:
                        return int(raw_norm)
                    except ValueError:
                        return int(float(raw_norm))
                else:
                    return float(raw_norm)
            except (ValueError, OverflowError):
                if self.optional:
                    return None
                else:
                    return self.default_value

        # String/reference
        return raw

    def format(self, value: str | int | bool | float | None) -> str:
        """

        :param value:
        :return:
        """
        if value is None:
            return ''
        if self.dgs_type == 'b':
            return '1' if bool(value) else '0'
        return str(value)
