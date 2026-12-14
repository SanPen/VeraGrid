# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Out-of-service injections, and the buses they leave without power, are handled alike by every power-balance
problem (RmsProblemDae and its numba_comp copy, RmsProblemDaeVec, RmsProblemDaeFullVec and its numba_comp copy)."""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

import numpy as np
import pytest
import scipy.sparse as sp
from scipy.sparse.csgraph import maximum_bipartite_matching

from VeraGridEngine.api import power_flow
from VeraGridEngine.basic_structures import Logger, LogSeverity
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized import RmsProblemDaeFullVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized_numba_comp import (
    RmsProblemDaeFullVec as RmsProblemDaeFullVecNumbaComp)
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_numba_comp import (
    RmsProblemDae as RmsProblemDaeNumbaComp)
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_vectorized import RmsProblemDaeVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
from VeraGridEngine.Templates.Rms.synchronous_machines.genqec_exc_gov_sat_template import (
    get_complete_generator_template_rms)
from VeraGridEngine.Templates.Rms.transformers.transformer_rms_template import get_transformer2w_rms
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case

# The numba_comp copies are not in the problem factory, so every problem is built from its class.
PROBLEM_CLASSES: Tuple[type, ...] = (RmsProblemDae, RmsProblemDaeNumbaComp, RmsProblemDaeVec, RmsProblemDaeFullVec,
                                     RmsProblemDaeFullVecNumbaComp)


def _add_generator(grid: MultiCircuit, bus: Bus, name: str, active: bool) -> Generator:
    machine: Generator = grid.add_generator(bus=bus, api_obj=Generator(
        name=name, P=1.0, vset=1.0, Snom=100.0, x1=0.86138701, r1=0.3, freq=50.0, active=active))
    set_rms_model(device=machine, model=get_complete_generator_template_rms(grid.var_factory).block,
                  var_factory=grid.var_factory)
    return machine


def _add_shunt(grid: MultiCircuit, bus: Bus, name: str, active: bool) -> Shunt:
    shunt: Shunt = grid.add_shunt(bus=bus, api_obj=Shunt(name=name, G=0.0, B=2.0, active=active))
    model = get_shunt_template(grid.var_factory, name=f"{name} RMS", phasor=False).block
    vm = model.E(VarPowerFlowReferenceType.Vm)
    g = model.api_obj_mapping[ParamPowerFlowReferenceType.g]
    b = model.api_obj_mapping[ParamPowerFlowReferenceType.b]
    model.event_dict[g] = grid.var_factory.add_const(value=shunt.G / grid.Sbase, name="g")
    model.event_dict[b] = grid.var_factory.add_const(value=shunt.B / grid.Sbase, name="b")
    model.init_eqs[model.E(VarPowerFlowReferenceType.P)] = -g * vm ** 2
    model.init_eqs[model.E(VarPowerFlowReferenceType.Q)] = b * vm ** 2
    set_rms_model(device=shunt, model=model, var_factory=grid.var_factory)
    return shunt


INJECTIONS: Dict[str, Callable[[MultiCircuit, Bus, str, bool], Generator | Shunt]] = dict(
    generator=_add_generator, shunt=_add_shunt)


def _grid(kind: str, add_out_of_service: bool) -> Tuple[MultiCircuit, Generator | Shunt | None, Generator]:
    """Two-bus AC case with an in-service complete generator and optionally an out-of-service injection.

    :param kind: Out-of-service injection kind (a key of INJECTIONS).
    :param add_out_of_service: Whether the out-of-service injection is added.
    :return: Grid, the out-of-service injection (or None) and the in-service generator.
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    in_service: Generator = _add_generator(grid, grid.buses[1], "G1", True)
    out_of_service = INJECTIONS[kind](grid, grid.buses[1], "OOS", False) if add_out_of_service else None
    return grid, out_of_service, in_service


