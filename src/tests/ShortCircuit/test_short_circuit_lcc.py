# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import os
import numpy as np
import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles_sc import (
    PfAcDcWithNegativePolesSc,
)
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions
from VeraGridEngine.Utils.Sparse.csc2 import mat_to_scipy
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import MethodShortCircuit


def _lcc_example_path(filename: str) -> str:
    """
    Build the path to an LCC example grid in Grids_and_profiles.

    :param filename: Grid file name
    :return: Absolute path to the grid file
    """
    repo_root: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "..")
    )
    return os.path.join(repo_root, "Grids_and_profiles", "grids", "LCC examples", filename)


@pytest.mark.parametrize(
    "filename",
    [
        "01_6_pulse.veragrid",
        "02_12_pulse.veragrid",
        "03_hybrid_lcc_vsc.veragrid",
    ],
)
def test_lcc_sc_jacobian_matches_finite_differences(filename: str) -> None:
    """
    Verify that the analytic LCC and loss Jacobian blocks in PfAcDcWithNegativePolesSc
    match finite differences on all LCC example grids.

    :param filename: LCC example grid filename
    """
    grid: vg.MultiCircuit = vg.open_file(_lcc_example_path(filename))
    pf_res = vg.power_flow(grid)
    assert pf_res.converged

    nc: NumericalCircuit = compile_numerical_circuit_at(grid)
    prob: PfAcDcWithNegativePolesSc = PfAcDcWithNegativePolesSc(
        V0=pf_res.voltage,
        S0=nc.get_power_injections_pu(),
        I0=np.zeros(nc.nbus, dtype=complex),
        Y0=np.zeros(nc.nbus, dtype=complex),
        St_vsc_pf=pf_res.St_vsc / nc.Sbase,
        Pfp_vsc_pf=pf_res.Pfp_vsc / nc.Sbase,
        Pfn_vsc_pf=pf_res.Pfn_vsc / nc.Sbase,
        Qmin=np.full(nc.nbus, -1e6),
        Qmax=np.full(nc.nbus, 1e6),
        nc=nc,
        options=PowerFlowOptions(),
        logger=Logger(),
    )

    j_ana: np.ndarray = mat_to_scipy(prob.Jacobian(autodiff=False)).toarray()
    x0: np.ndarray = prob.var2x()
    f0: np.ndarray = prob.compute_f(x0)
    h: float = 1e-7
    j_fd: np.ndarray = np.zeros_like(j_ana)

    for col in range(len(x0)):
        xp: np.ndarray = x0.copy()
        xp[col] += h
        j_fd[:, col] = (prob.compute_f(xp) - f0) / h

    fx_names = prob.get_fx_names()
    lcc_rows: list[int] = list()
    for row_idx, name in enumerate(fx_names):
        if "_lcc_" in name or "dloss_vsc" in name:
            lcc_rows.append(row_idx)
        else:
            pass

    max_diff: float = float(np.max(np.abs(j_ana[lcc_rows] - j_fd[lcc_rows])))
    assert max_diff < 1e-5


@pytest.mark.parametrize(
    "filename",
    [
        "01_6_pulse.veragrid",
        "02_12_pulse.veragrid",
        "03_hybrid_lcc_vsc.veragrid",
    ],
)
def test_short_circuit_sequences_vsc_on_lcc_grids(filename: str) -> None:
    """
    Verify that ShortCircuitDriver with MethodShortCircuit.sequences_vsc runs
    and converges on 6-pulse LCC, 12-pulse LCC, and hybrid LCC+VSC grids.

    :param filename: LCC example grid filename
    """
    grid: vg.MultiCircuit = vg.open_file(_lcc_example_path(filename))
    for gen in grid.generators:
        gen.X1 = 0.2
        gen.R1 = 0.01
        gen.X2 = 0.2
        gen.R2 = 0.01
        gen.X0 = 0.2
        gen.R0 = 0.01

    pf_res = vg.power_flow(grid)
    assert pf_res.converged

    grid.add_short_circuit_event(
        vg.ShortCircuitEvent(
            device=grid.buses[3],
            method=MethodShortCircuit.sequences_vsc,
            r_fault=2.0,
            constz=False,
        )
    )

    sc: ShortCircuitDriver = ShortCircuitDriver(
        grid=grid,
        options=ShortCircuitOptions(),
        pf_options=vg.PowerFlowOptions(),
        pf_results=pf_res,
        pf_results3ph=None,
    )
    sc.run()

    # Verify faulted bus voltage dropped below pre-fault and no errors/warnings were logged.
    assert abs(sc.results.voltage1[3, 0]) < abs(pf_res.voltage[3])
    assert abs(sc.results.SCpower[3, 0]) > 0.1
    assert not sc.logger.has_logs() or all(
        entry.severity not in (vg.LogSeverity.Error, vg.LogSeverity.Warning)
        for entry in sc.logger
    )
