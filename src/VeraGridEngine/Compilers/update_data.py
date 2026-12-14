# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import numpy as np
from typing import Dict, Union, TYPE_CHECKING, Sequence

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import (delta2StarAdmittance, set_bus_control_voltage,
                                                       normalize_upper_bound, set_bus_control_voltage_hvdc,
                                                       set_control_dev,
                                                       get_converter_opf_flow,
                                                       get_valid_fluid_injection_indices,
                                                       initialize_bus_angles_from_branch_shifts,
                                                       compute_dangling_line_zip)
import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Fluid.fluid_injection_template import FluidInjectionTemplate
from VeraGridEngine.enumerations import (BusMode, BranchImpedanceMode, ExternalGridMode,
                                         TapModuleControl, TapPhaseControl, ConverterControlType,
                                         LccControlType,
                                         ShuntConnectionType, ShuntControlMode, GeneratorControlMode,
                                         StaticGeneratorControlMode)
from VeraGridEngine.basic_structures import BoolVec
from VeraGridEngine.Devices.types import BRANCH_TYPES
from VeraGridEngine.DataStructures.battery_data import BatteryData
from VeraGridEngine.DataStructures.passive_branch_data import PassiveBranchData
from VeraGridEngine.DataStructures.active_branch_data import ActiveBranchData
from VeraGridEngine.DataStructures.bus_data import BusData
from VeraGridEngine.DataStructures.generator_data import GeneratorData
from VeraGridEngine.DataStructures.hvdc_data import HvdcData
from VeraGridEngine.DataStructures.converter_data import ConverterData
from VeraGridEngine.DataStructures.load_data import LoadData
from VeraGridEngine.DataStructures.shunt_data import ShuntData
from VeraGridEngine.DataStructures.fluid_node_data import FluidNodeData
from VeraGridEngine.DataStructures.fluid_turbine_data import FluidTurbineData
from VeraGridEngine.DataStructures.fluid_pump_data import FluidPumpData
from VeraGridEngine.DataStructures.fluid_p2x_data import FluidP2XData
from VeraGridEngine.DataStructures.fluid_path_data import FluidPathData
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Compilers.opf_nc_applier import apply_opf_results_to_nc
from VeraGridEngine.Utils.NumericalMethods.common import fortescue_012_to_abc

if TYPE_CHECKING:  # Only imports the below statements during type checking
    from VeraGridEngine.DataStructures.investments_modifiers import InvestmentsModifiers
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit
    from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
    from VeraGridEngine.Simulations.OPF.opf_ts_results import OptimalPowerFlowTimeSeriesResults
    from VeraGridEngine.Simulations.NTC.ntc_results import OptimalNetTransferCapacityResults
    from VeraGridEngine.Simulations.NTC.ntc_ts_results import OptimalNetTransferCapacityTimeSeriesResults
    from VeraGridEngine.Simulations.Sddp.sddp_results import SddpResults

    VALID_OPF_RESULTS = Union[
        OptimalPowerFlowResults,
        OptimalPowerFlowTimeSeriesResults,
        OptimalNetTransferCapacityResults,
        OptimalNetTransferCapacityTimeSeriesResults,
        SddpResults,
    ]


def update_bus_data(bus_data: BusData,
                 circuit: MultiCircuit,
                 t_idx: int,
                 scn_idx: int,
                 use_stored_guess: bool = False) -> None:
    """Update bus profiles and the voltage guess.

    :param bus_data: Existing numerical bus data to update.
    :param circuit: Circuit that owns the buses.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param use_stored_guess: Preserve stored voltage guesses instead of rebuilding them.
    :return: None.
    """

    # Refresh the physical declaration independently of solver-owned bus modes.
    references: set[Bus] = circuit.get_declared_ac_reference_buses(t_idx=t_idx, scn_idx=scn_idx)
    for i, bus in enumerate(circuit.buses):

        # bus parameters
        bus_data.Vbus[i] = bus.get_voltage_guess_at(t_idx=t_idx, scn_idx=scn_idx, use_stored_guess=use_stored_guess)

        # Grounding is static, but the voltage guess must be rebuilt each step.
        if bus_data.is_grounded[i]:
            bus_data.Vbus[i] = 1e-20 * np.exp(1j * 1e-20)  # effectively zero
        else:
            pass


        if bus.get_is_slack_at(t=t_idx, scn_idx=scn_idx):
            # bus_data.bus_types[i] = BusMode.Slack_tpe.value  # VD
            bus_data.set_bus_mode(i, BusMode.Slack_tpe)

        else:
            # PQ by default, later it is modified by generators and batteries
            # bus_data.bus_types[i] = BusMode.PQ_tpe.value
            bus_data.set_bus_mode(i, BusMode.PQ_tpe)

        bus_data.active[i] = bus.get_active_at(t_idx, scn_idx=scn_idx)
        bus_data.declared_reference[i] = bus in references
        bus_data.Vmin[i] = bus.get_Vmin_at(t_idx, scn_idx=scn_idx)
        bus_data.Vmax[i] = bus.get_Vmax_at(t_idx, scn_idx=scn_idx)

    return None