def _problem(grid: MultiCircuit, problem_class: type, initialize: bool = True,
             logger: Logger | None = None, t_idx: int | None = None) -> RmsProblemTemplate:
    """Assemble the problem from its class; with initialize, also run its t = 0 consistent initialization.

    :param grid: Grid with RMS models.
    :param problem_class: RMS problem class.
    :param initialize: Whether set_events_group runs the consistent initialization.
    :param logger: Problem logger.
    :param t_idx: Profile row of the problem, or None for the snapshot.
    :return: The assembled problem.
    """
    pf: PowerFlowResults = power_flow(grid, scn_idx=0)
    problem: RmsProblemTemplate = problem_class(grid=grid, options=RmsOptions(
        initialization_method=RmsInitializationMethod.ConsistentNewton, use_block_string_cache=False),
        pf_results=pf, logger=Logger() if logger is None else logger, t_idx=t_idx)
    if initialize:
        problem.set_events_group(RmsEventsGroup("t0"))
    return problem


def _model_uids(device: Generator | Shunt | Load | Bus) -> List[int]:
    return [var.uid for block in device.rms_model.get_all_blocks()
            for var in list(block.state_vars) + list(block.algebraic_vars)]


@pytest.mark.parametrize("kind", tuple(INJECTIONS))
@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_out_of_service_injection_is_not_simulated(problem_class: type, kind: str) -> None:
    """The out-of-service injection owns no variable, and the problem equals the one built without it."""
    grid, out_of_service, in_service = _grid(kind, add_out_of_service=True)
    problem: RmsProblemTemplate = _problem(grid, problem_class)
    reference_grid, _, reference_machine = _grid(kind, add_out_of_service=False)
    reference: RmsProblemTemplate = _problem(reference_grid, problem_class)

    assert not any(uid in problem.uid2idx_vars for uid in _model_uids(out_of_service))
    assert len(problem.state_vars) == len(reference.state_vars)
    assert len(problem.algebraic_vars) == len(reference.algebraic_vars)
    # Same initialized operating point of the in-service machine, matched by position in its model.
    compared: int = 0
    for uid, reference_uid in zip(_model_uids(in_service), _model_uids(reference_machine)):
        assert (uid in problem.uid2idx_vars) == (reference_uid in reference.uid2idx_vars)
        if reference_uid in reference.uid2idx_vars:
            assert problem.init_guess[uid] == pytest.approx(reference.init_guess[reference_uid], abs=1.0e-9)
            compared += 1
    assert compared > 0


def test_out_of_service_load_is_kept_by_every_problem() -> None:
    """RmsProblemDae keeps an out-of-service load's model; every other problem keeps it too.

    Only the assembly is compared: without its load the case has no consistent operating point.
    """
    sizes: Dict[type, Tuple[int, int]] = dict()
    for problem_class in PROBLEM_CLASSES:
        grid, _, _ = _grid("generator", add_out_of_service=False)
        load: Load = grid.loads[0]
        load.active = False
        problem: RmsProblemTemplate = _problem(grid, problem_class, initialize=False)
        assert all(uid in problem.uid2idx_vars for uid in _model_uids(load))
        sizes[problem_class] = (len(problem.state_vars), len(problem.algebraic_vars))
    assert len(set(sizes.values())) == 1, sizes


