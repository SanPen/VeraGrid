# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""Direct PSS/E 35.2 renewable electrical and plant record layouts."""

import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord
from VeraGridEngine.IO.raw.versioned.v33.dyr import RawDyrV33
from VeraGridEngine.IO.raw.versioned.v34.dyr import RawDyrV34


def test_version33_wt3_records_preserve_activs_fields() -> None:
    """Parse one complete Type 3 wind assignment from each ACTIVS record layout.

    :return: None.
    """
    source: str = (
        "14762 'WT3G1' 1 3 .8 30 0 .1 2.75 /\n"
        "14762 'WT3E1' 1 0 1 1 0 0 0 .15 18 5 0 .05 3 .6 1.12 .04 .436 -.436 1.7 "
        ".02 .45 -.45 60 .1 .9 1.1 40 .5 1.45 .05 .05 1 .69 .78 .98 1.12 .74 1.2 /\n"
        "14762 'WT3T1' 1 1.25 4.95 0 .007 21.98 0 1.8 2.3 /\n"
        "14762 'WT3P1' 1 .3 150 25 3 30 0 27 10 1 /\n"
    )
    records: tuple[DyrRecord, ...] = parse_dyr(source, version=33).records
    assert len(records) == 4
    assert all(record.status is RecordStatus.VALID for record in records)
    assert all(record.bus.number == 14762 and record.equipment_id == '1' for record in records)
    assert records[0].icons == (3,)
    assert tuple(parameter.name for parameter in records[0].parameters) == ('XEQ', 'KPLL', 'KIPLL', 'PLLMAX', 'PRATED')
    assert records[1].icons == (0, 1, 1, 0, 0, '0')
    assert len(records[1].parameters) == 31
    assert records[1].parameters[0].name == 'TFV' and records[1].parameters[0].value == .15
    assert records[1].parameters[-1].name == 'WP100' and records[1].parameters[-1].value == 1.2
    assert tuple(parameter.value for parameter in records[2].parameters) == (1.25, 4.95, 0., .007, 21.98, 0., 1.8, 2.3)
    assert tuple(parameter.value for parameter in records[3].parameters) == (.3, 150., 25., 3., 30., 0., 27., 10., 1.)


def test_version33_wt3e1_preserves_transformer_circuit_identifier() -> None:
    """Keep the transformer circuit ID, including quoted leading zeros.

    :return: None.
    """
    source: str = (
        "52 'WT3E1' '1' 52 -1 2 51 52 '01' .15 18 5 0 .05 3 .6 1.12 .04 .436 -.436 1.12 "
        ".02 .45 -.45 60 .1 .9 1.1 40 .5 1.45 .05 .05 1 .69 .78 .98 1.12 .74 1.2 /"
    )
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    assert record.status is RecordStatus.VALID
    assert record.icons == (52, -1, 2, 51, 52, '01')
    assert len(record.parameters) == 31


def test_version33_wt4_preserves_converter_and_control_fields() -> None:
    """Keep the complete converter and electrical-control record layouts.

    :return: None.
    """
    source: str = (
        "15 'WT4G1' 1 .02 .02 .85737 .898853 1.111951 1.12 2 10 .02 /\n"
        "15 'WT4E1' 1 5 0 1 0 .15 18 5 .05 .1 0 .08 .47 -.47 1.1 "
        "0 .5 -.5 .05 .1 .9 1.1 120 .05 .05 1.7 1.11 1.11 /\n"
    )
    records: tuple[DyrRecord, ...] = parse_dyr(source, version=33).records
    assert len(records) == 2
    assert all(record.status is RecordStatus.VALID for record in records)
    assert records[0].icons == ()
    assert len(records[0].parameters) == 9
    assert records[0].parameters[0].name == 'TIQCMD'
    assert records[0].parameters[-1].value == .02
    assert records[1].icons == (5, 0, 1, 0)
    assert len(records[1].parameters) == 23
    assert records[1].parameters[0].name == 'TFV'
    assert records[1].parameters[-1].name == 'IQHL'
    assert records[1].parameters[-1].value == 1.11


@pytest.mark.parametrize('source', (
    "1 'WT4G1' '01' .02 .02 .4 .9 1.1 1.2 2 10 /",
    "1 'WT4E1' '01' 0 0 1 0 .15 18 5 /",
))
def test_version33_wt4_rejects_truncated_records(source: str) -> None:
    """Truncated WT4 records cannot be mistaken for complete model data.

    :param source: Incomplete wind-model record.
    :return: None.
    """
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    assert record.status is RecordStatus.INVALID


