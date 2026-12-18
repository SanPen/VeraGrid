# ⏱️ RMS simulations

## Settings

Open **Settings** and select the corresponding page:

**RMS Dynamics**

![RMS Dynamics settings](figures/settings/vg-setting-rms-dynamics.png)


Root-mean-square (RMS) simulation is VeraGrid's phasor-domain workflow for electromechanical and controller time scales. It captures the system response without resolving the instantaneous waveform of every electrical cycle.

---

## 0. Zero-to-Hero Guide: RMS Simulations

This section takes you from phasor-domain dynamic intuition to configuring, initializing, and running an RMS simulation in VeraGrid.

### 0.1 Conceptual & Physical Foundations

#### Level 1 — Why RMS Simulation?
Static power flow captures only a single steady-state snapshot. To study how generator rotor angles, system frequency, and voltage/frequency controllers respond to load changes, faults, or switching over seconds, you must integrate the system's dynamics over time. **RMS simulation** models the network using fundamental-frequency phasors, which allows millisecond-scale time steps (`1e-3 s`) and makes system-wide stability studies fast.

#### Level 2 — DAE Formulation & Initialization
VeraGrid assembles device models and the network into a coupled differential-algebraic equation (DAE) system:

$$
\dot{x} = f(x, y, u), \qquad 0 = g(x, y, u)
$$

where $x$ are dynamic states (rotor angle, speed, exciter/governor states), $y$ are algebraic network variables (bus voltages, power balances), and $u$ are inputs/events. Before integrating from $t = 0$, VeraGrid initializes all states and algebraic variables from a solved steady-state **power flow** so that $\dot{x}(0) = 0$ and $g(x(0), y(0), u(0)) = 0$ (using `RmsInitializationMethod.Explicit` or `PseudoTransient`).

#### Level 3 — Common Pitfalls & Best Practices
- **Always validate the static power flow first**: RMS initialization depends directly on the solved operating point.
- **Apply editor changes before creating events**: `RMS Events` and `RMS Plots` read the last *saved* device models.
- **Include an empty `RmsEventsGroup` for base-case checks**: Confirm flat-start stability ($\dot{x} \approx 0$) before adding disturbances.
- **Check `well_initialized`, `converged`, and `has_event_group_results` per group**: Never plot or interpret a slice without verifying all three flags.

---

## When to use RMS

RMS is appropriate for:

- rotor-angle and transient-stability studies;
- system frequency and power-imbalance response;
- AVR, governor, PSS, and converter outer-loop dynamics;
- set-point, load, fault, and switching scenarios whose waveform detail is not essential;
- system-wide studies where computational efficiency matters.

Use [EMT simulation](emt_simulations.md) when instantaneous phase waveforms, switching detail, or fast inner-control interactions are required. The shared DAE and initialization concepts are described in [Dynamic simulation theory](dynamic_theory.md), and cross-software validation is collected in [Dynamic simulation benchmarks](dynamic_benchmarks.md).

## RMS workflow & GUI settings

1. Build or import the static network.
2. Run and inspect a power flow.
3. Assign saved RMS models to the participating devices.
4. Create at least one RMS event group (`RmsEventsGroup`); an empty group represents the base case.
5. Add optional step or ramp events (`RmsEvent`).
6. Prepare persistent plot groups in **RMS Plots** if required.
7. Configure the RMS settings and run the simulation.
8. Check initialization, convergence, and trajectories for every scenario.

### RMS settings

The **RMS Dynamics** page shows the main settings on the left. The **Advanced settings** button opens a second column with the solver controls. Every GUI value maps to one `RmsOptions` field, and the GUI defaults are the `RmsOptions` defaults, so a GUI run and a script run with default options solve the same problem.

#### Main settings

