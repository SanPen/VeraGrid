# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL CurrentLimiter (DIgSILENT), copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""d- and q-axis current limiter for PV plants."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import pickup_dropoff
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_current_limiter_template(
    vf: VarFactory,
    name: str | None = None,
    max_abs_cur: float = 1.0,
    max_iq: float = 1.0,
    deadband: float = 0.1,
    i_eeg: bool = False,
) -> RmsModelTemplate:
    """Build the PV d- and q-axis current limiter.

    Switches between normal-operation current limits (q-axis bounded by
    ``min(maxIq, sqrt(maxAbsCur^2 - iqin^2))`` and d-axis bounded by
    ``maxAbsCur``) and FRT-operation limits (q-axis bounded by ``maxAbsCur``
    and d-axis bounded by ``maxAbsCur - |duac|``) via a ``Picdro`` relay.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param max_abs_cur: Maximum allowable absolute current in per unit.
    :param max_iq: Maximum reactive current in normal operation in per unit.
    :param deadband: Voltage deviation deadband in per unit.
    :param i_eeg: Characteristic selection (True for Tdrop=0, False for Tdrop=0.5 s).
    :return: Three-input (idin, iqin, duac), two-output (idout, iqout) template.
    :raises ValueError: Nonfinite or negative current limits or deadband.
    """
    values: tuple[float, ...] = (max_abs_cur, max_iq, deadband)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("CurrentLimiter parameters must be finite")
    elif max_abs_cur < 0.0 or max_iq < 0.0 or deadband < 0.0:
        raise ValueError("CurrentLimiter limits and deadband must be nonnegative")
    else:
        pass

    instance_name: str = "CurrentLimiter" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    max_abs_cur_var: Var = c.parameter("maxAbsCur", max_abs_cur)
    max_iq_var: Var = c.parameter("maxIq", max_iq)
    deadband_var: Var = c.parameter("Deadband", deadband)
    t_drop: float = 0.0 if i_eeg else 0.5
    t_drop_var: Var = c.parameter("Tdrop", t_drop)

    # Open inputs: d/q current references and AC voltage deviation duac.
    idin: Var = c.input("idin", Const(0.0))
    iqin: Var = c.input("iqin", Const(0.0))
    duac: Var = c.input("duac", Const(0.0))

    # FRT pickup/dropoff detection: DeadZone(duac) -> |.| >= Deadband -> Picdro(Tpick=0).
    dead_zone: Expr = sym.max(duac - deadband_var, Const(0.0)) + sym.min(
        duac + deadband_var, Const(0.0)
    )
    trip_var: Var = vf.add_var(name=f"picdro_trip_{instance_name}")
    picked_up: Var = vf.add_var(name=f"picdro_pickup_{instance_name}")
    c.block.mode_dict[picked_up] = Const(0.0)
    c.block.mode_dict[trip_var] = Const(0.0)
    # Match the source's cascaded pickup and dropoff timers.
    c.block.procedural_logic.append(pickup_dropoff(
        picked_up, sym.abs(dead_zone) >= deadband_var, Const(1e-8), Const(0.0)))
    c.block.procedural_logic.append(pickup_dropoff(
        trip_var, picked_up, Const(0.0), t_drop_var + Const(1e-8)))

    # Normal-operation limits: d-axis limited by maxAbsCur; q-axis limited by min(maxIq, sqrt(maxAbsCur^2 - iqin^2)).
    id_normal: Expr = sym.hard_sat(idin, -max_abs_cur_var, max_abs_cur_var)
    pyth_q: Expr = sym.sqrt(sym.max(max_abs_cur_var * max_abs_cur_var - iqin * iqin, Const(0.0)))
    pyth_q_lim: Expr = sym.hard_sat(pyth_q, Const(0.0), max_abs_cur_var)
    q_lim_norm: Expr = sym.min(max_iq_var, pyth_q_lim)
    iq_normal: Expr = sym.hard_sat(iqin, -q_lim_norm, q_lim_norm)

    # FRT-operation limits: q-axis limited by maxAbsCur; d-axis limited by maxAbsCur - |duac|.
    iq_frt: Expr = sym.hard_sat(iqin, -max_abs_cur_var, max_abs_cur_var)
    d_lim_frt: Expr = sym.max(max_abs_cur_var - sym.abs(duac), Const(0.0))
    id_frt: Expr = sym.hard_sat(idin, -d_lim_frt, d_lim_frt)

    # Switch between FRT and normal operation based on Picdro trip state.
    idout_expr: Expr = trip_var * id_frt + (Const(1.0) - trip_var) * id_normal
    iqout_expr: Expr = trip_var * iq_frt + (Const(1.0) - trip_var) * iq_normal

    idout: Var = c.algebraic("idout", idout_expr, id_normal)
    iqout: Var = c.algebraic("iqout", iqout_expr, iq_normal)

    return c.finish((idout, iqout), "DIgSILENT PV d/q current limiter")
