"""A solver execution failure must not crash hydro result extraction."""

from pathlib import Path

import pulp

from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Utils.MIP.pulp_interface import PulpLpModel
from VeraGridEngine.enumerations import EngineType, MIPFramework, MIPSolvers


def test_pulp_constraint_without_dual_returns_zero():
    model = PulpLpModel(MIPSolvers.HIGHS)
    variable = model.add_var(lb=0, ub=10, name="power")
    constraint = model.add_cst(variable >= 2, name="minimum")
    assert constraint.pi is None
    assert model.get_dual_value(constraint) == 0.0
    constraint.pi = 2.5
    assert model.get_dual_value(constraint) == 2.5


def test_failed_hydro_solver_preserves_diagnostics_when_debug_export_fails(monkeypatch):
    fixture = Path(__file__).resolve().parents[1] / "data/grids/hydro_grid2.gridcal"
    grid = FileOpen(str(fixture)).open()

    def fail_solver(self, show_logs=False):
        raise pulp.PulpSolverError("Pulp: cannot execute test CBC")

    def fail_export(self, file_name):
        raise RuntimeError("Cannot create file: Operation not permitted")

    # Avoid any writes outside the test environment, including folder creation.
    monkeypatch.setattr(
        "VeraGridEngine.Simulations.OPF.Formulations.Linear.linear_opf_ts.opf_file_path",
        lambda: "/tmp",
    )
    monkeypatch.setattr(PulpLpModel, "get_solver", fail_solver)
    monkeypatch.setattr(PulpLpModel, "save_model", fail_export)
    driver = OptimalPowerFlowDriver(
        grid=grid,
        options=OptimalPowerFlowOptions(mip_solver=MIPSolvers.CBC, mip_framework=MIPFramework.PuLP),
        engine=EngineType.VeraGrid,
    )
    driver.run()
    assert not driver.results.converged
    messages = [entry.msg for entry in driver.logger.entries]
    assert "Pulp: cannot execute test CBC" in messages
    assert "Could not save debug LP model" in messages
