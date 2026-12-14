# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import pandas as pd
import pytest
from VeraGridEngine.basic_structures import Logger
import VeraGridEngine.Devices as dev
from VeraGridEngine.IO.veragrid.pack_unpack import parse_object_type_from_dataframe, parse_object_type_from_json
from VeraGridEngine.enumerations import DeviceType, GeneratorControlMode, TapModuleControl, TapPhaseControl, WindingType


def test_parse_object_type_from_json_maps_legacy_is_controlled_to_control_mode() -> None:
    template = dev.Generator()
    logger = Logger()

    devices, _ = parse_object_type_from_json(
        template_elm=template,
        data_list=[
            {"idtag": "gen-v", "name": "Gen V", "is_controlled": True},
            {"idtag": "gen-q", "name": "Gen Q", "is_controlled": False},
        ],
        elements_dict_by_type={},
        time_profile=None,
        block_parser=None,
        logger=logger,
    )

    assert devices[0].control_mode == GeneratorControlMode.V
    assert devices[1].control_mode == GeneratorControlMode.Q


def test_parse_object_type_from_dataframe_maps_legacy_transformer_connection() -> None:
    """Translate a legacy transformer pair into canonical winding connections."""
    dataframe: pd.DataFrame = pd.DataFrame(({'idtag': 'transformer-gd', 'conn': 'GD'},))
    logger: Logger = Logger()
    devices, _, _ = parse_object_type_from_dataframe(
        main_df=dataframe,
        template_elm=dev.Transformer2W(),
        elements_dict_by_type=dict(),
        time_profile=None,
        object_type_key='transformer2w',
        data=dict(),
        logger=logger,
        reflexive_references=list(),
        physical_device_references=list(),
    )

    assert devices[0].conn_f == WindingType.GroundedStar
    assert devices[0].conn_t == WindingType.Delta


def test_parse_object_type_from_json_maps_legacy_transformer_connection() -> None:
    """Translate the unknown legacy connection field from declarative JSON."""
    devices, _ = parse_object_type_from_json(
        template_elm=dev.Transformer2W(),
        data_list=[{'idtag': 'transformer-dd', 'conn': 'DD'}],
        elements_dict_by_type=dict(),
        time_profile=None,
        block_parser=None,
        logger=Logger(),
    )

    assert devices[0].conn_f == WindingType.Delta
    assert devices[0].conn_t == WindingType.Delta


def test_parse_object_type_from_dataframe_maps_legacy_transformer_control_mode() -> None:
    """Delegate a retired combined tap-control field to the transformer."""
    dataframe: pd.DataFrame = pd.DataFrame(({'idtag': 'transformer-pf', 'control_mode': 'Pf'},))
    devices, _, _ = parse_object_type_from_dataframe(
        main_df=dataframe,
        template_elm=dev.Transformer2W(),
        elements_dict_by_type=dict(),
        time_profile=None,
        object_type_key='transformer2w',
        data=dict(),
        logger=Logger(),
        reflexive_references=list(),
        physical_device_references=list(),
    )

    assert devices[0].tap_phase_control_mode == TapPhaseControl.Pf


@pytest.mark.parametrize('legacy_mode, phase_mode, module_mode', (
    ('0:Fixed', TapPhaseControl.fixed, TapModuleControl.fixed),
    ('1:Pf', TapPhaseControl.Pf, TapModuleControl.fixed),
    ('2:Qt', TapPhaseControl.fixed, TapModuleControl.Qt),
    ('3:Pt+Qt', TapPhaseControl.Pt, TapModuleControl.Qt),
    ('4:V', TapPhaseControl.fixed, TapModuleControl.Vm),
    ('5:Pt+V', TapPhaseControl.Pt, TapModuleControl.Vm),
))
def test_legacy_transformer_control_modes(legacy_mode: str, phase_mode: TapPhaseControl,
                                          module_mode: TapModuleControl) -> None:
    """Translate both controls for a legacy snapshot and its default profile.

    :param legacy_mode: Persisted combined control mode.
    :param phase_mode: Expected phase control.
    :param module_mode: Expected module control.
    :return: None.
    """
    time_profile: pd.DatetimeIndex = pd.date_range('2020-01-01', periods=2, freq='h')
    dataframe: pd.DataFrame = pd.DataFrame(({'idtag': 'transformer', 'control_mode': legacy_mode},))
    devices, _, _ = parse_object_type_from_dataframe(
        main_df=dataframe, template_elm=dev.Transformer2W(), elements_dict_by_type=dict(),
        time_profile=time_profile, object_type_key='transformer2w', data=dict(), logger=Logger(),
        reflexive_references=list(), physical_device_references=list(),
    )
    transformer: dev.Transformer2W = devices[0]
    assert transformer.get_tap_phase_control_mode_at(None, 0) == phase_mode
    assert transformer.get_tap_module_control_mode_at(None, 0) == module_mode
    assert transformer.get_tap_phase_control_mode_at(0, 0) == phase_mode
    assert transformer.get_tap_module_control_mode_at(1, 0) == module_mode


