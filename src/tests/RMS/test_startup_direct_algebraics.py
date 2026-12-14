"""Time-zero modes must propagate without replacing power-flow anchors."""

import numpy as np

from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import VarPowerFlowReferenceType


class StartupGrid:
    def __init__(self, model):
        self.device = StartupDevice(model)

    def get_static_generators(self):
        return [self.device]

    def get_generators(self):
        return []


class StartupDevice:
    def __init__(self, model):
        self.rms_model = model


class StartupProblem:
    def __init__(self):
        state = Var("state")
        mode = Var("mode")
        first = Var("first")
        second = Var("second")
        anchor = Var("anchor")
        self.sys_block = Block(
            name="svc_RSVC",
            state_vars=[state],
            algebraic_vars=[first, second, anchor],
            algebraic_eqs=[first - mode, second - first * 2.0, anchor - second],
            event_dict={mode: Const(0.0)},
            external_mapping={VarPowerFlowReferenceType.P: anchor},
        )
        self.grid = StartupGrid(self.sys_block)
        self.uid2idx_vars = {var.uid: index for index, var in enumerate((state, first, second, anchor))}
        self.uid2idx_event_params = {mode.uid: 0}
        self.uid2idx_params = {}
        self._parameters_values = []
        self._variable_parameters_values = np.array([0.0])
        self.init_guess = {state.uid: 4.0, first.uid: 0.0, second.uid: 0.0, anchor.uid: 7.0}

    def get_x0(self):
        return np.array([self.init_guess[uid] for uid in self.uid2idx_vars])

    def update_variable_params(self, t, x_snapshot, scheduled_t):
        self._variable_parameters_values[0] = 1.0


def test_startup_refresh_follows_direct_equations_and_keeps_anchors():
    problem = StartupProblem()

    RmsProblemDae._refresh_startup_direct_algebraics(problem)

    assert problem.get_x0().tolist() == [4.0, 1.0, 2.0, 7.0]

