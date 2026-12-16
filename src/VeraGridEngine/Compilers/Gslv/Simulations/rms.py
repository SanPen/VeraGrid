# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
import tempfile
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from VeraGridEngine.Compilers.Gslv.activation import pg
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Devices.Events.rms_event import RmsEvent as VgRmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.rms_results import RmsResults
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Expr, Func, UnOp, Var
from VeraGridEngine.basic_structures import Logger, StrVec
from VeraGridEngine.enumerations import (
    DynamicEventTransitionType,
    DynamicIntegrationMethod,
    ParamPowerFlowReferenceType,
    RmsInitializationMethod,
    RmsProblemTypes,
    VarPowerFlowReferenceType,
)


def _var_pf_ref_to_gslv(ref: VarPowerFlowReferenceType | None) -> "pg.VarPowerFlowReferenceType | None":
    """
    Map a VeraGrid variable power-flow reference enum to pygslv.

    :param ref: VeraGrid variable reference type or ``None``.
    :return: Matching pygslv reference enum or ``None``.
    """
    if ref is None:
        return None
    else:
        mapping: Dict[VarPowerFlowReferenceType, "pg.VarPowerFlowReferenceType"] = {
            VarPowerFlowReferenceType.Vm: pg.VarPowerFlowReferenceType.Vm,
            VarPowerFlowReferenceType.Va: pg.VarPowerFlowReferenceType.Va,
            VarPowerFlowReferenceType.Vr: pg.VarPowerFlowReferenceType.Vr,
            VarPowerFlowReferenceType.Vi: pg.VarPowerFlowReferenceType.Vi,
            VarPowerFlowReferenceType.P: pg.VarPowerFlowReferenceType.P,
            VarPowerFlowReferenceType.Q: pg.VarPowerFlowReferenceType.Q,
            VarPowerFlowReferenceType.Ir: pg.VarPowerFlowReferenceType.Ir,
            VarPowerFlowReferenceType.Ii: pg.VarPowerFlowReferenceType.Ii,
        }
        return mapping.get(ref, None)


def _param_pf_ref_to_gslv(ref: ParamPowerFlowReferenceType | None) -> "pg.ParamPowerFlowReferenceType | None":
    """
    Map a VeraGrid parameter power-flow reference enum to pygslv.

    :param ref: VeraGrid parameter reference type or ``None``.
    :return: Matching pygslv reference enum or ``None``.
    """
    if ref is None:
        return None
    else:
        mapping: Dict[ParamPowerFlowReferenceType, "pg.ParamPowerFlowReferenceType"] = {
            ParamPowerFlowReferenceType.freq: pg.ParamPowerFlowReferenceType.freq,
            ParamPowerFlowReferenceType.omega_base: pg.ParamPowerFlowReferenceType.omega_base,
            ParamPowerFlowReferenceType.ws: pg.ParamPowerFlowReferenceType.ws,
            ParamPowerFlowReferenceType.Sbase: pg.ParamPowerFlowReferenceType.Sbase,
            ParamPowerFlowReferenceType.Pl0: pg.ParamPowerFlowReferenceType.Pl0,
            ParamPowerFlowReferenceType.Ql0: pg.ParamPowerFlowReferenceType.Ql0,
        }
        return mapping.get(ref, None)


