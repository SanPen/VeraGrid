# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Utils.Symbolic.block import (Block, VarPowerFlowReferenceType)
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic import symbolic as sym
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType


def build_dc_constant_current_rms_template(vfactory: VarFactory,
                                          commanded_current_base_pu: float | None = None) -> RmsModelTemplate:
    """Build the algebraic RMS model for one terminal of an ideal DC current source.

    :param vfactory: Variable factory for the model and terminal variables.
    :param commanded_current_base_pu: Signed terminal current base for a connected i0dc port.
    :return: Current injection template exposing DC voltage and active power.
    """
    # Bind the terminal voltage and power to the DC network interface.
    name: str = "DC constant-current injection"
    vdc: sym.Var = vfactory.add_var("Vdc", reference=VarPowerFlowReferenceType.Vdc)
    power: sym.Var = vfactory.add_var("P", reference=VarPowerFlowReferenceType.P)
    inputs: list[sym.Var] = list((vdc,))
    parameters: dict[sym.Var, sym.Const] = dict()
    api_mapping: dict[ParamPowerFlowReferenceType, sym.Var] = dict()
    current: sym.Expr
    if commanded_current_base_pu is None:
        ir_pu: sym.Var = vfactory.add_var("Ir_pu")
        parameters[ir_pu] = vfactory.add_const(None)
        api_mapping[ParamPowerFlowReferenceType.current_injection_ir_pu] = ir_pu
        current = ir_pu
    else:
        # The exported command is on the equipment current base, independent of isetp.
        name = "DC controlled-current injection"
        command: sym.Var = vfactory.add_var("i0dc")
        inputs.append(command)
        current = commanded_current_base_pu * command

    # The static current uses the consumption sign convention. Convert it
    # to generation-positive power using the instantaneous DC voltage.
    equations: Block = Block(
        name=name,
        in_vars=inputs.copy(),
        out_vars=list((power,)),
        algebraic_vars=list((power,)),
        algebraic_eqs=list((power + vdc * current,)),
        parameters=parameters,
        api_obj_mapping=api_mapping,
    )

    # Expose only the electrical signals used by the network coupling.
    template: RmsModelTemplate = RmsModelTemplate(name=name)
    template.tpe = DeviceType.CurrentInjectionDevice
    template.block = Block(
        name=name,
        children=list((equations,)),
        in_vars=inputs,
        out_vars=list((power,)),
        external_mapping=dict((
            (VarPowerFlowReferenceType.Vdc, vdc),
            (VarPowerFlowReferenceType.P, power),
        )),
    )
    return template


def DCVoltageSource(vfactory: VarFactory, Vdc: sym.Var,
                    name: str = "DC voltage source RMS template") -> RmsModelTemplate:
    """
    Builds an RMS model template for a DC voltage source with capacitive filtering.

    Models a DC voltage source (e.g., photovoltaic array, battery) connected through
    a DC-link capacitor and series resistance. The model captures the DC-side dynamics
    and power injection into the AC grid.

    The circuit consists of:
    - DC voltage source (Vpv) with internal resistance (Rpv)
    - DC-link capacitor (C) for energy storage and ripple filtering
    - DC current (Idc) and power (Pdc) output to the converter

    The differential-algebraic equations governing the system:
        - Algebraic: Pdc = Idc * Vdc (power balance)
        - Algebraic: Vpv = Vpv0 (source voltage)
        - Differential: C*dVdc/dt + Idc = (Vpv - Vdc)/Rpv (capacitor dynamics)

    :param vfactory: Factory that owns the symbolic variables in the model.
    :param Vdc: DC-link voltage state variable in per unit.
    :param name: Name assigned to the generated RMS model template.
    :return: Configured DC voltage-source RMS model template.
    """
    templ = RmsModelTemplate(name=name)
    templ.name = name

    # Vars:
    Idc = vfactory.add_var('Idc')
    Pdc = vfactory.add_var('Pdc')
    Vpv = vfactory.add_var('Vpv')
    dVdcdt = vfactory.add_diff_var('dVdcdt', base_var=Vdc)

    # Parameters
    C = vfactory.add_var('C')
    Rpv = vfactory.add_var('Rpv')
    Vpv0 = vfactory.add_var('Vpv0')

    event_dict = {
        C: vfactory.add_const(0.01),
        Rpv: vfactory.add_const(0.001),
        Vpv0: Vdc + Rpv * (Pdc / Vdc),
    }
    dc_block = Block(
        algebraic_eqs=[
            Pdc - Idc * Vdc,
            Vpv - Vpv0,
            dVdcdt * C + Idc - (Vpv - Vdc) / Rpv
        ],
        algebraic_vars=[Idc, Pdc, Vpv],
        diff_vars=[dVdcdt],
        event_dict=event_dict,
        out_vars=[Pdc, Idc],
        init_eqs={
            Idc: Pdc / Vdc,
            Vpv: Vpv0,
        },
        external_mapping={
            VarPowerFlowReferenceType.P: Pdc,
            VarPowerFlowReferenceType.Idc: Idc,
            VarPowerFlowReferenceType.Vdc: Vdc,
        },
    )
    templ.block = dc_block
    templ.comment = 'DC voltage source RMS model with DC-link capacitance'

    return templ