| GUI setting | `RmsOptions` field | Default | Meaning |
|---|---|---|---|
| Integration | `integration_method` | implicit euler (`DaeBackEuler`) | Time-integration method. See the method guide below. |
| Initialization | `initialization_method` | explicit (`Explicit`) | How the dynamic state is built from the power flow before $t = 0$. See the initialization guide below. |
| Problem | `problem_type` | standard (`PowerBalance`) | Formulation of the DAE. `vectorized` (`PowerBalanceVectorized`) solves the same equations but evaluates identical models together, which is faster on grids with many identical devices. It does not locate logic events, and a failed device pseudo-transient initialization stops the run instead of keeping the declared values. |
| Tolerance | `tolerance` | `1e-6` | Absolute Newton residual tolerance of each step and of the consistent initialization. Entered as an exponent: `6` means `1e-6`. |
| Simulation time | `simulation_time` | `5 s` | Total simulated time. |
| Time step | `time_step` | `0.001 s` | Fixed step of the fixed-step methods. For the adaptive BDF methods, it is the output interval and the largest internal step. |

**Integration method guide**

| Method | Step | Use it when |
|---|---|---|
| implicit euler | Fixed | Default. First order and strongly damping (L-stable): numerical oscillations after faults and switching die out. The most robust choice, at the cost of some numerical damping of real oscillations. |
| trapezoid | Fixed | Second order without numerical damping (A-stable). Better for accurate oscillation amplitudes and damping ratios, but it can show non-physical ringing after discontinuities. |
| midpoint | Fixed | Second order and non-damping, like trapezoid, with the equations evaluated at the middle of the step. Use it as a cross-check of trapezoid results. |
| adaptive bdf1-2 | Adaptive | Variable step with orders 1 and 2. Fewer steps in quiet periods. It uses only the BDF absolute and relative tolerances of the **Adaptive BDF** section; the other BDF settings do not apply to it. |
| adaptive bdf1-5 | Adaptive | Variable step and variable order up to 5. The most efficient method for long, smooth studies. All the **Adaptive BDF** settings apply. |

The adaptive methods require the standard or vectorized problem. Procedural logic events (relays, latches, timers) are located inside the step only by the fixed-step methods with the standard problem (see **Locate logic events**).

**Initialization method guide**

| Method | What it does | Use it when |
|---|---|---|
| explicit | Each device solves its own initialization equations from the power-flow voltages. No global consistency check follows. | Default. Every model has complete initialization equations. Fastest. |
| pseudo-transient | Each device is relaxed to equilibrium with a pseudo-transient continuation. A whole-system consistency solve then follows, with the bus voltages fixed at the power-flow values. | Models lack initialization equations, or the explicit start leaves residuals that make the first steps jump. |
| consistent newton | Explicit device initialization, then a damped Newton solve of the whole system so all algebraic equations hold at $t = 0$. | The explicit start is close but not exactly consistent. |
| auto | Explicit per device when the model is fully seeded, pseudo-transient otherwise; then consistent Newton, a reduced pseudo-transient retry, and finally a whole-system pseudo-transient. The run stops if none converges. | Mixed or unknown models. The safest choice; slower than explicit. |

#### Advanced settings

All advanced defaults are suitable for normal studies. Change them only to diagnose or to tune a difficult case.

**Newton**

| GUI setting | `RmsOptions` field | Default | Meaning |
|---|---|---|---|
| Max. iterations | `max_iter` | `1000` | Newton corrections allowed in each step, and in the consistent initialization. The adaptive BDF1-2 method caps it at 30. |
| Limit Newton correction | `limit_newton_correction` | On | Scales each Newton correction so no entry exceeds 1 p.u. It keeps faulted networks from jumping to the zero-voltage solution, but large legitimate moves take one iteration per p.u. Fixed-step methods only. Turn it off if a step exhausts **Max. iterations** with a small time step. |
| Sparse solver | `sparse_solver` | `CLU_Numba` | Sparse LU factorization of the Newton system. `CLU_Numba` and `SuperLU` are always available; `KLU`, `CLU` and `Pardiso` need their native libraries. An unavailable choice is reported and SuperLU is used. |

**Initialization**

