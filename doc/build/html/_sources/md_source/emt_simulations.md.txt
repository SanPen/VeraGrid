# 🔬 EMT simulations

## Settings

Open **Settings** and select the corresponding page:

**EMT Dynamics**

![EMT Dynamics settings](figures/settings/vg-setting-emt-dynamics.png)


Electromagnetic transient (EMT) simulation is VeraGrid's instantaneous phase-domain workflow. It resolves voltages and currents through time and is intended for phenomena that cannot be represented adequately by fundamental-frequency phasors.

---

## 0. Zero-to-Hero Guide: EMT Simulations

This section takes you from instantaneous phase-domain intuition to configuring, initializing, and running an EMT simulation in VeraGrid.

### 0.1 Conceptual & Physical Foundations

#### Level 1 — Why EMT Simulation?
Fundamental-frequency phasor (RMS) models assume sinusoidal, balanced or quasi-steady-state waveforms. They cannot resolve sub-cycle switching transients, traveling waves on transmission lines, harmonic distortion, or fast inner current-control loops in power-electronic converters. **EMT simulation** solves the instantaneous phase-domain differential-algebraic equations ($a, b, c$, and optional neutral $N$) with microsecond-scale time steps (`1e-6 s`).

#### Level 2 — Current-Balance Formulation & Solver Options
VeraGrid formulates EMT networks using the **`CurrentBalance`** problem type, enforcing instantaneous Kirchhoff current balance at every phase node alongside device differential equations:

$$
\dot{x} = f(x, y, u), \qquad 0 = g_{\text{KCL}}(x, y, u)
$$

Through `EmtOptions`, you select:
- **Integration method**: `DAE_Trapezoidal`, `DAE_BackEuler`, or `DAE_bdf2`.
- **Initialization method**: `Explicit`, `ConsistentNewton`, `PseudoTransient`, or `Auto` (seeded from the steady-state power flow).
- **Solver type (`EmtSolverTypes`)**: `symbolic`, `structuralAD`, `structuralCompiled`, or `automatic`.

#### Level 3 — Common Pitfalls & Best Practices
- **Time step vs. fastest dynamic**: EMT typically requires microsecond steps (`1e-6 s` to `50e-6 s`); verify sensitive switching or wave transients with a smaller step.
- **Apply editor changes before creating events**: `EMT Events` and `EMT Plots` read the last *saved* EMT device models.
- **Line representation**: Use the **Pi line** template for lumped-parameter studies or the **Bergeron line model** when traveling-wave propagation matters; use a **Tower** template for unbalanced geometry.
- **Always check `well_initialized`, `converged`, and `has_event_group_results`** for each `EmtEventsGroup` before interpreting waveforms.

---

## When to use EMT

EMT is appropriate for:

- switching and protection-driven transients;
- converter inner-loop and modulation interactions;
- detailed line or transformer transients;
- phase-domain and unbalanced behaviour;
- fast control interactions and waveform distortion.

Use [RMS simulation](rms_simulations.md) when the main interest is electromechanical or outer-control behaviour. Shared DAE and initialization concepts are described in [Dynamic simulation theory](dynamic_theory.md), and the EMT comparison with STAMP is collected in [Dynamic simulation benchmarks](dynamic_benchmarks.md).

## EMT workflow & GUI settings

1. Build or import the static network.
2. Run and inspect the required power-flow operating point.
3. Assign saved EMT models to the participating devices.
4. Create at least one EMT event group (`EmtEventsGroup`); an empty group represents the base case.
5. Add optional step or ramp events (`EmtEvent`).
6. Prepare persistent plot groups in **EMT Plots** if required.
7. Configure the EMT settings and run the simulation.
8. Check initialization, convergence, and phase-domain trajectories for every scenario.

### EMT settings

The **EMT Dynamics** page shows the main settings on the left. The **Advanced settings** button opens a second column with the solver controls. Every GUI value maps to one `EmtOptions` field, and the GUI defaults are the `EmtOptions` defaults, so a GUI run and a script run with default options solve the same problem.

