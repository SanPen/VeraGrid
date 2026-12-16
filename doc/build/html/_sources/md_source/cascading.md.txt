# 🎢 Cascading

## Settings

Open **Settings** and select the corresponding page:

**Cascading**

![Cascading settings](figures/settings/vg-setting-cascading.png)


The cascading study in VeraGrid simulates progressive branch outages after an initial disturbance. Its purpose is to
study how an overloaded network can deteriorate step by step, potentially splitting into islands and causing a broader
blackout than the original triggering event.

At each cascade step, VeraGrid runs a network simulation, identifies the branches to remove, updates the topology, and
repeats the process until the stopping criterion is reached.

---

## 0. Zero-to-Hero Guide: Cascading Outage Simulation in VeraGrid

This guide explains the physics and algorithmic progression of sequential branch outages and shows how to run full or step-by-step cascading studies in VeraGrid.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition: Why Sequential Outages Cause Blackouts
A static $N-1$ contingency check only inspects the immediate post-disturbance state after a single outage. In stressed networks, tripping one heavily loaded line redistributes its power onto parallel corridors; if those corridors then exceed their thermal ratings and trip sequentially, a localized fault can escalate into widespread topological fragmentation, islanding, and a system blackout.

#### Level 2 — Sequential Propagation & Stopping Criterion
Starting from an initial network topology (optionally perturbed by an explicit triggering outage set $\mathcal{E}_0 = \text{triggering\_idx}$), each cascade step $t = 0, 1, \dots$ solves the network, identifies the next set of branches $\mathcal{E}_t$ to disconnect, updates the graph topology, and repeats. Let $N_{\text{islands}}(t)$ denote the number of connected electrical islands at step $t$. The cascade terminates when topological fragmentation reaches the configured bound or a bus-count safety limit $T_{\max}$ is hit:

$$
N_{\text{islands}}(t) \ge N_{\text{islands}}(0) + \text{max\_additional\_islands} \qquad \text{or} \qquad t \ge T_{\max}(N_{\text{buses}})
$$

At each step, branch selection follows one of two explicit removal policies:
- **Step-by-step mode (`perform_step_run()`)**: Removes `triggering_idx` on the first step (if provided); on subsequent steps removes all branches with `loading > 1.0`, or falls back to the single most-loaded branch if none exceeds `1.0`.
- **Full cascade mode (`run()`)**: When stochastic overload probabilities are available, removes branches exceeding the configured overload-probability threshold; if none passes, falls back to removing the single branch with the most critical loading condition so near-critical cascades still progress.

#### Level 3 — VeraGrid Implementation & Solver Options
`CascadingDriver` (in `VeraGridEngine.Simulations.Reliability.blackout_driver`) implements branch-only cascading propagation with two `CascadeType` modes:
- `CascadeType.PowerFlow`: Evaluates each step deterministically using `PowerFlowOptions`.
- `CascadeType.LatinHypercube`: Evaluates each step using `n_lhs_samples_` Latin Hypercube stochastic power flow samples to compute branch overload probabilities.
- **Execution Patterns**:
  - `run()`: Executes the full automated cascade loop until `max_additional_islands` or the bus-count safety limit is reached.
  - `perform_step_run()`: Executes a single cascade step, enabling interactive inspection after each outage event.
- **Results (`CascadingResults`)**: Stores one event per step in `results.events` (each containing the removed branch indices, step simulation results, and applied removal criterion), plus `results.get_failed_idx()` (flat array of all removed branch indices) and `results.get_table()` (step-by-step summary table).

#### Level 4 — Interpretation & Common Pitfalls
- **Short vs. Long Cascades**: A cascade terminating in 1–2 steps indicates the disturbance stays localized; many steps or rapid island formation indicates high topological sensitivity.
- **Fallback-Driven Progression**: Because `run()` falls back to removing the most critically loaded branch when no branch exceeds the threshold, a cascade will continue advancing even in near-critical regimes—check the criterion column in `results.get_table()` to distinguish genuine overloads from fallback steps.
- **Scope**: The driver removes **branches** only and does not model generator trips, protection relays, or post-fault restoration.

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Required Inputs Checklist
1. **Solvable Base Network (`MultiCircuit`)**: A connected grid with branch thermal ratings so loadings can be evaluated at each step.
2. **Triggering Outages (`triggering_idx`)**: Optional list of branch indices to trip on the first step; if omitted, the cascade starts from the current network state.
3. **Fragmentation Bound (`max_additional_islands`)**: Integer controlling how many new islands must form before `run()` stops.

