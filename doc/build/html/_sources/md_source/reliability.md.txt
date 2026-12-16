# 🚧 Reliability

## Settings

Open **Settings** and select the corresponding page:

**Reliability**

![Reliability settings](figures/settings/vg-setting-reliability.png)


The reliability study in VeraGrid estimates how often the system enters degraded states and what the operational
consequences are when devices fail and recover over time. It is a Monte Carlo study driven by the reliability
parameters of the network elements, mainly their `mttf` and `mttr`.

At a high level, the study repeatedly samples device availability trajectories over the selected time horizon, applies
those outages to the network, and accumulates reliability indicators from the resulting states.

---

## 0. Zero-to-Hero Guide: Reliability Study in VeraGrid

This guide bridges probabilistic power-system reliability theory and VeraGrid's Monte Carlo reliability driver, metrics, and convergence diagnostics.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition: Why Probabilistic Reliability Assessment Matters
Deterministic $N-1$ checks test whether a grid survives specific individual outages, but they cannot quantify *how often*, *for how long*, or *how severely* customers will lose supply over a planning period. Probabilistic reliability assessment combines stochastic component failure/repair behavior with time-varying demand to estimate expected unserved energy and customer continuity indices.

#### Level 2 — Monte Carlo Reliability & Customer Continuity Indices
Each repairable asset (generator, battery, or branch) is characterized by its Mean Time To Failure ($\text{mttf}$) and Mean Time To Repair ($\text{mttr}$), which govern its sampled availability trajectory across the study horizon. Over $n_{\text{sim}}$ Monte Carlo samples, VeraGrid accumulates adequacy metrics—Loss of Load Expectation ($\text{LOLE}$), Energy Not Supplied ($\text{ENS}$), Loss of Load Frequency ($\text{LOLF}$), $\text{LOLET}$, and $\text{LOLFT}$—together with bus-level customer continuity indices computed from connected load `n_customers`:

$$
\text{SAIDI} = \frac{\text{Total Customer Interruption Hours}}{\text{Total Customers}}, \qquad \text{SAIFI} = \frac{\text{Total Customer Interruptions}}{\text{Total Customers}}, \qquad \text{CAIDI} = \frac{\text{SAIDI}}{\text{SAIFI}}
$$

Note the distinction across the eight reported metrics:
- **Adequacy & grid interruption metrics**: `ENS` (total unserved demand energy), `LOLE` (hours with unmet demand), `LOLF` (interruption events with unmet demand), `LOLET` (total hours with failures, regardless of unmet demand), and `LOLFT` (total failure events, regardless of unmet demand).
- **Customer continuity metrics**: `SAIDI` (average interruption duration per customer), `SAIFI` (average interruption frequency per customer), and `CAIDI` (average duration per customer interruption).

#### Level 3 — VeraGrid Implementation & Solver Options
`ReliabilityStudyDriver` executes `n_sim` Monte Carlo samples under `pf_options` (`PowerFlowOptions`) and one of two `ReliabilityMode` modes:
- `ReliabilityMode.GenerationAdequacy`: Evaluates whether available generation and storage cover the demand profile over time (reporting `LOLE`).
- `ReliabilityMode.GridMetrics`: Evaluates network outages, islanding, `ENS`, interruption counts, and customer continuity indices (`SAIDI`, `SAIFI`, `CAIDI`) using bus totals summed from each connected load's `n_customers`.
- **Results (`ReliabilityResults`)**: Stores sample-by-sample convergence arrays (`LOLE_evolution`, `ENS_evolution`, `LOLF_evolution`, `LOLET_evolution`, `LOLFT_evolution`, `SAIDI_evolution`, `SAIFI_evolution`, `CAIDI_evolution`) and exposes tabular/plotting models via `results.mdl(...)` for `ResultTypes.ReliabilityLOLEResults`, `ReliabilityENSResults`, `ReliabilityLOLFResults`, `ReliabilityLOLETResults`, `ReliabilityLOLFTResults`, `ReliabilitySAIDIResults`, `ReliabilitySAIFIResults`, and `ReliabilityCAIDIResults`.

#### Level 4 — Interpretation & Common Pitfalls
- **Horizon Interpretation**: Metrics apply to the simulated time-series horizon; only interpret them as annual values if the input time series covers a full year.
- **Sample Convergence**: Noisy `*_evolution` curves indicate `n_sim` is too small—increase `n_sim` until the running estimates flatten before comparing planning alternatives.
- **Joint Metric Reading**: High `LOLF` with moderate `LOLE` indicates frequent short interruptions; high `CAIDI` indicates long restoration times per event; identical `ENS` can yield very different `SAIDI`/`SAIFI` depending on `n_customers` distribution across buses.

