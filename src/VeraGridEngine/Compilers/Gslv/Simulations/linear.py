# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING
import numpy as np
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.Gslv.activation import pg, bus_type_dict
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Compilers.Gslv.conversion import to_gslv
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_results import LinearAnalysisResults

if TYPE_CHECKING:
    from VeraGridEngine.Simulations.OPF.opf_results import OptimalPowerFlowResults
else:
    pass


def gslv_linear_analysis(circuit: MultiCircuit,
                         scn_idx: int,
                         distributed_slack: bool = False,
                         correct_values: bool = False,
                         opf_results: OptimalPowerFlowResults | None = None,
                         logger: Logger | None = None) -> tuple[LinearAnalysisResults, bool]:
    """Run complete snapshot linear analysis with one native compilation.

    :param circuit: Reference device model.
    :param scn_idx: Profile scenario to export.
    :param distributed_slack: Distribute balancing injections in the factors.
    :param correct_values: Correct out-of-range LODF values.
    :param opf_results: Optional dispatch applied during model conversion.
    :param logger: Destination for native analysis errors.
    :return: Snapshot results in device order and the native convergence flag.
    """
    gslv_circuit, _ = to_gslv(circuit=circuit, use_time_series=False,
                              scn_idx=scn_idx, opf_results=opf_results)
    native_logger: pg.Logger = pg.Logger()
    nc: pg.NumericalCircuit = pg.compile(grid=gslv_circuit, logger=native_logger,
                                             allow_exponential_loads=True, allow_lcc=True,
                                             allow_facts_shunt_controls=True)
    # Native code evaluates nominal ZIP injections, transformer phase shifts,
    # HVDC orders and solved/rating-limited converter transfers in bulk.
    snapshot: pg.LinearAnalysisSnapshot = pg.LinearAnalysisSnapshot(
        nc, distributed_slack=distributed_slack, correct_values=correct_values)
    if logger is not None:
        for entry in snapshot.analysis.logger.entries:
            if entry.severity == pg.LogSeverity.Error or entry.severity == pg.LogSeverity.Divergence:
                logger.add_error(entry.msg)
            else:
                pass
    else:
        pass
    native_bus_types: dict = {native: index for index, native in bus_type_dict.items()}
    bus_types: np.ndarray = np.fromiter(
        (native_bus_types[mode] for mode in nc.bus_data.bus_types), dtype=int,
        count=len(nc.bus_data.bus_types))
    results: LinearAnalysisResults = LinearAnalysisResults(
        br_names=np.asarray(nc.passive_branch_data.names), bus_names=np.asarray(nc.bus_data.names),
        hvdc_names=circuit.get_hvdc_names(), vsc_names=circuit.get_converter_names(), bus_types=bus_types)
    results.PTDF = snapshot.analysis.PTDF
    results.LODF = snapshot.analysis.LODF
    results.HvdcDF = snapshot.analysis.HvdcDF
    results.HvdcODF = snapshot.analysis.HvdcODF
    results.VscDF = snapshot.analysis.VscDF
    results.VscODF = snapshot.analysis.VscODF
    results.Sbus = snapshot.Sbus
    results.Sf = snapshot.Sf
    results.loading = results.Sf / (nc.passive_branch_data.rates + 1e-20)
    return results, bool(snapshot.converged)


def gslv_linear_matrices(circuit: MultiCircuit,
                         scn_idx: int,
                         distributed_slack=False,
                         correctValues=False,
                         override_branch_controls=False) -> "pg.LinearAnalysis":
    """
    Newton linear analysis
    :param circuit: MultiCircuit instance
    :param distributed_slack: distribute the PTDF slack
    :param correctValues: Correct nonsense values (outsie -1, 1) interval
    :param override_branch_controls: Override branch controls
    :param scn_idx: Stochastic scenario column selected for profile export.
    :return: Newton LinearAnalysisMatrices object
    """
    gslv_circuit, _ = to_gslv(circuit=circuit,
                              use_time_series=False,
                              override_branch_controls=override_branch_controls,
                              scn_idx=scn_idx)

    logger = pg.Logger()
    nc = pg.compile(grid=gslv_circuit, logger=logger, t_idx=0)

    results = pg.LinearAnalysis(nc=nc,
                                distributed_slack=distributed_slack,
                                correct_values=correctValues)

    return results
