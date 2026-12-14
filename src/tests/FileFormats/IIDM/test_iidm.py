# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
import math
from pathlib import Path
import sys
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave, FileSavingOptions
from VeraGridEngine.IO.iidm import iidm_to_veragrid, parse_xiidm_file, veragrid_to_iidm
from VeraGridEngine.enumerations import FileType, GeneratorControlMode, ShuntControlMode


def test_phase_tap_uses_iidm_orientation_and_roundtrips(tmp_path: Path) -> None:
    """Check a phase shifter's physical flow and IIDM angle on export.

    :param tmp_path: Isolated IIDM fixture directory.
    :return: None.
    """
    data: str = '''<network xmlns="http://www.powsybl.org/schema/iidm/1_15" id="tap">
    <substation id="S"><voltageLevel id="V" nominalV="90" topologyKind="BUS_BREAKER">
      <busBreakerTopology><bus id="A" v="93.63790470690095" angle="-8.04534934493671"/>
      <bus id="B" v="93.63781689194808" angle="-8.89851629907959"/></busBreakerTopology>
    </voltageLevel>
    <twoWindingsTransformer id="T" r="0.00009999959002016112" x="0.009999995119869709"
      g="0" b="0" ratedU1="90" ratedU2="90" ratedS="97"
      voltageLevelId1="V" bus1="A" connectableBus1="A" voltageLevelId2="V" bus2="B" connectableBus2="B">
      <phaseTapChanger lowTapPosition="0" tapPosition="0" regulating="false" regulationMode="CURRENT_LIMITER">
        <step r="94.27690124511719" x="94.27688598632812" g="0" b="0"
              rho="1.0000001192092896" alpha="-0.8531419634819031"/>
      </phaseTapChanger>
    </twoWindingsTransformer></substation></network>'''
    path: Path = tmp_path / "tap.iidm"
    path.write_text(data, encoding="utf-8")
    grid: gce.MultiCircuit = iidm_to_veragrid(str(path))
    transformer: gce.Transformer2W = grid.transformers2w[0]
    assert abs(transformer.tap_phase - math.radians(0.8531419634819031)) < 1e-12
    nc = gce.compile_numerical_circuit_at(grid, use_stored_guess=True)
    voltage = nc.bus_data.Vbus
    flow: complex = voltage[nc.passive_branch_data.F[0]] * (nc.get_admittance_matrices().Yf @ voltage)[0].conjugate() * grid.Sbase
    assert abs(flow.real - 0.2016011696475343) < 0.01
    exported: Path = tmp_path / "exported.xiidm"
    veragrid_to_iidm(grid, str(exported))
    restored = parse_xiidm_file(str(exported))
    assert abs(restored.substations[0].two_windings_transformers[0].phaseTapChanger.steps[0].alpha
               + 0.8531419634819031) < 1e-9


