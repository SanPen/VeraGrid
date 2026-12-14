# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""Retain legacy DYR framing and USRSWS. USRSWS2 is a version-35 addition."""
from VeraGridEngine.IO.raw.psse_auxiliary import PsseVersion
from VeraGridEngine.IO.raw.versioned.base.auxiliary import FeatureSupport
from VeraGridEngine.IO.raw.versioned.v33.dyr import RawDyrV33
from VeraGridEngine.IO.raw.versioned.base.dyr import DynamicModelSchema, UserDynamicModelSchema, UserModelType


class RawDyrV34(RawDyrV33):
    """PSS/E 34 DYR data; inherit only unchanged grammar."""

    __slots__ = ()

    def __init__(self, source: str = '<dyr>') -> None:
        """Select the documented PSS/E 34 grammar.

        :param source: Diagnostic source label.
        """
        super().__init__(source)
        self.version = PsseVersion.V34
        # DYR IC=108 is unverified for version 34.
        self.torque_model_support = FeatureSupport.UNVERIFIED

    def get_model_schema(self, model: str) -> DynamicModelSchema | None:
        """Decline a changed constant order without a release-specific source layout.

        :param model: Source model identifier, case insensitive.
        :return: Reviewed inherited layout, or None for ambiguous ordering.
        """
        if model.upper() in ('BBGOV1', 'BEPSST', 'BUDCZT', 'CGEN1', 'COMPCC', 'FRQTPAT', 'GAST2A', 'MAXEX1', 'MAXEX2', 'OSTB2T', 'OSTB5T', 'PSS4B', 'ST6B', 'TGOV2', 'TGOV3', 'TGOV4', 'TGOV5', 'VTGTPAT', 'WESGOV'):
            # These source layouts do not establish the exact PSS/E 34 layouts.
            return None
        else:
            return super().get_model_schema(model)

    def get_auxiliary_signal_schema(self, model: str) -> DynamicModelSchema | None:
        """Decline CPAAUT until the PSS/E 34 source layout is reviewed.

        :param model: Source model identifier, case-insensitive.
        :return: None for unreviewed CPAAUT, otherwise the unchanged inherited layout.
        """
        if model.upper() == 'CPAAUT':
            return None
        else:
            return super().get_auxiliary_signal_schema(model)

    def get_user_model_schema(self, name: str) -> UserDynamicModelSchema | None:
        """Select reviewed version-34/35 renewable wrapper contracts.

        Other wrappers and release-36 allocations remain unreviewed.

        :param name: Source subroutine identifier.
        :return: Reviewed layout or generic user payload for other wrappers.
        """
        if self.version not in (PsseVersion.V34, PsseVersion.V35):
            return None
        elif name.upper() == 'REGCBU1':
            return UserDynamicModelSchema(DynamicModelSchema(
                'REGCBU1', ('TG', 'TFLTR', 'IQRMAX', 'IQRMIN', 'RRPWR', 'TE', 'IMAX'),
                ('RATEFLAG', 'PQPRIORITY')), UserModelType.RENEWABLE_GENERATOR, 1, 5, 8)
        elif name.upper() == 'REECDU1':
            return UserDynamicModelSchema(DynamicModelSchema(
                'REECDU1', ('VDIP', 'VUP', 'TRV', 'DBD1', 'DBD2', 'KQV', 'IQH1', 'IQL1', 'VREF0',
                            'IQFRZ', 'THLD', 'THLD2', 'TP', 'QMAX', 'QMIN', 'VMAX', 'VMIN', 'KQP',
                            'KQI', 'KVP', 'KVI', 'VBIAS', 'TIQ', 'DPMAX', 'DPMIN', 'PMAX', 'PMIN',
                            'IMAX', 'TPORD',
                            'VQ1', 'IQ1', 'VQ2', 'IQ2', 'VQ3', 'IQ3', 'VQ4', 'IQ4', 'VQ5', 'IQ5',
                            'VQ6', 'IQ6', 'VQ7', 'IQ7', 'VQ8', 'IQ8', 'VQ9', 'IQ9', 'VQ10', 'IQ10',
                            'VP1', 'IP1', 'VP2', 'IP2', 'VP3', 'IP3', 'VP4', 'IP4', 'VP5', 'IP5',
                            'VP6', 'IP6', 'VP7', 'IP7', 'VP8', 'IP8', 'VP9', 'IP9', 'VP10', 'IP10',
                            'RC', 'XC', 'TR1', 'KC', 'KE', 'VBLKL', 'VBLKH', 'TBLK'),
                ('PFFLAG', 'VFLAG', 'QFLAG', 'PFLAG', 'PQFLAG', 'VCMPFLAG')),
                UserModelType.RENEWABLE_ELECTRICAL, 0, 7, 20)
        else:
            return None
