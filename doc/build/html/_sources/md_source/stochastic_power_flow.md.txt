# 🎲 Stochastic power flow

## Settings

Open **Settings** and select the corresponding page:

**Stochastic PF**

![Stochastic PF settings](figures/settings/vg-setting-stochastic-pf.png)


The stochastic power flow in VeraGrid evaluates the network under many sampled operating points instead of solving only
one deterministic case. Its purpose is to estimate how uncertainty in injections propagates to voltages, branch flows,
loading, and losses.

Rather than asking "what happens for one dispatch and one load level?", this study asks "what is the distribution of
results over many plausible operating points?".

---

## 0. Zero-to-Hero Guide: Stochastic Power Flow

This guide takes you from deterministic snapshot analysis to probabilistic risk screening using VeraGrid's time-series-driven Monte Carlo and Latin Hypercube power-flow engine.

### 0.1 Academic & Physical Foundations

#### Level 1 — Intuition & Why Deterministic Snapshots Miss Tail Risk
A deterministic power flow answers *"what are the bus voltages and branch loadings at one specific operating point?"*. In modern grids dominated by variable renewable generation and fluctuating demand, however, a single snapshot cannot reveal whether rare combinations of high load and low (or high) renewable injection push a line past its thermal rating or a bus outside its voltage band. **Stochastic power flow** propagates input uncertainty through the nonlinear AC network equations to recover the **full probability distributions**—mean, standard deviation, and Cumulative Distribution Functions (CDFs)—of voltages, flows, loadings, and losses.

#### Level 2 — Core Mathematical Formulation (Empirical CDFs & AC Propagation)
Let $\mathbf{S}_{\text{fixed}} \in \mathbb{C}^{n_{\text{fixed}}}$ denote uncertain non-dispatchable injections and $\mathbf{S}_{\text{disp}} \in \mathbb{C}^{n_{\text{disp}}}$ denote dispatchable injections. From historical or profile-based time-series data, VeraGrid constructs an empirical Cumulative Distribution Function (CDF) $F_i(\cdot)$ for each uncertain injection $i$. For each sample $k \in \{1, \dots, N\}$:

1. **Inverse-Transform Sampling**: Draw $u_i^{(k)} \in (0, 1)$ and invert the empirical CDF:

$$
S_{\text{fixed}, i}^{(k)} = F_i^{-1}\!\left(u_i^{(k)}\right)
$$

   In **Monte Carlo**, $u_i^{(k)} \sim \mathcal{U}(0,1)$ independently; in **Latin Hypercube**, $(0,1)$ is partitioned into $N$ equiprobable strata and each stratum is sampled once per dimension without replacement, reducing variance for a fixed sample budget $N$.

2. **Dispatchable Reconstruction & Balancing**: A regression model trained on the time series reconstructs $\mathbf{S}_{\text{disp}}^{(k)}$ from $\mathbf{S}_{\text{fixed}}^{(k)}$, and scales dispatchable injections so total generation and demand remain balanced.

3. **Nonlinear AC Solve**: Each balanced operating point $\mathbf{S}^{(k)}$ is solved via the AC power-flow equations:

$$
\mathbf{g}\!\left(\mathbf{V}^{(k)}, \mathbf{S}^{(k)}\right) = \mathbf{0}, \qquad k = 1, \dots, N
$$

4. **Statistical Convergence**: As samples accumulate, VeraGrid tracks running means $\mu_N$, standard deviations $\sigma_N$, and the Monte Carlo error indicator against `mc_tol` ($\sigma_N / \sqrt{N}$ scaling under pure Monte Carlo).

#### Level 3 — VeraGrid Algorithm & Solver Mechanics
`StochasticPowerFlowDriver` orchestrates the workflow in three stages:
- **Distribution & Regression Setup**: Builds empirical CDFs for fixed injections and fits the dispatchable-injection regression model directly from `grid.time_profile`—ensuring sampled points respect historical operating correlations rather than arbitrary uncorrelated noise.
- **Batched Deterministic Solves**: Executes deterministic `PowerFlowOptions` solves in chunks of `batch_size` up to `sampling_points` using `StochasticPowerFlowType.MonteCarlo` or `StochasticPowerFlowType.LatinHypercube`, terminating early if the error indicator drops below `mc_tol`.
- **Result Compilation**: Stores raw sample matrices (`S_points`, `V_points`, `Sbr_points`, `loading_points`, `losses_points`), aggregate averages (`voltage`, `sbranch`, `loading`, `losses`), convergence traces (`v_avg_conv`, `v_std_conv`, `l_avg_conv`, `l_std_conv`, `s_avg_conv`, `s_std_conv`, `loss_avg_conv`, `loss_std_conv`), and distribution tables accessible via `StochasticPowerFlowResults.mdl(ResultTypes.*)`:
  - **Voltages & Injections**: `BusVoltageAverage`, `BusVoltageStd`, `BusVoltageCDF`, `BusPowerCDF`
  - **Branch Flows, Loading & Losses**: `BranchPowerAverage`, `BranchPowerStd`, `BranchPowerCDF`, `BranchLoadingAverage`, `BranchLoadingStd`, `BranchLoadingCDF`, `BranchLossesAverage`, `BranchLossesStd`, `BranchLossesCDF`