@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_bus_with_only_an_out_of_service_injection_is_fixed(problem_class: type) -> None:
    """A bus without branches whose only injection is out of service keeps a fixed voltage (c6b5c52a85).

    The bus comes first in the bus list, so its rows are not the trailing ones; the check is made off x0.
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    lonely: Bus = Bus(name="lonely", Vnom=10.0)
    grid.buses.insert(0, lonely)
    initialize_bus_rms(bus=lonely, vf=grid.var_factory)
    _add_generator(grid, grid.buses[2], "G1", True)
    _add_generator(grid, lonely, "G lonely", False)
    logger: Logger = Logger()
    problem: RmsProblemTemplate = _problem(grid, problem_class, logger=logger)

    x0: np.ndarray = problem.get_x0()
    n_states: int = problem.get_states_number()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    # rhs_algebraic may return a buffer the next call reuses (numba_comp), so keep a copy.
    residual: np.ndarray = np.array(problem.rhs_algebraic(x0, dx), dtype=float)
    assert len(residual) == len(x0) - n_states
    assert float(np.max(np.abs(residual))) == pytest.approx(0.0, abs=1.0e-6)
    index: int = problem.uid2idx_vars[lonely.rms_model.E(VarPowerFlowReferenceType.Vm).uid]
    assert x0[index] > 0.5
    # Off x0 the bus's own fixed-value row moves by exactly the perturbation, wherever it sits.
    shifted: np.ndarray = x0.copy()
    shifted[index] += 0.125
    delta: np.ndarray = np.array(problem.rhs_algebraic(shifted, dx), dtype=float) - residual
    assert int(np.sum(np.abs(delta) > 1.0e-9)) == 1
    assert float(np.max(np.abs(delta))) == pytest.approx(0.125, abs=1.0e-9)
    j22_raw = problem.get_j22(x0, dx, 1.0)
    jacobian: sp.csc_matrix = sp.csc_matrix((j22_raw.data, j22_raw.indices, j22_raw.indptr), shape=j22_raw.shape)
    jacobian.eliminate_zeros()
    matched: np.ndarray = maximum_bipartite_matching((jacobian != 0).astype(np.int8).tocsc(), perm_type="row")
    assert matched[index - n_states] >= 0
    assert [(entry.msg, entry.severity) for entry in logger.entries if entry.device == lonely.name] == [
        ("Isolated active bus", LogSeverity.Warning)]


@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_isolated_capacitive_dc_bus_keeps_its_voltage_state(problem_class: type) -> None:
    """An isolated capacitive DC bus closes its power bridge at zero instead of a voltage boundary.

    The bus comes first in the bus list. Its algebraic power bridge must own the closing row: that row moves by
    exactly the perturbation of the bridge off x0 and the bridge column is matched, which a voltage boundary on the
    capacitive state would not give.
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    dc_bus: Bus = Bus(name="isolated capacitive DC", Vnom=10.0, is_dc=True)
    grid.buses.insert(0, dc_bus)
    initialize_bus_rms(bus=dc_bus, vf=grid.var_factory, dc_shunt_capacitance_pu_seconds=0.1)
    _add_generator(grid, grid.buses[2], "G1", True)
    logger: Logger = Logger()
    problem: RmsProblemTemplate = _problem(grid, problem_class, logger=logger)
    x0: np.ndarray = problem.get_x0()
    n_states: int = problem.get_states_number()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    # rhs_algebraic may return a buffer the next call reuses (numba_comp), so keep a copy.
    residual: np.ndarray = np.array(problem.rhs_algebraic(x0, dx), dtype=float)
    assert len(residual) == problem.get_algebraic_var_number()
    assert float(np.max(np.abs(residual))) == pytest.approx(0.0, abs=1.0e-6)
    assert x0[problem.uid2idx_vars[dc_bus.rms_model.E(VarPowerFlowReferenceType.Vdc).uid]] > 0.5
    bridge: int = problem.uid2idx_vars[dc_bus.rms_model.E(VarPowerFlowReferenceType.P).uid]
    assert bridge >= n_states
    shifted: np.ndarray = x0.copy()
    shifted[bridge] += 0.125
    delta: np.ndarray = np.array(problem.rhs_algebraic(shifted, dx), dtype=float) - residual
    assert int(np.sum(np.abs(delta) > 1.0e-9)) == 1
    assert float(np.max(np.abs(delta))) == pytest.approx(0.125, abs=1.0e-9)
    j22_raw = problem.get_j22(x0, dx, 1.0)
    jacobian: sp.csc_matrix = sp.csc_matrix((j22_raw.data, j22_raw.indices, j22_raw.indptr), shape=j22_raw.shape)
    jacobian.eliminate_zeros()
    matched: np.ndarray = maximum_bipartite_matching((jacobian != 0).astype(np.int8).tocsc(), perm_type="row")
    assert matched[bridge - n_states] >= 0
    assert [(entry.msg, entry.severity) for entry in logger.entries if entry.device == dc_bus.name] == [
        ("Isolated active bus", LogSeverity.Warning)]


