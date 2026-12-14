# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""SeriesReactance as the static owner of a two-terminal series R-L, C or R-L-C element.

Like PowerFactory ElmSind (series reactor: Sn, uk, Pcu) and ElmScap (series
capacitor: Q at Ur), a series reactance can carry a layout. ``apply_layout``
materializes the total R/X in pu on the grid Sbase and fBase, as
``Line.apply_template`` does for line types; the materialized values are
read-only and persisted, and the directly entered R/X come back with layout
None. Every R/X consumer (PF, PF3, SC, RMS, EMT) reads the same values. The
EMT problem builds the exact per-phase series network when the reactance
selects a constant-impedance equivalent. These tests drive the public
workflow: native grid, apply, balanced or three-phase PF, EMT problem, DAE
trapezoidal run, copy and native save/reopen.
"""

import zipfile
from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.emt_events_group import EmtEventsGroup
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.problems.emt_problem_dae import EmtProblemDae
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver, PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.Templates.Emt.line.series_impedance_emt_template import get_series_impedance_emt_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_emt_model
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import (
    DynamicIntegrationMethod,
    EmtImpedanceEquivalent,
    EmtInitializationMethod,
    EmtInitializationStatus,
    EmtSolverTypes,
    SeriesLayout,
    SeriesLayoutInput,
    VarPowerFlowReferenceType,
)
from tests.EMT.test_emt_initialization_workflow import evaluate_algebraic_residual_inf
from tests.EMT.test_load_emt_equivalent import (
    SYSTEM_BASE_MVA,
    FREQUENCY_HZ,
    STEP_S,
    HORIZON_S,
    SOLVER_TOLERANCE,
    ROTATION,
)
from tests.EMT.test_shunt_emt_equivalent import build_source_grid
from tests.EMT.test_shunt_filter_layout import model_values

UNOM_KV: float = 230.0
ZBASE_OHM: float = UNOM_KV ** 2 / SYSTEM_BASE_MVA
R_OHM: float = 5.0
L_MH: float = 100.0
C_UF: float = 50.0
SN_MVA: float = 50.0
UK_PERCENT: float = 10.0
PCU_KW: float = 100.0
Q_MVAR: float = 30.0
STORED_R: float = 0.011
STORED_X: float = 0.042
LAYOUTS: tuple[SeriesLayout, ...] = (SeriesLayout.RL, SeriesLayout.C, SeriesLayout.RLC)
PHYSICAL_NAMES: tuple[str, ...] = ("layout_R_ohm", "layout_L_mH", "layout_C_uF")
RATED_NAMES: tuple[str, ...] = ("rated_Sn", "rated_uk", "rated_Pcu", "rated_Q", "rated_Ur")
EMT_MESSAGE: str = "EMT series impedance equivalent built from the series reactance data"
VNOM_MESSAGE: str = "Series reactance terminals have different nominal voltages; EMT keeps its template model"
FIF_KEYS: tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.if_A, VarPowerFlowReferenceType.if_B, VarPowerFlowReferenceType.if_C)
TIT_KEYS: tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.it_A, VarPowerFlowReferenceType.it_B, VarPowerFlowReferenceType.it_C)
NO_ELEMENT_MESSAGE: str = "Series reactance layout has no series element; R/X keep the stored values"
BASE_MESSAGE: str = "Series reactance layout needs a from-bus Vnom and Sbase; R/X keep the stored values"
RATED_MESSAGE: str = "Series reactor Pcu gives R above Zk; the reactor reactance is clamped to zero"
NOT_APPLIED_MESSAGE: str = "Series reactance layout is not materialized; EMT keeps its template model"
SEQUENCE_MESSAGE: str = ("Series reactance Z0 or Z2 differs from Z1; the per-phase EMT series network cannot "
                         "represent it and EMT keeps its template model")
LAYOUT_INPUT_VALUES: tuple[tuple[str, object], ...] = (
    ("layout", SeriesLayout.RLC), ("layout_input", SeriesLayoutInput.Physical), ("layout_R_ohm", R_OHM),
    ("layout_L_mH", L_MH), ("layout_C_uF", C_UF), ("rated_Sn", SN_MVA), ("rated_uk", UK_PERCENT),
    ("rated_Pcu", PCU_KW), ("rated_Q", Q_MVAR), ("rated_Ur", UNOM_KV))


def physical_elements_ohm(layout: SeriesLayout, frequency_hz: float) -> tuple[float, float, float]:
    """Return the analytic R, X_L and X_C in ohm of the physical test data.

    :param layout: Series layout.
    :param frequency_hz: Grid base frequency in Hz.
    :return: Resistance, inductive and capacitive reactance in ohm.
    """
    omega: float = 2.0 * np.pi * frequency_hz
    has_reactor: bool = layout in (SeriesLayout.RL, SeriesLayout.RLC)
    has_capacitor: bool = layout in (SeriesLayout.C, SeriesLayout.RLC)
    return (R_OHM if has_reactor else 0.0,
            omega * L_MH * 1.0e-3 if has_reactor else 0.0,
            1.0 / (omega * C_UF * 1.0e-6) if has_capacitor else 0.0)


def rated_elements_ohm(layout: SeriesLayout) -> tuple[float, float, float]:
    """Return the analytic R, X_L and X_C in ohm of the rated test data (ElmSind, ElmScap).

    :param layout: Series layout.
    :return: Resistance, inductive and capacitive reactance in ohm.
    """
    has_reactor: bool = layout in (SeriesLayout.RL, SeriesLayout.RLC)
    has_capacitor: bool = layout in (SeriesLayout.C, SeriesLayout.RLC)
    short_circuit_ohm: float = UK_PERCENT / 100.0 * UNOM_KV ** 2 / SN_MVA
    resistance_ohm: float = PCU_KW / 1000.0 * UNOM_KV ** 2 / SN_MVA ** 2
    return (resistance_ohm if has_reactor else 0.0,
            float(np.sqrt(short_circuit_ohm ** 2 - resistance_ohm ** 2)) if has_reactor else 0.0,
            UNOM_KV ** 2 / Q_MVAR if has_capacitor else 0.0)


def set_physical(reactance: gce.SeriesReactance, layout: SeriesLayout) -> None:
    """Size a series reactance with the physical test data.

    :param reactance: Series reactance.
    :param layout: Series layout.
    :return: None.
    """
    reactance.layout = layout
    reactance.layout_input = SeriesLayoutInput.Physical
    reactance.layout_R_ohm = R_OHM
    reactance.layout_L_mH = L_MH
    reactance.layout_C_uF = C_UF


def set_rated(reactance: gce.SeriesReactance, layout: SeriesLayout) -> None:
    """Size a series reactance with the rated test data.

    :param reactance: Series reactance.
    :param layout: Series layout.
    :return: None.
    """
    reactance.layout = layout
    reactance.layout_input = SeriesLayoutInput.Rated
    reactance.rated_Sn = SN_MVA
    reactance.rated_uk = UK_PERCENT
    reactance.rated_Pcu = PCU_KW
    reactance.rated_Q = Q_MVAR
    reactance.rated_Ur = UNOM_KV


def prop_of(reactance: gce.SeriesReactance, name: str) -> GCProp:
    """Return one registered property of a series reactance.

    :param reactance: Series reactance.
    :param name: Property name.
    :return: Registered property.
    """
    return reactance.registered_properties[name]


def build_series_case(three_phase: bool, frequency_hz: float = FREQUENCY_HZ,
                      to_vnom_kv: float = UNOM_KV) -> tuple[gce.MultiCircuit, gce.SeriesReactance]:
    """Build a Thevenin source feeding a resistive load bus through one series reactance.

    :param three_phase: Prepare the source for a three-phase PF seed.
    :param frequency_hz: Grid base frequency in Hz.
    :param to_vnom_kv: Nominal voltage of the load bus in kV.
    :return: Native grid and its series reactance, with stored R/X and no layout.
    """
    grid: gce.MultiCircuit
    source_bus: gce.Bus
    grid, source_bus = build_source_grid(three_phase)
    grid.fBase = frequency_hz
    grid.generators[0].freq = frequency_hz
    load_bus: gce.Bus = grid.add_bus(gce.Bus(name="Load bus", Vnom=to_vnom_kv))
    shunt: gce.Shunt = grid.add_shunt(load_bus, gce.Shunt(name="Load", G=60.0, B=0.0))
    shunt.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    reactance: gce.SeriesReactance = gce.SeriesReactance(bus_from=source_bus, bus_to=load_bus, name="Series",
                                                         r=STORED_R, x=STORED_X)
    grid.add_series_reactance(reactance)
    return grid, reactance


def solve(grid: gce.MultiCircuit, three_phase: bool) -> tuple[object, np.ndarray, np.ndarray]:
    """Solve the PF and return its results and the ABC phasors of both buses.

    :param grid: Native grid.
    :param three_phase: Use the three-phase PF.
    :return: PF results and the ABC voltage phasors of buses 0 and 1 in pu.
    """
    options: PowerFlowOptions = PowerFlowOptions(
        solver_type=gce.SolverType.NR, retry_with_other_methods=False, tolerance=1e-12, max_iter=50,
        control_q=False)
    if three_phase:
        driver3: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
        driver3.run()
        assert bool(driver3.results.converged)
        return (driver3.results,
                np.array((driver3.results.voltage_A[0], driver3.results.voltage_B[0], driver3.results.voltage_C[0])),
                np.array((driver3.results.voltage_A[1], driver3.results.voltage_B[1], driver3.results.voltage_C[1])))
    else:
        driver: PowerFlowDriver = PowerFlowDriver(grid, options)
        driver.run()
        assert bool(driver.results.converged)
        return (driver.results, complex(driver.results.voltage[0]) * ROTATION,
                complex(driver.results.voltage[1]) * ROTATION)


def emt_options() -> EmtOptions:
    """Return the explicit-initialization DAE trapezoidal EMT options.

    :return: EMT options.
    """
    return EmtOptions(
        time_step=STEP_S, simulation_time=HORIZON_S, tolerance=SOLVER_TOLERANCE,
        solver_type=EmtSolverTypes.StructuralCompiled,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal,
        initialization_method=EmtInitializationMethod.Explicit, verbose=0)


def build_problem(grid: gce.MultiCircuit, three_phase: bool) -> tuple[EmtProblemDae, np.ndarray, np.ndarray]:
    """Solve the PF and build the explicitly initialized EMT problem.

    :param grid: Native grid.
    :param three_phase: Use the three-phase PF seed.
    :return: Problem and the PF ABC phasors of the two buses.
    """
    results: object
    from_voltages: np.ndarray
    to_voltages: np.ndarray
    results, from_voltages, to_voltages = solve(grid, three_phase)
    problem: EmtProblemDae
    if three_phase:
        problem = EmtProblemDae(grid=grid, options=emt_options(), pf_results_3ph=results, logger=Logger())
    else:
        problem = EmtProblemDae(grid=grid, options=emt_options(), pf_results=results, logger=Logger())
    return problem, from_voltages, to_voltages


@pytest.mark.parametrize(
    ("with_parallel_line", "duplicate_line_id"),
    ((False, False), (True, False), (True, True)),
    ids=("series-only", "parallel-line-unique-id", "parallel-line-shared-id"),
)
def test_series_equivalent_is_owned_by_each_emt_problem(
        with_parallel_line: bool, duplicate_line_id: bool) -> None:
    """Keep each study's series block distinct and preserve the circuit's assigned blocks.

    :param with_parallel_line: Add a line in parallel with the series reactance.
    :param duplicate_line_id: Share the parallel line idtag with the series reactance after PF.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(three_phase=False)
    set_physical(reactance, SeriesLayout.RL)
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    assert not grid.apply_all_branch_types().has_errors()
    # Assign a complete series block whose terminal mapping has no neutral.
    circuit_model: Block = get_series_impedance_emt_template(
        vf=grid.var_factory, resistance_pu=STORED_R, inductance_pu=None, capacitance_pu=None,
        name="Assigned series resistor").block
    reactance.emt_model = circuit_model

    line: gce.Line | None = None
    line_model: Block | None = None
    if with_parallel_line:
        line = grid.add_line(gce.Line(bus_from=reactance.bus_from, bus_to=reactance.bus_to,
                                     name="Parallel line", r=0.02, x=0.1, b=0.0))
        # With no shunt admittance, a two-terminal R-L block reproduces the line's PF stamp.
        line_model = get_series_impedance_emt_template(
            vf=grid.var_factory, resistance_pu=line.R, inductance_pu=line.X / (2.0 * np.pi * grid.fBase),
            capacitance_pu=None, name="Assigned parallel line R-L").block
        set_emt_model(device=line, model=line_model, var_factory=grid.var_factory)
        assert line.idtag != reactance.idtag
    else:
        pass

    # Both problems use the same circuit and PF operating point, but own their symbolic blocks.
    pf_results: object
    pf_results, _, _ = solve(grid, three_phase=False)
    if line is not None and duplicate_line_id:
        # Leave PF branch slots and results intact; only EMT sees the shared idtag.
        line.idtag = reactance.idtag
        assert line.idtag == reactance.idtag
    else:
        pass
    assert reactance.emt_model is circuit_model
    assert not circuit_model.empty()
    assert VarPowerFlowReferenceType.vf_N not in circuit_model.external_mapping
    circuit_data: dict[str, object] = circuit_model.to_dict()
    first: EmtProblemDae = EmtProblemDae(grid, emt_options(), pf_results=pf_results, logger=Logger())
    assert reactance.emt_model is circuit_model
    assert circuit_model.to_dict() == circuit_data
    first_model: Block = first.get_device_emt_model(reactance)
    first_start: np.ndarray = np.asarray(first.get_x0()).copy()
    second: EmtProblemDae = EmtProblemDae(grid, emt_options(), pf_results=pf_results, logger=Logger())
    second_model: Block = second.get_device_emt_model(reactance)

    assert first.get_device_emt_model(reactance) is first_model
    assert first_model is not second_model
    assert first_model is not circuit_model and second_model is not circuit_model
    if line is not None:
        # The line still uses its assigned block; only the reactance has a study-owned override.
        assert line.emt_model is line_model
        assert first.get_device_emt_model(line) is line_model
        assert second.get_device_emt_model(line) is line_model
        assert first_model is not line_model and second_model is not line_model
    else:
        pass
    assert reactance.emt_model is circuit_model
    assert circuit_model.to_dict() == circuit_data
    np.testing.assert_array_equal(first.get_x0(), first_start)
    assert evaluate_algebraic_residual_inf(first) < SOLVER_TOLERANCE
    assert evaluate_algebraic_residual_inf(second) < SOLVER_TOLERANCE


