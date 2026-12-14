# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations


import csv
import io
import math
import struct
from enum import Enum, IntEnum
from typing import Any, Dict, List





def split_dgs_line(line: str) -> List[str]:
    """
    Split a DGS record honoring quoted semicolons.

    :param line: Raw DGS record line.
    :return: Parsed record fields.
    """
    return next(csv.reader([line.rstrip('\n')], delimiter=';', quotechar='"'))


def parse_elm_dsl_param_value(raw: str | None) -> float | str | None:
    """
    Parse one ElmDsl parameter value from the DGS row.

    :param raw: Raw DGS text.
    :return: Parsed numeric value, raw text fallback, or ``None`` for empty placeholders.
    """
    if raw is None:
        return None
    else:
        pass

    text: str = raw.strip()
    if text in {'', '*'}:
        return None
    else:
        pass

    try:
        return float(text.replace(',', '.'))
    except ValueError:
        return text


DSL_ARRAY_PREFIXES: tuple[str, ...] = ("array_", "oarray_", "matrix_", "omatrix_")


def parse_intgrfcon_float_vector(
        parts: List[str],
        header_map: dict[str, int],
        prefix: str,
        size: int,
) -> List[float]:
    """
    Parse a contiguous prefix-indexed float vector from one DGS row.

    :param parts: Split row fields.
    :param header_map: Column name to index map.
    :param prefix: Column prefix (e.g. ``rX`` or ``rY``).
    :param size: Maximum number of indexed elements.
    :return: Parsed floating-point values up to the first blank or invalid slot.
    """
    values: List[float] = list()
    for index in range(size):
        raw_value: str | None = dgs_get(parts=parts, header_map=header_map, key=f"{prefix}:{index}")
        if raw_value is None or raw_value.strip() in {"", "*"}:
            break
        try:
            values.append(float(raw_value.replace(",", ".")))
        except ValueError:
            break
    return values


def parse_dgs_size(raw: str | None) -> int:
    """Read one exported container size, treating a malformed value as empty.

    :param raw: Raw DGS text.
    :return: Non-negative size, or 0 when the cell is empty or not a finite integer.
    """
    value: float | str | None = parse_elm_dsl_param_value(raw)
    if isinstance(value, float) and math.isfinite(value) and value >= 0.0 and value == int(value):
        return int(value)
    else:
        return 0


def parse_dgs_text_array(parts: List[str], header_map: Dict[str, int], name: str) -> List[str]:
    """Read an ordered string array, preserving empty slots and cell contents.

    :param parts: Split DGS row.
    :param header_map: Column names and indices.
    :param name: Attribute name.
    :return: Strings in source order, or an empty list for an invalid size.
    """
    raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
    if raw_size is None or raw_size.strip() in {"", "*"}:
        size: int = infer_dgs_vector_size(header_map, name)
    else:
        size = parse_dgs_size(raw_size)
    values: List[str] = list()
    if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
        for index in range(size):
            raw: str | None = dgs_get(parts, header_map, f"{name}:{index}")
            values.append(raw if raw is not None else "")
    else:
        pass
    return values


def parse_dgs_reference_vector(parts: List[str], header_map: Dict[str, int], name: str) -> List[str | None]:
    """Read an ordered reference vector while retaining empty slots.

    :param parts: Split DGS row.
    :param header_map: Column names and indices.
    :param name: Attribute name.
    :return: References in source order, or an empty list for an invalid size.
    """
    raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
    if raw_size is None or raw_size.strip() in {"", "*"}:
        size: int = infer_dgs_vector_size(header_map, name)
    else:
        size = parse_dgs_size(raw_size)
    values: List[str | None] = list()
    if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
        for index in range(size):
            raw: str | None = dgs_get(parts, header_map, f"{name}:{index}")
            values.append(raw.strip() if raw is not None and raw.strip() not in {"", "*"} else None)
    else:
        pass
    return values


def parse_dgs_string_vector(parts: List[str], header_map: Dict[str, int], name: str) -> str | None:
    """Read a scalar or row-vector string while preserving each line's whitespace.

    :param parts: Split DGS row.
    :param header_map: Column names and indices.
    :param name: Attribute name.
    :return: Joined text, or None when no column is present or its size is invalid.
    """
    scalar: str | None = dgs_get(parts, header_map, name)
    if scalar is not None:
        return scalar
    else:
        raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
    if raw_size is None:
        return None
    else:
        count: int = parse_dgs_size(raw_size)
    if count > len(header_map):
        return None
    else:
        lines: List[str] = list()
        for index in range(count):
            value: str | None = dgs_get(parts, header_map, f"{name}:{index}")
            lines.append(value if value is not None else "")
        return "\n".join(lines)


