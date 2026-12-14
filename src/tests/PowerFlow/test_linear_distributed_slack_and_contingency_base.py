# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import ContingencyMethod, ConverterControlType, SolverType


def test_dc_and_lacpf_distributed_slack_distributes_net_imbalance_in_pu() -> None:
    """
    Verify distributed slack in Linear (DC) and LACPF distributes only the net
    system imbalance in p.u. rather than total slack power in MW.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    b1: gce.Bus = gce.Bus(name="B1", Vnom=110.0, is_slack=True)
    b2: gce.Bus = gce.Bus(name="B2", Vnom=110.0)
    b3: gce.Bus = gce.Bus(name="B3", Vnom=110.0)
    grid.add_bus(b1)
    grid.add_bus(b2)
    grid.add_bus(b3)

    grid.add_generator(b1, gce.Generator(name="G1", P=100.0, Snom=100.0, vset=1.0))
    grid.add_generator(b2, gce.Generator(name="G2", P=50.0, Snom=100.0, vset=1.0))
    grid.add_load(b3, gce.Load(name="L3", P=170.0, Q=0.0))

    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="L12", r=0.0, x=0.05))
    grid.add_line(gce.Line(bus_from=b2, bus_to=b3, name="L23", r=0.0, x=0.05))
    grid.add_line(gce.Line(bus_from=b1, bus_to=b3, name="L13", r=0.0, x=0.05))

    # Total load = 170 MW, scheduled gen = 100 + 50 = 150 MW -> net imbalance = +20 MW.
    # Equal installed power (100 MVA each on B1 and B2) -> +10 MW at B1, +10 MW at B2.
    res_dc = gce.power_flow(
        grid,
        gce.PowerFlowOptions(solver_type=SolverType.Linear, distributed_slack=True),
    )
    assert res_dc.converged
    assert abs(res_dc.Sbus[0].real - 110.0) < 0.5
    assert abs(res_dc.Sbus[1].real - 60.0) < 0.5

    res_lacpf = gce.power_flow(
        grid,
        gce.PowerFlowOptions(solver_type=SolverType.LACPF, distributed_slack=True),
    )
    assert res_lacpf.converged
    assert abs(abs(res_lacpf.Sbus[0].real) - 110.0) < 0.5
    assert abs(abs(res_lacpf.Sbus[1].real) - 60.0) < 0.5


def test_linear_contingency_base_flows_match_linear_analysis_with_zip_inactive_hvdc_and_vsc() -> None:
    """
    Verify Linear contingency base flows match LinearAnalysis when ZIP loads,
    inactive HVDC links, active HVDC links, and VSCs are present.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    b1: gce.Bus = gce.Bus(name="B1", Vnom=220.0, is_slack=True)
    b2: gce.Bus = gce.Bus(name="B2", Vnom=220.0)
    b3: gce.Bus = gce.Bus(name="B3", Vnom=220.0)
    b_dc1: gce.Bus = gce.Bus(name="DC1", Vnom=320.0, is_dc=True)
    b_dc2: gce.Bus = gce.Bus(name="DC2", Vnom=320.0, is_dc=True)
    for b in (b1, b2, b3, b_dc1, b_dc2):
        grid.add_bus(b)

    grid.add_generator(b1, gce.Generator(name="G1", P=100.0, vset=1.0))
    grid.add_load(b3, gce.Load(name="L3", P=60.0, Ir=5.0, G=3.0, Q=10.0))

    l12 = gce.Line(bus_from=b1, bus_to=b2, name="L12", r=0.01, x=0.05, rate=200.0)
    l23 = gce.Line(bus_from=b2, bus_to=b3, name="L23", r=0.01, x=0.05, rate=200.0)
    l13 = gce.Line(bus_from=b1, bus_to=b3, name="L13", r=0.01, x=0.08, rate=200.0)
    grid.add_line(l12)
    grid.add_line(l23)
    grid.add_line(l13)

    grid.add_hvdc(gce.HvdcLine(bus_from=b1, bus_to=b2, name="HVDC_ACTIVE", Pset=25.0, active=True))
    grid.add_hvdc(gce.HvdcLine(bus_from=b1, bus_to=b3, name="HVDC_INACTIVE", Pset=80.0, active=False))

    grid.add_dc_line(gce.DcLine(bus_from=b_dc1, bus_to=b_dc2, name="DCL1", r=0.005))
    grid.add_vsc(
        gce.VSC(
            bus_from=b_dc1,
            bus_to=b1,
            name="VSC1",
            control1=ConverterControlType.Vm_ac,
            control1_val=1.0,
            control2=ConverterControlType.Vm_dc,
            control2_val=1.0,
        )
    )
    grid.add_vsc(
        gce.VSC(
            bus_from=b_dc2,
            bus_to=b2,
            name="VSC2",
            control1=ConverterControlType.Qac,
            control1_val=0.0,
            control2=ConverterControlType.Pac,
            control2_val=15.0,
        )
    )

    cg: gce.ContingencyGroup = gce.ContingencyGroup(name="CG1")
    grid.add_contingency_group(cg)
    grid.add_contingency(gce.Contingency(device=l12, prop="active", value=0, group=cg))

    lin_drv = gce.LinearAnalysisDriver(grid=grid, options=gce.LinearAnalysisOptions())
    lin_drv.run()

    con_opts = gce.ContingencyAnalysisOptions(
        contingency_method=ContingencyMethod.Linear,
        base_pf_options=gce.PowerFlowOptions(solver_type=SolverType.Linear),
        pf_options=gce.PowerFlowOptions(solver_type=SolverType.NR),
    )
    con_drv = gce.ContingencyAnalysisDriver(grid=grid, options=con_opts, scn_idx=0)
    con_drv.run()

    assert np.allclose(con_drv.results.Sf_base.real, lin_drv.results.Sf, atol=1e-6)