@pytest.mark.parametrize("layout", LAYOUTS)
def test_rated_and_physical_inputs_materialize_the_analytic_impedance(layout: SeriesLayout) -> None:
    """Materialize ElmSind/ElmScap rated data and physical R, L, C into the same total pu R/X.

    :param layout: Series layout.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    set_rated(reactance, layout)
    assert not grid.apply_all_branch_types().has_errors()
    rated: tuple[float, float, float] = rated_elements_ohm(layout)
    np.testing.assert_allclose(reactance.get_layout_elements(FREQUENCY_HZ, Logger()), rated, rtol=1.0e-12, atol=0.0)
    np.testing.assert_allclose((reactance.R, reactance.X),
                               (rated[0] / ZBASE_OHM, (rated[1] - rated[2]) / ZBASE_OHM), rtol=1.0e-12, atol=0.0)
    np.testing.assert_allclose((reactance.layout_R, reactance.layout_X), (reactance.R, reactance.X),
                               rtol=0.0, atol=0.0)
    # The same network entered as physical R (ohm), L (mH) and C (uF) at fBase.
    omega: float = 2.0 * np.pi * FREQUENCY_HZ
    other: gce.SeriesReactance = gce.SeriesReactance(bus_from=reactance.bus_from, bus_to=reactance.bus_to)
    other.layout = layout
    other.layout_input = SeriesLayoutInput.Physical
    other.layout_R_ohm = rated[0]
    other.layout_L_mH = rated[1] / omega * 1.0e3
    other.layout_C_uF = 1.0e6 / (omega * rated[2]) if rated[2] > 0.0 else 0.0
    grid.add_series_reactance(other)
    np.testing.assert_allclose((other.R, other.X), (reactance.R, reactance.X), rtol=1.0e-12, atol=1.0e-15)


@pytest.mark.parametrize("frequency_hz", (60.0, 50.0))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_physical_layout_follows_the_grid_frequency(layout: SeriesLayout, frequency_hz: float) -> None:
    """Materialize the physical data at the grid fBase on the from-bus Vnom base when added.

    :param layout: Series layout.
    :param frequency_hz: Grid base frequency in Hz.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False, frequency_hz)
    added: gce.SeriesReactance = gce.SeriesReactance(bus_from=reactance.bus_from, bus_to=reactance.bus_to)
    set_physical(added, layout)
    grid.add_series_reactance(added)
    expected: tuple[float, float, float] = physical_elements_ohm(layout, frequency_hz)
    np.testing.assert_allclose((added.R, added.X),
                               (expected[0] / ZBASE_OHM, (expected[1] - expected[2]) / ZBASE_OHM),
                               rtol=1.0e-12, atol=0.0)


