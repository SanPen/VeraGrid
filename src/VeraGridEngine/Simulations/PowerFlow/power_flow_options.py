# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from typing import Tuple

from VeraGridEngine.enumerations import BranchImpedanceMode, SolverType
from VeraGridEngine.Simulations.options_template import OptionsTemplate
from VeraGridEngine.Devices.Parents.editable_device import GCProp



class PowerFlowOptions(OptionsTemplate):
    """
    Power flow options
    """

    __slots__ = (
        'solver_type',
        'retry_with_other_methods',
        'tolerance',
        'controls_start_tolerance',
        'max_iter',
        'limit_i_vsc',
        'control_Q',
        'verbose',
        'initialize_with_existing_solution',
        'control_taps_modules',
        'control_taps_phase',
        'control_remote_voltage',
        'orthogonalize_controls',
        'apply_temperature_correction',
        'branch_impedance_tolerance_mode',
        'distributed_slack',
        'ignore_single_node_islands',
        'trust_radius',
        'backtracking_parameter',
        'use_stored_guess',
        'initialize_angles',
        'use_autodiff_jacobian',
        'generate_report',
        'use_numerical_circuit_update',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(key="solver_type", tpe=SolverType),
        GCProp(key="retry_with_other_methods", tpe=bool),
        GCProp(key="tolerance", tpe=float),
        GCProp(key="controls_start_tolerance", tpe=float),
        GCProp(key="max_iter", tpe=int),
        GCProp(key="limit_i_vsc", tpe=bool),
        GCProp(key="control_Q", tpe=bool),
        GCProp(key="verbose", tpe=int),
        GCProp(key="initialize_with_existing_solution", tpe=bool),
        GCProp(key="control_taps_modules", tpe=bool),
        GCProp(key="control_taps_phase", tpe=bool),
        GCProp(key="control_remote_voltage", tpe=bool),
        GCProp(key="orthogonalize_controls", tpe=bool),
        GCProp(key="apply_temperature_correction", tpe=bool),
        GCProp(key="branch_impedance_tolerance_mode", tpe=BranchImpedanceMode),
        GCProp(key="distributed_slack", tpe=bool),
        GCProp(key="ignore_single_node_islands", tpe=bool),
        GCProp(key="trust_radius", tpe=float),
        GCProp(key="backtracking_parameter", tpe=float),
        GCProp(key="use_stored_guess", tpe=bool),
        GCProp(key="initialize_angles", tpe=bool),
        GCProp(key="use_autodiff_jacobian", tpe=bool),
        GCProp(key="generate_report", tpe=bool),
        GCProp(key="use_numerical_circuit_update", tpe=bool),
    )

    def __init__(self,
                 solver_type: SolverType = SolverType.NR,
                 retry_with_other_methods: bool = True,
                 verbose: int = 0,
                 initialize_with_existing_solution: bool = False,
                 tolerance: float = 1e-6,
                 max_iter: int = 25,
                 limit_i_vsc: bool = False,
                 control_q: bool = False,
                 control_taps_modules: bool = True,
                 control_taps_phase: bool = True,
                 control_remote_voltage: bool = True,
                 orthogonalize_controls: bool = True,
                 apply_temperature_correction: bool = True,
                 branch_impedance_tolerance_mode=BranchImpedanceMode.Specified,
                 distributed_slack: bool = False,
                 ignore_single_node_islands: bool = False,
                 trust_radius: float = 1.0,
                 backtracking_parameter: float = 0.05,
                 use_stored_guess: bool = False,
                 initialize_angles: bool = False,
                 use_autodiff_jacobian: bool = False,
                 generate_report: bool = False,
                 controls_start_tolerance: float = 1e-2,
                 use_numerical_circuit_update: bool = True):
        """
        Power flow options class
        :param solver_type: Solver type
        :param retry_with_other_methods: Use a battery of methods to tackle the problem if the main solver_type fails
        :param verbose: Print additional details in the console (0: no details, 1: some details, 2: all details)
        :param tolerance: Solution tolerance for the power flow numerical methods
        :param max_iter: Maximum number of iterations for the power flow numerical method
        :param limit_i_vsc: Limit the current of the VSCs?
        :param control_q: Control mode for the PV nodes reactive power limits
        :param apply_temperature_correction: Apply the temperature correction to the resistance of the Branches?
        :param branch_impedance_tolerance_mode: Type of modification of the Branches impedance
        :param distributed_slack: Applies the redistribution of the slack power proportionally among the controlled generators
        :param ignore_single_node_islands: If True the islands of 1 node are ignored
        :param trust_radius: trust radius used in some numerical methods like NR. It should be < 1.
        :param backtracking_parameter: parameter used to correct the "bad" iterations, typically 0.5
        :param use_stored_guess: Use the existing solution from the Bus class (Vm0, Va0)
        :param initialize_angles: Use a linear power flow to initialize the voltage guess
        :param use_autodiff_jacobian: Use finite-difference Jacobian in the full AC/DC formulation
        :param generate_report: Generate the power flow report after the solution?
        :param controls_start_tolerance: Residual threshold from which the iterative solvers start applying control updates
        :param use_numerical_circuit_update: Reuse numerical data between VeraGrid time-series steps when possible.
        """
        OptionsTemplate.__init__(self, name='PowerFlowOptions')

        self.solver_type = solver_type

        self.retry_with_other_methods = retry_with_other_methods

        self.tolerance = tolerance

        self.controls_start_tolerance = controls_start_tolerance

        self.max_iter = max_iter

        self.limit_i_vsc = limit_i_vsc

        self.control_Q = control_q

        self.verbose = verbose

        self.initialize_with_existing_solution = initialize_with_existing_solution

        self.control_taps_modules = control_taps_modules

        self.control_taps_phase = control_taps_phase

        self.control_remote_voltage = control_remote_voltage

        self.orthogonalize_controls = orthogonalize_controls

        self.apply_temperature_correction = apply_temperature_correction

        self.branch_impedance_tolerance_mode = branch_impedance_tolerance_mode

        self.distributed_slack = distributed_slack

        self.ignore_single_node_islands = ignore_single_node_islands

        self.trust_radius = trust_radius

        self.backtracking_parameter = backtracking_parameter

        self.use_stored_guess = use_stored_guess

        self.initialize_angles = initialize_angles

        self.use_autodiff_jacobian = use_autodiff_jacobian

        self.generate_report = generate_report

        self.use_numerical_circuit_update: bool = use_numerical_circuit_update
