# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import math
from typing import Tuple, List

from VeraGridEngine.enumerations import (DynamicIntegrationMethod, RmsInitializationMethod, SubObjectType, RmsProblemTypes,
                                         SparseSolver)
from VeraGridEngine.Simulations.options_template import OptionsTemplate
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Utils.Symbolic.symbolic import Var



class RmsOptions(OptionsTemplate):
    """
    Rms simulation options
    """

    __slots__ = (
        "integration_method",
        "initialization_method",
        "problem_type",
        "sparse_solver",
        "time_step",
        "simulation_time",
        "tolerance",
        "use_weighted_newton_correction",
        "weighted_newton_absolute_tolerance",
        "weighted_newton_relative_tolerance",
        "bdf_absolute_tolerance",
        "bdf_relative_tolerance",
        "bdf_linear_solver",
        "bdf_suppress_algebraic",
        "bdf_max_failures",
        "bdf_max_steps",
        "bdf_max_order",
        "bdf_min_step",
        "bdf_initial_step",
        "bdf_max_step",
        "use_init_values",
        "max_iter",
        "init_fix_pf_bus_voltages",
        "exclude_ac_deenergised_buses",
        "locate_logic_events",
        "logic_event_time_tolerance",
        "limit_newton_correction",
        "fmi_state_event_time_tolerance",
        "fmi_state_event_max_iterations",
        "fmi_me_newton_absolute_tolerance",
        "fmi_me_newton_relative_tolerance",
        "fmi_me_newton_max_iterations",
        "fmi_me_max_continuous_states",
        "fmi_me_max_runtime_evaluations_per_step",
        "verbose",
        "rms_event_groups",
        "use_block_string_cache",
        "block_string_cache_path",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(key="integration_method", tpe=DynamicIntegrationMethod),
        GCProp(key="initialization_method", tpe=RmsInitializationMethod),
        GCProp(key="problem_type", tpe=RmsProblemTypes),
        GCProp(key="sparse_solver", tpe=SparseSolver),
        GCProp(key="time_step", tpe=float),
        GCProp(key="simulation_time", tpe=float),
        GCProp(key="tolerance", tpe=float),
        GCProp(key="use_weighted_newton_correction", tpe=bool),
        GCProp(key="weighted_newton_absolute_tolerance", tpe=float),
        GCProp(key="weighted_newton_relative_tolerance", tpe=float),
        GCProp(key="bdf_absolute_tolerance", tpe=float),
        GCProp(key="bdf_relative_tolerance", tpe=float),
        GCProp(key="bdf_linear_solver", tpe=str),
        GCProp(key="bdf_suppress_algebraic", tpe=bool),
        GCProp(key="bdf_max_failures", tpe=int),
        GCProp(key="bdf_max_steps", tpe=int),
        GCProp(key="bdf_max_order", tpe=int),
        GCProp(key="bdf_min_step", tpe=float),
        GCProp(key="bdf_initial_step", tpe=float),
        GCProp(key="bdf_max_step", tpe=float),
        GCProp(key="use_init_values", tpe=bool),
        GCProp(key="max_iter", tpe=int),
        GCProp(key="init_fix_pf_bus_voltages", tpe=bool),
        GCProp(key="exclude_ac_deenergised_buses", tpe=bool),
        GCProp(key="locate_logic_events", tpe=bool),
        GCProp(key="logic_event_time_tolerance", tpe=float),
        GCProp(key="limit_newton_correction", tpe=bool),
        GCProp(key="fmi_state_event_time_tolerance", tpe=float),
        GCProp(key="fmi_state_event_max_iterations", tpe=int),
        GCProp(key="fmi_me_newton_absolute_tolerance", tpe=float),
        GCProp(key="fmi_me_newton_relative_tolerance", tpe=float),
        GCProp(key="fmi_me_newton_max_iterations", tpe=int),
        GCProp(key="fmi_me_max_continuous_states", tpe=int),
        GCProp(key="fmi_me_max_runtime_evaluations_per_step", tpe=int),
        GCProp(key="rms_event_groups", tpe=SubObjectType.ObjectsList),
        GCProp(key="use_block_string_cache", tpe=bool),
        GCProp(key="block_string_cache_path", tpe=str),
    )

    def __init__(self,
                 time_step: float = 0.001,
                 simulation_time: float = 5,
                 tolerance: float = 1e-6,
                 integration_method: DynamicIntegrationMethod = DynamicIntegrationMethod.DaeBackEuler,
                 initialization_method: RmsInitializationMethod = RmsInitializationMethod.Explicit,
                 problem_type: RmsProblemTypes = RmsProblemTypes.PowerBalance,
                 use_init_values: bool = False,
                 max_iter: int = 1000,
                 init_fix_pf_bus_voltages: bool = False,
                 verbose: int = 0,
                 fmi_state_event_time_tolerance: float = 1e-9,
                 fmi_state_event_max_iterations: int = 32,
                 fmi_me_newton_absolute_tolerance: float = 1e-8,
                 fmi_me_newton_relative_tolerance: float = 1e-8,
                 fmi_me_newton_max_iterations: int = 20,
                 fmi_me_max_continuous_states: int = 128,
                 fmi_me_max_runtime_evaluations_per_step: int = 100000,
                 sparse_solver: SparseSolver = SparseSolver.CLU_Numba,
                 use_weighted_newton_correction: bool = False,
                 weighted_newton_absolute_tolerance: float = 1e-6,
                 weighted_newton_relative_tolerance: float = 1e-3,
                 bdf_absolute_tolerance: float = 1e-6,
                 bdf_relative_tolerance: float = 1e-3,
                 bdf_max_step: float = 0.01,
                 bdf_initial_step: float = 0.0,
                 bdf_min_step: float = 0.0,
                 bdf_max_order: int = 5,
                 bdf_max_steps: int = 100000,
                 bdf_max_failures: int = 10,
                 bdf_suppress_algebraic: bool = False,
                 bdf_linear_solver: str = "sparse",
                 use_block_string_cache: bool = True,
                 block_string_cache_path: str | None = None,
                 exclude_ac_deenergised_buses: bool = False,
                 locate_logic_events: bool = True,
                 logic_event_time_tolerance: float = 1e-6,
                 limit_newton_correction: bool = True) -> None:
        """
        RmsOptions
        :param time_step: time step of the simulations (s)
        :param simulation_time: simulation time (s)
        :param max_iter: max number of iterations
        :param init_fix_pf_bus_voltages: Keep RMS bus voltages fixed at their power-flow seeds during consistent initialization.
        :param exclude_ac_deenergised_buses: For event-free power-balance DAE startup, omit injections on buses left
            at zero voltage by the AC snapshot. A reduced problem cannot be used with RMS events.
        :param locate_logic_events: Place a step boundary where a threshold comparison read by the
            procedural logic (latches, timers, relays) changes inside a step, so the logic acts
            right after the change instead of at the next grid point (Backward Euler and
            trapezoidal methods).
        :param logic_event_time_tolerance: Time (s) between a located comparison change and its
            step boundary.
        :param limit_newton_correction: Scale each Backward Euler / trapezoidal Newton correction
            so no entry exceeds 1 p.u. This keeps faulted networks from jumping to the
            zero-voltage power-balance root, but slows large legitimate controller moves
            (one iteration per p.u.), which can exhaust max_iter at small time steps.
        :param tolerance: Absolute Newton residual tolerance in the default
            mode, also used for the initial algebraic projection.
        :param use_weighted_newton_correction: Legacy setting; Backward Euler now
            consistently uses the residual norm and rejects this when enabled.
        :param weighted_newton_absolute_tolerance: Absolute scale for the
            weighted correction norm.
        :param weighted_newton_relative_tolerance: Relative scale for the
            weighted correction norm.
        :param bdf_absolute_tolerance: Absolute scale for adaptive BDF step error.
        :param bdf_relative_tolerance: Relative scale for adaptive BDF step error.
        :param bdf_max_step: Maximum BDF1--5 internal step, also capped by time_step.
        :param bdf_initial_step: BDF1--5 first step; zero selects automatic startup.
        :param bdf_min_step: Smallest permitted BDF1--5 step.
        :param bdf_max_order: Highest BDF1--5 order, from one through five.
        :param bdf_max_steps: Total accepted-step work limit.
        :param bdf_max_failures: Consecutive failures of each kind before stopping.
        :param bdf_suppress_algebraic: Exclude algebraic coordinates from the step error norm.
            This is also applied when a model uses trial-dependent samples, whose algebraic
            jumps change with the numerical interval. Algebraic residuals are still solved.
        :param bdf_linear_solver: Sparse LU, dense LU or GMRES for BDF1--5.
        :param integration_method: Integration method (default Backward Euler)
        :param fmi_state_event_time_tolerance: Absolute FMI ME event-time tolerance in seconds.
        :param fmi_state_event_max_iterations: Maximum FMI ME event bisections.
        :param fmi_me_newton_absolute_tolerance: Absolute scale used by the FMI ME Newton residual.
        :param fmi_me_newton_relative_tolerance: Relative scale used by the FMI ME Newton residual.
        :param fmi_me_newton_max_iterations: Maximum FMI ME Backward Euler Newton updates.
        :param fmi_me_max_continuous_states: Maximum dense FMI ME state dimension.
        :param fmi_me_max_runtime_evaluations_per_step: Shared runtime-call limit for one FMI ME step.
        :param sparse_solver: Sparse LU used by the Backward Euler Newton corrections; an unavailable
            selection is reported and SciPy SuperLU is used.
        :return: None.
        """

        OptionsTemplate.__init__(self, name='RmsSimulationOptions')

        self.integration_method: DynamicIntegrationMethod = integration_method
        self.initialization_method: RmsInitializationMethod = initialization_method
        self.problem_type: RmsProblemTypes = problem_type
        self.sparse_solver: SparseSolver = sparse_solver
        self.time_step: float = time_step
        self.simulation_time: float = simulation_time
        self.tolerance: float = tolerance
        for label, value in (
            ("absolute", weighted_newton_absolute_tolerance),
            ("relative", weighted_newton_relative_tolerance),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"RMS weighted Newton {label} tolerance must be finite and positive")
        self.use_weighted_newton_correction: bool = bool(use_weighted_newton_correction)
        self.weighted_newton_absolute_tolerance: float = weighted_newton_absolute_tolerance
        self.weighted_newton_relative_tolerance: float = weighted_newton_relative_tolerance
        for label, value in (("absolute", bdf_absolute_tolerance),
                             ("relative", bdf_relative_tolerance)):
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"RMS adaptive BDF {label} tolerance must be finite and positive")
        self.bdf_absolute_tolerance = bdf_absolute_tolerance
        self.bdf_relative_tolerance = bdf_relative_tolerance
        if (not math.isfinite(bdf_max_step) or bdf_max_step <= 0
                or not math.isfinite(bdf_min_step) or bdf_min_step < 0 or bdf_min_step > bdf_max_step
                or not math.isfinite(bdf_initial_step) or bdf_initial_step < 0
                or bdf_initial_step > bdf_max_step):
            raise ValueError("Invalid BDF timestep limits; zero initial step selects automatic startup")
        if (any(not isinstance(value, int) for value in (bdf_max_order, bdf_max_steps, bdf_max_failures))
                or not 1 <= bdf_max_order <= 5 or bdf_max_steps < 1 or bdf_max_failures < 1):
            raise ValueError("Invalid BDF order or work limits")
        if bdf_linear_solver not in ("sparse", "dense", "gmres"):
            raise ValueError("BDF linear solver must be sparse, dense or gmres")
        self.bdf_max_step = bdf_max_step
        self.bdf_initial_step = bdf_initial_step
        self.bdf_min_step = bdf_min_step
        self.bdf_max_order = bdf_max_order
        self.bdf_max_steps = bdf_max_steps
        self.bdf_max_failures = bdf_max_failures
        self.bdf_suppress_algebraic = bdf_suppress_algebraic
        self.bdf_linear_solver = bdf_linear_solver
        self.use_block_string_cache: bool = use_block_string_cache
        self.block_string_cache_path: str | None = block_string_cache_path
        self.use_init_values: bool = use_init_values
        self.max_iter: int = max_iter
        self.init_fix_pf_bus_voltages: bool = init_fix_pf_bus_voltages
        self.exclude_ac_deenergised_buses: bool = exclude_ac_deenergised_buses
        if not math.isfinite(logic_event_time_tolerance) or logic_event_time_tolerance <= 0.0:
            raise ValueError("RMS logic event time tolerance must be finite and positive")
        else:
            pass
        self.locate_logic_events: bool = bool(locate_logic_events)
        self.logic_event_time_tolerance: float = float(logic_event_time_tolerance)
        self.limit_newton_correction: bool = bool(limit_newton_correction)
        if (
            math.isfinite(fmi_state_event_time_tolerance)
            and fmi_state_event_time_tolerance > 0.0
        ):
            self.fmi_state_event_time_tolerance: float = (
                fmi_state_event_time_tolerance
            )
        else:
            raise ValueError(
                "RMS FMI state-event time tolerance must be finite and positive"
            )
        if (
            isinstance(fmi_state_event_max_iterations, int)
            and not isinstance(fmi_state_event_max_iterations, bool)
            and fmi_state_event_max_iterations > 0
        ):
            self.fmi_state_event_max_iterations: int = (
                fmi_state_event_max_iterations
            )
        else:
            raise ValueError(
                "RMS FMI state-event maximum iterations must be a positive integer"
            )
        if (
            math.isfinite(fmi_me_newton_absolute_tolerance)
            and fmi_me_newton_absolute_tolerance > 0.0
        ):
            self.fmi_me_newton_absolute_tolerance: float = (
                fmi_me_newton_absolute_tolerance
            )
        else:
            raise ValueError(
                "RMS FMI ME Newton absolute tolerance must be finite and positive"
            )
        if (
            math.isfinite(fmi_me_newton_relative_tolerance)
            and fmi_me_newton_relative_tolerance > 0.0
        ):
            self.fmi_me_newton_relative_tolerance: float = (
                fmi_me_newton_relative_tolerance
            )
        else:
            raise ValueError(
                "RMS FMI ME Newton relative tolerance must be finite and positive"
            )
        if (
            isinstance(fmi_me_newton_max_iterations, int)
            and not isinstance(fmi_me_newton_max_iterations, bool)
            and 1 <= fmi_me_newton_max_iterations <= 100
        ):
            self.fmi_me_newton_max_iterations: int = fmi_me_newton_max_iterations
        else:
            raise ValueError(
                "RMS FMI ME Newton iteration limit must be an integer between 1 and 100"
            )
        if (
            isinstance(fmi_me_max_continuous_states, int)
            and not isinstance(fmi_me_max_continuous_states, bool)
            and 1 <= fmi_me_max_continuous_states <= 128
        ):
            self.fmi_me_max_continuous_states: int = fmi_me_max_continuous_states
        else:
            raise ValueError(
                "RMS FMI ME state limit must be an integer between 1 and 128"
            )
        if (
            isinstance(fmi_me_max_runtime_evaluations_per_step, int)
            and not isinstance(fmi_me_max_runtime_evaluations_per_step, bool)
            and 1 <= fmi_me_max_runtime_evaluations_per_step <= 10_000_000
        ):
            self.fmi_me_max_runtime_evaluations_per_step: int = (
                fmi_me_max_runtime_evaluations_per_step
            )
        else:
            raise ValueError(
                "RMS FMI ME runtime evaluation limit must be an integer between "
                "1 and 10000000"
            )
        self.verbose: int = verbose