def test_non_positive_elements_are_bypassed() -> None:
    """Bypass a non-positive L, C, rating or reactive power and clamp a negative R to zero.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    set_physical(reactance, SeriesLayout.RLC)
    reactance.layout_R_ohm = -3.0
    reactance.layout_L_mH = 0.0
    reactance.layout_C_uF = -1.0
    assert reactance.get_layout_elements(FREQUENCY_HZ, Logger()) == (0.0, 0.0, 0.0)
    set_rated(reactance, SeriesLayout.RLC)
    reactance.rated_Sn = 0.0
    reactance.rated_Q = -5.0
    assert reactance.get_layout_elements(FREQUENCY_HZ, Logger()) == (0.0, 0.0, 0.0)
    # A layout without any element is not materialized: no zero-impedance branch.
    logger: Logger = grid.apply_all_branch_types()
    assert not logger.has_errors()
    assert any(entry.msg == NO_ELEMENT_MESSAGE and entry.device == reactance.name for entry in logger.entries)
    assert reactance.layout_R is None and reactance.layout_X is None
    # A materialized layout whose only element vanishes at a new fBase (C at 0 Hz) drops its stale totals.
    set_physical(reactance, SeriesLayout.C)
    assert not grid.apply_all_branch_types().has_errors()
    assert reactance.layout_R is not None
    logger = Logger()
    reactance.apply_layout(grid.Sbase, 0.0, logger)
    assert any(entry.msg == NO_ELEMENT_MESSAGE and entry.device == reactance.name for entry in logger.entries)
    assert reactance.layout_R is None and reactance.layout_X is None and reactance.layout_XC is None
    assert (reactance.R, reactance.X) == (STORED_R, STORED_X)


def test_invalid_bases_and_lossy_rated_reactor_are_logged() -> None:
    """Warn when the bases are invalid (keeping the stored R/X) and when Pcu gives R above Zk.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    set_physical(reactance, SeriesLayout.RL)
    logger: Logger = Logger()
    reactance.apply_layout(0.0, FREQUENCY_HZ, logger)
    assert any(entry.msg == BASE_MESSAGE and entry.device == reactance.name for entry in logger.entries)
    assert not logger.has_errors()
    assert reactance.layout_R is None
    assert (reactance.R, reactance.X) == (STORED_R, STORED_X)
    # Pcu/1000 above uk/100 Sn: R exceeds Zk, the reactor keeps only R.
    set_rated(reactance, SeriesLayout.RL)
    reactance.rated_Pcu = 1.0e4
    logger = Logger()
    reactance.apply_layout(grid.Sbase, grid.fBase, logger)
    assert any(entry.msg == RATED_MESSAGE and entry.device == reactance.name for entry in logger.entries)
    resistance_ohm: float = 1.0e4 / 1000.0 * UNOM_KV ** 2 / SN_MVA ** 2
    assert (reactance.R, reactance.X) == pytest.approx((resistance_ohm / ZBASE_OHM, 0.0), rel=1.0e-12)
    reactance.rated_Pcu = PCU_KW
    logger = Logger()
    reactance.apply_layout(grid.Sbase, grid.fBase, logger)
    assert not any(entry.msg == RATED_MESSAGE for entry in logger.entries)


