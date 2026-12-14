# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM EMTPGrid three-phase Thevenin source."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_emtp_grid import (
    build_cigre_gfm_emtp_grid_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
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


def test_emtp_grid_equilibrium_and_interface() -> None:
    """The template builds with 3-phase ports and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_emtp_grid_template(VarFactory())
    assert template.tpe == DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.in_vars) == 3
    assert len(block.out_vars) == 3
    assert len(block.state_vars) == 6
    assert len(block.state_eqs) == 6
    assert VarPowerFlowReferenceType.v_A in block.external_mapping
    assert VarPowerFlowReferenceType.i_C in block.external_mapping

    values: dict[int, float] = _bind_time(block, initialized_values(block), 0.0)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.state_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-9)


def test_emtp_grid_thevenin_dynamics() -> None:
    """State derivatives match the lag and RL branch equations.

    :return: None.
    """
    v_base: float = 6500.0
    freq: float = 60.0
    r_pos: float = 0.2
    x_pos: float = 3.0
    block: Block = build_cigre_gfm_emtp_grid_template(
        VarFactory(), Vbase=v_base, f=freq, Rpos=r_pos, Xpos=x_pos
    ).block

    # Evaluate at quarter-cycle of phase B (t = 1 / (4 * f)) where sin(2*pi*f*t) = 1.
    t_quarter: float = 1.0 / (4.0 * freq)
    bindings: dict[int, float] = _bind_time(block, initialized_values(block), t_quarter)

    # Perturb phase-B injected current to 10 A and terminal voltage to 0 V.
    v_b: Var = block.in_vars[1]
    i_b: Var = block.out_vars[1]
    bindings[v_b.uid] = 0.0
    bindings[i_b.uid] = 10.0

    # At t=0, e_B(0) = 0; at t=1/(4f), u_B = sqrt(2/3)*Vbase, so de_B/dt = u_B / 0.0001.
    v_peak: float = math.sqrt(2.0 / 3.0) * v_base
    expected_de_b: float = v_peak / 0.0001
    l_pos: float = x_pos / (2.0 * math.pi * freq)
    expected_di_b: float = (0.0 - 0.0 - r_pos * 10.0) / l_pos

    assert float(block.state_eqs[2].eval_uid(bindings)) == pytest.approx(expected_de_b, rel=1e-9)
    assert float(block.state_eqs[3].eval_uid(bindings)) == pytest.approx(expected_di_b, rel=1e-9)
