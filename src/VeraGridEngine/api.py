# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

"""
NOTE: Do not optimize or remove imports here, this is the API and exposes functionality outside
"""

from VeraGridEngine.enumerations import *
from VeraGridEngine.basic_structures import *
from VeraGridEngine.Simulations import *
from VeraGridEngine.IO import *
from VeraGridEngine.Devices import *
from VeraGridEngine.DataStructures import *
from VeraGridEngine.Topology import *
from VeraGridEngine.Compilers import *
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.IO.file_save import FileSave, FileSavingOptions, save_veragrid_multiverse
from VeraGridEngine.IO.veragrid.remote import (gather_model_as_jsons_for_communication, RemoteInstruction,
                                               SimulationTypes, send_json_data, get_certificate_path, get_certificate)
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at, NumericalCircuit
from VeraGridEngine.Utils.Symbolic.block_helpers import *


def open_file(filename: Union[str, List[str]],
              options: FileOpenOptions | None = None) -> MultiCircuit:
    """
    Open file
    :param filename: name of the file (.veragrid, .ejson, .m, .xml, .zip, etc.) or list of files (.xml, .zip)
    :param options: FileOpenOptions instance (optional)
    :return: MultiCircuit instance
    """
    drv = FileOpen(file_name=filename, options=options)
    drv.open()
    if drv.circuit is None:
        drv.logger.print("Error")
        raise Exception("File open error")
    return drv.circuit

def open_multiverse(filename: Union[str, List[str]],
              options: FileOpenOptions | None = None) -> MultiVerse:
    """
    Open file
    :param filename: name of the file (.veragrid, .ejson, .m, .xml, .zip, etc.) or list of files (.xml, .zip)
    :param options: FileOpenOptions instance (optional)
    :return: MultiVerse instance
    """
    drv = FileOpen(file_name=filename, options=options)
    drv.open()
    if drv.multiverse is None:
        raise Exception("No multiverse found :(")
    else:
        return drv.multiverse


def save_file(grid: MultiCircuit, filename: str, drivers_to_save: List[DriverToSave] | None = None):
    """
    Save file
    :param grid: MultiCircuit instance
    :param filename: name of the file (.veragrid, .ejson)
    :param drivers_to_save: List of drivers to save, this structure can be obtained from driver.get_save_data()
    """
    FileSave(
        circuit=grid,
        file_name=filename,
        options=FileSavingOptions(
            sessions_data=list() if drivers_to_save is None else drivers_to_save,
            scn_idx=0,
        ),
    ).save()


def save_multiverse(mv: MultiVerse, filename: str, drivers_to_save: List[DriverToSave] | None = None):
    """
    Save file
    :param mv: MultiVerse instance
    :param filename: name of the file (.veragrid)
    :param drivers_to_save: List of drivers to save, this structure can be obtained from driver.get_save_data()
    """
    save_veragrid_multiverse(
        file_name=filename,
        options=FileSavingOptions(
            sessions_data=list() if drivers_to_save is None else drivers_to_save,
            scn_idx=0,
        ),
        multiverse=mv
    )


def open_cgmes(filenames: Union[str, List[str]], cgmes_version=CGMESVersions.v2_4_15) -> MultiCircuit | None:
    """
    Open CGMES files
    :param filenames: name of the file (.xml, .zip) or list of files (.xml, .zip)
    :param cgmes_version: CGMES version
    :return: MultiCircuit instance
    """
    return FileOpen(
        file_name=filenames,
        options=FileOpenOptions(
            cgmes_version=cgmes_version,
            file_type=FileType.CGMES
        )
    ).open()


def save_cgmes_file(grid: MultiCircuit,
                    filename: str,
                    cgmes_boundary_set_path: str,
                    cgmes_version: CGMESVersions = CGMESVersions.v2_4_15,
                    pf_results: Union[None, PowerFlowResults] = None, ) -> Logger:
    """
    Save the grid in CGMES format
    :param grid: MultiCircuit
    :param filename: name of the CGMES file(.zip)
    :param cgmes_boundary_set_path: Path to the boundary set in a single zip file
    :param cgmes_version: CGMESVersions
    :param pf_results: Matching PowerFlowResults (optional)
    :return: Logger
    """
    # define a logger
    logger = Logger()

    # define the export options
    options = FileSavingOptions(file_type=FileType.CGMES, scn_idx=0)
    options.cgmes_one_file_per_profile = False
    options.cgmes_profiles = [CgmesProfileType.EQ,
                              CgmesProfileType.OP,
                              CgmesProfileType.TP,
                              CgmesProfileType.SSH]
    options.cgmes_version = cgmes_version

    if pf_results is not None:
        # pack the results for saving
        pf_session_data = DriverToSave(name="powerflow results",
                                       tpe=SimulationTypes.PowerFlow_run,
                                       results=pf_results,
                                       logger=logger)

        options.sessions_data.append(pf_session_data)

        options.cgmes_profiles.append(CgmesProfileType.SV)

    # since the CGMES boundary set is an external file, you need to define where it is
    options.cgmes_boundary_set = cgmes_boundary_set_path

    # save in CGMES format
    handler = FileSave(circuit=grid, file_name=filename, options=options)
    logger += handler.save()

    return logger