def test_layout_set_after_add_keeps_the_stored_values_until_applied(tmp_path: Path) -> None:
    """Use the stored R/X until a layout is applied, and invalidate it on every layout input edit.

    :param tmp_path: Native archive directory.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    reference: gce.MultiCircuit
    reference, _ = build_series_case(False)
    # A layout set after the reactance was added is not materialized yet.
    set_physical(reactance, SeriesLayout.RL)
    assert reactance.layout_R is None and reactance.layout_X is None
    assert (reactance.R, reactance.X) == (STORED_R, STORED_X)
    assert (reactance.R0, reactance.X0, reactance.R2, reactance.X2) == (1e-20, 1e-20, 1e-20, 1e-20)
    results: object
    reference_results: object
    results, _, _ = solve(grid, False)
    reference_results, _, _ = solve(reference, False)
    np.testing.assert_allclose(results.Sf, reference_results.Sf, rtol=1.0e-12, atol=1.0e-12)
    # Copies and files keep the pending state.
    assert reactance.copy().layout_R is None
    path: Path = tmp_path / "pending-layout.veragrid"
    assert not FileSave(circuit=grid, file_name=str(path)).save().has_errors()
    loaded: gce.MultiCircuit | None = FileOpen(str(path)).open()
    assert loaded is not None
    assert loaded.series_reactances[0].layout_R is None
    assert (loaded.series_reactances[0].R, loaded.series_reactances[0].X) == (STORED_R, STORED_X)
    # Applying materializes the layout.
    assert not grid.apply_all_branch_types().has_errors()
    expected: tuple[float, float, float] = physical_elements_ohm(SeriesLayout.RL, FREQUENCY_HZ)
    np.testing.assert_allclose((reactance.R, reactance.X),
                               (expected[0] / ZBASE_OHM, expected[1] / ZBASE_OHM), rtol=1.0e-12, atol=0.0)
    # Every layout input, even set to its current value, invalidates the materialized values.
    name: str
    value: object
    for name, value in LAYOUT_INPUT_VALUES:
        assert not grid.apply_all_branch_types().has_errors()
        assert reactance.layout_R is not None
        if name == "layout":
            reactance.layout = value
        elif name == "layout_input":
            reactance.layout_input = value
        elif name == "layout_R_ohm":
            reactance.layout_R_ohm = value
        elif name == "layout_L_mH":
            reactance.layout_L_mH = value
        elif name == "layout_C_uF":
            reactance.layout_C_uF = value
        elif name == "rated_Sn":
            reactance.rated_Sn = value
        elif name == "rated_uk":
            reactance.rated_uk = value
        elif name == "rated_Pcu":
            reactance.rated_Pcu = value
        elif name == "rated_Q":
            reactance.rated_Q = value
        else:
            reactance.rated_Ur = value
        assert reactance.layout_R is None and reactance.layout_X is None, name
        assert (reactance.R, reactance.X) == (STORED_R, STORED_X), name


def test_derived_rx_are_read_only_and_none_restores_stored_values() -> None:
    """Lock R/X while a layout governs them and give the stored values back with layout None.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    assert reactance.layout == SeriesLayout.NoLayout
    assert reactance.layout_input == SeriesLayoutInput.Physical
    assert reactance.emt_equivalent == EmtImpedanceEquivalent.Template
    name: str
    for name in ("R", "X"):
        assert reactance.is_property_editable(prop_of(reactance, name))
    for name in PHYSICAL_NAMES + RATED_NAMES + ("layout_R", "layout_X", "layout_XC"):
        assert not reactance.is_property_editable(prop_of(reactance, name))

    set_physical(reactance, SeriesLayout.RL)
    assert not grid.apply_all_branch_types().has_errors()
    derived: tuple[float, float] = (reactance.R, reactance.X)
    for name in ("R", "X", "layout_R", "layout_X", "layout_XC"):
        prop: GCProp = prop_of(reactance, name)
        assert not reactance.is_property_editable(prop)
        with pytest.raises(ValueError):
            reactance.set_value(prop, None, 0, 123.0)
    assert reactance.is_property_editable(prop_of(reactance, "layout_R_ohm"))
    assert reactance.is_property_editable(prop_of(reactance, "layout_L_mH"))
    assert not reactance.is_property_editable(prop_of(reactance, "layout_C_uF"))
    for name in RATED_NAMES:
        assert not reactance.is_property_editable(prop_of(reactance, name))
    reactance.layout_input = SeriesLayoutInput.Rated
    for name in PHYSICAL_NAMES + ("rated_Q",):
        assert not reactance.is_property_editable(prop_of(reactance, name))
    for name in ("rated_Sn", "rated_uk", "rated_Pcu", "rated_Ur"):
        assert reactance.is_property_editable(prop_of(reactance, name))
    reactance.layout_input = SeriesLayoutInput.Physical
    # The input mode edits invalidated the totals: apply them again.
    assert not grid.apply_all_branch_types().has_errors()
    # A direct assignment (file loading) is stored but does not override the layout.
    reactance.R = 0.5
    assert (reactance.R, reactance.X) == derived
    # Fixing inconsistencies and reapplying never corrupt the materialized values.
    reactance.fix_inconsistencies(Logger())
    assert not grid.apply_all_branch_types().has_errors()
    assert (reactance.R, reactance.X) == derived
    reactance.layout = SeriesLayout.NoLayout
    assert (reactance.R, reactance.X) == (0.5, STORED_X)
    reactance.set_value(prop_of(reactance, "X"), None, 0, 0.07)
    assert reactance.X == 0.07


