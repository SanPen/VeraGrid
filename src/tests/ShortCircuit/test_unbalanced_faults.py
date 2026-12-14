# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import os
import scipy.sparse as sp

from VeraGridEngine.api import *
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.enumerations import FaultType
from VeraGridEngine.enumerations import WindingType
from VeraGridEngine.Simulations.ShortCircuitStudies.NumericalMethods.short_circuit_sequences import compute_admittances_seq


def test_unbalanced_short_circuit():
    """
    Example 10.6b from Hadi Saadat - Power System Analysis (pag 498)
    Single line-to-ground fault at bus 3 through a fault impedance Zj = jO.1
    """

    fname = os.path.join('data', 'grids', '5bus_Saadat.xlsx')
    grid = FileOpen(fname).open()

    pf_options = PowerFlowOptions(
        solver_type=SolverType.NR,  # Base method to use
        verbose=False,  # Verbose option where available
        tolerance=1e-6,  # power error in p.u.
        max_iter=25,  # maximum iteration number
    )
    pf = PowerFlowDriver(grid, pf_options)
    pf.run()

    sc_options = ShortCircuitOptions()

    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=grid.buses[2],
            fault_type=FaultType.LG,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.a,
            x_fault=0.1
        )
    )

    sc = ShortCircuitDriver(
        grid,
        options=sc_options,
        pf_options=pf_options,
        pf_results=pf.results,
        pf_results3ph=None
    )
    sc.run()

    print('\t|V0|:', np.abs(sc.results.voltage0))
    print('\t|V1|:', np.abs(sc.results.voltage1))
    print('\t|V2|:', np.abs(sc.results.voltage2))

    vm0 = np.abs(sc.results.voltage0[:, 0])
    vm1 = np.abs(sc.results.voltage1[:, 0])
    vm2 = np.abs(sc.results.voltage2[:, 0])

    vm0_book = [0.12844037, 0.05963303, 0.32110092, 0.09633028, 0.0]
    vm1_book = [0.88073394, 0.88990826, 0.79816514, 0.92844037, 0.93394495]
    vm2_book = [0.11926606, 0.11009174, 0.20183486, 0.07155963, 0.06605505]

    v0_ok = np.allclose(vm0, vm0_book, atol=1e-2)
    v1_ok = np.allclose(vm1, vm1_book, atol=1e-2)
    v2_ok = np.allclose(vm2, vm2_book, atol=1e-2)

    assert v0_ok
    assert v1_ok
    assert v2_ok


def test_sequence_admittance_supports_every_winding_pair() -> None:
    """Build every sequence matrix for every canonical transformer winding pair."""
    cf: sp.csc_matrix = sp.csc_matrix(([1.0], ([0], [0])), shape=(1, 2))
    ct: sp.csc_matrix = sp.csc_matrix(([1.0], ([0], [1])), shape=(1, 2))
    connection_from: WindingType
    connection_to: WindingType
    for connection_from in WindingType:
        for connection_to in WindingType:
            sequence: int
            for sequence in (0, 1, 2):
                admittance = compute_admittances_seq(
                    R=np.array([0.01]), X=np.array([0.1]), G=np.zeros(1), B=np.zeros(1),
                    tap_module=np.ones(1), vtap_f=np.ones(1), vtap_t=np.ones(1), tap_angle=np.zeros(1),
                    Cf=cf, Ct=ct, Yshunt_bus=np.zeros(2, dtype=complex),
                    conn_f=np.array([connection_from.idx()]), conn_t=np.array([connection_to.idx()]),
                    vector_group_number=np.array([1]), seq=sequence,
                )
                assert admittance.Ybus.shape == (2, 2)
                assert np.isfinite(admittance.Ybus.data).all()


def test_three_phase_line_fault_sequence_dispatch() -> None:
    """
    The sequence short-circuit dispatcher must accept valid ``LLL`` events.

    :return: None.
    """
    fname: str = os.path.join('data', 'grids', '5bus_Saadat.xlsx')
    grid = FileOpen(fname).open()

    pf_options: PowerFlowOptions = PowerFlowOptions(
        solver_type=SolverType.NR,
        verbose=False,
        tolerance=1e-6,
        max_iter=25,
    )
    pf: PowerFlowDriver = PowerFlowDriver(grid, pf_options)
    pf.run()

    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=grid.buses[2],
            fault_type=FaultType.LLL,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.abc,
            x_fault=0.1
        )
    )

    sc: ShortCircuitDriver = ShortCircuitDriver(
        grid,
        options=ShortCircuitOptions(),
        pf_options=pf_options,
        pf_results=pf.results,
        pf_results3ph=None
    )
    sc.run()

    assert sc.results is not None
    assert not sc.logger.has_errors()
    assert np.all(np.isfinite(sc.results.voltage1))


