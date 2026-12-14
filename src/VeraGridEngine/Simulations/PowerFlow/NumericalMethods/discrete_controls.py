# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import numpy as np
import numba as nb
from typing import List, Optional, Tuple, Union
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Topology.admittance_matrices import AdmittanceMatrices, AdmittanceMatricesFast
from VeraGridEngine.enumerations import BusMode, ShuntControlMode, GeneratorControlMode
from VeraGridEngine.basic_structures import Vec, IntVec, CxVec, BoolVec
from VeraGridEngine.Simulations.PowerFlow.NumericalMethods.common_functions import generator_qv_droop


def get_q_increment(V1, V2, k):
    """
    Logistic function to get the Q increment gain using the difference
    between the current voltage (V1) and the target voltage (V2).

    The gain varies between 0 (at V1 = V2) and inf (at V2 - V1 = inf).

    The default steepness factor k was set through trial an error. Other values may
    be specified as a :ref:`PowerFlowOptions<pf_options>`.

    Arguments:

        **V1** (float): Current voltage

        **V2** (float): Target voltage

        **k** (float, 30): Steepness factor

    Returns:

        Q increment gain
    """

    return 2 * (1 / (1 + np.exp(-k * np.abs(V2 - V1))) - 0.5)


def control_q_direct(V, Vm, Vset, Q, Qmax, Qmin, types, original_types, verbose=False):
    """
    Change the buses type in order to control the generators reactive power.
    :param V: Array of complex voltages
    :param Vm: Array of voltage modules (for speed)
    :param Vset: array of voltage Set points
    :param Q: Array of reactive power values per bus
    :param Qmax: Array of Qmax per bus
    :param Qmin: Array of Qmin per bus
    :param types: Array of bus types
    :param original_types: Array of original bus types
    :param verbose: More info?
    :return:
            **Vnew** (list): New voltage values

            **Qnew** (list): New reactive power values

            **types_new** (list): Modified types array

            **any_control_issue** (bool): Was there any control issue?
    """

    """
    Logic:

    ON PV-PQ BUS TYPE SWITCHING LOGIC IN POWER FLOW COMPUTATION
    Jinquan Zhao

    1) Bus i is a PQ bus in the previous iteration and its
       reactive power was fixed at its lower limit:

        If its voltage magnitude Vi ≥ Viset, then

            it is still a PQ bus at current iteration and set Qi = Qimin .

            If Vi < Viset , then

                compare Qi with the upper and lower limits.

                If Qi ≥ Qimax , then
                    it is still a PQ bus but set Qi = Qimax .
                If Qi ≤ Qimin , then
                    it is still a PQ bus and set Qi = Qimin .
                If Qimin < Qi < Qi max , then
                    it is switched to PV bus, set Vinew = Viset.

    2) Bus i is a PQ bus in the previous iteration and
       its reactive power was fixed at its upper limit:

        If its voltage magnitude Vi ≤ Viset , then:
            bus i still a PQ bus and set Q i = Q i max.

            If Vi > Viset , then

                Compare between Qi and its upper/lower limits

                If Qi ≥ Qimax , then
                    it is still a PQ bus and set Q i = Qimax .
                If Qi ≤ Qimin , then
                    it is still a PQ bus but let Qi = Qimin in current iteration.
                If Qimin < Qi < Qimax , then
                    it is switched to PV bus and set Vinew = Viset

    3) Bus i is a PV bus in the previous iteration.

        Compare Q i with its upper and lower limits.

        If Qi ≥ Qimax , then
            it is switched to PQ and set Qi = Qimax .
        If Qi ≤ Qimin , then
            it is switched to PQ and set Qi = Qimin .
        If Qi min < Qi < Qimax , then
            it is still a PV bus.
    """

    if verbose:
        print('Q control logic (fast)')

    n = len(V)
    Qnew = Q.copy()
    Vnew = V.copy()
    types_new = types.copy()
    any_control_issue = False

    for i in range(n):

        if types[i] == BusMode.Slack_tpe.value:
            pass

        elif types[i] == BusMode.PQ_tpe.value and original_types[i] == BusMode.PV_tpe.value:

            if Vm[i] != Vset[i]:

                if Q[i] >= Qmax[i]:  # it is still a PQ bus but set Q = Qmax .
                    Qnew[i] = Qmax[i]

                elif Q[i] <= Qmin[i]:  # it is still a PQ bus and set Q = Qmin .
                    Qnew[i] = Qmin[i]

                else:  # switch back to PV, set Vnew = Vset.

                    types_new[i] = BusMode.PV_tpe.value
                    Vnew[i] = complex(Vset[i], 0)

                    if verbose:
                        print('Bus', i, 'switched back to PV')

                any_control_issue = True

            else:
                pass  # The voltages are equal

        elif types[i] == BusMode.PV_tpe.value:

            if Q[i] >= Qmax[i]:  # it is switched to PQ and set Q = Qmax .

                types_new[i] = BusMode.PQ_tpe.value
                Qnew[i] = Qmax[i]
                any_control_issue = True

                if verbose:
                    print('Bus', i, 'switched to PQ: Q', Q[i], ' Qmax:', Qmax[i])

            elif Q[i] <= Qmin[i]:  # it is switched to PQ and set Q = Qmin .

                types_new[i] = BusMode.PQ_tpe.value
                Qnew[i] = Qmin[i]
                any_control_issue = True

                if verbose:
                    print('Bus', i, 'switched to PQ: Q', Q[i], ' Qmin:', Qmin[i])

            else:  # it is still a PV bus.
                pass

        else:
            pass

    return Vnew, Qnew, types_new, any_control_issue