def power_flow(grid: MultiCircuit,
               options: PowerFlowOptions | None = None,
               engine: EngineType = EngineType.VeraGrid,
               scn_idx: int = 0, apply_snapshot_reference_policy: bool = True) -> PowerFlowResults:
    """
    Run power flow on the snapshot

    :param grid: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param options: PowerFlowOptions instance
    :param engine: Engine to run with
    :param apply_snapshot_reference_policy: Apply the grid's declared-reference policy for standalone VeraGrid
        snapshots; shared precursor calculations can retain legacy PV promotion by passing ``False``.
    :return: PowerFlowResults instance
    """
    if options is None:
        options = PowerFlowOptions()
    else:
        pass

    driver: PowerFlowDriver = PowerFlowDriver(grid=grid, options=options, engine=engine,
                                             apply_snapshot_reference_policy=apply_snapshot_reference_policy)

    driver.run()

    return driver.results


def power_flow3ph(grid: MultiCircuit,
                  options: PowerFlowOptions | None = None,
                  engine=EngineType.VeraGrid,
                  scn_idx: int = 0) -> PowerFlowResults3Ph:
    """
    Run power flow on the snapshot
    :param grid: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param options: PowerFlowOptions instance
    :param engine: Engine to run with
    :return: PowerFlowResults instance
    """
    if options is None:
        options = PowerFlowOptions()

    driver = PowerFlowDriver3Ph(grid=grid, options=options, engine=engine)

    driver.run()

    return driver.results


def power_flow3ph_ts(grid: MultiCircuit,
                     scn_idx: int,
                     options: PowerFlowOptions | None = None,
                     time_indices: Union[IntVec, None] = None,
                     clustering_results: Union[ClusteringResults, None] = None,
                     auto_expand: bool = True,
                     engine=EngineType.VeraGrid) -> PowerFlowTimeSeriesResults3Ph:
    """
    Run three-phase power flow on the time series.

    :param grid: MultiCircuit instance.
    :param scn_idx: Stochastic scenario column to compile.
    :param options: PowerFlowOptions instance (optional).
    :param time_indices: Array of time indices to simulate, if ``None`` all are used.
    :param clustering_results: ClusteringResults (optional).
    :param auto_expand: If true the clustering results are expanded if clustering_results is provided.
    :param engine: Engine to run with.
    :return: Three-phase time-series power-flow results.
    """
    if options is None:
        options = PowerFlowOptions()
    else:
        pass

    ti = grid.get_all_time_indices() if time_indices is None else time_indices

    driver = PowerFlowTimeSeriesDriver3Ph(grid=grid,
                                          scn_idx=scn_idx,
                                          options=options,
                                          time_indices=ti,
                                          clustering_results=clustering_results,
                                          engine=engine)
    driver.run()

    if auto_expand and clustering_results is not None:
        driver.results.expand_clustered_results()
    else:
        pass

    return driver.results


def power_flow_ts(grid: MultiCircuit,
                  scn_idx: int,
                  options: PowerFlowOptions | None = None,
                  time_indices: Union[IntVec, None] = None,
                  clustering_results: Union[ClusteringResults, None] = None,
                  auto_expand: bool = True,
                  engine=EngineType.VeraGrid) -> PowerFlowTimeSeriesResults:
    """
    Run power flow on the time series
    :param grid: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param options: PowerFlowOptions instance (optional)
    :param time_indices: Array of time indices to simulate, if None all are used (optional)
    :param clustering_results: ClusteringResults (optional)
    :param auto_expand: If true the clustering results are expanded if clustering_results is provided
    :param engine: Engine to run with (optional, default VeraGrid)
    :return: PowerFlowResults instance
    """
    if options is None:
        options = PowerFlowOptions()

    #  compose the time indices
    ti = grid.get_all_time_indices() if time_indices is None else time_indices

    # create the driver
    driver = PowerFlowTimeSeriesDriver(grid=grid,
                                       scn_idx=scn_idx,
                                       options=options,
                                       time_indices=ti,
                                       clustering_results=clustering_results,
                                       engine=engine)
    # run
    driver.run()

    if auto_expand and clustering_results is not None:
        driver.results.expand_clustered_results()

    return driver.results


