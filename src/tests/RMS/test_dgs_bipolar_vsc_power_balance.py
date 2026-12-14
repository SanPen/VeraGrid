"""A native three-terminal VSC contributes each DC pole power exactly once."""

from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_adapter_block_from_native_dgs import build_dgs_elmvsc_block, build_dgs_elmvsc_two_level_block
from VeraGridEngine.IO.dgs.parser.dynamics.models.dgs_vsc_interfaces import add_native_vsc_dc_pole_powers


import pytest



from VeraGridEngine.Simulations.Rms.problems.rms_terminal_power_assembly import resolve_rms_mapped_power_references
from VeraGridEngine.enumerations import VarPowerFlowReferenceType


@pytest.mark.parametrize('mmc',[False,True])
def test_bipolar_converter_conserves_aggregate_power_and_owns_three_buses(mmc):
    if mmc:
        block = build_dgs_elmvsc_block(100.,450.,110.,150.,225.,300.,50.,.01,.1)
    else:
        block = build_dgs_elmvsc_two_level_block(100.,450.,110.,150.,225.,.01,.1)
    add_native_vsc_dc_pole_powers(block,1.5)
    positive = block.external_mapping[VarPowerFlowReferenceType.Vf_dc]
    negative = block.external_mapping[VarPowerFlowReferenceType.Vt_dc]
    current = block.external_mapping[VarPowerFlowReferenceType.Idc]
    total = block.external_mapping[VarPowerFlowReferenceType.Pf]
    pp = block.external_mapping[VarPowerFlowReferenceType.Pfp_vsc]
    pn = block.external_mapping[VarPowerFlowReferenceType.Pfn_vsc]
    values = {positive.uid:1.2,negative.uid:-.8,current.uid:2.,total.uid:4.8}
    values[pp.uid] = block.init_eqs[pp].eval_uid(values)
    values[pn.uid] = block.init_eqs[pn].eval_uid(values)
    assert values[pp.uid] == pytest.approx(2.4)
    assert values[pn.uid] == pytest.approx(2.4)
    assert values[pp.uid]+values[pn.uid] == pytest.approx(values[total.uid])
    assert block.init_eqs[current].eval_uid(values) == pytest.approx(2.)
    entries = resolve_rms_mapped_power_references(block,bus_from_index=0,bus_to_index=2,
                                                 bus_from_is_dc=True,bus_to_is_dc=False,
                                                 bus_dc_negative_index=1)
    assert [entry.bus_index for entry in entries] == [0,1,2]
    assert entries[0].active_power is pp and entries[1].active_power is pn
    assert all(entry.active_power is not total for entry in entries)
    assert [entry.sign for entry in entries] == [-1.,-1.,-1.]
    assert entries[0].reactive_power is entries[1].reactive_power is None


@pytest.mark.parametrize('negative_bus',[None,0,2])
def test_bipolar_power_mapping_requires_distinct_negative_terminal(negative_bus):
    block = build_dgs_elmvsc_two_level_block(100.,450.,110.,150.,150.,.01,.1)
    add_native_vsc_dc_pole_powers(block,1.)
    with pytest.raises(ValueError,match='three distinct terminals'):
        resolve_rms_mapped_power_references(block,bus_from_index=0,bus_to_index=2,
                                           bus_from_is_dc=True,bus_to_is_dc=False,
                                           bus_dc_negative_index=negative_bus)
