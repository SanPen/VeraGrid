# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Native ElmSvs controlled-node resolution must not fall back to the local bus silently."""
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.dgs_rms_preparation import prepare_dgs_circuit_for_rms
from VeraGridEngine.IO.dgs.parser.dynamics.dyn_dgs_parser import DynDgsParser
from VeraGridEngine.IO.dgs.parser.equipment.dgs_injection_conversions import add_elmsvs_devices



import pytest

import VeraGridEngine.Devices as dev
from VeraGridEngine.basic_structures import Logger

import VeraGridEngine.IO.dgs.devices as dgs_dev


from VeraGridEngine.enumerations import DynamicSimulationMode



def _import_voltage_controlled_svs(control_node: str | None) ->tuple[dev.ControllableShunt, dev.Bus, Logger]:
    """Import one voltage-controlled SVC connected to a single local bus.

    :param control_node: Exported cpCtrlNode reference.
    :return: Imported shunt, its local bus and the import logger.
    """
    source: DgsCircuit = DgsCircuit()
    svs: dgs_dev.ElmSvs = dgs_dev.ElmSvs()
    svs.ID = 'svc_1'
    svs.loc_name = 'SVC North'
    svs.i_ctrl = 1
    svs.qmax = 50.0
    svs.qmin = -50.0
    svs.cpCtrlNode = control_node
    source.elmsvss.append(svs)
    grid: dev.MultiCircuit = dev.MultiCircuit()
    local: dev.Bus = dev.Bus(name='local', Vnom=110.0)
    grid.add_bus(local)
    logger: Logger = Logger()
    add_elmsvs_devices(dgs_grid=source, grid=grid, stacubic_dict=dict({'svc_1': list((0,))}),
                        use_vsc_for_injections=False, logger=logger,
                        cubics_by_objid=dict(), bus_by_term_id=dict({'local_term': local}))
    shunt: dev.ControllableShunt = grid.controllable_shunts[0]
    return shunt, local, logger


def test_unresolved_svs_control_node_is_warned() -> None:
    """A named but missing controlled node keeps the local fallback and is reported.

    :return: None.
    """
    shunt: dev.ControllableShunt
    local: dev.Bus
    logger: Logger
    shunt, local, logger = _import_voltage_controlled_svs('missing_term')
    assert shunt.control_bus is None or shunt.control_bus is local
    warnings: list[str] = list(f'{entry.device} {entry.msg}' for entry in logger.entries
                               if entry.device_class == 'ElmSvs' and 'missing_term' in entry.msg
                               and entry.device == 'SVC North' and entry.severity.name == 'Warning')
    assert len(warnings) == 1, warnings


@pytest.mark.parametrize('control_node', (None, '', 'local_term'))
def test_local_or_resolved_svs_control_node_is_not_warned(control_node: str | None) -> None:
    """An empty reference means local control; a resolved one needs no report.

    :param control_node: Exported cpCtrlNode reference.
    :return: None.
    """
    logger: Logger
    logger = _import_voltage_controlled_svs(control_node)[2]
    assert not any(entry.device_class == 'ElmSvs' for entry in logger.entries)


@pytest.mark.parametrize('controlled', (False, True))
@pytest.mark.parametrize('use_parser', (False, True))
def test_svs_dynamics_belong_to_rms_preparation(controlled: bool, use_parser: bool) -> None:
    """Build standalone SVC dynamics after static conversion and preserve composites.

    :param controlled: Whether an active composite owns the physical SVC.
    :param use_parser: Exercise the parser or the standalone preparation entry point.
    :return: None.
    """
    source: DgsCircuit = DgsCircuit()
    svs: dgs_dev.ElmSvs = dgs_dev.ElmSvs()
    svs.ID = 'svc_phase'
    svs.loc_name = 'SVC phase boundary'
    svs.i_ctrl = 1
    svs.qmin = -50.0
    svs.qmax = 50.0
    source.elmsvss.append(svs)
    if controlled:
        composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
        composite.ID = 'controller'
        composite.outserv = 0
        composite.pelm = list((svs.ID,))
        source.elmcomps.append(composite)
    else:
        pass
    grid: dev.MultiCircuit = dev.MultiCircuit()
    bus: dev.Bus = dev.Bus(name='SVC bus', Vnom=110.0)
    grid.add_bus(bus)
    logger: Logger = Logger()
    add_elmsvs_devices(dgs_grid=source, grid=grid,
                       stacubic_dict=dict(((svs.ID, list((0,))),)),
                       use_vsc_for_injections=False, logger=logger,
                       cubics_by_objid=dict(), bus_by_term_id=dict())
    shunt: dev.ControllableShunt = grid.controllable_shunts[0]
    assert shunt.rms_model.empty()
    assert shunt.rms_template is None
    parser: DynDgsParser = DynDgsParser(source, grid, DynamicSimulationMode.RMS, logger)
    if use_parser:
        parser.prepare_dgs_circuit_for_rms()
    else:
        prepare_dgs_circuit_for_rms(grid, set(), logger, dgs_circuit=source)
    if controlled:
        # A failed or pending controller must not silently become a held SVC.
        assert shunt.rms_model.empty()
    else:
        assert not shunt.rms_model.empty()
        assert shunt.rms_template.name == 'DGS native SVC held susceptance'
        template: object = shunt.rms_template
        model: object = shunt.rms_model
        # An active composite discovered later cannot replace an installed model.
        composite = dgs_dev.ElmComp()
        composite.ID = 'later_controller'
        composite.outserv = 0
        composite.pelm = list((svs.ID,))
        source.elmcomps.append(composite)
        parser.prepare_dgs_circuit_for_rms()
        assert shunt.rms_template is template
        assert shunt.rms_model is model