def test_sequence_impedances_follow_the_layout_unless_explicit() -> None:
    """Give Z0 and Z2 the layout Z1 unless they were entered explicitly.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    set_physical(reactance, SeriesLayout.RLC)
    assert not grid.apply_all_branch_types().has_errors()
    z1: tuple[float, float] = (reactance.R, reactance.X)
    assert (reactance.R0, reactance.X0) == z1
    assert (reactance.R2, reactance.X2) == z1
    reactance.X0 = 0.3
    reactance.R2 = 0.02
    assert (reactance.R0, reactance.X0) == (1e-20, 0.3)
    assert (reactance.R2, reactance.X2) == (0.02, 1e-20)
    reactance.layout = SeriesLayout.NoLayout
    assert (reactance.R0, reactance.X0, reactance.R2, reactance.X2) == (1e-20, 0.3, 0.02, 1e-20)


@pytest.mark.parametrize("three_phase", (False, True))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_power_flows_consume_the_layout_impedance(layout: SeriesLayout, three_phase: bool) -> None:
    """Give PF and PF3 the same flows as a plain reactance with the materialized R/X.

    :param layout: Series layout.
    :param three_phase: Use the three-phase PF.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(three_phase)
    set_physical(reactance, layout)
    assert not grid.apply_all_branch_types().has_errors()
    expected: tuple[float, float, float] = physical_elements_ohm(layout, FREQUENCY_HZ)
    reference: gce.MultiCircuit
    reference_reactance: gce.SeriesReactance
    reference, reference_reactance = build_series_case(three_phase)
    reference_reactance.R = expected[0] / ZBASE_OHM
    reference_reactance.X = (expected[1] - expected[2]) / ZBASE_OHM
    reference_reactance.R0 = reference_reactance.R
    reference_reactance.X0 = reference_reactance.X
    reference_reactance.R2 = reference_reactance.R
    reference_reactance.X2 = reference_reactance.X
    results: object
    reference_results: object
    results, _, _ = solve(grid, three_phase)
    reference_results, _, _ = solve(reference, three_phase)
    if three_phase:
        np.testing.assert_allclose(
            np.array((results.Sf_A, results.Sf_B, results.Sf_C, results.St_A, results.St_B, results.St_C)),
            np.array((reference_results.Sf_A, reference_results.Sf_B, reference_results.Sf_C,
                      reference_results.St_A, reference_results.St_B, reference_results.St_C)),
            rtol=1.0e-10, atol=1.0e-10)
    else:
        np.testing.assert_allclose(results.Sf, reference_results.Sf, rtol=1.0e-10, atol=1.0e-10)
        np.testing.assert_allclose(results.St, reference_results.St, rtol=1.0e-10, atol=1.0e-10)


