# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL Solar.PSAT.ConstantPQPV.PV1 template."""
from __future__ import annotations

import math

import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.synchronous_machines.gencls_rms_template import get_gencls_rms_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.psat_pv1 import build_psat_pv1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _initialize_standalone_pv1(
        block: Block,
        vm_val: float,
        va_val: float,
        p_val: float,
        q_val: float,
) -> dict[int, float]:
    """Evaluate event_dict and init_eqs in dependency order for standalone checks.

    :param block: PV1 symbolic block.
    :param vm_val: Terminal voltage magnitude in p.u.
    :param va_val: Terminal voltage angle in rad.
    :param p_val: Active power in system p.u.
    :param q_val: Reactive power in system p.u.
    :return: Mapping from variable UID to initialized float value.
    """
    values: dict[int, float] = dict()
    values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] = vm_val
    values[block.external_mapping[VarPowerFlowReferenceType.Va].uid] = va_val
    values[block.external_mapping[VarPowerFlowReferenceType.P].uid] = p_val
    values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] = q_val

    param: Var
    expr: Expr
    for param, expr in block.event_dict.items():
        if isinstance(expr, Const):
            values[param.uid] = float(expr.value)
        else:
            values[param.uid] = float(expr.eval_uid(values))

    var: Var
    init_expr: Expr
    for var, init_expr in block.init_eqs.items():
        values[var.uid] = float(init_expr.eval_uid(values))
    return values


def test_psat_pv1_builds_and_reduces_zero_time_constants() -> None:
    """Default build has three states; zero Td/Tq keeps only integrator state x.

    :return: None.
    """
    template: RmsModelTemplate = build_psat_pv1_template(VarFactory())
    assert template.tpe == DeviceType.GeneratorDevice
    assert len(template.block.state_vars) == 3
    assert len(template.block.state_eqs) == 3
    assert len(template.block.algebraic_vars) == 9
    assert len(template.block.algebraic_eqs) == 9

    reduced: RmsModelTemplate = build_psat_pv1_template(VarFactory(), Td=0.0, Tq=0.0)
    assert len(reduced.block.state_vars) == 1
    assert len(reduced.block.state_eqs) == 1
    assert len(reduced.block.algebraic_vars) == 11
    assert len(reduced.block.algebraic_eqs) == 11

    with pytest.raises(ValueError):
        build_psat_pv1_template(VarFactory(), vref=0.0)


def test_psat_pv1_standalone_equilibrium_and_pi_voltage_response() -> None:
    """Equilibrium residuals vanish and voltage step excites PI controller and currents.

    :return: None.
    """
    td: float = 0.15
    tq: float = 0.15
    ki: float = 50.9005
    kp: float = 0.0868
    vm_0: float = 1.00018548610126
    va_0: float = -0.0000253046024029618
    p_0: float = 0.4
    q_0: float = 0.3

    block: Block = build_psat_pv1_template(
        VarFactory(), v_0=vm_0, angle_0=va_0, P_0=p_0, Q_0=q_0,
        Td=td, Tq=tq, Ki=ki, Kp=kp,
    ).block
    values: dict[int, float] = _initialize_standalone_pv1(block, vm_0, va_0, p_0, q_0)

    state_residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.state_eqs]
    alg_residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(state_residuals, 0.0, atol=1e-12)
    np.testing.assert_allclose(alg_residuals, 0.0, atol=1e-12)

    # Apply a -0.05 p.u. terminal voltage step and check PI controller and current derivatives.
    vm_step: float = vm_0 - 0.05
    vd_step: float = -vm_step * math.sin(va_0)
    vq_step: float = vm_step * math.cos(va_0)
    v_step: float = math.hypot(vd_step, vq_step)
    v_err: float = vm_0 - v_step
    qref_step: float = q_0 + kp * v_err
    v_sq_step: float = vd_step * vd_step + vq_step * vq_step
    idref_step: float = (vq_step * qref_step + p_0 * vd_step) / v_sq_step
    iqref_step: float = (-vd_step * qref_step + p_0 * vq_step) / v_sq_step

    x_var: Var = block.state_vars[0]
    id_var: Var = block.state_vars[1]
    iq_var: Var = block.state_vars[2]
    expected_dx: float = ki * v_err
    expected_did: float = (idref_step - values[id_var.uid]) / td
    expected_diq: float = (iqref_step - values[iq_var.uid]) / tq

    values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] = vm_step
    values[block.algebraic_vars[2].uid] = qref_step
    values[block.algebraic_vars[3].uid] = vd_step
    values[block.algebraic_vars[4].uid] = vq_step
    values[block.algebraic_vars[5].uid] = v_step
    values[block.algebraic_vars[7].uid] = idref_step
    values[block.algebraic_vars[8].uid] = iqref_step

    assert values[x_var.uid] == pytest.approx(q_0, rel=1e-12)
    assert float(block.state_eqs[0].eval_uid(values)) == pytest.approx(expected_dx, rel=1e-12)
    assert float(block.state_eqs[1].eval_uid(values)) == pytest.approx(expected_did, rel=1e-12)
    assert float(block.state_eqs[2].eval_uid(values)) == pytest.approx(expected_diq, rel=1e-12)


def test_psat_pv1_grid_equilibrium_with_power_flow() -> None:
    """PV1 attached to a VeraGrid generator initializes at exact DAE equilibrium.

    :return: None.
    """
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0, fbase=60.0)
    bus0: vg.Bus = vg.Bus(name="Bus0", Vnom=110.0, is_slack=True)
    bus1: vg.Bus = vg.Bus(name="Bus1", Vnom=110.0)
    for bus in (bus0, bus1):
        initialize_bus_rms(bus, vf=grid.var_factory)
        grid.add_bus(bus)

    line: vg.Line = vg.Line(name="L01", bus_from=bus0, bus_to=bus1, r=0.01, x=0.05, b=0.0, rate=200.0)
    grid.add_line(line)
    load: vg.Load = vg.Load(name="Load1", P=80.0, Q=30.0)
    grid.add_load(bus=bus1, api_obj=load)

    slack_gen: vg.Generator = vg.Generator(name="SlackGen", P=40.0, vset=1.0, Snom=200.0, freq=60.0)
    pv_gen: vg.Generator = vg.Generator(name="PVGen_PV1", P=40.0, vset=1.0, Snom=100.0, freq=60.0)
    grid.add_generator(bus=bus0, api_obj=slack_gen)
    grid.add_generator(bus=bus1, api_obj=pv_gen)

    set_rms_model(line, get_line_rms_template(grid.var_factory, name=line.name).block, grid.var_factory)
    set_rms_model(load, get_load_rms_template(grid.var_factory, name=load.name).block, grid.var_factory)
    set_rms_model(slack_gen, get_gencls_rms_template(grid.var_factory, name=slack_gen.name).block, grid.var_factory)
    set_rms_model(pv_gen, build_psat_pv1_template(grid.var_factory, name=pv_gen.name).block, grid.var_factory)
    grid.add_rms_events_group(vg.RmsEventsGroup(name="Base"))

    pf = vg.power_flow(grid, vg.PowerFlowOptions(tolerance=1e-10))
    assert pf.converged
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf, logger=vg.Logger())
    problem.set_events_group(grid.rms_events_groups[0])
    x0: np.ndarray = problem.get_x0()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.r_[problem.rhs_state(x0, dx), problem.rhs_algebraic(x0, dx)]
    assert np.abs(residual).max() < 1e-9
