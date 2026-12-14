"""Native balanced ElmLod RMS laws (PF 2024 General Load, section 5).

Load-flow polynomial selection and RMS static/dynamic composition are separate.
The dynamic powers start from the solved operating point, not nominal P/Q.
"""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.injections.elmlod import ElmLod
from VeraGridEngine.IO.dgs.devices.types.typlod import TypLod
import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.Symbolic import symbolic as sym
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType as Ref

RMS_FIELDS = ('lodst','i_nln','t1','tpu','tqu','tpf','tqf','kpf','kqf','udmin','udmax')



def _delayed_load_signal(block: Block, vf, signal: Expr, label: str,
                         initial: Expr, tau: float) -> Expr:
    """Add the selected native lag, omitting its state at zero time constant."""
    if tau == 0.:
        return signal
    state = vf.add_var(label)
    block.state_vars.append(state)
    block.diff_vars.append(vf.add_diff_var('d_'+label,base_var=state))
    block.state_eqs.append((signal-state)/Const(tau))
    block.init_eqs[state] = initial
    return state


def _load_lead(signal: Expr, filtered: Expr, gain: float,
               numerator: float | None, tau: float) -> Expr:
    """Evaluate one native lead-lag channel using the shared lag state."""
    if gain == 0.:
        return Const(0.)
    return Const(gain)*signal if tau == 0. else Const(gain)*filtered+Const(numerator/tau)*(signal-filtered)


def _load_voltage_polynomial(du: Expr, xu: Expr, v0: Expr, a: float,
                             beta: float, e0: float, e1: float, e2: float,
                             gain: float, numerator: float | None, tau: float) -> Expr:
    """Evaluate the independent native active or reactive voltage polynomial."""
    if gain == 0.:
        return Const(1.)
    u = Const(1.)+_load_lead(du,xu,1.,0. if tau == 0. else numerator/gain,tau)/v0
    u = sym.max(u,Const(1e-9))
    return Const(a)*u**Const(e0)+Const(beta)*u**Const(e1)+Const(1.-a-beta)*u**Const(e2)


def _require_load_rms_parameters(values: dict[str, float | int | None],
                                  fields: tuple[str, ...]) -> None:
    """Require only parameters actually read by the selected native load law."""
    missing = [field for field in fields if values[field] is None]
    if missing:
        raise ValueError('Missing TypLod RMS settings: '+', '.join(missing))
    for field in fields:
        if not math.isfinite(float(values[field])):
            raise ValueError(f'Nonfinite TypLod.{field}')

