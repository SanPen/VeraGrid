# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Built-in transformers catalogue."""

from math import sqrt
from VeraGridEngine.Devices.Branches.transformer_type import TransformerType
from VeraGridEngine.enumerations import WindingType


def get_transformer_catalogue() -> list[TransformerType]:
    """Create the built-in transformers catalogue.

    :return: Independent catalogue objects.
    """
    catalogue: list[TransformerType] = [
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.13201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.3, no_load_current=0.17201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.13201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.3, no_load_current=0.17201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=18.0, iron_losses=3.2, no_load_current=0.128, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=17.5, iron_losses=3.75, no_load_current=0.15, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.13201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.3, no_load_current=0.17201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.13201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.3, no_load_current=0.17201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.13201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.3, no_load_current=0.17201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.13201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.3, no_load_current=0.17201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=18.0, iron_losses=3.15, no_load_current=0.12601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV DTTHIL  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=13.9, iron_losses=3.35, no_load_current=0.13401, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=18.5, iron_losses=4.2, no_load_current=0.16801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV DOTEL 2500/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=25.0, iron_losses=2.5, no_load_current=0.10001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV DOTE 2500/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=25.0, iron_losses=3.5, no_load_current=0.14001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV 4.8 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=15.5, iron_losses=4.8, no_load_current=0.192, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 10/0.4 kV 3.3 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=3.3, no_load_current=0.132, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.75, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.75, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.95, no_load_current=0.1475, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.0, iron_losses=3.45, no_load_current=0.1725, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.75, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.75, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.75, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=2.75, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.5, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.3, iron_losses=2.7, no_load_current=0.13501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV DTTHIL  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=12.0, iron_losses=2.85, no_load_current=0.14251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.5, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV DOTEL 2000/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=21.5, iron_losses=2.1, no_load_current=0.10501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV DOTE 2000/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=21.5, iron_losses=2.9, no_load_current=0.14501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV 3.9 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=12.7, iron_losses=3.9, no_load_current=0.195, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 10/0.4 kV 2.8 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=13.0, iron_losses=2.8, no_load_current=0.14, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=13.0, iron_losses=2.2, no_load_current=0.1375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.5, iron_losses=2.7, no_load_current=0.16875, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.7, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=11.8, iron_losses=2.07, no_load_current=0.129385, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DTTHIL  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=8.8, iron_losses=2.3, no_load_current=0.14376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.5, iron_losses=2.65, no_load_current=0.165635, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DTKa SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=13.0, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DT 1600/10 F SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.5, iron_losses=2.8, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DOTEL 1600/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=17.0, iron_losses=1.6, no_load_current=0.10001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV DOTE 1600/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=17.0, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV 2.8 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=10.5, iron_losses=2.8, no_load_current=0.175, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 10/0.4 kV 2.18 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=10.9, iron_losses=2.18, no_load_current=0.13625, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.88, no_load_current=0.15041, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=2.4, no_load_current=0.19201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.88, no_load_current=0.15041, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=2.4, no_load_current=0.19201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.7, iron_losses=1.95, no_load_current=0.156, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.2, iron_losses=2.4, no_load_current=0.192, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.88, no_load_current=0.15041, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=2.4, no_load_current=0.19201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.88, no_load_current=0.15041, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=2.4, no_load_current=0.19201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.88, no_load_current=0.15041, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=2.4, no_load_current=0.19201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.88, no_load_current=0.15041, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=2.4, no_load_current=0.19201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.5, iron_losses=1.75, no_load_current=0.14001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV DTTHIL  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=7.5, iron_losses=1.9, no_load_current=0.15201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.9, iron_losses=2.25, no_load_current=0.18001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV DT 1250/10 F SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.0, iron_losses=2.3, no_load_current=0.18401, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV DOTEL 1250/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=13.5, iron_losses=1.35, no_load_current=0.10801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV DOTE 1250/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=13.5, iron_losses=2.0, no_load_current=0.16001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV 2.4 GEAFOL/FC', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=9.5, iron_losses=2.4, no_load_current=0.192, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV 2.4 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=8.8, iron_losses=2.4, no_load_current=0.192, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 10/0.4 kV 1.87 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=9.1, iron_losses=1.87, no_load_current=0.1496, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=1.56, no_load_current=0.15601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=1.56, no_load_current=0.15601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.7, iron_losses=1.5, no_load_current=0.15, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.3, iron_losses=1.9, no_load_current=0.19, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=1.56, no_load_current=0.15601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=1.56, no_load_current=0.15601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=1.56, no_load_current=0.15601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=1.56, no_load_current=0.15601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.2, iron_losses=1.43, no_load_current=0.14301, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DTTHIL  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=6.1, iron_losses=1.6, no_load_current=0.16001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.05, no_load_current=0.20501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DTKa SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.7, iron_losses=2.1, no_load_current=0.21001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DT 1000/10 F SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.5, iron_losses=2.0, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DT 1000   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.2, iron_losses=1.7, no_load_current=0.17001, short_circuit_voltage=5.5),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DOTEL 1000/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=10.5, iron_losses=1.1, no_load_current=0.11001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV DOTE 1000/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=10.5, iron_losses=1.7, no_load_current=0.17001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV 2.1 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=7.5, iron_losses=2.1, no_load_current=0.21, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV 2 GEAFOL/FC', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.0, iron_losses=2.0, no_load_current=0.2, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV 2 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=7.9, iron_losses=2.0, no_load_current=0.2, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV 1.6 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.2, iron_losses=1.6, no_load_current=0.16, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='1 MVA 10/0.4 kV 1.56 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.2, iron_losses=1.56, no_load_current=0.156, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.0, iron_losses=1.35, no_load_current=0.16875, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=6.9, iron_losses=1.7, no_load_current=0.2125, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.0, iron_losses=1.3, no_load_current=0.16251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV DTTHIL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=5.0, iron_losses=1.45, no_load_current=0.18126, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.5, iron_losses=1.65, no_load_current=0.20626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV DT 800/10 F SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.8, iron_losses=1.7, no_load_current=0.21251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV DOTEL 800/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.5, iron_losses=0.98, no_load_current=0.12251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV DOTE 800/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.5, iron_losses=1.5, no_load_current=0.18751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV 1.8 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=6.6, iron_losses=1.8, no_load_current=0.225, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV 1.7 GEAFOL/FC', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=6.8, iron_losses=1.7, no_load_current=0.2125, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV 1.7 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=6.6, iron_losses=1.7, no_load_current=0.2125, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV 1.4 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.4, no_load_current=0.175, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.8 MVA 10/0.4 kV 1.33 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.33, no_load_current=0.16625, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn6 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn6 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn6 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn6 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.5, no_load_current=0.238105, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn0 6wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn0 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn0 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Yyn0 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.5, no_load_current=0.238105, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.8, iron_losses=1.18, no_load_current=0.1873016, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.3, iron_losses=1.55, no_load_current=0.2460317, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn7 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn7 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn7 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn7 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.5, no_load_current=0.238105, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn5 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn5 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn5 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn5 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.5, no_load_current=0.238105, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn11 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn11 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn11 4wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn11 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.5, no_load_current=0.238105, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn1 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn1 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn1 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV Dyn1 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.5, no_load_current=0.238105, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DTTHYL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.0, iron_losses=0.95, no_load_current=0.150804, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.12, no_load_current=0.177788, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.4, no_load_current=0.222232, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DTKa SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.5, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DT 630/10 F SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.5, iron_losses=1.45, no_load_current=0.230169, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DT 630   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.6, no_load_current=0.253978, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DOTNL 630/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=8.4, iron_losses=0.88, no_load_current=0.139693, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DOTN 630/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=8.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DOTEL 630/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.5, iron_losses=0.85, no_load_current=0.134931, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV DOTE 630/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.5, iron_losses=1.3, no_load_current=0.206359, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV 1.5 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=5.8, iron_losses=1.5, no_load_current=0.2380952, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV 1.4 GEAFOL/FC', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.1, iron_losses=1.4, no_load_current=0.2222222, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV 1.4 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=5.6, iron_losses=1.4, no_load_current=0.2222222, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV 1.17 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.17, no_load_current=0.1857143, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 10/0.4 kV 1.09 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.09, no_load_current=0.1730159, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn6 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=0.94, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn6 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn6 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.0, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn6 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn0 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=0.94, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn0 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn0 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.0, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Yyn0 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.07, no_load_current=0.214, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.2, iron_losses=1.38, no_load_current=0.276, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn7 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=0.94, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn7 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn7 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.0, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn7 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn5 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=0.94, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn5 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn5 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.0, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn5 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn11 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=0.94, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn11 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn11 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.0, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn11 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn1 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=0.94, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn1 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn1 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.0, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV Dyn1 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DTTHYL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.3, iron_losses=0.82, no_load_current=0.16401, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.1, iron_losses=0.95, no_load_current=0.19001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.1, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DT 500/10 F SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.3, no_load_current=0.26001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DT 500   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.4, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DOTNL 500/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=7.15, iron_losses=0.75, no_load_current=0.15001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DOTN 500/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=7.15, iron_losses=0.98, no_load_current=0.19601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DOTEL 500/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=0.72, no_load_current=0.14401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV DOTE 500/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV 1.3 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=4.2, iron_losses=1.3, no_load_current=0.26, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV 1.2 GEAFOL/FC', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.2, iron_losses=1.2, no_load_current=0.24, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV 1.2 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.0, iron_losses=1.2, no_load_current=0.24, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV 1.01 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=4.8, iron_losses=1.01, no_load_current=0.202, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 10/0.4 kV 0.94 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=4.7, iron_losses=0.94, no_load_current=0.188, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn6 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=0.78, no_load_current=0.19501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn6 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.0, no_load_current=0.25001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn6 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.88, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn6 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn0 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=0.78, no_load_current=0.19501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn0 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.0, no_load_current=0.25001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn0 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.88, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Yyn0 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.3, iron_losses=0.95, no_load_current=0.2375, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.22, no_load_current=0.305, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn7 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=0.78, no_load_current=0.19501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn7 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.0, no_load_current=0.25001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn7 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.88, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn7 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn5 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=0.78, no_load_current=0.19501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn5 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.0, no_load_current=0.25001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn5 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.88, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn5 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn11 6wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=0.78, no_load_current=0.19501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn11 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.0, no_load_current=0.25001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn11 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.88, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn11 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn1 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=0.78, no_load_current=0.19501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn1 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.0, iron_losses=1.0, no_load_current=0.25001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn1 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.88, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV Dyn1 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DTTHYL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.67, no_load_current=0.16751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.83, no_load_current=0.20751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DTTH  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=1.05, no_load_current=0.26251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DTKa SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.5, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DT 400/10 F   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.6, iron_losses=1.15, no_load_current=0.28751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DT 400   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.6, iron_losses=1.25, no_load_current=0.31251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DOTNL 400/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=6.0, iron_losses=0.625, no_load_current=0.15626, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DOTN 400/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=6.0, iron_losses=0.815, no_load_current=0.20376, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DOTEL 400/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.6, iron_losses=0.6, no_load_current=0.15001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV DOTE 400/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.6, iron_losses=0.93, no_load_current=0.23251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV 1.15 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=3.7, iron_losses=1.15, no_load_current=0.2875, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV 1 GEAFOL/FC', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.4, iron_losses=1.0, no_load_current=0.25, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV 1 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=3.9, iron_losses=1.0, no_load_current=0.25, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV 0.9 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.3, iron_losses=0.9, no_load_current=0.225, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 10/0.4 kV 0.78 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.1, iron_losses=0.78, no_load_current=0.195, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn6 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.64, no_load_current=0.203185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn6 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn6 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.73, no_load_current=0.231756, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn6 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn0 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.64, no_load_current=0.203185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn0 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn0 4wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.73, no_load_current=0.231756, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Yyn0 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.2, iron_losses=0.87, no_load_current=0.2761905, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.12, no_load_current=0.3555556, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn7 6wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.64, no_load_current=0.203185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn7 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn7 4wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.73, no_load_current=0.231756, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn7 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn5 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.64, no_load_current=0.203185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn5 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn5 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.73, no_load_current=0.231756, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn5 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn11 6wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.64, no_load_current=0.203185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn11 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn11 4wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.73, no_load_current=0.231756, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn11 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn1 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.64, no_load_current=0.203185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn1 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.1, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn1 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.73, no_load_current=0.231756, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV Dyn1 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.65, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV DT 315/10 F   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.95, no_load_current=0.301597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV DT 315   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.0, no_load_current=0.31747, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV DOTNL 315/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.9, iron_losses=0.52, no_load_current=0.165089, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV DOTN 315/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.9, iron_losses=0.68, no_load_current=0.215883, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV DOTE 315/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.9, iron_losses=0.77, no_load_current=0.244454, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV 0.95 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.5, iron_losses=0.95, no_load_current=0.3015873, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV 0.82 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.4, iron_losses=0.82, no_load_current=0.2603175, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV 0.74 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.6, iron_losses=0.74, no_load_current=0.2349206, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 10/0.4 kV 0.64 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.8, iron_losses=0.64, no_load_current=0.2031746, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 0.4/10kV DOTEL 315/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.9, iron_losses=0.5, no_load_current=0.15874, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn6 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn6 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.69, no_load_current=0.27601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn6 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.62, no_load_current=0.24801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn6 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn0 6wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn0 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.69, no_load_current=0.27601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn0 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.62, no_load_current=0.24801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Yyn0 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV ET 250/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV ET 250  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn7 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn7 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.69, no_load_current=0.27601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn7 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.62, no_load_current=0.24801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn7 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn5 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn5 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.69, no_load_current=0.27601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn5 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.62, no_load_current=0.24801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn5 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn11 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn11 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.69, no_load_current=0.27601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn11 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.62, no_load_current=0.24801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn11 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn1 6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn1 6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.69, no_load_current=0.27601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn1 4 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.62, no_load_current=0.24801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV Dyn1 4 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.32801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.5, no_load_current=0.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DTKa SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.2, iron_losses=0.8, no_load_current=0.32001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DT 250/10 F   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.8, no_load_current=0.32001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DT 250   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.2, iron_losses=0.9, no_load_current=0.36001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DOTNL 250/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=4.1, iron_losses=0.435, no_load_current=0.17401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DOTN 250/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=4.1, iron_losses=0.57, no_load_current=0.22801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DOTEL 250/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.25, iron_losses=0.42, no_load_current=0.16801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV DOTE 250/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.25, iron_losses=0.65, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.82 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.82, no_load_current=0.328, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.77 Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=2.9, iron_losses=0.77, no_load_current=0.308, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.69 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.69, no_load_current=0.276, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.64 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.64, no_load_current=0.256, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.6 Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.6, no_load_current=0.24, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.54 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.4, iron_losses=0.54, no_load_current=0.216, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.5 Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=2.9, iron_losses=0.77, no_load_current=0.308, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 10/0.4 kV 0.4 Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.6, no_load_current=0.24, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.52, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.69, no_load_current=0.34501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.52, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.69, no_load_current=0.34501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.5, iron_losses=0.55, no_load_current=0.275, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.5, iron_losses=0.7, no_load_current=0.35, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.52, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.69, no_load_current=0.34501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.52, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.69, no_load_current=0.34501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.52, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.69, no_load_current=0.34501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.52, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.75, iron_losses=0.69, no_load_current=0.34501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV DT 200/10 F   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.3, iron_losses=0.65, no_load_current=0.32501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV DT 200   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.8, iron_losses=0.75, no_load_current=0.37501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV DOTNL 200/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.6, iron_losses=0.355, no_load_current=0.17751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV DOTN 200/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.6, iron_losses=0.445, no_load_current=0.22251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV DOTEL 200/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.85, iron_losses=0.36, no_load_current=0.18001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV DOTE 200/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.85, iron_losses=0.55, no_load_current=0.27501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV 0.69 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.65, iron_losses=0.69, no_load_current=0.345, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV 0.57 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.8, iron_losses=0.57, no_load_current=0.285, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV 0.54 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.6, iron_losses=0.54, no_load_current=0.27, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 10/0.4 kV 0.44 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.9, iron_losses=0.44, no_load_current=0.22, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38126, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38126, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.5, iron_losses=0.45, no_load_current=0.28125, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.4, iron_losses=0.55, no_load_current=0.34375, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV ET 160/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.1, iron_losses=0.58, no_load_current=0.36251, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV ET 160  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.1, iron_losses=0.58, no_load_current=0.36251, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38126, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38126, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38126, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38126, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.6, iron_losses=0.35, no_load_current=0.21876, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DTKa 4 SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.6, iron_losses=0.58, no_load_current=0.36251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DTKa 3.8 SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.4, iron_losses=0.58, no_load_current=0.36251, short_circuit_voltage=3.8),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DT 160/10 F   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.65, no_load_current=0.40626, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DT 160   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.63, no_load_current=0.39376, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DOTNL 160/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=3.1, iron_losses=0.295, no_load_current=0.184385, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DOTN 160/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=3.1, iron_losses=0.39, no_load_current=0.24376, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DOTEL 160/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.35, iron_losses=0.3, no_load_current=0.18751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV DOTE 160/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.35, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV 6 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.4, iron_losses=0.48, no_load_current=0.3, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV 4 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.48, no_load_current=0.3, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV 0.61 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.3, iron_losses=0.61, no_load_current=0.38125, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 10/0.4 kV 0.37 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.4, iron_losses=0.37, no_load_current=0.23125, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.52, no_load_current=0.41601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.52, no_load_current=0.41601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=1.9, iron_losses=0.5, no_load_current=0.40001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.52, no_load_current=0.41601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.52, no_load_current=0.41601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.52, no_load_current=0.41601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.52, no_load_current=0.41601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV DOTNL 125/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.65, iron_losses=0.255, no_load_current=0.20401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV DOTN 125/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.65, iron_losses=0.34, no_load_current=0.27201, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV DOTEL 125/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.05, iron_losses=0.255, no_load_current=0.20401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV DOTE 125/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.05, iron_losses=0.39, no_load_current=0.31201, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV 0.52 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=1.9, iron_losses=0.52, no_load_current=0.416, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV 0.41 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.41, no_load_current=0.328, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV 0.4 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.4, no_load_current=0.32, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.125 MVA 10/0.4 kV 0.31 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.0, iron_losses=0.31, no_load_current=0.248, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Yyn6 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Yyn0 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Trafo Union wnr', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.9, iron_losses=0.35, no_load_current=0.35, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Trafo Union', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.9, iron_losses=0.45, no_load_current=0.45, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV ET 100/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.5, iron_losses=0.42, no_load_current=0.42001, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV ET 100  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.5, iron_losses=0.42, no_load_current=0.42001, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn7 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn5 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn5 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn11 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV Dyn1 ASEA', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.1, iron_losses=0.27, no_load_current=0.27001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DTKa 4 SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.95, iron_losses=0.45, no_load_current=0.45001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DTKa 3.8 SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.85, iron_losses=0.45, no_load_current=0.45001, short_circuit_voltage=3.8),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DT 100/10 F  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.51, no_load_current=0.51001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DT 100  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.44, no_load_current=0.44001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DOTNL 100/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.15, iron_losses=0.21, no_load_current=0.21001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DOTN 100/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.15, iron_losses=0.29, no_load_current=0.29001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DOTEL 100/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.75, iron_losses=0.21, no_load_current=0.21001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV DOTE 100/10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.75, iron_losses=0.32, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV 6 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV 4 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.34, no_load_current=0.34, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV 0.44 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.6, iron_losses=0.44, no_load_current=0.44, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 10/0.4 kV 0.27 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.7, iron_losses=0.27, no_load_current=0.27, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.075 MVA 10/0.4 kV 0.36 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.075, copper_losses=1.35, iron_losses=0.36, no_load_current=0.48, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.075 MVA 10/0.4 kV 0.28 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.075, copper_losses=1.35, iron_losses=0.28, no_load_current=0.3733333, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.063 MVA 10/0.4 kV ET 63/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.063, copper_losses=1.05, iron_losses=0.3, no_load_current=0.4762, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.063 MVA 10/0.4 kV ET 63  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.063, copper_losses=1.05, iron_losses=0.3, no_load_current=0.4762, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.063 MVA 10/0.4 kV DTKa 4 SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.063, copper_losses=1.4, iron_losses=0.36, no_load_current=0.571439, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.063 MVA 10/0.4 kV DTKa 3.8 SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.063, copper_losses=1.4, iron_losses=0.36, no_load_current=0.571439, short_circuit_voltage=3.8),
        TransformerType(frequency=50.0, name='0.063 MVA 10/0.4 kV DT 63/10 F  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.063, copper_losses=1.35, iron_losses=0.42, no_load_current=0.666677, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.063 MVA 10/0.4 kV DT 63  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.063, copper_losses=1.2, iron_losses=0.33, no_load_current=0.52382, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.05 MVA 10/0.4 kV DTTHL SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.3, iron_losses=0.18, no_load_current=0.36001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.05 MVA 10/0.4 kV 0.28 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.0, iron_losses=0.28, no_load_current=0.56, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.05 MVA 10/0.4 kV 0.22 GEAFOL', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.05, iron_losses=0.22, no_load_current=0.44, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.04 MVA 10/0.4 kV ET 40/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.04, copper_losses=0.75, iron_losses=0.22, no_load_current=0.55001, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.04 MVA 10/0.4 kV ET 40  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.04, copper_losses=0.75, iron_losses=0.22, no_load_current=0.55001, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.04 MVA 10/0.4 kV DT 40  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.04, copper_losses=0.9, iron_losses=0.27, no_load_current=0.67501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.025 MVA 10/0.4 kV ET 25/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.025, copper_losses=0.55, iron_losses=0.15, no_load_current=0.60001, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.025 MVA 10/0.4 kV ET 25  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.025, copper_losses=0.55, iron_losses=0.15, no_load_current=0.60001, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.025 MVA 10/0.4 kV DT 25   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.025, copper_losses=0.7, iron_losses=0.2, no_load_current=0.80001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.016 MVA 10/0.4 kV ET 16/23  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.016, copper_losses=0.45, iron_losses=0.11, no_load_current=0.68751, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.016 MVA 10/0.4 kV ET 16  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.016, copper_losses=0.45, iron_losses=0.11, no_load_current=0.68751, short_circuit_voltage=3.75),
        TransformerType(frequency=50.0, name='0.016 MVA 10/0.4 kV DT 16   SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.016, copper_losses=0.45, iron_losses=0.15, no_load_current=0.93751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.01 MVA 10/0.4 kV DT 10  SGB', hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.01, copper_losses=0.35, iron_losses=0.12, no_load_current=1.20001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.05 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.4, iron_losses=0.2, no_load_current=0.40001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.05 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.3, iron_losses=0.275, no_load_current=0.55001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV 0.37 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.8, iron_losses=0.37, no_load_current=0.37, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV 0.48 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.8, iron_losses=0.48, no_load_current=0.48, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV DOTE 100/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.75, iron_losses=0.32, no_load_current=0.32001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV DOTEL 100/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.75, iron_losses=0.21, no_load_current=0.21001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV DOTN 100/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.15, iron_losses=0.305, no_load_current=0.30501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV DOTNL 100/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.15, iron_losses=0.22, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.3, iron_losses=0.3, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.1, iron_losses=0.375, no_load_current=0.37501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.1, iron_losses=0.53, no_load_current=0.53, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.1 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=2.1, iron_losses=0.4, no_load_current=0.4, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV 0.43 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.15, iron_losses=0.43, no_load_current=0.344, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV 0.55 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.15, iron_losses=0.55, no_load_current=0.44, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV DOTE 125/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.05, iron_losses=0.39, no_load_current=0.31201, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV DOTEL 125/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.05, iron_losses=0.255, no_load_current=0.20401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV DOTN 125/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.65, iron_losses=0.36, no_load_current=0.28801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV DOTNL 125/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.65, iron_losses=0.265, no_load_current=0.21201, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.3, iron_losses=0.57, no_load_current=0.45601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.125 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.125, copper_losses=2.4, iron_losses=0.45, no_load_current=0.36001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV 0.51 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.6, iron_losses=0.51, no_load_current=0.31875, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV 0.65 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.6, iron_losses=0.65, no_load_current=0.40625, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV DOTE 160/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.35, iron_losses=0.46, no_load_current=0.28751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV DOTEL 160/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.35, iron_losses=0.3, no_load_current=0.18751, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV DOTN 160/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=3.1, iron_losses=0.41, no_load_current=0.25626, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV DOTNL 160/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=3.1, iron_losses=0.31, no_load_current=0.19376, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.9, iron_losses=0.39, no_load_current=0.24376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.5, iron_losses=0.48, no_load_current=0.30001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=2.8, iron_losses=0.65, no_load_current=0.40625, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.16 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.16, copper_losses=3.0, iron_losses=0.52, no_load_current=0.325, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV 0.59 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.1, iron_losses=0.59, no_load_current=0.295, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV 0.75 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.9, iron_losses=0.75, no_load_current=0.375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV DOTE 200/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.85, iron_losses=0.55, no_load_current=0.27501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV DOTEL 200/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=2.85, iron_losses=0.36, no_load_current=0.18001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV DOTN 200/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.6, iron_losses=0.465, no_load_current=0.23251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV DOTNL 200/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.6, iron_losses=0.37, no_load_current=0.18501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.0, iron_losses=0.73, no_load_current=0.365, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.2 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.2, copper_losses=3.1, iron_losses=0.63, no_load_current=0.31501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV 0.45 Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.6, iron_losses=0.8, no_load_current=0.32001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV 0.57 Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.7, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV 0.67 Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.6, iron_losses=0.8, no_load_current=0.32001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV 0.69 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.69, no_load_current=0.276, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV 0.8 Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.7, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV 0.88 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.352, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV DOTE 250/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.25, iron_losses=0.65, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV DOTEL 250/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.25, iron_losses=0.42, no_load_current=0.16801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV DOTN 250/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=4.1, iron_losses=0.57, no_load_current=0.22801, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV DOTNL 250/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=4.1, iron_losses=0.435, no_load_current=0.17401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.5, iron_losses=0.55, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.0, iron_losses=0.65, no_load_current=0.26001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.35201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.35201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.35201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.35201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.35201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.88, no_load_current=0.35201, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.25 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=3.3, iron_losses=0.67, no_load_current=0.26801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV 0.82 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.2603175, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV 1.05 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.3333333, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV DOTE 315/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.9, iron_losses=0.77, no_load_current=0.244454, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV DOTEL 315/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=3.9, iron_losses=0.5, no_load_current=0.15874, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV DOTN 315/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.9, iron_losses=0.68, no_load_current=0.215883, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV DOTNL 315/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.9, iron_losses=0.52, no_load_current=0.165089, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.333343, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.333343, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.333343, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.333343, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.5, iron_losses=1.23, no_load_current=0.3904762, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.7, iron_losses=0.95, no_load_current=0.3015873, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.333343, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=1.05, no_load_current=0.333343, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.315 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.315, copper_losses=4.0, iron_losses=0.82, no_load_current=0.260327, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV 0.94 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.235, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV 1.2 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.3, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV 1.2 GEAFOL/FC', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.5, iron_losses=1.2, no_load_current=0.3, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DOTE 400/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.6, iron_losses=0.93, no_load_current=0.23251, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DOTEL 400/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.6, iron_losses=0.6, no_load_current=0.15001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DOTN 400/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=6.0, iron_losses=0.815, no_load_current=0.20376, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DOTNL 400/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=6.0, iron_losses=0.625, no_load_current=0.15626, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.1, no_load_current=0.27501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.87, no_load_current=0.21751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.9, no_load_current=0.22501, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.23501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.23501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.23501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.23501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.7, iron_losses=1.35, no_load_current=0.3375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=5.5, iron_losses=1.05, no_load_current=0.2625, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.23501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=1.2, no_load_current=0.30001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.4 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.4, copper_losses=4.8, iron_losses=0.94, no_load_current=0.23501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV 1.09 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.7, iron_losses=1.09, no_load_current=0.218, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV 1.4 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.0, iron_losses=1.4, no_load_current=0.28, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV 1.4 GEAFOL/FC', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.4, iron_losses=1.4, no_load_current=0.28, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DOTE 500/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DOTEL 500/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.5, iron_losses=0.72, no_load_current=0.14401, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DOTN 500/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=7.15, iron_losses=0.98, no_load_current=0.19601, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DOTNL 500/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=7.15, iron_losses=0.75, no_load_current=0.15001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.2, no_load_current=0.24001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=0.95, no_load_current=0.19001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=5.1, iron_losses=1.15, no_load_current=0.23001, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.5, no_load_current=0.3, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.4, iron_losses=1.17, no_load_current=0.234, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.4, no_load_current=0.28001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.5 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.5, copper_losses=6.0, iron_losses=1.1, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV 1.29 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.6, iron_losses=1.29, no_load_current=0.2047619, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV 1.65 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.2619048, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV 1.65 GEAFOL/FC', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.4, iron_losses=1.65, no_load_current=0.2619048, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DOTE 630/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.5, iron_losses=1.3, no_load_current=0.206359, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DOTEL 630/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.5, iron_losses=0.85, no_load_current=0.134931, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DOTN 630/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=8.4, iron_losses=1.15, no_load_current=0.18255, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DOTNL 630/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=8.4, iron_losses=0.88, no_load_current=0.139693, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.38, no_load_current=0.219058, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.1, no_load_current=0.174613, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV DTTHXL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.3, iron_losses=1.25, no_load_current=0.198423, short_circuit_voltage=4.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.27, no_load_current=0.201597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.27, no_load_current=0.201597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.27, no_load_current=0.201597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.27, no_load_current=0.201597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=7.6, iron_losses=1.65, no_load_current=0.2619048, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=8.1, iron_losses=1.27, no_load_current=0.2015873, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.27, no_load_current=0.201597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.65, no_load_current=0.261915, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.63 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.63, copper_losses=6.9, iron_losses=1.27, no_load_current=0.201597, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV 1.48 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.0, iron_losses=1.48, no_load_current=0.185, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV 1.9 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.0, iron_losses=1.9, no_load_current=0.2375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV 1.9 GEAFOL/FC', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.5, iron_losses=1.9, no_load_current=0.2375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV DOTE 800/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.5, iron_losses=1.5, no_load_current=0.18751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV DOTEL 800/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.5, iron_losses=0.98, no_load_current=0.12251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.7, iron_losses=1.85, no_load_current=0.23126, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV DTTHIL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=5.3, iron_losses=1.6, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.5, iron_losses=1.4, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.46, no_load_current=0.18251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.9, no_load_current=0.23751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.46, no_load_current=0.18251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.9, no_load_current=0.23751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.46, no_load_current=0.18251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.9, no_load_current=0.23751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.9, no_load_current=0.23751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.46, no_load_current=0.18251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.4, iron_losses=1.8, no_load_current=0.225, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=7.6, iron_losses=1.63, no_load_current=0.20375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.9, no_load_current=0.23751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.46, no_load_current=0.18251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.9, no_load_current=0.23751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='0.8 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.8, copper_losses=8.1, iron_losses=1.46, no_load_current=0.18251, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV 1.79 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.79, no_load_current=0.179, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV 2.3 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.9, iron_losses=2.3, no_load_current=0.23, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV 2.3 GEAFOL/FC', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.8, iron_losses=2.3, no_load_current=0.23, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV DOTE 1000/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=10.5, iron_losses=1.7, no_load_current=0.17001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV DOTEL 1000/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=10.5, iron_losses=1.1, no_load_current=0.11001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.0, iron_losses=2.25, no_load_current=0.22501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV DTTHIL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=6.5, iron_losses=1.73, no_load_current=0.17301, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.7, iron_losses=1.55, no_load_current=0.15501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.75, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=2.3, no_load_current=0.23001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.75, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=2.3, no_load_current=0.23001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.75, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=2.3, no_load_current=0.23001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=2.3, no_load_current=0.23001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.75, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.2, iron_losses=2.0, no_load_current=0.2, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.0, iron_losses=1.8, no_load_current=0.18, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=2.3, no_load_current=0.23001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.75, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=2.3, no_load_current=0.23001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=9.6, iron_losses=1.75, no_load_current=0.17501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV 2.11 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.2, iron_losses=2.11, no_load_current=0.1688, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV 2.7 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.4, iron_losses=2.7, no_load_current=0.216, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV 2.7 GEAFOL/FC', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.4, iron_losses=2.7, no_load_current=0.216, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV DOTE 1250/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=13.5, iron_losses=2.0, no_load_current=0.16001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV DOTEL 1250/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=13.5, iron_losses=1.35, no_load_current=0.10801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.3, iron_losses=2.75, no_load_current=0.22001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV DTTHIL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=7.6, iron_losses=2.2, no_load_current=0.17601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=10.6, iron_losses=2.0, no_load_current=0.16001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.08, no_load_current=0.16641, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.7, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.08, no_load_current=0.16641, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.7, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.08, no_load_current=0.16641, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.7, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.7, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.08, no_load_current=0.16641, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.0, iron_losses=2.75, no_load_current=0.22, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.27, no_load_current=0.1816, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.7, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.08, no_load_current=0.16641, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.7, no_load_current=0.21601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.25 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.25, copper_losses=11.5, iron_losses=2.08, no_load_current=0.16641, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV 2.42 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=13.5, iron_losses=2.42, no_load_current=0.15125, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV 3.1 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=11.7, iron_losses=3.1, no_load_current=0.19375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV DOTE 1600/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=17.0, iron_losses=2.2, no_load_current=0.13751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV DOTEL 1600/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=17.0, iron_losses=1.6, no_load_current=0.10001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=13.3, iron_losses=3.2, no_load_current=0.20001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV DTTHIL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=9.4, iron_losses=2.5, no_load_current=0.15626, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=13.0, iron_losses=2.25, no_load_current=0.140635, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=2.4, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=3.1, no_load_current=0.19376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=2.4, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=3.1, no_load_current=0.19376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=2.4, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=3.1, no_load_current=0.19376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=3.1, no_load_current=0.19376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=2.4, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.3, iron_losses=3.1, no_load_current=0.19375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=12.8, iron_losses=2.55, no_load_current=0.159375, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=3.1, no_load_current=0.19376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=2.4, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=3.1, no_load_current=0.19376, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='1.6 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=1.6, copper_losses=14.0, iron_losses=2.4, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV 3 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.7, iron_losses=3.0, no_load_current=0.15, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV 4.5 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=14.2, iron_losses=4.5, no_load_current=0.225, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV DOTE 2000/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=21.5, iron_losses=2.9, no_load_current=0.14501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV DOTEL 2000/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=21.5, iron_losses=2.1, no_load_current=0.10501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.9, iron_losses=4.3, no_load_current=0.21501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV DTTHIL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=12.5, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.2, iron_losses=2.95, no_load_current=0.14751, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=4.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=4.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=4.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=4.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.0, iron_losses=3.65, no_load_current=0.1825, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=15.3, iron_losses=3.1, no_load_current=0.155, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=4.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=4.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.0, copper_losses=16.7, iron_losses=3.1, no_load_current=0.15501, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV 3.8 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.3, iron_losses=3.8, no_load_current=0.152, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV 5.3 GEAFOL', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=17.6, iron_losses=5.3, no_load_current=0.212, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV DOTE 2500/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=25.0, iron_losses=3.5, no_load_current=0.14001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV DOTEL 2500/20  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=25.0, iron_losses=2.5, no_load_current=0.10001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV DTTH  SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=19.0, iron_losses=4.7, no_load_current=0.18801, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV DTTHIL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=14.0, iron_losses=3.75, no_load_current=0.15001, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV DTTHL SGB', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=18.5, iron_losses=3.4, no_load_current=0.13601, short_circuit_voltage=6.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=3.8, no_load_current=0.15201, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn1 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=5.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn1 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=3.8, no_load_current=0.15201, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn11 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=5.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn11 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=3.8, no_load_current=0.15201, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn5 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=5.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn7 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=5.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Dyn7 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=3.8, no_load_current=0.15201, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Trafo Union', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=17.5, iron_losses=3.95, no_load_current=0.158, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Trafo Union wnr', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=18.0, iron_losses=3.35, no_load_current=0.134, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Yyn0 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=5.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Yyn0 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=3.8, no_load_current=0.15201, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Yyn6 ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=5.0, no_load_current=0.20001, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='2.5 MVA 20/0.4 kV Yyn6 wnr ASEA', hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=2.5, copper_losses=20.0, iron_losses=3.8, no_load_current=0.15201, short_circuit_voltage=8.0),
        TransformerType(frequency=50.0, name='210 MVA 132/15.75 kV', hv_nominal_voltage=132.0, lv_nominal_voltage=15.75, nominal_power=210.0, copper_losses=410.0, iron_losses=0.0, no_load_current=0.26, short_circuit_voltage=12.5),
        TransformerType(frequency=50.0, name='25 MVA 20/10 kV', hv_nominal_voltage=20.0, lv_nominal_voltage=10.0, nominal_power=25.0, copper_losses=102.76, iron_losses=10.96, no_load_current=0.1, short_circuit_voltage=10.3),
        TransformerType(frequency=50.0, name='255 MVA 380/19 kV', hv_nominal_voltage=380.0, lv_nominal_voltage=19.0, nominal_power=255.0, copper_losses=310.0, iron_losses=0.0, no_load_current=0.0, short_circuit_voltage=16.0),
        TransformerType(frequency=50.0, name='47 MVA 33/11 kV', hv_nominal_voltage=33.0, lv_nominal_voltage=11.0, nominal_power=47.0, copper_losses=97.0, iron_losses=0.0, no_load_current=0.0, short_circuit_voltage=15.0),
        TransformerType(frequency=50.0, name='50 MVA 139/10.5 kV', hv_nominal_voltage=139.3, lv_nominal_voltage=10.5, nominal_power=50.0, copper_losses=188.098, iron_losses=32.745, no_load_current=0.085, short_circuit_voltage=10.08),
        TransformerType(frequency=50.0, name='55 MVA 139/10.5 kV', hv_nominal_voltage=139.3, lv_nominal_voltage=10.5, nominal_power=55.0, copper_losses=168.743, iron_losses=31.51, no_load_current=0.078, short_circuit_voltage=10.04),
        TransformerType(frequency=50.0, name='90 MVA 132/33 kV', hv_nominal_voltage=132.0, lv_nominal_voltage=33.0, nominal_power=90.0, copper_losses=249.876, iron_losses=44.907, no_load_current=0.068, short_circuit_voltage=13.18),
        TransformerType(frequency=50.0, name='TSO@30MVA_A', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=30.0, copper_losses=124.0, iron_losses=13.37, no_load_current=0.0, short_circuit_voltage=11.5),
        TransformerType(frequency=50.0, name='TSO@30MVA_B', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=30.0, copper_losses=124.0, iron_losses=13.6, no_load_current=0.0, short_circuit_voltage=11.5),
        TransformerType(frequency=50.0, name='TSO@80MVA_A', hv_nominal_voltage=132.0, lv_nominal_voltage=30.0, nominal_power=80.0, copper_losses=210.1, iron_losses=34.5, no_load_current=0.0, short_circuit_voltage=12.9),
        TransformerType(frequency=50.0, name='TSO@80MVA_B', hv_nominal_voltage=132.0, lv_nominal_voltage=30.0, nominal_power=80.0, copper_losses=208.851, iron_losses=38.172, no_load_current=0.0, short_circuit_voltage=12.781),
        TransformerType(frequency=50.0, name='TSO@80MVA_C', hv_nominal_voltage=220.0, lv_nominal_voltage=70.9, nominal_power=80.0, copper_losses=208.6, iron_losses=32.9, no_load_current=0.0, short_circuit_voltage=13.0),
        TransformerType(frequency=50.0, name='TSO@80MVA_D', hv_nominal_voltage=220.0, lv_nominal_voltage=70.9, nominal_power=80.0, copper_losses=208.7, iron_losses=33.2, no_load_current=0.0, short_circuit_voltage=13.1),
        TransformerType(frequency=50.0, name='TSO@125MVA_A', hv_nominal_voltage=220.0, lv_nominal_voltage=66.0, nominal_power=125.0, copper_losses=275.65, iron_losses=52.23, no_load_current=0.0, short_circuit_voltage=13.32),
        TransformerType(frequency=50.0, name='TSO@125MVA_B', hv_nominal_voltage=220.0, lv_nominal_voltage=66.0, nominal_power=125.0, copper_losses=263.67, iron_losses=52.15, no_load_current=0.0, short_circuit_voltage=13.38),
        TransformerType(frequency=50.0, name='TSO@125MVA_C', hv_nominal_voltage=225.0, lv_nominal_voltage=70.9, nominal_power=125.0, copper_losses=273.21, iron_losses=62.7, no_load_current=0.0, short_circuit_voltage=14.44),
        TransformerType(frequency=50.0, name='TSO@125MVA_D', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=125.0, copper_losses=343.188, iron_losses=288.143, no_load_current=0.0, short_circuit_voltage=13.384),
        TransformerType(frequency=50.0, name='TSO@125MVA_E', hv_nominal_voltage=230.0, lv_nominal_voltage=66.0, nominal_power=125.0, copper_losses=463.77, iron_losses=54.084, no_load_current=0.0, short_circuit_voltage=16.3),
        TransformerType(frequency=50.0, name='TSO@125MVA_F', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=125.0, copper_losses=277.68, iron_losses=63.99, no_load_current=0.0, short_circuit_voltage=14.39),
        TransformerType(frequency=50.0, name='TSO@125MVA_G', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=125.0, copper_losses=271.43, iron_losses=62.0, no_load_current=0.0, short_circuit_voltage=14.44),
        TransformerType(frequency=50.0, name='TSO@160MVA_A', hv_nominal_voltage=132.0, lv_nominal_voltage=66.0, nominal_power=160.0, copper_losses=457.07, iron_losses=64.63, no_load_current=0.0, short_circuit_voltage=14.21),
        TransformerType(frequency=50.0, name='TSO@160MVA_B', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=160.0, copper_losses=223.2, iron_losses=39.6, no_load_current=0.0, short_circuit_voltage=9.42),
        TransformerType(frequency=50.0, name='TSO@160MVA_C', hv_nominal_voltage=410.0, lv_nominal_voltage=230.0, nominal_power=160.0, copper_losses=253.072, iron_losses=35.615, no_load_current=0.0, short_circuit_voltage=9.979),
        TransformerType(frequency=50.0, name='TSO@325MVA', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=325.0, copper_losses=669.308, iron_losses=77.372, no_load_current=0.0, short_circuit_voltage=13.28),
        TransformerType(frequency=50.0, name='TSO@350MVA', hv_nominal_voltage=132.0, lv_nominal_voltage=66.0, nominal_power=350.0, copper_losses=971.45, iron_losses=84.84, no_load_current=0.0, short_circuit_voltage=22.03),
        TransformerType(frequency=50.0, name='TSO@450MVA_A', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=450.0, copper_losses=922.067, iron_losses=125.21, no_load_current=0.0, short_circuit_voltage=17.71),
        TransformerType(frequency=50.0, name='TSO@450MVA_B', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=450.0, copper_losses=885.37, iron_losses=104.9, no_load_current=0.0, short_circuit_voltage=16.9),
        TransformerType(frequency=50.0, name='TSO@450MVA_C', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=450.0, copper_losses=767.416, iron_losses=139.62, no_load_current=0.0, short_circuit_voltage=12.41),
        TransformerType(frequency=50.0, name='TSO@500MVA_A', hv_nominal_voltage=225.0, lv_nominal_voltage=70.9, nominal_power=500.0, copper_losses=856.51, iron_losses=85.1, no_load_current=0.0, short_circuit_voltage=13.37),
        TransformerType(frequency=50.0, name='TSO@500MVA_B', hv_nominal_voltage=225.0, lv_nominal_voltage=70.9, nominal_power=500.0, copper_losses=854.2, iron_losses=84.8, no_load_current=0.0, short_circuit_voltage=13.31),
        TransformerType(frequency=50.0, name='TSO@500MVA_C', hv_nominal_voltage=220.0, lv_nominal_voltage=68.0, nominal_power=500.0, copper_losses=849.89, iron_losses=85.1, no_load_current=0.0, short_circuit_voltage=13.32),
        TransformerType(frequency=50.0, name='TSO@500MVA_D', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=500.0, copper_losses=822.53, iron_losses=86.87, no_load_current=0.0, short_circuit_voltage=13.39),
        TransformerType(frequency=50.0, name='TSO@500MVA_E', hv_nominal_voltage=400.0, lv_nominal_voltage=230.0, nominal_power=500.0, copper_losses=891.59, iron_losses=85.66, no_load_current=0.0, short_circuit_voltage=13.26),
        TransformerType(frequency=50.0, name='TSO@500MVA_F', hv_nominal_voltage=132.0, lv_nominal_voltage=66.0, nominal_power=500.0, copper_losses=853.6, iron_losses=85.6, no_load_current=0.0, short_circuit_voltage=13.34),
        TransformerType(frequency=50.0, name='TSO@600MVA_A', hv_nominal_voltage=230.0, lv_nominal_voltage=66.0, nominal_power=600.0, copper_losses=817.046, iron_losses=214.82, no_load_current=0.0, short_circuit_voltage=11.3),
        TransformerType(frequency=50.0, name='TSO@600MVA_B', hv_nominal_voltage=400.0, lv_nominal_voltage=138.0, nominal_power=600.0, copper_losses=787.17, iron_losses=245.657, no_load_current=0.0, short_circuit_voltage=11.3),
        TransformerType(frequency=50.0, name='TSO@600MVA_C', hv_nominal_voltage=230.0, lv_nominal_voltage=68.0, nominal_power=600.0, copper_losses=1195.7, iron_losses=157.8, no_load_current=0.0, short_circuit_voltage=16.08),
        TransformerType(frequency=50.0, name='TSO@600MVA_D', hv_nominal_voltage=132.0, lv_nominal_voltage=66.0, nominal_power=600.0, copper_losses=825.908, iron_losses=157.99, no_load_current=0.0, short_circuit_voltage=13.8),
        TransformerType(frequency=50.0, name='TSO@600MVA_E', hv_nominal_voltage=132.0, lv_nominal_voltage=66.0, nominal_power=600.0, copper_losses=824.297, iron_losses=190.99, no_load_current=0.0, short_circuit_voltage=11.3),
    ]

    # Eaton's 10 kV class table lists these performance values for a series
    # offered at both frequencies, without separate frequency-specific values.
    # Source: https://www.eaton.com/content/dam/eaton/products/medium-voltage-power-distribution-control-systems/eaton-dry-transfomer/eaton-dry-type-transformer-catalogue-en-us.pdf#page=12
    examples: list[TransformerType] = [
        TransformerType(name='Eaton dry type 100 kVA 10/0.4 kV', frequency=50.0, hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.57, iron_losses=0.40, no_load_current=1.5, short_circuit_voltage=4.0),
        TransformerType(name='Eaton dry type 100 kVA 10/0.4 kV', frequency=60.0, hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.57, iron_losses=0.40, no_load_current=1.5, short_circuit_voltage=4.0),
        TransformerType(name='Eaton dry type 250 kVA 10/0.4 kV', frequency=50.0, hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=2.76, iron_losses=0.72, no_load_current=1.1, short_circuit_voltage=4.0),
        TransformerType(name='Eaton dry type 250 kVA 10/0.4 kV', frequency=60.0, hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=0.25, copper_losses=2.76, iron_losses=0.72, no_load_current=1.1, short_circuit_voltage=4.0),
        TransformerType(name='Eaton dry type 1000 kVA 10/0.4 kV', frequency=50.0, hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.13, iron_losses=1.77, no_load_current=0.6, short_circuit_voltage=6.0),
        TransformerType(name='Eaton dry type 1000 kVA 10/0.4 kV', frequency=60.0, hv_nominal_voltage=10.0, lv_nominal_voltage=0.4, nominal_power=1.0, copper_losses=8.13, iron_losses=1.77, no_load_current=0.6, short_circuit_voltage=6.0),
    ]
    for transformer in examples:
        transformer.comment = ('Source: Eaton dry type transformer catalogue, page 12: '
                               'https://www.eaton.com/content/dam/eaton/products/medium-voltage-power-distribution-control-systems/'
                               'eaton-dry-transfomer/eaton-dry-type-transformer-catalogue-en-us.pdf#page=12. '
                               '10/0.4 kV selected from listed voltage options; load loss at 120 °C. '
                               'The table lists 50/60 Hz without separate performance values; confirm for the selected frequency.')
    catalogue.extend(examples)

    # YINMA gives one performance table for its 50/60 Hz design.
    # Source: https://www.ymtransformer.com/resources/datasheets/s11-m-50-15-0-4/
    yinma_examples: list[TransformerType] = [
        TransformerType(name='YINMA S11-M-50/15-0.4', frequency=50.0, hv_nominal_voltage=15.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.15, iron_losses=0.15, no_load_current=1.9, short_circuit_voltage=5.0),
        TransformerType(name='YINMA S11-M-50/15-0.4', frequency=60.0, hv_nominal_voltage=15.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.15, iron_losses=0.15, no_load_current=1.9, short_circuit_voltage=5.0),
    ]
    for transformer in yinma_examples:
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.vector_group_number = 11
        transformer.comment = ('Source: YINMA S11-M-50/15-0.4 datasheet: '
                               'https://www.ymtransformer.com/resources/datasheets/s11-m-50-15-0-4/. '
                               'Losses and impedance are nominal values with stated tolerances. '
                               'The datasheet lists 50/60 Hz without separate performance values; confirm for the selected frequency.')
    catalogue.extend(yinma_examples)

    # YINMA publishes shared 50/60 Hz performance values for these models.
    # https://www.ymtransformer.com/resources/datasheets/s11-m-100-20-0-4/
    # https://www.ymtransformer.com/resources/datasheets/s11-m-50-33-20-0-4/
    yinma_20: list[TransformerType] = [
        TransformerType(name='YINMA S11-M-100/20-0.4', frequency=50.0, hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.73, iron_losses=0.22, no_load_current=1.5, short_circuit_voltage=5.5),
        TransformerType(name='YINMA S11-M-100/20-0.4', frequency=60.0, hv_nominal_voltage=20.0, lv_nominal_voltage=0.4, nominal_power=0.1, copper_losses=1.73, iron_losses=0.22, no_load_current=1.5, short_circuit_voltage=5.5),
    ]
    yinma_33: list[TransformerType] = [
        TransformerType(name='YINMA S11-M-50/33-20-0.4', frequency=50.0, hv_nominal_voltage=33.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.35, iron_losses=0.20, no_load_current=1.9, short_circuit_voltage=6.5),
        TransformerType(name='YINMA S11-M-50/33-20-0.4', frequency=60.0, hv_nominal_voltage=33.0, lv_nominal_voltage=0.4, nominal_power=0.05, copper_losses=1.35, iron_losses=0.20, no_load_current=1.9, short_circuit_voltage=6.5),
    ]
    for transformer in yinma_20:
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.vector_group_number = 11
        transformer.comment = ('Source: https://www.ymtransformer.com/resources/datasheets/s11-m-100-20-0-4/. '
                               'Losses and impedance have stated tolerances; the 50/60 Hz table does not '
                               'provide separate performance values for each frequency.')
    for transformer in yinma_33:
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.vector_group_number = 11
        transformer.comment = ('Source: https://www.ymtransformer.com/resources/datasheets/s11-m-50-33-20-0-4/. '
                               '33 kV configuration; losses and impedance have stated tolerances. The 50/60 Hz '
                               'table does not provide separate performance values for each frequency.')
    catalogue.extend(yinma_20)
    catalogue.extend(yinma_33)

    # The manufacturer gives a 50 Hz specimen rating and series electrical data.
    subia: TransformerType = TransformerType(name='SUBIA SCB18-2000/10-NX1', frequency=50.0,
                                               hv_nominal_voltage=10.0, lv_nominal_voltage=0.4,
                                               nominal_power=2.0, copper_losses=13.005, iron_losses=1.760,
                                               no_load_current=0.6, short_circuit_voltage=6.0)
    subia.comment = ('Source: https://subiapower.com/transformers/dry-type-transformers/. '
                     '50 Hz specimen ratings and SCB18 2000 kVA series table; the verification does not '
                     'give measured losses for the specimen.')
    catalogue.append(subia)

    # AESO gives test results on the 50 MVA base at the principal 72 kV tap.
    aeso: TransformerType = TransformerType(name='AESO test example 50 MVA 72/13.8 kV', frequency=60.0,
                                            hv_nominal_voltage=72.0, lv_nominal_voltage=13.8,
                                            nominal_power=50.0, copper_losses=96.0139, iron_losses=34.467,
                                            no_load_current=0.09, short_circuit_voltage=11.637)
    aeso.comment = ('Source: AESO Transformer Modelling Guide, example 2, test results and calculations: '
                    'https://www.aeso.ca/assets/linkfiles/4040.002-Rev02-Transformer-Modelling-Guide.pdf#page=90. '
                    '50 MVA base, principal tap; total load loss and impedance corrected to 85 °C; '
                    'no-load current is the rounded measured percentage.')
    catalogue.append(aeso)

    # TU Delft Nordic system study, Appendix A.3, table A.5.
    # https://repository.tudelft.nl/file/File_c88365f7-85d1-438d-a596-61646033ea69#page=73
    nordic: list[TransformerType] = [
        TransformerType(name='Nordic study 250 MVA 400/22 kV', frequency=50.0, hv_nominal_voltage=400.0, lv_nominal_voltage=22.0, nominal_power=250.0, copper_losses=0.0, iron_losses=0.0, no_load_current=0.0, short_circuit_voltage=6.0),
        TransformerType(name='Nordic study 1000 MVA 400/300 kV', frequency=50.0, hv_nominal_voltage=400.0, lv_nominal_voltage=300.0, nominal_power=1000.0, copper_losses=3000.0, iron_losses=0.0, no_load_current=0.0, short_circuit_voltage=4.0),
        TransformerType(name='Nordic study 1000 MVA 400/220 kV', frequency=50.0, hv_nominal_voltage=400.0, lv_nominal_voltage=220.0, nominal_power=1000.0, copper_losses=5000.0, iron_losses=0.0, no_load_current=0.0, short_circuit_voltage=6.0),
    ]
    for transformer in nordic:
        transformer.conn_hv = WindingType.NeutralStar
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: TU Delft, Frequency support of Non-Synchronous Generation in the Nordic '
                               'Power System in 2030, Appendix A.3, table A.5: '
                               'https://repository.tudelft.nl/file/File_c88365f7-85d1-438d-a596-61646033ea69#page=73. '
                               'System-study model, not equipment test data. Zero no-load current and losses '
                               'are source assumptions; the 250 MVA model also assumes zero load loss.')
    catalogue.extend(nordic)

    # Universidad de Sevilla photovoltaic plant study, figures 4-11 and 4-12.
    # Load loss is calculated from R = |Z| / sqrt(1 + (X/R)^2) at 188 MVA.
    # https://ereding.etsi.us.es/bibing/proyectos/abreproy/72158/fichero/TFM-2158%2BCABALLERO%2BALGAR%C3%8DN%2C%2BANTONIO%2BEDUARDO.pdf#page=35
    sevilla: list[TransformerType] = [
        TransformerType(name='Sevilla PV study transformer 1 188 MVA 230/34.5 kV', frequency=60.0,
                        hv_nominal_voltage=230.0, lv_nominal_voltage=34.5, nominal_power=188.0,
                        copper_losses=188000.0 * 0.1326 / sqrt(1.0 + 49.32452 ** 2),
                        iron_losses=98.4, no_load_current=0.084, short_circuit_voltage=13.26,
                        vector_group_number=11),
        TransformerType(name='Sevilla PV study transformer 2 188 MVA 230/34.5 kV', frequency=60.0,
                        hv_nominal_voltage=230.0, lv_nominal_voltage=34.5, nominal_power=188.0,
                        copper_losses=188000.0 * 0.1327 / sqrt(1.0 + 49.97518 ** 2),
                        iron_losses=98.9, no_load_current=0.071, short_circuit_voltage=13.27,
                        vector_group_number=11),
    ]
    for transformer in sevilla:
        transformer.conn_hv = WindingType.NeutralStar
        transformer.conn_lv = WindingType.Delta
        transformer.comment = ('Source: Universidad de Sevilla, Estudios Eléctricos Estáticos de una Planta '
                               'Fotovoltaica, figures 4-11 and 4-12: '
                               'https://ereding.etsi.us.es/bibing/proyectos/abreproy/72158/fichero/'
                               'TFM-2158%2BCABALLERO%2BALGAR%C3%8DN%2C%2BANTONIO%2BEDUARDO.pdf#page=35. '
                               '188 MVA ONAF model; load loss derived from the published impedance and X/R '
                               'on that base. No-load current is taken as reported on the model base.')
    catalogue.extend(sevilla)
    catalogue.extend(get_published_transformer_examples())
    catalogue.extend(get_iberian_transformer_examples())
    catalogue.extend(get_international_transformer_examples())
    catalogue.extend(get_power_and_distribution_examples())
    return catalogue


