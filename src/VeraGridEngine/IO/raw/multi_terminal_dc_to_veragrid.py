"""Convert PSS/E multi-terminal DC networks to native VeraGrid topology."""

import math
from typing import Any
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.enumerations import LccControlType, LccOperatingMode, LccPole
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.versioned.base.multi_terminal_dc import RawMultiTerminalDCConverter, RawMultiTerminalDCBus, RawMultiTerminalDCLink


def map_multi_terminal_networks(circuit: PsseCircuit, grid: MultiCircuit, buses: dict[str, Bus],
                                representative: dict[int, Bus], logger: Logger) -> None:
    """Build DC buses, lines and converter equivalents for supported PSS/E networks.

    :param circuit: Inspected PSS/E circuit.
    :param grid: Destination VeraGrid circuit.
    :param buses: Native buses keyed by PSS/E bus or bus:node code.
    :param representative: Fallback node buses keyed by PSS/E bus number.
    :param logger: Receives mapping diagnostics.
    :return: None.
    """
    terminal_nodes: dict[tuple[int, str], set[int]] = dict()
    for terminal in circuit.equipment_terminals:
        if terminal.TYPE == "N" and terminal.NI > 0:
            terminal_key: tuple[int, str] = (terminal.IBUS, terminal.EQID.strip())
            if terminal_key not in terminal_nodes:
                terminal_nodes[terminal_key] = set()
            else:
                pass
            terminal_nodes[terminal_key].add(terminal.NI)
        else:
            pass
    for network in circuit.multi_terminal_dc_networks:
        raw_buses: list[RawMultiTerminalDCBus] = [item for item in circuit.multi_terminal_dc_buses if item.NAME == network.NAME]
        raw_lines: list[RawMultiTerminalDCLink] = [item for item in circuit.multi_terminal_dc_links if item.NAME == network.NAME]
        raw_converters: list[RawMultiTerminalDCConverter] = [item for item in circuit.multi_terminal_dc_converters if item.NAME == network.NAME]
        dc_records: list[dict[str, Any]] = [dict(record_index=item.IDC, name=item.DCNAME,
                                                 candidate_voltage_kv=item.saved_voltage_kv,
                                                 grounding_resistance=item.RGRND, second_bus=item.IDC2,
                                                 ac_bus=item.IB) for item in raw_buses]
        names: dict[int, str] = {item.IDC: item.DCNAME for item in raw_buses}
        lines: list[dict[str, Any]] = [dict(record_index=index, from_dc_bus_index=item.IDC, to_dc_bus_index=item.JDC,
                                           from_dc_bus_name=names.get(item.IDC, ""),
                                           to_dc_bus_name=names.get(item.JDC, ""), circuit_id=item.CKT,
                                           resistance_ohm=item.RDC, inductance_mh=item.LDC)
                                       for index, item in enumerate(raw_lines, start=1)]
        converters: list[dict[str, Any]] = list()
        for item in raw_converters:
            linked_buses: list[int] = [bus.IDC for bus in raw_buses if bus.IB == item.IB and item.IB != 0]
            dc_index: int | None = item.saved_dc_bus_index
            if dc_index is None and len(linked_buses) == 1:
                dc_index = linked_buses[0]
            else:
                pass
            converters.append(dict(bus=item.IB, stored_dc_bus_index=dc_index, stored_control_code=item.CNVCOD,
                                   setpoint=item.SETVL,
                                   setpoint_unit="kV" if item.IB in (network.VCONV, network.VCONVN) and item.IB != 0
                                   else "MW" if network.MDC == 1 else "A",
                                   active_power_mw=item.saved_p_mw if item.saved_p_mw is not None else
                                   item.SETVL if network.MDC == 1 else float("nan"),
                                   reactive_power_mvar=item.saved_q_mvar if item.saved_q_mvar is not None else 0.0,
                                   candidate_substation_node=dict(number=item.saved_ac_node) if item.saved_ac_node is not None else None,
                                   bridges=item.N, tap_pu=item.TAP, min_angle_degrees=item.ANGMN, max_angle_degrees=item.ANGMX))
        # Do not create a partial topology when the binary layout was not fully decoded.
        if (len(dc_records) != network.NDCBS
                or len(lines) != network.NDCLN or len(converters) != network.NCONV):
            logger.add_error("Multi-terminal DC topology is incomplete; network not converted", device=network.NAME)
        elif network.MDC not in (1, 2):
            logger.add_error("Multi-terminal DC network control mode is unsupported; network not converted",
                             device=network.NAME, value=network.MDC)
        else:
            indices: set[int] = {item["record_index"] for item in dc_records}
            voltage_controllers: list[dict[str, Any]] = [item for item in converters if item.get("setpoint_unit") == "kV"]
            positive_controllers: list[dict[str, Any]] = [item for item in voltage_controllers if item["stored_control_code"] >= 0]
            negative_controllers: list[dict[str, Any]] = [item for item in voltage_controllers if item["stored_control_code"] < 0]
            negative_present: bool = any(item["stored_control_code"] < 0 for item in converters)
            ac_buses: list[Bus] = list()
            missing_terminal: bool = False
            fallback_count: int = 0
            for converter in converters:
                number: int = converter["bus"]
                nodes: set[int] = terminal_nodes.get((number, network.NAME), set())
                candidate: dict[str, Any] | None = converter.get("candidate_substation_node", None)
                if candidate is not None:
                    target: Bus | None = buses.get(f"{number}:{candidate['number']}", None)
                elif len(nodes) == 1:
                    target = buses.get(f"{number}:{next(iter(nodes))}", None)
                elif len(nodes) > 1:
                    target = None
                else:
                    target = buses.get(str(number), None)
                    if target is None:
                        target = representative.get(number, None)
                        if target is not None:
                            fallback_count += 1
                        else:
                            pass
                    else:
                        pass
                if target is None:
                    missing_terminal = True
                else:
                    ac_buses.append(target)
            valid_lines: bool = all(item["from_dc_bus_index"] in indices and item["to_dc_bus_index"] in indices
                                    and item["from_dc_bus_index"] != item["to_dc_bus_index"]
                                    and math.isfinite(item["resistance_ohm"]) and item["resistance_ohm"] > 0
                                    for item in lines)
            valid_converters: bool = all(item.get("stored_dc_bus_index") in indices
                                         and math.isfinite(item["setpoint"])
                                         for item in converters)
            valid_returns: bool = all(item["second_bus"] == 0 or
                                      (item["second_bus"] in indices and item["second_bus"] != item["record_index"])
                                      for item in dc_records if item["ac_bus"] != 0)
            return_indices: set[int] = {item["second_bus"] for item in dc_records
                                        if item["ac_bus"] != 0 and item["second_bus"] != 0}
            valid_returns = (valid_returns and all(item["ac_bus"] == 0 and
                             math.isfinite(item["grounding_resistance"]) and item["grounding_resistance"] >= 0
                             for item in dc_records if item["record_index"] in return_indices))
            valid_parameters: bool = all(item.N > 0 and item.XC > 0.0 and item.RC >= 0.0
                                         and item.EBAS > 0.0 and item.TR > 0.0 and item.TAP > 0.0
                                         and math.isfinite(item.DCPF) and item.DCPF >= 0.0
                                         and math.isfinite(item.MARG) and 0.0 <= item.MARG <= 1.0
                                         for item in raw_converters)
            reachable: set[int] = set()
            if valid_lines and valid_converters and valid_returns and positive_controllers:
                # Reject disconnected DC islands, which would lack a voltage reference.
                adjacency: dict[int, list[int]] = {index: list() for index in indices}
                for item in lines:
                    adjacency[item["from_dc_bus_index"]].append(item["to_dc_bus_index"])
                    adjacency[item["to_dc_bus_index"]].append(item["from_dc_bus_index"])
                for item in dc_records:
                    if item["ac_bus"] != 0 and item["second_bus"] != 0:
                        adjacency[item["record_index"]].append(item["second_bus"])
                        adjacency[item["second_bus"]].append(item["record_index"])
                    else:
                        pass
                pending: list[int] = [positive_controllers[0]["stored_dc_bus_index"]]
                while pending:
                    current: int = pending.pop()
                    if current not in reachable and current in adjacency:
                        reachable.add(current)
                        pending.extend(adjacency[current])
                    else:
                        pass
            else:
                pass
            if (len(indices) != len(dc_records) or not valid_lines or not valid_converters or not valid_parameters or not valid_returns or missing_terminal
                    or any(not math.isfinite(bus.Vnom) or bus.Vnom <= 0 for bus in ac_buses)
                    or len(positive_controllers) != 1 or positive_controllers[0]["setpoint"] <= 0
                    or (negative_present and (len(negative_controllers) != 1 or negative_controllers[0]["setpoint"] >= 0))
                    or (not negative_present and len(negative_controllers) != 0)
                    or reachable != indices
                    or not math.isfinite(network.VCMOD) or network.VCMOD < 0.0
                    or not math.isfinite(circuit.SBASE) or circuit.SBASE <= 0):
                logger.add_error("Multi-terminal DC topology or controls cannot be validated; network not converted",
                                 device=network.NAME)
            else:
                # The PSS/E voltage-controlling station supplies the common DC voltage base.
                voltage_base: float = positive_controllers[0]["setpoint"]
                impedance_base: float = voltage_base * voltage_base / circuit.SBASE
                dc_buses: dict[int, Bus] = dict()
                pole_signs: dict[int, int] = {item["stored_dc_bus_index"]:
                                               (-1 if item["stored_control_code"] < 0 else 1)
                                               for item in converters}
                for iteration in range(len(dc_records)):
                    for item in lines:
                        from_index: int = item["from_dc_bus_index"]
                        to_index: int = item["to_dc_bus_index"]
                        if from_index in pole_signs and to_index not in pole_signs:
                            pole_signs[to_index] = pole_signs[from_index]
                        elif to_index in pole_signs and from_index not in pole_signs:
                            pole_signs[from_index] = pole_signs[to_index]
                        else:
                            pass
                for item in dc_records:
                    saved_voltage: float | None = item.get("candidate_voltage_kv", None)
                    initial_voltage: float = (saved_voltage / voltage_base
                                              if saved_voltage is not None and math.isfinite(saved_voltage)
                                              and saved_voltage > 0 else 1.0)
                    grounded: bool = item["record_index"] in return_indices and item["grounding_resistance"] == 0.0
                    dc_bus: Bus = Bus(name=f"{network.NAME} / {item['name']}",
                                      code=f"SAV-MTDC:{network.NAME}:{item['record_index']}",
                                      Vnom=voltage_base, Vm0=1e-8 if grounded else initial_voltage,
                                      Va0=math.pi if pole_signs.get(item["record_index"], 1) < 0 else 0.0,
                                      is_dc=True, is_grounded=grounded)
                    grid.add_bus(dc_bus)
                    dc_buses[item["record_index"]] = dc_bus
                    if item["record_index"] in return_indices and item["grounding_resistance"] > 0:
                        grounding: Shunt = Shunt(name=f"{network.NAME} / {item['name']} ground",
                                                  G=voltage_base ** 2 / item["grounding_resistance"])
                        grid.add_shunt(dc_bus, grounding)
                    else:
                        pass
                for item in lines:
                    line: DcLine = DcLine(name=f"{network.NAME} / {item['from_dc_bus_name']}–{item['to_dc_bus_name']} {item['circuit_id']}",
                                          code=f"SAV-MTDC:{network.NAME}:line:{item['record_index']}",
                                          bus_from=dc_buses[item["from_dc_bus_index"]],
                                          bus_to=dc_buses[item["to_dc_bus_index"]],
                                          r=item["resistance_ohm"] / impedance_base)
                    line.comment = f"SAV multi-terminal DC line; inductance {item['inductance_mh']} mH"
                    grid.add_dc_line(line)
                for index, item in enumerate(converters):
                    source: RawMultiTerminalDCConverter = raw_converters[index]
                    raw_dc: RawMultiTerminalDCBus = next(bus for bus in raw_buses if bus.IDC == item["stored_dc_bus_index"])
                    if item["setpoint_unit"] == "kV":
                        control: LccControlType = LccControlType.DcVoltage
                        control_value: float = item["setpoint"]
                        operation: LccOperatingMode = LccOperatingMode.Inverter
                    elif item["setpoint_unit"] == "MW":
                        control = LccControlType.DcPower
                        control_value = item["setpoint"]
                        operation = LccOperatingMode.Rectifier if control_value >= 0 else LccOperatingMode.Inverter
                    else:
                        control = LccControlType.DcCurrent
                        control_value = abs(item["setpoint"]) / 1000.0
                        operation = LccOperatingMode.Rectifier if item["setpoint"] >= 0 else LccOperatingMode.Inverter
                    converter: LCC = LCC(name=f"{network.NAME} / converter {index + 1}",
                                         code=f"SAV-MTDC:{network.NAME}:converter:{index + 1}",
                                         bus_from=dc_buses[item["stored_dc_bus_index"]], bus_to=ac_buses[index],
                                         bus_dc_n=dc_buses[raw_dc.IDC2] if raw_dc.IDC2 != 0 else None,
                                         active=True, bridges=source.N,
                                         commutation_resistance=source.RC, commutation_reactance=source.XC,
                                         transformer_ratio=source.EBAS * source.TR / ac_buses[index].Vnom,
                                         transformer_tap=source.TAP, tap_min=source.TPMN, tap_max=source.TPMX,
                                         tap_step=source.TSTP, angle_min=source.ANGMN, angle_max=source.ANGMX,
                                         operating_mode=operation, pole=LccPole.Negative if source.CNVCOD < 0 else LccPole.Positive,
                                         lcc_control=control, control_setpoint=control_value,
                                         dc_control_group=f"PSS/E MTDC:{network.NAME}",
                                         dc_mode_switch_voltage=network.VCMOD if network.MDC == 1 else 0.0,
                                         dc_scheduled_voltage=abs(negative_controllers[0]["setpoint"])
                                         if source.CNVCOD < 0 else positive_controllers[0]["setpoint"],
                                         dc_participation=source.DCPF, dc_margin=source.MARG)
                    converter.comment = (f"PSS/E multi-terminal LCC; pole code {source.CNVCOD}, "
                                         f"participation factor {source.DCPF}, rectifier margin {source.MARG}")
                    grid.add_lcc(converter)
                logger.add_warning("Multi-terminal DC line status is not decoded; lines assumed in service",
                                   device=network.NAME)
                if any(item.DCPF != 1.0 or item.MARG != 0.0 for item in raw_converters):
                    logger.add_warning("PSS/E margin exchange handles one limiting rectifier per pole at a time",
                                       device=network.NAME)
                else:
                    pass
                if fallback_count:
                    logger.add_warning("Multi-terminal converter node not resolved; using representative bus",
                                       device=network.NAME, value=fallback_count)
                else:
                    pass
                if any(item.get("inductance_mh", 0.0) != 0.0 for item in lines):
                    logger.add_warning("DC line inductance is retained in comments but not applied to the static model",
                                       device=network.NAME)
                else:
                    pass

