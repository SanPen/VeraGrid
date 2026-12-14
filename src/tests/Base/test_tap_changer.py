# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import numpy as np
import pandas as pd
import pytest
from VeraGridEngine.Devices.Branches.tap_changer import TapChanger, TapChangerTypes
import VeraGridEngine.Devices as dev
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at


def test_tap_changer1():
    """
    Test the TapChanger 1
    :return:
    """
    tc = TapChanger(total_positions=13,
                    neutral_position=6,
                    dV=0.01,  # p.u.
                    asymmetry_angle=90,  # deg
                    tc_type=TapChangerTypes.VoltageRegulation)

    print(tc.to_df())

    tc.tap_position = 0
    a = tc.get_tap_phase()
    r = tc.get_tap_module()

    tc.tap_position = 3
    a = tc.get_tap_phase()
    r = tc.get_tap_module()

    tc.tap_position = -3
    a = tc.get_tap_phase()
    r = tc.get_tap_module()

    print()


def _build_inverted_tap_changer() -> tuple[TapChanger, np.ndarray]:
    """Build a changer whose exact table falls as the position rises.

    :return: Tap changer and its table.
    """
    table: np.ndarray = 1.0 - 0.01 * (np.arange(11) - 5)
    changer: TapChanger = TapChanger(total_positions=11, neutral_position=5, dV=0.01,
                                     tc_type=TapChangerTypes.VoltageRegulation)
    assert changer.set_tap_module_phase_values(tap_modules=table, tap_phases=np.zeros(11))
    return changer, table


def test_moving_the_tap_keeps_an_exact_table() -> None:
    """Stay on the installed table through every way of moving the tap.

    :return: None.
    """
    changer, table = _build_inverted_tap_changer()
    changer.tap_position = 7
    assert changer.get_tap_module() == table[7]
    changer.tap_up()
    assert changer.get_tap_module() == table[8]
    changer.tap_down()
    assert changer.get_tap_module() == table[7]
    assert changer.set_tap_module(tap_module=0.96) == pytest.approx(0.96)
    assert changer.tap_position == 9
    assert changer.uses_explicit_table
    assert np.array_equal(changer.tap_modules_array, table)


def test_changing_the_configuration_returns_to_the_generic_law() -> None:
    """Keep the documented contract: a configuration setter discards the exact table.

    :return: None.
    """
    changer, table = _build_inverted_tap_changer()
    changer.dV = 0.02
    assert not changer.uses_explicit_table
    assert not np.array_equal(changer.tap_modules_array, table)


def test_exact_table_survives_save_and_reload() -> None:
    """Reload the table and keep moving along it.

    :return: None.
    """
    changer, table = _build_inverted_tap_changer()
    changer.tap_position = 7
    loaded: TapChanger = TapChanger()
    loaded.parse(changer.to_dict())
    assert loaded.uses_explicit_table
    assert loaded.tap_position == 7
    loaded.tap_up()
    assert loaded.get_tap_module() == table[8]


@pytest.mark.parametrize("tc_type", [TapChangerTypes.VoltageRegulation, TapChangerTypes.Asymmetrical,
                                     TapChangerTypes.Symmetrical, TapChangerTypes.NoRegulation])
def test_moving_the_tap_leaves_a_generic_table_as_it_is(tc_type: TapChangerTypes) -> None:
    """Keep every generic law independent of the current position.

    :param tc_type: Tap changer type.
    :return: None.
    """
    changer: TapChanger = TapChanger(total_positions=9, neutral_position=4, dV=0.0125, asymmetry_angle=60.0, tc_type=tc_type)
    modules: np.ndarray = changer.tap_modules_array.copy()
    angles: np.ndarray = changer.tap_angles_array.copy()
    for position in range(9):
        changer.tap_position = position
        assert np.array_equal(changer.tap_modules_array, modules)
        assert np.array_equal(changer.tap_angles_array, angles)
        assert changer.get_tap_module() == modules[position]


