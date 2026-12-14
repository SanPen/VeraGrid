# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Timed pickup and dropoff protection signal."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.procedural_logic import pickup_dropoff
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


def build_picdro_template(vf: VarFactory, name: str | None = None,
                          tpick: float = 0., tdrop: float = 0.) -> RmsModelTemplate:
    """Build the two-stage pickup and dropoff protection element.

    The dropoff timer starts when the delayed pickup signal falls, and it
    continues until a fresh pickup completes. The source adds a 10 ns offset
    to each specified delay.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param tpick: Required duration of a true condition in seconds.
    :param tdrop: Required duration of a false pickup signal in seconds.
    :return: One-input timed protection template.
    :raises ValueError: Delays are nonfinite or negative.
    """
    if not math.isfinite(tpick) or not math.isfinite(tdrop) or min(tpick, tdrop) < 0.:
        raise ValueError('Picdro delays must be finite and nonnegative')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'Picdro' if name is None else name)
    condition: Var = control.input('Condition', Const(0.))
    pickup_delay: Var = control.parameter('PickupDelay', tpick)
    drop_delay: Var = control.parameter('DropDelay', tdrop)
    picked_up: Var = vf.add_var('PickedUp_' + control.name)
    tripped: Var = vf.add_var('Trip_' + control.name)
    control.block.mode_dict[picked_up] = Const(0.)
    control.block.mode_dict[tripped] = Const(0.)
    # Separate timers preserve the source's delayed pickup as the dropoff input.
    control.block.procedural_logic.append(pickup_dropoff(
        picked_up, condition, pickup_delay + Const(1e-8), Const(0.)))
    control.block.procedural_logic.append(pickup_dropoff(
        tripped, picked_up, Const(0.), drop_delay + Const(1e-8)))
    output: Var = control.algebraic('TripOutput', tripped, Const(0.))
    return control.finish((output,), 'OpenIPSL timed pickup and dropoff protection')
