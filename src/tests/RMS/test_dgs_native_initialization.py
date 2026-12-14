# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Rectangular Newton correction accuracy."""
import numpy as np
import scipy.sparse as sp
from VeraGridEngine.Simulations.Rms.initialization_rms import solve_rms_newton_correction


def test_rectangular_correction_retains_small_constraints_and_minimum_norm():
    matrix=sp.csc_matrix([[1e-8,0.,0.,0.],[0.,1.,1.,0.],[0.,0.,0.,1e8]])
    residual=-np.array([1e-8,2.,3e8])
    correction=solve_rms_newton_correction(matrix,residual,reference_column=None)
    np.testing.assert_allclose(correction,[1.,1.,1.,3.],rtol=1e-10,atol=1e-10)
