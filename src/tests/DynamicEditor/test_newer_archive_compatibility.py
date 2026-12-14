from typing import Any

import pytest
import numpy as np

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import get_bus_rms_algebraic_vars
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic.symbolic_io import BlockParser, BlockSaver, parse_expr_list
from tests.symbolic_block_roundtrip import parse_saved_blocks
from VeraGridEngine.Utils.Symbolic.explicit_initialization_symbolic import (
    build_rms_single_equation_compiler,
    init_explicit_common,
)
from VeraGridEngine.Utils.Symbolic.jit_compiler import RMSCompiler
from VeraGridEngine.enumerations import VarPowerFlowReferenceType


def test_connected_variable_preserves_stable_identity() -> None:
    """Keep separate port identities when runtime connections alias UIDs.

    :return: None.
    """
    variable: Var = Var("port", uid=10, non_mutable_uid=20)
    assert variable.uid == 10
    assert variable.non_mutable_uid == 20


def test_shared_expression_reference_restores_object_identity() -> None:
    """Resolve graph references across the equations in a persisted block.

    :return: None.
    """
    variable: Var = Var("x", uid=10)
    constant: Const = Const(2.0, uid=20)
    # The second equation references the first equation's expression object.
    records: list[dict[str, Any]] = list((
        dict(type="BinOp", op="+", uid=30, graph_id=0,
             left=dict(type="Var", uid=10), right=dict(type="Const", uid=20)),
        dict(type="ExprRef", graph_id=0),
    ))
    expressions: list[Expr] = parse_expr_list(records, dict(((20, constant),)), dict(((10, variable),)), dict())
    assert expressions[0] is expressions[1]


@pytest.mark.parametrize("reference_format", (False, True))
def test_parameter_constants_accept_both_archive_formats(reference_format: bool) -> None:
    """Accept both copied numeric values and constant-reference records.

    :param reference_format: Whether to use the newer expression representation.
    :return: None.
    """
    factory: VarFactory = VarFactory()
    parameter: Var = factory.add_var("parameter")
    constant: Const = factory.add_const(3.5)
    block: Block = Block(parameters=dict(((parameter, constant),)), init_values=dict(((parameter, constant),)))
    saver: BlockSaver = BlockSaver(factory)
    saver.save_block(block)
    record: dict[str, Any] = saver.get_blocks()[block.uid]
    if reference_format:
        for field in ("parameters", "init_values"):
            record[field] = list((dict(var=parameter.uid, expr=dict(type="Const", uid=constant.uid)),))
    else:
        pass
    parser: BlockParser = BlockParser(factory)
    restored: Block = parse_saved_blocks(parser=parser, saver=saver, data=saver.get_blocks())[0]
    assert restored.parameters[parameter].value == 3.5
    assert restored.init_values[parameter].value == 3.5


def test_ac_bus_accepts_unused_dc_voltage_reference() -> None:
    """Treat a null DC reference as an AC bus rather than a malformed DC bus.

    :return: None.
    """
    magnitude: Var = Var("Vm")
    angle: Var = Var("Va")
    bus: Block = Block(external_mapping=dict((
        (VarPowerFlowReferenceType.Vdc, None),
        (VarPowerFlowReferenceType.Vm, magnitude),
        (VarPowerFlowReferenceType.Va, angle),
    )))
    assert get_bus_rms_algebraic_vars(bus) == (None, magnitude, angle)


def test_explicit_initialization_keeps_resolved_load_baseline() -> None:
    """Keep the numeric API baseline when a template declares Const(None).

    :return: None.
    """
    parameter: Var = Var("Pl0")
    model: Block = Block(event_dict=dict(((parameter, Const(None)),)))
    equations: list[Expr] = list((Const(-9.67),))
    # The current initialization API receives resolved operating-point values
    # in its UID-keyed seed store; the equation list is writeback storage.
    initial_events: dict[int, float | int | complex | None] = dict(((parameter.uid, -9.67),))
    compiler: RMSCompiler = RMSCompiler(
        variables=list(), diff_vars=list(), v_params=list((parameter,)),
        c_params=list(), compiler_names_dict=dict())
    # No equation compilation is needed for this constant, but initialization
    # uses the same typed compiler wrapper as the real RMS workflow.
    init_explicit_common(
        mdl=model, sys_vars=dict(), sys_diff_vars=dict(),
        variable_parameters=list((parameter,)), event_parameters_eqs=equations,
        constant_parameters=list(), init_guess=dict(),
        event_param_init_dict=initial_events, diff_init_guess=dict(),
        uid2idx_vars=dict(), uid2idx_diff=dict(), uid2idx_params=dict(),
        uid2idx_event_params=dict(((parameter.uid, 0),)),
        params_array=np.empty(0),
        compile_single_equation=build_rms_single_equation_compiler(compiler))
    assert isinstance(equations[0], Const)
    assert equations[0].value == -9.67
    assert initial_events[parameter.uid] == -9.67
    assert model.event_dict[parameter].value is None
