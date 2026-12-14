# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.controls.elmcomp import ElmComp
from VeraGridEngine.IO.dgs.devices.controls.elmdsl import ElmDsl

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit







def generate_diesel_dsl_composite(dgs_grid: DgsCircuit, name: str, net_id: str) -> ElmComp:
    """
    Generate a diesel composite
    :param dgs_grid:
    :param name:
    :param net_id:
    :return:
    """
    elmcomp = ElmComp()
    elmcomp.ID = dgs_grid.new_id()
    elmcomp.loc_name = name
    elmcomp.fold_id = net_id

    for dsl_name in ["PSS/E COMP",
                     "PSS/E DEGOV1",
                     "PSS/E EXAC1"]:
        comp1 = ElmDsl()
        comp1.ID = dgs_grid.new_id()
        comp1.loc_name = dsl_name
        comp1.fold_id = elmcomp.ID
        dgs_grid.elmdsls.append(comp1)

    dgs_grid.elmcomps.append(elmcomp)

    return elmcomp


def generate_pv_dsl_composite(dgs_grid: DgsCircuit, name: str, net_id: str) -> ElmComp:
    """
    Generate a PV composite
    :param dgs_grid:
    :param name:
    :param net_id:
    :return:
    """
    elmcomp = ElmComp()
    elmcomp.ID = dgs_grid.new_id()
    elmcomp.loc_name = name
    elmcomp.fold_id = net_id

    for dsl_name in ["Active Power Reduction",
                     "Controller",
                     "DC Busbar and Capacitor",
                     "PV Array",
                     "Protection",
                     "Qreference",
                     "Solar Radiation",
                     "Temperature"]:
        comp1 = ElmDsl()
        comp1.ID = dgs_grid.new_id()
        comp1.loc_name = dsl_name
        comp1.fold_id = elmcomp.ID
        dgs_grid.elmdsls.append(comp1)

    dgs_grid.elmcomps.append(elmcomp)

    return elmcomp
