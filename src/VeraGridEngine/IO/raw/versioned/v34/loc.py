# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""PSS/E 34 LOC interpretation.

The older GUI layout permits optional endpoints; 36 specifies both endpoints.
The version-34 branch layout inherits version 33; native 34 verification remains necessary.
"""
from VeraGridEngine.IO.raw.psse_auxiliary import PsseVersion
from VeraGridEngine.IO.raw.versioned.base.loc import RawLoc, BranchLocationLayout
from VeraGridEngine.IO.raw.versioned.base.auxiliary import FeatureSupport


class RawLocV34(RawLoc):
    """Version-owned branch endpoint interpretation."""
    __slots__ = ()

    def __init__(self, source: str = '<loc>') -> None:
        """Select the documented location layout.

        :param source: Diagnostic source label.
        """
        super().__init__(source, PsseVersion.V34)
        self.branch_layout = BranchLocationLayout.OPTIONAL_ENDPOINTS
        self.branch_layout_support = FeatureSupport.UNVERIFIED