def test_layout_persists_through_save_reopen_and_copy(tmp_path: Path) -> None:
    """Persist the layout data, the materialized R/X and the stored R/X.

    :param tmp_path: Native archive directory.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    set_rated(reactance, SeriesLayout.RLC)
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    assert not grid.apply_all_branch_types().has_errors()
    derived: tuple[float, float] = (reactance.R, reactance.X)
    path: Path = tmp_path / "series-layout.veragrid"
    assert not FileSave(circuit=grid, file_name=str(path)).save().has_errors()
    stored: bytes = b""
    archive: zipfile.ZipFile
    with zipfile.ZipFile(path) as archive:
        member: str
        for member in archive.namelist():
            stored += archive.read(member)
    assert b"R-L-C" in stored and b"Rated" in stored
    loaded: gce.MultiCircuit | None = FileOpen(str(path)).open()
    assert loaded is not None
    reopened: gce.SeriesReactance = loaded.series_reactances[0]
    assert reopened.layout == SeriesLayout.RLC
    assert reopened.layout_input == SeriesLayoutInput.Rated
    assert reopened.emt_equivalent == EmtImpedanceEquivalent.ConstantZSeries
    np.testing.assert_allclose(
        (reopened.rated_Sn, reopened.rated_uk, reopened.rated_Pcu, reopened.rated_Q, reopened.rated_Ur),
        (SN_MVA, UK_PERCENT, PCU_KW, Q_MVAR, UNOM_KV), rtol=0.0, atol=0.0)
    assert (reopened.R, reopened.X) == derived
    original_results: object
    reopened_results: object
    original_results, _, _ = solve(grid, False)
    reopened_results, _, _ = solve(loaded, False)
    np.testing.assert_allclose(reopened_results.Sf, original_results.Sf, rtol=1.0e-12, atol=1.0e-14)
    copied: gce.SeriesReactance = reopened.copy()
    assert (copied.R, copied.X) == derived
    copied.layout = SeriesLayout.NoLayout
    reopened.layout = SeriesLayout.NoLayout
    assert (copied.R, copied.X) == (STORED_R, STORED_X)
    assert (reopened.R, reopened.X) == (STORED_R, STORED_X)


def test_change_base_matches_a_reapply() -> None:
    """Scale the materialized and the stored R/X like a reapply on the new Sbase.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    set_physical(reactance, SeriesLayout.RLC)
    assert not grid.apply_all_branch_types().has_errors()
    grid.change_base(2.0 * SYSTEM_BASE_MVA)
    scaled: tuple[float, float] = (reactance.R, reactance.X)
    assert not grid.apply_all_branch_types().has_errors()
    np.testing.assert_allclose(scaled, (reactance.R, reactance.X), rtol=1.0e-12, atol=0.0)
    expected: tuple[float, float, float] = physical_elements_ohm(SeriesLayout.RLC, FREQUENCY_HZ)
    np.testing.assert_allclose(scaled, (2.0 * expected[0] / ZBASE_OHM, 2.0 * (expected[1] - expected[2]) / ZBASE_OHM),
                               rtol=1.0e-12, atol=0.0)
    reactance.layout = SeriesLayout.NoLayout
    np.testing.assert_allclose((reactance.R, reactance.X), (2.0 * STORED_R, 2.0 * STORED_X), rtol=1.0e-12, atol=0.0)


