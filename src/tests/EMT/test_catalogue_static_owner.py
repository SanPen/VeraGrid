# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Dynamic-only EMT passive entries are editor sub-blocks; Load/Shunt static data govern EMT.

The RLC combo and Shunt R/L/C (ABC) catalogue entries carry direct or
template-internal R/L/C values. Offering them in the Load model selector would
duplicate what the static Load/Shunt already own (P/Q or G/B per phase and the
connection), so they are registered as generic dynamic-model sub-blocks. The
static device keeps governing its constant-impedance EMT equivalent per phase,
exactly as the three-phase power flow uses the same data.
"""
from __future__ import annotations

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.template_classification import classify_dynamic_template_block
from VeraGridEngine.Devices.Events.emt_events_group import EmtEventsGroup
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.problems.emt_problem_dae import EmtProblemDae
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Templates.device_template_materialization import build_dynamic_library_device_template
from VeraGridEngine.Templates.template_catalogue import TemplateCatalogueEntry, get_template_catalogue_entries
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import (
    DeviceType,
    DynamicIntegrationMethod,
    DynamicSimulationMode,
    DynamicTemplateCategory,
    EmtImpedanceEquivalent,
    ShuntConnectionType,
)
from tests.EMT.test_load_emt_equivalent import (
    HORIZON_S,
    STEP_S,
    LoadRun,
    build_load_case,
    build_problem,
    expected_consumption_phasors,
    phase_powers_pu,
    run_load_case,
    solve_power_flow,
)
from tests.EMT.test_load_emt_equivalent import assert_steady_currents as assert_load_steady_currents
from tests.EMT.test_shunt_emt_equivalent import (
    ShuntRun,
    build_shunt_case,
    expected_consumption,
    phase_admittances_pu,
    run_shunt_case,
)
from tests.EMT.test_shunt_emt_equivalent import assert_steady_currents as assert_shunt_steady_currents

DYNAMIC_ONLY_LABELS: tuple[str, ...] = ("RLC combo", "Shunt R (ABC)", "Shunt L (ABC)", "Shunt C (ABC)")
# Grounding and nonlinear primitives have no Load owner either; their owners
# (per-device neutral impedance, surge arrester device) arrive in later stages.
GROUNDING_PRIMITIVE_LABELS: tuple[str, ...] = ("Ground EMT", "Grounding link EMT", "Nonlinear resistor EMT")
LOAD_MODEL_LABELS: tuple[str, ...] = ("Exponential load (ABC)", "ZIP load (ABC)")
EDITOR_HOSTS: tuple[DeviceType, ...] = (DeviceType.LoadDevice, DeviceType.ShuntDevice, DeviceType.GeneratorDevice)
UNBALANCED_P_MW: tuple[float, float, float] = (25.0, 15.0, 20.0)
UNBALANCED_Q_MVAR: tuple[float, float, float] = (20.0, -10.0, 0.0)
UNBALANCED_G_MW: tuple[float, float, float] = (12.0, 8.0, 10.0)
UNBALANCED_B_MVAR: tuple[float, float, float] = (15.0, -10.0, 0.0)


def get_emt_entry(label: str) -> TemplateCatalogueEntry:
    """Return the EMT catalogue registration with one user-facing label.

    :param label: Catalogue label.
    :return: Matching registration.
    """
    matches: list[TemplateCatalogueEntry] = list(
        entry for entry in get_template_catalogue_entries(mode=DynamicSimulationMode.EMT) if entry.label == label)
    assert len(matches) == 1, label
    return matches[0]


def add_catalogue_template(grid: gce.MultiCircuit, label: str) -> EmtModelTemplate:
    """Materialize one entry and add it to the circuit, as the catalogue dialogue does.

    :param grid: Native grid receiving the template.
    :param label: Catalogue label.
    :return: Added EMT template.
    """
    template: object = build_dynamic_library_device_template(spec=get_emt_entry(label), var_factory=grid.var_factory)
    assert isinstance(template, EmtModelTemplate)
    grid.add_emt_model(template)
    return template


def contains_template(templates: list[EmtModelTemplate], template: EmtModelTemplate) -> bool:
    """Return whether one exact template object is listed.

    :param templates: Listed templates.
    :param template: Template searched by identity.
    :return: ``True`` when the very object is listed.
    """
    return any(candidate is template for candidate in templates)


def simulate_states(grid: gce.MultiCircuit) -> tuple[np.ndarray, np.ndarray, bool]:
    """Solve the balanced PF, build EMT and integrate one cycle without periodicity checks.

    A pure capacitive template on a PQ Load may not converge from the PF seed;
    that outcome is returned so both host types can be compared on it.

    :param grid: Native grid.
    :return: Time grid, the complete state trajectory and the convergence flag.
    """
    problem: EmtProblemDae
    options: EmtOptions
    problem, _, options = build_problem(grid, three_phase=False)
    problem.set_events_group(emt_events_group=EmtEventsGroup())
    solver = build_emt_solver(options=options, problem=problem, t0=0.0, t_end=HORIZON_S, h=STEP_S,
                              method=DynamicIntegrationMethod.DaeTrapezoidal)
    times: np.ndarray
    values: np.ndarray
    times, values, _, initialized, converged = solver.simulate(boundary_updater=problem)
    assert initialized
    return times, values, bool(converged)


@pytest.mark.parametrize("label", DYNAMIC_ONLY_LABELS)
def test_dynamic_only_entries_are_editor_sub_blocks_not_load_models(label: str) -> None:
    """Keep the passive entries in the editor library but out of the Load model selector.

    :param label: Dynamic-only catalogue label.
    :return: None.
    """
    entry: TemplateCatalogueEntry = get_emt_entry(label)
    # The library placement and declared compatibility are unchanged.
    assert entry.category_path == ("Shunts",)
    assert entry.compatible_device_types == (DeviceType.LoadDevice,)
    grid: gce.MultiCircuit = gce.MultiCircuit(name="Catalogue", Sbase=100.0, fbase=60.0)
    template: EmtModelTemplate = add_catalogue_template(grid, label)
    assert template.name == label
    # It still exposes a network boundary, so it can be wired inside a host model.
    assert classify_dynamic_template_block(template.block) is DynamicTemplateCategory.DEVICE
    assert not contains_template(grid.get_emt_models_by_device_type(DeviceType.LoadDevice), template)
    host: DeviceType
    for host in EDITOR_HOSTS:
        assert contains_template(grid.get_emt_templates_for_editor(host), template), host


@pytest.mark.parametrize("label", GROUNDING_PRIMITIVE_LABELS)
def test_grounding_primitives_are_editor_sub_blocks_not_load_models(label: str) -> None:
    """Offer ground, grounding link and nonlinear resistor only as editor sub-blocks.

    :param label: Grounding or nonlinear primitive catalogue label.
    :return: None.
    """
    entry: TemplateCatalogueEntry = get_emt_entry(label)
    assert entry.device_type == DeviceType.DynamicModelHostDevice
    assert entry.category_path == ("Shunts",)
    grid: gce.MultiCircuit = gce.MultiCircuit(name="Catalogue", Sbase=100.0, fbase=60.0)
    template: EmtModelTemplate = add_catalogue_template(grid, label)
    assert not contains_template(grid.get_emt_models_by_device_type(DeviceType.LoadDevice), template)
    host: DeviceType
    for host in EDITOR_HOSTS:
        assert contains_template(grid.get_emt_templates_for_editor(host), template), host


@pytest.mark.parametrize("label", LOAD_MODEL_LABELS)
def test_load_characteristic_entries_stay_in_load_selector(label: str) -> None:
    """Keep the voltage-dependent Load models assignable from the Load selector.

    :param label: Load-model catalogue label.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="Catalogue", Sbase=100.0, fbase=60.0)
    template: EmtModelTemplate = add_catalogue_template(grid, label)
    assert template.tpe == DeviceType.LoadDevice
    assert contains_template(grid.get_emt_models_by_device_type(DeviceType.LoadDevice), template)


