"""Check the distinct ULM line shell at the EMT study boundary."""

from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Emt.line.ulm_line_emt_template import get_ulm_line_emt_template
from VeraGridEngine.enumerations import DeviceType, EmtLineTypes


def test_ulm_template_exposes_distinct_terminal_layout() -> None:
    """The ULM shell exposes both voltage terminals and retained history sources.

    :return: None.
    """
    factory: VarFactory = VarFactory()
    model: EmtModelTemplate = get_ulm_line_emt_template(factory, phN=True, phA=False, phB=True, phC=False)
    assert model.tpe == DeviceType.LineDevice
    assert model.block.name == EmtLineTypes.ULM.value
    assert model.block.name != EmtLineTypes.J_Marti.value
    assert [voltage.name for voltage in model.block.in_vars] == ['vf_N', 'vf_B', 'vt_N', 'vt_B']
    assert [current.name for current in model.block.event_dict] == ['Ih_f_N', 'Ih_f_B', 'Ih_t_N', 'Ih_t_B']