@nb.jit(cache=True)
def control_discrete_shunts(Vm: Vec,
                            shunt_discrete_ctrl_idx: IntVec,
                            shunt_discrete_bus_idx: IntVec,
                            shunt_discrete_vmax: Vec,
                            shunt_discrete_vmin: Vec,
                            shunt_step: IntVec,
                            shunt_g_steps: np.ndarray,
                            shunt_b_steps: np.ndarray,
                            shunt_n_steps: IntVec,
                            sbase: float):
    """
    Control discrete shunts within the numerical method.
    The sparse Ybus diagonal update is returned to the caller and applied outside numba.
    :param Vm: Voltage module array.
    :param shunt_discrete_ctrl_idx: Array of controlled shunt indices in the full shunt arrays.
    :param shunt_discrete_bus_idx: Array of bus indices for the controlled shunts.
    :param shunt_discrete_vmax: Array of upper voltage bounds for the controlled shunts.
    :param shunt_discrete_vmin: Array of lower voltage bounds for the controlled shunts.
    :param shunt_step: Array of current shunt steps in the full shunt arrays (changed inside).
    :param shunt_g_steps: Packed cumulative G steps for the controlled shunts.
    :param shunt_b_steps: Packed cumulative B steps for the controlled shunts.
    :param shunt_n_steps: Number of valid steps for each controlled shunt.
    :param sbase: Base power.
    :return: changed bus indices, Ybus diagonal increments, number of changed shunts.
    """
    n_ctrl = len(shunt_discrete_ctrl_idx)
    changed_bus_idx = np.empty(n_ctrl, dtype=np.int64)
    changed_delta_y = np.empty(n_ctrl, dtype=np.complex128)
    n_changed = 0

    for ctrl_k, sh_i in enumerate(shunt_discrete_ctrl_idx):
        bus_i = shunt_discrete_bus_idx[ctrl_k]
        step_i = shunt_step[sh_i]

        if Vm[bus_i] > shunt_discrete_vmax[ctrl_k]:
            # decrease B
            if step_i > 0:
                prev_g = shunt_g_steps[ctrl_k, step_i] / sbase
                prev_b = shunt_b_steps[ctrl_k, step_i] / sbase
                step_i -= 1
                shunt_step[sh_i] = step_i
                g = prev_g - shunt_g_steps[ctrl_k, step_i] / sbase
                b = prev_b - shunt_b_steps[ctrl_k, step_i] / sbase
                changed_bus_idx[n_changed] = bus_i
                changed_delta_y[n_changed] = np.complex128(complex(g, b) - complex(prev_g, prev_b))
                n_changed += 1

        elif Vm[bus_i] < shunt_discrete_vmin[ctrl_k]:
            # increase B
            if step_i < (shunt_n_steps[ctrl_k] - 1):
                prev_g = shunt_g_steps[ctrl_k, step_i] / sbase
                prev_b = shunt_b_steps[ctrl_k, step_i] / sbase
                step_i += 1
                shunt_step[sh_i] = step_i
                g = prev_g + shunt_g_steps[ctrl_k, step_i] / sbase
                b = prev_b + shunt_b_steps[ctrl_k, step_i] / sbase
                changed_bus_idx[n_changed] = bus_i
                changed_delta_y[n_changed] = np.complex128(complex(g, b) - complex(prev_g, prev_b))
                n_changed += 1

        else:
            # within boundaries
            pass

    return changed_bus_idx, changed_delta_y, n_changed


def get_reactive_power_control_contributions(
        nc: NumericalCircuit, voltage: Vec | CxVec, current_injection: CxVec,
        admittance_injection: CxVec, additional_reactive_injection: Vec,
) -> Tuple[Vec, Vec]:
    """Separate injections that must survive a voltage controller's Q limit.

    :param nc: Numerical circuit on the solver's current electrical topology.
    :param voltage: Voltage magnitudes or phasors used by the owning injection law, in per unit.
    :param current_injection: Specified current injections in per unit.
    :param admittance_injection: Specified admittance injections in per unit.
    :param additional_reactive_injection: Other voltage-dependent Q, such as droop, in per unit.
    :return: Constant-power Q and separately evaluated voltage-dependent Q, in per unit.
    """
    # Compilation owns load-like and non-controlling source accounting.
    # Topology reduction gathers these contributions before island slicing.
    fixed_q: Vec = nc.bus_data.q_fixed.copy() / nc.Sbase
    # ZIP and droop terms remain separate runtime injections. They affect the
    # required controller output but must not be copied into the constant S0.
    voltage_q: Vec = (voltage * np.conj(current_injection)
                      + voltage * np.conj(admittance_injection * voltage)).imag
    voltage_q += additional_reactive_injection
    return fixed_q, voltage_q


