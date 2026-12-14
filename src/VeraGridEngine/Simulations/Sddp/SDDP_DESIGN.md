# Stochastic Dual Dynamic Programming (SDDP) in VeraGrid

## 1. Motivation: Computing Water Values & Battery Electricity Values in 2026

A core problem in hydrothermal and storage-rich power systems is determining the **opportunity cost** (marginal value) of stored energy:

- **Water Value ($\text{WV}$, $\text{currency}/\text{m}^3$ or $\text{currency}/\text{MWh}$):** How much future thermal generation cost (or load-shedding penalty) is saved on the margin by keeping $1\,\text{m}^3$ of water in a reservoir today rather than turbining it now?
- **Battery Electricity Value ($\text{BV}$, $\text{currency}/\text{MWh}$):** What is the shadow price of $1\,\text{MWh}$ of state-of-charge (SoC) in a battery at time $t$, accounting for both intra-day arbitrage and multi-stage uncertainty in renewable generation, load, and hydro inflows?

### Why SDDP (1991) Remains the Foundation — and What Has Changed

Although **Stochastic Dual Dynamic Programming (SDDP)** was introduced by Pereira & Pinto in 1991, it has not been replaced in industrial power system scheduling (PSR, Powel/Volue, Plexos, SDDP.jl/JuMP, PyPSA/Linopy). Instead, the algorithm has evolved while preserving its defining advantage: **its Benders cuts are the exact analytical subgradients of the LP relaxation**, meaning the Water Values and Battery Values come directly from LP duality without black-box finite differences.

| Method | Strengths | Limitations | Role in VeraGrid |
| :--- | :--- | :--- | :--- |
| **Classical SDDP** *(Pereira & Pinto, 1991)* | Breaks the curse of dimensionality for 10–100+ reservoirs & batteries; exact dual shadow prices. | Assumes stagewise-independent or linear Markov uncertainty and convex stage LPs. | Core multi-stage decomposition engine (`SddpDriver`). |
| **Risk-Averse CVaR SDDP** *(Shapiro 2011; Philpott et al. 2013)* | Time-consistent nested risk measure $(1-\lambda)\mathbb{E}[\cdot] + \lambda\,\text{CVaR}_\alpha[\cdot]$ via closed-form dual probability re-weighting. Keeps stage problems 100% linear. | Slightly more conservative lower bound than risk-neutral expectation. | Built into `compute_cvar_weights(...)` and `SddpOptions` (`risk_measure_lambda`, `cvar_alpha`). |
| **Multi-Scale Intra-Stage Chronology** *(2018–2026)* | Solves hourly/sub-hourly chronological DC-OPF *inside* each SDDP stage while coupling stages via Benders cuts on terminal reservoir and battery states. | Stage LP size grows with stage length. | Built into `SddpDriver` via `time_grouping` and `stage_length`, co-optimizing hourly batteries and multi-stage hydro. |
| **SDDiP (Stochastic Dual Dynamic Integer Programming)** *(Zou, Ahmed & Sun, 2019)* | Handles binary variables (unit commitment, non-convex head-dependent hydro, prohibited zones) via binary state expansion and Lagrangian cuts. | Significantly slower per iteration due to MIP/Lagrangian subproblems. | Planned extension for unit-commitment-coupled storage valuation. |
| **Deep RL / Neural Approximate Dynamic Programming** *(2020–2026)* | Fast forward inference; handles nonlinear non-convex physics directly. | No optimality gap certificate; noisy neural gradients make marginal water/battery bids unstable in electricity markets. | Useful only for heuristic warm-starting of forward trial paths. |

---

## 2. Mathematical Formulation

### 2.1 Multi-Stage Bellman Recursion

The modeled time horizon $\mathcal{T} = \{0, 1, \dots, T-1\}$ is partitioned into $S$ contiguous stages $\mathcal{T}_0, \mathcal{T}_1, \dots, \mathcal{T}_{S-1}$. Let the storage state vector at the end of stage $s$ be:

