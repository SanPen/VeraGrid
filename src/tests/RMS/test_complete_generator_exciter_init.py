# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Initialization of the complete generator's exciter (rectifier balance)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as vg
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms,
    get_exciter_rms,
)
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.block import Block, Var
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model

KC: float = 0.2


def _subexciter_seed() -> tuple[sym.Expr, Var]:
    """Return the exciter-output init expression and the field-current input."""
    block: Block = get_exciter_rms(VarFactory()).block
    field_current: Var = block.in_vars[0]
    seed: sym.Expr | None = None
    variable: Var
    expression: sym.Expr
    for variable, expression in block.init_eqs.items():
        if variable.name == "y_subexciter1":
            seed = expression
        else:
            pass
    assert seed is not None
    return seed, field_current


@pytest.mark.parametrize("field_current", (0.5, 2.25, 6.0, 15.0))
def test_subexciter_seed_satisfies_rectifier_balance(field_current: float) -> None:
    """Vf = Ve * f_exc(Kc * Ifd / Ve) holds at the closed-form seed, Ve finite."""
    seed, field_input = _subexciter_seed()
    exciter_output: float = float(seed.eval(**{field_input.name: field_current}))
    assert np.isfinite(exciter_output) and exciter_output > 0.0
    commutation_index: float = KC * field_current / exciter_output
    rectifier: float = float(sym.f_exc(sym.Const(commutation_index)).eval())
    assert exciter_output * rectifier == pytest.approx(field_current, rel=1e-9)


def _two_bus_complete_generator(p_mw: float, builder=get_complete_generator_template_rms
                                 ) -> tuple[vg.MultiCircuit, object]:
    """One complete generator (900 MVA on a 100 MVA grid) feeding a load through a line."""
    grid = vg.MultiCircuit(Sbase=100.0, fbase=50.0)
    slack = vg.Bus(name="Bus0", Vnom=90.0, is_slack=True)
    load_bus = vg.Bus(name="Bus1", Vnom=90.0)
    for bus in (slack, load_bus):
        initialize_bus_rms(bus, vf=grid.var_factory)
        grid.add_bus(bus)
    line = vg.Line(name="L01", bus_from=slack, bus_to=load_bus, r=0.0296, x=0.071, b=0.03, rate=900.0)
    grid.add_line(line)
    load = vg.Load(name="Load1", P=p_mw, Q=0.1 * p_mw)
    grid.add_load(bus=load_bus, api_obj=load)
    generator = vg.Generator(name="Gen0", P=p_mw, vset=1.0, Snom=900.0, r1=0.3, x1=0.86138701, freq=50.0)
    grid.add_generator(bus=slack, api_obj=generator)
    set_rms_model(line, get_line_rms_template(grid.var_factory, name=line.name).block, grid.var_factory)
    set_rms_model(load, get_load_rms_template(grid.var_factory, name=load.name).block, grid.var_factory)
    set_rms_model(generator, builder(grid.var_factory, name=generator.name).block, grid.var_factory)
    grid.add_rms_events_group(vg.RmsEventsGroup(name="Base"))
    return grid, generator


@pytest.mark.parametrize("p_mw", (10.0, 70.0, 100.0, 300.0))
def test_complete_generator_initializes_at_equilibrium(p_mw: float) -> None:
    """The machine works on its 900 MVA rating, so it starts exactly in equilibrium.

    On the 100 MVA grid base, 100 MW already needed an exciter output above the
    AVR ceiling and left an inconsistent algebraic residual.
    """
    grid, _generator = _two_bus_complete_generator(p_mw)
    pf = vg.power_flow(grid, vg.PowerFlowOptions(tolerance=1e-10))
    assert pf.converged
    problem = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf, logger=vg.Logger())
    problem.set_events_group(grid.rms_events_groups[0])
    x0: np.ndarray = problem.get_x0()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.r_[problem.rhs_state(x0, dx), problem.rhs_algebraic(x0, dx)]
    assert np.abs(residual).max() < 1e-9


@pytest.mark.parametrize("p_mw", (10.0, 300.0))
def test_complete_generator_v2_initializes_at_equilibrium(p_mw: float) -> None:
    """The explicit-state v2 machine also maps its rating to the grid base."""
    from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template_v2 import (
        get_complete_generator_template_rms as get_complete_generator_v2,
    )
    grid, _generator = _two_bus_complete_generator(p_mw, get_complete_generator_v2)
    pf = vg.power_flow(grid, vg.PowerFlowOptions(tolerance=1e-10))
    assert pf.converged
    problem = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf, logger=vg.Logger())
    problem.set_events_group(grid.rms_events_groups[0])
    x0: np.ndarray = problem.get_x0()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.r_[problem.rhs_state(x0, dx), problem.rhs_algebraic(x0, dx)]
    assert np.abs(residual).max() < 1e-9


def test_ieee39_complete_generators_initialize_at_equilibrium() -> None:
    """IEEE 39 with complete generators builds and starts in equilibrium.

    It used to fail on the sub-exciter seed and, once seeded, on exciter limits
    because the machines worked on the grid base instead of their rating.
    """
    path: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles" / "grids" / "IEEE39.gridcal"
    grid = vg.open_file(str(path))
    for devices in (grid.buses, grid.generators, grid.lines, grid.loads):
        for device in devices:
            device.rms_model = Block()
    for bus in grid.buses:
        initialize_bus_rms(bus, vf=grid.var_factory)
    for line in grid.lines:
        set_rms_model(line, get_line_rms_template(grid.var_factory, name=line.name).block, grid.var_factory)
    for load in grid.loads:
        set_rms_model(load, get_load_rms_template(grid.var_factory, name=load.name).block, grid.var_factory)
    for generator in grid.generators:
        set_rms_model(generator,
                      get_complete_generator_template_rms(grid.var_factory, name=generator.name).block,
                      grid.var_factory)
    pf = vg.power_flow(grid, vg.PowerFlowOptions(tolerance=1e-10, max_iter=100))
    assert pf.converged
    grid.add_rms_events_group(vg.RmsEventsGroup(name="Base"))
    problem = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf, logger=vg.Logger())
    problem.set_events_group(grid.rms_events_groups[0])
    x0: np.ndarray = problem.get_x0()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.r_[problem.rhs_state(x0, dx), problem.rhs_algebraic(x0, dx)]
    assert np.abs(residual).max() < 1e-9


def test_generator_rating_scales_terminal_power() -> None:
    """GENQEC requests Sbase and Snom from the generator, and P = Snom/Sbase * Pmachine."""
    block: Block = get_complete_generator_template_rms(VarFactory()).block
    references = set()
    for child in block.get_all_blocks():
        references.update(child.api_obj_mapping.keys())
    from VeraGridEngine.enumerations import ParamPowerFlowReferenceType
    assert ParamPowerFlowReferenceType.Sbase in references
    assert ParamPowerFlowReferenceType.generator_snom_mva in references