| GUI setting | `RmsOptions` field | Default | Meaning |
|---|---|---|---|
| Fix power-flow bus voltages | `init_fix_pf_bus_voltages` | Off | Keeps the bus voltages at the power-flow values during the whole-system consistency solve. Applies to consistent newton and auto (pseudo-transient always fixes them; explicit has no such solve). Use it when the solve drifts away from the power-flow operating point. |

**Events**

| GUI setting | `RmsOptions` field | Default | Meaning |
|---|---|---|---|
| Locate logic events | `locate_logic_events` | On | Places a step boundary where a threshold read by procedural logic changes inside a step, so the logic acts right after the crossing instead of at the next step. Fixed-step methods with the standard problem only. |
| Logic event time tolerance | `logic_event_time_tolerance` | `1e-6 s` | Time between a located crossing and its step boundary. |
| Exclude de-energised AC buses | `exclude_ac_deenergised_buses` | Off | For an event-free power-balance start from an AC snapshot that marks de-energised buses with zero voltage, omits the injections on those buses and lists them in one warning. The reduced problem cannot take RMS events. |

**Adaptive BDF**

Enabled only when an adaptive BDF method is selected. adaptive bdf1-2 uses only the two tolerances; adaptive bdf1-5 uses every setting.

| GUI setting | `RmsOptions` field | Default | Meaning |
|---|---|---|---|
| Absolute tolerance | `bdf_absolute_tolerance` | `1e-6` | Absolute scale of the local step-error estimate. |
| Relative tolerance | `bdf_relative_tolerance` | `1e-3` | Relative scale of the local step-error estimate. Tighten it (for example to `1e-5`) for accurate damping studies. |
| Max. step | `bdf_max_step` | `0.01 s` | Largest internal step. The effective limit is the smaller of this and **Time step**. |
| Initial step | `bdf_initial_step` | `0` | First internal step. `0` selects it automatically. |
| Min. step | `bdf_min_step` | `0` | Smallest permitted internal step. `0` means no lower limit. It cannot exceed **Max. step**. |
| Max. order | `bdf_max_order` | `5` | Highest BDF order. Lower it to 2 for stiff cases with frequent discontinuities. |
| Max. steps | `bdf_max_steps` | `100000` | Total accepted-step limit of the run. |
| Max. consecutive failures | `bdf_max_failures` | `10` | Consecutive error-test or Newton failures before the run stops. |
| Exclude algebraic variables from the error | `bdf_suppress_algebraic` | Off | Leaves algebraic variables out of the step-error norm. The algebraic equations are still solved. Useful when algebraic jumps force needlessly small steps. |
| Linear solver | `bdf_linear_solver` | `sparse` | `sparse` uses the **Sparse solver** setting, `dense` uses dense LU for small systems, `gmres` uses an iterative solver. |

**FMI**

Used only when the grid contains FMU models in Model Exchange mode; otherwise these settings have no effect.

| GUI setting | `RmsOptions` field | Default | Meaning |
|---|---|---|---|
| Event time tolerance | `fmi_state_event_time_tolerance` | `1e-9 s` | Time accuracy of FMU state-event location. |
| Max. event iterations | `fmi_state_event_max_iterations` | `32` | Bisections allowed to locate one state event. |
| Newton absolute tolerance | `fmi_me_newton_absolute_tolerance` | `1e-8` | Absolute scale of the FMU Newton residual. |
| Newton relative tolerance | `fmi_me_newton_relative_tolerance` | `1e-8` | Relative scale of the FMU Newton residual. |
| Newton max. iterations | `fmi_me_newton_max_iterations` | `20` | Newton updates per FMU step. |
| Max. continuous states | `fmi_me_max_continuous_states` | `128` | Largest FMU state dimension accepted. |
| Max. evaluations per step | `fmi_me_max_runtime_evaluations_per_step` | `100000` | FMU runtime-call budget of one step. |

`verbose`, `use_block_string_cache` and `block_string_cache_path` are available only through `RmsOptions`. As a starting point, RMS studies use a millisecond-scale time step (`1e-3 s`); repeat sensitive cases with a smaller step to check that the result has converged numerically.

