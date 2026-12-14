# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM GridFrequencyStep voltage source."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_grid_frequency_step import (
    build_cigre_gfm_grid_frequency_step_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _bind_time(block: Block, values: dict[int, float], t_val: float) -> dict[int, float]:
    """Return bindings with ``glob_time`` set to ``t_val``.

    :param block: Symbolic DAE block.
    :param values: Base variable bindings indexed by UID.
    :param t_val: Simulation time in seconds.
    :return: Updated bindings dictionary.
    """
    bindings: dict[int, float] = dict(values)
    for eq in block.state_eqs:
        for var in eq.get_vars():
            if var.name == "glob_time":
                bindings[var.uid] = t_val
            else:
                pass
    return bindings


def test_grid_frequency_step_initialization() -> None:
    """The template builds with 3-phase ports and initializes cleanly.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_grid_frequency_step_template(VarFactory())
    assert template.tpe == DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.in_vars) == 3
    assert len(block.out_vars) == 3
    assert len(block.state_vars) == 3
    assert len(block.algebraic_vars) == 3
    assert VarPowerFlowReferenceType.v_A in block.external_mapping
    assert VarPowerFlowReferenceType.i_C in block.external_mapping

    values: dict[int, float] = _bind_time(block, initialized_values(block), 0.0)
    alg_res: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(alg_res, 0.0, atol=1e-9)
    state_derivs: list[float] = [float(eq.eval_uid(values)) for eq in block.state_eqs]
    np.testing.assert_allclose(state_derivs, 2.0 * math.pi * 60.0, rtol=1e-9)


def test_grid_frequency_step_before_and_after_step() -> None:
    """Angle derivatives step from 2*pi*fnorm to 2*pi*(fnorm + deltaF) at FstepTime.

    :return: None.
    """
    f_step_time: float = 2.5
    f_norm: float = 60.0
    delta_f: float = -0.5
    block: Block = build_cigre_gfm_grid_frequency_step_template(
        VarFactory(), FstepTime=f_step_time, fnorm=f_norm, deltaF=delta_f
    ).block
    base_values: dict[int, float] = initialized_values(block)

    before: dict[int, float] = _bind_time(block, base_values, f_step_time - 0.1)
    after: dict[int, float] = _bind_time(block, base_values, f_step_time + 0.1)

    np.testing.assert_allclose(
        [float(eq.eval_uid(before)) for eq in block.state_eqs],
        2.0 * math.pi * f_norm,
        rtol=1e-9,
    )
    np.testing.assert_allclose(
        [float(eq.eval_uid(after)) for eq in block.state_eqs],
        2.0 * math.pi * (f_norm + delta_f),
        rtol=1e-9,
    )
