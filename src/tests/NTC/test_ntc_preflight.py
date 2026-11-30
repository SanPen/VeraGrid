# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import unittest
from typing import List

import numpy as np

from VeraGridEngine.Simulations.NTC import ntc_preflight


class _LoggerStub:
    """Minimal logger stub: only what the preflight helpers use."""

    __slots__ = ("warnings",)

    def __init__(self) -> None:
        """Initialize the logger stub."""
        self.warnings: List[str] = list()

    def add_warning(self, msg: str, device: str = '') -> None:
        """
        Record a warning message.
        :param msg: Warning message text
        :param device: Optional device name
        :return: None
        """
        self.warnings.append(msg)


class TestNtcPreflight(unittest.TestCase):
    """Unit tests for NTC preflight validation helpers."""

    def test_participation_uses_only_area_buses(self) -> None:
        """Verify participation sums only over the selected area buses."""
        power: np.ndarray = np.array([1.0, 2.0, 3.0, 4.0])

        self.assertEqual(ntc_preflight.participation_per_area(power, [0, 2]), 4.0)
        self.assertEqual(ntc_preflight.participation_per_area(power, list()), 0.0)
        self.assertEqual(ntc_preflight.participation_per_area(power, [1, 2, 3]), 9.0)

    def test_zero_participation_warns_by_default(self) -> None:
        """Verify zero participation logs a warning by default."""
        logger: _LoggerStub = _LoggerStub()
        power: np.ndarray = np.zeros(4)

        total: float = ntc_preflight.check_participation(
            power=power, bus_idx=[0, 1], area_label='Area 1 (sending)', logger=logger)

        self.assertEqual(total, 0.0)
        self.assertEqual(len(logger.warnings), 1)
        self.assertIn('Area 1 (sending)', logger.warnings[0])
        self.assertIn('relaxed', logger.warnings[0])

    def test_zero_participation_can_be_fatal(self) -> None:
        """Verify zero participation raises NtcFormulationError when requested."""
        power: np.ndarray = np.zeros(4)

        with self.assertRaises(ntc_preflight.NtcFormulationError):
            ntc_preflight.check_participation(
                power=power, bus_idx=[0, 1],
                area_label='Area 2 (receiving)', raise_on_zero=True)

    def test_empty_area_message(self) -> None:
        """Verify an empty area reports a missing-bus warning."""
        logger: _LoggerStub = _LoggerStub()

        ntc_preflight.check_participation(
            power=np.ones(4), bus_idx=list(), area_label='Area 2', logger=logger)

        self.assertIn('has no bus', logger.warnings[0])

    def test_valid_participation_is_silent(self) -> None:
        """Verify non-zero participation emits no warnings."""
        logger: _LoggerStub = _LoggerStub()

        total: float = ntc_preflight.check_participation(
            power=np.array([1.0, -2.0, 3.0]), bus_idx=[0, 1], logger=logger)

        self.assertEqual(total, 3.0)
        self.assertEqual(logger.warnings, list())

    def test_no_inter_area_link_raises(self) -> None:
        """Verify missing inter-area tie elements raise NtcFormulationError."""
        with self.assertRaises(ntc_preflight.NtcFormulationError):
            ntc_preflight.validate_inter_area_links(list(), list())

        with self.assertRaises(ntc_preflight.NtcFormulationError):
            ntc_preflight.validate_inter_area_links(list(), list(), list())

    def test_any_inter_area_element_is_accepted(self) -> None:
        """Verify AC, HVDC, or VSC tie elements satisfy inter-area validation."""
        ntc_preflight.validate_inter_area_links([(0, 1.0)], list())
        ntc_preflight.validate_inter_area_links(list(), [(0, -1.0)])
        ntc_preflight.validate_inter_area_links(list(), list(), [(0, 1.0)])

    def test_empty_n1_is_reported(self) -> None:
        """Verify empty contingency lists or non-positive contingency rates emit warnings."""
        logger: _LoggerStub = _LoggerStub()

        ntc_preflight.warn_if_n1_is_empty(logger, lodf_nx=list(), contingency_rates=np.ones(3))
        self.assertIn('no contingency groups', logger.warnings[0])

        logger = _LoggerStub()
        ntc_preflight.warn_if_n1_is_empty(logger, lodf_nx=[1], contingency_rates=np.zeros(3))
        self.assertIn('contingency rates', logger.warnings[0])

        logger = _LoggerStub()
        ntc_preflight.warn_if_n1_is_empty(logger, lodf_nx=[1], contingency_rates=np.ones(3))
        self.assertEqual(logger.warnings, list())


if __name__ == '__main__':
    unittest.main()
