# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression evidence for native equipment and composite interfaces."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import ElmCompInstanceEntry
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmgenstat_block
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_native_model_workflow import NativeDgsEquipmentKind, NativeDgsEquipmentPlan, construct_native_dgs_equipment
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import apply_composite_child_interface_if_missing
from VeraGridEngine.IO.dgs.parser.graphical.dgs_graphical_interfaces import blk_sum_slot_mode



import VeraGridEngine.IO.dgs.devices as dgs_dev
from pathlib import Path
import math
import pytest
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var



DATA = Path(__file__).resolve().parents[2] / 'data/grids/DGS'


def test_output_only_child_exposes_composite_output():
    output = Var('signal')
    root = Block(name='root', children=[Block(name='source', out_vars=[output])])
    apply_composite_child_interface_if_missing(root)
    assert root.in_vars == []
    assert [v.uid for v in root.out_vars] == [output.uid]


def test_internal_output_does_not_hide_unrelated_public_output():
    internal, external, incoming = Var('internal'), Var('external'), Var('incoming')
    source = Block(name='source', in_vars=[incoming], out_vars=[internal, external])
    sink = Block(name='sink', in_vars=[internal])
    root = Block(name='root', children=[source, sink])
    apply_composite_child_interface_if_missing(root)
    assert [v.uid for v in root.out_vars] == [external.uid]


@pytest.mark.parametrize('system,equipment', [(100., 25.), (50., 200.)])
@pytest.mark.parametrize('angle', [0., .7, -1.2])
def test_genstat_power_base_and_frame_rotation(system, equipment, angle):
    block = build_dgs_elmgenstat_block(system, equipment)
    vm, active_current, reactive_current = .93, .6, -.2
    expected = [vm*active_current*equipment/system, -vm*reactive_current*equipment/system,
                vm*active_current, -vm*reactive_current, vm*math.cos(angle), vm*math.sin(angle),
                active_current*math.cos(angle)-reactive_current*math.sin(angle),
                active_current*math.sin(angle)+reactive_current*math.cos(angle)]
    values = {v.uid: x for v, x in zip(block.in_vars, [vm, angle, active_current, reactive_current])}
    values.update({v.uid: x for v, x in zip(block.out_vars, expected)})
    assert all(abs(eq.eval_uid(values)) < 1e-12 for eq in block.algebraic_eqs)


def test_genstat_angle_lag_matches_analytic_step_derivative():
    tau, angle, time = .02, .6, .03
    block = build_dgs_elmgenstat_block(100., 25., angle_delay_seconds=tau)
    targets = [math.cos(angle), math.sin(angle)]
    initial = [1., 0.]
    states = [target + (start-target)*math.exp(-time/tau) for start, target in zip(initial, targets)]
    values = {block.in_vars[1].uid: angle}
    values.update({v.uid: value for v, value in zip(block.state_vars, states)})
    for equation, start, target in zip(block.state_eqs, initial, targets):
        assert equation.eval_uid(values) == pytest.approx((target-start)*math.exp(-time/tau)/tau)


def _genstat_plan(source):
    pass
    pass
    entry = ElmCompInstanceEntry('slot', 'generator', source.ID, source.loc_name,
                                 'ElmGenstat', 0, None, None)
    return NativeDgsEquipmentPlan(NativeDgsEquipmentKind.StaticGenerator, entry)


def _construct_genstat(delay_flag, delay=.02, mode=1):
    pass
    pass
    from VeraGridEngine.Devices.Injections.generator import Generator
    source = DgsCircuit()
    source.parse_dgs(str(DATA / 'native_equipment_options_pf2024/genstat_base.dgs'))
    target = source.elmgenstats[0]
    target.iDelay, target.Tdelay, target.iSimModel = delay_flag, delay, mode
    return construct_native_dgs_equipment(_genstat_plan(target), Generator(Snom=25.), source, 100., 50.)


@pytest.mark.parametrize('flag,count', [(None, 0), (0, 0), (1, 2)])
def test_genstat_delay_is_enabled_by_selector_not_time_constant(flag, count):
    assert len(_construct_genstat(flag).state_vars) == count


@pytest.mark.parametrize('delay', [None, 0., -.01, float('inf'), float('nan')])
def test_genstat_enabled_delay_requires_valid_time_constant(delay):
    with pytest.raises(ValueError, match='positive finite Tdelay'):
        _construct_genstat(1, delay)


@pytest.mark.parametrize('mode', [3, 4, 99])
def test_controlled_genstat_does_not_silently_use_wrong_source_equations(mode):
    with pytest.raises(ValueError, match='Unsupported native ElmGenstat RMS model'):
        _construct_genstat(0, mode=mode)


@pytest.mark.parametrize('filename,flag,delay', [
    ('genstat_delay_base.dgs', 0, .01), ('genstat_delay_on.dgs', 1, .01),
    ('genstat_delay_20ms.dgs', 0, .02)])
def test_native_delay_exports_preserve_enable_flag_and_time(filename, flag, delay):
    pass
    pass
    from VeraGridEngine.Devices.Injections.generator import Generator
    source = DgsCircuit()
    source.parse_dgs(str(DATA / 'native_equipment_options_pf2024' / filename))
    target = source.elmgenstats[0]
    assert target.iDelay == flag
    assert target.Tdelay == pytest.approx(delay)
    block = construct_native_dgs_equipment(_genstat_plan(target), Generator(Snom=25.), source, 100., 50.)
    assert len(block.state_vars) == 2*flag


def test_voltage_source_requires_exported_series_reactor_data():
    with pytest.raises(ValueError, match='requires exported uk and Pcu'):
        _construct_genstat(0, mode=2)


def test_missing_active_sum_columns_preserve_native_subtraction():
    pass
    block=dgs_dev.BlkSum.parse_line('sum;0;1;2;0',{'FID':0,'iInput0':1,'iInput1':2,'iInput2':3,'iInput3':4})
    assert block.iInput1_act is None
    assert [blk_sum_slot_mode(block,i) for i in range(4)]==[0,1,2,0]
    block.iInput1_act=0
    assert blk_sum_slot_mode(block,1)==0
