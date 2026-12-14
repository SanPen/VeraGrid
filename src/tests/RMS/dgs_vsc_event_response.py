# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Compare native VSC no-event drift with a reactive-reference pulse.

Shared by the native-export tests that use it; the validation lab keeps its own command-line copy.
"""
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode, DynamicIntegrationMethod, RmsInitializationMethod


class StepObserver:
    """Persist the accepted-step boundary before attempting the next step."""
    def __init__(self, problem, reference, folder, label, step):
        self.problem = problem
        self.reference = reference
        self.folder = folder
        self.label = label
        self.step = step
        self.solver = None
        self.calls = 0
        self.completed_samples = 1
        self.history = []

    def __call__(self):
        index = self.calls
        self.completed_samples = index+1
        reference_value = float(self.problem._variable_parameters_values[
            self.problem.uid2idx_event_params[self.reference.uid]])
        self.history.append([index*self.step, reference_value])
        record = {'accepted_time_s': index*self.step, 'reference': reference_value}
        (self.folder/(self.label+'_checkpoint.json')).write_text(json.dumps(record)+'\n')
        if index < 5 or index % 100 == 0:
            print(self.label,record,flush=True)
        self.calls += 1
        return False


def run_case(path: Path, output: Path, pulse: bool, duration: float, step: float, converter_name: str, reference_name: str, tolerance: float = 1e-9) -> dict:
    started = time.monotonic()
    report = {'case': 'pulse' if pulse else 'baseline', 'file': path.name,
              'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'requested_duration_s': duration, 'time_step_s': step, 'newton_tolerance':tolerance, 'converter':converter_name, 'reference_parameter':reference_name, 'stage': 'import'}
    logger = Logger()
    try:
        grid = dgs_to_circuit(str(path), use_dynamic_information=True,
                              dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
        report['import_gaps'] = [{'device': entry.device, 'message': entry.msg, 'detail': str(entry.value)}
                                 for entry in logger.entries if 'could not' in entry.msg or 'kept inactive' in entry.msg]
        converter = next(device for device in grid.vsc_devices if device.name == converter_name)
        report['converters'] = [{'name': device.name, 'active': bool(device.active)} for device in grid.vsc_devices]
        group = RmsEventsGroup(name='No-event reference')
        grid.add_rms_events_group(group)
        report['stage'] = 'load_flow'
        pf = gce.power_flow(grid)
        report['load_flow_converged'] = bool(pf.converged)
        if not pf.converged:
            return report
        report['stage'] = 'initialization'
        options = RmsOptions(time_step=step, simulation_time=duration,
                             integration_method=DynamicIntegrationMethod.DaeBackEuler,
                             initialization_method=RmsInitializationMethod.Explicit, verbose=0)
        problem = RmsProblemDae(grid=grid, options=options, pf_results=pf)
        problem.set_events_group(group)
        reference = next(variable for block in converter.rms_model.get_all_blocks()
                         for variable in block.event_dict if variable.name == reference_name)
        initial_reference = float(problem.event_params_init_dict[reference.uid])
        report['reference'] = {'name': reference.name, 'initial': initial_reference,
                               'pulse_delta': .02, 'start_s': .1, 'restore_s': .2}
        if pulse:
            group = RmsEventsGroup(name='Imported VSC reactive-reference pulse')
            grid.add_rms_events_group(group)
            grid.add_rms_event(RmsEvent(device=converter, parameter=reference, time=.1,
                                        value=initial_reference+.02, group=group, force_step_alignment=True))
            grid.add_rms_event(RmsEvent(device=converter, parameter=reference, time=.2,
                                        value=initial_reference, group=group, force_step_alignment=True))
            problem.set_events_group(group)
        probes = {}
        for variable in converter.rms_model.in_vars + converter.rms_model.out_vars + converter.rms_model.state_vars + converter.rms_model.algebraic_vars:
            if variable.uid in problem.uid2idx_vars:
                probes[variable.name] = problem.uid2idx_vars[variable.uid]
        for block in converter.rms_model.get_all_blocks():
            for variable in block.state_vars:
                if variable.uid in problem.uid2idx_vars:
                    probes[block.name+' / '+variable.name] = problem.uid2idx_vars[variable.uid]
        report['stage'] = 'time_simulation'
        report['dimensions'] = {'states':problem.get_states_number(),
                                 'algebraic_variables':problem.get_algebraic_var_number(),
                                 'algebraic_equations':len(problem._algebraic_eqs)}
        print(report['case'],'dimensions',report['dimensions'],flush=True)
        observer = StepObserver(problem, reference, output, report['case'], step)
        solver = BackEulerImplicitIntegration(problem, 0., duration, step, max_iter=20, tolerance=tolerance,
                                              cancel_checker=observer)
        observer.solver = solver
        try:
            times, values, initialized, converged = solver.simulate()
        except KeyboardInterrupt:
            times = solver.t[:observer.completed_samples].copy()
            values = solver.y[:observer.completed_samples,:].copy()
            initialized, converged = None, False
            report['interrupted_for_diagnostics'] = True
        np.savetxt(output/(report['case']+'_reference.csv'),np.array(observer.history),delimiter=',',
                   header='time_s,reference',comments='')
        report.update(initialized=None if initialized is None else bool(initialized), converged=bool(converged),
                      reached_time_s=float(times[-1]), samples=len(times),
                      finite=bool(np.isfinite(values).all()),
                      reached_end=bool(abs(times[-1]-duration)<step*.1),
                      event_reached=bool(pulse and times[-1]>.1),
                      restore_reached=bool(pulse and times[-1]>.2))
        report['channels'] = {name: {'initial': float(values[0,index]), 'final': float(values[-1,index]),
                                     'minimum': float(np.min(values[:,index])), 'maximum': float(np.max(values[:,index]))}
                               for name,index in probes.items()}
        drift = np.max(np.abs(values[:,:problem.get_states_number()]-values[0,:problem.get_states_number()]),axis=0)
        report['largest_state_excursions'] = [{'name':problem._state_vars[index].name,'max_change':float(drift[index])}
                                              for index in np.argsort(drift)[-10:]]
        columns = ['time_s']+list(probes)
        table = np.column_stack([times]+[values[:,index] for index in probes.values()])
        np.savetxt(output/(report['case']+'.csv'),table,delimiter=',',header=','.join(columns),comments='')
        np.savez_compressed(output/(report['case']+'_full.npz'),time=times,values=values,
                            names=np.array([variable.name for variable in problem._state_vars+problem._algebraic_vars]))
        report['stage'] = 'complete'
    except Exception as error:
        report['error_type'], report['error'] = type(error).__name__, str(error)
    finally:
        report['elapsed_seconds'] = time.monotonic()-started
        (output/(report['case']+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report
