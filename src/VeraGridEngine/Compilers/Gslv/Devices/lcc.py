"""Transfer line-commutated converter stations to GSLV."""
from __future__ import annotations

from VeraGridEngine.Compilers.Gslv.activation import pg
from VeraGridEngine.Compilers.Gslv.Devices.series_controllers import fill_series_branch
from VeraGridEngine.Devices.Aggregation.branch_group import BranchGroup
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.enumerations import LccControlType, LccOperatingMode, LccPole


def add_lccs(circuit: MultiCircuit, grid: "pg.MultiCircuit", buses: dict[str, "pg.Bus"],
             groups: dict[BranchGroup, "pg.BranchGroup"], use_time_series: bool,
             n_time: int, time_indices: IntVec | None, scn_idx: int) -> None:
    """Export station parameters, terminal references and selected profiles.

    :param circuit: Source circuit.
    :param grid: Destination circuit.
    :param buses: Converted buses indexed by identifier.
    :param groups: Converted branch groups.
    :param use_time_series: Export profiles when true.
    :param n_time: Number of exported time steps.
    :param time_indices: Selected source times.
    :param scn_idx: Source scenario index.
    :return: None.
    """
    controls: dict[LccControlType, pg.LccControlType] = {
        LccControlType.DcVoltage: pg.LccControlType.DcVoltage,
        LccControlType.DcCurrent: pg.LccControlType.DcCurrent,
        LccControlType.DcPower: pg.LccControlType.DcPower,
        LccControlType.FiringAngle: pg.LccControlType.FiringAngle,
        LccControlType.ExtinctionAngle: pg.LccControlType.ExtinctionAngle,
        LccControlType.DcPowerAngleDroop: pg.LccControlType.DcPowerAngleDroop,
    }
    modes: dict[LccOperatingMode, pg.LccOperatingMode] = {
        LccOperatingMode.Rectifier: pg.LccOperatingMode.Rectifier,
        LccOperatingMode.Inverter: pg.LccOperatingMode.Inverter,
    }
    poles: dict[LccPole, pg.LccPole] = {LccPole.Positive: pg.LccPole.Positive, LccPole.Negative: pg.LccPole.Negative}
    for source in circuit.lcc_devices:
        target: pg.Lcc = pg.Lcc(nt=n_time, bus_from=buses[source.bus_from.idtag],
                                bus_to=buses[source.bus_to.idtag],
                                bus_dc_n=buses[source.bus_dc_n.idtag] if source.bus_dc_n is not None else None,
                                name=source.name, idtag=source.idtag, code=str(source.code),
                                active=source.active, rate=source.rate)
        target.bridges = source.bridges
        target.commutation_resistance = source.commutation_resistance
        target.commutation_reactance = source.commutation_reactance
        target.transformer_ratio = source.transformer_ratio
        target.transformer_tap = source.transformer_tap
        target.tap_min = source.tap_min
        target.tap_max = source.tap_max
        target.tap_step = source.tap_step
        target.angle_min = source.angle_min
        target.angle_max = source.angle_max
        target.operating_mode = modes[source.operating_mode]
        target.pole = poles[source.pole]
        target.lcc_control = controls[source.lcc_control]
        target.control_setpoint = source.control_setpoint
        target.angle_droop = source.angle_droop
        target.angle_droop_bus = buses[source.angle_droop_bus.idtag] if source.angle_droop_bus is not None else None
        target.dc_control_group = source.dc_control_group
        target.dc_mode_switch_voltage = source.dc_mode_switch_voltage
        target.dc_scheduled_voltage = source.dc_scheduled_voltage
        target.dc_participation = source.dc_participation
        target.dc_margin = source.dc_margin
        target.x = source.x
        target.y = source.y
        fill_series_branch(source, target, groups, use_time_series, n_time, time_indices, scn_idx)
        grid.add_lcc(target)
