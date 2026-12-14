# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Equilibrium and discrete tap-stepping checks for the OpenIPSL ULTC template."""
from __future__ import annotations

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.common.voltage_source_template import VoltageSourceBuild
from VeraGridEngine.Templates.Rms.transformers.ultc import build_ultc_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.procedural_logic import (DelayedStepControlLogic, ProceduralExpressionMode,
                                                    build_procedural_logic_entry, procedural_logic_entry_to_dict)
from VeraGridEngine.enumerations import DeviceType, RmsInitializationMethod, VarPowerFlowReferenceType
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem


def _resolved_bindings(block: Block) -> dict[int, float]:
    """Resolve parameters, mode defaults and initial equations for a standalone block.

    :param block: ULTC symbolic block.
    :return: Numeric values keyed by variable UID.
    """
    bindings: dict[int, float] = dict()
    expressions: dict[Var, object] = dict(block.parameters)
    expressions.update(block.event_dict)
    expressions.update(block.mode_dict)
    expressions.update(block.init_eqs)
    iteration: int
    for iteration in range(len(expressions) + 1):
        variable: Var
        expression: object
        for variable, expression in expressions.items():
            if variable.uid not in bindings and all(item.uid in bindings for item in expression.get_vars()):
                bindings[variable.uid] = expression.eval_uid(bindings)
            else:
                pass
    assert all(variable.uid in bindings for variable in expressions)
    return bindings


