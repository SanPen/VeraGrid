# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import os

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.fmu_template import FmuTemplate


def test_copy():
    list_grids = ['IEEE14_types_test.gridcal',
                  'IEEE30-27_29_1.gridcal',
                  'IEEE39_trafo.gridcal',
                  'IEEE118-1_3_1-3_5_1.gridcal']
    for lg in list_grids:

        fname = os.path.join('data', 'grids', lg)

        original_circuit = gce.FileOpen(fname).open()
        copy_of_circuit = original_circuit.copy()

        original_circuit.set_snapshot_time_unix(0)
        copy_of_circuit.set_snapshot_time_unix(0)

        for o1, o2 in zip(original_circuit.items(), copy_of_circuit.items()):
            assert id(o1) != id(o2)

        ok, logger = original_circuit.compare_circuits(copy_of_circuit, skip_internals=True)
        assert ok


def test_copy_preserves_connected_fluid_and_facility_assets() -> None:
    """Copy a connected hydro plant and keep its assets independent.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name='Hydro')
    facility: gce.Facility = gce.Facility(name='Plant')
    grid.add_facility(facility)
    bus: gce.Bus = gce.Bus(name='Bus')
    grid.add_bus(bus)
    generator: gce.Generator = gce.Generator(name='Generator')
    generator.facility = facility
    grid.add_generator(bus=bus, api_obj=generator)
    node: gce.FluidNode = gce.FluidNode(name='Reservoir')
    grid.add_fluid_node(node)
    turbine: gce.FluidTurbine = gce.FluidTurbine(name='Turbine', generator=generator)
    grid.add_fluid_turbine(node=node, api_obj=turbine)
    grid.comments = 'Hydro plant'

    copied: gce.MultiCircuit = grid.copy()
    copied_turbine: gce.FluidTurbine = copied.get_fluid_turbines()[0]
    copied_generator: gce.Generator = copied.get_generators()[0]
    assert copied.comments == grid.comments
    assert copied_turbine is not turbine
    assert copied_turbine.plant is copied.get_fluid_nodes()[0]
    assert copied_turbine.generator is copied_generator
    assert copied_generator.facility is copied.get_facilities()[0]
    copied_generator.P = 12.0
    assert generator.P != copied_generator.P


def test_copied_dynamic_templates_keep_device_selection() -> None:
    """Keep template selector types and host references when copying a circuit.

    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = gce.Bus(name='Bus')
    grid.add_bus(bus)
    generator: gce.Generator = gce.Generator(name='Generator')
    grid.add_generator(bus=bus, api_obj=generator)
    rms: RmsModelTemplate = RmsModelTemplate(name='RMS')
    emt: EmtModelTemplate = EmtModelTemplate(name='EMT')
    fmu: FmuTemplate = FmuTemplate(name='FMU')
    rms.device = generator
    emt.device = generator
    fmu.device = generator
    grid.add_rms_model(rms)
    grid.add_emt_model(emt)
    grid.add_fmu_template(fmu)

    copied: gce.MultiCircuit = grid.copy()
    for original, duplicate in ((rms, copied.rms_models[0]),
                                (emt, copied.emt_models[0]),
                                (fmu, copied.fmu_templates[0])):
        assert duplicate.device is copied.get_generators()[0]
        assert duplicate.pointer_dev_tpes == original.pointer_dev_tpes
        assert duplicate.pointer_dev_tpes is not original.pointer_dev_tpes
