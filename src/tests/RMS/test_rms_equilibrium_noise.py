"""Preserve undisturbed physical equilibrium without hiding subsequent motion."""

from pathlib import Path

import numpy as np
import pytest
import VeraGridEngine.api as vg
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, SparseSolver, ImplicitDiscretization

from VeraGridEngine.Utils.NumericalMethods.emt_sparse_superlu_backend import SuperLUSparseBackendProvider
from tests.RMS.test_rms_sparse_lu_selection import CountingProvider


@pytest.mark.parametrize("discretization", (ImplicitDiscretization.BackwardEuler, ImplicitDiscretization.Midpoint,
                                            ImplicitDiscretization.Trapezoidal))
@pytest.mark.parametrize("step,tolerance", ((1e-3, 1e-6), (1e-4, 1e-3)))
def test_kundur_equilibrium_requires_no_newton_corrections(discretization: ImplicitDiscretization, step: float,
                                                            tolerance: float) -> None:
    """Keep the initialized four-machine grid unchanged without Newton work.

    :param discretization: Discretization of the fixed-step RMS integrator.
    :param step: Macro timestep in seconds.
    :param tolerance: Existing absolute residual tolerance.
    :return: None; assert the trajectory and absence of Jacobian/factor work.
    """
    # Load the physical grid and solve power flow before constructing its RMS equations.
    case_path: Path = Path(__file__).resolve().parents[1] / 'data' / 'dynamics_andes' / 'kundur.veragrid'
    grid: vg.MultiCircuit = FileOpen(file_name=str(case_path)).open()
    pf_options: vg.PowerFlowOptions = vg.PowerFlowOptions(tolerance=1e-10, max_iter=50, control_q=False)
    pf_results: PowerFlowResults = vg.power_flow(grid=grid, scn_idx=0, options=pf_options)
    assert pf_results.converged
    options: RmsOptions = RmsOptions(time_step=step, simulation_time=0.01, tolerance=tolerance,
        initialization_method=RmsInitializationMethod.ConsistentNewton,
        problem_type=RmsProblemTypes.PowerBalance, max_iter=50, verbose=0,
        sparse_solver=SparseSolver.SuperLU, use_block_string_cache=False)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf_results)
    problem.set_events_group(rms_events_group=RmsEventsGroup(name='Undisturbed Kundur'))
    problem.reset_boundary_update_state(0.0)
    # No perturbation or event is applied: residual noise must not advance states.
    provider: CountingProvider = CountingProvider(SuperLUSparseBackendProvider())
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=options.simulation_time, h=step,
        max_iter=options.max_iter, tolerance=tolerance, sparse_solver_backend_provider=provider,
        discretization=discretization)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert times.size == int(round(options.simulation_time / step)) + 1
    np.testing.assert_array_equal(values, np.broadcast_to(values[0], values.shape))
    assert provider.factorizations == 0
    assert provider.solves == 0