@nb.jit(cache=True)
def control_q_for_generalized_method(
        Scalc: CxVec, S0: CxVec, pv: IntVec, i_u_vm: IntVec, i_k_q: IntVec,
        Qmin: Vec, Qmax: Vec, Qfixed: Vec, Qvoltage: Vec, voltage_control_bus: IntVec,
) -> Tuple[List[int], IntVec, IntVec]:
    """Limit controlling equipment Q while retaining other node injections.

    :param Scalc: Calculated net complex power per bus in per unit.
    :param S0: Constant-power injections, updated in place on saturation.
    :param pv: Voltage-controlled buses eligible for a PV-to-PQ transition.
    :param i_u_vm: Buses with unknown voltage magnitude.
    :param i_k_q: Buses with a reactive-power equation.
    :param Qmin: Aggregate lower controlling-equipment limits in per unit.
    :param Qmax: Aggregate upper controlling-equipment limits in per unit.
    :param Qfixed: Constant non-controlling Q injections in per unit.
    :param Qvoltage: Non-controlling voltage-dependent Q injections in per unit.
    :param voltage_control_bus: Voltage target bus owned by each equipment connection bus.
    :return: Changed bus indices and updated voltage/Q equation indices.
    """
    changed: List[int] = list()
    index: int
    for index in pv:
        # Compare equipment output with equipment limits. Net bus Q also
        # contains load, fixed-source and voltage-dependent contributions.
        required_q: float = Scalc[index].imag - Qfixed[index] - Qvoltage[index]
        if required_q > Qmax[index]:
            S0[index] = complex(S0[index].real, Qmax[index] + Qfixed[index])
            changed.append(index)
        elif required_q < Qmin[index]:
            S0[index] = complex(S0[index].real, Qmin[index] + Qfixed[index])
            changed.append(index)
        else:
            pass

    if len(changed) > 0:
        # Add the new Q equations and released voltage magnitudes explicitly.
        # Several converted sources may share a target, which is added once.
        new_q_indices: List[int] = list()
        new_voltage_indices: List[int] = list()
        target: int
        for index in changed:
            if index not in i_k_q:
                new_q_indices.append(index)
            else:
                pass
            target = voltage_control_bus[index]
            # A shared target remains regulated while another source still has free Q.
            has_remaining_source: bool = False
            other: int
            for other in pv:
                if other not in changed and voltage_control_bus[other] == target:
                    has_remaining_source = True
                else:
                    pass
            if (not has_remaining_source and target not in i_u_vm
                    and target not in new_voltage_indices):
                new_voltage_indices.append(target)
            else:
                pass
        i_k_q = np.concatenate((i_k_q, np.array(new_q_indices, dtype=np.int64)))
        i_u_vm = np.concatenate((i_u_vm, np.array(new_voltage_indices, dtype=np.int64)))
        i_k_q.sort()
        i_u_vm.sort()
    else:
        pass
    return changed, i_u_vm, i_k_q


@nb.jit(cache=True)
def control_q_inside_method(
        Scalc: CxVec, S0: CxVec, pv: IntVec, pq: IntVec, pqv: IntVec, p: IntVec,
        Qmin: Vec, Qmax: Vec, Qfixed: Vec, Qvoltage: Vec, voltage_control_bus: IntVec,
) -> Tuple[List[int], IntVec, IntVec, IntVec, IntVec]:
    """Apply the shared Q-limit transition to conventional bus-type arrays.

    :param Scalc: Calculated net bus powers in per unit.
    :param S0: Constant-power injections updated in place.
    :param pv: Voltage-controlled bus indices.
    :param pq: Fixed-P/Q bus indices.
    :param pqv: Fixed-P/Q/voltage bus indices retained by the formulation.
    :param p: Fixed-active-power bus indices retained by the formulation.
    :param Qmin: Lower controlling-equipment Q limits in per unit.
    :param Qmax: Upper controlling-equipment Q limits in per unit.
    :param Qfixed: Constant non-controlling Q injections in per unit.
    :param Qvoltage: Non-controlling voltage-dependent Q injections in per unit.
    :param voltage_control_bus: Voltage target bus owned by each equipment connection bus.
    :return: Changed bus indices and updated conventional bus-type arrays.
    """
    changed: List[int]
    unused_voltage_indices: IntVec
    unused_reactive_indices: IntVec
    candidates: IntVec = np.concatenate((pv, p))
    candidates.sort()
    changed, unused_voltage_indices, unused_reactive_indices = control_q_for_generalized_method(
        Scalc, S0, candidates, pq, pq, Qmin, Qmax, Qfixed, Qvoltage, voltage_control_bus)
    if len(changed) > 0:
        # Track positions in each old bus-type array, as in the original
        # PV-to-PQ implementation, then delete those positions in one step.
        pv_positions: List[int] = list()
        p_positions: List[int] = list()
        pqv_positions: List[int] = list()
        released_targets: List[int] = list()
        new_pq_indices: List[int] = list()
        position: int
        index: int
        target: int
        for position, index in enumerate(pv):
            if index in changed:
                pv_positions.append(position)
            else:
                pass
        for position, index in enumerate(p):
            if index in changed:
                p_positions.append(position)
                target = voltage_control_bus[index]
                if target not in released_targets:
                    released_targets.append(target)
                else:
                    pass
            else:
                pass
        for position, index in enumerate(pqv):
            if index in released_targets:
                pqv_positions.append(position)
            else:
                pass
        # Local sources become PQ. Remote transitions also release the target
        # to PQ, while avoiding duplicate entries when targets are shared.
        for index in changed:
            if index not in pq:
                new_pq_indices.append(index)
            else:
                pass
        for target in released_targets:
            if target not in pq and target not in new_pq_indices:
                new_pq_indices.append(target)
            else:
                pass
        pv = np.delete(pv, pv_positions)
        p = np.delete(p, p_positions)
        pqv = np.delete(pqv, pqv_positions)
        pq = np.concatenate((pq, np.array(new_pq_indices, dtype=np.int64)))
        pq.sort()
    else:
        pass
    return changed, pv, pq, pqv, p


