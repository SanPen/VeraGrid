"""Native shunt electrical contracts must survive DGS import and power flow."""
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    """Collect the native reference cases without a module-level mutable catalogue.

    :param metafunc: Pytest collection request.
    :return: None.
    """
    if 'native_case' in metafunc.fixturenames:
        directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmshnt_pf2024_20261113/electrical_reference'
        manifest: dict[str, Any] = json.loads((directory / 'manifest.json').read_text())
        cases: list[dict[str, Any]] = manifest['files']
        metafunc.parametrize('native_case', cases, ids=list(case['file'] for case in cases))
    else:
        pass


def test_native_shunt_power_flow(native_case: dict[str, Any]) -> None:
    """Match native terminal voltage and consumed P/Q after importing each topology.

    :param native_case: Native calculation record and source DGS hash.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmshnt_pf2024_20261113/electrical_reference'
    path: Path = directory / native_case['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == native_case['sha256']
    assert native_case['load_flow_code'] == 0
    assert native_case['export_code'] == 0
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    shunt: Any = next(device for device in grid.get_injection_devices_iter() if device.name == 'Contract shunt')
    result: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100, use_stored_guess=False))
    assert result.converged
    index: int = grid.buses.index(shunt.bus)
    voltage: float = float(abs(result.voltage[index]))
    # Native float32 setpoints and finite-precision ASCII fields bound exact voltage parity.
    assert voltage == pytest.approx(native_case['native_voltage_pu'], abs=1e-7)
    assert shunt.G * voltage ** 2 == pytest.approx(native_case['native_p_mw_consumed'], abs=2e-5)
    # C-type resonance amplifies the seven-digit ASCII capacitance rounding to about 22 VAr.
    assert -shunt.B * voltage ** 2 == pytest.approx(native_case['native_q_mvar_consumed'], abs=5e-5)
    assert shunt.step == native_case['connected']

    if native_case['connection'] == 1 and native_case['connected'] == 3:
        # Every electrical topology must retain its solved native P/Q during RMS initialization.
        events: RmsEventsGroup = RmsEventsGroup(name='Native shunt baseline')
        grid.add_rms_events_group(events)
        options: RmsOptions = RmsOptions(time_step=.001, simulation_time=.1, max_iter=50,
            tolerance=1e-9, initialization_method=RmsInitializationMethod.Explicit, verbose=0)
        problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=result, logger=logger)
        problem.set_events_group(events)
        solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(problem=problem,
            t0=0.0, t_end=.1, h=.001, max_iter=50, tolerance=1e-9)
        times: np.ndarray
        values: np.ndarray
        initialized: bool
        converged: bool
        times, values, initialized, converged = solver.simulate()
        assert initialized and converged
        assert times[-1] == pytest.approx(.1)
        assert np.isfinite(values).all()
        for reference, expected in ((VarPowerFlowReferenceType.P, -native_case['native_p_mw_consumed']),
                                    (VarPowerFlowReferenceType.Q, -native_case['native_q_mvar_consumed'])):
            variable: Any = shunt.rms_model.external_mapping[reference]
            trace: np.ndarray = values[:, problem.uid2idx_vars[variable.uid]] * grid.Sbase
            assert np.max(np.abs(trace - expected)) < 2e-5
    else:
        pass
