# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import numpy as np
import pandas as pd
import timeit
from dataclasses import dataclass
from typing import Tuple, Union

# old: from scipy import sparse as sp
# old: from scipy.sparse import csc_matrix as csc
# old: from scipy.sparse import lil_matrix
# old: from VeraGridEngine.Utils.Sparse.csc import diags
from VeraGridEngine import ShuntControlMode
from VeraGridEngine.Utils.Sparse.csc_numba import (
    Csc,
    as_csc,
    csc_zeros,
    csc_from_coo,
    csc_diags_numba,
    csc_hstack_numba,
    csc_vstack_numba,
)
from VeraGridEngine.Compilers.circuit_to_data import NumericalCircuit
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import (compute_power, polar_to_rect)
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.enumerations import AcOpfMode, TapPhaseControl, TapModuleControl, ShuntControlMode
from VeraGridEngine.basic_structures import Vec, CxVec, IntVec, BoolVec, Logger
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import get_Sf, get_St
from VeraGridEngine.Simulations.OPF.NumericalMethods.newton_raphson_ips_fx import IpsSolution
from VeraGridEngine.Utils.Sparse.csc2 import CooAccumulator


@dataclass(slots=True)
class NonlinearOPFResults:
    """
    Numerical non linear OPF results
    """
    Va: Vec = None
    Vm: Vec = None
    S: CxVec = None
    Sf: CxVec = None
    St: CxVec = None
    loading: Vec = None
    Pg: Vec = None
    Qg: Vec = None
    Qsh: Vec = None
    Pcost: Vec = None
    load_power: Vec = None  # Solved load-like real power in MW, in circuit order.
    tap_module: Vec = None
    tap_phase: Vec = None
    hvdc_Pf: Vec = None
    hvdc_loading: Vec = None

    # AC/DC + VSC extension 
    vsc_Pt: Vec = None
    vsc_Qt: Vec = None
    vsc_Pf: Vec = None
    vsc_It: Vec = None
    vsc_loading: Vec = None

    lam_p: Vec = None
    lam_q: Vec = None
    sl_sf: Vec = None
    sl_st: Vec = None
    sl_vmax: Vec = None
    sl_vmin: Vec = None
    nodal_capacity: Vec = None
    error: float = None
    converged: bool = None
    iterations: int = None
    voltage: CxVec = None

    def initialize(self, nbus: int, nbr: int, nil: int, nsh: int, ng: int, nhvdc: int, ncap: int,
                   nvsc: int = 0):
        """
        Initialize the arrays
        :param nbus: number of buses
        :param nbr: number of branches
        :param nsh: number of controllable shunt elements
        :param ng: number of generators
        :param nhvdc: number of HVDCs
        :param ncap: number of nodal capacity nodes
        :param nvsc: number of VSCs
        """
        self.Va: Vec = np.zeros(nbus)
        self.Vm: Vec = np.zeros(nbus)
        self.S: CxVec = np.zeros(nbus, dtype=complex)
        self.Sf: CxVec = np.zeros(nbr, dtype=complex)
        self.St: CxVec = np.zeros(nbr, dtype=complex)
        self.loading: Vec = np.zeros(nbr)
        self.Pg: Vec = np.zeros(ng)
        self.Qg: Vec = np.zeros(ng)
        self.Qsh: Vec = np.zeros(nsh)
        self.Pcost: Vec = np.zeros(ng)
        self.tap_module: Vec = np.zeros(nbr)
        self.tap_phase: Vec = np.zeros(nbr)
        self.hvdc_Pf: Vec = np.zeros(nhvdc)
        self.hvdc_loading: Vec = np.zeros(nhvdc)
        self.vsc_Pt: Vec = np.zeros(nvsc)
        self.vsc_Qt: Vec = np.zeros(nvsc)
        self.vsc_Pf: Vec = np.zeros(nvsc)
        self.vsc_It: Vec = np.zeros(nvsc)
        self.vsc_loading: Vec = np.zeros(nvsc)
        self.error: float = 0.0
        self.converged: bool = False
        self.iterations: int = 0
        self.lam_p: Vec = np.zeros(nbus)
        self.lam_q: Vec = np.zeros(nbus)
        self.sl_sf: Vec = np.zeros(nil)
        self.sl_st: Vec = np.zeros(nil)
        self.sl_vmax: Vec = np.zeros(nbus)
        self.sl_vmin: Vec = np.zeros(nbus)
        self.nodal_capacity: Vec = np.zeros(ncap)
        self.voltage: CxVec = np.zeros(nbus, dtype=complex)

    def merge(self,
              other: "NonlinearOPFResults",
              bus_idx: IntVec,
              br_idx: IntVec,
              il_idx: IntVec,
              gen_idx: IntVec,
              hvdc_idx: IntVec,
              ncap_idx: IntVec,
              contshunt_idx: IntVec,
              acopf_mode,
              vsc_idx: IntVec = None):
        """

        :param other:
        :param bus_idx:
        :param br_idx:
        :param il_idx:
        :param gen_idx:
        :param hvdc_idx:
        :param ncap_idx:
        :param contshunt_idx:
        :param acopf_mode:
        :return:
        """
        self.Va[bus_idx] = other.Va
        self.Vm[bus_idx] = other.Vm
        self.voltage[bus_idx] = other.Vm * np.exp(1j * other.Va)
        self.S[bus_idx] = other.S
        self.Sf[br_idx] = other.Sf
        self.St[br_idx] = other.St
        self.loading[br_idx] = other.loading
        self.Pg[gen_idx] = other.Pg
        self.Qg[gen_idx] = other.Qg
        self.Qsh[contshunt_idx] = other.Qsh
        self.Pcost[gen_idx] = other.Pcost
        self.tap_module[br_idx] = other.tap_module
        self.tap_phase[br_idx] = other.tap_phase
        self.hvdc_Pf[hvdc_idx] = other.hvdc_Pf
        self.hvdc_loading[hvdc_idx] = other.hvdc_loading
        if vsc_idx is not None and len(vsc_idx):
            self.vsc_Pt[vsc_idx] = other.vsc_Pt
            self.vsc_Qt[vsc_idx] = other.vsc_Qt
            self.vsc_Pf[vsc_idx] = other.vsc_Pf
            self.vsc_It[vsc_idx] = other.vsc_It
            self.vsc_loading[vsc_idx] = other.vsc_loading
        self.lam_p[bus_idx] = other.lam_p
        self.lam_q[bus_idx] = other.lam_q

        if ncap_idx is not None:
            self.nodal_capacity[ncap_idx] = other.nodal_capacity

        if acopf_mode == AcOpfMode.ACOPFslacks:
            self.sl_sf[il_idx] = other.sl_sf
            self.sl_st[il_idx] = other.sl_st
            self.sl_vmax[bus_idx] = other.sl_vmax
            self.sl_vmin[bus_idx] = other.sl_vmin

    @property
    def V(self) -> CxVec:
        """
        Complex voltage
        :return: CxVec
        """
        return self.Vm * np.exp(1j * self.Va)


