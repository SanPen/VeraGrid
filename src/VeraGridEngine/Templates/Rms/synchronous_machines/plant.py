# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Plant, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Composite power plant framework combining machine, exciter, governor and PSS.

In ``Electrical.Machines.PSSE.Plant``, the four sub-models
(``machine``, ``exciter``, ``governor``, ``pss``) are replaceable partial base
classes (``baseMachine``, ``BaseExciter``, ``BaseGovernor``, ``BasePSS``) with
unusable placeholder parameters on ``baseMachine`` (such as ``Xpd = Xl = 0.01``).
When any sub-template is omitted here, this builder substitutes the standard
concrete default (``GENROU`` with valid physical defaults, ``ConstantExcitation``
feed-through, ``ConstantPower`` feed-through, and ``DisabledPSS``) so the
assembled plant initializes and simulates out of the box while preserving every
``Plant`` interconnection.
"""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.disabled_pss import build_disabled_pss_template
from VeraGridEngine.Templates.Rms.synchronous_machines.genrou_exc_gov_rms_template import (
    get_genrou_rms_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _unwrap_block(template: RmsModelTemplate) -> Block:
    """Return the primary equation-owning block of a template.

    :param template: RMS template wrapping either a direct block or one child block.
    :return: Innermost equation block for port wiring.
    """
    if len(template.block.children) > 0:
        return template.block.children[0]
    else:
        return template.block


def _build_zero_block(vf: VarFactory, name: str) -> Block:
    """Build the constant-zero source used for unattached limiter inputs.

    :param vf: Shared symbolic variable factory.
    :param name: Unique block instance name.
    :return: Algebraic zero-output block.
    """
    block: Block = Block(name=name)
    zero_var: Var = vf.add_var(f"zero_{name}")
    block.algebraic_vars = list((zero_var,))
    block.algebraic_eqs = list((zero_var,))
    block.init_eqs[zero_var] = Const(0.0)
    block.out_vars = list((zero_var,))
    return block


def _build_constant_power_governor_block(vf: VarFactory, name: str) -> Block:
    """Build the ConstantPower feed-through governor (PMECH = PMECH0).

    :param vf: Shared symbolic variable factory.
    :param name: Unique block instance name.
    :return: Feed-through governor block with frozen equilibrium power.
    """
    block: Block = Block(name=name)
    speed_in: Var = vf.add_var(f"SPEED_{name}")
    pmech0_in: Var = vf.add_var(f"PMECH0_{name}")
    pmech_out: Var = vf.add_var(f"PMECH_{name}")
    pmech0_hold: Var = vf.add_var(f"PMECH0_hold_{name}")

    # Hold the initialized mechanical power constant during dynamic simulation.
    block.event_dict[pmech0_hold] = vf.add_const(value=None, name=pmech0_hold.name)
    block.algebraic_vars = list((pmech_out,))
    block.algebraic_eqs = list((pmech_out - pmech0_hold,))
    block.init_eqs[pmech0_hold] = pmech0_in
    block.in_vars = list((speed_in, pmech0_in))
    block.out_vars = list((pmech_out,))
    return block


def _build_constant_excitation_block(vf: VarFactory, name: str) -> Block:
    """Build the ConstantExcitation feed-through exciter (EFD = EFD0).

    :param vf: Shared symbolic variable factory.
    :param name: Unique block instance name.
    :return: Feed-through exciter block with frozen equilibrium field voltage.
    """
    block: Block = Block(name=name)
    ecomp_in: Var = vf.add_var(f"ECOMP_{name}")
    vothsg_in: Var = vf.add_var(f"VOTHSG_{name}")
    efd0_in: Var = vf.add_var(f"EFD0_{name}")
    xadifd_in: Var = vf.add_var(f"XADIFD_{name}")
    vuel_in: Var = vf.add_var(f"VUEL_{name}")
    voel_in: Var = vf.add_var(f"VOEL_{name}")
    efd_out: Var = vf.add_var(f"EFD_{name}")
    efd0_hold: Var = vf.add_var(f"EFD0_hold_{name}")

    # Hold the initialized field voltage constant during dynamic simulation.
    block.event_dict[efd0_hold] = vf.add_const(value=None, name=efd0_hold.name)
    block.algebraic_vars = list((efd_out,))
    block.algebraic_eqs = list((efd_out - efd0_hold,))
    block.init_eqs[efd0_hold] = efd0_in
    block.in_vars = list((ecomp_in, vothsg_in, efd0_in, xadifd_in, vuel_in, voel_in))
    block.out_vars = list((efd_out,))
    return block


def _connect_and_drop_input_seed(
    vf: VarFactory,
    target_block: Block,
    target_var: Var,
    source_var: Var,
) -> None:
    """Connect one child input port and remove its standalone initialization seed.

    :param vf: Shared symbolic variable factory.
    :param target_block: Block owning the input port.
    :param target_var: Input port variable to replace.
    :param source_var: Driving output variable whose initialization prevails.
    :return: None.
    """
    target_block.init_eqs.pop(target_var, None)
    vf.add_connection(target_var, source_var)


def build_plant_template(
    vf: VarFactory,
    name: str | None = None,
    machine: RmsModelTemplate | None = None,
    exciter: RmsModelTemplate | None = None,
    governor: RmsModelTemplate | None = None,
    pss: RmsModelTemplate | None = None,
) -> RmsModelTemplate:
    """Build the Plant composite generator framework.

    Wires a synchronous machine, excitation system, turbine governor and power
    system stabilizer according to ``Electrical.Machines.PSSE.Plant``,
    grounding ``VUEL`` and ``VOEL`` to zero.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param machine: Optional synchronous-machine template (defaults to GENROU).
    :param exciter: Optional exciter template (defaults to ConstantExcitation).
    :param governor: Optional governor template (defaults to ConstantPower).
    :param pss: Optional stabilizer template (defaults to DisabledPSS).
    :return: Network-attachable composite generator RMS template.
    :raises ValueError: Supplied sub-template has an unsupported port count.
    """
    label: str = "Plant" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    machine_tpl: RmsModelTemplate
    if machine is None:
        machine_tpl = get_genrou_rms_template(vfactory=vf, name=f"{label}_machine")
    else:
        machine_tpl = machine
    machine_block: Block = _unwrap_block(machine_tpl)

    zero_block: Block = _build_zero_block(vf=vf, name=f"{label}_zero")

    governor_block: Block
    if governor is None:
        governor_block = _build_constant_power_governor_block(vf=vf, name=f"{label}_governor")
    else:
        governor_block = _unwrap_block(governor)

    pss_block: Block
    if pss is None:
        pss_block = build_disabled_pss_template(vf=vf, name=f"{label}_pss").block
    else:
        pss_block = _unwrap_block(pss)

    exciter_block: Block
    if exciter is None:
        exciter_block = _build_constant_excitation_block(vf=vf, name=f"{label}_exciter")
    else:
        exciter_block = _unwrap_block(exciter)

    # Machine <-> governor connections (SPEED, PMECH0, PMECH).
    vf.add_connection(machine_block.in_vars[2], governor_block.out_vars[0])
    if len(governor_block.in_vars) >= 1:
        _connect_and_drop_input_seed(vf, governor_block, governor_block.in_vars[0], machine_block.out_vars[2])
    else:
        pass
    if len(governor_block.in_vars) >= 2:
        _connect_and_drop_input_seed(vf, governor_block, governor_block.in_vars[1], machine_block.out_vars[4])
    else:
        pass

    # Machine / governor -> PSS connections (V_S1 <- SPEED, V_S2 <- PMECH0).
    if len(pss_block.in_vars) >= 1:
        _connect_and_drop_input_seed(vf, pss_block, pss_block.in_vars[0], machine_block.out_vars[2])
    else:
        pass
    if len(pss_block.in_vars) >= 2:
        _connect_and_drop_input_seed(vf, pss_block, pss_block.in_vars[1], machine_block.out_vars[4])
    else:
        pass

    # Machine / PSS / zero -> exciter connections and EFD -> machine.
    vf.add_connection(machine_block.in_vars[3], exciter_block.out_vars[0])
    exciter_in_count: int = len(exciter_block.in_vars)
    if exciter_in_count == 6:
        # BaseExciter order: ECOMP, VOTHSG, EFD0, XADIFD, VUEL, VOEL.
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[0], machine_block.in_vars[0])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[1], pss_block.out_vars[0])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[2], machine_block.out_vars[3])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[3], machine_block.out_vars[3])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[4], zero_block.out_vars[0])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[5], zero_block.out_vars[0])
    elif exciter_in_count == 3:
        # VeraGrid EXST1 order: XadIfd, Vm, Vpss.
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[0], machine_block.out_vars[3])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[1], machine_block.in_vars[0])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[2], pss_block.out_vars[0])
    elif exciter_in_count == 7:
        # VeraGrid ESST3A order: XadIfd, Vm, Vd, Vq, Id, Iq, Vpss.
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[0], machine_block.out_vars[3])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[1], machine_block.in_vars[0])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[2], machine_block.out_vars[5])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[3], machine_block.out_vars[6])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[4], machine_block.out_vars[7])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[5], machine_block.out_vars[8])
        _connect_and_drop_input_seed(vf, exciter_block, exciter_block.in_vars[6], pss_block.out_vars[0])
    else:
        raise ValueError(f"Unsupported exciter input count {exciter_in_count} for Plant")

    template.block.children.append(machine_block)
    template.block.children.append(zero_block)
    template.block.children.append(governor_block)
    template.block.children.append(pss_block)
    template.block.children.append(exciter_block)
    template.block.external_mapping = dict()
    template.block.external_mapping[VarPowerFlowReferenceType.Vm] = machine_block.in_vars[0]
    template.block.external_mapping[VarPowerFlowReferenceType.Va] = machine_block.in_vars[1]
    template.block.external_mapping[VarPowerFlowReferenceType.P] = machine_block.out_vars[0]
    template.block.external_mapping[VarPowerFlowReferenceType.Q] = machine_block.out_vars[1]
    template.block.in_vars = list((machine_block.in_vars[0], machine_block.in_vars[1]))
    template.block.out_vars = list((machine_block.out_vars[0], machine_block.out_vars[1]))
    template.block.name = label
    template.comment = "OpenIPSL composite power plant framework"
    return template
