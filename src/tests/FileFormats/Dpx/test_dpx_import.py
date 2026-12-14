# SPDX-License-Identifier: MPL-2.0
"""DPX import checks."""

from pathlib import Path
import math
from VeraGridEngine.IO.others.dpx_parser import __headers__, load_dpx


def test_dpx_line_preserves_switch_state(tmp_path: Path) -> None:
    """Keep the DPX line's open state when creating the circuit.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / 'case.dpx'
    node_fields: list[str] = __headers__['Schema']['APOIO'][1:]
    line_fields: list[str] = __headers__['Branches']['LINE'][1:]
    catalog_fields: list[str] = __headers__['CatalogBranch']['LINE'][1:]
    node_a: dict = {'ID': 1, 'NAME': 'A', 'VBASE': 20, 'EXIST': 1}
    node_b: dict = {'ID': 2, 'NAME': 'B', 'VBASE': 20, 'EXIST': 1}
    generator: dict = {'ID': 4, 'NAME': 'G', 'VBASE': 20, 'MODEL': 1, 'ENAB': 0,
                       'P': 0.1, 'Q': 0.02, 'QMIN': -0.05, 'QMAX': 0.07, 'V': 1.04}
    line: dict = {'ID': 3, 'NAME': 'L1', 'ID1': 1, 'ID2': 2, 'LEN': 1000, 'EQEXIST': 'C1', 'STAT': 0}
    catalog: dict = {'EQ': 'C1', 'VNOM': 20, 'RATTYP': 200, 'R': 0.1, 'X': 0.2}
    transformer_catalog: dict = {'EQ': 'T1', 'RD1': 0.01, 'RD2': 0.02, 'XD1': 0.03,
                                 'XD2': 0.04, 'SNOMTYP1': 1000, 'SNOMTYP2': 1000}
    transformer: dict = {'ID': 5, 'NAME': 'T', 'ID1': 1, 'ID2': 2, 'EQ': 'T1', 'STAT': 0}
    content: str = 'Schema:\n'
    content += 'APOIO\t' + '\t'.join(str(node_a.get(field, 0)) for field in node_fields) + '\n'
    content += 'APOIO\t' + '\t'.join(str(node_b.get(field, 0)) for field in node_fields) + '\n'
    content += 'GEN\t' + '\t'.join(str(generator.get(field, 0)) for field in __headers__['Schema']['GEN'][1:]) + '\n'
    content += 'CatalogBranch:\nLINE\t' + '\t'.join(str(catalog.get(field, 0)) for field in catalog_fields) + '\n'
    content += 'XFORM2\t' + '\t'.join(str(transformer_catalog.get(field, 0)) for field in __headers__['CatalogBranch']['XFORM2'][1:]) + '\n'
    content += 'Branches:\nLINE\t' + '\t'.join(str(line.get(field, 0)) for field in line_fields) + '\n'
    content += 'XFORM2\t' + '\t'.join(str(transformer.get(field, 0)) for field in __headers__['Branches']['XFORM2'][1:]) + '\n'
    path.write_text(content)
    circuit, logger = load_dpx(str(path))
    assert len(logger) == 0
    assert len(circuit.lines) == 1
    assert circuit.lines[0].code == '3'
    assert {bus.code for bus in circuit.buses} == {'1', '2', '4'}
    assert not circuit.lines[0].active
    assert len(circuit.generators) == 1
    assert not circuit.generators[0].active
    assert circuit.generators[0].Q == 2.0
    assert math.isclose(circuit.generators[0].Qmin, -5.0)
    assert math.isclose(circuit.generators[0].Qmax, 7.0)
    assert len(circuit.transformers2w) == 1
    assert circuit.transformers2w[0].code == '5'
    assert not circuit.transformers2w[0].active
    assert math.isclose(circuit.transformers2w[0].R, 0.03)

    # A missing numeric reference must be logged, not crash while formatting it.
    prefix, suffix = content.rsplit('T1', 1)
    path.write_text(prefix + '999' + suffix)
    _, logger = load_dpx(str(path))
    assert 'Transformer catalogue entry not found' in str(logger)
    assert 'XFORM2:999' in str(logger)


def test_dpx_node_only_file(tmp_path: Path) -> None:
    """Import a DPX model with a node and no branch block.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / 'node.dpx'
    path.write_text('Schema:\nAPOIO\t1\tNode\t20\t0\t0\t0\t0\t1\n')
    circuit, logger = load_dpx(str(path))
    assert len(circuit.buses) == 1
    assert len(logger) == 0
    path.write_text('Branches:\nZN\t1\tBranch\t1\t2\t1\t1\n')
    circuit, logger = load_dpx(str(path))
    assert circuit is None
    assert 'no Schema node block' in str(logger)
