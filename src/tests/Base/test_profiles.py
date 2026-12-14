# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import math
import os
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from VeraGridEngine.api import open_file, save_file
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Profiles import check_if_sparse
from VeraGridEngine.Devices.Profiles.scenario import StochasticScenario
from VeraGridEngine.Devices.Profiles.profile_bool import ProfileBool
from VeraGridEngine.Devices.Profiles.profile_device import ProfileDevice
from VeraGridEngine.Devices.Profiles.profile_enum import ProfileEnum
from VeraGridEngine.Devices.Profiles.profile_float import ProfileFloat
from VeraGridEngine.Devices.Profiles.profile_int import ProfileInt
from VeraGridEngine.Devices.Profiles.sparse_array_bool import SparseArrayBool
from VeraGridEngine.Devices.Profiles.sparse_array_device import SparseArrayDevice
from VeraGridEngine.Devices.Profiles.sparse_array_enum import SparseArrayEnum
from VeraGridEngine.Devices.Profiles.sparse_array_float import SparseArrayFloat
from VeraGridEngine.Devices.Profiles.sparse_array_int import SparseArrayInt
from VeraGridEngine.enumerations import ConverterControlType, DeviceType, TapPhaseControl, TimeFrame
from VeraGridEngine.IO.veragrid.pack_unpack import get_profile_from_dict, profile_todict
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Devices.Parents.editable_device import get_at


class DummyDevice:
    """
    Lightweight editable-device stand-in used by unit tests.
    """

    __slots__ = ("idtag", "name")

    def __init__(self, idtag: str, name: str) -> None:
        """
        Build a deterministic dummy device.

        :param idtag: Stable identifier.
        :param name: Human-readable device name.
        :return: ``None``.
        """
        self.idtag: str = idtag
        self.name: str = name


def test_get_at_preserves_snapshot_and_scenario_behavior() -> None:
    """The single-column profile fast path retains fallback and bounds behavior.

    :return: None.
    """
    profile: ProfileFloat = ProfileFloat(default_value=3.0)
    assert get_at(snapshot_val=7.0, profile=profile, t=0, scn_idx=0) == 7.0
    profile.create_sparse(size=3, default_value=3.0)
    profile.set_at(time_index=1, scn_idx=0, value=5.0)
    assert get_at(snapshot_val=7.0, profile=profile, t=None, scn_idx=0) == 7.0
    assert get_at(snapshot_val=7.0, profile=profile, t=0, scn_idx=0) == 3.0
    assert get_at(snapshot_val=7.0, profile=profile, t=1, scn_idx=0) == 5.0
    assert get_at(snapshot_val=7.0, profile=profile, t=3, scn_idx=0) == 7.0
    with pytest.raises(IndexError):
        get_at(snapshot_val=7.0, profile=profile, t=0, scn_idx=1)
    profile.set_n_cols(n_cols=2)
    profile.set_at(time_index=1, scn_idx=1, value=9.0)
    assert get_at(snapshot_val=7.0, profile=profile, t=1, scn_idx=0) == 5.0
    assert get_at(snapshot_val=7.0, profile=profile, t=1, scn_idx=1) == 9.0


def test_sparse_array_float_dense_roundtrip() -> None:
    """
    Test that float sparse arrays preserve dense input values.

    :return: ``None``.
    """
    n: int = 10
    x: np.ndarray = np.sin(np.arange(n) + 1.0)

    s: SparseArrayFloat = SparseArrayFloat(default_value=0.0)
    s.create_from_array(x, default_value=0.0)

    assert np.allclose(s.toarray(), x)
    assert len(s.get_map()) == n


def test_sparse_array_float_sparse_roundtrip() -> None:
    """
    Test that float sparse arrays keep sparse maps compact.

    :return: ``None``.
    """
    n: int = 100
    x: np.ndarray = np.zeros(n)
    for i in range(10, 30):
        x[i] = math.sin(i)

    s: SparseArrayFloat = SparseArrayFloat(default_value=0.0)
    s.create_from_array(x, default_value=0.0)

    assert np.allclose(s.toarray(), x)
    assert len(s.get_map()) == 20


def test_sparse_array_int_sparse_roundtrip() -> None:
    """
    Test that integer sparse arrays preserve sparse integer data.

    :return: ``None``.
    """
    n: int = 100
    x: np.ndarray = np.full(n, 15)
    x[20] = 30

    is_sparse: bool
    most_frequent: int
    is_sparse, most_frequent = check_if_sparse(arr=x)

    assert is_sparse

    s: SparseArrayInt = SparseArrayInt(default_value=0)
    s.create_from_array(x, default_value=most_frequent)

    assert np.array_equal(s.toarray(), x)
    assert len(s.get_map()) == 1


def test_sparse_array_float_resample() -> None:
    """
    Test that float sparse arrays resample without changing represented values.

    :return: ``None``.
    """
    n: int = 100
    x: np.ndarray = np.zeros(n)
    for i in range(10, 30):
        x[i] = math.sin(i)

    s: SparseArrayFloat = SparseArrayFloat(default_value=0.0)
    s.create_from_array(x, default_value=0)

    rng: np.random.Generator = np.random.default_rng(seed=1234)
    indices: np.ndarray = rng.integers(low=0, high=n, size=n)

    s.resample(indices=indices)
    x2: np.ndarray = x[indices]

    assert np.allclose(s.toarray(), x2)
    assert len(s.get_map()) == len(x2[x2 != 0.0])


