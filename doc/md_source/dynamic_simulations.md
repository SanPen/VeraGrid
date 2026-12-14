# 🧲 Dynamic simulations

VeraGrid provides two complementary time-domain simulation workflows:

- **RMS simulation** for phasor-domain electromechanical and controller dynamics.
- **EMT simulation** for instantaneous, phase-domain electromagnetic transients.
- **Small-signal stability** for RMS modal analysis and EMT Floquet analysis.

The dynamic documentation is organized by task. Start with the theory if you need to understand the mathematical model and initialization, continue with the RMS or EMT workflow for a simulation, and use the modelling section when creating or editing dynamic models.

## 0. Zero-to-Hero Guide: Dynamic Simulations

This guide takes you from steady-state power flow intuition to configuring, validating, and running RMS, EMT, and small-signal stability studies in VeraGrid.

### 0.1 Conceptual & Technical Foundations

#### Level 1 — Why Dynamic Simulation? (From Snapshots to Time-Domain Stability)
A static power flow solves a single steady-state operating snapshot. Real power grids, however, are continuously perturbed by faults, line trips, load steps, and fast converter control actions. Dynamic simulation integrates the system's equations forward in time to track how rotor angles, frequencies, voltages, and currents evolve after a disturbance, while small-signal stability analysis determines whether small perturbations around an operating point or periodic trajectory decay or grow.

#### Level 2 — Core Formulations: RMS, EMT, and Small-Signal Stability
VeraGrid provides two complementary time-domain formulations and matching small-signal methods:

- **RMS simulation (phasor domain)**: Models electromechanical and controller dynamics as differential-algebraic equations (DAEs) around the fundamental frequency:
  $$
  \dot{x} = f(x, y, u), \qquad 0 = g(x, y, u)
  $$
  where $x$ are dynamic states, $y$ are algebraic network variables, and $u$ are inputs/events. RMS is ideal for system-wide stability studies.
- **EMT simulation (phase domain)**: Models instantaneous, phase-domain voltages and currents, capturing fast electromagnetic transients and switching or converter dynamics.
- **Small-signal stability**: RMS small-signal analysis linearizes the initialized DAE system around an equilibrium or a selected trajectory point (yielding modal results and participation factors). EMT small-signal analysis evaluates a periodic steady-state trajectory using Floquet multipliers and modes.

| Workflow | Domain | Mathematical Basis | Primary Outputs |
| :--- | :--- | :--- | :--- |
| **RMS simulation** | Phasor domain | Fundamental-frequency DAEs | Time trajectories, initialization & convergence status |
| **EMT simulation** | Phase domain | Instantaneous phase voltages & currents | Fast transient trajectories, switching/converter waveforms |
| **RMS small-signal** | Phasor domain | Linearization around equilibrium or trajectory point | Modal analysis & participation factors |
| **EMT small-signal** | Phase domain | Periodic steady-state orbit analysis | Floquet multipliers and modes |

#### Level 3 — VeraGrid Execution & Lifecycle
VeraGrid represents dynamic devices using symbolic DAE `Block`s—either assigned from the built-in dynamic model library templates or assembled from custom blocks in the dynamic editor. Every study follows a unified lifecycle:
1. **Operating-point initialization**: Solve the static network power flow to obtain initial bus voltages and power injections.
2. **Model assembly & validation**: Attach RMS or EMT `Block` models to participating devices and verify connections, variables, equations, parameters, and initialization expressions.
3. **Event & plot binding**: Define at least one RMS or EMT event group (even an empty group for an undisturbed base case), add optional step or ramp events, and configure reusable plot groups on the **Events** and **Plots** pages.
4. **Time integration / stability analysis**: Execute the simulation over the configured horizon, time step, tolerance, initialization, and formulation-specific solver settings, then inspect initialization status, convergence, trajectories, and modal/Floquet outputs.

Because the GUI and Python API operate on the exact same grid, model, event group, and result objects, any model or event group created in the dynamic editor is immediately available to simulation drivers and API scripts.