#### Main settings

| GUI setting | `EmtOptions` field | Default | Meaning |
|---|---|---|---|
| Integration | `integration_method` | trapezoid (`DaeTrapezoidal`) | Time-integration method. See the method guide below. |
| Initialization | `initialization_method` | auto (`Auto`) | How the periodic steady state is built from the power flow before $t = 0$. See the initialization guide below. |
| Problem | `problem_type` | standard (`CurrentBalance`) | Phase-domain current-balance formulation. It is the only EMT formulation offered. |
| Tolerance | `tolerance` | `1e-6` | Newton residual tolerance of each time step. Entered as an exponent: `6` means `1e-6`. |
| Simulation time | `simulation_time` | `0.02 s` | Total simulated time. |
| Time step | `time_step` | `5e-6 s` | Fixed integration step. Use an integer number of steps per fundamental period, for example 4000 steps for 50 Hz. |

**Integration method guide**

| Method | Use it when |
|---|---|
| trapezoid | Default. Second order and non-damping (A-stable): the reference choice for EMT, as it keeps the amplitude of oscillations. It can show non-physical ringing after switching; procedural logic steps restart with one implicit Euler step. |
| implicit euler | First order and strongly damping (L-stable). Use it to suppress numerical ringing or to check whether an oscillation is numerical, knowing that it also damps real high-frequency content. |
| bdf2 | Second order and damping (L-stable). A compromise between trapezoid accuracy and implicit Euler robustness. The first step is an implicit Euler step. |

**Initialization method guide**

| Method | What it does | Use it when |
|---|---|---|
| explicit | Each device solves its own initialization equations. The periodic steady state is not verified. | Every model has complete initialization equations. Fastest. |
| consistent newton | Explicit initialization, then a damped Newton solve of the reduced system. If it fails, the explicit start is kept and the failure is reported in the log. | The explicit start is close but not exactly consistent. |
| pseudo-transient | Each device is relaxed to its periodic steady state with a pseudo-transient continuation, with terminal voltages fixed at the power-flow values, and the assembled system is checked at four phases of the cycle. Explicit initialization is skipped, and the run stops if the check fails. | Models without complete initialization equations. Requires a balanced power flow. |
| auto | Default. Explicit initialization; devices without a complete explicit seed get the device pseudo-transient and the four-phase check; otherwise, the reduced Newton and then the reduced pseudo-transient run. If both fail, the explicit start is kept and reported. | Mixed or unknown models. The safest choice. |

#### Advanced settings

All advanced defaults are suitable for normal studies. Change them only to diagnose or to tune a difficult case.

**Solver**

| GUI setting | `EmtOptions` field | Default | Meaning |
|---|---|---|---|
| Jacobian backend | `solver_type` | structural AD (`StructuralAD`) | How the Jacobian is built. `symbolic`: symbolic differentiation, little setup. `structural AD`: sparse structural automatic differentiation with vectorized kernels; the general-purpose default. `structural compiled`: compiled kernels with reusable buffers; more setup, fastest per step, best for long runs and grids with many repeated models. `automatic AD`: sparse forward-mode automatic differentiation with graph colouring. |
| Sparse solver | `sparse_solver` | `CLU_Numba` | Sparse LU factorization for systems with more than 100 unknowns; smaller systems use dense LU. `CLU_Numba` and `SuperLU` are always available; `KLU`, `CLU` and `Pardiso` need their native libraries. An unavailable choice is reported and SuperLU is used. |
| Compiled warm-up | `compiled_warmup_policy` | adaptive | Enabled only with **structural compiled**. `adaptive` compiles the machine-code kernels before the run when it has at least 100 steps; `full` always compiles them; `off` never does and runs the Python kernels. Compiled kernels are cached, so the compile cost is paid once. |

**Initialization**

The pseudo-transient settings are enabled with pseudo-transient and auto, and **Newton backtracking** with consistent newton and auto.

