"""Physical line totals and transformer clocks must preserve native operating points."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
from pathlib import Path
import hashlib
import json
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.enumerations import DynamicSimulationMode
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Substation.bus import Bus
import csv
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Dynamic.static_parameter_mapping_unified import assign_static_api_object_mapping_for_device
from VeraGridEngine.Templates.Rms.transformers.transformer_rms_template import get_transformer2w_rms
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType

ROOT = Path(__file__).resolve().parents[4]
NATIVE = ROOT/'src/tests/data/grids/DGS/native_genstat_static_matrix_pf2024_20261110'
CASES = json.loads((NATIVE/'trajectory_manifest.json').read_text())['cases']


@pytest.mark.parametrize('case', CASES, ids=[c['label'] for c in CASES])
def test_enriched_native_static_operating_point(case):
    path = NATIVE/case['dgs_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == case['sha256']
    assert case['load_flow_settings']['iopt_tem'] == 0
    source = DgsCircuit()
    source.parse_dgs(str(path))
    grid = dgs_to_circuit(str(path), use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS)
    for row in source.elmlnes:
        line = next(line for line in grid.lines if line.name == row.loc_name)
        zbase = line.bus_from.Vnom**2 / grid.Sbase
        assert line.R == pytest.approx(row.R1/zbase)
        assert line.X == pytest.approx(row.X1/zbase)
        assert line.G == pytest.approx(row.G1*1e-6*zbase)
        assert line.B == pytest.approx(row.B1*1e-6*zbase)
    pf = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100, use_stored_guess=False))
    assert pf.converged
    native = {bus['name']: bus for bus in case['native_bus_snapshot']}
    for index, bus in enumerate(grid.buses):
        if bus.name not in native:
            continue
        expected = native[bus.name]
        # A small transformer equivalent-circuit residual is retained explicitly;
        # the old missing-cable case was wrong by roughly 0.001 pu / 30 degrees.
        assert abs(abs(pf.voltage[index])-expected['Vm']) < 3e-5
        angle_error = np.angle(np.exp(1j*(np.angle(pf.voltage[index])-np.deg2rad(expected['Va_deg']))))
        assert abs(angle_error) < np.deg2rad(.001)
        if bus.name == 'PC_AMD_34.5':
            assert abs(abs(pf.voltage[index])-expected['Vm']) < 1e-7


@pytest.mark.parametrize('clock,expected', [(0,0.),(1,30.),(5,150.),(6,-180.),(11,-30.)])
@pytest.mark.parametrize('reverse', [False,True])
def test_transformer_fixed_clock_has_correct_branch_direction(clock, expected, reverse):
    hv,lv = Bus(Vnom=110.),Bus(Vnom=10.)
    transformer = Transformer2W(bus_from=lv if reverse else hv, bus_to=hv if reverse else lv, HV=110.,LV=10.)
    transformer.vector_group_number = clock
    assert transformer.get_vector_group_phase_shift() == pytest.approx(np.deg2rad(-expected if reverse else expected))


def test_native_parallel_totals_are_unpacked_per_physical_line(tmp_path):
    path = NATIVE/CASES[0]['dgs_file']
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    columns = None
    for index, text in enumerate(lines):
        if text.startswith('$$'):
            columns = [c.rsplit('(',1)[0] for c in next(csv.reader([text[2:]], delimiter=';'))]
            kind = columns[0]
            columns = columns[1:]
        elif text.startswith('  ') and kind == 'ElmLne':
            row = next(csv.reader([text.strip()], delimiter=';'))
            if row[columns.index('loc_name')] == 'LS_AMD':
                row[columns.index('nlnum')] = '2'
                for field in ['R1','X1','R0','X0']:
                    row[columns.index(field)] = str(float(row[columns.index(field)])/2)
                for field in ['G1','B1','G0','B0']:
                    row[columns.index(field)] = str(float(row[columns.index(field)])*2)
                lines[index] = '  '+';'.join(row)
    output = tmp_path/'parallel.dgs'
    output.write_text('\n'.join(lines)+'\n')
    original = dgs_to_circuit(str(path))
    changed = dgs_to_circuit(str(output))
    base = next(line for line in original.lines if line.name == 'LS_AMD')
    copies = [line for line in changed.lines if line.name.startswith('LS_AMD (')]
    assert len(copies) == 2
    for line in copies:
        assert line.R == pytest.approx(base.R)
        assert line.X == pytest.approx(base.X)
        assert line.B == pytest.approx(base.B)


@pytest.mark.parametrize('reverse', [False,True])
def test_polar_rms_mapping_includes_the_same_clock_as_load_flow(reverse):
    grid = MultiCircuit()
    hv,lv = grid.add_bus(Bus(Vnom=110.)),grid.add_bus(Bus(Vnom=10.))
    transformer = Transformer2W(bus_from=lv if reverse else hv, bus_to=hv if reverse else lv,
                                HV=110.,LV=10.,r=.01,x=.1,tap_phase=.03)
    transformer.vector_group_number = 11
    model = get_transformer2w_rms(grid.var_factory,use_phasor_template=False).block
    mapping = {}
    assign_static_api_object_mapping_for_device(grid, transformer, model, mapping, None)
    owner = next(block for block in model.get_all_blocks() if ParamPowerFlowReferenceType.tap_phase in block.api_obj_mapping)
    parameter = owner.api_obj_mapping[ParamPowerFlowReferenceType.tap_phase]
    assert mapping[parameter].value == pytest.approx(.03+transformer.get_clock_phase())
