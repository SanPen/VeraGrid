# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""ElmShnt-like filter layouts of the static Shunt as the single source of truth.

A fixed ``Shunt`` with a filter layout (R-L, C, R-L-C, R-L-C-Rp) derives its
branch elements from design data (Qtot at Unom, tuning order, quality factor)
or from direct layout data (R, X, B at fnom, Rp), like PowerFactory ElmShnt.
Its G/B are then derived at fnom and read-only, so the balanced and
three-phase power flows consume the layout admittance, and the EMT
constant-impedance equivalent builds the exact layout network. Without a
layout nothing changes. The expected element values below are computed
independently from the ElmShnt r1031 formulas (totals over three phases,
3PH-D row ``Xrea = 3 Un^2/Qrea``, ``Bcap = Qcap/(3 Un^2)``).
"""

import zipfile
from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import LogEntry
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.Simulations.EMT.problems.emt_problem_dae import EmtProblemDae
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import (
    EmtImpedanceEquivalent,
    ShuntConnectionType,
    ShuntFilterInput,
    ShuntFilterLayout,
)
from tests.EMT.test_load_emt_equivalent import (
    SYSTEM_BASE_MVA,
    OMEGA,
    PHASES,
    solve_power_flow,
)
from tests.EMT.test_shunt_emt_equivalent import (
    FIXED_MESSAGE,
    PHASE_MESSAGE,
    ShuntRun,
    build_problem,
    build_source_grid,
    expected_consumption,
    run_shunt_case,
)

UNOM_KV: float = 230.0
Q_TOTAL_MVAR: float = 30.0
TUNING_ORDER: float = 4.7
QUALITY: float = 40.0
PARALLEL_R_OHM: float = 900.0
OPEN_MESSAGE: str = "Shunt filter layout has no finite admittance; EMT keeps its template model"
LAYOUTS: tuple[ShuntFilterLayout, ...] = (ShuntFilterLayout.RL, ShuntFilterLayout.C, ShuntFilterLayout.RLC,
                                          ShuntFilterLayout.RLCRp)
DERIVED_NAMES: tuple[str, ...] = ("G", "B", "Ga", "Gb", "Gc", "Ba", "Bb", "Bc")
DESIGN_NAMES: tuple[str, ...] = ("filter_Q", "filter_nres", "filter_quality")
LAYOUT_NAMES: tuple[str, ...] = ("filter_R", "filter_X", "filter_B")


def branch_voltage_squared(connection: ShuntConnectionType) -> float:
    """Return the squared nominal branch voltage in kV^2.

    :param connection: Shunt connection.
    :return: ``Un^2`` for a delta branch, ``Un^2/3`` for a star branch.
    """
    if connection == ShuntConnectionType.Delta:
        return UNOM_KV ** 2
    else:
        return UNOM_KV ** 2 / 3.0


def elmshnt_elements(layout: ShuntFilterLayout, connection: ShuntConnectionType, quality: float,
                     parallel_r: float) -> tuple[float, float, float, float]:
    """Return the ElmShnt branch elements from the design data, from the reference totals.

    :param layout: Filter layout.
    :param connection: Shunt connection.
    :param quality: Quality factor at fnom.
    :param parallel_r: Parallel resistance in ohm.
    :return: ``(R ohm, X ohm at fnom, B S at fnom, Rp ohm)`` of one branch.
    """
    if layout == ShuntFilterLayout.RL:
        q_rea: float = Q_TOTAL_MVAR
        q_cap: float = 0.0
    elif layout == ShuntFilterLayout.C:
        q_rea = 0.0
        q_cap = Q_TOTAL_MVAR
    else:
        q_cap = Q_TOTAL_MVAR * (1.0 - 1.0 / TUNING_ORDER ** 2)
        q_rea = Q_TOTAL_MVAR * (TUNING_ORDER ** 2 - 1.0)
    if connection == ShuntConnectionType.Delta:
        # 3PH-D row of ElmShnt r1031.
        reactance: float = 3.0 * UNOM_KV ** 2 / q_rea if q_rea > 0.0 else 0.0
        susceptance: float = q_cap / (3.0 * UNOM_KV ** 2)
    else:
        # Star: phase voltage Un/sqrt(3), one third of the power per phase.
        reactance = UNOM_KV ** 2 / q_rea if q_rea > 0.0 else 0.0
        susceptance = q_cap / UNOM_KV ** 2
    resistance: float = reactance / quality if quality > 0.0 else 0.0
    rp: float = parallel_r if layout == ShuntFilterLayout.RLCRp else 0.0
    return resistance, reactance, susceptance, rp


def layout_admittance(layout: ShuntFilterLayout, resistance: float, reactance: float, susceptance: float,
                      parallel_r: float, harmonic: float) -> complex:
    """Return the admittance of one layout branch at ``harmonic * fnom``.

    :param layout: Filter layout.
    :param resistance: Series resistance.
    :param reactance: Inductive reactance at fnom.
    :param susceptance: Capacitive susceptance at fnom.
    :param parallel_r: Resistance in parallel with the R-L part (0 = absent).
    :param harmonic: Frequency over fnom.
    :return: Complex admittance in the inverse unit of the impedances.
    """
    if layout == ShuntFilterLayout.C:
        return 1j * harmonic * susceptance
    else:
        arm: complex = complex(resistance, harmonic * reactance)
        if layout == ShuntFilterLayout.RLCRp and parallel_r > 0.0:
            arm = parallel_r * arm / (parallel_r + arm)
        else:
            pass
        if layout == ShuntFilterLayout.RL:
            return 1.0 / arm
        else:
            return 1.0 / (arm - 1j / (harmonic * susceptance))


def expected_phase_power(layout: ShuntFilterLayout, connection: ShuntConnectionType) -> complex:
    """Return the independent per-phase G + jB in MW/MVAr at Unom of the design case.

    :param layout: Filter layout.
    :param connection: Shunt connection.
    :return: Branch admittance power at the nominal branch voltage.
    """
    elements: tuple[float, float, float, float] = elmshnt_elements(layout, connection, QUALITY, PARALLEL_R_OHM)
    return layout_admittance(layout, elements[0], elements[1], elements[2], elements[3], 1.0) * \
        branch_voltage_squared(connection)


def add_filter(grid: gce.MultiCircuit, bus: gce.Bus, layout: ShuntFilterLayout,
               connection: ShuntConnectionType) -> gce.Shunt:
    """Add one design-mode filter shunt with stale stored G/B to a bus.

    :param grid: Native grid.
    :param bus: Bus of the filter.
    :param layout: Filter layout.
    :param connection: Shunt connection.
    :return: Filter shunt.
    """
    shunt: gce.Shunt = grid.add_shunt(bus, gce.Shunt(name="Filter", G=1.0, B=-2.0, G1=0.3, B1=-0.7))
    shunt.conn = connection
    shunt.filter_layout = layout
    shunt.filter_input = ShuntFilterInput.Design
    shunt.filter_Q = Q_TOTAL_MVAR
    shunt.filter_nres = TUNING_ORDER
    shunt.filter_quality = QUALITY
    shunt.filter_Rp = PARALLEL_R_OHM
    return shunt


def build_filter_case(layout: ShuntFilterLayout, connection: ShuntConnectionType,
                      equivalent: EmtImpedanceEquivalent, three_phase: bool) -> gce.MultiCircuit:
    """Build one Thevenin-fed bus with one design-mode filter shunt.

    :param layout: Filter layout.
    :param connection: Shunt connection.
    :param equivalent: EMT equivalent selection.
    :param three_phase: Prepare the source for a three-phase PF seed.
    :return: Native grid.
    """
    grid: gce.MultiCircuit
    bus: gce.Bus
    grid, bus = build_source_grid(three_phase)
    shunt: gce.Shunt = add_filter(grid, bus, layout, connection)
    shunt.emt_equivalent = equivalent
    return grid


def prop_of(shunt: gce.Shunt, name: str) -> GCProp:
    """Return one registered property of a shunt.

    :param shunt: Shunt.
    :param name: Property name.
    :return: Registered property.
    """
    prop: GCProp
    for prop in shunt.property_list:
        if prop.name == name:
            return prop
        else:
            pass
    raise AssertionError(name)


def derived_values(shunt: gce.Shunt) -> np.ndarray:
    """Return the eight G/B values the static consumers read.

    :param shunt: Shunt.
    :return: ``G, B, Ga, Gb, Gc, Ba, Bb, Bc``.
    """
    return np.array((shunt.G, shunt.B, shunt.Ga, shunt.Gb, shunt.Gc, shunt.Ba, shunt.Bb, shunt.Bc))


def model_values(problem: EmtProblemDae, model: Block, label: str) -> dict[str, float]:
    """Read the runtime R, L, C and Rp of one branch of an EMT model.

    :param problem: Initialized EMT problem.
    :param model: Shunt EMT model.
    :param label: Branch label, ``A`` for star or ``AB`` for delta.
    :return: Component values in pu keyed by ``R``, ``L``, ``C`` and ``Rp``.
    """
    values: dict[str, float] = dict()
    owner: Block
    variable: Var
    for owner in model.get_all_blocks():
        for variable in owner.event_dict:
            key: str = variable.name.split("_")[0]
            if variable.name == f"{key}_{label}" and key in ("R", "L", "C", "Rp"):
                values[key] = float(problem.event_params_values[problem.uid2idx_event_params[variable.uid]])
            else:
                pass
    return values


@pytest.mark.parametrize("connection", (ShuntConnectionType.GroundedStar, ShuntConnectionType.Delta))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_design_elements_follow_elmshnt_formulas(layout: ShuntFilterLayout,
                                                 connection: ShuntConnectionType) -> None:
    """Derive R, X, B and Rp from Qtot, nres and q like ElmShnt, and G/B from them at fnom.

    :param layout: Filter layout.
    :param connection: Star or delta (the ElmShnt 3PH-D row).
    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(layout, connection, EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    expected: tuple[float, float, float, float] = elmshnt_elements(layout, connection, QUALITY, PARALLEL_R_OHM)
    np.testing.assert_allclose(shunt.get_filter_elements(), expected, rtol=1.0e-12, atol=0.0)
    if layout in (ShuntFilterLayout.RLC, ShuntFilterLayout.RLCRp):
        # The series L-C resonates at the tuning order: h X = 1/(h B).
        assert abs(1.0 / np.sqrt(expected[1] * expected[2]) - TUNING_ORDER) < 1.0e-12
    else:
        pass
    # Net reactive power at Unom without losses equals Qtot.
    if layout != ShuntFilterLayout.RLCRp:
        lossless: complex = layout_admittance(layout, 0.0, expected[1], expected[2], 0.0, 1.0)
        net_q: float = 3.0 * abs(lossless.imag) * branch_voltage_squared(connection)
        assert abs(net_q - Q_TOTAL_MVAR) < 1.0e-9
    else:
        pass
    phase: complex = expected_phase_power(layout, connection)
    np.testing.assert_allclose(derived_values(shunt),
                               (3.0 * phase.real, 3.0 * phase.imag, phase.real, phase.real, phase.real,
                                phase.imag, phase.imag, phase.imag), rtol=1.0e-12, atol=0.0)
    assert (phase.imag < 0.0) == (layout == ShuntFilterLayout.RL)
    harmonic: float
    for harmonic in (1.0, 5.0):
        assert abs(shunt.get_filter_admittance(harmonic)
                   - layout_admittance(layout, expected[0], expected[1], expected[2], expected[3], harmonic)) \
            <= 1.0e-12 * abs(shunt.get_filter_admittance(harmonic))


@pytest.mark.parametrize("layout", (ShuntFilterLayout.RL, ShuntFilterLayout.RLC))
def test_zero_quality_factor_gives_zero_resistance(layout: ShuntFilterLayout) -> None:
    """Take ``q = 0`` as a lossless reactor, as ElmShnt does.

    :param layout: Layout with an R-L part.
    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(layout, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.filter_quality = 0.0
    elements: tuple[float, float, float, float] = shunt.get_filter_elements()
    assert elements[0] == 0.0 and elements[1] > 0.0
    assert shunt.G == 0.0 and shunt.B != 0.0


def test_zero_parallel_resistance_is_ignored() -> None:
    """Treat ``Rp = 0`` as not considered: R-L-C-Rp then equals R-L-C.

    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.RLCRp, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    damped: np.ndarray = derived_values(shunt)
    shunt.filter_Rp = 0.0
    undamped: np.ndarray = derived_values(shunt)
    shunt.filter_layout = ShuntFilterLayout.RLC
    np.testing.assert_allclose(undamped, derived_values(shunt), rtol=0.0, atol=0.0)
    assert float(np.max(np.abs(damped - undamped))) > 1.0e-3


@pytest.mark.parametrize("connection", (ShuntConnectionType.GroundedStar, ShuntConnectionType.Delta))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_layout_inputs_reproduce_design(layout: ShuntFilterLayout, connection: ShuntConnectionType) -> None:
    """Give the same G/B from the direct layout R, X, B and Rp as from the design data.

    :param layout: Filter layout.
    :param connection: Shunt connection.
    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(layout, connection, EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    design: np.ndarray = derived_values(shunt)
    elements: tuple[float, float, float, float] = elmshnt_elements(layout, connection, QUALITY, PARALLEL_R_OHM)
    shunt.filter_input = ShuntFilterInput.Layout
    shunt.filter_R = elements[0]
    shunt.filter_X = elements[1]
    shunt.filter_B = elements[2] * 1.0e6
    np.testing.assert_allclose(derived_values(shunt), design, rtol=1.0e-12, atol=0.0)
    # Layout inputs, not the design data, now govern the admittance.
    shunt.filter_Q = 3.0 * Q_TOTAL_MVAR
    np.testing.assert_allclose(derived_values(shunt), design, rtol=1.0e-12, atol=0.0)


@pytest.mark.parametrize("three_phase,connection", (
        (False, ShuntConnectionType.GroundedStar),
        (True, ShuntConnectionType.GroundedStar),
        (True, ShuntConnectionType.FloatingStar),
        (True, ShuntConnectionType.Delta),
))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_power_flows_consume_layout_admittance(layout: ShuntFilterLayout, three_phase: bool,
                                               connection: ShuntConnectionType) -> None:
    """Draw at the bus exactly the power of a plain shunt holding the layout admittance at fnom.

    :param layout: Filter layout.
    :param three_phase: Use the three-phase PF.
    :param connection: Shunt connection.
    :return: None.
    """
    phase: complex = expected_phase_power(layout, connection)
    powers: list[np.ndarray] = list()
    use_filter: bool
    for use_filter in (True, False):
        grid: gce.MultiCircuit
        bus: gce.Bus
        grid, bus = build_source_grid(three_phase)
        if use_filter:
            add_filter(grid, bus, layout, connection)
        else:
            reference: gce.Shunt = grid.add_shunt(bus, gce.Shunt(
                name="Reference", G=3.0 * phase.real, B=3.0 * phase.imag, G1=phase.real, G2=phase.real,
                G3=phase.real, B1=phase.imag, B2=phase.imag, B3=phase.imag))
            reference.conn = connection
        results: object
        results, _ = solve_power_flow(grid, three_phase)
        if three_phase:
            powers.append(np.array((results.Sbus_A[0], results.Sbus_B[0], results.Sbus_C[0])))
        else:
            powers.append(np.array((results.Sbus[0],)))
    assert float(np.max(np.abs(powers[0]))) > 1.0e-3
    np.testing.assert_allclose(powers[0], powers[1], rtol=1.0e-10, atol=1.0e-12)


def test_derived_gb_are_read_only_and_none_restores_stored_values() -> None:
    """Lock G/B while a layout governs them and give the stored values back with layout None.

    :return: None.
    """
    plain: gce.Shunt = gce.Shunt(name="Plain", G=1.0, B=-2.0, G1=0.3, B1=-0.7)
    assert plain.filter_layout == ShuntFilterLayout.NoLayout
    assert plain.filter_input == ShuntFilterInput.Design
    stored: np.ndarray = derived_values(plain)
    np.testing.assert_allclose(stored, (1.0, -2.0, 0.3, 0.0, 0.0, -0.7, 0.0, 0.0), rtol=0.0, atol=0.0)
    name: str
    for name in DERIVED_NAMES:
        assert plain.is_property_editable(prop_of(plain, name))

    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.RLC, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    derived: np.ndarray = derived_values(shunt)
    for name in DERIVED_NAMES:
        prop: GCProp = prop_of(shunt, name)
        assert not shunt.is_property_editable(prop)
        with pytest.raises(ValueError):
            shunt.set_value(prop, None, 0, 123.0)
    for name in DESIGN_NAMES:
        assert shunt.is_property_editable(prop_of(shunt, name))
    for name in LAYOUT_NAMES:
        assert not shunt.is_property_editable(prop_of(shunt, name))
    # A direct assignment (file loading) is stored but does not override the layout.
    shunt.B = 99.0
    np.testing.assert_allclose(derived_values(shunt), derived, rtol=0.0, atol=0.0)
    assert shunt.get_Y_at(None, 0) == complex(derived[0], derived[1])
    shunt.filter_input = ShuntFilterInput.Layout
    for name in DESIGN_NAMES:
        assert not shunt.is_property_editable(prop_of(shunt, name))
    for name in LAYOUT_NAMES:
        assert shunt.is_property_editable(prop_of(shunt, name))
    shunt.filter_layout = ShuntFilterLayout.NoLayout
    np.testing.assert_allclose(derived_values(shunt), (1.0, 99.0, 0.3, 0.0, 0.0, -0.7, 0.0, 0.0),
                               rtol=0.0, atol=0.0)
    shunt.set_value(prop_of(shunt, "B"), None, 0, 7.0)
    assert shunt.B == 7.0


def test_profiles_follow_layout_only_when_set() -> None:
    """Read the time-series profiles without a layout and the derived value at every step with one.

    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.C, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    derived: complex = shunt.get_Ya_at(None, 0)
    shunt.filter_layout = ShuntFilterLayout.NoLayout
    shunt.B_prof = np.array((5.0, 6.0))
    shunt.Ba_prof = np.array((1.5, 2.5))
    assert shunt.get_B_at(1, 0) == 6.0 and shunt.get_Ba_at(1, 0) == 2.5
    shunt.filter_layout = ShuntFilterLayout.C
    t: int
    for t in (0, 1):
        assert shunt.get_Ya_at(t, 0) == derived
        assert shunt.get_Y_at(t, 0) == complex(shunt.G, shunt.B)
    assert abs(derived.imag - Q_TOTAL_MVAR / 3.0) < 1.0e-9


def test_kw_shunt_reports_layout_in_kw() -> None:
    """Express the derived admittance in the declared unit, so the PF scaling stays correct.

    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.C, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    mw: np.ndarray = derived_values(shunt)
    shunt.use_kw = True
    np.testing.assert_allclose(derived_values(shunt), 1000.0 * mw, rtol=1.0e-12, atol=0.0)
    results: object
    results, _ = solve_power_flow(grid, False)
    shunt.use_kw = False
    reference: object
    reference, _ = solve_power_flow(grid, False)
    np.testing.assert_allclose(results.Sbus, reference.Sbus, rtol=1.0e-10, atol=1.0e-12)


def test_filter_persists_through_save_and_reopen(tmp_path: Path) -> None:
    """Persist the layout data and reopen the same derived admittance, and the default.

    :param tmp_path: Native archive directory.
    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.RLCRp, ShuntConnectionType.Delta,
                                               EmtImpedanceEquivalent.ConstantZSeries, False)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.filter_R = 1.5
    shunt.filter_X = 20.0
    shunt.filter_B = 300.0
    plain: gce.Shunt = grid.add_shunt(grid.buses[0], gce.Shunt(name="Plain", G=1.0, B=4.0))
    path: Path = tmp_path / "shunt-filter.veragrid"
    assert not FileSave(circuit=grid, file_name=str(path)).save().has_errors()
    archive: zipfile.ZipFile
    stored: bytes = b""
    with zipfile.ZipFile(path) as archive:
        member: str
        for member in archive.namelist():
            stored += archive.read(member)
    assert b"R-L-C-Rp" in stored
    loaded: gce.MultiCircuit | None = FileOpen(str(path)).open()
    assert loaded is not None
    reopened: gce.Shunt = loaded.shunts[0]
    assert reopened.filter_layout == ShuntFilterLayout.RLCRp
    assert reopened.filter_input == ShuntFilterInput.Design
    assert reopened.conn == ShuntConnectionType.Delta
    np.testing.assert_allclose(
        (reopened.filter_Q, reopened.filter_nres, reopened.filter_quality, reopened.filter_Rp,
         reopened.filter_R, reopened.filter_X, reopened.filter_B),
        (Q_TOTAL_MVAR, TUNING_ORDER, QUALITY, PARALLEL_R_OHM, 1.5, 20.0, 300.0), rtol=0.0, atol=0.0)
    derived: np.ndarray = derived_values(shunt)
    np.testing.assert_allclose(derived_values(reopened), derived, rtol=0.0, atol=0.0)
    # The reopened layout gives the same power-flow admittance at the bus.
    original_results: object
    reopened_results: object
    original_results, _ = solve_power_flow(grid, False)
    reopened_results, _ = solve_power_flow(loaded, False)
    np.testing.assert_allclose(reopened_results.Sbus, original_results.Sbus, rtol=1.0e-12, atol=1.0e-14)
    # The file and a copy keep the stored G/B; the layout fields carry the filter.
    stored_gb: tuple[float, ...] = (1.0, -2.0, 0.3, 0.0, 0.0, -0.7, 0.0, 0.0)
    copied: gce.Shunt = reopened.copy()
    np.testing.assert_allclose(derived_values(copied), derived, rtol=0.0, atol=0.0)
    copied.filter_layout = ShuntFilterLayout.NoLayout
    np.testing.assert_allclose(derived_values(copied), stored_gb, rtol=0.0, atol=0.0)
    original_copy: gce.Shunt = shunt.copy()
    original_copy.filter_layout = ShuntFilterLayout.NoLayout
    np.testing.assert_allclose(derived_values(original_copy), stored_gb, rtol=0.0, atol=0.0)
    reopened.filter_layout = ShuntFilterLayout.NoLayout
    np.testing.assert_allclose(derived_values(reopened), stored_gb, rtol=0.0, atol=0.0)
    assert loaded.shunts[1].filter_layout == ShuntFilterLayout.NoLayout
    np.testing.assert_allclose(derived_values(loaded.shunts[1]), derived_values(plain), rtol=0.0, atol=0.0)


