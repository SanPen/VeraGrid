# SPDX-License-Identifier: MPL-2.0
"""Checks for PLEXOS model conversion."""

from pathlib import Path
import pandas as pd
import pytest
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.others.plx_parser import PlxModel, PlxNode, PlxZone, PlxRegion, PlxLine, plx_to_veragrid


class SamplePlexosModel:
    """Two-node PLEXOS input for conversion testing."""

    def __init__(self) -> None:
        """Create a line between two nodes.

        :return: None.
        """
        first: PlxNode = PlxNode('N1', zone=PlxZone('Z'), region=PlxRegion('R'), voltage=110, latitude=10, longitude=20)
        second: PlxNode = PlxNode('N2', zone=PlxZone('Z'), region=PlxRegion('R'), voltage=110, latitude=11, longitude=21)
        line: PlxLine = PlxLine('L1', node_from=first, node_to=second, r=0.01, x=0.1, rate_max=100)
        self.nodes: dict = {'N1': first, 'N2': second}
        self.generators: dict = dict()
        self.lines: dict = {'L1': line}
        self.transformers: dict = dict()
        self.branches: dict = {'L1': line}

    def get_branch_ratings(self, n: int, timestamps: pd.DatetimeIndex | None = None) -> pd.DataFrame:
        """Return no time-varying ratings.

        :param n: Number of time steps.
        :param timestamps: Result timestamps.
        :return: Empty rating table.
        """
        return pd.DataFrame(index=range(n))


def test_plexos_conversion_preserves_line_and_location(tmp_path: Path) -> None:
    """Convert nodes and line without swapping coordinates or losing impedances.

    :param tmp_path: Temporary results directory.
    :return: None.
    """
    interval: Path = tmp_path / 'Interval'
    interval.mkdir()
    (interval / 'ST Generator.Generation Sent Out.csv').write_text('DATETIME\n2025-01-01\n')
    (interval / 'ST Node.Load.csv').write_text('DATETIME,N1\n2025-01-01,10\n')
    logger: Logger = Logger()
    circuit = plx_to_veragrid(SamplePlexosModel(), str(tmp_path), logger=logger)
    assert circuit.get_bus_number() == 2
    assert circuit.buses[0].latitude == 10 and circuit.buses[0].longitude == 20
    assert circuit.buses[0].area.name == 'R' and circuit.buses[0].zone.name == 'Z'
    assert circuit.lines[0].R == 0.01 and circuit.lines[0].X == 0.1
    assert circuit.time_profile[0] == pd.Timestamp('2025-01-01')
    assert logger.warning_count() == 1

    (interval / 'ST Node.Load.csv').write_text('DATETIME,N1\n2025-01-02,10\n')
    with pytest.raises(ValueError, match='timestamps do not match'):
        plx_to_veragrid(SamplePlexosModel(), str(tmp_path))


def test_plexos_project_without_rating_profiles(tmp_path: Path) -> None:
    """Use static branch ratings when the project contains no rating profiles.

    :param tmp_path: Temporary project and results directory.
    :return: None.
    """
    project: Path = tmp_path / 'project.xlsx'
    objects: pd.DataFrame = pd.DataFrame(
        [['Node', 'N1', ''], ['Node', 'N2', ''], ['Line', 'L1', '']],
        columns=['class', 'name', 'category'],
    )
    memberships: pd.DataFrame = pd.DataFrame(
        [['Line', 'L1', 'Node From', 'N1'], ['Line', 'L1', 'Node To', 'N2']],
        columns=['parent_class', 'parent_object', 'collection', 'child_object'],
    )
    properties: pd.DataFrame = pd.DataFrame(
        [['Node', 'N1', 'Voltage', 110, None], ['Node', 'N2', 'Voltage', 110, None],
         ['Line', 'L1', 'Max Flow', 100, None]],
        columns=['child_class', 'child_object', 'property', 'value', 'filename'],
    )
    with pd.ExcelWriter(project) as writer:
        objects.to_excel(writer, sheet_name='Objects', index=False)
        memberships.to_excel(writer, sheet_name='Memberships', index=False)
        properties.to_excel(writer, sheet_name='Properties', index=False)
    interval: Path = tmp_path / 'Interval'
    interval.mkdir()
    (interval / 'ST Generator.Generation Sent Out.csv').write_text('DATETIME\n2025-01-01\n')
    (interval / 'ST Node.Load.csv').write_text('DATETIME,N1\n2025-01-01,10\n')
    circuit = plx_to_veragrid(PlxModel(str(project)), str(tmp_path))
    assert circuit.get_bus_number() == 2
    assert circuit.lines[0].rate == 100