def get_published_transformer_examples() -> list[TransformerType]:
    """Create transformer examples with their source and modelling limitations.

    :return: Independent transformer types.
    """
    examples: list[TransformerType] = list()

    # GE SCB9 power transformers, catalogue section 13: kVA, no-load W,
    # load W at 120 °C, no-load current %, and short-circuit voltage %.
    ge_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (630, 1600, 6700, 0.9, 6), (800, 1800, 7800, 0.9, 6),
        (1000, 2200, 9200, 0.9, 6), (1250, 2500, 11000, 0.8, 6),
        (1600, 3000, 13400, 0.8, 6), (2000, 4000, 16000, 0.7, 6),
        (2500, 4800, 18900, 0.7, 6), (3150, 5700, 22000, 0.6, 7),
        (4000, 6800, 26500, 0.6, 7), (5000, 8000, 31400, 0.5, 7),
        (6300, 9500, 37200, 0.5, 7),
    )
    for power, iron, load, current, voltage in ge_rows:
        for frequency in (50.0, 60.0):
            transformer: TransformerType = TransformerType(
                name=f'GE SCB9 {power:g} kVA 10/6 kV', frequency=frequency,
                hv_nominal_voltage=10.0, lv_nominal_voltage=6.0, nominal_power=power / 1000.0,
                iron_losses=iron / 1000.0, copper_losses=load / 1000.0,
                no_load_current=current, short_circuit_voltage=voltage, vector_group_number=11)
            transformer.conn_hv = WindingType.FloatingStar
            transformer.conn_lv = WindingType.Delta
            transformer.comment = ('Source: GE Consumer & Industrial SCB catalogue, section 13: '
                                   'https://geua.com.ua/download/%D0%A2%D0%B5%D1%85%D0%BD.%20%D0%BA%D0%B0%D1%82%D0%B0%D0%BB%D0%BE%D0%B3%20%D1%82%D1%80%D0%B0%D0%BD%D1%81%D1%84%D0%BE%D1%80%D0%BC%D0%B0%D1%82%D0%BE%D1%80%D1%8B%20Wave%20Cast%20%28eng%29.pdf#page=18. '
                                   '10/6 kV selected from listed options; load loss at 120 °C. Catalogue lists '
                                   '50 or 60 Hz without separate performance values; confirm at selected frequency.')
            examples.append(transformer)

    # Eaton 35 kV class copper-winding power transformers: same units as above,
    # except that both loss columns are already in kW.
    eaton_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (4.0, 7.02, 29.4, 0.7, 8), (5.0, 8.37, 34.9, 0.6, 8),
        (6.3, 9.9, 40.8, 0.6, 8), (8.0, 11.3, 46.0, 0.5, 9),
        (10.0, 12.9, 55.5, 0.5, 9), (12.5, 15.7, 64.6, 0.4, 9),
        (16.0, 19.3, 76.0, 0.4, 9), (20.0, 22.9, 85.5, 0.35, 10),
        (25.0, 27.1, 101.0, 0.35, 10),
    )
    for power, iron, load, current, voltage in eaton_rows:
        for frequency in (50.0, 60.0):
            transformer = TransformerType(name=f'Eaton dry type {power:g} MVA 35/10 kV', frequency=frequency,
                                          hv_nominal_voltage=35.0, lv_nominal_voltage=10.0, nominal_power=power,
                                          iron_losses=iron, copper_losses=load, no_load_current=current,
                                          short_circuit_voltage=voltage, vector_group_number=11)
            transformer.conn_hv = WindingType.NeutralStar
            transformer.conn_lv = WindingType.Delta
            transformer.comment = ('Source: Eaton dry type transformer catalogue, page 17: '
                                   'https://www.eaton.com/content/dam/eaton/products/medium-voltage-power-distribution-control-systems/eaton-dry-transfomer/eaton-dry-type-transformer-catalogue-en-us.pdf#page=17. '
                                   '35/10 kV and YNd11 selected from listed options; load loss at 120 °C. '
                                   'The 50/60 Hz table does not provide frequency-specific performance values.')
            examples.append(transformer)

    # Siemens GEAFOL 12 kV class, 400 V output. The catalogue does not state
    # the exact primary voltage or no-load current for each row.
    siemens_rows: tuple[tuple[str, float, float, float, float], ...] = (
        ('5044-3CA', 100, 440, 1900, 4), ('5044-3GA', 100, 320, 1900, 4),
        ('5044-3DA', 100, 360, 2300, 6), ('5044-3HA', 100, 300, 2300, 6),
        ('5244-3CA', 160, 610, 2600, 4), ('5244-3GA', 160, 440, 2600, 4),
    )
    for model, power, iron, load, voltage in siemens_rows:
        transformer = TransformerType(name=f'Siemens GEAFOL 4GB{model} 10/0.4 kV', frequency=50.0,
                                      hv_nominal_voltage=10.0, lv_nominal_voltage=0.4,
                                      nominal_power=power / 1000.0, iron_losses=iron / 1000.0,
                                      copper_losses=load / 1000.0, short_circuit_voltage=voltage,
                                      vector_group_number=11)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: Siemens Power Engineering Guide, 4th edition, figure 57: '
                               'https://manualzz.com/doc/33318781/power-engineering-guide-transmission-and. '
                               '10 kV assumed within the 12 kV equipment class, 400 V secondary and Dyn11 '
                               'selected from stated options; load loss at 120 °C. No-load current is '
                               'not published and defaults to zero, so magnetizing reactive current is omitted.')
        examples.append(transformer)

    # ABB small oil distribution transformers, catalogue table: MVA, kV,
    # no-load kW, load kW, short-circuit voltage %, and vector clock number.
    abb_rows: tuple[tuple[float, float, float, float, float, float, int], ...] = (
        (0.05, 20.5, 0.410, 0.140, 0.885, 4.0, 11),
        (0.05, 16.8, 0.420, 0.125, 0.900, 4.0, 5),
        (0.10, 20.5, 0.410, 0.220, 1.485, 4.0, 11),
        (0.10, 10.5, 0.400, 0.215, 1.700, 3.8, 11),
    )
    for power, high, low, iron, load, voltage, clock in abb_rows:
        transformer = TransformerType(name=f'ABB oil {power:g} MVA {high:g}/{low:g} kV Dyn{clock}',
                                      frequency=50.0, hv_nominal_voltage=high, lv_nominal_voltage=low,
                                      nominal_power=power, iron_losses=iron, copper_losses=load,
                                      short_circuit_voltage=voltage, vector_group_number=clock)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: ABB Distribution Transformers catalogue, small distribution transformer '
                               'table, page 13: https://ocw.uniovi.es/pluginfile.php/3790/mod_resource/content/1/'
                               'Cat%C3%A1logo%20transformadores%20ABB.pdf#page=13. The table does not state '
                               'frequency or no-load current: 50 Hz is assumed and current defaults to zero, '
                               'so magnetizing reactive current is omitted. Load-loss reference temperature '
                               'is not specified in the table.')
        examples.append(transformer)
    return examples