---

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Required Inputs Checklist
1. **Time-Series Horizon**: A `MultiCircuit` grid with time-series profiles covering the desired study period (e.g., one year for annual indices).
2. **Component Reliability Data**: Realistic `mttf` and `mttr` values populated on generators, batteries, and branches.
3. **Customer Counts**: `n_customers` populated on loads whenever `SAIDI`, `SAIFI`, and `CAIDI` are required.

#### Step 2 — Path A: Study Configuration Workflow
1. **Populate Asset Data**: Verify `mttf`, `mttr`, and load `n_customers` across your `MultiCircuit` model.
2. **Select Mode & Sample Budget**: Choose `ReliabilityMode.GenerationAdequacy` (resource adequacy) or `ReliabilityMode.GridMetrics` (full network + customer indices) and set `n_sim` large enough for convergence.
3. **Run & Verify Convergence**: Execute `ReliabilityStudyDriver` and plot the `*_evolution` series (e.g., via `table.plot()`) to confirm Monte Carlo stabilization.

#### Step 3 — Path B: Python API Snippet
```python
import VeraGridEngine as vg
from matplotlib import pyplot as plt

# 1. Load grid with time series, mttf/mttr, and load n_customers
grid = vg.open_file("my_grid.veragrid")

# 2. Configure and run ReliabilityStudyDriver
drv = vg.ReliabilityStudyDriver(
    grid=grid,
    pf_options=vg.PowerFlowOptions(),
    reliability_mode=vg.ReliabilityMode.GridMetrics,
    n_sim=1000,
)
drv.run()

# 3. Inspect final converged estimates and tabular/plot outputs
results = drv.results
print("LOLE:", results.LOLE_evolution[-1])
print("ENS:", results.ENS_evolution[-1])
print("SAIDI:", results.SAIDI_evolution[-1])
print("SAIFI:", results.SAIFI_evolution[-1])
print("CAIDI:", results.CAIDI_evolution[-1])

table = results.mdl(vg.ResultTypes.ReliabilitySAIDIResults)
print(table.get_data_frame())
table.plot()
plt.show()
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Likely Cause | Recommended Action |
| :--- | :--- | :--- |
| **Oscillating `*_evolution` tail** | Monte Carlo variance still high at current `n_sim` | Increase `n_sim` until the evolution curve stabilizes. |
| **`SAIDI` / `SAIFI` / `CAIDI` are zero** | `n_customers` not populated or running `GenerationAdequacy` | Populate `n_customers` on loads and use `ReliabilityMode.GridMetrics`. |
| **`LOLET > 0` while `LOLE == 0`** | Failures occur, but remaining capacity still serves all load | Expected in well-redundant grids; compare `LOLET` vs. `LOLE` to measure margin. |
| **Unexpectedly low annual `ENS`** | Input time series covers less than 8,760 hours | Verify time-series length before interpreting indices as yearly totals. |

---

## What The Study Evaluates

VeraGrid currently exposes two reliability modes:

- **Generation adequacy**:
  evaluates whether the available generation and storage can cover the demand profile over time.
- **Grid metrics**:
  evaluates the impact of outages on the actual network, including islanding, energy not supplied, interruption counts,
  and customer-based continuity indices.

Both modes use repeated stochastic simulations. The reported results are the evolution of the Monte Carlo estimate as
the number of simulated samples increases.

## Reliability Inputs

The quality of the results depends on the network data:

- **Generators, batteries, and branches** use their reliability parameters, especially `mttf` and `mttr`.
- **Loads** should define `n_customers` if customer-based indices such as SAIDI, SAIFI, and CAIDI are required.
- **Time series** define the study horizon. If the input time series covers one year, the indices can be interpreted as
  yearly values. Otherwise, they represent the selected study period.

For customer-based indices, VeraGrid sums the number of customers per bus from the connected loads and uses those bus
totals when an outage isolates or interrupts part of the network.

## Reported Metrics

### Adequacy-Oriented Metrics

- **LOLE**: Loss of Load Expectation.
  In this study it quantifies how much time the system is unable to fully supply demand.

### Grid Reliability Metrics

- **ENS**: Energy Not Supplied.
  Total demand not served during interruption states.
- **LOLE**: Loss of Load Expectation.
  Number of hours in which demand cannot be fully supplied.
- **LOLF**: Loss of Load Frequency.
  Number of interruption events in which demand cannot be fully supplied.
- **LOLET**:
  Total number of hours with failures, whether or not those failures end up causing unmet demand.
- **LOLFT**:
  Total number of failure events, whether or not those failures end up causing unmet demand.

### Customer Continuity Metrics

- **SAIDI**: System Average Interruption Duration Index.
  Total customer interruption hours divided by the total number of customers.
- **SAIFI**: System Average Interruption Frequency Index.
  Total customer interruptions divided by the total number of customers.
- **CAIDI**: Customer Average Interruption Duration Index.
  Total customer interruption hours divided by the total number of customer interruptions.

In VeraGrid, these customer-based indices are computed from interrupted buses using the total number of customers
connected to each bus through its loads.

## Interpretation Notes

- A high **ENS** means the interruptions are severe in energy terms.
- A high **LOLF** with a moderate **LOLE** usually means many short interruptions.
- A high **SAIDI** means the average customer spends more time interrupted.
- A high **SAIFI** means the average customer experiences more interruptions.
- A high **CAIDI** means each interruption tends to last longer once it occurs.

The indices should always be interpreted together. For example, two systems can have similar ENS but very different
customer impact if one concentrates the interruption on a few buses and the other spreads it across many customers.

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `ReliabilityResults` registered properties

The reliability result stores the evolution of reliability indices during the reliability study.

| Property | Type | Description |
|----------|------|-------------|
| `LOLE_evolution` | `Vec` | Loss of load expectation evolution. |
| `ENS_evolution` | `Vec` | Energy not supplied evolution. |
| `LOLF_evolution` | `Vec` | Loss of load frequency evolution. |
| `LOLET_evolution` | `Vec` | Loss of load expectation duration evolution. |
| `LOLFT_evolution` | `Vec` | Loss of load frequency duration evolution. |
| `SAIDI_evolution` | `Vec` | System average interruption duration index evolution. |
| `SAIFI_evolution` | `Vec` | System average interruption frequency index evolution. |
| `CAIDI_evolution` | `Vec` | Customer average interruption duration index evolution. |
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

Using the driver directly:

```python
import VeraGridEngine as vg

