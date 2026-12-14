# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ElecDynBlk, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ElecDynBlk rotor-current controller for PSAT Type 3 wind turbines."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_psat_type3_elec_dyn_blk_template(
        vf: VarFactory,
        name: str | None = None,
        Sbase: float = 100000000.0,
        Vbus0: float = 1.0,
        angle_0: float = -0.00243,
        Pc: float = 0.0160000000000082,
        Qc: float = 0.030527374471207,
        omega_m0: float | None = None,
        Pnom: float = 10.0,
        Vbase: float = 400000.0,
        freq: float = 50.0,
        Rs: float = 0.1,
        Xs: float = 1.0,
        Rr: float = 0.1,
        Xr: float = 0.8,
        Xm: float = 30.0,
        Hm: float = 0.3,
        iqr_max: float = 1.0,
        idr_max: float = 1.0,
        iqr_min: float = -1.0,
        idr_min: float = -1.0,
        poles: int = 2,
        Kv: float = 10.0,
        Te: float = 0.01,
        Tdmy: float = 1.0,
) -> RmsModelTemplate:
    """Build the PSAT Type-3 rotor-current dynamic controller block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Sbase: System base apparent power in VA.
    :param Vbus0: Initial bus voltage magnitude in pu.
    :param angle_0: Initial bus voltage angle in radians.
    :param Pc: Initial active power in pu.
    :param Qc: Initial reactive power in pu.
    :param omega_m0: Optional initial rotor speed in pu.
    :param Pnom: Nominal machine power in VA.
    :param Vbase: Nominal voltage in V.
    :param freq: Nominal frequency in Hz.
    :param Rs: Stator resistance in pu.
    :param Xs: Stator reactance in pu.
    :param Rr: Rotor resistance in pu.
    :param Xr: Rotor reactance in pu.
    :param Xm: Magnetizing reactance in pu.
    :param Hm: Inertia constant in seconds.
    :param iqr_max: Upper q-axis rotor current limit in pu.
    :param idr_max: Upper d-axis rotor current limit in pu.
    :param iqr_min: Lower q-axis rotor current limit in pu.
    :param idr_min: Lower d-axis rotor current limit in pu.
    :param poles: Number of pole pairs.
    :param Kv: Voltage control gain.
    :param Te: Power control time constant in seconds.
    :param Tdmy: Voltage control dummy time constant in seconds.
    :return: Two-input, two-output rotor current controller template.
    :raises ValueError: Invalid parameters, zero reactances, or inconsistent current bounds.
    """
    eff_omega_m0: float = (
        min(max(0.5 * Pc * Sbase / Pnom + 0.5, 0.5), 1.0)
        if omega_m0 is None
        else omega_m0
    )
    values: tuple[float, ...] = (
        Sbase, Vbus0, angle_0, Pc, Qc, eff_omega_m0, Pnom, Vbase, freq,
        Rs, Xs, Rr, Xr, Xm, Hm, iqr_max, idr_max, iqr_min, idr_min,
        float(poles), Kv, Te, Tdmy,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('ElecDynBlk parameters must be finite')
    elif min(Sbase, Vbus0, eff_omega_m0, Pnom, Vbase, freq, Xm, Hm, float(poles), Kv, Tdmy) <= 0.0:
        raise ValueError('ElecDynBlk base ratings, Xm, Hm, Kv, and Tdmy must be positive')
    elif Te < 0.0 or iqr_min > iqr_max or idr_min > idr_max:
        raise ValueError('ElecDynBlk requires nonnegative Te and ordered current limits')
    else:
        pass

    x1_val: float = Xm + Xs
    vds0: float = -Vbus0 * math.sin(angle_0)
    vqs0: float = Vbus0 * math.cos(angle_0)
    denom0: float = Rs * vds0 - x1_val * vqs0
    if denom0 == 0.0:
        raise ValueError('ElecDynBlk steady-state dq denominator Rs*vds0 - x1*vqs0 is zero')
    else:
        pass

    iqr0_val: float = -x1_val * Pnom * (2.0 * eff_omega_m0 - 1.0) / Vbus0 / Xm / Sbase / eff_omega_m0
    ids0_val: float = (-(vds0 * vds0) + vds0 * Xm * iqr0_val - x1_val * Qc) / denom0
    iqs0_val: float = (-(vds0 * vqs0) + vqs0 * Xm * iqr0_val - Rs * Qc) / denom0
    idr0_val: float = -(vqs0 + Rs * iqs0_val + x1_val * ids0_val) / Xm

    template_name: str = 'ElecDynBlk' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare runtime parameters.
    sbase_var: Var = c.parameter('Sbase', Sbase)
    pnom_var: Var = c.parameter('Pnom', Pnom)
    xs_var: Var = c.parameter('Xs', Xs)
    xm_var: Var = c.parameter('Xm', Xm)
    iqr_max_var: Var = c.parameter('iqr_max', iqr_max)
    iqr_min_var: Var = c.parameter('iqr_min', iqr_min)
    idr_max_var: Var = c.parameter('idr_max', idr_max)
    idr_min_var: Var = c.parameter('idr_min', idr_min)
    kv_var: Var = c.parameter('Kv', Kv)
    te_var: Var = c.parameter('Te', Te)
    tdmy_var: Var = c.parameter('Tdmy', Tdmy)

    # Declare open inputs: rotor speed and terminal bus voltage magnitude.
    omega_m: Var = c.input('omega_m', Const(eff_omega_m0))
    vbus: Var = c.input('Vbus', Const(Vbus0))

    # Active-power reference curve pwa = max(min(2*omega_m - 1, 1), 0) * Pnom / Sbase.
    pwa_expr: Expr = (
        sym.hard_sat(Const(2.0) * omega_m - Const(1.0), Const(0.0), Const(1.0))
        * pnom_var
        / sbase_var
    )
    pwa: Var = c.algebraic('pwa', pwa_expr, pwa_expr)

    # Declare bounded rotor-current states and held-constant references (Vref, iqr_off).
    idr_state: Var = vf.add_var(name=f'idr_{template_name}')
    iqr_state: Var = vf.add_var(name=f'iqr_{template_name}')
    vref: Var = vf.add_var(name=f'Vref_{template_name}')
    iqr_off: Var = vf.add_var(name=f'iqr_off_{template_name}')

    idr_init: Expr = sym.hard_sat(Const(idr0_val), idr_min_var, idr_max_var)
    iqr_init: Expr = sym.hard_sat(Const(iqr0_val), iqr_min_var, iqr_max_var)

    # Initialize held-constant references so both state derivatives vanish at t=0.
    c.block.event_dict[vref] = vbus - (idr_state + vbus / xm_var) / kv_var
    c.block.event_dict[iqr_off] = (
        -(xs_var + xm_var) * pwa / vbus / xm_var / omega_m - iqr_state
    )

    idr: Var = c.differential(
        idr_state,
        (kv_var * (vbus - vref) - vbus / xm_var - idr_state) / tdmy_var,
        idr_init,
        idr_min_var,
        idr_max_var,
    )

    iqr_target_expr: Expr = -(xs_var + xm_var) * pwa / vbus / xm_var / omega_m - iqr_off
    iqr: Var
    if Te == 0.0:
        iqr = c.algebraic(
            'iqr',
            sym.hard_sat(iqr_target_expr, iqr_min_var, iqr_max_var),
            iqr_init,
        )
    else:
        iqr = c.differential(
            iqr_state,
            (iqr_target_expr - iqr_state) / te_var,
            iqr_init,
            iqr_min_var,
            iqr_max_var,
        )

    return c.finish((idr, iqr), 'OpenIPSL PSAT Type 3 ElecDynBlk rotor-current controller')
