# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from typing import Tuple
import numpy as np
from scipy.sparse import csc_matrix, coo_matrix
import VeraGridEngine.Topology.topology as tp
from VeraGridEngine.Utils.Sparse.sparse_array import SparseObjectArray
from VeraGridEngine.basic_structures import Vec, CxVec, IntVec, StrVec, BoolVec, Logger
from VeraGridEngine.enumerations import ShuntControlMode
from VeraGridEngine.Utils.compare import compare_arr


class ShuntData:
    """
    ShuntData
    """

    __slots__ = (
        "nelm",
        "nbus",
        "names",
        "idtag",
        "active",
        "grounds_neutral",
        "conn",
        "control_mode_int",
        "Y",
        "Y3_star",
        "Y3_delta",
        "A_floating_star",
        "B_floating_star",
        "C_floating_star",
        "qmin",
        "qmax",
        "q_share",
        "q_droop",
        "q_droop_snom",
        "cost",
        "taps",
        "mttf",
        "mttr",
        "bus_idx",
        "controllable_bus_idx",
        "original_idx",
        "vset",
        "vmin",
        "vmax",
        "step",
        "g_steps",
        "b_steps",
        "is_statcom",
        "is_svc",
        "is_synchronous_compensator",
        "is_controlled",
        "qset",
        "snom",
        "r1",
        "x1",
        "r0",
        "x0",
        "r2",
        "x2",
        "h",
    )

    def __init__(self, nelm: int, nbus: int):
        """
        Shunt data arrays
        :param nelm: number of shunts
        :param nbus: number of buses
        """
        self.nelm: int = nelm
        self.nbus: int = nbus

        self.names: StrVec = np.empty(nelm, dtype=object)
        self.idtag: StrVec = np.empty(nelm, dtype=object)

        self.active: BoolVec = np.zeros(nelm, dtype=bool)
        self.grounds_neutral: BoolVec = np.zeros(nelm, dtype=bool)
        self.conn: IntVec = np.zeros(nelm, dtype=int)

        self.control_mode_int: IntVec = np.zeros(self.nelm, dtype=int)

        # TODO: Expose solved continuous-control susceptance/reactive output
        # through power-flow shunt_q; Y currently holds the compiled input.
        # TODO: Support constant-Q shunt targets with voltage-dependent B limits
        # here and in compilation; DGS currently uses a static-generator host.
        self.Y: CxVec = np.zeros(nelm, dtype=complex)

        # self.Y3_delta = np.zeros(self.nelm * 3, dtype=complex)
        self.Y3_star = np.zeros((self.nelm * 4, 4), dtype=complex)
        self.Y3_delta = np.zeros((self.nelm * 4), dtype=complex)

        self.A_floating_star = np.zeros(self.nelm, dtype=complex)
        self.B_floating_star = np.zeros(self.nelm, dtype=complex)
        self.C_floating_star = np.zeros(self.nelm, dtype=complex)

        self.qmin: Vec = np.zeros(nelm, dtype=float)
        self.qmax: Vec = np.zeros(nelm, dtype=float)
        self.q_share: Vec = np.zeros(nelm, dtype=float)
        # MVAr/p.u. for Qdroop, or percent when a legacy rating is set.
        self.q_droop: Vec = np.zeros(nelm, dtype=float)
        self.q_droop_snom: Vec = np.zeros(nelm, dtype=float)

        self.cost: Vec = np.zeros(nelm, dtype=float)

        self.taps = SparseObjectArray(n=self.nelm)

        # reliability
        self.mttf: Vec = np.zeros(nelm, dtype=float)
        self.mttr: Vec = np.zeros(nelm, dtype=float)

        self.bus_idx = np.zeros(nelm, dtype=int)
        self.controllable_bus_idx = np.zeros(nelm, dtype=int)

        self.original_idx: IntVec = np.zeros(nelm, dtype=int)
        self.vset: Vec = np.zeros(nelm, dtype=float)
        self.vmin: Vec = np.zeros(nelm, dtype=float)
        self.vmax: Vec = np.zeros(nelm, dtype=float)

        self.step = np.zeros(nelm, dtype=int)
        self.g_steps = SparseObjectArray(n=self.nelm)
        self.b_steps = SparseObjectArray(n=self.nelm)

        self.is_statcom: BoolVec = np.zeros(nelm, dtype=bool)
        self.is_svc: BoolVec = np.zeros(nelm, dtype=bool)
        self.is_synchronous_compensator: BoolVec = np.zeros(nelm, dtype=bool)
        self.is_controlled: BoolVec = np.zeros(nelm, dtype=bool)
        self.qset: Vec = np.zeros(nelm, dtype=float)
        self.snom: Vec = np.ones(nelm, dtype=float)
        self.r1: Vec = np.zeros(nelm, dtype=float)
        self.x1: Vec = np.full(nelm, 0.2, dtype=float)
        self.r0: Vec = np.zeros(nelm, dtype=float)
        self.x0: Vec = np.full(nelm, 0.1, dtype=float)
        self.r2: Vec = np.zeros(nelm, dtype=float)
        self.x2: Vec = np.full(nelm, 0.2, dtype=float)
        self.h: Vec = np.full(nelm, 1.5, dtype=float)

    def size(self) -> int:
        """
        Get size of the structure
        :return:
        """

        return self.nelm

    def slice(self, elm_idx: IntVec, bus_idx: IntVec, bus_map: IntVec) -> "ShuntData":
        """
        Slice shunt data by given indices
        :param elm_idx: array of branch indices
        :param bus_idx: array of bus indices
        :param bus_map: map from bus index to branch index
        :return: new ShuntData instance
        """

        data = ShuntData(nelm=len(elm_idx), nbus=len(bus_idx))

        data.names = self.names[elm_idx]
        data.idtag = self.idtag[elm_idx]

        data.active = self.active[elm_idx]
        data.grounds_neutral = self.grounds_neutral[elm_idx]
        data.conn = self.conn[elm_idx]

        data.control_mode_int = self.control_mode_int[elm_idx]

        data.Y = self.Y[elm_idx]

        elm_idx_4 = ((elm_idx * 4)[:, np.newaxis] + np.arange(4)).flatten()
        data.Y3_delta = self.Y3_delta[elm_idx_4]
        data.Y3_star = self.Y3_star[elm_idx_4]

        data.A_floating_star = self.A_floating_star[elm_idx]
        data.B_floating_star = self.B_floating_star[elm_idx]
        data.C_floating_star = self.C_floating_star[elm_idx]

        data.qmax = self.qmax[elm_idx]
        data.qmin = self.qmin[elm_idx]
        data.q_share = self.q_share[elm_idx]
        data.q_droop = self.q_droop[elm_idx]
        data.q_droop_snom = self.q_droop_snom[elm_idx]

        data.cost = self.cost[elm_idx]

        data.taps = self.taps.slice(elm_idx)

        data.mttf = self.mttf[elm_idx]
        data.mttr = self.mttr[elm_idx]

        data.bus_idx = self.bus_idx[elm_idx]
        data.controllable_bus_idx = self.controllable_bus_idx[elm_idx]

        # Remapping of the buses
        for k in range(data.nelm):
            data.bus_idx[k] = bus_map[data.bus_idx[k]]

            if data.bus_idx[k] == -1:
                data.active[k] = 0

            if data.controllable_bus_idx[k] > -1:
                data.controllable_bus_idx[k] = bus_map[data.controllable_bus_idx[k]]

        data.original_idx = elm_idx
        data.vset = self.vset[elm_idx]
        data.vmin = self.vmin[elm_idx]
        data.vmax = self.vmax[elm_idx]

        data.step = self.step[elm_idx]
        data.g_steps = self.g_steps.slice(elm_idx)
        data.b_steps = self.b_steps.slice(elm_idx)

        data.is_statcom = self.is_statcom[elm_idx]
        data.is_svc = self.is_svc[elm_idx]
        data.is_synchronous_compensator = self.is_synchronous_compensator[elm_idx]
        data.is_controlled = self.is_controlled[elm_idx]
        data.qset = self.qset[elm_idx]
        data.snom = self.snom[elm_idx]
        data.r1 = self.r1[elm_idx]
        data.x1 = self.x1[elm_idx]
        data.r0 = self.r0[elm_idx]
        data.x0 = self.x0[elm_idx]
        data.r2 = self.r2[elm_idx]
        data.x2 = self.x2[elm_idx]
        data.h = self.h[elm_idx]

        return data

    def remap(self, bus_map_arr: IntVec):
        """
        Remapping of the elm buses
        :param bus_map_arr: array of old-to-new buses
        """
        for k in range(self.nelm):
            i = self.bus_idx[k]
            self.bus_idx[k] = bus_map_arr[i]

            control_bus_idx = self.controllable_bus_idx[k]
            if control_bus_idx >= 0:
                self.controllable_bus_idx[k] = bus_map_arr[control_bus_idx]

    def copy(self) -> "ShuntData":
        """
        Get deep copy of this structure
        :return: new ShuntData instance
        """

        data = ShuntData(nelm=self.nelm, nbus=self.nbus)

        data.names = self.names.copy()
        data.idtag = self.idtag.copy()
        data.active = self.active.copy()
        data.grounds_neutral = self.grounds_neutral.copy()
        data.conn = self.conn.copy()
        data.control_mode_int = self.control_mode_int.copy()

        data.Y = self.Y.copy()
        data.Y3_star = self.Y3_star.copy()
        data.Y3_delta = self.Y3_delta.copy()

        data.A_floating_star = self.A_floating_star.copy()
        data.B_floating_star = self.B_floating_star.copy()
        data.C_floating_star = self.C_floating_star.copy()

        data.qmax = self.qmax.copy()
        data.qmin = self.qmin.copy()
        data.q_share = self.q_share.copy()
        data.q_droop = self.q_droop.copy()
        data.q_droop_snom = self.q_droop_snom.copy()

        data.cost = self.cost.copy()

        data.taps = self.taps.copy()

        data.mttf = self.mttf.copy()
        data.mttr = self.mttr.copy()

        data.bus_idx = self.bus_idx.copy()
        data.controllable_bus_idx = self.controllable_bus_idx.copy()

        data.original_idx = self.original_idx.copy()
        data.vset = self.vset.copy()
        data.vmin = self.vmin.copy()
        data.vmax = self.vmax.copy()

        data.step = self.step.copy()
        data.g_steps = self.g_steps.copy()
        data.b_steps = self.b_steps.copy()

        data.is_statcom = self.is_statcom.copy()
        data.is_svc = self.is_svc.copy()
        data.is_synchronous_compensator = self.is_synchronous_compensator.copy()
        data.is_controlled = self.is_controlled.copy()
        data.qset = self.qset.copy()
        data.snom = self.snom.copy()
        data.r1 = self.r1.copy()
        data.x1 = self.x1.copy()
        data.r0 = self.r0.copy()
        data.x0 = self.x0.copy()
        data.r2 = self.r2.copy()
        data.x2 = self.x2.copy()
        data.h = self.h.copy()

        return data

    def get_array_per_bus(self, arr: Vec) -> Vec:
        """
        Get generator array per bus
        :param arr:
        :return:
        """
        assert len(arr) == self.nelm
        return tp.sum_per_bus(nbus=self.nbus, bus_indices=self.bus_idx, magnitude=arr)

    def get_injections_per_bus(self) -> CxVec:
        """
        Get Injections per bus
        :return:
        """
        return tp.sum_per_bus_cx(nbus=self.nbus, bus_indices=self.bus_idx, magnitude=self.Y * self.active)

    def get_fix_injections_per_bus(self) -> CxVec:
        """
        Get fixed Injections per bus
        :return:
        """
        is_pv_control = self.control_mode_int == ShuntControlMode.Continuous.idx()
        return tp.sum_per_bus_cx(nbus=self.nbus, bus_indices=self.bus_idx,
                                 magnitude=self.Y * self.active * (1 - is_pv_control))

    def get_qmax_per_bus(self) -> Vec:
        """
        Get generator Qmax per bus
        :return:
        """
        return tp.sum_per_bus(nbus=self.nbus, bus_indices=self.bus_idx, magnitude=self.qmax * self.active)

    def get_qmin_per_bus(self) -> Vec:
        """
        Get generator Qmin per bus
        :return:
        """
        return tp.sum_per_bus(nbus=self.nbus, bus_indices=self.bus_idx, magnitude=self.qmin * self.active)

    def __len__(self) -> int:
        return self.nelm

    def compare(self, other: "ShuntData", tol: float, logger: Logger) -> None:
        """
        Compare shunt fields used by NumericalCircuit.compare().
        """
        compare_arr(self.active, other.active, tol, 'ShuntData', 'active', logger)
        compare_arr(self.Y, other.Y, tol, 'ShuntData', 'S', logger)
        compare_arr(self.get_injections_per_bus(), other.get_injections_per_bus(), tol,
                    'ShuntData', 'Injections per bus', logger)

    def get_bus_indices(self) -> IntVec:
        """
        Get the bus indices
        :return: array with the bus indices
        """
        return self.bus_idx

    def get_sync_comp_Yshunt(self, seq: int = 1) -> CxVec:
        """
        Obtain the sequence shunt admittance vector per bus for active synchronous compensators.
        :param seq: sequence (0, 1 or 2)
        :return: Complex admittance vector per bus
        """
        out: CxVec = np.zeros(self.nbus, dtype=complex)
        mask: BoolVec = self.active & self.is_synchronous_compensator & (self.bus_idx >= 0)
        if not np.any(mask):
            return out
        if seq == 0:
            z = self.r0[mask] + 1j * self.x0[mask]
        elif seq == 1:
            z = self.r1[mask] + 1j * self.x1[mask]
        elif seq == 2:
            z = self.r2[mask] + 1j * self.x2[mask]
        else:
            raise ValueError("Sequence must be 0, 1, 2")

        valid: BoolVec = np.isfinite(z) & (np.abs(z) > 1e-12)
        if np.any(valid):
            np.add.at(out, self.bus_idx[mask][valid], 1.0 / z[valid])
        return out

    def get_controllable_and_not_controllable_indices(self) -> Tuple[IntVec, IntVec]:
        """
        Get the indices of controllable generators
        :return: idx_controllable, idx_non_controllable
        """
        return (np.where(self.control_mode_int == ShuntControlMode.Continuous.idx())[0],
                np.where(self.control_mode_int != ShuntControlMode.Continuous.idx())[0])

    def get_C_bus_elm(self) -> csc_matrix:
        """
        Get the connectivity matrix
        :return: CSC matrix
        """
        # C_bus_elm = lil_matrix((self.nbus, self.nelm), dtype=int)
        # for k, i in enumerate(self.bus_idx):
        #     C_bus_elm[i, k] = 1
        # return C_bus_elm.tocsc()

        j = np.arange(self.nelm, dtype=int)
        data = np.ones(self.nelm, dtype=int)
        return coo_matrix((data, (self.bus_idx, j)), shape=(self.nbus, self.nelm), dtype=int).tocsc()