def update_load_data(data: LoadData,
                  circuit: MultiCircuit,
                  bus_voltage_used: BoolVec,
                  bus_data: BusData,
                  sbase: float,
                  t_idx: int,
                  scn_idx: int,
                  logger: Logger,
                  use_stored_guess: bool = False,
                  opf_results: Union[OptimalPowerFlowResults, None] = None,
                  fill_three_phase: bool = False) -> LoadData:
    """Update load and other fixed-injection profiles.

    :param data: Existing load data to update.
    :param circuit: Circuit that owns the load-like devices.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param bus_data: Compiled bus data updated with fixed reactive injections.
    :param sbase: Base power of the existing numerical circuit.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving control-voltage conflicts.
    :param use_stored_guess: Preserve stored voltage guesses instead of control setpoints.
    :param opf_results: Optional OPF dispatch results used for load shedding.
    :param fill_three_phase: Populate phase-domain load, current, and admittance data.
    :return: Populated load data.
    """
    data.S.fill(0.0)
    data.I.fill(0.0)
    data.Y.fill(0.0)
    data.cost.fill(0.0)
    data.shift_key.fill(1.0)
    data.q_droop.fill(0.0)
    data.q_droop_snom.fill(0.0)
    data.q_droop_vset.fill(1.0)
    data.q_droop_vmin.fill(0.9)
    data.q_droop_vmax.fill(1.1)
    data.is_positive_sequence.fill(False)
    if fill_three_phase:
        data.S3_delta.fill(0.0)
        data.S3_star.fill(0.0)
        data.S3_floatingstar.fill(0.0)
        data.I3_delta.fill(0.0)
        data.I3_star.fill(0.0)
        data.I3_floatingstar.fill(0.0)
        data.Y3_delta.fill(0.0)
        data.Y3_star.fill(0.0)
        data.A_floatingstar.fill(0.0)
        data.B_floatingstar.fill(0.0)
        data.C_floatingstar.fill(0.0)
        if data.fixed_voltage is not None:
            data.fixed_voltage.fill(False)
        else:
            raise ValueError("The circuit was not compiled with three-phase data")
    else:
        pass
    ii = 0
    for elm in circuit.get_loads():

        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            i = int(data.bus_idx[ii])


            data.S[ii] = elm.get_S_at(t_idx, scn_idx=scn_idx)
            # Use phase totals only when both P and Q are zero.
            if data.S[ii] == 0j:
                data.S[ii] = (elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                              + elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                              + elm.get_Sc_at(t_idx, scn_idx=scn_idx))

            if fill_three_phase:
                if elm.conn == ShuntConnectionType.GroundedStar:

                    S_abc = any([elm.get_Sa_at(t_idx, scn_idx=scn_idx),
                                 elm.get_Sb_at(t_idx, scn_idx=scn_idx),
                                 elm.get_Sc_at(t_idx, scn_idx=scn_idx)])

                    if not S_abc:
                        data.S3_star[4 * ii + 1] = elm.get_S_at(t_idx, scn_idx=scn_idx) / 3
                        data.S3_star[4 * ii + 2] = elm.get_S_at(t_idx, scn_idx=scn_idx) / 3
                        data.S3_star[4 * ii + 3] = elm.get_S_at(t_idx, scn_idx=scn_idx) / 3

                    else:
                        data.S3_star[4 * ii + 1] = elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                        data.S3_star[4 * ii + 2] = elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                        data.S3_star[4 * ii + 3] = elm.get_Sc_at(t_idx, scn_idx=scn_idx)

                    I_abc = any(
                        [np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx)),
                         np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx)),
                         np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))])

                    if not I_abc:
                        data.I3_star[4 * ii + 1] = np.conj(elm.get_I_at(t_idx, scn_idx=scn_idx)) / 3
                        data.I3_star[4 * ii + 2] = np.conj(elm.get_I_at(t_idx, scn_idx=scn_idx)) / 3
                        data.I3_star[4 * ii + 3] = np.conj(elm.get_I_at(t_idx, scn_idx=scn_idx)) / 3

                    else:
                        data.I3_star[4 * ii + 1] = np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                        data.I3_star[4 * ii + 2] = np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                        data.I3_star[4 * ii + 3] = np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))

                    Y_abc = any([elm.get_Y1_at(t_idx, scn_idx=scn_idx), elm.get_Y2_at(t_idx, scn_idx=scn_idx),
                                 elm.get_Y3_at(t_idx, scn_idx=scn_idx)])

                    if not Y_abc:
                        if elm.conn == ShuntConnectionType.NeutralStar:
                            data.Y3_star[4 * ii + 0, 1] = -1 * elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 0, 2] = -1 * elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 0, 3] = -1 * elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 1, 1] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 2, 2] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 3, 3] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                        else:
                            data.Y3_star[4 * ii + 1, 1] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 2, 2] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                            data.Y3_star[4 * ii + 3, 3] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3

                    else:
                        if elm.conn == ShuntConnectionType.NeutralStar:
                            data.Y3_star[4 * ii + 0, 1] = -1 * elm.get_Y1_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 0, 2] = -1 * elm.get_Y2_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 0, 3] = -1 * elm.get_Y3_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 1, 1] = elm.get_Y1_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 2, 2] = elm.get_Y2_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 3, 3] = elm.get_Y3_at(t_idx, scn_idx=scn_idx)
                        else:
                            data.Y3_star[4 * ii + 1, 1] = elm.get_Y1_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 2, 2] = elm.get_Y2_at(t_idx, scn_idx=scn_idx)
                            data.Y3_star[4 * ii + 3, 3] = elm.get_Y3_at(t_idx, scn_idx=scn_idx)

                elif elm.conn == ShuntConnectionType.FloatingStar:

                    # Admittances
                    Ya = elm.get_Y1_at(t_idx, scn_idx=scn_idx)
                    Yb = elm.get_Y2_at(t_idx, scn_idx=scn_idx)
                    Yc = elm.get_Y3_at(t_idx, scn_idx=scn_idx)

                    if Ya != 0.0 + 0.0j and Yb != 0.0 + 0.0j and Yc != 0.0 + 0.0j:
                        data.A_floatingstar[ii] = Ya / (Ya + Yb + Yc)
                        data.B_floatingstar[ii] = Yb / (Ya + Yb + Yc)
                        data.C_floatingstar[ii] = Yc / (Ya + Yb + Yc)

                        A = Ya / (Ya + Yb + Yc)
                        B = Yb / (Ya + Yb + Yc)
                        C = Yc / (Ya + Yb + Yc)

                        # First row
                        data.Y3_star[4 * ii + 1, 1] = (1 - A) * Ya
                        data.Y3_star[4 * ii + 1, 2] = -B * Ya
                        data.Y3_star[4 * ii + 1, 3] = -C * Ya

                        # Second row
                        data.Y3_star[4 * ii + 2, 1] = -A * Yb
                        data.Y3_star[4 * ii + 2, 2] = (1 - B) * Yb
                        data.Y3_star[4 * ii + 2, 3] = -C * Yb

                        # Third row
                        data.Y3_star[4 * ii + 3, 1] = -A * Yc
                        data.Y3_star[4 * ii + 3, 2] = -B * Yc
                        data.Y3_star[4 * ii + 3, 3] = (1 - C) * Yc

                    # Currents
                    Ia = np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                    Ib = np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                    Ic = np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))

                    if Ia != 0.0 + 0.0j and Ib != 0.0 + 0.0j and Ic != 0.0 + 0.0j:
                        data.I3_floatingstar[4 * ii + 1] = Ia
                        data.I3_floatingstar[4 * ii + 2] = Ib
                        data.I3_floatingstar[4 * ii + 3] = Ic

                    # Powers
                    Sa = elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                    Sb = elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                    Sc = elm.get_Sc_at(t_idx, scn_idx=scn_idx)

                    if Sa != 0.0 + 0.0j and Sb != 0.0 + 0.0j and Sc != 0.0 + 0.0j:
                        data.S3_floatingstar[4 * ii + 1] = Sa
                        data.S3_floatingstar[4 * ii + 2] = Sb
                        data.S3_floatingstar[4 * ii + 3] = Sc

                elif elm.conn == ShuntConnectionType.NeutralStar:

                    # Admittance
                    Ya = elm.get_Y1_at(t_idx, scn_idx=scn_idx)
                    Yb = elm.get_Y2_at(t_idx, scn_idx=scn_idx)
                    Yc = elm.get_Y3_at(t_idx, scn_idx=scn_idx)
                    # First row
                    data.Y3_star[4 * ii + 0, 0] = Ya + Yb + Yc + 1e-4
                    data.Y3_star[4 * ii + 0, 1] = -Ya
                    data.Y3_star[4 * ii + 0, 2] = -Yb
                    data.Y3_star[4 * ii + 0, 3] = -Yc
                    # Second row
                    data.Y3_star[4 * ii + 1, 0] = -Ya
                    data.Y3_star[4 * ii + 1, 1] = Ya
                    # Third row
                    data.Y3_star[4 * ii + 2, 0] = -Yb
                    data.Y3_star[4 * ii + 2, 2] = Yb
                    # Fourth row
                    data.Y3_star[4 * ii + 3, 0] = -Yc
                    data.Y3_star[4 * ii + 3, 3] = Yc

                    # Current
                    data.I3_star[4 * ii + 0] = (-np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                                                - np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                                                - np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx)))
                    data.I3_star[4 * ii + 1] = np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                    data.I3_star[4 * ii + 2] = np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                    data.I3_star[4 * ii + 3] = np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))

                    # Current
                    data.S3_star[4 * ii + 0] = (-elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                                                - elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                                                - elm.get_Sc_at(t_idx, scn_idx=scn_idx))
                    data.S3_star[4 * ii + 1] = elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                    data.S3_star[4 * ii + 2] = elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                    data.S3_star[4 * ii + 3] = elm.get_Sc_at(t_idx, scn_idx=scn_idx)

                elif elm.conn == ShuntConnectionType.Delta:

                    data.S3_delta[4 * ii + 1] = elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                    data.S3_delta[4 * ii + 2] = elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                    data.S3_delta[4 * ii + 3] = elm.get_Sc_at(t_idx, scn_idx=scn_idx)

                    data.I3_delta[4 * ii + 1] = np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                    data.I3_delta[4 * ii + 2] = np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                    data.I3_delta[4 * ii + 3] = np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))

                    data.Y3_star[4 * ii:4 * ii + 4, [0, 1, 2, 3]] = delta2StarAdmittance(
                        Yab=elm.get_Y1_at(t_idx, scn_idx=scn_idx),
                        Ybc=elm.get_Y2_at(t_idx, scn_idx=scn_idx),
                        Yca=elm.get_Y3_at(t_idx, scn_idx=scn_idx)
                    )

                else:
                    raise Exception(f"Unhandled connection type {elm.conn}")

            data.I[ii] = elm.get_I_at(t_idx, scn_idx=scn_idx)
            data.Y[ii] = elm.get_Y_at(t_idx, scn_idx=scn_idx)
            data.active[ii] = elm.get_active_at(t_idx, scn_idx=scn_idx)
            data.cost[ii] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            data.shift_key[ii] = elm.get_shift_key_at(t_idx, scn_idx=scn_idx)

            if elm.use_kw:
                # pass kW to MW
                data.S[ii] /= 1000.0
                data.I[ii] /= 1000.0
                data.Y[ii] /= 1000.0
                data.cost[ii] /= 1000.0

            # reactive power sharing data
            if data.active[ii]:
                bus_data.q_fixed[i] -= data.S[ii].imag
                bus_data.ii_fixed[i] -= data.I[ii].imag
                bus_data.b_fixed[i] -= data.Y[ii].imag

        # data.C_bus_elm[i, ii] = 1
        ii += 1

    for elm in circuit.get_static_generators():

        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            i = int(data.bus_idx[ii])

            # LoadData uses the consumption-positive convention. A static generator
            # injects power, so its scheduled P and Q are stored with opposite signs.
            # The load-data arrays were cleared before processing the devices, making
            # this assignment independent of the previously compiled time step.
            data.S[ii] -= elm.get_S_at(t_idx, scn_idx=scn_idx)
            data.active[ii] = elm.get_active_at(t_idx, scn_idx=scn_idx)
            data.cost[ii] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            data.shift_key[ii] = elm.get_shift_key_at(t_idx, scn_idx=scn_idx)

            if elm.control_mode == StaticGeneratorControlMode.QVDroop and data.active[ii]:
                if (not np.all(np.isfinite((elm.Snom, elm.droop, elm.Vset, elm.Vset_min, elm.Vset_max)))
                        or elm.Snom <= 0.0 or elm.droop <= 0.0
                        or elm.Vset_min <= 0.0 or elm.Vset_min >= elm.Vset_max):
                    raise ValueError(
                        'Static generator Q-V droop requires positive Snom/droop and valid voltage clamps: '
                        + elm.name)
                elif bus_data.is_dc[i] or not (elm.phA and elm.phB and elm.phC):
                    raise ValueError('Static generator Q-V droop requires an AC bus and all ABC phases: ' + elm.name)
                else:
                    data.q_droop[ii] = elm.droop
                    data.q_droop_snom[ii] = elm.Snom / 1000.0 if elm.use_kw else elm.Snom
                    data.q_droop_vset[ii] = elm.Vset
                    data.q_droop_vmin[ii] = elm.Vset_min
                    data.q_droop_vmax[ii] = elm.Vset_max
            else:
                pass

            # Controlled units inject I1 in the ABC formulation, not three fixed phase powers.
            if fill_three_phase and data.active[ii] and data.q_droop[ii] == 0.0:
                # Distribute missing P and Q independently, preserving explicit phase values.
                phase_power: np.ndarray = np.array((elm.get_Sa_at(t_idx, scn_idx=scn_idx),
                                                    elm.get_Sb_at(t_idx, scn_idx=scn_idx),
                                                    elm.get_Sc_at(t_idx, scn_idx=scn_idx)), dtype=complex)
                sequence_model: bool = (elm.conn == ShuntConnectionType.FloatingStar
                                        or any((elm.R0, elm.X0, elm.R2, elm.X2)))
                if sequence_model and not np.any(phase_power):
                    if bus_data.is_dc[i] or not (elm.phA and elm.phB and elm.phC):
                        raise ValueError('Static generator sequence model requires all AC phases: ' + elm.name)
                    else:
                        pass
                    z0: complex = complex(elm.R0, elm.X0)
                    z2: complex = complex(elm.R2, elm.X2)
                    if not np.isfinite(z0) or not np.isfinite(z2):
                        raise ValueError('Static generator Z0/Z2 must be finite: ' + elm.name)
                    else:
                        pass
                    y0: complex = 0j
                    if elm.conn == ShuntConnectionType.GroundedStar:
                        if abs(z0) < 1e-12:
                            raise ValueError('Grounded static generator needs nonzero Z0 (R0/X0): ' + elm.name)
                        else:
                            y0 = 1.0 / z0
                    elif elm.conn in (ShuntConnectionType.Delta, ShuntConnectionType.FloatingStar):
                        pass
                    else:
                        raise ValueError('Static generator sequence model does not support an explicit neutral: '
                                         + elm.name)
                    y2: complex = 1.0 / z2 if abs(z2) >= 1e-12 else 0j
                    # Keep the passive response in the existing ABC admittance storage.
                    # The positive sequence is a power source, never a passive shunt.
                    data.Y3_star[4 * ii + 1:4 * ii + 4, 1:4] = (
                            fortescue_012_to_abc(y0, 0j, y2) * sbase / 3.0)
                    data.is_positive_sequence[ii] = True
                else:
                    pass

                if not sequence_model or np.any(phase_power):
                    # Explicit phase powers keep their original connection and profiles.
                    if not np.any(phase_power.real):
                        phase_power.real = elm.get_P_at(t_idx, scn_idx=scn_idx) / 3.0
                    else:
                        pass

                    if not np.any(phase_power.imag):
                        phase_power.imag = elm.get_Q_at(t_idx, scn_idx=scn_idx) / 3.0
                    else:
                        pass

                    if elm.conn == ShuntConnectionType.GroundedStar:
                        data.S3_star[4 * ii + 1:4 * ii + 4] -= phase_power
                    elif elm.conn == ShuntConnectionType.Delta:
                        data.S3_delta[4 * ii + 1:4 * ii + 4] -= phase_power
                    elif elm.conn == ShuntConnectionType.FloatingStar:
                        data.S3_floatingstar[4 * ii + 1:4 * ii + 4] -= phase_power
                    else:
                        raise ValueError(f'Unhandled static generator connection {elm.conn}: {elm.name}')
                else:
                    pass

            else:
                pass

            if elm.use_kw:
                # pass kW to MW
                data.S[ii] /= 1000.0
                data.cost[ii] /= 1000.0

            # q_fixed is an injected reactive power used when sharing the solved bus
            # reactive power among voltage-controlling devices. Convert from the
            # consumption-positive LoadData convention by negating the stored Q.
            # For example, a generator injecting 1 Mvar is stored as -1 Mvar in
            # data.S; subtracting that value contributes +1 Mvar to the bus total.
            # The conversion above has already put this value in Mvar when use_kw is set.
            #
            # A Q-V droop generator starts from the same scheduled Q reference. The
            # power-flow calculation applies its voltage-dependent change separately,
            # so both droop and fixed-Q generators contribute their reference with the
            # same sign here. Exclude inactive units from the bus total.
            if data.active[ii]:
                bus_data.q_fixed[i] -= data.S[ii].imag
                # bus_data.ii_fixed[i] += data.I[ii].imag
                # bus_data.b_fixed[i] += data.Y[ii].imag

        # data.C_bus_elm[i, ii] = 1
        ii += 1

    bus_data.Y_shunt[:] = 0.0 + 0.0j
    bus_data.I_norton[:] = 0.0 + 0.0j

    for elm in circuit.get_external_grids():

        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            i = int(data.bus_idx[ii])
            is_norton: bool = elm.r != 0.0 or elm.x != 0.0

            # change stuff depending on the modes
            if elm.get_active_at(t_idx, scn_idx=scn_idx) and elm.mode == ExternalGridMode.VD and not is_norton:
                if data.fixed_voltage is not None:
                    data.fixed_voltage[ii] = True
                # bus_data.bus_types[i] = BusMode.Slack_tpe.value  # set as Slack
                bus_data.set_bus_mode(i, BusMode.Slack_tpe)

                set_bus_control_voltage(i=i,
                                        j=-1,
                                        remote_control=False,
                                        bus_name=bus_data.names[i],
                                        bus_data=bus_data,
                                        bus_voltage_used=bus_voltage_used,
                                        candidate_Vm=elm.get_Vm_at(t_idx, scn_idx=scn_idx),
                                        use_stored_guess=use_stored_guess,
                                        logger=logger)

            elif elm.get_active_at(t_idx, scn_idx=scn_idx) and elm.mode == ExternalGridMode.PV and not is_norton:
                # Only clamp the bus voltage in PV mode when there is no series impedance (r=0, x=0);
                # when r != 0 or x != 0, PV mode acts as a Norton equivalent whose terminal voltage floats.
                set_bus_control_voltage(i=i,
                                        j=-1,
                                        remote_control=False,
                                        bus_name=bus_data.names[i],
                                        bus_data=bus_data,
                                        bus_voltage_used=bus_voltage_used,
                                        candidate_Vm=elm.get_Vm_at(t_idx, scn_idx=scn_idx),
                                        use_stored_guess=use_stored_guess,
                                        logger=logger)
            else:
                pass

            data.S[ii] += elm.get_S_at(t_idx, scn_idx=scn_idx)

            if fill_three_phase:
                if elm.conn == ShuntConnectionType.GroundedStar:
                    data.S3_star[3 * ii + 1] += elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                    data.S3_star[3 * ii + 2] += elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                    data.S3_star[3 * ii + 3] += elm.get_Sc_at(t_idx, scn_idx=scn_idx)

                elif elm.conn == ShuntConnectionType.Delta:
                    data.S3_delta[3 * ii + 1] += elm.get_Sa_at(t_idx, scn_idx=scn_idx)
                    data.S3_delta[3 * ii + 2] += elm.get_Sb_at(t_idx, scn_idx=scn_idx)
                    data.S3_delta[3 * ii + 3] += elm.get_Sc_at(t_idx, scn_idx=scn_idx)

                else:
                    raise Exception(f"Unhandled connection type {elm.conn}")

            data.active[ii] = elm.get_active_at(t_idx, scn_idx=scn_idx)
            data.shift_key[ii] = elm.get_shift_key_at(t_idx, scn_idx=scn_idx)

            if elm.use_kw:
                # pass kW to MW
                data.S[ii] /= 1000.0
                data.cost[ii] /= 1000.0

            data.I[ii] = 0.0 + 0.0j
            data.Y[ii] = 0.0 + 0.0j
            if data.active[ii] and elm.bus is not None and elm.bus.Vnom > 0.0:
                if elm.mode == ExternalGridMode.PQ and (is_norton or elm.g != 0.0 or elm.b != 0.0):
                    # In PQ mode with r, x (or g, b), match the IIDM DanglingLine (pi-line + boundary load)
                    s_eq, i_eq, y_eq = compute_dangling_line_zip(
                        elm=elm,
                        s_base=circuit.Sbase,
                        t_idx=t_idx,
                        scn_idx=scn_idx,
                    )
                    data.S[ii] = s_eq
                    data.I[ii] = i_eq
                    data.Y[ii] = y_eq
                elif elm.mode in (ExternalGridMode.PV, ExternalGridMode.VD) and is_norton:
                    # Norton equivalent: Y_eq on Ybus diagonal (BusData.Y_shunt) + I_eq = E_eq / Z_eq (BusData.I_norton)
                    z_pu_eg: complex = complex(elm.r, elm.x)
                    y_pu_eg: complex = 1.0 / z_pu_eg
                    vm_eq: float = elm.get_Vm_at(t_idx, scn_idx=scn_idx)
                    va_eq: float = elm.get_Va_at(t_idx, scn_idx=scn_idx)
                    e_eq: complex = vm_eq * np.exp(1j * va_eq)
                    bus_data.Y_shunt[i] += y_pu_eg
                    bus_data.I_norton[i] += e_eq * y_pu_eg
                    if elm.g != 0.0 or elm.b != 0.0:
                        bus_data.Y_shunt[i] += complex(elm.g, elm.b)
                    else:
                        pass
                else:
                    # Skip admittance when r=0 and x=0 (and g=0, b=0)
                    pass
            else:
                pass

            # reactive power-sharing data
            if data.active[ii]:
                bus_data.q_fixed[i] += data.S[ii].imag
                bus_data.ii_fixed[i] += data.I[ii].imag
                bus_data.b_fixed[i] += data.Y[ii].imag

        # data.C_bus_elm[i, ii] = 1
        ii += 1

    for elm in circuit.get_current_injections():

        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            i = int(data.bus_idx[ii])

            data.I[ii] += elm.get_I_at(t_idx, scn_idx=scn_idx)

            if fill_three_phase:
                if elm.conn == ShuntConnectionType.GroundedStar:

                    data.I3_star[3 * ii + 1] += np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                    data.I3_star[3 * ii + 2] += np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                    data.I3_star[3 * ii + 3] += np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))

                elif elm.conn == ShuntConnectionType.Delta:

                    data.I3_delta[3 * ii + 1] += np.conj(elm.get_I1_at(t_idx, scn_idx=scn_idx))
                    data.I3_delta[3 * ii + 2] += np.conj(elm.get_I2_at(t_idx, scn_idx=scn_idx))
                    data.I3_delta[3 * ii + 3] += np.conj(elm.get_I3_at(t_idx, scn_idx=scn_idx))

                else:
                    raise Exception(f"Unhandled connection type {elm.conn}")

            data.active[ii] = elm.get_active_at(t_idx, scn_idx=scn_idx)
            data.cost[ii] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            data.shift_key[ii] = elm.get_shift_key_at(t_idx, scn_idx=scn_idx)

            if elm.use_kw:
                # pass kW to MW
                data.I[ii] /= 1000.0
                data.cost[ii] /= 1000.0

                # reactive power-sharing data
            if data.active[ii]:
                bus_data.q_fixed[i] += data.S[ii].imag
                bus_data.ii_fixed[i] += data.I[ii].imag
                bus_data.b_fixed[i] += data.Y[ii].imag

        # data.C_bus_elm[i, ii] = 1
        ii += 1

    data.rebuild_model_indices()
    return data


