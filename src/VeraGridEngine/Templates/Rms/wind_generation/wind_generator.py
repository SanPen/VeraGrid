# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WindGenerator, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""WindGenerator time-varying wind speed signal model."""
from __future__ import annotations

from enum import Enum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class WindGeneratorType(Enum):
    """Wind speed profile selector matching WindGenerator ``typ``."""

    CONSTANT = 1
    GUST = 2
    MEXICAN_HAT = 3


def _resolve_wind_generator_type(typ: WindGeneratorType | int) -> WindGeneratorType:
    """Resolve an enum or integer selector into ``WindGeneratorType``.

    :param typ: Profile selector as ``WindGeneratorType`` or integer ``1..3``.
    :return: Validated ``WindGeneratorType`` enum member.
    :raises ValueError: Unsupported wind profile selector.
    """
    if isinstance(typ, WindGeneratorType):
        return typ
    elif isinstance(typ, int) and not isinstance(typ, bool):
        if typ == 1:
            return WindGeneratorType.CONSTANT
        elif typ == 2:
            return WindGeneratorType.GUST
        elif typ == 3:
            return WindGeneratorType.MEXICAN_HAT
        else:
            raise ValueError('WindGenerator typ must be 1 (constant), 2 (gust), or 3 (mexican hat)')
    else:
        raise ValueError('WindGenerator typ must be a WindGeneratorType or integer 1..3')


def build_wind_generator_template(
        vf: VarFactory,
        name: str | None = None,
        tstart: float = 5.0,
        tstop: float = 10.0,
        v0: float = 14.0,
        vmax: float = 25.0,
        wmag: float = -4.0,
        sigma: float = 1.0,
        typ: WindGeneratorType | int = WindGeneratorType.CONSTANT,
) -> RmsModelTemplate:
    """Build the WindGenerator wind speed signal template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param tstart: Start time of the wind gust in seconds.
    :param tstop: Stop time of the wind gust in seconds.
    :param v0: Steady-state wind speed in m/s.
    :param vmax: Peak wind speed for Mexican Hat profile in m/s.
    :param wmag: Magnitude of the wind gust in m/s.
    :param sigma: Mexican Hat wavelet shape factor.
    :param typ: Wind profile selector (1: constant, 2: gust, 3: Mexican Hat).
    :return: Zero-input, one-output wind speed template with output ``Vw``.
    :raises ValueError: Nonfinite parameters, invalid selector, or invalid window/shape.
    """
    mode: WindGeneratorType = _resolve_wind_generator_type(typ)
    values: tuple[float, ...] = (tstart, tstop, v0, vmax, wmag, sigma)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('WindGenerator parameters must be finite')
    elif mode == WindGeneratorType.GUST and tstop <= tstart:
        raise ValueError('WindGenerator gust mode requires tstop > tstart')
    elif mode == WindGeneratorType.MEXICAN_HAT and sigma <= 0.0:
        raise ValueError('WindGenerator Mexican hat mode requires sigma > 0')
    else:
        pass

    template_name: str = 'WindGenerator' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare WindGenerator parameters.
    tstart_var: Var = c.parameter('tstart', tstart)
    tstop_var: Var = c.parameter('tstop', tstop)
    v0_var: Var = c.parameter('v0', v0)
    vmax_var: Var = c.parameter('vmax', vmax)
    wmag_var: Var = c.parameter('wmag', wmag)
    sigma_var: Var = c.parameter('sigma', sigma)

    # Reserved global simulation time symbol resolved by VeraGrid's RMS solver.
    glob_time: Var = vf.add_var('glob_time')

    # Construct the runtime and t=0 initialization expressions for the selected wind profile.
    vw_expr: Expr
    vw_init: Expr
    if mode == WindGeneratorType.CONSTANT:
        vw_expr = v0_var
        vw_init = v0_var
    elif mode == WindGeneratorType.GUST:
        wgwidth_expr: Expr = tstop_var - tstart_var
        # condition: time > tstart and time < tstop (heaviside(0) = 0 in VeraGrid).
        gust_gate: Expr = sym.heaviside(glob_time - tstart_var) * sym.heaviside(tstop_var - glob_time)
        gust_wave: Expr = (
            wmag_var
            * (Const(1.0) - sym.cos((glob_time - tstart_var) * Const(2.0 * math.pi) / wgwidth_expr))
            / Const(2.0)
        )
        vw_expr = v0_var + gust_gate * gust_wave

        # Evaluate the gust expression at t = 0 without referencing glob_time in init_eqs.
        init_gate: Expr = sym.heaviside(-tstart_var) * sym.heaviside(tstop_var)
        init_wave: Expr = (
            wmag_var
            * (Const(1.0) - sym.cos((-tstart_var) * Const(2.0 * math.pi) / wgwidth_expr))
            / Const(2.0)
        )
        vw_init = v0_var + init_gate * init_wave
    else:
        # Mexican Hat wavelet centered at (tstop + tstart) / 2 with shape factor sigma.
        t_center: Expr = (tstop_var + tstart_var) / Const(2.0)
        dt: Expr = glob_time - t_center
        u2: Expr = (dt * dt) / (sigma_var * sigma_var)
        vw_expr = v0_var + (vmax_var - v0_var) * (Const(1.0) - u2) * sym.exp(-u2 / Const(2.0))

        # Evaluate the Mexican Hat expression at t = 0 without referencing glob_time in init_eqs.
        dt_init: Expr = Const(0.0) - t_center
        u2_init: Expr = (dt_init * dt_init) / (sigma_var * sigma_var)
        vw_init = v0_var + (vmax_var - v0_var) * (Const(1.0) - u2_init) * sym.exp(-u2_init / Const(2.0))

    vw: Var = c.algebraic('Vw', vw_expr, vw_init)
    return c.finish((vw,), 'OpenIPSL WindGenerator wind speed model')