def linear_power_flow(grid: MultiCircuit,
                      scn_idx: int,
                      options: LinearAnalysisOptions | None = None) -> LinearAnalysisResults:
    """
    Run linear power flow on the snapshot
    :param grid: MultiCircuit instance
    :param options: LinearAnalysisOptions instance
    :return: LinearAnalysisResults instance
    """
    if options is None:
        options = LinearAnalysisOptions()

    # snapshot
    sn_driver = LinearAnalysisDriver(grid=grid,  options=options)
    sn_driver.run()

    return sn_driver.results


def linear_power_flow_ts(grid: MultiCircuit,
                         scn_idx: int,
                         options: LinearAnalysisOptions | None = None) -> LinearAnalysisTimeSeriesResults:
    """
    Run linear power flow time series
    :param grid: MultiCircuit instance
    :param options: LinearAnalysisOptions instance
    :return: LinearAnalysisTimeSeriesResults instance
    """
    if options is None:
        options = LinearAnalysisOptions()

    # snapshot
    sn_driver = LinearAnalysisTimeSeriesDriver(grid=grid, scn_idx=scn_idx, options=options)
    sn_driver.run()

    return sn_driver.results


def short_circuit(grid: MultiCircuit,
                  scn_idx: int,
                  fault_index: int,
                  fault_type=FaultType.LG,
                  pf_options: PowerFlowOptions = PowerFlowOptions(),
                  pf_results: PowerFlowResults | None = None,
                  pf_results3ph: PowerFlowResults3Ph | None = None) -> ShortCircuitResults:
    """
    Run short circuit
    :param grid: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param fault_index: Bus fault index
    :param fault_type: Short circuit FaultType
    :param pf_options: Power Flow Options instance (optional)
    :param pf_results: PowerFlowResults (optional, if none, a power flow is run)
    :param pf_results3ph: PowerFlowResults3Ph (optional, if none, a power flow is run)
    :return: Short circuit results
    """
    if pf_results is None:
        pf_results = power_flow(grid=grid,
                                scn_idx=scn_idx,
                                options=pf_options,
                                apply_snapshot_reference_policy=False)
    else:
        pass

    sc_options = ShortCircuitOptions()

    grid.add_short_circuit_event(
        ShortCircuitEvent(
            device=grid.buses[fault_index],
            fault_type=fault_type,
            method=MethodShortCircuit.sequences,
            phases=PhasesShortCircuit.a
        )
    )

    sc = ShortCircuitDriver(grid=grid,
                            options=sc_options,
                            pf_options=pf_options,
                            pf_results=pf_results,
                            pf_results3ph=pf_results3ph)
    sc.run()

    return sc.results


def continuation_power_flow(grid: MultiCircuit,
                            scn_idx: int,
                            options: ContinuationPowerFlowOptions | None = None,
                            pf_options: PowerFlowOptions = PowerFlowOptions(),
                            pf_results: PowerFlowResults | None = None,
                            factor: Vec | float = 2.0,
                            stop_at=CpfStopAt.Full) -> ShortCircuitResults:
    """
    Run continuation power flow circuit

    :param grid: MultiCircuit instance
    :param scn_idx: Stochastic scenario column to compile
    :param options: ContinuationPowerFlowOptions instance (optional)
    :param pf_options: Power Flow Options instance (optional)
    :param pf_results: PowerFlowResults (optional, if none, a power flow is run)
    :param factor: number or vector to multiply the base power injection to provide the loading direction.
        If a vector, it must be the same size as Sbus (optional).
    :param stop_at: Where to stop [CpfStopAt.Full, Nose, ExtraOverloads] (optional)
    :return: Short circuit results
    """
    if pf_results is None:
        pf_results2 = power_flow(grid=grid,
                                 scn_idx=scn_idx,
                                 options=pf_options,
                                 apply_snapshot_reference_policy=False)
    else:
        pf_results2 = pf_results

    # declare the CPF options
    if options is None:
        options2 = ContinuationPowerFlowOptions(step=0.001,
                                                approximation_order=CpfParametrization.ArcLength,
                                                adapt_step=True,
                                                step_min=0.00001,
                                                step_max=0.2,
                                                error_tol=1e-3,
                                                tol=1e-6,
                                                max_it=20,
                                                stop_at=stop_at,
                                                verbose=False)
    else:
        options2 = options

    # We compose the target direction
    base_power = pf_results2.Sbus / grid.Sbase
    vc_inputs = ContinuationPowerFlowInput(Sbase=base_power,
                                           Vbase=pf_results2.voltage,
                                           Starget=base_power * factor)

    # declare the CPF driver and run
    vc = ContinuationPowerFlowDriver(grid=grid,
                                     options=options2,
                                     inputs=vc_inputs,
                                     pf_options=pf_options,
                                     scn_idx=scn_idx)
    vc.run()

    return vc.results