def update_shunt_data(
        data: ShuntData,
        circuit: MultiCircuit,
        bus_dict: Dict[Bus, int],
        bus_voltage_used: BoolVec,
        bus_data: BusData,
        t_idx: int,
        scn_idx: int,
        logger: Logger,
        use_stored_guess: bool = False,
        control_remote_voltage: bool = True,
        fill_three_phase: bool = False
) -> None:
    """Update shunt profiles and their derived voltage controls.

    :param data: Existing shunt data to update.
    :param circuit: Circuit that owns the shunt devices.
    :param bus_dict: Mapping from bus objects to numerical indices.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param bus_data: Compiled bus data updated with shunt control information.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving control-voltage conflicts.
    :param use_stored_guess: Preserve stored voltage guesses instead of control setpoints.
    :param control_remote_voltage: Allow remote shunt voltage controls to set their target bus.
    :param fill_three_phase: Populate phase-domain shunt admittance data.
    :return: None.
    """

    data.Y.fill(0.0)
    data.q_share.fill(0.0)
    data.q_droop.fill(0.0)
    data.q_droop_snom.fill(0.0)
    data.controllable_bus_idx.fill(0)
    if fill_three_phase:
        data.Y3_star.fill(0.0)
        data.Y3_delta.fill(0.0)
        data.A_floating_star.fill(0.0)
        data.B_floating_star.fill(0.0)
        data.C_floating_star.fill(0.0)
    else:
        pass

    ii = 0
    for k, elm in enumerate(circuit.shunts):

        if data.bus_idx[k] == -1:
            data.active[k] = False
        else:

            i = int(data.bus_idx[ii])

            data.active[k] = elm.get_active_at(t_idx, scn_idx=scn_idx)
            data.Y[k] = elm.get_Y_at(t_idx, scn_idx=scn_idx)

            if fill_three_phase:

                if elm.conn == ShuntConnectionType.GroundedStar:

                    Y_abc = any([elm.get_Ya_at(t_idx, scn_idx=scn_idx),
                                 elm.get_Yb_at(t_idx, scn_idx=scn_idx),
                                 elm.get_Yc_at(t_idx, scn_idx=scn_idx)])

                    if not Y_abc:
                        data.Y3_star[4 * ii + 1, 1] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                        data.Y3_star[4 * ii + 2, 2] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3
                        data.Y3_star[4 * ii + 3, 3] = elm.get_Y_at(t_idx, scn_idx=scn_idx) / 3

                    else:
                        data.Y3_star[4 * ii + 1, 1] = elm.get_Ya_at(t_idx, scn_idx=scn_idx)
                        data.Y3_star[4 * ii + 2, 2] = elm.get_Yb_at(t_idx, scn_idx=scn_idx)
                        data.Y3_star[4 * ii + 3, 3] = elm.get_Yc_at(t_idx, scn_idx=scn_idx)

                elif (elm.conn == ShuntConnectionType.FloatingStar
                      or (elm.conn == ShuntConnectionType.NeutralStar and not elm.phN)):

                    # Admittances
                    Ya = elm.get_Ya_at(t_idx, scn_idx=scn_idx)
                    Yb = elm.get_Yb_at(t_idx, scn_idx=scn_idx)
                    Yc = elm.get_Yc_at(t_idx, scn_idx=scn_idx)

                    Ysum = Ya + Yb + Yc

                    if Ysum != 0.0 + 0.0j:
                        data.A_floating_star[ii] = Ya / Ysum
                        data.B_floating_star[ii] = Yb / Ysum
                        data.C_floating_star[ii] = Yc / Ysum

                        A = Ya / Ysum
                        B = Yb / Ysum
                        C = Yc / Ysum

                        # First row
                        data.Y3_star[4 * ii + 1, 1] = (1 - A) * Ya
                        data.Y3_star[4 * ii + 1, 2] = -B * Ya
                        data.Y3_star[4 * ii + 1, 3] = -C * Ya

                        # Second row
                        data.Y3_star[4 * ii + 2, 1] = -A * Yb
                        data.Y3_star[4 * ii + 2, 2] = (1 - B) * Yb
                        data.Y3_star[4 * ii + 2, 3] = -C * Yb

                        # Third row
                        data.Y3_star[4 * ii + 3, 1] = -A * Yc
                        data.Y3_star[4 * ii + 3, 2] = -B * Yc
                        data.Y3_star[4 * ii + 3, 3] = (1 - C) * Yc

                elif elm.conn == ShuntConnectionType.NeutralStar:

                    # Admittance
                    Ya = elm.get_Ya_at(t_idx, scn_idx=scn_idx)
                    Yb = elm.get_Yb_at(t_idx, scn_idx=scn_idx)
                    Yc = elm.get_Yc_at(t_idx, scn_idx=scn_idx)
                    # First row
                    data.Y3_star[4 * ii + 0, 0] = Ya + Yb + Yc + 1e-10j
                    data.Y3_star[4 * ii + 0, 1] = -Ya
                    data.Y3_star[4 * ii + 0, 2] = -Yb
                    data.Y3_star[4 * ii + 0, 3] = -Yc
                    # Second row
                    data.Y3_star[4 * ii + 1, 0] = -Ya
                    data.Y3_star[4 * ii + 1, 1] = Ya
                    # Third row
                    data.Y3_star[4 * ii + 2, 0] = -Yb
                    data.Y3_star[4 * ii + 2, 2] = Yb
                    # Fourth row
                    data.Y3_star[4 * ii + 3, 0] = -Yc
                    data.Y3_star[4 * ii + 3, 3] = Yc

                elif elm.conn == ShuntConnectionType.Delta:

                    data.Y3_star[4 * ii:4 * ii + 4, [0, 1, 2, 3]] = delta2StarAdmittance(
                        Yab=elm.get_Ya_at(t_idx, scn_idx=scn_idx),
                        Ybc=elm.get_Yb_at(t_idx, scn_idx=scn_idx),
                        Yca=elm.get_Yc_at(t_idx, scn_idx=scn_idx)
                    )

                else:
                    raise Exception(f"Unhandled connection type {elm.conn}")

            if elm.use_kw:
                # pass kW to MW
                data.Y[ii] /= 1000.0

            # reactive power-sharing data
            if data.active[ii]:
                bus_data.b_fixed[i] += data.Y[ii].imag

        # data.C_bus_elm[i, k] = 1
        ii += 1

    for elm in circuit.controllable_shunts:

        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            i = int(data.bus_idx[ii])

            if elm.facility is not None and elm.use_facility_control:
                data.vset[ii] = elm.facility.get_Vset_at(t_idx, scn_idx=scn_idx)
            else:
                data.vset[ii] = elm.get_Vset_at(t_idx, scn_idx=scn_idx)


            data.active[ii] = elm.get_active_at(t_idx, scn_idx=scn_idx)
            data.cost[ii] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            data.step[ii] = int(elm.get_step_at(t_idx, scn_idx=scn_idx))

            if elm.control_mode == ShuntControlMode.Locked:
                data.Y[ii] += elm.get_Y_at(t_idx, scn_idx=scn_idx)

            if elm.control_mode == ShuntControlMode.ReactivePower:
                # Reactive-power controllers without a measured target retain their imported operating admittance.
                data.Y[ii] += elm.get_Y_at(t_idx, scn_idx=scn_idx)

            if elm.control_mode == ShuntControlMode.Continuous:
                data.Y[ii] += elm.get_Y_at(t_idx, scn_idx=scn_idx)

            if elm.control_mode == ShuntControlMode.Discrete:
                # Base injection at the current step, using the same 0-prepended
                # cumulative ladder as data.b_steps/data.g_steps and the discrete
                # controller (step 0 = neutral/off, step k = first k blocks on).
                cum_b = data.b_steps[ii]
                cum_g = data.g_steps[ii]
                s = data.step[ii] if 0 <= data.step[ii] < len(cum_b) else 0
                data.Y[ii] += complex(cum_g[s], cum_b[s])

            if elm.control_mode == ShuntControlMode.QVDroop and data.active[ii]:
                scale = 1000.0 if elm.use_kw else 1.0
                if elm.Qdroop == 0.0 and elm.Snom != 0.0:
                    # Legacy SVCs clamp the measured voltage and store the droop in percent.
                    if (not np.all(np.isfinite((elm.Snom, elm.droop, data.vset[ii], elm.Vmin, elm.Vmax)))
                            or elm.Snom <= 0.0 or elm.droop <= 0.0 or elm.Vmin <= 0.0
                            or not elm.Vmin <= data.vset[ii] <= elm.Vmax
                            or bus_data.is_dc[i] or not (elm.phA and elm.phB and elm.phC)
                            or (elm.control_bus is not None and elm.control_bus != elm.bus)):
                        raise ValueError('Shunt Q-V droop requires a local AC three-phase bus, positive rating/droop '
                                         'and ordered voltage clamps: ' + elm.name)
                    data.q_droop[ii] = elm.droop
                    data.q_droop_snom[ii] = elm.Snom / scale
                    data.controllable_bus_idx[ii] = i
                    data.Y[ii] = complex(elm.get_Y_at(t_idx, scn_idx=scn_idx).real)
                else:
                    # The droop sets B from the control voltage and keeps it in [Bmin, Bmax]; the bus stays PQ.
                    if (not np.all(np.isfinite((elm.Qdroop, elm.Bmin, elm.Bmax, data.vset[ii])))
                            or elm.Qdroop <= 0.0 or elm.Bmin > elm.Bmax or data.vset[ii] <= 0.0):
                        raise ValueError(
                            'Shunt Q-V droop requires a positive Qdroop, Bmin <= Bmax and a positive Vset: '
                            + elm.name)
                    if bus_data.is_dc[i]:
                        raise ValueError('Shunt Q-V droop requires an AC bus: ' + elm.name)
                    if fill_three_phase and not (elm.phA and elm.phB and elm.phC):
                        raise ValueError('Shunt Q-V droop requires three connected phases in three-phase power flow: '
                                         + elm.name)
                    data.q_droop[ii] = elm.Qdroop / scale
                    data.qmin[ii] = elm.Bmin / scale
                    data.qmax[ii] = elm.Bmax / scale
                    data.controllable_bus_idx[ii] = i if elm.control_bus is None else bus_dict[elm.control_bus]

            if fill_three_phase:
                if elm.conn == ShuntConnectionType.GroundedStar:
                    pattern: np.ndarray = np.eye(3, dtype=complex)
                elif elm.conn in (ShuntConnectionType.Delta, ShuntConnectionType.FloatingStar):
                    pattern = fortescue_012_to_abc(0j, 1 + 0j, 1 + 0j)
                else:
                    raise ValueError('Controllable shunt does not support an explicit neutral in ABC: '
                                     + elm.name)
                # Reuse the actual scalar step: step zero has exactly zero admittance.
                admittance: complex = data.Y[ii]
                if elm.control_mode == ShuntControlMode.Continuous:
                    if bus_data.bus_types[i] != BusMode.Slack_tpe.value:
                        # U1 control supplies B; do not also stamp it as a fixed shunt.
                        admittance = complex(admittance.real)
                    else:
                        pass
                else:
                    pass
                block: np.ndarray = pattern * admittance / 3.0
                if elm.control_mode == ShuntControlMode.Locked:
                    phase_y: np.ndarray = np.array((elm.get_Ya_at(t_idx, scn_idx=scn_idx),
                                                    elm.get_Yb_at(t_idx, scn_idx=scn_idx),
                                                    elm.get_Yc_at(t_idx, scn_idx=scn_idx)))
                    # Preserve explicit phase data, excluding the historical constructor defaults.
                    if np.any(phase_y) and not np.all(phase_y == complex(1e-20, 1e-20)):
                        if elm.conn == ShuntConnectionType.GroundedStar:
                            block = np.diag(phase_y)
                        elif elm.conn == ShuntConnectionType.Delta:
                            block = delta2StarAdmittance(Yab=phase_y[0], Ybc=phase_y[1], Yca=phase_y[2])[1:4, 1:4]
                        elif np.sum(phase_y) != 0j:
                            block = np.diag(phase_y) - np.outer(phase_y, phase_y) / np.sum(phase_y)
                        else:
                            raise ValueError('Floating shunt phase admittances sum to zero: ' + elm.name)
                    else:
                        pass
                else:
                    pass
                data.Y3_star[4 * ii + 1:4 * ii + 4, 1:4] = (
                        block * data.active[ii] / (1000.0 if elm.use_kw else 1.0))

            if elm.control_mode == ShuntControlMode.Continuous and data.active[ii]:
                if elm.control_bus is not None:
                    remote_control = True
                    j = bus_dict[elm.control_bus]
                else:
                    remote_control = False
                    j = -1

                data.controllable_bus_idx[ii] = j

                set_bus_control_voltage(i=i,
                                        j=j,
                                        remote_control=remote_control and control_remote_voltage,
                                        bus_name=bus_data.names[i],
                                        bus_data=bus_data,
                                        bus_voltage_used=bus_voltage_used,
                                        candidate_Vm=data.vset[ii],
                                        use_stored_guess=use_stored_guess,
                                        logger=logger)

            if elm.use_kw:
                # pass kW to MW
                data.Y[ii] /= 1000.0

            # reactive power-sharing data
            if data.active[ii]:
                if data.control_mode_int[ii] == ShuntControlMode.Locked.idx():
                    bus_data.q_shared_total[i] += data.Y[ii].imag
                    data.q_share[ii] = data.Y[ii].imag
                else:
                    bus_data.b_fixed[i] += data.Y[ii].imag

        # data.C_bus_elm[i, ii] = 1
        ii += 1

    for st_elm in circuit.statcoms:
        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            b_idx_st: int = int(data.bus_idx[ii])
            st_active: bool = bool(st_elm.get_active_at(t_idx, scn_idx=scn_idx)) and st_elm.bus is not None
            data.active[ii] = st_active
            data.is_controlled[ii] = st_elm.get_is_controlled_at(t_idx, scn_idx=scn_idx)
            data.vset[ii] = st_elm.get_Vset_at(t_idx, scn_idx=scn_idx)
            data.qset[ii] = st_elm.get_Qset_at(t_idx, scn_idx=scn_idx) / circuit.Sbase
            data.qmin[ii] = st_elm.Qmin / circuit.Sbase
            data.qmax[ii] = st_elm.Qmax / circuit.Sbase
            data.snom[ii] = st_elm.Snom / circuit.Sbase
            data.cost[ii] = st_elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            if st_active and not use_stored_guess and data.is_controlled[ii] and data.vset[ii] > 0.0:
                set_bus_control_voltage(
                    i=b_idx_st,
                    j=-1,
                    remote_control=False,
                    bus_name=st_elm.bus.name,
                    bus_voltage_used=bus_voltage_used,
                    bus_data=bus_data,
                    candidate_Vm=data.vset[ii],
                    use_stored_guess=use_stored_guess,
                    logger=logger,
                    set_bus_mode=False,
                )
            else:
                pass
        ii += 1

    for svc_elm in circuit.svcs:
        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            b_idx_svc: int = int(data.bus_idx[ii])
            svc_active: bool = bool(svc_elm.get_active_at(t_idx, scn_idx=scn_idx)) and svc_elm.bus is not None
            data.active[ii] = svc_active
            data.is_controlled[ii] = svc_elm.get_is_controlled_at(t_idx, scn_idx=scn_idx)
            data.vset[ii] = svc_elm.get_Vset_at(t_idx, scn_idx=scn_idx)
            data.qset[ii] = svc_elm.get_Bset_at(t_idx, scn_idx=scn_idx) / circuit.Sbase
            data.qmin[ii] = svc_elm.Bmin / circuit.Sbase
            data.qmax[ii] = svc_elm.Bmax / circuit.Sbase
            data.q_droop[ii] = svc_elm.droop
            data.cost[ii] = svc_elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            if svc_active and not use_stored_guess and data.is_controlled[ii] and data.vset[ii] > 0.0 and svc_elm.droop <= 0.0:
                set_bus_control_voltage(
                    i=b_idx_svc,
                    j=-1,
                    remote_control=False,
                    bus_name=svc_elm.bus.name,
                    bus_voltage_used=bus_voltage_used,
                    bus_data=bus_data,
                    candidate_Vm=data.vset[ii],
                    use_stored_guess=use_stored_guess,
                    logger=logger,
                    set_bus_mode=False,
                )
            else:
                pass
        ii += 1

    for sc_elm in circuit.synchronous_compensators:
        if data.bus_idx[ii] == -1:
            data.active[ii] = False
        else:
            b_idx_sc: int = int(data.bus_idx[ii])
            sc_active: bool = bool(sc_elm.get_active_at(t_idx, scn_idx=scn_idx)) and sc_elm.bus is not None
            data.active[ii] = sc_active
            data.is_controlled[ii] = sc_elm.get_is_controlled_at(t_idx, scn_idx=scn_idx)
            data.vset[ii] = sc_elm.get_Vset_at(t_idx, scn_idx=scn_idx)
            data.qset[ii] = sc_elm.get_Qset_at(t_idx, scn_idx=scn_idx) / circuit.Sbase
            data.qmin[ii] = sc_elm.Qmin / circuit.Sbase
            data.qmax[ii] = sc_elm.Qmax / circuit.Sbase
            data.snom[ii] = sc_elm.Snom / circuit.Sbase
            data.r1[ii] = sc_elm.R1
            data.x1[ii] = sc_elm.X1
            data.r0[ii] = sc_elm.R0
            data.x0[ii] = sc_elm.X0
            data.r2[ii] = sc_elm.R2
            data.x2[ii] = sc_elm.X2
            data.h[ii] = sc_elm.H
            data.cost[ii] = sc_elm.get_Cost_at(t_idx, scn_idx=scn_idx)
            if sc_active and not use_stored_guess and data.is_controlled[ii] and data.vset[ii] > 0.0:
                set_bus_control_voltage(
                    i=b_idx_sc,
                    j=-1,
                    remote_control=False,
                    bus_name=sc_elm.bus.name,
                    bus_voltage_used=bus_voltage_used,
                    bus_data=bus_data,
                    candidate_Vm=data.vset[ii],
                    use_stored_guess=use_stored_guess,
                    logger=logger,
                    set_bus_mode=False,
                )
            else:
                pass
        ii += 1


