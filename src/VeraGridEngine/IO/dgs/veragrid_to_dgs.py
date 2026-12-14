# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import VeraGridEngine.IO.dgs.writer as dgs_wtr


import math
from typing import Dict, List, Tuple


import VeraGridEngine.Devices as dev
from VeraGridEngine.basic_structures import Logger

import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.Devices.Branches.transformer_type import reverse_transformer_short_circuit_study


def circuit_to_dgs(
        grid: dev.MultiCircuit,
        t_idx: int | None,
        convert_gen_to_elmgenstat: bool,
        t: int | None,
        scn_idx: int,
) -> dgs_dev.DgsCircuit:
    """
    Convert MultiCircuit to DgsCircuit

    :param grid: MultiCircuit
    :param t_idx: time step (None for snapshot)
    :param convert_gen_to_elmgenstat: Convert generators to ElmGenstat depending on the technology assigned
    :param t: Deprecated compatibility alias for ``t_idx``
    :param scn_idx: Scenario index
    :return: DgsCircuit
    """
    # Normalize the legacy ``t`` argument into the canonical export time selector.
    if t_idx is None:
        export_t_idx: int | None = t
    else:
        export_t_idx = t_idx

    dgs_grid = dgs_dev.DgsCircuit()

    # general
    general = dgs_dev.General()
    general.ID = dgs_grid.new_id()
    general.Descr = "Version"
    general.Val = "5.0"
    dgs_grid.generals.append(general)

    # grid
    net = dgs_dev.ElmNet()
    net.ID = dgs_grid.new_id()
    net.loc_name = grid.name if grid.name != "" else "Grid"
    net.frnom = grid.fBase
    dgs_grid.elmnets.append(net)

    # Default load type. Assign to all loads so typ_id is never empty.
    typlod = dgs_dev.TypLod()
    typlod.ID = dgs_grid.new_id()
    typlod.loc_name = "Default Load Type"
    typlod.fold_id = net.ID

    # Defaults (voltage dependency coefficients)
    typlod.systp = 0
    typlod.phtech = 0

    typlod.aP = 1.0
    typlod.bP = 0.0
    typlod.kpu0 = 0.0
    typlod.kpu1 = 1.0
    typlod.kpu = 2.0

    typlod.aQ = 1.0
    typlod.bQ = 0.0
    typlod.kqu0 = 0.0
    typlod.kqu1 = 1.0
    typlod.kqu = 2.0

    dgs_grid.typlods.append(typlod)

    # buses
    bus2term_dict: Dict[dev.Bus, dgs_dev.ElmTerm] = dict()
    for bus in grid.buses:
        elm_term = dgs_wtr.convert_bus(bus, new_id=dgs_grid.new_id(), t=export_t_idx, scn_idx=scn_idx)
        dgs_grid.elmterms.append(elm_term)
        bus2term_dict[bus] = elm_term

        # int_grf = convert_bus_graphic(elm_term, bus, new_id=dgs_grid.new_id())
        # dgs_grid.intgrfs.append(int_grf)

    # Loads
    for load in grid.loads:
        e = dgs_wtr.convert_load(load, new_id=dgs_grid.new_id(), t=export_t_idx, scn_idx=scn_idx)

        # Folder/type linkage
        e.fold_id = net.ID
        e.typ_id = typlod.ID

        # Input mode/scaling
        e.mode_inp = "DEF"
        e.pf_recap = 0
        e.i_scale = 1

        # Provide S and cos(phi) consistent with P/Q
        p = float(e.plini)
        q = float(e.qlini)
        s = (p * p + q * q) ** 0.5
        e.slini = float(s)
        e.coslini = float(p / s) if s > 0.0 else 1.0

        term = bus2term_dict[load.bus]
        dgs_grid.elmlods.append(e)
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # Shunts
    for shunt in grid.shunts:
        term = bus2term_dict[shunt.bus]
        e = dgs_wtr.convert_shunt(shunt, new_id=dgs_grid.new_id(), ushnm_kv=term.uknom, t=export_t_idx,
                          scn_idx=scn_idx)
        e.fold_id = net.ID
        dgs_grid.elmshnts.append(e)
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # Controllable shunts
    for shunt in grid.controllable_shunts:
        term = bus2term_dict[shunt.bus]
        elmshnt, elmsvs = dgs_wtr.convert_controllable_shunt_to_dgs(
            shunt=shunt,
            new_id=dgs_grid.new_id(),
            fold_id=net.ID,
            t=export_t_idx,
            scn_idx=scn_idx,
        )

        if elmshnt is not None:
            elmshnt.ushnm = float(term.uknom)
            dgs_grid.elmshnts.append(elmshnt)
            dgs_grid.add_element_cubicles(element_id=elmshnt.ID, dgs_buses=[term])
        elif elmsvs is not None:
            dgs_grid.elmsvss.append(elmsvs)
            dgs_grid.add_element_cubicles(element_id=elmsvs.ID, dgs_buses=[term])
        else:
            pass

    # SVCs
    for svc in grid.svcs:
        term = bus2term_dict[svc.bus]
        elmsvs = dgs_wtr.convert_svc_to_dgs(
            svc=svc,
            new_id=dgs_grid.new_id(),
            fold_id=net.ID,
            t=export_t_idx,
            scn_idx=scn_idx,
        )
        dgs_grid.elmsvss.append(elmsvs)
        dgs_grid.add_element_cubicles(element_id=elmsvs.ID, dgs_buses=[term])

    # STATCOMs
    for statcom in grid.statcoms:
        term = bus2term_dict[statcom.bus]
        e = dgs_wtr.convert_statcom_to_dgs(
            statcom=statcom,
            new_id=dgs_grid.new_id(),
            fold_id=net.ID,
            t=export_t_idx,
            scn_idx=scn_idx,
        )
        dgs_grid.elmgenstats.append(e)
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # Synchronous compensators
    for sc in grid.synchronous_compensators:
        term = bus2term_dict[sc.bus]
        tpe, e = dgs_wtr.convert_synchronous_compensator(
            sc=sc,
            tpe_new_id=dgs_grid.new_id(),
            new_id=dgs_grid.new_id(),
            t=export_t_idx,
            scn_idx=scn_idx,
        )
        tpe.fold_id = net.ID
        e.fold_id = net.ID
        dgs_grid.typsyms.append(tpe)
        dgs_grid.elmsyms.append(e)
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # Static generators
    for stagen in grid.static_generators:
        e = dgs_wtr.convert_static_gen(stagen, new_id=dgs_grid.new_id(), t=export_t_idx, scn_idx=scn_idx)
        e.fold_id = net.ID
        term = bus2term_dict[stagen.bus]
        dgs_grid.elmgenstats.append(e)
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # Batteries
    for batt in grid.batteries:
        e = dgs_wtr.convert_battery(batt, new_id=dgs_grid.new_id(), t=export_t_idx, scn_idx=scn_idx)
        e.fold_id = net.ID
        term = bus2term_dict[batt.bus]
        dgs_grid.elmgenstats.append(e)
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # External grids
    for external_grid in grid.external_grids:
        element = dgs_wtr.convert_external_grid(
            external_grid=external_grid,
            new_id=dgs_grid.new_id(),
            fold_id=net.ID,
            t=export_t_idx,
            scn_idx=scn_idx,
        )
        dgs_grid.elmxnets.append(element)
        dgs_grid.add_element_cubicles(
            element_id=element.ID,
            dgs_buses=[bus2term_dict[external_grid.bus]],
        )

    # generators
    for gen in grid.generators:
        tech_list = gen.tech_list
        if len(gen.tech_list) > 0:
            tech_name = tech_list[0].name.lower()

            if ("pv" in tech_name or "batt" in tech_name or "wind" in tech_name) and convert_gen_to_elmgenstat:
                # This has to be a ElmGenstat
                e = dgs_wtr.convert_gen_to_static_gen(gen=gen, new_id=dgs_grid.new_id(), t=export_t_idx, scn_idx=scn_idx)
                e.fold_id = net.ID
                dgs_grid.elmgenstats.append(e)
            else:
                # Normal generator
                tpe, e = dgs_wtr.convert_generator(gen=gen,
                                           tpe_new_id=dgs_grid.new_id(),
                                           new_id=dgs_grid.new_id(),
                                           Sbase=grid.Sbase,
                                           t=export_t_idx,
                                           scn_idx=scn_idx)
                tpe.fold_id = net.ID
                e.fold_id = net.ID
                dgs_grid.typsyms.append(tpe)
                dgs_grid.elmsyms.append(e)

            # Add DSL composites
            # if "diesel" in tech_name:
            #     composite = generate_diesel_dsl_composite(dgs_grid=dgs_grid,
            #                                               name=f"{gen.name} composite",
            #                                               net_id=net.ID)
            #     e.c_pmod = composite.ID
            # elif "pv" in tech_name:
            #     composite = generate_pv_dsl_composite(dgs_grid=dgs_grid,
            #                                           name=f"{gen.name} composite",
            #                                           net_id=net.ID)
            #     e.c_pmod = composite.ID

        else:

            # generate the actual generator
            tpe, e = dgs_wtr.convert_generator(gen=gen,
                                       tpe_new_id=dgs_grid.new_id(),
                                       new_id=dgs_grid.new_id(),
                                       Sbase=grid.Sbase,
                                       t=export_t_idx,
                                       scn_idx=scn_idx)
            tpe.fold_id = net.ID
            e.fold_id = net.ID
            dgs_grid.typsyms.append(tpe)
            dgs_grid.elmsyms.append(e)

        term = bus2term_dict[gen.bus]
        dgs_grid.add_element_cubicles(element_id=e.ID, dgs_buses=[term])

    # sequence lines
    seq2typlne_dict: Dict[dev.SequenceLineType, dgs_dev.TypLne] = dict()
    for seq in grid.sequence_line_types:
        typtr2 = dgs_wtr.convert_sequence_line(seq=seq, new_id=dgs_grid.new_id())
        typtr2.fold_id = net.ID
        dgs_grid.typlnes.append(typtr2)
        seq2typlne_dict[seq] = typtr2

    # Export a DC equivalent only for systems used by a DC branch. Each
    # selected conductor has its own equivalent; AC catalogue entries are not
    # incorrectly exported as DC types.
    dc_cable2typlne_dict: Dict[tuple[dev.UndergroundLineType, int], dgs_dev.TypLne] = dict()

    # transformer types (base types)
    for trt in grid.transformer_types:
        typtr2 = dgs_wtr.convert_transformer_type(tr=trt, new_id=dgs_grid.new_id())
        typtr2.fold_id = net.ID
        dgs_grid.typtr2s.append(typtr2)

    # lines
    for line in grid.lines:
        tpe = seq2typlne_dict.get(line.template, None)
        export_length: float = dgs_wtr.get_line_export_length(line=line)

        if tpe is None:
            tpe = dgs_wtr.build_sequence_line_type_from_branch(
                line=line,
                new_id=dgs_grid.new_id(),
                sbase_mva=float(grid.Sbase),
                t=export_t_idx,
                scn_idx=scn_idx,
            )
            tpe.fold_id = net.ID
            dgs_grid.typlnes.append(tpe)

        e = dgs_dev.ElmLne()
        e.ID = dgs_grid.new_id()
        e.loc_name = line.name
        e.fold_id = net.ID
        e.typ_id = tpe.ID
        e.dline = export_length
        e.fline = 1.0
        e.nlnum = 1
        e.outserv = 0 if line.get_active_at(export_t_idx, scn_idx=scn_idx) else 1

        dgs_grid.elmlnes.append(e)
        dgs_grid.add_element_cubicles(
            element_id=e.ID,
            dgs_buses=[bus2term_dict[line.bus_from], bus2term_dict[line.bus_to]]
        )

    # DC lines export their selected Cable System equivalent. A line without a template is
    # still exportable, but its L/C fields remain blank rather than persisting
    # the runtime resistive reduction as measured cable data.
    dc_line: dev.DcLine
    for dc_line in grid.dc_lines:
        dc_typlne = dc_cable2typlne_dict.get((dc_line.template, dc_line.dc_conductor), None)
        if dc_typlne is None:
            if dc_line.template is not None:
                dc_typlne = dgs_wtr.convert_dc_cable_type(
                    cable_type=dc_line.template,
                    new_id=dgs_grid.new_id(),
                    frequency_hz=float(grid.fBase),
                    conductor=dc_line.dc_conductor,
                )
                dc_cable2typlne_dict[(dc_line.template, dc_line.dc_conductor)] = dc_typlne
            else:
                dc_typlne = dgs_wtr.build_resistive_dc_line_type(
                    line=dc_line,
                    new_id=dgs_grid.new_id(),
                    system_base_mva=float(grid.Sbase),
                    frequency_hz=float(grid.fBase),
                )
            dc_typlne.fold_id = net.ID
            dgs_grid.typlnes.append(dc_typlne)
        else:
            pass

        dc_element: dgs_dev.ElmLne = dgs_dev.ElmLne()
        dc_element.ID = dgs_grid.new_id()
        dc_element.loc_name = dc_line.name
        dc_element.fold_id = net.ID
        dc_element.typ_id = dc_typlne.ID
        dc_element.dline = float(dc_line.length)
        dc_element.fline = 1.0
        dc_element.nlnum = 1
        dc_element.outserv = 0 if dc_line.get_active_at(export_t_idx, scn_idx=scn_idx) else 1
        dgs_grid.elmlnes.append(dc_element)
        dgs_grid.add_element_cubicles(
            element_id=dc_element.ID,
            dgs_buses=[
                bus2term_dict[dc_line.bus_from],
                bus2term_dict[dc_line.bus_to],
            ],
        )

    # 2W transformers
    for tr in grid.transformers2w:
        # Get actual connected buses first (we will force TypTr2 nominal voltages from them)
        hv_bus, lv_bus = tr.get_buses_sorted_by_voltage()

        # Create ONE TypTr2 per ElmTr2. Reusing/caching transformer types can merge
        tpe = dgs_wtr.convert_transformer_type(tr=tr.get_transformer_type(Sbase=grid.Sbase), new_id=dgs_grid.new_id())
        tpe.fold_id = net.ID
        dgs_grid.typtr2s.append(tpe)

        if float(tpe.frnom) == 0.0:
            tpe.frnom = float(net.frnom)

        # Force nominal voltages from the actual connected buses (not from template)
        # to avoid template contamination and shared-type issues.
        tpe.utrn_h = float(hv_bus.Vnom)
        tpe.utrn_l = float(lv_bus.Vnom)
        dgs_wtr.set_tr2_type_connections_from_branch(tr=tr, tpe=tpe)

        # The importer rebuilds transformer R/X from TypTr2.uktr (%) + TypTr2.pcutr (kW).
        nominal_power: float = dgs_wtr.get_transformer_export_nominal_power(
            transformer=tr,
            sbase_mva=float(grid.Sbase),
            t=export_t_idx,
            scn_idx=scn_idx,
        )

        Pfe, Pcu, Vsc, I0, Sn = reverse_transformer_short_circuit_study(
            R=float(tr.R),
            X=float(tr.X),
            G=float(tr.G),
            B=float(tr.B),
            rate=nominal_power,
            Sbase=float(grid.Sbase),
        )

        tpe.pfe = float(Pfe)
        tpe.pcutr = float(Pcu)
        tpe.uktr = float(Vsc)
        tpe.curmg = float(I0)
        tpe.strn = float(Sn)

        e = dgs_dev.ElmTr2()
        e.ID = dgs_grid.new_id()
        e.loc_name = tr.name
        e.typ_id = tpe.ID
        e.ntnum = 1
        e.ratfac = 1
        e.outserv = 0 if tr.get_active_at(export_t_idx, scn_idx=scn_idx) else 1

        # PF-like folder placement
        e.fold_id = net.ID

        # Export tap fields from VeraGrid -> TypTr2/ElmTr2
        dgs_wtr.set_tr2_tap_fields_from_vgrid(tr=tr, tpe=tpe, e=e, t=export_t_idx, logger=dgs_grid.logger,
                                       scn_idx=scn_idx)
        dgs_wtr.set_tr2_tap_control_fields_from_vgrid(tr=tr, element=e, t=export_t_idx,
                                               scn_idx=scn_idx)

        dgs_grid.elmtr2s.append(e)

        # Preserve branch orientation as stored in VeraGrid (bus_from -> bus_to)
        dgs_grid.add_element_cubicles(
            element_id=e.ID,
            dgs_buses=[bus2term_dict[tr.bus_from],
                       bus2term_dict[tr.bus_to]]
        )

    # Switches
    for switch in grid.switch_devices:
        typ_switch = dgs_wtr.convert_switch_to_dgs_type(
            switch=switch,
            new_id=dgs_grid.new_id(),
            fold_id=net.ID,
            sbase_mva=float(grid.Sbase),
            t=export_t_idx,
            scn_idx=scn_idx,
        )
        dgs_grid.typswitches.append(typ_switch)

        switch_iuse, switch_usage = dgs_wtr.switch_graphic_type_to_pf_usage(graphic_type=switch.graphic_type)

        element = dgs_dev.ElmCoup()
        element.ID = dgs_grid.new_id()
        element.loc_name = switch.name
        element.fold_id = net.ID
        element.typ_id = typ_switch.ID
        element.aUsage = switch_usage
        element.nneutral = 0
        element.nphase = 3
        element.on_off = 1 if switch.get_active_at(export_t_idx, scn_idx=scn_idx) else 0

        dgs_grid.elmcoups.append(element)
        dgs_wtr.add_element_cubicles_with_state(
            dgs_grid=dgs_grid,
            element_id=element.ID,
            dgs_buses=[bus2term_dict[switch.bus_from], bus2term_dict[switch.bus_to]],
            switch_state=element.on_off,
            switch_type_id=typ_switch.ID,
            switch_iuse=switch_iuse,
            switch_usage=switch_usage,
        )

    # Series reactances
    for series_reactance in grid.series_reactances:
        element = dgs_wtr.convert_branch_impedance_to_elm_sind(
            branch=series_reactance,
            new_id=dgs_grid.new_id(),
            fold_id=net.ID,
            sbase_mva=float(grid.Sbase),
            t=export_t_idx,
            scn_idx=scn_idx,
        )
        dgs_grid.elmsinds.append(element)
        dgs_grid.add_element_cubicles(
            element_id=element.ID,
            dgs_buses=[bus2term_dict[series_reactance.bus_from], bus2term_dict[series_reactance.bus_to]],
        )

    # 3W transformers
    for transformer3w in grid.transformers3w:
        typtr3, elmtr3, ordered_buses = dgs_wtr.build_typtr3_and_elmtr3(
            tr3=transformer3w,
            type_id=dgs_grid.new_id(),
            element_id=dgs_grid.new_id(),
            fold_id=net.ID,
            t=export_t_idx,
            sbase_mva=float(grid.Sbase),
            scn_idx=scn_idx,
        )
        dgs_grid.typtr3s.append(typtr3)
        dgs_grid.elmtr3s.append(elmtr3)
        dgs_grid.add_element_cubicles(
            element_id=elmtr3.ID,
            dgs_buses=[bus2term_dict[ordered_buses[0]],
                       bus2term_dict[ordered_buses[1]],
                       bus2term_dict[ordered_buses[2]]],
        )

    return dgs_grid