def test_layout_none_keeps_the_stored_values_and_template_model() -> None:
    """Keep every getter, the snapshot and the EMT model of a reactance without layout.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False)
    model: Block = reactance.emt_model
    reactance.layout_R_ohm = 9.0
    reactance.layout_L_mH = 9.0
    assert not grid.apply_all_branch_types().has_errors()
    assert (reactance.R, reactance.X, reactance.R0, reactance.X0, reactance.R2, reactance.X2) == (
        STORED_R, STORED_X, 1e-20, 1e-20, 1e-20, 1e-20)
    assert reactance.get_snapshot_value(prop_of(reactance, "R")) == STORED_R
    assert reactance.get_snapshot_value(prop_of(reactance, "X")) == STORED_X
    assert reactance.emt_model is model


@pytest.mark.parametrize("three_phase", (False, True))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_emt_builds_the_exact_series_network(layout: SeriesLayout, three_phase: bool) -> None:
    """Build the per-phase series R-L, C or R-L-C network, start periodic and stay on the PF phasor.

    :param layout: Series layout.
    :param three_phase: Use the three-phase PF seed.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(three_phase)
    set_physical(reactance, layout)
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    assert not grid.apply_all_branch_types().has_errors()
    template_model: Block = reactance.emt_model
    problem: EmtProblemDae
    from_voltages: np.ndarray
    to_voltages: np.ndarray
    problem, from_voltages, to_voltages = build_problem(grid, three_phase)
    runtime_model: Block = problem.get_device_emt_model(reactance)
    assert runtime_model is not template_model
    assert reactance.emt_model is template_model
    assert any(entry.msg == EMT_MESSAGE and entry.device == reactance.name for entry in problem.logger.entries)
    assert problem.initialization_report is not None
    assert problem.initialization_report.status == EmtInitializationStatus.RESOLVED
    assert evaluate_algebraic_residual_inf(problem) < SOLVER_TOLERANCE
    # The runtime elements are the layout on the EMT base Zbase = Vnom^2/Sbase.
    omega: float = 2.0 * np.pi * FREQUENCY_HZ
    elements: tuple[float, float, float] = physical_elements_ohm(layout, FREQUENCY_HZ)
    expected: dict[str, float] = dict()
    if layout != SeriesLayout.C:
        expected["R"] = elements[0] / ZBASE_OHM
        expected["L"] = elements[1] / ZBASE_OHM / omega
    else:
        pass
    if layout != SeriesLayout.RL:
        expected["C"] = ZBASE_OHM / (omega * elements[2])
    else:
        pass
    label: str
    for label in ("A", "B", "C"):
        values: dict[str, float] = model_values(problem, runtime_model, label)
        assert set(values) == set(expected)
        key: str
        for key in expected:
            assert values[key] == pytest.approx(expected[key], rel=1.0e-12)
    # The start current is the PF phasor I = (Vf - Vt)/Z of each phase.
    impedance: complex = complex(reactance.R, reactance.X)
    phase_currents: np.ndarray = (from_voltages - to_voltages) / impedance
    indices: list[int] = list(problem.get_var_idx(runtime_model.external_mapping[key]) for key in FIF_KEYS)
    to_indices: list[int] = list(problem.get_var_idx(runtime_model.external_mapping[key]) for key in TIT_KEYS)
    start: np.ndarray = problem.get_x0()[indices]
    peak: float = float(np.sqrt(2.0) * np.max(np.abs(phase_currents)))
    np.testing.assert_allclose(start, np.sqrt(2.0) * np.imag(phase_currents), rtol=0.0, atol=1.0e-6 * peak)
    # The to-terminal current is the same series current entering the to bus.
    np.testing.assert_allclose(problem.get_x0()[to_indices], -np.sqrt(2.0) * np.imag(phase_currents),
                               rtol=0.0, atol=1.0e-6 * peak)
    problem.set_events_group(emt_events_group=EmtEventsGroup())
    solver = build_emt_solver(options=emt_options(), problem=problem, t0=0.0, t_end=HORIZON_S, h=STEP_S,
                              method=DynamicIntegrationMethod.DaeTrapezoidal)
    times: np.ndarray
    values_t: np.ndarray
    initialized: bool
    converged: bool
    times, values_t, _, initialized, converged = solver.simulate(boundary_updater=problem)
    assert initialized and converged and np.all(np.isfinite(values_t))
    expected_currents: np.ndarray = np.imag(
        np.sqrt(2.0) * phase_currents[None, :] * np.exp(1j * omega * times[:, None]))
    assert float(np.max(np.abs(values_t[:, indices] - expected_currents))) < 2.0e-3 * peak


@pytest.mark.parametrize("reactance_pu", (0.05, -0.05))
def test_emt_without_layout_derives_rl_or_rc_from_rx(reactance_pu: float) -> None:
    """Build R-L for X > 0 and R-C for X < 0 from the stored R/X of a reactance without layout.

    :param reactance_pu: Stored series reactance in pu.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False, 50.0)
    reactance.X = reactance_pu
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZParallel
    problem: EmtProblemDae
    problem, _, _ = build_problem(grid, False)
    assert evaluate_algebraic_residual_inf(problem) < SOLVER_TOLERANCE
    omega: float = 2.0 * np.pi * 50.0
    expected: dict[str, float] = dict({"R": STORED_R})
    if reactance_pu > 0.0:
        expected["L"] = reactance_pu / omega
    else:
        expected["C"] = 1.0 / (omega * -reactance_pu)
    values: dict[str, float] = model_values(problem, problem.get_device_emt_model(reactance), "A")
    assert set(values) == set(expected)
    key: str
    for key in expected:
        assert values[key] == pytest.approx(expected[key], rel=1.0e-12)


@pytest.mark.parametrize("three_phase", (False, True))
def test_emt_uses_the_materialized_values_of_a_stale_grid(three_phase: bool) -> None:
    """Build EMT from the materialized R/X the PF used, and keep the template when not materialized.

    The layout is applied at 60 Hz and the grid fBase then moves to 50 Hz
    without reapplying: PF uses the materialized 60 Hz R/X, so EMT must build
    L and C that give the same X at the EMT frequency.

    :param three_phase: Use the three-phase PF seed.
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(three_phase)
    set_physical(reactance, SeriesLayout.RLC)
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    assert not grid.apply_all_branch_types().has_errors()
    elements: tuple[float, float, float] = physical_elements_ohm(SeriesLayout.RLC, FREQUENCY_HZ)
    grid.fBase = 50.0
    grid.generators[0].freq = 50.0
    omega: float = 2.0 * np.pi * 50.0
    problem: EmtProblemDae
    from_voltages: np.ndarray
    to_voltages: np.ndarray
    problem, from_voltages, to_voltages = build_problem(grid, three_phase)
    assert evaluate_algebraic_residual_inf(problem) < SOLVER_TOLERANCE
    expected: dict[str, float] = dict({"R": elements[0] / ZBASE_OHM, "L": elements[1] / ZBASE_OHM / omega,
                                       "C": ZBASE_OHM / (omega * elements[2])})
    runtime_model: Block = problem.get_device_emt_model(reactance)
    values: dict[str, float] = model_values(problem, runtime_model, "A")
    assert set(values) == set(expected)
    key: str
    for key in expected:
        assert values[key] == pytest.approx(expected[key], rel=1.0e-12)
    phase_currents: np.ndarray = (from_voltages - to_voltages) / complex(reactance.R, reactance.X)
    indices: list[int] = list(problem.get_var_idx(runtime_model.external_mapping[key]) for key in FIF_KEYS)
    peak: float = float(np.sqrt(2.0) * np.max(np.abs(phase_currents)))
    np.testing.assert_allclose(problem.get_x0()[indices], np.sqrt(2.0) * np.imag(phase_currents),
                               rtol=0.0, atol=1.0e-6 * peak)
    # An edited layout that was not applied again keeps the template model.
    template_model: Block = reactance.get_snapshot_value(prop_of(reactance, "emt_model"))
    reactance.layout_L_mH = 2.0 * L_MH
    problem, _, _ = build_problem(grid, three_phase)
    assert problem.get_device_emt_model(reactance) is template_model
    assert reactance.emt_model is template_model
    assert any(entry.msg == NOT_APPLIED_MESSAGE and entry.device == reactance.name
               for entry in problem.logger.entries)


