# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL IrradianceToPower template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.irradiance_to_power import (
    build_irradiance_to_power_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.jit_compiler import RMSCompilerVec
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.Utils.procedural_logic import (BlockProceduralLogicUpdater, ScheduledBoundaryLogic,
                                                    build_procedural_logic_entry, procedural_logic_entry_to_dict)
from tests.RMS.test_native_turbine_governors import initialized_values
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem


def _evaluate_pv_power(
    block: Block,
    values: dict[int, float],
    irradiance: float,
    temperature: float,
) -> float:
    """Evaluate IrradianceToPower output for supplied irradiance and temperature.

    :param block: Compiled IrradianceToPower block.
    :param values: Parameter and initialization bindings.
    :param irradiance: Solar radiation in W/m^2.
    :param temperature: Solar array temperature in degC.
    :return: Per-unit active power output ``Ppv``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = irradiance
    bindings[block.in_vars[1].uid] = temperature
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_irradiance_to_power_equilibrium() -> None:
    """Default template builds cleanly and initializes at STC with zero residuals."""
    block: Block = build_irradiance_to_power_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.9 * 1000.0 / 100000000.0)


@pytest.mark.parametrize(
    'irradiance,temperature,expected',
    (
        (1000.0, 25.0, 0.9),
        (500.0, 25.0, 0.45),
        (800.0, 26.0, 0.9 * 0.8 * (1.0 - 0.48)),
        (0.0, 30.0, 0.0),
    ),
)
def test_irradiance_to_power_characteristic(
    irradiance: float,
    temperature: float,
    expected: float,
) -> None:
    """Output matches the exact irradiance and temperature derating equation."""
    block: Block = build_irradiance_to_power_template(
        VarFactory(),
        M_b=1000.0,
        Ypv=1000.0,
        Tcstc=25.0,
        fpv=0.9,
        ap=-0.48,
        Gtstc=1000.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert _evaluate_pv_power(block, values, irradiance, temperature) == pytest.approx(expected)


@pytest.mark.parametrize('time,irradiance,temperature', (
    (0., 600., 25.), (1., 800., 26.), (2., 1000., 27.), (3., 900., 28.), (5., 700., 30.),
))
def test_irradiance_to_power_embedded_time_tables(time: float, irradiance: float, temperature: float) -> None:
    """Embedded profiles interpolate and extrapolate as the source time tables do."""
    block: Block = build_irradiance_to_power_template(
        VarFactory(), M_b=1000., Ypv=1000., ap=-.01,
        solar_radiation_table=((1., 800.), (2., 1000.), (4., 800.)),
        solar_temperature_table=((0., 25.), (2., 27.))).block
    assert not block.in_vars
    values: dict[int, float] = initialized_values(block)
    output_eq: BinOp = block.algebraic_eqs[0]
    clock: Var = next(variable for variable in output_eq.get_vars() if variable.name == 'glob_time')
    values[clock.uid] = time
    assert output_eq.right.eval_uid(values) == pytest.approx(.9 * irradiance / 1000. * (1. - .01 * (temperature - 25.)))
    assert values[block.out_vars[0].uid] == pytest.approx(.9 * .6)


def test_irradiance_single_point_and_external_profile() -> None:
    """A one-row profile stays constant while the other signal remains an input."""
    block: Block = build_irradiance_to_power_template(
        VarFactory(), M_b=1000., Ypv=1000., solar_radiation_table=((0., 500.),)).block
    assert len(block.in_vars) == 1
    assert block.in_vars[0].name.startswith('SolarArrayTemperature_')
    values: dict[int, float] = initialized_values(block)
    assert values[block.out_vars[0].uid] == pytest.approx(.45)
    with pytest.raises(ValueError, match='at most twice'):
        build_irradiance_to_power_template(VarFactory(), solar_radiation_table=((0., 1.), (0., 2.), (0., 3.)))


@pytest.mark.parametrize('time,expected', ((.5, 0.), (.999, 0.), (1., .9), (1.5, 2.25), (2., 3.6), (3., 6.3)))
def test_irradiance_discontinuous_table_and_event_schedule(time: float, expected: float) -> None:
    """Repeated knots jump to their right-hand value and force solver boundaries."""
    block: Block = build_irradiance_to_power_template(
        VarFactory(), M_b=1000., Ypv=1000., Gtstc=1., ap=0.,
        solar_radiation_table=((0., 0.), (1., 0.), (1., 1.), (2., 4.)),
        solar_temperature_table=((0., 25.),)).block
    values: dict[int, float] = initialized_values(block)
    equation: BinOp = block.algebraic_eqs[0]
    clock: Var = next(variable for variable in equation.get_vars() if variable.name == 'glob_time')
    values[clock.uid] = time
    assert equation.right.eval_uid(values) == pytest.approx(expected)
    logic: ScheduledBoundaryLogic = block.procedural_logic[0]
    assert logic.get_next_forced_event_time(.7, 1.4) == pytest.approx(1.)
    assert logic.get_next_forced_event_time(1., 1.9) is None
    restored: ScheduledBoundaryLogic = build_procedural_logic_entry(procedural_logic_entry_to_dict(logic))
    assert restored.times == (0., 1., 2.)
    assert restored.remap(dict()).times == restored.times


def test_irradiance_tables_compile_with_runtime_time() -> None:
    """The vectorized RMS residual evaluates the supplied profiles at runtime."""
    block: Block = build_irradiance_to_power_template(
        VarFactory(), M_b=1000., Ypv=1000., ap=0.,
        solar_radiation_table=((0., 500.), (1., 500.), (1., 1000.), (2., 1000.)),
        solar_temperature_table=((0., 25.),)).block
    output: Var = block.out_vars[0]
    equation: BinOp = block.algebraic_eqs[0]
    clock: Var = next(variable for variable in equation.get_vars() if variable.name == 'glob_time')
    parameters: list[Var] = list(block.event_dict)
    names: dict[int, str] = dict(((output.uid, 'vars[0]'), (clock.uid, 'glob_time')))
    for index, parameter in enumerate(parameters):
        names[parameter.uid] = 'vprms[' + str(index) + ']'
    compiler: RMSCompilerVec = RMSCompilerVec(variables=list((output,)), diff_vars=list(), v_params=parameters,
                                              c_params=list(), compiler_names_dict=names)
    runtime = compiler.compile_rhs(list((equation,)), 'irradiance_table_runtime')
    bindings: dict[int, float] = initialized_values(block)
    parameter_values: np.ndarray = np.array([[bindings[parameter.uid]] for parameter in parameters])
    empty: np.ndarray = np.empty((0, 1))
    assert runtime(np.zeros((1, 1)), empty, parameter_values, empty, .9)[0, 0] == pytest.approx(-.45)
    assert runtime(np.zeros((1, 1)), empty, parameter_values, empty, 1.)[0, 0] == pytest.approx(-.9)


def test_irradiance_table_boundaries_reach_the_solver_dispatcher() -> None:
    """The normal procedural dispatcher requests the next profile knot."""
    vf: VarFactory = VarFactory()
    block: Block = build_irradiance_to_power_template(
        vf, solar_radiation_table=((0., 0.), (1., 0.), (1., 1.), (2., 4.))).block
    logic: ScheduledBoundaryLogic = block.procedural_logic[0]
    block.procedural_logic.clear()
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    dispatcher: BlockProceduralLogicUpdater = BlockProceduralLogicUpdater(problem, list((logic,)))
    assert dispatcher.get_next_forced_event_time(.7, 1.4) == pytest.approx(1.)