def nonlinear_opf(grid: MultiCircuit,
                  scn_idx: int,
                  opf_options: OptimalPowerFlowOptions = OptimalPowerFlowOptions(),
                  plot_error: bool = False) -> NonlinearOPFResults:
    """
    Run AC Optimal Power Flow
    :param grid: MultiCircuit instance
    :param opf_options: Optimal Power Flow Options instance (optional)
    :param plot_error: Boolean that selects to plot error
    :param scn_idx: Stochastic scenario column to compile
    :return: AC Optimal Power Flow results
    """

    acopf_res = run_nonlinear_opf(grid=grid,
                                  opf_options=opf_options,
                                  plot_error=plot_error,
                                  scn_idx=scn_idx)

    return acopf_res


def linear_opf(grid: MultiCircuit,
               scn_idx: int,
               options: OptimalPowerFlowOptions = OptimalPowerFlowOptions()) -> OptimalPowerFlowResults:
    """
    Run Linear Optimal Power Flow
    :param grid: MultiCircuit instance
    :param options: Optimal Power Flow Options instance (optional)
    :param scn_idx: Stochastic scenario column to compile
    :return: Linear Optimal Power Flow results
    """

    # declare the snapshot opf
    opf_driver_ = OptimalPowerFlowDriver(grid=grid, options=options)
    opf_driver_.run()

    return opf_driver_.results


def simple_opf(grid: MultiCircuit,
               scn_idx: int,
               options: OptimalPowerFlowOptions = OptimalPowerFlowOptions(
                   solver=SolverType.GREEDY_DISPATCH_OPF,
               )) -> OptimalPowerFlowResults:
    """
    Run Linear Optimal Power Flow
    :param grid: MultiCircuit instance
    :param options: Optimal Power Flow Options instance (optional)
    :param scn_idx: Stochastic scenario column to compile
    :return: Linear Optimal Power Flow results
    """

    # declare the snapshot opf
    opf_driver_ = OptimalPowerFlowDriver(grid=grid, options=options)
    opf_driver_.run()

    return opf_driver_.results


def balanced_pf(grid: MultiCircuit,
                scn_idx: int,
                options: PowerFlowOptions = None,
                opf_options: OptimalPowerFlowOptions = None,
                engine=EngineType.VeraGrid) -> PowerFlowResults:
    """
    Run Linear Optimal Power Flow and feed that to a power flow
    :param grid: MultiCircuit instance
    :param options: PowerFlowOptions (optional)
    :param opf_options: Optimal Power Flow Options instance (optional)
    :param engine: EngineType (optional)
    :param scn_idx: Stochastic scenario column to compile
    :return: PowerFlowResults instance
    """
    if opf_options is None:
        opf_options = OptimalPowerFlowOptions(solver=SolverType.GREEDY_DISPATCH_OPF)

    # declare the snapshot opf
    opf_driver_ = OptimalPowerFlowDriver(grid=grid, options=opf_options)
    opf_driver_.run()

    if options is None:
        options = PowerFlowOptions()

    driver_ = PowerFlowDriver(grid=grid,
                             options=options,
                             opf_results=opf_driver_.results,
                             engine=engine,
)

    driver_.run()

    return driver_.results