$$x_s = \begin{bmatrix} e_s \\ v_s \end{bmatrix}, \quad e_s \in \mathbb{R}^{N_{\text{batt}}}\;(\text{MWh}), \quad v_s \in \mathbb{R}^{N_{\text{fluid}}}\;(\text{m}^3)$$

For stage $s \in \{0, \dots, S-1\}$ and stochastic scenario realization $\omega \in \{0, \dots, \Omega-1\}$, the stage subproblem with incoming storage state $x_{s-1} = (e_{s-1}, v_{s-1})$ is:

$$\begin{aligned}
Q_s(e_{s-1}, v_{s-1}, \omega) = \min_{u_s, e_s, v_s, \theta_s} \quad & c_s(\omega)^\top u_s + \gamma \, \theta_s \\
\text{s.t.} \quad & \text{DC-OPF nodal/zonal power balance, branch limits, HVDC/VSC flows } \forall t \in \mathcal{T}_s \\
& \frac{e_{t_0, k}}{S_{\text{base}}} = \frac{e_{s-1, k}}{S_{\text{base}}} + \Delta t_0 \left(\eta_{c,k} p_{t_0, k}^- - \frac{p_{t_0, k}^+}{\eta_{d,k}}\right) \quad : \quad \lambda_{\text{batt}, t_0, k} \\
& v_{t_0, m} = \rho_{t_0, m} v_{s-1, m} + \Delta \tau_0 \left(I_{t_0, m}(\omega) + q_{t_0, m}^{\text{in}} + q_{t_0, m}^{\text{p2x}} - s_{t_0, m} - q_{t_0, m}^{\text{out}}\right) \quad : \quad \lambda_{\text{fluid}, t_0, m} \\
& \text{Chronological storage recurrences for } t \in \mathcal{T}_s \setminus \{t_0\} \\
& \theta_s \ge \alpha_s^{(\ell)} + \sum_{k=1}^{N_{\text{batt}}} \pi_{\text{batt}, s, k}^{(\ell)} \left(\frac{e_{t_{\text{last}}, k}}{S_{\text{base}}}\right) + \sum_{m=1}^{N_{\text{fluid}}} \pi_{\text{fluid}, s, m}^{(\ell)} \, v_{t_{\text{last}}, m}, \quad \forall \ell \in \mathcal{C}_s
\end{aligned}$$

where:
- $t_0 = \min \mathcal{T}_s$ is the first time step of stage $s$, and $t_{\text{last}} = \max \mathcal{T}_s$ is the terminal time step of stage $s$.
- $\gamma \in (0, 1]$ is the per-stage discount factor (`discount_factor`).
- $\theta_s$ is the epigraph variable (`sddp_fcf_theta`) approximating the expected Future Cost Function $\mathcal{Q}_{s+1}(e_{t_{\text{last}}}, v_{t_{\text{last}}})$.
- $\rho_{t_0, m} = (1 - \text{loss\_factor}_m)^{\Delta \tau_0 / 3600}$ is the reservoir retention factor over the first step of the stage.

---

### 2.2 Exact Dual Subgradients & VeraGrid Unit Conventions

In `VeraGridEngine/Simulations/OPF/Formulations/linear_opf_ts.py`:

1. **Battery Energy Balance Duals (`BatteryVars.energy_value`):**
   - Electrical power variables (`gen_vars.p`, `batt_vars.p`, `load_vars.shedding`) and battery energy variables (`batt_vars.e`) in the LP are scaled in per-unit ($\text{MW}/S_{\text{base}}$ and $\text{MWh}/S_{\text{base}}$).
   - Because both the LP objective $f_{\text{obj}}$ and the battery state constraint $e_{t,k}/S_{\text{base}} = e_{t-1,k}/S_{\text{base}} + \dots$ are scaled by $1/S_{\text{base}}$, the $S_{\text{base}}$ factor cancels out in the dual ratio:
     $$\text{BV}_{t,k} = \texttt{batt\_vars.energy\_value[t, k]} = -\lambda_{\text{batt}, t, k} \quad \left[\frac{\text{currency}}{\text{MWh}}\right]$$
   - At the first step $t_0 = 0$ of stage $s$, the incoming state $e_{s-1, k}/S_{\text{base}}$ appears only on the right-hand side of `batt_energy_0_k` with coefficient $+1$. Thus the exact subgradient of the stage LP objective with respect to $e_{s-1, k}/S_{\text{base}}$ is:
     $$\pi_{\text{batt}, s-1, k}(\omega) = \frac{\partial Q_s}{\partial (e_{s-1, k}/S_{\text{base}})} = +\lambda_{\text{batt}, 0, k}(\omega) = -\texttt{batt\_vars.energy\_value[0, k]}$$

