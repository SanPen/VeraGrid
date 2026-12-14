# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Numerical contracts of native equipment blocks before parser integration."""

from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import DgsElmSymMachineParameters, build_dgs_elmgenstat_block, build_dgs_elmgenstat_voltage_block, build_dgs_elmsvs_block, build_dgs_elmsym_block, build_dgs_elmvsc_block, build_dgs_elmvscmono_block, build_dgs_regc_current_pll_block, build_dgs_regc_voltage_source_block



import math

import numpy as np
import pytest


from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.explicit_initialization_symbolic import build_explicit_init_graph
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.symbolic_io import BlockParser, BlockSaver
from VeraGridEngine.enumerations import SynchronousMachineSpeedVariationMode


def _initial_bindings(block: Block, supplied: dict[str, float]) -> dict[int, float]:
    """Evaluate native startup assignments with supplied terminal operating data.

    :param block: Equipment-only block with no imported controller children.
    :param supplied: Test operating point keyed by the documented port names.
    :return: Numeric UID bindings after explicit initialization.
    """
    bindings: dict[int, float] = dict()
    collection: list[Var]
    variable: Var
    for collection in (block.in_vars, block.out_vars, block.state_vars, block.algebraic_vars, block.diff_vars):
        for variable in collection:
            bindings[variable.uid] = supplied.get(variable.name, 0.0)
    expression: Expr
    for variable, expression in block.parameters.items():
        assert isinstance(expression, Const)
        bindings[variable.uid] = float(expression.value)
    equations, dependencies, ordered, events = build_explicit_init_graph(block)
    for variable in ordered:
        assert variable not in dependencies[variable], "Native startup must not depend on a scalar root guess"
        bindings[variable.uid] = float(equations[variable].eval_uid(bindings))
    return bindings


def _assert_equilibrium(block: Block, bindings: dict[int, float], tolerance: float = 1e-8) -> None:
    """Check complete native DAE balance rather than just its port counts.

    :param block: Physical equipment under test.
    :param bindings: Initialized numeric operating point.
    :param tolerance: Absolute residual tolerance.
    :return: None.
    """
    assert len(block.state_vars) == len(block.state_eqs)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    expression: Expr
    for expression in block.state_eqs:
        assert expression.eval_uid(bindings) == pytest.approx(0.0, abs=tolerance)
    for expression in block.algebraic_eqs:
        assert expression.eval_uid(bindings) == pytest.approx(0.0, abs=tolerance)
    assert len(block.children) == 0


