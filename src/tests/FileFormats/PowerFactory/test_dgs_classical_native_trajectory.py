"""Exercise the exported classical selector through the complete native import path."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
import json
from pathlib import Path
from typing import Any

import numpy as np


from tests.FileFormats.PowerFactory.dgs_synchronous_parity import read_trace, channel_errors
from tests.FileFormats.PowerFactory.dgs_synchronous_parity import validate_export


def test_classical_model_selector_and_native_fault_response(tmp_path: Path) -> None:
    """Keep the actual two-state contract and bound physical trajectory errors.

    :param tmp_path: Isolated simulation result directory.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_dynamic_parity_pf2024_20261113/classical_native'
    source: DgsCircuit = DgsCircuit()
    path: Path = directory / 'syn_classical_contract.dgs'
    source.parse_dgs(str(path))
    assert all(tpe.model_inp == 'cls' for tpe in source.typsyms)
    # Every native run must itself be valid before its waveform is an oracle.
    manifest: dict[str, Any] = json.loads((directory / 'manifest.json').read_text())
    assert all(run['lf_code'] == run['inc_code'] == run['sim_code'] == 0
               for case in manifest['cases'] for run in case['runs'])
    result: dict[str, Any] = validate_export(path, tmp_path, True, True)
    assert result.get('error', None) is None, result
    assert result['sha256'] == manifest['cases'][0]['sha256']
    assert result['initialized'] and result['rms_converged'] and result['finite']
    assert result['final_time_s'] >= .4 - 1e-9
    # This is a physical model-order assertion: three classical machines must
    # each retain their two rotor states rather than a detailed flux fallback.
    assert result['states'] == 2 * len(source.elmsyms)
    native: np.ndarray = read_trace(directory / 'syn_classical_contract_fault_powerfactory.csv')
    computed: np.ndarray = read_trace(Path(result['trace']))
    errors: dict[str, Any] = channel_errors(native, computed,
        (('p_mw', 'G2_P'), ('q_mvar', 'G2_Q'), ('voltage_pu', 'G2_Vm')))
    assert errors['voltage_pu']['native_peak_to_peak'] > .003
    assert errors['p_mw']['max_abs_error'] < .01
    assert errors['q_mvar']['max_abs_error'] < .002
    assert errors['voltage_pu']['max_abs_error'] < 1e-5