@nb.jit(cache=True)
def update_qv_droop_generators(S0: CxVec,
                               Q0: Vec,
                               generator_q: Vec,
                               qv_droop_bus_idx: IntVec,
                               qv_droop_gen_idx: IntVec,
                               generator_bus_idx: IntVec,
                               generator_k_droop: Vec,
                               generator_dead_band: Vec,
                               generator_v: Vec,
                               generator_qmin: Vec,
                               generator_qmax: Vec,
                               Vm: Vec) -> bool:
    """
    Update generators with QV droop control within the numerical method.
    :param S0: Specified power array (changed inside).
    :param Q0: Initial specified reactive power per bus.
    :param generator_q: Reactive power per generator (changed inside).
    :param qv_droop_bus_idx: Buses hosting QV droop generators.
    :param qv_droop_gen_idx: Generator indices with QV droop control.
    :param generator_bus_idx: Generator-to-bus map.
    :param generator_k_droop: Generator droop gain.
    :param generator_dead_band: Generator dead-band.
    :param generator_v: Generator voltage set point.
    :param generator_qmax: Generator reactive power upper limit (p.u.).
    :param generator_qmin: Generator reactive power lower limit (p.u.).
    :param Vm: Voltage module array.
    :return: Was there any change?
    """
    any_change = False

    # initialize
    S0.imag[qv_droop_bus_idx] = Q0[qv_droop_bus_idx]

    for k in qv_droop_gen_idx:
        bus_i = generator_bus_idx[k]
        db = generator_dead_band[k]
        dV = generator_v[k] - Vm[bus_i]
        generator_q[k] = generator_qv_droop(Vm[bus_i], generator_v[k], generator_k_droop[k],
                                           db, generator_qmin[k], generator_qmax[k])
        S0.imag[bus_i] += generator_q[k]
        if abs(dV) > db:
            any_change = True

    return any_change


class DiscreteShuntControlState:
    """
    Python-side state holder for discrete shunt controls.

    The packed arrays owned by this class are consumed by the Numba kernel so
    the formulations only need to keep a lightweight wrapper object.
    """
    __slots__ = (
        "_sbase",
        "_shunt_discrete_ctrl_idx",
        "_shunt_step",
        "_shunt_discrete_bus_idx",
        "_shunt_discrete_vmax",
        "_shunt_discrete_vmin",
        "_shunt_g_steps",
        "_shunt_b_steps",
        "_shunt_n_steps",
    )

    def __init__(self, nc: NumericalCircuit) -> None:
        """
        Build the discrete shunt control state.

        :param nc: Numerical circuit hosting the shunt control data.
        """
        max_shunt_steps: int
        n_discrete_shunts: int
        sh_i: int
        k: int
        g_steps: IntVec
        b_steps: IntVec
        n_steps: int

        # Store the base power once because all shunt increments are normalized by it.
        self._sbase = nc.Sbase

        # Select only the shunts that participate in discrete control.
        self._shunt_discrete_ctrl_idx = np.where(
            nc.shunt_data.control_mode_int == ShuntControlMode.Discrete.idx()
        )[0]

        # Copy the mutable step vector so the solver state remains local to the formulation.
        self._shunt_step = nc.shunt_data.step.copy()
        self._shunt_discrete_bus_idx = nc.shunt_data.bus_idx[self._shunt_discrete_ctrl_idx].copy()
        self._shunt_discrete_vmax = nc.shunt_data.vmax[self._shunt_discrete_ctrl_idx].copy()
        self._shunt_discrete_vmin = nc.shunt_data.vmin[self._shunt_discrete_ctrl_idx].copy()

        # Pack the ragged cumulative shunt step arrays into a dense layout once
        # so the compiled kernel never touches Python objects during the solve.
        max_shunt_steps = 0
        for sh_i in self._shunt_discrete_ctrl_idx:
            max_shunt_steps = max(max_shunt_steps, len(nc.shunt_data.b_steps[sh_i]))
        else:
            pass

        n_discrete_shunts = len(self._shunt_discrete_ctrl_idx)
        self._shunt_g_steps = np.zeros((n_discrete_shunts, max_shunt_steps), dtype=float)
        self._shunt_b_steps = np.zeros((n_discrete_shunts, max_shunt_steps), dtype=float)
        self._shunt_n_steps = np.zeros(n_discrete_shunts, dtype=int)

        for k, sh_i in enumerate(self._shunt_discrete_ctrl_idx):
            g_steps = nc.shunt_data.g_steps[sh_i]
            b_steps = nc.shunt_data.b_steps[sh_i]
            n_steps = len(b_steps)
            self._shunt_g_steps[k, :n_steps] = g_steps
            self._shunt_b_steps[k, :n_steps] = b_steps
            self._shunt_n_steps[k] = n_steps
        else:
            pass

    def get_shunt_step(self) -> IntVec:
        """
        Get the mutable shunt step vector.

        :return: Current discrete shunt step vector.
        """
        return self._shunt_step

    def apply(self,
              Vm: Vec,
              adm: Union[AdmittanceMatrices, AdmittanceMatricesFast],
              yshunt_bus: Optional[CxVec] = None) -> bool:
        """
        Apply one discrete shunt control step.

        :param Vm: Voltage magnitude vector.
        :param adm: Admittance container updated in place.
        :param yshunt_bus: Optional external shunt-bus vector that must remain
                           synchronized with ``adm.Yshunt_bus``.
        :return: ``True`` if any discrete shunt changed state, ``False`` otherwise.
        """
        changed_bus_idx: IntVec
        changed_delta_y: CxVec
        n_changed: int
        k: int
        bus_i: int
        delta_y: np.complex128

        # Evaluate the compiled control law on the packed control arrays.
        changed_bus_idx, changed_delta_y, n_changed = control_discrete_shunts(
            Vm=Vm,
            shunt_discrete_ctrl_idx=self._shunt_discrete_ctrl_idx,
            shunt_discrete_bus_idx=self._shunt_discrete_bus_idx,
            shunt_discrete_vmax=self._shunt_discrete_vmax,
            shunt_discrete_vmin=self._shunt_discrete_vmin,
            shunt_step=self._shunt_step,
            shunt_g_steps=self._shunt_g_steps,
            shunt_b_steps=self._shunt_b_steps,
            shunt_n_steps=self._shunt_n_steps,
            sbase=self._sbase
        )

        if yshunt_bus is None:
            yshunt_bus = adm.Yshunt_bus
        else:
            pass

        # Propagate every shunt increment to all admittance storages that must
        # stay synchronized across later fast updates or full rebuilds.
        for k in range(n_changed):
            bus_i = changed_bus_idx[k]
            delta_y = changed_delta_y[k]
            yshunt_bus[bus_i] += delta_y
            if yshunt_bus is not adm.Yshunt_bus:
                adm.Yshunt_bus[bus_i] += delta_y
            else:
                pass
            adm.Ybus[bus_i, bus_i] += delta_y
        else:
            pass

        return n_changed > 0