@pytest.mark.parametrize("layout", (SeriesLayout.NoLayout, SeriesLayout.RL))
@pytest.mark.parametrize("zero_factor,negative_factor", ((1.0, 1.0), (3.0, 1.0), (1.0, 3.0)))
def test_emt_matches_pf3_sequence_impedances_under_unbalance(zero_factor: float, negative_factor: float,
                                                             layout: SeriesLayout) -> None:
    """Start on the PF3 phase currents when Z0 = Z2 = Z1, and never drop an explicit Z0 or Z2 that differs.

    PF3 stamps the phase admittance from Z0, Z1 and Z2 through Fortescue.
    With an unbalanced load, an explicit Z0 equal to Z1 keeps that matrix
    diagonal and the per-phase EMT network starts on the PF3 currents; a
    different Z0 or Z2 couples the phases, so the per-phase network would be wrong
    and EMT keeps the template model with a warning naming the reason.

    :param zero_factor: Explicit Z0 as a multiple of Z1.
    :param negative_factor: Explicit Z2 as a multiple of Z1.
    :param layout: Series layout (None uses the stored R/X).
    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(True)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.Ga = 30.0
    shunt.Gb = 20.0
    shunt.Gc = 10.0
    if layout == SeriesLayout.RL:
        set_physical(reactance, layout)
        assert not grid.apply_all_branch_types().has_errors()
    else:
        pass
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    positive: complex = complex(reactance.R, reactance.X)
    reactance.R0 = zero_factor * positive.real
    reactance.X0 = zero_factor * positive.imag
    reactance.R2 = negative_factor * positive.real
    reactance.X2 = negative_factor * positive.imag
    template_model: Block = reactance.emt_model
    problem: EmtProblemDae
    from_voltages: np.ndarray
    to_voltages: np.ndarray
    problem, from_voltages, to_voltages = build_problem(grid, True)
    # The unbalanced load gives the load bus a zero-sequence voltage.
    assert abs(np.sum(to_voltages)) > 1.0e-4
    # PF3 phase currents through the Fortescue admittance of Z0, Z1 and Z2.
    rotation: complex = np.exp(2.0j * np.pi / 3.0)
    transform: np.ndarray = np.array(((1.0, 1.0, 1.0), (1.0, rotation ** 2, rotation), (1.0, rotation, rotation ** 2)))
    sequence_impedance: np.ndarray = np.array((zero_factor * positive, positive, negative_factor * positive))
    sequence_admittance: np.ndarray = np.diag(1.0 / sequence_impedance)
    phase_admittance: np.ndarray = transform @ sequence_admittance @ np.linalg.inv(transform)
    pf3_currents: np.ndarray = phase_admittance @ (from_voltages - to_voltages)
    diagonal_currents: np.ndarray = (from_voltages - to_voltages) / positive
    peak: float = float(np.sqrt(2.0) * np.max(np.abs(pf3_currents)))
    runtime_model: Block = problem.get_device_emt_model(reactance)
    assert reactance.emt_model is template_model
    if zero_factor == 1.0 and negative_factor == 1.0:
        assert runtime_model is not template_model
        assert evaluate_algebraic_residual_inf(problem) < SOLVER_TOLERANCE
        indices: list[int] = list(problem.get_var_idx(runtime_model.external_mapping[key]) for key in FIF_KEYS)
        np.testing.assert_allclose(problem.get_x0()[indices], np.sqrt(2.0) * np.imag(pf3_currents),
                                   rtol=0.0, atol=1.0e-6 * peak)
        assert reactance.is_sequence_balanced()
    else:
        # The coupled PF3 currents differ from a per-phase Z1 network: Z0 or Z2 must not be dropped.
        assert float(np.max(np.abs(pf3_currents - diagonal_currents))) > 1.0e-3 * float(np.max(np.abs(pf3_currents)))
        assert runtime_model is template_model
        assert any(entry.msg == SEQUENCE_MESSAGE and entry.device == reactance.name
                   for entry in problem.logger.entries)
        assert not any(entry.msg == EMT_MESSAGE for entry in problem.logger.entries)
        assert not reactance.is_sequence_balanced()


def test_template_selection_and_unequal_vnom_keep_the_template_model() -> None:
    """Keep the template model for Template and, with a warning, for unequal terminal Vnom.

    :return: None.
    """
    grid: gce.MultiCircuit
    reactance: gce.SeriesReactance
    grid, reactance = build_series_case(False, to_vnom_kv=220.0)
    set_physical(reactance, SeriesLayout.RL)
    assert not grid.apply_all_branch_types().has_errors()
    model: Block = reactance.emt_model
    logger: Logger = Logger()
    problem: EmtProblemDae = EmtProblemDae(grid=grid, options=emt_options(), pf_results=solve(grid, False)[0],
                                           logger=logger)
    assert problem.get_device_emt_model(reactance) is model
    assert reactance.emt_model is model
    assert not any(entry.msg in (EMT_MESSAGE, VNOM_MESSAGE) for entry in problem.logger.entries)
    reactance.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    problem = EmtProblemDae(grid=grid, options=emt_options(), pf_results=solve(grid, False)[0], logger=Logger())
    assert problem.get_device_emt_model(reactance) is model
    assert reactance.emt_model is model
    assert any(entry.msg == VNOM_MESSAGE and entry.device == reactance.name for entry in problem.logger.entries)
