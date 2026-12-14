# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""REGFMA1 grid-forming converter with selectable current limiter."""
from __future__ import annotations

from enum import Enum

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_pq_lims import build_regfma1_pq_lims_template, connect_regfma1_fault_limiter
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gf_mw_fcl import FaultCurrentLimitMode


class Regfma1CurrentLimiter(Enum):
    """Select one of the source's built-in replaceable current limiters."""

    NO_LIMIT = 0
    CLAMP = 1
    VIRTUAL_RESISTOR = 2


def build_regfma1_regfma1_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_a: float = .001, X_d: float = .2, P_0: float = 40e6, Q_0: float = 5.416582e6,
        v_0: float = 1., f0: float = 50., mp: float = .01, Tr: float = .1,
        qTr: float = .01, Tvf: float | None = None, EMax: float = 1.15, EMin: float = 0.,
        kpv: float = .01, kiv: float = 5.86, mq: float = .01,
        Pmax: float = .9, Pmin: float = 0., kppmax: float = .01, kipmax: float = .1,
        Qmax: float = .44, Qmin: float = -.44, kpqmax: float = 1., kiqmax: float = 20.,
        QVFlag_val_k: bool = True, VFlag_val_k: bool = True, Imax: float = 2.,
        limiter: Regfma1CurrentLimiter = Regfma1CurrentLimiter.CLAMP,
) -> RmsModelTemplate:
    """Build the REGFMA1 converter with a selected built-in current limiter.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System power base in VA.
    :param M_b: Source rating in VA.
    :param R_a: Machine-base source resistance.
    :param X_d: Machine-base source reactance.
    :param P_0: Initial active-power constant in watts.
    :param Q_0: Initial reactive-power constant in vars.
    :param v_0: Initial terminal voltage magnitude.
    :param f0: Synchronous frequency in hertz.
    :param mp: Active-power frequency droop.
    :param Tr: Active-power measurement time constant.
    :param qTr: Reactive-power measurement time constant.
    :param Tvf: Voltage measurement time constant, or qTr when omitted.
    :param EMax: Upper internal-voltage command.
    :param EMin: Lower internal-voltage command.
    :param kpv: Voltage proportional gain.
    :param kiv: Voltage integral gain.
    :param mq: Reactive-power voltage droop.
    :param Pmax: Upper active-power limit.
    :param Pmin: Lower active-power limit.
    :param kppmax: Active overload proportional gain.
    :param kipmax: Active overload integral gain.
    :param Qmax: Upper reactive-power limit.
    :param Qmin: Lower reactive-power limit.
    :param kpqmax: Reactive overload proportional gain.
    :param kiqmax: Reactive overload integral gain.
    :param QVFlag_val_k: Select the source Q reference mode.
    :param VFlag_val_k: Select the source voltage-control mode.
    :param Imax: Machine-base fault current limit.
    :param limiter: Built-in current-limiter realization.
    :return: Network-connected REGFMA1 converter.
    :raises ValueError: Invalid limiter selection.
    """
    if not isinstance(limiter, Regfma1CurrentLimiter):
        raise ValueError('REGFMA1 current limiter selection is invalid')
    else:
        pass
    label: str = 'REGFMA1' if name is None else name
    template: RmsModelTemplate = build_regfma1_pq_lims_template(
        vf, label, S_b, M_b, R_a, X_d, P_0, Q_0, v_0, f0, mp, Tr, qTr, Tvf,
        EMax, EMin, kpv, kiv, mq, Pmax, Pmin, kppmax, kipmax,
        Qmax, Qmin, kpqmax, kiqmax, QVFlag_val_k, VFlag_val_k)
    if limiter is Regfma1CurrentLimiter.CLAMP:
        connect_regfma1_fault_limiter(template, vf, R_a, X_d, Imax, FaultCurrentLimitMode.CLAMP)
    elif limiter is Regfma1CurrentLimiter.VIRTUAL_RESISTOR:
        connect_regfma1_fault_limiter(template, vf, R_a, X_d, Imax, FaultCurrentLimitMode.VIRTUAL_RESISTOR)
    else:
        pass
    template.comment = 'OpenIPSL REGFMA1 grid-forming converter'
    return template