def get_iberian_transformer_examples() -> list[TransformerType]:
    """Create source-attributed Iberian transformer examples.

    :return: Independent transformer types.
    """
    examples: list[TransformerType] = list()

    # The published Ingeteam specification lists both values on the 3.55 MVA base.
    ingeteam: TransformerType = TransformerType(name='Ingeteam project 3.55 MVA 30/0.64 kV', frequency=50.0,
                                                hv_nominal_voltage=30.0, lv_nominal_voltage=0.64,
                                                nominal_power=3.55, iron_losses=2.67, copper_losses=26.6,
                                                no_load_current=0.5, short_circuit_voltage=7.0,
                                                vector_group_number=11)
    ingeteam.conn_hv = WindingType.Delta
    ingeteam.conn_lv = WindingType.FloatingStar
    ingeteam.comment = ('Source: Ingeteam oil-insulated transformer specification: '
                        'https://va.mite.gov.it/File/Documento/800699#page=1. '
                        '3.55 MVA at 35 °C ambient; load losses at 75 °C. Ingeteam lists qualified suppliers; '
                        'the actual manufacturer is not identified.')
    examples.append(ingeteam)

    # CELME manufactured and tested this Ingeteam customer's transformer.
    celme: TransformerType = TransformerType(name='CELME for Ingeteam 3.482 MVA 33/0.67 kV', frequency=50.0,
                                              hv_nominal_voltage=33.0, lv_nominal_voltage=0.67,
                                              nominal_power=3.482, iron_losses=3.2103, copper_losses=28.8017,
                                              no_load_current=0.11, short_circuit_voltage=6.29,
                                              vector_group_number=1)
    celme.conn_hv = WindingType.Delta
    celme.conn_lv = WindingType.FloatingStar
    celme.comment = ('Source: CELME test report TOS3336.001 for Ingeteam, reproduced in Chilean system '
                     'operator project report: https://www.coordinador.cl/wp-content/uploads/2025/07/'
                     'A-0488-SolarPack-PSFV-Granja-Solar-Informe-de-Determinacion-de-Minimo-Tecnico-V3.pdf#page=23. '
                     'Measured values; load loss corrected to 75 °C. CELME is the manufacturer and Ingeteam '
                     'the customer.')
    examples.append(celme)

    # No-load current is converted from the published low-voltage amperes.
    ormazabal: TransformerType = TransformerType(name='Ormazabal 1.6 MVA 13.2/0.42 kV', frequency=50.0,
                                                  hv_nominal_voltage=13.2, lv_nominal_voltage=0.42,
                                                  nominal_power=1.6, iron_losses=1.45, copper_losses=14.0,
                                                  no_load_current=100.0 * 28.59 / 2199.4,
                                                  short_circuit_voltage=6.0, vector_group_number=11)
    ormazabal.conn_hv = WindingType.Delta
    ormazabal.conn_lv = WindingType.FloatingStar
    ormazabal.comment = ('Source: Ormazabal Cotradis technical specification: '
                         'https://pertinencia.sea.gob.cl/sea-pertinence-web/services/public/document/'
                         '5255FF5B716D3840E0530C060F0A5FF5#page=1. '
                         'No-load current calculated from 28.59 A / 2199.4 A; load loss at 75 °C.')
    examples.append(ormazabal)

    # The engineering report identifies the 60 MVA rating; its section title
    # also mentions 75 MVA, so preserve the conflicting rating in the comment.
    efacec_power: TransformerType = TransformerType(name='Liaoning-Efacec 60 MVA 132/33 kV', frequency=50.0,
                                                     hv_nominal_voltage=132.0, lv_nominal_voltage=33.0,
                                                     nominal_power=60.0, iron_losses=25.0, copper_losses=236.93,
                                                     no_load_current=0.12, short_circuit_voltage=10.2,
                                                     vector_group_number=11)
    efacec_power.conn_hv = WindingType.NeutralStar
    efacec_power.conn_lv = WindingType.Delta
    efacec_power.comment = ('Source: installation report, section 3: https://www.scribd.com/document/960108767/'
                            'Ebri-Ovie-Technical-Report-Vol1and-2-1-1. Manufacturer is Liaoning-Efacec. '
                            'Details specify 60 MVA but section heading says 75 MVA; the load-loss base '
                            'and reference temperature are not specified and require confirmation.')
    examples.append(efacec_power)

    # Efacec data reproduced by Instituto Superior Técnico, 36 kV insulation
    # class. The table specifies 420 V but not an exact primary voltage or I0.
    efacec_rows: tuple[tuple[float, float, float], ...] = (
        (0.160, 0.305, 2.060), (0.250, 0.415, 2.760),
        (0.400, 0.595, 3.710), (0.630, 0.845, 5.000),
    )
    for power, iron, load in efacec_rows:
        transformer: TransformerType = TransformerType(name=f'Efacec 36 kV class {power:g} MVA 30/0.42 kV',
                                                        frequency=50.0, hv_nominal_voltage=30.0,
                                                        lv_nominal_voltage=0.42, nominal_power=power,
                                                        iron_losses=iron, copper_losses=load,
                                                        short_circuit_voltage=5.0, vector_group_number=5)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: Efacec manufacturer table reproduced in Instituto Superior Técnico thesis, '
                               'table A.1: https://scholar.tecnico.ulisboa.pt/api/records/yqmfXxwrEEIiRUO06JA_qWI3CWnRXRszyXNp/'
                               'file/2997ec2d0bd69634d0d411dd90ee67baf8bbdf0f6365790def74676b98fa46bd.pdf#page=80. '
                               '36 kV equipment class, 30 kV primary assumed; 50 Hz and Dyn5 assumed from '
                               'Efacec distribution catalogue. No-load current is not published and defaults '
                               'to zero; magnetizing reactive current is omitted. Load loss at 75 °C.')
        examples.append(transformer)
    return examples