class NonLinearOptimalPfProblem:
    __slots__ = (
        "options",
        "nc",
        "logger",
        "optimize_nodal_capacity",
        "capacity_nodes_idx",
        "nodal_capacity_sign",
        "results",
        "Sbase",
        "from_idx",
        "to_idx",
        "indices",
        "slack",
        "k_m",
        "k_tau",
        "k_mtau",
        "slackgens",
        "Sd",
        "load_current_pu",
        "has_load_current",
        "has_exponential_load",
        "Pg_max",
        "Pg_min",
        "Qg_max",
        "Qg_min",
        "ngen",
        "id_sh",
        "sh_bus_idx",
        "nsh",
        "admittances",
        "Qsh_max",
        "Qsh_min",
        "Vm_max",
        "Vm_min",
        "id_Vm_min0",
        "id_Vm_max0",
        "pf",
        "tanmax",
        "pv",
        "pq",
        "nbr",
        "br_idx",
        "br_mon_idx",
        "gen_disp_idx",
        "gen_disp_idx_sh",
        "Cfmon",
        "Cfmon_t",
        "Ctmon",
        "Ctmon_t",
        "R",
        "X",
        "nbus",
        "n_slack",
        "ntapm",
        "ntapt",
        "npv",
        "npq",
        "n_br_mon",
        "n_gen_disp",
        "n_gen_disp_sh",
        "ind_gens",
        "gen_nondisp_idx",
        "gen_bus_idx",
        "Sg_undis",
        "rates",
        "rates2",
        "Va_max",
        "Va_min",
        "Ybus_indptr",
        "Ybus_cols",
        "Ybus_indices",
        "Ybus_diag_pos",
        "Cdispgen",
        "Cdispgen_t",
        "Cdispgen_sh",
        "Cdispgen_sh_t",
        "Inom",
        "c0",
        "c1",
        "c2",
        "objective_scale",
        "c0n",
        "c1n",
        "c2n",
        "Pg_case0",
        "Qg_case0",
        "tapm_max",
        "tapm_min",
        "tapt_max",
        "tapt_min",
        "all_tap_m",
        "all_tap_tau",
        "hvdc_nondisp_idx",
        "hvdc_disp_idx",
        "f_nd_hvdc",
        "t_nd_hvdc",
        "Pf_nondisp",
        "n_disp_hvdc",
        "f_disp_hvdc",
        "t_disp_hvdc",
        "P_hvdc_max",
        "nsl",
        "c_s",
        "c_v",
        "nslcap",
        "slcap0",
        "neq",
        "nineq",
        "Pg",
        "Qg",
        "Vm",
        "Va",
        "tap_m",
        "tap_tau",
        "Pfdc",
        # AC/DC + VSC extension
        "dc_bus_idx",
        "ac_bus_idx",
        "n_dc_bus",
        "return_bus_idx",
        "n_return_bus",
        "vsc_idx",
        "nvsc",
        "F_vsc",
        "T_vsc",
        "vsc_alpha1",
        "vsc_alpha2",
        "vsc_alpha3",
        "vsc_rate_pu",
        "vsc_lim_idx",
        "n_vsc_lim",
        "n_vsc_vars",
        "Pt_vsc",
        "Qt_vsc",
        "Pf_vsc",
        "It_vsc",
        "sl_vsc",
        "c_vsc",
        "n_sl_vsc",
        "lcc_idx",
        "n_lcc",
        "vsc_only_idx",
        "lcc_F",
        "lcc_T",
        "lcc_d",
        "lcc_is_rect",
        "lcc_ku",
        "lcc_kr",
        "lcc_kx",
        "lcc_kq",
        "lcc_kloss",
        "lcc_ang_min",
        "lcc_ang_max",
        "lcc_mu_min",
        "lcc_mu_max",
        "alpha_lcc",
        "mu_lcc",
        "_return_keep_diag",
        "_return_pin_mat",
        "_dc_keep_diag",
        "_dc_pin_mat",
        "_GS_vsc_const",
        "_Hx_vsc_lcc_tail",
        "sl_sf",
        "sl_st",
        "sl_vmax",
        "sl_vmin",
        "slcap",
        "x0",
        "NV",
        "V",
        "Scalc",
        "allSf",
        "allSt",
        "Sf",
        "St",
        "Sf2",
        "St2",
    )

    def __init__(self,
                 nc: NumericalCircuit,
                 options: OptimalPowerFlowOptions,
                 logger: Logger,
                 pf_init: bool = True,
                 Sbus_pf: Union[CxVec, None] = None,
                 voltage_pf: Union[CxVec, None] = None,
                 optimize_nodal_capacity: bool = False,
                 nodal_capacity_sign: float = 1.0,
                 capacity_nodes_idx: Union[IntVec, None] = None,
                 ):

        self.options = options
        self.nc = nc
        self.logger = logger
        self.optimize_nodal_capacity = optimize_nodal_capacity
        self.capacity_nodes_idx = capacity_nodes_idx
        self.nodal_capacity_sign = nodal_capacity_sign
        self.results = NonlinearOPFResults()

        # Parameters

        self.Sbase = nc.Sbase
        self.from_idx = nc.passive_branch_data.F
        self.to_idx = nc.passive_branch_data.T

        self.indices = nc.get_simulation_indices(Sbus=Sbus_pf)
        self.slack = self.indices.vd
        self.k_m = np.zeros(0, dtype=int)
        self.k_tau = np.zeros(0, dtype=int)
        self.k_mtau = np.zeros(0, dtype=int)
        self.analyze_branch_controls()

        # np.isin (not ==) so this works for >1 slack bus, which AC/DC grids need
        # For the single-slack case this is identical to the previous behaviour
        self.slackgens = np.flatnonzero(np.isin(self.nc.generator_data.get_bus_indices(), self.slack))

        self.Sd = - nc.load_data.get_injections_per_bus() / self.Sbase
        self.load_current_pu: CxVec = -nc.load_data.get_current_injections_per_bus() / self.Sbase
        self.has_load_current: bool = bool(np.any(self.load_current_pu))
        self.has_exponential_load: bool = bool(nc.load_data.exp_load_idx.size)

        if optimize_nodal_capacity:
            self.Pg_max = nc.generator_data.p / self.Sbase
            self.Pg_min = nc.generator_data.p / self.Sbase
        else:
            self.Pg_max = nc.generator_data.pmax / self.Sbase
            self.Pg_min = nc.generator_data.pmin / self.Sbase

        self.Pg_max[self.slackgens] = nc.generator_data.pmax[self.slackgens] / self.Sbase
        self.Pg_min[self.slackgens] = nc.generator_data.pmin[self.slackgens] / self.Sbase
        self.Qg_max = nc.generator_data.qmax / self.Sbase
        self.Qg_min = nc.generator_data.qmin / self.Sbase

        self.ngen = len(self.Pg_max)

        # Shunt elements are treated as generators with fixed P.
        # As such, their limits are added in the generator limits array.

        is_facts_shunt = (
            nc.shunt_data.is_statcom
            | nc.shunt_data.is_svc
            | nc.shunt_data.is_synchronous_compensator
        )
        is_continuous_shunt = (
            (nc.shunt_data.control_mode_int == ShuntControlMode.Continuous.idx())
            | (is_facts_shunt & nc.shunt_data.active & nc.shunt_data.is_controlled)
        ) & nc.shunt_data.active
        self.id_sh = np.where(is_continuous_shunt)[0]
        self.sh_bus_idx = nc.shunt_data.get_bus_indices()[self.id_sh]
        self.nsh = len(self.id_sh)

        # Uncontrolled active FACTS shunts contribute their fixed reactive setpoint.
        uncontrolled_facts_idx: IntVec = np.where(
            is_facts_shunt & nc.shunt_data.active & (~nc.shunt_data.is_controlled)
        )[0]
        uncontrolled_buses: IntVec = nc.shunt_data.bus_idx[uncontrolled_facts_idx]
        # add.at preserves contributions from colocated devices. The compiled
        # bus count is already available here; self.nbus is initialized later.
        valid_fixed: BoolVec = (uncontrolled_buses >= 0) & (uncontrolled_buses < nc.nbus)
        np.add.at(self.Sd, uncontrolled_buses[valid_fixed],
                  -1j * nc.shunt_data.qset[uncontrolled_facts_idx[valid_fixed]])

        # The OPF surrogate replaces reactive injection only. Preserve the fixed
        # conductance load while excluding B from Ybus, then restore source data.
        if self.nsh > 0:
            orig_shunt_y = nc.shunt_data.Y[self.id_sh].copy()
            nc.shunt_data.Y[self.id_sh] = orig_shunt_y.real + 0j
            self.admittances = nc.get_admittance_matrices()
            nc.shunt_data.Y[self.id_sh] = orig_shunt_y
        else:
            self.admittances = nc.get_admittance_matrices()

        # ZIP load admittances are stored as consumption; add them to the
        # network diagonal so the existing sparse voltage derivatives apply.
        load_admittance: CxVec = -nc.load_data.get_admittance_injections_per_bus() / self.Sbase
        if np.any(load_admittance):
            self.admittances.Yshunt_bus = self.admittances.Yshunt_bus + load_admittance
            # old: self.admittances.Ybus = self.admittances.Ybus + sp.diags(load_admittance, format="csc")
            ybus_updated: Csc = as_csc(self.admittances.Ybus) + csc_diags_numba(load_admittance)
            self.admittances.Ybus.data = ybus_updated.data
            self.admittances.Ybus.indices = ybus_updated.indices
            self.admittances.Ybus.indptr = ybus_updated.indptr
        else:
            pass

        facts_selected = is_facts_shunt[self.id_sh]
        # Ordinary continuous banks compile consumption-side Q = -B, while
        # their OPF generator surrogate uses positive reactive injections.
        # FACTS limits already use their injection-side per-unit convention.
        self.Qsh_max = np.where(
            facts_selected,
            nc.shunt_data.qmax[self.id_sh],
            -nc.shunt_data.qmin[self.id_sh] / self.Sbase,
        )
        self.Qsh_min = np.where(
            facts_selected,
            nc.shunt_data.qmin[self.id_sh],
            -nc.shunt_data.qmax[self.id_sh] / self.Sbase,
        )

        self.Pg_max = np.r_[self.Pg_max, np.zeros(self.nsh)]
        self.Pg_min = np.r_[self.Pg_min, np.zeros(self.nsh)]

        self.Qg_max = np.r_[self.Qg_max, self.Qsh_max]
        self.Qg_min = np.r_[self.Qg_min, self.Qsh_min]

        self.Vm_max = nc.bus_data.Vmax
        self.Vm_min = nc.bus_data.Vmin

        self.id_Vm_min0 = np.where(self.Vm_min == 0)[0]

        if len(self.id_Vm_min0) != 0:
            for i in self.id_Vm_min0:
                self.logger.add_warning('Lower voltage limits are set to 0. Correcting to 0.9 p.u.',
                                        device="Bus " + str(i))
                self.Vm_min[self.id_Vm_min0] = 0.9

        self.id_Vm_max0 = np.where(self.Vm_max < self.Vm_min)[0]

        if len(self.id_Vm_max0) != 0:
            for i in self.id_Vm_max0:
                self.logger.add_warning('Upper voltage limits are set lower to the lower limit. Correcting to 1.1 p.u.',
                                        device="Bus " + str(i))
                self.Vm_max[self.id_Vm_max0] = 1.1

        self.pf = nc.generator_data.get_pf()
        self.tanmax = ((1 - self.pf ** 2) ** (1 / 2)) / (self.pf + 1e-15)

        self.pv = np.flatnonzero(self.Vm_max == self.Vm_min)
        self.pq = np.flatnonzero(self.Vm_max != self.Vm_min)

        # AC/DC + VSC/LCC extension ---------------------------------------------------------
        # DC buses: identified by the is_dc flag. Their voltage angle is meaningless, so the
        # imaginary nodal-balance row is replaced by Va[dc] = 0 in update()
        is_dc = np.asarray(nc.bus_data.is_dc, dtype=bool)
        self.dc_bus_idx = np.flatnonzero(is_dc)
        self.ac_bus_idx = np.flatnonzero(~is_dc)
        self.n_dc_bus = len(self.dc_bus_idx)

        # Grounded / metallic-return DC buses (e.g. F_dcn): pin Vm[return] = 1e-8 and
        # replace their degenerate P-balance row with Vm[return] - 1e-8 = 0.
        is_return = np.asarray(nc.bus_data.is_grounded != 0, dtype=bool).copy()
        if nc.converter_data.nelm > 0:
            adj_dc: dict[int, list[int]] = {}
            F_pb = nc.passive_branch_data.F
            T_pb = nc.passive_branch_data.T
            dc_pb = nc.passive_branch_data.dc
            for kb in np.flatnonzero(dc_pb != 0):
                fb, tb = int(F_pb[kb]), int(T_pb[kb])
                adj_dc.setdefault(fb, []).append(tb)
                adj_dc.setdefault(tb, []).append(fb)
            visited_dc = np.zeros(nc.nbus, dtype=bool)
            seeds_dc = [int(b) for b in nc.converter_data.F_dcn if b >= 0] + list(np.flatnonzero(is_return & is_dc))
            for seed in seeds_dc:
                if not visited_dc[seed] and is_dc[seed]:
                    stack = [seed]
                    visited_dc[seed] = True
                    while stack:
                        u = stack.pop()
                        is_return[u] = True
                        for w in adj_dc.get(u, ()):
                            if not visited_dc[w] and is_dc[w]:
                                visited_dc[w] = True
                                stack.append(w)
        self.return_bus_idx = np.flatnonzero(is_return)
        self.n_return_bus = len(self.return_bus_idx)
        if self.n_return_bus:
            self.pv = np.setdiff1d(self.pv, self.return_bus_idx)
            self.pq = np.setdiff1d(self.pq, self.return_bus_idx)
            self.Vm_min[self.return_bus_idx] = 1e-8
            self.Vm_max[self.return_bus_idx] = 1e-8

        # Converters: partition into VSC (lcc_mode == 0) and LCC (lcc_mode != 0).
        self.nvsc = int(nc.converter_data.nelm)
        self.vsc_idx = np.arange(self.nvsc, dtype=int)
        self.F_vsc = np.asarray(nc.converter_data.F, dtype=int)
        self.T_vsc = np.asarray(nc.converter_data.T, dtype=int)
        self.vsc_alpha1 = np.asarray(nc.converter_data.alpha1, dtype=float)
        self.vsc_alpha2 = np.asarray(nc.converter_data.alpha2, dtype=float)
        self.vsc_alpha3 = np.asarray(nc.converter_data.alpha3, dtype=float)
        self.vsc_rate_pu = np.asarray(nc.converter_data.rates, dtype=float) / self.Sbase
        self.vsc_lim_idx = np.flatnonzero(self.vsc_rate_pu > 0.0)
        self.n_vsc_lim = len(self.vsc_lim_idx)
        # In ACOPFslacks mode the VSC current limit gets a soft slack
        if options.acopf_mode == AcOpfMode.ACOPFslacks:
            self.n_sl_vsc = self.n_vsc_lim
            self.c_vsc = np.full(self.n_vsc_lim, 100.0)
        else:
            self.n_sl_vsc = 0
            self.c_vsc = np.zeros(0)

        cd = nc.converter_data
        self.lcc_idx = np.flatnonzero(cd.lcc_mode != 0)
        self.n_lcc = len(self.lcc_idx)
        self.vsc_only_idx = np.flatnonzero(cd.lcc_mode == 0)
        if self.n_lcc:
            self.lcc_F = np.asarray(cd.F[self.lcc_idx], dtype=int)
            self.lcc_T = np.asarray(cd.T[self.lcc_idx], dtype=int)
            self.lcc_d = np.asarray(cd.lcc_mode[self.lcc_idx] * cd.lcc_pole[self.lcc_idx], dtype=float)
            self.lcc_is_rect = np.asarray(cd.lcc_mode[self.lcc_idx] > 0, dtype=bool)
            vnom_f = nc.bus_data.Vnom[self.lcc_F]
            vnom_t = nc.bus_data.Vnom[self.lcc_T]
            u_factor = vnom_t * cd.lcc_ratio[self.lcc_idx] / cd.lcc_tap[self.lcc_idx]
            x_lcc = cd.lcc_reactance[self.lcc_idx]
            r_lcc = cd.lcc_resistance[self.lcc_idx]
            n_br = cd.lcc_bridges[self.lcc_idx]
            self.lcc_ku = n_br * (3.0 * np.sqrt(2.0) / np.pi) * u_factor / vnom_f
            self.lcc_kr = n_br * (3.0 * x_lcc / np.pi + 2.0 * r_lcc) * self.Sbase / (vnom_f ** 2)
            self.lcc_kx = np.sqrt(2.0) * x_lcc * self.Sbase / (u_factor * vnom_f)
            self.lcc_kq = 3.0 * n_br * (u_factor ** 2) / (4.0 * np.pi * x_lcc * self.Sbase)
            self.lcc_kloss = 2.0 * n_br * r_lcc * self.Sbase / (vnom_f ** 2)
            self.lcc_ang_min = np.maximum(cd.lcc_angle_min[self.lcc_idx], 1e-3)
            self.lcc_ang_max = np.maximum(cd.lcc_angle_max[self.lcc_idx], self.lcc_ang_min + 1e-3)
            self.lcc_mu_min = np.full(self.n_lcc, 1e-4)
            self.lcc_mu_max = np.full(self.n_lcc, 0.5 * np.pi)
        else:
            self.lcc_F = np.zeros(0, dtype=int)
            self.lcc_T = np.zeros(0, dtype=int)
            self.lcc_d = np.zeros(0)
            self.lcc_is_rect = np.zeros(0, dtype=bool)
            self.lcc_ku = np.zeros(0)
            self.lcc_kr = np.zeros(0)
            self.lcc_kx = np.zeros(0)
            self.lcc_kq = np.zeros(0)
            self.lcc_kloss = np.zeros(0)
            self.lcc_ang_min = np.zeros(0)
            self.lcc_ang_max = np.zeros(0)
            self.lcc_mu_min = np.zeros(0)
            self.lcc_mu_max = np.zeros(0)

        # New variables appended at the end of x: Pt, Qt, Pf, It (4*nvsc) + sl_vsc + 2*n_lcc (alpha, mu)
        self.n_vsc_vars = 4 * self.nvsc + self.n_sl_vsc + 2 * self.n_lcc

        # DC has no reactive power: set Q = 0 for dispatchable generators sitting on DC buses
        if self.n_dc_bus and self.ngen:
            gen_is_dc = is_dc[nc.generator_data.get_bus_indices()]
            dc_gen = np.flatnonzero(gen_is_dc)
            if len(dc_gen):
                self.Qg_max[dc_gen] = 0.0
                self.Qg_min[dc_gen] = 0.0
        # --------------------------------------------------------------------------------------

        # Check the active elements and their operational limits.
        self.nbr = nc.passive_branch_data.nelm
        self.br_idx = np.arange(self.nbr)
        self.br_mon_idx = nc.passive_branch_data.get_monitor_enabled_indices()
        self.gen_disp_idx = nc.generator_data.get_dispatchable_active_indices()
        self.gen_disp_idx_sh = np.r_[self.gen_disp_idx, np.arange(self.ngen, self.ngen + self.nsh)]
        self.Cfmon = as_csc(nc.passive_branch_data.monitored_Cf(self.br_mon_idx))
        self.Cfmon_t = self.Cfmon.T
        self.Ctmon = as_csc(nc.passive_branch_data.monitored_Ct(self.br_mon_idx))
        self.Ctmon_t = self.Ctmon.T

        self.R = nc.passive_branch_data.R
        self.X = nc.passive_branch_data.X

        # Sizing of the problem
        self.nbus = nc.bus_data.nbus
        self.n_slack = len(self.slack)
        self.ntapm = len(self.k_m)
        self.ntapt = len(self.k_tau)
        self.npv = len(self.pv)
        self.npq = len(self.pq)
        self.n_br_mon = len(self.br_mon_idx)
        self.n_gen_disp = len(self.gen_disp_idx)
        self.n_gen_disp_sh = self.n_gen_disp + self.nsh

        self.ind_gens = np.arange(len(self.Pg_max))
        self.gen_nondisp_idx = nc.generator_data.get_non_dispatchable_indices()
        self.gen_bus_idx = np.r_[self.nc.generator_data.get_bus_indices(), self.sh_bus_idx]
        self.Sg_undis = (nc.generator_data.get_injections() / self.Sbase)[self.gen_nondisp_idx]
        self.rates = nc.passive_branch_data.rates / self.Sbase  # Line loading limits. If the grid is not well conditioned, add constant value (i.e. +100)
        self.rates2 = np.power(self.rates[self.br_mon_idx], 2.0)
        self.Va_max = nc.bus_data.angle_max  # This limits are not really used as of right now.
        self.Va_min = nc.bus_data.angle_min

        # Relevant ids
        self.Ybus_indptr = self.admittances.Ybus.indptr
        self.Ybus_cols, self.Ybus_indices = self.admittances.Ybus.nonzero()

        # positions of the diagonal in the CSC scheme
        self.Ybus_diag_pos = np.where(self.Ybus_indices == self.Ybus_cols)[0]

        # old: self.Cdispgen = csc_matrix((np.ones(self.n_gen_disp), ...), shape=(self.nbus, self.n_gen_disp))
        self.Cdispgen = csc_from_coo(
            self.nbus,
            self.n_gen_disp,
            self.gen_bus_idx[self.gen_disp_idx],
            np.arange(self.n_gen_disp, dtype=np.int32),
            np.ones(self.n_gen_disp, dtype=np.float64),
            dtype=np.float64,
        )
        self.Cdispgen_t = self.Cdispgen.T

        # old: self.Cdispgen_sh = csc_matrix((np.ones(self.n_gen_disp_sh), ...), shape=(self.nbus, self.n_gen_disp_sh))
        self.Cdispgen_sh = csc_from_coo(
            self.nbus,
            self.n_gen_disp_sh,
            self.gen_bus_idx[self.gen_disp_idx_sh],
            np.arange(self.n_gen_disp_sh, dtype=np.int32),
            np.ones(self.n_gen_disp_sh, dtype=np.float64),
            dtype=np.float64,
        )
        self.Cdispgen_sh_t = self.Cdispgen_sh.T

        self.Inom = nc.generator_data.snom[self.gen_disp_idx] / self.Sbase

        self.c0 = np.r_[nc.generator_data.cost_0[self.gen_disp_idx], np.zeros(self.nsh)]
        self.c1 = np.r_[nc.generator_data.cost_1[self.gen_disp_idx], np.zeros(self.nsh)]
        self.c2 = np.r_[nc.generator_data.cost_2[self.gen_disp_idx], np.zeros(self.nsh)]
        # Large PGLIB cases benefit from a slightly stronger objective scaling to
        # keep the economic gradient visible in the KKT system, while the smaller
        # regression fixtures are more stable with the historical factor.
        self.objective_scale = 1e-3 if self.nbus >= 1000 else 1e-4

        self.c0n = nc.generator_data.cost_0[self.gen_nondisp_idx]
        self.c1n = nc.generator_data.cost_1[self.gen_nondisp_idx]
        self.c2n = nc.generator_data.cost_2[self.gen_nondisp_idx]
        self.Pg_case0 = np.r_[nc.generator_data.p[self.gen_disp_idx] / self.Sbase, np.zeros(self.nsh)]
        self.Qg_case0 = np.r_[nc.generator_data.q[self.gen_disp_idx] / self.Sbase, np.zeros(self.nsh)]

        # Transformer operational limits
        self.tapm_max = nc.active_branch_data.tap_module_max[self.k_m]
        self.tapm_min = nc.active_branch_data.tap_module_min[self.k_m]
        self.tapt_max = nc.active_branch_data.tap_angle_max[self.k_tau]
        self.tapt_min = nc.active_branch_data.tap_angle_min[self.k_tau]

        # We grab all tapm even when uncontrolled since the indexing is needed
        self.all_tap_m = nc.active_branch_data.tap_module
        # if the tapt of the same trafo is variable.
        # We grab all tapt even when uncontrolled since the indexing is needed if
        self.all_tap_tau = nc.active_branch_data.tap_angle
        # the tapm of the same trafo is variable.

        # TODO: Simplify this using a method in the hvdc_data class
        self.hvdc_nondisp_idx = np.where(nc.hvdc_data.dispatchable == 0)[0]
        self.hvdc_disp_idx = np.where(nc.hvdc_data.dispatchable == 1)[0]

        self.f_nd_hvdc = nc.hvdc_data.F[self.hvdc_nondisp_idx]
        self.t_nd_hvdc = nc.hvdc_data.T[self.hvdc_nondisp_idx]
        # Device orders/ratings are MW; nonlinear balance variables and limits are per unit.
        self.Pf_nondisp = nc.hvdc_data.Pset[self.hvdc_nondisp_idx] / self.Sbase

        self.n_disp_hvdc = len(self.hvdc_disp_idx)
        self.f_disp_hvdc = nc.hvdc_data.F[self.hvdc_disp_idx]
        self.t_disp_hvdc = nc.hvdc_data.T[self.hvdc_disp_idx]
        self.P_hvdc_max = nc.hvdc_data.rates[self.hvdc_disp_idx] / self.Sbase

        if options.acopf_mode == AcOpfMode.ACOPFslacks:
            self.nsl = 2 * self.npq + 2 * self.n_br_mon
            # Slack relaxations for constraints

            # Cost squared since the slack is also squared
            self.c_s = nc.passive_branch_data.overload_cost[self.br_mon_idx] + 0.1
            self.c_v = nc.bus_data.cost_v[self.pq] + 0.1

        else:
            self.nsl = 0
            self.c_s = np.zeros(0)
            self.c_v = np.zeros(0)

        if optimize_nodal_capacity:
            self.nslcap = len(capacity_nodes_idx)
            self.slcap0 = np.zeros(self.nslcap)

        else:
            self.nslcap = 0
            self.slcap0 = np.zeros(0)

        # +2*nvsc equalities: converter loss + current-definition, +3*n_lcc: bridge + overlap + reactive
        self.neq = 2 * self.nbus + self.n_slack + self.npv + 2 * self.nvsc + 3 * self.n_lcc

        # +1*nvsc (It >= 0) inequality
        # +1*n_vsc_lim (It <= rate/Sbase) inequality
        # +1*n_sl_vsc (sl_vsc >= 0) inequality
        # +5*n_lcc (unidirectional flow, mu_min, mu_max, ang_min, ang_max)
        n_vsc_ineq = self.nvsc + self.n_vsc_lim + self.n_sl_vsc + 5 * self.n_lcc
        if options.ips_control_q_limits:
            self.nineq = (2 * self.n_br_mon + 2 * self.npq + self.n_gen_disp + 4 * self.n_gen_disp_sh + 2 * self.ntapm
                          + 2 * self.ntapt + 2 * self.n_disp_hvdc + self.nsl + self.nslcap + n_vsc_ineq)
        else:
            # No Reactive constraint (power curve)
            self.nineq = (2 * self.n_br_mon + 2 * self.npq + 4 * self.n_gen_disp_sh + 2 * self.ntapm + 2 * self.ntapt
                          + 2 * self.n_disp_hvdc + self.nsl + self.nslcap + n_vsc_ineq)

        # Variables

        if pf_init:
            # Keep the PF voltage state when available, but seed generator
            # outputs from the benchmark case data. Sharing a bus net injection
            # equally across co-located generators destroys the original MATPOWER
            # dispatch pattern and is especially harmful on large PEGASE cases.
            self.Pg = self.Pg_case0.copy()
            self.Qg = self.Qg_case0.copy()
            self.Vm = np.abs(voltage_pf)
            self.Va = np.angle(voltage_pf)
            self.tap_m = nc.active_branch_data.tap_module[self.k_m]
            self.tap_tau = nc.active_branch_data.tap_angle[self.k_tau]
            self.Pfdc = nc.hvdc_data.Pset[self.hvdc_disp_idx] / self.Sbase

            # A non-converged PF seed can still point to the right basin, but its
            # raw state may sit far outside the OPF box constraints. Clamp the
            # primal initialization back into the feasible bounds before the IPS
            # barrier variables are constructed.
            self.Pg[:self.n_gen_disp] = np.clip(self.Pg[:self.n_gen_disp],
                                                self.Pg_min[self.gen_disp_idx],
                                                self.Pg_max[self.gen_disp_idx])
            self.Qg[:self.n_gen_disp] = np.clip(self.Qg[:self.n_gen_disp],
                                                self.Qg_min[self.gen_disp_idx],
                                                self.Qg_max[self.gen_disp_idx])
            self.Vm = np.clip(self.Vm, self.Vm_min, self.Vm_max)
            self.tap_m = np.clip(self.tap_m, self.tapm_min, self.tapm_max)
            self.tap_tau = np.clip(self.tap_tau, self.tapt_min, self.tapt_max)

            if self.n_disp_hvdc:
                self.Pfdc = np.clip(self.Pfdc,
                                    -self.P_hvdc_max,
                                    self.P_hvdc_max)
            else:
                pass

        else:
            # The MATPOWER/PGLIB files already carry a meaningful generator
            # dispatch. Use that as the primal seed instead of midpoint values,
            # which are often far from the feasible AC basin on large cases.
            self.Pg = self.Pg_case0.copy()
            self.Qg = self.Qg_case0.copy()
            ref_angle = np.angle(nc.bus_data.Vbus[self.slack[0]]) if self.n_slack else 0.0
            # Match MATPOWER/MIPS interior initialization: start from a flat angle
            # profile instead of inheriting a stressed network state.
            self.Va = np.full(self.nbus, ref_angle)
            self.Vm = (self.Vm_max + self.Vm_min) / 2
            self.tap_m = nc.active_branch_data.tap_module[self.k_m]
            self.tap_tau = nc.active_branch_data.tap_angle[self.k_tau]
            self.Pfdc = np.zeros(self.n_disp_hvdc)

            # The case-file generator seed can still sit outside the OPF box on
            # stressed benchmarks. Clamp it before constructing the IPS state.
            self.Pg[:self.n_gen_disp] = np.clip(self.Pg[:self.n_gen_disp],
                                                self.Pg_min[self.gen_disp_idx],
                                                self.Pg_max[self.gen_disp_idx])
            self.Qg[:self.n_gen_disp] = np.clip(self.Qg[:self.n_gen_disp],
                                                self.Qg_min[self.gen_disp_idx],
                                                self.Qg_max[self.gen_disp_idx])

        if options.acopf_mode == AcOpfMode.ACOPFslacks:
            self.sl_sf = np.ones(self.n_br_mon)
            self.sl_st = np.ones(self.n_br_mon)
            self.sl_vmax = np.ones(self.npq)
            self.sl_vmin = np.ones(self.npq)
        else:
            self.sl_sf = np.zeros(0)
            self.sl_st = np.zeros(0)
            self.sl_vmax = np.zeros(0)
            self.sl_vmin = np.zeros(0)

        if optimize_nodal_capacity:
            self.slcap = np.zeros(self.nslcap)
        else:
            self.slcap = np.zeros(0)

        # AC/DC + VSC extension: initialise the new VSC state and pin DC bus angles
        # DC bus voltage angle is meaningless and is fixed to 0 by an equality constraint
        if self.n_dc_bus:
            self.Va[self.dc_bus_idx] = 0.0
        if self.n_return_bus:
            self.Vm[self.return_bus_idx] = 1e-8

        # A strictly-positive It keeps the subblock Jacobian way from singularity
        self.Pt_vsc = np.zeros(self.nvsc)
        self.Qt_vsc = np.zeros(self.nvsc)
        self.It_vsc = np.full(self.nvsc, 0.1)
        self.Pf_vsc = (self.vsc_alpha1
                       + self.vsc_alpha2 * self.It_vsc
                       + self.vsc_alpha3 * self.It_vsc * self.It_vsc)
        # sl_vsc only exists in ACOPFslacks mode (mirrors the sl_sf/... block above)
        if options.acopf_mode == AcOpfMode.ACOPFslacks:
            self.sl_vsc = np.ones(self.n_sl_vsc)
        else:
            self.sl_vsc = np.zeros(0)
        if self.n_lcc:
            mode_sign = np.where(self.lcc_is_rect, 1.0, -1.0)
            self.Pt_vsc[self.lcc_idx] = 0.2 * mode_sign
            self.Pf_vsc[self.lcc_idx] = -0.2 * mode_sign
            self.Qt_vsc[self.lcc_idx] = 0.05
            vm_t_init = np.maximum(self.Vm[self.T_vsc[self.lcc_idx]], 0.5)
            self.It_vsc[self.lcc_idx] = np.maximum(
                np.hypot(self.Pt_vsc[self.lcc_idx], self.Qt_vsc[self.lcc_idx]) / vm_t_init, 0.1
            )
            self.mu_lcc = np.full(self.n_lcc, 0.1)
            mid = 0.5 * (self.lcc_ang_min + self.lcc_ang_max)
            self.alpha_lcc = np.where(self.lcc_is_rect, mid, np.pi - mid - self.mu_lcc)
        else:
            self.alpha_lcc = np.zeros(0)
            self.mu_lcc = np.zeros(0)
        # ------------------------------------------------------------------------------------

        self.x0 = self.var2x()
        self.NV = len(self.x0)

        # Precompute constant sparse blocks for Gx and Hx so the IPS loop avoids
        # rebuilding constant sparsity patterns every iteration.
        if self.n_return_bus:
            keep_r = np.ones(self.nbus)
            keep_r[self.return_bus_idx] = 0.0
            # old: self._return_keep_diag = sp.diags(keep_r)
            # old: self._return_pin_mat = csc_matrix(...)
            self._return_keep_diag = csc_diags_numba(keep_r)
            self._return_pin_mat = csc_from_coo(
                self.nbus,
                self.NV,
                self.return_bus_idx,
                self.nbus + self.return_bus_idx,
                np.ones(self.n_return_bus, dtype=np.float64),
                dtype=np.float64,
            )
        else:
            self._return_keep_diag = None
            self._return_pin_mat = None

        if self.n_dc_bus:
            keep_dc = np.ones(self.nbus)
            keep_dc[self.dc_bus_idx] = 0.0
            # old: self._dc_keep_diag = sp.diags(keep_dc)
            # old: self._dc_pin_mat = csc_matrix(...)
            self._dc_keep_diag = csc_diags_numba(keep_dc)
            self._dc_pin_mat = csc_from_coo(
                self.nbus,
                self.NV,
                self.dc_bus_idx,
                self.dc_bus_idx,
                np.ones(self.n_dc_bus, dtype=np.float64),
                dtype=np.float64,
            )
        else:
            self._dc_keep_diag = None
            self._dc_pin_mat = None

        _vsc_k = np.arange(self.nvsc, dtype=int)
        # old: self._GS_vsc_const = sp.hstack([...]).tocsc()
        self._GS_vsc_const = csc_hstack_numba([
            csc_from_coo(self.nbus, self.nvsc, self.T_vsc, _vsc_k, np.ones(self.nvsc, dtype=np.complex128), dtype=np.complex128),
            csc_from_coo(self.nbus, self.nvsc, self.T_vsc, _vsc_k, 1j * np.ones(self.nvsc, dtype=np.complex128), dtype=np.complex128),
            csc_from_coo(self.nbus, self.nvsc, self.F_vsc, _vsc_k, np.ones(self.nvsc, dtype=np.complex128), dtype=np.complex128),
            csc_zeros(self.nbus, self.nvsc + self.n_sl_vsc + 2 * self.n_lcc, dtype=np.complex128),
        ])

        npfvar = 2 * self.nbus + 2 * self.n_gen_disp_sh
        vsc_col0 = npfvar + self.nsl + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc
        col_Pf = vsc_col0 + 2 * self.nvsc + _vsc_k
        col_It = vsc_col0 + 3 * self.nvsc + _vsc_k
        col_sl_vsc = vsc_col0 + 4 * self.nvsc + np.arange(self.n_sl_vsc, dtype=int)
        _lcc_j = np.arange(self.n_lcc, dtype=int)
        col_alpha_lcc = vsc_col0 + 4 * self.nvsc + self.n_sl_vsc + _lcc_j
        col_mu_lcc = vsc_col0 + 4 * self.nvsc + self.n_sl_vsc + self.n_lcc + _lcc_j

        Hvscit = csc_from_coo(self.nvsc, self.NV, _vsc_k, col_It, -np.ones(self.nvsc, dtype=np.float64), dtype=np.float64)
        if self.n_vsc_lim:
            _j = np.arange(self.n_vsc_lim)
            cur_r = np.concatenate([_j, _j]) if self.n_sl_vsc else _j
            cur_c = np.concatenate([col_It[self.vsc_lim_idx], col_sl_vsc]) if self.n_sl_vsc else col_It[self.vsc_lim_idx]
            cur_v = np.concatenate([np.ones(self.n_vsc_lim), -np.ones(self.n_vsc_lim)]) if self.n_sl_vsc else np.ones(self.n_vsc_lim)
            Hvsccur = csc_from_coo(self.n_vsc_lim, self.NV, cur_r, cur_c, cur_v, dtype=np.float64)
        else:
            Hvsccur = csc_zeros(0, self.NV)
        Hvscsl = (
            csc_from_coo(self.n_sl_vsc, self.NV, np.arange(self.n_sl_vsc), col_sl_vsc, -np.ones(self.n_sl_vsc, dtype=np.float64), dtype=np.float64)
            if self.n_sl_vsc else csc_zeros(0, self.NV)
        )
        if self.n_lcc:
            col_pf_l = col_Pf[self.lcc_idx]
            Hlcc_flow = csc_from_coo(self.n_lcc, self.NV, _lcc_j, col_pf_l, self.lcc_d, dtype=np.float64)
            Hlcc_mu_lo = csc_from_coo(self.n_lcc, self.NV, _lcc_j, col_mu_lcc, -np.ones(self.n_lcc, dtype=np.float64), dtype=np.float64)
            Hlcc_mu_hi = csc_from_coo(self.n_lcc, self.NV, _lcc_j, col_mu_lcc, np.ones(self.n_lcc, dtype=np.float64), dtype=np.float64)
            sign_a = np.where(self.lcc_is_rect, 1.0, -1.0)
            inv_rows = np.flatnonzero(~self.lcc_is_rect)
            ang_lo_r = np.concatenate([_lcc_j, inv_rows])
            ang_lo_c = np.concatenate([col_alpha_lcc, col_mu_lcc[inv_rows]])
            ang_lo_v = np.concatenate([-sign_a, np.ones(len(inv_rows))])
            Hlcc_ang_lo = csc_from_coo(self.n_lcc, self.NV, ang_lo_r, ang_lo_c, ang_lo_v, dtype=np.float64)
            Hlcc_ang_hi = csc_from_coo(self.n_lcc, self.NV, ang_lo_r, ang_lo_c, -ang_lo_v, dtype=np.float64)
            # old: self._Hx_vsc_lcc_tail = sp.vstack([...]).tocsc()
            self._Hx_vsc_lcc_tail = csc_vstack_numba([
                Hvscit, Hvsccur, Hvscsl,
                Hlcc_flow, Hlcc_mu_lo, Hlcc_mu_hi, Hlcc_ang_lo, Hlcc_ang_hi,
            ])
        else:
            # old: self._Hx_vsc_lcc_tail = sp.vstack([Hvscit, Hvsccur, Hvscsl]).tocsc()
            self._Hx_vsc_lcc_tail = csc_vstack_numba([Hvscit, Hvsccur, Hvscsl])

        # Predefine some global electrical variable
        self.V = polar_to_rect(self.Vm, self.Va)
        self.Scalc = compute_power(self.admittances.Ybus, self.V)

        self.allSf = get_Sf(k=self.br_idx, Vm=self.Vm, V=self.V,
                            yff=self.admittances.yff, yft=self.admittances.yft,
                            F=self.from_idx, T=self.to_idx)

        self.allSt = get_St(k=self.br_idx, Vm=self.Vm, V=self.V,
                            ytf=self.admittances.ytf, ytt=self.admittances.ytt,
                            F=self.from_idx, T=self.to_idx)

        self.Sf = self.allSf[self.br_mon_idx]
        self.St = self.allSt[self.br_mon_idx]

        self.Sf2 = np.conj(self.Sf) * self.Sf
        self.St2 = np.conj(self.St) * self.St

    def analyze_branch_controls(self) -> None:
        """
        Analyze the control branches and compute the indices
        :return: None
        """
        k_pf_tau = list()
        k_pt_tau = list()
        k_qf_m = list()
        k_qt_m = list()
        k_v_m = list()

        for k in range(self.nc.nbr):

            ctrl_m = self.nc.active_branch_data.tap_module_control_mode[k]
            ctrl_tau = self.nc.active_branch_data.tap_phase_control_mode[k]

            # analyze tap-module controls
            if ctrl_m == TapModuleControl.Vm.idx():

                # In any other case, the voltage is managed by the tap module
                k_v_m.append(k)

            elif ctrl_m == TapModuleControl.Qf.idx():

                k_qf_m.append(k)

            elif ctrl_m == TapModuleControl.Qt.idx():
                k_qt_m.append(k)

            elif ctrl_m == TapModuleControl.fixed.idx():
                pass

            else:
                raise Exception(f"Unknown tap phase module mode {ctrl_m}")

            # analyze tap-phase controls
            if ctrl_tau == TapPhaseControl.Pf.idx():
                k_pf_tau.append(k)

            elif ctrl_tau == TapPhaseControl.Pt.idx():
                k_pt_tau.append(k)

            elif ctrl_tau == TapPhaseControl.fixed.idx():
                if ctrl_m == TapModuleControl.fixed.idx():
                    conv_type = 1

            # elif ctrl_tau == TapPhaseControl.Droop:
            #     pass

            elif ctrl_tau == 0:
                pass

            else:
                raise Exception(f"Unknown tap phase control mode {ctrl_tau}")

        # convert lists to integer arrays
        k_pf_tau = np.array(k_pf_tau, dtype=int)
        k_pt_tau = np.array(k_pt_tau, dtype=int)
        k_qf_m = np.array(k_qf_m, dtype=int)
        k_qt_m = np.array(k_qt_m, dtype=int)
        k_v_m = np.array(k_v_m, dtype=int)

        self.k_m = np.r_[k_v_m, k_qf_m, k_qt_m]
        self.k_tau = np.r_[k_pf_tau, k_pt_tau]
        self.k_mtau = np.intersect1d(self.k_m, self.k_tau)

    def var2x(self) -> Vec:
        return np.r_[
            self.Va,
            self.Vm,
            self.Pg,
            self.Qg,
            self.sl_sf,
            self.sl_st,
            self.sl_vmax,
            self.sl_vmin,
            self.slcap,
            self.tap_m,
            self.tap_tau,
            self.Pfdc,
            self.Pt_vsc,
            self.Qt_vsc,
            self.Pf_vsc,
            self.It_vsc,
            self.sl_vsc,
            self.alpha_lcc,
            self.mu_lcc,
        ]

    def x2var(self, x: Vec):
        a = 0
        b = self.nbus

        self.Va = x[a: b]
        a = b
        b += self.nbus

        self.Vm = x[a: b]
        a = b
        b += self.n_gen_disp_sh

        self.Pg = x[a: b]
        a = b
        b += self.n_gen_disp_sh

        self.Qg = x[a: b]
        a = b

        if self.options.acopf_mode == AcOpfMode.ACOPFslacks:
            b += self.n_br_mon

            self.sl_sf = x[a: b]
            a = b
            b += self.n_br_mon

            self.sl_st = x[a: b]
            a = b
            b += self.npq

            self.sl_vmax = x[a: b]
            a = b
            b += self.npq

            self.sl_vmin = x[a: b]
            a = b
            b += self.nslcap

        else:
            b += self.nslcap
            # Create empty arrays for not used variables
            self.sl_sf = np.zeros(0)
            self.sl_st = np.zeros(0)
            self.sl_vmax = np.zeros(0)
            self.sl_vmin = np.zeros(0)

        self.slcap = x[a:b]
        a = b
        b += self.ntapm

        self.tap_m = x[a: b]
        a = b
        b += self.ntapt

        self.tap_tau = x[a: b]
        a = b
        b += self.n_disp_hvdc

        self.Pfdc = x[a: b]
        a = b
        b += self.nvsc

        self.Pt_vsc = x[a: b]
        a = b
        b += self.nvsc

        self.Qt_vsc = x[a: b]
        a = b
        b += self.nvsc

        self.Pf_vsc = x[a: b]
        a = b
        b += self.nvsc

        self.It_vsc = x[a: b]
        a = b

        if self.options.acopf_mode == AcOpfMode.ACOPFslacks:
            b += self.n_sl_vsc
            self.sl_vsc = x[a: b]
            a = b
        else:
            self.sl_vsc = np.zeros(0)

        if self.n_lcc:
            b += self.n_lcc
            self.alpha_lcc = x[a: b]
            a = b
            b += self.n_lcc
            self.mu_lcc = x[a: b]
        else:
            self.alpha_lcc = np.zeros(0)
            self.mu_lcc = np.zeros(0)

    def update(self, x: Vec) -> Tuple[Vec, Vec, Vec]:

        # Set the new values for the variables.
        self.x2var(x)

        # Update the admittances matrices in case there are changes to the taps
        if self.ntapm + self.ntapt != 0:

            prev_all_tap_m = self.all_tap_m.copy()
            prev_all_tap_tau = self.all_tap_tau.copy()
            self.all_tap_m[self.k_m] = self.tap_m
            self.all_tap_tau[self.k_tau] = self.tap_tau

            self.admittances.modify_taps_all(m=prev_all_tap_m,
                                             m2=self.all_tap_m,
                                             tau=prev_all_tap_tau,
                                             tau2=self.all_tap_tau)

        else:
            pass

        # Compute the electrical balance
        self.V = polar_to_rect(self.Vm, self.Va)
        self.Scalc = compute_power(self.admittances.Ybus, self.V)

        Pgen = np.zeros(self.nbus)
        Qgen = np.zeros(self.nbus)
        np.add.at(Pgen, self.gen_bus_idx[self.gen_disp_idx_sh], self.Pg)  # Variable generation
        np.add.at(Pgen, self.gen_bus_idx[self.gen_nondisp_idx], self.Sg_undis.real)  # Variable generation
        np.add.at(Qgen, self.gen_bus_idx[self.gen_disp_idx_sh], self.Qg)  # Fixed generation
        np.add.at(Qgen, self.gen_bus_idx[self.gen_nondisp_idx], self.Sg_undis.imag)  # Fixed generation

        dS = self.Scalc + self.Sd - Pgen - 1j * Qgen  # Nodal power balance
        if self.has_load_current:
            dS += self.V * np.conj(self.load_current_pu)
        else:
            pass
        if self.has_exponential_load:
            dS -= self.nc.load_data.get_exponential_power_injections_per_bus(self.Vm) / self.Sbase
        else:
            pass

        if self.nslcap != 0:
            dS[self.capacity_nodes_idx] -= self.slcap  # Nodal capacity slack generator addition

        for link in range(self.n_disp_hvdc):
            dS[self.f_disp_hvdc[link]] += self.Pfdc[link]  # Variable DC links. Lossless model (Pdc_From = Pdc_To)
            dS[self.t_disp_hvdc[link]] -= self.Pfdc[link]

        for nd_link in range(len(self.hvdc_nondisp_idx)):
            dS[self.f_nd_hvdc[nd_link]] += self.Pf_nondisp[nd_link]  # Fixed DC links
            dS[self.t_nd_hvdc[nd_link]] -= self.Pf_nondisp[nd_link]

        # VSC contribution to the nodal balance (vectorized)
        if self.nvsc:
            np.add.at(dS, self.T_vsc, self.Pt_vsc + 1j * self.Qt_vsc)  # AC bus
            np.add.at(dS, self.F_vsc, self.Pf_vsc)                        # DC+ bus

        self.allSf = get_Sf(k=self.br_idx, Vm=self.Vm, V=self.V,
                            yff=self.admittances.yff, yft=self.admittances.yft,
                            F=self.from_idx, T=self.to_idx, )
        self.allSt = get_St(k=self.br_idx, Vm=self.Vm, V=self.V,
                            ytf=self.admittances.ytf, ytt=self.admittances.ytt,
                            F=self.from_idx, T=self.to_idx, )

        self.Sf = self.allSf[self.br_mon_idx]
        self.St = self.allSt[self.br_mon_idx]

        self.Sf2 = np.conj(self.Sf) * self.Sf
        self.St2 = np.conj(self.St) * self.St

        fval = self.objective_scale * (
                np.sum((self.c0 + self.c1 * self.Pg * self.Sbase + self.c2 * np.power(self.Pg * self.Sbase, 2)))
                + np.sum(self.c_vsc * self.sl_vsc)
                + np.sum(self.nodal_capacity_sign * self.slcap))
        # AC violation penalties already use the scaled objective units, as in
        # their gradient below and the native solver. Scaling them again makes
        # the objective inconsistent with the KKT equations and merit function.
        fval += np.sum(self.c_s * (self.sl_sf + self.sl_st))
        fval += np.sum(self.c_v * (self.sl_vmax + self.sl_vmin))

        # DC buses have no meaningful voltage angle and their imaginary 
        # nodal balance row is structurally 0 == 0, which would make the KKT
        # singular. Replace that degenerate row with the constraint Va[dc] = 0
        g_real = dS.real.copy()
        if self.n_return_bus:
            g_real[self.return_bus_idx] = self.Vm[self.return_bus_idx] - 1e-8

        g_imag = dS.imag.copy()
        if self.n_dc_bus:
            g_imag[self.dc_bus_idx] = self.Va[self.dc_bus_idx]

        # VSC/LCC equality constraints:
        #   loss:   a1 + a2*It + a3*It^2 - Pt - Pf = 0   (VSC)
        #           k_loss*(Pf/Vm[F])^2 - Pt - Pf = 0    (LCC)
        #   curdef: It^2 * Vm[T]^2 - (Pt^2 + Qt^2) = 0
        if self.nvsc:
            loss_vsc = (self.vsc_alpha1
                        + self.vsc_alpha2 * self.It_vsc
                        + self.vsc_alpha3 * self.It_vsc * self.It_vsc
                        - self.Pt_vsc - self.Pf_vsc)
            if self.n_lcc:
                vm_f_lcc = self.Vm[self.lcc_F]
                pf_lcc = self.Pf_vsc[self.lcc_idx]
                loss_vsc[self.lcc_idx] = (
                    self.lcc_kloss * (pf_lcc / vm_f_lcc) ** 2
                    - self.Pt_vsc[self.lcc_idx] - pf_lcc
                )
            vm_t = self.Vm[self.T_vsc]
            curdef_vsc = (self.It_vsc * self.It_vsc * vm_t * vm_t
                          - self.Pt_vsc * self.Pt_vsc - self.Qt_vsc * self.Qt_vsc)
        else:
            loss_vsc = np.zeros(0)
            curdef_vsc = np.zeros(0)

        if self.n_lcc:
            vm_f_l = self.Vm[self.lcc_F]
            vm_t_l = self.Vm[self.lcc_T]
            pf_l = self.Pf_vsc[self.lcc_idx]
            qt_l = self.Qt_vsc[self.lcc_idx]
            a_l = self.alpha_lcc
            mu_l = self.mu_lcc
            g_lcc_bridge = (self.lcc_d * vm_f_l ** 2
                            - self.lcc_ku * vm_t_l * vm_f_l * np.cos(a_l)
                            - self.lcc_kr * self.lcc_d * pf_l)
            g_lcc_overlap = (vm_t_l * vm_f_l * (np.cos(a_l) - np.cos(a_l + mu_l))
                             + self.lcc_kx * self.lcc_d * pf_l)
            g_lcc_reactive = (qt_l
                              - self.lcc_kq * vm_t_l ** 2 * (2.0 * mu_l + np.sin(2.0 * a_l) - np.sin(2.0 * (a_l + mu_l))))
        else:
            g_lcc_bridge = np.zeros(0)
            g_lcc_overlap = np.zeros(0)
            g_lcc_reactive = np.zeros(0)

        gval = np.r_[g_real, g_imag, self.Va[self.slack],
                     self.Vm[self.pv] - self.Vm_max[self.pv],
                     loss_vsc, curdef_vsc,
                     g_lcc_bridge, g_lcc_overlap, g_lcc_reactive]

        if self.options.acopf_mode == AcOpfMode.ACOPFslacks:

            sl_sf = self.sl_sf
            sl_st = self.sl_st
            sl_vmax = self.sl_vmax
            sl_vmin = self.sl_vmin
        else:
            sl_sf = np.zeros(self.n_br_mon)
            sl_st = np.zeros(self.n_br_mon)
            sl_vmax = np.zeros(self.npq)
            sl_vmin = np.zeros(self.npq)

        if self.options.ips_control_q_limits:  # if reactive power control...
            v_g = self.Vm[self.gen_bus_idx[self.gen_disp_idx]]
            inv_inom2 = np.where(self.Inom > 0.0, 1.0 / np.power(self.Inom, 2.0), 1.0)
            ctrlq_ineq = ((np.power(self.Qg[:self.n_gen_disp], 2.0)
                           + np.power(self.Pg[:self.n_gen_disp], 2.0)) * inv_inom2
                          - np.power(v_g, 2.0))
        else:
            ctrlq_ineq = np.zeros(0)

        if self.n_disp_hvdc != 0:
            hvdc_ineq1 = self.Pfdc - self.P_hvdc_max
            hvdc_ineq2 = - self.P_hvdc_max - self.Pfdc
        else:
            hvdc_ineq1 = np.zeros(0)
            hvdc_ineq2 = np.zeros(0)

        # Nodal capacity sign constraint: bound slcap to the right direction
        # sign > 0 (maximize generation): slcap <= 0 -> slcap <= 0
        # sign < 0 (maximize load): slcap >= 0 -> -slcap <= 0
        if self.nslcap != 0:
            slcap_ineq = np.sign(self.nodal_capacity_sign) * self.slcap
        else:
            slcap_ineq = np.zeros(0)

        # VSC inequalities (appended at the very end of hval; Hx rows must follow this order):
        #   It >= 0   ->  -It <= 0
        #   It <= rate/Sbase
        if self.nvsc:
            vsc_it_pos = - self.It_vsc
            vsc_cur_lim = self.It_vsc[self.vsc_lim_idx] - self.vsc_rate_pu[self.vsc_lim_idx]
            if self.n_sl_vsc:
                vsc_cur_lim = vsc_cur_lim - self.sl_vsc
                vsc_sl_pos = - self.sl_vsc
            else:
                vsc_sl_pos = np.zeros(0)
        else:
            vsc_it_pos = np.zeros(0)
            vsc_cur_lim = np.zeros(0)
            vsc_sl_pos = np.zeros(0)

        if self.n_lcc:
            pf_l = self.Pf_vsc[self.lcc_idx]
            lcc_flow_dir = self.lcc_d * pf_l
            lcc_mu_lo = self.lcc_mu_min - self.mu_lcc
            lcc_mu_hi = self.mu_lcc - self.lcc_mu_max
            ang_val = np.where(self.lcc_is_rect, self.alpha_lcc, np.pi - self.alpha_lcc - self.mu_lcc)
            lcc_ang_lo = self.lcc_ang_min - ang_val
            lcc_ang_hi = ang_val - self.lcc_ang_max
        else:
            lcc_flow_dir = np.zeros(0)
            lcc_mu_lo = np.zeros(0)
            lcc_mu_hi = np.zeros(0)
            lcc_ang_lo = np.zeros(0)
            lcc_ang_hi = np.zeros(0)

        hval = np.r_[
            self.Sf2.real - self.rates2 - sl_sf,  # rates "lower limit"
            self.St2.real - self.rates2 - sl_st,  # rates "upper limit"
            self.Vm[self.pq] - self.Vm_max[self.pq] - sl_vmax,  # voltage module upper limit
            self.Pg - self.Pg_max[self.gen_disp_idx_sh],  # generator P upper limits
            self.Qg - self.Qg_max[self.gen_disp_idx_sh],  # generator Q upper limits
            self.Vm_min[self.pq] - self.Vm[self.pq] - sl_vmin,  # voltage module lower limit
            self.Pg_min[self.gen_disp_idx_sh] - self.Pg,  # generator P lower limits
            self.Qg_min[self.gen_disp_idx_sh] - self.Qg,  # generation Q lower limits
            - self.sl_sf,  # Slack variable for Sf >0
            - self.sl_st,  # Slack variable for St >0
            - self.sl_vmax,  # Slack variable for Vmax >0
            - self.sl_vmin,  # Slack variable for Vmin >0
            self.tap_m - self.tapm_max,  # Tap module upper bound
            self.tapm_min - self.tap_m,  # Tap module lower bound
            self.tap_tau - self.tapt_max,  # Tap module lower bound
            self.tapt_min - self.tap_tau,  # Tap phase lower bound
            ctrlq_ineq,
            hvdc_ineq1,
            hvdc_ineq2,
            slcap_ineq,  # Nodal capacity sign bound
            vsc_it_pos,  # VSC: It >= 0
            vsc_cur_lim,  # VSC: AC current limit
            vsc_sl_pos,  # VSC: sl_vsc >= 0 (ACOPFslacks only)
            lcc_flow_dir,  # LCC: d * Pf <= 0
            lcc_mu_lo,  # LCC: mu >= mu_min
            lcc_mu_hi,  # LCC: mu <= mu_max
            lcc_ang_lo,  # LCC: alpha/gamma >= ang_min
            lcc_ang_hi,  # LCC: alpha/gamma <= ang_max
        ]

        return fval, gval, hval

    def get_jacobians_and_hessians(self, mu: Vec, lam: Vec, compute_hessians: bool) -> Tuple[
        Vec, Csc, Csc,
        Csc, Csc, Csc]:
        """

        TODO: we should split this function into functions outside the class, that should make it more manageable
              one for each of these: fx, Gx, Hx, fxx, Gxx, Hxx, and leave this function just to call them

        :param mu:
        :param lam:
        :param compute_hessians:
        :return: fx, Gx, Hx, fxx, Gxx, Hxx
        """

        # The DC-bus imaginary nodal balance rows were replaced by the linear
        # constraint Va[dc]=0, which results in a zero Hessian.
        # Thus, make their multipliers zero
        if compute_hessians and (self.n_dc_bus or self.n_return_bus):
            lam = np.array(lam, dtype=float, copy=True)
            if self.n_dc_bus:
                lam[self.nbus + self.dc_bus_idx] = 0.0
            if self.n_return_bus:
                lam[self.return_bus_idx] = 0.0

        # Number of variables of the typical power flow (V, th, P, Q). Used to ease readability
        npfvar = 2 * self.nbus + 2 * self.n_gen_disp_sh

        # AC/DC + VSC/LCC extension
        nvc = self.n_vsc_vars
        _vsc_k = np.arange(self.nvsc, dtype=int)
        vsc_col0 = (npfvar + self.nsl + self.nslcap
                    + self.ntapm + self.ntapt + self.n_disp_hvdc)
        col_Pt = vsc_col0 + _vsc_k
        col_Qt = vsc_col0 + self.nvsc + _vsc_k
        col_Pf = vsc_col0 + 2 * self.nvsc + _vsc_k
        col_It = vsc_col0 + 3 * self.nvsc + _vsc_k
        col_sl_vsc = vsc_col0 + 4 * self.nvsc + np.arange(self.n_sl_vsc, dtype=int)
        _lcc_j = np.arange(self.n_lcc, dtype=int)
        col_alpha_lcc = vsc_col0 + 4 * self.nvsc + self.n_sl_vsc + _lcc_j
        col_mu_lcc = vsc_col0 + 4 * self.nvsc + self.n_sl_vsc + self.n_lcc + _lcc_j

        if self.options.ips_control_q_limits:  # if reactive power control...
            nqct = self.n_gen_disp
        else:
            nqct = 0

        Ybus_c: Csc = as_csc(self.admittances.Ybus)
        Yf_c: Csc = as_csc(self.admittances.Yf)
        Yt_c: Csc = as_csc(self.admittances.Yt)

        # old: Vmat = diags(self.V)
        # old: vm_inv = diags(1 / self.Vm)
        # old: E = Vmat @ vm_inv
        # old: Ibus = self.admittances.Ybus @ self.V
        Vmat = csc_diags_numba(self.V)
        vm_inv = csc_diags_numba(1 / self.Vm)
        E = Vmat @ vm_inv
        Ibus = Ybus_c @ self.V

        self.all_tap_m[self.k_m] = self.tap_m
        self.all_tap_tau[self.k_tau] = self.tap_tau

        # Useful pre-constructed matrices:
        diags_gensh_disp_ones = csc_diags_numba(np.ones(self.n_gen_disp_sh))
        diags_bus_ones = csc_diags_numba(np.ones(self.nbus))
        diags_pq_ones = csc_diags_numba(np.ones(self.npq))
        diags_disp_hvdc_ones = csc_diags_numba(np.ones(self.n_disp_hvdc))
        diags_br_mon_ones = csc_diags_numba(np.ones(self.n_br_mon))

        # OBJECTIVE FUNCTION GRAD --------------------------------------------------------------------------------------
        ts_fx = timeit.default_timer()
        fx = np.zeros(self.NV)

        if self.nslcap == 0:
            fx[2 * self.nbus: 2 * self.nbus + self.n_gen_disp_sh] = (2 * self.c2 * self.Pg * (self.Sbase * self.Sbase)
                                                                     + self.c1 * self.Sbase) * self.objective_scale

            if self.options.acopf_mode == AcOpfMode.ACOPFslacks:
                fx[npfvar: npfvar + self.n_br_mon] = self.c_s
                fx[npfvar + self.n_br_mon: npfvar + 2 * self.n_br_mon] = self.c_s
                fx[npfvar + 2 * self.n_br_mon: npfvar + 2 * self.n_br_mon + self.npq] = self.c_v
                fx[npfvar + 2 * self.n_br_mon + self.npq: npfvar + 2 * self.n_br_mon + 2 * self.npq] = self.c_v
        else:
            fx[npfvar + self.nsl: npfvar + self.nsl + self.nslcap] = self.nodal_capacity_sign

        # VSC current-limit slack penalty uses the same objective scaling.
        if self.n_sl_vsc:
            fx[col_sl_vsc] = self.objective_scale * self.c_vsc

        te_fx = timeit.default_timer()
        # EQUALITY CONSTRAINTS GRAD ------------------------------------------------------------------------------------
        """
        The following comments illustrate the shapes of the equality constraints gradients.

        Gx =
            NV
        +----------+
        | GS.real  | N
        +----------+
        | GS.imag  | N        (DC-bus rows = Va[dc] = 0)
        +----------+
        | GTH      | nslack
        +----------+
        | Gvm      | npv
        +----------+
        | G_loss   | nvsc     a1 + a2*It + a3*It^2 - Pt - Pf = 0
        +----------+
        | G_curdef | nvsc     It^2*Vm[T]^2 - Pt^2 - Qt^2 = 0
        +----------+

        where Gx has shape
            (N + N + nslack + npv + nvsc + nvsc,
             N + N + Ng + Ng + nsl + nslcap + ntapm + ntapt + ndc
                 + 4*nvsc + n_sl_vsc),
        nslack is the number of slack buses and nsl the number of AC slack
        variables. 
        
        We also add the set of columns vsc = Pt|Qt|Pf|It|slV

        GS =
            N     N     Ng    Ng    nsl   slc  tapm  tapt  ndc       vsc
        +------+-----+-----+-----+-----+-----+-----+-----+-----+---------------+
        | GSva | GSvm| GSpg| GSqg| Gsl | Gslc| Gtm | Gtt |GSpfdc| GSpt GSqt     | N
        |      |     |     |     |     |     |     |     |      | GSpf GSit Gslv|
        +------+-----+-----+-----+-----+-----+-----+-----+-----+---------------+

        GTH =
           N    N   Ng   Ng  nsl  slc tapm tapt ndc  vsc
        +-----+---+----+----+----+----+----+----+----+-----+
        | GTHx|0  | 0  | 0  | 0  | 0  | 0  | 0  | 0  |  0  |   (1 at Va[slack])
        +-----+---+----+----+----+----+----+----+----+-----+

        Gvm =
           N    N    Ng   Ng  nsl  slc tapm tapt ndc  vsc
        +----+-----+----+----+----+----+----+----+----+-----+
        |  0 | Gvmx| 0  | 0  | 0  | 0  | 0  | 0  | 0  |  0  |   (1 at Vm[pv])
        +----+-----+----+----+----+----+----+----+----+-----+

        G_loss =
           N    N    Ng   Ng  nsl  slc tapm tapt ndc  vsc
        +----+----+----+----+----+----+----+----+----+-----+
        |  0 |  0 | 0  | 0  | 0  | 0  | 0  | 0  | 0  | Gl  |   nvsc
        +----+----+----+----+----+----+----+----+----+-----+
            Gl: -1 @Pt, -1 @Pf, (a2 + 2*a3*It) @It, 0 @slV

        G_curdef =
           N    N    Ng   Ng  nsl  slc tapm tapt ndc  vsc
        +----+----+----+----+----+----+----+----+----+-----+
        |  0 | Gc | 0  | 0  | 0  | 0  | 0  | 0  | 0  | Gc2 |   nvsc
        +----+----+----+----+----+----+----+----+----+-----+
            Gc : 2*It^2*Vm[T]  (at the Vm[T] column of the Vm group)
            Gc2: -2*Pt @Pt, -2*Qt @Qt, 2*It*Vm[T]^2 @It, 0 @slV
        """

        ts_gx = timeit.default_timer()

        dataYbus_Vmat = Ybus_c.data * self.V[self.Ybus_cols]

        # old: GSvm = Vmat @ (np.conj(diags(Ibus)) + np.conj(self.admittances.Ybus @ Vmat)) @ vm_inv  # N x N matrix
        diag_buses = self.Ybus_cols[self.Ybus_diag_pos]
        data = dataYbus_Vmat.copy()
        np.add.at(data, self.Ybus_diag_pos, Ibus[diag_buses])
        # old: GSvm = csc_matrix((np.conj(data) * (1 / self.Vm)[self.Ybus_cols] * self.V[self.Ybus_indices], self.Ybus_indices, self.Ybus_indptr), shape=(self.nbus, self.nbus))
        GSvm = Csc(self.nbus, self.nbus, self.Ybus_indptr, self.Ybus_indices,
                   np.conj(data) * (1 / self.Vm)[self.Ybus_cols] * self.V[self.Ybus_indices])

        # old: GSva = 1j * Vmat @ (np.conj(diags(Ibus)) - np.conj(self.admittances.Ybus @ Vmat))
        data = - dataYbus_Vmat.copy()
        np.add.at(data, self.Ybus_diag_pos, Ibus[diag_buses])
        # old: GSva = csc_matrix((np.conj(data) * 1j * self.V[self.Ybus_indices], self.Ybus_indices, self.Ybus_indptr), shape=(self.nbus, self.nbus))
        GSva = Csc(self.nbus, self.nbus, self.Ybus_indptr, self.Ybus_indices,
                   np.conj(data) * 1j * self.V[self.Ybus_indices])

        # A fixed current contributes V*conj(I) to nodal power. Its
        # derivatives are diagonal, independent of the network sparsity.
        if self.has_load_current:
            current_power: CxVec = self.V * np.conj(self.load_current_pu)
            # old: GSva = GSva + sp.diags(1j * current_power, format="csc")
            # old: GSvm = GSvm + sp.diags(current_power / self.Vm, format="csc")
            GSva = GSva + csc_diags_numba(1j * current_power)
            GSvm = GSvm + csc_diags_numba(current_power / self.Vm)
        else:
            pass
        if self.has_exponential_load:
            exp_gradient: CxVec = -self.nc.load_data.get_exponential_power_dS_dVm_per_bus(self.Vm) / self.Sbase
            # old: GSvm = GSvm + sp.diags(exp_gradient, format="csc")
            GSvm = GSvm + csc_diags_numba(exp_gradient)
        else:
            pass

        GSpg = - self.Cdispgen_sh
        GSqg = (-1j) * self.Cdispgen_sh

        # old: GTH = lil_matrix((len(self.slack), self.NV))
        GTH_coo: CooAccumulator = CooAccumulator(len(self.slack), self.NV, dtype=np.float64)
        for i, ss in enumerate(self.slack):
            GTH_coo.add(i, ss, 1.0)
        GTH: Csc = GTH_coo.to_csc()

        # old: Gvm = lil_matrix((len(self.pv), self.NV))
        Gvm_coo: CooAccumulator = CooAccumulator(len(self.pv), self.NV, dtype=np.float64)
        for i, ss in enumerate(self.pv):
            Gvm_coo.add(i, self.nbus + ss, 1.0)
        Gvm: Csc = Gvm_coo.to_csc()

        dSbusdm, dSfdm, dStdm, dSbusdt, dSfdt, dStdt = self.compute_branch_power_derivatives()

        if self.ntapm > 0:
            Gtapm = dSbusdm
        else:
            Gtapm = csc_zeros(self.nbus, self.ntapm, dtype=np.complex128)

        if self.ntapt > 0:
            Gtapt = dSbusdt
        else:
            Gtapt = csc_zeros(self.nbus, self.ntapt, dtype=np.complex128)

        # old: GSpfdc = lil_matrix((self.nbus, self.n_disp_hvdc), dtype=complex)
        GSpfdc_coo: CooAccumulator = CooAccumulator(self.nbus, self.n_disp_hvdc, dtype=np.complex128)
        for k_link in range(self.n_disp_hvdc):
            GSpfdc_coo.add(self.f_disp_hvdc[k_link], k_link, 1.0)
            GSpfdc_coo.add(self.t_disp_hvdc[k_link], k_link, -1.0)
        GSpfdc: Csc = GSpfdc_coo.to_csc()

        Gslack = csc_zeros(self.nbus, self.nsl, dtype=np.complex128)

        # old: Gslcap = lil_matrix((self.nbus, self.nslcap), dtype=complex)
        Gslcap_coo: CooAccumulator = CooAccumulator(self.nbus, self.nslcap, dtype=np.complex128)
        if self.nslcap != 0:
            for idslcap, capbus in enumerate(self.capacity_nodes_idx):
                Gslcap_coo.add(capbus, idslcap, -1.0)
        Gslcap: Csc = Gslcap_coo.to_csc()

        # old: GS = sp.hstack([GSva, GSvm, GSpg, GSqg, Gslack, Gslcap, Gtapm, Gtapt, GSpfdc, self._GS_vsc_const])
        GS = csc_hstack_numba([GSva, GSvm, GSpg, GSqg, Gslack, Gslcap, Gtapm, Gtapt, GSpfdc,
                               self._GS_vsc_const])

        GS_real = GS.real
        GS_imag = GS.imag

        # Grounded / metallic-return DC buses: replace degenerate real nodal-balance row with Vm[return] - 1e-8 = 0
        if self._return_keep_diag is not None:
            GS_real = self._return_keep_diag @ GS_real + self._return_pin_mat

        # DC buses have no meaningful angle: replace their (degenerate) imaginary
        # nodal-balance row with the linear constraint Va[dc] = 0.
        if self._dc_keep_diag is not None:
            GS_imag = self._dc_keep_diag @ GS_imag + self._dc_pin_mat

        # VSC/LCC equality rows: loss and current Ilim definition (curdef)
        vm_t = self.Vm[self.T_vsc]
        if len(self.vsc_only_idx):
            _vk = self.vsc_only_idx
            loss_r = np.concatenate([_vk, _vk, _vk])
            loss_c = np.concatenate([col_Pt[_vk], col_Pf[_vk], col_It[_vk]])
            loss_v = np.concatenate([-np.ones(len(_vk)), -np.ones(len(_vk)),
                                     self.vsc_alpha2[_vk] + 2.0 * self.vsc_alpha3[_vk] * self.It_vsc[_vk]])
        else:
            loss_r = np.zeros(0, dtype=int)
            loss_c = np.zeros(0, dtype=int)
            loss_v = np.zeros(0, dtype=float)
        if self.n_lcc:
            _lk = self.lcc_idx
            vm_f_l = self.Vm[self.lcc_F]
            pf_l = self.Pf_vsc[_lk]
            dloss_dpf = -1.0 + 2.0 * self.lcc_kloss * pf_l / (vm_f_l ** 2)
            dloss_dvmf = -2.0 * self.lcc_kloss * (pf_l ** 2) / (vm_f_l ** 3)
            loss_r = np.concatenate([loss_r, _lk, _lk, _lk])
            loss_c = np.concatenate([loss_c, col_Pt[_lk], col_Pf[_lk], self.nbus + self.lcc_F])
            loss_v = np.concatenate([loss_v, -np.ones(self.n_lcc), dloss_dpf, dloss_dvmf])
        G_loss = csc_from_coo(self.nvsc, self.NV, loss_r, loss_c, loss_v, dtype=np.float64)

        curd_r = np.concatenate([_vsc_k, _vsc_k, _vsc_k, _vsc_k])
        curd_c = np.concatenate([self.nbus + self.T_vsc, col_Pt, col_Qt, col_It])
        curd_v = np.concatenate([2.0 * self.It_vsc ** 2 * vm_t,
                                 -2.0 * self.Pt_vsc,
                                 -2.0 * self.Qt_vsc,
                                 2.0 * self.It_vsc * vm_t ** 2])
        G_curdef = csc_from_coo(self.nvsc, self.NV, curd_r, curd_c, curd_v, dtype=np.float64)

        if self.n_lcc:
            vm_f_l = self.Vm[self.lcc_F]
            vm_t_l = self.Vm[self.lcc_T]
            a_l = self.alpha_lcc
            mu_l = self.mu_lcc
            cos_a = np.cos(a_l)
            sin_a = np.sin(a_l)
            cos_am = np.cos(a_l + mu_l)
            sin_am = np.sin(a_l + mu_l)
            col_vmf_l = self.nbus + self.lcc_F
            col_vmt_l = self.nbus + self.lcc_T
            col_pf_l = col_Pf[self.lcc_idx]
            col_qt_l = col_Qt[self.lcc_idx]

            # Bridge: d*VmF^2 - ku*VmT*VmF*cos(a) - kr*d*Pf = 0
            gb_r = np.concatenate([_lcc_j, _lcc_j, _lcc_j, _lcc_j])
            gb_c = np.concatenate([col_vmf_l, col_vmt_l, col_pf_l, col_alpha_lcc])
            gb_v = np.concatenate([
                2.0 * self.lcc_d * vm_f_l - self.lcc_ku * vm_t_l * cos_a,
                -self.lcc_ku * vm_f_l * cos_a,
                -self.lcc_kr * self.lcc_d,
                self.lcc_ku * vm_t_l * vm_f_l * sin_a,
            ])
            G_lcc_bridge = csc_from_coo(self.n_lcc, self.NV, gb_r, gb_c, gb_v, dtype=np.float64)

            # Overlap: VmT*VmF*(cos(a) - cos(a+mu)) + kx*d*Pf = 0
            go_r = np.concatenate([_lcc_j, _lcc_j, _lcc_j, _lcc_j, _lcc_j])
            go_c = np.concatenate([col_vmt_l, col_vmf_l, col_pf_l, col_alpha_lcc, col_mu_lcc])
            go_v = np.concatenate([
                vm_f_l * (cos_a - cos_am),
                vm_t_l * (cos_a - cos_am),
                self.lcc_kx * self.lcc_d,
                vm_t_l * vm_f_l * (-sin_a + sin_am),
                vm_t_l * vm_f_l * sin_am,
            ])
            G_lcc_overlap = csc_from_coo(self.n_lcc, self.NV, go_r, go_c, go_v, dtype=np.float64)

            # Reactive: Qt - kq*VmT^2*(2*mu + sin(2*a) - sin(2*(a+mu))) = 0
            fq = 2.0 * mu_l + np.sin(2.0 * a_l) - np.sin(2.0 * (a_l + mu_l))
            dfq_da = 2.0 * (np.cos(2.0 * a_l) - np.cos(2.0 * (a_l + mu_l)))
            dfq_dmu = 2.0 * (1.0 - np.cos(2.0 * (a_l + mu_l)))
            gq_r = np.concatenate([_lcc_j, _lcc_j, _lcc_j, _lcc_j])
            gq_c = np.concatenate([col_qt_l, col_vmt_l, col_alpha_lcc, col_mu_lcc])
            gq_v = np.concatenate([
                np.ones(self.n_lcc),
                -2.0 * self.lcc_kq * vm_t_l * fq,
                -self.lcc_kq * (vm_t_l ** 2) * dfq_da,
                -self.lcc_kq * (vm_t_l ** 2) * dfq_dmu,
            ])
            G_lcc_reactive = csc_from_coo(self.n_lcc, self.NV, gq_r, gq_c, gq_v, dtype=np.float64)

            # old: Gx = sp.vstack([GS_real, GS_imag, GTH, Gvm, G_loss, G_curdef, G_lcc_bridge, G_lcc_overlap, G_lcc_reactive]).tocsc()
            Gx = csc_vstack_numba([GS_real, GS_imag, GTH, Gvm, G_loss, G_curdef,
                                   G_lcc_bridge, G_lcc_overlap, G_lcc_reactive])
        else:
            # old: Gx = sp.vstack([GS_real, GS_imag, GTH, Gvm, G_loss, G_curdef]).tocsc()
            Gx = csc_vstack_numba([GS_real, GS_imag, GTH, Gvm, G_loss, G_curdef])

        te_gx = timeit.default_timer()

        # INEQUALITY CONSTRAINTS GRAD ----------------------------------------------------------------------------------

        """
        The following comments illustrate the shapes of the inequality
        constraints gradient

        Hx =
            NV
        +---------+
        | HSf     | M
        +---------+
        | HSt     | M
        +---------+
        | Hvu     | N
        +---------+
        | Hpu     | Ng
        +---------+
        | Hqu     | Ng
        +---------+
        | Hvl     | N
        +---------+
        | Hpl     | Ng
        +---------+
        | Hql     | Ng
        +---------+
        | Hslsf   | M
        +---------+
        | Hslst   | M
        +---------+
        | Hslvmax | npq
        +---------+
        | Hslvmin | npq
        +---------+
        | Htapmu  | ntapm
        +---------+
        | Htapml  | ntapm
        +---------+
        | Htaptu  | ntapt
        +---------+
        | Htaptl  | ntapt
        +---------+
        | Hqmax   | Ng (if ctQ==True), 0 else
        +---------+
        | Hdcu    | ndc
        +---------+
        | Hdcl    | ndc
        +---------+
        | Hslcap  | nslcap
        +---------+
        | Hvscit  | nvsc       -It <= 0            
        +---------+
        | Hvsccur | n_vsc_lim   It - rate/Sb (- slV) <= 0
        +---------+
        | Hvscsl  | n_sl_vsc
        +---------+
        """
        ts_hx = timeit.default_timer()

        Yf_mon = Yf_c[self.br_mon_idx, :]
        Yt_mon = Yt_c[self.br_mon_idx, :]

        # old: Vfmat = diags(self.V[self.nc.passive_branch_data.F[self.br_mon_idx]])
        # old: Vtmat = diags(self.V[self.nc.passive_branch_data.T[self.br_mon_idx]])
        # old: IfCJmat = np.conj(diags(Yf_mon @ self.V))
        # old: ItCJmat = np.conj(diags(Yt_mon @ self.V))
        # old: Sfmat = diags(self.Sf)
        # old: Stmat = diags(self.St)
        Vfmat = csc_diags_numba(self.V[self.nc.passive_branch_data.F[self.br_mon_idx]])
        Vtmat = csc_diags_numba(self.V[self.nc.passive_branch_data.T[self.br_mon_idx]])

        IfCJmat = csc_diags_numba(np.conj(Yf_mon @ self.V))
        ItCJmat = csc_diags_numba(np.conj(Yt_mon @ self.V))

        Sfmat = csc_diags_numba(self.Sf)
        Stmat = csc_diags_numba(self.St)

        # thisfitswell_Cf@E = csc(((self.V / self.Vm)[self.from_idx[self.br_mon_idx]], (self.br_idx[self.br_mon_idx],self.from_idx[self.br_mon_idx])), shape = (self.n_br_mon, self.nbus))

        Sfvm = IfCJmat @ self.Cfmon @ E + Vfmat @ (Yf_mon @ E).conj()
        Stvm = ItCJmat @ self.Ctmon @ E + Vtmat @ (Yt_mon @ E).conj()

        Sfva = 1j * (IfCJmat @ self.Cfmon @ Vmat - Vfmat @ (Yf_mon @ Vmat).conj())
        Stva = 1j * (ItCJmat @ self.Ctmon @ Vmat - Vtmat @ (Yt_mon @ Vmat).conj())

        Hpu = csc_hstack_numba([csc_zeros(self.n_gen_disp_sh, 2 * self.nbus), diags_gensh_disp_ones,
                                csc_zeros(self.n_gen_disp_sh, self.NV - 2 * self.nbus - self.n_gen_disp_sh)])
        Hpl = csc_hstack_numba([csc_zeros(self.n_gen_disp_sh, 2 * self.nbus), -diags_gensh_disp_ones,
                                csc_zeros(self.n_gen_disp_sh, self.NV - 2 * self.nbus - self.n_gen_disp_sh)])
        Hqu = csc_hstack_numba(
            [csc_zeros(self.n_gen_disp_sh, 2 * self.nbus + self.n_gen_disp_sh), diags_gensh_disp_ones,
             csc_zeros(self.n_gen_disp_sh, self.NV - 2 * self.nbus - 2 * self.n_gen_disp_sh)])
        Hql = csc_hstack_numba(
            [csc_zeros(self.n_gen_disp_sh, 2 * self.nbus + self.n_gen_disp_sh), -diags_gensh_disp_ones,
             csc_zeros(self.n_gen_disp_sh, self.NV - 2 * self.nbus - 2 * self.n_gen_disp_sh)])

        if self.options.acopf_mode == AcOpfMode.ACOPFslacks:

            Hvu = csc_hstack_numba([csc_zeros(self.npq, self.nbus), diags_bus_ones[self.pq, :],
                                    csc_zeros(self.npq, 2 * self.n_gen_disp_sh + 2 * self.n_br_mon),
                                    -diags_pq_ones, csc_zeros(
                    self.npq,
                    self.npq + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

            Hvl = csc_hstack_numba(
                [csc_zeros(self.npq, self.nbus), -diags_bus_ones[self.pq, :],
                 csc_zeros(self.npq, 2 * self.n_gen_disp_sh + 2 * self.n_br_mon + self.npq),
                 -diags_pq_ones,
                 csc_zeros(self.npq, self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

            Hslsf = csc_hstack_numba([csc_zeros(self.n_br_mon, npfvar), -diags_br_mon_ones,
                                      csc_zeros(self.n_br_mon,
                                                self.n_br_mon + 2 * self.npq + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

            Hslst = csc_hstack_numba([csc_zeros(self.n_br_mon, npfvar + self.n_br_mon), -diags_br_mon_ones,
                                      csc_zeros(self.n_br_mon,
                                                2 * self.npq + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

            Hslvmax = csc_hstack_numba([csc_zeros(self.npq, npfvar + 2 * self.n_br_mon), -diags_pq_ones,
                                        csc_zeros(
                                            self.npq,
                                            self.npq + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

            Hslvmin = csc_hstack_numba(
                [csc_zeros(self.npq, npfvar + 2 * self.n_br_mon + self.npq), -diags_pq_ones,
                 csc_zeros(self.npq, self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

        else:
            # In standard ACOPF mode the Vm block still spans every bus, so the
            # voltage-limit Jacobian must point to the actual PQ-bus columns
            # inside that full-size Vm block instead of assuming the first
            # ``npq`` Vm variables correspond to the PQ buses.
            Hvu = csc_hstack_numba([csc_zeros(self.npq, self.nbus), diags_bus_ones[self.pq, :],
                                    csc_zeros(self.npq, self.NV - 2 * self.nbus)])
            Hvl = csc_hstack_numba([csc_zeros(self.npq, self.nbus), -diags_bus_ones[self.pq, :],
                                    csc_zeros(self.npq, self.NV - 2 * self.nbus)])
            Hslsf = csc_zeros(0, self.NV)
            Hslst = csc_zeros(0, self.NV)
            Hslvmax = csc_zeros(0, self.NV)
            Hslvmin = csc_zeros(0, self.NV)

        if (self.ntapm + self.ntapt) != 0:

            Sftapm = dSfdm[self.br_mon_idx, :].copy()
            Sftapt = dSfdt[self.br_mon_idx, :].copy()
            Sttapm = dStdm[self.br_mon_idx, :].copy()
            Sttapt = dStdt[self.br_mon_idx, :].copy()

            SfX = csc_hstack_numba(
                [Sfva, Sfvm, csc_zeros(self.n_br_mon, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap), Sftapm,
                 Sftapt,
                 csc_zeros(self.n_br_mon, self.n_disp_hvdc + nvc)])
            StX = csc_hstack_numba(
                [Stva, Stvm, csc_zeros(self.n_br_mon, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap), Sttapm,
                 Sttapt,
                 csc_zeros(self.n_br_mon, self.n_disp_hvdc + nvc)])

            if self.options.acopf_mode == AcOpfMode.ACOPFslacks:

                # Equivalent to HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) + Hslsf

                # old: HSfdata = self.Sf.real[SfX.row] * SfX.data.real + self.Sf.imag[SfX.row] * SfX.data.imag
                # old: HSf = 2 * csc((HSfdata, (SfX.row, SfX.col)), shape=(self.n_br_mon, self.NV)) + Hslsf
                # TODO: Fuse 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) into a single-pass Numba CSC row-scaling kernel.
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) + Hslsf

                # old: HStdata = self.St.real[SfX.row] * StX.data.real + self.St.imag[StX.row] * StX.data.imag
                # old: HSt = 2 * csc((HStdata, (StX.row, StX.col)), shape=(self.n_br_mon, self.NV)) + Hslst
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag) + Hslst

            else:

                # Equivalent to HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag)

                # old: HSfdata = self.Sf.real[SfX.row] * SfX.data.real + self.Sf.imag[SfX.row] * SfX.data.imag
                # old: HSf = 2 * csc((HSfdata, (SfX.row, SfX.col)), shape=(self.n_br_mon, self.NV))
                # old: HStdata = self.St.real[StX.row] * StX.data.real + self.St.imag[StX.row] * StX.data.imag
                # old: HSt = 2 * csc((HStdata, (StX.row, StX.col)), shape=(self.n_br_mon, self.NV))
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag)
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag)

            if self.ntapm != 0:
                Htapmu = csc_hstack_numba(
                    [csc_zeros(self.ntapm, npfvar + self.nsl + self.nslcap), csc_diags_numba(np.ones(self.ntapm)),
                     csc_zeros(self.ntapm, self.ntapt + self.n_disp_hvdc + nvc)])

                Htapml = csc_hstack_numba(
                    [csc_zeros(self.ntapm, npfvar + self.nsl + self.nslcap), csc_diags_numba(-np.ones(self.ntapm)),
                     csc_zeros(self.ntapm, self.ntapt + self.n_disp_hvdc + nvc)])

            else:
                Htapmu = csc_zeros(0, self.NV)
                Htapml = csc_zeros(0, self.NV)

            if self.ntapt != 0:
                Htaptu = csc_hstack_numba(
                    [csc_zeros(self.ntapt, npfvar + self.nsl + self.nslcap + self.ntapm),
                     csc_diags_numba(np.ones(self.ntapt)),
                     csc_zeros(self.ntapt, self.n_disp_hvdc + nvc)])
                Htaptl = csc_hstack_numba([csc_zeros(self.ntapt, npfvar + self.nsl + self.nslcap + self.ntapm),
                                           csc_diags_numba(-np.ones(self.ntapt)),
                                           csc_zeros(self.ntapt, self.n_disp_hvdc + nvc)])

            else:
                Htaptu = csc_zeros(0, self.NV)
                Htaptl = csc_zeros(0, self.NV)

        else:
            Sftapm = csc_zeros(self.n_br_mon, self.ntapm)
            Sttapm = csc_zeros(self.n_br_mon, self.ntapm)
            Sftapt = csc_zeros(self.n_br_mon, self.ntapt)
            Sttapt = csc_zeros(self.n_br_mon, self.ntapt)
            Htapmu = csc_zeros(self.ntapm, self.NV)
            Htapml = csc_zeros(self.ntapm, self.NV)
            Htaptu = csc_zeros(self.ntapt, self.NV)
            Htaptl = csc_zeros(self.ntapt, self.NV)

            SfX = csc_hstack_numba(
                [Sfva, Sfvm,
                 csc_zeros(self.n_br_mon, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])
            StX = csc_hstack_numba(
                [Stva, Stvm,
                 csc_zeros(self.n_br_mon, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])

            if self.options.acopf_mode == AcOpfMode.ACOPFslacks:

                # old: HSfdata = self.Sf.real[SfX.row] * SfX.data.real + self.Sf.imag[SfX.row] * SfX.data.imag
                # old: HSf = 2 * csc((HSfdata, (SfX.row, SfX.col)), shape=(self.n_br_mon, self.NV)) + Hslsf
                # TODO: Fuse 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) into a single-pass Numba CSC row-scaling kernel.
                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag) + Hslsf
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag) + Hslst

            else:

                HSf = 2 * (Sfmat.real @ SfX.real + Sfmat.imag @ SfX.imag)
                HSt = 2 * (Stmat.real @ StX.real + Stmat.imag @ StX.imag)

        if self.options.ips_control_q_limits:  # if reactive power control...
            # tanmax curves (simplified capability curves of generators)
            inv_inom2 = np.where(self.Inom > 0.0, 1.0 / np.power(self.Inom, 2.0), 1.0)
            Hqmaxp = 2 * self.Pg[:self.n_gen_disp] * inv_inom2
            Hqmaxq = 2 * self.Qg[:self.n_gen_disp] * inv_inom2

            Hqmaxv_data = self.Vm[self.gen_bus_idx[self.gen_disp_idx]]
            Hqmaxv = csc_from_coo(self.n_gen_disp, self.nbus, np.arange(self.n_gen_disp, dtype=np.int32),
                                  self.gen_bus_idx[self.gen_disp_idx], -2 * Hqmaxv_data, dtype=np.float64)

            Hqmax = csc_hstack_numba(
                [csc_zeros(nqct, self.nbus), Hqmaxv, csc_diags_numba(Hqmaxp), csc_zeros(nqct, self.nsh), csc_diags_numba(Hqmaxq),
                 csc_zeros(nqct, self.nsh),
                 csc_zeros(nqct, self.nsl + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])
        else:
            Hqmax = csc_zeros(nqct, self.NV)

        Hdcu = csc_hstack_numba([csc_zeros(self.n_disp_hvdc, self.NV - self.n_disp_hvdc - nvc),
                                 diags_disp_hvdc_ones, csc_zeros(self.n_disp_hvdc, nvc)])
        Hdcl = csc_hstack_numba([csc_zeros(self.n_disp_hvdc, self.NV - self.n_disp_hvdc - nvc),
                                 -diags_disp_hvdc_ones, csc_zeros(self.n_disp_hvdc, nvc)])

        # Nodal capacity sign constraint Jacobian: d/dx(sign * slcap) = sign * I at slcap positions
        if self.nslcap != 0:
            Hslcap = csc_hstack_numba([csc_zeros(self.nslcap, npfvar + self.nsl),
                                       csc_diags_numba(np.sign(self.nodal_capacity_sign) * np.ones(self.nslcap)),
                                       csc_zeros(self.nslcap, self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])
        else:
            Hslcap = csc_zeros(0, self.NV)

        # old: Hx = sp.vstack([...]).tocsc()
        Hx = csc_vstack_numba([
            HSf,
            HSt,
            Hvu,
            Hpu,
            Hqu,
            Hvl,
            Hpl,
            Hql,
            Hslsf,
            Hslst,
            Hslvmax,
            Hslvmin,
            Htapmu,
            Htapml,
            Htaptu,
            Htaptl,
            Hqmax,
            Hdcu,
            Hdcl,
            Hslcap,
            self._Hx_vsc_lcc_tail,
        ])
        te_hx = timeit.default_timer()

        # HESSIANS ---------------------------------------------------------------------------------------------------------

        if compute_hessians:

            # OBJECTIVE FUNCTION HESS --------------------------------------------------------------------------------------
            ts_fxx = timeit.default_timer()
            if self.nslcap == 0:
                # old: fxx = diags((np.r_[...]) * self.objective_scale).tocsc()
                fxx = csc_diags_numba((np.r_[
                    np.zeros(2 * self.nbus),
                    2 * self.c2 * (self.Sbase * self.Sbase),
                    np.zeros(self.n_gen_disp_sh + self.nsl + self.nslcap + self.ntapm + self.ntapt
                             + self.n_disp_hvdc + nvc)
                ]) * self.objective_scale)
            else:
                fxx = csc_zeros(self.NV, self.NV)

            te_fxx = timeit.default_timer()
            # EQUALITY CONSTRAINTS HESS ------------------------------------------------------------------------------------
            '''
            The following matrix represents the structure of the hessian matrix for the equality constraints

                         N         N         Ng        Ng       nsl       ntapm       ntapt       ndc        vsc
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               N    |  Gvava  |  Gvavm  |  Gvapg  |  Gvaqg  |  Gvasl  |  Gvatapm  |  Gvatapt  |  Gvapdc  | Gvavsc   |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               N    |  Gvmva  |  Gvmvm  |  Gvmpg  |  Gvmqg  |  Gvmsl  |  Gvmtapm  |  Gvmtapt  |  Gvmpdc  | Gvmvsc   |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               Ng   |  Gpgva  |  Gpgvm  |  Gpgpg  |  Gpgqg  |  Gpgsl  |  Gpgtapm  |  Gpgtapt  |  Gpgpdc  | Gpgvsc   |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               Ng   |  Gqgva  |  Gqgvm  |  Gqgpg  |  Gqgqg  |  Gqgsl  |  Gqgtapm  |  Gqgtapt  |  Gqgpdc  | Gqgvsc   |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               nsl  |  Gslva  |  Gslvm  |  Gslpg  |  Gslqg  |  Gslsl  |  Gsltapm  |  Gsltapt  |  Gslpdc  | Gslvsc   |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              ntapm | Gtapmva | Gtapmvm | Gtapmpg | Gtapmqg | Gtapmsl | Gtapmtapm | Gtapmtapt | Gtapmpdc | Gtapmvsc |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              ntapt | Gtaptva | Gtaptvm | Gtaptpg | Gtaptqg | Gtaptsl | Gtapttapm | Gtapttapt | Gtaptpdc | Gtaptvsc |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               ndc  | Gpdcva  | Gpdcvm  | Gpdcpg  | Gpdcqg  | Gpdcsl  | Gpdctapm  | Gpdctapt  | Gpdcpdc  | Gpdcvsc  |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
               vsc  | Gvscva  | Gvscvm  | Gvscpg  | Gvscqg  | Gvscsl  | Gvsctapm  | Gvsctapt  | Gvscpdc  | Gvscvsc  |
                    +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+

            The VSC extension adds a trailing variable group
            vsc = [Pt | Qt | Pf | It | slV] (one extra row/col band), so Gxx is
            full (NV x NV). The Pfdc/AC blocks above are unchanged. The only
            non-zero VSC second derivatives come from the two new equality rows
            (weighted by their multipliers lam_loss, lam_curd):

              loss   : d2/dIt2 = 2*a3
              curdef : d2/dIt2 = 2*Vm[T]^2 ;  d2/dVm[T]2 = 2*It^2 ;
                       d2/dIt dVm[T] = 4*It*Vm[T] ;  d2/dPt2 = d2/dQt2 = -2
            '''
            ts_gxx = timeit.default_timer()
            # P
            lam_p = lam[0: self.nbus]
            lam_diag_p = csc_diags_numba(lam_p)

            if self.has_load_current:
                Ibus = Ibus + self.load_current_pu
            else:
                pass
            # old: B_p = np.conj(self.admittances.Ybus @ Vmat)
            # old: D_p = np.conj(self.admittances.Ybus).T @ Vmat
            # old: I_p = np.conj(Vmat) @ (D_p @ lam_diag_p - diags(D_p @ lam_p))
            # old: F_p = lam_diag_p @ Vmat @ (B_p - diags(np.conj(Ibus)))
            B_p = (Ybus_c @ Vmat).conj()
            D_p = Ybus_c.conj().T @ Vmat
            I_p = Vmat.conj() @ (D_p @ lam_diag_p - csc_diags_numba(D_p @ lam_p))
            F_p = lam_diag_p @ Vmat @ (B_p - csc_diags_numba(np.conj(Ibus)))
            C_p = lam_diag_p @ Vmat @ B_p

            Gaa_p = I_p + F_p
            Gva_p = 1j * vm_inv @ (I_p - F_p)
            Gvv_p = vm_inv @ (C_p + C_p.T) @ vm_inv

            # Q
            lam_q = lam[self.nbus: 2 * self.nbus]
            lam_diag_q = csc_diags_numba(lam_q)

            B_q = (Ybus_c @ Vmat).conj()
            D_q = Ybus_c.conj().T @ Vmat
            I_q = Vmat.conj() @ (D_q @ lam_diag_q - csc_diags_numba(D_q @ lam_q))
            F_q = lam_diag_q @ Vmat @ (B_q - csc_diags_numba(np.conj(Ibus)))
            C_q = lam_diag_q @ Vmat @ B_q

            Gaa_q = I_q + F_q
            Gva_q = 1j * vm_inv @ (I_q - F_q)
            Gvv_q = vm_inv @ (C_q + C_q.T) @ vm_inv

            Gaa = Gaa_p.real + Gaa_q.imag
            Gva = Gva_p.real + Gva_q.imag
            Gav = Gva.T
            Gvv = Gvv_p.real + Gvv_q.imag
            if self.has_exponential_load:
                exp_curvature: CxVec = -self.nc.load_data.get_exponential_power_d2S_dVm2_per_bus(self.Vm) / self.Sbase
                # old: Gvv = Gvv + sp.diags(lam_p * exp_curvature.real + lam_q * exp_curvature.imag, format="csc")
                Gvv = Gvv + csc_diags_numba(lam_p * exp_curvature.real + lam_q * exp_curvature.imag)
            else:
                pass

            (GSdmdm, dSfdmdm, dStdmdm,
             GSdmdvm, dSfdmdvm, dStdmdvm,
             GSdmdva, dSfdmdva, dStdmdva,
             GSdmdt, dSfdmdt, dStdmdt,
             GSdtdt, dSfdtdt, dStdtdt,
             GSdtdvm, dSfdtdvm, dStdtdvm,
             GSdtdva, dSfdtdva, dStdtdva) = self.compute_branch_power_second_derivatives(lam[0: 2 * self.nbus],
                                                                                         mu[0: 2 * self.n_br_mon])

            if self.ntapm + self.ntapt != 0:
                G1 = csc_hstack_numba(
                    [Gaa, Gav, csc_zeros(self.nbus, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap), GSdmdva,
                     GSdtdva,
                     csc_zeros(self.nbus, self.n_disp_hvdc + nvc)])
                G2 = csc_hstack_numba(
                    [Gva, Gvv, csc_zeros(self.nbus, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap), GSdmdvm,
                     GSdtdvm,
                     csc_zeros(self.nbus, self.n_disp_hvdc + nvc)])
                G3 = csc_hstack_numba(
                    [GSdmdva.T, GSdmdvm.T, csc_zeros(self.ntapm, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap),
                     GSdmdm, GSdmdt.T, csc_zeros(self.ntapm, self.n_disp_hvdc + nvc)])
                G4 = csc_hstack_numba(
                    [GSdtdva.T, GSdtdvm.T, csc_zeros(self.ntapt, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap),
                     GSdmdt, GSdtdt, csc_zeros(self.ntapt, self.n_disp_hvdc + nvc)])

                # old: Gxx = sp.vstack([G1, G2, lil_matrix((2 * self.n_gen_disp_sh + self.nsl + self.nslcap, self.NV)), G3, G4, lil_matrix((self.n_disp_hvdc + nvc, self.NV))]).tocsc()
                Gxx = csc_vstack_numba(
                    [G1, G2, csc_zeros(2 * self.n_gen_disp_sh + self.nsl + self.nslcap, self.NV), G3, G4,
                     csc_zeros(self.n_disp_hvdc + nvc, self.NV)])

            else:
                G1 = csc_hstack_numba(
                    [Gaa, Gav,
                     csc_zeros(self.nbus,
                               2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])
                G2 = csc_hstack_numba(
                    [Gva, Gvv,
                     csc_zeros(self.nbus,
                               2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])
                # old: Gxx = sp.vstack([G1, G2, lil_matrix((2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc, self.NV))]).tocsc()
                Gxx = csc_vstack_numba(
                    [G1, G2, csc_zeros(2 * self.n_gen_disp_sh + self.nsl + self.nslcap
                                       + self.n_disp_hvdc + nvc, self.NV)])

            # VSC equality-constraint second derivatives (loss + Ilim rows),
            # weighted by their multipliers. -It<=0 / It-rate<=0 are linear.
            if self.nvsc:
                base = 2 * self.nbus + self.n_slack + self.npv
                lam_loss = lam[base: base + self.nvsc]
                lam_curd = lam[base + self.nvsc: base + 2 * self.nvsc]
                col_Vm_t = self.nbus + self.T_vsc
                alpha3_eff = self.vsc_alpha3.copy()
                if self.n_lcc:
                    alpha3_eff[self.lcc_idx] = 0.0
                hr = np.concatenate([col_It,
                                     col_It, col_Vm_t, col_It, col_Vm_t,
                                     col_Pt, col_Qt])
                hc = np.concatenate([col_It,
                                     col_It, col_Vm_t, col_Vm_t, col_It,
                                     col_Pt, col_Qt])
                hv = np.concatenate([lam_loss * 2.0 * alpha3_eff,
                                     lam_curd * 2.0 * vm_t ** 2,
                                     lam_curd * 2.0 * self.It_vsc ** 2,
                                     lam_curd * 4.0 * self.It_vsc * vm_t,
                                     lam_curd * 4.0 * self.It_vsc * vm_t,
                                     lam_curd * (-2.0) * np.ones(self.nvsc),
                                     lam_curd * (-2.0) * np.ones(self.nvsc)])
                if self.n_lcc:
                    _lk = self.lcc_idx
                    lam_ll = lam_loss[_lk]
                    vm_f_l = self.Vm[self.lcc_F]
                    vm_t_l = self.Vm[self.lcc_T]
                    pf_l = self.Pf_vsc[_lk]
                    col_vmf_l = self.nbus + self.lcc_F
                    col_vmt_l = self.nbus + self.lcc_T
                    col_pf_l = col_Pf[_lk]

                    # LCC copper loss Hessian: kloss * (pf / vmf)^2
                    d2_pf2 = lam_ll * 2.0 * self.lcc_kloss / (vm_f_l ** 2)
                    d2_vmf2 = lam_ll * 6.0 * self.lcc_kloss * (pf_l ** 2) / (vm_f_l ** 4)
                    d2_pf_vmf = lam_ll * (-4.0) * self.lcc_kloss * pf_l / (vm_f_l ** 3)

                    lcc_base = base + 2 * self.nvsc
                    lam_b = lam[lcc_base: lcc_base + self.n_lcc]
                    lam_o = lam[lcc_base + self.n_lcc: lcc_base + 2 * self.n_lcc]
                    lam_r = lam[lcc_base + 2 * self.n_lcc: lcc_base + 3 * self.n_lcc]

                    a_l = self.alpha_lcc
                    mu_l = self.mu_lcc
                    cos_a = np.cos(a_l)
                    sin_a = np.sin(a_l)
                    cos_am = np.cos(a_l + mu_l)
                    sin_am = np.sin(a_l + mu_l)
                    cos_2a = np.cos(2.0 * a_l)
                    sin_2a = np.sin(2.0 * a_l)
                    cos_2am = np.cos(2.0 * (a_l + mu_l))
                    sin_2am = np.sin(2.0 * (a_l + mu_l))

                    # Bridge + Overlap + Reactive Hessian entries
                    c_diff = cos_a - cos_am
                    s_diff = -sin_a + sin_am
                    fq = 2.0 * mu_l + sin_2a - sin_2am
                    dfq_da = 2.0 * (cos_2a - cos_2am)
                    dfq_dmu = 2.0 * (1.0 - cos_2am)

                    lcc_hr = np.concatenate([
                        col_pf_l, col_vmf_l, col_pf_l, col_vmf_l,
                        # Bridge
                        col_vmf_l, col_vmt_l, col_vmf_l, col_vmt_l, col_alpha_lcc, col_vmf_l, col_alpha_lcc, col_alpha_lcc,
                        # Overlap
                        col_vmt_l, col_vmf_l, col_vmt_l, col_alpha_lcc, col_vmf_l, col_alpha_lcc,
                        col_vmt_l, col_mu_lcc, col_vmf_l, col_mu_lcc,
                        col_alpha_lcc, col_alpha_lcc, col_mu_lcc, col_mu_lcc,
                        # Reactive
                        col_vmt_l, col_vmt_l, col_alpha_lcc, col_vmt_l, col_mu_lcc,
                        col_alpha_lcc, col_alpha_lcc, col_mu_lcc, col_mu_lcc,
                    ])
                    lcc_hc = np.concatenate([
                        col_pf_l, col_vmf_l, col_vmf_l, col_pf_l,
                        # Bridge
                        col_vmf_l, col_vmf_l, col_vmt_l, col_alpha_lcc, col_vmt_l, col_alpha_lcc, col_vmf_l, col_alpha_lcc,
                        # Overlap
                        col_vmf_l, col_vmt_l, col_alpha_lcc, col_vmt_l, col_alpha_lcc, col_vmf_l,
                        col_mu_lcc, col_vmt_l, col_mu_lcc, col_vmf_l,
                        col_alpha_lcc, col_mu_lcc, col_alpha_lcc, col_mu_lcc,
                        # Reactive
                        col_vmt_l, col_alpha_lcc, col_vmt_l, col_mu_lcc, col_vmt_l,
                        col_alpha_lcc, col_mu_lcc, col_alpha_lcc, col_mu_lcc,
                    ])
                    lcc_hv = np.concatenate([
                        d2_pf2, d2_vmf2, d2_pf_vmf, d2_pf_vmf,
                        # Bridge
                        lam_b * 2.0 * self.lcc_d,
                        lam_b * (-self.lcc_ku * cos_a),
                        lam_b * (-self.lcc_ku * cos_a),
                        lam_b * (self.lcc_ku * vm_f_l * sin_a),
                        lam_b * (self.lcc_ku * vm_f_l * sin_a),
                        lam_b * (self.lcc_ku * vm_t_l * sin_a),
                        lam_b * (self.lcc_ku * vm_t_l * sin_a),
                        lam_b * (self.lcc_ku * vm_t_l * vm_f_l * cos_a),
                        # Overlap
                        lam_o * c_diff,
                        lam_o * c_diff,
                        lam_o * (vm_f_l * s_diff),
                        lam_o * (vm_f_l * s_diff),
                        lam_o * (vm_t_l * s_diff),
                        lam_o * (vm_t_l * s_diff),
                        lam_o * (vm_f_l * sin_am),
                        lam_o * (vm_f_l * sin_am),
                        lam_o * (vm_t_l * sin_am),
                        lam_o * (vm_t_l * sin_am),
                        lam_o * (vm_t_l * vm_f_l * (-cos_a + cos_am)),
                        lam_o * (vm_t_l * vm_f_l * cos_am),
                        lam_o * (vm_t_l * vm_f_l * cos_am),
                        lam_o * (vm_t_l * vm_f_l * cos_am),
                        # Reactive
                        lam_r * (-2.0 * self.lcc_kq * fq),
                        lam_r * (-2.0 * self.lcc_kq * vm_t_l * dfq_da),
                        lam_r * (-2.0 * self.lcc_kq * vm_t_l * dfq_da),
                        lam_r * (-2.0 * self.lcc_kq * vm_t_l * dfq_dmu),
                        lam_r * (-2.0 * self.lcc_kq * vm_t_l * dfq_dmu),
                        lam_r * (-4.0 * self.lcc_kq * (vm_t_l ** 2) * (-sin_2a + sin_2am)),
                        lam_r * (-4.0 * self.lcc_kq * (vm_t_l ** 2) * sin_2am),
                        lam_r * (-4.0 * self.lcc_kq * (vm_t_l ** 2) * sin_2am),
                        lam_r * (-4.0 * self.lcc_kq * (vm_t_l ** 2) * sin_2am),
                    ])
                    hr = np.concatenate([hr, lcc_hr])
                    hc = np.concatenate([hc, lcc_hc])
                    hv = np.concatenate([hv, lcc_hv])
                # old: Gxx = (Gxx + csc_matrix((hv, (hr, hc)), shape=(self.NV, self.NV))).tocsc()
                Gxx = Gxx + csc_from_coo(self.NV, self.NV, hr, hc, hv, dtype=np.float64)

            te_gxx = timeit.default_timer()
            # INEQUALITY CONSTRAINTS HESS ----------------------------------------------------------------------------------
            '''
            The following matrix represents the structure of the hessian matrix for the inequality constraints

                        N         N         Ng        Ng       nsl       ntapm       ntapt       ndc        vsc
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              N    |  Hvava  |  Hvavm  |  Hvapg  |  Hvaqg  |  Hvasl  |  Hvatapm  |  Hvatapt  |  Hvapdc  | Hvavsc   |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              N    |  Hvmva  |  Hvmvm  |  Hvmpg  |  Hvmqg  |  Hvmsl  |  Hvmtapm  |  Hvmtapt  |  Hvmpdc  | Hvmvsc   |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              Ng   |  Hpgva  |  Hpgvm  |  Hpgpg  |  Hpgqg  |  Hpgsl  |  Hpgtapm  |  Hpgtapt  |  Hpgpdc  | Hpgvsc   |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              Ng   |  Hqgva  |  Hqgvm  |  Hqgpg  |  Hqgqg  |  Hqgsl  |  Hqgtapm  |  Hqgtapt  |  Hqgpdc  | Hqgvsc   |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              nsl  |  Hslva  |  Hslvm  |  Hslpg  |  Hslqg  |  Hslsl  |  Hsltapm  |  Hsltapt  |  Hslpdc  | Hslvsc   |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
             ntapm | Htapmva | Htapmvm | Htapmpg | Htapmqg | Htapmsl | Htapmtapm | Htapmtapt | Htapmpdc | Htapmvsc |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
             ntapt | Htaptva | Htaptvm | Htaptpg | Htaptqg | Htaptsl | Htapttapm | Htapttapt | Htaptpdc | Htaptvsc |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              ndc  | Hpdcva  | Hpdcvm  | Hpdcpg  | Hpdcqg  | Hpdcsl  | Hpdctapm  | Hpdctapt  | Hpdcpdc  | Hpdcvsc  |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+
              vsc  | Hvscva  | Hvscvm  | Hvscpg  | Hvscqg  | Hvscsl  | Hvsctapm  | Hvsctapt  | Hvscpdc  | Hvscvsc  |
                   +---------+---------+---------+---------+---------+-----------+-----------+----------+----------+

            Hxx is padded to the full (NV x NV) including the trailing
            vsc = [Pt | Qt | Pf | It | slV] band. The three VSC inequalities
            (-It <= 0, It - rate/Sb (- slV) <= 0, -slV <= 0) are all linear, so
            their second derivative is zero
               '''

            ts_hxx = timeit.default_timer()

            muf = mu[0: self.n_br_mon]
            mut = mu[self.n_br_mon: 2 * self.n_br_mon]
            muf_mat = csc_diags_numba(muf)
            mut_mat = csc_diags_numba(mut)
            Smuf_mat = csc_diags_numba(Sfmat.conj() @ muf)
            Smut_mat = csc_diags_numba(Stmat.conj() @ mut)

            # old: Af = np.conj(Yf_mon).T @ Smuf_mat @ self.Cfmon
            # old: Bf = np.conj(Vmat) @ Af @ Vmat
            # old: Df = diags(Af @ self.V) @ np.conj(Vmat)
            # old: Ef = diags(Af.T @ np.conj(self.V)) @ Vmat
            Af = Yf_mon.conj().T @ Smuf_mat @ self.Cfmon
            Bf = Vmat.conj() @ Af @ Vmat
            Df = csc_diags_numba(Af @ self.V) @ Vmat.conj()
            Ef = csc_diags_numba(Af.T @ np.conj(self.V)) @ Vmat
            Ff = Bf + Bf.T
            Sfvava = Ff - Df - Ef
            Sfvmva = 1j * vm_inv @ (Bf - Bf.T - Df + Ef)
            Sfvavm = Sfvmva.T
            Sfvmvm = vm_inv @ Ff @ vm_inv

            if self.options.ips_control_q_limits:  # using reactive power control
                q_start: int = len(mu) - self.n_gen_disp - 2 * self.n_disp_hvdc
                mu_q: Vec = mu[q_start: q_start + self.n_gen_disp]
                inv_inom2 = np.where(self.Inom > 0.0, 1.0 / np.power(self.Inom, 2.0), 1.0)
                q_diag: Vec = 2.0 * mu_q * inv_inom2

                Hqpgpg = csc_diags_numba(np.r_[q_diag, np.zeros(self.nsh)])
                Hqqgqg = csc_diags_numba(np.r_[q_diag, np.zeros(self.nsh)])
                Hqvmvm = (self.Cdispgen @ csc_diags_numba(-2.0 * mu_q) @ self.Cdispgen_t)
            else:
                Hqpgpg = csc_zeros(self.n_gen_disp_sh, self.n_gen_disp_sh)
                Hqqgqg = csc_zeros(self.n_gen_disp_sh, self.n_gen_disp_sh)
                Hqvmvm = csc_zeros(self.nbus, self.nbus)

            Hfvava = 2 * (Sfvava + Sfva.T @ muf_mat @ Sfva.conj()).real
            Hfvmva = 2 * (Sfvmva + Sfvm.T @ muf_mat @ Sfva.conj()).real
            Hfvavm = 2 * (Sfvavm + Sfva.T @ muf_mat @ Sfvm.conj()).real
            Hfvmvm = 2 * (Sfvmvm + Sfvm.T @ muf_mat @ Sfvm.conj()).real

            # old: At = np.conj(Yt_mon).T @ Smut_mat @ self.Ctmon
            # old: Bt = np.conj(Vmat) @ At @ Vmat
            # old: Dt = diags(At @ self.V) @ np.conj(Vmat)
            # old: Et = diags(At.T @ np.conj(self.V)) @ Vmat
            At = Yt_mon.conj().T @ Smut_mat @ self.Ctmon
            Bt = Vmat.conj() @ At @ Vmat
            Dt = csc_diags_numba(At @ self.V) @ Vmat.conj()
            Et = csc_diags_numba(At.T @ np.conj(self.V)) @ Vmat
            Ft = Bt + Bt.T
            Stvava = Ft - Dt - Et
            Stvmva = 1j * vm_inv @ (Bt - Bt.T - Dt + Et)
            Stvavm = Stvmva.T
            Stvmvm = vm_inv @ Ft @ vm_inv

            Htvava = 2 * (Stvava + Stva.T @ mut_mat @ Stva.conj()).real
            Htvmva = 2 * (Stvmva + Stvm.T @ mut_mat @ Stva.conj()).real
            Htvavm = 2 * (Stvavm + Stva.T @ mut_mat @ Stvm.conj()).real
            Htvmvm = 2 * (Stvmvm + Stvm.T @ mut_mat @ Stvm.conj()).real

            if self.ntapm + self.ntapt != 0:

                Hftapmva = 2 * (dSfdmdva.T + Sftapm.T @ muf_mat @ Sfva.conj()).real
                Hftapmvm = 2 * (dSfdmdvm.T + Sftapm.T @ muf_mat @ Sfvm.conj()).real
                Hftaptva = 2 * (dSfdtdva.T + Sftapt.T @ muf_mat @ Sfva.conj()).real
                Hftaptvm = 2 * (dSfdtdvm.T + Sftapt.T @ muf_mat @ Sfvm.conj()).real
                Hftapmtapm = 2 * (dSfdmdm.T + Sftapm.T @ muf_mat @ Sftapm.conj()).real
                Hftapttapt = 2 * (dSfdtdt.T + Sftapt.T @ muf_mat @ Sftapt.conj()).real
                Hftapmtapt = 2 * (dSfdmdt.T + Sftapm.T @ muf_mat @ Sftapt.conj()).real

                Httapmva = 2 * (dStdmdva.T + Sttapm.T @ mut_mat @ Stva.conj()).real
                Httapmvm = 2 * (dStdmdvm.T + Sttapm.T @ mut_mat @ Stvm.conj()).real
                Httaptva = 2 * (dStdtdva.T + Sttapt.T @ mut_mat @ Stva.conj()).real
                Httaptvm = 2 * (dStdtdvm.T + Sttapt.T @ mut_mat @ Stvm.conj()).real
                Httapmtapm = 2 * (dStdmdm.T + Sttapm.T @ mut_mat @ Sttapm.conj()).real
                Httapttapt = 2 * (dStdtdt.T + Sttapt.T @ mut_mat @ Sttapt.conj()).real
                Httapmtapt = 2 * (dStdmdt.T + Sttapm.T @ mut_mat @ Sttapt.conj()).real

                H1 = csc_hstack_numba([Hfvava + Htvava,
                                       Hfvavm + Htvavm,
                                       csc_zeros(self.nbus, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap),
                                       Hftapmva.T + Httapmva.T,
                                       Hftaptva.T + Httaptva.T,
                                       csc_zeros(self.nbus, self.n_disp_hvdc + nvc)])

                H2 = csc_hstack_numba([Hfvmva + Htvmva,
                                       Hfvmvm + Htvmvm + Hqvmvm,
                                       csc_zeros(self.nbus, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap),
                                       Hftapmvm.T + Httapmvm.T,
                                       Hftaptvm.T + Httaptvm.T,
                                       csc_zeros(self.nbus, self.n_disp_hvdc + nvc)])

                H3 = csc_hstack_numba(
                    [csc_zeros(self.n_gen_disp_sh, 2 * self.nbus), Hqpgpg, csc_zeros(
                        self.n_gen_disp_sh,
                        self.n_gen_disp_sh + self.nsl + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

                H4 = csc_hstack_numba(
                    [csc_zeros(self.n_gen_disp_sh,
                               2 * self.nbus + self.n_gen_disp_sh),
                     Hqqgqg,
                     csc_zeros(self.n_gen_disp_sh,
                               self.nsl + self.nslcap + self.ntapm + self.ntapt + self.n_disp_hvdc + nvc)])

                H5 = csc_hstack_numba([Hftapmva + Httapmva,
                                       Hftapmvm + Httapmvm,
                                       csc_zeros(self.ntapm, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap),
                                       Hftapmtapm + Httapmtapm,
                                       Hftapmtapt + Httapmtapt,
                                       csc_zeros(self.ntapm, self.n_disp_hvdc + nvc)])

                H6 = csc_hstack_numba([Hftaptva + Httaptva,
                                       Hftaptvm + Httaptvm,
                                       csc_zeros(self.ntapt, 2 * self.n_gen_disp_sh + self.nsl + self.nslcap),
                                       Hftapmtapt.T + Httapmtapt.T,
                                       Hftapttapt + Httapttapt,
                                       csc_zeros(self.ntapt, self.n_disp_hvdc + nvc)])

                # old: Hxx = sp.vstack([H1, H2, H3, H4, lil_matrix((self.nsl + self.nslcap, self.NV)), H5, H6, lil_matrix((self.n_disp_hvdc + nvc, self.NV))]).tocsc()
                Hxx = csc_vstack_numba([H1, H2, H3, H4, csc_zeros(self.nsl + self.nslcap, self.NV), H5, H6,
                                        csc_zeros(self.n_disp_hvdc + nvc, self.NV)])

            else:
                H1 = csc_hstack_numba([Hfvava + Htvava,
                                       Hfvavm + Htvavm,
                                       csc_zeros(self.nbus,
                                                 2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])

                H2 = csc_hstack_numba([Hfvmva + Htvmva,
                                       Hfvmvm + Htvmvm + Hqvmvm,
                                       csc_zeros(self.nbus,
                                                 2 * self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])

                H3 = csc_hstack_numba([csc_zeros(self.n_gen_disp_sh, 2 * self.nbus),
                                       Hqpgpg,
                                       csc_zeros(self.n_gen_disp_sh,
                                                 self.n_gen_disp_sh + self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])

                H4 = csc_hstack_numba([csc_zeros(self.n_gen_disp_sh, 2 * self.nbus + self.n_gen_disp_sh), Hqqgqg,
                                       csc_zeros(self.n_gen_disp_sh, self.nsl + self.nslcap + self.n_disp_hvdc + nvc)])

                # old: Hxx = sp.vstack([H1, H2, H3, H4, lil_matrix((self.nsl + self.nslcap + self.n_disp_hvdc + nvc, self.NV))]).tocsc()
                Hxx = csc_vstack_numba([H1, H2, H3, H4,
                                        csc_zeros(self.nsl + self.nslcap + self.n_disp_hvdc + nvc, self.NV)])

            te_hxx = timeit.default_timer()
        else:
            # Return empty structures
            fxx = csc_zeros(self.NV, self.NV)
            Gxx = csc_zeros(self.NV, self.NV)
            Hxx = csc_zeros(self.NV, self.NV)
            ts_fxx = 0
            te_fxx = 0
            ts_gxx = 0
            te_gxx = 0
            ts_hxx = 0
            te_hxx = 0

        # # Save to csv fx, Gx, Hx, fxx, Gxx, Hxx
        #
        # fx.tofile('fx_n.csv', sep=',')
        # Gx.toarray().tofile('Gx_n.csv', sep=',')
        # Hx.toarray().tofile('Hx_n.csv', sep=',')
        # fxx.toarray().tofile('fxx_n.csv', sep=',')
        # Gxx.toarray().tofile('Gxx_n.csv', sep=',')
        # Hxx.toarray().tofile('Hxx_n.csv', sep=',')

        #
        # print(1000 * np.array([te_fx - ts_fx,
        #                        te_gx - ts_gx,
        #                        te_hx - ts_hx,
        #                        te_fxx - ts_fxx,
        #                        te_gxx - ts_gxx,
        #                        te_hxx - ts_hxx]), 100 * np.array([te_fx - ts_fx,
        #                                                           te_gx - ts_gx,
        #                                                           te_hx - ts_hx,
        #                                                           te_fxx - ts_fxx,
        #                                                           te_gxx - ts_gxx,
        #                                                           te_hxx - ts_hxx]) / (te_hxx - ts_fx))

        return fx, Gx, Hx, fxx, Gxx, Hxx

    def compute_branch_power_derivatives(self) -> Tuple[Csc, Csc, Csc, Csc, Csc, Csc]:
        """
        Compute first power derivatives with respect to the tap variables.

        :return: Tuple of ``[dSbusdm, dSfdm, dStdm, dSbusdt, dSfdtau, dStdtau]`` as ``Csc`` matrices.
        """
        ys = 1.0 / (self.R + 1.0j * self.X + 1e-20)

        nbr = len(self.all_tap_m)
        # old: dSfdm = lil_matrix((nbr, self.ntapm), dtype=complex)
        # old: dStdm = lil_matrix((nbr, self.ntapm), dtype=complex)
        # old: dSfdtau = lil_matrix((nbr, self.ntapt), dtype=complex)
        # old: dStdtau = lil_matrix((nbr, self.ntapt), dtype=complex)
        dSfdm_coo: CooAccumulator = CooAccumulator(nbr, self.ntapm, dtype=np.complex128)
        dStdm_coo: CooAccumulator = CooAccumulator(nbr, self.ntapm, dtype=np.complex128)
        dSfdtau_coo: CooAccumulator = CooAccumulator(nbr, self.ntapt, dtype=np.complex128)
        dStdtau_coo: CooAccumulator = CooAccumulator(nbr, self.ntapt, dtype=np.complex128)

        for k_pos, k in enumerate(self.k_m):
            Vf = self.V[self.from_idx[k]]
            Vt = self.V[self.to_idx[k]]
            mp = self.all_tap_m[k]
            tau = self.all_tap_tau[k]
            yk = ys[k]
            mp2 = np.power(mp, 2)

            # First derivatives with respect to the tap module.
            # Each branch is computed individually and stored
            dSfdm_coo.add(k, k_pos, Vf * (
                    (-2 * np.conj(yk * Vf) / np.power(mp, 3)) + np.conj(yk * Vt) / (mp2 * np.exp(1j * tau))))
            dStdm_coo.add(k, k_pos, Vt * (np.conj(yk * Vf) / (mp2 * np.exp(-1j * tau))))

        for k_pos, k in enumerate(self.k_tau):
            Vf = self.V[self.from_idx[k]]
            Vt = self.V[self.to_idx[k]]
            mp = self.all_tap_m[k]
            tau = self.all_tap_tau[k]
            yk = ys[k]

            # First derivatives with respect to the tap phase.
            # Each branch is computed individually and stored
            dSfdtau_coo.add(k, k_pos, Vf * 1j * np.conj(yk * Vt) / (mp * np.exp(1j * tau)))
            dStdtau_coo.add(k, k_pos, Vt * -1j * np.conj(yk * Vf) / (mp * np.exp(-1j * tau)))

        dSfdm: Csc = dSfdm_coo.to_csc()
        dStdm: Csc = dStdm_coo.to_csc()
        dSfdtau: Csc = dSfdtau_coo.to_csc()
        dStdtau: Csc = dStdtau_coo.to_csc()

        # Bus power injection is computed using the 'from' and 'to' powers and their connectivity matrices
        # old: dSbusdm = self.admittances.Cf.T @ dSfdm + self.admittances.Ct.T @ dStdm
        # old: dSbusdt = self.admittances.Cf.T @ dSfdtau + self.admittances.Ct.T @ dStdtau
        Cf_csc: Csc = as_csc(self.admittances.Cf).astype_complex()
        Ct_csc: Csc = as_csc(self.admittances.Ct).astype_complex()
        dSbusdm: Csc = Cf_csc.T @ dSfdm + Ct_csc.T @ dStdm
        dSbusdt: Csc = Cf_csc.T @ dSfdtau + Ct_csc.T @ dStdtau

        return dSbusdm, dSfdm, dStdm, dSbusdt, dSfdtau, dStdtau

    def compute_branch_power_second_derivatives(self, lam: Vec, mu: Vec) -> Tuple[
        Csc, Csc, Csc,
        Csc, Csc, Csc,
        Csc, Csc, Csc,
        Csc, Csc, Csc,
        Csc, Csc, Csc,
        Csc, Csc, Csc,
        Csc, Csc, Csc]:

        """
        Compute power second derivatives with respect to tap variables.

        :param lam: Lambda multiplier vector.
        :param mu: Mu multiplier vector.
        :return: Power second derivatives with respect to tap variables as ``Csc`` matrices.
        """
        ys = 1.0 / (self.R + 1.0j * self.X + 1e-20)

        # old: dSbusdmdm = lil_matrix((self.ntapm, self.ntapm)) ... (21 lil_matrix accumulators)
        dSbusdmdm_c: CooAccumulator = CooAccumulator(self.ntapm, self.ntapm, dtype=np.float64)
        dSfdmdm_c: CooAccumulator = CooAccumulator(self.ntapm, self.ntapm, dtype=np.complex128)
        dStdmdm_c: CooAccumulator = CooAccumulator(self.ntapm, self.ntapm, dtype=np.complex128)

        dSbusdmdva_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapm, dtype=np.float64)
        dSfdmdva_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapm, dtype=np.complex128)
        dStdmdva_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapm, dtype=np.complex128)

        dSbusdmdvm_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapm, dtype=np.float64)
        dSfdmdvm_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapm, dtype=np.complex128)
        dStdmdvm_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapm, dtype=np.complex128)

        dSbusdtdt_c: CooAccumulator = CooAccumulator(self.ntapt, self.ntapt, dtype=np.float64)
        dSfdtdt_c: CooAccumulator = CooAccumulator(self.ntapt, self.ntapt, dtype=np.complex128)
        dStdtdt_c: CooAccumulator = CooAccumulator(self.ntapt, self.ntapt, dtype=np.complex128)

        dSbusdtdva_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapt, dtype=np.float64)
        dSfdtdva_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapt, dtype=np.complex128)
        dStdtdva_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapt, dtype=np.complex128)

        dSbusdtdvm_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapt, dtype=np.float64)
        dSfdtdvm_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapt, dtype=np.complex128)
        dStdtdvm_c: CooAccumulator = CooAccumulator(self.nbus, self.ntapt, dtype=np.complex128)

        dSbusdmdt_c: CooAccumulator = CooAccumulator(self.ntapt, self.ntapm, dtype=np.float64)
        dSfdmdt_c: CooAccumulator = CooAccumulator(self.ntapt, self.ntapm, dtype=np.complex128)
        dStdmdt_c: CooAccumulator = CooAccumulator(self.ntapt, self.ntapm, dtype=np.complex128)

        for m_pos, k in enumerate(self.k_m):
            f = self.from_idx[k]
            t = self.to_idx[k]
            Vf = self.V[f]
            Vt = self.V[t]
            mp = self.all_tap_m[k]
            tau = self.all_tap_tau[k]
            yk = ys[k]
            tap_unit = np.exp(1j * tau)
            tap_unit_c = np.exp(-1j * tau)

            # For each line with a module controlled transformer, compute its second derivatives w.r.t. the tap module and
            # the rest of the variables.
            mp2 = mp * mp
            mp3 = mp2 * mp
            mp4 = mp3 * mp
            dSfdmdm_ = Vf * ((6 * np.conj(yk * Vf) / mp4) - 2 * np.conj(yk * Vt) / (mp3 * tap_unit))
            dStdmdm_ = - Vt * 2 * np.conj(yk * Vf) / (mp3 * tap_unit_c)

            dSfdmdva_f = Vf * 1j * np.conj(yk * Vt) / (mp2 * tap_unit)
            dSfdmdva_t = - Vf * 1j * np.conj(yk * Vt) / (mp2 * tap_unit)

            dStdmdva_f = - Vt * 1j * np.conj(yk * Vf) / (mp2 * tap_unit_c)
            dStdmdva_t = Vt * 1j * np.conj(yk * Vf) / (mp2 * tap_unit_c)

            dSfdmdvm_f = Vf * (1 / self.Vm[f]) * ((-4 * np.conj(yk * Vf) / mp3) + np.conj(yk * Vt) / (mp2 * tap_unit))
            dSfdmdvm_t = Vf * (1 / self.Vm[t]) * np.conj(yk * Vt) / (mp2 * tap_unit)

            dStdmdvm_f = Vt * (1 / self.Vm[f]) * np.conj(yk * Vf) / (mp2 * tap_unit_c)
            dStdmdvm_t = Vt * (1 / self.Vm[t]) * np.conj(yk * Vf) / (mp2 * tap_unit_c)

            lin = np.where(self.k_tau == k)[0]  # TODO: should pass along the control type and check that instead

            if len(lin) != 0:
                tau_pos: int = int(lin[0])
                # If the trafo is controlled for both module and phase, compute these derivatives. Otherwise, they are 0
                dSfdmdt_ = - Vf * 1j * (np.conj(yk * Vt) / (mp2 * tap_unit))
                dStdmdt_ = Vt * 1j * (np.conj(yk * Vf) / (mp2 * tap_unit_c))

                dSbusdmdt_c.add(tau_pos, m_pos, (dSfdmdt_ * lam[f]).real + (dSfdmdt_ * lam[f + self.nbus]).imag
                                                 + (dStdmdt_ * lam[t]).real + (dStdmdt_ * lam[t + self.nbus]).imag)
                if k in self.br_mon_idx:
                    # This is only included if the branch is monitored.
                    mon_pos: int = int(np.where(self.br_mon_idx == k)[0][0])
                    dSfdmdt_c.add(tau_pos, m_pos, dSfdmdt_ * self.Sf[mon_pos].conj() * mu[mon_pos])
                    dStdmdt_c.add(tau_pos, m_pos, dStdmdt_ * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])

            # Compute the hessian terms merging Sf and St into Sbus
            dSbusdmdm_c.add(m_pos, m_pos, (dSfdmdm_ * lam[f]).real + (dSfdmdm_ * lam[f + self.nbus]).imag
                                           + (dStdmdm_ * lam[t]).real + (dStdmdm_ * lam[t + self.nbus]).imag)
            dSbusdmdva_c.add(f, m_pos, (dSfdmdva_f * lam[f]).real + (dSfdmdva_f * lam[f + self.nbus]).imag
                                        + (dStdmdva_f * lam[t]).real + (dStdmdva_f * lam[t + self.nbus]).imag)
            dSbusdmdva_c.add(t, m_pos, (dSfdmdva_t * lam[f]).real + (dSfdmdva_t * lam[f + self.nbus]).imag
                                        + (dStdmdva_t * lam[t]).real + (dStdmdva_t * lam[t + self.nbus]).imag)
            dSbusdmdvm_c.add(f, m_pos, (dSfdmdvm_f * lam[f]).real + (dSfdmdvm_f * lam[f + self.nbus]).imag
                                        + (dStdmdvm_f * lam[t]).real + (dStdmdvm_f * lam[t + self.nbus]).imag)
            dSbusdmdvm_c.add(t, m_pos, (dSfdmdvm_t * lam[f]).real + (dSfdmdvm_t * lam[f + self.nbus]).imag
                                        + (dStdmdvm_t * lam[t]).real + (dStdmdvm_t * lam[t + self.nbus]).imag)

            if k in self.br_mon_idx:
                # Hessian terms, only for monitored lines
                mon_pos = int(np.where(self.br_mon_idx == k)[0][0])
                dSfdmdm_c.add(m_pos, m_pos, dSfdmdm_ * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdmdm_c.add(m_pos, m_pos, dStdmdm_ * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdmdva_c.add(f, m_pos, dSfdmdva_f * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdmdva_c.add(f, m_pos, dStdmdva_f * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdmdva_c.add(t, m_pos, dSfdmdva_t * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdmdva_c.add(t, m_pos, dStdmdva_t * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdmdvm_c.add(f, m_pos, dSfdmdvm_f * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdmdvm_c.add(f, m_pos, dStdmdvm_f * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdmdvm_c.add(t, m_pos, dSfdmdvm_t * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdmdvm_c.add(t, m_pos, dStdmdvm_t * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])

        for k_pos, k in enumerate(self.k_tau):
            f = self.from_idx[k]
            t = self.to_idx[k]
            Vf = self.V[f]
            Vt = self.V[t]
            Vmf = abs(Vf)
            Vmt = abs(Vt)
            mp = self.all_tap_m[k]
            tau = self.all_tap_tau[k]
            yk = ys[k]
            tap = mp * np.exp(1j * tau)
            tap_c = mp * np.exp(-1j * tau)

            # Same procedure for phase controlled transformers
            dSfdtdt_ = Vf * np.conj(yk * Vt) / tap
            dStdtdt_ = Vt * np.conj(yk * Vf) / tap_c

            dSfdtdva_f = - Vf * np.conj(yk * Vt) / tap
            dSfdtdva_t = Vf * np.conj(yk * Vt) / tap

            dStdtdva_f = - Vt * np.conj(yk * Vf) / tap_c
            dStdtdva_t = Vt * np.conj(yk * Vf) / tap_c

            dSfdtdvm_f = 1.0j * Vf / Vmf * np.conj(yk * Vt) / tap
            dSfdtdvm_t = 1.0j * Vf / Vmt * np.conj(yk * Vt) / tap

            dStdtdvm_f = -1.0j * Vt / Vmf * np.conj(yk * Vf) / tap_c
            dStdtdvm_t = -1.0j * Vt / Vmt * np.conj(yk * Vf) / tap_c

            # Merge Sf and St in Sbus
            dSbusdtdt_c.add(k_pos, k_pos, (dSfdtdt_ * lam[f]).real + (dSfdtdt_ * lam[f + self.nbus]).imag
                                           + (dStdtdt_ * lam[t]).real + (dStdtdt_ * lam[t + self.nbus]).imag)
            dSbusdtdva_c.add(f, k_pos, (dSfdtdva_f * lam[f]).real + (dSfdtdva_f * lam[f + self.nbus]).imag
                                        + (dStdtdva_f * lam[t]).real + (dStdtdva_f * lam[t + self.nbus]).imag)
            dSbusdtdva_c.add(t, k_pos, (dSfdtdva_t * lam[f]).real + (dSfdtdva_t * lam[f + self.nbus]).imag
                                        + (dStdtdva_t * lam[t]).real + (dStdtdva_t * lam[t + self.nbus]).imag)
            dSbusdtdvm_c.add(f, k_pos, (dSfdtdvm_f * lam[f]).real + (dSfdtdvm_f * lam[f + self.nbus]).imag
                                        + (dStdtdvm_f * lam[t]).real + (dStdtdvm_f * lam[t + self.nbus]).imag)
            dSbusdtdvm_c.add(t, k_pos, (dSfdtdvm_t * lam[f]).real + (dSfdtdvm_t * lam[f + self.nbus]).imag
                                        + (dStdtdvm_t * lam[t]).real + (dStdtdvm_t * lam[t + self.nbus]).imag)

            if k in self.br_mon_idx:
                mon_pos = int(np.where(self.br_mon_idx == k)[0][0])
                dSfdtdt_c.add(k_pos, k_pos, dSfdtdt_ * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdtdt_c.add(k_pos, k_pos, dStdtdt_ * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdtdva_c.add(f, k_pos, dSfdtdva_f * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdtdva_c.add(f, k_pos, dStdtdva_f * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdtdva_c.add(t, k_pos, dSfdtdva_t * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdtdva_c.add(t, k_pos, dStdtdva_t * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdtdvm_c.add(f, k_pos, dSfdtdvm_f * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdtdvm_c.add(f, k_pos, dStdtdvm_f * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])
                dSfdtdvm_c.add(t, k_pos, dSfdtdvm_t * self.Sf[mon_pos].conj() * mu[mon_pos])
                dStdtdvm_c.add(t, k_pos, dStdtdvm_t * self.St[mon_pos].conj() * mu[mon_pos + self.n_br_mon])

        return (dSbusdmdm_c.to_csc(), dSfdmdm_c.to_csc(), dStdmdm_c.to_csc(),
                dSbusdmdvm_c.to_csc(), dSfdmdvm_c.to_csc(), dStdmdvm_c.to_csc(),
                dSbusdmdva_c.to_csc(), dSfdmdva_c.to_csc(), dStdmdva_c.to_csc(),
                dSbusdmdt_c.to_csc(), dSfdmdt_c.to_csc(), dStdmdt_c.to_csc(),
                dSbusdtdt_c.to_csc(), dSfdtdt_c.to_csc(), dStdtdt_c.to_csc(),
                dSbusdtdvm_c.to_csc(), dSfdtdvm_c.to_csc(), dStdtdvm_c.to_csc(),
                dSbusdtdva_c.to_csc(), dSfdtdva_c.to_csc(), dStdtdva_c.to_csc())

    def get_solution(self, ips_results: IpsSolution, verbose: int = 0, plot_error: bool = False):
        """

        :param ips_results:
        :param verbose:
        :param plot_error:
        :return:
        """
        self.x2var(ips_results.x)

        # Save Results DataFrame for tests
        # pd.DataFrame(Va).transpose().to_csv('REEresth.csv')
        # pd.DataFrame(Vm).transpose().to_csv('REEresV.csv')
        # pd.DataFrame(Pg_dis).transpose().to_csv('REEresP.csv')
        # pd.DataFrame(Qg_dis).transpose().to_csv('REEresQ.csv')

        Pg = np.zeros(self.ngen + self.nsh)
        Qg = np.zeros(self.ngen + self.nsh)

        Pg[self.gen_disp_idx_sh] = self.Pg
        Qg[self.gen_disp_idx_sh] = self.Qg
        Pg[self.gen_nondisp_idx] = np.real(self.Sg_undis)
        Qg[self.gen_nondisp_idx] = np.imag(self.Sg_undis)

        # The IPS problem uses p.u. balance equations and a scaled objective; undo both factors for economic results.
        lambda_scale: float = self.objective_scale * self.Sbase
        if lambda_scale > 0.0:
            lam_p: Vec = ips_results.lam[:self.nbus] / lambda_scale
            lam_q: Vec = ips_results.lam[self.nbus: 2 * self.nbus] / lambda_scale
        else:
            lam_p = ips_results.lam[:self.nbus]
            lam_q = ips_results.lam[self.nbus: 2 * self.nbus]

        loading = np.abs(self.allSf) / (self.rates + 1e-9)

        if self.options.acopf_mode == AcOpfMode.ACOPFslacks:
            overloads_sf = (np.power(np.power(self.rates[self.br_mon_idx], 2) + self.sl_sf, 0.5)
                            - self.rates[self.br_mon_idx]) * self.Sbase
            overloads_st = (np.power(np.power(self.rates[self.br_mon_idx], 2) + self.sl_st, 0.5)
                            - self.rates[self.br_mon_idx]) * self.Sbase

        else:
            overloads_sf = np.zeros_like(self.rates)
            overloads_st = np.zeros_like(self.rates)

        hvdc_power = self.nc.hvdc_data.Pset.copy()
        # Both fixed and optimized transfers use MW in public results.
        hvdc_power[self.hvdc_disp_idx] = self.Pfdc * self.Sbase
        hvdc_loading = hvdc_power / (self.nc.hvdc_data.rates + 1e-9)
        tap_module = np.zeros(self.nc.nbr)
        tap_phase = np.zeros(self.nc.nbr)
        tap_module[self.k_m] = self.tap_m
        # Normalize controllable tap angles so equivalent solutions compare
        # consistently across solver trajectories.
        tap_phase[self.k_tau] = np.angle(np.exp(1j * self.tap_tau))
        Pcost = np.zeros(self.ngen + self.nsh)

        Pcost[self.gen_disp_idx_sh] = (self.c0 + self.c1 * Pg[self.gen_disp_idx_sh]
                                       + self.c2 * np.power(Pg[self.gen_disp_idx_sh], 2.0))

        Pcost[self.gen_nondisp_idx] = (self.c0n + self.c1n * np.real(self.Sg_undis)
                                       + self.c2n * np.power(np.real(self.Sg_undis), 2.0))

        nodal_capacity = self.slcap * self.Sbase

        vsc_loading = np.zeros(self.nvsc)
        if self.n_vsc_lim:
            vsc_loading[self.vsc_lim_idx] = (self.It_vsc[self.vsc_lim_idx]
                                             / self.vsc_rate_pu[self.vsc_lim_idx])

        tend = timeit.default_timer()

        if self.options.verbose > 0:
            df_bus = pd.DataFrame(data={'Va (rad)': self.Va, 'Vm (p.u.)': self.Vm,
                                        'dual price (€/MW)': lam_p, 'dual price (€/MVAr)': lam_q})
            df_gen = pd.DataFrame(data={'P (MW)': Pg * self.Sbase, 'Q (MVAr)': Qg * self.Sbase})
            df_linkdc = pd.DataFrame(data={'P_dc (MW)': self.Pfdc * self.Sbase})

            df_slsf = pd.DataFrame(data={'Slacks Sf': self.sl_sf})
            df_slst = pd.DataFrame(data={'Slacks St': self.sl_st})
            df_slvmax = pd.DataFrame(data={'Slacks Vmax': self.sl_vmax})
            df_slvmin = pd.DataFrame(data={'Slacks Vmin': self.sl_vmin})
            df_trafo_m = pd.DataFrame(data={'V (p.u.)': self.tap_m}, index=self.k_m)
            df_trafo_tau = pd.DataFrame(data={'Tau (rad)': self.tap_tau}, index=self.k_tau)
            # df_times = pd.DataFrame(data=times[1:], index=list(range(result.iterations)),
            #                         columns=['t_modadm', 't_f', 't_g', 't_h', 't_fx', 't_gx',
            #                                  't_hx', 't_fxx', 't_gxx', 't_hxx', 't_nrstep',
            #                                  't_mult', 't_steps', 't_cond', 't_iter'])

            print("Bus:\n", df_bus)
            print("V-Trafos:\n", df_trafo_m)
            print("Tau-Trafos:\n", df_trafo_tau)
            print("Gen:\n", df_gen)
            print("Link DC:\n", df_linkdc)

            print('Qshunt min: ' + str(self.Qsh_min))

            if self.options.acopf_mode == AcOpfMode.ACOPFslacks:
                print("Slacks:\n", df_slsf)
                print("Slacks:\n", df_slst)
                print("Slacks:\n", df_slvmax)
                print("Slacks:\n", df_slvmin)

            if self.optimize_nodal_capacity:
                df_nodal_cap = pd.DataFrame(data={'Nodal capacity (MW)': self.slcap * self.Sbase},
                                            index=self.capacity_nodes_idx)
                print("Nodal Capacity:\n", df_nodal_cap)
            print("Error", ips_results.error)
            print("Gamma", ips_results.gamma)
            print("Sf", self.Sf)

            # if self.options.verbose > 1:
            #     print('Times:\n', df_times)
            #     print('Relative times:\n', 100 * df_times[['t_modadm', 't_f', 't_g', 't_h', 't_fx', 't_gx',
            #                                                't_hx', 't_fxx', 't_gxx', 't_hxx', 't_nrstep',
            #                                                't_mult', 't_steps', 't_cond', 't_iter']].div(
            #         df_times['t_iter'],
            #         axis=0))

        if plot_error:
            self.logger.add_warning("plot_error is not available on IpsSolution")
        else:
            pass

        if ips_results.dlam is not None:

            for i in range(self.nbus):
                if abs(ips_results.dlam[i]) >= 1e-3:
                    self.logger.add_warning('Nodal Active Power Balance convergence tolerance not achieved',
                                            device_property="dlam",
                                            device=str(i),
                                            value=str(ips_results.dlam[i]),
                                            expected_value='< 1e-3')

                if abs(ips_results.dlam[self.nbus + i]) >= 1e-3:
                    self.logger.add_warning('Nodal Reactive Power Balance convergence tolerance not achieved',
                                            device_property="dlam",
                                            device=str(i),
                                            value=str(ips_results.dlam[i + self.nbus]),
                                            expected_value='< 1e-3')

            for pvbus in range(self.npv):
                if abs(ips_results.dlam[2 * self.nbus + 1 + pvbus]) >= 1e-3:
                    self.logger.add_warning('PV voltage module convergence tolerance not achieved',
                                            device_property="dlam",
                                            device=str(self.pv[pvbus]),
                                            value=str((ips_results.dlam[2 * self.nbus + 1 + pvbus])),
                                            expected_value='< 1e-3')

            for k in range(self.n_br_mon):
                muz_f = abs(ips_results.z[k] * ips_results.mu[k])
                muz_t = abs(ips_results.z[k + self.n_br_mon] * ips_results.mu[k + self.n_br_mon])
                if muz_f >= 1e-3:
                    self.logger.add_warning('Branch rating "from" multipliers did not reach the tolerance',
                                            device_property="mu · z",
                                            device=str(self.br_mon_idx[k]),
                                            value=str(muz_f),
                                            expected_value='< 1e-3')
                if muz_t >= 1e-3:
                    self.logger.add_warning('Branch rating "to" multipliers did not reach the tolerance',
                                            device_property="mu · z",
                                            device=str(self.br_mon_idx[k]),
                                            value=str(muz_t),
                                            expected_value='< 1e-3')

            # VSC inequalities (-It<=0, It-rate<=0)
            _vsc_tail = self.nvsc + self.n_vsc_lim + self.n_sl_vsc + 5 * self.n_lcc
            for link in range(self.n_disp_hvdc):
                muz_f = abs(ips_results.z[self.nineq - _vsc_tail - 2 * self.n_disp_hvdc + link]
                            * ips_results.mu[self.nineq - _vsc_tail - 2 * self.n_disp_hvdc + link])
                muz_t = abs(
                    ips_results.z[self.nineq - _vsc_tail - self.n_disp_hvdc + link] * ips_results.mu[
                        self.nineq - _vsc_tail - self.n_disp_hvdc + link])
                if muz_f >= 1e-3:
                    self.logger.add_warning('HVDC rating "from" multipliers did not reach the tolerance',
                                            device_property="mu · z",
                                            device=str(link),
                                            value=str(muz_f),
                                            expected_value='< 1e-3')
                if muz_t >= 1e-3:
                    self.logger.add_warning('HVDC rating "to" multipliers did not reach the tolerance',
                                            device_property="mu · z",
                                            device=str(link),
                                            value=str(muz_t),
                                            expected_value='< 1e-3')

            if self.options.acopf_mode == AcOpfMode.ACOPFslacks:
                for k in range(self.n_br_mon):
                    if overloads_sf[k] > self.options.ips_tolerance * self.Sbase:
                        self.logger.add_warning('Branch overload in the from sense (MVA)',
                                                device=str(self.br_mon_idx[k]),
                                                device_property="Slack",
                                                value=str(overloads_sf[k]),
                                                expected_value=f'< {self.options.ips_tolerance * self.Sbase}')

                    if overloads_st[k] > self.options.ips_tolerance * self.Sbase:
                        self.logger.add_warning('Branch overload in the to sense (MVA)',
                                                device=str(self.br_mon_idx[k]),
                                                device_property="Slack",
                                                value=str(overloads_st[k]),
                                                expected_value=f'< {self.options.ips_tolerance * self.Sbase}')

                for i in range(self.npq):
                    if self.sl_vmax[i] > self.options.ips_tolerance:
                        self.logger.add_warning('Overvoltage',
                                                device_property="Slack",
                                                device=str(self.pq[i]),
                                                value=str(self.sl_vmax[i]),
                                                expected_value=f'>{self.options.ips_tolerance}')
                    if self.sl_vmin[i] > self.options.ips_tolerance:
                        self.logger.add_warning('Undervoltage',
                                                device_property="Slack",
                                                device=str(self.pq[i]),
                                                value=str(self.sl_vmin[i]),
                                                expected_value=f'> {self.options.ips_tolerance}')

        if verbose > 0:
            if len(self.logger):
                self.logger.print()

        self.results = NonlinearOPFResults(Va=self.Va, Vm=self.Vm, S=self.Scalc,
                                           Sf=self.allSf, St=self.allSt, loading=loading,
                                           Pg=Pg[:self.ngen], Qg=Qg[:self.ngen], Qsh=Qg[self.ngen:],
                                           Pcost=Pcost[:self.ngen],
                                           tap_module=tap_module,
                                           tap_phase=tap_phase,
                                           hvdc_Pf=hvdc_power, hvdc_loading=hvdc_loading,
                                           vsc_Pt=self.Pt_vsc, vsc_Qt=self.Qt_vsc,
                                           vsc_Pf=self.Pf_vsc, vsc_It=self.It_vsc,
                                           vsc_loading=vsc_loading,
                                           lam_p=lam_p, lam_q=lam_q,
                                           sl_sf=self.sl_sf, sl_st=self.sl_st, sl_vmax=self.sl_vmax,
                                           sl_vmin=self.sl_vmin,
                                           nodal_capacity=nodal_capacity,
                                           error=ips_results.error,
                                           converged=ips_results.converged,
                                           iterations=ips_results.iterations)

        return self.results