def parse_dgs_real_matrix(
        parts: List[str],
        header_map: Dict[str, int],
        field_name: str,
) -> List[List[float | None]]:
    """Read one exported ``name:SIZEROW``/``name:SIZECOL`` real matrix.

    :param parts: Split DGS row.
    :param header_map: Column index by exported header key.
    :param field_name: Matrix attribute name, e.g. ``matrix`` or ``M``.
    :return: Rows of values; an empty or malformed cell is ``None``.
    """
    n_rows: int = parse_dgs_size(dgs_get(parts, header_map, f'{field_name}:SIZEROW'))
    n_cols: int = parse_dgs_size(dgs_get(parts, header_map, f'{field_name}:SIZECOL'))
    rows: List[List[float | None]] = list()
    if n_rows > len(header_map) or n_cols > len(header_map) or n_rows * n_cols > len(header_map):
        # Sizes beyond the exported cells are malformed and read as empty
        return rows
    else:
        pass
    for i in range(n_rows):
        row: List[float | None] = list()
        for j in range(n_cols):
            # A malformed cell is unknown: the characteristic using it is then
            # left out and only its root fails closed.
            value: float | str | None = parse_elm_dsl_param_value(
                dgs_get(parts, header_map, f'{field_name}:{i}:{j}')
            )
            if isinstance(value, float):
                row.append(value)
            else:
                row.append(None)
        rows.append(row)
    return rows


def bounded_dgs_matrix_columns(parts: List[str], header_map: Dict[str, int], field_name: str) -> int:
    """Retain a matrix column count only when its dimensions fit the header.

    :param parts: Split DGS row.
    :param header_map: Column index by field name.
    :param field_name: Matrix attribute name.
    :return: Valid column count, or zero for impossible dimensions.
    """
    rows: int = parse_dgs_size(dgs_get(parts, header_map, f"{field_name}:SIZEROW"))
    columns: int = parse_dgs_size(dgs_get(parts, header_map, f"{field_name}:SIZECOL"))
    if rows <= len(header_map) and columns <= len(header_map) and rows * columns <= len(header_map):
        return columns
    else:
        return 0


def dgs_get(parts: List[str], header_map: Dict[str, int], key: str) -> str | None:
    """Get the raw column value for a given DGS key."""
    idx = header_map.get(key)
    if idx is None:
        return None
    if 0 <= idx < len(parts):
        return parts[idx]
    return None


def dgs_symbol_text(parts: List[str], header_map: Dict[str, int], name: str) -> str | None:
    """Read symbol lists exported either as a scalar or a string vector.

    PF export definitions can encode the same symbol list in ``cInput`` or
    ``cInput:0`` (and further rows). Prefer the nonempty scalar when both are
    present. Honor a declared row count so padding cannot introduce symbols.
    """
    scalar = dgs_get(parts, header_map, name)
    if scalar is not None and scalar.strip() not in {'', '*'}:
        return scalar
    raw_size = dgs_get(parts, header_map, name + ':SIZEROW')
    try:
        size = max(0, int(float(raw_size))) if raw_size is not None else None
    except (ValueError, OverflowError):
        size = None
    if size is None:
        size = infer_dgs_vector_size(header_map, name)
    values = []
    for index in range(size):
        value = dgs_get(parts, header_map, f'{name}:{index}')
        if value is not None and value.strip() not in {'', '*'}:
            values.append(value)
    return ','.join(values) if values else None


def infer_dgs_vector_size(header_map: Dict[str, int], vector_name: str) -> int:
    """Infer positional vector width from numbered DGS header columns."""
    maximum_index: int = -1
    prefix: str = f"{vector_name}:"
    header_key: str
    for header_key in header_map:
        if header_key.startswith(prefix):
            raw_index: str = header_key[len(prefix):]
            if raw_index.isdigit():
                maximum_index = max(maximum_index, int(raw_index))
            else:
                pass
        else:
            pass
    return maximum_index + 1


def parse_dgs_bounded_float_vector(parts: List[str], header_map: Dict[str, int], name: str,
                                    limit: int) -> List[float | None]:
    """Read a numeric vector only when its declared and inferred sizes are bounded.

    :param parts: Split DGS record.
    :param header_map: Column names and their indices.
    :param name: Vector field name.
    :param limit: Maximum accepted vector length.
    :return: Parsed values, or an empty list for an invalid size.
    """
    raw: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
    inferred: int = infer_dgs_vector_size(header_map, name)
    if raw is None or raw.strip() in {"", "*"}:
        size: int = inferred
    else:
        value: float | str | None = parse_elm_dsl_param_value(raw)
        if not isinstance(value, float) or not math.isfinite(value) or value < 0 or value != int(value):
            return list()
        else:
            size = int(value)
    if size > limit or inferred > limit:
        return list()
    else:
        return parse_dgs_float_vector(parts, header_map, name)


def parse_dgs_float_vector(
        parts: List[str],
        header_map: Dict[str, int],
        vector_name: str,
) -> List[float | None]:
    """Parse one positional numeric vector while retaining empty slots."""
    raw_size: str | None = dgs_get(
        parts,
        header_map,
        f"{vector_name}:SIZEROW",
    )
    if raw_size is None or raw_size.strip() in {"", "*"}:
        vector_size: int = infer_dgs_vector_size(header_map, vector_name)
    else:
        try:
            vector_size = max(0, int(float(raw_size.replace(",", "."))))
        except (OverflowError, ValueError):
            vector_size = infer_dgs_vector_size(header_map, vector_name)
    values: List[float | None] = [None] * vector_size
    vector_index: int
    for vector_index in range(vector_size):
        raw_value: str | None = dgs_get(
            parts,
            header_map,
            f"{vector_name}:{vector_index}",
        )
        if raw_value is None or raw_value.strip() in {"", "*"}:
            pass
        else:
            try:
                parsed_value: float = float(raw_value.replace(",", "."))
                if math.isfinite(parsed_value):
                    values[vector_index] = parsed_value
                else:
                    pass
            except ValueError:
                pass
    return values