def test_sparse_array_bool_roundtrip() -> None:
    """
    Test that boolean sparse arrays preserve their logical values.

    :return: ``None``.
    """
    x: np.ndarray = np.array([True, True, False, True, False, False], dtype=bool)
    s: SparseArrayBool = SparseArrayBool(default_value=False)
    s.create_from_array(x, default_value=False)

    assert np.array_equal(s.toarray(), x)
    assert s.dtype == bool
    assert len(s.get_map()) == 3


def test_sparse_array_enum_roundtrip() -> None:
    """
    Test that enum sparse arrays preserve enum values.

    :return: ``None``.
    """
    x: np.ndarray = np.array(
        [
            TapPhaseControl.fixed,
            TapPhaseControl.fixed,
            TapPhaseControl.Pf,
            TapPhaseControl.fixed,
        ],
        dtype=object,
    )
    s: SparseArrayEnum = SparseArrayEnum(default_value=TapPhaseControl.fixed, enum_type=TapPhaseControl)
    s.create_from_array(x, default_value=TapPhaseControl.fixed)

    assert s.dtype == TapPhaseControl
    assert s.toarray().tolist() == x.tolist()
    assert len(s.get_map()) == 1


def test_sparse_array_device_roundtrip() -> None:
    """
    Test that device sparse arrays preserve editable-device references.

    :return: ``None``.
    """
    device_a: DummyDevice = DummyDevice(idtag="bus_a", name="Bus A")
    device_b: DummyDevice = DummyDevice(idtag="bus_b", name="Bus B")
    x: np.ndarray = np.array([device_a, device_a, device_b, None], dtype=object)
    s: SparseArrayDevice = SparseArrayDevice(default_value=device_a, device_type=DeviceType.BusOrBranch)
    s.create_from_array(x, default_value=device_a)

    assert s.dtype == DeviceType.BusOrBranch
    assert s.toarray().tolist() == x.tolist()
    assert len(s.get_map()) == 2


def test_profile_float_dense_and_sparse_threshold() -> None:
    """
    Test that float profiles switch storage according to the sparsity threshold.

    :return: ``None``.
    """
    n: int = 100
    x: np.ndarray = np.zeros(n)
    for i in range(10, 30):
        x[i] = math.sin(i)

    dense_profile: ProfileFloat = ProfileFloat(default_value=0.0, arr=x, sparsity_threshold=0.9)
    sparse_profile: ProfileFloat = ProfileFloat(default_value=0.0, arr=x, sparsity_threshold=0.75)

    assert not dense_profile.is_sparse
    assert np.allclose(dense_profile.toarray(), x)

    assert sparse_profile.is_sparse
    assert np.allclose(sparse_profile.toarray(), x)
    assert len(sparse_profile.get_sparse_map()) == 20


def test_profile_int_sparse_roundtrip() -> None:
    """
    Test that integer profiles preserve sparse integer data.

    :return: ``None``.
    """
    n: int = 100
    x: np.ndarray = np.full(n, 15)
    x[20] = 30

    profile: ProfileInt = ProfileInt(default_value=15, arr=x)

    assert profile.is_sparse
    assert np.array_equal(profile.toarray(), x)
    assert len(profile.get_sparse_map()) == 1


def test_profile_bool_sparse_roundtrip() -> None:
    """
    Test that boolean profiles preserve logical values through sparse conversion.

    :return: ``None``.
    """
    x: np.ndarray = np.array([True, True, True, False], dtype=bool)
    profile: ProfileBool = ProfileBool(default_value=True, arr=x, sparsity_threshold=0.75)

    assert profile.is_sparse
    assert profile.dtype == bool
    assert np.array_equal(profile.toarray(), x)
    assert len(profile.get_sparse_map()) == 1


def test_profile_enum_sparse_roundtrip() -> None:
    """
    Test that enum profiles keep enum values through sparse conversion.

    :return: ``None``.
    """
    x: np.ndarray = np.array(
        [
            TapPhaseControl.fixed,
            TapPhaseControl.fixed,
            TapPhaseControl.fixed,
            TapPhaseControl.Pf,
        ],
        dtype=object,
    )

    profile: ProfileEnum = ProfileEnum(
        default_value=TapPhaseControl.fixed,
        enum_type=TapPhaseControl,
        arr=x,
        sparsity_threshold=0.75,
    )

    assert profile.is_sparse
    assert profile.default_value == TapPhaseControl.fixed
    assert profile[3] == TapPhaseControl.Pf
    assert profile.toarray().tolist() == x.tolist()
    assert len(profile.get_sparse_map()) == 1


def test_profile_device_sparse_roundtrip() -> None:
    """
    Test that device profiles keep editable-device references through sparse conversion.

    :return: ``None``.
    """
    device_a: DummyDevice = DummyDevice(idtag="bus_a", name="Bus A")
    device_b: DummyDevice = DummyDevice(idtag="bus_b", name="Bus B")
    x: np.ndarray = np.array([device_a, device_a, device_b, device_a], dtype=object)

    profile: ProfileDevice = ProfileDevice(
        default_value=device_a,
        device_type=DeviceType.BusOrBranch,
        arr=x,
        sparsity_threshold=0.75,
    )

    assert profile.is_sparse
    assert profile.default_value is device_a
    assert profile[2] is device_b
    assert profile.toarray().tolist() == x.tolist()
    assert len(profile.get_sparse_map()) == 1


