# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""DSL parameter contract: declared lists define the type, instances bind by name, references by documented position.

PowerFactory 2025 User Manual, Chapter 30: order of a DSL Model's parameters (section 30.6.1.2, pages 797-798),
Block Reference fields with the same order and number as the declared lists (page 799), characteristics named
array_/oarray_/matrix_/omatrix_ (pages 765-766 and 775).
"""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.blocks.dgs_to_blocks import DgsLookupTable, ElmCompInstanceEntry, ParsedDgsBlockDefinition, UnsupportedDgsExpression, bind_elmdsl_parameter_values, build_block_from_parsed, get_elmdsl_lookup_tables, parse_dgs_block_definitions_from_circuit, reference_parameter_bindings
from VeraGridEngine.IO.dgs.parser.dynamics.models.dynamic_model_import import DynamicModelImport



import pytest

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.dgs.devices.dgs_circuit import parse_header
import VeraGridEngine.IO.dgs.devices as dgs_dev


from VeraGridEngine.basic_structures import LogEntry, Logger
from VeraGridEngine.enumerations import DynamicSimulationMode

HEADER: str = ("$$BlkDef;FID(a:40);OP(a:1);loc_name(a:80);fold_id(p);sUpLimPar:SIZEROW(i);sUpLimPar:0(a);"
               "sLowLimPar:SIZEROW(i);sLowLimPar:0(a);sParams:SIZEROW(i);sParams:0(a);sAddParam:SIZEROW(i);"
               "sAddParam:0(a);cParams(a)")
# A recompiled type: cParams drops the array and adds the limits; the declared lists are unchanged.
RECOMPILED: str = '  88;C;REEC_D;6237;1;Pmax;1;Pmin;1;Kp,oarray_vdlq,Ki;1;Iq_frz;"Kp,Ki,Pmin,Pmax"'
CONSISTENT: str = '  132;C;REEC_D;6238;1;Pmax;1;Pmin;1;Kp,oarray_vdlq,Ki;1;Iq_frz;"Kp,oarray_vdlq,Ki"'


def parse(line: str, header: str = HEADER) -> dgs_dev.BlkDef:
    """Parse one BlkDef row.

    :param line: DGS row.
    :param header: DGS table header.
    :return: Parsed definition.
    """
    return dgs_dev.BlkDef.parse_line(line=line, header_map=parse_header(header)[1])


def instance(names: list[str], values: list[float]) -> dgs_dev.ElmDsl:
    """Build one DSL Model with named values.

    :param names: parameterNames of the instance.
    :param values: params of the instance.
    :return: DSL Model.
    """
    element: dgs_dev.ElmDsl = dgs_dev.ElmDsl()
    element.ID = "DSL_FID"
    element.loc_name = "REEC_D Electrical Control Model"
    element.parameter_names = list(names)
    element.params = list(values)
    return element


def test_the_type_is_defined_by_its_declared_lists_in_the_documented_order() -> None:
    """Declared, additional, lower and upper limitation parameters; cParams never changes the contract.

    :return: None.
    """
    recompiled: dgs_dev.BlkDef = parse(RECOMPILED)
    consistent: dgs_dev.BlkDef = parse(CONSISTENT)
    for definition in (recompiled, consistent):
        interface: dgs_dev.DgsDslInterface = definition.get_dsl_interface()
        assert definition.params == list(("Kp", "oarray_vdlq", "Ki", "Iq_frz", "Pmin", "Pmax"))
        assert interface.declared_parameters == ("Kp", "oarray_vdlq", "Ki")
        assert interface.arrays == frozenset(("oarray_vdlq",))
        assert interface.scalars == frozenset(("Kp", "Ki", "Iq_frz", "Pmin", "Pmax"))
        assert interface.problems == tuple()
    assert recompiled.compiled_params == list(("Kp", "Ki", "Pmin", "Pmax"))


def test_a_compiled_list_without_declared_list_makes_the_definition_unusable() -> None:
    """Nothing is rescued from cParams: the definition carries the problem and a block built from it fails closed.

    :return: None.
    """
    definition: dgs_dev.BlkDef = parse('  7;C;Gain;;"K"', "$$BlkDef;FID(a:40);OP(a:1);loc_name(a:80);fold_id(p);cParams(a)")
    definition.outputs = list(("y",))
    definition.equations_raw = list(("y=1",))
    assert definition.params == list()
    assert definition.get_dsl_interface().problems == ("compiled parameters ['K'] without a declared list",)
    circuit: DgsCircuit = DgsCircuit()
    circuit.blkdefs.append(definition)
    parsed: ParsedDgsBlockDefinition = parse_dgs_block_definitions_from_circuit(circuit=circuit)["7"]
    with pytest.raises(UnsupportedDgsExpression, match="parameter contract"):
        build_block_from_parsed(parsed, dict())


def test_instance_values_are_bound_by_name_not_by_position() -> None:
    """Names out of declaration order bind to their own values; an undeclared name is ignored and reported.

    :return: None.
    """
    definition: dgs_dev.BlkDef = parse(RECOMPILED)
    element: dgs_dev.ElmDsl = instance(list(("T", "Pmin", "Pmax", "Ki", "Kp", "Iq_frz")),
                               list((1e-4, -1.0, 1.0, 50.0, 6.0, 0.0)))
    values, ignored, problems = bind_elmdsl_parameter_values(element=element, blkdef=definition)
    assert values == dict((("Pmin", -1.0), ("Pmax", 1.0), ("Ki", 50.0), ("Kp", 6.0), ("Iq_frz", 0.0)))
    assert ignored == ("T",)
    assert problems == tuple()


@pytest.mark.parametrize("names, values, reason", (
    (list(("Kp", "Ki", "Iq_frz", "Pmin")), list((6.0, 50.0, 0.0, -1.0)), "no value named for the scalars \\['Pmax'\\]"),
    (list(("Kp", "Ki", "Iq_frz", "Pmin", "Pmax")), list((6.0, 50.0, 0.0, -1.0)), "4 parameter values but 5"),
))
def test_an_instance_that_cannot_be_bound_by_name_fails_closed(names: list[str], values: list[float],
                                                              reason: str) -> None:
    """A declared scalar without a named value, or names and values of different length, reject the instance.

    :param names: parameterNames of the instance.
    :param values: params of the instance.
    :param reason: Expected diagnostic.
    :return: None.
    """
    definition: dgs_dev.BlkDef = parse(RECOMPILED)
    bound, ignored, problems = bind_elmdsl_parameter_values(element=instance(names, values), blkdef=definition)
    entry: ElmCompInstanceEntry = ElmCompInstanceEntry(
        slot_id="SLOT", slot_name="REEC_D", element_id="DSL_FID", element_name="REEC_D Electrical Control Model",
        element_kind="ElmDsl", element_outserv=0, type_id="88", type_name="REEC_D", parameter_values=bound,
        ignored_parameter_names=ignored, parameter_problems=problems)
    with pytest.raises(ValueError, match=reason):
        entry.require_parameter_values()


@pytest.mark.parametrize("bindings", (list(("1",)), list(("1", "oarray_vdlq", "2", "3")), list()))
def test_a_reference_binds_exactly_the_declared_parameters_by_position(bindings: list[str]) -> None:
    """Fewer or more values than the declared parameters cannot be paired by position, so the root fails closed.

    :param bindings: Parameters field of the Block Reference.
    :return: None.
    """
    child: dgs_dev.BlkDef = parse(RECOMPILED)
    child.outputs = list(("y",))
    child.equations_raw = list(("y=Kp*Ki",))
    circuit: DgsCircuit = DgsCircuit()
    circuit.blkdefs.append(child)
    parsed: ParsedDgsBlockDefinition = parse_dgs_block_definitions_from_circuit(circuit=circuit)["88"]
    reference: dgs_dev.BlkRef = dgs_dev.BlkRef()
    reference.ID = "377"
    reference.cdisName = "VDL"
    reference.upper_limit_params = list(("1.1",))
    reference.lower_limit_params = list(("-1.1",))
    reference.params = list(("1", "oarray_vdlq", "2"))
    assert reference_parameter_bindings(reference, parsed) == list(
        (("Kp", "1"), ("oarray_vdlq", "oarray_vdlq"), ("Ki", "2"), ("Pmax", "1.1"), ("Pmin", "-1.1")))
    reference.params = bindings
    with pytest.raises(ValueError, match="BlkRef 377 \\(VDL\\) binds .* Parameters values"):
        reference_parameter_bindings(reference, parsed)


def test_a_recompiled_type_still_reads_its_declared_characteristic() -> None:
    """The external characteristic is found by the declared array name, which cParams no longer lists.

    :return: None.
    """
    element: dgs_dev.ElmDsl = instance(list(), list())
    table: dgs_dev.IntMat = dgs_dev.IntMat()
    table.loc_name = "vdlq"
    table.fold_id = "DSL_FID"
    table.matrix = list((list((0.0, 0.0)), list((1.0, 1.0))))
    tables: dict[str, DgsLookupTable] = get_elmdsl_lookup_tables(element=element, blkdef=parse(RECOMPILED),
                                                                 intmats=list((table,)))
    assert list(tables) == list(("oarray_vdlq",))


@pytest.mark.parametrize("line, problem", (
    ('  9;C;Bad;;1;Pmax;0;;1;Kp,Pmax;0;;', "limitation parameter Pmax is also a declared parameter"),
    ('  9;C;Bad;;1;oarray_k;0;;1;Kp;0;;', "limitation parameter oarray_k is a characteristic"),
    ('  9;C;Bad;;0;;0;;1;Kp,Kp;0;;', "duplicate declared parameters"),
))
def test_an_inconsistent_declaration_is_reported_not_repaired(line: str, problem: str) -> None:
    """A limitation that is also a parameter, a characteristic used as a limit, or a duplicate name.

    :param line: DGS row of the definition.
    :param problem: Expected problem of its interface.
    :return: None.
    """
    problems: tuple[str, ...] = parse(line).get_dsl_interface().problems
    assert len(problems) == 1
    assert problems[0].startswith(problem)


def test_the_import_warns_about_instance_parameters_its_definition_does_not_declare() -> None:
    """One warning per DSL Model with ignored names, nested or not; a consistent instance gives none.

    :return: None.
    """
    circuit: DgsCircuit = DgsCircuit()
    circuit.blkdefs.append(parse(RECOMPILED))
    names: list[str] = list(("Kp", "Ki", "Iq_frz", "Pmin", "Pmax"))
    stale: dgs_dev.ElmDsl = instance(list(("T",)) + names, list((1e-4, 6.0, 50.0, 0.0, -1.0, 1.0)))
    stale.typ_id = "88"
    clean: dgs_dev.ElmDsl = instance(names, list((6.0, 50.0, 0.0, -1.0, 1.0)))
    clean.ID = "CLEAN_FID"
    clean.typ_id = "88"
    circuit.elmdsls.extend((stale, clean))
    logger: Logger = Logger()
    DynamicModelImport(circuit, MultiCircuit(), DynamicSimulationMode.RMS, logger)._report_ignored_instance_parameters()
    warnings: list[LogEntry] = list(entry for entry in logger.entries
                                    if "not declared by their definition" in entry.msg)
    assert len(warnings) == 1
    assert warnings[0].device == stale.loc_name
    assert warnings[0].value == "T"
