# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""The RMS transformer sees the same tap-dependent series impedance as the power flow."""
from __future__ import annotations

from typing import Dict

import numpy as np
import pytest

import VeraGridEngine.Devices as dev
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Devices.Branches.tap_changer import TapChanger
from VeraGridEngine.Devices.Dynamic.static_parameter_mapping_unified import assign_static_api_object_mapping_for_device
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, TapChangerTypes
from VeraGridEngine.Templates.Rms.transformers.transformer_rms_template import get_transformer2w_rms
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var


@pytest.mark.parametrize("position", range(5))
def test_rms_series_admittance_follows_the_tap_impedance_correction(position: int) -> None:
    grid: dev.MultiCircuit = dev.MultiCircuit()
    hv: dev.Bus = grid.add_bus(dev.Bus(name="HV", Vnom=400.0, is_slack=True))
    lv: dev.Bus = grid.add_bus(dev.Bus(name="LV", Vnom=33.0))
    transformer: dev.Transformer2W = grid.add_transformer2w(dev.Transformer2W(bus_from=hv, bus_to=lv, r=0.001, x=0.1))
    transformer.tap_changer = TapChanger(total_positions=5, neutral_position=2, dV=0.01,
                                         tc_type=TapChangerTypes.VoltageRegulation)
    assert transformer.tap_changer.set_impedance_correction_values(
        correction_real=np.array([1.2, 1.1, 1.0, 1.05, 1.3]),
        correction_imag=np.array([1.17, 1.08, 1.0, 1.04, 1.25]))
    transformer.tap_changer.tap_position = position

    compiled = compile_numerical_circuit_at(grid).passive_branch_data
    expected: complex = 1.0 / complex(compiled.R[0], compiled.X[0])

    model: Block = get_transformer2w_rms(grid.var_factory).block
    mapped: Dict[Var, Const] = dict()
    assign_static_api_object_mapping_for_device(grid=grid, device=transformer, mdl=model, problem_mapping=mapped)
    physical: Block = next(block for block in model.get_all_blocks()
                           if ParamPowerFlowReferenceType.g in block.api_obj_mapping)
    g: float = mapped[physical.api_obj_mapping[ParamPowerFlowReferenceType.g]].value
    b: float = mapped[physical.api_obj_mapping[ParamPowerFlowReferenceType.b]].value

    assert complex(g, b) == pytest.approx(expected, rel=1.0e-12)
