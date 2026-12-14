# SPDX-License-Identifier: MPL-2.0
"""Check exciter parameter positions against independently published examples."""

import pytest

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import validate_dynamic_parameters
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord
from VeraGridEngine.basic_structures import Logger
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


@pytest.mark.parametrize('model,payload,expected', (
    ('ESST1A', '1 1 0 99 -99 1 5.625 .1 .1 405 .01 5.94 -5.33 5.94 -5.33 .057 0 1 0 5.68',
     (('TC', 1.), ('TB', 5.625), ('KA', 405.), ('TA', .01), ('VRMAX', 5.94),
      ('KC', .057), ('TF', 1.), ('ILR', 5.68))),
    ('AC8B', '0 84 5 10 .1 999 -999 1 0 46.83 0 .67 2.02 1 1.2 27.8 0 7.4 .32 9.9 3.74',
     (('KPR', 84.), ('KIR', 5.), ('TDR', .1), ('KA', 1.), ('TA', 0.), ('VRMAX', 46.83),
      ('KC', .67), ('TE', 1.2), ('VFEMAX', 27.8), ('E2', 9.9))),
    ('ESAC1A', '.01 10 100 80 1 5 0 70 .03 20 2 .4 1 5 .5 4 .4 10 0',
     (('TB', 10.), ('TC', 100.), ('KA', 80.), ('TA', 1.), ('VAMAX', 5.), ('TE', 70.),
      ('KF', .03), ('KC', 2.), ('E1', 5.), ('VRMAX', 10.))),
    ('IEEET3', '.02 20 .05 5 -5 .5 .05 1 1 .5 4 1',
     (('TR', .02), ('KA', 20.), ('TA', .05), ('TE', .5), ('KF', .05),
      ('TF', 1.), ('KP', 1.), ('KI', .5), ('VBMAX', 4.), ('KE', 1.))),
))
@pytest.mark.parametrize('version', (33, 35))
def test_exciter_published_parameter_order(model: str, payload: str,
                                          expected: tuple[tuple[str, float], ...], version: int) -> None:
    """Preserve named fields in the source order despite alternative tool mappings.

    ESST1A and AC8B values follow published PJM position tables. ESAC1A follows
    the published Western Regional Power Committee exchange order. IEEET3 uses
    the order published in PowerWorld's model description.

    :param model: Source model name.
    :param payload: Source constants and any leading selectors.
    :param expected: Distinct field/value checks.
    :param version: PSS/E source version.
    :return: None.
    """
    record: DyrRecord = parse_dyr("1 '" + model + "' '01' " + payload + ' /', version=version).records[0]
    assert record.status is RecordStatus.VALID
    fields: dict[str, float] = dict((item.name.upper(), item.value) for item in record.parameters)
    name: str
    value: float
    for name, value in expected:
        assert fields[name] == pytest.approx(value)


@pytest.mark.parametrize('lower,upper,valid', ((1., -1., False), (1., 1., True), (-1., 1., True)))
def test_sexs_rejects_reversed_excitation_limits(lower: float, upper: float, valid: bool) -> None:
    """Reject reversed source limits while preserving a constant-output pair.

    :param lower: Source EMIN.
    :param upper: Source EMAX.
    :param valid: Whether the source ordering is valid.
    :return: None.
    """
    record: DyrRecord = parse_dyr(
        f"1 'SEXS' '01' .1 1 20 .05 {lower} {upper} /", version=35).records[0]
    assert record.status is RecordStatus.VALID
    if valid:
        validate_dynamic_parameters(record)
    else:
        with pytest.raises(ValueError, match='minimum exceeds maximum'):
            validate_dynamic_parameters(record)


def test_sexs_reversed_limits_do_not_install_machine_assembly() -> None:
    """Keep the source record visible but reject a reversed-limit assembly.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    source: str = ("1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n"
                   "1 'SEXS' '01' .1 1 20 .05 1 -1 /")
    assert case.add_auxiliary(parse_dyr(source, version=35))
    grid: MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status is PsseConversionStatus.UNSUPPORTED and 'minimum exceeds maximum' in entry.message
               for entry in case.conversion_report.entries)
