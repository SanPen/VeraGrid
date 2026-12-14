"""Compare imported ElmTr3 three-terminal RMS traces with PowerFactory."""
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template


@pytest.mark.parametrize('tap_side', ('hv', 'mv'))
def test_native_three_winding_tap_impedance_recompiles_at_each_position(tap_side: str) -> None:
    """Match the native two-bus equivalent before and after a tap change.

    :param tap_side: Winding carrying the tested voltage-regulation tap.
    :return: None.
    """
    directory: Path = (Path(__file__).resolve().parents[2]
                       / 'data/grids/DGS/native_elmtr3_pf2024_20261120/two_bus_tap')
    with (directory / 'probe.json').open() as stream:
        native: dict[str, Any] = json.load(stream)
    grid: Any = dgs_to_circuit(str(directory / (tap_side + '_plus_low.dgs')))
    transformer: Any = grid.transformers3w[0]
    winding: Any = transformer.winding1 if tap_side == 'hv' else transformer.winding2
    assert winding.X == pytest.approx(.3)
    for position, tap_module, native_label in ((3, 1.01, tap_side + '_plus_low'),
                                                (2, 1.0, 'neutral_low')):
        winding.tap_changer.tap_position = position
        winding.tap_module = tap_module
        expected_factor: float = 1.0 / (tap_module * tap_module)
        assert winding.tap_changer.get_impedance_correction()[1] == pytest.approx(expected_factor)
        result: Any = gce.power_flow(
            grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100,
                                               use_stored_guess=False))
        assert result.converged
        reference: dict[str, Any] = next(case for case in native['cases']
                                         if case['label'] == native_label)
        mv_index: int = grid.buses.index(transformer.bus2)
        assert abs(result.voltage[mv_index]) == pytest.approx(reference['mv']['voltage_pu'], abs=3e-6)


@pytest.mark.parametrize('tap_side,disturbed,reopen', [
    (None, False, False), (None, True, False), (None, True, True),
    (0, True, False), (1, True, False), (2, True, False), (0, True, True)])
