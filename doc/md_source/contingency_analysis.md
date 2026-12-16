from trunk.ai.ai_iterable_example import grid_

# 💥 Contingency analysis

## Settings

Open **Settings** and select the corresponding page:

**Contingencies**

![Contingencies settings](figures/settings/vg-setting-contingencies.png)



VeraGrid has contingency simulations, and it features a quite flexible way of defining contingencies.
First you define a contingency group, and then define individual events that are assigned to that contingency group.
The simulation then tries all the contingency groups and apply the events registered in each group.



- Contingency method or engine:
  - "Power flow": Base flows are obtained with a power flow according to `pf_options`. 
    Each contingency is obtained by runnig a power flow also according to `pf_options` 
    and to the more sophisticated contingency definition.
  
  - "Linear": Base flows are taken from `options.Pf` or if not provided, computed linearly. 
     The continegencies are computed linearly, according to the more sophisticated contingency definition.
    
  - "PTDF Scan": Brute contingency scan, this is the fastest 
  and may not adhere to the sophisticated contingency definition. 
  No SRAP or particular condition is performed.

---

## 0. Zero-to-Hero Guide: Contingency Analysis in VeraGrid

This guide takes you from the physical principles of $N-1$ / $N-k$ security assessment to configuring, running, and interpreting snapshot and time-series contingency studies in VeraGrid.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition: Why $N-1$ / $N-k$ Security Matters
A power grid that operates within thermal and voltage limits in its intact base case ($N-0$) can still suffer severe overloads, voltage violations, or loss of synchronism when an element unexpectedly trips. Because transmission lines, transformers, and generators experience forced outages, system operators enforce the **$N-1$ security criterion** (and selected **$N-k$** simultaneous outages): after any credible contingency event, the post-disturbance network must remain solvable and within acceptable thermal and voltage limits—either immediately or with approved remedial actions (such as SRAP).

#### Level 2 — Mathematical Formulation (AC vs. Linearized Sensitivity)
For each contingency group $c \in \mathcal{C}$ with outaged branch set $\mathcal{K}_c$, VeraGrid evaluates the post-contingency steady state under one of two mathematical paradigms:

1. **Full AC Power Flow Formulation**: Disconnects all elements in group $c$ to form the post-contingency admittance matrix $Y_{\text{bus}}^{(c)}$ and solves the nonlinear power balance equations:

$$
P_i^{(c)} - V_i^{(c)} \sum_{j} V_j^{(c)} \left( G_{ij}^{(c)} \cos \theta_{ij}^{(c)} + B_{ij}^{(c)} \sin \theta_{ij}^{(c)} \right) = 0, \qquad Q_i^{(c)} - V_i^{(c)} \sum_{j} V_j^{(c)} \left( G_{ij}^{(c)} \sin \theta_{ij}^{(c)} + B_{ij}^{(c)} \cos \theta_{ij}^{(c)} \right) = 0
$$

2. **Linearized Sensitivity Formulation (PTDF / LODF)**: Approximates post-contingency active power flows around the base case $P^{(0)}$ without re-factorizing the AC equations. For a single-branch outage $k$, the **Line Outage Distribution Factor ($\text{LODF}$)** maps the pre-outage flow $P_k^{(0)}$ onto every monitored branch $\ell$:

$$
P_{\ell}^{(k)} = P_{\ell}^{(0)} + \text{LODF}_{\ell, k} \, P_k^{(0)}, \qquad \text{LODF}_{\ell, k} = \frac{\text{PTDF}_{\ell, k}}{1 - \text{PTDF}_{k, k}}
$$

For simultaneous $N-k$ branch outages ($\mathcal{K}_c$), `LinearMultiContingencies` generalizes this scalar relation into a multi-outage linear compensation system using the base flows and PTDF submatrix of $\mathcal{K}_c$.

#### Level 3 — VeraGrid Implementation & Solver Options
VeraGrid decouples **contingency definition** from **numerical evaluation**:
- **Contingency Grouping**: Individual `Contingency` objects (referencing a grid device such as a branch) are attached to a `ContingencyGroup`. Every `Contingency` inside the same `ContingencyGroup` is outaged *simultaneously* during that contingency evaluation.
- **Three Engines (`ContingencyMethod`)**:
  - `ContingencyMethod.PowerFlow`: Solves the base case and each contingency group with `pf_options` (`PowerFlowOptions`, e.g., `SolverType.NR`). Captures reactive power, voltage magnitudes, and nonlinear losses.
  - `ContingencyMethod.Linear`: Computes base flows linearly (or from `options.Pf` if provided) and evaluates outages linearly, supporting `LinearMultiContingencies` for accurate $N-k$ multi-branch outages and SRAP logic.
  - `ContingencyMethod.PTDFScan`: Fast brute-force PTDF scan across contingencies; skips SRAP and sophisticated multi-contingency conditions.