def update_generator_parent(
        k: int,
        data: GeneratorData | BatteryData,
        elm: dev.Generator | dev.Battery,
        bus_dict: Dict[dev.Bus, int],
        bus_voltage_used: BoolVec,
        logger: Logger,
        bus_data: BusData,
        t_idx: int,
        scn_idx: int,
        use_stored_guess: bool = False,
        control_remote_voltage: bool = True,
        fill_three_phase: bool = False
) -> None:
    """Update fields shared by a generator and a battery.

    :param k: Device row in ``data``.
    :param data: Generator or battery data receiving the compiled values.
    :param elm: Generator-like device to update.
    :param bus_dict: Mapping from bus objects to numerical indices.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param logger: Logger receiving control-voltage conflicts.
    :param bus_data: Compiled bus data updated with generation and controls.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param use_stored_guess: Preserve stored voltage guesses instead of control setpoints.
    :param control_remote_voltage: Allow remote voltage controls to set their target bus.
    :param fill_three_phase: Populate the balanced phase-domain active-power values.
    :return: None.
    """
    if data.bus_idx[k] == -1:
        data.active[k] = False
        return

    data.q[k] = 0.0
    data.q_share[k] = 0.0
    data.controllable_bus_idx[k] = 0

    idx3 = np.arange(3)
    i = int(data.bus_idx[k])

    control_mode: GeneratorControlMode = elm.get_control_mode_prof_at(t_idx, scn_idx=scn_idx)
    data.control_mode_int[k] = control_mode.idx()

    data.dispatchable[k] = elm.get_enabled_dispatch_at(t_idx, scn_idx=scn_idx)
    data.must_run[k] = elm.get_must_run_at(t_idx, scn_idx=scn_idx)
    data.p[k] = elm.get_P_at(t_idx, scn_idx=scn_idx)
    data.active[k] = elm.get_active_at(t_idx, scn_idx=scn_idx)

    if elm.facility is not None and elm.use_facility_control:
        data.v[k] = elm.facility.get_Vset_at(t_idx, scn_idx=scn_idx)
    else:
        data.v[k] = elm.get_Vset_at(t_idx, scn_idx=scn_idx)

    pmin, pmax = normalize_upper_bound(
        lower=elm.get_Pmin_at(t_idx, scn_idx=scn_idx),
        upper=elm.get_Pmax_at(t_idx, scn_idx=scn_idx),
        logger=logger,
        device_name=elm.name,
        device_class=str(elm.device_type.value),
        lower_name="Pmin",
        upper_name="Pmax",
    )
    data.pmax[k] = pmax
    data.pmin[k] = pmin

    if elm.use_reactive_power_curve:
        data.qmin[k] = elm.q_curve.get_qmin(data.p[k])
        data.qmax[k] = elm.q_curve.get_qmax(data.p[k])
    else:
        data.qmin[k] = elm.get_Qmin_at(t_idx, scn_idx=scn_idx)
        data.qmax[k] = elm.get_Qmax_at(t_idx, scn_idx=scn_idx)

    data.cost_0[k] = elm.get_Cost0_at(t_idx, scn_idx=scn_idx)
    data.cost_1[k] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)
    data.cost_2[k] = elm.get_Cost2_at(t_idx, scn_idx=scn_idx)
    data.shift_key[k] = elm.get_shift_key_at(t_idx, scn_idx=scn_idx)

    if data.active[k]:
        if elm.get_srap_enabled_at(t_idx, scn_idx=scn_idx) and data.p[k] > 0.0:
            bus_data.srap_available_power[i] += data.p[k]

        if control_mode == GeneratorControlMode.V:
            if elm.control_bus is not None:
                remote_control = True
                j = bus_dict[elm.control_bus]
            else:
                remote_control = False
                j = -1

            data.controllable_bus_idx[k] = j

            set_bus_control_voltage(i=i,
                                    j=j,
                                    remote_control=remote_control and control_remote_voltage,
                                    bus_name=bus_data.names[i],
                                    bus_data=bus_data,
                                    bus_voltage_used=bus_voltage_used,
                                    candidate_Vm=data.v[k],
                                    use_stored_guess=use_stored_guess,
                                    logger=logger)
            data.q[k] = 0.0

        elif control_mode == GeneratorControlMode.Q:
            data.q[k] = elm.get_Q_at(t_idx, scn_idx=scn_idx)

        elif control_mode == GeneratorControlMode.QVDroop:
            # Q will be computed by the droop
            data.q[k] = 0.0
        else:
            pass

    if elm.use_kw:
        # pass kW to MW
        data.p[k] /= 1000.0
        data.pmax[k] /= 1000.0
        data.pmin[k] /= 1000.0
        data.qmax[k] /= 1000.0
        data.qmin[k] /= 1000.0
        # data.cost_0[k] /= 1000.0
        data.cost_1[k] /= 1000.0
        data.cost_2[k] /= 1e6  # this is because of MW^2

    if fill_three_phase:
        # Note: for a generator that is balanced, the delta and star configurations
        # translate to the same values in star
        data.p3_star[3 * k + idx3] = data.p[k] / 3.0

    # reactive power-sharing data
    # We use P as a reference for scaling, hence issues may arise if P = 0.0
    # Thus we add a small value to compensate for that
    # The small value cannot be 1e-20, as then the split of Q 
    # would be half the value (1e-20/1e-20). 
    # A value of 1e-14 seems a sweet compromise.
    if data.active[k]:
        if data.control_mode_int[k] == GeneratorControlMode.V.idx():
            bus_data.q_shared_total[i] += data.p[k] + 1e-14
            data.q_share[k] = data.p[k] + 1e-14
            # bus_data.q_shared_total[i] += data.p[k]
            # data.q_share[k] = data.p[k]
        else:
            bus_data.q_fixed[i] += data.get_q_at(k)


def update_generator_data(
        data: GeneratorData,
        circuit: MultiCircuit,
        bus_dict: Dict[Bus, int],
        bus_voltage_used: BoolVec,
        logger: Logger,
        bus_data: BusData,
        t_idx: int,
        scn_idx: int,
        opf_results: VALID_OPF_RESULTS | None = None,
        use_stored_guess: bool = False,
        control_remote_voltage: bool = True,
        fill_three_phase: bool = False
) -> Dict[str, int]:
    """Update generators and return their numerical indices by idtag.

    :param data: Existing generator data to update.
    :param circuit: Circuit that owns the generators.
    :param bus_dict: Mapping from bus objects to numerical indices.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param logger: Logger receiving control-voltage conflicts.
    :param bus_data: Compiled bus data updated with generator controls.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param opf_results: Optional OPF dispatch results that replace active-power setpoints.
    :param use_stored_guess: Preserve stored voltage guesses instead of control setpoints.
    :param control_remote_voltage: Allow remote voltage controls to set their target bus.
    :param fill_three_phase: Populate balanced phase-domain active-power values.
    :return: Mapping from generator idtag to row index.
    """

    gen_index_dict: Dict[str, int] = dict()
    for k, elm in enumerate(circuit.get_generators()):

        gen_index_dict[elm.idtag] = k  # associate the idtag to the index

        update_generator_parent(k=k,
                              elm=elm,
                              data=data,
                              bus_data=bus_data,
                              bus_dict=bus_dict,
                              bus_voltage_used=bus_voltage_used,
                              logger=logger,
                              t_idx=t_idx,
                              scn_idx=scn_idx,
                              use_stored_guess=use_stored_guess,
                              control_remote_voltage=control_remote_voltage,
                              fill_three_phase=fill_three_phase)

    return gen_index_dict