## Events

An `RmsEventsGroup` is one complete scenario. An `RmsEvent` changes one eligible model parameter using either a step or a ramp. Multiple groups can reuse the same grid and dynamic models while representing different disturbances. Create and edit scenarios in the **RMS Events** page of the [dynamic workspace](dynamic_editor.md).

---

## Guided GUI Tutorial: Building & Simulating a Two-Bus RMS Model

This hands-on tutorial builds a 2-bus system (one generator, one line, one load) in the VeraGrid GUI, assigns RMS device models, configures step and ramp load-change events, runs the RMS driver, and inspects the dynamic response.

### System model & per-unit bases

![Two-bus RMS model](figures/dynamics/static_grid_gen_load.png)

| Quantity | Value | Comment |
|---|---:|---|
| System base power, `Sbase` | 100 MVA | Common base for the exercise |
| Nominal frequency, `f` | 50 Hz | Used for `omega_base = 2*pi*f` |
| AC nominal voltage | 10 kV | Buses 0 and 1 |

(rms-device-parameters)=
### Device & simulation parameters

#### Grid, bus, and simulation settings

| Object | Parameter | Value |
|---|---|---:|
| Grid | `Sbase` | 100 MVA |
| Grid | `freq` | 50 Hz |
| Bus 0 | `is_dc` / `is_slack` / `Vnom` | `False` / `True` / 10 kV |
| Bus 1 | `is_dc` / `is_slack` / `Vnom` | `False` / `False` / 10 kV |

(rms-simulation-settings)=
| Simulation Setting | Value |
|---|---:|
| Integration | `DAE_BackEuler` |
| Initialization | `Explicit` |
| Tolerance | `1e-4` |
| Simulation time | `1 s` |
| Time step | `1e-3 s` |

#### Static device parameters

| Device | Parameter | Value |
|---|---|---:|
| Generator 1 | `Vset` / `Snom` / `freq` | 1.0 p.u. / 900 MVA / 50 Hz |
| Generator 1 | `r1` / `x1` | 0.3 / 0.86 |
| Load 1 | `P` / `Q` | 9.999999 MVA / 0.999999 MVA |
| Line 1 | `R` / `X` / `B` / `rate` | 0.029585 p.u. / 0.071005 p.u. / 0.03 p.u. / 900 MVA |

(rms-dynamic-model-assignment)=
#### Dynamic device parameters

The **Line** and **Load** use their standard RMS templates with no parameter changes. **Generator 1** uses the **complete generator RMS template** with the following parameters:

| Component | Parameter | Value |
|---|---|---:|
| Exciter | `AEz` / `BEz` / `Se_threshold` | 0.02 / 1.50 / 1.0 |
| Exciter | `EfeMaxPu` / `EfeMinPu` / `TolLi` | 15.0 / -5.0 / 0.05 |
| Exciter | `VaMaxPu` / `VaMinPu` / `VeMinPu` / `VfeMaxPu` | 2.5 / -2.0 / -2.0 / 5 |
| Exciter | `AEx` / `BEx` / `ToLLi` / `VeMinPu_submodel` / `VfeMaxPu_submodel` | 0.02 / 0.01 / 0.05 / -5.1 / 5 |
| Stabilizer | `Ks` / `VPssMaxPu` / `VPssMinPu` / `SNom` | 20 / 1 / -1 / 1 |
| GenQec | `fn` / `ws` / `M` / `D` | 50 / 314.159 / 3.5 / 10 |
| GenQec | `Rs` / `Ra` / `Xl` | 0.003 / 0.003 / 0.15 |
| GenQec | `Xd` / `Xq` / `Xd_prime` / `Xq_prime` / `Xd_2prime` / `Xq_2prime` | 1.8 / 1.7 / 0.3 / 0.55 / 0.25 / 0.35 |
| GenQec | `Td0_prime` / `Tq0_prime` / `Td0_2prime` / `Tq0_2prime` | 8 / 0.4 / 0.03 / 0.05 |
| GenQec | `A` / `B` *(leave `Xd_prime_minus_Xl`, `Xq_prime_minus_Xl`, `Xdaux*`, `Xqaux*` default)* | 5 / 1 |
| Governor | `Kp` / `Ki` / `p0` / `P0` / `omega_ref` *(leave `Pm_ref` default)* | -0.01 / -0.01 / 1 / 0.01 / 1 |
| Governor | `K` / `Pmax` / `Pmin` / `Uc` / `Uo` / `T_aux` | 10 / 12 / -1 / -0.5 / 0.5 / 0 |