def test_typed_profile_and_sparse_array_construction() -> None:
    """
    Test that every concrete profile and sparse-array class exposes the expected type.

    :return: ``None``.
    """
    profile_float: ProfileFloat = ProfileFloat(default_value=0.0)
    profile_int: ProfileInt = ProfileInt(default_value=1)
    profile_bool: ProfileBool = ProfileBool(default_value=True)
    profile_enum: ProfileEnum = ProfileEnum(default_value=TapPhaseControl.fixed, enum_type=TapPhaseControl)
    profile_device: ProfileDevice = ProfileDevice(default_value=None, device_type=DeviceType.BusOrBranch)

    sparse_float: SparseArrayFloat = SparseArrayFloat(default_value=0.0)
    sparse_int: SparseArrayInt = SparseArrayInt(default_value=0)
    sparse_bool: SparseArrayBool = SparseArrayBool(default_value=False)
    sparse_enum: SparseArrayEnum = SparseArrayEnum(default_value=TapPhaseControl.fixed, enum_type=TapPhaseControl)
    sparse_device: SparseArrayDevice = SparseArrayDevice(default_value=None, device_type=DeviceType.BusOrBranch)

    assert profile_float.dtype == float
    assert profile_int.dtype == int
    assert profile_bool.dtype == bool
    assert profile_enum.dtype == TapPhaseControl
    assert profile_device.dtype == DeviceType.BusOrBranch

    assert sparse_float.dtype == float
    assert sparse_int.dtype == int
    assert sparse_bool.dtype == bool
    assert sparse_enum.dtype == TapPhaseControl
    assert sparse_device.dtype == DeviceType.BusOrBranch


def test_numeric_profiles_support_explicit_scenario_access() -> None:
    """
    Test dense two-dimensional numeric profiles and scenario resizing.

    :return: ``None``.
    """
    float_values: np.ndarray = np.array([[1.0, 2.0], [3.0, 4.0]])
    int_values: np.ndarray = np.array([[1, 2], [3, 4]])
    float_profile: ProfileFloat = ProfileFloat(default_value=0.0, arr=float_values)
    int_profile: ProfileInt = ProfileInt(default_value=0, arr=int_values)

    assert float_profile.shape == (2, 2)
    assert int_profile.shape == (2, 2)
    assert float_profile.at(1, 0) == 3.0
    assert int_profile.at(0, 1) == 2

    float_profile.set_at(1, 1, 9.0)
    int_profile.set_at(1, 0, 8)

    assert float_profile.at(1, 1) == 9.0
    assert int_profile.at(1, 0) == 8

    float_profile.set_n_cols(3)
    assert float_profile.shape == (2, 3)
    assert np.allclose(float_profile.toarray()[:, :2], np.array([[1.0, 2.0], [3.0, 9.0]]))
    assert np.allclose(float_profile.toarray()[:, 2], np.array([1.0, 3.0]))

    copied_profile: ProfileFloat = float_profile.copy()
    copied_profile.set_at(0, 0, 7.0)
    assert copied_profile.shape == (2, 3)
    assert float_profile.at(0, 0) == 1.0

    float_profile.set_n_cols(1)
    assert float_profile.shape == (2, 1)
    assert np.allclose(float_profile.toarray(), np.array([1.0, 3.0]))
    assert float_profile.at(1, 0) == 3.0

    with pytest.raises(ValueError):
        float_profile.set_n_cols(0)

    float_profile.set_n_cols(2)
    with pytest.raises(ValueError):
        float_profile.create_sparse(size=2, default_value=0.0, map_data={0: 1.0})
    with pytest.raises(ValueError):
        float_profile.set(np.array([1.0, 2.0]))


def test_object_profiles_support_explicit_scenario_access() -> None:
    """
    Test bool, enum and device profiles preserve typed scenario values.

    :return: ``None``.
    """
    device_a: DummyDevice = DummyDevice(idtag="bus_a", name="Bus A")
    device_b: DummyDevice = DummyDevice(idtag="bus_b", name="Bus B")
    bool_profile: ProfileBool = ProfileBool(default_value=False, arr=np.array([[True, False]]))
    enum_profile: ProfileEnum = ProfileEnum(
        default_value=TapPhaseControl.fixed,
        enum_type=TapPhaseControl,
        arr=np.array([[TapPhaseControl.fixed, TapPhaseControl.Pf]], dtype=object),
    )
    device_profile: ProfileDevice = ProfileDevice(
        default_value=device_a,
        device_type=DeviceType.BusOrBranch,
        arr=np.array([[device_a, device_b]], dtype=object),
    )

    assert bool_profile.shape == (1, 2)
    assert bool_profile.at(0, 1) is False
    assert enum_profile.at(0, 1) == TapPhaseControl.Pf
    assert device_profile.at(0, 1) is device_b
    assert enum_profile[0, 1] == TapPhaseControl.Pf

    with pytest.raises(ValueError):
        _ = bool_profile[0]


