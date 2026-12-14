# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import Sequence
import numpy as np
import pandas as pd
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.Formulations.pf_full_acdc_with_negative_poles import (
    PfAcDcWithNegativePoles)
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.enumerations import EngineType, BusMode, BranchImpedanceMode
from VeraGridEngine.basic_structures import Logger, StrVec


def PackDf(data: np.ndarray,
           columns: Sequence[str] | StrVec,
           index: Sequence[str] | StrVec,
           enumerate_index: bool = True,
           enumerate_cols: bool = False) -> pd.DataFrame:
    """
    Function to wrap DataFrame creation with index re-enumeration for easy reading
    :param data:
    :param columns:
    :param index:
    :param enumerate_index:
    :param enumerate_cols:
    :return: DataFrame
    """
    col_labels: list[str] = [str(c) for c in columns]
    idx_labels: list[str] = [str(r) for r in index]
    return pd.DataFrame(data=data,
                        columns=[f"{i}:{val}" for i, val in enumerate(col_labels)] if enumerate_cols else col_labels,
                        index=[f"{i}:{val}" for i, val in enumerate(idx_labels)] if enumerate_index else idx_labels
                        )


class CompiledArraysModule:
    available_structures = {
        "Bus arrays": [
            'bus-active',
            'V', 'Va', 'Vm',
            'S',
            'P',
            'Q',
            'I-load',
            'Y-load',
            'Y-shunt',
            'Qmin',
            'Qmax',
        ],
        "Bus indices": [
            'Types',
            'bus_ctrl',
            'pq',
            'pqv',
            'p',
            'pv',
            'vd',
            # 'pqpv',
        ],
        "Branch arrays": [
            'branch-active',
            'r',
            'x',
            'g',
            'b',
            'tap-module',
            'tap-angle',
            'tap_f',
            'tap_t',
            'Pf_set',
            'Qf_set',
            'Pt_set',
            'Qt_set',
        ],

        "System matrices": [
            'Ybus',
            'G',
            'B',
            'Yf',
            'Yt',
            'Bbus',
            'Bf',
            'Cf',
            'Ct',
            "B'",
            "B''",
            'Yshunt',
            'Yseries',
        ],
        "Power flow arrays": [
            'idx_dPf',
            'idx_dQf',
            'idx_dPt',
            'idx_dQt',
            'idx_dVa',
            'idx_dVm',
            'idx_dm',
            'idx_dtau',
            'x0',
            'f(x0)',
            'Jacobian',
        ]
    }

    def __init__(self, grid: MultiCircuit,
                 t_idx: int | None,
                 scn_idx: int,
                 engine: EngineType,
                 apply_temperature=False,
                 branch_tolerance_mode=BranchImpedanceMode.Specified,
                 use_stored_guess=False,
                 control_taps_modules: bool = True,
                 control_taps_phase: bool = True,
                 control_remote_voltage: bool = True,
                 fill_gep: bool = False,
                 fill_three_phase: bool = False):
        """

        :param grid:
        :param t_idx:
        :param engine:
        :param apply_temperature:
        :param branch_tolerance_mode:
        :param use_stored_guess:
        :param control_taps_modules:
        :param control_taps_phase:
        :param control_remote_voltage:
        :param fill_gep:
        :param fill_three_phase:
        """
        self.grid = grid

        if engine == EngineType.VeraGrid:
            nc = compile_numerical_circuit_at(
                circuit=self.grid,
                t_idx=t_idx,
                scn_idx=scn_idx,
                apply_temperature=apply_temperature,
                branch_tolerance_mode=branch_tolerance_mode,
                use_stored_guess=use_stored_guess,
                control_taps_phase=control_taps_phase,
                control_taps_modules=control_taps_modules,
                control_remote_voltage=control_remote_voltage,
                fill_gep=fill_gep,
                fill_three_phase=fill_three_phase,
            )
            self.islands = nc.split_into_islands()

        else:
            # fallback to VeraGrid
            nc = compile_numerical_circuit_at(self.grid, scn_idx=scn_idx)
            self.islands = nc.split_into_islands()

    def get_structure(self, island_idx: int, structure_type: str) -> pd.DataFrame:
        """
        Get a DataFrame with the input.
        :param: structure_type: String representing structure type
        :return: pandas DataFrame
        """
        island = self.islands[island_idx]

        Sbus = island.get_power_injections_pu()
        idx = island.get_simulation_indices(Sbus=Sbus)

        Qmax_bus, Qmin_bus = island.get_reactive_power_limits()

        formulation = PfAcDcWithNegativePoles(V0=island.bus_data.Vbus,
                                            S0=Sbus,
                                            I0=island.get_current_injections_pu(),
                                            Y0=-island.get_admittance_injections_pu(),
                                            Qmin=Qmin_bus,
                                            Qmax=Qmax_bus,
                                            nc=island,
                                            options=PowerFlowOptions(),
                                            logger=Logger())

        if structure_type == 'bus-active':
            df = PackDf(
                data=island.bus_data.active,
                columns=['Active'],
                index=island.bus_data.names,
            )
        elif structure_type == 'V':
            df = PackDf(
                data=island.bus_data.Vbus,
                columns=['Voltage (p.u.)'],
                index=island.bus_data.names,
            )
        elif structure_type == 'Va':
            df = PackDf(
                data=np.angle(island.bus_data.Vbus),
                columns=['Voltage angles (rad)'],
                index=island.bus_data.names,
            )
        elif structure_type == 'Vm':
            df = PackDf(
                data=np.abs(island.bus_data.Vbus),
                columns=['Voltage modules (p.u.)'],
                index=island.bus_data.names,
            )
        elif structure_type == 'S':
            df = PackDf(
                data=Sbus,
                columns=['Power (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'P':
            df = PackDf(
                data=Sbus.real,
                columns=['Power (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'Q':
            df = PackDf(
                data=Sbus.imag,
                columns=['Power (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'I-load':
            df = PackDf(
                data=island.get_current_injections_pu(),
                columns=['Current (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'Y-load':
            df = PackDf(
                data=island.get_admittance_injections_pu(),
                columns=['Admittance (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'Y-shunt':
            df = PackDf(
                data=island.get_Yshunt_bus_pu(),
                columns=['Admittance (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'Ybus':
            adm = island.get_admittance_matrices()
            df = PackDf(
                data=adm.Ybus.toarray(),
                columns=island.bus_data.names,
                index=island.bus_data.names,
            )

        elif structure_type == 'G':
            adm = island.get_admittance_matrices()
            df = PackDf(
                data=adm.Ybus.real.toarray(),
                columns=island.bus_data.names,
                index=island.bus_data.names,
            )

        elif structure_type == 'B':
            adm = island.get_admittance_matrices()
            df = PackDf(
                data=adm.Ybus.imag.toarray(),
                columns=island.bus_data.names,
                index=island.bus_data.names,
            )

        elif structure_type == 'Yf':
            adm = island.get_admittance_matrices()
            df = PackDf(
                data=adm.Yf.toarray(),
                columns=island.bus_data.names,
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'Yt':
            adm = island.get_admittance_matrices()
            df = PackDf(
                data=adm.Yt.toarray(),
                columns=island.bus_data.names,
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'Bbus':
            adm = island.get_linear_admittance_matrices(idx)
            df = PackDf(
                data=adm.Bbus.toarray(),
                columns=island.bus_data.names,
                index=island.bus_data.names,
            )

        elif structure_type == 'Bf':
            adm = island.get_linear_admittance_matrices(idx)
            df = PackDf(
                data=adm.Bf.toarray(),
                columns=island.bus_data.names,
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'Cf':
            df = PackDf(
                data=island.passive_branch_data.Cf.toarray(),
                columns=island.bus_data.names,
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'Ct':
            df = PackDf(
                data=island.passive_branch_data.Ct.toarray(),
                columns=island.bus_data.names,
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'Yshunt':
            df = PackDf(
                data=island.get_Yshunt_bus_pu(),
                columns=['Shunt admittance (p.u.)'],
                index=island.bus_data.names,
            )

        elif structure_type == 'Yseries':
            adms = island.get_series_admittance_matrices()
            df = PackDf(
                data=adms.Yseries.toarray(),
                columns=island.bus_data.names,
                index=island.bus_data.names,
            )

        elif structure_type == "B'":
            adm = island.get_fast_decoupled_amittances()

            if adm.B1.shape[0] == len(idx.pq):
                data = adm.B1.toarray()
                names = island.bus_data.names[idx.pq]
            else:
                data = adm.B1[idx.pq, :][:, idx.pq].toarray()
                names = island.bus_data.names[idx.pq]

            df = PackDf(
                data=data,
                columns=names,
                index=names,
            )

        elif structure_type == "B''":
            adm = island.get_fast_decoupled_amittances()

            if adm.B2.shape[0] == len(idx.pq):
                data = adm.B2.toarray()
                names = island.bus_data.names[idx.pq]
            else:
                data = adm.B2[idx.pq, :][:, idx.pq].toarray()
                names = island.bus_data.names[idx.pq]

            df = PackDf(
                data=data,
                columns=names,
                index=names,
            )

        elif structure_type == 'Types':
            data = island.bus_data.bus_types
            df = PackDf(
                data=data,
                columns=['Bus types'],
                index=island.bus_data.names,
            )

        elif structure_type == 'x0':
            df = PackDf(
                data=formulation.var2x(),
                columns=['x0'],
                index=formulation.get_x_names(),
            )

        elif structure_type == 'f(x0)':
            df = PackDf(
                data=formulation.fx(),
                columns=['f(x0)'],
                index=formulation.get_fx_names(),
            )

        elif structure_type == 'Jacobian':
            df = formulation.get_jacobian_df(autodiff=False)

        elif structure_type == 'Qmin':
            df = PackDf(
                data=Qmin_bus,
                columns=['Qmin'],
                index=island.bus_data.names,
            )

        elif structure_type == 'Qmax':
            df = PackDf(
                data=Qmax_bus,
                columns=['Qmax'],
                index=island.bus_data.names,
            )

        elif structure_type == 'bus_ctrl':
            data1 = [BusMode.as_str(val) for val in island.bus_data.bus_types]

            df = PackDf(
                data=np.array(data1),
                columns=['bus_ctrl'],
                index=island.bus_data.names,
            )

        elif structure_type == 'branch_ctrl':

            data1 = [val.value if val != 0 else "-" for val in island.active_branch_data.tap_module_control_mode]
            data2 = [val.value if val != 0 else "-" for val in island.active_branch_data.tap_phase_control_mode]

            df = PackDf(
                data=np.c_[
                    island.passive_branch_data.F,
                    island.passive_branch_data.T,
                    island.active_branch_data.tap_controlled_buses,
                    data1,
                    data2
                ],
                columns=['bus F', 'bus T', 'V ctrl bus', 'm control', 'tau control'],
                index=[f"{k}) {name}" for k, name in enumerate(island.passive_branch_data.names)],
            )

        elif structure_type == 'pq':
            df = PackDf(
                data=idx.pq.astype(int).astype(str),
                columns=['pq'],
                index=island.bus_data.names[idx.pq],
            )

        elif structure_type == 'pv':
            df = PackDf(
                data=idx.pv.astype(int).astype(str),
                columns=['pv'],
                index=island.bus_data.names[idx.pv],
            )

        elif structure_type == 'pqv':
            df = PackDf(
                data=idx.pqv.astype(int).astype(str),
                columns=['pqv'],
                index=island.bus_data.names[idx.pqv],
            )

        elif structure_type == 'p':
            df = PackDf(
                data=idx.p.astype(int).astype(str),
                columns=['p'],
                index=island.bus_data.names[idx.p],
            )

        elif structure_type == 'vd':
            df = PackDf(
                data=idx.vd.astype(int).astype(str),
                columns=['vd'],
                index=island.bus_data.names[idx.vd],
            )

        elif structure_type == 'branch-active':
            df = PackDf(
                data=island.passive_branch_data.active,
                columns=['Active'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'r':
            df = PackDf(
                data=island.passive_branch_data.R,
                columns=['Resistance (p.u.)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'x':
            df = PackDf(
                data=island.passive_branch_data.X,
                columns=['Reactance (p.u.)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'g':
            df = PackDf(
                data=island.passive_branch_data.G,
                columns=['Conductance (p.u.)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'b':
            df = PackDf(
                data=island.passive_branch_data.B,
                columns=['Susceptance (p.u.)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'tap-module':
            df = PackDf(
                data=island.active_branch_data.tap_module,
                columns=['Tap module (p.u.)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'tap-angle':
            df = PackDf(
                data=island.active_branch_data.tap_angle,
                columns=['Tap angle (rad)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'tap_f':
            df = PackDf(
                data=island.passive_branch_data.virtual_tap_f,
                columns=['Virtual tap from (p.u.)'],
                index=island.passive_branch_data.names,
            )

        elif structure_type == 'tap_t':
            df = PackDf(
                data=island.passive_branch_data.virtual_tap_t,
                columns=['Virtual tap to (p.u.)'],
                index=island.passive_branch_data.names,
            )


        elif structure_type == 'idx_dPf':
            df = PackDf(
                data=formulation.k_cbr_pf.astype(int).astype(str),
                columns=['idx_dPf'],
                index=island.passive_branch_data.names[formulation.k_cbr_pf],
            )

        elif structure_type == 'idx_dQf':
            df = PackDf(
                data=formulation.k_cbr_qf.astype(int).astype(str),
                columns=['idx_dQf'],
                index=island.passive_branch_data.names[formulation.k_cbr_qf],
            )

        elif structure_type == 'idx_dPt':
            df = PackDf(
                data=formulation.k_cbr_pt.astype(int).astype(str),
                columns=['idx_dPt'],
                index=island.passive_branch_data.names[formulation.k_cbr_pt],
            )

        elif structure_type == 'idx_dQt':
            df = PackDf(
                data=formulation.k_cbr_qt.astype(int).astype(str),
                columns=['idx_dQt'],
                index=island.passive_branch_data.names[formulation.k_cbr_qt],
            )

        elif structure_type == 'idx_dVa':
            df = PackDf(
                data=formulation.i_u_va.astype(int).astype(str),
                columns=['idx_dVa'],
                index=island.bus_data.names[formulation.i_u_va],
            )

        elif structure_type == 'idx_dVm':
            df = PackDf(
                data=formulation.i_u_vm.astype(int).astype(str),
                columns=['idx_dVm'],
                index=island.bus_data.names[formulation.i_u_vm],
            )

        elif structure_type == 'idx_dm':
            df = PackDf(
                data=formulation.u_cbr_m.astype(int).astype(str),
                columns=['idx_dm'],
                index=island.passive_branch_data.names[formulation.u_cbr_m],
            )

        elif structure_type == 'idx_dtau':
            df = PackDf(
                data=formulation.u_cbr_tau.astype(int).astype(str),
                columns=['idx_dtau'],
                index=island.passive_branch_data.names[formulation.u_cbr_tau],
            )

        elif structure_type == 'Pf_set':
            df = PackDf(
                data=island.active_branch_data.Pset[formulation.k_cbr_pf],
                columns=['Pf_set'],
                index=island.passive_branch_data.names[formulation.k_cbr_pf],
            )

        elif structure_type == 'Pt_set':
            df = PackDf(
                data=island.active_branch_data.Pset[formulation.k_cbr_pt],
                columns=['Pt_set'],
                index=island.passive_branch_data.names[formulation.k_cbr_pt],
            )

        elif structure_type == 'Qf_set':
            df = PackDf(
                data=island.active_branch_data.Qset[formulation.k_cbr_qf],
                columns=['Qf_set'],
                index=island.passive_branch_data.names[formulation.k_cbr_qf],
            )

        elif structure_type == 'Qt_set':
            df = PackDf(
                data=island.active_branch_data.Qset[formulation.k_cbr_qt],
                columns=['Qt_set'],
                index=island.passive_branch_data.names[formulation.k_cbr_qt],
            )

        else:
            raise Exception('PF input: structure type not found' + str(structure_type))

        return df

    def export_to_excel(self, file_name: str):
        """
        Export all to Excel
        :param file_name: file name
        :return: 
        """
        if not file_name.endswith('.xlsx'):
            file_name += '.xlsx'

        with pd.ExcelWriter(file_name) as writer:  # pylint: disable=abstract-class-instantiated

            for c, calc_input in enumerate(self.islands):

                for category, elms_in_category in self.available_structures.items():
                    for elm_type in elms_in_category:
                        name = f"{category}_{elm_type}@{c}"
                        df = self.get_structure(island_idx=c, structure_type=elm_type).astype(str)

                        if isinstance(df, pd.DataFrame):
                            df.to_excel(excel_writer=writer,
                                        sheet_name=name[:31])  # excel supports 31 chars per sheet name

