# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import numpy as np
from VeraGridEngine.Utils.Sparse.sparse_array import SparseObjectArray
from VeraGridEngine.basic_structures import Vec, IntVec, CxVec, BoolVec, Logger
from VeraGridEngine.Utils.compare import compare_arr


class ActiveBranchData:
    """
    ControllableBranchData
    """

    __slots__ = (
        "nelm",
        "nbus",
        "is_controlled",
        "m_taps",
        "tau_taps",
        "tap_module",
        "tap_module_min",
        "tap_module_max",
        "tap_angle",
        "tap_angle_min",
        "tap_angle_max",
        "tap_module_control_mode",
        "tap_phase_control_mode",
        "tap_controlled_buses",
        "Pset",
        "Qset",
        "vset",
        "is_upfc",
        "upfc_qsh_min",
        "upfc_qsh_max",
        "upfc_vcr_max",
        "upfc_control_mode",
        "upfc_vcr",
        "is_tcsc",
        "tcsc_x_min",
        "tcsc_x_max",
        "tcsc_mode",
        "is_sssc",
        "sssc_vcr_max",
        "is_ipfc",
        "ipfc_vcr_max",
        "ipfc_control_mode",
        "ipfc_vcr",
        "ipfc_is_master",
        "ipfc_master_idx",
        "_any_pf_control",
    )

    def __init__(self, nelm: int, nbus: int):
        self.nelm: int = nelm
        self.nbus: int = nbus

        self.is_controlled: IntVec = np.zeros(self.nelm, dtype=int)

        self.m_taps = SparseObjectArray(n=self.nelm)
        self.tau_taps = SparseObjectArray(n=self.nelm)

        self.tap_module: Vec = np.ones(nelm, dtype=float)
        self.tap_module_min: Vec = np.full(nelm, fill_value=0.1, dtype=float)
        self.tap_module_max: Vec = np.full(nelm, fill_value=1.5, dtype=float)
        self.tap_angle: Vec = np.zeros(nelm, dtype=float)
        self.tap_angle_min: Vec = np.full(nelm, fill_value=-6.28, dtype=float)
        self.tap_angle_max: Vec = np.full(nelm, fill_value=6.28, dtype=float)
        self.tap_module_control_mode: IntVec = np.zeros(self.nelm, dtype=int)
        self.tap_phase_control_mode: IntVec = np.zeros(self.nelm, dtype=int)
        self.tap_controlled_buses: IntVec = np.zeros(self.nelm, dtype=int)

        self.Pset: Vec = np.zeros(nelm, dtype=float)  # always over the controlled side
        self.Qset: Vec = np.zeros(nelm, dtype=float)  # always over the controlled side
        self.vset: Vec = np.ones(nelm, dtype=float)  # always over the controlled side
        self.is_upfc: BoolVec = np.zeros(nelm, dtype=bool)
        self.upfc_qsh_min: Vec = np.full(nelm, -9999.0, dtype=float)
        self.upfc_qsh_max: Vec = np.full(nelm, 9999.0, dtype=float)
        self.upfc_vcr_max: Vec = np.full(nelm, 9999.0, dtype=float)
        self.upfc_control_mode: IntVec = np.zeros(nelm, dtype=int)
        self.upfc_vcr: CxVec = np.zeros(nelm, dtype=complex)
        self.is_tcsc: BoolVec = np.zeros(nelm, dtype=bool)
        self.tcsc_x_min: Vec = np.full(nelm, -0.05, dtype=float)
        self.tcsc_x_max: Vec = np.full(nelm, 0.1, dtype=float)
        self.tcsc_mode: IntVec = np.zeros(nelm, dtype=int)
        self.is_sssc: BoolVec = np.zeros(nelm, dtype=bool)
        self.sssc_vcr_max: Vec = np.full(nelm, 9999.0, dtype=float)
        self.is_ipfc: BoolVec = np.zeros(nelm, dtype=bool)
        self.ipfc_vcr_max: Vec = np.full(nelm, 9999.0, dtype=float)
        self.ipfc_control_mode: IntVec = np.zeros(nelm, dtype=int)
        self.ipfc_vcr: CxVec = np.zeros(nelm, dtype=complex)
        self.ipfc_is_master: BoolVec = np.ones(nelm, dtype=bool)
        self.ipfc_master_idx: IntVec = np.full(nelm, -1, dtype=int)

        self._any_pf_control = False

    @property
    def any_pf_control(self):
        """

        :return:
        """
        return self._any_pf_control

    @any_pf_control.setter
    def any_pf_control(self, value):
        self._any_pf_control = value

    def size(self) -> int:
        """
        Get size of the structure
        :return:
        """

        return self.nelm

    def slice(self, elm_idx: IntVec, bus_idx: IntVec,
              bus_map: IntVec, logger: Logger | None) -> ActiveBranchData:
        """
        Slice branch data by given indices
        :param elm_idx: array of branch indices
        :param bus_idx: array of bus indices
        :param bus_map: array of bus indices to re index main to island indices
        :param logger: Logger (optional)
        :return: new BranchData instance
        """

        data = ActiveBranchData(nelm=len(elm_idx), nbus=len(bus_idx))

        data.is_controlled = self.is_controlled[elm_idx]

        data.m_taps = self.m_taps.slice(elm_idx)
        data.tau_taps = self.tau_taps.slice(elm_idx)

        data.tap_module = self.tap_module[elm_idx]
        data.tap_module_min = self.tap_module_min[elm_idx]
        data.tap_module_max = self.tap_module_max[elm_idx]
        data.tap_angle = self.tap_angle[elm_idx]
        data.tap_angle_min = self.tap_angle_min[elm_idx]
        data.tap_angle_max = self.tap_angle_max[elm_idx]
        data.tap_phase_control_mode = self.tap_phase_control_mode[elm_idx]
        data.tap_module_control_mode = self.tap_module_control_mode[elm_idx]
        data.tap_controlled_buses = self.tap_controlled_buses[elm_idx]

        data.Pset = self.Pset[elm_idx]
        data.Qset = self.Qset[elm_idx]
        data.vset = self.vset[elm_idx]
        data.is_upfc = self.is_upfc[elm_idx]
        data.upfc_qsh_min = self.upfc_qsh_min[elm_idx]
        data.upfc_qsh_max = self.upfc_qsh_max[elm_idx]
        data.upfc_vcr_max = self.upfc_vcr_max[elm_idx]
        data.upfc_control_mode = self.upfc_control_mode[elm_idx]
        data.upfc_vcr = self.upfc_vcr[elm_idx]
        data.is_tcsc = self.is_tcsc[elm_idx]
        data.tcsc_x_min = self.tcsc_x_min[elm_idx]
        data.tcsc_x_max = self.tcsc_x_max[elm_idx]
        data.tcsc_mode = self.tcsc_mode[elm_idx]
        data.is_sssc = self.is_sssc[elm_idx]
        data.sssc_vcr_max = self.sssc_vcr_max[elm_idx]
        data.is_ipfc = self.is_ipfc[elm_idx]
        data.ipfc_vcr_max = self.ipfc_vcr_max[elm_idx]
        data.ipfc_control_mode = self.ipfc_control_mode[elm_idx]
        data.ipfc_vcr = self.ipfc_vcr[elm_idx]
        data.ipfc_is_master = self.ipfc_is_master[elm_idx]
        data.ipfc_master_idx = np.full(len(elm_idx), -1, dtype=int)
        if np.any(data.is_ipfc & (self.ipfc_master_idx[elm_idx] >= 0)):
            br_map: dict[int, int] = {int(orig): pos for pos, orig in enumerate(elm_idx)}
            for pos, orig_master in enumerate(self.ipfc_master_idx[elm_idx]):
                if orig_master >= 0:
                    data.ipfc_master_idx[pos] = br_map.get(int(orig_master), -1)

        data.any_pf_control = self.any_pf_control

        for k in range(data.nelm):
            if data.tap_controlled_buses[k] != 0:
                data.tap_controlled_buses[k] = bus_map[data.tap_controlled_buses[k]]
                if data.tap_controlled_buses[k] == -1:
                    if logger is not None:
                        logger.add_error(f"Branch {k}, is controlling a bus from another island ",
                                         value=data.tap_controlled_buses[k])

        return data

    def copy(self) -> ActiveBranchData:
        """

        :return:
        """
        data = ActiveBranchData(nelm=self.nelm, nbus=self.nbus)

        data.is_controlled = self.is_controlled.copy()

        data.m_taps = self.m_taps.copy()
        data.tau_taps = self.tau_taps.copy()

        data.tap_module = self.tap_module.copy()
        data.tap_module_min = self.tap_module_min.copy()
        data.tap_module_max = self.tap_module_max.copy()
        data.tap_angle = self.tap_angle.copy()
        data.tap_angle_min = self.tap_angle_min.copy()
        data.tap_angle_max = self.tap_angle_max.copy()
        data.tap_module_control_mode = self.tap_module_control_mode.copy()
        data.tap_phase_control_mode = self.tap_phase_control_mode.copy()
        data.tap_controlled_buses = self.tap_controlled_buses.copy()

        data.Pset = self.Pset.copy()
        data.Qset = self.Qset.copy()
        data.vset = self.vset.copy()
        data.is_upfc = self.is_upfc.copy()
        data.upfc_qsh_min = self.upfc_qsh_min.copy()
        data.upfc_qsh_max = self.upfc_qsh_max.copy()
        data.upfc_vcr_max = self.upfc_vcr_max.copy()
        data.upfc_control_mode = self.upfc_control_mode.copy()
        data.upfc_vcr = self.upfc_vcr.copy()
        data.is_tcsc = self.is_tcsc.copy()
        data.tcsc_x_min = self.tcsc_x_min.copy()
        data.tcsc_x_max = self.tcsc_x_max.copy()
        data.tcsc_mode = self.tcsc_mode.copy()
        data.is_sssc = self.is_sssc.copy()
        data.sssc_vcr_max = self.sssc_vcr_max.copy()
        data.is_ipfc = self.is_ipfc.copy()
        data.ipfc_vcr_max = self.ipfc_vcr_max.copy()
        data.ipfc_control_mode = self.ipfc_control_mode.copy()
        data.ipfc_vcr = self.ipfc_vcr.copy()
        data.ipfc_is_master = self.ipfc_is_master.copy()
        data.ipfc_master_idx = self.ipfc_master_idx.copy()

        data.any_pf_control = self.any_pf_control

        return data

    def remap(self, bus_map_arr: IntVec) -> None:
        """
        Remapping of the branch-controlled bus indices.
        :param bus_map_arr: array of old-to-new buses
        """
        for k in range(self.nelm):
            if self.is_controlled[k]:
                bus_idx = self.tap_controlled_buses[k]
                if bus_idx >= 0:
                    self.tap_controlled_buses[k] = bus_map_arr[bus_idx]

    @property
    def tap(self) -> CxVec:
        """

        :return:
        """
        return np.asarray(self.tap_module * np.exp(1.0j * self.tap_angle), dtype=np.complex128)

    def compare(self, other: "ActiveBranchData", tol: float, logger: Logger) -> None:
        """
        Compare active-branch fields used by NumericalCircuit.compare().
        """
        compare_arr(self.tap_module, other.tap_module, tol, 'BranchData', 'tap_module', logger)
        compare_arr(self.tap_angle, other.tap_angle, tol, 'BranchData', 'tap_angle', logger)
