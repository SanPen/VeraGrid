"""Native PPC option provenance and internal/external angle-reference contracts."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmgenstat_block

import VeraGridEngine.IO.dgs.devices as dgs_dev

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.enumerations import DynamicSimulationMode

from tests.FileFormats.PowerFactory.dgs_genstat_trajectories import (
    compare, read_trace, run_veragrid)

ROOT = Path(__file__).resolve().parents[4]
NATIVE = ROOT/'src/tests/data/grids/DGS/native_genstat_option_matrix_pf2024_20261110'
CASES = json.loads((NATIVE/'trajectory_manifest.json').read_text())['cases']


@pytest.mark.parametrize('case', CASES, ids=[c['label'] for c in CASES])
def test_exported_options_reach_the_executable_native_model(case):
    path = NATIVE/case['dgs_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == case['sha256']
    source = DgsCircuit()
    source.parse_dgs(str(path))
    generator = next(g for g in source.elmgenstats if g.loc_name == 'AMD_PV_Converter_CT_EQ')
    controller = next(d for d in source.elmdsls if d.loc_name == 'Common_Model_ PPC_FINAL')
    params = controller.get_parameter_map()
    options = case['options']
    for name in ['MODO_Q', 'MODO_VQ']:
        assert params[name] == options[name]
    assert generator.iSimModel == options['iSimModel']
    assert generator.iDelay == options['iDelay']
    assert generator.Tdelay == pytest.approx(options['Tdelay'])
    assert len(case['runs']) == 2
    assert all(r['load_flow_code'] == r['initialization_code'] == r['simulation_code'] == 0 for r in case['runs'])
    grid = dgs_to_circuit(str(path), use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS)
    host = next(g for g in grid.static_generators if g.name == generator.loc_name)
    assert host.active and host.rms_template is not None
    blocks = host.rms_model.get_all_blocks()
    assert any(b.name == 'PPC_FINAL2' for b in blocks)
    assert any(b.name == 'Llave Selectora' for b in blocks)
    assert not any(v.name in {'dq_angle_cosine_delayed', 'dq_angle_sine_delayed'}
                   for block in blocks for v in block.state_vars)


@pytest.mark.parametrize('delay', [0., .02])
@pytest.mark.parametrize('reference', [(1., 0.), (0., 1.)])
def test_external_angle_commands_bypass_the_internal_reference_delay(delay, reference):
    block = build_dgs_elmgenstat_block(100., 25., angle_delay_seconds=delay, external_reference=True)
    assert not block.state_vars and not block.state_eqs
    cosine, sine = reference
    real_current, imaginary_current = cosine - .2*sine, sine + .2*cosine
    expected = [real_current*.25, -imaginary_current*.25,
                real_current, -imaginary_current, 1., 0., real_current, imaginary_current]
    values = {v.uid: x for v, x in zip(block.in_vars, [1., 0., 1., .2, cosine, sine])}
    values.update({v.uid: x for v, x in zip(block.out_vars, expected)})
    assert all(abs(eq.eval_uid(values)) < 1e-12 for eq in block.algebraic_eqs)


def test_ppc_mode_exports_use_the_same_source_equations():
    signatures = []
    for case in CASES:
        source = DgsCircuit()
        source.parse_dgs(str(NATIVE/case['dgs_file']))
        equations = sorted((d.loc_name, d.equations_raw) for d in source.blkdefs)
        signatures.append(hashlib.sha256(json.dumps(equations, sort_keys=True).encode()).hexdigest())
    assert len(set(signatures)) == 1


def test_native_genstat_corrected_operating_point_and_reference_step(tmp_path: Path) -> None:
    """Match native initialization and response using complete line parameters.

    :param tmp_path: Directory for the newly computed RMS traces.
    :return: None.
    """
    corrected_native: Path = ROOT / 'src/tests/data/grids/DGS/native_genstat_static_matrix_pf2024_20261110'
    manifest: dict[str, Any] = json.loads((corrected_native / 'trajectory_manifest.json').read_text())
    case: dict[str, Any] = next(row for row in manifest['cases']
                                if row['label'] == 'ppc_mode0_source0_delay0_vq1')
    baseline_report: dict[str, Any]
    baseline_trace: dict[str, Any]
    baseline_report, baseline_trace = run_veragrid(corrected_native, case, 'baseline', tmp_path, .001)
    assert baseline_report['passed']
    pre_event: np.ndarray = baseline_trace['time_s'] <= float(case['event']['time_s'])
    for channel, tolerance in (('generator_p_mw', 1e-7), ('generator_q_mvar', 1e-7),
                               ('generator_voltage_pu', 1e-8), ('poi_voltage_pu', 1e-8)):
        values: np.ndarray = baseline_trace[channel][pre_event]
        assert float(np.max(np.abs(values - values[0]))) < tolerance

    # Compare the same absolute event value after checking that the corrected
    # native export and imported network start at the same operating point.
    disturbed_report: dict[str, Any]
    disturbed_trace: dict[str, Any]
    disturbed_report, disturbed_trace = run_veragrid(corrected_native, case, 'disturbance', tmp_path, .001)
    assert disturbed_report['passed']

    native_baseline: dict[str, Any] = read_trace(corrected_native / case['runs'][0]['file'])
    native_disturbance: dict[str, Any] = read_trace(corrected_native / case['runs'][1]['file'])
    metrics: dict[str, Any] = compare(native_disturbance, disturbed_trace,
                                      native_baseline, baseline_trace, float(case['event']['time_s']))
    assert abs(metrics['generator_p_mw']['initial_offset']) < 1e-6
    assert abs(metrics['generator_q_mvar']['initial_offset']) < 1e-6
    assert abs(metrics['generator_voltage_pu']['initial_offset']) < 1e-6
    assert abs(metrics['poi_voltage_pu']['initial_offset']) < 1e-7
    assert abs(metrics['poi_q_pu']['initial_offset']) < 5e-6
    assert abs(metrics['mode_reference_pu']['initial_offset']) < 5e-6
    assert metrics['generator_p_mw']['response_max_error'] < 7e-4
    assert metrics['generator_q_mvar']['response_max_error'] < 5e-5
    assert metrics['generator_voltage_pu']['response_max_error'] < 5e-6
    assert metrics['poi_voltage_pu']['response_max_error'] < 5e-7
