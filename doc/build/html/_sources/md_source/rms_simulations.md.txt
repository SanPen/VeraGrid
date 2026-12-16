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

| GUI control | Meaning |
|---|---|
| Time step | Interval between integration samples |
| Simulation time | End time of the study |
| Tolerance | Numerical convergence tolerance, entered as an exponent in the GUI |
| Integration method | Time-integration method used by the RMS driver (e.g., `DAE_BackEuler`) |
| Initialization method | `Explicit` or `PseudoTransient` |
| Problem type | `PowerBalance` or `PowerBalanceVectorized` |

The API uses `RmsOptions` and additionally permits script-level controls such as stored initialization values (`use_init_values`), iteration limits (`max_iter`), verbosity, and FMI configuration. As a starting point, RMS studies commonly use a millisecond-scale time step (`1e-3 s`); repeat sensitive cases with a smaller step to verify numerical convergence.

For event-free power-balance DAE startup, API callers may opt in with `RmsOptions(exclude_ac_deenergised_buses=True)` when supplying a converged AC snapshot that uses zero voltage to mark de-energised buses. The reduced problem omits the injection models on those buses and reports the count and all their names in one warning. It cannot accept RMS events; rebuild with the option disabled before adding or selecting events. The default is `False`, and CurrentBalance and Multilinear do not use this option.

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
    use_init_values=False,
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