- **Risk Screening & Surrogate Helpers**: `get_index_loading_cdf(max_val=1.0)` identifies branches exceeding a loading threshold and returns their indices and exceedance probabilities (also reused by cascading simulation), while `query_voltage(power_array)` estimates voltages for a new injection vector using a regression model trained on the sampled points.

#### Level 4 — Interpretation & Common Pitfalls
- **Averages Hide Tail Overloads**: A branch with 45% average loading can still have a 10% probability of exceeding 100% loading if its `BranchLoadingCDF` has a heavy upper tail. Always inspect CDFs and `get_index_loading_cdf(max_val=1.0)`.
- **Garbage-In, Garbage-Out Profiles**: Because empirical CDFs and dispatchable regressions are learned from `grid.time_profile`, short or unrepresentative time series will understate true variance.
- **Convergence Stagnation**: If `v_avg_conv` or `l_avg_conv` still oscillates at the end of `error_series`, increase `sampling_points` or switch to `LatinHypercube` for faster variance reduction.

### 0.2 Step-by-Step Practical Guide

#### Step 1 — Checklist of Required Grid Elements
Before launching a stochastic power flow, verify your `MultiCircuit` has:
1. **Representative Time Series (`grid.time_profile`)**: Multi-step load and generation profiles covering the seasonal/diurnal operating patterns you want to sample.
2. **Valid Base Case**: Confirm a deterministic power flow (`PowerFlowOptions`) converges cleanly on the base grid before running hundreds or thousands of sampled solves.
3. **Thermal & Voltage Ratings**: Branch `rate` values and bus voltage limits defined so `loading_points` and `BranchLoadingCDF` reflect physical limits.

#### Step 2 — Path A: Running via the VeraGrid GUI
1. **Load Your Grid**: Open a `.veragrid` model that contains populated time-series profiles (`grid.time_profile`).
2. **Verify Deterministic Base Case**: Run a standard power flow first to confirm the base network converges cleanly.
3. **Configure Stochastic Settings**: Open the **Stochastic Power Flow** settings panel (**Settings → Stochastic PF**):
   - Choose the **Sampling Mode**: **Monte Carlo** (pure random sampling) or **Latin Hypercube** (stratified coverage for smaller sample budgets).
   - Set `sampling_points` (maximum number of sampled operating points, e.g., `1000` for Latin Hypercube screening or `5000+` for tail-risk Monte Carlo).
   - Set `batch_size` (batch size for the simulation workflow, e.g., `100`) and `mc_tol` (convergence target for the Monte Carlo error indicator, e.g., `1e-3`).
   - Verify the underlying deterministic `PowerFlowOptions` settings.
4. **Run the Study**: Launch the **Stochastic Power Flow** study.
5. **Inspect Results**: Examine `BusVoltageAverage`, `BusVoltageStd`, `BusVoltageCDF`, `BranchLoadingAverage`, `BranchLoadingStd`, `BranchLoadingCDF`, and `BranchLossesCDF` in the Results panel, along with convergence traces (`v_avg_conv`, `l_avg_conv`).

#### Step 3 — Path B: End-to-End Python API Workflow
```python
import VeraGridEngine as vg
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Stochastic.stochastic_power_flow_driver import (
    StochasticPowerFlowDriver,
    StochasticPowerFlowType,
)
from VeraGridEngine.enumerations import ResultTypes

# 1. Load a MultiCircuit with time-series profiles
grid = vg.open_file("my_grid.veragrid")

# 2. Configure and run Latin Hypercube stochastic power flow
drv = StochasticPowerFlowDriver(
    grid=grid,
    options=PowerFlowOptions(),
    mc_tol=1e-3,
    batch_size=100,
    sampling_points=1000,
    simulation_type=StochasticPowerFlowType.LatinHypercube,
)
drv.run()

# 3. Screen overloaded branches probabilistically and inspect CDFs
results = drv.results
print("Computed samples:", results.points_number)
idx, val, prob, loading = results.get_index_loading_cdf(max_val=1.0)
print("Candidate overloaded branch indices:", idx)
print("Exceedance probabilities:", prob)

cdf_table = results.mdl(ResultTypes.BranchLoadingCDF)
voltage_std_table = results.mdl(ResultTypes.BusVoltageStd)
```

