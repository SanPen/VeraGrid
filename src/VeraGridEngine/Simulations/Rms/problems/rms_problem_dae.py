# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Dict, List, Callable, Any, Tuple, Set, Optional
import time
import numpy as np
import pandas as pd

from VeraGridEngine.Utils.Sparse.csc_numba import Csc, as_csc, csc_from_coo, csc_stack_2x2

from VeraGridEngine.Devices import MultiCircuit
from VeraGridEngine.Simulations.driver_template import DummySignal
from VeraGridEngine.Utils.Symbolic.symbolic import (
    Var,
    Const,
    Expr,
    eval_uid as eval_expr_uid,
    get_expression_vars,
)
from VeraGridEngine.Utils.Symbolic.compiled_functions import SymbolicParamsVector, SymbolicDerivative, SymbolicJacobian
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import (
    DynamicSimulationMode,
    ParamPowerFlowReferenceType,
    VarPowerFlowReferenceType,
    RmsInitializationMethod,
)
from VeraGridEngine.basic_structures import Vec, ObjVec, BoolVec, Logger
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowResults
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Utils.Symbolic.explicit_initialization_symbolic import (
    ExplicitInitializationResult,
    build_explicit_external_uid_values,
    build_rms_single_equation_compiler,
    collect_direct_algebraic_initializers,
    init_explicit_common,
)
from VeraGridEngine.Simulations.Rms.initialization import init_pseudo_transient, select_rms_initialization_method
from VeraGridEngine.Simulations.Rms.initialization_rms import run_rms_consistent_initialization
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import (
    RmsBusClosure,
    report_events_overridden_by_procedural_logic,
    RmsProblemTemplate,
    rectangular_current_from_power,
)
from VeraGridEngine.Simulations.Rms.problems.rms_terminal_power_assembly import (
    assemble_rms_mapped_power_references,
)
from VeraGridEngine.Devices.types import ALL_DEV_TYPES
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Utils.Symbolic.jit_compiler import RMSCompiler, ProceduralExpressionCompiler
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import (
    build_isolated_bus_boundary_equations,
    build_dc_bus_nodal_power_equation,
    get_bus_rms_algebraic_vars,
)
from VeraGridEngine.Utils.procedural_logic import build_boundary_updater_from_block, ProceduralExpressionMode
from VeraGridEngine.Utils.procedural_logic_contract import ManufacturerNativeRuntimeSessionProtocol
from VeraGridEngine.IO.fmu.co_simulation import (
    advance_rms_fmu_cs_devices,
    align_rms_fmu_cs_device_output_parameters,
    close_rms_fmu_cs_devices,
    initialize_rms_fmu_cs_devices,
    register_rms_fmu_cs_device,
)
from VeraGridEngine.IO.fmu.model_exchange import (
    advance_rms_fmu_me_devices,
    close_rms_fmu_me_devices,
    initialize_rms_fmu_me_devices,
    prepare_rms_fmu_me_state_event_retry,
    register_rms_fmu_me_device,
    resolve_rms_fmu_me_devices,
)
from VeraGridEngine.IO.fmu.profile import FmuMeEvaluationBudget

from VeraGridEngine.Devices.Dynamic.static_parameter_mapping_unified import (
    assign_static_api_object_mapping_for_device,
    get_api_parameter_initial_value_by_uid,
    resolve_constant_parameter_initial_value,
    resolve_runtime_parameter_initial_expression,
)


from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater


def resolve_branch_input_bus_variable(
        model_var: Var,
        from_mapping: Dict[VarPowerFlowReferenceType, Var | None],
        to_mapping: Dict[VarPowerFlowReferenceType, Var | None],
) -> Var | None:
    """Find the terminal bus owning a connected branch input.

    A connected input adopts the bus variable's generic ``Vm`` or ``Va``
    reference, so the reference alone no longer identifies its terminal.

    :param model_var: Branch input, possibly already connected to a bus variable.
    :param from_mapping: From-bus external variable mapping.
    :param to_mapping: To-bus external variable mapping.
    :return: Matching canonical bus variable, if one is available.
    """
    from_var: Var | None = from_mapping.get(model_var.ref, None)
    to_var: Var | None = to_mapping.get(model_var.ref, None)
    bus_var: Var | None
    if to_var is not None and model_var.uid == to_var.uid:
        bus_var = to_var
    elif from_var is not None and model_var.uid == from_var.uid:
        bus_var = from_var
    elif from_var is not None:
        bus_var = from_var
    else:
        bus_var = to_var
    return bus_var


def _tic():
    return time.perf_counter()


def _toc(t0):
    return time.perf_counter() - t0




def build_inactive_bus_boundary_equations(
        bus: Bus,
        init_guess: Dict[int, float | int | complex | None],
) -> List[Expr]:
    """Compatibility alias for isolated-bus voltage boundary construction."""
    return build_isolated_bus_boundary_equations(
        bus=bus,
        init_guess=init_guess,
    )


def _run_rms_model_pseudo_transient(auto_fallback: bool,
                                    **kwargs) -> Dict[int, float] | None:
    """Run model-wise PTC; on failure return None so the caller can start the device from its declared values.

    A device held at its load-flow injection may have no equilibrium of its own (its controllers settle elsewhere
    once the rest of the grid responds). The whole-system stage of the consistent initialization solves it then, so
    a model-wise failure is not final for Auto and PseudoTransient.
    """
    try:
        return init_pseudo_transient(**kwargs)
    except RuntimeError as error:
        if not auto_fallback:
            raise
        if kwargs.get("verbose", False):
            print(f"[RMS] model-wise pseudo-transient failed; continuing to the system initialization: {error}")
        return None


