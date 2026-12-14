# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices._parsing import DSL_ARRAY_PREFIXES


class DgsDslInterface:
    """Parameter contract of one DSL Model Type, built from its declared lists only.

    PowerFactory 2025 User Manual, Chapter 30:
    - a DSL Model lists its parameters as the Block Reference parameters, the Additional Parameters, the lower
      limitation and the upper limitation parameters, in that order (section 30.6.1.2, pages 797-798);
    - a Block Reference binds the declared parameters and limitation parameters of its type by position, with the
      same number (section 30.6.1.2, page 799);
    - parameters named array_, oarray_, matrix_ or omatrix_ are characteristics, not scalar values (section 30.3,
      pages 765-766; section 30.4.5, page 775).
    The compiled list (cParams) is kept only to report a recompiled definition; it never decides a binding.
    """

    __slots__ = ("declared_parameters", "additional_parameters", "lower_limit_parameters", "upper_limit_parameters",
                 "compiled_parameters", "problems")

    def __init__(self, declared: List[str], additional: List[str], lower: List[str], upper: List[str],
                 compiled: List[str]) -> None:
        """Store the declared lists and record every inconsistency instead of repairing it.

        :param declared: Declared parameters (DGS sParams), in declaration order.
        :param additional: Additional parameters (DGS sAddParam).
        :param lower: Lower limitation parameters (DGS sLowLimPar).
        :param upper: Upper limitation parameters (DGS sUpLimPar).
        :param compiled: Compiled parameters (DGS cParams), diagnostic only.
        :return: None.
        """
        self.declared_parameters: tuple[str, ...] = tuple(declared)
        self.additional_parameters: tuple[str, ...] = tuple(additional)
        self.lower_limit_parameters: tuple[str, ...] = tuple(lower)
        self.upper_limit_parameters: tuple[str, ...] = tuple(upper)
        self.compiled_parameters: tuple[str, ...] = tuple(compiled)
        problems: List[str] = list()
        label: str
        names: tuple[str, ...]
        for label, names in (("declared", self.declared_parameters), ("additional", self.additional_parameters),
                             ("lower limitation", self.lower_limit_parameters),
                             ("upper limitation", self.upper_limit_parameters)):
            if len(set(names)) != len(names):
                problems.append(f"duplicate {label} parameters {list(names)}")
            else:
                pass
        name: str
        for name in self.lower_limit_parameters + self.upper_limit_parameters:
            if name.startswith(DSL_ARRAY_PREFIXES):
                problems.append(f"limitation parameter {name} is a characteristic")
            elif name in self.declared_parameters:
                # Parameters and Limitation are distinct Block Reference fields (User Manual 2025, page 799).
                problems.append(f"limitation parameter {name} is also a declared parameter")
            else:
                pass
        if len(self.compiled_parameters) > 0 and len(self.declared_parameters) == 0:
            problems.append(f"compiled parameters {list(self.compiled_parameters)} without a declared list")
        else:
            pass
        self.problems: tuple[str, ...] = tuple(problems)

    @property
    def parameters(self) -> tuple[str, ...]:
        """Every parameter name of the type, in the documented DSL Model order, each name once.

        :return: Declared, additional, lower limitation and upper limitation parameters.
        """
        return tuple(dict.fromkeys(self.declared_parameters + self.additional_parameters
                                   + self.lower_limit_parameters + self.upper_limit_parameters))

    @property
    def arrays(self) -> frozenset[str]:
        """Characteristic parameters, resolved by name and never part of a value vector.

        :return: Names with a documented characteristic prefix.
        """
        return frozenset(name for name in self.parameters if name.startswith(DSL_ARRAY_PREFIXES))

    @property
    def scalars(self) -> frozenset[str]:
        """Scalar parameters that an instance of this type must name with a value.

        :return: Every parameter except the characteristics.
        """
        return frozenset(self.parameters) - self.arrays