- **Drivers & Results**: `ContingencyAnalysisDriver` runs snapshot studies and populates `ContingencyAnalysisResults` (`voltage`, `Sbus`, `Sf`, `loading`, `srap_used_power`, `report`). `gce.contingencies_ts(...)` runs time-series studies and returns aggregate statistics (`max_flows`, `max_loading`, `sum_overload`, `mean_overload`, `std_dev_overload`, `srap_used_power`, `report`) in `ContingencyAnalysisTimeSeriesResults`, avoiding terabyte-scale 3D result cubes on large grids.
- **Base-Flow & Remedial-Action Handling**: Under `ContingencyMethod.Linear`, base flows are taken from `options.Pf` if supplied or computed linearly otherwise; both `PowerFlow` and `Linear` support SRAP remedial actions (`srap_used_power`), whereas `PTDFScan` skips SRAP.

#### Level 4 — Interpretation & Common Pitfalls
- **Group vs. Individual Events**: Putting multiple `Contingency` objects into a single `ContingencyGroup` simulates a simultaneous $N-k$ outage, whereas $N-1$ screening requires one `ContingencyGroup` per outaged element.
- **Non-Convergent AC Contingencies**: An islanded bus or voltage collapse under `ContingencyMethod.PowerFlow` may fail to converge; cross-check with `ContingencyMethod.Linear` to distinguish topological islanding from AC voltage instability.
- **Time-Series Deadband**: Setting `contingency_deadband` in `gce.contingencies_ts(...)` filters minor numerical overloads around 100% loading so reports focus on material violations.

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Required Inputs Checklist
1. **Valid Base Grid (`MultiCircuit`)**: A connected network with branch thermal ratings and a solvable base-case power flow.
2. **Contingency Definitions**: One or more `ContingencyGroup` objects registered via `grid.add_contingency_group(...)`, each populated with `Contingency(device=..., name=..., group=...)` via `grid.add_contingency(...)`.
3. **Power Flow Options (for AC mode)**: A `PowerFlowOptions` instance (e.g., `SolverType.NR`) when using `ContingencyMethod.PowerFlow`.

#### Step 2 — Path A: GUI Workflow
1. **Define Contingencies**: Create `ContingencyGroup` entries and assign the `Contingency` events (single-branch $N-1$ or multi-element $N-k$ groups) in your grid model.
2. **Configure Contingency Settings**: Open the Contingency settings panel (shown above) and select the **Contingency method** (`"Power flow"`, `"Linear"`, or `"PTDF Scan"`) along with `pf_options`.
3. **Run & Inspect**: Execute the Contingency Analysis simulation and inspect `loading`, `Sf`, `voltage`, `srap_used_power`, and the `ContingencyResultsReport` (`report`).

#### Step 3 — Path B: Python API Snippet
```python
import VeraGridEngine as gce

# 1. Load grid and register N-1 contingency groups
grid = gce.open_file("Grids_and_profiles/grids/IEEE 5 Bus.xlsx")
for i, br in enumerate(grid.get_branches()):
    group = gce.ContingencyGroup(name=f"contingency {i + 1}")
    grid.add_contingency_group(group)
    grid.add_contingency(gce.Contingency(device=br, name=br.name, group=group))

# 2. Configure options and linear multi-contingency helper
pf_options = gce.PowerFlowOptions(solver_type=gce.SolverType.NR)
contingency_groups = grid.get_contingency_groups()
options_ = gce.ContingencyAnalysisOptions(
    contingency_method=gce.ContingencyMethod.PowerFlow,
    contingency_groups=contingency_groups,
    pf_options=pf_options,
)
linear_multi = gce.LinearMultiContingencies(
    grid=grid, contingency_groups_used=contingency_groups
)

# 3. Run snapshot ContingencyAnalysisDriver
simulation = gce.ContingencyAnalysisDriver(
    grid=grid, options=options_, linear_multiple_contingencies=linear_multi
)
simulation.run()

# 4. Extract post-contingency branch flows and time-series statistics
df_flows = simulation.results.mdl(gce.ResultTypes.BranchActivePowerFrom).to_df()
print(df_flows)

ts_results = gce.contingencies_ts(
    circuit=grid,
    detailed_massive_report=False,
    contingency_deadband=0.0,
    contingency_method=gce.ContingencyMethod.PowerFlow,
)
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Likely Cause | Recommended Action |
| :--- | :--- | :--- |
| **`Sf` is `0.0` on one branch per row** | Expected behavior for that branch's own $N-1$ outage | Verify `con_names` alignment with `branch_names`. |
| **`max_loading > 1.0` in `ContingencyAnalysisTimeSeriesResults`** | Thermal violation under at least one contingency/step | Inspect `sum_overload`, `mean_overload`, and `report` to rank critical corridors. |
| **Zero `srap_used_power` in `PTDFScan`** | `ContingencyMethod.PTDFScan` does not execute SRAP | Switch to `ContingencyMethod.Linear` or `ContingencyMethod.PowerFlow`. |
| **Slow runtime on large time series** | Solving full AC PF for every contingency $\times$ time step | Screen with `ContingencyMethod.Linear` or `PTDFScan`, then validate critical steps with `PowerFlow`. |

---

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `ContingencyAnalysisResults` registered properties

The snapshot contingency analysis result stores the post-contingency network quantities and report object.

| Property | Type | Description |
|----------|------|-------------|
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `con_names` | `StrVec` | Names aligned with contingency-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `voltage` | `CxMat` | Complex bus voltage solution. |
| `Sbus` | `CxMat` | Complex bus power injection. |
| `Sf` | `CxMat` | Complex branch power flow at the from side. |
| `loading` | `CxMat` | Branch loading result. |
| `srap_used_power` | `Mat` | SRAP remedial action power used in the contingency study. |
| `report` | `ContingencyResultsReport` | Detailed report object produced by the study. |

### `ContingencyAnalysisTimeSeriesResults` registered properties

The time-series contingency analysis result stores aggregate contingency limits and overload statistics per time step.

| Property | Type | Description |
|----------|------|-------------|
| `branch_names` | `StrVec` | Names aligned with branch-indexed result arrays. |
| `bus_names` | `StrVec` | Names aligned with bus-indexed result arrays. |
| `bus_types` | `IntVec` | Bus type code used by the solved numerical model. |
| `con_names` | `StrVec` | Names aligned with contingency-indexed result arrays. |
| `S` | `Mat` | Complex bus power result matrix. |
| `max_flows` | `Mat` | Maximum branch flow observed across contingencies. |
| `max_loading` | `Mat` | Maximum branch loading observed across contingencies. |
| `sum_overload` | `Mat` | Sum of overload values across contingencies. |
| `mean_overload` | `Mat` | Mean overload value across contingencies. |
| `std_dev_overload` | `Mat` | Standard deviation of overload values across contingencies. |
| `srap_used_power` | `Mat` | SRAP remedial action power used in the contingency study. |
| `report` | `ContingencyResultsReport` | Detailed report object produced by the study. |
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

### Snapshot contingency analysis

```python
import os
import VeraGridEngine as gce