def test_sequence_fault_current_base_zf_and_unbalanced_phases() -> None:
    """
    Verify 3-phase and unbalanced sequence fault currents and powers:
    - ICurrent uses three-phase line base current Sbase / (sqrt(3) * Vnom)
    - Non-faulted buses report zero ICurrent and SCpower
    - Fault impedance Zf affects ICurrent and SCpower
    - LG, LL, and LLG report actual phase fault currents (including -j*sqrt(3) rotation for LL)

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source = grid.add_bus(Bus(name='Source', Vnom=10.0, is_slack=True))
    target = grid.add_bus(Bus(name='Fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=source, bus_to=target,
                       r=0.01, x=0.1, r0=0.01, x0=0.1, r2=0.01, x2=0.1))

    pf_options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    pf = PowerFlowDriver(grid, pf_options)
    pf.run()
    assert pf.results.converged

    z_th: complex = 0.02 + 0.3j
    i_base_ka: float = 100.0 / (np.sqrt(3.0) * 10.0)
    v_pre: complex = pf.results.voltage[1]

    # 1. Three-phase fault with non-zero fault impedance
    z_f: complex = 0.05 + 0.0j
    grid.short_circuit_event.clear()
    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=target,
            fault_type=FaultType.LLL,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.abc,
            r_fault=0.05,
            x_fault=0.0,
        )
    )
    sc_3p = ShortCircuitDriver(grid, ShortCircuitOptions(), pf_options, pf.results, None)
    sc_3p.run()
    assert sc_3p.results.fault_solved[0] == 1
    assert np.isclose(sc_3p.results.ICurrent[0, 0], 0j, atol=1e-9)
    assert np.isclose(sc_3p.results.SCpower[0, 0], 0j, atol=1e-9)

    expected_i_3p_pu: complex = v_pre / (z_th + z_f)
    expected_icc_3p: complex = i_base_ka * expected_i_3p_pu
    expected_scc_3p: complex = 100.0 * v_pre * np.conj(expected_i_3p_pu)
    assert np.isclose(sc_3p.results.ICurrent[1, 0], expected_icc_3p, rtol=1e-5)
    assert np.isclose(sc_3p.results.SCpower[1, 0], expected_scc_3p, rtol=1e-5)

    # 2. LG bolted fault: Ia = 3 * V_pre / (Z0 + Z1 + Z2)
    grid.short_circuit_event.clear()
    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=target,
            fault_type=FaultType.LG,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.a,
            r_fault=0.0,
            x_fault=0.0,
        )
    )
    sc_lg = ShortCircuitDriver(grid, ShortCircuitOptions(), pf_options, pf.results, None)
    sc_lg.run()
    assert sc_lg.results.fault_solved[0] == 1
    expected_ia_lg: complex = i_base_ka * (3.0 * v_pre / (3.0 * z_th))
    assert np.isclose(sc_lg.results.ICurrent[1, 0], expected_ia_lg, rtol=1e-5)

    # 3. LL bolted fault: Ib = -j * sqrt(3) * V_pre / (Z1 + Z2)
    grid.short_circuit_event.clear()
    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=target,
            fault_type=FaultType.LL,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.bc,
            r_fault=0.0,
            x_fault=0.0,
        )
    )
    sc_ll = ShortCircuitDriver(grid, ShortCircuitOptions(), pf_options, pf.results, None)
    sc_ll.run()
    assert sc_ll.results.fault_solved[0] == 1
    i1_ll: complex = v_pre / (2.0 * z_th)
    expected_ib_ll: complex = i_base_ka * (-1.0j * np.sqrt(3.0) * i1_ll)
    assert np.isclose(sc_ll.results.ICurrent[1, 0], expected_ib_ll, rtol=1e-5)

    # 4. LLG bolted fault: Ib, Ic from I0, I1, I2
    grid.short_circuit_event.clear()
    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=target,
            fault_type=FaultType.LLG,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.bc,
            r_fault=0.0,
            x_fault=0.0,
        )
    )
    sc_llg = ShortCircuitDriver(grid, ShortCircuitOptions(), pf_options, pf.results, None)
    sc_llg.run()
    assert sc_llg.results.fault_solved[0] == 1
    assert abs(sc_llg.results.ICurrent[1, 0]) > 0.0

    # 5. Verify on-demand current module & angle mdl() tables for PowerFlowResults and ShortCircuitResults
    pf_if_mod = pf.results.mdl(ResultTypes.BranchCurrentModuleFrom).data_c
    pf_if_ang = pf.results.mdl(ResultTypes.BranchCurrentAngleFrom).data_c
    assert np.allclose(pf_if_mod[:, 0], np.abs(pf.results.If))
    assert np.allclose(pf_if_ang[:, 0], np.angle(pf.results.If, deg=True))

    sc_i_mod = sc_ll.results.mdl(ResultTypes.BusShortCircuitCurrentModule).data_c
    sc_i_ang = sc_ll.results.mdl(ResultTypes.BusShortCircuitCurrentAngle).data_c
    assert np.allclose(sc_i_mod[:, 0], np.abs(sc_ll.results.ICurrent[:, 0]))
    assert np.allclose(sc_i_ang[:, 0], np.angle(sc_ll.results.ICurrent[:, 0], deg=True))

    sc_br_mod1 = sc_ll.results.mdl(ResultTypes.BranchCurrentModuleFrom1).data_c
    sc_br_ang1 = sc_ll.results.mdl(ResultTypes.BranchCurrentAngleFrom1).data_c
    assert np.allclose(sc_br_mod1[:, 0], np.abs(sc_ll.results.If1[:, 0]))
    assert np.allclose(sc_br_ang1[:, 0], np.angle(sc_ll.results.If1[:, 0], deg=True))


def test_peak_re_lost_pv_rf_sweep_and_singular_lg() -> None:
    """
    Regression test on Sc_1_Peak_RE_Lost_PV_corregido_v2.veragrid:
    - 3-phase LLL fault reports non-zero ICurrent/SCpower only at the faulted bus
    - Varying Rf across 5 orders of magnitude monotonically decreases Ik/Sk and increases V
    - Unbalanced LG fault with missing zero-sequence impedances logs an error and sets fault_solved=0

    :return: None.
    """
    fname: str = os.path.join('data', 'grids', 'Sc_1_Peak_RE_Lost_PV_corregido_v2.veragrid')
    grid: MultiCircuit = FileOpen(fname).open()

    pf_options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    pf: PowerFlowDriver = PowerFlowDriver(grid, pf_options)
    pf.run()
    assert pf.results.converged

    bus_idx: int = next(i for i, b in enumerate(grid.buses) if b.name == 'B2_1kV')
    target_bus: Bus = grid.buses[bus_idx]
    z_base: float = target_bus.Vnom ** 2 / grid.Sbase

    prev_ik: float = float('inf')
    prev_sk: float = float('inf')
    prev_v: float = 0.0

    rf_ohm: float
    for rf_ohm in (0.0001, 0.01, 0.1, 1.0, 10.0):
        grid.short_circuit_event.clear()
        grid.add_short_circuit_event(
            ShortCircuitEvent(
                device=target_bus,
                fault_type=FaultType.LLL,
                method=MethodShortCircuit.sequences,
                phases=PhasesShortCircuit.abc,
                r_fault=rf_ohm / z_base,
                x_fault=0.0,
            )
        )
        sc: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), pf_options, pf.results, None)
        sc.run()

        assert not sc.logger.has_errors(), str(sc.logger)
        assert sc.results.fault_solved[0] == 1
        assert int(np.sum(np.abs(sc.results.ICurrent[:, 0]) > 1e-12)) == 1
        assert int(np.sum(np.abs(sc.results.SCpower[:, 0]) > 1e-12)) == 1

        ik: float = float(abs(sc.results.ICurrent[bus_idx, 0]))
        sk: float = float(abs(sc.results.SCpower[bus_idx, 0]))
        v_pu: float = float(abs(sc.results.voltage1[bus_idx, 0]))

        assert ik < prev_ik
        assert sk < prev_sk
        assert v_pu > prev_v
        prev_ik = ik
        prev_sk = sk
        prev_v = v_pu

    # Unbalanced LG fault on this grid has singular Y0 (no zero-sequence source impedance)
    grid.short_circuit_event.clear()
    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=target_bus,
            fault_type=FaultType.LG,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.a,
            r_fault=0.01 / z_base,
            x_fault=0.0,
        )
    )
    sc_lg: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), pf_options, pf.results, None)
    sc_lg.run()
    assert sc_lg.logger.has_errors()
    assert sc_lg.results.fault_solved[0] == 0
    assert np.allclose(sc_lg.results.ICurrent[:, 0], 0j)
    assert np.allclose(sc_lg.results.SCpower[:, 0], 0j)


if __name__ == '__main__':
    test_unbalanced_short_circuit()
