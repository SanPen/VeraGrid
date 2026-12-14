"""Native VSC export completeness and stateful equipment-only PLL binding."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import ElmCompInstanceEntry
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_native_model_workflow import NativeDgsEquipmentKind, NativeDgsEquipmentPlan, required_command_names
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import DynamicModelImport, _DgsRmsMeasurementConnection, _DgsRmsMeasurementSpec, native_meter_output_aliases


import hashlib
import json
import math
from pathlib import Path

import pytest

from VeraGridEngine.Devices.multi_circuit import MultiCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit


from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsPhysicalMeterKind, VarPowerFlowReferenceType

DATA = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_vsc_measurements_pf2024'


def test_native_export_retains_measurement_instances_and_original_bytes():
    manifest = json.loads((DATA / 'manifest.json').read_text())
    record = manifest['files'][0]
    path = DATA / record['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    assert record['code'] == 0 and not record['errors'] and not record['export_warnings']
    source = DgsCircuit()
    source.parse_dgs(str(path))
    assert len(source.elmphis) == 30 and len(source.stapqmeas) == 16
    pll = next(meter for meter in source.elmphis if meter.loc_name == 'PLL Onshore')
    assert pll.outserv == 0 and pll.Kp == 30. and pll.Ki == 3.
    slot = next(slot for slot in source.blkslots if slot.loc_name == 'PLL')
    aliases = native_meter_output_aliases(source, slot.ID)
    assert aliases['cosref'] == aliases['cosr'] == 'cosphi'
    assert aliases['sinref'] == aliases['sinr'] == 'sinphi'
    # Cable display names do not define the source channel.
    for cable in source.blksigs:
        if str(cable.pnodfrom).lstrip('#') == slot.ID:
            cable.loc_name = 'same display label'
    assert native_meter_output_aliases(source, slot.ID) == aliases


def test_equipment_only_pll_uses_exported_gains_and_keeps_stateful_response():
    circuit = MultiCircuit()
    importer = DynamicModelImport(DgsCircuit(), circuit, DynamicSimulationMode.RMS, Logger())
    meter = dgs_dev.ElmPhi()
    meter.ID, meter.Kp, meter.Ki = 'PLL', 30., 3.
    receivers = [Var('cosine_receiver'), Var('sine_receiver')]
    connections = [_DgsRmsMeasurementConnection(name, target)
                   for name, target in zip(['cosphi', 'sinphi'], receivers)]
    spec = _DgsRmsMeasurementSpec('PLL', 'Native PLL', RmsPhysicalMeterKind.PHASE_LOCKED_LOOP,
                                  meter, connections, False,
                                  physical_references=[VarPowerFlowReferenceType.Vat],
                                  output_names=['cosphi', 'sinphi'])
    root = Block()
    physical = {}
    importer._materialize_native_dgs_rms_measurements(root, [spec], physical, circuit.var_factory)
    assert len(root.children) == 1
    pll = root.children[0]
    assert len(pll.state_vars) == len(pll.state_eqs) == 2
    assert pll.in_vars[0] is physical[VarPowerFlowReferenceType.Vat]
    assert [connection.target_var.uid for connection in connections] == [v.uid for v in pll.out_vars]
    values = {variable.uid: value.value for variable, value in pll.parameters.items()}
    values.update({pll.in_vars[0].uid: .1, pll.state_vars[0].uid: 0., pll.state_vars[1].uid: .2})
    # Phase speed responds to both detector error and the retained integral state.
    assert pll.state_eqs[0].eval_uid(values) == pytest.approx(30. * math.sin(.1) + 3. * .2)
    assert pll.init_eqs[pll.state_vars[0]].eval_uid(values) == .1
    assert len(pll.copy().state_vars) == 2


@pytest.mark.parametrize('topology,needs_bias', [(dgs_dev.PowerFactoryVscType.HalfBridgeMmc, False),
                                               (dgs_dev.PowerFactoryVscType.FullBridgeMmc, True)])
def test_only_full_bridge_mmc_requires_dc_bias_command(topology, needs_bias):
    entry = ElmCompInstanceEntry('slot', 'VSC', 'source', 'VSC', 'ElmVsc', 0, None, None,
                                connected_inputs=['Pmd', 'Pmq', 'cosref', 'sinref'])
    plan = NativeDgsEquipmentPlan(NativeDgsEquipmentKind.BipolarVsc, entry, topology)
    assert ('mdc' in required_command_names(plan)) is needs_bias


def test_native_onshore_controller_attaches_with_its_pll_and_fixed_half_bridge_bias():
    logger = Logger()
    grid = dgs_to_circuit(str(DATA / 'vsc_complete_measurements.dgs'), use_dynamic_information=True,
                          dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    converter = next(device for device in grid.vsc_devices if device.name == 'Conv_Onshore')
    assert converter.active and converter.rms_template is not None
    assert converter.rms_template.name == 'Onshore Controller'
    root = converter.rms_template.block
    plls = [block for block in root.get_all_blocks() if block.name.startswith('Phase meter ')]
    assert len(plls) == 1 and len(plls[0].state_vars) == 2
    assert sorted(value.value for value in plls[0].parameters.values()) == [3., 30., 50.]
    # The converter equations are the first child of the model, beside its controllers.
    equipment = root.children[0]
    assert next(value.value for variable, value in equipment.event_dict.items() if variable.name == 'mdc') == 1.
    assert {variable.name for variable in root.in_vars} == {'Vdc_positive', 'Vdc_negative', 'Vm', 'Va'}
    assert not any(entry.device == 'Onshore Controller' and 'could not' in entry.msg for entry in logger.entries)


@pytest.mark.parametrize('endpoint', ['inodfrom', 'inodto'])
def test_native_pll_negative_connector_ordinals_are_rejected(endpoint):
    source = DgsCircuit()
    source.parse_dgs(str(DATA / 'vsc_complete_measurements.dgs'))
    slot = next(slot for slot in source.blkslots if slot.loc_name == 'PLL')
    cable = next(cable for cable in source.blksigs if str(cable.pnodfrom).lstrip('#') == slot.ID)
    if endpoint == 'inodfrom':
        cable.inodfrom = -1
    else:
        cable.inodto = -1
    with pytest.raises(ValueError, match='invalid source or target port'):
        native_meter_output_aliases(source, slot.ID)