folder = os.path.join('Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'IEEE 5 Bus.xlsx')

grid = gce.open_file(fname)

branches = grid.get_branches()

# manually generate the contingencies
for i, br in enumerate(branches):
  # add a contingency group
  group = gce.ContingencyGroup(name="contingency {}".format(i + 1))
  grid.add_contingency_group(group)

  # add the branch contingency to the groups, only groups are failed at once
  con = gce.Contingency(device=br, name=br.name, group=group)
  grid.add_contingency(con)

# add a special contingency
group = gce.ContingencyGroup(name="Special contingency")
grid.add_contingency_group(group)
grid.add_contingency(gce.Contingency(device=branches[3], name=branches[3].name, group=group))
grid.add_contingency(gce.Contingency(device=branches[5], name=branches[5].name, group=group))

pf_options = gce.PowerFlowOptions(solver_type=gce.SolverType.NR)

# declare the contingency options
options_ = gce.ContingencyAnalysisOptions(
    
  # Contingency method to use
  contingency_method=gce.ContingencyMethod.PowerFlow,

  # optional, you can send here any contingency groups
  contingency_groups=grid.get_contingency_groups(),
  
  # if no power flow options are provided
  # a linear power flow is used
  pf_options=pf_options
)

# Get all the defined contingency groups from the circuit
contingency_groups = grid.get_contingency_groups()

# Pass the list of contingency groups as required (optional)
linear_multiple_contingencies = gce.LinearMultiContingencies(grid=grid,
                                                             contingency_groups_used=contingency_groups)

simulation = gce.ContingencyAnalysisDriver(grid=grid,
                                           options=options_,
                                           linear_multiple_contingencies=linear_multiple_contingencies)

simulation.run()

# print results
df = simulation.results.mdl(gce.ResultTypes.BranchActivePowerFrom).to_df()
print("Contingency flows:\n", df)

```

Output:

```text
Contingency flows:
                       Branch 0-1  Branch 0-3  Branch 0-4  Branch 1-2  Branch 2-3  Branch 3-4
# contingency 1          0.000000  322.256814 -112.256814 -300.000000 -277.616985 -350.438026
# contingency 2        314.174885    0.000000 -104.174887   11.387545   34.758624 -358.359122
# contingency 3        180.382705   29.617295    0.000000 -120.547317  -97.293581 -460.040537
# contingency 4        303.046401  157.540574 -250.586975    0.000000   23.490000 -214.130663
# contingency 5        278.818887  170.710914 -239.529801  -23.378976    0.000000 -225.076976
# contingency 6        323.104522  352.002620 -465.107139   20.157096   43.521763    0.000000
# Special contingency  303.046401  372.060738 -465.107139    0.000000   23.490000    0.000000
```

This simulation can also be done for time series.

### Contingency analysis time series

To perform the contingency analysis of a time series, it's easier to directly usi the API:

```python
import os
import VeraGridEngine as gce

folder = os.path.join('Grids_and_profiles', 'grids')
fname = os.path.join(folder, 'IEEE39_1W.veragrid')
main_circuit = gce.open_file(fname)

results = gce.contingencies_ts(circuit=main_circuit,
                               detailed_massive_report=False,
                               contingency_deadband=0.0,
                               contingency_method=gce.ContingencyMethod.PowerFlow)
```

Note that the grid must have the declared contingencies saved already.
Also note that the results are statistics, and you will not get a cube because 
for large grids that demands terabytes of RAM memory.
