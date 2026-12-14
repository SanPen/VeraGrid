# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Audit one native DGS through parsing, assignment, load flow and RMS startup.

Shared by the native-export tests that use it; the validation lab keeps its own command-line copy.
"""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
import hashlib
import json
from pathlib import Path
import time
import traceback


def audit_one(path: Path, run_step: bool = False) -> dict:
    import numpy as np
    import VeraGridEngine.api as gce
    pass
    from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
    from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
    from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
    from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
    from VeraGridEngine.Simulations.Rms.initialization_rms import project_initial_algebraic_state
    from VeraGridEngine.enumerations import DynamicSimulationMode, DynamicIntegrationMethod, RmsInitializationMethod
    from VeraGridEngine.basic_structures import Logger

    result = {'file': path.name, 'corpus': path.parent.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'status': 'failed', 'stages': {}, 'diagnostics': []}
    manifest_path = path.parent / 'manifest.json'
    native_record = next((record for record in json.loads(manifest_path.read_text()).get('files', [])
                          if record.get('file') == path.name), {}) if manifest_path.exists() else {}
    result['native_reference'] = {key: native_record.get(key) for key in
                                  ['native_load_flow_code', 'native_initialization_code', 'study_case']}
    logger = Logger()
    stage, started = 'parse', time.perf_counter()

    def finish(name: str, **evidence):
        nonlocal started
        result['stages'][name] = {'passed': True, 'seconds': time.perf_counter() - started, **evidence}
        started = time.perf_counter()

    try:
        source = DgsCircuit()
        source.parse_dgs(str(path))
        finish('parse', counts={name: len(getattr(source, name)) for name in
                               ['elmterms', 'elmsyms', 'elmgenstats', 'elmvscs', 'elmdsls', 'elmcomps']})
        if native_record.get('sha256') and native_record['sha256'] != result['sha256']:
            raise ValueError('Native fixture hash does not match its export manifest')
        if any(native_record.get(key) not in (None, 0) for key in
               ['native_load_flow_code', 'native_initialization_code']):
            result['status'] = 'invalid_native_source'
            return result

        stage = 'import'
        grid = dgs_to_circuit(str(path), use_dynamic_information=True,
                             dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
        if not grid.buses:
            raise ValueError('No buses were imported; empty networks cannot validate RMS startup')
        hosts = [*grid.generators, *grid.batteries, *grid.static_generators, *grid.vsc_devices]
        result['assignments'] = []
        for device in hosts:
            template = device.rms_template
            result['assignments'].append({
                'name': device.name, 'id': device.idtag, 'type': str(device.device_type),
                'active': bool(device.active), 'template': template.name if template else None,
                'states': sum(len(b.state_vars) for b in device.rms_model.get_all_blocks()) if template else None})
        fallback_names = [row['name'] for row in result['assignments']
                          if row['active'] and row['template'] and 'unresolved' in row['template'].lower()]
        inactive = [row['name'] for row in result['assignments'] if not row['active']]
        unresolved_messages = [entry.msg for entry in logger.entries if any(fragment in entry.msg.lower()
                               for fragment in ['could not', 'unsupported', 'controller unavailable', 'without activation'])]
        result['coverage'] = {'complete': not (fallback_names or inactive or unresolved_messages),
                              'unresolved_shells': fallback_names, 'inactive_hosts': inactive,
                              'gap_messages': sorted(set(unresolved_messages))}
        finish('import', buses=len(grid.buses), generators=len(grid.generators),
               static_generators=len(grid.static_generators), templates=len(grid.rms_models), frequency_hz=grid.fBase)
        stage = 'load_flow'
        pf = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-9, max_iter=100, use_stored_guess=False, initialize_angles=True))
        if not pf.converged or not np.isfinite(pf.voltage).all():
            raise ValueError('Load flow did not produce a finite converged operating point')
        finish('load_flow', converged=True)
        stage = 'initialization_build'
        options = RmsOptions(time_step=.001, simulation_time=.001, max_iter=100, tolerance=1e-6,
                             integration_method=DynamicIntegrationMethod.DaeBackEuler,
                             initialization_method=RmsInitializationMethod.Explicit, verbose=0)
        problem = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
        problem.set_events_group(RmsEventsGroup(name='DGS native startup audit'))
        initial = problem.get_x0()
        differential = np.zeros(problem.get_diff_var_number())
        if not np.isfinite(initial).all():
            raise ValueError('RMS initialization contains nonfinite values')
        finish('initialization_build', finite=True, variables=len(initial), states=problem.get_states_number())
        stage = 'algebraic_projection'
        projected, converged, residual = project_initial_algebraic_state(
            problem=problem, initial_values=initial, differential_values=differential, tolerance=1e-6, max_iter=100)
        algebraic = problem.rhs_algebraic(projected, differential)
        result['largest_algebraic_residuals'] = [
            {'index': int(index), 'residual': float(algebraic[index]), 'equation': str(problem._algebraic_eqs[index])}
            for index in np.argsort(abs(algebraic))[-6:]]
        if not converged or not np.isfinite(projected).all():
            raise ValueError(f'Algebraic projection did not converge: residual={residual}')
        finish('algebraic_projection', residual=float(residual), converged=True)
        stage = 'equilibrium_evaluation'
        state_rhs = problem.rhs_state(projected, differential) if problem.get_states_number() else np.zeros(0)
        if not np.isfinite(state_rhs).all():
            raise ValueError('State equilibrium evaluation contains nonfinite values')
        equilibrium = float(np.max(abs(state_rhs))) if len(state_rhs) else 0.
        result['equilibrium'] = {'passed': bool(np.isfinite(state_rhs).all() and equilibrium <= 1e-6),
                                 'max_state_residual': equilibrium,
                                 'largest_states': [
                                     {'name': problem.state_vars[int(index)].name, 'residual': float(state_rhs[index])}
                                     for index in np.argsort(abs(state_rhs))[-6:]]}
        if run_step:
            stage = 'first_step'
            from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
            solver = BackEulerImplicitIntegration(problem=problem, t0=0., t_end=.001, h=.001,
                                                  max_iter=100, tolerance=1e-6)
            times, values, initialized, step_converged = solver.simulate()
            if not initialized or not step_converged or not np.isfinite(values).all():
                raise ValueError(f'First RMS step failed: initialized={initialized}, converged={step_converged}')
            finish('first_step', finite=True, converged=True, samples=len(times))
        result['status'] = ('complete' if result['coverage']['complete'] and result['equilibrium']['passed']
                            else 'initializes_with_gaps')
    except Exception as error:
        result['stages'][stage] = {'passed': False, 'seconds': time.perf_counter() - started,
                                  'error': type(error).__name__ + ': ' + str(error)}
        result['traceback'] = traceback.format_exc(limit=5)
    finally:
        result['diagnostics'] = [{'severity': entry.severity.value, 'message': entry.msg,
                                  'device': str(entry.device), 'value': str(entry.value)} for entry in logger.entries]
    return result
