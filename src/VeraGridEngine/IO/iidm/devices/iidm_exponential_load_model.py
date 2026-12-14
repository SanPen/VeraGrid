# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


class IidmExponentialLoadModel:
    """
    IIDM exponential load model exponents.
    """

    __slots__ = (
        "np",
        "nq",
    )

    def __init__(self, np_val: float = 0.0, nq_val: float = 0.0) -> None:
        """
        Initialize an IIDM exponential load model.

        :param np_val: Active power voltage exponent.
        :param nq_val: Reactive power voltage exponent.
        """
        self.np: float = np_val
        self.nq: float = nq_val
