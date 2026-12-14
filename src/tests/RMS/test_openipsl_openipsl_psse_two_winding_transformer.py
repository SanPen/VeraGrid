# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for OpenIPSL.Electrical.Branches.PSSE.TwoWindingTransformer RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.openipsl_psse_two_winding_transformer import (
    build_two_winding_transformer_pi_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _parameter_bindings(block: Block) -> dict[int, float]:
    """Evaluate parameter constants into a UID-indexed binding dictionary.

    :param block: Transformer symbolic block.
    :return: Dictionary mapping parameter UIDs to float values.
    """
    bindings: dict[int, float] = dict()
    variable: Var
    for variable, expr in block.parameters.items():
        bindings[variable.uid] = float(expr.eval_uid(bindings))
    return bindings


def test_default_build_and_ideal_equilibrium() -> None:
    """Default parameters build the zero-impedance transformer at equilibrium."""
    vf: VarFactory = VarFactory()
    template: RmsModelTemplate = build_two_winding_transformer_pi_template(vf)
    assert template.tpe == DeviceType.Transformer2WDevice

    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.state_eqs) == 0
    assert len(block.algebraic_vars) == 4
    assert len(block.algebraic_eqs) == 4
    assert set(block.external_mapping.keys()) == {
        VarPowerFlowReferenceType.Vmf,
        VarPowerFlowReferenceType.Vaf,
        VarPowerFlowReferenceType.Vmt,
        VarPowerFlowReferenceType.Vat,
        VarPowerFlowReferenceType.Pf,
        VarPowerFlowReferenceType.Qf,
        VarPowerFlowReferenceType.Pt,
        VarPowerFlowReferenceType.Qt,
    }

    bindings: dict[int, float] = _parameter_bindings(block)
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vat].uid] = 0.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Pf].uid] = 0.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Qf].uid] = 0.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Pt].uid] = 0.0
    bindings[block.external_mapping[VarPowerFlowReferenceType.Qt].uid] = 0.0

    residuals: list[float] = [eq.eval_uid(bindings) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


@pytest.mark.parametrize(
    "cz,cw,s_b,s_n,vnom1,vb1,vnom2,vb2,t1,t2,ang1",
    [
        (1, 1, 100e6, 100e6, 0.0, 300e3, 0.0, 300e3, 1.05, 0.98, 0.12),
        (2, 2, 100e6, 250e6, 0.0, 230e3, 0.0, 115e3, 235e3, 112e3, -0.25),
        (3, 3, 100e6, 150e6, 220e3, 230e3, 0.0, 115e3, 1.02, 1.01, 0.5235987755982988),
    ],
)
def test_matches_openipsl_complex_equations(
    cz: int,
    cw: int,
    s_b: float,
    s_n: float,
    vnom1: float,
    vb1: float,
    vnom2: float,
    vb2: float,
    t1: float,
    t2: float,
    ang1: float,
) -> None:
    """Algebraic equations match OpenIPSL complex terminal equations across CZ/CW."""
    r_spec: float = 0.012
    x_spec: float = 0.085
    g_mag: float = 0.002
    b_mag: float = -0.015

    vf: VarFactory = VarFactory()
    block: Block = build_two_winding_transformer_pi_template(
        vf=vf,
        S_b=s_b,
        CZ=cz,
        R=r_spec,
        X=x_spec,
        G=g_mag,
        B=b_mag,
        CW=cw,
        t1=t1,
        VNOM1=vnom1,
        VB1=vb1,
        t2=t2,
        VNOM2=vnom2,
        VB2=vb2,
        ANG1=ang1,
        S_n=s_n,
    ).block

    vmf: float = 1.04
    vaf: float = 0.18
    vmt: float = 0.97
    vat: float = -0.09

    # Direct evaluation of the OpenIPSL Modelica equations in complex arithmetic.
    r_eff: float = r_spec if cz == 1 else r_spec * s_b / s_n
    x_eff: float = x_spec if cz == 1 else x_spec * s_b / s_n
    vnom1_int: float = vb1 if vnom1 == 0.0 else vnom1
    vnom2_int: float = vb2 if vnom2 == 0.0 else vnom2
    if cw == 1:
        t1_eff: float = t1
        t2_eff: float = t2
    elif cw == 3:
        t1_eff = t1 * (vnom1_int / vb1)
        t2_eff = t2 * (vnom2_int / vb2)
    else:
        t1_eff = t1 / vb1
        t2_eff = t2 / vb2

    t_complex: complex = (t1_eff / t2_eff) * complex(np.cos(ang1), np.sin(ang1))
    ym_complex: complex = complex(g_mag, b_mag)
    xeq_complex: complex = complex(r_eff * (t2_eff ** 2), x_eff * (t2_eff ** 2))

    ei: complex = vmf * complex(np.cos(vaf), np.sin(vaf))
    ej: complex = vmt * complex(np.cos(vat), np.sin(vat))
    ij: complex = (ej - ei / t_complex) / xeq_complex
    ii: complex = ei * ym_complex - ij / np.conj(t_complex)

    sf_expected: complex = ei * np.conj(ii)
    st_expected: complex = ej * np.conj(ij)

    bindings: dict[int, float] = _parameter_bindings(block)
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vmf].uid] = vmf
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vaf].uid] = vaf
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vmt].uid] = vmt
    bindings[block.external_mapping[VarPowerFlowReferenceType.Vat].uid] = vat
    bindings[block.external_mapping[VarPowerFlowReferenceType.Pf].uid] = float(sf_expected.real)
    bindings[block.external_mapping[VarPowerFlowReferenceType.Qf].uid] = float(sf_expected.imag)
    bindings[block.external_mapping[VarPowerFlowReferenceType.Pt].uid] = float(st_expected.real)
    bindings[block.external_mapping[VarPowerFlowReferenceType.Qt].uid] = float(st_expected.imag)

    residuals: list[float] = [eq.eval_uid(bindings) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)