def test_plexos_workbook_keeps_file_paths_and_references(tmp_path: Path) -> None:
    """Keep both the data-file path and the filename reference used by the parser.

    :param tmp_path: Temporary project directory.
    :return: None.
    """
    project: Path = tmp_path / 'project.xlsx'
    with pd.ExcelWriter(project) as writer:
        pd.DataFrame({'class': ['Node'], 'name': ['N1'], 'category': ['']}).to_excel(
            writer, sheet_name='Objects', index=False)
        pd.DataFrame(columns=['parent_class', 'parent_object', 'collection', 'child_object']).to_excel(
            writer, sheet_name='Memberships', index=False)
        pd.DataFrame({'child_class': ['Data File'], 'child_object': ['profile'],
                      'property': [''], 'value': [0], 'filename': ['profile.csv']}).to_excel(
            writer, sheet_name='Properties', index=False)
    _, _, properties = PlxModel.parse_excel(str(project))
    assert properties.loc[0, 'filename'] == 'profile.csv'
    assert properties.loc[0, 'path'] == 'profile.csv'


def test_plexos_workbook_loads_external_rating_profile(tmp_path: Path) -> None:
    """Load a branch rating profile referenced by a PLEXOS workbook.

    :param tmp_path: Temporary project directory.
    :return: None.
    """
    project: Path = tmp_path / 'project.xlsx'
    objects: pd.DataFrame = pd.DataFrame(
        [['Node', 'N1', ''], ['Node', 'N2', ''], ['Line', 'L1', '']],
        columns=['class', 'name', 'category'])
    memberships: pd.DataFrame = pd.DataFrame(
        [['Line', 'L1', 'Node From', 'N1'], ['Line', 'L1', 'Node To', 'N2']],
        columns=['parent_class', 'parent_object', 'collection', 'child_object'])
    properties: pd.DataFrame = pd.DataFrame(
        [['Node', 'N1', 'Voltage', 110, None], ['Node', 'N2', 'Voltage', 110, None],
         ['Data File', 'rating', 'Path', 0, 'profiles\\rating.csv'], ['Line', 'L1', 'Max Flow', 100, 'rating']],
        columns=['child_class', 'child_object', 'property', 'value', 'filename'])
    with pd.ExcelWriter(project) as writer:
        objects.to_excel(writer, sheet_name='Objects', index=False)
        memberships.to_excel(writer, sheet_name='Memberships', index=False)
        properties.to_excel(writer, sheet_name='Properties', index=False)
    (tmp_path / 'profiles').mkdir()
    (tmp_path / 'profiles' / 'rating.csv').write_text('Pattern,L1\nM1-D1-P1,75\nM2-D1-P1,90\n')
    model: PlxModel = PlxModel(str(project))
    assert model.data_profiles['rating'].loc[0, 'L1'] == 75
    assert model.get_branch_ratings(n=2)['L1'].tolist() == [75, 75]
    assert model.get_branch_ratings(n=2, timestamps=pd.to_datetime(['2025-02-15', '2025-02-16']))['L1'].tolist() == [90, 90]
    interval: Path = tmp_path / 'Interval'
    interval.mkdir()
    (interval / 'ST Generator.Generation Sent Out.csv').write_text('DATETIME\n2025-01-01\n2025-01-02\n')
    (interval / 'ST Node.Load.csv').write_text('DATETIME,N1\n2025-01-01,10\n2025-01-02,12\n')
    circuit = plx_to_veragrid(model, str(tmp_path))
    assert circuit.lines[0].rate_prof.toarray().tolist() == [75, 75]
