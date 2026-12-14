# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import VeraGridEngine.Devices as dev
import VeraGridEngine.api as gce
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.enumerations import BusMode, ExternalGridMode


def test_external_grid_zero_rx_skips_norton_admittance() -> None:
    """
    Verify ExternalGrid with r=0 and x=0 skips BusData.Y_shunt / I_norton and keeps PV bus control.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    b1: dev.Bus = dev.Bus(name="B1", Vnom=110.0, is_slack=True)
    b2: dev.Bus = dev.Bus(name="B2", Vnom=110.0)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_line(dev.Line(bus_from=b1, bus_to=b2, name="L12", r=0.01, x=0.05))
    grid.add_external_grid(
        b2,
        dev.ExternalGrid(name="EG0", mode=ExternalGridMode.PV, Vm=1.02, r=0.0, x=0.0),
    )

    nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid, t_idx=None)
    assert nc.bus_data.Y_shunt[1] == 0.0 + 0.0j
    assert nc.bus_data.I_norton[1] == 0.0 + 0.0j
    assert nc.get_Yshunt_bus_pu()[1] == 0.0 + 0.0j
    assert nc.bus_data.bus_types[1] == BusMode.PV_tpe.value


def test_external_grid_pq_rx_behaves_like_dangling_line() -> None:
    """
    Verify ExternalGrid in PQ mode with r, x matches an explicit pi-line + boundary load.

    :return: None
    """
    v_nom: float = 110.0
    z_base: float = (v_nom * v_nom) / 100.0
    r_pu: float = 2.0 / z_base
    x_pu: float = 10.0 / z_base

    grid_eg: dev.MultiCircuit = dev.MultiCircuit()
    b1_a: dev.Bus = dev.Bus(name="B1", Vnom=v_nom, is_slack=True)
    b2_a: dev.Bus = dev.Bus(name="B2", Vnom=v_nom)
    grid_eg.add_bus(b1_a)
    grid_eg.add_bus(b2_a)
    grid_eg.add_generator(b1_a, dev.Generator(name="G1", P=50.0, vset=1.0))
    grid_eg.add_line(dev.Line(bus_from=b1_a, bus_to=b2_a, name="L12", r=1.0 / z_base, x=5.0 / z_base))
    grid_eg.add_external_grid(
        b2_a,
        dev.ExternalGrid(name="EG_DL", mode=ExternalGridMode.PQ, P=30.0, Q=10.0, r=r_pu, x=x_pu),
    )

    grid_exp: dev.MultiCircuit = dev.MultiCircuit()
    b1_b: dev.Bus = dev.Bus(name="B1", Vnom=v_nom, is_slack=True)
    b2_b: dev.Bus = dev.Bus(name="B2", Vnom=v_nom)
    b3_b: dev.Bus = dev.Bus(name="B_boundary", Vnom=v_nom)
    grid_exp.add_bus(b1_b)
    grid_exp.add_bus(b2_b)
    grid_exp.add_bus(b3_b)
    grid_exp.add_generator(b1_b, dev.Generator(name="G1", P=50.0, vset=1.0))
    grid_exp.add_line(dev.Line(bus_from=b1_b, bus_to=b2_b, name="L12", r=1.0 / z_base, x=5.0 / z_base))
    grid_exp.add_line(
        dev.Line(bus_from=b2_b, bus_to=b3_b, name="DL_line", r=r_pu, x=x_pu)
    )
    grid_exp.add_load(b3_b, dev.Load(name="DL_load", P=30.0, Q=10.0))

    res_eg = gce.power_flow(grid_eg)
    res_exp = gce.power_flow(grid_exp, gce.PowerFlowOptions(use_stored_guess=True))
    assert res_eg.converged
    assert res_exp.converged
    assert abs(abs(res_eg.voltage[1]) - abs(res_exp.voltage[1])) < 1e-6
    assert abs(np.angle(res_eg.voltage[1]) - np.angle(res_exp.voltage[1])) < 1e-6


def test_external_grid_norton_matches_explicit_voltage_source_with_impedance() -> None:
    """
    Verify ExternalGrid in PV mode with r, x != 0 matches an explicit voltage source behind r + jx.

    :return: None
    """
    v_nom: float = 110.0
    z_base: float = (v_nom * v_nom) / 100.0
    vm_eq: float = 1.03
    va_eq: float = 0.04
    r_pu: float = 2.0 / z_base
    x_pu: float = 10.0 / z_base

    # Grid A: 2-bus grid with ExternalGrid Norton equivalent (no extra bus)
    grid_eg: dev.MultiCircuit = dev.MultiCircuit()
    b1_a: dev.Bus = dev.Bus(name="B1", Vnom=v_nom, is_slack=True)
    b2_a: dev.Bus = dev.Bus(name="B2", Vnom=v_nom)
    grid_eg.add_bus(b1_a)
    grid_eg.add_bus(b2_a)
    grid_eg.add_generator(b1_a, dev.Generator(name="G1", P=50.0, vset=1.0))
    grid_eg.add_line(dev.Line(bus_from=b1_a, bus_to=b2_a, name="L12", r=0.01, x=0.05))
    grid_eg.add_load(b2_a, dev.Load(name="L2", P=20.0, Q=5.0))
    grid_eg.add_external_grid(
        b2_a,
        dev.ExternalGrid(
            name="EG_NORTON",
            mode=ExternalGridMode.PV,
            Vm=vm_eq,
            Va=va_eq,
            r=r_pu,
            x=x_pu,
        ),
    )

    nc: NumericalCircuit = compile_numerical_circuit_at(circuit=grid_eg, t_idx=None)
    y_pu: complex = 1.0 / complex(r_pu, x_pu)
    i_eq_pu: complex = (vm_eq * np.exp(1j * va_eq)) * y_pu

    assert nc.bus_data.bus_types[1] == BusMode.PQ_tpe.value
    assert np.isclose(nc.bus_data.Y_shunt[1], y_pu)
    assert np.isclose(nc.bus_data.I_norton[1], i_eq_pu)

    # Grid B: 3-bus grid with explicit slack/voltage source bus behind series line r + jx
    grid_exp: dev.MultiCircuit = dev.MultiCircuit()
    b1_b: dev.Bus = dev.Bus(name="B1", Vnom=v_nom, is_slack=True)
    b2_b: dev.Bus = dev.Bus(name="B2", Vnom=v_nom)
    b3_b: dev.Bus = dev.Bus(name="B_src", Vnom=v_nom, Vm0=vm_eq, Va0=va_eq)
    grid_exp.add_bus(b1_b)
    grid_exp.add_bus(b2_b)
    grid_exp.add_bus(b3_b)
    grid_exp.add_generator(b1_b, dev.Generator(name="G1", P=50.0, vset=1.0))
    grid_exp.add_line(dev.Line(bus_from=b1_b, bus_to=b2_b, name="L12", r=0.01, x=0.05))
    grid_exp.add_load(b2_b, dev.Load(name="L2", P=20.0, Q=5.0))
    grid_exp.add_line(dev.Line(bus_from=b2_b, bus_to=b3_b, name="Z_eq", r=r_pu, x=x_pu))
    grid_exp.add_external_grid(
        b3_b,
        dev.ExternalGrid(name="SRC", mode=ExternalGridMode.VD, Vm=vm_eq, Va=va_eq),
    )

    res_eg = gce.power_flow(grid_eg)
    res_exp = gce.power_flow(grid_exp, gce.PowerFlowOptions(use_stored_guess=True))
    assert res_eg.converged
    assert res_exp.converged
    assert abs(abs(res_eg.voltage[1]) - abs(res_exp.voltage[1])) < 1e-6
    assert abs(np.angle(res_eg.voltage[1]) - np.angle(res_exp.voltage[1])) < 1e-6
    assert abs(res_eg.Sf[0].real - res_exp.Sf[0].real) < 1e-4
    assert abs(res_eg.Sf[0].imag - res_exp.Sf[0].imag) < 1e-4

    nc_copy: NumericalCircuit = nc.copy()
    assert np.allclose(nc_copy.bus_data.Y_shunt, nc.bus_data.Y_shunt)
    assert np.allclose(nc_copy.bus_data.I_norton, nc.bus_data.I_norton)

    islands: list[NumericalCircuit] = nc.split_into_islands()
    assert len(islands) == 1
    assert np.isclose(islands[0].bus_data.Y_shunt[1], y_pu)
    assert np.isclose(islands[0].bus_data.I_norton[1], i_eq_pu)
