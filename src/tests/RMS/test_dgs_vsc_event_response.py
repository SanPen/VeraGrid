"""An imported complete VSC network must respond and recover after a real event."""
from pathlib import Path

import numpy as np

from tests.RMS.dgs_vsc_event_response import run_case

DATA = Path(__file__).resolve().parents[1]/'data/grids/DGS/hvdc_vsc_v1_complete_static_dynamic.dgs'


def test_imported_vsc_reactive_reference_event_and_recovery(tmp_path):
    baseline = run_case(DATA, tmp_path, False, 5., .001, 'Slave_PWM_nl', 'Q_ref')
    pulse = run_case(DATA, tmp_path, True, 5., .001, 'Slave_PWM_nl', 'Q_ref')
    for result in (baseline, pulse):
        assert result['stage'] == 'complete'
        assert result['initialized'] and result['converged'] and result['finite']
        assert result['reached_end'] and result['samples'] == 5001
        assert not result['import_gaps']
    before = np.genfromtxt(tmp_path/'baseline.csv', delimiter=',', names=True, deletechars='')
    after = np.genfromtxt(tmp_path/'pulse.csv', delimiter=',', names=True, deletechars='')
    assert np.array_equal(before['time_s'],after['time_s'])
    pre_event = after['time_s'] <= .1
    for name in ('Pac','Qac','Vm','Vdc'):
        assert np.max(np.abs(before[name]-before[name][0])) < 1e-9
        assert np.max(np.abs(after[name][pre_event]-before[name][pre_event])) < 1e-9
        assert abs(after[name][-1]-before[name][-1]) < 1e-6
    # The native 1400 MVA converter responds to the 0.02 pu command with
    # approximately 28 MVAr; by 0.2 s it has reached about 27 MVAr.
    assert .25 < np.max(np.abs(after['Qac']-before['Qac'])) < .30
    trace = np.loadtxt(tmp_path/'pulse_reference.csv',delimiter=',',skiprows=1)
    assert np.allclose(np.unique(trace[:,1]),[0.,.02])
    assert np.all(trace[trace[:,0] <= .1,1] == 0.)
    assert np.all(trace[(trace[:,0] > .1) & (trace[:,0] <= .2),1] == .02)
    assert np.all(trace[trace[:,0] > .2,1] == 0.)
