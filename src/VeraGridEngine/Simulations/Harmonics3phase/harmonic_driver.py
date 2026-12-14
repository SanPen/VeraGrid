# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import SimulationTypes
from VeraGridEngine.Simulations.driver_template import SimulationDriverTemplate
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_results import Harmonics3phaseResults
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_worker import prepare_harmonic_study, solve_harmonic_study
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
import numpy as np


class Harmonics3phaseDriver(SimulationDriverTemplate):
    """Run a fundamental three-phase power flow and the harmonic study."""

    __slots__ = ('options', 'fundamental_results', 'selected_orders')
    name = 'Harmonics 3ph'
    tpe = SimulationTypes.Harmonics3phase_run

    def __init__(self, grid: MultiCircuit, options: PowerFlowOptions | None = None,
                 selected_orders: np.ndarray | None = None) -> None:
        """Create the harmonic study driver.

        :param grid: Circuit to study.
        :param options: Fundamental power-flow options.
        :param selected_orders: Explicit harmonic orders, or None to use device spectra.
        :return: None.
        """
        SimulationDriverTemplate.__init__(self, grid=grid)
        self.options: PowerFlowOptions = PowerFlowOptions() if options is None else options
        self.selected_orders: np.ndarray | None = selected_orders
        self.fundamental_results: PowerFlowResults3Ph | None = None
        self.results: Harmonics3phaseResults = Harmonics3phaseResults(
            orders=np.empty(0, dtype=float), bus_names=grid.get_bus_names(),
            branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True))

    def run(self) -> None:
        """Solve the fundamental operating point and all requested harmonics.

        :return: None.
        """
        self.tic()
        self.report_text('Running fundamental three-phase power flow...')
        fundamental: PowerFlowResults3Ph
        nc: NumericalCircuit
        orders: np.ndarray
        fundamental, nc, orders = prepare_harmonic_study(self.grid, self.options, self.logger, self.selected_orders)
        self.fundamental_results = fundamental
        self.report_text('Solving three-phase harmonics...')
        self.results = solve_harmonic_study(self.grid, nc, fundamental, orders, self.logger)
        self.report_progress(100.0)
        self.toc()
