# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Turbine, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/Turbine template.

Deviation from ``Turbine.mo``: in the source model, ``Dw2w`` adds ``+1`` to
``SPEED`` before feeding ``flag10`` and ``dm_select``, which themselves add
``+1`` to their ``speed`` input (producing ``SPEED + 2`` at nominal speed and
preventing steady-state initialization when ``Flag == 1`` or ``Dm != 0``). Here
``SPEED`` (deviation from nominal, ``0.0`` at equilibrium) is passed directly
to the ``Flag`` and ``Dm_select`` expressions so that both evaluate to ``1.0``
at nominal speed, and ``s4`` initializes to ``PELEC + Dm`` so ``PMECH == PELEC``
at equilibrium even when ``Dm != 0``.
"""
from __future__ import annotations

from enum import IntEnum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
import VeraGridEngine.Utils.procedural_logic as pl
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class TurbineDelayType(IntEnum):
    """Transport lag realization for GGOV1 Turbine."""

    FIXED_DELAY = 1
    PADE_DELAY = 2


def build_turbine_template(
    vf: VarFactory,
    name: str | None = None,
    Flag: int = 1,
    delay: int | TurbineDelayType = TurbineDelayType.FIXED_DELAY,
    Tact: float = 0.5,
    Kturb: float = 1.5,
    Tb: float = 0.1,
    Tc: float = 0.0,
    Teng: float = 0.0,
    Tfload: float = 3.0,
    Dm: float = 0.0,
    Vmax: float = 1.0,
    Vmin: float = 0.15,
    Ropen: float = 0.1,
    Rclose: float = -0.1,
    Tsa: float = 4.0,
    Tsb: float = 5.0,
    DELT: float = 0.005,
    Wfnl: float = 0.2,
) -> RmsModelTemplate:
    """Build the GE GGOV1 and GGOV1DU turbine dynamic model.

    Includes the rate- and position-limited valve actuator ``s3``, fuel-flow
    speed-dependence switch ``Flag``, damping selector ``Dm_select``, optional
    transport delay ``Teng``, turbine lead-lag ``s4``, and exhaust temperature
    measurement chain ``s9`` -> ``s5``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Turbine``.
    :param Flag: Fuel source switch (``0`` independent of speed, ``1`` proportional).
    :param delay: Transport delay realization (``FIXED_DELAY`` or ``PADE_DELAY``).
    :param Tact: Actuator time constant in seconds.
    :param Kturb: Turbine gain in per unit.
    :param Tb: Turbine lag time constant in seconds.
    :param Tc: Turbine lead time constant in seconds.
    :param Teng: Diesel transport lag time constant in seconds.
    :param Tfload: Load limiter / exhaust temperature lag time constant in seconds.
    :param Dm: Mechanical damping coefficient.
    :param Vmax: Maximum valve position limit.
    :param Vmin: Minimum valve position limit.
    :param Ropen: Maximum valve opening rate in pu/s.
    :param Rclose: Maximum valve closing rate in pu/s.
    :param Tsa: Temperature detection lead time constant in seconds.
    :param Tsb: Temperature detection lag time constant in seconds.
    :param DELT: Simulation time step parameter (retained for API parity).
    :param Wfnl: No-load fuel flow in per unit.
    :return: Three-input, three-output Turbine template.
    :raises ValueError: Invalid parameter values.
    """
    params: tuple[float, ...] = (
        Tact, Kturb, Tb, Tc, Teng, Tfload, Dm, Vmax, Vmin, Ropen, Rclose, Tsa, Tsb, DELT, Wfnl
    )
    if not all(math.isfinite(val) for val in params):
        raise ValueError('Turbine parameters must be finite')
    elif Flag not in (0, 1):
        raise ValueError('Turbine Flag must be 0 or 1')
    elif delay not in (TurbineDelayType.FIXED_DELAY, TurbineDelayType.PADE_DELAY):
        raise ValueError('Turbine delay must be TurbineDelayType.FIXED_DELAY or PADE_DELAY')
    elif Tact <= 0.0 or Kturb == 0.0:
        raise ValueError('Turbine requires Tact > 0 and nonzero Kturb')
    elif Tb < 0.0 or Teng < 0.0 or Tfload < 0.0 or Tsb < 0.0:
        raise ValueError('Turbine time constants Tb, Teng, Tfload, Tsb must be nonnegative')
    elif (Tb == 0.0 and Tc != 0.0) or (Tsb == 0.0 and Tsa != 0.0):
        raise ValueError('Turbine lead-lag requires nonzero lag when lead is nonzero')
    elif Vmin > Vmax or Rclose > Ropen:
        raise ValueError('Turbine requires Vmin <= Vmax and Rclose <= Ropen')
    else:
        pass

    instance_name: str = 'Turbine' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching names and defaults.
    tact: Var = c.parameter('Tact', Tact)
    kturb: Var = c.parameter('Kturb', Kturb)
    tb: Var = c.parameter('Tb', Tb)
    tc: Var = c.parameter('Tc', Tc)
    teng: Var = c.parameter('Teng', Teng)
    tfload: Var = c.parameter('Tfload', Tfload)
    dm: Var = c.parameter('Dm', Dm)
    vmax: Var = c.parameter('Vmax', Vmax)
    vmin: Var = c.parameter('Vmin', Vmin)
    ropen: Var = c.parameter('Ropen', Ropen)
    rclose: Var = c.parameter('Rclose', Rclose)
    tsa: Var = c.parameter('Tsa', Tsa)
    tsb: Var = c.parameter('Tsb', Tsb)
    wfnl: Var = c.parameter('Wfnl', Wfnl)

    # Declare open input ports and equilibrium initializations.
    speed: Var = c.input('SPEED', Const(0.0))
    pelec: Var = c.input('PELEC', Const(0.5))
    fsr0: Expr = (pelec + dm) / kturb + wfnl
    fsr: Var = c.input('FSR', fsr0)

    # Rate- and position-limited valve actuator loop producing VSTROKE.
    s3_var: Var = vf.add_var(name=f's3_{instance_name}')
    vstroke: Var = vf.add_var(name=f'VSTROKE_{instance_name}')
    rate_demand: Expr = sym.hard_sat((fsr - vstroke) / tact, rclose, ropen)
    s3: Var = c.differential(s3_var, rate_demand, fsr0)
    c.block.algebraic_vars.append(vstroke)
    c.block.algebraic_eqs.append(vstroke - sym.hard_sat(s3, vmin, vmax))
    c.block.init_eqs[vstroke] = sym.hard_sat(fsr0, vmin, vmax)

    # Fuel-source speed-dependence (Flag) and damping-capability (Dm_select) factors.
    flag_out: Expr = speed + Const(1.0) if Flag == 1 else Const(1.0)
    dm_select_out: Expr = speed + Const(1.0) if Dm >= 0.0 else (speed + Const(1.0)) ** dm

    # Fuel flow and turbine torque conversion before transport delay.
    fuel_flow: Expr = flag_out * vstroke
    turbine_torque: Expr = kturb * (fuel_flow - wfnl)
    torque_init: Expr = pelec + dm

    # Optional diesel transport delay (bypassed when Teng == 0).
    s4_input: Expr
    if Teng > 0.0 and delay == TurbineDelayType.FIXED_DELAY:
        undelayed_torque: Var = c.algebraic('UndelayedTorque', turbine_torque, torque_init)
        delayed_torque: Var = vf.add_var(name=f'DelayedTorque_{instance_name}')
        c.block.mode_dict[delayed_torque] = torque_init
        c.block.init_eqs[delayed_torque] = torque_init
        c.block.procedural_logic.append(
            pl.delay(undelayed_torque, teng, delayed_torque, name='FuelTransportDelay')
        )
        s4_input = delayed_torque
    elif Teng > 0.0 and delay == TurbineDelayType.PADE_DELAY:
        # 2nd-order Padé approximation: (1 - T/2 s + T^2/12 s^2) / (1 + T/2 s + T^2/12 s^2).
        pade_x1: Var = vf.add_var(name=f'PadeX1_{instance_name}')
        pade_x2: Var = vf.add_var(name=f'PadeX2_{instance_name}')
        c.differential(pade_x1, pade_x2, torque_init)
        c.differential(
            pade_x2,
            (Const(12.0) / (teng * teng)) * (turbine_torque - pade_x1) - (Const(6.0) / teng) * pade_x2,
            Const(0.0),
        )
        s4_input = c.algebraic('DelayedTorque', turbine_torque - teng * pade_x2, torque_init)
    else:
        s4_input = turbine_torque

    # Turbine lead-lag s4 and mechanical power output PMECH.
    s4: Var = c.lead_lag('s4', s4_input, tc, tb, Tc, Tb, torque_init)
    pmech: Var = c.algebraic('PMECH', s4 - dm * dm_select_out, pelec)

    # Exhaust temperature measurement chain s9 (lead-lag) -> s5 (lag) -> TEXM.
    temp_input: Expr = fuel_flow * dm_select_out
    s9: Var = c.lead_lag('s9', temp_input, tsa, tsb, Tsa, Tsb, fsr0)
    texm: Var = c.lag('TEXM', s9, tfload, Tfload, fsr0)

    return c.finish((pmech, texm, vstroke), 'GE GGOV1 and GGOV1DU turbine dynamic model')
