# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Statically typed Sienna AverageRateCurve schema object."""

from __future__ import annotations
from VeraGridEngine.IO.sienna.devices.schema_object import SiennaObjectKind, SiennaSchemaModel

from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from VeraGridEngine.IO.sienna.devices.core.common.linear_function_data import SiennaLinearFunctionData
    from VeraGridEngine.IO.sienna.devices.core.common.piecewise_step_data import SiennaPiecewiseStepData

from VeraGridEngine.IO.sienna.devices.common import get_required_value
from VeraGridEngine.IO.sienna.devices.core.common.linear_function_data import (SiennaLinearFunctionData,
                                                                                parse_sienna_linear_function_data,
                                                                                sienna_linear_function_data_to_json)
from VeraGridEngine.IO.sienna.devices.core.common.piecewise_step_data import (SiennaPiecewiseStepData,
                                                                               parse_sienna_piecewise_step_data,
                                                                               sienna_piecewise_step_data_to_json)
from VeraGridEngine.IO.sienna.devices.schema_object import SiennaObjectKind
from VeraGridEngine.IO.sienna.devices.schema_object import SiennaObjectKind
from VeraGridEngine.IO.sienna.devices.core.common.linear_function_data import parse_sienna_linear_function_data
from VeraGridEngine.IO.sienna.devices.core.common.linear_function_data import sienna_linear_function_data_to_json
from VeraGridEngine.IO.sienna.devices.core.common.piecewise_step_data import parse_sienna_piecewise_step_data
from VeraGridEngine.IO.sienna.devices.core.common.piecewise_step_data import sienna_piecewise_step_data_to_json
from VeraGridEngine.IO.sienna.devices.schema_object import try_parse_sienna_union, try_write_sienna_union

class SiennaAverageRateCurve(SiennaSchemaModel):
    """Expose every declared AverageRateCurve property through fixed slots."""

    __slots__ = ('curve_type', 'function_data', 'initial_input', 'input_at_zero',)

    def __init__(self, curve_type: str, function_data: SiennaLinearFunctionData | SiennaPiecewiseStepData, initial_input: float, input_at_zero: float) -> None:
        """Store schema properties without a dynamic payload dictionary.

        :return: None.
        """
        self.curve_type: str = curve_type
        self.function_data: SiennaLinearFunctionData | SiennaPiecewiseStepData = function_data
        self.initial_input: float = initial_input
        self.input_at_zero: float = input_at_zero


def parse_sienna_average_rate_curve(data: dict[str, Any]) -> SiennaAverageRateCurve:
    """Parse declared AverageRateCurve properties into fixed slots.

    :param data: Schema-validated JSON object.
    :return: Typed AverageRateCurve object.
    """
    # concrete-nested-conversion: each declared reference is materialized explicitly.
    return SiennaAverageRateCurve(curve_type=get_required_value(data, 'curve_type', 'AverageRateCurve'), function_data=try_parse_sienna_union((parse_sienna_linear_function_data, parse_sienna_piecewise_step_data), get_required_value(data, 'function_data', 'AverageRateCurve')), initial_input=data.get('initial_input', None), input_at_zero=data.get('input_at_zero', None))

def sienna_average_rate_curve_to_json(value: SiennaAverageRateCurve) -> dict[str, Any]:
    """Write every AverageRateCurve slot to explicit schema property names.

    :param value: Typed AverageRateCurve object.
    :return: JSON object with declared schema properties.
    """
    return {'curve_type': value.curve_type, 'function_data': try_write_sienna_union((sienna_linear_function_data_to_json, sienna_piecewise_step_data_to_json), value.function_data), 'initial_input': value.initial_input, 'input_at_zero': value.input_at_zero}