@pytest.mark.parametrize("delay", (0.0, 0.1))
def test_regc_voltage_source_equilibrium_and_blocking(delay: float) -> None:
    """Keep the complex impedance drop and bypass it when the bridge blocks.

    :param delay: Te selects algebraic or first-order voltage realization.
    :return: None.
    """
    block: Block = build_dgs_regc_voltage_source_block(delay, 0.1, 0.2)
    bindings: dict[int, float] = _initial_bindings(
        block, dict(ur=1.0, ui=0.0, id_ref=0.2, iq_ref=-0.1, is_blocked=0.0))
    _assert_equilibrium(block, bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(1.04)
    assert bindings[block.out_vars[1].uid] == pytest.approx(0.03)
    assert len(block.state_vars) == (2 if delay > 0.0 else 0)
    blocked: dict[int, float] = _initial_bindings(
        block, dict(ur=1.0, ui=0.0, id_ref=0.2, iq_ref=-0.1, is_blocked=1.0))
    _assert_equilibrium(block, blocked)
    assert blocked[block.out_vars[0].uid] == pytest.approx(1.0)
    assert blocked[block.out_vars[1].uid] == pytest.approx(0.0)


def test_regc_voltage_lag_follows_voltage_step() -> None:
    """A dynamic Te retains memory and responds with its expected derivative.

    :return: None.
    """
    block: Block = build_dgs_regc_voltage_source_block(0.1, 0.0, 0.0)
    bindings: dict[int, float] = _initial_bindings(
        block, dict(ur=1.0, ui=0.0, id_ref=0.0, iq_ref=0.0, is_blocked=0.0))
    bindings[block.in_vars[0].uid] = 1.2
    assert block.state_eqs[0].eval_uid(bindings) == pytest.approx(2.0)


@pytest.mark.parametrize("angle", (0.0, math.pi / 2.0, -math.pi / 2.0, 2.7))
def test_regc_pll_locks_in_every_quadrant(angle: float) -> None:
    """Lock to the voltage angle and rotate stationary current consistently.

    :param angle: Terminal phasor angle in radians.
    :return: None.
    """
    block: Block = build_dgs_regc_current_pll_block(2.0, 3.0, 0.2, -0.5, 0.5)
    bindings: dict[int, float] = _initial_bindings(block, dict(
        ur=math.cos(angle), ui=math.sin(angle), u=1.0,
        ir=0.4 * math.cos(angle), ii=0.4 * math.sin(angle)))
    _assert_equilibrium(block, bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(0.4)
    assert bindings[block.out_vars[1].uid] == pytest.approx(0.0, abs=1e-12)
    assert bindings[block.state_vars[1].uid] == pytest.approx(angle)


def test_regc_pll_limits_speed_and_freezes_both_memories() -> None:
    """Limit the angle rate above threshold and freeze it during voltage dips.

    :return: None.
    """
    block: Block = build_dgs_regc_current_pll_block(2.0, 3.0, 0.2, -0.5, 0.5)
    bindings: dict[int, float] = _initial_bindings(block, dict(ur=1.0, ui=0.0, u=1.0))
    bindings[block.in_vars[3].uid] = 1.0
    assert block.state_eqs[0].eval_uid(bindings) == pytest.approx(3.0)
    assert block.state_eqs[1].eval_uid(bindings) == pytest.approx(0.5)
    bindings[block.in_vars[4].uid] = 0.1
    assert block.state_eqs[0].eval_uid(bindings) == pytest.approx(0.0)
    assert block.state_eqs[1].eval_uid(bindings) == pytest.approx(0.0)


@pytest.mark.parametrize("delay", (0.0, 0.05))
def test_elmgenstat_converts_equipment_currents_to_system_power(delay: float) -> None:
    """Preserve injected P/Q across distinct power bases and frame rotation.

    :param delay: Optional lag on the dq reference frame.
    :return: None.
    """
    block: Block = build_dgs_elmgenstat_block(100.0, 50.0, delay)
    bindings: dict[int, float] = _initial_bindings(block, dict(Vm=1.0, Va=0.6, Pg=0.2, Qg=0.1))
    _assert_equilibrium(block, bindings)
    assert bindings[block.in_vars[2].uid] == pytest.approx(0.4)
    assert bindings[block.in_vars[3].uid] == pytest.approx(-0.2)
    assert bindings[block.out_vars[2].uid] == pytest.approx(0.4)
    assert bindings[block.out_vars[3].uid] == pytest.approx(0.2)
    assert len(block.state_vars) == (2 if delay > 0.0 else 0)


def _series_reactor_currents(block: Block, terminal: complex, internal: complex) -> complex:
    """Solve the two series-reactor rows of a voltage block for its current.

    The rows are linear in It_r and It_i, so three evaluations give the exact
    2x2 system without reading the builder's coefficients. Polar and
    rectangular terminal coordinates are bound consistently.

    :param block: ElmGenstat voltage-source block.
    :param terminal: Terminal phasor Vt on the equipment base.
    :param internal: Commanded internal phasor u1_in.
    :return: Equipment-base terminal current It_r + j It_i.
    """
    bindings: dict[int, float] = dict((variable.uid, 0.0) for variable in (*block.in_vars, *block.algebraic_vars))
    names: dict[str, Var] = dict((variable.name, variable) for variable in (*block.in_vars, *block.algebraic_vars))
    bindings[names["Vm"].uid] = abs(terminal)
    bindings[names["Va"].uid] = math.atan2(terminal.imag, terminal.real)
    bindings[names["Vt_r"].uid] = terminal.real
    bindings[names["Vt_i"].uid] = terminal.imag
    bindings[names["u1r_in"].uid] = internal.real
    bindings[names["u1i_in"].uid] = internal.imag
    rows: tuple[Expr, Expr] = (block.algebraic_eqs[6], block.algebraic_eqs[7])
    offset: np.ndarray = np.array(list(row.eval_uid(bindings) for row in rows))
    matrix: np.ndarray = np.zeros((2, 2))
    column: int
    current: Var
    for column, current in enumerate((names["It_r"], names["It_i"])):
        bindings[current.uid] = 1.0
        matrix[:, column] = np.array(list(row.eval_uid(bindings) for row in rows)) - offset
        bindings[current.uid] = 0.0
    solution: np.ndarray = np.linalg.solve(matrix, -offset)
    return complex(solution[0], solution[1])


def test_elmgenstat_voltage_source_without_series_reactor_is_ideal() -> None:
    """uk = 0 and Pcu = 0 hold the terminal at the commanded phasor for any current.

    :return: None.
    """
    block: Block = build_dgs_elmgenstat_voltage_block(100.0, 167.0, 0.0, 0.0)
    bindings: dict[int, float] = _initial_bindings(block, dict(Vm=1.02, Va=0.3, Pg=0.4, Qg=-0.1))
    _assert_equilibrium(block, bindings, tolerance=1e-12)
    assert bindings[block.in_vars[2].uid] == pytest.approx(1.02 * math.cos(0.3), abs=1e-15)
    assert bindings[block.in_vars[3].uid] == pytest.approx(1.02 * math.sin(0.3), abs=1e-15)
    # The network, not the source, fixes the current of an ideal source.
    bindings[block.out_vars[6].uid] += 0.5
    bindings[block.out_vars[7].uid] -= 0.3
    assert block.algebraic_eqs[6].eval_uid(bindings) == pytest.approx(0.0, abs=1e-15)
    assert block.algebraic_eqs[7].eval_uid(bindings) == pytest.approx(0.0, abs=1e-15)
    bindings[block.in_vars[2].uid] += 0.01
    assert block.algebraic_eqs[6].eval_uid(bindings) == pytest.approx(-0.01)


@pytest.mark.parametrize("system_base, equipment_base", ((100.0, 25.0), (50.0, 200.0)))
@pytest.mark.parametrize("impedance_percent", (0.5, 10.0, 15.0, 100.0))
@pytest.mark.parametrize("resistance_fraction", (0.0, 0.5, 1.0))
@pytest.mark.parametrize("angle", (0.0, 0.7, -1.2))
def test_elmgenstat_voltage_source_currents_equal_series_admittance_law(
        system_base: float, equipment_base: float, impedance_percent: float,
        resistance_fraction: float, angle: float) -> None:
    """Solving the impedance rows reproduces I = (u1_in - u1) / z1 and its start.

    :param system_base: Network apparent-power base.
    :param equipment_base: Single-unit sgn base.
    :param impedance_percent: Series reactor uk.
    :param resistance_fraction: r1 / z1, so Pcu = fraction * 10 * uk * sgn kW.
    :param angle: Terminal phasor angle in radians.
    :return: None.
    """
    losses: float = resistance_fraction * 10.0 * impedance_percent * equipment_base
    block: Block = build_dgs_elmgenstat_voltage_block(system_base, equipment_base, impedance_percent, losses)
    resistance: float = losses / (1000.0 * equipment_base)
    impedance: complex = complex(resistance, math.sqrt((impedance_percent / 100.0) ** 2 - resistance ** 2))
    terminal: complex = 0.97 * complex(math.cos(angle), math.sin(angle))
    internal: complex = terminal + complex(0.02, -0.05)
    expected: complex = (internal - terminal) / impedance
    current: complex = _series_reactor_currents(block, terminal, internal)
    assert current.real == pytest.approx(expected.real, rel=1e-12, abs=1e-12)
    assert current.imag == pytest.approx(expected.imag, rel=1e-12, abs=1e-12)
    # Explicit initialization recovers u1_in from the corresponding load flow.
    power: complex = terminal * expected.conjugate() * equipment_base / system_base
    bindings: dict[int, float] = _initial_bindings(block, dict(
        Vm=abs(terminal), Va=angle, Pg=power.real, Qg=power.imag))
    _assert_equilibrium(block, bindings, tolerance=1e-12)
    assert bindings[block.in_vars[2].uid] == pytest.approx(internal.real, rel=1e-12, abs=1e-12)
    assert bindings[block.in_vars[3].uid] == pytest.approx(internal.imag, rel=1e-12, abs=1e-12)


@pytest.mark.parametrize("losses, resistance, reactance", (
        (50.0, 0.002, math.sqrt(0.01 - 4e-6)), (2500.0, 0.1, 0.0), (0.0, 0.0, 0.1)))
def test_elmgenstat_series_reactor_follows_uk_and_copper_losses(
        losses: float, resistance: float, reactance: float) -> None:
    """z1 = uk/100, r1 = Pcu/(1000 sgn), x1 = sqrt(z1^2 - r1^2) on sgn.

    :param losses: Pcu in kW for uk = 10 % and sgn = 25 MVA (2500 kW is r1 = z1).
    :param resistance: Expected r1 in p.u.
    :param reactance: Expected x1 in p.u.
    :return: None.
    """
    block: Block = build_dgs_elmgenstat_voltage_block(100.0, 25.0, 10.0, losses)
    current: complex = _series_reactor_currents(block, complex(0.0, 0.0), complex(1.0, 0.0))
    assert 1.0 / current == pytest.approx(complex(resistance, reactance), rel=1e-12, abs=1e-15)


def test_svc_uses_voltage_squared_and_preserves_native_metadata() -> None:
    """A 25 MVAr susceptance delivers 20.25 MVAr at 0.9 p.u. voltage.

    :return: None.
    """
    block: Block = build_dgs_elmsvs_block(100.0, 40.0, -20.0, 5.0, 2.0, 1.0)
    bindings: dict[int, float] = _initial_bindings(block, dict(Vm=0.9, Va=0.0, Qsvs=0.2025))
    _assert_equilibrium(block, bindings)
    assert bindings[block.in_vars[2].uid] == pytest.approx(25.0, abs=1e-9)
    assert bindings[block.out_vars[0].uid] == pytest.approx(0.0)
    assert bindings[block.out_vars[4].uid] == pytest.approx(-20.0)


@pytest.mark.parametrize("capacitance", (0.0, 500.0))
def test_monopolar_vsc_closes_power_balance_with_copper_losses(capacitance: float) -> None:
    """Start from terminal P/Q and derive modulation and converter losses.

    :param capacitance: Optional DC terminal capacitor in microfarads.
    :return: None.
    """
    block: Block = build_dgs_elmvscmono_block(100.0, 90.0, 230.0, 400.0, 400.0, 0.01, 0.1, capacitance)
    bindings: dict[int, float] = _initial_bindings(block, dict(
        Vdc=1.0, Vm=1.0, Va=0.0, cosref=1.0, sinref=0.0, Pac=-0.18, Qac=-0.09))
    variable: Var
    for variable in block.diff_vars:
        bindings[variable.uid] = 0.0
    _assert_equilibrium(block, bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(0.2, abs=1e-10)
    assert bindings[block.out_vars[1].uid] == pytest.approx(-0.1, abs=1e-10)
    assert bindings[block.out_vars[3].uid] == pytest.approx(0.18045)
    assert len(block.diff_vars) == (1 if capacitance > 0.0 else 0)


def test_bipolar_mmc_stores_power_imbalance_in_its_capacitor() -> None:
    """Seed a balanced MMC, then charge its capacitance with a power surplus.

    :return: None.
    """
    block: Block = build_dgs_elmvsc_block(
        100.0, 200.0, 230.0, 320.0, 320.0, 640.0, 1000.0, 0.01, 0.1)
    bindings: dict[int, float] = _initial_bindings(block, dict(
        Vdc_positive=1.0, Vdc_negative=-1.0, Vm=1.0, Va=0.0, Pac=0.2, Qac=0.1))
    _assert_equilibrium(block, bindings)
    assert bindings[block.out_vars[1].uid] == pytest.approx(640.0)
    assert bindings[block.in_vars[6].uid] == pytest.approx(1.0)
    # 1 MW of surplus = 0.01 p.u.; Ceq=0.006 F and U=640 kV.
    bindings[block.out_vars[2].uid] += 0.01
    assert block.state_eqs[0].eval_uid(bindings) == pytest.approx(1e6 / (6000.0 * 640.0))


def _machine_parameters(round_rotor: bool, motor: bool) -> DgsElmSymMachineParameters:
    """Build a finite physical machine without any DGS circuit dependency.

    :param round_rotor: Enable the q-axis transient rotor winding.
    :param motor: Build a PowerFactory motor (ElmSym.i_mot = 1) driven by a load torque.
    :return: Complete physical machine parameter object.
    """
    return DgsElmSymMachineParameters(
        Snom=100.0, rated_power_factor=0.9, Rs=0.002,
        Xd=1.8, Xq=1.7, Xd_prime=0.3, Xq_prime=0.55,
        Xd_2prime=0.2, Xq_2prime=0.2, Xl=0.1,
        Td0_prime=8.0, Tq0_prime=0.4 if round_rotor else 0.0,
        Td0_2prime=0.03, Tq0_2prime=0.05,
        rms_acceleration_time_constant=7.0, rms_dpu=0.0, rms_dkd=0.0, rms_dpe=0.0,
        rms_rotor_coupling_reactance_d=0.0, rms_rotor_coupling_reactance_q=0.0,
        rms_td_prime_short_circuit=0.0, rms_tq_prime_short_circuit=0.0,
        rms_td_2prime_short_circuit=0.0, rms_tq_2prime_short_circuit=0.0,
        rms_excitation_current_base=1.0, rms_excitation_voltage_base_ratio=1.0,
        rms_excitation_gain=1.0, rms_rated_field_voltage=1.0,
        rms_saturation_curve_type=-1, rms_saturation_axis_mode=0,
        rms_saturation_smoothing_factor=0.0,
        rms_speed_variation_mode=SynchronousMachineSpeedVariationMode.Considered,
        rms_saturation_sg10=0.0, rms_saturation_sg12=0.0,
        rms_saturation_sg10q=0.0, rms_saturation_sg12q=0.0,
        rms_saturation_voltage_points=tuple(), rms_saturation_excitation_points=tuple(),
        rms_saturation_q_voltage_points=tuple(), rms_saturation_q_excitation_points=tuple(),
        rms_motor=motor,
    )


@pytest.mark.parametrize("round_rotor", (False, True))
@pytest.mark.parametrize("active_power", (0.0, 0.3))
def test_synchronous_machine_flux_equilibrium(round_rotor: bool, active_power: float) -> None:
    """Reconstruct distinct rotor circuits and initialize their flux equilibrium.

    :param round_rotor: Cylindrical or salient rotor topology.
    :param active_power: Solved system-base active injection.
    :return: None.
    """
    block: Block = build_dgs_elmsym_block(_machine_parameters(round_rotor, False), 200.0, 60.0)
    bindings: dict[int, float] = _initial_bindings(block, dict(Vm=1.0, Va=0.2, Pg=active_power, Qg=0.05))
    _assert_equilibrium(block, bindings, tolerance=1e-6)
    assert len(block.state_vars) == (6 if round_rotor else 5)
    assert bindings[block.out_vars[2].uid] == pytest.approx(1.0)
    assert bindings[block.out_vars[4].uid] == pytest.approx(active_power * 2.0 / 0.9)


@pytest.mark.parametrize("round_rotor", (False, True))
@pytest.mark.parametrize("active_power", (0.0, -0.3))
def test_synchronous_motor_load_torque_equilibrium(round_rotor: bool, active_power: float) -> None:
    """A motor (ElmSym.i_mot = 1) starts in equilibrium with its load torque xmdm and pt held at zero.

    PowerFactory's ElmSym reference (eq. 102 and 110) drives a motor shaft with the load torque xmdm
    instead of a turbine power pt, and initializes xmdm from the electrical torque. The block must
    expose the xmdm port, hold the unused pt at zero, and balance the rotor at the solved operating point.

    :param round_rotor: Cylindrical or salient rotor topology.
    :param active_power: Solved system-base active injection (negative: the motor consumes).
    :return: None.
    """
    block: Block = build_dgs_elmsym_block(_machine_parameters(round_rotor, True), 200.0, 60.0)
    input_names: list[str] = list(variable.name for variable in block.in_vars)
    assert "xmdm" in input_names
    assert "pt" in input_names

    # The motor mechanics do not use pt: it is held at zero instead of being initialized.
    pt: Var = block.in_vars[input_names.index("pt")]
    xmdm: Var = block.in_vars[input_names.index("xmdm")]
    assert pt not in block.init_eqs
    held_pt: Expr = block.event_dict[pt]
    assert isinstance(held_pt, Const)
    assert float(held_pt.value) == pytest.approx(0.0)
    assert xmdm in block.init_eqs

    bindings: dict[int, float] = _initial_bindings(block, dict(Vm=1.0, Va=0.2, Pg=active_power, Qg=0.05))
    _assert_equilibrium(block, bindings, tolerance=1e-6)
    assert bindings[block.out_vars[2].uid] == pytest.approx(1.0)
    assert bindings[block.out_vars[4].uid] == pytest.approx(active_power * 2.0 / 0.9)

    # Without friction or damping the load torque balances the consumed electrical torque,
    # so a consuming motor carries a positive load torque (Rs losses only add a small margin).
    assert bindings[xmdm.uid] == pytest.approx(-bindings[block.out_vars[4].uid], abs=1e-2)
    if active_power < 0.0:
        assert bindings[xmdm.uid] > 0.0
    else:
        pass


def test_synchronous_motor_mirrors_generator_mechanics() -> None:
    """The motor load torque equals the turbine power of the same machine generating the opposite power.

    At rated speed a generator's turbine torque is pt and a motor's braking torque is xmdm, so for
    mirrored operating points both must carry the same mechanical torque magnitude apart from the
    stator copper losses, which act against the shaft in both orientations.

    :return: None.
    """
    generator: Block = build_dgs_elmsym_block(_machine_parameters(True, False), 200.0, 60.0)
    motor: Block = build_dgs_elmsym_block(_machine_parameters(True, True), 200.0, 60.0)
    generator_bindings: dict[int, float] = _initial_bindings(generator, dict(Vm=1.0, Va=0.2, Pg=0.3, Qg=0.0))
    motor_bindings: dict[int, float] = _initial_bindings(motor, dict(Vm=1.0, Va=0.2, Pg=-0.3, Qg=0.0))
    generator_names: list[str] = list(variable.name for variable in generator.in_vars)
    motor_names: list[str] = list(variable.name for variable in motor.in_vars)
    assert "xmdm" not in generator_names
    turbine_power: float = generator_bindings[generator.in_vars[generator_names.index("pt")].uid]
    load_torque: float = motor_bindings[motor.in_vars[motor_names.index("xmdm")].uid]
    # The generator needs Pe plus losses from its turbine; the motor delivers Pe minus losses to its load.
    assert turbine_power > load_torque > 0.0
    assert turbine_power == pytest.approx(load_torque, rel=2e-2)


def test_native_blocks_reject_undefined_physical_parameters() -> None:
    """Refuse invalid bases, delays, limits and required capacitor storage.

    :return: None.
    """
    with pytest.raises(ValueError):
        build_dgs_elmgenstat_block(0.0, 100.0)
    with pytest.raises(ValueError):
        build_dgs_regc_voltage_source_block(-0.1, 0.0, 0.1)
    with pytest.raises(ValueError):
        build_dgs_regc_current_pll_block(1.0, 1.0, 0.2, 2.0, 1.0)
    with pytest.raises(ValueError):
        build_dgs_elmvsc_block(100.0, 100.0, 230.0, 320.0, 320.0, 640.0, 0.0, 0.01, 0.1)


def test_native_equipment_instances_own_independent_symbolic_graphs() -> None:
    """Keep repeated instances independent and preserve the block through IO.

    :return: None.
    """
    first: Block = build_dgs_elmgenstat_block(100.0, 50.0)
    second: Block = build_dgs_elmgenstat_block(100.0, 50.0)
    assert first.in_vars[0].uid != second.in_vars[0].uid
    assert first.out_vars[0].uid != second.out_vars[0].uid
    saver: BlockSaver = BlockSaver(VarFactory())
    saver.save_block(first)
    parser: BlockParser = BlockParser(VarFactory())
    restored_roots: list[Block] = parser.parse(dict(
        consts=saver.get_const_to_save(), vars=saver.get_vars_to_save(),
        diff_vars=saver.get_diff_vars_to_save(), blocks=saver.get_blocks()))
    assert len(restored_roots) == 1
    restored: Block = restored_roots[0]
    bindings: dict[int, float] = _initial_bindings(restored, dict(Vm=1.0, Va=0.2, Pg=0.2, Qg=0.1))
    _assert_equilibrium(restored, bindings)


def test_all_native_blocks_roundtrip_preserves_physical_interfaces() -> None:
    """Persist every supported topology without losing states, ports or bases.

    :return: None.
    """
    blocks: tuple[Block, ...] = (
        build_dgs_regc_voltage_source_block(0.0, 0.01, 0.1),
        build_dgs_regc_voltage_source_block(0.1, 0.01, 0.1),
        build_dgs_regc_current_pll_block(2.0, 3.0, 0.2, -0.5, 0.5),
        build_dgs_elmgenstat_block(100.0, 50.0, 0.05),
        build_dgs_elmsvs_block(100.0, 40.0, -20.0, 5.0, 2.0, 1.0),
        build_dgs_elmvscmono_block(100.0, 90.0, 230.0, 400.0, 400.0, 0.01, 0.1, 500.0),
        build_dgs_elmvsc_block(100.0, 200.0, 230.0, 320.0, 320.0, 640.0, 1000.0, 0.01, 0.1),
        build_dgs_elmsym_block(_machine_parameters(False, False), 200.0, 60.0),
        build_dgs_elmsym_block(_machine_parameters(True, False), 200.0, 60.0),
        build_dgs_elmsym_block(_machine_parameters(False, True), 200.0, 60.0),
        build_dgs_elmsym_block(_machine_parameters(True, True), 200.0, 60.0),
    )
    block: Block
    for block in blocks:
        saver: BlockSaver = BlockSaver(VarFactory())
        saver.save_block(block)
        parser: BlockParser = BlockParser(VarFactory())
        restored_roots: list[Block] = parser.parse(dict(
            consts=saver.get_const_to_save(), vars=saver.get_vars_to_save(),
            diff_vars=saver.get_diff_vars_to_save(), blocks=saver.get_blocks()))
        assert len(restored_roots) == 1
        restored: Block = restored_roots[0]
        assert list(var.name for var in restored.in_vars) == list(var.name for var in block.in_vars)
        assert list(var.name for var in restored.out_vars) == list(var.name for var in block.out_vars)
        assert list(var.name for var in restored.state_vars) == list(var.name for var in block.state_vars)
        assert len(restored.diff_vars) == len(block.diff_vars)
        assert set(restored.external_mapping.keys()) == set(block.external_mapping.keys())
        assert len(restored.algebraic_eqs) == len(block.algebraic_eqs)