2. **Hydro Reservoir Balance Duals (`FluidNodeVars.fluid_value`):**
   - Reservoir volume variables `fluid_node_vars.current_level[t, m]` are formulated in physical $\text{m}^3$ (converted from device `hm3` via $10^6 \times \text{level}_{\text{hm}^3}$ in `circuit_to_data.py`).
   - The public water value stored in `FluidNodeVars.fluid_value` is:
     $$\text{WV}_{t,m} = \texttt{fluid\_node\_vars.fluid\_value[t, m]} = -\lambda_{\text{fluid}, t, m} \quad \left[\frac{\text{LP cost units}}{\text{m}^3}\right]$$
   - At the first step $t_0 = 0$ of stage $s$, the incoming reservoir level $v_{s-1, m}$ appears only on the right-hand side of `nodal_balance_0_m` with coefficient $+\rho_{0, m}$. Therefore, the exact subgradient of the stage LP objective with respect to $v_{s-1, m}$ is:
     $$\pi_{\text{fluid}, s-1, m}(\omega) = \frac{\partial Q_s}{\partial v_{s-1, m}} = +\rho_{0, m}\lambda_{\text{fluid}, 0, m}(\omega) = -\rho_{0, m}\,\texttt{fluid\_node\_vars.fluid\_value[0, m]}$$

3. **Supporting Hyperplane Intercept:**
   Given a forward trial state $(\hat{e}_{s-1}, \hat{v}_{s-1})$ and risk-weighted scenario probabilities $\tilde{p}_\omega$, the expected value and subgradients are:
   $$\bar{Q}_s = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega Q_s(\hat{e}_{s-1}, \hat{v}_{s-1}, \omega), \quad \bar{\pi}_{\text{batt}, s-1} = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega \pi_{\text{batt}, s-1}(\omega), \quad \bar{\pi}_{\text{fluid}, s-1} = \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega \pi_{\text{fluid}, s-1}(\omega)$$
   and the Benders cut intercept $\alpha_{s-1}$ (`SddpCut.lp_intercept`) is:
   $$\alpha_{s-1} = \bar{Q}_s - \sum_{k=1}^{N_{\text{batt}}} \bar{\pi}_{\text{batt}, s-1, k} \left(\frac{\hat{e}_{s-1, k}}{S_{\text{base}}}\right) - \sum_{m=1}^{N_{\text{fluid}}} \bar{\pi}_{\text{fluid}, s-1, m} \, \hat{v}_{s-1, m}$$

---

### 2.3 Risk-Averse Nested $\text{CVaR}_\alpha$ via Dual Probability Re-Weighting

To hedge against extreme dry hydrological years or low-renewable droughts without adding auxiliary variables to the stage LPs, `compute_cvar_weights(...)` uses the dual representation of the coherent risk measure:

$$\mathcal{R}_{\lambda, \alpha}(Z) = (1 - \lambda)\,\mathbb{E}_p[Z] + \lambda\,\text{CVaR}_\alpha(Z) = \max_{q \in \mathcal{U}_{\lambda, \alpha}(p)} \sum_{\omega=0}^{\Omega-1} q_\omega Z_\omega$$

Sorting scenarios in descending order of stage objective cost $Z_{\pi(0)} \ge Z_{\pi(1)} \ge \dots \ge Z_{\pi(\Omega-1)}$, the worst $\alpha$-tail probability mass receives weight $p_\omega / \alpha$ (interpolated at the quantile boundary), and the blended risk-adjusted probability is:

