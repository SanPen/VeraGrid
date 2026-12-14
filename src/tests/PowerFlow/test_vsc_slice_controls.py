"""VSC island slicing preserves control identities and all three terminals."""

import numpy as np

from VeraGridEngine.DataStructures.converter_data import ConverterData


def test_vsc_slice_remaps_converter_controls_and_return_pole_once():
    source = ConverterData(nelm=3, nbus=6)
    source.F[:] = [1, 1, 3]
    source.T[:] = [3, 3, 5]
    source.F_dcn[:] = [-1, 3, 1]
    source.control1_branch_idx[:] = [1, 1, 2]
    source.control2_branch_idx[:] = [-1, 0, 2]
    source.control2_val[:] = [12., 34., 56.]
    source.remote_q_branch_original_idx[:] = [10, -1, 20]
    sliced = source.slice(
        np.array([2, 0]), np.array([1, 3, 5]), np.array([-1, 0, -1, 1, -1, 2]), None)

    np.testing.assert_array_equal(sliced.F_dcn, [0, -1])
    np.testing.assert_array_equal(sliced.control1_branch_idx, [0, -1])
    np.testing.assert_array_equal(sliced.control2_branch_idx, [0, -1])
    np.testing.assert_array_equal(sliced.control2_val, [56., 12.])
    np.testing.assert_array_equal(sliced.remote_q_branch_original_idx, [20, 10])
    np.testing.assert_array_equal(source.F_dcn, [-1, 3, 1])
    np.testing.assert_array_equal(source.control1_branch_idx, [1, 1, 2])
