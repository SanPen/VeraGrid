"""Parsed native DGS fields must either reach the imported devices or be reported."""
from pathlib import Path

import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit

DATA: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS'
ELMSIND_HEADER: str = ('$$ElmSind;FID(a:40);OP(a:1);loc_name(a:80);fold_id(p);ucn(r);Sn(r);uk(r);Pcu(r);'
                       'outserv(i);for_name(a:100)')
ELMSIND_ROW: str = '  5;C;Native series reactor;4;110;100;5;500;0;'


def test_elmsind_zero_sequence_ratios_scale_the_positive_sequence(tmp_path: Path) -> None:
    """Apply the exported zero-to-positive ratios to the series reactor zero sequence.

    :param tmp_path: Directory for the native export with appended ratio columns.
    :return: None.
    """
    text: str = (DATA / 'native_elmsind_pf2024_20261120/lossy_5.dgs').read_text(encoding='latin-1')
    assert text.count(ELMSIND_HEADER) == 1 and text.count(ELMSIND_ROW) == 1
    text = text.replace(ELMSIND_HEADER, ELMSIND_HEADER + ';R0toR1(r);X0toX1(r)')
    text = text.replace(ELMSIND_ROW, ELMSIND_ROW + ';2.5;3')
    path: Path = tmp_path / 'lossy_5_sequence_ratios.dgs'
    path.write_text(text, encoding='latin-1')
    grid: MultiCircuit = dgs_to_circuit(str(path))
    assert len(grid.series_reactances) == 1
    reactor = grid.series_reactances[0]
    assert reactor.R > 0.0 and reactor.X > 0.0
    assert reactor.R0 == pytest.approx(2.5 * reactor.R, rel=1e-12)
    assert reactor.X0 == pytest.approx(3.0 * reactor.X, rel=1e-12)
    assert reactor.R2 == pytest.approx(reactor.R, rel=1e-12)
    assert reactor.X2 == pytest.approx(reactor.X, rel=1e-12)


@pytest.mark.parametrize('label, blocking', (('ten_ampere', True), ('block_disabled', False)))
def test_elmdcibi_island_blocking_is_reported(label: str, blocking: bool) -> None:
    """Report the unrepresented isolated-area blocking of an imported DC current source.

    :param label: Native export whose only difference is the iBlock selection.
    :param blocking: Whether the export enables blocking in an isolated area.
    :return: None.
    """
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(str(DATA / 'native_elmdcibi_pf2024_20261120' / (label + '.dgs')),
                                        logger_=logger)
    assert len(grid.current_injections) == 2
    reported: bool = any(entry.device_class == 'ElmDcibi' and 'iBlock' in entry.msg for entry in logger.entries)
    assert reported == blocking