class RmsProblemDae(RmsProblemTemplate):
    """
    DAE (Differential-Algebraic Equation) class to store and manage.

    Responsibilities:
        - Store state and algebraic variables (x, y)
        - Store Jacobian matrices
        - Store residual equations
        - Store sparsity patterns
    """
    supports_state_limit_projection: bool = True

    VARS_NAME = "vrs"
    VARIABLE_PARAMS_NAME = "vprms"
    CONSTANT_PARAMS_NAME = "cprms"
    DIFF_NAME = "diff"
    TIME_NAME = "glob_time"

    def is_dae_problem(self) -> bool:
        """
        Return True because this problem is an ``RmsProblemDae`` instance.

        :return: True.
        """
        return True

    __slots__ = (
        "Sf",
        "St",
        "options",
        "logger",
        "init_guess",
        "event_params_init_dict",
        "_device_initialization_fell_back",
        "sys_block",
        "sys_vars",
        "_algebraic_vars",
        "_algebraic_eqs",
        "_algebraic_eq_source_ids",
        "_replaced_pole_balances",
        "_small_signal_reference_row",
        "_small_signal_reference_column",
        "_state_vars",
        "_state_eqs",
        "_model_state_eq_start_idx",
        "_state_eq_source_ids",
        "_diff_vars",
        "_variable_parameters",
        "_event_parameters_eqs0",
        "_event_parameters_eqs",
        "_constant_parameters",
        "_parameters_values",
        "_static_parameters_values_mapping",
        "_runtime_all_parameters_source",
        "_runtime_all_eqs_source",
        "_runtime_continuous_parameters",
        "_runtime_mode_parameters",
        "_runtime_continuous_eqs",
        "_runtime_mode_eqs",
        "_event_parameter_device_idtags",
        "_runtime_all_eqs_source0",
        "_runtime_continuous_slice",
        "_runtime_mode_slice",
        "_continuous_event_parameter_uids",
        "_discrete_event_parameter_uids",
        "_continuous_runtime_events",
        "_scheduled_mode_events",
        "_active_events_group",
        "_mode_runtime_expression_by_uid",
        "_mode_runtime_initialized_uids",
        "_procedural_logic_updater",
        "_procedural_expression_compiler",
        "_manufacturer_native_runtime_session",
        "_derivative_fn",
        "_event_params_fn",
        "_rhs_algeb_fn",
        "_rhs_state_fn",
        "_j11_fn",
        "_j12_fn",
        "_j13_fn",
        "_j21_fn",
        "_j22_fn",
        "_j23_fn",
        "_fx_ct_fn",
        "_fy_ct_fn",
        "_gx_ct_fn",
        "_gy_ct_fn",
        "_raw_partial_fns",
        "_variable_parameters_values",
        "_last_variable_parameters_values",
        "_constant_params",
        "_block_boundary_updater",
        "_fmu_cs_adapters",
        "_fmu_cs_initialized",
        "_fmu_me_adapters",
        "_fmu_me_initialized",
        "_fmu_me_evaluation_budget",
        "_manufacturer_native_runtime_session",
        "_n_vars",
        "_n_state",
        "_n_alg",
        "_n_algebraic",
        "_n_diff",
        "_n_params",
        "_n_event_params",
        "_uid2idx_vars",
        "_uid2idx_diff",
        "_uid2idx_params",
        "_uid2idx_event_params",
        "_uid2idx_t",
        "_vars_glob_name2uid",
        "_compiler_names_dict",
        "_alias_names_dict",
        "_binding_names_memo",
        "_vars_info",
        "_glob_time",
        "_external_time_parameter",
        "_external_time_uids",
        "_clock_boundaries",
        "_state_algeb_vars",
        "_manufacturer_native_runtime_session",
    )

    def __init__(self,
                 grid: MultiCircuit,
                 options: RmsOptions,
                 pf_results: PowerFlowResults,
                 progress_signal: DummySignal | None = None,
                 progress_text: DummySignal | None = None,
                 logger: Logger | None = None,
                 t_idx: int | None = None,
                 scn_idx: int = 0):
        """

        :param grid: MultiCircuit
        :param options: RmsOptions
        :param pf_results: PowerFlowResults
        :progress_signal: DummySignal
        :progress_text: DummySignal
        :param logger: Optional logger owned by the simulation driver.
        :param t_idx: Profile row matching the power-flow result, or None for the snapshot.
        :param scn_idx: Scenario column matching the power-flow result.
        """
        super().__init__(progress_signal=progress_signal,
                         progress_text=progress_text,
                         sparse_solver=options.sparse_solver,
                         logger=logger,
                         use_block_string_cache=options.use_block_string_cache,
                         block_string_cache_path=options.block_string_cache_path,
                         t_idx=t_idx, scn_idx=scn_idx)

        # The driver owns the logger. Direct problem construction may remain
        # silent without changing any numerical mapping behavior.
        self.logger: Logger | None = logger
        self.grid: MultiCircuit = grid
        self.power_flow_results: PowerFlowResults = pf_results
        self.Sf = self.power_flow_results.Sf / self.grid.Sbase
        self.St = self.power_flow_results.St / self.grid.Sbase
        self.options: RmsOptions = options

        # this is the general init guess that will contain all the variables init value
        self.init_guess: Dict[int, float | int | complex | None] = dict()
        self.event_params_init_dict: Dict[int, float | int | complex | None] = dict()
        self.sys_block: Block = Block(children=[], in_vars=[])
        # when vectorizing this will be a list of lists
        self._algebraic_vars: List[Var] = list()
        self._algebraic_eqs: List[Expr] = list()
        self._algebraic_eq_source_ids: List[str | None] = list()
        # Power balances of negative DC poles that the pole symmetry condition replaced, kept for checking.
        self._replaced_pole_balances: Dict[Bus, Expr] = dict()
        self._small_signal_reference_row: int | None = None
        self._small_signal_reference_column: int | None = None
        # when vectorizing this will be a list of lists
        self._state_vars: List[Var] = list()
        self._state_eqs: List[Expr] = list()
        self._model_state_eq_start_idx: Dict[int, int] = dict()
        self._state_eq_source_ids: List[str | None] = list()
        self._diff_vars: List[Var] = list()
        # when vectorizing this will be a list of lists
        self._variable_parameters: List[Var] = list()
        self._event_parameters_eqs0: List[Expr | Const] = list()
        self._event_parameters_eqs: List[Expr | Const] = list()
        self._constant_parameters: List[Var] = list()
        # when vectorizing this will be a list of np.array
        self._parameters_values: List[Const] = list()
        self._static_parameters_values_mapping: Dict[Var, Const] = dict()

        self._runtime_all_parameters_source: List[Var] = list()
        self._runtime_all_eqs_source: List[Expr | Const] = list()
        self._runtime_continuous_parameters: List[Var] = list()
        self._runtime_mode_parameters: List[Var] = list()
        self._runtime_continuous_eqs: List[Expr | Const] = list()
        self._runtime_mode_eqs: List[Expr | Const] = list()
        self._event_parameter_device_idtags: Dict[int, str] = dict()
        self._runtime_all_eqs_source0: List[Expr | Const] = list()
        self._runtime_continuous_slice: slice = slice(0, 0)
        self._runtime_mode_slice: slice = slice(0, 0)
        self._continuous_event_parameter_uids: Set[int] = set()
        self._discrete_event_parameter_uids: Set[int] = set()
        self._continuous_runtime_events: Dict[int, List[RmsEvent]] = dict()
        self._scheduled_mode_events: Dict[int, List[Tuple[float, float, bool]]] = dict()
        self._mode_event_cursor: Dict[int, int] = dict()
        self._active_events_group: RmsEventsGroup | None = None
        self._mode_runtime_expression_by_uid: Dict[int, Expr | Const] = dict()
        self._mode_runtime_initialized_uids: Set[int] = set()
        self._procedural_expression_compiler: ProceduralExpressionCompiler | None = None
        self._procedural_logic_updater: BlockProceduralLogicUpdater | None = None
        self._manufacturer_native_runtime_session: ManufacturerNativeRuntimeSessionProtocol | None = None

        # function pointers
        self._derivative_fn: SymbolicDerivative | None = None
        self._event_params_fn: SymbolicParamsVector | None = None
        self._rhs_algeb_fn: Callable[[Vec, Vec, Vec, Vec], Vec] | None = None
        self._rhs_state_fn: Callable[[Vec, Vec, Vec, Vec], Vec] | None = None
        self._j11_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._j12_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._j13_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._j21_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._j22_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._j23_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._fx_ct_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._fy_ct_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._gx_ct_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._gy_ct_fn: Callable[[Vec, Vec, Vec, Vec, float], Csc] | None = None
        self._raw_partial_fns = None

        self._variable_parameters_values: Optional[Vec] = None
        self._last_variable_parameters_values: Optional[Vec] = None
        self._constant_params: Optional[Vec] = None
        self._block_boundary_updater: Any | None = None
        self._fmu_cs_adapters: List[object] = list()
        self._fmu_cs_initialized: bool = False
        self._fmu_me_adapters: List[object] = list()
        self._fmu_me_initialized: bool = False
        self._fmu_me_evaluation_budget: FmuMeEvaluationBudget | None = None
        # Set when a device found no equilibrium at its load-flow anchor and started from its declared values.
        self._device_initialization_fell_back: bool = False

        # --------------------------------------------------------------------------------------------------------------
        # Initialize the RMS problem
        # --------------------------------------------------------------------------------------------------------------

        ######################### Initialize containers#############################
        total_init_explicit_time: float = 0
        t0 = time.perf_counter()
        diff_init_guess_common: Dict[int, float | int | complex | None] = dict()

        # dictionaries to store device-variable ifo
        self._vars_info: Dict[ALL_DEV_TYPES, List[Var]] = dict()
        self._vars_glob_name2uid: Dict[str, int] = dict()

        # dictionaries for compilation names
        self._compiler_names_dict: Dict[int, str] = dict()
        self._alias_names_dict: Dict[int, str] = dict()
        # Names read by each compiler binding string, shared by every RMSCompiler of this build
        self._binding_names_memo: Dict[str, Tuple[str, ...]] = dict()

        # dictionaries for variable position in the variables arrays
        self._uid2idx_vars: Dict[int, int] = dict()
        self._uid2idx_event_params: Dict[int, int] = dict()
        self._uid2idx_params: Dict[int, int] = dict()
        self._uid2idx_diff: Dict[int, int] = dict()
        self._uid2idx_t: Dict[int, int] = dict()



        # create time global time variable and add it to the compilation dict
        self._glob_time: Var = Var(self.TIME_NAME)
        self._compiler_names_dict[self._glob_time.uid] = self.TIME_NAME
        self._uid2idx_t[self._glob_time.uid] = 0
        self._external_time_parameter: Var = Var("rms_external_time")
        self._external_time_uids: Set[int] = set()
        self._clock_boundaries: set[float] = set()

        # Dictionary of state and algebraic vars
        self.sys_vars: Dict[int, Var] = dict()

        # initialize balance equation arrays
        n = len(self.grid.buses)
        P: ObjVec = np.zeros(n, dtype=object)
        Q: ObjVec = np.zeros(n, dtype=object)
        P_used: BoolVec = np.zeros(n, dtype=bool)
        Q_used: BoolVec = np.zeros(n, dtype=bool)

        # general indexes for variables and parameters
        self._n_vars = 0
        self._n_params = 0
        self._n_event_params = 0
        self._n_diff = 0

        ######################################## Initialize devices ########################################

        # initialize buses
        bus_dict: Dict[Bus, int] = dict()

        for bus_num, elm in enumerate(self.grid.buses):

            bus_dict[elm] = bus_num

            self.add_variables_to_compilation_dicts(elm, elm.rms_model)

            # add init values from powerflow to initial guess
            power_flow_voltage: complex = complex(
                self.power_flow_results.voltage[bus_num]
            )
            if (
                    not np.isfinite(power_flow_voltage.real)
                    or not np.isfinite(power_flow_voltage.imag)
                    or abs(power_flow_voltage) <= 1.0e-12
            ):
                # Power-flow results retain their zero-filled placeholder for
                # one-node islands omitted by ``ignore_single_node_islands``.
                # Such a value is not an electrical operating point. Use the
                # bus's stored voltage guess, which is the same source used to
                # seed a power-flow island before it is solved.
                # Use the selected operating point for the fallback voltage.
                operating_voltage: complex = complex(
                    elm.get_voltage_guess_at(
                        t_idx=self.t_idx,
                        scn_idx=self.scn_idx,
                        use_stored_guess=True,
                    )
                )
            else:
                operating_voltage = power_flow_voltage

            if elm.is_dc:
                # DC pole voltages are signed relative to ground. Taking an
                # absolute value collapses a bipolar link's DC voltage span.
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Vdc,
                                    float(np.real(operating_voltage)))
            else:
                # AC bus: use Vm and Va
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Vm,
                                    float(np.abs(operating_voltage)))
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Va,
                                    float(np.angle(operating_voltage)))

            # add model to system block
            self.sys_block.add(elm.rms_model)

        # initialize branches
        for branch_num, elm in enumerate(self.grid.get_branches_iter(add_vsc=False, add_hvdc=False, add_switch=True)):

            if not self.branch_takes_part(elm):
                # A branch inside a de-energised island has no operating point (see branch_takes_part).
                pass
            elif elm.rms_model.empty():
                if self.logger is not None:
                    self.logger.add_error("No RMS model",
                                          device_class=elm.device_type.value,
                                          device=elm.name)
                else:
                    pass
            else:

                assign_static_api_object_mapping_for_device(grid=self.grid,
                                                            device=elm,
                                                            mdl=elm.rms_model,
                                                            problem_mapping=self._static_parameters_values_mapping,
                                                            logger=self.logger, t_idx=self.t_idx, scn_idx=self.scn_idx)

                self.add_variables_to_compilation_dicts(elm, elm.rms_model)
                register_rms_fmu_cs_device(self, elm, elm.rms_model)
                register_rms_fmu_me_device(self, elm, elm.rms_model)

                # add init values from powerflow to initial guess
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Pf, self.Sf[branch_num].real)
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Qf, self.Sf[branch_num].imag)
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Pt, self.St[branch_num].real)
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Qt, self.St[branch_num].imag)

                if elm.rms_model.external_mapping.get(VarPowerFlowReferenceType.If_dc, None) is not None:
                    from_voltage_dc: Var | None
                    from_voltage_dc, _, _ = get_bus_rms_algebraic_vars(bus_rms_model=elm.bus_from.rms_model)
                    if from_voltage_dc is not None:
                        # Reuse the DC-bus value already initialized from the PF so
                        # the branch current and its terminal voltage share one seed.
                        from_voltage_raw: float | int | complex | None = self.init_guess.get(
                            from_voltage_dc.uid,
                            None,
                        )
                        from_current: float = 0.0

                        if from_voltage_raw is not None:
                            from_voltage: float = float(np.real(from_voltage_raw))
                            if abs(from_voltage) > 1.0e-9:
                                from_current = float(self.Sf[branch_num].real / from_voltage)
                            else:
                                # A de-energized DC terminal cannot define current from P/V.
                                pass
                        else:
                            pass

                        self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.If_dc, from_current)
                    else:
                        pass
                else:
                    pass

                # Dynamic branches also own explicit state seeds (for example,
                # series line currents). Initialize them before assembling the
                # network, as is already done for transformers.
                if isinstance(elm, Transformer2W) or (
                        elm.rms_model.state_vars and elm.rms_model.init_eqs):

                    self._seed_rms_input_initialization_from_branch_bus_models(
                        mdl=elm.rms_model,
                        bus_from_model=elm.bus_from.rms_model,
                        bus_to_model=elm.bus_to.rms_model,
                    )

                    initialization_method: RmsInitializationMethod = select_rms_initialization_method(
                        configured_method=self.options.initialization_method,
                        mdl=elm.rms_model,
                        init_guess=self.init_guess,
                        uid2idx_vars=self._uid2idx_vars,
                    )

                    if initialization_method in (RmsInitializationMethod.Explicit, RmsInitializationMethod.ConsistentNewton):
                        diff_sys_vars: Dict[int, Var] = {diff_var.uid: diff_var for diff_var in self._diff_vars}
                        rms_compiler_init = RMSCompiler(
                            variables=list(self.sys_vars.values()),
                            diff_vars=list(diff_sys_vars.values()),
                            v_params=self._variable_parameters,
                            c_params=self._constant_parameters,
                            compiler_names_dict=self._compiler_names_dict,
                            block_string_cache=self.get_block_string_cache(),
                            binding_names_memo=self._binding_names_memo,
                        )
                        compile_single_equation = build_rms_single_equation_compiler(
                            rms_compiler=rms_compiler_init,
                            source_id=(elm.rms_model.content_hash
                                       if self.get_block_string_cache() is not None else None),
                        )

                        # New init_explicit_common path
                        explicit_initialization_result: ExplicitInitializationResult = init_explicit_common(
                            mdl=elm.rms_model,
                            sys_vars=self.sys_vars,
                            sys_diff_vars=diff_sys_vars,
                            variable_parameters=self._variable_parameters,
                            event_parameters_eqs=self._event_parameters_eqs0,
                            constant_parameters=self._constant_parameters,
                            event_param_init_dict=self.event_params_init_dict,
                            init_guess=self.init_guess,
                            diff_init_guess=diff_init_guess_common,
                            uid2idx_vars=self.uid2idx_vars,
                            uid2idx_diff=self._uid2idx_diff,
                            uid2idx_params=self._uid2idx_params,
                            uid2idx_event_params=self._uid2idx_event_params,
                            params_array=self._parameters_values,
                            compile_single_equation=compile_single_equation,
                            external_uid_values=self._get_explicit_external_uid_values(mdl=elm.rms_model),
                            verbose=bool(self.options.verbose > 0),
                            circular_init_report=self._circular_init_report,
                            device_name=elm.name,
                        )
                        if explicit_initialization_result.converged:
                            self.init_guess = explicit_initialization_result.init_guess
                            diff_init_guess_common = explicit_initialization_result.diff_init_guess
                        else:
                            raise RuntimeError(explicit_initialization_result.message)
                    elif initialization_method == RmsInitializationMethod.PseudoTransient:
                        pseudo_transient_guess: Dict[int, float] | None = _run_rms_model_pseudo_transient(
                            auto_fallback=self.options.initialization_method in (RmsInitializationMethod.Auto, RmsInitializationMethod.PseudoTransient),
                            mdl=elm.rms_model,
                            sys_vars=self.sys_vars,
                            variable_parameters=self._variable_parameters,
                            event_parameters_eqs=self._event_parameters_eqs0,
                            constant_parameters=self._constant_parameters,
                            init_guess=self.init_guess,
                            uid2idx_vars=self._uid2idx_vars,
                            uid2idx_params=self._uid2idx_params,
                            params_array=self._parameters_values,
                            uid2idx_event_params=self._uid2idx_event_params,
                            compiler_names_dict=self._compiler_names_dict,
                            alias_names_dict=self._alias_names_dict,
                            VARIABLE_PARAMS_NAME=self.VARIABLE_PARAMS_NAME,
                            TIME_NAME=self.TIME_NAME,
                            VARS_NAME=self.VARS_NAME,
                            DIFF_NAME=self.DIFF_NAME,
                            CONSTANT_PARAMS_NAME=self.CONSTANT_PARAMS_NAME,
                            dtau0=1.0,
                            max_iter=max(500, int(self.options.max_iter)),
                            tol=min(1e-8, self.options.tolerance),
                            verbose=bool(self.options.verbose > 0),
                            sparse_solver_backend_provider=self.get_sparse_solver_backend_provider())
                        if pseudo_transient_guess is not None:
                            self.init_guess = pseudo_transient_guess
                        else:
                            # Start the device from its declared values; the system initialization settles it.
                            self._device_initialization_fell_back = True
                            fallback_result: ExplicitInitializationResult = self._initialize_device_explicitly(
                                elm=elm, diff_init_guess=diff_init_guess_common)
                            self.init_guess = fallback_result.init_guess
                            diff_init_guess_common = fallback_result.diff_init_guess
                    else:
                        raise ValueError("Not implemented initialization method")

                # add model to system block
                self.sys_block.add(elm.rms_model)

                # add variable to conservation equations of the bus to which the element is connected
                f = bus_dict[elm.bus_from]
                t = bus_dict[elm.bus_to]

                assemble_rms_mapped_power_references(
                    model=elm.rms_model,
                    bus_from_index=f,
                    bus_to_index=t,
                    bus_from_is_dc=elm.bus_from.is_dc,
                    bus_to_is_dc=elm.bus_to.is_dc,
                    active_power_balance=P,
                    active_power_balance_used=P_used,
                    reactive_power_balance=Q,
                    reactive_power_balance_used=Q_used,
                )
        # Populating VSCs init guess
        for i, elm in enumerate(self.grid.get_vsc()):
            if not elm.active:
                # Keep an unsupported or out-of-service VSC out of the RMS
                # network when load flow has already excluded its injections.
                pass
            elif elm.rms_model.empty():
                if self.logger is not None:
                    self.logger.add_error("No RMS model",
                                          device_class=elm.device_type.value,
                                          device=elm.name)
                else:
                    pass
            else:
                mdl = elm.rms_model

                assign_static_api_object_mapping_for_device(grid=self.grid,
                                                            device=elm,
                                                            mdl=mdl,
                                                            problem_mapping=self._static_parameters_values_mapping,
                                                            logger=self.logger, t_idx=self.t_idx, scn_idx=self.scn_idx)


                St_vsc = self.power_flow_results.St_vsc / self.grid.Sbase
                Sf_vsc = (self.power_flow_results.Pfn_vsc[i] + self.power_flow_results.Pfp_vsc[i]) / self.grid.Sbase
                # fill init_guess

                self.add_variables_to_compilation_dicts(elm, mdl)
                f = bus_dict[elm.bus_from]
                t = bus_dict[elm.bus_to]
                pt_init = St_vsc[i].real
                qt_init = St_vsc[i].imag
                vm_t = np.abs(self.power_flow_results.voltage[t])
                im_init: float = float(
                    np.sqrt(pt_init * pt_init + qt_init * qt_init)
                    / (vm_t + 1e-12)
                )

                if i < len(self.power_flow_results.It_vsc):
                    # Power-flow VSC currents already use the system per-unit
                    # base expected by the RMS physical-terminal equations.
                    it_mag: float = float(
                        np.abs(self.power_flow_results.It_vsc[i])
                    )
                    if np.isfinite(it_mag) and it_mag > 0.0:
                        im_init = it_mag
                    else:
                        pass
                else:
                    pass

                self.set_init_guess(mdl, VarPowerFlowReferenceType.Pf, Sf_vsc)
                if elm.bus_dc_n is not None:
                    self.set_init_guess(mdl,VarPowerFlowReferenceType.Pfp_vsc,
                                        self.power_flow_results.Pfp_vsc[i]/self.grid.Sbase)
                    self.set_init_guess(mdl,VarPowerFlowReferenceType.Pfn_vsc,
                                        self.power_flow_results.Pfn_vsc[i]/self.grid.Sbase)
                    self.set_init_guess(mdl,VarPowerFlowReferenceType.Vt_dc,
                                        float(self.power_flow_results.voltage[bus_dict[elm.bus_dc_n]].real))
                self.set_init_guess(mdl, VarPowerFlowReferenceType.Pt, pt_init)
                self.set_init_guess(mdl, VarPowerFlowReferenceType.Qt, qt_init)
                dc_voltage_init: float = float(
                    self.power_flow_results.voltage[f].real
                )
                dc_current_init: float = float(self.power_flow_results.If_vsc[i])
                self.set_init_guess(
                    mdl,
                    VarPowerFlowReferenceType.Vf_dc,
                    dc_voltage_init,
                )
                self.set_init_guess(
                    mdl,
                    VarPowerFlowReferenceType.Idc,
                    dc_current_init,
                )
                if VarPowerFlowReferenceType.Im in mdl.external_mapping:
                    self.set_init_guess(mdl, VarPowerFlowReferenceType.Im, im_init)
                else:
                    pass

                if elm.bus_from.is_dc and VarPowerFlowReferenceType.Qf in mdl.external_mapping:
                    if self.logger is not None:
                        self.logger.add_warning("Ignoring VSC reactive power on DC from terminal", device=elm.name)

                assemble_rms_mapped_power_references(
                    model=mdl,
                    bus_from_index=f,
                    bus_to_index=t,
                    bus_from_is_dc=elm.bus_from.is_dc,
                    bus_to_is_dc=elm.bus_to.is_dc,
                    active_power_balance=P,
                    active_power_balance_used=P_used,
                    reactive_power_balance=Q,
                    reactive_power_balance_used=Q_used,
                    ignore_dc_from_reactive=True,
                    bus_dc_negative_index=None if elm.bus_dc_n is None else bus_dict[elm.bus_dc_n],
                )
                self.sys_block.add(mdl)

        # Populating HVDC init guess (similar to VSCs)
        for i, elm in enumerate(self.grid.get_hvdc()):
            if elm.rms_model.empty():
                if self.logger is not None:
                    self.logger.add_error("No RMS model",
                                          device_class=elm.device_type.value,
                                          device=elm.name)
                else:
                    pass
            else:
                mdl = elm.rms_model

                self.add_variables_to_compilation_dicts(elm, mdl)

                self.set_init_guess(mdl, VarPowerFlowReferenceType.Pf_hvdc,
                                    self.power_flow_results.Pf_hvdc[i] / self.grid.Sbase)

                self.set_init_guess(mdl, VarPowerFlowReferenceType.Pt_hvdc,
                                    self.power_flow_results.Pt_hvdc[i] / self.grid.Sbase)

                f = bus_dict[elm.bus_from]
                t = bus_dict[elm.bus_to]
                assemble_rms_mapped_power_references(
                    model=mdl,
                    bus_from_index=f,
                    bus_to_index=t,
                    bus_from_is_dc=elm.bus_from.is_dc,
                    bus_to_is_dc=elm.bus_to.is_dc,
                    active_power_balance=P,
                    active_power_balance_used=P_used,
                    reactive_power_balance=Q,
                    reactive_power_balance_used=Q_used,
                )
                self.sys_block.add(mdl)

        # initialize injections

        for elm in grid.get_vsc():

            if not elm.active:
                # The equipment was not registered in the first VSC pass.
                pass
            elif elm.rms_model.empty():
                if self.logger is not None:
                    self.logger.add_error("No RMS model",
                                          device_class=elm.device_type.value,
                                          device=elm.name)
                else:
                    pass
            else:

                # find init values for the variables of this model
                initialization_method: RmsInitializationMethod = select_rms_initialization_method(
                    configured_method=self.options.initialization_method,
                    mdl=elm.rms_model,
                    init_guess=self.init_guess,
                    uid2idx_vars=self._uid2idx_vars,
                )

                if initialization_method in (RmsInitializationMethod.Explicit, RmsInitializationMethod.ConsistentNewton):
                    # common initialization to integrate

                    # create constant parameters array
                    params_array: np.ndarray = np.zeros(
                        len(self._constant_parameters))  # array with the lenght of constant params
                    for param, const in elm.rms_model.parameters.items():
                        params_array[self._uid2idx_params[param.uid]] = const.value

                    diff_sys_vars: Dict[int, Var] = {diff_var.uid: diff_var for diff_var in
                                                     self._diff_vars}  # dictionary uid, var for diff_vars
                    rms_compiler_init = RMSCompiler(
                        variables=list(self.sys_vars.values()),
                        diff_vars=list(diff_sys_vars.values()),
                        v_params=self._variable_parameters,
                        c_params=self._constant_parameters,
                        compiler_names_dict=self._compiler_names_dict,
                        block_string_cache=self.get_block_string_cache(),
                        binding_names_memo=self._binding_names_memo,
                    )
                    compile_single_equation = build_rms_single_equation_compiler(
                        rms_compiler=rms_compiler_init,
                        source_id=(elm.rms_model.content_hash
                                   if self.get_block_string_cache() is not None else None),
                    )  # function to compile one equation

                    # New init_explicit_common path
                    explicit_initialization_result: ExplicitInitializationResult = init_explicit_common(
                        mdl=elm.rms_model,
                        sys_vars=self.sys_vars,
                        sys_diff_vars=diff_sys_vars,
                        variable_parameters=self._variable_parameters,
                        event_parameters_eqs=self._event_parameters_eqs0,
                        constant_parameters=self._constant_parameters,
                        event_param_init_dict=self.event_params_init_dict,
                        init_guess=self.init_guess,
                        diff_init_guess=diff_init_guess_common,
                        uid2idx_vars=self.uid2idx_vars,
                        uid2idx_diff=self._uid2idx_diff,
                        uid2idx_params=self._uid2idx_params,
                        uid2idx_event_params=self._uid2idx_event_params,
                        params_array=self._parameters_values,
                        compile_single_equation=compile_single_equation,
                        external_uid_values=self._get_explicit_external_uid_values(mdl=elm.rms_model),
                        verbose=bool(self.options.verbose > 0),
                        circular_init_report=self._circular_init_report,
                        device_name=elm.name,
                    )
                    if explicit_initialization_result.converged:
                        self.init_guess = explicit_initialization_result.init_guess
                        diff_init_guess_common = explicit_initialization_result.diff_init_guess
                    else:
                        raise RuntimeError(explicit_initialization_result.message)

                elif initialization_method == RmsInitializationMethod.PseudoTransient:
                    if isinstance(elm, InjectionParent):
                        self._seed_rms_input_initialization_from_single_bus_model(
                            mdl=elm.rms_model,
                            bus_model=elm.bus.rms_model,
                        )
                    elif isinstance(elm, BranchParent):
                        self._seed_rms_input_initialization_from_branch_bus_models(
                            mdl=elm.rms_model,
                            bus_from_model=elm.bus_from.rms_model,
                            bus_to_model=elm.bus_to.rms_model,
                        )

                    diff_sys_vars: Dict[int, Var] = {
                        diff_var.uid: diff_var for diff_var in self._diff_vars
                    }
                    rms_compiler_init = RMSCompiler(
                        variables=list(self.sys_vars.values()),
                        diff_vars=list(diff_sys_vars.values()),
                        v_params=self._variable_parameters,
                        c_params=self._constant_parameters,
                        compiler_names_dict=self._compiler_names_dict,
                        block_string_cache=self.get_block_string_cache(),
                        binding_names_memo=self._binding_names_memo,
                    )
                    compile_single_equation = build_rms_single_equation_compiler(
                        rms_compiler=rms_compiler_init,
                        source_id=(elm.rms_model.content_hash
                                   if self.get_block_string_cache() is not None else None),
                    )
                    self.init_guess, diff_init_guess_common = init_explicit_common(
                        mdl=elm.rms_model,
                        sys_vars=self.sys_vars,
                        sys_diff_vars=diff_sys_vars,
                        variable_parameters=self._variable_parameters,
                        event_parameters_eqs=self._event_parameters_eqs0,
                        constant_parameters=self._constant_parameters,
                        event_param_init_dict=self.event_params_init_dict,
                        init_guess=self.init_guess,
                        diff_init_guess=diff_init_guess_common,
                        uid2idx_vars=self.uid2idx_vars,
                        uid2idx_diff=self._uid2idx_diff,
                        uid2idx_params=self._uid2idx_params,
                        uid2idx_event_params=self._uid2idx_event_params,
                        params_array=self._parameters_values,
                        compile_single_equation=compile_single_equation,
                        external_uid_values=self._get_explicit_external_uid_values(mdl=elm.rms_model),
                        verbose=bool(self.options.verbose > 0),
                    )
                    pseudo_transient_guess: Dict[int, float] | None = _run_rms_model_pseudo_transient(
                        auto_fallback=self.options.initialization_method in (RmsInitializationMethod.Auto, RmsInitializationMethod.PseudoTransient),
                        mdl=elm.rms_model,
                        sys_vars=self.sys_vars,
                        variable_parameters=self._variable_parameters,
                        event_parameters_eqs=self._event_parameters_eqs0,
                        constant_parameters=self._constant_parameters,
                        init_guess=self.init_guess,
                        uid2idx_vars=self._uid2idx_vars,
                        uid2idx_params=self._uid2idx_params,
                        params_array=self._parameters_values,
                        uid2idx_event_params=self._uid2idx_event_params,
                        compiler_names_dict=self._compiler_names_dict,
                        alias_names_dict=self._alias_names_dict,
                        VARIABLE_PARAMS_NAME=self.VARIABLE_PARAMS_NAME,
                        TIME_NAME=self.TIME_NAME,
                        VARS_NAME=self.VARS_NAME,
                        DIFF_NAME=self.DIFF_NAME,
                        CONSTANT_PARAMS_NAME=self.CONSTANT_PARAMS_NAME,
                        dtau0=1e-4,
                        max_iter=max(500, int(self.options.max_iter)),
                        tol=min(1e-8, self.options.tolerance),
                        verbose=bool(self.options.verbose > 0),
                        sparse_solver_backend_provider=self.get_sparse_solver_backend_provider())
                    if pseudo_transient_guess is not None:
                        self.init_guess = pseudo_transient_guess
                    else:
                        # The explicit seed above already holds the device's declared start values.
                        self._device_initialization_fell_back = True

                else:
                    raise ValueError("Not implemented initialization method")
                # PF seeding already registered this canonical VSC model.
                # Initialization must not add a second procedural owner.

        injection_init_data = self.get_injection_init_data(bus_dict=bus_dict)

        for elm in grid.get_injection_devices_iter():
            if not self.injection_takes_part(elm):
                continue
            Sdev: complex = injection_init_data[elm.idtag]

            if elm.rms_model.empty():
                if self.logger is not None:
                    self.logger.add_error("No RMS model",
                                          device_class=elm.device_type.value,
                                          device=elm.name)
                else:
                    pass
            else:
                bus_index = bus_dict[elm.bus]

                # Static values must be resolved before parameter registration;
                # explicit initialization then sees physical values rather than
                # template defaults (notably for shunt conductance/susceptance).
                assign_static_api_object_mapping_for_device(
                    grid=self.grid,
                    device=elm,
                    mdl=elm.rms_model,
                    problem_mapping=self._static_parameters_values_mapping,
                    logger=self.logger,
                    t_idx=self.t_idx,
                    scn_idx=self.scn_idx,
                )
                self._seed_unresolved_generator_shell_from_power_flow(elm.rms_model, Sdev)

                self.add_variables_to_compilation_dicts(elm, elm.rms_model)
                register_rms_fmu_cs_device(self, elm, elm.rms_model)
                register_rms_fmu_me_device(self, elm, elm.rms_model)

                # Every injection must start from its own PF allocation. Using
                # aggregate Sbus at a DC bus would duplicate the complete net bus
                # power in every model connected to that bus.
                self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.P,
                                    Sdev.real)

                if elm.bus.is_dc:
                    # DC devices only require the active component of Sdev.
                    pass
                else:
                    self.set_init_guess(elm.rms_model, VarPowerFlowReferenceType.Q,
                                        Sdev.imag)

                    # Some physical sources expose both P/Q and Ir/Ii. Seed the
                    # redundant current coordinates from the same solved point
                    # so their identity equations hold before Newton starts.
                    has_current_real: bool = (
                        VarPowerFlowReferenceType.Ir
                        in elm.rms_model.external_mapping
                    )
                    has_current_imaginary: bool = (
                        VarPowerFlowReferenceType.Ii
                        in elm.rms_model.external_mapping
                    )
                    if has_current_real and has_current_imaginary:
                        current_real: float
                        current_imaginary: float
                        current_real, current_imaginary = rectangular_current_from_power(
                            power=complex(Sdev),
                            voltage=complex(self.power_flow_results.voltage[bus_index]),
                        )
                        self.set_init_guess(
                            elm.rms_model,
                            VarPowerFlowReferenceType.Ir,
                            current_real,
                        )
                        self.set_init_guess(
                            elm.rms_model,
                            VarPowerFlowReferenceType.Ii,
                            current_imaginary,
                        )
                    else:
                        pass

                k = bus_dict[elm.bus]
                assemble_rms_mapped_power_references(
                    model=elm.rms_model,
                    active_power_balance=P,
                    active_power_balance_used=P_used,
                    reactive_power_balance=Q,
                    reactive_power_balance_used=Q_used,
                    bus_index=k,
                    bus_is_dc=elm.bus.is_dc,
                )

                initialization_method: RmsInitializationMethod = select_rms_initialization_method(
                    configured_method=self.options.initialization_method,
                    mdl=elm.rms_model,
                    init_guess=self.init_guess,
                    uid2idx_vars=self._uid2idx_vars,
                )

                if initialization_method in (RmsInitializationMethod.Explicit, RmsInitializationMethod.ConsistentNewton):

                    if isinstance(elm, InjectionParent):
                        self._seed_rms_input_initialization_from_single_bus_model(mdl=elm.rms_model,
                                                                                  bus_model=elm.bus.rms_model)
                    elif isinstance(elm, BranchParent):
                        self._seed_rms_input_initialization_from_branch_bus_models(mdl=elm.rms_model,
                                                                                   bus_from_model=elm.bus_from.rms_model,
                                                                                   bus_to_model=elm.bus_to.rms_model)
                    else:
                        pass

                    # else:
                    # for common init explicit to integrate
                    diff_sys_vars: Dict[int, Var] = {diff_var.uid: diff_var for diff_var in self._diff_vars}
                    rms_compiler_init = RMSCompiler(
                        variables=list(self.sys_vars.values()),
                        diff_vars=list(diff_sys_vars.values()),
                        v_params=self._variable_parameters,
                        c_params=self._constant_parameters,
                        compiler_names_dict=self._compiler_names_dict,
                        block_string_cache=self.get_block_string_cache(),
                        binding_names_memo=self._binding_names_memo,
                    )
                    compile_single_equation = build_rms_single_equation_compiler(
                        rms_compiler=rms_compiler_init,
                        source_id=(elm.rms_model.content_hash
                                   if self.get_block_string_cache() is not None else None),
                    )

                    # New init_explicit_common path
                    explicit_initialization_result: ExplicitInitializationResult = init_explicit_common(
                        mdl=elm.rms_model,
                        sys_vars=self.sys_vars,
                        sys_diff_vars=diff_sys_vars,
                        variable_parameters=self._variable_parameters,
                        event_parameters_eqs=self._event_parameters_eqs0,
                        constant_parameters=self._constant_parameters,
                        event_param_init_dict=self.event_params_init_dict,
                        init_guess=self.init_guess,
                        diff_init_guess=diff_init_guess_common,
                        uid2idx_vars=self.uid2idx_vars,
                        uid2idx_diff=self._uid2idx_diff,
                        uid2idx_params=self._uid2idx_params,
                        uid2idx_event_params=self._uid2idx_event_params,
                        params_array=self._parameters_values,
                        compile_single_equation=compile_single_equation,
                        external_uid_values=self._get_explicit_external_uid_values(mdl=elm.rms_model),
                        verbose=bool(self.options.verbose > 0),
                        circular_init_report=self._circular_init_report,
                        device_name=elm.name,
                    )
                    if explicit_initialization_result.converged:
                        self.init_guess = explicit_initialization_result.init_guess
                        diff_init_guess_common = explicit_initialization_result.diff_init_guess
                    else:
                        raise RuntimeError(explicit_initialization_result.message)
                    # initialize variables with no init equation assigned
                    # run_rms_native_initialization(self, self.options)

                elif initialization_method == RmsInitializationMethod.PseudoTransient:
                    pseudo_transient_guess: Dict[int, float] | None = _run_rms_model_pseudo_transient(
                        auto_fallback=self.options.initialization_method in (RmsInitializationMethod.Auto, RmsInitializationMethod.PseudoTransient),
                        mdl=elm.rms_model,
                        sys_vars=self.sys_vars,
                        variable_parameters=self._variable_parameters,
                        event_parameters_eqs=self._event_parameters_eqs0,
                        constant_parameters=self._constant_parameters,
                        init_guess=self.init_guess,
                        uid2idx_vars=self._uid2idx_vars,
                        uid2idx_params=self._uid2idx_params,
                        params_array=self._parameters_values,
                        uid2idx_event_params=self._uid2idx_event_params,
                        compiler_names_dict=self._compiler_names_dict,
                        alias_names_dict=self._alias_names_dict,
                        VARIABLE_PARAMS_NAME=self.VARIABLE_PARAMS_NAME,
                        TIME_NAME=self.TIME_NAME,
                        VARS_NAME=self.VARS_NAME,
                        DIFF_NAME=self.DIFF_NAME,
                        CONSTANT_PARAMS_NAME=self.CONSTANT_PARAMS_NAME,
                        max_iter=self.options.max_iter,
                        tol=self.options.tolerance,
                        verbose=bool(self.options.verbose > 0),
                        sparse_solver_backend_provider=self.get_sparse_solver_backend_provider())
                    if pseudo_transient_guess is not None:
                        self.init_guess = pseudo_transient_guess
                    else:
                        # Start the device from its declared values; the system initialization settles it.
                        self._device_initialization_fell_back = True
                        fallback_result: ExplicitInitializationResult = self._initialize_device_explicitly(
                            elm=elm, diff_init_guess=diff_init_guess_common)
                        self.init_guess = fallback_result.init_guess
                        diff_init_guess_common = fallback_result.diff_init_guess

                # not implemented yet
                # elif self.options.initialization_method == RmsInitializationMethod.PseudoTransient:
                #     init_pseudo_transient(
                #         mdl=elm.rms_model,
                #         sys_vars=self.sys_vars,
                #         variable_parameters=self._variable_parameters,
                #         event_parameters_eqs=self._event_parameters_eqs0,
                #         constant_parameters=self._constant_parameters,
                #         init_guess=self.init_guess,
                #         uid2idx_vars=self._uid2idx_vars,
                #         uid2idx_params=self._uid2idx_params,
                #         uid2idx_event_params=self._uid2idx_event_params,
                #         compiler_names_dict=self._compiler_names_dict,
                #         alias_names_dict=self._alias_names_dict,
                #         VARIABLE_PARAMS_NAME=self.VARIABLE_PARAMS_NAME,
                #         TIME_NAME=self.TIME_NAME,
                #         VARS_NAME=self.VARS_NAME,
                #         DIFF_NAME=self.DIFF_NAME,
                #         CONSTANT_PARAMS_NAME=self.CONSTANT_PARAMS_NAME,
                #         dtau0=1e0,
                #         max_iter=1000,
                #         tol=1e-6
                #     )
                else:
                    raise ValueError("Not implemented initialization method")

                self.sys_block.add(elm.rms_model)

        total_init_explicit_time += time.perf_counter() - t0
        # print(f"\nTotal time explicit initialization: {total_init_explicit_time:.6f} seconds")
        if self.logger is not None:
            self.logger.add_info("Total time explicit initialization", value=total_init_explicit_time)
        else:
            pass
        if self.progress_signal is not None:
            self.progress_signal.emit(10)

        event_eq_by_uid: Dict[int, Expr | Const] = {
            ep.uid: eq for ep, eq in zip(self._variable_parameters, self._event_parameters_eqs0)
        }
        for i, ep in enumerate(self._runtime_all_parameters_source):
            if ep.uid in self._discrete_event_parameter_uids:
                pass
            else:
                runtime_eq = self._runtime_all_eqs_source[i]
                if isinstance(runtime_eq, Const) and runtime_eq.value is None and ep.uid in event_eq_by_uid:
                    self._runtime_all_eqs_source[i] = event_eq_by_uid[ep.uid]
                else:
                    pass

        for i, eq in enumerate(self._runtime_all_eqs_source):
            if eq is None or (isinstance(eq, Const) and eq.value is None):
                raise Exception(f"Runtime event parameter {self._runtime_all_parameters_source[i]} has None Value")

        # Keep runtime event-parameter sources aligned with explicit initialization
        # results. Explicit initialization resolves scalar event parameters by
        # replacing entries in ``_event_parameters_eqs0`` with ``Const(value)``.
        # Mirror those resolved constants into runtime sources so event-group
        # baselines and runtime arrays start from the same initialized values.
        for i, eq0 in enumerate(self._event_parameters_eqs0):
            if isinstance(eq0, Const) and eq0.value is not None:
                self._runtime_all_eqs_source[i] = Const(eq0.value)
                self.event_params_init_dict[self._variable_parameters[i].uid] = float(eq0.value)
            else:
                pass

        # PF contracts ideal connectors and leaves their individual transfers
        # unresolved. Recover those transfers after device initialization so
        # the restored bus objects satisfy their own nodal power balances.
        self._seed_ideal_connector_flows(P, Q)

        # print("start creating balance equations")
        # add the nodal balance equations
        # Legacy split VSC models expose terminal reactive power but no AC
        # angle input because their companion transformer/control model closes
        # the virtual AC node. A standalone VSC with ``Vat`` is connected to a
        # physical AC bus and therefore requires the normal P/Q bus balances.
        ac_virtual_buses = [
            elm.bus_to.idtag
            for elm in grid.get_vsc()
            if (
                elm.active
                and VarPowerFlowReferenceType.Qt in elm.rms_model.external_mapping
                and VarPowerFlowReferenceType.Vat not in elm.rms_model.external_mapping
            )
        ]
        # The template decides once how each bus is closed: its nodal balances, or, for an isolated or
        # de-energised bus, a zero-power bridge (capacitive DC) or the fixed-voltage boundary.
        closures: List[RmsBusClosure] = self.get_bus_closures(P_used, Q_used)
        for i, elm in enumerate(self.grid.buses):
            if closures[i] == RmsBusClosure.PoleSymmetry:
                # Negative pole of a floating DC pair: its balance repeats the positive pole's.
                self._algebraic_eqs.append(self.get_pole_symmetry_equation(elm))
                self._algebraic_eq_source_ids.append(None)
                self._replaced_pole_balances[elm] = P[i]
            elif closures[i] == RmsBusClosure.CapacitiveDcZeroPower or closures[i] == RmsBusClosure.FixedVoltage:
                if closures[i] == RmsBusClosure.CapacitiveDcZeroPower:
                    # With no connected power, Pbus=0 keeps the voltage state
                    # constant without leaving its algebraic bridge variable free.
                    self._algebraic_eqs.append(
                        build_dc_bus_nodal_power_equation(
                            bus_rms_model=elm.rms_model,
                            nodal_power_balance=Const(0.0),
                        )
                    )
                    self._algebraic_eq_source_ids.append(None)
                    if elm.get_active_at(self.t_idx, scn_idx=self.scn_idx):
                        if self.logger is not None:
                            self.logger.add_warning("Isolated active bus", device=elm.name, value=i)
                        else:
                            pass
                    else:
                        if self.logger is not None:
                            self.logger.add_info(
                                "Inactive capacitive DC bus retained at its initial voltage",
                                device=elm.name,
                            )
                        else:
                            pass
                else:
                    # An isolated bus, active (de-energized by topology) or not, retains voltage
                    # variables that need fixed-value residuals to keep the system square.
                    boundary_equations: List[Expr] = build_isolated_bus_boundary_equations(
                        bus=elm,
                        init_guess=self.init_guess,
                    )
                    if len(boundary_equations) > 0:
                        self._algebraic_eqs.extend(boundary_equations)
                        self._algebraic_eq_source_ids.extend(
                            None for equation in boundary_equations)
                        if self.logger is not None:
                            if elm.get_active_at(self.t_idx, scn_idx=self.scn_idx):
                                self.logger.add_warning("Isolated active bus", device=elm.name, value=i)
                            else:
                                self.logger.add_info(
                                    "Inactive isolated bus fixed at its initial voltage",
                                    device=elm.name,
                                )
                        else:
                            pass
                    else:
                        if self.logger is not None:
                            self.logger.add_error(
                                "Invalid RMS model for isolated bus",
                                device=elm.name,
                                value=i,
                            )
                        else:
                            pass
            else:
                if elm.is_dc:
                    self._algebraic_eqs.append(
                        build_dc_bus_nodal_power_equation(
                            bus_rms_model=elm.rms_model,
                            nodal_power_balance=P[i],
                        )
                    )
                    self._algebraic_eq_source_ids.append(None)
                else:
                    # Every AC terminal in MultiCircuit is a physical bus. A
                    # VSC voltage-control equation does not replace the bus's
                    # reactive-power balance, so both nodal residuals remain
                    # owned by the RMS assembler.
                    self._algebraic_eqs.append(Q[i])
                    self._algebraic_eq_source_ids.append(None)

                    # The active-power balance at the AC slack bus is the
                    # redundant equation associated with the global angle
                    # gauge.  Keep it in the physical DAE, but remember its
                    # exact Jacobian position so small-signal factorization can
                    # replace it with an angle-reference row.
                    if elm.is_slack and self._small_signal_reference_row is None:
                        _, _, voltage_angle = get_bus_rms_algebraic_vars(bus_rms_model=elm.rms_model)
                        if voltage_angle is not None:
                            algebraic_column: int = self._algebraic_vars.index(voltage_angle)
                            self._small_signal_reference_row = len(self._state_eqs) + len(self._algebraic_eqs)
                            self._small_signal_reference_column = len(self._state_vars) + algebraic_column
                        else:
                            if self.logger is not None:
                                self.logger.add_error("AC slack bus has no RMS voltage-angle variable",
                                                      device=elm.name)
                            else:
                                pass
                    self._algebraic_eqs.append(P[i])
                    self._algebraic_eq_source_ids.append(None)

        # print("created balance equations")

        self._runtime_all_parameters_source.append(self._external_time_parameter)
        self._runtime_all_eqs_source.append(Const(0.0))

        # Imported ``time()`` variables keep their source UIDs, while the RMS
        # runtime owns one typed parameter slot whose value is updated each step.
        self._variable_parameters.append(self._external_time_parameter)
        self._event_parameters_eqs0.append(Const(0.0))
        self._compiler_names_dict[self._external_time_parameter.uid] = (
            f"{self.VARIABLE_PARAMS_NAME}[{self._n_event_params}]"
        )
        self._alias_names_dict[self._external_time_parameter.uid] = (
            f"{self.VARIABLE_PARAMS_NAME}_{self._n_event_params}"
        )
        self._uid2idx_event_params[self._external_time_parameter.uid] = self._n_event_params
        self._n_event_params += 1
        self._bind_external_time_compiler_names()

        self._runtime_all_eqs_source0 = list(self._runtime_all_eqs_source)

        ##################### To be removed when order is preserved in the first part #############################

        self._state_algeb_vars = list(self.sys_vars.values())

        self._n_state = len(self._state_vars)
        self._n_alg = len(self._algebraic_vars)
        self._n_algebraic = len(self._algebraic_eqs)

        self._uid2idx_vars: Dict[int, int] = dict()

        self._uid2idx_diff: Dict[int, int] = dict()
        self._uid2idx_t: Dict[int, int] = dict()

        i = 0
        for v in self._state_vars:
            self._compiler_names_dict[v.uid] = f"{self.VARS_NAME}[{i}]"
            self._alias_names_dict[v.uid] = f"{self.VARS_NAME}_{i}"
            self._uid2idx_vars[v.uid] = i
            i += 1

        for v in self._algebraic_vars:
            self._compiler_names_dict[v.uid] = f"{self.VARS_NAME}[{i}]"
            self._alias_names_dict[v.uid] = f"{self.VARS_NAME}_{i}"
            self._uid2idx_vars[v.uid] = i
            i += 1

        for k, ep in enumerate(self._diff_vars):
            self._compiler_names_dict[ep.uid] = f"{self.DIFF_NAME}[{k}]"
            self._alias_names_dict[ep.uid] = f"{self.DIFF_NAME}_{k}"
            self._uid2idx_diff[ep.uid] = k

        self._compiler_names_dict[self._glob_time.uid] = self.TIME_NAME
        self._alias_names_dict[self._glob_time.uid] = self.TIME_NAME
        self._uid2idx_t[self._glob_time.uid] = 0

        for it, eq in enumerate(self._event_parameters_eqs0):
            if isinstance(eq, Const) and eq.value is None:
                raise Exception(f' Event parameter {self._variable_parameters[it]} has None Value')


    def _initialize_device_explicitly(self,
                                      elm: InjectionParent | BranchParent,
                                      diff_init_guess: Dict[int, float | int | complex | None]
                                      ) -> ExplicitInitializationResult:
        """Evaluate a device's declared initialization equations from its terminal seeds.

        Used when the device-wise pseudo-transient finds no equilibrium for the device alone: the declared values
        are a consistent-enough start for the whole-system pseudo-transient, as they are for a time simulation.

        :param elm: Injection or branch whose RMS model is initialized.
        :param diff_init_guess: Derivative seeds gathered so far, by UID.
        :return: The explicit initialization result; its values are used even when not every equation closed.
        """
        # Terminal voltages and powers come from the load flow, as in the explicit method.
        if isinstance(elm, InjectionParent):
            self._seed_rms_input_initialization_from_single_bus_model(mdl=elm.rms_model,
                                                                      bus_model=elm.bus.rms_model)
        elif isinstance(elm, BranchParent):
            self._seed_rms_input_initialization_from_branch_bus_models(mdl=elm.rms_model,
                                                                       bus_from_model=elm.bus_from.rms_model,
                                                                       bus_to_model=elm.bus_to.rms_model)
        else:
            pass
        diff_sys_vars: Dict[int, Var] = {diff_var.uid: diff_var for diff_var in self._diff_vars}
        rms_compiler_init: RMSCompiler = RMSCompiler(
            variables=list(self.sys_vars.values()),
            diff_vars=list(diff_sys_vars.values()),
            v_params=self._variable_parameters,
            c_params=self._constant_parameters,
            compiler_names_dict=self._compiler_names_dict,
            block_string_cache=self.get_block_string_cache(),
            binding_names_memo=self._binding_names_memo,
        )
        compile_single_equation = build_rms_single_equation_compiler(
            rms_compiler=rms_compiler_init,
            source_id=(elm.rms_model.content_hash if self.get_block_string_cache() is not None else None),
        )
        return init_explicit_common(
            mdl=elm.rms_model,
            sys_vars=self.sys_vars,
            sys_diff_vars=diff_sys_vars,
            variable_parameters=self._variable_parameters,
            event_parameters_eqs=self._event_parameters_eqs0,
            constant_parameters=self._constant_parameters,
            event_param_init_dict=self.event_params_init_dict,
            init_guess=self.init_guess,
            diff_init_guess=diff_init_guess,
            uid2idx_vars=self.uid2idx_vars,
            uid2idx_diff=self._uid2idx_diff,
            uid2idx_params=self._uid2idx_params,
            uid2idx_event_params=self._uid2idx_event_params,
            params_array=self._parameters_values,
            compile_single_equation=compile_single_equation,
            external_uid_values=self._get_explicit_external_uid_values(mdl=elm.rms_model),
            verbose=bool(self.options.verbose > 0),
            circular_init_report=self._circular_init_report,
            device_name=elm.name,
        )

    def _get_explicit_external_uid_values(self, mdl: Block) -> Dict[int, float]:
        """Bind imported external inputs and retain their exact runtime UIDs.

        :param mdl: Symbolic model whose explicit equations may consume time.
        :return: Startup values keyed by the exact imported variable UIDs.
        """
        external_uid_values: Dict[int, float] = build_explicit_external_uid_values(
            mdl=mdl,
            external_name_values=dict(((self.TIME_NAME, 0.0),)),
        )
        external_time_uid: int
        for external_time_uid in external_uid_values:
            self._external_time_uids.add(external_time_uid)
        return external_uid_values

    def _bind_external_time_compiler_names(self) -> None:
        """Route imported time UIDs through the typed RMS runtime parameter.

        :return: None.
        """
        external_time_index: int | None = self._uid2idx_event_params.get(
            self._external_time_parameter.uid,
            None,
        )
        if external_time_index is None:
            pass
        else:
            external_time_uid: int
            for external_time_uid in self._external_time_uids:
                self._compiler_names_dict[external_time_uid] = (
                    f"{self.VARIABLE_PARAMS_NAME}[{external_time_index}]"
                )
                self._alias_names_dict[external_time_uid] = (
                    f"{self.VARIABLE_PARAMS_NAME}_{external_time_index}"
                )

    def _refresh_startup_direct_algebraics(self) -> None:
        """Replay time-zero modes through DGS SVC controller algebraics."""
        direct: Dict[Var, Expr] = dict()
        collect_direct_algebraic_initializers(self.sys_block, direct)
        startup_uids: Set[int] = set()
        for device in self.grid.get_static_generators():
            model = device.rms_model
            if model is None:
                continue
            blocks = model.get_all_blocks()
            if not any(block.name == "svc_RSVC" for block in blocks):
                continue
            for block in blocks:
                startup_uids.update(var.uid for var in block.algebraic_vars)
        if not startup_uids:
            return

        preserved_uids: Set[int] = set()
        for block in self.sys_block.get_all_blocks():
            preserved_uids.update(var.uid for var in block.state_vars)
            preserved_uids.update(var.uid for var in block.init_eqs)
            preserved_uids.update(
                var.uid for var in block.external_mapping.values()
                if isinstance(var, Var)
            )

        assignments: Dict[int, Tuple[Var, Expr]] = {
            var.uid: (var, expression)
            for var, expression in direct.items()
            if var.uid in startup_uids and var.uid in self.uid2idx_vars
            and var.uid not in preserved_uids
        }
        successors: Dict[int, List[int]] = {uid: list() for uid in assignments}
        indegree: Dict[int, int] = {uid: 0 for uid in assignments}
        dependencies_by_uid: Dict[int, Set[int]] = dict()
        for target_uid, (_, expression) in assignments.items():
            dependencies: Set[int] = {
                var.uid for var in expression.get_vars()
                if var.uid in assignments
            }
            dependencies_by_uid[target_uid] = dependencies
            indegree[target_uid] = len(dependencies)
            for dependency_uid in dependencies:
                successors[dependency_uid].append(target_uid)

        ready: List[int] = [uid for uid, count in indegree.items() if count == 0]
        order: List[int] = list()
        position = 0
        while position < len(ready):
            current_uid = ready[position]
            position += 1
            order.append(current_uid)
            for successor_uid in successors[current_uid]:
                indegree[successor_uid] -= 1
                if indegree[successor_uid] == 0:
                    ready.append(successor_uid)

        values = self.get_x0()
        updated_uids: Set[int] = set()
        for _ in range(4):
            previous_values = values.copy()
            previous_parameters = self._variable_parameters_values.copy()
            self.update_variable_params(t=0.0, x_snapshot=values, scheduled_t=0.0)
            bindings: Dict[int, float] = {
                uid: float(values[index]) for uid, index in self.uid2idx_vars.items()
            }
            bindings.update({
                uid: float(self._variable_parameters_values[index])
                for uid, index in self.uid2idx_event_params.items()
            })
            bindings.update({
                uid: float(self._parameters_values[index].value)
                for uid, index in self.uid2idx_params.items()
            })
            failed_uids: Set[int] = set()
            for target_uid in order:
                if dependencies_by_uid[target_uid] & failed_uids:
                    failed_uids.add(target_uid)
                    continue
                _, expression = assignments[target_uid]
                try:
                    value = float(expression.eval_uid(bindings))
                except (ArithmeticError, ValueError, TypeError):
                    failed_uids.add(target_uid)
                    continue
                if np.isfinite(value):
                    values[self.uid2idx_vars[target_uid]] = value
                    bindings[target_uid] = value
                    updated_uids.add(target_uid)
                else:
                    failed_uids.add(target_uid)
            if (np.array_equal(values, previous_values)
                    and np.array_equal(self._variable_parameters_values, previous_parameters)):
                break

        for uid in updated_uids:
            self.init_guess[uid] = float(values[self.uid2idx_vars[uid]])

    def _seed_unresolved_generator_shell_from_power_flow(self, model: Block, injection: complex) -> None:
        """Use the solved P/Q allocation for a fixed ElmSym fallback shell."""
        for block in model.get_all_blocks():
            if block.name != "DGS unresolved ElmSym fixed injection RMS shell":
                continue
            for key, value in (
                    (ParamPowerFlowReferenceType.generator_p_pu, injection.real),
                    (ParamPowerFlowReferenceType.generator_q_pu, injection.imag)):
                target = block.api_obj_mapping.get(key)
                if target is not None and target in block.event_dict:
                    self._static_parameters_values_mapping[target] = Const(float(value))

    def set_events_group(self, rms_events_group: RmsEventsGroup):
        """
        add events modifying values of event_parameters equations
        :param rms_events_group:
        :return:
        """
        same_group_requested: bool

        if self._active_events_group is None:
            same_group_requested = rms_events_group is None and len(self._scheduled_mode_events) > 0
        elif rms_events_group is None:
            same_group_requested = False
        else:
            same_group_requested = self._active_events_group.idtag == rms_events_group.idtag

        if same_group_requested and self.is_initialized():
            # A caller may append an event to the already selected group.
            if self._deenergised_buses:
                self._get_rms_events_for_group(rms_events_group)
            else:
                pass
            return
        else:
            pass
        selected_events: List[RmsEvent] = self._get_rms_events_for_group(rms_events_group)
        # Preparing another group invalidates the previous runtime certificate.
        self._is_initialized: bool = False

        active_runtime_eqs: List[Expr | Const]
        scheduled_mode_events: Dict[int, List[Tuple[float, float, bool]]]
        active_runtime_eqs, scheduled_mode_events = self._route_rms_events(selected_events)

        active_runtime_eqs = self._freeze_runtime_state_references(active_runtime_eqs)

        self._runtime_all_eqs_source = active_runtime_eqs
        self._scheduled_mode_events = scheduled_mode_events

        # The active runtime equations must replace the current event-parameter
        # equations before recompilation. Otherwise the JIT event-parameter
        # function is rebuilt from the original baseline expressions and ramp
        # transitions collapse back to the pre-event constant or step value.
        self._event_parameters_eqs = list(active_runtime_eqs)

        self._rebuild_runtime_parameter_partition()
        self._bind_external_time_compiler_names()
        self._initialize_mode_event_state()
        self._initialize_procedural_logic_updater()
        self._validate_deferred_mode_parameter_sources()
        report_events_overridden_by_procedural_logic(
            selected_events, self._uid2idx_event_params,
            tuple() if self._procedural_logic_updater is None
            else self._procedural_logic_updater.get_output_parameter_indices(),
            self.logger)

        if self.get_variable_parameter_number() > 0:
            self._variable_parameters_values = np.ones(self.get_variable_parameter_number(), dtype=np.float64)
        else:
            self._variable_parameters_values = np.zeros(0, dtype=np.float64)

        # --------------------------------------------------------------------------------------------------------------
        # Compile RHS and Jacobian using JIT Compiler adaptation
        # --------------------------------------------------------------------------------------------------------------
        timings = dict()
        # print("Compiling RMS using JIT Native Compiler...")
        t0 = _tic()
        rms_compiler = RMSCompiler(
            variables=self._state_algeb_vars,
            diff_vars=self._diff_vars,
            v_params=self._variable_parameters,
            c_params=self._constant_parameters,
            compiler_names_dict=self._compiler_names_dict,
            block_string_cache=self.get_block_string_cache(),
            binding_names_memo=self._binding_names_memo,
        )
        timings["Compiler Setup"] = _toc(t0)

        t0 = _tic()
        self._derivative_fn = rms_compiler.compile_derivative_fn(self._uid2idx_vars)
        timings["SymbolicDerivative"] = _toc(t0)

        t0 = _tic()
        self._event_params_fn = rms_compiler.compile_event_params_fn(
            eqs=self._event_parameters_eqs,
            alias_names_dict=self._alias_names_dict,
            EVENT_PARAMS_NAME=self.VARIABLE_PARAMS_NAME,
            TIME_NAME=self.TIME_NAME,
        )
        timings["Event parameters"] = _toc(t0)

        t0 = _tic()
        self._rhs_algeb_fn = rms_compiler.compile_rhs(
            self._algebraic_eqs, "rhs_algeb", self._algebraic_eq_source_ids)
        timings["RHS algebraic"] = _toc(t0)

        if len(self._state_eqs) != 0:
            t0 = _tic()
            self._rhs_state_fn = rms_compiler.compile_rhs(
                self._state_eqs, "rhs_state", self._state_eq_source_ids)
            timings["RHS state"] = _toc(t0)

            t0 = _tic()
            self._j11_fn = rms_compiler.compile_sparse_jacobian(
                self._state_eqs, self._state_vars, "j11", independent_partials=True,
                source_ids=self._state_eq_source_ids)
            timings["J11 (dF/dx)"] = _toc(t0)
            self._fx_ct_fn = self._j11_fn

            t0 = _tic()
            self._j12_fn = rms_compiler.compile_sparse_jacobian(
                self._state_eqs, self._algebraic_vars, "j12", independent_partials=True,
                source_ids=self._state_eq_source_ids)
            timings["J12 (dF/dy)"] = _toc(t0)
            self._fy_ct_fn = self._j12_fn

            t0 = _tic()
            self._j21_fn = rms_compiler.compile_sparse_jacobian(
                self._algebraic_eqs, self._state_vars, "j21", independent_partials=True,
                source_ids=self._algebraic_eq_source_ids)
            timings["J21 (dG/dx)"] = _toc(t0)
            self._gx_ct_fn = self._j21_fn

            t0 = _tic()
            self._j22_fn = rms_compiler.compile_sparse_jacobian(
                self._algebraic_eqs, self._algebraic_vars, "j22", independent_partials=True,
                source_ids=self._algebraic_eq_source_ids)
            timings["J22 (dG/dy)"] = _toc(t0)
            self._gy_ct_fn = self._j22_fn

        else:
            t0 = _tic()
            self._j22_fn = rms_compiler.compile_sparse_jacobian(
                self._algebraic_eqs, self._algebraic_vars, "j22", independent_partials=True,
                source_ids=self._algebraic_eq_source_ids)
            timings["J22 only (no states)"] = _toc(t0)
            self._gy_ct_fn = self._j22_fn

        if self._diff_vars:
            t0 = _tic()
            self._j13_fn = rms_compiler.compile_sparse_jacobian(
                self._state_eqs, self._diff_vars, "j13", independent_partials=True,
                source_ids=self._state_eq_source_ids)
            self._j23_fn = rms_compiler.compile_sparse_jacobian(
                self._algebraic_eqs, self._diff_vars, "j23", independent_partials=True,
                source_ids=self._algebraic_eq_source_ids)
            self._raw_partial_fns = (self._j11_fn, self._j12_fn, self._j13_fn,
                                     self._j21_fn, self._j22_fn, self._j23_fn)
            timings["Derivative Jacobian partials"] = _toc(t0)
        else:
            self._raw_partial_fns = None

        # The problem owns cache lifetime, so one flush covers every compiler helper.
        self.flush_block_string_cache()

        if self.options.verbose > 0:
            print(f"Model compiled with {self._n_vars} variables")
            print("\nCompilation timing summary:")
            for k, v in timings.items():
                print(f"  {k:30s}: {v:8.4f} s")
            print(f"\nTotal JIT compile time: {sum(timings.values()):.4f} s")

        variable_parameters_init = np.ones(self.get_variable_parameter_number())

        if self._event_params_fn is None:
            self._variable_parameters_values = variable_parameters_init
        else:
            self._variable_parameters_values = self._event_params_fn(variable_parameters_init, 0.0)
        self._mode_runtime_initialized_uids = set()
        if self.get_all_vars_number() > 0 and self.get_variable_parameter_number() > 0:
            self._initialize_latched_mode_defaults(t=0.0, x=self.get_x0())

        self._constant_params = np.array([const.value for const in self._parameters_values])

        # Both RMS update paths must share the same isolated runtime state.
        self._block_boundary_updater = self._procedural_logic_updater
        self._refresh_startup_direct_algebraics()

        if self.options.verbose > 0:
            print(f"\nTotal compile time: {sum(timings.values()):.4f} s")

        # we mark the problem as ready for simulation
        if self.options.initialization_method in (
                RmsInitializationMethod.ConsistentNewton, RmsInitializationMethod.Auto,
                RmsInitializationMethod.PseudoTransient):
            # Local PTC success does not certify the assembled network. Reuse
            # the global owner only after the final replay/latch snapshot.
            # Record the completed replay/latch snapshot in its existing UID owner.
            # Discrete start-up logic (flip-flops, fixed samples) latches from the signals at t = 0, so it can only
            # be decided at the solved point. Solve, re-initialize the logic there as the simulation will, and solve
            # again while any latch changes.
            max_latch_rounds: int = 5
            latch_round: int = 0
            latches_settled: bool = False
            while not latches_settled:
                latch_round += 1
                initial_parameter: Var
                for initial_parameter in self._variable_parameters:
                    self.event_params_init_dict[initial_parameter.uid] = float(
                        self._variable_parameters_values[self._uid2idx_event_params[initial_parameter.uid]])
                recorded_parameter_values: Dict[int, float | int | complex | None] = dict(self.event_params_init_dict)
                consistency_converged: bool = run_rms_consistent_initialization(
                    problem=self, options=self.options, logger=self.logger,
                    sparse_solver_backend_provider=self.get_sparse_solver_backend_provider(),
                    anchors_are_consistent=not self._device_initialization_fell_back)
                if consistency_converged:
                    # The whole-system stage also solves memory outputs (a lastvalue equals its input at a steady
                    # state) and records them here. The reset before a simulation rebuilds every runtime parameter
                    # from its declared start, which would undo that, so each solved value becomes a mode start.
                    parameter_uid: int
                    for parameter_uid, solved_value in self.event_params_init_dict.items():
                        if (isinstance(solved_value, (int, float))
                                and recorded_parameter_values.get(parameter_uid, None) != solved_value):
                            self._mode_runtime_expression_by_uid[parameter_uid] = Const(float(solved_value))
                        else:
                            pass
                else:
                    raise RuntimeError("RMS Auto consistent initialization did not converge")

                # Re-initialize the runtime logic at the solved point exactly as the simulation start does.
                solved_parameters: Vec = np.asarray(self._variable_parameters_values, dtype=np.float64).copy()
                self.reset_boundary_update_state(0.0)
                started_parameters: Vec = np.asarray(self._variable_parameters_values, dtype=np.float64)
                if np.allclose(started_parameters, solved_parameters, rtol=1.0e-9, atol=1.0e-12):
                    latches_settled = True
                elif latch_round >= max_latch_rounds:
                    raise RuntimeError("RMS start-up logic latches did not settle at the consistent initial point")
                else:
                    # A latch changed: the solved point belongs to other modes, so it is solved again with them.
                    pass
        else:
            pass
        # A failed new group must remain retryable instead of looking accepted.
        self._active_events_group = rms_events_group
        self._refresh_aligned_event_times()
        self.set_initialize_flag()

    def _set_manufacturer_native_runtime_session(
            self,
            runtime_session: ManufacturerNativeRuntimeSessionProtocol | None,
    ) -> None:
        """Install the driver-owned RMS native session in the procedural updater.

        :param runtime_session: Event-group session, or ``None`` to detach it.
        :return: None.
        """
        self._manufacturer_native_runtime_session = runtime_session
        self._initialize_procedural_logic_updater()
        self._block_boundary_updater = self._procedural_logic_updater

    def resolve_manufacturer_native_boundary(self, t: float, x: Vec) -> None:
        """Commit procedural assignments and native controllers after an accepted RMS step.

        :param t: Accepted RMS boundary time.
        :param x: Accepted state and algebraic vector.
        :return: None.
        """
        updater: BlockProceduralLogicUpdater | None = self._block_boundary_updater
        if updater is not None:
            if self._constant_params is None:
                constant_params: Vec = np.zeros(0, dtype=float)
            else:
                constant_params = self._constant_params
            full_params: Vec = np.concatenate((self._variable_parameters_values.copy(), constant_params))
            updater.commit_boundary(float(t), x, full_params)
            self._variable_parameters_values[:] = full_params[:self.get_variable_parameter_number()]
        else:
            pass

    def locate_condition_change(self, t_prev: float, t_curr: float, x_prev: Vec, x_new: Vec,
                                time_tolerance: float) -> bool:
        """Locate where the procedural logic conditions changed inside a converged step.

        A threshold crossing inside the step becomes a forced event time just past
        it, so the caller solves the step again up to there and the procedural
        logic is refreshed right after the crossing.

        :param t_prev: Time of the accepted point at the start of the step.
        :param t_curr: Time at the end of the step.
        :param x_prev: Accepted solution at the start of the step.
        :param x_new: Converged solution at the end of the step.
        :param time_tolerance: Time (s) placed between a crossing and its step boundary.
        :return: True when the step must be solved again.
        """
        updater: BlockProceduralLogicUpdater | None = self._block_boundary_updater
        if updater is None:
            return False
        else:
            if self._constant_params is None:
                constant_params: Vec = np.zeros(0, dtype=float)
            else:
                constant_params = self._constant_params
            # Procedural expressions index runtime and constant parameters in one vector.
            full_params: Vec = np.concatenate((self._variable_parameters_values, constant_params))
            return updater.locate_condition_change(
                float(t_prev), float(t_curr), x_prev, x_new, full_params, time_tolerance)

    def get_forced_event_times(self) -> list[float]:
        """Return aligned parameter events and clock-driven controller crossings."""
        event_times: set[float] = {
            float(event.time) for event in self._get_rms_events_for_group(self._active_events_group)
            if event.force_step_alignment
        }
        return sorted(event_times | self._clock_boundaries)

    def _rebuild_procedural_expression_compiler(self) -> None:
        """Snapshot finalized RMS indexes and constants before procedural binding.

        :return: None.
        """
        # Event groups can reorder runtime parameters, so kernels must use a fresh snapshot.
        self._procedural_expression_compiler = ProceduralExpressionCompiler(
            state_map=self._uid2idx_vars,
            runtime_map=self._uid2idx_event_params,
            constant_map=self._uid2idx_params,
            constant_values=self._parameters_values,
            global_time_uid=self._glob_time.uid,
        )

    def get_procedural_expression_compiler(self) -> ProceduralExpressionCompiler:
        """Return the RMS compiler shared by fused and standalone evaluators.

        :return: Compiler bound to the current RMS parameter layout.
        """
        # Direct bindings also need a compiler when no event group has been installed.
        if self._procedural_expression_compiler is None:
            self._rebuild_procedural_expression_compiler()
        else:
            pass
        assert self._procedural_expression_compiler is not None
        return self._procedural_expression_compiler

    def _initialize_procedural_logic_updater(self) -> None:
        """Build solver-owned procedural state without binding model entries.

        :return: None.
        """
        # Finalize compiler snapshots before binding kernels to runtime indexes.
        self._rebuild_procedural_expression_compiler()
        # Connections have already been resolved. Use their shared UIDs to
        # follow clock helpers across block boundaries without reading stale algebraics.
        direct_algebraics: Dict[Var, Expr] = dict()
        collect_direct_algebraic_initializers(self.sys_block, direct_algebraics)
        # DGS comparator limits can be runtime event parameters. Only register a
        # fixed crossing if the active group leaves the parameter constant.
        clock_parameters: Dict[int, Const | None] = dict()
        parameter: Var
        equation: Expr
        for parameter, equation in zip(self._runtime_continuous_parameters, self._runtime_continuous_eqs):
            if parameter.uid in self._continuous_event_parameter_uids:
                clock_parameters[parameter.uid] = (
                    equation if isinstance(equation, Const)
                    and parameter.uid not in self._continuous_runtime_events else None
                )
            else:
                pass
        self._clock_boundaries.clear()
        self._procedural_logic_updater = build_boundary_updater_from_block(
            problem=self,
            expression_mode=ProceduralExpressionMode.Compiled,
            runtime_session=self._manufacturer_native_runtime_session,
            model_mode=2 if self._manufacturer_native_runtime_session is not None else None,
            direct_algebraics=direct_algebraics,
            clock_parameters=clock_parameters,
            clock_boundaries=self._clock_boundaries,
        )

    def _validate_deferred_mode_parameter_sources(self) -> None:
        """Reject null RMS modes that have no startup value owner.

        A ``Const(None)`` mode is valid only when explicit/API initialization
        supplied a scalar seed or a bound procedural entry owns its runtime
        slot. This prevents an unresolved declaration from silently becoming
        zero while preserving historical files whose mode has a real owner.

        :return: None.
        """
        parameter_uid: int
        expression: Expr | Const
        for parameter_uid, expression in self._mode_runtime_expression_by_uid.items():
            if isinstance(expression, Const) and expression.value is None:
                parameter_index: int | None = self._uid2idx_event_params.get(parameter_uid, None)
                seeded_value: float | int | complex | None = self.event_params_init_dict.get(
                    parameter_uid,
                    None,
                )
                has_procedural_owner: bool = (
                    parameter_index is not None
                    and self._procedural_logic_updater is not None
                    and parameter_index in self._procedural_logic_updater.get_output_parameter_indices()
                )
                if seeded_value is not None or has_procedural_owner:
                    pass
                else:
                    raise ValueError(
                        "Unresolved RMS mode parameter "
                        + f"uid={parameter_uid}: Const(None) has no API, explicit or procedural source."
                    )
            else:
                pass

    def _expression_references_system_vars(self, expression: Expr | Const) -> bool:
        if isinstance(expression, Const):
            return False

        try:
            vars_in_expr: List[Var] = get_expression_vars(expression)
        except Exception:
            return False

        for var in vars_in_expr:
            if var.uid in self._uid2idx_vars:
                return True

        return False

    @property
    def boundary_update(self):
        return self

    def _freeze_runtime_state_references(self, runtime_eqs: List[Expr | Const]) -> List[Expr | Const]:
        uid_bindings: Dict[int, float] = dict()

        for uid, value in self.init_guess.items():
            if value is None:
                continue
            try:
                value_real = float(np.real(value))
            except Exception:
                continue
            if np.isfinite(value_real):
                uid_bindings[int(uid)] = value_real

        for parameter, equation in zip(self._runtime_all_parameters_source, runtime_eqs):
            if not isinstance(parameter, Var):
                continue
            if isinstance(equation, Const) and equation.value is not None:
                try:
                    value = float(equation.value)
                except Exception:
                    continue
                if np.isfinite(value):
                    uid_bindings[parameter.uid] = value

        frozen_eqs: List[Expr | Const] = list(runtime_eqs)
        for i, equation in enumerate(runtime_eqs):
            if not isinstance(equation, Expr) or isinstance(equation, Const):
                continue

            expr_vars = get_expression_vars(equation)
            if not any(isinstance(v, Var) and v.uid in self._uid2idx_vars for v in expr_vars):
                continue
            if not all(isinstance(v, Var) and v.uid in uid_bindings for v in expr_vars):
                continue

            try:
                value = float(eval_expr_uid(equation, uid_bindings))
            except Exception:
                continue
            if np.isfinite(value):
                frozen_eqs[i] = Const(value)

        return frozen_eqs

    def _evaluate_runtime_expression_with_state(self, expression: Expr | Const, params: Vec, x: Vec, t: float) -> float:
        if isinstance(expression, Const):
            if expression.value is None:
                return 0.0
            else:
                return float(expression.value)

        if isinstance(expression, Var):
            if (
                    expression.uid == self._glob_time.uid
                    or expression.uid in self._external_time_uids
            ):
                return float(t)

            if expression.uid in self._uid2idx_event_params:
                runtime_idx = self._uid2idx_event_params[expression.uid]
            else:
                runtime_idx = None
            if runtime_idx is not None:
                return float(params[runtime_idx])

            if expression.uid in self._uid2idx_params:
                const_idx = self._uid2idx_params[expression.uid]
            else:
                const_idx = None
            if const_idx is not None:
                return float(self._parameters_values[const_idx].value)

            if expression.uid in self._uid2idx_vars:
                var_idx = self._uid2idx_vars[expression.uid]
            else:
                var_idx = None
            if var_idx is not None:
                return float(x[var_idx])

            raise KeyError(
                f"RMS runtime expression variable '{expression.name}' "
                + f"(uid={expression.uid}) is not registered."
            )

        uid_bindings: Dict[int, float] = dict()

        for uid, idx in self._uid2idx_event_params.items():
            uid_bindings[uid] = float(params[idx])

        for uid, idx in self._uid2idx_params.items():
            uid_bindings[uid] = float(self._parameters_values[idx].value)

        for uid, idx in self._uid2idx_vars.items():
            uid_bindings[uid] = float(x[idx])

        uid_bindings[self._glob_time.uid] = float(t)
        external_time_uid: int
        for external_time_uid in self._external_time_uids:
            uid_bindings[external_time_uid] = float(t)

        try:
            result: float = float(expression.eval_uid(uid_bindings))
        except (KeyError, TypeError, ValueError) as evaluation_error:
            raise ValueError(
                "RMS mode initialization expression could not be evaluated "
                + f"at t={float(t):g}: {expression}"
            ) from evaluation_error
        return result

    def _update_dynamic_mode_defaults(self, t: float, x: Vec, params: Vec) -> None:
        for uid, expression in self._mode_runtime_expression_by_uid.items():
            if uid in self._scheduled_mode_events and len(self._scheduled_mode_events[uid]) > 0:
                pass
            else:
                if uid in self._mode_runtime_initialized_uids:
                    pass
                else:
                    if uid in self._uid2idx_event_params:
                        runtime_idx = self._uid2idx_event_params[uid]
                    else:
                        runtime_idx = None

                    if runtime_idx is None:
                        pass
                    elif isinstance(expression, Const) and expression.value is None:
                        # A null mode declaration is a provisional seed owned by
                        # procedural logic. Preserve it until the startup pass.
                        self._mode_runtime_initialized_uids.add(uid)
                    else:
                        params[runtime_idx] = self._evaluate_runtime_expression_with_state(expression, params, x, t)
                        self._mode_runtime_initialized_uids.add(uid)

    def _initialize_latched_mode_defaults(self, t: float, x: Vec) -> None:
        if self._variable_parameters_values is None:
            return

        self._update_dynamic_mode_defaults(
            t=float(t),
            x=x,
            params=self._variable_parameters_values,
        )

    def reset_boundary_update_state(self, t0: float = 0.0) -> None:
        if self.get_variable_parameter_number() > 0 and self._event_params_fn is not None:
            self._variable_parameters_values = self._event_params_fn(np.ones(self.get_variable_parameter_number()),
                                                                     float(t0))
            self._variable_parameters_values = self.def_event_params_fn(self._variable_parameters_values, float(t0))
        else:
            self._variable_parameters_values = np.zeros(0, dtype=np.float64)

        self._mode_event_cursor = dict()
        self._initialize_mode_event_state()
        self._mode_runtime_initialized_uids = set()

        if self._procedural_logic_updater is not None:
            self._procedural_logic_updater.reset()
        else:
            pass

        if self.get_all_vars_number() > 0 and self.get_variable_parameter_number() > 0:
            self._initialize_latched_mode_defaults(t=float(t0), x=self.get_x0())
        else:
            pass

        if self._procedural_logic_updater is not None:
            if self._constant_params is None:
                constant_params: Vec = np.zeros(0, dtype=float)
            else:
                constant_params = self._constant_params
            full_params: Vec = np.concatenate((self._variable_parameters_values.copy(), constant_params))
            self._procedural_logic_updater.initialize_modes(
                t=float(t0),
                x=self.get_x0(),
                params=full_params,
            )
            self._variable_parameters_values[:] = full_params[:self.get_variable_parameter_number()]
        else:
            pass

    def update_variable_params(self,
                               t: float,
                               x_snapshot: Optional[Vec] = None,
                               scheduled_t: float | None = None) -> None:
        """
        Update the variable parameters. Continuous runtime parameters are re-evaluated,
        while retained mode parameters are left untouched unless updated by boundary
        logic.

        The RMS implicit solve needs two distinct time views. Continuous ramp-like
        parameters must be evaluated at the current local target time so the
        nonlinear solve sees the interpolated value inside the step. Historical
        scheduled step events, however, must keep the pre-event value on the
        sample aligned with the event instant and only latch afterwards. The
        optional ``scheduled_t`` argument therefore lets the caller decouple the
        continuous symbolic evaluation time from the scheduled event boundary
        time without duplicating the update logic.

        :param t: Continuous symbolic evaluation time.
        :param x_snapshot: Current state snapshot used by boundary logic.
        :param scheduled_t: Optional time used by scheduled step logic.
        :return: None.
        """
        scheduled_time: float

        if scheduled_t is None:
            scheduled_time = float(t)
        else:
            scheduled_time = float(scheduled_t)

        if self._event_params_fn is None:
            raise ValueError("_event_params_fn is None")
        else:
            variable_parameters_values = self.def_event_params_fn(self._variable_parameters_values, t)
            self._apply_scheduled_mode_events(scheduled_time, variable_parameters_values)

        self._variable_parameters_values = variable_parameters_values

        external_time_index: int | None = self._uid2idx_event_params.get(
            self._external_time_parameter.uid,
            None,
        )
        if external_time_index is None:
            pass
        else:
            self._variable_parameters_values[external_time_index] = float(t)

        # Preserve the established public contract for catalog and solver
        # callers. The procedural entries own their retention semantics, while
        # memoryless entries must see every supplied nonlinear state snapshot.
        if self._block_boundary_updater is not None and x_snapshot is not None:
            if self._constant_params is None:
                constant_params: Vec = np.zeros(0, dtype=float)
            else:
                constant_params = self._constant_params

            full_params: Vec = np.concatenate((self._variable_parameters_values.copy(), constant_params))
            self._block_boundary_updater.update(float(t), x_snapshot, full_params)
            self._variable_parameters_values[:] = full_params[:self.get_variable_parameter_number()]
        else:
            pass

    def get_static_state_matrix(self, x: Vec, dx: Vec) -> Csc:
        """
        Build the sparse static Jacobian used by small-signal analysis.

        Keeping the component Jacobians sparse avoids allocating the complete
        augmented matrix as a dense array before the sparse eigensolver starts.

        :param x: State and algebraic variable values.
        :param dx: Differential variable values.
        :return: Static Jacobian in compressed sparse-column format.
        """
        number_of_states: int = self.get_states_number()

        if number_of_states == 0:
            # A purely algebraic problem only contributes its algebraic block.
            algebraic_jacobian: Csc = as_csc(self.get_j22(x, dx, 1.0e15))
            return algebraic_jacobian
        else:
            # Preserve sparsity while assembling the differential-algebraic
            # block matrix.  Power-system Jacobians are sparse by construction.
            state_jacobian: Csc = as_csc(self.get_j11(x, dx, 1.0e10))
            state_to_algebraic_jacobian: Csc = as_csc(self.get_j12(x, dx, 1.0e10))
            algebraic_to_state_jacobian: Csc = as_csc(self.get_j21(x, dx, 1.0e10))
            algebraic_jacobian: Csc = as_csc(self.get_j22(x, dx, 1.0e15))
            return csc_stack_2x2(
                state_jacobian,
                state_to_algebraic_jacobian,
                algebraic_to_state_jacobian,
                algebraic_jacobian,
            )

    def get_small_signal_reference_indices(self) -> tuple[int, int] | None:
        """
        Return the Jacobian row and column that define the AC angle reference.

        The recorded row is the redundant active-power balance of the slack
        bus, while the column is that bus's RMS voltage-angle variable.

        :return: Augmented-Jacobian reference indices, or ``None`` when absent.
        """
        if (self._small_signal_reference_row is not None
                and self._small_signal_reference_column is not None):
            return self._small_signal_reference_row, self._small_signal_reference_column
        else:
            return None

    def update(self, t: float, x: Vec, params: Vec) -> None:
        """Apply one RMS target-boundary update to retained runtime modes.

        :param t: Target solver-boundary time.
        :param x: Accepted state and algebraic snapshot.
        :param params: Mutable full parameter vector.
        :return: None.
        """
        self._update_dynamic_mode_defaults(t=t, x=x, params=params)
        if self._block_boundary_updater is not None:
            self._block_boundary_updater.update(t=t, x=x, params=params)
        else:
            pass
        self._variable_parameters_values[:] = params[: len(self._variable_parameters)]

    def _register_event_parameter_for_block(
            self,
            elm: ALL_DEV_TYPES,
            mdl: Block,
            parameter: Var,
            declared_expression: Expr | Const,
            runtime_expression: Expr | Const | None = None,
    ) -> None:
        """Register one RMS runtime parameter through the shared contract.

        The problem-local API mapping selects the initial source, while the
        declaring block remains authoritative for the runtime role. Wrapper
        blocks may re-export the same object without creating a second slot.

        :param elm: Static device which owns the complete RMS model.
        :param mdl: Block which declares the runtime parameter.
        :param parameter: Runtime parameter to register.
        :param declared_expression: Fallback declared by the block.
        :param runtime_expression: Optional expression retained for runtime use.
        :return: None.
        """
        existing_parameter_index: int | None = self._uid2idx_event_params.get(parameter.uid, None)
        if existing_parameter_index is None:
            pass
        elif self._variable_parameters[existing_parameter_index] is parameter:
            return
        else:
            raise ValueError(
                f"Event parameter '{parameter.name}' (uid={parameter.uid}) is already registered in the system. "
                + "Previous device may have created a duplicate event parameter."
            )

        mapped_initial_value: Const | None = get_api_parameter_initial_value_by_uid(
            parameter=parameter,
            problem_mapping=self._static_parameters_values_mapping,
        )
        effective_expression: Expr | Const = resolve_runtime_parameter_initial_expression(
            device=elm,
            simulation_mode=DynamicSimulationMode.RMS,
            root_block=elm.rms_model,
            owner_block=mdl,
            parameter=parameter,
            declared_expression=declared_expression,
            problem_mapping=self._static_parameters_values_mapping,
            allow_deferred_initialization=parameter.uid in self._discrete_event_parameter_uids,
        )
        if mapped_initial_value is None or mapped_initial_value.value is None:
            pass
        else:
            self.event_params_init_dict[parameter.uid] = mapped_initial_value.value

        self._compiler_names_dict[parameter.uid] = f"{self.VARIABLE_PARAMS_NAME}[{self._n_event_params}]"
        self._alias_names_dict[parameter.uid] = f"{self.VARIABLE_PARAMS_NAME}_{self._n_event_params}"
        self._uid2idx_event_params[parameter.uid] = self._n_event_params
        self._variable_parameters.append(parameter)
        self._event_parameters_eqs0.append(effective_expression)
        self._runtime_all_parameters_source.append(parameter)

        if runtime_expression is None:
            resolved_runtime_expression: Expr | Const = effective_expression
        else:
            resolved_runtime_expression = runtime_expression

        if runtime_expression is None and parameter.uid in self._discrete_event_parameter_uids:
            if isinstance(effective_expression, Const) and effective_expression.value is not None:
                resolved_runtime_expression = Const(float(effective_expression.value))
            else:
                resolved_runtime_expression = Const(0.0)
                self._mode_runtime_expression_by_uid[parameter.uid] = effective_expression
        else:
            pass

        self._runtime_all_eqs_source.append(resolved_runtime_expression)
        self._runtime_all_eqs_source0.append(resolved_runtime_expression)
        self._n_event_params += 1

    def add_variables_to_compilation_dicts(self, elm: ALL_DEV_TYPES, mdl: Block) -> None:
        """Register a complete RMS block hierarchy in compilation storage.

        :param elm: Static device which owns the complete RMS model.
        :param mdl: Current block in the recursive hierarchy traversal.
        :return: None.
        """

        self.add_block_variables_to_compilation_dicts(elm, mdl)
        for child in mdl.children:
            self.add_variables_to_compilation_dicts(elm, child)

    def add_block_variables_to_compilation_dicts(self, elm: ALL_DEV_TYPES, mdl: Block) -> None:
        """
        add variables and parameters info to the system block

        :param elm:
        :type elm: Union[VeraGridEngine.Devices.Substation.bus.Bus, VeraGridEngine.Devices.Injections.load.Load]
        :param mdl:
        :type mdl: VeraGridEngine.Utils.Symbolic.block.Block
        :return:
        :rtype: None
        """

        # i is for variables
        if isinstance(elm, InjectionParent):
            self._register_connected_input_aliases_from_single_bus_model(mdl=mdl,
                                                                         bus_model=elm.bus.rms_model)
        elif isinstance(elm, BranchParent):
            self._register_connected_input_aliases_from_branch_bus_models(mdl=mdl,
                                                                          bus_from_model=elm.bus_from.rms_model,
                                                                          bus_to_model=elm.bus_to.rms_model)
        else:
            pass

        for v in mdl.state_vars:
            if v.uid in self._uid2idx_vars:
                # RMS model wrapper blocks may legally re-expose a child-owned
                # variable through the parent interface. In that case the same
                # symbolic Var instance appears multiple times in the hierarchy
                # and must only be registered once globally.
                existing_var: Var | None = self.sys_vars.get(v.uid, None)
                if existing_var is not None and existing_var.name == v.name:
                    continue
                raise ValueError(f"State variable '{v.name}' (uid={v.uid}) is already registered in the system. "
                                 f"Previous device may have created a duplicate variable.")

            self._compiler_names_dict[v.uid] = f"{self.VARS_NAME}[{self._n_vars}]"
            self._alias_names_dict[v.uid] = f"{self.VARS_NAME}_{self._n_vars}"
            self._uid2idx_vars[v.uid] = self._n_vars
            self._register_global_var_name(name_key=v.name + elm.name, uid=v.uid, block=mdl)
            self.add_device_var(dev=elm, var=v)
            self.sys_vars[v.uid] = v
            self._state_vars.append(v)
            self._n_vars += 1

        for v in mdl.algebraic_vars:
            if v.uid in self._uid2idx_vars:
                # RMS model wrapper blocks may legally re-expose a child-owned
                # variable through the parent interface. In that case the same
                # symbolic Var instance appears multiple times in the hierarchy
                # and must only be registered once globally.
                existing_var = self.sys_vars.get(v.uid, None)
                if existing_var is not None and existing_var.name == v.name:
                    continue
                raise ValueError(f"Algebraic variable '{v.name}' (uid={v.uid}) is already registered in the system. "
                                 f"Previous device may have created a duplicate variable.")
            self._compiler_names_dict[v.uid] = f"{self.VARS_NAME}[{self._n_vars}]"
            self._alias_names_dict[v.uid] = f"{self.VARS_NAME}_{self._n_vars}"
            self._uid2idx_vars[v.uid] = self._n_vars
            self._register_global_var_name(name_key=v.name + elm.name, uid=v.uid, block=mdl)
            self.add_device_var(dev=elm, var=v)
            self.sys_vars[v.uid] = v
            self._algebraic_vars.append(v)
            self._n_vars += 1

        # j is for parameters

        # for ep, const in mdl.parameters.items():
        #     if ep.uid in self._uid2idx_params:
        #         raise ValueError(f"Parameter '{ep.name}' (uid={ep.uid}) is already registered in the system. "
        #                          f"Previous device may have created a duplicate parameter.")
        #     self._compiler_names_dict[ep.uid] = f"{self.CONSTANT_PARAMS_NAME}[{self._n_params}]"
        #     self._alias_names_dict[ep.uid] = f"{self.CONSTANT_PARAMS_NAME}_{self._n_params}"
        #     self._uid2idx_params[ep.uid] = self._n_params
        #     self._constant_parameters.append(ep)
        #     self._parameters_values.append(const)
        #     self._n_params += 1

        for ep, const in mdl.parameters.items():
            if ep.uid in self._uid2idx_params:
                raise ValueError(f"Parameter '{ep.name}' (uid={ep.uid}) is already registered in the system. "
                                 f"Previous device may have created a duplicate parameter.")

            resolved_parameter_value: Const = resolve_constant_parameter_initial_value(
                device=elm,
                simulation_mode=DynamicSimulationMode.RMS,
                root_block=elm.rms_model,
                owner_block=mdl,
                parameter=ep,
                declared_value=const,
                problem_mapping=self._static_parameters_values_mapping,
            )

            self._compiler_names_dict[ep.uid] = f"{self.CONSTANT_PARAMS_NAME}[{self._n_params}]"
            self._alias_names_dict[ep.uid] = f"{self.CONSTANT_PARAMS_NAME}_{self._n_params}"
            self._uid2idx_params[ep.uid] = self._n_params
            self._constant_parameters.append(ep)
            # Register only the already validated concrete value. This keeps a
            # missing static mapping from reaching the numerical compiler as a
            # late, context-free ``None`` conversion error.
            self._parameters_values.append(resolved_parameter_value)
            self._n_params += 1

        # m is for variable parameters
        self._register_runtime_event_parameters(dev=elm, mdl=mdl)

        for ep, eq in mdl.event_dict.items():
            self._register_event_parameter_for_block(
                elm=elm,
                mdl=mdl,
                parameter=ep,
                declared_expression=eq,
            )

        for ep, eq in mdl.mode_dict.items():
            self._register_event_parameter_for_block(
                elm=elm,
                mdl=mdl,
                parameter=ep,
                declared_expression=eq,
            )

        # l is for differential vars
        for v in mdl.diff_vars:
            if v.uid in self._uid2idx_diff:
                if self._diff_vars[self._uid2idx_diff[v.uid]] is v:
                    continue
                raise ValueError(f"Differential variable '{v.name}' (uid={v.uid}) is already registered in the system. "
                                 f"Previous device may have created a duplicate differential variable.")
            self._compiler_names_dict[v.uid] = f"{self.DIFF_NAME}[{self._n_diff}]"
            self._alias_names_dict[v.uid] = f"{self.DIFF_NAME}_{self._n_diff}"
            self._uid2idx_diff[v.uid] = self._n_diff
            self._register_global_var_name(name_key=v.name + elm.name, uid=v.uid, block=mdl)
            self.add_device_var(dev=elm, var=v)
            self._diff_vars.append(v)
            self._n_diff += 1

        self._model_state_eq_start_idx[mdl.uid] = len(self._state_eqs)
        self._state_eqs.extend(mdl.state_eqs)
        self._algebraic_eqs.extend(mdl.algebraic_eqs)
        # Cache identities are optional metadata. An uncached simulation must
        # compile the same equations directly without canonicalizing blocks.
        block_source_id: str | None = (mdl.content_hash
                                       if self.get_block_string_cache() is not None else None)
        state_index: int
        for state_index in range(len(mdl.state_eqs)):
            self._state_eq_source_ids.append(
                f"{block_source_id}:state:{state_index}" if block_source_id is not None else None)
        algebraic_index: int
        for algebraic_index in range(len(mdl.algebraic_eqs)):
            self._algebraic_eq_source_ids.append(
                f"{block_source_id}:algebraic:{algebraic_index}" if block_source_id is not None else None)

        if self.progress_signal is not None:
            self.progress_signal.emit(20)

    def set_init_guess(self,
                       mdl: Block,
                       reference_powerflow: VarPowerFlowReferenceType,
                       val: float) -> None:
        """
        Store a power-flow value as the initial guess of a mapped RMS variable.

        :param mdl: RMS model containing the external power-flow mapping.
        :param reference_powerflow: Power-flow quantity identifying the target variable.
        :param val: Initial value expressed in the RMS model's units.
        :return: None.
        """
        var: Var | None = mdl.external_mapping.get(reference_powerflow, None)
        if var is not None:
            self.init_guess[var.uid] = val
        else:
            pass

    def get_equation_at(self, i: int) -> Expr:
        """
        Get the equation at a global position
        :param i:
        :return:
        """
        if i < len(self._state_eqs):
            return self._state_eqs[i]
        else:
            i2 = i - len(self._state_eqs)
            return self._algebraic_eqs[i2]

    def get_init_guess_info(self) -> pd.DataFrame:
        """
        returns a df with uid, name, and initial value for the system variables
        :return:
        :rtype:
        """

        vars_names = list()
        for key, value in self.init_guess.items():
            var_name = self.sys_vars[key].name
            vars_names.append((key, var_name, value))

        return pd.DataFrame(data=vars_names, columns=["key", "var_name", "value"])

    def get_device_vars_dict(self) -> Dict[ALL_DEV_TYPES, List[Var]]:
        """

        :return:
        :rtype:
        """
        return self._vars_info

    def add_device_var(self, dev: ALL_DEV_TYPES, var: Var):
        """
        Associate a variable with a device
        :param dev: Device
        :param var: Variable
        """
        if dev in self._vars_info:
            var_list = self._vars_info[dev]
        else:
            var_list = None

        if var_list is None:
            self._vars_info[dev] = [var]
        else:
            var_list.append(var)

    def get_var_idx(self, v: Var) -> int:
        """

        :param v:
        :return:
        """
        return self._uid2idx_vars[v.uid]

    @property
    def vars_glob_name2uid(self):
        """

        :return:
        """
        return self._vars_glob_name2uid

    def _register_global_var_name(self, name_key: str, uid: int, block: Block | None = None) -> None:
        prev_uid = self._vars_glob_name2uid.get(name_key)
        if prev_uid is None or prev_uid == uid:
            self._vars_glob_name2uid[name_key] = uid
            return

        block_tag = ""
        if block is not None:
            block_tag = f"::{block.name}#{block.uid}"

        disambiguated_key = f"{name_key}{block_tag}"
        if disambiguated_key == name_key:
            disambiguated_key = f"{name_key} [{uid}]"

        if disambiguated_key in self._vars_glob_name2uid and self._vars_glob_name2uid[disambiguated_key] != uid:
            raise ValueError(
                f"Global variable name collision for '{name_key}' and fallback '{disambiguated_key}': "
                f"existing uid={self._vars_glob_name2uid[disambiguated_key]}, new uid={uid}."
            )
        self._vars_glob_name2uid[disambiguated_key] = uid

    @property
    def uid2idx_vars(self):
        """
        :return:
        """
        return self._uid2idx_vars

    @property
    def uid2idx_event_params(self):
        return self._uid2idx_event_params

    @property
    def uid2idx_params(self):
        return self._uid2idx_params

    @property
    def glob_time(self):
        return self._glob_time

    def get_parameters_values(self) -> List[Const]:
        return self._parameters_values

    @property
    def get_algebraic_vars(self):
        """
        :return:
        """
        return self._algebraic_vars

    @property
    def algebraic_vars(self):
        return self._algebraic_vars

    @property
    def algebraic_eqs(self):
        """
        :return:
        """
        return self._algebraic_eqs

    @property
    def variable_parameters(self):
        """
        :return:
        """
        return self._variable_parameters

    @property
    def event_parameters_eqs(self):
        """
        :return:
        """
        return self._event_parameters_eqs

    @property
    def event_parameters_eqs0(self):
        """
        :return:
        """
        return self._event_parameters_eqs0

    @property
    def state_and_algebraic_vars(self) -> List[Var]:
        """
        :return:
        """
        variables = list()
        for lst in [self._state_vars, self._algebraic_vars]:
            for var in lst:
                variables.append(var)

        return variables

    @property
    def state_vars(self):
        """
        :return:
        """
        return self._state_vars

    @property
    def state_eqs(self):
        """
        :return:
        """
        return self._state_eqs

    def get_all_vars_number(self) -> int:
        return self._n_vars

    def get_diff_var_number(self) -> int:
        """
        Get the number of diff vars
        :return:
        """
        return len(self._diff_vars)

    def get_algebraic_var_number(self) -> int:
        return len(self._algebraic_vars)

    def get_states_number(self) -> int:
        return self._n_state

    def get_variable_parameter_number(self) -> int:
        return len(self._variable_parameters)

    def get_x0(self) -> Vec:
        """
        Helper function to build the initial vector
        :return: array matching with the mapping, matching the solver ordering
        """
        x = np.zeros(len(self._state_vars) + len(self._algebraic_vars))

        for uid, val in self.init_guess.items():
            if uid in self._uid2idx_vars:
                i = self._uid2idx_vars[uid]
                x[i] = val
        return x

    def get_eventparams0(self) -> Vec:
        """
        Helper function to build the initial vector
        :return: array matching with the mapping, matching the solver ordering
        """
        x = np.zeros(len(self._variable_parameters))

        for uid, val in self.event_params_init_dict.items():
            i = self._uid2idx_event_params[uid]
            x[i] = val
        return x

    def get_dx0(self) -> Vec:
        """
        Helper function to build the initial vector
        :return: array matching with the mapping, matching the solver ordering
        """
        x = np.zeros(len(self._diff_vars))

        # for uid, val in self.init_guess.items():
        #     i = self._uid2idx_vars[uid]
        #     x[i] = val
        return x

    def initialize_fmu_cs_devices(self, x_snapshot: Vec, t: float = 0.0) -> None:
        """
        Initialize imported FMU Co-Simulation devices before the RMS time loop starts.

        :param x_snapshot: Initial accepted state vector.
        :param t: Initial simulation time.
        :return: None.
        """

        if len(self._fmu_cs_adapters) > 0:
            initialize_rms_fmu_cs_devices(problem=self, x_snapshot=x_snapshot, time_value=t)
            align_rms_fmu_cs_device_output_parameters(problem=self, x_snapshot=x_snapshot, time_value=t)
        else:
            self._fmu_cs_initialized = True

    def advance_fmu_cs_devices(self, t: float, x_snapshot: Vec, h: float) -> bool:
        """
        Advance imported FMU Co-Simulation devices for one RMS communication step.

        :param t: Current simulation time.
        :param x_snapshot: Current accepted state vector.
        :param h: RMS communication step.
        :return: Whether at least one registered CS adapter advanced.
        """

        co_simulation_advanced: bool = False
        if len(self._fmu_cs_adapters) > 0:
            co_simulation_advanced = advance_rms_fmu_cs_devices(
                problem=self,
                time_value=t,
                x_snapshot=x_snapshot,
                step_size=h,
            )
        else:
            pass
        return co_simulation_advanced

    def close_fmu_cs_devices(self) -> None:
        """
        Release imported FMU Co-Simulation devices after the RMS simulation ends.

        :return: None.
        """

        if len(self._fmu_cs_adapters) > 0:
            close_rms_fmu_cs_devices(self)
        else:
            pass

    def initialize_fmu_me_devices(self, x_snapshot: Vec, t: float = 0.0) -> None:
        """
        Initialize imported FMU Model Exchange devices before the RMS time loop starts.

        :param x_snapshot: Initial accepted state vector.
        :param t: Initial simulation time.
        :return: None.
        """

        if len(self._fmu_me_adapters) > 0:
            initialize_rms_fmu_me_devices(problem=self, x_snapshot=x_snapshot, time_value=t)
        else:
            self._fmu_me_initialized = True

    def advance_fmu_me_devices(self, t: float, x_snapshot: Vec, h: float) -> None:
        """
        Advance imported FMU Model Exchange devices for one RMS communication step.

        :param t: Current simulation time.
        :param x_snapshot: Current accepted state vector.
        :param h: RMS communication step.
        :return: None.
        """

        if len(self._fmu_me_adapters) > 0:
            advance_rms_fmu_me_devices(problem=self, time_value=t, x_snapshot=x_snapshot, step_size=h)
        else:
            pass

    def resolve_fmu_me_devices(self, accepted: bool) -> float | None:
        """Resolve all prepared FMI ME candidates after one RMS step.

        :param accepted: Whether the RMS numerical step converged.
        :return: Earlier state-event retry time, or ``None``.
        """

        if len(self._fmu_me_adapters) > 0:
            return resolve_rms_fmu_me_devices(
                problem=self,
                accepted=accepted,
            )
        else:
            return None

    def prepare_fmu_me_state_event_retry(self) -> float | None:
        """Localize an ME state event before any CS device advances.

        :return: Global shortened target time, or ``None``.
        """

        if len(self._fmu_me_adapters) > 0:
            return prepare_rms_fmu_me_state_event_retry(
                problem=self,
                state_event_time_tolerance=self.options.fmi_state_event_time_tolerance,
                state_event_max_iterations=self.options.fmi_state_event_max_iterations,
            )
        else:
            return None

    def close_fmu_me_devices(self) -> None:
        """
        Release imported FMU Model Exchange devices after the RMS simulation ends.

        :return: None.
        """

        if len(self._fmu_me_adapters) > 0:
            close_rms_fmu_me_devices(self)
        else:
            pass

    def get_dx(self, x: Vec, xn: Vec, dx: Vec, h: float) -> Vec:

        if self._derivative_fn is None:
            raise ValueError("_derivative_fn is None")

        return self._derivative_fn(x, xn, dx, h)

    def rhs_state(self, x: Vec, dx: Vec) -> Vec:

        if self._rhs_state_fn is None:
            raise ValueError("_rhs_state_fn is None")

        return self._rhs_state_fn(x, dx,
                                  self._variable_parameters_values,
                                  self._constant_params)

    def rhs_algebraic(self, x: Vec, dx: Vec) -> Vec:
        if self._rhs_algeb_fn is None:
            raise ValueError("_rhs_algeb_fn is None")

        return self._rhs_algeb_fn(x, dx,
                                  self._variable_parameters_values,
                                  self._constant_params)

    def supports_derivative_jacobian_partials(self) -> bool:
        return True

    def evaluate_jacobian_partials(self, x: Vec, dx: Vec,
                                   derivative_base_indices: np.ndarray | None = None):
        if not self.get_diff_var_number():
            return super().evaluate_jacobian_partials(x, dx, derivative_base_indices)
        if self._raw_partial_fns is None:
            raise ValueError("Independent Jacobian partials have not been compiled")
        return tuple(fn(x, dx, self._variable_parameters_values,
                        self._constant_params, 0.0).copy()
                     for fn in self._raw_partial_fns)

    def get_j11(self, x: Vec, dx: Vec, h: float):

        if self._j11_fn is None:
            raise ValueError("_j11_fn is None")

        return self._j11_fn(x, dx,
                            self._variable_parameters_values,
                            self._constant_params,
                            h)

    def get_j12(self, x: Vec, dx: Vec, h: float):

        if self._j12_fn is None:
            raise ValueError("_j12_fn is None")

        return self._j12_fn(x, dx,
                            self._variable_parameters_values,
                            self._constant_params,
                            h)

    def get_j21(self, x: Vec, dx: Vec, h: float):

        if self._j21_fn is None:
            raise ValueError("_j21_fn is None")

        return self._j21_fn(x, dx,
                            self._variable_parameters_values,
                            self._constant_params,
                            h)

    def get_replaced_pole_balances(self) -> Dict[Bus, Expr]:
        """Power balances of negative DC poles that the pole symmetry condition replaced.

        The symmetry condition is only valid if each of these stays zero along the solution, because the pair's
        balances repeat each other; evaluating them checks that claim.

        :return: Lookup from the negative-pole bus to its unsolved power balance.
        """
        return self._replaced_pole_balances

    def get_j22(self, x: Vec, dx: Vec, h: float):

        if self._j22_fn is None:
            raise ValueError("_j22_fn is None")

        return self._j22_fn(x, dx,
                            self._variable_parameters_values,
                            self._constant_params,
                            h)

    def get_fx_ct(self, x: Vec, dx: Vec) -> Csc:
        """
        Evaluate the continuous-time differential-state Jacobian.

        :param x: Current state vector.
        :param dx: Current state-derivative vector.
        :return: Sparse continuous-time ``df/dx`` matrix.
        """
        if self._fx_ct_fn is None:
            raise ValueError("_fx_ct_fn is None")
        return self._fx_ct_fn(x, dx, self._variable_parameters_values, self._constant_params, 0.0)

    def get_fy_ct(self, x: Vec, dx: Vec) -> Csc:
        """
        Evaluate the continuous-time differential-algebraic Jacobian.

        :param x: Current state vector.
        :param dx: Current state-derivative vector.
        :return: Sparse continuous-time ``df/dy`` matrix.
        """
        if self._fy_ct_fn is None:
            raise ValueError("_fy_ct_fn is None")
        return self._fy_ct_fn(x, dx, self._variable_parameters_values, self._constant_params, 0.0)

    def get_gx_ct(self, x: Vec, dx: Vec) -> Csc:
        """
        Evaluate the continuous-time algebraic-state Jacobian.

        :param x: Current state vector.
        :param dx: Current state-derivative vector.
        :return: Sparse continuous-time ``dg/dx`` matrix.
        """
        if self._gx_ct_fn is None:
            raise ValueError("_gx_ct_fn is None")
        return self._gx_ct_fn(x, dx, self._variable_parameters_values, self._constant_params, 0.0)

    def get_gy_ct(self, x: Vec, dx: Vec) -> Csc:
        """
        Evaluate the continuous-time algebraic Jacobian.

        :param x: Current state vector.
        :param dx: Current state-derivative vector.
        :return: Sparse continuous-time ``dg/dy`` matrix.
        """
        if self._gy_ct_fn is None:
            raise ValueError("_gy_ct_fn is None")
        return self._gy_ct_fn(x, dx, self._variable_parameters_values, self._constant_params, 0.0)

    def get_dt_value(self):
        return self.options.time_step

    def get_compiler_names_dict(self):
        return self._compiler_names_dict

    def get_alias_names_dict(self):
        return self._alias_names_dict

    def get_diff_vars(self):
        return self._diff_vars

    def get_E_matrix(self, x: Vec, dx: Vec) -> Csc:
        """Build the DAE derivative matrix in sparse global-variable order.

        :param x: Initialized state and algebraic values.
        :param dx: Initialized derivative values.
        :return: Sparse derivative matrix with state identity removed.
        """
        # Differentiate against the compact derivative-variable set first.
        all_eqs: List[Expr] = self._state_eqs + self._algebraic_eqs
        xdot: List[Var] = self._diff_vars
        E_call: SymbolicJacobian = SymbolicJacobian(
            eqs=all_eqs,
            variables=xdot,
            compiler_names_dict=self._compiler_names_dict,
            alias_names_dict=self._alias_names_dict,
            VARS_NAME=self.VARS_NAME,
            DIFF_NAME=self.DIFF_NAME,
            EVENT_PARAMS_NAME=self.VARIABLE_PARAMS_NAME,
            PARAMS_NAME=self.CONSTANT_PARAMS_NAME,
            static=True
        )

        n_states: int = self.get_states_number()
        vp: Vec | None = self._variable_parameters_values
        cp: Vec | None = self._constant_params
        n_vars: int = self._n_vars
        E_partial: Csc = as_csc(E_call(x, dx, vp, cp, h=0))

        # Project each derivative column onto its base variable. Sparse matrix
        # multiplication sums duplicate destinations without a dense n² array.
        derivative_indices: np.ndarray = np.empty(len(xdot), dtype=np.int32)
        variable_indices: np.ndarray = np.empty(len(xdot), dtype=np.int32)
        mapped_count: int = 0
        derivative_index: int
        derivative_var: Var
        for derivative_index, derivative_var in enumerate(xdot):
            base_var: Var | None = derivative_var.base_var
            if base_var is None:
                pass
            else:
                variable_index: int | None = self._uid2idx_vars.get(base_var.uid, None)
                if variable_index is None:
                    pass
                else:
                    derivative_indices[mapped_count] = derivative_index
                    variable_indices[mapped_count] = variable_index
                    mapped_count += 1

        projection: Csc = csc_from_coo(
            len(xdot),
            n_vars,
            derivative_indices[:mapped_count],
            variable_indices[:mapped_count],
            np.ones(mapped_count, dtype=np.float64),
            dtype=np.float64,
        )
        state_indices: np.ndarray = np.arange(n_states, dtype=np.int32)
        state_identity: Csc = csc_from_coo(
            n_vars,
            n_vars,
            state_indices,
            state_indices,
            np.ones(n_states, dtype=np.float64),
            dtype=np.float64,
        )
        E_value: Csc = E_partial @ projection - state_identity
        return E_value
    def _seed_rms_input_initialization_from_single_bus_model(self, mdl: Block, bus_model: Block) -> None:
        """
        Seed explicit RMS input initialization from one connected bus model.

        :param mdl: Device RMS block whose root inputs must be initialized.
        :param bus_model: Connected bus RMS block providing authoritative values.
        :return: None.
        """
        bus_mapping: Dict[VarPowerFlowReferenceType, Var | None] = bus_model.external_mapping
        model_var: Var

        for model_var in mdl.in_vars:
            bus_var: Var | None = bus_mapping.get(model_var.ref, None)
            if bus_var is None:
                pass
            else:
                if bus_var.uid in self.uid2idx_vars:
                    self.init_guess[model_var.uid] = self.init_guess.get(
                        bus_var.uid,
                        self.get_x0()[self.uid2idx_vars[bus_var.uid]],
                    )
                else:
                    pass

    def _seed_rms_input_initialization_from_branch_bus_models(self,
                                                              mdl: Block,
                                                              bus_from_model: Block,
                                                              bus_to_model: Block) -> None:
        """
        Seed explicit RMS input initialization from the terminal bus models of one branch.

        :param mdl: Device RMS block whose root inputs must be initialized.
        :param bus_from_model: From-side bus RMS block.
        :param bus_to_model: To-side bus RMS block.
        :return: None.
        """
        from_mapping: Dict[VarPowerFlowReferenceType, Var | None] = bus_from_model.external_mapping
        to_mapping: Dict[VarPowerFlowReferenceType, Var | None] = bus_to_model.external_mapping
        model_var: Var

        for model_var in mdl.in_vars:
            bus_var: Var | None = resolve_branch_input_bus_variable(
                model_var=model_var,
                from_mapping=from_mapping,
                to_mapping=to_mapping,
            )

            if bus_var is None:
                pass
            elif model_var.uid != bus_var.uid and model_var.uid in self.uid2idx_vars:
                # The input already is a problem variable of a third terminal (e.g. the DC- pole of a
                # VSC, which the from/to pair does not hold); its own bus seeds it, so the fallback
                # terminal must not overwrite it with the other pole's value.
                pass
            else:
                if bus_var.uid in self.uid2idx_vars:
                    self.init_guess[model_var.uid] = self.init_guess.get(
                        bus_var.uid,
                        self.get_x0()[self.uid2idx_vars[bus_var.uid]],
                    )
                else:
                    pass

    def _register_connected_input_aliases_from_single_bus_model(self, mdl: Block, bus_model: Block) -> None:
        """
        Register one-block RMS input aliases against one connected bus model.

        :param mdl: Device RMS block whose root inputs must reuse bus compiler names.
        :param bus_model: Connected bus RMS block providing authoritative compiler names.
        :return: None.
        """
        bus_mapping: Dict[VarPowerFlowReferenceType, Var | None] = bus_model.external_mapping
        in_var: Var

        for in_var in mdl.in_vars:
            bus_var: Var | None = bus_mapping.get(in_var.ref, None)
            if bus_var is None:
                pass
            else:
                if bus_var.uid in self._uid2idx_vars:
                    self._compiler_names_dict[in_var.uid] = self._compiler_names_dict[bus_var.uid]
                    self._alias_names_dict[in_var.uid] = self._alias_names_dict[bus_var.uid]
                else:
                    pass

    def _register_connected_input_aliases_from_branch_bus_models(self,
                                                                 mdl: Block,
                                                                 bus_from_model: Block,
                                                                 bus_to_model: Block) -> None:
        """
        Register one-block RMS input aliases against the terminal bus models of one branch.

        :param mdl: Device RMS block whose root inputs must reuse bus compiler names.
        :param bus_from_model: From-side bus RMS block.
        :param bus_to_model: To-side bus RMS block.
        :return: None.
        """
        from_mapping: Dict[VarPowerFlowReferenceType, Var | None] = bus_from_model.external_mapping
        to_mapping: Dict[VarPowerFlowReferenceType, Var | None] = bus_to_model.external_mapping
        in_var: Var

        for in_var in mdl.in_vars:
            bus_var: Var | None = resolve_branch_input_bus_variable(
                model_var=in_var,
                from_mapping=from_mapping,
                to_mapping=to_mapping,
            )

            if bus_var is None:
                pass
            else:
                if bus_var.uid in self._uid2idx_vars:
                    self._compiler_names_dict[in_var.uid] = self._compiler_names_dict[bus_var.uid]
                    self._alias_names_dict[in_var.uid] = self._alias_names_dict[bus_var.uid]
                else:
                    pass
