# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import numpy as np
import pandas as pd
from typing import List, Tuple

from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.Simulations.results_template import ResultsTemplate, ResultsProperty
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.basic_structures import IntVec, Vec, StrVec, CxVec, ConvergenceReport, Logger
from VeraGridEngine.enumerations import StudyResultsType, ResultTypes, DeviceType, ResultTablePlotType


class NumericPowerFlowResults:
    """
    NumericPowerFlowResults, used to return values from the numerical methods
    """
    __slots__ = (
        "V",
        "Scalc",
        "Sf",
        "St",
        "If",
        "It",
        "loading",
        "losses",
        "tap_module",
        "tap_angle",
        "Pfp_vsc",
        "Pfn_vsc",
        "Vdc_vsc",
        "St_vsc",
        "If_vsc",
        "It_vsc",
        "losses_vsc",
        "loading_vsc",
        "Sf_hvdc",
        "St_hvdc",
        "losses_hvdc",
        "loading_hvdc",
        "converged",
        "norm_f",
        "iterations",
        "elapsed",
        "method",
        "generator_q_total",
        "facts_shunt_q",
        "lcc_firing_angle", "lcc_overlap_angle", "lcc_extinction_angle", "lcc_transformer_tap",
    )

    def __init__(self,
                 V: CxVec,
                 Scalc: CxVec,
                 m: Vec,
                 tau: Vec,
                 Sf: CxVec,
                 St: CxVec,
                 If: CxVec,
                 It: CxVec,
                 loading: CxVec,
                 losses: CxVec,
                 Pfp_vsc: Vec,
                 Pfn_vsc: Vec,
                 St_vsc: CxVec,
                 If_vsc: Vec,
                 It_vsc: CxVec,
                 losses_vsc: Vec,
                 loading_vsc: Vec,
                 Sf_hvdc: CxVec,
                 St_hvdc: CxVec,
                 losses_hvdc: CxVec,
                 loading_hvdc: Vec,
                 norm_f: float,
                 converged: bool,
                 iterations: int,
                 elapsed: float,
                 Vdc_vsc: Vec | None = None,
                 generator_q_total: Vec | None = None,
                 lcc_firing_angle: Vec | None = None, lcc_overlap_angle: Vec | None = None,
                 lcc_extinction_angle: Vec | None = None, lcc_transformer_tap: Vec | None = None,
                 facts_shunt_q: Vec | None = None):
        """
        Object to store the results returned by a numeric power flow routine
        :param V: Voltage vector
        :param Scalc: Calculated power vector
        :param m: Tap modules vector for all the Branches
        :param tau: Tap angles vector for all the Branches
        :param Sf: Power flow vector for all the Branches
        :param St: Power to vector for all the Branches
        :param If: Current flom vector for all the Branches
        :param It: Current to vector for all the Branches
        :param loading: Loading vector for all the Branches
        :param losses: Losses vector for all the Branches
        :param Pfp_vsc: Active power of the positive pole
        :param Pfn_vsc: Active power of the negative pole
        :param St_vsc:
        :param If_vsc:
        :param It_vsc:
        :param losses_vsc:
        :param Sf_hvdc:
        :param St_hvdc:
        :param losses_hvdc:
        :param norm_f: error
        :param converged: converged?
        :param iterations: number of iterations
        :param elapsed: time elapsed
        :param facts_shunt_q: Optional device-resolved FACTS reactive consumption in MVAr; NaN for other shunts.
        """
        self.V = V
        self.Scalc = Scalc

        # regular branches
        self.Sf = Sf
        self.St = St
        self.If = If
        self.It = It
        self.loading = loading
        self.losses = losses

        # controllable branches
        self.tap_module = m
        self.tap_angle = tau

        # VSC
        self.Pfp_vsc = Pfp_vsc
        self.Pfn_vsc = Pfn_vsc
        self.Vdc_vsc = Vdc_vsc if Vdc_vsc is not None else np.zeros_like(Pfp_vsc)
        self.St_vsc = St_vsc
        self.If_vsc = If_vsc
        self.It_vsc = It_vsc
        self.losses_vsc = losses_vsc
        self.loading_vsc = loading_vsc

        # Hvdc
        self.Sf_hvdc = Sf_hvdc
        self.St_hvdc = St_hvdc
        self.losses_hvdc = losses_hvdc
        self.loading_hvdc = loading_hvdc

        # convergence metrics
        self.converged = converged
        self.norm_f = norm_f
        self.iterations = iterations
        self.elapsed = elapsed
        self.method = None
        self.generator_q_total: Vec | None = generator_q_total
        self.facts_shunt_q: Vec | None = facts_shunt_q
        self.lcc_firing_angle: Vec = lcc_firing_angle if lcc_firing_angle is not None else np.full(len(Pfp_vsc), np.nan)
        self.lcc_overlap_angle: Vec = lcc_overlap_angle if lcc_overlap_angle is not None else np.full(len(Pfp_vsc), np.nan)
        self.lcc_extinction_angle: Vec = lcc_extinction_angle if lcc_extinction_angle is not None else np.full(len(Pfp_vsc), np.nan)
        self.lcc_transformer_tap: Vec = lcc_transformer_tap if lcc_transformer_tap is not None else np.full(len(Pfp_vsc), np.nan)


