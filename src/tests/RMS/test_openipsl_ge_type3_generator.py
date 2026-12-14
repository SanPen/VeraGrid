# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 wind generator model."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_generator import (
    build_ge_type3_generator_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _solve_generator_init(
        block: Block,
        vm: float,
        va: float,
        pg: float,
        qg: float,
) -> dict[int, float]:
    """Resolve generator initialization from a supplied power-flow operating point.

    :param block: Generator symbolic block.
    :param vm: Terminal voltage magnitude in pu.
    :param va: Terminal voltage angle in rad.
    :param pg: Active power injection on system base in pu.
    :param qg: Reactive power injection on system base in pu.
    :return: Bindings dictionary indexed by variable UID.
    """
    values: dict[int, float] = dict()
    values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] = vm
    values[block.external_mapping[VarPowerFlowReferenceType.Va].uid] = va
    values[block.external_mapping[VarPowerFlowReferenceType.P].uid] = pg
    values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] = qg

    expressions: dict[Var, Expr] = dict(block.parameters)
    expressions.update(block.event_dict)
    expressions.update(block.init_eqs)
    for _ in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in values and all(item.uid in values for item in expression.get_vars()):
                values[variable.uid] = expression.eval_uid(values)
            else:
                pass
    assert all(variable.uid in values for variable in expressions)
    return values


@pytest.mark.parametrize(
    'vm,va,pg,qg,gen_base,sys_base,lpp',
    (
        (1.0, 0.0, 0.5, 0.1, 1.0, 1.0, 1.0),
        (1.03, 0.25, 0.8, -0.15, 50e6, 100e6, 0.2),
        (0.96, -0.3, 0.4, 0.2, 2.0, 1.0, 0.8),
    ),
)
def test_generator_power_flow_equilibrium(
        vm: float,
        va: float,
        pg: float,
        qg: float,
        gen_base: float,
        sys_base: float,
        lpp: float,
) -> None:
    """Generator initializes at exact equilibrium for arbitrary power-flow points."""
    template = build_ge_type3_generator_template(
        VarFactory(), GEN_base=gen_base, SYS_base=sys_base, Lpp=lpp,
    )
    assert template.tpe is DeviceType.GeneratorDevice
    block: Block = template.block
    values: dict[int, float] = _solve_generator_init(block, vm, va, pg, qg)

    assert len(block.state_vars) == 3
    assert len(block.diff_vars) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(vm)
    assert values[block.out_vars[1].uid] == pytest.approx(pg * sys_base / gen_base)
    assert values[block.out_vars[2].uid] == pytest.approx(qg * sys_base / gen_base)
    assert values[block.out_vars[3].uid] == pytest.approx(va)


def test_generator_lags_and_pll_rate_limit() -> None:
    """Verify 0.01 s converter lags and PLL +/-0.1*omega_0 rate saturation."""
    freq: float = 60.0
    omega_0: float = 2.0 * math.pi * freq
    block: Block = build_ge_type3_generator_template(VarFactory(), freq=freq, Kpllp=100.0).block
    values: dict[int, float] = _solve_generator_init(block, 1.0, 0.0, 0.5, 0.0)

    # Perturb Efd by +0.1, Ipcmd by -0.05, and Va by +0.5 rad (saturates PLL at +0.1 * omega_0).
    values[block.in_vars[2].uid] += 0.1
    values[block.in_vars[3].uid] -= 0.05
    values[block.in_vars[1].uid] = 0.5
    derivs: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.state_eqs])
    np.testing.assert_allclose(derivs, [10.0, -5.0, 0.1 * omega_0], atol=1e-12)