def DCCurrentSource(vfactory: VarFactory, Vdc: sym.Var,
                    name: str = "DC current source RMS template") -> RmsModelTemplate:
    """
    Builds an RMS model template for a DC current source with capacitive filtering.

    Models a DC current source (e.g., fuel cell, grid-connected inverter) connected through
    a DC-link capacitor and series resistance. The model captures the DC-side dynamics
    and power injection into the AC grid.

    The circuit consists of:
    - DC voltage source (Vpv) with internal resistance (Rpv)
    - DC-link capacitor (C) for energy storage and ripple filtering
    - DC current (Idc) and power (Pdc) output to the converter

    The differential-algebraic equations governing the system:
        - Algebraic: Pdc = Idc * Vdc (power balance)
        - Algebraic: Vpv = Vpv0 (source voltage)
        - Differential: C*dVdc/dt + Idc = (Vpv - Vdc)/Rpv (capacitor dynamics)

    :param vfactory: Factory that owns the symbolic variables in the model.
    :param Vdc: DC-link voltage state variable in per unit.
    :param name: Name assigned to the generated RMS model template.
    :return: Configured DC current-source RMS model template.
    """
    templ = RmsModelTemplate(name=name)
    templ.name = name

    # Vars:
    Idc = vfactory.add_var('Idc')
    Idc_src = vfactory.add_var('Idc_src')
    Pdc = vfactory.add_var('Pdc')
    Idc_src0 = vfactory.add_var('Idc_src0')
    dVdcdt = vfactory.add_diff_var('dVdcdt', base_var=Vdc)

    # Parameters
    C = vfactory.add_var('C')
    Rpv = vfactory.add_var('Rpv')
    Vpv0 = vfactory.add_var('Vpv0')

    event_dict = {
        C: vfactory.add_const(0.05),
        Rpv: vfactory.add_const(0.005),
        Vpv0: Vdc + Rpv * (Pdc / Vdc),
        Idc_src0: Pdc / Vdc,
    }
    dc_block = Block(
        algebraic_eqs=[
            Pdc - Idc * Vdc,
            Idc_src - Idc_src0,
            dVdcdt * C + Idc - Idc_src
        ],
        algebraic_vars=[Idc, Pdc, Idc_src],
        diff_vars=[dVdcdt],
        event_dict=event_dict,
        out_vars=[Pdc, Idc],
        init_eqs={
            Idc: Pdc / Vdc,
            Idc_src: Pdc / Vdc,
        },
        external_mapping={
            VarPowerFlowReferenceType.P: Pdc,
            VarPowerFlowReferenceType.Idc: Idc,
            VarPowerFlowReferenceType.Vdc: Vdc,
        },
    )
    templ.block = dc_block
    templ.comment = 'DC current source RMS model with DC-link capacitance'

    return templ


def DCPowerLimitedSource(vfactory: VarFactory, Vdc: sym.Var,
                         name: str = "DC power-limited source RMS template") -> RmsModelTemplate:
    """
    RMS DC source driven by a power reference with saturation.

    This model injects a commanded DC power into the DC-link while limiting
    the requested power with hard saturation:

        P_cmd = hard_sat(Pdc_ref0, -Pmax, Pmax)
        Idc_src = P_cmd / (Vdc + eps_v)

    DC-link dynamics are then:

        C * dVdc/dt + Idc - Idc_src = 0

    where Pdc = Idc * Vdc is the converter-side DC power variable.

    :param vfactory: Factory that owns the symbolic variables in the model.
    :param Vdc: DC-link voltage state variable in per unit.
    :param name: Name assigned to the generated RMS model template.
    :return: Configured power-limited DC-source RMS model template.
    """
    templ = RmsModelTemplate(name=name)
    templ.name = name

    Idc = vfactory.add_var('Idc')
    Idc_src = vfactory.add_var('Idc_src')
    Pdc = vfactory.add_var('Pdc')
    dVdcdt = vfactory.add_diff_var('dVdcdt', base_var=Vdc)

    C = vfactory.add_var('C')
    Pdc_ref0 = vfactory.add_var('Pdc_ref0')
    Pmax = vfactory.add_var('Pmax')
    eps_v = vfactory.add_var('eps_v')

    p_cmd = sym.hard_sat(Pdc_ref0, -Pmax, Pmax)

    event_dict = {
        C: vfactory.add_const(0.05),
        Pdc_ref0: Pdc,
        Pmax: vfactory.add_const(10.0),
        eps_v: vfactory.add_const(1e-9),
    }

    dc_block = Block(
        algebraic_eqs=[
            Pdc - Idc * Vdc,
            Idc_src - p_cmd / (Vdc + eps_v),
            dVdcdt * C + Idc - Idc_src,
        ],
        algebraic_vars=[Idc, Pdc, Idc_src],
        diff_vars=[dVdcdt],
        event_dict=event_dict,
        out_vars=[Pdc, Idc],
        init_eqs={
            Idc: Pdc / (Vdc + eps_v),
            Idc_src: Idc,
        },
        external_mapping={
            VarPowerFlowReferenceType.P: Pdc,
            VarPowerFlowReferenceType.Idc: Idc,
            VarPowerFlowReferenceType.Vdc: Vdc,
        },
    )

    templ.block = dc_block
    templ.comment = 'DC power-limited source RMS model'
    return templ