#### Step 4 — Result Interpretation & Diagnostics
| Observation | Meaning | Action |
| :--- | :--- | :--- |
| **Low `loading` mean, high `BranchLoadingCDF` tail** | Rare operating combinations cause thermal overloads | Use `get_index_loading_cdf(max_val=1.0)` to rank at-risk branches |
| **High `BusVoltageStd` at specific buses** | Local voltage is highly sensitive to renewable/load swings | Inspect `BusVoltageCDF` and reinforce reactive support |
| **`error_series` does not reach `mc_tol`** | Sample budget `sampling_points` exhausted before tolerance met | Increase `sampling_points` or use `StochasticPowerFlowType.LatinHypercube` |
| **Need fast voltage surrogate for new injections** | Regression model already trained on sampled points | Call `results.query_voltage(power_array)` for rapid screening |

#### Key Parameters Reference
| Parameter | Role | Practical Guidance |
| :--- | :--- | :--- |
| `simulation_type` | `StochasticPowerFlowType.MonteCarlo` or `LatinHypercube` | Use `LatinHypercube` for even coverage with fewer samples; `MonteCarlo` for pure random sampling |
| `sampling_points` | Maximum number of sampled operating points | Increase when estimating tail probabilities or overload risk |
| `batch_size` | Batch size for the simulation workflow | Balances memory/progress reporting granularity |
| `mc_tol` | Convergence target for the Monte Carlo error indicator | Tighten for higher statistical precision |
| `options` | `PowerFlowOptions` used per sampled operating point | Validate convergence on a deterministic power flow first |

---

## What The Study Evaluates

For each sampled operating point, VeraGrid runs a power flow and stores the resulting:

- bus injections
- bus voltages
- branch powers
- branch loadings
- branch losses

After all samples are processed, the study compiles aggregate statistics and distribution views, such as:

- average voltage
- voltage standard deviation
- voltage CDF
- branch loading average
- branch loading standard deviation
- branch loading CDF
- branch losses average and CDF

This makes the study useful for uncertainty analysis, risk screening, and probabilistic operating assessment.

## Where The Uncertainty Comes From

The stochastic input builder uses the grid time-series information:

- fixed injections are sampled from empirical cumulative distributions built from the time-series profiles
- dispatchable injections are reconstructed from the sampled fixed injections through a regression model
- the dispatchable part is then scaled so that sampled demand and generation remain balanced

In practice, this means the stochastic study is not generating arbitrary random injections. It is generating injections
consistent with the historical or profile-based operating patterns already present in the grid model.

## Sampling Modes

VeraGrid currently supports two sampling modes:

- **Monte Carlo**:
  random sampling from the empirical distributions
- **Latin Hypercube**:
  stratified sampling designed to cover the input space more evenly with fewer samples

The corresponding API enum is `StochasticPowerFlowType`:

- `StochasticPowerFlowType.MonteCarlo`
- `StochasticPowerFlowType.LatinHypercube`



In general:

- use **Monte Carlo** when you want a straightforward random simulation
- use **Latin Hypercube** when you want better coverage of the sampled uncertainty space for a fixed sample budget

## Main Parameters

- **`mc_tol`**:
  convergence target for the Monte Carlo error indicator
- **`batch_size`**:
  batch size parameter for the simulation workflow
- **`sampling_points`**:
  maximum number of sampled operating points
- **`simulation_type`**:
  sampling method, either Monte Carlo or Latin Hypercube
- **`options`**:
  the deterministic power flow options used for each sampled operating point

The study stores all sampled points and then compiles summary statistics from them.

## Reported Results

The `StochasticPowerFlowResults` object stores the sampled raw data as well as compiled aggregate outputs.

### Raw Sampled Arrays

- `S_points`: sampled bus power injections
- `V_points`: sampled bus voltages
- `Sbr_points`: sampled branch powers
- `loading_points`: sampled branch loadings
- `losses_points`: sampled branch losses

### Compiled Aggregate Arrays

- `voltage`: average bus voltage magnitude
- `sbranch`: average branch active power
- `loading`: average branch loading
- `losses`: average branch losses

### Convergence Series

The result object also stores the evolution of averages and variances as the number of samples increases:

- `v_avg_conv`, `v_std_conv`
- `s_avg_conv`, `s_std_conv`
- `l_avg_conv`, `l_std_conv`
- `loss_avg_conv`, `loss_std_conv`