#### Step 2 — Path A: Interactive Step-by-Step Workflow
1. **Initialize the Driver**: Instantiate `CascadingDriver` with `CascadeType.PowerFlow`, `PowerFlowOptions()`, and your `triggering_idx` list.
2. **Advance One Step**: Call `drv.perform_step_run()` to trip `triggering_idx` (step 1) or all branches with `loading > 1.0` (subsequent steps, with most-loaded fallback).
3. **Inspect & Repeat**: Print `drv.results.get_table()` and inspect the per-step simulation results in `drv.results.events[-1]` before calling `drv.perform_step_run()` again.

#### Step 3 — Path B: Python API Snippet (Full Automated & Stochastic Runs)
```python
import VeraGridEngine as vg
from VeraGridEngine.enumerations import CascadeType
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingDriver

# 1. Load grid
grid = vg.open_file("my_grid.veragrid")

# 2. Deterministic full cascade from an initiating branch outage
drv = CascadingDriver(
    grid=grid,
    options=PowerFlowOptions(),
    triggering_idx=[0],
    max_additional_islands=1,
    cascade_type_=CascadeType.PowerFlow,
)
drv.run()

# 3. Inspect cascade summary table and removed branches
print(drv.results.get_table())
print("Failed branch indices:", drv.results.get_failed_idx())
print("Number of cascade steps:", len(drv.results.events))

# 4. Stochastic Latin Hypercube cascade (no fixed trigger required)
drv_lhs = CascadingDriver(
    grid=grid,
    options=PowerFlowOptions(),
    cascade_type_=CascadeType.LatinHypercube,
    n_lhs_samples_=1000,
)
drv_lhs.run()
print(drv_lhs.results.get_table())
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Likely Cause | Recommended Action |
| :--- | :--- | :--- |
| **Immediate stop after 1–2 steps** | Initiating outage immediately splits an island or leaves remaining grid secure | Check `max_additional_islands` and inspect `results.events[-1]` loadings. |
| **Removals marked as fallback criterion** | No branch crossed `loading > 1.0` or the overload probability threshold | Review underlying power flow loadings in `results.events` to see near-critical lines. |
| **Rapid island growth** | Radial or weakly meshed corridors | Reinforce parallel paths or test alternative `triggering_idx` scenarios. |
| **Noisy stochastic cascade** | Too few Latin Hypercube samples | Increase `n_lhs_samples_` (e.g., `1000` or higher). |

---

## What The Study Evaluates

A cascading simulation is not a long-term reliability Monte Carlo study. It is a sequential contingency propagation
study:

- an initial outage or set of outages is applied, or the cascade starts from the current network state
- the network is solved
- overloaded branches are selected for removal
- the topology is updated and the network is solved again
- the process continues until the system has split enough or the step limit is reached

This is useful when you want to understand whether a local disturbance stays local or propagates through the network.

## How The Cascade Advances

The current implementation removes **branches** during the cascade.

Two main execution styles are available:

- **PowerFlow**:
  the cascade is driven by a standard power flow result at each step
- **LatinHypercube**:
  the cascade is driven by stochastic loading information from the Latin Hypercube stochastic power flow

The driver supports two related execution patterns:

- **Full cascade run** with `run()`:
  repeatedly solves and removes branches until the stopping criterion is met
- **Step-by-step cascade** with `perform_step_run()`:
  executes a single cascade step, useful for interactive workflows

## Branch Removal Logic

The branch removal policy depends on the path used by the driver:

### Step-By-Step Mode

When `perform_step_run()` is used:

- on the first step, the explicitly provided `triggering_idx` is removed if given
- otherwise, branches with loading above `1.0` are removed
- if no branch exceeds `1.0`, the most loaded branch is removed

### Full Cascade Mode

When `run()` is used:

- if the selected cascade mode provides overload probabilities, branches with overload probability above the configured
  threshold are removed
- if no branch passes that threshold, the algorithm falls back to removing one branch based on the most critical
  loading condition

This means the study is designed to force cascade progression even when the system is close to criticality but no
branch crosses the main probabilistic criterion.

## Stopping Criterion

The full cascade run stops when the network has split into enough islands or the step counter reaches the internal
limit derived from:

- the initial number of islands
- `max_additional_islands`
- the number of buses, used as a safety bound

In practice, `max_additional_islands` controls how much topological fragmentation is allowed before the cascade is
considered complete.

## Result Object

The cascading study returns a `CascadingResults` object. It stores one event per cascade step.

Each event contains:

- the indices of the removed branches
- the simulation results used at that step
- the removal criterion that was applied

The result object provides a few practical helpers:

- `results.events`:
  raw list of cascade events
- `results.get_failed_idx()`:
  flat array with the indices of all removed branches
- `results.get_table()`:
  summary table with the cascade step, number of failed elements, and criterion used

## Interpretation Notes

- A short cascade with only one or two steps usually means the initial disturbance remains contained.
- A long cascade with many removals indicates strong topological or loading sensitivity.
- If the cascade rapidly creates islands, the system is structurally vulnerable to fragmentation.
- If most removals happen because of fallback criteria rather than strong overload probability, the case is near
  critical but not necessarily dominated by one obvious branch overload.

The outputs should be interpreted together with the underlying power flow or stochastic power flow results at each step.

## API

Using the driver directly:

```python
import VeraGridEngine as vg
from VeraGridEngine.enumerations import CascadeType
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingDriver

grid = vg.open_file("my_grid.veragrid")

drv = CascadingDriver(
    grid=grid,
    options=PowerFlowOptions(),
    triggering_idx=[0],
    max_additional_islands=1,
    cascade_type_=CascadeType.PowerFlow,
)
drv.run()

results = drv.results

print(results.get_table())
print("Failed branch indices:", results.get_failed_idx())
print("Number of cascade steps:", len(results.events))
```

Using the Latin Hypercube mode:

```python
import VeraGridEngine as vg
from VeraGridEngine.enumerations import CascadeType
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingDriver

grid = vg.open_file("my_grid.veragrid")

drv = CascadingDriver(
    grid=grid,
    options=PowerFlowOptions(),
    cascade_type_=CascadeType.LatinHypercube,
    n_lhs_samples_=1000,
)
drv.run()

print(drv.results.get_table())
```

Running the cascade step by step:

```python
import VeraGridEngine as vg
from VeraGridEngine.enumerations import CascadeType
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingDriver

grid = vg.open_file("my_grid.veragrid")

drv = CascadingDriver(
    grid=grid,
    options=PowerFlowOptions(),
    triggering_idx=[0, 1],
    cascade_type_=CascadeType.PowerFlow,
)

drv.perform_step_run()
print(drv.results.get_table())

drv.perform_step_run()
print(drv.results.get_table())
```

The main constructor arguments are:

- `grid`: the `MultiCircuit` network model
- `options`: power flow options
- `triggering_idx`: optional list of branch indices to remove on the first step
- `max_additional_islands`: maximum additional islands tolerated before stopping
- `cascade_type_`: `CascadeType.PowerFlow` or `CascadeType.LatinHypercube`
- `n_lhs_samples_`: number of Latin Hypercube samples when using the stochastic mode

## Practical Guidance

- Start with a deterministic `CascadeType.PowerFlow` study when debugging a specific disturbance.
- Use `triggering_idx` when you already know the initiating branch outage you want to study.
- Use the Latin Hypercube mode when you want a cascade driven by stochastic loading conditions rather than a single
  operating point.
- Check the per-step power flow results inside `results.events` if you need to understand why a particular branch was
  selected for removal.
- Keep in mind that the current implementation removes branches only; this is a cascading branch outage study, not a
  full protection-and-restoration simulation.