def contingencies_ts(circuit: MultiCircuit,
                     scn_idx: int,
                     use_clustering: bool = False,
                     n_points: int = 100,
                     use_srap=False,
                     srap_max_power=1300.0,
                     srap_top_n=5,
                     srap_deadband=10,
                     srap_rever_to_nominal_rating=True,
                     detailed_massive_report=True,
                     contingency_deadband=0.0,
                     contingency_method=ContingencyMethod.Linear) -> ContingencyAnalysisTimeSeriesResults:
    """
    Run a time series contingency analysis
    :param circuit: MultiCircuit instance
    :param use_clustering: Use clustering?
    :param n_points: Number of points for clustering
    :param use_srap: Use SRAP?
    :param srap_max_power: Max power in SRAP
    :param srap_top_n: Top number of SRAP nodes to consider
    :param srap_deadband: Deadband for SRAP power
    :param srap_rever_to_nominal_rating: Revert to nominal rating for SRAP flow
    :param detailed_massive_report: Detailed massive report?
    :param contingency_deadband: Deadband for contingency analysis
    :param contingency_method: Contingency analysis method (ContingencyMethod)
    :return: ContingencyAnalysisTimeSeriesResults
    """

    if use_clustering:
        options_clustering = ClusteringAnalysisOptions(n_points=n_points)
        driver_clustering = ClusteringDriver(
            grid=circuit,
            options=options_clustering,
            scn_idx=scn_idx)
        driver_clustering.run()
        clustering_results_ = driver_clustering.results
    else:
        clustering_results_ = None

    # declare the contingency analysis options
    options_contingencies = ContingencyAnalysisOptions(
        pf_options=PowerFlowOptions(SolverType.Linear),
        lin_options=LinearAnalysisOptions(),
        use_srap=use_srap,
        srap_max_power=srap_max_power,
        srap_top_n=srap_top_n,
        srap_deadband=srap_deadband,
        srap_rever_to_nominal_rating=srap_rever_to_nominal_rating,
        detailed_massive_report=detailed_massive_report,
        contingency_deadband=contingency_deadband,
        contingency_method=contingency_method,
        contingency_groups=circuit.contingency_groups
    )

    # declare the contingency drivers
    driver_contingencies = ContingencyAnalysisTimeSeriesDriver(
        grid=circuit,
        scn_idx=scn_idx,
        options=options_contingencies,
        time_indices=circuit.get_all_time_indices(),
        clustering_results=clustering_results_
    )

    # run!
    driver_contingencies.run()

    if use_clustering:
        # this reconciles the results time steps properly
        driver_contingencies.results.expand_clustered_results()

    return driver_contingencies.results


def contingency_analysis(grid: MultiCircuit,
                         scn_idx: int,
                         options: ContingencyAnalysisOptions | None = None) -> ContingencyAnalysisResults:
    """

    :param grid:
    :param options:
    :param scn_idx: Stochastic scenario column to analyze.
    :return:
    """
    pf_options = PowerFlowOptions(solver_type=SolverType.NR)

    # declare the contingency options
    if options is None:
        options = ContingencyAnalysisOptions(

            # Contingency method to use
            contingency_method=ContingencyMethod.PowerFlow,

            # optional, you can send here any contingency groups
            contingency_groups=grid.get_contingency_groups(),

            # if no power flow options are provided
            # a linear power flow is used
            pf_options=pf_options
        )

    # Get all the defined contingency groups from the circuit
    contingency_groups = grid.get_contingency_groups()

    # Pass the list of contingency groups as required (optional)
    linear_multiple_contingencies = LinearMultiContingencies(grid=grid,
                                                             contingency_groups_used=contingency_groups)

    simulation = ContingencyAnalysisDriver(grid=grid,
                                           options=options,
                                           linear_multiple_contingencies=linear_multiple_contingencies,
                                           scn_idx=scn_idx)

    simulation.run()

    return simulation.results


def clustering(circuit: MultiCircuit, scn_idx: int, n_points: int = 100) -> ClusteringResults:
    """
    Perform a clustering analysis for time series
    This will analyze the loads and non dispatchable generation to get the time
    indices that best represent the whole time series. It included each sample probability
    :param circuit: MultiCircuit
    :param n_points: number of clustering points
    :param scn_idx: Stochastic scenario column to cluster.
    :return: ClusteringResults
    """
    opts = ClusteringAnalysisOptions(n_points)
    drv = ClusteringDriver(grid=circuit, options=opts, scn_idx=scn_idx)
    drv.run()
    return drv.results


def sddp(
    grid: MultiCircuit,
    options: Union[SddpOptions, None] = None,
    time_indices: Union[IntVec, None] = None,
    clustering_results: Union[ClusteringResults, None] = None,
) -> SddpResults:
    """
    Run Stochastic Dual Dynamic Programming (SDDP) to compute future water values,
    battery electricity values, and multi-stage stochastic dispatch.

    :param grid: MultiCircuit instance with time series and optional stochastic scenarios.
    :param options: SddpOptions configuration (optional).
    :param time_indices: Optional subset of time indices to simulate.
    :param clustering_results: Optional clustering results.
    :return: SddpResults instance.
    """
    opts: SddpOptions
    if options is None:
        opts = SddpOptions()
    else:
        opts = options

    drv: SddpDriver = SddpDriver(
        grid=grid,
        options=opts,
        time_indices=time_indices,
        clustering_results=clustering_results,
    )
    drv.run()
    return drv.results
