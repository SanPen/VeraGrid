"""Current-meter base selections verified against a nonzero native VSC case."""

from VeraGridEngine.IO.dgs.parser.bindings.dgs_rms_measurement_binding import build_current_alias_expressions, get_ac_current_meter_unit_scale


import json
import math
from pathlib import Path

import pytest

from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.static_generator import StaticGenerator
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
import VeraGridEngine.IO.dgs.devices as dgs_dev
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var

from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.enumerations import VarPowerFlowReferenceType

DATA = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_vsc_measurements_pf2024'


def test_native_current_output_bases_match_connected_rating_and_user_current():
    oracle = json.loads((DATA/'powerfactory_current_units_20261110.json').read_text())
    assert oracle['temporary_meter_deleted']
    physical, rated, user = oracle['cases']
    rating = oracle['converter_rating']
    nominal_current = rating['Snom']/(math.sqrt(3.)*rating['Unom'])
    assert all(case['initialization_code'] == 0 for case in oracle['cases'])
    for channel in ('s:i1r', 's:i1i'):
        assert physical['outputs'][channel]/rated['outputs'][channel] == pytest.approx(nominal_current)
        assert physical['outputs'][channel]/user['outputs'][channel] == pytest.approx(user['Inom'])


@pytest.mark.parametrize('mode', [0, 1, 2])
def test_ac_meter_uses_physical_rating_or_user_defined_current_base(mode):
    grid = MultiCircuit()
    bus = Bus(Vnom=110.)
    initialize_bus_rms(bus, grid.var_factory)
    converter = VSC(bus_to=bus, rate=450.)
    active = grid.var_factory.add_var('Pt')
    reactive = grid.var_factory.add_var('Qt')
    converter.rms_model.external_mapping.update({VarPowerFlowReferenceType.Pt: active,
                                                 VarPowerFlowReferenceType.Qt: reactive})
    meter = dgs_dev.StaImea()
    meter.i_mode, meter.Inom = mode, 2.
    expressions = build_current_alias_expressions(meter, ['ir_A', 'ii_A'], bus, converter, 0, 100.)
    values = {active.uid: .8, reactive.uid: .3,
              bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vm].uid: 1.,
              bus.rms_model.external_mapping[VarPowerFlowReferenceType.Va].uid: 0.}
    scale = 100./450. if mode == 1 else 100./(math.sqrt(3.)*110.)/(2. if mode == 2 else 1.)
    assert expressions['ir_A'].eval_uid(values) == pytest.approx(-.8*scale)
    assert expressions['ii_A'].eval_uid(values) == pytest.approx(.3*scale)


@pytest.mark.parametrize('nominal', [0., -1., float('nan'), float('inf')])
def test_user_current_base_requires_positive_finite_nominal(nominal):
    meter = dgs_dev.StaImea()
    meter.i_mode, meter.Inom = 2, nominal
    with pytest.raises(ValueError, match='positive Inom'):
        get_ac_current_meter_unit_scale(meter, Bus(Vnom=110.), 100.)


@pytest.mark.parametrize("voltage_controlled", (False, True))
def test_generator_current_meter_keeps_current_controller_at_equilibrium(voltage_controlled: bool) -> None:
    """Use the same equipment base for a current reference and its feedback.

    :param voltage_controlled: Select a Generator or a fixed-P/Q StaticGenerator host.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    bus: Bus = Bus(Vnom=110.0)
    initialize_bus_rms(bus, grid.var_factory)
    source: Generator | StaticGenerator
    if voltage_controlled:
        source = Generator(Snom=335.0)
    else:
        source = StaticGenerator(Snom=335.0)
    active: Var = grid.var_factory.add_var("P")
    reactive: Var = grid.var_factory.add_var("Q")
    source.rms_model.external_mapping.update(dict(((VarPowerFlowReferenceType.P, active),
                                                  (VarPowerFlowReferenceType.Q, reactive))))
    meter: dgs_dev.StaImea = dgs_dev.StaImea()
    meter.i_mode = 1
    expressions: dict[str, Expr] = build_current_alias_expressions(
        meter, list(("ir", "ii")), bus, source, 0, grid.Sbase)
    voltage: float = 0.9924310480094948
    angle: float = -1.0835601795245393
    values: dict[int, float] = dict(((active.uid, 0.7), (reactive.uid, 0.0),
        (bus.rms_model.E(VarPowerFlowReferenceType.Vm).uid, voltage),
        (bus.rms_model.E(VarPowerFlowReferenceType.Va).uid, angle)))
    measured_direct: float = (math.cos(angle) * expressions["ir"].eval_uid(values)
                              + math.sin(angle) * expressions["ii"].eval_uid(values))
    reference_direct: float = 0.7 * grid.Sbase / (source.Snom * voltage)
    # The REGC current-loop integrator must see zero input at the solved point.
    state_derivative: float = 70.0 * (reference_direct - measured_direct)
    assert abs(state_derivative) < 1.0e-6
