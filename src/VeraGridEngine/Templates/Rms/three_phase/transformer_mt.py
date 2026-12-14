# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Transformer_MT, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Hybrid positive-sequence/three-phase two-winding transformer model (Transformer_MT)."""
from __future__ import annotations

from enum import Enum
import math
import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.line_mt import (
    MonoTriModelType,
    build_monotri_block,
    compute_finite_impedance_matrices,
    compute_monotri_coefficients,
)
from VeraGridEngine.enumerations import DeviceType


class TransformerConnectionType(Enum):
    """Winding connection types for the hybrid positive-sequence/three-phase transformer."""

    YG_YG = 0
    D_D = 1
    Y_Y = 2
    D_YG = 3
    YG_D = 4
    D_Y = 5
    Y_D = 6
    Y_YG = 7
    YG_Y = 8


def _symmetric_circulant(diag: complex, off_diag: complex) -> np.ndarray:
    """Build a 3x3 symmetric circulant complex matrix.

    :param diag: Diagonal entry.
    :param off_diag: Off-diagonal entry.
    :return: 3x3 complex array.
    """
    return np.array(
        [
            [diag, off_diag, off_diag],
            [off_diag, diag, off_diag],
            [off_diag, off_diag, diag],
        ],
        dtype=np.complex128,
    )


def _circulant_3(c0: complex, c1: complex, c2: complex) -> np.ndarray:
    """Build a 3x3 circulant complex matrix with first row [c0, c1, c2].

    :param c0: First row, column 0 entry.
    :param c1: First row, column 1 entry.
    :param c2: First row, column 2 entry.
    :return: 3x3 complex array.
    """
    return np.array(
        [
            [c0, c1, c2],
            [c2, c0, c1],
            [c1, c2, c0],
        ],
        dtype=np.complex128,
    )


