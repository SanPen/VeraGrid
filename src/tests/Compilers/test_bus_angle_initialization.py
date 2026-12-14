# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Compiler voltage guesses preserve branch shifts and explicit angle references."""
import numpy as np
import pytest
import VeraGridEngine.api as vge
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.enumerations import ConverterControlType


def two_winding_grid(clock: int, reverse: bool = False, loaded: bool = True):
    """Build a compiler-only case with independent clock and mechanical phase."""
    grid = vge.MultiCircuit()
    hv = grid.add_bus(vge.Bus(name='HV', Vnom=132, is_slack=True))
    lv = grid.add_bus(vge.Bus(name='LV', Vnom=33))
    transformer = vge.Transformer2W(
        bus_from=lv if reverse else hv, bus_to=hv if reverse else lv,
        HV=132, LV=33, r=.01, x=.1, tap_module=1.07, tap_phase=.08)
    transformer.vector_group_number = clock
    grid.add_transformer2w(transformer)
    if loaded:
        grid.add_generator(hv, vge.Generator())
        grid.add_load(lv, vge.Load(P=12, Q=3))
    return grid, transformer


@pytest.mark.parametrize('reverse', (False, True))
def test_clock_initial_guess_preserves_slack_and_separate_tap_phase(reverse):
    """A clock-aware guess respects the slack and counts mechanical phase once."""
    grid, transformer = two_winding_grid(5, reverse)
    baseline, _ = two_winding_grid(0, reverse)
    reference_angle = np.angle(compile_numerical_circuit_at(baseline).bus_data.Vbus[0])
    nc = compile_numerical_circuit_at(grid)
    source, target = nc.passive_branch_data.F[0], nc.passive_branch_data.T[0]
    expected_shift = transformer.tap_phase + transformer.get_clock_phase()
    np.testing.assert_allclose(nc.bus_data.Vbus[0] / abs(nc.bus_data.Vbus[0]),
                               np.exp(1j * reference_angle), atol=1e-12)
    np.testing.assert_allclose(np.exp(1j * np.angle(nc.bus_data.Vbus[source] / nc.bus_data.Vbus[target])),
                               np.exp(1j * expected_shift), atol=1e-12)
    assert nc.active_branch_data.tap_angle[0] == transformer.tap_phase


def test_clock_initial_guess_preserves_explicit_stored_voltages():
    """Requesting stored guesses keeps both the saved magnitudes and angles."""
    grid, _ = two_winding_grid(5, loaded=False)
    grid.buses[0].Vm0, grid.buses[0].Va0 = 1.03, 0.11
    grid.buses[1].Vm0, grid.buses[1].Va0 = 0.97, 0.7
    nc = compile_numerical_circuit_at(grid, use_stored_guess=True)
    np.testing.assert_allclose(nc.bus_data.Vbus,
                               [1.03 * np.exp(0.11j), 0.97 * np.exp(0.7j)], atol=1e-12)


@pytest.mark.parametrize('active', (False, True))
def test_clock_initial_guess_uses_only_active_converter_angle_references(active):
    """A converter anchors its AC tree even when the first bus is a different bus."""
    grid = vge.MultiCircuit()
    lv = grid.add_bus(vge.Bus(name='LV first', Vnom=20))
    hv = grid.add_bus(vge.Bus(name='Converter AC', Vnom=100))
    dc = grid.add_bus(vge.Bus(name='DC', Vnom=150, is_dc=True))
    transformer = vge.Transformer2W(bus_from=hv, bus_to=lv, HV=100, LV=20, r=.01, x=.1)
    transformer.vector_group_number = 5
    grid.add_transformer2w(transformer)
    grid.add_vsc(vge.VSC(bus_from=dc, bus_to=hv, active=active,
                         control1=ConverterControlType.Vm_ac, control1_val=1.02,
                         control2=ConverterControlType.Va_ac, control2_val=.23))
    nc = compile_numerical_circuit_at(grid)
    if active:
        np.testing.assert_allclose(np.exp(1j * np.angle(nc.bus_data.Vbus[1])), np.exp(.23j), atol=1e-12)
        np.testing.assert_allclose(np.exp(1j * np.angle(nc.bus_data.Vbus[0])),
                                   np.exp(1j * (.23 - transformer.get_clock_phase())), atol=1e-12)
    else:
        assert np.angle(nc.bus_data.Vbus[0]) == pytest.approx(0.)


def test_open_transformer_does_not_propagate_its_clock_into_bus_guesses():
    """An open transformer does not establish an angle relation between islands."""
    grid, transformer = two_winding_grid(5)
    transformer.active = False
    nc = compile_numerical_circuit_at(grid)
    baseline, baseline_transformer = two_winding_grid(0)
    baseline_transformer.active = False
    expected = compile_numerical_circuit_at(baseline).bus_data.Vbus
    np.testing.assert_allclose(nc.bus_data.Vbus, expected, atol=1e-12)