class QvDroopControlState:
    """
    Python-side state holder for generator QV droop controls.

    The arrays are allocated once and the numerical update remains delegated to
    the Numba kernel.
    """
    __slots__ = (
        "_Q0",
        "_generator_q",
        "_qv_droop_gen_idx",
        "_qv_droop_bus_idx",
        "_generator_bus_idx",
        "_generator_k_droop",
        "_generator_dead_band",
        "_generator_v",
        "_generator_qmax",
        "_generator_qmin",
        "_sbase",
    )

    def __init__(self, S0: CxVec, nc: NumericalCircuit) -> None:
        """
        Build the QV droop control state.

        :param S0: Initial specified bus power.
        :param nc: Numerical circuit hosting the generator control data.
        """
        # Copy the initial reactive schedules because the droop update resets
        # the controlled buses to that baseline on every control pass.
        self._Q0 = S0.imag.copy()
        self._generator_q = nc.generator_data.q.copy()
        self._qv_droop_gen_idx = np.where(
            nc.generator_data.control_mode_int == GeneratorControlMode.QVDroop.idx()
        )[0]
        self._qv_droop_bus_idx = np.unique(nc.generator_data.bus_idx[self._qv_droop_gen_idx])
        self._generator_bus_idx = nc.generator_data.bus_idx
        self._generator_k_droop = nc.generator_data.k_droop
        self._generator_dead_band = nc.generator_data.dead_band
        self._generator_v = nc.generator_data.v
        self._generator_qmin: Vec = nc.generator_data.qmin / nc.Sbase
        self._generator_qmax: Vec = nc.generator_data.qmax / nc.Sbase
        self._sbase = nc.Sbase

    def get_generator_q(self) -> Vec:
        """
        Get the per-generator reactive power buffer.

        :return: Generator reactive power vector.
        """
        return self._generator_q

    def apply(self, S0: CxVec, Vm: Vec) -> bool:
        """
        Apply one QV droop control step.

        :param S0: Specified bus power updated in place.
        :param Vm: Voltage magnitude vector.
        :return: ``True`` if any droop generator changed, ``False`` otherwise.
        """
        return update_qv_droop_generators(
            S0=S0,
            Q0=self._Q0,
            generator_q=self._generator_q,
            qv_droop_bus_idx=self._qv_droop_bus_idx,
            qv_droop_gen_idx=self._qv_droop_gen_idx,
            generator_bus_idx=self._generator_bus_idx,
            generator_k_droop=self._generator_k_droop,
            generator_dead_band=self._generator_dead_band,
            generator_v=self._generator_v,
            generator_qmin=self._generator_qmin,
            generator_qmax=self._generator_qmax,
            Vm=Vm
        )


def compute_slack_distribution(Scalc: CxVec, vd: IntVec, bus_installed_power: Vec) -> Tuple[bool, Vec]:
    """
    Slack distribution logic
    :param Scalc: Computed power array
    :param vd: slack indices
    :param bus_installed_power: Amount of installed power
    :return: is slack division possible?
    """
    # Distribute the slack power
    slack_power = Scalc[vd].real.sum()
    total_installed_power = bus_installed_power.sum()

    if total_installed_power > 0.0:
        delta = slack_power * bus_installed_power / total_installed_power
        ok = True
    else:
        delta = np.zeros(len(Scalc))
        ok = False

    return ok, delta