def test_multi_scenario_object_profile_mutators_keep_their_shape() -> None:
    """
    Test creation, filling, resizing and resampling on object profile matrices.

    :return: ``None``.
    """
    profiles: list[ProfileBool | ProfileEnum] = list()
    profiles.append(ProfileBool(default_value=False))
    profiles.append(ProfileEnum(default_value=TapPhaseControl.fixed, enum_type=TapPhaseControl))

    for profile in profiles:
        profile.set_n_cols(2)
        profile.create_sparse(size=3, default_value=profile.default_value)
        assert profile.shape == (3, 2)
        profile.fill(profile.default_value)
        assert profile.shape == (3, 2)
        profile.resize(4)
        assert profile.shape == (4, 2)
        profile.resample(np.array([3, 1], dtype=int))
        assert profile.shape == (2, 2)


def test_device_multi_scenario_fill_and_rebinding() -> None:
    """
    Test device matrices preserve shape while filling and rebinding references.

    :return: ``None``.
    """
    device_a: DummyDevice = DummyDevice(idtag="bus_a", name="Bus A")
    device_b: DummyDevice = DummyDevice(idtag="bus_b", name="Bus B")
    profile: ProfileDevice = ProfileDevice(default_value=device_a, device_type=DeviceType.BusOrBranch)
    profile.set_n_cols(2)
    profile.create_sparse(size=2, default_value=device_a)
    profile.set_at(1, 1, device_b)
    profile.rebind_device_references(objects_by_idtag={"bus_a": device_b, "bus_b": device_a})

    assert profile.shape == (2, 2)
    assert profile.at(0, 0) is device_b
    assert profile.at(1, 1) is device_a


def test_all_profile_types_copy_sparse_scenario_columns() -> None:
    """
    Test sparse scenario columns are copied independently for every profile type.

    :return: ``None``.
    """
    device_a: DummyDevice = DummyDevice(idtag="device_a", name="Device A")
    device_b: DummyDevice = DummyDevice(idtag="device_b", name="Device B")
    float_profile: ProfileFloat = ProfileFloat(default_value=0.0)
    int_profile: ProfileInt = ProfileInt(default_value=0)
    bool_profile: ProfileBool = ProfileBool(default_value=False)
    enum_profile: ProfileEnum = ProfileEnum(default_value=TapPhaseControl.fixed, enum_type=TapPhaseControl)
    device_profile: ProfileDevice = ProfileDevice(default_value=device_a, device_type=DeviceType.BusOrBranch)

    float_profile.set_n_cols(2)
    int_profile.set_n_cols(2)
    bool_profile.set_n_cols(2)
    enum_profile.set_n_cols(2)
    device_profile.set_n_cols(2)
    float_profile.create_sparse(size=3, default_value=0.0)
    int_profile.create_sparse(size=3, default_value=0)
    bool_profile.create_sparse(size=3, default_value=False)
    enum_profile.create_sparse(size=3, default_value=TapPhaseControl.fixed)
    device_profile.create_sparse(size=3, default_value=device_a)
    float_profile.set_at(2, 1, 3.5)
    int_profile.set_at(2, 1, 7)
    bool_profile.set_at(2, 1, True)
    enum_profile.set_at(2, 1, TapPhaseControl.Pf)
    device_profile.set_at(2, 1, device_b)
    float_profile.set_at(2, 0, 1.5)
    int_profile.set_at(2, 0, 5)
    bool_profile.set_at(2, 0, True)
    enum_profile.set_at(2, 0, TapPhaseControl.Pf)
    device_profile.set_at(2, 0, device_b)

    float_profile.set_n_cols(3)
    int_profile.set_n_cols(3)
    bool_profile.set_n_cols(3)
    enum_profile.set_n_cols(3)
    device_profile.set_n_cols(3)

    assert float_profile.is_sparse
    assert int_profile.is_sparse
    assert bool_profile.is_sparse
    assert enum_profile.is_sparse
    assert device_profile.is_sparse
    assert float_profile.at(2, 1) == 3.5
    assert int_profile.at(2, 1) == 7
    assert bool_profile.at(2, 1) is True
    assert enum_profile.at(2, 1) == TapPhaseControl.Pf
    assert device_profile.at(2, 1) is device_b
    assert float_profile.at(2, 2) == float_profile.at(2, 0)
    assert int_profile.at(2, 2) == int_profile.at(2, 0)
    assert bool_profile.at(2, 2) is bool_profile.at(2, 0)
    assert enum_profile.at(2, 2) == enum_profile.at(2, 0)
    assert device_profile.at(2, 2) is device_profile.at(2, 0)

    copied_float: ProfileFloat = float_profile.copy()
    copied_int: ProfileInt = int_profile.copy()
    copied_bool: ProfileBool = bool_profile.copy()
    copied_enum: ProfileEnum = enum_profile.copy()
    copied_device: ProfileDevice = device_profile.copy()

    assert copied_float.at(2, 1) == 3.5
    assert copied_int.at(2, 1) == 7
    assert copied_bool.at(2, 1) is True
    assert copied_enum.at(2, 1) == TapPhaseControl.Pf
    assert copied_device.at(2, 1) is device_b
    copied_float.set_at(2, 1, 4.5)
    assert float_profile.at(2, 1) == 3.5