class PowerFlowResults(ResultsTemplate):

    LOCAL_RESULTS_DECLARATIONS = (
        ResultsProperty(name='snapshot_signature', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='bus_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='branch_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='hvdc_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='vsc_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='converter_is_lcc', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='lcc_firing_angle', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='lcc_overlap_angle', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='lcc_extinction_angle', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='lcc_transformer_tap', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='gen_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='batt_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='sh_names', tpe=StrVec, old_names=list(), expandable=False),
        ResultsProperty(name='bus_types', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='F', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='T', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='hvdc_F', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='hvdc_T', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='bus_area_indices', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='area_names', tpe=IntVec, old_names=list(), expandable=False),
        ResultsProperty(name='Sbus', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='voltage', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='Sf', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='St', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='If', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='It', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='tap_module', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='tap_angle', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='Vbranch', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='loading', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='losses', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='losses_hvdc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='Pf_hvdc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='Pt_hvdc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='loading_hvdc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='losses_vsc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='Pfp_vsc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='Pfn_vsc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='Vdc_vsc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='St_vsc', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='If_vsc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='It_vsc', tpe=CxVec, old_names=list(), expandable=False),
        ResultsProperty(name='loading_vsc', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='gen_p', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='gen_q', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='battery_p', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='battery_q', tpe=Vec, old_names=list(), expandable=False),
        ResultsProperty(name='shunt_q', tpe=Vec, old_names=list(), expandable=False),
    )

    __slots__ = (
        "snapshot_signature",
        "bus_names",
        "branch_names",
        "hvdc_names",
        "vsc_names",
        "converter_is_lcc",
        "lcc_firing_angle", "lcc_overlap_angle", "lcc_extinction_angle", "lcc_transformer_tap",
        "gen_names",
        "batt_names",
        "sh_names",
        "bus_types",
        "Sbus",
        "voltage",
        "Sf",
        "St",
        "If",
        "It",
        "tap_module",
        "tap_angle",
        "Vbranch",
        "loading",
        "losses",
        "losses_hvdc",
        "Pf_hvdc",
        "Pt_hvdc",
        "loading_hvdc",
        "Pfp_vsc",
        "Pfn_vsc",
        "Vdc_vsc",
        "St_vsc",
        "If_vsc",
        "It_vsc",
        "losses_vsc",
        "loading_vsc",
        "gen_p",
        "gen_q",
        "battery_p",
        "battery_q",
        "shunt_q",
        "plot_bars_limit",
        "convergence_reports",
    )

    def __init__(
            self,
            n: int,
            m: int,
            n_hvdc: int,
            n_vsc: int,
            n_gen: int,
            n_batt: int,
            n_sh: int,
            bus_names: np.ndarray,
            branch_names: np.ndarray,
            hvdc_names: np.ndarray,
            vsc_names: np.ndarray,
            gen_names: np.ndarray,
            batt_names: np.ndarray,
            sh_names: np.ndarray,
            bus_types: np.ndarray,
            clustering_results=None,
            converter_is_lcc: IntVec | None = None):
        """
        A **PowerFlowResults** object is create as an attribute of the
        :ref:`PowerFlowMP<pf_mp>` (as PowerFlowMP.results) when the power flow is run. It
        provides access to the simulation results through its class attributes.
        :param n: number of nodes
        :param m: number of Branches
        :param n_hvdc: number of HVDC devices
        :param bus_names: list of bus names
        :param branch_names: list of branch names
        :param hvdc_names: list of HVDC names
        :param bus_types: array of bus types
        """

        ResultsTemplate.__init__(
            self,
            name='Power flow',
            available_results={
                ResultTypes.BusResults: [
                    ResultTypes.BusVoltageModule,
                    ResultTypes.BusVoltageAngle,
                    ResultTypes.BusActivePower,
                    ResultTypes.BusReactivePower
                ],
                ResultTypes.BranchResults: [
                    ResultTypes.BranchActivePowerFrom,
                    ResultTypes.BranchReactivePowerFrom,
                    ResultTypes.BranchActivePowerTo,
                    ResultTypes.BranchReactivePowerTo,

                    ResultTypes.BranchActiveCurrentFrom,
                    ResultTypes.BranchReactiveCurrentFrom,
                    ResultTypes.BranchCurrentModuleFrom,
                    ResultTypes.BranchCurrentAngleFrom,
                    ResultTypes.BranchActiveCurrentTo,
                    ResultTypes.BranchReactiveCurrentTo,
                    ResultTypes.BranchCurrentModuleTo,
                    ResultTypes.BranchCurrentAngleTo,

                    ResultTypes.BranchTapModule,
                    ResultTypes.BranchTapAngle,

                    ResultTypes.BranchLoading,
                    ResultTypes.BranchActiveLosses,
                    ResultTypes.BranchReactiveLosses,
                    ResultTypes.BranchActiveLossesPercentage,
                    ResultTypes.BranchVoltage,
                    ResultTypes.BranchAngles
                ],
                ResultTypes.HvdcResults: [
                    ResultTypes.HvdcPowerFrom,
                    ResultTypes.HvdcPowerTo,
                    ResultTypes.HvdcLosses,
                ],

                ResultTypes.VscResults: [
                    ResultTypes.VscPowerFromPositive,
                    ResultTypes.VscPowerFromNegative,
                    ResultTypes.VscPdc,
                    ResultTypes.VscVdc,
                    ResultTypes.VscPowerTo,
                    ResultTypes.VscLosses,
                ],
                ResultTypes.LccResults: [
                    ResultTypes.LccPowerFromPositive,
                    ResultTypes.LccPowerFromNegative,
                    ResultTypes.LccPdc,
                    ResultTypes.LccVdc,
                    ResultTypes.LccPowerTo,
                    ResultTypes.LccLosses,
                    ResultTypes.LccFiringAngle, ResultTypes.LccOverlapAngle,
                    ResultTypes.LccExtinctionAngle, ResultTypes.LccTransformerTap,
                ],
                ResultTypes.GeneratorResults: [
                    ResultTypes.GeneratorPower,
                    ResultTypes.GeneratorReactivePower,
                ],

                ResultTypes.BatteryResults: [
                    ResultTypes.BatteryPower,
                    ResultTypes.BatteryReactivePower,
                ],

                ResultTypes.ShuntResults: [
                    ResultTypes.ShuntReactivePower,
                ],

                ResultTypes.AreaResults: [
                    ResultTypes.InterAreaExchange,
                    ResultTypes.ActivePowerFlowPerArea,
                    ResultTypes.LossesPerArea,
                    ResultTypes.LossesPercentPerArea,
                    ResultTypes.LossesPerGenPerArea
                ],
                ResultTypes.SpecialPlots: [
                    ResultTypes.BusVoltagePolarPlot
                ]
            },
            time_array=None,
            clustering_results=clustering_results,
            study_results_type=StudyResultsType.PowerFlow
        )

        self.snapshot_signature: StrVec = np.array([''], dtype=object)
        self.bus_names: StrVec = bus_names
        self.branch_names: StrVec = branch_names
        self.hvdc_names: StrVec = hvdc_names
        self.vsc_names: StrVec = vsc_names
        self.converter_is_lcc: IntVec = (np.zeros(n_vsc, dtype=int) if converter_is_lcc is None
                                        else np.asarray(converter_is_lcc, dtype=int))
        self.gen_names = gen_names
        self.batt_names = batt_names
        self.sh_names = sh_names
        # Results own their reported numerical modes. Island-level reference
        # promotion must not mutate the reusable numerical circuit through an
        # array alias, especially between consecutive contingency scenarios.
        self.bus_types: IntVec = np.array(bus_types, dtype=int, copy=True)

        self.Sbus: CxVec = np.zeros(n, dtype=complex)
        self.voltage: CxVec = np.zeros(n, dtype=complex)

        self.Sf: CxVec = np.zeros(m, dtype=complex)
        self.St: CxVec = np.zeros(m, dtype=complex)
        self.If: CxVec = np.zeros(m, dtype=complex)
        self.It: CxVec = np.zeros(m, dtype=complex)

        self.tap_module: Vec = np.zeros(m, dtype=float)
        self.tap_angle: Vec = np.zeros(m, dtype=float)

        self.Vbranch: CxVec = np.zeros(m, dtype=complex)
        self.loading: CxVec = np.zeros(m, dtype=complex)
        self.losses: CxVec = np.zeros(m, dtype=complex)

        self.losses_hvdc: Vec = np.zeros(n_hvdc)
        self.Pf_hvdc: Vec = np.zeros(n_hvdc)
        self.Pt_hvdc: Vec = np.zeros(n_hvdc)
        self.loading_hvdc: Vec = np.zeros(n_hvdc)

        # VSC
        self.Pfp_vsc = np.zeros(n_vsc, dtype=float)
        self.Pfn_vsc = np.zeros(n_vsc, dtype=float)
        self.Vdc_vsc = np.zeros(n_vsc, dtype=float)
        self.St_vsc = np.zeros(n_vsc, dtype=complex)
        self.If_vsc = np.zeros(n_vsc, dtype=float)
        self.It_vsc = np.zeros(n_vsc, dtype=complex)
        self.losses_vsc = np.zeros(n_vsc, dtype=float)
        self.loading_vsc = np.zeros(n_vsc, dtype=float)
        self.lcc_firing_angle: Vec = np.full(n_vsc, np.nan)
        self.lcc_overlap_angle: Vec = np.full(n_vsc, np.nan)
        self.lcc_extinction_angle: Vec = np.full(n_vsc, np.nan)
        self.lcc_transformer_tap: Vec = np.full(n_vsc, np.nan)

        self.gen_p: Vec = np.zeros(n_gen)
        self.gen_q: Vec = np.zeros(n_gen)

        self.battery_p: Vec = np.zeros(n_batt)
        self.battery_q: Vec = np.zeros(n_batt)

        self.shunt_q: Vec = np.zeros(n_sh)

        self.plot_bars_limit: int = 100
        self.convergence_reports: List[ConvergenceReport] = list()

    def apply_new_rates(self, nc: NumericalCircuit):
        """

        :param nc:
        :return:
        """
        rates = nc.passive_branch_data.rates
        self.loading = self.Sf / (rates + 1e-9)

    @property
    def converged(self):
        """
        Check if converged in all modes
        :return: True / False
        """
        val = True
        for conv in self.convergence_reports:
            val *= conv.converged()
        return val

    @property
    def error(self):
        """
        Check if converged in all modes
        :return: True / False
        """
        val = 0.0
        for conv in self.convergence_reports:
            val = max(val, conv.error())
        return val

    @property
    def elapsed(self):
        """
        Check if converged in all modes
        :return: True / False
        """
        val = 0.0
        for conv in self.convergence_reports:
            val = max(val, conv.elapsed())
        return val

    @property
    def iterations(self):
        """
        Check if converged in all modes
        :return: True / False
        """
        val = 0.0
        for conv in self.convergence_reports:
            val = max(val, conv.iterations())
        return val

    def apply_from_island(self,
                          results: NumericPowerFlowResults,
                          b_idx: np.ndarray,
                          br_idx: np.ndarray,
                          hvdc_idx: np.ndarray,
                          vsc_idx: np.ndarray,
                          bus_types: IntVec | None = None,
                          shunt_idx: IntVec | None = None) -> None:
        """
        Apply results from another island circuit to the circuit results represented
        here.
        :param results: NumericPowerFlowResults from an island circuit
        :param b_idx: bus original indices
        :param br_idx: branch original indices
        :param hvdc_idx: hvdc original indices
        :param vsc_idx: vsc original indices
        :param bus_types: Optional island bus types used during solution
        :param shunt_idx: Original shunt indices for solved FACTS outputs.
        :return: None
        """
        self.voltage[b_idx] = results.V
        self.Sbus[b_idx] = results.Scalc
        if results.facts_shunt_q is not None and shunt_idx is not None:
            reported: np.ndarray = np.isfinite(results.facts_shunt_q)
            self.shunt_q[shunt_idx[reported]] = results.facts_shunt_q[reported]
        else:
            pass
        if bus_types is not None:
            self.bus_types[b_idx] = bus_types
        else:
            pass

        self.tap_module[br_idx] = results.tap_module
        self.tap_angle[br_idx] = results.tap_angle

        self.Sf[br_idx] = results.Sf
        self.St[br_idx] = results.St
        self.If[br_idx] = results.If
        self.It[br_idx] = results.It

        # self.Vbranch[br_idx] = results.Vbranch
        self.loading[br_idx] = results.loading
        self.losses[br_idx] = results.losses

        # Hvdc
        self.Pf_hvdc[hvdc_idx] = results.Sf_hvdc.real
        self.Pt_hvdc[hvdc_idx] = results.St_hvdc.real
        self.losses_hvdc[hvdc_idx] = results.losses_hvdc.real
        self.loading_hvdc[hvdc_idx] = results.loading_hvdc.real

        # VSC
        self.Pfp_vsc[vsc_idx] = results.Pfp_vsc
        self.Pfn_vsc[vsc_idx] = results.Pfn_vsc
        self.Vdc_vsc[vsc_idx] = results.Vdc_vsc
        self.St_vsc[vsc_idx] = results.St_vsc
        self.If_vsc[vsc_idx] = results.If_vsc
        self.It_vsc[vsc_idx] = results.It_vsc
        self.losses_vsc[vsc_idx] = results.losses_vsc
        self.lcc_firing_angle[vsc_idx] = results.lcc_firing_angle
        self.lcc_overlap_angle[vsc_idx] = results.lcc_overlap_angle
        self.lcc_extinction_angle[vsc_idx] = results.lcc_extinction_angle
        self.lcc_transformer_tap[vsc_idx] = results.lcc_transformer_tap
        self.loading_vsc[vsc_idx] = results.loading_vsc

    def get_report_dataframe(self, island_idx=0):
        """
        Get a DataFrame containing the convergence report.

        Arguments:

            **island_idx**: (optional) island index

        Returns:

            DataFrame
        """
        report = self.convergence_reports[island_idx]
        data = {'Method': report.methods_,
                'Converged?': report.converged_,
                'Error': report.error_,
                'Elapsed (s)': report.elapsed_,
                'Iterations': report.iterations_}

        df = pd.DataFrame(data)

        return df

    def get_overload_score(self, branch_prices: Vec):
        """
        Compute the cost of overload
        :param branch_prices: array of branch prices
        :return:
        """
        ld = np.abs(self.loading)
        idx = np.where(ld > 1)[0]
        cost = np.sum(ld[idx] * branch_prices[idx])
        return cost

    def get_bus_df(self) -> pd.DataFrame:
        """
        Get a DataFrame with the buses results
        :return: DataFrame, Vm in p.u., Va in deg, P in MW, Q in MVAr
        """
        return pd.DataFrame(data={'Vm': np.abs(self.voltage),
                                  'Va': np.angle(self.voltage, deg=True),
                                  'P': self.Sbus.real,
                                  'Q': self.Sbus.imag},
                            index=self.bus_names)

    def get_branch_df(self) -> pd.DataFrame:
        """
        Get a DataFrame with the branches results
        :return: DataFrame, Pf in MW, Qf in MVAr, Pt in MW, Qt in MVAr, loading in %, Ploss in MW, Qloss in MVAr
        """
        return pd.DataFrame(data={'Pf': self.Sf.real,
                                  'Qf': self.Sf.imag,
                                  'Pt': self.St.real,
                                  'Qt': self.St.imag,
                                  'loading': self.loading.real * 100.0,
                                  "Ploss": self.losses.real,
                                  "Qloss": self.losses.imag,
                                  },
                            index=self.branch_names)

    def get_voltage_df(self):

        return pd.DataFrame(data={'Um 1 [p.u.]': np.abs(self.voltage).round(6),
                                  'Ua 1 [º]': np.angle(self.voltage, deg=True)},
                            index=self.bus_names)

    def get_current_df(self):

        return pd.DataFrame(data={'Im 1 [p.u.]': np.abs(self.If),
                                  'Ia 1 [º]': np.angle(self.If, deg=True)},
                            index=self.branch_names)

    def mdl(self, result_type: ResultTypes) -> ResultsTable:
        """
        get the ResultsTable model
        :param result_type: ResultTypes
        :return: ResultsTable instance
        """

        if result_type == ResultTypes.BusVoltageModule:

            return ResultsTable(data=np.abs(self.voltage),
                                index=self.bus_names,
                                idx_device_type=DeviceType.BusDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BusVoltageAngle:

            return ResultsTable(data=np.angle(self.voltage, deg=True),
                                index=self.bus_names,
                                idx_device_type=DeviceType.BusDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(deg)',
                                units='(deg)')

        elif result_type == ResultTypes.BusVoltagePolarPlot:
            vm = np.abs(self.voltage)
            va = np.angle(self.voltage, deg=True)
            data = np.c_[vm, va]


            return ResultsTable(data=data,
                                index=self.bus_names,
                                idx_device_type=DeviceType.BusDevice,
                                columns=np.array(['Voltage module', 'Voltage angle (deg)']),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u., deg)',
                                plot_type=ResultTablePlotType.POLAR,
                                units='(p.u., deg)')

        elif result_type == ResultTypes.BusActivePower:

            return ResultsTable(data=self.Sbus.real,
                                index=self.bus_names,
                                idx_device_type=DeviceType.BusDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.BusReactivePower:

            return ResultsTable(data=self.Sbus.imag,
                                index=self.bus_names,
                                idx_device_type=DeviceType.BusDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        elif result_type == ResultTypes.BranchActivePowerFrom:

            return ResultsTable(data=self.Sf.real,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.BranchReactivePowerFrom:

            return ResultsTable(data=self.Sf.imag,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        elif result_type == ResultTypes.BranchActivePowerTo:

            return ResultsTable(data=self.St.real,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.BranchReactivePowerTo:

            return ResultsTable(data=self.St.imag,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        elif result_type == ResultTypes.BranchActiveCurrentFrom:

            return ResultsTable(data=self.If.real,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchReactiveCurrentFrom:

            return ResultsTable(data=self.If.imag,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchActiveCurrentTo:

            return ResultsTable(data=self.It.real,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchReactiveCurrentTo:

            return ResultsTable(data=self.It.imag,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchCurrentModuleFrom:

            return ResultsTable(data=np.abs(self.If),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchCurrentAngleFrom:

            return ResultsTable(data=np.angle(self.If, deg=True),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(deg)',
                                units='(deg)')

        elif result_type == ResultTypes.BranchCurrentModuleTo:

            return ResultsTable(data=np.abs(self.It),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchCurrentAngleTo:

            return ResultsTable(data=np.angle(self.It, deg=True),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(deg)',
                                units='(deg)')

        elif result_type == ResultTypes.BranchLoading:

            return ResultsTable(data=np.abs(self.loading) * 100,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(%)',
                                units='(%)')

        elif result_type == ResultTypes.BranchActiveLosses:

            return ResultsTable(data=self.losses.real,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.BranchReactiveLosses:

            return ResultsTable(data=self.losses.imag,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        elif result_type == ResultTypes.BranchActiveLossesPercentage:

            return ResultsTable(data=np.abs(self.losses.real) / np.abs(self.Sf.real + 1e-20) * 100.0,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(%)',
                                units='(%)')

        elif result_type == ResultTypes.BranchVoltage:

            return ResultsTable(data=np.abs(self.Vbranch),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchAngles:

            return ResultsTable(data=np.angle(self.Vbranch, deg=True),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(deg)',
                                units='(deg)')

        elif result_type == ResultTypes.BranchTapModule:

            return ResultsTable(data=self.tap_module,
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(p.u.)',
                                units='(p.u.)')

        elif result_type == ResultTypes.BranchTapAngle:

            return ResultsTable(data=np.rad2deg(self.tap_angle),
                                index=self.branch_names,
                                idx_device_type=DeviceType.BranchDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(deg)',
                                units='(deg)')

        elif result_type == ResultTypes.HvdcLosses:

            return ResultsTable(data=self.losses_hvdc,
                                index=self.hvdc_names,
                                idx_device_type=DeviceType.HVDCLineDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.HvdcPowerFrom:

            return ResultsTable(data=self.Pf_hvdc,
                                index=self.hvdc_names,
                                idx_device_type=DeviceType.HVDCLineDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.HvdcPowerTo:

            return ResultsTable(data=self.Pt_hvdc,
                                index=self.hvdc_names,
                                idx_device_type=DeviceType.HVDCLineDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type in (ResultTypes.VscLosses, ResultTypes.LccLosses,
                             ResultTypes.VscPowerFromPositive, ResultTypes.LccPowerFromPositive,
                             ResultTypes.VscPowerFromNegative, ResultTypes.LccPowerFromNegative,
                             ResultTypes.VscPdc, ResultTypes.LccPdc, ResultTypes.VscVdc, ResultTypes.LccVdc,
                             ResultTypes.VscPowerTo, ResultTypes.LccPowerTo):
            is_lcc: bool = result_type in (ResultTypes.LccLosses, ResultTypes.LccPowerFromPositive,
                                            ResultTypes.LccPowerFromNegative, ResultTypes.LccPdc,
                                            ResultTypes.LccVdc, ResultTypes.LccPowerTo)
            selected: np.ndarray = self.converter_is_lcc.astype(bool) == is_lcc
            unit: str = '(MW)'
            if result_type in (ResultTypes.VscLosses, ResultTypes.LccLosses):
                values: np.ndarray = self.losses_vsc
            elif result_type in (ResultTypes.VscPowerFromPositive, ResultTypes.LccPowerFromPositive):
                values = self.Pfp_vsc
            elif result_type in (ResultTypes.VscPowerFromNegative, ResultTypes.LccPowerFromNegative):
                values = self.Pfn_vsc
            elif result_type in (ResultTypes.VscPdc, ResultTypes.LccPdc):
                values = self.Pfp_vsc + self.Pfn_vsc
            elif result_type in (ResultTypes.VscVdc, ResultTypes.LccVdc):
                values = self.Vdc_vsc
                unit = '(p.u.)'
            else:
                values = self.St_vsc.real
            return ResultsTable(data=values[selected],
                                index=self.vsc_names[selected],
                                idx_device_type=DeviceType.LccDevice if is_lcc else DeviceType.VscDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel=unit,
                                units=unit)

        elif result_type in (ResultTypes.LccFiringAngle, ResultTypes.LccOverlapAngle,
                             ResultTypes.LccExtinctionAngle, ResultTypes.LccTransformerTap):
            selected: np.ndarray = self.converter_is_lcc.astype(bool)
            if result_type == ResultTypes.LccFiringAngle:
                values: np.ndarray = self.lcc_firing_angle
            elif result_type == ResultTypes.LccOverlapAngle:
                values = self.lcc_overlap_angle
            elif result_type == ResultTypes.LccExtinctionAngle:
                values = self.lcc_extinction_angle
            else:
                values = self.lcc_transformer_tap
            unit: str = '(p.u.)' if result_type == ResultTypes.LccTransformerTap else '(deg)'
            return ResultsTable(data=values[selected], index=self.vsc_names[selected],
                                idx_device_type=DeviceType.LccDevice, columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice, title=result_type.value, ylabel=unit, units=unit)

        elif result_type == ResultTypes.InterAreaExchange:
            index = [a + '->' for a in self.area_names]
            columns = ['->' + a for a in self.area_names]
            data = self.get_inter_area_flows(area_names=self.area_names,
                                             F=self.F,
                                             T=self.T,
                                             Sf=self.Sf,
                                             hvdc_F=self.hvdc_F,
                                             hvdc_T=self.hvdc_T,
                                             hvdc_Pf=self.Pf_hvdc,
                                             bus_area_indices=self.bus_area_indices).real

            return ResultsTable(data=data,
                                index=np.array(index),
                                idx_device_type=DeviceType.AreaDevice,
                                columns=np.array(columns),
                                cols_device_type=DeviceType.AreaDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.LossesPercentPerArea:
            index = [a + '->' for a in self.area_names]
            columns = ['->' + a for a in self.area_names]
            Pf = self.get_branch_values_per_area(np.abs(self.Sf.real), self.area_names, self.bus_area_indices, self.F,
                                                 self.T)
            Pf += self.get_hvdc_values_per_area(np.abs(self.Pf_hvdc), self.area_names, self.bus_area_indices,
                                                self.hvdc_F, self.hvdc_T)
            Pl = self.get_branch_values_per_area(np.abs(self.losses.real), self.area_names, self.bus_area_indices,
                                                 self.F, self.T)
            Pl += self.get_hvdc_values_per_area(np.abs(self.losses_hvdc), self.area_names, self.bus_area_indices,
                                                self.hvdc_F, self.hvdc_T)

            data = Pl / (Pf + 1e-20) * 100.0

            return ResultsTable(data=data,
                                index=np.array(index),
                                idx_device_type=DeviceType.AreaDevice,
                                columns=np.array(columns),
                                cols_device_type=DeviceType.AreaDevice,
                                title=result_type.value,
                                ylabel='(%)',
                                units='(%)')

        elif result_type == ResultTypes.LossesPerGenPerArea:
            index = [a for a in self.area_names]
            gen_bus = self.Sbus.copy().real
            gen_bus[gen_bus < 0] = 0
            Gf = self.get_bus_values_per_area(gen_bus, self.area_names, self.bus_area_indices)
            Pl = self.get_branch_values_per_area(np.abs(self.losses.real), self.area_names, self.bus_area_indices,
                                                 self.F, self.T)
            Pl += self.get_hvdc_values_per_area(np.abs(self.losses_hvdc), self.area_names, self.bus_area_indices,
                                                self.hvdc_F, self.hvdc_T)

            data = np.zeros(len(self.area_names))
            for i in range(len(self.area_names)):
                data[i] = Pl[i, i] / (Gf[i] + 1e-20) * 100.0

            return ResultsTable(data=data,
                                index=np.array(index),
                                idx_device_type=DeviceType.AreaDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(%)',
                                units='(%)')

        elif result_type == ResultTypes.LossesPerArea:
            index = [a + '->' for a in self.area_names]
            columns = ['->' + a for a in self.area_names]
            data = self.get_branch_values_per_area(np.abs(self.losses.real), self.area_names, self.bus_area_indices,
                                                   self.F, self.T)
            data += self.get_hvdc_values_per_area(np.abs(self.losses_hvdc), self.area_names, self.bus_area_indices,
                                                  self.hvdc_F, self.hvdc_T)

            return ResultsTable(data=data,
                                index=np.array(index),
                                idx_device_type=DeviceType.AreaDevice,
                                columns=np.array(columns),
                                cols_device_type=DeviceType.AreaDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.ActivePowerFlowPerArea:
            index = [a + '->' for a in self.area_names]
            columns = ['->' + a for a in self.area_names]
            data = self.get_branch_values_per_area(np.abs(self.Sf.real), self.area_names, self.bus_area_indices,
                                                   self.F, self.T)
            data += self.get_hvdc_values_per_area(np.abs(self.Pf_hvdc), self.area_names, self.bus_area_indices,
                                                  self.hvdc_F, self.hvdc_T)

            return ResultsTable(data=data,
                                index=np.array(index),
                                idx_device_type=DeviceType.AreaDevice,
                                columns=np.array(columns),
                                cols_device_type=DeviceType.AreaDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.GeneratorPower:

            return ResultsTable(data=self.gen_p,
                                index=self.gen_names,
                                idx_device_type=DeviceType.GeneratorDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.GeneratorReactivePower:

            return ResultsTable(data=self.gen_q,
                                index=self.gen_names,
                                idx_device_type=DeviceType.GeneratorDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        elif result_type == ResultTypes.BatteryPower:

            return ResultsTable(data=self.battery_p,
                                index=self.batt_names,
                                idx_device_type=DeviceType.BatteryDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MW)',
                                units='(MW)')

        elif result_type == ResultTypes.BatteryReactivePower:

            return ResultsTable(data=self.battery_q,
                                index=self.batt_names,
                                idx_device_type=DeviceType.BatteryDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        elif result_type == ResultTypes.ShuntReactivePower:

            return ResultsTable(data=self.shunt_q,
                                index=self.sh_names,
                                idx_device_type=DeviceType.ShuntLikeDevice,
                                columns=np.array([result_type.value]),
                                cols_device_type=DeviceType.NoDevice,
                                title=result_type.value,
                                ylabel='(MVAr)',
                                units='(MVAr)')

        else:
            raise Exception('Unsupported result type: ' + str(result_type))

    def export_all(self):
        """
        Exports all the results to DataFrames.

        Returns:

            Bus results, Branch reuslts
        """

        # buses results
        vm = np.abs(self.voltage)
        va = np.angle(self.voltage)
        vr = self.voltage.real
        vi = self.voltage.imag
        bus_data = np.c_[vr, vi, vm, va]
        bus_cols = ['Real voltage (p.u.)',
                    'Imag Voltage (p.u.)',
                    'Voltage module (p.u.)',
                    'Voltage angle (rad)']
        df_bus = pd.DataFrame(data=bus_data, columns=bus_cols)

        # branch results
        sr = self.Sf.real
        si = self.Sf.imag
        sm = np.abs(self.Sf)
        ld = np.abs(self.loading)
        la = self.losses.real
        lr = self.losses.imag
        ls = np.abs(self.losses)
        tm = np.abs(self.tap_module)

        branch_data = np.c_[sr, si, sm, ld, la, lr, ls, tm]
        branch_cols = ['Real power (MW)',
                       'Imag power (MVAr)',
                       'Power module (MVA)',
                       'Loading(%)',
                       'Losses (MW)',
                       'Losses (MVAr)',
                       'Losses (MVA)',
                       'Tap module']
        df_branch = pd.DataFrame(data=branch_data, columns=branch_cols)

        return df_bus, df_branch
