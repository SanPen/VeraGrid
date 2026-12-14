# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING, Any

import numpy as np

from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.Devices.Profiles.sparse_array_device import SparseArrayDevice

if TYPE_CHECKING:
    from VeraGridEngine.Devices.Parents.editable_device import EditableDevice


class ProfileDevice:
    """
    Profile specialized for editable-device references.
    """

    __slots__ = (
        "_is_sparse",
        "_sparse_array",
        "_sparse_arrays",
        "_dense_array",
        "_sparsity_threshold",
        "_dtype",
        "_initialized",
        "_default_value",
        "_n_cols",
    )

    def __init__(
        self,
        default_value: "EditableDevice | str | None",
        device_type: DeviceType,
        arr: np.ndarray | None = None,
        sparsity_threshold: float = 0.8,
        is_sparse: bool = False,
    ) -> None:
        """
        Build a device profile.

        :param default_value: Declared default value.
        :param device_type: Allowed device selector.
        :param arr: Optional dense source array.
        :param sparsity_threshold: Sparse storage threshold.
        :param is_sparse: Requested initial sparse state.
        """
        self._is_sparse: bool = is_sparse
        self._sparse_array: SparseArrayDevice | None = None
        self._sparse_arrays: list[SparseArrayDevice] = list()
        self._dense_array: np.ndarray | None = None
        self._sparsity_threshold: float = sparsity_threshold
        self._dtype: DeviceType = device_type
        self._initialized: bool = False
        self._default_value: EditableDevice | str | None = self._coerce_value(default_value)
        self._n_cols: int = 1

        if arr is not None:
            self.set(arr=arr)
        else:
            self._initialized = False

    def _coerce_value(self, value: Any) -> "EditableDevice | str | None":
        """
        Coerce a raw device payload.

        :param value: Raw value.
        :return: Device reference, serialized idtag, or ``None``.
        """
        if value == "None":
            return None
        else:
            return value

    @property
    def n_cols(self) -> int:
        """Get the scenario column count.

        :return: Scenario count.
        """
        return self._n_cols

    @property
    def n_rows(self) -> int:
        """Get the number of time rows.

        :return: Time-row count.
        """
        return self.size()

    @property
    def shape(self) -> tuple[int, int]:
        """Get the ``(time, scenario)`` shape.

        :return: Profile shape.
        """
        return self.n_rows, self._n_cols

    def at(self, time_index: int, scn_idx: int) -> "EditableDevice | str | None":
        """Get a device payload by time and scenario.

        :param time_index: Time row.
        :param scn_idx: Scenario column.
        :return: Device payload.
        """
        if time_index < 0 or time_index >= self.size() or scn_idx < 0 or scn_idx >= self._n_cols:
            raise IndexError("Profile index out of bounds")
        elif self._n_cols == 1:
            return self[time_index]
        elif self._is_sparse and len(self._sparse_arrays) == self._n_cols:
            return self._sparse_arrays[scn_idx][time_index]
        elif self._dense_array is None:
            raise AssertionError("Multi-scenario profile not initialized")
        else:
            return self._coerce_value(self._dense_array[time_index, scn_idx])

    def set_at(self, time_index: int, scn_idx: int, value: "EditableDevice | str | None") -> None:
        """Set a device payload by time and scenario.

        :param time_index: Time row.
        :param scn_idx: Scenario column.
        :param value: Device payload.
        :return: ``None``.
        """
        if time_index < 0 or time_index >= self.size() or scn_idx < 0 or scn_idx >= self._n_cols:
            raise IndexError("Profile index out of bounds")
        elif self._n_cols == 1:
            self[time_index] = value
        elif self._is_sparse and len(self._sparse_arrays) == self._n_cols:
            self._sparse_arrays[scn_idx][time_index] = self._coerce_value(value)
        elif self._dense_array is None:
            raise AssertionError("Multi-scenario profile not initialized")
        else:
            self._dense_array[time_index, scn_idx] = self._coerce_value(value)

    def set_n_cols(self, n_cols: int) -> None:
        """Resize scenario columns while preserving device values.

        :param n_cols: Positive target count.
        :return: ``None``.
        """
        if n_cols < 1:
            raise ValueError("Scenario count must be positive")
        elif n_cols != self._n_cols:
            time_count: int = self.size()
            previous_count: int = self._n_cols
            was_sparse: bool = self._is_sparse
            source: np.ndarray = self.toarray()
            if was_sparse and time_count > 0:
                self._n_cols = n_cols
                self.create_sparse(size=time_count, default_value=self.default_value)
                if previous_count == 1:
                    for time_index in range(time_count):
                        if source[time_index] != self.default_value:
                            for scn_idx in range(n_cols):
                                self.set_at(time_index=time_index, scn_idx=scn_idx,
                                            value=source[time_index])
                else:
                    preserved_count: int = min(previous_count, n_cols)
                    for time_index in range(time_count):
                        for scn_idx in range(preserved_count):
                            if source[time_index, scn_idx] != self.default_value:
                                self.set_at(time_index=time_index, scn_idx=scn_idx,
                                            value=source[time_index, scn_idx])
                        for scn_idx in range(previous_count, n_cols):
                            if source[time_index, 0] != self.default_value:
                                self.set_at(time_index=time_index, scn_idx=scn_idx,
                                            value=source[time_index, 0])
                return
            else:
                self._n_cols = n_cols
            if time_count == 0:
                self._dense_array = None
                self._sparse_array = None
                self._is_sparse = False
            elif n_cols == 1:
                if previous_count == 1:
                    dense_array: np.ndarray = source.reshape(time_count).copy()
                else:
                    dense_array = source[:, 0].copy()
                self._dense_array = dense_array
                self._sparse_array = None
                self._is_sparse = False
                self._initialized = True
            else:
                matrix: np.ndarray = np.full((time_count, n_cols), self.default_value, dtype=object)
                if previous_count == 1:
                    matrix[:, :] = source.reshape(time_count, 1)
                else:
                    preserved_count: int = min(previous_count, n_cols)
                    matrix[:, :preserved_count] = source[:, :preserved_count]
                    if n_cols > previous_count:
                        matrix[:, previous_count:n_cols] = source[:, 0].reshape(time_count, 1)
                    else:
                        pass
                self._dense_array = matrix
                self._sparse_array = None
                self._is_sparse = False
                self._initialized = True
        else:
            pass

    def remove_scenario(self, scn_idx: int) -> None:
        """Remove one device scenario column.

        :param scn_idx: Scenario column.
        :return: ``None``.
        """
        if self._n_cols == 1:
            raise ValueError("A profile must retain one deterministic scenario")
        elif scn_idx < 0 or scn_idx >= self._n_cols:
            raise IndexError("Scenario index out of bounds")
        else:
            source: np.ndarray = self.toarray()
            time_count: int = self.size()
            remaining_count: int = self._n_cols - 1
            self._n_cols = remaining_count
            if time_count == 0:
                self._dense_array = None
                self._sparse_array = None
                self._is_sparse = False
            else:
                retained: np.ndarray = np.delete(source, scn_idx, axis=1)
                if remaining_count == 1:
                    dense_array: np.ndarray = retained[:, 0].copy()
                else:
                    dense_array = retained
                self._dense_array = dense_array
                self._sparse_array = None
                self._is_sparse = False
                self._initialized = True

    def _rebind_value(self,
                      value: "EditableDevice | str | None",
                      objects_by_idtag: dict[str, "EditableDevice"]) -> "EditableDevice | str | None":
        """
        Rebind one stored device payload by idtag.

        :param value: Stored device object, serialized idtag, or ``None``.
        :param objects_by_idtag: idtag -> target object lookup.
        :return: Rebound object when present, otherwise the original payload.
        """
        if value is None:
            return None
        elif hasattr(value, "idtag"):
            return objects_by_idtag.get(value.idtag, value)
        elif isinstance(value, str):
            return objects_by_idtag.get(value, value)
        else:
            return value

    def rebind_device_references(self, objects_by_idtag: dict[str, "EditableDevice"]) -> None:
        """
        Rebind stored device references to equivalent objects from a target lookup.

        :param objects_by_idtag: idtag -> target object lookup.
        """
        self._default_value = self._rebind_value(
            value=self._default_value,
            objects_by_idtag=objects_by_idtag,
        )

        for scenario_sparse_array in self._sparse_arrays:
            scenario_sparse_array.rebind_device_references(objects_by_idtag=objects_by_idtag)

        if self._dense_array is not None:
            if self._dense_array.ndim == 1:
                for idx, value in enumerate(self._dense_array):
                    self._dense_array[idx] = self._rebind_value(
                        value=value,
                        objects_by_idtag=objects_by_idtag,
                    )
            else:
                for time_index in range(self._dense_array.shape[0]):
                    for scn_idx in range(self._dense_array.shape[1]):
                        self._dense_array[time_index, scn_idx] = self._rebind_value(
                            value=self._dense_array[time_index, scn_idx],
                            objects_by_idtag=objects_by_idtag,
                        )

    def clear(self) -> None:
        """
        Clear the profile contents.

        :return: ``None``.
        """
        self._is_sparse = False
        self._sparse_array = None
        self._sparse_arrays = list()
        self._dense_array = None
        self._initialized = False

    def info(self) -> dict[str, Any]:
        """
        Get diagnostic information.

        :return: Information dictionary.
        """
        return {
            "me": hex(id(self)),
            "initialized": self._initialized,
            "size": self.size(),
            "is_sparse": self._is_sparse,
            "sparsity_threshold": self._sparsity_threshold,
            "default_value": self.default_value,
            "dense_array": {
                "me": hex(id(self._dense_array)),
                "size": len(self._dense_array),
            } if self._dense_array is not None else "None",
            "sparse_array": self._sparse_array.info() if self._sparse_array is not None else "None",
        }

    def get_sparse_map(self) -> dict[int, "EditableDevice | str | None"]:
        """
        Get the sparse map when the profile is sparse.

        :return: Sparse map or an empty dictionary.
        """
        if self._sparse_array is not None:
            return self._sparse_array.get_map()
        else:
            return dict()

    @property
    def dtype(self) -> DeviceType:
        """
        Get the declared selector type.

        :return: Device selector.
        """
        return self._dtype

    @property
    def default_value(self) -> "EditableDevice | str | None":
        """
        Get the profile default value.

        :return: Default value.
        """
        if self._sparse_array is not None:
            return self._sparse_array.default_value
        else:
            return self._default_value

    @default_value.setter
    def default_value(self, val: "EditableDevice | str | None") -> None:
        """
        Set the profile default value.

        :param val: New default value.
        :return: ``None``.
        """
        self._default_value = self._coerce_value(val)

        if self._sparse_array is not None:
            self._sparse_array.default_value = self._default_value
        else:
            self._sparse_array = self._sparse_array

    @property
    def is_sparse(self) -> bool:
        """
        Get whether the profile uses sparse storage.

        :return: Sparse state.
        """
        return self._is_sparse

    @property
    def is_initialized(self) -> bool:
        """
        Get whether the profile has been initialized.

        :return: Initialization state.
        """
        return self._initialized

    def set_initialized(self) -> None:
        """
        Mark the profile as initialized.

        :return: ``None``.
        """
        self._initialized = True

    @property
    def sparse_array(self) -> SparseArrayDevice | None:
        """
        Get the sparse backing array.

        :return: Sparse array or ``None``.
        """
        return self._sparse_array

    @property
    def sparse_arrays(self) -> list[SparseArrayDevice]:
        """Get the typed sparse arrays, one per profile column.

        :return: Sparse column arrays.
        """
        return self._sparse_arrays.copy()

    @property
    def dense_array(self) -> np.ndarray | None:
        """
        Get the dense backing array.

        :return: Dense array or ``None``.
        """
        return self._dense_array

    def create_sparse(
        self,
        size: int,
        default_value: "EditableDevice | str | None",
        map_data: dict[int, "EditableDevice | str | None"] | None = None,
    ) -> None:
        """
        Create the profile in sparse form.

        :param size: Logical size.
        :param default_value: Sparse default value.
        :param map_data: Optional sparse map.
        :return: ``None``.
        """
        self._is_sparse = True
        self._default_value = self._coerce_value(default_value)
        self._sparse_arrays = list()
        if self._n_cols > 1 and map_data is not None:
            raise ValueError("Multi-scenario sparse maps must be assigned with set_at()")
        else:
            for scn_idx in range(self._n_cols):
                scenario_sparse_array: SparseArrayDevice = SparseArrayDevice(default_value=self._default_value, device_type=self._dtype)
                if self._n_cols == 1 and map_data is not None:
                    scenario_sparse_array.create_from_dict(default_value=self._default_value, size=size, map_data=map_data)
                else:
                    scenario_sparse_array.create(size=size, default_value=self._default_value)
                self._sparse_arrays.append(scenario_sparse_array)
            self._sparse_array = self._sparse_arrays[0]

        self._dense_array = None
        self._initialized = True

    def create_dense(self, size: int, default_value: "EditableDevice | str | None") -> None:
        """
        Create the profile in dense form.

        :param size: Logical size.
        :param default_value: Dense fill value.
        :return: ``None``.
        """
        self._is_sparse = False
        self._default_value = self._coerce_value(default_value)
        if self._n_cols == 1:
            self._dense_array = np.full(size, self._default_value, dtype=object)
        else:
            self._dense_array = np.full((size, self._n_cols), self._default_value, dtype=object)
        self._sparse_array = None
        self._initialized = True

    @property
    def sparsity(self) -> float:
        """
        Get the sparse stored-entry ratio.

        :return: Sparsity ratio.
        """
        if self._is_sparse and self._sparse_array is not None:
            return self._sparse_array.get_sparsity()
        else:
            return 0.0

    def set(self, arr: np.ndarray) -> bool:
        """
        Set the profile from a dense array.

        :param arr: Dense device-reference array.
        :return: ``True`` when the assignment succeeds.
        """
        if not isinstance(arr, np.ndarray):
            print("You can only set numpy arrays")
            return False
        else:
            if arr.ndim not in (1, 2):
                print("You can only set 1D numpy arrays")
                return False
            elif arr.ndim == 1 and self._n_cols > 1:
                raise ValueError("A multi-scenario profile requires a two-dimensional array")
            else:
                if len(arr) == 0:
                    return False
                else:
                    arr_values: list[EditableDevice | str | None] = list()

                    # Coerce every element explicitly so the profile never keeps mixed device payloads.
                    for raw_value in arr.flat:
                        arr_values.append(self._coerce_value(raw_value))

                    arr_mod: np.ndarray = np.array(arr_values, dtype=object).reshape(arr.shape)

                    if arr_mod.ndim == 2:
                        if len(arr_mod) == 0 or arr_mod.shape[1] == 0:
                            return False
                        elif self.size() > 0 and arr_mod.shape != self.shape:
                            raise ValueError("The array must have the same shape as the profile")
                        else:
                            self._n_cols = int(arr_mod.shape[1])
                            self._is_sparse = False
                            self._dense_array = arr_mod.copy()
                            self._sparse_array = None
                            self._sparse_arrays = list()
                            self._default_value = self._coerce_value(arr_mod[0, 0])
                            self._initialized = True
                            return True

                    if self.size() > 0:
                        if len(arr_mod) != self.size():
                            raise ValueError("The array must have the same size as the profile")
                        else:
                            arr_mod = arr_mod
                    else:
                        arr_mod = arr_mod

                    counts: Counter[EditableDevice | str | None] = Counter(arr_mod.tolist())
                    most_common_element: EditableDevice | str | None
                    most_common_count: int
                    most_common_element, most_common_count = counts.most_common(1)[0]
                    sparsity_factor: float = most_common_count / len(arr_mod)

                    if sparsity_factor >= self._sparsity_threshold:
                        base_value: EditableDevice | str | None = self._coerce_value(most_common_element)
                        data_map: dict[int, EditableDevice | str | None] = dict()

                        for idx, raw_value in enumerate(arr_mod):
                            coerced_value: EditableDevice | str | None = self._coerce_value(raw_value)
                            if coerced_value != base_value:
                                data_map[idx] = coerced_value
                            else:
                                data_map = data_map

                        self._is_sparse = True
                        self._default_value = base_value
                        self._sparse_array = SparseArrayDevice(default_value=base_value, device_type=self._dtype)
                        self._sparse_array.create(size=len(arr_mod), default_value=base_value, data=data_map)
                        self._sparse_arrays = [self._sparse_array]
                        self._dense_array = None
                    else:
                        self._is_sparse = False
                        self._dense_array = arr_mod
                        self._sparse_array = None
                        self._sparse_arrays = list()
                        self._default_value = self._coerce_value(arr_mod[0])

                    self._initialized = True
                    return True

    def __eq__(self, other: object) -> bool:
        """
        Compare two profiles.

        :param other: Object to compare against.
        :return: ``True`` when both profiles match.
        """
        if isinstance(other, ProfileDevice):
            if self.shape != other.shape:
                return False
            else:
                for scn_idx in range(self.n_cols):
                    for t_idx in range(max(1, self.n_rows)):
                        first: EditableDevice | str | None
                        second: EditableDevice | str | None
                        if self.n_rows == 0:
                            first = self.default_value
                            second = other.default_value
                        else:
                            first = self.at(time_index=t_idx, scn_idx=scn_idx)
                            second = other.at(time_index=t_idx, scn_idx=scn_idx)

                        if first is None or isinstance(first, str):
                            first_id: str | None = first
                        else:
                            first_id = first.idtag

                        if second is None or isinstance(second, str):
                            second_id: str | None = second
                        else:
                            second_id = second.idtag

                        if first_id != second_id:
                            return False
                        else:
                            pass
                return True
        else:
            return False

    def __ne__(self, other: object) -> bool:
        """
        Compare two profiles for inequality.

        :param other: Object to compare against.
        :return: ``True`` when both profiles differ.
        """
        return not self.__eq__(other)

    def __getitem__(self, key: int | tuple[int, int]) -> "EditableDevice | str | None":
        """
        Get a value by index.

        :param key: Position to read.
        :return: Value at ``key``.
        """
        if isinstance(key, tuple):
            return self.at(time_index=key[0], scn_idx=key[1])
        elif self._n_cols > 1:
            raise ValueError("Use at(time_index, scn_idx) for multi-scenario profiles")
        elif self._is_sparse:
            if self._sparse_array is not None:
                return self._sparse_array[key]
            else:
                return self.default_value
        else:
            if self._dense_array is None:
                self._is_sparse = True
                self._sparse_array = SparseArrayDevice(default_value=self.default_value, device_type=self._dtype)
                print("Initializing sparse when querying, this signals a mis initialization")
                return self.default_value
            else:
                return self._coerce_value(self._dense_array[key])

    def __setitem__(self, key: int | tuple[int, int], value: "EditableDevice | str | None") -> None:
        """
        Set a value by index.

        :param key: Position to write.
        :param value: Value to store.
        :return: ``None``.
        """
        if isinstance(key, tuple):
            self.set_at(time_index=key[0], scn_idx=key[1], value=value)
        elif self._n_cols > 1:
            raise ValueError("Use set_at(time_index, scn_idx, value) for multi-scenario profiles")
        elif isinstance(key, int):
            coerced_value: EditableDevice | str | None = self._coerce_value(value)

            if self._is_sparse:
                if self._sparse_array is not None:
                    if key < self._sparse_array.size():
                        self._sparse_array[key] = coerced_value
                    else:
                        raise AssertionError("Key out of bounds")
                else:
                    raise AssertionError("Sparse profile not initialized")
            else:
                if self._dense_array is not None:
                    if key < len(self._dense_array):
                        self._dense_array[key] = coerced_value
                    else:
                        raise AssertionError("Key out of bounds")
                else:
                    raise AssertionError("Dense profile not initialized")
        else:
            raise TypeError("Key must be an integer")

    def __imul__(self, other: float | int) -> "ProfileDevice":
        """
        Reject in-place scaling because device profiles are not numeric.

        :param other: Scalar multiplier.
        :return: ``self``.
        """
        raise TypeError(f"Unsupported type {type(other)}")

    def convert_sparse_to_dense(self) -> None:
        """
        Convert the sparse profile into dense storage.

        :return: ``None``.
        """
        if self._is_sparse and self._sparse_array is not None:
            if self._n_cols == 1:
                self._dense_array = self._sparse_array.toarray()
            else:
                self._dense_array = np.column_stack([array.toarray() for array in self._sparse_arrays])
            self._sparse_array = None
            self._sparse_arrays = list()
            self._is_sparse = False
        else:
            self._is_sparse = self._is_sparse

    def resize(self, n: int) -> None:
        """
        Resize the profile.

        :param n: New logical size.
        :return: ``None``.
        """
        if isinstance(n, int):
            if self._initialized:
                if self._is_sparse:
                    if self._sparse_array is not None:
                        for scenario_sparse_array in self._sparse_arrays:
                            scenario_sparse_array.resize(n=n)
                    else:
                        raise AssertionError("Sparse profile not initialized")
                else:
                    if self._dense_array is not None:
                        new_array: np.ndarray
                        if self._n_cols == 1:
                            new_array = np.full(n, self.default_value, dtype=object)
                        else:
                            new_array = np.full((n, self._n_cols), self.default_value, dtype=object)
                        copy_size: int = min(len(self._dense_array), n)
                        new_array[:copy_size] = self._dense_array[:copy_size]
                        self._dense_array = new_array
                    else:
                        raise AssertionError("Dense profile not initialized")
            else:
                self._initialized = True
                self.create_sparse(size=n, default_value=self.default_value)
        else:
            raise TypeError("The size must be an integer")

    def resample(self, indices: IntVec) -> None:
        """
        Resample the profile in place.

        :param indices: New index selection.
        :return: ``None``.
        """
        if self._is_sparse:
            if self._sparse_array is not None:
                for scenario_sparse_array in self._sparse_arrays:
                    scenario_sparse_array.resample(indices=indices)
            else:
                raise AssertionError("Sparse profile not initialized")
        else:
            if self._dense_array is not None:
                self._dense_array = self._dense_array[indices]
            else:
                raise AssertionError("Dense profile not initialized")

    def fill(self, value: "EditableDevice | str | None") -> None:
        """
        Fill the profile with a single value.

        :param value: Fill value.
        :return: ``None``.
        """
        coerced_value: EditableDevice | str | None = self._coerce_value(value)
        time_count: int = self.size()
        self.default_value = coerced_value
        self._is_sparse = True
        self._sparse_arrays = list()
        for scn_idx in range(self._n_cols):
            scenario_sparse_array: SparseArrayDevice = SparseArrayDevice(default_value=coerced_value, device_type=self._dtype)
            scenario_sparse_array.create(size=time_count, default_value=coerced_value)
            self._sparse_arrays.append(scenario_sparse_array)
        self._sparse_array = self._sparse_arrays[0]
        self._dense_array = None
        self._initialized = True

    def scale(self, value: float | int) -> None:
        """
        Reject scaling because device profiles are not numeric.

        :param value: Scalar multiplier.
        :return: ``None``.
        """
        raise TypeError("This profile type does not support scaling")

    def size(self) -> int:
        """
        Get the profile size.

        :return: Logical size.
        """
        if self._initialized:
            if self._is_sparse:
                if self._sparse_array is not None:
                    return self._sparse_array.size()
                else:
                    return 0
            else:
                if self._dense_array is not None:
                    return len(self._dense_array)
                else:
                    return 0
        else:
            return 0

    def toarray(self) -> np.ndarray:
        """
        Get the dense numpy representation.

        :return: Dense object array.
        """
        if self.size() > 0:
            if self._is_sparse:
                if self._sparse_array is not None:
                    if self._n_cols == 1:
                        return self._sparse_array.toarray()
                    else:
                        return np.column_stack([array.toarray() for array in self._sparse_arrays])
                else:
                    return np.zeros(0, dtype=object)
            else:
                if self._dense_array is not None:
                    return self._dense_array
                else:
                    return np.zeros(0, dtype=object)
        else:
            return np.zeros(0, dtype=object)

    def tolist(self) -> list["EditableDevice | str | None"]:
        """
        Get the dense list representation.

        :return: Dense list.
        """
        return self.toarray().tolist()

    def astype(self, tpe: Any) -> np.ndarray:
        """
        Cast the dense representation to another dtype.

        :param tpe: Target dtype.
        :return: Cast dense array.
        """
        return self.toarray().astype(tpe)

    def get_sparse_representation(self) -> tuple[list[int], list["EditableDevice | str | None"]]:
        """
        Export the sparse contents as parallel index and value lists.

        :return: Tuple ``(indices, values)``.
        """
        if self._sparse_array is not None:
            return self._sparse_array.get_sparse_representation()
        else:
            return list(), list()

    def set_sparse_data_from_data(self, indptr: list[int], data: list["EditableDevice | str | None"]) -> None:
        """
        Load sparse data from parallel lists.

        :param indptr: Sparse indices.
        :param data: Sparse values.
        :return: ``None``.
        """
        if self._sparse_array is not None:
            self._sparse_array.set_sparse_data_from_data(indptr=indptr, data=data)
        else:
            raise AssertionError("Sparse profile not initialized")

    def fix_nan(self, default_value: float = 0.0) -> None:
        """
        Keep the device profile API aligned with the generic profile.

        :param default_value: Unused placeholder.
        :return: ``None``.
        """
        self._default_value = self._default_value

    def copy(self) -> "ProfileDevice":
        """
        Build a deep copy of the profile.

        :return: New profile copy.
        """
        copied_profile: ProfileDevice = ProfileDevice(
            default_value=self.default_value,
            device_type=self._dtype,
            arr=None,
            sparsity_threshold=self._sparsity_threshold,
            is_sparse=self.is_sparse,
        )

        if self._sparse_array is not None:
            copied_profile._sparse_array = self._sparse_array.copy()
        else:
            copied_profile._sparse_array = None
        copied_profile._sparse_arrays = [array.copy() for array in self._sparse_arrays]

        if self._dense_array is not None:
            copied_profile._dense_array = self._dense_array.copy()
        else:
            copied_profile._dense_array = None

        copied_profile._default_value = self.default_value
        copied_profile._initialized = self.is_initialized
        copied_profile._n_cols = self._n_cols

        return copied_profile