$$\tilde{p}_\omega = (1 - \lambda)\,p_\omega + \lambda\,q_\omega^{\text{CVaR}}, \quad \sum_{\omega=0}^{\Omega-1} \tilde{p}_\omega = 1$$

---

## 3. Architecture in `VeraGridEngine`

```mermaid
flowchart TD
    MC["MultiCircuit\n(grid.scenarios + 2D ProfileFloat)"] --> SD["SddpDriver\n(sddp_driver.py)"]
    OPT["SddpOptions\n(sddp_options.py)"] --> SD
    SD -->|"Stage Partitioning\n(build_stage_slices)"| ST["Contiguous Stage Slices\n(Daily / Weekly / Monthly / stage_length)"]
    ST --> FW["Step 1: Forward Pass\nSample scenario paths & solve stage LPs\nRecord trial states (e_s, v_s)"]
    FW --> BW["Step 2: Backward Pass\nSolve all scenarios at trial states\nCompute CVaR weights & Benders cuts"]
    BW -->|"Append SddpCut"| CUTS["SddpCut Collection\n(sddp_cut.py)"]
    CUTS -->|"add_sddp_fcf_cuts_formulation"| OPF["run_linear_opf_ts\n(linear_opf_ts.py)"]
    BW --> CONV["Step 3: Stage-0 Lower Bound\n& Convergence Check"]
    CONV -->|"Not converged"| FW
    CONV -->|"Converged"| EVAL["Step 4: Policy Evaluation\nPopulate expected & 3D scenario trajectories"]
    EVAL --> RES["SddpResults\n(sddp_results.py)"]
```

### Package Structure (`src/VeraGridEngine/Simulations/Sddp`)