def test_legacy_transformer_control_profile_preserves_changes() -> None:
    """Translate each old combined mode independently into both profiles.

    :return: None.
    """
    time_profile: pd.DatetimeIndex = pd.date_range('2020-01-01', periods=4, freq='h')
    dataframe: pd.DataFrame = pd.DataFrame(({'idtag': 'transformer', 'control_mode': '1:Pf'},))
    data: dict = {'transformer2w_control_mode_prof': pd.DataFrame(['3:Pt+Qt', '4:V', '1:Pf', '0:Fixed'])}
    devices, _, _ = parse_object_type_from_dataframe(
        main_df=dataframe, template_elm=dev.Transformer2W(), elements_dict_by_type=dict(),
        time_profile=time_profile, object_type_key='transformer2w', data=data, logger=Logger(),
        reflexive_references=list(), physical_device_references=list(),
    )
    transformer: dev.Transformer2W = devices[0]
    assert [transformer.get_tap_phase_control_mode_at(t, 0) for t in range(4)] == [
        TapPhaseControl.Pt, TapPhaseControl.fixed, TapPhaseControl.Pf, TapPhaseControl.fixed]
    assert [transformer.get_tap_module_control_mode_at(t, 0) for t in range(4)] == [
        TapModuleControl.Qt, TapModuleControl.Vm, TapModuleControl.fixed, TapModuleControl.fixed]
    assert transformer.get_tap_phase_control_mode_at(None, 0) == TapPhaseControl.Pf


def test_current_transformer_profile_overrides_legacy_profile() -> None:
    """Keep explicitly saved current profiles when legacy data is also present.

    :return: None.
    """
    time_profile: pd.DatetimeIndex = pd.date_range('2020-01-01', periods=2, freq='h')
    dataframe: pd.DataFrame = pd.DataFrame(({'idtag': 'transformer', 'control_mode': '1:Pf',
                                              'tap_phase_control_mode': 'Pf'},))
    data: dict = {'transformer2w_control_mode_prof': pd.DataFrame(['3:Pt+Qt', '3:Pt+Qt']),
                  'transformer2w_tap_phase_control_mode_prof': pd.DataFrame(['Pf', 'Fixed'])}
    devices, _, _ = parse_object_type_from_dataframe(
        main_df=dataframe, template_elm=dev.Transformer2W(), elements_dict_by_type=dict(),
        time_profile=time_profile, object_type_key='transformer2w', data=data, logger=Logger(),
        reflexive_references=list(), physical_device_references=list(),
    )
    transformer: dev.Transformer2W = devices[0]
    assert transformer.get_tap_phase_control_mode_at(0, 0) == TapPhaseControl.Pf
    assert transformer.get_tap_phase_control_mode_at(1, 0) == TapPhaseControl.fixed
    assert transformer.get_tap_module_control_mode_at(0, 0) == TapModuleControl.Qt


def test_legacy_voltage_control_profile_uses_to_bus() -> None:
    """Retain the legacy voltage-control target when only a profile selects it.

    :return: None.
    """
    bus: dev.Bus = dev.Bus(idtag='to-bus')
    time_profile: pd.DatetimeIndex = pd.date_range('2020-01-01', periods=1, freq='h')
    dataframe: pd.DataFrame = pd.DataFrame(({'idtag': 'transformer', 'bus_to': bus.idtag,
                                              'control_mode': '1:Pf'},))
    data: dict = {'transformer2w_control_mode_prof': pd.DataFrame(['5:Pt+V'])}
    devices, _, _ = parse_object_type_from_dataframe(
        main_df=dataframe, template_elm=dev.Transformer2W(),
        elements_dict_by_type={DeviceType.BusDevice: {bus.idtag: bus}},
        time_profile=time_profile, object_type_key='transformer2w', data=data, logger=Logger(),
        reflexive_references=list(), physical_device_references=list(),
    )
    transformer: dev.Transformer2W = devices[0]
    assert transformer.regulation_bus is bus
    assert transformer.get_tap_module_control_mode_at(0, 0) == TapModuleControl.Vm
