# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Run native ElmSym exports through import, power flow and RMS, and compare them with native traces.

Shared by the native-export tests that use it; the validation lab keeps its own command-line copy.
"""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
from pathlib import Path
from typing import Any
import numpy as np
import csv
import hashlib
import traceback
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod
from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration


def read_trace(path: Path) -> np.ndarray:
    """Retain the final value at duplicate native event timestamps.

    :param path: CSV with a time_s column.
    :return: Structured channel array with strictly increasing times.
    """
    values: np.ndarray = np.genfromtxt(path, delimiter=',', names=True)
    keep: np.ndarray = np.r_[np.flatnonzero(np.diff(values['time_s']) > 1e-10), len(values) - 1]
    return values[keep]


def channel_errors(native: np.ndarray, local: np.ndarray, channels: tuple[tuple[str, str], ...]) -> dict[str, Any]:
    """Compare unscaled values away from both fault discontinuities.

    :param native: Native channel samples.
    :param local: Production VeraGrid channel samples.
    :param channels: Native and local signal names.
    :return: Absolute physical errors and reference excursions.
    """
    times: np.ndarray = local['time_s']
    selected: np.ndarray = (times > .003) & (times <= native['time_s'][-1]) & (np.abs(times - .1) > .005) & (np.abs(times - .2) > .005)
    result: dict[str, Any] = dict()
    native_name: str
    local_name: str
    for native_name, local_name in channels:
        reference: np.ndarray = np.interp(times[selected], native['time_s'], native[native_name])
        difference: np.ndarray = local[local_name][selected] - reference
        result[native_name] = dict(max_abs_error=float(np.max(np.abs(difference))),
            rmse=float(np.sqrt(np.mean(difference ** 2))), final_error=float(difference[-1]),
            native_peak_to_peak=float(np.ptp(native[native_name])))
    return result


def validate_export(path: Path, output: Path, simulate: bool, disturbed: bool, step: float = .001) -> dict[str, Any]:
    """Retain failures and physical device evidence rather than counting parsing as support.

    :param path: Unmodified native DGS input.
    :param output: Evidence directory.
    :param step: Backward Euler integration step in seconds.
    :param disturbed: Whether to apply a 50 ohm fault at the machine bus.
    :param simulate: Whether to execute a 0.4 second baseline trajectory.
    :return: JSON-compatible validation evidence.
    """
    row: dict[str, Any] = dict(step_s=step, file=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    logger: Logger = Logger()
    try:
        # Parse and convert independently to expose equipment lost during conversion.
        source: DgsCircuit = DgsCircuit()
        source.parse_dgs(str(path))
        row['source_synchronous_machines'] = len(source.elmsyms)
        # A fault added after native meter binding would change the topology
        # seen by a meter. These synchronous fixtures have no such meters;
        # reject reuse on metered networks rather than compare wrong signals.
        if disturbed and len(source.stapqmeas) > 0:
            row['error'] = 'Fault harness requires final-topology binding for native power meters'
            row['diagnostics'] = list()
            return row
        else:
            pass
        grid: gce.MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
            dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
        row['imported'] = True
        row['devices'] = list(dict(name=device.name, active=device.active,
            rms_model=device.rms_model is not None) for device in grid.get_injection_devices_iter())
        group: RmsEventsGroup = RmsEventsGroup(name='Native comparison')
        grid.add_rms_events_group(group)
        if disturbed:
            bus: Any = next(device.bus for device in grid.generators if device.name == 'G2')
            fault: Any = gce.Shunt(name='Comparison fault', G=0., B=0.)
            grid.add_shunt(bus, fault)
            fault.rms_template = get_shunt_template(grid.var_factory, name='Comparison fault', phasor=False)
            parameter: Any = next(variable for block in fault.rms_model.get_all_blocks() for variable in block.event_dict if variable.name == 'b')
            for instant, susceptance in ((.1, -bus.Vnom ** 2 / grid.Sbase / 50.), (.2, 0.)):
                grid.add_rms_event(RmsEvent(device=fault, parameter=parameter, time=instant, value=susceptance, group=group, force_step_alignment=True))
        else:
            pass
        # A converged power flow is required before evaluating RMS initialization.
        pf: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-9, max_iter=100, use_stored_guess=False))
        row['power_flow_converged'] = bool(pf.converged)
        row['bus_voltage_pu'] = np.abs(pf.voltage).tolist()
        if simulate and pf.converged:
            options: RmsOptions = RmsOptions(time_step=step, simulation_time=.4, max_iter=100,
                tolerance=1e-8, initialization_method=RmsInitializationMethod.Explicit, verbose=0)
            problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
            problem.set_events_group(group)
            solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
                problem=problem, t0=0., t_end=.4, h=step, max_iter=100, tolerance=1e-8)
            times: np.ndarray
            values: np.ndarray
            initialized: bool
            converged: bool
            times, values, initialized, converged = solver.simulate()
            row['initialized'] = bool(initialized)
            row['rms_converged'] = bool(converged)
            row['finite'] = bool(np.isfinite(values).all())
            row['samples'] = len(times)
            row['final_time_s'] = float(times[-1])
            row['states'] = problem.get_states_number()
            if not converged:
                equations: list = list(problem._state_eqs)
                equations.extend(problem._algebraic_eqs)
                row['largest_failed_residuals'] = list(dict(index=int(index),
                    residual=float(solver._residual[index]), equation=str(equations[index]))
                    for index in np.argsort(np.abs(solver._residual))[-6:])
                derivatives: np.ndarray = np.zeros(problem.get_diff_var_number())
                matrix: np.ndarray = solver._jacobian_implicit(values[-1], derivatives, step).toarray()
                residual: np.ndarray = solver._rhs_implicit(values[-1], derivatives, values[-1], step).copy()
                correction: np.ndarray
                residuals: np.ndarray
                rank: int
                singular_values: np.ndarray
                correction, residuals, rank, singular_values = np.linalg.lstsq(matrix, -residual, rcond=None)
                row['newton_diagnosis'] = dict(shape=matrix.shape, rank=int(rank),
                    max_correction=float(np.max(np.abs(correction))),
                    linear_residual=float(np.max(np.abs(matrix @ correction + residual))))
                left_vectors: np.ndarray
                right_vectors: np.ndarray
                left_vectors, singular_values, right_vectors = np.linalg.svd(matrix)
                variables: list = list(problem.state_vars)
                variables.extend(problem.algebraic_vars)
                row['newton_diagnosis']['null_variables'] = list(dict(index=int(index),
                    name=variables[index].name, weight=float(right_vectors[-1, index]))
                    for index in np.argsort(np.abs(right_vectors[-1]))[-6:])
                row['newton_diagnosis']['dependent_equations'] = list(dict(index=int(index),
                    equation=str(equations[index]), weight=float(left_vectors[index, -1]))
                    for index in np.argsort(np.abs(left_vectors[:, -1]))[-6:])
            else:
                pass
            columns: dict[str, np.ndarray] = dict(time_s=times)
            # Read physical mappings directly; missing mappings remain missing evidence.
            for device in grid.get_injection_devices_iter():
                if device.rms_model is not None:
                    # Retain native machine coordinates to locate the first
                    # divergence, rather than infer its cause from terminal P/Q.
                    for block in device.rms_model.get_all_blocks():
                        for variable in block.state_vars:
                            if variable.uid in problem.uid2idx_vars:
                                columns[device.name + '__' + variable.name] = values[:, problem.uid2idx_vars[variable.uid]]
                            else:
                                pass
                        for variable in block.out_vars:
                            if variable.uid in problem.uid2idx_vars:
                                columns[device.name + '__' + variable.name] = values[:, problem.uid2idx_vars[variable.uid]]
                            else:
                                pass
                    for reference, scale in ((Ref.P, grid.Sbase), (Ref.Q, grid.Sbase), (Ref.Vm, 1.)):
                        variable: Any = device.rms_model.external_mapping.get(reference, None)
                        if variable is not None and variable.uid in problem.uid2idx_vars:
                            columns[device.name + '_' + reference.name] = values[:, problem.uid2idx_vars[variable.uid]] * scale
                        else:
                            pass
                else:
                    pass
            trace: Path = output / (path.stem + '_' + row['sha256'][:12] + '_veragrid.csv')
            with trace.open('w', newline='') as stream:
                writer: Any = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(zip(*columns.values()))
            row['trace'] = str(trace)
        else:
            row['simulation_requested'] = simulate
    except Exception as error:
        row['error'] = str(error)
        row['traceback'] = traceback.format_exc()
    row['diagnostics'] = list(dict(message=entry.msg, device=str(entry.device), value=str(entry.value)) for entry in logger.entries)
    return row