def get_international_transformer_examples() -> list[TransformerType]:
    """Create published examples from manufacturers in six countries.

    :return: Independent transformer types with source comments.
    """
    examples: list[TransformerType] = list()

    # WEG's total losses include no-load losses, so subtract them to get load loss.
    weg_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (45, 195, 945, 3.2, 3.5), (75, 295, 1395, 2.7, 3.5), (150, 485, 2335, 2.3, 4.0),
    )
    for power, iron, total, current, voltage in weg_rows:
        transformer: TransformerType = TransformerType(
            name=f'WEG distribution {power:g} kVA 13.8/0.38 kV', frequency=60.0,
            hv_nominal_voltage=13.8, lv_nominal_voltage=0.38, nominal_power=power / 1000.0,
            iron_losses=iron / 1000.0, copper_losses=(total - iron) / 1000.0,
            no_load_current=current, short_circuit_voltage=voltage, vector_group_number=11)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: WEG datasheets reproduced in Universidade Federal do Ceará thesis, '
                               'annex D: https://repositorio.ufc.br/bitstream/riufc/35085/3/2018_tcc_nplces.pdf#page=99. '
                               'Load loss is total minus no-load loss at the highest voltage tap; '
                               '30° phase displacement is specified without clock direction, so Dyn11 is assumed.')
        examples.append(transformer)

    # KESCH TMG catalogue: kVA, no-load W, short-circuit W, current %, uk %.
    kesch_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (400, 750, 5400, 0.8, 4.5), (630, 1000, 7600, 0.7, 5.5),
        (1000, 1400, 10600, 0.6, 5.5), (1250, 1650, 13500, 0.5, 6),
        (1600, 1950, 16500, 0.5, 6),
    )
    for power, iron, load, current, voltage in kesch_rows:
        transformer = TransformerType(name=f'KESCH TMG {power:g} kVA 10/0.4 kV', frequency=50.0,
                                      hv_nominal_voltage=10.0, lv_nominal_voltage=0.4,
                                      nominal_power=power / 1000.0, iron_losses=iron / 1000.0,
                                      copper_losses=load / 1000.0, no_load_current=current,
                                      short_circuit_voltage=voltage, vector_group_number=11)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: KESCH TMG technical data: '
                               'https://www.kesch.ru/upload/iblock/ef6/ef6f4c59db15c4426227c0ca6d862e5f.pdf#page=2. '
                               '10 kV and Dyn11 selected from listed options. Frequency assumed 50 Hz; '
                               'loss reference temperature is not specified in the table.')
        examples.append(transformer)

    # Fuji IEC 10 kV / 0.4 kV table: kVA, no-load W, load W, I0 %, nominal uk %.
    fuji_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (400, 1100, 4200, 0.7, 4), (500, 1200, 5000, 0.5, 4),
        (630, 1300, 6400, 0.5, 6), (800, 1500, 7600, 0.5, 6),
        (1000, 1800, 8900, 0.5, 6), (1250, 2000, 9900, 0.5, 6),
        (1600, 2500, 11700, 0.5, 6), (2000, 3200, 15600, 0.5, 6),
        (2500, 3900, 17000, 0.5, 6),
    )
    for power, iron, load, current, voltage in fuji_rows:
        transformer = TransformerType(name=f'Fuji cast resin {power:g} kVA 10/0.4 kV', frequency=50.0,
                                      hv_nominal_voltage=10.0, lv_nominal_voltage=0.4,
                                      nominal_power=power / 1000.0, iron_losses=iron / 1000.0,
                                      copper_losses=load / 1000.0, no_load_current=current,
                                      short_circuit_voltage=voltage, vector_group_number=11)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: Fuji Electric cast-resin transformer catalogue, IEC 11 kV series: '
                               'https://www.fujielectric.com/products/cast_resin_transformer/box/pdf/'
                               'Catalog_Cast_Resin_Transformers.pdf#page=6. Dyn11 selected from offered connections; '
                               'short-circuit voltage is the midpoint of the listed tolerance range.')
        examples.append(transformer)

    # YIFA S10 110/35 kV two-winding series; the table uses kW and MVA here.
    yifa_rows: tuple[tuple[float, float, float, float], ...] = (
        (6.3, 9.0, 37.05, 0.84), (8, 10.8, 44.65, 0.84), (10, 12.6, 52.25, 0.78),
        (12.5, 14.76, 62.7, 0.78), (16, 17.64, 76.95, 0.72), (20, 20.88, 94.05, 0.72),
        (25, 24.66, 110.2, 0.67), (31.5, 29.16, 133.0, 0.67), (40, 34.74, 155.8, 0.61),
        (50, 41.58, 193.8, 0.61), (63, 49.14, 232.75, 0.56),
    )
    for power, iron, load, current in yifa_rows:
        transformer = TransformerType(name=f'YIFA S10 {power:g} MVA 110/35 kV', frequency=50.0,
                                      hv_nominal_voltage=110.0, lv_nominal_voltage=35.0,
                                      nominal_power=power, iron_losses=iron, copper_losses=load,
                                      no_load_current=current, short_circuit_voltage=10.5,
                                      vector_group_number=11)
        transformer.conn_hv = WindingType.NeutralStar
        transformer.conn_lv = WindingType.Delta
        transformer.comment = ('Source: China YIFA Holding Group catalogue, S10 110 kV series: '
                               'https://www.yifachina.com/uploadfile/202507/162b5415338b2cc.pdf#page=59. '
                               '110 kV selected from 110/121 kV options; frequency assumed 50 Hz. '
                               'The table does not specify the load-loss reference temperature.')
        examples.append(transformer)

    # Howard table gives typical total losses and offers 480 V secondaries.
    howard_rows: tuple[tuple[float, float, float], ...] = (
        (500, 1391, 6130), (750, 1629, 8627), (1000, 1983, 10333),
        (1500, 2814, 13015), (2000, 3683, 15299), (2500, 4391, 17231),
    )
    for power, iron, total in howard_rows:
        transformer = TransformerType(name=f'Howard dry type {power:g} kVA 13.8/0.48 kV', frequency=60.0,
                                      hv_nominal_voltage=13.8, lv_nominal_voltage=0.48,
                                      nominal_power=power / 1000.0, iron_losses=iron / 1000.0,
                                      copper_losses=(total - iron) / 1000.0, short_circuit_voltage=5.75)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: Howard Industries medium-voltage dry-type catalogue, tables 1 and 4: '
                               'https://www.howard-ind.com/Power/Product/DisplayDocument/31#page=7. '
                               '480Y/277 V selected from offered secondary voltages; loss data are typical '
                               'and not guaranteed. No-load current and vector clock are not stated and default '
                               'to zero; magnetizing reactive current is omitted and clock must be confirmed.')
        examples.append(transformer)

    # Smit's two 33 kV secondary windings are represented as a parallel equivalent.
    smit: TransformerType = TransformerType(name='Royal Smit 220 MVA 220/33 kV parallel equivalent',
                                             frequency=50.0, hv_nominal_voltage=220.0, lv_nominal_voltage=33.0,
                                             nominal_power=220.0, iron_losses=68.0, copper_losses=460.0,
                                             short_circuit_voltage=23.0, vector_group_number=5)
    smit.conn_hv = WindingType.NeutralStar
    smit.conn_lv = WindingType.Delta
    smit.comment = ('Source: Royal Smit technical data in Midden-Groningen substation report: '
                    'https://www.midden-groningen.nl/sites/default/files/2022-08/Geluidzone%20transformatorstation.pdf#page=34. '
                    'Equivalent assumes two 110 MVA 33 kV secondaries are operated in parallel; it cannot represent '
                    'their separate terminals or circulating currents. No-load current is not provided and defaults '
                    'to zero; magnetizing reactive current is omitted. Load loss and impedance at 75 °C.')
    examples.append(smit)
    return examples