(rms-events-section)=
#### RMS events

| Event | Device | Time interval | Parameter | New value | Transition |
|---|---|---:|---|---:|---|
| Decrease load | Load | 0.1 s | `Pl0` | -0.06 | Step |
| Increase load | Load | 0.2–0.3 s | `Pl0` | -0.1 | Ramp |

### Step 1 — Static model construction & power-flow check

1. Drag two buses from the left **Library** bar onto the canvas.
2. Right-click each bus to add injections (`Generator 1` on Bus 0, `Load 1` on Bus 1).

![Add injection menu](figures/dynamics/add_devices_static.png)

3. Drag a line connecting Bus 0 and Bus 1, and enter all static parameters from {ref}`rms-device-parameters`.
4. Click **Power Flow** on the top toolbar to validate the static operating point before opening the dynamic workspace:

![RMS example power flow](figures/dynamics/powerflow.png)

### Step 2 — Dynamic model construction

Assign RMS models either by selecting an existing `rms_template` in the device properties (via the RMS template database), or by opening the **RMS Editor** tab in the dynamic workspace:

![RMS editor with initial connection blocks](figures/dynamics/rms_editor_initial_blocks.png)

1. Keep the initial grid-connection blocks (the device's network contract) and drag the required machine, exciter, governor, stabilizer, line, or load blocks from the library onto the canvas.
2. Open **Block Properties** to inspect **General options** (ports, variables, parameters, operating-point bindings), **DAE model** (states, algebraic/derivative variables, equations, initialization expressions), and **Runtime logic**.
3. Enter the parameters in {ref}`rms-dynamic-model-assignment`, connect all ports, validate the graph, and save the editor tab so its working copy is applied to the circuit.

![Completed RMS generator model](figures/dynamics/rms_generator_model.png)

### Step 3 — Events & plot preparation

1. Open **RMS Events** in the dynamic workspace. Create an `RmsEventsGroup` named `load_change`.
2. Expand `Load 1` in the left parameter tree, drag `Pl0` into `load_change`, and add the `0.1 s` step (`-0.06`) and `0.2–0.3 s` ramp (`-0.1`) from {ref}`rms-events-section`. (Optionally keep an empty event group as a base-case reference.)
3. Open **RMS Plots**, create a time-series plot group, and drag the generator, bus, and load variables you want to compare into it.

### Step 4 — Simulation & inspecting GUI results

1. Verify the settings in {ref}`rms-simulation-settings` and launch the RMS dynamic simulation. Review the simulation log if initialization or convergence fails.
2. Open **Results → RMS Dynamic** and select the `load_change` scenario:
   - Double-click any variable in the device/variable tree to plot it against time.
   - Open your persistent **RMS Plots** time-series group to compare multiple signals, or create an **X-Y group** to plot one signal against another.
   - Select any row to inspect its numerical samples in the table.
3. Verify that `load_change` initialized and converged, and confirm the load response shifts at `0.1 s` and evolves across `0.2–0.3 s`.

---

## Results from the API

`RmsResults.values` is a 3D array with shape `(number of time samples, number of exported variables, number of event groups)`:

- `time_array`: common time samples;
- `variables`: exported symbolic variables in column order;
- `uid2idx`: variable UID to `values` column mapping;
- `devices_vars_info`: variables grouped by owning device;
- `rms_events_group_names`: scenario labels;
- `has_event_group_results`: availability mask per scenario;
- `well_initialized` and `converged`: status per scenario;
- `get_vars_data(var_list, group_idx)`: selected variable trajectories for one scenario.

Always check `has_event_group_results[group_idx]` before slicing `results.values[:, :, group_idx]`.

## Complete Python API Example

This script constructs the same two-bus RMS case with an empty base-case `RmsEventsGroup`:

```python
import numpy as np

import VeraGridEngine.api as vg
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.rms_results import RmsResults
from VeraGridEngine.Templates.Rms.genqec_exc_gov_sat_template_v2 import get_complete_generator_template_rms
from VeraGridEngine.Templates.Rms.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Templates.Rms.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import DynamicIntegrationMethod, RmsInitializationMethod

grid: vg.MultiCircuit = vg.MultiCircuit(Sbase=100.0, fbase=50.0)

bus0: Bus = Bus(name="Bus0", Vnom=10.0, is_slack=True)
bus1: Bus = Bus(name="Bus1", Vnom=10.0)
grid.add_bus(bus0)
grid.add_bus(bus1)

bus: Bus
for bus in grid.buses:
    initialize_bus_rms(bus=bus, vf=grid.var_factory)

line: vg.Line = vg.Line(
    name="Line 0-1",
    bus_from=bus0,
    bus_to=bus1,
    r=0.029585,
    x=0.071005,
    b=0.03,
    rate=900.0,
)
grid.add_line(line)

load: Load = Load(name="Load1", P=9.999999, Q=0.999999)
grid.add_load(bus=bus1, api_obj=load)

generator: Generator = Generator(
    name="Gen0",
    P=10.0,
    vset=1.0,
    Snom=900.0,
    x1=0.86138701,
    r1=0.3,
    freq=50.0,
)
grid.add_generator(bus=bus0, api_obj=generator)

generator_model: Block = get_complete_generator_template_rms(grid.var_factory).block
line_model: Block = get_line_rms_template(grid.var_factory).block
load_model: Block = get_load_rms_template(grid.var_factory).block

set_rms_model(device=generator, model=generator_model, var_factory=grid.var_factory)
set_rms_model(device=line, model=line_model, var_factory=grid.var_factory)
set_rms_model(device=load, model=load_model, var_factory=grid.var_factory)

base_case: vg.RmsEventsGroup = vg.RmsEventsGroup(name="Base case")
grid.add_rms_events_group(base_case)

power_flow_options: PowerFlowOptions = PowerFlowOptions(
    solver_type=vg.SolverType.NR,
    verbose=0,
)
power_flow_results: PowerFlowResults = vg.power_flow(grid, options=power_flow_options)

rms_options: RmsOptions = RmsOptions(
    time_step=0.001,
    simulation_time=1.0,
    tolerance=1e-6,
    integration_method=DynamicIntegrationMethod.DaeBackEuler,
    initialization_method=RmsInitializationMethod.Explicit,
    max_iter=1000,
    verbose=0,
)

driver: RmsSimulationDriver = RmsSimulationDriver(
    grid=grid,
    options=rms_options,
    pf_results=power_flow_results,
)
driver.run()

results: RmsResults | None = driver.results
if results is not None:
    group_index: int = 0
    if results.has_event_group_results[group_index]:
        scenario_values: np.ndarray = results.values[:, :, group_index]
        print(results.converged[group_index])
        print(results.well_initialized[group_index])
        print(scenario_values.shape)
    else:
        print("The base-case scenario did not produce results.")
else:
    print("The RMS driver did not create a result object.")
```

To add disturbances programmatically, create `RmsEvent` objects inside an `RmsEventsGroup` rather than modifying the model's stored base parameters.

## Practical checks

- Validate the power flow before initializing the RMS model.
- Save model-editor changes before opening Events or Plots.
- Create at least one event group, including for an undisturbed base-case check.
- Check `well_initialized`, `converged`, and `has_event_group_results` per group.
- Reduce the time step when assessing numerical sensitivity.
- For modal analysis around an RMS operating point or trajectory point, see [Small-Signal stability](small_signal_stability_rms.md).
