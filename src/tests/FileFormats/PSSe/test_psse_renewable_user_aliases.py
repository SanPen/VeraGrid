# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check imported revision-33 renewable aliases against the solved generator operating point."""
import numpy as np
import pytest
import VeraGridEngine.api as gce

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import dynamic_record_name
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.common.voltage_source_template import VoltageSourceBuild
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes, VarPowerFlowReferenceType
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


@pytest.mark.parametrize('electrical_name', ('REECBU1', 'REECCU1'))
@pytest.mark.parametrize('backend', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized))
@pytest.mark.parametrize('machine_base', (50., 100.))
@pytest.mark.parametrize('controlled', (False, True))
def test_renewable_alias_initializes_from_solved_generator_allocation(backend: RmsProblemTypes, machine_base: float,
                                                             controlled: bool, electrical_name: str, wrapped: bool = False) -> None:
    """Fixed-Q and PV hosts start from their own solved P/Q on either base.

    :param backend: RMS power-balance evaluator.
    :param machine_base: Generator rating in MVA.
    :param controlled: Whether power flow controls generator voltage.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    case.generators[0].MBASE = machine_base
    case.generators[0].PG = 20.
    case.generators[0].QG = 5.
    case.buses[0].IDE = 2
    case.buses[1].IDE = 3
    source: str = (
        "1 'REGCAU1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
        + "1 '" + electrical_name + "' '01' 0 0 0 0 1 .8 1.2 0 -.05 .05 0 1 -1 0 .05 "
        + ".4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 "
        + ("-1" if electrical_name == 'REECCU1' else "0") + " 1.2 .02 "
    )
    if electrical_name == 'REECCU1':
        source += "0 .8 .3 1 .8 1.2 1.2 1.2 0 .8 .3 1 .8 1.2 1.2 1.2 3600 .5 .9 .1 "
    else:
        pass
    source += '/'
    if wrapped:
        source = source.replace("1 'REGCAU1' '01'", "1 'USRMDL' '01' 'REGCAU1' 101 1 1 14 3 4")
        allocation: str = '102 0 5 45 7 6' if electrical_name == 'REECCU1' else '102 0 5 25 6 4'
        source = source.replace("1 '" + electrical_name + "' '01'",
                                "1 'USRMDL' '01' '" + electrical_name + "' " + allocation)
    else:
        pass
    assert case.add_auxiliary(parse_dyr(source, version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is not None, [entry.message for entry in case.conversion_report.entries]
    grid.generators[0].is_controlled = controlled
    grid.add_load(grid.buses[0], gce.Load(name='load', P=10., Q=2.))
    reference: gce.Generator = gce.Generator(name='reference', P=0.)
    grid.add_generator(grid.buses[1], reference)
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, grid.var_factory)
        else:
            pass
    set_rms_model(reference, VoltageSourceBuild(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: gce.RmsEventsGroup = gce.RmsEventsGroup(name='load step')
    grid.add_rms_events_group(group)
    power = next(var for block in grid.loads[0].rms_model.get_all_blocks()
                 for var in block.event_dict if var.name == 'Pl0')
    grid.add_rms_event(gce.RmsEvent(device=grid.loads[0], parameter=power, time=.005, value=-.12,
                                    group=group, force_step_alignment=True))
    pf: gce.PowerFlowResults = gce.power_flow(grid, gce.PowerFlowOptions(), scn_idx=0)
    assert pf.converged
    driver: RmsSimulationDriver = RmsSimulationDriver(grid, gce.RmsOptions(
        time_step=.001, simulation_time=.01, initialization_method=RmsInitializationMethod.Explicit,
        problem_type=backend, verbose=0), pf_results=pf)
    driver.run()
    assert driver.logger.error_count() == 0, str(driver.logger)
    assert driver.results.well_initialized[0] and driver.results.converged[0]
    host = grid.generators[0].rms_model
    values: np.ndarray = driver.results.get_vars_data([host.external_mapping[VarPowerFlowReferenceType.P],
                                                       host.external_mapping[VarPowerFlowReferenceType.Q],
                                                       host.external_mapping[VarPowerFlowReferenceType.Vm],
                                                       host.out_vars[2], host.out_vars[3]])
    assert values[0, 0] == pytest.approx(pf.gen_p[0] / grid.Sbase, abs=1e-5)
    assert values[0, 1] == pytest.approx(pf.gen_q[0] / grid.Sbase, abs=1e-5)
    np.testing.assert_allclose(values[:, 0], machine_base / grid.Sbase * values[:, 2] * values[:, 3],
                               atol=1e-7, rtol=1e-6)
    np.testing.assert_allclose(values[:, 1], machine_base / grid.Sbase * values[:, 2] * values[:, 4],
                               atol=1e-7, rtol=1e-6)
    if controlled:
        assert abs(pf.gen_q[0] - case.generators[0].QG) > .1
    else:
        assert pf.gen_q[0] == pytest.approx(case.generators[0].QG, abs=1e-5)
    assert np.max(np.abs(values[:, 2] - values[0, 2])) > 1e-6


@pytest.mark.parametrize('name,count', (('REECBU1', 25), ('REECCU1', 45)))
def test_user_name_preserves_ordered_fields_and_flags(name: str, count: int) -> None:
    """Revision-33 direct records retain all named fields in source order.

    :param name: Source electrical controller name.
    :param count: Number of CON values.
    :return: None.
    """
    common: tuple[str, ...] = ('VDIP', 'VUP', 'TRV', 'DBD1', 'DBD2', 'KQV', 'IQH1', 'IQL1', 'VREF0',
                               'TP', 'QMAX', 'QMIN', 'VMAX', 'VMIN', 'KQP', 'KQI', 'KVP', 'KVI',
                               'TIQ', 'DPMAX', 'DPMIN', 'PMAX', 'PMIN', 'IMAX', 'TPORD')
    storage: tuple[str, ...] = ('VQ1', 'IQ1', 'VQ2', 'IQ2', 'VQ3', 'IQ3', 'VQ4', 'IQ4',
                                'VP1', 'IP1', 'VP2', 'IP2', 'VP3', 'IP3', 'VP4', 'IP4',
                                'T', 'SOCINI', 'SOCMAX', 'SOCMIN')
    text: str = "1 '" + name + "' '01' 0 1 0 1 0 " + ' '.join(str(i) for i in range(1, count + 1)) + ' /'
    record = parse_dyr(text, version=33).records[0]
    assert record.icons == (0, 1, 0, 1, 0)
    assert tuple(parameter.name for parameter in record.parameters) == (common if count == 25 else common + storage)
    assert record.constants == tuple(float(i) for i in range(1, count + 1))


@pytest.mark.parametrize('name', ('REECBU1', 'REECCU1'))
def test_user_name_preserves_remote_measurement_rejection(name: str) -> None:
    """Unreviewed remote sensing rejects the entire source assembly.

    :param name: Source electrical controller name.
    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    suffix: str = ('0 .8 .3 1 .8 1.2 1.2 1.2 0 .8 .3 1 .8 1.2 1.2 1.2 3600 .5 .9 .1 '
                   if name == 'REECCU1' else '')
    pmin: str = '-1' if name == 'REECCU1' else '0'
    data: str = ("1 'REGCAU1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
                 + "1 '" + name + "' '01' 2 0 0 0 1 .8 1.2 0 -.05 .05 0 1 -1 0 .05 "
                 + '.4 -.4 1.1 .9 0 0 0 0 .02 99 -99 1 ' + pmin + ' 1.2 .02 ' + suffix + '/')
    assert case.add_auxiliary(parse_dyr(data, version=33))
    grid: gce.MultiCircuit = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any('local' in entry.message.lower() for entry in case.conversion_report.entries)