def test_compiled_impedance_follows_the_correction_of_the_tap_position() -> None:
    """Moving the tap scales the compiled series R and X by that position's correction factors.

    :return: None.
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    hv: dev.Bus = grid.add_bus(dev.Bus(name="HV", Vnom=400.0, is_slack=True))
    lv: dev.Bus = grid.add_bus(dev.Bus(name="LV", Vnom=33.0))
    transformer: dev.Transformer2W = grid.add_transformer2w(dev.Transformer2W(bus_from=hv, bus_to=lv, r=0.001, x=0.1))
    transformer.tap_changer = TapChanger(total_positions=5, neutral_position=2, dV=0.01,
                                         tc_type=TapChangerTypes.VoltageRegulation)
    real: np.ndarray = np.array([1.2, 1.1, 1.0, 1.05, 1.3])
    imag: np.ndarray = np.array([1.17, 1.08, 1.0, 1.04, 1.25])
    assert transformer.tap_changer.set_impedance_correction_values(correction_real=real, correction_imag=imag)
    position: int
    for position in range(5):
        transformer.tap_changer.tap_position = position
        nc = compile_numerical_circuit_at(grid)
        assert nc.passive_branch_data.R[0] == pytest.approx(0.001 * real[position])
        assert nc.passive_branch_data.X[0] == pytest.approx(0.1 * imag[position])


@pytest.mark.parametrize(
    "legacy_real,legacy_imag,warned",
    (([1.0, 1.0, 0.0, 1.0, 1.0], [1.0, 1.0, 18.56, 1.0, 1.0], True),  # CGMES percent deviations r=0, x=18.56
     ([1.0] * 5, [1.0] * 5, False),  # neutral in both readings
     ([1.0, None, 1.0, 1.0, 1.0], [1.0] * 5, True)),  # a null entry is not readable, it must not break the load
)
def test_legacy_impedance_correction_is_ignored(legacy_real: list, legacy_imag: list, warned: bool) -> None:
    """Files from before the factors were applied keep the neutral impedance; only a non-neutral one warns.

    :param legacy_real: Stored legacy real array.
    :param legacy_imag: Stored legacy imaginary array.
    :param warned: Whether a reimport warning is expected.
    :return: None.
    """
    source: TapChanger = TapChanger(total_positions=5, neutral_position=2, dV=0.01)
    data: dict = source.to_dict()
    del data["impedance_factor_real"], data["impedance_factor_imag"]
    data["impedance_correction_real"] = legacy_real
    data["impedance_correction_imag"] = legacy_imag
    data["tap_position"] = 2
    loaded: TapChanger = TapChanger()
    logger: Logger = Logger()
    loaded.parse(data, logger=logger)
    assert np.all(loaded.impedance_correction_real_array == 1.0)
    assert np.all(loaded.impedance_correction_imag_array == 1.0)
    assert (logger.size() > 0) == warned


def test_impedance_factors_survive_save_and_reload() -> None:
    """A saved tap changer reloads its per-position multipliers unchanged and without warnings.

    :return: None.
    """
    source: TapChanger = TapChanger(total_positions=5, neutral_position=2, dV=0.01)
    real: np.ndarray = np.array([1.2, 1.1, 1.0, 1.05, 1.3])
    imag: np.ndarray = np.array([1.17, 1.08, 1.0, 1.04, 1.25])
    assert source.set_impedance_correction_values(correction_real=real, correction_imag=imag)
    loaded: TapChanger = TapChanger()
    logger: Logger = Logger()
    loaded.parse(source.to_dict(), logger=logger)
    np.testing.assert_array_equal(loaded.impedance_correction_real_array, real)
    np.testing.assert_array_equal(loaded.impedance_correction_imag_array, imag)
    assert logger.size() == 0


def test_impedance_factors_survive_a_veragrid_file(tmp_path) -> None:
    """A grid saved to a .veragrid file and reopened keeps the per-position multipliers and the compiled X.

    :param tmp_path: Temporary folder.
    :return: None.
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    hv: dev.Bus = grid.add_bus(dev.Bus(name="HV", Vnom=400.0, is_slack=True))
    lv: dev.Bus = grid.add_bus(dev.Bus(name="LV", Vnom=33.0))
    transformer: dev.Transformer2W = grid.add_transformer2w(dev.Transformer2W(bus_from=hv, bus_to=lv, r=0.001, x=0.1))
    transformer.tap_changer = TapChanger(total_positions=5, neutral_position=2, dV=0.01,
                                         tc_type=TapChangerTypes.VoltageRegulation)
    imag: np.ndarray = np.array([1.17, 1.08, 1.0, 1.04, 1.25])
    assert transformer.tap_changer.set_impedance_correction_values(correction_real=np.ones(5), correction_imag=imag)
    transformer.tap_changer.tap_position = 4
    file_name: str = str(tmp_path / "tap_factors.veragrid")
    gce.FileSave(circuit=grid, file_name=file_name).save()
    loaded: dev.MultiCircuit = gce.FileOpen(file_name).open()
    np.testing.assert_array_equal(loaded.transformers2w[0].tap_changer.impedance_correction_imag_array, imag)
    assert compile_numerical_circuit_at(loaded).passive_branch_data.X[0] == pytest.approx(0.1 * 1.25)