def test_sparse_boolean_profile_remains_sparse_when_scenarios_change() -> None:
    """
    Test scenario resizing preserves the per-scenario sparse representation.

    :return: ``None``.
    """
    profile: ProfileBool = ProfileBool(default_value=False)
    profile.create_sparse(size=3, default_value=False)
    profile.set_at(time_index=1, scn_idx=0, value=True)

    profile.set_n_cols(n_cols=3)

    assert profile.is_sparse
    assert profile.shape == (3, 3)
    assert profile.at(time_index=1, scn_idx=0) is True
    assert profile.at(time_index=1, scn_idx=1) is True
    assert profile.at(time_index=1, scn_idx=2) is True

    profile.remove_scenario(scn_idx=1)

    assert profile.is_sparse
    assert profile.shape == (3, 2)
    assert profile.at(time_index=1, scn_idx=0) is True
    assert profile.at(time_index=1, scn_idx=1) is True


def test_circuit_scenario_changes_reformat_all_device_profiles() -> None:
    """
    Test circuit scenario ownership synchronizes and removes profile columns.

    :return: ``None``.
    """
    grid: MultiCircuit = MultiCircuit(name="scenario test")
    bus: Bus = Bus(name="bus")
    grid.add_bus(bus)
    bus.active_prof.set(np.array([True, False], dtype=bool))
    first: StochasticScenario = StochasticScenario(name="first", probability=0.4, idtag="first")
    second: StochasticScenario = StochasticScenario(name="second", probability=0.6, idtag="second")

    grid.add_scenario(first)
    grid.add_scenario(second)
    bus.active_prof.set_at(0, 1, False)
    bus.active_prof.set_at(0, 2, True)

    grid.remove_scenario("first")

    assert grid.get_scenarios_number() == 2
    assert bus.active_prof.shape == (2, 2)
    assert bus.active_prof.at(0, 0) is True
    assert bus.active_prof.at(0, 1) is True

    grid.remove_scenario("second")
    assert grid.get_scenarios_number() == 1
    assert bus.active_prof.shape == (2, 1)

    with pytest.raises(ValueError):
        grid.remove_scenario(grid.scenarios[0].idtag)

    grid.add_scenario(first)
    copied_grid: MultiCircuit = grid.copy()
    assert [scenario.idtag for scenario in copied_grid.scenarios] == [scenario.idtag for scenario in grid.scenarios]
    assert copied_grid.buses[0].active_prof.shape == (2, 2)


def test_stochastic_scenarios_are_supported_by_assets_dispatch() -> None:
    """
    Test generic Assets dispatch uses the typed stochastic-scenario API.

    :return: ``None``.
    """
    grid: MultiCircuit = MultiCircuit(name="scenario dispatch")
    scenario: StochasticScenario = StochasticScenario(name="alternative", probability=0.2, idtag="alternative")

    grid.add_element(obj=scenario)

    template, dependencies = grid.get_dictionary_of_lists(elm_type=DeviceType.ScenarioDevice)
    scenarios = grid.get_elements_by_type(device_type=DeviceType.ScenarioDevice)

    assert isinstance(template, StochasticScenario)
    assert dependencies == dict()
    assert scenarios == grid.scenarios
    assert scenario in scenarios

    grid.delete_element(obj=scenario)

    assert grid.get_scenarios_number() == 1


def test_ieee39_stochastic_scenarios_preserve_profiles_through_public_api() -> None:
    """
    Test scenario and time operations on the IEEE39 multi-device circuit.

    :return: ``None``.
    """
    file_name: str = os.path.join("data", "grids", "IEEE39_1W.gridcal")
    grid: MultiCircuit = open_file(filename=file_name)
    grid.create_profiles(steps=4, step_length=1.0, step_unit="h")

    first: StochasticScenario = StochasticScenario(name="first", probability=0.3, idtag="first")
    second: StochasticScenario = StochasticScenario(name="second", probability=0.7, idtag="second")
    grid.add_scenario(scenario=first)
    grid.add_scenario(scenario=second)

    for device in grid.items():
        for magnitude in device.properties_with_profile:
            profile = device.get_profile(magnitude=magnitude)
            assert profile is not None
            assert profile.shape == (4, 3)

    bus: Bus = grid.buses[0]
    active_profile: ProfileBool = bus.active_prof
    active_profile.create_sparse(size=4, default_value=False)
    active_profile.set_at(time_index=1, scn_idx=0, value=True)
    active_profile.set_at(time_index=1, scn_idx=1, value=False)
    active_profile.set_at(time_index=1, scn_idx=2, value=True)

    assert active_profile.is_sparse
    assert active_profile.shape == (4, 3)
    assert active_profile.at(time_index=1, scn_idx=0) is True
    assert active_profile.at(time_index=1, scn_idx=1) is False
    assert active_profile.at(time_index=1, scn_idx=2) is True

    grid.create_profiles(steps=6, step_length=1.0, step_unit="h")

    assert active_profile.is_sparse
    assert active_profile.shape == (6, 3)
    assert active_profile.at(time_index=1, scn_idx=2) is True

    grid.remove_scenario(scenario_idtag=first.idtag)

    assert grid.get_scenarios_number() == 2
    assert active_profile.shape == (6, 2)
    assert active_profile.at(time_index=1, scn_idx=0) is True
    assert active_profile.at(time_index=1, scn_idx=1) is True

    grid.remove_scenario(scenario_idtag=second.idtag)

    assert grid.get_scenarios_number() == 1
    assert active_profile.shape == (6, 1)
    with pytest.raises(ValueError):
        grid.remove_scenario(scenario_idtag=grid.scenarios[0].idtag)
    with pytest.raises(ValueError):
        grid.set_scenarios(scenarios=list())

    exposed_scenarios: list[StochasticScenario] = grid.scenarios
    exposed_scenarios.clear()
    assert grid.get_scenarios_number() == 1

    grid.delete_profiles()

    assert grid.time_profile is None
    assert active_profile.size() == 0