@pytest.mark.parametrize("label", DYNAMIC_ONLY_LABELS)
def test_scripted_assignment_runs_identically_to_a_load_typed_template(label: str) -> None:
    """Assign the sub-block template directly to a Load, as scripts and the DGS importer do.

    The host type is selector metadata only: the same template typed as a Load
    model produces the same EMT trajectory sample by sample.

    :param label: Dynamic-only catalogue label.
    :return: None.
    """
    trajectories: list[tuple[np.ndarray, np.ndarray, bool]] = list()
    tpe: DeviceType | None
    for tpe in (None, DeviceType.LoadDevice):
        grid: gce.MultiCircuit = build_load_case((20.0, 20.0, 20.0), (5.0, 5.0, 5.0),
                                                 ShuntConnectionType.GroundedStar, EmtImpedanceEquivalent.Template)
        template: EmtModelTemplate = add_catalogue_template(grid, label)
        if tpe is not None:
            template.tpe = tpe
        else:
            pass
        load: gce.Load = grid.loads[0]
        load.emt_template = template
        assert load.emt_template is template and load.emt_model.name == label
        trajectories.append(simulate_states(grid))
    np.testing.assert_array_equal(trajectories[0][0], trajectories[1][0])
    np.testing.assert_array_equal(trajectories[0][1], trajectories[1][1])
    assert trajectories[0][2] == trajectories[1][2]