def get_power_and_distribution_examples() -> list[TransformerType]:
    """Create source-attributed high-power and distribution transformers.

    :return: Independent transformer types with winding connections.
    """
    examples: list[TransformerType] = list()

    # The manufacturer publishes 220 kV YNd11 values with an impedance range.
    power_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (31.5, 6.3, 15, 115, 0.56), (40, 6.3, 18, 134, 0.56),
        (50, 6.3, 21, 161, 0.52), (63, 6.3, 25, 188, 0.52),
        (75, 13.8, 29, 213, 0.48), (90, 13.8, 34, 246, 0.44),
        (120, 13.8, 41, 304, 0.44), (150, 13.8, 49, 360, 0.40),
        (160, 15.75, 51, 378, 0.39), (180, 15.75, 56, 413, 0.36),
        (240, 15.75, 70, 484, 0.33), (300, 15.75, 83, 577, 0.30),
        (360, 15.75, 95, 662, 0.30), (370, 15.75, 97, 675, 0.30),
        (400, 15.75, 103, 716, 0.28), (420, 15.75, 106, 742, 0.28),
    )
    for power, low, iron, load, current in power_rows:
        transformer: TransformerType = TransformerType(
            name=f'CPEPE {power:g} MVA 220/{low:g} kV YNd11', frequency=50.0,
            hv_nominal_voltage=220.0, lv_nominal_voltage=low, nominal_power=power,
            copper_losses=load, iron_losses=iron, no_load_current=current,
            short_circuit_voltage=13.0, vector_group_number=11)
        transformer.conn_hv = WindingType.NeutralStar
        transformer.conn_lv = WindingType.Delta
        transformer.comment = ('Source: Changzhou Pacific Electric Power Equipment 220 kV series: '
                               'https://www.cpepegroup.com/power-transformer-220kv-um252kv. '
                               '13% is midpoint of the published 12–14% impedance range; HV and LV '
                               'selected from listed options. Frequency assumed 50 Hz; load-loss '
                               'reference temperature is not specified for this table.')
        examples.append(transformer)

    # Direct factory measurements use a single documented base and tap.
    koncar: TransformerType = TransformerType(name='KONCAR tested 55 MVA 115/20 kV YNd11', frequency=50.0,
                                               hv_nominal_voltage=115.0, lv_nominal_voltage=20.0,
                                               nominal_power=55.0, copper_losses=194.24, iron_losses=25.98,
                                               no_load_current=0.052, short_circuit_voltage=12.38,
                                               vector_group_number=11)
    koncar.conn_hv = WindingType.NeutralStar
    koncar.conn_lv = WindingType.Delta
    koncar.comment = ('Source: KONCAR test report 464908: https://epubl.ktu.edu/object/elaba%3A168762682/'
                      '168762682.pdf#page=59. Measured values on 55 MVA base, rated tap; load loss and '
                      'impedance at 75 °C, no-load quantities at 100.1% voltage.')
    examples.append(koncar)

    daelim: TransformerType = TransformerType(name='Daelim tested 12.5 MVA 66/33 kV Dyn11', frequency=50.0,
                                               hv_nominal_voltage=66.0, lv_nominal_voltage=33.0,
                                               nominal_power=12.5, copper_losses=58.344, iron_losses=11.184,
                                               no_load_current=0.09, short_circuit_voltage=7.97,
                                               vector_group_number=11)
    daelim.conn_hv = WindingType.Delta
    daelim.conn_lv = WindingType.NeutralStar
    daelim.comment = ('Source: Daelim SFZ-12500/66 test report: https://daelim-electric.com/wp-content/uploads/'
                      '2022/08/SFZ-12500%EF%BC%8815000%EF%BC%8927117-01-Test-Report.pdf#page=3. '
                      'ONAN 12.5 MVA base, nominal tap; load loss and impedance at 75 °C.')
    examples.append(daelim)

    # Sanaky gives Dyn11, exact 22/0.4 kV voltages, and all electrical values.
    distribution_rows: tuple[tuple[float, float, float, float, float], ...] = (
        (50, 120, 715, 2, 4), (75, 165, 985, 2, 4), (100, 205, 1250, 2, 4),
        (160, 280, 1940, 2, 4), (180, 295, 2090, 2, 4), (250, 340, 2600, 2, 4),
        (320, 385, 3170, 2, 4), (400, 433, 3820, 2, 4), (630, 780, 5570, 2, 4),
        (1000, 980, 8550, 1.5, 5), (1250, 1115, 10690, 1.5, 5),
        (1600, 1305, 13680, 1.5, 6), (2000, 1500, 17100, 1, 6),
        (2500, 1850, 21000, 1, 6), (3200, 2340, 24460, 1, 7),
    )
    for power, iron, load, current, voltage in distribution_rows:
        transformer = TransformerType(name=f'Sanaky {power:g} kVA 22/0.4 kV Dyn11', frequency=50.0,
                                      hv_nominal_voltage=22.0, lv_nominal_voltage=0.4,
                                      nominal_power=power / 1000.0, copper_losses=load / 1000.0,
                                      iron_losses=iron / 1000.0, no_load_current=current,
                                      short_circuit_voltage=voltage, vector_group_number=11)
        transformer.conn_hv = WindingType.Delta
        transformer.conn_lv = WindingType.NeutralStar
        transformer.comment = ('Source: Sanaky 22/0.4 kV Dyn11 distribution transformer table: '
                               'https://sanaky-vn.com/en/products/transformers/. Frequency assumed 50 Hz; '
                               'load-loss reference temperature is not specified.')
        examples.append(transformer)
    return examples
