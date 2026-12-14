# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


from typing import Any, Dict, Tuple, List
from io import TextIOWrapper
import json
import math
import numpy as np

from VeraGridEngine.IO.raw.raw_functions import get_psse_transformer_impedances
from VeraGridEngine.basic_structures import CompressedJsonStruct, Logger
import VeraGridEngine.Devices as dev
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_object import RawObject


def parse_rawx(file_name: str, logger: Logger = Logger()) -> PsseCircuit:
    """
    Parse a rawx file from PSSe
    :param file_name: file name
    :param logger: Logger
    :return: PsseCircuit
    """

    # Alex review required: this changes static PSS/E RAWX import resource handling.
    rawx_file: TextIOWrapper
    with open(file_name) as rawx_file:
        data = json.load(rawx_file)

    # get structures
    psse_grid = PsseCircuit()

    data_map = psse_grid.get_rawx_dict()

    # get the data
    if 'network' in data.keys():
        network_data = data['network']
    else:
        logger.add_error('This is not a rawx json file :(')
        return psse_grid

    case: Any = network_data.get("caseid", None)
    if (isinstance(case, dict) and isinstance(case.get("fields"), list)
            and isinstance(case.get("data"), list) and len(case["fields"]) == len(case["data"])
            and all(isinstance(field, str) for field in case["fields"])):
        case_values: dict[str, Any] = dict(zip(case["fields"], case["data"]))
        try:
            sbase: float = float(case_values.get("sbase", psse_grid.SBASE))
            frequency: float = float(case_values.get("basfrq", psse_grid.BASFRQ))
            case_flag: int = int(case_values.get("ic", 0))
            revision: int = int(case_values.get("rev", psse_grid.REV))
            transformer_rating: int = int(case_values.get("xfrrat", psse_grid.XFRRAT))
            nontransformer_rating: int = int(case_values.get("nxfrat", psse_grid.NXFRAT))
            if math.isfinite(sbase) and sbase > 0.0 and math.isfinite(frequency) and frequency > 0.0:
                psse_grid.SBASE = sbase
                psse_grid.BASFRQ = frequency
                psse_grid.IC = case_flag
                psse_grid.REV = revision
                psse_grid.XFRRAT = transformer_rating
                psse_grid.NXFRAT = nontransformer_rating
            else:
                logger.add_error("Invalid RAWX system base or frequency")
                return psse_grid
        except (TypeError, ValueError, OverflowError):
            logger.add_error("Invalid RAWX case identification data")
            return psse_grid
    elif case is None:
        pass
    else:
        logger.add_error("Invalid RAWX case identification data")
        return psse_grid

    for class_name, psse_property in data_map.items():

        type_data = network_data.get(class_name, None)

        if type_data is None:
            pass
        else:

            # get the list of elements where this element belongs
            elm_lst: List[RawObject] = psse_grid.get_prop_value(psse_property)

            # get the attribute names
            property_names = type_data['fields']

            # get the attribute data (list of lists)
            elms_data = type_data['data']

            # for each data entry...
            for elm_data in elms_data:

                # declare a PSSe object
                elm = psse_property.class_type()
                elm_property_dict = elm.get_rawx_dict()

                # fill the psse object accordingly
                for rawx_property_name, value in zip(property_names, elm_data):
                    elm_prop = elm_property_dict.get(rawx_property_name, None)

                    if elm_prop:
                        elm.set_registered_property_value(elm_prop.property_name, value)
                    else:
                        logger.add_error("PSSe attribute not found", device=class_name, value=rawx_property_name)

                # add the element to the PSSe circuit list
                elm_lst.append(elm)

    return psse_grid


class NpEncoder(json.JSONEncoder):
    """

    """

    __slots__ = ()

    def default(self, obj):
        dtypes = (np.datetime64, np.complexfloating)
        if isinstance(obj, dtypes):
            return str(obj)
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            if any([np.issubdtype(obj.dtype, i) for i in dtypes]):
                return obj.astype(str).tolist()
            return obj.tolist()
        return super(NpEncoder, self).default(obj)


def write_rawx(file_name: str, circuit: PsseCircuit, logger: Logger = Logger()) -> Logger:
    """
    RAWx export
    :param file_name: file name to save to
    :param circuit: MultiCircuit instance
    :param logger: Logger instance
    """
    try:
        case_flag: int = int(circuit.IC) if str(circuit.IC).strip() else 0
        sbase: float = float(circuit.SBASE)
        frequency: float = float(circuit.BASFRQ)
    except (TypeError, ValueError, OverflowError):
        logger.add_error("Invalid RAWX case identification data")
        return logger
    if not math.isfinite(sbase) or sbase <= 0.0 or not math.isfinite(frequency) or frequency <= 0.0:
        logger.add_error("Invalid RAWX system base or frequency")
        return logger
    else:
        pass
    data = dict()
    data["caseid"] = {"fields": ["ic", "sbase", "rev", "xfrrat", "nxfrat", "basfrq"],
                      "data": [case_flag, sbase, circuit.REV, circuit.XFRRAT, circuit.NXFRAT, frequency]}

    circuit.warn_auxiliary_omission(logger)
    for circuit_prop in circuit.get_rawx_properties():

        circuit_val: List[RawObject] = circuit.get_prop_value(circuit_prop)

        elm_data = list()
        fields = list()
        if isinstance(circuit_val, list):

            for element in circuit_val:
                d = element.get_rawx_dict()
                elm_data.append([
                    element.get_prop_value(prop=psse_property) for psse_property in d.values()
                ])

                if len(fields) == 0:
                    fields = list(d.keys())

        data[circuit_prop.rawx_key] = {"fields": fields, "data": elm_data}

    # save the data into a file
    rawx = {'network': data}
    with open(file_name, 'w') as fp:
        fp.write(json.dumps(rawx, indent=True, cls=NpEncoder))

    return logger