def _map_var(
        vg_var: Var,
        pg_factory: "pg.VarFactory",
        var_map: Dict[int, "pg.DynamicVariable"],
        vg_var_by_uid: Dict[int, Var],
        vg_var_ref_map: Dict[int, VarPowerFlowReferenceType],
) -> "pg.DynamicVariable":
    """
    Materialize or reuse the pygslv DynamicVariable corresponding to one VeraGrid Var.

    :param vg_var: Source VeraGrid symbolic variable.
    :param pg_factory: Target pygslv variable factory.
    :param var_map: Cache keyed by VeraGrid ``Var.uid``.
    :param vg_var_by_uid: Reverse index of VeraGrid ``Var.uid`` to ``Var``.
    :param vg_var_ref_map: Optional power-flow reference override per ``Var.uid``.
    :return: Matching pygslv DynamicVariable.
    """
    existing = var_map.get(vg_var.uid, None)
    if existing is not None:
        return existing
    else:
        vg_var_by_uid[vg_var.uid] = vg_var
        ref = vg_var_ref_map.get(vg_var.uid, vg_var.ref)
        pg_ref = _var_pf_ref_to_gslv(ref)
        if vg_var.base_var is not None:
            base_pg = _map_var(vg_var.base_var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            pg_var = pg_factory.add_derivative(vg_var.name, base_pg)
        else:
            pg_var = pg_factory.add_variable(vg_var.name, reference=pg_ref)

        var_map[vg_var.uid] = pg_var
        return pg_var


def _expr_to_gslv(
        expr: Expr,
        pg_factory: "pg.VarFactory",
        var_map: Dict[int, "pg.DynamicVariable"],
        vg_var_by_uid: Dict[int, Var],
        vg_var_ref_map: Dict[int, VarPowerFlowReferenceType],
        expr_cache: Dict[int, "pg.Expr"],
) -> "pg.Expr":
    """
    Translate a VeraGrid symbolic expression DAG into a pygslv symbolic expression.

    :param expr: VeraGrid symbolic expression.
    :param pg_factory: Target pygslv variable factory.
    :param var_map: Variable translation cache.
    :param vg_var_by_uid: Reverse index of VeraGrid variables.
    :param vg_var_ref_map: Variable power-flow reference overrides.
    :param expr_cache: Expression memoization table keyed by ``id(expr)``.
    :return: Equivalent pygslv symbolic expression.
    """
    expr_id: int = id(expr)
    cached = expr_cache.get(expr_id, None)
    if cached is not None:
        return cached
    else:
        res: "pg.Expr"
        if isinstance(expr, Const):
            val = expr.value
            if isinstance(val, complex):
                if abs(val.imag) <= 1e-15:
                    res = pg.make_const(float(val.real))
                else:
                    res = pg.cx_const(complex(val))
            else:
                res = pg.make_const(float(val))
        elif isinstance(expr, Var):
            pg_var = _map_var(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            res = pg_var.signal
        elif isinstance(expr, UnOp):
            operand = _expr_to_gslv(expr.operand, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache)
            if expr.op == "-":
                res = -operand
            elif expr.op == "+":
                res = operand
            else:
                raise ValueError(f"Unsupported UnOp in GSLV RMS translation: {expr.op}")
        elif isinstance(expr, BinOp):
            left = _expr_to_gslv(expr.left, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache)
            right = _expr_to_gslv(expr.right, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache)
            if expr.op == "+":
                res = left + right
            elif expr.op == "-":
                res = left - right
            elif expr.op == "*":
                res = left * right
            elif expr.op == "/":
                res = left / right
            elif expr.op == "**":
                res = left ** right
            else:
                raise ValueError(f"Unsupported BinOp in GSLV RMS translation: {expr.op}")
        elif isinstance(expr, Func):
            arg = _expr_to_gslv(expr.arg, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache)
            fn_name: str = str(expr.op)
            fn_map = {
                "sin": pg.sin,
                "cos": pg.cos,
                "tan": pg.tan,
                "asin": pg.asin,
                "acos": pg.acos,
                "atan": pg.atan,
                "sinh": pg.sinh,
                "cosh": pg.cosh,
                "tanh": pg.tanh,
                "exp": pg.exp,
                "log": pg.log,
                "log10": pg.log10,
                "sqrt": pg.sqrt,
                "abs": pg.abs,
                "angle": pg.angle,
                "heaviside": pg.heaviside,
            }
            pg_fn = fn_map.get(fn_name, None)
            if pg_fn is not None:
                res = pg_fn(arg)
            elif fn_name == "real":
                if isinstance(arg, pg.ComplexExpr):
                    res = pg.real(arg)
                else:
                    res = arg
            elif fn_name == "conj":
                if isinstance(arg, pg.ComplexExpr):
                    res = pg.conj(arg)
                else:
                    res = arg
            elif fn_name == "imag":
                if isinstance(arg, pg.ComplexExpr):
                    res = pg.imag(arg)
                else:
                    res = pg.make_const(0.0)
            else:
                raise ValueError(f"Unsupported Func in GSLV RMS translation: {fn_name}")
        else:
            raise ValueError(f"Unsupported symbolic node type in GSLV RMS translation: {type(expr).__name__}")

        expr_cache[expr_id] = res
        return res


def block_to_gslv(
        vg_block: Block,
        pg_factory: "pg.VarFactory",
        var_map: Dict[int, "pg.DynamicVariable"],
        vg_var_by_uid: Dict[int, Var],
        expr_cache: Dict[int, "pg.Expr"],
        block_cache: Dict[int, "pg.DaeBlock"],
) -> "pg.DaeBlock":
    """
    Recursively convert a VeraGrid Block tree into a pygslv DaeBlock.

    :param vg_block: Source VeraGrid Block.
    :param pg_factory: Target pygslv VarFactory.
    :param var_map: Shared variable translation cache.
    :param vg_var_by_uid: Reverse index of VeraGrid variables.
    :param expr_cache: Expression memoization cache.
    :param block_cache: Block memoization cache keyed by ``id(vg_block)``.
    :return: Equivalent pygslv DaeBlock.
    """
    block_id: int = id(vg_block)
    cached = block_cache.get(block_id, None)
    if cached is not None:
        return cached
    else:
        vg_var_ref_map: Dict[int, VarPowerFlowReferenceType] = dict()
        for ref_type, vg_var in vg_block.external_mapping.items():
            if vg_var is not None:
                vg_var_ref_map[vg_var.uid] = ref_type
            else:
                pass

        pg_block = pg.DaeBlock()
        pg_block.state_variables = [
            _map_var(v, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            for v in vg_block.state_vars
        ]
        pg_block.algebraic_variables = [
            _map_var(v, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            for v in vg_block.algebraic_vars
        ]
        pg_block.derivative_variables = [
            _map_var(v, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            for v in vg_block.diff_vars
        ]
        pg_block.input_variables = [
            _map_var(v, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            for v in vg_block.in_vars
        ]
        pg_block.output_variables = [
            _map_var(v, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map)
            for v in vg_block.out_vars
        ]

        pg_block.state_equations = [
            _expr_to_gslv(eq, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache)
            for eq in vg_block.state_eqs
        ]
        pg_block.algebraic_equations = [
            _expr_to_gslv(eq, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache)
            for eq in vg_block.algebraic_eqs
        ]

        param_list: List[Tuple["pg.DynamicVariable", "pg.Expr"]] = list()
        for var, expr in vg_block.parameters.items():
            if not (isinstance(expr, Const) and expr.value is None):
                param_list.append((
                    _map_var(var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                    _expr_to_gslv(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache),
                ))
            else:
                pass
        for var, expr in vg_block.event_dict.items():
            if not (isinstance(expr, Const) and expr.value is None):
                param_list.append((
                    _map_var(var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                    _expr_to_gslv(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache),
                ))
            else:
                pass
        pg_block.parameter_values = param_list

        pg_block.initial_values = [
            (
                _map_var(var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                _expr_to_gslv(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache),
            )
            for var, expr in vg_block.init_values.items()
            if not (isinstance(expr, Const) and expr.value is None)
        ]
        pg_block.initial_equations = [
            (
                _map_var(var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                _expr_to_gslv(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache),
            )
            for var, expr in vg_block.init_eqs.items()
            if not (isinstance(expr, Const) and expr.value is None)
        ]
        pg_block.derivative_initial_equations = [
            (
                _map_var(var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                _expr_to_gslv(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache),
            )
            for var, expr in vg_block.diff_init_eqs.items()
            if not (isinstance(expr, Const) and expr.value is None)
        ]
        pg_block.post_initial_seed_equations = [
            (
                _map_var(var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                _expr_to_gslv(expr, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map, expr_cache),
            )
            for var, expr in vg_block.post_init_seed_eqs.items()
            if not (isinstance(expr, Const) and expr.value is None)
        ]

        ext_mapping: List[Tuple["pg.VarPowerFlowReferenceType", "pg.DynamicVariable"]] = list()
        for ref_type, vg_var in vg_block.external_mapping.items():
            if vg_var is not None:
                pg_ref = _var_pf_ref_to_gslv(ref_type)
                if pg_ref is not None:
                    ext_mapping.append((
                        pg_ref,
                        _map_var(vg_var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                    ))
                else:
                    pass
            else:
                pass
        pg_block.external_mapping = ext_mapping

        api_mapping: List[Tuple["pg.ParamPowerFlowReferenceType", "pg.DynamicVariable"]] = list()
        for param_ref, vg_var in vg_block.api_obj_mapping.items():
            if vg_var is not None:
                pg_param_ref = _param_pf_ref_to_gslv(param_ref)
                if pg_param_ref is not None:
                    api_mapping.append((
                        pg_param_ref,
                        _map_var(vg_var, pg_factory, var_map, vg_var_by_uid, vg_var_ref_map),
                    ))
                else:
                    pass
            else:
                pass
        pg_block.api_object_mapping = api_mapping

        pg_block.children = [
            block_to_gslv(child, pg_factory, var_map, vg_var_by_uid, expr_cache, block_cache)
            for child in vg_block.children
        ]

        block_cache[block_id] = pg_block
        return pg_block


def apply_var_factory_connections(
        vg_factory: object,
        pg_factory: "pg.VarFactory",
        var_map: Dict[int, "pg.DynamicVariable"],
) -> None:
    """
    Replay VeraGrid VarFactory signal connections onto the pygslv VarFactory.

    :param vg_factory: Source VeraGrid VarFactory.
    :param pg_factory: Target pygslv VarFactory.
    :param var_map: Variable translation table keyed by VeraGrid ``Var.uid``.
    :return: None.
    """
    for src_uid, connections in vg_factory.get_connections_dict().items():
        src_pg = var_map.get(src_uid, None)
        if src_pg is not None:
            for conn in connections:
                tgt_pg = var_map.get(conn.uid, None)
                if tgt_pg is not None and tgt_pg is not src_pg:
                    pg_factory.add_connection(tgt_pg, src_pg)
                else:
                    pass
        else:
            pass


def prepare_gslv_rms_problem(
        circuit: MultiCircuit,
        t_idx: int | None = None,
        scn_idx: int = 0,
) -> Tuple["pg.PreparedRmsCircuit", Dict[int, "pg.DynamicVariable"], Dict[int, Var]]:
    """
    Convert a VeraGrid MultiCircuit with RMS models into a prepared pygslv DAE.

    :param circuit: VeraGrid circuit with attached RMS blocks.
    :param t_idx: Snapshot or time index.
    :param scn_idx: Scenario index.
    :return: Prepared pygslv circuit, VeraGrid-uid-to-pygslv-var map, and VeraGrid-uid-to-Var map.
    """
    gslv_grid, _ = to_gslv(
        circuit,
        use_time_series=(t_idx is not None),
        time_indices=np.array([t_idx], dtype=int) if t_idx is not None else None,
        scn_idx=scn_idx,
    )

    pg_factory = pg.VarFactory()
    var_map: Dict[int, "pg.DynamicVariable"] = dict()
    vg_var_by_uid: Dict[int, Var] = dict()
    expr_cache: Dict[int, "pg.Expr"] = dict()
    block_cache: Dict[int, "pg.DaeBlock"] = dict()

    for gen_idx, vg_gen in enumerate(circuit.generators):
        if vg_gen.rms_model is not None and not vg_gen.rms_model.empty() and gen_idx < len(gslv_grid.generators):
            gslv_gen = gslv_grid.generators[gen_idx]
            pg_block = block_to_gslv(
                vg_gen.rms_model, pg_factory, var_map, vg_var_by_uid, expr_cache, block_cache
            )
            pg.set_rms_injection_model(gslv_gen, pg_block)
        else:
            pass

    for load_idx, vg_load in enumerate(circuit.loads):
        if vg_load.rms_model is not None and not vg_load.rms_model.empty() and load_idx < len(gslv_grid.loads):
            gslv_load = gslv_grid.loads[load_idx]
            pg_block = block_to_gslv(
                vg_load.rms_model, pg_factory, var_map, vg_var_by_uid, expr_cache, block_cache
            )
            pg.set_rms_injection_model(gslv_load, pg_block)
        else:
            pass

    apply_var_factory_connections(circuit.var_factory, pg_factory, var_map)

    gslv_logger = pg.Logger()
    nc = pg.compile(gslv_grid, gslv_logger)
    pf_opts = pg.PowerFlowOptions(
        solver_type=pg.SolverType.NR,
        retry_with_other_methods=False,
        tolerance=1e-6,
        max_iter=25,
        control_q=False,
        control_taps_modules=True,
        control_taps_phase=True,
        control_remote_voltage=True,
        orthogonalize_controls=True,
        apply_temperature_correction=True,
        distributed_slack=False,
    )
    pg_pf = pg.multi_island_pf_nc(nc, pf_opts)
    prep = pg.prepare_rms_circuit_automatically(gslv_grid, nc, pg_pf, t_idx, scn_idx, 1e-8)
    return prep, var_map, vg_var_by_uid


def get_gslv_rms_options(options: RmsOptions) -> "pg.RmsOptions":
    """
    Translate VeraGrid RmsOptions into pygslv RmsOptions.

    :param options: VeraGrid RMS options.
    :return: Equivalent pygslv RmsOptions.
    """
    pg_opts = pg.RmsOptions()
    pg_opts.step = float(options.time_step)
    pg_opts.end_time = float(options.simulation_time)
    pg_opts.tolerance = float(options.tolerance)
    pg_opts.max_iterations = int(options.max_iter)
    method_map: Dict[DynamicIntegrationMethod, "pg.RmsIntegrationMethod"] = {
        DynamicIntegrationMethod.DaeBackEuler: pg.RmsIntegrationMethod.BackwardEuler,
        DynamicIntegrationMethod.DaeTrapezoidal: pg.RmsIntegrationMethod.Trapezoidal,
        DynamicIntegrationMethod.DaeMidpoint: pg.RmsIntegrationMethod.Midpoint,
        DynamicIntegrationMethod.DaeBDF2: pg.RmsIntegrationMethod.Bdf2,
        DynamicIntegrationMethod.DaeAdaptiveBdf12: pg.RmsIntegrationMethod.AdaptiveBdf12,
        DynamicIntegrationMethod.DaeAdaptiveBdf15: pg.RmsIntegrationMethod.AdaptiveBdf15,
        DynamicIntegrationMethod.DaeContinuous: pg.RmsIntegrationMethod.Continuous,
        DynamicIntegrationMethod.OdeRungeKutta4: pg.RmsIntegrationMethod.OdeRungeKutta4,
        DynamicIntegrationMethod.OdeEuler: pg.RmsIntegrationMethod.OdeEuler,
    }
    pg_opts.integration_method = method_map.get(
        options.integration_method,
        pg.RmsIntegrationMethod.BackwardEuler,
    )
    pg_opts.absolute_tolerance = float(options.bdf_absolute_tolerance)
    pg_opts.relative_tolerance = float(options.bdf_relative_tolerance)
    pg_opts.initial_step = float(options.bdf_initial_step)
    pg_opts.min_step = float(options.bdf_min_step) if float(options.bdf_min_step) > 0.0 else 1e-9
    pg_opts.max_step = float(options.bdf_max_step)
    pg_opts.max_order = int(options.bdf_max_order)
    pg_opts.max_steps = int(options.bdf_max_steps)
    pg_opts.max_failures = int(options.bdf_max_failures)
    pg_opts.use_pseudo_transient = options.initialization_method == RmsInitializationMethod.PseudoTransient
    if options.problem_type == RmsProblemTypes.CurrentBalance:
        pg_opts.problem_type = pg.RmsProblemType.CurrentBalance
    elif options.problem_type == RmsProblemTypes.Multilinear:
        pg_opts.problem_type = pg.RmsProblemType.Multilinear
    else:
        pg_opts.problem_type = pg.RmsProblemType.PowerBalance
    cache_dir: Path = Path(tempfile.gettempdir()) / "veragrid_gslv_rms_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    pg_opts.cache_path = str(cache_dir / "rms_cache.sqlite")
    return pg_opts


def translate_events_group(
        circuit: MultiCircuit,
        group: RmsEventsGroup,
        var_map: Dict[int, "pg.DynamicVariable"],
) -> List["pg.RmsEvent"]:
    """
    Translate one VeraGrid RmsEventsGroup into pygslv RmsEvent objects.

    :param circuit: VeraGrid MultiCircuit containing ``rms_events``.
    :param group: VeraGrid RMS events group.
    :param var_map: VeraGrid-uid-to-pygslv-DynamicVariable map.
    :return: List of pygslv RmsEvent instances.
    """
    pg_events: List["pg.RmsEvent"] = list()
    ev: VgRmsEvent
    for ev in circuit.rms_events:
        if ev.group is not None and ev.group.idtag == group.idtag:
            pg_var = var_map.get(ev.parameter.uid, None)
            if pg_var is not None:
                pg_ev = pg.RmsEvent()
                pg_ev.parameter = pg_var.signal
                pg_ev.time = float(ev.time)
                pg_ev.value = float(ev.value)
                pg_ev.force_step_alignment = bool(ev.force_step_alignment)
                if ev.transition_type == DynamicEventTransitionType.Ramp:
                    pg_ev.transition_type = pg.DynamicEventTransitionType.Ramp
                    if ev.end_time is not None:
                        pg_ev.end_time = float(ev.end_time)
                    else:
                        pass
                else:
                    pg_ev.transition_type = pg.DynamicEventTransitionType.Step
                pg_events.append(pg_ev)
            else:
                pass
        else:
            pass
    return pg_events


def gslv_rms(
        circuit: MultiCircuit,
        options: RmsOptions,
        pf_results: PowerFlowResults,
        t_idx: int | None = None,
        scn_idx: int = 0,
        logger: Logger | None = None,
) -> RmsResults:
    """
    Execute RMS time-domain simulation via pygslv and route results into VeraGrid RmsResults.

    :param circuit: VeraGrid MultiCircuit.
    :param options: RMS simulation options.
    :param pf_results: Power flow results (unused by GSLV when compiling directly).
    :param t_idx: Time index or None for snapshot.
    :param scn_idx: Scenario index.
    :param logger: Optional diagnostic logger.
    :return: Populated VeraGrid RmsResults instance.
    """
    _ = pf_results
    prep, var_map, vg_var_by_uid = prepare_gslv_rms_problem(circuit, t_idx=t_idx, scn_idx=scn_idx)
    pg_opts = get_gslv_rms_options(options)

    events_groups = circuit.rms_events_groups
    if events_groups is None or len(events_groups) == 0:
        events_groups = [RmsEventsGroup("default")]
    else:
        pass

    group_names: StrVec = np.array([g.name for g in events_groups], dtype=str)
    group_idtags: StrVec = np.array([str(g.idtag) for g in events_groups], dtype=str)

    pg_signal_to_vg: Dict[int, Var] = dict()
    for vg_uid, pg_dyn_var in var_map.items():
        vg_var = vg_var_by_uid.get(vg_uid, None)
        if vg_var is not None:
            pg_signal_to_vg[pg_dyn_var.signal.uid] = vg_var
        else:
            pass

    first_events = translate_events_group(circuit, events_groups[0], var_map)
    first_res = pg.run_rms_block(prep.block, prep.bindings, pg_opts, first_events)
    if not first_res.converged and logger is not None:
        logger.add_error("GSLV RMS failed", first_res.error)
    else:
        pass

    time_array_sec = np.asarray(first_res.time, dtype=float)
    time_array = pd.DatetimeIndex(pd.to_datetime(time_array_sec * 1e9))
    variables: List[Var] = list()
    uid2idx: Dict[int, int] = dict()
    vars_glob_name2uid: Dict[str, int] = dict()
    for col_idx, pg_uid in enumerate(first_res.variable_uids):
        vg_var = pg_signal_to_vg.get(int(pg_uid), None)
        if vg_var is None:
            vg_var = Var(f"bus_var_{col_idx}")
        else:
            pass
        variables.append(vg_var)
        uid2idx[vg_var.uid] = col_idx
        vars_glob_name2uid[f"{vg_var.name}_{col_idx}"] = vg_var.uid

    results = RmsResults(
        time_array=time_array,
        rms_events_group_names=group_names,
        rms_events_group_idtags=group_idtags,
        variables=variables,
        uid2idx=uid2idx,
        vars_glob_name2uid=vars_glob_name2uid,
        devices_vars_info=dict(),
    )

    if len(time_array) > 0 and len(variables) > 0:
        results.values[:, :, 0] = np.asarray(first_res.values, dtype=float)
    else:
        pass
    results.well_initialized[0] = bool(first_res.converged)
    results.converged[0] = bool(first_res.converged)

    for g_idx in range(1, len(events_groups)):
        pg_events = translate_events_group(circuit, events_groups[g_idx], var_map)
        g_res = pg.run_rms_block(prep.block, prep.bindings, pg_opts, pg_events)
        if g_res.converged and results.values.shape[0] == g_res.values.shape[0]:
            results.values[:, :, g_idx] = np.asarray(g_res.values, dtype=float)
        else:
            pass
        results.well_initialized[g_idx] = bool(g_res.converged)
        results.converged[g_idx] = bool(g_res.converged)
        if not g_res.converged and logger is not None:
            logger.add_error("GSLV RMS event group failed", g_res.error)
        else:
            pass

    return results