#### Level 4 — Common Pitfalls & Best Practices
| Pitfall | Root Cause | Best Practice |
| :--- | :--- | :--- |
| **Initialization fails immediately** | Missing steady-state power flow solution or inconsistent `Block` initialization expressions | Always solve the static power flow first and validate model connections, parameters, and initialization data before integrating. |
| **Simulation refuses to start** | No RMS or EMT event group defined | Create at least one event group—use an empty group to run an undisturbed base-case ("flat start") check. |
| **Fast converter/switching transients missed** | Using phasor-domain RMS for phenomena requiring instantaneous phase-domain detail | Switch to EMT simulation for fast electromagnetic transients and converter switching dynamics. |
| **Unexplained divergence after disturbance** | Time step too large or tolerance too loose for the fastest dynamics | Tighten solver tolerance, reduce the integration time step, and verify undisturbed steady-state convergence first. |
| **Cross-software discrepancies** | Differing model scope or parameter conventions | Consult [Dynamic simulation benchmarks](dynamic_benchmarks.md) for ANDES, PowerFactory, STAMP, and PowerSimulationsDynamics.jl comparisons. |

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
Before launching a dynamic simulation, verify that your project has:
1. A solved static network operating point (bus voltages and power injections from steady-state power flow).
2. An RMS or EMT `Block` model (from the dynamic model library or custom-built) assigned to every participating device.
3. Validated model connections, variables, equations, parameters, and initialization expressions.
4. At least one RMS or EMT event group (empty for an undisturbed base case, or populated with step/ramp events).

#### Path A: GUI Workflow (Dynamic Workspace & Simulation)
1. **Solve the static operating point**: Open your network and run the steady-state power flow.
2. **Assign and validate dynamic models**: Open the dynamic model editor, assign RMS or EMT template models (or assemble custom `Block`s) to participating devices, and verify all variables, equations, parameters, and initialization expressions.
3. **Create event and plot groups**: On the **Events** page, create an RMS or EMT event group (leave it empty for a base-case run, or add step/ramp events). On the **Plots** page, configure reusable plot groups for key states and algebraic outputs.
4. **Configure solver settings & run**: Set the simulation horizon, time step, tolerance, initialization, and formulation-specific solver settings, then launch the RMS or EMT simulation.
5. **Inspect results**: Check initialization status and convergence, review time-domain trajectories in your plot groups, and use the **Comparison** page (or small-signal modal / Floquet tools) to evaluate stability.

#### Path B: Python API Workflow (Shared Grid, Model & Event Objects)
Because VeraGrid's GUI and API share the exact same grid, model, event group, and result objects, a study built in the dynamic editor can be executed reproducibly from Python:

```python
import VeraGridEngine as vg
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowOptions
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.enumerations import DynamicIntegrationMethod, RmsInitializationMethod

# 1. Load a grid with RMS dynamic models attached and add an event group
grid = vg.open_file("path/to/dynamic_grid.veragrid")
if not grid.rms_events_groups:
    grid.add_rms_events_group(vg.RmsEventsGroup(name="Base case"))

# 2. Solve the steady-state power flow for initialization
pf_options = PowerFlowOptions(solver_type=vg.SolverType.NR)
pf_results = vg.power_flow(grid, options=pf_options)

# 3. Configure and run the RMS time-domain simulation
rms_options = RmsOptions(
    time_step=0.001,
    simulation_time=1.0,
    tolerance=1e-6,
    integration_method=DynamicIntegrationMethod.DaeBackEuler,
    initialization_method=RmsInitializationMethod.Explicit,
)
driver = RmsSimulationDriver(grid=grid, options=rms_options, pf_results=pf_results)
driver.run()

# 4. Check initialization, convergence, and trajectory shape
res = driver.results
if res is not None and res.has_event_group_results[0]:
    print("Initialized:", res.well_initialized[0], "Converged:", res.converged[0])
    print("Trajectories shape:", res.values[:, :, 0].shape)
```

For concrete, runnable Python scripts tailored to each formulation, follow the dedicated [RMS simulations](rms_simulations.md) and [EMT simulations](emt_simulations.md) guides.