@nb.njit()
def switch_lcc_power_orders(group_members: IntVec, group_ptr: IntVec, modes: IntVec, controls: IntVec,
                            setpoints: Vec, thresholds: Vec, scheduled_voltage: Vec,
                            positive_bus: IntVec, negative_bus: IntVec, voltage_base: Vec,
                            vm: Vec, va: Vec, power_code: int, current_code: int) -> BoolVec:
    """Switch affected group orders to current control using numerical arrays.

    :param group_members: Active grouped LCC indices ordered by control group.
    :param group_ptr: Control group start offsets into the member array.
    :param modes: Rectifier or inverter modes.
    :param controls: Control codes, updated in place.
    :param setpoints: Control orders, updated in place.
    :param thresholds: DC undervoltage thresholds in kV.
    :param scheduled_voltage: Scheduled DC voltage magnitudes in kV.
    :param positive_bus: Active pole bus indices.
    :param negative_bus: Return bus indices, or -1.
    :param voltage_base: Bus voltage bases in kV.
    :param vm: Bus voltage magnitudes.
    :param va: Bus voltage angles.
    :param power_code: DC power control code.
    :param current_code: DC current control code.
    :return: Mask of changed converters.
    """
    changed: BoolVec = np.zeros(len(modes), dtype=np.bool_)
    for group_index in range(len(group_ptr) - 1):
        members: IntVec = group_members[group_ptr[group_index]:group_ptr[group_index + 1]]
        undervoltage: bool = False
        for index in members:
            if modes[index] < 0 and thresholds[index] > 0.0:
                positive: int = positive_bus[index]
                negative: int = negative_bus[index]
                voltage: float = vm[positive] * np.cos(va[positive]) * voltage_base[positive]
                if negative >= 0:
                    voltage -= vm[negative] * np.cos(va[negative]) * voltage_base[negative]
                else:
                    pass
                undervoltage = undervoltage or abs(voltage) < thresholds[index]
            else:
                pass
        if undervoltage:
            for target in members:
                if controls[target] == power_code:
                    setpoints[target] = abs(setpoints[target]) / scheduled_voltage[target]
                    controls[target] = current_code
                    changed[target] = True
                else:
                    pass
        else:
            pass
    return changed


@nb.njit()
def redistribute_lcc_orders(group_members: IntVec, group_ptr: IntVec, modes: IntVec, poles: IntVec,
                            controls: IntVec, setpoints: Vec, margins: Vec, participation: Vec,
                            positive_bus: IntVec, negative_bus: IntVec, voltage_base: Vec,
                            sbase: float, vm: Vec, va: Vec, current: Vec,
                            original_control: IntVec, original_order: Vec,
                            angle_code: int, power_code: int, current_code: int) -> bool:
    """Redistribute feasible rectifier reductions using numerical arrays.

    :param group_members: Converter indices ordered by group and pole.
    :param group_ptr: Group start offsets into the member array.
    :param modes: Rectifier or inverter modes.
    :param poles: DC pole signs.
    :param controls: Active control codes.
    :param setpoints: Control orders, updated in place.
    :param margins: Rectifier margin fractions.
    :param participation: Order redistribution weights.
    :param positive_bus: Active pole bus indices.
    :param negative_bus: Return bus indices.
    :param voltage_base: Bus voltage bases in kV.
    :param sbase: Circuit base power in MVA.
    :param vm: Bus voltage magnitudes.
    :param va: Bus voltage angles.
    :param current: Converter pole currents in per unit.
    :param original_control: Scheduled control codes.
    :param original_order: Scheduled control orders.
    :param angle_code: Firing-angle control code.
    :param power_code: DC power control code.
    :param current_code: DC current control code.
    :return: Whether any order changed.
    """
    changed: bool = False
    for group_index in range(len(group_ptr) - 1):
        indices: IntVec = group_members[group_ptr[group_index]:group_ptr[group_index + 1]]
        pole: int = poles[indices[0]]
        reduction: float = 0.0
        weights: float = 0.0
        feasible: bool = True
        control: int = -1
        for index in indices:
            if (modes[index] > 0 and controls[index] == angle_code
                    and original_control[index] in (power_code, current_code)):
                scheduled_control: int = original_control[index]
                if control < 0:
                    control = scheduled_control
                elif control != scheduled_control:
                    feasible = False
                else:
                    pass
                positive: int = positive_bus[index]
                negative: int = negative_bus[index]
                voltage: float = vm[positive] * np.cos(va[positive]) * voltage_base[positive]
                if negative >= 0:
                    voltage -= vm[negative] * np.cos(va[negative]) * voltage_base[negative]
                else:
                    pass
                valve_current: float = -modes[index] * pole * current[index] * sbase / voltage_base[positive]
                actual: float = (valve_current if scheduled_control == current_code
                                 else pole * voltage * valve_current)
                lost: float = max(0.0, original_order[index] - actual)
                # Exhausted margins require an inverter control exchange before redistribution.
                if lost > original_order[index] * margins[index] + 1e-6:
                    feasible = False
                else:
                    reduction += lost
            else:
                pass
        for index in indices:
            if controls[index] == control and original_control[index] == control:
                weights += participation[index]
            else:
                pass
        if feasible and weights > 0.0:
            for index in indices:
                if controls[index] == control and original_control[index] == control:
                    offset: float = reduction * participation[index] / weights
                    target: float = (original_order[index] + offset if control == power_code
                                     else original_order[index] + modes[index] * offset)
                    if modes[index] * target < 0.0 and control == power_code:
                        feasible = False
                    elif target < 0.0 and control == current_code:
                        feasible = False
                    else:
                        pass
                else:
                    pass
        else:
            feasible = False
        if feasible:
            for index in indices:
                if controls[index] == control and original_control[index] == control:
                    offset = reduction * participation[index] / weights
                    target = (original_order[index] + offset if control == power_code
                              else original_order[index] + modes[index] * offset)
                    if abs(setpoints[index] - target) > 1e-6:
                        setpoints[index] = target
                        changed = True
                    else:
                        pass
                else:
                    pass
        else:
            pass
    return changed


