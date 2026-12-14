"""Validate native RMS saturation selectors through complete fault trajectories."""
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.FileFormats.PowerFactory.dgs_synchronous_parity import channel_errors, read_trace
from tests.FileFormats.PowerFactory.dgs_synchronous_parity import validate_export


@pytest.mark.parametrize('folder,label', (
    ('native_standard_fine', 'syn_standard_fine'),
    ('native_standard_no_saturation', 'syn_standard_no_saturation'),
    ('native_standard_exponential', 'syn_standard_exponential'),
))
def test_native_saturation_fault_trajectory(folder: str, label: str, tmp_path: Path) -> None:
    """Require the exported saturation choice to reproduce its native response.

    :param folder: Exact native API evidence directory.
    :param label: Exported native case identifier.
    :param tmp_path: Isolated local simulation output directory.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_dynamic_parity_pf2024_20261113' / folder
    manifest: dict[str, Any] = json.loads((directory / 'manifest.json').read_text())
    assert all(run['lf_code'] == run['inc_code'] == run['sim_code'] == 0
               for case in manifest['cases'] for run in case['runs'])
    # The quadratic source has satur=0 and isat=1. Disabling saturation via
    # the unrelated IEC selector must fail this physical comparison.
    result: dict[str, Any] = validate_export(directory / (label + '.dgs'), tmp_path, True, True, .00025)
    assert result.get('error', None) is None, result
    assert result['sha256'] == manifest['cases'][0]['sha256']
    assert result['initialized'] and result['rms_converged'] and result['finite']
    assert result['final_time_s'] >= .4 - 1e-9
    native: np.ndarray = read_trace(directory / (label + '_fault_powerfactory.csv'))
    computed: np.ndarray = read_trace(Path(result['trace']))
    errors: dict[str, Any] = channel_errors(native, computed,
        (('p_mw', 'G2_P'), ('q_mvar', 'G2_Q'), ('voltage_pu', 'G2_Vm')))
    assert errors['q_mvar']['native_peak_to_peak'] > 4.
    assert errors['p_mw']['max_abs_error'] < .005
    assert errors['q_mvar']['max_abs_error'] < .002
    assert errors['voltage_pu']['max_abs_error'] < 6e-6