def update_battery_data(
        data: BatteryData,
        circuit: MultiCircuit,
        bus_dict: Dict[Bus, int],
        bus_voltage_used: BoolVec,
        logger: Logger,
        bus_data: BusData,
        t_idx: int,
        scn_idx: int,
        opf_results: VALID_OPF_RESULTS | None = None,
        control_remote_voltage: bool = True,
        fill_three_phase: bool = False
) -> None:
    """Update battery profiles and OPF dispatch.

    :param data: Existing battery data to update.
    :param circuit: Circuit that owns the batteries.
    :param bus_dict: Mapping from bus objects to numerical indices.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param logger: Logger receiving invalid state-of-charge bounds.
    :param bus_data: Compiled bus data updated with battery controls.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param opf_results: Optional OPF dispatch results that replace active power.
    :param control_remote_voltage: Allow remote voltage controls to set their target bus.
    :param fill_three_phase: Populate balanced phase-domain active-power values.
    :return: None.
    """

    for k, elm in enumerate(circuit.get_batteries()):

        update_generator_parent(k=k,
                              elm=elm,
                              data=data,
                              bus_data=bus_data,
                              bus_dict=bus_dict,
                              bus_voltage_used=bus_voltage_used,
                              logger=logger,
                              t_idx=t_idx,
                              scn_idx=scn_idx,
                              control_remote_voltage=control_remote_voltage,
                              fill_three_phase=fill_three_phase)


def update_parent_branch(i: int,
                       elm: BRANCH_TYPES,
                       data: PassiveBranchData,
                       bus_data: BusData,
                       bus_voltage_used: BoolVec,
                       use_stored_guess: bool,
                       t_idx: int,
                       scn_idx: int) -> tuple[int, int]:
    """Update profiles common to every passive branch.

    :param i: Branch row in ``data``.
    :param elm: Branch device to compile.
    :param data: Existing passive branch data to update.
    :param bus_data: Compiled bus data whose voltage guesses may be initialized.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param use_stored_guess: Preserve stored voltage guesses instead of virtual taps.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :return: Numerical indices of the from and to buses.
    """

    data.active[i] = elm.get_active_at(t_idx, scn_idx=scn_idx)
    data.rates[i] = elm.get_rate_at(t_idx, scn_idx=scn_idx)
    data.contingency_rates[i] = data.rates[i] * elm.get_contingency_factor_at(t_idx, scn_idx=scn_idx)
    data.protection_rates[i] = data.rates[i] * elm.get_protection_rating_factor_at(t_idx, scn_idx=scn_idx)
    data.overload_cost[i] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)

    f = int(data.F[i])
    t = int(data.T[i])

    # This is to initialize the bus voltages for branches
    # that do have a significant virtual tap difference.
    # i.e. transformers for distribution systems

    # Grounded buses carry a pinned ground-reference Vbus from update_bus_data
    # and must not be overwritten by the virtual-tap default.
    if not bus_voltage_used[f] and not use_stored_guess and not bus_data.is_grounded[f]:
        bus_data.Vbus[f] = data.virtual_tap_f[i]

    if not bus_voltage_used[t] and not use_stored_guess and not bus_data.is_grounded[t]:
        bus_data.Vbus[t] = data.virtual_tap_t[i]

    return f, t


def update_controllable_branch(
        ii: int,
        elm: Union[dev.Transformer2W, dev.Winding, dev.UPFC],
        data: PassiveBranchData,
        ctrl_data: ActiveBranchData,
        bus_data: BusData,
        t_idx: int,
        scn_idx: int,
        opf_results: VALID_OPF_RESULTS | None,
        use_stored_guess: bool,
        bus_voltage_used: BoolVec,
        Sbase: float,
        control_taps_modules: bool,
        control_taps_phase: bool,
        logger: Logger) -> None:
    """Update a transformer, winding, or UPFC and its active controls.

    :param ii: Branch row in the passive and controllable branch data.
    :param elm: Controllable branch device to update.
    :param data: Existing passive branch data to update.
    :param ctrl_data: Active branch data receiving tap and setpoint controls.
    :param bus_data: Compiled bus data whose voltage guess may be initialized.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param opf_results: Optional OPF results that fix tap operating points.
    :param use_stored_guess: Preserve stored voltage guesses instead of control setpoints.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param Sbase: Circuit power base used to convert power setpoints to per unit.
    :param control_taps_modules: Update tap-magnitude controls.
    :param control_taps_phase: Update tap-angle controls.
    :param logger: Logger receiving invalid control configuration diagnostics.
    :return: None.
    """
    update_parent_branch(i=ii,
                       elm=elm,
                       data=data,
                       bus_data=bus_data,
                       bus_voltage_used=bus_voltage_used,
                       use_stored_guess=use_stored_guess,
                       t_idx=t_idx,
                       scn_idx=scn_idx)

    if control_taps_phase:
        ctrl_data.tap_phase_control_mode[ii] = elm.get_tap_phase_control_mode_at(t_idx, scn_idx=scn_idx).idx()

    if control_taps_modules:
        ctrl_data.tap_module_control_mode[ii] = elm.get_tap_module_control_mode_at(t_idx, scn_idx=scn_idx).idx()

        if elm.regulation_bus is None and ctrl_data.tap_module_control_mode[ii] == TapModuleControl.Vm.idx():
            logger.add_warning("Unspecified regulation bus",
                               device_class=elm.device_type.value,
                               device=elm.name)
        else:
            pass


    ctrl_data.Pset[ii] = elm.get_Pset_at(t_idx, scn_idx=scn_idx) / Sbase
    ctrl_data.Qset[ii] = elm.get_Qset_at(t_idx, scn_idx=scn_idx) / Sbase
    ctrl_data.vset[ii] = elm.get_vset_at(t_idx, scn_idx=scn_idx)

    ctrl_data.tap_angle[ii] = elm.get_tap_phase_at(t_idx, scn_idx=scn_idx)
    ctrl_data.tap_module[ii] = elm.get_tap_module_at(t_idx, scn_idx=scn_idx)


    if ctrl_data.tap_module_control_mode[ii] != TapModuleControl.fixed.idx():
        ctrl_data.any_pf_control = True

    if not ctrl_data.any_pf_control:  # if true, we can skip this step
        if ctrl_data.tap_phase_control_mode[ii] != TapPhaseControl.fixed.idx():
            ctrl_data.any_pf_control = True

    if not use_stored_guess:
        if ctrl_data.tap_module_control_mode[ii] == TapModuleControl.Vm.idx():
            ctrl_data.any_pf_control = True
            bus_idx = ctrl_data.tap_controlled_buses[ii]
            if not bus_voltage_used[bus_idx]:
                if elm.vset > 0.0:
                    bus_data.Vbus[bus_idx] = elm.vset
                else:
                    logger.add_warning("Branch control voltage out of bounds",
                                       device_class=str(elm.device_type.value),
                                       device=elm.name,
                                       value=elm.vset)
            elif elm.vset != bus_data.Vbus[bus_idx]:
                logger.add_error(msg='Different control voltage set points',
                                 device=bus_data.names[bus_idx],
                                 value=elm.vset,
                                 expected_value=bus_data.Vbus[bus_idx])

        # modify the voltage angle guess using the phase
        if ctrl_data.tap_angle[ii] != 0:
            f = int(data.F[ii])
            if not bus_voltage_used[f] and bus_data.bus_types[f] != BusMode.Slack_tpe.value:
                Vm = abs(bus_data.Vbus[f])
                Va = np.angle(bus_data.Vbus[f], deg=False)
                bus_data.Vbus[f] = Vm * np.exp(1j * (Va + ctrl_data.tap_angle[ii]))
            else:
                pass
        else:
            pass


def update_branch_temperature(i: int,
                              elm: BRANCH_TYPES,
                              data: PassiveBranchData,
                              t_idx: int,
                              scn_idx: int,
                              tolerance_mode: BranchImpedanceMode) -> None:
    """Update resistance from the operating-temperature profile.

    :param i: Numerical branch index.
    :param elm: Branch with temperature and resistance properties.
    :param data: Existing passive branch data.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index.
    :param tolerance_mode: Impedance tolerance used in the initial compilation.
    :return: None.
    """
    resistance: float = elm.R * (1.0 + elm.alpha * (elm.get_temp_oper_at(t_idx, scn_idx) - elm.temp_base))
    if tolerance_mode == BranchImpedanceMode.Lower:
        resistance *= 1.0 - elm.tolerance / 100.0
    elif tolerance_mode == BranchImpedanceMode.Upper:
        resistance *= 1.0 + elm.tolerance / 100.0
    else:
        pass
    if isinstance(elm, (dev.Transformer2W, dev.Winding)):
        correction_real: float
        correction_imag: float
        correction_real, correction_imag = elm.tap_changer.get_impedance_correction()
        resistance *= correction_real
    else:
        pass
    data.R[i] = resistance