def _build_transformer_matrices(
    connection: TransformerConnectionType,
    x: float,
    r: float,
    tap: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, bool]:
    """Assemble PI-equivalent 3x3 admittance matrices for the selected winding connection.

    :param connection: Three-phase winding connection type.
    :param x: Leakage reactance in p.u.
    :param r: Winding copper resistance in p.u.
    :param tap: Nominal tap ratio (Vs/Vp) in p.u.
    :return: Tuple (y_ser, y_ser_2, y_sht_k, y_sht_m, has_phase_shift).
    """
    y_pu: complex = complex(r, -x) / (r * r + x * x)
    sqrt3: float = math.sqrt(3.0)
    zero_mat: np.ndarray = np.zeros((3, 3), dtype=np.complex128)

    if connection == TransformerConnectionType.YG_YG:
        y_ser: np.ndarray = (y_pu / tap) * np.eye(3, dtype=np.complex128)
        y_sht_k: np.ndarray = (y_pu * (1.0 / tap) * (1.0 / tap - 1.0)) * np.eye(3, dtype=np.complex128)
        y_sht_m: np.ndarray = (y_pu * (1.0 - 1.0 / tap)) * np.eye(3, dtype=np.complex128)
        return y_ser, y_ser, y_sht_k, y_sht_m, False
    elif connection == TransformerConnectionType.D_D or connection == TransformerConnectionType.Y_Y:
        s_ser: complex = (2.0 / (3.0 * tap)) * y_pu
        m_ser: complex = (-1.0 / (3.0 * tap)) * y_pu
        s_shk: complex = (2.0 * (1.0 - tap) / (3.0 * tap * tap)) * y_pu
        m_shk: complex = (-(1.0 - tap) / (3.0 * tap * tap)) * y_pu
        y_ser = _symmetric_circulant(s_ser, m_ser)
        y_sht_k = _symmetric_circulant(s_shk, m_shk)
        return y_ser, y_ser, y_sht_k, zero_mat, False
    elif connection == TransformerConnectionType.Y_YG:
        s_ser = (2.0 / (3.0 * tap)) * y_pu
        m_ser = (-1.0 / (3.0 * tap)) * y_pu
        s_shk = (2.0 * (1.0 - tap) / (3.0 * tap * tap)) * y_pu
        m_shk = (-(1.0 - tap) / (3.0 * tap * tap)) * y_pu
        s_shm: complex = ((3.0 * tap - 2.0) / (3.0 * tap)) * y_pu
        m_shm: complex = (1.0 / (3.0 * tap)) * y_pu
        y_ser = _symmetric_circulant(s_ser, m_ser)
        y_sht_k = _symmetric_circulant(s_shk, m_shk)
        y_sht_m = _symmetric_circulant(s_shm, m_shm)
        return y_ser, y_ser, y_sht_k, y_sht_m, False
    elif connection == TransformerConnectionType.YG_Y:
        s_ser = (2.0 / (3.0 * tap)) * y_pu
        m_ser = (-1.0 / (3.0 * tap)) * y_pu
        s_shk = ((3.0 - 2.0 * tap) / (3.0 * tap * tap)) * y_pu
        m_shk = (1.0 / (3.0 * tap)) * y_pu
        s_shm = (2.0 * (tap - 1.0) / (3.0 * tap)) * y_pu
        m_shm = (-(tap - 1.0) / (3.0 * tap)) * y_pu
        y_ser = _symmetric_circulant(s_ser, m_ser)
        y_sht_k = _symmetric_circulant(s_shk, m_shk)
        y_sht_m = _symmetric_circulant(s_shm, m_shm)
        return y_ser, y_ser, y_sht_k, y_sht_m, False
    elif connection == TransformerConnectionType.D_YG:
        s_ser = (1.0 / (tap * sqrt3)) * y_pu
        m_ser = -s_ser
        y_ser = _circulant_3(s_ser, 0.0 + 0.0j, m_ser)
        s_shk = (2.0 / (3.0 * tap * tap) - 1.0 / (tap * sqrt3)) * y_pu
        m_shk = (-1.0 / (3.0 * tap * tap)) * y_pu
        n_shk: complex = (1.0 / (sqrt3 * tap) - 1.0 / (3.0 * tap * tap)) * y_pu
        y_sht_k = _circulant_3(s_shk, m_shk, n_shk)
        s_shm = (1.0 - 1.0 / (tap * sqrt3)) * y_pu
        m_shm = (1.0 / (tap * sqrt3)) * y_pu
        y_sht_m = _circulant_3(s_shm, m_shm, 0.0 + 0.0j)
        return y_ser, y_ser.T, y_sht_k, y_sht_m, True
    elif connection == TransformerConnectionType.YG_D:
        s_ser = (1.0 / (tap * sqrt3)) * y_pu
        m_ser = -s_ser
        y_ser = _circulant_3(s_ser, m_ser, 0.0 + 0.0j)
        s_shk = ((1.0 / tap - 1.0 / sqrt3) / tap) * y_pu
        y_sht_k = _circulant_3(s_shk, s_ser, 0.0 + 0.0j)
        s_shm = (2.0 / 3.0 - 1.0 / (tap * sqrt3)) * y_pu
        m_shm = (-1.0 / 3.0) * y_pu
        n_shm: complex = (1.0 / (tap * sqrt3) - 1.0 / 3.0) * y_pu
        y_sht_m = _circulant_3(s_shm, m_shm, n_shm)
        return y_ser, y_ser.T, y_sht_k, y_sht_m, True
    elif connection == TransformerConnectionType.D_Y or connection == TransformerConnectionType.Y_D:
        s_ser = (1.0 / (tap * sqrt3)) * y_pu
        m_ser = -s_ser
        y_ser = _circulant_3(s_ser, m_ser, 0.0 + 0.0j)
        s_shk = ((2.0 - tap * sqrt3) / (3.0 * tap * tap)) * y_pu
        m_shk = ((tap * sqrt3 - 1.0) / (3.0 * tap * tap)) * y_pu
        n_shk = (-1.0 / (3.0 * tap * tap)) * y_pu
        y_sht_k = _circulant_3(s_shk, m_shk, n_shk)
        s_shm = ((2.0 * tap - sqrt3) / (3.0 * tap)) * y_pu
        m_shm = (-1.0 / 3.0) * y_pu
        n_shm = ((sqrt3 - tap) / (3.0 * tap)) * y_pu
        y_sht_m = _circulant_3(s_shm, m_shm, n_shm)
        return y_ser, y_ser.T, y_sht_k, y_sht_m, True
    else:
        raise ValueError("Unsupported TransformerConnectionType")