grid = vg.open_file("my_grid.veragrid")

pf_options = vg.PowerFlowOptions()

drv = vg.ReliabilityStudyDriver(
    grid=grid,
    pf_options=pf_options,
    reliability_mode=vg.ReliabilityMode.GridMetrics,
    n_sim=1000,
)
drv.run()

results = drv.results

print("LOLE:", results.LOLE_evolution[-1])
print("ENS:", results.ENS_evolution[-1])
print("LOLF:", results.LOLF_evolution[-1])
print("LOLET:", results.LOLET_evolution[-1])
print("LOLFT:", results.LOLFT_evolution[-1])
print("SAIDI:", results.SAIDI_evolution[-1])
print("SAIFI:", results.SAIFI_evolution[-1])
print("CAIDI:", results.CAIDI_evolution[-1])
```

The main constructor arguments are:

- `grid`: the `MultiCircuit` network model
- `pf_options`: power flow options object
- `reliability_mode`: `ReliabilityMode.GenerationAdequacy` or `ReliabilityMode.GridMetrics`
- `n_sim`: number of Monte Carlo samples

Using the adequacy mode:

```python
import VeraGridEngine as vg
from matplotlib import pyplot as plt

grid = vg.open_file("my_grid.veragrid")

drv = vg.ReliabilityStudyDriver(
    grid=grid,
    pf_options=vg.PowerFlowOptions(),
    reliability_mode=vg.ReliabilityMode.GenerationAdequacy,
    n_sim=1000,
)
drv.run()

results = drv.results
print("LOLE evolution:", results.LOLE_evolution)

# Getting tabular outputs from the result object:

table = results.mdl(vg.ResultTypes.ReliabilitySAIDIResults)
print(table.get_data_frame())

table.plot()
plt.show()
```

Available result types include:

- `ResultTypes.ReliabilityLOLEResults`
- `ResultTypes.ReliabilityENSResults`
- `ResultTypes.ReliabilityLOLFResults`
- `ResultTypes.ReliabilityLOLETResults`
- `ResultTypes.ReliabilityLOLFTResults`
- `ResultTypes.ReliabilitySAIDIResults`
- `ResultTypes.ReliabilitySAIFIResults`
- `ResultTypes.ReliabilityCAIDIResults`

## Practical Guidance

- Use a larger `n_sim` when comparing alternatives or when the indices are noisy.
- Make sure `mttf`, `mttr`, and `n_customers` are populated with realistic values before trusting the results.
- If SAIDI, SAIFI, or CAIDI are important, verify that the customer allocation across loads is correct.
- If the time series does not represent a full year, interpret the metrics as applying to the simulated period, not
  automatically as annual values.