def update_branch_data(
        data: PassiveBranchData,
        ctrl_data: ActiveBranchData,
        circuit: MultiCircuit,
        bus_data: BusData,
        bus_voltage_used: BoolVec,
        sbase: float,
        t_idx: int,
        scn_idx: int,
        apply_temperature: bool = False,
        branch_tolerance_mode: BranchImpedanceMode = BranchImpedanceMode.Specified,
        opf_results: VALID_OPF_RESULTS | None = None,
        use_stored_guess: bool = False,
        control_taps_modules: bool = True,
        control_taps_phase: bool = True,
        logger: Logger = Logger()
) -> Dict[BRANCH_TYPES, int]:
    """
    Update branch profiles for a time step.
    :param data: BranchData
    :param ctrl_data: ControllableBranchData
    :param circuit: MultiCircuit
    :param bus_data: BusData
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param sbase: Base power of the existing numerical circuit.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param apply_temperature: Update resistance from operating-temperature profiles.
    :param branch_tolerance_mode: Impedance tolerance used in the initial compilation.
    :param opf_results: OptimalPowerFlowResults
    :param use_stored_guess: use the stored voltage ?
    :param control_taps_modules: Control TapsModules
    :param control_taps_phase: Control TapsPhase
    :param logger: Logger
    :return: BranchData
    """

    branch_dict: Dict[BRANCH_TYPES, int] = dict()
    ii = 0

    # Update the lines
    for i, elm in enumerate(circuit.lines):
        # generic stuff
        update_parent_branch(i=ii,
                           elm=elm,
                           data=data,
                           bus_data=bus_data,
                           bus_voltage_used=bus_voltage_used,
                           use_stored_guess=use_stored_guess,
                           t_idx=t_idx,
                           scn_idx=scn_idx)


        if apply_temperature:
            update_branch_temperature(i=ii, elm=elm, data=data, t_idx=t_idx,
                                      scn_idx=scn_idx, tolerance_mode=branch_tolerance_mode)
        else:
            pass

        data.angle_min[ii] = elm.angle_min
        data.angle_max[ii] = elm.angle_max

        # store for later
        branch_dict[elm] = ii


        ii += 1

    # DC-lines
    for i, elm in enumerate(circuit.dc_lines):
        # generic stuff
        update_parent_branch(i=ii,
                           elm=elm,
                           data=data,
                           bus_data=bus_data,
                           bus_voltage_used=bus_voltage_used,
                           use_stored_guess=use_stored_guess,
                           t_idx=t_idx,
                           scn_idx=scn_idx)


        if apply_temperature:
            update_branch_temperature(i=ii, elm=elm, data=data, t_idx=t_idx,
                                      scn_idx=scn_idx, tolerance_mode=branch_tolerance_mode)
        else:
            pass

        # store for later
        branch_dict[elm] = ii


        ii += 1

    # 2-winding transformers
    for i, elm in enumerate(circuit.transformers2w):
        update_controllable_branch(ii=ii,
                                 elm=elm,
                                 data=data,
                                 ctrl_data=ctrl_data,
                                 bus_data=bus_data,
                                 t_idx=t_idx,
                                 scn_idx=scn_idx,
                                 opf_results=opf_results,
                                 use_stored_guess=use_stored_guess,
                                 bus_voltage_used=bus_voltage_used,
                                 Sbase=sbase,
                                 control_taps_modules=control_taps_modules,
                                 control_taps_phase=control_taps_phase,
                                 logger=logger)


        if apply_temperature:
            update_branch_temperature(i=ii, elm=elm, data=data, t_idx=t_idx,
                                      scn_idx=scn_idx, tolerance_mode=branch_tolerance_mode)
        else:
            pass

        # store for later
        branch_dict[elm] = ii


        ii += 1

    # windings
    for i, elm in enumerate(circuit.windings):

        if data.F[ii] >= 0 and data.T[ii] >= 0:
            # generic stuff
            update_controllable_branch(ii=ii,
                                     elm=elm,
                                     data=data,
                                     ctrl_data=ctrl_data,
                                     bus_data=bus_data,
                                     t_idx=t_idx,
                                     scn_idx=scn_idx,
                                     opf_results=opf_results,
                                     use_stored_guess=use_stored_guess,
                                     bus_voltage_used=bus_voltage_used,
                                     Sbase=sbase,
                                     control_taps_modules=control_taps_modules,
                                     control_taps_phase=control_taps_phase,
                                     logger=logger)


            if apply_temperature:
                update_branch_temperature(i=ii, elm=elm, data=data, t_idx=t_idx,
                                          scn_idx=scn_idx, tolerance_mode=branch_tolerance_mode)
            else:
                pass

            # store for later
            branch_dict[elm] = ii

    
            ii += 1

        else:
            logger.add_error("Ill connected winding", device=elm.idtag)

    # UPFC
    for i, elm in enumerate(circuit.upfc_devices):
        # generic stuff
        update_controllable_branch(ii=ii,
                                 elm=elm,
                                 data=data,
                                 ctrl_data=ctrl_data,
                                 bus_data=bus_data,
                                 t_idx=t_idx,
                                 scn_idx=scn_idx,
                                 opf_results=opf_results,
                                 use_stored_guess=use_stored_guess,
                                 bus_voltage_used=bus_voltage_used,
                                 Sbase=sbase,
                                 control_taps_modules=control_taps_modules,
                                 control_taps_phase=control_taps_phase,
                                 logger=logger)

        ctrl_data.is_upfc[ii] = True
        ctrl_data.upfc_qsh_min[ii] = elm.Qsh_min / sbase
        ctrl_data.upfc_qsh_max[ii] = elm.Qsh_max / sbase
        ctrl_data.upfc_vcr_max[ii] = elm.Vcr_max
        ctrl_data.upfc_control_mode[ii] = elm.control_mode.idx()
        ctrl_data.upfc_vcr[ii] = elm.Vcr_mag * np.exp(1.0j * np.deg2rad(elm.Vcr_angle))
        data.R[ii] = elm.R
        data.X[ii] = elm.X
        data.G[ii] = 0.0
        data.B[ii] = 0.0
        if elm.get_active_at(t_idx, scn_idx=scn_idx):
            ctrl_data.any_pf_control = True
            vsh_val: float = elm.get_vset_at(t_idx, scn_idx=scn_idx)
            if not use_stored_guess and vsh_val > 0.0:
                bus_f_idx: int = int(data.F[ii])
                set_bus_control_voltage(
                    i=bus_f_idx,
                    j=-1,
                    remote_control=False,
                    bus_name=elm.bus_from.name,
                    bus_voltage_used=bus_voltage_used,
                    bus_data=bus_data,
                    candidate_Vm=vsh_val,
                    use_stored_guess=use_stored_guess,
                    logger=logger,
                    set_bus_mode=False,
                )
            else:
                pass
        else:
            pass

        # store for later
        branch_dict[elm] = ii

        ii += 1

    # TCSC
    for elm in circuit.tcsc_devices:
        update_controllable_branch(
            ii=ii, elm=elm, data=data, ctrl_data=ctrl_data, bus_data=bus_data,
            t_idx=t_idx, scn_idx=scn_idx, opf_results=opf_results,
            use_stored_guess=use_stored_guess, bus_voltage_used=bus_voltage_used,
            Sbase=sbase, control_taps_modules=control_taps_modules,
            control_taps_phase=control_taps_phase, logger=logger,
        )
        ctrl_data.is_tcsc[ii] = True
        ctrl_data.tcsc_x_min[ii] = elm.X_min
        ctrl_data.tcsc_x_max[ii] = elm.X_max
        tcsc_mode_val = elm.get_control_mode_at(t_idx, scn_idx=scn_idx).idx()
        ctrl_data.tcsc_mode[ii] = tcsc_mode_val
        data.R[ii] = elm.R
        data.X[ii] = elm.get_X_at(t_idx, scn_idx=scn_idx)
        data.G[ii] = 0.0
        data.B[ii] = 0.0
        if elm.get_active_at(t_idx, scn_idx=scn_idx) and tcsc_mode_val == 0:
            ctrl_data.any_pf_control = True
        else:
            pass
        branch_dict[elm] = ii
        ii += 1

    # SSSC
    for elm in circuit.sssc_devices:
        update_controllable_branch(
            ii=ii, elm=elm, data=data, ctrl_data=ctrl_data, bus_data=bus_data,
            t_idx=t_idx, scn_idx=scn_idx, opf_results=opf_results,
            use_stored_guess=use_stored_guess, bus_voltage_used=bus_voltage_used,
            Sbase=sbase, control_taps_modules=control_taps_modules,
            control_taps_phase=control_taps_phase, logger=logger,
        )
        ctrl_data.is_sssc[ii] = True
        ctrl_data.sssc_vcr_max[ii] = elm.Vcr_max
        data.R[ii] = elm.R
        data.X[ii] = elm.X
        data.G[ii] = 0.0
        data.B[ii] = 0.0
        if elm.get_active_at(t_idx, scn_idx=scn_idx):
            ctrl_data.any_pf_control = True
        else:
            pass
        branch_dict[elm] = ii
        ii += 1

    # IPFC
    for elm in circuit.ipfc_devices:
        update_controllable_branch(
            ii=ii, elm=elm, data=data, ctrl_data=ctrl_data, bus_data=bus_data,
            t_idx=t_idx, scn_idx=scn_idx, opf_results=opf_results,
            use_stored_guess=use_stored_guess, bus_voltage_used=bus_voltage_used,
            Sbase=sbase, control_taps_modules=control_taps_modules,
            control_taps_phase=control_taps_phase, logger=logger,
        )
        ctrl_data.is_ipfc[ii] = True
        ctrl_data.ipfc_vcr_max[ii] = elm.Vcr_max
        ctrl_data.ipfc_control_mode[ii] = elm.control_mode.idx()
        ctrl_data.ipfc_vcr[ii] = elm.Vcr_mag * np.exp(1.0j * elm.Vcr_angle)
        ctrl_data.ipfc_is_master[ii] = elm.is_master
        ctrl_data.ipfc_master_idx[ii] = -1
        data.R[ii] = elm.R
        data.X[ii] = elm.X
        data.G[ii] = 0.0
        data.B[ii] = 0.0
        if elm.get_active_at(t_idx, scn_idx=scn_idx):
            ctrl_data.any_pf_control = True
        else:
            pass
        branch_dict[elm] = ii
        ii += 1

    for elm in circuit.ipfc_devices:
        if not elm.is_master and elm.master_ipfc is not None and elm.master_ipfc in branch_dict:
            ctrl_data.ipfc_master_idx[branch_dict[elm]] = branch_dict[elm.master_ipfc]
        else:
            pass

    # Series reactance
    for i, elm in enumerate(circuit.series_reactances):
        # generic stuff
        update_parent_branch(i=ii,
                           elm=elm,
                           data=data,
                           bus_data=bus_data,
                           bus_voltage_used=bus_voltage_used,
                           use_stored_guess=use_stored_guess,
                           t_idx=t_idx,
                           scn_idx=scn_idx)


        if apply_temperature:
            update_branch_temperature(i=ii, elm=elm, data=data, t_idx=t_idx,
                                      scn_idx=scn_idx, tolerance_mode=branch_tolerance_mode)
        else:
            pass

        # store for later
        branch_dict[elm] = ii


        ii += 1

    # Switches
    for i, elm in enumerate(circuit.switch_devices):
        # generic stuff
        update_parent_branch(i=ii,
                           elm=elm,
                           data=data,
                           bus_data=bus_data,
                           bus_voltage_used=bus_voltage_used,
                           use_stored_guess=use_stored_guess,
                           t_idx=t_idx,
                           scn_idx=scn_idx)


        # store for later
        branch_dict[elm] = ii


        ii += 1

    return branch_dict


def update_vsc_data(
        data: ConverterData,
        circuit: MultiCircuit,
        bus_dict: Dict[Bus, int],
        branch_dict: Dict[BRANCH_TYPES, int],
        bus_data: BusData,
        bus_voltage_used: BoolVec,
        t_idx: int,
        scn_idx: int,
        opf_results: VALID_OPF_RESULTS | None = None,
        use_stored_guess: bool = False,
        logger: Logger = Logger()
) -> None:
    """
    Update converter profiles for a time step.
    :param data: ConverterData
    :param circuit: MultiCircuit
    :param bus_dict: Dictionary of buses to compute the indices
    :param branch_dict: Dictionary of branches to compute the indices
    :param bus_data: BusData
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param opf_results: OptimalPowerFlowResults
    :param use_stored_guess: use the stored voltage ?
    :param logger: Logger
    :return: ConverterData
    """
    data.control1_bus_idx.fill(-1)
    data.control2_bus_idx.fill(-1)
    data.control1_branch_idx.fill(-1)
    data.control2_branch_idx.fill(-1)
    data.remote_q_branch_original_idx.fill(-1)
    bus_angle_used = np.array(bus_data.bus_types == BusMode.Slack_tpe.value).astype(bool)
    ii = 0

    # VSC
    for i, elm in enumerate(circuit.vsc_devices):
        # generic stuff
        f = int(data.F[i])
        t = int(data.T[i])

        data.active[i] = elm.get_active_at(t_idx, scn_idx=scn_idx)
        data.rates[i] = elm.get_rate_at(t_idx, scn_idx=scn_idx)
        data.contingency_rates[i] = data.rates[i] * elm.get_contingency_factor_at(t_idx, scn_idx=scn_idx)
        data.protection_rates[i] = data.rates[i] * elm.get_protection_rating_factor_at(t_idx, scn_idx=scn_idx)

        data.overload_cost[i] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)

        data.control1_int[ii] = elm.get_control1_at(t_idx, scn_idx=scn_idx).idx()
        data.control2_int[ii] = elm.get_control2_at(t_idx, scn_idx=scn_idx).idx()
        data.fault_control_int[ii] = elm.get_fault_control_at(t_idx, scn_idx=scn_idx).idx()
        data.control1_val[ii] = elm.get_control1_val_at(t_idx, scn_idx=scn_idx)
        data.control2_val[ii] = elm.get_control2_val_at(t_idx, scn_idx=scn_idx)
        data.control1_val_droop[ii] = elm.get_control1_val_droop_at(t_idx, scn_idx=scn_idx)
        data.control1_droop_val[ii] = elm.get_control1_droop_val_at(t_idx, scn_idx=scn_idx)
        data.control2_val_droop[ii] = elm.get_control2_val_droop_at(t_idx, scn_idx=scn_idx)
        data.control2_droop_val[ii] = elm.get_control2_droop_val_at(t_idx, scn_idx=scn_idx)

        control1_dev: Bus | BRANCH_TYPES | None = elm.get_control1_dev_at(t_idx, scn_idx=scn_idx)
        control2_dev: Bus | BRANCH_TYPES | None = elm.get_control2_dev_at(t_idx, scn_idx=scn_idx)

        # Keep the measured passive branch separate from the VSC's own index.
        # Resolve after OPF overrides so their deliberately local targets stay local.
        remote_q_requested: bool = False
        if (data.control1_int[ii] == ConverterControlType.Qac.idx()
                and control1_dev is not None and not isinstance(control1_dev, Bus)):
            remote_q_requested = True
            data.remote_q_branch_original_idx[ii] = branch_dict.get(control1_dev, -1)
        elif (data.control2_int[ii] == ConverterControlType.Qac.idx()
              and control2_dev is not None and not isinstance(control2_dev, Bus)):
            remote_q_requested = True
            data.remote_q_branch_original_idx[ii] = branch_dict.get(control2_dev, -1)
        else:
            data.remote_q_branch_original_idx[ii] = -1
        if remote_q_requested and data.remote_q_branch_original_idx[ii] < 0:
            raise ValueError(f"{elm.name}: remote Qac branch is not in the circuit")
        else:
            pass

        # Using DC_positive to set the controls, may need to also pass DC_negative
        set_control_dev(k=ii, f=f, t=t,
                        control_int=data.control1_int[ii],
                        control_dev=control1_dev,
                        control_val=data.control1_val[ii],
                        control_bus_idx=data.control1_bus_idx,
                        control_branch_idx=data.control1_branch_idx,
                        bus_dict=bus_dict,
                        bus_data=bus_data,
                        bus_voltage_used=bus_voltage_used,
                        bus_angle_used=bus_angle_used,
                        use_stored_guess=use_stored_guess,
                        logger=logger)

        set_control_dev(k=ii, f=f, t=t,
                        control_int=data.control2_int[ii],
                        control_dev=control2_dev,
                        control_val=data.control2_val[ii],
                        control_bus_idx=data.control2_bus_idx,
                        control_branch_idx=data.control2_branch_idx,
                        bus_dict=bus_dict,
                        bus_data=bus_data,
                        bus_voltage_used=bus_voltage_used,
                        bus_angle_used=bus_angle_used,
                        use_stored_guess=use_stored_guess,
                        logger=logger)


        ii += 1

    # LCCs follow the VSCs in the shared converter arrays.
    data.lcc_control_group.fill(-1)
    lcc_groups: dict[str, int] = dict()
    for i, elm in enumerate(circuit.lcc_devices):
        ii = len(circuit.vsc_devices) + i
        if (elm.bridges <= 0 or not np.isfinite(elm.commutation_reactance)
                or not np.isfinite(elm.commutation_resistance) or not np.isfinite(elm.transformer_ratio)
                or not np.isfinite(elm.transformer_tap) or elm.commutation_reactance <= 0.0
                or elm.commutation_resistance < 0.0 or elm.transformer_ratio <= 0.0
                or elm.transformer_tap <= 0.0):
            raise ValueError(f"LCC {elm.name}: invalid bridge or transformer parameters")
        elif (not np.isfinite(elm.tap_min) or not np.isfinite(elm.tap_max) or not np.isfinite(elm.tap_step)
              or elm.tap_min <= 0.0 or elm.tap_min > elm.tap_max or elm.tap_step < 0.0
              or not np.isfinite(elm.angle_min) or not np.isfinite(elm.angle_max)
              or elm.angle_min < 0.0 or elm.angle_min > elm.angle_max
              or not np.isfinite(elm.control_setpoint)):
            raise ValueError(f"LCC {elm.name}: invalid tap, angle or control setpoint")
        elif (not np.isfinite(elm.dc_mode_switch_voltage) or elm.dc_mode_switch_voltage < 0.0
              or not np.isfinite(elm.dc_scheduled_voltage) or elm.dc_scheduled_voltage < 0.0
              or not np.isfinite(elm.dc_participation) or elm.dc_participation < 0.0
              or not np.isfinite(elm.dc_margin) or not 0.0 <= elm.dc_margin <= 1.0
              or (elm.dc_control_group and elm.dc_scheduled_voltage <= 0.0)
              or (elm.dc_mode_switch_voltage > 0.0 and
                  (not elm.dc_control_group or elm.dc_scheduled_voltage <= 0.0))):
            raise ValueError(f"LCC {elm.name}: invalid DC mode-switch settings")
        else:
            pass

        data.active[ii] = elm.get_active_at(t_idx, scn_idx=scn_idx)
        data.rates[ii] = elm.get_rate_at(t_idx, scn_idx=scn_idx)
        data.contingency_rates[ii] = data.rates[ii] * elm.get_contingency_factor_at(t_idx, scn_idx=scn_idx)
        data.protection_rates[ii] = data.rates[ii] * elm.get_protection_rating_factor_at(t_idx, scn_idx=scn_idx)
        data.overload_cost[ii] = elm.get_Cost_at(t_idx, scn_idx=scn_idx)

        data.control1_int[ii] = 0
        data.control2_int[ii] = 0
        data.fault_control_int[ii] = 0
        data.control1_val[ii] = elm.angle_droop
        if elm.angle_droop_bus is not None:
            data.control1_bus_idx[ii] = bus_dict.get(elm.angle_droop_bus, -1)
        else:
            data.control1_bus_idx[ii] = -1
        data.control2_bus_idx[ii] = -1
        data.control1_branch_idx[ii] = -1
        data.control2_branch_idx[ii] = -1
        data.remote_q_branch_original_idx[ii] = -1

        data.lcc_mode[ii] = elm.operating_mode.idx()
        data.lcc_pole[ii] = elm.pole.idx()
        data.lcc_control[ii] = elm.lcc_control.idx()
        data.lcc_setpoint[ii] = elm.control_setpoint
        if elm.dc_control_group:
            group: int | None = lcc_groups.get(elm.dc_control_group, None)
            if group is None:
                group = len(lcc_groups)
                lcc_groups[elm.dc_control_group] = group
            else:
                pass
            data.lcc_control_group[ii] = group
        else:
            pass
        data.lcc_switch_voltage[ii] = elm.dc_mode_switch_voltage
        data.lcc_scheduled_voltage[ii] = elm.dc_scheduled_voltage
        data.lcc_participation[ii] = elm.dc_participation
        data.lcc_margin[ii] = elm.dc_margin
        data.lcc_bridges[ii] = elm.bridges
        data.lcc_resistance[ii] = elm.commutation_resistance
        data.lcc_reactance[ii] = elm.commutation_reactance
        data.lcc_ratio[ii] = elm.transformer_ratio
        data.lcc_tap[ii] = elm.transformer_tap
        data.lcc_tap_min[ii] = elm.tap_min
        data.lcc_tap_max[ii] = elm.tap_max
        data.lcc_tap_step[ii] = elm.tap_step
        data.lcc_angle_min[ii] = np.deg2rad(elm.angle_min)
        data.lcc_angle_max[ii] = np.deg2rad(elm.angle_max)


