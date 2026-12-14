# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import warnings

import numpy as np
from scipy.sparse import csc_matrix

from VeraGridEngine.Simulations.ShortCircuitStudies.NumericalMethods.short_circuit_sequences import calc_short_circuit_seq_unbalanced
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import FaultType


def test_unbalanced_short_circuit_singular_matrix_logs_error_without_warning() -> None:
    """
    Singular sequence matrices must be reported in the logger, not as SciPy warnings.

    :return: None.
    """
    n: int = 2
    logger: Logger = Logger()
    singular_ybus: csc_matrix = csc_matrix((n, n), dtype=complex)
    vbus: np.ndarray = np.ones(n, dtype=complex)
    vnom: np.ndarray = np.ones(n, dtype=float)
    fault_impedance: np.ndarray = np.zeros(n, dtype=complex)

    with warnings.catch_warnings(record=True) as recorded_warnings:
        warnings.simplefilter("always")
        v0, v1, v2, scc, icc = calc_short_circuit_seq_unbalanced(
            bus_idx=0,
            Y0=singular_ybus,
            Y1=singular_ybus,
            Y2=singular_ybus,
            Vbus=vbus,
            Vnom=vnom,
            Zf=fault_impedance,
            fault_type=FaultType.LG,
            baseMVA=100.0,
            logger=logger,
        )

    assert len(recorded_warnings) == 0
    assert logger.has_errors()
    assert np.all(np.isfinite(v0))
    assert np.all(np.isfinite(v1))
    assert np.all(np.isfinite(v2))
    assert np.all(np.isfinite(scc))
    assert np.all(np.isfinite(icc))


def test_unbalanced_singular_driver_sets_fault_solved_zero() -> None:
    """
    When a sequence matrix is singular in ShortCircuitDriver, fault_solved must be 0.

    :return: None.
    """
    import VeraGridEngine.api as vg

    grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0)
    source = grid.add_bus(vg.Bus(name='Source', Vnom=10.0, is_slack=True))
    target = grid.add_bus(vg.Bus(name='Fault', Vnom=10.0))
    # Generator without zero-sequence impedance (r0=0, x0=0) -> singular Y0
    grid.add_generator(source, vg.Generator(r0=0.0, x0=0.0, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(vg.Line(bus_from=source, bus_to=target, r=0.01, x=0.1, r0=0.0, x0=0.0, r2=0.01, x2=0.1))

    pf_options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False)
    pf = vg.power_flow(grid, pf_options)
    assert pf.converged

    grid.add_short_circuit_event(
        vg.ShortCircuitEvent(
            device=target,
            fault_type=vg.FaultType.LG,
            method=vg.MethodShortCircuit.sequences,
            phases=vg.PhasesShortCircuit.a,
        )
    )
    sc = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), pf_options, pf, None)
    sc.run()

    assert sc.logger.has_errors()
    assert sc.results.fault_solved[0] == 0
    assert np.allclose(sc.results.ICurrent[:, 0], 0j)
    assert np.allclose(sc.results.SCpower[:, 0], 0j)
