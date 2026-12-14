# SPDX-License-Identifier: MPL-2.0
"""Tests for the Power Grid Model import reader."""

import json
import math
from pathlib import Path
import pytest
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.pgm.pgm_import import read_pgm_data, convert_pgm_snapshot, apply_pgm_profiles
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.enumerations import FileType
from VeraGrid.Session.file_handler import FileOpenThread


def test_read_pgm_data_validates_and_names_records(tmp_path: Path) -> None:
    """Read positional exporter records and reject unknown populated components.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / 'case.pgm'
    data: dict = {'input_data': {'node': [[0, 110000.0]], 'sym_load': [[1, 0, 1, 0, 1000000.0, 0.0]]},
                  'mutation': {}}
    path.write_text(json.dumps(data))
    inputs, updates = read_pgm_data(str(path))
    assert inputs['node'][0]['u_rated'] == 110000.0
    assert inputs['sym_load'][0]['p_specified'] == 1000000.0
    assert updates == {}
    del data['mutation']
    path.write_text(json.dumps(data))
    _, updates = read_pgm_data(str(path))
    assert updates == {}
    data['mutation'] = []
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='mutation must be an object'):
        read_pgm_data(str(path))
    del data['mutation']
    data['input_data']['node'].append([0, 110000.0])
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='Duplicate'):
        read_pgm_data(str(path))
    data['input_data']['node'].pop()
    data['input_data']['asym_load'] = [[2]]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='asym_load'):
        read_pgm_data(str(path))
    path.write_text(json.dumps({'input_data': {'node': []}}))
    with pytest.raises(ValueError, match='has no nodes'):
        read_pgm_data(str(path))
    path.write_text(json.dumps({'input_data': []}))
    with pytest.raises(ValueError, match='Expected a VeraGrid Power Grid Model export'):
        read_pgm_data(str(path))
    path.write_text(json.dumps({'input_data': {'node': [[0]]}}))
    with pytest.raises(ValueError, match='Invalid Power Grid Model record: node'):
        read_pgm_data(str(path))


def test_pgm_snapshot_conversion() -> None:
    """Convert exported voltages, impedances and ZIP load components.

    :return: None.
    """
    inputs: dict = {
        'node': [{'id': 0, 'u_rated': 100000}, {'id': 1, 'u_rated': 100000}],
        'line': [{'id': 2, 'from_node': 0, 'to_node': 1, 'from_status': 1, 'to_status': 1,
                  'r1': 2, 'x1': 5, 'c1': 0, 'tan1': 0, 'r0': 3, 'x0': 6, 'c0': 0, 'tan0': 0, 'i_n': 100}],
        'sym_load': [{'id': 3, 'node': 1, 'status': 1, 'type': 1, 'p_specified': 2000000,
                      'q_specified': 1000000}],
    }
    circuit = convert_pgm_snapshot(inputs, 100.0, 50.0, Logger())
    assert circuit.get_bus_number() == 2
    assert circuit.lines[0].R == 0.02 and circuit.lines[0].X == 0.05
    assert circuit.loads[0].Ir == 2.0 and circuit.loads[0].Ii == 1.0
    apply_pgm_profiles(circuit, inputs, {'sym_load': [[[3, -128, 3000000, 2000000]],
                                                       [[3, 0, 4000000, 3000000]]]},
                       '2025-01-01', 30, Logger())
    assert circuit.loads[0].Ir_prof.toarray().tolist() == [3.0, 4.0]
    assert circuit.loads[0].active_prof.toarray().tolist() == [True, False]
    assert str(circuit.time_profile[1]) == '2025-01-01 00:30:00'
    apply_pgm_profiles(circuit, inputs, {'sym_load': [[[3, -128, None, None]], []]},
                       '2025-01-01', 30, Logger())
    assert circuit.loads[0].Ir_prof.toarray().tolist() == [2.0, 2.0]
    with pytest.raises(ValueError, match='Invalid PGM update status'):
        apply_pgm_profiles(circuit, inputs, {'sym_load': [[[3, 2, 3000000, 2000000]]]},
                           '2025-01-01', 30, Logger())
    with pytest.raises(ValueError, match='Duplicate PGM update ID'):
        apply_pgm_profiles(circuit, inputs, {'sym_load': [[[3, 1, 0, 0], [3, 1, 0, 0]]]},
                           '2025-01-01', 30, Logger())
    with pytest.raises(ValueError, match='unknown component ID: 99'):
        apply_pgm_profiles(circuit, inputs, {'sym_load': [[[99, 1, 0, 0]]]},
                           '2025-01-01', 30, Logger())


def test_pgm_disconnected_line_is_reported() -> None:
    """Report when a disconnected line terminal becomes an inactive line.

    :return: None.
    """
    inputs: dict = {
        'node': [{'id': 0, 'u_rated': 100000}, {'id': 1, 'u_rated': 100000}],
        'line': [{'id': 2, 'from_node': 0, 'to_node': 1, 'from_status': 1, 'to_status': 0,
                  'r1': 2, 'x1': 5, 'c1': 0, 'tan1': 0, 'r0': 3, 'x0': 6, 'c0': 0, 'tan0': 0, 'i_n': 100}],
    }
    logger: Logger = Logger()
    circuit = convert_pgm_snapshot(inputs, 100.0, 50.0, logger)
    assert not circuit.lines[0].active
    assert logger.warning_count() == 2
    inputs['node'][1]['u_rated'] = 20000
    logger = Logger()
    circuit = convert_pgm_snapshot(inputs, 100.0, 50.0, logger)
    assert len(circuit.transformers2w) == 1
    assert 'converted to a transformer' in str(logger)


def test_pgm_file_open_uses_selected_settings(tmp_path: Path) -> None:
    """Apply selected system and profile settings when opening a PGM file.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / 'case.pgm'
    path.write_text(json.dumps({'input_data': {'node': [[0, 100000]],
                                             'sym_load': [[1, 0, 1, 0, 1000000, 0]]},
                                'mutation': {'sym_load': [[[1, -128, 2000000, 0]]]}}))
    options: FileOpenOptions = FileOpenOptions(file_type=FileType.PGM, pgm_base_mva=250,
                                               pgm_frequency_hz=60, pgm_profile_start='2026-02-03 04:00:00',
                                               pgm_profile_interval_minutes=30)
    reader: FileOpen = FileOpen(str(path), options=options)
    circuit = reader.open()
    assert circuit is not None
    assert circuit.Sbase == 250 and circuit.fBase == 60
    assert str(circuit.time_profile[0]) == '2026-02-03 04:00:00'
    assert circuit.loads[0].P_prof[0] == 2
    assert '2026-02-03 04:00:00, 30 minutes' in str(reader.logger)
    assert '250 MVA, 60 Hz' in str(reader.logger)


