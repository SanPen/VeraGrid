# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Run native ElmGenstat PPC exports through VeraGrid RMS and compare them with native traces.

Shared by the native-export tests that use it; the validation lab keeps its own command-line copy.
A failed or truncated simulation is recorded, never padded into a full trace.
Native duplicate event timestamps are reduced to their final (post-event) row.
"""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
import csv
import hashlib
from pathlib import Path
import time
import numpy as np


def unique_var(model, name):
    found = {}
    for block in model.get_all_blocks():
        variables = [*block.in_vars, *block.out_vars, *block.algebraic_vars,
                     *block.state_vars, *block.event_dict]
        for variable in variables:
            if variable.name == name or variable.name.endswith('__' + name):
                found[variable.uid] = variable
    if len(found) != 1:
        raise ValueError(f'Expected one exact {name} variable, found {len(found)}')
    return next(iter(found.values()))



def run_veragrid(directory, case, mode, output, step, fault_meter_kcl=False, legacy_late_fault=False, seed_ideal_switch_flows=False):
    import VeraGridEngine.api as gce
    from VeraGridEngine.basic_structures import Logger
    from VeraGridEngine.Devices.Events.rms_event import RmsEvent
    from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
    pass
    from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
    from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
    from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
    from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
    from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
    from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod
    from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref

    started = time.perf_counter()
    logger = Logger(); path = directory / case['dgs_file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != case['sha256']:
        raise ValueError('Native DGS hash mismatch')
    source = DgsCircuit(); source.parse_dgs(str(path))
    fault: gce.Shunt | None = None
    # Import through the production entry point. Historical topology-order
    # interventions must not intercept or recreate the measurement phase.
    if case["event"]["kind"] == "three_phase_fault" and not legacy_late_fault:
        raise ValueError(
            "Topology-first fault comparison requires the fault shunt in the source DGS; "
            "use --legacy-late-fault only for the historical post-import intervention")
    else:
        pass
    grid: gce.MultiCircuit = dgs_to_circuit(
        str(path), use_dynamic_information=True,
        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    host = next(device for device in grid.static_generators if device.name == 'AMD_PV_Converter_CT_EQ')
    poi = next(bus for bus in grid.buses if bus.name == 'PC_AMD_34.5')
    controller = next(block for block in host.rms_model.get_all_blocks() if block.name == 'PPC_FINAL2')
    group = RmsEventsGroup(name='Native trajectory comparison'); grid.add_rms_events_group(group)
    if mode == 'disturbance':
        event = case['event']
        if event['kind'] == 'parameter':
            parameter = unique_var(controller, event['variable'])
            grid.add_rms_event(RmsEvent(device=host, parameter=parameter, time=event['time_s'],
                                        value=event['value'], group=group, force_step_alignment=True))
        elif event['kind'] == 'three_phase_fault':
            if event['r_ohm'] != 0.:
                raise ValueError('This comparison implements a purely reactive fault impedance')
            if legacy_late_fault:
                fault = gce.Shunt(name='Trajectory fault', G=0., B=0.)
                grid.add_shunt(poi, fault)
                fault.rms_template = get_shunt_template(grid.var_factory, name='Trajectory fault RMS', phasor=False)
            if fault is None:
                raise ValueError('Fault shunt was not assembled before measurement binding')
            parameter = unique_var(fault.rms_model, 'b')
            base_ohm = poi.Vnom ** 2 / grid.Sbase
            for instant, value in [(event['time_s'], -base_ohm / event['x_ohm']), (event['clear_s'], 0.)]:
                grid.add_rms_event(RmsEvent(device=fault, parameter=parameter, time=instant,
                                            value=value, group=group, force_step_alignment=True))
    pf = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-9, max_iter=100, use_stored_guess=False))
    if not pf.converged:
        raise ValueError('VeraGrid load flow did not converge')
    seeded_switches = []
    if seed_ideal_switch_flows:
        from VeraGridEngine.Devices.Branches.switch import Switch
        branches = list(grid.get_branches_iter(add_vsc=False, add_hvdc=False, add_switch=True))
        for index, switch in enumerate(branches):
            if not isinstance(switch, Switch) or not switch.active or switch.R**2 + switch.X**2 > 1e-24:
                continue
            for terminal, bus in enumerate([switch.bus_from, switch.bus_to]):
                injections = [d for d in grid.get_injection_devices_iter() if d.active and d.bus is bus]
                if any(d is not fault for d in injections):
                    continue
                neighbors = [(i, d) for i, d in enumerate(branches) if d is not switch and d.active
                             and (d.bus_from is bus or d.bus_to is bus)]
                if len(neighbors) != 1 or isinstance(neighbors[0][1], Switch):
                    continue
                other_index, neighbor = neighbors[0]
                value = -(pf.Sf[other_index] if neighbor.bus_from is bus else pf.St[other_index])
                pf.Sf[index] = value if terminal == 0 else -value
                pf.St[index] = -pf.Sf[index]
                seeded_switches.append({'device': switch.name, 'from_mva_real': float(pf.Sf[index].real),
                                        'from_mva_imag': float(pf.Sf[index].imag)})
                break
    options = RmsOptions(time_step=step, simulation_time=1., max_iter=100, tolerance=1e-8,
                         initialization_method=RmsInitializationMethod.Explicit, verbose=0)
    meter_source = next(meter for meter in source.stapqmeas if meter.loc_name == 'medicion POI')
    meter = next(block for block in host.rms_model.get_all_blocks() if block.name == f'Power meter {meter_source.ID}')
    meter_uses_switch_mapping = None
    if fault_meter_kcl and mode == 'disturbance' and case['event']['kind'] == 'three_phase_fault':
        # Diagnostic intervention: the imported switch-flow relay was bound
        # before the artificial fault shunt was added to its junction.
        from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
        q_meter = unique_var(meter, 'MX_Q')
        fault_q = fault.rms_model.external_mapping[Ref.Q]
        scale = grid.var_factory.add_const(grid.Sbase / float(meter_source.Snom))
        replaced = False
        for i, equation in enumerate(meter.algebraic_eqs):
            if isinstance(equation, BinOp) and isinstance(equation.left, Var) and equation.left.uid == q_meter.uid:
                meter.algebraic_eqs[i] = equation - fault_q * scale
                replaced = True
        if not replaced:
            raise ValueError('No defining meter equation for diagnostic intervention')
    problem = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(group)
    outputs = {
        'generator_p_mw': (host.rms_model.external_mapping[Ref.P], grid.Sbase),
        'generator_q_mvar': (host.rms_model.external_mapping[Ref.Q], grid.Sbase),
        'generator_voltage_pu': (host.rms_model.external_mapping[Ref.Vm], 1.),
        'poi_voltage_pu': (poi.rms_model.external_mapping[Ref.Vm], 1.),
        'poi_p_pu': (unique_var(meter, 'MX_P'), 1.),
        'poi_q_pu': (unique_var(meter, 'MX_Q'), 1.),
        'q_reference_pu': (unique_var(controller, 'SP_QPID'), 1.),
        'v_reference_pu': (unique_var(controller, 'SP_VPID'), 1.),
        'plant_q_command_pu': (unique_var(controller, 'QTOT_INV'), 1.),
        'plant_p_command_pu': (unique_var(controller, 'PTOT_INV'), 1.),
    }
    if case['event']['kind'] == 'parameter':
        outputs['mode_reference_pu'] = (unique_var(controller, case['event']['variable']), 1.)
    # Diagnostic columns retain canonical imported variable identities.
    for block_index, block in enumerate(host.rms_model.get_all_blocks()):
        block_name = f'{block_index:03d}__{block.name}'
        variables = {v.uid: v for v in [*block.in_vars, *block.out_vars,
                     *block.algebraic_vars, *block.state_vars]}
        for variable in variables.values():
            if variable.uid in problem.uid2idx_vars:
                outputs[block_name + '__' + variable.name] = (variable, 1.)
    solver = BackEulerImplicitIntegration(problem=problem, t0=0., t_end=1., h=step,
                                          max_iter=100, tolerance=1e-8)
    times, values, initialized, converged = solver.simulate()
    finite = bool(np.isfinite(values).all())
    report = {'mode': mode, 'step_s': step, 'seeded_switches': seeded_switches, 'meter_uses_switch_mapping': meter_uses_switch_mapping, 'initialized': bool(initialized),
              'converged': bool(converged), 'finite': finite, 'samples': len(times),
              'final_time_s': float(times[-1]), 'seconds': time.perf_counter() - started,
              'runtime_states': problem.get_states_number(),
              'diagnostics': [{'message': entry.msg, 'device': str(entry.device), 'value': str(entry.value)}
                              for entry in logger.entries]}
    trace = {'time_s': times}
    for name, (variable, scale) in outputs.items():
        if variable.uid in problem.uid2idx_vars:
            trace[name] = values[:, problem.uid2idx_vars[variable.uid]] * scale
        elif variable.uid in problem.uid2idx_event_params:
            index = problem.uid2idx_event_params[variable.uid]
            initial = problem.get_eventparams0()
            trace[name] = np.array([problem.def_event_params_fn(initial.copy(), float(t))[index] for t in times]) * scale
        else:
            raise ValueError(f'Missing compiled signal {name}')
    filename = f"{case['label']}_{mode}_veragrid_{step:g}.csv"
    with (output / filename).open('w', newline='') as stream:
        writer = csv.writer(stream); writer.writerow(trace)
        writer.writerows(zip(*trace.values()))
    report['file'] = filename
    report['passed'] = bool(initialized and converged and finite and times[-1] >= 1. - 1e-9)
    return report, trace



def read_trace(path):
    with Path(path).open(newline='') as stream:
        reader = csv.reader(stream)
        names = next(reader)
        rows = np.asarray(list(reader), dtype=float)
    # Preserve exact DSL names, including spaces, brackets and slashes.
    values = {name: rows[:, i] for i, name in enumerate(names)}
    indices = np.r_[np.flatnonzero(np.diff(values['time_s']) > 1e-10), len(rows)-1]
    return {name: column[indices] for name, column in values.items()}



def compare(native, computed, native_baseline, computed_baseline, event_time, clear_time=None):
    times = computed['time_s']
    keep = (times >= native['time_s'][0]) & (times <= native['time_s'][-1])
    if not keep.all():
        raise ValueError('Native/computed time ranges differ')
    valid = np.ones(len(times), dtype=bool)
    for boundary in [event_time, clear_time]:
        if boundary is not None:
            valid &= ~np.isclose(times, boundary, rtol=0., atol=1e-10)
    metrics = {}
    for name in computed:
        if name == 'time_s' or name not in native:
            continue
        reference = np.interp(times, native['time_s'], native[name])
        n_base = np.interp(times, native_baseline['time_s'], native_baseline[name])
        v_base = np.interp(times, computed_baseline['time_s'], computed_baseline[name])
        absolute_error = computed[name] - reference
        n_response = reference - n_base
        v_response = computed[name] - v_base
        response_error = v_response - n_response
        # Exclude only the exact discontinuity samples, not any settling window.
        post = (times > event_time + 1e-9) & valid
        metrics[name] = {
            'initial_native': float(reference[0]), 'initial_veragrid': float(computed[name][0]),
            'initial_offset': float(absolute_error[0]),
            'absolute_max_error': float(np.max(abs(absolute_error[valid]))),
            'response_rmse': float(np.sqrt(np.mean(response_error[post]**2))),
            'response_max_error': float(np.max(abs(response_error[post]))),
            'native_response_peak': float(np.max(abs(n_response[post]))),
            'veragrid_response_peak': float(np.max(abs(v_response[post]))),
            'native_final': float(reference[-1]), 'veragrid_final': float(computed[name][-1]),
        }
    return metrics