@pytest.mark.parametrize('name,count,allocation', (('REECBU1', 25, '102 0 5 25 6 4'),
                                                    ('REECCU1', 45, '102 0 5 45 7 6')))
def test_wrapper_fields_and_allocation(name: str, count: int, allocation: str) -> None:
    """Wrapper and direct records retain identical ordered flags and constants.

    :param name: Electrical controller identifier.
    :param count: Number of CON values.
    :param allocation: Published six-field allocation.
    :return: None.
    """
    values: str = '0 1 0 1 0 ' + ' '.join(str(i) for i in range(1, count + 1)) + ' /'
    direct = parse_dyr("1 '" + name + "' '01' " + values, version=33).records[0]
    wrapped = parse_dyr("1 'USRMDL' '01' '" + name + "' " + allocation + ' ' + values, version=33).records[0]
    assert wrapped.icons == direct.icons
    assert wrapped.constants == direct.constants
    assert tuple(p.name for p in wrapped.parameters) == tuple(p.name for p in direct.parameters)


@pytest.mark.parametrize('name', ('REECBU1', 'REECCU1'))
def test_wrapper_connected_pv(name: str) -> None:
    """Run the parsed wrapper on a connected solved-PV network.

    :param name: Electrical controller identifier.
    :return: None.
    """
    test_renewable_alias_initializes_from_solved_generator_allocation(
        RmsProblemTypes.PowerBalance, 50., True, name, wrapped=True)


@pytest.mark.parametrize('name,count,allocation', (('REECBU1', 25, '102 0 5 25 7 4'),
                                                    ('REECCU1', 45, '102 0 5 45 6 6')))
def test_wrapper_unknown_allocation_is_not_bound(name: str, count: int, allocation: str) -> None:
    """An unreviewed internal allocation must not acquire the renewable binding.

    :param name: Electrical controller identifier.
    :param count: Number of CON values.
    :param allocation: Altered allocation.
    :return: None.
    """
    values: str = '0 1 0 1 0 ' + ' '.join(str(i) for i in range(1, count + 1)) + ' /'
    record = parse_dyr("1 'USRMDL' '01' '" + name + "' " + allocation + ' ' + values, version=33).records[0]
    assert record.user_schema is None
    assert dynamic_record_name(record) == 'USRMDL'


def test_regcau1_wrapper_allocation_and_fields() -> None:
    """The reviewed converter wrapper retains its flags and parameters; unknown allocations stay unbound.

    :return: None.
    """
    values: str = '1 ' + ' '.join(str(i) for i in range(1, 15)) + ' /'
    direct = parse_dyr("1 'REGCAU1' '01' " + values, version=33).records[0]
    valid = parse_dyr("1 'USRMDL' '01' 'REGCAU1' 101 1 1 14 3 4 " + values, version=33).records[0]
    unknown = parse_dyr("1 'USRMDL' '01' 'REGCAU1' 101 1 1 14 4 4 " + values, version=33).records[0]
    assert valid.icons == direct.icons
    assert valid.constants == direct.constants
    assert tuple(p.name for p in valid.parameters) == tuple(p.name for p in direct.parameters)
    assert dynamic_record_name(valid) == 'REGCAU1'
    assert unknown.user_schema is None
    assert dynamic_record_name(unknown) == 'USRMDL'
