"""DGS RMS branch shells preserve the imported static service state."""

from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import DgsRmsPreparationReport, find_unique_rms_conduction_parameter, prepare_dgs_rms_device



import pytest

from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import (
    build_runtime_expression_from_single_rms_event,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Var


@pytest.mark.parametrize("branch_type", (Line, Transformer2W))
@pytest.mark.parametrize("active", (False, True))
def test_dgs_passive_branch_conduction_matches_static_service_state(branch_type, active):
    grid = MultiCircuit()
    bus_from = grid.add_bus(Bus(name="From", Vnom=110.0))
    bus_to = grid.add_bus(Bus(name="To", Vnom=110.0))
    branch = branch_type(bus_from=bus_from, bus_to=bus_to, active=active, r=0.01, x=0.1)
    if isinstance(branch, Transformer2W):
        grid.add_transformer2w(branch)
    else:
        grid.add_line(branch)

    prepare_dgs_rms_device(
        circuit=grid,
        device=branch,
        external_grid_source_ids=set(),
        elmgenstat_source_ids=set(),
        elmsym_source_ids=set(),
        typeless_elmlod_source_ids=set(),
        ideal_ac_connector_constraint_ids=set(),
        logger=Logger(),
        report=DgsRmsPreparationReport(),
    )

    owner, conduction = find_unique_rms_conduction_parameter(branch.rms_model)
    assert owner is not None
    assert conduction is not None
    assert float(owner.event_dict[conduction].value) == float(active)


def test_open_transformer_has_zero_terminal_power_residual_at_zero_flow():
    grid = MultiCircuit()
    bus_from = grid.add_bus(Bus(name="From", Vnom=110.0))
    bus_to = grid.add_bus(Bus(name="To", Vnom=110.0))
    transformer = grid.add_transformer2w(
        Transformer2W(bus_from=bus_from, bus_to=bus_to, active=False, r=0.01, x=0.1)
    )
    prepare_dgs_rms_device(
        circuit=grid,
        device=transformer,
        external_grid_source_ids=set(),
        elmgenstat_source_ids=set(),
        elmsym_source_ids=set(),
        typeless_elmlod_source_ids=set(),
        ideal_ac_connector_constraint_ids=set(),
        logger=Logger(),
        report=DgsRmsPreparationReport(),
    )

    owner, conduction = find_unique_rms_conduction_parameter(transformer.rms_model)
    assert owner is not None
    assert conduction is not None
    equations = owner.algebraic_eqs
    values = {variable.uid: 0.0 for equation in equations for variable in equation.get_vars()}
    for equation in equations:
        for variable in equation.get_vars():
            if variable.name in ("Vm", "m", "vtap_f", "vtap_t"):
                values[variable.uid] = 1.0
            elif variable.name == "g":
                values[variable.uid] = 1.0
            elif variable.name == "b":
                values[variable.uid] = -10.0
    voltage_magnitudes = {variable.uid for equation in equations for variable in equation.get_vars()
                          if variable.name == "Vm"}
    assert len(voltage_magnitudes) == 2
    values[next(iter(voltage_magnitudes))] = 1.05
    values[conduction.uid] = 0.0
    assert [equation.eval_uid(values) for equation in equations] == [0.0] * 4

    values[conduction.uid] = 1.0
    assert any(abs(equation.eval_uid(values)) > 0.1 for equation in equations)


def test_open_transformer_conduction_can_be_closed_by_rms_event():
    grid = MultiCircuit()
    bus_from = grid.add_bus(Bus(name="From", Vnom=110.0))
    bus_to = grid.add_bus(Bus(name="To", Vnom=110.0))
    transformer = grid.add_transformer2w(
        Transformer2W(bus_from=bus_from, bus_to=bus_to, active=False, r=0.01, x=0.1)
    )
    prepare_dgs_rms_device(
        circuit=grid,
        device=transformer,
        external_grid_source_ids=set(),
        elmgenstat_source_ids=set(),
        elmsym_source_ids=set(),
        typeless_elmlod_source_ids=set(),
        ideal_ac_connector_constraint_ids=set(),
        logger=Logger(),
        report=DgsRmsPreparationReport(),
    )
    owner, conduction = find_unique_rms_conduction_parameter(transformer.rms_model)
    assert owner is not None
    assert conduction is not None
    event = RmsEvent(device=transformer, parameter=conduction, time=0.1, value=1.0)
    time = Var("time")
    runtime = build_runtime_expression_from_single_rms_event(
        time_var=time,
        base_expression=owner.event_dict[conduction],
        event_item=event,
    )
    assert runtime.eval_uid({time.uid: 0.0}) == 0.0
    assert runtime.eval_uid({time.uid: 0.2}) == 1.0