#### Verification & Next Steps
1. **Flat-start check**: Run an undisturbed event group first and confirm all state derivatives remain near zero and trajectories stay flat.
2. **Disturbance & small-signal check**: Enable step/ramp events and verify post-disturbance damping, or run [RMS Small-Signal stability](small_signal_stability_rms.md) / [EMT Small-Signal stability](small_signal_stability_emt.md) for modal participation factors or Floquet multipliers.
3. **Explore deeper**: Continue to [Dynamic simulation theory](dynamic_theory.md), [Building dynamic models](dynamic_modeling.md), or [Dynamic simulation benchmarks](dynamic_benchmarks.md).

---

## 1. Dynamic simulation theory

The general theory page explains differential-algebraic equations (DAEs), model assembly, initialization, time integration, events, and how to choose between RMS and EMT. The RMS and EMT pages then describe the formulation-specific workflow, settings, results, GUI procedure, and API example.

```{toctree}
:maxdepth: 2

dynamic_theory
rms_simulations
emt_simulations
```

### Small-signal stability

Small-signal studies use an initialized dynamic model to assess how small perturbations evolve. RMS analysis linearizes around an equilibrium or a selected trajectory point. EMT analysis evaluates a periodic steady-state trajectory using Floquet multipliers.

```{toctree}
:maxdepth: 1

small_signal_stability_rms
small_signal_stability_emt
```

## 2. Benchmarking against other software

The benchmarking guide gathers the cross-software validation of RMS, EMT, and
small-signal workflows. It explains the comparison method, numerical metrics,
results, model-scope limitations, and the evidence required when adding a new
benchmark.

```{toctree}
:maxdepth: 1

dynamic_benchmarks
```

## 3. Dynamic editor and model construction

Dynamic models can be assigned from a template or assembled from blocks. The modelling guide describes the common block structure and API workflow. The editor guide covers the model editor, Events, Comparison, and Plots pages. The DAE authoring guide is the detailed reference for writing equations and initialization expressions.

```{toctree}
:maxdepth: 2

dynamic_modeling
dynamic_editor
```

## 4. Dynamic model library

The library reference documents the models and reusable blocks currently shipped with VeraGrid. Its navigation follows the present library organization and is kept separate from the theory and authoring guides.

```{toctree}
:maxdepth: 2

dynamic_model_library_index
```

## Recommended reading paths

| Goal | Start here | Continue with |
|---|---|---|
| Choose a simulation domain | [Dynamic simulation theory](dynamic_theory.md) | [RMS](rms_simulations.md) or [EMT](emt_simulations.md) |
| Run an RMS study | [RMS simulations](rms_simulations.md) | Guided two-bus RMS tutorial & API example |
| Run an EMT study | [EMT simulations](emt_simulations.md) | Guided two-bus three-phase EMT tutorial & API example |
| Assess RMS small-signal stability | [RMS Small-Signal stability](small_signal_stability_rms.md) | Modal results and participation factors |
| Assess EMT periodic-orbit stability | [EMT Small-Signal stability](small_signal_stability_emt.md) | Floquet multipliers and modes |
| Review cross-software validation | [Dynamic simulation benchmarks](dynamic_benchmarks.md) | ANDES, PowerFactory, STAMP, and PowerSimulationsDynamics.jl |
| Build or edit a model | [Building dynamic models](dynamic_modeling.md) | [Dynamic workspace and editors](dynamic_editor.md) |
| Write DAE equations | [Writing DAE models in VeraGrid](dae_block_authoring.md) | [Physical network contracts](dynamic_physical_network_contracts.md) |
| Look up a supplied model | [Dynamic model library](dynamic_model_library_index.md) | The model's reference page |

## End-to-end workflow

1. Build or import the static network and solve the required operating point.
2. Assign an RMS or EMT model to every device that participates in the dynamic study.
3. Validate the model connections, variables, equations, parameters, and initialization data.
4. Create at least one RMS or EMT event group. A group can represent the undisturbed base case even when it contains no events.
5. Define optional step or ramp events and prepare reusable plots.
6. Configure the simulation horizon, time step, tolerance, initialization, and formulation-specific solver settings.
7. Run the simulation and inspect convergence, initialization status, trajectories, and plot groups.

The GUI and API operate on the same grid, model, event, and result objects. A model saved in the dynamic editor is therefore available to the simulation drivers and to API scripts.