def test_ieee39_adding_scenarios_copies_load_profile_data_exactly() -> None:
    """Test every added scenario starts as an exact copy of load P data.

    :return: ``None``.
    """
    file_name: str = os.path.join("data", "grids", "IEEE39_1W.gridcal")
    grid: MultiCircuit = open_file(filename=file_name)
    load_profile: ProfileFloat = grid.loads[0].P_prof
    original_values: np.ndarray = load_profile.toarray().copy()
    first: StochasticScenario = StochasticScenario(name="first", probability=0.5, idtag="first")
    second: StochasticScenario = StochasticScenario(name="second", probability=0.5, idtag="second")

    grid.add_scenario(scenario=first)
    assert np.array_equal(load_profile.toarray(), np.column_stack((original_values, original_values)))

    grid.add_scenario(scenario=second)
    assert np.array_equal(load_profile.toarray(), np.column_stack((original_values,
                                                                    original_values,
                                                                    original_values)))


def test_compiler_selects_the_explicit_stochastic_scenario() -> None:
    """Test compilation reads the profile column selected by the caller.

    :return: ``None``.
    """
    file_name: str = os.path.join("data", "grids", "IEEE39_1W.gridcal")
    grid: MultiCircuit = open_file(filename=file_name)
    grid.time_profile = pd.date_range("2026-01-01", periods=2, freq="h")
    grid.ensure_profiles_exist()
    grid.add_scenario(scenario=StochasticScenario(name="alternative", probability=0.5,
                                                   idtag="alternative"))

    load = grid.loads[0]
    load.P_prof.set_at(time_index=0, scn_idx=0, value=11.0)
    load.P_prof.set_at(time_index=0, scn_idx=1, value=37.0)

    numerical_base = compile_numerical_circuit_at(circuit=grid, scn_idx=0, t_idx=0)
    numerical_alternative = compile_numerical_circuit_at(circuit=grid, scn_idx=1, t_idx=0)

    assert numerical_base.load_data.S[0].real == 11.0
    assert numerical_alternative.load_data.S[0].real == 37.0


def test_branch_active_time_matrix_selects_the_explicit_stochastic_scenario() -> None:
    """Test branch activity aggregation preserves legacy and scenario profile shapes.

    :return: ``None``.
    """
    file_name: str = os.path.join("data", "grids", "IEEE39_1W.gridcal")
    grid: MultiCircuit = open_file(filename=file_name)
    grid.time_profile = pd.date_range("2026-01-01", periods=2, freq="h")
    grid.ensure_profiles_exist()

    line = grid.lines[0]
    line.active_prof.set_at(time_index=0, scn_idx=0, value=True)
    line.active_prof.set_at(time_index=1, scn_idx=0, value=False)
    legacy_active: np.ndarray = grid.get_branch_active_time_array(scn_idx=0)
    assert np.array_equal(legacy_active[:, 0], np.array((1, 0), dtype=int))

    grid.add_scenario(scenario=StochasticScenario(name="alternative", probability=0.5,
                                                   idtag="alternative"))
    line.active_prof.set_at(time_index=0, scn_idx=1, value=False)
    line.active_prof.set_at(time_index=1, scn_idx=1, value=True)

    base_active: np.ndarray = grid.get_branch_active_time_array(scn_idx=0)
    alternative_active: np.ndarray = grid.get_branch_active_time_array(scn_idx=1)
    assert np.array_equal(base_active[:, 0], np.array((1, 0), dtype=int))
    assert np.array_equal(alternative_active[:, 0], np.array((0, 1), dtype=int))


def test_profile_opening_keeps_legacy_sparse_and_new_scenario_data() -> None:
    """
    Test legacy sparse profile dictionaries and new scenario matrices load safely.

    :return: ``None``.
    """
    legacy_data: dict[str, object] = {
        "is_sparse": True,
        "size": 4,
        "default": 0.0,
        "sparse_data": {"map": {1: 2.5, 3: -1.0}},
    }
    legacy_profile: ProfileFloat = ProfileFloat(default_value=0.0)
    get_profile_from_dict(profile=legacy_profile, data=legacy_data)

    assert legacy_profile.is_sparse
    assert legacy_profile.n_cols == 1
    assert legacy_profile.toarray().dtype == float
    assert "cols" not in legacy_data
    assert np.allclose(legacy_profile.toarray(), np.array([0.0, 2.5, 0.0, -1.0]))

    scenario_profile: ProfileFloat = ProfileFloat(
        default_value=0.0,
        arr=np.array([[0.0, 1.0], [0.0, 0.0], [2.0, 0.0]]),
    )
    serialized_data: dict[str, object] = profile_todict(profile=scenario_profile)
    restored_profile: ProfileFloat = ProfileFloat(default_value=0.0)
    get_profile_from_dict(profile=restored_profile, data=serialized_data)

    assert serialized_data["is_sparse"] is False
    assert serialized_data["size"] == 3
    assert serialized_data["cols"] == 2
    assert restored_profile.shape == (3, 2)
    assert restored_profile.toarray().dtype == float
    assert np.allclose(restored_profile.toarray(), scenario_profile.toarray())