| GUI setting | `EmtOptions` field | Default | Meaning |
|---|---|---|---|
| Newton tolerance | `init_newton_tol` | `1e-8` | Residual tolerance of the initialization Newton and pseudo-transient solvers. |
| Newton max. iterations | `init_newton_max_iter` | `20` | Iterations of the initialization Newton. It is also the Newton iteration limit of every time step. |
| Newton backtracking | `init_newton_backtracking` | On | Halves the initialization Newton step until the residual decreases. |
| PTC initial pseudo-time step | `init_ptc_dtau0` | `1.0` | First pseudo-time step of the pseudo-transient continuation. Lower it if the continuation diverges at the start. |
| PTC min. pseudo-time step | `init_ptc_dtau_min` | `1e-6` | Smallest pseudo-time step. |
| PTC max. pseudo-time step | `init_ptc_dtau_max` | `10.0` | Largest pseudo-time step. |
| PTC max. iterations | `init_ptc_max_iter` | `60` | Pseudo-transient iterations. Raise it if the continuation is still converging when it stops. |
| PTC backward Euler residual | `init_ptc_backward_euler_residual` | Off | Uses a backward Euler pseudo-time residual in the reduced pseudo-transient instead of the default direct form. |
| Allow state equilibrium | `init_allow_state_equilibrium` | On | States without an initialization equation use their equilibrium equation $f(x)=0$. Reduced Newton and pseudo-transient only. |
| Fix power-flow bus voltages | `init_fix_pf_bus_voltages` | Off | Keeps the bus voltages at the power-flow values. Reduced Newton and pseudo-transient only. |
| Fix seeded states | `init_fix_seeded_states` | On | Keeps already seeded states fixed; when off, they become unknowns that start from the seed. Reduced Newton and pseudo-transient only. |

**Newton robustness**

These settings act on the Newton solve of every time step. Enabling any of them switches to a slower diagnostic solve path, so keep them off unless a run fails to converge.

| GUI setting | `EmtOptions` field | Default | Meaning |
|---|---|---|---|
| Backtracking | `newton_enable_backtracking` | Off | Tries step fractions 1, β, β², … and accepts the first that lowers the residual. If none does, the full step is applied. |
| Backtracking factor | `newton_backtracking_beta` | `0.5` | Reduction factor β of each backtracking trial. |
| Backtracking min. step | `newton_backtracking_min_alpha` | `1e-4` | Smallest step fraction tried. |
| Backtracking max. iterations | `newton_backtracking_max_iter` | `6` | Reductions tried per Newton step. |
| Fallback solver | `newton_enable_fallback` | Off | When the LU solve fails or returns non-finite values, solves the Newton system by least squares instead. |

**FMI**

Used only when the grid contains FMU models in Model Exchange mode, with the same meaning as the RMS FMI settings.

| GUI setting | `EmtOptions` field | Default |
|---|---|---|
| Event time tolerance | `fmi_state_event_time_tolerance` | `1e-9 s` |
| Max. event iterations | `fmi_state_event_max_iterations` | `32` |
| Newton absolute tolerance | `fmi_me_newton_absolute_tolerance` | `1e-8` |
| Newton relative tolerance | `fmi_me_newton_relative_tolerance` | `1e-8` |
| Newton max. iterations | `fmi_me_newton_max_iterations` | `20` |
| Max. continuous states | `fmi_me_max_continuous_states` | `128` |
| Max. evaluations per step | `fmi_me_max_runtime_evaluations_per_step` | `100000` |

Diagnostic and expert fields such as `verbose`, `init_dense_threshold`, `init_periodic_samples`, the `newton_index1_*` and condition-number diagnostics, and the external sparse-solver plugin are available only through `EmtOptions`.

## Events

An `EmtEventsGroup` is one complete scenario. An `EmtEvent` changes one eligible model parameter using either a step or a ramp (typical targets include load impedances, source references, gates, switching controls, and fault parameters). Create and edit scenarios in the **EMT Events** page of the [dynamic workspace](dynamic_editor.md).

---

## Guided GUI Tutorial: Two-Bus Three-Phase EMT Model