def build_dgs_load_template(vf, source: ElmLod, typ: TypLod | None,
                            frequency_hz: float) -> RmsModelTemplate:
    """Build the selected native load, with independent P/Q voltage laws.

    Two shared first-order states reproduce all four lead-lag channels. An
    algebraic-angle derivative supplies local frequency when explicitly enabled.
    Zero time constants remove the associated states instead of dividing by zero.
    """
    name = f'DGS ElmLod {source.loc_name}'
    template = RmsModelTemplate(name=name); template.tpe = DeviceType.LoadDevice
    b = Block(name=name); template.block = b
    v = vf.add_var('Vm', reference=Ref.Vm)
    angle = vf.add_var('Va', reference=Ref.Va)
    p = vf.add_var('P', reference=Ref.P); q = vf.add_var('Q', reference=Ref.Q)
    p0 = vf.add_var('P0'); q0 = vf.add_var('Q0'); v0 = vf.add_var('V0')
    b.in_vars = [v, angle]; b.out_vars = [p,q]; b.algebraic_vars = [p,q]
    b.external_mapping = {Ref.P:p,Ref.Q:q,Ref.Vm:v,Ref.Va:angle}
    b.event_dict = {p0:p,q0:q,v0:v}
    b.api_obj_mapping = {ParamPowerFlowReferenceType.Pl0:p0, ParamPowerFlowReferenceType.Ql0:q0}
    static = 1. if typ is None or typ.lodst is None else float(typ.lodst)/100.
    if not math.isfinite(static) or not 0. <= static <= 1.:
        raise ValueError('TypLod.lodst must be in [0,100]')
    ratio = v / v0
    if static == 1. or source.phtech.startswith(('1PH','2PH')) or (typ and typ.systp == 1):
        b.algebraic_eqs = [p-p0*ratio**2, q-q0*ratio**2]
        return template
    values = dict(zip(RMS_FIELDS, (typ.lodst,typ.i_nln,typ.t1,typ.tpu,typ.tqu,
                                  typ.tpf,typ.tqf,typ.kpf,typ.kqf,typ.udmin,typ.udmax)))
    _require_load_rms_parameters(values, ('i_nln','kpf','kqf','udmin','udmax'))
    if typ.i_nln not in (0,1,2,3):
        raise ValueError(f'Unsupported TypLod.i_nln={typ.i_nln}')
    if not 0.<typ.udmin<typ.udmax:
        raise ValueError('TypLod requires 0 < udmin < udmax')
    if not math.isfinite(frequency_hz) or frequency_hz<=0.:
        raise ValueError('Invalid nominal frequency')
    mode = typ.i_nln
    kpu = typ.aP*typ.kpu0 + typ.bP*typ.kpu1 + (1.-typ.aP-typ.bP)*typ.kpu
    kqu = typ.aQ*typ.kqu0 + typ.bQ*typ.kqu1 + (1.-typ.aQ-typ.bQ)*typ.kqu
    voltage_response = mode == 3 or kpu != 0. or kqu != 0.
    frequency_response = typ.kpf != 0. or typ.kqf != 0.
    if voltage_response or frequency_response:
        _require_load_rms_parameters(values, ('t1',))
        tau = typ.t1
        if tau < 0.:
            raise ValueError('Negative TypLod.t1')
    else:
        # No selected channel reads a time constant in this static-P/Q case.
        tau = 0.
    if mode != 3 and tau != 0.:
        required_leads = tuple(name for name,gain in (
            ('tpu',kpu),('tqu',kqu),('tpf',typ.kpf),('tqf',typ.kqf)) if gain != 0.)
        _require_load_rms_parameters(values, required_leads)
    du = v-v0
    df: Expr = Const(0.)
    if typ.kpf != 0. or typ.kqf != 0.:
        da = vf.add_diff_var('dVa_ElmLod', base_var=angle); b.diff_vars.append(da)
        df = da / Const(2.*math.pi*frequency_hz)


    if mode == 3:
        xu = _delayed_load_signal(b,vf,v,'xu',v,tau)
        denominator = sym.hard_sat(xu,typ.udmin,typ.udmax)
        pv = qv = (v/denominator)**2
        pf = (Const(1.)+df)**Const(typ.kpf)
        qf = (Const(1.)+df)**Const(typ.kqf)
    else:
        xu = _delayed_load_signal(b,vf,du,'xu',Const(0.),tau) if kpu != 0. or kqu != 0. else Const(0.)
        xf = _delayed_load_signal(b,vf,df,'xf',Const(0.),tau) if typ.kpf != 0. or typ.kqf != 0. else Const(0.)


        if mode == 0:
            pv = Const(1.)+_load_lead(du,xu,kpu,typ.tpu,tau)
            qv = Const(1.)+_load_lead(du,xu,kqu,typ.tqu,tau)
        else:
            pv = _load_voltage_polynomial(du,xu,v0,typ.aP,typ.bP,typ.kpu0,typ.kpu1,typ.kpu,kpu,typ.tpu,tau)
            qv = _load_voltage_polynomial(du,xu,v0,typ.aQ,typ.bQ,typ.kqu0,typ.kqu1,typ.kqu,kqu,typ.tqu,tau)
        if mode == 2:
            pf = sym.max(Const(1.)+_load_lead(df,xf,1.,0. if tau == 0. else typ.tpf/typ.kpf,tau),Const(1e-9))**Const(typ.kpf) if typ.kpf else Const(1.)
            qf = sym.max(Const(1.)+_load_lead(df,xf,1.,0. if tau == 0. else typ.tqf/typ.kqf,tau),Const(1e-9))**Const(typ.kqf) if typ.kqf else Const(1.)
        else:
            pf = Const(1.)+_load_lead(df,xf,typ.kpf,typ.tpf,tau)
            qf = Const(1.)+_load_lead(df,xf,typ.kqf,typ.tqf,tau)
        # PF section 5.2.2 equation 47: smooth low-voltage transition,
        # quadratic below udmin/2, and quadratic high-voltage adjustment.
        low = Const(typ.udmin); high = Const(typ.udmax)
        below_half = Const(1.)-sym.heaviside(v-low/Const(2.))
        below = Const(1.)-sym.heaviside(v-low)
        above = sym.heaviside(v-high)
        low_shape = below_half*Const(2.)*(v/low)**2+(Const(1.)-below_half)*(Const(1.)-Const(2.)*((v-low)/low)**2)
        adjustment = below*low_shape+(Const(1.)-below)*(Const(1.)+above*(v-high)**2)

    # In mode zero voltage and frequency contributions are additive.
    pd = pv+pf-Const(1.) if mode==0 else pv*pf
    qd = qv+qf-Const(1.) if mode==0 else qv*qf
    if mode != 3:
        pd = pd*adjustment; qd = qd*adjustment
    b.algebraic_eqs = [p-p0*(Const(static)*ratio**2+Const(1.-static)*pd),
                       q-q0*(Const(static)*ratio**2+Const(1.-static)*qd)]
    return template
