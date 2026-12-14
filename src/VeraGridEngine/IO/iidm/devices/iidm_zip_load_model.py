# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


class IidmZipLoadModel:
    """
    IIDM ZIP polynomial load model coefficients.
    """

    __slots__ = (
        "c0p",
        "c1p",
        "c2p",
        "c0q",
        "c1q",
        "c2q",
    )

    def __init__(
        self,
        c0p: float = 1.0,
        c1p: float = 0.0,
        c2p: float = 0.0,
        c0q: float = 1.0,
        c1q: float = 0.0,
        c2q: float = 0.0,
    ) -> None:
        """
        Initialize an IIDM ZIP load model.

        :param c0p: Constant power active coefficient.
        :param c1p: Constant current active coefficient.
        :param c2p: Constant impedance active coefficient.
        :param c0q: Constant power reactive coefficient.
        :param c1q: Constant current reactive coefficient.
        :param c2q: Constant impedance reactive coefficient.
        """
        self.c0p: float = c0p
        self.c1p: float = c1p
        self.c2p: float = c2p
        self.c0q: float = c0q
        self.c1q: float = c1q
        self.c2q: float = c2q
