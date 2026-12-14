"""Physical magnitude/frequency laws and native offshore startup evidence."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.bindings.dgs_dynamic_connections import DgsVariableCategory, build_dynamic_connection_map
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import extract_elmcomp_direct_instances
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmvsc_two_level_block
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_native_model_workflow import NativeDgsEquipmentKind, NativeDgsEquipmentPlan, construct_native_dgs_equipment, required_command_names
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_vsc_interfaces import add_native_vsc_polar_interface


import json
import math
from pathlib import Path

import pytest




from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
import VeraGridEngine.IO.dgs.devices as dgs_dev
from VeraGridEngine.enumerations import DynamicSimulationMode




DATA = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_vsc_measurements_pf2024'


@pytest.mark.parametrize('frequency_in_hz', [False, True])
@pytest.mark.parametrize('nominal_frequency', [50., 60.])
def test_polar_modulation_preserves_internal_angle_and_integrates_frequency(frequency_in_hz, nominal_frequency):
    block = add_native_vsc_polar_interface(
        build_dgs_elmvsc_two_level_block(100., 100., 1., 1., 1., .01, .15),
        100., 100., nominal_frequency, frequency_in_hz)
    variables = {variable.name: variable for variable in block.in_vars + block.out_vars + block.algebraic_vars + block.state_vars}
    values = {variable.uid: 0. for variable in variables.values()}
    for name, value in [('Vm', 1.), ('Va', .3), ('Pac', -.8), ('Qac', -.2),
                        ('Vdc_positive', 1.), ('Vdc_negative', -1.), ('cosref', math.cos(.7)), ('sinref', math.sin(.7))]:
        values[variables[name].uid] = value
    # Evaluate the explicit physical startup dependency order.
    frequency_name = 'F0Hz' if frequency_in_hz else 'f0'
    for name in ('Pmr', 'Pmi', 'Pmd', 'Pmq', 'Pm_in', 'modulation_angle', frequency_name):
        variable = variables[name]
        values[variable.uid] = block.init_eqs[variable].eval_uid(values)
    assert abs(values[variables['modulation_angle'].uid] - .3) > .01
    for equation in block.algebraic_eqs[-2:]:
        assert equation.eval_uid(values) == pytest.approx(0., abs=1e-12)
    assert block.state_eqs[-1].eval_uid(values) == pytest.approx(0.)
    values[variables[frequency_name].uid] += .5 if frequency_in_hz else .5/nominal_frequency
    assert block.state_eqs[-1].eval_uid(values) == pytest.approx(math.pi)
    # After 0.1 seconds at +0.5 Hz the internal voltage has rotated by 18 degrees.
    angle = variables['modulation_angle']
    values[angle.uid] += .1*math.pi
    magnitude = values[variables['Pm_in'].uid]
    values[variables['Pmr'].uid] = magnitude*math.cos(values[angle.uid])
    values[variables['Pmi'].uid] = magnitude*math.sin(values[angle.uid])
    assert max(abs(equation.eval_uid(values)) for equation in block.algebraic_eqs[-2:]) < 1e-12


def test_native_offshore_polar_startup_matches_rectangular_voltage_commands():
    oracle = json.loads((DATA/'powerfactory_offshore_contract_20261110.json').read_text())
    assert oracle['ok'] and oracle['initialization_code'] == 0
    offshore = next(record['values'] for record in oracle['converters'] if record['name'] == 'Conv_Offshore')
    assert offshore['i_acdc'] == 0
    assert offshore['s:f0'] == 1. and offshore['s:F0Hz'] == 50.
    assert offshore['s:cosref'] == 1. and offshore['s:sinref'] == 0.
    assert math.hypot(offshore['s:Pmr'], offshore['s:Pmi']) == pytest.approx(offshore['s:Pm_in'])
    factor = math.sqrt(3./8.) * offshore['s:yUcell']/offshore['Unom']
    assert factor*offshore['s:Pmr'] == pytest.approx(offshore['s:uAC_r'])
    assert factor*offshore['s:Pmi'] == pytest.approx(offshore['s:uAC_i'])


@pytest.mark.parametrize('frequency', [0., -50., float('nan'), float('inf')])
def test_polar_interface_rejects_invalid_frequency(frequency):
    with pytest.raises(ValueError, match='positive nominal frequency'):
        add_native_vsc_polar_interface(
            build_dgs_elmvsc_two_level_block(100., 100., 1., 1., 1., .01, .15),
            100., 100., frequency)


def test_exact_native_offshore_slot_selects_magnitude_frequency_interface():
    path = DATA/'vsc_complete_measurements.dgs'
    source = DgsCircuit()
    source.parse_dgs(str(path))
    root = next(root for root in source.elmcomps if root.loc_name == 'Offshore Controller')
    entries = extract_elmcomp_direct_instances(source, root)
    entry = next(entry for entry in entries if entry.element_kind == 'ElmVsc')
    connections = build_dynamic_connection_map(source)
    entry.connected_inputs = list(connections.slot_signals.get(
        ((root.ID, entry.slot_id), DgsVariableCategory.INPUT), ()))
    plan = NativeDgsEquipmentPlan(NativeDgsEquipmentKind.BipolarVsc, entry, dgs_dev.PowerFactoryVscType.HalfBridgeMmc)
    assert required_command_names(plan) == ('Pm_in', 'f0', 'cosref', 'sinref')
    grid = dgs_to_circuit(str(path), use_dynamic_information=False)
    host = next(device for device in grid.vsc_devices if device.name == 'Conv_Offshore')
    equipment = construct_native_dgs_equipment(plan, host, source, grid.Sbase, grid.fBase)
    assert {'Pm_in', 'f0', 'cosref', 'sinref'}.issubset(variable.name for variable in equipment.in_vars)
    assert 'modulation_angle' in {variable.name for variable in equipment.state_vars}
    # Equipment construction does not enable unsupported static mode 0.
    assert not host.active


def test_disabled_emt_pll_keeps_native_polar_equipment_reference_in_rms():
    grid = dgs_to_circuit(str(DATA/'vsc_complete_measurements.dgs'), use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS)
    converter = next(device for device in grid.vsc_devices if device.name == 'Conv_Offshore')
    assert not converter.active  # Static modulation/phase load-flow remains unsupported.
    assert converter.rms_template.name == 'Offshore Controller'
    root = converter.rms_template.block
    # The converter equations are the first child of the model, beside its controllers.
    assert 'modulation_angle' in {variable.name for variable in root.children[0].state_vars}
    meter = next(child for child in root.get_all_blocks() if child.name == 'Phase meter 722')
    assert not meter.state_vars
    assert len(meter.out_vars) == 2
    values = {variable.uid: 1. if variable.name.startswith('cosphi') else 0. for variable in meter.out_vars}
    assert max(abs(equation.eval_uid(values)) for equation in meter.algebraic_eqs) < 1e-12
