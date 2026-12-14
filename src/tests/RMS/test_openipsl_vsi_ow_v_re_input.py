# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Voltage source with externally controlled virtual resistance."""
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.vsi_ow_v_re_input import build_vsi_ow_v_re_input_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from tests.RMS.test_openipsl_v_source_io import _resolve_v_source_io_equilibrium


@pytest.mark.parametrize('absolute', (False, True))
def test_virtual_resistance_changes_source_voltage_equations(absolute: bool) -> None:
    """The resistance enters both impedance equations and starts at zero.

    :param absolute: Select absolute or incremental voltage inputs.
    :return: None.
    """
    block: Block = build_vsi_ow_v_re_input_template(
        VarFactory(), S_b=100e6, M_b=80e6, use_phasor_input=absolute).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1.02, .15, .3, .08)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0., atol=1e-12)
    values[block.in_vars[4].uid] = .08
    current_real: float = values[block.external_mapping[VarPowerFlowReferenceType.Ir].uid]
    current_imag: float = values[block.external_mapping[VarPowerFlowReferenceType.Ii].uid]
    assert block.algebraic_eqs[2].eval_uid(values) == pytest.approx(-.1 * current_real)
    assert block.algebraic_eqs[3].eval_uid(values) == pytest.approx(-.1 * current_imag)


def test_incremental_mode_reports_polar_increments_separately() -> None:
    """The incremental mode exposes the source's polar and rectangular conventions.

    :return: None.
    """
    block: Block = build_vsi_ow_v_re_input_template(VarFactory(), use_phasor_input=False).block
    values: dict[int, float] = _resolve_v_source_io_equilibrium(block, 1., .1, .3, .08)
    initial_magnitude: float = values[block.out_vars[0].uid]
    initial_angle: float = values[block.out_vars[1].uid]
    initial_real: float = values[block.out_vars[2].uid]
    initial_imag: float = values[block.out_vars[3].uid]
    values[block.in_vars[2].uid] = .2
    values[block.in_vars[3].uid] = .4
    values[block.out_vars[0].uid] = initial_magnitude + .2
    values[block.out_vars[1].uid] = initial_angle + .4
    values[block.out_vars[2].uid] = initial_real + .2 * np.cos(.4)
    values[block.out_vars[3].uid] = initial_imag + .2 * np.sin(.4)
    np.testing.assert_allclose([block.algebraic_eqs[index].eval_uid(values)
                                for index in (4, 5, 8, 9)], 0., atol=1e-12)
