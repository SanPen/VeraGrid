# SPDX-License-Identifier: MPL-2.0
"""Represent a native battery by its voltage source and physical series R/L."""

from VeraGridEngine.IO.dgs.devices.injections.elmbattery import ElmBattery
import math

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref

from VeraGridEngine.Templates.Rms.dc_line.dc_line_rms_template_v2 import build_dc_line_rms_v2
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def add_native_battery(source: ElmBattery, grid: MultiCircuit, terminal: Bus,
                       active: bool, dynamic: bool, logger: Logger) -> None:
    """Import the same battery equivalent for power flow and RMS integration.

    :param source: Exact native battery row, with R in ohms and L in mH.
    :param grid: Receiving network.
    :param terminal: Exact connected DC terminal.
    :param active: Native service and cubicle switch state.
    :param dynamic: Whether to attach the RMS source and R/L realization.
    :param logger: Import diagnostics.
    :return: None.
    """
    values: tuple[float | None, ...] = (source.Unom, source.uset, source.Ri, source.Li)
    if (not terminal.is_dc or terminal.Vnom <= 0. or grid.Sbase <= 0.
            or any(value is None or not math.isfinite(value) for value in values)):
        logger.add_error('Native battery requires a DC terminal and complete finite Unom/uset/Ri/Li', device=source.loc_name)
        return
    else:
        pass
    nominal: float = float(source.Unom)
    setpoint: float = float(source.uset)
    resistance: float = float(source.Ri)
    inductance: float = float(source.Li)
    if nominal <= 0. or setpoint <= 0. or resistance < 0. or inductance < 0.:
        logger.add_error('Unsupported native battery voltage or R/L contract', device=source.loc_name)
        return
    else:
        pass
    parameter: Var
    source_bus: Bus = terminal
    voltage: float = nominal * setpoint / terminal.Vnom
    if resistance > 0. or inductance > 0.:
        # A physical internal bus retains the voltage drop in both solvers.
        # The artificial bus is an exact circuit realization, not a fitted load.
        source_bus = Bus(name=source.loc_name + ' internal', idtag=source.ID + ':internal',
            Vnom=terminal.Vnom, Vm0=voltage, is_dc=True, is_slack=active, active=active)
        grid.add_bus(source_bus)
        base_impedance: float = terminal.Vnom * terminal.Vnom / grid.Sbase
        impedance: DcLine = DcLine(bus_from=source_bus, bus_to=terminal,
            name=source.loc_name + ' impedance', idtag=source.ID + ':impedance',
            r=resistance / base_impedance, active=active)
        if dynamic and inductance > 0.:
            impedance_template: RmsModelTemplate = build_dc_line_rms_v2(grid.var_factory, name=source.loc_name + ' R/L')
            child: Block
            for child in impedance_template.block.get_all_blocks():
                for parameter in child.event_dict:
                    if parameter.name == 'l_dc':
                        child.event_dict[parameter] = Const(inductance * 1e-3 / base_impedance)
                    else:
                        pass
            # Configure the template before assigning it: device models are
            # instantiated copies and must not retain the catalogue L default.
            impedance.rms_template = impedance_template
        else:
            pass
        grid.add_dc_line(impedance)
    else:
        pass
    boundary: Generator = Generator(name=source.loc_name, idtag=source.ID, code=source.for_name,
        active=active, P=0., vset=voltage, Snom=grid.Sbase)
    grid.add_generator(bus=source_bus, api_obj=boundary)
    if dynamic:
        dc_voltage: Var = Var('Vdc', reference=Ref.Vdc)
        power: Var = Var('Pdc', reference=Ref.P)
        reference: Var = Var('uset')
        template: RmsModelTemplate = RmsModelTemplate(name=source.loc_name + ' voltage source')
        template.block = Block(name=template.name, in_vars=list((dc_voltage,)), out_vars=list((power,)),
            algebraic_vars=list((power,)),
            algebraic_eqs=list((dc_voltage - reference * (nominal / terminal.Vnom),)),
            event_dict=dict(((reference, Const(setpoint)),)),
            external_mapping=dict(((Ref.Vdc, dc_voltage), (Ref.P, power))))
        boundary.rms_template = template
    else:
        pass