@pytest.mark.parametrize("three_phase,connection", (
        (True, ShuntConnectionType.GroundedStar),
        (True, ShuntConnectionType.FloatingStar),
        (True, ShuntConnectionType.Delta),
))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_emt_builds_exact_layout_network(layout: ShuntFilterLayout, three_phase: bool,
                                         connection: ShuntConnectionType) -> None:
    """Build the layout network in EMT, start periodically and match two frequencies.

    The runtime R, L, C and Rp reproduce the layout admittance at 60 Hz and at
    the 5th harmonic, and the simulated ABC currents follow the 60 Hz analytic
    phasors from t=0.

    :param layout: Filter layout.
    :param three_phase: Use the three-phase PF seed.
    :param connection: Shunt connection.
    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(layout, connection, EmtImpedanceEquivalent.ConstantZSeries,
                                               three_phase)
    shunt: gce.Shunt = grid.shunts[0]
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=three_phase)
    assert sum(1 for entry in run.problem.logger.entries
               if entry.msg == FIXED_MESSAGE and entry.device == shunt.name) == 1
    entry: LogEntry
    index: int
    for index in range(3):
        assert any(entry.msg == PHASE_MESSAGE and entry.device == shunt.name
                   and entry.device_property == f"phase {PHASES[index]}" and entry.value == layout.value
                   for entry in run.problem.logger.entries)

    impedance_base: float = UNOM_KV ** 2 / SYSTEM_BASE_MVA
    elements: tuple[float, float, float, float] = elmshnt_elements(layout, connection, QUALITY, PARALLEL_R_OHM)
    expected_keys: set[str] = {ShuntFilterLayout.RL: {"R", "L"}, ShuntFilterLayout.C: {"C"},
                               ShuntFilterLayout.RLC: {"R", "L", "C"},
                               ShuntFilterLayout.RLCRp: {"R", "L", "C", "Rp"}}[layout]
    label: str
    for label in (("AB", "BC", "CA") if connection == ShuntConnectionType.Delta else PHASES):
        values: dict[str, float] = model_values(run.problem, run.problem.get_device_emt_model(shunt), label)
        assert set(values.keys()) == expected_keys
        harmonic: float
        for harmonic in (1.0, 5.0):
            modeled: complex = layout_admittance(
                layout, values.get("R", 0.0), OMEGA * values.get("L", 0.0), OMEGA * values.get("C", 0.0),
                values.get("Rp", 0.0), harmonic)
            expected: complex = impedance_base * layout_admittance(
                layout, elements[0], elements[1], elements[2], elements[3], harmonic)
            assert abs(modeled - expected) <= 1.0e-9 * abs(expected)

    phase_admittances: np.ndarray = np.full(3, expected_phase_power(layout, connection) / SYSTEM_BASE_MVA)
    consumption: np.ndarray = expected_consumption(run.phase_voltages, phase_admittances, connection)
    expected_currents: np.ndarray = np.sqrt(2.0) * np.imag(
        -consumption[None, :] * np.exp(1j * OMEGA * run.times[:, None]))
    peak: float = float(np.max(np.abs(expected_currents)))
    np.testing.assert_allclose(run.currents[0], expected_currents[0], rtol=0.0, atol=1.0e-6 * peak)
    assert float(np.max(np.abs(run.currents - expected_currents))) < 2.0e-3 * peak


@pytest.mark.parametrize("tuning_order", (1.0, 0.0))
def test_open_filter_keeps_template_path(tuning_order: float) -> None:
    """Keep the template model with a warning when the design gives no finite admittance.

    A tuning order at or below 1 (the default 0 included) has no capacitive
    tuned filter, so the layout is open.

    :param tuning_order: Tuning order of the R-L-C design.
    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.RLC, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.ConstantZSeries, False)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.filter_nres = tuning_order
    np.testing.assert_allclose(derived_values(shunt), np.zeros(8), rtol=0.0, atol=0.0)
    model: Block = shunt.emt_model
    problem: EmtProblemDae
    problem, _, _, _ = build_problem(grid, three_phase=False)
    assert shunt.emt_model is model and model.empty()
    assert any(entry.msg == OPEN_MESSAGE and entry.device == shunt.name for entry in problem.logger.entries)
    assert not any(entry.msg in (FIXED_MESSAGE, PHASE_MESSAGE) for entry in problem.logger.entries)