@nb.njit()
def select_lcc_margin_source(group_members: IntVec, group_ptr: IntVec, modes: IntVec, poles: IntVec,
                             controls: IntVec, original_control: IntVec, original_order: Vec, margins: Vec,
                             positive_bus: IntVec, negative_bus: IntVec, voltage_base: Vec, sbase: float,
                             vm: Vec, va: Vec, current: Vec, margin_source: IntVec, blocked_groups: BoolVec,
                             firing_code: int, current_code: int, power_code: int, voltage_code: int) -> BoolVec:
    """Select a constrained rectifier for each eligible inverter control row.

    :param group_members: LCC indices grouped by control group and pole.
    :param group_ptr: Group start offsets in the member array.
    :param modes: Converter operating signs.
    :param poles: Converter pole signs.
    :param controls: Active converter controls.
    :param original_control: Scheduled converter controls.
    :param original_order: Scheduled converter orders.
    :param margins: Rectifier margin fractions.
    :param positive_bus: Active-pole bus indices.
    :param negative_bus: Return-bus indices.
    :param voltage_base: Bus voltage bases in kV.
    :param sbase: System power base in MVA.
    :param vm: Bus voltage magnitudes.
    :param va: Bus voltage angles.
    :param current: Converter pole currents.
    :param margin_source: Remote rectifier indices, modified in place.
    :param blocked_groups: Groups with incompatible shared-bus margin constraints.
    :param firing_code: Firing-angle control code.
    :param current_code: DC current control code.
    :param power_code: DC power control code.
    :param voltage_code: DC voltage control code.
    :return: Mask of changed inverters.
    """
    changed: BoolVec = np.zeros(len(modes), dtype=np.bool_)
    for group_index in range(len(group_ptr) - 1):
        members: IntVec = group_members[group_ptr[group_index]:group_ptr[group_index + 1]]
        inverter: int = -1
        inverter_count: int = 0
        candidate: int = -1
        greatest_deficit: float = 0.0
        for index in members:
            if modes[index] < 0 and original_control[index] == voltage_code and controls[index] == voltage_code:
                inverter = index
                inverter_count += 1
            elif (modes[index] > 0 and controls[index] == firing_code
                  and original_control[index] in (current_code, power_code)):
                positive: int = positive_bus[index]
                negative: int = negative_bus[index]
                valve_current: float = -poles[index] * current[index] * sbase / voltage_base[positive]
                voltage: float = vm[positive] * np.cos(va[positive]) * voltage_base[positive]
                if negative >= 0:
                    voltage -= vm[negative] * np.cos(va[negative]) * voltage_base[negative]
                else:
                    pass
                minimum: float = original_order[index] * (1.0 - margins[index])
                actual: float = (valve_current if original_control[index] == current_code
                                 else poles[index] * voltage * valve_current)
                if minimum > 0.0 and 0.0 <= actual < minimum - 1e-6:
                    deficit: float = (minimum - actual) / minimum
                    if deficit > greatest_deficit:
                        candidate = index
                        greatest_deficit = deficit
                    else:
                        pass
                else:
                    pass
            else:
                pass
        if (inverter_count == 1 and candidate >= 0 and not blocked_groups[group_index]
                and margin_source[inverter] != candidate):
            margin_source[inverter] = candidate
            changed[inverter] = True
        else:
            pass
    return changed