def test_ratio_tap_and_rated_voltage_preserve_iidm_transformer_flow(tmp_path: Path) -> None:
    """Match an IIDM transformer flow when rated and bus voltages differ.

    :param tmp_path: Isolated IIDM fixture directory.
    :return: None.
    """
    data: str = '''<network xmlns="http://www.powsybl.org/schema/iidm/1_15" id="ratio">
    <substation id="S"><voltageLevel id="HIGH" nominalV="400" topologyKind="BUS_BREAKER">
      <busBreakerTopology><bus id="A" v="412.26262667736336" angle="-13.028250531989205"/></busBreakerTopology>
    </voltageLevel><voltageLevel id="LOW" nominalV="225" topologyKind="BUS_BREAKER">
      <busBreakerTopology><bus id="B" v="242.59823192877926" angle="-12.14767238813351"/></busBreakerTopology>
    </voltageLevel><twoWindingsTransformer id="T" r="0.14921784692343246" x="-2.448684865907144"
      g="0" b="0" ratedU1="388" ratedU2="240" ratedS="600"
      voltageLevelId1="HIGH" bus1="A" connectableBus1="A" voltageLevelId2="LOW" bus2="B" connectableBus2="B">
      <ratioTapChanger lowTapPosition="0" tapPosition="0" regulating="false">
        <step r="0" x="0" g="0" b="0" rho="0.9569377899169922"/>
      </ratioTapChanger></twoWindingsTransformer></substation></network>'''
    path: Path = tmp_path / "ratio.iidm"
    path.write_text(data, encoding="utf-8")
    grid: gce.MultiCircuit = iidm_to_veragrid(str(path))
    nc = gce.compile_numerical_circuit_at(grid, use_stored_guess=True)
    voltage = nc.bus_data.Vbus
    flow: complex = voltage[nc.passive_branch_data.F[0]] * (nc.get_admittance_matrices().Yf @ voltage)[0].conjugate() * grid.Sbase
    assert abs(flow.real - 378.99336632382517) < 1e-6
    assert abs(flow.imag + 122.10692945980819) < 1e-6
    exported: Path = tmp_path / "ratio-export.xiidm"
    veragrid_to_iidm(grid, str(exported))
    restored = parse_xiidm_file(str(exported)).substations[0].two_windings_transformers[0]
    assert abs(restored.r - 0.14921784692343246) < 1e-12
    tap = restored.ratioTapChanger
    assert abs(tap.steps[tap.tapPosition - tap.lowTapPosition].rho - 0.9569377899169922) < 1e-12
    path.write_text(data.replace('rho="0.9569377899169922"', 'rho="0"'), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid ratio-tap ratio"):
        iidm_to_veragrid(str(path))


def test_remote_regulation_uses_controlled_voltage_base(tmp_path: Path) -> None:
    """Normalize an IIDM remote setpoint on the regulated terminal's base.

    :param tmp_path: Isolated IIDM fixture directory.
    :return: None.
    """
    data: str = '''<network xmlns="http://www.powsybl.org/schema/iidm/1_15" id="remote">
    <substation id="S">
      <voltageLevel id="LV" nominalV="11" topologyKind="BUS_BREAKER">
        <busBreakerTopology><bus id="L"/></busBreakerTopology>
        <generator id="G" minP="0" maxP="100" targetP="10" targetQ="0" targetV="231"
                   voltageRegulatorOn="true" bus="L" connectableBus="L">
          <regulatingTerminal id="LOAD"/>
          <minMaxReactiveLimits minQ="-100" maxQ="100"/>
        </generator>
        <generator id="G_BUS" minP="0" maxP="100" targetP="10" targetQ="0" targetV="231"
                   voltageRegulatorOn="true" bus="L" connectableBus="L">
          <regulatingTerminal id="H"/>
          <minMaxReactiveLimits minQ="-100" maxQ="100"/>
        </generator>
        <staticVarCompensator id="SVC" bMin="-0.01" bMax="0.01" voltageSetpoint="231"
                              regulationMode="VOLTAGE" bus="L" connectableBus="L">
          <regulatingTerminal id="LOAD"/>
        </staticVarCompensator>
      </voltageLevel>
      <voltageLevel id="HV" nominalV="220" topologyKind="BUS_BREAKER">
        <busBreakerTopology><bus id="H" v="213.4" angle="8"/></busBreakerTopology>
        <load id="LOAD" p0="10" q0="0" bus="H" connectableBus="H"/>
        <battery id="BAT" p0="3" q0="-2" minP="-10" maxP="10" bus="H" connectableBus="H"/>
      </voltageLevel>
    </substation></network>'''
    path: Path = tmp_path / "remote.iidm"
    path.write_text(data, encoding="utf-8")
    grid: gce.MultiCircuit = iidm_to_veragrid(str(path))
    generator: gce.Generator = grid.generators[0]
    assert generator.control_bus is grid.loads[0].bus
    assert abs(generator.Vset - 1.05) < 1e-12
    assert generator.bus.Vnom == 11.0
    assert generator.control_bus.Vnom == 220.0
    assert grid.generators[1].control_bus is grid.loads[0].bus
    assert abs(grid.generators[1].Vset - 1.05) < 1e-12
    assert grid.controllable_shunts[0].control_bus is grid.loads[0].bus
    assert grid.controllable_shunts[0].control_mode == ShuntControlMode.Continuous
    assert abs(grid.controllable_shunts[0].Vset - 1.05) < 1e-12
    assert grid.batteries[0].control_mode == GeneratorControlMode.Q
    assert grid.batteries[0].P == 3.0
    assert grid.batteries[0].Q == -2.0
    exported_battery: Path = tmp_path / "battery_roundtrip.iidm"
    veragrid_to_iidm(grid, str(exported_battery))
    battery_roundtrip: gce.MultiCircuit = iidm_to_veragrid(str(exported_battery))
    assert battery_roundtrip.batteries[0].P == 3.0
    assert battery_roundtrip.batteries[0].Q == -2.0
    # A voltage-controlled battery applies its schedule and retains the angle.
    grid.batteries[0].control_mode = GeneratorControlMode.V
    stored = gce.compile_numerical_circuit_at(grid, use_stored_guess=True)
    controlled_index: int = grid.buses.index(generator.control_bus)
    assert abs(abs(stored.bus_data.Vbus[controlled_index]) - 1.05) < 1e-12
    rebuilt = gce.compile_numerical_circuit_at(grid, use_stored_guess=False)
    assert abs(abs(rebuilt.bus_data.Vbus[controlled_index]) - 1.05) < 1e-12


def test_parse_ucte_network_xiidm() -> None:
    """
    Verify standalone parsing of the repository's network.xiidm fixture.
    """
    repo_root: Path = Path(__file__).resolve().parents[4]
    xiidm_path: Path = repo_root / "src" / "tests" / "data" / "grids" / "ucte" / "network.xiidm"
    assert xiidm_path.exists()

    logger: Logger = Logger()
    grid: gce.MultiCircuit = FileOpen(str(xiidm_path)).open()
    assert not logger.has_logs()
    assert len(grid.substations) == 3
    assert len(grid.voltage_levels) == 6
    assert len(grid.buses) == 9
    assert len(grid.lines) == 2
    assert len(grid.transformers2w) == 2
    assert len(grid.generators) == 1
    assert len(grid.loads) == 1
    assert len(grid.external_grids) == 3  # 3 unpaired dangling lines
    assert len(grid.switch_devices) == 3

    # Verify generator Vset converted to p.u. (24.5 kV / 27.0 kV)
    gen: gce.Generator = grid.generators[0]
    assert abs(gen.Vset - (24.5 / 27.0)) < 1e-6
    assert abs(gen.P - 607.0) < 1e-6


def test_node_breaker_areas_use_only_their_voltage_level(tmp_path: Path) -> None:
    """Assign areas to all calculation buses of the referenced voltage level.

    :param tmp_path: Temporary fixture directory.
    :return: None.
    """
    xml: str = """<network xmlns="http://www.powsybl.org/schema/iidm/1_15"
        id="areas" caseDate="2024-01-01T00:00:00.000+00:00" forecastDistance="0" sourceFormat="test">
      <substation id="S">
        <voltageLevel id="V1" nominalV="220" topologyKind="NODE_BREAKER">
          <nodeBreakerTopology><busbarSection id="A" node="0"/><busbarSection id="B" node="1"/>
            <switch id="SW" kind="BREAKER" retained="true" open="false" node1="0" node2="1"/>
          </nodeBreakerTopology>
        </voltageLevel>
        <voltageLevel id="V2" nominalV="220" topologyKind="NODE_BREAKER">
          <nodeBreakerTopology><busbarSection id="C" node="0"/></nodeBreakerTopology>
        </voltageLevel>
      </substation>
      <area id="AREA1"><voltageLevelRef id="V1"/></area>
      <area id="AREA2"><voltageLevelRef id="V2"/></area>
    </network>"""
    path: Path = tmp_path / "areas.xiidm"
    path.write_text(xml, encoding="utf-8")
    grid: gce.MultiCircuit = iidm_to_veragrid(str(path))
    assert [bus.code for bus in grid.buses] == ["V1_0", "V1_1", "V2_0"]
    assert [bus.area.code for bus in grid.buses] == ["AREA1", "AREA1", "AREA2"]


def test_node_breaker_and_roundtrip_bz2(tmp_path: Path) -> None:
    """
    Verify NODE_BREAKER topology resolution and .xiidm.bz2 roundtrip.
    """
    nb_xml: str = """<?xml version="1.0" encoding="UTF-8"?>
<iidm:network xmlns:iidm="http://www.powsybl.org/schema/iidm/1_15" id="nb_net" caseDate="2024-01-01T00:00:00.000+00:00" forecastDistance="0" sourceFormat="test" minimumValidationLevel="STEADY_STATE_HYPOTHESIS">
    <iidm:substation id="S1" country="ES">
        <iidm:voltageLevel id="VL1" nominalV="220.0" topologyKind="NODE_BREAKER">
            <iidm:nodeBreakerTopology>
                <iidm:busbarSection id="BBS1" node="0"/>
                <iidm:busbarSection id="BBS2" node="1"/>
                <iidm:busbarSection id="BBS3" node="2"/>
                <iidm:internalConnection node1="0" node2="2"/>
                <iidm:switch id="SW_C" kind="BREAKER" retained="false" open="false" node1="2" node2="3"/>
                <iidm:switch id="SW_R" kind="BREAKER" retained="true" open="false" node1="0" node2="1"/>
                <iidm:bus v="231.0" angle="12.0" nodes="0,1,2,3"/>
            </iidm:nodeBreakerTopology>
            <iidm:generator id="G1" energySource="HYDRO" minP="0.0" maxP="200.0" voltageRegulatorOn="true" targetP="100.0" targetQ="0.0" targetV="220.0" node="3">
                <iidm:minMaxReactiveLimits minQ="-50.0" maxQ="50.0"/>
            </iidm:generator>
        </iidm:voltageLevel>
        <iidm:voltageLevel id="VL2" nominalV="220.0" topologyKind="BUS_BREAKER">
            <iidm:busBreakerTopology>
                <iidm:bus id="B2" v="220.0" angle="0.0"/>
            </iidm:busBreakerTopology>
            <iidm:load id="L1" loadType="UNDEFINED" p0="95.0" q0="20.0" bus="B2" connectableBus="B2"/>
            <iidm:shunt id="SH1" sectionCount="1" voltageRegulatorOn="false" bus="B2" connectableBus="B2">
                <iidm:shuntLinearModel bPerSection="0.0001" gPerSection="0.0" maximumSectionCount="1"/>
            </iidm:shunt>
        </iidm:voltageLevel>
    </iidm:substation>
    <iidm:line id="L_1_2" r="1.0" x="10.0" g1="0.00002" b1="0.0" g2="0.00002" b2="0.0" voltageLevelId1="VL1" node1="0" voltageLevelId2="VL2" bus2="B2" connectableBus2="B2"/>
    <iidm:extension id="G1">
        <iidm:slackTerminal id="G1"/>
    </iidm:extension>
</iidm:network>
"""
    xml_file: Path = tmp_path / "nb_test.xiidm"
    xml_file.write_text(nb_xml, encoding="utf-8")

    circuit = parse_xiidm_file(str(xml_file))
    assert circuit.iidm_version == "1_15"

    grid: gce.MultiCircuit = iidm_to_veragrid(str(xml_file))
    assert len(grid.buses) == 4  # Three physical sections plus the bus-breaker bus.
    assert len(grid.switch_devices) == 2  # Retained switch and the preserved internal connection.
    assert len(grid.generators) == 1
    assert [technology.code for technology in grid.generators[0].technologies.to_list()] == ["IIDM:energySource:HYDRO"]
    assert len(grid.loads) == 1
    assert len(grid.shunts) == 1
    assert len(grid.lines) == 1
    assert abs(grid.lines[0].G - 0.00004 * 220.0 ** 2 / grid.Sbase) < 1e-12
    assert any(b.is_slack for b in grid.buses)
    # The physical sections are collapsed only in the numerical circuit.
    numerical = gce.compile_numerical_circuit_at(grid)
    islands = numerical.split_into_islands()
    assert len(islands) == 1
    assert islands[0].nbus == 2
    assert len(grid.buses) == 4
    # Distinct IIDM sections remain distinct until numerical topology processing.
    sections: dict[str, gce.BusBar] = {section.code: section for section in grid.bus_bars}
    assert set(sections) == {"BBS1", "BBS2", "BBS3"}
    section_voltages: list[float] = [bus.Vm0 for bus in grid.buses if bus.bus_bar in sections.values()]
    section_angles: list[float] = [bus.Va0 for bus in grid.buses if bus.bus_bar in sections.values()]
    assert len(section_voltages) == 3
    assert all(abs(value - 1.05) < 1e-12 for value in section_voltages)
    assert all(abs(value - 12.0 * 3.141592653589793 / 180.0) < 1e-12 for value in section_angles)
    assert sum(bus.bus_bar is sections["BBS1"] for bus in grid.buses) == 1
    assert sum(bus.bus_bar is sections["BBS3"] for bus in grid.buses) == 1
    section_buses: list[gce.Bus] = [bus for bus in grid.buses if bus.bus_bar is sections["BBS2"]]
    assert len(section_buses) == 1
    # Several calculation nodes may refer to the same physical busbar.
    extra: gce.Bus = gce.Bus(name="extra section node", bus_bar=sections["BBS2"])
    grid.add_bus(extra)
    assert sections["BBS1"].voltage_level.code == "VL1"
    assert sections["BBS1"].voltage_level.substation.code == "S1"

    # Native project persistence must keep the original IDs and their bus links.
    project_file: Path = tmp_path / "node_breaker.veragrid"
    FileSave(circuit=grid, file_name=str(project_file)).save()
    restored: gce.MultiCircuit = FileOpen(str(project_file)).open()
    assert [technology.code for technology in restored.generators[0].technologies.to_list()] == ["IIDM:energySource:HYDRO"]
    restored_sections: dict[str, gce.BusBar] = {section.code: section for section in restored.bus_bars}
    assert set(restored_sections) == {"BBS1", "BBS2", "BBS3"}
    assert sum(bus.bus_bar is restored_sections["BBS2"] for bus in restored.buses) == 2
    assert sum(bus.bus_bar is restored_sections["BBS1"] for bus in restored.buses) == 1
    assert sum(bus.bus_bar is restored_sections["BBS3"] for bus in restored.buses) == 1

    pf_res = gce.power_flow(grid)
    assert pf_res.converged

    # Roundtrip to .xiidm.bz2 via FileSave and FileOpen
    bz2_file: Path = tmp_path / "roundtrip.xiidm.bz2"
    save_opts: FileSavingOptions = FileSavingOptions(file_type=FileType.Iidm, scn_idx=0)
    FileSave(circuit=grid, file_name=str(bz2_file), options=save_opts).save()
    assert bz2_file.exists()

    grid_rt: gce.MultiCircuit = FileOpen(str(bz2_file)).open()
    assert len(grid_rt.buses) == len(grid.buses)
    assert len(grid_rt.lines) == len(grid.lines)
    assert abs(grid_rt.lines[0].G - grid.lines[0].G) < 1e-12
    assert len(grid_rt.generators) == len(grid.generators)
    assert [technology.code for technology in grid_rt.generators[0].technologies.to_list()] == ["IIDM:energySource:HYDRO"]
    assert len(grid_rt.loads) == len(grid.loads)
    assert len(grid_rt.shunts) == len(grid.shunts)

    pf_rt = gce.power_flow(grid_rt)
    assert pf_rt.converged


def test_no_pypowsybl_dependency() -> None:
    """
    Ensure pypowsybl is not imported by VeraGridEngine.IO.iidm.
    """
    assert "pypowsybl" not in sys.modules
    assert not os.path.exists(
        Path(__file__).resolve().parents[3] / "VeraGridEngine" / "IO" / "iidm" / "iidm_parser_pypowsybl.py"
    )


def test_exponential_zip_dc_and_extensions_roundtrip(tmp_path: Path) -> None:
    """
    Verify exponentialModel, zipModel, detailed DC grid, overloadManagementSystem,
    voltageAngleLimit, and substationPosition parsing, conversion, and roundtrip.
    """
    from VeraGridEngine.enumerations import LoadModelType

    xml_text: str = """<?xml version="1.0" encoding="UTF-8"?>
<iidm:network xmlns:iidm="http://www.powsybl.org/schema/iidm/1_15" xmlns:slt="http://www.powsybl.org/schema/iidm/ext/slack_terminal/1_5" id="full_test" caseDate="2025-01-01T00:00:00.000+00:00" forecastDistance="0" sourceFormat="test" minimumValidationLevel="STEADY_STATE_HYPOTHESIS">
    <iidm:dcNode id="DCN1" nominalV="320.0" v="320.0"/>
    <iidm:dcNode id="DCN2" nominalV="320.0" v="318.5"/>
    <iidm:dcLine id="DCL1" dcNode1="DCN1" dcNode2="DCN2" r="1.5" connected1="true" connected2="true"/>
    <iidm:substation id="S1" country="ES">
        <iidm:voltageLevel id="VL1" nominalV="110.0" topologyKind="BUS_BREAKER">
            <iidm:busBreakerTopology>
                <iidm:bus id="B1" v="112.2" angle="0.0"/>
                <iidm:bus id="B2" v="110.0" angle="0.0"/>
            </iidm:busBreakerTopology>
            <iidm:generator id="G1" energySource="HYDRO" minP="0.0" maxP="200.0" voltageRegulatorOn="true" targetP="100.0" targetQ="0.0" targetV="112.2" bus="B1" connectableBus="B1">
                <iidm:minMaxReactiveLimits minQ="-80.0" maxQ="80.0"/>
            </iidm:generator>
            <iidm:load id="LD_EXP" loadType="UNDEFINED" p0="50.0" q0="15.0" bus="B2" connectableBus="B2">
                <iidm:exponentialModel np="1.5" nq="2.0"/>
            </iidm:load>
            <iidm:load id="LD_ZIP" loadType="UNDEFINED" p0="30.0" q0="10.0" bus="B2" connectableBus="B2">
                <iidm:zipModel c0p="0.5" c1p="0.3" c2p="0.2" c0q="0.6" c1q="0.2" c2q="0.2"/>
            </iidm:load>
        </iidm:voltageLevel>
        <iidm:overloadManagementSystem id="OMS1" enabled="true" monitoredElementId="L12" side="ONE">
            <iidm:branchTripping key="T1" currentLimit="500.0" openAction="true" branchId="L12" side="ONE"/>
        </iidm:overloadManagementSystem>
    </iidm:substation>
    <iidm:line id="L12" r="1.2" x="9.6" g1="0.0" b1="0.0" g2="0.0" b2="0.0" voltageLevelId1="VL1" bus1="B1" connectableBus1="B1" voltageLevelId2="VL1" bus2="B2" connectableBus2="B2"/>
    <iidm:voltageAngleLimit id="VAL1" highLimit="30.0" lowLimit="-30.0">
        <iidm:from id="L12" side="ONE"/>
        <iidm:to id="L12" side="TWO"/>
    </iidm:voltageAngleLimit>
    <iidm:extension id="VL1">
        <slt:slackTerminal id="G1"/>
    </iidm:extension>
    <iidm:extension id="S1">
        <iidm:substationPosition>
            <iidm:coordinate latitude="41.3851" longitude="2.1734"/>
        </iidm:substationPosition>
    </iidm:extension>
</iidm:network>
"""
    xiidm_path: Path = tmp_path / "full_features.xiidm"
    xiidm_path.write_text(xml_text, encoding="utf-8")

    parsed = parse_xiidm_file(str(xiidm_path))
    assert len(parsed.dc_nodes) == 2
    assert len(parsed.dc_lines) == 1
    assert len(parsed.voltage_angle_limits) == 1
    assert len(parsed.substations[0].overload_management_systems) == 1
    assert len(parsed.substation_positions) == 1

    grid: gce.MultiCircuit = iidm_to_veragrid(str(xiidm_path))
    assert abs(grid.substations[0].latitude - 41.3851) < 1e-6
    assert abs(grid.substations[0].longitude - 2.1734) < 1e-6
    assert len(grid.dc_lines) == 1

    exp_loads = [ld for ld in grid.loads if ld.load_model == LoadModelType.EXPONENTIAL]
    zip_loads = [ld for ld in grid.loads if ld.load_model == LoadModelType.ZIP]
    assert len(exp_loads) == 1
    assert len(zip_loads) == 1
    assert abs(exp_loads[0].alpha - 1.5) < 1e-6
    assert abs(exp_loads[0].beta - 2.0) < 1e-6

    pf_res = gce.power_flow(grid)
    assert pf_res.converged

    rt_path: Path = tmp_path / "full_features_rt.xiidm"
    veragrid_to_iidm(grid=grid, file_path=str(rt_path))
    grid_rt: gce.MultiCircuit = iidm_to_veragrid(str(rt_path))
    pf_rt = gce.power_flow(grid_rt)
    assert pf_rt.converged
    assert abs(grid_rt.substations[0].latitude - 41.3851) < 1e-6
    assert len(grid_rt.dc_lines) == 1


def test_external_grid_boundary_pf_and_iidm_roundtrip(tmp_path: Path) -> None:
    """
    Verify ExternalGrid with r, x, g, b, BusData.Y_shunt compilation, power flow,
    and IIDM DanglingLine roundtrip without adding fictitious calculation buses.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    sub: gce.Substation = gce.Substation(name="S1", latitude=41.0, longitude=2.0)
    vl: gce.VoltageLevel = gce.VoltageLevel(name="VL1", Vnom=110.0, substation=sub)
    grid.add_substation(sub)
    grid.add_voltage_level(vl)

    b1: gce.Bus = gce.Bus(name="B1", Vnom=110.0, is_slack=True, substation=sub, voltage_level=vl)
    b2: gce.Bus = gce.Bus(name="B2", Vnom=110.0, substation=sub, voltage_level=vl)
    grid.add_bus(b1)
    grid.add_bus(b2)

    grid.add_generator(b1, gce.Generator(name="G1", P=50.0, vset=1.0))
    grid.add_line(gce.Line(bus_from=b1, bus_to=b2, name="L12", r=0.01, x=0.05))

    z_base: float = (110.0 * 110.0) / grid.Sbase
    eg: gce.ExternalGrid = gce.ExternalGrid(
        name="EG1",
        code="DL_BOUNDARY",
        P=30.0,
        Q=10.0,
        r=0.5 / z_base,
        x=2.5 / z_base,
        g=0.02,
        b=-0.01,
        pairing_key="PK_1",
    )
    grid.add_external_grid(b2, eg)

    assert len(grid.buses) == 2
    assert len(grid.external_grids) == 1
    assert len(grid.loads) == 0

    pf_res = gce.power_flow(grid)
    assert pf_res.converged

    xiidm_path: Path = tmp_path / "boundary_eq.xiidm"
    veragrid_to_iidm(grid=grid, file_path=str(xiidm_path))
    parsed = parse_xiidm_file(str(xiidm_path))
    assert len(parsed.substations[0].voltage_levels[0].dangling_lines) == 1
    dl = parsed.substations[0].voltage_levels[0].dangling_lines[0]
    assert dl.pairingKey == "PK_1"
    assert abs(dl.r - 0.5) < 1e-6
    assert abs(dl.x - 2.5) < 1e-6

    grid_rt: gce.MultiCircuit = iidm_to_veragrid(str(xiidm_path))
    assert len(grid_rt.buses) == 2
    assert len(grid_rt.loads) == 0
    assert len(grid_rt.external_grids) == 1
    eg_rt = grid_rt.external_grids[0]
    assert abs(eg_rt.P - 30.0) < 1e-6
    assert abs(eg_rt.Q - 10.0) < 1e-6
    assert abs(eg_rt.r - (0.5 / z_base)) < 1e-6
    assert abs(eg_rt.x - (2.5 / z_base)) < 1e-6
    assert abs(eg_rt.g - 0.02) < 1e-9
    assert abs(eg_rt.b - (-0.01)) < 1e-9
    assert eg_rt.pairing_key == "PK_1"

    pf_rt = gce.power_flow(grid_rt)
    assert pf_rt.converged
    assert abs(pf_rt.St[0].real - pf_res.St[0].real) < 1e-6


def test_external_grid_pq_matches_full_dangling_line_expansion() -> None:
    """
    Verify that ExternalGrid in PQ mode with r, x, g, b produces the same terminal bus voltage
    and upstream branch flow as an explicit pi-line + boundary-node expansion.
    """
    import numpy as np

    v_nom: float = 110.0
    z_base: float = (v_nom * v_nom) / 100.0
    r_dl: float = 2.0
    x_dl: float = 10.0
    g_dl: float = 1.0e-4
    b_dl: float = 2.0e-4
    p0_dl: float = 30.0
    q0_dl: float = 10.0

    # Grid A: 2-bus grid with ExternalGrid in PQ mode (no extra calculation node)
    grid_eg: gce.MultiCircuit = gce.MultiCircuit()
    b1_a: gce.Bus = gce.Bus(name="B1", Vnom=v_nom, is_slack=True)
    b2_a: gce.Bus = gce.Bus(name="B2", Vnom=v_nom)
    grid_eg.add_bus(b1_a)
    grid_eg.add_bus(b2_a)
    grid_eg.add_generator(b1_a, gce.Generator(name="G1", P=50.0, vset=1.0))
    grid_eg.add_line(gce.Line(bus_from=b1_a, bus_to=b2_a, name="L12", r=1.0 / z_base, x=5.0 / z_base))
    grid_eg.add_external_grid(
        b2_a,
        gce.ExternalGrid(
            name="DL1",
            mode=gce.ExternalGridMode.PQ,
            P=p0_dl,
            Q=q0_dl,
            r=r_dl / z_base,
            x=x_dl / z_base,
            g=g_dl * z_base,
            b=b_dl * z_base,
        ),
    )

    # Grid B: 3-bus grid with explicit pi-line and boundary bus
    grid_exp: gce.MultiCircuit = gce.MultiCircuit()
    b1_b: gce.Bus = gce.Bus(name="B1", Vnom=v_nom, is_slack=True)
    b2_b: gce.Bus = gce.Bus(name="B2", Vnom=v_nom)
    b3_b: gce.Bus = gce.Bus(name="B_boundary", Vnom=v_nom)
    grid_exp.add_bus(b1_b)
    grid_exp.add_bus(b2_b)
    grid_exp.add_bus(b3_b)
    grid_exp.add_generator(b1_b, gce.Generator(name="G1", P=50.0, vset=1.0))
    grid_exp.add_line(gce.Line(bus_from=b1_b, bus_to=b2_b, name="L12", r=1.0 / z_base, x=5.0 / z_base))
    grid_exp.add_line(
        gce.Line(
            bus_from=b2_b,
            bus_to=b3_b,
            name="DL1_line",
            r=r_dl / z_base,
            x=x_dl / z_base,
            g=g_dl * z_base,
            b=b_dl * z_base,
        )
    )
    grid_exp.add_load(b3_b, gce.Load(name="DL1_load", P=p0_dl, Q=q0_dl))

    res_eg = gce.power_flow(grid_eg)
    res_exp = gce.power_flow(grid_exp)
    assert res_eg.converged
    assert res_exp.converged

    assert abs(abs(res_eg.voltage[1]) - abs(res_exp.voltage[1])) < 1e-6
    assert abs(np.angle(res_eg.voltage[1]) - np.angle(res_exp.voltage[1])) < 1e-6
    assert abs(res_eg.Sf[0].real - res_exp.Sf[0].real) < 1e-4
    assert abs(res_eg.Sf[0].imag - res_exp.Sf[0].imag) < 1e-4


def test_detailed_vsc_and_lcc_roundtrip(tmp_path: Path) -> None:
    """
    Verify detailed IIDM VoltageSourceConverter (VSC) and LineCommutatedConverter (LCC)
    roundtrip with VeraGrid VSC and LCC devices on a detailed DC grid.
    """
    from VeraGridEngine.enumerations import ConverterControlType, LccControlType

    grid: gce.MultiCircuit = gce.MultiCircuit()
    sub: gce.Substation = gce.Substation(name="S1")
    vl: gce.VoltageLevel = gce.VoltageLevel(name="VL1", Vnom=220.0, substation=sub)
    grid.add_substation(sub)
    grid.add_voltage_level(vl)

    b_ac1: gce.Bus = gce.Bus(name="AC1", Vnom=220.0, is_slack=True, substation=sub, voltage_level=vl)
    b_ac2: gce.Bus = gce.Bus(name="AC2", Vnom=220.0, substation=sub, voltage_level=vl)
    b_dc1: gce.Bus = gce.Bus(name="DC1", Vnom=320.0, is_dc=True)
    b_dc2: gce.Bus = gce.Bus(name="DC2", Vnom=320.0, is_dc=True)
    for b in (b_ac1, b_ac2, b_dc1, b_dc2):
        grid.add_bus(b)

    grid.add_generator(b_ac1, gce.Generator(name="G1", P=50.0, vset=1.0))
    grid.add_dc_line(gce.DcLine(bus_from=b_dc1, bus_to=b_dc2, name="DCL1", r=0.005))

    vsc_dev: gce.VSC = gce.VSC(
        bus_from=b_dc1,
        bus_to=b_ac1,
        name="VSC_1",
        code="VSC_1",
        alpha1=0.5,
        alpha2=0.01,
        alpha3=0.002,
        control1=ConverterControlType.Vm_ac,
        control1_val=1.02,
        control2=ConverterControlType.Vm_dc,
        control2_val=1.0,
    )
    grid.add_vsc(vsc_dev)

    lcc_dev: gce.LCC = gce.LCC(
        bus_from=b_dc2,
        bus_to=b_ac2,
        name="LCC_1",
        code="LCC_1",
        lcc_control=LccControlType.DcPower,
        control_setpoint=40.0,
    )
    grid.add_lcc(lcc_dev)

    xiidm_path: Path = tmp_path / "vsc_lcc_rt.xiidm"
    veragrid_to_iidm(grid=grid, file_path=str(xiidm_path))
    parsed = parse_xiidm_file(str(xiidm_path))
    assert len(parsed.substations[0].voltage_levels[0].voltage_source_converters) == 1
    assert len(parsed.substations[0].voltage_levels[0].line_commutated_converters) == 1

    grid_rt: gce.MultiCircuit = iidm_to_veragrid(str(xiidm_path))
    assert len(grid_rt.get_vsc()) == 1
    assert len(grid_rt.get_lcc()) == 1
    vsc_rt = grid_rt.get_vsc()[0]
    lcc_rt = grid_rt.get_lcc()[0]
    assert vsc_rt.control1 == ConverterControlType.Vm_ac
    assert abs(vsc_rt.control1_val - 1.02) < 1e-6
    assert vsc_rt.control2 == ConverterControlType.Vm_dc
    assert abs(vsc_rt.control2_val - 1.0) < 1e-6
    assert abs(vsc_rt.alpha1 - 0.5) < 1e-6
    assert lcc_rt.lcc_control == LccControlType.DcPower
    assert abs(lcc_rt.control_setpoint - 40.0) < 1e-6