@pytest.mark.parametrize("snapshot_active", (True, False), ids=("in_service_then_out", "out_of_service_then_in"))
@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_participation_follows_the_profile_row(problem_class: type, snapshot_active: bool) -> None:
    """At each profile row an injection takes part exactly when it is in service at that row, whatever its snapshot
    state: row 0 equals the snapshot, row 1 flips it."""
    grid, _, _ = _grid("generator", add_out_of_service=False)
    machine: Generator = _add_generator(grid, grid.buses[1], "G2", snapshot_active)
    grid.create_profiles(steps=2, step_length=1.0, step_unit="h")
    machine.active_prof = np.array((snapshot_active, not snapshot_active))
    reference_grid, _, _ = _grid("generator", add_out_of_service=False)
    reference_grid.create_profiles(steps=2, step_length=1.0, step_unit="h")
    for t_idx, active in ((0, snapshot_active), (1, not snapshot_active)):
        problem: RmsProblemTemplate = _problem(grid, problem_class, initialize=False, t_idx=t_idx)
        assert problem.injection_takes_part(machine) == active
        assert all((uid in problem.uid2idx_vars) == active for uid in _model_uids(machine))
        if not active:
            # Registration follows the row (the power flow is the snapshot's): at a row where the device is out of
            # service the problem has the sizes of the grid without it.
            reference: RmsProblemTemplate = _problem(reference_grid, problem_class, initialize=False, t_idx=t_idx)
            assert len(problem.state_vars) == len(reference.state_vars)
            assert len(problem.algebraic_vars) == len(reference.algebraic_vars)