@pytest.mark.parametrize('source', (
    "1 'WT3G1' '01' 3 .8 30 0 .1 /",
    "1 'WT3E1' '01' 0 1 1 0 0 0 .15 /",
    "1 'WT3T1' '01' 1.25 4.95 0 .007 21.98 0 1.8 /",
    "1 'WT3P1' '01' .3 150 25 3 30 0 27 10 /",
))
def test_version33_wt3_rejects_incomplete_records(source: str) -> None:
    """Reject truncated assignments instead of silently shifting fields.

    :param source: Incomplete wind-model record.
    :return: None.
    """
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    assert record.status is RecordStatus.INVALID


def test_reeca1_direct_schema_preserves_six_icons_and_45_constants() -> None:
    """Retain the full electrical-control data sheet in its documented order.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 46))
    source: str = "1 'REECA1' '01' 0 0 0 1 0 1 " + values + ' /'
    record: DyrRecord = parse_dyr(source, version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert record.icons == (0, 0, 0, 1, 0, 1)
    assert len(record.parameters) == 45
    assert record.parameters[0].name == 'VDIP'
    assert record.parameters[24].name == 'DPMIN'
    assert record.parameters[44].name == 'IP4'
    assert RawDyrV33().get_model_schema('REECA1') is not None
    assert RawDyrV34().get_model_schema('REECA1') is None


def test_wtdta1_direct_schema_preserves_five_shaft_constants() -> None:
    """Retain the 35.2 drive-train record without promoting its binding.

    :return: None.
    """
    record: DyrRecord = parse_dyr("1 'WTDTA1' '01' 4.0 0.1 0.25 2.0 1.0 /", version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'H', 'DAMP', 'HTFRAC', 'FREQ1', 'DSHAFT',
    )
    assert RawDyrV33().get_model_schema('WTDTA1') is None
    assert RawDyrV34().get_model_schema('WTDTA1') is None
    short_record: DyrRecord = parse_dyr("1 'WTDTA1' '01' 4.0 0.1 0.25 2.0 /", version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wt12t1_direct_schema_preserves_type_1_2_shaft_constants() -> None:
    """Keep the 35.2 Type 1/2 shaft separate from the Type 3/4 sheet.

    :return: None.
    """
    record: DyrRecord = parse_dyr("1 'WT12T1' '01' 4.0 0.1 0.25 2.0 1.0 /", version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'H', 'DAMP', 'HTFRAC', 'FREQ1', 'DSHAFT',
    )
    assert RawDyrV33().get_model_schema('WT12T1') is None
    assert RawDyrV34().get_model_schema('WT12T1') is None
    short_record: DyrRecord = parse_dyr("1 'WT12T1' '01' 4.0 0.1 0.25 2.0 /", version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wt1g1_direct_schema_preserves_type_1_machine_constants() -> None:
    """Retain the ten 35.2 induction-machine fields before source binding.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 11))
    record: DyrRecord = parse_dyr("1 'WT1G1' '01' " + values + ' /', version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'TPO', 'TPPO', 'X', 'XP', 'XPP', 'XL', 'E1', 'SE1', 'E2', 'SE2',
    )
    assert RawDyrV33().get_model_schema('WT1G1') is None
    assert RawDyrV34().get_model_schema('WT1G1') is None
    short_record: DyrRecord = parse_dyr("1 'WT1G1' '01' " +
                                        ' '.join(str(index) for index in range(1, 10)) + ' /', version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wt2g1_direct_schema_preserves_type_2_machine_curve() -> None:
    """Retain all 19 Type 2 machine and power-slip curve fields.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 20))
    record: DyrRecord = parse_dyr("1 'WT2G1' '01' " + values + ' /', version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'XA', 'XM', 'X1', 'R_ROT_MACH', 'R_ROT_MAX', 'E1', 'SE1', 'E2', 'SE2',
        'POWER_REF_1', 'POWER_REF_2', 'POWER_REF_3', 'POWER_REF_4', 'POWER_REF_5',
        'SLIP_1', 'SLIP_2', 'SLIP_3', 'SLIP_4', 'SLIP_5',
    )
    assert RawDyrV33().get_model_schema('WT2G1') is None
    assert RawDyrV34().get_model_schema('WT2G1') is None
    short_record: DyrRecord = parse_dyr("1 'WT2G1' '01' " +
                                        ' '.join(str(index) for index in range(1, 19)) + ' /', version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wt2e1_direct_schema_preserves_rotor_resistance_controls() -> None:
    """Retain the six 35.2 controller CONs in documented order.

    :return: None.
    """
    record: DyrRecord = parse_dyr("1 'WT2E1' '01' .05 .05 1.0 1.0 .2 0.0 /", version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'TSP', 'TPE', 'TI', 'KP', 'ROTRV_MAX', 'ROTRV_MIN',
    )
    assert RawDyrV33().get_model_schema('WT2E1') is None
    assert RawDyrV34().get_model_schema('WT2E1') is None
    short_record: DyrRecord = parse_dyr("1 'WT2E1' '01' .05 .05 1.0 1.0 .2 /", version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wtara1_direct_schema_preserves_pitch_constants() -> None:
    """Keep the 35.2 aerodynamic record inspectable without conversion.

    :return: None.
    """
    record: DyrRecord = parse_dyr("1 'WTARA1' '01' 0.007 2.0 /", version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == ('KA', 'THETA0')
    assert RawDyrV33().get_model_schema('WTARA1') is None
    assert RawDyrV34().get_model_schema('WTARA1') is None
    short_record: DyrRecord = parse_dyr("1 'WTARA1' '01' 0.007 /", version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wt12a1_direct_schema_preserves_pseudo_governor_constants() -> None:
    """Keep the 35.2 Type 1/2 controller record in source order.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 9))
    record: DyrRecord = parse_dyr("1 'WT12A1' '01' " + values + ' /', version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'DROOP', 'KP', 'TI', 'T1', 'T2', 'TP', 'LIMMAX', 'LIMMIN',
    )
    assert RawDyrV33().get_model_schema('WT12A1') is None
    assert RawDyrV34().get_model_schema('WT12A1') is None
    short_record: DyrRecord = parse_dyr("1 'WT12A1' '01' " +
                                        ' '.join(str(index) for index in range(1, 8)) + ' /', version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wt12a1u_b_user_wrapper_preserves_active_stall_allocation() -> None:
    """Keep the 35.2 active-stall wrapper distinct from direct WT12A1.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 15))
    source: str = "1 'USRMDL' '01' 'WT12A1U_B' 105 0 1 14 3 2 0 " + values + ' /'
    record: DyrRecord = parse_dyr(source, version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert record.user_schema is not None
    assert record.icons == (0,)
    assert tuple(parameter.name for parameter in record.parameters) == (
        'TR', 'RMAX', 'RMIN', 'T0', 'PMIN', 'PSET', 'VT1', 'T1',
        'VT2', 'T2', 'VT3', 'T3', 'VT4', 'T4',
    )
    assert parse_dyr(source.replace('105 0 1 14 3 2', '105 0 1 14 3 3'),
                     version=35).records[0].status is RecordStatus.INVALID
    assert parse_dyr(source.replace(' 14 3 2 0 ', ' 14 3 2 '),
                     version=35).records[0].status is RecordStatus.INVALID
    assert parse_dyr(source, version=33).records[0].user_schema is None
    assert parse_dyr(source, version=34).records[0].user_schema is None


def test_wtpta1_direct_schema_preserves_pitch_limits() -> None:
    """Retain the ten 35.2 Type 3 pitch constants in source order.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 11))
    record: DyrRecord = parse_dyr("1 'WTPTA1' '01' " + values + ' /', version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'KIW', 'KPW', 'KIC', 'KPC', 'KCC', 'TP', 'TETAMAX', 'TETAMIN', 'RTETAMAX', 'RTETAMIN',
    )
    assert RawDyrV33().get_model_schema('WTPTA1') is None
    assert RawDyrV34().get_model_schema('WTPTA1') is None
    short_record: DyrRecord = parse_dyr("1 'WTPTA1' '01' " +
                                        ' '.join(str(index) for index in range(1, 10)) + ' /', version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


def test_wttqa1_direct_schema_preserves_tflag_and_turbine_rating() -> None:
    """Retain all fifteen torque constants and the source mode selector.

    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 16))
    record: DyrRecord = parse_dyr("1 'WTTQA1' '01' 0 " + values + ' /', version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert record.icons == (0,)
    assert len(record.parameters) == 15
    assert record.parameters[0].name == 'KPP'
    assert record.parameters[-1].name == 'TRATE'
    assert RawDyrV33().get_model_schema('WTTQA1') is None
    assert RawDyrV34().get_model_schema('WTTQA1') is None
    short_record: DyrRecord = parse_dyr("1 'WTTQA1' '01' 0 " +
                                        ' '.join(str(index) for index in range(1, 15)) + ' /', version=35).records[0]
    assert short_record.status is RecordStatus.INVALID


@pytest.mark.parametrize('model', ('REPCA1', 'REPCTA1'))
def test_plant_control_schema_retains_quoted_branch_id(model: str) -> None:
    """Keep type-3 and type-4 plant records distinct with the same layout.

    :param model: Source model name for the plant-control command path.
    :return: None.
    """
    values: str = ' '.join(str(index) for index in range(1, 28))
    source: str = "1 '" + model + "' '01' 2 3 4 '02' 1 1 0 " + values + ' /'
    record: DyrRecord = parse_dyr(source, version=35).records[0]
    assert record.status is RecordStatus.VALID
    assert record.icons == (2, 3, 4, '02', 1, 1, 0)
    assert len(record.parameters) == 27
    assert record.parameters[0].name == 'TFLTR'
    assert record.parameters[26].name == 'DUP'
    assert RawDyrV33().get_model_schema(model) is None
    assert RawDyrV34().get_model_schema(model) is None


def test_renewable_control_records_reject_missing_tail_constants() -> None:
    """Reject short records before any control assembly can use them.

    :return: None.
    """
    short_reeca: str = "1 'REECA1' '01' 0 0 0 1 0 1 " + ' '.join(str(index) for index in range(1, 45)) + ' /'
    short_repca: str = "1 'REPCA1' '01' 2 3 4 '02' 1 1 0 " + ' '.join(str(index) for index in range(1, 27)) + ' /'
    assert parse_dyr(short_reeca, version=35).records[0].status is RecordStatus.INVALID
    assert parse_dyr(short_repca, version=35).records[0].status is RecordStatus.INVALID


@pytest.mark.parametrize('version', (33, 34, 35, 36))
@pytest.mark.parametrize(('model', 'icons', 'count', 'last_fields'), (
    ('REGCAU1', '1', 14, ('IQRMAX', 'IQRMIN', 'ACCEL')),
    ('REECBU1', '0 0 1 1 0', 25, ('PMIN', 'IMAX', 'TPORD')),
    ('REECCU1', '0 1 1 0 0', 45, ('T', 'SOCINI', 'SOCMAX', 'SOCMIN')),
))
def test_direct_renewable_user_names_retain_all_fields(
        model: str, icons: str, count: int, last_fields: tuple[str, ...], version: int) -> None:
    """Direct renewable names preserve selectors, ordering, and every CON."""
    constants: str = ' '.join(str(value) for value in range(1, count + 1))
    record: DyrRecord = parse_dyr("5 '" + model + "' '01' " + icons + ' ' + constants + ' /', version=version).records[0]
    assert record.status is RecordStatus.VALID
    assert record.bus.number == 5 and record.equipment_id == '01'
    assert record.icons == tuple(int(value) for value in icons.split())
    assert len(record.parameters) == count
    assert tuple(parameter.name for parameter in record.parameters[-len(last_fields):]) == last_fields
    assert tuple(parameter.value for parameter in record.parameters) == tuple(float(value) for value in range(1, count + 1))


@pytest.mark.parametrize(('model', 'icons', 'count'), (
    ('REGCAU1', '1', 14), ('REECBU1', '0 0 1 1 0', 25), ('REECCU1', '0 1 1 0 0', 45),
))
def test_version33_direct_renewable_user_names_reject_malformed_numbers(
        model: str, icons: str, count: int) -> None:
    """An extra decimal point remains an invalid source token, not a repaired value."""
    constants: list[str] = [str(value) for value in range(1, count + 1)]
    constants[-2] = '1.82.'
    document = parse_dyr("5 '" + model + "' '01' " + icons + ' ' + ' '.join(constants) + ' /', version=33)
    record: DyrRecord = document.records[0]
    assert record.status is RecordStatus.INVALID
    assert any(token.text == '1.82.' for token in record.tokens)
    assert '1.82.' in str(document.logger)


def test_direct_reeccu1_requires_a_converter() -> None:
    """A recognized controller without its converter remains unresolved."""
    case = make_raw_case()
    case.REV = 33
    constants = ' '.join(str(value) for value in range(1, 46))
    assert case.add_auxiliary(parse_dyr("1 'REECCU1' '01' 0 1 1 0 0 " + constants + ' /', version=33))
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert len(case.conversion_report.entries) == 1
    assert case.conversion_report.entries[0].status is PsseConversionStatus.UNRESOLVED


def test_direct_regcau1_later_release_is_parsed_but_not_activated() -> None:
    """An inherited parse layout does not imply a verified later-release conversion."""
    case = make_raw_case()
    case.REV = 35
    source: str = (
        "1 'REGCAU1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
        "1 'REECA1' '01' 0 0 0 0 0 0 .85 1.15 .033333 0 0 5 1.1 -1.1 0 0 0 .5 "
        "0 .436 -.436 1.1 .9 0 .1 18 5 0 .033333 99 -99 1 0 1.3 0 "
        ".1 1 1 1 0 0 0 0 .1 1 1 1 0 0 0 0 /\n"
    )
    document = parse_dyr(source, version=35)
    assert all(record.status is RecordStatus.VALID for record in document.records)
    assert case.add_auxiliary(document)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status is PsseConversionStatus.UNSUPPORTED for entry in case.conversion_report.entries)
