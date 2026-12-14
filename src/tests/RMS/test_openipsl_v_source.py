# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL VSource RMS template."""
from __future__ import annotations

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.v_source import build_v_source_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType, RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model


def _resolve_v_source_equilibrium(
    block: Block,
    vm_val: float,
    va_val: float,
    p_val: float,
    q_val: float,
) -> dict[int, float]:
    """Resolve VSource initialization values from a bus power-flow operating point.

    :param block: VSource symbolic DAE block.
    :param vm_val: Bus voltage magnitude in p.u.
    :param va_val: Bus voltage angle in rad.
    :param p_val: Injected active power in p.u.
    :param q_val: Injected reactive power in p.u.
    :return: Variable bindings indexed by UID.
    """
    vm_var: Var = block.external_mapping[VarPowerFlowReferenceType.Vm]
    va_var: Var = block.external_mapping[VarPowerFlowReferenceType.Va]
    p_var: Var = block.external_mapping[VarPowerFlowReferenceType.P]
    q_var: Var = block.external_mapping[VarPowerFlowReferenceType.Q]
    ir_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ir]
    ii_var: Var = block.external_mapping[VarPowerFlowReferenceType.Ii]

    vr: float = vm_val * float(np.cos(va_val))
    vi: float = vm_val * float(np.sin(va_val))
    v2: float = vr * vr + vi * vi
    ir_val: float = (p_val * vr + q_val * vi) / v2
    ii_val: float = (p_val * vi - q_val * vr) / v2

    values: dict[int, float] = dict((
        (vm_var.uid, vm_val),
        (va_var.uid, va_val),
        (p_var.uid, p_val),
        (q_var.uid, q_val),
        (ir_var.uid, ir_val),
        (ii_var.uid, ii_val),
    ))
    expressions: dict[Var, Expr] = dict(block.parameters)
    expressions.update(block.event_dict)
    expressions.update(block.init_eqs)
    for _iteration in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in values and all(item.uid in values for item in expression.get_vars()):
                values[variable.uid] = expression.eval_uid(values)
            else:
                pass
    assert all(variable.uid in values for variable in expressions)
    return values


def test_v_source_equilibrium_and_thevenin_law() -> None:
    """VSource initializes at zero residual and obeys machine-to-system base impedance."""
    template: RmsModelTemplate = build_v_source_template(
        VarFactory(),
        S_b=100e6,
        M_b=200e6,
        R_a=0.02,
        X_d=0.4,
    )
    assert template.tpe == DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert len(block.state_vars) == 0

    vm_val: float = 1.02
    va_val: float = 0.1
    p_val: float = 0.8
    q_val: float = 0.25
    values: dict[int, float] = _resolve_v_source_equilibrium(block, vm_val, va_val, p_val, q_val)

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Hand-check E = V + (R_a + j*X_d)/(M_b/S_b) * I_inj with CoB = 2.0.
    vr: float = vm_val * float(np.cos(va_val))
    vi: float = vm_val * float(np.sin(va_val))
    i_inj: complex = (p_val - 1j * q_val) / np.conj(complex(vr, vi))
    z_sys: complex = complex(0.02, 0.4) / 2.0
    e_expected: complex = complex(vr, vi) + z_sys * i_inj
    emag_var: Var = block.out_vars[4]
    edelta_var: Var = block.out_vars[5]
    assert values[emag_var.uid] == pytest.approx(abs(e_expected), rel=1e-12)
    assert values[edelta_var.uid] == pytest.approx(float(np.angle(e_expected)), rel=1e-12)


def test_v_source_multicircuit_initialization() -> None:
    """VSource attaches to a Generator and initializes cleanly in RmsProblemDae."""
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Slack", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    initialize_bus_rms(bus, vf=grid.var_factory)
    gen: gce.Generator = gce.Generator(name="VSourceGen", P=50.0)
    grid.add_generator(bus, gen)
    gen.rms_model = build_v_source_template(grid.var_factory).block
    set_rms_model(gen, gen.rms_model, grid.var_factory)

    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    options: RmsOptions = RmsOptions(
        time_step=0.01,
        simulation_time=0.05,
        initialization_method=RmsInitializationMethod.Explicit,
    )
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=Logger())
    assert problem is not None