@nb.njit()
def select_shared_bus_lcc_margin(group_members: IntVec, group_ptr: IntVec, group_inverter: IntVec, modes: IntVec, poles: IntVec,
                                 controls: IntVec, margin_source: IntVec, margins: Vec, ratios: Vec, taps: Vec,
                                 reactance: Vec, resistance_arr: Vec, bridges: Vec, angle_min: Vec,
                                 positive_bus: IntVec, negative_bus: IntVec, ac_bus: IntVec,
                                 voltage_base: Vec, sbase: float, vm: Vec, va: Vec, current: Vec,
                                 original_control: IntVec, original_order: Vec, s0: CxVec, i0: CxVec,
                                 y0: CxVec, shunt: CxVec, blocked_groups: BoolVec, firing_code: int, current_code: int,
                                 power_code: int, voltage_code: int) -> BoolVec:
    """Coordinate exhausted power or current margins on an isolated shared DC bus.

    All device and network inputs are numerical arrays. The returned mask
    identifies inverters whose remote margin source changed.

    :param group_members: Converter indices ordered by group and pole.
    :param group_ptr: Group start offsets into the member array.
    :param group_inverter: Voltage-control inverter for each isolated shared-bus group, or -1.
    :param modes: Rectifier or inverter signs.
    :param poles: DC pole signs.
    :param controls: Active control codes.
    :param margin_source: Selected remote rectifiers, updated in place.
    :param margins: Rectifier margin fractions.
    :param ratios: Transformer ratios.
    :param taps: Transformer tap divisors.
    :param reactance: Per-bridge commutation reactances.
    :param resistance_arr: Per-bridge commutation resistances.
    :param bridges: Series bridge counts.
    :param angle_min: Minimum firing angles in radians.
    :param positive_bus: Active pole bus indices.
    :param negative_bus: Return bus indices.
    :param ac_bus: AC bus indices.
    :param voltage_base: Bus voltage bases in kV.
    :param sbase: System power base in MVA.
    :param vm: Bus voltage magnitudes.
    :param va: Bus voltage angles.
    :param current: Converter pole currents in per unit.
    :param original_control: Scheduled control codes.
    :param original_order: Scheduled control orders.
    :param s0: Constant-power bus injections.
    :param i0: Constant-current bus injections.
    :param y0: Constant-admittance bus injections.
    :param shunt: Bus shunt admittances.
    :param blocked_groups: Incompatible group mask, modified in place.
    :param firing_code: Firing-angle control code.
    :param current_code: DC current control code.
    :param power_code: DC power control code.
    :param voltage_code: DC voltage control code.
    :return: Mask of updated inverters.
    """
    changed: BoolVec = np.zeros(len(modes), dtype=np.bool_)
    for group_index in range(len(group_ptr) - 1):
        members: IntVec = group_members[group_ptr[group_index]:group_ptr[group_index + 1]]
        pole: int = poles[members[0]]
        positive: int = positive_bus[members[0]]
        negative: int = negative_bus[members[0]]
        inverter: int = group_inverter[group_index]
        clean: bool = inverter >= 0
        for bus in (positive, negative):
            if bus >= 0 and (abs(s0[bus]) >= 1e-12 or abs(i0[bus]) >= 1e-12
                             or abs(y0[bus]) >= 1e-12 or abs(shunt[bus]) >= 1e-12):
                clean = False
            else:
                pass
        if clean:
            valid_orders: bool = True
            exhausted: bool = False
            target_voltage: float = np.inf
            target_source: int = -1
            voltage: float = vm[positive] * np.cos(va[positive]) * voltage_base[positive]
            if negative >= 0:
                voltage -= vm[negative] * np.cos(va[negative]) * voltage_base[negative]
            else:
                pass
            voltage *= pole
            for index in members:
                if index == inverter:
                    pass
                elif original_control[index] not in (current_code, power_code):
                    valid_orders = False
                elif modes[index] > 0 and controls[index] == firing_code:
                    valve_current: float = -pole * current[index] * sbase / voltage_base[positive]
                    minimum: float = original_order[index] * (1.0 - margins[index])
                    if valve_current < 0.0 or minimum <= 0.0 or voltage <= 0.0:
                        valid_orders = False
                    else:
                        vac: float = (vm[ac_bus[index]] * voltage_base[ac_bus[index]]
                                      * ratios[index] / taps[index])
                        resistance: float = 3.0 / np.pi * reactance[index] + 2.0 * resistance_arr[index]
                        emf: float = bridges[index] * 3.0 * np.sqrt(2.0) / np.pi * vac * np.cos(angle_min[index])
                        if original_control[index] == power_code:
                            exhausted = exhausted or voltage * valve_current < minimum - 1e-6
                            discriminant: float = emf * emf - 4.0 * bridges[index] * resistance * minimum
                            if discriminant >= 0.0:
                                threshold: float = (emf + np.sqrt(discriminant)) / 2.0
                                if threshold < target_voltage:
                                    target_voltage = threshold
                                    target_source = index
                                else:
                                    pass
                            else:
                                valid_orders = False
                                blocked_groups[group_index] = True
                        else:
                            exhausted = exhausted or valve_current < minimum - 1e-6
                            threshold = emf - bridges[index] * resistance * minimum
                            if threshold < target_voltage:
                                target_voltage = threshold
                                target_source = index
                            else:
                                pass
                elif controls[index] != original_control[index]:
                    valid_orders = False
                else:
                    pass
            exchanged: bool = margin_source[inverter] >= 0
            if (valid_orders and np.isfinite(target_voltage) and target_voltage > 0.0
                    and (exhausted or exchanged)
                    and controls[inverter] == voltage_code):
                for index in members:
                    if index == inverter:
                        pass
                    elif modes[index] > 0 and controls[index] == firing_code:
                        vac = (vm[ac_bus[index]] * voltage_base[ac_bus[index]]
                               * ratios[index] / taps[index])
                        resistance = 3.0 / np.pi * reactance[index] + 2.0 * resistance_arr[index]
                        limited_current: float = (3.0 * np.sqrt(2.0) / np.pi * vac * np.cos(angle_min[index])
                                                  - target_voltage / bridges[index]) / resistance
                        minimum = original_order[index] * (1.0 - margins[index])
                        actual: float = (limited_current * target_voltage if original_control[index] == power_code
                                         else limited_current)
                        if actual < minimum - 1e-6:
                            valid_orders = False
                            blocked_groups[group_index] = True
                        else:
                            pass
                    else:
                        pass
                if valid_orders and margin_source[inverter] != target_source:
                    margin_source[inverter] = target_source
                    changed[inverter] = True
                else:
                    pass
            else:
                pass
        else:
            pass
    return changed


# Two series six-pulse bridges represent a twelve-pulse station. Equations follow
# Xiao et al., Energies 11 (2018), 2102, equations 2, 3 and 6.