def test_native_three_winding_rms(tmp_path: Path, tap_side: int | None,
                                  disturbed: bool, reopen: bool) -> None:
    """Compare all three terminal voltages and winding powers through a native fault.

    :param tmp_path: Directory for a saved grid and diagnostic trace.
    :param tap_side: Zero-based winding with a native +1 tap, or None for neutral.
    :param disturbed: Whether to apply the native 100-ohm MV fault.
    :param reopen: Whether to replay the run from a saved VeraGrid file.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmtr3_pf2024_20261120'
    logger: Logger = Logger()
    if tap_side is None:
        dgs_name: str = 'elmtr3.dgs'
        native_name: str = ('elmtr3_fault_powerfactory.csv' if disturbed
                            else 'elmtr3_baseline_powerfactory.csv')
    else:
        side_name: str = ('hv', 'mv', 'lv')[tap_side]
        dgs_name = 'tap_' + side_name + '.dgs'
        native_name = 'tap_' + side_name + '_fault_powerfactory.csv'
    grid: Any = dgs_to_circuit(str(directory / dgs_name), use_dynamic_information=True,
                               dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    assert not logger.has_errors(), logger.to_df().to_string()
    if reopen:
        saved_path: Path = tmp_path / 'elmtr3.veragrid'
        gce.save_file(grid, str(saved_path))
        grid = gce.open_file(str(saved_path))
        assert grid is not None
    else:
        pass
    assert len(grid.transformers3w) == 1
    transformer: Any = grid.transformers3w[0]
    terminal_sides: tuple[tuple[Any, Any, str], ...] = (
        (transformer.bus1, transformer.winding1, 'hv'),
        (transformer.bus2, transformer.winding2, 'mv'),
        (transformer.bus3, transformer.winding3, 'lv'))
    assert len(grid.windings) == 3
    for bus, winding, side in terminal_sides:
        # Each winding connects its physical terminal to the one internal star bus.
        assert winding.bus_from is bus
        assert winding.bus_to is transformer.winding1.bus_to
        assert winding.rms_model is not None
    if tap_side is not None:
        selected_winding: Any = terminal_sides[tap_side][1]
        assert selected_winding.tap_changer.tap_position == 3
        assert selected_winding.tap_module == pytest.approx(1.01)
        # The nominal type impedance stays on the winding. Its selected-tap
        # correction is applied when PF and RMS compile branch admittance.
        reference_reactance: float = .3 if tap_side < 2 else 2.7
        assert selected_winding.X == pytest.approx(reference_reactance)
        assert selected_winding.tap_changer.get_impedance_correction()[1] == pytest.approx(1.0 / 1.01 ** 2)
    else:
        pass
    events: RmsEventsGroup = RmsEventsGroup(name='Native ElmTr3 comparison')
    grid.add_rms_events_group(events)
    if disturbed:
        # The native EvtShc has Rf=0 and Xf=100 ohm on the 33-kV MV terminal.
        mv_bus: Any = transformer.bus2
        fault: Any = gce.Shunt(name='MV comparison fault', G=0.0, B=0.0)
        grid.add_shunt(mv_bus, fault)
        fault.rms_template = get_shunt_template(grid.var_factory, name='MV comparison fault', phasor=False)
        parameter: Any = next(variable for block in fault.rms_model.get_all_blocks()
                              for variable in block.event_dict if variable.name == 'b')
        for instant, reactance in ((.1, 100.0), (.3, 0.0)):
            value: float = -mv_bus.Vnom ** 2 / grid.Sbase / reactance if reactance > 0.0 else 0.0
            grid.add_rms_event(RmsEvent(device=fault, parameter=parameter, time=instant, value=value,
                                        group=events, force_step_alignment=True))
    else:
        pass
    pf: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100,
                                                                use_stored_guess=False))
    assert pf.converged
    native: np.ndarray = np.genfromtxt(directory / native_name, delimiter=',', names=True)
    for bus, winding, side in terminal_sides:
        bus_index: int = grid.buses.index(bus)
        assert abs(pf.voltage[bus_index]) == pytest.approx(native['v_' + side + '_pu'][0], abs=3e-6)
        branch_index: int = next(index for index, name in enumerate(pf.branch_names) if name == winding.name)
        assert pf.Sf[branch_index].real == pytest.approx(native['p_' + side + '_mw'][0], abs=1e-4)
        assert pf.Sf[branch_index].imag == pytest.approx(native['q_' + side + '_mvar'][0], abs=1e-4)
    options: RmsOptions = RmsOptions(time_step=.001, simulation_time=.5, max_iter=50,
                                     tolerance=1e-9, initialization_method=RmsInitializationMethod.Explicit,
                                     verbose=0, block_string_cache_path=str(tmp_path / 'block_cache.sqlite'))
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    for bus, winding, side in terminal_sides:
        voltage_var: Any = bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
        assert problem.get_x0()[problem.uid2idx_vars[voltage_var.uid]] == pytest.approx(
            abs(pf.voltage[grid.buses.index(bus)]))
    problem.set_events_group(events)
    problem.reset_boundary_update_state(0.0)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=.5, h=.001, max_iter=50, tolerance=1e-9)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged and np.isfinite(values).all()
    assert times[-1] == pytest.approx(.5)
    columns: list[np.ndarray] = [times]
    column_names: list[str] = ['time_s']
    for bus, winding, side in terminal_sides:
        voltage_var = bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
        voltage: np.ndarray = values[:, problem.uid2idx_vars[voltage_var.uid]]
        columns.append(voltage)
        column_names.append('v_' + side + '_pu')
    for bus, winding, side in terminal_sides:
        for reference, prefix, suffix in ((VarPowerFlowReferenceType.Pf, 'p_', '_mw'),
                                          (VarPowerFlowReferenceType.Qf, 'q_', '_mvar')):
            flow_var: Any = winding.rms_model.external_mapping[reference]
            flow: np.ndarray = values[:, problem.uid2idx_vars[flow_var.uid]] * grid.Sbase
            columns.append(flow)
            column_names.append(prefix + side + suffix)
    trace: np.ndarray = np.column_stack(columns)
    np.savetxt(tmp_path / ('elmtr3_fault_veragrid.csv' if disturbed else 'elmtr3_baseline_veragrid.csv'),
               trace, delimiter=',', header=','.join(column_names), comments='')
    if disturbed:
        assert native['v_mv_pu'][0] - np.min(native['v_mv_pu']) > .05
    else:
        pass
    column_index: int
    field: str
    for column_index, field in enumerate(column_names[1:], start=1):
        native_aligned: np.ndarray = np.interp(times, native['time_s'], native[field])
        error: float = float(np.max(np.abs(trace[:, column_index] - native_aligned)))
        if field.startswith('v_'):
            assert error < 1.2e-4, (field, error)
        elif field.startswith('p_'):
            assert error < .0012, (field, error)
        else:
            assert error < .003, (field, error)
