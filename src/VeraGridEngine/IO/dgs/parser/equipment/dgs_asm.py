"""Native balanced single-cage induction-machine RMS equations and controls."""

from VeraGridEngine.IO.dgs.devices.injections.elmasm import ElmAsm
from VeraGridEngine.IO.dgs.devices.types.typasmo import TypAsmo
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_dgs_asm_template(factory: VarFactory, source: ElmAsm, machine_type: TypAsmo,
                           system_mva: float, terminal_kv: float,
                           connected_inputs: tuple[str, ...] = tuple()) -> RmsModelTemplate:
    """Build the unsaturated single-cage equations and native mechanical ports.

    :param factory: Circuit symbol owner.
    :param source: Native element and mechanical settings.
    :param machine_type: Electrical, rotor, selector and inertia source data.
    :param system_mva: Network power base.
    :param terminal_kv: Bus nominal line-to-line voltage.
    :param connected_inputs: Incoming slot labels resolved by the DGS connection map.
    :return: Native physical RMS block with signed network injections.
    """
    if (source.i_mot not in (0, 1) or source.idfig not in (0, 2) or source.bustp != 'AS' or source.pmode != 0
            or machine_type.i_sat != 0 or machine_type.i_cage != 0 or machine_type.i_cdisp not in (None, 0) or machine_type.nphase != 3
            or source.iUseStart not in (None, 0) or source.iconfed not in (None, 0)
            or source.iopt_slip not in (None, 0) or machine_type.i_trans not in (None, 0)):
        raise ValueError('ElmAsm RMS currently requires standard, AS, electrical-power three-phase data without startup or converter-fed options')
    else:
        pass
    if (machine_type.J is None or source.Jme is None or source.gratio is None or source.mdmex is None
            or machine_type.nppol <= 0 or machine_type.sgn <= 0.0 or machine_type.ugn <= 0.0
            or machine_type.frequ <= 0.0 or machine_type.pgn <= 0.0 or machine_type.anend <= 0.0
            or machine_type.J <= 0.0 or source.Jme < 0.0 or system_mva <= 0.0):
        raise ValueError('ElmAsm RMS requires exported inertia, mechanical-load settings and positive electrical bases')
    else:
        pass
    if not math.isclose(terminal_kv, machine_type.ugn, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError('ElmAsm RMS currently requires matching nominal machine and terminal voltages')
    else:
        pass
    if not all(math.isfinite(value) for value in (machine_type.J, source.Jme,
            source.gratio, source.mdmex, machine_type.sgn, machine_type.frequ,
            machine_type.pgn, machine_type.anend, system_mva, terminal_kv)):
        raise ValueError('ElmAsm RMS requires finite mechanical and electrical bases')
    else:
        pass
    if source.idfig == 2 and (source.slipset is None or not math.isfinite(source.slipset)
            or not 0.0 < source.slipset < 100.0 or source.iopt_slip != 0):
        raise ValueError('ElmAsm variable resistance requires an exported fixed operating slip')
    else:
        pass
    # TODO: Extend rotor topology and saturation only after their PF injection
    # laws fit the existing numerical formulation, without device/data changes.
    if not all(math.isfinite(value) for value in (machine_type.rstr, machine_type.xstr,
            machine_type.xm, machine_type.rrtrA, machine_type.xrtrA)) or machine_type.rstr < 0.0 or machine_type.xstr < 0.0 or machine_type.xm <= 0.0 or machine_type.rrtrA <= 0.0 or machine_type.xrtrA <= 0.0:
        raise ValueError('ElmAsm single-cage RMS requires finite positive rotor and magnetizing data')
    else:
        pass
    ratio: Const = Const(machine_type.sgn * 1e-3 / system_mva)
    rs: Const = Const(machine_type.rstr)
    xs: Const = Const(machine_type.xstr)
    wb: Const = Const(2.0 * math.pi * machine_type.frequ)
    inertia: float = machine_type.J + source.Jme * source.gratio ** 2
    mechanical_time: Const = Const(inertia * (2.0 * math.pi * machine_type.frequ / machine_type.nppol) ** 2 / (machine_type.sgn * 1000.0))
    one: Const = Const(1.0)
    epsilon: Const = Const(1e-12)
    vm: Var = factory.add_var('Vm', reference=VarPowerFlowReferenceType.Vm)
    va: Var = factory.add_var('Va', reference=VarPowerFlowReferenceType.Va)
    power: Var = factory.add_var('P', reference=VarPowerFlowReferenceType.P)
    reactive: Var = factory.add_var('Q', reference=VarPowerFlowReferenceType.Q)
    ir: Var = factory.add_var('stator_current_real')
    ii: Var = factory.add_var('stator_current_imag')
    mr: Var = factory.add_var('main_flux_real')
    mi: Var = factory.add_var('main_flux_imag')
    speed: Var = factory.add_var('speed')
    real_flux: Var = factory.add_var('rotor_flux_real')
    imag_flux: Var = factory.add_var('rotor_flux_imag')
    mutual: Const = Const(machine_type.xm)
    rotor_leakage: Const = Const(machine_type.xrtrA)
    rotor_resistance: Const = Const(machine_type.rrtrA)
    rotor_real: Expr = (real_flux - mr) / rotor_leakage
    rotor_imag: Expr = (imag_flux - mi) / rotor_leakage
    voltage_real: Expr = vm * sym.cos(va)
    voltage_imag: Expr = vm * sym.sin(va)
    electrical_torque: Expr = mr * ii - mi * ir
    power_input: Var = factory.add_var('pt')
    torque_input: Var = factory.add_var('xmdm')
    additional_torque: Var = factory.add_var('addmt')
    additional_resistance: Var = factory.add_var('rradd')
    power_scale: Const = Const(machine_type.pgn / machine_type.sgn)
    nominal_speed: float = machine_type.anend * machine_type.nppol / (60.0 * machine_type.frequ)
    torque_scale: Const = Const(machine_type.pgn / (machine_type.sgn * nominal_speed))
    initial_commands: dict[Var, Expr | Const] = dict(((power_input, -electrical_torque * speed / power_scale),
        (torque_input, electrical_torque / torque_scale), (additional_torque, Const(0.0)), (additional_resistance, Const(0.0))))
    events: dict[Var, Expr | Const] = dict()
    for command, command_initial in initial_commands.items():
        if command.name not in connected_inputs:
            events[command] = command_initial
        else:
            pass
    shaft_torque: Expr
    if source.i_mot == 0 or 'pt' in connected_inputs:
        shaft_torque = -power_input * power_scale / sym.max(speed, Const(.001))
    elif 'xmdm' in connected_inputs:
        shaft_torque = torque_input * torque_scale
    else:
        coefficient: Var = factory.add_var('shaft_coefficient')
        exponent: Const = Const(source.mdmex)
        shaft_torque = coefficient * sym.max(speed, epsilon) ** exponent
        events[coefficient] = electrical_torque / sym.max(speed, epsilon) ** exponent
    shaft_torque += Const(-1.0 if source.i_mot == 0 else 1.0) * additional_torque * torque_scale
    # Recover the steady rotor state directly from solved terminal P/Q/V.
    initial_ir: Expr = -(power * sym.cos(va) + reactive * sym.sin(va)) / (ratio * vm)
    initial_ii: Expr = -(power * sym.sin(va) - reactive * sym.cos(va)) / (ratio * vm)
    initial_mr: Expr = voltage_imag - rs * ii - xs * ir
    initial_mi: Expr = -voltage_real + rs * ir - xs * ii
    main_squared: Expr = sym.max(mr * mr + mi * mi, epsilon)
    sum_real: Expr = mr / mutual - ir
    sum_imag: Expr = mi / mutual - ii
    wr: Expr = (sum_real * mr + sum_imag * mi) / main_squared
    wi: Expr = (sum_imag * mr - sum_real * mi) / main_squared
    initial_slip: Var = factory.add_var('initial_slip')
    events[initial_slip] = -wi * rotor_resistance / (one + wr * rotor_leakage)
    initial_speed: Expr = one - initial_slip
    if source.idfig == 2:
        prescribed_slip: float = source.slipset * (.01 if source.i_mot == 1 else -.01)
        # For one cage, the solved current fixes total resistance divided by
        # slip. Preserve that exact ratio using the existing PF electrical data.
        initial_commands[additional_resistance] = rotor_resistance * (Const(prescribed_slip) / initial_slip - one)
        if 'rradd' not in connected_inputs:
            events[additional_resistance] = initial_commands[additional_resistance]
        else:
            pass
        initial_speed = one - Const(prescribed_slip)
    else:
        pass
    main: Expr = mr + Const(1j) * mi
    rotor_current_seed: Expr = -Const(1j) * initial_slip * main / (rotor_resistance + Const(1j) * initial_slip * rotor_leakage)
    rotor_seed: Expr = main + rotor_leakage * rotor_current_seed
    states: list[Var] = list((real_flux, imag_flux, speed))
    equations: list[Expr] = list((
        -wb * (rotor_resistance + additional_resistance) * rotor_real + wb * (one - speed) * imag_flux,
        -wb * (rotor_resistance + additional_resistance) * rotor_imag - wb * (one - speed) * real_flux,
        (electrical_torque - shaft_torque) / mechanical_time))
    initial: dict[Var, Expr | Const] = dict(((ir, initial_ir), (ii, initial_ii),
        (mr, initial_mr), (mi, initial_mi), (speed, initial_speed),
        (real_flux, sym.real(rotor_seed)), (imag_flux, sym.imag(rotor_seed))))
    for command, command_initial in initial_commands.items():
        if command.name in connected_inputs:
            initial[command] = command_initial
        else:
            pass
    template: RmsModelTemplate = RmsModelTemplate(name='DGS native induction machine')
    template.tpe = DeviceType.GeneratorDevice
    template.block = Block(name='DGS native induction machine',
        in_vars=list((vm, va, power_input, torque_input, additional_torque, additional_resistance)), out_vars=list((power, reactive, speed)),
        state_vars=states, state_eqs=equations,
        algebraic_vars=list((ir, ii, mr, mi, power, reactive)),
        algebraic_eqs=list((voltage_real - rs * ir + xs * ii + mi,
            voltage_imag - rs * ii - xs * ir - mr,
            mr - mutual * (ir + rotor_real),
            mi - mutual * (ii + rotor_imag),
            power + ratio * (voltage_real * ir + voltage_imag * ii),
            reactive + ratio * (voltage_imag * ir - voltage_real * ii))),
        event_dict=events, init_eqs=initial,
        external_mapping=dict(((VarPowerFlowReferenceType.Vm, vm), (VarPowerFlowReferenceType.Va, va),
            (VarPowerFlowReferenceType.P, power), (VarPowerFlowReferenceType.Q, reactive))))
    return template