def DCPVSourceAveraged(vfactory: VarFactory, Vdc: sym.Var,
                       name: str = "Averaged PV DC source RMS template") -> RmsModelTemplate:
    """
    Averaged PV source with MPPT-like voltage reference and DC-link capacitor.

    Model structure:
    - Irradiance/temperature dependent available PV current (Ipv_av)
    - MPPT voltage reference set to estimated Vmp
    - Averaged boost relation to inject DC current into the link
    - DC-link capacitor dynamics: Cdc * dVdc/dt + Idc - Idc_src = 0

    :param vfactory: Factory that owns the symbolic variables in the model.
    :param Vdc: DC-link voltage state variable in per unit.
    :param name: Name assigned to the generated RMS model template.
    :return: Configured averaged photovoltaic DC-source RMS model template.
    """
    templ = RmsModelTemplate(name=name)
    templ.name = name

    # Variables
    Idc = vfactory.add_var('Idc')
    Idc_src = vfactory.add_var('Idc_src')
    Pdc = vfactory.add_var('Pdc')
    Ipv_av = vfactory.add_var('Ipv_av')
    Vmp_est = vfactory.add_var('Vmp_est')
    Vpv_ref = vfactory.add_var('Vpv_ref')
    duty = vfactory.add_var('duty')
    dVdcdt = vfactory.add_diff_var('dVdcdt', base_var=Vdc)

    # Parameters
    Cdc = vfactory.add_var('Cdc')
    eta_boost = vfactory.add_var('eta_boost')
    Isc_stc = vfactory.add_var('Isc_stc')
    Vmp_stc = vfactory.add_var('Vmp_stc')
    G = vfactory.add_var('G')
    T = vfactory.add_var('T')
    G_stc = vfactory.add_var('G_stc')
    T_stc = vfactory.add_var('T_stc')
    alpha_isc = vfactory.add_var('alpha_isc')
    beta_vmp = vfactory.add_var('beta_vmp')
    duty_min = vfactory.add_var('duty_min')
    duty_max = vfactory.add_var('duty_max')
    eps_v = vfactory.add_var('eps_v')

    event_dict = {
        Cdc: vfactory.add_const(0.01),
        eta_boost: vfactory.add_const(1.0),
        Isc_stc: vfactory.add_const(1.0),
        Vmp_stc: vfactory.add_const(0.01),
        G: vfactory.add_const(1000.0),
        T: vfactory.add_const(25.0),
        G_stc: vfactory.add_const(1000.0),
        T_stc: vfactory.add_const(25.0),
        alpha_isc: vfactory.add_const(0.0005),
        beta_vmp: vfactory.add_const(-0.0025),
        duty_min: vfactory.add_const(0.0),
        duty_max: vfactory.add_const(0.999),
        eps_v: vfactory.add_const(0.0),
    }

    duty_unsat = 1.0 - Vpv_ref / (Vdc + eps_v)
    duty_limited = sym.max(duty_min, duty_unsat)

    dc_block = Block(
        algebraic_eqs=[
            Pdc - Idc * Vdc,
            Ipv_av - Isc_stc * (G / G_stc) * (1.0 + alpha_isc * (T - T_stc)),
            Vmp_est - Vmp_stc * (1.0 + beta_vmp * (T - T_stc)),
            Vpv_ref - Vmp_est,
            duty - duty_limited,
            Idc_src - eta_boost * (1.0 - duty) * Ipv_av,
            dVdcdt * Cdc + Idc - Idc_src,
        ],
        algebraic_vars=[Idc, Pdc, Ipv_av, Vmp_est, Vpv_ref, duty, Idc_src],
        diff_vars=[dVdcdt],
        event_dict=event_dict,
        out_vars=[Pdc, Idc],
        init_eqs={
            Ipv_av: Isc_stc * (G / G_stc) * (1.0 + alpha_isc * (T - T_stc)),
            Vmp_est: Vmp_stc * (1.0 + beta_vmp * (T - T_stc)),
            Vpv_ref: Vmp_est,
            duty: duty_limited,
            Idc_src: eta_boost * (1.0 - duty) * Ipv_av,
            Idc: Idc_src,
        },
        external_mapping={
            VarPowerFlowReferenceType.P: Pdc,
            VarPowerFlowReferenceType.Idc: Idc,
            VarPowerFlowReferenceType.Vdc: Vdc,
        },
    )
    templ.block = dc_block
    templ.comment = 'Averaged photovoltaic DC source RMS model'

    return templ

