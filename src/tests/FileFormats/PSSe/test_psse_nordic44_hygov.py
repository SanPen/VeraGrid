# SPDX-License-Identifier: MPL-2.0
"""Preserve a real Nordic44 hydro governor through DYR conversion."""

import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import PsseDynamicBinding, build_controller, dynamic_binding
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def test_nordic44_hygov_preserves_distinct_droop_and_other_fields() -> None:
    """Convert the multiline 3115/1 source record without changing its twelve constants.

    :return: None.
    """
    source: str = ("3115 'HYGOV' 1 0.60000E-01 0.40000 5.0000 0.50000E-01\n"
                   '0.20000 0.10000 1.0000 0.0000 1.0000\n'
                   '1.0577 0.50000 0.10000 /')
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    assert record.status is RecordStatus.VALID
    assert record.identifier == 3115 and record.equipment_id == '1'
    binding: PsseDynamicBinding | None = dynamic_binding('HYGOV')
    assert binding is not None
    template: RmsModelTemplate = build_controller(record, binding, VarFactory(), 'nordic', .5)
    values: dict[str, float] = dict()
    variable: Var
    expression: Expr
    block: Block
    for block in template.block.get_all_blocks():
        for variable, expression in block.event_dict.items():
            if isinstance(expression, Const) and expression.value is not None:
                values[variable.name] = float(expression.value)
            else:
                pass
    expected: dict[str, float] = dict(Rperm=.06, Rtemp=.4, Tr=5., Tf=.05, Tg=.2,
                                      Velm=.1, Gmax=1., Gmin=0., Tw=1., At=1.0577,
                                      Dturb=.5, Qnl=.1)
    name: str
    value: float
    for name, value in expected.items():
        assert values[name + '_nordic'] == pytest.approx(value)
