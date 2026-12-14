# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import copy

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.fmu_template import FmuTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.veragrid.pack_unpack import parse_object_type_from_json, veragrid_object_to_json
from VeraGridEngine.Utils.Symbolic.symbolic_io import BlockSaver


def test_rms_template_deepcopy_preserves_auto_update_state() -> None:
    """An RMS template copy must retain its runtime state and provenance."""

    template: RmsModelTemplate = RmsModelTemplate()

    assert not template.is_user_defined
    assert template.registered_properties["is_user_defined"].tpe is bool
    assert copy.deepcopy(template).auto_update_enabled

    template.is_user_defined = True
    template.disable_auto_updates()
    template_copy: RmsModelTemplate = copy.deepcopy(template)

    assert not template_copy.auto_update_enabled
    assert template_copy.is_user_defined


def test_emt_template_deepcopy_preserves_auto_update_state() -> None:
    """An EMT template copy must retain its runtime state and provenance."""

    template: EmtModelTemplate = EmtModelTemplate()

    assert not template.is_user_defined
    assert template.registered_properties["is_user_defined"].tpe is bool
    assert copy.deepcopy(template).auto_update_enabled

    template.is_user_defined = True
    template.disable_auto_updates()
    template_copy: EmtModelTemplate = copy.deepcopy(template)

    assert not template_copy.auto_update_enabled
    assert template_copy.is_user_defined


def test_rms_template_user_definition_roundtrip_and_legacy_default() -> None:
    """Persist RMS provenance while treating a missing legacy value as catalogue data."""
    template: RmsModelTemplate = RmsModelTemplate(idtag="rms-user-template")
    template.is_user_defined = True

    # Registered primitive properties use the existing VeraGrid JSON path.
    assert veragrid_object_to_json(
        elm=template,
        block_saver=BlockSaver(var_factory=VarFactory()),
    )["is_user_defined"] is True

    # Current data restores the marker, while old records retain the constructor default.
    parsed_template: RmsModelTemplate = parse_object_type_from_json(
        template_elm=RmsModelTemplate(),
        data_list=[{"idtag": "rms-user-template", "is_user_defined": True}],
        elements_dict_by_type=dict(),
        time_profile=None,
        block_parser=None,
        logger=Logger(),
    )[0][0]
    legacy_template: RmsModelTemplate = parse_object_type_from_json(
        template_elm=RmsModelTemplate(),
        data_list=[{"idtag": "legacy-rms-template"}],
        elements_dict_by_type=dict(),
        time_profile=None,
        block_parser=None,
        logger=Logger(),
    )[0][0]

    assert parsed_template.is_user_defined
    assert not legacy_template.is_user_defined


def test_emt_template_user_definition_roundtrip_and_legacy_default() -> None:
    """Persist EMT provenance while treating a missing legacy value as catalogue data."""
    template: EmtModelTemplate = EmtModelTemplate(idtag="emt-user-template")
    template.is_user_defined = True

    # Registered primitive properties use the existing VeraGrid JSON path.
    assert veragrid_object_to_json(
        elm=template,
        block_saver=BlockSaver(var_factory=VarFactory()),
    )["is_user_defined"] is True

    # Current data restores the marker, while old records retain the constructor default.
    parsed_template: EmtModelTemplate = parse_object_type_from_json(
        template_elm=EmtModelTemplate(),
        data_list=[{"idtag": "emt-user-template", "is_user_defined": True}],
        elements_dict_by_type=dict(),
        time_profile=None,
        block_parser=None,
        logger=Logger(),
    )[0][0]
    legacy_template: EmtModelTemplate = parse_object_type_from_json(
        template_elm=EmtModelTemplate(),
        data_list=[{"idtag": "legacy-emt-template"}],
        elements_dict_by_type=dict(),
        time_profile=None,
        block_parser=None,
        logger=Logger(),
    )[0][0]

    assert parsed_template.is_user_defined
    assert not legacy_template.is_user_defined


def test_fmu_template_deepcopy_preserves_auto_update_state() -> None:
    """An FMU template copy must retain its auto-update state."""

    template: FmuTemplate = FmuTemplate()

    assert copy.deepcopy(template).auto_update_enabled

    template.disable_auto_updates()

    assert not copy.deepcopy(template).auto_update_enabled
