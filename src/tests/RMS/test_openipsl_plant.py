# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for the OpenIPSL Plant composite template."""
from __future__ import annotations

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
from VeraGridEngine.Templates.Rms.power_system_stabilizers.stbsvc import build_stbsvc_template
from VeraGridEngine.Templates.Rms.synchronous_machines.genrou_exc_gov_rms_template import (
    get_exst1_rms_template,
    get_genrou_rms_template,
    get_tgov1_rms_template,
)
from VeraGridEngine.Templates.Rms.synchronous_machines.plant import build_plant_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _two_bus_plant_grid(
    p_mw: float,
    with_controllers: bool,
) -> tuple[vg.MultiCircuit, vg.Generator]:
    """Create a two-bus test grid with one Plant-modeled generator."""
    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0, fbase=60.0)
    slack: vg.Bus = vg.Bus(name="Bus0", Vnom=90.0, is_slack=True)
    load_bus: vg.Bus = vg.Bus(name="Bus1", Vnom=90.0)
    for bus in (slack, load_bus):
        initialize_bus_rms(bus, vf=grid.var_factory)
        grid.add_bus(bus)
    line: vg.Line = vg.Line(name="L01", bus_from=slack, bus_to=load_bus, r=0.0296, x=0.071, b=0.03, rate=900.0)
    grid.add_line(line)
    load: vg.Load = vg.Load(name="Load1", P=p_mw, Q=0.1 * p_mw)
    grid.add_load(bus=load_bus, api_obj=load)
    generator: vg.Generator = vg.Generator(name="Gen0", P=p_mw, vset=1.0, Snom=100.0, r1=0.3, x1=0.86138701, freq=60.0)
    grid.add_generator(bus=slack, api_obj=generator)
    set_rms_model(line, get_line_rms_template(grid.var_factory, name=line.name).block, grid.var_factory)
    set_rms_model(load, get_load_rms_template(grid.var_factory, name=load.name).block, grid.var_factory)

    plant: RmsModelTemplate
    if with_controllers:
        vf: VarFactory = grid.var_factory
        plant = build_plant_template(
            vf=vf,
            name=generator.name,
            machine=get_genrou_rms_template(vf, name=f"{generator.name}_genrou"),
            exciter=get_exst1_rms_template(vf, name=f"{generator.name}_exst1"),
            governor=get_tgov1_rms_template(vf, name=f"{generator.name}_tgov1"),
            pss=build_stbsvc_template(vf, name=f"{generator.name}_pss"),
        )
    else:
        plant = build_plant_template(vf=grid.var_factory, name=generator.name)

    set_rms_model(generator, plant.block, grid.var_factory)
    grid.add_rms_events_group(vg.RmsEventsGroup(name="Base"))
    return grid, generator


def test_plant_builds_with_defaults() -> None:
    """Default Plant builds as a network-ready generator template."""
    template: RmsModelTemplate = build_plant_template(VarFactory())
    assert template.tpe is DeviceType.GeneratorDevice
    assert len(template.block.children) == 5
    assert VarPowerFlowReferenceType.Vm in template.block.external_mapping
    assert VarPowerFlowReferenceType.Va in template.block.external_mapping
    assert VarPowerFlowReferenceType.P in template.block.external_mapping
    assert VarPowerFlowReferenceType.Q in template.block.external_mapping


@pytest.mark.parametrize("with_controllers", (False, True))
@pytest.mark.parametrize("p_mw", (20.0, 60.0))
def test_plant_initializes_at_equilibrium(with_controllers: bool, p_mw: float) -> None:
    """Default and controller-equipped Plants initialize with zero DAE residual."""
    grid, _generator = _two_bus_plant_grid(p_mw=p_mw, with_controllers=with_controllers)
    pf = vg.power_flow(grid, vg.PowerFlowOptions(tolerance=1e-10))
    assert pf.converged
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf, logger=vg.Logger())
    problem.set_events_group(grid.rms_events_groups[0])
    x0: np.ndarray = problem.get_x0()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.r_[problem.rhs_state(x0, dx), problem.rhs_algebraic(x0, dx)]
    assert np.abs(residual).max() < 1e-9