@pytest.mark.parametrize("label", DYNAMIC_ONLY_LABELS)
@pytest.mark.parametrize("connection", (ShuntConnectionType.GroundedStar, ShuntConnectionType.FloatingStar))
def test_unbalanced_load_governs_emt_over_assigned_entry(connection: ShuntConnectionType, label: str) -> None:
    """Start the derived Load equivalent on the per-phase PF3 currents despite an assigned entry.

    :param connection: Load connection.
    :param label: Dynamic-only catalogue label assigned as the Load template.
    :return: None.
    """
    grid: gce.MultiCircuit = build_load_case(UNBALANCED_P_MW, UNBALANCED_Q_MVAR, connection,
                                             EmtImpedanceEquivalent.ConstantZParallel, three_phase=True)
    load: gce.Load = grid.loads[0]
    template: EmtModelTemplate = add_catalogue_template(grid, label)
    load.emt_template = template
    original_block: Block = load.emt_model
    run: LoadRun = run_load_case(grid, three_phase=True)
    # The derived block belongs to the run, not to the circuit's assigned model.
    assert load.emt_template is template
    assert load.emt_model is original_block
    effective_block: Block = run.problem.get_device_emt_model(load)
    assert effective_block is not original_block
    assert effective_block.name != label
    powers: np.ndarray = phase_powers_pu(UNBALANCED_P_MW, UNBALANCED_Q_MVAR)
    branch_voltages: np.ndarray = run.phase_voltages
    if connection == ShuntConnectionType.FloatingStar:
        # A floating star starts from the neutral the three-phase PF publishes.
        results: object
        results, _ = solve_power_flow(grid, three_phase=True)
        assert isinstance(results, PowerFlowResults3Ph)
        pf3_results: PowerFlowResults3Ph = results
        branch_voltages = run.phase_voltages - complex(pf3_results.load_Vn[0])
    else:
        pass
    assert_load_steady_currents(run, expected_consumption_phasors(branch_voltages, powers, connection))


@pytest.mark.parametrize("label", DYNAMIC_ONLY_LABELS)
@pytest.mark.parametrize("connection", (ShuntConnectionType.GroundedStar, ShuntConnectionType.FloatingStar,
                                        ShuntConnectionType.Delta))
def test_unbalanced_shunt_governs_emt_over_assigned_entry(connection: ShuntConnectionType, label: str) -> None:
    """Start the derived Shunt equivalent on the per-phase PF3 currents despite an assigned entry.

    :param connection: Shunt connection.
    :param label: Dynamic-only catalogue label assigned as the Shunt template.
    :return: None.
    """
    grid: gce.MultiCircuit = build_shunt_case(UNBALANCED_G_MW, UNBALANCED_B_MVAR, connection,
                                              EmtImpedanceEquivalent.ConstantZParallel, three_phase=True)
    shunt: gce.Shunt = grid.shunts[0]
    template: EmtModelTemplate = add_catalogue_template(grid, label)
    shunt.emt_template = template
    original_block: Block = shunt.emt_model
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=True)
    # The derived block belongs to the run, not to the circuit's assigned model.
    assert shunt.emt_template is template
    assert shunt.emt_model is original_block
    effective_block: Block = run.problem.get_device_emt_model(shunt)
    assert effective_block is not original_block
    assert effective_block.name != label
    admittances: np.ndarray = phase_admittances_pu(UNBALANCED_G_MW, UNBALANCED_B_MVAR)
    assert_shunt_steady_currents(run, expected_consumption(run.phase_voltages, admittances, connection))