def test_pgm_unknown_node_reports_component() -> None:
    """Report the component and missing node for a broken reference.

    :return: None.
    """
    inputs: dict = {'node': [{'id': 0, 'u_rated': 100000}],
                    'sym_load': [{'id': 4, 'node': 99}]}
    with pytest.raises(ValueError, match='sym_load 4 references unknown node 99'):
        convert_pgm_snapshot(inputs, 100, 50, Logger())
    with pytest.raises(ValueError, match='finite and positive'):
        convert_pgm_snapshot(inputs, float('nan'), 50, Logger())
    with pytest.raises(ValueError, match='invalid node voltage'):
        convert_pgm_snapshot({'node': [{'id': 0, 'u_rated': float('nan')}]}, 100, 50, Logger())
    with pytest.raises(ValueError, match='rating must be finite and positive'):
        convert_pgm_snapshot({'node': [{'id': 0, 'u_rated': 100000}],
                              'transformer': [{'id': 1, 'from_node': 0, 'to_node': 0,
                                               'from_status': 1, 'to_status': 1, 'sn': float('nan')}]},
                             100, 50, Logger())


def test_pgm_unsupported_component_is_logged(tmp_path: Path) -> None:
    """Reject an unsupported component and expose its name to the GUI log.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / 'unsupported.pgm'
    path.write_text(json.dumps({'input_data': {'node': [[0, 10000]], 'asym_load': [[1]]}}))
    worker: FileOpenThread = FileOpenThread(str(path))
    worker.run()
    assert not worker.valid
    assert 'asym_load' in str(worker.logger)


def test_pgm_snapshot_only_component_keeps_profiles() -> None:
    """Keep snapshot values across time when that component has no updates.

    :return: None.
    """
    inputs: dict = {'node': [{'id': 0, 'u_rated': 100000}],
                    'sym_load': [{'id': 1, 'node': 0, 'status': 1, 'type': 0,
                                  'p_specified': 1000000, 'q_specified': 0}],
                    'sym_gen': [{'id': 2, 'node': 0, 'status': 1, 'type': 0,
                                 'p_specified': 3000000, 'q_specified': 0}]}
    logger: Logger = Logger()
    circuit = convert_pgm_snapshot(inputs, 100, 50, logger)
    with pytest.raises(ValueError, match='Profile interval must be positive'):
        apply_pgm_profiles(circuit, inputs, {}, '2025-01-01', 0, logger)
    apply_pgm_profiles(circuit, inputs, {}, '2025-01-01', 60, logger)
    assert circuit.time_profile is None
    apply_pgm_profiles(circuit, inputs, {'sym_load': [[[1, -128, 2000000, 0]],
                                                     [[1, -128, 4000000, 0]]]},
                       '2025-01-01', 60, logger)
    assert circuit.static_generators[0].P_prof.toarray().tolist() == [3.0, 3.0]
    with pytest.raises(ValueError, match='different numbers of time steps'):
        apply_pgm_profiles(circuit, inputs, {'sym_load': [[], []], 'sym_gen': [[]]},
                           '2025-01-01', 60, logger)
    with pytest.raises(ValueError, match='Unsupported PGM update component: line'):
        apply_pgm_profiles(circuit, inputs, {'line': [[{'id': 5}]]},
                           '2025-01-01', 60, logger)
    with pytest.raises(ValueError, match='PGM updates must be lists'):
        apply_pgm_profiles(circuit, inputs, {'sym_load': 'invalid'},
                           '2025-01-01', 60, logger)
    inputs['sym_gen'][0]['type'] = 1
    with pytest.raises(ValueError, match='non-constant-power PGM generator'):
        convert_pgm_snapshot(inputs, 100, 50, logger)
    inputs['sym_gen'][0]['type'] = 0
    inputs['sym_load'][0]['type'] = 9
    with pytest.raises(ValueError, match='Unsupported PGM load type: 9'):
        convert_pgm_snapshot(inputs, 100, 50, logger)


def test_pgm_transformer_impedance_conversion() -> None:
    """Preserve transformer short-circuit voltage and copper loss.

    :return: None.
    """
    inputs: dict = {'node': [{'id': 0, 'u_rated': 100000}, {'id': 1, 'u_rated': 20000}],
                    'transformer': [{'id': 2, 'from_node': 0, 'to_node': 1, 'from_status': 1,
                                     'to_status': 1, 'sn': 50000000, 'uk': 0.1, 'pk': 500000,
                                     'clock': 0}]}
    transformer = convert_pgm_snapshot(inputs, 100, 50, Logger()).transformers2w[0]
    assert math.isclose(transformer.R, 0.02)
    assert math.isclose(math.hypot(transformer.R, transformer.X), 0.2)
    inputs['transformer'][0]['pk'] = 6000000
    with pytest.raises(ValueError, match='copper loss exceeds'):
        convert_pgm_snapshot(inputs, 100, 50, Logger())


def test_pgm_source_voltage_angle() -> None:
    """Preserve the source voltage angle at its slack bus.

    :return: None.
    """
    inputs: dict = {'node': [{'id': 0, 'u_rated': 100000}],
                    'source': [{'id': 1, 'node': 0, 'status': 1, 'u_ref': 1.03, 'u_ref_angle': 0.1}]}
    bus = convert_pgm_snapshot(inputs, 100, 50, Logger()).buses[0]
    assert bus.is_slack and bus.Vm0 == 1.03 and bus.Va0 == 0.1
