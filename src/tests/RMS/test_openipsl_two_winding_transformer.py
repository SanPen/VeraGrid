# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL PSAT TwoWindingTransformer RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.two_winding_transformer import (
    build_two_winding_transformer_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType


def _eval_block_with_inputs(
    block: Block,
    vmf: float,
    vaf: float,
    vmt: float,
    vat: float,
) -> dict[int, float]:
    """Initialize all algebraic variables of the transformer block for given terminal voltages.

    :param block: Symbolic DAE block of the transformer.
    :param vmf: Sending-end voltage magnitude in p.u.
    :param vaf: Sending-end voltage angle in rad.
    :param vmt: Receiving-end voltage magnitude in p.u.
    :param vat: Receiving-end voltage angle in rad.
    :return: Dictionary mapping variable UIDs to evaluated values.
    """
    values: dict[int, float] = dict()
    for var, const in block.parameters.items():
        values[var.uid] = const.eval_uid(values)

    values[block.in_vars[0].uid] = vmf
    values[block.in_vars[1].uid] = vaf
    values[block.in_vars[2].uid] = vmt
    values[block.in_vars[3].uid] = vat

    for iteration in range(len(block.init_eqs) + 1):
        for var, expr in block.init_eqs.items():
            if var.uid not in values and all(item.uid in values for item in expr.get_vars()):
                values[var.uid] = expr.eval_uid(values)
            else:
                pass

    return values


def test_two_winding_transformer_defaults_and_equilibrium() -> None:
    """Default template builds and has zero algebraic residuals at initialization.

    :return: None.
    """
    templ = build_two_winding_transformer_template(VarFactory())
    assert templ.tpe == DeviceType.Transformer2WDevice
    block: Block = templ.block
    assert len(block.state_eqs) == 0

    values: dict[int, float] = _eval_block_with_inputs(block, 1.0, 0.05, 0.98, 0.0)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_two_winding_transformer_power_flow_consistency() -> None:
    """Terminal powers match analytical complex admittance calculation with base conversion and tap.

    :return: None.
    """
    s_b: float = 100e6
    v_b: float = 110e3
    sn: float = 50e6
    vn: float = 115e3
    r_t: float = 0.01
    x_t: float = 0.12
    m: float = 1.05

    templ = build_two_winding_transformer_template(
        VarFactory(),
        S_b=s_b,
        V_b=v_b,
        Sn=sn,
        Vn=vn,
        rT=r_t,
        xT=x_t,
        m=m,
    )
    block: Block = templ.block

    vmf: float = 1.02
    vaf: float = 0.10
    vmt: float = 0.99
    vat: float = -0.02

    values: dict[int, float] = _eval_block_with_inputs(block, vmf, vaf, vmt, vat)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)

    # Hand-derived complex power flow in p.u.
    z_base_ratio: float = ((vn ** 2) / sn) / ((v_b ** 2) / s_b)
    z: complex = complex(r_t, x_t) * z_base_ratio
    y: complex = 1.0 / z
    vp: complex = vmf * np.exp(1j * vaf)
    vn_c: complex = vmt * np.exp(1j * vat)
    ip: complex = y * (vp / (m ** 2) - vn_c / m)
    in_c: complex = y * (vn_c - vp / m)
    sp: complex = vp * np.conj(ip)
    sn_power: complex = vn_c * np.conj(in_c)

    pf_val: float = values[block.out_vars[0].uid]
    qf_val: float = values[block.out_vars[1].uid]
    pt_val: float = values[block.out_vars[2].uid]
    qt_val: float = values[block.out_vars[3].uid]

    assert pf_val == pytest.approx(sp.real, rel=1e-10, abs=1e-12)
    assert qf_val == pytest.approx(sp.imag, rel=1e-10, abs=1e-12)
    assert pt_val == pytest.approx(sn_power.real, rel=1e-10, abs=1e-12)
    assert qt_val == pytest.approx(sn_power.imag, rel=1e-10, abs=1e-12)
