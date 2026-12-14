# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for the OpenIPSL AC2DCandDC2AC converter template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.ac2dc_and_dc2ac import build_ac2dc_and_dc2ac_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_ac2dc_and_dc2ac_default_equilibrium() -> None:
    """Default build initializes at exact equilibrium matching OpenIPSL start values.

    :return: None.
    """
    template: RmsModelTemplate = build_ac2dc_and_dc2ac_template(VarFactory())
    assert template.tpe == DeviceType.VscDevice
    block: Block = template.block
    expected_refs: set[VarPowerFlowReferenceType] = set((
        VarPowerFlowReferenceType.Vmf,
        VarPowerFlowReferenceType.Vaf,
        VarPowerFlowReferenceType.Vmt,
        VarPowerFlowReferenceType.Vat,
        VarPowerFlowReferenceType.Pf,
        VarPowerFlowReferenceType.Qf,
        VarPowerFlowReferenceType.Pt,
        VarPowerFlowReferenceType.Qt,
    ))
    assert expected_refs.issubset(set(block.external_mapping.keys()))

    values: dict[int, float] = initialized_values(block)
    state_residuals: list[float] = [eq.eval_uid(values) for eq in block.state_eqs]
    alg_residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(state_residuals, 0.0, atol=1e-9)
    np.testing.assert_allclose(alg_residuals, 0.0, atol=1e-9)

    # Check OpenIPSL analytical no-load values: Vc0 = 3*sqrt(6)*V_b/pi, Vmotor0 = 3*sqrt(3)/(2*pi)*m0.
    vc_var = block.out_vars[4]
    vmt_var = block.in_vars[2]
    assert values[vc_var.uid] == pytest.approx(3.0 * math.sqrt(6.0) * 400e3 / math.pi, rel=1e-12)
    assert values[vmt_var.uid] == pytest.approx(3.0 * math.sqrt(3.0) / (2.0 * math.pi) * 0.1, rel=1e-12)


def test_ac2dc_and_dc2ac_loaded_equilibrium_and_power_balance() -> None:
    """Loaded motor operating point satisfies DC-link KVL, KCL, and power balance.

    :return: None.
    """
    v_b: float = 400.0
    s_b: float = 100e3
    rdc: float = 0.05
    ron: float = 1e-5
    m0: float = 0.5
    vm_grid: float = 0.98
    p_motor_pu: float = 0.25

    template: RmsModelTemplate = build_ac2dc_and_dc2ac_template(
        VarFactory(),
        Rdc=rdc,
        Ldc=0.002,
        Cdc=0.01,
        m0=m0,
        S_b=s_b,
        V_b=v_b,
        Ron=ron,
    )
    block: Block = template.block
    # Override initial grid voltage and motor load power (Pt = -Pmotor).
    block.init_eqs[block.external_mapping[VarPowerFlowReferenceType.Vmf]] = Const(vm_grid)
    block.init_eqs[block.external_mapping[VarPowerFlowReferenceType.Pt]] = Const(-p_motor_pu)

    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-9)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-9)

    vd0_expected: float = 3.0 * math.sqrt(6.0) * vm_grid * v_b / math.pi
    vc_expected: float = 0.5 * (
        vd0_expected + math.sqrt(vd0_expected ** 2 - 4.0 * (rdc + ron) * p_motor_pu * s_b)
    )
    i_dc_expected: float = p_motor_pu * s_b / vc_expected
    pf_expected: float = vd0_expected * i_dc_expected / s_b

    pf_var = block.external_mapping[VarPowerFlowReferenceType.Pf]
    qf_var = block.external_mapping[VarPowerFlowReferenceType.Qf]
    vc_var = block.out_vars[4]
    vmt_var = block.external_mapping[VarPowerFlowReferenceType.Vmt]

    assert values[vc_var.uid] == pytest.approx(vc_expected, rel=1e-12)
    assert values[pf_var.uid] == pytest.approx(pf_expected, rel=1e-12)
    assert values[pf_var.uid] > p_motor_pu
    assert values[qf_var.uid] == pytest.approx(0.0, abs=1e-12)
    assert values[vmt_var.uid] == pytest.approx(vc_expected * m0 / (2.0 * math.sqrt(2.0) * v_b), rel=1e-12)


def test_ac2dc_and_dc2ac_switch_blocks_reverse_current() -> None:
    """Ideal opening switch introduces off-state resistance when DC-link current is negative.

    :return: None.
    """
    rdc: float = 0.1
    ldc: float = 0.001
    ron: float = 1e-5
    goff: float = 1e-5
    template: RmsModelTemplate = build_ac2dc_and_dc2ac_template(
        VarFactory(), Rdc=rdc, Ldc=ldc, Ron=ron, Goff=goff
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    i_dc_var = block.state_vars[0]
    di_dt_eq = block.state_eqs[0]
    vc_val: float = values[block.state_vars[1].uid]
    vd0_val: float = vc_val  # At default Vmf=1, Vd0 == Vc0.

    # Positive current: switch closed (Ron).
    values[i_dc_var.uid] = 5.0
    expected_pos: float = (vd0_val - (rdc + ron) * 5.0 - vc_val) / ldc
    assert di_dt_eq.eval_uid(values) == pytest.approx(expected_pos, rel=1e-12)

    # Negative current: switch open (1 / Goff).
    values[i_dc_var.uid] = -2.0
    expected_neg: float = (vd0_val - (rdc + 1.0 / goff) * (-2.0) - vc_val) / ldc
    assert di_dt_eq.eval_uid(values) == pytest.approx(expected_neg, rel=1e-12)


def test_ac2dc_and_dc2ac_zero_time_constants_and_validation() -> None:
    """Zero Ldc and Cdc reduce to algebraic equations and invalid inputs raise ValueError.

    :return: None.
    """
    alg_template: RmsModelTemplate = build_ac2dc_and_dc2ac_template(VarFactory(), Ldc=0.0, Cdc=0.0)
    alg_block: Block = alg_template.block
    assert len(alg_block.state_vars) == 0
    assert len(alg_block.state_eqs) == 0
    assert len(alg_block.algebraic_vars) == 6
    assert len(alg_block.algebraic_eqs) == 6

    values: dict[int, float] = initialized_values(alg_block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in alg_block.algebraic_eqs], 0.0, atol=1e-9)

    with pytest.raises(ValueError):
        build_ac2dc_and_dc2ac_template(VarFactory(), Rdc=-0.1)
    with pytest.raises(ValueError):
        build_ac2dc_and_dc2ac_template(VarFactory(), S_b=0.0)
    with pytest.raises(ValueError):
        build_ac2dc_and_dc2ac_template(VarFactory(), Goff=0.0)
    with pytest.raises(ValueError):
        build_ac2dc_and_dc2ac_template(VarFactory(), Ldc=float("nan"))
