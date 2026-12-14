# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Export UPFC controls and selected time/scenario profiles to pygslv."""

from __future__ import annotations

from VeraGridEngine.Compilers.Gslv.activation import pg, build_status_dict
from VeraGridEngine.Compilers.Gslv.common import fill_profile
from VeraGridEngine.Devices.Aggregation.branch_group import BranchGroup
from VeraGridEngine.Devices.Branches.upfc import UPFC
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.enumerations import UpfcControlMode


def add_upfcs(circuit: MultiCircuit,
              gslv_grid: "pg.MultiCircuit",
              bus_dict: dict[str, "pg.Bus"],
              branch_groups_dict: dict[BranchGroup, "pg.BranchGroup"],
              use_time_series: bool,
              n_time: int,
              time_indices: IntVec | None,
              scn_idx: int) -> None:
    """Export each controller without replacing its terminal-power equations.

    :param circuit: Source circuit.
    :param gslv_grid: Destination circuit.
    :param bus_dict: Converted buses indexed by source identifier.
    :param branch_groups_dict: Converted branch groups.
    :param use_time_series: Whether profiles are exported.
    :param n_time: Number of exported time steps.
    :param time_indices: Optional selection in the source time axis.
    :param scn_idx: Source scenario column.
    :return: None.
    """
    source: UPFC
    for source in circuit.upfc_devices:
        mode: pg.UpfcControlMode = (pg.UpfcControlMode.SeriesVoltage
            if source.control_mode == UpfcControlMode.SeriesVoltage else pg.UpfcControlMode.PowerFlow)
        target: pg.Upfc = pg.Upfc(
            nt=n_time, bus_from=bus_dict[source.bus_from.idtag], bus_to=bus_dict[source.bus_to.idtag],
            name=source.name, idtag=source.idtag, code=str(source.code), active=source.active,
            rs=source.R, xs=source.X, rp=source.Rsh, xp=source.Xsh,
            rs0=source.R0, xs0=source.X0, rp0=source.Rsh0, xp0=source.Xsh0,
            rs2=source.R2, xs2=source.X2, rp2=source.Rsh2, xp2=source.Xsh2,
            vp=source.Vsh, Pset=source.Pfset, Qset=source.Qfset,
            Qsh_min=source.Qsh_min, Qsh_max=source.Qsh_max, Vcr_max=source.Vcr_max,
            control_mode=mode, Vcr_mag=source.Vcr_mag, Vcr_angle=source.Vcr_angle,
            rate=source.rate, cost=source.Cost, monitor_loading=source.monitor_loading,
            contingency_factor=source.contingency_factor,
            protection_rating_factor=source.protection_rating_factor,
            mttf=source.mttf, mttr=source.mttr, capex=source.capex, opex=source.opex,
            build_status=build_status_dict[source.build_status])
        if source.group is None:
            pass
        else:
            target.group = branch_groups_dict[source.group]
        target.set_contingency_enabled_val(source.contingency_enabled)

        # Transfer whole selected profiles in the existing bulk boundary API.
        fill_profile(target.active, source.active_prof, use_time_series, time_indices,
                     n_time, source.active, scn_idx)
        fill_profile(target.rate, source.rate_prof, use_time_series, time_indices,
                     n_time, source.rate, scn_idx)
        fill_profile(target.cost, source.Cost_prof, use_time_series, time_indices,
                     n_time, source.Cost, scn_idx)
        fill_profile(target.contingency_factor, source.contingency_factor_prof, use_time_series,
                     time_indices, n_time, source.contingency_factor, scn_idx)
        fill_profile(target.protection_rating_factor, source.protection_rating_factor_prof,
                     use_time_series, time_indices, n_time, source.protection_rating_factor, scn_idx)
        fill_profile(target.Vsh_prof, source.Vsh_prof, use_time_series, time_indices,
                     n_time, source.Vsh, scn_idx)
        fill_profile(target.Pfset_prof, source.Pfset_prof, use_time_series, time_indices,
                     n_time, source.Pfset, scn_idx)
        fill_profile(target.Qfset_prof, source.Qfset_prof, use_time_series, time_indices,
                     n_time, source.Qfset, scn_idx)
        gslv_grid.add_upfc(target)
