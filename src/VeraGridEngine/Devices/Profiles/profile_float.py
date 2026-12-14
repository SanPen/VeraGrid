# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.Devices.Profiles.sparse_array_float import SparseArrayFloat


class ProfileFloat:
    """
    Profile specialized for ``float`` values.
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
        default_value: float,
        arr: np.ndarray | None = None,
        sparsity_threshold: float = 0.8,
        is_sparse: bool = False,
    ) -> None:
        """
        Build a float profile.

        :param default_value: Declared default value.
        :param arr: Optional dense source array.
        :param sparsity_threshold: Sparse storage threshold.
        :param is_sparse: Requested initial sparse state.
        """
        self._is_sparse: bool = is_sparse
        self._sparse_array: SparseArrayFloat | None = None
        self._sparse_arrays: list[SparseArrayFloat] = list()
        self._dense_array: np.ndarray | None = None
        self._sparsity_threshold: float = sparsity_threshold
        self._dtype: type[float] = float
        self._initialized: bool = False
        self._default_value: float = float(default_value)
        self._n_cols: int = 1

        if arr is not None:
            self.set(arr=arr)
        else:
            self._initialized = False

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

    def get_sparse_map(self) -> dict[int, float]:
        """
        Get the sparse map when the profile is sparse.

        :return: Sparse map or an empty dictionary.
        """
        if self._sparse_array is not None:
            return self._sparse_array.get_map()
        else:
            return dict()

    @property
    def dtype(self) -> type[float]:
        """
        Get the declared type.

        :return: ``float``.
        """
        return self._dtype

    @property
    def default_value(self) -> float:
        """
        Get the profile default value.

        :return: Default value.
        """
        if self._sparse_array is not None:
            return self._sparse_array.default_value
        else:
            return self._default_value

    @default_value.setter
    def default_value(self, val: float) -> None:
        """
        Set the profile default value.

        :param val: New default value.
        :return: ``None``.
        """
        self._default_value = float(val)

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
    def n_cols(self) -> int:
        """Get the number of scenario columns.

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
        """Get the logical profile shape.

        :return: ``(time_count, n_cols)``.
        """
        return self.n_rows, self._n_cols

    def at(self, time_index: int, scn_idx: int) -> float:
        """Get one float profile value.

        :param time_index: Time-row index.
        :param scn_idx: Scenario-column index.
        :return: Float profile value.
        """
        if time_index < 0 or time_index >= self.size() or scn_idx < 0 or scn_idx >= self._n_cols:
            raise IndexError("Profile index out of bounds")
        elif self._n_cols == 1:
            return self[time_index]
        elif self._is_sparse:
            if len(self._sparse_arrays) == self._n_cols:
                return self._sparse_arrays[scn_idx][time_index]
            else:
                raise AssertionError("Multi-scenario sparse profile not initialized")
        elif self._dense_array is None:
            raise AssertionError("Multi-scenario dense profile not initialized")
        else:
            return float(self._dense_array[time_index, scn_idx])

    def set_at(self, time_index: int, scn_idx: int, value: float) -> None:
        """Set one float profile value.

        :param time_index: Time-row index.
        :param scn_idx: Scenario-column index.
        :param value: Float value.
        :return: ``None``.
        """
        if time_index < 0 or time_index >= self.size() or scn_idx < 0 or scn_idx >= self._n_cols:
            raise IndexError("Profile index out of bounds")
        elif self._n_cols == 1:
            self[time_index] = value
        elif self._is_sparse:
            if len(self._sparse_arrays) == self._n_cols:
                self._sparse_arrays[scn_idx][time_index] = float(value)
            else:
                raise AssertionError("Multi-scenario sparse profile not initialized")
        elif self._dense_array is None:
            raise AssertionError("Multi-scenario dense profile not initialized")
        else:
            self._dense_array[time_index, scn_idx] = float(value)

    def set_n_cols(self, n_cols: int) -> None:
        """Resize the scenario axis while preserving profile values.

        :param n_cols: Positive target scenario count.
        :return: ``None``.
        """
        if n_cols < 1:
            raise ValueError("Scenario count must be positive")
        elif n_cols == self._n_cols:
            pass
        else:
            time_count: int = self.size()
            previous_count: int = self._n_cols
            was_sparse: bool = self._is_sparse
            source: np.ndarray = self.toarray()
            if was_sparse and time_count > 0:
                # Sparse profiles keep one sparse array per scenario while the
                # scenario axis changes, avoiding a transient dense matrix.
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
                matrix: np.ndarray = np.full((time_count, n_cols), self.default_value, dtype=float)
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

    def remove_scenario(self, scn_idx: int) -> None:
        """Remove one scenario column.

        :param scn_idx: Existing scenario-column index.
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

    @property
    def sparse_array(self) -> SparseArrayFloat | None:
        """
        Get the sparse backing array.

        :return: Sparse array or ``None``.
        """
        return self._sparse_array

    @property
    def sparse_arrays(self) -> list[SparseArrayFloat]:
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

    def create_sparse(self, size: int, default_value: float, map_data: dict[int, float] | None = None) -> None:
        """
        Create the profile in sparse form.

        :param size: Logical size.
        :param default_value: Sparse default value.
        :param map_data: Optional sparse map.
        :return: ``None``.
        """
        self._is_sparse = True
        self._default_value = float(default_value)
        self._sparse_array = SparseArrayFloat(default_value=self._default_value)
        self._sparse_arrays = list()
        if self._n_cols == 1:
            if map_data is None:
                self._sparse_array.create(size=size, default_value=self._default_value)
            else:
                self._sparse_array.create_from_dict(default_value=self._default_value, size=size, map_data=map_data)
            self._sparse_arrays.append(self._sparse_array)
        elif map_data is not None:
            raise ValueError("Multi-scenario sparse maps must be assigned with set_at()")
        else:
            for scn_idx in range(self._n_cols):
                scenario_sparse_array: SparseArrayFloat = SparseArrayFloat(default_value=self._default_value)
                scenario_sparse_array.create(size=size, default_value=self._default_value)
                self._sparse_arrays.append(scenario_sparse_array)
            self._sparse_array = self._sparse_arrays[0]

        self._dense_array = None
        self._initialized = True

    def create_dense(self, size: int, default_value: float) -> None:
        """
        Create the profile in dense form.

        :param size: Logical size.
        :param default_value: Dense fill value.
        :return: ``None``.
        """
        self._is_sparse = False
        self._default_value = float(default_value)
        if self._n_cols == 1:
            self._dense_array = np.full(size, self._default_value, dtype=float)
        else:
            self._dense_array = np.full((size, self._n_cols), self._default_value, dtype=float)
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

        :param arr: Dense float array.
        :return: ``True`` when the assignment succeeds.
        """
        if not isinstance(arr, np.ndarray):
            print("You can only set numpy arrays")
            return False
        else:
            if arr.ndim not in (1, 2):
                print("You can only set 1D or 2D numpy arrays")
                return False
            elif arr.ndim == 1 and self._n_cols > 1:
                raise ValueError("A multi-scenario profile requires a two-dimensional array")
            else:
                if len(arr) == 0:
                    return False
                else:
                    try:
                        arr_mod: np.ndarray = np.asarray(arr, dtype=float)
                    except (TypeError, ValueError):
                        print("Cannot set dense array because the type cast failed")
                        return False

                    if arr_mod.ndim == 2:
                        if len(arr_mod) == 0 or arr_mod.shape[1] == 0:
                            return False
                        elif self.size() > 0 and arr_mod.shape != self.shape:
                            raise ValueError("The array must have the same shape as the profile")
                        else:
                            self._n_cols = int(arr_mod.shape[1])
                            flat_values: np.ndarray = arr_mod.reshape(-1)
                            counts: Counter[float] = Counter(flat_values.tolist())
                            base_value: float
                            base_count: int
                            base_value, base_count = counts.most_common(1)[0]
                            sparsity_factor: float = base_count / len(flat_values)
                            self._default_value = base_value
                            if sparsity_factor >= self._sparsity_threshold:
                                data_map: dict[int, float] = dict()
                                non_default_indices: np.ndarray = np.flatnonzero(flat_values != base_value)
                                for raw_index in non_default_indices:
                                    sparse_index: int = int(raw_index)
                                    data_map[sparse_index] = float(flat_values[sparse_index])
                                self._is_sparse = True
                                self._sparse_arrays = list()
                                for scn_idx in range(self._n_cols):
                                    scenario_values: np.ndarray = arr_mod[:, scn_idx]
                                    scenario_map: dict[int, float] = dict()
                                    for time_index in np.flatnonzero(scenario_values != base_value):
                                        scenario_map[int(time_index)] = float(scenario_values[time_index])
                                    scenario_sparse_array: SparseArrayFloat = SparseArrayFloat(default_value=base_value)
                                    scenario_sparse_array.create(size=len(scenario_values), default_value=base_value, data=scenario_map)
                                    self._sparse_arrays.append(scenario_sparse_array)
                                self._sparse_array = self._sparse_arrays[0]
                                self._dense_array = None
                            else:
                                self._is_sparse = False
                                self._dense_array = arr_mod.copy()
                                self._sparse_array = None
                                self._sparse_arrays = list()
                            self._initialized = True
                            return True
                    elif self.size() > 0:
                        if len(arr_mod) != self.size():
                            raise ValueError("The array must have the same size as the profile")
                        else:
                            arr_mod = arr_mod
                    else:
                        arr_mod = arr_mod

                    counts: Counter[float] = Counter(arr_mod.tolist())
                    most_common_element: float
                    most_common_count: int
                    most_common_element, most_common_count = counts.most_common(1)[0]
                    sparsity_factor: float = most_common_count / len(arr_mod)

                    if sparsity_factor >= self._sparsity_threshold:
                        base_value: float = float(most_common_element)
                        data_map: dict[int, float] = dict()
                        non_default_indices: np.ndarray = np.flatnonzero(arr_mod != base_value)

                        # The numeric path keeps sparse compression vectorized on large arrays.
                        for raw_idx in non_default_indices:
                            idx: int = int(raw_idx)
                            data_map[idx] = float(arr_mod[idx])

                        self._is_sparse = True
                        self._default_value = base_value
                        self._sparse_array = SparseArrayFloat(default_value=base_value)
                        self._sparse_array.create(size=len(arr_mod), default_value=base_value, data=data_map)
                        self._sparse_arrays = [self._sparse_array]
                        self._dense_array = None
                    else:
                        self._is_sparse = False
                        self._dense_array = arr_mod
                        self._sparse_array = None
                        self._sparse_arrays = list()
                        self._default_value = float(arr_mod[0])

                    self._initialized = True
                    return True

    def __eq__(self, other: object) -> bool:
        """
        Compare two profiles.

        :param other: Object to compare against.
        :return: ``True`` when both profiles match.
        """
        if isinstance(other, ProfileFloat):
            if self._is_sparse == other._is_sparse:
                if self._is_sparse:
                    if self._sparse_array is None and other._sparse_array is None:
                        return self.default_value == other.default_value
                    else:
                        if self._sparse_array is not None and other._sparse_array is not None:
                            return self._sparse_array == other._sparse_array
                        else:
                            return False
                else:
                    if self._dense_array is None and other._dense_array is None:
                        return self.default_value == other.default_value
                    else:
                        if self._dense_array is not None and other._dense_array is not None:
                            return np.allclose(self._dense_array, other._dense_array, atol=1.0e-10)
                        else:
                            return False
            else:
                return False
        else:
            return False

    def __ne__(self, other: object) -> bool:
        """
        Compare two profiles for inequality.

        :param other: Object to compare against.
        :return: ``True`` when both profiles differ.
        """
        return not self.__eq__(other)

    def __getitem__(self, key: int | tuple[int, int]) -> float:
        """
        Get a value by index.

        :param key: Position to read.
        :return: Value at ``key``.
        """
        if isinstance(key, tuple):
            return float(self.at(time_index=key[0], scn_idx=key[1]))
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
                self._sparse_array = SparseArrayFloat(default_value=self.default_value)
                print("Initializing sparse when querying, this signals a mis initialization")
                return self.default_value
            else:
                return float(self._dense_array[key])

    def __setitem__(self, key: int | tuple[int, int], value: float) -> None:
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
            coerced_value: float = float(value)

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

    def __imul__(self, other: float | int) -> "ProfileFloat":
        """
        Multiply the profile in place by a scalar.

        :param other: Scalar multiplier.
        :return: ``self``.
        """
        if isinstance(other, (int, float)):
            self.scale(value=other)
            return self
        else:
            raise TypeError(f"Unsupported type {type(other)}")

    def convert_sparse_to_dense(self) -> None:
        """
        Convert the sparse profile into dense storage.

        :return: ``None``.
        """
        if self._is_sparse and self._sparse_array is not None:
            sparse_values: np.ndarray = self._sparse_array.toarray()
            if self._n_cols == 1:
                self._dense_array = sparse_values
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
                        if self._n_cols == 1:
                            self._sparse_array.resize(n=n)
                        else:
                            for scenario_sparse_array in self._sparse_arrays:
                                scenario_sparse_array.resize(n=n)
                    else:
                        raise AssertionError("Sparse profile not initialized")
                else:
                    if self._dense_array is not None:
                        new_array: np.ndarray
                        if self._n_cols == 1:
                            new_array = np.full(n, self.default_value, dtype=float)
                        else:
                            new_array = np.full((n, self._n_cols), self.default_value, dtype=float)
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
                if self._n_cols == 1:
                    self._sparse_array.resample(indices=indices)
                else:
                    for scenario_sparse_array in self._sparse_arrays:
                        scenario_sparse_array.resample(indices=indices)
            else:
                raise AssertionError("Sparse profile not initialized")
        else:
            if self._dense_array is not None:
                self._dense_array = self._dense_array[indices]
            else:
                raise AssertionError("Dense profile not initialized")

    def fill(self, value: float) -> None:
        """
        Fill the profile with a single value.

        :param value: Fill value.
        :return: ``None``.
        """
        coerced_value: float = float(value)
        self.default_value = coerced_value
        self._is_sparse = True
        if self._sparse_array is None:
            self._sparse_array = SparseArrayFloat(default_value=coerced_value)
            self._sparse_array.create(size=self.size(), default_value=coerced_value)
        else:
            self._sparse_array.fill(coerced_value)
        if self._n_cols > 1:
            self._sparse_arrays = list()
            for scn_idx in range(self._n_cols):
                scenario_sparse_array: SparseArrayFloat = SparseArrayFloat(default_value=coerced_value)
                scenario_sparse_array.create(size=self.size(), default_value=coerced_value)
                self._sparse_arrays.append(scenario_sparse_array)
            self._sparse_array = self._sparse_arrays[0]
        else:
            self._sparse_arrays = list([self._sparse_array])
        self._dense_array = None
        self._initialized = True

    def scale(self, value: float | int) -> None:
        """
        Scale the profile by a scalar.

        :param value: Scalar multiplier.
        :return: ``None``.
        """
        if self._is_sparse:
            if self._sparse_array is not None:
                current_size: int = self._sparse_array.size()
                new_default_value: float = float(self.default_value * value)
                new_map: dict[int, float] = dict()

                # Scale only the explicit sparse entries and rebuild the sparse structure against the scaled default.
                for key, sparse_value in self._sparse_array.get_map().items():
                    scaled_value: float = float(sparse_value * value)
                    if scaled_value != new_default_value:
                        new_map[key] = scaled_value
                    else:
                        new_map = new_map

                self._sparse_array = SparseArrayFloat(default_value=new_default_value)
                self._sparse_array.create(size=current_size, default_value=new_default_value, data=new_map)
                self._default_value = new_default_value
            else:
                raise AssertionError("Sparse profile not initialized")
        else:
            if self._dense_array is not None:
                self._dense_array *= value
                self._default_value = float(self.default_value * value)
            else:
                raise AssertionError("Dense profile not initialized")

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

        :return: Dense float array.
        """
        if self.size() > 0:
            if self._is_sparse:
                if self._sparse_array is not None:
                    sparse_values: np.ndarray = self._sparse_array.toarray()
                    if self._n_cols == 1:
                        return sparse_values
                    else:
                        return np.column_stack([array.toarray() for array in self._sparse_arrays])
                else:
                    return np.zeros(0, dtype=float)
            else:
                if self._dense_array is not None:
                    return self._dense_array
                else:
                    return np.zeros(0, dtype=float)
        else:
            return np.zeros(0, dtype=float)

    def tolist(self) -> list[float]:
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

    def get_sparse_representation(self) -> tuple[list[int], list[float]]:
        """
        Export the sparse contents as parallel index and value lists.

        :return: Tuple ``(indices, values)``.
        """
        if self._sparse_array is not None:
            return self._sparse_array.get_sparse_representation()
        else:
            return list(), list()

    def set_sparse_data_from_data(self, indptr: list[int], data: list[float]) -> None:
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
        Replace ``NaN`` values in place.

        :param default_value: Replacement value.
        :return: ``None``.
        """
        if not self._is_sparse:
            if self._dense_array is not None:
                np.nan_to_num(self._dense_array, nan=default_value, copy=False)
            else:
                self._dense_array = self._dense_array
        else:
            self._is_sparse = self._is_sparse

    def copy(self) -> "ProfileFloat":
        """
        Build a deep copy of the profile.

        :return: New profile copy.
        """
        copied_profile: ProfileFloat = ProfileFloat(
            default_value=self.default_value,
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