def DCSimpleSourceAveraged(vfactory: VarFactory, Vdc: sym.Var,
                           name: str = "Simple averaged DC source RMS template") -> RmsModelTemplate:
    """
    Simplified averaged DC source with a DC-link capacitor.

    Model structure:
    - A controlled or fixed DC current source injects current into the DC link.
    - The converter extracts active power from the DC link.
    - A parallel DC resistance models losses/damping.
    - The DC-link capacitor defines the Vdc dynamic state.

    The core equation is:

        Cdc * dVdc/dt = Idc_src - Idc_conv - Vdc / Rdc

    with:

        Pdc = Vdc * Idc_conv

    Sign convention:
    - Idc_src > 0 injects current into the DC link.
    - Idc_conv > 0 means the converter extracts power from the DC link.
    - Pdc > 0 means active power is delivered from DC side to AC side.

    :param vfactory: Factory that owns the symbolic variables in the model.
    :param Vdc: DC-link voltage state variable in per unit.
    :param name: Name assigned to the generated RMS model template.
    :return: Configured simplified averaged DC-source RMS model template.
    """
    templ = RmsModelTemplate(name=name)
    templ.name = name

    # -------------------------------------------------------------------------
    # Variables
    # -------------------------------------------------------------------------
    Idc_conv = vfactory.add_var("Idc_conv")
    Idc_src = vfactory.add_var("Idc_src")
    Idc_loss = vfactory.add_var("Idc_loss")
    Pdc = vfactory.add_var("Pdc")

    # Vdc is the actual state variable. dVdcdt is the derivative variable linked
    # to Vdc through the dynamic framework.
    dVdcdt = vfactory.add_diff_var("dVdcdt", base_var=Vdc)

    # -------------------------------------------------------------------------
    # Parameters
    # -------------------------------------------------------------------------
    Cdc = vfactory.add_var("Cdc")
    Rdc = vfactory.add_var("Rdc")
    Idc_src_ref = vfactory.add_var("Idc_src_ref")
    eps_v = vfactory.add_var("eps_v")

    event_dict = {
        Cdc: vfactory.add_const(0.01),
        Rdc: vfactory.add_const(1.0),
        Idc_src_ref: vfactory.add_const(1.0),
        eps_v: vfactory.add_const(1e-6),
    }
    Vdc_init = (
        Rdc * Idc_src_ref
        + ((Rdc * Idc_src_ref) ** 2.0 - 4.0 * Rdc * Pdc) ** 0.5
    ) / 2.0
    # -------------------------------------------------------------------------
    # Algebraic and differential equations
    # -------------------------------------------------------------------------
    dc_block = Block(
        algebraic_eqs=[
            # The source current is directly imposed. Later this can be replaced
            # by a controller, PV law, battery law, or DC network equation.
            Idc_src - Idc_src_ref,
            Pdc - Vdc * Idc_conv,
            Idc_loss - Vdc / Rdc,

            # DC-link capacitor dynamic balance.
            # Cdc * dVdc/dt = Idc_src - Idc_conv - Idc_loss
            Cdc * dVdcdt - Idc_src + Idc_conv + Idc_loss,
        ],
        algebraic_vars=[
            Idc_src,
            Idc_conv,
            Idc_loss,
            Pdc,
        ],
        diff_vars=[
            dVdcdt,
        ],
        event_dict=event_dict,
        out_vars=[
            Pdc,
            Idc_conv,
            Idc_src,
            Idc_loss,
        ],
        init_eqs={
            Idc_src: Idc_src_ref,
            Vdc: Vdc_init,
            Idc_loss: Vdc / Rdc,
            Idc_conv: Pdc / (Vdc + eps_v)
        },
        external_mapping={
            VarPowerFlowReferenceType.P: Pdc,
            VarPowerFlowReferenceType.Idc: Idc_conv,
            VarPowerFlowReferenceType.Vdc: Vdc,
        },
    )

    templ.block = dc_block
    templ.comment = 'Simple averaged DC source RMS model'

    return templ
