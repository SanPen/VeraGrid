# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Dict, List, Tuple, Union
from VeraGridEngine.basic_structures import IntVec
from VeraGridEngine.Simulations.Sddp.sddp_cut import SddpCut
from VeraGridEngine.enumerations import (
    DeviceType,
    MIPFramework,
    MIPSolvers,
    OpfDispatchMode,
    SddpCutSelection,
    TimeGrouping,
    ZonalGrouping,
)
from VeraGridEngine.Simulations.OPF.opf_options import OptimalPowerFlowOptions
from VeraGridEngine.Simulations.options_template import OptionsTemplate
from VeraGridEngine.Devices.Parents.editable_device import GCProp


class SddpOptions(OptionsTemplate):
    """
    Configuration options for Stochastic Dual Dynamic Programming (SDDP)
    multi-stage hydro-thermal and battery storage valuation studies.
    """

    __slots__ = (
        "time_grouping",
        "stage_length",
        "stage_lengths",
        "zonal_grouping",
        "mip_solver",
        "mip_framework",
        "dispatch_mode",
        "max_iterations",
        "n_forward_samples",
        "n_backward_workers",
        "n_policy_samples",
        "convergence_tol",
        "risk_measure_lambda",
        "cvar_alpha",
        "discount_factor",
        "stage_discount_factors",
        "terminal_water_value",
        "terminal_battery_value",
        "cyclic_horizon",
        "prune_cuts",
        "max_cuts_per_stage",
        "cut_selection",
        "initial_cuts",
        "path_delay_steps",
        "random_seed",
        "verbose",
        "opf_options",
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(key="time_grouping", tpe=TimeGrouping),
        GCProp(key="stage_length", tpe=int),
        GCProp(key="zonal_grouping", tpe=ZonalGrouping),
        GCProp(key="mip_solver", tpe=MIPSolvers),
        GCProp(key="mip_framework", tpe=MIPFramework),
        GCProp(key="dispatch_mode", tpe=OpfDispatchMode),
        GCProp(key="max_iterations", tpe=int),
        GCProp(key="n_forward_samples", tpe=int),
        GCProp(key="n_backward_workers", tpe=int),
        GCProp(key="n_policy_samples", tpe=int),
        GCProp(key="convergence_tol", tpe=float),
        GCProp(key="risk_measure_lambda", tpe=float),
        GCProp(key="cvar_alpha", tpe=float),
        GCProp(key="discount_factor", tpe=float),
        GCProp(key="terminal_water_value", tpe=float),
        GCProp(key="terminal_battery_value", tpe=float),
        GCProp(key="cyclic_horizon", tpe=bool),
        GCProp(key="prune_cuts", tpe=bool),
        GCProp(key="max_cuts_per_stage", tpe=int),
        GCProp(key="cut_selection", tpe=SddpCutSelection),
        GCProp(key="random_seed", tpe=int),
        GCProp(key="verbose", tpe=int),
        GCProp(key="opf_options", tpe=DeviceType.SimulationOptionsDevice),
    )

    def __init__(
        self,
        time_grouping: TimeGrouping = TimeGrouping.Daily,
        stage_length: int = 0,
        zonal_grouping: ZonalGrouping = ZonalGrouping.NoGrouping,
        mip_solver: MIPSolvers = MIPSolvers.HIGHS,
        mip_framework: MIPFramework = MIPFramework.PuLP,
        dispatch_mode: OpfDispatchMode = OpfDispatchMode.Normal,
        max_iterations: int = 20,
        n_forward_samples: int = 5,
        convergence_tol: float = 1e-3,
        risk_measure_lambda: float = 0.0,
        cvar_alpha: float = 0.15,
        discount_factor: float = 1.0,
        terminal_water_value: float = 0.0,
        terminal_battery_value: float = 0.0,
        cyclic_horizon: bool = False,
        prune_cuts: bool = True,
        max_cuts_per_stage: int = 100,
        initial_cuts: Union[List[List[SddpCut]], None] = None,
        path_delay_steps: Union[Dict[int, int], IntVec, None] = None,
        random_seed: int = 42,
        verbose: int = 0,
        opf_options: Union[OptimalPowerFlowOptions, None] = None,
        n_backward_workers: int = 4,
        n_policy_samples: int = 30,
        stage_lengths: Union[List[int], None] = None,
        stage_discount_factors: Union[List[float], None] = None,
        cut_selection: SddpCutSelection = SddpCutSelection.Dominance,
    ) -> None:
        """
        Initialize SDDP simulation options.

        :param time_grouping: Stage partitioning granularity (e.g. Daily, Weekly, Monthly, Hourly).
        :param stage_length: Optional fixed number of time steps per stage (>0 overrides time_grouping).
        :param stage_lengths: Optional block count per stage, overriding stage_length and time_grouping.
        :param zonal_grouping: Network representation inside each stage (NoGrouping for DC-OPF, All for copper-plate).
        :param mip_solver: Linear/MIP solver backend (default HiGHS).
        :param mip_framework: Solver modeling framework (PuLP or OrTools).
        :param dispatch_mode: Dispatch formulation mode within each stage.
        :param max_iterations: Maximum number of forward-backward SDDP iterations.
        :param n_forward_samples: Number of Monte Carlo forward paths sampled per iteration.
        :param n_backward_workers: Maximum number of independent scenario LPs to solve concurrently.
        :param n_policy_samples: Independent trajectories used to evaluate the final policy.
        :param convergence_tol: Relative convergence tolerance on lower bound stabilization.
        :param risk_measure_lambda: Weight in [0, 1] blending risk-neutral expectation (0.0) and CVaR (1.0).
        :param cvar_alpha: Tail probability mass in (0, 1] for Conditional Value-at-Risk (CVaR).
        :param discount_factor: Per-stage discount factor in (0, 1].
        :param stage_discount_factors: Optional future-cost discount multiplier for each stage.
        :param terminal_water_value: Salvage water value at the end of stage S-1 in LP cost units / m3.
        :param terminal_battery_value: Salvage battery value at the end of stage S-1 in currency / MWh.
        :param cyclic_horizon: If True, wraps Stage-0 Benders cuts around as terminal cuts at Stage S-1.
        :param prune_cuts: If True, prunes dominated Benders cuts when a stage exceeds max_cuts_per_stage.
        :param max_cuts_per_stage: Pruning threshold; non-dominated and boundary cuts may exceed it.
        :param cut_selection: Global parallel-cut dominance or Level-1 selection at recorded trial states.
            Level-1 can change the approximation away from those states and archives cuts only during the run.
        :param random_seed: Seed for reproducible Monte Carlo scenario sampling in forward passes.
        :param verbose: Verbosity level.
        :param opf_options: Optional embedded OptimalPowerFlowOptions instance.
        :return: None.
        """
        OptionsTemplate.__init__(self, name="SDDP options")

        self.time_grouping: TimeGrouping = time_grouping
        self.stage_length: int = int(max(0, stage_length))
        self.stage_lengths: Union[List[int], None] = None if stage_lengths is None else list(stage_lengths)
        self.zonal_grouping: ZonalGrouping = zonal_grouping
        self.mip_solver: MIPSolvers = mip_solver
        self.mip_framework: MIPFramework = mip_framework
        self.dispatch_mode: OpfDispatchMode = dispatch_mode
        self.max_iterations: int = int(max(1, max_iterations))
        self.n_forward_samples: int = int(max(1, n_forward_samples))
        self.n_backward_workers: int = int(max(1, n_backward_workers))
        self.n_policy_samples: int = int(max(1, n_policy_samples))
        self.convergence_tol: float = float(max(0.0, convergence_tol))
        self.risk_measure_lambda: float = float(min(1.0, max(0.0, risk_measure_lambda)))
        self.cvar_alpha: float = float(min(1.0, max(1e-6, cvar_alpha)))
        self.discount_factor: float = float(min(1.0, max(0.0, discount_factor)))
        self.stage_discount_factors: Union[List[float], None] = (
            None if stage_discount_factors is None else list(stage_discount_factors)
        )
        self.terminal_water_value: float = float(max(0.0, terminal_water_value))
        self.terminal_battery_value: float = float(max(0.0, terminal_battery_value))
        self.cyclic_horizon: bool = bool(cyclic_horizon)
        self.prune_cuts: bool = bool(prune_cuts)
        self.max_cuts_per_stage: int = int(max(1, max_cuts_per_stage))
        self.cut_selection: SddpCutSelection = cut_selection
        if initial_cuts is not None:
            self.initial_cuts: Union[List[List[SddpCut]], None] = [list(stage_c) for stage_c in initial_cuts]
        else:
            self.initial_cuts = None
        self.path_delay_steps: Union[Dict[int, int], IntVec, None] = path_delay_steps
        self.random_seed: int = int(random_seed)
        self.verbose: int = int(verbose)

        if opf_options is None:
            self.opf_options: OptimalPowerFlowOptions = OptimalPowerFlowOptions(
                verbose=verbose,
                dispatch_mode=dispatch_mode,
                time_grouping=time_grouping,
                zonal_grouping=zonal_grouping,
                mip_solver=mip_solver,
                mip_framework=mip_framework,
            )
        else:
            self.opf_options = opf_options
