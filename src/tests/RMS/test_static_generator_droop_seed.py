"""RMS uses the solved static-generator Q-V droop operating point."""

from types import SimpleNamespace

import numpy as np

from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import StaticGeneratorControlMode, ParamPowerFlowReferenceType


def test_static_generator_droop_seed_uses_solved_voltage():
    grid = MultiCircuit(Sbase=100.0)
    bus = grid.add_bus(Bus())
    device = StaticGenerator(P=10.0, Q=0.0, Snom=100.0,
                             control_mode=StaticGeneratorControlMode.QVDroop,
                             vset=1.0, droop=4.0)
    grid.add_static_generator(bus=bus, api_obj=device)
    problem = object.__new__(RmsProblemTemplate)
    problem.grid = grid
    problem.t_idx = None
    problem.scn_idx = 0
    problem.power_flow_results = SimpleNamespace(voltage=np.array([0.98 + 0j]))

    injection = problem.get_static_generator_injection_data(device, {bus: 0})

    assert injection.real == 0.1
    assert np.isclose(injection.imag, 0.5)


def test_unresolved_generator_shell_uses_solved_power_flow_allocation() -> None:
    problem = object.__new__(RmsProblemDae)
    problem._static_parameters_values_mapping = {}
    root = Block()
    shell = Block()
    shell.name = "DGS unresolved ElmSym fixed injection RMS shell"
    active = Var("Pl0")
    reactive = Var("Ql0")
    shell.event_dict[active] = Const(None)
    shell.event_dict[reactive] = Const(None)
    shell.api_obj_mapping[ParamPowerFlowReferenceType.generator_p_pu] = active
    shell.api_obj_mapping[ParamPowerFlowReferenceType.generator_q_pu] = reactive
    root.children.append(shell)

    problem._seed_unresolved_generator_shell_from_power_flow(root, 1.25 - 3.094138j)

    assert problem._static_parameters_values_mapping[active].value == 1.25
    assert np.isclose(problem._static_parameters_values_mapping[reactive].value, -3.094138)