This hands-on tutorial builds a 2-bus, 3-phase system (Thevenin generator, overhead tower line, and 3-phase resistive load) in the VeraGrid GUI, configures step and ramp resistance-change events, runs the EMT driver, and inspects the phase-domain waveforms.

### System model & per-unit bases

![Two-bus EMT model](figures/dynamics/system_model.png)

| Quantity | Value | Comment |
|---|---:|---|
| System base power, `Sbase` | 100 MVA | Common base for the exercise |
| Nominal frequency, `f` | 50 Hz | Used for `omega_base = 2*pi*f` |
| AC nominal voltage | 10 kV | Buses 0 and 1 |

(emt-device-parameters)=
### Device & simulation parameters

#### Grid, bus, and simulation settings

| Object | Parameter | Value |
|---|---|---:|
| Grid | `Sbase` / `freq` | 100 MVA / 50 Hz |
| Bus 0 | `is_dc` / `is_slack` / `Vnom` | `False` / `True` / 10 kV |
| Bus 1 | `is_dc` / `is_slack` / `Vnom` | `False` / `False` / 10 kV |

(emt-simulation-settings)=
| Simulation Setting | Value |
|---|---:|
| Integration | `DAE_Trapezoidal` |
| Initialisation | `Explicit` |
| Solver | `Structural Compiled` |
| Tolerance | `1e-4` |
| Simulation time | `0.06 s` |
| Time step | `1e-6 s` |

#### Static device parameters

| Device | Parameter | Value |
|---|---|---:|
| Generator 1 | `Vset` / `Snom` / `r1` / `x1` | 1.0 p.u. / 100 MVA / 0.001 / 1.7 |
| Load | `P` / `Pa` / `Pb` / `Pc` | 1 MVA / 0.33333 MVA / 0.33333 MVA / 0.33333 MVA |
| Load | `Q` / `Qa` / `Qb` / `Qc` / `conn` | 0.0 MVA / 0.0 / 0.0 / 0.0 / `Y` |
| Tower | Voltage / Wire | 10 kV / `-_ACSR_0.902` |

**Tower wire composition**

| X (m) | Y (m) | Phase |
|---:|---:|---:|
| -12 | 27 | 1 |
| 0 | 27 | 2 |
| 12 | 27 | 3 |

#### Dynamic device models

- **Generator:** Use the **complete generator EMT template**, build from generator/exciter/governor/stabilizer blocks, or use the **Thevenin equivalent** generator for simplified studies.
- **Line:** Use the **Pi line** template for standard studies (or **Bergeron line model** to capture traveling-wave propagation).
- **Load:** Select the **R load** template (3-phase `Y` configuration inherited from the static load).

(emt-events-section)=
#### EMT events

| Event | Device | Time (s) | Parameter | New value | Transition |
|---|---|---:|---|---:|---|
| Decrease load | Load | 0.02 | `R_A_Shunt_R_3ph`, `R_B_Shunt_R_3ph`, `R_C_Shunt_R_3ph` | 200 | Step |
| Increase load | Load | 0.04–0.05 | `R_A_Shunt_R_3ph`, `R_B_Shunt_R_3ph`, `R_C_Shunt_R_3ph` | 300 | Ramp |

### Step 1 — Static model construction & tower configuration

(emt-static-model-construction)=
![Static model built in VeraGrid](figures/dynamics/static_model_built.png)

1. Drag buses from the left **Library** bar onto the diagram, and right-click each bus to add injections (`Generator 1`, `Load`).

![Add injection menu](figures/dynamics/add_injection_menu.png)

2. (If modeling VSCs or DC lines, mark DC buses with `is_dc = True` in **Properties** before connecting.) Enter all static parameters from {ref}`emt-device-parameters`.
3. Configure the line either by entering balanced `R`, `X`, `B` directly or by building an unbalanced **Tower** template:
   - Press **Add default catalogue** in the main toolbar to load default wires, towers, and RMS/EMT templates.