def test_ieee39_scenarios_survive_save_and_load(tmp_path: Path) -> None:
    """
    Test IEEE39 scenario metadata and profile matrices survive a file round trip.

    :param tmp_path: Pytest-managed temporary directory.
    :return: ``None``.
    """
    source_file: str = os.path.join("data", "grids", "IEEE39_1W.gridcal")
    saved_file: Path = tmp_path / "IEEE39_1W_stochastic.veragrid"
    original_grid: MultiCircuit = open_file(filename=source_file)
    original_grid.create_profiles(steps=3, step_length=1.0, step_unit="h")
    first: StochasticScenario = StochasticScenario(name="first", probability=0.2, idtag="scenario_first")
    second: StochasticScenario = StochasticScenario(name="second", probability=0.8, idtag="scenario_second")
    original_grid.add_scenario(scenario=first)
    original_grid.add_scenario(scenario=second)
    original_profile: ProfileBool = original_grid.buses[0].active_prof
    original_profile.create_sparse(size=3, default_value=False)
    original_profile.set_at(time_index=1, scn_idx=1, value=True)
    original_profile.set_at(time_index=2, scn_idx=2, value=True)

    save_file(grid=original_grid, filename=str(saved_file))
    loaded_grid: MultiCircuit = open_file(filename=str(saved_file))
    loaded_profile: ProfileBool = loaded_grid.buses[0].active_prof

    assert loaded_grid.get_scenarios_number() == 3
    assert [scenario.idtag for scenario in loaded_grid.scenarios] == [scenario.idtag for scenario in original_grid.scenarios]
    assert [scenario.probability for scenario in loaded_grid.scenarios] == [scenario.probability for scenario in original_grid.scenarios]
    assert loaded_profile.shape == (3, 3)
    assert loaded_profile.at(time_index=1, scn_idx=1) is True
    assert loaded_profile.at(time_index=2, scn_idx=2) is True


