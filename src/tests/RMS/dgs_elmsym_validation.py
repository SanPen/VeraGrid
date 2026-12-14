# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise native ElmSym exports through a disturbance in VeraGrid RMS.

Shared by the native-export tests that use it; the validation lab keeps its own command-line copy.
"""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
import csv
import hashlib
from pathlib import Path
import time
import traceback
import numpy as np
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod
from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var


def exact_variable(model, name):
    variables = {v.uid:v for block in model.get_all_blocks() for v in [*block.in_vars, *block.out_vars, *block.state_vars, *block.algebraic_vars, *block.event_dict]
                 if v.name == name}
    if len(variables) != 1:
        raise ValueError(f'{name}: expected one canonical UID, found {len(variables)}')
    return next(iter(variables.values()))


def run(path: Path, mode: str, step: float, output: Path) -> dict:
    """Exercise an imported machine and retain actual event execution evidence.

    :param path: Native export input.
    :param mode: Historical validation scenario identifier.
    :param step: Integration step in seconds.
    :param output: Trace directory.
    :return: Execution and physical-response evidence.
    """

    started = time.perf_counter()
    report = {'file':path.name, 'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'mode':mode, 'step_s':step, 'passed':False}
    logger = Logger()
    try:
        source = DgsCircuit(); source.parse_dgs(str(path))
        grid = dgs_to_circuit(str(path), use_dynamic_information=True,
                             dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
        if len(grid.generators) != 3 or any(not h.active or not h.rms_template for h in grid.generators):
            raise ValueError('Not all three native machines are active and assigned')
        # Resolve by physical name, never by the study-case label.
        host = next(h for h in grid.generators if h.name == 'G2')
        report['machines'] = []
        for device in grid.generators:
            blocks = device.rms_model.get_all_blocks()
            held = {v.uid for b in blocks for v in b.event_dict}
            solved = {v.uid for b in blocks for v in b.state_vars}
            for b in blocks:
                for eq in b.algebraic_eqs:
                    if isinstance(eq,BinOp) and eq.op=='-' and isinstance(eq.left,Var): solved.add(eq.left.uid)
            if held & solved:
                raise ValueError(f'Held/solved signal ownership conflict in {device.name}')
            report['machines'].append({'name':device.name,
                'states':sum(len(b.state_vars) for b in blocks),
                'state_names':[v.name for b in blocks for v in b.state_vars],
                'controller_blocks':[b.name for b in blocks if 'avr_' in b.name or 'pss_' in b.name],
                'ownership_conflicts':0})
        report['native_contracts'] = [{'id':m.ID, 'type_id':m.typ_id,
            'name':m.loc_name, 'speed_reference':m.ip_ctrl} for m in source.elmsyms]
        report['native_types'] = [{'name':t.loc_name, 'saturation_enabled':t.satur,
            'curve_selector':t.isat, 'saturation_axis_selector':t.isat_salient,
            'speed_mode':t.speed_variation_mode, 'q_transient_time':t.tqs} for t in source.typsyms]

        fault = None
        if mode == 'cleared_fault':
            # This corpus has no native power meters. Fail explicitly rather
            # than reproduce the older post-binding meter/topology ambiguity.
            if source.stapqmeas:
                raise ValueError('Fault harness requires final-topology meter binding')
            bus = next(b for b in grid.buses if b.name == 'Bus 8')
            fault = gce.Shunt(name='ElmSym validation fault',G=0.,B=0.)
            grid.add_shunt(bus,fault)
            fault.rms_template = get_shunt_template(grid.var_factory,name='ElmSym validation fault RMS',phasor=False)
        pf = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-9,max_iter=100,use_stored_guess=False))
        if not pf.converged: raise ValueError('Load flow did not converge')
        options = RmsOptions(time_step=step,simulation_time=.5,max_iter=100,tolerance=1e-8,
                             initialization_method=RmsInitializationMethod.Explicit,verbose=0,
                             limit_newton_correction=True)
        problem = RmsProblemDae(grid=grid,options=options,pf_results=pf,logger=logger)
        problem.set_events_group(RmsEventsGroup(name='Probe initialized ports'))
        group = RmsEventsGroup(name='ElmSym '+mode);grid.add_rms_events_group(group)
        report['event'] = None
        if mode in ('mechanical_step','excitation_step'):
            if mode == 'mechanical_step':
                parameter = exact_variable(host.rms_model,'pt')
            else:
                held = {v.uid:v for b in host.rms_model.get_all_blocks() for v in b.event_dict if v.name=='usetp'}
                parameter = next(iter(held.values())) if len(held)==1 else exact_variable(host.rms_model,'ve')
            if parameter.uid not in problem.uid2idx_event_params:
                raise ValueError('Requested disturbance port is solved, not a held setpoint')
            initial = float(problem.get_eventparams0()[problem.uid2idx_event_params[parameter.uid]])
            value = initial + .01
            grid.add_rms_event(RmsEvent(device=host,parameter=parameter,time=.1,value=value,
                                        group=group,force_step_alignment=True))
            report['event'] = {'device':host.name,'parameter':parameter.name,'time_s':.1,
                               'initial':initial,'value':value,'increment_pu':.01}
        elif fault is not None:
            parameter = exact_variable(fault.rms_model,'b')
            for instant,value in [(.1,-2.),(.15,0.)]:
                grid.add_rms_event(RmsEvent(device=fault,parameter=parameter,time=instant,value=value,
                                            group=group,force_step_alignment=True))
            report['event'] = {'bus':fault.bus.name,'kind':'balanced reactive fault shunt',
                               'start_s':.1,'clear_s':.15,'b_pu':-2.,'base_mva':grid.Sbase}
        problem.set_events_group(group)
        overlap = problem.uid2idx_vars.keys() & problem.uid2idx_event_params.keys()
        report['compiled_storage_conflicts'] = len(overlap)
        if overlap:
            raise ValueError(f'{len(overlap)} UIDs occupy both unknown and event-parameter storage')
        solver = BackEulerImplicitIntegration(problem=problem,t0=0.,t_end=.5,h=step,max_iter=100,tolerance=1e-8,
                                              limit_newton_correction=options.limit_newton_correction)
        times,values,initialized,converged = solver.simulate()
        report.update(initialized=bool(initialized),converged=bool(converged),
                      finite=bool(np.isfinite(values).all()),samples=len(times),final_time_s=float(times[-1]),
                      states=problem.get_states_number())
        report['passed'] = bool(initialized and converged and report['finite'] and times[-1]>=.5-1e-9)
        trace = {'time_s':times}
        for device in grid.generators:
            for name,ref,scale in [('p_mw',Ref.P,grid.Sbase),('q_mvar',Ref.Q,grid.Sbase),('voltage_pu',Ref.Vm,1.)]:
                variable = device.rms_model.external_mapping[ref]
                trace[device.name+'__'+name] = values[:,problem.uid2idx_vars[variable.uid]]*scale
            for name in ['speed','phi']:
                variable = exact_variable(device.rms_model,name)
                trace[device.name+'__'+name] = values[:,problem.uid2idx_vars[variable.uid]]
        filename = f'{path.stem}_{mode}_{step:g}.csv'
        with (output/filename).open('w',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(trace);writer.writerows(zip(*trace.values()))
        report['trace'] = filename
        if mode in ('mechanical_step', 'excitation_step'):
            report['event']['final_runtime_value'] = float(problem._variable_parameters_values[
                problem.uid2idx_event_params[parameter.uid]])
        else:
            pass
        if not converged:
            residual = solver._residual
            equations = [*problem._state_eqs, *problem._algebraic_eqs]
            report['largest_failed_residuals'] = [
                {'index':int(i),'residual':float(residual[i]),'equation':str(equations[i])}
                for i in np.argsort(abs(residual))[-8:]]
        report['maximum_departure'] = {key:float(np.max(abs(column-column[0]))) for key,column in trace.items() if key!='time_s'}
        report['controller_departures'] = list()
        for block in host.rms_model.get_all_blocks():
            for variable in block.out_vars:
                if variable.uid in problem.uid2idx_vars:
                    channel_values: np.ndarray = values[:, problem.uid2idx_vars[variable.uid]]
                    report['controller_departures'].append(dict(block=block.name, variable=variable.name,
                        initial=float(channel_values[0]), final=float(channel_values[-1]),
                        maximum_departure=float(np.max(np.abs(channel_values-channel_values[0])))))
                else:
                    pass
        if mode!='baseline' and report['passed']:
            report['nonzero_response'] = max(report['maximum_departure'].values())>1e-6
            report['passed'] = report['nonzero_response']
    except Exception as error:
        report.update(error=type(error).__name__+': '+str(error),traceback=traceback.format_exc(limit=8))
    report['diagnostics'] = [{'severity':e.severity.value,'message':e.msg,'device':str(e.device),'value':str(e.value)}
                             for e in logger.entries if e.severity.value!='Information']
    report['seconds'] = time.perf_counter()-started
    return report
