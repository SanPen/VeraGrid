"""Native study-case fixtures and source-law startup coverage in the validation worktree."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.bindings.dgs_rms_measurement_binding import build_power_alias_expressions
from VeraGridEngine.IO.dgs.parser.blocks.dgs_lookup_arrays import linear_lookup_expression
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import build_graphical_switch_block, parse_dgs_block_definitions_from_circuit
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmgenstat_block
from VeraGridEngine.IO.dgs.parser.equipment.dgs_injection_conversions import add_elmgenstat_devices, add_elmvac_loads, convert_dgs_to_controllable_shunt_from_elmshnt



import VeraGridEngine.IO.dgs.devices as dgs_dev
import csv
import hashlib
import json
from pathlib import Path
import pytest
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DynamicSimulationMode


from tests.FileFormats.PowerFactory import dgs_runtime_audit as auditor

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'src/tests/data/grids/DGS'
SOURCE_LAWS = DATA / 'native_source_laws_pf2024'
ADDITIONAL = DATA / 'native_additional_pf2024'
RECORDS = [(directory, record) for directory in [SOURCE_LAWS, ADDITIONAL, DATA/'native_genstat_complete_pf2024', DATA/'native_genstat_graph_pf2024']
           for record in json.loads((directory / 'manifest.json').read_text())['files']]


@pytest.mark.parametrize('directory,record', RECORDS, ids=[record['file'] for _,record in RECORDS])
def test_native_export_integrity_and_pointer_closure(directory, record):
    path = directory / record['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    assert record['code'] == 0 and record['errors'] == []
    ids, references = set(), []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('$$'):
            columns = next(csv.reader([line[2:]], delimiter=';'))[1:]
            names = [column.rsplit('(',1)[0] for column in columns]
            assert len(names) == len(set(names))
            pointer_indices = [i for i,column in enumerate(columns) if column.endswith('(p)')]
        elif line.startswith('  '):
            row = next(csv.reader([line.strip()], delimiter=';'))
            assert len(row) == len(columns)
            assert row[0] not in ids
            ids.add(row[0])
            references.extend(row[i] for i in pointer_indices if row[i] not in ('','*','0'))
    assert set(references) <= ids


@pytest.mark.parametrize('label,model', [('automatic',0),('current',1),('voltage',2),('impedance',3),('power',4)])
def test_new_source_law_roundtrip_and_complete_startup(label, model):
    path = SOURCE_LAWS / f'source_law_{label}.dgs'
    circuit = DgsCircuit(); circuit.parse_dgs(str(path))
    source = circuit.elmgenstats[0]
    assert source.iSimModel == model
    assert source.sgn == pytest.approx(40.)
    assert source.pgini == pytest.approx(12.) and source.qgini == pytest.approx(-3.)
    assert source.uk == pytest.approx(15.) and source.Pcu == pytest.approx(50.)
    assert source.umin == pytest.approx(.15) and source.uonthr == pytest.approx(.25)
    assert source.Tondelay == pytest.approx(.02)
    result = auditor.audit_one(path, run_step=True)
    assert result['status'] == 'complete', result
    assert result['coverage']['complete']
    assert result['equilibrium']['passed']
    assert result['stages']['algebraic_projection']['residual'] <= 1e-6
    assert result['stages']['first_step']['converged']
    generator = next(row for row in result['assignments'] if row['name'] == 'Generator')
    assert ('voltage' in generator['template'].lower()) == (model == 2)


def test_native_invalid_empty_case_is_not_reported_as_successful_initialization():
    result = auditor.audit_one(ADDITIONAL / 'nine_bus_excitation_comparison.dgs', run_step=True)
    assert result['status'] == 'invalid_native_source'
    assert result['native_reference']['native_load_flow_code'] != 0
    assert result['stages']['parse']['passed']
    assert 'import' not in result['stages']


@pytest.mark.parametrize('filename', ['genstat_reactive_control.dgs','genstat_voltage_reactive_control.dgs'])
def test_unresolved_controller_cannot_pass_as_full_model_support(filename):
    result = auditor.audit_one(ADDITIONAL / filename)
    # The central source map preserves the unresolved measurement instead of
    # replacing this controller with an initialized constant-power fallback.
    assert result['status'] == 'failed'
    assert result['stages']['load_flow']['converged']
    assert not result['stages']['initialization_build']['passed']
    assert "unresolved vars: P_meas" in result['stages']['initialization_build']['error']
    assert not result['coverage']['complete']
    assert 'DGS native RMS meter could not be resolved' in result['coverage']['gap_messages']


def test_scpt_macro_accepts_the_enclosing_ki1_parameter():
    circuit = DgsCircuit(); circuit.parse_dgs(str(ADDITIONAL / 'nine_bus_avr_scpt.dgs'))
    parsed = parse_dgs_block_definitions_from_circuit(circuit)
    macro = next(block for block in parsed.values() if block.blkdef.loc_name == 'mod(KpVt+jkiIt)')
    assert 'Ki1' not in macro.blkdef.params
    assert not macro.unsupported_lines
    assert any('Ki1' in definition.internals for definition in circuit.blkdefs)


@pytest.mark.parametrize('filename', ['nine_bus_load_flow.dgs', 'nine_bus_avr_mag_a.dgs', 'nine_bus_avr_scpt.dgs'])
def test_native_machine_cases_have_complete_equilibrium_and_first_step(filename):
    result = auditor.audit_one(ADDITIONAL / filename, run_step=True)
    assert result['status'] == 'complete', result
    assert result['equilibrium']['max_state_residual'] <= 1e-6
    assert len(result['assignments']) == 3
    assert all(row['states'] >= 5 for row in result['assignments'])
    assert result['stages']['first_step']['converged']


@pytest.mark.parametrize('value,expected', [(-.001,1.), (0.,1.), (.001,.002), (.999,1.998), (1.,3.), (1.001,3.)])
def test_repeated_lookup_knots_match_native_measurement(value, expected):
    pass
    from VeraGridEngine.Utils.Symbolic.symbolic import Var
    argument = Var('x')
    expression = linear_lookup_expression(argument, [[0.,1.], [0.,0.], [1.,2.], [1.,3.]])
    assert expression.eval_uid({argument.uid: value}) == pytest.approx(expected, abs=3e-7)


def test_external_current_reference_rotates_injection():
    import math
    pass
    block = build_dgs_elmgenstat_block(100., 25., external_reference=True)
    values = {var.uid: value for var, value in zip(block.in_vars, [1.,0.,.8,-.4,0.,1.])}
    values.update({var.uid: value for var,value in zip(block.out_vars, [.1,-.2,.4,-.8,1.,0.,.4,.8])})
    assert max(abs(eq.eval_uid(values)) for eq in block.algebraic_eqs) < 1e-12


def test_composite_parallel_aggregation_preserves_static_power_and_original_source():
    pass
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit
    from VeraGridEngine.Devices.Substation.bus import Bus
    from VeraGridEngine.basic_structures import Logger
    source=dgs_dev.ElmGenstat();source.ID='source';source.loc_name='source';source.ngnum=3
    source.pgini=.1;source.qgini=.03;source.sgn=.25;source.cCategory='HVDC Terminal'
    source.outserv=0;source.usetp=1.
    frame=dgs_dev.ElmComp();frame.pelm=['source']
    native=DgsCircuit();native.elmgenstats=[source];native.elmcomps=[frame]
    grid=MultiCircuit();bus=Bus(name='bus');grid.add_bus(bus)
    add_elmgenstat_devices(native, grid, {'source':[0]}, False, Logger(), {}, {}, aggregate_native_sources=True)
    assert len(grid.generators)==1
    host=grid.generators[0]
    assert host.idtag=='source' and host.P==pytest.approx(.3) and host.Snom==pytest.approx(.75)
    assert source.ngnum==3 and source.pgini==.1 and source.sgn==.25


@pytest.mark.parametrize('mode,base', [(0,1.), (1,12.255), (2,23.22)])
@pytest.mark.parametrize('orientation,sign', [(0,-1.), (1,1.), (2,1.)])
def test_native_genstat_power_meter_units_orientation_and_custom_q_alias(mode, base, orientation, sign):
    pass

    from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit
    from VeraGridEngine.Utils.Symbolic.block import Block
    from VeraGridEngine.Utils.Symbolic.symbolic import Var
    from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref
    p, q = Var('P'), Var('Q')
    source = StaticGenerator()
    source.rms_model = Block(external_mapping={Ref.P:p, Ref.Q:q})
    native = dgs_dev.ElmGenstat(); native.sgn=.215; native.ngnum=57
    meter = dgs_dev.StaPqmea(); meter.i_mode=mode; meter.i_orient=orientation; meter.Snom=23.22
    expressions = build_power_alias_expressions(meter, ['MX_P','MX_Q'], source, 0, 100.,
                                                MultiCircuit(), source, native_source=native)
    values = {p.uid:.0502450668, q.uid:.0044460077}
    assert expressions['MX_P'].eval_uid(values) == pytest.approx(sign*5.02450668/base)
    assert expressions['MX_Q'].eval_uid(values) == pytest.approx(sign*.44460077/base)


@pytest.mark.parametrize('resistance,reactance', [(0.,0.), (.8,1.8)])
def test_native_ac_voltage_source_preserves_setpoint_and_ohmic_impedance(resistance, reactance):
    import math
    pass

    from VeraGridEngine.Devices.multi_circuit import MultiCircuit
    from VeraGridEngine.Devices.Substation.bus import Bus
    from VeraGridEngine.basic_structures import Logger
    native = DgsCircuit(); source=dgs_dev.ElmVac(); native.elmvacs=[source]
    source.ID='vac'; source.loc_name='AC source'; source.itype=0
    source.usetp=1.03; source.phisetp=12.; source.R1=resistance; source.X1=reactance
    grid=MultiCircuit(); bus=Bus(name='terminal',Vnom=20.); grid.add_bus(bus)
    add_elmvac_loads(native,grid,{'vac':[0]},Logger(),{}, {})
    voltage_source=grid.external_grids[0]
    assert voltage_source.Vm == pytest.approx(1.03)
    assert voltage_source.Va == pytest.approx(math.radians(12.))
    assert len(grid.series_reactances) == int(bool(resistance or reactance))
    if grid.series_reactances:
        impedance=grid.series_reactances[0]
        assert impedance.R == pytest.approx(resistance/4.)
        assert impedance.X == pytest.approx(reactance/4.)
        assert impedance.bus_from is voltage_source.bus and impedance.bus_to is bus


def test_inactive_external_grid_does_not_control_load_flow_voltage():
    import numpy as np
    import VeraGridEngine.api as gce
    from VeraGridEngine.enumerations import ExternalGridMode
    grid=gce.MultiCircuit(); first=gce.Bus(name='source'); second=gce.Bus(name='load')
    grid.add_bus(first); grid.add_bus(second)
    grid.add_line(gce.Line(bus_from=first,bus_to=second,r=.01,x=.1))
    grid.add_load(second,gce.Load(P=5.,Q=2.))
    grid.add_external_grid(first,gce.ExternalGrid(Vm=1.02,mode=ExternalGridMode.VD))
    inactive=gce.ExternalGrid(Vm=1.4,mode=ExternalGridMode.VD,active=False)
    grid.add_external_grid(second,inactive)
    with_inactive=gce.power_flow(grid)
    grid.delete_external_grid(inactive)
    without_inactive=gce.power_flow(grid)
    assert with_inactive.converged and without_inactive.converged
    np.testing.assert_allclose(with_inactive.voltage,without_inactive.voltage,atol=1e-9)


@pytest.mark.parametrize('connected',[0,2])
def test_discrete_native_shunt_includes_off_and_retains_connected_units(connected):
    pass

    from VeraGridEngine.Devices.Substation.bus import Bus
    from VeraGridEngine.basic_structures import Logger
    from VeraGridEngine.enumerations import ShuntControlMode
    source=dgs_dev.ElmShnt(); source.ID='bank'; source.ncapx=4; source.ncapa=connected
    source.i_cont=0; source.iswitch=0; source.shtype=2; source.ctech=1
    source.qcapn=.5; source.qtotn=.5*connected; source.ushnm=20.; source.outserv=0
    _,bank=convert_dgs_to_controllable_shunt_from_elmshnt(source,{'bank':[0]},[Bus(Vnom=20.)],Logger(),{}, {},50.)
    assert bank.step==connected and bank.B==pytest.approx(.5*connected)
    assert list(bank.b_steps)==pytest.approx([0.,.5,.5,.5,.5])
    assert bank.control_mode is ShuntControlMode.Locked


@pytest.mark.parametrize('file', ['genstat_reactive_complete.dgs','genstat_voltage_reactive_complete.dgs'])
def test_complete_native_graph_retains_auxiliary_equations_and_both_plls(file):
    from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
    from VeraGridEngine.enumerations import DynamicSimulationMode
    from VeraGridEngine.basic_structures import Logger
    logger=Logger()
    grid=dgs_to_circuit(str(DATA/'native_genstat_graph_pf2024'/file),use_dynamic_information=True,
                        dynamic_simulation_mode=DynamicSimulationMode.RMS,logger_=logger)
    assert len(grid.static_generators)==1
    model=grid.static_generators[0].rms_model
    blocks=model.get_all_blocks()
    plls=[block for block in blocks if block.name.startswith('Phase meter ')]
    assert len(plls)==2 and all(len(block.state_vars)==2 for block in plls)
    controller=next(block for block in blocks if block.name=='PQ_ctrl_DSL')
    assert any(any(variable.name.endswith('__Aux') for variable in equation.get_vars())
               for equation in controller.algebraic_eqs)
    assert not any('DGS native RMS meter' in entry.msg for entry in logger.entries)


@pytest.mark.parametrize('file', ['genstat_reactive_complete.dgs','genstat_voltage_reactive_complete.dgs'])
def test_complete_native_genstat_graph_equilibrium_and_first_step(file):
    result=auditor.audit_one(DATA/'native_genstat_graph_pf2024'/file,run_step=True)
    assert result['status']=='complete', result
    assert result['equilibrium']['max_state_residual'] <= 1e-6
    assert result['stages']['first_step']['converged']
    assert result['assignments'][0]['states'] == 25


@pytest.mark.parametrize('control,expected', [(0.,-3.),(1.,3.)])
def test_native_switch_ordinary_pin_zero_is_control(control,expected):

    pass
    native=DgsCircuit(); switch=dgs_dev.BlkSwt(); switch.ID='switch'
    for index,name in enumerate(['control','positive','negative']):
        cable=dgs_dev.BlkSig(); cable.ID=str(index); cable.loc_name=name
        cable.pnodto='switch'; cable.inodto=index; cable.iconto=0
        native.blksigs.append(cable)
    block,_,_,_=build_graphical_switch_block(switch,native)
    expression=block.post_init_seed_eqs[block.out_vars[0]]
    assert expression.eval(control=control,positive=3.,negative=-3.)==pytest.approx(expected)


@pytest.mark.parametrize('denominator,expected',[(0.,2e6),(4.,.5),(-4.,-.5)])
def test_interpreted_dsl_division_uses_native_zero_denominator_replacement(denominator,expected):

    definition=dgs_dev.BlkDef(); definition.ID='division'; definition.inputs=['n','d']
    definition.outputs=['result']; definition.equations_raw=['result=n/d']
    native=DgsCircuit(); native.blkdefs=[definition]
    parsed=parse_dgs_block_definitions_from_circuit(native)['division']
    assert parsed.algebraic_rhs['result'].eval_uid({parsed.symbol_table['n'].uid:2.,
                                                  parsed.symbol_table['d'].uid:denominator})==pytest.approx(expected)


@pytest.mark.parametrize("filename", ("genstat_reactive_complete.dgs", "genstat_voltage_reactive_complete.dgs"))
def test_import_keeps_meter_derived_setpoint_held_and_connected_commands_live(filename: str) -> None:
    """Import held meter-derived references without freezing live commands.

    :param filename: Native controller graph with exact measurement connections.
    :return: None.
    """
    grid: MultiCircuit = dgs_to_circuit(
        str(DATA / "native_genstat_graph_pf2024" / filename),
        use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS)
    host: StaticGenerator = grid.static_generators[0]
    blocks: list[Block] = host.rms_model.get_all_blocks()
    held: dict[int, Expr] = dict((variable.uid, expression)
                               for block in blocks for variable, expression in block.event_dict.items())
    reference: Var = next(variable for block in blocks for variable in block.event_dict
                          if variable.name == "PFref")
    measurement_uids: set[int] = set(variable.uid for block in blocks
                                     if block.name.startswith("Power meter") for variable in block.out_vars)
    assert measurement_uids.intersection(variable.uid for variable in held[reference.uid].get_vars())
    commands: set[int] = set(variable.uid for block in blocks for variable in block.algebraic_vars
                             if variable.name in ("PTOT_INV", "QTOT_INV"))
    assert len(commands) == 2
    assert commands.isdisjoint(held)


@pytest.mark.parametrize('file', ['genstat_reactive_complete.dgs','genstat_voltage_reactive_complete.dgs'])
def test_native_genstat_connected_commands_respond_after_reference_event(file):
    import numpy as np
    import VeraGridEngine.api as gce
    from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
    from VeraGridEngine.Devices.Events.rms_event import RmsEvent
    from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
    from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
    from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
    from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
    from VeraGridEngine.enumerations import DynamicSimulationMode, VarPowerFlowReferenceType as Ref
    grid=dgs_to_circuit(str(DATA/'native_genstat_graph_pf2024'/file),use_dynamic_information=True,
                        dynamic_simulation_mode=DynamicSimulationMode.RMS)
    host=grid.static_generators[0]; blocks=host.rms_model.get_all_blocks()
    command_vars={v.uid:v for block in blocks for v in block.algebraic_vars
                  if v.name in ('PTOT_INV','QTOT_INV')}
    held_uids={v.uid for block in blocks for v in block.event_dict}
    assert len(command_vars)==2 and not set(command_vars)&held_uids
    ride_through_flags={v.uid for block in blocks for v in block.algebraic_vars if v.name=='VRT_FLAG_1'}
    assert len(ride_through_flags)==1 and not ride_through_flags&held_uids
    reference={v.uid:v for block in blocks for v in block.event_dict if v.name=='SP_QPID'}
    assert len(reference)==1
    group=RmsEventsGroup(name='Connected command event');grid.add_rms_events_group(group)
    grid.add_rms_event(RmsEvent(device=host,parameter=next(iter(reference.values())),time=.01,
                                value=.14,group=group,force_step_alignment=True))
    pf=gce.power_flow(grid,options=gce.PowerFlowOptions(tolerance=1e-9,max_iter=100,use_stored_guess=False))
    assert pf.converged
    problem=RmsProblemDae(grid=grid,options=RmsOptions(time_step=.001,simulation_time=.03,tolerance=1e-8,max_iter=100,verbose=0),pf_results=pf)
    problem.set_events_group(group)
    solver=BackEulerImplicitIntegration(problem=problem,t0=0.,t_end=.03,h=.001,max_iter=100,tolerance=1e-8)
    times,values,initialized,converged=solver.simulate()
    assert initialized and converged and np.isfinite(values).all() and times[-1]==pytest.approx(.03)
    # Only the reactive-control case selects SP_QPID. The voltage-control case
    # still proves that changing an unused reference does not break the DAE.
    if file=='genstat_reactive_complete.dgs':
        q_index=problem.uid2idx_vars[host.rms_model.external_mapping[Ref.Q].uid]
        assert values[-1,q_index]-values[0,q_index]>1e-5


@pytest.mark.parametrize('file', ['hvdc_vsc_v3_complete_static_dynamic.dgs'])
def test_other_native_models_do_not_hold_solved_control_signals(file):
    from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
    from VeraGridEngine.enumerations import DynamicSimulationMode
    from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
    grid=dgs_to_circuit(str(DATA/file),use_dynamic_information=True,
                        dynamic_simulation_mode=DynamicSimulationMode.RMS)
    checked=0
    for device in grid.get_all_elements_iter():
        if not hasattr(device,'rms_model') or device.rms_model.empty():
            continue
        blocks=device.rms_model.get_all_blocks()
        solved={variable.uid for block in blocks for variable in block.state_vars}
        for block in blocks:
            for equation in block.algebraic_eqs:
                if isinstance(equation,BinOp) and equation.op=='-' and isinstance(equation.left,Var):
                    solved.add(equation.left.uid)
        held={variable.uid for block in blocks for variable in block.event_dict}
        assert not solved&held, device.name
        checked+=1
    assert checked>0