![Add default catalogue](figures/dynamics/add_default_catalogue.png)

   - Open **Database → Catalogue → Towers**, click `+` (or edit an existing tower), select wire `-_ACSR_0.902`, enter the three phase positions, and set voltage `10 kV`.

![Tower editor](figures/dynamics/tower_editor.png)

   - Double-click the line on the diagram, open **Line editor**, select the tower template, load values, and click **Accept**.

![Line editor](figures/dynamics/line_editor.png)

4. Run **Power Flow** from the top toolbar to confirm the static operating point:

![Power flow result](figures/dynamics/power_flow_result.png)

### Step 2 — Dynamic model construction

Assign EMT models via the `emt_template` property (from the catalogue) or open the **EMT Editor** from the selected device:

![Open EMT editor menu](figures/dynamics/open_emt_editor_menu.png)

![EMT editor with initial connection blocks](figures/dynamics/emt_editor_initial_blocks.png)

1. Keep the initial grid-connection blocks (which expose the applicable phases and neutral) and drag source, line, load, or controller blocks from the library.
2. Inspect **Block Properties** (**General options**, **DAE model**, **Runtime logic**, and equation/LaTeX/PDF preview).
3. Connect all ports, validate the graph, and save the editor tab so the circuit updates before configuring events or plots.

![Example EMT Thevenin generator](figures/dynamics/generator_thevenin_model.png)

![Full converter example](figures/dynamics/full_generator_example.png)

### Step 3 — Events & plot preparation

1. Open **EMT Events** in the dynamic workspace and create an `EmtEventsGroup` named `load_resistance_change`.
2. Drag `R_A_Shunt_R_3ph`, `R_B_Shunt_R_3ph`, and `R_C_Shunt_R_3ph` from the left parameter tree into the group and configure the `0.02 s` steps (`200`) and `0.04–0.05 s` ramps (`300`) from {ref}`emt-events-section`.

![EMT event editor](figures/dynamics/emt_event_editor.png)

![Populated EMT events](figures/dynamics/events_added_in_events_editor.png)

3. Open **EMT Plots**, create a time-series plot group, and add the three phase voltages, currents, and load resistances (use an **X-Y group** only when plotting one signal against another).

### Step 4 — Simulation & inspecting GUI results

1. Open the EMT dynamic simulation command, verify the settings in {ref}`emt-simulation-settings`, and start the driver.

![EMT simulation menu](figures/dynamics/emt_simulation_menu.png)

2. Open **Results → EMT Dynamic** and select `load_resistance_change`:
   - Double-click a variable to plot its waveform, open your **EMT Plots** group to compare phases, or select a row to inspect numerical samples.
   - Verify initialization, convergence, and that waveforms respond at `0.02 s` and `0.04–0.05 s`.

![EMT dynamic results](figures/dynamics/emt_dynamic_results.png)

![EMT dynamic load resistance plot](figures/dynamics/plot_for_Rloads.png)

---

## Results from the API

`EmtResults` separates ordinary variables and their derivative trajectories:

```text
values.shape      = (time samples, exported variables, event groups)
diff_values.shape = (time samples, differential variables, event groups)
```

The result object also provides:
- `time_array`: common time samples;
- `variables` and `diff_variables`: exported symbolic variables;
- `uid2idx_vars` and `uid2idx_diff`: UID-to-column mappings;
- `devices_vars_info`: variables grouped by owning device;
- `emt_events_group_names`: scenario labels;
- `has_event_group_results`: availability mask per scenario;
- `well_initialized` and `converged`: status per scenario;
- `get_vars_data(var_list, group_idx)`: selected trajectories for one scenario.

Always check `has_event_group_results[group_idx]` before slicing `results.values[:, :, group_idx]`.

## Complete Python API Example

This script constructs a compact two-bus three-phase EMT case with an empty base-case `EmtEventsGroup`:

```python
import numpy as np

import VeraGridEngine.api as vg
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Simulations.EMT.emt_driver import EmtSimulationDriver
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_results import EmtResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Templates.Emt.load_RLC_emt_template import get_shunt_r_emt_template
from VeraGridEngine.Templates.Emt.pi_line_emt_template import get_pi_line_emt_template
from VeraGridEngine.Templates.Emt.thevenin_equivalent_emt_generator_template import (
    get_generator_thevenin_rl_emt_template_with_ref,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_emt_model
from VeraGridEngine.enumerations import DynamicIntegrationMethod, EmtInitializationMethod, EmtSolverTypes

grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0, fbase=50.0)

bus0: Bus = Bus(name="Bus0", Vnom=10.0, is_slack=True)
bus1: Bus = Bus(name="Bus1", Vnom=10.0)
grid.add_bus(bus0)
grid.add_bus(bus1)

line: Line = Line(
    name="Line 0-1",
    bus_from=bus0,
    bus_to=bus1,
    r=0.02,
    x=0.08,
    b=0.0,
    rate=100.0,
)
grid.add_line(line)

generator: Generator = Generator(
    name="Gen1",
    P=1.0,
    vset=1.0,
    Snom=100.0,
    r1=0.001,
    x1=1.7,
)
grid.add_generator(bus=bus0, api_obj=generator)

load: Load = Load(name="Load1", P=1.0, Q=0.0)
grid.add_load(bus=bus1, api_obj=load)

generator_model: Block = get_generator_thevenin_rl_emt_template_with_ref(grid.var_factory).block
line_model: Block = get_pi_line_emt_template(
    vf=grid.var_factory,
    phN=False,
    phA=True,
    phB=True,
    phC=True,
).block
load_model: Block = get_shunt_r_emt_template(
    vf=grid.var_factory,
    phA=True,
    phB=True,
    phC=True,
).block

set_emt_model(device=generator, model=generator_model, var_factory=grid.var_factory)
set_emt_model(device=line, model=line_model, var_factory=grid.var_factory)
set_emt_model(device=load, model=load_model, var_factory=grid.var_factory)

load.emt_model.set_parameter_in_model(
    var_name="R_A_Shunt_R_3ph",
    new_value=200.0,
)

base_case: vg.EmtEventsGroup = vg.EmtEventsGroup(name="Base case")
grid.add_emt_events_group(base_case)

power_flow_options: PowerFlowOptions = PowerFlowOptions(
    solver_type=vg.SolverType.NR,
    verbose=0,
)
power_flow_results: PowerFlowResults = vg.power_flow(grid, options=power_flow_options)

emt_options: EmtOptions = EmtOptions(
    time_step=1e-6,
    simulation_time=0.02,
    tolerance=1e-6,
    solver_type=EmtSolverTypes.StructuralAD,
    integration_method=DynamicIntegrationMethod.DaeTrapezoidal,
    initialization_method=EmtInitializationMethod.Auto,
    verbose=0,
)

driver: EmtSimulationDriver = EmtSimulationDriver(
    grid=grid,
    options=emt_options,
    pf_results=power_flow_results,
)
driver.run()

results: EmtResults | None = driver.results
if results is not None:
    group_index: int = 0
    if results.has_event_group_results[group_index]:
        scenario_values: np.ndarray = results.values[:, :, group_index]
        scenario_derivatives: np.ndarray = results.diff_values[:, :, group_index]
        print(results.converged[group_index])
        print(results.well_initialized[group_index])
        print(scenario_values.shape)
        print(scenario_derivatives.shape)
    else:
        print("The base-case scenario did not produce results.")
else:
    print("The EMT driver did not create a result object.")
```

To add disturbances programmatically, create `EmtEvent` objects inside an `EmtEventsGroup` instead of changing the model's stored base parameters.

## Practical checks

- Validate the static operating point before initializing EMT.
- Save model-editor changes before opening Events or Plots.
- Create at least one event group, including for an undisturbed base-case check.
- Check `well_initialized`, `converged`, and `has_event_group_results` per group.
- Reduce the time step when assessing numerical sensitivity.
- For periodic-orbit stability, see [EMT Small-Signal stability: Floquet analysis](small_signal_stability_emt.md).
