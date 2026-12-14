# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM GridWithFault voltage-dip source."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_grid_with_fault import (
    build_cigre_gfm_grid_with_fault_template,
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
    for eq in list(block.state_eqs) + list(block.algebraic_eqs):
        for var in eq.get_vars():
            if var.name == "glob_time":
                bindings[var.uid] = t_val
            else:
                pass
    return bindings


def test_grid_with_fault_equilibrium() -> None:
    """The template builds with 3-phase ports and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_grid_with_fault_template(VarFactory())
    assert template.tpe == DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.in_vars) == 3
    assert len(block.out_vars) == 3
    assert len(block.state_vars) == 1
    assert len(block.algebraic_vars) == 3
    assert VarPowerFlowReferenceType.v_A in block.external_mapping
    assert VarPowerFlowReferenceType.i_C in block.external_mapping

    values: dict[int, float] = _bind_time(block, initialized_values(block), 0.0)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-9)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-9)


def test_grid_with_fault_dip_and_recovery() -> None:
    """Amplitude lag drives down during the fault window and recovers afterward.

    :return: None.
    """
    v_grid: float = 1.0
    v_fault: float = 0.7
    t_fault: float = 5.0
    dur: float = 0.1
    block: Block = build_cigre_gfm_grid_with_fault_template(
        VarFactory(), Vgrid=v_grid, FaultVoltage=v_fault, FaultTime=t_fault, FaultDuration=dur
    ).block
    base_values: dict[int, float] = initialized_values(block)

    during: dict[int, float] = _bind_time(block, base_values, t_fault + 0.05)
    assert float(block.state_eqs[0].eval_uid(during)) == pytest.approx((v_fault - v_grid) / 0.0001, rel=1e-9)

    after: dict[int, float] = _bind_time(block, base_values, t_fault + dur + 0.05)
    assert float(block.state_eqs[0].eval_uid(after)) == pytest.approx(0.0, abs=1e-9)