- [sddp_cut.py](file:///Users/santi/Git/eRoots/VeraGrid/src/VeraGridEngine/Simulations/Sddp/sddp_cut.py):
  - `SddpCut`: Stores a single Benders cut hyperplane and exposes `water_values`, `battery_values`, and `evaluate_lp_cost(...)`.
  - `evaluate_fcf_cuts(...)`: Evaluates the pointwise maximum of all Benders cuts at any candidate $(e, v)$ state and returns the active marginal water and battery values.
  - `compute_cvar_weights(...)`: Computes the risk-adjusted scenario probability vector $\tilde{p}$.
- [sddp_options.py](file:///Users/santi/Git/eRoots/VeraGrid/src/VeraGridEngine/Simulations/Sddp/sddp_options.py):
  - `SddpOptions(OptionsTemplate)`: Simulation parameters (`time_grouping`, `stage_length`, `zonal_grouping`, `mip_solver`, `max_iterations`, `n_forward_samples`, `convergence_tol`, `risk_measure_lambda`, `cvar_alpha`, `discount_factor`, `random_seed`).
- [sddp_results.py](file:///Users/santi/Git/eRoots/VeraGrid/src/VeraGridEngine/Simulations/Sddp/sddp_results.py):
  - `SddpResults(OptimalPowerFlowTimeSeriesResults)`: Inherits all chronological OPF time-series arrays (`fluid_node_fluid_value`, `battery_energy_value`, `generator_power`, `battery_power`, `battery_energy`, `fluid_node_current_level`, etc.) and adds:
    - `stage_cuts`: `List[List[SddpCut]]`
    - `lower_bounds` & `upper_bounds`: Convergence trajectories
    - `stage_water_values` & `stage_battery_values`: Stage-boundary marginal storage values
    - `scenario_fluid_level`, `scenario_fluid_value`, `scenario_battery_energy`, `scenario_battery_value`: 3D `(nt, n_device, n_scenarios)` storage values. For multiple scenarios these are sampled conditional means at each stage, and remain zero when no evaluation path visits a scenario at that stage. Expected dispatch and stage values are also sampled path means, using `n_policy_samples` independent trajectories.
    - `evaluate_storage_values(stage_idx, battery_energy_mwh, fluid_level_m3)`
    - `cuts_to_dataframe()`
- [sddp_driver.py](file:///Users/santi/Git/eRoots/VeraGrid/src/VeraGridEngine/Simulations/Sddp/sddp_driver.py):
  - `SddpDriver(TimeSeriesDriverTemplate)`: Orchestrates the Forward Pass, Backward Pass, Stage-0 Lower Bound check, and final multi-scenario policy evaluation.

---

## 4. Usage Example

Below is an example showing multi-scenario stochastic SDDP valuation with `SddpDriver`:

```python
import numpy as np
from VeraGridEngine.api import (
    SddpOptions,
    SddpDriver,
    TimeGrouping,
    ZonalGrouping,
    MIPSolvers,
)

options = SddpOptions(
    time_grouping=TimeGrouping.NoGrouping,
    stage_length=6,
    zonal_grouping=ZonalGrouping.NoGrouping,
    mip_solver=MIPSolvers.HIGHS,
    max_iterations=30,
    n_forward_samples=6,
    convergence_tol=1e-3,
    risk_measure_lambda=0.6,
    cvar_alpha=0.25,
)

driver = SddpDriver(grid=grid, options=options)
driver.run()

# 1. Chronological expected water values and battery values
water_values_ts = driver.results.fluid_node_fluid_value
battery_values_ts = driver.results.battery_energy_value

# 2. Query the learned Future Cost Function at Stage 0 for any state
future_cost, wv_vec, bv_vec = driver.results.evaluate_storage_values(
    stage_idx=0,
    battery_energy_mwh=np.array([30.0]),
    fluid_level_m3=np.array([1.8e6, 5.0e6]),
)

# 3. Export all Benders cuts as a DataFrame
cuts_df = driver.results.cuts_to_dataframe()
```

---

## 5. Visual Benchmarks & Results

### 5.1 Deterministic Benders Convergence & Storage Equivalence vs. Monolithic OPF

![SDDP Convergence and Verification](../../../../doc/md_source/figures/sddp/sddp_convergence_and_verification.png)

### 5.2 Polyhedral Future Cost Function & Risk-Averse ($\text{CVaR}_\alpha$) Marginal Value Curves

![SDDP Future Cost Function and Marginal Values](../../../../doc/md_source/figures/sddp/sddp_fcf_and_marginal_values.png)

### 5.3 Multi-Scenario Stochastic Trajectories (`Dry`, `Normal`, `Wet`)

![SDDP Stochastic Scenarios Fan](../../../../doc/md_source/figures/sddp/sddp_stochastic_scenarios_fan.png)

### 5.4 Coupled Short-Term OPF (`opf_options.sddp_cuts`), Cyclic Horizon & Market Bid Curves (`to_bid_curves`)

![SDDP Coupled OPF and Market Bid Curves](../../../../doc/md_source/figures/sddp/sddp_terminal_cuts_and_bid_curves.png)

---

## 6. Implemented Production Capabilities & Roadmap

`training_converged` reports the training stopping test separately from the
stage-solve status in `converged`. For stochastic studies, lower-bound
stabilization is a heuristic and does not certify policy optimality. After
training, `policy_evaluation_costs` contains independently sampled path costs;
`policy_evaluation_mean` and `policy_evaluation_interval` report their mean and
an approximate 95% Student-t interval. These quantities estimate expected
finite-horizon cost, including terminal salvage, and are not estimates of the
nested CVaR objective. `n_policy_samples` controls evaluation effort. For one
deterministic scenario, a single path is evaluated and the interval is NaN.

The SDDP and related OPF regression suite has been exercised with HiGHS 1.12.0
(within the top-level requirements range) and HiGHS 1.13.1. The latter is
outside that range and does not replace testing supported versions.

SDDP stage operating costs are weighted by each block's duration, while the
future-cost term is discounted once per stage. Optional `stage_discount_factors`
supplies one future-cost multiplier per stage; otherwise the scalar
`discount_factor` applies to every stage. `n_backward_workers` controls
parallel solves of independently owned, already-built scenario models; model
construction and cache rebuilds are sequential. Infeasible child stages can
produce dual-ray feasibility cuts, which are retained separately from prunable
optimality cuts. If a scaled ray cannot be certified, SDDP retries the LP without
simplex scaling and accepts the new ray only if the same certificate checks pass.
If HiGHS reports that a ray exists but returns a warning, SDDP requests it once
more and still requires a successful status and the same checks.
If HiGHS still cannot provide a usable certificate, the run stops.

1. **Markov-Chain Scenario Transition Associations:**
   - Implemented: Supports stage-to-stage Markov transition matrices $P \in \mathbb{R}^{\Omega \times \Omega}$ with state-conditional Benders cut families `results.scenario_stage_cuts[scn][stage]`.
2. **Terminal Boundary Conditions & Cyclic Horizon (`terminal_water_value`, `terminal_battery_value`, `cyclic_horizon`):**
   - Implemented: Supports explicit terminal salvage values and cyclic wrap-around of Stage-0 marginal storage subgradients to Stage $S-1$.
3. **Dominated Benders Cut Pruning (`prune_cuts`, `max_cuts_per_stage`):**
   - Implemented: Removes only globally dominated parallel cuts and retains boundary cuts. The threshold may be exceeded when dominance cannot be proved.
   - Optional `cut_selection=SddpCutSelection.Level1` retains a maximizing cut at every stored cut anchor and all boundary cuts. Other cuts are archived and reconsidered at new anchors; the threshold starts selection and is not a hard cap. The selected envelope can be lower between anchors, so bounds and the resulting policy can differ from dominance pruning. Archives exist only during a run: exported and warm-start cuts contain the active cuts, not the archive. Full historical selection has quadratic evaluation cost and retains archived cuts in memory.
4. **Coupling Learned SDDP Cuts into Short-Term OPF (`opf_options.sddp_cuts`):**
   - Implemented: `OptimalPowerFlowOptions.sddp_cuts` and `sddp_discount_factor` allow any short-term `OptimalPowerFlowTimeSeriesDriver` run to attach exported SDDP Benders cuts at its terminal step.
5. **Opportunity-Cost Bid Curve Export (`SddpResults.to_bid_curves`, `ResultTypes.SddpBidCurves`):**
   - Implemented: Converts `stage_cuts[s]` into piecewise-constant opportunity-cost bid blocks in $\text{currency}/\text{MWh}$ across storage fill levels for all hydro reservoirs and batteries.
6. **Periodic Autoregressive $\text{PAR}(p)$ & Markov Regime Inflow Scenario Generator (`fit_and_generate_par_inflow_scenarios`):**
   - Implemented: Fits seasonal means, standard deviations, and periodic autoregressive $\text{PAR}(p)$ parameters to historical or baseline reservoir inflows, generates synthetic hydrological regime trajectories (`grid.scenarios` and 2D `FluidNode.inflow_prof`), and creates scenario transition associations using an assumed persistence model.
7. **Cascaded Multi-Reservoir Hydraulic Delay (`SddpOptions.path_delay_steps`):**
   - Partially implemented: `add_hydro_formulation()` supports integer time-step river transport delays within a stage. SDDP does not carry in-transit flow between stages, so multi-stage results and cuts with nonzero delays do not model cross-stage water transport.
8. **Benders Cut JSON Persistence & Warm-Starting (`save_cuts_json`, `load_cuts_from_json`, `SddpOptions.initial_cuts`):**
   - Implemented: Exports learned Benders cuts to JSON and imports them to warm-start SDDP runs or couple into short-term OPF Time Series.
9. **Scenario statistic tables (fluid level, water value and battery energy):**
   - The tables summarize scenario columns with unweighted percentiles and means. In stochastic runs those columns are conditional sample means, and unvisited scenario-stage combinations remain zero. These tables are not probability-weighted path quantiles and should not be interpreted as confidence bands.
10. **Dedicated GUI Tab, Settings Persistence & Coupled OPF Controls:**
    - Implemented: Dedicated `Sddp` settings tab in `MainWindow.ui`, persisted in `configuration.py`, with one-click cut export/import, $\text{PAR}(p)$ scenario generation, and automatic coupling into GUI OPF Time Series runs.
11. **Future Extension — SDDiP (Stochastic Dual Dynamic Integer Programming):**
    - Support binary unit-commitment state transfer and non-convex hydro production curves via binary expansion of coupling states and Lagrangian/strengthened Benders cuts.
