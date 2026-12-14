"""Line-commutated converter station connected to an AC bus and DC poles."""

from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import BuildStatus, DeviceType, LccControlType, LccOperatingMode, LccPole, PrpCat


class LCC(BranchParent):
    """LCC station with electrical connectivity shared with a three-terminal converter.

    The bridge's commutation impedance is referred to the valve winding and is
    per six-pulse bridge. The transformer ratio is valve voltage divided by AC
    terminal voltage before applying the tap, matching the PSS/E convention.
    """

    __slots__ = ("bridges", "commutation_resistance", "commutation_reactance", "transformer_ratio",
                 "transformer_tap", "tap_min", "tap_max", "tap_step", "angle_min", "angle_max",
                 "operating_mode", "pole", "lcc_control", "control_setpoint", "angle_droop",
                 "angle_droop_bus", "dc_control_group", "dc_mode_switch_voltage",
                 "dc_scheduled_voltage", "dc_participation", "dc_margin", "_bus_dc_n", "x", "y")

    LOCAL_PROPERTY_DECLARATIONS: tuple[GCProp, ...] = (
        GCProp(prop_name="bus_dc_n", units="", tpe=DeviceType.BusDevice,
               definition="DC return bus.", editable=False, cat=[PrpCat.PF]),
        GCProp(prop_name="x", units="px", tpe=float, definition="Schematic horizontal position.", cat=[PrpCat.TP]),
        GCProp(prop_name="y", units="px", tpe=float, definition="Schematic vertical position.", cat=[PrpCat.TP]),
        GCProp(prop_name="bridges", units="", tpe=int,
               definition="Number of series six-pulse bridges: 1 for 6-pulse, 2 for 12-pulse.", cat=[PrpCat.PF]),
        GCProp(prop_name="commutation_resistance", units="ohm", tpe=float,
               definition="Valve-side commutation resistance per bridge.", cat=[PrpCat.PF]),
        GCProp(prop_name="commutation_reactance", units="ohm", tpe=float,
               definition="Valve-side commutation reactance per bridge.", cat=[PrpCat.PF]),
        GCProp(prop_name="transformer_ratio", units="", tpe=float,
               definition="Valve-to-primary transformer voltage ratio before the tap.", cat=[PrpCat.PF]),
        GCProp(prop_name="transformer_tap", units="p.u.", tpe=float,
               definition="Transformer tap divisor applied to the valve voltage.", cat=[PrpCat.PF]),
        GCProp(prop_name="tap_min", units="p.u.", tpe=float, definition="Minimum transformer tap.", cat=[PrpCat.PF]),
        GCProp(prop_name="tap_max", units="p.u.", tpe=float, definition="Maximum transformer tap.", cat=[PrpCat.PF]),
        GCProp(prop_name="tap_step", units="p.u.", tpe=float, definition="Transformer tap step.", cat=[PrpCat.PF]),
        GCProp(prop_name="angle_min", units="deg", tpe=float,
               definition="Minimum firing angle at a rectifier, or extinction angle at an inverter.", cat=[PrpCat.PF]),
        GCProp(prop_name="angle_max", units="deg", tpe=float,
               definition="Nominal maximum firing or extinction angle used by transformer tap control.", cat=[PrpCat.PF]),
        GCProp(prop_name="operating_mode", units="", tpe=LccOperatingMode,
               definition="Rectifier or inverter operation.", cat=[PrpCat.PF]),
        GCProp(prop_name="pole", units="", tpe=LccPole,
               definition="DC pole polarity relative to the return terminal.", cat=[PrpCat.PF]),
        GCProp(prop_name="lcc_control", units="", tpe=LccControlType,
               definition="DC-side or valve-angle control.", cat=[PrpCat.PF]),
        GCProp(prop_name="control_setpoint", units="", tpe=float,
               definition="Control setpoint: kV, kA, MW or degrees according to the selected control.", cat=[PrpCat.PF]),
        GCProp(prop_name="angle_droop", units="MW/deg", tpe=float,
               definition="Power-angle droop constant for DC power angle droop control.", cat=[PrpCat.PF]),
        GCProp(prop_name="angle_droop_bus", units="", tpe=DeviceType.BusDevice,
               definition="Remote AC bus whose voltage angle drives DC power angle droop control.", cat=[PrpCat.PF]),
        GCProp(prop_name="dc_control_group", units="", tpe=str,
               definition="Shared DC control group for coordinated power-to-current switching; empty disables grouping.", cat=[PrpCat.PF]),
        GCProp(prop_name="dc_mode_switch_voltage", units="kV", tpe=float,
               definition="Inverter DC voltage magnitude below which the group switches from power to current control; zero disables switching.", cat=[PrpCat.PF]),
        GCProp(prop_name="dc_scheduled_voltage", units="kV", tpe=float,
               definition="Scheduled DC voltage magnitude used to calculate the current order after mode switching.", cat=[PrpCat.PF]),
        GCProp(prop_name="dc_participation", units="", tpe=float,
               definition="Rectifier participation factor for redistributing a reduced DC order.", cat=[PrpCat.PF]),
        GCProp(prop_name="dc_margin", units="p.u.", tpe=float,
               definition="Rectifier margin fraction used to define its minimum DC order.", cat=[PrpCat.PF]),
    )

    def __init__(self, bus_from: Bus | None = None, bus_to: Bus | None = None, bus_dc_n: Bus | None = None,
                 name: str = "LCC", idtag: str | None = None, code: str = "", active: bool = True,
                 rate: float = 9999.0, bridges: int = 2, commutation_resistance: float = 0.0,
                 commutation_reactance: float = 10.0, transformer_ratio: float = 1.0,
                 transformer_tap: float = 1.0, tap_min: float = 0.9, tap_max: float = 1.1,
                 tap_step: float = 0.01, angle_min: float = 5.0, angle_max: float = 30.0,
                 operating_mode: LccOperatingMode = LccOperatingMode.Rectifier,
                 pole: LccPole = LccPole.Positive,
                 lcc_control: LccControlType = LccControlType.DcPower, control_setpoint: float = 0.0,
                 angle_droop: float = 0.0, angle_droop_bus: Bus | None = None,
                 dc_control_group: str = "", dc_mode_switch_voltage: float = 0.0,
                 dc_scheduled_voltage: float = 0.0, dc_participation: float = 1.0,
                 dc_margin: float = 0.0) -> None:
        """Create a converter station.

        :param bus_from: DC positive or active pole.
        :param bus_to: AC bus.
        :param bus_dc_n: Optional DC return pole.
        :param name: Station name.
        :param idtag: Unique identifier.
        :param code: External identifier.
        :param active: Whether the station is in service.
        :param rate: Station rating in MVA.
        :param bridges: Number of six-pulse bridges.
        :param commutation_resistance: Resistance per bridge in ohm.
        :param commutation_reactance: Reactance per bridge in ohm.
        :param transformer_ratio: Valve-to-primary transformer voltage ratio.
        :param transformer_tap: Transformer tap divisor.
        :param tap_min: Minimum tap.
        :param tap_max: Maximum tap.
        :param tap_step: Tap increment.
        :param angle_min: Minimum alpha or gamma in degrees.
        :param angle_max: Nominal maximum alpha or gamma in degrees.
        :param operating_mode: Rectifier or inverter.
        :param pole: Positive or negative DC pole.
        :param lcc_control: Station control mode.
        :param control_setpoint: Setpoint in the selected control's units.
        :param dc_control_group: Coordinated DC control group, or empty to disable grouping.
        :param dc_mode_switch_voltage: DC undervoltage switching threshold in kV.
        :param dc_scheduled_voltage: Scheduled pole-to-return voltage magnitude in kV.
        :param dc_participation: Rectifier DC order participation factor.
        :param dc_margin: Rectifier margin as a fraction of its order.
        :return: None.
        """
        if bus_from is not None and bus_to is not None and not bus_from.is_dc and bus_to.is_dc:
            bus_from, bus_to = bus_to, bus_from
        else:
            pass
        if ((bus_from is not None and not bus_from.is_dc) or (bus_to is not None and bus_to.is_dc)
                or (bus_dc_n is not None and not bus_dc_n.is_dc)):
            raise ValueError("LCC terminals require DC from and return buses and an AC to bus")
        else:
            pass
        BranchParent.__init__(self, name=name, idtag=idtag, code=code, bus_from=bus_from, bus_to=bus_to,
                              active=active, reducible=False, design_rate=9999.0, rate=rate,
                              contingency_factor=1.0, protection_rating_factor=1.4, contingency_enabled=True,
                              monitor_loading=True, mttf=0.0, mttr=0.0, build_status=BuildStatus.Commissioned,
                              capex=0.0, opex=0.0, cost=100.0, temp_base=25.0, temp_oper=25.0,
                              alpha=0.0033, device_type=DeviceType.LccDevice)
        self._bus_dc_n: Bus | None = bus_dc_n
        self.x: float = 0.0
        self.y: float = 0.0
        self.bridges: int = bridges
        self.commutation_resistance: float = commutation_resistance
        self.commutation_reactance: float = commutation_reactance
        self.transformer_ratio: float = transformer_ratio
        self.transformer_tap: float = transformer_tap
        self.tap_min: float = tap_min
        self.tap_max: float = tap_max
        self.tap_step: float = tap_step
        self.angle_min: float = angle_min
        self.angle_max: float = angle_max
        self.operating_mode: LccOperatingMode = operating_mode
        self.pole: LccPole = pole
        self.lcc_control: LccControlType = lcc_control
        self.control_setpoint: float = control_setpoint
        self.angle_droop: float = angle_droop
        self.angle_droop_bus: Bus | None = angle_droop_bus
        self.dc_control_group: str = dc_control_group
        self.dc_mode_switch_voltage: float = dc_mode_switch_voltage
        self.dc_scheduled_voltage: float = dc_scheduled_voltage
        self.dc_participation: float = dc_participation
        self.dc_margin: float = dc_margin

    @property
    def bus_from(self) -> Bus | None:
        """Return the DC active-pole bus."""
        return self._bus_from

    @bus_from.setter
    def bus_from(self, value: Bus | None) -> None:
        """Set the DC active-pole bus.

        :param value: DC bus or None.
        :return: None.
        """
        if value is not None and not value.is_dc:
            raise ValueError("LCC from terminal requires a DC bus")
        else:
            self._bus_from = value

    @property
    def bus_to(self) -> Bus | None:
        """Return the AC terminal bus."""
        return self._bus_to

    @bus_to.setter
    def bus_to(self, value: Bus | None) -> None:
        """Set the AC terminal bus.

        :param value: AC bus or None.
        :return: None.
        """
        if value is not None and value.is_dc:
            raise ValueError("LCC to terminal requires an AC bus")
        else:
            self._bus_to = value

    @property
    def bus_dc_n(self) -> Bus | None:
        """Return the DC return bus."""
        return self._bus_dc_n

    @bus_dc_n.setter
    def bus_dc_n(self, value: Bus | None) -> None:
        """Set the optional DC return bus.

        :param value: DC bus or None.
        :return: None.
        """
        if value is not None and not value.is_dc:
            raise ValueError("LCC return terminal requires a DC bus")
        else:
            self._bus_dc_n = value

    def is_3term(self) -> bool:
        """Return whether all three converter terminals are connected."""
        return self.bus_from is not None and self.bus_to is not None and self.bus_dc_n is not None
