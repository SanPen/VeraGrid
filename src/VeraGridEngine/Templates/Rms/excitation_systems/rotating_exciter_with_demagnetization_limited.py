# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL RotatingExciterWithDemagnetizationLimited, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""RotatingExciterWithDemagnetizationLimited model."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_base import (
    build_rotating_exciter_core,
)


def build_rotating_exciter_with_demagnetization_limited_template(
    vf: VarFactory,
    name: str | None = None,
    T_E: float = 0.8,
    K_E: float = 1.0,
    E_1: float = 5.25,
    E_2: float = 7.0,
    S_EE_1: float = 0.03,
    S_EE_2: float = 0.1,
    Efd0: float = 1.0,
    K_D: float = 0.48,
) -> RmsModelTemplate:
    """Build the RotatingExciterWithDemagnetizationLimited template.

    Extends ``RotatingExciterWithDemagnetization`` with a non-windup lower
    integrator limit at zero (``outMin = 0``, ``outMax = inf``).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T_E: Exciter time constant in seconds.
    :param K_E: Exciter field gain.
    :param E_1: Exciter saturation point 1.
    :param E_2: Exciter saturation point 2.
    :param S_EE_1: Saturation at E_1.
    :param S_EE_2: Saturation at E_2.
    :param Efd0: Initial exciter output voltage (nonnegative).
    :param K_D: Exciter demagnetizing factor.
    :return: Two-input (I_C, XADIFD), two-output (EFD, V_FE) limited rotating exciter template.
    """
    label: str = "RotatingExciterWithDemagnetizationLimited" if name is None else name
    return build_rotating_exciter_core(
        vf=vf,
        label=label,
        T_E=T_E,
        K_E=K_E,
        E_1=E_1,
        E_2=E_2,
        S_EE_1=S_EE_1,
        S_EE_2=S_EE_2,
        Efd0=Efd0,
        limited=True,
        with_demagnetization=True,
        K_D=K_D,
        description="Base model for a rotating exciter system with demagnetization effect and limited output",
    )