def update_hvdc_data(data: HvdcData,
                  circuit: MultiCircuit,
                  bus_data: BusData,
                  bus_voltage_used: BoolVec,
                  t_idx: int,
                  scn_idx: int,
                  opf_results: Union[OptimalPowerFlowResults, OptimalNetTransferCapacityResults, None] = None,
                  use_stored_guess: bool = False,
                  logger: Logger = Logger()) -> None:
    """Update HVDC profiles and their terminal voltage controls.

    :param data: Existing HVDC data to update.
    :param circuit: Circuit that owns the HVDC lines.
    :param bus_data: Compiled bus data updated with terminal voltage controls.
    :param bus_voltage_used: Flags for voltage guesses already assigned by controls.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param opf_results: Optional OPF results that replace HVDC active-power setpoints.
    :param use_stored_guess: Preserve stored voltage guesses instead of control setpoints.
    :param logger: Logger receiving control-voltage conflicts.
    :return: None.
    """

    # HVDC
    for i, elm in enumerate(circuit.hvdc_lines):

        # generic stuff
        f = int(data.F[i])
        t = int(data.T[i])

        data.active[i] = elm.get_active_at(t_idx, scn_idx=scn_idx)
        data.rates[i] = elm.get_rate_at(t_idx, scn_idx=scn_idx)
        data.contingency_rates[i] = data.rates[i] * elm.get_contingency_factor_at(t_idx, scn_idx=scn_idx)
        data.protection_rates[i] = data.rates[i] * elm.get_protection_rating_factor_at(t_idx, scn_idx=scn_idx)
        data.angle_droop[i] = elm.get_angle_droop_at(t_idx, scn_idx=scn_idx)

        data.Pset[i] = elm.get_Pset_at(t_idx, scn_idx=scn_idx)

        data.Vset_f[i] = elm.get_Vset_f_at(t_idx, scn_idx=scn_idx)
        data.Vset_t[i] = elm.get_Vset_t_at(t_idx, scn_idx=scn_idx)

        # hack the bus types to believe they are PV
        if data.active[i] != 0:
            set_bus_control_voltage_hvdc(i=f,
                                         j=-1,
                                         remote_control=False,
                                         bus_name=bus_data.names[f],
                                         bus_data=bus_data,
                                         bus_voltage_used=bus_voltage_used,
                                         candidate_Vm=data.Vset_f[i],
                                         use_stored_guess=use_stored_guess,
                                         logger=logger)

            set_bus_control_voltage_hvdc(i=t,
                                         j=-1,
                                         remote_control=False,
                                         bus_name=bus_data.names[t],
                                         bus_data=bus_data,
                                         bus_voltage_used=bus_voltage_used,
                                         candidate_Vm=data.Vset_t[i],
                                         use_stored_guess=use_stored_guess,
                                         logger=logger)

        data.Qmin_f[i], data.Qmax_f[i], data.Qmin_t[i], data.Qmax_t[i] = elm.get_q_limits(P=data.Pset[i])


def update_fluid_node_data(data: FluidNodeData,
                        circuit: MultiCircuit,
                        t_idx: int,
                        scn_idx: int,
                        logger: Logger = Logger()) -> Dict[str, int]:
    """Update fluid node profiles and return their numerical indices by idtag.

    :param data: Existing fluid-node data to update.
    :param circuit: Circuit that owns the fluid nodes.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving invalid fluid-level-bound diagnostics.
    :return: Mapping from fluid-node idtag to row index.
    """
    plant_dict: Dict[str, int] = dict()

    for k, elm in enumerate(circuit.get_fluid_nodes()):
        plant_dict[elm.idtag] = k


        data.inflow[k] = elm.get_inflow_at(t_idx, scn_idx=scn_idx)
        data.loss_factor[k] = elm.get_loss_factor_at(t_idx, scn_idx=scn_idx)
        data.spillage_cost[k] = elm.get_spillage_cost_at(t_idx, scn_idx=scn_idx)
        min_soc, max_soc = normalize_upper_bound(
            lower=elm.get_min_soc_at(t_idx, scn_idx=scn_idx),
            upper=elm.get_max_soc_at(t_idx, scn_idx=scn_idx),
            logger=logger,
            device_name=elm.name,
            device_class=str(elm.device_type.value),
            lower_name="min_soc",
            upper_name="max_soc",
        )
        data.max_soc[k] = max_soc
        data.min_soc[k] = min_soc

    return plant_dict


def update_fluid_turbine_data(data: FluidTurbineData,
                           circuit: MultiCircuit,
                           plant_dict: Dict[str, int],
                           gen_dict: Dict[str, int],
                           t_idx: int,
                           scn_idx: int,
                           logger: Logger = Logger()) -> FluidTurbineData:
    """Update valid fluid turbine profiles.

    :param data: Existing fluid-turbine data to update.
    :param circuit: Circuit that owns the fluid turbines.
    :param plant_dict: Mapping from fluid-node idtag to row index.
    :param gen_dict: Mapping from generator idtag to row index.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving invalid plant or generator links.
    :return: Populated data containing only valid turbines.
    """
    k: int = 0

    for elm in circuit.get_fluid_turbines():
        plant_idx, gen_idx = get_valid_fluid_injection_indices(elm=elm,
                                                               plant_dict=plant_dict,
                                                               gen_dict=gen_dict,
                                                               logger=logger)

        if plant_idx is not None and gen_idx is not None:

            data.efficiency[k] = elm.get_efficiency_at(t_idx, scn_idx=scn_idx)
            data.max_flow_rate[k] = elm.get_max_flow_rate_at(t_idx, scn_idx=scn_idx)

            k += 1
        else:
            pass


    return data


def update_fluid_pump_data(data: FluidPumpData,
                        circuit: MultiCircuit,
                        plant_dict: Dict[str, int],
                        gen_dict: Dict[str, int],
                        t_idx: int,
                        scn_idx: int,
                        logger: Logger = Logger()) -> FluidPumpData:
    """Update valid fluid pump profiles.

    :param data: Existing fluid-pump data to update.
    :param circuit: Circuit that owns the fluid pumps.
    :param plant_dict: Mapping from fluid-node idtag to row index.
    :param gen_dict: Mapping from generator idtag to row index.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving invalid plant or generator links.
    :return: Populated data containing only valid pumps.
    """

    k: int = 0

    for elm in circuit.get_fluid_pumps():
        plant_idx, gen_idx = get_valid_fluid_injection_indices(elm=elm,
                                                               plant_dict=plant_dict,
                                                               gen_dict=gen_dict,
                                                               logger=logger)

        if plant_idx is not None and gen_idx is not None:

            data.efficiency[k] = elm.get_efficiency_at(t_idx, scn_idx=scn_idx)
            data.max_flow_rate[k] = elm.get_max_flow_rate_at(t_idx, scn_idx=scn_idx)

            k += 1
        else:
            pass


    return data


def update_fluid_p2x_data(data: FluidP2XData,
                       circuit: MultiCircuit,
                       plant_dict: Dict[str, int],
                       gen_dict: Dict[str, int],
                       t_idx: int,
                       scn_idx: int,
                       logger: Logger = Logger()) -> FluidP2XData:
    """Update valid power-to-X profiles.

    :param data: Existing fluid power-to-X data to update.
    :param circuit: Circuit that owns the power-to-X devices.
    :param plant_dict: Mapping from fluid-node idtag to row index.
    :param gen_dict: Mapping from generator idtag to row index.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving invalid plant or generator links.
    :return: Populated data containing only valid power-to-X devices.
    """

    k: int = 0

    for elm in circuit.get_fluid_p2xs():
        plant_idx, gen_idx = get_valid_fluid_injection_indices(elm=elm,
                                                               plant_dict=plant_dict,
                                                               gen_dict=gen_dict,
                                                               logger=logger)

        if plant_idx is not None and gen_idx is not None:

            data.efficiency[k] = elm.get_efficiency_at(t_idx, scn_idx=scn_idx)
            data.max_flow_rate[k] = elm.get_max_flow_rate_at(t_idx, scn_idx=scn_idx)

            k += 1
        else:
            pass


    return data


def update_fluid_path_data(data: FluidPathData,
                        circuit: MultiCircuit,
                        t_idx: int,
                        scn_idx: int,
                        logger: Logger = Logger()) -> FluidPathData:
    """Update fluid path profiles and flow bounds.

    :param data: Existing fluid-path data to update.
    :param circuit: Circuit that owns the fluid paths.
    :param t_idx: Time-series index.
    :param scn_idx: Scenario index used for profiled properties.
    :param logger: Logger receiving invalid flow-bound diagnostics.
    :return: Populated fluid-path data.
    """

    for k, elm in enumerate(circuit.get_fluid_paths()):

        min_flow, max_flow = normalize_upper_bound(
            lower=elm.get_min_flow_at(t_idx, scn_idx=scn_idx),
            upper=elm.get_max_flow_at(t_idx, scn_idx=scn_idx),
            logger=logger,
            device_name=elm.name,
            device_class=str(elm.device_type.value),
            lower_name="min_flow",
            upper_name="max_flow",
        )
        data.min_flow[k] = min_flow
        data.max_flow[k] = max_flow
        data.loss_factor[k] = elm.get_loss_factor_at(t_idx, scn_idx=scn_idx)

    return data


def validate_fluid_injections(devices: Sequence[FluidInjectionTemplate],
                              data: FluidTurbineData,
                              plant_dict: Dict[str, int],
                              gen_dict: Dict[str, int]) -> None:
    """Check the valid fluid injection rows still have the compiled links.

    :param devices: Source fluid injection devices in compilation order.
    :param data: Compiled rows, excluding devices with invalid links.
    :param plant_dict: Current fluid node indices by idtag.
    :param gen_dict: Current generator indices by idtag.
    :return: None.
    """
    k: int = 0
    for elm in devices:
        plant_idx: int = plant_dict.get(elm.plant.idtag, None) if elm.plant is not None else None
        gen_idx: int | None = gen_dict.get(elm.generator.idtag, None) if elm.generator is not None else None
        if plant_idx is not None and gen_idx is not None:
            if (k >= data.nelm or data.idtag[k] != elm.idtag
                    or data.plant_idx[k] != plant_idx or data.generator_idx[k] != gen_idx):
                raise ValueError("A fluid injection or its connection changed since compilation")
            else:
                k += 1
        else:
            pass
    if k != data.nelm:
        raise ValueError("A fluid injection or its connection changed since compilation")
    else:
        pass


