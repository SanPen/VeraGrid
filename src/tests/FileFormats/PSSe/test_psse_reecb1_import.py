# SPDX-License-Identifier: MPL-2.0
"""REECB1 source layout and conservative unbound conversion."""

import pytest
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


@pytest.mark.parametrize('version', (33, 34, 35, 36))
def test_reecb1_retains_ordered_selector_and_parameter_fields(version: int) -> None:
    """Preserve all source fields even before their assembly is bound."""
    record: DyrRecord = parse_dyr(
        "1 'REECB1' '01' 0 0 0 0 1 .8 1.2 0 -.05 .05 0 1 -1 0 .05 "
        ".4 -.4 1.1 .9 .2 .3 .4 .5 .02 99 -99 1 0 1.2 .02 /",
        version=version).records[0]
    assert record.status is RecordStatus.VALID
    assert record.icons == (0, 0, 0, 0, 1)
    assert len(record.constants) == 25
    assert record.parameters[0].name == 'VDIP'
    assert record.parameters[-1].name == 'TPORD'


def test_reecb1_supported_local_record_creates_assembly() -> None:
    """The reviewed fixed-Q subset is attached atomically with REGCA1."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    data: str = ("1 'REGCA1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
                 "1 'REECB1' '01' 0 0 0 0 1 .8 1.2 0 -.05 .05 0 1 -1 0 .05 "
                 ".4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 0 1.2 .02 /")
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


def test_reecb1_reactive_priority_voltage_integral_imports_with_bound() -> None:
    """The reviewed voltage PI uses a nonwindup state limit on the local current base.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    data: str = ("1 'REGCA1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
                 "1 'REECB1' '01' 0 0 1 1 0 .8 1.2 0 -.05 .05 0 1 -1 0 .05 "
                 ".4 -.4 1.1 .9 0 0 .2 1 .02 99 -99 1 0 1.2 .02 /")
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None
    assert all(entry.status is PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
    limits = [state for block in grid.generators[0].rms_template.block.get_all_blocks()
              for state in block.state_limits if state.name.startswith('Xv_REECB1_')]
    assert len(limits) == 1


@pytest.mark.parametrize('header,constants,version', (
    ('0 0 0 1 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 0 1.2 .02', 33),
    ('0 0 1 1 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 -1 0 .2 0 .02 99 -99 1 0 1.2 .02', 33),
    ('0 0 1 1 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 0 0 .2 -1 .02 99 -99 1 0 1.2 .02', 33),
    ('0 0 0 0 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 .2 1 .2 1 .02 99 -99 1 0 1.2 .02', 33),
    ('0 0 0 0 1', '.8 1.2 .02 -.05 .05 1 1 -1 1 .05 .4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 0 1.2 .02', 33),
    ('0 0 0 0 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 0 0 0 1 .02 99 -99 1 0 1.2 .02', 33),
    ('0 0 0 0 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 0 0 0 0 0 99 -99 1 0 1.2 .02', 33),
    ('0 0 0 0 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 0 0 0 0 .02 99 1 1 0 1.2 .02', 33),
    ('0 0 0 0 1', '.8 1.2 0 -.05 .05 0 1 -1 0 .05 .4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 0 1.2 .02', 35),
))
def test_reecb1_unreviewed_settings_block_whole_assembly(header: str, constants: str, version: int) -> None:
    """Reject non-reviewed controls and profiles without installing a partial model."""
    case: PsseCircuit = make_raw_case()
    case.REV = version
    data: str = ("1 'REGCA1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
                 f"1 'REECB1' '01' {header} {constants} /")
    assert case.add_auxiliary(parse_dyr(data, version=version))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status is not PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)


@pytest.mark.parametrize('icons,reactive_ki,active_kp,controller_flags', (
    ("0 0 0 '1' 0 0 1", 0., 0., '0 0 0 0 1'),
    ("0 0 0 '1' 0 1 0", 0., 0., '0 0 0 0 1'),
    ("0 0 0 '1' 0 0 0", .1, 0., '0 0 0 0 1'),
    ("0 0 0 '1' 0 0 0", 0., .1, '0 0 0 0 1'),
    ("0 0 0 '1' 0 0 0", 0., 0., '0 1 0 0 1'),
))
def test_reecb1_unreviewed_plant_settings_are_atomic(icons: str, reactive_ki: float,
                                                     active_kp: float, controller_flags: str) -> None:
    """Reject unresolved plant paths without installing any part of the assembly."""
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    source: str = ("1 'REGCA1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
                   f"1 'REECB1' '01' {controller_flags} .8 1.2 0 -.05 .05 0 1 -1 0 .05 "
                   ".4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 0 1.2 .02 /\n"
                   f"1 'USRMDL' '01' 'REPCAU1' 107 0 7 27 7 9 {icons} "
                   f".02 .5 {reactive_ki} 0 .1 .7 0 0 0 1 -1 -.01 .01 .5 -.5 {active_kp} 0 "
                   ".02 -.01 .01 1 -1 1 0 .02 0 0 /")
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status is not PsseConversionStatus.CONVERTED for entry in case.conversion_report.entries)
