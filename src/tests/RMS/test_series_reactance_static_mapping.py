import pytest

from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Dynamic.static_parameter_mapping_unified import (
    assign_series_reactance_static_api_mapping,
)
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType as Param


def test_series_reactance_maps_physical_admittance() -> None:
    sending = Bus(Vnom=110.0)
    receiving = Bus(Vnom=110.0)
    branch = SeriesReactance(
        bus_from=sending, bus_to=receiving, r=0.001, x=-0.02
    )
    template = get_line_rms_template(vfactory=VarFactory())
    line_block = template.block.children[0]
    values = {}

    assign_series_reactance_static_api_mapping(
        series_reactance=branch,
        mdl=line_block,
        problem_mapping=values,
        logger=None,
    )

    admittance = 1.0 / complex(branch.R, branch.X)
    assert values[line_block.api_obj_mapping[Param.g]].value == pytest.approx(
        admittance.real
    )
    assert values[line_block.api_obj_mapping[Param.b]].value == pytest.approx(
        admittance.imag
    )
    assert values[line_block.api_obj_mapping[Param.bsh]].value == 0.0
