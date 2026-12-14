# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Transformer_MT hybrid positive-sequence/three-phase transformer."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.line_mt import MonoTriModelType
from VeraGridEngine.Templates.Rms.three_phase.transformer_mt import (
    TransformerConnectionType,
    build_transformer_mt_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize("connection", list(TransformerConnectionType))
def test_transformer_mt_all_connections_equilibrium(connection: TransformerConnectionType) -> None:
    """Every winding connection builds and initializes with zero algebraic residuals.

    :param connection: Winding connection type under test.
    :return: None.
    """
    template: RmsModelTemplate = build_transformer_mt_template(
        VarFactory(),
        connection=connection,
        tap=1.05,
        x=0.08,
        r=0.01,
    )
    assert template.tpe == DeviceType.Transformer2WDevice
    block: Block = template.block
    assert len(block.in_vars) == 8
    assert len(block.out_vars) == 8
    assert len(block.algebraic_vars) == 8
    assert len(block.parameters) == 32

    values: dict[int, float] = initialized_values(block)
    residuals: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


@pytest.mark.parametrize(
    "connection",
    (
        TransformerConnectionType.YG_YG,
        TransformerConnectionType.D_YG,
    ),
)
def test_transformer_mt_finite_impedance_equilibrium(connection: TransformerConnectionType) -> None:
    """Finite-impedance mode initializes cleanly (and phase-shift connections ignore it).

    :param connection: Winding connection type under test.
    :return: None.
    """
    template: RmsModelTemplate = build_transformer_mt_template(
        VarFactory(),
        connection=connection,
        model_type=MonoTriModelType.FINITE_IMPEDANCE,
        tap=1.0,
        x=0.05,
        r=0.01,
        g_0=0.5,
        b_0=-2.0,
        g_1=0.2,
        b_1=-5.0,
        g_2=0.3,
        b_2=-4.0,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    residuals: np.ndarray = np.asarray([eq.eval_uid(values) for eq in block.algebraic_eqs], dtype=float)
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


@pytest.mark.parametrize(
    "connection",
    (
        TransformerConnectionType.D_D,
        TransformerConnectionType.Y_Y,
        TransformerConnectionType.Y_YG,
        TransformerConnectionType.YG_Y,
    ),
)
def test_transformer_mt_singular_finite_impedance_raises(connection: TransformerConnectionType) -> None:
    """Connections with singular zero-sequence series matrix raise ValueError in finite mode.

    :param connection: Winding connection type under test.
    :return: None.
    """
    with pytest.raises(ValueError, match="Singular matrix"):
        build_transformer_mt_template(
            VarFactory(),
            connection=connection,
            model_type=MonoTriModelType.FINITE_IMPEDANCE,
            tap=1.0,
            x=0.05,
            r=0.01,
            g_0=0.5,
            b_0=-2.0,
            g_1=0.2,
            b_1=-5.0,
            g_2=0.3,
            b_2=-4.0,
        )


def test_transformer_mt_yg_yg_tap_and_admittance() -> None:
    """Yg-Yg transformer reproduces exact off-nominal tap PI-equivalent currents.

    :return: None.
    """
    r: float = 0.02
    x: float = 0.1
    tap: float = 1.1
    template: RmsModelTemplate = build_transformer_mt_template(
        VarFactory(),
        connection=TransformerConnectionType.YG_YG,
        tap=tap,
        x=x,
        r=r,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    y_pu: complex = complex(r, -x) / (r * r + x * x)

    # At Vp = 1.0 and Va = 1.0, Ip = (Y_ser + Y_shk - Y_ser) * 1 = Y_shk = y * (1/tap) * (1/tap - 1).
    expected_ip: complex = y_pu * (1.0 / tap) * (1.0 / tap - 1.0)
    expected_ia: complex = y_pu * (1.0 - 1.0 / tap)
    assert values[block.out_vars[0].uid] == pytest.approx(expected_ip.real, abs=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(expected_ip.imag, abs=1e-12)
    assert values[block.out_vars[2].uid] == pytest.approx(expected_ia.real, abs=1e-12)
    assert values[block.out_vars[3].uid] == pytest.approx(expected_ia.imag, abs=1e-12)


def test_transformer_mt_d_yg_phase_shift_equilibrium() -> None:
    """D-Yg transformer with tap=1 and matched 30-degree phase shift has zero current.

    :return: None.
    """
    template: RmsModelTemplate = build_transformer_mt_template(
        VarFactory(),
        connection=TransformerConnectionType.D_YG,
        tap=1.0,
        x=0.1,
        r=0.01,
    )
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    # Shift secondary abc voltages by +30 degrees relative to Vp = 1∠0° to match D-Yg clock.
    shift_deg: float = 30.0
    bindings: dict[int, float] = dict(values)
    for idx, angle_deg in enumerate((shift_deg, shift_deg - 120.0, shift_deg + 120.0)):
        angle_rad: float = math.radians(angle_deg)
        bindings[block.in_vars[2 + 2 * idx].uid] = math.cos(angle_rad)
        bindings[block.in_vars[3 + 2 * idx].uid] = math.sin(angle_rad)

    currents: np.ndarray = np.asarray([-eq.right.eval_uid(bindings) * (-1.0) for eq in block.algebraic_eqs])
    np.testing.assert_allclose(currents, 0.0, atol=1e-12)