These are useful to assess whether the stochastic estimates are stabilizing as more samples are added.

## Distribution Views

The stochastic result model exposes several result tables through `mdl()`:

- `ResultTypes.BusVoltageAverage`
- `ResultTypes.BusVoltageStd`
- `ResultTypes.BusVoltageCDF`
- `ResultTypes.BusPowerCDF`
- `ResultTypes.BranchPowerAverage`
- `ResultTypes.BranchPowerStd`
- `ResultTypes.BranchPowerCDF`
- `ResultTypes.BranchLoadingAverage`
- `ResultTypes.BranchLoadingStd`
- `ResultTypes.BranchLoadingCDF`
- `ResultTypes.BranchLossesAverage`
- `ResultTypes.BranchLossesStd`
- `ResultTypes.BranchLossesCDF`

The CDF results are especially useful when the question is probabilistic, for example:

- what is the probability that a branch exceeds 100% loading?
- how likely is a bus voltage to fall below a threshold?
- how dispersed are branch losses under uncertain operating conditions?

## Additional Helper Methods

The results object includes a few practical helper methods:

- `get_index_loading_cdf(max_val=1.0)`:
  finds branches whose loading distribution exceeds a threshold and returns their indices and associated probabilities
- `query_voltage(power_array)`:
  estimates voltages for a new injection vector using a regression model trained on the sampled points

The first helper is particularly relevant for risk screening and is also reused by the cascading simulation.

## Interpretation Notes

- A low average branch loading does not necessarily mean low risk if the loading CDF has a long upper tail.
- A small voltage standard deviation means the bus voltage is robust to the sampled uncertainty.
- A broad CDF spread usually indicates that the corresponding variable is highly sensitive to uncertain injections.
- The quality of the stochastic study depends strongly on the quality and representativeness of the time-series data.

As with any probabilistic study, the outputs are only as meaningful as the input distributions.

<!-- BEGIN RESULTS REGISTERED PROPERTIES -->

## Registered Result Properties

### `StochasticPowerFlowResults` registered properties

The stochastic power-flow result currently has no registered persisted properties.

This result object currently does not register persisted result properties.
<!-- END RESULTS REGISTERED PROPERTIES -->

## API

Using the driver directly:

```python
import VeraGridEngine as vg
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Stochastic.stochastic_power_flow_driver import (
    StochasticPowerFlowDriver,
    StochasticPowerFlowType,
)

grid = vg.open_file("my_grid.veragrid")

drv = StochasticPowerFlowDriver(
    grid=grid,
    options=PowerFlowOptions(),
    sampling_points=1000,
    simulation_type=StochasticPowerFlowType.LatinHypercube,
)
drv.run()

results = drv.results

print("Average bus voltage magnitudes:", results.voltage)
print("Average branch loading:", results.loading)
print("Average branch losses:", results.losses)
```

Using plain Monte Carlo sampling:

```python
import VeraGridEngine as vg
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.Stochastic.stochastic_power_flow_driver import (
    StochasticPowerFlowDriver,
    StochasticPowerFlowType,
)

grid = vg.open_file("my_grid.veragrid")

drv = StochasticPowerFlowDriver(
    grid=grid,
    options=PowerFlowOptions(),
    mc_tol=1e-3,
    sampling_points=5000,
    simulation_type=StochasticPowerFlowType.MonteCarlo,
)
drv.run()

print("Computed samples:", drv.results.points_number)
print("Error series length:", len(drv.results.error_series))
```

Getting a result table:

```python
from VeraGridEngine.enumerations import ResultTypes

table = results.mdl(ResultTypes.BranchLoadingCDF)
print(table.data)
```

Finding overloaded branches probabilistically:

```python
idx, val, prob, loading = results.get_index_loading_cdf(max_val=1.0)

print("Candidate branch indices:", idx)
print("Overload probabilities:", prob)
```

The main constructor arguments are:

- `grid`: the `MultiCircuit` network model
- `options`: power flow options
- `mc_tol`: Monte Carlo convergence tolerance
- `batch_size`: batch size parameter
- `sampling_points`: maximum number of samples
- `simulation_type`: `StochasticPowerFlowType.MonteCarlo` or `StochasticPowerFlowType.LatinHypercube`

## Practical Guidance

- Use **Latin Hypercube** when you want a compact but well-spread exploration of uncertainty.
- Use a larger `sampling_points` value when estimating tail probabilities or overload risk.
- Check the CDF outputs, not only the averages, when the study is meant for risk assessment.
- Make sure the grid contains representative time-series data, otherwise the sampled operating points will not be
  meaningful.
- Use the deterministic power flow first if you need to debug convergence issues before launching the stochastic study.