def build_transformer_mt_template(
    vf: VarFactory,
    name: str | None = None,
    connection: TransformerConnectionType = TransformerConnectionType.YG_YG,
    model_type: MonoTriModelType = MonoTriModelType.INFINITE_IMPEDANCE,
    tap: float = 1.0,
    x: float = 0.001,
    r: float = 0.1,
    g_0: float = 0.0,
    b_0: float = 0.0,
    g_1: float = 0.0,
    b_1: float = 0.0,
    g_2: float = 0.0,
    b_2: float = 0.0,
) -> RmsModelTemplate:
    """Build the hybrid positive-sequence/three-phase two-winding transformer template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param connection: Primary-secondary three-phase winding connection type.
    :param model_type: Infinite or finite Norton equivalent admittance model.
    :param tap: Nominal tap ratio (Vs/Vp) in p.u.
    :param x: Leakage reactance in p.u.
    :param r: Winding copper resistance in p.u.
    :param g_0: Zero-sequence Norton equivalent conductance in p.u.
    :param b_0: Zero-sequence Norton equivalent susceptance in p.u.
    :param g_1: Positive-sequence Norton equivalent conductance in p.u.
    :param b_1: Positive-sequence Norton equivalent susceptance in p.u.
    :param g_2: Negative-sequence Norton equivalent conductance in p.u.
    :param b_2: Negative-sequence Norton equivalent susceptance in p.u.
    :return: Configured RmsModelTemplate for Transformer_MT.
    :raises ValueError: If parameters are nonfinite, tap/impedance is zero, or matrix inversion fails.
    """
    numeric_params: tuple[float, ...] = (tap, x, r, g_0, b_0, g_1, b_1, g_2, b_2)
    if not all(math.isfinite(val) for val in numeric_params):
        raise ValueError("Transformer_MT parameters must be finite")
    elif tap == 0.0 or (r * r + x * x) == 0.0:
        raise ValueError("Transformer_MT tap and impedance magnitude must be nonzero")
    else:
        pass

    y_ser, y_ser_2, y_sht_k, y_sht_m, has_phase_shift = _build_transformer_matrices(
        connection=connection,
        x=x,
        r=r,
        tap=tap,
    )

    # Connections with phase displacement do not have a finite-impedance Norton form in the source model
    if model_type == MonoTriModelType.FINITE_IMPEDANCE and not has_phase_shift:
        y_ser_eff, y_sht_m_eff = compute_finite_impedance_matrices(
            y_ser=y_ser,
            y_sht_k=y_sht_k,
            y_sht_m=y_sht_m,
            g_0=g_0,
            b_0=b_0,
            g_1=g_1,
            b_1=b_1,
            g_2=g_2,
            b_2=b_2,
            transpose_norton=True,
        )
        y_ser_2_eff: np.ndarray = y_ser_eff
    else:
        y_ser_eff = y_ser
        y_ser_2_eff = y_ser_2
        y_sht_m_eff = y_sht_m

    coefficients: tuple[float, ...] = compute_monotri_coefficients(
        y_ser=y_ser_eff,
        y_sht_k=y_sht_k,
        y_sht_m=y_sht_m_eff,
        y_ser_2=y_ser_2_eff,
    )

    template_name: str = "Transformer_MT" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=template_name)
    template.tpe = DeviceType.Transformer2WDevice
    template.block = build_monotri_block(vf=vf, template_name=template_name, coefficients=coefficients)
    template.comment = "Hybrid positive-sequence/three-phase transformer (OpenIPSL Transformer_MT)"
    return template
