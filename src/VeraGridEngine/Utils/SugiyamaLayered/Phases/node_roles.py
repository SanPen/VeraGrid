# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Node roles read by several layout phases: pinned layer and model order."""

from __future__ import annotations

from typing import Any

from VeraGridEngine.Utils.SugiyamaLayered.model import SugiyamaNode
from VeraGridEngine.Utils.SugiyamaLayered.options import LayerConstraint, coerce_enum_value


def node_layer_constraint(node: SugiyamaNode | None) -> LayerConstraint:
    """Return the layer a node is pinned to.

    :param node: Node to inspect, ``None`` for a dummy node.
    :return: Requested constraint, ``LayerConstraint.NONE`` when absent.
    """
    constraint: LayerConstraint = LayerConstraint.NONE
    if node is not None:
        value: Any = node.get_property("layer_constraint", None)
        if value is None:
            value = node.get_layout_option("org.vera.sugiyama.layered.layering.layerConstraint", None)
        else:
            pass
        constraint = coerce_enum_value(LayerConstraint, value, LayerConstraint.NONE)
    else:
        pass
    return constraint


def node_model_order(node: SugiyamaNode | None, fallback: int) -> int:
    """Return the model-order key of a node, used to keep interface ports in sequence.

    :param node: Node to inspect, ``None`` for a dummy node.
    :param fallback: Value returned when the node carries no integer key.
    :return: Model-order key.
    """
    order: int = fallback
    if node is not None:
        value: Any = node.get_property("model_order", None)
        if isinstance(value, int) and not isinstance(value, bool):
            order = value
        else:
            pass
    else:
        pass
    return order
