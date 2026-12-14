# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import math
from typing import Set, Tuple, Dict, List
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.enumerations import DynamicSimulationMode, IslandReferencePolicy
import VeraGridEngine.Devices as dev
import VeraGridEngine.IO.dgs.devices as dgs_dev
import VeraGridEngine.IO.dgs.parser as dgs_rdr


def dgs_to_circuit(path: str,
                   use_vsc_for_injections: bool = False,
                   use_dynamic_information: bool = False,
                   dynamic_simulation_mode: DynamicSimulationMode | None = None,
                   logger_: Logger | None = None,
                   use_complete_models_for_injections: bool = False) -> dev.MultiCircuit:
    """
    Dgs to circuit.

    :param path: path parameter.
    :param use_vsc_for_injections: use_vsc_for_injections parameter.
    :param use_complete_models_for_injections: Compose supported DGS injection controllers with internal DC equations.
    :param use_dynamic_information: Import dynamic DGS equations when available.
    :param dynamic_simulation_mode: Explicit RMS or EMT destination for imported dynamic models.
    :param logger_: Import diagnostics sink. Without one, unsupported nonideal DC current sources are rejected.
    :return: Function result.
    """
    logger = Logger() if logger_ is None else logger_

    if use_complete_models_for_injections:
        if use_vsc_for_injections:
            raise ValueError("Complete injection models and VSC injection conversion are exclusive")
        if not use_dynamic_information or dynamic_simulation_mode != DynamicSimulationMode.RMS:
            raise ValueError("Complete injection models require RMS dynamic DGS import")

    dgs_grid = dgs_dev.DgsCircuit()
    dgs_grid.parse_dgs(path)
    if dgs_grid.elmpvsyss:
        logger.add_warning("Photovoltaic systems are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmpvsyss), device_class="ElmPvsys")
    else:
        pass
    if dgs_grid.elmgndswts:
        logger.add_warning("Grounding switches are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmgndswts), device_class="ElmGndswt")
    else:
        pass
    if dgs_grid.elmclocks:
        logger.add_warning("Clock objects are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmclocks), device_class="ElmClock")
    else:
        pass
    legacy_dynamic_count: int = (len(dgs_grid.elmpco__4s) + len(dgs_grid.elmpco__17s)
                                 + len(dgs_grid.elmpmu__6s) + len(dgs_grid.elmvco__1s) + len(dgs_grid.elmpco__2s)
                                 + len(dgs_grid.elmpmu__1s) + len(dgs_grid.elmpmu__17s))
    if legacy_dynamic_count:
        logger.add_warning("Legacy dynamic-model subtypes are not yet converted to VeraGrid devices",
                           value=legacy_dynamic_count)
    else:
        pass
    if dgs_grid.elmrecs or dgs_grid.elmdcus:
        logger.add_warning("Rectifier and DC-unit objects are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmrecs) + len(dgs_grid.elmdcus))
    else:
        pass
    if dgs_grid.elmshntctrls:
        logger.add_warning("Shunt controllers are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmshntctrls), device_class="ElmShntctrl")
    else:
        pass
    if dgs_grid.intdvars:
        logger.add_warning("System-stage variable records are not yet applied to VeraGrid devices",
                           value=len(dgs_grid.intdvars), device_class="IntDvar")
    else:
        pass
    if dgs_grid.elmfrls:
        logger.add_warning("ElmFrl elements are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmfrls), device_class="ElmFrl")
    else:
        pass
    if dgs_grid.elmcompares:
        logger.add_warning("Signal-comparison elements are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmcompares), device_class="ElmCompare")
    else:
        pass
    if dgs_grid.elmfiles:
        logger.add_warning("File-backed inputs are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmfiles), device_class="ElmFile")
    else:
        pass
    if dgs_grid.typasms:
        logger.add_warning("Induction motor types are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.typasms), device_class="TypAsm")
    else:
        pass
    if dgs_grid.relfdetalsts:
        logger.add_warning("Starting and fault-detection relays are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.relfdetalsts), device_class="RelFdetalst")
    else:
        pass
    if dgs_grid.relfdetaegalsts:
        logger.add_warning("Starting and fault-detection relays are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.relfdetaegalsts), device_class="RelFdetaegalst")
    else:
        pass
    if dgs_grid.typlodinds:
        logger.add_warning("Mixed static and motor load types are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.typlodinds), device_class="TypLodind")
    else:
        pass
    if dgs_grid.elmsecctrls:
        logger.add_warning("Secondary active-power controllers are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmsecctrls), device_class="ElmSecctrl")
    else:
        pass
    if dgs_grid.elmcabsyss:
        logger.add_warning("Cable system objects are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.elmcabsyss), device_class="ElmCabsys")
    else:
        pass
    if dgs_grid.typcabmults:
        logger.add_warning("Multicore cable types are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.typcabmults), device_class="TypCabmult")
    else:
        pass
    if dgs_grid.typhmccurs:
        logger.add_warning("Harmonic source spectra are not yet converted to VeraGrid devices",
                           value=len(dgs_grid.typhmccurs), device_class="TypHmccur")
    else:
        pass
    # These classes have no DGS element model: the reader only counts their
    # dropped rows, so report them here instead of losing the equipment silently.
    dropped_dc_voltage_sources: int = dgs_grid.unknown_class_row_counts.get("ElmDcubi", 0)
    if dropped_dc_voltage_sources:
        logger.add_warning("Two-terminal DC voltage sources are not yet converted to VeraGrid devices",
                           value=dropped_dc_voltage_sources, device_class="ElmDcubi")
    else:
        pass
    dropped_dc_current_sources: int = dgs_grid.unknown_class_row_counts.get("ElmDci", 0)
    if dropped_dc_current_sources:
        logger.add_warning("Single-terminal DC current sources are not yet converted to VeraGrid devices",
                           value=dropped_dc_current_sources, device_class="ElmDci")
    else:
        pass
    dropped_batteries: int = dgs_grid.unknown_class_row_counts.get("ElmBatterybi", 0)
    if dropped_batteries:
        logger.add_warning("Two-terminal batteries are not yet converted to VeraGrid devices",
                           value=dropped_batteries, device_class="ElmBatterybi")
    else:
        pass
    dropped_lv_load_types: int = dgs_grid.unknown_class_row_counts.get("TypLodlv", 0)
    if dropped_lv_load_types:
        logger.add_warning("Low-voltage load types are not yet converted to VeraGrid devices",
                           value=dropped_lv_load_types, device_class="TypLodlv")
    else:
        pass

    # A direct conversion without a diagnostic sink must not silently return
    # a network missing a nonideal DC source. FileOpen supplies its logger and
    # can instead report each omitted device while retaining supported rows.
    if logger_ is None:
        current_source: dgs_dev.ElmDcibi
        for current_source in dgs_grid.elmdcibis:
            if current_source.Gi != 0.0 or current_source.Ci != 0.0:
                raise ValueError(
                    "DGS ElmDcibi: only complete ideal DC current sources are supported "
                    "(Gi = Ci = 0); supply an import logger to report omitted equipment"
                )
            else:
                pass
    else:
        pass

    # The DGS parser has no numeric array payload for these WECC limiter curves.
    # Use the exported scalar Imax limit when importing their RMS controllers.
    has_wecc_vdl_lookup = bool(
        use_dynamic_information
        and dynamic_simulation_mode == DynamicSimulationMode.RMS
        and not use_vsc_for_injections
        and any(
            block.loc_name == "VDL"
            and any("lapprox" in equation for equation in block.equations_raw)
            for block in dgs_grid.blkdefs
        )
    )

    # if has_wecc_vdl_lookup:
    #     logger.add_warning(
    #         "WECC VDL lookup curves unavailable; using exported Imax as current limit",
    #         device_class="ElmGenstat",
    #     )

    grid = dev.MultiCircuit()

    # Apply the project base before converting any per-unit equipment values.
    if len(dgs_grid.intprjs) == 1:
        project_base: float = dgs_grid.intprjs[0].Sbase
        if math.isfinite(project_base) and project_base > 0.0:
            grid.Sbase = project_base
        else:
            logger.add_warning("Project base power is missing or invalid; using the default",
                               value=project_base, device_class="IntPrj")
        # Compare only settings within this project, excluding library or nested projects.
        project_id: str | None = dgs_rdr.ref_id(dgs_grid.intprjs[0].ID)
        settings_folders: set[str] = {folder.ID for folder in dgs_grid.setfolds
                                      if project_id is not None and dgs_rdr.ref_id(folder.fold_id) == project_id}
        for settings in dgs_grid.setprjs:
            if (dgs_rdr.ref_id(settings.fold_id) in settings_folders and settings.raw_pfd_payload is None
                    and math.isfinite(settings.Sbase) and settings.Sbase > 0.0
                    and math.isfinite(project_base) and project_base > 0.0
                    and not math.isclose(settings.Sbase, project_base, rel_tol=1e-9)):
                logger.add_warning("Project and calculation settings specify different base powers",
                                   device=settings.loc_name, device_class="SetPrj",
                                   value=settings.Sbase, expected_value=project_base)
            else:
                pass
    elif len(dgs_grid.intprjs) > 1:
        logger.add_warning("Multiple project records make the system base ambiguous; using the default",
                           value=len(dgs_grid.intprjs), device_class="IntPrj")
    else:
        pass
    baseMVA = grid.Sbase

    # --- frequency ---
    if len(dgs_grid.elmnets) > 0:
        frnom = dgs_grid.elmnets[0].frnom
        if frnom is None or float(frnom) <= 0.0:
            frequency = 50.0
        else:
            frequency = float(frnom)
    else:
        frequency = 50.0
    # Native equipment construction and RMS initialization read the circuit
    # base as well as individual device frequencies. Keep both consistent.
    grid.fBase = frequency

    # StaCubic dictionaries
    sta_cubic_dict, cubics_by_objid = dgs_rdr.build_stacubic_mappings(stacubics=dgs_grid.stacubics)
    phase_map = dgs_rdr.build_phase_map(stacubics=dgs_grid.stacubics, logger=logger)

    pos_by_objid: Dict[str, Tuple[float, float]] = dgs_rdr.build_graphics_positions(intgrfs=dgs_grid.intgrfs)
    area_by_id: Dict[str, dev.Area] = dgs_rdr.add_elmarea_areas(dgs_grid=dgs_grid, grid=grid)
    zone_by_id: Dict[str, dev.Zone] = dgs_rdr.add_elmzone_zones(dgs_grid=dgs_grid, grid=grid)
    branch_group_by_id: Dict[str, dev.BranchGroup] = dgs_rdr.add_elmbranch_groups(dgs_grid=dgs_grid, grid=grid)
    bus_by_term_id: Dict[str, dev.Bus] = dgs_rdr.add_dgs_terminal_buses(
        dgs_grid=dgs_grid,
        grid=grid,
        pos_by_objid=pos_by_objid,
    )
    dgs_rdr.assign_elmterm_area_references(dgs_grid=dgs_grid, bus_by_term_id=bus_by_term_id, area_by_id=area_by_id)
    dgs_rdr.assign_elmterm_zone_references(dgs_grid=dgs_grid, bus_by_term_id=bus_by_term_id, zone_by_id=zone_by_id)

    typ_sym_dict: Dict[str, dgs_dev.TypSym] = dgs_rdr.build_typsym_dict(dgs_grid=dgs_grid)
    typ_asmo_dict: Dict[str, dgs_dev.TypAsmo] = dgs_rdr.build_typasmo_dict(dgs_grid=dgs_grid)
    typ_switch_dict: Dict[str, dgs_dev.TypSwitch] = dgs_rdr.build_typswitch_dict(dgs_grid=dgs_grid)

    # switches (PowerFactory/DGS: ElmCoup is the real device; StaCubic resolves connectivity)
    switch_by_cubic_id: Dict[str, dgs_dev.StaSwitch] = dgs_rdr.build_switch_by_cubic_id(staswitchs=dgs_grid.staswitchs)

    dgs_rdr.add_elmcoup_switches(
        dgs_grid=dgs_grid,
        grid=grid,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        typ_switch_dict=typ_switch_dict,
        baseMVA=baseMVA,
        logger=logger,
    )
    dgs_rdr.add_dgs_dc_sources_and_valves(
        dgs_grid=dgs_grid, grid=grid, stacubic_dict=sta_cubic_dict,
        cubics_by_objid=cubics_by_objid, bus_by_term_id=bus_by_term_id,
        logger=logger,
    )

    dgs_rdr.add_elmsym_generators(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        typsym_dict=typ_sym_dict,
        baseMVA=baseMVA,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
    )
    dgs_rdr.add_elmasm_generators(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        typasmo_dict=typ_asmo_dict,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
    )
    dgs_rdr.add_elmvac_loads(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
    )
    dgs_rdr.add_elmbattery_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        use_dynamic_information=use_dynamic_information,
    )
    dgs_rdr.add_elmlod_loads(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        phase_map=phase_map,
        switch_by_cubic_id=switch_by_cubic_id,
    )
    complete_injection_hosts: List[dev.DynamicDevice] = list()
    dgs_rdr.add_elmgenstat_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        use_vsc_for_injections=use_vsc_for_injections,
        use_complete_models_for_injections=use_complete_models_for_injections,
        complete_injection_hosts=complete_injection_hosts,
        has_wecc_vdl_lookup=has_wecc_vdl_lookup,
        aggregate_native_sources=use_dynamic_information,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
    )
    dgs_rdr.bind_dgs_station_voltage_controls(
        dgs_grid=dgs_grid, grid=grid, bus_by_term_id=bus_by_term_id, logger=logger)
    # Alex review required: validate the bipolar VSC for balanced/three-phase load flow and short circuit.
    dgs_rdr.add_elmvsc_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        frequency_hz=frequency,
    )
    # Alex review required: validate the monopolar VSC for balanced/three-phase load flow and short circuit.
    dgs_rdr.add_elmvscmono_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        frequency_hz=frequency,
    )
    dgs_rdr.add_elmxnet_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
    )
    dgs_rdr.add_elmshnt_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        phase_map=phase_map,
        frequency=frequency,
        switch_by_cubic_id=switch_by_cubic_id,
    )
    dgs_rdr.add_elmsvs_devices(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        use_vsc_for_injections=use_vsc_for_injections,
        use_complete_models_for_injections=use_complete_models_for_injections,
        complete_injection_hosts=complete_injection_hosts,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
    )

    # Loads (LV)
    if len(dgs_grid.elmlodlvs) > 0 or len(dgs_grid.elmlodlvps) > 0:
        logger.add_warning(
            f"ElmLodlv/ElmLodlvp found but no P/Q fields available in DGS schema",
            device_class="ElmLodlv/ElmLodlvp",
        )

    typ_lne_dict: Dict[str, dev.SequenceLineType]
    dc_cable_type_dict: Dict[str, dev.UndergroundLineType]
    source_line_type_dict: Dict[str, dgs_dev.TypLne]
    typ_lne_dict, dc_cable_type_dict, source_line_type_dict = dgs_rdr.build_typlne_templates(
        dgs_grid=dgs_grid,
        grid=grid,
        logger=logger,
    )
    underground_cable_type_dict: Dict[str, dev.UndergroundCableType] = dgs_rdr.build_typcab_catalogue(
        dgs_grid=dgs_grid,
        grid=grid,
        logger=logger,
    )
    underground_line_type_dict: Dict[str, dev.UndergroundLineType] = dgs_rdr.build_typcabsys_templates(
        dgs_grid=dgs_grid,
        grid=grid,
        cable_type_dict=underground_cable_type_dict,
        logger=logger,
    )
    typ_con_raw_dict, wire_type_dict = dgs_rdr.build_typcon_catalogues(dgs_grid=dgs_grid, grid=grid)
    overhead_line_type_dict: Dict[str, dev.OverheadLineType] = dgs_rdr.add_typtow_templates(
        dgs_grid=dgs_grid,
        grid=grid,
        typcon_raw_dict=typ_con_raw_dict,
        wire_type_dict=wire_type_dict,
        typlne_dict=typ_lne_dict,
        cubics_by_objid=cubics_by_objid,
        phase_map=phase_map,
        frequency=frequency,
        logger=logger,
    )
    typtr2_dict, typtr2_raw_dict = dgs_rdr.build_typtr2_templates(dgs_grid=dgs_grid, grid=grid)
    typtr3_dict: Dict[str, dgs_dev.TypTr3] = dgs_rdr.build_typtr3_dict(dgs_grid=dgs_grid)
    typtr4_dict: Dict[str, dgs_dev.TypTr4] = dgs_rdr.build_typtr4_dict(dgs_grid=dgs_grid)
    typ_sind_raw_dict: Dict[str, dgs_dev.TypSind] = dgs_rdr.build_typsind_dict(dgs_grid=dgs_grid)

    # ------------------------------------------------------------
    # Fallback map: ElmLne.ID -> typ_id from ElmLnesec
    # Some PowerFactory exports omit ElmLne.typ_id and store it in ElmLnesec.typ_id.
    # In some cases, ElmLnesec.fold_id references an IntFolder chain; we climb until we reach an ElmLne.
    # ------------------------------------------------------------
    line_type_by_line_id, line_sections_by_line_id = dgs_rdr.build_line_section_type_maps(
        dgs_grid=dgs_grid,
        logger=logger,
    )

    # ------------------------------------------------------------
    # Tower coupling helper: ElmTow may define the line template (TypTow) instead of ElmLne.typ_id.
    # We build a direct mapping Line.ID -> OverheadLineType so convert_dgs_to_line can proceed
    # even when typ_id is missing, and apply the proper template immediately.
    # ------------------------------------------------------------
    tower_template_by_line_id: Dict[str, dev.OverheadLineType] = dgs_rdr.build_tower_template_by_line_id(
        dgs_grid=dgs_grid,
        overhead_line_type_dict=overhead_line_type_dict,
    )

    line_by_dgs_id: Dict[str, List[dev.Line]] = dgs_rdr.add_elmlne_lines(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        typlne_dict=typ_lne_dict,
        dc_cable_type_dict=dc_cable_type_dict,
        source_line_type_dict=source_line_type_dict,
        overhead_line_type_dict=overhead_line_type_dict,
        underground_line_type_dict=underground_line_type_dict,
        line_type_by_line_id=line_type_by_line_id,
        line_sections_by_line_id=line_sections_by_line_id,
        tower_template_by_line_id=tower_template_by_line_id,
        frequency=frequency,
        baseMVA=baseMVA,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        branch_group_by_id=branch_group_by_id,
        phase_map=phase_map,
    )
    dgs_rdr.apply_elmtow_tower_coupling(
        dgs_grid=dgs_grid,
        line_by_dgs_id=line_by_dgs_id,
        overhead_line_type_dict=overhead_line_type_dict,
        baseMVA=baseMVA,
        frequency=frequency,
        logger=logger,
        grid=grid,
    )

    dgs_rdr.add_elmzpu_series_reactances(
        dgs_grid=dgs_grid,
        grid=grid,
        bus_by_term_id=bus_by_term_id,
        stacubic_dict=sta_cubic_dict,
        cubics_by_objid=cubics_by_objid,
        logger=logger,
        baseMVA=baseMVA,
        branch_group_by_id=branch_group_by_id,
    )
    dgs_rdr.add_elmscap_series_reactances(
        dgs_grid=dgs_grid,
        grid=grid,
        bus_by_term_id=bus_by_term_id,
        stacubic_dict=sta_cubic_dict,
        cubics_by_objid=cubics_by_objid,
        logger=logger,
        baseMVA=baseMVA,
        branch_group_by_id=branch_group_by_id,
    )
    dgs_rdr.add_elmsind_series_reactances(
        dgs_grid=dgs_grid,
        grid=grid,
        bus_by_term_id=bus_by_term_id,
        stacubic_dict=sta_cubic_dict,
        cubics_by_objid=cubics_by_objid,
        typsind_raw_dict=typ_sind_raw_dict,
        logger=logger,
        baseMVA=baseMVA,
        branch_group_by_id=branch_group_by_id,
        switch_by_cubic_id=switch_by_cubic_id,
    )
    dgs_rdr.add_elmtr2_transformers(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        typtr2_dict=typtr2_dict,
        typtr2_raw_dict=typtr2_raw_dict,
        frequency=frequency,
        baseMVA=baseMVA,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        branch_group_by_id=branch_group_by_id,
        phase_map=phase_map,
    )
    dgs_rdr.add_elmtr3_transformers(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        typtr3_dict=typtr3_dict,
        baseMVA=baseMVA,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        branch_group_by_id=branch_group_by_id,
    )

    dgs_rdr.add_elmtr4_transformers(
        dgs_grid=dgs_grid,
        grid=grid,
        stacubic_dict=sta_cubic_dict,
        typtr4_dict=typtr4_dict,
        baseMVA=baseMVA,
        logger=logger,
        cubics_by_objid=cubics_by_objid,
        bus_by_term_id=bus_by_term_id,
        switch_by_cubic_id=switch_by_cubic_id,
        branch_group_by_id=branch_group_by_id,
    )
    dgs_rdr.bind_dgs_vsc_remote_reactive_control(
        dgs_grid=dgs_grid, grid=grid, bus_by_term_id=bus_by_term_id,
        logger=logger,
    )

    dgs_rdr.set_generators_nominal_frequency(grid=grid, frequency=frequency)
    dgs_rdr.set_generator_capability_curves(grid=grid, dgs_grid=dgs_grid, logger=logger)

    # Select the case policy after all static devices and their connections are known.
    if grid.get_declared_ac_reference_buses(t_idx=None, scn_idx=0):
        grid.island_reference_policy = IslandReferencePolicy.DeclaredReference
    else:
        logger.add_warning("DGS case declares no active AC reference; using PV promotion.")

    if use_dynamic_information:
        if dynamic_simulation_mode is None:
            logger.add_error(
                msg=(
                    "DGS dynamic model import requires an explicit RMS or EMT "
                    "simulation mode"
                ),
            )
        else:

            dgs_dyn_parser = dgs_rdr.DynDgsParser(dgs_grid=dgs_grid,
                                                  grid=grid,
                                                  dynamic_simulation_mode=dynamic_simulation_mode,
                                                  logger=logger)

            # Resolve physical terminals before constructing any device template.
            dgs_dyn_parser.classify_static_dev_and_build_missing_models()
            prepared_actuator_count: int = dgs_dyn_parser.prepare_dgs_logical_actuator_topology()

            # Install each imported instance when its exact physical host is known.
            dgs_dyn_parser.dynamic_model_import.convert_and_add_templates()
            dgs_dyn_parser.dynamic_model_import.apply_templates_to_devices()

            # Rebuild templates for injections
            if use_complete_models_for_injections:
                imported_template_ids: Set[int] = set(
                    id(template) for template in dgs_dyn_parser.conversion_result.templates_by_root_dgs_id.values()
                )
                imported_template_ids.update(
                    id(part.template)
                    for parts in dgs_dyn_parser.conversion_result.partitions_by_root_dgs_id.values()
                    for part in parts if part.template is not None)
                missing_dgs_models: List[str] = list(
                    host.name for host in complete_injection_hosts
                    if host.rms_template is None
                    or id(host.rms_template) not in imported_template_ids
                )
                if missing_dgs_models:
                    logger.add_warning(
                        msg="DGS complete injection models unavailable; retaining imported static equipment",
                        value=", ".join(missing_dgs_models),
                    )
                else:
                    pass
            else:
                pass

            dgs_dyn_parser.prepare_dgs_circuit_for_rms()
            if not dgs_dyn_parser.dynamic_model_import.finalize_partitioned_roots():
                dgs_dyn_parser.prepare_dgs_circuit_for_rms()
            else:
                pass
            if dynamic_simulation_mode == DynamicSimulationMode.RMS:
                dgs_rdr.install_dgs_shunt_controllers(circuit=grid, source=dgs_grid, logger=logger)
                dgs_rdr.install_dgs_transformer_controllers(circuit=grid, source=dgs_grid, logger=logger)
            else:
                pass
            if use_complete_models_for_injections:
                for host in complete_injection_hosts:
                    base_template: RmsModelTemplate | None = host.rms_template
                    if isinstance(base_template, RmsModelTemplate):
                        complete_template = dgs_rdr.build_complete_injection_template(
                            vfactory=grid.var_factory,
                            base_template=base_template,
                            name=f"{host.name} complete injection RMS model",
                        )
                        grid.add_rms_model(complete_template)
                        # Clone the complete declaration together, then retain
                        # the definitive instance for later reference binding.
                        host.rms_template = complete_template
                        root_dgs_id: str
                        for root_dgs_id in dgs_dyn_parser.conversion_result.templates_by_root_dgs_id:
                            if dgs_dyn_parser.conversion_result.templates_by_root_dgs_id[root_dgs_id] is base_template:
                                dgs_dyn_parser.conversion_result.templates_by_root_dgs_id[
                                    root_dgs_id] = complete_template
                                dgs_dyn_parser.conversion_result.models_by_root_dgs_id[root_dgs_id] = host.rms_model
                            else:
                                pass
                        # A partitioned root keeps its installed template too, for the final source report.
                        parts: List[dgs_rdr.DgsModelPartition]
                        for parts in dgs_dyn_parser.conversion_result.partitions_by_root_dgs_id.values():
                            part: dgs_rdr.DgsModelPartition
                            for part in parts:
                                if part.template is base_template:
                                    part.template = complete_template
                                else:
                                    pass
                    else:
                        logger.add_warning(
                            "Complete injection has no RMS controller to enclose",
                            device=host.name,
                            device_class="ElmGenstat",
                        )
            else:
                pass

            if dynamic_simulation_mode == DynamicSimulationMode.RMS:
                dgs_dyn_parser.prepare_dc_equipment_commands()
            else:
                pass

            # Complete links directly between the definitive device-owned instances.
            dgs_dyn_parser.complete_model_references()
            bound_actuator_count: int = dgs_dyn_parser.bind_dgs_logical_actuator_runtime()
            if bound_actuator_count != prepared_actuator_count:
                logger.add_warning(
                    msg="DGS logical actuator import context retained after incomplete binding",
                    value=bound_actuator_count,
                    expected_value=prepared_actuator_count,
                )
            else:
                pass
            dgs_dyn_parser.bind_dgs_switch_event_runtime()
            if dynamic_simulation_mode == DynamicSimulationMode.RMS:
                dgs_dyn_parser.import_events()
            else:
                pass
            # Every link is final here: wire the remote network measurements,
            # then report the device inputs that nothing provides.
            dgs_dyn_parser.dynamic_model_import.add_network_measurement_blocks_to_devices()
            dgs_dyn_parser.dynamic_model_import.report_inputs_without_source()


    else:
        pass

    if use_dynamic_information and dynamic_simulation_mode == DynamicSimulationMode.RMS:
        for source_asm in dgs_grid.elmasms:
            # Report missing induction models without discarding independent
            # equipment that was successfully imported into the same circuit.
            if source_asm.outserv == 0 and source_asm.idfig in (0, 2):
                source_id: str | None = dgs_rdr.ref_id(source_asm.ID)
                count: int = dgs_rdr.get_parallel_device_count(int(source_asm.ngnum))
                expected_ids: set[str | None] = set(
                    dgs_rdr.get_parallel_device_idtag(source_id, index, count) for index in range(count))
                imported_hosts: list[dev.Generator] = list(
                    host for host in grid.generators if host.idtag in expected_ids)
                if not imported_hosts or any(host.rms_template is None for host in imported_hosts):
                    logger.add_warning(
                        msg="DGS RMS model skipped: native ElmAsm model could not be constructed and bound",
                        device=source_asm.loc_name, device_class=source_asm.element_type,
                        value=source_asm.ID,
                    )
                else:
                    pass
            else:
                pass
    else:
        pass

    return grid