def update_numerical_circuit_at(nc: NumericalCircuit,
                                circuit: MultiCircuit,
                                t_idx: int,
                                scn_idx: int = 0,
                                apply_temperature: bool = False,
                                branch_tolerance_mode: BranchImpedanceMode = BranchImpedanceMode.Specified,
                                opf_results: VALID_OPF_RESULTS | None = None,
                                use_stored_guess: bool = False,
                                control_taps_modules: bool = True,
                                control_taps_phase: bool = True,
                                control_remote_voltage: bool = True,
                                fill_three_phase: bool = False,
                                investments_modifiers: InvestmentsModifiers | None = None,
                                logger: Logger = Logger()) -> None:
    """Refresh profile-dependent values in an existing numerical circuit.

    The source circuit must retain the device order and connectivity used at
    compilation, and static parameters used in profile-derived calculations
    must remain unchanged. Pass the same relevant compilation options as for
    the original circuit. Topology-reduced circuits cannot be updated.

    :param nc: NumericalCircuit to be updated in place.
    :param circuit: Source MultiCircuit with profiles.
    :param t_idx: Required time-series index.
    :param scn_idx: Scenario index.
    :param apply_temperature: Update branch resistance from temperature profiles.
    :param branch_tolerance_mode: Impedance tolerance used in the initial compilation.
    :param opf_results:(optional) OptimalPowerFlowResults instance
    :param use_stored_guess: use the storage voltage guess?
    :param control_taps_modules: control taps modules?
    :param control_taps_phase: control taps phase?
    :param control_remote_voltage: control remote voltage?
    :param fill_three_phase: Populate three-phase device and coupling data.
    :param logger: Logger instance
    :return: None.
    """

    if t_idx is None:
        raise ValueError("A time index is required for a profile-only update")
    else:
        pass
    if circuit.time_profile is None or t_idx < 0 or t_idx >= len(circuit.time_profile):
        raise ValueError("The time index is outside the circuit's profiles")
    elif scn_idx < 0 or scn_idx >= circuit.get_scenarios_number():
        raise ValueError("The scenario index is outside the circuit's profiles")
    elif nc.topology_performed:
        raise ValueError("A topology-reduced numerical circuit cannot be updated")
    elif fill_three_phase != (nc.load_data.fixed_voltage is not None):
        raise ValueError("The three-phase option must match the original compilation")
    elif (nc.nbus != circuit.get_bus_number()
          or nc.nbr != circuit.get_branch_number(add_vsc=False, add_hvdc=False, add_switch=True)
          or nc.nload != circuit.get_load_like_device_number()
          or nc.ngen != circuit.get_generators_number()
          or nc.nbatt != circuit.get_batteries_number()
          or nc.nshunt != circuit.get_shunt_like_device_number()
          or nc.converter_data.nelm != circuit.get_converter_number()
          or nc.nhvdc != circuit.get_hvdc_number()
          or nc.nfluidnode != circuit.get_fluid_nodes_number()
          or nc.nfluidpath != circuit.get_fluid_paths_number()):
        raise ValueError("The circuit's device counts changed since compilation")
    else:
        pass

    bus_voltage_used = np.zeros(circuit.get_bus_number(), dtype=bool)

    bus_dict: Dict[Bus, int] | None = nc.bus_dict
    if bus_dict is None:
        raise ValueError("The numerical circuit has no bus mapping for remote controls")
    else:
        pass

    for i, bus in enumerate(circuit.buses):
        if nc.bus_data.idtag[i] != bus.idtag:
            raise ValueError("The circuit's bus order changed since compilation")
        else:
            pass

    # Updating assumes the same devices and connections used by the original compilation.
    for i, elm in enumerate(circuit.get_load_like_devices_iter()):
        if elm.bus is None:
            if nc.load_data.bus_idx[i] != -1:
                raise ValueError("A load connection changed since compilation")
            else:
                pass
        elif nc.load_data.idtag[i] != elm.idtag or not (0 <= nc.load_data.bus_idx[i] < nc.nbus and circuit.buses[nc.load_data.bus_idx[i]] is elm.bus):
            raise ValueError("A load or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.get_generators()):
        if elm.bus is None:
            if nc.generator_data.bus_idx[i] != -1:
                raise ValueError("A generator connection changed since compilation")
            else:
                pass
        elif nc.generator_data.idtag[i] != elm.idtag or not (0 <= nc.generator_data.bus_idx[i] < nc.nbus and circuit.buses[nc.generator_data.bus_idx[i]] is elm.bus):
            raise ValueError("A generator or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.get_batteries()):
        if elm.bus is None:
            if nc.battery_data.bus_idx[i] != -1:
                raise ValueError("A battery connection changed since compilation")
            else:
                pass
        elif nc.battery_data.idtag[i] != elm.idtag or not (0 <= nc.battery_data.bus_idx[i] < nc.nbus and circuit.buses[nc.battery_data.bus_idx[i]] is elm.bus):
            raise ValueError("A battery or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.get_shunt_like_devices()):
        if elm.bus is None:
            if nc.shunt_data.bus_idx[i] != -1:
                raise ValueError("A shunt connection changed since compilation")
            else:
                pass
        elif nc.shunt_data.idtag[i] != elm.idtag or not (0 <= nc.shunt_data.bus_idx[i] < nc.nbus and circuit.buses[nc.shunt_data.bus_idx[i]] is elm.bus):
            raise ValueError("A shunt or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.get_branches_iter(add_vsc=False, add_hvdc=False, add_switch=True)):
        if (nc.passive_branch_data.idtag[i] != elm.idtag
                or not (0 <= nc.passive_branch_data.F[i] < nc.nbus and circuit.buses[nc.passive_branch_data.F[i]] is elm.bus_from)
                or not (0 <= nc.passive_branch_data.T[i] < nc.nbus and circuit.buses[nc.passive_branch_data.T[i]] is elm.bus_to)):
            raise ValueError("A branch or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.vsc_devices):
        if (nc.converter_data.idtag[i] != elm.idtag
                or not (0 <= nc.converter_data.F[i] < nc.nbus and circuit.buses[nc.converter_data.F[i]] is elm.bus_from)
                or not (0 <= nc.converter_data.T[i] < nc.nbus and circuit.buses[nc.converter_data.T[i]] is elm.bus_to)
                or (elm.bus_dc_n is None and nc.converter_data.F_dcn[i] != -1)
                or (elm.bus_dc_n is not None and not (0 <= nc.converter_data.F_dcn[i] < nc.nbus
                    and circuit.buses[nc.converter_data.F_dcn[i]] is elm.bus_dc_n))):
            raise ValueError("A converter or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.lcc_devices):
        ii: int = len(circuit.vsc_devices) + i
        if (nc.converter_data.idtag[ii] != elm.idtag
                or not (0 <= nc.converter_data.F[ii] < nc.nbus and circuit.buses[nc.converter_data.F[ii]] is elm.bus_from)
                or not (0 <= nc.converter_data.T[ii] < nc.nbus and circuit.buses[nc.converter_data.T[ii]] is elm.bus_to)
                or (elm.bus_dc_n is None and nc.converter_data.F_dcn[ii] != -1)
                or (elm.bus_dc_n is not None and not (0 <= nc.converter_data.F_dcn[ii] < nc.nbus
                    and circuit.buses[nc.converter_data.F_dcn[ii]] is elm.bus_dc_n))):
            raise ValueError("An LCC converter or its connection changed since compilation")
        else:
            pass
    for i, elm in enumerate(circuit.hvdc_lines):
        if (nc.hvdc_data.idtag[i] != elm.idtag
                or not (0 <= nc.hvdc_data.F[i] < nc.nbus and circuit.buses[nc.hvdc_data.F[i]] is elm.bus_from)
                or not (0 <= nc.hvdc_data.T[i] < nc.nbus and circuit.buses[nc.hvdc_data.T[i]] is elm.bus_to)):
            raise ValueError("An HVDC line or its connection changed since compilation")
        else:
            pass

    plant_indices: Dict[str, int] = dict()
    generator_indices: Dict[str, int] = dict()
    for i, elm in enumerate(circuit.get_generators()):
        generator_indices[elm.idtag] = i
    for i, elm in enumerate(circuit.get_fluid_nodes()):
        if nc.fluid_node_data.idtag[i] != elm.idtag:
            raise ValueError("A fluid node changed since compilation")
        else:
            plant_indices[elm.idtag] = i
    for i, elm in enumerate(circuit.get_fluid_paths()):
        if (elm.source is None or elm.target is None
                or nc.fluid_path_data.idtag[i] != elm.idtag
                or nc.fluid_path_data.source_idx[i] != plant_indices.get(elm.source.idtag, None)
                or nc.fluid_path_data.target_idx[i] != plant_indices.get(elm.target.idtag, None)):
            raise ValueError("A fluid path or its connection changed since compilation")
        else:
            pass
    if len(circuit.fluid_nodes) > 0:
        validate_fluid_injections(circuit.get_fluid_turbines(), nc.fluid_turbine_data,
                                  plant_indices, generator_indices)
        validate_fluid_injections(circuit.get_fluid_pumps(), nc.fluid_pump_data,
                                  plant_indices, generator_indices)
        validate_fluid_injections(circuit.get_fluid_p2xs(), nc.fluid_p2x_data,
                                  plant_indices, generator_indices)
    else:
        pass


    # These totals depend on device profiles and are accumulated by the update functions.
    nc.bus_data.srap_available_power.fill(0.0)
    nc.bus_data.q_shared_total.fill(0.0)
    nc.bus_data.q_fixed.fill(0.0)
    nc.bus_data.ii_fixed.fill(0.0)
    nc.bus_data.b_fixed.fill(0.0)
    nc.active_branch_data.any_pf_control = False
    nc.active_branch_data.tap_phase_control_mode.fill(0)
    nc.active_branch_data.tap_module_control_mode.fill(0)

    update_bus_data(
        bus_data=nc.bus_data,  # filled here
        circuit=circuit,
        t_idx=t_idx,
        scn_idx=scn_idx,
        use_stored_guess=use_stored_guess,
    )

    if np.any(nc.shunt_data.active & (nc.shunt_data.is_statcom | nc.shunt_data.is_svc | nc.shunt_data.is_synchronous_compensator)):
        nc.active_branch_data.any_pf_control = True
    else:
        pass

    gen_dict = update_generator_data(
        data=nc.generator_data,  # filled here
        circuit=circuit,
        bus_dict=bus_dict,
        bus_data=nc.bus_data,
        t_idx=t_idx,
        scn_idx=scn_idx,
        bus_voltage_used=bus_voltage_used,
        logger=logger,
        opf_results=opf_results,
        control_remote_voltage=control_remote_voltage,
        use_stored_guess=use_stored_guess,
        fill_three_phase=fill_three_phase
    )

    update_battery_data(
        data=nc.battery_data,  # filled here
        circuit=circuit,
        bus_dict=bus_dict,
        bus_data=nc.bus_data,
        t_idx=t_idx,
        scn_idx=scn_idx,
        bus_voltage_used=bus_voltage_used,
        logger=logger,
        opf_results=opf_results,
        control_remote_voltage=control_remote_voltage,
        fill_three_phase=fill_three_phase
    )

    update_shunt_data(
        data=nc.shunt_data,  # filled here
        circuit=circuit,
        bus_dict=bus_dict,
        bus_voltage_used=bus_voltage_used,
        bus_data=nc.bus_data,
        t_idx=t_idx,
        scn_idx=scn_idx,
        logger=logger,
        use_stored_guess=use_stored_guess,
        control_remote_voltage=control_remote_voltage,
        fill_three_phase=fill_three_phase
    )

    update_load_data(
        data=nc.load_data,
        circuit=circuit,
        sbase=nc.Sbase,
        bus_voltage_used=bus_voltage_used,
        bus_data=nc.bus_data,
        t_idx=t_idx,
        scn_idx=scn_idx,
        logger=logger,
        use_stored_guess=use_stored_guess,
        opf_results=opf_results,
        fill_three_phase=fill_three_phase
    )

    branch_dict = update_branch_data(
        data=nc.passive_branch_data,
        ctrl_data=nc.active_branch_data,
        circuit=circuit,
        t_idx=t_idx,
        scn_idx=scn_idx,
        bus_data=nc.bus_data,
        bus_voltage_used=bus_voltage_used,
        sbase=nc.Sbase,
        apply_temperature=apply_temperature,
        branch_tolerance_mode=branch_tolerance_mode,
        opf_results=opf_results,
        use_stored_guess=use_stored_guess,
        control_taps_modules=control_taps_modules,
        control_taps_phase=control_taps_phase,
        logger=logger
    )

    update_vsc_data(
        data=nc.converter_data,
        circuit=circuit,
        t_idx=t_idx,
        scn_idx=scn_idx,
        bus_dict=bus_dict,
        branch_dict=branch_dict,
        bus_data=nc.bus_data,
        bus_voltage_used=bus_voltage_used,
        opf_results=opf_results,
        use_stored_guess=use_stored_guess,
        logger=logger,
    )

    update_hvdc_data(
        data=nc.hvdc_data,
        circuit=circuit,
        t_idx=t_idx,
        scn_idx=scn_idx,
        bus_data=nc.bus_data,
        bus_voltage_used=bus_voltage_used,
        opf_results=opf_results,
        use_stored_guess=use_stored_guess,
        logger=logger
    )

    if not fill_three_phase and not use_stored_guess:
        initialize_bus_angles_from_branch_shifts(
            nc.bus_data, nc.passive_branch_data, nc.active_branch_data, nc.converter_data)

    if len(circuit.fluid_nodes) > 0:
        plant_dict = update_fluid_node_data(
            data=nc.fluid_node_data,
            circuit=circuit,
            t_idx=t_idx,
            scn_idx=scn_idx,
            logger=logger,
        )

        update_fluid_turbine_data(
            data=nc.fluid_turbine_data,
            circuit=circuit,
            plant_dict=plant_dict,
            gen_dict=gen_dict,
            t_idx=t_idx,
            scn_idx=scn_idx,
            logger=logger,
        )
        update_fluid_pump_data(
            data=nc.fluid_pump_data,
            circuit=circuit,
            plant_dict=plant_dict,
            gen_dict=gen_dict,
            t_idx=t_idx,
            scn_idx=scn_idx,
            logger=logger,
        )
        update_fluid_p2x_data(
            data=nc.fluid_p2x_data,
            circuit=circuit,
            plant_dict=plant_dict,
            gen_dict=gen_dict,
            t_idx=t_idx,
            scn_idx=scn_idx,
            logger=logger,
        )
        update_fluid_path_data(
            data=nc.fluid_path_data,
            circuit=circuit,
            t_idx=t_idx,
            scn_idx=scn_idx,
            logger=logger,
        )

    if opf_results is not None:
        apply_opf_results_to_nc(opf_results=opf_results, nc=nc, t_idx=t_idx)
    else:
        pass

    if investments_modifiers is not None:
        investments_modifiers.apply_to_nc(nc=nc, t_idx=t_idx)
    else:
        pass

    nc.t_idx = t_idx

    if nc.active_branch_data.any_pf_control is False:
        if nc.converter_data.nelm > 0:
            nc.active_branch_data.any_pf_control = True