def _deenergised_island_problem(problem_class: type, add_island: bool, logger: Logger,
                                options: RmsOptions | None = None, island_machine_count: int = 1
                                ) -> Tuple[RmsProblemTemplate, Generator, Generator | None, Bus | None]:
    """Initialize the two-bus case, optionally beside a one-bus island holding an in-service dynamic generator.

    The AC snapshot omits single-node islands, so the island's bus keeps the zero placeholder voltage: it is
    de-energised in the snapshot while its generator is in service. As in the GB case, the island is reached only
    through an out-of-service transformer (conduction status u = 0, as the DGS import sets it), whose model still
    references the island bus; without the island that transformer joins the two energised buses instead, so both
    problems hold the same branch variables.

    :param problem_class: RMS problem class.
    :param add_island: Whether the de-energised island and its generator are added.
    :param logger: Problem logger.
    :param options: Explicit RMS options, or the default participation policy with consistent initialization.
    :param island_machine_count: Number of in-service generators to place on the optional island.
    :return: Initialized problem, energised machine, first island machine (or None) and island bus (or None).
    """
    grid, _ = build_supported_vectorized_ac_load_case()
    island_bus: Bus | None = None
    island_machine: Generator | None = None
    if add_island:
        # Placed first so the island's rows are not the trailing ones.
        island_bus = Bus(name="dead island", Vnom=10.0)
        grid.buses.insert(0, island_bus)
        initialize_bus_rms(bus=island_bus, vf=grid.var_factory)
        island_machine = _add_generator(grid, island_bus, "G dead", True)
        for suffix in range(2, island_machine_count + 1):
            _add_generator(grid, island_bus, f"G dead {suffix}", True)
    else:
        pass
    transformer: Transformer2W = grid.add_transformer2w(Transformer2W(
        name="T out of service", bus_from=grid.buses[-2], bus_to=grid.buses[-1] if island_bus is None else island_bus,
        r=0.01, x=0.1, active=False))
    set_rms_model(device=transformer, model=get_transformer2w_rms(grid.var_factory).block,
                  var_factory=grid.var_factory)
    for block in transformer.rms_model.get_all_blocks():
        for parameter in list(block.event_dict.keys()):
            if parameter.name == "u":
                block.event_dict[parameter] = Const(0.0)
            else:
                pass
    machine: Generator = _add_generator(grid, grid.buses[-1], "G1", True)
    pf: PowerFlowResults = power_flow(grid, options=PowerFlowOptions(ignore_single_node_islands=True), scn_idx=0)
    if options is None:
        options = RmsOptions(initialization_method=RmsInitializationMethod.ConsistentNewton, use_block_string_cache=False)
    else:
        pass
    problem: RmsProblemTemplate = problem_class(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(RmsEventsGroup("t0"))
    return problem, machine, island_machine, island_bus


@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_dynamic_model_on_deenergised_bus_is_excluded(problem_class: type) -> None:
    """An in-service generator whose bus the AC snapshot left at exactly 0 V owns no RMS variable (S10).

    The island bus is then held at a fixed voltage, the energised part initializes exactly as without the island,
    and one warning reports the exclusion.
    """
    logger: Logger = Logger()
    options: RmsOptions = RmsOptions(initialization_method=RmsInitializationMethod.ConsistentNewton,
                                     use_block_string_cache=False, exclude_ac_deenergised_buses=True)
    problem, machine, island_machine, island_bus = _deenergised_island_problem(problem_class, True, logger, options)
    reference, reference_machine, _, _ = _deenergised_island_problem(problem_class, False, Logger(), options)

    # The snapshot leaves the island de-energised, and the machine is in service.
    assert problem.power_flow_results.voltage[0] == 0.0
    assert island_machine.active
    assert not problem.injection_takes_part(island_machine)
    assert not any(uid in problem.uid2idx_vars for uid in _model_uids(island_machine))
    # Only the island bus's own voltage pair is added, and it closes as a fixed boundary.
    assert len(problem.state_vars) == len(reference.state_vars)
    assert len(problem.algebraic_vars) == len(reference.algebraic_vars) + 2
    x0: np.ndarray = problem.get_x0()
    dx: np.ndarray = np.zeros(problem.get_diff_var_number())
    residual: np.ndarray = np.array(problem.rhs_algebraic(x0, dx), dtype=float)
    assert float(np.max(np.abs(residual))) == pytest.approx(0.0, abs=1.0e-6)
    island_vm: int = problem.uid2idx_vars[island_bus.rms_model.E(VarPowerFlowReferenceType.Vm).uid]
    assert x0[island_vm] > 0.5
    # The island bus voltage pair is structurally determined although the out-of-service transformer touches it.
    n_states: int = len(problem.state_vars)
    j22_raw = problem.get_j22(x0, dx, 1.0)
    jacobian: sp.csc_matrix = sp.csc_matrix((j22_raw.data, j22_raw.indices, j22_raw.indptr), shape=j22_raw.shape)
    jacobian.eliminate_zeros()
    matched: np.ndarray = maximum_bipartite_matching((jacobian != 0).astype(np.int8).tocsc(), perm_type="row")
    assert int(np.sum(matched < 0)) == 0
    assert matched[island_vm - n_states] >= 0
    # Same initialized operating point of the energised machine, matched by position in its model.
    compared: int = 0
    for uid, reference_uid in zip(_model_uids(machine), _model_uids(reference_machine)):
        assert (uid in problem.uid2idx_vars) == (reference_uid in reference.uid2idx_vars)
        if reference_uid in reference.uid2idx_vars:
            assert problem.init_guess[uid] == pytest.approx(reference.init_guess[reference_uid], abs=1.0e-9)
            compared += 1
        else:
            pass
    assert compared > 0
    # Exactly one warning names the excluded count and device.
    excluded: List[Tuple[str, str, str]] = [
        (entry.msg, str(entry.device), str(entry.value)) for entry in logger.entries
        if entry.severity == LogSeverity.Warning and "de-energised" in entry.msg]
    assert excluded == [("RMS excluded dynamic models of in-service devices on buses de-energised in the AC snapshot",
                         "G dead", "1")]


def test_exclusion_warning_names_every_excluded_device() -> None:
    """One warning lists every excluded device, including those after the fifth one."""
    logger: Logger = Logger()
    options: RmsOptions = RmsOptions(initialization_method=RmsInitializationMethod.ConsistentNewton,
                                     use_block_string_cache=False, exclude_ac_deenergised_buses=True)
    _deenergised_island_problem(PROBLEM_CLASSES[0], True, logger, options, island_machine_count=6)

    exclusions: List[Tuple[str, str, str]] = [
        (entry.msg, str(entry.device), str(entry.value)) for entry in logger.entries
        if entry.severity == LogSeverity.Warning and "de-energised" in entry.msg]
    assert exclusions == [(
        "RMS excluded dynamic models of in-service devices on buses de-energised in the AC snapshot",
        "G dead, G dead 2, G dead 3, G dead 4, G dead 5, G dead 6", "6")]


def test_default_problem_keeps_dynamic_model_on_zero_ac_bus() -> None:
    """The default RMS path keeps the model available even if its AC bus starts at zero voltage."""
    logger: Logger = Logger()
    problem, _, island_machine, _ = _deenergised_island_problem(PROBLEM_CLASSES[0], True, logger)

    assert problem.power_flow_results.voltage[0] == 0.0
    assert island_machine.active
    assert problem.injection_takes_part(island_machine)
    assert any(uid in problem.uid2idx_vars for uid in _model_uids(island_machine))
    assert not any("de-energised" in entry.msg for entry in logger.entries)


@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_reduced_problem_rejects_reconnection_added_to_the_same_group(problem_class: type) -> None:
    """An event added to an already selected group must not reuse a reduction that removed the island."""
    options: RmsOptions = RmsOptions(initialization_method=RmsInitializationMethod.ConsistentNewton,
                                     use_block_string_cache=False, exclude_ac_deenergised_buses=True)
    problem, _, _, _ = _deenergised_island_problem(problem_class, True, Logger(), options)
    group: RmsEventsGroup = RmsEventsGroup("initially empty")
    problem.set_events_group(group)
    assert problem.is_initialized()
    initial: np.ndarray = problem.get_x0().copy()
    transformer: Transformer2W = problem.grid.get_transformers2w()[0]
    # Closing the transformer would require equations for the previously excluded island.
    conduction = next(parameter for block in transformer.rms_model.get_all_blocks()
                      for parameter in block.event_dict if parameter.name == "u")
    problem.grid.add_rms_event(RmsEvent(device=transformer, parameter=conduction, time=0.1, value=1.0, group=group))

    excluded_buses = problem.get_deenergised_buses()
    if isinstance(excluded_buses, set):
        excluded_buses.clear()
    else:
        pass

    with pytest.raises(ValueError) as error:
        problem.set_events_group(group)
    assert str(error.value) == "RMS events require rebuilding the problem without AC de-energised bus exclusion."
    assert problem.is_initialized()
    np.testing.assert_array_equal(problem.get_x0(), initial)


@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_fully_energised_grid_reports_no_exclusion(problem_class: type) -> None:
    """Without a de-energised bus every in-service injection takes part and no exclusion warning is logged."""
    logger: Logger = Logger()
    options: RmsOptions = RmsOptions(initialization_method=RmsInitializationMethod.ConsistentNewton,
                                     use_block_string_cache=False, exclude_ac_deenergised_buses=True)
    problem, machine, _, _ = _deenergised_island_problem(problem_class, False, logger, options)
    assert problem.injection_takes_part(machine)
    assert not any("de-energised" in entry.msg for entry in logger.entries)


@pytest.mark.parametrize("problem_class", PROBLEM_CLASSES)
def test_lonely_bus_is_seeded_from_the_problem_row(problem_class: type) -> None:
    """A bus left out of the power flow (zero placeholder) is seeded from its stored guess at the problem's row."""
    grid, _ = build_supported_vectorized_ac_load_case()
    lonely: Bus = Bus(name="lonely", Vnom=10.0)
    grid.buses.insert(0, lonely)
    initialize_bus_rms(bus=lonely, vf=grid.var_factory)
    _add_generator(grid, grid.buses[2], "G1", True)
    grid.create_profiles(steps=2, step_length=1.0, step_unit="h")
    lonely.Vm0_prof = np.array((1.0, 0.93))
    for t_idx, vm in ((0, 1.0), (1, 0.93)):
        problem: RmsProblemTemplate = _problem(grid, problem_class, initialize=False, t_idx=t_idx)
        assert problem.init_guess[lonely.rms_model.E(VarPowerFlowReferenceType.Vm).uid] == pytest.approx(vm)