def test_ultc_equilibrium_and_validation() -> None:
    """Default ULTC template initializes at equilibrium and validates parameters.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    template: RmsModelTemplate = build_ultc_template(vf)
    assert template.tpe == DeviceType.Transformer2WDevice
    block: Block = template.block
    assert len(block.state_eqs) == 0

    bindings: dict[int, float] = _resolved_bindings(block)
    tap_var: Var = next(variable for variable in block.algebraic_vars if variable.name == 'm')
    assert bindings[tap_var.uid] == pytest.approx(1.0375)

    # Set an ideal power-flow operating point matching n.v = m0 * p.v and Pf + Pt = 0.
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.1
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.0375
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vat].uid] = 0.1
    bindings[block.external_mapping[VarPowerFlowReferenceType.Pf].uid] = 0.5
    bindings[block.external_mapping[VarPowerFlowReferenceType.Pt].uid] = -0.5
    bindings[block.external_mapping[VarPowerFlowReferenceType.Qf].uid] = 0.2
    bindings[block.external_mapping[VarPowerFlowReferenceType.Qt].uid] = -0.2

    residuals: list[float] = [equation.eval_uid(bindings) for equation in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    with pytest.raises(ValueError):
        build_ultc_template(VarFactory(), Ttap=0.0)
    with pytest.raises(ValueError):
        build_ultc_template(VarFactory(), m0=1.2)
    with pytest.raises(ValueError):
        build_ultc_template(VarFactory(), vlow=1.08, vhigh=1.04)


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
def test_ultc_delay_pauses_and_source_lower_limit(mode: ProceduralExpressionMode) -> None:
    """The timer retains elapsed time and the source permits its last lower step."""
    vf: VarFactory = VarFactory()
    block: Block = build_ultc_template(vf, m0=1., Ttap=.2, vlow=1.02, vhigh=1.06,
                                       m_min=.9, m_max=1.1, m_step=.05).block
    logic: DelayedStepControlLogic = block.procedural_logic[0]
    restored: DelayedStepControlLogic = build_procedural_logic_entry(procedural_logic_entry_to_dict(logic))
    assert restored.pause_timer
    assert logic.remap(dict()).pause_timer
    block.procedural_logic.clear()
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    bindings: dict[int, float] = _resolved_bindings(block)
    state: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    params: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_event_params.items():
        params[index] = bindings.get(uid, 0.)
    voltage: Var = block.external_mapping[VarPowerFlowReferenceType.Vmt]
    logic.bind(problem, expression_mode=mode)
    state[problem.uid2idx_vars[voltage.uid]] = 1.
    logic.commit_boundary(0., state, params)
    logic.commit_boundary(.1, state, params)
    state[problem.uid2idx_vars[voltage.uid]] = 1.04
    logic.commit_boundary(.1, state, params)
    logic.commit_boundary(.4, state, params)
    state[problem.uid2idx_vars[voltage.uid]] = 1.
    logic.commit_boundary(.4, state, params)
    assert logic.get_next_forced_event_time(.4, .6) == pytest.approx(.5)
    logic.commit_boundary(.5, state, params)
    assert params[logic.output_idx] == pytest.approx(4.)
    state[problem.uid2idx_vars[voltage.uid]] = 1.1
    logic.commit_boundary(.5, state, params)
    logic.commit_boundary(.7, state, params)
    logic.commit_boundary(.9, state, params)
    logic.commit_boundary(1.1, state, params)
    logic.commit_boundary(1.3, state, params)
    assert params[logic.output_idx] == pytest.approx(0.)
    tap: float = bindings[next(variable.uid for variable in block.event_dict if variable.name == 'm_base')]
    assert tap == pytest.approx(.85)


@pytest.mark.parametrize('pause', (False, True))
def test_ultc_discrete_tap_stepping_in_two_bus_rms(pause: bool) -> None:
    """ULTC steps up after Ttap when Vmt < vlow and stops once inside deadband.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.0)
    bus_from: gce.Bus = gce.Bus(name='Primary', Vnom=110.0, is_slack=True)
    bus_to: gce.Bus = gce.Bus(name='Secondary', Vnom=110.0)
    grid.add_bus(bus_from)
    grid.add_bus(bus_to)

    gen: gce.Generator = gce.Generator(name='SlackGen', P=10.0, vset=1.0)
    grid.add_generator(bus_from, gen)
    gen.rms_template = VoltageSourceBuild(grid.var_factory, name='SlackVoltageSource')
    grid.add_rms_model(gen.rms_template)
    load: gce.Load = gce.Load(name='Load', P=10.0, Q=2.0)
    grid.add_load(bus_to, load)

    trafo: gce.Transformer2W = gce.Transformer2W(
        bus_from=bus_from,
        bus_to=bus_to,
        name='ULTC_Trafo',
        r=0.0,
        x=1e-6,
        tap_module=1.0,
    )
    grid.add_transformer2w(trafo)

    pf_res: gce.PowerFlowDriver = gce.power_flow(
        grid,
        options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=50, use_stored_guess=False),
    )
    assert pf_res.converged

    ultc_template: RmsModelTemplate = build_ultc_template(
        grid.var_factory,
        name='ULTC_Test',
        m0=1.0,
        Ttap=0.2,
        vlow=1.02,
        vhigh=1.06,
        m_max=1.1,
        m_min=0.9,
        m_step=0.025,
    )
    trafo.rms_template = ultc_template
    grid.add_rms_model(ultc_template)

    options: RmsOptions = RmsOptions(
        time_step=0.02,
        simulation_time=0.8 if pause else 0.5,
        max_iter=30,
        tolerance=1e-9,
        initialization_method=RmsInitializationMethod.Explicit,
        verbose=0,
    )
    problem: RmsProblemDae = RmsProblemDae(
        grid=grid,
        options=options,
        pf_results=pf_res,
    )
    group: RmsEventsGroup = RmsEventsGroup(name='ULTC_Events')
    grid.add_rms_events_group(group)
    if pause:
        voltage_setpoint: Var = next(variable for child in gen.rms_model.get_all_blocks()
                                     for variable in child.event_dict if variable.name == 'Vg0')
        grid.add_rms_event(gce.RmsEvent(device=gen, parameter=voltage_setpoint, time=.1, value=1.04,
                                        group=group, force_step_alignment=True))
        grid.add_rms_event(gce.RmsEvent(device=gen, parameter=voltage_setpoint, time=.4, value=1.,
                                        group=group, force_step_alignment=True))
    else:
        pass
    problem.set_events_group(group)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem,
        t0=0.0,
        t_end=0.8 if pause else 0.5,
        h=0.02,
        max_iter=30,
        tolerance=1e-9,
    )
    t_arr: np.ndarray
    y_arr: np.ndarray
    initialized: bool
    converged: bool
    t_arr, y_arr, initialized, converged = solver.simulate()
    assert initialized and converged

    vmt_var: Var = trafo.rms_model.external_mapping[VarPowerFlowReferenceType.Vmt]
    tap_var: Var = next(variable for variable in trafo.rms_model.algebraic_vars if variable.name == 'm')
    vmt_idx: int = problem.uid2idx_vars[vmt_var.uid]
    tap_idx: int = problem.uid2idx_vars[tap_var.uid]

    # The paused scenario accumulates delay on both sides of the voltage event.
    pre_mask: np.ndarray = t_arr <= (0.50 if pause else 0.2201)
    np.testing.assert_allclose(y_arr[pre_mask, tap_idx], 1.0, atol=1e-9)
    if not pause:
        np.testing.assert_allclose(y_arr[pre_mask, vmt_idx], 1.0, atol=1e-9)
    else:
        pass

    # The first tap brings Vmt inside the band, preventing further steps.
    post_mask: np.ndarray = t_arr >= (0.54 if pause else 0.239)
    np.testing.assert_allclose(y_arr[post_mask, tap_idx], 1.025, atol=1e-9)
    np.testing.assert_allclose(y_arr[post_mask, vmt_idx], 1.025, atol=1e-9)