def test_template_with_layout_keeps_template_model() -> None:
    """Leave the EMT template untouched when the shunt keeps the Template selection.

    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.RLC, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    shunt: gce.Shunt = grid.shunts[0]
    model: Block = shunt.emt_model
    problem: EmtProblemDae
    problem, _, _, _ = build_problem(grid, three_phase=False)
    assert shunt.emt_model is model and model.empty()
    assert not any(entry.msg in (FIXED_MESSAGE, PHASE_MESSAGE, OPEN_MESSAGE) for entry in problem.logger.entries)


@pytest.mark.parametrize("layout,expected_keys", (
        (ShuntFilterLayout.RL, {"R"}),
        (ShuntFilterLayout.RLC, {"R", "C"}),
        (ShuntFilterLayout.RLCRp, {"R", "C"}),
))
def test_layout_without_reactance_builds_only_existing_elements(layout: ShuntFilterLayout,
                                                                 expected_keys: set[str]) -> None:
    """Build no inductor for X = 0: R-L is a pure R, R-L-C a series R-C, and Rp folds into R.

    A zero inductance in an inductive branch would make the EMT equations
    singular; with X = 0 the arm is resistive, so ``R || Rp`` is exact.

    :param layout: Layout entered with X = 0.
    :param expected_keys: Runtime elements expected in every branch.
    :return: None.
    """
    resistance_ohm: float = 50.0
    susceptance_us: float = 300.0
    grid: gce.MultiCircuit = build_filter_case(layout, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.ConstantZSeries, True)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.filter_input = ShuntFilterInput.Layout
    shunt.filter_R = resistance_ohm
    shunt.filter_X = 0.0
    shunt.filter_B = susceptance_us
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=True)

    if layout == ShuntFilterLayout.RLCRp:
        arm_ohm: float = resistance_ohm * PARALLEL_R_OHM / (resistance_ohm + PARALLEL_R_OHM)
    else:
        arm_ohm = resistance_ohm
    if layout == ShuntFilterLayout.RL:
        branch: complex = 1.0 / arm_ohm
    else:
        branch = 1.0 / (arm_ohm - 1j / (susceptance_us * 1.0e-6))
    impedance_base: float = UNOM_KV ** 2 / SYSTEM_BASE_MVA
    label: str
    for label in PHASES:
        values: dict[str, float] = model_values(run.problem, run.problem.get_device_emt_model(shunt), label)
        assert set(values.keys()) == expected_keys
        assert abs(values["R"] - arm_ohm / impedance_base) <= 1.0e-12 * arm_ohm / impedance_base
    phase_power: complex = branch * branch_voltage_squared(ShuntConnectionType.GroundedStar)
    assert abs(shunt.get_Ya_at(None, 0) - phase_power) <= 1.0e-12 * abs(phase_power)
    consumption: np.ndarray = expected_consumption(
        run.phase_voltages, np.full(3, phase_power / SYSTEM_BASE_MVA), ShuntConnectionType.GroundedStar)
    expected_currents: np.ndarray = np.sqrt(2.0) * np.imag(
        -consumption[None, :] * np.exp(1j * OMEGA * run.times[:, None]))
    peak: float = float(np.max(np.abs(expected_currents)))
    np.testing.assert_allclose(run.currents[0], expected_currents[0], rtol=0.0, atol=1.0e-6 * peak)
    assert float(np.max(np.abs(run.currents - expected_currents))) < 2.0e-3 * peak


def test_capacitor_without_positive_susceptance_is_open() -> None:
    """Treat a C layout with B < 0 as no capacitor: zero G/B and the template path with a warning.

    :return: None.
    """
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.C, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.ConstantZSeries, False)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.filter_input = ShuntFilterInput.Layout
    shunt.filter_B = -300.0
    np.testing.assert_allclose(derived_values(shunt), np.zeros(8), rtol=0.0, atol=0.0)
    model: Block = shunt.emt_model
    problem: EmtProblemDae
    problem, _, _, _ = build_problem(grid, three_phase=False)
    assert shunt.emt_model is model and model.empty()
    assert any(entry.msg == OPEN_MESSAGE and entry.device == shunt.name for entry in problem.logger.entries)
    assert not any(entry.msg in (FIXED_MESSAGE, PHASE_MESSAGE) for entry in problem.logger.entries)
    # Likewise a negative X is no inductor: the R-L layout is then a pure R.
    shunt.filter_layout = ShuntFilterLayout.RL
    shunt.filter_R = 50.0
    shunt.filter_X = -10.0
    assert shunt.get_filter_elements() == (50.0, 0.0, 0.0, 0.0)
    assert abs(shunt.get_filter_admittance(5.0) - 1.0 / 50.0) < 1.0e-15


def test_gslv_time_series_exports_layout_admittance() -> None:
    """Export the derived G/B at every time step to GSLV instead of the stored profiles.

    :return: None.
    """
    if not GSLV_AVAILABLE:
        pytest.skip("GSLV is not available")
    else:
        pass
    grid: gce.MultiCircuit = build_filter_case(ShuntFilterLayout.RLC, ShuntConnectionType.GroundedStar,
                                               EmtImpedanceEquivalent.Template, False)
    grid.create_profiles(steps=3, step_length=1, step_unit='h')
    shunt: gce.Shunt = grid.shunts[0]
    shunt.G_prof = np.array((5.0, 6.0, 7.0))
    shunt.B_prof = np.array((1.0, 2.0, 3.0))
    exported: list[tuple[list[float], list[float]]] = list()
    layout: ShuntFilterLayout
    for layout in (ShuntFilterLayout.RLC, ShuntFilterLayout.NoLayout):
        shunt.filter_layout = layout
        gslv_grid: object
        gslv_grid, _ = to_gslv(circuit=grid, use_time_series=True, scn_idx=0, time_indices=None,
                               override_branch_controls=False, opf_results=None)
        exported.append((list(gslv_grid.shunts[0].G.to_list()), list(gslv_grid.shunts[0].B.to_list())))
    shunt.filter_layout = ShuntFilterLayout.RLC
    np.testing.assert_allclose(exported[0][0], np.full(3, shunt.G), rtol=1.0e-12, atol=0.0)
    np.testing.assert_allclose(exported[0][1], np.full(3, shunt.B), rtol=1.0e-12, atol=0.0)
    np.testing.assert_allclose(exported[1][0], (5.0, 6.0, 7.0), rtol=0.0, atol=0.0)
    np.testing.assert_allclose(exported[1][1], (1.0, 2.0, 3.0), rtol=0.0, atol=0.0)
