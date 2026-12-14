# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import pytest
import VeraGridEngine.Devices as dev
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.IO.veragrid.pack_unpack import gather_model_as_data_frames, gather_model_as_jsons, parse_veragrid_data
from VeraGrid.Gui.Icons.icon_associations import DEV_ICONS_DICT


def test_technology_group_crud_and_pointer() -> None:
    """
    Verify TechnologyGroup CRUD in MultiCircuit/Assets and Technology.group pointer behavior.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()

    group_ren: dev.TechnologyGroup = dev.TechnologyGroup(name="Renewables", code="REN", color="#00AA55")
    group_conv: dev.TechnologyGroup = dev.TechnologyGroup(name="Conventional", code="CONV")

    assert group_ren.device_type == DeviceType.TechnologyGroup
    assert group_ren.color == "#00AA55"

    grid.add_technology_group(obj=group_ren)
    grid.add_element(obj=group_conv)

    assert grid.get_technology_groups_number() == 2
    assert grid.get_technology_groups() == [group_ren, group_conv]
    assert list(grid.get_technology_group_names()) == ["Renewables", "Conventional"]
    assert grid.get_elements_by_type(device_type=DeviceType.TechnologyGroup) == [group_ren, group_conv]

    idx_dict: dict[str, int] = grid.get_technology_group_indexing_dict()
    assert idx_dict[group_ren.idtag] == 0
    assert idx_dict[group_conv.idtag] == 1

    tech_solar: dev.Technology = dev.Technology(name="Solar", group=group_ren)
    tech_wind: dev.Technology = dev.Technology(name="Wind")
    assert tech_solar.group is group_ren
    assert tech_wind.group is None

    tech_wind.group = group_ren
    assert tech_wind.group is group_ren

    with pytest.raises(TypeError):
        tech_wind.group = "invalid"  # type: ignore[assignment]

    grid.add_technology(obj=tech_solar)
    grid.add_technology(obj=tech_wind)

    template, dep_lists = grid.get_dictionary_of_lists(elm_type=DeviceType.Technology)
    assert isinstance(template, dev.Technology)
    assert dep_lists[DeviceType.TechnologyGroup] == grid.technology_groups

    group_template, group_dep_lists = grid.get_dictionary_of_lists(elm_type=DeviceType.TechnologyGroup)
    assert isinstance(group_template, dev.TechnologyGroup)
    assert len(group_dep_lists) == 0

    # Deleting a TechnologyGroup must clear Technology.group pointers to it.
    grid.delete_element(obj=group_ren)
    assert grid.get_technology_groups_number() == 1
    assert tech_solar.group is None
    assert tech_wind.group is None


def test_technology_group_clean_copy_and_pack_unpack() -> None:
    """
    Verify clean_technologies, MultiCircuit.copy rebinding, and pack/unpack round-trip.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    group: dev.TechnologyGroup = dev.TechnologyGroup(name="Thermal", code="THM")
    tech: dev.Technology = dev.Technology(name="CCGT", code="CCGT", group=group)
    grid.add_technology_group(obj=group)
    grid.add_technology(obj=tech)

    # Copy must rebind Technology.group to the copied TechnologyGroup.
    copied: dev.MultiCircuit = grid.copy()
    assert len(copied.technology_groups) == 1
    assert len(copied.technologies) == 1
    assert copied.technologies[0].group is copied.technology_groups[0]
    assert copied.technologies[0].group is not group

    # Pack/unpack JSON round-trip must preserve TechnologyGroup and Technology.group.
    json_data = gather_model_as_jsons(circuit=grid)
    restored_json: dev.MultiCircuit = parse_veragrid_data(data=json_data)
    assert len(restored_json.technology_groups) == 1
    assert len(restored_json.technologies) == 1
    assert restored_json.technology_groups[0].name == "Thermal"
    assert restored_json.technologies[0].group is restored_json.technology_groups[0]

    # Pack/unpack legacy DataFrame round-trip must also preserve TechnologyGroup and Technology.group.
    dfs = gather_model_as_data_frames(circuit=grid, legacy=True)
    restored: dev.MultiCircuit = parse_veragrid_data(data=dfs)
    assert len(restored.technology_groups) == 1
    assert len(restored.technologies) == 1
    assert restored.technology_groups[0].name == "Thermal"
    assert restored.technologies[0].group is restored.technology_groups[0]

    # clean_technologies must clear dangling group pointers.
    orphan_group: dev.TechnologyGroup = dev.TechnologyGroup(name="Orphan")
    tech.group = orphan_group
    grid.clean_technologies()
    assert tech.group is None


def test_technology_group_gui_registration() -> None:
    """
    Verify GUI icon registration and Assets template_objects_dict registration.

    :return: None
    """
    grid: dev.MultiCircuit = dev.MultiCircuit()
    assoc_types = [elm.device_type for elm in grid.template_objects_dict["Associations"]]
    assert DeviceType.TechnologyGroup in assoc_types
    assert DeviceType.TechnologyGroup in DEV_ICONS_DICT