def test_multicircuit_bus_profile_aggregation_selects_the_requested_scenario() -> None:
    """
    Aggregate bus injections from exactly the requested scenario profile column.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name="bus", is_slack=True)
    load: Load = Load(name="load", P=1.0, Q=0.0)

    grid.add_bus(bus)
    grid.add_load(bus=bus, api_obj=load)
    grid.create_profiles(steps=2, step_length=1.0, step_unit="h")
    grid.add_scenario(StochasticScenario(name="alternative"))

    load.P_prof.set_at(time_index=0, scn_idx=0, value=10.0)
    load.P_prof.set_at(time_index=1, scn_idx=0, value=20.0)
    load.P_prof.set_at(time_index=0, scn_idx=1, value=100.0)
    load.P_prof.set_at(time_index=1, scn_idx=1, value=200.0)

    base_pbus: np.ndarray = grid.get_Pbus_prof(scn_idx=0)
    alternative_pbus: np.ndarray = grid.get_Pbus_prof(scn_idx=1)

    assert np.array_equal(base_pbus[:, 0], np.array([-10.0, -20.0]))
    assert np.array_equal(alternative_pbus[:, 0], np.array([-100.0, -200.0]))


def test_grid_profile_initialization() -> None:
    """
    This test checks that when creating a profile, the profile slices are identical to the snapshot

    :return: ``None``.
    """
    import VeraGridEngine.api as gce

    fname1: str = os.path.join('data', 'grids', 'Matpower', 'case14.matpower')
    fname2: str = os.path.join('data', 'grids', 'ACTIVSg2000.gridcal')

    for fname in [fname1, fname2]:
        grid = gce.open_file(fname)

        # the original grid has no profiles for sure, so we create them
        grid.delete_profiles()
        grid.create_profiles(steps=5, step_length=1.0, step_unit="h")

        nc_base = gce.compile_numerical_circuit_at(circuit=grid, scn_idx=0, t_idx=None)

        for t_idx in range(grid.get_time_number()):
            nc_t = gce.compile_numerical_circuit_at(circuit=grid, scn_idx=0, t_idx=t_idx)

            ok, logger = nc_base.compare(nc_t)

            if not ok:
                logger.print()

            assert ok


def test_empty_vsc_control_profile_follows_snapshot() -> None:
    """
    An empty VSC control profile must not leak the constructor default (Q_droop)
    into get_at, the objects inspector, or create_profiles.

    :return: None
    """
    vsc: VSC = VSC(name="vsc")

    # the constructor default is Q_droop; the user then sets the snapshot to P-mode 3
    assert vsc.control1 == ConverterControlType.Q_droop
    vsc.control1 = ConverterControlType.Pdc_angle_droop
    vsc.control1_val = 349.0
    vsc.control2 = ConverterControlType.Pac
    vsc.control2_val = 0.0

    # the profile is still the empty constructor leftover
    assert vsc.control1_prof.size() == 0
    assert vsc.control1_prof.default_value == ConverterControlType.Q_droop

    # compilation and the objects inspector must read the snapshot, not Q_droop
    assert vsc.get_control1_at(0, scn_idx=0) == ConverterControlType.Pdc_angle_droop
    assert vsc.get_control1_at(0, scn_idx=1) == ConverterControlType.Pdc_angle_droop
    assert vsc.get_control1_val_at(0, scn_idx=0) == 349.0
    assert vsc.get_control2_at(0, scn_idx=0) == ConverterControlType.Pac
    assert vsc.get_value(vsc.registered_properties["control1"], 0,
                         scn_idx=0) == ConverterControlType.Pdc_angle_droop
    assert vsc.get_property_value(vsc.registered_properties["control1"], 0,
                                  scn_idx=0) == ConverterControlType.Pdc_angle_droop

    # creating a real time series must copy the snapshot, not Q_droop
    index: pd.DatetimeIndex = pd.DatetimeIndex(
        ["2026-01-01", "2026-01-01 01:00:00", "2026-01-01 02:00:00"]
    )
    vsc.ensure_profiles_exist(index, set_profile_default_as_snapshot=True)

    assert vsc.control1_prof.size() == 3
    assert vsc.control1_prof[0] == ConverterControlType.Pdc_angle_droop
    assert vsc.control1_prof[1] == ConverterControlType.Pdc_angle_droop
    assert vsc.control1_prof[2] == ConverterControlType.Pdc_angle_droop
    assert vsc.control1_val_prof[0] == 349.0
    assert vsc.control2_prof[0] == ConverterControlType.Pac
    assert vsc.get_control1_at(0, scn_idx=0) == ConverterControlType.Pdc_angle_droop
    assert vsc.control1 != ConverterControlType.Q_droop


def test_loaded_vsc_profiles_match_snapshot_after_create_profiles() -> None:
    """
    Loading a P-mode 3 VSC grid and creating profiles must keep the snapshot
    control pair at every time step, including compilation at t = 0.

    :return: None
    """
    import VeraGridEngine.api as gce

    fname: str = os.path.join('data', 'grids', 'NTC_8_bus_2pmode3_dc_bottleneck.veragrid')
    grid = gce.open_file(fname)

    n_droop: int = 0
    for vsc in grid.vsc_devices:
        if vsc.control1 == ConverterControlType.Pdc_angle_droop:
            n_droop += 1
        else:
            pass
    assert n_droop >= 1

    grid.create_profiles(steps=3, step_length=1.0, step_unit="h")

    nc_base = gce.compile_numerical_circuit_at(circuit=grid, scn_idx=0, t_idx=None)
    nc_t0 = gce.compile_numerical_circuit_at(circuit=grid, scn_idx=0, t_idx=0)

    assert np.array_equal(nc_base.converter_data.control1_int, nc_t0.converter_data.control1_int)
    assert np.array_equal(nc_base.converter_data.control2_int, nc_t0.converter_data.control2_int)
    assert np.allclose(nc_base.converter_data.control1_val, nc_t0.converter_data.control1_val)
    assert np.allclose(nc_base.converter_data.control2_val, nc_t0.converter_data.control2_val)

    for vsc in grid.vsc_devices:
        assert vsc.control1_prof[0] == vsc.control1
        assert vsc.control2_prof[0] == vsc.control2
        assert vsc.control1_val_prof[0] == vsc.control1_val
        assert vsc.control1 != ConverterControlType.Q_droop


def test_snapshot_profile_getters_ignore_scn_idx() -> None:
    """
    Test that snapshot reads ignore the scenario selector without a time row.

    :return: ``None``.
    """
    load: Load = Load(P=17.5)
    p_property = load.registered_properties['P']

    assert load.get_P_at(t=None, scn_idx=0) == 17.5
    assert load.get_P_at(t=None, scn_idx=41) == 17.5
    assert load.get_property_value(prop=p_property, t_idx=None, scn_idx=41) == 17.5


def test_editable_device_resize_preserves_dense_scenario_columns() -> None:
    """
    Test that device-level resizing retains every dense scenario profile column.

    :return: ``None``.
    """
    load: Load = Load(P=17.5)
    values: np.ndarray = np.array([[1.0, 10.0], [2.0, 20.0]], dtype=float)
    new_index: pd.DatetimeIndex = pd.date_range('2026-01-01', periods=3, freq='h')
    load.P_prof.set(arr=values)

    load.resize_profiles(index=new_index, time_frame=TimeFrame.Continuous)

    expected: np.ndarray = np.array([[1.0, 10.0], [2.0, 20.0], [1.0, 1.0]], dtype=float)
    assert load.P_prof.n_rows == 3
    assert load.P_prof.n_cols == 2
    assert not load.P_prof.is_sparse
    assert np.array_equal(load.P_prof.toarray(), expected)


def test_editable_device_resize_preserves_sparse_scenario_columns() -> None:
    """
    Test that device-level resizing retains every sparse scenario profile column.

    :return: ``None``.
    """
    load: Load = Load(P=17.5)
    new_index: pd.DatetimeIndex = pd.date_range('2026-01-01', periods=3, freq='h')
    load.P_prof.set_n_cols(n_cols=2)
    load.P_prof.create_sparse(size=2, default_value=0.0)
    load.P_prof.set_at(time_index=0, scn_idx=0, value=1.0)
    load.P_prof.set_at(time_index=1, scn_idx=0, value=2.0)
    load.P_prof.set_at(time_index=0, scn_idx=1, value=10.0)
    load.P_prof.set_at(time_index=1, scn_idx=1, value=20.0)

    load.resize_profiles(index=new_index, time_frame=TimeFrame.Continuous)

    expected: np.ndarray = np.array([[1.0, 10.0], [2.0, 20.0], [0.0, 0.0]], dtype=float)
    assert load.P_prof.n_rows == 3
    assert load.P_prof.n_cols == 2
    assert load.P_prof.is_sparse
    assert np.array_equal(load.P_prof.toarray(), expected)
