# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.driver_template import DummySignal
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_vectorized import RmsProblemDaeVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized import RmsProblemDaeFullVec
from VeraGridEngine.Simulations.Rms.problems.rms_problem_phasor  import RmsProblemPhasor
from VeraGridEngine.Simulations.Rms.problems.rms_problem_multilinear import RmsProblemMultilinear
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions, RmsProblemTypes
from VeraGridEngine.Simulations.Rms.deferred_branch_signals import resolve_deferred_branch_signals


RMS_PROBLEM_CLASS_MAP = {
    RmsProblemTypes.PowerBalance: RmsProblemDae,
    RmsProblemTypes.PowerBalanceVectorized: RmsProblemDaeVec,
    RmsProblemTypes.PowerBalanceFullVectorized: RmsProblemDaeFullVec,
    RmsProblemTypes.CurrentBalance: RmsProblemPhasor,
    RmsProblemTypes.Multilinear: RmsProblemMultilinear,
}

RMS_POWER_BALANCE_DAE_TYPES = frozenset((
    RmsProblemTypes.PowerBalance,
    RmsProblemTypes.PowerBalanceVectorized,
    RmsProblemTypes.PowerBalanceFullVectorized,
))


def build_rms_problem(grid: MultiCircuit,
                      options: RmsOptions,
                      pf_results: PowerFlowResults,
                      progress_signal: DummySignal | None = None,
                      logger: Logger | None = None,
                      t_idx: int | None = None,
                      scn_idx: int = 0) -> RmsProblemTemplate:
    """
    Build the RMS problem implementation selected in the simulation options.

    :param grid: Electrical grid whose devices define the RMS problem.
    :param options: RMS configuration, including the selected problem type.
    :param pf_results: Power-flow results used to initialize the RMS problem.
    :param progress_signal: Optional signal used to publish numeric progress.
    :param logger: Optional logger owned by the simulation driver.
    :param t_idx: Profile row matching the power-flow result, or None for the snapshot.
    :param scn_idx: Scenario column matching the power-flow result.
    :return: Configured RMS problem ready for numerical integration.
    """
    resolve_deferred_branch_signals(grid)
    if options.problem_type in RMS_PROBLEM_CLASS_MAP:
        problem_cls: type[RmsProblemTemplate] = RMS_PROBLEM_CLASS_MAP[options.problem_type]
    else:
        raise ValueError(f"Unsupported RMS problem type: {options.problem_type}")

    return problem_cls(
        grid=grid,
        options=options,
        pf_results=pf_results,
        progress_signal=progress_signal,
        logger=logger,
        t_idx=t_idx,
        scn_idx=scn_idx,
    )
